"""E-Learning page: the "Learning APPS" section, redesigned, with no links.

Used by rebrand.py (rebuild_learnapps). WordPress draws this section twice,
once for computers and tablets and once for phones, as Elementor image boxes
whose icon and name both link to Google Play: the names show as underlined
links and the developers in link blue, and several links are wrong (ELSA
Speak and English Listening and Speaking go to the same app; LearnEnglish
Grammar goes to Rosetta Stone). Here it becomes one section for every screen:
  - the heading and a line telling students to look the apps up by name in
    the App Store or Google Play, so iPhone users are not sent to Google Play
  - each app is a white rounded card with its icon, name and developer as
    plain text: nothing in it is a link or looks like one
  - three cards to a row on computers, two on tablets, one on phones
The apps (icon, name, developer) are read from the computer version of the
section WordPress serves, so apps added or changed there still come through;
only the look is replaced. The phone version is taken out.
"""
import html
import re

from elearning import div_end

HEADING = "Learning Apps"
INTRO = ("Practise English on your phone with these apps. "
         "Look them up by name in the App Store or Google Play.")

# the computer version's heading; the phone version's says "Learning APP"
DESKTOP_H = re.compile(r'<h2 class="jltma-gradient-headline">\s*Learning APPS\s*</h2>')
PHONE_H = re.compile(r'<h2 class="jltma-gradient-headline">\s*Learning APPS?\s*</h2>')
PHONE_BLOCK = re.compile(
    r'\s*<div class="elementor-element [^"]*\belementor-hidden-desktop elementor-hidden-tablet\b[^"]*"')
BOX = re.compile(r'<div class="elementor-image-box-wrapper">(.*?)</div></div>', re.S)


