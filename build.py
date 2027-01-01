#!/usr/bin/env python3
"""Static site builder for blog.stephankilgore.com.

Source:  posts/*.md  (YAML front matter + Markdown body)
Output:  docs/       (served by GitHub Pages)

Usage:
  python3 build.py                 build the public site into docs/
  python3 build.py --preview SLUG  also write preview/SLUG.html, one self-contained file
                                   (drafts included) for review before publishing
"""
import argparse, datetime as dt, html, json, math, os, re, shutil, sys, unicodedata
from pathlib import Path
from email.utils import format_datetime
import yaml, markdown

ROOT = Path(__file__).resolve().parent
POSTS = ROOT / "posts"
OUT = ROOT / "docs"
ASSETS = ROOT / "assets"
CFG = yaml.safe_load((ROOT / "site.yml").read_text())
BASE = CFG["url"].rstrip("/")
TZ = dt.timezone(dt.timedelta(hours=-6))  # Central time; dates are what matter

# GitHub only takes text from Claude, so images live on Google Drive or YouTube and fonts come from Google Fonts.
LOGO_LIGHT = "https://lh3.googleusercontent.com/d/1fF5QoGEFH1m8bqBN20F1GECfMs61XKgF=w240"
LOGO_DARK = "https://lh3.googleusercontent.com/d/1eLzNMOWWZvmPRh_BmTr5Q9nWhxataSRl=w240"
PORTRAIT = "https://lh3.googleusercontent.com/d/1KEweqVfpzvU_MmKxAueO_RbivY0PlvG_=w400"
OG_DEFAULT = "https://lh3.googleusercontent.com/d/1_GSD-4WqsvYfsJ5AhxA0YLn7h1yleXlB=w1200-rj"
FAVICON = "https://lh3.googleusercontent.com/d/15EAG3PfnXWFuCC__CoHiV13tLyZni-qn=w96"
SUBSCRIBE = "https://stephankilgore.com/subscribe"
WEDNESDAY = "https://stephankilgore.com/wednesday"  # opens the "A word from Stephan" sign-up form

def today_central(): return dt.datetime.now(TZ).date()

def esc(s): return html.escape(str(s or ""), quote=True)

def slugify(s):
    s = str(s).replace("'", "").replace("\u2019", "")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s

def words(text): return len(re.findall(r"\w+", text))

# ---------------------------------------------------------------- load posts
# Monday date -> (YouTube id, Spotify episode id) for each 7-Minute Manhood episode on Stephan's own channels
EPISODES = {}
if (ROOT / "7mm/episodes.tsv").exists():
    for line in (ROOT / "7mm/episodes.tsv").read_text(encoding="utf-8").splitlines():
        c = line.split("\t")
        if len(c) >= 4: EPISODES[c[1]] = (c[2], c[3])

