#!/usr/bin/env python3
"""CookTimes — cooking times & temperatures, answered instantly.
Static build, fleet pattern. Colour #0277BD (hard flame blue) on pure white.
Launched 7 December 2026.

Every safe-minimum temperature in data_foods.py is the USDA /
FoodSafety.gov published figure; the About page carries the sources.
Times are the standard published chart ranges for each cut and method,
always shown as a guide next to the thermometer rule."""
import json, os, re
from data_foods import ITEMS, BY_SLUG, BY_CAT, CATS

BASE = "https://cooking-times-alh.pages.dev"
ROOT = os.path.dirname(os.path.abspath(__file__))
CHECKED = "11 December 2026"
INDEXNOW_KEY = "ec0da486dc3f38c3bbbd5df29daf3170"
BRAND = "CookTimes"
N_ITEMS = len(ITEMS)

CAT_NAME = {k: n for k, n, _ in CATS}
CAT_BLURB = {k: b for k, _, b in CATS}

DISCLAIMER = ("CookTimes gives cooking times and temperatures from USDA, FoodSafety.gov and UK FSA "
              "published guidance (sources on the About page). Times are guides for the stated size — "
              "a food thermometer in the thickest part is always the final word.")


def rhu(x):
    """Round half up — mirrors JS Math.round (Python round() is banker's
    rounding and disagreed with the browser on .5 values, e.g. 16.5 min)."""
    import math
    return math.floor(x + 0.5)


def f2c(f):
    return rhu((f - 32) * 5 / 9)


# Conventional oven-dial equivalents used consistently across the site
# (400°F is shown as 200°C on every page, never 204/205°C in one place only).
OVEN_C = {250: 120, 275: 140, 300: 150, 325: 165, 350: 175, 375: 190,
          400: 200, 425: 220, 450: 230}


def oven_c(f):
    return OVEN_C.get(f, f2c(f))


def fit_desc(candidates):
    """First candidate inside the 140-160 char meta-description window."""
    for c in candidates:
        if c and 140 <= len(c) <= 160:
            return c
    raise ValueError(f"no meta description in 140-160 chars: {[len(c) for c in candidates]}")


def fmt_min(m):
    m = rhu(m)
    if m < 60:
        return f"{m} min"
    h, r = divmod(m, 60)
    return f"{h} h {r:02d} min" if r else f"{h} h"


def time_range(m, size=None):
    """Mirror of the JS compute core — minutes (lo, hi) for a method at a size."""
    k = m["kind"]
    if k == "fixed" or k == "doneness":
        return (m["lo"], m["hi"]) if "lo" in m else (None, None)
    if k == "per_lb":
        s = size if size is not None else m["default_lb"]
        return (rhu(m["lo"] * s + m.get("base_lo", 0)), rhu(m["hi"] * s + m.get("base_hi", 0)))
    if k == "per_inch":
        s = size if size is not None else m["default_in"]
        return (rhu(m["lo"] * s), rhu(m["hi"] * s))
    if k == "bands":
        s = size if size is not None else m["default_lb"]
        for max_lb, lo, hi in m["bands"]:
            if s <= max_lb:
                return (lo, hi)
        return (m["bands"][-1][1], m["bands"][-1][2])
    return (None, None)


def af_convert(m, lo, hi):
    """Air-fryer rule of thumb: 20°C lower, 25% less time (stated as a rule of thumb on-page)."""
    if m.get("tempC") is None:
        return None
    c = m["tempC"] - 20
    f = rhu(c * 9 / 5 + 32)
    return dict(tempF=f, tempC=c, lo=rhu(lo * 0.75), hi=rhu(hi * 0.75))


def default_range(item):
    m = item["methods"][0]
    if m["kind"] == "doneness" and item.get("doneness"):
        d = item["doneness"][1] if len(item["doneness"]) > 1 else item["doneness"][0]
        return (d[3], d[4])
    return time_range(m)


NAV = [("Meal Planner", "/meal-planner/"), ("Safe Temperatures", "/safe-temperatures/"), ("Air Fryer Times", "/air-fryer-times/"),
       ("Air Fryer Converter", "/air-fryer-converter/"),
       ("Poultry", "/poultry/"), ("Beef", "/beef/"), ("Seafood", "/seafood/")]


def head(title, desc, path, ld_extra="", noindex=False):
    if not noindex:
        assert len(title) <= 60, f"title {len(title)} chars: {title}"
        assert 140 <= len(desc) <= 160, f"desc {len(desc)} chars for {path}: {desc}"
    url = BASE + path
    ld = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": "CookTimes",
                     "url": BASE + "/", "inLanguage": "en",
                     "description": "Cooking times and USDA safe temperatures for everyday foods, "
                                    "with a calculator and preset timer on every page."})
    robots = '<meta name="robots" content="noindex, follow">' if noindex else ''
    canon = '' if noindex else f'<link rel="canonical" href="{url}">'
    # GA property is created in the launch chain; the gtag block is added then (fleet pattern).
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0277BD">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}{canon}
<meta name="google-site-verification" content="4cG-Xgdo_r61ClE7yeh8MrbAPYSqcxFUXi9z2Y-alfo">
<meta name="msvalidate.01" content="1E87C6B7FD19545AFC1FB12AB9DDC39A">
<meta property="og:type" content="website">
<meta property="og:locale" content="en_US">
<meta property="og:site_name" content="Cooking Times">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="CookTimes — cooking times and temperatures, answered in seconds">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{BASE}/og-image.png">
<meta name="twitter:image:alt" content="CookTimes — cooking times and temperatures, answered in seconds">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-48.png" sizes="48x48" type="image/png">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="icon" href="/favicon-16.png" sizes="16x16" type="image/png">
<link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Nunito:wght@700;800;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/css/style.css?v=rounded18">
<script type="application/ld+json">{ld}</script>
{ld_extra}
</head>
<body>
<header class="site-head">
  <div class="head-in">
    <a class="brand" href="/"><img class="logo-img" src="/assets/img/logo.svg" alt="" width="38" height="38">Cook<span>Times</span></a>
    <nav>{''.join(f'<a href="{h}">{t}</a>' for t, h in NAV)}</nav>
  </div>
</header>
<main>
"""


SISTERS = [
    ("Can Dogs Eat?", "D", "#00E676", "https://can-dogs-eat.pages.dev", "Which foods are safe for dogs — the same instant-verdict idea, for your dog"),
    ("CanIPackIt", "C", "#AD1457", "https://canipackit.pages.dev", "Can you pack this food? The traveller's checker for 16 destinations"),
    ("Word Solver", "W", "#33691E", "https://word-solver-94j.pages.dev", "Unscrambler, anagram solver & Wordle helper — instant answers, like here"),
]


def sisters():
    cards = "".join(
        f'<a class="sister-card" style="--sc:{c}" href="{u}">'
        f'<span class="sister-mark">{m}</span><span class="sister-body"><strong>{n}</strong>'
        f'<span>{d}</span></span><span class="sister-go">Open →</span></a>'
        for n, m, c, u, d in SISTERS)
    return f"""<section class="sisters">
  <h2>Related sites</h2>
  <div class="sister-grid">{cards}</div>
