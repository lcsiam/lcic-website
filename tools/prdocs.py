"""Proofreading page: the "View Proofreading PDFs" documents, as one list.

Used by rebrand.py (rebuild_prdocs). WordPress shows the documents (Acceptance
Policy, Content Approval Form, APA 7th Guideline, Abstract Guideline) twice,
as a 2x2 layout for desktop and a separate copy for phones, each with a big
heading, a View/Download button and a line of text. Both copies are replaced
by one white rounded card with a row per document: a file icon, the title,
the line of text, the file's type and size ("PDF · 1.0 MB", read from the
file in the site), and its button on the right (full width below on phones).
All buttons are the page's blue; Download keeps its download arrow.
The documents, links and texts are read from the page WordPress serves, so
changes made there still come through.
"""
import html
import os
import re

TITLE = "View Proofreading PDFs"
TOP_SECTION = '<section class="elementor-section elementor-top-section'
SEC_TAGS = re.compile(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->|<(/?)section\b[^>]*>", re.I | re.S)

ICON_FILE = ('<svg class="lc-pd-ficon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
             '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>'
             '<line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><line x1="10" y1="9" x2="8" y2="9"/></svg>')
ICON_VIEW = ('<svg class="lc-pd-bicon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
             '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>')
ICON_DOWNLOAD = ('<svg class="lc-pd-bicon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
                 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
                 '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/>'
                 '<line x1="12" y1="15" x2="12" y2="3"/></svg>')


def _sec_end(doc, start):
    depth = 0
    for m in SEC_TAGS.finditer(doc, start):
        if m.group(1) or m.group(0).startswith("<!--"):
            continue
        depth += -1 if m.group(2) else 1
        if depth == 0:
            return m.end()
    return None


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def _docs_in(section):
    """The documents in one WordPress copy, in the order the desktop layout reads (row by row)."""
    columns = []
    for col in re.split(r'<div class="elementor-column ', section)[1:]:
        items = []
        for title, mid, para in re.findall(r"<h[1-6][^>]*>(.*?)</h[1-6]>(.*?)<p[^>]*>(.*?)</p>", col, re.S):
            a = re.search(r"<a\s([^>]*)>(.*?)</a>", mid, re.S)
            href = re.search(r'href="([^"]+)"', a.group(1)) if a else None
            if href:
                items.append({"title": _text(title), "desc": _text(para), "label": _text(a.group(2)),
                              "href": html.unescape(href.group(1)), "blank": 'target="_blank"' in a.group(1)})
        if items:
            columns.append(items)
    if not columns:
        return []
    return [c[i] for i in range(max(map(len, columns))) for c in columns if i < len(c)]


def _parse(doc):
    """Where the WordPress copies are (start, end) and their documents, or None."""
    t = doc.find(">%s<" % TITLE)
    if t < 0:
        return None
    title_start = doc.rfind(TOP_SECTION, 0, t)
    pos = _sec_end(doc, title_start) if title_start >= 0 else None
    if pos is None:
        return None
    start = end = None
    docs = []
    while True:
        nxt = re.match(r"\s*", doc[pos:]).end() + pos
        if not doc.startswith(TOP_SECTION, nxt):
            break
        e = _sec_end(doc, nxt)
        found = _docs_in(doc[nxt:e]) if e else []
        if not found:
            break
        if start is None:
            start, docs = nxt, found
        end = pos = e
    if start is None:
        return None
    return start, end, docs


def _parse_rebuilt(doc):
    """The same, from a page this module already rebuilt (its <section class="lc-pd">)."""
    start = doc.find('<section class="lc-pd">')
    if start < 0:
        return None
    end = _sec_end(doc, start)
    docs = []
    for row in re.findall(r'<div class="lc-pd-item">.*?</a></div>', doc[start:end], re.S):
        a = re.search(r'<a class="lc-pd-btn" href="([^"]+)"([^>]*)>.*?<span>(.*?)</span></a>', row, re.S)
        docs.append({"title": _text(re.search(r'<h3 class="lc-pd-title">(.*?)</h3>', row, re.S).group(1)),
                     "desc": _text(re.search(r'<p class="lc-pd-desc">(.*?)</p>', row, re.S).group(1)),
                     "label": _text(a.group(3)), "href": html.unescape(a.group(1)), "blank": 'target="_blank"' in a.group(2)})
    return (start, end, docs) if docs else None


def _meta(href, page_dir):
    ext = os.path.splitext(href.split("?")[0])[1].lstrip(".").upper()
    size = ""
    if page_dir and not re.match(r"[a-z]+:", href):
        try:
            n = os.path.getsize(os.path.normpath(os.path.join(page_dir, href.split("?")[0])))
            size = f"{n / 1048576:.1f} MB" if n >= 1048576 else f"{max(1, round(n / 1024))} KB"
        except OSError:
            pass
    return " · ".join(x for x in (ext, size) if x)


def _list(docs, page_dir):
    e = html.escape
    rows = []
    for d in docs:
        download = d["label"].lower().startswith("download")
        target = ' target="_blank" rel="noopener"' if d["blank"] else ""
        meta = _meta(d["href"], page_dir)
        rows.append(
            f'<div class="lc-pd-item"><span class="lc-pd-ic">{ICON_FILE}</span>'
            f'<div class="lc-pd-text"><h3 class="lc-pd-title">{e(d["title"])}</h3>'
            f'<p class="lc-pd-desc">{e(d["desc"])}</p>'
            + (f'<span class="lc-pd-meta">{e(meta)}</span>' if meta else "") + '</div>'
            f'<a class="lc-pd-btn" href="{e(d["href"])}"{target}>{ICON_DOWNLOAD if download else ICON_VIEW}'
            f'<span>{e(d["label"])}</span></a></div>')
    return f'<section class="lc-pd"><div class="lc-pd-wrap">{"".join(rows)}</div></section>'


PRDOCS_CSS = (
    '<style id="lcsiam-prdocs-css">'
    ".lc-pd{padding:10px 20px 70px;font-family:Roboto,sans-serif}"
    ".lc-pd *{box-sizing:border-box}"
    ".lc-pd-wrap{max-width:1140px;margin:0 auto;background:#fff;border:1px solid #EEF2F7;border-radius:16px;"
    "box-shadow:0 4px 18px rgba(15,23,42,.09);overflow:hidden}"
    ".lc-pd-item{display:flex;align-items:center;gap:20px;padding:22px 28px;border-top:1px solid #EEF2F7}"
    ".lc-pd-item:first-child{border-top:0}"
    ".lc-pd-ic{flex:none;display:inline-flex;align-items:center;justify-content:center;width:52px;height:52px;"
    "border-radius:12px;background:#E8F1FB;color:#046BD2}"
    ".lc-pd-ficon{width:28px;height:28px}"
    ".lc-pd-text{flex:1;min-width:0}"
    ".lc-pd .lc-pd-title{margin:0;font-family:Arial,sans-serif;font-size:22px;font-weight:700;line-height:1.25;"
    "color:#1E293B;letter-spacing:normal;text-transform:none}"
    ".lc-pd .lc-pd-desc{margin:4px 0 0;font-size:16px;line-height:1.45;color:#64748B}"
    ".lc-pd-meta{display:inline-block;margin-top:6px;font-size:13px;font-weight:500;letter-spacing:.02em;color:#94A3B8}"
    ".lc-pd a.lc-pd-btn{flex:none;min-width:140px;display:inline-flex;align-items:center;justify-content:center;gap:8px;"
    "padding:11px 20px;border-radius:8px;background:#046BD2;color:#fff!important;font-size:16px;font-weight:600;"
    "white-space:nowrap;text-decoration:none!important;transition:background .2s,transform .2s}"
    ".lc-pd a.lc-pd-btn:hover,.lc-pd a.lc-pd-btn:focus-visible{background:#0356A8;transform:translateY(-1px)}"
    ".lc-pd-bicon{flex:none;width:18px;height:18px}"
    "@media (max-width:767px){.lc-pd{padding:0 16px 48px}.lc-pd-item{flex-wrap:wrap;gap:14px;padding:20px}"
    ".lc-pd-text{flex:1 1 calc(100% - 70px)}.lc-pd a.lc-pd-btn{width:100%}.lc-pd .lc-pd-title{font-size:20px}}"
    "</style>")
OLD_PRDOCS_CSS = re.compile(r'<style id="lcsiam-prdocs-css">.*?</style>', re.S)


def rebuild_prdocs(doc, page_dir=None):
    """page_dir: the folder of this page in the site, to read the documents' sizes."""
    rebuilt = 'id="lcsiam-prdocs-css"' in doc
    found = _parse_rebuilt(doc) if rebuilt else _parse(doc)
    if not found:
        return doc
    start, end, docs = found
    doc = doc[:start] + _list(docs, page_dir) + doc[end:]
    if rebuilt:
        return OLD_PRDOCS_CSS.sub(lambda m: PRDOCS_CSS, doc)
    return re.sub(r"</head\s*>", lambda m: PRDOCS_CSS + m.group(0), doc, count=1, flags=re.I)
