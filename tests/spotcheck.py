#!/usr/bin/env python3
"""SAFETY SPOT-CHECK — every safe-minimum temperature in data_foods.py is
compared against the USDA / FoodSafety.gov "Safe Minimum Internal
Temperature Chart" (the chart itself, checked 11 December 2026):

  Poultry (all) 165°F · Ground beef/pork/veal/lamb 160°F ·
  Beef/veal/lamb steaks, roasts, chops 145°F + 3-min rest ·
  Fresh pork 145°F + 3-min rest · Precooked ham (reheat) 140°F ·
  Fish 145°F · Egg dishes 160°F

Published °C equivalents on the same chart: 165°F=74°C, 160°F=71°C,
145°F=63°C, 140°F=60°C. UK FSA standard (75°C core) is asserted present
in the built safe-temperatures page copy in build.py.

Run: python3 tests/spotcheck.py — exits non-zero on any mismatch.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data_foods import BY_SLUG

USDA = {  # slug -> USDA safe minimum °F (FoodSafety.gov chart)
    "chicken-breast": 165, "chicken-thighs": 165, "chicken-wings": 165,
    "chicken-drumsticks": 165, "whole-chicken": 165, "turkey": 165,
    "turkey-breast": 165,                       # poultry, all forms
    "burgers": 160, "meatloaf": 160, "meatballs": 160,   # ground beef
    "steak": 145, "beef-roast": 145, "brisket": 145,     # beef steaks/roasts + rest
    "pork-chops": 145, "pork-tenderloin": 145,
    "pork-loin-roast": 145, "ribs": 145,                 # fresh pork + rest
    "ham": 140,                                          # precooked ham, reheat
    "sausages": 160,                                     # ground pork
    "lamb-chops": 145, "leg-of-lamb": 145,               # lamb + rest
    "salmon": 145, "fish-fillets": 145, "shrimp": 145,   # fish & shellfish
    "boiled-eggs": 160, "scrambled-eggs": 160,           # egg dishes
}
PUBLISHED_C = {165: 74, 160: 71, 145: 63, 140: 60}

fails = []
for slug, want_f in USDA.items():
    it = BY_SLUG.get(slug)
    if not it:
        fails.append(f"{slug}: MISSING from database")
        continue
    got = it.get("safe")
    if not got:
        fails.append(f"{slug}: no safe temperature recorded (USDA {want_f}°F)")
        continue
    if got[0] != want_f:
        fails.append(f"{slug}: safe={got[0]}°F, USDA says {want_f}°F")
    if got[1] != PUBLISHED_C[want_f]:
        fails.append(f"{slug}: safe °C={got[1]}, published equivalent of {want_f}°F is {PUBLISHED_C[want_f]}°C")

# FSA 75°C standard must be stated in the site copy (build.py)
src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build.py")).read()
if "75°C" not in src:
    fails.append("build.py: UK FSA 75°C standard not stated anywhere")

# Rest-rule check: every 145°F whole-muscle item must mention a rest
for slug, want_f in USDA.items():
    if want_f == 145 and BY_SLUG.get(slug):
        if "rest" not in BY_SLUG[slug]["rest"].lower() and "3" not in BY_SLUG[slug]["safe_note"]:
            fails.append(f"{slug}: 145°F item does not state the 3-minute rest")

# 11 Dec deep-review regressions: qualifiers that stop a correct number
# being read as a lower one for a different food.
extra = 0
def need(cond, msg):
    global extra
    extra += 1
    if not cond:
        fails.append(msg)
need("165°F (74°C)" in BY_SLUG["sausages"]["safe_note"] and "chicken or turkey" in BY_SLUG["sausages"]["safe_note"],
     "sausages: poultry-sausage 165°F qualifier missing from safe_note")
need("165°F" in BY_SLUG["ham"]["safe_note"] and "145°F" in BY_SLUG["ham"]["safe_note"],
     "ham: 140°F must keep its USDA-packaged qualifier (others 165°F, fresh 145°F)")
need(all(m.get("tempC") == 200 for m in BY_SLUG["chicken-wings"]["methods"] if m.get("tempF") == 400),
     "chicken-wings: 400°F must be 200°C everywhere (site convention)")
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for slug in ("steak", "lamb-chops"):
    html = open(os.path.join(root, slug, "index.html")).read()
    need("Chef target" in html and "below the USDA safe minimum" in html and "Safe minimum (USDA)" in html,
         f"{slug}: chef target must sit beside the USDA safe minimum in the answer cells")
eggs = open(os.path.join(root, "boiled-eggs", "index.html")).read()
need("Egg dishes (USDA)" in eggs, "boiled-eggs: 160°F cell must be labelled egg dishes, not boiled eggs")

print(f"Spot-check: {len(USDA)} USDA temperature checks + {extra} qualifier checks")
if fails:
    print("FAILURES:")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print("ALL PASS — every safe temperature matches the USDA chart, °C equivalents match the published chart, FSA 75°C stated, rests stated.")
