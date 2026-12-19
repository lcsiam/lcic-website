"""Courses for Special Purposes page: the courses, redesigned (design A).

Used by rebrand.py (rebuild_specialcourses). WordPress draws each course as
a tall outlined box (title, text, four focus areas with round icons, Learn
more button, picture) and keeps two copies of the list: one for desktop and
tablets, and one for phones that leaves out English for Medicine. The
banner at the top is kept; both lists are replaced by one, built from the
desktop list, in the style of the Skill Based Courses page:
  - a row of rounded buttons, one per course, that jump to that course
  - one row per course without a box: navy title, the text (justified), the
    four focus areas as small cards with their icon in a blue square, and a
    red rounded Learn more button, next to the picture with rounded corners
    and a soft shadow. The picture swaps sides from row to row; on tablets
    and phones it sits above the text.
The focus icons are WordPress's own icon-font icons (their fonts load on
this page). Texts, links, pictures and icons are read from the page
WordPress serves, so changes made there still come through.
"""
import html
import re

from elearning import div_end

PAGE_TITLE = re.compile(r"<title>\s*Courses for Special Purposes\b")
TOP = re.compile(r'<section class="elementor-section elementor-top-section([^"]*)"')
SEC_TAGS = re.compile(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->|<(/?)section\b[^>]*>", re.I | re.S)
GRID = re.compile(r'<div class="elementor-element [^"]*\be-grid\b[^"]*"')
TEXT_WIDGET = re.compile(r'<div class="elementor-element [^"]*\belementor-widget-text-editor\b')
ICON = re.compile(r'<i aria-hidden="true" class="([^"]+)"></i>')
BLOCK_START = '<div class="lc-sp">'

SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
       'stroke-linejoin="round" aria-hidden="true" focusable="false">%s</svg>')
ARROW = '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>'

SPECIAL_CSS = (
    '<style id="lcsiam-special-css">'
    ".lc-sp{max-width:1140px;margin:0 auto;padding:48px 20px 80px;font-family:Roboto,sans-serif;color:#334155}"
    ".lc-sp *{box-sizing:border-box}"
    ".lc-sp-nav{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;margin:0 0 56px}"
    ".lc-sp-nav a{display:inline-flex;align-items:center;padding:9px 16px;border-radius:999px;background:#fff;"
    "border:1px solid #E2E8F0;color:#0B1F4D!important;font-weight:600;font-size:14.5px;line-height:1.3;"
    "text-decoration:none!important;box-shadow:0 2px 8px rgba(15,23,42,.05);transition:border-color .2s,color .2s}"
    ".lc-sp-nav a:hover{border-color:#1A4DA2;color:#1A4DA2!important}"
    ".lc-sp-row{display:grid;grid-template-columns:1fr 1fr;gap:56px;align-items:center;padding:48px 0;"
    "border-top:1px solid #EEF2F7;scroll-margin-top:160px}"
    ".lc-sp-row:first-of-type{border-top:0;padding-top:0}"
    ".lc-sp-row:nth-of-type(even) .lc-sp-img{order:-1}"
    ".lc-sp .lc-sp-t{margin:0 0 14px!important;padding:0!important;font-family:Arial,sans-serif!important;font-size:28px!important;"
    "font-weight:700!important;line-height:1.2!important;color:#0B1F4D!important;letter-spacing:normal!important;"
    "text-transform:none!important}"
    ".lc-sp .lc-sp-desc{margin:0 0 18px!important;font-size:16.5px;line-height:1.75;color:#475569;"
    "text-align:justify!important;text-justify:inter-word}"
    ".lc-sp .lc-sp-focus{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 20px!important;padding:0!important;"
    "list-style:none}"
    ".lc-sp .lc-sp-focus li{display:flex;align-items:center;gap:10px;margin:0!important;padding:10px 12px;border-radius:12px;"
    "background:#F8FAFC;border:1px solid #EEF2F7;font-size:14.5px;font-weight:500;color:#1E293B;line-height:1.3}"
    ".lc-sp-focus li>span:last-child::first-letter{text-transform:uppercase}"
    ".lc-sp-fi{display:inline-flex;align-items:center;justify-content:center;flex:none;width:34px;height:34px;"
    "border-radius:10px;background:#E8F0FE;color:#1A4DA2}"
    ".lc-sp-fi i{font-size:16px!important;line-height:1;color:#1A4DA2}"
    ".lc-sp-btn{display:inline-flex;align-items:center;gap:8px;padding:11px 22px;border-radius:999px;background:#E11D2E;"
    "color:#fff!important;font-weight:700;font-size:15px;text-decoration:none!important;"
    "box-shadow:0 6px 16px rgba(225,29,46,.25);transition:background .2s,transform .2s}"
    ".lc-sp-btn:hover{background:#B91C1C;transform:translateY(-1px)}"
    ".lc-sp-btn svg{width:17px;height:17px}"
    ".lc-sp-img{position:relative;overflow:hidden;border-radius:20px;aspect-ratio:3/2;background:#E2E8F0;"
    "box-shadow:0 14px 34px rgba(15,23,42,.14)}"
    ".lc-sp-img img{display:block;width:100%!important;height:100%!important;max-width:none!important;object-fit:cover;"
    "border-radius:0!important;margin:0!important}"
    "@media (max-width:1024px){.lc-sp-row{grid-template-columns:1fr;gap:26px}.lc-sp-row .lc-sp-img,"
    ".lc-sp-row:nth-of-type(even) .lc-sp-img{order:-1}}"
    "@media (max-width:767px){.lc-sp{padding:36px 14px 56px}.lc-sp .lc-sp-t{font-size:23px!important}"
    ".lc-sp .lc-sp-desc{font-size:16px}.lc-sp-nav{margin-bottom:32px}.lc-sp-nav a{font-size:13.5px;padding:8px 12px}"
    ".lc-sp-row{padding:34px 0}.lc-sp .lc-sp-focus{grid-template-columns:1fr}}"
    "</style>")
