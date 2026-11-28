from pathlib import Path
import os
import re
import io
import sys
import subprocess
if str(Path(__file__).resolve().parent.parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
_mpl_dir = Path(__file__).resolve().parent.parent / "outputs" / ".mplconfig"
_mpl_dir.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_mpl_dir))
import markdown
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def clean_xml_string(s):
    if not isinstance(s, str):
        return s
    return re.sub(r'[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD]', '', s)

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def render_math_to_svg(eq_str):
    eq = eq_str.strip()
    eq = re.sub(r'\\le\b', r'\\leq', eq)
    eq = re.sub(r'\\ge\b', r'\\geq', eq)
    eq = eq.replace(r'\quad', ' ').replace(r'\qquad', '  ')
    eq = eq.replace(r'\implies', r'\rightarrow')
    eq = eq.replace(r'\mathbb{E}', r'E')
    eq = eq.replace(r'\mathbb{P}', r'P')
    eq = eq.replace(r'\mathbb{R}', r'R')
    eq = eq.replace(r'\pmod', r'\mathrm{mod}')
    eq = eq.replace(r'\dots', r'\ldots')
    eq = eq.replace(r'\sim', r'\approx')
    eq = eq.replace(r'\langle', r'\langle ')
    eq = eq.replace(r'\rangle', r'\rangle')
    
    if r'\begin{cases}' in eq_str:
        return False, "use clean html cases fallback"
    fig = plt.figure(figsize=(0.01, 0.01))
    try:
        eq_clean = ' '.join(eq.split())
        fig.text(0, 0, f'${eq_clean}$', fontsize=12)
            
        buf = io.BytesIO()
        fig.savefig(buf, format='svg', bbox_inches='tight', pad_inches=0.04, transparent=True)
        svg = buf.getvalue().decode('utf-8')
        svg = re.sub(r'<\?xml.*?\?>', '', svg)
        svg = re.sub(r'<!DOCTYPE.*?>', '', svg)
        return True, svg.strip()
    except Exception as e:
        return False, str(e)
    finally:
        plt.close(fig)

def clean_inline_math(match, max_len=160):
    content = match.group(1).strip()
    if len(content) > max_len or ('\n' in content and max_len <= 160):
        return match.group(0)
    
    r = content
    r = r.replace(r'\left(', '(').replace(r'\right)', ')').replace(r'\left', '').replace(r'\right', '')
    r = r.replace(r'\big(', '(').replace(r'\big)', ')').replace(r'\Big(', '(').replace(r'\Big)', ')')
    r = re.sub(r'\\text\{([^}]+)\}', r'\1', r)
    r = re.sub(r'\\mathrm\{([^}]+)\}', r'\1', r)
    r = re.sub(r'\\mathbf\{([^}]+)\}', r'<b>\1</b>', r)
    r = re.sub(r'\\mathit\{([^}]+)\}', r'<i>\1</i>', r)
    r = re.sub(r'\\mathcal\{([^}]+)\}', r'<i>\1</i>', r)
    r = re.sub(r'\\mathbb\{([A-Z])\}', r'<b>\1</b>', r)
    r = re.sub(r'\\hat\{([^}]+)\}', r'\1&#770;', r)
    r = re.sub(r'\\tilde\{([^}]+)\}', r'\1&#771;', r)
    r = re.sub(r'\\bar\{([^}]+)\}', r'\1&#772;', r)
    r = re.sub(r'\\sqrt\{([^}]+)\}', r'&radic;(\1)', r)
    r = re.sub(r'\\lceil\s*([^\\|]+?)\s*\\rceil', r'&lceil;\1&rceil;', r)
    r = r.replace(r'\lceil', '&lceil;').replace(r'\rceil', '&rceil;')
    r = r.replace(r'\lfloor', '&lfloor;').replace(r'\rfloor', '&rfloor;')
    r = r.replace(r'\dots', '&hellip;').replace(r'\ldots', '&hellip;').replace(r'\cdots', '&hellip;')
    r = r.replace(r'\cdot', '&middot;').replace(r'\subset', '&sub;').replace(r'\land', '&and;').replace(r'\lor', '&or;')
    r = r.replace(r'\max', 'max').replace(r'\min', 'min').replace(r'\exp', 'exp').replace(r'\sum', '&Sigma;')
    r = r.replace(r'\Delta', '&Delta;').replace(r'\Phi', '&Phi;').replace(r'\eta', '&eta;')
    r = r.replace(r'\rho', '&rho;').replace(r'\theta', '&theta;')
    r = r.replace(r'\geq', '&ge;').replace(r'\leq', '&le;').replace(r'\ge', '&ge;').replace(r'\le', '&le;')
    r = r.replace(r'\neq', '&ne;').replace(r'\mathbb{I}', 'I')
    r = r.replace(r'\alpha', '&alpha;').replace(r'\tau', '&tau;')
    r = r.replace(r'\gamma', '&gamma;').replace(r'\sigma', '&sigma;')
    r = r.replace(r'\mu', '&mu;').replace(r'\times', '&times;')
    r = r.replace(r'\approx', '&asymp;').replace(r'\sim', '~').replace(r'\%', '%').replace(r'\in', '&isin;')
    r = r.replace(r'\gg', '&gt;&gt;').replace(r'\ll', '&lt;&lt;')
    r = r.replace(r'\pm', '&plusmn;')
    r = r.replace(r'\to', '&rarr;').replace(r'\implies', '&rArr;')
    r = r.replace(r'\pmod', 'mod').replace(r'\|', '||').replace(r'\qquad', '  ').replace(r'\quad', ' ').replace(r'\,', ' ').replace(r'\;', ' ')
    r = r.replace(r'\langle', '&lang;').replace(r'\rangle', '&rang;')
    r = r.replace(r'\{', '&#123;').replace(r'\}', '&#125;')
    r = r.replace('{,}', ',')
    r = re.sub(r'\_\{([^}]+)\}', r'<sub>\1</sub>', r)
    r = re.sub(r'\^\{([^}]+)\}', r'<sup>\1</sup>', r)
    r = re.sub(r'\_([A-Za-z0-9])', r'<sub>\1</sub>', r)
    r = re.sub(r'\^([A-Za-z0-9*])', r'<sup>\1</sup>', r)
    return f"<i>{r}</i>"