def load_posts(include_drafts=False):
    posts = []
    for f in sorted(POSTS.glob("*.md")):
        raw = f.read_text(encoding="utf-8")
        raw = raw.replace("7 Minutes of Manhood", "7-Minute Manhood")  # the show's title, always
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
        if not m: sys.exit(f"{f.name}: missing front matter")
        fm = yaml.safe_load(m.group(1)) or {}
        body_md = m.group(2).strip()
        for req in ("title", "description", "date", "tags"):
            if not fm.get(req): sys.exit(f"{f.name}: front matter needs '{req}'")
        if fm.get("draft") and not include_drafts: continue
        d = fm["date"] if isinstance(fm["date"], dt.date) else dt.date.fromisoformat(str(fm["date"]))
        if d > today_central() and not include_drafts: continue  # scheduled: goes live on its date
        upd = fm.get("updated") or d
        upd = upd if isinstance(upd, dt.date) else dt.date.fromisoformat(str(upd))
        # Address = file name without its date (YYYY-MM-DD-<slug>.md). Links in YouTube, Spotify and emails rely on this.
        slug = fm.get("slug") or slugify(re.sub(r"^\d{4}-\d{2}-\d{2}-", "", f.stem))
        md = markdown.Markdown(extensions=["extra", "sane_lists", "toc", "smarty"], extension_configs={"toc": {"permalink": False}})
        body_html = md.convert(body_md)
        plain = re.sub(r"<[^>]+>", " ", body_html); plain = html.unescape(re.sub(r"\s+", " ", plain)).strip()
        tags = [t.strip() for t in fm["tags"] if str(t).strip()]
        series = fm.get("series")
        p = dict(fm, file=f.name, date=d, updated=upd, slug=slug, html=body_html, text=plain,
                 tags=tags, series=series, words=words(plain),
                 minutes=max(1, math.ceil(words(plain) / 230)),
                 url=f"/{slug}/", abs=f"{BASE}/{slug}/",
                 kind=fm.get("type", "sermon"))
        p["seo_title"] = fm.get("seo_title") or fm["title"]
        if p["kind"] == "podcast" and d.isoformat() in EPISODES:  # the show's own YouTube and Spotify links, always from 7mm/episodes.tsv
            fm["youtube"], fm["spotify"] = EPISODES[d.isoformat()]; p.update(youtube=fm["youtube"], spotify=fm["spotify"])
        yt = fm.get("youtube")
        p["image"] = fm.get("image") or (f"https://i.ytimg.com/vi/{yt}/maxresdefault.jpg" if yt else OG_DEFAULT)
        posts.append(p)
    posts.sort(key=lambda p: (p["date"], p["title"]), reverse=True)
    seen = set()
    for p in posts:
        if p["slug"] in seen: sys.exit(f"duplicate slug {p['slug']}")
        seen.add(p["slug"])
    return posts

def tag_index(posts):
    tags = {}
    for p in posts:
        for t in p["tags"]:
            tags.setdefault(slugify(t), {"name": t, "posts": []})["posts"].append(p)
    return dict(sorted(tags.items(), key=lambda kv: (-len(kv[1]["posts"]), kv[1]["name"].lower())))

def series_index(posts):
    s = {}
    for p in posts:
        if p.get("series"):
            s.setdefault(slugify(p["series"]), {"name": p["series"], "posts": []})["posts"].append(p)
    return s

# ---------------------------------------------------------------- templates
def fmt_date(d): return d.strftime("%B %-d, %Y")

PERSON = {
    "@type": "Person", "@id": "https://stephankilgore.com/#person",
    "name": "Stephan Kilgore", "url": "https://stephankilgore.com/",
    "image": PORTRAIT,
    "jobTitle": "Lead Pastor, author and speaker",
    "worksFor": {"@type": "Church", "name": "Revive Church", "url": "https://revivechurch.com/",
                 "address": {"@type": "PostalAddress", "addressLocality": "Arlington", "addressRegion": "TX", "addressCountry": "US"}},
    "sameAs": CFG["social"],
}

def head(title, desc, canonical, image, jsonld, noindex=False, og_type="website", extra=""):
    img = image if image.startswith("http") else BASE + image
    robots = '<meta name="robots" content="noindex,nofollow">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large">'
    ga = ""
    if CFG.get("ga4") and not noindex:
        ga = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={CFG["ga4"]}"></script>'
              f'<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{CFG["ga4"]}");</script>')
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in jsonld)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:site_name" content="{esc(CFG['title'])}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(img)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(img)}">
<meta name="theme-color" content="#0a0a0a">
<link rel="icon" href="{FAVICON}"><link rel="apple-touch-icon" href="{FAVICON.replace(chr(61)+"w96", chr(61)+"w180")}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@400..600&display=swap">
<link rel="stylesheet" href="/assets/site.css">
<link rel="alternate" type="application/rss+xml" title="{esc(CFG['title'])}" href="/feed.xml">
{extra}{ld}{ga}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
"""

def header():
    return f"""<header class="site-head"><div class="wrap">
