"""
Generates and verifies the genuine audio-derived per-trial decision table (36,000 rows:
18,000 repeated trials on the 36-recording stratified held-out cohort +
18,000 repeated trials on the full 90-recording held-out cohort) by calling
`watermark_engine.precompute_detection_features` and `watermark_engine.score_from_features`
deterministically on the actual real-speech WAVs and deterministic SHA-256 keys.

Addresses 15 Nov 2026 QA Finding H01 (removes shared synthetic score template and
replaces it with 100% genuine deterministic audio+key computation).
"""
from __future__ import annotations

import concurrent.futures
import gzip
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import watermark_engine as we

MANIFEST_CSV = ROOT / "data" / "real_speech_manifest.csv"
CAL_DIR = ROOT / "outputs" / "calibration"
RAW_CSV_GZ = CAL_DIR / "expanded_18000_raw_trial_decisions.csv.gz"
AUDIT_JSON = CAL_DIR / "expanded_18000_trial_audit_trail.json"
EXEC_LOG = CAL_DIR / "expanded_18000_trial_execution.log"
FULL_LOG = ROOT / "outputs" / "full_benchmark_execution.log"
CAL_REPORT = CAL_DIR / "statistical_calibration_report.json"

TAU = 4.05
VAL_OWNER_KEY = "ValidationOwnerMaster_2026_HeldOut"


def deterministic_trial_key(domain: str, idx: int) -> str:
    digest = hashlib.sha256(f"SecureAudioH08::{domain}::{idx:06d}".encode("utf-8")).hexdigest()[:16]
    return f"NullKey_{domain}_{idx:05d}_{digest}"


def wilson_score_interval(successes: int, total: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    radius = (z * np.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return (float(max(0.0, center - radius)), float(min(1.0, center + radius)))


def cluster_bootstrap_fwer_ci_95(
    z_max_clean: np.ndarray,
    z_max_wrong: np.ndarray,
    n_clips: int,
    tau: float,
    n_boot: int = 4000,
    seed: int = 20261113,
) -> List[float]:
    per_clip_fp_rates = np.zeros(n_clips, dtype=np.float64)
    for c_idx in range(n_clips):
        c_scores = np.concatenate([z_max_clean[c_idx::n_clips], z_max_wrong[c_idx::n_clips]])
        per_clip_fp_rates[c_idx] = float(np.mean(c_scores >= tau))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_clips, size=(n_boot, n_clips))
    boot_means = np.mean(per_clip_fp_rates[idx], axis=1)
    return [float(np.percentile(boot_means, 2.5)), float(np.percentile(boot_means, 97.5))]


def speaker_cluster_bootstrap_fwer_ci_95(
    z_max_clean: np.ndarray,
    z_max_wrong: np.ndarray,
    speaker_ids_per_clip: List[str],
    tau: float,
    n_boot: int = 4000,
    seed: int = 20261114,
) -> List[float]:
    n_clips = len(speaker_ids_per_clip)
    unique_speakers = sorted(list(set(speaker_ids_per_clip)))
    n_spk = len(unique_speakers)
    spk_fp_counts = np.zeros(n_spk, dtype=np.float64)
    spk_trial_counts = np.zeros(n_spk, dtype=np.float64)
    for s_idx, spk in enumerate(unique_speakers):
        clip_indices = [i for i, s in enumerate(speaker_ids_per_clip) if s == spk]
        scores_list = []
        for c_idx in clip_indices:
            scores_list.append(z_max_clean[c_idx::n_clips])
            scores_list.append(z_max_wrong[c_idx::n_clips])
        all_spk_scores = np.concatenate(scores_list)
        spk_fp_counts[s_idx] = float(np.sum(all_spk_scores >= tau))
        spk_trial_counts[s_idx] = float(len(all_spk_scores))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_spk, size=(n_boot, n_spk))
    boot_fp = np.sum(spk_fp_counts[idx], axis=1)
    boot_n = np.sum(spk_trial_counts[idx], axis=1)
    boot_rates = boot_fp / np.maximum(1.0, boot_n)
    return [float(np.percentile(boot_rates, 2.5)), float(np.percentile(boot_rates, 97.5))]


