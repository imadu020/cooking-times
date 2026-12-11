/* Calculator maths tests — run the exact pure core the pages run.
   node tests/calc.test.mjs */
import { createRequire } from "module";
const require = createRequire(import.meta.url);
const { timeRange, afConvert, fToC, ovenC, cToF, kgToLb, fmtMin, fmtRange } = require("../assets/js/app.js");

let fails = 0;
function eq(got, want, label) {
  const g = JSON.stringify(got), w = JSON.stringify(want);
  if (g !== w) { console.log(`FAIL ${label}: got ${g}, want ${w}`); fails++; }
  else console.log(`ok   ${label}`);
}

/* Whole chicken: 20 min/lb + 15 at 375°F */
const chicken = { kind: "per_lb", lo: 20, hi: 20, base_lo: 15, base_hi: 15, default_lb: 4 };
eq(timeRange(chicken, 4), [95, 95], "whole chicken 4 lb = 95 min");
eq(timeRange(chicken, 5), [115, 115], "whole chicken 5 lb = 115 min");
eq(timeRange(chicken, kgToLb(2)), [103, 103], "whole chicken 2 kg (4.41 lb) = 103 min");

/* Turkey: USDA bands */
const turkey = { kind: "bands", default_lb: 12, bands: [[12, 165, 180], [14, 180, 225], [18, 225, 255], [20, 255, 270], [24, 270, 300]] };
eq(timeRange(turkey, 10), [165, 180], "turkey 10 lb band");
eq(timeRange(turkey, 12), [165, 180], "turkey 12 lb band edge");
eq(timeRange(turkey, 13), [180, 225], "turkey 13 lb band");
eq(timeRange(turkey, 20), [255, 270], "turkey 20 lb band");
eq(timeRange(turkey, 30), [270, 300], "turkey 30 lb clamps to last band");

/* Turkey breast: 18–22 min/lb */
eq(timeRange({ kind: "per_lb", lo: 18, hi: 22, base_lo: 0, base_hi: 0 }, 5), [90, 110], "turkey breast 5 lb");

/* Fish: 10 minutes per inch */
const fish = { kind: "per_inch", lo: 10, hi: 10, default_in: 1 };
eq(timeRange(fish, 1), [10, 10], "fish 1 inch = 10 min");
eq(timeRange(fish, 1.5), [15, 15], "fish 1.5 inch = 15 min");
eq(timeRange(fish, 0.5), [5, 5], "fish 0.5 inch = 5 min");

/* Meatloaf: 28–32 min/lb */
eq(timeRange({ kind: "per_lb", lo: 28, hi: 32, base_lo: 0, base_hi: 0 }, 2), [56, 64], "meatloaf 2 lb");

/* Fixed passthrough */
eq(timeRange({ kind: "fixed", lo: 18, hi: 22 }, 99), [18, 22], "fixed ignores size");

/* Air fryer conversion: −20°C, −25% time */
eq(afConvert(400, 200, 40, 50), { tempF: 356, tempC: 180, lo: 30, hi: 38 }, "AF convert 400°F/200°C, 40–50 min");
eq(afConvert(425, 220, 20, 24), { tempF: 392, tempC: 200, lo: 15, hi: 18 }, "AF convert 425°F/220°C, 20–24 min");

/* Converter must agree with food pages: conventional oven equivalents */
eq(ovenC(400), 200, "oven 400°F = 200°C (site convention)");
eq(ovenC(425), 220, "oven 425°F = 220°C (site convention)");
eq(afConvert(425, ovenC(425), 18, 22), { tempF: 392, tempC: 200, lo: 14, hi: 17 }, "converter 425°F oven = chicken-breast page air-fryer strip");
eq(ovenC(410), 210, "non-standard 410°F converts exactly");

/* Unit conversions match the published chart */
eq(fToC(165), 74, "165°F = 74°C");
eq(fToC(212), 100, "212°F = 100°C");
eq(cToF(75), 167, "75°C (FSA) = 167°F");
eq(Math.round(kgToLb(1) * 100) / 100, 2.2, "1 kg ≈ 2.20 lb");

/* Formatting */
eq(fmtMin(45), "45 min", "fmtMin 45");
eq(fmtMin(120), "2 h", "fmtMin 120");
eq(fmtRange(95, 95), "1 h 35 min", "fmtRange single");
eq(fmtRange(18, 22), "18 min – 22 min", "fmtRange pair");

console.log(fails ? `\n${fails} FAILURES` : "\nALL CALC TESTS PASS");
process.exit(fails ? 1 : 0);
