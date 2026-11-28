# SecureAudio Trace: Benchmark Reproducibility Guide & Verification Protocol

## 1. Overview & System Scope
**SecureAudio Trace** provides a dual-layer audio watermarking and cryptographic provenance verification framework designed for speech authenticity and dispute resolution.

This guide provides step-by-step instructions for independent auditors and evaluators to reproduce all experimental benchmarks, run critical cryptographic security regression tests, and inspect machine-readable provenance manifests.

> **System Demarcation (Finding H08 Resolution)**: SecureAudio Trace is implemented and evaluated as an **experimental, locally operated cryptographic timestamped provenance registry** and dispute arbitration prototype. For production legal admissibility, integration with an accredited external RFC 3161 Time-Stamp Authority (TSA), statutory identity KYC, and jurisdictional governance remains external future work.

---

## 2. Environment Requirements & Setup

### 2.1 Supported Platforms & Python
- **Operating Systems**: Windows 10/11 (PowerShell/CMD), Linux (Ubuntu 20.04+), macOS (12+)
- **Python Version**: Python 3.10 to 3.13 (64-bit)

### 2.2 Dependency Installation
Install all required mathematical, signal processing, machine learning, and cryptographic libraries:
```bash
pip install -r requirements.txt
# Or for exact frozen lockfile reproduction (Finding M06):
pip install -r requirements_lock.txt
```

Key core dependencies (`requirements_lock.txt`):
- **Signal Processing & Wavelets**: `PyWavelets==1.8.0` (`pywt` in the 14 Nov 2026 parent benchmark manifest `outputs/execution_environment_manifest.json` & `requirements_lock.txt`; `PyWavelets==1.10.0` in the clean-install smoke-test manifest `outputs/clean_zip_smoke_test_report.json`), `scipy==1.17.0` (pinned in `requirements_lock.txt` & canonical 14 Nov 2026 benchmark `run_20261114-065856`; subsequent clean-ZIP smoke-test host environment ran `scipy==1.18.1`, documented transparently below), `soundfile==0.14.0`, `numpy==2.4.1`, `julius`
  - **Dependency Version Difference & Empirical Equivalence Verification (Finding M03 / M04 & SciPy Note)**: Both environment manifests (`outputs/execution_environment_manifest.json` logging `pywt.__version__ == 1.8.0` and `scipy == 1.17.0`, and `outputs/clean_zip_smoke_test_report.json` logging `PyWavelets == 1.10.0` and `scipy == 1.18.1`) are preserved transparently. Executing the exact same fixed real-speech WAV (`ls_3729_3729-6852-0000.wav`) through isolated `PyWavelets 1.8.0` and `1.10.0` subprocesses (`scripts/verify_pywavelets_equivalence.py`, logged in `outputs/pywavelets_version_equivalence_report.json`) confirms **`0.000e+00`** maximum absolute difference across the `db4` filter bank, `cA3`/`cD3`/`cD2`/`cD1` coefficients, and watermarked waveform, with **`0.0`** difference across `SNR`, `PESQ`, `STOI`, keyed `Z_max`, and wrong-key `Z_max`. Under the smoke-test host (`scipy==1.18.1`), all `35/35` `pytest` tests and the representative live audio verification + Demucs DNS64 check pass cleanly; for exact bit-for-bit reproduction of the archived 14 Nov 2026 6-suite benchmark (`run_20261114-065856`), install `requirements_lock.txt` (`PyWavelets==1.8.0`, `scipy==1.17.0`).
- **Perceptual Quality Metrics**: `pesq` (ITU-T P.862), `pystoi==0.4.1` (STOI)
- **Deep Learning & External SE**: `torch==2.14.1+cpu`, `torchaudio==2.11.0+cpu`, `speechbrain==1.1.2`
- **Asymmetric Cryptography & Locking**: `cryptography==50.0.0` (Ed25519; watermark key derivation uses Python stdlib `hashlib.pbkdf2_hmac` domain-separated PBKDF2-HMAC-SHA256 followed by a custom `hmac` SHA-256 counter-based pseudorandom bitstream expansion), `filelock==3.32.3`
- **Document & Presentation Tooling**: `matplotlib`, `python-pptx`, `python-docx`, `markdown`, `gradio==6.30.0`

