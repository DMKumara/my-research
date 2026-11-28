"""
SecureAudio Trace: Canonical Hybrid Audio Watermarking & Forensics Engine
========================================================================
Unifies all watermarking, extraction, baseline comparison, and perceptual
quality computation across the Gradio UI (`app.py`) and all benchmark suites.

Architecture (v2.1 - H05, H07, H08, H09 remediation):
1. Channel A — Phase-Vocoder-Resilient Log-Frequency STFT Formant Sync (`SA_SYNC_V9`):
   - Operates over [400 Hz, 3392 Hz] (`F_MIN = 400.0`, `N_BINS = 38`, `400 * 2^(37/12) ~= 3392 Hz`)
     on an exact BPO=12 (1-semitone) log-frequency grid inside the formant passband
     (survives LPF 3.5 kHz & avoids <400 Hz PESQ penalty).
   - Multi-frame active-speech multiplicative envelope scaling preserves silent pauses
     (held-out test mean PESQ = 4.524, STOI = 0.9976; 42/60 = 70.0% simultaneous 3-criterion pass).
   - Pre-detection pitch-shift estimator searches calibrated discrete semitone shifts
     `pitch_shifts = (-2, -1, 0, +1, +2)` with temporal+spectral Laplacian whitening.
2. Channel B — Time-Gated Psychoacoustic cD3 + Active cD2 DWT-DCT (`SA_DCT_V9`):
   - Modulates `db4` level-4 `cD3` (1-2 kHz) and energy-weighted `cD2[0:55%]` (2-3.1 kHz)
     using local DCT spectral-envelope masking and smooth time-domain activity gates.
   - Preserves bounded robustness under tested neural speech enhancers (`Demucs DNS64` 11/12,
     `SpeechBrain MetricGAN+` 10/12 on N=12 clips), while heavy wideband noise (`AWGN 15 dB`:
     8/15 = 53.3%, mean Z = 3.97 < 4.05 FAIL) remains an empirical noise-floor limitation.
3. Conditional Zero-Mean / Unit-Variance Matched Filter + Multiple-Testing Calibration:
   - Each channel/hypothesis outputs conditionally N(0, 1) Z-scores (`dot(r, w) / ||r||_2`).
   - Combined score `z_max = max(z_dct, max_k z_sync(k))` across `HYBRID_HYPOTHESES_COUNT = 6`
     hypotheses is calibrated empirically in `scripts/test_statistical_calibration.py`:
     primary held-out observed FP = 1/5,400 = 0.0185% (95% Wilson CI [0.0033%, 0.1048%], where
     the 95% upper bound slightly exceeds the 0.1% design target); expanded 18,000 repeated-key
     trials per overlapping 36/90 cohort = 3/18,000 = 0.0167% (Wilson CI [0.0057%, 0.0490%]).
"""

from typing import Callable, Dict, Optional, Sequence, Tuple
import numpy as np
import pywt
import scipy.fftpack as fftpack
import scipy.ndimage as ndi
import scipy.signal as sig

import crypto_prf as cprf

SR = 16000
N_FFT = 1024
HOP = 256
BLK_FRAMES = 2

FREQS = np.fft.rfftfreq(N_FFT, 1.0 / SR)
BPO = 12
F_MIN = 400.0
N_BINS = 38  # 400 * 2^(37/12) ~= 3392 Hz (inside 3.5 kHz LPF passband)

DEFAULT_PITCH_SHIFTS: Tuple[int, ...] = (-2, -1, 0, 1, 2)
HYBRID_HYPOTHESES_COUNT: int = 1 + len(DEFAULT_PITCH_SHIFTS)  # 1 DCT + 5 pitch-sync = 6

# Empirically calibrated multiple-testing detection threshold across 6 joint hypotheses
# (updated/verified by scripts/test_statistical_calibration.py on held-out real speech)
CALIBRATED_DETECTION_THRESHOLD: float = 4.05
PARETO_DEFAULT_ALPHA: float = 0.010


