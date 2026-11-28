=== IEEE ACCESS DEEPMARK AUDIO WATERMARKING ROBUSTNESS BENCHMARK ===
Input Audio: test_synth.wav (16 kHz, 5.00s)
Secret Key: Alice_SEUSL_SecureKey@2026

Condition / Attack Vector                 Type        SNR (dB)  PESQ    STOI    cD3 Z     Verdict
--------------------------------------------------------------------------------------------------
No Attack (Clean Baseline)                Baseline    40.62     4.64    0.9978  10.17     PASS
Additive Gaussian Noise (AWGN 25 dB)      Distortion  24.88     4.51    0.9576  9.67      PASS
Additive Gaussian Noise (AWGN 15 dB)      Distortion  15.00     2.28    0.7091  9.55      PASS
Lossy MP3 Compression (192 kbps)          Distortion  20.89     4.23    0.9973  10.16     PASS
Lossy MP3 Compression (128 kbps)          Distortion  20.89     4.23    0.9973  10.16     PASS
Aggressive Lossy MP3 (64 kbps)            Distortion  20.50     4.19    0.9828  10.07     PASS
Telephony Resampling (8 kHz)              Distortion  15.19     3.13    0.9858  10.21     PASS
Zero-Phase Low-Pass Filter (4000 Hz)      Distortion  15.43     3.39    0.9880  10.21     PASS
Zero-Phase Low-Pass Filter (3000 Hz)      Distortion  14.41     3.05    0.9486  10.21     PASS
Volume Attenuation (0.5x Gain)            Distortion  6.02      4.64    0.9978  10.17     PASS
Volume Amplification (1.5x Gain)          Distortion  6.02      4.64    0.9978  10.17     PASS
Amplitude Dynamic Clipping (80% Clamp)    Distortion  37.22     4.63    0.9962  10.10     PASS
Pitch Shift (+1 Semitone Desync)          Distortion  -1.45     1.10    0.3924  -0.64     FAIL_DESYNC
Pitch Shift (-1 Semitone Desync)          Distortion  -2.95     2.75    0.5082  -0.64     FAIL_DESYNC

Benchmark Summary: 12 of 14 evaluated conditions passed (Z >= 3.0).
Note: The 2 failing conditions (+-1 semitone pitch shift) exhibit subband phase desynchronization.
