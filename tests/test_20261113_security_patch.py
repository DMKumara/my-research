"""
SecureAudio Trace: Security Patch Acceptance Test Suite (13 November 2026)
==========================================================================
Validates 100% Closure of All Critical & High Provenance Security Findings:
- Test 1: Duplicate Genesis Registration Rejection & Genesis Immutability (C01)
- Test 2: Legacy Signature Downgrade & Owner-Key Forgery Rejection (C02)
- Test 3: Authority Registry Fail-Closed Initialization on Missing Key (H01)
- Test 4: Consent Policy: READ_ONLY Action Scope Rejected for Derivatives (Finding C01)
- Test 5: Nonce Persistence Failure Fails Closed & Transactional Rollback (C02.4)
- Test 6: Revocation Persistence Failure Fails Closed & Transactional Rollback (C02.4)
- Test 7: Audit Ledger Persistence Failure Fails Closed & Registry Eviction (C03.2)

Fully isolated: Uses temporary directory so zero persistent application records are modified.
"""

import sys
import os
import time
import json
import hashlib
import tempfile
import shutil
import contextlib
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization
import crypto_provenance as cp
import authority_service
from authority_service import AuthorityTimestampService

_PATCH_ISOLATED_ENV = False


@contextlib.contextmanager
def isolated_patch_authority_env():
    """Redirects all authority globals & SQLite DB_PATH into an ephemeral temp directory."""
    global _PATCH_ISOLATED_ENV
    if _PATCH_ISOLATED_ENV:
        yield Path(authority_service.AUTHORITY_DIR)
        return

    pki_dir = PROJECT_ROOT / "outputs" / "authority_pki"
    temp_dir = tempfile.TemporaryDirectory()
    temp_pki = Path(temp_dir.name) / "authority_pki"
    temp_pki.mkdir(parents=True, exist_ok=True)
    if pki_dir.exists():
        for item in pki_dir.iterdir():
            if item.is_dir():
                shutil.copytree(item, temp_pki / item.name)
            else:
                shutil.copy2(item, temp_pki / item.name)

    orig_audit_log = authority_service.AUDIT_LOG_PATH
    orig_consumed_nonces = authority_service.CONSUMED_NONCES_PATH
    orig_revocations = authority_service.REVOCATIONS_PATH
    orig_keystore = authority_service.KEYSTORE_PATH
    orig_public_key = authority_service.PUBLIC_KEY_PATH
    orig_auth_dir = authority_service.AUTHORITY_DIR
    orig_db_path = getattr(authority_service, "DB_PATH", None)
    orig_key = authority_service._AUTHORITY_PRIVATE_KEY
    orig_pub = cp.TSA_PUBLIC_KEY

    authority_service.AUTHORITY_DIR = temp_pki
    authority_service.AUDIT_LOG_PATH = temp_pki / "tsa_issuance_audit_log.jsonl"
    authority_service.CONSUMED_NONCES_PATH = temp_pki / "tsa_consumed_grant_nonces.jsonl"
    authority_service.REVOCATIONS_PATH = temp_pki / "tsa_revocations.jsonl"
    authority_service.KEYSTORE_PATH = temp_pki / "tsa_authority_private_key.pem"
    authority_service.PUBLIC_KEY_PATH = temp_pki / "tsa_authority_public_key.pem"
    if orig_db_path is not None:
        authority_service.DB_PATH = temp_pki / "tsa_provenance.db"

    test_authority_key = ed25519.Ed25519PrivateKey.generate()
    AuthorityTimestampService.set_ephemeral_authority_key_for_testing(test_authority_key)
    cp.TSA_PUBLIC_KEY = test_authority_key.public_key()
    AuthorityTimestampService.clear_registry_for_testing()

    _PATCH_ISOLATED_ENV = True
    try:
        yield temp_pki
    finally:
        _PATCH_ISOLATED_ENV = False
        authority_service.AUTHORITY_DIR = orig_auth_dir
        authority_service.AUDIT_LOG_PATH = orig_audit_log
        authority_service.CONSUMED_NONCES_PATH = orig_consumed_nonces
        authority_service.REVOCATIONS_PATH = orig_revocations
        authority_service.KEYSTORE_PATH = orig_keystore
        authority_service.PUBLIC_KEY_PATH = orig_public_key
        if orig_db_path is not None:
            authority_service.DB_PATH = orig_db_path
        authority_service._AUTHORITY_PRIVATE_KEY = orig_key
        cp.TSA_PUBLIC_KEY = orig_pub
        AuthorityTimestampService.clear_registry_for_testing()
        try:
            temp_dir.cleanup()
        except Exception:
            pass


try:
    import pytest

    @pytest.fixture(autouse=True)
    def _pytest_isolated_patch_fixture():
        with isolated_patch_authority_env():
            yield
