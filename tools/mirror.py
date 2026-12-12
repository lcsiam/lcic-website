#!/usr/bin/env python3
"""Make a static HTML copy of lcic.icosiam.com.

Run by .github/workflows/mirror.yml as:  python tools/mirror.py site

1. Finds every public page and post (WordPress sitemap, REST API, internal links).
2. Downloads each page and every file it uses: CSS, JS, fonts, images, PDFs.
3. Opens every page in a headless browser to catch files loaded by JavaScript.
4. Rewrites links to relative paths so the copy works on GitHub Pages
   (or any static host, in any sub-folder).
"""
import html
import os
import posixpath
import re
import sys
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

import requests

ORIGIN = os.environ.get("MIRROR_ORIGIN", "https://lcic.icosiam.com").rstrip("/")
HOST = urlsplit(ORIGIN).netloc
OUT = sys.argv[1] if len(sys.argv) > 1 else "site"
MAX_PAGES = 800
MAX_BYTES = 95 * 1024 * 1024  # GitHub refuses files over 100 MB
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

H = re.escape(HOST)
# One URL character: stops at quotes, spaces, brackets, backslashes and HTML-escaped quotes.
CH = r"(?:(?!&quot;|&#0?39;|&#x27;|&#034;)[^\s\"'<>()\\])"
PLAIN_URL = re.compile(r"(?:https?:)?//" + H + r"(/" + CH + r"*)?")
ESC_URL = re.compile(r"(?:https?:)?\\/\\/" + H + r"((?:\\/" + CH + r"*)*)")
ATTR_ROOT = re.compile(r"""(\b(?:href|src|action|poster|data-src|data-href)\s*=\s*["'])(/(?!/)[^"']*)""")
CSS_ROOT = re.compile(r"""(url\(\s*["']?)(/(?!/)[^"')]*)""")
CSS_REF = re.compile(r"""url\(\s*(["']?)([^"')]+?)\1\s*\)|@import\s+(["'])([^"']+)\3""")
JS_CHUNK = re.compile(r"""["']([\w.-]+\.bundle(?:\.min)?\.js)["']""")
STRIP_LINKS = re.compile(
    r"""<link\b[^>]*\brel=["'](?:canonical|shortlink|EditURI|pingback|wlwmanifest|https://api\.w\.org/)["'][^>]*>\s*"""
    r"""|<link\b[^>]*\btype=["']application/(?:rss\+xml|atom\+xml|json\+oembed|xml\+oembed|json)["'][^>]*>\s*""",
    re.I)
SKIP_PAGE = re.compile(
    r"^/(?:wp-admin|wp-json|wp-content|wp-includes|author|comments|xmlrpc\.php|wp-login\.php|wp-cron\.php|wp-signup\.php)"
    r"|/(?:feed|embed|trackback|amp)/?$|wp-sitemap|\.php$")
SAFE = "/._-~+!$&'()*,;=:@%"

session = requests.Session()
session.headers["User-Agent"] = UA
session.mount("https://", requests.adapters.HTTPAdapter(pool_connections=8, pool_maxsize=8))
session.mount("http://", requests.adapters.HTTPAdapter(pool_connections=8, pool_maxsize=8))


def log(*a):
    print(*a, flush=True)


def fetch(url):
    for attempt in range(4):
        try:
            r = session.get(url, timeout=90)
        except requests.RequestException as e:
            log("  retry", url, type(e).__name__)
            time.sleep(3 * (attempt + 1))
            continue
        if r.status_code in (429, 502, 503, 504):
            log("  retry", url, r.status_code)
            time.sleep(5 * (attempt + 1))
            continue
        return r
    return None


def norm_path(path):
    """'/a%20b/?x#y' -> '/a b/' (decoded, no query or fragment)."""
    path = path.split("#", 1)[0].split("?", 1)[0]
    p = unquote(html.unescape(path)) or "/"
    trailing = p.endswith("/")
    p = posixpath.normpath(p)
    if p.startswith("//"):
        p = "/" + p.lstrip("/")
    if trailing and p != "/":
        p += "/"
    return p


def is_page(p):
    base = posixpath.basename(p)
    return p.endswith("/") or "." not in base or base.endswith((".html", ".htm"))


def local_file(p):
    """Site path -> file path inside OUT."""
    if p.endswith("/"):
        p += "index.html"
    elif "." not in posixpath.basename(p):
        p += "/index.html"
    p = p.lstrip("/")
    if p.startswith("..") or not p:
        return None
    return p


def url_of(p):
    return ORIGIN + quote(p, safe=SAFE)


def refs_in_html(text):
    for m in PLAIN_URL.finditer(text):
        yield m.group(1) or "/"
    for m in ESC_URL.finditer(text):
        yield (m.group(1) or "\\/").replace("\\/", "/")
    for m in ATTR_ROOT.finditer(text):
        yield m.group(2)
    for m in CSS_ROOT.finditer(text):
        yield m.group(2)


