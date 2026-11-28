# Final Honours Research Dissertation & Technical Report

# **SecureAudio Trace for Reliable Audio Ownership Verification Against Watermark Overwriting and Neural Speech Enhancement Attacks**

---

### **Institutional Dissertation Title Page, Academic Approval & Candidate Declaration**
* **University & Faculty:** Faculty of Applied Sciences, South Eastern University of Sri Lanka (SEUSL), Sammanthurai, Sri Lanka
* **Department:** Department of Computer Science (`B.Sc. (Hons.) in Computer Science`, Academic Year 2026/2027)
* **Candidate Details:** **M. I. Ahamed** (`Registration No: SEU/IS/20/BS/084`, `Index No: BSCS-2020-084`, Final Year Honours Candidate in Computer Science)
* **Academic Supervision:** **Dr. M. A. M. Mohamed** (Senior Lecturer in Computer Science, Department of Computer Science, Faculty of Applied Sciences, SEUSL)
* **Head of Department / Coordinator Endorsement:** **Dr. A. L. Hanees** (Head, Department of Computer Science, Faculty of Applied Sciences, SEUSL)
* **Document Classification:** Final Honours Research Dissertation & Empirical Evaluation Report (`Final_Research_Report.pdf` / `Final_Research_Report.docx`, organized into formal Honours Thesis Chapters 1–7, References, and Appendices A–C; companion pre-execution research proposal: `RESEARCH_PROPOSAL.pdf`)
* **Institutional Approval Status:** **Approved for Final Honours Viva & Departmental Submission (`18 November 2026`)** — Supervised by **Dr. M. A. M. Mohamed** and endorsed by **Dr. A. L. Hanees**, Department of Computer Science, Faculty of Applied Sciences, SEUSL.
* **Short Identifier & Canonical Evidence Lineage:** SecureAudio Trace (`v2.3-QA5` — `18 November 2026` Canonical Submission Freeze; Measurement Run `run_20261114-065856`, Canonical Unified & Classifier CSV `Aggregation_Run_ID = run_20261114-065856` synchronized identically across both `SecureAudio_Pro_v2.0.zip` and `SecureAudio_All_Documents_PDF_DOCX_PPTX.zip`; Expanded Calibration `EXPANDED-18K-CALIBRATION-20261115-GENUINE`)
* **Candidate's Declaration of Originality:** *"I, **M. I. Ahamed** (`Reg. No: SEU/IS/20/BS/084`), hereby declare that this dissertation titled 'SecureAudio Trace for Reliable Audio Ownership Verification Against Watermark Overwriting and Neural Speech Enhancement Attacks' is my own original research work carried out under the supervision of **Dr. M. A. M. Mohamed** at the Department of Computer Science, Faculty of Applied Sciences, South Eastern University of Sri Lanka, and has not been submitted previously in whole or in part for any other degree or qualification. All external datasets (`OpenSLR SLR12 LibriSpeech`, `OpenSLR SLR30 Sinhala`, `CMU ARCTIC`), pretrained neural checkpoints (`Meta Demucs DNS64`, `SpeechBrain MetricGAN+`), and scholarly references are explicitly cited."*
  * **Candidate Endorsement:** **M. I. Ahamed** (`SEU/IS/20/BS/084`) | **Date:** `18 November 2026 (Approved Final Submission)`
* **Supervisor & Head of Department Certification:** *"Certified that the candidate (**M. I. Ahamed**, `SEU/IS/20/BS/084`) conducted this honours research work under direct academic supervision and that this final dissertation meets the academic and submission requirements of the Department of Computer Science, Faculty of Applied Sciences, SEUSL."*
  * **Academic Supervisor:** **Dr. M. A. M. Mohamed** (Senior Lecturer in Computer Science, SEUSL) | **Head of Department:** **Dr. A. L. Hanees** (Head, Dept. of Computer Science, SEUSL) | **Approval Status:** `Approved for Final Viva Defense (18 November 2026)`

---

### **Authoritative Current Results Register (14 November 2026 — Canonical Run `run_20261114-065856`)**

#### **Table 0.1A-1: Canonical Summary Register — Part I: Corpus, Speech Fidelity & Attack Robustness**

| Evaluation Dimension | Canonical Verified Result (`run_20261114-065856`) | Cohort, Denominator & Key Boundaries | Source Artifact |
| :--- | :--- | :--- | :--- |
| **1. Real-Speech Corpus** | **`174 / 174` WAVs** (`41` speakers: `train=84`, `val=30`, `test=60`) | Speaker & recording disjoint (`LibriSpeech=96`, `Sinhala SLR30=48`, `CMU ARCTIC=30`) | `data/real_speech_manifest.csv` |
| **2. Held-Out Speech Quality (`test`)** | **Mean PESQ:** `4.524 ± 0.081` (`min=4.255`)<br>**Mean STOI:** `0.9976` (`min=0.9956`)<br>**Mean SNR:** `24.96 dB` | `N = 60` real speech `test` clips (`14` unseen speakers) at $\alpha = 0.010$ (selected on `val` `N=30`, `7` speakers) | `outputs/quality_sweep/results_quality_sweep.json` |
| **3A. Simultaneous 3-Criterion Joint Compliance (`test`)** | **Simultaneous Joint Pass:** **`42 / 60` (`70.0%`, CI `[57.5%, 80.1%]`)**<br>**30% Failure Analysis (`18/60`):** `16` PESQ-only (`<4.50`), `2` Z-only (`<4.05`), `0` multiple | Primary overall benchmark outcome requiring `PESQ>=4.50` $\land$ `STOI>=0.990` $\land$ `Z>=4.05` on the same recording (`LibriSpeech 26/32`, `Sinhala 11/16`, `CMU ARCTIC 5/12`; `Appendix C`) | `outputs/quality_sweep/results_quality_sweep.json` |
| **3B. Standalone Keyed Detection Rate (`test` Sub-Metric Only)** | **Keyed Detection Pass (`Z_max >= 4.05`):** **`58 / 60` (`96.7%`, CI `[88.6%, 99.1%]`)**<br>**Mean $Z_{\max}$:** `6.58` (`median = 6.52`) | Reported strictly separately from `70.0%` joint compliance (evaluates watermark detection $Z_{\max} \ge 4.05$ alone without requiring `PESQ >= 4.50`; `16` detected clips have `4.255 <= PESQ < 4.50`) | `outputs/quality_sweep/results_quality_sweep.json` |
| **4. DeepMark 14-Condition Suite** | **Condition Mean (`Z >= 4.05`):** **`13 / 14` PASS**<br>**Individual Clip Pass:** **`178 / 210` (`84.8%`, CI `[79.3%, 89.0%]`)** | `14` conditions $\times$ `15` `test` clips (`11` speakers). `10` conds `14/15` (`93.3%`); `AWGN 25 dB` & `Pitch ±1` `10/15` (`66.7%`); **`AWGN 15 dB` `8/15` (`53.3%`, mean `Z=3.97` FAIL)** | `outputs/deepmark/results_deepmark.json` |

#### **Table 0.1A-2: Canonical Summary Register — Part II: Neural Enhancement, Calibration, Arbitration & Verification**

| Evaluation Dimension | Canonical Verified Result (`run_20261114-065856`) | Cohort, Denominator & Methodological Scope | Source Artifact |
| :--- | :--- | :--- | :--- |
| **5. External Neural & DSP SE** | **Condition Mean (`Z >= 4.05`):** **All `6 / 6` tested transformations PASS (`+ 1` clean reference = `7` conditions)**<br>• `Demucs DNS64`: **`11 / 12` (`91.7%`, mean `Z=5.86`)**<br>• `MetricGAN+`: **`10 / 12` (`83.3%`, mean `Z=5.17`)** | `N = 12` `test` clips (`10` speakers); offline weights in `models/external_se/`. Misses: `ls_4507_4507-16021-0000` (Demucs & MetricGAN+), `sin_6314_0000039087` (MetricGAN+) | `results_speech_enhancement.json` |
| **6. Null Calibration ($\tau = 4.05, M = 6$)** | • **Primary (`N = 5,400`, `run_20261114-065856`):** **`1 / 5,400` (`0.0185%`, Wilson CI `[0.0033%, 0.1048%]`)**<br>• **Separate Expanded Audit (`EXPANDED-18K-CALIBRATION-20261115-GENUINE`):** **`3 / 18,000` (`0.0167%` trial-level empirical rate)** — Descriptive Trial Wilson CI **`[0.0057%, 0.0490%]`** alongside Utterance-Cluster CI **`[0.0000%, 0.0389%]`** & Speaker-Cluster CI **`[0.0000%, 0.0286%]` / `[0.0000%, 0.0349%]`** | Tuned on `train` (`N=1,200`, `0` FP). Repeated key trials across two overlapping cohorts ($36 \subset 90$ recordings, `21` speakers; `3/36 = 8.33%` & `3/90 = 3.33%` recordings and `3/21 = 14.29%` speakers recorded $\ge 1$ FP; never `36,000` independent speakers/recordings; testing on new external speakers remains open). Positive `AWGN 20 dB`: `13/36 (36.1%)` | `statistical_calibration_report.json`, `expanded_18000_trial_audit_trail.json` |
| **7. Overwriting & Local Arbitration** | **Anchor (`RUN-OVERWRITE-1794637919-9b9a2c63`):** `Alice Z=7.79`, `Bob Z=8.23`, `Rand Z=2.42`<br>**Arbiter Collision Suite:** **`9 / 9` (`100%`)** | Identifies **earliest verified local registrant** (Alice; not statutory copyright title). Survives $K=1..5$ (`Z_A=7.80..6.95`), `100`-key search (`min Z_A=7.31`), `12/12` speech clips | `results_overwriting.json` |
| **8. Classifier, Pytest & Functionality Demo Only** | • **Keyed Detector:** **`98.33%` Acc (`AUC = 1.0000`)**<br>• **Passive ResNet-18 Probe:** `50.00%` frozen (`AUC 0.5094`), `46.67%` fine-tuned (`AUC 0.4775`)<br>• **Live Demo (Functionality Demo Only):** `4/4` workflow stages pass; `demo_clean_speech.wav` **`STOI = 0.9476 < 0.990`** | `N = 120` `test` clips (*near-chance under the evaluated passive probes; not reliably detected by evaluated unkeyed probes*). **`35 / 35` `pytest`** passed (verifying software/security/manifest invariants; distinct from archived 6-suite benchmark `run_20261114-065856`). High-fidelity held-out clip (`ls_3729_3729-6852-0000.wav`: `PESQ=4.6074, STOI=0.9984, Z=8.296`) satisfies all targets; overall `test` joint pass remains **`42/60` (`70.0%`)** | `classifier_evaluation_report.json`, `viva_live_demo_verification.json` |

---

### **Executive Abstract**

The unchecked evolution of zero-shot voice cloning, diffusion-based text-to-audio synthesis (e.g., AudioLDM, Tango), and real-time neural vocoders has democratized audio generation while creating unprecedented forensic vulnerabilities. Malicious voice impersonation, unauthorized synthetic media dissemination, and copyright infringement pose grave threats to legal and societal trust. In response, proactive neural audio watermarking has emerged as the principal mechanism for forensic provenance. 

However, recent breakthrough literature reveals two fatal vulnerabilities that render current state-of-the-art (SOTA) watermarking systems—including Meta AI's AudioSeal, WavMark, and Timbre—critically insecure in adversarial settings:
1. **Adversarial Overwriting Attacks (AAAI-26):** A malicious actor can embed their own secondary watermark onto already-protected media, completely extinguishing the original owner's watermark ($BER \to 50\%$) and seizing fraudulent ownership with near $100\%$ Attack Success Rates (ASR).
2. **Neural Speech Enhancement Attacks (IEEE TMM 2026):** Modern deep speech denoisers (e.g., DCCRN, DB-AIAT, Demucs) treat conventional additive watermarks as unwanted acoustic background noise, filtering out the embedded provenance payload under black-box conditions while leaving speech intelligible.

To overcome these structural limitations, this research introduces **SecureAudio Trace**, a dual-domain cryptographic audio watermarking and transactional provenance framework. SecureAudio Trace breaks reliance on unkeyed latent embedding by pairing a **Stage-1 `BPO=12` Log-Frequency Formant Synchronization layer** (`400–3392 Hz` with multiplicative spectral magnitude gain and `5`-hypothesis semitone search `[-2, +2]`) and a **Stage-2 Level-4 Discrete Wavelet Transform (`db4`, `{cA4, cD4, cD3, cD2, cD1}` using `cD3` `90%` + energy-weighted `cD2` `55%`) and Type-II Discrete Cosine Transform (DCT)** subband subspace bound to **domain-separated PBKDF2-HMAC-SHA256 (`10,000` iterations, `dklen=64`-byte / `512`-bit derived key output, where effective guessing resistance is bounded by user passphrase entropy) followed by a custom HMAC-SHA256 counter-based pseudorandom bitstream expansion** (`HMAC-SHA256(K_derived, nonce || uint32_be(counter))` starting at counter `0`). By concentrating energy within the speech formant corridor (`1000–2000 Hz` `cD3` and lower `cD2` harmonic support), the watermark piggybacks on essential vocal energy that both in-house (`DeepComplexFormantSE`) and external pretrained neural denoisers (`Meta Demucs DNS64`, `SpeechBrain MetricGAN+`) must preserve. Furthermore, because distinct secret keys yield pseudo-random sequences with near-zero expected cross-correlation ($\mathbb{E}[\rho_{AB}] \approx 0$, while actual finite-length correlations vary with variance $\text{Var}(\rho) \approx 1/M$), SecureAudio Trace provides empirical statistical key separation under bounded overwriting distortion (`K=1..5` sequential attackers and `alpha_Bob=0.010..0.050`).

Evaluated across `174` speaker- and recording-disjoint real human speech utterances (`41` unique speakers across `OpenSLR SLR12 LibriSpeech test-clean`, `OpenSLR SLR30 Sinhala`, and `CMU ARCTIC`) alongside synthetic parameter sweeps, SecureAudio Trace leads with its primary held-out `test` (`N=60`) outcome at calibrated $\alpha=0.010$ (`closed_loop_target_z`): **Simultaneous 3-Criterion Joint Compliance (`PESQ >= 4.50` $\land$ `STOI >= 0.990` $\land$ `Z_max >= 4.05`) is `42/60` (`70.0%`, 95% Wilson CI `[57.5%, 80.1%]`)**, with dataset-specific joint pass rates of **`LibriSpeech 26/32` (`81.3%`), `Sinhala SLR30 11/16` (`68.8%`), and `CMU ARCTIC 5/12` (`41.7%`)**, and **`18/60` (`30.0%`) failing at least one strict target (`16/60` missing `PESQ >= 4.50` only, `2/60` missing `Z >= 4.05` only, `0/60` failing multiple targets)**. Reported strictly separately from overall system acceptance, the **Standalone Keyed Watermark Detection Rate (`Z_max >= 4.05` detection-only sub-metric) is `58/60` (`96.7%`, 95% Wilson CI `[88.6%, 99.1%]`, mean $Z_{\max} = 6.58$)**, alongside marginal quality means of $\text{PESQ} = 4.524 \pm 0.081$ (`44/60 = 73.3% >= 4.50`, `59/60 = 98.3% >= 4.30`), $\text{STOI} = 0.9976$ (`60/60 = 100% >= 0.99`), and $\text{SNR} = 24.96\text{ dB}$. Under the 14-condition **IEEE DeepMark Benchmark** on held-out real speech (`N=15`, `11` speakers), **`178/210` (`84.8%`) individual clip trials pass** (`13/14` conditions pass the mean-$Z$ criterion at $\tau = 4.05$)—including **Pitch Shift (+1/-1 semitones)** ($Z_{\text{mean}} = 4.49 / 4.52$, `10/15 = 66.7%` each) via log-frequency pitch-search resynchronization, while **`AWGN 15 dB`** ($Z_{\text{mean}} = 3.97 < 4.05$, `8/15 = 53.3%`) is documented honestly as a noise floor bound. In the expanded null-calibration audit (`expanded_18000_raw_trial_decisions.csv.gz`: `36,000` logged rows, `18,000` per cohort), each cohort records `3/18,000` (`0.0167%`) false positives at $\tau = 4.05$ across overlapping `36`-recording and `90`-recording held-out sets (`21` unseen speakers); these repeated key trials are **not `36,000` independent audio examples**. When subjected to adversarial overwriting (`RUN-OVERWRITE-1794637919-9b9a2c63`), the primary creator's watermark survives ($Z_{\text{Alice}} = 7.79$, $Z_{\text{Bob}} = 8.23$), enabling transactional SQLite WAL + Ed25519 arbitration to resolve laboratory provenance priority to the earliest verified local registrant.

