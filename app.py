import uuid
import time
import gradio as gr
import torch
import torch.nn as nn
from torchvision import models
from torchvision.models import ResNet18_Weights
import os
from pydub import AudioSegment
import numpy as np
import soundfile as sf
import hashlib
import matplotlib.pyplot as plt
import pywt
import scipy.fft as fft
import scipy.signal as signal
import torchaudio
import subprocess
from pesq import pesq
from pystoi import stoi

# 1. Device Setup
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# Import Cryptographic Modules (PRF & Genesis Provenance - Addresses Issues H03 & C01)
import sys
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import crypto_prf as cprf
import crypto_provenance as cp
import watermark_engine as we

# Empirically calibrated M=6 multi-hypothesis threshold (Z_dct + 5 pitch-shift sync hypotheses;
# primary held-out FP = 1/5,400 = 0.0185%, 95% Wilson CI [0.0033%, 0.1048%] — upper CI slightly > 0.1% target, H08)
CALIBRATED_DETECTION_THRESHOLD = we.CALIBRATED_DETECTION_THRESHOLD

# 2. Key Derivation: Domain-Separated PBKDF2-HMAC-SHA256 + Custom HMAC-SHA256 Counter-Based Bitstream Expansion
# Note: 10,000 PBKDF2 rounds and a minimum 6-character accepted passphrase are prototype security tradeoffs,
# not a production-ready credential guarantee. Prefilled preset keys below are strictly DEMO ONLY.
DEMO_ONLY_PRESET_KEYS = {"SEUSL@2026", "Bob_Hacker@2026", "Hacker_Wrong_Key@999", "Unrelated_Intruder@777"}
DEMO_AUDIO_BASENAMES = {"demo_clean_speech.wav", "demo_alice_watermarked.wav", "demo_bob_overwritten.wav", "test_synth.wav"}


def require_fresh_key_outside_demo(secret_key: str, audio_path=None, allow_demo: bool = False):
    """Requires fresh unique keys in non-demo use; rejects DEMO ONLY preset passphrases on non-demo audio."""
    cleaned = (secret_key or "").strip()
    if cleaned in DEMO_ONLY_PRESET_KEYS and not allow_demo:
        base = os.path.basename(str(audio_path or "")).lower()
        if base not in DEMO_AUDIO_BASENAMES:
            raise ValueError(
                "DEMO ONLY passphrase rejected for non-demo audio: prefilled demonstration passphrases "
                "('SEUSL@2026', 'Bob_Hacker@2026') are restricted to DEMO ONLY presets. "
                "Please enter a fresh, unique secret passphrase."
            )
    return cleaned

def generate_secret_watermark(num_samples, secret_key="", strength=1.0):
    if not secret_key or not secret_key.strip():
        raise ValueError("Cryptographic passphrase is strictly required for watermark derivation (Fixes H03).")
    cprf.validate_passphrase(secret_key)
    bipolar = cprf.derive_cryptographic_watermark(num_samples, secret_key.strip(), strength=strength)
    return torch.from_numpy(bipolar).unsqueeze(0)

# 4. Audio Preprocessing
def get_clean_waveform(audio_path, target_sr=16000, duration=5):
    audio = AudioSegment.from_file(audio_path)
    if audio.channels > 1:
        audio = audio.set_channels(1)
    if audio.frame_rate != target_sr:
        audio = audio.set_frame_rate(target_sr)
    
    samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
    samples = samples / 32768.0 
    waveform = torch.tensor(samples).unsqueeze(0)
    
    num_samples_target = target_sr * duration
    if waveform.shape[1] > num_samples_target: 
        waveform = waveform[:, :num_samples_target]
    else: 
        waveform = torch.nn.functional.pad(waveform, (0, num_samples_target - waveform.shape[1]))
    return waveform.to(device)

# 5. Feature Extraction (Dual-Channel STFT: Magnitude + Phase)
def get_features_for_model(waveform):
    window = torch.hann_window(512).to(device)
    stft = torch.stft(waveform, n_fft=512, hop_length=256, window=window, return_complex=True)
    return torch.cat([torch.abs(stft), torch.angle(stft)], dim=0).unsqueeze(0)

# 6. Dual-Channel AI Model Definition
class ResearchWatermarkDetector(nn.Module):
    def __init__(self):
        super(ResearchWatermarkDetector, self).__init__()
        self.resnet = models.resnet18(weights=None)
        self.resnet.conv1 = nn.Conv2d(2, 64, kernel_size=7, stride=2, padding=3, bias=False)
        self.features = nn.Sequential(*list(self.resnet.children())[:-2])
        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))
        self.dropout = nn.Dropout(0.3)
        self.fc = nn.Linear(512, 2)
        
    def forward(self, x):
        x = self.features(x)
        x = self.avgpool(x)
        x = torch.flatten(x, 1)
        x = self.dropout(x)
        return self.fc(x)

# 7. Load Trained Model (Fail-Closed Architecture - Addresses Issue M02)
model = ResearchWatermarkDetector().to(device)
ai_model_loaded = False
model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clean_best_watermark_model.pt')
try:
    if os.path.exists(model_path):
        model.load_state_dict(torch.load(model_path, map_location=device, weights_only=True))
        model.eval()
        ai_model_loaded = True
        print("[OK] AI Watermark Detector checkpoint successfully loaded.")
    else:
        print("[FAIL-CLOSED] Model checkpoint clean_best_watermark_model.pt not found. AI tab disabled.")
except Exception as e:
    print(f"[FAIL-CLOSED] Error loading model checkpoint: {e}")

# 8. Embedding Engine (Multi-Domain: Canonical Hybrid Sync+cD3, DWT, Time-Domain)
def embed_audio_signal(waveform_np, secret_key, strength=0.010, domain="Hybrid DWT-DCT"):
    key = (secret_key or "").strip()
    cprf.validate_passphrase(key)
    if "DWT-DCT" in domain or "Hybrid" in domain:
        watermarked, _ = we.embed_hybrid(waveform_np, key, strength=float(strength))
        return watermarked
    elif "DWT" in domain:
        return we.embed_cd1(waveform_np, key, strength=float(strength))
    else:
        return we.embed_time_domain(waveform_np, key, strength=float(strength))

# 9. Embedding Process (Creator Side)
def process_embedding(audio_path, secret_key, strength, domain):
    if audio_path is None: 
        return None, "", None, None, ""
    if not secret_key: 
        raise gr.Error("කරුණාකර රහස් යතුරක් (Password) ලබා දෙන්න.")
    if secret_key.strip() in DEMO_ONLY_PRESET_KEYS and os.path.basename(str(audio_path)).lower() not in DEMO_AUDIO_BASENAMES:
        raise gr.Error("DEMO ONLY passphrase detected! Prefilled demonstration keys are restricted to DEMO ONLY presets. Please enter a fresh, unique passphrase for non-demo audio.")
    
    try:
        waveform = get_clean_waveform(audio_path)
        orig_np = waveform.squeeze().cpu().numpy()
        
        # Apply Selected Embedding Domain
        watermarked_np = embed_audio_signal(orig_np, secret_key, strength, domain)
        noise = watermarked_np - orig_np
        noise_power = np.mean(noise**2)
        
        # 1. SNR Calculation
        if noise_power > 0:
            snr = float(10 * np.log10(np.mean(orig_np**2) / noise_power))
        else:
            snr = 99.99
            
        # 2. STOI Intelligibility Score (0.0 to 1.0, No fake score fallback - Fixes C03)
        try:
            stoi_score = float(stoi(orig_np, watermarked_np, 16000, extended=False))
        except Exception:
            stoi_score = None
            
        # 3. PESQ Perceptual Speech Quality Score (1.0 to 4.5, No fake score fallback - Fixes C03)
        try:
            pesq_score = float(pesq(16000, orig_np, watermarked_np, 'wb'))
        except Exception:
            pesq_score = None
        
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_outputs")
        os.makedirs(out_dir, exist_ok=True)
        unique_id = f"{int(time.time())}_{uuid.uuid4().hex[:6]}"
        session_output_path = os.path.join(out_dir, f"watermarked_{unique_id}.wav")
        sf.write(session_output_path, watermarked_np, 16000)
        # Also maintain primary output for seamless downstream pipeline usage
        # Session-isolated unique path (Fixes M01: No global mutable output collision)
        output_path = session_output_path
        
        # Dynamic Badges
        pesq_str = f"{pesq_score:.2f} / 4.50" if pesq_score is not None else "N/A (Calculation Error)"
        stoi_str = f"{stoi_score:.4f} / 1.0000" if stoi_score is not None else "N/A (Calculation Error)"
        pesq_badge = "🌟 විශිෂ්ටයි (Studio Quality - Imperceptible)" if (pesq_score and pesq_score >= 4.2) else ("🟢 හොඳයි (High Quality)" if (pesq_score and pesq_score >= 3.8) else "🟡 මධ්‍යස්ථයි (Fair)")
        stoi_badge = "🌟 උපරිම පැහැදිලි බව (Crystal Clear)" if (stoi_score and stoi_score >= 0.98) else ("🟢 ඉහළ අවබෝධ්‍යතාවය (High)" if (stoi_score and stoi_score >= 0.90) else "🔴 දුර්වලයි (Degraded)")
        snr_badge = "🌟 ඉතා පැහැදිලි (High Steganography)" if snr >= 30.0 else ("🟢 සාමාන්‍ය (Acceptable)" if snr >= 20.0 else "🟡 ඝෝෂාකාරී (Noisy)")
        
        quality_scorecard = f"""
        <div style="background-color: #f8f9fa; border: 1px solid #e9ecef; border-radius: 8px; padding: 14px; margin-bottom: 10px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-weight: bold; color: #2c3e50;">🎯 PESQ (ITU-T P.862 Quality):</span>
                <span style="background-color: #27ae60; color: white; padding: 3px 10px; border-radius: 12px; font-weight: bold; font-size: 0.9rem;">{pesq_str}</span>
            </div>
            <p style="margin: 0 0 10px 0; font-size: 0.85rem; color: #555;">{pesq_badge}</p>
            
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-weight: bold; color: #2c3e50;">🗣️ STOI (Speech Intelligibility):</span>
                <span style="background-color: #2980b9; color: white; padding: 3px 10px; border-radius: 12px; font-weight: bold; font-size: 0.9rem;">{stoi_str}</span>
            </div>
            <p style="margin: 0 0 10px 0; font-size: 0.85rem; color: #555;">{stoi_badge}</p>
            
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-weight: bold; color: #2c3e50;">📊 SNR (Signal-to-Noise Ratio):</span>
                <span style="background-color: #8e44ad; color: white; padding: 3px 10px; border-radius: 12px; font-weight: bold; font-size: 0.9rem;">{snr:.2f} dB</span>
            </div>
            <p style="margin: 0; font-size: 0.85rem; color: #555;">{snr_badge}</p>
        </div>
        """
        
        # 3-Panel Spectrogram: Original, Watermarked, Residual
        domain_label = "Hybrid DWT-DCT" if "DWT-DCT" in domain else ("DWT Wavelet" if "DWT" in domain else "Time-Domain")
        fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14, 3.8))
        
        ax1.specgram(orig_np, Fs=16000, cmap='magma')
        ax1.set_title("1. Original Audio Spectrogram", fontsize=10, fontweight='bold')
        ax1.set_ylabel("Frequency (Hz)")
        ax1.set_xlabel("Time (s)")
        
        ax2.specgram(watermarked_np, Fs=16000, cmap='magma')
        ax2.set_title(f"2. Watermarked Audio ({domain_label})", fontsize=10, fontweight='bold')
        ax2.set_xlabel("Time (s)")
        
        ax3.specgram(noise, Fs=16000, cmap='viridis')
        ax3.set_title("3. Watermark Residual Signal (|W|)", fontsize=10, fontweight='bold')
        ax3.set_xlabel("Time (s)")
        
        plt.tight_layout()
        
        return session_output_path, quality_scorecard, fig, session_output_path, secret_key
    except Exception as e:
        raise gr.Error(f"Embedding දෝෂයක්: {str(e)}")

