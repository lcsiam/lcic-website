#!/usr/bin/env python3
"""Rebrand the static copy: LCIC and ICOSIAM -> LCSIAM, and drop "International College".

Run by .github/workflows/mirror.yml after the download:  python tools/rebrand.py site

Only words people read are changed: page text, <title>, alt/title/aria-label/
placeholder attributes, meta descriptions and JSON-LD names. Links, file names,
email addresses, CSS classes and scripts are left alone so nothing breaks.

The exceptions are CONTACT below: LCSIAM's own email and room, which are
replaced everywhere in a page, mailto: links included; the header logo
(OLD_LOGO), which is swapped for the Language Center logo kept in tools/assets;
the LingoCorner logo added to the menu after FAQ (add_lingocorner);
the pop-ups in REMOVED_POPUPS (AYS_POPUP), which are removed; the header
search box, made solid white with rounded corners (style_search); the
search and filters added to the Downloads page (add_downloads); the
redesigned Links / Courses with Certificate section of the E-Learning page
(rebuild_elearning, in tools/elearning.py); the E-Learning page's
Learning Apps as clickable cards with plain text (rebuild_learnapps, in
tools/learnapps.py); the redesigned Other Languages
card of the Academic Courses page (rebuild_otherlang, in tools/otherlang.py);
the Facebook, LINE and YouTube links' official icons (update_social_icons,
in tools/social.py); the Proofreading page's documents as one list
(rebuild_prdocs, in tools/prdocs.py); the Student Journal stories as
photo cards (rebuild_journal, in tools/journal.py); the redesigned
Contact Us section (rebuild_contact, in tools/contact.py); LingoCorner
on the E-Learning page, a band under the banner and a pop-up on entering
(add_lingo_promo, in tools/lingopromo.py and lingopromo.html); and the
Student Performance page's cards and tabs (style_performance, in
tools/performance.py); the Apply page's application form
(rebuild_apply, in tools/apply.py); and the Individual Study page's
description, photo and Apply now button (rebuild_indstudy, in
tools/indstudy.py); justified text on the pages listed in
tools/justify.py (justify_text); the Skill Based Courses page's courses as
alternating rows (rebuild_skillcourses, in tools/skillcourses.py); the
Courses for Special Purposes page's courses in the same style
(rebuild_specialcourses, in tools/specialcourses.py); the home page's "What Our Students Say" section
without its entrance animation and with justified quotes
(fix_testimonials, in tools/testimonials.py); and
course icons drawn as inline pictures (fix_icons, in tools/icons.py).
"""
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True  # no tools/__pycache__ for the workflow's "git add -A" to commit
from elearning import COURSE_LOGO_FILES, rebuild_elearning  # noqa: E402
from learnapps import rebuild_learnapps  # noqa: E402
from otherlang import rebuild_otherlang  # noqa: E402
from social import SOCIAL_ICON_FILES, update_social_icons  # noqa: E402
from prdocs import rebuild_prdocs  # noqa: E402
from journal import rebuild_journal  # noqa: E402
from contact import rebuild_contact  # noqa: E402
from lingopromo import add_lingo_promo  # noqa: E402
from performance import style_performance  # noqa: E402
from apply import rebuild_apply  # noqa: E402
from indstudy import rebuild_indstudy  # noqa: E402
from justify import justify_text  # noqa: E402
from icons import fix_icons  # noqa: E402
from skillcourses import rebuild_skillcourses  # noqa: E402
from specialcourses import rebuild_specialcourses  # noqa: E402
from testimonials import fix_testimonials  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "site"

# LCSIAM's header logo. WordPress still serves the old grey LCIC logo, so every
# <img> of it is pointed at the Language Center logo, which main() copies from
# tools/assets into the site. Width 300 is the most it shows at; the header
# column and max-width:100% shrink it further on narrow screens.
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
LOGO_DIR = "wp-content/uploads/lcsiam"
LOGO_FILES = ("language-center-logo.png", "language-center-logo-375w.png")
OLD_LOGO = re.compile(
    r"""<img\b[^>]*?\bsrc=(["'])([^"']*?)wp-content/uploads/2025/10/Untitled-design-1\.png\1[^>]*>""", re.I)


def new_logo(m):
    p = m.group(2) + LOGO_DIR + "/"
    return ('<img alt="Language Center, Siam University" class="attachment-full size-full lcsiam-logo" '
            'width="300" height="119" sizes="300px" '
            f'src="{p}language-center-logo.png" '
            f'srcset="{p}language-center-logo-375w.png 375w, {p}language-center-logo.png 750w">')


