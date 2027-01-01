"""Build the site: apply the shared layout to every page and regenerate the home
page, topic hubs, guide index, 404, sitemap, robots.txt and llms.txt.

    python scripts/build.py

Page sources live in _guides/, _pages/ and _tools/. Each file has front matter
with a permalink, so the folder it sits in never changes its public URL. The
script also writes a local preview of the published site to _site/.
Safe to run repeatedly. See README.md for how to add a guide.
"""
import hashlib
import html
import json
import math
import re
import shutil
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

import thumbs

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://igamingcryptoinsights.github.io"
NAME = "iGaming &amp; Crypto Insights"
NAME_TXT = "iGaming & Crypto Insights"
REPO = "https://github.com/igamingcryptoinsights/igamingcryptoinsights.github.io"


def asset(path):
    """Asset URL tagged with a hash of the file, so a cached old copy is never
    paired with a new page. Line endings are ignored to keep it stable on Windows."""
    data = (ROOT / path.lstrip("/")).read_bytes().replace(b"\r\n", b"\n")
    return f"{path}?v={hashlib.sha256(data).hexdigest()[:8]}"


def _svg(d):
    return f'<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d}</svg>'


ICO_COIN = _svg('<circle cx="12" cy="12" r="9"/><path d="M9.5 8h4a2 2 0 010 4h-4m0 0h4.5a2 2 0 010 4H9.5M9.5 8v8M11 6.5V8m0 8v1.5"/>')
ICO_GRID = _svg('<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>')
ICO_NEWS = _svg('<path d="M4 5h13v14H6a2 2 0 01-2-2z"/><path d="M17 9h3v8a2 2 0 01-2 2M7.5 9h6M7.5 12.5h6M7.5 16h4"/>')
ICO_TREND = _svg('<path d="M2 18l6-7 5 4 8-10M15.5 5H21v5.5"/>')
ICO_BOOK = _svg('<path d="M4 4.5A2.5 2.5 0 016.5 2H20v17H6.5A2.5 2.5 0 004 21.5z"/><path d="M4 21.5A2.5 2.5 0 016.5 19H20v3H6.5"/>')
ICO_LIST = _svg('<path d="M8 6h13M8 12h13M8 18h13M3.5 6h.01M3.5 12h.01M3.5 18h.01"/>')
ICO_CHECK = _svg('<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>')
ICO_INFO = _svg('<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5h.01"/>')

CATS = {
    "news": {"name": "iGaming news", "short": "News", "page": "news.html", "ico": ICO_NEWS, "pill": "pill-news", "icls": "ico-news", "thumb": "thumb-news"},
    "crypto": {"name": "Crypto payments", "short": "Crypto", "page": "crypto.html", "ico": ICO_COIN, "pill": "pill-crypto", "icls": "ico-crypto", "thumb": "thumb-crypto"},
    "saas": {"name": "iGaming platforms &amp; SaaS", "short": "iGaming SaaS", "page": "igaming-saas.html", "ico": ICO_GRID, "pill": "pill-saas", "icls": "ico-saas", "thumb": "thumb-saas"},
    "industry": {"name": "Betting &amp; industry", "short": "Industry", "page": "industry.html", "ico": ICO_TREND, "pill": "pill-industry", "icls": "ico-industry", "thumb": "thumb-industry"},
}

_DATA = json.loads((ROOT / "_data" / "site.json").read_text(encoding="utf-8"))
RELATED = {x["slug"]: x["related"] for x in _DATA["guides"] + _DATA["tools"]}
NEWS = {x["slug"] for x in _DATA["guides"] if x.get("news")}
UPDATED = {x["slug"]: x["updated"] for x in _DATA["guides"] + _DATA["tools"]}


def _row(x):
    # slug, card title, summary, category, published, thumb label, menu blurb
    return (x["slug"], x["title"], x["summary"], x["category"], x["published"], x["thumb"], x["blurb"])


GUIDES = [_row(x) for x in _DATA["guides"]]
TOOLS = [_row(x) for x in _DATA["tools"]]
ITEMS = GUIDES + TOOLS
EVERGREEN = [x for x in GUIDES if x[3] != "news"]
STORIES = [x for x in GUIDES if x[3] == "news"]
ART = {x["slug"]: x["art"] for x in _DATA["guides"] + _DATA["tools"]}
FOLDERS = {"news": "news", "crypto": "crypto-payments", "saas": "igaming-platforms", "industry": "betting-industry"}
PAGES = {  # non-guide content pages that get the article layout
    "glossary": {"crumb": "Glossary", "toc": False},
    "about": {"crumb": "About", "toc": True},
}

GLOSSARY_KEYS = {
    "news": [("event-contract", "Event contract"), ("ggr", "GGR"), ("ngr", "NGR"), ("cpa", "CPA"), ("revenue-share", "Revenue share"), ("kyc", "KYC"), ("source-of-funds", "Source of funds"), ("stablecoin", "Stablecoin")],
    "crypto": [("confirmation", "Blockchain confirmation"), ("finality", "Finality"), ("cold-wallet", "Cold wallet"), ("hot-wallet", "Hot wallet"), ("multisig", "Multisig"), ("mpc", "MPC"),
               ("stablecoin", "Stablecoin"), ("trc-20", "TRC-20"), ("erc-20", "ERC-20"), ("travel-rule", "Travel rule"),
               ("provably-fair", "Provably fair"), ("kyc", "KYC"), ("blockchain-analytics", "Blockchain analytics"), ("source-of-funds", "Source of funds"), ("mica", "MiCA")],
    "saas": [("aggregator", "Aggregator"), ("pam", "PAM"), ("back-office", "Back office"), ("turnkey", "Turnkey platform"),
             ("white-label", "White label"), ("ggr", "GGR"), ("ngr", "NGR"), ("revenue-share", "Revenue share"), ("cpa", "CPA"), ("negative-carryover", "Negative carryover"), ("wagering-requirement", "Wagering requirement"),
             ("rtp", "RTP"), ("rng", "RNG"), ("rgs", "RGS"), ("seamless-wallet", "Seamless wallet"), ("volatility", "Volatility")],
    "industry": [("accumulator", "Accumulator"), ("event-contract", "Event contract"), ("handle", "Handle"), ("hold", "Hold"), ("overround", "Overround"), ("ggr", "GGR"), ("kyc", "KYC")],
}


OG_DEFAULT = (f'<meta property="og:image" content="{SITE}/assets/img/og/default.png">\n'
              '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">')


def g(slug):
    return next(x for x in ITEMS if x[0] == slug)


def fmt_date(iso):
    y, m, d = iso.split("-")
    months = ["January", "February", "March", "April", "May", "June", "July", "August",
              "September", "October", "November", "December"]
    return f"{int(d)} {months[int(m) - 1]} {y}"


