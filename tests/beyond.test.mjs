/* Beyond-Winners Wave A tests — oven-sharing optimiser, shareable plan
   link, steak thickness scaling. Runs the exact pure core the pages run
   (assets/js/app.js). Fixtures mirror build.py's planner data.
   node tests/beyond.test.mjs */
import { createRequire } from "module";
const require = createRequire(import.meta.url);
const { resolveDish, planSchedule, optimiseOvenSharing, applyOvenSharing,
        encodePlanLink, decodePlanLink, thicknessRange } = require("../assets/js/app.js");

let fails = 0;
function eq(got, want, label) {
  const g = JSON.stringify(got), w = JSON.stringify(want);
  if (g !== w) { console.log(`FAIL ${label}: got ${g}, want ${w}`); fails++; }
  else console.log(`ok   ${label}`);
}
function ok(cond, label) { if (!cond) { console.log(`FAIL ${label}`); fails++; } else console.log(`ok   ${label}`); }

const BREAST = { slug: "chicken-breast", name: "Chicken Breast", restMin: 5, rest: "Rest 5 minutes", doneness: null,
  methods: [{ name: "Oven 425°F", tempF: 425, tempC: 220, kind: "fixed", lo: 18, hi: 22, isOven: true },
            { name: "Oven 375°F", tempF: 375, tempC: 190, kind: "fixed", lo: 25, hi: 30, isOven: true }] };
const BROCCOLI = { slug: "broccoli", name: "Broccoli", restMin: 0, rest: "Serve immediately", doneness: null,
  methods: [{ name: "Roast — oven 425°F", tempF: 425, tempC: 220, kind: "fixed", lo: 20, hi: 25, isOven: true }] };
const THIGHS = { slug: "chicken-thighs", name: "Chicken Thighs", restMin: 5, rest: "Rest 5 minutes", doneness: null,
  methods: [{ name: "Bone-in, skin-on — oven 425°F", tempF: 425, tempC: 220, kind: "fixed", lo: 35, hi: 45, isOven: true }] };
const POTATO = { slug: "baked-potato", name: "Baked Potato (Jacket Potato)", restMin: 3, rest: "Rest 2–3 minutes", doneness: null,
  methods: [{ name: "Oven 400°F", tempF: 400, tempC: 200, kind: "fixed", lo: 45, hi: 60, isOven: true }] };
const TURKEY = { slug: "turkey", name: "Whole Turkey (Roast)", restMin: 45, rest: "Rest 30–45 minutes, tented", doneness: null,
  methods: [{ name: "Oven 325°F — unstuffed (USDA chart)", tempF: 325, tempC: 165, kind: "bands", default_lb: 12, isOven: true,
              bands: [[12, 165, 180], [14, 180, 225], [18, 225, 255], [20, 255, 270], [24, 270, 300]] }] };
const SALMON = { slug: "salmon", name: "Salmon Fillets", restMin: 5, rest: "Rest 3–5 minutes", doneness: null,
  methods: [{ name: "Oven 425°F", tempF: 425, tempC: 220, kind: "fixed", lo: 12, hi: 15, isOven: true }] };
const RICE = { slug: "white-rice", name: "White Rice (Stovetop)", restMin: 10, rest: "Rest 10 minutes off the heat, lid on", doneness: null,
  methods: [{ name: "Stovetop — absorption method", tempF: null, tempC: null, kind: "fixed", lo: 18, hi: 18, isOven: false }] };

/* --- 1. Optimiser combines a same-temp pair and lands on serve time --- */
const base = planSchedule([resolveDish(BREAST, 0), resolveDish(BROCCOLI, 0)], 1140); /* serve 19:00 */
const groups = optimiseOvenSharing(base);
eq(groups.length, 1, "425°F breast + broccoli form one combinable group");
eq(groups[0].tempF, 425, "group is at 425°F (exact match — no invented tolerance)");
eq(groups[0].loadStartMin, 1113, "shared load starts when the breast (earliest starter) would have started, 18:33");
eq(groups[0].savedMin, 22, "oven runs 22 min less than back-to-back (47 sequential − 25 load span)");
const combined = applyOvenSharing(base);
ok(combined && combined.combined === true, "combined plan is produced");
eq(combined.entries.map(e => e.startMin), [1113, 1113], "both dishes start together");
ok(combined.entries.every(e => e.readyMin <= 1140), "everything still ready by 19:00 (serve time)");
eq(combined.entries.find(e => e.slug === "chicken-breast").readyMin, 1140, "breast lands exactly on serve time after its rest");
eq(combined.entries.find(e => e.slug === "broccoli").cookEndMin, 1138, "broccoli comes out at 18:58 and waits — its time was not stretched");
eq(combined.events[combined.events.length - 1].time, 1140, "last event is still Serve at 19:00");
eq(combined.conflicts.length, 0, "combined plan has no conflicts");