def _build_sharp_log_fb() -> Tuple[np.ndarray, np.ndarray]:
    edges = F_MIN * (2.0 ** ((np.arange(N_BINS + 1) - 0.5) / BPO))
    H = np.zeros((len(FREQS), N_BINS), dtype=np.float32)
    for b in range(N_BINS):
        mask = (FREQS >= edges[b]) & (FREQS < edges[b + 1])
        if not np.any(mask):
            fc = F_MIN * (2.0 ** (b / BPO))
            mask[int(np.argmin(np.abs(FREQS - fc)))] = True
        H[mask, b] = 1.0
    H_ext = H / (np.sum(H, axis=0, keepdims=True) + 1e-8)
    return H, H_ext


H_SYN, H_EXT = _build_sharp_log_fb()


def _match_length(arr: np.ndarray, target_len: int) -> np.ndarray:
    arr = np.asarray(arr, dtype=np.float32)
    if len(arr) > target_len:
        return arr[:target_len]
    if len(arr) < target_len:
        return np.pad(arr, (0, target_len - len(arr)))
    return arr


def _sync_features(rx: np.ndarray) -> Tuple[np.ndarray, int, int, np.ndarray, np.ndarray]:
    _, _, Zxx = sig.stft(
        rx, fs=SR, window="hann", nperseg=N_FFT, noverlap=N_FFT - HOP, boundary="zeros"
    )
    T_frames = Zxx.shape[1]
    T_blk = (T_frames + BLK_FRAMES - 1) // BLK_FRAMES
    E_band = H_EXT.T @ np.abs(Zxx)
    pad_t = T_blk * BLK_FRAMES - T_frames
    E_pad = np.pad(E_band, ((0, 0), (0, pad_t)), mode="edge") if pad_t > 0 else E_band
    E_blk = E_pad.reshape(N_BINS, T_blk, BLK_FRAMES).mean(axis=2).T

    log_E = np.log(E_blk + 1e-7)
    bg_t = ndi.gaussian_filter1d(log_E, sigma=1.1, axis=0, mode="reflect")
    resid_t = log_E - bg_t
    bg_tf = ndi.gaussian_filter1d(resid_t, sigma=1.1, axis=1, mode="reflect")
    resid = resid_t - bg_tf
    local_rms = np.sqrt(ndi.gaussian_filter(resid ** 2, sigma=(2.0, 1.5), mode="reflect")) + 1e-5
    r_white = np.clip(resid / local_rms, -3.5, 3.5).astype(np.float32)

    blk_energy = np.mean(E_blk, axis=1)
    active_t = blk_energy > (0.10 * np.mean(blk_energy) + 1e-8)
    return Zxx, T_frames, T_blk, active_t, r_white


def _sync_score_from_features(
    r_white: np.ndarray,
    active_t: np.ndarray,
    T_blk: int,
    secret_key: str,
    nonce: str = "",
    pitch_shifts: Sequence[int] = DEFAULT_PITCH_SHIFTS,
) -> Tuple[float, float, Dict[int, float]]:
    if not np.any(active_t) or T_blk <= 0:
        return 0.0, 0.0, {int(k): 0.0 for k in pitch_shifts}
    sync_nonce = f"{nonce}::SA_SYNC_V9" if nonce else "SA_SYNC_V9"
    P_blk = cprf.derive_cryptographic_watermark(
        T_blk * N_BINS, secret_key, nonce=sync_nonce
    ).reshape(T_blk, N_BINS).astype(np.float32)

    best_z = -999.0
    best_st = 0.0
    by_shift: Dict[int, float] = {}
    for k in pitch_shifts:
        if k >= 0:
            r_sub = r_white[:, k:]
            p_sub = P_blk[:, : N_BINS - k]
        else:
            r_sub = r_white[:, : N_BINS + k]
            p_sub = P_blk[:, -k:]
        r_act = r_sub[active_t]
        r_act = r_act - np.mean(r_act)
        zk = float(np.sum(r_act * p_sub[active_t]) / (np.linalg.norm(r_act) + 1e-12))
        by_shift[int(k)] = zk
        if zk > best_z:
            best_z = zk
            best_st = float(k)
    return best_z, best_st, by_shift


