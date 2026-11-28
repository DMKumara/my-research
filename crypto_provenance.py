"""
SecureAudio Trace: Cryptographic Provenance & Dual-Watermark Dispute Arbiter
=============================================================================
Implementation adhering strictly to Independent QA Re-Audit (02 Nov 2026):
- Addresses C01: Verifies strictly using pinned Authority Public Key. No private key capability in client.
- Addresses C02: Eliminates keyword substring heuristics; requires pre-existing registered records.
- Addresses C03: Strictly verifies canonical v2 payload binding all fields (version, authority, asset,
  parent, claimant, event, timestamp). Legacy v1 fallback is completely eliminated to prevent unsigned
  field manipulation.
- Addresses C04: Enforces parentage validation, strict chronological causality (child > parent),
  rejects self-parenting, validates allowed event types, and validates claimant authorization.
- Addresses H01: Single positive watermark without valid provenance NEVER grants ownership.
- Addresses H02/H08: Calibrated M=6 multi-hypothesis threshold tau = 4.05 across all arbitration logic.
- Addresses M03: Labels results as simulated local experimental authority (RFC 8032 Ed25519).
"""

import time
import json
import hashlib
from typing import Dict, Optional, Tuple, Any, List, Union
from pathlib import Path
from enum import Enum
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization

# ---------------------------------------------------------------------------
# 1. Pinned Authority Public Key (Pure Client-Side Verifier - Zero Private Keys)
# ---------------------------------------------------------------------------
# Addresses Finding C01: Rotated Authority Public Key matching authority_service
PINNED_AUTHORITY_PUBLIC_KEY_PEM = (
    "-----BEGIN PUBLIC KEY-----\n"
    "MCowBQYDK2VwAyEA6WIUuxYm8oJG2KG7wFSrqVXh0ucacXf2V9JUDM0VKIE=\n"
    "-----END PUBLIC KEY-----\n"
)

try:
    TSA_PUBLIC_KEY = serialization.load_pem_public_key(
        PINNED_AUTHORITY_PUBLIC_KEY_PEM.encode('utf-8')
    )
except Exception as _e:
    TSA_PUBLIC_KEY = None

TSA_PUBLIC_KEY_PEM = PINNED_AUTHORITY_PUBLIC_KEY_PEM

# Global Unified Calibrated Detection Threshold (Addresses H01, H02, H06)
CALIBRATED_DETECTION_THRESHOLD = 4.05

# Allowed derivative event types (Addresses Finding C03 & C04)
ALLOWED_DERIVATIVE_EVENT_TYPES = {
    "DERIVATIVE",
    "DERIVATIVE_OR_OVERWRITE",
    "DERIVATIVE_MODIFICATION",
    "AUDIO_DERIVATIVE",
    "OVERWRITE_ATTACK"
}


class ArbitrationStatus(str, Enum):
    RESOLVED_BY_CHRONOLOGY = "RESOLVED_BY_CHRONOLOGY"
    RESOLVED_BY_PROVENANCE = "RESOLVED_BY_PROVENANCE"
    SINGLE_WATERMARK_VERIFIED = "SINGLE_WATERMARK_VERIFIED"
    WATERMARK_DETECTED_PROVENANCE_UNVERIFIED = "WATERMARK_DETECTED_PROVENANCE_UNVERIFIED"
    COLLISION_UNRESOLVED = "COLLISION_DETECTED; OWNER_UNRESOLVED"
    NO_VALID_WATERMARK = "NO_VALID_WATERMARK"
    IDENTICAL_TIMESTAMP = "COLLISION_DETECTED; IDENTICAL_TIMESTAMP"


