"""Check every built page for SEO, structured data and internal link problems.

    python scripts/build.py && python scripts/audit.py

Reads _site/ and exits with an error if anything fails.
"""
import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
URL = "https://igamingcryptoinsights.github.io/"
MIN_BODY_LINKS = 2  # inbound links from the text of other pages, menus excluded

problems = []
pages = {p.name: p.read_text(encoding="utf-8") for p in sorted(SITE.glob("*.html"))}
ids = {n: set(re.findall(r'\sid="([^"]+)"', t)) for n, t in pages.items()}
body_in, main_in = defaultdict(set), defaultdict(set)
titles, descs = Counter(), Counter()
rows = []


def first(pattern, text):
    m = re.search(pattern, text, re.S)
    return html.unescape(m.group(1)).strip() if m else ""


def plain(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text))).strip()


def links(name, text):
    """Internal links in `text` as (page, fragment); reports broken ones."""
    found = []
    for href in re.findall(r'(?:href|src)="([^"]+)"', text):
        href = href.removeprefix(URL.rstrip("/"))
        if re.match(r"[a-z]+:", href):
            continue
        path, _, frag = href.partition("#")
        path = path.partition("?")[0]
        target = name if not path else (path.lstrip("/") or "index.html")
        if not (SITE / target).is_file():
            problems.append(f"{name}: broken link {href}")
        elif frag and target in ids and frag not in ids[target]:
            problems.append(f"{name}: missing anchor {href}")
        found.append(target)
    return found


for name, t in pages.items():
    def bad(msg):
        problems.append(f"{name}: {msg}")

    links(name, t)
    if "{{" in t or "{%" in t:
        bad("contains Liquid syntax that Jekyll would try to run")
    if len(re.findall(r"<h1[ >]", t)) != 1:
        bad("needs exactly one h1")
    if name == "404.html":
        if "noindex" not in t:
            bad("404 should be noindex")
        continue

    title, desc = first(r"<title>(.*?)</title>", t), first(r'<meta name="description" content="([^"]*)"', t)
    titles[title] += 1
    descs[desc] += 1
    if not 30 <= len(title) <= 62:
        bad(f"title is {len(title)} characters")
    if not 110 <= len(desc) <= 160:
        bad(f"description is {len(desc)} characters")
    if "noindex" in t:
        bad("is noindex")
    want = URL + ("" if name == "index.html" else name)
    if first(r'<link rel="canonical" href="([^"]+)"', t) != want:
        bad("canonical is not self-referencing")
    for tag in ("og:title", "og:description", "og:url", "og:type", "og:image"):
        if t.count(f'property="{tag}"') != 1:
            bad(f"{tag} appears {t.count(f'property=\"{tag}\"')} times")
    og = first(r'property="og:image" content="([^"]+)"', t).removeprefix(URL)
    if not (SITE / og).is_file():
        bad(f"share image missing: {og}")
    for img in re.findall(r"<img[^>]*>", t):
        decorative = 'class="' in img and "/thumb/" in img
        if not re.search(r'alt="[^"]*"' if decorative else r'alt="[^"]+"', img) or "width=" not in img or "height=" not in img:
            bad(f"image needs alt, width and height: {img[:80]}")

    main = first(r"(<main.*?</main>)", re.sub(r"<script.*?</script>", "", t, flags=re.S))
    level = 0
    for h in map(int, re.findall(r"<h([1-6])[ >]", main)):
        if h > level + 1:
            bad(f"heading jumps from h{level} to h{h}")
        level = h

    types = []
    for block in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S):
        try:
            data = json.loads(block)
        except ValueError as e:
            bad(f"invalid JSON-LD: {e}")
            continue
        types += [x["@type"] for x in data.get("@graph", [data])]
        if data.get("@type") == "FAQPage":
            visible = plain(main)
            for q in data["mainEntity"]:
                if plain(q["name"]) not in visible or plain(q["acceptedAnswer"]["text"]) not in visible:
                    bad(f"FAQ schema differs from the page: {q['name']}")
    if not types:
        bad("has no structured data")

    prose = re.search(r"<!--prose-->(.*?)<!--/prose-->", t, re.S)
    for target in set(links(name, prose.group(1)) if prose else []):
        if target != name:
            body_in[target].add(name)
    for target in set(links(name, main)):
        if target != name:
            main_in[target].add(name)
    lede = len(plain(first(r'<p class="lede">(.*?)</p>', t)).split())
    rows.append((name, len(title), len(desc), lede, len(plain(prose.group(1) if prose else main).split()), "+".join(types)))

for counter, label in ((titles, "title"), (descs, "description")):
    problems += [f"duplicate {label}: {k}" for k, n in counter.items() if n > 1]
for feed_url in re.findall(r"<link>(.*?)</link>", (SITE / "feed.xml").read_text(encoding="utf-8"))[1:]:
    if not (SITE / feed_url.removeprefix(URL)).is_file():
        problems.append(f"feed links to a missing page: {feed_url}")
listed = set(re.findall(r"<loc>(.*?)</loc>", (SITE / "sitemap.xml").read_text(encoding="utf-8")))
actual = {URL + ("" if n == "index.html" else n) for n in pages if n != "404.html"}
problems += [f"sitemap mismatch: {u}" for u in listed ^ actual]

print(f"{'page':50}{'title':>6}{'desc':>6}{'intro':>6}{'words':>7}{'text in':>8}{'main in':>8}  schema")
for name, a, b, c, d, e in rows:
    print(f"{name:50}{a:6}{b:6}{c:6}{d:7}{len(body_in[name]):8}{len(main_in[name]):8}  {e}")
    if name != "index.html" and not main_in[name]:
        problems.append(f"{name}: orphan page")
    if any(p.name == name for d in ("_guides", "_tools") for p in (ROOT / d).rglob("*.html")):
        if len(body_in[name]) < MIN_BODY_LINKS:
            problems.append(f"{name}: only {len(body_in[name])} links from other pages' text")

print(f"\n{len(problems)} problem(s)")
print("\n".join(problems))
sys.exit(bool(problems))