def src_path(slug):
    """Where a page's source file lives in the repository."""
    if slug in ("index", "404"):
        return ROOT / f"{slug}.html"
    if any(x[0] == slug for x in TOOLS):
        return ROOT / "_tools" / f"{slug}.html"
    for x in GUIDES:
        if x[0] == slug:
            return ROOT / "_guides" / FOLDERS[x[3]] / f"{slug}.html"
    return ROOT / "_pages" / f"{slug}.html"


def read_time(slug):
    p = src_path(slug)
    if not p.exists():
        return 5
    text = p.read_text(encoding="utf-8")
    m = re.search(r"<!--prose-->(.*?)<!--/prose-->", text, re.S) or re.search(r"<article>(.*?)</article>", text, re.S)
    words = len(re.sub(r"<[^>]+>", " ", m.group(1) if m else text).split())
    return max(1, math.ceil(words / 220))


# ---------------------------------------------------------------- chrome
CHEV = '<svg class="chev" viewBox="0 0 10 10" aria-hidden="true"><path d="M1 3l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>'
LOGO = ('<svg class="brand-mark" viewBox="0 0 64 64" aria-hidden="true"><rect width="64" height="64" rx="14" fill="#0e9f6e"/>'
        '<path d="M18 44V20h6v24zM30 44V30h6v14zM42 44V24h6v20z" fill="#fff"/><circle cx="45" cy="15" r="5" fill="#f5b70a"/></svg>')


def mega_link(slug, cat):
    s = g(slug)
    return (f'<li><a class="mega-link" href="/{slug}.html"><span class="mega-ico {CATS[cat]["icls"]}">{CATS[cat]["ico"]}</span>'
            f'<div><strong>{s[1]}</strong><span>{s[6]}</span></div></a></li>')


def header(active=""):
    def cur(key):
        return ' aria-current="page"' if key == active else ""
    crypto = "".join(mega_link(s[0], "crypto") for s in [x for x in GUIDES if x[3] == "crypto"][:3])
    saas = "".join(mega_link(s[0], "saas") for s in [x for x in GUIDES if x[3] == "saas"][:3])
    industry = "".join(mega_link(s[0], "industry") for s in [x for x in GUIDES if x[3] == "industry"][:3])
    return f'''<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="topbar"><div class="container">
    <span><span class="badge-18">18+</span>Educational guides for industry professionals. Not gambling, legal or investment advice.</span>
    <span class="tb-right"><a href="/glossary.html">Glossary</a> &nbsp;·&nbsp; <a href="/feed.xml">RSS feed</a> &nbsp;·&nbsp; <a href="{REPO}/issues">Suggest a topic</a></span>
  </div></div>
  <div class="container nav-row">
    <a class="brand" href="/">{LOGO}<span>iGaming <b>&amp;</b> Crypto Insights</span></a>
    <nav class="primary-nav" id="primary-nav" aria-label="Main">
      <ul class="menu">
        <li><a href="/"{cur("home")}>Home</a></li>
        <li><a href="/news.html"{cur("news")}>News</a></li>
        <li class="has-mega">
          <button type="button" aria-expanded="false" aria-controls="mega-guides">Guides {CHEV}</button>
          <div class="mega" id="mega-guides"><div class="container mega-inner">
            <div class="mega-col"><p class="menu-title">Crypto payments</p><ul>{crypto}</ul><a class="mega-all" href="/crypto.html">Crypto payments hub →</a></div>
            <div class="mega-col"><p class="menu-title">iGaming platforms &amp; SaaS</p><ul>{saas}</ul><a class="mega-all" href="/igaming-saas.html">iGaming SaaS hub →</a></div>
            <div class="mega-col"><p class="menu-title">Betting &amp; industry</p><ul>{industry}</ul><a class="mega-all" href="/industry.html">Industry hub →</a></div>
            <div class="mega-col"><p class="menu-title">Reference</p><ul>
              <li><a class="mega-link" href="/glossary.html"><span class="mega-ico ico-ref">{ICO_BOOK}</span><div><strong>iGaming &amp; crypto glossary</strong><span>Plain definitions of the terms in contracts and integrations</span></div></a></li>
              <li><a class="mega-link" href="/provably-fair-verifier.html"><span class="mega-ico ico-ref">{ICO_CHECK}</span><div><strong>Provably fair verifier</strong><span>Check hi-lo and case opening results</span></div></a></li>
              <li><a class="mega-link" href="/guides.html"><span class="mega-ico ico-ref">{ICO_LIST}</span><div><strong>All guides</strong><span>Every guide on the site, grouped by topic</span></div></a></li>
              <li><a class="mega-link" href="/about.html"><span class="mega-ico ico-ref">{ICO_INFO}</span><div><strong>About &amp; editorial approach</strong><span>How the guides are researched and written</span></div></a></li>
            </ul></div>
            <a class="mega-feature" href="/{STORIES[0][0]}.html"><span class="kicker">Latest news</span><strong>{STORIES[0][1]}</strong><span>{STORIES[0][2]}</span></a>
          </div></div>
        </li>
        <li><a href="/crypto.html"{cur("crypto")}>Crypto</a></li>
        <li><a href="/igaming-saas.html"{cur("saas")}>iGaming SaaS</a></li>
        <li><a href="/industry.html"{cur("industry")}>Industry</a></li>
        <li><a href="/about.html"{cur("about")}>About</a></li>
        <li class="mobile-cta"><a href="/guides.html">Browse all guides</a></li>
      </ul>
    </nav>
    <a class="nav-cta desktop-only" href="/guides.html"{cur("guides")}>All guides</a>
    <button class="nav-toggle" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="primary-nav">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
    </button>
  </div>
</header>'''


