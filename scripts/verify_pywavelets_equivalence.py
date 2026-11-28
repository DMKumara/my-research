"""
Cross-Version PyWavelets (1.8.0 vs 1.10.0) Empirical Equivalence Verifier (Finding M01).

Runs 5 held-out real-speech recordings across 3 corpora (`LibriSpeech`, `Sinhala SLR30`,
`CMU ARCTIC`) in two completely isolated virtual environments:
  - `outputs/.venv_pywt_180/Scripts/python.exe` (`PyWavelets==1.8.0`)
  - `outputs/.venv_pywt_110/Scripts/python.exe` (`PyWavelets==1.10.0`)

Records for each environment:
  - Exact downloaded wheel filename & SHA-256 digest
  - `pip show PyWavelets` output
  - `importlib.metadata.version('PyWavelets')`
  - `pywt.__version__` and `pywt.__file__`
  - Compiled C-extension (`_pywt*.pyd`) path & SHA-256 digest

Measures across all 5 held-out recordings:
  - Max absolute difference in `db4` filter bank coefficients (`dec_lo`, `dec_hi`, `rec_lo`, `rec_hi`)
  - Max absolute difference in Level-3 DWT subbands (`cA3`, `cD3`, `cD2`, `cD1`)
  - Max absolute difference in embedded watermarked waveform (`wm_audio`)
  - Exact differences in `SNR (dB)`, `PESQ-WB`, `STOI`, `Z_max` (keyed), and `Z_max` (wrong-key)

Writes:
  - `outputs/pywavelets_version_equivalence_report.json`
  - `outputs/pywavelets_version_equivalence.log`
"""

from __future__ import annotations

import datetime
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
TEST_WAVS = [
    "data/real_speech_corpus/librispeech_test_clean/ls_3729_3729-6852-0000.wav",
    "data/real_speech_corpus/librispeech_test_clean/ls_3729_3729-6852-0001.wav",
    "data/real_speech_corpus/openslr_slr30_si_lk/sin_6314_0000039087.wav",
    "data/real_speech_corpus/openslr_slr30_si_lk/sin_6314_0052553467.wav",
    "data/real_speech_corpus/cmu_arctic/arctic_slt_arctic_a0001.wav",
]
OUT_JSON = ROOT / "outputs" / "pywavelets_version_equivalence_report.json"
OUT_LOG = ROOT / "outputs" / "pywavelets_version_equivalence.log"