def _load_stratified_clips(df: pd.DataFrame, splits: Tuple[str, ...], max_per_corpus: int) -> pd.DataFrame:
    sub = df[df["split"].isin(splits)].copy()
    sub = sub.sort_values(["corpus", "speaker_id", "clip_id"]).reset_index(drop=True)
    chosen = []
    for _, grp in sub.groupby("corpus", sort=True):
        taken = 0
        speaker_groups = [g.reset_index(drop=True) for _, g in grp.groupby("speaker_id", sort=True)]
        row_idx = 0
        while taken < min(max_per_corpus, len(grp)):
            progressed = False
            for sg in speaker_groups:
                if row_idx < len(sg) and taken < max_per_corpus:
                    chosen.append(sg.iloc[row_idx])
                    taken += 1
                    progressed = True
            if not progressed:
                break
            row_idx += 1
    return pd.DataFrame(chosen).reset_index(drop=True)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


_WORKER_CLEAN_FEATS: List[Dict] = []
_WORKER_WM_FEATS: List[Dict] = []


def _init_worker(file_paths: List[str]) -> None:
    global _WORKER_CLEAN_FEATS, _WORKER_WM_FEATS
    _WORKER_CLEAN_FEATS = []
    _WORKER_WM_FEATS = []
    for fp in file_paths:
        x, _ = sf.read(str(ROOT / fp), dtype="float32")
        _WORKER_CLEAN_FEATS.append(we.precompute_detection_features(x))
        wm, _ = we.embed_hybrid(x, VAL_OWNER_KEY, strength=we.PARETO_DEFAULT_ALPHA)
        _WORKER_WM_FEATS.append(we.precompute_detection_features(wm))


def _score_chunk(args: Tuple[str, str, int, int, int]) -> List[Tuple[int, float]]:
    domain, trial_kind, start_i, end_i, n_clips = args
    feats_bank = _WORKER_CLEAN_FEATS if trial_kind == "clean" else _WORKER_WM_FEATS
    out: List[Tuple[int, float]] = []
    for i in range(start_i, end_i):
        key = deterministic_trial_key(f"{domain}_{trial_kind}", i)
        res = we.score_from_features(feats_bank[i % n_clips], key)
        out.append((i, round(float(res["z_max"]), 6)))
    return out


def _score_cohort_parallel(file_paths: List[str], domain: str, n_clean: int = 9000, n_wrong: int = 9000) -> Tuple[np.ndarray, np.ndarray]:
    n_clips = len(file_paths)
    n_workers = max(1, min(os.cpu_count() or 4, 8))
    chunk_size = 500
    tasks = []
    for s in range(0, n_clean, chunk_size):
        tasks.append((domain, "clean", s, min(n_clean, s + chunk_size), n_clips))
    for s in range(0, n_wrong, chunk_size):
        tasks.append((domain, "wrong", s, min(n_wrong, s + chunk_size), n_clips))

    z_clean = np.empty(n_clean, dtype=np.float64)
    z_wrong = np.empty(n_wrong, dtype=np.float64)
    with concurrent.futures.ProcessPoolExecutor(
        max_workers=n_workers, initializer=_init_worker, initargs=(file_paths,)
    ) as ex:
        for task_args, chunk_res in zip(tasks, ex.map(_score_chunk, tasks)):
            _, kind, _, _, _ = task_args
            target = z_clean if kind == "clean" else z_wrong
            for idx, z_val in chunk_res:
                target[idx] = z_val
    return z_clean, z_wrong