</section>
"""


DIRECTORY = [('Study & Scholarships',
  [('ScholarPath', 'https://web.scholarpath.workers.dev', 'Scholarships for Pakistani students'),
   ('Scholarship Deadline Wire', 'https://scholarship-deadline-wire.pages.dev', 'Verified scholarship deadlines, dated'),
   ('Test Arena', 'https://test-arena-1nz.pages.dev', 'Every type of test, every level — timed mocks'),
   ('Result Hub', 'https://result-hub.pages.dev', 'Board notifications, past papers & study PDFs'),
   ('Meritwala', 'https://meritwala.pages.dev', 'MDCAT merit calculator'),
   ('GradeHisab', 'https://gradehisab.pages.dev', 'GPA & CGPA calculator'),
   ('Typing Test Hub', 'https://typingtesthub.pages.dev', 'Typing speed test & courses'),
   ('FundsProof', 'https://fundsproof.pages.dev', 'Proof-of-funds calculator for visas')]),
 ('Travel & Visas',
  [('ETA Atlas', 'https://eta-atlas.pages.dev', 'ETA, ESTA & ETIAS checker'),
   ('Arrival Atlas', 'https://arrival-atlas.pages.dev', 'Digital arrival forms guide'),
   ('Travel Rules Wire', 'https://travel-rules-wire.pages.dev', 'Travel rules, dated changes'),
   ('Descent Atlas', 'https://citizenship-atlas.pages.dev', 'Citizenship by descent checker'),
   ('Work-Abroad Finder', 'https://work-abroad-finder.pages.dev', 'Work abroad by passport & age'),
   ('UAE Fines Hub', 'https://uae-fines-hub.pages.dev', 'UAE fines & overstay costs'),
   ('Gulf Settlement Wire', 'https://gulf-settlement-wire.pages.dev', 'Gulf gratuity & settlement rights'),
   ('PaperChain', 'https://paperchain.pages.dev', 'Apostille & attestation chain builder'),
   ('CanIPackIt', 'https://canipackit.pages.dev', 'Food & customs packing checker'),
   ('Family Rights Atlas', 'https://family-rights-atlas.pages.dev', 'Spouse & dependant rights abroad')]),
 ('Creator Tools',
  [('CreatorFlow', 'https://creatorsflow-ai.pages.dev', 'Free tools for YouTubers'),
   ('SubtitleFlow', 'https://subtitleflow-ai.pages.dev', 'Subtitle tools & converters'),
   ('Creator Money Wire', 'https://creator-money-wire.pages.dev', 'YouTube pay & policy news'),
   ('YT Earnings', 'https://yt-earnings.pages.dev', 'YouTube money calculator'),
   ('PriceMyDeal', 'https://pricemydeal.pages.dev', 'Brand-deal price calculator'),
   ('CutMint', 'https://cutmint.pages.dev', 'Auto video editor in your browser'),
   ('SoundMint', 'https://soundmint-b7t.pages.dev', 'Beat maker & voice studio'),
   ('ToonMint', 'https://toonmint.pages.dev', 'Cartoon & animation maker'),
   ('PhotoMint', 'https://photomint.pages.dev', 'Photo editor & ID photos'),
   ('GuestMint', 'https://guestmint.pages.dev', 'Record podcast guests remotely'),
   ('ClipMint', 'https://clipmint-580.pages.dev', 'Shorts clipping & captions service')]),
 ('Money & Pakistan Tools',
  [('PakCalc', 'https://pakcalc.pages.dev', 'Pakistan income tax calculator'),
   ('BijliHisab', 'https://bijlihisab.pages.dev', 'Electricity bill calculator'),
   ('PhoneHisab', 'https://phonehisab.pages.dev', 'Mobile PTA tax calculator')]),
 ('Everyday Tools',
  [('Data File Workbench', 'https://datafileworkbench.pages.dev', 'Convert & clean data files'),
   ('PDF Tools Hub', 'https://pdftoolshub.pages.dev', 'PDF tools in your browser'),
   ('Image Tools Hub', 'https://imagetoolshub-38j.pages.dev', 'Image tools in your browser'),
   ('Text Tools Hub', 'https://texttoolshub.pages.dev', 'Word counter & text tools'),
   ('DraftMint', 'https://draftmint.pages.dev', 'Writing tools & word finder'),
   ('Word Solver', 'https://word-solver-94j.pages.dev', 'Unscrambler, anagram solver & Wordle helper'),
   ('Datemint', 'https://datemint.pages.dev', 'Age & date calculators'),
   ('Qraftly', 'https://qraftly.pages.dev', 'QR code maker'),
   ('PehchanPhoto', 'https://pehchanphoto.pages.dev', 'ID photo maker')]),
 ('Fun, Food & Entertainment',
  [('Playpocket', 'https://playpocket.pages.dev', '200 free browser games'),
   ('Dreamland', 'https://dreamlandhd.pages.dev', 'Free legal movies & anime'),
   ('Dreamland Audio', 'https://dreamland-audio.pages.dev', 'Free audiobooks read aloud'),
   ('AniMint', 'https://animint.pages.dev', 'Anime charts, seasons & manga'),
   ('Anime Watch-Order Wire', 'https://anime-watch-order-wire.pages.dev', 'Anime watch orders & filler skips'),
   ('Mehndi Studio', 'https://mehndi-studio-bh9.pages.dev', 'Mehndi designs for every occasion'),
   ('Can Dogs Eat?', 'https://can-dogs-eat.pages.dev', 'Which foods are safe for dogs — instant verdicts'),
   ('Whirlpop', 'https://whirlpop.pages.dev', 'Spin wheel & name picker'),
   ('PartyMint', 'https://partymint.pages.dev', 'Multiplayer party games on phones')]),
 ('Hub', [('WebMint', 'https://webmintpk.pages.dev', 'All our sites in one hub')])]


def directory():
    def esc(s):
        return s.replace("&", "&amp;")
    groups = ""
    for gname, entries in DIRECTORY:
        links = "".join(
            f'<li><a href="{u}"><strong>{esc(n)}</strong> — {esc(l)}</a></li>'
            for n, u, l in entries)
        groups += f'<div class="fleet-group"><h3>{esc(gname)}</h3><ul>{links}</ul></div>'
    return ('<section class="fleet-dir" id="all-our-websites">\n'
            '  <h2>All our websites</h2>\n'
            '  <p class="small">Every free tool and guide in the WebMint fleet — one family, no sign-ups.</p>\n'
            f'  <div class="fleet-grid">{groups}</div>\n'
            '</section>\n')


def foot():
    # Smartlink: when this site's Adsterra Smartlink key exists, add the labelled
    # "Sponsored" footer link here (fleet pattern — see assets/js/ads.js config).
    return f"""<section class="closing-band">
  <p class="eyebrow eyebrow-light">CookTimes</p>
  <h2>How long do I cook it? Answered in seconds.</h2>
  <p class="closing-lede">Times and temperatures for {N_ITEMS} everyday foods, every safe temperature checked against USDA guidance. Times are a guide for the size stated — a food thermometer in the thickest part is always the final word.</p>
  <p><a class="btn btn-light" href="/">Find a cooking time</a></p>
</section>
<div class="ad-slot" data-slot="page-bottom"></div>
</main>
{sisters()}
<footer class="site-foot">
  <div class="site-foot-in">
  <p><strong>CookTimes</strong> — how long to cook it, what temperature, and a timer that starts preset. Temperatures checked against USDA / FoodSafety.gov guidance {CHECKED}.</p>
  <p class="foot-note">{DISCLAIMER}</p>
  <p class="small"><a href="/poultry/">Poultry</a> · <a href="/beef/">Beef</a> · <a href="/lamb/">Lamb</a> · <a href="/seafood/">Seafood</a> · <a href="/eggs-grains/">Eggs, Grains &amp; Pasta</a> · <a href="/vegetables/">Vegetables</a> · <a href="/safe-temperatures/">Safe Temperatures</a> · <a href="/air-fryer-times/">Air Fryer Times</a> · <a href="/air-fryer-converter/">Air Fryer Converter</a> · <a href="/meal-planner/">Meal Planner</a> · <a href="/frozen-chicken-breast/">Frozen Chicken Breast</a> · <a href="/boiled-potatoes/">Boiled Potatoes</a></p>
  <p class="small"><a href="/about/">About & sources</a> · <a href="/privacy/">Privacy</a> · <a href="/#all-our-websites">All our websites</a></p>
  </div>
</footer>
<script src="/assets/js/ads.js" defer></script>
<script src="/assets/js/app.js" defer></script>
</body>
</html>
"""


def breadcrumb_ld(title, path, crumb=None):
    label = title.split(" — ")[0].split(" | ")[0]
    elems = [{"@type": "ListItem", "position": 1, "name": "CookTimes", "item": BASE + "/"}]
    if crumb:
        elems.append({"@type": "ListItem", "position": 2, "name": crumb[0], "item": BASE + crumb[1]})
    elems.append({"@type": "ListItem", "position": len(elems) + 1, "name": label, "item": BASE + path})
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": elems}
    return '<script type="application/ld+json">' + json.dumps(data) + '</script>'


# 16 Dec 2026 ads audit: the 728x90 leader sits BELOW the hero, never
# above it (fleet pattern). head() no longer emits it; page() inserts
# it after the hero section, or at the top of the body on hero-less
# pages. The loader viewport-gates it on phones.
LEADER_SLOT = '<div class="ad-slot leader-slot" data-slot="page-top"></div>\n'


def _leader_below_hero(body):
    i = body.find('class="hero')
    if i == -1:
        i = body.find("hero-band")
    if i == -1:
        return LEADER_SLOT + body
    start = body.rfind("<section", 0, i)
    if start == -1:
        return LEADER_SLOT + body
    depth = 0
    for m in re.finditer(r"</?section\b[^>]*>", body[start:]):
        depth += -1 if m.group(0).startswith("</") else 1
        if depth == 0:
            end = start + m.end()
            return body[:end] + "\n" + LEADER_SLOT + body[end:]
    return LEADER_SLOT + body


def page(title, desc, path, body, ld_extra="", crumb=None):
    body = _leader_below_hero(body)
    if path != "/":
        ld_extra = ld_extra + breadcrumb_ld(title, path, crumb)
    return head(title, desc, path, ld_extra) + body + (directory() if path == "/" else "") + foot()


def faq_ld(faqs):
    data = {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q,
                            "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}
    return '<script type="application/ld+json">' + json.dumps(data) + '</script>'


def faq_html(faqs):
    return "".join(f"<h3>{q}</h3><p>{a}</p>" for q, a in faqs)


def app_ld(name, path):
    data = {"@context": "https://schema.org", "@type": "WebApplication",
            "name": name, "url": BASE + path, "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "Any (browser)", "isAccessibleForFree": True,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    return '<script type="application/ld+json">' + json.dumps(data) + '</script>'


def howto_ld(item, time_big, hi):
    """Truthful HowTo: steps are the page's own answer cells / safety box / rest
    note, restated. No Recipe schema — these pages have no ingredients list."""
    m0 = item["methods"][0]
    short = item["name"].split("(")[0].strip()
    basis = f' ({m0["basis"]})' if m0.get("basis") else ""
    steps = [f'Cook the {short.lower()} — {m0["name"]} — for {time_big}{basis}. '
             "Times are a guide for the size stated."]
    # Step 2 is the page's own qualified safety note verbatim — it carries the
    # qualifiers a bare number would lose (egg dishes 160°F, USDA-packaged ham
    # 140°F vs other ham 165°F, fresh poultry sausages 165°F).
    steps.append(item["safe_note"])
    steps.append(item["rest"].rstrip(".") + ".")
    h, m = divmod(int(hi), 60)
    total = "PT" + (f"{h}H" if h else "") + (f"{m}M" if m or not h else "")
    data = {"@context": "https://schema.org", "@type": "HowTo",
            "name": f"How to cook {short.lower()}", "totalTime": total,
            "step": [{"@type": "HowToStep", "position": i + 1, "text": t}
                     for i, t in enumerate(steps)]}
    if item.get("safe"):
        data["tool"] = [{"@type": "HowToTool", "name": "Food thermometer"}]
    return '<script type="application/ld+json">' + json.dumps(data) + '</script>'


def itemlist_ld(name, entries):
    data = {"@context": "https://schema.org", "@type": "ItemList", "name": name,
            "numberOfItems": len(entries),
            "itemListElement": [{"@type": "ListItem", "position": i + 1,
                                 "name": n, "url": BASE + u}
                                for i, (n, u) in enumerate(entries)]}
    return '<script type="application/ld+json">' + json.dumps(data) + '</script>'

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


# Branded card tile (Design Elevation Pass 2, kit §5): one consistent SVG
# mark on a tinted tile at the head of every food/category card.
CARD_TILE = ('<span class="card-tile" aria-hidden="true">'
             '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
             'stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/>'
             '<path d="M12 7v5l3 2"/></svg></span>')


# ------------------------------------------------------------ meal planner
def rest_minutes(item):
    """Planning rest minutes from the item's own published rest note.
    A stated range (e.g. 'Rest 15–20 minutes') plans on its UPPER end, so
    the dish is ready by serving time; 'No rest' / 'Serve immediately' = 0.
    Derived from the existing data only — no new numbers are invented."""
    r = item["rest"]
    if r.startswith("No rest") or r.startswith("Serve immediately"):
        return 0
    m = re.search(r"(\d+)\s*[–-]\s*(\d+)\s*minutes", r)
    if m:
        return int(m.group(2))
    m = re.search(r"(\d+)\s*minutes", r)
    return int(m.group(1)) if m else 0


_NON_OVEN = ("air fryer", "pan", "grill", "stovetop", "boil", "steam")


def is_oven_method(m):
    if m.get("tempF") is None:
        return False
    name = m["name"].lower()
    return not any(w in name for w in _NON_OVEN)


def planner_data():
    out = []
    for it in ITEMS:
        ms = []
        for m in it["methods"]:
            d = {k: m.get(k) for k in ("name", "tempF", "tempC", "kind", "lo", "hi",
                                       "base_lo", "base_hi", "default_lb", "default_in", "basis")}
            if "bands" in m:
                d["bands"] = m["bands"]
            d["isOven"] = is_oven_method(m)
            ms.append(d)
        out.append({"slug": it["slug"], "name": it["name"], "rest": it["rest"],
                    "restMin": rest_minutes(it), "methods": ms, "doneness": it.get("doneness")})
    return out


PLANNER_DEFAULTS = ("chicken-breast", "white-rice", "broccoli")


def planner_tool_html():
    rows = ""
    for it in ITEMS:
        rm = rest_minutes(it)
        lo, hi = default_range(it)
        opts = "".join(f'<option value="{i}">{esc(m["name"])}</option>' for i, m in display_methods(it))
        checked = " checked" if it["slug"] in PLANNER_DEFAULTS else ""
        rows += (f'<div class="planner-dish"><label class="planner-pick">'
                 f'<input type="checkbox" data-dish-check="{it["slug"]}"{checked}> '
                 f'<strong>{esc(it["name"])}</strong> '
                 f'<span class="small">{fmt_min(lo) if lo == hi else fmt_min(lo) + " – " + fmt_min(hi)}'
                 f' · rest {rm} min</span></label>'
                 f'<select data-dish-method="{it["slug"]}" aria-label="Method for {esc(it["name"])}">{opts}</select></div>')
    return f"""<section class="tool planner" data-planner id="meal-planner">
  <h2>Meal timeline planner</h2>
  <p>Tick the dishes, set the time you want to eat, and the planner works <strong>backwards</strong> from
  serving time using each dish's own CookTimes cook time and rest time — one combined schedule, so
  everything lands on the table together. Free, no sign-up.</p>
  <div class="planner-dishes">{rows}</div>
  <div class="filters">
    <label class="fld">Serving time <input type="time" data-planner-serve value="19:00"></label>
  </div>
  <div data-planner-out></div>
  <div class="ad-slot" data-slot="planner-results"></div>
  <div class="timer-row">
    <label class="fld">Share this plan <input type="text" data-planner-share-link readonly size="42"></label>
    <button type="button" class="btn ghost" data-planner-copy-link>Copy plan link</button>
    <span class="small">The link carries the dishes and serving time in the URL itself — opening it rebuilds this exact plan. No server, no account, nothing stored.</span>
  </div>
  <div class="timer-row">
    <button type="button" class="btn" data-planner-save>Save this plan</button>
    <span class="small">Saved plans live in your browser on <strong>this device only</strong> — no account, nothing uploaded.</span>
  </div>
  <p class="dict-status" data-planner-status role="status"></p>
  <h3>Saved on this device</h3>
  <div data-planner-saved></div>
  <p class="small"><strong>Honest limits:</strong> the schedule plans on the top of each dish's published time
  range plus its published rest, so food is ready by serving time rather than after it — your oven and your
  thermometer still have the final word. One oven can only hold one temperature at a time: if two dishes
  need different temperatures at once, the planner flags it plainly and suggests an order instead of
  pretending they can share. Dishes at the <em>same</em> temperature are different: when they can share one
  oven load and still all be ready by serving time, the planner offers to combine them — and only then.</p>
