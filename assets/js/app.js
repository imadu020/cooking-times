/* CookTimes — calculator, timer, finder & converter.
   The pure core (timeRange / afConvert / timer state machine) is exported
   for Node so tests/calc.test.mjs and tests/timer.test.mjs can verify the
   exact maths the pages run. Everything runs in the visitor's browser. */
"use strict";

/* ---------------- pure core ---------------- */
function fToC(f) { return Math.round((f - 32) * 5 / 9); }
function cToF(c) { return Math.round(c * 9 / 5 + 32); }
function kgToLb(kg) { return kg * 2.20462; }
function lbToKg(lb) { return lb / 2.20462; }
function cmToIn(cm) { return cm / 2.54; }

function timeRange(m, size) {
  if (!m) return [null, null];
  if (m.kind === "fixed" || m.kind === "doneness") return [m.lo, m.hi];
  if (m.kind === "per_lb") {
    return [Math.round(m.lo * size + (m.base_lo || 0)), Math.round(m.hi * size + (m.base_hi || 0))];
  }
  if (m.kind === "per_inch") return [Math.round(m.lo * size), Math.round(m.hi * size)];
  if (m.kind === "bands") {
    for (var i = 0; i < m.bands.length; i++) {
      if (size <= m.bands[i][0]) return [m.bands[i][1], m.bands[i][2]];
    }
    var last = m.bands[m.bands.length - 1];
    return [last[1], last[2]];
  }
  return [null, null];
}

/* Air-fryer rule of thumb: 20°C lower, 25% less time. */
function afConvert(tempF, tempC, lo, hi) {
  var c = tempC - 20;
  return { tempF: cToF(c), tempC: c, lo: Math.round(lo * 0.75), hi: Math.round(hi * 0.75) };
}

function fmtMin(m) {
  m = Math.round(m);
  if (m < 60) return m + " min";
  var h = Math.floor(m / 60), r = m % 60;
  return r ? h + " h " + (r < 10 ? "0" : "") + r + " min" : h + " h";
}
function fmtRange(lo, hi) {
  if (lo == null) return "—";
  return lo === hi ? fmtMin(lo) : fmtMin(lo) + " – " + fmtMin(hi);
}
function fmtClock(sec) {
  sec = Math.max(0, Math.round(sec));
  var h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
  var ss = (s < 10 ? "0" : "") + s;
  if (h > 0) return h + ":" + (m < 10 ? "0" : "") + m + ":" + ss;
  return m + ":" + ss;
}

/* Timer state machine — timestamp based, so a background tab can't drift it. */
function makeTimer(totalSec) {
  return { total: totalSec, remaining: totalSec, running: false, endAt: null };
}
function setTimer(t, sec) {
  t.total = sec; t.remaining = sec; t.running = false; t.endAt = null; return t;
}
function startTimer(t, now) {
  if (t.remaining <= 0) t.remaining = t.total;
  t.running = true; t.endAt = now + t.remaining * 1000; return t;
}
function pauseTimer(t, now) {
  if (t.running) t.remaining = Math.max(0, Math.round((t.endAt - now) / 1000));
  t.running = false; t.endAt = null; return t;
}
function tickTimer(t, now) {
  if (!t.running) return t.remaining;
  return Math.max(0, Math.round((t.endAt - now) / 1000));
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { fToC, cToF, kgToLb, lbToKg, cmToIn, timeRange, afConvert,
                     fmtMin, fmtRange, fmtClock, makeTimer, setTimer, startTimer, pauseTimer, tickTimer };
}

/* ---------------- browser wiring ---------------- */
if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", function () {
    initFinder();
    initConverter();
    var dataEl = document.getElementById("item-data");
    if (dataEl) initItem(JSON.parse(dataEl.textContent));
  });
}

function initFinder() {
  var input = document.querySelector("[data-finder]");
  if (!input) return;
  var grid = document.querySelector("[data-finder-grid]");
  var status = document.querySelector("[data-finder-status]");
  var cards = Array.prototype.slice.call(grid.querySelectorAll(".item-card"));
  input.addEventListener("input", function () {
    var q = input.value.trim().toLowerCase(), shown = 0;
    cards.forEach(function (c) {
      var hit = !q || c.getAttribute("data-search").indexOf(q) !== -1;
      c.style.display = hit ? "" : "none";
      if (hit) shown++;
    });
    status.textContent = q ? (shown ? shown + (shown === 1 ? " food matches" : " foods match") : "No match — try a simpler word, e.g. “chicken”") : "";
  });
}

