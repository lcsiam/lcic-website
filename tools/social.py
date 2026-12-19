"""Social media icons: each site's current official icon instead of icon-font glyphs.

Used by rebrand.py (update_social_icons). WordPress draws the Facebook, LINE
and YouTube links with icon-font glyphs in coloured circles; LINE even gets a
generic speech bubble (its screen-reader label says "Comment"). Each link
whose address belongs to one of SOCIAL_ICONS gets that site's own icon
instead: 64px WebP copies of the icon each site serves for browser tabs or
phones' home screens, kept in tools/assets and copied into the site by
rebrand.py. The icon fills the same box the old circle used, so nothing
moves, and the link's screen-reader label is corrected to the site's name.
Only the widgets named in SOCIAL_WIDGETS are changed.

A top-bar icon set whose icons link nowhere (the Apply page's header has a
Facebook icon and a speech bubble with no addresses) is first given the main
header's three links, HEADER_LINKS, so it shows the same Facebook, LINE and
YouTube icons as every other page.
"""
import re

LOGO_DIR = "wp-content/uploads/lcsiam"
# site address -> (icon file, name for screen readers)
SOCIAL_ICONS = {
    "facebook.com": ("social-facebook.webp", "Facebook"),
    "line.me": ("social-line.webp", "LINE"),
    "youtube.com": ("social-youtube.webp", "YouTube"),
}
SOCIAL_ICON_FILES = tuple(f for f, _ in SOCIAL_ICONS.values())
# the main header's links, in its order: (Elementor icon name, address)
HEADER_LINKS = (
    ("facebook", "https://www.facebook.com/LCIC.SiamU"),
    ("line", "https://liff.line.me/1645278921-kWRPP32q/?accountId=342nviwr"),
    ("youtube", "https://www.youtube.com/@LCICSiamU"),
)
# Elementor widget types whose links are changed: the header's top bar
# ("social-icons") and the footer ("elementskit-social-media")
SOCIAL_WIDGETS = ("social-icons", "elementskit-social-media")

SOCIAL_CSS = (
    '<style id="lcsiam-social-css">'
    "a.lcsiam-social{background:none!important;padding:0!important;display:inline-flex!important;"
    "align-items:center;justify-content:center;overflow:visible!important;box-shadow:none!important}"
    "a.lcsiam-social img.lcsiam-social-img{display:block;width:100%!important;height:100%!important;"
    "max-width:none;margin:0;border:0;border-radius:22%;object-fit:contain}"
    "</style>")
OLD_SOCIAL_CSS = re.compile(r'<style id="lcsiam-social-css">.*?</style>', re.S)

WIDGET = re.compile(r'<div class="elementor-element [^"]*\belementor-widget-(%s)\b[^"]*"' % "|".join(SOCIAL_WIDGETS))
LINK = re.compile(r"<a\s([^>]*)>(.*?)</a>", re.S)


def _site(attrs):
    m = re.search(r'\bhref="https?://([^/"]+)', attrs)
    host = m.group(1).lower() if m else ""
    for domain, icon in SOCIAL_ICONS.items():
        if host == domain or host.endswith("." + domain):
            return icon
    return None


def _link(m, root):
    attrs, inner = m.group(1), m.group(2)
    icon = _site(attrs)
    if not icon or "lcsiam-social-img" in inner:
        return m.group(0)
    file, name = icon
    img = f'<img class="lcsiam-social-img" src="{root}{LOGO_DIR}/{file}" alt="" width="64" height="64">'
    new_inner, n = re.subn(r"<i\b[^>]*>\s*</i>|<svg\b.*?</svg>", lambda _: img, inner, count=1, flags=re.S)
    if not n:
        return m.group(0)
    new_inner = re.sub(r'(<span class="elementor-screen-only">)[^<]*(</span>)', r"\g<1>%s\g<2>" % name, new_inner)
    attrs = re.sub(r'\baria-label="[^"]*"', f'aria-label="{name}"', attrs)
    if re.search(r'\bclass="', attrs):
        attrs = re.sub(r'\bclass="', 'class="lcsiam-social ', attrs, count=1)
    else:
        attrs = 'class="lcsiam-social" ' + attrs
    return f"<a {attrs}>{new_inner}</a>"


ITEMS = re.compile(r'(<div class="elementor-social-icons-wrapper elementor-grid" role="list">)(.*?)(</div>)', re.S)
NO_HREF = re.compile(r"<a\s(?![^>]*\bhref=)[^>]*>")


def _fill_links(block):
    """A social-icons widget whose links have no addresses gets HEADER_LINKS."""
    if "elementor-widget-social-icons" not in block[:400] or not NO_HREF.search(block):
        return block
    # the spaces between the icons matter: Elementor spaces them with word-spacing
    items = "\n".join(
        f'<span class="elementor-grid-item" role="listitem"><a class="elementor-icon elementor-social-icon '
        f'elementor-social-icon-{icon} elementor-animation-shrink" href="{href}" target="_blank">'
        f'<span class="elementor-screen-only">{icon}</span><i aria-hidden="true"></i></a></span>'
        for icon, href in HEADER_LINKS)
    return ITEMS.sub(lambda m: m.group(1) + "\n" + items + "\n" + m.group(3), block, count=1)


def update_social_icons(doc, root=""):
    """root: the way from this page up to the site's top folder, e.g. "../"."""
    from elearning import div_end
    changed = False
    pos = 0
    while True:
        m = WIDGET.search(doc, pos)
        if not m:
            break
        end = div_end(doc, m.start())
        if end is None:
            break
        block = doc[m.start():end]
        new = LINK.sub(lambda l: _link(l, root), _fill_links(block))
        if new != block:
            doc = doc[:m.start()] + new + doc[end:]
            changed = True
            end = m.start() + len(new)
        pos = end
    if 'id="lcsiam-social-css"' in doc:
        return OLD_SOCIAL_CSS.sub(lambda _: SOCIAL_CSS, doc)
    if changed:
        doc = re.sub(r"</head\s*>", lambda x: SOCIAL_CSS + x.group(0), doc, count=1, flags=re.I)
    return doc