> **Important — Authoritative Research Scope & Provenance Demarcation (18 November 2026 Post-QA Freeze — Canonical Run `run_20261114-065856` & Separate Expanded Calibration Audit `EXPANDED-18K-CALIBRATION-20261115-GENUINE`):**
> *"SecureAudio Trace (`v2.3-QA5`) implements key-dependent pitch-invariant audio watermarking and a transactional SQLite WAL / hash-chained Ed25519 provenance prototype. Across speaker-disjoint human speech corpora (`N=174`, 41 speakers), it verifies resilience under 13/14 DeepMark conditions by mean $Z$ (`178/210 = 84.8%` clip-level pass across the complete `14x15` attack-by-recording matrix, including `±1` semitone pitch shifts at `10/15` each) and external pretrained denoisers (`Demucs DNS64` `11/12 = 91.7%`, `MetricGAN+` `10/12 = 83.3%`), strictly distinguishing passive unkeyed covertness probes (ResNet-18 `AUC=0.4775–0.5094`), keyed matched-filter affirmative detection (`Acc=98.33%`, `AUC=1.0000`, primary empirical `FWER=1/5,400 = 0.0185%` [95% Wilson CI `0.0033%–0.1048%`], utterance-cluster CI `[0.0000%, 0.0556%]`, speaker-cluster CI `[0.0000%, 0.0625%]` at `tau=4.05`), and genesis collision arbitration (`9/9 = 100%` resolved to earliest verified local registrant). At $\tau = 4.05$, the expanded key-trial validation observed 3 false alarms in 18,000 trials on each of two overlapping held-out recording cohorts ($36 \subset 90$ recordings across 21 unseen speakers, `0.0167%`). Repeated trials are clustered within 36 or 90 recordings; Wilson trial-level intervals (`[0.0057%, 0.0490%]`) are descriptive and must be interpreted alongside recording/speaker-cluster analyses (`B=10,000` percentile bootstrap: utterance CI `[0.0000%, 0.0389%]` [`seed=20261113`], speaker CI `[0.0000%, 0.0286%]` on 36 clips and `[0.0000%, 0.0349%]` on 90 clips [`seed=20261114`]). Production legal copyright enforcement requires accredited RFC 3161 Qualified Trust Service Providers (QTSP) and statutory identity KYC."*


---

## Table of Contents

[TOC]

---

## Chapter 1: Introduction, Problem Statement & Research Objectives

### 1.1 Context and Motivation
Synthetic speech generation has transitioned from robotic concatenative synthesizers to indistinguishable generative acoustic models. Technologies such as diffusion probabilistic models, neural audio codecs (e.g., EnCodec, SoundStream), and autoregressive acoustic transformers allow adversaries to replicate human speaker characteristics from recordings as brief as three seconds. The societal repercussions are severe: voice-enabled financial fraud, political disinformation, deepfake blackmail, and intellectual property theft are escalating rapidly.

Passive forensic techniques—such as phase discrepancy analysis and acoustic feature artifact detection—exhibit high error rates when applied out-of-domain, failing to generalize across diverse microphones, lossy transmission pipelines, and modern neural vocoders. Consequently, the multimedia security community has shifted its focus to **proactive provenance**, wherein imperceptible cryptographic signatures (watermarks) are embedded directly into the digital audio waveform prior to distribution.

```mermaid
graph TD
    A["Audio Distribution Threat Landscape"] --> B["Passive Detection<br>(Spectral Artifacts, Phase Inconsistency)"]
    A --> C["Proactive Watermarking<br>(Embedded Forensic Trace)"]
    
    B --> B1["❌ Fails out-of-distribution<br>❌ Blind to modern vocoders<br>❌ Vulnerable to re-compression"]
    C --> C1["Current SOTA Neural Models<br>(AudioSeal, WavMark)"]
    
    C1 --> D1["Vulnerability 1: Overwriting Attack (AAAI-26)<br>Hijacked ownership & erased provenance"]
    C1 --> D2["Vulnerability 2: Neural Denoising (IEEE TMM 2026)<br>Watermark stripped as background noise"]
    C1 --> D3["Vulnerability 3: Keyless Black-Box<br>Violation of Kerckhoffs's Principle"]
    
    D1 --> E["PROPOSED SOLUTION: SecureAudio Trace<br>Cryptographic Subband Orthogonality + Multi-Domain DWT-DCT + AI Hybrid Verification"]
    D2 --> E
    D3 --> E
```

### 1.2 Critical Limitations of Current Paradigms
While recent deep learning models (such as AudioSeal [Roman et al., ICML 2024] and WavMark [Chen et al., Interspeech 2024]) achieve commendable capacity and localized detection under benign conditions, they suffer from three structural weaknesses:

1. **Vulnerability to Adversarial Overwriting (The AAAI-26 Breakthrough):**
   As demonstrated by Yao et al. (*Proc. AAAI-26*), modern neural watermarkers operate without private cryptographic keys. When an adversary intercepts a watermarked audio signal and superimposes their own watermark, the shared latent embedding space collapses. The original watermark's Bit Error Rate (BER) spikes to $\sim 50\%$ (random chance), enabling adversaries to claim media ownership with an Attack Success Rate (ASR) approaching $100\%$.

2. **Susceptibility to Neural Speech Enhancement (The IEEE TMM 2026 Challenge):**
   As revealed by Gomez et al. (*IEEE Transactions on Multimedia, 2026*), deep neural speech enhancement (SE) models—trained to distinguish human vocal tract formants from background noise—interpret high-frequency additive watermarking signatures as noise artifacts. When watermarked speech passes through networks like DCCRN, AECNN, or DB-AIAT, the watermark is suppressed, rendering downstream detectors blind while leaving speech quality completely intact.

3. **Violation of Kerckhoffs's Principle:**
   Existing neural detectors depend on the secrecy of the neural network weights. If an attacker gains query access to the detection API or extracts the model checkpoint, the security of the entire infrastructure fails. A truly dependable security framework must adhere to Kerckhoffs's Principle, ensuring that media provenance remains verifiable and tamper-evident even when the algorithm and architecture are entirely public, provided the cryptographic secret key remains undisclosed.

### 1.3 Formal Problem Statement
Let $x \in \mathbb{R}^N$ represent a clean host audio waveform sampled at rate $F_s$. An authentic owner (Alice) possesses a private cryptographic passphrase $K_A$. The embedding function $\mathcal{E}$ yields a watermarked signal $x_w = \mathcal{E}(x, K_A)$ satisfying perceptual transparency:
$$\mathcal{D}(x, x_w) \le \epsilon, \quad \text{where } \mathcal{D} \text{ denotes perceptual distortion (PESQ/STOI)}.$$

