"""Skill Based Courses page: the five courses, redesigned (design A).

Used by rebrand.py (rebuild_skillcourses). WordPress shows each course as a
big outlined box: icon, orange title, text, a Learn More button (and for
Intensive Speaking the "Courses Description:" links) next to a picture. The
banner at the top is kept; the boxes are rebuilt as:
  - a row of rounded buttons, one per course, that jump to that course
  - one row per course without a box: an icon in a soft orange square and a
    navy title, the text (justified), a red rounded Learn More button and the
    course-description links as rounded chips, next to the picture with
    rounded corners and a soft shadow. The picture swaps sides from row to
    row; on tablets and phones it sits above the text.
The icons are line drawings (tools/icons.py's ICON_SVGS), because the icon
fonts WordPress uses aren't loaded by the copy. Pictures made on the "We are
here" template (2000x1414 with a transparent margin around the photo) are
shown without that margin. Texts, links, pictures and icons are read from
the page WordPress serves, so changes made there still come through.
"""
import html
import re

from elearning import div_end
from icons import ICON_SVGS

PAGE_TITLE = re.compile(r"<title>\s*Skill Based Course\b")
PARENT = re.compile(r'<div class="elementor-element elementor-element-\w+ [^"]*\be-parent\b[^"]*"')
BLOCK_START = '<div class="lc-sb">'

SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
       'stroke-linejoin="round" aria-hidden="true" focusable="false">%s</svg>')
FILE = '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>'
ARROW = '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>'
DEFAULT_ICON = "icon-book-open"

SKILL_CSS = (
    '<style id="lcsiam-skill-css">'
    ".lc-sb{max-width:1140px;margin:0 auto;padding:56px 20px 80px;font-family:Roboto,sans-serif;color:#334155}"
    ".lc-sb *{box-sizing:border-box}"
    ".lc-sb-nav{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;margin:0 0 56px}"
    ".lc-sb-nav a{display:inline-flex;align-items:center;gap:8px;padding:9px 16px;border-radius:999px;background:#fff;"
    "border:1px solid #E2E8F0;color:#0B1F4D!important;font-weight:600;font-size:14.5px;line-height:1.3;"
    "text-decoration:none!important;box-shadow:0 2px 8px rgba(15,23,42,.05);transition:border-color .2s,color .2s}"
    ".lc-sb-nav a:hover{border-color:#E8930C;color:#B45309!important}"
    ".lc-sb-nav svg{width:17px;height:17px;flex:none;color:#E8930C}"
    ".lc-sb-row{display:grid;grid-template-columns:1fr 1fr;gap:56px;align-items:center;padding:48px 0;"
    "border-top:1px solid #EEF2F7;scroll-margin-top:160px}"
    ".lc-sb-row:first-of-type{border-top:0;padding-top:0}"
    ".lc-sb-row:nth-of-type(even) .lc-sb-img{order:-1}"
    ".lc-sb-head{display:flex;align-items:center;gap:14px;margin:0 0 16px}"
    ".lc-sb-ic{display:inline-flex;align-items:center;justify-content:center;flex:none;width:48px;height:48px;"
    "border-radius:14px;background:#FFF4DE;color:#E8930C}"
    ".lc-sb-ic svg{width:24px;height:24px}"
    ".lc-sb .lc-sb-t{margin:0!important;padding:0!important;font-family:Arial,sans-serif!important;font-size:28px!important;"
    "font-weight:700!important;line-height:1.2!important;color:#0B1F4D!important;text-transform:none!important}"
    ".lc-sb-desc p{margin:0 0 14px!important;font-size:16.5px;line-height:1.75;color:#475569;"
    "text-align:justify!important;text-justify:inter-word}"
    ".lc-sb-act{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:18px 0 0}"
    ".lc-sb-btn{display:inline-flex;align-items:center;gap:8px;padding:11px 22px;border-radius:999px;background:#E11D2E;"
    "color:#fff!important;font-weight:700;font-size:15px;text-decoration:none!important;"
    "box-shadow:0 6px 16px rgba(225,29,46,.25);transition:background .2s,transform .2s}"
    ".lc-sb-btn:hover{background:#B91C1C;transform:translateY(-1px)}"
    ".lc-sb-btn svg{width:17px;height:17px}"
    ".lc-sb-links{margin:18px 0 0}"
    ".lc-sb-links b{display:block;margin:0 0 8px;font-size:14px;color:#0B1F4D}"
    ".lc-sb-chips{display:flex;flex-wrap:wrap;gap:8px}"
    ".lc-sb-chip{display:inline-flex;align-items:center;gap:7px;padding:7px 13px;border:1px solid #D7DEE8;border-radius:999px;"
    "background:#fff;color:#1A4DA2!important;font-size:14px;font-weight:500;text-decoration:none!important;"
    "transition:border-color .2s,background .2s}"
    ".lc-sb-chip:hover{border-color:#1A4DA2;background:#F1F5FF}"
    ".lc-sb-chip svg{width:15px;height:15px;flex:none}"
    ".lc-sb-img{position:relative;overflow:hidden;border-radius:20px;aspect-ratio:3/2;background:#E2E8F0;"
    "box-shadow:0 14px 34px rgba(15,23,42,.14)}"
    ".lc-sb-img img{display:block;width:100%!important;height:100%!important;max-width:none!important;object-fit:cover;"
    "border-radius:0!important;margin:0!important}"
    # "We are here" pictures: show only the photo inside the transparent margin
    ".lc-sb-framed .lc-sb-in{position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);"
    "aspect-ratio:1682/1118;overflow:hidden}"
    ".lc-sb-framed .lc-sb-in img{position:absolute;width:118.9%!important;height:auto!important;left:-9.39%;top:-13.24%;"
    "object-fit:fill}"
    "@media (max-width:1024px){.lc-sb-row{grid-template-columns:1fr;gap:26px}.lc-sb-row .lc-sb-img,"
    ".lc-sb-row:nth-of-type(even) .lc-sb-img{order:-1}}"
    "@media (max-width:767px){.lc-sb{padding:36px 14px 56px}.lc-sb .lc-sb-t{font-size:23px!important}"
    ".lc-sb-desc p{font-size:16px}.lc-sb-nav{margin-bottom:32px}.lc-sb-nav a{font-size:13.5px;padding:8px 12px}"
    ".lc-sb-row{padding:34px 0}}"
    "</style>")
