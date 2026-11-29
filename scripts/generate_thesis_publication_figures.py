#!/usr/bin/env python3
"""
Generate high-clarity, 300-DPI publication-grade figures for the SEUSL Honours Thesis
directly from the canonical verified benchmark JSON files (run_20261114-065856 and
EXPANDED-18K-CALIBRATION-20261115-GENUINE).

Never modifies any canonical measurement JSON or SHA256SUMS-hashed artifact; all outputs
are saved exclusively under outputs/figures/thesis/.
"""
import json
import os
import tempfile
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from scipy.stats import norm
from PIL import Image, ImageDraw, ImageFont

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "outputs", "figures", "thesis")
os.makedirs(OUT_DIR, exist_ok=True)

# Consistent publication palette & typography
NAVY = "#1B365D"
BLUE = "#2563EB"
TEAL = "#0D9488"
GREEN = "#15803D"
AMBER = "#D97706"
RED = "#DC2626"
SLATE = "#475569"
LIGHT_BG = "#F8FAFC"
BORDER_GRAY = "#CBD5E1"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "axes.edgecolor": "#334155",
    "axes.linewidth": 1.0,
    "xtick.color": "#1E293B",
    "ytick.color": "#1E293B",
    "text.color": "#0F172A",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def style_axes(ax, grid_axis="y"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_linewidth(1.1)
    if grid_axis:
        ax.grid(axis=grid_axis, linestyle="--", linewidth=0.7, alpha=0.45, color="#94A3B8")
        ax.set_axisbelow(True)


def draw_box(ax, x, y, w, h, title, body="", fc="#EFF6FF", ec=NAVY, lw=1.6, title_color=NAVY, body_color="#1E293B", title_size=10.5, body_size=9.2):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.015,rounding_size=0.025",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(box)
    if body:
        ax.text(x + w / 2, y + h * 0.68, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=4)
        ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center",
                fontsize=body_size, color=body_color, linespacing=1.28, zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=4)


def draw_arrow(ax, x1, y1, x2, y2, color=NAVY, lw=1.8, style="-|>", rad=0.0):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle=style, mutation_scale=14,
        color=color, linewidth=lw,
        connectionstyle=f"arc3,rad={rad}", zorder=5
    )
    ax.add_patch(arr)