class GenesisProvenanceRecord:
    """
    Tamper-evident ownership registration token signed by the Local Experimental Signing Authority.
    Verified strictly using the Authority Public Key (Zero Private Key Dependency).
    Addresses Finding C03: Strictly binds all fields in canonical v2 payload.
    """
    def __init__(
        self,
        claimant_id: str,
        asset_sha256: str,
        timestamp_epoch: float,
        signature_hex: str = "",
        parent_asset_sha256: Optional[str] = None,
        event_type: str = "ORIGINAL_WATERMARK_EMBED",
        authority: str = "SecureAudio Trace Local Experimental Signing Authority (RFC 8032 Ed25519)",
        record_version: str = "2.2",
        authorized_by_parent: bool = True,
        owner_public_key_pem: Optional[str] = None,
        owner_public_key_fingerprint: Optional[str] = None
    ):
        self.record_version = record_version
        self.claimant_id = claimant_id.strip()
        self.asset_sha256 = asset_sha256.strip().lower()
        self.parent_asset_sha256 = (parent_asset_sha256 or "none").strip().lower()
        self.event_type = event_type.strip().upper()
        self.timestamp_epoch = float(timestamp_epoch)
        self.timestamp_iso = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime(self.timestamp_epoch))
        self.signature_hex = signature_hex.strip().lower()
        self.authority = authority
        self.authorized_by_parent = bool(authorized_by_parent)
        self.owner_public_key_pem = owner_public_key_pem.strip() if owner_public_key_pem else None
        if owner_public_key_fingerprint:
            self.owner_public_key_fingerprint = owner_public_key_fingerprint.strip().lower()
        elif self.owner_public_key_pem:
            self.owner_public_key_fingerprint = hashlib.sha256(self.owner_public_key_pem.encode('utf-8')).hexdigest()
        else:
            self.owner_public_key_fingerprint = "none" 

    def payload_bytes(self) -> bytes:
        """
        Canonical v2.1 payload bytes:
        version:authority:asset_hash:parent_hash:claimant:event:authorized_by_parent:timestamp
        Addresses Finding C01: Cryptographically binds parent authorization state so modifying
        authorized_by_parent (e.g. from False to True) strictly causes Ed25519 signature
        verification failure.
        """
        auth_flag = "auth:1" if self.authorized_by_parent else "auth:0"
        if self.record_version.startswith("2.2"):
            owner_fp = (self.owner_public_key_fingerprint or "none").strip().lower()
            payload_str = (
                f"v2.2:{self.authority}:{self.asset_sha256}:{self.parent_asset_sha256}:"
                f"{self.claimant_id}:{self.event_type}:{auth_flag}:{owner_fp}:{self.timestamp_epoch:.4f}"
            )
        else:
            payload_str = (
                f"v2.1:{self.authority}:{self.asset_sha256}:{self.parent_asset_sha256}:"
                f"{self.claimant_id}:{self.event_type}:{auth_flag}:{self.timestamp_epoch:.4f}"
            )
        return payload_str.encode('utf-8')

    def verify_signature(self, public_key: Optional[ed25519.Ed25519PublicKey] = None) -> bool:
        """
        Verifies signature using the pinned Authority Public Key.
        Addresses Finding C02 Resolution:
        - Strictly enforces exact version-specific signed payload verification.
        - Records claiming v2.2 MUST verify under canonical v2.2 schema (binding owner_public_key_fingerprint).
        - Silent downgrade fallback from v2.2 to v2.1 is STRICTLY ELIMINATED.
        - Historical v2.1 records have NO signed owner-key binding and cannot be upgraded with unauthenticated fields.
        """
        pk = public_key or TSA_PUBLIC_KEY
        if pk is None or not self.signature_hex:
            return False
        try:
            sig_bytes = bytes.fromhex(self.signature_hex)
            auth_flag = "auth:1" if self.authorized_by_parent else "auth:0"

            if self.record_version.startswith("2.2"):
                owner_fp = (self.owner_public_key_fingerprint or "none").strip().lower()
                payload_str = (
                    f"v2.2:{self.authority}:{self.asset_sha256}:{self.parent_asset_sha256}:"
                    f"{self.claimant_id}:{self.event_type}:{auth_flag}:{owner_fp}:{self.timestamp_epoch:.4f}"
                )
                pk.verify(sig_bytes, payload_str.encode('utf-8'))
                return True
            elif self.record_version.startswith("2.1"):
                # Finding C02 Resolution: Historical v2.1 records have NO signed owner-key binding.
                # Attaching an unauthenticated owner_public_key_fingerprint or pem to a v2.1 record is rejected.
                if self.owner_public_key_fingerprint and self.owner_public_key_fingerprint != "none":
                    return False
                if self.owner_public_key_pem:
                    return False
                payload_str = (
                    f"v2.1:{self.authority}:{self.asset_sha256}:{self.parent_asset_sha256}:"
                    f"{self.claimant_id}:{self.event_type}:{auth_flag}:{self.timestamp_epoch:.4f}"
                )
                pk.verify(sig_bytes, payload_str.encode('utf-8'))
                return True
            else:
                return False
        except Exception:
            return False

    def to_dict(self) -> Dict[str, Any]:
        ret = {
            "record_version": self.record_version,
            "authority": self.authority,
            "claimant_id": self.claimant_id,
            "asset_sha256": self.asset_sha256,
            "parent_asset_sha256": self.parent_asset_sha256,
            "event_type": self.event_type,
            "timestamp_epoch": self.timestamp_epoch,
            "timestamp_iso": self.timestamp_iso,
            "signature_hex": self.signature_hex,
            "payload_canonical": self.payload_bytes().decode('utf-8', errors='replace'),
            "authorized_by_parent": self.authorized_by_parent
        }
        if self.owner_public_key_pem:
            ret["owner_public_key_pem"] = self.owner_public_key_pem
        if self.owner_public_key_fingerprint:
            ret["owner_public_key_fingerprint"] = self.owner_public_key_fingerprint
        ret["provenance_disclaimer"] = (
            "EXPERIMENTAL PROVENANCE RECORD: Certifies cryptographic registration timestamp and lineage "
            "integrity within the SecureAudio Trace network. Does not constitute statutory legal copyright title."
        )
        return ret

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'GenesisProvenanceRecord':
        return cls(
            claimant_id=d.get("claimant_id", ""),
            asset_sha256=d.get("asset_sha256", ""),
            timestamp_epoch=float(d.get("timestamp_epoch", 0.0)),
            signature_hex=d.get("signature_hex", ""),
            parent_asset_sha256=d.get("parent_asset_sha256", "none"),
            event_type=d.get("event_type", "ORIGINAL_WATERMARK_EMBED"),
            authority=d.get("authority", "SecureAudio Trace Local Experimental Signing Authority (RFC 8032 Ed25519)"),
            record_version=d.get("record_version", "2.2"),
            authorized_by_parent=bool(d.get("authorized_by_parent", True)),
            owner_public_key_pem=d.get("owner_public_key_pem"),
            owner_public_key_fingerprint=d.get("owner_public_key_fingerprint")
        )


