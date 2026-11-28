"""
SecureAudio Trace: High-Resolution Offline Vector SVG Diagram Generator
========================================================================
Generates publication-quality, self-contained vector SVGs for all three
system diagrams (Addresses Re-Audit Finding H07):
1. Figure 1: Threat Model & Vulnerability Taxonomy
2. Figure 2: SecureAudio Trace System Architecture (Page 7)
3. Figure 3: Chronological Dispute Arbitration Protocol
"""

from pathlib import Path

FIGURES_DIR = Path("outputs/figures")
FIGURES_DIR.mkdir(parents=True, exist_ok=True)


def build_figure1_threat_model_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 260" width="100%" height="260" style="background:#ffffff; font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
  <defs>
    <filter id="shadow1" x="-5%" y="-5%" width="110%" height="115%">
      <feDropShadow dx="1" dy="2" stdDeviation="2" flood-color="#000000" flood-opacity="0.08"/>
    </filter>
    <marker id="arrow1" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">
      <polygon points="0 0, 10 3.5, 0 7" fill="#4a5568" />
    </marker>
  </defs>

  <!-- Title Banner -->
  <rect x="20" y="10" width="840" height="35" rx="6" fill="#1a365d"/>
  <text x="440" y="33" fill="#ffffff" font-size="14" font-weight="bold" text-anchor="middle">FIGURE 1: SPEECH WATERMARKING THREAT MODEL &amp; VULNERABILITY TAXONOMY</text>

  <!-- Host Audio Box -->
  <g filter="url(#shadow1)">
    <rect x="25" y="70" width="170" height="60" rx="8" fill="#ebf8ff" stroke="#3182ce" stroke-width="2"/>
    <text x="110" y="96" fill="#2b6cb0" font-size="13" font-weight="bold" text-anchor="middle">Voice Audio Asset</text>
    <text x="110" y="115" fill="#4a5568" font-size="11" text-anchor="middle">16 kHz PCM Speech</text>
  </g>

  <!-- Embedding Box -->
  <g filter="url(#shadow1)">
    <rect x="245" y="70" width="180" height="60" rx="8" fill="#e6fffa" stroke="#319795" stroke-width="2"/>
    <text x="335" y="96" fill="#234e52" font-size="13" font-weight="bold" text-anchor="middle">Watermark Embedding</text>
    <text x="335" y="115" fill="#4a5568" font-size="11" text-anchor="middle">Secret Key + PRF Mod</text>
  </g>

  <!-- Distribution Channel -->
  <g filter="url(#shadow1)">
    <rect x="475" y="70" width="190" height="60" rx="8" fill="#fffaf0" stroke="#dd6b20" stroke-width="2"/>
    <text x="570" y="96" fill="#7b341e" font-size="13" font-weight="bold" text-anchor="middle">Adversarial Channel</text>
    <text x="570" y="115" fill="#4a5568" font-size="11" text-anchor="middle">Untrusted Transmission</text>
  </g>

  <!-- Arrows Top -->
  <line x1="195" y1="100" x2="243" y2="100" stroke="#4a5568" stroke-width="2" marker-end="url(#arrow1)"/>
  <line x1="425" y1="100" x2="473" y2="100" stroke="#4a5568" stroke-width="2" marker-end="url(#arrow1)"/>

  <!-- Three Threat Branches -->
  <path d="M 665 100 L 710 100 L 710 75 L 725 75" fill="none" stroke="#e53e3e" stroke-width="2" marker-end="url(#arrow1)"/>
  <path d="M 665 100 L 725 100" fill="none" stroke="#e53e3e" stroke-width="2" marker-end="url(#arrow1)"/>
  <path d="M 665 100 L 710 100 L 710 195 L 245 195" fill="none" stroke="#e53e3e" stroke-width="2" marker-end="url(#arrow1)"/>

  <!-- Vulnerability 1: Overwriting Attack -->
  <g filter="url(#shadow1)">
    <rect x="730" y="50" width="135" height="42" rx="6" fill="#fff5f5" stroke="#e53e3e" stroke-width="1.5"/>
    <text x="797" y="68" fill="#9b2c2c" font-size="11" font-weight="bold" text-anchor="middle">V1: Overwriting</text>
    <text x="797" y="83" fill="#742a2a" font-size="9.5" text-anchor="middle">AAAI-26 Ambiguity</text>
  </g>

  <!-- Vulnerability 2: Neural Denoising -->
  <g filter="url(#shadow1)">
    <rect x="730" y="102" width="135" height="42" rx="6" fill="#fff5f5" stroke="#e53e3e" stroke-width="1.5"/>
    <text x="797" y="120" fill="#9b2c2c" font-size="11" font-weight="bold" text-anchor="middle">V2: Neural SE</text>
    <text x="797" y="135" fill="#742a2a" font-size="9.5" text-anchor="middle">IEEE TMM Stripping</text>
  </g>

  <!-- Vulnerability 3: Phase Desynchronization -->
  <g filter="url(#shadow1)">
    <rect x="25" y="175" width="220" height="42" rx="6" fill="#fff5f5" stroke="#e53e3e" stroke-width="1.5"/>
    <text x="135" y="193" fill="#9b2c2c" font-size="11" font-weight="bold" text-anchor="middle">V3: Desynchronization Attack</text>
    <text x="135" y="208" fill="#742a2a" font-size="9.5" text-anchor="middle">Pitch-shift &amp; Time-stretch Jitter</text>
  </g>

  <!-- Proposed Defense Box -->
  <g filter="url(#shadow1)">
    <rect x="260" y="165" width="600" height="60" rx="8" fill="#f0fff4" stroke="#38a169" stroke-width="2"/>
    <text x="560" y="188" fill="#22543d" font-size="12" font-weight="bold" text-anchor="middle">SecureAudio Trace Dual-Layer Defense Formulation</text>
    <text x="560" y="208" fill="#276749" font-size="11" text-anchor="middle">Stage-1 STFT + Level-4 db4 DWT (cD3+cD2)  +  RFC 8032 Ed25519 Authority Arbiter</text>
  </g>