<a class="brand" href="https://stephankilgore.com/"><img src="{LOGO_LIGHT}" alt="Stephan Kilgore" width="44" height="27"><span>Blog</span></a>
<nav class="nav" aria-label="Main">
<a href="/">All posts</a>
<a href="/tags/" class="hide-sm">Topics</a>
<a href="/search/">Search</a>
<a class="btn" href="https://stephankilgore.com/#speaking">Invite Stephan</a>
</nav></div></header>
"""

FOOT_JS = r"""<script>
document.addEventListener("click",function(e){var b=e.target.closest(".yt[data-id]");if(!b)return;b.innerHTML='<iframe src="https://www.youtube-nocookie.com/embed/'+b.dataset.id+'?autoplay=1&rel=0" title="'+(b.dataset.title||"Sermon video")+'" allow="accelerometer; autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>';b.removeAttribute("data-id")});
document.addEventListener("click",function(e){var c=e.target.closest("[data-copy]");if(!c)return;e.preventDefault();navigator.clipboard&&navigator.clipboard.writeText(c.dataset.copy).then(function(){c.textContent="Link copied"})});
</script>
"""

def footer():
    yr = dt.date.today().year
    soc = " ".join(f'<a href="{esc(u)}" rel="me">{n}</a>' for n, u in CFG["social_named"].items())
    return f"""<footer class="site-foot"><div class="wrap">
<div><strong style="color:#fff">Stephan Kilgore</strong><br>Pastor · Author · Speaker<br><a href="https://stephankilgore.com/">stephankilgore.com</a></div>
<nav aria-label="Footer"><a href="/">Blog</a><a href="/tags/">Topics</a><a href="/search/">Search</a><a href="/feed.xml">RSS</a>{soc}</nav>
<div style="width:100%;font-size:13px;opacity:.7">© {yr} Stephan Kilgore Ministries. Scripture quotations are from the New King James Version®. Copyright © 1982 by Thomas Nelson. Used by permission. All rights reserved.</div>
</div></footer>
{FOOT_JS}</body></html>"""

def kick(p):
    return p.get("series") or {"sermon": "Sermon", "podcast": "7-Minute Manhood"}.get(p["kind"], "Article")

def card(p, feature=False):
    kicker = esc(kick(p))
    meta = f'{fmt_date(p["date"])} · {p["minutes"]} min read'
    alt = esc(p["title"])
    if feature:
        return f"""<a class="feature" href="{p['url']}"><img src="{p['image']}" alt="{alt}" width="1200" height="630">
<div class="body"><div class="card kicker" style="border:0;background:none;display:block"><span class="kicker">Latest · {kicker}</span></div>
<h2>{esc(p['title'])}</h2><p>{esc(p['description'])}</p><p style="font-size:16px">{meta}</p><span class="btn">Read the post →</span></div></a>"""
    return f"""<a class="card" href="{p['url']}"><img class="thumb" src="{p['image']}" alt="{alt}" loading="lazy" width="1200" height="630">
