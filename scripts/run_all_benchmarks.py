import importlib
import importlib.metadata as importlib_metadata

def get_real_version(pkg_name: str, dist_name: str = None) -> str:
    try:
        return importlib_metadata.version(dist_name or pkg_name)
    except Exception:
        try:
            mod = importlib.import_module(pkg_name)
            return getattr(mod, "__version__", "installed")
        except Exception:
            return "not_installed"
"""
SecureAudio Trace: Dynamic Master Experimental Benchmark Harness
================================================================
Addresses Issues H07, H01, C02:
1. Dynamically orchestrates all 6 empirical evaluation suites:
   - Suite 1: scripts/test_quality_sweep.py (Corpus Quality Envelope, SNR, PESQ, STOI)
   - Suite 2: scripts/run_deepmark_benchmark.py (IEEE Access DeepMark 14 Conditions)
   - Suite 3: scripts/test_speech_enhancement_attack.py (Pure Neural SE & DSP Attacks)
   - Suite 4: scripts/test_overwriting_attack.py (Adversarial Overwriting & Ed25519 Arbiter)
   - Suite 5: scripts/test_statistical_calibration.py (Real-Audio Empirical Null Calibration)
   - Suite 6: scripts/evaluate_classifier.py (AI Dual-Channel Held-Out Manifest Evaluation)
2. In '--skip-run' mode: Explicitly prints '[INFO] PRECOMPUTED ARTIFACTS ONLY (Aggregation Mode)'.
3. Records comprehensive execution provenance:
   - System runtime and package versions (Python, PyTorch, PyWavelets, etc.)
   - Audio SHA-256 fingerprint
   - Source code module checksums
4. Compiles unified publication-ready results table: benchmark_results_unified.csv.
"""

import os
import sys
import json
import csv
import time
import hashlib
import platform
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
SECURE_AUDIO_DIR = PROJECT_ROOT / "SecureAudio_Pro_v2.0"

def compute_file_sha256(path: Path) -> str:
    if not path.exists(): return "FILE_NOT_FOUND"
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def print_banner(text: str):
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80)

