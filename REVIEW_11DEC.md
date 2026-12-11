# CookTimes — Deep Review 11 Dec 2026 (masterpiece queue #54)

Live: https://cooking-times-alh.pages.dev · Repo: imadu020/cooking-times, branch `main`
Colour identity kept: #0277BD on white. Facts re-checked 11 December 2026 (site copy updated).

## Phase 1 — inventory & truth audit (exact counts)
- **39 foods, 55 methods, 7 categories** (poultry 7, beef 6, pork 6, lamb 2,
  seafood 3, eggs/grains/pasta 6, vegetables 9), **53 indexable pages + 404**,
  sitemap exact (53/53), 0 broken internal links, all JSON-LD parses
  (WebSite + FAQPage + WebApplication + BreadcrumbList).
- Tools: per-food method tabs, weight/thickness calculator (lb/kg, in/cm),
  preset timestamp timer, air-fryer strip, meal timeline planner (home +
  /meal-planner/), air-fryer times chart (18 rows), oven→air-fryer converter,
  USDA safe-temperatures chart, homepage finder.
- Stranger test (static/rendered-HTML audit; no live-browser in this lane):
  answer cells are first on every food page; calculator+timer directly below;
  no-JS still shows answer, methods table, safety box, FAQs.

## YOUR OWN RESULT — food-safety verification
Authoritative source: USDA/FSIS + FoodSafety.gov Safe Minimum Internal
Temperature Chart (poultry 165°F/74°C; ground beef/pork/veal/lamb 160°F/71°C;
whole-muscle beef/pork/lamb 145°F/63°C + 3-min rest; fish 145°F/63°C;
egg dishes 160°F/71°C; USDA-packaged precooked ham reheat 140°F/60°C, other
precooked ham 165°F, fresh ham 145°F + rest; leftovers 165°F) and UK FSA
75°C core standard. All 26 recorded safe temperatures matched exactly —
**none understated, none needed raising**. Defects were in qualifiers/labels:

1. **Sausages (safety)**: page said "fresh sausages 160°F" unqualified — a
   reader cooking chicken/turkey sausages would undercook vs the 165°F
   poultry minimum. Safe note, FAQ, USDA chart row and pork FAQ now state
   fresh pork 160°F / fresh poultry sausages 165°F / reheat precooked 165°F.
2. **Steak & lamb chops (safety labelling)**: answer cells showed only the
   medium-rare chef target (130°F); the USDA minimum was suppressed.
   Cells now show "Chef target … below the USDA safe minimum" **beside**
   "Safe minimum (USDA) 145°F".
3. **Boiled/scrambled eggs**: 160°F cell labelled "Safe minimum" implied it
   applied to a soft-boiled egg; now "Egg dishes (USDA)" (note already
   explained whites/yolks firm). Meta descriptions likewise.
4. **Ham meta description** quoted 140°F unqualified; now "reheat
   USDA-packaged ham to 140°F". Sausage snippet likewise pork-qualified.
5. **Safe-temperatures technique step** said temperatures "are read off the
   heat after the stated rest" — corrected: read in the thickest part
   before removing from heat, then rest; carryover is a bonus, not a
   substitute for reaching the minimum.
6. **About page** said salmon chef temp 125°F; data says 120°F — corrected.
7. **°F/°C consistency**: chicken wings air-fryer 400°F was 205°C while every
   other 400°F is 200°C — unified to the site's conventional oven-dial
   equivalents (250→120 … 400→200, 425→220, 450→230). Built-page scan now
   shows zero F→C inconsistencies. Safe-temp °C are the published chart
   equivalents (165=74, 160=71, 145=63, 140=60).
8. **Converter vs food pages**: converter used exact conversion (425°F oven
   → 388°F/198°C air fryer) while food pages said 392°F/200°C. Converter
   (JS + chart) now uses the same conventional equivalents; test asserts
   converter output equals the chicken-breast strip.
9. **Rounding**: Python banker's rounding disagreed with JS Math.round on
   .5 values (air-fryer 16.5 min → 16 in HTML, 17 in browser). build.py now
   rounds half-up everywhere it mirrors JS.
10. Conversions exact in code: kg↔lb 2.20462, cm↔in 2.54, °F↔°C formula;
    gram/oz basis labels are standard rounded equivalents (8 oz = 225 g).
    Turkey USDA bands, per-lb/per-inch maths, timer state machine and
    planner backwards-scheduling all test-verified (below).

## Competitor note (ideas only)
Calculator competitors push "pull temperatures" below USDA (e.g. chicken
breast pull 157–160°F). **Not adopted** — CookTimes' differentiator is the
official minimum stated exactly, chef preferences labelled as such.
Thickness emphasis and frozen-food guidance are already covered in tips.

## Phase 2 — six axes
- **Interface/animation**: winner-craft design from 8 Dec passes kept
  (hero answer panel, proof row, eyebrow system, reduced-motion support);
  no visual regression introduced.
- **Working**: fixes 1–9 above; privacy copy corrected ("may show ads" —
  no ads are actually served yet, see Ads).
- **Mobile**: nav links, tabs, unit toggles, planner picks/buttons now
  ≥44px touch targets; planner select 16px (was ~14px, iOS zoom) + 44px;
  all other inputs already ≥16px; data tables scroll within their box at
  ≤640px; answer grid single-column on phones; overflow-x clipped.
- **SEO**: was the big defect — 47/53 titles >60 chars (up to 112) and
  most descriptions outside 140–160. All 53 pages now title ≤60 and
  description 140–160, enforced by a build-time assert in `head()` so it
  cannot regress. Category grammar fixed ("every vegetables staple").
  Schema, canonicals, internal links, sitemap exact; IndexNow key file live and correct, but api.indexnow.org returned
  **403 Forbidden** on both submission attempts 11 Dec — retry owed.
- **Ads**: settled slot pattern unchanged (page-top 728×90 ×53,
  after-answer 300×250 ×39 food pages, planner-results ×2, page-bottom
  300×250+Native ×53; labelled Smartlink slot ready). **No keys exist**:
  CookTimes is not among the 58 sites in the fleet Adsterra inventory, so
  slots remain empty placeholders that remove themselves. No Popunder /
  Social Bar anywhere. Registration + keys owed in owner's Chrome
  (CHAIN_OWED.md) — never invent keys. Smartlink, when it exists, is a
  labelled footer link only (no download on this site to hook honestly).
- **Halal**: no alcohol/wine recipes or pairings (About states this);
  pork entries are factual safety reference only (times/temperatures),
  not featured/promoted; homepage "most searched" contains no pork.

## Tests (all green, 11 Dec)
- `python3 tests/spotcheck.py` — 26 USDA checks + 6 new qualifier checks.
- `node tests/calc.test.mjs` — 28/28 (incl. converter/page consistency).
- `node tests/timer.test.mjs` — 19/19. `planner` — 24/24. `beyond` — 29/29.

## Deferrals / owed (owner Chrome, parked not blocking)
- Adsterra registration + 5 units + Smartlink keys, then wire `ads.js`.
- GA4 property + gtag; GSC/Bing property + sitemap submission (verification
  metas already in every head).
- Rendered-device (real phone) visual pass — this lane has no live browser;
  mobile verified by CSS/static audit only.
