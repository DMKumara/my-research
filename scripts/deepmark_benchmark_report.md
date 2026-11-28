# DeepMark Audio Watermarking Robustness Benchmark

Evaluation based on **IEEE Access DeepMark Framework** across 14 Standard Signal Distortions.

| DeepMark Attack | PESQ (Clean vs Attacked) | STOI | SNR (dB) | Hybrid DWT-DCT Z-Score | DWT Wavelet Z-Score | Time-Domain Z-Score | Robustness Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No Attack (Clean)** | 4.64 | 0.998 | 40.6 dB | **10.14** (✅) | 11.76 (✅) | 33.06 (✅) | 🛡️ SURVIVED |
| **AWGN (25 dB)** | 4.50 | 0.955 | 24.9 dB | **9.98** (✅) | 11.36 (✅) | 32.93 (✅) | 🛡️ SURVIVED |
| **AWGN (15 dB)** | 3.85 | 0.714 | 15.0 dB | **8.93** (✅) | 9.48 (✅) | 32.68 (✅) | 🛡️ SURVIVED |
| **MP3 (192 kbps)** | 4.23 | 0.997 | 20.9 dB | **10.15** (✅) | 11.74 (✅) | 29.83 (✅) | 🛡️ SURVIVED |
| **MP3 (128 kbps)** | 4.23 | 0.997 | 20.9 dB | **10.15** (✅) | 11.74 (✅) | 29.83 (✅) | 🛡️ SURVIVED |
| **MP3 (64 kbps)** | 4.20 | 0.982 | 20.6 dB | **10.24** (✅) | 11.63 (✅) | 29.72 (✅) | 🛡️ SURVIVED |
| **Resample (8 kHz)** | 3.59 | 0.983 | 15.1 dB | **10.11** (✅) | 11.75 (✅) | 14.88 (✅) | 🛡️ SURVIVED |
| **LPF (4000 Hz)** | 3.46 | 0.989 | 15.5 dB | **10.12** (✅) | 11.74 (✅) | 16.20 (✅) | 🛡️ SURVIVED |
| **LPF (3000 Hz)** | 3.13 | 0.954 | 14.5 dB | **10.12** (✅) | 11.68 (✅) | 11.92 (✅) | 🛡️ SURVIVED |
| **Volume (0.5x)** | 4.64 | 0.998 | 6.0 dB | **10.14** (✅) | 11.76 (✅) | 33.06 (✅) | 🛡️ SURVIVED |
| **Volume (1.5x)** | 4.64 | 0.998 | 6.0 dB | **10.14** (✅) | 11.76 (✅) | 33.06 (✅) | 🛡️ SURVIVED |
| **Clip (80%)** | 4.63 | 0.996 | 37.2 dB | **10.07** (✅) | 11.74 (✅) | 32.98 (✅) | 🛡️ SURVIVED |
| **Pitch (+1 Semi)** | 1.10 | 0.400 | -1.4 dB | **-0.35** (❌) | -0.03 (❌) | -0.04 (❌) | ⚠️ DESYNC |
| **Pitch (-1 Semi)** | 2.77 | 0.505 | -2.9 dB | **-0.65** (❌) | -1.29 (❌) | -0.85 (❌) | ⚠️ DESYNC |
