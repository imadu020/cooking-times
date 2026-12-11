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
/* Conventional oven-dial equivalents, matching every food page
   (400°F = 200°C site-wide) so the converter never disagrees with them. */
var OVEN_C = { 250: 120, 275: 140, 300: 150, 325: 165, 350: 175, 375: 190, 400: 200, 425: 220, 450: 230 };
function ovenC(f) { return OVEN_C[f] != null ? OVEN_C[f] : fToC(f); }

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

/* ---------------- meal planner core ----------------
   Backwards scheduling: a dish is ready at the serving time, so
   start = serve − (cook + rest). Planning uses the TOP of each published
   cook-time range, so a dish is ready by serving time, never after it.
   Rest minutes come from the dish's own published rest note (parsed by
   build.py into restMin — the upper end of a stated range). */
function parseServeTime(s) {
  var m = /^(\d{1,2}):(\d{2})$/.exec(String(s || "").trim());
  if (!m) return null;
  var h = parseInt(m[1], 10), mi = parseInt(m[2], 10);
  if (h > 23 || mi > 59) return null;
  return h * 60 + mi;
}
function fmtTimeOfDay(mins) {
  var t = ((Math.round(mins) % 1440) + 1440) % 1440;
  var h = Math.floor(t / 60), m = t % 60;
  return h + ":" + (m < 10 ? "0" : "") + m;
}
/* Flatten one database item + chosen method into a plannable dish. */
function resolveDish(item, methodIdx, donenessIdx) {
  var m = item.methods[methodIdx || 0];
  var lo, hi;
  if (m.kind === "doneness" && item.doneness) {
    var di = donenessIdx == null ? (item.doneness.length > 1 ? 1 : 0) : donenessIdx;
    var d = item.doneness[Math.min(di, item.doneness.length - 1)];
    lo = d[3]; hi = d[4];
  } else {
    var size = m.default_lb != null ? m.default_lb : (m.default_in != null ? m.default_in : null);
    var r = timeRange(m, size); lo = r[0]; hi = r[1];
  }
  return { slug: item.slug, name: item.name, methodName: m.name,
           tempF: m.tempF != null ? m.tempF : null, tempC: m.tempC != null ? m.tempC : null,
           isOven: !!m.isOven, cookLo: lo, cookHi: hi, restMin: item.restMin || 0,
           restLabel: item.rest || "" };
}
/* Two oven dishes conflict when their COOKING windows (rest excluded)
   overlap in time at different oven temperatures. One oven cannot hold
   two temperatures at once — flagged plainly, never silently merged. */
function detectConflicts(entries) {
  var out = [];
  for (var i = 0; i < entries.length; i++) for (var j = i + 1; j < entries.length; j++) {
    var a = entries[i], b = entries[j];
    if (!a.isOven || !b.isOven || a.tempF == null || b.tempF == null) continue;
    if (a.tempF === b.tempF) continue;
    var os = Math.max(a.startMin, b.startMin), oe = Math.min(a.cookEndMin, b.cookEndMin);
    if (os < oe) {
      var first = a.cookHi >= b.cookHi ? a : b, second = first === a ? b : a;
      out.push({ a: a, b: b, tempA: a.tempF, tempB: b.tempF, overlapStart: os, overlapEnd: oe,
        message: a.name + " needs " + a.tempF + "°F and " + b.name + " needs " + b.tempF +
          "°F in the oven at the same time (" + fmtTimeOfDay(os) + "–" + fmtTimeOfDay(oe) +
          "). One oven can't hold two temperatures at once.",
        suggestion: "Suggested order: cook the " + first.name + " first, take it out to rest " +
          "(or keep it warm), then cook the " + second.name + " — or move one dish to a different " +
          "method (pan, stovetop or air fryer) if it has one." });
    }
  }
  return out;
}
function planSchedule(dishes, serveMin) {
  var entries = dishes.map(function (d) {
    var cook = d.cookHi; /* plan on the top of the range: ready by serving, not after */
    var total = cook + (d.restMin || 0);
    var start = serveMin - total;
    return Object.assign({}, d, { cookMin: cook, totalMin: total, startMin: start,
                                  cookEndMin: start + cook, readyMin: serveMin });
  }).sort(function (x, y) { return x.startMin - y.startMin; });
  var events = [];
  entries.forEach(function (e) {
    events.push({ time: e.startMin, type: "start", slug: e.slug, cookMin: e.cookMin,
      text: "Start the " + e.name.toLowerCase() + " — " + e.methodName +
            (e.tempF ? ", " + e.tempF + "°F (" + e.tempC + "°C)" : "") +
            ", cooks " + fmtRange(e.cookLo, e.cookHi) });
    if (e.restMin > 0) events.push({ time: e.cookEndMin, type: "rest", slug: e.slug, cookMin: 0,
      text: e.name + " comes out — rest " + e.restMin + " min (" + e.restLabel + ")" });
    else events.push({ time: e.cookEndMin, type: "done", slug: e.slug, cookMin: 0,
      text: e.name + " is done — no rest needed, straight to the table at serving time" });
  });
  events.sort(function (x, y) { return x.time - y.time; });
  events.push({ time: serveMin, type: "serve", slug: null, cookMin: 0, text: "Serve everything" });
  return { serveMin: serveMin, entries: entries, events: events, conflicts: detectConflicts(entries) };
}

