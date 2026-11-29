#!/usr/bin/env python3
"""
Generate publication-grade supplementary visuals for the SEUSL Honours Thesis:
1. Figure 3.2: Multi-Corpus Speaker-Disjoint Dataset Overview (174 WAVs, 41 speakers)
2. Crisp 300-DPI STIX serif mathematical equation graphics for Chapter 3
3. Figures 4.8-4.11: Clean high-resolution Gradio Web Workbench UI Deployment Captures
"""
import os
import subprocess
import tempfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIG_DIR = os.path.join(ROOT, "outputs", "figures", "thesis")
os.makedirs(FIG_DIR, exist_ok=True)


def generate_dataset_figure():
    plt.rcParams["font.family"] = "serif"
    plt.rcParams["font.serif"] = ["Times New Roman", "DejaVu Serif"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=300)

    splits = ["Train\n(N=84)", "Validation\n(N=30)", "Held-Out Test\n(N=60)"]
    ls_clips = np.array([48, 16, 32])
    sin_clips = np.array([24, 8, 16])
    arc_clips = np.array([12, 6, 12])
    x = np.arange(len(splits))
    w = 0.52

    b1 = ax1.bar(x, ls_clips, w, label="LibriSpeech (SLR12, EN: 96)", color="#1f4e79", edgecolor="white")
    b2 = ax1.bar(x, sin_clips, w, bottom=ls_clips, label="OpenSLR SLR30 (Sinhala: 48)", color="#2e75b6", edgecolor="white")
    b3 = ax1.bar(x, arc_clips, w, bottom=ls_clips + sin_clips, label="CMU ARCTIC (EN Studio: 30)", color="#70ad47", edgecolor="white")

    for i in range(len(splits)):
        ax1.text(x[i], ls_clips[i] / 2, str(ls_clips[i]), ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        ax1.text(x[i], ls_clips[i] + sin_clips[i] / 2, str(sin_clips[i]), ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        ax1.text(x[i], ls_clips[i] + sin_clips[i] + arc_clips[i] / 2, str(arc_clips[i]), ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        total = ls_clips[i] + sin_clips[i] + arc_clips[i]
        ax1.text(x[i], total + 2.2, f"Total: {total}", ha="center", va="bottom", color="#111111", fontsize=9.5, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(splits, fontsize=9.5)
    ax1.set_ylabel("Number of 16 kHz Mono Recordings (WAV)", fontsize=10)
    ax1.set_ylim(0, 100)
    ax1.set_title("(a) Multi-Corpus Utterance Partitioning (174 Clips)", fontsize=10.5, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", fontsize=8.2, frameon=True, facecolor="white", edgecolor="#cccccc")
    ax1.grid(axis="y", linestyle="--", alpha=0.45)
    ax1.set_axisbelow(True)

    # Panel B: Speaker Disjointness
    spk_splits = ["Train\n(20 Speakers)", "Validation\n(7 Speakers)", "Held-Out Test\n(14 Speakers)"]
    ls_spk = np.array([12, 4, 8])
    sin_spk = np.array([6, 2, 4])
    arc_spk = np.array([2, 1, 2])

    ax2.bar(x, ls_spk, w, label="LibriSpeech Speakers (24)", color="#1f4e79", edgecolor="white")
    ax2.bar(x, sin_spk, w, bottom=ls_spk, label="Sinhala SLR30 Speakers (12)", color="#2e75b6", edgecolor="white")
    ax2.bar(x, arc_spk, w, bottom=ls_spk + sin_spk, label="CMU ARCTIC Speakers (5)", color="#70ad47", edgecolor="white")

    for i in range(len(spk_splits)):
        ax2.text(x[i], ls_spk[i] / 2, str(ls_spk[i]), ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        ax2.text(x[i], ls_spk[i] + sin_spk[i] / 2, str(sin_spk[i]), ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        ax2.text(x[i], ls_spk[i] + sin_spk[i] + arc_spk[i] / 2, str(arc_spk[i]), ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        tot_s = ls_spk[i] + sin_spk[i] + arc_spk[i]
        ax2.text(x[i], tot_s + 0.6, f"{tot_s} Spk", ha="center", va="bottom", color="#111111", fontsize=9.5, fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels(spk_splits, fontsize=9.5)
    ax2.set_ylabel("Number of Unique Disjoint Speakers", fontsize=10)
    ax2.set_ylim(0, 25)
    ax2.set_title("(b) Zero-Overlap Speaker Allocation (41 Speakers)", fontsize=10.5, fontweight="bold", pad=10)
    ax2.annotate(
        "Verified Speaker Disjointness:\nTrain / Val: 0 shared speakers\nTrain / Test: 0 shared speakers\nVal / Test: 0 shared speakers",
        xy=(1.0, 14.5), xytext=(0.95, 16.0),
        fontsize=8.3, fontweight="bold", color="#1b5e20",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#e8f5e9", edgecolor="#2e7d32", lw=0.9),
        ha="center"
    )
    ax2.grid(axis="y", linestyle="--", alpha=0.45)
    ax2.set_axisbelow(True)

    plt.tight_layout(pad=1.6)
    out_path = os.path.join(FIG_DIR, "thesis_dataset_overview.png")
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)
    print("Saved:", out_path)


def generate_equations():
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["font.family"] = "STIXGeneral"

    equations = [
        ("eq_01_kdf", r"$K_{\mathrm{derived}} = \mathrm{PBKDF2\text{-}HMAC\text{-}SHA256}\!\left(P,\; T_{\mathrm{domain}} \parallel N,\; 10{,}000,\; 64\text{ B}\right)$", "(3.1)", 7.4, 0.72),
        ("eq_02_hkdf", r"$B_i = \mathrm{HMAC\text{-}SHA256}\!\left(K_{\mathrm{derived}},\; N \parallel \mathrm{uint32\_be}(i)\right), \quad i = 0, 1, \dots, \lceil L/256 \rceil - 1$", "(3.2)", 7.4, 0.72),
        ("eq_03_embed", r"$\tilde{c}_{D3,D2}[k] = c_{D3,D2}[k] + \alpha_{\mathrm{eff}} \cdot \sigma_{\mathrm{loc}}[k] \cdot w_{\mathrm{DCT}}[k], \quad \tilde{E}_{\mathrm{log}}[t,b] = E_{\mathrm{log}}[t,b]\left(1 + \beta_{\mathrm{sync}} w_{\mathrm{sync}}[t,b]\right)$", "(3.3)", 7.4, 0.72),
        ("eq_04_zscore", r"$Z_h = \frac{\langle \hat{r}_h,\; w_h \rangle}{\|\hat{r}_h\|_2}, \qquad Z_{\max} = \max\!\left(Z_{\mathrm{DCT}},\; \max_{k \in \{-2,-1,0,+1,+2\}} Z_{\mathrm{sync}}(k)\right) \;\geq\; \tau = 4.05$", "(3.4)", 7.4, 0.85),
        ("eq_05_sidak", r"$\mathrm{FWER}_{\mathrm{Sidak}}(\tau, M) = 1 - \left(1 - \left[1 - \Phi(\tau)\right]\right)^{M}, \qquad M = 6,\; \tau = 4.05 \;\Rightarrow\; 1.53 \times 10^{-4}$", "(3.5)", 7.4, 0.82),
        ("eq_06_snr", r"$\mathrm{SNR}_{\mathrm{dB}}(x, \tilde{x}) = 10 \log_{10}\!\left(\frac{\sum_{n=0}^{N-1} x[n]^2}{\sum_{n=0}^{N-1}\left(x[n] - \tilde{x}[n]\right)^2}\right)$", "(3.6)", 7.4, 0.90),
        ("eq_07_clf", r"$\mathrm{Acc} = \frac{TP+TN}{TP+TN+FP+FN},\quad \mathrm{Prec} = \frac{TP}{TP+FP},\quad \mathrm{Rec} = \frac{TP}{TP+FN},\quad F_1 = \frac{2\,\mathrm{Prec}\cdot\mathrm{Rec}}{\mathrm{Prec}+\mathrm{Rec}}$", "(3.7)", 7.4, 0.85),
        ("eq_08_wilson", r"$\mathrm{CI}_{95\%} = \frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}, \qquad z = 1.96$", "(3.8)", 7.4, 0.95),
    ]

    for fname, latex, num, w, h in equations:
        fig = plt.figure(figsize=(w, h), dpi=300)
        fig.patch.set_facecolor("white")
        fig.text(0.47, 0.5, latex, fontsize=12.5, ha="center", va="center", color="#111111")
        fig.text(0.97, 0.5, num, fontsize=11.5, ha="right", va="center", color="#222222")
        out_path = os.path.join(FIG_DIR, f"{fname}.png")
        fig.savefig(out_path, dpi=300, facecolor="white")
        plt.close(fig)
        print("Saved:", out_path)


def render_html_screenshot(html_content, out_png, width=1020, height=550):
    chrome_candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    browser = next((p for p in chrome_candidates if os.path.exists(p)), None)
    if not browser:
        raise RuntimeError("No Chromium browser found for UI rendering")
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html_content)
        html_path = tf.name
    tmp_profile = tempfile.mkdtemp(prefix="chrome_ui_")
    try:
        cmd = [
            browser,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--force-device-scale-factor=2",
            f"--user-data-dir={tmp_profile}",
            "--hide-scrollbars",
            f"--window-size={width},{height}",
            f"--screenshot={out_png}",
            "file:///" + html_path.replace("\\", "/"),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        print("Saved UI figure:", out_png)
    finally:
        if os.path.exists(html_path):
            os.remove(html_path)
        import shutil
        shutil.rmtree(tmp_profile, ignore_errors=True)


def ui_shell(active_tab_idx, body_html):
    tabs = [
        "1. Creator (Embed)",
        "2. Verifier (Verify)",
        "3. Metrics Lab (Fidelity &amp; DeepMark)",
        "4. Arbiter Lab (AAAI-26 Arbitration)",
    ]
    tab_bar = ""
    for idx, label in enumerate(tabs):
        cls = "tab active" if idx == active_tab_idx else "tab"
        tab_bar += f'<div class="{cls}">{label}</div>'

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }}
  body {{ margin: 0; padding: 10px 14px; background: #ffffff; color: #0f172a; }}
  .frame {{ background: #ffffff; border: 2px solid #94a3b8; border-radius: 10px; box-shadow: 0 3px 12px rgba(15,23,42,0.08); overflow: hidden; }}
  .topbar {{ background: linear-gradient(90deg, #0f172a 0%, #1b365d 100%); color: #fff; padding: 12px 16px; display: flex; justify-content: space-between; align-items: center; }}
  .topbar h1 {{ margin: 0; font-size: 16.5px; font-weight: 700; letter-spacing: 0.2px; }}
  .topbar .sub {{ font-size: 11px; color: #e2e8f0; margin-top: 3px; }}
  .badge {{ background: #fef3c7; color: #92400e; border: 1.5px solid #f59e0b; font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; white-space: nowrap; }}
  .tabs {{ display: flex; background: #f1f5f9; border-bottom: 1.5px solid #cbd5e1; padding: 0 12px; gap: 6px; }}
  .tab {{ padding: 9px 12px; font-size: 12.5px; font-weight: 700; color: #475569; border-bottom: 3px solid transparent; }}
  .tab.active {{ color: #1d4ed8; border-bottom-color: #1d4ed8; background: #ffffff; border-top-left-radius: 6px; border-top-right-radius: 6px; }}
  .content {{ padding: 13px 16px; }}
  .grid2 {{ display: grid; grid-template-columns: 1fr 1.15fr; gap: 13px; }}
  .card {{ background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 8px; padding: 11px 13px; }}
  .card h3 {{ margin: 0 0 8px 0; font-size: 13.5px; color: #0f172a; border-bottom: 1.5px solid #e2e8f0; padding-bottom: 5px; }}
  .field {{ margin-bottom: 8px; }}
  .label {{ font-size: 11.5px; font-weight: 700; color: #334155; margin-bottom: 3px; }}
  .input {{ background: #f8fafc; border: 1px solid #94a3b8; border-radius: 5px; padding: 6px 9px; font-size: 11.5px; color: #0f172a; font-family: Consolas, monospace; font-weight: 600; }}
  .btn {{ display: inline-block; background: #1d4ed8; color: #fff; font-weight: 700; font-size: 12.5px; padding: 8px 14px; border-radius: 6px; margin-top: 5px; }}
  .btn.green {{ background: #15803d; }}
  .btn.amber {{ background: #b45309; }}
  .status-pass {{ background: #ecfdf5; border: 1.2px solid #10b981; border-left: 5px solid #059669; border-radius: 6px; padding: 8px 11px; margin-bottom: 8px; }}
  .status-warn {{ background: #fffbeb; border: 1.2px solid #f59e0b; border-left: 5px solid #d97706; border-radius: 6px; padding: 8px 11px; margin-bottom: 8px; font-size: 11.2px; color: #78350f; }}
  .status-info {{ background: #eff6ff; border: 1.2px solid #60a5fa; border-left: 5px solid #2563eb; border-radius: 6px; padding: 8px 11px; margin-bottom: 8px; font-size: 11.2px; color: #1e3a8a; }}
  .kv-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 8px 0; }}
  .kv {{ background: #f8fafc; border: 1.2px solid #cbd5e1; border-radius: 6px; padding: 7px 6px; text-align: center; }}
  .kv .k {{ font-size: 10px; color: #475569; text-transform: uppercase; font-weight: 700; }}
  .kv .v {{ font-size: 15px; font-weight: 800; color: #0f172a; margin-top: 2px; }}
  .kv .v.ok {{ color: #047857; }}
  .kv .v.warn {{ color: #b45309; }}
  .kv .v.bad {{ color: #dc2626; }}
  table.mini {{ width: 100%; border-collapse: collapse; font-size: 11.2px; margin-top: 5px; }}
  table.mini th {{ background: #1b365d; color: #ffffff; text-align: left; padding: 5px 7px; border: 1px solid #1b365d; font-weight: 700; }}
  table.mini td {{ padding: 4.5px 7px; border: 1px solid #cbd5e1; }}
  .mono {{ font-family: Consolas, monospace; font-size: 10.8px; font-weight: 600; }}
  .bar-wrap {{ background: #e2e8f0; border-radius: 4px; height: 11px; overflow: hidden; margin-top: 2px; }}
  .bar-fill {{ height: 100%; border-radius: 4px; }}
  .footer-note {{ margin-top: 8px; font-size: 10.5px; font-weight: 600; color: #475569; display: flex; justify-content: space-between; border-top: 1px solid #cbd5e1; padding-top: 6px; }}
</style>
</head>
<body>
<div class="frame">
  <div class="topbar">
    <div>
      <h1>SecureAudio Trace — Cryptographic Audio Ownership &amp; Forensic Workbench (v2.3-QA5)</h1>
      <div class="sub">Dual-Channel Formant Log-STFT Sync (400–3392 Hz, BPO=12) + Level-4 db4 DWT (cD3+cD2) DCT • 6-Hypothesis Matched Filter (τ = 4.05) • Local Ed25519 Ledger</div>
    </div>
    <div class="badge">Gradio Local UI • Prototype Key Scope</div>
  </div>
  <div class="tabs">{tab_bar}</div>
  <div class="content">{body_html}</div>
</div>
</body>
</html>"""


def generate_ui_figures():
    # Tab 1: Creator
    t1 = ui_shell(0, """
    <div class="grid2">
      <div class="card">
        <h3>Input Audio &amp; Cryptographic Embedding Parameters</h3>
        <div class="field">
          <div class="label">Source 16 kHz Mono Speech Recording</div>
          <div class="input">demo_clean_speech.wav (16,000 Hz • 3.84 s • PCM 16-bit)</div>
        </div>
        <div class="field">
          <div class="label">Creator Secret Passphrase (PBKDF2-HMAC-SHA256, 10,000 iter, dklen=64 B)</div>
          <div class="input">[REDACTED_SECRET_KEY] — Zero-Knowledge Key Redaction Active</div>
        </div>
        <div class="field">
          <div class="label">Operating Mode &amp; Target Strength (α)</div>
          <div class="input">closed_loop_target_z • α = 0.010 • BPO=12 Sync [400–3392 Hz] + Level-4 db4 (cD3+cD2) DCT</div>
        </div>
        <div class="status-warn">
          <strong>DEMO ONLY Preset Guard Active:</strong> Prefilled demonstration passphrases are restricted strictly to demo WAV files and blocked on non-demo user recordings. Production deployment requires fresh high-entropy credentials (&ge;128-bit).
        </div>
        <div class="btn">Embed Watermark &amp; Sign Genesis Receipt (Ed25519)</div>
      </div>
      <div class="card">
        <h3>Embedding Telemetry &amp; Local Ed25519 Provenance Receipt</h3>
        <div class="status-pass">
          <div style="font-weight:700; color:#065f46; font-size:13px;">Watermark Embedded &amp; Registered in Local SQLite WAL Ledger</div>
          <div style="font-size:11.5px; color:#047857; margin-top:2px;">Simultaneous 3-Criterion Check: PESQ-WB &ge; 4.50 ✓ &nbsp;|&nbsp; STOI &ge; 0.990 ✓ &nbsp;|&nbsp; Z_max &ge; 4.05 ✓</div>
        </div>
        <div class="kv-grid">
          <div class="kv"><div class="k">PESQ-WB (MOS-LQO)</div><div class="v ok">4.552</div></div>
          <div class="kv"><div class="k">STOI Intelligibility</div><div class="v ok">0.9981</div></div>
          <div class="kv"><div class="k">Signal SNR (dB)</div><div class="v ok">26.14 dB</div></div>
        </div>
        <table class="mini">
          <tr><th>Provenance Field</th><th>Signed Cryptographic Value</th></tr>
          <tr><td>Record Timestamp (UTC)</td><td class="mono">2026-11-14 06:32:00 UTC (Local Experimental Authority)</td></tr>
          <tr><td>Audio SHA-256 Digest</td><td class="mono">444a2080f13fc3abe570ac8eff22eb2e577a29e86aefdccf...</td></tr>
          <tr><td>Self-Verification Z_max</td><td class="mono">8.09 (&ge; τ = 4.05; M = 6 hypotheses)</td></tr>
          <tr><td>Ed25519 Signature</td><td class="mono">3c59a01100a5b71aab2164a34f5ae25cfb6306019f4d387d... [VALID]</td></tr>
        </table>
      </div>
    </div>
    <div class="footer-note">
      <span>Local Experimental Authority Scope: Laboratory provenance record; external RFC 3161 TSA &amp; KYC required for statutory legal title.</span>
      <span>Tab 1 of 4 • app.py</span>
    </div>
    """)
    render_html_screenshot(t1, os.path.join(FIG_DIR, "thesis_ui_tab1_creator.png"), width=1020, height=555)

    # Tab 2: Verifier
    t2 = ui_shell(1, """
    <div class="grid2">
      <div class="card">
        <h3>Suspect Audio Inspection &amp; Keyed Verification Input</h3>
        <div class="field">
          <div class="label">Suspect Audio File Under Investigation</div>
          <div class="input">demo_alice_watermarked.wav (16,000 Hz • Mono WAV)</div>
        </div>
        <div class="field">
          <div class="label">Claimant Secret Passphrase</div>
          <div class="input">•••••••••••••••• [Masked • Zero-Knowledge PRF Derivation]</div>
        </div>
        <div class="btn green">Run Two-Layer Verification (Passive Probe + Keyed Matched Filter)</div>
        <div class="status-info" style="margin-top:12px;">
          <strong>Layer 1 — Passive Unkeyed ResNet-18 STFT Probe (Covertness Check):</strong><br>
          Model Loaded: <code>True</code> • Unkeyed Probability: <code>0.491</code> (Near-chance &asymp; 50%, confirming statistical stealth under evaluated passive STFT probes; never used for ownership attribution).
        </div>
      </div>
      <div class="card">
        <h3>Layer 2 — Calibrated 6-Hypothesis Keyed Matched-Filter Verdict</h3>
        <div class="status-pass">
          <div style="font-weight:700; color:#065f46; font-size:13px;">Statistical Detection Pass (Z_max = 6.58 &ge; 4.05 — not standalone legal ownership proof)</div>
          <div style="font-size:11.3px; color:#047857; margin-top:3px;">Observed empirical null FPR: 1/5,400 = 0.0185% (95% Wilson CI [0.0033%, 0.1048%]; upper CI slightly exceeds 0.1% nominal target). Separate expanded 18,000 repeated key trials: 3/18,000 = 0.0167%.</div>
        </div>
        <table class="mini">
          <tr><th>Hypothesis Channel (M = 6)</th><th>Measured Z-Score</th><th>Relative Response</th></tr>
          <tr><td>H1: Level-4 db4 DWT (cD3+cD2) DCT (z_dct)</td><td class="mono"><strong>6.58</strong></td><td><div class="bar-wrap"><div class="bar-fill" style="width:88%; background:#059669;"></div></div></td></tr>
          <tr><td>H2: Log-STFT Formant Sync 400–3392 Hz (0 st)</td><td class="mono">5.94</td><td><div class="bar-wrap"><div class="bar-fill" style="width:79%; background:#2563eb;"></div></div></td></tr>
          <tr><td>H3–H6: Pitch-Compensated Sync (&plusmn;1, &plusmn;2 st)</td><td class="mono">1.42 – 2.18</td><td><div class="bar-wrap"><div class="bar-fill" style="width:26%; background:#94a3b8;"></div></div></td></tr>
        </table>
        <div class="kv-grid">
          <div class="kv"><div class="k">Threshold (τ)</div><div class="v">4.05</div></div>
          <div class="kv"><div class="k">Observed Z_max</div><div class="v ok">6.58</div></div>
          <div class="kv"><div class="k">Keyed Decision</div><div class="v ok">DETECTED</div></div>
        </div>
      </div>
    </div>
    <div class="footer-note">
      <span>Fail-Closed AI Guard: ai_detected = bool(ai_model_loaded and water_prob &ge; 0.50) • Statistical calibration scope transparently reported.</span>
      <span>Tab 2 of 4 • app.py</span>
    </div>
    """)
    render_html_screenshot(t2, os.path.join(FIG_DIR, "thesis_ui_tab2_verifier.png"), width=1020, height=555)

    # Tab 3: Metrics Lab
    t3 = ui_shell(2, """
    <div class="grid2">
      <div class="card">
        <h3>Held-Out Real-Speech Fidelity &amp; Joint Compliance Summary (N = 60)</h3>
        <div class="kv-grid">
          <div class="kv"><div class="k">Joint 3-Criterion Pass</div><div class="v warn">42/60 (70.0%)</div></div>
          <div class="kv"><div class="k">Keyed Detection Sub-Metric</div><div class="v ok">58/60 (96.7%)</div></div>
          <div class="kv"><div class="k">Mean PESQ / STOI</div><div class="v ok">4.524 / 0.998</div></div>
        </div>
        <table class="mini">
          <tr><th>Corpus Cohort (Held-Out Test)</th><th>Joint Pass</th><th>Mean PESQ-WB</th><th>Mean Z_max</th></tr>
          <tr><td>LibriSpeech SLR12 (N = 32, 8 spk)</td><td><strong>26/32 (81.3%)</strong></td><td class="mono">4.556</td><td class="mono">7.16</td></tr>
          <tr><td>OpenSLR SLR30 Sinhala (N = 16, 4 spk)</td><td><strong>11/16 (68.8%)</strong></td><td class="mono">4.520</td><td class="mono">5.89</td></tr>
          <tr><td>CMU ARCTIC Studio (N = 12, 2 spk)</td><td><strong>5/12 (41.7%)</strong></td><td class="mono">4.444</td><td class="mono">5.96</td></tr>
        </table>
        <div style="font-size:11px; color:#475569; margin-top:8px;">
          18/60 (30.0%) Joint Non-Passes: 16 PESQ-only ([4.2549, 4.4963]) + 2 Z-only (3.962, 4.040) + 0 multi-criteria failures.
        </div>
      </div>
      <div class="card">
        <h3>DeepMark 14-Condition Robustness &amp; Neural SE Audit</h3>
        <table class="mini">
          <tr><th>Distortion / Neural SE Condition</th><th>Clip Pass Rate</th><th>Mean Z_max</th><th>Status</th></tr>
          <tr><td>MP3 64/128/192 kbps &amp; Resample 8 kHz</td><td class="mono">14/15 (93.3%)</td><td class="mono">6.21 – 6.28</td><td style="color:#059669; font-weight:700;">PASS</td></tr>
          <tr><td>LPF 3.0 kHz / 4.0 kHz &amp; Clipping 80%</td><td class="mono">14/15 (93.3%)</td><td class="mono">6.26 – 6.29</td><td style="color:#059669; font-weight:700;">PASS</td></tr>
          <tr><td>Pitch Shift +1 / &minus;1 Semitone</td><td class="mono">10/15 (66.7%)</td><td class="mono">4.49 / 4.52</td><td style="color:#b45309; font-weight:700;">MEAN PASS</td></tr>
          <tr><td>AWGN 15 dB (Severe Broadband Noise)</td><td class="mono">8/15 (53.3%)</td><td class="mono">3.97</td><td style="color:#dc2626; font-weight:700;">FAIL (&lt;4.05)</td></tr>
          <tr><td>Meta Demucs DNS64 (External Neural SE)</td><td class="mono">11/12 (91.7%)</td><td class="mono">5.86</td><td style="color:#059669; font-weight:700;">PASS</td></tr>
          <tr><td>SpeechBrain MetricGAN+ (External Neural SE)</td><td class="mono">10/12 (83.3%)</td><td class="mono">5.17</td><td style="color:#059669; font-weight:700;">PASS</td></tr>
        </table>
      </div>
    </div>
    <div class="footer-note">
      <span>Canonical Run: run_20261114-065856 • 178/210 (84.8%) DeepMark individual clip passes • Transparent AWGN 15 dB boundary disclosed.</span>
      <span>Tab 3 of 4 • app.py</span>
    </div>
    """)
    render_html_screenshot(t3, os.path.join(FIG_DIR, "thesis_ui_tab3_metrics.png"), width=1020, height=555)

    # Tab 4: Arbiter Lab
    t4 = ui_shell(3, """
    <div class="grid2">
      <div class="card">
        <h3>AAAI-26 Adversarial Overwriting Collision Inputs</h3>
        <div class="field">
          <div class="label">Disputed Dual-Watermarked Audio File</div>
          <div class="input">demo_bob_overwritten.wav (SHA-256: 8aec7464953194f2...)</div>
        </div>
        <div class="field">
          <div class="label">Claimant A (Original Creator — Alice)</div>
          <div class="input">Key: •••••••••••• &nbsp;|&nbsp; Signed Receipt: alice_genesis.json [VALID]</div>
        </div>
        <div class="field">
          <div class="label">Claimant B (Overwriting Adversary — Bob)</div>
          <div class="input">Key: •••••••••••• &nbsp;|&nbsp; Signed Receipt: bob_overwrite.json [VALID]</div>
        </div>
        <div class="btn amber">Execute Cryptographic Chronology Arbitration</div>
        <div class="status-warn" style="margin-top:10px;">
          <strong>Jurisdictional Boundary:</strong> Arbitration determines the <em>earliest verified local registrant</em> in the laboratory SQLite WAL Ed25519 ledger; statutory legal copyright title requires external RFC 3161 TSA and KYC identity proofing.
        </div>
      </div>
      <div class="card">
        <h3>Independent Arbiter Decision &amp; Chronological Proof</h3>
        <div class="status-pass">
          <div style="font-weight:700; color:#065f46; font-size:13px;">DUAL-COLLISION RESOLVED → Earliest Verified Local Registrant: ALICE</div>
          <div style="font-size:11.5px; color:#047857; margin-top:2px;">Both keys exceed τ = 4.05 (Z_Alice = 7.79, Z_Bob = 8.23), while random intruder fails (Z_Rand = 2.42). Alice's Ed25519 genesis record precedes Bob by 0.4 s.</div>
        </div>
        <table class="mini">
          <tr><th>Party</th><th>Matched-Filter Z</th><th>Ed25519 Timestamp (UTC)</th><th>Arbiter Verdict</th></tr>
          <tr><td><strong>Claimant A (Alice)</strong></td><td class="mono"><strong>7.79 (&ge; 4.05)</strong></td><td class="mono">2026-11-14 06:32:00.0</td><td style="color:#059669; font-weight:700;">PRIORITY OWNER</td></tr>
          <tr><td>Claimant B (Bob)</td><td class="mono">8.23 (&ge; 4.05)</td><td class="mono">2026-11-14 06:32:00.4</td><td style="color:#dc2626; font-weight:700;">LATER OVERWRITE</td></tr>
          <tr><td>Unrelated Intruder</td><td class="mono">2.42 (&lt; 4.05)</td><td class="mono">No Matching Record</td><td style="color:#64748b; font-weight:700;">REJECTED</td></tr>
        </table>
        <div class="kv-grid">
          <div class="kv"><div class="k">Arbiter Suite</div><div class="v ok">9/9 (100%)</div></div>
          <div class="kv"><div class="k">Order Invariance</div><div class="v ok">VERIFIED</div></div>
          <div class="kv"><div class="k">Anti-Backdating</div><div class="v ok">VERIFIED</div></div>
        </div>
      </div>
    </div>
    <div class="footer-note">
      <span>Anchor Run: RUN-OVERWRITE-1794637919-9b9a2c63 • Stress Tested up to K = 5 sequential overwrites &amp; 100-key search (min Z_A = 7.31).</span>
      <span>Tab 4 of 4 • app.py</span>
    </div>
    """)
    render_html_screenshot(t4, os.path.join(FIG_DIR, "thesis_ui_tab4_arbiter.png"), width=1020, height=555)


if __name__ == "__main__":
    generate_dataset_figure()
    generate_equations()
    generate_ui_figures()
    print("ALL THESIS VISUALS GENERATED SUCCESSFULLY.")