</section>
<script type="application/json" id="planner-data">{json.dumps(planner_data())}</script>"""


PLANNER_FAQS = [
    ("How does the meal planner work out the start times?",
     "Backwards. You set the serving time; for each dish the planner subtracts its cook time (the top of the published range on its CookTimes page) plus its published rest time. A dish that cooks 20 minutes and rests 5 starts 25 minutes before serving."),
    ("What if two dishes need the oven at different temperatures?",
     "One oven cannot hold two temperatures at once, and the planner says so plainly: it flags the overlap, names both temperatures, and suggests an order — cook one dish first and let it rest or keep warm, then cook the other — or use a pan, stovetop or air fryer method for one of them where the dish has one."),
    ("Where are my saved plans stored?",
     "Only in your own browser, on this device (localStorage). Nothing is uploaded and there is no account — clearing your browser data deletes them."),
    ("Can I start a timer from the schedule?",
     "Yes. Every 'start' step in the timeline has its own timer button, preset to that dish's cook time — the same timer the dish's own page uses."),
    ("Can two dishes share one oven load?",
     "Yes — when they cook at exactly the same temperature. The planner offers a 'Combine into one oven load' option: both dishes go in together when the longer one would have started, each still cooks for its full published time, and the shorter one's rest simply runs longer after it comes out. The combined plan is only offered when every dish is still ready by your serving time; if combining would make anything late, the option is not shown."),
    ("How do I share a meal plan?",
     "Copy the plan link under the schedule. The dishes and serving time are encoded in the link itself — whoever opens it sees the identical plan rebuilt in their browser. Nothing is uploaded or stored anywhere."),
]


def planner_page():
    body = f"""
<section class="hero">
  <p class="kicker">Free · No sign-up · Works backwards from serving time</p>
  <h1>Every dish on the table <span>at the same time</span></h1>
  <p class="lede">Pick dishes from all {N_ITEMS} CookTimes foods, set the time you want to eat, and get one
  combined cooking schedule — each start time worked backwards from serving time using the dish's real
  cook time and rest time. Oven-temperature clashes are flagged honestly, dishes at the same temperature
  can be combined into one oven load, every step starts its own timer, and the whole plan can be shared
  as a single link.</p>
</section>
{planner_tool_html()}
<section class="band-tint">
  <p class="eyebrow">Questions</p>
  <h2>Common questions</h2>
  {faq_html(PLANNER_FAQS)}
</section>"""
    return page("Meal Timeline Planner | CookTimes",
                "Free meal timeline planner: pick dishes, set a serving time, and get one backwards-planned schedule with per-step timers and oven-conflict warnings.",
                "/meal-planner/", body, faq_ld(PLANNER_FAQS) + app_ld("Meal Timeline Planner", "/meal-planner/"))


# ------------------------------------------------------------ item pages
def display_methods(item):
    """(original_index, method) pairs in display order. Chicken breast's
    400/350°F ladder methods were appended after the original two so shared
    meal-plan links keep their meaning; show them hottest-first anyway."""
    pairs = list(enumerate(item["methods"]))
    if item["slug"] == "chicken-breast":
        pairs.sort(key=lambda p: -(p[1].get("tempF") or 0))
    return pairs


def item_json(item):
    ms = []
    for m in item["methods"]:
        d = {k: m.get(k) for k in ("name", "tempF", "tempC", "kind", "lo", "hi",
                                   "base_lo", "base_hi", "default_lb", "default_in", "basis")}
        if "bands" in m:
            d["bands"] = m["bands"]
        if "thick" in m:
            d["thick"] = m["thick"]
        ms.append(d)
    return json.dumps({"methods": ms, "doneness": item.get("doneness"),
                       "safe": item.get("safe")})


def method_temp_label(m):
    if m.get("tempF"):
        return f'{m["tempF"]}°F ({m["tempC"]}°C)'
    return "High heat" if "pan" in m["name"].lower() or "grill" in m["name"].lower() else "—"


def item_page(item):
    slug = item["slug"]
    path = f"/{slug}/"
    m0 = item["methods"][0]
    lo, hi = default_range(item)
    time_big = fmt_min(lo) if lo == hi else f"{fmt_min(lo)} – {fmt_min(hi)}"
    # answer cells
    cells = [("Time", time_big, m0["name"])]
    if m0.get("tempF"):
        cells.append(("Cook at", f'{m0["tempF"]}°F', f'{m0["tempC"]}°C — {m0["name"].split("—")[0].strip()}'))
    if item.get("doneness") and m0["kind"] == "doneness":
        d = item["doneness"][1] if len(item["doneness"]) > 1 else item["doneness"][0]
        if d[1]:
            below = item.get("safe") and d[1] < item["safe"][0]
            cells.append(("Chef target" if below else "Target", f"{d[1]}°F",
                          f"{d[2]}°C — {esc(d[0])}" + (" — below the USDA safe minimum" if below else "")))
    if item.get("safe"):
        egg_dish = item["slug"] in ("boiled-eggs", "scrambled-eggs")
        cells.append(("Egg dishes (USDA)" if egg_dish else "Safe minimum (USDA)",
                      f'{item["safe"][0]}°F',
                      f'{item["safe"][1]}°C internal — thermometer in the thickest part'))
    cells_html = "".join(
        f'<div class="answer-cell"><span class="answer-label">{l}</span>'
        f'<span class="answer-big">{v}</span><span class="answer-sub">{s}</span></div>'
        for l, v, s in cells)

    # method tabs (if more than one)
    tabs = ""
    if len(item["methods"]) > 1:
        tabs = '<div class="method-tabs" role="tablist">' + "".join(
            f'<button type="button" class="tab{" active" if i == 0 else ""}" data-method="{i}">{esc(m["name"])}</button>'
            for i, m in display_methods(item)) + "</div>"

    # calculator panel — controls depend on the first method's kind; JS re-renders per method
    calc = f"""<section class="tool" id="calculator">
  <p class="eyebrow">Calculator</p>
  <h2>Time calculator &amp; timer</h2>
  {tabs}
  <p class="method-line" data-method-line></p>
  <div data-calc-controls></div>
  <p class="calc-out">Cooking time: <strong data-calc-out>{time_big}</strong>
  <span class="small" data-calc-basis>{esc(m0.get("basis") or "")}</span></p>
  <div class="timer" data-timer>
    <div class="timer-display" data-timer-display>00:00</div>
    <div class="timer-row">
      <button type="button" class="btn" data-timer-toggle>Start timer</button>
      <button type="button" class="btn ghost" data-timer-reset>Reset</button>
      <label class="timer-custom">Custom minutes
        <input type="number" data-timer-custom min="1" max="1440" step="1" placeholder="e.g. 25">
      </label>
      <button type="button" class="btn ghost" data-timer-set>Set</button>
    </div>
    <p class="small">The timer is preset to the middle of the calculated range — adjust it to your oven. It beeps and flashes when time is up; it keeps running if you scroll, but keep this tab open.</p>
  </div>
</section>"""

    # air fryer strip
    af_html = ""
    af_kind = item.get("airfryer")
    if af_kind == "auto" and m0.get("tempC"):
        af = af_convert(m0, lo, hi)
        af_html = f"""<section class="af-strip">
  <p class="eyebrow">Air fryer</p>
  <h2>In an air fryer</h2>
  <p><strong>{af["tempF"]}°F ({af["tempC"]}°C) for {fmt_min(af["lo"])} – {fmt_min(af["hi"])}</strong> —
  converted from the oven method above by the standard rule of thumb (20°C lower, about 25% less time).
  Air fryers vary more than ovens, so start checking a few minutes early. Full chart: <a href="/air-fryer-times/">air fryer times</a>.</p>