OLD_SKILL_CSS = re.compile(r'<style id="lcsiam-skill-css">.*?</style>', re.S)


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def _clean(s):
    return re.sub(r"\s+", " ", s.replace("&nbsp;", " ").replace("\xa0", " ")).strip()


def _slug(title, used):
    base = re.sub(r"[^a-z0-9]+", "-", _text(title).lower()).strip("-") or "course"
    slug, n = base, 2
    while slug in used:
        slug, n = f"{base}-{n}", n + 1
    used.add(slug)
    return slug


def _icon_name(blk):
    for name, paths in ICON_SVGS.items():
        if re.search(r'class="[^"]*\b%s\b' % re.escape(name), blk) or paths in blk:
            return name
    return DEFAULT_ICON


def _icon(name):
    return SVG % ICON_SVGS.get(name, ICON_SVGS[DEFAULT_ICON])


def _links(widget):
    """[(href, extra attributes, text)] of a "Courses Description:" text widget."""
    out = []
    for attrs, inner in re.findall(r"<a\s([^>]*)>(.*?)</a>", widget, re.S):
        href = re.search(r'\bhref="([^"]+)"', attrs)
        label = _text(inner).rstrip(",").strip()
        if href and label:
            extra = ' target="_blank" rel="noopener"' if 'target="_blank"' in attrs else ""
            out.append((href.group(1), extra, html.escape(label, quote=False)))
    return out


def _parse(doc):
    """(start, end, courses) of WordPress's course boxes, or None."""
    page = doc.find('data-elementor-type="wp-page"')
    if page < 0:
        return None
    courses, first, last = [], None, None
    for m in PARENT.finditer(doc, page):
        if last is not None and m.start() < last:
            continue
        s = m.start()
        e = div_end(doc, s)
        if e is None:
            return None
        blk = doc[s:e]
        title = re.search(r'<h4 class="elementor-heading-title[^"]*">(.*?)</h4>', blk, re.S)
        if not title:
            if courses:
                break
            continue
        desc, links = [], []
        for w in re.finditer(r'<div class="elementor-element [^"]*\belementor-widget-text-editor\b', blk):
            wb = blk[w.start():div_end(blk, w.start())]
            if "Courses Description" in wb:
                # WordPress keeps one copy for desktop and one for phones
                if not links:
                    links = _links(wb)
                continue
            desc += [_clean(p) for p in re.findall(r"<p>(.*?)</p>", wb, re.S) if _text(p)]
        btn = re.search(r'<a class="elementor-button[^"]*"([^>]*)>.*?<span class="elementor-button-text">(.*?)</span>', blk, re.S)
        button = None
        if btn and re.search(r'\bhref="([^"]+)"', btn.group(1)):
            href = re.search(r'\bhref="([^"]+)"', btn.group(1)).group(1)
            extra = ' target="_blank" rel="noopener"' if 'target="_blank"' in btn.group(1) else ""
            button = (href, extra, _clean(btn.group(2)))
        img = re.search(r"<img\b[^>]*>", blk)
        if not desc or not img:
            return None
        courses.append(dict(icon=_icon_name(blk), title=_clean(title.group(1)), desc=desc, button=button,
                            links=links, img=img.group(0)))
        if first is None:
            first = s
        last = e
    return (first, last, courses) if courses else None