def footer():
    def links(cat):
        return "".join(f'<li><a href="/{s[0]}.html">{s[1]}</a></li>' for s in [x for x in GUIDES if x[3] == cat][:5])
    return f'''<footer class="site-footer">
  <div class="container footer-top">
    <div class="footer-brand">
      <a class="brand" href="/">{LOGO}<span>iGaming <b>&amp;</b> Crypto Insights</span></a>
      <p>Independent, plain-English guides to iGaming platforms, crypto payments, sports betting and industry news for operators and SaaS teams. No casino reviews, no rankings.</p>
    </div>
    <div><p class="footer-title">News</p><ul>{links("news")}<li><a href="/news.html">All iGaming news →</a></li></ul></div>
    <div><p class="footer-title">Crypto payments</p><ul>{links("crypto")}<li><a href="/crypto.html">All crypto guides →</a></li></ul></div>
    <div><p class="footer-title">iGaming SaaS</p><ul>{links("saas")}<li><a href="/igaming-saas.html">All iGaming SaaS guides →</a></li></ul></div>
    <div><p class="footer-title">Betting &amp; industry</p><ul>{links("industry")}<li><a href="/industry.html">All betting and industry guides →</a></li></ul></div>
    <div><p class="footer-title">Resources</p><ul>
      <li><a href="/guides.html">All guides</a></li>
      <li><a href="/provably-fair-verifier.html">Provably fair verifier</a></li>
      <li><a href="/glossary.html">Glossary</a></li>
      <li><a href="/about.html">About &amp; editorial approach</a></li>
      <li><a href="/feed.xml">RSS feed</a></li>
      <li><a href="{REPO}/issues">Suggest a topic or correction</a></li>
    </ul></div>
  </div>
  <div class="footer-rg"><div class="container">
    <span class="badge-18-lg">18+</span>
    <p>Educational content only, not legal, financial or investment advice. Gambling is restricted or illegal in many places: check the law where you live and operate. If gambling stops being fun, free and confidential help is available from <a href="https://www.gambleaware.org/">GambleAware</a> and <a href="https://www.gamblingtherapy.org/">Gambling Therapy</a>.</p>
  </div></div>
  <div class="footer-bottom"><div class="container">
    <span>© 2026 to 2027 {NAME}. All rights reserved.</span>
    <nav aria-label="Footer"><a href="/about.html">About</a><a href="/glossary.html">Glossary</a><a href="/guides.html">All guides</a><a href="/sitemap.xml">Sitemap</a></nav>
  </div></div>
</footer>
<script src="{asset("/assets/js/site.js")}" defer></script>'''


