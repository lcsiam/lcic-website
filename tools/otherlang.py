"""Academic Courses page: the "Other Languages" card, redesigned.

Used by rebrand.py (rebuild_otherlang). WordPress draws this card as grey
boxes with star icons, a globe icon from an icon font that does not load, and
the Request Form button between arrow icons. Here the card is rebuilt in the
style of the course cards above it (white, rounded, red heading with a line
icon):
  - each language is a white tile with its colour on the left edge, its
    English name in that colour and its own name (ภาษาไทย, 日本語, ...) on
    the right; two columns, one on phones
  - the Request Form button takes the eighth place in the grid
  - the photo stays on the right (below on phones), with rounded corners
The language names, the button's link and text and the photo are read from
the page WordPress serves, so changes made there still come through.
"Germany" is shown as "German" (FIX_NAMES).
"""
import html
import re

from elearning import div_end

# English name, lower case -> (the language's own name, lang code, colour)
LANGS = {
    "thai": ("ภาษาไทย", "th", "#008FE6"),
    "japanese": ("日本語", "ja", "#A21CAF"),
    "chinese": ("中文", "zh", "#D60000"),
    "korean": ("한국어", "ko", "#EA0096"),
    "french": ("Français", "fr", "#00A83C"),
    "german": ("Deutsch", "de", "#E66F00"),
    "spanish": ("Español", "es", "#D99A00"),
}
FIX_NAMES = {"Germany": "German"}
TITLE = "Other Languages"

GLOBE = ('<svg class="lc-ol-globe" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
         '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/>'
         '<path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>')
ARROW = ('<svg class="lc-ol-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
         '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>')


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def _attr(tag, name):
    m = re.search(r'\b%s="([^"]*)"' % name, tag or "")
    return html.unescape(m.group(1)) if m else ""


def _parse(doc):
    """The card's box (start, end) and its content, from the page WordPress serves, or None."""
    h = doc.find(">%s" % TITLE)
    if h < 0:
        return None
    sec = doc.rfind('e-con e-parent"', 0, h)
    sec = doc.rfind("<div", 0, sec)
    inner = doc.find('<div class="e-con-inner">', sec)
    end = div_end(doc, inner) if inner >= 0 else None
    if end is None or not inner < h < end:
        return None
    body = doc[inner:end]
    names = [t for t in (_text(m.group(2)) for m in re.finditer(r"<h([1-6])[^>]*>(.*?)</h\1>", body, re.S))
             if t and t.lower() != TITLE.lower()]
    btn = re.search(r"<a\s([^>]*)>(.*?)</a>", body, re.S)
    img = re.search(r"<img\s[^>]*>", body)
    if not names or not btn:
        return None
    data = {"names": names, "href": _attr(btn.group(0), "href"), "button": _text(btn.group(2)),
            "img": _attr(img.group(0), "src") if img else ""}
    return inner + len('<div class="e-con-inner">'), end - len("</div>"), data


def _parse_rebuilt(doc):
    """The same, from a page this module already rebuilt (its <div class="lc-ol">)."""
    start = doc.find('<div class="lc-ol">')
    end = div_end(doc, start) if start >= 0 else None
    if end is None:
        return None
    body = doc[start:end]
    btn = re.search(r'<a class="lc-ol-btn"[^>]*>(.*?)</a>', body, re.S)
    img = re.search(r'<div class="lc-ol-photo"><img\s[^>]*>', body)
    data = {"names": [_text(x) for x in re.findall(r'<span class="lc-ol-name">(.*?)</span>', body, re.S)],
            "href": _attr(btn.group(0), "href") if btn else "", "button": _text(btn.group(1)) if btn else "",
            "img": _attr(img.group(0), "src") if img else ""}
    if not data["names"] or not btn:
        return None
    return start, end, data