### 2.3 Offline External Neural Speech-Enhancement Checkpoints & Licensing (`H03` & `M06`)
All frozen external pretrained neural speech-enhancement checkpoints and standalone architecture loaders are packaged directly inside `models/external_se/` in both the workspace and `SecureAudio_Pro_v2.0.zip` (`100%` offline execution, zero network or `~/.cache/torch/hub` dependency):
- **Meta Research Demucs DNS64 (`facebookresearch_denoiser_dns64`)**:
  - **Packaged Checkpoint**: `models/external_se/meta_denoiser_dns64_state.pt` (`134,117,910` bytes, SHA-256: `66a1bdc1b6d1de2f0bbeb2ebfa9ef180e088f31f0a512a57de011b2080fe8e66`)
  - **Standalone Offline Loader**: `models/external_se/demucs_dns64_offline.py` (`load_demucs_dns64_offline()`)
  - **License**: MIT License (`facebookresearch/denoiser`)
- **SpeechBrain MetricGAN+ (`speechbrain/metricgan-plus-voicebank`)**:
  - **Packaged Checkpoint**: `models/external_se/metricgan_plus_voicebank/enhance_model.ckpt` (`7,676,657` bytes, SHA-256: `147bfb868ac9e1bfceac2952fd27564bc71ca48adfc2e16c639252ca6ca3d589`) + `hyperparams.yaml` (`SHA-256: 7bcc0835243c27f78907de0df27bc5f33d533a675787ab2eff34188404ea225a`)
  - **License**: Apache-2.0 License (`speechbrain/metricgan-plus-voicebank`)
- **Acquisition & Verification Script**: `python scripts/validate_environment.py` verifies all checkpoint SHA-256 digests against `outputs/speech_enhancement/external_models_freeze.json` (and `scripts/download_external_benchmarks.py` documents the original acquisition procedure).

---

## 3. Cryptographic, Transactional & Re-Audit Acceptance Test Suites (`pytest`: 35/35 Passed in Recorded Project Environment)

To verify all fail-closed Ed25519 grant/ledger guarantees, crash-safe SQLite-first WAL + `FileLock` cross-table ACID durability, derived JSONL mirror reconciliation (`H05`), hash-chain tamper detection, RFC 3161 DER `TimeStampReq` construction, subprocess worker isolation, self-contained offline external SE checkpoints (`H01`/`H03`), non-destructive `--skip-run` aggregation manifests (`H04`), cross-document metric parity (`M06`), exact `174`-WAV manifest parity (`M03`), and zero persistent mutation to packaged `outputs/authority_pki/`:

```bash
python -m pytest -v
```

### Verification Test Suites (`tests/` — 35 Total Pytest Functions / 15 Security Test Groups)
1. **`tests/test_critical_security_regression.py` (`16` pytest functions covering `15` security test groups):** Covers authority key isolation, anti-backdating, signed parent authorization binding, lineage chronological ordering, owner key pinning, replay/revocation/ledger fail-closed rollbacks, multi-hop lineage, canonical PCM hashing, zero hardcoded PESQ/STOI fallbacks, and `@pytest.fixture(autouse=True)` isolation.
2. **`tests/test_20261113_security_patch.py` (`7` pytest functions):** Covers duplicate genesis rejection (`ORIGINAL_ALREADY_REGISTERED`), v2.2/v2.1 downgrade forgery rejection, missing-trust-key fail-closed startup, `READ_ONLY` scope rejection, storage outage rollbacks, and `@pytest.fixture(autouse=True)` isolation.
3. **`tests/test_h02_transactional_authority.py` (`1` pytest function / `8` subchecks including `H05`):** Covers cross-table ACID rollback across SQLite `consumed_nonces` + `ledger_entries` + `ledger_hash_chain`, 8-thread genesis race & grant replay concurrency, hash-chain tamper detection, backup/restore verification, RFC 3161 DER `TimeStampReq`, subprocess signing isolation (`H02.7a`), HTTP separation (`H02.7b`), and `H05` crash-safe SQLite-first commit boundary + post-crash orphan JSONL reconciliation (`H02.8`). *(Total security pytest functions: `16 + 7 + 1 = 24`.)*
4. **`tests/test_20261113_reaudit_acceptance.py` (`11` QA acceptance pytest functions):** Covers `H01`/`H03` offline Demucs DNS64 & MetricGAN+ checkpoints inside `models/external_se/` and `SecureAudio_Pro_v2.0/`, `H02` DeepMark clip-level pass rates (`178/210 = 84.8%`) & `14x15` matrix, `H03` quality sweep joint pass rate (`42/60 = 70.0%`) & `val`-split operating-point selection, `H04`/`M04` statistical calibration (`1/5,400` and expanded `3/18,000` repeated trials), `H04` non-destructive `--skip-run` aggregation manifest isolation, `M01`/`M05` SE model families, `M02`/`M04`/`M06` cross-document and PPTX consistency, `20261114/20261115` QA acceptance checks, and `M03`/`M06` exact `174`-WAV inventory + `SHA256SUMS.txt` parity.