OLD_SPECIAL_CSS = re.compile(r'<style id="lcsiam-special-css">.*?</style>', re.S)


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
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<br\s*/?>", " ", s).replace("&nbsp;", " ").replace("\xa0", " ")).strip()


def _paras(blk):
    out = []
    for w in TEXT_WIDGET.finditer(blk):
        wb = blk[w.start():div_end(blk, w.start())]
        out += [_clean(p) for p in re.findall(r"<p>(.*?)</p>", wb, re.S) if _text(p)]
    return out


def _course(blk):
    title = re.search(r'<h3 class="elementor-heading-title[^"]*">(.*?)</h3>', blk, re.S)
    g = GRID.search(blk)
    img = re.search(r"<img\b[^>]*>", blk)
    if not (title and g and img):
        return None
    g_end = div_end(blk, g.start())
    grid = blk[g.start():g_end]
    focus = list(zip(ICON.findall(grid), _paras(grid)))
    desc = _paras(blk[:g.start()] + blk[g_end:])
    btn = re.search(r'<a class="elementor-button[^"]*"([^>]*)>.*?<span class="elementor-button-text">(.*?)</span>', blk, re.S)
    button = None
    if btn and re.search(r'\bhref="([^"]+)"', btn.group(1)):
        extra = ' target="_blank" rel="noopener"' if 'target="_blank"' in btn.group(1) else ""
        label = _text(btn.group(2))
        button = (re.search(r'\bhref="([^"]+)"', btn.group(1)).group(1), extra,
                  html.escape(label[:1].upper() + label[1:], quote=False))
    if not desc:
        return None
    return dict(title=html.escape(_text(title.group(1)), quote=False), desc=desc, focus=focus, button=button,
                img=img.group(0))


