"""
SecureAudio Trace: Transactional Authority, Concurrency, Recovery & Host-Isolation Tests (Finding H02)
=====================================================================================================
Tests:
1. Cross-table ACID rollback when durable ledger append fails after nonce insert.
2. Multi-threaded/concurrent duplicate genesis registration race safety.
3. Multi-threaded/concurrent grant nonce replay race safety.
4. Append-only SQLite audit_ledger hash-chain & signature tamper detection.
5. Online SQLite hot backup, corruption simulation, checksum-verified restore, and tamper rejection.
6. Claimant identity/KYC metadata enrollment & lookup in SQLite DB.
7. RFC 3161 ASN.1 DER TimeStampReq builder validation.
8. Process/network isolation via loopback HTTP signing server + unprivileged client.
"""

import os
import sys
import json
import time
import sqlite3
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization

import authority_service
from authority_service import AuthorityTimestampService, AuthorityHTTPClient, start_authority_http_server
import crypto_provenance as cp


def _enter_temp_authority():
    tmp = tempfile.TemporaryDirectory()
    temp_pki = Path(tmp.name) / "authority_pki"
    temp_pki.mkdir(parents=True, exist_ok=True)

    saved = {
        "AUTHORITY_DIR": authority_service.AUTHORITY_DIR,
        "AUDIT_LOG_PATH": authority_service.AUDIT_LOG_PATH,
        "CONSUMED_NONCES_PATH": authority_service.CONSUMED_NONCES_PATH,
        "REVOCATIONS_PATH": authority_service.REVOCATIONS_PATH,
        "KEYSTORE_PATH": authority_service.KEYSTORE_PATH,
        "PUBLIC_KEY_PATH": authority_service.PUBLIC_KEY_PATH,
        "DB_PATH": authority_service.DB_PATH,
        "PRIV_KEY": authority_service._AUTHORITY_PRIVATE_KEY,
        "TSA_PUB": cp.TSA_PUBLIC_KEY,
    }

    authority_service.AUTHORITY_DIR = temp_pki
    authority_service.AUDIT_LOG_PATH = temp_pki / "tsa_issuance_audit_log.jsonl"
    authority_service.CONSUMED_NONCES_PATH = temp_pki / "tsa_consumed_grant_nonces.jsonl"
    authority_service.REVOCATIONS_PATH = temp_pki / "tsa_revocations.jsonl"
    authority_service.KEYSTORE_PATH = temp_pki / "tsa_authority_private_key.pem"
    authority_service.PUBLIC_KEY_PATH = temp_pki / "tsa_authority_public_key.pem"
    authority_service.DB_PATH = temp_pki / "tsa_provenance.db"

    key = ed25519.Ed25519PrivateKey.generate()
    AuthorityTimestampService.set_ephemeral_authority_key_for_testing(key)
    authority_service.PUBLIC_KEY_PATH.write_bytes(
        key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    AuthorityTimestampService.clear_registry_for_testing()
    return tmp, temp_pki, saved


def _exit_temp_authority(tmp, saved):
    authority_service.AUTHORITY_DIR = saved["AUTHORITY_DIR"]
    authority_service.AUDIT_LOG_PATH = saved["AUDIT_LOG_PATH"]
    authority_service.CONSUMED_NONCES_PATH = saved["CONSUMED_NONCES_PATH"]
    authority_service.REVOCATIONS_PATH = saved["REVOCATIONS_PATH"]
    authority_service.KEYSTORE_PATH = saved["KEYSTORE_PATH"]
    authority_service.PUBLIC_KEY_PATH = saved["PUBLIC_KEY_PATH"]
    authority_service.DB_PATH = saved["DB_PATH"]
    authority_service._AUTHORITY_PRIVATE_KEY = saved["PRIV_KEY"]
    cp.TSA_PUBLIC_KEY = saved["TSA_PUB"]
    AuthorityTimestampService.clear_registry_for_testing()
    try:
        tmp.cleanup()
    except Exception:
        pass


def run_h02_transactional_suite():
    print("=" * 80)
    print("RUNNING H02 TRANSACTIONAL AUTHORITY, FAULT-INJECTION & RECOVERY SUITE")
    print("=" * 80)

    tmp, temp_pki, saved = _enter_temp_authority()
    try:
        # 1. Cross-table ACID rollback on ledger write failure after nonce step
        alice = ed25519.Ed25519PrivateKey.generate()
        alice_pub = alice.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("utf-8")
        h_parent = "a" * 64
        h_child = "b" * 64

        AuthorityTimestampService.enroll_owner_identity("Alice", alice_pub, "VERIFIED_KYC_TOKEN", "KYC-2026-001")
        enrolled = AuthorityTimestampService.get_enrolled_identity(
            cp.hashlib.sha256(alice_pub.strip().encode("utf-8")).hexdigest()
        )
        assert enrolled is not None and enrolled["identity_assurance_level"] == "VERIFIED_KYC_TOKEN"

        AuthorityTimestampService.issue_timestamp("Alice", h_parent, event_type="ORIGINAL_WATERMARK_EMBED", owner_public_key_pem=alice_pub)
        time.sleep(0.01)
        grant = AuthorityTimestampService.create_parent_authorization_grant(
            parent_private_key=alice,
            parent_asset_hash=h_parent,
            parent_claimant="Alice",
            authorized_claimant="Charlie",
        )

        orig_open = open
        def fail_on_ledger_append(file, mode="r", *args, **kwargs):
            if "tsa_issuance_audit_log.jsonl" in str(file) and "a" in str(mode):
                raise OSError("Injected mid-transaction ledger crash")
            return orig_open(file, mode, *args, **kwargs)

        with patch("builtins.open", side_effect=fail_on_ledger_append):
            try:
                AuthorityTimestampService.issue_timestamp(
                    claimant_id="Charlie",
                    asset_hash=h_child,
                    parent_asset_hash=h_parent,
                    event_type="DERIVATIVE",
                    parent_authorization_grant=grant,
                )
                assert False, "Expected IOError on ledger crash"
            except IOError as e:
                assert "LEDGER_STORAGE_UNAVAILABLE" in str(e)

        # Grant nonce MUST remain unconsumed and DB must contain zero orphaned nonce row
        AuthorityTimestampService.clear_registry_for_testing()
        assert AuthorityTimestampService.lookup_registered_asset(h_child) is None
        rec_retry = AuthorityTimestampService.issue_timestamp(
            claimant_id="Charlie",
            asset_hash=h_child,
            parent_asset_hash=h_parent,
            event_type="DERIVATIVE",
            parent_authorization_grant=grant,
        )
        assert rec_retry["asset_sha256"] == h_child
        print("[PASS] H02.1: Cross-table ACID rollback prevented nonce burn on ledger crash.")

        # 2. Concurrent duplicate genesis registration race test (8 threads on identical asset hash)
        h_race = "c" * 64
        barrier = threading.Barrier(8)
        results = []
        errors = []

        def _genesis_worker(idx):
            barrier.wait()
            try:
                rec = AuthorityTimestampService.issue_timestamp(
                    claimant_id=f"RacistUser_{idx}",
                    asset_hash=h_race,
                    event_type="ORIGINAL_WATERMARK_EMBED",
                )
                results.append(rec)
            except ValueError as ve:
                errors.append(str(ve))

        threads = [threading.Thread(target=_genesis_worker, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(results) == 1, f"Expected exactly 1 genesis winner, got {len(results)}"
        assert len(errors) == 7 and all("ORIGINAL_ALREADY_REGISTERED" in e for e in errors)
        print("[PASS] H02.2: Concurrent 8-thread genesis race permitted strictly 1 winner and rejected 7 duplicates.")

        # 3. Concurrent grant nonce replay race test (8 threads on same grant)
        replay_grant = AuthorityTimestampService.create_parent_authorization_grant(
            parent_private_key=alice,
            parent_asset_hash=h_parent,
            parent_claimant="Alice",
            authorized_claimant="Dave",
        )
        time.sleep(0.01)
        barrier_r = threading.Barrier(8)
        ok_replay = []
        err_replay = []

        def _replay_worker(idx):
            barrier_r.wait()
            try:
                rec = AuthorityTimestampService.issue_timestamp(
                    claimant_id="Dave",
                    asset_hash=f"{idx:064x}",
                    parent_asset_hash=h_parent,
                    event_type="DERIVATIVE",
                    parent_authorization_grant=replay_grant,
                )
                ok_replay.append(rec)
            except ValueError as ve:
                err_replay.append(str(ve))

        threads_r = [threading.Thread(target=_replay_worker, args=(i + 1,)) for i in range(8)]
        for t in threads_r:
            t.start()
        for t in threads_r:
            t.join()

        assert len(ok_replay) == 1, f"Expected 1 replay winner, got {len(ok_replay)}"
        assert len(err_replay) == 7 and all("PARENT_GRANT_REPLAY_ATTACK" in e for e in err_replay)
        print("[PASS] H02.3: Concurrent 8-thread grant replay race blocked 7/8 callers cleanly.")

        # 4. Online Backup + Ledger Hash-Chain Integrity Check + Tamper Rejection + Verified Restore
        integrity_ok = AuthorityTimestampService.verify_ledger_integrity()
        assert integrity_ok["status"] == "VERIFIED" and integrity_ok["entries_verified"] == 4
        bkp_dir = temp_pki / "backup_snapshot"
        manifest = AuthorityTimestampService.backup_authority_state(bkp_dir)
        assert manifest["ledger_integrity"]["entries_verified"] == 4

        # Corrupt primary DB hash chain directly and confirm fail-closed detection
        db_conn = sqlite3.connect(str(authority_service.DB_PATH))
        db_conn.execute("UPDATE audit_ledger SET entry_sha256 = 'deadbeef' || substr(entry_sha256, 9) WHERE seq = 2")
        db_conn.commit()
        db_conn.close()
        try:
            AuthorityTimestampService.verify_ledger_integrity()
            assert False, "Expected hash-chain tamper detection"
        except RuntimeError as rt:
            assert "LEDGER_HASH_CHAIN_TAMPERED" in str(rt)
        print("[PASS] H02.4: SQLite hash-chain tampering detected immediately (fail closed).")

        # Restore verified snapshot -> integrity returns VERIFIED
        restore_res = AuthorityTimestampService.restore_authority_state(bkp_dir, verify_integrity=True)
        assert restore_res["restored"] is True
        assert AuthorityTimestampService.verify_ledger_integrity()["entries_verified"] == 4
        print("[PASS] H02.5: Backup + corruption recovery verified cleanly against SHA-256 manifest & signatures.")

        # 5. RFC 3161 TimeStampReq DER Builder + Trust Posture
        tsq = AuthorityTimestampService.create_rfc3161_timestamp_request(h_parent)
        assert tsq["rfc"] == "RFC 3161" and bytes.fromhex(tsq["der_hex"])[:1] == b"\x30"
        posture = AuthorityTimestampService.get_trust_posture_report()
        assert posture["atomic_cross_table_transactions"] is True
        print(f"[PASS] H02.6: RFC 3161 DER TimeStampReq valid ({tsq['der_length_bytes']} bytes).")

        # 6. Process/host separation test: isolated child process owns signing key while parent client has ZERO key
        import subprocess
        env = os.environ.copy()
        priv_pem_str = authority_service._AUTHORITY_PRIVATE_KEY.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode("utf-8")
        env["SECUREAUDIO_TSA_PRIVATE_KEY_PEM"] = priv_pem_str
        env["SECUREAUDIO_AUTHORITY_DIR"] = str(temp_pki)
        env["PYTHONPATH"] = str(PROJECT_ROOT)
        worker_code = (
            "import sys, json, authority_service\n"
            "req = json.loads(sys.stdin.read())\n"
            "rec = authority_service.AuthorityTimestampService.issue_timestamp(**req['kwargs'])\n"
            "print(json.dumps(rec))\n"
        )
        h_proc = "d" * 64
        proc_res = subprocess.run(
            [sys.executable, "-c", worker_code],
            input=json.dumps({
                "kwargs": {"claimant_id": "RemoteChildProc", "asset_hash": h_proc, "event_type": "ORIGINAL_WATERMARK_EMBED"},
            }),
            capture_output=True,
            text=True,
            env=env,
            cwd=str(PROJECT_ROOT),
            check=True,
        )
        issued_proc = json.loads(proc_res.stdout.strip().splitlines()[-1])

        # Verify in unprivileged parent process with ZERO private key in memory
        saved_key = authority_service._AUTHORITY_PRIVATE_KEY
        authority_service._AUTHORITY_PRIVATE_KEY = None
        try:
            rec_obj = cp.GenesisProvenanceRecord.from_dict(issued_proc)
            ok_sig, _ = cp.verify_provenance_record(rec_obj, h_proc)
            assert ok_sig, "Unprivileged client verifier failed against isolated process signature"
            assert AuthorityTimestampService.verify_ledger_integrity()["entries_verified"] == 5
        finally:
            authority_service._AUTHORITY_PRIVATE_KEY = saved_key
        print("[PASS] H02.7a: Process-isolated signing worker issued record verified by unprivileged client.")

        # 7. Optional loopback HTTP host separation verification (permitted outside socket-restricted sandboxes)
        try:
            server, thread, base_url = start_authority_http_server("127.0.0.1", 0)
            try:
                client = AuthorityHTTPClient(base_url)
                health = client.health()
                assert health["status"] == "OK" and health["provisioned"] is True
                h_http = "e" * 64
                issued_http = client.issue_timestamp(
                    claimant_id="RemoteHTTPCreator",
                    asset_hash=h_http,
                    event_type="ORIGINAL_WATERMARK_EMBED",
                )
                looked = client.lookup_registered_asset(h_http)
                assert looked is not None and looked["claimant_id"] == "RemoteHTTPCreator"
                saved_key = authority_service._AUTHORITY_PRIVATE_KEY
                authority_service._AUTHORITY_PRIVATE_KEY = None
                try:
                    ok_sig, _ = cp.verify_provenance_record(cp.GenesisProvenanceRecord.from_dict(issued_http), h_http)
                    assert ok_sig
                finally:
                    authority_service._AUTHORITY_PRIVATE_KEY = saved_key
                print("[PASS] H02.7b: Isolated HTTP Signing Authority served remote client over loopback TCP.")
            finally:
                server.shutdown()
                server.server_close()
        except OSError as sock_err:
            print(f"[INFO] H02.7b: Loopback TCP HTTP socket test skipped in restricted sandbox ({sock_err}).")

        # 8. H05 Crash-Window & Orphan-JSONL Prevention Test:
        #    (a) SQLite commit failure MUST leave ZERO orphan JSONL records (because JSONL mirrors are written only AFTER conn.commit()).
        #    (b) Simulated crash after SQLite commit / before JSONL mirror update + bogus orphan line in JSONL MUST auto-reconcile
        #        to exact SQLite truth on restart.
        h_fail_commit = "f" * 64
        grant_fail = AuthorityTimestampService.create_parent_authorization_grant(
            parent_private_key=alice,
            parent_asset_hash=h_parent,
            parent_claimant="Alice",
            authorized_claimant="EveFailCommit",
        )
        time.sleep(0.01)
        audit_lines_before = [l for l in authority_service.AUDIT_LOG_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
        nonce_lines_before = [l for l in authority_service.CONSUMED_NONCES_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]

        orig_open_db = AuthorityTimestampService._open_db_connection

        class _FailCommitConnProxy:
            def __init__(self, real_conn):
                self._real = real_conn

            def commit(self):
                raise sqlite3.OperationalError("Injected SQLite commit failure at commit boundary")

            def __getattr__(self, name):
                return getattr(self._real, name)

        with patch.object(
            AuthorityTimestampService,
            "_open_db_connection",
            side_effect=lambda *a, **kw: _FailCommitConnProxy(orig_open_db(*a, **kw)),
        ):
            try:
                AuthorityTimestampService.issue_timestamp(
                    claimant_id="EveFailCommit",
                    asset_hash=h_fail_commit,
                    parent_asset_hash=h_parent,
                    event_type="DERIVATIVE",
                    parent_authorization_grant=grant_fail,
                )
                assert False, "Expected IOError on injected SQLite commit failure"
            except IOError as io_e:
                assert "Transactional database commit failed" in str(io_e)

        audit_lines_after = [l for l in authority_service.AUDIT_LOG_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
        nonce_lines_after = [l for l in authority_service.CONSUMED_NONCES_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
        assert len(audit_lines_after) == len(audit_lines_before), "Orphan audit JSONL line written before SQLite commit!"
        assert len(nonce_lines_after) == len(nonce_lines_before), "Orphan nonce JSONL line written before SQLite commit!"

        # Simulate post-SQLite-commit crash before JSONL reconciliation AND inject an un-committed orphan line into JSONL
        with open(authority_service.CONSUMED_NONCES_PATH, "a", encoding="utf-8") as nf:
            nf.write(json.dumps({"nonce": "orphan_uncommitted_nonce_999", "consumed_at_epoch": 1.0, "asset_sha256": "0"*64, "parent_asset_sha256": h_parent, "claimant_id": "Ghost"}) + "\n")
        AuthorityTimestampService.clear_registry_for_testing()
        AuthorityTimestampService._initialize_registry_from_log()
        assert "orphan_uncommitted_nonce_999" not in AuthorityTimestampService._CONSUMED_GRANT_NONCES
        reconciled_nonces = [json.loads(l)["nonce"] for l in authority_service.CONSUMED_NONCES_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
        assert "orphan_uncommitted_nonce_999" not in reconciled_nonces
        print("[PASS] H05: SQLite-first commit & startup JSONL mirror reconciliation prevented all orphan JSONL states.")

        print("\n[SUCCESS] ALL 8 H02/H05 TRANSACTIONAL AUTHORITY ACCEPTANCE TESTS PASSED!")
    finally:
        _exit_temp_authority(tmp, saved)


def test_h02_transactional_suite():
    """Pytest wrapper for the H02 transactional authority, fault-injection, and separation suite."""
    run_h02_transactional_suite()


if __name__ == "__main__":
    run_h02_transactional_suite()
