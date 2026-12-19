"""E-Learning page: the "Links" and "Courses with Certificate" section, redesigned.

Used by rebrand.py (rebuild_elearning). WordPress draws this section with an
Element Pack accordion whose skill icons come from icon fonts that do not load
(Grammar showed a speaker, Reading a box, the rest nothing), and plain boxes
for the course sites. Here the section's content is rebuilt on the same navy
background:
  - each skill is a white rounded row (line icon, name, number of sites,
    chevron) that opens to show its sites as a two-column list (one column on
    phones); one skill is open at a time (<details name=...>, no script needed)
  - the course sites are white rounded cards with the site's own icon (see
    COURSE_LOGOS), its name and address and a "Visit website" link
All links open in a new tab. The skills, their sites and the course cards are
read from the page WordPress serves, so links added or changed there still
come through; only the look is replaced. The one-line intros some skills had
("Visit these websites to learn ...:") are left out.
"""
import html
import re

DIV_TAGS = re.compile(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->|<(/?)div\b[^>]*>", re.I | re.S)


def div_end(doc, start):
    """Where the <div> that opens at start closes."""
    depth = 0
    for m in DIV_TAGS.finditer(doc, start):
        if m.group(1) or m.group(0).startswith("<!--"):
            continue
        depth += -1 if m.group(2) else 1
        if depth == 0:
            return m.end()
    return None


def _text(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def _links(s):
    out = []
    for m in re.finditer(r"<a\s([^>]*)>(.*?)</a>", s, re.S):
        href = re.search(r'href="([^"]+)"', m.group(1))
        if href and _text(m.group(2)):
            out.append((_text(m.group(2)), html.unescape(href.group(1))))
    return out


# 24x24 line icons (Feather, MIT licence); a skill with no icon of its own gets "link"
ICONS = {
    "vocabulary": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "grammar": '<polyline points="4 7 4 4 20 4 20 7"/><line x1="9" y1="20" x2="15" y2="20"/><line x1="12" y1="4" x2="12" y2="20"/>',
    "reading": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
    "writing": '<path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>',
    "listening": '<path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/>',
    "speaking": '<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/>',
    "link": '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
    "award": '<circle cx="12" cy="8" r="7"/><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"/>',
    "chevron": '<polyline points="6 9 12 15 18 9"/>',
    "arrow": '<line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/>',
}


# Each course site's own square icon, matched by the card's web address. Copies
# (80px WebP, made from the icon each site serves for phones' home screens or
# browser tabs) are kept in tools/assets and copied into the site by rebrand.py.
# A course whose address is not listed gets the "award" line icon instead.
LOGO_DIR = "wp-content/uploads/lcsiam"
COURSE_LOGOS = {
    "coursera.org": "course-coursera.webp",
    "open.edu": "course-openuniversity.webp",
    "edx.org": "course-edx.webp",
    "khanacademy.org": "course-khanacademy.webp",
}
COURSE_LOGO_FILES = tuple(COURSE_LOGOS.values())


def _icon(name, cls):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
            f'{ICONS.get(name, ICONS["link"])}</svg>')


def _parse(doc):
    """The section's inner box (start, end) and its skills and course cards, or None."""
    acc = doc.find('data-widget_type="bdt-accordion.default"')
    cert = doc.find(">Courses with Certificate<")
    if acc < 0 or cert < 0:
        return None
    sec = doc.rfind('e-con e-parent"', 0, acc)
    sec = doc.rfind("<div", 0, sec)
    inner = doc.find('<div class="e-con-inner">', sec)
    end = div_end(doc, inner) if inner >= 0 else None
    if end is None or not (inner < acc < cert < end):
        return None
    body = doc[inner:end]
    skills = []
    for it in body.split('<div class="bdt-ep-accordion-item')[1:]:
        key = re.search(r'data-title="([^"]*)"', it)
        name = re.search(r'bdt-ep-title-text[^>]*>(.*?)</span>\s*</div>', it, re.S)
        name = _text(re.sub(r'<span class="bdt-ep-accordion-custom-icon">.*?</span>', "", name.group(1), flags=re.S)) if name else ""
        c = it.find('<div class="bdt-ep-accordion-content')
        links = _links(it[c:div_end(it, c)]) if c >= 0 else []
        if name and links:
            skills.append({"key": key.group(1) if key else name.lower(), "name": name, "links": links})
    cards = []
    for m in re.finditer(r"<h4[^>]*>(.*?)</h4>(.*?)(?=<h4|\Z)", body[body.find(">Courses with Certificate<"):], re.S):
        links = _links(m.group(2))
        if links:
            cards.append({"name": _text(m.group(1)), "href": links[0][1]})
    if not skills or not cards:
        return None
    start = inner + len('<div class="e-con-inner">')
    return start, end - len("</div>"), skills, cards


def _parse_rebuilt(doc):
    """The same, from a page this module already rebuilt (its <div class="lc-el">)."""
    start = doc.find('<div class="lc-el">')
    end = div_end(doc, start) if start >= 0 else None
    if end is None:
        return None
    body = doc[start:end]
    skills = []
    for it in re.findall(r'<details class="lc-el-item"[^>]*>.*?</details>', body, re.S):
        key = re.search(r'data-skill="([^"]*)"', it)
        name = _text(re.search(r'<span class="lc-el-name">(.*?)</span>', it, re.S).group(1))
        skills.append({"key": key.group(1) if key else name.lower(), "name": name,
                       "links": _links(it[it.find('<ul class="lc-el-links">'):])})
    cards = [{"name": _text(n), "href": html.unescape(h)} for h, n in re.findall(
        r'<a class="lc-el-card" href="([^"]+)"[^>]*>.*?<span class="lc-el-card-name">(.*?)</span>', body, re.S)]
    if not skills or not cards:
        return None
    return start, end, skills, cards


def _site(href):
    return re.sub(r"^www\.", "", re.sub(r"^https?://([^/]+).*$", r"\1", href))


def _course_logo(href, root):
    site = _site(href)
    for domain, file in COURSE_LOGOS.items():
        if site == domain or site.endswith("." + domain):
            return f'<img class="lc-el-logo" src="{root}{LOGO_DIR}/{file}" alt="" width="80" height="80" loading="lazy">'
    return _icon("award", "lc-el-icon")


def _section(skills, cards, root=""):
    e = html.escape
    rows = []
    for s in skills:
        items = "".join(
            f'<li><a href="{e(h)}" target="_blank" rel="noopener"><span>{e(t)}</span>{_icon("arrow", "lc-el-arrow")}</a></li>'
            for t, h in s["links"])
        rows.append(
            f'<details class="lc-el-item" name="lc-el-skills" data-skill="{e(s["key"])}">'
            f'<summary>{_icon(s["key"], "lc-el-icon")}<span class="lc-el-name">{e(s["name"])}</span>'
            f'<span class="lc-el-count">{len(s["links"])} sites</span>{_icon("chevron", "lc-el-chev")}</summary>'
            f'<ul class="lc-el-links">{items}</ul></details>')
    boxes = "".join(
        f'<a class="lc-el-card" href="{e(c["href"])}" target="_blank" rel="noopener">'
        f'{_course_logo(c["href"], root)}<span class="lc-el-card-name">{e(c["name"])}</span>'
        f'<span class="lc-el-card-site">{e(_site(c["href"]))}</span>'
        f'<span class="lc-el-card-go">Visit website {_icon("arrow", "lc-el-arrow")}</span></a>'
        for c in cards)
    return ('<div class="lc-el">'
            f'<div class="lc-el-col"><h2 class="lc-el-h">Links</h2><div class="lc-el-acc">{"".join(rows)}</div></div>'
            f'<div class="lc-el-col"><h2 class="lc-el-h">Courses with Certificate</h2><div class="lc-el-cards">{boxes}</div></div>'
            '</div>')


ELEARNING_CSS = (
    '<style id="lcsiam-elearning-css">'
    ".lc-el{width:100%;max-width:1200px;margin:0 auto;padding:0 24px;box-sizing:border-box;display:grid;"
    "grid-template-columns:1fr 1fr;gap:48px;align-items:start;font-family:Roboto,sans-serif}"
    ".lc-el *{box-sizing:border-box}"
    ".lc-el ul,.lc-el li{margin:0!important;padding-left:0;list-style:none}"
    ".lc-el-h{margin:0 0 28px;font-size:44px;line-height:1.15;font-weight:700;text-align:center;color:#fff;"
    "letter-spacing:normal;text-transform:none}"
    ".lc-el-acc{display:flex;flex-direction:column;gap:10px}"
    ".lc-el-item{background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.18);"
    "transition:box-shadow .2s}"
    ".lc-el-item[open]{box-shadow:0 8px 24px rgba(0,0,0,.3)}"
    ".lc-el-item summary{list-style:none;display:flex;align-items:center;gap:14px;padding:14px 18px;"
    "cursor:pointer;user-select:none;color:#0B1F4D}"
    ".lc-el-item summary::-webkit-details-marker{display:none}"
    ".lc-el-item summary:focus-visible{outline:3px solid #FFD45E;outline-offset:2px;border-radius:14px}"
    ".lc-el-item[open] summary{border-bottom:1px solid #E6EAF2;margin-bottom:8px}"
    ".lc-el-icon{flex:none;width:40px;height:40px;padding:9px;border-radius:10px}"
    ".lc-el-item .lc-el-icon{background:#E8EEFB;color:#1A4DA2}"
    ".lc-el-name{flex:1;font-size:18px;font-weight:600}"
    ".lc-el-count{font-size:13px;font-weight:500;color:#5A6785;white-space:nowrap}"
    ".lc-el-chev{flex:none;width:20px;height:20px;color:#5A6785;transition:transform .2s}"
    ".lc-el-item[open] .lc-el-chev{transform:rotate(180deg)}"
    ".lc-el ul.lc-el-links{padding:4px 14px 14px;display:grid;grid-template-columns:1fr 1fr;gap:6px}"
    ".lc-el-links a{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 12px;"
    "border-radius:10px;font-size:15px;line-height:1.3;color:#1A4DA2;background:transparent;"
    "text-decoration:none!important;transition:background .15s}"
    ".lc-el-links a:hover,.lc-el-links a:focus-visible{background:#F1F4F9}"
    ".lc-el-arrow{flex:none;width:16px;height:16px;opacity:.6}"
    ".lc-el-cards{display:grid;grid-template-columns:1fr 1fr;gap:16px}"
    ".lc-el-card{display:flex;flex-direction:column;align-items:flex-start;gap:6px;min-height:170px;padding:22px;"
    "border-radius:14px;background:#fff;color:#0B1F4D;box-shadow:0 2px 8px rgba(0,0,0,.18);"
    "text-decoration:none!important;transition:transform .2s,box-shadow .2s}"
    ".lc-el-card:hover,.lc-el-card:focus-visible{transform:translateY(-3px);box-shadow:0 10px 24px rgba(0,0,0,.3)}"
    ".lc-el-card .lc-el-icon{margin-bottom:6px;background:#FFF4D6;color:#B7791F}"
    ".lc-el .lc-el-logo{flex:none;display:block;width:44px!important;height:44px!important;max-width:none;"
    "margin:0 0 6px;border:0;border-radius:10px;object-fit:contain}"
    ".lc-el-card-name{font-size:21px;font-weight:700;line-height:1.2}"
    ".lc-el-card-site{font-size:14px;color:#5A6785}"
    ".lc-el-card-go{margin-top:auto;padding-top:12px;display:inline-flex;align-items:center;gap:6px;"
    "font-size:15px;font-weight:600;color:#1A4DA2}"
    "@media (max-width:1024px){.lc-el{grid-template-columns:1fr;gap:56px}}"
    "@media (max-width:767px){.lc-el{padding:32px 16px 40px}.lc-el-h{font-size:32px;margin-bottom:20px}"
    ".lc-el ul.lc-el-links{grid-template-columns:1fr}.lc-el-name{font-size:17px}"
    ".lc-el-cards{gap:12px}.lc-el-card{min-height:150px;padding:16px}.lc-el-card-name{font-size:17px}}"
    "</style>")
OLD_ELEARNING_CSS = re.compile(r'<style id="lcsiam-elearning-css">.*?</style>', re.S)


def rebuild_elearning(doc, root=""):
    """root: the way from this page up to the site's top folder, e.g. "../"."""
    rebuilt = 'id="lcsiam-elearning-css"' in doc
    found = _parse_rebuilt(doc) if rebuilt else _parse(doc)
    if not found:
        return doc
    start, end, skills, cards = found
    if rebuilt:
        # a page from an earlier run: redraw the section and bring the CSS up to date
        doc = doc[:start] + _section(skills, cards, root) + doc[end:]
        return OLD_ELEARNING_CSS.sub(lambda m: ELEARNING_CSS, doc)
    doc = doc[:start] + _section(skills, cards, root) + doc[end:]
    return re.sub(r"</head\s*>", lambda m: ELEARNING_CSS + m.group(0), doc, count=1, flags=re.I)