# LingoCorner logo, added to the menu right after FAQ: in the desktop menu bar
# and in the phone menu. It is LingoCorner's own header logo: the penguin icon
# with the "LingoCorner" wordmark beside it (Lingo navy #0B2D6B, Corner blue
# #1D6AE5), at the same proportions as on lingocorner.lcsiam.com. Both images are
# kept in tools/assets and copied into the site by main():
#   lingocorner-icon-96.webp   lingocorner.lcsiam.com/images/brand/icon-192.png at 96px
#   lingocorner-wordmark.svg   the site's wordmark (Mitr 600, textLength 610) as
#                              outlines, so lcsiam.com does not need the Mitr font
# The menu has no room to spare, so on desktop LINGO_CSS lets the menu use its
# whole header column (Elementor caps it at 89.74%) and narrows the gaps between
# items. Pages and blog posts use different header templates, so the CSS finds the
# menu widget by what it contains rather than by its Elementor id.
# Matched by its text, not its link: on the FAQ page itself the link is "./".
FAQ_ITEM = re.compile(
    r"""<li\b[^>]*>\s*<a\b(?=[^>]*\bclass\s*=\s*["']hfe-menu-item["'])[^>]*>\s*FAQ\s*</a>\s*</li>""")
LINGO_FILES = ("lingocorner-icon-96.webp", "lingocorner-wordmark.svg")
# The blue LingoCorner button and its CSS from before the logo, swapped out on
# pages that still have them.
OLD_LINGO_ITEM = re.compile(r'<li class="menu-item lcsiam-lingo-item">.*?</li>', re.S)
OLD_LINGO_CSS = re.compile(r'<style id="lcsiam-lingo-css">.*?</style>', re.S)


def lingo_item(root):
    p = root + LOGO_DIR + "/"
    return ('<li class="menu-item lcsiam-lingo-item"><a class="lcsiam-lingo-logo" '
            'href="https://lingocorner.lcsiam.com" target="_blank" rel="noopener" title="LingoCorner">'
            f'<img class="lcsiam-lingo-icon" src="{p}lingocorner-icon-96.webp" alt="" width="96" height="96">'
            f'<img class="lcsiam-lingo-word" src="{p}lingocorner-wordmark.svg" alt="LingoCorner" '
            'width="610" height="91"></a></li>')


LINGO_MENU_LINK = (".hfe-nav-menu__layout-horizontal .hfe-nav-menu>li>a.hfe-menu-item,"
                   ".hfe-nav-menu__layout-horizontal .hfe-nav-menu>li>.hfe-has-submenu-container>a.hfe-menu-item")
LINGO_CSS = (
    '<style id="lcsiam-lingo-css">'
    ".lcsiam-lingo-item{display:flex;align-items:center}"
    # the logo is 32px tall; the wordmark is 58% of that, as on lingocorner.lcsiam.com
    ".lcsiam-lingo-logo{display:inline-flex;align-items:center;gap:6px;height:32px;"
    "text-decoration:none!important;white-space:nowrap;transition:opacity .2s linear}"
    ".lcsiam-lingo-logo:hover,.lcsiam-lingo-logo:focus{opacity:.8}"
    ".lcsiam-lingo-logo img{display:block;max-width:none;margin:0;border:0}"
    ".lcsiam-lingo-icon{height:100%!important;width:auto!important;border-radius:24%!important;"
    "box-shadow:0 2px 6px -2px rgba(11,45,107,.45)}"
    ".lcsiam-lingo-word{height:58%!important;width:auto!important;border-radius:0!important}"
    ".hfe-nav-menu__layout-horizontal .lcsiam-lingo-item{margin-left:8px}"
    ".hfe-nav-menu__layout-vertical .lcsiam-lingo-item{justify-content:center}"
    # on tablets and phones the menus fold into a dropdown list (.hfe-dropdown, set by its script)
    ".hfe-dropdown .lcsiam-lingo-item{margin-left:0;padding:10px 20px;background:#fff;"
    "border-bottom:1px solid #C4C4C4}"
    "@media (min-width:1025px){"
    ".elementor-widget-navigation-menu:has(.hfe-nav-menu__layout-horizontal .lcsiam-lingo-item)"
    "{--container-widget-width:100%!important;width:100%!important;"
    "max-width:100%!important}"
    + LINGO_MENU_LINK + "{padding-left:10px!important;padding-right:10px!important;white-space:nowrap}}"
    "@media (min-width:1440px){"
    + LINGO_MENU_LINK + "{padding-left:16px!important;padding-right:16px!important}}"
    "</style>")