except ImportError:
    pass


def test_1_duplicate_genesis_registration_rejected():
    """Test 1 (C01): Second original registration for the same hash must strictly fail."""
    print("\n[TEST 1] Duplicate Genesis Registration Rejection (Finding C01)...")
    h_asset = hashlib.sha256(f"asset_test1_{time.time()}".encode("utf-8")).hexdigest()
    owner_alice = ed25519.Ed25519PrivateKey.generate()
    alice_pem = owner_alice.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("utf-8").strip()
    alice_fp = hashlib.sha256(alice_pem.encode("utf-8")).hexdigest()

    rec_alice = AuthorityTimestampService.issue_timestamp(
        claimant_id="Alice",
        asset_hash=h_asset,
        event_type="ORIGINAL_WATERMARK_EMBED",
        owner_public_key_pem=alice_pem
    )
    assert rec_alice["claimant_id"] == "Alice"
    assert rec_alice["owner_public_key_fingerprint"] == alice_fp

    # Bob attempts duplicate registration
    owner_bob = ed25519.Ed25519PrivateKey.generate()
    bob_pem = owner_bob.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("utf-8").strip()

    try:
        AuthorityTimestampService.issue_timestamp(
            claimant_id="Bob",
            asset_hash=h_asset,
            event_type="ORIGINAL_WATERMARK_EMBED",
            owner_public_key_pem=bob_pem
        )
        assert False, "CRITICAL FLAW: Duplicate original registration was allowed!"
    except ValueError as e:
        assert "ORIGINAL_ALREADY_REGISTERED" in str(e)
        print(f"  [PASS] Duplicate registration strictly rejected: {e}")

    # Canonical lookup still returns Alice
    canonical = AuthorityTimestampService.lookup_registered_asset(h_asset)
    assert canonical["claimant_id"] == "Alice"
    print("  [PASS] Canonical registry immutable: Alice retained as genesis registrant.")


def test_2_legacy_signature_downgrade_and_owner_key_forgery():
    """Test 2 (C02): Cross-version signature fallback strictly eliminated."""
    print("\n[TEST 2] Legacy Signature Downgrade & Owner-Key Forgery Rejection (Finding C02)...")
    h_asset = hashlib.sha256(b"legacy_asset_test2").hexdigest()
    rec = cp.GenesisProvenanceRecord(
        record_version="2.1",
        claimant_id="Alice",
        asset_sha256=h_asset,
        parent_asset_sha256="none",
        event_type="ORIGINAL_WATERMARK_EMBED",
        timestamp_epoch=1700000000.0,
        authorized_by_parent=True,
        signature_hex=""
    )
    sig_hex = authority_service._AUTHORITY_PRIVATE_KEY.sign(rec.payload_bytes()).hex()
    rec.signature_hex = sig_hex
    assert rec.verify_signature(), "Genuine v2.1 signature must verify!"

    # Attacker mutates version to 2.2 and injects forged owner key
    attacker_key = ed25519.Ed25519PrivateKey.generate()
    attacker_fp = hashlib.sha256(
        attacker_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
    ).hexdigest()

    rec_tampered = cp.GenesisProvenanceRecord(
        record_version="2.2",
        claimant_id="Alice",
        asset_sha256=h_asset,
        parent_asset_sha256="none",
        event_type="ORIGINAL_WATERMARK_EMBED",
        timestamp_epoch=1700000000.0,
        authorized_by_parent=True,
        signature_hex=sig_hex,
        owner_public_key_fingerprint=attacker_fp
    )
    assert not rec_tampered.verify_signature(), "CRITICAL FLAW: Forged v2.2 with v2.1 signature verified!"
    print("  [PASS] Tampered v2.2 record with forged owner key strictly rejected by verify_signature().")

    valid, msg = cp.verify_provenance_record(rec_tampered, h_asset)
    assert not valid
    print(f"  [PASS] Direct provenance verification strictly rejected: {msg}")


