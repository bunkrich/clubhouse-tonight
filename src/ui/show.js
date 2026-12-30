/* Clubhouse Tonight v2: the show pages' one script (the show pages and /wwhl). No libraries, no requests.
   A show page is built once a day, at about 6:15 AM ET. As the day goes on this keeps the next-up card, the answer line at
   the top and the list under it true. The list never repeats the card (DESIGN 4.7). The rules:
     - the card shown is the first whose airing has not ended; while it is on, its label and the answer say "On now"
     - an episode that has just aired keeps the card until its TV night is over at 6:00 AM ET (data-day), unless the next
       card is already on the air: the answer says "New episode aired tonight at 8:00 PM ET ...", and a label that does
       not already say "Tonight's" says "Aired tonight" (a page left open through the airing goes back to its own label
       after "On now", so it reads as a page opened then does). Until then the episode is on no list (the list of aired episodes
       is written at build time), so rolling on at the end of the airing hid it all night, and moved the page under the
       reader (audit UX-01, PERF-02, Dec 23, 2026)
     - when every listed airing has ended and its night is over, the last card stays, labelled "Latest episode · aired",
       and "Tonight · 9:15 PM ET" no longer says tonight: the date tile beside it names the day
     - once the card's episode is on Peacock (data-drop), "Peacock · Thu 6 AM" turns into Watch on Peacock
     - a list row is hidden once its airing has ended, or while its episode is the card's; an empty "Coming Up" goes too
   The build writes each card's start, end, TV night, Peacock drop and answer into data-start, data-end, data-day,
   data-drop and data-ans. */
(function () {
  "use strict";
  var d = document, cards = [].slice.call(d.querySelectorAll(".next[data-end]"));
  if (!cards.length) return;
  var at = function (el, name) { return Date.parse(el.getAttribute(name)); };
  var day = function (c) { return at(c, c.hasAttribute("data-day") ? "data-day" : "data-end"); };
  var built = cards.map(function (c) { var l = c.querySelector('[data-fact="label"]'); return l ? l.textContent : ""; });
  var PLAY = '<svg width="10" height="10" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 1.8v8.4L10 6z" fill="currentColor"/></svg>';
  function roll() {
    var now = Date.now(), i = 0;
    while (i < cards.length && at(cards[i], "data-end") <= now) i++;
    var next = cards[i], last = cards[i - 1];
    var cur = last && now < day(last) && !(next && at(next, "data-start") <= now) ? last : next || last;
    cards.forEach(function (c) { c.hidden = c !== cur; });
    var aired = at(cur, "data-end") <= now, tonight = aired && now < day(cur), on = !aired && at(cur, "data-start") <= now;
    var label = cur.querySelector('[data-fact="label"]');
    /* "Tonight's new episode" stays true until 6:00 AM, and a shorter label would unwrap the line and move the card */
    var was = built[cards.indexOf(cur)];
    if (label) label.textContent = on ? "On now" : !aired ? was : !tonight ? "Latest episode · aired" : /^Tonight's/.test(was) ? was : "Aired tonight";
    var ans = d.getElementById("ans"), words = cur.getAttribute("data-ans");
    if (ans && words) {
      if (aired && !tonight) ans.textContent = "No new episode listed yet. This page updates every morning.";
      /* "Next new episode: tonight at 8:00 PM ET" turns into "New episode aired tonight at 8:00 PM ET": as long, so the
         line wraps the same and nothing under it moves */
      else ans.innerHTML = on ? words.replace(/^<b>(Next new episode|Season premiere|Next WWHL)/, "<b>On now")
        : aired ? words.replace(/^<b>(Next new episode|Season premiere|Next WWHL): /, function (m, w) { return "<b>" + (w === "Next new episode" ? "New episode" : w === "Next WWHL" ? "WWHL" : w) + " aired "; }) : words;
    }
    var when = cur.querySelector('[data-fact="when"]'), t = cur.querySelector(".dt"), w = when && when.firstChild;
    if (aired && !tonight && t && w && w.nodeType === 3 && /^Tonight · /.test(w.nodeValue)) {
      var sr = d.createElement("span");
      sr.className = "sr";
      sr.textContent = t.getAttribute("data-w") + ", " + t.getAttribute("data-m") + " " + t.firstChild.getAttribute("data-d") + " · ";
      w.nodeValue = w.nodeValue.replace(/^Tonight · /, "");
      when.insertBefore(sr, w);
    }
    var pk = cur.querySelector("a.pk:not(.live)");
    if (pk && cur.hasAttribute("data-drop") && at(cur, "data-drop") <= now) {
      pk.className = "pk live";
      pk.innerHTML = PLAY + "Watch on Peacock";
    }
    [].forEach.call(d.querySelectorAll(".ep[data-key]"), function (r) {
      r.hidden = (r.hasAttribute("data-end") && at(r, "data-end") <= now) || r.getAttribute("data-key") === cur.getAttribute("data-key");
    });
    [].forEach.call(d.querySelectorAll(".roll"), function (s) {
      s.hidden = ![].some.call(s.querySelectorAll(".ep[data-key]"), function (r) { return !r.hidden; });
    });
  }
  roll();
  window.ctRoll = roll;   // src/ui/west.js asks again once the times are the Pacific feed's
  d.addEventListener("visibilitychange", function () { if (d.visibilityState === "visible") roll(); });
  setInterval(roll, 60000);
})();