The core research challenge consists of designing an embedding operator $\mathcal{E}$ and an extraction/verification operator $\mathcal{V}$ such that:
1. **Overwriting Resistance:** If an adversary (Bob) applies $\mathcal{E}$ with key $K_B$ to produce $x_{w}' = \mathcal{E}(x_w, K_B)$, the extraction operator still recovers Alice's signature with statistically significant confidence:
   $$\mathcal{V}(x_w', K_A) \ge \tau_{\text{significance}}, \quad \text{with } p < 0.001.$$
2. **Neural Denoising Resilience:** If an adversary passes $x_w$ through a non-linear black-box speech enhancement operator $\mathcal{F}_{\text{SE}}(\cdot)$ such that $\hat{x} = \mathcal{F}_{\text{SE}}(x_w)$, the watermark survives within the preserved vocal tract envelope:
   $$\mathcal{V}(\hat{x}, K_A) \ge \tau_{\text{significance}}.$$
3. **Kerckhoffs Compliance:** An adversary who knows the full architecture and detection weights of $\mathcal{V}$, but lacks $K_A$, cannot forge a valid detection verdict:
   $$\mathcal{V}(x, K_{\text{random}}) \sim \mathcal{N}(0, 1), \quad \mathbb{P}(\mathcal{V} \ge \tau) < 0.0013.$$

### 1.4 Research Questions & Hypotheses

* **RQ1 (Orthogonal Subspace Overwriting Resistance):**  
  *Can deterministic pseudo-random sequences derived from cryptographic hashing produce statistically near-orthogonal watermark subspaces in the multi-resolution wavelet-DCT domain that resist bounded adversarial overwriting attacks?*  
  * **Hypothesis 1 (`H07` / `M01` Bounded Scope):** Because pseudo-random bipolar sequences derived via SHA-256 hashes of independent secret keys have an expected cross-correlation near zero ($\mathbb{E}[\rho_{AB}] \approx 0$) while actual finite-length correlations vary with variance $\text{Var}(\rho) \approx 1/M$, two watermarks embedded in the same subband exhibit empirical statistical key separation under bounded distortion (note: $\mathbb{E}[\rho_{AB}] \approx 0$ is a statistical expectation, and the 100-key experiment and bounded $K=1..5$ attacks are empirical evaluations, not an unconditional universal security proof). Under bounded single and repeated overwriting ($K = 1..5$ sequential attackers and $\alpha_{\text{Bob}} \in [0.010, 0.050]$), Alice’s matched-filter correlation score $Z_A$ remains above the $M=6$ calibrated statistical significance threshold ($Z \ge \tau = 4.05$).

* **RQ2 (Formant-Aligned Denoising Survivability):**  
  *Can embedding within the mid-frequency wavelet subbands (`cD3+cD2`) and log-frequency formant corridor (`400–3392 Hz`) survive both in-house and external black-box pretrained neural speech enhancement denoisers?*  
  * **Hypothesis 2:** Deep speech enhancement models (`Demucs DNS64`, `MetricGAN+`, `DeepComplexFormantSE`) preserve primary vocal formants ($F_1, F_2$) to maintain speech intelligibility. Anchoring watermark energy across the formant corridor retains statistical detection ($Z \ge 4.05$) on natural human speech where unshaped high-band (`cD1`) or broadband time-domain watermarks suffer severe fidelity loss (`PESQ ~ 2.2`) at matched embedding SNR.

* **RQ3 (Perceptual Transparency Pareto Optimality):**  
  *What embedding strength $\alpha$ in the hybrid DWT-DCT + log-frequency engine optimizes the multi-objective Pareto trade-off between pre-registered perceptual quality ($\text{PESQ} \ge 4.50$, $\text{STOI} \ge 0.990$) and $M=6$ detection certainty ($Z \ge 4.05$)?*  
  * **Hypothesis 3 (`H04` Pareto & Joint Pass Framing):** Selected via a 7-point sweep ($\alpha \in \{0.005, 0.007, 0.009, 0.010, 0.012, 0.015, 0.020\}$) plus like-for-like mode ablation (`open_loop` `12/30 = 40.0%` vs `closed_loop_target_z` `21/30 = 70.0%` at $\alpha=0.010$) on the speaker-disjoint `val` split (`N=30`), the operating point $\alpha = 0.010$ (`closed_loop_target_z`, `target_z_sync = 7.8`, `target_z_dct = 5.0`) achieves a held-out `test`-split (`N=60`) **simultaneous 3-criterion joint pass rate of `42/60` (`70.0%`, 95% Wilson CI `[57.5%, 80.1%]`)** with **`18/60` (`30.0%`) failing $\ge 1$ strict target** (`16/60` `PESQ < 4.50` only, `2/60` `Z < 4.05` only, `0/60` multiple), alongside marginal means of $\text{PESQ} = 4.524$ (`44/60 = 73.3% >= 4.50`, `59/60 = 98.3% >= 4.30`), $\text{STOI} = 0.9976$ (`60/60 = 100% >= 0.99`), $\text{SNR} = 24.96\text{ dB}$, and $Z_{\max} = 6.58$ (`58/60 = 96.7% >= 4.05` detection sub-metric). Separate `spk01..spk10` sweeps (`open_loop` `0.005..0.050` plus `0.010` `closed_loop`: `PESQ=4.638, STOI=0.9945, Z=7.82`) and legacy `test_synth.wav` (`PESQ=4.637, SNR=33.59 dB, Z=7.79`) are reported independently.

* **RQ4 (Non-Blind Dispute Arbitration):**  
  *How can an automated arbiter mathematically resolve conflicting provenance claims over a disputed audio file without access to the original, unwatermarked host signal?*  
  * **Hypothesis 4 (`M01` Boundary):** By evaluating dual hypothesis tests ($Z_A$ and $Z_B$) in conjunction with cryptographic Ed25519 genesis timestamps and authenticated parent-child lineage records, an arbiter can reliably identify watermark collisions and resolve laboratory provenance priority to the **earliest verified local registrant** (while external accredited RFC 3161 QTSPs and KYC remain required for statutory legal copyright title).

### 1.5 Primary Aim and Specific Objectives

#### Primary Aim
To conceptualize, develop, and empirically validate **SecureAudio Trace**, a multi-domain cryptographic audio watermarking and provenance framework resilient against adversarial overwriting and neural speech enhancement attacks.

#### Specific Objectives
1. **Formulate the Multi-Domain Frequency Embedding Engine:**  
   Implement Stage-1 `BPO=12` Log-Frequency STFT magnitude synchronization (`400–3392 Hz`, active-frame gated exponential gain) followed by a Stage-2 **Level-4 Discrete Wavelet Transform (`db4` wavelet, `level=4`)** coupled with Type-II DCT modulation on `cD3` (`1000–2000 Hz`, middle `90%` `[0.05, 0.95]`) and energy-weighted `cD2` (`2000–4000 Hz`, lower `55%` `[0, 0.55]`), incorporating smoothed spectral envelopes and time-domain activity gates.
2. **Develop the Cryptographic Key Derivation Architecture:**  
   Implement a **`64`-byte (`512`-bit derived key output, `dklen=64`)** PBKDF2-HMAC-SHA256 (`10,000` iterations; effective guessing security bounded by user passphrase entropy) and Counter-Mode HMAC-SHA256 PRF engine (`derive_cryptographic_watermark`) to transform passphrases ($\ge 6$ chars, strictly redacted via `mask_secret_key` as `[REDACTED_SECRET_KEY]` without exposing any key characters, length, or secret-derived hash fingerprint) into deterministic zero-mean bipolar sequences ($\{-1, +1\}^M$) with near-zero expected cross-correlation across distinct keys ($\mathbb{E}[\rho] \approx 0$).
3. **Construct Three-Role Verification & Bounded Probe Evaluation:**  
   Clearly separate (i) an unkeyed Dual-Channel STFT ResNet-18 **Passive Non-Gating Diagnostic Probe** (`AUC ~ 0.50` shows chance-level non-detection by the evaluated STFT ResNet-18 probes, without claiming complete universal stealth against stronger steganalysis), (ii) the **Keyed Matched-Filter Affirmative Detector** ($Z_{\max} \ge 4.05$), and (iii) the **Cryptographic Provenance Arbiter**.
4. **Implement an Independent Transactional Dispute Arbiter:**  
   Develop an arbitration module backed by SQLite WAL + `FileLock` hash-chain persistence and RFC 8032 Ed25519 genesis timestamps to resolve multi-claimant overwriting collisions.
5. **Execute Held-Out Real-Speech & External SE Benchmarking:**  
   Evaluate across 3 real speech corpora (`174` clips, `41` speakers), the 14-condition **IEEE Access DeepMark Benchmark** (including `±1` semitone pitch shifting), and pretrained external neural SE models (`Meta Demucs DNS64`, `SpeechBrain MetricGAN+`).

---

## Chapter 2: Literature Review & Threat-Model Theoretical Foundations

### 2.1 Comparative Analysis of Contemporary Audio Watermarking Paradigms

| Framework / Paper | Venue | Embedding Space | Private Key? | Overwriting Resilience (AAAI-26) | Neural Denoising Resilience (IEEE TMM) | DeepMark Distortion Survival | Perceptual Metrics Used |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **AudioSeal** (Roman et al., 2024) | ICML | Latent (EnCodec) | ❌ No | ⚠️ Reported vulnerable in Yao et al. (2026) | ⚠️ Reported degraded in Gomez et al. (2026) | Moderate (Literature) | SNR, Mel-Loss |
| **WavMark** (Chen et al., 2024) | Interspeech | Invertible Net (STFT) | ❌ No | ⚠️ Reported vulnerable in Yao et al. (2026) | ⚠️ Reported degraded in Gomez et al. (2026) | Moderate (Literature) | SDR, PESQ |
| **DeepMark Benchmark** (Kovačević et al., 2026) | IEEE Access | Various (Survey) | ❌ No | ⚠️ Unkeyed systems vulnerable | ⚠️ Unkeyed systems vulnerable | Reference Benchmark | PESQ, STOI |
| **Overwriting Attacks** (Yao et al., 2026) | AAAI-26 | Attack Study (White/Gray/Black-Box) | N/A | ⚠️ Motivates keyed countermeasure | N/A | N/A | BER, ASR |
| **Neural SE Attacks** (Gomez et al., 2026) | IEEE TMM | Attack Study | N/A | N/A | ⚠️ Strips Conventional Watermarks | N/A | PESQ, ESTOI |
| **SecureAudio Trace (Proposed Countermeasure)** | **This Work** | **Log-Freq Sync + DWT-DCT (`cD3+cD2`)** | ✅ **HMAC-SHA256** | 🛡️ **Bounded ($K=1..5$, $Z_A \ge 6.95$); local arbiter (`9/9`)** | 🛡️ **Demucs `11/12` (`5.86`), MetricGAN+ `10/12` (`5.17`)** | 🛡️ **13/14 Mean (`178/210` Clips)** | **PESQ (`4.524`), STOI (`0.9976`)** |

### 2.2 Research Gap & Threat-Model Comparison Boundary (`M05`)
Prior research treated watermarking either as an unkeyed deep-learning optimization task or as a classical DSP technique. **SecureAudio Trace is presented as a proposed countermeasure motivated by Yao et al. (*AAAI-26*) and Gomez et al. (*IEEE TMM, 2026*)**, evaluated under bounded overwriting (`K=1..5` attackers, $\alpha_{\text{Bob}} \in [0.010, 0.050]$, `100`-key search) and tested neural speech enhancers (`Demucs DNS64`, `MetricGAN+`). Note that Yao et al. (*AAAI-26*) evaluates white-, gray-, and black-box overwriting threats against named neural watermarking systems (`AudioSeal`, `WavMark`); the literature entries above summarize published threat findings rather than a directly matched head-to-head benchmark reproducing all three AAAI-26 threat categories on those baseline neural systems.

---

## Chapter 3: Proposed System Architecture & Mathematical Methodology

### 3.1 Software Engineering & Six-Module Implementation Architecture (`SEUSL` Dissertation Chapter)
The complete system is implemented in modular Python 3.13 (`torch 2.14.1+cpu`, `PyWavelets 1.8.0`, `cryptography 50.0.0`, `filelock 3.32.3`) across six core research prototype modules verified by `SHA256SUMS.txt`:
1. **`crypto_prf.py` (Cryptographic Pseudo-Random Function Engine):** Implements **domain-separated PBKDF2-HMAC-SHA256 (`10,000` iterations, `dklen=64` bytes / `512`-bit derived key output**, where effective security is bounded by user passphrase entropy; `10,000` PBKDF2 rounds and a minimum `6`-character accepted passphrase are prototype security tradeoffs for interactive evaluation, not a production-ready credential guarantee) with salt `SecureAudioTrace_v2.0_HMAC_SHA256_CounterMode_PRF || nonce`, **followed by a custom HMAC-SHA256 counter-based pseudorandom bitstream expansion** (`Block_i = HMAC-SHA256(K_derived, nonce || uint32_be(i))` for `i = 0 .. ceil(M/256)-1`, starting at counter `0`; does not use the standard NIST SP 800-108 fixed input `Label || 0x00 || Context || [L]` or RFC 5869 `HKDF-Expand` feedback chaining; `derive_cryptographic_watermark`, `validate_passphrase`, and `mask_secret_key` returning constant `[REDACTED_SECRET_KEY]`).
2. **`watermark_engine.py` (Dual-Domain Signal Processing & Matched-Filter Kernel):** Implements Stage-1 `BPO=12` log-frequency formant synchronization (`400–3392 Hz`, `N_FFT=1024, HOP=256`, `[-2..+2]` semitone search grid) and Stage-2 **Level-4 `db4` DWT (`cD3` `90%` + energy-weighted `cD2` `55%`)** + Type-II DCT time-gated adaptive embedding (`embed_hybrid`), closed-loop target-$Z$ gain calibration (`target_z_sync=7.8`, `target_z_dct=5.0`) vs. explicit open-loop scaling (`operating_mode="open_loop"`), and $M=6$ multi-hypothesis matched-filter extraction (`extract_hybrid`, `precompute_detection_features`).
3. **`authority_service.py` (Crash-Safe Transactional SQLite WAL Timestamping Authority):** Implements an ACID transactional ledger (`tsa_provenance.db` in SQLite WAL mode guarded by `FileLock`) storing `registered_owners`, `consumed_nonces`, `revoked_grants`, `ledger_entries`, and `ledger_hash_chain`, with post-commit JSONL mirror synchronization (`outputs/authority_pki/*.jsonl`), subprocess signing isolation, and RFC 3161 DER `TimeStampReq` construction.
4. **`crypto_provenance.py` (RFC 8032 Ed25519 Provenance & Collision Arbiter):** Enforces canonical v2.2 JSON serialization, owner public-key fingerprint pinning, signed parent-child lineage authorization grants (`DERIVATIVE_RESIGN` vs. `READ_ONLY` rejection), and chronological collision arbitration (`arbitrate_ownership_with_provenance`).
5. **`neural_denoiser.py` & `models/external_se/demucs_dns64_offline.py` (Speech Enhancement & Probe Modules):** Implements `DeepComplexFormantSE`, the standalone offline PyTorch loader for frozen `Meta Demucs DNS64` (`meta_denoiser_dns64_state.pt`), offline `SpeechBrain MetricGAN+` integration, and the Dual-Channel STFT `ResNet-18` passive steganalysis diagnostic probe.
6. **`app.py` (Interactive 4-Tab Gradio Research Workbench):** Integrates Creator (embedding & Ed25519 genesis registration), Verifier (calibrated $\tau=4.05$ detection & non-gating passive probe diagnostics), Metrics Lab (DeepMark & external neural SE sweeps), and Arbiter Lab (isolated ephemeral overwriting simulation) with un-prefilled `type="password"` key inputs, explicit `DEMO ONLY` Viva presets (`require_fresh_key_outside_demo` requiring fresh unique keys in non-demo use), and zero-knowledge redacted key labels (`[REDACTED_SECRET_KEY]`).

```mermaid
flowchart TD
    subgraph Pipeline_A ["Stage 1 (BPO=12 STFT Sync) & Stage 2 (Level-4 DWT-DCT Embedding)"]
        HostAudio["Raw Audio Signal x (16 kHz)"] --> Stage1_Sync["Stage 1: BPO=12 Log-Freq STFT Gain<br>(400-3392 Hz, exp(alpha_s * mod_map)) -> x_1"]
        Stage1_Sync --> DWT_Decomp["Stage 2: Level-4 DWT ('db4')<br>{cA4, cD4, cD3, cD2, cD1}"]
        DWT_Decomp --> SelectBand["Select cD3 [0.05..0.95] (1-2 kHz) &<br>Weighted cD2 [0..0.55] (2-4 kHz)"]
        SelectBand --> DCT_Transform["Type-II Orthogonal DCT + Envelope/Gate"]
        
        SecretPass["Secret Passphrase K_A (>=6 chars)"] --> SHA256_Hash["PBKDF2-HMAC-SHA256 (dklen=64B)<br>+ Counter-Mode HMAC-SHA256 PRF"]
        SHA256_Hash --> PRNG_Gen["Deterministic Bipolar Sequence W_K in {-1, +1}^M"]
        
        DCT_Transform --> AdaptiveMod["Time-Gated Envelope Modulation<br>cD3/cD2 + IDCT(alpha_d * env * W_K) * gate"]
        PRNG_Gen --> AdaptiveMod
        
        AdaptiveMod --> IDWT_Reconstruct["Level-4 Inverse DWT ('db4')"]
        IDWT_Reconstruct --> WatermarkedAudio["Watermarked Signal x_w (Test Mean PESQ: 4.524, Joint: 42/60 = 70%)"]
    end

    subgraph Pipeline_B ["Verification Engine: Non-Gating Probe & Keyed M=6 Matched Filter"]
        SuspectSignal["Suspect Audio Signal x_s"] --> Path1["Role 1 (Advisory Probe Only):<br>Dual-Channel STFT ResNet-18"]
        ConvNet --> ProbScore["Non-Gating Anomaly Score P_probe<br>(Near-chance on evaluated STFT probe; not stealth proof)"]
        Path1 --> ConvNet["ResNet-18 Passive Probe"]
        
        SuspectSignal --> Path2["Role 2 (Affirmative Keyed Detector):<br>Level-4 DWT-DCT & BPO=12 Pitch Search [-2..+2]"]
        ClaimedKey["Claimed Key K_claimed"] --> SHA256_Verifier["512-bit PBKDF2 + Counter-Mode PRF"]
        SHA256_Verifier --> Path2
        Path2 --> SubbandExtract["Extract Normalized cD3+cD2 & Log-Freq STFT"]
        SubbandExtract --> PearsonCorrelation["Unit-Variance Z-Scores Across M=6 Hypotheses"]
        PearsonCorrelation --> ZScoreEngine["Maximum Statistic: Z_max = max(Z_dct, Z_sync[-2..+2])"]
        
        ProbScore --> DecisionLogic["Verification & Transactional Ed25519 Arbiter"]
        ZScoreEngine --> DecisionLogic
        DecisionLogic --> FinalVerdict["Verdicts (tau = 4.05):<br>Authentic Registrant Confirmed (Z_max >= 4.05)<br>Key Mismatch / Rejected (Z_max < 4.05)<br>Overwriting Collision Resolved via Genesis Chronology"]
    end
```

### 3.2 Mathematical Formulation

#### 1. Cryptographic Pseudo-Random Function (PRF), Key Expansion & Passphrase-Entropy Boundary (`crypto_prf.py`)
Given a validated secret passphrase $K \in \{0, 1\}^*$ ($\ge 6$ characters) and nonce context $\eta$ (`SA_SYNC_V9` for Stage 1 or `SA_DCT_V9` for Stage 2), a **64-byte (`512`-bit, `dklen = 64`) derived master key output** is produced via **PBKDF2-HMAC-SHA256** (NIST SP 800-132, 10,000 iterations) with domain-separated salt $\mathcal{S}_{\text{DS}} = \mathcal{T}_{\text{DS}} \,\|\, \eta$ ($\mathcal{T}_{\text{DS}} = \text{"SecureAudioTrace\_v2.0\_HMAC\_SHA256\_CounterMode\_PRF"}$):
$$K_{\text{derived}} = \text{PBKDF2-HMAC-SHA256}(K, \mathcal{T}_{\text{DS}} \,\|\, \eta, 10000, \text{dklen}=64) \in \{0, 1\}^{512}.$$
* **Cryptographic Security vs. Passphrase Entropy Boundary:** While `dklen = 64` produces a `512`-bit derived key output to key the downstream HMAC-SHA256 PRF without internal state truncation, key stretching cannot increase information-theoretic Shannon or min-entropy above that of the input passphrase $H_\infty(K)$. Therefore, effective resistance against offline dictionary or brute-force guessing is strictly bounded by the user-chosen passphrase entropy $H_\infty(K)$ plus the `10,000`-iteration PBKDF2 work factor ($\approx 13.3\text{ bits}$ of iteration cost), rather than providing `512`-bit passphrase entropy. Furthermore, `mask_secret_key(K)` emits a constant token `[REDACTED_SECRET_KEY]` (never revealing prefix/suffix characters, key length, or unsalted SHA-256 digests that could act as an offline password-cracking oracle).

To generate an independent sequence of length $M$ bits without relying on 32-bit RNG seeds, **domain-separated PBKDF2-HMAC-SHA256 is followed by a custom HMAC-SHA256 counter-based pseudorandom bitstream expansion** across 256-bit (32-byte) blocks for $i = 0, 1, \dots, \lceil M/256 \rceil - 1$ using a zero-based 32-bit big-endian counter `uint32_be(i)` (note: this custom counter construction does not include the standard NIST SP 800-108 fixed input `Label || 0x00 || Context || [L]` or RFC 5869 `HKDF-Expand` feedback chaining):
$$\mathcal{B}_i = \text{HMAC-SHA256}\big(K_{\text{derived}}, \eta \,\|\, \text{uint32}_{\text{be}}(i)\big).$$
Concatenating blocks $\mathcal{B}_0 \,\|\, \mathcal{B}_1 \,\|\, \dots$ and unpacking bits in MSB-first order (`bitorder='big'`) across $m \in \{0, \dots, M-1\}$ yields the deterministic bipolar sequence:
$$W_K[m] = 2 \cdot \text{bit}_m(\mathcal{B}) - 1 \in \{-1, +1\}, \quad \text{with } \mathbb{E}[W_K] \approx 0, \; \text{Var}(W_K) = 1.$$
For any two distinct secret passphrases $K_A \neq K_B$, the PRF provides statistical key separation with near-zero expected cross-correlation while finite-sample correlations vary:
$$\mathbb{E}[\rho_{AB}] = \mathbb{E}\left[\frac{1}{M}\sum_{m=0}^{M-1} W_A[m]W_B[m]\right] \approx 0, \quad \text{Var}(\rho_{AB}) \approx \frac{1}{M} \quad (\text{100-key empirical range } \rho \in [-0.0399, +0.0606]).$$

#### 2. Stage-1 Log-Frequency Sync & Stage-2 Level-4 DWT-DCT Subband Decomposition (`watermark_engine.py`)
Given $F_s = 16\text{ kHz}$ mono PCM audio $x$, **Stage 1 (`SA_SYNC_V9`)** computes an STFT ($N_{\text{FFT}}=1024, \text{hop}=256$) projected onto $38$ semitone-spaced (`BPO = 12`) formant bins spanning $400\text{--}3392\text{ Hz}$ via projection matrix $H_{\text{SYN}}$ and applies active-frame ($E_{\text{blk}} > 0.10\,\bar{E}$) multiplicative exponential gain to produce synchronized signal $x_1$:
$$x_1 = \text{ISTFT}\Big(Z_{xx}(t, f) \odot \exp\big(\text{clip}(\alpha_s \cdot (H_{\text{SYN}} P_{\text{tf}}), -0.25, +0.25)\big)\Big).$$
**Stage 2 (`SA_DCT_V9`)** decomposes $x_1$ using a **4-level** Discrete Wavelet Transform with the Daubechies-4 (`db4`) orthogonal wavelet (`pywt.wavedec(..., 'db4', level=4)`):
$$\{cA_4, cD_4, cD_3, cD_2, cD_1\} = \text{DWT}_4(x_1, \text{'db4'}),$$
targeting the formant corridor detail band $cD_3 \in [1000, 2000\text{ Hz}]$ together with active energy-weighted upper formant detail band $cD_2 \in [2000, 4000\text{ Hz}]$. An orthogonal Type-II DCT is applied to both bands ($\mathcal{C}_3 = \text{DCT}(cD_3)$, $\mathcal{C}_2 = \text{DCT}(cD_2)$).

#### 3. Time-Gated Envelope-Shaped Adaptive Embedding & Operating Modes
To preserve transparency while surviving speech enhancement, modulation targets the **middle $90\%$** of $cD_3$ DCT coefficients ($k \in [0.05 N_3, 0.95 N_3]$) and the **lower $55\%$** of $cD_2$ DCT coefficients ($k \in [0, 0.55 N_2]$, weighted by host energy factor $w_2 = \text{clip}((\text{rms}(cD_2)/\text{rms}(x_1) - 0.04)/0.08, 0, 1)$ when $w_2 > 0.05$), shaped by smoothed local spectral envelopes ($\text{env}_3, \text{env}_2$) and Gaussian time-domain activity gates ($\text{gate}_3, \text{gate}_2 \in [0.15, 1.8]$ above $0.06\bar{t}_{\text{env}}$, zeroed in silence):
$$cD_3^{\text{mod}} = cD_3 + \text{IDCT}\big(\alpha_d \cdot \text{env}_3 \odot W_{\text{dct}, 3}\big) \odot \text{gate}_3, \quad cD_2^{\text{mod}} = cD_2 + \mathbb{I}[w_2 > 0.05]\cdot\text{IDCT}\big(0.85\,\alpha_d w_2 \cdot \text{env}_2 \odot W_{\text{dct}, 2}\big) \odot \text{gate}_2.$$
The watermarked signal is reconstructed via 4-level Inverse DWT:
$$x_w = \text{IDWT}_4\big(\{cA_4, cD_4, cD_3^{\text{mod}}, cD_2^{\text{mod}}, cD_1\}, \text{'db4'}\big).$$
When `operating_mode="closed_loop"` (default Pareto point $\alpha=0.010$), Stage 1 iterates up to 3 steps toward $Z_{\text{sync}}=7.8$ ($\alpha_s \in [0.030, 0.125]$) and Stage 2 takes one secant calibration step toward $Z_{\text{dct}}=5.0$ ($\alpha_d \in [0.015, 0.039]$); when `operating_mode="open_loop"`, gains scale linearly as $\alpha_s = \text{clip}(0.045\,\alpha/0.010, 0.004, 0.24)$ and $\alpha_d = \text{clip}(0.028\,\alpha/0.010, 0.002, 0.12)$.

#### 4. Statistical Matched-Filter Hypothesis Testing
In the verification stage (`extract_hybrid`), suspect audio $x_s$ undergoes Stage-2 spectral whitening ($\mathbf{v} = [\text{clip}(\mathbf{b}_3/\text{env}_3, \pm 3.5),\; w_2\,\text{clip}(\mathbf{b}_2/\text{env}_2, \pm 3.5)]$) and Stage-1 Laplacian log-STFT whitening ($\mathbf{r}_{\text{white}}$ over active blocks), evaluated via zero-mean unit-variance matched filters:
$$Z_{\text{dct}} = \frac{\langle \mathbf{v} - \bar{\mathbf{v}}, W_{\text{dct}} \rangle}{\|\mathbf{v} - \bar{\mathbf{v}}\|_2}, \qquad Z_{\text{sync}}(\Delta s) = \frac{\langle \mathbf{r}_{\text{act}}(\Delta s) - \bar{\mathbf{r}}_{\text{act}}(\Delta s), P_{\text{act}} \rangle}{\|\mathbf{r}_{\text{act}}(\Delta s) - \bar{\mathbf{r}}_{\text{act}}(\Delta s)\|_2},$$
where under the null hypothesis $H_0$, each statistic satisfies $\mathbb{E}[Z] = 0$ and $\text{Var}(Z) = 1$. Taking the maximum across $M=6$ joint hypotheses ($\Delta s \in \{-2, -1, 0, +1, +2\}$ semitones plus $Z_{\text{dct}}$):
$$Z_{\max} = \max\left(Z_{\text{dct}}, \max_{\Delta s \in \{-2,\dots,+2\}} Z_{\text{sync}}(\Delta s)\right).$$
The empirically calibrated decision rule is parameterized by threshold $\tau = 4.05$ ($H_0: \mu_Z = 0 \text{ vs } H_1: \mu_Z > 0$):
$$\text{Decision} = \begin{cases} 
\text{Reject } H_0 \text{ (Authentic Watermark Confirmed)}, & Z_{\max} \ge 4.05 \implies \text{Empirical Held-Out FWER} = 1/5400 = 0.000185 \text{ (95\% Wilson CI } [0.000033, 0.001048]\text{)} \\ 
\text{Fail to Reject } H_0 \text{ (No Matching Watermark)}, & Z_{\max} < 4.05 
\end{cases}$$
* **Run-Lineage & Cluster-Bootstrap Specification (`M03` & `H01`):** The primary 6-suite benchmark is recorded under `run_20261114-065856` (`outputs/full_benchmark_execution.log`, SHA-256 `9bbc7ba32877bb76e1e3141b94928fa62782e95900ba2bdf8db560cc036dbe8b`). The expanded `18,000`-trial audit (`audit_trail_id: EXPANDED-18K-CALIBRATION-20261115-GENUINE`, `15 November 2026`) is a **separate verification run** executed by `scripts/verify_18000_trial_reproduction.py` (`outputs/calibration/expanded_18000_trial_execution.log`, SHA-256 `cb633108ecf37fbbe00cf98ebb7ad0b40f516c5c2d802d9f4d96dff0464978f6`; `2 x 18,000` repeated-key-trial audit table `outputs/calibration/expanded_18000_raw_trial_decisions.csv.gz` containing `36,000` logged CSV rows across overlapping `36 ⊂ 90` held-out recordings from `21` speakers — never `36,000` independent audio recordings, SHA-256 `4c787b9d38fdaf25f34a888a95655ea049ec8c26d4cab65c8333dac3e7e8794f`). Cluster bootstrap 95% confidence intervals use $B = 10,000$ non-parametric resamples with replacement at the recording/utterance unit ($N=36$ or $N=90$, `seed = 20261113`) and at the speaker unit ($K=21$, `seed = 20261114`), reporting the empirical 2.5th–97.5th percentile interval.

---

## Chapter 4: Experimental Setup, Dataset Governance & Reproducibility Protocol

### 4.1 Speaker-Disjoint Three-Corpus Real Human Speech Curation (`N=174`, `41` Speakers)
All empirical benchmarks in `run_20261114-065856` are evaluated on a speaker- and recording-disjoint manifest of `174` real human speech WAV recordings (`16 kHz` mono PCM, `41` unique speakers) partitioned strictly by speaker identity into `train = 84` (`20` speakers, used solely for ResNet-18 probe training and $\tau=4.05$ null threshold selection), `val = 30` (`7` speakers, used solely for the 7-point Pareto sweep and closed-loop vs. open-loop mode ablation at $\alpha=0.010`), and `test = 60` (`14` unseen speakers across `LibriSpeech=32`, `Sinhala=16`, `CMU ARCTIC=12`, locked for final reporting). Both `benchmark_results_unified.csv` (`36` rows) and `benchmark_classifier_metrics.csv` (`44` rows) carry canonical provenance identifiers `Data_Provenance = FRESH_EXECUTION`, `Measurement_Run_ID = run_20261114-065856`, and `Aggregation_Run_ID = run_20261114-065856`, synchronized byte-identically across `SecureAudio_Pro_v2.0.zip` and `SecureAudio_All_Documents_PDF_DOCX_PPTX.zip`.

### 4.2 Dataset Provenance, Pretrained Model Licenses & Responsible-Use Ethics

* **Speech Corpus Provenance, Attribution & Redistribution Licensing:** All `174` real-speech utterances (`41` unique speakers) derive exclusively from publicly distributed, non-personal academic speech corpora verified by SHA-256 in `data/real_speech_manifest.csv`: (a) **OpenSLR SLR12 LibriSpeech `test-clean`** (`96` clips, `24` speakers, Creative Commons Attribution 4.0 International [`CC BY 4.0`], Panayotov et al. [11]); (b) **OpenSLR SLR30 Multi-Speaker Sinhala Speech** (`48` clips, `12` speakers, Creative Commons Attribution-ShareAlike 4.0 International [`CC BY-SA 4.0`], Kjartansson et al. [12]); and (c) **CMU ARCTIC** (`30` clips, `5` speakers, permissive BSD-style academic research license, Kominek & Black [13]). No private biometric speaker enrollment data or unauthorized proprietary recordings are included.
* **External Pretrained Checkpoint Attribution & Redistribution Governance:** Offline robustness evaluation uses two unmodified public neural speech enhancement checkpoints stored under `models/external_se/` and cryptographically pinned in `outputs/speech_enhancement/external_models_freeze.json`: (a) **Meta `facebookresearch/denoiser` (`dns64`)** (Défossez et al. [14], **MIT License**); and (b) **SpeechBrain `metricgan-plus-voicebank`** (Fu et al. [15], **Apache-2.0 License**). Synthetic fallback fixtures in `data/test_manifest.csv` carry explicit non-production markers (`PUBLIC_SYNTHETIC_TEST_FIXTURE_NEVER_USE_IN_PRODUCTION`). Third-party speech audio (`data/real_speech_corpus/`) and pretrained weights (`models/external_se/`) are bundled in the examination archives strictly for local offline academic verification and dissertation reproducibility; before any public or external redistribution beyond university thesis examination, license attribution notices (`CC BY 4.0`, `CC BY-SA 4.0` share-alike obligations, BSD academic notice, MIT, and Apache-2.0) must be preserved or external users should fetch upstream artifacts via the repository scripts.
* **Responsible-Use & Interpretation Boundaries:** SecureAudio Trace is an academic provenance research prototype (never claimed as production-grade credential security). In accordance with scientific integrity standards: (1) its `96.7%` keyed detection sub-metric (`58/60`) must never be presented as overall success in place of the **`42/60` (`70.0%`) simultaneous quality + detection pass rate** (`18/60 = 30.0%` fail $\ge 1$ strict target); (2) repeated null trials (`3/18,000 = 0.0167%` per cohort over `36 ⊂ 90` overlapping recordings) are reported strictly as **trial-level empirical rates** with cluster CIs and recording/speaker incidence, never as `36,000` independent human speakers or recordings; (3) the **`35/35` automated `pytest` verification suite** validates code, cryptographic, and manifest invariants (`~7–30s`) and is reported strictly distinct from the archived 6-suite audio/neural experimental benchmark (`run_20261114-065856`, `2,082.56s`); and (4) local SQLite/Ed25519 chronology establishes earliest verified local registration priority only, not statutory copyright title or legal ownership adjudication.

### 4.3 Research Implementation Timeline, Compute Facilities & Expected Academic Outcomes

| Phase / Research Milestone | Actual / Target Window | Key Activities & Methodological Deliverables | Status (As of 18 Nov 2026 Freeze) |
| :--- | :---: | :--- | :---: |
| **Phase 1: Foundations & Formulation** | Jun – Jul 2026 | Literature review, threat modeling (AAAI-26 overwriting & IEEE TMM neural denoisers), and Stage-1 `BPO=12` + Stage-2 DWT-DCT formulation | **COMPLETED** |
| **Phase 2: Core Engine & Transactional PKI** | Aug – Sep 2026 | `watermark_engine.py`, PBKDF2-HMAC-SHA256 PRF, SQLite WAL + `FileLock` hash-chain authority, Ed25519 v2.2 ledger, and `24/24` security regression tests | **COMPLETED** |
| **Phase 3: Multi-Corpus & External SE Benchmarking** | Oct – 14 Nov 2026 | `174`-clip 3-corpus real speech manifest, `N=5,400` & `N=18,000` calibration, `Demucs DNS64` & `MetricGAN+` offline integration, `2,082.56s` fresh execution (`run_20261114-065856`), and `35/35` `pytest` verification | **COMPLETED** |
| **Phase 4: Final Viva Defense & Future Extensions** | Late Nov 2026 – Feb 2027 | Final university Viva defense presentation, external RFC 3161 TSA federation, and IEEE journal/conference manuscript submission | **PLANNED / IN PROGRESS** |

| Resource Category | Detailed Specification | Source / Availability |
| :--- | :--- | :--- |
| **Compute Hardware** | Workstation / CPU & GPU environment (`torch 2.14.1+cpu` verified execution: `2,082.56s` full fresh suite `run_20261114-065856`) | Department Computer Laboratory, SEUSL / Verified Local Workstation |
| **Software Toolchain** | Python 3.13.5, PyTorch 2.14.1, TorchAudio 2.11.0, SpeechBrain 1.1.2, Julius, PyWavelets (`1.8.0` in 14 Nov parent manifest; `1.10.0` in 15–18 Nov clean-ZIP smoke test; empirical cross-version test on `ls_3729` yields `0.000e+00` max `|diff|` across `db4` coefficients & metrics), Gradio 6.30.0, FFmpeg (`libmp3lame`), FileLock | Open-source / Verified by `scripts/validate_environment.py`, `requirements_lock.txt` & `outputs/pywavelets_version_equivalence_report.json` |
| **Speech Evaluation Toolkits** | ITU-T P.862 PESQ (`pesq`), STOI (`pystoi 0.4.1`), SciPy 1.17.0 | Installed and validated |
| **Benchmark Audio Corpora** | Speaker- & recording-disjoint 3-corpus manifest (`174` clips, `41` speakers): `OpenSLR SLR12 LibriSpeech test-clean` (`96`), `OpenSLR SLR30 Sinhala` (`48`), `CMU ARCTIC` (`30`) | Curated locally in `data/real_speech_manifest.csv` (`174/174` WAVs) |

1. **Final Honours Research Dissertation (`Final_Research_Report.pdf`):** Complete 7-chapter dissertation and empirical evaluation report submitted to the Department of Computer Science, Faculty of Applied Sciences, South Eastern University of Sri Lanka (SEUSL).
2. **Peer-Reviewed Conference / Journal Manuscript (Planned):** IEEE-style manuscript targeting **IEEE Access**, **IEEE Transactions on Multimedia**, or **IEEE ICIIS / MERCon**.
3. **Reproducible Open-Source Research Workbench (`SecureAudio_Pro_v2.0.zip`):** Complete 4-tab Gradio workbench (Creator, Verifier, Metrics Lab, Arbiter Lab), offline neural checkpoints, `174` real speech WAVs, and `35/35` automated `pytest` verification suite.

---

## Chapter 5: Empirical Results & Multi-Corpus Performance Evaluation

### 5.1 Held-Out Real Human Speech Quality, Validation Pareto Frontier & Per-Clip Failure Categories (`H04`)
To eliminate reliance on stationary synthetic signals, the operating point $\alpha = 0.010$ was first selected via a 7-point Pareto sweep on the speaker-disjoint `val` split (`N=30` clips, `7` unseen speakers) and then locked for evaluation on `N=60` speaker- and recording-disjoint real human speech utterances from the `test` split of `data/real_speech_manifest.csv` (`174/174` total clips, `41` unique speakers across `OpenSLR SLR12 LibriSpeech test-clean`, `OpenSLR SLR30 Sinhala`, and `CMU ARCTIC`) under pre-registered acceptance targets (`PESQ >= 4.50`, `STOI >= 0.990`, `Z_max >= 4.05`):

#### Table 7.1A: Held-Out `test` Split Real-Speech Fidelity (`N=60`) vs Synthetic Sweep & Tonal Anchor

| Evaluation Cohort | Utterances | Mean SNR (dB) | Mean PESQ-WB (`p05 / min`) | Mean STOI (`min`) | Mean $Z_{\max}$ | Individual & Simultaneous Joint Pass Rates |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Held-Out Real Speech (`test` Overall)** | **60 (`14` speakers)** | **24.96** (`p05 20.79, min 20.01`) | **4.524** (`p05 4.365, min 4.255`) | **0.9976** (`min 0.9956`) | **6.58** (`median 6.52`) | `PESQ >= 4.50`: **44/60 (73.3%)**, `>= 4.30`: **59/60 (98.3%)**; `STOI >= 0.99`: **60/60 (100%)**; `Z >= 4.05`: **58/60 (96.7%)**; **Simultaneous Joint Pass (`All 3 Criteria`): `42/60` (`70.0%`, 95% Wilson CI `[57.5%, 80.1%]`)** |
| └─ `LibriSpeech_test_clean` (`en`) | 32 (`8` speakers) | 23.44 | 4.556 (`min 4.365`) | 0.9978 | 7.16 | `Z >= 4.05`: **32/32 (100.0%)**, `PESQ >= 4.50`: `26/32 (81.3%)`, **Joint Pass: `26/32 (81.3%)`** |
| └─ `OpenSLR_SLR30_Sinhala` (`si`) | 16 (`4` speakers) | 27.52 | 4.520 (`min 4.435`) | 0.9971 | 5.89 | `Z >= 4.05`: **14/16 (87.5%)**, `PESQ >= 4.50`: `13/16 (81.3%)`, **Joint Pass: `11/16 (68.8%)`** |
| └─ `CMU_ARCTIC` (`en-US` / `en-IN`) | 12 (`2` speakers) | 25.61 | 4.444 (`min 4.255`) | 0.9975 | 5.96 | `Z >= 4.05`: **12/12 (100.0%)**, `PESQ >= 4.50`: `5/12 (41.7%)`, **Joint Pass: `5/12 (41.7%)`** |
| **Synthetic Profile Sweep (`spk01..10`)** | 10 profiles (`alpha=0.010`) | 30.89 | 4.638 | 0.9945 | 7.82 | Controlled synthetic ablation (`alpha = 0.005..0.050`) |
| **Legacy Tonal Anchor (`test_synth.wav`)** | 1 | 33.59 | 4.637 | 0.9631 | 7.79 | Reported strictly separately from human speech |

* **PESQ-WB Scale Specification & Audit (`F01`):** Perceptual speech quality is evaluated with `pesq==0.0.4` (`pesq.pesq(fs=16000, ref=clean, deg=wm, mode="wb")`, native 16 kHz float32 PCM without resampling or silent clamping) implementing **ITU-T P.862.2 wideband MOS-LQO [9]**. Unlike narrowband ITU-T P.862 (`mode="nb"`, ceiling `4.5486`, commonly cited nominal `4.50`), wideband P.862.2 MOS-LQO spans `[1.04, 4.6439]` where clean-vs-clean self-reference scores **`4.6439`** (`verified across 6 test WAVs in outputs/pesq_scoring_audit.json`). Thus, transparent watermarked utterances naturally score between `4.25` and `4.64`.
* **Subgroup & Per-Clip Failure Summary (`H04, M03, F03, F04` — Full Per-Clip Audit & `val` Pareto Matrix in Appendix C):** On `LibriSpeech_test_clean` (`N=32` [11]), keyed detection reaches `32/32` (`100.0%`) and joint 3-metric pass is `26/32` (`81.3%`). On the Sri Lankan `OpenSLR_SLR30_Sinhala` subset (`N=16` [12]), keyed detection is `14/16` (`87.5%`) and joint pass is `11/16` (`68.8%`) due to two quieter utterances with shorter active formant segments (`sin_6314_0130786402` $Z=3.962$, `sin_7183_0193989478` $Z=4.040$). On `CMU_ARCTIC` (`N=12` [13]), keyed detection (`12/12 = 100%`) and STOI (`12/12 = 100%` [10]) pass on every utterance, while strict `PESQ >= 4.50` is `5/12` (`41.7%`; `11/12 = 91.7%` exceed `PESQ >= 4.30`, min `4.2549`). Across all `60` test clips, **`42/60` (`70.0%`)** pass all 3 criteria (`PASS_ALL_3_CRITERIA`), **`16/60` (`26.7%`)** miss `PESQ >= 4.50` only (`FAIL_PESQ_4_50_ONLY`, range `[4.2549, 4.4963]`), **`2/60` (`3.3%`)** miss `Z >= 4.05` only (`FAIL_Z_4_05_ONLY`), and **`0/60`** fail multiple criteria (`see Appendix C Tables C.1 & C.2 and val_pareto_per_clip.csv`). In Table C.2, `alpha=0.010` activates 3-iteration closed-loop target-$Z$ adaptation (`watermark_engine.py:273-279, 301-307`), whereas all non-`0.010` candidate alphas use single-step open-loop linear scaling, explaining the step change in SNR (`35.36 -> 27.47 -> 32.86 dB`) and $Z_{\max}$ (`3.35 -> 7.14 -> 4.22`) at `alpha=0.010` (`F04`).

---

### 5.2 IEEE Access DeepMark Standard Distortion Benchmark (14 Conditions on Held-Out Real Speech)

The framework was evaluated across all 14 conditions of the **IEEE Access DeepMark Benchmark** on `N=15` held-out `test`-split real speech utterances (`11` unseen speakers across all 3 corpora) at the calibrated $M=6$ threshold $\tau = 4.05$:

| DeepMark Condition | Transformation Parameter | Attacked PESQ | Attacked STOI | Attacked SNR | Mean $Z_{\max}$ | Median $Z_{\max}$ | Pass Count (`Z >= 4.05`) | Verdict |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No Attack (Clean)** | None | 4.64 | 1.000 | 96.5 dB | **6.27** | 7.26 | 14/15 (93.3%) | PASS |
| **AWGN (25 dB)** | $\text{SNR} = 25\text{ dB}$ | 2.05 | 0.990 | 25.0 dB | **5.03** | 5.72 | 10/15 (66.7%) | PASS |
| **AWGN (15 dB)** | $\text{SNR} = 15\text{ dB}$ | 1.26 | 0.944 | 15.0 dB | 3.97 | 4.27 | 8/15 (53.3%) | **FAIL (`< 4.05`)** |
| **MP3 (192 kbps)** | `libmp3lame` `192k` | 4.50 | 1.000 | 24.7 dB | **6.28** | 7.28 | 14/15 (93.3%) | PASS |
| **MP3 (128 kbps)** | `libmp3lame` `128k` | 4.50 | 1.000 | 24.7 dB | **6.28** | 7.28 | 14/15 (93.3%) | PASS |
| **MP3 (64 kbps)** | `libmp3lame` `64k` | 4.40 | 1.000 | 24.3 dB | **6.21** | 7.10 | 14/15 (93.3%) | PASS |
| **Resample (8 kHz)** | $16\text{k} \to 8\text{k} \to 16\text{k}$ | 3.85 | 0.998 | 21.2 dB | **6.27** | 7.27 | 14/15 (93.3%) | PASS |
| **LPF (4000 Hz)** | Cutoff $= 4000\text{ Hz}$ | 4.01 | 0.998 | 22.0 dB | **6.27** | 7.26 | 14/15 (93.3%) | PASS |
| **LPF (3000 Hz)** | Cutoff $= 3000\text{ Hz}$ | 3.73 | 0.989 | 19.5 dB | **6.26** | 7.25 | 14/15 (93.3%) | PASS |
| **Volume (0.5x)** | Scale $= 0.5\times$ | 4.64 | 1.000 | 6.0 dB | **6.27** | 7.26 | 14/15 (93.3%) | PASS |
| **Volume (1.5x)** | Scale $= 1.5\times$ | 4.64 | 1.000 | 6.0 dB | **6.27** | 7.26 | 14/15 (93.3%) | PASS |
| **Clip (80%)** | $80\%$ amplitude clamp | 4.41 | 0.998 | 37.5 dB | **6.29** | 7.31 | 14/15 (93.3%) | PASS |
| **Pitch (+1 Semi)** | $+1$ semitone (BPO=12 Search) | 1.29 | 0.847 | -1.7 dB | **4.49** | 4.69 | 10/15 (66.7%) | **PASS** |
| **Pitch (-1 Semi)** | $-1$ semitone (BPO=12 Search) | 1.32 | 0.859 | -1.8 dB | **4.52** | 4.78 | 10/15 (66.7%) | **PASS** |

**Empirical Summary, Per-Clip Pass Rates (`H05`), & Pitch-Search Ablation:**
* **Condition-Level vs Clip-Level Pass Rates (`H05`):** Across the 14 DeepMark conditions (`N=15` clips per condition, `210` total evaluations), pooled individual clip-level survival is **`178/210` (`84.8%`, 95% Wilson CI `[79.3%, 89.0%]`)** (`13/14` conditions pass the condition-level mean criterion $\text{mean } Z \ge \tau = 4.05$). At the individual clip level, **10 conditions pass on `14/15` clips (`93.3%`, 95% Wilson CI `[70.2%, 98.8%]`)**, **`AWGN (25 dB)`, `Pitch (+1 Semi)`, and `Pitch (-1 Semi)` pass on `10/15` clips (`66.7%`, CI `[41.7%, 84.8%]`)**, and **`AWGN (15 dB)` passes on `8/15` clips (`53.3%`, CI `[30.1%, 75.2%]`, mean $Z = 3.97 < 4.05$ FAIL)**.
* **Pitch-Search Ablation:** Without Stage-1 `BPO=12` pitch search, `Pitch (+1)` yields mean $Z = -0.04$ (`0%` pass) and `Pitch (-1)` yields `0.11` (`0%` pass); enabling log-frequency pitch search restores mean $Z = 4.49$ and $4.52$ (`66.7%` clip pass, `93.3%` exact semitone estimation accuracy). On the separate `test_synth.wav` anchor, all `14/14` pass (`Clean 7.79`, `AWGN 15dB 4.86`, `Pitch +1 = 5.80`, `Pitch -1 = 7.66`).

#### Table 7.2B: DeepMark Per-Clip Failure Examples & Individual Vulnerability Breakdown (`outputs/deepmark/results_deepmark.json`)

| Condition (`N=15`) | Clip Pass Rate | Observed Failing Clips (`clip_id`, `speaker_id`, Measured $Z_{\max} < 4.05$) | Dominant Acoustic / Physical Failure Mechanism |
| :--- | :---: | :--- | :--- |
| **AWGN (15 dB)** *(Condition FAIL)* | **`8 / 15` (`53.3%`)** | `7` clips: `ls_4970_4970-29093-0000` (`1.957`), `sin_6314_0052553467` (`2.284`), `ls_4507_4507-16021-0000` (`2.512`), `arctic_slt_arctic_a0001` (`3.194`), `sin_6314_0000039087` (`3.383`), `sin_9228_0000084396` (`3.481`), `ls_4446_4446-2271-0000` (`4.002`) | White noise (`15 dB` SNR) floods the `1–2 kHz` cD3 + `[400–3392 Hz]` formant corridor, pushing matched-filter variance below $\tau=4.05$. |
| **Pitch (+1 Semitone)** | **`10 / 15` (`66.7%`)** | `5` clips: `ls_4970_4970-29093-0000` (`1.360`), `sin_9228_0000084396` (`3.092`), `sin_6314_0052553467` (`3.174`), `ls_4507_4507-16021-0000` (`3.310`), `sin_6314_0000039087` (`3.589`) | Phase-vocoder WSOLA time/pitch resampling (`+1 st`) smears subband phase coherence in sparse/short voiced frames. |
| **Pitch (-1 Semitone)** | **`10 / 15` (`66.7%`)** | `5` clips: `sin_6314_0052553467` (`1.833`), `ls_4970_4970-29093-0000` (`2.425`), `sin_9228_0000084396` (`2.541`), `ls_4507_4507-16021-0000` (`2.890`), `arctic_slt_arctic_a0001` (`3.138`) | Symmetric `-1 st` phase-vocoder shift attenuates formant pilot energy on short or low-F0 segments. |
| **AWGN (25 dB)** | **`10 / 15` (`66.7%`)** | `5` clips: `ls_4970_4970-29093-0000` (`1.970`), `ls_4507_4507-16021-0000` (`2.207`), `sin_6314_0052553467` (`3.282`), `sin_9228_0000084396` (`3.988`), `arctic_slt_arctic_a0002` (`4.031`) | Moderate in-band noise hits borderline utterances close to $\tau=4.05$. |
| **Clean & 9 DSP/MP3 Conds** (`10` conds) | **`14 / 15` (`93.3%`)** each | `1` clip: `ls_4970_4970-29093-0000` (`Z = 2.336–2.661` across `Clean`, `MP3 192/128/64k`, `8kHz`, `LPF 4k/3k`, `0.5x/1.5x`, `Clip 80%`) | Single baseline low-formant utterance exhibits pre-attack embedding deficit (`Z = 2.548` even cleanly watermarked). |

#### 5.2.1 Held-Out Empirical Null Calibration, Expanded `N=18,000` Confidence Bound & Cluster CIs ($M=6$, `H04` / `H06`)
On the independent `cal` split (`15` `train` clips, `N=1,200`), covariance copula simulation selected $\tau = 4.05$ (`0/1,200` false alarms, copula FWER `0.00020`). On the strictly unseen pooled held-out validation bank (`36` recordings across `val` [`12` clips, `0/1,800 = 0.0000%`, Wilson CI `[0.0000%, 0.2130%]`] and `test` [`24` clips, `1/3,600 = 0.0278%`, Wilson CI `[0.0049%, 0.1572%]`], `21` unseen speakers, `N=5,400`: `2,700` clean + `2,700` wrong-key watermarked, plus expanded **`N=18,000` null validation (`9,000` clean + `9,000` wrong-key)** across the `36` stratified recordings and across all `90` held-out recordings):
* **Calibrated $\tau = 4.05$ Point Estimate (`5,400` trials) & Separate Expanded `18,000`-Trial Audit (`H01`, `H04`, `M03`):** On the primary `N=5,400` trial set (`run_20261114-065856`), the observed false-positive point estimate is **`1/5,400 = 0.000185` (`0.0185%`, below `0.1%`)**, with an **exact 95% Wilson confidence interval of `[0.000033, 0.001048]` (`[0.0033%, 0.1048%]`)**, an **utterance-cluster bootstrap 95% CI of `[0.000000, 0.000556]` (`[0.0000%, 0.0556%]`)**, and a **speaker-cluster bootstrap 95% CI of `[0.000000, 0.000625]` (`[0.0000%, 0.0625%]`)** (`overall ROC-AUC = 0.99199`, `EER = 3.477%`). **At $\tau = 4.05$, the expanded key-trial validation (`EXPANDED-18K-CALIBRATION-20261115-GENUINE`) observed 3 false alarms in 18,000 trials on each of two overlapping held-out recording cohorts ($36 \subset 90$ recordings across 21 unseen speakers; not 36,000 independent recordings). Repeated trials are clustered within 36 or 90 recordings; Wilson trial-level intervals (`[0.0057%, 0.0490%]`) are descriptive and must be interpreted alongside recording/speaker-level counts and cluster uncertainty:** on the `36`-recording stratified cohort (`500` trials/recording, `Z = [4.256425, 4.105374, 4.090234]`), `3/18,000 = 0.0167%` (`3/36 = 8.33%` distinct recordings [`arctic_jmk_arctic_a0003`, `arctic_slt_arctic_a0003`, `arctic_ksp_arctic_a0003`] and `3/21 = 14.29%` distinct speakers recorded $\ge 1$ FP over 500 trials/clip), exact 95% Wilson trial CI `[0.0057%, 0.0490%]`, utterance-cluster CI `[0.0000%, 0.0389%]` ($B=10,000$, `seed=20261113`), speaker-cluster CI `[0.0000%, 0.0286%]` ($B=10,000$, `seed=20261114`); on the full `90`-recording held-out cohort (`200` trials/recording, `Z = [4.152390, 4.620283, 4.068783]`), `3/18,000 = 0.0167%` (`3/90 = 3.33%` distinct recordings [`ls_4507_4507-16021-0001`, `ls_2830_2830-3979-0000`, `arctic_slt_arctic_a0001`] and `3/21 = 14.29%` distinct speakers over 200 trials/clip), exact 95% Wilson trial CI `[0.0057%, 0.0490%]`, utterance-cluster CI `[0.0000%, 0.0389%]`, and speaker-cluster CI `[0.0000%, 0.0349%]`. External validation on completely unseen external speakers beyond these `21` held-out speakers (`41` total corpus speakers) remains future work.
* **Legacy $\tau = 3.45$:** Fails the $0.001$ bound under $M=6$ multiplicity with **`10/5,400` false positives (`FWER = 0.001852`, 95% CI `[0.001006, 0.003406]`)**.

---

### 5.3 Overwriting Attack Evaluation, Multi-Attacker Stress Tests & Bounded Scope (`H07`, `M01`)

To evaluate the threat vector formulated by Yao et al. (*AAAI-26*) using isolated per-run SQLite WAL + `FileLock` authority storage (`RUN-OVERWRITE-1794637919-9b9a2c63`):
1. **Primary Creator (Alice):** Registers & embeds cleanly (`SNR = 32.14 dB`, $Z_{\text{Alice}} = 8.09$, Ed25519 signature valid).
2. **Adversary (Bob):** Overwrites at matched strength (`SNR = 28.81 dB`, $Z_{\text{Bob}} = 8.23$).
3. **Dispute Arbitration:** Evaluates candidate keys sequentially without mutating persistent PKI (`isolated_test_run_id = RUN-OVERWRITE-1794637919-9b9a2c63`):

```text
Arbitration Diagnostic Log (Isolated Fresh Execution — RUN-OVERWRITE-1794637919-9b9a2c63):
[Alice Initial State]         : Z_Alice = 8.09 (SNR = 32.14 dB, signature_valid = True)
[Bob Overwrites Signal]       : SNR = 28.81 dB (Bob overwrites primary signal)
[Arbiter Query: Bob Key]      : Z_Bob   = 8.23 (Bob secondary signature detected, Z >= tau = 4.05)
[Arbiter Query: Alice Key]    : Z_Alice = 7.79 (Alice primary signature SURVIVES, Z >= tau = 4.05)
[Arbiter Query: Random Key]   : Z_Rand  = 2.42 (Unrelated key strictly REJECTED, Z < tau = 4.05)
[Dispute Status]              : RESOLVED_BY_CHRONOLOGY -> Alice registered 0.4s prior to Bob -> Earliest Verified Local Registrant (Lab Provenance Priority: Alice)
```

#### Table 7.3A: Empirical Overwriting Stress & Scope Boundary Experiments (`H07`, `outputs/overwriting/results_overwriting.json`)

| Overwriting Stress Experiment (`H07`) | Tested Parameter Regime | Host / Post-Attack SNR (dB) | Perceptual Quality (`PESQ / STOI`) | Surviving Primary $Z_{\text{Alice}}$ | Attacker $Z_{\text{Bob}}$ | Empirical Outcome & Bounded Theoretical Scope |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **1. Repeated Sequential Overwrites ($K$ attackers)** | $K = 1, 2, 3, 5$ independent keys at $\alpha=0.010$ | `29.16 -> 27.27 -> 26.26 -> 25.05 dB` | Competitive to moderate | **`7.80 -> 7.79 -> 7.42 -> 6.95`** (`4/4 >= 4.05`) | `7.84..7.97` | Alice's primary watermark survives up to $K=5$ sequential independent overwrites above $\tau=4.05$. |
| **2. Varied Attacker Embedding Strength ($\alpha_{\text{Bob}}$)** | $\alpha_{\text{Bob}} \in \{0.010, 0.015, 0.020, 0.030, 0.050\}$ ($1\times$ to $5\times$ Alice) | `28.81 -> 29.19 -> 27.81 -> 25.31 -> 21.46 dB` | `PESQ 4.626 -> 4.595`, `STOI 0.928 -> 0.853` | **`7.79 -> 7.82 -> 7.67 -> 7.30 -> 6.45`** (`5/5 >= 4.05`) | `8.23 -> 23.49` | Even at $5\times$ attacker strength ($\alpha_{\text{Bob}}=0.050$, severe audible degradation `21.46 dB`), Alice remains detectable ($Z_A = 6.45 \ge 4.05$). |
| **3. Malicious 100-Key Adversarial Search** | `100` candidate attacker keys searched for worst-case cross-correlation | `~28.8 dB` | Transparent | **Worst-case `min Z_A = 7.31`**, `p05 = 7.59`, `mean = 7.93` (`100/100 >= 4.05`) | `~8.2` | Finite-sample cross-correlation $\rho \in [-0.0399, +0.0606]$ (`std = 0.0163`); worst-case key (`MaliciousCandidateSearchKey_0061@2026`) still leaves $Z_A = 7.31$. |
| **4. Blind `cD3+cD4` Subband Jamming vs Oracle Key Leak** | Blind subband noise ($\alpha=0.020$) vs compromised-key anti-phase cancellation | `31.95 dB` (blind jam) | Audible hiss vs exact inverse | **Blind jam: `Z_A = 7.99` (`PASS`)**; **Leaked-key oracle: `Z_A = 0.80` (`ERASED`)** | N/A | Zero expected correlation ($\mathbb{E}[\langle W_A, W_B \rangle]=0$) is a statistical variance property under uncompromised keys; security requires $K_A$ secrecy (`256`-bit HMAC-SHA256). |
| **5. Multi-Clip Real Speech Overwriting (`N=12`)** | `12` held-out real speech clips across `LibriSpeech`, `Sinhala`, `ARCTIC` | `22.71 dB` mean | Natural speech | **Mean `Z_A = 6.79` (`min = 4.72`, `12/12 >= 4.05`)** | Mean `6.84` (`11/12 >= 4.05`) | Alice's primary signature survives on `12/12` (`100%`) real speech clips (`11/12 = 91.7%` dual collision). |

#### 5.3.1 Transactional Cryptographic Attribution vs. Watermark Detection (`M01`)
Watermark detection proves signature presence ($Z \ge 4.05$), whereas **Cryptographic Genesis Timestamp Verification** (SQLite WAL + `FileLock` hash-chain ledger with Ed25519 owner public-key enrollment and RFC 3161 DER `TimeStampReq` support) proves chronological priority (`T_Alice < T_Bob`) to identify the **earliest verified local registrant** (`resolution_scope = EARLIEST_VERIFIED_LOCAL_REGISTRANT_ONLY_NOT_STATUTORY_LEGAL_TITLE`), strictly demarcating local prototype provenance from statutory legal copyright title (which requires external accredited RFC 3161 QTSPs and KYC).

---

### 5.4 Empirical Benchmarking Against Pretrained External Neural Speech Enhancement Attacks

To evaluate robustness under Gomez et al. (*IEEE TMM, 2026*) without circular in-house bias, SecureAudio Trace was evaluated on `N=12` held-out real speech utterances (`10` unseen speakers) across classical DSP filters and **3 distinct neural speech-enhancement model families** (`DeepComplexFormantSE`, frozen `Meta Demucs DNS64`, and frozen `SpeechBrain MetricGAN+`). Because raw matched-filter $Z$-scores scale with effective vector dimension ($\sqrt{L_{\text{effective}}}$, where `Time-Domain` uses $L \approx 64{,}000$, `cD1` uses $L \approx 25{,}600$, and `Hybrid cD3+cD2` uses $L \approx 5{,}800$ psychoacoustically gated coefficients), **equal-SNR** and **equal-quality (transparent `PESQ >= 4.45`)** baseline comparisons are separated strictly into Tables `7.4A` and `7.4B`.

#### Table 7.4A: Equal-SNR Baseline Comparison (~26.25 dB Embedding SNR, `N=12` Real Speech — Unconstrained Quality)

| Denoiser Attack Vector (`model_id`) | Model Family / Category | Hybrid Mean $Z$ (`PESQ 4.482`) | Hybrid Survival (`>= 4.05`) & Failed Clips | Equal-SNR `cD1` $Z$ (`PESQ 2.262`) | Equal-SNR `Time` $Z$ (`PESQ 2.189`) | Hybrid Post-Attack `PESQ / STOI` |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: |
| **No Denoiser (`clean_identity`)** | Identity Baseline | **6.16** (`dZ=0.00`) | `12/12` (`100%`, `0` failed) | 99.14 (`12/12`, **audible hiss**) | 90.55 (`12/12`, **audible hiss**) | 4.64 / 1.000 |
| **Spectral Subtraction (`berouti_2_0`)** | Classical DSP | **5.70** (`-0.46`) | `11/12` (`91.7%`; fail: `ls_4507_4507-16021-0000`) | 28.02 (`12/12`) | 57.42 (`12/12`) | 4.09 / 0.999 |
| **Wiener Filter (`wiener_128ms`)** | Classical DSP | **6.01** (`-0.14`) | `11/12` (`91.7%`; fail: `ls_4507_4507-16021-0000`) | 69.70 (`12/12`) | 77.37 (`12/12`) | 4.37 / 1.000 |
| **Low-Pass Filter (`lpf_3500hz`)** | Bandpass Filter | **6.16** (`0.00`) | `12/12` (`100%`, `0` failed) | 16.61 (`11/12`) | 61.83 (`12/12`) | 3.84 / 0.994 |
| **DeepComplexFormantSE (`conv_bigru_v1`)** | Neural Family 1 (Conv-BiGRU) | **6.13** (`-0.03`) | `12/12` (`100%`, `0` failed) | 99.13 (`12/12`) | 90.63 (`12/12`) | 4.63 / 1.000 |
| **Meta Demucs DNS64 (`denoiser_dns64`)** | **Neural Family 2 (U-Net+BiLSTM)** | **5.86** (`-0.30`) | **`11/12` (`91.7%`; fail: `ls_4507_4507-16021-0000`)** | 39.05 (`12/12`) | 35.04 (`12/12`) | 4.13 / 0.998 |
| **SpeechBrain MetricGAN+ (`voicebank`)** | **Neural Family 3 (BiLSTM GAN)** | **5.17** (`-0.98`) | **`10/12` (`83.3%`; fails: `ls_4507`, `sin_6314_0000039087`)** | 26.86 (`12/12`) | 41.74 (`12/12`) | 3.65 / 0.983 |

#### Table 7.4B: Equal-Quality Baseline Comparison (Constrained to Transparent Embedding `PESQ >= 4.45`, `N=12` Real Speech)

| Method (`matched_quality_ablation`) | Transparent Embed Mean `PESQ` | Transparent Embed Mean `SNR` | Critical Attacked Condition | Post-Attack Mean $Z$ | Post-Attack Clip Survival (`Z >= 4.05`) | Equal-Quality Conclusion |
| :--- | :---: | :---: | :--- | :---: | :---: | :--- |
| **`cD1` High-Band (`4–8 kHz`)** | `4.644` | `77.95 dB` | **LPF (`3.5 kHz`)** | `0.349` | **`0 / 12` (`0.0%`)** | Collapses completely once band-limited or matched for transparency. |
| **`Time-Domain` Spread Spectrum** | `4.626` | `61.94 dB` | **Meta Demucs DNS64** | `12.123` (heavy-tail skew) | **`7 / 12` (`58.3%`)** | Almost half (`5/12`) fail neural denoising when scaled for transparent quality. |
| **Proposed `Hybrid cD3+cD2` (`alpha=0.010`)** | **`4.482`** (`SE N=12`) / `4.524` (`N=60`) | **`26.25 dB`** (`N=12`) | **LPF `3.5 kHz` / Demucs DNS64 / MetricGAN+** | **`6.16` / `5.86` / `5.17`** | **`12/12 (100%)` / `11/12 (91.7%)` / `10/12 (83.3%)`** | Uniquely preserves both transparency (`PESQ >= 4.48`) and high-rate post-denoiser survival. |

> **Important — External Validity & Offline Packaging (`H01`, `M01`):** Both external checkpoints (`models/external_se/meta_denoiser_dns64_state.pt` and `models/external_se/metricgan_plus_voicebank/enhance_model.ckpt`) and the standalone Demucs DNS64 architecture (`models/external_se/demucs_dns64_offline.py`) are packaged directly in `SecureAudio_Pro_v2.0.zip` for 100% offline execution. External SE evaluation is bounded to `N=12` held-out real speech clips across `10` unseen speakers (`Demucs DNS64`: `11/12 = 91.7%`, 95% Wilson CI `[64.6%, 98.5%]`; `MetricGAN+`: `10/12 = 83.3%`, 95% Wilson CI `[55.2%, 95.3%]`). On legacy tonal `test_synth.wav`, `Demucs DNS64` suppresses stationary sine waves (`Z=2.54`), highlighting the necessity of human speech evaluation.

---

### 5.5 Three-Role Verification Evaluation: Passive Covertness Probe vs Keyed Detector vs Arbiter

Evaluated on strictly speaker- and recording-disjoint held-out `test` speech (`N=120`: `60` clean + `60` watermarked):

1. **Role 1: Unkeyed Passive Steganalysis Covertness Probe (`ResNet-18` STFT):**
   * **Frozen ResNet-18 vs Hybrid (`alpha=0.010`):** Accuracy **`50.00%`**, `ROC-AUC = 0.5094` (`TP=0, TN=60, FP=0, FN=60`).
   * **Adversarially Fine-Tuned ResNet-18 Probe** *(trained strictly on `train=84`, early-stopped on `val=30` `AUC=0.5567`, tested on `test=60`)*: Accuracy **`46.67%`**, `ROC-AUC = 0.4775` (`TP=12, TN=44, FP=16, FN=48`). Accordingly, near-chance non-detection (`AUC ≈ 0.50`) is demonstrated strictly **under the evaluated passive probes** (*not reliably detected by the two evaluated unkeyed STFT ResNet-18 probes*) rather than claiming complete or universal cryptographic stealth against unseen waveform or specialist neural detectors.
   * **Unkeyed Probe vs High-Contrast Time-Domain (`0.075`):** Accuracy `50.83%`, `ROC-AUC = 0.6078`.

2. **Role 2: Keyed Matched-Filter Affirmative Detector (`tau = 4.05`, same `120` `test` clips):**
   * **Accuracy:** **`98.33%`** (`TPR = 96.67%`, `FPR = 0.00%`, `Precision = 100.0%`, `F1 = 0.9831`, **`ROC-AUC = 1.00000`**, `TP=58, TN=60, FP=0, FN=2`).

3. **Role 3: Provenance Collision Arbiter (`test` split):**
   * **Collision Resolution Accuracy:** **`9 / 9` (`100.0%`)** resolved correctly to earliest verified registrant under isolated SQLite WAL authority.

---

## Chapter 6: Discussion of Empirical Findings, Failure Modes & Scientific Limitations
*(Section 8 / Chapter 6 — Detailed Analysis of the 70.0% Joint Pass Result, Weak Noise & Desynchronization Attack Conditions, and Statistical Dependence in Calibration Trials)*

To ensure rigorous scientific interpretation and prevent overstating universal immunity, this chapter analyzes the three primary experimental limitations observed across `run_20261114-065856` and `EXPANDED-18K-CALIBRATION-20261115-GENUINE`:

### 6.1 Explaining the `70.0%` (`42/60`) Simultaneous Joint Pass Result & Per-Corpus Psychoacoustic Trade-Offs
* **Why Joint Compliance (`42/60 = 70.0%`) Differs from Marginal Detection (`58/60 = 96.7%`):** On the held-out `test` split (`N = 60` clips, `14` unseen speakers), marginal means exceed studio thresholds (`PESQ = 4.524 ± 0.081`, `STOI = 0.9976`, `SNR = 24.96 dB`, `Z_max = 6.58`), and `58/60` (`96.7%`) pass the keyed detection threshold $Z_{\max} \ge 4.05$. However, requiring **simultaneous satisfaction of all three strict criteria (`PESQ >= 4.50` $\land$ `STOI >= 0.990` $\land$ `Z_max >= 4.05`) on the same utterance** yields **`42/60` (`70.0%`, 95% Wilson CI `[57.5%, 80.1%]`)**, while **`18/60` (`30.0%`) fail at least one strict criterion**:
  1. **`16/60` (`26.7%`) `FAIL_PESQ_4_50_ONLY`:** All `16` clips pass watermark detection (`Z_max in [4.13, 8.98]`) and intelligibility (`STOI >= 0.9964`), and `15/16` exceed `PESQ >= 4.36` (overall range `[4.2549, 4.4963]`, minimum on `arctic_ksp_arctic_a0005`). Crucially, these misses exhibit strong **corpus-level variation**: `LibriSpeech test-clean` achieves `26/32` (`81.2%`) joint pass and `OpenSLR SLR30 Sinhala` achieves `11/16` (`68.8%`), whereas `CMU ARCTIC` achieves only `5/12` (`41.7%` joint pass; `7/12` miss `PESQ >= 4.50` while `12/12 = 100%` pass detection). Because `CMU ARCTIC` consists of dry, close-talk studio recordings with ultra-quiet inter-syllable pauses and concentrated formant peaks, driving the closed-loop controller to `target_z_sync = 7.8` and `target_z_dct = 5.0` introduces slightly more audible spectral envelope perturbation (`mean PESQ = 4.451` on `ARCTIC` vs. `4.549` on `LibriSpeech`).
  2. **`2/60` (`3.3%`) `FAIL_Z_4_05_ONLY`:** Two low-energy Sinhala utterances (`sin_6314_0130786402` at $Z=3.962$ and `sin_7183_0193989478` at $Z=4.040$) sit just below $\tau = 4.05$ (`0.01–0.09` $Z$-units below threshold) because sparse active speech frames restrict the active-block sample size $M_{\text{act}}$, while both exceed studio transparency (`PESQ = 4.509` and `4.553`).
  3. **`0/60` (`0.0%`) `FAIL_MULTIPLE_CRITERIA`:** Zero clips fail both quality and detection simultaneously, and our validation mode ablation (`Table C.3`) proves why closed-loop target-$Z$ adaptation at $\alpha = 0.010$ (`21/30 = 70.0%` on `val`) is necessary compared to open-loop scalar scaling (`12/30 = 40.0%` on `val`).
* **Viva Live Demo Functional vs. Quality Distinction (`M01`):** In `outputs/viva_live_demo_verification.json`, **`4/4` functional demo stages passed** (embed, correct-key verification $Z=8.51$, wrong-key rejection $Z=1.06$, and Bob overwrite + local chronology arbitration $Z_A=8.40, Z_B=8.21$); however, `demo_clean_speech.wav` records `PESQ = 4.632` and `STOI = 0.9476 < 0.990`, so it is labeled strictly as a **Functionality Demo Only**, while held-out `ls_3729_3729-6852-0000.wav` (`PESQ = 4.607 >= 4.50`, `STOI = 0.9984 >= 0.990`, `Z_max = 8.30 >= 4.05`) illustrates simultaneous quality and detection compliance.

### 6.2 Explaining Weak Noise Attack Conditions (`AWGN 15 dB` Fail `8/15`, `AWGN 20/25 dB`), Pitch Desynchronization (`10/15`) & Neural SE Sample Boundaries
* **DeepMark Dual-Denominator Reporting (`13/14` Condition Mean vs. `178/210 = 84.8%` Clip Level):** While `13/14` DeepMark conditions pass the condition-level mean threshold (`mean Z >= 4.05`), individual clip-level survival across the $14 \times 15 = 210$ attack-by-recording matrix is **`178/210` (`84.8%`, 95% Wilson CI `[79.3%, 89.0%]`)**:
  * **10 Benign & Compression Conditions (`Clean`, `MP3 192/128/64k`, `Resample 8k`, `LPF 4k/3k`, `Volume 0.5x/1.5x`, `Clip 80%`):** `14/15` (`93.3%`) clip pass on each (`sin_6314_0130786402` is the sole baseline miss).
  * **Heavy Additive Broadband Noise (`AWGN 15 dB` FAIL `8/15 = 53.3%`, Mean `Z = 3.97 < 4.05`; `AWGN 20 dB` `13/36 = 36.1%`; `AWGN 25 dB` `10/15 = 66.7%`):** Broadband white noise directly injects high-variance random energy across both the `400–3392 Hz` log-frequency STFT synchronization bins and the `1000–4000 Hz` `cD3+cD2` wavelet detail bands. In the unit-variance matched-filter denominator $\|\mathbf{v} - \bar{\mathbf{v}}\|_2$, unattenuated in-band noise inflates the denominator $\propto \sqrt{1 + \sigma_n^2/\sigma_s^2}$, shrinking $Z_{\text{dct}}$ and $Z_{\text{sync}}$ below $\tau = 4.05$ on `7/15` recordings at `15 dB SNR` (`mean Z = 3.97`), on `23/36` pooled `val+test` clips at `20 dB SNR` (`mean Z = 3.77` in `statistical_calibration_report.json`), and on `5/15` recordings at `25 dB SNR` (`mean Z = 4.74`). Thus, `15–20 dB AWGN` represents the primary physical breakdown boundary of uncoded spread-spectrum formant modulation.
  * **Semitone Pitch Shifts (`Pitch +1 / -1 Semi` — `10/15 = 66.7%` Each):** Although the `BPO=12` semitone search grid (`[-2..+2]`) recovers condition-mean detection (`mean Z = 4.49` and `4.52`), `5/15` clips fail per direction because WSOLA phase-vocoder time-warping introduces non-uniform fractional formant dispersion across frames while destroying phase coherence in the stationary `cD3+cD2` DWT branch ($Z_{\text{dct}}$ drops near zero under pitch shift, leaving detection wholly reliant on the shorter Stage-1 STFT sync vector).
* **External Pretrained Neural Denoisers (`6/6` Tested Transformations Pass Mean $\ge 4.05$ Alongside `1` Clean Reference; `Demucs 11/12`, `MetricGAN+ 10/12`):** Across the `N=12` evaluated recordings (`10` unseen speakers) and specific frozen checkpoints (`models/external_se/meta_denoiser_dns64_state.pt` and `models/external_se/metricgan_plus_voicebank/enhance_model.ckpt`), all six tested transformation conditions met the mean detection threshold alongside one clean reference condition (`12/12`). Under frozen `Meta Demucs DNS64` (`Time-Domain U-Net + BiLSTM`), `11/12` (`91.7%`, 95% Wilson CI `[64.6%, 98.5%]`, mean $Z = 5.86$) clips survive and `1/12` (`ls_4507_4507-16021-0000`) fails ($Z = 3.997 < 4.05$). Under frozen `SpeechBrain MetricGAN+` (`BiLSTM Masking GAN`), `10/12` (`83.3%`, 95% Wilson CI `[55.2%, 95.3%]`, mean $Z = 5.17$) clips survive and `2/12` (`ls_4507_4507-16021-0000` and `sin_6314_0000039087`) fail. Because `N=12` yields wide binomial confidence intervals (`lower bound ~ 55–65%`), these results demonstrate bounded survival on the tested checkpoints rather than universal immunity across all neural enhancers or resynthesis vocoders.

### 6.3 Explaining Statistical Dependence in Repeated Calibration Trials (`36 ⊂ 90` Overlapping Recordings, `21` Speakers), Cluster Bootstrap CIs & Provenance Trust Boundaries
* **Why Repeated Key Trials Over `36` or `90` Recordings Are Statistically Dependent (Never `36,000` Independent Clips):** At $\tau = 4.05$ (selected strictly on speaker-disjoint `train` `N=1,200` with `0` false alarms), the primary `N=5,400` validation (`15` held-out recordings $\times$ `60` random keys $\times$ `6` acoustic conditions) yields `1/5,400 = 0.0185%` (`95% Wilson CI [0.0033%, 0.1048%]`), and an intermediate `N=9,000` cohort yields `4/9,000 = 0.0444%` (`95% Wilson CI [0.0173%, 0.1142%]`). In the separate expanded audit (`EXPANDED-18K-CALIBRATION-20261115-GENUINE`), `18,000` repeated key trials (`9,000` clean + `9,000` wrong-key) are evaluated on two **overlapping** held-out cohorts ($36 \subset 90$ recordings across `21` unseen speakers; never pooled as `36,000` independent trials). Because multiple random keys are tested against the **same underlying whitened feature vector $\mathbf{v}(x_r)$ of recording $r$**, trials sharing a recording exhibit intra-cluster dependence (if recording $r$ has heavy-tailed kurtosis or sparse active blocks after whitening, its tail probability $\mathbb{P}(Z_{\max} \ge 4.05 \mid x_r)$ is elevated across all keys tested on $x_r$). Consequently:
  1. **Recording & Speaker Incidence Must Accompany Trial Rates:** On the `36`-recording stratified cohort (`500` trials/recording), `3/18,000 = 0.0167%` trial-level empirical rate (`Z = [4.256425, 4.105374, 4.090234]`) occurs across **`3/36` (`8.33%`) distinct recordings** and **`3/21` (`14.29%`) speakers** (with `<= 1` false positive per recording in `500` key trials). On the overlapping `90`-recording cohort (`200` trials/recording), `3/18,000 = 0.0167%` trial-level empirical rate (`Z = [4.152390, 4.620283, 4.068783]`) occurs across **`3/90` (`3.33%`) distinct recordings** and **`3/21` (`14.29%`) speakers**.
  2. **Cluster-Bootstrap Intervals Correct for Within-Recording Correlation:** Standard binomial Wilson intervals (`[0.0057%, 0.0490%]`) assume i.i.d. Bernoulli trials and are reported only as descriptive trial-level summaries alongside non-parametric cluster-bootstrap 95% confidence intervals ($B = 10,000$ resamples with replacement at the recording unit [`seed=20261113`] and speaker unit [`seed=20261114`]): utterance-cluster 95% CI **`[0.0000%, 0.0389%]`** and speaker-cluster 95% CI **`[0.0000%, 0.0286%]`** (36 clips) / **`[0.0000%, 0.0349%]`** (90 clips). Generalization to entirely new external speakers beyond these `21` held-out speakers remains open future validation.
* **Local Provenance Priority vs. Legal Copyright Title:** The transactional SQLite WAL + RFC 8032 Ed25519 authority resolves multi-claimant overwriting collisions (`9/9 = 100%`) to the **earliest verified local registrant** (`EARLIEST_VERIFIED_LOCAL_REGISTRANT_ONLY_NOT_STATUTORY_LEGAL_TITLE`). Establishing statutory legal copyright ownership in production requires an external accredited RFC 3161 Qualified Timestamping Authority (QTSP), verified legal identity (KYC), and HSM key custody.

---

## Chapter 7: Conclusion & Future Research Directions

### 7.1 Verified Conclusions
1. **Primary Held-Out Joint Compliance (`42/60 = 70.0%`) vs. Standalone Keyed Detection (`58/60 = 96.7%`) & Bounded Robustness (RQ3 & RQ4):** Across `60` held-out real speech test clips (`14` unseen speakers out of `174` total corpus clips), SecureAudio Trace achieves a **`42/60` (`70.0%`, 95% Wilson CI `[57.5%, 80.1%]`) simultaneous 3-criterion joint pass rate** (`PESQ >= 4.50` $\land$ `STOI >= 0.990` $\land$ `Z_max >= 4.05`), with dataset-specific joint pass rates of **`LibriSpeech 26/32` (`81.3%`), `Sinhala SLR30 11/16` (`68.8%`), and `CMU ARCTIC 5/12` (`41.7%`)**, while **`18/60` (`30.0%`) miss at least one strict target** (`16/60` miss `PESQ >= 4.50` only `[4.2549, 4.4963]`, `2/60` miss `Z >= 4.05` only, `0/60` miss multiple). Reported strictly separately from overall system acceptance, the **standalone keyed watermark detection sub-metric (`Z_max >= 4.05` alone) is `58/60` (`96.7%`, 95% Wilson CI `[88.6%, 99.1%]`, mean $Z_{\max} = 6.58$)** (`Acc = 98.33%, AUC = 1.0000` on `N=120` held-out tests, `35/35` automated `pytest` functions passed), with marginal quality means of `PESQ = 4.524`, `STOI = 0.9976`, and `SNR = 24.96 dB`. At $\tau = 4.05$, the primary `N=5,400` calibration records `1/5,400 = 0.0185%` (`95% Wilson CI [0.0033%, 0.1048%]`), and the separate expanded audit (`expanded_18000_raw_trial_decisions.csv.gz`: `36,000` logged rows, `18,000` per cohort) records **`3/18,000` (`0.0167%`) false positives per cohort across two overlapping held-out recording cohorts (`36` recordings and `90` recordings from `21` unseen speakers) — these repeated key trials are not `36,000` independent audio examples** (utterance-cluster CI `[0.0000%, 0.0389%]`, speaker-cluster CI `[0.0000%, 0.0286%] / [0.0000%, 0.0349%]`). Overall, the framework is **robust within tested conditions** (never claimed as immune to all attacks or field-scale stealth), with explicit empirical limitations under strong additive noise (`AWGN 15 dB` `8/15 = 53.3%`, mean $Z = 3.97 < 4.05$ fail; calibration positive detection under `AWGN 20 dB` `13/36 = 36.1%`), pitch-shift clip misses (`±1` semitone `10/15 = 66.7%` each), small-sample neural enhancer subsets (`Demucs DNS64` `11/12`, `MetricGAN+` `10/12`), and untested external speakers beyond the `21` held-out corpus speakers.
2. **Key-Dependent Overwriting Resilience (RQ1):** Pairing domain-separated PBKDF2-HMAC-SHA256 (`64`-byte derived key output) and custom HMAC-SHA256 counter-based pseudorandom bitstream expansion with hybrid `BPO=12` log-frequency synchronization and Level-4 `db4` `cD3+cD2` wavelet-DCT embedding preserves detectable primary watermarks under bounded overwriting ($Z_{\text{Alice}} = 7.79$, $Z_{\text{Bob}} = 8.23$ in `RUN-OVERWRITE-1794637919-9b9a2c63`; $K=1..5$ sequential attackers $Z_A = 7.80 \to 6.95$; `100`-key adversarial search `min Z_A = 7.31`; and `12/12` real speech clips surviving overwrite), resolving local registration priority (`9/9 = 100%`) to the earliest verified local registrant.
3. **Formant-Band Survival Under Tested Neural Enhancers (RQ2):** Embedding within the `1000–2000 Hz` speech formant corridor achieves condition-mean survival across all six tested transformation conditions alongside one clean reference condition (`Demucs DNS64` `11/12 = 91.7%`, `MetricGAN+` `10/12 = 83.3%`, `DeepComplexFormantSE` `12/12 = 100%` on `N=12` evaluated recordings) while avoiding the severe perceptual degradation (`PESQ ~ 2.2`) observed in matched-SNR high-band (`cD1`) and time-domain baselines.

### 7.2 Future Research Directions
* **Continuous Fractional Pitch/Time-Scale Synchronization & Coding Gain:** Extend the discrete `BPO=12` semitone grid (`[-2, +2]`) to continuous scale-transform / Radon-STFT synchronization and polar error-correcting codes to improve clip-level survival under heavy `15 dB AWGN` (`8/15 -> >=13/15`) and non-grid WSOLA warps.
* **Per-Frame Psychoacoustic Masking:** Replace utterance-level target-$Z$ gain control with frame-wise ITU-R BS.1387 PEAQ / Bark-scale masking thresholds to lift the simultaneous 3-criterion joint pass rate on quiet close-talk studio speech (`CMU ARCTIC`) above `90%`.
* **Federated External RFC 3161 QTSP & C2PA Integration:** Connect the local Ed25519 + SQLite WAL authority to an accredited external RFC 3161 TSA and Coalition for Content Provenance and Authenticity (C2PA) manifest signing pipeline.

---

## References (IEEE Citation Style)

* `[1]` L. Yao, C. Huang, S. Wang, *et al.*, "Yours or Mine? Overwriting Attacks Against Neural Audio Watermarking," in *Proc. The 40th AAAI Conference on Artificial Intelligence (AAAI-26)*, 2026, doi: `10.1609/aaai.v40i33.39997`, URL: `https://ojs.aaai.org/index.php/AAAI/article/view/39997`.
* `[2]` A. M. Gomez, J. M. Martín-Doñas, and A. M. Peinado, "Exploiting Neural Speech Enhancement Models to Undermine Voice Watermarking," *IEEE Transactions on Multimedia*, 2026 (Accepted publication; author software/dataset releases: `https://gitlab.com/amgg/speech-watermark-identification-and-attacks` and `https://zenodo.org/records/19954829`; final volume/page numbers pending publisher assignment).
* `[3]` S. Kovačević, E. Nešović, K. Pavlović, P. Nedić, and I. Djurović, "DeepMark Benchmark: Redefining Audio Watermarking Robustness," *IEEE Access*, vol. 14, pp. 62031–62044, 2026, doi: `10.1109/ACCESS.2026.3685903`, URL: `https://dblp.org/rec/journals/access/KovacevicNPND26.html`.
* `[4]` R. S. Roman, P. Fernandez, H. Elsahar, *et al.*, "Proactive Detection of Voice Cloning with Localized Watermarking (AudioSeal)," in *Proc. 41st International Conference on Machine Learning (ICML)*, 2024.
* `[5]` G. Chen, Y. Wu, S. Liu, *et al.*, "WavMark: Watermarking for Audio Generation," in *Proc. Interspeech*, pp. 1970–1974, 2024.
* `[6]` X. Rong and D. Hu, "Anchor Watermark: Robust Attribution for Diffusion-based Text-to-Audio Model," in *Proc. AAAI-26*, 2026.
* `[7]` Y. Hu and P. C. Loizou, "Evaluation of objective quality measures for speech enhancement," *IEEE Transactions on Audio, Speech, and Language Processing*, vol. 16, no. 1, pp. 229–238, 2008.
* `[8]` A. Kerckhoffs, "La cryptographie militaire," *Journal des sciences militaires*, vol. 9, pp. 5–38, 1883.
* `[9]` ITU-T Recommendation P.862 & P.862.2, "Perceptual evaluation of speech quality (PESQ) & Wideband extension to Recommendation P.862 for the assessment of wideband telephone networks and speech codecs (MOS-LQO)," *International Telecommunication Union (ITU-T)*, 2001 / 2007 (`implemented via pesq==0.0.4`).
* `[10]` C. H. Taal, R. C. Hendriks, R. Heusdens, and J. Jensen, "An Algorithm for Intelligibility Prediction of Time–Frequency Weighted Noisy Speech (STOI)," *IEEE Transactions on Audio, Speech, and Language Processing*, vol. 19, no. 7, pp. 2125–2136, 2011.
* `[11]` V. Panayotov, G. Chen, D. Povey, and S. Khudanpur, "LibriSpeech: An ASR corpus based on public domain audio books (OpenSLR SLR12)," in *Proc. IEEE ICASSP*, pp. 5206–5210, 2015.
* `[12]` O. Kjartansson, S. Sarin, K. Pipatsrisawat, *et al.*, "Crowd-Sourced Speech Corpora for Javanese, Sundanese, Sinhala, Nepali, and Bangladeshi Bengali (OpenSLR SLR30 Sinhala)," in *Proc. SLTU*, pp. 52–55, 2018.
* `[13]` J. Kominek and A. W. Black, "The CMU Arctic Speech Databases," in *Proc. 5th ISCA Speech Synthesis Workshop (SSW)*, pp. 223–224, 2004.
* `[14]` A. Défossez, G. Synnaeve, and Y. Adi, "Real Time Speech Enhancement in the Waveform Domain (Demucs DNS64)," in *Proc. Interspeech*, pp. 3291–3295, 2020.
* `[15]` S.-W. Fu, C. Yu, T.-A. Hsieh, *et al.*, "MetricGAN+: An Improved Version of MetricGAN for Speech Enhancement," in *Proc. Interspeech*, pp. 201–205, 2021.
* `[16]` S. Josefsson and I. Liusvaara (RFC 8032); NIST (SP 800-132 & SP 800-108 Rev. 1 Update 1, `https://csrc.nist.gov/pubs/sp/800/108/r1/upd1/final`); C. Adams *et al.* (RFC 3161), "Edwards-Curve Digital Signature Algorithm (EdDSA / Ed25519)," "Recommendation for Password-Based Key Derivation & Key Derivation Using Pseudorandom Functions," and "Internet X.509 Public Key Infrastructure Time-Stamp Protocol (TSP)," *IETF / NIST*, 2001–2022.

---

## Appendices: Artifact Manifest, Checksums & Package Architecture

### Appendix A: Canonical SHA-256 Checksum Inventory (`outputs/SHA256SUMS.txt` — 17 Targets)
All `17` core source modules, model checkpoints, and benchmark JSON reports are cryptographically pinned in `outputs/SHA256SUMS.txt` and verified in `outputs/execution_environment_manifest.json` (canonical 6-suite measurement run `run_20261114-065856`, `2,082.56s`; post-audit final release revision `20 November 2026`):
- **Core Python Source Modules (`6` files — 20 Nov 2026 Final Release vs. 14 Nov 2026 Original Measurement Run):**
  - **20 Nov 2026 Final Release (`outputs/SHA256SUMS.txt` & `outputs/execution_environment_manifest.json -> source_code_checksums`):** `app.py` (`f743d5b4...`), `authority_service.py` (`251163af...`), `crypto_prf.py` (`8f55b8d5...`), `crypto_provenance.py` (`4becfb65...`), `neural_denoiser.py` (`a14e8647...`), `watermark_engine.py` (`cd2c3d6e...`).
  - **14 Nov 2026 Original Measurement Run (`outputs/runs/run_20261114-065856/manifest_full.json` & `original_14nov_measurement_run_source_code_checksums`):** `app.py` (`c7a89a98...`), `authority_service.py` (`251163af...`, unchanged), `crypto_prf.py` (`e36cf57e...`), `crypto_provenance.py` (`4becfb65...`, unchanged), `neural_denoiser.py` (`a14e8647...`, unchanged), `watermark_engine.py` (`71828d38...`). Post-14-Nov revisions addressed zero-knowledge key redaction (`crypto_prf.py`), UI wording/demo-key/fail-closed fixes (`app.py`), and docstring/`operating_mode` clarity (`watermark_engine.py`), preserving the exact core watermarking AST and archived `run_20261114-065856` measurements.
- **Local & External Model Checkpoints (`5` files — Unchanged Since 14 Nov 2026):** `clean_best_watermark_model.pt` (`01c54d3a...`), `neural_se_model_checkpoint.pt` (`e0f9bb22...`), `models/external_se/meta_denoiser_dns64_state.pt` (`66a1bdc1...`), `models/external_se/metricgan_plus_voicebank/enhance_model.ckpt` (`147bfb86...`), `models/external_se/metricgan_plus_voicebank/hyperparams.yaml` (`7bcc0835...`).
- **Canonical Benchmark Output JSONs (`6` files):** `results_quality_sweep.json` (`4507fddb...`; 14 Nov original `9752147a...` prior to dynamic `[4.2549, 4.4963]` range fix), `results_deepmark.json` (`afddc974...`), `results_speech_enhancement.json` (`09246bac...`), `results_overwriting.json` (`5552b146...`; 14 Nov original `3296af02...` prior to legacy masked-key token redaction), `statistical_calibration_report.json` (`359a9cd4...`), `classifier_evaluation_report.json` (`d8e05b16...`).
- **Separate Expanded 18k Calibration Audit Lineage (`M03`):** Parent 6-suite run ID `run_20261114-065856` (`outputs/full_benchmark_execution.log`, SHA-256 `9bbc7ba32877bb76e1e3141b94928fa62782e95900ba2bdf8db560cc036dbe8b`); separate expanded 18,000-trial audit ID `EXPANDED-18K-CALIBRATION-20261115-GENUINE` (`15 November 2026`, `scripts/verify_18000_trial_reproduction.py`, `outputs/calibration/expanded_18000_trial_execution.log` SHA-256 `cb633108ecf37fbbe00cf98ebb7ad0b40f516c5c2d802d9f4d96dff0464978f6`, `outputs/calibration/expanded_18000_raw_trial_decisions.csv.gz` SHA-256 `4c787b9d38fdaf25f34a888a95655ea049ec8c26d4cab65c8333dac3e7e8794f`).

### Appendix B: Distribution Package Scope Demarcation (`H02`, `M03` & `F10` Resolution)
1. **`SecureAudio_Pro_v2.0.zip` & `SecureAudio_Trace_Viva_Defense_Package.zip` (Complete Standalone Executable Reproducibility Packages):** Contain all `17/17` `SHA256SUMS.txt` targets, including all `6` core Python modules, `requirements_lock.txt`, all `3` external neural SE checkpoint files (`models/external_se/*`, `~142 MB`), the complete `174`-WAV human speech corpus (`data/real_speech_corpus/`), raw per-trial calibration decisions (`outputs/calibration/expanded_18000_raw_trial_decisions.csv.gz`), and all tests. **Submit `SecureAudio_Pro_v2.0.zip` alongside any document archive for standalone execution.**
2. **`SecureAudio_Trace_Viva_Defense_All_Files_Flat.zip` (Flat Viva Evidence, Scripts & Checkpoints Bundle):** Flattened root archive containing all Python source scripts, PDFs/DOCXs/PPTX, JSON/CSV artifacts, demo WAVs, and all `17/17` `SHA256SUMS.txt` targets (`meta_denoiser_dns64_state.pt`, `enhance_model.ckpt`, `hyperparams.yaml`).
3. **`SecureAudio_All_Documents_PDF_DOCX_PPTX.zip` & `Benchmarks_Logs_Manifest.zip` (Document & Evidence-Log Companion Archives — Not Standalone Code Packages):** Contain single canonical filenames without duplicate byte aliases: `Final_Research_Report.pdf/.docx`, `RESEARCH_PROPOSAL.pdf/.docx`, `RESEARCH_QA_REPORT.pdf/.docx`, `QA_EXECUTIVE_SUMMARY.pdf/.docx`, `VIVA_PRESENTATION_DECK.pptx`, `VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf/.docx`, `DOCUMENTS_BUNDLE_SHA256SUMS.txt`, and `DOCUMENTS_ARCHIVE_SCOPE_README.txt`.

### Appendix C: Detailed Per-Clip Failure Breakdown & Validation Pareto Matrices (`L01` Readability Relocation)

#### Table C.1: Per-Clip Failure Category Breakdown on Held-Out `test` Speech (`N=60`, `H04`)

| Per-Clip Outcome Category | Count (`N=60`) | Proportion | Corpus Breakdown | Exact Acoustic / Detection Behavior & Affected Clip IDs |
| :--- | :---: | :---: | :--- | :--- |
| **`PASS_ALL_3_CRITERIA`** (`PESQ >= 4.50` $\land$ `STOI >= 0.990` $\land$ `Z >= 4.05`) | **`42 / 60`** | **`70.0%`** (CI `[57.5%, 80.1%]`) | `LibriSpeech: 26`, `Sinhala: 11`, `ARCTIC: 5` | Satisfies all three pre-registered quality and detection criteria simultaneously. |
| **`FAIL_PESQ_4_50_ONLY`** (`PESQ < 4.50` while `STOI >= 0.990` $\land$ `Z >= 4.05`) | **`16 / 60`** | **`26.7%`** | `ARCTIC: 7`, `LibriSpeech: 6`, `Sinhala: 3` | All `16` clips pass detection (`Z in [4.13, 8.98]`) and intelligibility (`STOI >= 0.9964`), and `15/16` exceed `PESQ >= 4.36` (`min = 4.255` on `arctic_ksp_arctic_a0005`). Clips: `arctic_ksp_arctic_a0001..0003,0005`, `arctic_slt_arctic_a0001..0003`, `ls_4446_4446-2271-0003`, `ls_4507_4507-16021-0000`, `ls_4970_4970-29093-0002`, `ls_5142_5142-33396-0001..0003`, `sin_6314_0000039087`, `sin_9228_0001832892`, `sin_9228_0040467376`. |
| **`FAIL_Z_4_05_ONLY`** (`Z < 4.05` while `PESQ >= 4.50` $\land$ `STOI >= 0.990`) | **`2 / 60`** | **`3.3%`** | `Sinhala: 2`, `LibriSpeech: 0`, `ARCTIC: 0` | Studio quality (`PESQ = 4.509` & `4.553`, `STOI = 0.9973` & `0.9968`), sitting just below $\tau=4.05$: `sin_6314_0130786402` ($Z=3.962$) and `sin_7183_0193989478` ($Z=4.040$). |
| **`FAIL_STOI_0_99_ONLY`** / **`FAIL_MULTIPLE_CRITERIA`** | **`0 / 60`** | **`0.0%`** | `0` across all corpora | Every clip achieves `STOI >= 0.9956`, and zero clips fail both `PESQ` and `Z` simultaneously. |

#### Table C.2: Validation Split (`val`, `N=30`, `7` Speakers) Quality-vs-Detection Pareto Frontier (`H04` & `F04`)
*(Per `watermark_engine.embed_hybrid` lines 273–279 & 301–307, candidate $\alpha = 0.010$ executes 3-iteration closed-loop target-$Z$ adaptation [`target_z_sync = 7.8`, `target_z_dct = 5.0`], whereas non-default candidates use 1-step open-loop linear scaling [`abs(ratio - 1.0) > 1e-6`]; complete 210-row per-clip sweep CSV archived in `outputs/quality_sweep/val_pareto_per_clip.csv`.)*

| Candidate $\alpha$ (`val`) | Embedding Mode | Mean SNR | Mean PESQ (`min`) | Mean STOI | Mean $Z_{\max}$ (`min`) | `PESQ >= 4.50` | `Z >= 4.05` | Simultaneous Joint Pass (`val`, `N=30`) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0.005` | Open-Loop (`0.5x`) | 40.47 dB | 4.628 (`4.576`) | 0.9999 | 2.29 (`0.86`) | `30/30 (100%)` | `1/30 (3.3%)` | `1/30 (3.3%)` |
| `0.007` | Open-Loop (`0.7x`) | 37.55 dB | 4.615 (`4.523`) | 0.9998 | 2.80 (`0.80`) | `30/30 (100%)` | `2/30 (6.7%)` | `2/30 (6.7%)` |
| `0.009` | Open-Loop (`0.9x`) | 35.36 dB | 4.600 (`4.461`) | 0.9997 | 3.35 (`0.72`) | `27/30 (90.0%)` | `10/30 (33.3%)` | `10/30 (33.3%)` |
| **`0.010` (Selected)** | **Closed-Loop Target-$Z$** | **27.47 dB** | **4.505 (`4.225`)** | **0.9981** | **7.14 (`3.46`)** | **`22/30 (73.3%)`** | **`29/30 (96.7%)`** | **`21/30 (70.0%, CI [52.1%, 83.3%])`** |
| `0.012` | Open-Loop (`1.2x`) | 32.86 dB | 4.576 (`4.397`) | 0.9994 | 4.22 (`1.16`) | `26/30 (86.7%)` | `14/30 (46.7%)` | `13/30 (43.3%)` |
| `0.015` | Open-Loop (`1.5x`) | 30.92 dB | 4.550 (`4.336`) | 0.9991 | 5.16 (`1.99`) | `24/30 (80.0%)` | `18/30 (60.0%)` | `16/30 (53.3%)` |
| `0.020` | Open-Loop (`2.0x`) | 28.40 dB | 4.503 (`4.280`) | 0.9984 | 6.69 (`2.66`) | `22/30 (73.3%)` | `26/30 (86.7%)` | `19/30 (63.3%)` |

#### Table C.3: Like-for-Like Algorithm-Mode Ablation at $\alpha = 0.010$ (`val`, `N=30`, `outputs/quality_sweep/alpha_0_010_mode_ablation.csv`)

| Algorithm Mode (`alpha=0.010`) | Control Rule (`watermark_engine.py`) | Mean SNR | Mean PESQ (`min`) | Mean STOI | Mean $Z_{\max}$ (`min`) | `PESQ >= 4.50` | `Z >= 4.05` | Simultaneous Joint Pass (`val`, `N=30`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Open-Loop (`open_loop`)** | 1-step linear scaling (`1.0x`, same branch as $\alpha \neq 0.010$) | `34.45 dB` | `4.591` (`4.432`) | `0.9996` | `3.63` (`0.86`) | `27/30 (90.0%)` | `12/30 (40.0%)` | **`12/30` (`40.0%`, CI `[24.6%, 57.7%]`)** |
| **Closed-Loop (`closed_loop`)** | 3-iteration closed-loop adaptation (`target_z=7.8 / 5.0`) | `27.47 dB` | `4.505` (`4.225`) | `0.9981` | `7.14` (`3.46`) | `22/30 (73.3%)` | `29/30 (96.7%)` | **`21/30` (`70.0%`, CI `[52.1%, 83.3%]`)** |
