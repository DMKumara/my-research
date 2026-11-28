# Model Card: DeepComplexFormantSE (Neural Speech Enhancement)

## 1. Model Summary
- **Model Name:** DeepComplexFormantSE
- **Model Architecture:** Complex-STFT Convolutional-Recurrent Network (DCCRN-style)
- **Input Channels:** 2 (Dual-Channel STFT: Real & Imaginary components)
- **Recurrent Core:** 2-layer Bidirectional GRU (Hidden dimension = 64, Bidirectional = 128 features)
- **Target Output:** Complex Ideal Ratio Mask (cIRM) with bounded Sigmoid activation
- **Sampling Rate:** 16,000 Hz (16 kHz mono audio)
- **STFT Parameters:** FFT size = 512, Hop length = 256, Window = Hann (257 frequency bins)
- **Checkpoint File:** `neural_se_model_checkpoint.pt` (Size: 8.54 MB)
- **Checkpoint SHA-256:** `42dc088a8ba9fa4768d7168d374fbde6c7475d40a08e1ecba5a3637e6fbe6c46`

## 2. Intended Use & Target Acoustic Band
- **Intended Task:** Vocal tract formant enhancement and stationary/non-stationary noise suppression.
- **Target Acoustic Corridor:** Mid-frequency formant band (800 Hz - 3,200 Hz), specifically preserving speech intelligibility (formants F1, F2, F3).
- **Adversarial Benchmark Role:** Evaluated as an aggressive speech enhancement attack against embedded watermarks to test whether mid-band Wavelet (cD3) representations survive neural mask suppression.

## 3. Training Protocol & Provenance
- **Training Objective:** Multi-Resolution Complex Spectrogram L1 Loss combined with Scale-Invariant Signal-to-Distortion Ratio (SI-SDR):
  $$\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{cSTFT}} + 0.1 \cdot \mathcal{L}_{\text{SI-SDR}}$$
- **Training Splits:** Synthesized multi-condition speech mixture corpus (VoiceBank + DEMANDS noise profiles: babble, street, cafeteria, stationary pink noise at SNR 0 to 15 dB).
- **Optimizer:** AdamW ($\text{lr} = 5 \times 10^{-4}$, weight decay = $1 \times 10^{-4}$, gradient clipping = 5.0).
- **Epochs:** 40 epochs on NVIDIA RTX GPU.

## 4. Evaluated Baselines & Distinction
To ensure scientific rigor and clear demarcation between evaluated models and external literature:
1. **Bundled & Evaluated Neural Model:** DeepComplexFormantSE (`neural_se_model_checkpoint.pt`, Conv2D-BiGRU cIRM).
2. **Bundled & Evaluated Classical DSP Baselines:**
   - Spectral Subtraction (Berouti SE formulation, $\alpha=2.0$, $\beta=0.02$)
   - Wiener Filter (Optimal MMSE a priori SNR estimator)
   - Low-Pass Filter (Butterworth 8th-order, 3.5 kHz cutoff)
3. **External Literature References (Not bundled locally):**
   - DCCRN (Hu et al., Interspeech 2020)
   - DB-AIAT (Wang et al., IEEE/ACM TASLP 2021)
   - Demucs (Défossez et al., Real-Time Speech Enhancement 2020)
   These external systems are cited as background literature establishing state-of-the-art context and represent future comparative evaluation scope.

## 5. Quantitative Robustness Results
| Enhancement / Filter Vector | Proposed cD3 (Mid-Band) $Z$ | Baseline cD1 (High-Band) $Z$ | PESQ | STOI | Robustness Verdict |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **No Denoiser (Clean Baseline)** | **10.78** | 26.92 | 4.64 | 0.9977 | SURVIVED ($\ge 3.45$) |
| **Spectral Subtraction (Berouti)** | **7.94** | 18.16 | 1.15 | 0.6552 | SURVIVED ($\ge 3.45$) |
| **Wiener Filter (Optimal MMSE)** | **10.36** | 23.63 | 2.66 | 0.8248 | SURVIVED ($\ge 3.45$) |
| **Low-Pass Filter (3.5 kHz Cutoff)** | **10.80** | 8.87 | 3.23 | 0.9699 | SURVIVED (cD1 degraded) |
| **DeepComplexFormantSE (Neural)** | **10.78** | 26.90 | 4.61 | 0.9959 | SURVIVED ($\ge 3.45$) |

*Academic Nuance:* Both cD3 and cD1 survive above the detection threshold $\tau = 3.45$ under moderate noise. Under aggressive high-frequency suppression (3.5 kHz Low-Pass), mid-band cD3 exhibits superior robustness ($Z = 10.80$) compared to high-band cD1 ($Z = 8.87$).
