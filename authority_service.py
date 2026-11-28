"""
SecureAudio Trace: Authority Timestamp Service (Local Experimental TSA)
=======================================================================
Addresses Critical Audit Issues C01, C02, C03, C04:
- C01 (Key Material Isolation & No Deterministic Fallback):
  The authority private key exists solely on the authority host (or via secure environment).
  Public source code contains ZERO deterministic seed strings or constant private key derivation.
  If private key is not provisioned, issuance fails closed with RuntimeError.
- C02 (Decoupled Issuance):
  Arbitration and verification workflows never create timestamps. Timestamps are issued
  exclusively via this service prior to dispute adjudication.
- C03 (Strict Canonical Binding):
  Canonical v2 payload binds version, authority, asset hash, parent hash, claimant, event type,
  and monotonic UTC timestamp. Zero legacy fallbacks.
- C04 (Lineage Parentage, Chronology & Authorization Policy):
  Derivative issuance strictly requires a pre-existing registered parent asset,
  enforces child_timestamp > parent_timestamp, rejects self-parenting, validates claimant
  authority, and validates allowed event types.
"""

import os
import time
import json
import hashlib
import shutil
import sqlite3
import contextlib
import threading
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, Optional, Tuple, List, Any
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization

try:
    from filelock import FileLock
except ImportError:
    FileLock = None

_ENV_AUTH_DIR = os.environ.get("SECUREAUDIO_AUTHORITY_DIR", "").strip()
AUTHORITY_DIR = Path(_ENV_AUTH_DIR) if _ENV_AUTH_DIR else (Path(__file__).resolve().parent / "outputs" / "authority_pki")
AUTHORITY_DIR.mkdir(parents=True, exist_ok=True)
KEYSTORE_PATH = AUTHORITY_DIR / "tsa_authority_private_key.pem"
PUBLIC_KEY_PATH = AUTHORITY_DIR / "tsa_authority_public_key.pem"
AUDIT_LOG_PATH = AUTHORITY_DIR / "tsa_issuance_audit_log.jsonl"
CONSUMED_NONCES_PATH = AUTHORITY_DIR / "tsa_consumed_grant_nonces.jsonl"
REVOCATIONS_PATH = AUTHORITY_DIR / "tsa_revocations.jsonl"
DB_PATH = AUTHORITY_DIR / "tsa_provenance.db"
_DEFAULT_DB_PATH = DB_PATH
_IN_PROCESS_TX_LOCK = threading.RLock()

# Allowed derivative event types and aliases (Findings C01, C04)
ALLOWED_DERIVATIVE_EVENT_TYPES = {
    "DERIVATIVE",
    "DERIVATIVE_OR_OVERWRITE",
    "DERIVATIVE_MODIFICATION",
    "AUDIO_DERIVATIVE",
    "OVERWRITE_ATTACK"
}

# Explicit aliases that may convey legitimate parental consent
PERMITTED_DERIVATIVE_EVENT_ALIASES = {
    "DERIVATIVE",
    "DERIVATIVE_WATERMARK",
    "DERIVATIVE_OR_OVERWRITE",
    "DERIVATIVE_MODIFICATION",
    "AUDIO_DERIVATIVE"
}

# Events representing hostile attacks that can NEVER convey parental consent (Finding C01 Resolution)
FORBIDDEN_PARENTAL_CONSENT_EVENTS = {
    "OVERWRITE_ATTACK"
}

# Permitted and prohibited grant action scopes (Finding C01 Resolution)
PERMITTED_DERIVATIVE_ACTIONS = {
    "DERIVATIVE",
    "CREATE_DERIVATIVE",
    "FULL_RIGHTS"
}

DISALLOWED_DERIVATIVE_ACTIONS = {
    "READ_ONLY",
    "LISTEN_ONLY",
    "STREAM_ONLY",
    "INSPECT_ONLY",
    "AUDIT_ONLY"
}

ALLOWED_ALL_EVENT_TYPES = {"ORIGINAL_WATERMARK_EMBED"} | ALLOWED_DERIVATIVE_EVENT_TYPES


def _load_authority_private_key() -> Optional[ed25519.Ed25519PrivateKey]:
    """
    Loads authority private key strictly from isolated keystore file or secure environment variable.
    Addresses C01: ZERO deterministic source-code seeds. Client installations without private key
    have no signing capability and cannot forge authority records.
    """
    # 1. Check secure environment variable first (supports isolated container/process key injection)
    env_pem = os.environ.get("SECUREAUDIO_TSA_PRIVATE_KEY_PEM")
    if env_pem:
        try:
            return serialization.load_pem_private_key(env_pem.encode('utf-8'), password=None)
        except Exception:
            pass

    # 2. Check keystore file on local authority host
    if KEYSTORE_PATH.exists():
        try:
            with open(KEYSTORE_PATH, "rb") as f:
                return serialization.load_pem_private_key(f.read(), password=None)
        except Exception:
            pass

    # 3. Fail closed: Client package has NO private key and NO fallback seed
    return None


_AUTHORITY_PRIVATE_KEY = _load_authority_private_key()