def faq_ld(prose):
    m = re.search(r'<section class="faq">(.*?)</section>', prose or "", re.S)
    if not m:
        return ""
    qa = re.findall(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>", m.group(1), re.S)
    ents = ",".join(
        f'{{"@type":"Question","name":{json_str(re.sub(r"<[^>]+>", "", q))},"acceptedAnswer":{{"@type":"Answer","text":{json_str(re.sub(r"<[^>]+>", "", a))}}}}}'
        for q, a in qa)
    return f'\n<script type="application/ld+json" data-gen="faq">{{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{ents}]}}</script>'


ROBOTS = '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">\n'


def head(custom, breadcrumb=None, prose=None):
    bc = faq_ld(prose)
    if breadcrumb:
        items = ",".join(
            f'{{"@type":"ListItem","position":{i + 1},"name":{json_str(n)},"item":"{SITE}{u}"}}'
            for i, (n, u) in enumerate(breadcrumb))
        bc += f'\n<script type="application/ld+json" data-gen="breadcrumb">{{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{items}]}}</script>'
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b1220">
<meta name="google-site-verification" content="XtDfPVoqamtLizllmKS9AjjZ2Bo2gI86KVIZeBtXQ_c">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{asset("/assets/css/site.css")}">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">
{"" if "noindex" in custom else ROBOTS}<!--head-->
{custom.strip()}
<!--/head-->{bc}
</head>
<body>'''


def json_str(s):
    return '"' + html.unescape(s).replace('"', '\\"') + '"'


def crumbs_html(trail):
    lis = []
    for i, (n, u) in enumerate(trail):
        lis.append(f'<li><a href="{u}">{n}</a></li>' if i < len(trail) - 1 else f'<li aria-current="page">{n}</li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(lis)}</ol></nav>'


def thumb(slug, cls="card-thumb", eager=False):
    """Decorative illustration: the title next to it carries the meaning."""
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return f'<img class="{cls}" src="/assets/img/thumb/{slug}.svg" alt="" width="640" height="320" {load}>'


def lead_news(stories):
    """One large story with the others beside it."""
    a, rest = stories[0], stories[1:5]
    side = "".join(
        f'''<article class="news-row">{thumb(s[0], "row-thumb")}<div><h3><a href="/{s[0]}.html">{s[1]}</a></h3>
        <p class="when"><time datetime="{s[4]}">{fmt_date(s[4])}</time> · {read_time(s[0])} min read</p></div></article>''' for s in rest)
    return f'''<div class="news-lead"><article class="card lead-card">{thumb(a[0], eager=True)}
      <a class="pill pill-news" href="/news.html">News</a><h3><a href="/{a[0]}.html">{a[1]}</a></h3><p>{a[2]}</p>
      <div class="card-foot"><span>{fmt_date(a[4])}</span><span>{read_time(a[0])} min read</span></div></article>
    <div class="news-side">{side}</div></div>'''


def card(slug):
    s = g(slug)
    c = CATS[s[3]]
    return f'''<article class="card">
      {thumb(slug)}
      <a class="pill {c["pill"]}" href="/{c["page"]}">{c["short"]}</a>
      <h3><a href="/{slug}.html">{s[1]}</a></h3>
      <p>{s[2]}</p>
      <div class="card-foot"><span>{fmt_date(s[4])}</span><span>{read_time(slug)} min read</span></div>
    </article>'''


def write(name, text):
    if name.endswith(".html"):
        path = src_path(name[:-5])
        url = "/" if name == "index.html" else f"/{name}"
        text = f"---\nlayout: null\npermalink: {url}\n---\n{text}"
    else:
        path = ROOT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print("wrote", path.relative_to(ROOT).as_posix())


# ---------------------------------------------------------------- content pages
def extract(text):
    """Return (head_custom, lede, prose) from a page in old or new format."""
    m = re.search(r"<!--head-->(.*?)<!--/head-->", text, re.S)
    if m:
        head_custom = m.group(1)
    else:
        inner = re.search(r"<head>(.*?)</head>", text, re.S).group(1)
        keep = [ln for ln in inner.splitlines()
                if not re.search(r'charset=|name="viewport"|rel="stylesheet"|rel="icon"|theme-color', ln)]
        head_custom = "\n".join(keep)
    m = re.search(r"<!--prose-->(.*?)<!--/prose-->", text, re.S)
    if m:
        lede = re.search(r"<!--lede-->(.*?)<!--/lede-->", text, re.S).group(1).strip()
        return head_custom, lede, m.group(1)
    body = re.search(r"<article>(.*?)</article>", text, re.S) or re.search(r'<main class="wrap">(.*?)</main>', text, re.S)
    body = body.group(1)
    body = re.sub(r"\s*<h1>.*?</h1>", "", body, count=1, flags=re.S)
    body = re.sub(r'\s*<p class="meta">.*?</p>', "", body, count=1, flags=re.S)
    lm = re.search(r'\s*<p class="lede">(.*?)</p>', body, re.S)
    lede = lm.group(1).strip() if lm else ""
    if lm:
        body = body.replace(lm.group(0), "", 1)
    return head_custom, lede, body


def slugify(t):
    t = html.unescape(re.sub(r"<[^>]+>", "", t)).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def add_ids(prose):
    toc = []

    def rep(m):
        attrs, inner = m.group(1), m.group(2)
        idm = re.search(r'id="([^"]+)"', attrs)
        hid = idm.group(1) if idm else slugify(inner)
        if "related" not in hid:
            toc.append((hid, re.sub(r"<[^>]+>", "", inner)))
        return f'<h2 id="{hid}">{inner}</h2>' if not idm else m.group(0)
    prose = re.sub(r"<h2([^>]*)>(.*?)</h2>", rep, prose, flags=re.S)
    return prose, toc


def get_h1(text):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.S)
    return m.group(1).strip()


def ensure_og(head_custom):
    desc = re.search(r'<meta name="description" content="([^"]*)"', head_custom)
    if desc and 'og:description' not in head_custom:
        head_custom = head_custom.replace(
            '<meta property="og:url"', f'<meta property="og:description" content="{desc.group(1)}">\n<meta property="og:url"', 1)
    if 'og:site_name' not in head_custom and 'og:type' in head_custom:
        head_custom = head_custom.replace('<meta property="og:type"', f'<meta property="og:site_name" content="{NAME}">\n<meta property="og:type"', 1)
    if 'twitter:card' not in head_custom and 'og:title' in head_custom:
        head_custom += '\n<meta name="twitter:card" content="summary">'
    return head_custom


def page_schema(slug, h1, head_custom):
    """Article, tool or about-page JSON-LD, linked to the site's organisation."""
    url = f"{SITE}/{slug}.html"
    desc = html.unescape(re.search(r'name="description" content="([^"]*)"', head_custom).group(1))
    org = {"@type": "Organization", "@id": f"{SITE}/#org", "name": NAME_TXT, "url": f"{SITE}/",
           "logo": {"@type": "ImageObject", "url": f"{SITE}/assets/img/logo.png", "width": 512, "height": 512}}
    base = {"@context": "https://schema.org", "url": url, "description": desc, "inLanguage": "en",
            "isPartOf": {"@id": f"{SITE}/#website"}, "publisher": org}
    title = html.unescape(re.sub(r"<[^>]+>", "", h1))
    if any(x[0] == slug for x in TOOLS):
        data = {**base, "@type": "WebApplication", "name": title, "applicationCategory": "UtilitiesApplication",
                "operatingSystem": "Any", "browserRequirements": "Requires JavaScript", "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "image": f"{SITE}/assets/img/og/{slug}.png", "datePublished": g(slug)[4], "dateModified": UPDATED[slug]}
    elif any(x[0] == slug for x in GUIDES):
        data = {**base, "@type": "NewsArticle" if slug in NEWS else "Article", "headline": title,
                "image": {"@type": "ImageObject", "url": f"{SITE}/assets/img/og/{slug}.png", "width": 1200, "height": 630},
                "datePublished": g(slug)[4], "dateModified": UPDATED[slug],
                "author": {"@type": "Organization", "@id": f"{SITE}/#org", "name": NAME_TXT, "url": f"{SITE}/about.html"},
                "mainEntityOfPage": url, "articleSection": html.unescape(CATS[g(slug)[3]]["name"])}
    elif slug == "about":
        data = {**base, "@type": "AboutPage", "name": title, "mainEntity": {"@id": f"{SITE}/#org"}}
    else:
        text = src_path("glossary").read_text(encoding="utf-8")
        plain = lambda t: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", t))).strip()
        data = {**base, "@type": "DefinedTermSet", "name": title, "hasDefinedTerm": [
            {"@type": "DefinedTerm", "name": plain(n), "description": plain(d), "url": f"{url}#{i}"}
            for i, n, d in re.findall(r'<dt id="([^"]+)">(.*?)</dt>\s*<dd>(.*?)</dd>', text, re.S)]}
    return f'<script type="application/ld+json" data-gen="page">{json.dumps(data, ensure_ascii=False)}</script>'


def social(custom, slug):
    """Add the share image tags once."""
    if "og:image" not in custom:
        custom = custom.rstrip() + (f'\n<meta property="og:image" content="{SITE}/assets/img/og/{slug}.png">'
                                    '\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">')
    return custom.replace('name="twitter:card" content="summary"', 'name="twitter:card" content="summary_large_image"')


def build_content_page(slug):
    path = src_path(slug)
    text = path.read_text(encoding="utf-8")
    h1 = get_h1(text)
    head_custom, lede, prose = extract(text)
    head_custom = re.sub(r'\s*<script type="application/ld\+json".*?</script>', "", head_custom, flags=re.S)
    if "og:type" not in head_custom:
        head_custom = head_custom.rstrip() + (f'\n<meta property="og:type" content="website">\n<meta property="og:title" content="{h1}">'
                                              f'\n<meta property="og:url" content="{SITE}/{slug}.html">')
    head_custom = social(ensure_og(head_custom), slug if any(x[0] == slug for x in ITEMS) else "default")
    head_custom += "\n" + page_schema(slug, h1, head_custom)
    prose, toc = add_ids(prose)
    is_guide = any(s[0] == slug for s in ITEMS)
    if is_guide:
        s = g(slug)
        c = CATS[s[3]]
        trail = [("Home", "/"), (c["short"], f"/{c['page']}"), (s[1], f"/{slug}.html")]
        active = s[3]
        u = UPDATED[slug]
        updated = f'<span>Updated <time datetime="{u}">{fmt_date(u)}</time></span>' if u != s[4] else ""
        meta = (f'<a class="pill {c["pill"]}" href="/{c["page"]}">{c["short"]}</a>'
                f'<span>Published <time datetime="{s[4]}">{fmt_date(s[4])}</time></span>{updated}<span>{read_time(slug)} min read</span><span>By the <a href="/about.html">{NAME} editorial team</a></span>')
        show_toc = True
    else:
        cfg = PAGES[slug]
        trail = [("Home", "/"), (cfg["crumb"], f"/{slug}.html")]
        active = slug
        meta = ""
        show_toc = cfg["toc"]

    if show_toc and toc:
        items = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in toc)
        aside = f'<aside class="toc"><div class="toc-box"><h2>On this page</h2><ol>{items}</ol></div>'
    else:
        others = "".join(f'<li><a href="/{s[0]}.html">{s[1]}</a></li>' for s in GUIDES)
        aside = f'<aside class="toc"><div class="toc-box"><h2>Guides</h2><ol>{others}</ol></div>'
    aside += ('<div class="toc-side"><strong>New to the jargon?</strong>Every term used on this site is defined in the '
              '<a href="/glossary.html">glossary →</a></div></aside>') if slug != "glossary" else (
              '<div class="toc-side"><strong>Want the full picture?</strong>Browse <a href="/guides.html">all guides →</a></div></aside>')

    related = ""
    if is_guide:
        picks = RELATED[slug]
        related = f'''
<section class="related"><div class="container">
  <div class="section-head"><div><span class="eyebrow">Keep reading</span><h2>{"Related news and guides" if slug in NEWS else "Related guides"}</h2></div><a class="more" href="/{"news" if slug in NEWS else "guides"}.html">{"All news" if slug in NEWS else "All guides"} →</a></div>
  <div class="grid grid-3">{"".join(card(p) for p in picks)}</div>
</div></section>'''

    lede_html = f'<p class="lede"><!--lede-->{lede}<!--/lede--></p>' if lede else '<!--lede--><!--/lede-->'
    meta_html = f'<div class="meta">{meta}</div>' if meta else ""
    out = f'''{head(head_custom, trail, prose)}
{header(active)}
<div class="progress" aria-hidden="true"><span></span></div>
<main id="main">
<div class="page-head{" has-art" if is_guide else ""}"><div class="container">
  <div>{crumbs_html(trail)}
  <h1>{h1}</h1>
  {lede_html}
  {meta_html}</div>
  {thumb(slug, "head-art", eager=True) if is_guide else ""}
</div></div>
<div class="article-layout{" tool-layout" if any(x[0] == slug for x in TOOLS) else ""}">
<article class="prose"><!--prose-->{prose}<!--/prose--></article>
{aside}
</div>{related}
</main>
{footer()}
</body>
</html>
'''
    write(f"{slug}.html", out)


# ---------------------------------------------------------------- generated pages
def key_terms(cat):
    return "".join(f'<a class="pill pill-ref" href="/glossary.html#{k}">{n}</a> ' for k, n in GLOSSARY_KEYS[cat])


def tool_band():
    return ('<div class="cta-band"><div><h2>Check a provably fair result</h2><p>Paste a revealed server seed, your client seed and the nonce '
            'to replay hi-lo cards or a case opening. It runs in your browser.</p></div>'
            '<a class="btn btn-primary" href="/provably-fair-verifier.html">Open the verifier →</a></div>')


def build_home():
    n_terms = len(re.findall(r"<dt ", src_path("glossary").read_text(encoding="utf-8")))
    panel = "".join(f'<a href="/{s[0]}.html">{s[1]}<small>{read_time(s[0])} min</small></a>' for s in EVERGREEN[:5])
    custom = f'''<title>{NAME}: News and Guides for Operators</title>
<meta name="description" content="iGaming news with sources, plus plain-English guides to casino platforms, crypto payments, sports betting, licences and the metrics behind operator deals.">
<link rel="canonical" href="{SITE}/">
<meta property="og:site_name" content="{NAME}">
<meta property="og:type" content="website">
<meta property="og:title" content="{NAME}">
<meta property="og:description" content="Plain-English guides on iGaming platforms, crypto payments and iGaming SaaS.">
<meta property="og:url" content="{SITE}/">
<meta name="twitter:card" content="summary_large_image">
{OG_DEFAULT}
<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@graph": [
    {{"@type": "WebSite", "@id": "{SITE}/#website", "name": "{NAME_TXT}", "url": "{SITE}/", "inLanguage": "en",
      "description": "Plain-English guides on iGaming platforms, crypto payments, provably fair games and iGaming SaaS metrics.",
      "publisher": {{"@id": "{SITE}/#org"}}}},
    {{"@type": "Organization", "@id": "{SITE}/#org", "name": "{NAME_TXT}", "url": "{SITE}/", "logo": "{SITE}/assets/img/logo.png", "sameAs": ["{REPO}"]}}
  ]
}}
</script>'''
    az = "".join(f'<a href="/glossary.html#{k}">{L}</a>' for L, k in [
        ("A", "accumulator"), ("B", "back-office"), ("C", "cold-wallet"), ("E", "erc-20"), ("F", "finality"), ("G", "ggr"), ("H", "handle"),
        ("K", "kyc"), ("M", "mica"), ("N", "negative-carryover"), ("O", "overround"), ("P", "pam"), ("R", "revenue-share"), ("S", "stablecoin"), ("T", "travel-rule"),
        ("V", "volatility"), ("W", "wagering-requirement")])
    out = f'''{head(custom)}
{header("home")}
<main id="main">
<section class="hero"><div class="container">
  <div>
    <span class="eyebrow">Independent guides for operators &amp; SaaS teams</span>
    <h1>Understand the business of <em>iGaming and crypto</em></h1>
    <p class="lede">How online casinos, sportsbooks and crypto payment systems fit together, explained for operators, product managers and the SaaS teams that build for them. Read the news with its sources, or start with a guide to how it all works.</p>
    <div class="btn-row"><a class="btn btn-primary" href="/news.html">Read the latest news →</a><a class="btn btn-ghost" href="/guides.html">Browse all guides</a></div>
  </div>
  <div class="hero-panel"><h2>Recent guides</h2>{panel}</div>