# 10. Multi-Domain Correlation Analysis Engine (Wired to Canonical watermark_engine.py)
def analyze_domains(suspect_np, claimed_key):
    N = len(suspect_np)
    key = (claimed_key or "").strip()
    cprf.validate_passphrase(key)

    det_hyb = we.extract_hybrid(suspect_np, key, threshold=CALIBRATED_DETECTION_THRESHOLD)
    z_dct = float(det_hyb["z_max"])
    corr_dct = float(det_hyb["z_dct"] / np.sqrt(max(1, N // 8)))

    z_dwt = float(we.extract_cd1(suspect_np, key))
    corr_dwt = float(z_dwt / np.sqrt(max(1, N // 2)))

    z_time = float(we.extract_time_domain(suspect_np, key))
    corr_time = float(z_time / np.sqrt(max(1, N)))

    domain_scores = {
        "Hybrid DWT-DCT": (corr_dct, z_dct),
        "DWT Wavelet": (corr_dwt, z_dwt),
        "Time-Domain": (corr_time, z_time),
    }

    best_domain = max(domain_scores.keys(), key=lambda k: domain_scores[k][1])
    best_corr, best_z = domain_scores[best_domain]
    matched = bool(best_z >= CALIBRATED_DETECTION_THRESHOLD)
    return best_domain, best_corr, best_z, matched, domain_scores

# 11. Hybrid Multi-Factor Ownership Verification (Verifier Side)
def process_hybrid_verification(audio_path, claimed_key=""):
    if audio_path is None: 
        raise gr.Error("කරුණාකර පරීක්ෂා කළ යුතු ශ්‍රව්‍ය ගොනුවක් ලබා දෙන්න.")
    
    try:
        waveform = get_clean_waveform(audio_path)
        waveform_np = waveform.squeeze().cpu().numpy()
        
        # 1. AI Spectrogram Classification (Fail-Closed - Fixes H05)
        if ai_model_loaded:
            features = get_features_for_model(waveform)
            with torch.no_grad():
                prediction = torch.softmax(model(features), dim=1)
                orig_prob = prediction[0][0].item()
                water_prob = prediction[0][1].item()
            ai_probs = {
                "Passive Probe: Unmarked STFT Baseline (Non-Gating)": orig_prob,
                "Passive Probe: STFT ResNet-18 Anomaly Score (Not Proof of Stealth/Ownership)": water_prob
            }
        else:
            orig_prob, water_prob = 0.5, 0.5
            ai_probs = {
                "AI Model Unavailable (Fail-Closed)": 1.0
            }
        
        has_key = bool(claimed_key and claimed_key.strip())
        
        if has_key:
            best_domain, corr, z_score, key_matched, domain_scores = analyze_domains(waveform_np, claimed_key.strip())
        else:
            best_domain = "N/A"
            corr = 0.0
            z_score = 0.0
            key_matched = False
            domain_scores = {"Hybrid DWT-DCT": (0.0, 0.0), "DWT Wavelet": (0.0, 0.0), "Time-Domain": (0.0, 0.0)}
        
        ai_detected = bool(ai_model_loaded and water_prob >= 0.50)
        
        # 2. Decision Logic (Finding H01, H02, H03, M01 Resolution)
        masked_claimed_key = cprf.mask_secret_key(claimed_key) if has_key else '(නොමැත)'

        if has_key:
            if key_matched:
                verdict_badge = f"✅ ජල සළකුණු සහසම්බන්ධතාව තහවුරු විය ({best_domain} කලාපය)"
                card_color = "#27ae60"
                bg_color = "#eafaf1"
                verdict_text = (
                    f"**සංඛ්‍යානමය සහසම්බන්ධතාව තහවුරු විය (Z-score: {z_score:.2f} >= {CALIBRATED_DETECTION_THRESHOLD:.2f}, r: {corr:.4f})!** "
                    f"`{best_domain}` කලාපයෙන් රහස්‍ය යතුරට අනුරූප සංඥාව සාර්ථකව අනාවරණය විය. "
                    f"(සටහන: ජල සළකුණක් අනාවරණය වීමෙන් තහවුරු වන්නේ අපේක්ෂිත යතුර සමඟ ඇති සංඛ්‍යානමය සහසම්බන්ධතාවය පමණි; "
                    f"නීත්‍යානුකූල හිමිකාරිත්වය තහවුරු කිරීම සඳහා වලංගු ගුප්තකේතන ප්‍රවේණි ලේඛනයක් [Cryptographic Genesis Provenance] අවශ්‍ය වේ.)"
                )
            else:
                card_color = "#c0392b"
                bg_color = "#fdedec"
                if ai_detected:
                    verdict_badge = "⛔ ජල සළකුණ අනාවරණය නොවීය / යතුර නොගැලපේ (Key Mismatch)"
                    verdict_text = (
                        f"**සහසම්බන්ධතාවක් හමු නොවීය!** බාහිර Passive Steganalysis ස්නිෆර් මඟින් විභව විෂමතාවක් පෙන්වුවද, "
                        f"ලබාදුන් රහස්‍ය යතුර (`{masked_claimed_key}`) සඳහා සංඛ්‍යානමය සහසම්බන්ධතාවක් වාර්තා නොවීය "
                        f"(Z-score: {z_score:.2f} < {CALIBRATED_DETECTION_THRESHOLD:.2f}). යතුර වැරදි විය හැක."
                    )
                else:
                    verdict_badge = "⛔ සත්‍යාපනය අසාර්ථකයි (Verification Failed)"
                    verdict_text = (
                        f"**ප්‍රවේශය ප්‍රතික්ෂේපයි!** ලබාදුන් රහස්‍ය යතුර (`{masked_claimed_key}`) මෙම ශ්‍රව්‍ය ගොනුවට "
                        f"නොගැලපේ (Z-score: {z_score:.2f} < {CALIBRATED_DETECTION_THRESHOLD:.2f}, Correlation: {corr:.5f} - Baseline Noise). "
                        f"මෙම ශ්‍රව්‍ය ගොනුවේ අදාළ යතුරට අනුරූප ජල සළකුණක් නොමැත."
                    )
        else:
            if ai_detected:
                verdict_badge = "ℹ️ විභව සංඥා විෂමතාවක් අනාවරණය විය (Passive Steganalysis Probe)"
                card_color = "#d35400"
                bg_color = "#fef5e7"
                verdict_text = (
                    "බාහිර ස්ටෙගනැලිසිස් ස්නිෆර් මඟින් සැකකටයුතු විෂමතාවක් නිරීක්ෂණය විය (Covertness Probe Score >= 0.50). "
                    "නියමිත ජල සළකුණු සත්‍යාපනය සඳහා කරුණාකර **අනුරූප රහස්‍ය යතුර (Secret Key)** ඇතුළත් කරන්න."
                )
            else:
                verdict_badge = "ℹ️ විෂමතාවක් හමු නොවීය (Passive Sniffer: Baseline Clean)"
                card_color = "#2980b9"
                bg_color = "#ebf5fb"
                verdict_text = "බාහිර ස්ටෙගනැලිසිස් ස්නිෆර් මඟින් කිසිදු සංඥා විෂමතාවක් හඳුනාගෙන නොමැත. සත්‍යාපනය සඳහා රහස්‍ය යතුරක් අවශ්‍ය වේ."
        
        verdict_html = f"""
        <div style="border-left: 6px solid {card_color}; background-color: {bg_color}; padding: 15px; border-radius: 6px; margin-bottom: 10px;">
            <h3 style="color: {card_color}; margin: 0 0 8px 0; font-size: 1.15rem;">{verdict_badge}</h3>
            <p style="margin: 0; color: #2c3e50; font-size: 0.95rem; line-height: 1.4;">{verdict_text}</p>
        </div>
        """
        
        # 3. Diagnostic Report
        # 3. Diagnostic Report (Masked Key - Fixes H09)
        masked_claimed_key = cprf.mask_secret_key(claimed_key) if has_key else '(ලබා දී නොමැත)'
        key_report = (
            f"### 🔑 බහු-ක්ෂේත්‍ර ක්‍රිප්ටෝග්‍රැෆික් විශ්ලේෂණය\n"
            f"- **පරීක්ෂා කළ යතුර:** `{masked_claimed_key}`\n"
            f"- **හඳුනාගත් ක්ෂේත්‍රය (Best Domain):** `{best_domain}`\n"
            f"- **උපරිම Pearson Correlation ($r$):** `{corr:.6f}`\n"
            f"- **Statistical $Z$-Score:** `{z_score:.2f}` (Calibrated $M=6$ Threshold: $\\ge {CALIBRATED_DETECTION_THRESHOLD:.2f}$; primary held-out FP `1/5,400 = 0.0185%`, 95% Wilson CI `[0.0033%, 0.1048%]`)\n"
            f"- **සංඛ්‍යානමය හඳුනාගැනීමේ තත්ත්වය:** `{'Statistical Detection Pass (Z >= 4.05 — not standalone legal ownership proof)' if key_matched else ('නොගැලපේ (Baseline Noise, Z < 4.05)' if has_key else 'N/A')}`\n"
            f"- **DWT-DCT Z-Score:** `{domain_scores['Hybrid DWT-DCT'][1]:.2f}` | **DWT Z-Score:** `{domain_scores['DWT Wavelet'][1]:.2f}` | **Time Z-Score:** `{domain_scores['Time-Domain'][1]:.2f}`"
        )
        
        # 4. Multi-Domain Diagnostic Plot
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 3.8))
        
        # Plot 1: Passive Steganalysis Covertness Probe (Never an ownership detector - H06)
        classes = ['Passive Baseline\n(Unmarked)', 'Spectral Anomaly\n(Covertness Probe)']
        probs = [orig_prob, water_prob]
        colors = ['#3498db', '#2ecc71'] if orig_prob > water_prob else ['#95a5a6', '#e74c3c']
        ax1.bar(classes, probs, color=colors, width=0.45)
        ax1.set_ylim(0, 1.05)
        ax1.set_ylabel('Probability Score')
        ax1.set_title('Passive Steganalysis Sniffer (Covertness Probe)', fontsize=10, fontweight='bold')
        for i, p in enumerate(probs):
            ax1.text(i, p + 0.02, f"{p*100:.1f}%", ha='center', fontweight='bold', fontsize=9)
            
        # Plot 2: Domain Z-Scores (Calibrated Bonferroni Threshold - Fixes H04)
        z_labels = [f'Threshold\n(tau={CALIBRATED_DETECTION_THRESHOLD:.2f})', 'DWT-DCT', 'DWT\nWavelet', 'Time\nDomain']
        z_vals = [
            CALIBRATED_DETECTION_THRESHOLD,
            max(0.0, domain_scores['Hybrid DWT-DCT'][1]),
            max(0.0, domain_scores['DWT Wavelet'][1]),
            max(0.0, domain_scores['Time-Domain'][1])
        ]
        z_colors = ['#f39c12',
                    '#27ae60' if domain_scores['Hybrid DWT-DCT'][1] >= CALIBRATED_DETECTION_THRESHOLD else '#95a5a6',
                    '#2ecc71' if domain_scores['DWT Wavelet'][1] >= CALIBRATED_DETECTION_THRESHOLD else '#95a5a6',
                    '#3498db' if domain_scores['Time-Domain'][1] >= CALIBRATED_DETECTION_THRESHOLD else '#95a5a6']
        ax2.bar(z_labels, z_vals, color=z_colors, width=0.5)
        ax2.set_ylabel('Statistical Z-Score')
        ax2.set_title(f'Authorized Matched-Filter Correlation (Z >= {CALIBRATED_DETECTION_THRESHOLD:.2f})', fontsize=10, fontweight='bold')
        ax2.set_ylim(0, max(6.0, max(z_vals) * 1.15))
        for i, val in enumerate(z_vals):
            ax2.text(i, val + (0.2 if val < 10 else val * 0.04), f"Z={val:.1f}", ha='center', fontweight='bold', fontsize=9)
            
        plt.tight_layout()
        
        return verdict_html, ai_probs, key_report, fig
        
    except Exception as e:
        raise gr.Error(f"හිමිකාරිත්වය පරීක්ෂා කිරීමේ දෝෂයක්: {str(e)}")

# 12. Automated Objective Metrics & Sensitivity Sweep Engine (Tab 3)
def run_fidelity_benchmark(audio_path, test_key, domain):
    if audio_path is None:
        raise gr.Error("කරුණාකර පරීක්ෂා කිරීම සඳහා ශ්‍රව්‍ය ගොනුවක් ලබා දෙන්න.")
    if not test_key:
        test_key = "SEUSL@2026"
        
    try:
        waveform = get_clean_waveform(audio_path)
        orig_np = waveform.squeeze().cpu().numpy()
        
        strengths = [0.005, 0.010, 0.020, 0.035, 0.050]
        snr_vals = []
        stoi_vals = []
        pesq_vals = []
        z_vals = []
        
        for s in strengths:
            w_audio = embed_audio_signal(orig_np, test_key, strength=s, domain=domain)
            noise = w_audio - orig_np
            noise_p = np.mean(noise**2)
            snr_v = float(10 * np.log10(np.mean(orig_np**2) / max(1e-10, noise_p)))
            
            try:
                stoi_v = float(stoi(orig_np, w_audio, 16000, extended=False))
            except Exception:
                stoi_v = None
            try:
                pesq_v = float(pesq(16000, orig_np, w_audio, 'wb'))
            except Exception:
                pesq_v = None
                
            _, _, z_v, _, _ = analyze_domains(w_audio, test_key)
            
            snr_vals.append(snr_v)
            stoi_vals.append(stoi_v)
            pesq_vals.append(pesq_v)
            z_vals.append(z_v)
            
        # Generate Sensitivity Curves Plot
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
        
        # Subplot 1: PESQ & STOI vs Strength
        color_pesq = '#e74c3c'
        color_stoi = '#2980b9'
        
        ax1.plot(strengths, pesq_vals, marker='o', linewidth=2.2, color=color_pesq, label='PESQ (Wideband MOS)')
        ax1.set_xlabel('Watermark Embedding Strength (α)', fontsize=10, fontweight='bold')
        ax1.set_ylabel('PESQ Score (1.0 - 4.5+)', color=color_pesq, fontsize=10, fontweight='bold')
        ax1.tick_params(axis='y', labelcolor=color_pesq)
        ax1.set_ylim(3.5, 4.8)
        ax1.grid(True, linestyle='--', alpha=0.5)
        
        ax1_twin = ax1.twinx()
        ax1_twin.plot(strengths, stoi_vals, marker='s', linewidth=2.2, color=color_stoi, linestyle='--', label='STOI (Intelligibility)')
        ax1_twin.set_ylabel('STOI Intelligibility (0.0 - 1.0)', color=color_stoi, fontsize=10, fontweight='bold')
        ax1_twin.tick_params(axis='y', labelcolor=color_stoi)
        ax1_twin.set_ylim(0.90, 1.005)
        domain_short = "Hybrid DWT-DCT" if "DWT-DCT" in domain else ("DWT Wavelet" if "DWT" in domain else "Time-Domain")
        ax1.set_title(f'Speech Quality vs Strength ({domain_short})', fontsize=10, fontweight='bold')
        
        # Subplot 2: SNR vs Strength
        color_snr = '#27ae60'
        ax2.plot(strengths, snr_vals, marker='^', linewidth=2.2, color=color_snr)
        ax2.axhline(y=30.0, color='#f39c12', linestyle=':', label='High Fidelity Threshold (30 dB)')
        ax2.set_xlabel('Watermark Embedding Strength (α)', fontsize=10, fontweight='bold')
        ax2.set_ylabel('Signal-to-Noise Ratio - SNR (dB)', fontsize=10, fontweight='bold')
        ax2.set_title('Signal-to-Noise Ratio (SNR) Degradation', fontsize=10, fontweight='bold')
        ax2.grid(True, linestyle='--', alpha=0.5)
        ax2.legend(loc='upper right')
        
        plt.tight_layout()
        
        # Build Markdown Table
        table_md = (
            f"### 📋 IEEE ප්‍රමිතිගත සංවේදීතා පරීක්ෂණ දත්ත සටහන ({domain_short})\n\n"
            f"| Strength (α) | SNR (dB) | STOI (Intelligibility) | PESQ (ITU-T P.862) | Z-Score (Key Proof) | Perceptual Verdict |\n"
            f"| :---: | :---: | :---: | :---: | :---: | :--- |\n"
        )
        for i, s in enumerate(strengths):
            verdict = "🌟 Studio Quality (Imperceptible)" if pesq_vals[i] >= 4.5 and snr_vals[i] >= 30.0 else ("🟢 High Quality" if pesq_vals[i] >= 4.2 else "🟡 Acceptable")
            is_pareto = " **(Pareto Optimal)**" if s == 0.010 else ""
            table_md += f"| **{s:.3f}**{is_pareto} | {snr_vals[i]:.2f} dB | {stoi_vals[i]:.4f} | {pesq_vals[i]:.2f} | **{z_vals[i]:.2f}** | {verdict} |\n"
            
        table_md += (
            "\n> [!TIP]\n"
            "> **පර්යේෂණ නිගමනය (Research Recommendation):** ශක්තිය $\\alpha = 0.010$ යනු පර්යේෂණාත්මක Pareto operating point වේ. "
            "එමඟින් held-out real speech utterances ($N=60$) මත මධ්‍යන්‍ය $PESQ = 4.524$, $STOI = 0.9976$ ($60/60 = 100\\%$ STOI $\\ge 0.99$), "
            "සහ primary 3-criterion simultaneous joint pass $42/60$ ($70.0\\%$; standalone detection sub-metric $58/60 = 96.7\\%$) ලබා දෙමින් "
            "calibrated $M=6$ threshold ($\\tau = 4.05$; empirically observed primary held-out FP $1/5{,}400 = 0.0185\\%$, 95% Wilson CI $[0.0033\\%, 0.1048\\%]$ — upper CI slightly above $0.1\\%$ target; "
            "expanded $2\\times 18{,}000$ repeated key trials on overlapping $36 \\subset 90$ clips: $3/18{,}000 = 0.0167\\%$, utterance-cluster CI $[0.0000\\%, 0.0389\\%]$; not a universal family-wise guarantee) "
            "යටතේ සංඛ්‍යානමය ජල සලකුණු හඳුනාගැනීම සිදු කරයි (single-clip synthetic `test_synth.wav` anchor results are benchmarked separately)."
        )
        
        return fig, table_md
        
    except Exception as e:
        raise gr.Error(f"මිණුම් විශ්ලේෂණයේ දෝෂයක්: {str(e)}")

# 12.1 DeepMark Attack Primitives (IEEE Access Benchmark Framework)
def apply_awgn_attack(audio, snr_db):
    sig_power = np.mean(audio**2)
    noise_power = sig_power / (10 ** (snr_db / 10.0))
    noise = np.random.normal(0, np.sqrt(noise_power), len(audio)).astype(np.float32)
    return (audio + noise).astype(np.float32)

def apply_mp3_attack(audio, bitrate="128k"):
    workdir = os.path.dirname(os.path.abspath(__file__))
    tmp_in = os.path.join(workdir, f"tmp_in_{bitrate}.wav")
    tmp_mp3 = os.path.join(workdir, f"tmp_{bitrate}.mp3")
    tmp_out = os.path.join(workdir, f"tmp_out_{bitrate}.wav")
    sf.write(tmp_in, audio, 16000)
    subprocess.run(["ffmpeg", "-y", "-i", tmp_in, "-codec:a", "libmp3lame", "-b:a", bitrate, tmp_mp3], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["ffmpeg", "-y", "-i", tmp_mp3, "-ar", "16000", "-ac", "1", tmp_out], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out_audio, _ = sf.read(tmp_out)
    for p in [tmp_in, tmp_mp3, tmp_out]:
        if os.path.exists(p):
            try: os.remove(p)
            except: pass
    if len(out_audio) > len(audio): out_audio = out_audio[:len(audio)]
    elif len(out_audio) < len(audio): out_audio = np.pad(out_audio, (0, len(audio) - len(out_audio)))
    return out_audio.astype(np.float32)

def apply_resampling_attack(audio, target_sr=8000):
    t_audio = torch.tensor(audio, dtype=torch.float32).unsqueeze(0)
    down = torchaudio.transforms.Resample(16000, target_sr)(t_audio)
    up = torchaudio.transforms.Resample(target_sr, 16000)(down).detach().squeeze().numpy()
    if len(up) > len(audio): up = up[:len(audio)]
    elif len(up) < len(audio): up = np.pad(up, (0, len(audio) - len(up)))
    return up.astype(np.float32)

def apply_lowpass_attack(audio, cutoff=4000):
    sos = signal.butter(5, cutoff, 'lp', fs=16000, output='sos')
    return signal.sosfiltfilt(sos, audio).astype(np.float32)

def apply_amplitude_scale_attack(audio, factor=0.5):
    return (audio * factor).astype(np.float32)

def apply_clipping_attack(audio, percentile=0.8):
    max_val = np.max(np.abs(audio))
    return np.clip(audio, -percentile * max_val, percentile * max_val).astype(np.float32)

def apply_pitch_shift_attack(audio, n_steps=1):
    t_audio = torch.tensor(audio, dtype=torch.float32).unsqueeze(0)
    shifted = torchaudio.transforms.PitchShift(sample_rate=16000, n_steps=n_steps)(t_audio).detach().squeeze().numpy()
    if len(shifted) > len(audio):
        shifted = shifted[:len(audio)]
    elif len(shifted) < len(audio):
        shifted = np.pad(shifted, (0, len(audio) - len(shifted)))
    return shifted.astype(np.float32)

def run_deepmark_attack_suite(audio_path, test_key):
    if not audio_path:
        default_synth = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_synth.wav")
        if os.path.exists(default_synth):
            audio_path = default_synth
        else:
            raise gr.Error("කරුණාකර පරීක්ෂා කිරීම සඳහා ශ්‍රව්‍ය ගොනුවක් ලබා දෙන්න.")
    if not test_key:
        test_key = "SEUSL@2026"

    try:
        waveform = get_clean_waveform(audio_path)
        clean_audio = waveform.squeeze().cpu().numpy()

        attacks = [
            ("No Attack (Clean)", lambda a: a),
            ("AWGN Noise (25 dB)", lambda a: apply_awgn_attack(a, 25.0)),
            ("AWGN Noise (15 dB)", lambda a: apply_awgn_attack(a, 15.0)),
            ("MP3 (192 kbps)", lambda a: apply_mp3_attack(a, "192k")),
            ("MP3 (128 kbps)", lambda a: apply_mp3_attack(a, "128k")),
            ("MP3 (64 kbps)", lambda a: apply_mp3_attack(a, "64k")),
            ("Resample (8 kHz)", lambda a: apply_resampling_attack(a, 8000)),
            ("LPF (4000 Hz)", lambda a: apply_lowpass_attack(a, 4000)),
            ("LPF (3000 Hz)", lambda a: apply_lowpass_attack(a, 3000)),
            ("Volume (0.5x)", lambda a: apply_amplitude_scale_attack(a, 0.5)),
            ("Volume (1.5x)", lambda a: apply_amplitude_scale_attack(a, 1.5)),
            ("Clip (80%)", lambda a: apply_clipping_attack(a, 0.8)),
            ("Pitch (+1 Semi)", lambda a: apply_pitch_shift_attack(a, 1)),
            ("Pitch (-1 Semi)", lambda a: apply_pitch_shift_attack(a, -1)),
        ]

        domains = ["Hybrid DWT-DCT", "DWT Wavelet", "Time-Domain"]
        domain_results = {dom: [] for dom in domains}

        for dom in domains:
            watermarked = embed_audio_signal(clean_audio, test_key, strength=0.010, domain=dom)
            for name, fn in attacks:
                att_audio = fn(watermarked)
                if "DWT-DCT" in dom:
                    coeffs = pywt.wavedec(att_audio, 'db4', level=3)
                    dct_coeffs = fft.dct(coeffs[1], type=2, norm='ortho')
                    N_sub = len(dct_coeffs)
                    s_idx = int(0.1 * N_sub)
                    e_idx = int(0.8 * N_sub)
                    n_b = e_idx - s_idx
                    wm_d = generate_secret_watermark(n_b, test_key, strength=1.0).squeeze().numpy()
                    band = dct_coeffs[s_idx:e_idx]
                    c_b = band - np.mean(band)
                    w_c = wm_d - np.mean(wm_d)
                    norm_c = np.linalg.norm(c_b)
                    norm_w = np.linalg.norm(w_c)
                    r_val = float(np.dot(c_b, w_c) / (norm_c * norm_w)) if norm_c * norm_w > 0 else 0.0
                    z_val = float(r_val * np.sqrt(max(1, n_b - 3)))
                elif "DWT" in dom:
                    coeffs = pywt.wavedec(att_audio, 'db4', level=3)
                    cD3 = coeffs[1]
                    wm_dw = generate_secret_watermark(len(cD3), test_key, strength=1.0).squeeze().numpy()
                    c_dw = cD3 - np.mean(cD3)
                    w_c = wm_dw - np.mean(wm_dw)
                    norm_c = np.linalg.norm(c_dw)
                    norm_w = np.linalg.norm(w_c)
                    r_val = float(np.dot(c_dw, w_c) / (norm_c * norm_w)) if norm_c * norm_w > 0 else 0.0
                    z_val = float(r_val * np.sqrt(max(1, len(cD3) - 3)))
                else:
                    wm_t = generate_secret_watermark(len(att_audio), test_key, strength=1.0).squeeze().numpy()
                    s_c = att_audio - np.mean(att_audio)
                    w_c = wm_t - np.mean(wm_t)
                    norm_c = np.linalg.norm(s_c)
                    norm_w = np.linalg.norm(w_c)
                    r_val = float(np.dot(s_c, w_c) / (norm_c * norm_w)) if norm_c * norm_w > 0 else 0.0
                    z_val = float(r_val * np.sqrt(max(1, len(att_audio) - 3)))

                try:
                    pesq_v = float(pesq(16000, clean_audio, att_audio, 'wb'))
                except Exception:
                    pesq_v = None
                try:
                    stoi_v = float(stoi(clean_audio, att_audio, 16000, extended=False))
                except Exception:
                    stoi_v = None
                diff = att_audio - clean_audio
                dp = np.mean(diff**2)
                snr_v = float(10 * np.log10(np.mean(clean_audio**2) / (dp + 1e-12))) if dp > 0 else 99.0

                domain_results[dom].append({
                    "attack": name, "z_score": z_val, "pesq": pesq_v, "stoi": stoi_v, "snr": snr_v, "survived": (z_val >= CALIBRATED_DETECTION_THRESHOLD)
                })

        attack_names = [a[0] for a in attacks]
        z_dct = [r["z_score"] for r in domain_results["Hybrid DWT-DCT"]]
        z_dwt = [r["z_score"] for r in domain_results["DWT Wavelet"]]
        z_time = [r["z_score"] for r in domain_results["Time-Domain"]]

        x = np.arange(len(attack_names))
        width = 0.26
        fig, ax = plt.subplots(figsize=(13.5, 4.8))
        ax.bar(x - width, z_dct, width, label='Hybrid DWT-DCT (Proposed)', color='#27ae60', alpha=0.9)
        ax.bar(x, z_dwt, width, label='DWT Wavelet (cD3)', color='#2980b9', alpha=0.9)
        ax.bar(x + width, z_time, width, label='Time-Domain (Baseline)', color='#e67e22', alpha=0.7)
        ax.axhline(y=CALIBRATED_DETECTION_THRESHOLD, color='red', linestyle='--', linewidth=1.8, label=f'Calibrated M=6 Threshold (tau = {CALIBRATED_DETECTION_THRESHOLD:.2f}; obs. FP 0.0185%, 95% CI [0.0033%, 0.1048%])')
        ax.axhline(y=0.0, color='black', linewidth=0.6, alpha=0.4)
        ax.set_ylabel('Watermark Detection Z-Score', fontsize=10, fontweight='bold')
        ax.set_title('DeepMark Benchmark: Robustness Comparison Under 14 Signal Distortion Attacks (Alpha = 0.010)', fontsize=11, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(attack_names, rotation=35, ha='right', fontsize=9)
        ax.legend(fontsize=9.5, loc='upper right')
        ax.grid(axis='y', linestyle=':', alpha=0.5)
        plt.tight_layout()

        table_md = (
            "### 📋 DeepMark Audio Watermarking Robustness Benchmark (IEEE Access 2026 Framework)\n\n"
            "| DeepMark Attack | PESQ | STOI | SNR (dB) | Hybrid DWT-DCT Z-Score | DWT Wavelet Z-Score | Time-Domain Z-Score | Robustness Verdict |\n"
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n"
        )
        for i in range(len(attacks)):
            att_name = attacks[i][0]
            item_dct = domain_results["Hybrid DWT-DCT"][i]
            item_dwt = domain_results["DWT Wavelet"][i]
            item_time = domain_results["Time-Domain"][i]
            surv_badge = "🛡️ SURVIVED" if item_dct["survived"] else "⚠️ DESYNC"
            p_str = f"{item_dct['pesq']:.2f}" if item_dct['pesq'] is not None else "N/A"
            s_str = f"{item_dct['stoi']:.3f}" if item_dct['stoi'] is not None else "N/A"
            table_md += f"| **{att_name}** | {p_str} | {s_str} | {item_dct['snr']:.1f} dB | **{item_dct['z_score']:.2f}** ({'✅' if item_dct['survived'] else '❌'}) | {item_dwt['z_score']:.2f} ({'✅' if item_dwt['survived'] else '❌'}) | {item_time['z_score']:.2f} ({'✅' if item_time['survived'] else '❌'}) | {surv_badge} |\n"

        table_md += (
            "\n> [!TIP]\n"
            "> **පර්යේෂණාත්මක නිගමනය (Key Benchmark Finding):** BPO=12 Log-Frequency Formant Sync + Level-4 cD3/cD2 DWT-DCT එන්ජිම "
            "calibrated $M=6$ threshold $\\tau = 4.05$ (empirically observed primary held-out FP $1/5{,}400 = 0.0185\\%$, 95% Wilson CI $[0.0033\\%, 0.1048\\%]$; not a universal family-wise guarantee) "
            "යටතේ held-out real speech ($N=15$) මත DeepMark ප්‍රහාර 14න් 13ක condition-mean ($178/210 = 84.8\\%$ clip-level pass; "
            "MP3 64–192k, Resample 8k, LPF 3k/4k, Volume, Clip $14/15$ බැගින්, AWGN 25dB සහ **PitchShift +1/-1 semitones** $10/15 = 66.7\\%$ බැගින්) සාර්ථකව හඳුනාගනී. "
            "තදබල $15\\text{ dB}$ AWGN යටතේ හඳුනාගැනීම අසමත් වේ ($8/15 = 53.3\\%$, mean $Z = 3.97 < 4.05$ FAIL)."
        )

        return fig, table_md

    except Exception as e:
        raise gr.Error(f"DeepMark Benchmark දෝෂයක්: {str(e)}")

# 13. Overwriting Attack Simulator & Arbiter Engine (Tab 4 - AAAI-26 Integration)
def simulate_overwriting_attack(audio_path, attacker_key, strength=0.010, domain="Hybrid DWT-DCT"):
    if audio_path is None:
        raise gr.Error("කරුණාකර ප්‍රහාරය එල්ල කිරීම සඳහා ජල සලකුණු කළ ශ්‍රව්‍ය ගොනුවක් ලබා දෙන්න.")
    if not attacker_key:
        raise gr.Error("කරුණාකර ප්‍රහාරකයාගේ ව්‍යාජ රහස් යතුර (Attacker Key) ලබා දෙන්න.")
        
    try:
        waveform = get_clean_waveform(audio_path)
        base_np = waveform.squeeze().cpu().numpy()
        
        # Bob embeds his watermark on top of already watermarked audio
        overwritten_np = embed_audio_signal(base_np, attacker_key, strength=strength, domain=domain)
        
        noise = overwritten_np - base_np
        noise_p = np.mean(noise**2)
        snr_after = float(10 * np.log10(np.mean(base_np**2) / max(1e-10, noise_p)))
        
        try:
            stoi_after = float(stoi(base_np, overwritten_np, 16000, extended=False))
            stoi_after_str = f"{stoi_after:.4f}"
        except Exception:
            stoi_after_str = "N/A"
        try:
            pesq_after = float(pesq(16000, base_np, overwritten_np, 'wb'))
            pesq_after_str = f"{pesq_after:.2f}"
        except Exception:
            pesq_after_str = "N/A"
            
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_outputs")
        os.makedirs(out_dir, exist_ok=True)
        unique_id = f"{int(time.time())}_{uuid.uuid4().hex[:6]}"
        out_overwritten = os.path.join(out_dir, f"overwritten_{unique_id}.wav")
        sf.write(out_overwritten, overwritten_np, 16000)
        
        masked_attacker_key = cprf.mask_secret_key(attacker_key)
        report = (
            f"⚔️ **Overwriting Attack එක සාර්ථකව අනුකරණය කරන ලදී!**\n\n"
            f"- **ප්‍රහාරකයාගේ ව්‍යාජ යතුර (Bob's Key):** `{masked_attacker_key}`\n"
            f"- **භාවිත කළ ප්‍රහාරක ක්ෂේත්‍රය:** `{domain}`\n"
            f"- **ශ්‍රව්‍ය විකෘතිතා මට්ටම (Distortion):** SNR = `{snr_after:.2f} dB`, STOI = `{stoi_after_str}`, PESQ = `{pesq_after_str}`\n\n"
            f"> [!NOTE]\n"
            "> දැන් මෙම ශ්‍රව්‍ය ගොනුව පහත **හිමිකාරිත්ව බේරුම්කරණය (Arbiter)** වෙත යොමු කර, "
            "> මුල් හිමිකරු (Alice) ගේ සලකුණ නොනැසී පවතීදැයි පරීක්ෂා කරන්න!"
        )
        return out_overwritten, report, out_overwritten
    except Exception as e:
        raise gr.Error(f"Overwriting ප්‍රහාරයේ දෝෂයක්: {str(e)}")

def arbitrate_ownership(
    disputed_audio_path,
    claimant_a_key,
    claimant_b_key,
    provenance_mode="Production Dispute Arbitration (Strict Authority Records)",
    record_a_file=None,
    record_b_file=None
):
    """
    Cryptographic Ownership Arbiter (Addresses Issues C01, C02, C03, H01, H06, M01, M03):
    - Input-Order Invariant: Swapping Claimant A and B produces mathematically identical verdicts.
    - Empirically calibrated M=6 multi-hypothesis threshold: tau = 4.05 (observed primary held-out
      FP = 1/5,400 = 0.0185%, 95% Wilson CI [0.0033%, 0.1048%]; upper CI slightly exceeds 0.1% target).
    - Unauthenticated collision: strictly returns COLLISION_DETECTED; OWNER_UNRESOLVED.
    - Authenticated Genesis Records: verifies RFC 8032 Ed25519 signatures and resolves chronologically
      to the earliest verified local registrant (not statutory legal copyright title).
    - Educational Simulation: clearly labelled synthetic demo of chronological collision resolution.
    """
    if disputed_audio_path is None:
        raise gr.Error("කරුණාකර ආරවුලට ලක්වූ ශ්‍රව්‍ය ගොනුව (Disputed Audio) ලබා දෙන්න.")
    if not claimant_a_key or not claimant_b_key:
        raise gr.Error("කරුණාකර හිමිකම් පාන පාර්ශව දෙකෙහිම රහස් යතුරු (Keys A & B) ලබා දෙන්න.")
    if provenance_mode == "Production Dispute Arbitration (Strict Authority Records)":
        if (claimant_a_key.strip() in DEMO_ONLY_PRESET_KEYS or claimant_b_key.strip() in DEMO_ONLY_PRESET_KEYS) and os.path.basename(str(disputed_audio_path)).lower() not in DEMO_AUDIO_BASENAMES:
            raise gr.Error("DEMO ONLY passphrase detected in Production Dispute Arbitration mode! Require fresh unique keys in non-demo use.")
        
    try:
        from authority_service import AuthorityTimestampService
        waveform = get_clean_waveform(disputed_audio_path)
        w_np = waveform.squeeze().cpu().numpy()
        
        # Analyze Claimant A
        dom_a, r_a, z_a, match_a, _ = analyze_domains(w_np, claimant_a_key.strip())
        # Analyze Claimant B
        dom_b, r_b, z_b, match_b, _ = analyze_domains(w_np, claimant_b_key.strip())

        # Mandatory audio fingerprint binding (Fixes C01 & H06)
        audio_fingerprint = cp.compute_audio_sha256(w_np)
        
        rec_a = None
        rec_b = None

        # Addresses Finding C02: Dispute arbitration NEVER issues timestamps on the fly!
        # Timestamps are strictly issued prior to dispute via the independent registration workflow.
        # Zero issuance calls occur during arbitration.
        if record_a_file is not None:
            try:
                f_path = record_a_file.name if hasattr(record_a_file, 'name') else str(record_a_file)
                with open(f_path, 'r', encoding='utf-8') as f_rec:
                    rec_a = cp.GenesisProvenanceRecord.from_dict(json.load(f_rec))
            except Exception:
                rec_a = None
        if record_b_file is not None:
            try:
                f_path = record_b_file.name if hasattr(record_b_file, 'name') else str(record_b_file)
                with open(f_path, 'r', encoding='utf-8') as f_rec:
                    rec_b = cp.GenesisProvenanceRecord.from_dict(json.load(f_rec))
            except Exception:
                rec_b = None

        # Mode 2 & 3: Educational Demonstration using pre-registered static demo fixtures
        # ZERO timestamps issued during arbitration!
        if ("Simulated" in provenance_mode or "Demonstration" in provenance_mode) and (rec_a is None and rec_b is None):
            demo_dir = Path("outputs/authority_pki/demo_fixtures")
            if (demo_dir / "demo_record_alice.json").exists():
                try:
                    rec_a = cp.GenesisProvenanceRecord.from_dict(json.loads((demo_dir / "demo_record_alice.json").read_text(encoding="utf-8")))
                except Exception:
                    pass
            if "Forgery" in provenance_mode:
                rec_b = cp.GenesisProvenanceRecord(
                    claimant_id="Claimant B (Attacker)",
                    asset_sha256=audio_fingerprint,
                    timestamp_epoch=time.time(),
                    signature_hex="00" * 64,
                    authority=AuthorityTimestampService.AUTHORITY_NAME
                )
            elif (demo_dir / "demo_record_bob.json").exists():
                try:
                    rec_b = cp.GenesisProvenanceRecord.from_dict(json.loads((demo_dir / "demo_record_bob.json").read_text(encoding="utf-8")))
                except Exception:
                    pass

        arbiter_res = cp.arbitrate_ownership_with_provenance(
            z_a, z_b,
            "Claimant A", "Claimant B",
            disputed_audio_sha256=audio_fingerprint,
            threshold=CALIBRATED_DETECTION_THRESHOLD,
            record_a=rec_a,
            record_b=rec_b
        )

        # Generate Arbiter Plot (never expose secret key characters, lengths, or secret-derived hashes)
        fig, ax = plt.subplots(figsize=(8.5, 3.8))
        masked_a = cprf.mask_secret_key(claimant_a_key)
        masked_b = cprf.mask_secret_key(claimant_b_key)
        bar_labels = [f'Calibrated Threshold\n(tau={CALIBRATED_DETECTION_THRESHOLD:.2f})', 'Claimant A\n(Key Redacted)', 'Claimant B\n(Key Redacted)']
        z_vals = [CALIBRATED_DETECTION_THRESHOLD, max(0.0, z_a), max(0.0, z_b)]
        bar_colors = ['#f39c12', '#27ae60' if match_a else '#c0392b', '#2980b9' if match_b else '#95a5a6']
        ax.bar(bar_labels, z_vals, color=bar_colors, width=0.45)
        ax.set_ylabel('Detection Metric Z-Score', fontsize=10, fontweight='bold')
        ax.set_title('Independent Arbiter: Calibrated Dual-Claimant Detection (tau = 4.05)', fontsize=10.5, fontweight='bold')
        ax.set_ylim(0, max(6.0, max(z_vals) * 1.25))
        ax.grid(True, linestyle='--', alpha=0.3, axis='y')
        for i, val in enumerate(z_vals):
            ax.text(i, val + 0.3, f"Z={val:.2f}", ha='center', fontweight='bold', fontsize=10)
        plt.tight_layout()

        st = arbiter_res["status"]
        winner = arbiter_res["winner"]

        if st in ["RESOLVED_BY_CHRONOLOGY", "RESOLVED_BY_PROVENANCE"]:
            card_color = "#27ae60"
            bg_color = "#eafaf1"
            badge = f"✅ කාලානුක්‍රමික සාක්ෂියෙන් ප්‍රාථමික ලියාපදිංචිකරු සනාථ විය (Earliest Verified Local Registrant: {winner})"
            text = (
                f"**බේරුම්කරණ තීන්දුව (Laboratory Provenance Arbitration):** ශ්‍රව්‍ය සාම්පලයේ පාර්ශව දෙකෙහිම සලකුණු ($Z_A = {z_a:.2f}, Z_B = {z_b:.2f} \\ge {CALIBRATED_DETECTION_THRESHOLD}$) හමුවිය.<br>"
                f"🛡️ **Cryptographic Genesis Precedence:** RFC 8032 Ed25519 ඩිජිටල් අත්සන සහ ශ්‍රව්‍ය ඇඟිලි සලකුණ (Audio Fingerprint) පරීක්ෂා කරන ලදී.<br>"
                f"• **ප්‍රාථමික ලියාපදිංචිකරු (Earliest Verified Local Registrant):** **{winner}** (පූර්ව නිර්මාණ ලියාපදිංචි කාලානුක්‍රමය සනාථ විය, Order-Invariant)<br>"
                f"• **ද්විතීයික පාර්ශවය:** ද්විතීයික Overwriting උත්සාහය අනාවරණය විය.<br>"
                f"• **අධිකාරිය (Scope):** Local Experimental Signing Authority (Laboratory Provenance Arbitration — does not by itself constitute statutory legal copyright title without an external RFC 3161 QTSP & identity KYC)."
            )
        elif st == "COLLISION_DETECTED; OWNER_UNRESOLVED":
            card_color = "#8e44ad"
            bg_color = "#f4ecf7"
            badge = "⚠️ Overwriting Collision හඳුනාගන්නා ලදී (Dual-Watermark Conflict - Unresolved)"
            text = (
                f"**බේරුම්කරණ තීන්දුව:** පාර්ශව දෙකෙහිම ජල සලකුණු හඳුනාගන්නා ලදී ($Z_A = {z_a:.2f}, Z_B = {z_b:.2f} \\ge {CALIBRATED_DETECTION_THRESHOLD}$).<br>"
                f"නමුත් වලංගු Genesis Timestamp ලේඛන ඉදිරිපත් නොකළ බැවින්, ආදාන අනුපිළිවෙල (Input Order) මත පදනම්ව ප්‍රාථමික ලියාපදිංචිකරු තීන්දු කළ නොහැක.<br>"
                f"Cryptographic Provenance සාක්ෂි සහිතව නැවත ඉදිරිපත් කරන්න."
            )
        elif match_a and not match_b:
            card_color = "#27ae60"
            bg_color = "#eafaf1"
            badge = "✅ Claimant A ජල සලකුණ පමණක් තහවුරු විය (Claimant B Rejected)"
            text = f"Claimant A ජල සලකුණ සාර්ථකව තහවුරු විය ($Z_A = {z_a:.2f} \\ge {CALIBRATED_DETECTION_THRESHOLD}$). Claimant B ලබාදුන් යතුර ප්‍රතික්ෂේප විය ($Z_B = {z_b:.2f} < {CALIBRATED_DETECTION_THRESHOLD}$)."
        elif match_b and not match_a:
            card_color = "#2980b9"
            bg_color = "#ebf5fb"
            badge = "✅ Claimant B ජල සලකුණ පමණක් තහවුරු විය (Claimant A Rejected)"
            text = f"Claimant B ජල සලකුණ සාර්ථකව තහවුරු විය ($Z_B = {z_b:.2f} \\ge {CALIBRATED_DETECTION_THRESHOLD}$). Claimant A ලබාදුන් යතුර ප්‍රතික්ෂේප විය ($Z_A = {z_a:.2f} < {CALIBRATED_DETECTION_THRESHOLD}$)."
        else:
            card_color = "#c0392b"
            bg_color = "#fdedec"
            badge = "⛔ පාර්ශව දෙකම ප්‍රතික්ෂේප විය (No Valid Signature Detected)"
            text = f"පාර්ශව දෙකෙහිම යතුරු සංඛ්‍යානමය සීමාවට වඩා අඩුය ($Z_A = {z_a:.2f}, Z_B = {z_b:.2f} < {CALIBRATED_DETECTION_THRESHOLD}$). කිසිදු පාර්ශවයකට ජල සලකුණු සහසම්බන්ධතාව තහවුරු කළ නොහැක."

        demo_notice = ""
        if "Accredited Provenance Demonstration" in provenance_mode:
            demo_notice = "<br><span style='font-size:0.85em; color:#7f8c8d;'>ℹ️ <i>[DEMO MODE]: Evaluated using Local Experimental Signing Authority simulation.</i></span>"

        arbiter_verdict_card = (
            f"<div style='border-left: 6px solid {card_color}; background-color: {bg_color}; padding: 16px; border-radius: 6px; margin-bottom: 12px;'>"
            f"<h3 style='color: {card_color}; margin: 0 0 8px 0; font-size: 1.15em;'>{badge}</h3>"
            f"<p style='margin: 0; color: #2c3e50; font-size: 0.95em;'>{text}{demo_notice}</p>"
            f"</div>"
        )

        table_md = (
            f"### 🛡️ පර්යේෂණාගාර ප්‍රවේණි නිරීක්ෂණ සාරාංශ වාර්තාව (Laboratory Provenance Arbitration Table)\n\n"
            f"| පාර්ශවය (Claimant) | ඉදිරිපත් කළ යතුර | අනාවරණ $Z$ | තත්ත්වය | Cryptographic Provenance Record | ලියාපදිංචි කාලානුක්‍රම තීන්දුව |\n"
            f"| :--- | :--- | :---: | :---: | :---: | :---: |\n"
            f"| **Claimant A** | `{masked_a}` | **{z_a:.2f}** | {'MATCH' if match_a else 'FAIL'} | {'VERIFIED (Ed25519)' if arbiter_res['record_a_valid'] else 'UNVERIFIED'} | {'EARLIEST VERIFIED LOCAL REGISTRANT' if winner == 'Claimant A' else ('LATER / DERIVATIVE REGISTRANT' if winner == 'Claimant B' else 'UNRESOLVED')} |\n"
            f"| **Claimant B** | `{masked_b}` | **{z_b:.2f}** | {'MATCH' if match_b else 'FAIL'} | {'VERIFIED (Ed25519)' if arbiter_res['record_b_valid'] else 'UNVERIFIED'} | {'EARLIEST VERIFIED LOCAL REGISTRANT' if winner == 'Claimant B' else ('LATER / DERIVATIVE REGISTRANT' if winner == 'Claimant A' else 'UNRESOLVED')} |\n"
        )

        return arbiter_verdict_card, fig, table_md
    except Exception as e:
        raise gr.Error(f"බේරුම්කරණ දෝෂයක්: {str(e)}")


# 14. Gradio Web Interface
with gr.Blocks(title="SecureAudio Trace") as demo:
    gr.Markdown("# 🛡️ SecureAudio Trace: Reliable Audio Ownership Verification System")
    gr.Markdown(
        "**4th Year CS Research Study (SEUSL):** Reliable Audio Ownership Verification Against "
        "Watermark Overwriting (AAAI-26) and Neural Speech Enhancement Attacks (IEEE TMM 2026)."
    )
    
    shared_audio_state = gr.State()
    shared_key_state = gr.State()
    shared_overwritten_state = gr.State()
    
    with gr.Tabs() as tabs:
        # Tab 1: Creator Side
        with gr.TabItem("1. Creator (කාවැද්දීම)", id=0):
            with gr.Row():
                with gr.Column(scale=1):
                    in_audio = gr.Audio(type="filepath", label="ඔබේ මුල් ශබ්දය (WAV හෝ MP3)")
                    secret_key_input = gr.Textbox(
                        label="🔑 ඔබේ රහස් යතුර (Secret Password)", 
                        type="password", 
                        placeholder="ඔබේ අනන්‍ය රහස් යතුර ඇතුළත් කරන්න (අවම අකුරු 6; පහත Quick Preset එක DEMO සඳහා පමණි)"
                    )
                    domain_selector = gr.Dropdown(
                        choices=[
                            "Hybrid DWT-DCT (උසස් සංඛ්‍යාත ක්ෂේත්‍රය - නිර්දේශිත)",
                            "DWT Wavelet (මධ්‍යම සංඛ්‍යාත ක්ෂේත්‍රය)",
                            "Time-Domain (කාල ක්ෂේත්‍රය - මූලික)"
                        ],
                        value="Hybrid DWT-DCT (උසස් සංඛ්‍යාත ක්ෂේත්‍රය - නිර්දේශිත)",
                        label="🌐 ජල සලකුණු කාවැද්දීමේ ක්ෂේත්‍රය (Embedding Domain)"
                    )
                    strength_slider = gr.Slider(
                        minimum=0.001, maximum=0.050, value=0.010, step=0.001, 
                        label="🎚️ ජල සලකුණේ ප්‍රබලතාවය (Embedding Strength)"
                    )
                    embed_btn = gr.Button("🔒 ජල සලකුණ අමුණන්න (Embed Watermark)", variant="primary")
                    
                with gr.Column(scale=1):
                    out_audio = gr.Audio(label="ආරක්ෂිත ශ්‍රව්‍ය ගොනුව (Watermarked Output)", interactive=False)
                    q_scorecard = gr.HTML(label="තත්ත්ව කාඩ්පත (Quality Scorecard)")
                    send_btn = gr.Button("➡️ කෙලින්ම Verifier එකට යවන්න (Send to Verifier)", variant="secondary")
            
            with gr.Row():
                spec_plot = gr.Plot(label="ත්‍රිත්ව දෘශ්‍ය තරංග විශ්ලේෂණය (Original vs Watermarked vs Residual Spectrum)")
            
            gr.Examples(
                examples=[
                    ["demo_clean_speech.wav", "SEUSL@2026", "Hybrid DWT-DCT (උසස් සංඛ්‍යාත ක්ෂේත්‍රය - නිර්දේශිත)", 0.010]
                ],
                inputs=[in_audio, secret_key_input, domain_selector, strength_slider],
                label="💡 DEMO-ONLY Viva Preset (නිරූපණය සඳහා පමණි — Production සඳහා මෙම Demo Key භාවිතා නොකරන්න)"
            )
                    
        # Tab 2: Verifier Side (Hybrid Multi-Factor Verification)
        with gr.TabItem("2. Verifier (සත්‍යාපනය)", id=1):
            with gr.Row():
                with gr.Column(scale=1):
                    det_audio = gr.Audio(type="filepath", label="පරීක්ෂා කළ යුතු ශබ්දය (WAV හෝ MP3)")
                    det_key_input = gr.Textbox(
                        label="🔑 හිමිකාරීත්ව රහස් යතුර (Claimed Secret Key / Password)", 
                        type="password", 
                        placeholder="හිමිකරුගේ රහස් මුරපදය ඇතුළත් කරන්න (පහත Quick Presets DEMO සඳහා පමණි)"
                    )
                    verify_btn = gr.Button("🛡️ දෙමුහුන් හිමිකාරිත්වය පරීක්ෂා කරන්න (Verify Ownership)", variant="primary")
                
                with gr.Column(scale=1):
                    verdict_card = gr.HTML(label="තහවුරු කිරීමේ තීන්දුව")
                    det_result = gr.Label(label="Layer 1: Passive Steganalysis Sniffer (Covertness Probe)")
                    key_metrics_box = gr.Markdown(label="Layer 2: Cryptographic Matched-Filter Arbiter (Affirmative Ownership Verification)")
            
            with gr.Row():
                diag_plot = gr.Plot(label="ද්විත්ව තාක්ෂණික ප්‍රස්ථාරික විශ්ලේෂණය (Multi-Domain Visual Analytics)")

            gr.Examples(
                examples=[
                    ["demo_alice_watermarked.wav", "SEUSL@2026"],
                    ["demo_alice_watermarked.wav", "Hacker_Wrong_Key@999"]
                ],
                inputs=[det_audio, det_key_input],
                label="💡 DEMO-ONLY Viva Presets (නිරූපණය සඳහා පමණි: 1=Authentic Demo Owner [Green], 2=Intruder Demo Key [Red])"
            )
                
        # Tab 3: Objective Metrics Lab & Sensitivity Benchmarks
        with gr.TabItem("3. Metrics Lab (තත්ත්ව මිණුම්)", id=2):
            gr.Markdown("### 📊 පරාමිති සංවේදීතා විශ්ලේෂණය සහ කථන ගුණාත්මකතා අධ්‍යයනය (Fidelity Benchmarks)")
            gr.Markdown(
                "මෙම මෙවලම මඟින් විවිධ ජල සලකුණු ප්‍රබලතාවයන් (Strengths: 0.005 - 0.050) යටතේ "
                "**PESQ (ITU-T P.862)**, **STOI (Speech Intelligibility)**, සහ **SNR** හැසිරෙන ආකාරය විශ්ලේෂණය කර "
                "පර්යේෂණ පත්‍රිකාවක් සඳහා අවශ්‍ය ප්‍රස්ථාර සහ දත්ත සටහන් ලබා දෙයි."
            )
            with gr.Row():
                with gr.Column(scale=1):
                    bench_in_audio = gr.Audio(type="filepath", label="පරීක්ෂා කළ යුතු මුල් ශබ්දය (Original Audio)")
                    bench_key_in = gr.Textbox(
                        label="🔑 පරීක්ෂණ රහස් යතුර (Test Key — Enter Key or Click DEMO Preset Below)",
                        type="password",
                        placeholder="රහස් යතුර ඇතුළත් කරන්න (නැතහොත් පහත DEMO-ONLY Preset එක තෝරන්න)"
                    )
                    bench_domain_in = gr.Dropdown(
                        choices=["Hybrid DWT-DCT", "DWT Wavelet", "Time-Domain"],
                        value="Hybrid DWT-DCT",
                        label="ජල සලකුණු ක්ෂේත්‍රය (Domain)"
                    )
                    bench_run_btn = gr.Button("📈 පරාමිති විශ්ලේෂණය ධාවනය කරන්න (Run Sensitivity Sweep)", variant="primary")
                with gr.Column(scale=1):
                    bench_table_out = gr.Markdown()
                    
            with gr.Row():
                bench_plot_out = gr.Plot(label="ශක්ති සංවේදීතා ප්‍රස්ථාර (Sensitivity Curves)")

            gr.Markdown("---")
            gr.Markdown("### 🛡️ DeepMark Benchmark Suite (IEEE Access 2026 - Signal Distortion Attacks)")
            gr.Markdown(
                "මෙම මෙවලම මඟින් **DeepMark Benchmark (IEEE Access 2026)** ප්‍රමිතියට අනුව සම්මත ශ්‍රව්‍ය ප්‍රහාර 14 ක් "
                "(AWGN Noise 25dB/15dB, MP3 192k/128k/64k, Resampling 8kHz Telephony, Zero-Phase LPF 4kHz/3kHz, Volume Scaling, Clipping, Pitch Shift) "
                "යටතේ පද්ධතියේ ඔරොත්තු දීමේ හැකියාව (Robustness Z-Score, PESQ, STOI, SNR) ක්ෂේත්‍ර ත්‍රිත්වය හරහාම ස්වයංක්‍රීයව පරීක්ෂා කරයි."
            )
            with gr.Row():
                with gr.Column(scale=1):
                    deepmark_run_btn = gr.Button("⚡ DeepMark ප්‍රහාර 14 ම ස්වයංක්‍රීයව පරීක්ෂා කරන්න (Run 14-Attack DeepMark Benchmark)", variant="secondary")
                with gr.Column(scale=1):
                    pass
            with gr.Row():
                deepmark_table_out = gr.Markdown()
            with gr.Row():
                deepmark_plot_out = gr.Plot(label="DeepMark ප්‍රහාර 14 හී Z-Score ප්‍රස්ථාරය (Robustness Comparison)")

            gr.Examples(
                examples=[
                    ["demo_clean_speech.wav", "SEUSL@2026", "Hybrid DWT-DCT"]
                ],
                inputs=[bench_in_audio, bench_key_in, bench_domain_in],
                label="💡 DEMO-ONLY Benchmark Preset (නිරූපණය සඳහා පමණි — Production සඳහා භාවිතා නොකරන්න)"
            )
                
        # Tab 4: Overwriting Attack Simulator & Arbiter Lab (AAAI-26 Implementation)
        with gr.TabItem("4. Arbiter Lab (AAAI-26 බේරුම්කරණය)", id=3):
            gr.Markdown("### ⚔️ Audio Watermark Overwriting Attack Simulator & Independent Arbiter")
            gr.Markdown(
                "**AAAI-2026 පර්යේෂණය පදනම් කරගත් නව්‍ය අංගය:** පවතින SOTA AI Watermarking පද්ධති (AudioSeal, WavMark) "
                "වෙත ප්‍රහාරකයෙකු තමන්ගේ ජල සලකුණක් උඩින් දැමූ විට (Overwriting Attack), මුල් හිමිකරුගේ සලකුණ සම්පූර්ණයෙන්ම මැකී යයි. "
                "නමුත් SecureAudio Pro හි ඇති **Orthogonal Cryptographic Keys** නිසා මුල් හිමිකරුගේ අයිතිය විනාශ කළ නොහැක."
            )
            with gr.Row():
                with gr.Column(scale=1):
                    gr.Markdown("#### 1. Overwriting Attack Simulator (ප්‍රහාරය අනුකරණය)")
                    over_in_audio = gr.Audio(type="filepath", label="දැනටමත් ආරක්ෂිත ශ්‍රව්‍ය ගොනුව (Alice's Watermarked Audio)")
                    attacker_key_in = gr.Textbox(
                        label="🔑 ප්‍රහාරකයාගේ ව්‍යාජ යතුර (Attacker / Bob's Key)",
                        type="password",
                        placeholder="ප්‍රහාරකයාගේ රහස් යතුර ඇතුළත් කරන්න (නැතහොත් පහත DEMO-ONLY Preset එක තෝරන්න)"
                    )
                    attacker_domain_in = gr.Dropdown(
                        choices=["Hybrid DWT-DCT", "DWT Wavelet", "Time-Domain"],
                        value="Hybrid DWT-DCT",
                        label="ප්‍රහාරක ක්ෂේත්‍රය (Attacker Domain)"
                    )
                    attacker_strength_in = gr.Slider(minimum=0.005, maximum=0.040, value=0.010, step=0.005, label="ප්‍රහාරක ප්‍රබලතාවය (Attack Strength)")
                    sim_attack_btn = gr.Button("⚔️ Overwriting Attack එක එල්ල කරන්න (Simulate Overwrite)", variant="stop")
                    
                    gr.Examples(
                        examples=[
                            ["demo_alice_watermarked.wav", "Bob_Hacker@2026", "Hybrid DWT-DCT", 0.010]
                        ],
                        inputs=[over_in_audio, attacker_key_in, attacker_domain_in, attacker_strength_in],
                        label="💡 DEMO-ONLY Overwriting Attack Preset (නිරූපණය සඳහා පමණි)"
                    )
                    
                with gr.Column(scale=1):
                    over_out_audio = gr.Audio(label="ප්‍රහාරයට ලක්වූ ශ්‍රව්‍ය ගොනුව (Overwritten Audio)", interactive=False)
                    attack_report_out = gr.Markdown()
                    send_to_arbiter_btn = gr.Button("➡️ ආරවුල් බේරුම්කරණයට යවන්න (Send to Arbiter)", variant="secondary")
                    
            gr.Markdown("---")
            gr.Markdown("#### 2. ස්වාධීන හිමිකාරිත්ව බේරුම්කරණය (The Independent Ownership Arbiter)")
            with gr.Row():
                with gr.Column(scale=1):
                    disputed_audio_in = gr.Audio(type="filepath", label="ආරවුලට ලක්වූ ශ්‍රව්‍ය ගොනුව (Disputed Audio)")
                    claimant_a_key_in = gr.Textbox(
                        label="🔑 Claimant A ගේ රහස් යතුර (Alice / Original Creator)",
                        type="password",
                        placeholder="Claimant A රහස් යතුර ඇතුළත් කරන්න (නැතහොත් පහත DEMO-ONLY Preset එක තෝරන්න)"
                    )
                    claimant_b_key_in = gr.Textbox(
                        label="🔑 Claimant B ගේ රහස් යතුර (Bob / Accused Hijacker)",
                        type="password",
                        placeholder="Claimant B රහස් යතුර ඇතුළත් කරන්න (නැතහොත් පහත DEMO-ONLY Preset එක තෝරන්න)"
                    )
                    provenance_mode_in = gr.Radio(
                        choices=[
                            "Production Dispute Arbitration (Strict Authority Records)",
                            "Educational Demonstration: Simulated Collision Resolution (Claimant A at T0, Claimant B at T0 + Δt)",
                            "Educational Demonstration: Simulated Forgery Rejection (Authentic vs Forged Token)"
                        ],
                        value="Production Dispute Arbitration (Strict Authority Records)",
                        label="🛡️ Provenance Certification Mode (Local Experimental Authority RFC 8032)"
                    )
                    with gr.Row():
                        record_a_file_in = gr.File(label="📄 Claimant A Provenance Token (.json - Optional)", file_types=[".json"])
                        record_b_file_in = gr.File(label="📄 Claimant B Provenance Token (.json - Optional)", file_types=[".json"])
                    arbitrate_btn = gr.Button("⚖️ හිමිකාරිත්වය බේරුම්කරණය කරන්න (Run Ownership Arbitration)", variant="primary")
                with gr.Column(scale=1):
                    arbiter_verdict_card = gr.HTML(label="බේරුම්කරණ තීන්දුව (Arbitration Verdict)")
                    arbiter_table_out = gr.Markdown()
                    
            with gr.Row():
                arbiter_plot_out = gr.Plot(label="ද්විත්ව හිමිකම් සාධන ප්‍රස්ථාරය (Dual-Claimant Proof Plot)")

            gr.Examples(
                examples=[
                    ["demo_bob_overwritten.wav", "SEUSL@2026", "Bob_Hacker@2026"],
                    ["demo_alice_watermarked.wav", "SEUSL@2026", "Unrelated_Intruder@777"]
                ],
                inputs=[disputed_audio_in, claimant_a_key_in, claimant_b_key_in],
                label="💡 DEMO-ONLY Arbiter Presets (නිරූපණය සඳහා පමණි — Production Arbitration සඳහා සැබෑ යතුරු සහ Signed .json Authority Tokens ලබා දෙන්න)"
            )
                    
    # Event Handlers
    embed_btn.click(
        fn=process_embedding, 
        inputs=[in_audio, secret_key_input, strength_slider, domain_selector], 
        outputs=[out_audio, q_scorecard, spec_plot, shared_audio_state, shared_key_state]
    )
    
    send_btn.click(
        fn=lambda audio, key: (audio, key), 
        inputs=[shared_audio_state, shared_key_state], 
        outputs=[det_audio, det_key_input]
    ).then(
        fn=lambda: gr.Tabs(selected=1), 
        outputs=tabs
    )
    
    verify_btn.click(
        fn=process_hybrid_verification, 
        inputs=[det_audio, det_key_input], 
        outputs=[verdict_card, det_result, key_metrics_box, diag_plot]
    )
    
    bench_run_btn.click(
        fn=run_fidelity_benchmark,
        inputs=[bench_in_audio, bench_key_in, bench_domain_in],
        outputs=[bench_plot_out, bench_table_out]
    )

    deepmark_run_btn.click(
        fn=run_deepmark_attack_suite,
        inputs=[bench_in_audio, bench_key_in],
        outputs=[deepmark_plot_out, deepmark_table_out]
    )
    
    sim_attack_btn.click(
        fn=simulate_overwriting_attack,
        inputs=[over_in_audio, attacker_key_in, attacker_strength_in, attacker_domain_in],
        outputs=[over_out_audio, attack_report_out, shared_overwritten_state]
    )
    
    send_to_arbiter_btn.click(
        fn=lambda audio: audio,
        inputs=[shared_overwritten_state],
        outputs=[disputed_audio_in]
    )
    
    arbitrate_btn.click(
        fn=arbitrate_ownership,
        inputs=[disputed_audio_in, claimant_a_key_in, claimant_b_key_in, provenance_mode_in, record_a_file_in, record_b_file_in],
        outputs=[arbiter_verdict_card, arbiter_plot_out, arbiter_table_out]
    )

if __name__ == "__main__":
    demo.launch(theme=gr.themes.Base())