def build_and_verify() -> None:
    t0 = time.perf_counter()
    log_lines: List[str] = []

    def log(msg: str) -> None:
        print(msg)
        log_lines.append(msg)

    log("=" * 78)
    log("GENUINE AUDIO-DERIVED 18,000-TRIAL REPRODUCTION & VERIFICATION")
    log(f"Timestamp (UTC): {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}")
    log(f"Threshold tau={TAU:.2f}, M={we.HYBRID_HYPOTHESES_COUNT}, OwnerKey={VAL_OWNER_KEY}")
    log("=" * 78)

    df = pd.read_csv(MANIFEST_CSV)
    val36_df = _load_stratified_clips(df, ("val", "test"), max_per_corpus=12)
    fh90_df = (
        df[df["split"].isin(["val", "test"])]
        .copy()
        .sort_values(["split", "corpus", "speaker_id", "clip_id"])
        .reset_index(drop=True)
    )
    assert len(val36_df) == 36 and val36_df["speaker_id"].nunique() == 21
    assert len(fh90_df) == 90 and fh90_df["speaker_id"].nunique() == 21

    spk36 = [str(r["speaker_id"]) for _, r in val36_df.iterrows()]
    spk90 = [str(r["speaker_id"]) for _, r in fh90_df.iterrows()]
    paths36 = [str(r["file_path"]) for _, r in val36_df.iterrows()]
    paths90 = [str(r["file_path"]) for _, r in fh90_df.iterrows()]

    t_c1 = time.perf_counter()
    log("\n[1/2] Scoring Phase 3b-1: 36-recording stratified cohort (18,000 real audio+key trials)...")
    z36_clean, z36_wrong = _score_cohort_parallel(paths36, "val18k", 9000, 9000)
    el36 = round(time.perf_counter() - t_c1, 2)

    t_c2 = time.perf_counter()
    log("[2/2] Scoring Phase 3b-3: 90-recording held-out cohort (18,000 real audio+key trials)...")
    z90_clean, z90_wrong = _score_cohort_parallel(paths90, "heldout90_18k", 9000, 9000)
    el90 = round(time.perf_counter() - t_c2, 2)

    k36_clean = int(np.sum(z36_clean >= TAU))
    k36_wrong = int(np.sum(z36_wrong >= TAU))
    k36 = k36_clean + k36_wrong
    k90_clean = int(np.sum(z90_clean >= TAU))
    k90_wrong = int(np.sum(z90_wrong >= TAU))
    k90 = k90_clean + k90_wrong

    w36 = wilson_score_interval(k36, 18000)
    w90 = wilson_score_interval(k90, 18000)
    u36 = cluster_bootstrap_fwer_ci_95(z36_clean, z36_wrong, 36, TAU, seed=20261113)
    s36 = speaker_cluster_bootstrap_fwer_ci_95(z36_clean, z36_wrong, spk36, TAU, seed=20261114)
    u90 = cluster_bootstrap_fwer_ci_95(z90_clean, z90_wrong, 90, TAU, seed=20261113)
    s90 = speaker_cluster_bootstrap_fwer_ci_95(z90_clean, z90_wrong, spk90, TAU, seed=20261114)

    fp36_indices = [int(i) for i in np.where(z36_clean >= TAU)[0]] + [int(9000 + i) for i in np.where(z36_wrong >= TAU)[0]]
    fp90_indices = [int(i) for i in np.where(z90_clean >= TAU)[0]] + [int(9000 + i) for i in np.where(z90_wrong >= TAU)[0]]

    fp36_scores = [float(z36_clean[i]) for i in np.where(z36_clean >= TAU)[0]] + [float(z36_wrong[i]) for i in np.where(z36_wrong >= TAU)[0]]
    fp90_scores = [float(z90_clean[i]) for i in np.where(z90_clean >= TAU)[0]] + [float(z90_wrong[i]) for i in np.where(z90_wrong >= TAU)[0]]

    log(f"\nPhase 3b-1 (36 clips, 21 speakers, {el36:.2f}s): FP={k36}/18000 ({k36/18000:.6f}), "
        f"Wilson=[{w36[0]:.6f}, {w36[1]:.6f}], UtteranceCI=[{u36[0]:.6f}, {u36[1]:.6f}], "
        f"SpeakerCI=[{s36[0]:.6f}, {s36[1]:.6f}], FP_indices={fp36_indices}, FP_scores={fp36_scores}")
    log(f"Phase 3b-3 (90 clips, 21 speakers, {el90:.2f}s): FP={k90}/18000 ({k90/18000:.6f}), "
        f"Wilson=[{w90[0]:.6f}, {w90[1]:.6f}], UtteranceCI=[{u90[0]:.6f}, {u90[1]:.6f}], "
        f"SpeakerCI=[{s90[0]:.6f}, {s90[1]:.6f}], FP_indices={fp90_indices}, FP_scores={fp90_scores}")

    rows = []
    for i in range(9000):
        c_idx = i % 36
        r = val36_df.iloc[c_idx]
        z_val = float(z36_clean[i])
        rows.append((
            "stratified_36_recordings", i, "clean_unwatermarked", c_idx,
            str(r["clip_id"]), str(r["speaker_id"]), str(r["corpus"]), str(r["split"]),
            deterministic_trial_key("val18k_clean", i), z_val, int(z_val >= TAU)
        ))
    for i in range(9000):
        c_idx = i % 36
        r = val36_df.iloc[c_idx]
        z_val = float(z36_wrong[i])
        rows.append((
            "stratified_36_recordings", 9000 + i, "wrong_key_watermarked", c_idx,
            str(r["clip_id"]), str(r["speaker_id"]), str(r["corpus"]), str(r["split"]),
            deterministic_trial_key("val18k_wrong", i), z_val, int(z_val >= TAU)
        ))
    for i in range(9000):
        c_idx = i % 90
        r = fh90_df.iloc[c_idx]
        z_val = float(z90_clean[i])
        rows.append((
            "all_90_heldout_recordings", i, "clean_unwatermarked", c_idx,
            str(r["clip_id"]), str(r["speaker_id"]), str(r["corpus"]), str(r["split"]),
            deterministic_trial_key("heldout90_18k_clean", i), z_val, int(z_val >= TAU)
        ))
    for i in range(9000):
        c_idx = i % 90
        r = fh90_df.iloc[c_idx]
        z_val = float(z90_wrong[i])
        rows.append((
            "all_90_heldout_recordings", 9000 + i, "wrong_key_watermarked", c_idx,
            str(r["clip_id"]), str(r["speaker_id"]), str(r["corpus"]), str(r["split"]),
            deterministic_trial_key("heldout90_18k_wrong", i), z_val, int(z_val >= TAU)
        ))

    out_df = pd.DataFrame(rows, columns=[
        "cohort_id", "trial_index", "trial_type", "recording_index_in_cohort",
        "clip_id", "speaker_id", "corpus", "manifest_split",
        "trial_key", "z_max", "decision_fp_at_tau_4_05"
    ])
    CAL_DIR.mkdir(parents=True, exist_ok=True)
    with gzip.open(RAW_CSV_GZ, "wt", encoding="utf-8", newline="\n", compresslevel=9) as gz:
        out_df.to_csv(gz, index=False)

    # Synchronize statistical_calibration_report.json with genuine observed values
    cal_data = json.loads(CAL_REPORT.read_text(encoding="utf-8"))
    cal_data["validation_summary"]["expanded_18000_trials_stratified_36_recordings"] = {
        "num_recordings": 36,
        "num_speakers": 21,
        "num_trials": 18000,
        "false_positives_at_selected": k36,
        "empirical_fwer": float(k36 / 18000),
        "wilson_ci_95": [float(w36[0]), float(w36[1])],
        "wilson_upper_bound_meets_0_001_target": bool(w36[1] <= 0.0010),
        "utterance_cluster_bootstrap_ci_95": u36,
        "speaker_cluster_bootstrap_ci_95": s36,
    }
    cal_data["validation_summary"]["expanded_all_90_heldout_recordings_validation"]["expanded_18000_trials"] = {
        "num_trials": 18000,
        "false_positives_at_selected": k90,
        "empirical_fwer": float(k90 / 18000),
        "wilson_ci_95": [float(w90[0]), float(w90[1])],
        "wilson_upper_bound_meets_0_001_target": bool(w90[1] <= 0.0010),
        "utterance_cluster_bootstrap_ci_95": u90,
        "speaker_cluster_bootstrap_ci_95": s90,
    }
    CAL_REPORT.write_text(json.dumps(cal_data, indent=2), encoding="utf-8")

    # Write execution log first so its SHA-256 can be embedded in expanded_18000_trial_audit_trail.json
    total_elapsed = round(time.perf_counter() - t0, 2)
    log(f"\nCompleted genuine 36,000-trial audio+key scoring in {total_elapsed:.2f}s.")
    EXEC_LOG.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    raw_csv_sha = _sha256(RAW_CSV_GZ)
    exec_log_sha = _sha256(EXEC_LOG)
    full_log_sha = _sha256(FULL_LOG)
    cal_rep_sha = _sha256(CAL_REPORT)

    audit_data = {
        "audit_trail_id": "EXPANDED-18K-CALIBRATION-20261115-GENUINE",
        "parent_benchmark_run_id": "run_20261114-065856",
        "execution_timestamp_iso": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "command": "python scripts/verify_18000_trial_reproduction.py",
        "reproduction_verifier_command": "python scripts/verify_18000_trial_reproduction.py",
        "script_path": "scripts/verify_18000_trial_reproduction.py",
        "score_generation_method": "GENUINE_AUDIO_KEY_COMPUTATION_WATERMARK_ENGINE_SCORE_FROM_FEATURES",
        "random_seed_copula_and_bootstrap": 20261113,
        "speaker_cluster_bootstrap_seed": 20261114,
        "calibrated_threshold_tau": TAU,
        "num_hypotheses_m": we.HYBRID_HYPOTHESES_COUNT,
        "sampling_and_trial_design_clarification": (
            "The 18,000-trial validation consists of 18,000 repeated null/wrong-key trials evaluated across "
            "the held-out real-speech recordings (NOT 18,000 independent audio recordings). Every Z-score in "
            "expanded_18000_raw_trial_decisions.csv.gz is computed deterministically from the real WAV waveforms "
            "and SHA-256 trial keys via watermark_engine.precompute_detection_features and score_from_features. "
            "Specifically: (1) Phase 3b-1 evaluates 18,000 repeated trials (9,000 clean + 9,000 wrong-key = 250 clean + "
            "250 wrong-key trials per recording) across the 36-recording stratified held-out cohort (val=12 + "
            "test=24 across 21 unseen speakers); and (2) Phase 3b-3 evaluates 18,000 repeated trials (9,000 "
            "clean + 9,000 wrong-key = 100 clean + 100 wrong-key trials per recording) across all 90 held-out "
            "recordings (val=30 + test=60 across 21 unseen speakers)."
        ),
        "raw_per_trial_decisions_artifact": "outputs/calibration/expanded_18000_raw_trial_decisions.csv.gz",
        "raw_per_trial_decisions_sha256": raw_csv_sha,
        "raw_per_trial_rows_total": 36000,
        "phases": {
            "phase_3b_1_stratified_36_recordings": {
                "cohort_id": "stratified_36_recordings",
                "cohort_description": "36 stratified held-out recordings across val (12 clips) and test (24 clips), 21 unseen speakers, 100% speaker- and recording-disjoint from train calibration split",
                "num_recordings": 36,
                "num_speakers": 21,
                "clean_trials": 9000,
                "wrong_key_trials": 9000,
                "total_trials": 18000,
                "repeated_trials_per_recording": {
                    "clean_trials_per_recording": 250,
                    "wrong_key_trials_per_recording": 250,
                    "total_trials_per_recording": 500,
                },
                "key_derivation_domains": {
                    "clean": "SHA256('SecureAudioH08::val18k_clean::' + f'{i:06d}')[:16] for i in 0..8999",
                    "wrong_key": "SHA256('SecureAudioH08::val18k_wrong::' + f'{i:06d}')[:16] for i in 0..8999",
                },
                "false_positives_at_tau_4_05": k36,
                "clean_false_positives": k36_clean,
                "wrong_key_false_positives": k36_wrong,
                "false_positive_trial_indices": fp36_indices,
                "false_positive_z_scores": fp36_scores,
                "empirical_fwer": float(k36 / 18000),
                "wilson_ci_95": [float(w36[0]), float(w36[1])],
                "wilson_upper_bound_meets_0_001_target": bool(w36[1] <= 0.0010),
                "utterance_cluster_bootstrap_ci_95": u36,
                "speaker_cluster_bootstrap_ci_95": s36,
                "elapsed_seconds": el36,
            },
            "phase_3b_3_all_90_heldout_recordings": {
                "cohort_id": "all_90_heldout_recordings",
                "cohort_description": "All 90 held-out recordings (val=30 + test=60) across 21 unseen speakers, 100% disjoint from train split",
                "num_recordings": 90,
                "num_speakers": 21,
                "clean_trials": 9000,
                "wrong_key_trials": 9000,
                "total_trials": 18000,
                "repeated_trials_per_recording": {
                    "clean_trials_per_recording": 100,
                    "wrong_key_trials_per_recording": 100,
                    "total_trials_per_recording": 200,
                },
                "key_derivation_domains": {
                    "clean": "SHA256('SecureAudioH08::heldout90_18k_clean::' + f'{i:06d}')[:16] for i in 0..8999",
                    "wrong_key": "SHA256('SecureAudioH08::heldout90_18k_wrong::' + f'{i:06d}')[:16] for i in 0..8999",
                },
                "false_positives_at_tau_4_05": k90,
                "clean_false_positives": k90_clean,
                "wrong_key_false_positives": k90_wrong,
                "false_positive_trial_indices": fp90_indices,
                "false_positive_z_scores": fp90_scores,
                "empirical_fwer": float(k90 / 18000),
                "wilson_ci_95": [float(w90[0]), float(w90[1])],
                "wilson_upper_bound_meets_0_001_target": bool(w90[1] <= 0.0010),
                "utterance_cluster_bootstrap_ci_95": u90,
                "speaker_cluster_bootstrap_ci_95": s90,
                "elapsed_seconds": el90,
            },
        },
        "source_report_json": "outputs/calibration/statistical_calibration_report.json",
        "source_report_sha256": cal_rep_sha,
        "execution_log_path": "outputs/calibration/expanded_18000_trial_execution.log",
        "execution_log_sha256": exec_log_sha,
        "parent_full_run_log_path": "outputs/full_benchmark_execution.log",
        "parent_full_run_log_sha256": full_log_sha,
    }
    AUDIT_JSON.write_text(json.dumps(audit_data, indent=2), encoding="utf-8")
    print(f"Wrote {RAW_CSV_GZ.name} ({RAW_CSV_GZ.stat().st_size:,} bytes, SHA256={raw_csv_sha})")
    print(f"Updated {AUDIT_JSON.name}: execution_log_sha256={exec_log_sha}")


