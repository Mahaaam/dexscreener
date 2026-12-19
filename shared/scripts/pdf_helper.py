"""Persian RTL HTML->PDF via headless Google Chrome (/usr/bin/google-chrome) with Noto Sans Arabic.
Chrome uses HarfBuzz shaping -> correct Persian joining and bidi. Usage: html_to_pdf(body_html, out_pdf, title)."""
import os, subprocess, tempfile
FONT_DIR = "/usr/share/fonts/truetype/sand-box/google/Noto Sans Arabic"
CSS = """@page{size:A4;margin:16mm 14mm}
body{direction:rtl;font-family:'Noto Sans Arabic',sans-serif;font-size:11pt;line-height:1.75;color:#1a1a1a}
h1{font-size:20pt;color:#0b3d66}h2{font-size:15pt;color:#0b3d66;border-bottom:2px solid #0b3d66;padding-bottom:3px}
table{border-collapse:collapse;width:100%;font-size:9pt;margin:8px 0}th,td{border:1px solid #bbb;padding:4px 6px}
th{background:#e8eef5}.ltr,code{direction:ltr;unicode-bidi:embed;font-family:'DejaVu Sans Mono',monospace;font-size:8pt;word-break:break-all}
.buy{color:#0a7d22}.sell{color:#b00020}img{max-width:100%}"""
def html_to_pdf(body_html, out_pdf, title="گزارش"):
    html = f"<!doctype html><html lang='fa' dir='rtl'><head><meta charset='utf-8'><title>{title}</title><style>{CSS}</style></head><body>{body_html}</body></html>"
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html); p = f.name
    os.makedirs(os.path.dirname(os.path.abspath(out_pdf)), exist_ok=True)
    subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={os.path.abspath(out_pdf)}", "file://" + p], check=True, capture_output=True, timeout=180)
    os.unlink(p); return out_pdf