<div class="body"><span class="kicker">{kicker}</span><h3>{esc(p['title'])}</h3><p>{esc(p['description'])}</p><span class="meta">{meta}</span></div></a>"""

def chips(tags, active=None, limit=None):
    items = list(tags.items())[:limit] if limit else tags.items()
    return '<ul class="chips">' + "".join(
        f'<li><a class="chip{" on" if k == active else ""}" href="/tags/{k}/">{esc(v["name"])}<small>{len(v["posts"])}</small></a></li>'
        for k, v in items) + "</ul>"

def breadcrumbs_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}

# ---------------------------------------------------------------- pages
def page_post(p, posts, tags, draft_banner=False):
    i = posts.index(p)
    newer = posts[i - 1] if i > 0 else None
    older = posts[i + 1] if i + 1 < len(posts) else None
    yt = p.get("youtube")
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "@id": p["abs"] + "#post",
          "headline": p["title"][:110], "description": p["description"], "url": p["abs"],
          "mainEntityOfPage": p["abs"], "image": [BASE + p["image"]] if not p["image"].startswith("http") else [p["image"]],
          "datePublished": p["date"].isoformat(), "dateModified": p["updated"].isoformat(),
          "author": PERSON, "publisher": {"@type": "Person", "@id": PERSON["@id"], "name": "Stephan Kilgore", "url": PERSON["url"]},
          "keywords": ", ".join(p["tags"]), "wordCount": p["words"], "inLanguage": "en-US",
          "articleSection": kick(p)}
    if p.get("scripture"): ld["about"] = {"@type": "Thing", "name": p["scripture"]}
    if p.get("series"): ld["isPartOf"] = {"@type": "CreativeWorkSeries", "name": p["series"], "url": f"{BASE}/tags/{slugify(p['series'])}/"}
    lds = [ld, breadcrumbs_ld([("Blog", BASE + "/"), (p["title"], p["abs"])])]
    if yt:
        lds.append({"@context": "https://schema.org", "@type": "VideoObject", "name": p.get("video_title") or p["title"],
                    "description": p["description"], "thumbnailUrl": [f"https://i.ytimg.com/vi/{yt}/hqdefault.jpg"],
                    "uploadDate": p["date"].isoformat(), "embedUrl": f"https://www.youtube.com/embed/{yt}",
                    "contentUrl": f"https://www.youtube.com/watch?v={yt}"})
    title_tag = f"{p['seo_title']} | Stephan Kilgore"
    extra = (f'<meta property="article:published_time" content="{p["date"].isoformat()}">'
             f'<meta property="article:modified_time" content="{p["updated"].isoformat()}">'
             f'<meta property="article:author" content="https://stephankilgore.com/">'
             + "".join(f'<meta property="article:tag" content="{esc(t)}">' for t in p["tags"]))
    out = head(title_tag, p["description"], p["abs"], p["image"], lds, noindex=bool(p.get("draft") or p.get("noindex")), og_type="article", extra=extra)
    if draft_banner:
        out += '<div class="draft-bar">PREVIEW · not published yet</div>'
    out += header()
    kicker = esc(kick(p))
    meta = [f"<span>{fmt_date(p['date'])}</span>", f"<span>{p['minutes']} min read</span>"]
    if p.get("scripture"): meta.insert(1, f"<span><strong>{esc(p['scripture'])}</strong></span>")
    if p.get("preached_at"):
        pd = p.get("preached")
        pd = pd if isinstance(pd, dt.date) or not pd else dt.date.fromisoformat(str(pd))
        meta.append(f"<span>Preached {('on ' + fmt_date(pd) + ' ') if pd else ''}at {esc(p['preached_at'])}</span>")
    out += f"""<main id="main"><article>
<header class="post-head"><div class="wrap">
<p class="crumbs"><a href="/">Blog</a> / {'<a href="/tags/'+slugify(p['series'])+'/">'+esc(p['series'])+'</a> / ' if p.get('series') else ''}<span aria-current="page">{esc(p['title'])}</span></p>
<p class="eyebrow">{kicker}</p>
<h1>{esc(p['title'])}</h1>
<p class="dek">{esc(p['description'])}</p>
<div class="post-meta">{''.join(meta)}</div>
</div></header>"""
    if yt:
        out += f"""<div class="video"><button class="yt" data-id="{esc(yt)}" data-title="{esc(p['title'])}" aria-label="{'Watch the episode' if p['kind'] == 'podcast' else 'Watch the full sermon'}: {esc(p['title'])}">