Machine-readable audit report is exported to `outputs/security_regression_report.json` (`15/15` security test groups, `24` security pytest functions, `11` QA acceptance pytest functions = `35/35` total `pytest` functions passed in the recorded project environment, logged in `outputs/pytest_35_of_35_execution.log`) with zero changes to `outputs/authority_pki/*.jsonl`.

---

## 4. Master Benchmark Execution & Non-Destructive Manifest Architecture (`H03`, `H04` & `M06`)

### 4.1 Option A: Full Fresh Re-Execution (Verified `2082.56s` Without `--skip-run`, `run_20261114-065856`)
To re-run all 6 empirical benchmark suites fresh from raw audio corpora:
```bash
python scripts/run_all_benchmarks.py
```
Executes:
- **Suite 1**: `scripts/test_quality_sweep.py` (Pre-registered `PESQ >= 4.50, STOI >= 0.990, Z >= 4.05` across `N=60` held-out real speech clips with per-clip failure categories (`H02`/`H04`), adaptive strength study on the 18 failed clips, 7-point `val` (`N=30`) Pareto sweep, synth sweep, & anchor).
- **Suite 2**: `scripts/run_deepmark_benchmark.py` (IEEE Access DeepMark `14` conditions on `15` held-out real speech clips with complete `14 x 15 = 210` `attack_by_recording_matrix` (`H03`) + `test_synth.wav` anchor).
- **Suite 3**: `scripts/test_speech_enhancement_attack.py` (Frozen offline `Meta Demucs DNS64`, `SpeechBrain MetricGAN+`, `DeepComplexFormantSE`, DSP filters, & fidelity-matched baselines).
- **Suite 4**: `scripts/test_overwriting_attack.py` (Isolated per-run overwriting collision `RUN-OVERWRITE-1794637919-9b9a2c63`, multi-attacker $K=1..5$, strength sweep $\alpha_{\text{Bob}}=0.010..0.050$, `100`-key adversarial search, `N=12` real-speech overwriting, & SQLite WAL genesis arbitration).
- **Suite 5**: `scripts/test_statistical_calibration.py` (`M=6` calibration `N=1,200` on `train`, primary held-out `N=5,400` clean+wrong-key validation [`1/5,400 = 0.0185%`, exact 95% Wilson CI `[0.0033%, 0.1048%]`], intermediate `N=9,000` all-90 validation [`4/9,000 = 0.0444%`], speaker-cluster & utterance-cluster bootstrap 95% CIs, & ROC/DET curves recorded in `outputs/full_benchmark_execution.log`).
- **Suite 6**: `scripts/evaluate_classifier.py` (Speaker/recording-disjoint 3-role evaluation: passive frozen & adversarially fine-tuned ResNet-18 vs keyed detector vs arbiter).

#### 4.1.1 Separate Follow-Up Expanded 18,000-Trial Calibration Audit (`EXPANDED-18K-CALIBRATION-20261115-GENUINE` — Finding M02 Resolution)
While the 14 Nov 2026 six-suite parent benchmark (`run_20261114-065856`, `outputs/full_benchmark_execution.log`, SHA-256 `9bbc7ba32877bb76e1e3141b94928fa62782e95900ba2bdf8db560cc036dbe8b`) generated the primary `N=5,400`-trial evaluation, the expanded `18,000`-trial validation is a **separate follow-up audit** with its own execution timestamp, command, log, SHA-256 digests, and audit-trail report:
- **Audit Trail ID & Timestamp**: `EXPANDED-18K-CALIBRATION-20261115-GENUINE` (`2026-11-15 12:20:16 UTC`, `633.16s`)
- **Command**: `python scripts/verify_18000_trial_reproduction.py`
- **Dedicated Execution Log**: `outputs/calibration/expanded_18000_trial_execution.log` (SHA-256: `cb633108ecf37fbbe00cf98ebb7ad0b40f516c5c2d802d9f4d96dff0464978f6`)
- **2 x 18,000 Repeated-Key-Trial Decisions Table (`36,000` Logged CSV Rows Across Overlapping `36 ⊂ 90` Recordings from `21` Speakers — Not `36,000` Independent Audio Recordings)**: `outputs/calibration/expanded_18000_raw_trial_decisions.csv.gz` (SHA-256: `4c787b9d38fdaf25f34a888a95655ea049ec8c26d4cab65c8333dac3e7e8794f`)
- **Audit Trail & Source Calibration Reports**: `outputs/calibration/expanded_18000_trial_audit_trail.json` & `outputs/calibration/statistical_calibration_report.json` (SHA-256: `359a9cd4447aead78534120e3794c8d000983da4717dabcf1813358668147659`)