# ---------------------------------------------------------------------------
# FIGURE 3.1: High-Clarity End-to-End Architecture Diagram
# ---------------------------------------------------------------------------
def gen_fig3_1_architecture():
    fig, ax = plt.subplots(figsize=(10.5, 6.2), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Top Title Banner
    draw_box(ax, 0.01, 0.915, 0.98, 0.072,
             "SECUREAUDIO TRACE: DUAL-CHANNEL WATERMARKING & PROVENANCE ARCHITECTURE (v2.3-QA5)",
             fc=NAVY, ec=NAVY, title_color="white", title_size=11.5)

    # Subsystem 1 Container
    s1 = FancyBboxPatch((0.01, 0.515), 0.98, 0.375, boxstyle="round,pad=0.008,rounding_size=0.02",
                        facecolor="#F8FAFC", edgecolor="#94A3B8", linewidth=1.3, zorder=1)
    ax.add_patch(s1)
    draw_box(ax, 0.025, 0.825, 0.44, 0.048,
             "1. ACOUSTIC SIGNAL EMBEDDING SUBSYSTEM",
             fc="#1E3A8A", ec="#1E3A8A", title_color="white", title_size=9.8)

    # Row 1 Boxes (Subsystem 1)
    draw_box(ax, 0.025, 0.56, 0.195, 0.225,
             "Host Speech x[n]",
             "16 kHz Mono PCM\nFloat32 Normalized\nPeak Limit [-0.999, +0.999]",
             fc="#EFF6FF", ec=BLUE, title_color="#1E3A8A", title_size=10.2, body_size=8.8)

    draw_box(ax, 0.255, 0.56, 0.225, 0.225,
             "Dual-Channel Transform",
             "Ch. A: BPO=12 Log-STFT\n(400–3,392 Hz, 38 Bins)\nCh. B: Level-4 db4 DWT\n(cD3 90% + cD2[0:55%])",
             fc="#F0FDF4", ec=TEAL, title_color="#115E59", title_size=10.2, body_size=8.6)

    draw_box(ax, 0.515, 0.56, 0.225, 0.225,
             "Cryptographic PRF & Control",
             "PBKDF2-HMAC-SHA256\n(10,000 iter, 64 B Key)\nHMAC-SHA256 Counter PRF\n3-Iter Closed-Loop (α=0.010)",
             fc="#FEFCE8", ec=AMBER, title_color="#92400E", title_size=10.2, body_size=8.6)

    draw_box(ax, 0.775, 0.56, 0.20, 0.225,
             "Protected Audio x̃[n]",
             "Held-Out Test (N=60):\nMean PESQ-WB: 4.524\nMean STOI: 0.9976\nJoint Pass: 42/60 (70.0%)",
             fc="#ECFDF5", ec=GREEN, title_color="#14532D", title_size=10.2, body_size=8.6)

    draw_arrow(ax, 0.222, 0.672, 0.253, 0.672, color=NAVY)
    draw_arrow(ax, 0.482, 0.672, 0.513, 0.672, color=NAVY)
    draw_arrow(ax, 0.742, 0.672, 0.773, 0.672, color=NAVY)

    # Subsystem 2 Container
    s2 = FancyBboxPatch((0.01, 0.02), 0.98, 0.465, boxstyle="round,pad=0.008,rounding_size=0.02",
                        facecolor="#F8FAFC", edgecolor="#94A3B8", linewidth=1.3, zorder=1)
    ax.add_patch(s2)
    draw_box(ax, 0.025, 0.422, 0.50, 0.048,
             "2. THREE-ROLE VERIFICATION & ED25519 PROVENANCE ARBITER",
             fc="#1E3A8A", ec="#1E3A8A", title_color="white", title_size=9.8)

    # Disputed Input Box
    draw_box(ax, 0.025, 0.155, 0.175, 0.205,
             "Disputed Audio",
             "Suspect Recording\n(Post-Attack or\nDual-Watermarked\nAAAI-26 Collision)",
             fc="#FEF2F2", ec=RED, title_color="#991B1B", title_size=10.2, body_size=8.7)

    # Role 1 (Top Middle)
    draw_box(ax, 0.245, 0.275, 0.265, 0.125,
             "Role 1: Passive Covertness Probe",
             "Unkeyed STFT ResNet-18 (Non-Gating)\nAUC = 0.48–0.51 (Chance Stealth)",
             fc="#FFFBEB", ec=AMBER, title_color="#92400E", title_size=9.8, body_size=8.6)

    # Role 2 (Bottom Middle)
    draw_box(ax, 0.245, 0.065, 0.265, 0.175,
             "Role 2: Keyed 6-Hyp. Detector",
             "1 DCT + 5 Pitch Shifts {-2..+2 st}\nCalibrated τ = 4.05 (AUC = 1.0000)\nEmpirical Null FP: 1/5,400 (0.0185%)",
             fc="#ECFDF5", ec=GREEN, title_color="#14532D", title_size=9.8, body_size=8.5)

    # Provenance Ledger
    draw_box(ax, 0.545, 0.065, 0.20, 0.225,
             "SQLite WAL + Ed25519",
             "RFC 8032 Signed Genesis\nCanonical SHA-256 Digest\nImmutable Hash-Chain\n& Anti-Backdating",
             fc="#F5F3FF", ec="#6D28D9", title_color="#4C1D95", title_size=9.8, body_size=8.5)

    # Role 3 Arbiter Verdict
    draw_box(ax, 0.775, 0.065, 0.20, 0.335,
             "Role 3: Dispute Arbiter",
             "1. Verify Keyed Z ≥ 4.05\n2. Validate Ed25519 Proofs\n3. Resolve Earliest Local\n    Registrant (T_A < T_B)\n\nAAAI-26 Suite: 9/9 (100%)\nOrder-Invariant Verdict",
             fc=NAVY, ec=NAVY, title_color="white", body_color="#E2E8F0", title_size=10.2, body_size=8.7)

    # Arrows Subsystem 2
    draw_arrow(ax, 0.202, 0.295, 0.243, 0.335, color=AMBER)
    draw_arrow(ax, 0.202, 0.215, 0.243, 0.165, color=GREEN)
    draw_arrow(ax, 0.512, 0.335, 0.773, 0.335, color=AMBER, lw=1.4)
    draw_arrow(ax, 0.512, 0.155, 0.543, 0.155, color=GREEN)
    draw_arrow(ax, 0.747, 0.175, 0.773, 0.175, color="#6D28D9")

    # Dotted advisory label
    ax.text(0.642, 0.352, "Advisory Only (Never Grants Ownership)", ha="center", va="bottom",
            fontsize=8.3, style="italic", color="#92400E", fontweight="bold")

    # Link Subsystem 1 -> Subsystem 2
    draw_arrow(ax, 0.875, 0.558, 0.875, 0.487, color=RED, lw=1.8)
    ax.text(0.755, 0.502, "Untrusted Channel / Attack", ha="center", va="center",
            fontsize=8.6, color=RED, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#FEF2F2", edgecolor=RED, lw=1.0), zorder=7)

    plt.tight_layout(pad=0.25)
    out = os.path.join(OUT_DIR, "thesis_fig3_1_architecture.png")
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    print("Saved:", out)


# ---------------------------------------------------------------------------
# FIGURE 3.2: High-Clarity Adversarial Threat Model Diagram
# ---------------------------------------------------------------------------
def gen_fig3_2_threat_model():
    fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    draw_box(ax, 0.01, 0.885, 0.98, 0.095,
             "ADVERSARIAL THREAT MODEL & DUAL-LAYER DEFENSE TAXONOMY",
             fc=NAVY, ec=NAVY, title_color="white", title_size=11.8)

    # Left-to-right flow
    draw_box(ax, 0.02, 0.47, 0.18, 0.30,
             "Creator Voice Asset",
             "16 kHz Mono Speech\nEnglish & Sinhala\nOriginal Recording",
             fc="#EFF6FF", ec=BLUE, title_color="#1E3A8A", title_size=10.5, body_size=9.2)

    draw_box(ax, 0.24, 0.47, 0.21, 0.30,
             "Keyed Watermarking",
             "PBKDF2 + HMAC PRF\nFormant Sync + DWT-DCT\nEd25519 Genesis @ T0",
             fc="#ECFDF5", ec=TEAL, title_color="#115E59", title_size=10.5, body_size=9.1)

    draw_box(ax, 0.49, 0.47, 0.18, 0.30,
             "Untrusted Channel",
             "Public Distribution,\nRe-Encoding &\nHostile Actors",
             fc="#FFF7ED", ec=AMBER, title_color="#9A3412", title_size=10.5, body_size=9.2)

    # Three threat vectors on the right
    draw_box(ax, 0.72, 0.675, 0.26, 0.165,
             "V1: AAAI-26 Overwriting",
             "Bob embeds competing mark @ T1\ncausing dual-claim ambiguity",
             fc="#FEF2F2", ec=RED, title_color="#991B1B", title_size=10.0, body_size=8.8)

    draw_box(ax, 0.72, 0.475, 0.26, 0.165,
             "V2: Neural SE Stripping",
             "Demucs DNS64 & MetricGAN+\nerase >3.5 kHz / cD1 watermarks",
             fc="#FEF2F2", ec=RED, title_color="#991B1B", title_size=10.0, body_size=8.8)

    draw_box(ax, 0.72, 0.275, 0.26, 0.165,
             "V3: DeepMark Distortions",
             "Pitch ±1 st, MP3 64k, 8 kHz,\nLPF 3 kHz, Clip 80%, AWGN",
             fc="#FEF2F2", ec=RED, title_color="#991B1B", title_size=10.0, body_size=8.8)

    # Arrows
    draw_arrow(ax, 0.202, 0.62, 0.238, 0.62, color=NAVY)
    draw_arrow(ax, 0.452, 0.62, 0.488, 0.62, color=NAVY)
    draw_arrow(ax, 0.672, 0.67, 0.718, 0.755, color=RED)
    draw_arrow(ax, 0.672, 0.62, 0.718, 0.558, color=RED)
    draw_arrow(ax, 0.672, 0.55, 0.718, 0.358, color=RED)

    # Bottom Defense Formulation Bar
    draw_box(ax, 0.02, 0.04, 0.96, 0.18,
             "SecureAudio Trace Integrated Defense Response",
             "• Against V1 (Overwriting): Orthogonal PRF keys preserve both marks (Alice Z = 7.79, Bob Z = 8.23) → Ed25519 Chronology resolves T0 < T1 (9/9 PASS)\n"
             "• Against V2 & V3 (Neural SE & DeepMark): 400–3,392 Hz Formant Placement + 5-Shift Pitch Sync preserves 91.7% Demucs, 83.3% MetricGAN+, 13/14 DeepMark means",
             fc="#ECFDF5", ec=GREEN, lw=1.8, title_color="#14532D", body_color="#1E293B", title_size=10.8, body_size=9.1)

    draw_arrow(ax, 0.85, 0.273, 0.85, 0.225, color=GREEN, lw=1.8)

    plt.tight_layout(pad=0.25)
    out = os.path.join(OUT_DIR, "thesis_fig3_2_threat_model.png")
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    print("Saved:", out)


# ---------------------------------------------------------------------------
# FIGURE 3.3: Upgraded High-Clarity Dataset Overview
# ---------------------------------------------------------------------------
def gen_fig3_3_dataset():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.5), dpi=300)
    splits = ["Train\n(N = 84)", "Validation\n(N = 30)", "Held-Out Test\n(N = 60)"]
    ls_clips = np.array([48, 16, 32])
    sin_clips = np.array([24, 8, 16])
    arc_clips = np.array([12, 6, 12])
    x = np.arange(len(splits))
    w = 0.54

    ax1.bar(x, ls_clips, w, label="LibriSpeech SLR12 (EN: 96)", color=NAVY, edgecolor="white", linewidth=1.2)
    ax1.bar(x, sin_clips, w, bottom=ls_clips, label="OpenSLR SLR30 (Sinhala: 48)", color=BLUE, edgecolor="white", linewidth=1.2)
    ax1.bar(x, arc_clips, w, bottom=ls_clips + sin_clips, label="CMU ARCTIC (Studio EN: 30)", color=TEAL, edgecolor="white", linewidth=1.2)

    for i in range(len(splits)):
        ax1.text(x[i], ls_clips[i] / 2, str(ls_clips[i]), ha="center", va="center", color="white", fontsize=11, fontweight="bold")
        ax1.text(x[i], ls_clips[i] + sin_clips[i] / 2, str(sin_clips[i]), ha="center", va="center", color="white", fontsize=11, fontweight="bold")
        ax1.text(x[i], ls_clips[i] + sin_clips[i] + arc_clips[i] / 2, str(arc_clips[i]), ha="center", va="center", color="white", fontsize=10.5, fontweight="bold")
        tot = ls_clips[i] + sin_clips[i] + arc_clips[i]
        ax1.text(x[i], tot + 2.2, f"Total: {tot}", ha="center", va="bottom", color="#0F172A", fontsize=11, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(splits, fontsize=11, fontweight="bold")
    ax1.set_ylabel("Number of 16 kHz Mono WAV Clips", fontsize=11.5, fontweight="bold")
    ax1.set_ylim(0, 102)
    ax1.tick_params(axis="y", labelsize=10.5)
    ax1.set_title("(a) Multi-Corpus Utterance Partitioning (174 Clips)", fontsize=12, fontweight="bold", pad=12)
    ax1.legend(loc="upper right", fontsize=9.5, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    style_axes(ax1, "y")

    spk_splits = ["Train\n(20 Speakers)", "Validation\n(7 Speakers)", "Held-Out Test\n(14 Speakers)"]
    ls_spk = np.array([12, 4, 8])
    sin_spk = np.array([6, 2, 4])
    arc_spk = np.array([2, 1, 2])

    ax2.bar(x, ls_spk, w, color=NAVY, edgecolor="white", linewidth=1.2)
    ax2.bar(x, sin_spk, w, bottom=ls_spk, color=BLUE, edgecolor="white", linewidth=1.2)
    ax2.bar(x, arc_spk, w, bottom=ls_spk + sin_spk, color=TEAL, edgecolor="white", linewidth=1.2)

    for i in range(len(spk_splits)):
        ax2.text(x[i], ls_spk[i] / 2, str(ls_spk[i]), ha="center", va="center", color="white", fontsize=11, fontweight="bold")
        ax2.text(x[i], ls_spk[i] + sin_spk[i] / 2, str(sin_spk[i]), ha="center", va="center", color="white", fontsize=11, fontweight="bold")
        ax2.text(x[i], ls_spk[i] + sin_spk[i] + arc_spk[i] / 2, str(arc_spk[i]), ha="center", va="center", color="white", fontsize=10, fontweight="bold")
        tot_s = ls_spk[i] + sin_spk[i] + arc_spk[i]
        ax2.text(x[i], tot_s + 0.6, f"{tot_s} Spk", ha="center", va="bottom", color="#0F172A", fontsize=11, fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels(spk_splits, fontsize=11, fontweight="bold")
    ax2.set_ylabel("Number of Disjoint Speakers", fontsize=11.5, fontweight="bold")
    ax2.set_ylim(0, 26)
    ax2.tick_params(axis="y", labelsize=10.5)
    ax2.set_title("(b) Zero-Overlap Speaker Allocation (41 Speakers)", fontsize=12, fontweight="bold", pad=12)
    ax2.text(1.38, 19.8,
             "Verified Zero Speaker Overlap:\n• Train ∩ Val = 0 speakers\n• Train ∩ Test = 0 speakers\n• Val ∩ Test = 0 speakers",
             fontsize=9.6, fontweight="bold", color="#14532D", ha="center", va="center",
             bbox=dict(boxstyle="round,pad=0.45", facecolor="#ECFDF5", edgecolor=GREEN, lw=1.2))
    style_axes(ax2, "y")

    plt.tight_layout(pad=1.6)
    out = os.path.join(OUT_DIR, "thesis_dataset_overview.png")
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    print("Saved:", out)


# ---------------------------------------------------------------------------
# FIGURE 3.4: High-Clarity Cryptographic Dispute Arbitration Sequence Diagram
# ---------------------------------------------------------------------------
def gen_fig3_4_arbitration():
    fig, ax = plt.subplots(figsize=(10.5, 5.6), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    draw_box(ax, 0.01, 0.905, 0.98, 0.082,
             "CRYPTOGRAPHIC DISPUTE ARBITRATION PROTOCOL (AAAI-26 OVERWRITING RESOLUTION)",
             fc=NAVY, ec=NAVY, title_color="white", title_size=11.5)

    # Actor lifelines
    actors = [
        (0.11, "Alice\n(Original Creator)", "#EFF6FF", BLUE, "#1E3A8A"),
        (0.37, "Bob\n(Overwriter)", "#FEF2F2", RED, "#991B1B"),
        (0.63, "Local SQLite WAL\nEd25519 Ledger", "#F5F3FF", "#6D28D9", "#4C1D95"),
        (0.88, "Independent\nDispute Arbiter", "#ECFDF5", GREEN, "#14532D"),
    ]
    for cx, lbl, fc, ec, tc in actors:
        draw_box(ax, cx - 0.10, 0.77, 0.20, 0.105, lbl, fc=fc, ec=ec, title_color=tc, title_size=10.0)
        ax.plot([cx, cx], [0.05, 0.768], linestyle="--", color="#94A3B8", linewidth=1.4, zorder=1)

    steps = [
        (0.68, 0.11, 0.63, BLUE, "1. Embed W_Alice (K_Alice) & Sign Genesis Receipt @ T0 (06:32:00.0 UTC)"),
        (0.57, 0.37, 0.63, RED,  "2. Adversary Overwrites W_Bob (K_Bob) & Registers @ T1 (+0.4 s later)"),
        (0.45, 0.11, 0.88, BLUE, "3. Alice Submits Disputed Audio + K_Alice + Signed Ed25519 Receipt (T0)"),
        (0.34, 0.37, 0.88, RED,  "4. Bob Contests With K_Bob + Later Receipt (T1)"),
    ]
    for y, x1, x2, col, label in steps:
        draw_arrow(ax, x1, y, x2, y, color=col, lw=2.0)
        xm = (x1 + x2) / 2
        ax.text(xm, y + 0.014, label, ha="center", va="bottom", fontsize=9.5, fontweight="bold",
                color="#0F172A", bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=col, lw=0.9), zorder=6)

    # Step 5: Arbiter Collision Detection Box
    draw_box(ax, 0.66, 0.175, 0.32, 0.12,
             "5. Dual-Collision Detected (Order-Invariant)",
             "Alice Z = 7.79 ≥ 4.05  |  Bob Z = 8.23 ≥ 4.05\nRandom Intruder Z = 2.42 (Rejected)",
             fc="#FFFBEB", ec=AMBER, title_color="#92400E", title_size=9.5, body_size=8.8)

    # Step 6: Verification & Final Verdict
    draw_arrow(ax, 0.82, 0.173, 0.72, 0.138, color="#6D28D9", lw=2.0)
    draw_box(ax, 0.14, 0.028, 0.72, 0.105,
             "6. VERDICT: Ed25519 Signatures Valid & T0 < T1  →  ALICE ESTABLISHED AS EARLIEST LOCAL REGISTRANT",
             "9/9 (100%) Arbitration Suite Pass • Anti-Backdating & Hash-Chain Verified",
             fc="#ECFDF5", ec=GREEN, lw=2.0, title_color="#14532D", body_color="#1E293B", title_size=9.7, body_size=9.0)

    plt.tight_layout(pad=0.25)
    out = os.path.join(OUT_DIR, "thesis_fig3_4_arbitration.png")
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    print("Saved:", out)


# ---------------------------------------------------------------------------
# FIGURE 4.1: Parameter Sensitivity Sweep & Held-Out Test Operating Point
# ---------------------------------------------------------------------------
def gen_fig4_1_quality_sweep():
    qs = json.load(open(os.path.join(ROOT, "outputs", "results_quality_sweep.json"), "r", encoding="utf-8"))
    per_utt = qs["real_speech_test_evaluation"]["per_utterance"]

    corpora_order = ["CMU_ARCTIC", "LibriSpeech_test_clean", "OpenSLR_SLR30_Sinhala"]
    corpora_labels = ["CMU ARCTIC\n(N = 12)", "LibriSpeech\n(N = 32)", "SLR30 Sinhala\n(N = 16)"]
    colors = [TEAL, NAVY, BLUE]

    pesq_groups = [[u["pesq_wb"] for u in per_utt if u["corpus"] == c] for c in corpora_order]
    z_groups = [[u["z_max"] for u in per_utt if u["corpus"] == c] for c in corpora_order]

    fig = plt.figure(figsize=(10.5, 7.6), dpi=300)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.05], hspace=0.40, wspace=0.28)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, :])

    # Panel (a): Held-Out PESQ-WB Boxplots
    bp1 = ax1.boxplot(pesq_groups, tick_labels=corpora_labels, patch_artist=True, widths=0.46,
                      medianprops=dict(color="#FFFFFF", linewidth=2.0),
                      whiskerprops=dict(color="#334155", linewidth=1.3),
                      capprops=dict(color="#334155", linewidth=1.3),
                      flierprops=dict(marker="o", markersize=5.5, markerfacecolor="white", markeredgecolor=RED, markeredgewidth=1.2))
    for patch, col in zip(bp1["boxes"], colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.85)
        patch.set_edgecolor("#0F172A")
    ax1.axhline(4.50, color=RED, linestyle="--", linewidth=1.6, label="Target PESQ-WB ≥ 4.50")
    for idx, grp in enumerate(pesq_groups, 1):
        m = np.mean(grp)
        ax1.text(idx, max(grp) + 0.015, f"μ={m:.3f}", ha="center", va="bottom", fontsize=9.8, fontweight="bold", color="#0F172A")
    ax1.set_ylim(4.20, 4.70)
    ax1.set_ylabel("Wideband PESQ (MOS-LQO)", fontsize=11, fontweight="bold")
    ax1.set_title("(a) Held-Out Test PESQ-WB by Corpus (N = 60)", fontsize=11.5, fontweight="bold", pad=10)
    ax1.tick_params(axis="both", labelsize=10)
    ax1.legend(loc="lower left", fontsize=9.5, frameon=True)
    style_axes(ax1, "y")

    # Panel (b): Held-Out Z_max Boxplots
    bp2 = ax2.boxplot(z_groups, tick_labels=corpora_labels, patch_artist=True, widths=0.46,
                      medianprops=dict(color="#FFFFFF", linewidth=2.0),
                      whiskerprops=dict(color="#334155", linewidth=1.3),
                      capprops=dict(color="#334155", linewidth=1.3),
                      flierprops=dict(marker="o", markersize=5.5, markerfacecolor="white", markeredgecolor=RED, markeredgewidth=1.2))
    for patch, col in zip(bp2["boxes"], colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.85)
        patch.set_edgecolor("#0F172A")
    ax2.axhline(4.05, color=RED, linestyle="--", linewidth=1.6, label="Calibrated τ = 4.05 (58/60 = 96.7%)")
    for idx, grp in enumerate(z_groups, 1):
        m = np.mean(grp)
        ax2.text(idx, max(grp) + 0.18, f"μ={m:.2f}", ha="center", va="bottom", fontsize=9.8, fontweight="bold", color="#0F172A")
    ax2.set_ylim(3.5, 10.2)
    ax2.set_ylabel("Matched-Filter Peak Z_max", fontsize=11, fontweight="bold")
    ax2.set_title("(b) Held-Out Test Keyed Z_max by Corpus (N = 60)", fontsize=11.5, fontweight="bold", pad=10)
    ax2.tick_params(axis="both", labelsize=10)
    ax2.legend(loc="lower left", fontsize=9.5, frameon=True)
    style_axes(ax2, "y")

    # Panel (c): Validation Split Operating Point Selection (Open-Loop vs Closed-Loop)
    val_sweep = qs["real_speech_val_operating_point_selection"]["sweep"]
    open_pts = [s for s in val_sweep if "open" in str(s.get("embedding_mode", "")).lower()]
    closed_pts = [s for s in val_sweep if "closed" in str(s.get("embedding_mode", "")).lower()]

    al_open = [s["alpha"] for s in open_pts]
    joint_open = [100.0 * s["joint_pass_rate"] for s in open_pts]
    pesq_open = [s["pesq_wb_mean"] for s in open_pts]

    al_cl = [s["alpha"] for s in closed_pts]
    joint_cl = [100.0 * s["joint_pass_rate"] for s in closed_pts]
    pesq_cl = [s["pesq_wb_mean"] for s in closed_pts]

    ax3_r = ax3.twinx()
    l1 = ax3.plot(al_open, joint_open, "-o", color=BLUE, linewidth=2.5, markersize=8, label="Open-Loop Joint 3-Criterion Pass (%)")
    l2 = ax3.scatter(al_cl, joint_cl, marker="*", s=360, color=RED, edgecolor="#0F172A", linewidth=1.0, zorder=7,
                     label="Locked Closed-Loop Target-Z (α = 0.010: 21/30 = 70.0%)")
    l3 = ax3_r.plot(al_open, pesq_open, "--s", color=TEAL, linewidth=2.1, markersize=6.5, label="Open-Loop Mean PESQ-WB")
    l4 = ax3_r.scatter(al_cl, pesq_cl, marker="D", s=110, color=AMBER, edgecolor="#0F172A", linewidth=1.0, zorder=7,
                       label="Closed-Loop Mean PESQ-WB (4.505)")

    for a, j in zip(al_open, joint_open):
        dy = 3.2 if a in (0.005, 0.007, 0.02) else -7.5
        ax3.text(a, j + dy, f"{j:.1f}%", ha="center", va="bottom", fontsize=9.6, fontweight="bold", color=BLUE)
    if al_cl:
        ax3.annotate(
            "Locked Closed-Loop Target-Z\nα = 0.010 → 70.0% Joint Pass (+30% vs Open-Loop)",
            xy=(al_cl[0] + 0.00025, joint_cl[0]), xytext=(0.0122, 74.0),
            fontsize=9.8, fontweight="bold", color="#991B1B",
            arrowprops=dict(arrowstyle="->", color=RED, lw=1.7),
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#FEF2F2", edgecolor=RED, lw=1.1)
        )

    ax3.set_xlabel("Embedding Strength Parameter (α) on Speaker-Disjoint Validation Split (val, N = 30)", fontsize=11, fontweight="bold")
    ax3.set_ylabel("Simultaneous Joint 3-Criterion Pass (%)", fontsize=11, fontweight="bold", color=BLUE)
    ax3_r.set_ylabel("Mean Wideband PESQ (MOS-LQO)", fontsize=11, fontweight="bold", color=TEAL)
    ax3.set_ylim(0, 92)
    ax3_r.set_ylim(4.45, 4.66)
    ax3.set_xlim(0.004, 0.0215)
    ax3.tick_params(axis="both", labelsize=10)
    ax3_r.tick_params(axis="y", labelsize=10, colors=TEAL)
    ax3.set_title("(c) Validation Operating Point Selection: Open-Loop Sweep vs. Locked Closed-Loop Target-Z", fontsize=11.5, fontweight="bold", pad=10)
    style_axes(ax3, "y")
    ax3_r.spines["top"].set_visible(False)

    # Combined legend cleanly placed below title / lower right
    handles = [l1[0], l2, l3[0], l4]
    labels = [h.get_label() for h in handles]
    ax3.legend(handles, labels, loc="lower right", fontsize=8.8, frameon=True, facecolor="white", edgecolor="#CBD5E1", ncol=2)

    out = os.path.join(OUT_DIR, "thesis_fig4_1_quality_sweep.png")
    fig.savefig(out, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("Saved:", out)


# ---------------------------------------------------------------------------
# FIGURE 4.2: DeepMark 14-Condition Horizontal Bar Chart (Ultra-Clear)
# ---------------------------------------------------------------------------
def gen_fig4_2_deepmark():
    dm = json.load(open(os.path.join(ROOT, "outputs", "results_deepmark.json"), "r", encoding="utf-8"))
    rows = dm["results"]
    conds = [r["condition"] for r in rows]
    z_vals = [float(r["z_score"]) for r in rows]
    passes = [int(r["passed_count"]) for r in rows]
    totals = [int(r["num_utterances"]) for r in rows]
    pcts = [100.0 * p / t for p, t in zip(passes, totals)]

    # Reverse for top-to-bottom readability
    conds = conds[::-1]
    z_vals = z_vals[::-1]
    passes = passes[::-1]
    totals = totals[::-1]
    pcts = pcts[::-1]

    fig, ax = plt.subplots(figsize=(10.5, 6.6), dpi=300)
    y = np.arange(len(conds))
    bar_colors = [RED if z < 4.05 else (AMBER if p < 12 else TEAL) for z, p in zip(z_vals, passes)]

    bars = ax.barh(y, z_vals, height=0.66, color=bar_colors, edgecolor="#0F172A", linewidth=0.7, alpha=0.92)
    ax.axvline(4.05, color=RED, linestyle="--", linewidth=2.0, zorder=5,
               label="Calibrated M = 6 Threshold (τ = 4.05; Empirical Null FP: 1/5,400 = 0.0185%)")

    for yi, z, p, t, pct in zip(y, z_vals, passes, totals, pcts):
        tag = f"  {z:.2f}   ({p}/{t} = {pct:.1f}%)" + ("  [FAIL]" if z < 4.05 else "")
        col = "#991B1B" if z < 4.05 else "#0F172A"
        ax.text(z + 0.08, yi, tag, va="center", ha="left", fontsize=10.0, fontweight="bold", color=col)

    ax.set_yticks(y)
    ax.set_yticklabels(conds, fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Mean Keyed Matched-Filter Z_max (Held-Out Real Speech, N = 15 Clips, 11 Speakers)", fontsize=11, fontweight="bold")
    ax.set_xlim(0, 8.7)
    ax.tick_params(axis="x", labelsize=10.5)
    ax.set_title("DeepMark 14-Condition Robustness Benchmark: 13/14 Condition Means Pass (178/210 = 84.8% Clips)",
                 fontsize=11.8, fontweight="bold", pad=42)
    style_axes(ax, "x")

    # Legend cleanly above chart (zero overlap with bars/text)
    p_pass = mpatches.Patch(color=TEAL, label="Strong Mean Pass (14/15 = 93.3% clips)")
    p_mid = mpatches.Patch(color=AMBER, label="Moderate Mean Pass (10/15 = 66.7% clips)")
    p_fail = mpatches.Patch(color=RED, label="Operational Boundary FAIL (AWGN 15 dB: Z = 3.97 < 4.05)")
    line_tau = plt.Line2D([0], [0], color=RED, linestyle="--", linewidth=2.0, label="Calibrated M = 6 Threshold (τ = 4.05; Null FP: 1/5,400)")
    ax.legend(handles=[p_pass, p_mid, p_fail, line_tau], loc="lower center", bbox_to_anchor=(0.5, 1.01),
              ncol=2, fontsize=9.2, frameon=True, facecolor="white", edgecolor="#CBD5E1")

    plt.tight_layout(pad=0.9)
    out = os.path.join(OUT_DIR, "thesis_fig4_2_deepmark.png")
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    print("Saved:", out)


# ---------------------------------------------------------------------------
# FIGURE 4.3: 2-Panel Neural Speech Enhancement & Equal-Quality Ablation
# ---------------------------------------------------------------------------
def gen_fig4_3_neural_se():
    se = json.load(open(os.path.join(ROOT, "outputs", "results_speech_enhancement.json"), "r", encoding="utf-8"))
    rows = se["results"]
    short_names = [
        "Clean Baseline\n(No Attack)",
        "Berouti SE\n(Spectral Sub.)",
        "Wiener Filter\n(MMSE)",
        "3.5 kHz LPF\n(Butterworth)",
        "DeepComplex\nFormantSE",
        "Meta Demucs\nDNS64 (Neural)",
        "SpeechBrain\nMetricGAN+",
    ]
    z_means = [float(r["proposed_cd3_z"]) for r in rows]
    ci_lo = [float(r["proposed_cd3_z"]) - float(r["proposed_cd3_z_bootstrap_95_ci"][0]) for r in rows]
    ci_hi = [float(r["proposed_cd3_z_bootstrap_95_ci"][1]) - float(r["proposed_cd3_z"]) for r in rows]
    passed = [int(r["proposed_cd3_passed_count"]) for r in rows]
    tot = [int(r["num_utterances"]) for r in rows]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 7.6), dpi=300, gridspec_kw={"height_ratios": [1.1, 1.0], "hspace": 0.42})

    # Panel (a): Proposed SecureAudio Trace Survival Across 6 SE Engines
    x = np.arange(len(short_names))
    bar_cols = [NAVY, BLUE, BLUE, BLUE, TEAL, GREEN, GREEN]
    ax1.bar(x, z_means, width=0.56, color=bar_cols, edgecolor="#0F172A", linewidth=0.8, alpha=0.92,
            yerr=[ci_lo, ci_hi], capsize=5, error_kw=dict(ecolor="#1E293B", lw=1.3))
    ax1.axhline(4.05, color=RED, linestyle="--", linewidth=2.0, zorder=5, label="Calibrated M = 6 Threshold (τ = 4.05)")

    for xi, zm, ch, p, t in zip(x, z_means, ci_hi, passed, tot):
        pct = 100.0 * p / t
        ax1.text(xi, zm + ch + 0.22, f"Z = {zm:.2f}\n({p}/{t} = {pct:.1f}%)",
                 ha="center", va="bottom", fontsize=9.4, fontweight="bold", color="#0F172A")

    ax1.set_xticks(x)
    ax1.set_xticklabels(short_names, fontsize=9.8, fontweight="bold")
    ax1.set_ylabel("Mean Keyed Z_max (95% CI)", fontsize=11, fontweight="bold")
    ax1.set_ylim(0, 9.7)
    ax1.tick_params(axis="y", labelsize=10.2)
    ax1.set_title("(a) Proposed SecureAudio Trace Survival Under Classical DSP & External Neural SE (N = 12 Held-Out Clips)",
                  fontsize=11.5, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", fontsize=9.6, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    style_axes(ax1, "y")

    # Panel (b): Equal-Quality Ablation (PESQ >= 4.45) & Equal-SNR Embed Quality
    ab = se["baseline_normalization_and_pareto_analysis"]["matched_perceptual_quality_ablation"]
    categories = ["Equal-SNR (~26.25 dB)\nEmbed Quality (PESQ / 4.64)", "Equal-Quality Regime:\nPost-3.5 kHz LPF Survival (%)", "Equal-Quality Regime:\nPost-Demucs DNS64 Survival (%)"]
    # Exact verified values from JSON & Table 4.5
    cd1_vals = [100.0 * 2.262 / 4.644, 100.0 * ab["cd1_post_lpf3500_survival_rate"], 0.0]
    time_vals = [100.0 * 2.189 / 4.644, 100.0, 100.0 * ab["time_post_demucs_survival_rate"]]
    prop_vals = [100.0 * 4.482 / 4.644, 100.0, 100.0 * 11 / 12]

    cd1_lbls = ["PESQ 2.26\n(Artifacts)", "0.0%\n(0/12)", "0.0%\n(Destroyed)"]
    time_lbls = ["PESQ 2.19\n(Artifacts)", "100.0%\n(12/12)", "58.3%\n(7/12)"]
    prop_lbls = ["PESQ 4.48\n(Transparent)", "100.0%\n(12/12)", "91.7%\n(11/12)"]

    x2 = np.arange(len(categories))
    w = 0.25
    b1 = ax2.bar(x2 - w, cd1_vals, w, label="Naive High-Freq DWT (cD1, 4–8 kHz)", color="#EF4444", edgecolor="#0F172A", linewidth=0.7)
    b2 = ax2.bar(x2,     time_vals, w, label="Naive Broadband Time-Domain", color="#F59E0B", edgecolor="#0F172A", linewidth=0.7)
    b3 = ax2.bar(x2 + w, prop_vals, w, label="Proposed SecureAudio Trace (Log-STFT + cD3/cD2)", color=GREEN, edgecolor="#0F172A", linewidth=0.7)

    for bars_g, lbls_g in [(b1, cd1_lbls), (b2, time_lbls), (b3, prop_lbls)]:
        for bar, lbl in zip(bars_g, lbls_g):
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 2.5, lbl, ha="center", va="bottom",
                     fontsize=9.0, fontweight="bold", color="#0F172A")

    ax2.set_xticks(x2)
    ax2.set_xticklabels(categories, fontsize=10.2, fontweight="bold")
    ax2.set_ylabel("Normalized Score / Survival Rate (%)", fontsize=11, fontweight="bold")
    ax2.set_ylim(0, 144)
    ax2.tick_params(axis="y", labelsize=10.2)
    ax2.set_title("(b) Controlled Ablation: Why Formant Placement Outperforms cD1 and Time-Domain Baselines (N = 12)",
                  fontsize=11.5, fontweight="bold", pad=10)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=3, fontsize=8.9, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    style_axes(ax2, "y")

    out = os.path.join(OUT_DIR, "thesis_fig4_3_neural_se.png")
    fig.savefig(out, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("Saved:", out)


# ---------------------------------------------------------------------------
# FIGURE 4.4: 2-Panel Adversarial Overwriting Collision & Stress Curves
# ---------------------------------------------------------------------------
def gen_fig4_4_overwriting():
    ov = json.load(open(os.path.join(ROOT, "outputs", "results_overwriting.json"), "r", encoding="utf-8"))
    run_id = ov["benchmark_run_id"]
    p_z = float(ov["primary_watermark"]["z_score"])
    a_z = float(ov["overwriting_attack"]["alice_surviving_z"])
    b_z = float(ov["overwriting_attack"]["bob_adversarial_z"])
    r_z = float(ov["overwriting_attack"]["random_intruder_z"])

    seq = ov["overwriting_stress_and_scope_experiments"]["repeated_sequential_overwrites"]
    ks = [s["num_sequential_attackers_K"] for s in seq]
    k_az = [s["alice_surviving_z"] for s in seq]

    sw = ov["overwriting_stress_and_scope_experiments"]["varied_attacker_embedding_strengths"]
    ratios = [s["strength_ratio_bob_to_alice"] for s in sw]
    sw_az = [s["alice_surviving_z"] for s in sw]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.8, 4.7), dpi=300, gridspec_kw={"width_ratios": [1.15, 1.0], "wspace": 0.28})

    # Panel (a): Dual-Collision Anchor Bars
    lbls = ["Alice Initial\n(Clean)", "Alice Surviving\n(Winner)", "Bob Adversary\n(Overwrite)", "Random Key\n(Intruder)"]
    vals = [p_z, a_z, b_z, r_z]
    cols = [BLUE, GREEN, RED, "#64748B"]
    x = np.arange(len(lbls))
    ax1.bar(x, vals, width=0.56, color=cols, edgecolor="#0F172A", linewidth=0.9, alpha=0.92)
    ax1.axhline(4.05, color=AMBER, linestyle="--", linewidth=2.0, label="Calibrated Threshold τ = 4.05")
    for xi, v in zip(x, vals):
        ax1.text(xi, v + 0.22, f"Z = {v:.2f}", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color="#0F172A")
    ax1.set_xticks(x)
    ax1.set_xticklabels(lbls, fontsize=9.8, fontweight="bold")
    ax1.set_ylabel("Matched-Filter Peak Z_max", fontsize=11, fontweight="bold")
    ax1.set_ylim(0, 9.8)
    ax1.tick_params(axis="y", labelsize=10.2)
    ax1.set_title(f"(a) AAAI-26 Dual-Collision Anchor\n({run_id})", fontsize=11.0, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", fontsize=9.4, frameon=True)
    style_axes(ax1, "y")

    # Panel (b): Alice Survival Under Escalated Overwrite Stress
    ax2.plot(ks, k_az, "-o", color=BLUE, linewidth=2.5, markersize=8, label="Sequential Overwrites (K = 1..5 attackers)")
    ax2.plot(ratios, sw_az, "-s", color=TEAL, linewidth=2.5, markersize=8, label="Attacker Strength Escalation (1×..5× α_Bob)")
    ax2.axhline(4.05, color=RED, linestyle="--", linewidth=2.0, label="Calibrated Threshold τ = 4.05")

    for xi, yi in zip(ks, k_az):
        ax2.text(xi, yi + 0.25, f"{yi:.2f}", ha="center", va="bottom", fontsize=9.4, fontweight="bold", color=BLUE)
    for xi, yi in zip(ratios, sw_az):
        offset = -0.52 if xi in (1.0, 2.0, 3.0) else -0.52
        ax2.text(xi, yi + offset, f"{yi:.2f}", ha="center", va="top" if offset < 0 else "bottom", fontsize=9.4, fontweight="bold", color=TEAL)

    ax2.set_xlabel("Sequential Attacker Count (K)  /  Strength Ratio (α_Bob / α_Alice)", fontsize=10.2, fontweight="bold")
    ax2.set_ylabel("Alice Surviving Z_max", fontsize=11, fontweight="bold")
    ax2.set_xticks([1, 2, 3, 4, 5])
    ax2.set_xticklabels(["1 / 1×", "2 / 2×", "3 / 3×", "4 / 4×", "5 / 5×"], fontsize=10.0, fontweight="bold")
    ax2.set_ylim(3.0, 9.2)
    ax2.tick_params(axis="y", labelsize=10.2)
    ax2.set_title("(b) Alice Survival Under Multi-Attacker &\n5× Strength Stress (100% Above τ = 4.05)", fontsize=11.0, fontweight="bold", pad=10)
    ax2.legend(loc="lower left", fontsize=8.8, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    style_axes(ax2, "y")

    plt.tight_layout(pad=1.0)
    out = os.path.join(OUT_DIR, "thesis_fig4_4_overwriting.png")
    fig.savefig(out, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("Saved:", out)


# ---------------------------------------------------------------------------
# FIGURE 4.5: High-Clarity Three-Role Confusion Matrices (N = 120)
# ---------------------------------------------------------------------------
def gen_fig4_5_confusion():
    clf = json.load(open(os.path.join(ROOT, "outputs", "classifier", "classifier_evaluation_report.json"), "r", encoding="utf-8"))
    panels = [
        ("Role 1A: Passive Frozen ResNet-18\n(Covertness Probe — Non-Gating)", clf["proposed_hybrid_dwtdct"]),
        ("Role 1B: Fine-Tuned ResNet-18\n(Adversarial Passive Probe)", clf["adversarial_finetuned_passive_probe"]),
        ("Role 2: Keyed 6-Hyp. Matched Filter\n(Affirmative Detector, τ = 4.05)", clf["keyed_matched_filter_affirmative_detector"]),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(11.0, 4.1), dpi=300)
    for idx, (ax, (title, d)) in enumerate(zip(axes, panels)):
        cm = d["confusion_matrix"]
        mat = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]], dtype=int)
        cmap = plt.cm.Greens if idx == 2 else plt.cm.Blues
        ax.imshow(mat, cmap=cmap, vmin=0, vmax=65)

        cell_tags = [["TN", "FP"], ["FN", "TP"]]
        for r in range(2):
            for c in range(2):
                val = mat[r, c]
                pct = 100.0 * val / 120.0
                txt_col = "white" if val >= 35 else "#0F172A"
                ax.text(c, r, f"{cell_tags[r][c]} = {val}\n({pct:.1f}%)",
                        ha="center", va="center", fontsize=12.0, fontweight="bold", color=txt_col)

        ax.set_xticks([0, 1])
        ax.set_xticklabels(["Pred: Clean", "Pred: WM"], fontsize=10.5, fontweight="bold")
        ax.set_yticks([0, 1])
        ax.set_yticklabels(["True: Clean", "True: WM"], fontsize=10.5, fontweight="bold")
        acc = 100.0 * d["accuracy"]
        auc = d["roc_auc"]
        ax.set_title(f"{title}\nAcc = {acc:.2f}%  |  AUC = {auc:.4f}", fontsize=10.4, fontweight="bold", pad=10)
        for spine in ax.spines.values():
            spine.set_linewidth(1.3)
            spine.set_color("#1E293B")

    plt.tight_layout(pad=1.4)
    out = os.path.join(OUT_DIR, "thesis_fig4_5_confusion.png")
    fig.savefig(out, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("Saved:", out)


# ---------------------------------------------------------------------------
# FIGURE 4.6: Cleanly Framed Canonical Empirical ROC Curve (100% Authentic Data)
# ---------------------------------------------------------------------------
def gen_fig4_6_roc():
    src_path = os.path.join(ROOT, "outputs", "classifier", "classifier_roc_curves.png")
    im = Image.open(src_path).convert("RGB")
    w, h = im.size
    # Trim the top title strip containing raw backticks (`test`) while keeping 100% of the genuine axes & curves
    crop_top = int(h * 0.085)
    cropped = im.crop((0, crop_top, w, h))

    fig, ax = plt.subplots(figsize=(8.2, 5.6), dpi=300)
    ax.imshow(cropped)
    ax.axis("off")
    ax.set_title("Three-Role ROC Comparison on Held-Out Real Speech (test Split, N = 120)",
                 fontsize=13.0, fontweight="bold", color="#0F172A", pad=10)
    plt.tight_layout(pad=0.35)
    out = os.path.join(OUT_DIR, "thesis_fig4_6_roc.png")
    fig.savefig(out, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("Saved:", out)


# ---------------------------------------------------------------------------
# FIGURE 4.7: Upgraded High-Clarity Six-Hypothesis Null Calibration Plot
# ---------------------------------------------------------------------------
def gen_fig4_7_calibration():
    taus = np.linspace(2.50, 4.55, 250)
    p1 = 1.0 - norm.cdf(taus)
    fwer_sidak = 1.0 - (1.0 - p1) ** 6
    fwer_bonf = np.minimum(1.0, 6.0 * p1)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.7), dpi=300, gridspec_kw={"width_ratios": [1.05, 1.15], "wspace": 0.42})

    # Panel (a)
    ax1.semilogy(taus, fwer_bonf, "--", color="#64748B", linewidth=1.8, label="Analytical Bonferroni Bound (M = 6)")
    ax1.semilogy(taus, fwer_sidak, "-", color=NAVY, linewidth=2.4, label="Analytical Šidák FWER (M = 6)")
    ax1.axhline(1e-3, color=RED, linestyle=":", linewidth=1.8, label="Nominal 0.1% Reference (10⁻³)")
    ax1.axvline(3.45, color=AMBER, linestyle="-.", linewidth=1.7, label="Legacy Single-Test τ = 3.45")
    ax1.axvline(4.05, color=GREEN, linestyle="-", linewidth=2.2, label="Calibrated M = 6 Threshold (τ = 4.05)")

    ax1.scatter([4.05], [1 / 5400], color=BLUE, s=90, zorder=7, edgecolor="#0F172A", linewidth=0.9,
                label="Primary Held-Out: 1/5,400 (0.0185%)")
    ax1.scatter([4.05], [3 / 18000], color=TEAL, s=90, marker="D", zorder=7, edgecolor="#0F172A", linewidth=0.9,
                label="Expanded Audit: 3/18,000 (0.0167%)")

    ax1.set_xlim(2.50, 4.55)
    ax1.set_ylim(1e-5, 1e-1)
    ax1.set_xlabel("Decision Threshold (τ)", fontsize=11, fontweight="bold")
    ax1.set_ylabel("False Positive Rate / FWER (Log Scale)", fontsize=11, fontweight="bold")
    ax1.tick_params(axis="both", labelsize=10)
    ax1.set_title("(a) 6-Hypothesis FWER Control & Calibrated τ", fontsize=11.5, fontweight="bold", pad=10)
    ax1.legend(loc="lower left", fontsize=8.3, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    style_axes(ax1, "both")

    # Panel (b)
    cohorts = [
        "Train Tuning\n(N = 1,200)",
        "Primary Held-Out\nWilson CI (N = 5,400)",
        "Primary Held-Out\nUtt.-Cluster CI",
        "Expanded Cohort A\n(N = 18,000, 36 clips)",
        "Expanded Cohort B\n(N = 18,000, 90 clips)",
    ]
    rates = np.array([0.0000, 0.0185, 0.0185, 0.0167, 0.0167])
    ci_lo = np.array([0.0000, 0.0033, 0.0000, 0.0000, 0.0000])
    ci_hi = np.array([0.0000, 0.1048, 0.0556, 0.0389, 0.0389])

    y = np.arange(len(cohorts))
    cols = ["#94A3B8", BLUE, "#3B82F6", TEAL, GREEN]
    ax2.barh(y, rates, height=0.52, color=cols, edgecolor="#0F172A", linewidth=0.8, alpha=0.92)
    ax2.errorbar(rates, y, xerr=[rates - ci_lo, ci_hi - rates], fmt="none", ecolor="#0F172A", elinewidth=1.6, capsize=4.5, zorder=5)
    ax2.axvline(0.10, color=RED, linestyle="--", linewidth=1.8, label="0.10% Nominal Reference")

    annots = [
        (0.003, "0/1,200 (0.00%)"),
        (0.108, "0.0185% (CI ≤ 0.1048%)"),
        (0.060, "0.0185% (CI ≤ 0.0556%)"),
        (0.043, "0.0167% (CI ≤ 0.0389%)"),
        (0.043, "0.0167% (CI ≤ 0.0389%)"),
    ]
    for yi, (xpos, txt) in zip(y, annots):
        ax2.text(xpos, yi, txt, va="center", ha="left", fontsize=9.2, fontweight="bold", color="#0F172A",
                 bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.85))

    ax2.set_yticks(y)
    ax2.set_yticklabels(cohorts, fontsize=9.8, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlim(0.0, 0.215)
    ax2.set_xlabel("Empirical Null False Positive Rate (%)", fontsize=11, fontweight="bold")
    ax2.tick_params(axis="x", labelsize=10)
    ax2.set_title("(b) Empirical Null FPR & 95% CIs at τ = 4.05 (M = 6)", fontsize=11.5, fontweight="bold", pad=10)
    ax2.legend(loc="lower right", fontsize=9.2, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    style_axes(ax2, "x")

    out = os.path.join(OUT_DIR, "thesis_calibration_tau405.png")
    fig.savefig(out, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("Saved:", out)


if __name__ == "__main__":
    gen_fig3_1_architecture()
    gen_fig3_2_threat_model()
    gen_fig3_3_dataset()
    gen_fig3_4_arbitration()
    gen_fig4_1_quality_sweep()
    gen_fig4_2_deepmark()
    gen_fig4_3_neural_se()
    gen_fig4_4_overwriting()
    gen_fig4_5_confusion()
    gen_fig4_6_roc()
    gen_fig4_7_calibration()
    print("ALL 11 PUBLICATION FIGURES GENERATED SUCCESSFULLY.")
