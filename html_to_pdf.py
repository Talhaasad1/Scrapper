"""HTML to PDF converter for CanLII decisions without native PDF downloads."""
from __future__ import annotations

import io
import re

CLEAN_CSS = """
@page {
    size: letter;
    margin: 1.5cm 1.5cm;
}
body {
    font-family: Helvetica, Arial, sans-serif;
    font-size: 10pt;
    line-height: 1.4;
    color: #1a1a1a;
}
h1 {
    font-size: 14pt;
    font-weight: bold;
    color: #0b2545;
    margin-bottom: 8px;
}
h2 {
    font-size: 12pt;
    font-weight: bold;
    color: #134074;
    margin-top: 14px;
    margin-bottom: 6px;
}
p {
    margin-bottom: 8px;
}
hr {
    border: 0.5px solid #ccc;
    margin: 12px 0;
}
table {
    width: 100%;
    border-collapse: collapse;
    margin: 10px 0;
    font-size: 9.5pt;
}
th, td {
    border: 0.5px solid #bbb;
    padding: 4px 6px;
    vertical-align: top;
}
th {
    background-color: #f2f4f8;
    font-weight: bold;
}
a {
    color: #0056b3;
    text-decoration: none;
}
"""


def _extract_main_content(html: str) -> str:
    """Extract the main decision text area from CanLII HTML if found, or clean the page."""
    # Match CanLII decision container if present
    patterns = [
        r'(<div[^>]*id="originalDocument"[^>]*>.*?</div>\s*</div>)',
        r'(<div[^>]*class="[^"]*decisionContent[^"]*"[^>]*>.*?</div>\s*</div>)',
        r'(<div[^>]*id="documentContent"[^>]*>.*?</div>\s*</div>)',
        r'(<div[^>]*class="[^"]*documentContent[^"]*"[^>]*>.*?</div>\s*</div>)',
    ]
    for pat in patterns:
        m = re.search(pat, html, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1)

    # Fallback to <body> content
    body_match = re.search(r'<body[^>]*>(.*?)</body>', html, re.DOTALL | re.IGNORECASE)
    if body_match:
        content = body_match.group(1)
        # Remove navigation header and footer scripts if present
        content = re.sub(r'<header[^>]*>.*?</header>', '', content, flags=re.DOTALL | re.IGNORECASE)
        content = re.sub(r'<nav[^>]*>.*?</nav>', '', content, flags=re.DOTALL | re.IGNORECASE)
        content = re.sub(r'<footer[^>]*>.*?</footer>', '', content, flags=re.DOTALL | re.IGNORECASE)
        content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)
        return content

    return html


def convert_html_to_pdf(html_content: str, title: str = "") -> bytes | None:
    """Convert an HTML document to a clean PDF byte string."""
    if not html_content:
        return None

    try:
        from xhtml2pdf import pisa
    except ImportError:
        return None

    body = _extract_main_content(html_content)

    doc_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<title>{title}</title>
<style>
{CLEAN_CSS}
</style>
</head>
<body>
{body}
</body>
</html>
"""

    buf = io.BytesIO()
    try:
        pisa_status = pisa.CreatePDF(doc_html, dest=buf, encoding="utf-8")
        pdf_bytes = buf.getvalue()
        if pdf_bytes and pdf_bytes.startswith(b"%PDF-"):
            return pdf_bytes
    except Exception:
        pass

    return None
