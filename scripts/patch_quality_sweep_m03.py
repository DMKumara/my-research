def fix_quality_sweep():
    with open('scripts/test_quality_sweep.py', 'r', encoding='utf-8') as f:
        text = f.read()

    target = '"verdict": "RECONCILED: Single reference synthetic benchmark measures 40.62 dB; multi-speaker speech corpus averages 31.91 dB across phonetically diverse utterances."'
    replacement = '''"dataset_description": "Synthetic Formant Speech Corpus (10 diverse vocal-tract resonance profiles F1-F4 programmatically synthesized from sinusoidal formant models)",
            "verdict": f"RECONCILED: Single reference synthetic anchor measures 40.62 dB; 10-profile synthetic formant corpus averages {summary_by_alpha[0.010]['snr_mean']:.2f} dB across acoustically diverse formant profiles (95% CI: [{summary_by_alpha[0.010]['snr_mean'] - summary_by_alpha[0.010]['snr_ci95']:.2f}, {summary_by_alpha[0.010]['snr_mean'] + summary_by_alpha[0.010]['snr_ci95']:.2f}] dB).",
            "terminology_note": "Distinguishes single reference test recording (test_synth.wav) from the 10-utterance synthetic formant corpus."'''

    assert target in text, "Target not found in test_quality_sweep.py!"
    text = text.replace(target, replacement)

    with open('scripts/test_quality_sweep.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Fixed scripts/test_quality_sweep.py successfully.")

if __name__ == '__main__':
    fix_quality_sweep()
