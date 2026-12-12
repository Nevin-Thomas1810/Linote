"""Linote converter: text / docs / images, pure-Python where possible.

Text pipeline (.txt .md .html .pdf .docx .json) needs no third-party deps:
  - Markdown <-> HTML : small built-in converters
  - -> PDF            : minimal hand-written PDF writer
  - -> DOCX           : minimal OOXML package (zip)
  - DOCX -> TXT       : unzip + strip XML
Images need Pillow if available (formats, resize, grey/invert);
without it we return a friendly error instead of crashing.
"""
import base64
import html as html_lib
import io
import json
import re
import zipfile
from html.parser import HTMLParser


# ---------------------------------------------------------------- md <-> html
def _md_inline(s: str) -> str:
    s = html_lib.escape(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def md_to_html(md: str, title: str = "Linote") -> str:
    out, in_list = [], False
    for block in md.split("\n"):
        line = block.rstrip()
        if re.match(r"\s*[-*]\s+", line):
            if not in_list:
                out.append("<ul>"); in_list = True
            out.append(f"<li>{_md_inline(re.sub(r'^\s*[-*]\s+', '', line))}</li>")
            continue
        if in_list:
            out.append("</ul>"); in_list = False
        m = re.match(r"(#{1,6})\s+(.*)", line)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{_md_inline(m.group(2))}</h{lvl}>")
        elif line.strip() == "":
            pass
        elif re.match(r"\s*(---+|\*\*\*+)\s*$", line):
            out.append("<hr>")
        else:
            out.append(f"<p>{_md_inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    body = "\n".join(out)
    return (f"<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<title>{html_lib.escape(title)}</title>"
            f"<style>body{{font-family:system-ui,sans-serif;max-width:720px;margin:40px auto;"
            f"line-height:1.6;padding:0 20px}}code{{background:#eee;padding:2px 5px;border-radius:4px}}"
            f"</style></head><body>\n{body}\n</body></html>\n")


class _HTMLToText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "title", "head"):
            self.skip += 1
        elif tag in ("p", "div", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr"):
            self.parts.append("\n")
            if tag.startswith("h"):
                self.parts.append("#" * int(tag[1]) + " ")
            if tag == "li":
                self.parts.append("- ")
        elif tag == "br":
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "title", "head") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def html_to_text(markup: str) -> str:
    p = _HTMLToText()
    try:
        p.feed(markup)
    except Exception:
        pass
    text = "".join(p.parts)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def html_to_md(markup: str) -> str:
    # Reuse text extraction; headings already became '#', list items '- '.
    return html_to_text(markup)


# --------------------------------------------------------------------- pdf
def _pdf_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def text_to_pdf(text: str, title: str = "Linote") -> bytes:
    # Wrap long lines crudely (~88 chars for Helvetica 11pt on A4).
    lines = []
    for raw in text.split("\n"):
        while len(raw) > 88:
            lines.append(raw[:88]); raw = raw[88:]
        lines.append(raw)
    per_page = 45
    pages = [lines[i:i + per_page] for i in range(0, len(lines), per_page)] or [[""]]
    objects = []
    def add(obj: bytes) -> int:
        objects.append(obj); return len(objects)  # 1-based
    # Reserve: 1 catalog, 2 pages, 3 font, then per page: page obj + content
    font_id = 3
    page_ids, content_ids = [], []
    next_id = 4
    for _ in pages:
        page_ids.append(next_id); content_ids.append(next_id + 1); next_id += 2
    objs = [None] * (next_id - 1)
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objs[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objs[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode()
    objs[2] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    for i, page_lines in enumerate(pages):
        stream_lines = ["BT /F1 11 Tf 50 800 Td 14 TL"]
        for ln in page_lines:
            safe = _pdf_escape(ln).encode("latin-1", "replace").decode("latin-1")
            stream_lines.append(f"({safe}) Tj T*")
        stream_lines.append("ET")
        stream = "\n".join(stream_lines).encode("latin-1", "replace")
        objs[content_ids[i] - 1] = b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream)
        objs[page_ids[i] - 1] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                                 f"/Contents {content_ids[i]} 0 R /Resources << /Font << /F1 {font_id} 0 R >> >> >>").encode()
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for idx, obj in enumerate(objs, start=1):
        offsets.append(out.tell())
        out.write(f"{idx} 0 obj\n".encode()); out.write(obj); out.write(b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


# -------------------------------------------------------------------- docx
_CONTENT_TYPES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    '</Types>')
_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    '</Relationships>')


def text_to_docx(text: str) -> bytes:
    paras = []
    for line in text.split("\n"):
        esc = html_lib.escape(line)
        paras.append(f'<w:p><w:r><w:t xml:space="preserve">{esc}</w:t></w:r></w:p>')
    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           f'<w:body>{"".join(paras)}</w:body></w:document>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _CONTENT_TYPES)
        z.writestr("_rels/.rels", _RELS)
        z.writestr("word/document.xml", doc)
    return buf.getvalue()


