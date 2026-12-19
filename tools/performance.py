"""Student Performance page: cleaner cards, rounded tab switch, matching numbers.

Used by rebrand.py (style_performance), on the Student Performance page and
on the home page's Student Performance section (same widgets, so it gets the
same look). The page shows, per year, a card for
each course with a ring chart (an Xpro pie chart) and two rows, "Achieved ...
or Higher" and "Actively Progressing", and the 2025 cards sit in an Elementor
nested-tabs widget (International / Thai). The page keeps its own widgets,
so the tabs and the animated rings still work; this only:
  - marks the cards, their rows and the year headings with lcsiam-pf-* classes
  - adds PERFORMANCE_CSS: no card outline but a soft shadow and rounded
    corners, rounded rows without the coloured left edge, centred year
    headings, and International / Thai as a rounded switch (the selected
    one red)
  - makes each card's "Achieved ... or Higher" number match its ring, whose
    value is the one WordPress stores for the chart (the Thai Fundamental
    English row said 76% while its ring, and 100% minus Actively Progressing,
    give 69%)
"""
import html
import json
import re

from elearning import div_end

PIE = 'data-widget_type="xpro-pie-chart.default"'
PAGE_TITLE = re.compile(r"<title>\s*Student Performance\b")
CONTAINER = re.compile(r'<div class="((?:lcsiam-pf-[\w-]+ )*elementor-element elementor-element-\w+ [^"]*\be-con\b[^"]*)"')
ELEMENT = re.compile(r'<div class="(?:lcsiam-pf-[\w-]+ )*elementor-element ')
YEAR = re.compile(r'<h[1-6] class="elementor-heading-title[^"]*">[^<]*Student Performance \d{4}\s*</h[1-6]>')
PERCENT = re.compile(r'(<h[1-6] class="elementor-heading-title[^"]*">\s*)(\d{1,3})(\s*%\s*</h[1-6]>)')

PERFORMANCE_CSS = (
    '<style id="lcsiam-performance-css">'
    '[data-widget_type="nested-tabs.default"] .e-n-tabs-heading{justify-content:center!important;gap:0!important;'
    "width:max-content;max-width:100%;margin:0 auto 34px!important;padding:5px;border-radius:999px;background:#EEF1F6}"
    '[data-widget_type="nested-tabs.default"] .e-n-tab-title{min-width:150px;justify-content:center;padding:11px 28px!important;'
    "border:0!important;border-radius:999px!important;background:transparent!important;color:#475569!important;"
    "font-size:16px;font-weight:600;transition:background .2s,color .2s,box-shadow .2s}"
    '[data-widget_type="nested-tabs.default"] .e-n-tab-title[aria-selected=true]{background:#E11D2E!important;'
    "color:#fff!important;box-shadow:0 4px 12px rgba(225,29,46,.3)}"
    '[data-widget_type="nested-tabs.default"] .e-n-tab-title:not([aria-selected=true]):hover{background:#fff!important;'
    "color:#1E293B!important}"
    ".lcsiam-pf-year .elementor-heading-title{text-align:center;color:#1E293B}"
    ".lcsiam-pf-card{border:0!important;border-radius:18px!important;background:#fff!important;"
    "box-shadow:0 8px 28px rgba(15,23,42,.08)!important;transition:transform .2s,box-shadow .2s}"
    ".lcsiam-pf-card:hover{transform:translateY(-4px);box-shadow:0 16px 36px rgba(15,23,42,.13)!important}"
    ".lcsiam-pf-row{border-left:0!important;border-radius:12px!important}"
    ".lcsiam-pf-ach{background:#ECFDF3!important}"
    ".lcsiam-pf-prog{background:#EEF4FF!important}"
    "@media (max-width:767px){[data-widget_type=\"nested-tabs.default\"] .e-n-tab-title{min-width:0;padding:10px 22px!important}}"
    "</style>")
OLD_PERFORMANCE_CSS = re.compile(r'<style id="lcsiam-performance-css">.*?</style>', re.S)


def _add_class(doc, pos, cls):
    i = doc.index('class="', pos) + len('class="')
    if doc.startswith(cls, i):
        return doc
    return doc[:i] + cls + " " + doc[i:]


def _prev_element(doc, pos):
    """Where the Elementor element that opens last before pos starts (-1 if none)."""
    while pos > 0:
        pos = doc.rfind('<div class="', 0, pos)
        if pos < 0 or ELEMENT.match(doc, pos):
            return pos
    return -1


def _ring_value(doc, widget_start):
    tag = doc[widget_start:doc.find(">", widget_start)]
    m = re.search(r'data-settings="([^"]+)"', tag)
    try:
        value = json.loads(html.unescape(m.group(1))).get("value") if m else None
    except ValueError:
        return None
    return int(value) if isinstance(value, (int, float)) or (isinstance(value, str) and value.isdigit()) else None


def style_performance(doc):
    # the Student Performance page, and any page with its rings under a
    # "Student Performance <year>" heading (the home page)
    if PIE not in doc or not (PAGE_TITLE.search(doc) or YEAR.search(doc)):
        return doc
    marks, fixes = [], []
    for m in re.finditer(re.escape(PIE), doc):
        widget = _prev_element(doc, m.start())
        card = widget
        while True:
            card = _prev_element(doc, card)
            if card < 0:
                break
            tag = doc[card:doc.find(">", card)]
            if " e-con " in tag + " " and (div_end(doc, card) or 0) > widget:
                break
        if card < 0:
            continue
        card_end = div_end(doc, card)
        marks.append((card, "lcsiam-pf-card"))
        ring = _ring_value(doc, widget)
        for c in CONTAINER.finditer(doc, card + 10, card_end):
            c_end = div_end(doc, c.start())
            words = re.sub(r"<[^>]+>", " ", doc[c.start():c_end])
            if "Actively Progressing" in words and "Achieved" not in words:
                marks.append((c.start(), "lcsiam-pf-row lcsiam-pf-prog"))
            elif re.search(r"Achieved \S+ or Higher", words) and "Actively" not in words:
                marks.append((c.start(), "lcsiam-pf-row lcsiam-pf-ach"))
                p = PERCENT.search(doc, c.start(), c_end)
                if p and ring is not None and int(p.group(2)) != ring:
                    fixes.append((p.start(2), p.end(2), str(ring)))
    for m in YEAR.finditer(doc):
        marks.append((_prev_element(doc, m.start()), "lcsiam-pf-year"))
    if not marks:
        return doc
    # apply from the end of the page backwards so earlier positions stay valid
    edits = [(pos, "class", cls) for pos, cls in set(marks)] + [(s, "fix", (e, v)) for s, e, v in fixes]
    for pos, kind, val in sorted(edits, key=lambda x: x[0], reverse=True):
        if kind == "fix":
            doc = doc[:pos] + val[1] + doc[val[0]:]
        else:
            doc = _add_class(doc, pos, val)
    if 'id="lcsiam-performance-css"' in doc:
        return OLD_PERFORMANCE_CSS.sub(lambda m: PERFORMANCE_CSS, doc)
    return re.sub(r"</head\s*>", lambda m: PERFORMANCE_CSS + m.group(0), doc, count=1, flags=re.I)