def _card(data):
    e = html.escape
    tiles = []
    for name in data["names"]:
        name = FIX_NAMES.get(name, name)
        native, code, color = LANGS.get(name.lower(), ("", "", "#1A4DA2"))
        own = f'<span class="lc-ol-native" lang="{code}">{e(native)}</span>' if native else ""
        tiles.append(f'<li class="lc-ol-tile" style="--c:{color}"><span class="lc-ol-name">{e(name)}</span>{own}</li>')
    btn = (f'<a class="lc-ol-btn" href="{e(data["href"])}" target="_blank" rel="noopener">'
           f'<span>{e(data["button"])}</span>{ARROW}</a>')
    photo = (f'<div class="lc-ol-photo"><img src="{e(data["img"])}" alt="" loading="lazy"></div>'
             if data["img"] else "")
    return ('<div class="lc-ol"><div class="lc-ol-main">'
            f'<div class="lc-ol-head">{GLOBE}<h2 class="lc-ol-h">{e(TITLE)}</h2></div>'
            f'<ul class="lc-ol-grid">{"".join(tiles)}<li class="lc-ol-cta">{btn}</li></ul></div>{photo}</div>')


OTHERLANG_CSS = (
    '<style id="lcsiam-otherlang-css">'
    ".lc-ol{box-sizing:border-box;width:100%;display:grid;grid-template-columns:1.25fr 1fr;gap:40px;"
    "align-items:stretch;padding:44px 48px;border-radius:15px;background:#fff;"
    "box-shadow:0 0 10px rgba(0,0,0,.21);font-family:Roboto,sans-serif}"
    ".lc-ol *{box-sizing:border-box}"
    ".lc-ol ul,.lc-ol li{margin:0!important;padding-left:0;list-style:none}"
    ".lc-ol-head{display:flex;align-items:center;gap:12px;margin-bottom:24px;color:#EF4444}"
    ".lc-ol-globe{flex:none;width:32px;height:32px}"
    ".lc-ol .lc-ol-h{margin:0;font-family:Arial,sans-serif;font-size:31px;font-weight:700;line-height:1.2;"
    "color:#EF4444;text-transform:none;letter-spacing:normal}"
    ".lc-ol-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}"
    ".lc-ol .lc-ol-tile{display:flex;align-items:baseline;justify-content:space-between;gap:10px;"
    "padding:16px 18px;border:1px solid #E5E7EB;border-left:5px solid var(--c);border-radius:12px;background:#fff}"
    ".lc-ol-name{font-size:18px;font-weight:600;color:var(--c)}"
    ".lc-ol-native{font-size:15px;color:#6B7280}"
    ".lc-ol-cta{display:flex}"
    ".lc-ol a.lc-ol-btn{width:100%;display:inline-flex;align-items:center;justify-content:center;gap:10px;"
    "padding:13px 26px;border-radius:12px;background:#F59E0B;color:#fff!important;font-size:16px;font-weight:600;"
    "text-decoration:none!important;box-shadow:0 4px 12px rgba(245,158,11,.35);transition:background .2s,transform .2s}"
    ".lc-ol a.lc-ol-btn:hover,.lc-ol a.lc-ol-btn:focus-visible{background:#D97706;transform:translateY(-2px)}"
    ".lc-ol-arrow{flex:none;width:18px;height:18px}"
    ".lc-ol-photo{min-height:260px;border-radius:14px;overflow:hidden}"
    ".lc-ol-photo img{display:block;width:100%!important;height:100%!important;max-width:none;"
    "object-fit:cover;border-radius:14px}"
    "@media (max-width:1024px){.lc-ol{grid-template-columns:1fr;padding:32px}"
    ".lc-ol-photo{min-height:220px;max-height:280px}}"
    "@media (max-width:767px){.lc-ol{gap:24px;padding:24px 18px}.lc-ol .lc-ol-h{font-size:26px}"
    ".lc-ol-globe{width:26px;height:26px}.lc-ol-grid{grid-template-columns:1fr}}"
    "</style>")
OLD_OTHERLANG_CSS = re.compile(r'<style id="lcsiam-otherlang-css">.*?</style>', re.S)


def rebuild_otherlang(doc):
    rebuilt = 'id="lcsiam-otherlang-css"' in doc
    found = _parse_rebuilt(doc) if rebuilt else _parse(doc)
    if not found:
        return doc
    start, end, data = found
    doc = doc[:start] + _card(data) + doc[end:]
    if rebuilt:
        return OLD_OTHERLANG_CSS.sub(lambda m: OTHERLANG_CSS, doc)
    return re.sub(r"</head\s*>", lambda m: OTHERLANG_CSS + m.group(0), doc, count=1, flags=re.I)