def docx_to_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    xml = re.sub(r"<w:p[ >].*?</w:p>|<w:p/>", lambda m: m.group(0) + "\n<<<PARA>>>\n", xml, flags=re.S)
    texts = re.findall(r"<w:t[^>]*>(.*?)</w:t>", xml, flags=re.S)
    # Simpler robust path: take all w:t in order, paragraph markers handled above by splitting
    raw = re.sub(r"<[^>]+>", "", xml)
    # The marker approach above is fragile; rebuild from paragraphs directly:
    paras = re.findall(r"<w:p(?:\s[^>]*)?>(.*?)</w:p>", xml, flags=re.S)
    lines = []
    for p in paras:
        lines.append(html_lib.unescape("".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", p, flags=re.S))))
    if not lines:
        return html_lib.unescape(raw).strip() + "\n"
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------- images
def convert_image(data: bytes, src_ext: str, dst_ext: str, mode: str = "keep") -> bytes:
    """Needs Pillow. mode: keep | grey | invert | thumb (max 800px)."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        raise RuntimeError(
            "Image conversion needs Pillow. Install it with:\n"
            "    pip install Pillow        (or: sudo apt install python3-pil)\n"
            "then reopen Linote.")
    img = Image.open(io.BytesIO(data))
    if mode == "grey":
        img = ImageOps.grayscale(img)
    elif mode == "invert":
        img = ImageOps.invert(img.convert("RGB"))
    elif mode == "thumb":
        img2 = img.copy(); img2.thumbnail((800, 800)); img = img2
    dst_ext = dst_ext.lower().lstrip(".")
    fmt = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG", "webp": "WEBP",
           "bmp": "BMP", "gif": "GIF"}.get(dst_ext, "PNG")
    if fmt == "JPEG" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    if fmt in ("WEBP",) and img.mode == "P":
        img = img.convert("RGBA")
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


# ------------------------------------------------------------- text routes
TEXT_EXTS = {".txt", ".md", ".markdown", ".html", ".htm", ".json", ".csv", ".log"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}


def convert_text(src: str, src_ext: str, dst_ext: str, title: str = "Linote") -> str:
    """Returns text output for text destinations (pdf/docx handled by caller)."""
    src_ext = src_ext.lower(); dst_ext = dst_ext.lower()
    if dst_ext in (".txt", ".log"):
        if src_ext in (".html", ".htm"):
            return html_to_text(src)
        if src_ext == ".md":
            # strip md syntax lightly for a plain-text feel
            t = re.sub(r"^#{1,6}\s+", "", src, flags=re.M)
            t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
            t = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\1", t)
            t = re.sub(r"`([^`]+)`", r"\1", t)
            t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
            return t
        return src if src.endswith("\n") else src + "\n"
    if dst_ext == ".md":
        if src_ext in (".html", ".htm"):
            return html_to_md(src)
        return src
    if dst_ext in (".html", ".htm"):
        if src_ext == ".md":
            return md_to_html(src, title)
        # wrap plain text
        body = "".join(f"<p>{html_lib.escape(l)}</p>\n" if l.strip() else "" for l in src.split("\n"))
        return (f"<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>{html_lib.escape(title)}</title>"
                f"</head><body>\n{body}</body></html>\n")
    if dst_ext == ".json":
        # Pretty-print if it parses as JSON, else wrap lines as an array of strings.
        try:
            return json.dumps(json.loads(src), indent=2, ensure_ascii=False) + "\n"
        except Exception:
            return json.dumps(src.split("\n"), indent=2, ensure_ascii=False) + "\n"
    return src


# -------------------------------------------------------------- transforms
def transform(text: str, kind: str) -> str:
    if kind == "upper":
        return text.upper()
    if kind == "lower":
        return text.lower()
    if kind == "title":
        return text.title()
    if kind == "sentence":
        s = text.lower()
        return re.sub(r"(^\s*\w|[.!?]\s*\w)", lambda m: m.group(0).upper(), s)
    if kind == "camel":
        words = re.findall(r"[A-Za-z0-9]+", text.lower())
        return "".join(w.capitalize() for w in words)
    if kind == "snake":
        return "_".join(re.findall(r"[A-Za-z0-9]+", text.lower()))
    if kind == "sort":
        return "\n".join(sorted(text.split("\n")))
    if kind == "sort_desc":
        return "\n".join(sorted(text.split("\n"), reverse=True))
    if kind == "dedupe":
        seen, out = set(), []
        for ln in text.split("\n"):
            if ln not in seen:
                seen.add(ln); out.append(ln)
        return "\n".join(out)
    if kind == "reverse_lines":
        return "\n".join(reversed(text.split("\n")))
    if kind == "trim":
        return "\n".join(ln.rstrip() for ln in text.split("\n"))
    if kind == "number":
        return "\n".join(f"{i+1}. {ln}" if ln.strip() else ln for i, ln in enumerate(text.split("\n")))
    if kind == "unnumber":
        return re.sub(r"^\s*\d+\.\s+", "", text, flags=re.M)
    if kind == "b64enc":
        return base64.b64encode(text.encode()).decode()
    if kind == "b64dec":
        return base64.b64decode(text.strip()).decode("utf-8", "replace")
    if kind == "json_pretty":
        return json.dumps(json.loads(text), indent=2, ensure_ascii=False)
    if kind == "json_min":
        return json.dumps(json.loads(text), separators=(",", ":"), ensure_ascii=False)
    raise ValueError(f"Unknown transform: {kind}")