def test_3_registry_fails_closed_when_key_missing():
    """Test 3 (H01): Registry initialization strictly fails closed when trust key is missing."""
    print("\n[TEST 3] Fail-Closed Registry Initialization on Missing Key (Finding H01)...")
    fake_log = authority_service.AUTHORITY_DIR / "test_missing_key_log.jsonl"
    fake_rec = {
        "record_version": "2.2",
        "authority": AuthorityTimestampService.AUTHORITY_NAME,
        "claimant_id": "Fake",
        "asset_sha256": "1" * 64,
        "parent_asset_sha256": "none",
        "event_type": "ORIGINAL_WATERMARK_EMBED",
        "timestamp_epoch": time.time(),
        "timestamp_iso": "2026-11-13 00:00:00 UTC",
        "signature_hex": "00" * 64,
        "authorized_by_parent": True
    }
    fake_log.write_text(json.dumps(fake_rec) + "\n", encoding="utf-8")

    non_key = authority_service.AUTHORITY_DIR / "non_key.pem"
    with patch.object(authority_service, "_AUTHORITY_PRIVATE_KEY", None), \
         patch.object(authority_service, "PUBLIC_KEY_PATH", non_key), \
         patch.object(authority_service, "AUDIT_LOG_PATH", fake_log):
        try:
            AuthorityTimestampService._initialize_registry_from_log()
            assert False, "CRITICAL FLAW: Registry loaded records without trusted public key!"
        except RuntimeError as e:
            assert "TRUSTED_AUTHORITY_KEY_REQUIRED" in str(e)
            assert len(AuthorityTimestampService._REGISTRY) == 0
            print(f"  [PASS] Registry initialization failed closed with missing key: {e}")

    if fake_log.exists():
        fake_log.unlink()


def test_4_consent_policy_read_only_rejected():
    """Test 4: READ_ONLY action scope grant cannot convey derivative or overwrite rights."""
    print("\n[TEST 4] Consent Policy: READ_ONLY Scope Rejected for Derivatives...")
    h_parent = hashlib.sha256(f"parent_test4_{time.time()}".encode("utf-8")).hexdigest()
    owner_alice = ed25519.Ed25519PrivateKey.generate()
    alice_pem = owner_alice.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("utf-8").strip()

    AuthorityTimestampService.issue_timestamp(
        claimant_id="Alice",
        asset_hash=h_parent,
        event_type="ORIGINAL_WATERMARK_EMBED",
        owner_public_key_pem=alice_pem
    )

    # Alice creates a READ_ONLY grant for Mallory
    grant_mallory = AuthorityTimestampService.create_parent_authorization_grant(
        parent_private_key=owner_alice,
        parent_asset_hash=h_parent,
        parent_claimant="Alice",
        authorized_claimant="Mallory",
        allowed_action="READ_ONLY"
    )

    # Mallory attempts to create a derivative using the READ_ONLY grant
    h_child = hashlib.sha256(f"child_test4_{time.time()}".encode("utf-8")).hexdigest()
    try:
        AuthorityTimestampService.issue_timestamp(
            claimant_id="Mallory",
            asset_hash=h_child,
            event_type="DERIVATIVE",
            parent_asset_hash=h_parent,
            parent_authorization_grant=grant_mallory
        )
        assert False, "CRITICAL FLAW: READ_ONLY grant was accepted for derivative creation!"
    except ValueError as e:
        assert "UNAUTHORIZED_GRANT_ACTION" in str(e) or "DISALLOWED_GRANT_ACTION" in str(e)
        print(f"  [PASS] READ_ONLY scope strictly rejected for derivative creation: {e}")


def test_5_nonce_storage_failure_fails_closed():
    """Test 5 (C02.4): Storage failure during nonce persistence fails closed and rolls back."""
    print("\n[TEST 5] Nonce Persistence Failure Fails Closed & Transactional Rollback...")
    h_parent = hashlib.sha256(f"parent_test5_{time.time()}".encode("utf-8")).hexdigest()
    owner_alice = ed25519.Ed25519PrivateKey.generate()
    alice_pem = owner_alice.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("utf-8").strip()

    AuthorityTimestampService.issue_timestamp(
        claimant_id="Alice",
        asset_hash=h_parent,
        event_type="ORIGINAL_WATERMARK_EMBED",
        owner_public_key_pem=alice_pem
    )

    grant_bob = AuthorityTimestampService.create_parent_authorization_grant(
        parent_private_key=owner_alice,
        parent_asset_hash=h_parent,
        parent_claimant="Alice",
        authorized_claimant="Bob",
        allowed_action="DERIVATIVE"
    )
    nonce = grant_bob["nonce"]

    orig_open = open
    def mock_open_nonce_err(file, mode="r", *args, **kwargs):
        if "tsa_consumed_grant_nonces" in str(file) and "a" in mode:
            raise OSError("Simulated disk write error on consumed nonces.")
        return orig_open(file, mode, *args, **kwargs)

    h_child = hashlib.sha256(f"child_test5_{time.time()}".encode("utf-8")).hexdigest()
    with patch("builtins.open", side_effect=mock_open_nonce_err):
        try:
            AuthorityTimestampService.issue_timestamp(
                claimant_id="Bob",
                asset_hash=h_child,
                event_type="DERIVATIVE",
                parent_asset_hash=h_parent,
                parent_authorization_grant=grant_bob
            )
            assert False, "CRITICAL FLAW: Issuance succeeded despite nonce storage error!"
        except (RuntimeError, IOError, OSError) as e:
            assert "NONCE_STORAGE_UNAVAILABLE" in str(e)
            assert nonce not in AuthorityTimestampService._CONSUMED_GRANT_NONCES
            print(f"  [PASS] Nonce failure failed closed and rolled back in-memory state: {e}")