def _dct_extract_bands(audio: np.ndarray):
    coeffs = pywt.wavedec(audio, "db4", level=4)
    cD3 = coeffs[2].copy()
    cD2 = coeffs[3].copy()

    t3_env = ndi.gaussian_filter1d(np.abs(cD3), sigma=24.0, mode="reflect")
    gate3 = np.where(
        t3_env > (0.06 * np.mean(t3_env) + 1e-8),
        np.clip(t3_env / (np.mean(t3_env) + 1e-8), 0.15, 1.8),
        0.0,
    ).astype(np.float32)
    t2_env = ndi.gaussian_filter1d(np.abs(cD2), sigma=48.0, mode="reflect")
    gate2 = np.where(
        t2_env > (0.06 * np.mean(t2_env) + 1e-8),
        np.clip(t2_env / (np.mean(t2_env) + 1e-8), 0.15, 1.8),
        0.0,
    ).astype(np.float32)

    dct3 = fftpack.dct(cD3, norm="ortho")
    dct2 = fftpack.dct(cD2, norm="ortho")
    s3, e3 = int(len(dct3) * 0.05), int(len(dct3) * 0.95)
    s2, e2 = 0, int(len(dct2) * 0.55)
    b3, b2 = dct3[s3:e3], dct2[s2:e2]

    env3 = np.maximum(
        ndi.gaussian_filter1d(np.abs(b3), sigma=max(8.0, len(b3) / 140.0), mode="reflect"),
        0.05 * np.mean(np.abs(b3)) + 1e-8,
    )
    env2 = np.maximum(
        ndi.gaussian_filter1d(np.abs(b2), sigma=max(12.0, len(b2) / 140.0), mode="reflect"),
        0.08 * np.mean(np.abs(b2)) + 1e-8,
    )

    # Suppress cD2 contribution on narrowband / tonal signals lacking 2-4 kHz energy
    host_rms = float(np.sqrt(np.mean(audio ** 2)) + 1e-8)
    ratio2 = float(np.sqrt(np.mean(cD2 ** 2)) / host_rms)
    w2_scale = float(np.clip((ratio2 - 0.04) / 0.08, 0.0, 1.0))

    vec = np.concatenate([np.clip(b3 / env3, -3.5, 3.5), w2_scale * np.clip(b2 / env2, -3.5, 3.5)]).astype(np.float32)
    return coeffs, dct3, dct2, (s3, e3, s2, e2), env3, env2, gate3, gate2, w2_scale, vec


def _dct_score_from_vec(vec: np.ndarray, secret_key: str, nonce: str = "") -> float:
    if len(vec) == 0:
        return 0.0
    dct_nonce = f"{nonce}::SA_DCT_V9" if nonce else "SA_DCT_V9"
    seq = cprf.derive_cryptographic_watermark(len(vec), secret_key, nonce=dct_nonce).astype(np.float32)
    v = vec - np.mean(vec)
    return float(np.dot(v, seq) / (np.linalg.norm(v) + 1e-12))


def precompute_detection_features(audio: np.ndarray) -> Dict:
    """Extracts audio-only descriptors once so thousands of H08 null/wrong-key trials run in seconds."""
    rx = np.asarray(audio, dtype=np.float32)
    _, _, _, _, _, _, _, _, _, dct_vec = _dct_extract_bands(rx)
    _, _, T_blk, active_t, r_white = _sync_features(rx)
    return {
        "dct_vec": dct_vec,
        "sync_r_white": r_white,
        "sync_active_t": active_t,
        "T_blk": int(T_blk),
    }


