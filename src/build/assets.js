"use strict";
/* Builds /assets/: the shared stylesheet and the scripts v2 pages load (PLAN 4.4, R-14).
     assets/site.css   tokens, base, kit, schedule, motion: in that order, so the two "reduce" rules come last
     assets/home.css   what only the homepage draws (src/ui/home.css), on top of site.css. Its own file so no other
                       page downloads it (Afterglow step 4); it counts in the homepage's budget, not the shared one
     assets/site.js    the small script every v2 page shares (src/ui/site.js)
     assets/home.js    the render code (src/render/schedule.js) followed by the homepage's own script (src/ui/home.js)
     assets/show.js    the show pages' script (src/ui/show.js)
     assets/west.js    West Coast times (src/ui/west.js): only a browser on Pacific time loads it (site.js), on the homepage
                       and the show pages, so it is in nobody else's budget
     assets/showpage.css what only the show pages and /wwhl draw (src/ui/showpage.css, Afterglow step 6), on top of site.css
                       The card sections, the answer line and Quick answers (src/ui/show.css) come first in this file and in
                       extras.css, and the utility pages carry them in their own <style>: every page but the homepage
                       uses them, so the homepage no longer downloads them (the consistency pass, D-42)
     assets/extras.css what only Extras pages need (src/ui/extras.css), on top of site.css. Its own file so the
                       schedule pages never download it (Phase 4A)
     assets/trips.js   Trip Atlas (src/ui/trips.js): the map, the charts and the trip list
     assets/spots.js   Bravo Spots (src/ui/spots.js): the map, the spot card and the filters
     assets/confessional.js Confessional (src/ui/confessional.js): the webcam booth, its canvas, sting and recorder
     assets/rewatch.js the Dallas rewatch companion's three pages (src/ui/rewatch.js): ticks, stars, charts, map, bingo, quiz
     assets/wwhl.js the WWHL guest archive's search (src/ui/wwhl.js, Dec 30, 2026)
     assets/episodes.js the episode guide's one script (src/ui/episodes.js): opens the episode an address names. Moved
                       out of the page on Dec 16, 2026 so the RHOBH S1 guide stays under its 12,000-byte budget
     assets/watch.js   the Watch guide's planner: its math (src/render/plan.js) and its words (src/render/watch.js),
                       the code the build draws the page with, followed by the page's own script (src/ui/watch.js)
   Pages ask for them with the build ID in the address (/assets/site.css?v=<build>), so a saved page always gets
   the files from its own build, and the service worker saves them with the pages (PLAN 7.2).

   The sources stay readable; what ships loses its comments and indentation. Nothing else is rewritten, so the
   shipped code is the code that was tested. No tools beyond Node.

   From a shell:  node src/build/assets.js <site root>     writes <site root>/assets/ */
const fs = require("fs"), path = require("path");

const SRC = path.join(__dirname, "..");
const CSS = ["ui/tokens.css", "ui/base.css", "ui/kit.css", "ui/schedule.css", "ui/motion.css"];
const MORE_CSS = { "home.css": ["ui/home.css"], "extras.css": ["ui/show.css", "ui/extras.css"], "showpage.css": ["ui/show.css", "ui/showpage.css"] };   // stylesheets one part of the site loads on top of site.css
const JS = { "site.js": ["ui/site.js"], "home.js": ["render/schedule.js", "ui/home.js"], "show.js": ["ui/show.js"], "west.js": ["ui/west.js"], "trips.js": ["ui/trips.js"], "spots.js": ["ui/spots.js"], "confessional.js": ["ui/confessional.js"], "rewatch.js": ["ui/rewatch.js"], "episodes.js": ["ui/episodes.js"], "wwhl.js": ["ui/wwhl.js"],
  "watch.js": ["render/plan.js", "render/watch.js", "ui/watch.js"] };

/** A stylesheet without its comments and the white space no rule needs. */
function css(text) {
  return text.replace(/\/\*[\s\S]*?\*\//g, "").split("\n").map(l => l.trim()).filter(Boolean).join("\n")
    .replace(/\s*([{};])\s*/g, "$1").replace(/;}/g, "}") + "\n";
}

/** A script without the comments that fill whole lines, and without indentation.
    Code is never rewritten: a comment after code on the same line stays, and so does every string. */
function js(text) {
  const out = [];
  let inBlock = false;
  for (const raw of text.split("\n")) {
    const l = raw.trim();
    if (inBlock) { if (l.endsWith("*/")) inBlock = false; continue; }
    if (!l || l.startsWith("//")) continue;
    if (l.startsWith("/*")) { if (!l.endsWith("*/")) inBlock = true; continue; }
    out.push(l);
  }
  return out.join("\n") + "\n";
}

/** Every built file, by name. */
function build() {
  const read = f => fs.readFileSync(path.join(SRC, f), "utf8");
  const files = { "site.css": css(CSS.map(read).join("\n")) };
  for (const name of Object.keys(MORE_CSS)) files[name] = css(MORE_CSS[name].map(read).join("\n"));
  for (const name of Object.keys(JS)) files[name] = JS[name].map(f => js(read(f))).join("");
  return files;
}

if (require.main === module) {
  const dir = path.join(process.argv[2] || ".", "assets");
  fs.mkdirSync(dir, { recursive: true });
  const files = build();
  for (const name of Object.keys(files)) fs.writeFileSync(path.join(dir, name), files[name]);
}

module.exports = { build, css, js, CSS, MORE_CSS, JS };