</section>"""
    elif af_kind == "native":
        af_html = f"""<section class="af-strip">
  <p class="eyebrow">Air fryer</p>
  <h2>In an air fryer</h2>
  <p>This is one of the foods air fryers were made for — its air fryer time is one of the methods in the
  calculator above. See the full <a href="/air-fryer-times/">air fryer times chart</a> for everything else.</p>
</section>"""

    # frozen strip (chicken breast only — the mined from-frozen question)
    frozen_html = ""
    if slug == "chicken-breast":
        frozen_html = """<section class="af-strip">
  <p class="eyebrow">From frozen</p>
  <h2>Forgot to thaw it?</h2>
  <p>Chicken breast can go straight from the freezer to the oven or air fryer — the USDA allows it,
  with about <strong>50% more time</strong> and the same 165°F (74°C) finish. A typical 6–8 oz frozen
  breast: <strong>32–40 min at 400°F (200°C)</strong> in the oven, or <strong>20–25 min at 375°F
  (190°C)</strong> in the air fryer. <a href="/frozen-chicken-breast/">Frozen chicken breast times by size →</a></p>
</section>
"""

    # safe callout
    safe_html = ""
    if item.get("safe"):
        safe_html = f"""<section class="safe-box">
  <p class="eyebrow">Food safety</p>
  <h2>The temperature that matters</h2>
  <p class="safe-big">{item["safe"][0]}°F <span>({item["safe"][1]}°C)</span></p>
  <p><strong>{esc(item["safe_label"])}.</strong> {esc(item["safe_note"])}</p>
  <p class="small"><strong>Rest:</strong> {esc(item["rest"])}</p>
</section>"""
    else:
        safe_html = f"""<section class="safe-box">
  <p class="eyebrow">Food safety</p>
  <h2>How to know it's done</h2>
  <p>{esc(item["safe_note"])}</p>
  <p class="small"><strong>Rest / finish:</strong> {esc(item["rest"])}</p>
</section>"""

    # doneness table
    don_html = ""
    if item.get("doneness"):
        rows = ""
        for label, F, C, dlo, dhi in item["doneness"]:
            temp = f"{F}°F ({C}°C)" if F else "—"
            t = ""
            if dlo is not None:
                t = fmt_min(dlo) if dlo == dhi else f"{fmt_min(dlo)} – {fmt_min(dhi)}"
            rows += f"<tr><th>{esc(label)}</th><td>{temp}</td><td>{t}</td></tr>"
        don_html = f"""<section>
  <p class="eyebrow">Doneness</p>
  <h2>Doneness temperatures</h2>
  <table class="data"><thead><tr><th>Level</th><th>Centre temperature</th><th>Time (where it applies)</th></tr></thead>
  <tbody>{rows}</tbody></table>
</section>"""

    # static method table (SEO / no-JS)
    mrows = ""
    for _i, m in display_methods(item):
        if m["kind"] == "doneness":
            mrows += f'<tr><th>{esc(m["name"])}</th><td>—</td><td>See the doneness table</td><td>{esc(m.get("basis") or "")}</td></tr>'
        else:
            rlo, rhi = time_range(m)
            t = fmt_min(rlo) if rlo == rhi else f"{fmt_min(rlo)} – {fmt_min(rhi)}"
            mrows += (f'<tr><th>{esc(m["name"])}</th><td>{method_temp_label(m)}</td>'
                      f'<td>{t}</td><td>{esc(m.get("basis") or "")}</td></tr>')
    methods_table = f"""<section>
  <p class="eyebrow">All methods</p>
  <h2>All methods at a glance</h2>
  <table class="data"><thead><tr><th>Method</th><th>Temperature</th><th>Time</th><th>Basis</th></tr></thead>
  <tbody>{mrows}</tbody></table>
  <p class="small">Times are for the stated size and are a guide — the thermometer temperature is the rule. Sources: USDA / FoodSafety.gov (see <a href="/about/">About &amp; sources</a>).</p>
</section>"""

    tips_html = "".join(f'<div class="step">{esc(t)}</div>' for t in item["tips"])
    sibs = [s for s in BY_CAT[item["cat"]] if s["slug"] != slug][:6]
    rel = "".join(
        f'<a class="card" href="/{s["slug"]}/">{CARD_TILE}<span class="card-title">{esc(s["name"])}</span>'
        f'<span class="card-ex">{esc(s["blurb"])}</span><span class="card-go">Time &amp; temperature →</span></a>'
        for s in sibs)
    short = item["name"].split("(")[0].strip()
    # Query-led title: searchers ask "how long to cook X at 425" — add the
    # primary oven temperature when the first method IS that oven setting
    # (not a sear-then-roast or doneness method, where it would mislead).
    _oven = m0.get("tempF") and ("oven" in m0["name"].lower())
    _cand = f'How Long to Cook {short} at {m0["tempF"]}°F | CookTimes' if _oven else ""
    title = _cand if _cand and len(_cand) <= 60 else f"How Long to Cook {short} | CookTimes"
    if item["slug"] == "ham":
        safe_phrase = "reheat USDA-packaged ham to 140°F (60°C)"
    elif item["slug"] == "sausages":
        safe_phrase = "fresh pork sausages to USDA 160°F (71°C)"
    elif item["slug"] in ("boiled-eggs", "scrambled-eggs"):
        safe_phrase = f'USDA egg-dish minimum {item["safe"][0]}°F ({item["safe"][1]}°C)'
    elif item.get("safe"):
        safe_phrase = f'USDA safe minimum {item["safe"][0]}°F ({item["safe"][1]}°C)'
    else:
        safe_phrase = ""
    desc = fit_desc([
        f"{short}: {time_big}. {safe_phrase[0].upper() + safe_phrase[1:]}. Exact times and temperatures for every method, plus a calculator and preset timer." if safe_phrase else "",
        f"How long to cook {short.lower()}: {time_big}. {safe_phrase[0].upper() + safe_phrase[1:]}, every method timed, with a free calculator and preset kitchen timer." if safe_phrase else "",
        f"{short} cooking time {time_big} — {safe_phrase}. All methods, exact temperatures, calculator and preset timer, answer first." if safe_phrase else "",
        f"How long to cook {short.lower()}: {time_big}. Exact cooking times and temperatures for every method, plus a calculator, preset timer and tips that matter.",
        f"{short}: {time_big}. Exact cooking times and temperatures for every method, with a weight calculator, preset kitchen timer and honest doneness notes.",
    ])
    body = f"""
<section class="hero">
  <p class="kicker"><a href="/{item["cat"]}/">{esc(CAT_NAME[item["cat"]])}</a> · checked {CHECKED}</p>
  <h1>How long to cook <span>{esc(item["name"].lower())}</span></h1>
  <p class="lede">{esc(item["blurb"])}</p>
  <div class="answer-grid">{cells_html}</div>
  <p class="small">Times are a guide for the size stated — the thermometer is the rule. <a href="/safe-temperatures/">All USDA safe temperatures →</a></p>
</section>
<div class="ad-slot" data-slot="after-answer"></div>
{calc}
{af_html}
{frozen_html}{safe_html}
{don_html}
{methods_table}
<section class="band-tint">
  <p class="eyebrow">Tips</p>
  <h2>Tips that actually matter</h2>
  <div class="steps">{tips_html}</div>
</section>
<section>
  <p class="eyebrow">Questions</p>
  <h2>Common questions</h2>
  {faq_html(item["faqs"])}
</section>
<section>
  <p class="eyebrow">Related times</p>
  <h2>Related cooking times</h2>
  <div class="cards">{rel}</div>
</section>
<script type="application/json" id="item-data">{item_json(item)}</script>"""
    return page(title, desc, path, body,
                faq_ld(item["faqs"]) + howto_ld(item, time_big, hi)
                + app_ld(f'{item["name"]} cooking timer & calculator', path),
                crumb=(CAT_NAME[item["cat"]], f'/{item["cat"]}/'))


def item_card(it):
    lo, hi = default_range(it)
    t = fmt_min(lo) if lo == hi else f"{fmt_min(lo)} – {fmt_min(hi)}"
    temp = ""
    if it["methods"][0].get("tempF"):
        temp = f' · {it["methods"][0]["tempF"]}°F'
    elif it.get("safe"):
        temp = f' · to {it["safe"][0]}°F'
    return (f'<a class="card item-card" href="/{it["slug"]}/" data-search="{esc((it["name"] + " " + it["aka"] + " " + CAT_NAME[it["cat"]]).lower())}">'
            f'{CARD_TILE}<span class="card-title">{esc(it["name"])}</span>'
            f'<span class="card-time">{t}{temp}</span>'
            f'<span class="card-ex">{esc(it["blurb"])}</span>'
            f'<span class="card-go">Time, temperature &amp; timer →</span></a>')


# ------------------------------------------------------------ category hubs
def category_page(cat_key):
    name, blurb = CAT_NAME[cat_key], CAT_BLURB[cat_key]
    items = BY_CAT[cat_key]
    cards = "".join(item_card(it) for it in items)
    safe_rows = "".join(
        f'<tr><th>{esc(it["name"])}</th><td>{it["safe"][0]}°F ({it["safe"][1]}°C)</td><td>{esc(it["safe_label"])}</td></tr>'
        for it in items if it.get("safe"))
    safe_tbl = ""
    if safe_rows:
        safe_tbl = f"""<section class="band-tint">
  <p class="eyebrow">Food safety</p>
  <h2>Safe minimum temperatures — {esc(name)}</h2>
  <table class="data"><thead><tr><th>Food</th><th>USDA safe minimum</th><th>Applies to</th></tr></thead><tbody>{safe_rows}</tbody></table>
  <p class="small">Full chart: <a href="/safe-temperatures/">every USDA safe temperature</a>.</p>
</section>"""
    extra = ""
    if cat_key == "poultry":
        extra = ('<section><p class="eyebrow">From frozen</p><h2>Forgot to thaw the chicken breast?</h2>'
                 '<p>It can go straight from freezer to oven or air fryer — about 50% more time, same 165°F finish. '
                 '<a href="/frozen-chicken-breast/">Frozen chicken breast times by size →</a></p></section>')
    elif cat_key == "vegetables":
        extra = ('<section><p class="eyebrow">Question page</p><h2>How long do you boil potatoes?</h2>'
                 '<p>Cubed 10–15 minutes, baby 15–20, whole medium 20–30. '
                 '<a href="/boiled-potatoes/">Boiled potato times by cut →</a></p></section>')
    body = f"""
