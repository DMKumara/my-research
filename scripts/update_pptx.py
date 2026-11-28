"""Update VIVA_PRESENTATION_DECK.pptx text, tables, and embedded plots from verified benchmark results."""
from copy import deepcopy
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

ROOT = Path(__file__).resolve().parent.parent
SRC_PPTX = ROOT / "VIVA_PRESENTATION_DECK.pptx"
DECK_PPTX = ROOT / "SecureAudio_Trace_Viva_Defense_Package/1_Slides/VIVA_PRESENTATION_DECK.pptx"


def _set_para(para, text: str, keep_bold_prefix: str = ""):
    """Replace paragraph text while preserving the first run's styling."""
    runs = list(para.runs)
    if not runs:
        r = para.add_run()
        r.text = text
        return
    if keep_bold_prefix and text.startswith(keep_bold_prefix) and len(runs) >= 2:
        runs[0].text = keep_bold_prefix
        runs[1].text = text[len(keep_bold_prefix):]
        for extra in runs[2:]:
            extra._r.getparent().remove(extra._r)
    else:
        runs[0].text = text
        for extra in runs[1:]:
            extra._r.getparent().remove(extra._r)


def _set_cell(cell, text: str):
    """Replace cell text preserving the first paragraph/run font styling."""
    tf = cell.text_frame
    if tf.paragraphs:
        _set_para(tf.paragraphs[0], text)
        for p in list(tf.paragraphs[1:]):
            p._p.getparent().remove(p._p)
    else:
        cell.text = text


def _swap_picture(slide, pic_shape, img_path: Path):
    """Replace a picture shape in-place preserving center inside the original bounding box."""
    if not img_path.exists():
        raise FileNotFoundError(f"Missing plot image for PPTX: {img_path}")
    box_l, box_t, box_w, box_h = pic_shape.left, pic_shape.top, pic_shape.width, pic_shape.height
    with Image.open(img_path) as im:
        iw, ih = im.size
    scale = min(box_w / iw, box_h / ih)
    new_w = int(iw * scale)
    new_h = int(ih * scale)
    new_l = box_l + (box_w - new_w) // 2
    new_t = box_t + (box_h - new_h) // 2
    sp = pic_shape._element
    sp.getparent().remove(sp)
    slide.shapes.add_picture(str(img_path), new_l, new_t, width=new_w, height=new_h)