class AuthorityTimestampService:
    """
    Local Experimental Signing Authority (Simulated TSA / RFC 8032 Ed25519 PKI).
    Enforces monotonic timestamps, parentage validation, and zero backdating.
    """
    AUTHORITY_NAME = "SecureAudio Trace Local Experimental Signing Authority (RFC 8032 Ed25519)"

    # Internal registry of registered assets for parentage validation (Addresses C04)
    _REGISTRY: Dict[str, Dict] = {}
    # Complete chronological event history for all assets (Addresses Finding C01)
    _REGISTRY_HISTORY: Dict[str, List[Dict]] = {}
    # Set of consumed grant nonces to prevent replay attacks (Addresses Finding C01)
    _CONSUMED_GRANT_NONCES: set = set()
    # Set of revoked grant nonces (Addresses Finding C01)
    _REVOKED_GRANTS: set = set()

    @classmethod
    def set_ephemeral_authority_key_for_testing(cls, key: ed25519.Ed25519PrivateKey):
        """
        Allows test runners to provision an ephemeral signing key without writing to disk
        (Finding M03 Resolution).
        """
        global _AUTHORITY_PRIVATE_KEY
        _AUTHORITY_PRIVATE_KEY = key
        try:
            import crypto_provenance as cp
            cp.TSA_PUBLIC_KEY = key.public_key()
        except Exception:
            pass

    @classmethod
    def clear_registry_for_testing(cls):
        """Clears in-memory registry, history, and caches for isolated testing."""
        cls._REGISTRY.clear()
        cls._REGISTRY_HISTORY.clear()
        cls._CONSUMED_GRANT_NONCES.clear()
        cls._REVOKED_GRANTS.clear()

    @classmethod
    def _resolve_db_path(cls) -> Path:
        """Resolves SQLite database path; follows redirected AUDIT_LOG_PATH automatically for test isolation."""
        if DB_PATH != _DEFAULT_DB_PATH:
            return Path(DB_PATH)
        return Path(AUDIT_LOG_PATH).with_name("tsa_provenance.db")

    @classmethod
    @contextlib.contextmanager
    def _acquire_tx_lock(cls):
        """Acquires both in-process reentrant lock and cross-process FileLock around transactional writes."""
        with _IN_PROCESS_TX_LOCK:
            lock_path = Path(AUDIT_LOG_PATH).with_suffix(".tx.lock")
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            if FileLock is not None:
                with FileLock(str(lock_path), timeout=15):
                    yield
            else:
                yield

    @classmethod
    def _ensure_db_schema(cls, conn: sqlite3.Connection):
        """Creates transactional provenance schema if absent."""
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS audit_ledger (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_sha256 TEXT NOT NULL,
                parent_asset_sha256 TEXT NOT NULL,
                claimant_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                timestamp_epoch REAL NOT NULL,
                timestamp_iso TEXT NOT NULL,
                authorized_by_parent INTEGER NOT NULL,
                owner_public_key_fingerprint TEXT NOT NULL,
                signature_hex TEXT NOT NULL UNIQUE,
                prev_entry_sha256 TEXT NOT NULL,
                entry_sha256 TEXT NOT NULL UNIQUE,
                record_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_audit_asset ON audit_ledger(asset_sha256);

            CREATE TABLE IF NOT EXISTS genesis_assets (
                asset_sha256 TEXT PRIMARY KEY,
                claimant_id TEXT NOT NULL,
                timestamp_epoch REAL NOT NULL,
                owner_public_key_fingerprint TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS consumed_nonces (
                nonce TEXT PRIMARY KEY,
                consumed_at_epoch REAL NOT NULL,
                asset_sha256 TEXT NOT NULL,
                parent_asset_sha256 TEXT NOT NULL,
                claimant_id TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS revoked_grants (
                nonce TEXT PRIMARY KEY,
                parent_asset_sha256 TEXT NOT NULL,
                reason TEXT NOT NULL,
                revoked_at_epoch REAL NOT NULL,
                owner_public_key_fingerprint TEXT NOT NULL,
                revocation_signature_hex TEXT NOT NULL,
                record_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS enrolled_identities (
                owner_public_key_fingerprint TEXT PRIMARY KEY,
                claimant_id TEXT NOT NULL,
                identity_assurance_level TEXT NOT NULL,
                kyc_reference TEXT NOT NULL,
                enrolled_at_epoch REAL NOT NULL
            );
            """
        )

    @classmethod
    def _open_db_connection(cls, db_path: Optional[Path] = None) -> sqlite3.Connection:
        """Opens SQLite connection configured for WAL durability and busy waiting."""
        target = db_path or cls._resolve_db_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(target), timeout=15.0, isolation_level=None)
        conn.execute("PRAGMA busy_timeout=15000")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("PRAGMA foreign_keys=ON")
        cls._ensure_db_schema(conn)
        return conn

    @staticmethod
    def _compute_ledger_entry_sha256(prev_hash: str, record: Dict[str, Any]) -> str:
        """Computes hash-chain digest linking each audit entry to its predecessor."""
        stripped = {
            k: v for k, v in record.items()
            if k not in ("ledger_chain", "chain_seq", "prev_entry_sha256", "entry_sha256")
        }
        canonical = json.dumps(stripped, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(f"{prev_hash}|{canonical}".encode("utf-8")).hexdigest()

    @classmethod
    def _resolve_trusted_public_key(cls):
        if _AUTHORITY_PRIVATE_KEY is not None:
            return _AUTHORITY_PRIVATE_KEY.public_key()
        if PUBLIC_KEY_PATH.exists():
            try:
                return serialization.load_pem_public_key(PUBLIC_KEY_PATH.read_bytes())
            except Exception:
                return None
        return None

    @classmethod
    def _verify_raw_record_entry(cls, rec: Dict[str, Any], pub_key) -> bool:
        """Validates required fields, allowed event ontology, and Ed25519 signature of a raw record."""
        h = str(rec.get("asset_sha256", "")).strip().lower()
        claimant = str(rec.get("claimant_id", "")).strip()
        sig_hex = str(rec.get("signature_hex", "")).strip()
        try:
            epoch = float(rec.get("timestamp_epoch", 0.0))
        except Exception:
            return False
        event = str(rec.get("event_type", "")).strip().upper()
        authority = str(rec.get("authority", "")).strip()

        if not h or not claimant or not sig_hex or not epoch or not event:
            return False
        if authority != cls.AUTHORITY_NAME:
            return False
        if event not in ALLOWED_ALL_EVENT_TYPES:
            return False

        try:
            parent_str = str(rec.get("parent_asset_sha256", "none")).strip().lower()
            is_auth = bool(rec.get("authorized_by_parent", True))
            auth_flag = "auth:1" if is_auth else "auth:0"
            ver = str(rec.get("record_version", "2.1"))
            owner_fp = str(rec.get("owner_public_key_fingerprint", "none"))
            if ver.startswith("2.2") or (owner_fp and owner_fp != "none"):
                payload_str = (
                    f"v2.2:{authority}:{h}:{parent_str}:{claimant}:"
                    f"{event}:{auth_flag}:{owner_fp}:{epoch:.4f}"
                )
            else:
                payload_str = (
                    f"v2.1:{authority}:{h}:{parent_str}:{claimant}:"
                    f"{event}:{auth_flag}:{epoch:.4f}"
                )
            pub_key.verify(bytes.fromhex(sig_hex), payload_str.encode("utf-8"))
            return True
        except Exception:
            return False

    @classmethod
    def _reconcile_jsonl_mirrors_from_sqlite(cls, db_path: Optional[Path] = None):
        """
        Reconciles / rebuilds derived JSONL export mirrors directly from the authoritative
        SQLite WAL ledger (Finding H05 Resolution).
        - SQLite WAL (`tsa_provenance.db`) is the single authoritative transactional ledger.
        - JSONL files (`tsa_issuance_audit_log.jsonl`, `tsa_consumed_grant_nonces.jsonl`,
          `tsa_revocations.jsonl`) are derived exports written atomically via temp-file + os.replace()
          after SQLite commit and on startup/recovery.
        - Eliminates any crash window where an aborted/failed SQLite commit or mid-append crash
          could leave an orphan JSONL record not present in SQLite.
        """
        target_db = db_path or cls._resolve_db_path()
        if not target_db.exists():
            return
        conn = cls._open_db_connection(target_db)
        try:
            ledger_rows = conn.execute(
                "SELECT record_json FROM audit_ledger ORDER BY seq ASC"
            ).fetchall()
            nonce_rows = conn.execute(
                "SELECT nonce, consumed_at_epoch, asset_sha256, parent_asset_sha256, claimant_id FROM consumed_nonces ORDER BY rowid ASC"
            ).fetchall()
            rev_rows = conn.execute(
                "SELECT record_json FROM revoked_grants ORDER BY rowid ASC"
            ).fetchall()
        finally:
            conn.close()

        def _atomic_write_jsonl(path_obj: Path, lines: List[str]):
            path_obj.parent.mkdir(parents=True, exist_ok=True)
            content = "".join(line if line.endswith("\n") else line + "\n" for line in lines)
            if path_obj.exists():
                try:
                    if path_obj.read_text(encoding="utf-8") == content:
                        return
                except Exception:
                    pass
            tmp_path = path_obj.with_suffix(path_obj.suffix + ".tmp")
            with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            os.replace(str(tmp_path), str(path_obj))

        if ledger_rows or AUDIT_LOG_PATH.exists():
            _atomic_write_jsonl(Path(AUDIT_LOG_PATH), [r[0] for r in ledger_rows])

        if nonce_rows or CONSUMED_NONCES_PATH.exists():
            nonce_lines = [
                json.dumps({
                    "nonce": r[0],
                    "consumed_at_epoch": r[1],
                    "asset_sha256": r[2],
                    "parent_asset_sha256": r[3],
                    "claimant_id": r[4],
                })
                for r in nonce_rows
            ]
            _atomic_write_jsonl(Path(CONSUMED_NONCES_PATH), nonce_lines)

        if rev_rows or REVOCATIONS_PATH.exists():
            _atomic_write_jsonl(Path(REVOCATIONS_PATH), [r[0] for r in rev_rows])

    @classmethod
    def _initialize_registry_from_log(cls):
        """
        Reconciles SQLite transactional state and legacy JSONL audit logs into memory.
        Addresses Findings C02, C01, H01, H02, H05:
        - SQLite WAL (`tsa_provenance.db`) is the primary authoritative transactional ledger.
        - If `tsa_provenance.db` already contains committed rows, ONLY SQLite rows are trusted and
          derived JSONL mirrors are reconciled from SQLite (preventing any un-committed/orphan JSONL
          record from being re-imported after a crash).
        - Legacy bootstrap from JSONL occurs ONLY when `tsa_provenance.db` does not yet exist
          (cold-start migration from packaged JSONL fixtures).
        - Cryptographically verifies Ed25519 signature of EVERY record against Authority Public Key
          and verifies append-only hash-chain linkage (prev_entry_sha256 -> entry_sha256).
        """
        cls._REGISTRY.clear()
        cls._REGISTRY_HISTORY.clear()
        cls._CONSUMED_GRANT_NONCES.clear()
        cls._REVOKED_GRANTS.clear()

        db_path = cls._resolve_db_path()
        audit_has_lines = False
        if AUDIT_LOG_PATH.exists():
            try:
                audit_has_lines = any(l.strip() for l in open(AUDIT_LOG_PATH, "r", encoding="utf-8"))
            except Exception:
                audit_has_lines = False

        db_exists_on_disk = db_path.exists()
        db_has_rows = False
        if db_exists_on_disk:
            try:
                conn_probe = cls._open_db_connection(db_path)
                try:
                    c_led = conn_probe.execute("SELECT COUNT(*) FROM audit_ledger").fetchone()[0]
                    c_non = conn_probe.execute("SELECT COUNT(*) FROM consumed_nonces").fetchone()[0]
                    c_rev = conn_probe.execute("SELECT COUNT(*) FROM revoked_grants").fetchone()[0]
                    db_has_rows = (c_led + c_non + c_rev) > 0
                finally:
                    conn_probe.close()
            except Exception:
                db_has_rows = False

        # Load nonces & revocations from authoritative SQLite if present
        db_records: List[Dict[str, Any]] = []
        db_sigs: set = set()
        if db_exists_on_disk:
            conn = cls._open_db_connection(db_path)
            try:
                for (nonce_val,) in conn.execute("SELECT nonce FROM consumed_nonces").fetchall():
                    if nonce_val:
                        cls._CONSUMED_GRANT_NONCES.add(nonce_val.strip().lower())
                for (rev_nonce,) in conn.execute("SELECT nonce FROM revoked_grants").fetchall():
                    if rev_nonce:
                        cls._REVOKED_GRANTS.add(rev_nonce.strip().lower())
                ledger_rows = conn.execute(
                    "SELECT seq, prev_entry_sha256, entry_sha256, record_json FROM audit_ledger ORDER BY seq ASC"
                ).fetchall()
            finally:
                conn.close()
        else:
            ledger_rows = []

        # Cold-start bootstrap from JSONL ONLY when SQLite DB does not exist yet
        legacy_nonce_entries: List[Dict[str, Any]] = []
        legacy_rev_entries: List[Dict[str, Any]] = []
        if not db_exists_on_disk:
            if CONSUMED_NONCES_PATH.exists():
                try:
                    with open(CONSUMED_NONCES_PATH, "r", encoding="utf-8") as f:
                        for l in f:
                            l = l.strip()
                            if l:
                                try:
                                    n_entry = json.loads(l)
                                    n = str(n_entry.get("nonce", "")).strip().lower()
                                    if n:
                                        cls._CONSUMED_GRANT_NONCES.add(n)
                                        legacy_nonce_entries.append(n_entry)
                                except Exception:
                                    pass
                except Exception:
                    pass

            if REVOCATIONS_PATH.exists():
                try:
                    with open(REVOCATIONS_PATH, "r", encoding="utf-8") as f:
                        for l in f:
                            l = l.strip()
                            if l:
                                try:
                                    r_entry = json.loads(l)
                                    n = str(r_entry.get("nonce", "")).strip().lower()
                                    if n:
                                        cls._REVOKED_GRANTS.add(n)
                                        legacy_rev_entries.append(r_entry)
                                except Exception:
                                    pass
                except Exception:
                    pass

        if not audit_has_lines and not db_has_rows and not legacy_nonce_entries and not legacy_rev_entries:
            if db_exists_on_disk:
                try:
                    cls._reconcile_jsonl_mirrors_from_sqlite(db_path)
                except Exception:
                    pass
            return

        pub_key = cls._resolve_trusted_public_key()
        if (audit_has_lines or db_has_rows) and pub_key is None:
            cls._REGISTRY.clear()
            raise RuntimeError(
                "TRUSTED_AUTHORITY_KEY_REQUIRED: Cannot initialize authority registry without a trusted "
                "Authority Public Key. Unverified log entries cannot be accepted (Finding H01 Resolution)."
            )

        # Verify SQLite hash-chain and Ed25519 signatures first
        expected_prev = "0" * 64
        for seq, prev_h, entry_h, rec_json in ledger_rows:
            rec = json.loads(rec_json)
            if not cls._verify_raw_record_entry(rec, pub_key):
                cls._REGISTRY.clear()
                raise RuntimeError(f"LEDGER_SIGNATURE_TAMPERED: SQLite audit_ledger seq={seq} failed Ed25519 verification.")
            recomputed = cls._compute_ledger_entry_sha256(expected_prev, rec)
            if prev_h != expected_prev or entry_h != recomputed:
                cls._REGISTRY.clear()
                raise RuntimeError(f"LEDGER_HASH_CHAIN_TAMPERED: SQLite hash chain broken at seq={seq}.")
            expected_prev = entry_h
            db_sigs.add(str(rec.get("signature_hex", "")).strip())
            db_records.append(rec)

        # Cold-start JSONL import ONLY when SQLite DB did not exist on disk yet
        verified_missing_records: List[Dict[str, Any]] = []
        if not db_exists_on_disk and AUDIT_LOG_PATH.exists() and pub_key is not None:
            with open(AUDIT_LOG_PATH, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except Exception:
                        continue
                    if not cls._verify_raw_record_entry(rec, pub_key):
                        continue
                    sig_hex = str(rec.get("signature_hex", "")).strip()
                    if sig_hex not in db_sigs:
                        db_sigs.add(sig_hex)
                        verified_missing_records.append(rec)

        all_verified = db_records + verified_missing_records
        if not db_exists_on_disk and (verified_missing_records or legacy_nonce_entries or legacy_rev_entries):
            # Only materialize cold-start SQLite DB when an active authority private key is provisioned
            # (or when running outside the read-only baseline authority_pki fixture directory)
            default_auth_dir = (Path(__file__).resolve().parent / "outputs" / "authority_pki").resolve()
            is_default_fixture_dir = (db_path.parent.resolve() == default_auth_dir)
            if not is_default_fixture_dir:
                try:
                    conn = cls._open_db_connection(db_path)
                    try:
                        conn.execute("BEGIN IMMEDIATE")
                        for n_entry in legacy_nonce_entries:
                            n_val = str(n_entry.get("nonce", "")).strip().lower()
                            if n_val:
                                conn.execute(
                                    "INSERT OR IGNORE INTO consumed_nonces(nonce, consumed_at_epoch, asset_sha256, parent_asset_sha256, claimant_id) VALUES (?, ?, ?, ?, ?)",
                                    (
                                        n_val,
                                        float(n_entry.get("consumed_at_epoch", 0.0)),
                                        str(n_entry.get("asset_sha256", "")),
                                        str(n_entry.get("parent_asset_sha256", "none")),
                                        str(n_entry.get("claimant_id", "")),
                                    ),
                                )
                        for r_entry in legacy_rev_entries:
                            r_val = str(r_entry.get("nonce", "")).strip().lower()
                            if r_val:
                                conn.execute(
                                    "INSERT OR IGNORE INTO revoked_grants(nonce, parent_asset_sha256, reason, revoked_at_epoch, owner_public_key_fingerprint, revocation_signature_hex, record_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                    (
                                        r_val,
                                        str(r_entry.get("parent_asset_sha256", "")),
                                        str(r_entry.get("reason", "OWNER_REVOKED")),
                                        float(r_entry.get("revoked_at_epoch", 0.0)),
                                        str(r_entry.get("owner_public_key_fingerprint", "none")),
                                        str(r_entry.get("revocation_signature_hex", "")),
                                        json.dumps(r_entry),
                                    ),
                                )
                        prev_chain = expected_prev
                        for rec in verified_missing_records:
                            entry_hash = cls._compute_ledger_entry_sha256(prev_chain, rec)
                            h_val = str(rec.get("asset_sha256", "")).strip().lower()
                            ev_val = str(rec.get("event_type", "")).strip().upper()
                            cl_val = str(rec.get("claimant_id", "")).strip()
                            ep_val = float(rec.get("timestamp_epoch", 0.0))
                            ow_val = str(rec.get("owner_public_key_fingerprint", "none"))
                            if ev_val == "ORIGINAL_WATERMARK_EMBED":
                                conn.execute(
                                    "INSERT OR IGNORE INTO genesis_assets(asset_sha256, claimant_id, timestamp_epoch, owner_public_key_fingerprint) VALUES (?, ?, ?, ?)",
                                    (h_val, cl_val, ep_val, ow_val),
                                )
                            conn.execute(
                                """INSERT OR IGNORE INTO audit_ledger(
                                    asset_sha256, parent_asset_sha256, claimant_id, event_type,
                                    timestamp_epoch, timestamp_iso, authorized_by_parent,
                                    owner_public_key_fingerprint, signature_hex, prev_entry_sha256,
                                    entry_sha256, record_json
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                                (
                                    h_val,
                                    str(rec.get("parent_asset_sha256", "none")).strip().lower(),
                                    cl_val,
                                    ev_val,
                                    ep_val,
                                    str(rec.get("timestamp_iso", "")),
                                    1 if bool(rec.get("authorized_by_parent", True)) else 0,
                                    ow_val,
                                    str(rec.get("signature_hex", "")).strip(),
                                    prev_chain,
                                    entry_hash,
                                    json.dumps(rec),
                                ),
                            )
                            prev_chain = entry_hash
                        conn.commit()
                        db_exists_on_disk = True
                    finally:
                        conn.close()
                except Exception:
                    pass

        if db_exists_on_disk:
            try:
                cls._reconcile_jsonl_mirrors_from_sqlite(db_path)
            except Exception:
                pass

        for rec in all_verified:
            h = str(rec.get("asset_sha256", "")).strip().lower()
            event = str(rec.get("event_type", "")).strip().upper()
            cls._REGISTRY_HISTORY.setdefault(h, []).append(rec)
            if event == "ORIGINAL_WATERMARK_EMBED":
                if h not in cls._REGISTRY:
                    cls._REGISTRY[h] = rec
            else:
                cls._REGISTRY[h] = rec

    @classmethod
    def create_parent_authorization_token(cls, parent_asset_hash: str, authorized_claimant: str, parent_claimant: str) -> str:
        """
        Deprecated insecure token generation method (Finding C01 Resolution).
        Raises RuntimeError to block insecure public hash tokens.
        """
        raise RuntimeError(
            "INSECURE_GRANT_REJECTED: Public hash tokens are vulnerable to forgery. "
            "Use create_parent_authorization_grant() with the owner's Ed25519 private key (Finding C01 Resolution)."
        )

    @classmethod
    def create_parent_authorization_grant(
        cls,
        parent_private_key: ed25519.Ed25519PrivateKey,
        parent_asset_hash: str,
        parent_claimant: str,
        authorized_claimant: str,
        nonce: Optional[str] = None,
        expires_at_epoch: Optional[float] = None,
        allowed_action: str = "DERIVATIVE"
    ) -> Dict:
        """
        Creates an unforgeable, cryptographically signed parent authorization grant (Finding C01 Resolution).
        Signed strictly by the parent asset owner's Ed25519 private key.
        Binds parent asset hash, author, authorized child claimant, nonce, expiry, and allowed action.
        Cannot be computed from public hashes or without possessing the parent author's private key.
        """
        import secrets
        nonce_val = nonce.strip().lower() if nonce else secrets.token_hex(16)
        expiry_val = float(expires_at_epoch if expires_at_epoch is not None else time.time() + 86400.0)
        h_parent = parent_asset_hash.strip().lower()
        p_claimant = parent_claimant.strip()
        a_claimant = authorized_claimant.strip()
        action = allowed_action.strip().upper()
        valid_actions = {"DERIVATIVE", "CREATE_DERIVATIVE", "FULL_RIGHTS", "READ_ONLY", "LISTEN_ONLY", "INSPECT_ONLY", "STREAM_ONLY", "AUDIT_ONLY"}
        if action not in valid_actions:
            raise ValueError(
                f"INVALID_GRANT_ACTION: Action '{action}' is not a recognized policy action. "
                f"Recognized actions: {sorted(list(valid_actions))}"
            )

        grant_payload = (
            f"CONSENT_GRANT_V2.1:{h_parent}:{p_claimant.lower()}:"
            f"{a_claimant.lower()}:{nonce_val}:{expiry_val:.4f}:{action}"
        )
        sig_bytes = parent_private_key.sign(grant_payload.encode('utf-8'))
        pub_bytes = parent_private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        return {
            "grant_version": "2.1",
            "parent_asset_sha256": h_parent,
            "parent_claimant_id": p_claimant,
            "authorized_claimant_id": a_claimant,
            "allowed_action": action,
            "nonce": nonce_val,
            "issued_at_epoch": time.time(),
            "expires_at_epoch": expiry_val,
            "owner_public_key_pem": pub_bytes.decode('utf-8'),
            "owner_signature_hex": sig_bytes.hex()
        }

    @classmethod
    def revoke_parent_authorization_grant(
        cls,
        parent_private_key: ed25519.Ed25519PrivateKey,
        parent_asset_hash: str,
        nonce: str,
        reason: str = "OWNER_REVOCATION"
    ) -> Dict[str, Any]:
        """
        Revokes a parent authorization grant with strict owner authentication and persistent audit trail (Finding H02 Resolution).
        Requires parent_private_key to match the registered owner key of parent_asset_hash.
        Persists revocation to tsa_revocations.jsonl across service restarts.
        """
        cls._initialize_registry_from_log()
        h_parent = parent_asset_hash.strip().lower()
        nonce_val = nonce.strip().lower()

        parent_record = cls._REGISTRY.get(h_parent)
        if parent_record is None:
            raise ValueError(f"PARENT_NOT_REGISTERED: Cannot revoke grant for unregistered parent asset '{h_parent[:8]}..'.")

        # 1. Authenticate caller's private key against registered owner key fingerprint
        registered_fp = parent_record.get("owner_public_key_fingerprint", "").strip().lower()
        if not registered_fp or registered_fp == "none":
            if parent_record.get("owner_public_key_pem"):
                registered_fp = hashlib.sha256(parent_record["owner_public_key_pem"].strip().encode('utf-8')).hexdigest()

        if not registered_fp or registered_fp == "none":
            raise ValueError(f"PARENT_OWNER_KEY_NOT_ENROLLED: Parent asset '{h_parent[:8]}..' has no enrolled owner key.")

        caller_pub_bytes = parent_private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        caller_pub_pem = caller_pub_bytes.decode('utf-8')
        caller_fp = hashlib.sha256(caller_pub_pem.strip().encode('utf-8')).hexdigest()

        if caller_fp.lower() != registered_fp.lower():
            raise ValueError(
                f"UNAUTHORIZED_REVOCATION_REJECTED: Revocation key (fingerprint: {caller_fp[:8]}..) "
                f"does not match registered owner key for asset '{h_parent[:8]}..' (trusted: {registered_fp[:8]}..) (Finding H02 Resolution)."
            )

        # 2. Sign canonical revocation record
        current_time = time.time()
        rev_payload = f"REVOCATION_V2.2:{h_parent}:{nonce_val}:{reason.strip().upper()}:{current_time:.4f}"
        rev_sig = parent_private_key.sign(rev_payload.encode('utf-8'))

        rev_record = {
            "revocation_version": "2.2",
            "parent_asset_sha256": h_parent,
            "nonce": nonce_val,
            "reason": reason.strip().upper(),
            "revoked_at_epoch": current_time,
            "owner_public_key_fingerprint": caller_fp,
            "revocation_signature_hex": rev_sig.hex()
        }

        # 3. Transactional persistence across SQLite DB & derived JSONL mirror (Finding H02, C02 & H05)
        with cls._acquire_tx_lock():
            conn = cls._open_db_connection()
            try:
                conn.execute("BEGIN IMMEDIATE")
                # Pre-flight probe on derived revocation mirror before committing SQLite transaction
                try:
                    REVOCATIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
                    with open(REVOCATIONS_PATH, "a", encoding="utf-8") as f:
                        f.flush()
                except Exception as io_err:
                    conn.rollback()
                    cls._REVOKED_GRANTS.discard(nonce_val)
                    raise IOError(
                        f"REVOCATION_STORAGE_UNAVAILABLE: Failed to persist revocation to durable store: {io_err}. "
                        f"Revocation aborted to ensure fail-closed audit integrity (Finding C02 Resolution)."
                    )
                conn.execute(
                    """INSERT OR IGNORE INTO revoked_grants(
                        nonce, parent_asset_sha256, reason, revoked_at_epoch,
                        owner_public_key_fingerprint, revocation_signature_hex, record_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        nonce_val,
                        h_parent,
                        reason.strip().upper(),
                        current_time,
                        caller_fp,
                        rev_sig.hex(),
                        json.dumps(rev_record),
                    ),
                )
                conn.commit()
                cls._REVOKED_GRANTS.add(nonce_val)
            except IOError:
                raise
            except Exception as db_err:
                try:
                    conn.rollback()
                except Exception:
                    pass
                cls._REVOKED_GRANTS.discard(nonce_val)
                raise IOError(
                    f"REVOCATION_STORAGE_UNAVAILABLE: Transactional database commit failed: {db_err}."
                )
            finally:
                conn.close()
            try:
                cls._reconcile_jsonl_mirrors_from_sqlite()
            except Exception:
                pass

        return rev_record

    @classmethod
    def is_provisioned(cls) -> bool:
        """Returns True if authority private key is securely provisioned in this environment."""
        return _AUTHORITY_PRIVATE_KEY is not None

    @classmethod
    def get_public_key_pem(cls) -> str:
        """Returns the public key PEM for verifier distribution."""
        if _AUTHORITY_PRIVATE_KEY is not None:
            pub_bytes = _AUTHORITY_PRIVATE_KEY.public_key().public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
            return pub_bytes.decode('utf-8')
        if PUBLIC_KEY_PATH.exists():
            return PUBLIC_KEY_PATH.read_text(encoding='utf-8')
        raise RuntimeError("AUTHORITY_PUBLIC_KEY_NOT_FOUND: No public key available.")

    @classmethod
    def get_public_key_fingerprint(cls) -> str:
        """Returns SHA-256 fingerprint of the authority public key."""
        pem_str = cls.get_public_key_pem()
        return hashlib.sha256(pem_str.encode('utf-8')).hexdigest()

    @classmethod
    def lookup_registered_asset(cls, asset_hash: str) -> Optional[Dict]:
        """Looks up a registered asset by SHA-256 hash."""
        cls._initialize_registry_from_log()
        return cls._REGISTRY.get(asset_hash.strip().lower())

    @classmethod
    def issue_timestamp(
        cls,
        claimant_id: str,
        asset_hash: str,
        parent_asset_hash: Optional[str] = None,
        event_type: str = "ORIGINAL_WATERMARK_EMBED",
        authorized_by_parent: bool = False,
        parent_authorization_grant: Optional[Dict] = None,
        parent_authorization_token: Optional[Any] = None,
        owner_public_key_pem: Optional[str] = None
    ) -> Dict:
        """
        Authority-Side Timestamp Issuance Endpoint:
        Addresses C01: Fails closed if private key not provisioned.
        Addresses C02: Monotonic current UTC timestamp only; client cannot backdate.
        Addresses C04:
          1. Validates event type against allowed ontology.
          2. Rejects self-parenting (child == parent).
          3. Original embeds cannot have a parent.
          4. Derivative events REQUIRE an existing registered parent in the authority log.
          5. Enforces child_timestamp > parent_timestamp.
          6. Validates claimant authority / authorization policy.
        Addresses C01 (Version 10 Re-Audit Resolution):
          7. Requires owner-signed Ed25519 cryptographic authorization grant for cross-claimant derivatives.
          8. Strictly rejects plain string/hash authorization tokens with INSECURE_GRANT_REJECTED.
          9. Enforces replay protection (consumed grant nonces), expiry checks, altered claimant checks, and revocation checks.
          10. Cryptographically binds authorized_by_parent boolean into signed canonical payload.
        """
        if _AUTHORITY_PRIVATE_KEY is None:
            raise RuntimeError(
                "AUTHORITY_PRIVATE_KEY_NOT_PROVISIONED: This environment does not possess the "
                "Authority Private Key and cannot issue timestamp records (C01 Enforcement)."
            )

        claimant = claimant_id.strip()
        if not claimant:
            raise ValueError("INVALID_CLAIMANT: Claimant ID cannot be empty.")

        h_asset = asset_hash.strip().lower()
        if len(h_asset) != 64 or not all(c in '0123456789abcdef' for c in h_asset):
            raise ValueError(f"INVALID_ASSET_HASH: Expected 64-character hex SHA-256 hash, got '{asset_hash}'.")

        event_type_clean = event_type.strip().upper()
        if event_type_clean not in ALLOWED_ALL_EVENT_TYPES:
            raise ValueError(
                f"UNSUPPORTED_EVENT_TYPE: Event '{event_type}' is not recognized. "
                f"Allowed: {sorted(ALLOWED_ALL_EVENT_TYPES)}"
            )

        # -------------------------------------------------------------
        # Transactional Mutex + Lineage / Policy / Atomicity (Findings C04, C01, H02)
        # -------------------------------------------------------------
        with cls._acquire_tx_lock():
            cls._initialize_registry_from_log()

            h_parent = parent_asset_hash.strip().lower() if parent_asset_hash and parent_asset_hash.strip().lower() != "none" else None
            is_authorized = True
            grant_nonce_to_consume: Optional[str] = None
            nonce_row_payload: Optional[Tuple[str, float, str, str, str]] = None

            if event_type_clean == "ORIGINAL_WATERMARK_EMBED":
                if h_parent is not None:
                    raise ValueError("ORIGINAL_EMBED_CANNOT_HAVE_PARENT: Original watermark events cannot specify a parent asset.")
                if h_asset in cls._REGISTRY:
                    existing_rec = cls._REGISTRY[h_asset]
                    orig_claimant = existing_rec.get("claimant_id", "Unknown")
                    orig_time = existing_rec.get("timestamp_iso", "Unknown")
                    raise ValueError(
                        f"ORIGINAL_ALREADY_REGISTERED: Asset '{h_asset[:8]}..' has already been registered "
                        f"as an ORIGINAL_WATERMARK_EMBED by '{orig_claimant}' at {orig_time}. "
                        f"Duplicate original registration is rejected to preserve immutable first-registration provenance (Finding C01 Resolution)."
                    )
                is_authorized = True
            else:
                # Derivative event types REQUIRE a parent asset
                if h_parent is None:
                    raise ValueError(f"DERIVATIVE_REQUIRES_PARENT: Event '{event_type_clean}' requires a valid parent asset hash.")

                # Rule C04.1: Reject self-parenting
                if h_asset == h_parent:
                    raise ValueError("SELF_PARENTING_REJECTED: An asset cannot be its own parent.")

                # Rule C04.2: Require verified registered parent asset
                parent_record = cls._REGISTRY.get(h_parent)
                if parent_record is None:
                    raise ValueError(
                        f"PARENT_NOT_REGISTERED: Parent asset '{h_parent[:8]}..' has not been registered "
                        f"with this authority. Unregistered parentage cannot be certified."
                    )

                # Rule C04.3: Strict Chronological Monotonicity (child > parent)
                parent_timestamp = float(parent_record.get("timestamp_epoch", 0.0))
                current_time = time.time()
                if current_time <= parent_timestamp:
                    raise ValueError(
                        f"CHRONOLOGY_VIOLATION: Child timestamp ({current_time:.4f}) must be strictly greater "
                        f"than parent registration timestamp ({parent_timestamp:.4f})."
                    )

                # Rule C04.4 & C01: Claimant authorization policy & Owner-Signed Grant Verification
                parent_claimant = parent_record.get("claimant_id", "").strip()
                if event_type_clean in FORBIDDEN_PARENTAL_CONSENT_EVENTS:
                    if parent_authorization_grant is not None:
                        raise ValueError(
                            f"FORBIDDEN_PARENTAL_CONSENT_EVENT: Event type '{event_type_clean}' represents an adversarial attack "
                            f"and can never convey parental authorization (Finding C01 Resolution)."
                        )
                    is_authorized = False
                elif parent_claimant and claimant.lower() == parent_claimant.lower():
                    is_authorized = True
                else:
                    if parent_authorization_token is not None:
                        raise ValueError(
                            "INSECURE_GRANT_REJECTED: Plain string/hash authorization tokens are vulnerable to forgery. "
                            "Cryptographically signed parent authorization grant (Ed25519) required (Finding C01 Resolution)."
                        )

                    if not parent_authorization_grant:
                        raise ValueError(
                            f"UNAUTHORIZED_DERIVATIVE_CLAIMANT: Cross-claimant derivative from '{parent_claimant}' "
                            f"to '{claimant}' requires authenticated parent authorization grant signed by parent author. "
                            f"Bare caller flag or unsigned token is rejected (Finding C01 Resolution)."
                        )

                    if not isinstance(parent_authorization_grant, dict):
                        raise ValueError("INVALID_GRANT_FORMAT: Parent authorization grant must be a dictionary.")

                    grant_parent_hash = str(parent_authorization_grant.get("parent_asset_sha256", "")).strip().lower()
                    grant_parent_claimant = str(parent_authorization_grant.get("parent_claimant_id", "")).strip()
                    grant_authorized_claimant = str(parent_authorization_grant.get("authorized_claimant_id", "")).strip()
                    grant_nonce = str(parent_authorization_grant.get("nonce", "")).strip().lower()
                    grant_expiry = float(parent_authorization_grant.get("expires_at_epoch", 0.0))
                    grant_action = str(parent_authorization_grant.get("allowed_action", "DERIVATIVE")).strip().upper()
                    owner_pub_pem = parent_authorization_grant.get("owner_public_key_pem", "")
                    owner_sig_hex = parent_authorization_grant.get("owner_signature_hex", "")

                    if event_type_clean in FORBIDDEN_PARENTAL_CONSENT_EVENTS:
                        raise ValueError(
                            f"FORBIDDEN_PARENTAL_CONSENT_EVENT: Event type '{event_type_clean}' represents an adversarial attack "
                            f"and can never convey parental authorization (Finding C01 Resolution)."
                        )

                    if event_type_clean in PERMITTED_DERIVATIVE_EVENT_ALIASES:
                        if grant_action in DISALLOWED_DERIVATIVE_ACTIONS or grant_action not in PERMITTED_DERIVATIVE_ACTIONS:
                            raise ValueError(
                                f"UNAUTHORIZED_GRANT_ACTION: Grant allowed_action '{grant_action}' does not permit "
                                f"registering event '{event_type_clean}' (Finding C01 Resolution). "
                                f"READ_ONLY, LISTEN_ONLY, and unapproved scopes are strictly rejected for all derivative aliases. "
                                f"Permitted derivative actions: {sorted(list(PERMITTED_DERIVATIVE_ACTIONS))}."
                            )
                    else:
                        raise ValueError(
                            f"UNRECOGNIZED_DERIVATIVE_EVENT: Event type '{event_type_clean}' is not recognized for parent authorization."
                        )

                    if grant_nonce in cls._CONSUMED_GRANT_NONCES:
                        raise ValueError(
                            f"PARENT_GRANT_REPLAY_ATTACK: Authorization grant nonce '{grant_nonce}' has already been consumed."
                        )

                    if grant_nonce in cls._REVOKED_GRANTS:
                        raise ValueError(
                            f"PARENT_GRANT_REVOKED: Authorization grant nonce '{grant_nonce}' has been revoked by the owner."
                        )

                    if current_time > grant_expiry:
                        raise ValueError(
                            f"PARENT_GRANT_EXPIRED: Authorization grant expired at {grant_expiry:.2f} (current time: {current_time:.2f})."
                        )

                    if grant_parent_hash != h_parent:
                        raise ValueError(
                            f"INVALID_GRANT_PARENT_HASH: Grant specifies parent '{grant_parent_hash[:8]}..', "
                            f"but target parent is '{h_parent[:8]}..'."
                        )

                    if grant_parent_claimant.lower() != parent_claimant.lower():
                        raise ValueError(
                            f"INVALID_GRANT_PARENT_CLAIMANT: Grant author '{grant_parent_claimant}' "
                            f"does not match registered author '{parent_claimant}'."
                        )

                    if grant_authorized_claimant.lower() != claimant.lower():
                        raise ValueError(
                            f"ALTERED_CLAIMANT_REJECTED: Grant authorizes '{grant_authorized_claimant}', "
                            f"but registration claimant is '{claimant}'."
                        )

                    parent_owner_fp = parent_record.get("owner_public_key_fingerprint")
                    if not parent_owner_fp or parent_owner_fp == "none":
                        if parent_record.get("owner_public_key_pem"):
                            parent_owner_fp = hashlib.sha256(parent_record["owner_public_key_pem"].strip().encode('utf-8')).hexdigest()

                    if not parent_owner_fp or parent_owner_fp == "none":
                        raise ValueError(
                            f"PARENT_OWNER_KEY_NOT_ENROLLED: Parent asset '{h_parent[:8]}..' has no enrolled owner public key. "
                            f"Cross-claimant grants cannot be authenticated against unpinned keys (Finding C01 Resolution)."
                        )

                    if not owner_pub_pem or not owner_sig_hex:
                        raise ValueError("INVALID_GRANT_SIGNATURE: Grant missing owner public key or signature.")

                    grant_key_fp = hashlib.sha256(owner_pub_pem.strip().encode('utf-8')).hexdigest()
                    if grant_key_fp.lower() != parent_owner_fp.lower():
                        raise ValueError(
                            f"UNREGISTERED_OWNER_KEY_REJECTED: Grant was signed with an unpinned key (fingerprint: {grant_key_fp[:8]}..), "
                            f"which does not match the registered owner key for parent asset '{h_parent[:8]}..' "
                            f"(trusted fingerprint: {parent_owner_fp[:8]}..) (Finding C01 Resolution)."
                        )

                    try:
                        owner_pub_key = serialization.load_pem_public_key(owner_pub_pem.strip().encode('utf-8'))
                        expected_grant_payload = (
                            f"CONSENT_GRANT_V2.1:{grant_parent_hash}:{grant_parent_claimant.lower()}:"
                            f"{grant_authorized_claimant.lower()}:{grant_nonce}:{grant_expiry:.4f}:{grant_action}"
                        )
                        owner_pub_key.verify(bytes.fromhex(owner_sig_hex), expected_grant_payload.encode('utf-8'))
                    except Exception as e:
                        raise ValueError(f"GRANT_SIGNATURE_VERIFICATION_FAILED: Owner signature verification failed: {e}")

                    grant_nonce_to_consume = grant_nonce
                    nonce_row_payload = (grant_nonce, time.time(), h_asset, h_parent, claimant)
                    is_authorized = True

            # Validate and derive owner public key fingerprint (Finding C01 Resolution)
            clean_owner_pub_pem = None
            clean_owner_pub_fp = "none"
            if owner_public_key_pem and owner_public_key_pem.strip():
                try:
                    serialization.load_pem_public_key(owner_public_key_pem.strip().encode('utf-8'))
                    clean_owner_pub_pem = owner_public_key_pem.strip()
                    clean_owner_pub_fp = hashlib.sha256(clean_owner_pub_pem.encode('utf-8')).hexdigest()
                except Exception as e:
                    raise ValueError(f"INVALID_OWNER_PUBLIC_KEY: Enrolled owner public key PEM is invalid: {e}")

            # Open single ACID transaction across genesis_assets, consumed_nonces, and hash-chained audit_ledger
            conn = cls._open_db_connection()
            orig_nonce_size: Optional[int] = None
            nonce_existed_before = False
            try:
                conn.execute("BEGIN IMMEDIATE")

                # Re-verify uniqueness inside exclusive DB transaction lock (prevents multi-process race conditions)
                if event_type_clean == "ORIGINAL_WATERMARK_EMBED":
                    row_exists = conn.execute(
                        "SELECT claimant_id FROM genesis_assets WHERE asset_sha256 = ?", (h_asset,)
                    ).fetchone()
                    if row_exists is not None:
                        raise ValueError(
                            f"ORIGINAL_ALREADY_REGISTERED: Asset '{h_asset[:8]}..' already committed to transactional DB by '{row_exists[0]}'."
                        )

                if grant_nonce_to_consume is not None:
                    if conn.execute("SELECT 1 FROM consumed_nonces WHERE nonce = ?", (grant_nonce_to_consume,)).fetchone():
                        raise ValueError(
                            f"PARENT_GRANT_REPLAY_ATTACK: Authorization grant nonce '{grant_nonce_to_consume}' already committed as consumed."
                        )
                    if conn.execute("SELECT 1 FROM revoked_grants WHERE nonce = ?", (grant_nonce_to_consume,)).fetchone():
                        raise ValueError(
                            f"PARENT_GRANT_REVOKED: Authorization grant nonce '{grant_nonce_to_consume}' is revoked."
                        )

                # Monotonic Authority UTC Timestamp guarded against prior ledger timestamp rounding ties
                max_row = conn.execute("SELECT MAX(timestamp_epoch) FROM audit_ledger").fetchone()
                prev_max_epoch = float(max_row[0]) if max_row and max_row[0] is not None else 0.0
                current_time_epoch = time.time()
                if current_time_epoch <= prev_max_epoch + 1e-4:
                    current_time_epoch = prev_max_epoch + 2e-4
                timestamp_iso = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime(current_time_epoch))
                parent_str = h_parent if h_parent else "none"

                auth_flag = "auth:1" if is_authorized else "auth:0"
                if clean_owner_pub_fp != "none":
                    rec_version = "2.2"
                    payload_str = (
                        f"v2.2:{cls.AUTHORITY_NAME}:{h_asset}:{parent_str}:{claimant}:"
                        f"{event_type_clean}:{auth_flag}:{clean_owner_pub_fp}:{current_time_epoch:.4f}"
                    )
                else:
                    rec_version = "2.1"
                    payload_str = (
                        f"v2.1:{cls.AUTHORITY_NAME}:{h_asset}:{parent_str}:{claimant}:"
                        f"{event_type_clean}:{auth_flag}:{current_time_epoch:.4f}"
                    )
                payload_bytes = payload_str.encode('utf-8')
                signature_hex = _AUTHORITY_PRIVATE_KEY.sign(payload_bytes).hex()

                record = {
                    "record_version": rec_version,
                    "authority": cls.AUTHORITY_NAME,
                    "claimant_id": claimant,
                    "asset_sha256": h_asset,
                    "parent_asset_sha256": parent_str,
                    "event_type": event_type_clean,
                    "timestamp_epoch": current_time_epoch,
                    "timestamp_iso": timestamp_iso,
                    "signature_hex": signature_hex,
                    "payload_canonical": payload_str,
                    "authorized_by_parent": is_authorized,
                    "owner_public_key_pem": clean_owner_pub_pem,
                    "owner_public_key_fingerprint": clean_owner_pub_fp,
                }

                last_link = conn.execute(
                    "SELECT seq, entry_sha256 FROM audit_ledger ORDER BY seq DESC LIMIT 1"
                ).fetchone()
                prev_entry_hash = last_link[1] if last_link else ("0" * 64)
                next_seq = (last_link[0] + 1) if last_link else 1
                entry_hash = cls._compute_ledger_entry_sha256(prev_entry_hash, record)

                if event_type_clean == "ORIGINAL_WATERMARK_EMBED":
                    try:
                        conn.execute(
                            "INSERT INTO genesis_assets(asset_sha256, claimant_id, timestamp_epoch, owner_public_key_fingerprint) VALUES (?, ?, ?, ?)",
                            (h_asset, claimant, current_time_epoch, clean_owner_pub_fp),
                        )
                    except sqlite3.IntegrityError:
                        raise ValueError(
                            f"ORIGINAL_ALREADY_REGISTERED: Concurrent genesis conflict for '{h_asset[:8]}..'."
                        )

                if grant_nonce_to_consume is not None and nonce_row_payload is not None:
                    try:
                        conn.execute(
                            "INSERT INTO consumed_nonces(nonce, consumed_at_epoch, asset_sha256, parent_asset_sha256, claimant_id) VALUES (?, ?, ?, ?, ?)",
                            nonce_row_payload,
                        )
                    except sqlite3.IntegrityError:
                        raise ValueError(
                            f"PARENT_GRANT_REPLAY_ATTACK: Concurrent nonce replay conflict for '{grant_nonce_to_consume}'."
                        )

                conn.execute(
                    """INSERT INTO audit_ledger(
                        asset_sha256, parent_asset_sha256, claimant_id, event_type,
                        timestamp_epoch, timestamp_iso, authorized_by_parent,
                        owner_public_key_fingerprint, signature_hex, prev_entry_sha256,
                        entry_sha256, record_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        h_asset,
                        parent_str,
                        claimant,
                        event_type_clean,
                        current_time_epoch,
                        timestamp_iso,
                        1 if is_authorized else 0,
                        clean_owner_pub_fp,
                        signature_hex,
                        prev_entry_hash,
                        entry_hash,
                        json.dumps(record),
                    ),
                )

                # Pre-flight writable probe on derived JSONL mirrors BEFORE committing SQLite transaction
                # (Zero bytes are written prior to conn.commit() so an aborted/failed SQLite commit can NEVER leave an orphan JSONL entry — Finding H05 Resolution)
                if grant_nonce_to_consume is not None:
                    try:
                        CONSUMED_NONCES_PATH.parent.mkdir(parents=True, exist_ok=True)
                        with open(CONSUMED_NONCES_PATH, "a", encoding="utf-8") as f:
                            f.flush()
                    except Exception as io_err:
                        conn.rollback()
                        cls._CONSUMED_GRANT_NONCES.discard(grant_nonce_to_consume)
                        raise IOError(
                            f"NONCE_STORAGE_UNAVAILABLE: Failed to persist consumed grant nonce to durable store: {io_err}. "
                            f"Issuance aborted to prevent grant replay vulnerabilities (Finding C02 Resolution)."
                        )

                try:
                    AUDIT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
                    with open(AUDIT_LOG_PATH, "a", encoding="utf-8") as f:
                        f.flush()
                except Exception as io_err:
                    conn.rollback()
                    if grant_nonce_to_consume is not None:
                        cls._CONSUMED_GRANT_NONCES.discard(grant_nonce_to_consume)
                    cls._REGISTRY.pop(h_asset, None)
                    raise IOError(
                        f"LEDGER_STORAGE_UNAVAILABLE: Failed to append record to durable audit ledger: {io_err}. "
                        f"Issuance aborted to prevent phantom in-memory registration (Finding C03 Resolution)."
                    )

                # Commit authoritative SQLite WAL transaction FIRST (single source of truth, Finding H05)
                conn.commit()
                record["ledger_chain"] = {
                    "seq": next_seq,
                    "prev_entry_sha256": prev_entry_hash,
                    "entry_sha256": entry_hash,
                }
                if grant_nonce_to_consume is not None:
                    cls._CONSUMED_GRANT_NONCES.add(grant_nonce_to_consume)
                if event_type_clean == "ORIGINAL_WATERMARK_EMBED":
                    cls._REGISTRY[h_asset] = record
                else:
                    cls._REGISTRY[h_asset] = record
                cls._REGISTRY_HISTORY.setdefault(h_asset, []).append(record)
            except (ValueError, IOError):
                try:
                    conn.rollback()
                except Exception:
                    pass
                raise
            except Exception as db_err:
                try:
                    conn.rollback()
                except Exception:
                    pass
                raise IOError(f"LEDGER_STORAGE_UNAVAILABLE: Transactional database commit failed: {db_err}")
            finally:
                conn.close()

            # Synchronize derived JSONL export mirrors AFTER authoritative SQLite commit (rebuilt on startup if interrupted)
            try:
                cls._reconcile_jsonl_mirrors_from_sqlite()
            except Exception:
                pass
            return record

    @classmethod
    def get_asset_history(cls, asset_hash: str) -> List[Dict]:
        """
        Returns complete chronological provenance event history for a given asset hash (Finding C01 Resolution).
        Exposes history for dispute arbitration without mutating canonical lookup.
        """
        cls._initialize_registry_from_log()
        return list(cls._REGISTRY_HISTORY.get(asset_hash.strip().lower(), []))

    @classmethod
    def provision_new_authority_key_for_testing(cls) -> Tuple[str, str]:
        """
        Testing helper: Generates and provisions a new authority key pair on local test host.
        Returns (private_key_pem, public_key_pem).
        """
        global _AUTHORITY_PRIVATE_KEY
        new_key = ed25519.Ed25519PrivateKey.generate()
        _AUTHORITY_PRIVATE_KEY = new_key
        try:
            import crypto_provenance as cp
            cp.TSA_PUBLIC_KEY = new_key.public_key()
        except Exception:
            pass

        priv_bytes = new_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        pub_bytes = new_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        with open(KEYSTORE_PATH, "wb") as f:
            f.write(priv_bytes)
        with open(PUBLIC_KEY_PATH, "wb") as f:
            f.write(pub_bytes)

        return priv_bytes.decode('utf-8'), pub_bytes.decode('utf-8')

    @classmethod
    def enroll_owner_identity(
        cls,
        claimant_id: str,
        owner_public_key_pem: str,
        identity_assurance_level: str = "SELF_ASSERTED_LAB_KEY",
        kyc_reference: str = ""
    ) -> Dict[str, Any]:
        """Enrolls or updates a claimant public-key identity binding in transactional SQLite storage."""
        clean_claimant = claimant_id.strip()
        if not clean_claimant:
            raise ValueError("INVALID_CLAIMANT: Claimant ID cannot be empty.")
        clean_pem = owner_public_key_pem.strip()
        serialization.load_pem_public_key(clean_pem.encode("utf-8"))
        fp = hashlib.sha256(clean_pem.encode("utf-8")).hexdigest()
        now_ep = time.time()
        with cls._acquire_tx_lock():
            conn = cls._open_db_connection()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    """INSERT INTO enrolled_identities(
                        owner_public_key_fingerprint, claimant_id, identity_assurance_level, kyc_reference, enrolled_at_epoch
                    ) VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(owner_public_key_fingerprint) DO UPDATE SET
                        claimant_id=excluded.claimant_id,
                        identity_assurance_level=excluded.identity_assurance_level,
                        kyc_reference=excluded.kyc_reference,
                        enrolled_at_epoch=excluded.enrolled_at_epoch""",
                    (fp, clean_claimant, identity_assurance_level.strip().upper(), kyc_reference.strip(), now_ep),
                )
                conn.commit()
            finally:
                conn.close()
        return {
            "owner_public_key_fingerprint": fp,
            "claimant_id": clean_claimant,
            "identity_assurance_level": identity_assurance_level.strip().upper(),
            "kyc_reference": kyc_reference.strip(),
            "enrolled_at_epoch": now_ep,
        }

    @classmethod
    def get_enrolled_identity(cls, owner_public_key_fingerprint: str) -> Optional[Dict[str, Any]]:
        """Looks up enrolled identity metadata for a public key fingerprint."""
        db_path = cls._resolve_db_path()
        if not db_path.exists():
            return None
        conn = cls._open_db_connection(db_path)
        try:
            row = conn.execute(
                "SELECT owner_public_key_fingerprint, claimant_id, identity_assurance_level, kyc_reference, enrolled_at_epoch FROM enrolled_identities WHERE owner_public_key_fingerprint = ?",
                (owner_public_key_fingerprint.strip().lower(),),
            ).fetchone()
            if row is None:
                return None
            return {
                "owner_public_key_fingerprint": row[0],
                "claimant_id": row[1],
                "identity_assurance_level": row[2],
                "kyc_reference": row[3],
                "enrolled_at_epoch": row[4],
            }
        finally:
            conn.close()

    @classmethod
    def verify_ledger_integrity(cls, db_path: Optional[Path] = None) -> Dict[str, Any]:
        """Verifies every SQLite audit_ledger Ed25519 signature, hash chain link, and genesis invariant."""
        target_db = db_path or cls._resolve_db_path()
        pub_key = cls._resolve_trusted_public_key()
        if pub_key is None:
            raise RuntimeError("TRUSTED_AUTHORITY_KEY_REQUIRED: Cannot verify ledger integrity without public key.")
        if not target_db.exists():
            cls._initialize_registry_from_log()
        if not target_db.exists():
            return {
                "status": "EMPTY_LEDGER",
                "entries_verified": 0,
                "consumed_nonces": len(cls._CONSUMED_GRANT_NONCES),
                "revoked_grants": len(cls._REVOKED_GRANTS),
                "head_entry_sha256": "0" * 64,
            }

        conn = cls._open_db_connection(target_db)
        try:
            rows = conn.execute(
                "SELECT seq, prev_entry_sha256, entry_sha256, record_json FROM audit_ledger ORDER BY seq ASC"
            ).fetchall()
            expected_prev = "0" * 64
            for seq, prev_h, entry_h, rec_json in rows:
                rec = json.loads(rec_json)
                if not cls._verify_raw_record_entry(rec, pub_key):
                    raise RuntimeError(f"LEDGER_SIGNATURE_TAMPERED: Entry seq={seq} failed Ed25519 signature verification.")
                recomputed = cls._compute_ledger_entry_sha256(expected_prev, rec)
                if prev_h != expected_prev or entry_h != recomputed:
                    raise RuntimeError(f"LEDGER_HASH_CHAIN_TAMPERED: Hash chain verification failed at seq={seq}.")
                expected_prev = entry_h
            nonce_cnt = conn.execute("SELECT COUNT(*) FROM consumed_nonces").fetchone()[0]
            rev_cnt = conn.execute("SELECT COUNT(*) FROM revoked_grants").fetchone()[0]
            gen_cnt = conn.execute("SELECT COUNT(*) FROM genesis_assets").fetchone()[0]
            return {
                "status": "VERIFIED",
                "entries_verified": len(rows),
                "genesis_assets": gen_cnt,
                "consumed_nonces": nonce_cnt,
                "revoked_grants": rev_cnt,
                "head_entry_sha256": expected_prev,
            }
        finally:
            conn.close()

    @classmethod
    def backup_authority_state(cls, backup_dir: Path) -> Dict[str, Any]:
        """Creates an online consistent SQLite hot backup plus JSONL mirrors and SHA-256 manifest."""
        bdir = Path(backup_dir)
        bdir.mkdir(parents=True, exist_ok=True)
        with cls._acquire_tx_lock():
            cls._initialize_registry_from_log()
            src_db = cls._resolve_db_path()
            dst_db = bdir / "tsa_provenance.db"
            conn_src = cls._open_db_connection(src_db)
            conn_dst = sqlite3.connect(str(dst_db), isolation_level=None)
            try:
                conn_src.backup(conn_dst)
            finally:
                conn_dst.close()
                conn_src.close()

            checksums: Dict[str, str] = {}
            checksums["tsa_provenance.db"] = hashlib.sha256(dst_db.read_bytes()).hexdigest()
            for fname, p in [
                ("tsa_issuance_audit_log.jsonl", Path(AUDIT_LOG_PATH)),
                ("tsa_consumed_grant_nonces.jsonl", Path(CONSUMED_NONCES_PATH)),
                ("tsa_revocations.jsonl", Path(REVOCATIONS_PATH)),
                ("tsa_authority_public_key.pem", Path(PUBLIC_KEY_PATH)),
            ]:
                if p.exists():
                    dest_p = bdir / fname
                    shutil.copy2(p, dest_p)
                    checksums[fname] = hashlib.sha256(dest_p.read_bytes()).hexdigest()

            manifest = {
                "backup_timestamp_iso": time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()),
                "authority_name": cls.AUTHORITY_NAME,
                "files_sha256": checksums,
                "ledger_integrity": cls.verify_ledger_integrity(dst_db),
            }
            (bdir / "backup_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            return manifest

    @classmethod
    def restore_authority_state(cls, backup_dir: Path, verify_integrity: bool = True) -> Dict[str, Any]:
        """Verifies backup SHA-256 manifest and full SQLite hash chain/signatures before atomic restore."""
        bdir = Path(backup_dir)
        manifest_path = bdir / "backup_manifest.json"
        if not manifest_path.exists():
            raise FileNotFoundError(f"BACKUP_MANIFEST_MISSING: Expected {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for fname, expected_sha in manifest.get("files_sha256", {}).items():
            fpath = bdir / fname
            if not fpath.exists():
                raise FileNotFoundError(f"BACKUP_FILE_MISSING: {fname}")
            actual_sha = hashlib.sha256(fpath.read_bytes()).hexdigest()
            if actual_sha != expected_sha:
                raise RuntimeError(f"BACKUP_CHECKSUM_MISMATCH: SHA-256 mismatch for {fname}")

        backup_db = bdir / "tsa_provenance.db"
        if not backup_db.exists():
            raise FileNotFoundError(f"BACKUP_DB_MISSING: {backup_db}")
        if verify_integrity:
            integrity = cls.verify_ledger_integrity(backup_db)
        else:
            integrity = {"status": "SKIPPED"}

        with cls._acquire_tx_lock():
            dst_db = cls._resolve_db_path()
            dst_db.parent.mkdir(parents=True, exist_ok=True)
            tmp_db = dst_db.with_suffix(".restore.tmp")
            conn_bkp = sqlite3.connect(str(backup_db), isolation_level=None)
            conn_tmp = sqlite3.connect(str(tmp_db), isolation_level=None)
            try:
                conn_bkp.backup(conn_tmp)
            finally:
                conn_tmp.close()
                conn_bkp.close()
            os.replace(str(tmp_db), str(dst_db))
            for wal_suffix in ("-wal", "-shm"):
                stale_wal = Path(str(dst_db) + wal_suffix)
                if stale_wal.exists():
                    try:
                        stale_wal.unlink()
                    except Exception:
                        pass

            for fname, target_path in [
                ("tsa_issuance_audit_log.jsonl", Path(AUDIT_LOG_PATH)),
                ("tsa_consumed_grant_nonces.jsonl", Path(CONSUMED_NONCES_PATH)),
                ("tsa_revocations.jsonl", Path(REVOCATIONS_PATH)),
            ]:
                src_p = bdir / fname
                if src_p.exists():
                    shutil.copy2(src_p, target_path)

            cls._initialize_registry_from_log()
            return {"restored": True, "integrity": integrity}

    @staticmethod
    def create_rfc3161_timestamp_request(digest_hex: str, include_nonce: bool = True) -> Dict[str, Any]:
        """
        Builds a standards-compliant RFC 3161 ASN.1 DER TimeStampReq over a SHA-256 digest
        for optional federation with an accredited RFC 3161 TSA server (H02 external clock boundary).
        """
        clean_hex = digest_hex.strip().lower()
        if len(clean_hex) != 64 or not all(c in "0123456789abcdef" for c in clean_hex):
            raise ValueError("INVALID_SHA256_HEX: Expected 64-character SHA-256 hex digest.")
        digest_bytes = bytes.fromhex(clean_hex)

        def _der_len(n: int) -> bytes:
            if n < 0x80:
                return bytes([n])
            b = n.to_bytes((n.bit_length() + 7) // 8, "big")
            return bytes([0x80 | len(b)]) + b

        def _der_tlv(tag: int, val: bytes) -> bytes:
            return bytes([tag]) + _der_len(len(val)) + val

        # AlgorithmIdentifier: SHA-256 OID 2.16.840.1.101.3.4.2.1 + NULL
        oid_sha256 = _der_tlv(0x06, bytes([0x60, 0x86, 0x48, 0x01, 0x65, 0x03, 0x04, 0x02, 0x01]))
        alg_id = _der_tlv(0x30, oid_sha256 + b"\x05\x00")
        hashed_msg = _der_tlv(0x04, digest_bytes)
        msg_imprint = _der_tlv(0x30, alg_id + hashed_msg)
        version = _der_tlv(0x02, b"\x01")
        body = version + msg_imprint
        nonce_int = None
        if include_nonce:
            nonce_raw = os.urandom(8)
            nonce_int = int.from_bytes(nonce_raw, "big")
            body += _der_tlv(0x02, b"\x00" + nonce_raw if (nonce_raw[0] & 0x80) else nonce_raw)
        cert_req = _der_tlv(0x01, b"\xff")  # TRUE
        tsq_der = _der_tlv(0x30, body + cert_req)
        return {
            "rfc": "RFC 3161",
            "hash_algorithm": "SHA-256",
            "digest_hex": clean_hex,
            "nonce": nonce_int,
            "der_hex": tsq_der.hex(),
            "der_length_bytes": len(tsq_der),
        }

    @classmethod
    def get_trust_posture_report(cls) -> Dict[str, Any]:
        """Explicitly delineates implemented transactional controls vs external statutory TSA boundaries."""
        return {
            "storage_engine": "SQLite WAL + Cross-Process FileLock + Append-Only Hash Chain",
            "signature_algorithm": "RFC 8032 Ed25519",
            "atomic_cross_table_transactions": True,
            "replay_and_genesis_db_constraints": True,
            "host_isolation_mode": "Loopback HTTP / Separate Authority Host Supported",
            "rfc3161_request_builder": True,
            "accredited_external_qtsp_enabled": bool(os.environ.get("SECUREAUDIO_RFC3161_URL")),
            "statutory_legal_disclaimer": (
                "Local transactional TSA guarantees internal ACID durability, non-equivocation hash chaining, "
                "and replay resistance for experimental evaluation. Statutory legal title requires an accredited "
                "RFC 3161 QTSP timestamp federation, HSM key custody, and formal KYC identity enrolment."
            ),
        }


class AuthorityHTTPClient:
    """Client interface allowing unprivileged verifiers/creators to talk to an isolated signing host over HTTP."""

    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request_json(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            try:
                err_json = json.loads(err_body)
                msg = err_json.get("error", err_body)
            except Exception:
                msg = err_body
            if e.code == 409 or e.code == 400 or e.code == 403:
                raise ValueError(msg)
            raise RuntimeError(f"AUTHORITY_HTTP_ERROR_{e.code}: {msg}")

    def health(self) -> Dict[str, Any]:
        return self._request_json("GET", "/health")

    def get_public_key_pem(self) -> str:
        return self._request_json("GET", "/public_key")["public_key_pem"]

    def lookup_registered_asset(self, asset_hash: str) -> Optional[Dict[str, Any]]:
        return self._request_json("GET", f"/lookup/{asset_hash.strip().lower()}").get("record")

    def issue_timestamp(self, **kwargs) -> Dict[str, Any]:
        return self._request_json("POST", "/issue", kwargs)

    def revoke_parent_authorization_grant(self, **kwargs) -> Dict[str, Any]:
        return self._request_json("POST", "/revoke", kwargs)

    def verify_integrity(self) -> Dict[str, Any]:
        return self._request_json("GET", "/integrity")


def start_authority_http_server(host: str = "127.0.0.1", port: int = 0) -> Tuple[ThreadingHTTPServer, threading.Thread, str]:
    """Starts an isolated threaded HTTP signing authority host wrapping AuthorityTimestampService."""

    class _AuthorityHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _send_json(self, code: int, obj: Dict[str, Any]):
            body = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            try:
                if self.path == "/health":
                    self._send_json(200, {
                        "status": "OK",
                        "provisioned": AuthorityTimestampService.is_provisioned(),
                        "trust_posture": AuthorityTimestampService.get_trust_posture_report(),
                    })
                elif self.path == "/public_key":
                    self._send_json(200, {"public_key_pem": AuthorityTimestampService.get_public_key_pem()})
                elif self.path == "/integrity":
                    self._send_json(200, AuthorityTimestampService.verify_ledger_integrity())
                elif self.path.startswith("/lookup/"):
                    h = self.path.split("/lookup/", 1)[1]
                    self._send_json(200, {"record": AuthorityTimestampService.lookup_registered_asset(h)})
                else:
                    self._send_json(404, {"error": "NOT_FOUND"})
            except Exception as e:
                self._send_json(500, {"error": str(e)})

        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length) if length > 0 else b"{}"
                data = json.loads(raw.decode("utf-8"))
                if self.path == "/issue":
                    rec = AuthorityTimestampService.issue_timestamp(
                        claimant_id=data.get("claimant_id", ""),
                        asset_hash=data.get("asset_hash", ""),
                        parent_asset_hash=data.get("parent_asset_hash"),
                        event_type=data.get("event_type", "ORIGINAL_WATERMARK_EMBED"),
                        authorized_by_parent=bool(data.get("authorized_by_parent", False)),
                        parent_authorization_grant=data.get("parent_authorization_grant"),
                        parent_authorization_token=data.get("parent_authorization_token"),
                        owner_public_key_pem=data.get("owner_public_key_pem"),
                    )
                    self._send_json(200, rec)
                else:
                    self._send_json(404, {"error": "NOT_FOUND"})
            except ValueError as ve:
                self._send_json(409, {"error": str(ve)})
            except Exception as e:
                self._send_json(500, {"error": str(e)})

    server = ThreadingHTTPServer((host, port), _AuthorityHandler)
    actual_host, actual_port = server.server_address
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://{actual_host}:{actual_port}"