def score_from_features(
    feats: Dict,
    secret_key: str,
    nonce: str = "",
    pitch_shifts: Sequence[int] = DEFAULT_PITCH_SHIFTS,
    threshold: Optional[float] = None,
) -> Dict:
    """Computes keyed matched-filter Z-scores from precomputed audio descriptors."""
    tau = CALIBRATED_DETECTION_THRESHOLD if threshold is None else float(threshold)
    z_dct = _dct_score_from_vec(feats["dct_vec"], secret_key, nonce=nonce)
    z_sync, best_st, by_shift = _sync_score_from_features(
        feats["sync_r_white"],
        feats["sync_active_t"],
        feats["T_blk"],
        secret_key,
        nonce=nonce,
        pitch_shifts=pitch_shifts,
    )
    z_max = float(max(z_dct, z_sync))
    return {
        "z_dct": float(z_dct),
        "z_sync": float(z_sync),
        "z_max": z_max,
        "best_pitch_st": float(best_st),
        "z_by_shift": by_shift,
        "num_hypotheses": 1 + len(pitch_shifts),
        "threshold": tau,
        "verified": bool(z_max >= tau),
    }


def embed_hybrid(
    audio: np.ndarray,
    secret_key: str,
    strength: float = PARETO_DEFAULT_ALPHA,
    nonce: str = "",
    operating_mode: str = "auto",
) -> Tuple[np.ndarray, Dict]:
    """
    Embeds the dual-channel cryptographically keyed watermark into mono 16 kHz audio.
    `strength = 0.010` selects the calibrated closed-loop target-Z Pareto point when
    `operating_mode="auto"`; pass `operating_mode="open_loop"` or `"closed_loop"`
    for explicit like-for-like mode ablations.
    """
    if operating_mode not in ("auto", "open_loop", "closed_loop"):
        raise ValueError(f"Unsupported operating_mode: {operating_mode}")
    x = np.asarray(audio, dtype=np.float32).copy()
    L_orig = len(x)
    ratio = float(np.clip(strength / PARETO_DEFAULT_ALPHA, 0.05, 5.0))
    use_closed_loop = (
        operating_mode == "closed_loop"
        or (operating_mode == "auto" and abs(ratio - 1.0) <= 1e-6)
    )
    effective_mode = "closed_loop_target_z" if use_closed_loop else "open_loop_scaled"
    target_z_sync = 7.8 * min(ratio, 2.0)
    target_z_dct = 5.0 * min(ratio, 2.0)

    # STAGE 1: BPO=12 Log-Frequency STFT Sync ([400..3392 Hz])
    Zxx, T_frames, T_blk, active_t, _ = _sync_features(x)
    sync_nonce = f"{nonce}::SA_SYNC_V9" if nonce else "SA_SYNC_V9"
    P_blk = cprf.derive_cryptographic_watermark(
        T_blk * N_BINS, secret_key, nonce=sync_nonce
    ).reshape(T_blk, N_BINS).astype(np.float32)
    P_tf = np.repeat(P_blk, BLK_FRAMES, axis=0)[:T_frames, :]
    active_tf = np.repeat(active_t.astype(np.float32), BLK_FRAMES)[:T_frames]
    mod_map = H_SYN @ (P_tf.T * active_tf[None, :])

    alpha_s = float(np.clip(0.045 * ratio, 0.004, 0.24))
    max_alpha_s = float(np.clip(0.125 * ratio, 0.010, 0.26))
    min_alpha_s = float(np.clip(0.030 * ratio, 0.003, 0.12))
    audio_s1 = x
    for _ in range(3):
        gain = np.exp(np.clip(alpha_s * mod_map, -0.25, 0.25))
        _, cand = sig.istft(
            Zxx * gain, fs=SR, window="hann", nperseg=N_FFT, noverlap=N_FFT - HOP, boundary=True
        )
        cand = _match_length(cand, L_orig)
        _, _, _, act_c, rw_c = _sync_features(cand)
        z0, _, _ = _sync_score_from_features(rw_c, act_c, T_blk, secret_key, nonce=nonce, pitch_shifts=(0,))
        audio_s1 = cand
        if not use_closed_loop:
            # Explicit open-loop scaling (1-step scalar proportional to ratio)
            break
        if z0 >= target_z_sync or alpha_s >= max_alpha_s:
            break
        slope = max(18.0, z0 / max(alpha_s, 1e-4))
        alpha_s = float(np.clip(alpha_s + (target_z_sync - z0) / slope, min_alpha_s, max_alpha_s))

    # STAGE 2: Time-Gated Psychoacoustic cD3 + cD2[0:55%] DWT-DCT
    coeffs, dct3, dct2, (s3, e3, s2, e2), env3, env2, gate3, gate2, w2_scale, hv = _dct_extract_bands(audio_s1)
    dct_nonce = f"{nonce}::SA_DCT_V9" if nonce else "SA_DCT_V9"
    seq = cprf.derive_cryptographic_watermark(len(hv), secret_key, nonce=dct_nonce).astype(np.float32)
    n3 = e3 - s3
    seq3, seq2 = seq[:n3], seq[n3:]
    z_host = float(np.dot(hv - np.mean(hv), seq) / (np.linalg.norm(hv - np.mean(hv)) + 1e-12))

    def _apply_dct(a: float) -> np.ndarray:
        c_try = [c.copy() for c in coeffs]
        d3 = np.zeros_like(dct3)
        d3[s3:e3] = a * env3 * seq3
        c_try[2] = c_try[2] + (fftpack.idct(d3, norm="ortho") * gate3).astype(c_try[2].dtype)
        if w2_scale > 0.05:
            d2 = np.zeros_like(dct2)
            d2[s2:e2] = (a * 0.85) * w2_scale * env2 * seq2
            c_try[3] = c_try[3] + (fftpack.idct(d2, norm="ortho") * gate2).astype(c_try[3].dtype)
        y = pywt.waverec(c_try, "db4").astype(np.float32)
        return _match_length(y, L_orig)

    if not use_closed_loop:
        alpha_d = float(np.clip(0.028 * ratio, 0.002, 0.12))
    else:
        y1 = _apply_dct(0.024)
        z1 = _dct_score_from_vec(_dct_extract_bands(y1)[-1], secret_key, nonce=nonce)
        slope_d = max(18.0, (z1 - z_host) / 0.024)
        alpha_d = float(np.clip((target_z_dct - z_host) / slope_d * 1.05, 0.015, 0.039))

    audio_out = _apply_dct(alpha_d)
    info = {
        "alpha_sync": float(alpha_s),
        "alpha_dct": float(alpha_d),
        "strength_param": float(strength),
        "operating_mode": effective_mode,
        "w2_scale": float(w2_scale),
        "hypotheses_tested": HYBRID_HYPOTHESES_COUNT,
    }
    return audio_out, info