</div></section>

<div class="container">
  <div class="stats">
    <div class="stat"><strong>{len(EVERGREEN)}</strong><span>practical guides</span></div>
    <div class="stat"><strong>{n_terms}</strong><span>glossary terms defined</span></div>
    <div class="stat"><strong>{len(STORIES)}</strong><span>news articles</span></div>
    <div class="stat"><strong>0</strong><span>casino rankings or paid reviews</span></div>
  </div>
</div>

<section class="section news-section"><div class="container">
  <div class="section-head"><div><span class="eyebrow">{fmt_date(STORIES[0][4])}</span><h2>Latest iGaming news</h2><p>One story per page, with the original sources listed at the end.</p></div><a class="more" href="/news.html">All news →</a></div>
  {lead_news(STORIES)}
</div></section>

<section class="section section-alt"><div class="container">
  <div class="section-head"><div><span class="eyebrow">Explore by topic</span><h2>Pick where you want to start</h2><p>Guides are grouped into topic hubs, each with its own key terms and reading order.</p></div></div>
  <div class="grid grid-2">
    <article class="card topic-card"><span class="mega-ico ico-crypto">{ICO_COIN}</span><h3><a href="/crypto.html">Crypto payments</a></h3><p>Deposits, withdrawals, stablecoins, networks and verifiable game results.</p>
      <ul>{"".join(f'<li><a href="/{s[0]}.html">{s[1]}</a></li>' for s in GUIDES if s[3] == "crypto")}</ul></article>
    <article class="card topic-card"><span class="mega-ico ico-saas">{ICO_GRID}</span><h3><a href="/igaming-saas.html">iGaming platforms &amp; SaaS</a></h3><p>Platform models, supplier deals and the revenue metrics they are priced on.</p>
      <ul>{"".join(f'<li><a href="/{s[0]}.html">{s[1]}</a></li>' for s in GUIDES if s[3] == "saas")}</ul></article>
    <article class="card topic-card"><span class="mega-ico ico-industry">{ICO_TREND}</span><h3><a href="/industry.html">Betting &amp; industry</a></h3><p>How sports betting works, the rules changing in 2027 and the events calendar.</p>
      <ul>{"".join(f'<li><a href="/{s[0]}.html">{s[1]}</a></li>' for s in GUIDES if s[3] == "industry")}</ul></article>
    <article class="card topic-card"><span class="mega-ico ico-ref">{ICO_BOOK}</span><h3><a href="/glossary.html">Glossary</a></h3><p>{n_terms} short definitions of the terms you meet in contracts, licence applications and payment integrations.</p>
      <ul><li>Aggregator, PAM, back office</li><li>GGR, NGR, RTP, revenue share</li><li>Stablecoin, TRC-20, travel rule</li></ul></article>
  </div>