/* ---------------- oven-sharing optimiser ----------------
   Wave 1 flagged oven dishes whose COOKING windows overlap at different
   temperatures. This optimiser handles the opposite case: oven dishes at a
   COMPATIBLE temperature — the exact same tempF. (No tolerance is invented:
   the planner data carries one published temperature per method, no ranges,
   so exact matches are the only compatibility the data supports.)
   A group can share one oven load when, started together at the moment the
   longest-cooking dish would have started, EVERY dish still finishes its
   cook + its full published rest by the serving time. Dishes are never
   cooked for less than their published time (the top of the range, as the
   planner always uses); a shorter dish simply comes out earlier and rests
   longer — its rest shifts after removal, it is never shortened.
   If any dish would be ready after serving time, the group is refused:
   no offer is made and the normal timeline (and any conflict warnings)
   stand. Oven time is cooking time only — rest never counts as oven time. */
function optimiseOvenSharing(plan) {
  var byTemp = {};
  plan.entries.forEach(function (e) {
    if (!e.isOven || e.tempF == null) return;
    (byTemp[e.tempF] = byTemp[e.tempF] || []).push(e);
  });
  var groups = [];
  Object.keys(byTemp).forEach(function (tempKey) {
    var members = byTemp[tempKey];
    if (members.length < 2) return;
    var loadStart = Math.min.apply(null, members.map(function (e) { return e.startMin; }));
    var feasible = members.every(function (e) {
      return loadStart + e.cookMin + (e.restMin || 0) <= plan.serveMin;
    });
    if (!feasible) return;
    var combined = members.map(function (e) {
      var cookEnd = loadStart + e.cookMin;
      return Object.assign({}, e, { startMin: loadStart, cookEndMin: cookEnd,
        readyMin: cookEnd + (e.restMin || 0), combined: true,
        restShiftMin: (loadStart - e.startMin) });
    });
    var seqTotal = members.reduce(function (s, e) { return s + e.cookMin; }, 0);
    var loadSpan = Math.max.apply(null, combined.map(function (e) { return e.cookEndMin; })) - loadStart;
    groups.push({ tempF: members[0].tempF, tempC: members[0].tempC, loadStartMin: loadStart,
                  members: combined, savedMin: seqTotal - loadSpan, serveMin: plan.serveMin });
  });
  return groups;
}
/* Rebuild a plan with the optimiser's groups applied: combined dishes start
   together, their rests run after removal, every other dish is untouched,
   and events/conflicts are recomputed from the combined entries. Returns
   null when there is nothing combinable (caller keeps the original plan). */
function applyOvenSharing(plan) {
  var groups = optimiseOvenSharing(plan);
  if (!groups.length) return null;
  var combinedBySlug = {};
  groups.forEach(function (g) { g.members.forEach(function (e) { combinedBySlug[e.slug] = e; }); });
  var entries = plan.entries.map(function (e) { return combinedBySlug[e.slug] || e; })
    .sort(function (x, y) { return x.startMin - y.startMin; });
  var events = [];
  entries.forEach(function (e) {
    events.push({ time: e.startMin, type: "start", slug: e.slug, cookMin: e.cookMin,
      text: (e.combined ? "Into the shared oven load: " : "Start the ") + e.name.toLowerCase() + " — " + e.methodName +
            (e.tempF ? ", " + e.tempF + "°F (" + e.tempC + "°C)" : "") +
            ", cooks " + fmtRange(e.cookLo, e.cookHi) });
    if (e.restMin > 0) events.push({ time: e.cookEndMin, type: "rest", slug: e.slug, cookMin: 0,
      text: e.name + " comes out — rest " + e.restMin + " min (" + e.restLabel + ")" +
            (e.combined && e.readyMin < plan.serveMin ? " — ready " + fmtTimeOfDay(e.readyMin) + ", keeps warm until serving" : "") });
    else events.push({ time: e.cookEndMin, type: "done", slug: e.slug, cookMin: 0,
      text: e.name + " is done — no rest needed" + (e.combined && e.readyMin < plan.serveMin ? ", keeps warm until serving" : ", straight to the table at serving time") });
  });
  events.sort(function (x, y) { return x.time - y.time; });
  events.push({ time: plan.serveMin, type: "serve", slug: null, cookMin: 0, text: "Serve everything" });
  return { serveMin: plan.serveMin, entries: entries, events: events,
           conflicts: detectConflicts(entries), ovenGroups: groups, combined: true };
}

