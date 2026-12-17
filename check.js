// Freshness guard: run by build.py. Exits 1 (build fails) if anything on the page is out of date.
// v2: still the entry point (PLAN 2.7.3), but the 69 rules now live in src/checks/data_rules.js, where each one has a test
// (tests/js/data_rules.test.js). This file gathers the inputs through the one loader and the one clock, and prints the result
// exactly as v1 did. Never drop, loosen or skip a rule to get a build through; a change to a rule is listed in the PR.
const fs=require("fs");
const loader=require("./src/data/loader.js"),clock=require("./src/data/clock.js"),rules=require("./src/checks/data_rules.js");
const today=clock.today();
// prefetch/ is not copied into the staged build, so the grid is read from the real repo (CT_ROOT), as before
const root=process.env.CT_ROOT||__dirname,gp=root+"/prefetch/bravo-grid.json";
const errs=rules.run({
  data:loader.data(__dirname),
  today,
  nowMs:clock.now().getTime(),
  history:()=>loader.history(__dirname),
  checked:()=>loader.checked(__dirname),
  grid:()=>JSON.parse(fs.readFileSync(gp,"utf8")),
  gridDiff:()=>require("child_process").execFileSync("python3",[__dirname+"/reconcile.py","--grid",gp,"--data",__dirname+"/data.js","--today",today,"--out","-"],{encoding:"utf8"}),
});
if(errs.length){console.error("FRESHNESS CHECK FAILED:\n- "+errs.join("\n- "));process.exit(1)}
console.log("freshness check ok");
