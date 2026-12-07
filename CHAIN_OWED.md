# Launch chain owed — CookTimes (built 7 Dec 2026, repo-complete, NOT live)

All steps need the owner's signed-in Chrome / fleet accounts, per the
standard fleet chain. Nothing here blocks the build; the site is complete
and verified locally (spot-check 26/26, calc tests 24/24, timer tests 19/19).

1. **GitHub repo** `imadu020/cooking-times` — create in the cloud browser
   (the fleet PAT cannot create repos), then push this repo (branch `main`).
2. **Cloudflare Pages** project `cooking-times` (legacy import flow,
   production branch `main`, framework None, build command EMPTY, output `/`)
   → confirms the live URL https://cooking-times.pages.dev. If the name is
   taken and a suffixed URL is issued instead, update `BASE` in build.py,
   rebuild, and re-push before continuing.
3. **IndexNow** — ping all sitemap URLs once live (key
   `ec0da486dc3f38c3bbbd5df29daf3170`, key file already at repo root;
   `python3 tools/submit_indexnow.py`).
4. **GSC** — create property, verify (account token meta already in every
   head: `4cG-Xgdo_...`), submit sitemap.
5. **Bing** — add + verify (msvalidate meta already in every head), submit sitemap.
6. **GA4** — create a property in account "Imad's Websites" (417567704),
   then add the gtag block to `head()` in build.py (marked in code), rebuild, push.
7. **Adsterra** — register the site (adult OFF; Native + 300×250 + 728×90 +
   Smartlink; NO popunder/social bar), paste invoke keys into
   `assets/js/ads.js` + the labelled footer Smartlink in build.py `foot()`,
   rebuild, push.
8. **WebMint hub card** — add CookTimes to webmintpk.pages.dev (colour
   #0277BD) and bump the hub service worker version.
9. **Sibling directories** — sibling sites add CookTimes to their fleet
   directories on their next rebuild (its own directory already lists the
   whole fleet, including Word Solver, Can Dogs Eat?, Test Arena, Result
   Hub and Mehndi Studio).
