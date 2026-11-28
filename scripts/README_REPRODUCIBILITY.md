# SecureAudio Trace: Benchmark Reproducibility Guide & Verification Protocol

## 1. Overview & System Scope
**SecureAudio Trace** provides a dual-layer audio watermarking and cryptographic provenance verification framework designed for speech authenticity and dispute resolution.

This guide provides step-by-step instructions for independent auditors and evaluators to reproduce all experimental benchmarks, run critical cryptographic security regression tests, and inspect machine-readable provenance manifests.

---

## 2. Environment Requirements & Setup

### 2.1 Supported Platforms & Python
- **Operating Systems**: Windows 10/11 (PowerShell/CMD), Linux (Ubuntu 20.04+), macOS (12+)
- **Python Version**: Python 3.10 to 3.13 (64-bit)

### 2.2 Dependency Installation
Install all required mathematical, signal processing, machine learning, and cryptographic libraries:
```bash
pip install -r requirements.txt
```

Key core dependencies:
- **Signal Processing & Wavelets**: `PyWavelets` (`pywt`), `scipy`, `soundfile`, `numpy`
- **Perceptual Quality Metrics**: `pesq` (ITU-T P.862), `pystoi` (STOI)
- **Deep Learning**: `torch`, `torchvision`, `torchaudio`
- **Asymmetric Cryptography**: `cryptography` (Ed25519, SHA-256 HKDF)
- **Document & Presentation Tooling**: `matplotlib`, `python-pptx`, `python-docx`, `markdown`

---

## 3. Cryptographic Security Regression Test Suite (C01, H01, H02, M03)

To independently verify the cryptographic parent authorization grant, replay attack prevention across service restarts, persistent revocation, and ephemeral authority key harness:

```bash
python tests/test_critical_security_regression.py
```

### Verification Criteria
All 9 core security regression suites must report `[PASS]` (100%):
1. **C01.1**: Authority private key exclusion audit (confirms `tsa_authority_private_key.pem` is strictly absent from client distribution packages).
2. **C01.2**: Tamper-evident hash chain integrity (detects unauthentic ledger entries).
3. **C01.3 (10-Step Cryptographic Grant Protocol)**:
   - *C01.3a*: Original asset enrollment binds `owner_public_key_fingerprint` to canonical v2.2 ledger.
   - *C01.3b*: Bare unauthenticated caller flags are rejected (`UNAUTHORIZED_DERIVATIVE_CLAIMANT`).
   - *C01.3c*: Insecure random string tokens are rejected (`INSECURE_GRANT_REJECTED`).
   - *C01.3d*: Grants signed under unregistered attacker keys are rejected (`UNREGISTERED_OWNER_KEY_REJECTED`).
   - *C01.3e*: Valid Ed25519 owner-signed grants successfully issue derivatives.
   - *C01.3f*: Grant replay across simulated service restarts is blocked via persistent nonce storage (`PARENT_GRANT_REPLAY_ATTACK`).
   - *C01.3g*: Expired timestamps are rejected (`PARENT_GRANT_EXPIRED`).
   - *C01.3h*: Claimant identity alteration is detected and rejected (`ALTERED_CLAIMANT_REJECTED`).
   - *C01.3i*: Unauthorized revocation attempts under non-owner keys are blocked (`UNAUTHORIZED_REVOCATION_REJECTED`).
   - *C01.3j*: Validly revoked grants remain blocked across service restarts via persistent revocation storage (`PARENT_GRANT_REVOKED`).
4. **C02**: Acoustic transparency assertions ($PESQ \ge 4.5$, $STOI \ge 0.99$).
5. **C03**: IEEE Access DeepMark multi-condition robustness ($Z \ge 3.45$ across 12/14 non-stretched conditions).
6. **C04**: Neural speech enhancement survivability ($Z \ge 3.45$).
7. **H01**: Replay attack resistance across persistent storage.
8. **H02**: Revocation enforcement across persistent storage.
9. **H07**: Statistical false-positive calibration ($\tau = 3.45$, $FWER \le 0.0010$).

---

## 4. Master Benchmark Execution & Manifest Generation (H08)

The experimental benchmark suite evaluates imperceptibility, robustness, neural denoiser survivability, dispute resolution, false-alarm calibration, and AI classifier behavior.

### 4.1 Option A: Full Fresh Re-Execution (Recommended for Evaluation)
To re-run all 6 empirical benchmark suites from scratch:
```bash
python scripts/run_all_benchmarks.py
```
This performs fresh calculations:
- **Suite 1**: `scripts/test_quality_sweep.py` (Imperceptibility trade-off envelope across corpus).
- **Suite 2**: `scripts/run_deepmark_benchmark.py` (IEEE Access DeepMark 14 attack conditions).
- **Suite 3**: `scripts/test_speech_enhancement_attack.py` (Neural SE & DSP denoisers).
- **Suite 4**: `scripts/test_overwriting_attack.py` (Adversarial overwriting & dispute arbitration).
- **Suite 5**: `scripts/test_statistical_calibration.py --trials 2000` (Empirical null distribution calibration).
- **Suite 6**: `scripts/evaluate_classifier.py --samples 1000` (AI detector evaluation on held-out manifest).

**Generated Manifest Status**:
Upon successful completion, `outputs/execution_environment_manifest.json` will certify:
```json
{
  "benchmark_execution_mode": "FRESH_FULL_EXECUTION",
  "status": "FRESH_FULL_EXECUTION_VERIFIED",
  "reexecution_status": "FRESH_EXECUTION_COMPLETED",
  "manifest_certification_note": "All benchmark suites re-executed fresh with verified assertions and complete dependency environment."
}
```

### 4.2 Option B: Fast Aggregation Mode (Inspection Mode)
To inspect and compile unified publication-ready results without re-running long acoustic evaluations:
```bash
python scripts/run_all_benchmarks.py --skip-run
```
**Generated Manifest Status**:
The manifest will record with full transparency:
```json
{
  "benchmark_execution_mode": "PRECOMPUTED_AGGREGATION",
  "status": "PRECOMPUTED_AGGREGATION_VERIFIED",
  "reexecution_status": "AGGREGATION_ONLY_NOT_REEXECUTED",
  "manifest_certification_note": "Aggregated precomputed benchmark JSON artifacts. Audio metrics were not recalculated in this invocation."
}
```

---

## 5. Unified Benchmark Results Table

Both modes export `benchmark_results_unified.csv` in the root workspace, summarizing:
- **Quality Sweep**: Multi-utterance imperceptibility envelope ($\alpha = 0.002$ to $0.020$).
- **DeepMark Robustness**: All 14 standard IEEE Access conditions.
- **Speech Enhancement**: Neural SE models (FB-ConvNet, Demucs-style Conv-TasNet) and DSP filters.
- **Overwriting Arbiter**: Alice original vs Bob adversarial overwriter timestamped resolution.
- **AI Sniffer Probe**: ResNet-18 detector metrics.

---

## 6. Document Compilation & Package Synchronization

To recompile all presentation artifacts, research papers, and synchronized distribution archives:
```bash
# 1. Compile HTML, PDF, DOCX documents with vector SVG math
python scripts/build_all_viva_documents.py

# 2. Package ultra-compatible clean ZIPs and verify extraction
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
