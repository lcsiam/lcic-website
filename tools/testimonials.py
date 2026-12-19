"""Home page, "What Our Students Say": no entrance animation, aligned quotes.

Used by rebrand.py (fix_testimonials). In WordPress the section's title
slides in from the right, its subtitle fades in and the student stories
slide up from below when the section scrolls into view (Elementor entrance
animations). Inside the Elementor container that holds the "What Our
Students Say" heading and the ElementsKit testimonial slider, every element's
entrance animation is removed (the elementor-invisible / animated-* classes
and the _animation settings), so the section is simply there. The quotes are
justified so both edges line up, with the last line still centred like the
rest of the card.
"""
import html
import json
import re

from elearning import div_end

HEADING = re.compile(r'<h[1-6] class="elementor-heading-title[^"]*">\s*What Our Students Say\s*</h[1-6]>')
PARENT_MARK = "lcsiam-testimonials"
OPEN_TAG = re.compile(r'<(?:div|section) class="[^"]*\belementor-element\b[^"]*"[^>]*>')
ANIM_CLASSES = re.compile(r"\s(?:elementor-invisible|animated-(?:slow|fast)|animated)(?=[\s\"])")

TESTIMONIALS_CSS = (
    '<style id="lcsiam-testimonials-css">'
    ".lcsiam-testimonials .elementskit-commentor-content p{text-align:justify!important;text-align-last:center;"
    "text-justify:inter-word}"
    "</style>")
OLD_TESTIMONIALS_CSS = re.compile(r'<style id="lcsiam-testimonials-css">.*?</style>', re.S)


def _still(tag):
    """The element's opening tag without its entrance animation."""
    tag = re.sub(r'class="([^"]*)"', lambda m: 'class="%s"' % ANIM_CLASSES.sub("", " " + m.group(1))[1:], tag, count=1)
    m = re.search(r'\sdata-settings="([^"]*)"', tag)
    if m:
        try:
            settings = json.loads(html.unescape(m.group(1)))
        except ValueError:
            return tag
        if isinstance(settings, dict) and any(k.startswith("_animation") or k.startswith("animation") for k in settings):
            settings = {k: v for k, v in settings.items()
                        if not (k.startswith("_animation") or k.startswith("animation"))}
            new = ""
            if settings:
                new = ' data-settings="%s"' % html.escape(json.dumps(settings, separators=(",", ":")), quote=True)
            tag = tag[:m.start()] + new + tag[m.end():]
    return tag


def fix_testimonials(doc):
    h = HEADING.search(doc)
    if not h:
        return doc
    # the outermost Elementor container around the heading
    start = h.start()
    parent = None
    while True:
        start = doc.rfind('<div class="', 0, start)
        if start < 0:
            break
        tag = doc[start:doc.find(">", start)]
        if re.search(r"\belementor-element\b", tag) and re.search(r"\be-parent\b", tag):
            parent = start
            break
    if parent is None:
        return doc
    end = div_end(doc, parent)
    block = doc[parent:end]
    if "elementor-widget-elementskit-testimonial" not in block:
        return doc
    new = OPEN_TAG.sub(lambda m: _still(m.group(0)), block)
    if PARENT_MARK not in new[:new.find(">")]:
        new = new.replace('class="', 'class="%s ' % PARENT_MARK, 1)
    doc = doc[:parent] + new + doc[end:]
    if OLD_TESTIMONIALS_CSS.search(doc):
        return OLD_TESTIMONIALS_CSS.sub(lambda _: TESTIMONIALS_CSS, doc)
    return re.sub(r"</head\s*>", lambda m: TESTIMONIALS_CSS + m.group(0), doc, count=1, flags=re.I)