def _text(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def _attr(tag, name):
    m = re.search(r'\s%s="([^"]*)"' % name, tag)
    return html.unescape(m.group(1)) if m else ""


def _apps(body):
    """Each image box's icon (src, srcset), name and developer."""
    apps = []
    for m in BOX.finditer(body):
        box = m.group(1)
        img = re.search(r"<img\b[^>]*>", box)
        name = re.search(r'<h5 class="elementor-image-box-title">(.*?)</h5>', box, re.S)
        dev = re.search(r'<p class="elementor-image-box-description">(.*?)</p>', box, re.S)
        if img and name and _text(name.group(1)):
            apps.append({"src": _attr(img.group(0), "src"), "srcset": _attr(img.group(0), "srcset"),
                         "name": _text(name.group(1)), "dev": _text(dev.group(1)) if dev else ""})
    return apps


def _block(doc, at):
    """(start, end) of the Elementor element whose opening tag holds position at."""
    start = doc.rfind("<div", 0, at)
    end = div_end(doc, start) if start >= 0 else None
    return (start, end) if end else None


def _parse(doc):
    """The computer section's inner box (start, end), its apps, and the phone
    version's wrapper (start, end) or None."""
    h = DESKTOP_H.search(doc)
    if not h:
        return None
    sec = doc.rfind('e-con e-parent"', 0, h.start())
    sec = doc.rfind("<div", 0, sec)
    inner = doc.find('<div class="e-con-inner">', sec)
    end = div_end(doc, inner) if 0 <= inner < h.start() else None
    if end is None:
        return None
    apps = _apps(doc[inner:end])
    if not apps:
        return None
    # the phone version: an element hidden on computers and tablets, right
    # after the section, that holds the other heading and image boxes
    phone = None
    m = PHONE_BLOCK.match(doc, div_end(doc, sec))
    if m:
        blk = _block(doc, m.end())
        if blk and PHONE_H.search(doc, *blk) and "elementor-widget-image-box" in doc[blk[0]:blk[1]]:
            phone = blk
    start = inner + len('<div class="e-con-inner">')
    return sec, start, end - len("</div>"), apps, phone


def _parse_rebuilt(doc):
    """The apps from a page this module already rebuilt (its <div class="lc-apps">)."""
    start = doc.find('<div class="lc-apps">')
    end = div_end(doc, start) if start >= 0 else None
    if end is None:
        return None
    apps = []
    for it in re.findall(r'<li class="lc-apps-item">(.*?)</li>', doc[start:end], re.S):
        img = re.search(r"<img\b[^>]*>", it)
        name = re.search(r'<span class="lc-apps-name">(.*?)</span>', it, re.S)
        dev = re.search(r'<span class="lc-apps-dev">(.*?)</span>', it, re.S)
        if img and name:
            apps.append({"src": _attr(img.group(0), "src"), "srcset": _attr(img.group(0), "srcset"),
                         "name": _text(name.group(1)), "dev": _text(dev.group(1)) if dev else ""})
    if not apps:
        return None
    return start, end, apps


def _section(apps):
    e = html.escape
    items = []
    for a in apps:
        srcset = f' srcset="{e(a["srcset"])}" sizes="56px"' if a["srcset"] else ""
        dev = f'<span class="lc-apps-dev">{e(a["dev"])}</span>' if a["dev"] else ""
        items.append(
            f'<li class="lc-apps-item"><img class="lc-apps-icon" src="{e(a["src"])}"{srcset} alt="" '
            f'width="56" height="56" loading="lazy" decoding="async">'
            f'<span class="lc-apps-text"><span class="lc-apps-name">{e(a["name"])}</span>{dev}</span></li>')
    return ('<div class="lc-apps">'
            f'<h2 class="lc-apps-h">{e(HEADING)}</h2><p class="lc-apps-intro">{e(INTRO)}</p>'
            f'<ul class="lc-apps-grid">{"".join(items)}</ul></div>')


APPS_CSS = (
    '<style id="lcsiam-learnapps-css">'
    ".lc-apps{width:100%;max-width:1200px;margin:0 auto;padding:0 24px;box-sizing:border-box;"
    "font-family:Roboto,sans-serif}"
    ".lc-apps *{box-sizing:border-box}"
    # red, as WordPress has it, in the size of the page's other headings
    ".lc-apps .lc-apps-h{margin:0 0 12px;font-family:Arial,sans-serif;font-size:44px;font-weight:700;"
    "line-height:1.15;text-align:center;color:#E63946;letter-spacing:normal;text-transform:none}"
    ".lc-apps .lc-apps-intro{max-width:760px;margin:0 auto 36px;font-size:17px;line-height:1.5;"
    "text-align:center;color:#5A6785}"
    ".lc-apps ul.lc-apps-grid{margin:0!important;padding:0;list-style:none;display:grid;"
    "grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}"
    ".lc-apps li.lc-apps-item{margin:0!important;display:flex;align-items:center;gap:16px;padding:16px 18px;"
    "background:#fff;border:1px solid #E6EAF2;border-radius:14px;box-shadow:0 1px 3px rgba(11,31,77,.06)}"
    ".lc-apps .lc-apps-icon{flex:none;display:block;width:56px!important;height:56px!important;max-width:none;"
    "margin:0;border:0;border-radius:12px!important;object-fit:cover;box-shadow:0 0 0 1px rgba(11,31,77,.08)}"
    ".lc-apps-text{min-width:0;display:flex;flex-direction:column;gap:4px}"
    ".lc-apps-name{font-size:16px;font-weight:600;line-height:1.3;color:#0B1F4D;overflow-wrap:anywhere}"
    ".lc-apps-dev{font-size:14px;line-height:1.3;color:#5A6785}"
    "@media (max-width:1024px){.lc-apps ul.lc-apps-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}"
    "@media (max-width:767px){"
    # WordPress gives the section 5rem above and below
    ".e-con:has(>.e-con-inner>.lc-apps){--padding-top:3rem;--padding-bottom:3rem}"
    ".lc-apps{padding:0 16px}.lc-apps .lc-apps-h{font-size:32px}"
    ".lc-apps .lc-apps-intro{margin-bottom:24px;font-size:15px}"
    ".lc-apps ul.lc-apps-grid{grid-template-columns:1fr;gap:10px}"
    ".lc-apps li.lc-apps-item{gap:14px;padding:12px 14px}"
    ".lc-apps .lc-apps-icon{width:48px!important;height:48px!important;border-radius:11px!important}}"
    "</style>")
OLD_APPS_CSS = re.compile(r'<style id="lcsiam-learnapps-css">.*?</style>', re.S)


def rebuild_learnapps(doc):
    if 'id="lcsiam-learnapps-css"' in doc:
        # a page from an earlier run: redraw the section and bring the CSS up to date
        found = _parse_rebuilt(doc)
        if not found:
            return doc
        start, end, apps = found
        doc = doc[:start] + _section(apps) + doc[end:]
        return OLD_APPS_CSS.sub(lambda m: APPS_CSS, doc)
    found = _parse(doc)
    if not found:
        return doc
    sec, start, end, apps, phone = found
    if phone:
        # take out the phone version, with its indent and line break (it comes
        # after the section, so start, end and sec stay where they are)
        a, b = phone
        line = doc.rfind("\n", 0, a) + 1
        if not doc[line:a].strip():
            a = line
        b += 2 if doc.startswith("\r\n", b) else 1 if doc.startswith("\n", b) else 0
        doc = doc[:a] + doc[b:]
    doc = doc[:start] + _section(apps) + doc[end:]
    # the one section now shows on phones too
    tag_end = doc.find(">", sec)
    doc = doc[:sec] + doc[sec:tag_end].replace(" elementor-hidden-mobile", "", 1) + doc[tag_end:]
    return re.sub(r"</head\s*>", lambda m: APPS_CSS + m.group(0), doc, count=1, flags=re.I)
