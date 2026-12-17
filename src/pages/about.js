/* /about: after the form is sent, Netlify comes back to /about?sent=1#contact. The page then shows the thank-you note
   in place of the form and reports contact_sent, as v1 did (1.5 seconds in, so the analytics script has loaded). */
(function () {
  "use strict";
  if (!new URLSearchParams(location.search).has("sent")) return;
  document.body.classList.add("sent");
  setTimeout(function () { if (window.ctTrack) window.ctTrack("contact_sent"); }, 1500);
})();
