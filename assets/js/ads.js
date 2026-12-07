/* CookTimes — ad loader (fleet pattern).
   Adsterra registration is part of the launch chain: slots stay EMPTY
   (placeholders) until the site's own invoke keys exist, then they are
   pasted into ADS_CONFIG below exactly like sibling sites.
   page-top = 728x90 banner · after-answer (food pages, below the answer
   cells) = 300x250 · planner-results (below the meal-planner timeline,
   on /meal-planner/ and the homepage planner) = 300x250 ·
   page-bottom = 300x250 banner + Native banner.
   No popunder, no social bar — ever. Empty slots remove themselves. */
window.ADS_CONFIG = {
  slots: {
    /* "page-top": "<script>atOptions={'key':'PASTE_728x90_KEY','format':'iframe','height':90,'width':728,'params':{}};</script><script data-cfasync=\"false\" src=\"https://HOST/22/PASTE_728x90_KEY/invoke.js\"></script>", */
    /* "after-answer": "<script>atOptions={'key':'PASTE_AFTER_ANSWER_300x250_KEY','format':'iframe','height':250,'width':300,'params':{}};</script><script data-cfasync=\"false\" src=\"https://HOST/22/PASTE_AFTER_ANSWER_300x250_KEY/invoke.js\"></script>", */
    /* "planner-results": "<script>atOptions={'key':'PASTE_PLANNER_300x250_KEY','format':'iframe','height':250,'width':300,'params':{}};</script><script data-cfasync=\"false\" src=\"https://HOST/22/PASTE_PLANNER_300x250_KEY/invoke.js\"></script>", */
    /* "page-bottom": "<script>atOptions={'key':'PASTE_300x250_KEY','format':'iframe','height':250,'width':300,'params':{}};</script><script data-cfasync=\"false\" src=\"https://HOST/22/PASTE_300x250_KEY/invoke.js\"></script><script async fetchpriority=\"high\" data-cfasync=\"false\" src=\"https://HOST/21/PASTE_NATIVE_KEY/invoke.js\"></script><div id=\"container-PASTE_NATIVE_KEY\"></div>" */
  },
  /* Labelled footer Smartlink goes here when the site's key exists:
     smartlink: "https://HOST/4/PASTE_SMARTLINK_KEY" (rendered in the footer as "Sponsored") */
  smartlink: ""
};
(function () {
  var cfg = window.ADS_CONFIG || { slots: {} };
  function fill(slot) {
    var code = cfg.slots[slot.getAttribute("data-slot")];
    if (!code) return false;
    var label = document.createElement("div");
    label.className = "ad-label";
    label.textContent = "Advertisement";
    slot.appendChild(label);
    var box = document.createElement("div");
    box.innerHTML = code;
    slot.appendChild(box);
    /* Adsterra codes are script tags — re-run them so they execute */
    box.querySelectorAll("script").forEach(function (old) {
      var s = document.createElement("script");
      for (var i = 0; i < old.attributes.length; i++) {
        s.setAttribute(old.attributes[i].name, old.attributes[i].value);
      }
      s.textContent = old.textContent;
      old.replaceWith(s);
    });
    slot.classList.add("filled");
    return true;
  }
  function run() {
    document.querySelectorAll(".ad-slot[data-slot]").forEach(function (slot) {
      if (!fill(slot)) {
        /* No code yet: remove the empty slot so no blank box ever shows */
        setTimeout(function () { slot.remove(); }, 4500);
      }
    });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else { run(); }
})();