# Ays Popup Box pop-ups to take out, by their id in WordPress:
#   2  "English Improvement Plan/Guideline", which covered the Downloads page
#      on every visit; the announcement itself is in the Downloads list
#   4  "IELTS LCIC" (shown as IELTS LCSIAM), which opened over the home page
#   5  "Timetable (Semester 1/2026)" (time-table-6.png), which opened over
#      News & Events; its other trigger, #semester-2023, is on no page
#   7  "Special IELTS Course for Chinese Students" (LCIC-IELTS-for-chinese.png),
#      which opened over Exam Preparation Courses
# Each one's box, <style> and scripts go, ending with the script that sets
# aysPopupOptions["<id>"]; the plugin's own script then finds no pop-up and
# does nothing.
REMOVED_POPUPS = ("2", "4", "5", "7")
AYS_POPUP = re.compile(
    r"""[ \t]*<div class=(["'])ays-pb-modals\s+av_pop_modals_(?:%s)\b.*?aysPopupOptions\["(?:%s)"\][^<]*</script>[ \t]*\r?\n?"""
    % ("|".join(REMOVED_POPUPS), "|".join(REMOVED_POPUPS)),
    re.S)


def add_lingocorner(doc, root=""):
    """root: the way from this page up to the site's top folder, e.g. "../../"."""
    item = lingo_item(root)
    if "lcsiam-lingo-item" in doc:
        doc = OLD_LINGO_ITEM.sub(lambda m: item, doc)
        return OLD_LINGO_CSS.sub(lambda m: LINGO_CSS, doc)
    doc, n = FAQ_ITEM.subn(lambda m: m.group(0) + item, doc)
    if n:
        doc = re.sub(r"</head\s*>", lambda m: LINGO_CSS + m.group(0), doc, count=1, flags=re.I)
    return doc


# The search box that drops down under the header's magnifier (Element Pack's
# search widget, "dropdown" skin). All three header templates give it a
# see-through background and square corners; SEARCH_CSS makes it solid white
# with rounded corners, and gives the field a thin grey outline (blue while
# typing) so it still shows on the white.
SEARCH_CSS = (
    '<style id="lcsiam-search-css">'
    ".elementor-widget-bdt-search .bdt-search-container .bdt-drop{background-color:#fff!important;"
    "border-radius:16px!important;box-shadow:0 4px 16px rgba(11,45,107,.25)!important}"
    ".elementor-widget-bdt-search .bdt-search-input{border:1px solid #C9D2E3!important}"
    ".elementor-widget-bdt-search .bdt-search-input:focus{border-color:#1A4DA2!important}"
    "</style>")
OLD_SEARCH_CSS = re.compile(r'<style id="lcsiam-search-css">.*?</style>', re.S)


def style_search(doc):
    if "bdt-search-container" not in doc:
        return doc
    if 'id="lcsiam-search-css"' in doc:
        return OLD_SEARCH_CSS.sub(lambda m: SEARCH_CSS, doc)
    return re.sub(r"</head\s*>", lambda m: SEARCH_CSS + m.group(0), doc, count=1, flags=re.I)


# The Downloads page gets a search box, category filters and one clear button
# per document (tools/assets/downloads.css and downloads.js, copied into the
# site by main()). The documents still come from the page's WordPress tables:
# downloads.js reads them, so documents added in WordPress show up by
# themselves. The <head> script hides the old tables while downloads.js loads
# and shows them again if it fails or takes over 4 seconds.
# Raise DOWNLOADS_VERSION when either file changes: browsers may keep CSS and
# scripts for an hour (.htaccess), and a new ?v= makes them fetch the new one.
DOWNLOADS_FILES = ("downloads.css", "downloads.js")
DOWNLOADS_VERSION = "1"
DOWNLOADS_PAGE = re.compile(r"<h1\b[^>]*>\s*Downloads\s*</h1>", re.I)
DOWNLOADS_OLD = re.compile(
    r"""<script id="lcsiam-downloads-flag">.*?</script>|<link\b[^>]*\bid="lcsiam-downloads-css"[^>]*>|"""
    r"""<script id="lcsiam-downloads-js"[^>]*></script>""", re.S)


