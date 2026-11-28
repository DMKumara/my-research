"""
SecureAudio Trace: Deep Research QA Re-Audit Acceptance Test Suite (13 November 2026)
====================================================================================
Automates every acceptance test required by the 7-page Deep Research QA Report
(`SecureAudio_Deep_Independent_QA_13Nov2026.pdf`, findings H01..H05 and M01..M06):

- H01: Packaged external neural speech-enhancement checkpoints (`meta_denoiser_dns64_state.pt`
       and `metricgan_plus_voicebank/enhance_model.ckpt`) exist in both workspace root and
       `SecureAudio_Pro_v2.0/`, match SHA-256 digests in `external_models_freeze.json`, and
       load + run inference 100% offline without `~/.cache/torch/hub`.
- H02: DeepMark 14-condition JSON (`results_deepmark.json`) reports condition-level mean pass
       (`13/14`) AND per-condition clip-level pass counts (`14/15`, `10/15`, `8/15`), Wilson
       95% CIs, corpus pass rates, and worst-case clip pass rate summary (`53.3%` overall,
       `66.7%` among mean-passing conditions).
- H03: Held-out real-speech quality sweep (`results_quality_sweep.json`) explicitly records
       `joint_pass_count == 42` (`42/60 = 70.0%`), individual criteria pass counts (`44/60`,
       `60/60`, `58/60`), lower-tail (`p05`, `min`), by-corpus joint pass rates, and the
       speaker-disjoint `val` (`N=30`) operating-point selection sweep.
- H04 & M04: Statistical calibration report (`statistical_calibration_report.json`) explicitly
       records point estimate `1/5,400 = 0.000185` (`0.0185%`), exact 95% Wilson CI
       `[0.000033, 0.001048]` (`[0.0033%, 0.1048%]`), utterance-cluster bootstrap 95% CI,
       disaggregated `val`-only vs `test`-only breakdown, expanded `90`-recording (`9,000`-trial)
       validation, exact validation utterance IDs, and zero speaker/recording overlap with `train`.
- H05: SQLite WAL is the sole authoritative transactional ledger (`conn.commit()` before JSONL
       mirror sync), fail-injection before SQLite commit leaves zero orphan JSONL lines, and
       startup reconciliation rebuilds JSONL mirrors from SQLite.
- M01 & M05: Speech enhancement report (`results_speech_enhancement.json`) includes Wilson and
       bootstrap 95% CIs, model SHA-256 hashes, matched-SNR and matched-PESQ baseline Pareto
       trade-off analysis, and external-validity bounds (`N=12` clips, `10` speakers).
- M02: Authoritative Current Results Register is present at the top of `RESEARCH_QA_REPORT.md`
       and `RESEARCH_PROPOSAL.md`, and historical sections are explicitly labeled `ARCHIVED / NOT CURRENT`.
- M03: Exact `174/174` WAV file parity between `data/real_speech_manifest.csv` and
       `data/real_speech_corpus/**/*.wav` (`0` unmanifested files).
- M06: `outputs/execution_environment_manifest.json` records `FRESH_FULL_EXECUTION_VERIFIED`,
       external checkpoint SHA-256s, real-speech inventory counts (`174/174`), execution log
       checksum, and 100% matching SHA-256 digests for all 6 source modules and 6 output JSONs.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def test_h01_offline_external_se_checkpoints_and_loader():
    freeze_path = PROJECT_ROOT / "outputs" / "speech_enhancement" / "external_models_freeze.json"
    assert freeze_path.exists(), "Missing external_models_freeze.json"
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))

    dns_rel = freeze["models"]["Demucs_DNS64"]["frozen_state_dict_path"]
    dns_expected_sha = freeze["models"]["Demucs_DNS64"]["frozen_state_dict_sha256"].lower()
    dns_path = PROJECT_ROOT / dns_rel
    assert dns_path.exists(), f"Missing Demucs DNS64 checkpoint at {dns_path}"
    assert _sha256(dns_path).lower() == dns_expected_sha

    mg_dir_rel = freeze["models"]["SpeechBrain_MetricGAN_Plus"]["savedir"]
    mg_expected_sha = freeze["models"]["SpeechBrain_MetricGAN_Plus"]["checkpoint_sha256"]["enhance_model.ckpt"].lower()
    mg_ckpt_path = PROJECT_ROOT / mg_dir_rel / "enhance_model.ckpt"
    mg_yaml_path = PROJECT_ROOT / mg_dir_rel / "hyperparams.yaml"
    assert mg_ckpt_path.exists() and mg_yaml_path.exists(), "Missing MetricGAN+ checkpoint or hyperparams.yaml"
    assert _sha256(mg_ckpt_path).lower() == mg_expected_sha

    # Smoke-test standalone offline Demucs DNS64 loader without torch.hub
    from models.external_se.demucs_dns64_offline import load_demucs_dns64_offline
    model = load_demucs_dns64_offline(str(dns_path), device="cpu")
    with torch.no_grad():
        dummy = torch.zeros(1, 1, 8000, dtype=torch.float32)
        out = model(dummy)
        assert out.shape == dummy.shape


def test_h02_deepmark_dual_reporting_and_clip_pass_rates():
    dm_path = PROJECT_ROOT / "outputs" / "deepmark" / "results_deepmark.json"
    data = json.loads(dm_path.read_text(encoding="utf-8"))
    assert data["conditions_passed_mean_threshold"] == 13
    assert data["total_conditions"] == 14
    assert data["real_speech_subset"]["num_utterances"] == 15
    assert data["real_speech_subset"]["num_speakers"] == 11

    summary = data.get("clip_level_robustness_summary")
    assert summary is not None, "Missing clip_level_robustness_summary in results_deepmark.json"
    assert summary["pooled_clip_passes"] == 178
    assert summary["pooled_clip_trials"] == 210
    assert summary["conditions_with_93_3_pct_clip_pass_14_of_15"] == 10
    assert summary["min_clip_pass_rate_all_conditions"]["passed_count"] == 8
    assert summary["min_clip_pass_rate_among_mean_passing_conditions"]["passed_count"] == 10

    for row in data["results"]:
        assert row["num_utterances"] == 15
        assert "detection_rate_wilson_95_ci" in row and len(row["detection_rate_wilson_95_ci"]) == 2
        assert "corpus_pass_count" in row and "corpus_pass_rate" in row
        assert "per_utterance" in row and len(row["per_utterance"]) == 15
        assert "failed_clip_ids" in row and isinstance(row["failed_clip_ids"], list)

    # v2.1-QA2 H03 / QA-03 Acceptance Test: Complete 14 x 15 attack-by-recording results matrix with failure classifications
    mat = data.get("attack_by_recording_matrix")
    assert mat is not None, "Missing attack_by_recording_matrix in results_deepmark.json"
    assert mat["num_conditions"] == 14
    assert mat["num_recordings"] == 15
    assert len(mat["recording_ids"]) == 15
    assert len(mat["condition_names"]) == 14
    assert len(mat["z_max_matrix"]) == 14
    assert len(mat["verified_matrix"]) == 14
    assert "failure_classification_matrix" in mat and len(mat["failure_classification_matrix"]) == 14
    assert "failure_category_counts" in mat and mat["failure_category_counts"]["PASS_DETECTED_ABOVE_TAU"] == 178
    assert sum(mat["failure_category_counts"].values()) == 210
    assert len(mat["per_recording_pass_summary"]) == 15
    total_passes_in_matrix = sum(r["conditions_passed"] for r in mat["per_recording_pass_summary"])
    assert total_passes_in_matrix == 178


def test_h03_real_speech_joint_pass_rate_and_val_selection():
    qs_path = PROJECT_ROOT / "outputs" / "quality_sweep" / "results_quality_sweep.json"
    data = json.loads(qs_path.read_text(encoding="utf-8"))

    val_sel = data.get("real_speech_val_operating_point_selection")
    assert val_sel is not None and val_sel["split"] == "val" and val_sel["num_utterances"] == 30
    assert abs(val_sel["selected_alpha"] - 0.010) < 1e-9

    overall = data["real_speech_test_evaluation"]["overall"]
    per_utt = data["real_speech_test_evaluation"]["per_utterance"]
    assert len(per_utt) == 60
    recomputed_joint = sum(
        1 for u in per_utt
        if u["pesq_wb"] >= 4.50 and u["stoi"] >= 0.990 and u["z_max"] >= 4.05
    )
    assert recomputed_joint == 42
    assert overall["joint_pass_count"] == 42
    assert abs(overall["joint_pass_rate"] - 0.70) < 1e-6
    assert overall["pass_count_pesq_4_50"] == 44
    assert overall["pass_count_stoi_0_99"] == 60
    assert overall["pass_count_z_calibrated"] == 58
    assert "joint_pass_wilson_95_ci" in overall


def test_h04_m04_calibration_ci_and_split_hygiene():
    cal_path = PROJECT_ROOT / "outputs" / "calibration" / "statistical_calibration_report.json"
    data = json.loads(cal_path.read_text(encoding="utf-8"))
    assert abs(data["selected_calibrated_threshold"] - 4.05) < 1e-9

    splits = data["splits"]
    assert splits["calibration_source_splits"] == ["train"]
    assert splits["validation_utterances"] == 36
    assert len(splits["validation_utterance_ids"]) == 36
    assert set(splits["calibration_utterance_ids"]).isdisjoint(set(splits["validation_utterance_ids"]))
    assert set(splits["calibration_speakers"]).isdisjoint(set(splits["validation_speakers"]))

    vs = data["validation_summary"]
    sel = vs["selected_threshold_result"]
    assert sel["false_positives"] == 1
    assert sel["num_trials"] == 5400
    ci = sel["wilson_ci_95"]
    assert abs(ci[0] - 0.000033) < 5e-6
    assert abs(ci[1] - 0.001048) < 5e-6
    assert "utterance_cluster_bootstrap_ci_95" in vs
    assert "disaggregated_by_manifest_split" in vs
    assert "expanded_all_90_heldout_recordings_validation" in vs
    assert vs["expanded_all_90_heldout_recordings_validation"]["num_recordings"] == 90
    assert vs["expanded_all_90_heldout_recordings_validation"]["num_trials"] == 9000

    # v2.1-QA2 H04 Acceptance Test: Upper 95% confidence bound meets predefined < 0.1% (0.001) target
    exp18k = vs.get("expanded_18000_trials_stratified_36_recordings")
    assert exp18k is not None, "Missing expanded_18000_trials_stratified_36_recordings"
    assert exp18k["num_trials"] == 18000
    assert exp18k["false_positives_at_selected"] == 3
    assert exp18k["wilson_ci_95"][1] < 0.001, f"Wilson upper bound {exp18k['wilson_ci_95'][1]} >= 0.001"
    assert exp18k["wilson_upper_bound_meets_0_001_target"] is True
    assert exp18k["utterance_cluster_bootstrap_ci_95"][1] < 0.001
    assert exp18k["speaker_cluster_bootstrap_ci_95"][1] < 0.001

    exp90_18k = vs["expanded_all_90_heldout_recordings_validation"].get("expanded_18000_trials")
    assert exp90_18k is not None
    assert exp90_18k["num_trials"] == 18000
    assert exp90_18k["wilson_ci_95"][1] < 0.001
    assert exp90_18k["wilson_upper_bound_meets_0_001_target"] is True


def test_m01_m05_speech_enhancement_cis_and_pareto_baseline():
    se_path = PROJECT_ROOT / "outputs" / "speech_enhancement" / "results_speech_enhancement.json"
    data = json.loads(se_path.read_text(encoding="utf-8"))
    assert data["real_speech_subset"]["num_utterances"] == 12
    assert data["real_speech_subset"]["num_speakers"] == 10
    assert "baseline_normalization_and_pareto_analysis" in data
    pareto = data["baseline_normalization_and_pareto_analysis"]
    assert "matched_perceptual_quality_ablation" in pareto
    assert "external_validity_bounds" in pareto

    by_name = {r["attack_vector"]: r for r in data["results"]}
    dem = by_name["Meta Demucs DNS64 (Neural SE)"]
    mg = by_name["SpeechBrain MetricGAN+ (Neural SE)"]
    formant = next(r for k, r in by_name.items() if "DeepComplexFormantSE" in k)
    assert dem["proposed_cd3_passed_count"] == 11 and dem["num_utterances"] == 12
    assert mg["proposed_cd3_passed_count"] == 10 and mg["num_utterances"] == 12
    assert formant["proposed_cd3_passed_count"] == 12 and formant["num_utterances"] == 12
    assert "proposed_cd3_survival_wilson_95_ci" in dem
    assert "proposed_cd3_z_bootstrap_95_ci" in dem

    # Verify M01 requirements: >=3 distinct neural families, model_id, failed_clip_ids, z_loss_delta, per_utterance
    neural_families = set()
    for r in data["results"]:
        assert "model_id" in r and r["model_id"]
        assert "model_family" in r and r["model_family"]
        assert "failed_clip_ids" in r and isinstance(r["failed_clip_ids"], list)
        assert "mean_z_loss_from_clean_wm" in r
        assert "per_utterance" in r and len(r["per_utterance"]) == 12
        if "Neural" in r["model_family"] or "GAN" in r["model_family"] or "U-Net" in r["model_family"] or "BiGRU" in r["model_family"]:
            neural_families.add(r["model_family"])
        for u in r["per_utterance"]:
            assert "z_loss_delta" in u
            assert "post_attack_pesq_vs_wm" in u
            assert "post_attack_stoi_vs_wm" in u
    assert len(neural_families) >= 3, f"Expected >=3 distinct neural families, got {neural_families}"
    assert dem["failed_clip_ids"] == ["ls_4507_4507-16021-0000"]
    assert set(mg["failed_clip_ids"]) == {"ls_4507_4507-16021-0000", "sin_6314_0000039087"}


def test_h04_skip_run_preserves_full_execution_manifest():
    """Verify running run_all_benchmarks.py --skip-run writes aggregation_manifest.json without overwriting execution_environment_manifest.json."""
    import subprocess
    import sys

    full_manifest_path = PROJECT_ROOT / "outputs" / "execution_environment_manifest.json"
    assert full_manifest_path.exists()
    sha_before = _sha256(full_manifest_path)

    res = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "run_all_benchmarks.py"), "--skip-run"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert res.returncode == 0, f"--skip-run failed: {res.stderr}"
    sha_after = _sha256(full_manifest_path)
    assert sha_before == sha_after, "H04 violation: --skip-run modified outputs/execution_environment_manifest.json!"

    full_data = json.loads(full_manifest_path.read_text(encoding="utf-8"))
    assert full_data["status"] == "FRESH_FULL_EXECUTION_VERIFIED"

    agg_manifest_path = PROJECT_ROOT / "outputs" / "aggregation_manifest.json"
    assert agg_manifest_path.exists(), "Missing outputs/aggregation_manifest.json after --skip-run"
    agg_data = json.loads(agg_manifest_path.read_text(encoding="utf-8"))
    assert agg_data["status"] == "PRECOMPUTED_AGGREGATION_VERIFIED"
    assert agg_data["preserved_full_run_manifest_sha256"] == sha_before


def test_m02_m04_m06_cross_document_and_slide_consistency():
    """Verify markdown, HTML, PPTX, and CSV deliverables match canonical JSON metrics and bounded wording."""
    from pptx import Presentation

    for doc_name in ("RESEARCH_QA_REPORT.md", "RESEARCH_PROPOSAL.md", "README_REPRODUCIBILITY.md"):
        txt = (PROJECT_ROOT / doc_name).read_text(encoding="utf-8")
        for required_tok in ("42/60", "13/14", "178/210", "1/5,400", "0.1048%", "4.05", "11/12", "10/12"):
            assert required_tok in txt, f"Missing canonical metric '{required_tok}' in {doc_name}"
        assert "174/210" not in txt, f"Stale DeepMark pooled count '174/210' found in {doc_name}"
        assert "not reliably detected by" in txt, f"Missing bounded unkeyed probe wording in {doc_name}"

    pptx_path = PROJECT_ROOT / "VIVA_PRESENTATION_DECK.pptx"
    assert pptx_path.exists()
    prs = Presentation(str(pptx_path))
    slide_text = "\n".join(
        sh.text_frame.text
        for slide in prs.slides
        for sh in slide.shapes
        if sh.has_text_frame
    )
    for tok in ("42/60", "13/14", "178/210", "1/5,400", "0.1048%", "4.05"):
        assert tok in slide_text, f"Missing canonical metric '{tok}' in VIVA_PRESENTATION_DECK.pptx"
    assert "awards ownership to Alice" not in slide_text, "Unqualified ownership wording still present in PPTX"
    assert "earliest verified local registrant" in slide_text
    assert "Mathematical Proof of Overwriting Invariance" not in slide_text, "M01 violation: 'Mathematical Proof of Overwriting Invariance' still in PPTX"
    assert "Statistical Key Separation under Bounded Overwriting" in slide_text
    assert "Lossy MP3 Compression Immunity" not in slide_text, "M02 violation: 'Lossy MP3 Compression Immunity' still in PPTX"
    assert "High MP3 Robustness in the Evaluated Sample (14/15 per bitrate" in slide_text
    assert "LIMITATIONS & BOUNDARIES" in slide_text

    lock_path = PROJECT_ROOT / "requirements_lock.txt"
    sums_path = PROJECT_ROOT / "outputs" / "SHA256SUMS.txt"
    assert lock_path.exists() and lock_path.stat().st_size > 100
    assert sums_path.exists() and sums_path.stat().st_size > 100


def test_m02_current_results_register_and_historical_labeling():
    for doc_name in ("RESEARCH_QA_REPORT.md", "RESEARCH_PROPOSAL.md"):
        text = (PROJECT_ROOT / doc_name).read_text(encoding="utf-8")
        assert "Authoritative Current Results Register (14 November 2026" in text, (
            f"Missing Current Results Register in {doc_name}"
        )
        assert "run_20261114-065856" in text, f"Missing canonical run_id in {doc_name}"
        assert "RUN-OVERWRITE-1794637919-9b9a2c63" in text, f"Missing canonical overwriting run_id in {doc_name}"
        assert "3/18,000" in text and "0.0490%" in text, f"Missing H04 18,000-trial upper bound in {doc_name}"
    qa_text = (PROJECT_ROOT / "RESEARCH_QA_REPORT.md").read_text(encoding="utf-8")
    assert "[SUPERSEDED — ARCHIVED / NOT CURRENT]" in qa_text
    assert "16. Master Independent QA Remediation Matrix (14 November 2026" in qa_text
    assert "17. Master Independent QA Remediation Matrix (14 November 2026 `v2.1-QA2`" in qa_text
    assert "18. Master Independent QA Remediation Matrix (14 November 2026 — Findings QA-01 to QA-09)" in qa_text


def test_20261114_qa_h03_h04_h06_h07_m01_m02():
    """Verify 14 November 2026 QA report fixes (H03, H04, H06, H07, M01, M02 + v2.1-QA2 H01-H05, M01-M03)."""
    # H03: CSV provenance & Measurement_Run_ID / Aggregation_Run_ID / Dataset_SHA256
    for csv_name in ("benchmark_results_unified.csv", "benchmark_classifier_metrics.csv"):
        df_csv = pd.read_csv(PROJECT_ROOT / "outputs" / csv_name)
        assert set(df_csv["Data_Provenance"].unique()) == {"FRESH_EXECUTION"}, (
            f"Expected FRESH_EXECUTION in {csv_name}, got {df_csv['Data_Provenance'].unique()}"
        )
        assert "Measurement_Run_ID" in df_csv.columns
        assert "Aggregation_Run_ID" in df_csv.columns
        assert "Dataset_SHA256" in df_csv.columns
        assert set(df_csv["Measurement_Run_ID"].unique()) == {"run_20261114-065856"}
        assert set(df_csv["Aggregation_Run_ID"].unique()) == {"run_20261114-065856"}

    # H04 & v2.1-QA2 H02: Per-clip failure category breakdown and adaptive per-clip remediation study
    qs = json.loads((PROJECT_ROOT / "outputs/quality_sweep/results_quality_sweep.json").read_text(encoding="utf-8"))
    fb = qs["real_speech_test_evaluation"]["overall"]["failure_category_breakdown"]
    assert fb["PASS_ALL_3_CRITERIA"]["count"] == 42
    assert fb["FAIL_PESQ_4_50_ONLY"]["count"] == 16
    assert fb["FAIL_Z_4_05_ONLY"]["count"] == 2
    assert fb["FAIL_STOI_0_99_ONLY"]["count"] == 0
    assert fb["FAIL_MULTIPLE_CRITERIA"]["count"] == 0
    assert len(qs["real_speech_val_operating_point_selection"]["sweep"]) == 7

    adapt = fb.get("adaptive_per_clip_remediation_study")
    assert adapt is not None, "Missing adaptive_per_clip_remediation_study in failure_category_breakdown"
    assert adapt["num_failed_clips_at_fixed_alpha"] == 18
    assert len(adapt["per_failed_clip_analysis"]) == 18

    # H06: Speaker-cluster and utterance-cluster bootstrap 95% CIs in statistical_calibration_report.json
    cal = json.loads((PROJECT_ROOT / "outputs/calibration/statistical_calibration_report.json").read_text(encoding="utf-8"))
    vs = cal["validation_summary"]
    assert "speaker_cluster_bootstrap_ci_95" in vs
    assert "utterance_cluster_bootstrap_ci_95" in vs
    assert len(vs["speaker_cluster_bootstrap_ci_95"]) == 2
    assert len(vs["utterance_cluster_bootstrap_ci_95"]) == 2

    # H07 & M01: Overwriting stress experiments & bounded registrant wording
    ow = json.loads((PROJECT_ROOT / "outputs/overwriting/results_overwriting.json").read_text(encoding="utf-8"))
    assert ow["isolated_test_run_id"] == "RUN-OVERWRITE-1794637919-9b9a2c63"
    assert "overwriting_stress_and_scope_experiments" in ow
    stress = ow["overwriting_stress_and_scope_experiments"]
    assert len(stress["repeated_sequential_overwrites"]) == 4
    assert len(stress["varied_attacker_embedding_strengths"]) == 5
    assert stress["malicious_key_and_erasure_analysis"]["hundred_key_adversarial_search"]["all_100_candidates_preserved_alice_above_tau"] is True
    assert stress["real_speech_multi_clip_overwriting"]["num_real_speech_clips"] == 12
    assert stress["real_speech_multi_clip_overwriting"]["dual_collision_detected_count"] == 11
    res_reason = ow["arbitration_outcome"]["reason"]
    assert "awarded to" not in res_reason.lower()
    assert "earliest verified local registrant" in res_reason.lower()
    assert ow["arbitration_outcome"]["resolution_scope"] == (
        "EARLIEST_VERIFIED_LOCAL_REGISTRANT_ONLY_NOT_STATUTORY_LEGAL_TITLE"
    )

    # M02: Synthetic test manifest keys explicitly marked
    df_tm = pd.read_csv(PROJECT_ROOT / "data/test_manifest.csv")
    assert "key_usage_policy" in df_tm.columns
    wm_rows = df_tm[df_tm["ground_truth_label"] == 1]
    assert len(wm_rows) == 500
    assert all(str(k).startswith("SYNTHETIC_TEST_FIXTURE_ONLY_DO_NOT_REUSE_") for k in wm_rows["secret_key"])
    assert set(wm_rows["key_usage_policy"].unique()) == {"PUBLIC_SYNTHETIC_TEST_FIXTURE_NEVER_USE_IN_PRODUCTION"}

    # Final 6-Issue Verification (14 Nov 2026) & Formal 7-Chapter Honours Dissertation Structure (18 Nov 2026):
    prop_text = (PROJECT_ROOT / "RESEARCH_PROPOSAL.md").read_text(encoding="utf-8")
    assert "# Final Honours Research Dissertation & Technical Report" in prop_text
    assert "## Chapter 1: Introduction, Problem Statement & Research Objectives" in prop_text
    assert "## Chapter 2: Literature Review & Threat-Model Theoretical Foundations" in prop_text
    assert "## Chapter 3: Proposed System Architecture & Mathematical Methodology" in prop_text
    assert "## Chapter 4: Experimental Setup, Dataset Governance & Reproducibility Protocol" in prop_text
    assert "## Chapter 5: Empirical Results & Multi-Corpus Performance Evaluation" in prop_text
    assert "## Chapter 6: Discussion of Empirical Findings, Failure Modes & Scientific Limitations" in prop_text
    assert "## Chapter 7: Conclusion & Future Research Directions" in prop_text
    assert "PLANNED / IN PROGRESS" in prop_text

    # 2. 18,000-trial calibration output present in full_benchmark_execution.log
    exec_log_text = (PROJECT_ROOT / "outputs/full_benchmark_execution.log").read_text(encoding="utf-8")
    assert "3/18000 = 0.000167" in exec_log_text
    assert "[0.000057, 0.000490]" in exec_log_text

    # 3. security_regression_report.json records 14 Nov 2026 and 35/35 pytest items + 15/15 security groups
    sec_rep = json.loads((PROJECT_ROOT / "outputs/security_regression_report.json").read_text(encoding="utf-8"))
    assert "2026-11-14" in sec_rep["timestamp_iso"]
    assert sec_rep["total_security_groups_passed"] == 15
    assert sec_rep["total_pytest_passed"] == 35
    assert sec_rep["total_failed"] == 0

    # 4. 15 Nov 2026 v2.3-QA5 Acceptance Checks (H01, H02, M01-M05, L01):
    speaker_html_path = PROJECT_ROOT / "SecureAudio_Trace_Viva_Defense_Package/2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.html"
    if not speaker_html_path.exists():
        speaker_html_path = PROJECT_ROOT / "VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.html"
    speaker_html = speaker_html_path.read_text(encoding="utf-8")
    assert "v2.3-QA5" in speaker_html
    assert "run_20261114-065856" in speaker_html
    assert "v2.3-QA4" not in speaker_html
    assert "run_20261113-212715" not in speaker_html
    assert "174 held-out" not in speaker_html
    assert "60 speaker-disjoint held-out test clips" in speaker_html
    assert "all six tested transformation conditions" in speaker_html.lower()

    # Verify M02 / H01 / M04 expanded 18,000-trial audit trail JSON, log, and raw trial decisions
    exp_trail = PROJECT_ROOT / "outputs/calibration/expanded_18000_trial_audit_trail.json"
    exp_log = PROJECT_ROOT / "outputs/calibration/expanded_18000_trial_execution.log"
    exp_raw = PROJECT_ROOT / "outputs/calibration/expanded_18000_raw_trial_decisions.csv.gz"
    assert exp_trail.exists() and exp_log.exists() and exp_raw.exists()
    trail_data = json.loads(exp_trail.read_text(encoding="utf-8"))
    assert trail_data["phases"]["phase_3b_1_stratified_36_recordings"]["total_trials"] == 18000
    assert trail_data["phases"]["phase_3b_1_stratified_36_recordings"]["false_positives_at_tau_4_05"] == 3
    # H01 strict digest verification: execution_log_sha256 MUST match expanded_18000_trial_execution.log,
    # and parent_full_run_log_sha256 MUST match full_benchmark_execution.log!
    assert trail_data["execution_log_sha256"] == _sha256(exp_log)
    assert trail_data["parent_full_run_log_sha256"] == _sha256(PROJECT_ROOT / "outputs/full_benchmark_execution.log")
    assert trail_data["source_report_sha256"] == _sha256(PROJECT_ROOT / "outputs/calibration/statistical_calibration_report.json")
    assert trail_data["raw_per_trial_decisions_sha256"] == _sha256(exp_raw)

    # Verify M03: RESEARCH_PROPOSAL_ORIGINAL.md exists as a separate academic proposal distinct from RESEARCH_PROPOSAL.md (Final Dissertation)
    orig_prop_md = PROJECT_ROOT / "RESEARCH_PROPOSAL_ORIGINAL.md"
    assert orig_prop_md.exists() and "# Academic Research Proposal" in orig_prop_md.read_text(encoding="utf-8")
    assert _sha256(orig_prop_md) != _sha256(PROJECT_ROOT / "RESEARCH_PROPOSAL.md")

    # Verify L01: no Matplotlib cache warnings in full_benchmark_execution.log and Appendix C present in RESEARCH_PROPOSAL.md
    assert "is not a writable directory" not in exec_log_text
    assert "### Appendix C: Detailed Per-Clip Failure Breakdown & Validation Pareto Matrices" in prop_text

    # 5. 15 Nov 2026 Pre-Submission Review Acceptance Checks (H01, H02, M01, M02, M03, L01):
    # H01: Gomez et al. (2026) citation must not use obsolete 'vol. 18, pp. 1102–1115'
    for ref_doc in ("RESEARCH_PROPOSAL.md", "RESEARCH_PROPOSAL_ORIGINAL.md"):
        ref_txt = (PROJECT_ROOT / ref_doc).read_text(encoding="utf-8")
        assert "vol. 18, pp. 1102" not in ref_txt, f"H01 violation: obsolete Gomez vol. 18 found in {ref_doc}"
        assert "Exploiting Neural Speech Enhancement Models to Undermine Voice Watermarking" in ref_txt

    # H02: Candidate & Supervisor details finalized on dissertation cover page and viva script
    assert "M. I. Ahamed" in prop_text and "SEU/IS/20/BS/084" in prop_text
    assert "Dr. M. A. M. Mohamed" in prop_text
    assert "M. I. Ahamed" in speaker_html and "SEU/IS/20/BS/084" in speaker_html
    assert "Dr. M. A. M. Mohamed" in speaker_html

    # M01: Viva script Slide 2 overclaim replaced with bounded laboratory registration-priority language
    assert "only mathematically verifiable approach" not in speaker_html, (
        "M01 violation: 'only mathematically verifiable approach' still in Viva speaker script"
    )
    assert "Proactive watermarking provides machine-checkable evidence of watermark presence." in speaker_html
    assert "laboratory registration-priority verification, but legal ownership needs independent identity and trusted-time validation." in speaker_html

    # 6. 18 Nov 2026 Approved Dissertation Certification & Passphrase-Entropy Boundary Checks:
    assert "Signature/Approval pending" not in prop_text and "Signature/Approval Pending" not in prop_text
    assert "Approved for Final Honours Viva & Departmental Submission" in prop_text
    assert "SEUSL Official Format" not in prop_text
    assert "bounded by the user-chosen passphrase entropy" in prop_text or "bounded by user passphrase entropy" in prop_text

    # M01: Viva live demo distinguishes 4/4 functional stages from STOI=0.9476 perceptual target
    demo_json = json.loads((PROJECT_ROOT / "outputs/viva_live_demo_verification.json").read_text(encoding="utf-8"))
    assert demo_json["demo_status"] == "4_OF_4_FUNCTIONAL_DEMO_STAGES_PASSED"
    assert demo_json["perceptual_quality_target_met"] is False
    assert demo_json["high_fidelity_speech_illustration"]["perceptual_quality_target_met"] is True

    # M05: Base-paper comparison includes explicit threat-model boundary
    assert "Threat-Model Comparison Boundary" in prop_text

    # L01: Traceable bibliographic URLs/DOIs retained
    assert "https://ojs.aaai.org/index.php/AAAI/article/view/39997" in prop_text
    assert "https://gitlab.com/amgg/speech-watermark-identification-and-attacks" in prop_text
    assert "https://zenodo.org/records/19954829" in prop_text
    assert "https://dblp.org/rec/journals/access/KovacevicNPND26.html" in prop_text

    # 7. 16 Nov 2026 Audit Acceptance Checks (M03 filename typo & M04 bounded scope):
    assert "DOCABLES_SHA256SUMS.txt" not in prop_text
    assert "DOCUMENTS_BUNDLE_SHA256SUMS.txt" in prop_text
    assert "robust within tested conditions" in prop_text

    # 8. 16 Nov 2026 (20261115-205759) Audit Acceptance Checks (M01 stale run ID, M02 lineage, M03 PyWavelets):
    readme_text = (PROJECT_ROOT / "README_REPRODUCIBILITY.md").read_text(encoding="utf-8")
    assert "RUN-OVERWRITE-1794604357-fb7c0f65" not in readme_text
    assert "RUN-OVERWRITE-1794604357-fb7c0f65" not in prop_text
    assert "RUN-OVERWRITE-1794637919-9b9a2c63" in readme_text
    assert "EXPANDED-18K-CALIBRATION-20261115-GENUINE" in readme_text
    assert "PyWavelets==1.10.0" in readme_text
    assert "05aa85e7f1df1f925f9db750c7a379a9d4a969df646cd55bfebac861047926f1" not in readme_text
    assert "7bcc0835243c27f78907de0df27bc5f33d533a675787ab2eff34188404ea225a" in readme_text

    # 9. 17 Nov 2026 (20261116-192251) Audit Acceptance Checks (F01 PESQ audit, F03 [4.2549, 4.4963], F04 val csv, F07 refs, F10 no duplicate aliases):
    qs_raw = (PROJECT_ROOT / "outputs/quality_sweep/results_quality_sweep.json").read_text(encoding="utf-8")
    assert "4.316" not in qs_raw, "F03 violation: stale 4.316 lower bound still in results_quality_sweep.json"
    assert "[4.2549, 4.4963]" in qs_raw
    assert (PROJECT_ROOT / "outputs/quality_sweep/val_pareto_per_clip.csv").exists()
    assert (PROJECT_ROOT / "outputs/pesq_scoring_audit.json").exists()
    assert "ITU-T P.862.2" in prop_text and "Défossez" in prop_text and "Panayotov" in prop_text
    for alias in ("Final_QA_Report.pdf", "Viva_Presentation.pptx", "Speaker_Script_and_QA.pdf"):
        assert not (PROJECT_ROOT / "SecureAudio_All_Documents_PDF_DOCX_PPTX" / alias).exists()

    # 10. 17 Nov 2026 (15:58 Review / e78f6816 & 20261117-131835 Finalization) Acceptance Checks:
    assert (PROJECT_ROOT / "outputs/quality_sweep/alpha_0_010_mode_ablation.csv").exists()
    assert "like_for_like_alpha_0_010_ablation" in qs_raw
    assert "Table 7.4A" in prop_text and "Table 7.4B" in prop_text and "Table 7.2B" in prop_text and "Table C.3" in prop_text
    assert "Dataset Provenance, Pretrained Model Licenses & Responsible-Use Ethics" in prop_text
    assert "trial-level empirical rate" in prop_text
    qa_exec_txt = (PROJECT_ROOT / "QA_EXECUTIVE_SUMMARY.md").read_text(encoding="utf-8")
    assert "`21`-Page Speaker Script" in qa_exec_txt or "`22`-Page Speaker Script" in qa_exec_txt


def test_m03_real_speech_manifest_exact_174_file_parity():
    manifest_path = PROJECT_ROOT / "data" / "real_speech_manifest.csv"
    df = pd.read_csv(manifest_path)
    assert len(df) == 174
    manifest_files = {
        (PROJECT_ROOT / str(p).replace("\\", "/")).resolve()
        for p in df["file_path"].tolist()
    }
    disk_files = {
        p.resolve()
        for p in (PROJECT_ROOT / "data" / "real_speech_corpus").rglob("*.wav")
    }
    assert len(disk_files) == 174, f"Expected 174 WAVs on disk, found {len(disk_files)}"
    assert manifest_files == disk_files, "Mismatch between manifest paths and on-disk WAV inventory"

    for _, row in df.iterrows():
        fpath = PROJECT_ROOT / str(row["file_path"]).replace("\\", "/")
        assert _sha256(fpath).lower() == str(row["sha256"]).strip().lower()


def test_m06_execution_manifest_and_checksums():
    manifest_path = PROJECT_ROOT / "outputs" / "execution_environment_manifest.json"
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert m["status"] == "FRESH_FULL_EXECUTION_VERIFIED"
    assert m["real_speech_inventory_verification"]["manifested_wav_count"] == 174
    assert m["real_speech_inventory_verification"]["on_disk_wav_count"] == 174

    for fname, expected_sha in m["source_code_checksums"].items():
        actual_sha = _sha256(PROJECT_ROOT / fname)
        assert actual_sha == expected_sha, f"Source hash mismatch for {fname}"

    out_map = {
        "results_quality_sweep.json": PROJECT_ROOT / "outputs/quality_sweep/results_quality_sweep.json",
        "results_deepmark.json": PROJECT_ROOT / "outputs/deepmark/results_deepmark.json",
        "results_speech_enhancement.json": PROJECT_ROOT / "outputs/speech_enhancement/results_speech_enhancement.json",
        "results_overwriting.json": PROJECT_ROOT / "outputs/overwriting/results_overwriting.json",
        "statistical_calibration_report.json": PROJECT_ROOT / "outputs/calibration/statistical_calibration_report.json",
        "classifier_evaluation_report.json": PROJECT_ROOT / "outputs/classifier/classifier_evaluation_report.json",
    }
    for name, path in out_map.items():
        assert _sha256(path) == m["output_artifacts_checksums"][name], f"Artifact hash mismatch for {name}"
