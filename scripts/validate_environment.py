"""
SecureAudio Trace: Automated Environment & Dependency Validation Tool
======================================================================
Addresses Issue M03:
Validates that the host environment satisfies all runtime, cryptographic,
signal processing, neural inference, and perceptual audio metric prerequisites.
"""

import sys
import os
import platform
import importlib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_PACKAGES = [
    ("torch", "PyTorch Core Engine"),
    ("torchaudio", "TorchAudio DSP Engine"),
    ("pywt", "PyWavelets Discrete Wavelet Transform (DWT-DCT Core Engine)"),
    ("pesq", "ITU-T P.862 Wideband Perceptual Evaluation of Speech Quality (PESQ)"),
    ("pystoi", "Short-Time Objective Intelligibility (STOI) Metric"),
    ("scipy", "SciPy FFT & Signal Processing"),
    ("soundfile", "SoundFile Audio I/O"),
    ("numpy", "NumPy Matrix Computations"),
    ("cryptography", "Ed25519 & Cryptographic PKI"),
    ("gradio", "Gradio Web GUI Interface"),
]

OPTIONAL_METRICS = []

def main():
    print("=" * 70)
    print("SECUREAUDIO TRACE: ENVIRONMENT & RUNTIME VALIDATION (ISSUE M03)")
    print("=" * 70)
    print(f"Platform:           {platform.platform()}")
    print(f"Python Executable:  {sys.executable}")
    print(f"Python Version:     {platform.python_version()}")
    print(f"Project Directory:  {PROJECT_ROOT}")
    print("-" * 70)

    # 1. Python version check (3.10+)
    py_major, py_minor = sys.version_info[:2]
    if py_major < 3 or (py_major == 3 and py_minor < 10):
        print(f"[FAIL] Python 3.10+ is required. Found: {platform.python_version()}")
        sys.exit(1)
    else:
        print(f"[PASS] Python Version Check: {platform.python_version()} >= 3.10")

    # 2. Check Core Dependencies
    all_core_ok = True
    print("\n--- Core Runtime & Cryptographic Packages ---")
    for pkg_name, desc in REQUIRED_PACKAGES:
        try:
            mod = importlib.import_module(pkg_name)
            ver = getattr(mod, "__version__", "Installed")
            print(f"  [PASS] {pkg_name:<16} (v{ver:<10}) - {desc}")
        except ImportError as e:
            print(f"  [FAIL] {pkg_name:<16} NOT FOUND      - {desc}")
            all_core_ok = False

    # 3. Check Checkpoint Files & External SE Weights (Finding H01)
    import hashlib
    def _sha256(p: Path) -> str:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest()

    print("\n--- Neural Model Checkpoints & Audio Assets ---")
    checkpoints = [
        ("clean_best_watermark_model.pt", PROJECT_ROOT / "clean_best_watermark_model.pt", True, None),
        ("neural_se_model_checkpoint.pt", PROJECT_ROOT / "neural_se_model_checkpoint.pt", True, None),
        (
            "models/external_se/meta_denoiser_dns64_state.pt",
            PROJECT_ROOT / "models" / "external_se" / "meta_denoiser_dns64_state.pt",
            True,
            "66a1bdc102d5ca4e0df0fe4b612c78457054f7ce42769389c16f582a34fa9e20",
        ),
        (
            "models/external_se/metricgan_plus_voicebank/enhance_model.ckpt",
            PROJECT_ROOT / "models" / "external_se" / "metricgan_plus_voicebank" / "enhance_model.ckpt",
            True,
            "147bfb866bac8264603546e035bf283370e716ed2f4b7412d308d2bcee88304f",
        ),
        (
            "models/external_se/metricgan_plus_voicebank/hyperparams.yaml",
            PROJECT_ROOT / "models" / "external_se" / "metricgan_plus_voicebank" / "hyperparams.yaml",
            True,
            None,
        ),
        ("test_synth.wav", PROJECT_ROOT / "test_synth.wav", False, None),
    ]

    for name, path, is_critical, expected_sha in checkpoints:
        if not path.exists():
            # Check fallback in SecureAudio_Pro_v2.0
            fallback = PROJECT_ROOT / "SecureAudio_Pro_v2.0" / name
            if fallback.exists():
                path = fallback

        if path.exists():
            size_mb = path.stat().st_size / (1024 * 1024)
            actual_sha = _sha256(path)
            if expected_sha and actual_sha != expected_sha:
                print(f"  [FAIL] {name:<48} SHA-256 MISMATCH ({actual_sha[:12]}.. != {expected_sha[:12]}..)")
                all_core_ok = False
            else:
                print(f"  [PASS] {name:<48} Present ({size_mb:.2f} MB, sha256={actual_sha[:12]}..)")
        else:
            status = "[FAIL]" if is_critical else "[WARN]"
            print(f"  {status} {name:<48} NOT FOUND at {path}")
            if is_critical:
                all_core_ok = False

    print("-" * 70)
    if all_core_ok:
        print("[SUCCESS] All required core dependencies and checkpoints are verified!")
        print("          The system is ready for full benchmark execution and GUI launch.")
        return 0
    else:
        print("[ERROR] Missing required dependencies or model weights.")
        print("        Please run: python -m pip install -r requirements.txt")
        return 1

if __name__ == "__main__":
    sys.exit(main())
