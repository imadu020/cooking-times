/* Meal planner tests — backwards scheduling + oven-conflict detection,
   running the exact pure core the pages run (assets/js/app.js).
   Fixtures mirror the real planner data build.py generates from
   data_foods.py (same cook ranges, same parsed rest minutes).
   node tests/planner.test.mjs */
import { createRequire } from "module";
const require = createRequire(import.meta.url);
const { parseServeTime, fmtTimeOfDay, resolveDish, planSchedule } = require("../assets/js/app.js");

let fails = 0;
function eq(got, want, label) {
  const g = JSON.stringify(got), w = JSON.stringify(want);
  if (g !== w) { console.log(`FAIL ${label}: got ${g}, want ${w}`); fails++; }
  else console.log(`ok   ${label}`);
}
function ok(cond, label) { if (!cond) { console.log(`FAIL ${label}`); fails++; } else console.log(`ok   ${label}`); }

/* Fixtures — shaped exactly like build.py's planner_data() output */
const CHICKEN = { slug: "whole-chicken", name: "Whole Chicken (Roast)", restMin: 20,
  rest: "Rest 15–20 minutes, tented", doneness: null,
  methods: [{ name: "Oven 375°F", tempF: 375, tempC: 190, kind: "per_lb", lo: 20, hi: 20, base_lo: 15, base_hi: 15, default_lb: 4, isOven: true }] };
const RICE = { slug: "white-rice", name: "White Rice (Stovetop)", restMin: 10,
  rest: "Rest 10 minutes off the heat, lid on", doneness: null,
  methods: [{ name: "Stovetop — absorption method", tempF: null, tempC: null, kind: "fixed", lo: 18, hi: 18, isOven: false }] };
const BROCCOLI = { slug: "broccoli", name: "Broccoli", restMin: 0, rest: "Serve immediately", doneness: null,
  methods: [{ name: "Roast — oven 425°F", tempF: 425, tempC: 220, kind: "fixed", lo: 20, hi: 25, isOven: true }] };
const BREAST = { slug: "chicken-breast", name: "Chicken Breast", restMin: 5, rest: "Rest 5 minutes", doneness: null,
  methods: [{ name: "Oven 425°F", tempF: 425, tempC: 220, kind: "fixed", lo: 18, hi: 22, isOven: true }] };
const POTATO = { slug: "baked-potato", name: "Baked Potato (Jacket Potato)", restMin: 3, rest: "Rest 2–3 minutes", doneness: null,
  methods: [{ name: "Oven 400°F", tempF: 400, tempC: 200, kind: "fixed", lo: 45, hi: 60, isOven: true }] };
const THIGHS = { slug: "chicken-thighs", name: "Chicken Thighs", restMin: 5, rest: "Rest 5 minutes", doneness: null,
  methods: [{ name: "Bone-in, skin-on — oven 425°F", tempF: 425, tempC: 220, kind: "fixed", lo: 35, hi: 45, isOven: true }] };
const TURKEY = { slug: "turkey", name: "Whole Turkey (Roast)", restMin: 45, rest: "Rest 30–45 minutes, tented", doneness: null,
  methods: [{ name: "Oven 325°F — unstuffed (USDA chart)", tempF: 325, tempC: 165, kind: "bands", default_lb: 12, isOven: true,
              bands: [[12, 165, 180], [14, 180, 225], [18, 225, 255], [20, 255, 270], [24, 270, 300]] }] };
const SALMON = { slug: "salmon", name: "Salmon Fillets", restMin: 5, rest: "Rest 3–5 minutes", doneness: null,
  methods: [{ name: "Oven 425°F", tempF: 425, tempC: 220, kind: "fixed", lo: 12, hi: 15, isOven: true }] };
const EGGS = { slug: "boiled-eggs", name: "Boiled Eggs", restMin: 5, rest: "Ice bath 5 minutes", methods: [{ name: "In boiling water (large eggs)", tempF: 212, tempC: 100, kind: "doneness", isOven: false }],
  doneness: [["Soft", null, null, 6, 6], ["Jammy", null, null, 7, 8], ["Firm", null, null, 9, 10], ["Hard", null, null, 11, 12]] };