def _parse(doc):
    """(start, end, courses): both of WordPress's course lists, and the desktop one's courses."""
    page = doc.find('data-elementor-type="wp-page"')
    if page < 0:
        return None
    courses, first, last = [], None, None
    for m in TOP.finditer(doc, page):
        s = m.start()
        if last is not None and s < last:
            continue
        e = _sec_end(doc, s)
        if e is None:
            return None
        blk = doc[s:e]
        if "<h3 " not in blk or not GRID.search(blk):
            if courses and "elementor-hidden" not in m.group(1) and _text(blk):
                break  # something else after the courses
            continue
        if first is None:
            first = s
        last = e
        if "elementor-hidden-desktop" in m.group(1):
            continue  # the phones' copy
        c = _course(blk)
        if not c:
            return None
        courses.append(c)
    return (first, last, courses) if courses else None


def _parse_rebuilt(doc):
    s = doc.find(BLOCK_START)
    if s < 0:
        return None
    e = div_end(doc, s)
    courses = []
    for row in re.findall(r'<section class="lc-sp-row"[^>]*>(.*?)</section>', doc[s:e], re.S):
        btn = re.search(r'<a class="lc-sp-btn" href="([^"]*)"([^>]*)>(.*?) <svg', row, re.S)
        courses.append(dict(
            title=re.search(r'<h3 class="lc-sp-t">(.*?)</h3>', row, re.S).group(1),
            desc=re.findall(r'<p class="lc-sp-desc">(.*?)</p>', row, re.S),
            focus=re.findall(r'<li><span class="lc-sp-fi"><i aria-hidden="true" class="([^"]+)"></i></span>'
                             r'<span>(.*?)</span></li>', row, re.S),
            button=(btn.group(1), btn.group(2), btn.group(3)) if btn else None,
            img=re.search(r"<img\b[^>]*>", row).group(0)))
    return (s, e, courses) if courses else None


def _slug(title, used):
    base = re.sub(r"[^a-z0-9]+", "-", _text(title).lower()).strip("-") or "course"
    slug, n = base, 2
    while slug in used:
        slug, n = f"{base}-{n}", n + 1
    used.add(slug)
    return slug


def _block(courses):
    used = set()
    slugs = [_slug(c["title"], used) for c in courses]
    nav = "".join(f'<a href="#{slug}">{c["title"]}</a>' for c, slug in zip(courses, slugs))
    rows = []
    for c, slug in zip(courses, slugs):
        img = c["img"]
        if not re.search(r'\balt="[^"]+"', img):
            img = re.sub(r'\balt=""', f'alt="{c["title"]}"', img, count=1)
        desc = "".join(f'<p class="lc-sp-desc">{p}</p>' for p in c["desc"])
        focus = ""
        if c["focus"]:
            items = "".join(f'<li><span class="lc-sp-fi"><i aria-hidden="true" class="{i}"></i></span><span>{t}</span></li>'
                            for i, t in c["focus"])
            focus = f'<ul class="lc-sp-focus">{items}</ul>'
        btn = ""
        if c["button"]:
            href, extra, label = c["button"]
            btn = f'<a class="lc-sp-btn" href="{href}"{extra}>{label} {SVG % ARROW}</a>'
        rows.append(f'<section class="lc-sp-row" id="{slug}"><div class="lc-sp-text"><h3 class="lc-sp-t">{c["title"]}</h3>'
                    f'{desc}{focus}{btn}</div><div class="lc-sp-img">{img}</div></section>')
    return f'{BLOCK_START}<nav class="lc-sp-nav" aria-label="Courses on this page">{nav}</nav>{"".join(rows)}</div>'


def rebuild_specialcourses(doc):
    if not PAGE_TITLE.search(doc):
        return doc
    rebuilt = 'id="lcsiam-special-css"' in doc
    found = _parse_rebuilt(doc) if rebuilt else _parse(doc)
    if not found:
        return doc
    start, end, courses = found
    doc = doc[:start] + _block(courses) + doc[end:]
    if rebuilt:
        return OLD_SPECIAL_CSS.sub(lambda _: SPECIAL_CSS, doc)
    return re.sub(r"</head\s*>", lambda m: SPECIAL_CSS + m.group(0), doc, count=1, flags=re.I)