def compute_pcm_canonical_sha256(audio_data) -> str:
    """
    Computes deterministic SHA-256 over canonical 16-bit 16kHz mono PCM samples.
    Ensures identical hash whether input is a WAV file path, decoded numpy array, or raw PCM bytes.
    Addresses Finding M02 (Canonical Binary Hash Representation).
    """
    import numpy as np
    import soundfile as sf
    if isinstance(audio_data, (str, Path)):
        data, sr = sf.read(str(audio_data), dtype='float32')
        if data.ndim > 1:
            data = data.mean(axis=1)
        quantized = (np.clip(data, -1.0, 1.0) * 32767.0).astype(np.int16)
        return hashlib.sha256(quantized.tobytes()).hexdigest()
    elif isinstance(audio_data, np.ndarray):
        arr = audio_data
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        quantized = (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16)
        return hashlib.sha256(quantized.tobytes()).hexdigest()
    elif isinstance(audio_data, bytes):
        return hashlib.sha256(audio_data).hexdigest()
    else:
        raise ValueError("Unsupported audio data format for canonical PCM fingerprinting.")


def compute_container_file_sha256(file_path: Union[str, Path]) -> str:
    """Computes exact container raw file bytes SHA-256 on disk."""
    with open(file_path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def compute_audio_sha256(audio_data, mode: str = "canonical_pcm") -> str:
    """
    Computes cryptographic SHA-256 fingerprint for audio waveforms or files.
    - mode='canonical_pcm' (default): Identical canonical PCM 16-bit mono hash for both file paths and numpy waveforms.
    - mode='container_file': Exact raw container file bytes hash on disk.
    Addresses Finding M02.
    """
    if mode == "container_file" and isinstance(audio_data, (str, Path)):
        return compute_container_file_sha256(audio_data)
    return compute_pcm_canonical_sha256(audio_data)


def verify_provenance_record(
    record: Optional[GenesisProvenanceRecord],
    disputed_audio_sha256: str,
    lineage_record: Optional[GenesisProvenanceRecord] = None,
    lineage_chain: Optional[List[GenesisProvenanceRecord]] = None,
    untrusted_parent_sha256: Optional[str] = None
) -> Tuple[bool, str]:
    """
    Strict verifier for a genesis provenance record against a disputed asset.
    Addresses Critical Findings C01, C02, C03, C04:
    - Verifies Ed25519 signature against the pinned Authority Public Key.
    - Rejects future timestamps (> now + 60s).
    - Rule 1 (Direct match): record.asset_sha256 == disputed_audio_sha256.
    - Rule 2 (Self-Parenting Rejection - C04): Rejects if asset is its own parent.
    - Rule 3 (Cryptographically authenticated lineage edge - C03 & C04):
      If record.asset_sha256 != disputed_audio_sha256, it is accepted ONLY IF an authority-signed
      lineage record is presented that satisfies:
        a) Valid authority signature over canonical v2 payload.
        b) Allowed DERIVATIVE event type (ORIGINAL_WATERMARK_EMBED is strictly REJECTED as lineage).
        c) Strict chronological causality: lineage_timestamp > parent_registration_timestamp.
        d) Exact parent and child hash binding.
        e) Rejects self-parenting on lineage edge.
        f) Validates claimant authorization policy (C04).
    - Rule 4 (Multi-hop ancestry validation):
      If lineage_chain is provided, every hop is verified for signature, event type,
      monotonic chronology, non-self-parenting, and hash continuity.
    - Rule 5: Plain caller-supplied parent strings without signed lineage are strictly REJECTED.
    """
    if record is None:
        return False, "NO_RECORD_SUBMITTED: Missing registered provenance record"

    if not record.verify_signature():
        return False, "INVALID_SIGNATURE: Signature verification failed against Authority Public Key"

    # Finding C02 Resolution: Prevent unauthorized owner-key field injection into historical records
    if record.record_version.startswith("2.1"):
        if (record.owner_public_key_fingerprint and record.owner_public_key_fingerprint != "none") or record.owner_public_key_pem:
            return False, "UNAUTHORIZED_OWNER_KEY_UPGRADE: Historical v2.1 records have no signed owner-key binding (Finding C02 Resolution)."

    # Rule C04: Reject self-parenting on record itself
    if record.parent_asset_sha256 != "none" and record.asset_sha256 == record.parent_asset_sha256:
        return False, "SELF_PARENTING_REJECTED: Record asset is identical to parent asset."

    now_epoch = time.time()
    if record.timestamp_epoch > now_epoch + 60.0:  # 60s clock skew tolerance
        return False, "FUTURE_TIMESTAMP_REJECTED: Timestamp is in the future"

    expected_hash = disputed_audio_sha256.strip().lower()
    rec_hash = record.asset_sha256.strip().lower()

    # Rule 1: Direct Hash Match
    if rec_hash == expected_hash:
        return True, f"DIRECT_ASSET_HASH_MATCH: Record directly binds disputed asset ({rec_hash[:8]}..)"

    # Rule 2: Single-Hop Lineage Edge Validation (Addresses C03 & C04)
    if lineage_record is not None:
        if not lineage_record.verify_signature():
            return False, "INVALID_LINEAGE_SIGNATURE: Lineage edge signature verification failed against Authority Public Key"

        # 2a. Reject Self-Parenting on Lineage Edge (C04)
        if lineage_record.asset_sha256 == lineage_record.parent_asset_sha256:
            return False, "SELF_PARENTING_REJECTED: Lineage edge asset is identical to its parent asset."

        # 2b. Event Type Enforcement (C03 & C04)
        lin_event = getattr(lineage_record, "event_type", "").strip().upper()
        if lin_event not in ALLOWED_DERIVATIVE_EVENT_TYPES:
            return False, f"INVALID_LINEAGE_EVENT_TYPE: Lineage edge requires an allowed derivative event type, got '{lin_event}'"

        # 2c. Chronological Causality Enforcement (C04: strictly greater)
        if lineage_record.timestamp_epoch <= record.timestamp_epoch:
            return False, (
                f"INVALID_LINEAGE_CHRONOLOGY: Lineage timestamp ({lineage_record.timestamp_iso}) "
                f"must be strictly later than parent registration ({record.timestamp_iso})"
            )

        # 2d. Exact Hash Binding
        lin_child = lineage_record.asset_sha256.strip().lower()
        lin_parent = lineage_record.parent_asset_sha256.strip().lower()

        if lin_child != expected_hash or lin_parent != rec_hash:
            return False, (
                f"LINEAGE_CHAIN_MISMATCH: Signed lineage edge does not connect record ({rec_hash[:8]}..) "
                f"to disputed asset ({expected_hash[:8]}..). Lineage has parent={lin_parent[:8]}.., child={lin_child[:8]}.."
            )

        # 2e. Claimant Authorization Policy (C04)
        rec_claimant = record.claimant_id.strip().lower()
        lin_claimant = lineage_record.claimant_id.strip().lower()
        if lin_event != "OVERWRITE_ATTACK":
            if rec_claimant and lin_claimant != rec_claimant and not getattr(lineage_record, "authorized_by_parent", False):
                return False, (
                    f"UNAUTHORIZED_DERIVATIVE_CLAIMANT: Derivative claimant '{lineage_record.claimant_id}' "
                    f"differs from parent author '{record.claimant_id}' without parent authorization."
                )

        return True, f"AUTHENTICATED_LINEAGE_CHAIN_MATCH: Authority-signed lineage edge binds ancestor ({rec_hash[:8]}..) -> derivative ({expected_hash[:8]}..)"

    # Rule 3: Multi-Hop Lineage Chain Validation (Addresses C04 & M01)
    if lineage_chain:
        current_ancestor_hash = rec_hash
        current_ancestor_time = record.timestamp_epoch
        current_ancestor_claimant = record.claimant_id.strip().lower()

        for hop_idx, hop in enumerate(lineage_chain):
            if not hop.verify_signature():
                return False, f"BROKEN_MULTI_HOP_ANCESTRY: Hop {hop_idx+1} signature verification failed against Authority"

            # Reject Self-Parenting in chain
            if hop.asset_sha256 == hop.parent_asset_sha256:
                return False, f"BROKEN_MULTI_HOP_ANCESTRY: Hop {hop_idx+1} is self-parenting"

            hop_event = getattr(hop, "event_type", "").strip().upper()
            if hop_event not in ALLOWED_DERIVATIVE_EVENT_TYPES:
                return False, f"BROKEN_MULTI_HOP_ANCESTRY: Hop {hop_idx+1} has non-derivative event type '{hop_event}'"

            if hop.timestamp_epoch <= current_ancestor_time:
                return False, f"BROKEN_MULTI_HOP_ANCESTRY: Hop {hop_idx+1} timestamp does not strictly follow previous ancestor"

            hop_parent = hop.parent_asset_sha256.strip().lower()
            if hop_parent != current_ancestor_hash:
                return False, f"BROKEN_MULTI_HOP_ANCESTRY: Hop {hop_idx+1} parent hash does not match previous ancestor ({current_ancestor_hash[:8]}..)"

            # Finding M01: Recheck claimant authorization on EVERY hop in multi-hop chain
            hop_claimant = hop.claimant_id.strip().lower()
            if hop_event != "OVERWRITE_ATTACK":
                if current_ancestor_claimant and hop_claimant != current_ancestor_claimant:
                    if not getattr(hop, "authorized_by_parent", False):
                        return False, (
                            f"UNAUTHORIZED_DERIVATIVE_CLAIMANT: Hop {hop_idx+1} claimant '{hop.claimant_id}' "
                            f"differs from predecessor '{current_ancestor_claimant}' without parent authorization (Finding M01)."
                        )

            current_ancestor_hash = hop.asset_sha256.strip().lower()
            current_ancestor_time = hop.timestamp_epoch
            current_ancestor_claimant = hop_claimant

        if current_ancestor_hash == expected_hash:
            return True, f"AUTHENTICATED_MULTI_HOP_MATCH: Verified {len(lineage_chain)}-hop ancestry binds ({rec_hash[:8]}..) -> ({expected_hash[:8]}..)"
        else:
            return False, f"BROKEN_MULTI_HOP_ANCESTRY: Final hop terminal hash ({current_ancestor_hash[:8]}..) does not reach disputed asset ({expected_hash[:8]}..)"

    # Rule 4: Reject unauthenticated caller-supplied parent strings (Addresses C03 & C04)
    if untrusted_parent_sha256 is not None:
        return False, f"UNAUTHENTICATED_PARENT_STRING_REJECTED: Plain caller-supplied parent hash is untrusted; an authority-signed lineage record is required. Disputed: {expected_hash[:8]}.., Record: {rec_hash[:8]}.."

    # Rejection: Hash does not match and no verified ancestry link exists
    return False, (
        f"UNLINKED_HASH_MISMATCH: Record asset hash ({rec_hash[:8]}..) does not match "
        f"disputed asset ({expected_hash[:8]}..) and no signed lineage edge exists."
    )


def arbitrate_ownership_with_provenance(
    z_a: float,
    z_b: float,
    claimant_a_id: str = "Claimant A",
    claimant_b_id: str = "Claimant B",
    disputed_audio_sha256: str = "",
    parent_audio_sha256: Optional[str] = None,
    threshold: float = CALIBRATED_DETECTION_THRESHOLD,
    record_a: Optional[GenesisProvenanceRecord] = None,
    record_b: Optional[GenesisProvenanceRecord] = None,
    lineage_record_a: Optional[GenesisProvenanceRecord] = None,
    lineage_record_b: Optional[GenesisProvenanceRecord] = None,
    lineage_chain_a: Optional[List[GenesisProvenanceRecord]] = None,
    lineage_chain_b: Optional[List[GenesisProvenanceRecord]] = None
) -> Dict[str, Any]:
    """
    Full Dispute Arbiter adhering strictly to Re-Audit Requirements (C01, C02, C03, C04, H01, H02, H06).
    Evaluates both claimants with complete order-invariance, strict hash binding, and anti-backdating.
    Single positive watermark without valid provenance NEVER grants ownership (Finding H01).
    Zero issuance calls during arbitration (Finding C02).
    """
    expected_hash = disputed_audio_sha256.strip().lower()
    match_a = bool(z_a >= threshold)
    match_b = bool(z_b >= threshold)

    result = {
        "claimant_a_id": claimant_a_id,
        "claimant_b_id": claimant_b_id,
        "z_a": round(z_a, 2),
        "z_b": round(z_b, 2),
        "threshold": threshold,
        "disputed_audio_sha256": expected_hash,
        "parent_audio_sha256": (parent_audio_sha256 or "").strip().lower(),
        "match_a": match_a,
        "match_b": match_b,
        "status": ArbitrationStatus.NO_VALID_WATERMARK.value,
        "winner": None,
        "reason": "",
        "record_a_valid": False,
        "record_b_valid": False,
        "record_a_status": "",
        "record_b_status": "",
        "chronology_resolution": None
    }

    # Validate Claimant A's record against disputed asset
    valid_a, msg_a = verify_provenance_record(
        record_a, expected_hash,
        lineage_record=lineage_record_a,
        lineage_chain=lineage_chain_a,
        untrusted_parent_sha256=parent_audio_sha256
    )
    result["record_a_valid"] = valid_a
    result["record_a_status"] = msg_a

    # Validate Claimant B's record against disputed asset
    valid_b, msg_b = verify_provenance_record(
        record_b, expected_hash,
        lineage_record=lineage_record_b,
        lineage_chain=lineage_chain_b,
        untrusted_parent_sha256=parent_audio_sha256
    )
    result["record_b_valid"] = valid_b
    result["record_b_status"] = msg_b

    # Case 1: Neither watermark detected
    if not match_a and not match_b:
        result["status"] = ArbitrationStatus.NO_VALID_WATERMARK.value
        result["winner"] = None
        result["reason"] = f"Neither claimant's watermark was detected above calibrated threshold Z={threshold:.2f}."
        return result

    # Case 2: Only Claimant A watermark detected (Addresses Finding H01)
    if match_a and not match_b:
        if valid_a:
            result["status"] = ArbitrationStatus.SINGLE_WATERMARK_VERIFIED.value
            result["winner"] = claimant_a_id
            result["reason"] = (
                f"Only {claimant_a_id}'s watermark was detected (Z={z_a:.2f} >= {threshold:.2f}) "
                f"and verified with valid cryptographic provenance ({msg_a}). {claimant_b_id} rejected (Z={z_b:.2f})."
            )
        else:
            result["status"] = ArbitrationStatus.WATERMARK_DETECTED_PROVENANCE_UNVERIFIED.value
            result["winner"] = None
            result["reason"] = (
                f"Watermark detected for {claimant_a_id} (Z={z_a:.2f} >= {threshold:.2f}), but no valid "
                f"cryptographic provenance record was presented ({msg_a}). Watermark presence alone does not establish ownership."
            )
        return result

    # Case 3: Only Claimant B watermark detected (Addresses Finding H01)
    if match_b and not match_a:
        if valid_b:
            result["status"] = ArbitrationStatus.SINGLE_WATERMARK_VERIFIED.value
            result["winner"] = claimant_b_id
            result["reason"] = (
                f"Only {claimant_b_id}'s watermark was detected (Z={z_b:.2f} >= {threshold:.2f}) "
                f"and verified with valid cryptographic provenance ({msg_b}). {claimant_a_id} rejected (Z={z_a:.2f})."
            )
        else:
            result["status"] = ArbitrationStatus.WATERMARK_DETECTED_PROVENANCE_UNVERIFIED.value
            result["winner"] = None
            result["reason"] = (
                f"Watermark detected for {claimant_b_id} (Z={z_b:.2f} >= {threshold:.2f}), but no valid "
                f"cryptographic provenance record was presented ({msg_b}). Watermark presence alone does not establish ownership."
            )
        return result

    # Case 4: Dual-Watermark Collision (Both watermarks present in audio: match_a and match_b)
    # Sub-case 4A: Both claimants have cryptographically valid, linked provenance records
    if valid_a and valid_b and record_a and record_b:
        t_a = record_a.timestamp_epoch
        t_b = record_b.timestamp_epoch

        if t_a < t_b:
            result["status"] = ArbitrationStatus.RESOLVED_BY_CHRONOLOGY.value
            result["winner"] = claimant_a_id
            diff_sec = t_b - t_a
            result["chronology_resolution"] = {
                "earlier_claimant": claimant_a_id,
                "earlier_timestamp_iso": record_a.timestamp_iso,
                "later_claimant": claimant_b_id,
                "later_timestamp_iso": record_b.timestamp_iso,
                "time_difference_seconds": round(diff_sec, 2)
            }
            result["reason"] = (
                f"Dual-watermark collision detected (Z_A={z_a:.2f}, Z_B={z_b:.2f} >= {threshold:.2f}). "
                f"Resolved by Verified Genesis Chronology: {claimant_a_id} is the earliest verified local registrant at "
                f"{record_a.timestamp_iso} ({diff_sec:.1f}s prior to {claimant_b_id}). "
                f"Laboratory provenance priority resolved to earliest verified local registrant ({claimant_a_id}; "
                f"does not by itself establish statutory legal copyright title without accredited external RFC 3161 TSA and KYC)."
            )
            return result
        elif t_b < t_a:
            result["status"] = ArbitrationStatus.RESOLVED_BY_CHRONOLOGY.value
            result["winner"] = claimant_b_id
            diff_sec = t_a - t_b
            result["chronology_resolution"] = {
                "earlier_claimant": claimant_b_id,
                "earlier_timestamp_iso": record_b.timestamp_iso,
                "later_claimant": claimant_a_id,
                "later_timestamp_iso": record_a.timestamp_iso,
                "time_difference_seconds": round(diff_sec, 2)
            }
            result["reason"] = (
                f"Dual-watermark collision detected (Z_A={z_a:.2f}, Z_B={z_b:.2f} >= {threshold:.2f}). "
                f"Resolved by Verified Genesis Chronology: {claimant_b_id} is the earliest verified local registrant at "
                f"{record_b.timestamp_iso} ({diff_sec:.1f}s prior to {claimant_a_id}). "
                f"Laboratory provenance priority resolved to earliest verified local registrant ({claimant_b_id}; "
                f"does not by itself establish statutory legal copyright title without accredited external RFC 3161 TSA and KYC)."
            )
            return result
        else:
            result["status"] = ArbitrationStatus.IDENTICAL_TIMESTAMP.value
            result["winner"] = None
            result["reason"] = (
                f"Dual-watermark collision with identical registration timestamps ({record_a.timestamp_iso}). "
                "Ownership unresolved without external notary evidence."
            )
            return result

    # Sub-case 4B: Claimant A has valid provenance, Claimant B does not
    if valid_a and not valid_b:
        result["status"] = ArbitrationStatus.RESOLVED_BY_PROVENANCE.value
        result["winner"] = claimant_a_id
        result["reason"] = (
            f"Dual-watermark collision detected. {claimant_a_id} holds a valid, verified Genesis Provenance "
            f"Record ({msg_a}). {claimant_b_id}'s record failed provenance verification ({msg_b}). "
            f"Laboratory provenance priority resolved to verified local registrant ({claimant_a_id}; "
            f"does not by itself establish statutory legal copyright title)."
        )
        return result

    # Sub-case 4C: Claimant B has valid provenance, Claimant A does not
    if valid_b and not valid_a:
        result["status"] = ArbitrationStatus.RESOLVED_BY_PROVENANCE.value
        result["winner"] = claimant_b_id
        result["reason"] = (
            f"Dual-watermark collision detected. {claimant_b_id} holds a valid, verified Genesis Provenance "
            f"Record ({msg_b}). {claimant_a_id}'s record failed provenance verification ({msg_a}). "
            f"Laboratory provenance priority resolved to verified local registrant ({claimant_b_id}; "
            f"does not by itself establish statutory legal copyright title)."
        )
        return result

    # Sub-case 4D: Neither claimant presented valid cryptographic provenance (Addresses C02)
    # Strictly fails closed: Both watermarks exist, but neither is authenticated
    result["status"] = ArbitrationStatus.COLLISION_UNRESOLVED.value
    result["winner"] = None
    result["reason"] = (
        f"Dual-watermark collision detected (Z_A={z_a:.2f}, Z_B={z_b:.2f} >= {threshold:.2f}), but NEITHER "
        f"claimant presented a verified Genesis Provenance Record (A: {msg_a}; B: {msg_b}). "
        "Strict Fail-Closed Policy: In the absence of authenticated cryptographic registration tokens, "
        "ownership CANNOT be determined."
    )
    return result
