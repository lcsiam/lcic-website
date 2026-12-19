"""Justified text: both edges of each paragraph line up.

Used by rebrand.py (justify_text). On the pages listed in JUSTIFY_PAGES (by
the start of their <title>), the paragraphs WordPress writes in Text Editor
widgets of the page's own content (not the header or footer) are justified
instead of having a ragged right edge. Lines that end with a line break,
like the "Courses Description:" links, stay as they are. (Skill Based
Courses is now rebuilt by tools/skillcourses.py, which justifies its own
text; this stays as the fallback.)
"""
import re

JUSTIFY_PAGES = ("Skill Based Course",)
PAGE_TITLE = re.compile(r"<title>\s*(?:%s)\b" % "|".join(re.escape(t) for t in JUSTIFY_PAGES))

JUSTIFY_CSS = (
    '<style id="lcsiam-justify-css">'
    '[data-elementor-type="wp-page"] .elementor-widget-text-editor p'
    "{text-align:justify!important;text-justify:inter-word}"
    "</style>")
OLD_JUSTIFY_CSS = re.compile(r'<style id="lcsiam-justify-css">.*?</style>', re.S)


def justify_text(doc):
    if not PAGE_TITLE.search(doc):
        return doc
    if OLD_JUSTIFY_CSS.search(doc):
        return OLD_JUSTIFY_CSS.sub(lambda _: JUSTIFY_CSS, doc)
    return re.sub(r"</head\s*>", lambda m: JUSTIFY_CSS + m.group(0), doc, count=1, flags=re.I)