def add_downloads(doc, root=""):
    if not DOWNLOADS_PAGE.search(doc) or "xpro-table" not in doc:
        return doc
    doc = DOWNLOADS_OLD.sub("", doc)
    base = f"{root}{LOGO_DIR}/"
    head = ('<script id="lcsiam-downloads-flag">document.documentElement.classList.add("lcsiam-dl-js");'
            'setTimeout(function(){if(!window.lcsiamDownloadsReady)'
            'document.documentElement.classList.remove("lcsiam-dl-js")},4000);</script>\n'
            f'<link rel="stylesheet" id="lcsiam-downloads-css" href="{base}downloads.css?v={DOWNLOADS_VERSION}" media="all">\n')
    body = (f'<script id="lcsiam-downloads-js" src="{base}downloads.js?v={DOWNLOADS_VERSION}" defer '
            'onerror="document.documentElement.classList.remove(\'lcsiam-dl-js\')"></script>\n')
    doc = re.sub(r"</head\s*>", lambda m: head + m.group(0), doc, count=1, flags=re.I)
    return re.sub(r"</body\s*>", lambda m: body + m.group(0), doc, count=1, flags=re.I)


# LCSIAM's contact details. The WordPress site still shows the old ones, so they
# are swapped on every page, links included. Each entry: (pattern, replacement).
CONTACT = [
    (re.compile(r"\blcic@siam\.edu\b", re.I), "lcsiam@siam.edu"),
    # "Building 2, Room 2-302", "Building 2 • Room 2-302", "2nd Building, Room 2-302"
    (re.compile(r"\b(?:Building\s+2|2nd\s+Building)(\s*[,•·]\s*)Room\s+2-302\b", re.I), r"Building 19\1Room 19-1205"),
    (re.compile(r"\bRoom\s+2-302\b", re.I), "Room 19-1205"),
]

# Mistakes in the WordPress text, put right on every copy until they are fixed
# in WordPress. Each entry: (pattern, replacement).
_Q = r'(?:"|&quot;|&#822[01];|[“”])'
CORRECTIONS = [
    # Downloads: the policy cancels an "I" grade straight to "F" (its PDF is
    # "...Cancellation-of-I-grade-to-derectly-F..."); WordPress says "I" twice.
    (re.compile(r"(Cancellation\s+of\s+%sI%s\s+grade\s+to\s+directly\s+%s)I(%s)" % (_Q, _Q, _Q, _Q)), r"\1F\2"),
    # Skill Based Courses, Intensive Speaking: "hey will receive" is missing its T
    (re.compile(r"(speaking\s+strategies\.\s+)hey(\s+will\s+receive\s+constructive\s+feedback)"), r"\1They\2"),
]

# Longest phrases first. Each entry: (pattern, replacement).
PHRASES = [
    (re.compile(r"\bLanguage\s+Cent(?:er|re)\s+and\s+International\s+College\b", re.I), "Language Center"),
    (re.compile(r"\bLanguage\s+Center\s+of\s+International\s+College\b,?", re.I), "Language Center of"),
    (re.compile(r"\bLanguage\s+Cent(?:er|re)\s+International\s+College\b", re.I), "Language Center"),
    (re.compile(r"\bInternational\s+College\s*,\s*", re.I), ""),
    (re.compile(r"\s*,?\s*\bInternational\s+College\b", re.I), ""),
]
# Mentions of the separate International College office/dean are facts about
# another organisation, so they stay as they are.
KEEP = re.compile(
    r"\bDean\s+of\s+(?:the\s+)?International\s+College\b|\bInternational\s+College\s+at\s+Siam\s+University\b",
    re.I)
# LCIC as a word, but not inside a link, path, file name or email address.
LCIC = re.compile(r"(?<![/@.\w\\-])(lcic)(?![@\w]|\.[a-z0-9]|-[\w-]*\.[a-z]{2,4}\b)", re.I)
# ICOSIAM, the old short name ("first academic year at ICOSIAM" on Rules and
# Regulations), also becomes LCSIAM. Same guards as LCIC, so the
# lcic.icosiam.com links stay as they are.
ICOSIAM = re.compile(r"(?<![/@.\w\\-])(icosiam)(?![@\w]|\.[a-z0-9]|-[\w-]*\.[a-z]{2,4}\b)", re.I)


def lcsiam(m):
    w = m.group(1)
    if w.isupper():
        return "LCSIAM"
    if w[0].isupper():
        return "Lcsiam"
    return "lcsiam"


def fix_text(s):
    old = s
    kept = []

    def keep(m):
        kept.append(m.group(0))
        return "\x00" + str(len(kept) - 1) + "\x00"
    s = KEEP.sub(keep, s)
    for pat, rep in PHRASES:
        s = pat.sub(rep, s)
    s = LCIC.sub(lcsiam, s)
    s = ICOSIAM.sub(lcsiam, s)
    s = re.sub("\x00(\\d+)\x00", lambda m: kept[int(m.group(1))], s)
    if s != old:
        # tidy spaces left behind, but keep line breaks and indentation
        s = re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", s)
        s = re.sub(r"(?<=\w)[ \t]+([,.;:])", r"\1", s)
    return s