/* ---------------- shareable meal-plan link ----------------
   The chosen dishes (slug + method index) and the serving time ride in the
   URL query string — ?d=chicken-breast.0,white-rice.0&serve=18:00 — so a
   link rebuilds the identical plan in any browser. No server, no storage:
   the plan lives only in the link itself. Unknown slugs/methods and bad
   serving times are dropped/rejected, never guessed. */
function encodePlanLink(picksList, serveStr) {
  var d = picksList.map(function (p) { return p.slug + "." + (p.method || 0); }).join(",");
  return "?d=" + encodeURIComponent(d) + "&serve=" + encodeURIComponent(serveStr || "");
}
function decodePlanLink(search, validSlugs) {
  var params = {};
  String(search || "").replace(/^\?/, "").split("&").forEach(function (kv) {
    var i = kv.indexOf("=");
    if (i > 0) params[kv.slice(0, i)] = decodeURIComponent(kv.slice(i + 1));
  });
  var picksList = [];
  if (params.d) {
    params.d.split(",").forEach(function (tok) {
      var m = /^([a-z0-9-]+)\.(\d+)$/.exec(tok.trim());
      if (m && (!validSlugs || validSlugs[m[1]])) picksList.push({ slug: m[1], method: parseInt(m[2], 10) });
    });
  }
  var serve = params.serve && parseServeTime(params.serve) != null ? params.serve : null;
  return { picks: picksList, serve: serve };
}

/* ---------------- thickness scaling (steak) ----------------
   Only where the published data carries a rule. Steak's own published tip:
   times are totals for a 1-inch steak, "add roughly 2 minutes per extra
   ½ inch of thickness". thick = {base_in, add_per_half_in} surfaces exactly
   that rule from data_foods.py — nothing is extrapolated below the base
   thickness, because the published rule only speaks of EXTRA thickness. */
function thicknessRange(lo, hi, thick, inches) {
  if (lo == null || !thick || inches == null) return [lo, hi];
  var extra = Math.max(0, Math.round((inches - thick.base_in) / 0.5)) * thick.add_per_half_in;
  return [lo + extra, hi + extra];
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { fToC, ovenC, cToF, kgToLb, lbToKg, cmToIn, timeRange, afConvert,
                     fmtMin, fmtRange, fmtClock, makeTimer, setTimer, startTimer, pauseTimer, tickTimer,
                     parseServeTime, fmtTimeOfDay, resolveDish, detectConflicts, planSchedule,
                     optimiseOvenSharing, applyOvenSharing, encodePlanLink, decodePlanLink, thicknessRange };
}

/* ---------------- browser wiring ---------------- */
if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", function () {
    initFinder();
    initConverter();
    var plannerEl = document.getElementById("planner-data");
    if (plannerEl) initPlanner(JSON.parse(plannerEl.textContent));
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
    var c = unit.value === "F" ? ovenC(v) : v;
    var f = unit.value === "F" ? v : cToF(v);
    var af = afConvert(f, c, mins, mins);
    out.textContent = af.tempF + "°F (" + af.tempC + "°C) for about " + fmtMin(af.lo) +
      "  (from " + v + "°" + unit.value + " for " + fmtMin(mins) + ")";
  }
  [t, unit, time].forEach(function (el) { el.addEventListener("input", run); el.addEventListener("change", run); });
  run();
}

/* ---------------- meal planner wiring ----------------
   Plans are saved in localStorage on this device only — nothing is
   uploaded, there is no account. Key: cooktimes.plans.v1 */