def extract_hybrid(
    rx_audio: np.ndarray,
    secret_key: str,
    nonce: str = "",
    pitch_shifts: Sequence[int] = DEFAULT_PITCH_SHIFTS,
    threshold: Optional[float] = None,
) -> Dict:
    """Blind keyed hybrid matched-filter detection with pitch-shift search estimator."""
    feats = precompute_detection_features(rx_audio)
    return score_from_features(
        feats, secret_key, nonce=nonce, pitch_shifts=pitch_shifts, threshold=threshold
    )


# ---------------------------------------------------------------------------
# Baseline Reference Domains (H07 Matched-Fidelity Ablation & UI Comparison)
# ---------------------------------------------------------------------------

def embed_cd1(audio: np.ndarray, secret_key: str, strength: float = 0.010, nonce: str = "") -> np.ndarray:
    x = np.asarray(audio, dtype=np.float32).copy()
    coeffs = pywt.wavedec(x, "db4", level=4)
    cD1 = coeffs[4]
    dct_c = fftpack.dct(cD1, norm="ortho")
    s, e = int(len(dct_c) * 0.1), int(len(dct_c) * 0.9)
    wm = cprf.derive_cryptographic_watermark(e - s, secret_key, nonce=f"{nonce}::CD1", strength=float(strength))
    dct_c[s:e] += wm * float(np.std(dct_c[s:e]) + 1e-8)
    coeffs[4] = fftpack.idct(dct_c, norm="ortho")
    return _match_length(pywt.waverec(coeffs, "db4"), len(x))


