"use strict";
/* The one loader (PLAN 4.2): the only code that reads data.js, history.json and checked.json.
   This is the implementation. loader.py is its Python face and calls this file, so both languages get the same values.

   data.js is read exactly the way v1 read it (check.js and showpages.load()): its top-level "const" lines are run as
   "var" in an empty sandbox, and every name it defines comes back. The data format is frozen until cutover (PLAN 2.5).

   From Node:   const loader = require("./src/data/loader.js"); const data = loader.data(root);
   From a shell: node src/data/loader.js <root> data | page '<["NAMES","TO","SKIP"]>' | history | checked */
const fs = require("fs"), path = require("path"), vm = require("vm");

const NAMES = /^const\s+([A-Z_][A-Z0-9_]*)\s*=/gm;   // the list names, in file order (the rule build.py always used)

function source(root) {
  return fs.readFileSync(path.join(root, "data.js"), "utf8");
}

/** Every value data.js defines, by name. */
function data(root) {
  const box = {};
  vm.createContext(box);
  vm.runInContext(source(root).replace(/^const /gm, "var "), box, { filename: "data.js" });
  return box;
}

/** The names of the lists in data.js, in the order they are written. */
function names(root) {
  return [...source(root).matchAll(NAMES)].map(m => m[1]);
}

/** data.js as the compact script the homepage carries: one "const NAME=<json>;" per line, minus the names in skip. */
function pageScript(root, skip) {
  const box = data(root);
  return names(root).filter(k => !skip.includes(k)).map(k => "const " + k + "=" + JSON.stringify(box[k]) + ";").join("\n");
}

function json(file) {
  return JSON.parse(fs.readFileSync(file, "utf8"));
}

/** history.json (the archive). Throws if it is missing or is not JSON; the callers decide what that means. */
function history(root) {
  return json(path.join(root, "history.json"));
}

/** checked.json (check dates and grid decisions). Throws if it is missing or is not JSON. */
function checked(root) {
  return json(path.join(root, "checked.json"));
}

module.exports = { data, names, pageScript, history, checked };

if (require.main === module) {
  const [root, what, arg] = process.argv.slice(2);
  const plain = box => { const o = {}; for (const k of Object.keys(box)) o[k] = box[k]; return o; };
  const out = what === "data" ? JSON.stringify(plain(data(root)))
    : what === "page" ? pageScript(root, JSON.parse(arg || "[]"))
    : what === "history" ? JSON.stringify(history(root))
    : what === "checked" ? JSON.stringify(checked(root))
    : null;
  if (out === null) {
    console.error("usage: node src/data/loader.js <root> data | page '<json list of names to skip>' | history | checked");
    process.exit(2);
  }
  process.stdout.write(out);
}
