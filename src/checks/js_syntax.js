"use strict";
/* N04's helper: reads a JSON list of {name, code, kind} on stdin and says which ones do not parse.
   kind: "script"      a plain script (a .js file, or a <script> with no type)
         "module"      <script type="module">
         "async-body"  a script whose host runs it as the body of an async function (the iPhone widget in Scriptable)
   Nothing is run: the code is only compiled. Run with: node --experimental-vm-modules --no-warnings js_syntax.js */
const vm = require("vm");

function where(e, name) {
  const m = new RegExp(name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ":(\\d+)").exec(String(e.stack || ""));
  return m ? ` (line ${m[1]})` : "";
}

function check(it) {
  try {
    if (it.kind === "module") {
      if (!vm.SourceTextModule) return { name: it.name, error: "could not be checked: this Node cannot compile a module without running it" };
      new vm.SourceTextModule(it.code, { identifier: it.name });
    } else if (it.kind === "async-body") {
      new vm.Script("(async function(){" + it.code + "\n})", { filename: it.name });
    } else {
      new vm.Script(it.code, { filename: it.name });
    }
    return null;
  } catch (e) {
    const msg = String(e.message || e);
    const moduleOnly = it.kind !== "module" && /import statement outside a module|Unexpected token 'export'|'import\.meta' outside a module/.test(msg);
    return { name: it.name, error: msg + where(e, it.name), moduleOnly };
  }
}

let input = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", d => { input += d; });
process.stdin.on("end", () => { process.stdout.write(JSON.stringify(JSON.parse(input).map(check).filter(Boolean))); });