Exports strictly separated typed CSV schemas and immutable full-run manifests:
- `benchmark_results_unified.csv` (`36` acoustic & DeepMark rows, with `Data_Provenance = FRESH_EXECUTION`, `Measurement_Run_ID = run_20261114-065856`, `Aggregation_Run_ID`, and `Dataset_SHA256`)
- `benchmark_classifier_metrics.csv` (`44` classification & confusion rows, with `Data_Provenance = FRESH_EXECUTION`, `Measurement_Run_ID = run_20261114-065856`, `Aggregation_Run_ID`, and `Dataset_SHA256`)
- `outputs/execution_environment_manifest.json` and `outputs/execution_manifest_full.json` (`FRESH_FULL_EXECUTION_VERIFIED`, including SHA-256 checksums for all `6` core modules, `6` JSON reports, external SE checkpoints, and `outputs/full_benchmark_execution.log`)
- `outputs/SHA256SUMS.txt` and per-run archive `outputs/runs/<run_id>/{manifest_full.json, stdout.log, SHA256SUMS.txt}`.

### 4.2 Option B: Non-Destructive Fast Aggregation Mode (`--skip-run`, Findings `H03` & `H04` Fixed)
To inspect and recompile unified CSVs without re-running long acoustic evaluations:
```bash
python scripts/run_all_benchmarks.py --skip-run
```
**Non-Destructive Manifest Separation & Verified Provenance Preservation (`H03`, `H04`):**
Running `--skip-run` **never overwrites** `outputs/execution_environment_manifest.json` or `outputs/execution_manifest_full.json`. Furthermore, when all 6 output JSON SHA-256 checksums match `outputs/execution_environment_manifest.json` (`status == FRESH_FULL_EXECUTION_VERIFIED`), `--skip-run` preserves `Data_Provenance = "FRESH_EXECUTION"` and `Measurement_Run_ID = "run_20261114-065856"` in `benchmark_results_unified.csv` and `benchmark_classifier_metrics.csv` while recording the aggregation event in `outputs/aggregation_manifest.json` (`Aggregation_Run_ID = agg_...`):
```json
{
  "benchmark_execution_mode": "PRECOMPUTED_AGGREGATION",
  "status": "PRECOMPUTED_AGGREGATION_VERIFIED",
  "reexecution_status": "AGGREGATION_ONLY_NOT_REEXECUTED",
  "preserved_full_run_manifest_path": "outputs/execution_environment_manifest.json",
  "manifest_certification_note": "Aggregated precomputed benchmark JSON artifacts into outputs/aggregation_manifest.json without overwriting outputs/execution_environment_manifest.json."
}
```

### 4.3 Option C: Standalone Clean-ZIP Independent Verification Protocol (`H01` Fix)
To independently verify the complete executable project (`SecureAudio_Pro_v2.0.zip`, including source modules, `174` real-speech WAVs, frozen offline neural checkpoints, and `requirements_lock.txt`) in a clean directory:
```bash
# 1. Verify exact SHA-256 of SecureAudio_Pro_v2.0.zip matches clean_zip_smoke_test_report.json
sha256sum SecureAudio_Pro_v2.0.zip

# 2. Extract SecureAudio_Pro_v2.0.zip to a fresh directory and verify all 17/17 pinned files
unzip SecureAudio_Pro_v2.0.zip -d clean_verify && cd clean_verify/SecureAudio_Pro_v2.0
sha256sum -c outputs/SHA256SUMS.txt

# 3. Validate checkpoints & 174-WAV manifest, run full 35-test pytest suite & live functional demo
python scripts/validate_environment.py
python -m pytest -v
python scripts/run_viva_live_demo.py
```
Recorded clean-extraction verification logs and JSON reports are packaged inside `SecureAudio_All_Documents_PDF_DOCX_PPTX.zip` as `outputs/clean_zip_smoke_test_verification.log` and `outputs/clean_zip_smoke_test_report.json`.