</div></section>

<section class="section"><div class="container">
  <div class="section-head"><div><span class="eyebrow">Guides</span><h2>Latest guides</h2></div><a class="more" href="/guides.html">View all →</a></div>
  <div class="grid grid-4">{"".join(card(s[0]) for s in EVERGREEN[:8])}</div>
</div></section>

<section class="section"><div class="container">{tool_band()}</div></section>

<section class="section principles"><div class="container">
  <div class="section-head"><div><span class="eyebrow">Editorial approach</span><h2>How the guides are written</h2><p>Read the full approach on the <a href="/about.html">about page</a>.</p></div></div>
  <div class="grid grid-3">
    <div class="card"><span class="num">01</span><h3>Mechanics before opinions</h3><p>Each guide explains how a system works and the trade-offs involved, so it stays useful for longer. News has its own section, with dates and sources.</p></div>
    <div class="card"><span class="num">02</span><h3>Opinions are labelled</h3><p>Where a point is our interpretation rather than an established fact, it is marked "Our reading" so you can weigh it yourself.</p></div>
    <div class="card"><span class="num">03</span><h3>No rankings, no advice</h3><p>We do not review or rank casinos and do not give legal, tax or investment advice. Worked figures are illustrative.</p></div>
  </div>
</div></section>

<section class="section section-alt"><div class="container">
  <div class="section-head"><div><span class="eyebrow">Reference</span><h2>Jump into the glossary</h2><p>Every entry has its own link, so you can send a colleague straight to the definition they need.</p></div><a class="more" href="/glossary.html">Full glossary →</a></div>
  <div class="az">{az}</div>
</div></section>

<section class="section"><div class="container">
  <div class="cta-band"><div><h2>Missing a topic?</h2><p>Spotted an error, or want a subject covered? Open an issue on the site's GitHub repository and it will be considered for the next guide.</p></div>
  <a class="btn btn-primary" href="{REPO}/issues">Suggest a topic →</a></div>
</div></section>
</main>
{footer()}
</body>
</html>
'''
    write("index.html", out)


HUBS = {
    "news": {
        "title": "iGaming News: Regulation, Deals, Betting and Crypto",
        "h1": "iGaming news",
        "desc": "iGaming news in plain English: gambling regulation, company deals, sports betting, prediction markets and crypto, one story per page with sources.",
        "lede": "New laws, court rulings and takeovers change what operators and suppliers can do. Each story here covers one event: what happened, who it affects and what comes next, with links to the original sources.",
        "body": [
            ("How we report the news", "We start from the original document where we can read it, such as a law, a court announcement or a company notice, and use trade press for the rest. Every story lists its sources and the day we checked them. Where sources disagree, we say so. Points that are our own view are marked \"Our reading\"."),
            ("Background reading", "News makes more sense with the basics in place. Read <a href=\"/prediction-markets-vs-sports-betting.html\">how prediction markets differ from sports betting</a>, the <a href=\"/gambling-law-changes-2027.html\">gambling law changes due in 2027</a> and our <a href=\"/igaming-licences-compared.html\">comparison of iGaming licences</a>."),
        ],
    },
    "crypto": {
        "title": "Crypto Payments for iGaming: Guides for Operators",
        "h1": "Crypto payments for iGaming",
        "desc": "Guides to crypto deposits, withdrawals, stablecoins, blockchain networks and provably fair games for online casino and sportsbook operators.",
        "lede": "Crypto changes how money moves through an online casino or sportsbook. Deposits settle on public blockchains, balances can sit in stablecoins, and some games let players check each result themselves. These guides cover the mechanics and the trade-offs behind each choice.",
        "body": [
            ("What this hub covers", "The guides here follow a player's money and a game's result from end to end. The payments guide walks through the cashier: how deposit addresses are issued, how many confirmations to wait for, when to convert to fiat, and how hot and cold wallets split the job of paying out. The <a href=\"/usdt-vs-usdc-for-igaming.html\">USDT vs USDC guide</a> helps you choose stablecoins and networks, and the <a href=\"/crypto-casino-kyc-aml.html\">KYC and AML guide</a> covers player checks and deposit screening. The provably fair guide explains how seed pairs and hashes let a player check that a result was fixed before the bet, and where that guarantee stops. Two newer guides go deeper on the cashier: <a href=\"/blockchain-confirmations-casino-deposits.html\">how many confirmations a deposit needs</a> and <a href=\"/hot-wallet-vs-cold-wallet-crypto-casino.html\">how to split funds between hot and cold wallets</a>."),
            ("Where to start", "If you are deciding whether to add crypto to a cashier, start with <a href=\"/crypto-payments-for-igaming.html\">how crypto payments work for iGaming operators</a>, because custody and network choices shape every later decision. If you already run crypto balances and want to offer verifiable games, go to <a href=\"/provably-fair-explained.html\">provably fair games, explained</a>."),
            ("Compliance still applies", "Accepting crypto does not remove know-your-customer or anti-money-laundering duties, and some licensing authorities do not allow it at all. Treat these guides as background for a conversation with your licensing authority and legal adviser, not as a substitute for one."),
        ],
    },
    "saas": {
        "title": "iGaming Platform and SaaS Guides for Operators",
        "h1": "iGaming platforms &amp; SaaS",
        "desc": "Guides to iGaming platforms, licences, game aggregators, PAM systems, bonuses and affiliate deals, plus the GGR and NGR metrics behind supplier fees.",
        "lede": "Most online casinos and sportsbooks run on software they license rather than build. These guides explain the platform models on offer, what each one leaves you responsible for, and the revenue metrics that every supplier deal is priced on.",
        "body": [
            ("What this hub covers", "Two questions come up in almost every platform conversation: who holds the licence and controls the product, and what the supplier takes in return. The platform models guide compares white label, turnkey and self-build on licence, control, speed and cost. The <a href=\"/igaming-licences-compared.html\">licence comparison</a> sets Curaçao, Malta, the Isle of Man and Anjouan side by side, and <a href=\"/casino-game-aggregators-explained.html\">casino game aggregators explained</a> shows how games reach your lobby. The metrics guide explains GGR, NGR, hold, RTP and the player numbers that revenue share terms, affiliate deals and investor reports are calculated from. For day-to-day operations, read <a href=\"/player-account-management-pam-igaming.html\">what a PAM does</a>, <a href=\"/casino-wagering-requirements-explained.html\">what a bonus really costs</a> and <a href=\"/igaming-affiliate-commission-models.html\">how affiliate deals compare</a>."),
            ("Where to start", "If you are choosing how to launch, read <a href=\"/igaming-platform-models.html\">turnkey, white label or self-build?</a> first. If you are comparing supplier proposals, read <a href=\"/igaming-metrics-ggr-ngr.html\">GGR, NGR and the metrics behind iGaming deals</a> before you compare percentages, because a share of GGR and a share of NGR can be very different amounts of money."),
            ("Reading supplier terms", "Percentages in a proposal only mean something once you know the base they apply to, which deductions come off first, and whether minimum fees apply in quiet months. The glossary entries below are a quick way to check terms as you read a contract."),
        ],
    },
    "industry": {
        "title": "Sports Betting and iGaming Industry Guides",
        "h1": "Betting &amp; industry guides",
        "desc": "Guides to sports betting, odds and prediction markets, plus the gambling law changes due in 2027 and the iGaming industry events calendar.",
        "lede": "Sports betting, new laws and big deals shape what operators and suppliers do next. This hub explains how betting works and lists the dates that affect the industry. For daily stories, go to our <a href=\"/news.html\">news page</a>.",
        "body": [
            ("What this hub covers", "Two kinds of page sit here. The guides explain how things work: <a href=\"/how-bookmakers-set-odds.html\">how bookmakers set odds</a>, the <a href=\"/types-of-sports-bets.html\">main types of sports bets</a> and <a href=\"/prediction-markets-vs-sports-betting.html\">how prediction markets differ from sportsbooks</a>. The dated pages cover <a href=\"/gambling-law-changes-2027.html\">gambling law changes</a> and <a href=\"/igaming-events-2027.html\">industry events</a>."),
            ("Where to start", "If you are new to betting, read the odds guide first, because margin and hold come up in every other page. If you work in compliance or strategy, start with the law changes for 2027 and use the <a href=\"/igaming-licences-compared.html\">licence comparison</a> alongside it."),
        ],
    },
}


def build_hub(cat):
    h = HUBS[cat]
    c = CATS[cat]
    url = f"{SITE}/{c['page']}"
    trail = [("Home", "/"), (c["short"], f"/{c['page']}")]
    items = ",".join(f'{{"@type":"ListItem","position":{i + 1},"url":"{SITE}/{s[0]}.html","name":{json_str(s[1])}}}'
                     for i, s in enumerate([x for x in GUIDES if x[3] == cat]))
    custom = f'''<title>{h["title"]}</title>