def extract_cd1(rx_audio: np.ndarray, secret_key: str, nonce: str = "") -> float:
    x = np.asarray(rx_audio, dtype=np.float32)
    coeffs = pywt.wavedec(x, "db4", level=4)
    dct_c = fftpack.dct(coeffs[4], norm="ortho")
    s, e = int(len(dct_c) * 0.1), int(len(dct_c) * 0.9)
    band = dct_c[s:e]
    env = np.maximum(ndi.gaussian_filter1d(np.abs(band), sigma=8.0, mode="reflect"), 1e-8)
    v = np.clip(band / env, -3.5, 3.5)
    v = v - np.mean(v)
    wm = cprf.derive_cryptographic_watermark(len(v), secret_key, nonce=f"{nonce}::CD1").astype(np.float32)
    return float(np.dot(v, wm) / (np.linalg.norm(v) + 1e-12))


def embed_time_domain(audio: np.ndarray, secret_key: str, strength: float = 0.010, nonce: str = "") -> np.ndarray:
    x = np.asarray(audio, dtype=np.float32).copy()
    rms = float(np.sqrt(np.mean(x ** 2)) + 1e-8)
    wm = cprf.derive_cryptographic_watermark(len(x), secret_key, nonce=f"{nonce}::TIME", strength=float(strength))
    return (x + wm * rms).astype(np.float32)


def extract_time_domain(rx_audio: np.ndarray, secret_key: str, nonce: str = "") -> float:
    x = np.asarray(rx_audio, dtype=np.float32)
    env = np.maximum(ndi.gaussian_filter1d(np.abs(x), sigma=40.0, mode="reflect"), 1e-8)
    v = np.clip(x / env, -3.5, 3.5)
    v = v - np.mean(v)
    wm = cprf.derive_cryptographic_watermark(len(v), secret_key, nonce=f"{nonce}::TIME").astype(np.float32)
    return float(np.dot(v, wm) / (np.linalg.norm(v) + 1e-12))


def calibrate_strength_for_target_snr(
    clean: np.ndarray,
    target_snr_db: float,
    embed_fn: Callable[[np.ndarray, str, float], np.ndarray],
    secret_key: str,
    lo: float = 0.0005,
    hi: float = 0.25,
) -> float:
    """Binary-searches scalar embedding strength so baseline distortion matches cD3/Hybrid SNR (H07)."""
    sig_pow = float(np.mean(clean ** 2) + 1e-12)
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        cand = embed_fn(clean, secret_key, mid)
        noise_pow = float(np.mean((cand - clean) ** 2) + 1e-12)
        snr_v = 10.0 * np.log10(sig_pow / noise_pow)
        if snr_v > target_snr_db:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def compute_signal_metrics(clean: np.ndarray, modified: np.ndarray, sr: int = SR) -> Dict[str, Optional[float]]:
    """Computes genuine SNR, PESQ-wb, and STOI; returns None on error rather than hardcoded defaults."""
    c = np.asarray(clean, dtype=np.float32)
    m = _match_length(modified, len(c))
    noise = m - c
    snr_db = float(10.0 * np.log10((np.mean(c ** 2) + 1e-12) / (np.mean(noise ** 2) + 1e-12)))

    pesq_val: Optional[float] = None
    try:
        from pesq import pesq
        pesq_val = float(pesq(sr, c, m, "wb"))
    except Exception:
        pesq_val = None

    stoi_val: Optional[float] = None
    try:
        from pystoi import stoi
        stoi_val = float(stoi(c, m, sr, extended=False))
    except Exception:
        stoi_val = None

    return {"snr_db": snr_db, "pesq_wb": pesq_val, "stoi": stoi_val}