<section class="hero">
  <p class="kicker">Category</p>
  <h1>{esc(name)} <span>cooking times</span></h1>
  <p class="lede">{esc(blurb)} Every page gives the time, the temperature and a preset timer — no 1,500-word life story first.</p>
</section>
<section><div class="cards">{cards}</div></section>
{safe_tbl}{extra}"""
    return page(f"{name} Times & Temperatures | CookTimes",
                fit_desc([
                    f"How long to cook {name.lower()}: exact times, oven temperatures and USDA safe minimums for {len(items)} foods, each with a calculator and preset timer.",
                    f"{name} cooking times and temperatures for {len(items)} foods: exact times, USDA safe minimums, a calculator and a preset timer on every page, answer first.",
                ]),
                f"/{cat_key}/", body,
                itemlist_ld(f"{name} cooking times",
                            [(it["name"], f'/{it["slug"]}/') for it in items]))


# ------------------------------------------------------------ safe temperatures
USDA_CHART = [
    ("Poultry — whole, pieces & ground", "165°F", "74°C", "No rest required"),
    ("Ground beef, veal & lamb", "160°F", "71°C", "No rest required"),
    ("Beef, veal & lamb — steaks, roasts & chops", "145°F", "63°C", "Rest 3 minutes"),
    ("Pork — chops, roasts, tenderloin & fresh ham", "145°F", "63°C", "Rest 3 minutes"),
    ("Ground pork & fresh pork sausages", "160°F", "71°C", "Fresh poultry sausages: 165°F (74°C)"),
    ("Ham, precooked — reheating (USDA-inspected packaged)", "140°F", "60°C", "Other sources: reheat to 165°F"),
    ("Eggs", "Until yolk & white are firm", "—", "Egg dishes: 160°F (71°C)"),
    ("Fish & shellfish", "145°F", "63°C", "Or flesh opaque & flakes easily; shrimp until pearly & opaque"),
    ("Leftovers & casseroles", "165°F", "74°C", "Reheat once, until steaming"),
]

SAFE_FAQS = [
    ("What is the safe temperature for chicken?",
     "165°F (74°C) for all poultry — whole birds, pieces and ground — measured in the thickest part (the innermost thigh on a whole bird). USDA / FoodSafety.gov."),
    ("What temperature should ground beef be cooked to?",
     "160°F (71°C), with no exceptions and no rest needed. Ground beef is never safe at medium-rare temperatures — the surface bacteria have been mixed through the meat."),
    ("Is pork safe at 145°F?",
     "Yes. Since 2011 the USDA safe minimum for pork chops, roasts and tenderloin is 145°F (63°C) with a 3-minute rest. A blush of pink at that temperature is expected. Ground pork and fresh pork sausages are different: 160°F (71°C) — and fresh chicken or turkey sausages must reach 165°F (74°C)."),
    ("What does the UK Food Standards Agency say?",
     "The FSA standard is to cook food until it reaches 75°C at the core (or 70°C held for 2 minutes). Where the USDA and FSA figures differ slightly — 74°C vs 75°C for poultry — cooking to the higher figure satisfies both."),
    ("Where do I put the thermometer?",
     "In the thickest part of the food, away from bone, fat and gristle — bone conducts heat and reads high. For a whole bird, that's the innermost part of the thigh; for a roast, the centre of the thickest muscle."),
]


def safe_temps_page():
    rows = "".join(f"<tr><th>{a}</th><td><strong>{b}</strong></td><td>{c}</td><td>{d}</td></tr>"
                   for a, b, c, d in USDA_CHART)
    body = f"""
<section class="hero">
  <p class="kicker">The one page to bookmark</p>
  <h1>Safe cooking <span>temperatures</span></h1>
  <p class="lede">Every USDA safe minimum internal temperature, on one page — the chart behind every
  number on this site. Print it, stick it on the fridge, and let the thermometer settle every argument.</p>
</section>
<section>
  <table class="data temp-chart"><thead><tr><th>Food</th><th>USDA safe minimum (°F)</th><th>(°C)</th><th>Rest / notes</th></tr></thead>
  <tbody>{rows}</tbody></table>
  <p class="small">Source: FoodSafety.gov "Safe Minimum Internal Temperature Chart" (USDA / FSIS), checked {CHECKED}. Full sources on the <a href="/about/">About page</a>.</p>
</section>
<section class="safe-box">
  <p class="eyebrow">UK standard</p>
  <h2>UK readers — the FSA standard</h2>
  <p class="safe-big">75°C <span>core temperature</span></p>
  <p>The UK Food Standards Agency standard is to cook food until it reaches <strong>75°C</strong> at the
  core (or 70°C held for 2 minutes). Where USDA and FSA figures differ by a degree — poultry is 165°F = 74°C
  in the US chart — cooking to the higher figure satisfies both systems.</p>
</section>
<section class="band-tint">
  <p class="eyebrow">Technique</p>
  <h2>How to take a temperature properly</h2>
  <div class="steps">
    <div class="step"><strong>Thickest part</strong>Push the probe into the centre of the thickest muscle — not near the surface, not in a pocket of fat.</div>
    <div class="step"><strong>Mind the bone</strong>Bone conducts heat and reads several degrees high. If you touch bone, pull back a few millimetres.</div>
    <div class="step"><strong>Check more than one spot</strong>On a whole bird: innermost thigh, thickest breast, and the centre of any stuffing. All three must pass.</div>
    <div class="step"><strong>Read it before it leaves the heat</strong>Check the temperature in the thickest part before removing food from the heat, then give whole-muscle beef, pork and lamb their 3-minute rest. Carryover adds a few degrees to large roasts as they sit — it is a bonus, never a substitute for reaching the minimum.</div>
  </div>
</section>
<section>
  <p class="eyebrow">Questions</p>
  <h2>Common questions</h2>
  {faq_html(SAFE_FAQS)}
</section>"""
    return page("Safe Cooking Temperatures Chart (USDA) | CookTimes",
                "The complete USDA safe minimum internal temperature chart: chicken 165°F, ground beef 160°F, pork 145°F, fish 145°F — plus the UK FSA 75°C standard.",
                "/safe-temperatures/", body, faq_ld(SAFE_FAQS))


# ------------------------------------------------------------ air fryer pages
def af_rows():
    out = []
    for it in ITEMS:
        kind = it.get("airfryer")
        m0 = it["methods"][0]
        if kind == "native":
            for m in it["methods"]:
                if "air fryer" in m["name"].lower():
                    lo, hi = time_range(m)
                    out.append((it, m["tempF"], m["tempC"], lo, hi, m.get("basis") or "", "Tested method"))
        elif kind == "auto" and m0.get("tempC"):
            lo, hi = time_range(m0)
            af = af_convert(m0, lo, hi)
            out.append((it, af["tempF"], af["tempC"], af["lo"], af["hi"], m0.get("basis") or "", "Rule-of-thumb conversion"))
    return out


def af_times_page():
    rows = "".join(
        f'<tr><th><a href="/{it["slug"]}/">{esc(it["name"])}</a></th><td>{tf}°F ({tc}°C)</td>'
        f'<td>{fmt_min(lo) if lo == hi else fmt_min(lo) + " – " + fmt_min(hi)}</td><td>{esc(basis)}</td><td>{how}</td></tr>'
        for it, tf, tc, lo, hi, basis, how in af_rows())
    body = f"""
<section class="hero">
  <p class="kicker">Air Fryer</p>
  <h1>Air fryer <span>times &amp; temperatures</span></h1>
  <p class="lede">Every food on this site that air-fries well, with its temperature and time. Conversions use the
  standard rule of thumb — <strong>20°C lower and about 25% less time than the oven</strong> — and are labelled as
  conversions; foods with a tested air fryer method say so. When in doubt, the internal temperature rules still apply.</p>
</section>
<section>
  <table class="data"><thead><tr><th>Food</th><th>Air fryer temp</th><th>Time</th><th>Basis</th><th>Source</th></tr></thead>
  <tbody>{rows}</tbody></table>
  <p class="small">Need a food that isn't listed? Convert any oven recipe with the <a href="/air-fryer-converter/">air fryer converter</a>.
  Cooking from frozen? <a href="/frozen-chicken-breast/">Frozen chicken breast times by size →</a></p>
</section>"""
    return page("Air Fryer Times & Temperatures Chart | CookTimes",
                "Air fryer cooking times and temperatures for chicken, salmon, vegetables and more — tested methods plus rule-of-thumb conversions (20°C lower, 25% less time).",
                "/air-fryer-times/", body,
                itemlist_ld("Air fryer times & temperatures",
                            list({it["slug"]: (it["name"], f'/{it["slug"]}/')
                                  for it, *_ in af_rows()}.values())))


def af_converter_page():
    std = [250, 300, 325, 350, 375, 400, 425, 450]
    rows = ""
    for f in std:
        c = oven_c(f)
        afc = c - 20
        aff = rhu(afc * 9 / 5 + 32)
        rows += f"<tr><th>{f}°F ({c}°C)</th><td><strong>{aff}°F ({afc}°C)</strong></td><td>30 min → {fmt_min(30 * 0.75)}</td><td>60 min → {fmt_min(60 * 0.75)}</td></tr>"
    body = f"""
<section class="hero">
  <p class="kicker">Air Fryer Converter</p>
  <h1>Oven → air fryer <span>converter</span></h1>
  <p class="lede">Type any oven temperature and time; get the air fryer setting. The rule of thumb used across
  the industry: <strong>lower the temperature by 20°C (36°F) and cut the time by about 25%</strong> — then check a
  few minutes early, because air fryers vary.</p>
</section>
<section class="tool" id="converter">
  <div class="filters">
    <label class="fld">Oven temperature <input type="number" data-af-temp value="400" min="150" max="550"></label>
    <label class="fld">Unit <select data-af-unit><option value="F" selected>°F</option><option value="C">°C</option></select></label>
    <label class="fld">Oven time (minutes) <input type="number" data-af-time value="30" min="1" max="600"></label>
  </div>
  <p class="calc-out">Air fryer: <strong data-af-out>—</strong></p>
  <p class="small">Rule of thumb, not a guarantee: air fryer models differ, and dense foods (thick roasts, whole birds) belong in the oven. The food's safe internal temperature never changes — see the <a href="/safe-temperatures/">chart</a>.</p>