function initPlanner(items) {
  var root = document.querySelector("[data-planner]");
  if (!root) return;
  var bySlug = {};
  items.forEach(function (it) { bySlug[it.slug] = it; });
  var serveIn = root.querySelector("[data-planner-serve]"),
      out = root.querySelector("[data-planner-out]"),
      status = root.querySelector("[data-planner-status]"),
      savedBox = root.querySelector("[data-planner-saved]"),
      shareIn = root.querySelector("[data-planner-share-link]"),
      KEY = "cooktimes.plans.v1",
      combineOn = false, /* oven-sharing optimiser is opt-in per render */
      stepTimers = {}; /* slug -> timer state machine (same core as dish pages) */

  function beep() {
    try {
      var ctx = beep.ctx || (beep.ctx = new (window.AudioContext || window.webkitAudioContext)());
      [0, 0.35].forEach(function (off) {
        var o = ctx.createOscillator(), g = ctx.createGain();
        o.frequency.value = 880; o.type = "sine";
        g.gain.setValueAtTime(0.0001, ctx.currentTime + off);
        g.gain.exponentialRampToValueAtTime(0.25, ctx.currentTime + off + 0.03);
        g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + off + 0.3);
        o.connect(g); g.connect(ctx.destination);
        o.start(ctx.currentTime + off); o.stop(ctx.currentTime + off + 0.32);
      });
    } catch (e) { /* flashing display still fires */ }
  }
  setInterval(function () {
    Object.keys(stepTimers).forEach(function (slug) {
      var t = stepTimers[slug];
      var disp = out.querySelector('[data-step-display="' + slug + '"]');
      if (!disp) return;
      var r = tickTimer(t, Date.now());
      disp.textContent = fmtClock(r);
      if (t.running && r <= 0) { pauseTimer(t, Date.now()); t.remaining = 0; disp.classList.add("done"); beep(); }
    });
  }, 250);

  function picks() {
    var list = [];
    root.querySelectorAll("[data-dish-check]").forEach(function (cb) {
      if (!cb.checked) return;
      var sel = root.querySelector('[data-dish-method="' + cb.getAttribute("data-dish-check") + '"]');
      list.push({ slug: cb.getAttribute("data-dish-check"), method: sel ? parseInt(sel.value, 10) : 0 });
    });
    return list;
  }

  function render() {
    var serve = parseServeTime(serveIn.value);
    var chosen = picks();
    if (serve == null) { out.innerHTML = '<p class="small">Pick a serving time to build the schedule.</p>'; return; }
    if (!chosen.length) { out.innerHTML = '<p class="small">Tick at least one dish above — the schedule appears here instantly.</p>'; return; }
    var dishes = chosen.map(function (p) { return resolveDish(bySlug[p.slug], p.method); });
    var basePlan = planSchedule(dishes, serve);
    var groups = optimiseOvenSharing(basePlan);
    var plan = basePlan;
    var html = "";
    if (combineOn && groups.length) {
      var combinedPlan = applyOvenSharing(basePlan);
      if (combinedPlan) plan = combinedPlan;
    }
    if (plan.combined) {
      plan.ovenGroups.forEach(function (g) {
        var names = g.members.map(function (e) { return e.name; }).join(" + ");
        html += '<div class="combine-box"><strong>One oven load at ' + g.tempF + '°F (' + g.tempC + '°C):</strong> ' +
                names + ' all go in together at ' + fmtTimeOfDay(g.loadStartMin) +
                '. The oven runs ' + fmtMin(g.savedMin) + ' less in total than cooking them back-to-back' +
                ' — everything still ready by ' + fmtTimeOfDay(plan.serveMin) +
                '. Shorter dishes come out when their time is up and rest (or keep warm) until serving.</div>';
      });
    }
    plan.conflicts.forEach(function (c) {
      html += '<div class="conflict-box"><strong>Oven temperature conflict:</strong> ' + c.message +
              "<br>" + c.suggestion + "</div>";
    });
    if (!plan.combined) groups.forEach(function (g) {
      var names = g.members.map(function (e) { return e.name; }).join(" + ");
      html += '<div class="combine-box"><strong>Oven-sharing:</strong> ' + names + ' all cook at ' + g.tempF +
              '°F — they can share one oven load and still be ready by ' + fmtTimeOfDay(serve) +
              '. <button type="button" class="btn ghost tl-btn" data-combine-oven>Combine into one oven load</button></div>';
    });
    html += '<ol class="timeline">';
    plan.events.forEach(function (ev) {
      html += '<li class="tl-step tl-' + ev.type + '"><span class="tl-time">' + fmtTimeOfDay(ev.time) + "</span>" +
              '<span class="tl-text">' + ev.text + "</span>";
      if (ev.type === "start") {
        html += ' <span class="tl-timer"><button type="button" class="btn ghost tl-btn" data-step-timer="' + ev.slug +
                '" data-minutes="' + ev.cookMin + '">Start timer (' + fmtMin(ev.cookMin) + ')</button>' +
                ' <span class="tl-display" data-step-display="' + ev.slug + '">' + fmtClock(ev.cookMin * 60) + "</span></span>";
      }
      html += "</li>";
    });
    html += "</ol>";
    html += '<p class="small">Planned on the top of each dish\'s published time range, plus its published rest, ' +
            'so everything is ready by ' + fmtTimeOfDay(serve) + ' — the thermometer is still the final word for each dish.</p>';
    out.innerHTML = html;
    var combineBtn = out.querySelector("[data-combine-oven]");
    if (combineBtn) combineBtn.addEventListener("click", function () { combineOn = true; render(); });
    if (shareIn) shareIn.value = window.location.origin + window.location.pathname + encodePlanLink(chosen, serveIn.value);
    out.querySelectorAll("[data-step-timer]").forEach(function (b) {
      b.addEventListener("click", function () {
        var slug = b.getAttribute("data-step-timer"), mins = parseInt(b.getAttribute("data-minutes"), 10);
        var t = stepTimers[slug] || (stepTimers[slug] = makeTimer(mins * 60));
        if (t.running) { pauseTimer(t, Date.now()); b.textContent = "Resume timer"; }
        else {
          if (tickTimer(t, Date.now()) <= 0) setTimer(t, mins * 60);
          var disp = out.querySelector('[data-step-display="' + slug + '"]');
          if (disp) disp.classList.remove("done");
          startTimer(t, Date.now()); b.textContent = "Pause timer";
        }
      });
    });
  }

  function loadPlans() { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; } }
  function paintSaved() {
    var plans = loadPlans();
    if (!plans.length) { savedBox.innerHTML = '<p class="small">No saved plans yet on this device.</p>'; return; }
    savedBox.innerHTML = plans.map(function (p, i) {
      return '<div class="saved-plan"><span><strong>' + p.name + '</strong> <span class="small">serving ' + p.serve +
             ' · saved on this device</span></span>' +
             '<span><button type="button" class="btn ghost tl-btn" data-plan-load="' + i + '">Load</button> ' +
             '<button type="button" class="btn ghost tl-btn" data-plan-del="' + i + '">Delete</button></span></div>';
    }).join("");
    savedBox.querySelectorAll("[data-plan-load]").forEach(function (b) {
      b.addEventListener("click", function () {
        var p = loadPlans()[parseInt(b.getAttribute("data-plan-load"), 10)];
        if (!p) return;
        serveIn.value = p.serve;
        root.querySelectorAll("[data-dish-check]").forEach(function (cb) { cb.checked = false; });
        p.picks.forEach(function (pk) {
          var cb = root.querySelector('[data-dish-check="' + pk.slug + '"]'),
              sel = root.querySelector('[data-dish-method="' + pk.slug + '"]');
          if (cb) cb.checked = true;
          if (sel) sel.value = String(pk.method);
        });
        status.textContent = "Loaded: " + p.name + " (saved on this device).";
        render();
      });
    });
    savedBox.querySelectorAll("[data-plan-del]").forEach(function (b) {
      b.addEventListener("click", function () {
        var plans = loadPlans();
        plans.splice(parseInt(b.getAttribute("data-plan-del"), 10), 1);
        try { localStorage.setItem(KEY, JSON.stringify(plans)); } catch (e) {}
        paintSaved();
      });
    });
  }

  var saveBtn = root.querySelector("[data-planner-save]");
  if (saveBtn) saveBtn.addEventListener("click", function () {
    var chosen = picks();
    if (!chosen.length) { status.textContent = "Tick at least one dish before saving."; return; }
    var plans = loadPlans();
    var name = "Meal plan — serve " + serveIn.value + ", " + chosen.length + (chosen.length === 1 ? " dish" : " dishes");
    plans.unshift({ name: name, serve: serveIn.value, picks: chosen, savedAt: new Date().toISOString() });
    try { localStorage.setItem(KEY, JSON.stringify(plans)); status.textContent = "Saved on this device: " + name + "."; }
    catch (e) { status.textContent = "Saving failed — this browser blocked local storage."; }
    paintSaved();
  });

  root.querySelectorAll("[data-dish-check],[data-dish-method]").forEach(function (el) {
    el.addEventListener("change", render);
  });
  serveIn.addEventListener("input", render);
  serveIn.addEventListener("change", render);

  /* Shareable plan link: ?d=slug.method,…&serve=HH:MM rebuilds this plan. */
  var copyBtn = root.querySelector("[data-planner-copy-link]");
  if (copyBtn && shareIn) copyBtn.addEventListener("click", function () {
    shareIn.select();
    function done() { status.textContent = "Plan link copied — anyone opening it sees this exact plan."; }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(shareIn.value).then(done, function () {
        try { document.execCommand("copy"); done(); } catch (e) { status.textContent = "Copy the link from the box above."; }
      });
    } else {
      try { document.execCommand("copy"); done(); } catch (e) { status.textContent = "Copy the link from the box above."; }
    }
  });
  try {
    var linked = decodePlanLink(window.location.search, bySlug);
    if (linked.picks.length) {
      if (linked.serve) serveIn.value = linked.serve;
      root.querySelectorAll("[data-dish-check]").forEach(function (cb) { cb.checked = false; });
      linked.picks.forEach(function (pk) {
        var cb = root.querySelector('[data-dish-check="' + pk.slug + '"]'),
            sel = root.querySelector('[data-dish-method="' + pk.slug + '"]');
        if (cb) cb.checked = true;
        if (sel && sel.options[pk.method]) sel.value = String(pk.method);
      });
      status.textContent = "Opened from a shared plan link — this is the exact plan the link describes.";
    }
  } catch (e) { /* a malformed link just leaves the default plan */ }

  paintSaved();
  render();
}

