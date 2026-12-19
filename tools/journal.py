"""Student Journal page: the exchange students' stories as photo cards.

Used by rebrand.py (rebuild_journal). Under the heading HEADING, WordPress
lists the stories with an Unlimited Elements "post blocks" widget: bordered
boxes with the title, date, author, a short text and a red Read More button.
They are rebuilt as photo cards: a cover photo from the story, the date and
author with line icons, the title, the short text (three lines at most) and
"Read more"; the whole card is the link. Four cards in a row on wide
screens, two on tablets, one on phones.

The cover is the first photo in the story's text, unless COVERS names
another photo of that story (by its file name, without size or extension).
The size closest to 600px wide or more is used, from the copies WordPress
already made. A story without a photo gets a card without one. The stories
and their texts are read from the page WordPress serves, and the photos
from the story pages in the site, so new stories and photos come through.
Only the widget right under HEADING is changed; the Student Journal and the
Thai Language Article pages both show this section, so both get the cards.
"""
import html
import os
import re

from elearning import div_end

HEADING = "Experience of Asia Exchange Students in Thailand"
WIDGET = 'data-widget_type="ucaddon_post_blocks.default"'
# story address (last part) -> photo to use as its cover instead of the first one
COVERS = {
    "my-first-time-in-thailand": "Jessica-Nguyen_Thai-project.pdf-image-001",  # first photo of Travel/Activities
    "all-about-thailand-emma-ten-hoopen": "3-e1722286979970",  # Wat Arun, in the Country part
}

ICON_DATE = ('<svg class="lc-sj-mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
             '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/>'
             '<line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>')
ICON_AUTHOR = ('<svg class="lc-sj-mi" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
               'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
               '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>')
ICON_ARROW = ('<svg class="lc-sj-ar" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
              '<line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>')


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def _bounds(doc):
    h = doc.find(">%s<" % HEADING)
    w = doc.find(WIDGET, h) if h >= 0 else -1
    if w < 0:
        return None
    s = doc.rfind('<div class="elementor-element', 0, w)
    e = div_end(doc, s)
    return (s, e) if e else None


def _stories_wp(block):
    stories = []
    for it in block.split('class="ue_post_blocks_box')[1:]:
        t = re.search(r'ue_post_blocks_title"><a href="([^"]+)">(.*?)</a>', it, re.S)
        if not t:
            continue
        date = re.search(r'meta-data-date">.*?</span>(.*?)</div>', it, re.S)
        author = re.search(r'meta-data-author">.*?</span>(.*?)</div>', it, re.S)
        excerpt = re.search(r'ue_post_blocks_text">(.*?)</div>', it, re.S)
        stories.append({"title": _text(t.group(2)), "href": html.unescape(t.group(1)),
                        "date": _text(date.group(1)) if date else "", "author": _text(author.group(1)) if author else "",
                        "excerpt": _text(excerpt.group(1)) if excerpt else ""})
    return stories


def _stories_rebuilt(block):
    stories = []
    for card in re.findall(r'<a class="lc-sj-card".*?</a>', block, re.S):
        def part(cls):
            m = re.search(r'class="%s">(?:<svg.*?</svg>)?(?:<span>)?(.*?)</' % cls, card, re.S)
            return _text(m.group(1)) if m else ""
        stories.append({"title": part("lc-sj-t"), "href": html.unescape(re.search(r'href="([^"]+)"', card).group(1)),
                        "date": part("lc-sj-date"), "author": part("lc-sj-author"), "excerpt": part("lc-sj-ex")})
    return stories


def _pick(tag):
    """The URL in an <img> tag's srcset closest to 600px wide or more (its src if none)."""
    sizes = []
    for part in (re.search(r'srcset="([^"]+)"', tag) or [None, ""])[1].split(","):
        bits = part.strip().rsplit(" ", 1)
        if len(bits) == 2 and bits[1][:-1].isdigit() and bits[1].endswith("w"):
            sizes.append((int(bits[1][:-1]), bits[0]))
    if not sizes:
        src = re.search(r'src="([^"]+)"', tag)
        return src.group(1) if src else ""
    sizes.sort()
    return next((u for w, u in sizes if w >= 600), sizes[-1][1])


def _cover(href, page_dir, site_dir, root):
    if not page_dir or re.match(r"[a-z]+:", href):
        return ""
    story_dir = os.path.normpath(os.path.join(page_dir, href.split("#")[0]))
    try:
        story = open(os.path.join(story_dir, "index.html"), encoding="utf-8", errors="surrogateescape").read()
    except OSError:
        return ""
    photos = []
    for m in re.finditer(r'data-widget_type="text-editor.default"', story):
        end = div_end(story, story.rfind('<div class="elementor-element', 0, m.start()))
        photos += re.findall(r"<img\s[^>]*>", story[m.end():end])
    if not photos:
        return ""
    wanted = COVERS.get(os.path.basename(story_dir.rstrip(os.sep)))
    tag = next((p for p in photos if wanted and re.search(r'src="[^"]*/%s(?:-\d+x\d+)?\.\w+"' % re.escape(wanted), p)),
               photos[0])
    url = html.unescape(_pick(tag))
    if not url or re.match(r"[a-z]+:", url):
        return url
    in_site = os.path.relpath(os.path.normpath(os.path.join(story_dir, url)), site_dir)
    return root + in_site.replace(os.sep, "/")