<meta name="description" content="{h["desc"]}">
<link rel="canonical" href="{url}">
<meta property="og:site_name" content="{NAME}">
<meta property="og:type" content="website">
<meta property="og:title" content="{h["title"]}">
<meta property="og:description" content="{h["desc"]}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary_large_image">
{OG_DEFAULT}
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"CollectionPage","name":{json_str(h["h1"])},"url":"{url}","description":{json_str(h["desc"])},"mainEntity":{{"@type":"ItemList","itemListElement":[{items}]}}}}</script>'''
    body = "".join(f"<h2>{t}</h2><p>{p}</p>" for t, p in h["body"])
    if cat == "news":
        listing = ""
        for i, day in enumerate(sorted({s[4] for s in STORIES}, reverse=True)):
            stories = [s for s in STORIES if s[4] == day]
            listing += (f'<div class="section-head{" day-head" if i else ""}"><div><span class="eyebrow">{"Latest" if not i else "Earlier"}</span>'
                        f'<h2><time datetime="{day}">{fmt_date(day)}</time></h2></div></div>')
            listing += lead_news(stories) if len(stories) >= 4 else ""
            rest = stories[5:] if len(stories) >= 4 else stories
            listing += f'<div class="grid grid-3">{"".join(card(s[0]) for s in rest)}</div>' if rest else ""
    else:
        listing = (f'<div class="section-head"><div><span class="eyebrow">Guides in this hub</span><h2>{c["name"]} guides</h2></div></div>'
                   f'<div class="grid grid-3">{"".join(card(s[0]) for s in GUIDES if s[3] == cat)}</div>')
    other = {"news": "industry", "crypto": "saas", "saas": "industry", "industry": "saas"}[cat]
    oc = CATS[other]
    out = f'''{head(custom, trail)}
{header(cat)}
<main id="main">
<div class="page-head"><div class="container">
  {crumbs_html(trail)}
  <h1>{h["h1"]}</h1>
  <p class="lede">{h["lede"]}</p>
</div></div>
<section class="section"><div class="container">
  {listing}
  {'<div style="margin-top:40px">' + tool_band() + "</div>" if cat == "crypto" else ""}
</div></section>
<section class="section section-alt"><div class="wrap prose">{body}</div></section>
<section class="section"><div class="container">
  <div class="section-head"><div><span class="eyebrow">Key terms</span><h2>Terms used in this hub</h2><p>Each links to its definition in the glossary.</p></div></div>
  <p>{key_terms(cat)}</p>
  <div class="cta-band" style="margin-top:40px"><div><h2>Also read: {oc["name"]}</h2><p>{HUBS[other]["lede"].split(". ")[0].split(":")[0]}.</p></div><a class="btn btn-primary" href="/{oc["page"]}">Go to the hub →</a></div>
</div></section>
</main>
{footer()}
</body>
</html>
'''
    write(c["page"], out)


def build_guides():
    trail = [("Home", "/"), ("All guides", "/guides.html")]
    items = [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}/{x[0]}.html", "name": html.unescape(x[1])} for i, x in enumerate(ITEMS)]
    collection = '<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "CollectionPage", "name": "All iGaming guides and news", "url": f"{SITE}/guides.html",
        "isPartOf": {"@id": f"{SITE}/#website"}, "mainEntity": {"@type": "ItemList", "itemListElement": items}}) + "</script>"
    custom = f'''<title>All iGaming Guides and News | {NAME}</title>
<meta name="description" content="Every article on {NAME} by topic: news, sports betting, crypto payments, platform models, licences and metrics.">
<link rel="canonical" href="{SITE}/guides.html">
<meta property="og:site_name" content="{NAME}">
<meta property="og:type" content="website">
<meta property="og:title" content="All guides | {NAME}">
<meta property="og:description" content="Every guide and tool on the site, grouped by topic.">
<meta property="og:url" content="{SITE}/guides.html">
<meta name="twitter:card" content="summary_large_image">
{OG_DEFAULT}
{collection}'''
    sections = ""
    for i, (cat, c) in enumerate(CATS.items()):
        sections += f'''<section class="section{" section-alt" if i % 2 else ""}"><div class="container">
  <div class="section-head"><div><span class="eyebrow">{c["short"]}</span><h2>{c["name"]}</h2></div><a class="more" href="/{c["page"]}">Topic hub →</a></div>
  <div class="grid {"grid-2" if sum(x[3] == cat for x in GUIDES) <= 2 else "grid-3"}">{"".join(card(s[0]) for s in GUIDES if s[3] == cat)}</div>
