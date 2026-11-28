# Academic Research Proposal

# **SecureAudio Trace for Reliable Audio Ownership Verification Against Watermark Overwriting and Neural Speech Enhancement Attacks**

---

### **Proposal Metadata & Institutional Classification (Approved Academic Research Proposal)**
* **Document Classification:** Academic Research Proposal (Pre-Execution Research Design, Problem Formulation, Methodology & Work Plan)
* **Companion Final Dissertation Deliverable:** For the completed empirical results, per-sample tables, and final 7-chapter dissertation analysis (`run_20261114-065856`), see `Final_Research_Report.pdf` (`Final_Research_Report.docx`).
* **Proposed Research Title:** SecureAudio Trace for Reliable Audio Ownership Verification Against Watermark Overwriting and Neural Speech Enhancement Attacks
* **Short Identifier:** SecureAudio Trace (`v2.3-QA5` Proposal Specification — Approved Final Viva Submission Freeze, `18 November 2026`)
* **Candidate Details:** **M. I. Ahamed** (`Registration No: SEU/IS/20/BS/084`, `Index No: BSCS-2020-084`, Final Year B.Sc. (Hons.) in Computer Science Candidate — *Approved Final Submission*)
* **Academic Supervision:** **Dr. M. A. M. Mohamed** (Senior Lecturer in Computer Science, Department of Computer Science, Faculty of Applied Sciences, SEUSL) & **Dr. A. L. Hanees** (Head, Department of Computer Science, SEUSL) — *Approved for Final Honours Viva*
* **Academic Level:** Final Year Undergraduate Honours Research Proposal (`Academic Year: 2026/2027`)
* **Discipline:** Computer Science / Information Security / Multimedia Forensics & Signal Processing
* **Institutional Department:** Department of Computer Science, Faculty of Applied Sciences, South Eastern University of Sri Lanka (SEUSL), Sammanthurai, Sri Lanka
* **Primary Focus Areas:** Digital Audio Provenance, Cryptographic Spread-Spectrum Watermarking, Wavelet-DCT Subband Anchoring, Neural Denoiser Survival, Transactional Dispute Arbitration

---

## 1. Introduction & Research Background

### 1.1 Context and Motivation
Zero-shot voice cloning, diffusion-based text-to-audio synthesis (e.g., AudioLDM, Tango), and neural audio codecs (e.g., EnCodec, SoundStream) allow adversaries to synthesize convincing human speech from reference clips as short as three seconds. Passive forensic detectors—such as spectral artifact classifiers and phase consistency checks—generalize poorly across unseen vocoders and lossy compression pipelines. Consequently, **proactive audio watermarking**, which embeds a cryptographically verifiable signature into the host audio before publication, is essential for reliable audio ownership verification.

