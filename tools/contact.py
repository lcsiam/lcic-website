"""Contact Us page: the contact section, redesigned.

Used by rebrand.py (rebuild_contact). WordPress draws this section as a red
box (underlined "Contact Us", the campus picture, "Meet Us" with a missing
icon, "Email us" as plain text) next to a plain Contact Form 7 form with
"Follow us" under it. It is rebuilt as:
  - a red rounded panel: "Contact Us", the campus picture in a white frame,
    then rows with line icons for each address box (the email one becomes a
    mailto: link) and "Follow us" with the official social icons
  - a white rounded card titled "Send us a message" holding the form, with
    First and Last Name side by side, rounded fields and a blue Submit button
  - side by side on desktop, stacked on tablets and phones
The form itself (Contact Form 7's <div class="wpcf7">, its fields, hidden
inputs and spam checks) is moved over untouched, so it still sends through
WordPress. Texts, the picture, the email and the social links are read from
the page WordPress serves, so changes made there still come through.
"""
import html
import re

from elearning import div_end
from social import LOGO_DIR, SOCIAL_ICONS

SEC_TAGS = re.compile(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->|<(/?)section\b[^>]*>", re.I | re.S)
TOP_SECTION = '<section class="elementor-section elementor-top-section'
FORM_TITLE = "Send us a message"
PICTURE_ALT = "Siam University campus map"

ICONS = {
    "pin": '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
    "mail": '<path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/>',
    "share": ('<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/>'
              '<line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/>'),
}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def _icon(name):
    return (f'<span class="lc-cu-ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{ICONS[name]}</svg></span>')


def _sec_end(doc, start):
    depth = 0
    for m in SEC_TAGS.finditer(doc, start):
        if m.group(1) or m.group(0).startswith("<!--"):
            continue
        depth += -1 if m.group(2) else 1
        if depth == 0:
            return m.end()
    return None


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def _widgets(body, kind):
    out = []
    for m in re.finditer(r'<div class="elementor-element [^"]*\belementor-widget-%s\b' % kind, body):
        e = div_end(body, m.start())
        if e:
            out.append(body[m.start():e])
    return out


def _clean_desc(s):
    s = re.sub(r"<br\s*/?>", "<br>", s.strip())
    return re.sub(r"<(?!br>)[^>]+>", "", s)


def _parse(doc):
    form_at = doc.find('<div class="wpcf7 ')
    if form_at < 0:
        return None
    start = doc.rfind(TOP_SECTION, 0, form_at)
    end = _sec_end(doc, start) if start >= 0 else None
    if end is None or not start < form_at < end:
        return None
    body = doc[start:end]
    headings = [_text(h) for w in _widgets(body, "heading") for h in re.findall(r"<h[1-6][^>]*>(.*?)</h[1-6]>", w, re.S)]
    if not headings or headings[0].lower() != "contact us":
        return None
    rows = []
    for w in _widgets(body, "icon-box"):
        t = re.search(r'<h[1-6] class="elementor-icon-box-title">(.*?)</h[1-6]>', w, re.S)
        d = re.search(r'<p class="elementor-icon-box-description">(.*?)</p>', w, re.S)
        if t and d:
            rows.append({"title": _text(t.group(1)), "desc": _clean_desc(d.group(1))})
    social = [html.unescape(h) for w in _widgets(body, "social-icons") for h in re.findall(r'<a\s[^>]*href="([^"]+)"', w)]
    img = re.search(r"<img\s[^>]*>", "".join(_widgets(body, "image")))
    f = body.find('<div class="wpcf7 ')
    return start, end, {
        "title": headings[0], "follow": next((h for h in headings[1:] if "follow" in h.lower()), "Follow us"),
        "rows": rows, "social": social, "img": img.group(0) if img else "", "form": body[f:div_end(body, f)]}


def _parse_rebuilt(doc):
    start = doc.find('<section class="lc-cu-sec">')
    end = _sec_end(doc, start) if start >= 0 else None
    if end is None:
        return None
    body = doc[start:end]
    rows = [{"title": _text(t), "desc": _clean_desc(re.sub(r'<a [^>]*>(.*?)</a>', r"\1", d, flags=re.S))}
            for t, d in re.findall(r'<div class="lc-cu-row lc-cu-info-row"><span class="lc-cu-ic">.*?</span><div>'
                                   r'<div class="lc-cu-rt">(.*?)</div><div class="lc-cu-rd">(.*?)</div></div></div>', body, re.S)]
    follow = re.search(r'<div class="lc-cu-row lc-cu-follow">.*?<div class="lc-cu-rt">(.*?)</div>', body, re.S)
    img = re.search(r'<div class="lc-cu-pic">(<img\s[^>]*>)', body)
    f = body.find('<div class="wpcf7 ')
    if f < 0:
        return None
    return start, end, {
        "title": _text(re.search(r'<h2 class="lc-cu-h">(.*?)</h2>', body, re.S).group(1)),
        "follow": _text(follow.group(1)) if follow else "Follow us", "rows": rows,
        "social": [html.unescape(h) for h in re.findall(r'<a class="lc-cu-soc" href="([^"]+)"', body)],
        "img": img.group(1) if img else "", "form": body[f:div_end(body, f)]}


def _picture(tag):
    if not tag:
        return ""
    tag = re.sub(r'\s(?:fetchpriority|class|sizes|alt)="[^"]*"', "", tag)
    return tag.replace("<img", f'<img class="lc-cu-img" alt="{PICTURE_ALT}"', 1)


def _section(d, root):
    e = html.escape
    rows = []
    for r in d["rows"]:
        mail = EMAIL.search(_text(r["desc"]))
        if mail:
            desc = EMAIL.sub(lambda m: f'<a class="lc-cu-mail" href="mailto:{m.group(0)}">{m.group(0)}</a>', r["desc"])
        else:
            desc = r["desc"]
        rows.append(f'<div class="lc-cu-row lc-cu-info-row">{_icon("mail" if mail else "pin")}<div>'
                    f'<div class="lc-cu-rt">{e(r["title"])}</div><div class="lc-cu-rd">{desc}</div></div></div>')
    links = []
    for href in d["social"]:
        host = re.sub(r"^https?://([^/]+).*$", r"\1", href).lower()
        for domain, (file, name) in SOCIAL_ICONS.items():
            if host == domain or host.endswith("." + domain):
                links.append(f'<a class="lc-cu-soc" href="{e(href)}" target="_blank" rel="noopener" aria-label="{name}">'
                             f'<img src="{root}{LOGO_DIR}/{file}" alt="" width="64" height="64"></a>')
    follow = (f'<div class="lc-cu-row lc-cu-follow">{_icon("share")}<div><div class="lc-cu-rt">{e(d["follow"])}</div>'
              f'<div class="lc-cu-socs">{"".join(links)}</div></div></div>') if links else ""
    picture = _picture(d["img"])
    return ('<section class="lc-cu-sec"><div class="lc-cu">'
            f'<div class="lc-cu-info"><h2 class="lc-cu-h">{e(d["title"])}</h2>'
            + (f'<div class="lc-cu-pic">{picture}</div>' if picture else "")
            + "".join(rows) + follow + '</div>'
            f'<div class="lc-cu-formcard"><h3 class="lc-cu-fh">{e(FORM_TITLE)}</h3>{d["form"]}</div>'
            '</div></section>')


CONTACT_CSS = (
    '<style id="lcsiam-contact-css">'
    ".lc-cu-sec{padding:50px 20px 70px}"
    ".lc-cu{box-sizing:border-box;width:100%;max-width:1200px;margin:0 auto;display:grid;grid-template-columns:1fr 1fr;"
    "gap:28px;align-items:start;font-family:Roboto,sans-serif}"
    ".lc-cu *{box-sizing:border-box}"
    ".lc-cu-info,.lc-cu-formcard{padding:32px;border-radius:18px}"
    # red panel
    ".lc-cu-info{background:linear-gradient(160deg,#EF3340,#C8102E);color:#fff;box-shadow:0 10px 30px rgba(200,16,46,.28)}"
    ".lc-cu .lc-cu-h{margin:0 0 20px;font-family:Arial,sans-serif;font-size:40px;font-weight:700;line-height:1.15;"
    "color:#fff;letter-spacing:normal;text-transform:none}"
    ".lc-cu-pic{margin-bottom:22px;line-height:0;border:4px solid rgba(255,255,255,.9);border-radius:14px;overflow:hidden}"
    ".lc-cu .lc-cu-img{display:block;width:100%!important;height:auto!important;max-width:none;margin:0;border-radius:10px}"
    ".lc-cu-row{display:flex;align-items:flex-start;gap:14px;padding:14px 0;border-top:1px solid rgba(255,255,255,.25)}"
    ".lc-cu-ic{flex:none;display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;"
    "border-radius:12px;background:rgba(255,255,255,.18);color:#fff}"
    ".lc-cu-ic svg{width:22px;height:22px}"
    ".lc-cu-rt{margin-bottom:2px;font-size:17px;font-weight:700;color:#fff}"
    ".lc-cu-rd{font-size:16px;line-height:1.5;color:rgba(255,255,255,.92)}"
    ".lc-cu a.lc-cu-mail{color:#fff!important;font-weight:500;text-decoration:none!important}"
    ".lc-cu a.lc-cu-mail:hover,.lc-cu a.lc-cu-mail:focus-visible{text-decoration:underline!important}"
    ".lc-cu-socs{display:flex;gap:10px;width:max-content;margin-top:6px;padding:6px 8px;border-radius:12px;"
    "background:rgba(255,255,255,.95)}"
    ".lc-cu a.lc-cu-soc{display:block;width:32px;height:32px;transition:transform .2s}"
    ".lc-cu a.lc-cu-soc:hover,.lc-cu a.lc-cu-soc:focus-visible{transform:translateY(-2px)}"
    ".lc-cu a.lc-cu-soc img{display:block;width:100%!important;height:100%!important;max-width:none;margin:0;border-radius:22%}"
    # form card
    ".lc-cu-formcard{background:#fff;border:1px solid #EEF2F7;box-shadow:0 6px 24px rgba(15,23,42,.08)}"
    ".lc-cu .lc-cu-fh{margin:0 0 18px;font-family:Arial,sans-serif;font-size:26px;font-weight:700;color:#1E293B;"
    "letter-spacing:normal;text-transform:none}"
    ".lc-cu .wpcf7-form{display:grid;grid-template-columns:1fr 1fr;gap:4px 16px;margin:0}"
    ".lc-cu .wpcf7-form>p{grid-column:1/-1;margin:0 0 12px!important}"
    ".lc-cu .wpcf7-form>p:nth-of-type(1),.lc-cu .wpcf7-form>p:nth-of-type(2){grid-column:auto}"
    ".lc-cu .wpcf7-form>fieldset,.lc-cu .wpcf7-form br{display:none}"
    ".lc-cu .wpcf7-form>.wpcf7-response-output{grid-column:1/-1;margin:6px 0 0!important;border-radius:10px}"
    ".lc-cu .wpcf7-form label{display:block;margin:0 0 6px;font-size:14.5px;font-weight:600;color:#334155}"
    ".lc-cu .wpcf7-form-control-wrap{display:block}"
    ".lc-cu .wpcf7-form input[type=text],.lc-cu .wpcf7-form input[type=email],.lc-cu .wpcf7-form textarea{"
    "display:block;width:100%!important;margin-top:6px;padding:12px 14px!important;border:1px solid #D7DEE8!important;"
    "border-radius:10px!important;background:#F8FAFC!important;font-size:16px;color:#1E293B;box-shadow:none!important;"
    "transition:border-color .15s,background .15s,box-shadow .15s}"
    ".lc-cu .wpcf7-form textarea{min-height:130px;resize:vertical}"
    ".lc-cu .wpcf7-form input:focus,.lc-cu .wpcf7-form textarea:focus{outline:none;border-color:#046BD2!important;"
    "background:#fff!important;box-shadow:0 0 0 3px rgba(4,107,210,.15)!important}"
    ".lc-cu .wpcf7-form input[type=submit]{width:100%;margin-top:4px;padding:14px 20px!important;border:0!important;"
    "border-radius:10px!important;background:#046BD2!important;font-size:17px;font-weight:700;color:#fff!important;"
    "cursor:pointer;transition:background .2s,transform .2s}"
    ".lc-cu .wpcf7-form input[type=submit]:hover,.lc-cu .wpcf7-form input[type=submit]:focus-visible{"
    "background:#0356A8!important;transform:translateY(-1px)}"
    ".lc-cu .wpcf7-not-valid-tip{margin-top:4px;font-size:13.5px}"
    "@media (max-width:1024px){.lc-cu{grid-template-columns:1fr}}"
    "@media (max-width:767px){.lc-cu-sec{padding:30px 14px 48px}.lc-cu-info,.lc-cu-formcard{padding:22px 18px}"
    ".lc-cu .lc-cu-h{font-size:32px}.lc-cu .wpcf7-form{grid-template-columns:1fr}"
    ".lc-cu .wpcf7-form>p:nth-of-type(1),.lc-cu .wpcf7-form>p:nth-of-type(2){grid-column:1/-1}}"
    "</style>")
OLD_CONTACT_CSS = re.compile(r'<style id="lcsiam-contact-css">.*?</style>', re.S)


def rebuild_contact(doc, root=""):
    """root: the way from this page up to the site's top folder, e.g. "../"."""
    rebuilt = 'id="lcsiam-contact-css"' in doc
    found = _parse_rebuilt(doc) if rebuilt else _parse(doc)
    if not found:
        return doc
    start, end, data = found
    doc = doc[:start] + _section(data, root) + doc[end:]
    if rebuilt:
        return OLD_CONTACT_CSS.sub(lambda m: CONTACT_CSS, doc)
    return re.sub(r"</head\s*>", lambda m: CONTACT_CSS + m.group(0), doc, count=1, flags=re.I)
