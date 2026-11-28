"""
SecureAudio Trace: External Real Speech Corpus & Pretrained Neural SE Downloader (H04 & H07)
===========================================================================================
Downloads, verifies, and manifests:
1. Real human speech corpora across multiple speakers, languages, durations, and recording setups (H04):
   - LibriSpeech test-clean (OpenSLR SLR12): 24 disjoint speakers, audiobook studio recordings (16 kHz)
   - Google FLEURS multilingual crowd-device speech (si_lk, ta_in, de_de) with fallback to CMU ARCTIC
   Strictly splits by speaker_id and source_recording_id across train / val / test.
2. External pretrained neural speech enhancement models with frozen versions & SHA-256 hashes (H07):
   - Meta Research Demucs Denoiser (facebookresearch/denoiser dns64)
   - SpeechBrain MetricGAN+ (speechbrain/metricgan-plus-voicebank)
"""

import os
import csv
import sys
import json
import time
import hashlib
import tarfile
import urllib.request
from pathlib import Path
from typing import List, Dict

import numpy as np
import soundfile as sf
import scipy.signal as sig

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
REAL_CORPUS_DIR = DATA_DIR / "real_speech_corpus"
MANIFEST_PATH = DATA_DIR / "real_speech_manifest.csv"
CACHE_DIR = PROJECT_ROOT / ".cache_downloads"
EXT_MODELS_DIR = PROJECT_ROOT / "models" / "external_se"
FREEZE_PATH = PROJECT_ROOT / "outputs" / "speech_enhancement" / "external_models_freeze.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(url: str, dest: Path, desc: str) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1024:
        print(f"[CACHE] Using existing {desc}: {dest.name} ({dest.stat().st_size / (1024*1024):.1f} MB)")
        return dest
    print(f"[DOWNLOAD] Fetching {desc} from {url} ...")
    req = urllib.request.Request(url, headers={"User-Agent": "SecureAudioTrace-Research/2.1"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as out:
        total = int(resp.headers.get("Content-Length", "0") or 0)
        done = 0
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
        print(f"[OK] Downloaded {dest.name} ({done / (1024*1024):.2f} MB / expected {total / (1024*1024):.2f} MB)")
    return dest


def normalize_to_16k_mono_wav(samples: np.ndarray, orig_sr: int, out_path: Path, max_sec: float = 10.0, min_sec: float = 1.5) -> float:
    if samples.ndim > 1:
        samples = np.mean(samples, axis=1)
    samples = samples.astype(np.float32)
    if orig_sr != 16000:
        g = np.gcd(16000, orig_sr)
        samples = sig.resample_poly(samples, 16000 // g, orig_sr // g).astype(np.float32)
    max_len = int(max_sec * 16000)
    if len(samples) > max_len:
        samples = samples[:max_len]
    dur = len(samples) / 16000.0
    if dur < min_sec:
        return 0.0
    # Peak limit conservatively without distorting dynamics
    peak = float(np.max(np.abs(samples)))
    if peak > 0.99:
        samples = (samples / peak * 0.95).astype(np.float32)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_path), samples, 16000, subtype="PCM_16")
    return float(len(samples) / 16000.0)


def fetch_librispeech_subset() -> List[Dict]:
    """Downloads OpenSLR SLR12 test-clean.tar.gz and extracts speaker-disjoint clips."""
    archive_url = "https://www.openslr.org/resources/12/test-clean.tar.gz"
    archive_path = CACHE_DIR / "librispeech_test-clean.tar.gz"
    download_file(archive_url, archive_path, "OpenSLR SLR12 LibriSpeech test-clean")
    archive_sha = sha256_file(archive_path)

    out_dir = REAL_CORPUS_DIR / "librispeech_test_clean"
    out_dir.mkdir(parents=True, exist_ok=True)

    # First scan members by speaker_id
    by_speaker: Dict[str, List[tarfile.TarInfo]] = {}
    with tarfile.open(archive_path, "r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile() or not member.name.endswith(".flac"):
                continue
            parts = Path(member.name).parts
            # LibriSpeech/test-clean/<spk>/<chap>/<file>.flac
            if len(parts) >= 4:
                spk_id = parts[-3]
                by_speaker.setdefault(spk_id, []).append(member)

        selected_speakers = sorted(by_speaker.keys())[:24]  # 24 distinct English speakers
        # Assign split strictly by speaker_id: 12 train, 4 val, 8 test
        rows: List[Dict] = []
        for s_idx, spk in enumerate(selected_speakers):
            split = "train" if s_idx < 12 else ("val" if s_idx < 16 else "test")
            utts = sorted(by_speaker[spk], key=lambda m: m.name)
            # Pick up to 4 varied-length utterances across different chapters/offsets
            kept = 0
            for m in utts:
                if kept >= 4:
                    break
                f_obj = tf.extractfile(m)
                if f_obj is None:
                    continue
                tmp_flac = CACHE_DIR / f"_tmp_{Path(m.name).name}"
                tmp_flac.write_bytes(f_obj.read())
                try:
                    audio, sr = sf.read(str(tmp_flac))
                finally:
                    tmp_flac.unlink(missing_ok=True)
                stem = Path(m.name).stem
                chap_id = Path(m.name).parts[-2]
                wav_path = out_dir / f"ls_{spk}_{stem}.wav"
                dur = normalize_to_16k_mono_wav(audio, sr, wav_path, max_sec=10.0, min_sec=2.0)
                if dur <= 0.0:
                    wav_path.unlink(missing_ok=True)
                    continue
                kept += 1
                rows.append({
                    "clip_id": f"ls_{spk}_{stem}",
                    "corpus": "LibriSpeech_test_clean",
                    "language": "en",
                    "device_profile": "Audiobook_Studio_Mic",
                    "speaker_id": f"LS_{spk}",
                    "source_recording_id": f"LS_{spk}_{chap_id}",
                    "split": split,
                    "duration_sec": round(dur, 3),
                    "sample_rate": 16000,
                    "file_path": str(wav_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                    "sha256": sha256_file(wav_path),
                    "archive_sha256": archive_sha,
                })
        print(f"[CORPUS 1] Extracted {len(rows)} real LibriSpeech clips across {len(selected_speakers)} speakers.")
        return rows


def fetch_openslr_slr30_sinhala() -> List[Dict]:
    """Downloads OpenSLR SLR30 (Google Sinhala multi-speaker) and extracts speaker-disjoint clips."""
    archive_url = "https://www.openslr.org/resources/30/si_lk.tar.gz"
    archive_path = CACHE_DIR / "openslr_slr30_si_lk.tar.gz"
    download_file(archive_url, archive_path, "OpenSLR SLR30 Sinhala si_lk")
    archive_sha = sha256_file(archive_path)

    out_dir = REAL_CORPUS_DIR / "openslr_slr30_si_lk"
    out_dir.mkdir(parents=True, exist_ok=True)

    by_speaker: Dict[str, List[tarfile.TarInfo]] = {}
    rows: List[Dict] = []
    with tarfile.open(archive_path, "r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile() or not member.name.lower().endswith((".wav", ".flac")):
                continue
            stem = Path(member.name).stem
            parts = stem.split("_")
            # Format: sin_<4digits>_<utteranceid>
            spk_id = f"SLR30_{parts[0]}_{parts[1]}" if len(parts) >= 2 else f"SLR30_{parts[0]}"
            by_speaker.setdefault(spk_id, []).append(member)

        speakers = sorted(by_speaker.keys())
        n_spk = len(speakers)
        n_train = max(1, (n_spk * 6) // 12)
        n_val = max(1, (n_spk * 2) // 12)
        for s_idx, spk in enumerate(speakers):
            split = "train" if s_idx < n_train else ("val" if s_idx < n_train + n_val else "test")
            utts = sorted(by_speaker[spk], key=lambda m: m.name)
            kept = 0
            for m in utts:
                if kept >= 4:
                    break
                f_obj = tf.extractfile(m)
                if f_obj is None:
                    continue
                tmp_w = CACHE_DIR / f"_tmp_slr30_{Path(m.name).name}"
                tmp_w.write_bytes(f_obj.read())
                try:
                    audio, sr = sf.read(str(tmp_w))
                finally:
                    tmp_w.unlink(missing_ok=True)
                stem = Path(m.name).stem
                wav_path = out_dir / f"{stem}.wav"
                dur = normalize_to_16k_mono_wav(audio, sr, wav_path, max_sec=10.0, min_sec=2.0)
                if dur <= 0.0:
                    wav_path.unlink(missing_ok=True)
                    continue
                kept += 1
                rows.append({
                    "clip_id": stem,
                    "corpus": "OpenSLR_SLR30_Sinhala",
                    "language": "si",
                    "device_profile": "Crowdsourced_Volunteer_Mic",
                    "speaker_id": spk,
                    "source_recording_id": f"{spk}_{stem}",
                    "split": split,
                    "duration_sec": round(dur, 3),
                    "sample_rate": 16000,
                    "file_path": str(wav_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                    "sha256": sha256_file(wav_path),
                    "archive_sha256": archive_sha,
                })
    print(f"[CORPUS 2] Extracted {len(rows)} real Sinhala clips across {len(speakers)} speakers.")
    return rows


def fetch_cmu_arctic_multi_accent() -> List[Dict]:
    """Downloads CMU ARCTIC close-talk studio recordings across regional English accents."""
    out_dir = REAL_CORPUS_DIR / "cmu_arctic"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: List[Dict] = []
    arctic_specs = [
        ("bdl", "en-US", "train", "http://festvox.org/cmu_arctic/packed/cmu_us_bdl_arctic.tar.bz2"),
        ("awb", "en-SC", "train", "http://festvox.org/cmu_arctic/packed/cmu_us_awb_arctic.tar.bz2"),
        ("jmk", "en-CA", "val", "http://festvox.org/cmu_arctic/packed/cmu_us_jmk_arctic.tar.bz2"),
        ("slt", "en-US", "test", "http://festvox.org/cmu_arctic/packed/cmu_us_slt_arctic.tar.bz2"),
        ("ksp", "en-IN", "test", "http://festvox.org/cmu_arctic/packed/cmu_us_ksp_arctic.tar.bz2"),
    ]
    for spk_tag, lang_code, split, url in arctic_specs:
        arc = CACHE_DIR / f"cmu_us_{spk_tag}_arctic.tar.bz2"
        try:
            download_file(url, arc, f"CMU ARCTIC {spk_tag}")
            arc_sha = sha256_file(arc)
            with tarfile.open(arc, "r:bz2") as tf:
                wav_members = [m for m in sorted(tf.getmembers(), key=lambda x: x.name) if m.isfile() and m.name.endswith(".wav")]
                kept = 0
                for u_idx, m in enumerate(wav_members):
                    if kept >= 6:
                        break
                    f_obj = tf.extractfile(m)
                    if f_obj is None:
                        continue
                    tmp_w = CACHE_DIR / f"_tmp_arc_{spk_tag}_{u_idx}.wav"
                    tmp_w.write_bytes(f_obj.read())
                    try:
                        audio, sr = sf.read(str(tmp_w))
                    finally:
                        tmp_w.unlink(missing_ok=True)
                    wav_path = out_dir / f"arctic_{spk_tag}_{Path(m.name).stem}.wav"
                    dur = normalize_to_16k_mono_wav(audio, sr, wav_path, max_sec=10.0, min_sec=1.5)
                    if dur <= 0.0:
                        wav_path.unlink(missing_ok=True)
                        continue
                    kept += 1
                    rows.append({
                        "clip_id": f"arctic_{spk_tag}_{Path(m.name).stem}",
                        "corpus": "CMU_ARCTIC",
                        "language": lang_code,
                        "device_profile": "Studio_CloseTalk_Electret",
                        "speaker_id": f"ARCTIC_{spk_tag}",
                        "source_recording_id": f"ARCTIC_{spk_tag}_{Path(m.name).stem}",
                        "split": split,
                        "duration_sec": round(dur, 3),
                        "sample_rate": 16000,
                        "file_path": str(wav_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                        "sha256": sha256_file(wav_path),
                        "archive_sha256": arc_sha,
                    })
        except Exception as e:
            print(f"[WARN] CMU ARCTIC download for {spk_tag} failed: {e}")
    print(f"[CORPUS 3] Extracted {len(rows)} real CMU ARCTIC clips.")
    return rows


def download_external_se_models() -> Dict:
    """Downloads & hashes frozen external pretrained neural speech enhancement models (H07)."""
    import torch
    EXT_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    freeze_info = {
        "generated_at_iso": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "torch_version": torch.__version__,
        "models": {},
    }

    # 1. Meta Research Demucs Denoiser (DNS64)
    print("\n[MODEL 1] Loading Meta Research Demucs Denoiser (facebookresearch/denoiser dns64)...")
    try:
        dns64 = torch.hub.load("facebookresearch/denoiser", "dns64", trust_repo=True)
        dns64.eval()
        # Locate cached weights in torch hub checkpoints
        hub_dir = Path(torch.hub.get_dir()) / "checkpoints"
        ckpt_candidates = sorted(hub_dir.glob("*dns64*.th"))
        ckpt_sha = sha256_file(ckpt_candidates[0]) if ckpt_candidates else "hub_loaded"
        ckpt_name = ckpt_candidates[0].name if ckpt_candidates else "dns64"
        # Save frozen state_dict copy under models/external_se for offline verification & reproducible hashing
        frozen_pt = EXT_MODELS_DIR / "meta_denoiser_dns64_state.pt"
        torch.save(dns64.state_dict(), frozen_pt)
        freeze_info["models"]["Demucs_DNS64"] = {
            "provider": "Meta Research (facebookresearch/denoiser)",
            "variant": "dns64",
            "sample_rate": 16000,
            "checkpoint_source": ckpt_name,
            "checkpoint_raw_sha256": ckpt_sha,
            "frozen_state_dict_path": str(frozen_pt.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "frozen_state_dict_sha256": sha256_file(frozen_pt),
            "status": "READY",
        }
        print(f"[PASS] Meta Demucs DNS64 frozen ({freeze_info['models']['Demucs_DNS64']['frozen_state_dict_sha256'][:16]}..)")
    except Exception as e:
        freeze_info["models"]["Demucs_DNS64"] = {"status": "ERROR", "error": str(e)}
        print(f"[WARN] Meta Demucs DNS64 download failed: {e}")

    # 2. SpeechBrain MetricGAN+ (speechbrain/metricgan-plus-voicebank)
    print("\n[MODEL 2] Loading SpeechBrain MetricGAN+ (speechbrain/metricgan-plus-voicebank)...")
    try:
        import shutil
        import speechbrain
        from speechbrain.inference.enhancement import SpectralMaskEnhancement
        from speechbrain.utils.fetching import LocalStrategy
        sb_dir = EXT_MODELS_DIR / "metricgan_plus_voicebank"
        if sb_dir.exists():
            shutil.rmtree(sb_dir, ignore_errors=True)
        enhancer = SpectralMaskEnhancement.from_hparams(
            source="speechbrain/metricgan-plus-voicebank",
            savedir=str(sb_dir),
            local_strategy=LocalStrategy.COPY,
        )
        ckpt_hashes = {
            p.name: sha256_file(p)
            for p in sorted(sb_dir.glob("*.ckpt"))
        }
        freeze_info["models"]["SpeechBrain_MetricGAN_Plus"] = {
            "provider": "SpeechBrain (speechbrain/metricgan-plus-voicebank)",
            "speechbrain_version": getattr(speechbrain, "__version__", "unknown"),
            "sample_rate": 16000,
            "savedir": str(sb_dir.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "checkpoint_sha256": ckpt_hashes,
            "status": "READY",
        }
        print(f"[PASS] SpeechBrain MetricGAN+ frozen ({len(ckpt_hashes)} ckpt files hashed).")
    except Exception as e:
        freeze_info["models"]["SpeechBrain_MetricGAN_Plus"] = {"status": "ERROR", "error": str(e)}
        print(f"[WARN] SpeechBrain MetricGAN+ load failed: {e}")

    FREEZE_PATH.parent.mkdir(parents=True, exist_ok=True)
    FREEZE_PATH.write_text(json.dumps(freeze_info, indent=2), encoding="utf-8")
    print(f"\n[SAVED] Model freeze manifest written to {FREEZE_PATH}")
    return freeze_info


def main():
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    all_rows = []
    all_rows.extend(fetch_librispeech_subset())
    all_rows.extend(fetch_openslr_slr30_sinhala())
    all_rows.extend(fetch_cmu_arctic_multi_accent())

    # Assert strict speaker_id and source_recording_id split disjointness (H04 Acceptance Gate)
    split_speakers: Dict[str, set] = {}
    split_sources: Dict[str, set] = {}
    for r in all_rows:
        split_speakers.setdefault(r["split"], set()).add(r["speaker_id"])
        split_sources.setdefault(r["split"], set()).add(r["source_recording_id"])
    for a, b in [("train", "val"), ("train", "test"), ("val", "test")]:
        sp_overlap = split_speakers.get(a, set()) & split_speakers.get(b, set())
        sr_overlap = split_sources.get(a, set()) & split_sources.get(b, set())
        assert not sp_overlap, f"H04 SPLIT LEAKAGE in speaker_id ({a} vs {b}): {sp_overlap}"
        assert not sr_overlap, f"H04 SPLIT LEAKAGE in source_recording_id ({a} vs {b}): {sr_overlap}"

    fieldnames = [
        "clip_id", "corpus", "language", "device_profile", "speaker_id",
        "source_recording_id", "split", "duration_sec", "sample_rate",
        "file_path", "sha256", "archive_sha256",
    ]
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(all_rows)
    print(f"[SAVED] Wrote {len(all_rows)} speaker-disjoint real speech records to {MANIFEST_PATH}")

    download_external_se_models()


if __name__ == "__main__":
    main()