function initConverter() {
  var t = document.querySelector("[data-af-temp]");
  if (!t) return;
  var unit = document.querySelector("[data-af-unit]"),
      time = document.querySelector("[data-af-time]"),
      out = document.querySelector("[data-af-out]");
  function run() {
    var v = parseFloat(t.value), mins = parseFloat(time.value);
    if (isNaN(v) || isNaN(mins)) { out.textContent = "—"; return; }
    var c = unit.value === "F" ? fToC(v) : v;
    var f = unit.value === "F" ? v : cToF(v);
    var af = afConvert(f, c, mins, mins);
    out.textContent = af.tempF + "°F (" + af.tempC + "°C) for about " + fmtMin(af.lo) +
      "  (from " + v + "°" + unit.value + " for " + fmtMin(mins) + ")";
  }
  [t, unit, time].forEach(function (el) { el.addEventListener("input", run); el.addEventListener("change", run); });
  run();
}

function initItem(data) {
  var state = { method: 0, size: null, unit: "lb", doneness: data.doneness ? 1 : 0 };
  var controls = document.querySelector("[data-calc-controls]"),
      out = document.querySelector("[data-calc-out]"),
      basis = document.querySelector("[data-calc-basis]"),
      line = document.querySelector("[data-method-line]"),
      timer = makeTimer(30 * 60),
      presetSec = null;

  var disp = document.querySelector("[data-timer-display]"),
      toggle = document.querySelector("[data-timer-toggle]"),
      resetB = document.querySelector("[data-timer-reset]"),
      custom = document.querySelector("[data-timer-custom]"),
      setB = document.querySelector("[data-timer-set]");

  function beep() {
    try {
      var ctx = beep.ctx || (beep.ctx = new (window.AudioContext || window.webkitAudioContext)());
      [0, 0.35, 0.7].forEach(function (off) {
        var o = ctx.createOscillator(), g = ctx.createGain();
        o.frequency.value = 880; o.type = "sine";
        g.gain.setValueAtTime(0.0001, ctx.currentTime + off);
        g.gain.exponentialRampToValueAtTime(0.25, ctx.currentTime + off + 0.03);
        g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + off + 0.3);
        o.connect(g); g.connect(ctx.destination);
        o.start(ctx.currentTime + off); o.stop(ctx.currentTime + off + 0.32);
      });
    } catch (e) { /* audio is a bonus; the flashing display still fires */ }
  }

  function paintTimer() {
    var r = tickTimer(timer, Date.now());
    disp.textContent = fmtClock(r);
    if (timer.running && r <= 0) {
      pauseTimer(timer, Date.now()); timer.remaining = 0;
      disp.classList.add("done"); toggle.textContent = "Start timer"; beep();
    }
  }
  setInterval(paintTimer, 250);

  toggle.addEventListener("click", function () {
    if (timer.running) { pauseTimer(timer, Date.now()); toggle.textContent = "Resume timer"; }
    else {
      if (tickTimer(timer, Date.now()) <= 0) setTimer(timer, presetSec || 30 * 60);
      disp.classList.remove("done");
      startTimer(timer, Date.now()); toggle.textContent = "Pause timer";
    }
    paintTimer();
  });
  resetB.addEventListener("click", function () {
    setTimer(timer, presetSec || 30 * 60);
    disp.classList.remove("done"); toggle.textContent = "Start timer"; paintTimer();
  });
  setB.addEventListener("click", function () {
    var v = parseFloat(custom.value);
    if (!isNaN(v) && v > 0) {
      setTimer(timer, Math.round(v * 60));
      disp.classList.remove("done"); toggle.textContent = "Start timer"; paintTimer();
    }
  });

  function currentRange() {
    var m = data.methods[state.method];
    if (m.kind === "doneness" && data.doneness) {
      var d = data.doneness[Math.min(state.doneness, data.doneness.length - 1)];
      return [d[3], d[4]];
    }
    return timeRange(m, state.size);
  }

  function refresh() {
    var m = data.methods[state.method];
    var r = currentRange();
    var tempTxt = m.tempF ? " at " + m.tempF + "°F (" + m.tempC + "°C)" : "";
    line.textContent = m.name + (m.kind === "doneness" && data.doneness
      ? " — " + data.doneness[Math.min(state.doneness, data.doneness.length - 1)][0] : "");
    var donTxt = "";
    if (data.doneness && m.kind !== "doneness") {
      var dd = data.doneness[Math.min(state.doneness, data.doneness.length - 1)];
      if (dd[1]) donTxt = "  ·  Target: " + dd[0].split(" — ")[0] + " " + dd[1] + "°F (" + dd[2] + "°C)";
    }
    out.textContent = fmtRange(r[0], r[1]) + tempTxt + donTxt;
    basis.textContent = m.basis || "";
    if (r[0] != null) {
      presetSec = Math.round(((r[0] + r[1]) / 2) * 60);
      if (!timer.running) { setTimer(timer, presetSec); paintTimer(); }
    }
    paintDoneness();
  }

  function paintDoneness() {
    controls.querySelectorAll("[data-doneness]").forEach(function (b, i) {
      b.classList.toggle("active", i === state.doneness);
    });
  }

  function donenessButtons() {
    if (!data.doneness) return "";
    var btns = data.doneness.map(function (d, i) {
      var sub = d[1] ? d[1] + "°F (" + d[2] + "°C)" : (d[3] != null ? fmtRange(d[3], d[4]) : "");
      return '<button type="button" class="tab" data-doneness="' + i + '">' + d[0].split(" — ")[0] + "<small>" + sub + "</small></button>";
    }).join("");
    return '<div><p class="fld-label">Doneness</p><div class="doneness-row">' + btns + "</div></div>";
  }

  function renderControls() {
    var m = data.methods[state.method];
    if ((m.kind === "per_lb" || m.kind === "bands") && state.unit !== "lb" && state.unit !== "kg") state.unit = "lb";
    if (m.kind === "per_inch" && state.unit !== "in" && state.unit !== "cm") state.unit = "in";
    var html = "";
    if (m.kind === "per_lb" || m.kind === "bands") {
      if (state.size == null) state.size = m.default_lb;
      html = '<div class="calc-controls"><label class="fld">Weight ' +
        '<input type="number" data-size-num min="0.5" max="40" step="0.5"></label>' +
        '<span class="unit-toggle"><button type="button" data-unit="lb">lb</button>' +
        '<button type="button" data-unit="kg">kg</button></span></div>' +
        '<input type="range" data-size-range min="1" max="24" step="0.5" aria-label="Weight in pounds">' +
        donenessButtons();
    } else if (m.kind === "per_inch") {
      if (state.size == null) state.size = m.default_in;
      html = '<div class="calc-controls"><label class="fld">Thickness ' +
        '<input type="number" data-size-num min="0.25" max="6" step="0.25"></label>' +
        '<span class="unit-toggle"><button type="button" data-unit="in">inches</button>' +
        '<button type="button" data-unit="cm">cm</button></span></div>' +
        '<input type="range" data-size-range min="0.25" max="3" step="0.25" aria-label="Thickness in inches">' +
        donenessButtons();
    } else if (m.kind === "doneness") {
      html = donenessButtons();
    } else {
      html = donenessButtons();
    }
    controls.innerHTML = html;

    var num = controls.querySelector("[data-size-num]"),
        range = controls.querySelector("[data-size-range]");
    function paintSize() {
      if (!num) return;
      var v = state.unit === "kg" ? lbToKg(state.size) : (state.unit === "cm" ? state.size * 2.54 : state.size);
      num.value = Math.round(v * 100) / 100;
      if (range) range.value = state.size;
      controls.querySelectorAll("[data-unit]").forEach(function (b) {
        b.classList.toggle("active", b.getAttribute("data-unit") === state.unit);
      });
    }
    if (num) {
      num.addEventListener("input", function () {
        var v = parseFloat(num.value);
        if (isNaN(v) || v <= 0) return;
        state.size = state.unit === "kg" ? kgToLb(v) : (state.unit === "cm" ? cmToIn(v) : v);
        if (range) range.value = state.size;
        refresh();
      });
      range.addEventListener("input", function () {
        state.size = parseFloat(range.value);
        paintSize(); refresh();
      });
      controls.querySelectorAll("[data-unit]").forEach(function (b) {
        b.addEventListener("click", function () {
          state.unit = b.getAttribute("data-unit"); paintSize();
        });
      });
    }
    controls.querySelectorAll("[data-doneness]").forEach(function (b) {
      b.addEventListener("click", function () {
        state.doneness = parseInt(b.getAttribute("data-doneness"), 10);
        refresh();
      });
    });
    paintSize();
    refresh();
  }

  document.querySelectorAll("[data-method]").forEach(function (b) {
    b.addEventListener("click", function () {
      state.method = parseInt(b.getAttribute("data-method"), 10);
      state.size = null;
      document.querySelectorAll("[data-method]").forEach(function (x, i) {
        x.classList.toggle("active", i === state.method);
      });
      renderControls();
    });
  });

  renderControls();
}
