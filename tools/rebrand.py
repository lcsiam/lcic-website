#!/usr/bin/env python3
"""Rebrand the static copy: LCIC -> LCSIAM, and drop "International College".

Run by .github/workflows/mirror.yml after the download:  python tools/rebrand.py site

Only words people read are changed: page text, <title>, alt/title/aria-label/
placeholder attributes, meta descriptions and JSON-LD names. Links, file names,
email addresses, CSS classes and scripts are left alone so nothing breaks.

The exceptions are CONTACT below: LCSIAM's own email and room, which are
replaced everywhere in a page, mailto: links included; and the header logo
(OLD_LOGO), which is swapped for the Language Center logo kept in tools/assets.
"""
import json
import os
import re
import shutil
import sys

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


# LCSIAM's contact details. The WordPress site still shows the old ones, so they
# are swapped on every page, links included. Each entry: (pattern, replacement).
CONTACT = [
    (re.compile(r"\blcic@siam\.edu\b", re.I), "lcsiam@siam.edu"),
    # "Building 2, Room 2-302", "Building 2 • Room 2-302", "2nd Building, Room 2-302"
    (re.compile(r"\b(?:Building\s+2|2nd\s+Building)(\s*[,•·]\s*)Room\s+2-302\b", re.I), r"Building 19\1Room 19-1205"),
    (re.compile(r"\bRoom\s+2-302\b", re.I), "Room 19-1205"),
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


def fix_html(doc):
    doc = OLD_LOGO.sub(new_logo, doc)
    for pat, rep in CONTACT:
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
    for name in LOGO_FILES:
        shutil.copyfile(os.path.join(ASSETS, name), os.path.join(dest, name))
    changed = 0
    for root, _, files in os.walk(OUT):
        for name in files:
            if not name.endswith((".html", ".htm")):
                continue
            path = os.path.join(root, name)
            with open(path, encoding="utf-8", errors="surrogateescape") as f:
                doc = f.read()
            new = fix_html(doc)
            if new != doc:
                with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
                    f.write(new)
                changed += 1
    print("rebranded", changed, "pages")


if __name__ == "__main__":
    main()
