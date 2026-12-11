# CookTimes

**Cooking times & temperatures, answered instantly** — pick a food and get
the time, the temperature and a timer that starts preset. Built to beat the
recipe-blog SERP: the answer is the first, biggest thing on every page.

- Colour: **#0277BD** (hard flame blue) on pure white — CookTimes' own fleet colour.
- Database: **39 foods × their methods** in `data_foods.py` — chicken (whole/parts/
  breast/thigh/wings/drumsticks), turkey (+ breast), beef (steak, roast, brisket,
  burgers, meatloaf, meatballs), pork (chops, tenderloin, loin roast, ribs, ham,
  sausages — safety facts only, per the fleet care rule), lamb, seafood, eggs
  (boiled eggs get a doneness picker: soft 6 / jammy 7–8 / firm 9–10 / hard 11–12),
  grains & pasta, and 9 vegetables.
- **Safety accuracy is the product:** every safe-minimum temperature is the
  USDA / FoodSafety.gov published figure (poultry 165°F, ground meats 160°F,
  whole-muscle beef/pork/lamb 145°F + 3-min rest, fish 145°F, egg dishes 160°F,
  reheated ham 140°F), with the UK FSA 75°C core standard shown alongside.
  Chef temperatures below the USDA line (medium-rare steak, medium salmon)
  are shown but always labelled "chef preference" — only the official figure
  is ever called safe. Sources are cited on the About page. No alcohol-based
  recipes or wine content anywhere, by design.
- Tools on every food page: method tabs, a **weight/thickness calculator**
  (per-pound, per-inch, USDA turkey weight bands; lb/kg and in/cm), a
  **preset kitchen timer** (timestamp-based state machine, beeps at zero),
  and an **air-fryer conversion** strip (rule of thumb: −20°C, −25% time,
  labelled as such). Plus a standalone oven→air-fryer converter, a full
  air-fryer times chart, the USDA safe-temperatures chart page, and an
  instant finder on the homepage.
- **Meal Timeline Planner** (`/meal-planner/`, also embedded in the homepage
  hero): pick any of the 39 foods + a serving time and it schedules every
  dish **backwards** from serving time (top of each published cook range +
  its published rest, parsed from the existing rest notes — no new numbers).
  Oven-temperature conflicts are flagged plainly with a suggested order;
  every timeline step starts that dish's timer; plans save to localStorage,
  labelled "saved on this device".
- Build: `python3 build.py` → 54 static pages + sitemap.xml + robots.txt +
  IndexNow key file. Data lives in `data_foods.py`; the JS pure core
  (`assets/js/app.js`) is shared by the pages and the Node tests.
- Verify (all passing, 11 Dec 2026 deep review):
  - `python3 tests/spotcheck.py` — **26/26 USDA temperature spot-checks**
    against the FoodSafety.gov chart, °C equivalents, FSA 75°C presence,
    rest-rule statements, plus 6 qualifier checks (poultry sausages 165°F,
    ham 140°F qualifier, chef-target labelling, 400°F = 200°C everywhere).
  - `node tests/calc.test.mjs` — **28/28** calculator checks (per-lb,
    per-inch, turkey bands incl. kg input, air-fryer conversions, formatting).
  - `node tests/timer.test.mjs` — **19/19** timer checks (countdown vs a
    simulated clock, pause/resume, restart, clock formatting).
  - `node tests/planner.test.mjs` — **24/24** meal-planner checks;
    `node tests/beyond.test.mjs` — **29/29** oven-sharing/share-link checks
    (backwards scheduling on 3 dishes incl. rest time, doneness defaults,
    oven-temperature conflict detection incl. same-temp and rest-window
    non-conflicts).
- Ads: fleet Adsterra slot pattern (page-top 728×90, after-answer 300×250
  below the answer cells on food pages, planner-results 300×250 below the
  meal-planner timeline, page-bottom 300×250 + Native, labelled footer
  Smartlink). Slots are empty placeholders: as of 11 Dec 2026 this site is
  NOT in the fleet Adsterra inventory (58 sites) — registration + its own
  keys are still owed (owner Chrome), never invent keys. **No popunder,
  no social bar — ever.**
- Live URL: https://cooking-times-alh.pages.dev (verified 11 Dec 2026).
- SEO guard in `build.py`: every indexable page asserts title ≤60 chars and
  meta description 140–160 chars at build time (53/53 pages, 11 Dec).
- IndexNow key: `ec0da486dc3f38c3bbbd5df29daf3170` (key file at repo root;
  submit with `tools/submit_indexnow.py` once live).
- Assets: `python3 tools/gen_assets.py` regenerates og.png + favicons (PIL).

Launch-chain steps still owed: see `CHAIN_OWED.md`.
