/* Node start-up shim for the frozen clock (parity only, PLAN 6.1 step 4).
   Loaded with:  NODE_OPTIONS="--require <repo>/tests/parity/freeze/freeze.js"  and  CT_NOW=<instant with a UTC offset>
   With CT_NOW unset it does nothing, so a stray NODE_OPTIONS can never change a real build.
   A CT_NOW that cannot be read stops the process: a build must never run half-frozen. */
const raw = process.env.CT_NOW;
if (raw) {
  const ms = /(Z|[+-]\d\d:\d\d)$/.test(raw) ? Date.parse(raw) : NaN;
  if (Number.isNaN(ms)) {
    console.error(`frozen clock: CT_NOW="${raw}" is not an instant with a UTC offset (like 2026-12-08T15:00:00-05:00)`);
    process.exit(2);
  }
  require("./clock.js")(globalThis, ms);
  if (process.env.CT_FREEZE_LOG) {
    try { require("fs").appendFileSync(process.env.CT_FREEZE_LOG, "node\n"); } catch (e) { /* the log is only evidence */ }
  }
}