### 1.2 Critical Vulnerabilities in Existing Watermarking Paradigms
Recent literature identifies three structural weaknesses in current state-of-the-art (SOTA) neural audio watermarking systems (such as AudioSeal and WavMark):
1. **Adversarial Overwriting Attacks (Yao et al., AAAI-26):** Unkeyed neural watermarkers embed into a shared latent space. When a secondary attacker embeds a new watermark over already-watermarked audio, the original watermark is overwritten ($\text{BER} \to 50\%$).
2. **Neural Speech Enhancement Removal (Gomez et al., IEEE TMM 2026):** Pretrained neural speech enhancement (SE) models treat high-frequency additive watermarks as background noise and strip them while preserving speech intelligibility.
3. **Lack of Cryptographic Key Binding (Kerckhoffs's Principle):** Relying on secret network weights rather than a user-held cryptographic secret key leaves provenance vulnerable once model checkpoints or APIs are exposed.

---

## 2. Problem Statement, Research Questions & Hypotheses

### 2.1 Formal Problem Statement
Given a clean host speech waveform $x \in \mathbb{R}^N$ sampled at $F_s = 16\text{ kHz}$ and an owner's secret key $K_A$, we seek an embedding operator $\mathcal{E}(x, K_A) \to x_w$ and a keyed verification operator $\mathcal{V}(x_s, K)$ that simultaneously satisfy:
1. **Perceptual Transparency:** $\text{PESQ}(x, x_w) \ge 4.50$ and $\text{STOI}(x, x_w) \ge 0.990$ on target speech.
2. **Statistical Key Separation under Bounded Overwriting:** For independent keys $K_A \neq K_B$, expected cross-correlation is near zero ($\mathbb{E}[\rho_{AB}] \approx 0$ with finite-sample variance $\text{Var}(\rho) \approx 1/M$), allowing $K_A$ to remain detectable after bounded overwriting by $K_B$.
3. **Formant-Corridor Survival under Neural Speech Enhancement:** Embedding within vocal formant subbands ($1000\text{--}2000\text{ Hz}$) preserves watermark detectability after passage through classical and neural speech denoisers.
4. **Multi-Hypothesis Family-Wise Error Rate (FWER) Control:** Across $M = 6$ joint detection hypotheses (DWT-DCT plus 5 pitch-shift hypotheses), the calibrated decision threshold $\tau$ controls false-positive rate below $0.1\%$ ($\alpha_{\text{FWER}} \le 0.001$).

### 2.2 Research Questions (RQs) & Hypotheses
* **RQ1 (Statistical Key Separation under Bounded Overwriting):** Can PBKDF2-HMAC-SHA256 counter-mode sequences embedded in wavelet-DCT subbands preserve the primary watermark under bounded secondary overwriting ($K=1..5$ attackers) and resolve chronological priority via a local Ed25519 + SQLite WAL provenance ledger?
* **RQ2 (Formant-Aligned Denoising Survivability):** Does anchoring watermark energy in Stage-2 Level-4 `db4` `cD3+cD2` formant subbands (`1000–4000 Hz`) and Stage-1 log-frequency formant bins (`400–3392 Hz`) survive both classical DSP filters and pretrained external neural speech enhancers (`Meta Demucs DNS64`, `SpeechBrain MetricGAN+`)?
* **RQ3 (Quality–Detection Pareto Trade-Off):** What embedding strength $\alpha$ selected on a speaker-disjoint validation split balances perceptual fidelity ($\text{PESQ}, \text{STOI}, \text{SNR}$) and calibrated detection ($Z_{\max} \ge \tau$) on held-out multilingual human speech?
* **RQ4 (Passive Covertness vs. Keyed Verification):** Can the proposed keyed matched-filter detector achieve high discrimination while unkeyed passive STFT ResNet-18 steganalysis probes remain near random chance ($\text{AUC} \approx 0.50$)?

---

## 3. Aims and Specific Objectives

### Primary Aim
To design, implement, and empirically evaluate **SecureAudio Trace**, a key-dependent hybrid audio watermarking and local provenance arbitration framework resilient to bounded overwriting and tested neural speech enhancement transformations.

### Specific Objectives
1. **Design the Dual-Domain Watermarking Engine (`watermark_engine.py`, `crypto_prf.py`):** Implement domain-separated PBKDF2-HMAC-SHA256 (`10,000` iterations, `dklen=64`-byte / `512`-bit derived key output; effective security bounded by user passphrase entropy) followed by a custom HMAC-SHA256 counter-based pseudorandom bitstream expansion (`Block_i = HMAC-SHA256(K_derived, Nonce || uint32_be(i))`, starting at counter `0`), Stage-1 `BPO=12` log-frequency pitch synchronization ($\pm 2$ semitones), and Stage-2 Level-4 `db4` DWT (`cD3` `90%` + weighted `cD2` `55%`) + Type-II DCT embedding.
2. **Build the Crash-Safe Local Provenance Authority (`authority_service.py`, `crypto_provenance.py`):** Implement an ACID SQLite WAL + `FileLock` hash-chain ledger with RFC 8032 Ed25519 signatures and owner key pinning to identify the earliest verified local registrant during overwriting collisions.
3. **Curate a Speaker-Disjoint Multi-Corpus Human Speech Dataset (`N = 174` Clips, `41` Speakers):** Partition `OpenSLR SLR12 LibriSpeech test-clean` (`96`), `OpenSLR SLR30 Sinhala` (`48`), and `CMU ARCTIC` (`30`) into speaker-disjoint `train` (`84`), `val` (`30`), and held-out `test` (`60`) splits.
4. **Execute Six Pre-Registered Reproducible Benchmark Suites:**
   - **Suite 1 (`test_quality_sweep.py`):** Validation Pareto sweep ($\alpha \in [0.005, 0.020]$) on `val` (`N=30`) and per-clip quality/detection audit on held-out `test` (`N=60`).
   - **Suite 2 (`run_deepmark_benchmark.py`):** 14-condition IEEE Access DeepMark benchmark on `N=15` held-out clips (`14 x 15 = 210` trials), reporting both condition-mean and per-clip pass rates.
   - **Suite 3 (`test_speech_enhancement_attack.py`):** Evaluation across 1 clean reference and 6 transformations (`Berouti`, `Wiener`, `LPF 3.5k`, `DeepComplexFormantSE`, frozen `Meta Demucs DNS64`, and frozen `SpeechBrain MetricGAN+`) on `N=12` held-out clips.
   - **Suite 4 (`test_overwriting_attack.py`):** Single and repeated overwriting ($K=1..5$), varied attacker strengths ($\alpha_{\text{Bob}} \in [0.010, 0.050]$), 100-key adversarial search, and `9/9` arbiter collision tests.
   - **Suite 5 (`test_statistical_calibration.py`):** Out-of-sample $M=6$ threshold calibration on `train` (`N=1,200`) and held-out false-positive validation on `36` stratified clips (`N=5,400` primary and `N=18,000` repeated-trial expansion) and all `90` held-out clips (`N=9,000` and `N=18,000` repeated trials), reporting Wilson, utterance-cluster, and speaker-cluster 95% CIs.
   - **Suite 6 (`evaluate_classifier.py`):** Three-role comparison (Passive ResNet-18 probe vs. Keyed Matched Filter vs. Provenance Arbiter) on `N=120` held-out test clips.

---

## 4. Proposed Methodology & System Architecture

```mermaid
flowchart TD
    A["Host Speech x (16 kHz)"] --> B["Stage 1: BPO=12 Log-Freq STFT Sync (400-3392 Hz)"]
    B --> C["Stage 2: Level-4 db4 DWT (cD3 90% + Weighted cD2 55%) + Type-II DCT"]
    K["Secret Passphrase K_A (>=6 chars)"] --> P["512-bit PBKDF2-HMAC-SHA256 + Counter-Mode PRF"]
    P --> C
    C --> D["Watermarked Speech x_w + SQLite WAL Ed25519 Genesis Record"]
    D --> E["Adversarial Channel: Overwriting / DeepMark / Demucs DNS64 / MetricGAN+"]
    E --> F["M=6 Pitch-Compensated Matched Filter (Calibrated tau = 4.05) + Provenance Arbiter"]
```

---

## 5. Research Schedule, Resources & Expected Deliverables

| Phase / Milestone | Schedule Window | Planned & Executed Deliverables | Status (As of 18 Nov 2026 Freeze) |
| :--- | :---: | :--- | :---: |
| **Phase 1: Proposal & Formulation** | Jun – Jul 2026 | Literature review, threat model, mathematical formulation, and proposal approval (`RESEARCH_PROPOSAL.pdf`) | **COMPLETED** |
| **Phase 2: Core Engine & PKI Ledger** | Aug – Sep 2026 | `watermark_engine.py`, `crypto_prf.py`, `authority_service.py`, `crypto_provenance.py`, and security regression suite | **COMPLETED** |
| **Phase 3: Benchmarking & Dissertation** | Oct – 15 Nov 2026 | `174`-clip dataset, 6 benchmark suites (`run_20261114-065856`), `35/35` `pytest` verification, and `Final_Research_Report.pdf` | **COMPLETED** |
| **Phase 4: Viva Defense & Extensions** | Late Nov 2026 – Feb 2027 | Final Honours Viva examination, external RFC 3161 TSA federation, and IEEE journal/conference submission | **PLANNED / IN PROGRESS** |

### Key References
1. **L. Yao, C. Huang, S. Wang, et al.,** *"Yours or Mine? Overwriting Attacks Against Neural Audio Watermarking,"* in **Proc. The 40th AAAI Conference on Artificial Intelligence (AAAI-26)**, 2026, doi: `10.1609/aaai.v40i33.39997`, URL: `https://ojs.aaai.org/index.php/AAAI/article/view/39997`.
2. **A. M. Gomez, J. M. Martín-Doñas, and A. M. Peinado,** *"Exploiting Neural Speech Enhancement Models to Undermine Voice Watermarking,"* **IEEE Transactions on Multimedia**, 2026 (Accepted publication; author software/dataset releases: `https://gitlab.com/amgg/speech-watermark-identification-and-attacks` and `https://zenodo.org/records/19954829`; final volume/page numbers pending publisher assignment).
3. **S. Kovačević, E. Nešović, K. Pavlović, P. Nedić, and I. Djurović,** *"DeepMark Benchmark: Redefining Audio Watermarking Robustness,"* **IEEE Access**, vol. 14, pp. 62031–62044, 2026, doi: `10.1109/ACCESS.2026.3685903`, URL: `https://dblp.org/rec/journals/access/KovacevicNPND26.html`.
4. **R. S. Roman et al.,** *"Proactive Detection of Voice Cloning with Localized Watermarking (AudioSeal),"* in **Proc. ICML**, 2024.
5. **G. Chen et al.,** *"WavMark: Watermarking for Audio Generation,"* in **Proc. Interspeech**, 2024.