def _cards(stories, page_dir, site_dir, root):
    e = html.escape
    cards = []
    for s in stories:
        img = _cover(s["href"], page_dir, site_dir, root)
        cover = f'<span class="lc-sj-cover"><img src="{e(img)}" alt="" loading="lazy"></span>' if img else ""
        meta = ""
        if s["date"]:
            meta += f'<span class="lc-sj-date">{ICON_DATE}<span>{e(s["date"])}</span></span>'
        if s["author"]:
            meta += f'<span class="lc-sj-author">{ICON_AUTHOR}<span>{e(s["author"])}</span></span>'
        cards.append(
            f'<a class="lc-sj-card" href="{e(s["href"])}">{cover}<span class="lc-sj-body">'
            + (f'<span class="lc-sj-meta">{meta}</span>' if meta else "")
            + f'<span class="lc-sj-t">{e(s["title"])}</span>'
            + (f'<span class="lc-sj-ex">{e(s["excerpt"])}</span>' if s["excerpt"] else "")
            + f'<span class="lc-sj-more">Read more {ICON_ARROW}</span></span></a>')
    return f'<div class="lc-sj">{"".join(cards)}</div>'


JOURNAL_CSS = (
    '<style id="lcsiam-journal-css">'
    ".lc-sj{box-sizing:border-box;width:100%;display:grid;grid-template-columns:repeat(4,1fr);gap:22px;margin-bottom:48px;"
    "font-family:Roboto,sans-serif}"
    ".lc-sj *{box-sizing:border-box}"
    ".lc-sj a.lc-sj-card{display:flex;flex-direction:column;overflow:hidden;border-radius:16px;background:#fff;"
    "border:1px solid #EEF2F7;box-shadow:0 4px 18px rgba(15,23,42,.08);text-decoration:none!important;"
    "transition:transform .2s,box-shadow .2s}"
    ".lc-sj a.lc-sj-card:hover,.lc-sj a.lc-sj-card:focus-visible{transform:translateY(-4px);"
    "box-shadow:0 14px 30px rgba(15,23,42,.14)}"
    ".lc-sj-cover{display:block;aspect-ratio:4/3;overflow:hidden;background:#F1F5F9}"
    ".lc-sj-cover img{display:block;width:100%!important;height:100%!important;max-width:none;margin:0;"
    "object-fit:cover;transition:transform .4s}"
    ".lc-sj a.lc-sj-card:hover .lc-sj-cover img{transform:scale(1.04)}"
    ".lc-sj-body{flex:1;display:flex;flex-direction:column;gap:10px;padding:18px 20px 20px}"
    ".lc-sj-meta{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13.5px;color:#64748B}"
    ".lc-sj-date,.lc-sj-author{display:inline-flex;align-items:center;gap:6px}"
    ".lc-sj-mi{flex:none;width:15px;height:15px;color:#94A3B8}"
    ".lc-sj-t{font-size:19px;font-weight:700;line-height:1.3;color:#1E293B}"
    ".lc-sj-ex{font-size:15.5px;line-height:1.55;color:#64748B;display:-webkit-box;-webkit-line-clamp:3;"
    "-webkit-box-orient:vertical;overflow:hidden}"
    ".lc-sj-more{display:inline-flex;align-items:center;gap:6px;margin-top:auto;padding-top:4px;font-size:15.5px;"
    "font-weight:600;color:#E11D2E}"
    ".lc-sj-ar{flex:none;width:17px;height:17px;transition:transform .2s}"
    ".lc-sj a.lc-sj-card:hover .lc-sj-ar,.lc-sj a.lc-sj-card:focus-visible .lc-sj-ar{transform:translateX(4px)}"
    "@media (max-width:1100px){.lc-sj{grid-template-columns:1fr 1fr}}"
    "@media (max-width:767px){.lc-sj{grid-template-columns:1fr;gap:16px;margin-bottom:32px}}"
    "</style>")
OLD_JOURNAL_CSS = re.compile(r'<style id="lcsiam-journal-css">.*?</style>', re.S)


def rebuild_journal(doc, root="", page_dir=None):
    """root: the way up to the site's top folder ("../"); page_dir: this page's folder in the site."""
    site_dir = os.path.normpath(os.path.join(page_dir, root or ".")) if page_dir else None
    if 'id="lcsiam-journal-css"' in doc:
        s = doc.find('<div class="lc-sj">')
        e = div_end(doc, s) if s >= 0 else None
        if e is None:
            return doc
        stories = _stories_rebuilt(doc[s:e])
        doc = doc[:s] + _cards(stories, page_dir, site_dir, root) + doc[e:]
        return OLD_JOURNAL_CSS.sub(lambda m: JOURNAL_CSS, doc)
    found = _bounds(doc)
    if not found:
        return doc
    s, e = found
    stories = _stories_wp(doc[s:e])
    if not stories:
        return doc
    doc = doc[:s] + _cards(stories, page_dir, site_dir, root) + doc[e:]
    return re.sub(r"</head\s*>", lambda m: JOURNAL_CSS + m.group(0), doc, count=1, flags=re.I)
