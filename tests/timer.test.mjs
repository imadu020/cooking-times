/* Timer tests — the state machine is timestamp-based, so these run
   against simulated clocks. node tests/timer.test.mjs */
import { createRequire } from "module";
const require = createRequire(import.meta.url);
const { makeTimer, setTimer, startTimer, pauseTimer, tickTimer, fmtClock } = require("../assets/js/app.js");

let fails = 0;
function eq(got, want, label) {
  if (got !== want) { console.log(`FAIL ${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`); fails++; }
  else console.log(`ok   ${label}`);
}

/* Clock formatting */
eq(fmtClock(0), "0:00", "fmtClock 0");
eq(fmtClock(9), "0:09", "fmtClock 9");
eq(fmtClock(65), "1:05", "fmtClock 65");
eq(fmtClock(600), "10:00", "fmtClock 600");
eq(fmtClock(3600), "1:00:00", "fmtClock 3600");
eq(fmtClock(3661), "1:01:01", "fmtClock 3661");
eq(fmtClock(-5), "0:00", "fmtClock clamps negatives");

/* Countdown against a simulated clock */
const T0 = 1_700_000_000_000;
let t = makeTimer(600);
eq(t.remaining, 600, "new timer holds its total");
eq(tickTimer(t, T0 + 60_000), 600, "not running: no drift");
startTimer(t, T0);
eq(tickTimer(t, T0 + 60_000), 540, "60 s elapsed -> 540 left");
eq(tickTimer(t, T0 + 599_000), 1, "599 s elapsed -> 1 left");
eq(tickTimer(t, T0 + 600_000), 0, "600 s elapsed -> 0");
eq(tickTimer(t, T0 + 900_000), 0, "overtime clamps at 0");

/* Pause and resume */
let p = makeTimer(600);
startTimer(p, T0);
pauseTimer(p, T0 + 120_000);
eq(p.remaining, 480, "paused at 120 s -> 480 banked");
eq(tickTimer(p, T0 + 999_000), 480, "paused timer does not move");
startTimer(p, T0 + 1_000_000);
eq(tickTimer(p, T0 + 1_000_000 + 480_000), 0, "resumed timer finishes on the banked remainder");

/* Restart after finish resets to total */
let r = makeTimer(300);
startTimer(r, T0);
tickTimer(r, T0 + 300_000);
pauseTimer(r, T0 + 300_000);
startTimer(r, T0 + 400_000);
eq(tickTimer(r, T0 + 400_000 + 150_000), 150, "start after finish restarts from total");

/* Set (custom minutes path) */
setTimer(r, 1500);
eq(r.remaining, 1500, "setTimer sets remaining");
eq(r.running, false, "setTimer stops the clock");

console.log(fails ? `\n${fails} FAILURES` : "\nALL TIMER TESTS PASS");
process.exit(fails ? 1 : 0);
