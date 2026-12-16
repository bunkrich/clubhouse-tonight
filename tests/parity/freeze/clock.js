/* Frozen clock for JavaScript (parity only, PLAN 6.1 step 4). Never loaded by the live site.

   freezeClock(g, ms) makes every way of asking "what time is it?" in the JavaScript world g answer ms:
     new Date()            Date()            Date.now()
     Intl.DateTimeFormat().format()  and  .formatToParts()   (called with no date)
     toLocaleString() and friends already work, because they are called on a Date.
   Dates built from a value (new Date("2026-12-05"), new Date(1765000000000), Date.UTC, Date.parse) are untouched.
   The clock does not tick: every read during one build returns the same instant, so two builds give the same bytes.

   One file serves both worlds: freeze.js loads it into Node (--require), and sitecustomize.py pastes it into the page
   that v1's pre-render opens in headless Chrome. Keep it a plain script with no imports. */
function freezeClock(g, ms) {
  var Real = g.Date;
  if (Real.__ctFrozen) return;
  function Frozen() {
    var a = Array.prototype.slice.call(arguments);
    if (!new.target) return new Real(ms).toString();            // Date() called as a function returns a string
    return Reflect.construct(Real, a.length ? a : [ms], new.target);
  }
  Object.setPrototypeOf(Frozen, Real);                          // Date.parse, Date.UTC still work
  Frozen.prototype = Real.prototype;                            // instanceof Date stays true for every date
  Frozen.prototype.constructor = Frozen;
  Frozen.now = function () { return ms; };
  Frozen.__ctFrozen = ms;
  Object.defineProperty(Frozen, "name", { value: "Date" });
  g.Date = Frozen;

  var DTF = g.Intl && g.Intl.DateTimeFormat;
  if (DTF) {
    var parts = DTF.prototype.formatToParts;
    DTF.prototype.formatToParts = function (d) { return parts.call(this, d === undefined ? ms : d); };
    var fmt = Object.getOwnPropertyDescriptor(DTF.prototype, "format");
    if (fmt && fmt.get) {
      Object.defineProperty(DTF.prototype, "format", {
        configurable: true,
        get: function () { var f = fmt.get.call(this); return function (d) { return f(d === undefined ? ms : d); }; }
      });
    }
  }
}
if (typeof module !== "undefined" && module.exports) module.exports = freezeClock;
