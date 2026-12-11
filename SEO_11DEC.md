# CookTimes — SEO / query pass, 11 Dec 2026

Live: https://cooking-times-alh.pages.dev (verified 200 before and after).
Builds on REVIEW_11DEC.md (same day: titles ≤60, descriptions 140–160 on all
53 indexable pages, enforced by build assert; 26 USDA temperatures exact).
This pass is the query/schema/internal-linking layer only — no times,
temperatures, data, colours (#0277BD on white) or ad slots changed. Ad slots
remain empty placeholders (no Adsterra keys exist; never invented; no
Popunder / Social Bar). GSC/Bing property + sitemap submission and GA4 remain
PARKED (owner Chrome, CHAIN_OWED.md) — stated honestly, not done here.
Ranking #1 is the aim, never promised.

## Query evidence (web search, 11 Dec 2026)
Competitor pages win on query-shaped titles ("How Long to Cook Chicken Breast
at 425°F"), thickness tables, printable charts, and "pull temperature" advice
below USDA minimums. Adopted: query-shaped titles + chart/schema clarity.
NOT adopted: pull temperatures below USDA (e.g. chicken at 160°F) — CookTimes'
differentiator stays the official minimum stated exactly, chef targets
labelled as such. Thickness/weight already handled by the calculator.

## Fixes shipped (build.py only, all 53 pages rebuilt)
1. **Query-led titles**: 27 food pages whose first method is an oven setting
   now read "How Long to Cook X at 425°F | CookTimes" (≤60 chars, assert
   still enforced). Sear-then-roast / doneness / stovetop pages unchanged —
   a single temperature there would mislead.
2. **HowTo schema** on all 39 food pages: 3 steps restating the page's own
   answer (method + time + basis), the qualified safety note verbatim
   (egg-dish 160°F, USDA-packaged ham 140°F vs other ham 165°F, fresh poultry
   sausages 165°F qualifiers preserved), and the rest note; ISO-8601
   totalTime; food-thermometer tool where a safe minimum exists.
   **No Recipe schema** — these pages have no ingredients; it would be untrue.
3. **ItemList schema** on the 7 category pages + air-fryer-times chart.
4. **Breadcrumbs** on food pages now 3-level (CookTimes › Category › Food);
   the hero category kicker links to its category page.
5. **Internal linking**: footer on every page links Poultry, Beef, Lamb,
   Seafood, Eggs/Grains/Pasta, Vegetables + Safe Temperatures, Air Fryer
   Times/Converter, Meal Planner. Category inlinks: lamb 4→53,
   vegetables 6→53, eggs-grains 6→53. Pork category deliberately NOT
   sitewide-linked (factual safety reference, not promoted — halal rule);
   its inlinks rose 3→9 via food-page kickers/breadcrumbs only.
6. **Head completeness**: theme-color #0277BD, og:locale, og:image
   width/height/alt (1200×630 verified), twitter:image + alt, WebSite
   schema gains inLanguage + description. Canonical/OG/Twitter already
   present on all 53; one H1 per page; the only <img> (logo) is decorative
   beside the brand wordmark (alt="" correct).
7. **Sitemap**: exact 53 URLs, now with lastmod 2026-12-11 (every page
   changed in this pass). robots.txt unchanged (allow all + sitemap).

## Verification (own-result)
- Audit script: 53 pages, 39 HowTo + 8 ItemList blocks, all JSON-LD parses,
  0 titles >60, 0 descriptions outside 140–160, 0 broken internal links.
- `tests/spotcheck.py` — 26 USDA checks + 6 qualifier checks ALL PASS
  (temperatures recomputed vs USDA/FoodSafety.gov chart, unchanged).
- calc 28/28, timer 19/19, planner 24/24, beyond 29/29 — all pass.
- Speed/mobile unchanged by design: static HTML 6–15 KB per food page,
  CSS 17 KB, deferred JS, ≥44px targets from the morning pass. No live
  browser in this lane — rendered-device pass still owed (owner Chrome).

## Top 5 how-to queries this site now answers in title/schema form
1. how long to cook chicken breast at 425°F (18–22 min, USDA 165°F)
2. how long to boil eggs / hard-boiled egg time (11–12 min)
3. safe cooking temperatures chart USDA (165/160/145°F chart page)
4. air fryer cooking times chart (18-row chart + converter)
5. how long to cook a whole turkey / turkey per pound (USDA bands)

## Deferrals (parked, owner Chrome)
- GSC + Bing property creation/verification + sitemap submission (verification
  metas already in every head); GA4 property + gtag.
- Adsterra registration + keys → wire ads.js slots (empty until then).
- Rendered-device visual pass; WebMint hub card (CHAIN_OWED.md).
- IndexNow: submitted 11 Dec, **HTTP 200, 53 URLs**. The morning pass's 403
  was the submit script's missing User-Agent (Cloudflare blocked the fetch
  of our own sitemap); tools/submit_indexnow.py now sends one.
