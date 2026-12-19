"""Individual Study page: the course description, redesigned.

Used by rebrand.py (rebuild_indstudy). WordPress shows the title, one long
justified paragraph, "Click apply to enroll in the course." and a contact
line next to a plain photo. It is rebuilt as two columns (one above the
other on tablets and phones):
  - left: a short red bar, the title, the description's first sentence in
    larger type and the rest below it (justified, so both edges line up), then a
    red "Apply now" button and an email button, and under them the page's
    own "Click apply..." and contact sentences in small grey type
  - right: the photo with rounded corners and a soft shadow, on an offset
    navy block
"Apply now" goes where the header's APPLY button goes (its address and
new-tab setting are copied from it). The email address opens a new email
(mailto:) instead of WordPress's link into someone's Gmail inbox. Texts, the
photo and the email address are read from the page WordPress serves, so
changes made there still come through.
"""
import html
import re

PAGE_TITLE = re.compile(r"<title>\s*Individual Study\b")
INNER_SECTION = '<section class="elementor-section elementor-inner-section'
SEC_TAGS = re.compile(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->|<(/?)section\b[^>]*>", re.I | re.S)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
HEADER_APPLY = re.compile(r'<a class="meafe-button[^"]*"([^>]*)>\s*<div class="meafe-button-text-icon-wrapper">\s*<span\s*>\s*APPLY\s*</span>', re.I)
BLOCK_START = '<div class="lc-is">'

MAIL = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 '
        '1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/></svg>')
ARROW = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
         'stroke-linejoin="round" aria-hidden="true" focusable="false"><line x1="5" y1="12" x2="19" y2="12"/>'
         '<polyline points="12 5 19 12 12 19"/></svg>')

INDSTUDY_CSS = (
    '<style id="lcsiam-indstudy-css">'
    ".lc-is{display:grid;grid-template-columns:1.05fr 1fr;gap:64px;align-items:center;width:100%;max-width:1140px;margin:0 auto;"
    "padding:40px 0 70px;font-family:Roboto,sans-serif;color:#334155}"
    ".lc-is *{box-sizing:border-box}"
    ".lc-is-bar{display:block;width:56px;height:5px;border-radius:3px;background:#E11D2E;margin:0 0 22px}"
    ".lc-is .lc-is-h{margin:0 0 18px!important;padding:0!important;font-family:Arial,sans-serif!important;font-size:52px!important;"
    "font-weight:700!important;line-height:1.1!important;color:#0B1F4D!important;letter-spacing:-.5px;text-transform:none!important}"
    ".lc-is-text p{margin:0 0 16px!important;font-size:17.5px;line-height:1.75;color:#475569;text-align:justify!important;text-justify:inter-word}"
    ".lc-is-text p.lc-is-lead{font-size:20px;line-height:1.6;color:#1E293B}"
    ".lc-is-actions{display:flex;flex-wrap:wrap;gap:12px;margin:26px 0 12px}"
    ".lc-is-btn,.lc-is-btn2{display:inline-flex;align-items:center;gap:10px;border-radius:999px;font-size:16px;"
    "text-decoration:none!important;transition:background .2s,border-color .2s,transform .2s}"
    ".lc-is-btn{padding:14px 26px;background:#E11D2E;color:#fff!important;font-weight:700;box-shadow:0 8px 20px rgba(225,29,46,.28)}"
    ".lc-is-btn:hover{background:#B91C1C;transform:translateY(-1px)}"
    ".lc-is-btn2{padding:13px 22px;border:1.5px solid #CBD5E1;background:#fff;color:#0B1F4D!important;font-weight:600}"
    ".lc-is-btn2:hover{border-color:#0B1F4D;background:#F8FAFC}"
    ".lc-is-btn svg,.lc-is-btn2 svg{width:18px;height:18px;flex:none}"
    ".lc-is-text p.lc-is-note{margin:0!important;font-size:14.5px;line-height:1.6;color:#64748B}"
    ".lc-is-note a{color:#1A4DA2!important;text-decoration:underline!important}"
    ".lc-is-photo{position:relative;aspect-ratio:var(--lc-is-ratio,1081/919)}"
    ".lc-is-photo:before{content:\"\";position:absolute;inset:22px -22px -22px 22px;border-radius:22px;background:#0B1F4D}"
    ".lc-is-photo img{position:relative;display:block;width:100%!important;height:100%!important;max-width:none;"
    "object-fit:cover;border-radius:22px;box-shadow:0 16px 40px rgba(15,23,42,.18)}"
    "@media (max-width:1024px){.lc-is{grid-template-columns:1fr;gap:40px}.lc-is-photo{margin-right:22px}}"
    "@media (max-width:767px){.lc-is{padding:44px 0 56px}.lc-is .lc-is-h{font-size:36px!important}"
    ".lc-is-text p{font-size:16.5px}.lc-is-text p.lc-is-lead{font-size:18px}"
    ".lc-is-actions a{width:100%;justify-content:center}"
    ".lc-is-photo{margin-right:10px}.lc-is-photo:before{inset:14px -10px -14px 10px}}"
    "</style>")
OLD_INDSTUDY_CSS = re.compile(r'<style id="lcsiam-indstudy-css">.*?</style>', re.S)


def _sec_end(doc, start):
    depth = 0
    for m in SEC_TAGS.finditer(doc, start):
        if m.group(1) or m.group(0).startswith("<!--"):
            continue
        depth += -1 if m.group(2) else 1
        if depth == 0:
            return m.end()
    return None