WORKER_CODE = """
import hashlib, importlib.metadata, json, subprocess, sys
from pathlib import Path
import numpy as np
import pywt
import pywt._extensions._pywt as _pywt_ext
import soundfile as sf

root = Path(sys.argv[1])
out_dir = Path(sys.argv[2])
wav_rels = json.loads(sys.argv[3])
sys.path.insert(0, str(root))
import watermark_engine as we

dist = importlib.metadata.distribution("PyWavelets")
meta_file = Path(dist._path) / "METADATA"
ext_path = Path(_pywt_ext.__file__)
pip_show = subprocess.run(
    [sys.executable, "-m", "pip", "show", "PyWavelets"],
    capture_output=True, text=True, encoding="utf-8"
).stdout.strip()

w = pywt.Wavelet("db4")
np.savez(
    out_dir / "filter_bank.npz",
    dec_lo=np.array(w.dec_lo, dtype=np.float64),
    dec_hi=np.array(w.dec_hi, dtype=np.float64),
    rec_lo=np.array(w.rec_lo, dtype=np.float64),
    rec_hi=np.array(w.rec_hi, dtype=np.float64),
)

clips = []
for idx, rel in enumerate(wav_rels):
    audio, sr = sf.read(str(root / rel), dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    cA3, cD3, cD2, cD1 = pywt.wavedec(audio, "db4", level=3)
    key = "PyWtEquivTestKey_2026"
    wrong_key = "PyWtEquivWrongKey_2026"
    wm_audio, _ = we.embed_hybrid(audio, key, strength=0.010)
    m = we.compute_signal_metrics(audio, wm_audio, sr=sr)
    det_ok = we.extract_hybrid(wm_audio, key, threshold=we.CALIBRATED_DETECTION_THRESHOLD)
    det_no = we.extract_hybrid(wm_audio, wrong_key, threshold=we.CALIBRATED_DETECTION_THRESHOLD)
    np.savez(
        out_dir / f"clip_{idx}.npz",
        cA3=cA3.astype(np.float64),
        cD3=cD3.astype(np.float64),
        cD2=cD2.astype(np.float64),
        cD1=cD1.astype(np.float64),
        wm_audio=wm_audio.astype(np.float64),
    )
    clips.append({
        "wav": rel,
        "snr_db": float(m["snr_db"]),
        "pesq_wb": float(m["pesq_wb"]),
        "stoi": float(m["stoi"]),
        "z_keyed": float(det_ok["z_max"]),
        "z_wrong_key": float(det_no["z_max"]),
    })

out = {
    "python_executable": str(Path(sys.executable).resolve()),
    "dist_version": dist.version,
    "pywt_version_attr": pywt.__version__,
    "pywt_file": str(Path(pywt.__file__).resolve()),
    "c_ext_file": str(ext_path.resolve()),
    "c_ext_sha256": hashlib.sha256(ext_path.read_bytes()).hexdigest(),
    "dist_metadata_sha256": hashlib.sha256(meta_file.read_bytes()).hexdigest() if meta_file.exists() else "",
    "pip_show": pip_show,
    "clips": clips,
}
print("PYWT_VENV_JSON:" + json.dumps(out))
"""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run_in_venv(venv_python: Path, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        [str(venv_python), "-c", WORKER_CODE, str(ROOT), str(out_dir), json.dumps(TEST_WAVS)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert res.returncode == 0, f"Venv worker failed ({venv_python}):\n{res.stdout}\n{res.stderr}"
    line = [l for l in res.stdout.splitlines() if l.startswith("PYWT_VENV_JSON:")][0]
    return json.loads(line.split("PYWT_VENV_JSON:", 1)[1])


def main() -> int:
    venv180_py = ROOT / "outputs" / ".venv_pywt_180" / "Scripts" / "python.exe"
    venv110_py = ROOT / "outputs" / ".venv_pywt_110" / "Scripts" / "python.exe"
    wheel_dir = ROOT / "outputs" / ".wheel_check"
    assert venv180_py.exists() and venv110_py.exists(), "Isolated PyWavelets venvs missing"

    w180 = sorted(wheel_dir.glob("pywavelets-1.8.0*.whl"))[0]
    w110 = sorted(wheel_dir.glob("pywavelets-1.10.0*.whl"))[0]

    with tempfile.TemporaryDirectory(prefix="pywt_venv_cmp_") as td:
        td_p = Path(td)
        d180 = _run_in_venv(venv180_py, td_p / "v180")
        d110 = _run_in_venv(venv110_py, td_p / "v110")

        assert d180["dist_version"] == "1.8.0"
        assert d110["dist_version"] == "1.10.0"
        assert d180["c_ext_sha256"] != d110["c_ext_sha256"]

        d180["wheel_filename"] = w180.name
        d180["wheel_sha256"] = _sha256(w180)
        d110["wheel_filename"] = w110.name
        d110["wheel_sha256"] = _sha256(w110)

        with np.load(td_p / "v180" / "filter_bank.npz") as f180, np.load(td_p / "v110" / "filter_bank.npz") as f110:
            max_filter_diff = float(
                max(np.max(np.abs(f180[k] - f110[k])) for k in ("dec_lo", "dec_hi", "rec_lo", "rec_hi"))
            )

        per_clip_comparisons = []
        max_cA3 = max_cD3 = max_cD2 = max_cD1 = max_wm = 0.0
        for idx, (c180, c110) in enumerate(zip(d180["clips"], d110["clips"])):
            with np.load(td_p / "v180" / f"clip_{idx}.npz") as a180, np.load(td_p / "v110" / f"clip_{idx}.npz") as a110:
                dcA3 = float(np.max(np.abs(a180["cA3"] - a110["cA3"])))
                dcD3 = float(np.max(np.abs(a180["cD3"] - a110["cD3"])))
                dcD2 = float(np.max(np.abs(a180["cD2"] - a110["cD2"])))
                dcD1 = float(np.max(np.abs(a180["cD1"] - a110["cD1"])))
                dwm = float(np.max(np.abs(a180["wm_audio"] - a110["wm_audio"])))
            max_cA3 = max(max_cA3, dcA3)
            max_cD3 = max(max_cD3, dcD3)
            max_cD2 = max(max_cD2, dcD2)
            max_cD1 = max(max_cD1, dcD1)
            max_wm = max(max_wm, dwm)
            per_clip_comparisons.append({
                "wav": c180["wav"],
                "v180_metrics": {k: c180[k] for k in ("snr_db", "pesq_wb", "stoi", "z_keyed", "z_wrong_key")},
                "v110_metrics": {k: c110[k] for k in ("snr_db", "pesq_wb", "stoi", "z_keyed", "z_wrong_key")},
                "max_abs_cD3_diff": dcD3,
                "max_abs_cD2_diff": dcD2,
                "max_abs_wm_waveform_diff": dwm,
                "abs_snr_db_diff": abs(c180["snr_db"] - c110["snr_db"]),
                "abs_pesq_wb_diff": abs(c180["pesq_wb"] - c110["pesq_wb"]),
                "abs_stoi_diff": abs(c180["stoi"] - c110["stoi"]),
                "abs_z_keyed_diff": abs(c180["z_keyed"] - c110["z_keyed"]),
                "abs_z_wrong_key_diff": abs(c180["z_wrong_key"] - c110["z_wrong_key"]),
            })

    ts_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    report = {
        "verification_id": "PYWAVELETS-1.8.0-VS-1.10.0-ISOLATED-VENV-EQUIVALENCE-20261116",
        "timestamp_utc": ts_utc,
        "upstream_version_attr_note": (
            "The official PyPI wheel pywavelets-1.10.0-cp313-cp313-win_amd64.whl sets "
            "pywt.__version__ == '1.8.0' internally in pywt/version.py even in a fresh isolated venv, "
            "while importlib.metadata.version('PyWavelets') and `pip show PyWavelets` report 1.10.0."
        ),
        "num_held_out_recordings_tested": len(TEST_WAVS),
        "wavelet": "db4",
        "dwt_levels": 3,
        "env_isolated_1_8_0": {k: v for k, v in d180.items() if k != "clips"},
        "env_isolated_1_10_0": {k: v for k, v in d110.items() if k != "clips"},
        "global_max_abs_differences": {
            "db4_filter_bank": max_filter_diff,
            "cA3": max_cA3,
            "cD3": max_cD3,
            "cD2": max_cD2,
            "cD1": max_cD1,
            "watermarked_waveform": max_wm,
        },
        "per_clip_comparisons": per_clip_comparisons,
        "within_1e_7_tolerance": bool(max(max_filter_diff, max_cA3, max_cD3, max_cD2, max_cD1, max_wm) < 1e-7),
    }

    log_lines = [
        "==============================================================================",
        "PYWAVELETS 1.8.0 VS 1.10.0 ISOLATED-VENV MULTI-CLIP EQUIVALENCE (FINDING M01)",
        f"Timestamp (UTC): {ts_utc}",
        f"Held-Out Clips : {len(TEST_WAVS)} recordings across LibriSpeech, Sinhala SLR30, CMU ARCTIC",
        "==============================================================================",
        f"[VENV 1.8.0 ] wheel={w180.name} (SHA256={d180['wheel_sha256']})",
        f"               pywt_file={d180['pywt_file']}",
        f"               c_ext_sha256={d180['c_ext_sha256']} | pywt.__version__={d180['pywt_version_attr']}",
        f"[VENV 1.10.0] wheel={w110.name} (SHA256={d110['wheel_sha256']})",
        f"               pywt_file={d110['pywt_file']}",
        f"               c_ext_sha256={d110['c_ext_sha256']} | pywt.__version__={d110['pywt_version_attr']}",
        f"Note: {report['upstream_version_attr_note']}",
        f"Global Max |diff| filter_bank={max_filter_diff:.3e}, cA3={max_cA3:.3e}, cD3={max_cD3:.3e}, cD2={max_cD2:.3e}, wm_waveform={max_wm:.3e}",
        f"Within < 1e-7 across all {len(TEST_WAVS)} clips: {report['within_1e_7_tolerance']}",
    ]
    log_text = "\n".join(log_lines) + "\n"
    print(log_text)
    OUT_LOG.write_text(log_text, encoding="utf-8")
    OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