</svg>"""


def build_figure2_architecture_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 460" width="100%" height="460" style="background:#ffffff; font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
  <defs>
    <filter id="shadow2" x="-5%" y="-5%" width="110%" height="115%">
      <feDropShadow dx="1" dy="2" stdDeviation="2" flood-color="#000000" flood-opacity="0.10"/>
    </filter>
    <marker id="arrow2" markerWidth="9" markerHeight="6" refX="8" refY="3" orient="auto">
      <polygon points="0 0, 9 3, 0 6" fill="#2d3748" />
    </marker>
    <marker id="arrowGreen" markerWidth="9" markerHeight="6" refX="8" refY="3" orient="auto">
      <polygon points="0 0, 9 3, 0 6" fill="#276749" />
    </marker>
    <marker id="arrowBlue" markerWidth="9" markerHeight="6" refX="8" refY="3" orient="auto">
      <polygon points="0 0, 9 3, 0 6" fill="#2b6cb0" />
    </marker>
  </defs>

  <!-- Main Title Banner -->
  <rect x="15" y="8" width="890" height="34" rx="6" fill="#1e3a8a"/>
  <text x="460" y="31" fill="#ffffff" font-size="13.5" font-weight="bold" text-anchor="middle">FIGURE 2: PROPOSED SECUREAUDIO TRACE ARCHITECTURE &amp; VERIFICATION PIPELINE</text>

  <!-- Subsystem 1: Signal Processing Subsystem -->
  <rect x="15" y="52" width="890" height="150" rx="8" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="4,4"/>
  <rect x="25" y="58" width="280" height="20" rx="4" fill="#334155"/>
  <text x="165" y="73" fill="#ffffff" font-size="10.5" font-weight="bold" text-anchor="middle">1. ACOUSTIC SIGNAL EMBEDDING SUBSYSTEM</text>

  <!-- Step 1: Input -->
  <g filter="url(#shadow2)">
    <rect x="30" y="90" width="145" height="52" rx="6" fill="#ffffff" stroke="#0284c7" stroke-width="1.8"/>
    <text x="102" y="112" fill="#0369a1" font-size="11.5" font-weight="bold" text-anchor="middle">Host Audio x(t)</text>
    <text x="102" y="130" fill="#64748b" font-size="9.5" text-anchor="middle">16 kHz Mono PCM</text>
  </g>

  <!-- Step 2: Stage 1 + Level-4 DWT -->
  <g filter="url(#shadow2)">
    <rect x="205" y="88" width="135" height="56" rx="6" fill="#ffffff" stroke="#0284c7" stroke-width="1.8"/>
    <text x="272" y="108" fill="#0369a1" font-size="11" font-weight="bold" text-anchor="middle">BPO=12 STFT +</text>
    <text x="272" y="123" fill="#0369a1" font-size="11" font-weight="bold" text-anchor="middle">Level-4 db4 DWT</text>
    <text x="272" y="138" fill="#64748b" font-size="8.8" text-anchor="middle">{cA4, cD4, cD3, cD2, cD1}</text>
  </g>

  <!-- Step 3: cD3 + cD2 Subbands -->
  <g filter="url(#shadow2)">
    <rect x="370" y="88" width="145" height="56" rx="6" fill="#f0f9ff" stroke="#0284c7" stroke-width="1.8"/>
    <text x="442" y="108" fill="#0369a1" font-size="11" font-weight="bold" text-anchor="middle">cD3 (90%) + cD2 (55%)</text>
    <text x="442" y="124" fill="#0284c7" font-size="9" font-weight="bold" text-anchor="middle">1–2 kHz + Weighted 2–4 kHz</text>
    <text x="442" y="138" fill="#64748b" font-size="8.5" text-anchor="middle">Time-Gated Envelope</text>
  </g>

  <!-- Step 4: DCT & Watermark Injection -->
  <g filter="url(#shadow2)">
    <rect x="545" y="85" width="175" height="62" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="2"/>
    <text x="632" y="105" fill="#065f46" font-size="10.8" font-weight="bold" text-anchor="middle">Type-II DCT Modulation</text>
    <text x="632" y="121" fill="#047857" font-size="9" text-anchor="middle">+ 512-bit PBKDF2-HMAC PRF</text>
    <text x="632" y="137" fill="#059669" font-size="8.8" font-weight="bold" text-anchor="middle">Closed-Loop alpha=0.010</text>
  </g>

  <!-- Step 5: IDCT / IDWT Output -->
  <g filter="url(#shadow2)">
    <rect x="750" y="88" width="145" height="56" rx="6" fill="#f0fdf4" stroke="#16a34a" stroke-width="2"/>
    <text x="822" y="108" fill="#15803d" font-size="11" font-weight="bold" text-anchor="middle">Watermarked Audio</text>
    <text x="822" y="124" fill="#16a34a" font-size="9" font-weight="bold" text-anchor="middle">Test PESQ 4.524 | SNR 24.96 dB</text>
    <text x="822" y="138" fill="#15803d" font-size="8.5" text-anchor="middle">Joint Pass: 42/60 (70.0%)</text>
  </g>

  <!-- Connectors Subsystem 1 -->
  <line x1="175" y1="116" x2="203" y2="116" stroke="#334155" stroke-width="1.8" marker-end="url(#arrow2)"/>
  <line x1="340" y1="116" x2="368" y2="116" stroke="#334155" stroke-width="1.8" marker-end="url(#arrow2)"/>
  <line x1="515" y1="116" x2="543" y2="116" stroke="#334155" stroke-width="1.8" marker-end="url(#arrow2)"/>
  <line x1="720" y1="116" x2="748" y2="116" stroke="#334155" stroke-width="1.8" marker-end="url(#arrow2)"/>

  <!-- Subsystem 2: Dual-Layer Verification Subsystem -->
  <rect x="15" y="215" width="890" height="235" rx="8" fill="#fbfbfe" stroke="#6366f1" stroke-width="1.5" stroke-dasharray="4,4"/>
  <rect x="25" y="221" width="310" height="20" rx="4" fill="#4338ca"/>
  <text x="180" y="236" fill="#ffffff" font-size="10.5" font-weight="bold" text-anchor="middle">2. DUAL-LAYER VERIFICATION &amp; PROVENANCE ARBITER</text>

  <!-- Flow down to verification -->
  <path d="M 822 142 L 822 185 L 105 185 L 105 255" fill="none" stroke="#4f46e5" stroke-width="2" marker-end="url(#arrow2)"/>

  <!-- Test Audio Input Node in Subsystem 2 -->
  <g filter="url(#shadow2)">
    <rect x="30" y="255" width="150" height="50" rx="6" fill="#eef2ff" stroke="#6366f1" stroke-width="1.8"/>
    <text x="105" y="277" fill="#3730a3" font-size="11" font-weight="bold" text-anchor="middle">Disputed Audio</text>
    <text x="105" y="294" fill="#6366f1" font-size="9.5" text-anchor="middle">Unknown Provenance</text>
  </g>

  <!-- Branch 1: Layer 1 Passive Steganalysis Sniffer -->
  <g filter="url(#shadow2)">
    <rect x="210" y="245" width="250" height="70" rx="6" fill="#fffbeb" stroke="#d97706" stroke-width="1.8"/>
    <text x="335" y="267" fill="#b45309" font-size="11" font-weight="bold" text-anchor="middle">Layer 1: Passive Steganalysis</text>
    <text x="335" y="284" fill="#78350f" font-size="9.5" text-anchor="middle">Dual-Channel STFT + ResNet-18</text>
    <text x="335" y="302" fill="#d97706" font-size="8.0" font-weight="bold" text-anchor="middle">Non-Gating Probe (AUC ~ 0.50; Not Stealth Proof)</text>
  </g>

  <!-- Branch 2: Layer 2 Cryptographic Matched Filter -->
  <g filter="url(#shadow2)">
    <rect x="225" y="335" width="220" height="75" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="2"/>
    <text x="335" y="356" fill="#065f46" font-size="11" font-weight="bold" text-anchor="middle">Layer 2: Cryptographic Matched-Filter</text>
    <text x="335" y="373" fill="#047857" font-size="9.5" text-anchor="middle">Authorized 512-bit PRF Key K (M=6)</text>
    <text x="335" y="391" fill="#059669" font-size="9.2" font-weight="bold" text-anchor="middle">Z_max >= 4.05 (1/5,400 Held-Out FAR)</text>
  </g>

  <!-- Branch 3: Cryptographic Provenance Ledger -->
  <g filter="url(#shadow2)">
    <rect x="480" y="335" width="180" height="75" rx="6" fill="#fdf4ff" stroke="#a855f7" stroke-width="1.8"/>
    <text x="570" y="356" fill="#6b21a8" font-size="11" font-weight="bold" text-anchor="middle">RFC 8032 TSA Ledger</text>
    <text x="570" y="373" fill="#581c87" font-size="9.5" text-anchor="middle">Ed25519 Canonical v2.2</text>
    <text x="570" y="391" fill="#7e22ce" font-size="9" font-weight="bold" text-anchor="middle">Enrolled Owner Fingerprint</text>
  </g>

  <!-- Master Arbiter Engine -->
  <g filter="url(#shadow2)">
    <rect x="695" y="275" width="200" height="110" rx="8" fill="#1e293b" stroke="#0f172a" stroke-width="2"/>
    <text x="795" y="303" fill="#38bdf8" font-size="12" font-weight="bold" text-anchor="middle">DISPUTE ARBITER</text>
    <text x="795" y="323" fill="#ffffff" font-size="10.5" text-anchor="middle">1. Matched Filter Recovery</text>
    <text x="795" y="341" fill="#ffffff" font-size="10.5" text-anchor="middle">2. Monotonic Ledger Prior</text>
    <text x="795" y="362" fill="#4ade80" font-size="10.5" font-weight="bold" text-anchor="middle">VERDICT: CONFIRMED</text>
    <text x="795" y="378" fill="#cbd5e1" font-size="8.5" text-anchor="middle">Alice Genesis Prior T0 &lt; Bob T1</text>
  </g>

  <!-- Connectors Subsystem 2 -->
  <path d="M 180 280 L 208 280" fill="none" stroke="#6366f1" stroke-width="1.8" marker-end="url(#arrow2)"/>
  <path d="M 140 305 L 140 372 L 223 372" fill="none" stroke="#6366f1" stroke-width="1.8" marker-end="url(#arrow2)"/>
  <path d="M 460 280 L 693 310" fill="none" stroke="#d97706" stroke-width="1.8" marker-end="url(#arrow2)"/>
  <path d="M 445 372 L 478 372" fill="none" stroke="#059669" stroke-width="1.8" marker-end="url(#arrowGreen)"/>
  <path d="M 660 372 L 693 355" fill="none" stroke="#7e22ce" stroke-width="1.8" marker-end="url(#arrow2)"/>
</svg>"""