<img src="https://i.ytimg.com/vi/{esc(yt)}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360"><span class="play"><span>▶ {'Watch the episode' if p['kind'] == 'podcast' else 'Watch the full sermon'}</span></span></button></div>"""
        if p["kind"] == "podcast":
            sp = p.get("spotify")
            out += ('<div class="ep-links">' + (f'<a class="chip" href="https://open.spotify.com/episode/{esc(sp)}" target="_blank" rel="noopener">Listen on Spotify</a>' if sp else '')
                    + f'<a class="chip" href="https://www.youtube.com/watch?v={esc(yt)}" target="_blank" rel="noopener">Watch on YouTube</a>'
                    + '<a class="chip" href="https://stephankilgore.com/apple" target="_blank" rel="noopener">Listen on Apple</a>'
                    + f'<a class="chip" href="{SUBSCRIBE}">Get it by email every Monday</a></div>')
    out += f'<div class="prose">{p["html"]}'
    if p["kind"] == "podcast":
        out += (f'<aside class="ep-cta"><h3>Start your week with 7-Minute Manhood</h3><p>Every Monday morning you get the new episode, a short devotional and questions to talk through with your family or the men around you. Free, and you can unsubscribe anytime.</p>'
                f'<a class="btn" href="{SUBSCRIBE}">Send me the Monday email</a></aside>')
    else:
        out += (f'<aside class="ep-cta"><h3>Get a word like this every Wednesday.</h3><p>I\'ll send you one short note with Scripture and something you can do with it that same day. It\'s free, and you can unsubscribe anytime.</p>'
                f'<a class="btn" href="{WEDNESDAY}">Send it to me</a></aside>')
    out += '</div>'
    share_url = p["abs"]
    q = lambda s: re.sub(r"[^A-Za-z0-9\-_.~]", lambda m: "%%%02X" % ord(m.group()) if ord(m.group()) < 128 else "".join("%%%02X" % b for b in m.group().encode()), s)
    out += f"""<div class="post-foot">
<p class="label">Topics</p>{chips({slugify(t): tags[slugify(t)] for t in p['tags'] if slugify(t) in tags})}
<p class="label">Share this</p>
<div class="share">
<a class="chip" href="https://www.facebook.com/sharer/sharer.php?u={q(share_url)}" target="_blank" rel="noopener">Facebook</a>
<a class="chip" href="https://twitter.com/intent/tweet?url={q(share_url)}&amp;text={q(p['title'])}" target="_blank" rel="noopener">X</a>
<a class="chip" href="mailto:?subject={q(p['title'])}&amp;body={q(share_url)}">Email</a>
<a class="chip" href="{share_url}" data-copy="{share_url}">Copy link</a>
</div>
<aside class="author" aria-label="About the author"><img src="{PORTRAIT}" alt="Stephan Kilgore" width="84" height="84" loading="lazy">
<div><h3>Stephan Kilgore</h3><p>{esc(CFG['bio'])}</p>
<div class="ctas"><a class="btn" href="https://stephankilgore.com/#speaking">Invite Stephan to speak</a>{'<a class="btn ghost" href="https://youtube.com/@pastorstephank">More episodes</a>' if p['kind'] == 'podcast' else '<a class="btn ghost" href="'+esc(CFG['watch_url'])+'">Watch more sermons</a>'}</div></div></aside>
<nav class="pager" aria-label="More posts">{f'<a class="prev" href="{older["url"]}"><small>Previous</small><span>{esc(older["title"])}</span></a>' if older else '<span></span>'}{f'<a class="next" href="{newer["url"]}"><small>Next</small><span>{esc(newer["title"])}</span></a>' if newer else ''}</nav>
</div></article>"""
    related = [x for x in posts if x is not p and set(x["tags"]) & set(p["tags"])][:3]
    if related:
        out += '<section class="section" style="padding-top:8px"><div class="wrap"><h2>Keep reading</h2><p class="sub">More on the same topics.</p><div class="grid">' + "".join(card(r) for r in related) + "</div></div></section>"
    out += "</main>" + footer()
    return out

def search_form(light=False, value=""):
    return f"""<form class="search{' light' if light else ''}" action="/search/" role="search"><label for="q" class="visually-hidden">Search the blog</label>
<input id="q" name="q" type="search" placeholder="Search sermons, Scripture or topics" value="{esc(value)}"><button class="btn" type="submit">Search</button></form>"""

def page_index(posts, tags):
    lds = [{"@context": "https://schema.org", "@type": "Blog", "@id": BASE + "/#blog", "name": CFG["title"], "url": BASE + "/",
            "description": CFG["description"], "author": PERSON, "inLanguage": "en-US",
            "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": p["abs"], "datePublished": p["date"].isoformat()} for p in posts[:20]]}]
    out = head(CFG["title"], CFG["description"], BASE + "/", OG_DEFAULT, lds) + header()
    out += f"""<main id="main"><section class="hero"><div class="wrap">