/* --- 2. Optimiser refuses a pair whose combination breaks serve time --- */
/* The guard: a group is offered only when EVERY member, started at the
   shared load start, finishes cook + full published rest by serve time.
   Here the second dish carries a long published rest: from the shared
   start (18:33) its cook + rest lands at 21:53 — past the 19:00 serve —
   so the optimiser must refuse and leave the original timeline standing. */
const overshootPlan = { serveMin: 1140, entries: [
  Object.assign(resolveDish(BREAST, 0), { cookMin: 22, totalMin: 27, startMin: 1113, cookEndMin: 1135, readyMin: 1140 }),
  Object.assign(resolveDish(SALMON, 0), { cookMin: 15, restMin: 185, totalMin: 200, startMin: 1113, cookEndMin: 1128, readyMin: 1313 }),
], events: [], conflicts: [] };
eq(optimiseOvenSharing(overshootPlan).length, 0, "refused: a member whose cook+rest from the shared start lands past serve time");
eq(applyOvenSharing(overshootPlan), null, "refused pair produces no combined plan — the original timeline stands");
/* Different temperatures are never combined (Wave-1 conflict territory) */
eq(optimiseOvenSharing(planSchedule([resolveDish(BREAST, 0), resolveDish(POTATO, 0)], 1140)).length, 0,
   "425°F + 400°F are never combined — no tolerance invented");
eq(planSchedule([resolveDish(BREAST, 0), resolveDish(POTATO, 0)], 1140).conflicts.length, 1,
   "the non-combinable pair still gets its Wave-1 conflict warning");

/* --- 3. Shareable link round-trips to the identical plan --- */
const picksIn = [{ slug: "chicken-breast", method: 1 }, { slug: "white-rice", method: 0 }, { slug: "broccoli", method: 0 }];
const link = encodePlanLink(picksIn, "18:00");
const valid = { "chicken-breast": BREAST, "white-rice": RICE, "broccoli": BROCCOLI };
const decoded = decodePlanLink(link, valid);
eq(decoded.picks, picksIn, "link round-trips the exact picks (slug + method)");
eq(decoded.serve, "18:00", "link round-trips the serving time");
const planA = planSchedule(picksIn.map(p => resolveDish(valid[p.slug], p.method)), 1080);
const planB = planSchedule(decoded.picks.map(p => resolveDish(valid[p.slug], p.method)), 1080);
eq(planB.entries.map(e => [e.slug, e.startMin, e.cookEndMin, e.readyMin]),
   planA.entries.map(e => [e.slug, e.startMin, e.cookEndMin, e.readyMin]),
   "rebuilt plan is identical, entry for entry");
eq(planB.events, planA.events, "rebuilt plan's timeline events are identical");
eq(decodePlanLink("?d=nope.0,chicken-breast.0&serve=99:99", valid).picks, [{ slug: "chicken-breast", method: 0 }],
   "unknown slugs are dropped, never guessed");
eq(decodePlanLink("?d=nope.0&serve=99:99", valid).serve, null, "an invalid serving time is rejected, not repaired");

/* --- 4. Rest periods are never counted as oven time --- */
const thPlan = applyOvenSharing(planSchedule([resolveDish(BREAST, 0), resolveDish(THIGHS, 0)], 1140));
ok(thPlan.entries.every(e => e.cookEndMin - e.startMin === e.cookMin),
   "in a combined load each dish's oven time is exactly its cook time — rest runs after removal");
eq(thPlan.entries.find(e => e.slug === "chicken-thighs").cookEndMin, 1135,
   "thighs: in 18:10, out 18:55, then rest — the 5 rest minutes are not oven time");
eq(optimiseOvenSharing(planSchedule([resolveDish(TURKEY, 0), resolveDish(SALMON, 0)], 1140)).length, 0,
   "turkey (325°F) resting while salmon (425°F) cooks forms no group and no conflict — rest is not oven time");

/* --- 5. Steak thickness scaling (the one published per-thickness rule) --- */
const THICK = { base_in: 1, add_per_half_in: 2 }; /* steak's own published tip, surfaced in data_foods.py */
eq(thicknessRange(10, 12, THICK, 1), [10, 12], "steak at its published 1-inch baseline: times unchanged");
eq(thicknessRange(10, 12, THICK, 1.5), [12, 14], "steak 1½ inch: +2 min (one extra ½ inch)");
eq(thicknessRange(10, 12, THICK, 2), [14, 16], "steak 2 inch: +4 min (two extra ½ inches)");
eq(thicknessRange(10, 12, THICK, 0.75), [10, 12], "below the baseline the published rule says nothing — no extrapolation");
eq(thicknessRange(18, 22, null, 2), [18, 22], "foods with no published thickness rule are untouched");

console.log(fails ? `\n${fails} FAILURES` : "\nALL BEYOND-WAVE TESTS PASS");
process.exit(fails ? 1 : 0);