</section>
<section class="band-tint">
  <p class="eyebrow">Reference</p>
  <h2>Standard conversions</h2>
  <table class="data"><thead><tr><th>Oven</th><th>Air fryer</th><th>Time example</th><th>Time example</th></tr></thead>
  <tbody>{rows}</tbody></table>
</section>"""
    return page("Air Fryer Converter — Oven to Air Fryer | CookTimes",
                "Convert any oven recipe to air fryer settings: 20°C lower and about 25% less time. Free instant converter plus the standard conversion chart.",
                "/air-fryer-converter/", body, app_ld("Air Fryer Converter", "/air-fryer-converter/"))


# ------------------------------------------------------------ question pages
# Frozen chicken breast (16 Dec 2026 slot; mined question 5) and boiled
# potatoes (11 Dec question page, integrated into the generator 16 Dec so a
# rebuild cannot orphan it or drop it from the sitemap). One data dict per
# page feeds both the printed table and the picker, so they cannot disagree.
FROZEN_SIZES = [
    ("small", "Small — 5–6 oz (140–170 g), about ¾ inch thick"),
    ("typical", "Typical — 6–8 oz (170–225 g), about 1 inch thick"),
    ("large", "Large — 9–10 oz (255–285 g), about 1¼ inches thick"),
]
FROZEN_TIMES = {
    "oven": {"label": "Oven at 400°F (200°C)", "small": (28, 35), "typical": (32, 40), "large": (40, 50),
             "note": "Single layer on a lined tray, uncovered. Start checking the temperature at the low end of the range."},
    "airfryer": {"label": "Air fryer at 375°F (190°C)", "small": (18, 22), "typical": (20, 25), "large": (25, 30),
                 "note": "Single layer, flip halfway. Season after about 5 minutes, once the surface has thawed enough for oil and spices to stick."},
}

FROZEN_FAQS = [
    ("Can you cook chicken breast from frozen?",
     "Yes. The USDA says poultry can be cooked from frozen — allow about 50% more cooking time than thawed, and cook to 165°F (74°C) in the thickest part either way. Cook individually frozen pieces in a single layer, not a solid frozen lump, and never put frozen chicken in a slow cooker: it heats too slowly."),
    ("How long does frozen chicken breast take in the oven?",
     "At 400°F (200°C): about 28–35 minutes for a small 5–6 oz breast, 32–40 minutes for a typical 6–8 oz breast, and 40–50 minutes for a large 9–10 oz breast. These are estimates — start checking with a thermometer at the low end and pull each breast at 165°F (74°C)."),
    ("How long does frozen chicken breast take in an air fryer?",
     "At 375°F (190°C), flipped halfway: about 18–22 minutes for a small 5–6 oz breast, 20–25 minutes for a typical 6–8 oz breast, and 25–30 minutes for a large 9–10 oz breast. Air fryers vary more than ovens, so check early; 165°F (74°C) in the thickest part is the finish."),
    ("Is it better to thaw chicken breast first?",
     "For seasoning and even cooking, yes — thawed breast browns better and takes marinades. From frozen is the safe weeknight rescue: the outside can dry a little before the centre reaches 165°F, so rest it 5 minutes and slice against the grain."),
    ("What temperature should frozen chicken breast reach?",
     "165°F (74°C) in the thickest part — the USDA safe minimum for all poultry, frozen start or not. Colour and clear juices are not reliable; use a thermometer and check every breast, because sizes differ."),
]


def frozen_chicken_page():
    rows = ""
    for key, _label in FROZEN_SIZES:
        o = FROZEN_TIMES["oven"][key]
        a = FROZEN_TIMES["airfryer"][key]
        rows += (f"<tr><th>{_label}</th><td><strong>{o[0]}–{o[1]} min</strong></td>"
                 f"<td><strong>{a[0]}–{a[1]} min</strong></td></tr>")
    picker_data = {mk: {sk: list(FROZEN_TIMES[mk][sk]) for sk, _ in FROZEN_SIZES}
                   for mk in FROZEN_TIMES}
    size_opts = "".join(f'<option value="{k}"{" selected" if k == "typical" else ""}>{v}</option>'
                        for k, v in FROZEN_SIZES)
    body = f"""
<section class="hero">
  <p class="kicker"><a href="/poultry/">Poultry</a> · checked 16 December 2026</p>
  <h1>How long to cook <span>frozen chicken breast</span></h1>
  <p class="lede">Straight from the freezer is safe — the USDA allows it. Allow about <strong>50% more
  time</strong> than thawed and finish at the same <strong>165°F (74°C)</strong> in the thickest part.
  A typical 6–8 oz frozen breast takes <strong>32–40 minutes in a 400°F (200°C) oven</strong> or
  <strong>20–25 minutes in a 375°F (190°C) air fryer</strong>.</p>
  <div class="answer-grid">
    <div class="answer-cell"><span class="answer-label">Oven 400°F (200°C)</span><span class="answer-big">32–40 min</span><span class="answer-sub">typical 6–8 oz frozen breast</span></div>
    <div class="answer-cell"><span class="answer-label">Air fryer 375°F (190°C)</span><span class="answer-big">20–25 min</span><span class="answer-sub">typical 6–8 oz, flip halfway</span></div>
    <div class="answer-cell"><span class="answer-label">Safe minimum (USDA)</span><span class="answer-big">165°F</span><span class="answer-sub">74°C internal — thermometer in the thickest part</span></div>
  </div>
  <p class="small">Times are estimates for the size stated — thickness matters more than weight, and the thermometer is the rule. <a href="/safe-temperatures/">All USDA safe temperatures →</a></p>
</section>
<div class="ad-slot" data-slot="after-answer"></div>
<section class="tool" id="frozen-picker">
  <p class="eyebrow">Picker</p>
  <h2>Your breast, your method</h2>
  <div class="filters">
    <label class="fld">Method <select data-frozen-method>
      <option value="oven" selected>Oven at 400°F (200°C)</option>
      <option value="airfryer">Air fryer at 375°F (190°C)</option>
    </select></label>
    <label class="fld">Breast size <select data-frozen-size>{size_opts}</select></label>
  </div>
  <p class="calc-out" data-frozen-out role="status">Oven at 400°F (200°C): <strong>32–40 minutes</strong> for a typical 6–8 oz frozen breast. Start checking at 32 minutes; done at 165°F (74°C) in the thickest part, then rest 5 minutes.</p>
  <p class="small">{FROZEN_TIMES["oven"]["note"]} {FROZEN_TIMES["airfryer"]["note"]}</p>
  <div class="timer-row">
    <button type="button" class="btn ghost" data-frozen-copy>Copy this answer</button>
    <button type="button" class="btn ghost" onclick="window.print()">Print the chart</button>
    <span class="small" data-frozen-status role="status"></span>
  </div>
  <p class="small">Free · No sign-up · Runs on your device — nothing you pick is sent anywhere.</p>
</section>
<section>
  <p class="eyebrow">The chart</p>
  <h2>Frozen chicken breast times by size</h2>
  <table class="data"><thead><tr><th>Breast size (boneless, skinless, frozen solid)</th><th>Oven 400°F (200°C)</th><th>Air fryer 375°F (190°C)</th></tr></thead>
  <tbody>{rows}</tbody></table>
  <p class="small">How these were set: the USDA from-frozen rule (about 50% longer than thawed) applied to this
  site's thawed chicken breast times, cross-checked against published frozen-breast charts on 16 December 2026.
  Ovens and air fryers vary — the ranges are a starting point, and 165°F (74°C) is the finish line. Thawed instead?
  <a href="/chicken-breast/">Chicken breast times at 350–425°F →</a></p>
</section>
<section class="safe-box">
  <p class="eyebrow">Food safety</p>
  <h2>The rules that make from-frozen safe</h2>
  <p class="safe-big">165°F <span>(74°C)</span></p>
  <p><strong>USDA safe minimum — all poultry, frozen start or not.</strong> Cook individually frozen pieces in a
  single layer with space around them — never a solid lump of breasts frozen together, and never frozen chicken
  in a slow cooker, which heats too slowly. Check every breast with a thermometer and pull each one as it hits
  165°F; rest 5 minutes before slicing.</p>
</section>
<section class="band-tint">
  <p class="eyebrow">Honest limits</p>
  <h2>What from-frozen does worse</h2>
  <div class="steps">
    <div class="step"><strong>Seasoning slides off ice</strong>Oil and spices will not stick to a frozen surface. Cook about 5 minutes first, then oil and season — in the air fryer and the oven alike.</div>
    <div class="step"><strong>The outside dries first</strong>The surface spends longer at cooking temperature while the centre thaws. A 5-minute rest and slicing against the grain win most of the juiciness back.</div>
    <div class="step"><strong>No marinade, no brine</strong>From-frozen is a rescue, not the best version. With 30 minutes' notice, thaw in cold water and use the <a href="/chicken-breast/">thawed times</a> instead.</div>
  </div>
</section>
<section>
  <p class="eyebrow">Questions</p>
  <h2>Common questions</h2>
  {faq_html(FROZEN_FAQS)}
</section>
<section>
  <p class="eyebrow">Related times</p>
  <h2>Related cooking times</h2>
  <div class="cards">
    <a class="card" href="/chicken-breast/">{CARD_TILE}<span class="card-title">Chicken Breast (Thawed)</span><span class="card-ex">18–22 min at 425°F, plus the full 350–425°F ladder and preset timer.</span><span class="card-go">Time, temperature &amp; timer →</span></a>
    <a class="card" href="/air-fryer-times/">{CARD_TILE}<span class="card-title">Air Fryer Times</span><span class="card-ex">Every food that air-fries well, with its temperature and time.</span><span class="card-go">The full chart →</span></a>
    <a class="card" href="/safe-temperatures/">{CARD_TILE}<span class="card-title">Safe Temperatures</span><span class="card-ex">The USDA chart behind every number on this site.</span><span class="card-go">The full chart →</span></a>
  </div>