def _parse_rebuilt(doc):
    s = doc.find(BLOCK_START)
    if s < 0:
        return None
    e = div_end(doc, s)
    courses = []
    for row in re.findall(r'<section class="lc-sb-row"[^>]*>(.*?)</section>', doc[s:e], re.S):
        btn = re.search(r'<a class="lc-sb-btn" href="([^"]*)"([^>]*)>(.*?) <svg', row, re.S)
        links = re.findall(r'<a class="lc-sb-chip" href="([^"]*)"([^>]*)><svg.*?</svg>(.*?)</a>', row, re.S)
        courses.append(dict(
            icon=re.search(r'<span class="lc-sb-ic" data-icon="([^"]*)"', row).group(1),
            title=re.search(r'<h3 class="lc-sb-t">(.*?)</h3>', row, re.S).group(1),
            desc=re.findall(r"<p>(.*?)</p>", re.search(r'<div class="lc-sb-desc">(.*?)</div>', row, re.S).group(1), re.S),
            button=(btn.group(1), btn.group(2), btn.group(3)) if btn else None,
            links=links, img=re.search(r"<img\b[^>]*>", row).group(0)))
    return (s, e, courses) if courses else None


def _picture(img):
    w = re.search(r'\swidth="(\d+)"', img)
    h = re.search(r'\sheight="(\d+)"', img)
    framed = ("We-are-here" in img and w and h and int(h.group(1))
              and abs(int(w.group(1)) / int(h.group(1)) - 2000 / 1414) < 0.01)
    if framed:
        return f'<div class="lc-sb-img lc-sb-framed"><div class="lc-sb-in">{img}</div></div>'
    return f'<div class="lc-sb-img">{img}</div>'


def _block(courses):
    used = set()
    slugs = [_slug(c["title"], used) for c in courses]
    nav = "".join(f'<a href="#{slug}">{_icon(c["icon"])}{c["title"]}</a>' for c, slug in zip(courses, slugs))
    rows = []
    for c, slug in zip(courses, slugs):
        img = c["img"]
        if not re.search(r'\balt="[^"]+"', img):
            img = re.sub(r'\balt=""', f'alt="{c["title"]}"', img, count=1)
        desc = "".join(f"<p>{p}</p>" for p in c["desc"])
        act = ""
        if c["button"]:
            href, extra, label = c["button"]
            act = f'<div class="lc-sb-act"><a class="lc-sb-btn" href="{href}"{extra}>{label} {SVG % ARROW}</a></div>'
        links = ""
        if c["links"]:
            chips = "".join(f'<a class="lc-sb-chip" href="{h}"{x}>{SVG % FILE}{t}</a>' for h, x, t in c["links"])
            links = f'<div class="lc-sb-links"><b>Courses Description:</b><div class="lc-sb-chips">{chips}</div></div>'
        rows.append(
            f'<section class="lc-sb-row" id="{slug}"><div class="lc-sb-text"><div class="lc-sb-head">'
            f'<span class="lc-sb-ic" data-icon="{c["icon"]}">{_icon(c["icon"])}</span><h3 class="lc-sb-t">{c["title"]}</h3></div>'
            f'<div class="lc-sb-desc">{desc}</div>{act}{links}</div>{_picture(img)}</section>')
    return f'{BLOCK_START}<nav class="lc-sb-nav" aria-label="Courses on this page">{nav}</nav>{"".join(rows)}</div>'


def rebuild_skillcourses(doc):
    if not PAGE_TITLE.search(doc):
        return doc
    rebuilt = 'id="lcsiam-skill-css"' in doc
    found = _parse_rebuilt(doc) if rebuilt else _parse(doc)
    if not found:
        return doc
    start, end, courses = found
    doc = doc[:start] + _block(courses) + doc[end:]
    if rebuilt:
        return OLD_SKILL_CSS.sub(lambda _: SKILL_CSS, doc)
    return re.sub(r"</head\s*>", lambda m: SKILL_CSS + m.group(0), doc, count=1, flags=re.I)
