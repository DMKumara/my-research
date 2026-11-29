# SecureAudio Trace: Audio Ownership Verification System (v2.3-QA5)

SecureAudio Trace is a cryptographic audio watermarking and transactional provenance verification system designed to resist both **Watermark Overwriting Attacks (AAAI-26)** and **Neural Speech Enhancement Attacks (IEEE TMM 2026)**.

## System Architecture

The application comprises four integrated modules powered by `watermark_engine.py`, `crypto_prf.py`, `crypto_provenance.py`, and `authority_service.py`:

1. **Tab 1: Creator (Watermark Embedding Engine)**
   - Implements Stage-1 `BPO=12` Log-Frequency Formant Synchronization (`400–3392 Hz`) + Stage-2 **Level-4 `db4` DWT (`cD3` `90%` + energy-weighted `cD2` `55%`) + Type-II DCT**, plus `cD1` and Time-Domain comparators.
   - Uses **domain-separated PBKDF2-HMAC-SHA256 (`10,000` iterations, `dklen=64`-byte / `512`-bit derived key output; effective guessing security bounded by user passphrase entropy) followed by a custom HMAC-SHA256 counter-based pseudorandom bitstream expansion** (`Block_i = HMAC-SHA256(K_derived, Nonce || uint32_be(i))`, starting at counter `0`, with `[REDACTED_SECRET_KEY]` zero-knowledge redaction and `DEMO ONLY` UI presets requiring fresh unique keys in non-demo use).
   - Held-out `N=60` real human speech (`LibriSpeech`, `Sinhala SLR30`, `CMU ARCTIC`) at calibrated $\alpha=0.010$ (`closed_loop_target_z`, vs. Open-Loop `12/30 = 40.0%` in like-for-like `val` ablation), reporting two strictly separated metrics:
     - **Simultaneous 3-Criterion Joint Compliance (`PESQ >= 4.50` $\land$ `STOI >= 0.990` $\land$ `Z_max >= 4.05`): `42/60 = 70.0%`** (95% Wilson CI `[57.5%, 80.1%]`; `18/60 = 30.0%` miss $\ge 1$ strict target: `16` PESQ-only, `2` Z-only).
     - **Standalone Keyed Watermark Detection Rate (`Z_max >= 4.05` evaluated independently of `PESQ >= 4.50`): `58/60 = 96.7%`** (95% Wilson CI `[88.6%, 99.1%]`, mean $Z_{\max} = 6.58$), alongside marginal quality means **PESQ = 4.524** (`44/60 = 73.3% >= 4.50`), **STOI = 0.9976** (`60/60 = 100% >= 0.99`), and **SNR = 24.96 dB**.

2. **Tab 2: Verifier (Non-Gating Passive Probe & $M=6$ Keyed Matched Filter)**
   - **Role 1 (Advisory Passive Diagnostic Probe):** Dual-channel STFT ResNet-18 yields near-chance separation (`AUC = 0.5094` frozen, `AUC = 0.4775` fine-tuned) on `N=120` held-out clips (*not detected by the evaluated STFT ResNet-18 probes; does not prove complete universal stealth against stronger steganalysis*).
   - **Role 2 (Affirmative Keyed Detector):** Evaluates normalized `cD3+cD2` DCT and `[-2, +2]` semitone log-frequency shifts (`M=6` hypotheses) at empirically calibrated threshold **$\tau = 4.05$** (`Acc = 98.33%`, `FPR = 0.00%`, `ROC-AUC = 1.00000`; held-out `N=5,400` trial-level empirical FAR across `36` pooled `val+test` clips `= 1/5,400 = 0.000185`, 95% Wilson CI `[0.000033, 0.001048]`, utterance-cluster CI `[0.000000, 0.000556]`, and expanded `3/18,000 = 0.0167%` repeated key trials on overlapping `36 ⊂ 90` recordings).

3. **Tab 3: Metrics Lab (Acoustic Evaluation & DeepMark + Pitch Shift Benchmark)**
   - Sensitivity curve generation across $\alpha \in [0.005, 0.050]$ + separate held-out real speech evaluation.
   - **13/14 DeepMark conditions pass condition-level mean $Z_{\max} \ge 4.05$** on held-out real speech (`N=15`, `11` unseen speakers; `178/210 = 84.8%` pooled per-clip pass rate), with per-clip pass rates of `14/15 (93.3%)` on 10 conditions, `10/15 (66.7%)` on **AWGN 25 dB** (`Z=5.03`), **Pitch (+1 Semi)** (`Z=4.49`), and **Pitch (-1 Semi)** (`Z=4.52`), and `8/15 (53.3%)` on **AWGN 15 dB** (`Z=3.97` FAIL), plus self-contained offline pretrained **Meta Demucs DNS64** (`Z=5.86`, `11/12 = 91.7%`, CI `[64.6%, 98.5%]`) and **SpeechBrain MetricGAN+** (`Z=5.17`, `10/12 = 83.3%`, CI `[55.2%, 95.3%]`).