function initItem(data) {
  var state = { method: 0, size: null, unit: "lb", doneness: data.doneness ? 1 : 0, thickness: null, thickUnit: "in" };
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
      /* Thickness scaling only where the method carries the food's own
         published rule (steak: +~2 min per extra ½ inch over 1 inch). */
      if (m.thick) return thicknessRange(d[3], d[4], m.thick, state.thickness == null ? m.thick.base_in : state.thickness);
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
    if (m.thick) {
      if (state.thickness == null) state.thickness = m.thick.base_in;
      html += '<div class="calc-controls"><label class="fld">Thickness ' +
        '<input type="number" data-thick-num min="' + m.thick.base_in + '" max="3" step="0.5"></label>' +
        '<span class="unit-toggle"><button type="button" data-thick-unit="in">inches</button>' +
        '<button type="button" data-thick-unit="cm">cm</button></span></div>' +
        '<input type="range" data-thick-range min="' + m.thick.base_in + '" max="3" step="0.5" aria-label="Thickness in inches">' +
        '<p class="small">Published times are for a ' + m.thick.base_in + '-inch steak. This site\'s published rule adds about ' +
        m.thick.add_per_half_in + ' minutes per extra ½ inch — the rule only covers extra thickness, and the thermometer still decides.</p>';
    }
    controls.innerHTML = html;

    var tNum = controls.querySelector("[data-thick-num]"),
        tRange = controls.querySelector("[data-thick-range]");
    function paintThick() {
      if (!tNum) return;
      var v = state.thickUnit === "cm" ? state.thickness * 2.54 : state.thickness;
      tNum.value = Math.round(v * 100) / 100;
      if (tRange) tRange.value = state.thickness;
      controls.querySelectorAll("[data-thick-unit]").forEach(function (b) {
        b.classList.toggle("active", b.getAttribute("data-thick-unit") === state.thickUnit);
      });
    }
    if (tNum) {
      tNum.addEventListener("input", function () {
        var v = parseFloat(tNum.value);
        if (isNaN(v) || v <= 0) return;
        state.thickness = state.thickUnit === "cm" ? cmToIn(v) : v;
        if (tRange) tRange.value = state.thickness;
        refresh();
      });
      tRange.addEventListener("input", function () {
        state.thickness = parseFloat(tRange.value);
        paintThick(); refresh();
      });
      controls.querySelectorAll("[data-thick-unit]").forEach(function (b) {
        b.addEventListener("click", function () {
          state.thickUnit = b.getAttribute("data-thick-unit"); paintThick();
        });
      });
      paintThick();
    }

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
      state.thickness = null;
      document.querySelectorAll("[data-method]").forEach(function (x, i) {
        x.classList.toggle("active", i === state.method);
      });
      renderControls();
    });
  });

  renderControls();
}