def refs_in_css(text, css_url):
    for m in CSS_REF.finditer(text):
        ref = (m.group(2) or m.group(4) or "").strip()
        if not ref or ref.startswith(("data:", "#", "about:", "javascript:")):
            continue
        u = urlsplit(urljoin(css_url, ref))
        if u.netloc == HOST:
            yield u.path
    for m in PLAIN_URL.finditer(text):
        yield m.group(1) or "/"


def refs_in_js(text, js_url):
    for m in JS_CHUNK.finditer(text):
        u = urlsplit(urljoin(js_url, m.group(1)))
        if u.netloc == HOST:
            yield u.path


class Mirror:
    def __init__(self):
        self.page_q = deque()
        self.page_seen = set()
        self.pages = {}          # site path -> local file
        self.assets = set()      # site paths
        self.asset_done = set()
        self.failed = []
        self.skipped_big = []

    # ---------- discovery ----------
    def add_ref(self, ref):
        if not ref:
            return
        if "?" in ref and is_page(norm_path(ref)) and not ref.split("?", 1)[0].endswith((".html", ".htm")):
            return  # ?p=123, ?s=search, ?replytocom ...
        p = norm_path(ref)
        if p.endswith(".php"):
            return
        if is_page(p) and not p.endswith("/") and "." not in posixpath.basename(p):
            p += "/"  # WordPress redirects /about-us to /about-us/
        if is_page(p):
            if not SKIP_PAGE.search(p) and p not in self.page_seen:
                self.page_seen.add(p)
                self.page_q.append(p)
        elif p not in self.assets:
            self.assets.add(p)

    def seed(self):
        self.add_ref("/")
        todo, seen = deque([ORIGIN + "/wp-sitemap.xml", ORIGIN + "/sitemap_index.xml"]), set()
        while todo:
            u = todo.popleft()
            if u in seen:
                continue
            seen.add(u)
            r = fetch(u)
            if r is None or r.status_code != 200:
                continue
            try:
                root = ET.fromstring(r.content)
            except ET.ParseError:
                continue
            for el in root.iter():
                if el.tag.endswith("loc") and el.text:
                    loc = el.text.strip()
                    if loc.endswith(".xml"):
                        if "users" not in loc and "author" not in loc:
                            todo.append(loc)
                    elif urlsplit(loc).netloc == HOST:
                        self.add_ref(urlsplit(loc).path)
        for kind in ("pages", "posts"):
            for n in range(1, 30):
                r = fetch(ORIGIN + "/wp-json/wp/v2/" + kind + "?per_page=100&_fields=link&page=" + str(n))
                if r is None or r.status_code != 200:
                    break
                try:
                    items = r.json()
                except ValueError:
                    break
                for it in items:
                    u = urlsplit(it.get("link", ""))
                    if u.netloc == HOST and not u.query:
                        self.add_ref(u.path)
                if len(items) < 100:
                    break
        log("seeded", len(self.page_q), "pages")

    # ---------- download ----------
    def save(self, lf, data):
        full = os.path.join(OUT, lf)
        os.makedirs(os.path.dirname(full) or OUT, exist_ok=True)
        with open(full, "wb") as f:
            f.write(data)

    def crawl_pages(self):
        while self.page_q and len(self.pages) < MAX_PAGES:
            p = self.page_q.popleft()
            if p in self.pages:
                continue
            r = fetch(url_of(p))
            if r is None or r.status_code != 200 or "text/html" not in r.headers.get("content-type", ""):
                self.failed.append((p, r.status_code if r is not None else "error"))
                continue
            final = urlsplit(r.url)
            if final.netloc != HOST:
                continue
            fp = norm_path(final.path)
            for path in {p, fp}:
                lf = local_file(path)
                if lf and path not in self.pages:
                    self.save(lf, r.content)
                    self.pages[path] = lf
            text = r.content.decode("utf-8", "replace")
            for ref in refs_in_html(text):
                self.add_ref(ref)
            log("page", len(self.pages), p)

    def download_asset(self, p):
        lf = local_file(p)
        if not lf:
            return None
        full = os.path.join(OUT, lf)
        if os.path.isfile(full):
            return lf
        r = fetch(url_of(p))
        if r is None or r.status_code != 200:
            self.failed.append((p, r.status_code if r is not None else "error"))
            return None
        if "text/html" in r.headers.get("content-type", "") and not lf.endswith((".html", ".htm")):
            self.failed.append((p, "html instead of file"))
            return None
        if len(r.content) > MAX_BYTES:
            self.skipped_big.append((p, len(r.content)))
            return None
        self.save(lf, r.content)
        return lf

    def drain_assets(self):
        while True:
            todo = sorted(self.assets - self.asset_done)
            if not todo:
                return
            self.asset_done.update(todo)
            log("downloading", len(todo), "files")
            with ThreadPoolExecutor(6) as ex:
                results = list(ex.map(self.download_asset, todo))
            for p, lf in zip(todo, results):
                if not lf:
                    continue
                if lf.endswith(".css"):
                    text = open(os.path.join(OUT, lf), encoding="utf-8", errors="replace").read()
                    for ref in refs_in_css(text, url_of(p)):
                        self.add_ref(ref)
                elif lf.endswith(".js"):
                    text = open(os.path.join(OUT, lf), encoding="utf-8", errors="replace").read()
                    for ref in refs_in_js(text, url_of(p)):
                        self.add_ref(ref)

    def browser_pass(self):
        """Open every page in Chromium to catch files that JavaScript loads."""
        try:
            self._browser_pass()
        except Exception as e:
            log("browser pass failed:", type(e).__name__, e)

    def _browser_pass(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            log("playwright not installed; skipping browser pass")
            return
        found = set()
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for vw, vh in ((1366, 900), (390, 844)):
                ctx = browser.new_context(user_agent=UA, viewport={"width": vw, "height": vh})
                for i, p in enumerate(sorted(self.pages)):
                    if vw < 1000 and i > 25:
                        break  # mobile pass only for the first pages
                    page = ctx.new_page()
                    page.on("request", lambda req: found.add(req.url))
                    try:
                        page.goto(url_of(p), wait_until="load", timeout=90000)
                        for _ in range(15):
                            page.mouse.wheel(0, 800)
                            page.wait_for_timeout(200)
                        page.wait_for_timeout(1500)
                    except Exception as e:  # keep going on timeouts
                        log("  browser", p, type(e).__name__)
                    page.close()
                ctx.close()
            browser.close()
        before = len(self.assets)
        for u in found:
            s = urlsplit(u)
            if s.netloc == HOST and not s.path.startswith(("/wp-json", "/wp-admin")):
                p = norm_path(s.path)
                if not is_page(p):
                    self.add_ref(s.path)
        log("browser pass found", len(self.assets) - before, "more files")

    # ---------- rewrite ----------
    def resolve(self, ref, from_lf):
        frag = ref.split("#", 1)[1] if "#" in ref else ""
        p = norm_path(ref)
        if "?" in ref.split("#", 1)[0] and is_page(p):
            return None  # ?p=123 style links keep pointing at the original site
        target = p.lstrip("/")
        fs = os.path.join(OUT, target)
        from_dir = posixpath.dirname(from_lf) or "."
        if p.endswith("/") or os.path.isdir(fs):
            if not os.path.isdir(fs):
                return None
            r = posixpath.relpath(target.rstrip("/") or ".", from_dir)
            r = "./" if r == "." else r + "/"
        elif os.path.isfile(fs):
            r = posixpath.relpath(target, from_dir)
        else:
            return None
        r = quote(r, safe=SAFE.replace("%", ""))
        return r + ("#" + frag if frag else "")

    def rewrite(self, lf, is_html):
        full = os.path.join(OUT, lf)
        text = open(full, encoding="utf-8", errors="surrogateescape").read()

        def plain(m):
            r = self.resolve(m.group(1) or "/", lf)
            return r if r is not None else m.group(0)

        def esc(m):
            r = self.resolve((m.group(1) or "\\/").replace("\\/", "/"), lf)
            return r.replace("/", "\\/") if r is not None else m.group(0)

        def rootrel(m):
            r = self.resolve(m.group(2), lf)
            return m.group(1) + (r if r is not None else ORIGIN + m.group(2))

        new = text
        if is_html:
            new = STRIP_LINKS.sub("", new)
        new = PLAIN_URL.sub(plain, new)
        new = ESC_URL.sub(esc, new)
        if is_html:
            new = ATTR_ROOT.sub(rootrel, new)
        new = CSS_ROOT.sub(rootrel, new)
        if new != text:
            with open(full, "w", encoding="utf-8", errors="surrogateescape") as f:
                f.write(new)

    def rewrite_all(self):
        n = 0
        for root, _, files in os.walk(OUT):
            for name in files:
                lf = os.path.relpath(os.path.join(root, name), OUT).replace(os.sep, "/")
                if name.endswith((".html", ".htm")):
                    self.rewrite(lf, True)
                    n += 1
                elif name.endswith(".css"):
                    self.rewrite(lf, False)
                    n += 1
        log("rewrote links in", n, "files")

    def report(self):
        lines = ["Static copy of " + ORIGIN, "Made " + time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "",
                 "Pages: " + str(len(self.pages))]
        lines += ["  " + p for p in sorted(self.pages)]
        lines += ["", "Files: " + str(len(self.asset_done))]
        lines += ["", "Not copied (" + str(len(self.failed)) + "):"]
        lines += ["  " + p + "  " + str(why) for p, why in sorted(self.failed, key=lambda x: x[0])]
        lines += ["", "Too big for GitHub (" + str(len(self.skipped_big)) + "):"]
        lines += ["  " + p + "  " + str(n // 1048576) + " MB" for p, n in self.skipped_big]
        with open(os.path.join(OUT, "mirror-report.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    def run(self):
        os.makedirs(OUT, exist_ok=True)
        self.seed()
        self.crawl_pages()
        self.drain_assets()
        self.browser_pass()
        self.drain_assets()
        self.rewrite_all()
        open(os.path.join(OUT, ".nojekyll"), "w").close()
        self.report()
        log("done:", len(self.pages), "pages,", len(self.asset_done), "files,", len(self.failed), "failed")
        if not self.pages:
            sys.exit("No pages downloaded - the site may be blocking GitHub's servers.")


if __name__ == "__main__":
    Mirror().run()