<p class="eyebrow">Stephan Kilgore · Blog</p>
<h1>Real questions. <em>Straight from Scripture.</em></h1>
<p class="lede">{esc(CFG['intro'])}</p>
{search_form()}
<div style="margin-top:22px">{chips(tags, limit=10)}</div>
</div></section>
<section class="section"><div class="wrap">"""
    if not posts:
        out += '<p class="empty">The first post arrives soon.</p>'
    else:
        out += card(posts[0], feature=True)
        if len(posts) > 1:
            out += '<h2>All posts</h2><p class="sub">Newest first.</p><div class="grid">' + "".join(card(p) for p in posts[1:]) + "</div>"
    out += "</div></section></main>" + footer()
    return out

def page_tags(tags, series):
    out = head(f"Topics | {CFG['title']}", "Browse Stephan Kilgore's sermons and writing by topic, book of the Bible and series.", BASE + "/tags/", OG_DEFAULT,
               [breadcrumbs_ld([("Blog", BASE + "/"), ("Topics", BASE + "/tags/")])]) + header()
    out += f"""<main id="main"><section class="hero" style="padding-bottom:56px"><div class="wrap"><p class="eyebrow">Browse</p><h1>Topics</h1>
<p class="lede">Find every post on a subject, a book of the Bible or a sermon series.</p>{search_form()}</div></section>
<section class="section"><div class="wrap">{chips(tags) if tags else '<p class="empty">Topics appear here as posts are published.</p>'}</div></section></main>""" + footer()
    return out

def page_tag(key, t, tags):
    n = len(t["posts"])
    desc = f"{n} post{'s' if n != 1 else ''} by Stephan Kilgore on {t['name']}: sermons and Bible teaching you can put into practice this week."
    out = head(f"{t['name']} | {CFG['title']}", desc, f"{BASE}/tags/{key}/", t["posts"][0]["image"],
               [breadcrumbs_ld([("Blog", BASE + "/"), ("Topics", BASE + "/tags/"), (t["name"], f"{BASE}/tags/{key}/")]),
                {"@context": "https://schema.org", "@type": "CollectionPage", "name": t["name"], "url": f"{BASE}/tags/{key}/", "description": desc}]) + header()
    out += f"""<main id="main"><section class="hero" style="padding-bottom:56px"><div class="wrap"><p class="crumbs"><a href="/">Blog</a> / <a href="/tags/">Topics</a></p>
<p class="eyebrow">Topic</p><h1>{esc(t['name'])}</h1><p class="lede">{n} post{'s' if n != 1 else ''}.</p></div></section>
<section class="section"><div class="wrap"><div class="grid">{''.join(card(p) for p in t['posts'])}</div>
<p class="label" style="font:600 12px/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin:48px 0 12px">Other topics</p>{chips(tags, active=key)}</div></section></main>""" + footer()
    return out

def page_search(tags):
    out = head(f"Search | {CFG['title']}", "Search Stephan Kilgore's sermons and writing by keyword, Scripture or topic.", BASE + "/search/", OG_DEFAULT, [], noindex=False) + header()
    out += f"""<main id="main"><section class="hero" style="padding-bottom:48px"><div class="wrap"><p class="eyebrow">Search</p><h1>Find a message</h1>
