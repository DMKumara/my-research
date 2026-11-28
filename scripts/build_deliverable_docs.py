import os
import re
import markdown
import subprocess
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def create_html(md_path, html_path):
    with open(md_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    # Pre-clean markdown: remove mermaid code blocks for clean print or replace with note
    mermaid_blocks = re.findall(r'```mermaid.*?```', md_text, re.DOTALL)
    for b in mermaid_blocks:
        md_text = md_text.replace(b, '> *[System Architecture Flowchart & Timeline Diagrams are available in interactive view]*')

    html_body = markdown.markdown(md_text, extensions=['tables', 'fenced_code', 'nl2br'])

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SecureAudio Trace - Academic Research Proposal</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.8/dist/katex.min.css">
    <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.8/dist/katex.min.js"></script>
    <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.8/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body);"></script>
    <style>
        @page {{
            size: A4;
            margin: 20mm 18mm 20mm 18mm;
            @bottom-right {{
                content: counter(page);
            }}
        }}
        body {{
            font-family: 'Georgia', 'Times New Roman', serif;
            line-height: 1.65;
            color: #1a1a1a;
            max-width: 900px;
            margin: 0 auto;
            padding: 40px 20px;
            background-color: #fdfdfd;
        }}
        .no-print {{
            position: sticky;
            top: 15px;
            z-index: 1000;
            background: #2c3e50;
            color: white;
            padding: 12px 20px;
            border-radius: 8px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 30px;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}
        .print-btn {{
            background: #27ae60;
            color: white;
            border: none;
            padding: 8px 18px;
            font-size: 0.95rem;
            font-weight: bold;
            border-radius: 6px;
            cursor: pointer;
            transition: background 0.2s;
        }}
        .print-btn:hover {{
            background: #219150;
        }}
        h1, h2, h3, h4 {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            color: #0f172a;
            font-weight: 700;
            letter-spacing: -0.02em;
        }}
        h1 {{
            font-size: 2.1rem;
            line-height: 1.25;
            border-bottom: 2px solid #0f172a;
            padding-bottom: 12px;
            margin-top: 10px;
        }}
        h2 {{
            font-size: 1.45rem;
            border-bottom: 1px solid #cbd5e1;
            padding-bottom: 8px;
            margin-top: 36px;
        }}
        h3 {{
            font-size: 1.2rem;
            margin-top: 24px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 22px 0;
            font-size: 0.92rem;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}
        th, td {{
            border: 1px solid #cbd5e1;
            padding: 9px 12px;
            text-align: left;
        }}
        th {{
            background-color: #f1f5f9;
            font-weight: 600;
            color: #1e293b;
        }}
        tr:nth-child(even) {{
            background-color: #f8fafc;
        }}
        blockquote {{
            border-left: 4px solid #2563eb;
            margin: 18px 0;
            padding: 10px 18px;
            background: #f0f7ff;
            color: #1e3a8a;
            border-radius: 0 6px 6px 0;
            font-size: 0.95rem;
        }}
        code {{
            background: #f1f5f9;
            padding: 2px 6px;
            border-radius: 4px;
            font-family: Consolas, 'Courier New', monospace;
            font-size: 0.88em;
            color: #be185d;
        }}
        pre {{
            background: #1e293b;
            color: #f8fafc;
            padding: 16px;
            border-radius: 8px;
            overflow-x: auto;
            font-size: 0.88rem;
        }}
        pre code {{
            background: transparent;
            color: inherit;
            padding: 0;
        }}
        hr {{
            border: none;
            border-top: 1px solid #e2e8f0;
            margin: 32px 0;
        }}
        @media print {{
            .no-print {{
                display: none !important;
            }}
            body {{
                padding: 0;
                background: white;
                color: black;
            }}
            a {{
                text-decoration: none;
                color: black;
            }}
            table, pre, blockquote {{
                page-break-inside: avoid;
            }}
            h1, h2, h3 {{
                page-break-after: avoid;
            }}
        }}
    </style>
</head>
<body>
    <div class="no-print">
        <div>
            <strong>📄 SecureAudio Trace Academic Proposal</strong> — Print or Save as PDF
        </div>
        <button class="print-btn" onclick="window.print()">🖨️ Download / Print as PDF</button>
    </div>

    {html_body}
</body>
</html>
"""
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(full_html)
    print(f"HTML created: {html_path}")

def create_docx(md_path, docx_path):
    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    doc = Document()

    # Page Margins (1 inch)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # Styles
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(0x20, 0x20, 0x20)

    in_table = False
    table_lines = []
    in_code = False
    code_lines = []

    for line in lines:
        stripped = line.strip()

        # Handle code blocks
        if stripped.startswith('```'):
            if in_code:
                in_code = False
                code_text = "".join(code_lines)
                if not code_text.startswith('mermaid'):
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Inches(0.4)
                    p.paragraph_format.space_before = Pt(4)
                    p.paragraph_format.space_after = Pt(4)
                    run = p.add_run(code_text)
                    run.font.name = 'Consolas'
                    run.font.size = Pt(9.5)
                    run.font.color.rgb = RGBColor(0x30, 0x30, 0x30)
                code_lines = []
            else:
                in_code = True
                code_lines = []
            continue

        if in_code:
            code_lines.append(line)
            continue

        # Handle tables
        if stripped.startswith('|') and stripped.endswith('|'):
            in_table = True
            table_lines.append(stripped)
            continue
        elif in_table:
            in_table = False
            # Render accumulated table
            if len(table_lines) >= 2:
                # filter separator row (e.g. | :--- | :---: |)
                parsed_rows = []
                for tr in table_lines:
                    cells = [c.strip() for c in tr.strip('|').split('|')]
                    if not all(re.match(r'^:?-+:?$', c) for c in cells if c):
                        parsed_rows.append(cells)

                if parsed_rows:
                    num_cols = max(len(r) for r in parsed_rows)
                    tbl = doc.add_table(rows=len(parsed_rows), cols=num_cols)
                    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                    tbl.autofit = True

                    for r_idx, row in enumerate(parsed_rows):
                        for c_idx, cell_txt in enumerate(row):
                            if c_idx < num_cols:
                                cell = tbl.cell(r_idx, c_idx)
                                cell.text = cell_txt.replace('**', '').replace('`', '').replace('$', '')
                                set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
                                if r_idx == 0:
                                    set_cell_background(cell, 'F1F5F9')
                                    for p in cell.paragraphs:
                                        for run in p.runs:
                                            run.font.bold = True
                                            run.font.size = Pt(9.5)
                                else:
                                    for p in cell.paragraphs:
                                        for run in p.runs:
                                            run.font.size = Pt(9)
                    doc.add_paragraph().paragraph_format.space_after = Pt(6)
            table_lines = []

        # Headings
        if stripped.startswith('# '):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(8)
            run = p.add_run(stripped[2:].replace('**', ''))
            run.font.bold = True
            run.font.size = Pt(18)
            run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
        elif stripped.startswith('## '):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(stripped[3:].replace('**', ''))
            run.font.bold = True
            run.font.size = Pt(14)
            run.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        elif stripped.startswith('### '):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            run = p.add_run(stripped[4:].replace('**', ''))
            run.font.bold = True
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)
        elif stripped.startswith('#### '):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            run = p.add_run(stripped[5:].replace('**', ''))
            run.font.bold = True
            run.font.size = Pt(11)
        elif stripped.startswith('> '):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.4)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            run = p.add_run(stripped[2:].replace('> [!NOTE]', 'Note:').replace('> [!IMPORTANT]', 'Important:').replace('**', ''))
            run.font.italic = True
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        elif stripped.startswith('* ') or stripped.startswith('- '):
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.add_run(stripped[2:].replace('**', ''))
        elif re.match(r'^\d+\.\s', stripped):
            p = doc.add_paragraph(style='List Number')
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            clean_txt = re.sub(r'^\d+\.\s', '', stripped).replace('**', '')
            p.add_run(clean_txt)
        elif stripped == '---':
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
        elif stripped:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
            p.add_run(stripped.replace('**', ''))

    doc.save(docx_path)
    print(f"DOCX created: {docx_path}")

def generate_pdf(html_path, pdf_path):
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    ]
    browser_bin = None
    for bp in chrome_paths:
        if os.path.exists(bp):
            browser_bin = bp
            break

    if not browser_bin:
        print("No headless Chrome/Edge found to generate PDF directly.")
        return False

    abs_html = os.path.abspath(html_path)
    abs_pdf = os.path.abspath(pdf_path)

    cmd = [
        browser_bin,
        "--headless",
        "--disable-gpu",
        "--run-all-compositor-stages-before-draw",
        f"--print-to-pdf={abs_pdf}",
        abs_html
    ]
    res = subprocess.run(cmd, capture_output=True)
    if os.path.exists(abs_pdf):
        print(f"PDF generated: {abs_pdf} (Size: {os.path.getsize(abs_pdf)} bytes)")
        return True
    else:
        print(f"PDF generation failed: {res.stderr.decode('utf-8', errors='ignore')}")
        return False

if __name__ == "__main__":
    md_source = r"c:\Users\TechZiz.lk\Desktop\secureaudio pro v2.0\RESEARCH_PROPOSAL.md"
    html_target = r"c:\Users\TechZiz.lk\Desktop\secureaudio pro v2.0\RESEARCH_PROPOSAL.html"
    docx_target = r"c:\Users\TechZiz.lk\Desktop\secureaudio pro v2.0\RESEARCH_PROPOSAL.docx"
    pdf_target = r"c:\Users\TechZiz.lk\Desktop\secureaudio pro v2.0\RESEARCH_PROPOSAL.pdf"

    print("Generating HTML...")
    create_html(md_source, html_target)

    print("Generating DOCX...")
    create_docx(md_source, docx_target)

    print("Generating PDF...")
    generate_pdf(html_target, pdf_target)

    # Copy files to SecureAudio_Pro_v2.0 subfolder as well
    subfolder = r"c:\Users\TechZiz.lk\Desktop\secureaudio pro v2.0\SecureAudio_Pro_v2.0"
    for ext in ['.html', '.docx', '.pdf']:
        src = os.path.join(r"c:\Users\TechZiz.lk\Desktop\secureaudio pro v2.0", f"RESEARCH_PROPOSAL{ext}")
        dst = os.path.join(subfolder, f"RESEARCH_PROPOSAL{ext}")
        if os.path.exists(src):
            with open(src, 'rb') as f_in, open(dst, 'wb') as f_out:
                f_out.write(f_in.read())
            print(f"Copied to subfolder: {dst}")

    print("\nAll formats generated successfully!")