---

## 5. Unified Benchmark Results & Scientific Framing (15 Nov 2026 — Canonical Run `run_20261114-065856`)

Both execution modes export `benchmark_results_unified.csv` (`36` typed acoustic rows) and `benchmark_classifier_metrics.csv` (`44` typed evaluation rows) with the empirically calibrated $M=6$ threshold $\tau = 4.05$:

### 5.1 Multi-Corpus Real Speech Fidelity, Failure Categories & Validation Pareto Frontier (`alpha = 0.010`, `H04`)
- **Validation-Split Operating-Point Selection (`val` split, `N=30`, `7` speakers) & Like-for-Like Mode Ablation**:
  - $\alpha = 0.010$ (`closed_loop_target_z`) selected via 7-point sweep (`0.005, 0.007, 0.009, 0.010, 0.012, 0.015, 0.020`) on speaker-disjoint `val` split (`joint_pass_count = 21/30 = 70.0%`, 95% Wilson CI `[52.1%, 83.3%]`). Like-for-like ablation at $\alpha=0.010$: Open-Loop Scalar (`operating_mode="open_loop"`) achieves `12/30 = 40.0%` (`SNR = 34.45 dB, Z = 3.63`) vs Closed-Loop Target-Z `21/30 = 70.0%` (`SNR = 27.47 dB, Z = 7.14`; `outputs/quality_sweep/alpha_0_010_mode_ablation.csv`).
