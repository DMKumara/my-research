# DeepMark Audio Watermarking Robustness Benchmark (13 Nov 2026 Held-Out Real Speech)

Evaluation based on **IEEE Access DeepMark Framework** across 14 Standard Signal Distortions on `N = 15` stratified held-out `test`-split real speech utterances (`11` unseen speakers across `LibriSpeech_test_clean`, `OpenSLR_SLR30_Sinhala`, and `CMU_ARCTIC`) at calibrated $M=6$ threshold **$\tau = 4.05$** (`outputs/deepmark/results_deepmark.json`).

**Dual-Granularity Summary (Finding H02 Resolution):**
- **Condition-Level Mean Criterion (`mean Z_max >= 4.05`):** **`13 / 14` conditions PASS** (`AWGN 15 dB` fails at mean $Z_{\max} = 3.97 < 4.05$).
- **Clip-Level Survival Criterion (`per-clip Z_max >= 4.05` across `14 × 15 = 210` trials):** **`178 / 210` (`84.76%`, 95% Wilson CI `[79.28%, 88.99%]`)**. Specifically, `10` conditions achieve `14 / 15` (`93.3%`, CI `[70.18%, 98.81%]`), `AWGN 25 dB` and `Pitch (±1 Semi)` achieve `10 / 15` (`66.7%`, CI `[41.71%, 84.82%]`), and `AWGN 15 dB` achieves `8 / 15` (`53.3%`, CI `[30.12%, 75.19%]`).

| DeepMark Attack | Mean PESQ | Mean STOI | Mean SNR (dB) | Hybrid Mean $Z_{\max}$ ($\pm$SD) | Median $Z_{\max}$ | Clip Pass Count (`Z >= 4.05`) | 95% Wilson CI | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No Attack (Clean)** | 4.64 | 1.000 | 96.5 dB | **6.27** ($\pm 1.70$) | 7.26 | 14 / 15 (`93.3%`) | `[70.2%, 98.8%]` | PASS |
| **AWGN (25 dB)** | 2.05 | 0.990 | 25.0 dB | **5.03** ($\pm 1.59$) | 5.72 | 10 / 15 (`66.7%`) | `[41.7%, 84.8%]` | PASS |
| **AWGN (15 dB)** | 1.26 | 0.944 | 15.0 dB | 3.97 ($\pm 1.12$) | 4.27 | 8 / 15 (`53.3%`) | `[30.1%, 75.2%]` | FAIL (`< 4.05`) |
| **MP3 (192 kbps)** | 4.50 | 1.000 | 24.7 dB | **6.28** ($\pm 1.71$) | 7.28 | 14 / 15 (`93.3%`) | `[70.2%, 98.8%]` | PASS |
| **MP3 (128 kbps)** | 4.50 | 1.000 | 24.7 dB | **6.28** ($\pm 1.70$) | 7.28 | 14 / 15 (`93.3%`) | `[70.2%, 98.8%]` | PASS |
| **MP3 (64 kbps)** | 4.40 | 1.000 | 24.3 dB | **6.21** ($\pm 1.71$) | 7.10 | 14 / 15 (`93.3%`) | `[70.2%, 98.8%]` | PASS |
| **Resample (8 kHz)** | 3.85 | 0.998 | 21.2 dB | **6.27** ($\pm 1.71$) | 7.27 | 14 / 15 (`93.3%`) | `[70.2%, 98.8%]` | PASS |
| **LPF (4000 Hz)** | 4.01 | 0.998 | 22.0 dB | **6.27** ($\pm 1.70$) | 7.26 | 14 / 15 (`93.3%`) | `[70.2%, 98.8%]` | PASS |
| **LPF (3000 Hz)** | 3.73 | 0.989 | 19.5 dB | **6.26** ($\pm 1.67$) | 7.25 | 14 / 15 (`93.3%`) | `[70.2%, 98.8%]` | PASS |
| **Volume (0.5x)** | 4.64 | 1.000 | 6.0 dB | **6.27** ($\pm 1.70$) | 7.26 | 14 / 15 (`93.3%`) | `[70.2%, 98.8%]` | PASS |
| **Volume (1.5x)** | 4.64 | 1.000 | 6.0 dB | **6.27** ($\pm 1.70$) | 7.26 | 14 / 15 (`93.3%`) | `[70.2%, 98.8%]` | PASS |
| **Clip (80%)** | 4.41 | 0.998 | 37.5 dB | **6.29** ($\pm 1.72$) | 7.31 | 14 / 15 (`93.3%`) | `[70.2%, 98.8%]` | PASS |
| **Pitch (+1 Semi)** | 1.29 | 0.847 | -1.7 dB | **4.49** ($\pm 1.44$) | 4.69 | 10 / 15 (`66.7%`) | `[41.7%, 84.8%]` | PASS (`BPO=12` Search) |
| **Pitch (-1 Semi)** | 1.32 | 0.859 | -1.8 dB | **4.52** ($\pm 1.60$) | 4.78 | 10 / 15 (`66.7%`) | `[41.7%, 84.8%]` | PASS (`BPO=12` Search) |

**Pitch-Search Ablation:** Without Stage-1 `BPO=12` pitch-search (`[-2..+2]` semitones), `Pitch (+1)` = `-0.04` (`0/15`) and `Pitch (-1)` = `0.11` (`0/15`); enabling pitch-search achieves `93.3%` exact semitone estimation accuracy (`10/15 = 66.7%` clip pass rate).
**Separate Legacy `test_synth.wav` Tonal Anchor:** Passes `14/14` conditions (`Clean 7.79`, `AWGN 25dB 7.25`, `AWGN 15dB 4.86`, `Pitch +1 = 5.80`, `Pitch -1 = 7.66`).