</div></section>'''
    out = f'''{head(custom, trail)}
{header("guides")}
<main id="main">
<div class="page-head"><div class="container">
  {crumbs_html(trail)}
  <h1>All iGaming guides and news</h1>
  <p class="lede">Every guide and news story on the site, grouped by topic. New here? Start with the metrics guide, then read the platform and payments guides in whichever order fits your work.</p>
</div></div>
{sections}
<section class="section"><div class="container">{tool_band()}</div></section>
<section class="section section-alt"><div class="container">
  <div class="cta-band"><div><h2>Need a definition?</h2><p>The glossary covers the terms used across every guide, from aggregator to white label.</p></div><a class="btn btn-primary" href="/glossary.html">Open the glossary →</a></div>
</div></section>
</main>
{footer()}
</body>
</html>
'''
    write("guides.html", out)


def build_404():
    custom = f'<title>Page not found | {NAME}</title>\n<meta name="robots" content="noindex">'
    out = f'''{head(custom)}
{header()}
<main id="main" class="notfound">
  <div class="code">404</div>
  <h1>Page not found</h1>
  <p>That page does not exist or has moved. Try one of these instead:</p>
  <div class="btn-row" style="justify-content:center;margin-top:20px"><a class="btn btn-primary" href="/">Home</a><a class="btn btn-primary" href="/guides.html">All guides</a><a class="btn btn-primary" href="/glossary.html">Glossary</a></div>
</main>
{footer()}
</body>
</html>
'''
    write("404.html", out)


def page_images(slug):
    """Charts and diagrams used in a page's text, plus its share image."""
    found = re.findall(r'<img src="(/assets/img/[^"]+)"', src_path(slug).read_text(encoding="utf-8").split("<!--prose-->")[1].split("<!--/prose-->")[0])
    return [f"/assets/img/og/{slug}.png", *found]


def build_sitemap():
    newest = lambda cat: max(UPDATED[x[0]] for x in GUIDES if x[3] == cat)
    latest = max(UPDATED.values())
    urls = [("", latest, []), ("news.html", newest("news"), []), ("guides.html", latest, [])]
    urls += [(CATS[c]["page"], newest(c), []) for c in CATS if c != "news"]
    urls += [(f"{x[0]}.html", UPDATED[x[0]], page_images(x[0])) for x in ITEMS]
    urls += [(f"{k}.html", v, []) for k, v in _DATA["pages"].items()]
    body = "\n".join(f"  <url>\n    <loc>{SITE}/{u}</loc>\n    <lastmod>{d}</lastmod>\n"
                     + "".join(f"    <image:image><image:loc>{SITE}{i}</image:loc></image:image>\n" for i in imgs) + "  </url>" for u, d, imgs in urls)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          f'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n{body}\n</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")


def build_feed():
    """RSS feed of the 20 newest articles."""
    when = lambda iso: format_datetime(datetime.fromisoformat(iso).replace(tzinfo=timezone.utc))
    esc = lambda s: html.escape(html.unescape(s), quote=False)
    newest = sorted(GUIDES, key=lambda x: x[4], reverse=True)[:20]
    items = "\n".join(f"  <item>\n    <title>{esc(x[1])}</title>\n    <link>{SITE}/{x[0]}.html</link>\n    <guid isPermaLink=\"true\">{SITE}/{x[0]}.html</guid>\n"
                      f"    <pubDate>{when(x[4])}</pubDate>\n    <category>{esc(CATS[x[3]]['name'])}</category>\n    <description>{esc(x[2])}</description>\n  </item>" for x in newest)
    write("feed.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n  <title>{esc(NAME)}</title>\n'
          f'  <link>{SITE}/</link>\n  <description>iGaming news and plain-English guides for operators and SaaS teams.</description>\n  <language>en</language>\n'
          f'  <lastBuildDate>{when(max(UPDATED.values()))}</lastBuildDate>\n  <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>\n{items}\n</channel>\n</rss>\n')


def build_llms():
    """Plain-text index of the site for AI assistants (llmstxt.org format)."""
    out = [f"# {NAME_TXT}", "", "> Plain-English guides to iGaming platforms, crypto payments, sports betting and industry news for operators and SaaS teams. "
           "No casino reviews or rankings. Educational content only.", ""]
    for cat, c in CATS.items():
        out += [f"## {html.unescape(c['name'])}", ""]
        out += [f"- [{x[1]}]({SITE}/{x[0]}.html): {x[2]}" for x in GUIDES if x[3] == cat] + [""]
    out += ["## Tools and reference", ""] + [f"- [{x[1]}]({SITE}/{x[0]}.html): {x[2]}" for x in TOOLS]
    out += [f"- [Glossary]({SITE}/glossary.html): Definitions of iGaming and crypto payment terms.",
            f"- [About]({SITE}/about.html): How the guides are written and how to report an error.", ""]
    write("llms.txt", "\n".join(out))


def build_preview():
    """Copy every page to its permalink in _site/, as GitHub Pages will serve it."""
    site = ROOT / "_site"
    shutil.rmtree(site, ignore_errors=True)
    shutil.copytree(ROOT / "assets", site / "assets")
    for name in ("robots.txt", "sitemap.xml", "llms.txt", "feed.xml"):
        shutil.copy(ROOT / name, site / name)
    for src in [ROOT / "index.html", ROOT / "404.html", *(p for d in ("_guides", "_pages", "_tools") for p in (ROOT / d).rglob("*.html"))]:
        front, body = re.match(r"---\n(.*?)\n---\n(.*)", src.read_text(encoding="utf-8"), re.S).groups()
        url = re.search(r"^permalink: (\S+)$", front, re.M).group(1)
        (site / (url.lstrip("/") or "index.html")).write_text(body, encoding="utf-8", newline="\n")
    print("preview in _site/")


if __name__ == "__main__":
    for s in ITEMS:
        thumbs.draw(ROOT / "assets/img/thumb" / f"{s[0]}.svg", s[3], ART[s[0]], s[5])
    for s in ITEMS:
        build_content_page(s[0])
    for p in PAGES:
        build_content_page(p)
    build_home()
    for cat in CATS:
        build_hub(cat)
    build_guides()
    build_404()
    build_sitemap()
    build_feed()
    build_llms()
    build_preview()