- **Held-Out Real Human Speech (`test` split, `N=60`, `14` unseen speakers across `LibriSpeech`, `Sinhala SLR30`, `CMU ARCTIC`)**:
  - **Simultaneous 3-Criterion Joint Compliance (Primary Outcome, `PASS_ALL_3_CRITERIA`) = `42/60 = 70.0%`** (95% Wilson CI `[57.5%, 80.1%]`; `LibriSpeech 26/32 = 81.25%`, `Sinhala SLR30 11/16 = 68.75%`, `CMU ARCTIC 5/12 = 41.67%`).
  - **Standalone Keyed Watermark Detection Rate (`Z_max >= 4.05` Sub-Metric Only, Reported Separately from `70.0%` Joint Compliance) = `58/60 = 96.7%`** (95% Wilson CI `[88.6%, 99.1%]`, mean $Z_{\max} = 6.58$), alongside marginal quality means: SNR = `24.96 dB` (`std 2.78`), PESQ-WB = `4.524` (`44/60 = 73.3% >= 4.50`, `59/60 = 98.3% >= 4.30`), STOI = `0.9976` (`60/60 = 100.0% >= 0.99`).
  - **Per-Clip Failure Breakdown (`18/60 = 30.0%` clips, `H04`):** `FAIL_PESQ_4_50_ONLY = 16/60` (`26.7%`, `[4.2549, 4.4963]`: `7` ARCTIC, `6` LibriSpeech, `3` Sinhala; all `16` have `STOI >= 0.9964` and `Z >= 4.13`), `FAIL_Z_4_05_ONLY = 2/60` (`3.3%`: `sin_6314_0130786402` $Z=3.962$, `sin_7183_0193989478` $Z=4.040`), `FAIL_STOI_0_99_ONLY = 0/60`, `FAIL_MULTIPLE_CRITERIA = 0/60`.
- **Synthetic Profile Sweep (`spk01..spk10`, `alpha = 0.010`)**:
  - SNR = `30.89 dB`, PESQ = `4.638`, STOI = `0.9945`, $Z_{\max} = 7.82$.
- **Legacy Tonal Anchor (`test_synth.wav`, `alpha = 0.010`)**:
  - SNR = `33.59 dB`, PESQ = `4.637`, STOI = `0.9631`, $Z_{\max} = 7.79$ (reported strictly separately from real human speech).

### 5.2 Three-Role Architecture Evaluation (Unkeyed Probe vs Keyed Detector vs Arbiter)
- **Role 1 — Passive Unkeyed Steganalysis Covertness Probe (`ResNet-18` STFT, `N=120` `test` clips)**:
  - Frozen ResNet-18 vs Hybrid: `Acc = 50.00%`, `ROC-AUC = 0.5094` (`TP=0, TN=60`).
  - Adversarially Fine-Tuned Probe (trained strictly on `train=84`, early-stopped on `val=30`): `Acc = 46.67%`, `ROC-AUC = 0.4775` — near-chance performance **under the evaluated passive probes** (watermarked speech is not reliably detected by the evaluated unkeyed probes).
- **Role 2 — Keyed Matched-Filter Affirmative Detector (`tau = 4.05`, same `N=120` `test` clips)**:
  - `Acc = 98.33%`, `TPR = 96.67%`, `FPR = 0.00%`, **`ROC-AUC = 1.00000`** (`TP=58, TN=60, FP=0, FN=2`).
- **Role 3 — Cryptographic Provenance Collision Arbiter (`M01`)**:
  - `9 / 9` (`100.0%`) held-out collisions resolved accurately to earliest verified local registrant under isolated SQLite-first WAL laboratory provenance arbitration.

### 5.3 Speaker- & Recording-Disjoint Corpus Split (`data/real_speech_manifest.csv`), Licensing & Synthetic Key Policy (`M02`)
Curates strictly `174` real speech utterances (`41` unique speakers, `174/174` WAV files on disk with zero unmanifested files) across `OpenSLR SLR12 LibriSpeech test-clean` (`96` clips, `CC BY 4.0`), `OpenSLR SLR30 Sinhala` (`48` clips, `CC BY-SA 4.0` share-alike), and `CMU ARCTIC` (`30` clips, BSD-style academic research license), strictly partitioned by `speaker_id` and `source_recording_id` (`train=84, val=30, test=60`). Pretrained checkpoints (`Meta Demucs DNS64` under MIT License and `SpeechBrain MetricGAN+` under Apache-2.0 License) and speech corpora are bundled for offline university thesis examination and reproducibility; before any public/external redistribution beyond academic examination, verify and preserve upstream attribution/share-alike notices (`CC BY 4.0`, `CC BY-SA 4.0`, BSD academic, MIT, Apache-2.0). In `data/test_manifest.csv`, all 500 synthetic test keys are explicitly labeled with `SYNTHETIC_TEST_FIXTURE_ONLY_DO_NOT_REUSE_` and `key_usage_policy = PUBLIC_SYNTHETIC_TEST_FIXTURE_NEVER_USE_IN_PRODUCTION`.

### 5.4 Held-Out Empirical Null Calibration & Speaker/Utterance Cluster CIs ($M=6$, `H06`)
- **Calibration Split (`train`, `15` clips, `N=1,200`)**: Covariance copula (`max |corr| = 0.378`) selects $\tau = 4.05$ (`0/1,200` false alarms, copula MC FWER `0.00020`).
- **Primary Stratified Held-Out Validation (`val+test` pooled, `36` clips, `21` speakers, `N=5,400`: `2,700` clean + `2,700` wrong-key watermarked)**:
  - At $\tau = 4.05$: **`1/5,400` false positive (`FWER = 0.000185 = 0.0185%`, exact 95% Wilson CI `[0.000033, 0.001048]` = `[0.0033%, 0.1048%]`, 95% utterance-cluster bootstrap CI `[0.000000, 0.000556]` = `[0.0000%, 0.0556%]`, 95% speaker-cluster bootstrap CI `[0.000000, 0.000625]` = `[0.0000%, 0.0625%]`, `overall ROC-AUC = 0.99199`, `EER = 3.477%`)**. Because the 95% Wilson upper confidence endpoint (`0.1048%`) slightly exceeds `0.1000%`, the observed point estimate and all 95% CIs are stated transparently without claiming a strict `<0.1%` upper-confidence guarantee.
  - Disaggregated by manifest split: `val_only` (`12` clips, `1,800` trials) = `0/1,800` (`0.0000%`, CI `[0.0000%, 0.2130%]`); `test_only` (`24` clips, `3,600` trials) = `1/3,600` (`0.0278%`, CI `[0.0049%, 0.1572%]`).
  - Expanded All-`90` Held-Out Validation (`val=30` + `test=60`, `21` speakers, `N=9,000` trials): **`4/9,000 = 0.0444%`** (95% Wilson CI `[0.0173%, 0.1142%]`, utterance-cluster bootstrap CI `[0.0111%, 0.0889%]`, speaker-cluster bootstrap CI `[0.0111%, 0.0852%]`).
  - **Separate Follow-Up Expanded `N=18,000` Audit (`EXPANDED-18K-CALIBRATION-20261115-GENUINE`, `15 Nov 2026`):** Evaluates `18,000` repeated key trials (`9,000` clean + `9,000` wrong-key) on two overlapping held-out cohorts ($36 \subset 90$ recordings across `21` unseen speakers; never pooled as `36,000` independent recordings):
    - **Phase 3b-1 (`36` stratified recordings, `21` speakers, `500` trials/clip):** **`3/18,000 = 0.0167%`** (`Z = [4.256425, 4.105374, 4.090234]`), descriptive trial-level 95% Wilson CI `[0.0057%, 0.0490%]`, utterance-cluster CI `[0.0000%, 0.0389%]`, speaker-cluster CI `[0.0000%, 0.0286%]`.
    - **Phase 3b-3 (`90` held-out recordings, `21` speakers, `200` trials/clip):** **`3/18,000 = 0.0167%`** (`Z = [4.152390, 4.620283, 4.068783]`), descriptive trial-level 95% Wilson CI `[0.0057%, 0.0490%]`, utterance-cluster CI `[0.0000%, 0.0389%]`, speaker-cluster CI `[0.0000%, 0.0349%]`.
  - Legacy $\tau = 3.45$ fails at **`10/5,400` (`FWER = 0.001852`, CI `[0.001006, 0.003406]`)**.

### 5.5 External Pretrained & DSP Speech Enhancement Evaluation (`N=12` Real Speech, `10` Speakers, `3` Neural Families)
- **Self-Contained Offline Pretrained Frozen Models (`models/external_se/`)**:
  - `Meta Demucs DNS64` (`facebookresearch_denoiser_dns64`, Encoder-Decoder U-Net + BiLSTM): mean $Z = 5.86$ (`mean Z loss = 0.302`), **`11/12 = 91.7%` passed** (95% Wilson CI `[64.6%, 98.5%]`; failed clip: `ls_4507_4507-16021-0000` at $Z=3.997$).
  - `SpeechBrain MetricGAN+` (`speechbrain_metricgan_plus_voicebank`, Perceptual Metric-Masking BiLSTM GAN): mean $Z = 5.17$ (`mean Z loss = 0.985`), **`10/12 = 83.3%` passed** (95% Wilson CI `[55.2%, 95.3%]`; failed clips: `ls_4507_4507-16021-0000` at $Z=3.588$ and `sin_6314_0000039087` at $Z=2.660$).
  - `DeepComplexFormantSE` (`deep_complex_formant_se_conv_bigru_v1`, Complex Spectral Mapping Conv2D-BiGRU): mean $Z = 6.13$ (`mean Z loss = 0.029`), **`12/12 = 100.0%` passed** (95% Wilson CI `[75.7%, 100.0%]`).
- **Classical DSP Vectors**: `Clean` (`6.16`, `12/12`), `LPF 3.5 kHz` (`6.16`, `12/12`), `Wiener MMSE` (`6.01`, `11/12`; failed clip: `ls_4507_4507-16021-0000`), `Berouti Spectral Sub` (`5.70`, `11/12`; failed clip: `ls_4507_4507-16021-0000`).
- **Fidelity-Matched & Perceptual-Matched Pareto Analysis**: At matched embedding SNR (`26.25–26.48 dB`), Hybrid maintains `PESQ = 4.482`, whereas `cD1` (`2.262`) and `Time-Domain` (`2.189`) suffer severe perceptual degradation (their higher raw $Z$ reflects $\sqrt{L_{\text{effective}}}$ over `25.6k–64k` unmasked samples). When constrained to matched transparent quality (`PESQ >= 4.45`), `cD1` collapses to `Z = 0.349` (`0/12 = 0%`) after `LPF 3.5 kHz` and `Time-Domain` drops to `7/12 (58.3%)` after `Demucs DNS64`. `18` paired WAV files + SHA-256 hashes are exported in `outputs/speech_enhancement/audio_samples/`.

### 5.6 IEEE Access DeepMark 14-Condition Robustness (`H05` Dual Granularity, `N=15` Real Speech, `11` Speakers)
- **Condition-Level Mean Verdict (`mean Z >= 4.05`)**: **`13/14` conditions pass** (`AWGN 15 dB` fails at mean $Z = 3.97 < 4.05$).
- **Clip-Level Evaluation Verdict (`Z >= 4.05` across `210` clip-condition trials)**: **`178/210` (`84.8%`, 95% Wilson CI `[79.3%, 89.0%]`) pass** — specifically `14/15` (`93.3%`) on `10` conditions (`Clean`, `MP3 192/128/64k`, `Resample 8k`, `LPF 4k/3k`, `Volume 0.5x/1.5x`, `Clip 80%`), `10/15` (`66.7%`) on `AWGN 25 dB` (`mean Z = 5.03`), `Pitch +1 Semi` (`mean Z = 4.49`), and `Pitch -1 Semi` (`mean Z = 4.52`), and `8/15` (`53.3%`) on `AWGN 15 dB`.

### 5.7 Overwriting Stress Scope & Multi-Attacker Resilience (`H07`, `M01`, `RUN-OVERWRITE-1794637919-9b9a2c63`)
- **Primary Collision (`test_synth.wav`, `RUN-OVERWRITE-1794637919-9b9a2c63`)**: `Alice Z = 7.79`, `Bob Z = 8.23`, `Random Z = 2.42` (`< 4.05`), resolved by chronology to **earliest verified local registrant: Alice**.
- **Repeated Sequential Overwrites ($K=1,2,3,5$)**: Surviving $Z_A = 7.80 \to 7.79 \to 7.42 \to 6.95$ (`4/4 >= 4.05`).
- **Varied Attacker Embedding Strength ($\alpha_{\text{Bob}} \in \{0.010, 0.015, 0.020, 0.030, 0.050\}$)**: Surviving $Z_A = 7.79 \to 7.82 \to 7.67 \to 7.30 \to 6.45$ (`5/5 >= 4.05`).
- **`100`-Key Adversarial Search & Jamming**: Worst-case surviving $Z_A = 7.31$ (`100/100 >= 4.05`); blind `cD3+cD4` subband jamming ($\alpha=0.020$) $Z_A = 7.99$; oracle leaked-key boundary $Z_A = 0.80$.
- **Real Speech Overwriting (`N=12` clips)**: `12/12` (`100%`) Alice survival (`mean Z_A = 6.79, min = 4.72`), `11/12` (`91.7%`) dual collision.

### 5.8 Live Functional Demo vs. Perceptual Quality Illustration (`M02`)
- **Functional Viva Demo (`scripts/run_viva_live_demo.py`, `demo_clean_speech.wav`)**: Passes **`4/4` functional workflow stages** (embed, keyed detection, wrong-key rejection, overwriting + isolated SQLite WAL arbitration), recorded as `"demo_status": "4_OF_4_FUNCTIONAL_DEMO_STAGES_PASSED"` in `outputs/viva_live_demo_verification.json`. However, `demo_clean_speech.wav` measures **`STOI = 0.9476 < 0.990`** (`"perceptual_quality_target_met": false`), so it is strictly labeled a **functional demonstration only** (`no "4/4 quality pass" claim`).
- **Separate High-Fidelity Held-Out Illustration (`ls_3729_3729-6852-0000.wav`)**: A separate real-speech test recording achieves `PESQ = 4.6074 >= 4.50`, `STOI = 0.9984 >= 0.990`, and `Z = 8.296 >= 4.05`, illustrating quality-target compliance without replacing the population-level held-out rate (`42/60 = 70.0%` simultaneous joint pass; `30%` miss $\ge 1$ strict target).

---

## 6. Document Compilation & Package Synchronization

To recompile all presentation artifacts, research papers, and synchronized distribution archives:
```bash
# 1. Compile HTML, PDF, DOCX documents with offline vector SVG math
python scripts/build_all_viva_documents.py

# 2. Package clean ZIPs, audit private key exclusion, and verify extraction
python scripts/repackage_clean_zips.py
```

### Generated Deliverables:
- `RESEARCH_PROPOSAL.pdf` / `.docx` / `.html`
- `RESEARCH_QA_REPORT.pdf` / `.docx` / `.html`
- `VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf` / `.html`
- `VIVA_PRESENTATION_DECK.pptx` / `.html`
- `SecureAudio_Trace_Viva_Defense_Package.zip`
- `SecureAudio_Trace_Viva_Defense_All_Files_Flat.zip`
- `SecureAudio_Pro_v2.0.zip`