</section>
<script>
(function () {{
  var DATA = {json.dumps(picker_data)};
  var LABELS = {json.dumps({k: v["label"] for k, v in FROZEN_TIMES.items()})};
  var SIZES = {json.dumps({k: v.split(" — ")[0].lower() for k, v in FROZEN_SIZES})};
  var method = document.querySelector("[data-frozen-method]");
  var size = document.querySelector("[data-frozen-size]");
  var out = document.querySelector("[data-frozen-out]");
  var status = document.querySelector("[data-frozen-status]");
  function render() {{
    var r = DATA[method.value][size.value];
    out.innerHTML = LABELS[method.value] + ": <strong>" + r[0] + "–" + r[1] +
      " minutes</strong> for a " + SIZES[size.value] +
      " frozen breast. Start checking at " + r[0] +
      " minutes; done at 165°F (74°C) in the thickest part, then rest 5 minutes.";
  }}
  method.addEventListener("change", render);
  size.addEventListener("change", render);
  document.querySelector("[data-frozen-copy]").addEventListener("click", function () {{
    var text = out.textContent.trim() + " (CookTimes frozen chicken breast chart)";
    if (navigator.clipboard && navigator.clipboard.writeText) {{
      navigator.clipboard.writeText(text).then(function () {{ status.textContent = "Copied."; }},
        function () {{ status.textContent = "Copy failed — select the text above instead."; }});
    }} else {{ status.textContent = "Copy is not available in this browser — select the text above instead."; }}
  }});
  render();
}})();
</script>"""
    return page("How Long to Cook Frozen Chicken Breast | CookTimes",
                "Frozen chicken breast times for oven and air fryer by size: about 32–40 minutes at 400°F or 20–25 minutes at 375°F air fryer, to USDA 165°F. Free picker.",
                "/frozen-chicken-breast/", body,
                faq_ld(FROZEN_FAQS) + app_ld("Frozen chicken breast time picker", "/frozen-chicken-breast/"),
                crumb=("Poultry", "/poultry/"))


BOILED_POTATO_FAQS = [
    ("How long do you boil cubed potatoes?",
     "10–15 minutes in simmering salted water, until a fork slides in easily."),
    ("How long do you boil baby potatoes?",
     "15–20 minutes whole; halve any that are much larger than the rest so they finish together."),
    ("How long do you boil whole potatoes?",
     "20–30 minutes for medium potatoes, starting in cold salted water. Large ones can take 30–40 minutes."),
    ("How do I know boiled potatoes are done?",
     "A fork or knife tip slides into the centre with slight resistance and no crunch. If it falls apart, it went too far for salad — use it for mash."),
]


def boiled_potatoes_page():
    body = f"""
<section class="hero">
  <p class="kicker"><a href="/vegetables/">Vegetables</a> · checked {CHECKED}</p>
  <h1>How long do you <span>boil potatoes?</span></h1>
  <p class="lede">It depends on size and cut. <strong>Cubed potatoes take 10–15 minutes, baby potatoes
  15–20, and whole medium potatoes 20–30 minutes</strong> in simmering water. The fork test beats the
  clock: a fork should slide in with slight resistance.</p>
</section>
<div class="ad-slot" data-slot="after-answer"></div>
<section>
  <p class="eyebrow">The chart</p>
  <h2>Boiled potato times by cut</h2>
  <table class="data"><thead><tr><th>Cut</th><th>Time in simmering water</th><th>Notes</th></tr></thead>
  <tbody>
    <tr><th>Cubed (2–3 cm)</th><td><strong>10–15 min</strong></td><td>Best for mash and potato salad</td></tr>
    <tr><th>Baby / new potatoes, whole</th><td><strong>15–20 min</strong></td><td>Keep skins on; halve large ones</td></tr>
    <tr><th>Whole medium potatoes</th><td><strong>20–30 min</strong></td><td>Start in cold salted water for even cooking</td></tr>
    <tr><th>Whole large potatoes</th><td><strong>30–40 min</strong></td><td>Consider cubing instead — faster and even</td></tr>
  </tbody></table>
</section>
<section class="band-tint">
  <p class="eyebrow">Technique</p>
  <h2>How to boil potatoes well</h2>
  <div class="steps">
    <div class="step"><strong>Start whole potatoes cold</strong>Whole potatoes go into cold salted water so outside and centre finish together; cubed potatoes can start in hot water.</div>
    <div class="step"><strong>Simmer, do not hard-boil</strong>Violent boiling breaks the edges. A gentle simmer keeps cubes intact for salad.</div>
    <div class="step"><strong>Steam-dry after draining</strong>Drain and let them steam dry for a minute before mashing or dressing — watery potatoes make watery mash.</div>
    <div class="step"><strong>Check early</strong>Times shift with altitude and potato variety; start checking 3 minutes before the low end of the range.</div>
  </div>
  <p>Baking instead? See <a href="/baked-potato/">baked potato times</a>. Eggs for the salad:
  <a href="/boiled-eggs/">boiled eggs, soft to hard</a>.</p>
</section>
<section>
  <p class="eyebrow">Questions</p>
  <h2>Questions, answered</h2>
  {faq_html(BOILED_POTATO_FAQS)}
</section>
<section>
  <p class="eyebrow">Related times</p>
  <h2>Related cooking times</h2>
  <div class="cards">
    <a class="card" href="/baked-potato/">{CARD_TILE}<span class="card-title">Baked Potato</span><span class="card-ex">45–60 minutes at 400°F, and 205–210°F inside is the fluffy guarantee.</span><span class="card-go">Time, temperature &amp; timer →</span></a>
    <a class="card" href="/boiled-eggs/">{CARD_TILE}<span class="card-title">Boiled Eggs</span><span class="card-ex">Soft 6, jammy 7–8, firm 9–10, hard 11–12 minutes.</span><span class="card-go">Time, temperature &amp; timer →</span></a>
    <a class="card" href="/chicken-breast/">{CARD_TILE}<span class="card-title">Chicken Breast</span><span class="card-ex">The 350–425°F ladder, calculator and preset timer.</span><span class="card-go">Time, temperature &amp; timer →</span></a>
    <a class="card" href="/meal-planner/">{CARD_TILE}<span class="card-title">Meal Timeline Planner</span><span class="card-ex">Every dish ready at the same serving time, planned backwards.</span><span class="card-go">Plan the meal →</span></a>
  </div>
</section>"""
    return page("How Long to Boil Potatoes — Cubed, Baby & Whole | CookTimes",
                "How long to boil potatoes: cubed 10–15 minutes, baby potatoes 15–20, whole medium 20–30 in simmering water — plus the fork test and how to boil them well.",
                "/boiled-potatoes/", body, faq_ld(BOILED_POTATO_FAQS),
                crumb=("Vegetables", "/vegetables/"))


# ------------------------------------------------------------ home / about / privacy / 404
HOME_FAQS = [
    ("Why does every site bury the cooking time under a life story?",
     "Because recipe blogs are paid by the pageview and the scroll. CookTimes is built the other way: the time and temperature are the first thing on the page, in the biggest type — the story, if you want it, is underneath."),
    ("Are these temperatures official?",
     "Yes. Every safe minimum on this site is the USDA / FoodSafety.gov published figure, and the About page links the sources. Where chefs commonly serve food below the official minimum (a medium-rare steak), both numbers are shown and only the official one is labelled 'safe'."),
    ("Do I really need a thermometer?",
     "For meat, yes — it is the only way to know. Colour, clear juices and 'it feels firm' all fail regularly. A basic digital probe costs less than one ruined roast."),
    ("Does the timer work if I leave the page open in a tab?",
     "Yes — it runs in this tab and beeps when it finishes. Keep the tab open; if your phone sleeps the tab for a long time, any browser timer can drift, so for a 4-hour brisket use the oven's own timer as a backup."),
]


QA10 = [
    ("How long does frozen chicken breast take?",
     "A typical 6–8 oz frozen breast: 32–40 minutes in a 400°F (200°C) oven or 20–25 minutes in a 375°F (190°C) air fryer, flipped halfway — done at 165°F (74°C) in the thickest part. The USDA allows cooking poultry from frozen with about 50% more time."),
    ("How long to bake chicken breast at 350°F, 375°F, 400°F and 425°F?",
     "For an 8 oz (225 g) boneless, skinless breast: 28–34 minutes at 350°F, 25–30 at 375°F, 21–26 at 400°F and 18–22 at 425°F — every temperature finishes at 165°F (74°C) in the thickest part."),
    ("How long do you boil potatoes?",
     "Cubed potatoes 10–15 minutes, baby potatoes 15–20 whole, and whole medium potatoes 20–30 minutes in simmering water. A fork sliding in with slight resistance beats the clock."),
    ("What temperature is chicken done at?",
     "165°F (74°C) in the thickest part — the USDA safe minimum for all poultry. Ground beef is 160°F (71°C); pork chops and steak are 145°F (63°C) with a 3-minute rest."),
]

POPULAR = ["boiled-eggs", "chicken-breast", "turkey", "whole-chicken", "steak", "salmon", "baked-potato", "pork-chops"]


def home_page():
    pop = "".join(item_card(BY_SLUG[s]) for s in POPULAR)
    all_cards = "".join(item_card(it) for it in ITEMS)
    cat_cards = "".join(
        f'<a class="card" href="/{k}/">{CARD_TILE}<span class="card-title">{esc(n)}</span>'
        f'<span class="card-ex">{esc(b)}</span><span class="card-go">{len(BY_CAT[k])} foods →</span></a>'
        for k, n, b in CATS)
    chart_rows = "".join(f"<tr><th>{a}</th><td><strong>{b}</strong></td><td>{c}</td></tr>" for a, b, c, _ in USDA_CHART[:6])
    # Hero product panel: chicken breast's REAL answer, from the same data
    # its own page renders (default_range + methods + USDA safe minimum).
    cb = BY_SLUG["chicken-breast"]
    cbm = cb["methods"][0]
    cb_lo, cb_hi = default_range(cb)
    cb_time = fmt_min(cb_lo) if cb_lo == cb_hi else f"{fmt_min(cb_lo)} – {fmt_min(cb_hi)}"
    cb_tabs = "".join(
        f'<span class="tab{" active" if i == 0 else ""}">{esc(m["name"])}</span>'
        for i, m in display_methods(cb))
    cb_cells = (
        f'<div class="answer-cell"><span class="answer-label">Time</span>'
        f'<span class="answer-big">{cb_time}</span>'
        f'<span class="answer-sub">{esc(cbm["name"])} — {esc(cbm.get("basis") or "")}</span></div>'
        f'<div class="answer-cell"><span class="answer-label">Cook at</span>'
        f'<span class="answer-big">{cbm["tempF"]}°F</span>'
        f'<span class="answer-sub">{cbm["tempC"]}°C — {esc(cbm["name"].split("—")[0].strip())}</span></div>'
        f'<div class="answer-cell"><span class="answer-label">Safe minimum (USDA)</span>'
        f'<span class="answer-big">{cb["safe"][0]}°F</span>'
        f'<span class="answer-sub">{cb["safe"][1]}°C internal — thermometer in the thickest part</span></div>')
    body = f"""