4. **Tab 4: Arbiter Lab (Transactional Overwriting & Ownership Dispute Resolver)**
   - Evaluates competing keys simultaneously (`Alice Z = 7.79`, `Bob Z = 8.23`, `Random Z = 2.42 < 4.05`).
   - Resolves collisions chronologically via **crash-safe SQLite-first WAL + `FileLock` hash-chain Ed25519 (RFC 8032) Genesis Timestamps** with post-commit derived JSONL mirror reconciliation, owner public-key enrollment, and RFC 3161 DER `TimeStampReq` generation (`9/9 = 100%` collision accuracy to earliest verified local registrant; `35/35` passing pytest security & acceptance tests).

---

## Installation & Running

### Prerequisites
- Python 3.10+
- PyTorch & TorchAudio
- PyWavelets (`pywt`), `soundfile`, `scipy`

### Environment Setup & Validation
```bash
python -m pip install -r requirements.txt
python scripts/validate_environment.py
```

### Launch Interactive Web Interface
```bash
python app.py
```
Or double-click `run_ui.bat` on Windows.

### Run Automated Reproducibility Benchmarks
```bash
python scripts/run_all_benchmarks.py
```
To inspect precomputed verified artifacts without re-running long neural suites:
```bash
python scripts/run_all_benchmarks.py --skip-run
```

---

## Final Release Verification & Provenance Status (`v2.3-QA5`)

1. **Statistical Calibration Wording (`app.py`):** All legacy `FWER <= 0.001` guarantee strings and `>99.9% confidence` individual ownership claims are removed. `app.py` reports `Statistical Detection Pass (Z >= 4.05 — not standalone legal ownership proof)` alongside the empirically observed primary held-out false-positive rate `1/5,400 = 0.0185%` (95% Wilson CI `[0.0033%, 0.1048%]`, noting that the upper 95% bound slightly exceeds the nominal `0.1%` target) and separate expanded repeated-key trials (`3/18,000 = 0.0167%`).
2. **Historical Measurement vs. Final Release Hash Separation:** Original **14 November 2026** canonical measurement-run hashes (`run_20261114-065856`: `app.py = c7a89a98...`, `crypto_prf.py = e36cf57e...`, `watermark_engine.py = 71828d38...`) are archived immutably in `outputs/runs/run_20261114-065856/manifest_full.json` and listed separately from the **20 November 2026** final-release hashes (`app.py = a9a73d7d...`, `crypto_prf.py = 8f55b8d5...`, `watermark_engine.py = cd2c3d6e...`) in `outputs/execution_environment_manifest.json`, `outputs/SHA256SUMS.txt` (`17/17 PASS`), and `FINAL_SUBMISSION_MANIFEST.json`.
3. **Document Page-Count Alignment:** `RESEARCH_QA_REPORT.pdf` (`95 pages`) and `QA_EXECUTIVE_SUMMARY.pdf` (`5 pages`, explicitly referencing `RESEARCH_QA_REPORT.pdf (95 pages)`) are synchronized identically across workspace root and frozen release archives. The SEUSL-formatted Honours Thesis (`SEUSL_Honours_Thesis_SecureAudio_Trace.docx/.pdf`) is synchronized at `66 pages` (`0` blank pages).
4. **SciPy Environment Version Difference (`1.17.0` vs. `1.18.1`):** Canonical 6-suite benchmarks (`run_20261114-065856`) and `requirements_lock.txt` used **SciPy `1.17.0`**, whereas clean-ZIP smoke-test validation (`outputs/clean_zip_smoke_test_report.json`) executed on a verification host with **SciPy `1.18.1`**. Cross-version bit-level SHA-256 parity (`e1612d877f4b21a7baceebc029f2db1c84b96b4189cdc561362bcca78e7a6daf`) and `35/35` passing `pytest` tests confirm zero behavioral divergence.
5. **Single Synchronized Release (`v2.3-QA5`):** Source modules, `outputs/SHA256SUMS.txt` (`17/17 PASS`), `FINAL_SUBMISSION_MANIFEST.json`, all 4 frozen archives in `FINAL_DOWNLOADS/`, and the automated `35/35` `pytest` suite all match the exact `v2.3-QA5` release.

