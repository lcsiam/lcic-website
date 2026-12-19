"""E-Learning page: LingoCorner, as a band under the banner and a pop-up.

Used by rebrand.py (add_lingo_promo). The markup, styles and script are in
lingopromo.html, in three parts: "head" goes before </head>, "section" right
after the container that holds the page's "E-Learning" <h1> (the banner), and
"body" (the pop-up and its script) before </body>. The pictures are the
LingoCorner icon and wordmark that rebrand.py already copies into
wp-content/uploads/lcsiam for the menu. Run again on a page that has them,
it takes the old parts out first, so a change to lingopromo.html comes through.
"""
import os
import re

from elearning import div_end

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lingopromo.html")
ELEARNING_H1 = re.compile(r"<h1\b[^>]*>\s*E-\s*Learning\s*</h1>", re.I)
PARENT = re.compile(r"""<div\b[^>]*\bclass=["'][^"']*\be-parent\b""", re.I)
OLD_PROMO = re.compile(r"<!-- lcsiam-lingo-promo -->.*?<!-- /lcsiam-lingo-promo -->\n?", re.S)


def _parts(root):
    with open(TEMPLATE, encoding="utf-8") as f:
        bits = re.split(r"^<!-- part: (\w+) -->\n", f.read(), flags=re.M)
    return {bits[i]: bits[i + 1].replace("{root}", root) for i in range(1, len(bits) - 1, 2)}


def add_lingo_promo(doc, root=""):
    """root: the way from this page up to the site's top folder, e.g. "../"."""
    if not ELEARNING_H1.search(doc):
        return doc
    doc = OLD_PROMO.sub("", doc)
    h1 = ELEARNING_H1.search(doc)
    banners = [m.start() for m in PARENT.finditer(doc, 0, h1.start())]
    end = div_end(doc, banners[-1]) if banners else None
    if end is None:
        return doc
    parts = _parts(root)
    doc = doc[:end] + parts["section"] + doc[end:]
    doc = re.sub(r"</head\s*>", lambda m: parts["head"] + m.group(0), doc, count=1, flags=re.I)
    return re.sub(r"</body\s*>", lambda m: parts["body"] + m.group(0), doc, count=1, flags=re.I)
