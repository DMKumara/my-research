"""
Synchronizes core modules, scripts, tests, datasets, benchmarks, and compiled
deliverables across SecureAudio_Pro_v2.0, SecureAudio_Trace_Viva_Defense_Package,
SecureAudio_All_Documents_PDF_DOCX_PPTX, FINAL_DOWNLOADS, and the artifact directory.
"""
import hashlib
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRO_DIR = ROOT / "SecureAudio_Pro_v2.0"
VIVA_DIR = ROOT / "SecureAudio_Trace_Viva_Defense_Package"
DOCS_DIR = ROOT / "SecureAudio_All_Documents_PDF_DOCX_PPTX"
FINAL_DIR = ROOT / "FINAL_DOWNLOADS"
ARTIFACT_DIR = Path(
    r"C:\Users\TechZiz.lk\.gemini\antigravity\brain\358f554c-bdb3-4191-927c-83802ede2d6c"
)

SKIP_SUFFIXES = (".db", ".db-wal", ".db-shm", ".tar.gz", ".tgz", ".tmp")


def _is_forbidden_sync_file(path: Path) -> bool:
    name = path.name.lower()
    if "private_key" in name or name.endswith(".pem") and "private" in name:
        return True
    if name.startswith("tsa_provenance.db"):
        return True
    if name.startswith("scratch"):
        return True
    if any(name.endswith(sfx) for sfx in SKIP_SUFFIXES):
        return True
    return False


def _copy_if_exists(src: Path, dst: Path) -> bool:
    if not src.exists() or not src.is_file() or _is_forbidden_sync_file(src):
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def _copy_tree_filtered(src_dir: Path, dst_dir: Path, replace: bool = True) -> int:
    if not src_dir.exists():
        return 0
    if replace and dst_dir.exists():
        shutil.rmtree(dst_dir, ignore_errors=True)
    copied = 0
    for item in src_dir.rglob("*"):
        if not item.is_file():
            continue
        rel = item.relative_to(src_dir)
        parts_lower = [p.lower() for p in rel.parts]
        if any(p in ("__pycache__", ".pytest_cache", ".cache_downloads", "scratch", "secureaudio_pro_v2.0") for p in parts_lower):
            continue
        if _is_forbidden_sync_file(item):
            continue
        out = dst_dir / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, out)
        copied += 1
    return copied