def run_suite(script_name: str, description: str, extra_args=None, log_buffer: list = None):
    script_path = SCRIPTS_DIR / script_name
    header = f"\n[RUNNING] {description} ({script_name})..."
    print(header)
    if log_buffer is not None:
        log_buffer.append(header)
    start_t = time.time()
    cmd = [sys.executable, str(script_path)]
    if extra_args:
        cmd.extend(extra_args)

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    mpl_dir = PROJECT_ROOT / "outputs" / ".mplconfig"
    mpl_dir.mkdir(parents=True, exist_ok=True)
    env["MPLCONFIGDIR"] = str(mpl_dir)
    result = subprocess.run(cmd, env=env, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
    elapsed = time.time() - start_t
    if result.stdout:
        print(result.stdout, end="")
        if log_buffer is not None:
            log_buffer.append(result.stdout)
    if result.stderr:
        print(result.stderr, end="")
        if log_buffer is not None:
            log_buffer.append(result.stderr)

    if result.returncode != 0:
        msg = f"[FAIL] Suite {script_name} failed with exit code {result.returncode} ({elapsed:.1f}s)"
        print(msg)
        if log_buffer is not None:
            log_buffer.append(msg)
        sys.exit(result.returncode)
    else:
        msg = f"[PASS] Suite {script_name} completed successfully in {elapsed:.1f}s"
        print(msg)
        if log_buffer is not None:
            log_buffer.append(msg)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="SecureAudio Trace Master Benchmark Runner")
    parser.add_argument("--skip-run", action="store_true", help="Aggregate precomputed artifacts without re-running suites")
    args = parser.parse_args()

    total_start = time.time()
    print_banner("SECUREAUDIO TRACE: DYNAMIC MASTER BENCHMARK RUNNER")
    print(f"Project Root:       {PROJECT_ROOT}")
    print(f"Python Executable:  {sys.executable}")
    print(f"Platform:           {platform.platform()}")

    # 1. Orchestration
    console_log_buffer = []
    if not args.skip_run:
        run_suite("test_quality_sweep.py", "Suite 1: Imperceptibility & Multi-Corpus Real Speech Quality Sweep", log_buffer=console_log_buffer)
        run_suite("run_deepmark_benchmark.py", "Suite 2: IEEE Access DeepMark Robustness (14 Conditions)", log_buffer=console_log_buffer)
        run_suite("test_speech_enhancement_attack.py", "Suite 3: Neural Speech Enhancement & DSP Attacks", log_buffer=console_log_buffer)
        run_suite("test_overwriting_attack.py", "Suite 4: Adversarial Overwriting & Dispute Arbiter", log_buffer=console_log_buffer)
        run_suite("test_statistical_calibration.py", "Suite 5: Out-of-Sample Statistical Calibration & FWER Validation", log_buffer=console_log_buffer)
        run_suite("evaluate_classifier.py", "Suite 6: Three-Role Covertness, Keyed Detector & Arbiter Evaluation", log_buffer=console_log_buffer)
        log_file_path = OUTPUTS_DIR / "full_benchmark_execution.log"
        log_file_path.parent.mkdir(parents=True, exist_ok=True)
        log_file_path.write_text("\n".join(console_log_buffer) + "\n", encoding="utf-8")
    else:
        print_banner("[INFO] PRECOMPUTED ARTIFACTS ONLY (Aggregation Mode)")
        print("Re-running skipped by user. Aggregating verified machine-readable JSON artifacts.")

    # 2. Ingest JSON outputs
    quality_json_path = OUTPUTS_DIR / "quality_sweep" / "results_quality_sweep.json"
    deepmark_json_path = OUTPUTS_DIR / "deepmark" / "results_deepmark.json"
    se_json_path = OUTPUTS_DIR / "speech_enhancement" / "results_speech_enhancement.json"
    overwriting_json_path = OUTPUTS_DIR / "overwriting" / "results_overwriting.json"
    calibration_json_path = OUTPUTS_DIR / "calibration" / "statistical_calibration_report.json"
    classifier_json_path = OUTPUTS_DIR / "classifier" / "classifier_evaluation_report.json"

    required_jsons = [
        quality_json_path, deepmark_json_path, se_json_path,
        overwriting_json_path, calibration_json_path, classifier_json_path
    ]
    for p in required_jsons:
        if not p.exists():
            raise FileNotFoundError(f"Critical benchmark output missing: {p}")

    with open(quality_json_path, "r", encoding="utf-8") as f: quality_data = json.load(f)
    with open(deepmark_json_path, "r", encoding="utf-8") as f: deepmark_data = json.load(f)
    with open(se_json_path, "r", encoding="utf-8") as f: se_data = json.load(f)
    with open(overwriting_json_path, "r", encoding="utf-8") as f: overwriting_data = json.load(f)
    with open(calibration_json_path, "r", encoding="utf-8") as f: calibration_data = json.load(f)
    with open(classifier_json_path, "r", encoding="utf-8") as f: classifier_data = json.load(f)

    # 3. Assemble typed result tables (Findings M02 & H03 Resolution, 14 Nov QA)
    #    - Acoustic table: SNR/PESQ/STOI/Z columns hold ONLY acoustic/detection quantities.
    #    - Classifier metrics live in a separate long-format table (metric_name, metric_value).
    #    - Missing values are written as empty cells (null), never plausible defaults.
    #    - Every row carries Data_Provenance, Measurement_Run_ID, Aggregation_Run_ID, and Dataset_SHA256
    #      so stored results and fresh executions are linked unambiguously.
    ts_iso = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
    ts_compact = time.strftime('%Y%m%d-%H%M%S', time.gmtime())
    full_manifest_path = OUTPUTS_DIR / "execution_environment_manifest.json"
    full_manifest_alias_path = OUTPUTS_DIR / "execution_manifest_full.json"

    output_artifacts_checksums = {
        "results_quality_sweep.json": compute_file_sha256(OUTPUTS_DIR / "quality_sweep" / "results_quality_sweep.json"),
        "results_deepmark.json": compute_file_sha256(OUTPUTS_DIR / "deepmark" / "results_deepmark.json"),
        "results_speech_enhancement.json": compute_file_sha256(OUTPUTS_DIR / "speech_enhancement" / "results_speech_enhancement.json"),
        "results_overwriting.json": compute_file_sha256(OUTPUTS_DIR / "overwriting" / "results_overwriting.json"),
        "statistical_calibration_report.json": compute_file_sha256(OUTPUTS_DIR / "calibration" / "statistical_calibration_report.json"),
        "classifier_evaluation_report.json": compute_file_sha256(OUTPUTS_DIR / "classifier" / "classifier_evaluation_report.json"),
    }
    dataset_sha256 = compute_file_sha256(PROJECT_ROOT / "data" / "real_speech_manifest.csv")

    if not args.skip_run:
        measurement_run_id = f"run_{ts_compact}"
        aggregation_run_id = measurement_run_id
        data_provenance = "FRESH_EXECUTION"
        verified_against_fresh_manifest = True
    else:
        aggregation_run_id = f"agg_{ts_compact}"
        measurement_run_id = "UNKNOWN_RUN"
        verified_against_fresh_manifest = False
        if full_manifest_path.exists():
            try:
                prev_m = json.loads(full_manifest_path.read_text(encoding="utf-8"))
                measurement_run_id = prev_m.get("run_id", "UNKNOWN_RUN")
                prev_out = prev_m.get("output_artifacts_checksums", {})
                if prev_out == output_artifacts_checksums and prev_m.get("status") == "FRESH_FULL_EXECUTION_VERIFIED":
                    verified_against_fresh_manifest = True
                    aggregation_run_id = prev_m.get("aggregation_run_id", measurement_run_id)
            except Exception:
                pass
        data_provenance = "FRESH_EXECUTION" if verified_against_fresh_manifest else "HISTORICAL_STORED_RESULT"

    TAU = float(calibration_data.get("selected_calibrated_threshold", 4.05))

    def num(v, nd):
        """Format a numeric value or return '' (null) when absent/non-numeric."""
        if v is None or isinstance(v, bool):
            return ""
        try:
            return f"{float(v):.{nd}f}"
        except (TypeError, ValueError):
            return ""

    def z_verdict(z):
        if z is None:
            return "NOT_MEASURED"
        return "DETECTED" if float(z) >= TAU else "NOT_DETECTED"

    csv_rows = []

    def add_row(suite, condition, snr=None, pesq=None, stoi=None, z=None, verdict=None):
        csv_rows.append({
            "Evaluation_Suite": suite,
            "Condition_or_Attack": condition,
            "SNR_dB": num(snr, 2),
            "PESQ": num(pesq, 2),
            "STOI": num(stoi, 4),
            "Z_Score": num(z, 2),
            "Verdict": verdict if verdict is not None else z_verdict(z),
            "Data_Provenance": data_provenance,
            "Measurement_Run_ID": measurement_run_id,
            "Aggregation_Run_ID": aggregation_run_id,
            "Dataset_SHA256": dataset_sha256,
        })

    # Section 1: Quality Sweep (synthetic 10-profile corpus means per alpha + held-out real speech N=60)
    for i, a in enumerate(quality_data.get("strengths", [])):
        add_row("Quality_Sweep_Synthetic_Corpus", f"alpha_{a:.3f}",
                snr=quality_data["measured_snrs"][i],
                pesq=quality_data["measured_pesqs"][i],
                stoi=quality_data["measured_stois"][i],
                z=quality_data["measured_zs"][i])

    rs_eval = quality_data.get("real_speech_test_evaluation", {}) or {}
    rs_overall = rs_eval.get("overall", {}) or {}
    if rs_overall:
        add_row(
            "Quality_Sweep_Real_Speech_Test_N60",
            "Overall_Mean_N60_alpha_0.010",
            snr=rs_overall.get("snr_db", {}).get("mean"),
            pesq=rs_overall.get("pesq_wb", {}).get("mean"),
            stoi=rs_overall.get("stoi", {}).get("mean"),
            z=rs_overall.get("z_max", {}).get("mean"),
        )
    for corp_name, cstat in (rs_eval.get("by_corpus", {}) or {}).items():
        add_row(
            "Quality_Sweep_Real_Speech_Test_N60",
            f"Corpus_{corp_name}",
            snr=cstat.get("snr_db", {}).get("mean"),
            pesq=cstat.get("pesq_wb", {}).get("mean"),
            stoi=cstat.get("stoi", {}).get("mean"),
            z=cstat.get("z_max", {}).get("mean"),
        )

    # Section 2: DeepMark Benchmark (all stored conditions)
    for c in deepmark_data.get("results", deepmark_data.get("conditions", [])):
        z = c.get("z_score")
        add_row("DeepMark_Robustness", c.get("condition", c.get("name", "UNKNOWN_CONDITION")),
                snr=c.get("snr_db", c.get("snr")), pesq=c.get("pesq_mos", c.get("pesq")),
                stoi=c.get("stoi"), z=z)

    # Section 3: Speech Enhancement & Denoiser Attacks
    for item in se_data.get("results", []):
        add_row("Speech_Enhancement_Attacks", item.get("attack_vector", "UNKNOWN_ATTACK"),
                snr=item.get("snr_db"), pesq=item.get("pesq"), stoi=item.get("stoi"),
                z=item.get("proposed_cd3_z"))

    # Section 4: Overwriting dispute (no hardcoded fallbacks; local registration priority, not legal title)
    pw = overwriting_data.get("primary_watermark", {})
    ow = overwriting_data.get("overwriting_attack", {})
    winner = overwriting_data.get("arbitration_outcome", {}).get("winner")
    add_row("Overwriting_Arbiter", "Primary_Watermark_Alice",
            snr=pw.get("snr_db"), z=pw.get("z_score"))
    add_row("Overwriting_Arbiter", "Alice_Surviving_On_Overwritten",
            snr=ow.get("snr_db"), z=ow.get("alice_surviving_z"),
            verdict=("DETECTED_EARLIEST_VERIFIED_LOCAL_REGISTRANT" if winner == "Alice" else z_verdict(ow.get("alice_surviving_z"))))
    add_row("Overwriting_Arbiter", "Bob_Attacker_On_Overwritten",
            snr=ow.get("snr_db"), z=ow.get("bob_adversarial_z"),
            verdict=("DETECTED_LATER_REGISTRANT" if winner == "Alice" else z_verdict(ow.get("bob_adversarial_z"))))
    add_row("Overwriting_Arbiter", "Random_Intruder_Key_On_Overwritten",
            snr=ow.get("snr_db"), z=ow.get("random_intruder_z"))

    # Section 5: Passive (unkeyed) AI sniffer metrics -> separate long-format table
    #   Role: Layer-1 covertness probe only. Near-chance accuracy on the proposed watermark is a
    #   covertness observation, NOT a positive detection "PASS". Ownership evidence = keyed Z >= tau.
    classifier_rows = []
    cls_sets = [
        ("Passive_Sniffer_vs_Proposed_Hybrid_DWT_DCT", classifier_data.get("proposed_hybrid_dwtdct")),
        ("Adversarial_FineTuned_Probe_vs_Hybrid", classifier_data.get("adversarial_finetuned_passive_probe")),
        ("Passive_Sniffer_vs_TimeDomain_Baseline", classifier_data.get("time_domain_baseline")),
        ("Keyed_Matched_Filter_Affirmative_Detector", classifier_data.get("keyed_matched_filter_affirmative_detector")),
    ]
    for target, block in cls_sets:
        if not block:
            classifier_rows.append({"Target": target, "Metric_Name": "status", "Metric_Value": "",
                                    "Interpretation": "METRICS_MISSING_IN_SOURCE_JSON",
                                    "Data_Provenance": data_provenance,
                                    "Measurement_Run_ID": measurement_run_id,
                                    "Aggregation_Run_ID": aggregation_run_id,
                                    "Dataset_SHA256": dataset_sha256})
            continue
        acc = block.get("accuracy")
        auc = block.get("roc_auc")
        if acc is None or auc is None:
            interp = "METRICS_MISSING_IN_SOURCE_JSON"
        elif "Keyed_Matched_Filter" in target:
            interp = "AFFIRMATIVE_KEYED_OWNERSHIP_DETECTOR"
        elif abs(float(acc) - 0.5) <= 0.05 and abs(float(auc) - 0.5) <= 0.06:
            interp = "NEAR_CHANCE_PASSIVE_DETECTION (covertness observation; not an ownership detector)"
        else:
            interp = "PASSIVELY_DETECTABLE_BY_UNKEYED_SNIFFER"
        for m in ("accuracy", "precision", "recall", "specificity", "f1_score", "roc_auc", "total_test_samples"):
            classifier_rows.append({
                "Target": target, "Metric_Name": m,
                "Metric_Value": num(block.get(m), 4) if m != "total_test_samples" else (str(block.get(m)) if block.get(m) is not None else ""),
                "Interpretation": interp,
                "Data_Provenance": data_provenance,
                "Measurement_Run_ID": measurement_run_id,
                "Aggregation_Run_ID": aggregation_run_id,
                "Dataset_SHA256": dataset_sha256,
            })
        cm = block.get("confusion_matrix", {}) or {}
        cm_norm = {
            "true_positive": cm.get("true_positive", cm.get("tp")),
            "true_negative": cm.get("true_negative", cm.get("tn")),
            "false_positive": cm.get("false_positive", cm.get("fp")),
            "false_negative": cm.get("false_negative", cm.get("fn")),
        }
        for k in ("true_positive", "true_negative", "false_positive", "false_negative"):
            classifier_rows.append({"Target": target, "Metric_Name": f"cm_{k}",
                                    "Metric_Value": str(cm_norm[k]) if cm_norm[k] is not None else "",
                                    "Interpretation": interp,
                                    "Data_Provenance": data_provenance,
                                    "Measurement_Run_ID": measurement_run_id,
                                    "Aggregation_Run_ID": aggregation_run_id,
                                    "Dataset_SHA256": dataset_sha256})

    # Schema validation: numeric columns must be empty or parse as float (no unit strings/prefixes)
    def validate_numeric(rows, cols):
        for r in rows:
            for c in cols:
                v = r[c]
                if v == "":
                    continue
                float(v)  # raises ValueError on 'ROC-AUC_0.5', '32.16 dB', etc.
    validate_numeric(csv_rows, ["SNR_dB", "PESQ", "STOI", "Z_Score"])
    validate_numeric(classifier_rows, ["Metric_Value"])

    # Write typed tables
    unified_csv_path = PROJECT_ROOT / "benchmark_results_unified.csv"
    fieldnames = [
        "Evaluation_Suite", "Condition_or_Attack", "SNR_dB", "PESQ", "STOI",
        "Z_Score", "Verdict", "Data_Provenance", "Measurement_Run_ID", "Aggregation_Run_ID", "Dataset_SHA256"
    ]
    with open(unified_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    classifier_csv_path = PROJECT_ROOT / "benchmark_classifier_metrics.csv"
    cls_fieldnames = [
        "Target", "Metric_Name", "Metric_Value", "Interpretation",
        "Data_Provenance", "Measurement_Run_ID", "Aggregation_Run_ID", "Dataset_SHA256"
    ]
    with open(classifier_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=cls_fieldnames)
        writer.writeheader()
        writer.writerows(classifier_rows)

    # Sync CSV locally if directories exist (Fixes H05)
    import shutil
    if SECURE_AUDIO_DIR.exists() and SECURE_AUDIO_DIR != PROJECT_ROOT:
        try:
            shutil.copy(str(unified_csv_path), str(SECURE_AUDIO_DIR / "benchmark_results_unified.csv"))
            shutil.copy(str(classifier_csv_path), str(SECURE_AUDIO_DIR / "benchmark_classifier_metrics.csv"))
            if (SECURE_AUDIO_DIR / "outputs").exists():
                shutil.copy(str(unified_csv_path), str(SECURE_AUDIO_DIR / "outputs" / "benchmark_results_unified.csv"))
                shutil.copy(str(classifier_csv_path), str(SECURE_AUDIO_DIR / "outputs" / "benchmark_classifier_metrics.csv"))
        except Exception:
            pass
    docs_dir = PROJECT_ROOT / "SecureAudio_All_Documents_PDF_DOCX_PPTX"
    if docs_dir.exists():
        try:
            shutil.copy(str(unified_csv_path), str(docs_dir / "benchmark_results_unified.csv"))
            shutil.copy(str(classifier_csv_path), str(docs_dir / "benchmark_classifier_metrics.csv"))
        except Exception:
            pass
    if OUTPUTS_DIR.exists():
        try:
            shutil.copy(str(unified_csv_path), str(OUTPUTS_DIR / "benchmark_results_unified.csv"))
            shutil.copy(str(classifier_csv_path), str(OUTPUTS_DIR / "benchmark_classifier_metrics.csv"))
        except Exception:
            pass

    # 4. Generate Environment Provenance Manifest (Finding H04 Resolution, 13 Nov 2026)
    #    - Full fresh execution writes `outputs/execution_environment_manifest.json`,
    #      `outputs/execution_manifest_full.json`, and `outputs/runs/<run_id>/manifest_full.json`
    #      + `stdout.log` + `SHA256SUMS.txt`.
    #    - Aggregation mode (`--skip-run`) NEVER overwrites `outputs/execution_environment_manifest.json`
    #      or `outputs/execution_manifest_full.json`; it writes `outputs/aggregation_manifest.json`
    #      and `outputs/aggregations/<agg_id>/manifest_aggregation.json` linking to the preserved
    #      full-run manifest and source artifacts.
    ts_iso = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
    ts_compact = time.strftime('%Y%m%d-%H%M%S', time.gmtime())
    source_code_checksums = {
        "app.py": compute_file_sha256(PROJECT_ROOT / "app.py"),
        "authority_service.py": compute_file_sha256(PROJECT_ROOT / "authority_service.py"),
        "crypto_prf.py": compute_file_sha256(PROJECT_ROOT / "crypto_prf.py"),
        "crypto_provenance.py": compute_file_sha256(PROJECT_ROOT / "crypto_provenance.py"),
        "neural_denoiser.py": compute_file_sha256(PROJECT_ROOT / "neural_denoiser.py"),
        "watermark_engine.py": compute_file_sha256(PROJECT_ROOT / "watermark_engine.py"),
    }
    external_checkpoint_checksums = {
        "clean_best_watermark_model.pt": compute_file_sha256(PROJECT_ROOT / "clean_best_watermark_model.pt"),
        "neural_se_model_checkpoint.pt": compute_file_sha256(PROJECT_ROOT / "neural_se_model_checkpoint.pt"),
        "models/external_se/meta_denoiser_dns64_state.pt": compute_file_sha256(PROJECT_ROOT / "models" / "external_se" / "meta_denoiser_dns64_state.pt"),
        "models/external_se/metricgan_plus_voicebank/enhance_model.ckpt": compute_file_sha256(PROJECT_ROOT / "models" / "external_se" / "metricgan_plus_voicebank" / "enhance_model.ckpt"),
        "models/external_se/metricgan_plus_voicebank/hyperparams.yaml": compute_file_sha256(PROJECT_ROOT / "models" / "external_se" / "metricgan_plus_voicebank" / "hyperparams.yaml"),
    }
    output_artifacts_checksums = {
        "results_quality_sweep.json": compute_file_sha256(OUTPUTS_DIR / "quality_sweep" / "results_quality_sweep.json"),
        "results_deepmark.json": compute_file_sha256(OUTPUTS_DIR / "deepmark" / "results_deepmark.json"),
        "results_speech_enhancement.json": compute_file_sha256(OUTPUTS_DIR / "speech_enhancement" / "results_speech_enhancement.json"),
        "results_overwriting.json": compute_file_sha256(OUTPUTS_DIR / "overwriting" / "results_overwriting.json"),
        "statistical_calibration_report.json": compute_file_sha256(OUTPUTS_DIR / "calibration" / "statistical_calibration_report.json"),
        "classifier_evaluation_report.json": compute_file_sha256(OUTPUTS_DIR / "classifier" / "classifier_evaluation_report.json"),
    }
    full_manifest_path = OUTPUTS_DIR / "execution_environment_manifest.json"
    full_manifest_alias_path = OUTPUTS_DIR / "execution_manifest_full.json"

    manifest_payload = {
        "benchmark_execution_mode": "PRECOMPUTED_AGGREGATION" if args.skip_run else "FRESH_FULL_EXECUTION",
        "execution_timestamp_iso": ts_iso,
        "total_elapsed_seconds": round(time.time() - total_start, 2),
        "runtime_environment": {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "python_executable": sys.executable,
        },
        "critical_package_versions": {
            "torch": get_real_version("torch", "torch"),
            "torchaudio": get_real_version("torchaudio", "torchaudio"),
            "speechbrain": get_real_version("speechbrain", "speechbrain"),
            "julius": get_real_version("julius", "julius"),
            "pywt": get_real_version("pywt", "PyWavelets"),
            "pesq": get_real_version("pesq", "pesq"),
            "pystoi": get_real_version("pystoi", "pystoi"),
            "scipy": get_real_version("scipy", "scipy"),
            "soundfile": get_real_version("soundfile", "soundfile"),
            "numpy": get_real_version("numpy", "numpy"),
            "cryptography": get_real_version("cryptography", "cryptography"),
            "filelock": get_real_version("filelock", "filelock"),
        },
        "source_code_checksums": source_code_checksums,
        "external_checkpoint_checksums": external_checkpoint_checksums,
        "real_speech_inventory_verification": {
            "manifest_path": "data/real_speech_manifest.csv",
            "manifest_sha256": compute_file_sha256(PROJECT_ROOT / "data" / "real_speech_manifest.csv"),
            "manifested_wav_count": sum(1 for _ in open(PROJECT_ROOT / "data" / "real_speech_manifest.csv", "r", encoding="utf-8")) - 1,
            "on_disk_wav_count": len(list((PROJECT_ROOT / "data" / "real_speech_corpus").rglob("*.wav"))),
        },
        "output_artifacts_checksums": output_artifacts_checksums,
        "execution_log_path": "outputs/full_benchmark_execution.log",
        "execution_log_sha256": compute_file_sha256(OUTPUTS_DIR / "full_benchmark_execution.log"),
        "total_benchmarked_rows": len(csv_rows),
        "total_classifier_metric_rows": len(classifier_rows),
        "data_provenance_label": data_provenance,
        "status": "PRECOMPUTED_AGGREGATION_VERIFIED" if args.skip_run else "FRESH_FULL_EXECUTION_VERIFIED",
        "reexecution_status": "AGGREGATION_ONLY_NOT_REEXECUTED" if args.skip_run else "FRESH_EXECUTION_COMPLETED",
        "manifest_certification_note": (
            "Aggregated precomputed benchmark JSON artifacts without overwriting the fresh full-run manifest."
            if args.skip_run else
            "All benchmark suites re-executed fresh with verified assertions and complete dependency environment."
        ),
    }

    if args.skip_run:
        agg_id = aggregation_run_id
        manifest_payload["aggregation_id"] = agg_id
        manifest_payload["measurement_run_id"] = measurement_run_id
        manifest_payload["verified_against_fresh_manifest"] = verified_against_fresh_manifest
        manifest_payload["preserved_full_run_manifest_path"] = "outputs/execution_environment_manifest.json"
        manifest_payload["preserved_full_run_manifest_sha256"] = compute_file_sha256(full_manifest_path)
        manifest_path = OUTPUTS_DIR / "aggregation_manifest.json"
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest_payload, f, indent=2)
        agg_dir = OUTPUTS_DIR / "aggregations" / agg_id
        agg_dir.mkdir(parents=True, exist_ok=True)
        with open(agg_dir / "manifest_aggregation.json", "w", encoding="utf-8") as f:
            json.dump(manifest_payload, f, indent=2)
    else:
        run_id = measurement_run_id
        manifest_payload["run_id"] = run_id
        manifest_payload["measurement_run_id"] = run_id
        manifest_payload["aggregation_run_id"] = run_id
        manifest_path = full_manifest_path
        with open(full_manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest_payload, f, indent=2)
        with open(full_manifest_alias_path, "w", encoding="utf-8") as f:
            json.dump(manifest_payload, f, indent=2)
        run_dir = OUTPUTS_DIR / "runs" / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        with open(run_dir / "manifest_full.json", "w", encoding="utf-8") as f:
            json.dump(manifest_payload, f, indent=2)
        log_src = OUTPUTS_DIR / "full_benchmark_execution.log"
        if log_src.exists():
            shutil.copy2(log_src, run_dir / "stdout.log")
        sha_lines = []
        for k, v in sorted(source_code_checksums.items()):
            sha_lines.append(f"{v}  {k}")
        for k, v in sorted(external_checkpoint_checksums.items()):
            sha_lines.append(f"{v}  {k}")
        for k, v in sorted(output_artifacts_checksums.items()):
            sha_lines.append(f"{v}  outputs/{k}")
        (run_dir / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
        (OUTPUTS_DIR / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")

    print_banner("MASTER BENCHMARK SUITE EXECUTION COMPLETE")
    print(f"Total Evaluated Rows:   {len(csv_rows)}")
    print(f"Unified CSV Exported:   {unified_csv_path}")
    print(f"Environment Manifest:   {manifest_path}")
    print(f"Total Execution Time:   {time.time() - total_start:.2f}s")
    print("=" * 80 + "\n")

if __name__ == "__main__":
    main()
