"""Apply page: the application form, redesigned.

Used by rebrand.py (rebuild_apply). WordPress shows the Contact Form 7
application form (form 3691) as grey boxes with the field names written
inside them, the courses as a list you pick from with Ctrl/Command and a plain
Submit button. It is rebuilt as one white rounded card:
  - the form's own "Application Form" heading as a red title
  - a label above every box (taken from the box's placeholder text), with a
    red * for required ones; First/Last Name and Phone/Nationality side by
    side on desktop, one per line on phones
  - the courses as buttons you tap to pick (red when picked). A small script
    keeps them in step with the real list, which stays in the form, so the
    form sends exactly what it did before. Without the script the real list
    shows as before.
  - a full-width red Submit button
Only the form's markup gains labels and ids (its placeholders are dropped);
its fields, names, hidden inputs and spam checks are kept, so it still sends
through WordPress. The page's own header (Elementor template 3721, used only
here) also gets overflow-x:clip, so its hidden phone menu no longer makes the
page slide sideways on phones, and its Facebook, LINE and YouTube icons (see
social.py) the same 10px spacing as the main header's.
"""
import html
import re

from elearning import div_end

FORM_ID = 'data-wpcf7-id="3691"'
SEC_TAGS = re.compile(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->|<(/?)section\b[^>]*>", re.I | re.S)
TOP_SECTION = '<section class="elementor-section elementor-top-section'
OUR_SECTION = '<section class="lc-ap-sec">'
WRAP = re.compile(r'(?<!</label>)<span class="wpcf7-form-control-wrap" data-name="([^"]+)">(.*?)</span>', re.S)

APPLY_CSS = (
    '<style id="lcsiam-apply-css">'
    ".elementor-3721{overflow-x:clip}"
    ".elementor-3721 .elementor-element.elementor-element-9d281b9{--grid-column-gap:10px!important}"
    ".lc-ap-sec{padding:60px 20px 80px;font-family:Roboto,sans-serif}"
    ".lc-ap *{box-sizing:border-box}"
    ".lc-ap{max-width:900px;margin:0 auto}"
    ".lc-ap-card{background:#fff;border:1px solid #EEF2F7;border-radius:20px;box-shadow:0 10px 32px rgba(15,23,42,.08);padding:40px}"
    ".lc-ap .wpcf7 .container{max-width:none!important;width:auto!important;padding:0!important;margin:0!important;"
    "background:none!important;box-shadow:none!important;border:0!important}"
    ".lc-ap .wpcf7 .section-heading{display:block;margin:0 0 22px!important;padding:0!important;font-family:Arial,sans-serif!important;"
    "font-size:40px!important;font-weight:700!important;line-height:1.15!important;color:#E11D2E!important;"
    "letter-spacing:normal!important;text-transform:none!important;text-align:left!important;background:none!important;border:0!important}"
    ".lc-ap .wpcf7 .section-heading:before,.lc-ap .wpcf7 .section-heading:after{display:none!important}"
    ".lc-ap .row{display:flex;gap:18px;margin:0!important}"
    ".lc-ap .col-half{flex:1;min-width:0;padding:0!important}.lc-ap .col-full{flex:1;min-width:0;padding:0!important}"
    ".lc-ap .row p{margin:0 0 18px!important}"
    ".lc-ap-label{display:block;margin:0 0 7px;font-size:14.5px;font-weight:600;color:#334155}"
    ".lc-ap-req{color:#E11D2E}"
    ".lc-ap .wpcf7-form-control-wrap{display:block}"
    ".lc-ap input[type=text],.lc-ap input[type=email],.lc-ap input[type=tel],.lc-ap textarea,.lc-ap select{display:block;"
    "width:100%!important;padding:12px 14px!important;border:1px solid #D7DEE8!important;border-radius:10px!important;"
    "background:#F8FAFC!important;font-size:16px!important;color:#1E293B!important;box-shadow:none!important;"
    "transition:border-color .15s,background .15s,box-shadow .15s}"
    ".lc-ap textarea{height:140px!important;resize:vertical}"
    ".lc-ap input:focus,.lc-ap textarea:focus,.lc-ap select:focus{outline:none;border-color:#046BD2!important;"
    "background:#fff!important;box-shadow:0 0 0 3px rgba(4,107,210,.15)!important}"
    ".lc-ap .lc-ap-hidden-select{position:absolute!important;width:1px!important;height:1px!important;opacity:0;pointer-events:none}"
    ".lc-ap-chips{display:flex;flex-wrap:wrap;gap:8px}"
    ".lc-ap-chip{position:relative;display:inline-flex;align-items:center;margin:0;padding:8px 14px;border:1px solid #D7DEE8;"
    "border-radius:999px;background:#fff;color:#334155;font-size:14.5px;line-height:1.3;cursor:pointer;user-select:none;transition:all .15s}"
    ".lc-ap-chip input{position:absolute;opacity:0;pointer-events:none}"
    ".lc-ap-chip:hover{border-color:#94A3B8}"
    ".lc-ap-chip.on{background:#E11D2E;border-color:#E11D2E;color:#fff}"
    ".lc-ap-chip:has(input:focus-visible){box-shadow:0 0 0 3px rgba(225,29,46,.25)}"
    ".lc-ap .row p>span[style*=italic]{display:block;margin-top:8px;color:#64748B;font-style:normal!important;font-size:13.5px!important}"
    ".lc-ap .row p>br{display:none}"
    ".lc-ap input[type=submit]{width:100%;padding:15px 20px!important;border:0!important;border-radius:10px!important;"
    "background:#E11D2E!important;color:#fff!important;font-size:17px!important;font-weight:700!important;cursor:pointer;"
    "transition:background .2s,transform .2s}"
    ".lc-ap input[type=submit]:hover{background:#B91C1C!important;transform:translateY(-1px)}"
    ".lc-ap .wpcf7-response-output{border-radius:10px;margin:10px 0 0!important}"
    "@media (max-width:767px){.lc-ap-sec{padding:30px 14px 48px}.lc-ap-card{padding:24px 18px}"
    ".lc-ap .row{flex-direction:column;gap:0}"
    ".lc-ap .row>*{width:100%!important;max-width:100%!important;flex:1 1 auto!important}"
    ".lc-ap .wpcf7 .section-heading{font-size:30px!important}}"
    "</style>")
OLD_APPLY_CSS = re.compile(r'<style id="lcsiam-apply-css">.*?</style>', re.S)

# Turns the courses list into tap-to-pick buttons that select the list's own options
APPLY_JS = (
    '<script id="lcsiam-apply-js">(function(){function init(){'
    "var s=document.querySelector('.lc-ap select[name=\"courses[]\"]');if(!s||s.dataset.lcChips)return;s.dataset.lcChips=1;"
    "var box=document.createElement('div');box.className='lc-ap-chips';box.setAttribute('role','group');"
    "box.setAttribute('aria-label','Courses');"
    "[].forEach.call(s.options,function(o){if(!o.value)return;var l=document.createElement('label');l.className='lc-ap-chip';"
    "var c=document.createElement('input');c.type='checkbox';c.checked=o.selected;"
    "c.addEventListener('change',function(){o.selected=c.checked;l.classList.toggle('on',c.checked);"
    "s.dispatchEvent(new Event('change',{bubbles:true}));});"
    "l.classList.toggle('on',o.selected);l.appendChild(c);l.appendChild(document.createTextNode(o.textContent));box.appendChild(l);});"
    "s.parentNode.insertBefore(box,s);s.classList.add('lc-ap-hidden-select');s.tabIndex=-1;s.setAttribute('aria-hidden','true');"
    "var lab=document.querySelector('label[for=\"'+s.id+'\"]');if(lab){lab.removeAttribute('for');}"
    "var p=s.closest('p'),hint=p&&p.querySelector('span[style*=\"italic\"]');if(hint)hint.textContent='Choose one or more';"
    "function clear(){[].forEach.call(box.querySelectorAll('.lc-ap-chip'),function(l){l.classList.remove('on');l.firstChild.checked=false;});}"
    "s.form&&s.form.addEventListener('reset',function(){setTimeout(clear,0);});"
    "document.addEventListener('wpcf7mailsent',clear);}"
    "if(document.readyState!=='loading')init();else document.addEventListener('DOMContentLoaded',init);})();</script>")
OLD_APPLY_JS = re.compile(r'<script id="lcsiam-apply-js">.*?</script>', re.S)


def _sec_end(doc, start):
    depth = 0
    for m in SEC_TAGS.finditer(doc, start):
        if m.group(1) or m.group(0).startswith("<!--"):
            continue
        depth += -1 if m.group(2) else 1
        if depth == 0:
            return m.end()
    return None


def _label(m):
    name, inner = m.group(1), m.group(2)
    ctrl = re.search(r"<(input|select|textarea)\b[^>]*>", inner)
    if not ctrl:
        return m.group(0)
    tag = ctrl.group(0)
    ph = re.search(r'\splaceholder="([^"]*)"', tag)
    text = html.unescape(ph.group(1)).strip() if ph else ""
    if not text:
        text = re.sub(r"[-_]+", " ", name.replace("[]", "")).strip().title()
    fid = "lc-ap-" + re.sub(r"\W+", "-", name.replace("[]", "").lower()).strip("-")
    new_tag = tag
    if not re.search(r"\sid=", new_tag):
        new_tag = re.sub(r"^<(\w+)", lambda x: f'<{x.group(1)} id="{fid}"', new_tag)
    else:
        fid = re.search(r'\sid="([^"]*)"', new_tag).group(1)
    new_tag = re.sub(r'\splaceholder="[^"]*"', "", new_tag)
    req = '<span class="lc-ap-req" aria-hidden="true"> *</span>' if 'aria-required="true"' in tag else ""
    label = f'<label class="lc-ap-label" for="{fid}">{html.escape(text, quote=False)}{req}</label>'
    return label + m.group(0).replace(tag, new_tag, 1)


def _form_block(doc):
    """(start, end) of the application form's <div class="wpcf7">, or None."""
    i = doc.find(FORM_ID)
    if i < 0:
        return None
    start = doc.rfind('<div class="wpcf7 ', 0, i)
    if start < 0:
        return None
    end = div_end(doc, start)
    return (start, end) if end else None


def rebuild_apply(doc):
    found = _form_block(doc)
    if not found:
        return doc
    w, w_end = found
    ours = doc.rfind(OUR_SECTION, 0, w)
    top = doc.rfind(TOP_SECTION, 0, w)
    sec = ours if ours > top else top
    if sec < 0:
        return doc
    sec_end = _sec_end(doc, sec)
    if not sec_end or sec_end < w_end:
        return doc
    if sec == top:
        # only rebuild a section that holds nothing but the form's shortcode widget
        rest = doc[sec:w] + doc[w_end:sec_end]
        if len(re.findall(r'\belementor-widget-[\w-]+" data-id=', rest)) > 1 or "elementor-widget-shortcode" not in rest:
            return doc
    form = WRAP.sub(_label, doc[w:w_end])
    new = f'{OUR_SECTION}<div class="lc-ap"><div class="lc-ap-card">{form}</div></div></section>'
    doc = doc[:sec] + new + doc[sec_end:]
    if OLD_APPLY_CSS.search(doc):
        doc = OLD_APPLY_CSS.sub(lambda _: APPLY_CSS, doc)
    else:
        doc = re.sub(r"</head\s*>", lambda m: APPLY_CSS + m.group(0), doc, count=1, flags=re.I)
    if OLD_APPLY_JS.search(doc):
        return OLD_APPLY_JS.sub(lambda _: APPLY_JS, doc)
    i = doc.rfind("</body>")
    return doc[:i] + APPLY_JS + doc[i:] if i >= 0 else doc