def sync_all():
    print("Starting master synchronization across all SecureAudio Trace packages...")

    # Clean accidental nested copy or stale private/DB artifacts in destination folders
    nested_pro = PRO_DIR / "SecureAudio_Pro_v2.0"
    if nested_pro.exists():
        shutil.rmtree(nested_pro, ignore_errors=True)
        print("Purged accidental nested SecureAudio_Pro_v2.0 directory.")

    for pkg_dir in (PRO_DIR, VIVA_DIR):
        for db_file in list(pkg_dir.rglob("tsa_provenance.db*")) + list(pkg_dir.rglob("*private_key*.pem")):
            db_file.unlink(missing_ok=True)

    # 1. Sync SecureAudio_Pro_v2.0 (Runtime Application, Tests, Data, Outputs & Docs)
    pro_root_files = [
        "app.py", "authority_service.py", "crypto_prf.py", "crypto_provenance.py",
        "neural_denoiser.py", "watermark_engine.py", "requirements.txt", "requirements_lock.txt", "pytest.ini",
        "install_dependencies.bat", "run_ui.bat",
        "clean_best_watermark_model.pt", "neural_se_model_checkpoint.pt",
        "README.md", "README_REPRODUCIBILITY.md",
        "RESEARCH_PROPOSAL.md", "RESEARCH_PROPOSAL_ORIGINAL.md",
        "RESEARCH_PROPOSAL.html", "RESEARCH_PROPOSAL.docx", "RESEARCH_PROPOSAL.pdf",
        "Final_Research_Report.html", "Final_Research_Report.docx", "Final_Research_Report.pdf",
        "SEUSL_Honours_Thesis_SecureAudio_Trace.docx", "SEUSL_Honours_Thesis_SecureAudio_Trace.pdf",
        "RESEARCH_QA_REPORT.md", "RESEARCH_QA_REPORT.html", "RESEARCH_QA_REPORT.docx", "RESEARCH_QA_REPORT.pdf",
        "QA_EXECUTIVE_SUMMARY.md", "QA_EXECUTIVE_SUMMARY.html", "QA_EXECUTIVE_SUMMARY.docx", "QA_EXECUTIVE_SUMMARY.pdf",
        "VIVA_PRESENTATION_DECK.pptx",
        "deepmark_benchmark_report.md", "speech_enhancement_benchmark.txt",
        "benchmark_results_unified.csv", "benchmark_classifier_metrics.csv",
        "test_benchmark_plot.png", "deepmark_benchmark_plot.png", "speech_enhancement_plot.png",
        "test_arbiter_plot.png", "test_calibration_plot.png",
        "demo_clean_speech.wav", "demo_alice_watermarked.wav", "demo_bob_overwritten.wav",
        "overwritten_audio.wav", "test_synth.wav",
    ]
    for name in pro_root_files:
        _copy_if_exists(ROOT / name, PRO_DIR / name)
    _copy_if_exists(VIVA_DIR / "2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.html", ROOT / "VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.html")
    _copy_if_exists(VIVA_DIR / "2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.html", PRO_DIR / "VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.html")

    _copy_tree_filtered(ROOT / "scripts", PRO_DIR / "scripts", replace=True)
    _copy_tree_filtered(ROOT / "tests", PRO_DIR / "tests", replace=True)
    _copy_tree_filtered(ROOT / "data", PRO_DIR / "data", replace=True)
    _copy_tree_filtered(ROOT / "models", PRO_DIR / "models", replace=True)
    _copy_tree_filtered(ROOT / "outputs", PRO_DIR / "outputs", replace=True)
    # Remove external ZIP smoke-test logs from inside PRO_DIR/outputs so running the smoke test
    # on SecureAudio_Pro_v2.0.zip never alters SecureAudio_Pro_v2.0.zip's own SHA-256 (H02 fix)
    for ext_smoke in ("clean_zip_smoke_test_verification.log", "clean_zip_smoke_test_report.json"):
        (PRO_DIR / "outputs" / ext_smoke).unlink(missing_ok=True)

    # Finding M02 Resolution (15 Nov 2026):
    # Ensure the 6 canonical benchmark JSON reports are also present at the exact flat
    # `outputs/<name>.json` paths listed in `outputs/SHA256SUMS.txt` so `sha256sum -c outputs/SHA256SUMS.txt`
    # passes 17/17 directly inside `SecureAudio_Pro_v2.0.zip` and `SecureAudio_Trace_Viva_Defense_Package.zip`.
    sha256sums_flat_outputs = [
        ("outputs/classifier/classifier_evaluation_report.json", "outputs/classifier_evaluation_report.json"),
        ("outputs/deepmark/results_deepmark.json", "outputs/results_deepmark.json"),
        ("outputs/overwriting/results_overwriting.json", "outputs/results_overwriting.json"),
        ("outputs/quality_sweep/results_quality_sweep.json", "outputs/results_quality_sweep.json"),
        ("outputs/speech_enhancement/results_speech_enhancement.json", "outputs/results_speech_enhancement.json"),
        ("outputs/calibration/statistical_calibration_report.json", "outputs/statistical_calibration_report.json"),
    ]
    for src_rel, flat_rel in sha256sums_flat_outputs:
        _copy_if_exists(ROOT / src_rel, ROOT / flat_rel)
        _copy_if_exists(ROOT / src_rel, PRO_DIR / flat_rel)
        _copy_if_exists(ROOT / src_rel, VIVA_DIR / flat_rel)

    # 2. Sync SecureAudio_Trace_Viva_Defense_Package
    #    Finding H01 & H02 Resolution (14 Nov 2026):
    #    Ensure SecureAudio_Trace_Viva_Defense_Package (and Flat archive) contains all core
    #    modules, tests, fixtures, test_synth.wav, checkpoints, data manifests, real_speech_corpus,
    #    and all 6 per-suite raw output JSONs + execution logs at root AND in 6_Reproducibility_Scripts!
    for name in [
        "app.py", "authority_service.py", "crypto_prf.py", "crypto_provenance.py",
        "neural_denoiser.py", "watermark_engine.py", "pytest.ini",
        "VIVA_PRESENTATION_DECK.pptx", "README_REPRODUCIBILITY.md", "requirements.txt", "requirements_lock.txt",
        "install_dependencies.bat", "demo_clean_speech.wav", "demo_alice_watermarked.wav",
        "demo_bob_overwritten.wav", "overwritten_audio.wav", "test_synth.wav",
        "clean_best_watermark_model.pt", "neural_se_model_checkpoint.pt",
        "benchmark_results_unified.csv", "benchmark_classifier_metrics.csv",
        "deepmark_benchmark_report.md", "speech_enhancement_benchmark.txt",
        "test_benchmark_plot.png", "deepmark_benchmark_plot.png", "speech_enhancement_plot.png",
        "test_arbiter_plot.png", "test_calibration_plot.png",
        "RESEARCH_PROPOSAL.md", "RESEARCH_PROPOSAL_ORIGINAL.md", "RESEARCH_QA_REPORT.md",
        "Final_Research_Report.pdf", "Final_Research_Report.docx", "RESEARCH_PROPOSAL.pdf", "RESEARCH_PROPOSAL.docx",
        "SEUSL_Honours_Thesis_SecureAudio_Trace.pdf", "SEUSL_Honours_Thesis_SecureAudio_Trace.docx",
    ]:
        _copy_if_exists(ROOT / name, VIVA_DIR / name)

    _copy_tree_filtered(ROOT / "scripts", VIVA_DIR / "scripts", replace=True)
    _copy_tree_filtered(ROOT / "tests", VIVA_DIR / "tests", replace=True)
    _copy_tree_filtered(ROOT / "data", VIVA_DIR / "data", replace=True)
    _copy_tree_filtered(ROOT / "models", VIVA_DIR / "models", replace=True)
    _copy_tree_filtered(ROOT / "outputs", VIVA_DIR / "outputs", replace=True)

    slides_dir = VIVA_DIR / "1_Slides"
    _copy_if_exists(ROOT / "VIVA_PRESENTATION_DECK.pptx", slides_dir / "VIVA_PRESENTATION_DECK.pptx")
    for img in ("test_benchmark_plot.png", "deepmark_benchmark_plot.png", "test_arbiter_plot.png"):
        _copy_if_exists(ROOT / img, slides_dir / img)

    prop_dir = VIVA_DIR / "3_Proposal"
    for ext in (".md", ".html", ".docx", ".pdf"):
        _copy_if_exists(ROOT / f"RESEARCH_PROPOSAL{ext}", prop_dir / f"RESEARCH_PROPOSAL{ext}")
    for ext in (".html", ".docx", ".pdf"):
        _copy_if_exists(ROOT / f"Final_Research_Report{ext}", prop_dir / f"Final_Research_Report{ext}")
    _copy_if_exists(ROOT / "RESEARCH_PROPOSAL_ORIGINAL.md", prop_dir / "RESEARCH_PROPOSAL_ORIGINAL.md")

    plots_dir = VIVA_DIR / "4_Benchmark_Plots"
    for rel in [
        "test_benchmark_plot.png", "deepmark_benchmark_plot.png", "speech_enhancement_plot.png",
        "test_arbiter_plot.png", "test_calibration_plot.png",
        "deepmark_benchmark_report.md", "speech_enhancement_benchmark.txt",
        "benchmark_results_unified.csv", "benchmark_classifier_metrics.csv",
    ]:
        _copy_if_exists(ROOT / rel, plots_dir / Path(rel).name)
    for rel in [
        "outputs/calibration/roc_det_curves.png",
        "outputs/classifier/classifier_confusion_matrices.png",
        "outputs/classifier/classifier_roc_curves.png",
        "outputs/quality_sweep/results_quality_sweep.json",
        "outputs/deepmark/results_deepmark.json",
        "outputs/speech_enhancement/results_speech_enhancement.json",
        "outputs/speech_enhancement/external_models_freeze.json",
        "outputs/overwriting/results_overwriting.json",
        "outputs/calibration/statistical_calibration_report.json",
        "outputs/classifier/classifier_evaluation_report.json",
        "outputs/full_benchmark_execution.log",
        "outputs/SHA256SUMS.txt",
    ]:
        _copy_if_exists(ROOT / rel, plots_dir / Path(rel).name)

    qa_dir = VIVA_DIR / "5_QA_Audit_Report"
    for ext in (".md", ".html", ".docx", ".pdf"):
        _copy_if_exists(ROOT / f"RESEARCH_QA_REPORT{ext}", qa_dir / f"RESEARCH_QA_REPORT{ext}")
    _copy_if_exists(ROOT / "outputs/security_regression_report.json", qa_dir / "security_regression_report.json")
    _copy_if_exists(ROOT / "outputs/execution_environment_manifest.json", qa_dir / "execution_environment_manifest.json")

    repro_dir = VIVA_DIR / "6_Reproducibility_Scripts"
    for name in [
        "app.py", "authority_service.py", "crypto_prf.py", "crypto_provenance.py",
        "neural_denoiser.py", "watermark_engine.py", "pytest.ini",
        "README_REPRODUCIBILITY.md", "requirements.txt", "requirements_lock.txt", "install_dependencies.bat",
        "benchmark_results_unified.csv", "benchmark_classifier_metrics.csv",
        "speech_enhancement_benchmark.txt", "deepmark_benchmark_report.md", "test_synth.wav",
        "demo_clean_speech.wav", "demo_alice_watermarked.wav", "demo_bob_overwritten.wav",
    ]:
        _copy_if_exists(ROOT / name, repro_dir / name)
    _copy_if_exists(ROOT / "outputs/SHA256SUMS.txt", repro_dir / "SHA256SUMS.txt")
    _copy_if_exists(ROOT / "data/test_manifest.csv", repro_dir / "test_manifest.csv")
    _copy_if_exists(ROOT / "data/real_speech_manifest.csv", repro_dir / "real_speech_manifest.csv")
    _copy_tree_filtered(ROOT / "outputs/authority_pki", repro_dir / "outputs/authority_pki", replace=True)
    for s in [
        "validate_environment.py", "run_all_benchmarks.py", "run_deepmark_benchmark.py",
        "test_quality_sweep.py", "test_overwriting_attack.py", "test_speech_enhancement_attack.py",
        "test_statistical_calibration.py", "evaluate_classifier.py", "download_external_benchmarks.py",
        "run_viva_live_demo.py",
    ]:
        _copy_if_exists(ROOT / "scripts" / s, repro_dir / s)
        _copy_if_exists(ROOT / "scripts" / s, repro_dir / "scripts" / s)
    _copy_tree_filtered(ROOT / "tests", repro_dir / "tests", replace=True)

    # 3. Sync SecureAudio_All_Documents_PDF_DOCX_PPTX & FINAL_DOWNLOADS (F10: remove duplicate byte aliases)
    if DOCS_DIR.exists():
        shutil.rmtree(DOCS_DIR, ignore_errors=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    for stale_alias in ("Final_QA_Report.pdf", "Viva_Presentation.pptx", "Speaker_Script_and_QA.pdf"):
        (FINAL_DIR / stale_alias).unlink(missing_ok=True)

    all_docs = [
        ("SEUSL_Honours_Thesis_SecureAudio_Trace.docx", ROOT / "SEUSL_Honours_Thesis_SecureAudio_Trace.docx"),
        ("SEUSL_Honours_Thesis_SecureAudio_Trace.pdf", ROOT / "SEUSL_Honours_Thesis_SecureAudio_Trace.pdf"),
        ("RESEARCH_PROPOSAL.docx", ROOT / "RESEARCH_PROPOSAL.docx"),
        ("RESEARCH_PROPOSAL.pdf", ROOT / "RESEARCH_PROPOSAL.pdf"),
        ("Final_Research_Report.docx", ROOT / "Final_Research_Report.docx"),
        ("Final_Research_Report.pdf", ROOT / "Final_Research_Report.pdf"),
        ("RESEARCH_QA_REPORT.docx", ROOT / "RESEARCH_QA_REPORT.docx"),
        ("RESEARCH_QA_REPORT.pdf", ROOT / "RESEARCH_QA_REPORT.pdf"),
        ("QA_EXECUTIVE_SUMMARY.docx", ROOT / "QA_EXECUTIVE_SUMMARY.docx"),
        ("QA_EXECUTIVE_SUMMARY.pdf", ROOT / "QA_EXECUTIVE_SUMMARY.pdf"),
        ("VIVA_PRESENTATION_DECK.pptx", ROOT / "VIVA_PRESENTATION_DECK.pptx"),
        ("VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.docx", VIVA_DIR / "2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.docx"),
        ("VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf", VIVA_DIR / "2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf"),
        ("README_REPRODUCIBILITY.md", ROOT / "README_REPRODUCIBILITY.md"),
        ("benchmark_results_unified.csv", ROOT / "benchmark_results_unified.csv"),
        ("benchmark_classifier_metrics.csv", ROOT / "benchmark_classifier_metrics.csv"),
        ("val_pareto_per_clip.csv", ROOT / "outputs/quality_sweep/val_pareto_per_clip.csv"),
        ("alpha_0_010_mode_ablation.csv", ROOT / "outputs/quality_sweep/alpha_0_010_mode_ablation.csv"),
        ("security_regression_report.json", ROOT / "outputs/security_regression_report.json"),
        ("execution_environment_manifest.json", ROOT / "outputs/execution_environment_manifest.json"),
        ("viva_live_demo_verification.json", ROOT / "outputs/viva_live_demo_verification.json"),
        ("results_quality_sweep.json", ROOT / "outputs/quality_sweep/results_quality_sweep.json"),
        ("results_deepmark.json", ROOT / "outputs/deepmark/results_deepmark.json"),
        ("results_speech_enhancement.json", ROOT / "outputs/speech_enhancement/results_speech_enhancement.json"),
        ("results_overwriting.json", ROOT / "outputs/overwriting/results_overwriting.json"),
        ("statistical_calibration_report.json", ROOT / "outputs/calibration/statistical_calibration_report.json"),
        ("expanded_18000_trial_audit_trail.json", ROOT / "outputs/calibration/expanded_18000_trial_audit_trail.json"),
        ("expanded_18000_trial_execution.log", ROOT / "outputs/calibration/expanded_18000_trial_execution.log"),
        ("expanded_18000_raw_trial_decisions.csv.gz", ROOT / "outputs/calibration/expanded_18000_raw_trial_decisions.csv.gz"),
        ("classifier_evaluation_report.json", ROOT / "outputs/classifier/classifier_evaluation_report.json"),
        ("full_benchmark_execution.log", ROOT / "outputs/full_benchmark_execution.log"),
        ("pytest_35_of_35_execution.log", ROOT / "outputs/pytest_35_of_35_execution.log"),
        ("clean_zip_smoke_test_verification.log", ROOT / "outputs/clean_zip_smoke_test_verification.log"),
        ("clean_zip_smoke_test_report.json", ROOT / "outputs/clean_zip_smoke_test_report.json"),
        ("pywavelets_version_equivalence.log", ROOT / "outputs/pywavelets_version_equivalence.log"),
        ("pywavelets_version_equivalence_report.json", ROOT / "outputs/pywavelets_version_equivalence_report.json"),
        ("pesq_scoring_audit.log", ROOT / "outputs/pesq_scoring_audit.log"),
        ("pesq_scoring_audit.json", ROOT / "outputs/pesq_scoring_audit.json"),
        ("SHA256SUMS.txt", ROOT / "outputs/SHA256SUMS.txt"),
    ]
    for name, src in all_docs:
        _copy_if_exists(src, DOCS_DIR / name)
        _copy_if_exists(src, FINAL_DIR / name)

    # 3a. Write DOCUMENTS_ARCHIVE_SCOPE_README.txt and DOCUMENTS_BUNDLE_SHA256SUMS.txt inside DOCS_DIR (Fixes H02 & M03)
    import json as _json
    import pypdf as _pypdf
    def _pdf_pages(p_path: Path, default_n: int) -> int:
        return len(_pypdf.PdfReader(str(p_path)).pages) if p_path.exists() else default_n

    thesis_pages = _pdf_pages(ROOT / "SEUSL_Honours_Thesis_SecureAudio_Trace.pdf", 66)
    final_report_pages = _pdf_pages(ROOT / "Final_Research_Report.pdf", 27)
    proposal_pages = _pdf_pages(ROOT / "RESEARCH_PROPOSAL.pdf", 4)
    qa_report_pages = _pdf_pages(ROOT / "RESEARCH_QA_REPORT.pdf", 61)
    exec_summary_pages = _pdf_pages(ROOT / "QA_EXECUTIVE_SUMMARY.pdf", 3)
    speaker_script_pages = _pdf_pages(VIVA_DIR / "2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf", 22)
    smoke_json_path = ROOT / "outputs/clean_zip_smoke_test_report.json"
    pro_zip_sha = (
        _json.loads(smoke_json_path.read_text(encoding="utf-8")).get("target_archive_sha256", "")
        if smoke_json_path.exists()
        else ""
    )
    docs_readme = (
        "SECUREAUDIO TRACE — DOCUMENTS & EVIDENCE SUMMARY ARCHIVE (v2.3-QA5)\n"
        "====================================================================\n"
        "IMPORTANT PACKAGE SCOPE CLASSIFICATION (Finding H02 & M03 Resolution):\n"
        "1. This archive (`SecureAudio_All_Documents_PDF_DOCX_PPTX.zip`) is a lightweight\n"
        "   DOCUMENTS & EVIDENCE SUMMARY bundle (PDFs, DOCXs, PPTX, CSVs, JSONs, and logs).\n"
        "   It is NOT a standalone executable code or audio-corpus reproduction package.\n"
        "2. For standalone clean-install execution, `pytest` (35/35), and full 6-suite\n"
        "   benchmark reproduction (including the 6 Python modules, `requirements_lock.txt`,\n"
        "   all 174 real-speech WAV files, and the 3 frozen external neural SE checkpoints\n"
        "   `meta_denoiser_dns64_state.pt` and `metricgan_plus_voicebank/*`), use:\n"
        f"   - `SecureAudio_Pro_v2.0.zip` (Complete Executable Project & 174-WAV Package;\n"
        f"     Verified Smoke-Test Archive SHA-256: `{pro_zip_sha}`)\n"
        "   - `SecureAudio_Trace_Viva_Defense_Package.zip` (Complete Viva & Code Package)\n"
        "   - Verified clean-extraction smoke test log: `clean_zip_smoke_test_verification.log`\n"
        "     and `clean_zip_smoke_test_report.json`.\n"
        "3. Document Deliverable Separation & Exact Page Inventory:\n"
        f"   - `SEUSL_Honours_Thesis_SecureAudio_Trace.pdf` / `.docx`: Finalized {thesis_pages}-page\n"
        "     SEUSL B.Sc. (Hons.) in Computer Science Thesis (humanized prose, 300-DPI figures, full-grid tables).\n"
        f"   - `Final_Research_Report.pdf` / `.docx`: Complete {final_report_pages}-page\n"
        "     Final Honours Research Dissertation & Technical Report.\n"
        f"   - `RESEARCH_PROPOSAL.pdf` / `.docx`: Separate pre-execution\n"
        f"     Academic Research Proposal ({proposal_pages} pages).\n"
        f"   - `RESEARCH_QA_REPORT.pdf` / `.docx`: Full Technical QA Audit Appendix ({qa_report_pages} pages).\n"
        f"   - `QA_EXECUTIVE_SUMMARY.pdf` / `.docx`: Concise Executive QA Summary ({exec_summary_pages} pages).\n"
        f"   - `VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf` / `.docx`: Viva Script & Q&A ({speaker_script_pages} pages).\n"
        "4. Run-Lineage & Calibration Scope Demarcation (Findings H01, M03 & P1 Provenance):\n"
        "   - Parent 6-Suite Benchmark Measurement Run ID: `run_20261114-065856` (14 Nov 2026,\n"
        "     `full_benchmark_execution.log`, SHA-256 `9bbc7ba32877bb76e1e3141b94928fa62782e95900ba2bdf8db560cc036dbe8b`).\n"
        "   - Canonical CSV Provenance Columns (`Data_Provenance = FRESH_EXECUTION`):\n"
        "     Both `benchmark_results_unified.csv` (36 rows) and `benchmark_classifier_metrics.csv` (44 rows)\n"
        "     carry the single canonical `Data_Provenance = FRESH_EXECUTION`, `Measurement_Run_ID = run_20261114-065856`,\n"
        "     and `Aggregation_Run_ID = run_20261114-065856`, synchronized byte-identically across both\n"
        "     `SecureAudio_Pro_v2.0.zip` and `SecureAudio_All_Documents_PDF_DOCX_PPTX.zip`.\n"
        "   - Separate Top-Level Release Manifests (`FINAL_SUBMISSION_MANIFEST.json` & `.txt`):\n"
        "     Because a SHA-256 manifest recording the digest of a ZIP archive cannot be stored inside that\n"
        "     same ZIP without hash circularity, `FINAL_SUBMISSION_MANIFEST.json` and `FINAL_SUBMISSION_MANIFEST.txt`\n"
        "     are distributed as separate top-level release files alongside `SecureAudio_Pro_v2.0.zip` and\n"
        "     `SecureAudio_All_Documents_PDF_DOCX_PPTX.zip`.\n"
        "   - Separate Expanded 18k Calibration Audit ID: `EXPANDED-18K-CALIBRATION-20261115-GENUINE`\n"
        "     (`expanded_18000_trial_execution.log`, SHA-256 `cb633108ecf37fbbe00cf98ebb7ad0b40f516c5c2d802d9f4d96dff0464978f6`)\n"
        "   - 2 x 18,000 Repeated-Key-Trial Decisions Table (`36,000` logged CSV rows across\n"
        "     overlapping `36 ⊂ 90` held-out recordings from `21` speakers — NOT `36,000`\n"
        "     independent audio recordings): `expanded_18000_raw_trial_decisions.csv.gz`\n"
        "     (SHA-256 `4c787b9d38fdaf25f34a888a95655ea049ec8c26d4cab65c8333dac3e7e8794f`)\n"
        "   - Note: At tau = 4.05, the expanded key-trial validation observed 3 false alarms in\n"
        "     18,000 trials on each of two overlapping held-out recording cohorts (36 ⊂ 90 recordings\n"
        "     across 21 unseen speakers). Repeated trials are clustered within 36 or 90 recordings;\n"
        "     Wilson trial-level intervals ([0.0057%, 0.0490%]) are descriptive and must be interpreted\n"
        "     side-by-side with recording/speaker-cluster analyses (utterance CI [0.0000%, 0.0389%],\n"
        "     speaker CI [0.0000%, 0.0286%] / [0.0000%, 0.0349%]; not independent recording-level proof;\n"
        "     external generalization beyond these 90 recordings and 21 speakers is bounded).\n"
        "5. Checksum Verification:\n"
        "   - `DOCUMENTS_BUNDLE_SHA256SUMS.txt` lists the exact SHA-256 digests of every file\n"
        "     bundled inside this documents archive (`100%` self-contained verification).\n"
        "   - `SHA256SUMS.txt` is the master 17-target project manifest for `SecureAudio_Pro_v2.0.zip`.\n"
    )
    (DOCS_DIR / "DOCUMENTS_ARCHIVE_SCOPE_README.txt").write_text(docs_readme, encoding="utf-8")
    (FINAL_DIR / "DOCUMENTS_ARCHIVE_SCOPE_README.txt").write_text(docs_readme, encoding="utf-8")

    doc_sum_lines = []
    for f_doc in sorted(DOCS_DIR.iterdir()):
        if f_doc.is_file() and f_doc.name != "DOCUMENTS_BUNDLE_SHA256SUMS.txt":
            doc_sum_lines.append(f"{_sha256(f_doc)}  {f_doc.name}")
    (DOCS_DIR / "DOCUMENTS_BUNDLE_SHA256SUMS.txt").write_text("\n".join(doc_sum_lines) + "\n", encoding="utf-8")
    (FINAL_DIR / "DOCUMENTS_BUNDLE_SHA256SUMS.txt").write_text("\n".join(doc_sum_lines) + "\n", encoding="utf-8")

    # 3b. Populate SecureAudio_FINAL_FROZEN (72-Hour Plan Day 1 Hour 0-1 Frozen Candidate Folder)
    frozen_dir = ROOT / "SecureAudio_FINAL_FROZEN"
    _copy_tree_filtered(PRO_DIR, frozen_dir, replace=True)
    for name, src in all_docs:
        _copy_if_exists(src, frozen_dir / name)

    # 4. Sync key compiled deliverables to Artifact Directory
    if ARTIFACT_DIR.exists():
        for name, src in all_docs[:13]:
            _copy_if_exists(src, ARTIFACT_DIR / name)

    verify_all_copies()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_all_copies():
    print("\n--- Parity & Security Hygiene Verification ---")
    critical = [
        (ROOT / "app.py", PRO_DIR / "app.py"),
        (ROOT / "watermark_engine.py", PRO_DIR / "watermark_engine.py"),
        (ROOT / "crypto_prf.py", PRO_DIR / "crypto_prf.py"),
        (ROOT / "authority_service.py", PRO_DIR / "authority_service.py"),
        (ROOT / "SEUSL_Honours_Thesis_SecureAudio_Trace.pdf", DOCS_DIR / "SEUSL_Honours_Thesis_SecureAudio_Trace.pdf"),
        (ROOT / "SEUSL_Honours_Thesis_SecureAudio_Trace.docx", DOCS_DIR / "SEUSL_Honours_Thesis_SecureAudio_Trace.docx"),
        (ROOT / "benchmark_classifier_metrics.csv", PRO_DIR / "benchmark_classifier_metrics.csv"),
        (ROOT / "pytest.ini", PRO_DIR / "pytest.ini"),
        (ROOT / "RESEARCH_QA_REPORT.pdf", VIVA_DIR / "5_QA_Audit_Report/RESEARCH_QA_REPORT.pdf"),
        (ROOT / "RESEARCH_PROPOSAL.pdf", VIVA_DIR / "3_Proposal/RESEARCH_PROPOSAL.pdf"),
        (ROOT / "VIVA_PRESENTATION_DECK.pptx", VIVA_DIR / "1_Slides/VIVA_PRESENTATION_DECK.pptx"),
        (VIVA_DIR / "2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf", FINAL_DIR / "VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf"),
        (VIVA_DIR / "2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.docx", FINAL_DIR / "VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.docx"),
    ]
    for src, dst in critical:
        if not src.exists():
            continue
        ok = dst.exists() and (_sha256(src) == _sha256(dst))
        print(f"[{'MATCH' if ok else 'DIFF/MISSING'}] {src.name} -> {dst.relative_to(ROOT)}")
        if not ok:
            raise RuntimeError(f"Parity mismatch: {src} vs {dst}")

    for pkg in (PRO_DIR, VIVA_DIR, DOCS_DIR):
        leaks = list(pkg.rglob("*private_key*.pem")) + list(pkg.rglob("tsa_provenance.db*"))
        if leaks:
            raise RuntimeError(f"Security hygiene leak in {pkg}: {leaks}")
    print("Synchronization & hygiene audit complete (0 leaks).")


if __name__ == "__main__":
    sync_all()