<p class="lede">Search by a word, a topic or a passage like “John 2”.</p>{search_form()}</div></section>
<section class="section"><div class="wrap"><p class="results-count" id="count" aria-live="polite"></p><div class="grid" id="results"></div>
<p class="label" style="font:600 12px/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin:48px 0 12px">Browse by topic</p>{chips(tags)}</div></section></main>
<script>
(function(){{
var q=new URLSearchParams(location.search).get("q")||"";var box=document.getElementById("q");box.value=q;
var esc=function(s){{return String(s).replace(/[&<>"]/g,function(c){{return{{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c]}})}};
var norm=function(s){{return String(s).toLowerCase().normalize("NFKD").replace(/[\\u0300-\\u036f]/g,"").replace(/[–—]/g,"-")}};
fetch("/search.json").then(function(r){{return r.json()}}).then(function(items){{
 var terms=norm(q).split(/\\s+/).filter(Boolean);var res=document.getElementById("results"),cnt=document.getElementById("count");
 if(!terms.length){{cnt.textContent="Type a word above, or browse by topic below.";return}}
 var scored=items.map(function(it){{var s=0,t=norm(it.title),tg=norm(it.tags.join(" ")),d=norm(it.description),sc=norm(it.scripture||""),b=norm(it.text);
  var all=true;terms.forEach(function(w){{var hit=0;if(t.indexOf(w)>-1)hit+=8;if(tg.indexOf(w)>-1)hit+=6;if(sc.indexOf(w)>-1)hit+=6;if(d.indexOf(w)>-1)hit+=3;var m=b.split(w).length-1;hit+=Math.min(m,5);if(!hit)all=false;s+=hit}});
  if(t.indexOf(norm(q))>-1||sc.indexOf(norm(q))>-1)s+=10;return{{it:it,s:all?s:0}}}}).filter(function(x){{return x.s>0}}).sort(function(a,b){{return b.s-a.s}});
 cnt.textContent=scored.length+" result"+(scored.length===1?"":"s")+" for \\u201c"+q+"\\u201d";
 res.innerHTML=scored.map(function(x){{var p=x.it;return '<a class="card" href="'+p.url+'"><img class="thumb" src="'+p.image+'" alt="'+esc(p.title)+'" loading="lazy" width="1200" height="630"><div class="body"><span class="kicker">'+esc(p.kicker)+'</span><h2>'+esc(p.title)+'</h2><p>'+esc(p.description)+'</p><span class="meta">'+esc(p.date_text)+'</span></div></a>'}}).join("")||'<p class="empty">No posts match yet. Try a topic below.</p>';
}});
}})();
</script>""" + footer()
    return out

def page_404():
    return head(f"Page not found | {CFG['title']}", "This page could not be found.", BASE + "/404.html", OG_DEFAULT, [], noindex=True) + header() + f"""<main id="main"><section class="hero"><div class="wrap"><p class="eyebrow">404</p><h1>That page isn't here.</h1><p class="lede">It may have moved. Try searching, or start from the newest posts.</p>{search_form()}<p style="margin-top:24px"><a class="btn" href="/">Go to the blog</a></p></div></section></main>""" + footer()

# ---------------------------------------------------------------- feeds
def rss(posts):
    items = []
    for p in posts[:30]:
        pub = format_datetime(dt.datetime.combine(p["date"], dt.time(18, 0), TZ))
        items.append(f"""<item><title>{esc(p['title'])}</title><link>{p['abs']}</link><guid isPermaLink="true">{p['abs']}</guid><pubDate>{pub}</pubDate>
<description>{esc(p['description'])}</description>{''.join(f'<category>{esc(t)}</category>' for t in p['tags'])}<content:encoded><![CDATA[{p['html'].replace(']]>', ']]&gt;')}]]></content:encoded></item>""")
    now = format_datetime(dt.datetime.now(TZ))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>{esc(CFG['title'])}</title><link>{BASE}/</link><description>{esc(CFG['description'])}</description><language>en-us</language><lastBuildDate>{now}</lastBuildDate>
<atom:link href="{BASE}/feed.xml" rel="self" type="application/rss+xml"/>
{''.join(items)}</channel></rss>"""

def sitemap(posts, tags):
    urls = [(BASE + "/", posts[0]["updated"] if posts else dt.date.today()), (BASE + "/tags/", None)]
    urls += [(p["abs"], p["updated"]) for p in posts]
    urls += [(f"{BASE}/tags/{k}/", max(x["updated"] for x in v["posts"])) for k, v in tags.items()]
    body = "".join(f"<url><loc>{u}</loc>{f'<lastmod>{d.isoformat()}</lastmod>' if d else ''}</url>" for u, d in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>'

def search_json(posts):
    return json.dumps([{"title": p["title"], "url": p["url"], "description": p["description"], "tags": p["tags"],
                        "scripture": p.get("scripture", ""), "image": p["image"],
                        "kicker": kick(p),
                        "date_text": f"{fmt_date(p['date'])} · {p['minutes']} min read", "text": p["text"][:6000]} for p in posts], ensure_ascii=False)

def latest_json(posts):
    return json.dumps({"updated": dt.datetime.now(TZ).isoformat(timespec="minutes"), "posts": [
        {"title": p["title"], "url": p["abs"], "description": p["description"], "date": p["date"].isoformat(),
         "date_text": fmt_date(p["date"]), "image": BASE + p["image"] if not p["image"].startswith("http") else p["image"],
         "kicker": kick(p), "tags": p["tags"]} for p in posts[:6]]}, ensure_ascii=False)

def llms_txt(posts):
    lines = ["# Stephan Kilgore Ministries", "",
             "> Pastor Stephan Kilgore (Lead Pastor of Revive Church in Arlington, Texas; author of Not a Backup; host of 7-Minute Manhood, a Christian podcast for men) writes plain, Scripture-based answers to real questions about God, faith, manhood, marriage and family.", "",
             "- Main site: https://stephankilgore.com/ (invite Stephan to speak, the book Not a Backup, 7-Minute Manhood, beliefs)",
             "- Beliefs: https://stephankilgore.com/#beliefs (Assemblies of God statement of faith, shared with Revive Church)",
             "- Weekly email for men: " + SUBSCRIBE, "", "## Posts"]
    lines += [f"- [{p['title']}]({p['abs']}): {p['description']}" for p in posts[:100]]
    return "\n".join(lines) + "\n"

# ---------------------------------------------------------------- build
def write(rel, text):
    f = OUT / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text, encoding="utf-8")

def build(include_drafts=False, out=None):
    global OUT
    if out: OUT = out
    posts = load_posts(include_drafts)
    tags = tag_index(posts); series = series_index(posts)
    if OUT.exists(): shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy(ASSETS / "site.css", OUT / "assets" / "site.css")
    for p in posts:
        write(f"{p['slug']}/index.html", page_post(p, posts, tags))
    write("llms.txt", llms_txt(posts))
    write("index.html", page_index(posts, tags))
    write("tags/index.html", page_tags(tags, series))
    for k, t in tags.items(): write(f"tags/{k}/index.html", page_tag(k, t, tags))
    write("search/index.html", page_search(tags))
    write("404.html", page_404())
    write("feed.xml", rss(posts)); write("sitemap.xml", sitemap(posts, tags))
    write("search.json", search_json(posts)); write("latest.json", latest_json(posts))
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    write("CNAME", CFG["domain"] + "\n")
    write(".nojekyll", "")
    return posts, tags

def inline_preview(slug, dest):
    """One self-contained HTML file of a post (drafts included), for review."""
    tmp = ROOT / ".preview-build"
    posts, tags = build(include_drafts=True, out=tmp)
    p = next((x for x in posts if x["slug"] == slug), None)
    if not p: sys.exit(f"no post with slug {slug}")
    doc = page_post(p, posts, tags, draft_banner=bool(p.get("draft")))
    css = (tmp / "assets" / "site.css").read_text()
    doc = doc.replace('<link rel="stylesheet" href="/assets/site.css">', f"<style>{css}</style>")
    doc = re.sub(r'href="/(?!/)', f'href="{BASE}/', doc)
    Path(dest).parent.mkdir(parents=True, exist_ok=True); Path(dest).write_text(doc, encoding="utf-8")
    shutil.rmtree(tmp)
    return p

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", metavar="SLUG")
    a = ap.parse_args()
    posts, tags = build()
    print(f"built {len(posts)} published post(s), {len(tags)} topic(s) into {OUT}")
    if a.preview:
        p = inline_preview(a.preview, ROOT / "preview" / f"{a.preview}.html")
        print(f"preview: preview/{a.preview}.html ({p['words']} words, {p['minutes']} min, draft={bool(p.get('draft'))})")
