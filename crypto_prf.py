"""
SecureAudio Trace: Domain-Separated PBKDF2-HMAC-SHA256 & Custom Counter-Based Bitstream Expansion
=================================================================================================
Fully addresses Issue H03, H09 & 19-Nov P1/P2 Audit:
1. Replaces non-cryptographic RNG (NumPy PCG64 default_rng) with domain-separated
   PBKDF2-HMAC-SHA256 followed by a custom HMAC-SHA256 counter-based pseudorandom
   bitstream expansion.
2. Key Derivation: Domain-separated PBKDF2-HMAC-SHA256 (10,000 iterations, dklen=64 bytes /
   512-bit derived key output with salt = DOMAIN_SEPARATION_TAG || Nonce; effective security
   is bounded by user passphrase entropy. Note: 10,000 PBKDF2 rounds and a minimum 6-character
   accepted passphrase are prototype security tradeoffs, not a production-ready credential guarantee).
3. Sequence Expansion: Custom HMAC-SHA256 counter-based pseudorandom bitstream expansion:
   Block_i = HMAC-SHA256(K_derived, Nonce || uint32_be(i)) for i = 0 .. ceil(N/256) - 1
   (starting at counter 0; does not use the NIST SP 800-108 fixed input Label || 0x00 || Context || [L]
   or RFC 5869 HKDF-Expand feedback chaining).
   Unpacks each bit deterministically (MSB-first, bitorder='big') into balanced bipolar symbols {-1.0, +1.0}.
4. Enforces passphrase validation (minimum 6 characters for prototype evaluation, rejects blank/whitespace).
5. Provides zero-knowledge key redaction (Issue H09) returning '[REDACTED_SECRET_KEY]' without
   leaking plaintext characters, key length, or secret-derived hash fingerprints in logs/UI.
"""

import hmac
import hashlib
import struct
import numpy as np

# Domain separation constant for SecureAudio Trace v2.0
DOMAIN_SEPARATION_TAG = b"SecureAudioTrace_v2.0_HMAC_SHA256_CounterMode_PRF"

def validate_passphrase(secret_key: str) -> str:
    """Validates secret key passphrase; rejects empty, whitespace, or trivial keys."""
    if not secret_key or not isinstance(secret_key, str):
        raise ValueError("Cryptographic PRF Error: Passphrase must be a non-empty string.")
    cleaned = secret_key.strip()
    if len(cleaned) < 6:
        raise ValueError("Cryptographic PRF Error: Passphrase must be at least 6 characters for security.")
    return cleaned

def mask_secret_key(secret_key: str) -> str:
    """Masks secret passphrase strictly without leaking any plaintext characters, key length, or secret-derived hash fingerprint."""
    if not secret_key or not secret_key.strip():
        return "[EMPTY_KEY]"
    return "[REDACTED_SECRET_KEY]"

def derive_cryptographic_watermark(num_samples: int, secret_key: str, nonce: str = "", strength: float = 1.0) -> np.ndarray:
    """
    Derives an unbiased, deterministic bipolar watermark vector {-1.0, +1.0} of length `num_samples`
    using domain-separated PBKDF2-HMAC-SHA256 (10,000 iterations, dklen=64) followed by a custom
    HMAC-SHA256 counter-based pseudorandom bitstream expansion Block_i = HMAC-SHA256(K_derived, Nonce || uint32_be(i))
    starting at counter 0.
    """
    cleaned_key = validate_passphrase(secret_key)
    key_bytes = cleaned_key.encode('utf-8')
    nonce_bytes = nonce.encode('utf-8') if nonce else b""

    # Step 1: PBKDF2-HMAC-SHA256 Key Stretching (10,000 iterations -> 64-byte derived key)
    context_salt = DOMAIN_SEPARATION_TAG + nonce_bytes
    derived_master_key = hashlib.pbkdf2_hmac('sha256', key_bytes, context_salt, iterations=10000, dklen=64)

    # Step 2: HMAC-SHA256 Counter-Mode PRF Stream Expansion
    # Each HMAC-SHA256 block yields 32 bytes = 256 bits (MSB-first bitorder='big')
    num_blocks = (num_samples + 255) // 256
    raw_bytes = bytearray()

    for counter in range(num_blocks):
        counter_bytes = struct.pack(">I", counter)
        block_hmac = hmac.new(derived_master_key, nonce_bytes + counter_bytes, hashlib.sha256).digest()
        raw_bytes.extend(block_hmac)

    bits = np.unpackbits(np.frombuffer(raw_bytes, dtype=np.uint8), bitorder='big')[:num_samples]
    bipolar_vector = np.where(bits == 1, 1.0, -1.0).astype(np.float32)
    return bipolar_vector * float(strength)
