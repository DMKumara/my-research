import os

def patch_app_py():
    with open('app.py', 'r', encoding='utf-8') as f:
        text = f.read()

    # 1. Patch run_sensitivity_sweep: remove fallback 1.0 and 4.5
    old_sweep_fallbacks = """            try:
                stoi_v = float(stoi(orig_np, w_audio, 16000, extended=False))
            except Exception:
                stoi_v = 1.0
            try:
                pesq_v = float(pesq(16000, orig_np, w_audio, 'wb'))
            except Exception:
                pesq_v = 4.5"""

    new_sweep_fallbacks = """            try:
                stoi_v = float(stoi(orig_np, w_audio, 16000, extended=False))
            except Exception:
                stoi_v = None
            try:
                pesq_v = float(pesq(16000, orig_np, w_audio, 'wb'))
            except Exception:
                pesq_v = None"""

    if old_sweep_fallbacks in text:
        text = text.replace(old_sweep_fallbacks, new_sweep_fallbacks)
        print("Patched sweep fallbacks.")

    # 2. Patch DeepMark benchmark: remove 0.0 fallbacks and set threshold 3.45
    old_deepmark_block = """                try:
                    pesq_v = float(pesq(16000, clean_audio, att_audio, 'wb'))
                except Exception:
                    pesq_v = 0.0
                try:
                    stoi_v = float(stoi(clean_audio, att_audio, 16000, extended=False))
                except Exception:
                    stoi_v = 0.0
                diff = att_audio - clean_audio
                dp = np.mean(diff**2)
                snr_v = float(10 * np.log10(np.mean(clean_audio**2) / (dp + 1e-12))) if dp > 0 else 99.0

                domain_results[dom].append({
                    "attack": name, "z_score": z_val, "pesq": pesq_v, "stoi": stoi_v, "snr": snr_v, "survived": (z_val >= 3.0)
                })"""

    new_deepmark_block = """                try:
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
                })"""
    if old_deepmark_block in text:
        text = text.replace(old_deepmark_block, new_deepmark_block)
        print("Patched DeepMark block.")

    # DeepMark plot line:
    old_deepmark_hline = "ax.axhline(y=3.0, color='red', linestyle='--', linewidth=1.8, label='Significance Threshold (Z = 3.0, p < 0.0013)')"
    new_deepmark_hline = "ax.axhline(y=CALIBRATED_DETECTION_THRESHOLD, color='red', linestyle='--', linewidth=1.8, label=f'Calibrated Bonferroni Threshold (tau = {CALIBRATED_DETECTION_THRESHOLD:.2f}, FWER <= 0.001)')"
    if old_deepmark_hline in text:
        text = text.replace(old_deepmark_hline, new_deepmark_hline)
        print("Patched DeepMark hline.")

    # DeepMark table row:
    old_row_target = "table_md += f\"| **{att_name}** | {item_dct['pesq']:.2f} | {item_dct['stoi']:.3f} |"
    new_row_target = """p_str = f"{item_dct['pesq']:.2f}" if item_dct['pesq'] is not None else "N/A"
            s_str = f"{item_dct['stoi']:.3f}" if item_dct['stoi'] is not None else "N/A"
            table_md += f"| **{att_name}** | {p_str} | {s_str} |"""
    if old_row_target in text:
        text = text.replace(old_row_target, new_row_target)
        print("Patched DeepMark table formatting for N/A.")

    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Successfully patched app.py.")

if __name__ == '__main__':
    patch_app_py()