TOKENS = re.compile(
    r"(<script\b[^>]*>.*?</script\s*>|<style\b[^>]*>.*?</style\s*>|<!--.*?-->|<[^>]*>)",
    re.I | re.S)
ATTR = re.compile(
    r"""(\s(?:alt|title|aria-label|placeholder|data-title|data-caption|data-text|content)\s*=\s*)("[^"]*"|'[^']*')""",
    re.I)
META_OK = re.compile(r"""\b(?:name|property|itemprop)\s*=\s*["'](?:description|og:title|og:description|og:site_name|og:image:alt|twitter:title|twitter:description|twitter:image:alt|apple-mobile-web-app-title|application-name|name)["']""", re.I)
JSONLD = re.compile(r"(<script\b[^>]*application/ld\+json[^>]*>)(.*?)(</script\s*>)", re.I | re.S)


def fix_tag(tag):
    if tag.startswith("<!") or tag.startswith("</"):
        return tag
    is_meta = re.match(r"<meta\b", tag, re.I) is not None

    def attr(m):
        name = m.group(1).strip().lower()
        if name.startswith("content") and not (is_meta and META_OK.search(tag)):
            return m.group(0)
        return m.group(1) + fix_text(m.group(2))
    return ATTR.sub(attr, tag)


def fix_jsonld(m):
    body = m.group(2)
    try:
        data = json.loads(body)
    except ValueError:
        return m.group(0)

    def walk(v, key=None):
        if isinstance(v, dict):
            return {k: walk(x, k) for k, x in v.items()}
        if isinstance(v, list):
            return [walk(x, key) for x in v]
        if isinstance(v, str) and key in ("name", "headline", "description", "alternateName", "caption", "text"):
            return fix_text(v)
        return v
    new = walk(data)
    if new == data:
        return m.group(0)
    return m.group(1) + json.dumps(new, ensure_ascii=False, separators=(",", ":")) + m.group(3)


def fix_html(doc, root="", page_dir=None):
    doc = AYS_POPUP.sub("", doc)
    doc = OLD_LOGO.sub(new_logo, doc)
    doc = add_lingocorner(doc, root)
    doc = style_search(doc)
    doc = add_downloads(doc, root)
    doc = rebuild_elearning(doc, root)
    doc = rebuild_learnapps(doc)
    doc = rebuild_otherlang(doc)
    doc = update_social_icons(doc, root)
    doc = rebuild_prdocs(doc, page_dir)
    doc = rebuild_journal(doc, root, page_dir)
    doc = rebuild_contact(doc, root)
    doc = add_lingo_promo(doc, root)
    doc = style_performance(doc)
    doc = fix_testimonials(doc)
    doc = rebuild_apply(doc)
    doc = rebuild_indstudy(doc)
    doc = rebuild_skillcourses(doc)
    doc = rebuild_specialcourses(doc)
    doc = justify_text(doc)
    doc = fix_icons(doc)
    for pat, rep in CONTACT + CORRECTIONS:
        doc = pat.sub(rep, doc)
    doc = JSONLD.sub(fix_jsonld, doc)
    parts = TOKENS.split(doc)
    out = []
    for part in parts:
        if not part:
            continue
        if part.startswith("<"):
            low = part[:7].lower()
            if low.startswith("<script") or low.startswith("<style") or part.startswith("<!--"):
                out.append(part)
            else:
                out.append(fix_tag(part))
        else:
            out.append(fix_text(part))
    return "".join(out)


def main():
    dest = os.path.join(OUT, *LOGO_DIR.split("/"))
    os.makedirs(dest, exist_ok=True)
    for name in LOGO_FILES + LINGO_FILES + DOWNLOADS_FILES + COURSE_LOGO_FILES + SOCIAL_ICON_FILES:
        shutil.copyfile(os.path.join(ASSETS, name), os.path.join(dest, name))
    changed = 0
    for root, _, files in os.walk(OUT):
        # links in the copy are relative (it also runs on GitHub Pages), so each
        # page needs its own way up to the top folder
        up = os.path.relpath(OUT, root).replace(os.sep, "/")
        up = "" if up == "." else up + "/"
        for name in files:
            if not name.endswith((".html", ".htm")):
                continue
            path = os.path.join(root, name)
            with open(path, encoding="utf-8", errors="surrogateescape") as f:
                doc = f.read()
            new = fix_html(doc, up, root)
            if new != doc:
                with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
                    f.write(new)
                changed += 1
    print("rebranded", changed, "pages")


if __name__ == "__main__":
    main()
