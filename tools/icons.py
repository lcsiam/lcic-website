"""Course icons drawn as inline pictures instead of icon fonts.

Used by rebrand.py (fix_icons). On the pages in ICON_PAGES (by the start of
their <title>), the Elementor Icon widgets of the page's own content use
icon fonts that the copy doesn't load (Teenyicons, Feather, Remix Icon), so
most of them show as an empty gap before the course title. Each icon named
in ICON_SVGS is replaced by a matching line drawing in the widget's own
colour and size. Essentials of Writing's pen (Font Awesome, which does load)
is redrawn too, so all five icons have the same style. (rebuild_skillcourses
now redraws that page's courses with these drawings itself; this stays as
the fallback if WordPress's layout changes and the rebuild doesn't apply.)
"""
import re

ICON_PAGES = ("Skill Based Course",)
PAGE_TITLE = re.compile(r"<title>\s*(?:%s)\b" % "|".join(re.escape(t) for t in ICON_PAGES))

# icon-font class -> line drawing (24x24)
ICON_SVGS = {
    "ti-headset": ('<path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 '
                   '2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/>'),
    "fa-pen-nib": ('<path d="M12 19l7-7 3 3-7 7-3-3z"/><path d="M18 13l-1.5-7.5L2 2l3.5 14.5L13 18l5-5z"/>'
                   '<path d="M2 2l7.586 7.586"/><circle cx="11" cy="11" r="2"/>'),
    "icon-book-open": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "ri-chat-1-line": ('<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7'
                       'a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/>'),
}
ICON_TAG = re.compile(r'<i aria-hidden="true" class="([^"]*)"></i>')
WIDGET = re.compile(r'<div class="elementor-element [^"]*\belementor-widget-icon\b[^"]*"')

ICONS_CSS = (
    '<style id="lcsiam-icons-css">'
    ".elementor-icon svg.lcsiam-icon{width:1em!important;height:1em!important;fill:none!important;"
    "stroke:currentColor;stroke-width:1.8}"
    "</style>")
OLD_ICONS_CSS = re.compile(r'<style id="lcsiam-icons-css">.*?</style>', re.S)


def _svg(m):
    classes = m.group(1).split()
    for name, paths in ICON_SVGS.items():
        if name in classes:
            return ('<svg class="lcsiam-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
                    f"{paths}</svg>")
    return m.group(0)


def fix_icons(doc):
    if not PAGE_TITLE.search(doc):
        return doc
    from elearning import div_end
    page = doc.find('data-elementor-type="wp-page"')
    if page < 0:
        return doc
    footer = doc.find('data-elementor-type="footer"', page)
    changed = False
    pos = page
    while True:
        m = WIDGET.search(doc, pos)
        if not m or (footer >= 0 and m.start() > footer):
            break
        end = div_end(doc, m.start())
        if end is None:
            break
        block = doc[m.start():end]
        new = ICON_TAG.sub(_svg, block)
        if new != block:
            doc = doc[:m.start()] + new + doc[end:]
            footer += len(new) - len(block) if footer >= 0 else 0
            end = m.start() + len(new)
            changed = True
        pos = end
    if OLD_ICONS_CSS.search(doc):
        # dropped once nothing on the page uses it (e.g. after rebuild_skillcourses)
        return OLD_ICONS_CSS.sub(lambda _: ICONS_CSS if 'class="lcsiam-icon"' in doc else "", doc)
    if changed or 'class="lcsiam-icon"' in doc:
        doc = re.sub(r"</head\s*>", lambda x: ICONS_CSS + x.group(0), doc, count=1, flags=re.I)
    return doc