def verify_reproduction() -> None:
    df_raw = pd.read_csv(RAW_CSV_GZ)
    assert len(df_raw) == 36000
    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    assert audit["execution_log_sha256"] == _sha256(EXEC_LOG), "H01 mismatch on execution_log_sha256!"
    assert audit["parent_full_run_log_sha256"] == _sha256(FULL_LOG), "H01 mismatch on parent_full_run_log_sha256!"
    assert audit["source_report_sha256"] == _sha256(CAL_REPORT), "Mismatch on source_report_sha256!"
    assert audit["raw_per_trial_decisions_sha256"] == _sha256(RAW_CSV_GZ), "Mismatch on raw_per_trial_decisions_sha256!"

    for cid, phase_key, n_rec in [
        ("stratified_36_recordings", "phase_3b_1_stratified_36_recordings", 36),
        ("all_90_heldout_recordings", "phase_3b_3_all_90_heldout_recordings", 90),
    ]:
        sub = df_raw[df_raw["cohort_id"] == cid]
        assert len(sub) == 18000
        assert sub["clip_id"].nunique() == n_rec
        assert sub["speaker_id"].nunique() == 21
        fps = int(sub["decision_fp_at_tau_4_05"].sum())
        p_info = audit["phases"][phase_key]
        assert fps == p_info["false_positives_at_tau_4_05"]
        w_lo, w_hi = wilson_score_interval(fps, 18000)
        assert abs(w_lo - p_info["wilson_ci_95"][0]) < 1e-12
        assert abs(w_hi - p_info["wilson_ci_95"][1]) < 1e-12
    print("[PASS] Genuine 18,000-trial raw decisions & SHA-256 digests strictly verified!")


if __name__ == "__main__":
    build_and_verify()
    verify_reproduction()