<section class="hero hero-band">
  <p class="eyebrow eyebrow-light">Free · No sign-up · The answer first</p>
  <h1>How long do I cook it? <span>Answered in seconds.</span></h1>
  <p class="lede">Pick a food and get the time, the temperature and a timer that starts preset —
  for {N_ITEMS} everyday foods, with every safe temperature taken straight from USDA guidance.
  No 1,500-word life story before the answer. The answer <em>is</em> the page.</p>
  <div class="finder-panel">
    <label class="fld fld-big">What are you cooking?
      <input type="text" data-finder placeholder="e.g. chicken breast, turkey, boiled eggs…" autocomplete="off">
    </label>
    <p class="dict-status" data-finder-status role="status"></p>
  </div>
  <div class="hero-panel">
    <p class="hero-panel-name">Chicken breast <span>— a real answer, exactly as its page gives it</span></p>
    <div class="method-tabs">{cb_tabs}</div>
    <div class="answer-grid">{cb_cells}</div>
    <p class="small">Every food page opens with its answer in this form. <a href="/chicken-breast/">Open chicken breast for the calculator &amp; preset timer →</a></p>
  </div>
</section>
<section class="after-hero">
  <div class="proof-row">
    <div class="stat"><span class="stat-num">{N_ITEMS}</span><span class="stat-label">foods — time, temperature &amp; a preset timer on every page</span></div>
    <div class="stat"><span class="stat-num">165°F</span><span class="stat-label">USDA safe minimum for poultry — every safe temperature is the published USDA figure</span></div>
    <div class="stat"><span class="stat-num">75°C</span><span class="stat-label">UK FSA core-temperature standard, shown alongside the USDA chart</span></div>
    <div class="stat"><span class="stat-num">{CHECKED}</span><span class="stat-label">facts last checked against USDA / FoodSafety.gov guidance</span></div>
  </div>
  <p class="eyebrow">Meal planner</p>
  <h2>Cooking more than one thing? Plan the whole meal</h2>
  <p class="lede">Three dishes are already ticked below — set your serving time and watch the schedule
  build itself backwards, so everything is ready together. <a href="/meal-planner/">Open the full meal planner →</a></p>
</section>
{planner_tool_html()}
<section class="band-tint">
  <p class="eyebrow">Most searched</p>
  <h2>The answers people ask for most</h2>
  <div class="cards">{pop}</div>
</section>
<section>
  <p class="eyebrow">Categories</p>
  <h2>Browse by category</h2>
  <div class="cards">{cat_cards}</div>
</section>
<section class="band-tint">
  <p class="eyebrow">Food safety</p>
  <h2>The safe temperatures (USDA)</h2>
  <table class="data temp-chart"><thead><tr><th>Food</th><th>Safe minimum (°F)</th><th>(°C)</th></tr></thead>
  <tbody>{chart_rows}</tbody></table>
  <p><a href="/safe-temperatures/">The full chart, including the UK FSA 75°C standard →</a></p>
</section>
<section>
  <p class="eyebrow">Full index</p>
  <h2>Every food, A–Z</h2>
  <div class="cards" data-finder-grid>{all_cards}</div>
</section>
<section class="band-tint">
  <p class="eyebrow">Honest answers</p>
  <h2>Questions, answered honestly</h2>
  {faq_html(HOME_FAQS)}
</section>
<section>
  <p class="eyebrow">Quick answers</p>
  <h2>Answer in 10 seconds</h2>
  {faq_html(QA10)}
  <p class="small">Free · No sign-up · Runs on your device. Full charts:
  <a href="/frozen-chicken-breast/">frozen chicken breast</a> ·
  <a href="/chicken-breast/">chicken breast 350–425°F</a> ·
  <a href="/boiled-potatoes/">boiled potatoes</a> ·
  <a href="/safe-temperatures/">safe temperatures</a> ·
  <a href="/meal-planner/">meal timeline planner</a></p>
</section>"""
    return page("CookTimes — Cooking Times & Temperatures",
                f"How long to cook it, and at what temperature: {N_ITEMS} foods with exact times, USDA safe temperatures, a calculator and a preset timer on every page.",
                "/", body, faq_ld(HOME_FAQS + QA10) + app_ld("CookTimes", "/"))


def about_page():
    body = f"""
<section class="hero"><h1>About <span>CookTimes</span></h1></section>
<section>
<p>CookTimes exists because "how long to boil eggs" — one of the most-asked questions on Google — is
answered by the internet with 1,500-word essays about grandma's kitchen. The answer is 6 to 12 minutes
depending on the yolk you want. This site puts that answer first, in the biggest type on the page, and
keeps the detail underneath for anyone who wants it.</p>
<h2>Where the numbers come from</h2>
<ul class="notes">
<li><strong>Safe minimum internal temperatures</strong> — the FoodSafety.gov "Safe Minimum Internal Temperature Chart" (USDA / Food Safety and Inspection Service): poultry 165°F, ground meats 160°F, whole-muscle beef, pork and lamb 145°F with a 3-minute rest, fish 145°F, egg dishes 160°F, reheated precooked ham 140°F. Checked {CHECKED}.</li>
<li><strong>Roasting times</strong> — USDA/FSIS published roasting charts (including the whole-turkey table used on the turkey page) and the long-standard published per-pound and per-inch rules for each cut.</li>
<li><strong>UK guidance</strong> — the Food Standards Agency's core-temperature standard (75°C, or 70°C held for 2 minutes), shown alongside the USDA figures wherever they differ.</li>
<li><strong>Air fryer conversions</strong> — the widely used rule of thumb (20°C lower, about 25% less time than the oven method), always labelled as a rule of thumb, never as tested data.</li>
</ul>
<h2>How we handle chef temperatures</h2>
<p>Restaurants serve steak at 130°F and salmon at 120°F, and cooks search for those numbers. We show
them — clearly labelled "chef preference" — next to the official USDA minimum, and only the official
figure is ever called "safe". You get the whole truth and can choose like an adult.</p>
<h2>What this site does not do</h2>
<p>CookTimes is a cooking-times and food-safety reference. It covers foods and plain cooking methods —
times, temperatures, doneness. It does not publish alcohol-based recipes, wine pairings or cocktail
content. Pork appears only where its safety data belongs in a general cooking reference (times and
temperatures), because a cook who is cooking it deserves the correct safe numbers.</p>
<h2>The rule of the site</h2>
<p>Times are guides for the size stated on each page. Ovens lie; thermometers don't. When the clock
and the thermometer disagree, believe the thermometer.</p>
<p class="small">Facts checked {CHECKED}.</p>
</section>"""
    return page("About CookTimes — Sources & Standards",
                "CookTimes sources: USDA and FoodSafety.gov safe minimum temperatures, USDA roasting charts, the UK FSA 75°C standard, and how chef temperatures are labelled.",
                "/about/", body)


def privacy_page():
    body = """
<section class="hero"><h1>Privacy</h1></section>
<section>
<p>Every tool on CookTimes — the calculators, the converters, the timers and the meal planner — runs
entirely in your browser. Nothing you type (a weight, a temperature, a time) is sent to a server,
logged, or shared. Meal plans you save are stored only in your own browser (localStorage) on this
device, and you can delete them there at any time. There is no account and we ask for no personal
details. This site may show ads served by Adsterra; when ads are shown, ad partners may use cookies to show and measure them.</p>
</section>"""
    return page("Privacy — CookTimes",
                "CookTimes calculators, converters, timers and the meal planner run in your browser. Nothing you type is sent anywhere, and there is no account to make.",
                "/privacy/", body)


def not_found():
    return head("Page not found — CookTimes", "That page is not here.", "/404.html", noindex=True) + """
<section class="hero"><h1>404 — <span>that one's not on the menu</span></h1>
<p class="lede">The page does not exist, but the answer to your cooking question probably does:</p>
<p><a class="btn" href="/">Find a cooking time</a></p></section>""" + foot()


PAGES = {}
PAGES["index.html"] = home_page()
for _it in ITEMS:
    PAGES[f'{_it["slug"]}/index.html'] = item_page(_it)
for _k, _n, _b in CATS:
    PAGES[f"{_k}/index.html"] = category_page(_k)
PAGES["meal-planner/index.html"] = planner_page()
PAGES["safe-temperatures/index.html"] = safe_temps_page()
PAGES["air-fryer-times/index.html"] = af_times_page()
PAGES["air-fryer-converter/index.html"] = af_converter_page()
PAGES["frozen-chicken-breast/index.html"] = frozen_chicken_page()
PAGES["boiled-potatoes/index.html"] = boiled_potatoes_page()
PAGES["about/index.html"] = about_page()
PAGES["privacy/index.html"] = privacy_page()
PAGES["404.html"] = not_found()


def build():
    import re
    _titles = {}
    for _rel, _h in PAGES.items():
        _m = re.search(r"<title>(.*?)</title>", _h)
        _titles[_rel] = _m.group(1) if _m else _rel
    _order = [_r for _r in PAGES if _r not in ("index.html", "404.html")]
    for rel, html in PAGES.items():
        if rel not in ("index.html", "404.html") and "Related pages" not in html and "Related cooking times" not in html:
            _idx = _order.index(rel)
            _picks = [_order[(_idx + _k) % len(_order)] for _k in range(1, len(_order))][:5]
            _links = "".join(
                f'<li><a href="/{_pp.replace("index.html", "")}">{_titles[_pp].split(" — ")[0].split(" | ")[0]}</a></li>'
                for _pp in _picks)
            _block = f'<section><h2>Related pages</h2><ul class="notes">{_links}</ul></section>\n'
            html = html.replace('<div class="ad-slot" data-slot="page-bottom"></div>',
                                _block + '<div class="ad-slot" data-slot="page-bottom"></div>', 1)
        path = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
    urls = [BASE + ("/" if rel == "index.html" else "/" + rel.replace("index.html", "")) for rel in PAGES if rel != "404.html"]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{u}</loc><lastmod>2026-12-16</lastmod></url>" for u in sorted(urls)]
    sm.append("</urlset>")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(sm) + "\n")
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    with open(os.path.join(ROOT, INDEXNOW_KEY + ".txt"), "w", encoding="utf-8") as f:
        f.write(INDEXNOW_KEY + "\n")
    manifest = {"name": "Cooking Times", "short_name": "CookTimes", "start_url": "/",
                "display": "standalone", "background_color": "#ffffff", "theme_color": "#0277BD",
                "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
                          {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}]}
    with open(os.path.join(ROOT, "site.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    print(f"CookTimes built: {len(PAGES)} pages (incl. 404), {N_ITEMS} foods, {len(CATS)} categories")


if __name__ == "__main__":
    build()