/* Serving-time parsing + clock formatting */
eq(parseServeTime("19:00"), 1140, "parse 19:00");
eq(parseServeTime("7:05"), 425, "parse 7:05");
eq(parseServeTime("25:00"), null, "reject 25:00");
eq(parseServeTime(""), null, "reject empty");
eq(fmtTimeOfDay(1025), "17:05", "fmt 1025 = 17:05");
eq(fmtTimeOfDay(-30), "23:30", "fmt wraps before midnight");

/* resolveDish uses the method's default size, like the dish pages */
eq([resolveDish(CHICKEN, 0).cookLo, resolveDish(CHICKEN, 0).cookHi], [95, 95], "whole chicken default 4 lb = 95 min");
eq(resolveDish(EGGS, 0).cookHi, 8, "boiled eggs default doneness (jammy) tops at 8 min");

/* THE core case: 3 dishes incl. rest time, serve 19:00 (1140) */
const plan = planSchedule([resolveDish(EGGS, 0), resolveDish(RICE, 0), resolveDish(CHICKEN, 0)], 1140);
eq(plan.entries.map(e => e.slug), ["whole-chicken", "white-rice", "boiled-eggs"], "entries sorted by start time");
const ch = plan.entries[0], ri = plan.entries[1], eg = plan.entries[2];
eq([ch.startMin, ch.cookEndMin, ch.readyMin], [1025, 1120, 1140], "chicken: start 17:05 = serve − (95 cook + 20 rest)");
eq(fmtTimeOfDay(ch.startMin), "17:05", "chicken start reads 17:05");
eq([ri.startMin, ri.cookEndMin], [1112, 1130], "rice: start 18:32 = serve − (18 cook + 10 rest)");
eq([eg.startMin, eg.cookEndMin], [1127, 1135], "eggs: start 18:47 = serve − (8 cook + 5 ice-bath rest)");
ok(plan.events[plan.events.length - 1].type === "serve" && plan.events[plan.events.length - 1].time === 1140, "last event is Serve at 19:00");
ok(plan.events.some(e => e.type === "start" && e.slug === "whole-chicken" && e.cookMin === 95), "chicken start event carries its 95-min timer preset");
ok(plan.events.some(e => e.type === "rest" && e.slug === "whole-chicken" && e.time === 1120), "chicken rest event at cook end 18:40");
eq(plan.conflicts.length, 0, "only one oven dish in this plan: no conflict");

/* A no-rest dish starts exactly cook-time before serving */
const brOnly = planSchedule([resolveDish(BROCCOLI, 0)], 1140);
eq([brOnly.entries[0].startMin, brOnly.entries[0].cookEndMin], [1115, 1140], "broccoli alone: start 18:35 = serve − 25 cook, no rest");

/* Conflict: breast 425°F and potato 400°F cook at the same time */
const clash = planSchedule([resolveDish(BREAST, 0), resolveDish(POTATO, 0)], 1140);
eq(clash.conflicts.length, 1, "425°F vs 400°F overlapping = 1 conflict");
ok(clash.conflicts[0].message.includes("425°F") && clash.conflicts[0].message.includes("400°F"), "conflict names both temperatures");
ok(/first/.test(clash.conflicts[0].suggestion), "conflict suggests an order");

/* Same temperature overlapping is NOT a conflict */
eq(planSchedule([resolveDish(BREAST, 0), resolveDish(THIGHS, 0)], 1140).conflicts.length, 0, "both 425°F: dishes can share the oven");

/* Rest time is NOT oven time: turkey (325°F) rests while salmon (425°F) cooks */
eq(planSchedule([resolveDish(TURKEY, 0), resolveDish(SALMON, 0)], 1140).conflicts.length, 0, "turkey out & resting before salmon goes in: no conflict despite different temps");

/* Non-oven dishes never conflict */
eq(planSchedule([resolveDish(RICE, 0), resolveDish(EGGS, 0), resolveDish(POTATO, 0)], 1140).conflicts.length, 0, "stovetop/boiling dishes never raise oven conflicts");

console.log(fails ? `\n${fails} FAILURES` : "\nALL PLANNER TESTS PASS");
process.exit(fails ? 1 : 0);
