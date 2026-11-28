"""
H06 & H04 Three-Role Detection Separation & Covertness Audit
==============================================================
Strictly separates and evaluates three distinct system mechanisms across
speaker- and recording-disjoint real speech (`data/real_speech_manifest.csv`,
train=84, val=30, test=60):

  Role 1 — Passive Unkeyed AI Adversary Covertness Probe (ResNet-18 STFT):
    An attacker attempting unkeyed watermark presence detection without any key.
    Near-chance ROC-AUC (~0.50) indicates high perceptual/statistical stealth.
    Reports BOTH:
      (a) Frozen legacy checkpoint (`clean_best_watermark_model.pt`), AND
      (b) In-domain adversarially fine-tuned ResNet-18 probe trained ONLY on
          `train` split (`embed_hybrid`), model-selected on `val`, tested on `test`,
      (c) High-contrast Time-Domain baseline (`strength=0.075`) sanity reference.

  Role 2 — Affirmative Keyed Matched-Filter Detector (`watermark_engine`):
    Evaluated on the EXACT SAME 120 `test` clips (60 clean vs 60 Hybrid-watermarked)
    using calibrated M=6 threshold tau = 4.05.

  Role 3 — Cryptographic Provenance Arbiter Collision Resolution:
    Evaluated across dual-watermarked (Alice earliest + Bob adversarial overwrite)
    held-out `test` speech clips under isolated ephemeral PKI/DB provenance.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import soundfile as sf
import torch
import torch.nn as nn
import torchvision.models as models
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import authority_service as auth_svc
import crypto_provenance as cp
import watermark_engine as we

MANIFEST_PATH = ROOT_DIR / "data" / "real_speech_manifest.csv"
OUT_DIR = ROOT_DIR / "outputs" / "classifier"
JSON_PATH = OUT_DIR / "classifier_evaluation_report.json"
CM_PLOT_PATH = OUT_DIR / "classifier_confusion_matrices.png"
ROC_PLOT_PATH = OUT_DIR / "classifier_roc_curves.png"
CROP_SAMPLES = 32000  # 2.0 seconds @ 16 kHz


class ResearchWatermarkDetector(nn.Module):
    def __init__(self):
        super().__init__()
        self.resnet = models.resnet18(weights=None)
        self.resnet.conv1 = nn.Conv2d(2, 64, kernel_size=7, stride=2, padding=3, bias=False)
        self.features = nn.Sequential(*list(self.resnet.children())[:-2])
        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))
        self.fc = nn.Linear(512, 2)

    def forward(self, x):
        x = self.features(x)
        x = self.avgpool(x)
        x = torch.flatten(x, 1)
        return self.fc(x)


def get_stft_features(waveform_tensor: torch.Tensor) -> torch.Tensor:
    window = torch.hann_window(512, device=waveform_tensor.device)
    stft = torch.stft(waveform_tensor, n_fft=512, hop_length=256, window=window, return_complex=True)
    mag = torch.abs(stft).unsqueeze(1)
    phase = torch.angle(stft).unsqueeze(1)
    return torch.cat([mag, phase], dim=1)


def _crop_or_pad(x: np.ndarray, target_len: int = CROP_SAMPLES) -> np.ndarray:
    x = np.asarray(x, dtype=np.float32)
    if len(x) >= target_len:
        start = (len(x) - target_len) // 2
        return x[start : start + target_len].astype(np.float32)
    return np.pad(x, (0, target_len - len(x))).astype(np.float32)


def compute_classification_metrics(y_true: np.ndarray, probs: np.ndarray, preds: np.ndarray, label: str) -> Dict:
    cm = confusion_matrix(y_true, preds, labels=[0, 1])
    tn, fp, fn, tp = int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1])
    auc_v = float(roc_auc_score(y_true, probs)) if len(np.unique(y_true)) == 2 else None
    return {
        "dataset_label": label,
        "accuracy": float(accuracy_score(y_true, preds)),
        "precision": float(precision_score(y_true, preds, zero_division=0)),
        "recall": float(recall_score(y_true, preds, zero_division=0)),
        "specificity": float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0,
        "f1_score": float(f1_score(y_true, preds, zero_division=0)),
        "roc_auc": auc_v,
        "total_test_samples": int(len(y_true)),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }


def _build_split_pairs(sub_df: pd.DataFrame, embed_fn, key_prefix: str) -> Tuple[List[np.ndarray], np.ndarray, List[Dict]]:
    audios: List[np.ndarray] = []
    labels: List[int] = []
    meta: List[Dict] = []
    for idx, (_, row) in enumerate(sub_df.iterrows()):
        clean, sr = sf.read(str(ROOT_DIR / row["file_path"]), dtype="float32")
        assert sr == we.SR
        key = f"{key_prefix}_{idx:03d}_SecretKey_2026"
        wm = embed_fn(clean, key)
        audios.append(clean)
        labels.append(0)
        meta.append({"clip_id": row["clip_id"], "corpus": row["corpus"], "label": 0, "key": key})
        audios.append(wm)
        labels.append(1)
        meta.append({"clip_id": row["clip_id"], "corpus": row["corpus"], "label": 1, "key": key})
    return audios, np.asarray(labels, dtype=np.int64), meta


@torch.no_grad()
def _infer_cnn(model: ResearchWatermarkDetector, audios: List[np.ndarray], batch_size: int = 16) -> Tuple[np.ndarray, np.ndarray]:
    model.eval()
    probs_all, preds_all = [], []
    crops = np.stack([_crop_or_pad(a) for a in audios], axis=0)
    for i in range(0, len(crops), batch_size):
        tb = torch.from_numpy(crops[i : i + batch_size])
        feats = get_stft_features(tb)
        logits = model(feats)
        p = torch.softmax(logits, dim=1)[:, 1].cpu().numpy()
        pred = (p >= 0.5).astype(np.int64)
        probs_all.append(p)
        preds_all.append(pred)
    return np.concatenate(probs_all), np.concatenate(preds_all)


def _train_adversarial_probe(
    ckpt_path: Path,
    train_audios: List[np.ndarray],
    train_y: np.ndarray,
    val_audios: List[np.ndarray],
    val_y: np.ndarray,
) -> Tuple[ResearchWatermarkDetector, float]:
    torch.manual_seed(20261113)
    probe = ResearchWatermarkDetector()
    if ckpt_path.exists():
        probe.load_state_dict(torch.load(str(ckpt_path), map_location="cpu", weights_only=True))
    optimizer = torch.optim.AdamW(probe.parameters(), lr=2e-4, weight_decay=1e-4)
    criterion = nn.CrossEntropyLoss()

    tr_crops = torch.from_numpy(np.stack([_crop_or_pad(a) for a in train_audios], axis=0))
    tr_labels = torch.from_numpy(train_y).long()
    best_val_auc = -1.0
    best_state = {k: v.clone() for k, v in probe.state_dict().items()}

    rng = np.random.default_rng(99)
    n = len(tr_crops)
    for epoch in range(6):
        probe.train()
        perm = rng.permutation(n)
        for i in range(0, n, 16):
            idx = perm[i : i + 16]
            bx = tr_crops[idx]
            by = tr_labels[idx]
            optimizer.zero_grad()
            logits = probe(get_stft_features(bx))
            loss = criterion(logits, by)
            loss.backward()
            optimizer.step()
        val_p, _ = _infer_cnn(probe, val_audios)
        val_auc = float(roc_auc_score(val_y, val_p))
        if val_auc > best_val_auc:
            best_val_auc = val_auc
            best_state = {k: v.clone() for k, v in probe.state_dict().items()}

    probe.load_state_dict(best_state)
    return probe, best_val_auc


@contextlib.contextmanager
def _isolated_authority(tmp_dir: Path):
    orig = (
        auth_svc.AUTHORITY_DIR,
        auth_svc.AUDIT_LOG_PATH,
        auth_svc.CONSUMED_NONCES_PATH,
        auth_svc.REVOCATIONS_PATH,
        auth_svc.KEYSTORE_PATH,
        auth_svc.PUBLIC_KEY_PATH,
        auth_svc.DB_PATH,
        auth_svc._AUTHORITY_PRIVATE_KEY,
    )
    try:
        auth_svc.AUTHORITY_DIR = tmp_dir
        auth_svc.AUDIT_LOG_PATH = tmp_dir / "tsa_issuance_audit_log.jsonl"
        auth_svc.CONSUMED_NONCES_PATH = tmp_dir / "tsa_consumed_grant_nonces.jsonl"
        auth_svc.REVOCATIONS_PATH = tmp_dir / "tsa_revocations.jsonl"
        auth_svc.KEYSTORE_PATH = tmp_dir / "tsa_authority_private_key.pem"
        auth_svc.PUBLIC_KEY_PATH = tmp_dir / "tsa_authority_public_key.pem"
        auth_svc.DB_PATH = tmp_dir / "tsa_provenance.db"
        auth_svc.AuthorityTimestampService.provision_new_authority_key_for_testing()
        yield
    finally:
        (
            auth_svc.AUTHORITY_DIR,
            auth_svc.AUDIT_LOG_PATH,
            auth_svc.CONSUMED_NONCES_PATH,
            auth_svc.REVOCATIONS_PATH,
            auth_svc.KEYSTORE_PATH,
            auth_svc.PUBLIC_KEY_PATH,
            auth_svc.DB_PATH,
            auth_svc._AUTHORITY_PRIVATE_KEY,
        ) = orig


def _run_arbiter_benchmark(test_df: pd.DataFrame, tau: float) -> Dict:
    sample = test_df.groupby("corpus", sort=True).head(3)
    correct = 0
    total = 0
    with tempfile.TemporaryDirectory() as td:
        with _isolated_authority(Path(td)):
            for idx, (_, row) in enumerate(sample.iterrows()):
                clean, sr = sf.read(str(ROOT_DIR / row["file_path"]), dtype="float32")
                assert sr == we.SR
                alice_key = f"AliceRegKey_{idx:02d}_2026"
                bob_key = f"BobAtkKey_{idx:02d}_2026"
                wm_a, _ = we.embed_hybrid(clean, alice_key, strength=we.PARETO_DEFAULT_ALPHA)
                wm_ab, _ = we.embed_hybrid(wm_a, bob_key, strength=we.PARETO_DEFAULT_ALPHA)

                ah_a = cp.compute_audio_sha256(wm_a)
                ah_ab = cp.compute_audio_sha256(wm_ab)
                rec_a_dict = auth_svc.AuthorityTimestampService.issue_timestamp(
                    claimant_id="Alice",
                    asset_hash=ah_a,
                    event_type="ORIGINAL_WATERMARK_EMBED",
                )
                r_a = cp.GenesisProvenanceRecord.from_dict(rec_a_dict)
                time.sleep(0.02)
                rec_b_dict = auth_svc.AuthorityTimestampService.issue_timestamp(
                    claimant_id="Bob",
                    asset_hash=ah_ab,
                    event_type="OVERWRITE_ATTACK",
                    parent_asset_hash=ah_a,
                )
                r_b = cp.GenesisProvenanceRecord.from_dict(rec_b_dict)

                za = we.extract_hybrid(wm_ab, alice_key, threshold=tau)["z_max"]
                zb = we.extract_hybrid(wm_ab, bob_key, threshold=tau)["z_max"]
                verdict = cp.arbitrate_ownership_with_provenance(
                    z_a=za,
                    z_b=zb,
                    claimant_a_id="Alice",
                    claimant_b_id="Bob",
                    disputed_audio_sha256=ah_ab,
                    parent_audio_sha256=ah_a,
                    threshold=tau,
                    record_a=r_a,
                    record_b=r_b,
                    lineage_record_a=r_b,
                )
                total += 1
                if verdict.get("winner") == "Alice" and za >= tau:
                    correct += 1
    return {"total_collision_cases": total, "resolved_to_earliest_verified_owner": correct, "accuracy": float(correct / max(1, total))}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    tau = we.CALIBRATED_DETECTION_THRESHOLD

    df = pd.read_csv(str(MANIFEST_PATH))
    tr_df = df[df["split"] == "train"].copy()
    va_df = df[df["split"] == "val"].copy()
    te_df = df[df["split"] == "test"].copy()

    # Enforce strict speaker & source recording disjointness
    for a, b, nm in [(tr_df, va_df, "train/val"), (tr_df, te_df, "train/test"), (va_df, te_df, "val/test")]:
        assert set(a["speaker_id"]).isdisjoint(set(b["speaker_id"])), f"Speaker leakage in {nm}"
        assert set(a["source_recording_id"]).isdisjoint(set(b["source_recording_id"])), f"Recording leakage in {nm}"

    print("=" * 72)
    print("H06 & H04 THREE-ROLE EVALUATION (PASSIVE PROBE vs KEYED vs ARBITER)")
    print("=" * 72)
    print(f"Splits verified speaker/recording-disjoint: train={len(tr_df)}, val={len(va_df)}, test={len(te_df)}")

    embed_hyb = lambda x, k: we.embed_hybrid(x, k, strength=we.PARETO_DEFAULT_ALPHA)[0]
    embed_time_hi = lambda x, k: we.embed_time_domain(x, k, strength=0.075)

    print("[1/4] Building real-speech clean + watermarked test pairs (N=120 test, N=60 val, N=168 train)...")
    tr_audios, tr_y, _ = _build_split_pairs(tr_df, embed_hyb, "TR")
    va_audios, va_y, _ = _build_split_pairs(va_df, embed_hyb, "VA")
    te_audios, te_y, te_meta = _build_split_pairs(te_df, embed_hyb, "TE")
    tb_audios, tb_y, _ = _build_split_pairs(te_df, embed_time_hi, "TB")

    ckpt_path = ROOT_DIR / "clean_best_watermark_model.pt"
    if not ckpt_path.exists():
        raise FileNotFoundError(f"Expected ResNet-18 checkpoint missing: {ckpt_path}")

    print("[2/4] Role 1: Evaluating Passive Unkeyed ResNet-18 Covertness Probes...")
    legacy_probe = ResearchWatermarkDetector()
    legacy_probe.load_state_dict(torch.load(str(ckpt_path), map_location="cpu", weights_only=True))
    leg_probs, leg_preds = _infer_cnn(legacy_probe, te_audios)
    m_leg = compute_classification_metrics(te_y, leg_probs, leg_preds, "Passive_Frozen_ResNet18_vs_Hybrid")
    m_leg["role"] = "Passive_Unkeyed_Adversary_Covertness_Probe (Near 50% / AUC~0.50 = High Stealth)"

    tb_probs, tb_preds = _infer_cnn(legacy_probe, tb_audios)
    m_time = compute_classification_metrics(tb_y, tb_probs, tb_preds, "Passive_Frozen_ResNet18_vs_TimeDomain_0.075")
    m_time["role"] = "Passive_Unkeyed_Sniffer_vs_HighContrast_TimeDomain_Baseline"

    adv_probe, adv_val_auc = _train_adversarial_probe(ckpt_path, tr_audios, tr_y, va_audios, va_y)
    adv_probs, adv_preds = _infer_cnn(adv_probe, te_audios)
    m_adv = compute_classification_metrics(te_y, adv_probs, adv_preds, "Adversarial_FineTuned_ResNet18_vs_Hybrid")
    m_adv["val_early_stop_auc"] = float(adv_val_auc)
    m_adv["role"] = "In_Domain_FineTuned_Passive_Adversary (Trained strictly on train, ES on val)"

    # Corpus FP analysis for legacy probe
    fp_by_corpus: Dict[str, int] = {}
    for row_m, pr, yt in zip(te_meta, leg_preds, te_y):
        if yt == 0 and pr == 1:
            c = str(row_m["corpus"])
            fp_by_corpus[c] = fp_by_corpus.get(c, 0) + 1
    m_leg["false_positives_by_corpus"] = fp_by_corpus

    print("[3/4] Role 2: Evaluating Keyed Matched-Filter Affirmative Detector on EXACT SAME 120 test clips...")
    keyed_zs = np.array([we.extract_hybrid(aud, rm["key"], threshold=tau)["z_max"] for aud, rm in zip(te_audios, te_meta)], dtype=np.float64)
    keyed_preds = (keyed_zs >= tau).astype(np.int64)
    m_keyed = compute_classification_metrics(te_y, keyed_zs, keyed_preds, f"Keyed_Matched_Filter_M6_tau_{tau:.2f}")
    m_keyed["role"] = "Authorized_Affirmative_Ownership_Detector"
    m_keyed["calibrated_threshold"] = float(tau)
    m_keyed["mean_z_unwatermarked_clean"] = float(np.mean(keyed_zs[te_y == 0]))
    m_keyed["mean_z_watermarked"] = float(np.mean(keyed_zs[te_y == 1]))

    print("[4/4] Role 3: Evaluating Provenance Arbiter Collision Resolution on held-out real speech...")
    m_arbiter = _run_arbiter_benchmark(te_df, tau)

    # Console Summary
    print(f"  Passive Legacy ResNet-18 vs Hybrid : Acc={m_leg['accuracy']*100:.2f}%, AUC={m_leg['roc_auc']:.4f} (FP by corpus: {fp_by_corpus})")
    print(f"  Adversarial Fine-Tuned Probe vs Hyb: Acc={m_adv['accuracy']*100:.2f}%, AUC={m_adv['roc_auc']:.4f} (val AUC={adv_val_auc:.4f})")
    print(f"  Passive ResNet-18 vs Time (0.075)  : Acc={m_time['accuracy']*100:.2f}%, AUC={m_time['roc_auc']:.4f}")
    print(f"  Keyed Matched-Filter (Exact same X): Acc={m_keyed['accuracy']*100:.2f}%, TPR={m_keyed['recall']*100:.2f}%, FPR={(1-m_keyed['specificity'])*100:.2f}%, AUC={m_keyed['roc_auc']:.5f}")
    print(f"  Provenance Arbiter Collision Test  : {m_arbiter['resolved_to_earliest_verified_owner']}/{m_arbiter['total_collision_cases']} ({m_arbiter['accuracy']*100:.1f}%)")

    # Confusion Matrix Figure (3 panels side-by-side)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    panels = [
        ("Passive Legacy ResNet-18\n(Covertness Probe)", m_leg),
        ("Adversarial Fine-Tuned Probe\n(Trained on train Split)", m_adv),
        (f"Keyed Matched-Filter\n(Affirmative Detector, tau={tau:.2f})", m_keyed),
    ]
    for ax, (title, md) in zip(axes, panels):
        cm_d = md["confusion_matrix"]
        mat = np.array([[cm_d["tn"], cm_d["fp"]], [cm_d["fn"], cm_d["tp"]]])
        im = ax.imshow(mat, cmap="Blues", vmin=0, vmax=60)
        for r in range(2):
            for c in range(2):
                ax.text(c, r, str(mat[r, c]), ha="center", va="center", fontsize=13, fontweight="bold",
                        color="white" if mat[r, c] > 30 else "black")
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Pred Clean", "Pred WM"])
        ax.set_yticks([0, 1]); ax.set_yticklabels(["True Clean", "True WM"])
        ax.set_title(f"{title}\nAcc={md['accuracy']*100:.1f}%, AUC={md['roc_auc']:.3f}", fontsize=9.5)
    plt.tight_layout()
    plt.savefig(str(CM_PLOT_PATH), dpi=180)
    plt.close(fig)

    # ROC Curve Comparison
    fig, ax = plt.subplots(figsize=(7.5, 6))
    for label, yv, sc, col, ls in [
        (f"Keyed Matched Filter (AUC={m_keyed['roc_auc']:.4f})", te_y, keyed_zs, "#16a34a", "-"),
        (f"Passive Sniffer vs Time Baseline (AUC={m_time['roc_auc']:.4f})", tb_y, tb_probs, "#9333ea", "-."),
        (f"Adversarial Fine-Tuned Probe vs Hybrid (AUC={m_adv['roc_auc']:.4f})", te_y, adv_probs, "#f59e0b", "--"),
        (f"Passive Legacy Probe vs Hybrid (AUC={m_leg['roc_auc']:.4f})", te_y, leg_probs, "#2563eb", ":"),
    ]:
        f_r, t_r, _ = roc_curve(yv, sc)
        ax.plot(f_r, t_r, color=col, ls=ls, lw=2.2, label=label)
    ax.plot([0, 1], [0, 1], "k--", alpha=0.35, label="Random Chance (AUC=0.50)")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title(f"H06 Three-Role ROC Comparison on Held-Out Real Speech (`test`, N={len(te_y)})")
    ax.legend(fontsize=8.5, loc="lower right")
    ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(str(ROC_PLOT_PATH), dpi=180)
    plt.close(fig)

    elapsed = time.perf_counter() - t0
    report = {
        "benchmark": "H06_H04_Three_Role_Classifier_vs_Keyed_vs_Arbiter",
        "threat_model_scope": (
            "Strictly distinguishes unkeyed passive covertness probe (ResNet-18 STFT; near-chance confirms stealth), "
            "keyed matched-filter affirmative detection (Z >= 4.05), and cryptographic provenance collision arbitration."
        ),
        "splits": {
            "manifest_path": "data/real_speech_manifest.csv",
            "train_utterances": int(len(tr_df)),
            "val_utterances": int(len(va_df)),
            "test_utterances": int(len(te_df)),
            "speaker_disjoint_verified": True,
            "recording_disjoint_verified": True,
        },
        "proposed_hybrid_dwtdct": m_leg,
        "adversarial_finetuned_passive_probe": m_adv,
        "time_domain_baseline": m_time,
        "keyed_matched_filter_affirmative_detector": m_keyed,
        "arbiter_collision_resolution": m_arbiter,
        "artifacts": {
            "confusion_matrices_plot": str(CM_PLOT_PATH),
            "roc_curves_plot": str(ROC_PLOT_PATH),
        },
        "runtime_seconds": float(elapsed),
    }

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"\nSaved JSON: {JSON_PATH}")
    print(f"Saved plots: {CM_PLOT_PATH}, {ROC_PLOT_PATH}")
    print(f"Completed in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