def build_figure3_dispute_arbitration_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 340" width="100%" height="340" style="background:#ffffff; font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
  <defs>
    <filter id="shadow3" x="-5%" y="-5%" width="110%" height="115%">
      <feDropShadow dx="1" dy="2" stdDeviation="2" flood-color="#000000" flood-opacity="0.08"/>
    </filter>
    <marker id="arrowSeq" markerWidth="9" markerHeight="6" refX="8" refY="3" orient="auto">
      <polygon points="0 0, 9 3, 0 6" fill="#1e293b" />
    </marker>
  </defs>

  <!-- Title -->
  <rect x="20" y="8" width="840" height="32" rx="6" fill="#0f172a"/>
  <text x="440" y="29" fill="#ffffff" font-size="13" font-weight="bold" text-anchor="middle">FIGURE 3: DUAL-CLAIMANT OVERWRITING DISPUTE RESOLUTION PROTOCOL (AAAI-26)</text>

  <!-- Lifeline Columns -->
  <!-- Col 1: Alice -->
  <rect x="40" y="52" width="150" height="36" rx="6" fill="#eff6ff" stroke="#3b82f6" stroke-width="2"/>
  <text x="115" y="75" fill="#1d4ed8" font-size="12" font-weight="bold" text-anchor="middle">Alice (Author)</text>
  <line x1="115" y1="88" x2="115" y2="320" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="4,4"/>

  <!-- Col 2: Bob -->
  <rect x="260" y="52" width="150" height="36" rx="6" fill="#fef2f2" stroke="#ef4444" stroke-width="2"/>
  <text x="335" y="75" fill="#b91c1c" font-size="12" font-weight="bold" text-anchor="middle">Bob (Overwriter)</text>
  <line x1="335" y1="88" x2="335" y2="320" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="4,4"/>

  <!-- Col 3: TSA -->
  <rect x="480" y="52" width="160" height="36" rx="6" fill="#faf5ff" stroke="#a855f7" stroke-width="2"/>
  <text x="560" y="75" fill="#7e22ce" font-size="12" font-weight="bold" text-anchor="middle">TSA Authority Ledger</text>
  <line x1="560" y1="88" x2="560" y2="320" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="4,4"/>

  <!-- Col 4: Arbiter -->
  <rect x="700" y="52" width="140" height="36" rx="6" fill="#f0fdf4" stroke="#22c55e" stroke-width="2"/>
  <text x="770" y="75" fill="#15803d" font-size="12" font-weight="bold" text-anchor="middle">Dispute Arbiter</text>
  <line x1="770" y1="88" x2="770" y2="320" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="4,4"/>

  <!-- Step 1: Alice registers T0 -->
  <line x1="115" y1="115" x2="558" y2="115" stroke="#1d4ed8" stroke-width="1.8" marker-end="url(#arrowSeq)"/>
  <rect x="210" y="103" width="260" height="22" rx="4" fill="#ffffff" stroke="#bfdbfe"/>
  <text x="340" y="118" fill="#1e40af" font-size="10" font-weight="bold" text-anchor="middle">1. Embed W_Alice (K_Alice) &amp; Register Genesis (T0)</text>

  <!-- Step 2: Bob overwrites at T1 -->
  <line x1="335" y1="150" x2="558" y2="150" stroke="#b91c1c" stroke-width="1.8" marker-end="url(#arrowSeq)"/>
  <rect x="360" y="138" width="180" height="22" rx="4" fill="#ffffff" stroke="#fecaca"/>
  <text x="450" y="153" fill="#991b1b" font-size="10" font-weight="bold" text-anchor="middle">2. Overwrite W_Bob (K_Bob) at T1</text>

  <!-- Step 3: Alice files dispute -->
  <line x1="115" y1="185" x2="768" y2="185" stroke="#1e293b" stroke-width="1.5" marker-end="url(#arrowSeq)"/>
  <rect x="320" y="173" width="240" height="22" rx="4" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="440" y="188" fill="#0f172a" font-size="10" text-anchor="middle">3. Submit Disputed Audio &amp; K_Alice to Arbiter</text>

  <!-- Step 4: Bob defends -->
  <line x1="335" y1="215" x2="768" y2="215" stroke="#1e293b" stroke-width="1.5" marker-end="url(#arrowSeq)"/>
  <rect x="420" y="203" width="220" height="22" rx="4" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="530" y="218" fill="#0f172a" font-size="10" text-anchor="middle">4. Defend with K_Bob Claiming Ownership</text>

  <!-- Step 5: Arbiter tests correlation -->
  <rect x="680" y="240" width="180" height="38" rx="5" fill="#fef3c7" stroke="#d97706"/>
  <text x="770" y="255" fill="#92400e" font-size="9.5" font-weight="bold" text-anchor="middle">5. Collision Detection:</text>
  <text x="770" y="270" fill="#78350f" font-size="9" text-anchor="middle">Z_Alice = 7.79; Z_Bob = 8.23</text>

  <!-- Step 6: Query TSA & Final Resolution -->
  <line x1="770" y1="290" x2="562" y2="290" stroke="#7e22ce" stroke-width="1.5" stroke-dasharray="3,3" marker-end="url(#arrowSeq)"/>
  <line x1="560" y1="310" x2="768" y2="310" stroke="#15803d" stroke-width="2" marker-end="url(#arrowSeq)"/>
  <rect x="585" y="298" width="160" height="22" rx="4" fill="#dcfce7" stroke="#22c55e"/>
  <text x="665" y="313" fill="#14532d" font-size="9.5" font-weight="bold" text-anchor="middle">6. T0 &lt; T1: Alice Wins Ownership</text>
</svg>"""


def generate_all():
    f1 = build_figure1_threat_model_svg()
    (FIGURES_DIR / "figure1_threat_model.svg").write_text(f1, encoding="utf-8")
    
    f2 = build_figure2_architecture_svg()
    (FIGURES_DIR / "figure2_system_architecture.svg").write_text(f2, encoding="utf-8")
    
    f3 = build_figure3_dispute_arbitration_svg()
    (FIGURES_DIR / "figure3_dispute_arbitration.svg").write_text(f3, encoding="utf-8")

    print("[OK] Generated all 3 publication vector SVGs in outputs/figures/")

if __name__ == "__main__":
    generate_all()