def test_6_revocation_storage_failure_fails_closed():
    """Test 6 (C02.4): Storage failure during revocation persistence fails closed and rolls back."""
    print("\n[TEST 6] Revocation Persistence Failure Fails Closed & Transactional Rollback...")
    h_parent = hashlib.sha256(f"parent_test6_{time.time()}".encode("utf-8")).hexdigest()
    owner_alice = ed25519.Ed25519PrivateKey.generate()
    alice_pem = owner_alice.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode("utf-8").strip()

    AuthorityTimestampService.issue_timestamp(
        claimant_id="Alice",
        asset_hash=h_parent,
        event_type="ORIGINAL_WATERMARK_EMBED",
        owner_public_key_pem=alice_pem
    )

    nonce = hashlib.sha256(f"nonce_test6_{time.time()}".encode("utf-8")).hexdigest()[:32]
    orig_open = open
    def mock_open_rev_err(file, mode="r", *args, **kwargs):
        if "tsa_revocations" in str(file) and "a" in mode:
            raise OSError("Simulated disk write error on revocations.")
        return orig_open(file, mode, *args, **kwargs)

    with patch("builtins.open", side_effect=mock_open_rev_err):
        try:
            AuthorityTimestampService.revoke_parent_authorization_grant(
                parent_private_key=owner_alice,
                parent_asset_hash=h_parent,
                nonce=nonce
            )
            assert False, "CRITICAL FLAW: Revocation succeeded despite disk failure!"
        except (RuntimeError, IOError, OSError) as e:
            assert "REVOCATION_STORAGE_UNAVAILABLE" in str(e)
            assert nonce not in AuthorityTimestampService._REVOKED_GRANTS
            print(f"  [PASS] Revocation failure failed closed and rolled back in-memory state: {e}")


def test_7_audit_ledger_storage_failure_fails_closed():
    """Test 7 (C03.2): Storage failure during audit ledger append fails closed and evicts."""
    print("\n[TEST 7] Audit Ledger Persistence Failure Fails Closed & Registry Eviction...")
    h_asset = hashlib.sha256(f"asset_test7_{time.time()}".encode("utf-8")).hexdigest()
    orig_open = open
    def mock_open_ledger_err(file, mode="r", *args, **kwargs):
        if "tsa_issuance_audit_log" in str(file) and "a" in mode:
            raise OSError("Simulated disk write error on audit ledger.")
        return orig_open(file, mode, *args, **kwargs)

    with patch("builtins.open", side_effect=mock_open_ledger_err):
        try:
            AuthorityTimestampService.issue_timestamp(
                claimant_id="TestAuthor",
                asset_hash=h_asset,
                event_type="ORIGINAL_WATERMARK_EMBED"
            )
            assert False, "CRITICAL FLAW: Issuance succeeded despite audit ledger write error!"
        except (RuntimeError, IOError, OSError) as e:
            assert "LEDGER_STORAGE_UNAVAILABLE" in str(e)
            assert h_asset not in AuthorityTimestampService._REGISTRY
            print(f"  [PASS] Ledger failure failed closed and phantom record evicted: {e}")


def main():
    print("=" * 80)
    print("RUNNING SECUREAUDIO TRACE SECURITY PATCH ACCEPTANCE SUITE (7 TESTS)")
    print("=" * 80)

    # Isolate entire run in temporary directory (Finding H01 Resolution)
    pki_dir = PROJECT_ROOT / "outputs" / "authority_pki"
    before_hashes = {f.name: (f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()) for f in pki_dir.glob("*.jsonl")}

    with isolated_patch_authority_env():
        test_1_duplicate_genesis_registration_rejected()
        test_2_legacy_signature_downgrade_and_owner_key_forgery()
        test_3_registry_fails_closed_when_key_missing()
        test_4_consent_policy_read_only_rejected()
        test_5_nonce_storage_failure_fails_closed()
        test_6_revocation_storage_failure_fails_closed()
        test_7_audit_ledger_storage_failure_fails_closed()

        print("\n" + "=" * 80)
        print("ALL 7 SECURITY PATCH TESTS PASSED 100%!")
        print("=" * 80)

    after_hashes = {f.name: (f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()) for f in pki_dir.glob("*.jsonl")}
    assert before_hashes == after_hashes, f"H01 VIOLATION: Packaged authority files modified!\nBefore: {before_hashes}\nAfter: {after_hashes}"
    print("[H01 VERIFIED] Zero byte changes to packaged authority files confirmed!")


if __name__ == "__main__":
    main()