def markdown_to_html(md_path, html_path, title="SecureAudio Trace Document", landscape=False):
    """
    Renders markdown to publication-grade HTML with offline vector-rendered SVG math
    (Finding M02 Resolution) and high-contrast vector diagrams.
    """
    with open(md_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    # Clean GitHub-style alert tags ([!IMPORTANT], [!NOTE], [!TIP], etc.)
    md_text = re.sub(r'>\s*\[!(IMPORTANT|NOTE|TIP|WARNING)\]\s*\r?\n>\s*', r'> **\1:** ', md_text)
    md_text = re.sub(r'\[!(IMPORTANT|NOTE|TIP|WARNING)\]\s*', r'**\1:** ', md_text)

    # Always regenerate offline vector figures cleanly so code/doc updates stay in sync
    fig_dir = Path("outputs/figures")
    fig_dir.mkdir(parents=True, exist_ok=True)
    f1_path = fig_dir / "figure1_threat_model.svg"
    f2_path = fig_dir / "figure2_system_architecture.svg"
    f3_path = fig_dir / "figure3_dispute_arbitration.svg"
    try:
        import scripts.generate_architecture_figures as gaf
        gaf.generate_all()
    except Exception:
        pass

    mermaid_figures = []
    for fp in [f1_path, f2_path, f3_path]:
        if fp.exists():
            mermaid_figures.append(fp.read_text(encoding="utf-8"))

    # Pre-render all display math blocks ($$...$$) to vector SVGs offline (Finding M02 & H07)
    # Using alphanumeric placeholder without double underscores to prevent markdown bold mangling
    svg_map = {}
    def replace_display_math(match):
        eq = match.group(1)
        ok, svg = render_math_to_svg(eq)
        if ok:
            key = f"DIVMATHSVGBLOCK{len(svg_map)}END"
            svg_map[key] = f'<div class="math-display" style="text-align: center; margin: 14px 0; overflow-x: auto;">{svg}</div>'
            return f"\n\n{key}\n\n"
        # Clean HTML fallback when matplotlib mathtext lacks a macro (e.g. \big, \odot, cases)
        fallback_txt = eq.replace(r'\begin{cases}', '').replace(r'\end{cases}', '').replace(r'\Big', '').replace(r'\big', '').replace(r'\odot', '&#8857;').replace(r'\\', '<br/>').replace(' & ', ' &#8212; ')
        class _M:
            def group(self, _i):
                return fallback_txt
        rendered = clean_inline_math(_M(), max_len=1200)
        key = f"DIVMATHSVGBLOCK{len(svg_map)}END"
        svg_map[key] = f'<div class="math-display" style="text-align: center; margin: 14px 0; font-family: Georgia, serif; font-size: 10.5pt;">{rendered}</div>'
        return f"\n\n{key}\n\n"

    md_processed = re.sub(r'\$\$(.*?)\$\$', replace_display_math, md_text, flags=re.DOTALL)
    md_processed = re.sub(r'(?<!\$)\$([^$\n]+)\$(?!\$)', clean_inline_math, md_processed)

    from markdown.extensions.toc import TocExtension
    html_content = markdown.markdown(md_processed, extensions=['tables', 'fenced_code', TocExtension(toc_depth="2-3")])
    html_content = re.sub(r'<li><a href="#table-of-contents">Table of Contents</a></li>\s*', '', html_content)
    html_content = re.sub(r'<li><a href="#institutional-dissertation[^"]*">[^<]*</a></li>\s*', '', html_content)
    html_content = re.sub(r'<li><a href="#authoritative-current-results[^"]*">[^<]*</a></li>\s*', '', html_content)
    html_content = re.sub(r'<li><a href="#executive-abstract">[^<]*</a></li>\s*', '', html_content)

    # Inject rendered vector SVGs
    for k, v in svg_map.items():
        html_content = html_content.replace(f"<p>{k}</p>", v)
        html_content = html_content.replace(k, v)

    # Convert language-mermaid blocks to self-contained vector SVGs offline (Finding H07 Resolution)
    mermaid_idx = 0
    def replace_mermaid_with_svg(match):
        nonlocal mermaid_idx
        if mermaid_idx < len(mermaid_figures):
            svg_content = mermaid_figures[mermaid_idx]
            mermaid_idx += 1
            return f'<div class="system-diagram-container" style="text-align: center; margin: 20px 0; overflow-x: auto;">{svg_content}</div>'
        return f'<div class="mermaid">{match.group(1)}</div>'

    html_content = re.sub(
        r'<pre><code class="language-mermaid">(.*?)</code></pre>',
        replace_mermaid_with_svg,
        html_content,
        flags=re.DOTALL
    )

    # Insert zero-width break opportunities (<wbr>) after underscores, slashes, colons, and dots inside <code>...</code>
    # so long identifiers/paths/hashes wrap cleanly at natural token boundaries without forcing wide tables to shrink page width
    # or splitting numbers/words mid-digit!
    def _add_wbr_to_code(m):
        inner = m.group(1)
        inner = re.sub(r'([_/\\:=,])', r'\1<wbr>', inner)
        # For long hex SHA-256 digests (>32 hex chars), allow breaking every 16 hex chars
        inner = re.sub(r'([0-9a-fA-F]{16})(?=[0-9a-fA-F]{12,})', r'\1<wbr>', inner)
        return f'<code>{inner}</code>'

    html_content = re.sub(r'<code>(.*?)</code>', _add_wbr_to_code, html_content, flags=re.DOTALL)

    page_size_css = "A4 landscape" if landscape else "A4"
    page_margin_css = "12mm 12mm 14mm 12mm" if landscape else "16mm 14mm 16mm 14mm"
    table_font_pt = "10.0pt" if landscape else "9.8pt"
    table_code_pt = "9.5pt" if landscape else "9.2pt"

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <!-- MathJax 3 for crisp LaTeX mathematical equation rendering (Addresses Finding H07) -->
    <script>
    window.MathJax = {{
      tex: {{
        inlineMath: [['$', '$'], ['\\\\(', '\\\\)']],
        displayMath: [['$$', '$$'], ['\\\\[', '\\\\]']],
        processEscapes: true
      }},
      svg: {{
        fontCache: 'global'
      }}
    }};
    </script>
    <script async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
    
    <!-- Mermaid for Vector Diagrams (Addresses Finding H07) -->
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <script>
    document.addEventListener("DOMContentLoaded", function() {{
        if (typeof mermaid !== 'undefined') {{
            mermaid.initialize({{
                startOnLoad: true,
                theme: 'neutral',
                flowchart: {{ useMaxWidth: true, htmlLabels: true, curve: 'basis' }}
            }});
        }}
    }});
    </script>
    <style>
        @page {{
            size: {page_size_css};
            margin: {page_margin_css};
            @bottom-right {{
                content: "Page " counter(page) " of " counter(pages);
            }}
        }}
        body {{
            font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif;
            font-size: 11.0pt;
            line-height: 1.55;
            color: #1a202c;
            max-width: 100%;
            margin: 0 auto;
            padding: 12px;
        }}
        @media print {{
            body {{
                max-width: 100%;
                width: 100%;
                margin: 0;
                padding: 0;
            }}
        }}
        h1 {{
            color: #1a365d;
            font-size: 19pt;
            border-bottom: 2px solid #2b6cb0;
            padding-bottom: 8px;
            margin-top: 22px;
            letter-spacing: -0.3px;
        }}
        h2 {{
            color: #2b6cb0;
            font-size: 14pt;
            border-bottom: 1.5px solid #e2e8f0;
            padding-bottom: 6px;
            margin-top: 22px;
            page-break-after: avoid;
        }}
        h3 {{
            color: #2d3748;
            font-size: 12pt;
            margin-top: 16px;
            page-break-after: avoid;
        }}
        h4 {{
            color: #4a5568;
            font-size: 11pt;
            margin-top: 12px;
            page-break-after: avoid;
        }}
        table {{
            width: 100%;
            max-width: 100%;
            table-layout: auto;
            border-collapse: collapse;
            margin: 12px 0;
            font-size: {table_font_pt};
            line-height: 1.40;
            page-break-inside: auto;
            break-inside: auto;
        }}
        thead {{
            display: table-header-group;
        }}
        tbody {{
            display: table-row-group;
        }}
        tr {{
            page-break-inside: avoid;
            break-inside: avoid;
            page-break-after: auto;
        }}
        th, td {{
            border: 1px solid #cbd5e0;
            padding: 5px 6.5px;
            text-align: left;
            vertical-align: top;
            overflow-wrap: break-word;
            word-break: normal;
        }}
        th {{
            background-color: #ebf8ff;
            color: #1a365d;
            font-weight: 600;
            font-size: {table_font_pt};
            white-space: normal;
        }}
        table code {{
            font-size: {table_code_pt};
            padding: 0 2px;
            overflow-wrap: break-word;
            word-break: normal;
        }}
        tr:nth-child(even) {{
            background-color: #f7fafc;
        }}
        code {{
            background-color: #edf2f7;
            padding: 1px 4px;
            border-radius: 3px;
            font-family: 'Consolas', 'Cascadia Code', monospace;
            font-size: 9.2pt;
            color: #805ad5;
            overflow-wrap: break-word;
            word-break: normal;
            white-space: normal;
        }}
        pre {{
            background-color: #1a202c;
            color: #f7fafc;
            padding: 10px 12px;
            border-radius: 6px;
            overflow-x: hidden;
            white-space: pre-wrap;
            word-break: break-word;
            font-family: 'Consolas', monospace;
            font-size: 9.2pt;
            line-height: 1.45;
        }}
        blockquote {{
            border-left: 4px solid #3182ce;
            margin: 16px 0;
            padding: 10px 16px;
            background-color: #ebf8ff;
            color: #2b6cb0;
            border-radius: 0 4px 4px 0;
        }}
        hr {{
            border: none;
            border-top: 1px solid #e2e8f0;
            margin: 22px 0;
        }}
        /* High-Contrast Equation & Diagram Styling (Finding H07) */
        .math-display, .MathJax_Display {{
            margin: 14px 0 !important;
            padding: 8px 12px !important;
            background-color: #f8fafc !important;
            border-radius: 4px !important;
            border-left: 3px solid #2b6cb0 !important;
            color: #1a365d !important;
        }}
        .mermaid {{
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            padding: 16px;
            margin: 16px 0;
            text-align: center;
        }}
        div.toc {{
            background-color: #f8fafc;
            border: 1px solid #cbd5e1;
            border-left: 4px solid #2b6cb0;
            border-radius: 6px;
            padding: 10px 18px;
            margin: 12px 0 18px 0;
            font-size: 9pt;
            line-height: 1.45;
        }}
        div.toc ul {{
            margin: 3px 0;
            padding-left: 18px;
        }}
        div.toc li {{
            margin: 2px 0;
        }}
        div.toc a {{
            color: #1e3a8a;
            text-decoration: none;
        }}
    </style>
</head>
<body>
    {html_content}
</body>
</html>
"""
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(full_html)
    print(f"Generated HTML: {html_path}")

def html_to_pdf(html_path, pdf_path):
    """
    Renders HTML to PDF using Chrome Headless with virtual time budget
    to ensure MathJax and vector diagrams are fully typeset before export.
    """
    browser_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    ]
    browser = None
    for p in browser_paths:
        if os.path.exists(p):
            browser = p
            break
    if not browser:
        raise RuntimeError("Error: No Chromium browser found for PDF generation.")

    abs_html = os.path.abspath(html_path)
    abs_pdf = os.path.abspath(pdf_path)

    if os.path.exists(abs_pdf):
        os.remove(abs_pdf)

    cmd = [
        browser,
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        "--run-all-compositor-stages-before-draw",
        "--virtual-time-budget=2000",
        f"--print-to-pdf={abs_pdf}",
        abs_html
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if not os.path.exists(abs_pdf) or os.path.getsize(abs_pdf) == 0:
        raise RuntimeError(f"Failed to generate fresh PDF: {pdf_path}. Return code: {res.returncode}. Stderr: {res.stderr}")

    print(f"Generated Fresh PDF: {pdf_path} ({os.path.getsize(abs_pdf):,} bytes)")
    return True

def _clean_md_inline_for_docx(text: str) -> str:
    """Strips raw Markdown syntax and converts inline/display LaTeX cleanly for DOCX runs."""
    s = clean_xml_string(text)
    s = re.sub(r'\[!(IMPORTANT|NOTE|TIP|WARNING)\]\s*', r'\1: ', s)
    s = s.replace('<br>', '\n').replace('<br/>', '\n').replace('<br />', '\n')
    s = re.sub(r'`([^`]+)`', r'\1', s)
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1 (\2)', s)
    def _clean_m(m_or_s):
        r = m_or_s.group(1) if hasattr(m_or_s, 'group') else m_or_s
        r = (r.replace(r'\left(', '(').replace(r'\right)', ')').replace(r'\left', '').replace(r'\right', '')
              .replace(r'\big(', '(').replace(r'\big)', ')').replace(r'\Big(', '(').replace(r'\Big)', ')')
              .replace(r'\begin{cases}', '').replace(r'\end{cases}', '').replace(r'\end', ''))
        r = re.sub(r'\\text\{([^}]*)\}', r'\1', r)
        r = re.sub(r'\\mathrm\{([^}]*)\}', r'\1', r)
        r = re.sub(r'\\mathbf\{([^}]*)\}', r'\1', r)
        r = re.sub(r'\\mathcal\{([^}]*)\}', r'\1', r)
        r = re.sub(r'\\bar\{\\mathbf\{([^}]*)\}\}', r'\1_bar', r)
        r = re.sub(r'\\bar\{([^}]*)\}', r'\1_bar', r)
        r = re.sub(r'\\frac\{([^{}]+)\}\{([^{}]+)\}', r'(\1) / (\2)', r)
        r = (r.replace(r'\alpha', 'α').replace(r'\tau', 'τ').replace(r'\rho', 'ρ')
              .replace(r'\gamma', 'γ').replace(r'\sigma', 'σ').replace(r'\mu', 'μ')
              .replace(r'\eta', 'η').replace(r'\Delta', 'Δ').replace(r'\Phi', 'Φ')
              .replace(r'\mathbb{E}', 'E').replace(r'\mathbb{R}', 'R').replace(r'\mathbb{I}', 'I')
              .replace(r'\geq', '≥').replace(r'\leq', '≤').replace(r'\ge', '≥').replace(r'\le', '≤')
              .replace(r'\neq', '≠').replace(r'\approx', '≈').replace(r'\sim', '~').replace(r'\%', '%')
              .replace(r'\subset', '⊂').replace(r'\in', '∈').replace(r'\land', '∧').replace(r'\lor', '∨')
              .replace(r'\pm', '±').replace(r'\times', '×').replace(r'\cdot', '·')
              .replace(r'\odot', '⊙').replace(r'\to', '→').replace(r'\implies', '⇒')
              .replace(r'\lceil', '⌈').replace(r'\rceil', '⌉').replace(r'\lfloor', '⌊').replace(r'\rfloor', '⌋')
              .replace(r'\max', 'max').replace(r'\min', 'min').replace(r'\exp', 'exp')
              .replace(r'\langle', '⟨').replace(r'\rangle', '⟩')
              .replace(r'\dots', '…').replace(r'\ldots', '…').replace(r'\cdots', '…')
              .replace(r'\qquad', '  ').replace(r'\quad', ' ').replace(r'\|', '||')
              .replace(r'\,', ' ').replace(r'\;', ' ').replace(r'\_', '_')
              .replace('{,}', ',').replace(r'\{', '{').replace(r'\}', '}').replace(r'\\', ' '))
        r = re.sub(r'_\{([^}]*)\}', r'_\1', r)
        r = re.sub(r'\^\{([^}]*)\}', r'^\1', r)
        return r.strip()
    s = re.sub(r'\$\$(.*?)\$\$', _clean_m, s, flags=re.DOTALL)
    s = re.sub(r'(?<!\$)\$([^$\n]+)\$(?!\$)', _clean_m, s)
    if re.search(r'\\(text|max|ge|le|implies|begin|end|sim|frac)', s):
        s = _clean_m(s)
    s = re.sub(r'(?<!\*)\*(?!\s)([^*\n]+?)(?<!\s)\*(?!\*)', r'\1', s)
    return s


def _insert_word_automatic_toc(doc, md_lines):
    """Inserts a native Word Automatic Table of Contents (TOC \\o '1-3' \\h \\z \\u) with pre-populated entries and updateFields=true."""
    settings_el = doc.settings.element
    if settings_el.find(qn('w:updateFields')) is None:
        upd = OxmlElement('w:updateFields')
        upd.set(qn('w:val'), 'true')
        settings_el.append(upd)

    p_toc = doc.add_paragraph()
    p_toc.paragraph_format.space_before = Pt(4)
    p_toc.paragraph_format.space_after = Pt(4)

    r_begin = p_toc.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    fld_begin.set(qn('w:dirty'), 'true')
    r_begin._r.append(fld_begin)

    r_instr = p_toc.add_run()
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    r_instr._r.append(instr)

    r_sep = p_toc.add_run()
    fld_sep = OxmlElement('w:fldChar')
    fld_sep.set(qn('w:fldCharType'), 'separate')
    r_sep._r.append(fld_sep)

    # Pre-populate visible TOC entries so the TOC is immediately readable even before Word refreshes page numbers
    in_cb = False
    for raw in md_lines:
        st = raw.strip()
        if st.startswith('```'):
            in_cb = not in_cb
            continue
        if in_cb:
            continue
        if st.startswith('## ') and not st.startswith('## Table of Contents'):
            title_txt = _clean_md_inline_for_docx(st[3:].strip()).replace('**', '')
            p_entry = doc.add_paragraph()
            p_entry.paragraph_format.left_indent = Inches(0.1)
            p_entry.paragraph_format.space_before = Pt(2)
            p_entry.paragraph_format.space_after = Pt(1)
            run_e = p_entry.add_run(title_txt)
            run_e.font.bold = True
            run_e.font.size = Pt(9.5)
            run_e.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)
        elif st.startswith('### ') and not st.startswith('### Institutional Dissertation Title Page') and not st.startswith('### Authoritative Current Results Register') and not st.startswith('### Executive Abstract'):
            title_txt = _clean_md_inline_for_docx(st[4:].strip()).replace('**', '')
            p_entry = doc.add_paragraph()
            p_entry.paragraph_format.left_indent = Inches(0.32)
            p_entry.paragraph_format.space_before = Pt(0)
            p_entry.paragraph_format.space_after = Pt(1)
            run_e = p_entry.add_run("• " + title_txt)
            run_e.font.size = Pt(8.8)
            run_e.font.color.rgb = RGBColor(0x2D, 0x37, 0x48)

    p_end = doc.add_paragraph()
    r_end = p_end.add_run()
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    r_end._r.append(fld_end)


def markdown_to_docx(md_path, docx_path):
    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # Render SVG architecture diagrams cleanly to temporary PNGs if Chromium/Edge available
    fig_pngs = []
    fig_dir = Path("outputs/figures")
    browser_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    browser = next((p for p in browser_paths if os.path.exists(p)), None)
    for svg_name, w, h in [
        ("figure1_threat_model.svg", 920, 290),
        ("figure2_system_architecture.svg", 960, 490),
        ("figure3_dispute_arbitration.svg", 920, 370),
    ]:
        sp = fig_dir / svg_name
        pp = fig_dir / svg_name.replace(".svg", ".png")
        if sp.exists() and browser:
            try:
                tmp_html = fig_dir / (svg_name + ".html")
                tmp_html.write_text(f"<html><body style='margin:0;background:#fff'>{sp.read_text(encoding='utf-8')}</body></html>", encoding="utf-8")
                subprocess.run(
                    [browser, "--headless", "--disable-gpu", "--no-sandbox", f"--window-size={w},{h}", f"--screenshot={pp.resolve()}", str(tmp_html.resolve())],
                    capture_output=True, text=True, timeout=20,
                )
                tmp_html.unlink(missing_ok=True)
            except Exception:
                pass
        fig_pngs.append(pp if pp.exists() else None)

    in_table = False
    table_rows = []
    in_code_block = False
    code_lang = ""
    code_lines = []
    mermaid_counter = 0

    def _flush_table():
        nonlocal table_rows, in_table
        if not table_rows:
            return
        num_cols = max(len(r) for r in table_rows)
        t = doc.add_table(rows=len(table_rows), cols=num_cols)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for r_idx, row_data in enumerate(table_rows):
            row = t.rows[r_idx]
            for c_idx, cell_value in enumerate(row_data):
                if c_idx < len(row.cells):
                    cell = row.cells[c_idx]
                    cleaned_val = _clean_md_inline_for_docx(cell_value).replace("**", "")
                    cell.text = cleaned_val
                    set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
                    for p in cell.paragraphs:
                        for run in p.runs:
                            run.font.size = Pt(9.0)
                    if r_idx == 0:
                        set_cell_background(cell, "EBF8FF")
                        for p in cell.paragraphs:
                            for r in p.runs:
                                r.font.bold = True
                                r.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)
                    elif r_idx % 2 == 1:
                        set_cell_background(cell, "F7FAFC")
        table_rows = []
        in_table = False
        doc.add_paragraph()

    def _add_formatted_runs(p, text_str, base_size=10.5, italic_all=False):
        cleaned = _clean_md_inline_for_docx(text_str)
        parts = re.split(r'(\*\*.*?\*\*)', cleaned)
        for part in parts:
            if not part:
                continue
            if part.startswith('**') and part.endswith('**') and len(part) >= 4:
                r = p.add_run(part[2:-2])
                r.font.bold = True
                r.font.size = Pt(base_size)
                if italic_all:
                    r.font.italic = True
            else:
                r = p.add_run(part.replace('**', ''))
                r.font.size = Pt(base_size)
                if italic_all:
                    r.font.italic = True

    for line in lines:
        raw_line = line.rstrip('\r\n')
        clean_line = clean_xml_string(raw_line)
        stripped = clean_line.strip()

        if stripped.startswith('```'):
            _flush_table()
            if not in_code_block:
                in_code_block = True
                code_lang = stripped[3:].strip().lower()
                code_lines = []
            else:
                if code_lang == "mermaid":
                    fig_png = fig_pngs[mermaid_counter] if mermaid_counter < len(fig_pngs) else None
                    mermaid_counter += 1
                    if fig_png and fig_png.exists():
                        p_img = doc.add_paragraph()
                        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        p_img.add_run().add_picture(str(fig_png), width=Inches(6.5))
                elif code_lines:
                    for cl in code_lines:
                        p = doc.add_paragraph()
                        p.paragraph_format.left_indent = Inches(0.25)
                        p.paragraph_format.space_after = Pt(1)
                        r = p.add_run(cl)
                        r.font.name = "Consolas"
                        r.font.size = Pt(8.5)
                in_code_block = False
                code_lang = ""
                code_lines = []
            continue

        if in_code_block:
            code_lines.append(clean_line)
            continue

        # Handle Tables
        if stripped.startswith('|') and stripped.endswith('|'):
            cells = [c.strip() for c in stripped.strip('|').split('|')]
            if all(set(c).issubset({'-', ':', ' '}) for c in cells):
                continue
            table_rows.append(cells)
            in_table = True
            continue
        else:
            _flush_table()

        if stripped == '[TOC]':
            _insert_word_automatic_toc(doc, lines)
            continue

        if stripped.startswith('# '):
            p = doc.add_paragraph(style='Heading 1')
            r = p.add_run(_clean_md_inline_for_docx(stripped[2:].strip()).replace('**', ''))
            r.font.size = Pt(18)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
        elif stripped.startswith('## '):
            p = doc.add_paragraph(style='Heading 2')
            r = p.add_run(_clean_md_inline_for_docx(stripped[3:].strip()).replace('**', ''))
            r.font.size = Pt(14)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x2B, 0x6C, 0xB0)
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(4)
        elif stripped.startswith('### '):
            hdr_txt = stripped[4:].strip()
            p = doc.add_paragraph(style='Heading 3')
            r = p.add_run(_clean_md_inline_for_docx(hdr_txt).replace('**', ''))
            r.font.size = Pt(11.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x2D, 0x37, 0x48)
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(3)
        elif stripped.startswith('#### '):
            hdr_txt = stripped[5:].strip()
            p = doc.add_paragraph(style='Heading 4')
            r = p.add_run(_clean_md_inline_for_docx(hdr_txt).replace('**', ''))
            r.font.size = Pt(10.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x2D, 0x37, 0x48)
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(2)
        elif stripped.startswith('>'):
            q_txt = stripped[1:].strip()
            if not q_txt or q_txt == '[!IMPORTANT]' or q_txt == '[!NOTE]':
                continue
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.35)
            p.paragraph_format.space_after = Pt(3)
            _add_formatted_runs(p, q_txt, base_size=9.8, italic_all=True)
            for r in p.runs:
                r.font.color.rgb = RGBColor(0x2B, 0x6C, 0xB0)
        elif stripped == '---':
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            r = p.add_run("―" * 50)
            r.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE0)
        elif stripped.startswith('* ') or stripped.startswith('- '):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.space_after = Pt(2)
            _add_formatted_runs(p, "• " + stripped[2:].strip(), base_size=10.0)
        elif stripped.startswith('└─'):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.45)
            p.paragraph_format.space_after = Pt(2)
            _add_formatted_runs(p, stripped, base_size=9.5)
        elif stripped:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(3)
            _add_formatted_runs(p, stripped, base_size=10.0)

    _flush_table()
    doc.save(docx_path)
    print(f"Generated DOCX: {docx_path}")


def html_to_docx(html_path, docx_path):
    """Generates an up-to-date DOCX directly from an HTML deliverable."""
    from html.parser import HTMLParser
    from pathlib import Path
    import html as _html

    class _Extractor(HTMLParser):
        def __init__(self):
            super().__init__()
            self.blocks = []
            self._tag = None
            self._buf = []
            self._in_body = False
            self._in_style_or_script = False
            self._in_table = False
            self._rows = []
            self._row = []
            self._in_cell = False
            self._skip_div = 0

        def handle_starttag(self, tag, attrs):
            attr_d = dict(attrs)
            if tag == "body":
                self._in_body = True
            elif tag in ("style", "script"):
                self._in_style_or_script = True
            elif self._in_body and tag == "div" and "no-print" in attr_d.get("class", ""):
                self._skip_div += 1
            elif self._skip_div and tag == "div":
                self._skip_div += 1
            elif not self._in_body or self._in_style_or_script or self._skip_div:
                return
            elif tag in ("h1", "h2", "h3", "h4", "p", "li", "pre", "blockquote"):
                if self._tag in ("blockquote", "li") and tag == "p":
                    if self._buf:
                        self._buf.append("\n")
                else:
                    self._flush()
                    self._tag = tag
            elif tag == "sub" and (self._in_cell or self._tag):
                self._buf.append("_")
            elif tag == "br":
                self._buf.append("\n")
            elif tag == "table":
                self._flush()
                self._in_table = True
                self._rows = []
            elif tag == "tr" and self._in_table:
                self._row = []
            elif tag in ("th", "td") and self._in_table:
                self._in_cell = True
                self._buf = []

        def handle_endtag(self, tag):
            if tag in ("style", "script"):
                self._in_style_or_script = False
            elif self._skip_div and tag == "div":
                self._skip_div -= 1
            elif tag in ("th", "td") and self._in_cell:
                self._row.append("".join(self._buf).strip())
                self._buf = []
                self._in_cell = False
            elif tag == "tr" and self._in_table and self._row:
                self._rows.append(self._row)
                self._row = []
            elif tag == "table" and self._in_table:
                if self._rows:
                    self.blocks.append(("table", self._rows))
                self._in_table = False
                self._rows = []
            elif tag in ("h1", "h2", "h3", "h4", "p", "li", "pre", "blockquote") and self._tag == tag:
                self._flush()

        def handle_data(self, data):
            if self._in_body and not self._in_style_or_script and not self._skip_div:
                if self._in_cell or self._tag:
                    self._buf.append(_html.unescape(data))

        def _flush(self):
            txt = "".join(self._buf).strip()
            self._buf = []
            if txt and self._tag:
                self.blocks.append((self._tag, txt))
            self._tag = None

    parser = _Extractor()
    parser.feed(Path(html_path).read_text(encoding="utf-8"))
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    for kind, payload in parser.blocks:
        if kind == "table":
            num_cols = max(len(r) for r in payload)
            t = doc.add_table(rows=len(payload), cols=num_cols)
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            for r_idx, row_data in enumerate(payload):
                for c_idx, val in enumerate(row_data):
                    if c_idx < len(t.rows[r_idx].cells):
                        cell = t.rows[r_idx].cells[c_idx]
                        cell.text = clean_xml_string(val)
                        set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
                        if r_idx == 0:
                            set_cell_background(cell, "EBF8FF")
                        elif r_idx % 2 == 1:
                            set_cell_background(cell, "F7FAFC")
            doc.add_paragraph()
            continue

        text = clean_xml_string(payload)
        style_map = {"h1": "Heading 1", "h2": "Heading 2", "h3": "Heading 3", "h4": "Heading 4"}
        p = doc.add_paragraph(style=style_map[kind]) if kind in style_map else doc.add_paragraph()
        r = p.add_run(text)
        if kind == "h1":
            r.font.size = Pt(18)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)
        elif kind == "h2":
            r.font.size = Pt(14)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x2B, 0x6C, 0xB0)
        elif kind in ("h3", "h4"):
            r.font.size = Pt(11.5)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x0D, 0x94, 0x88)
        elif kind == "pre":
            r.font.name = "Consolas"
            r.font.size = Pt(8.5)
        elif kind == "li":
            p.paragraph_format.left_indent = Inches(0.25)
            r.font.size = Pt(10)
        else:
            r.font.size = Pt(10)

    doc.save(docx_path)
    print(f"Generated DOCX: {docx_path}")


def build_all():
    print("=== BUILDING ALL VIVA DELIVERABLE FORMATS ===")
    
    # 1. Build Final_Research_Report Formats (from RESEARCH_PROPOSAL.md) & Separate Academic Research Proposal (from RESEARCH_PROPOSAL_ORIGINAL.md)
    prop_md = "RESEARCH_PROPOSAL.md"
    final_html = "Final_Research_Report.html"
    final_docx = "Final_Research_Report.docx"
    final_pdf = "Final_Research_Report.pdf"

    print("\n--- Compiling Final_Research_Report (17-Page Dissertation) ---")
    markdown_to_html(prop_md, final_html, title="SecureAudio Trace - Final Honours Research Dissertation & Technical Report")
    html_to_pdf(final_html, final_pdf)
    markdown_to_docx(prop_md, final_docx)

    orig_prop_md = "RESEARCH_PROPOSAL_ORIGINAL.md"
    orig_prop_html = "RESEARCH_PROPOSAL.html"
    orig_prop_docx = "RESEARCH_PROPOSAL.docx"
    orig_prop_pdf = "RESEARCH_PROPOSAL.pdf"
    if os.path.exists(orig_prop_md):
        print("\n--- Compiling Separate Academic Research Proposal (RESEARCH_PROPOSAL.pdf / .docx) ---")
        markdown_to_html(orig_prop_md, orig_prop_html, title="SecureAudio Trace - Academic Research Proposal")
        html_to_pdf(orig_prop_html, orig_prop_pdf)
        markdown_to_docx(orig_prop_md, orig_prop_docx)

    # 2. Build RESEARCH_QA_REPORT Formats
    qa_md = "RESEARCH_QA_REPORT.md"
    qa_html = "RESEARCH_QA_REPORT.html"
    qa_docx = "RESEARCH_QA_REPORT.docx"
    qa_pdf = "RESEARCH_QA_REPORT.pdf"

    print("\n--- Compiling RESEARCH_QA_REPORT (A4 Landscape for Full-Scale Table Readability) ---")
    markdown_to_html(qa_md, qa_html, title="SecureAudio Trace - Technical QA Audit Report", landscape=True)
    html_to_pdf(qa_html, qa_pdf)
    markdown_to_docx(qa_md, qa_docx)

    if os.path.exists("QA_EXECUTIVE_SUMMARY.md"):
        print("\n--- Compiling QA_EXECUTIVE_SUMMARY (Concise Decision Report) ---")
        markdown_to_html("QA_EXECUTIVE_SUMMARY.md", "QA_EXECUTIVE_SUMMARY.html", title="SecureAudio Trace - Executive QA Decision Summary")
        html_to_pdf("QA_EXECUTIVE_SUMMARY.html", "QA_EXECUTIVE_SUMMARY.pdf")
        markdown_to_docx("QA_EXECUTIVE_SUMMARY.md", "QA_EXECUTIVE_SUMMARY.docx")

    # 2b. Compile VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf & .docx with offline-rendered math
    from pathlib import Path
    speaker_html = Path("SecureAudio_Trace_Viva_Defense_Package/2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.html")
    speaker_docx = Path("SecureAudio_Trace_Viva_Defense_Package/2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.docx")
    speaker_pdf = Path("SecureAudio_Trace_Viva_Defense_Package/2_Script_and_QA/VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf")
    if speaker_html.exists():
        print("\n--- Compiling VIVA_SPEAKER_SCRIPT_AND_QA_GUIDE.pdf & .docx ---")
        raw_sp = speaker_html.read_text(encoding="utf-8")
        cleaned_sp = re.sub(r'\$\$(.*?)\$\$', lambda m: '<div class="math-display" style="text-align:center;">' + clean_inline_math(m, max_len=600) + '</div>', raw_sp, flags=re.DOTALL)
        cleaned_sp = re.sub(r'(?<!\$)\$([^$\n]+)\$(?!\$)', clean_inline_math, cleaned_sp)
        tmp_sp = speaker_html.with_name("_tmp_viva_speaker_export.html")
        tmp_sp.write_text(cleaned_sp, encoding="utf-8")
        try:
            html_to_docx(str(tmp_sp), str(speaker_docx))
            html_to_pdf(str(tmp_sp), str(speaker_pdf))
        finally:
            tmp_sp.unlink(missing_ok=True)

    # 3. Synchronize all packages
    print("\n--- Running Master Package Synchronization ---")
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from scripts.sync_all_packages import sync_all
    sync_all()

    print("\n=== ALL VIVA DELIVERABLES COMPILED & SYNCHRONIZED SUCCESSFULLY ===")

if __name__ == '__main__':
    build_all()