def _clean(s):
    return re.sub(r"\s+", " ", s.replace("&nbsp;", " ").replace("\xa0", " ")).strip()


def _apply_link(doc):
    """(href, target attribute) of the header's APPLY button."""
    m = HEADER_APPLY.search(doc)
    href = re.search(r'\bhref="([^"]*)"', m.group(1)) if m else None
    if not href:
        return None
    target = ' target="_blank" rel="noopener"' if 'target="_blank"' in m.group(1) else ""
    return href.group(1), target


def _parse(doc):
    """The page's inner section: (start, end, data) or None."""
    page = doc.find('data-elementor-type="wp-page"')
    s = doc.find(INNER_SECTION, page) if page >= 0 else -1
    if s < 0:
        return None
    e = _sec_end(doc, s)
    if not e:
        return None
    blk = doc[s:e]
    title = re.search(r'<h[1-6] class="elementor-heading-title[^"]*">(.*?)</h[1-6]>', blk, re.S)
    text = re.search(r'elementor-widget-text-editor".*?<div class="elementor-widget-container">(.*?)</div>', blk, re.S)
    img = re.search(r"<img\b[^>]*>", blk)
    if not (title and text and img):
        return None
    paras = [_clean(p) for p in re.findall(r"<p>(.*?)</p>", text.group(1), re.S)]
    paras = [p for p in paras if re.sub(r"<[^>]+>", "", p).strip()]
    contact = next((p for p in paras if EMAIL.search(re.sub(r"<[^>]+>", "", p))), None)
    if not contact or len(paras) < 2:
        return None
    email = EMAIL.search(re.sub(r"<[^>]+>", "", contact)).group(0)
    contact_text = _clean(re.sub(r"<a\b.*?</a>", "", contact, flags=re.S).replace(email, "")).rstrip(" :")
    others = [p for p in paras if p is not contact]
    desc, notes = others[0], others[1:]
    if "<" in desc:
        lead, rest = desc, ""
    else:
        parts = re.split(r"(?<=[.!?])\s+", desc, maxsplit=1)
        lead, rest = parts[0], (parts[1] if len(parts) > 1 else "")
    return s, e, dict(title=_clean(title.group(1)), lead=lead, rest=rest, notes=notes,
                      contact=contact_text, email=email, img=img.group(0))


def _parse_rebuilt(doc):
    s = doc.find(BLOCK_START)
    if s < 0:
        return None
    from elearning import div_end
    e = div_end(doc, s)
    blk = doc[s:e]
    def one(cls):
        m = re.search(r'<p class="%s">(.*?)</p>' % cls, blk, re.S)
        return m.group(1) if m else ""
    notes = re.findall(r'<span class="lc-is-n">(.*?)</span>', blk, re.S)
    return s, e, dict(
        title=re.search(r'<h1 class="lc-is-h">(.*?)</h1>', blk, re.S).group(1),
        lead=one("lc-is-lead"), rest=one("lc-is-rest"), notes=notes,
        contact=re.search(r'<span class="lc-is-c">(.*?)</span>', blk, re.S).group(1),
        email=re.search(r'href="mailto:([^"]+)"', blk).group(1),
        img=re.search(r'<div class="lc-is-photo"[^>]*>(<img\b[^>]*>)', blk).group(1))


def _block(d, apply_link):
    href, target = apply_link
    ratio = ""
    w = re.search(r'\bwidth="(\d+)"', d["img"])
    h = re.search(r'\bheight="(\d+)"', d["img"])
    if w and h:
        ratio = f' style="--lc-is-ratio:{w.group(1)}/{h.group(1)}"'
    img = d["img"]
    if not re.search(r'\balt="[^"]+"', img):
        img = re.sub(r'\balt=""', f'alt="{d["title"]}"', img, count=1)
    rest = f'<p class="lc-is-rest">{d["rest"]}</p>' if d["rest"] else ""
    notes = " ".join(f'<span class="lc-is-n">{n}</span>' for n in d["notes"])
    email = d["email"]
    return (f'{BLOCK_START}<div class="lc-is-text"><span class="lc-is-bar"></span>'
            f'<h1 class="lc-is-h">{d["title"]}</h1><p class="lc-is-lead">{d["lead"]}</p>{rest}'
            f'<div class="lc-is-actions"><a class="lc-is-btn" href="{href}"{target}>Apply now {ARROW}</a>'
            f'<a class="lc-is-btn2" href="mailto:{email}">{MAIL}{email}</a></div>'
            f'<p class="lc-is-note">{notes} <span class="lc-is-c">{d["contact"]}</span> '
            f'<a href="mailto:{email}">{email}</a>.</p></div>'
            f'<div class="lc-is-photo"{ratio}>{img}</div></div>')


def rebuild_indstudy(doc):
    if not PAGE_TITLE.search(doc):
        return doc
    apply_link = _apply_link(doc)
    if not apply_link:
        return doc
    rebuilt = 'id="lcsiam-indstudy-css"' in doc
    found = _parse_rebuilt(doc) if rebuilt else _parse(doc)
    if not found:
        return doc
    start, end, data = found
    doc = doc[:start] + _block(data, apply_link) + doc[end:]
    if rebuilt:
        return OLD_INDSTUDY_CSS.sub(lambda _: INDSTUDY_CSS, doc)
    return re.sub(r"</head\s*>", lambda m: INDSTUDY_CSS + m.group(0), doc, count=1, flags=re.I)