def update_pptx(pptx_path: Path):
    prs = Presentation(pptx_path)

    # Slide 1: Title Slide (Finding H02 Resolution: Finalize Candidate, Registration ID & Supervisor Details)
    s1 = prs.slides[0]
    _set_para(
        s1.shapes[2].text_frame.paragraphs[2],
        "Final Year Undergraduate Honours Dissertation Defense\nDepartment of Computer Science, Faculty of Applied Sciences, South Eastern University of Sri Lanka (SEUSL)\nCandidate: M. I. Ahamed (Reg. No: SEU/IS/20/BS/084 | Index: BSCS-2020-084) | Supervisor: Dr. M. A. M. Mohamed | Academic Year 2026/2027",
    )

    # Slide 2: Context & Background (Finding M01 Resolution: Consistent Bounded Provenance Language)
    s2 = prs.slides[1]
    _set_para(
        s2.shapes[1].text_frame.paragraphs[3],
        "•  The Need for Proactive Provenance: Proactive watermarking provides machine-checkable evidence of watermark presence; signed provenance records support laboratory registration-priority verification (while legal ownership requires independent identity & trusted-time validation).",
    )

    # Slide 3: Threat literature context (M05 bounded base-paper comparison + IEEE TMM 2026)
    s3 = prs.slides[2]
    _set_para(
        s3.shapes[1].text_frame.paragraphs[0],
        "❌  Vulnerability 1: Overwriting Attacks (Yao et al., AAAI-26): Literature reports white-, gray-, and black-box overwriting threats against unkeyed neural watermarking systems (AudioSeal, WavMark), motivating a keyed countermeasure.",
    )
    _set_para(
        s3.shapes[1].text_frame.paragraphs[1],
        "❌  Vulnerability 2: Neural Speech Enhancement Attacks (IEEE TMM 2026): Deep speech denoisers (DCCRN, DB-AIAT, Demucs DNS64, MetricGAN+) treat high-frequency additive watermarks as unwanted background noise, stripping provenance under black-box settings while keeping speech clear.",
    )

    # Slide 4: Theoretical Hypotheses
    s4 = prs.slides[3]
    _set_para(
        s4.shapes[1].text_frame.paragraphs[0],
        "💡  RQ1: Statistical Key Separation under Bounded Overwriting (H07 Bounded Scope)\n    Hypothesis 1: Deterministic pseudo-random vectors from PBKDF2-HMAC-SHA256 & counter-mode HMAC-SHA256 exhibit near-zero expected cross-correlation (E[rho_AB] ≈ 0, while finite-length sample correlations vary with Var(rho) ~ 1/M). Under empirical bounded distortion (K=1..5 attackers, alpha_Bob=0.010..0.050, and 100-key search), Alice's signature remains above calibrated threshold (Z_A >= 4.05).",
    )
    _set_para(
        s4.shapes[1].text_frame.paragraphs[1],
        "💡  RQ2: Formant-Aligned Denoising Survivability\n    Hypothesis 2: Deep denoisers are penalized if they suppress human vowel formants (F1, F2). Modulating cD3 (1000 - 2000 Hz) forces frozen external neural denoisers (Demucs DNS64, MetricGAN+) to preserve the watermark to retain intelligibility.",
    )
    _set_para(
        s4.shapes[1].text_frame.paragraphs[2],
        "💡  RQ3: Calibrated Perceptual Pareto Optimality (H04 & Open- vs. Closed-Loop Ablation)\n    Hypothesis 3: Selected on N=30 val split (`alpha=0.010` Closed-Loop Target-Z: 21/30 = 70.0% joint pass vs. Open-Loop 12/30 = 40.0%), achieving a N=60 held-out test simultaneous joint pass rate of 42/60 (70.0%, 95% CI [57.5%, 80.1%]; 18/60 = 30.0% miss >=1 strict target: 16 PESQ-only, 2 Z-only), with marginal means PESQ=4.524 (44/60>=4.50), STOI=0.9976 (60/60>=0.99), SNR=24.96 dB, and detection sub-metric Z>=4.05 on 58/60 (96.7%).",
    )

    # Slide 5: State-of-the-Art Gap Table (row 5 = SecureAudio Trace; M05 bounded scope)
    t5 = prs.slides[4].shapes[1].table
    row5 = ["SecureAudio Trace (Ours)", "Proposed Countermeasure", "HMAC-SHA256", "Bounded K=1..5 (Z_A>=6.95)", "Demucs (11/12), MetricGAN+ (10/12)", "13/14 Mean (178/210 = 84.8% Clips)"]
    for c_idx, val in enumerate(row5):
        _set_cell(t5.rows[5].cells[c_idx], val)

    # Slide 5: Literature Review & Research Gap Table (M02: replace unqualified 0% / 100% claims)
    _set_cell(t5.rows[1].cells[3], "Reported vulnerable under Yao et al. (2026) evaluated settings (near-100% ASR)")
    _set_cell(t5.rows[2].cells[3], "Reported vulnerable under Yao et al. (2026) evaluated settings")
    _set_cell(t5.rows[4].cells[3], "Near-100% ASR in evaluated white/gray/black-box tests (Yao et al., 2026)")

    # Slide 6: Embedding Architecture
    s6 = prs.slides[5]
    _set_para(
        s6.shapes[1].text_frame.paragraphs[0],
        "⚙️  1. Stage-1 Sync & Stage-2 Level-4 DWT-DCT Decomposition\n    BPO=12 STFT exponential sync gain (400-3392 Hz), then Level-4 'db4' DWT extracting cD3 (1-2 kHz) and energy-weighted cD2 (2-4 kHz) across speech formants.",
    )
    _set_para(
        s6.shapes[1].text_frame.paragraphs[1],
        "⚙️  2. Time-Gated Envelope Type-II DCT Modulation\n    Orthogonal Type-II DCT modulates the middle 90% of cD3 ([0.05..0.95]) and lower 55% of cD2 ([0..0.55]), shaped by spectral envelopes and smooth activity gates.",
    )
    _set_para(
        s6.shapes[1].text_frame.paragraphs[2],
        "⚙️  3. Cryptographic PRF (64-Byte Derived Key PBKDF2 + HMAC-SHA256)\n    Passphrase K (>=6 chars) undergoes PBKDF2-HMAC-SHA256 (10,000 iters, dklen=64B / 512-bit derived key output; security bounded by passphrase entropy) and Counter-Mode HMAC-SHA256 expansion into {-1, +1}^M.",
    )

    # Slide 7: Mathematical Rigor (Finding M01 & Exact PRF Equations)
    s7 = prs.slides[6]
    _set_para(s7.shapes[1].text_frame.paragraphs[0], "📐  Domain-Separated PBKDF2-HMAC-SHA256 + Custom Counter-Based HMAC-SHA256 Bitstream Expansion:")
    _set_para(
        s7.shapes[1].text_frame.paragraphs[1],
        "    K_derived = PBKDF2-HMAC-SHA256(K, Tag || Nonce, 10^4, dklen=64B / 512-bit derived key; security bounded by passphrase entropy)\nBlock_i = HMAC-SHA256(K_derived, Nonce || uint32_be(i)), i = 0..ceil(M/256)-1 (custom zero-based counter; no SP 800-108 fixed-input framing or RFC 5869 chaining)",
    )
    _set_para(
        s7.shapes[1].text_frame.paragraphs[2],
        "📐  Statistical Key Separation under Bounded Overwriting:",
    )
    _set_para(
        s7.shapes[1].text_frame.paragraphs[3],
        "    For independent secure keys K_A != K_B:  E[rho_AB] ≈ 0  (while actual finite-length correlations vary, Var(rho) ~ 1/M; 100-key range [-0.0399, +0.0606])\n==> Empirical bounded separation (100-key search min Z_A = 7.31 >= 4.05 and K=1..5 attacks are empirical, not a universal security proof)",
    )
    _set_para(s7.shapes[1].text_frame.paragraphs[4], "📐  Calibrated Pitch-Compensated Matched Filter (M = 6, BPO = 12):")
    _set_para(
        s7.shapes[1].text_frame.paragraphs[5],
        "    Z_max = max_{s in grid} r(C_s, W_K) * sqrt(N - 3)\nCalibrated Threshold: Z_max >= 4.05  ==>  Held-Out FAR = 1/5,400 = 0.0185% (Wilson CI [0.0033%, 0.1048%]); Expanded 3/18,000 = 0.0167% repeated trials (Wilson CI [0.0057%, 0.0490% < 0.1%])",
    )

    # Slide 8: Keyed Verification vs Passive AI Probe Ablation (H06)
    s8 = prs.slides[7]
    _set_para(s8.shapes[0].text_frame.paragraphs[1], "Keyed Verification vs. Passive AI Probe Ablation")
    _set_para(
        s8.shapes[1].text_frame.paragraphs[0],
        "🛡️  Negative Control: Unkeyed Passive STFT Probes Fail (N=120 Held-Out Clips)\n    Zero-shot Frozen ResNet-18 achieves AUC = 0.5094 (Acc = 50.00%, TP = 0). A 3-epoch Fine-Tuned ResNet-18 STFT probe also performs near chance (AUC = 0.4775, Acc = 46.67%, val AUC = 0.5567).",
    )
    _set_para(
        s8.shapes[1].text_frame.paragraphs[1],
        "🛡️  Time-Domain Energy Baseline vs. Low-Distortion BPO=12 STFT + Level-4 DWT\n    Unkeyed time-domain detection reaches only AUC = 0.6078 (Acc = 50.83%), showing limited sensitivity across the evaluated unkeyed STFT probes (AUC ≈ 0.50; not proof of universal stealth).",
    )
    _set_para(
        s8.shapes[1].text_frame.paragraphs[2],
        "🛡️  Calibrated Keyed Matched Filter (tau = 4.05, M = 6, Run run_20261114-065856 & EXPANDED-18K-CALIBRATION-20261115-GENUINE)\n    Achieves Acc = 98.33%, TPR = 96.67%, FPR = 0.00%, F1 = 0.9831, AUC = 1.00000 (TP=58, TN=60, FP=0, FN=2) while rejecting wrong keys (1/5,400 FAR = 0.0185%, Wilson 95% CI [0.0033%, 0.1048%]). At tau = 4.05, the expanded audit observed 3/18,000 FPs (0.0167%) on each overlapping cohort (36 ⊂ 90 clips, 21 speakers; 3/36 = 8.33% & 3/90 = 3.33% recordings and 3/21 = 14.29% speakers had >=1 FP; external speakers open): descriptive trial Wilson CI [0.0057%, 0.0490%], utterance CI [0.0000%, 0.0389%], speaker CI [0.0000%, 0.0286%] / [0.0000%, 0.0349%].",
    )
    _set_para(
        s8.shapes[1].text_frame.paragraphs[3],
        "🛡️  Operational Verification Rule\n    🟢 Earliest Verified Local Registrant: Z_max >= 4.05 with claimed key K (+ Ed25519 genesis record)\n    🔴 Intruder / Unverified: Z_max < 4.05 (Passive AI probe is non-gating diagnostic context only)",
    )

    # Slide 9: Quality Benchmark & Pareto Plot
    s9 = prs.slides[8]
    _set_para(s9.shapes[0].text_frame.paragraphs[1], "Empirical Result 1: Held-Out Multi-Corpus Speech Fidelity")
    s9_pic = [sh for sh in s9.shapes if not sh.has_text_frame][0]
    _swap_picture(s9, s9_pic, ROOT / "test_benchmark_plot.png")
    s9_txt = [sh for sh in s9.shapes if sh.has_text_frame and sh != s9.shapes[0]][0]
    _set_para(s9_txt.text_frame.paragraphs[0], "Held-Out Joint Compliance (42/60 = 70.0%) & Mode Ablation (alpha = 0.010, Closed-Loop Target-Z)")
    _set_para(s9_txt.text_frame.paragraphs[1], "•  Simultaneous Joint Pass (Primary Outcome, N=60, 14 speakers): 42/60 = 70.0% (95% CI [57.5%, 80.1%]; LibriSpeech 26/32=81.3%, Sinhala 11/16=68.8%, ARCTIC 5/12=41.7%); 18/60 (30.0%) miss >=1 target.")
    _set_para(s9_txt.text_frame.paragraphs[2], "•  30% Failure Breakdown (18/60): FAIL_PESQ_4_50_ONLY = 16/60 (26.7%: [4.2549, 4.4963]; all Z>=4.13), FAIL_Z_4_05_ONLY = 2/60 (3.3%: sin_6314 Z=3.962, sin_7183 Z=4.040), FAIL_MULTIPLE = 0/60.")
    _set_para(s9_txt.text_frame.paragraphs[3], "•  Marginal Sub-Metrics: Mean PESQ-WB = 4.524 (44/60 = 73.3% >= 4.50, 59/60 >= 4.30), STOI = 0.9976 (60/60 >= 0.99), SNR = 24.96 dB, keyed Z>=4.05 sub-metric = 58/60 (96.7%).")
    _set_para(s9_txt.text_frame.paragraphs[4], "•  Like-for-Like val (N=30) @ alpha=0.010: Open-Loop Scalar (1.0x) = 12/30 (40.0%, SNR 34.45 dB, Z=3.63) vs. Closed-Loop Target-Z = 21/30 (70.0%, SNR 27.47 dB, Z=7.14).")
    _set_para(s9_txt.text_frame.paragraphs[5], "•  Open-Loop Val Neighbors (N=30): 0.005 (1/30), 0.007 (2/30), 0.009 (10/30), [0.010 Open 12/30 vs Closed 21/30], 0.012 (13/30), 0.015 (16/30), 0.020 (19/30).")

    # Slide 10: DeepMark Chart
    s10 = prs.slides[9]
    _set_para(s10.shapes[0].text_frame.paragraphs[1], "Empirical Result 2: IEEE DeepMark Benchmark (N=15, 13/14 Mean Z>=4.05)")
    s10_pic = [sh for sh in s10.shapes if not sh.has_text_frame][0]
    _swap_picture(s10, s10_pic, ROOT / "deepmark_benchmark_plot.png")

    # Slide 11: DeepMark Details (Finding M02 + Checklist Per-Clip Failure Examples)
    s11 = prs.slides[10]
    _set_para(s11.shapes[0].text_frame.paragraphs[1], "DeepMark Robustness: Clip-Level Rates & Per-Clip Failures (N=15)")
    _set_para(
        s11.shapes[1].text_frame.paragraphs[0],
        "📊  High MP3 Robustness in the Evaluated Sample (14/15 per bitrate) & Pooled Clip Pass = 178/210 (84.8%, 13/14 Mean Z>=4.05): MP3 192/128/64k, 8k resample, 4k/3k LPF, 0.5x/1.5x, Clip 80%, & Clean pass 14/15 (93.3%) each (sole miss: ls_4970_4970-29093-0000, Z=2.34–2.66).",
    )
    _set_para(
        s11.shapes[1].text_frame.paragraphs[1],
        "📊  Noise Limitation (FAIL @ AWGN 15 dB): AWGN 25 dB passes 10/15 (66.7%, Z=5.03; 5 fails: ls_4970, ls_4507, sin_6314, sin_9228, arctic_slt_a0002), whereas AWGN 15 dB FAILS condition mean (Z=3.97 < 4.05, 8/15 = 53.3%; 7 fails incl. ls_4970=1.96, sin_6314=2.28, ls_4507=2.51, arctic_slt=3.19).",
    )
    _set_para(
        s11.shapes[1].text_frame.paragraphs[2],
        "📊  BPO=12 Pitch-Shift Limits (H09): Recovers Pitch +1 Semi (Z=4.49, 10/15 = 66.7%; 5 fails: ls_4970=1.36, sin_9228=3.09, sin_6314_0052=3.17, ls_4507=3.31, sin_6314_0000=3.59) and Pitch -1 Semi (Z=4.52, 10/15 = 66.7%; 5 fails: sin_6314_0052=1.83, ls_4970=2.43, sin_9228=2.54, ls_4507=2.89, arctic_slt=3.14) vs. -0.04/0.11 uncompensated.",
    )
    _set_para(
        s11.shapes[1].text_frame.paragraphs[3],
        "📊  Anchor Comparison: Separately reported tonal anchor test_synth.wav passes 14/14 (incl. AWGN 15dB Z=4.86); real-speech robustness is strictly bounded to tested conditions (84.8% clip pass, not 100%).",
    )

    # Slide 12: Overwriting Defense & Plot
    s12 = prs.slides[11]
    _set_para(s12.shapes[0].text_frame.paragraphs[1], "Empirical Result 3: Overwriting Stress Scope & Transactional Arbiter")
    s12_pic = [sh for sh in s12.shapes if not sh.has_text_frame][0]
    _swap_picture(s12, s12_pic, ROOT / "test_arbiter_plot.png")
    s12_txt = [sh for sh in s12.shapes if sh.has_text_frame and sh != s12.shapes[0]][0]
    _set_para(s12_txt.text_frame.paragraphs[0], "AAAI-26 Overwriting & Stress Scope (RUN-OVERWRITE-1794637919-9b9a2c63)")
    _set_para(s12_txt.text_frame.paragraphs[1], "•  Primary Collision: Alice embeds ('Alice@2026', Z_A=8.09, SNR=32.14 dB); Bob overwrites (28.81 dB, Z_Bob=8.23, Z_Alice=7.79 >= 4.05, Z_Rand=2.42 < 4.05).")
    _set_para(s12_txt.text_frame.paragraphs[2], "•  Repeated Sequential Overwrites (H07, K=1..5): Alice survives K=1 (Z_A=7.80), K=2 (7.79), K=3 (7.42), and K=5 (6.95 >= 4.05, SNR=25.05 dB).")
    _set_para(s12_txt.text_frame.paragraphs[3], "•  Varied Attacker Strength (alpha_Bob=0.010..0.050): Alice survives 1x to 5x overwrite (Z_A = 7.79 -> 7.82 -> 7.67 -> 7.30 -> 6.45 >= 4.05).")
    _set_para(s12_txt.text_frame.paragraphs[4], "•  100-Key Adversarial Search & Jamming: Worst-case min Z_A = 7.31 (100/100 >= 4.05); blind cD3+cD4 jamming Z_A = 7.99; leaked-key oracle Z_A = 0.80.")
    _set_para(s12_txt.text_frame.paragraphs[5], "•  Real Speech Multi-Clip Overwrite (N=12): 12/12 (100%) Alice survival (mean Z_A=6.79, min=4.72), 11/12 (91.7%) dual collision.")
    _set_para(s12_txt.text_frame.paragraphs[6], "•  Arbitration Outcome (M01): Ed25519 genesis chronology (0.4s earlier) identifies Alice as earliest verified local registrant (laboratory provenance arbitration; 9/9 = 100%).")
    _set_para(s12_txt.text_frame.paragraphs[7], "•  Legal Boundary: Certifies local registration chronology; statutory legal title requires external RFC 3161 TSA & KYC.")

    # Slide 13: External Neural Speech Enhancement Defense & Separated Equal-SNR vs Equal-Quality Baselines
    s13 = prs.slides[12]
    _set_para(s13.shapes[0].text_frame.paragraphs[1], "Empirical Result 4: External Neural SE & Separated Baselines")
    t13 = s13.shapes[1].table
    se_rows = [
        ["Speech Enhancer (N=12 Real Speech)", "Hybrid cD3 Z", "Pass (>=4.05)", "PESQ (vs WM)", "STOI", "Status"],
        ["Clean / FormantSE / LPF 3.5k", "6.16 / 6.13 / 6.16", "12/12 (100%)", "3.84 - 4.64", "0.994 - 1.000", "PASSED"],
        ["Berouti SpecSub / Wiener MMSE", "5.70 / 6.01", "11/12 (91.7%)", "4.09 / 4.37", "0.999 / 1.000", "PASSED"],
        ["Meta Demucs DNS64 (External Neural)", "5.86 (dZ=-0.30)", "11/12 (91.7%)", "4.13", "0.998", "PASSED"],
        ["SpeechBrain MetricGAN+ (External)", "5.17 (dZ=-0.98)", "10/12 (83.3%)", "3.65", "0.983", "PASSED"],
    ]
    for r_idx, row_vals in enumerate(se_rows):
        for c_idx, val in enumerate(row_vals):
            _set_cell(t13.rows[r_idx].cells[c_idx], val)
    s13_note = [sh for sh in s13.shapes if sh.has_text_frame and sh != s13.shapes[0]][0]
    _set_para(s13_note.text_frame.paragraphs[0], "🛡️ Separated Baselines (Equal-SNR vs. Equal-Quality) & Model-Specific Scope:")
    _set_para(
        s13_note.text_frame.paragraphs[1],
        "Demucs DNS64 (11/12 = 91.7%, fail: ls_4507) & MetricGAN+ (10/12 = 83.3%, fails: ls_4507, sin_6314) are small-sample model-specific (N=12, 10 speakers), not universal immunity. Equal-SNR (~26.25 dB): cD1 PESQ=2.26 & Time PESQ=2.19 (audible hiss) vs. Hybrid PESQ=4.48. Equal-Quality (PESQ>=4.45): cD1 post-LPF3.5k drops to 0/12 (0%, Z=0.35) & Time post-Demucs to 7/12 (58.3%) vs. Hybrid 12/12 & 11/12.",
    )

    # Slide 14: Workbench UI
    s14 = prs.slides[13]
    _set_para(
        s14.shapes[1].text_frame.paragraphs[0],
        "🖥️  Tab 1: Creator (Watermark Embedding)\n    512-bit PBKDF2 + HMAC-SHA256 Level-4 DWT-DCT (cD3+cD2)/cD1/Time embedding, 3-panel spectrogram residual, SQLite WAL RFC 8032 Ed25519 registration, and PESQ/STOI quality scorecard.",
    )
    _set_para(
        s14.shapes[1].text_frame.paragraphs[1],
        "🖥️  Tab 2: Verifier (Calibrated Keyed Verification)\n    BPO=12 pitch-compensated matched-filter calibrated at tau = 4.05 (1/5,400 held-out FAR), registered Ed25519 key-pinning verification, and non-gating passive ResNet-18 diagnostic display.",
    )
    _set_para(
        s14.shapes[1].text_frame.paragraphs[2],
        "🖥️  Tab 3: Metrics Lab (Fidelity, External SE & DeepMark)\n    Open- vs. Closed-Loop alpha sweeps, 14-condition IEEE DeepMark benchmark runner, and frozen Meta Demucs DNS64 / SpeechBrain MetricGAN+ verification.",
    )
    _set_para(
        s14.shapes[1].text_frame.paragraphs[3],
        "🖥️  Tab 4: Arbiter Lab & Repeatable Live Demo (Functionality Demo Only)\n    Functionality demo only (4/4 workflow stages pass; demo_clean_speech.wav STOI=0.9476 misses >=0.990 target). High-fidelity held-out speech example ls_3729_3729-6852-0000.wav (PESQ=4.6074, STOI=0.9984, Z=8.296) is shown separately alongside the 42/60 (70.0%) test joint pass rate.",
    )

    # Slide 15: Contributions
    s15 = prs.slides[14]
    _set_para(s15.shapes[1].text_frame.paragraphs[0], "🌟  1. Crash-Safe Transactional Overwriting Defense: HMAC-SHA256 orthogonality + SQLite-first WAL Ed25519 key pinning resolves 9/9 (100%) collisions to earliest verified local registrant.")
    _set_para(s15.shapes[1].text_frame.paragraphs[1], "🌟  2. Self-Contained Offline Neural SE Validation (Bounded N=12): All 6 tested transformations pass mean tau >= 4.05 (+ 1 clean reference): Demucs DNS64 (11/12, Z=5.86) & MetricGAN+ (10/12, Z=5.17); separated Equal-SNR vs. Equal-Quality baselines.")
    _set_para(s15.shapes[1].text_frame.paragraphs[2], "🌟  3. Empirical Calibration & 3-Role Classifier Ablation: N=5,400 trials (1/5,400 = 0.0185%) & separate expanded 3/18,000 repeated trials (36 ⊂ 90 clips, 21 speakers: 3/36 & 3/90 recordings had >=1 FP; Wilson CI [0.0057%, 0.0490%], utterance [0.0000%, 0.0389%], speaker [0.0000%, 0.0286%]/[0.0000%, 0.0349%]); keyed AUC=1.000 vs. probe 0.478.")
    _set_para(s15.shapes[1].text_frame.paragraphs[3], "🌟  4. BPO=12 Pitch-Invariant DeepMark & Separated Held-Out Outcomes: 174 clips (41 speakers); N=60 test: (a) Simultaneous Joint Compliance = 42/60 (70.0%, 18/60 fail >=1 target); (b) Standalone Keyed Detection Rate = 58/60 (96.7%); DeepMark 178/210 (84.8%).")
    _set_para(s15.shapes[1].text_frame.paragraphs[4], "🌟  5. Cryptographic Provenance & Re-Audit Acceptance: SP 800-132 PBKDF2 + Custom Counter-Mode HMAC-SHA256 PRF + 35/35 pytest passed (workspace & clean-ZIP) + PESQ-WB & mode-ablation audits.")

    # Slide 16: Timeline
    s16 = prs.slides[15]
    _set_para(
        s16.shapes[1].text_frame.paragraphs[0],
        "📅  Phase 1: Literature Review, Threat Modeling & Corpus Curation (Jun – Jul 2026)\n    AAAI-26 overwriting & IEEE TMM 2026 neural SE literature audit, and 174-clip 41-speaker 3-corpus dataset curation. [COMPLETED]",
    )
    _set_para(
        s16.shapes[1].text_frame.paragraphs[1],
        "📅  Phase 2: Core Engineering & Cryptographic Architecture (Aug – Sep 2026)\n    Level-4 db4 DWT-DCT engine (cD3 90% + cD2 55%), 512-bit PBKDF2-HMAC-SHA256 PRF, BPO=12 pitch invariance, and crash-safe SQLite-first Ed25519 authority. [COMPLETED]",
    )
    _set_para(
        s16.shapes[1].text_frame.paragraphs[2],
        "📅  Phase 3: Empirical Benchmarking, Calibration & QA Remediation (Oct – 17 Nov 2026)\n    Offline Demucs DNS64 & MetricGAN+ evaluation, N=5,400/18,000 calibration, 14x15 DeepMark matrix, Open- vs. Closed-Loop ablation, PESQ audit & 35/35 pytest. [COMPLETED]",
    )
    _set_para(
        s16.shapes[1].text_frame.paragraphs[3],
        "📅  Phase 4: Final Viva Defense, Supervisor Approval & Publication (Late Nov 2026 – Feb 2027)\n    Supervisor/HoD sign-off, honours viva defense, new unseen external-speaker trials, and federated RFC 3161 TSA integration. [IN PROGRESS]",
    )

    # Locate or create dedicated Limitations & Failure Boundaries slide right before CONCLUSION
    lim_slide = None
    conc_idx = None
    for idx, sl in enumerate(prs.slides):
        hdr_txt = " ".join(
            sh.text_frame.text for sh in sl.shapes if sh.has_text_frame
        ).upper()
        if "LIMITATIONS & BOUNDARIES" in hdr_txt or "EMPIRICAL LIMITATIONS" in hdr_txt:
            lim_slide = sl
        elif "CONCLUSION" in hdr_txt and "KEY CONCLUSION" in hdr_txt:
            conc_idx = idx

    if lim_slide is None:
        # Clone Slide 5 layout (clean white slide with exact theme styling) and insert before CONCLUSION
        blank_layout = prs.slide_layouts[6]
        lim_slide = prs.slides.add_slide(blank_layout)
        # Copy styled header banner shape from Slide 5 (shape 0)
        hdr_copy = deepcopy(prs.slides[4].shapes[0]._element)
        lim_slide.shapes._spTree.append(hdr_copy)
        # Add clean 7-row x 4-column Limitations Table matching S5 geometry
        tbl_shape = lim_slide.shapes.add_table(7, 4, Inches(0.6), Inches(1.4), Inches(11.0), Inches(5.1))
        # Move newly appended slide directly before CONCLUSION
        sld_id_lst = prs.slides._sldIdLst
        new_id = sld_id_lst[-1]
        sld_id_lst.remove(new_id)
        insert_pos = conc_idx if conc_idx is not None else len(sld_id_lst) - 1
        sld_id_lst.insert(insert_pos, new_id)

    _set_para(lim_slide.shapes[0].text_frame.paragraphs[0], "LIMITATIONS & BOUNDARIES")
    _set_para(lim_slide.shapes[0].text_frame.paragraphs[1], "Pre-Viva Limitations, Failure Rates & Open Risks")
    lim_tbl = [sh for sh in lim_slide.shapes if sh.has_table][0].table
    col_widths = [Inches(2.3), Inches(2.1), Inches(3.7), Inches(2.9)]
    for c_i, w in enumerate(col_widths):
        lim_tbl.columns[c_i].width = w
    lim_rows = [
        ["Limitation Dimension", "Verified Rate / Bound", "Observed Failures & Specific Clips", "Operational / Scientific Implication"],
        ["Joint Quality + Detection (test N=60)", "42/60 = 70.0% Joint Pass (30.0% fail >=1 target)", "16/60 PESQ-only ([4.2549, 4.4963], min arctic_ksp_a0005); 2/60 Z-only (sin_6314=3.96, sin_7183=4.04)", "Lead with 70% joint compliance, not 96.7% detection alone."],
        ["DeepMark Aggregate & Baseline", "178/210 = 84.8% Clips (13/14 condition means)", "ls_4970_4970-29093-0000 fails Clean & 9 DSP/MP3 conds (Z=2.34–2.66 -> 14/15)", "Robust within tested conditions; not 100% clip immunity."],
        ["Strong Additive Noise & Pitch", "AWGN 15 dB: 8/15 (53.3%, FAIL); Pitch ±1: 10/15 (66.7%)", "7 AWGN15 fails (incl. sin_6314, ls_4507, arctic_slt); 5 fails each @ Pitch ±1; cal AWGN20=13/36", "Needs ECC redundancy & continuous warp sync in future work."],
        ["External Neural SE (N=12, 10 spk)", "Demucs DNS64: 11/12 (91.7%); MetricGAN+: 10/12 (83.3%)", "Demucs fail: ls_4507_4507-16021-0000; MetricGAN+ fails: ls_4507 & sin_6314_0000039087", "Small-sample, model-specific survival, not universal."],
        ["18k Null Calibration & Alpha Mode", "3/18,000 (0.0167%) x 2 overlapping cohorts (36 ⊂ 90, 21 spk)", "3/36 (8.33%) & 3/90 (3.33%) clips and 3/21 (14.29%) speakers >=1 FP; alpha=0.010 Closed (21/30) vs Open (12/30)", "Retain cluster CIs; new external speakers remain future test."],
        ["Live Demo, Chronology & Sign-Off", "Demo STOI=0.9476 (<0.99); Local Arbiter 9/9", "demo_clean_speech.wav is functionality-only (ls_3729 hi-fi: PESQ 4.607, STOI 0.998); signature pending", "Prototype earliest local registrant only; awaiting SEUSL sign-off."],
    ]
    for r_idx, row_vals in enumerate(lim_rows):
        for c_idx, val in enumerate(row_vals):
            cell = lim_tbl.rows[r_idx].cells[c_idx]
            _set_cell(cell, val)
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(10.5 if r_idx == 0 else 9.5)
                    run.font.bold = (r_idx == 0 or c_idx == 0)
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if r_idx == 0 else RGBColor(0x0F, 0x17, 0x2A)

    # Locate Conclusion & Thank You slides dynamically after potential insertion
    s_conc = None
    s_thank = None
    for sl in prs.slides:
        hdr_txt = " ".join(sh.text_frame.text for sh in sl.shapes if sh.has_text_frame).upper()
        if "CONCLUSION" in hdr_txt and "KEY CONCLUSION" in hdr_txt:
            s_conc = sl
        elif "THANK YOU" in hdr_txt:
            s_thank = sl

    # Conclusion & Future Directions
    _set_para(
        s_conc.shapes[1].text_frame.paragraphs[0],
        "🎯  Key Conclusion\n    SecureAudio Trace delivers calibrated cryptographic audio provenance—uniting HMAC-SHA256 subspace orthogonality, cD3 formant-band embedding, BPO=12 pitch invariance, and crash-safe SQLite-first WAL RFC 8032 Ed25519 timestamps.",
    )
    _set_para(
        s_conc.shapes[1].text_frame.paragraphs[1],
        "🎯  Verified Headline & Honest Scope (Robust Within Tested Conditions)\n    Leads with 42/60 (70.0%) simultaneous joint pass (30.0% miss >=1 target: 16 PESQ, 2 Z; means: PESQ=4.524, STOI=0.9976, 58/60=96.7% detection sub-metric), 1/5,400 (0.0185%) & 3/18,000 (0.0167%, utterance CI <=0.0389%, speaker CI <=0.0349% over 36 ⊂ 90 overlapping clips, 21 speakers) FAR, Demucs 11/12 & MetricGAN+ 10/12 (N=12), and DeepMark 178/210 (84.8% clips; AWGN15 8/15 FAIL).",
    )
    _set_para(
        s_conc.shapes[1].text_frame.paragraphs[2],
        "🎯  Future Work 1: Unseen External Speakers, Continuous Warp & Heavy-Noise Coding\n    Validating beyond the 21 held-out speakers, extending BPO=12 to fractional WSOLA warps, and adding ECC redundancy for <=15 dB AWGN.",
    )
    _set_para(
        s_conc.shapes[1].text_frame.paragraphs[3],
        "🎯  Future Work 2: Edge & Federated TSA Deployment\n    Porting the DWT-DCT BPO=12 kernel to C++/WebAssembly and replicating SQLite WAL provenance authorities across federated external RFC 3161 TSA nodes.",
    )

    # References & Q&A (Finding H01 & L01 Resolution: Traceable Publisher-Verified Citations)
    _set_para(
        s_thank.shapes[1].text_frame.paragraphs[2],
        "\nKey References:\n1. L. Yao, C. Huang, S. Wang, et al., 'Yours or Mine? Overwriting Attacks Against Neural Audio Watermarking,' Proc. AAAI-26, 2026, doi:10.1609/aaai.v40i33.39997.\n2. A. M. Gomez, J. M. Martín-Doñas & A. M. Peinado, 'Exploiting Neural Speech Enhancement Models to Undermine Voice Watermarking,' IEEE TMM, 2026.\n3. S. Kovačević et al., 'DeepMark Benchmark: Redefining Audio Watermarking Robustness,' IEEE Access, vol. 14, pp. 62031–62044, 2026.\n4. ITU-T Rec. P.862.2 (PESQ-WB), C. H. Taal et al. (STOI), R. S. Roman et al. (AudioSeal, ICML 2024), G. Chen et al. (WavMark, Interspeech 2024), Défossez et al. (Demucs), Fu et al. (MetricGAN+).",
    )

    prs.save(pptx_path)
    print(f"Updated PPTX saved: {pptx_path}")


if __name__ == "__main__":
    update_pptx(SRC_PPTX)
    if DECK_PPTX.exists():
        update_pptx(DECK_PPTX)
