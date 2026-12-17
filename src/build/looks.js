"use strict";
/* Afterglow's show colours and icons, for the builders (src/render/looks.json holds them; D-30).
   data.js keeps each show's everyday pair [bright, deep]. It is frozen until cutover and feeds schedule.json and the
   widget, so nothing here writes to it. This module dresses a show on its way to a page:
     - its everyday pair, or the pair looks.json gives in its place (a show whose Afterglow colour is another hue);
     - its neon colour for dark mode, when it has one that differs from the everyday bright colour;
     - its icon's name.
   On a page a show's colours are three custom properties: --c1 and --c2 as before, and --n1 for the neon colour.
   One rule in src/ui/tokens.css turns --n1 into --c1 in dark mode, so no component had to change. */
const fs = require("fs"), path = require("path");

const L = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "render", "looks.json"), "utf8"));
const key = s => String(s).toLowerCase().replace(/[^a-z0-9]/g, "");
const BY = {};
for (const [name, v] of Object.entries(L.shows)) BY[key(name)] = v;

/** What looks.json says about a show, by its data.js name or its Extras key ("RHOSLC" and "rhoslc" are one show). */
const look = name => BY[key(name)] || {};
const same = (a, b) => String(a).toLowerCase() === String(b).toLowerCase();

/** A show's colours as a page carries them: [bright, deep, neon or ""]. c1 and c2 are its everyday pair. */
function colours(name, c1, c2) {
  const k = look(name), pair = k.light || [c1, c2];
  return [pair[0], pair[1], k.neon && !same(k.neon, pair[0]) ? k.neon : ""];
}
/** The same as the style text every component reads. */
const style = c => `--c1:${c[0]};--c2:${c[1]}` + (c[2] ? `;--n1:${c[2]}` : "");
const vars = (name, c1, c2) => style(colours(name, c1, c2));

/** data.js's SHOWS with each row dressed: [code, bright, deep, icon, peacock, neon]. The render code reads the sixth. */
function shows(SHOWS) {
  const out = {};
  for (const [name, r] of Object.entries(SHOWS)) {
    const c = colours(name, r[1], r[2]);
    out[name] = [r[0], c[0], c[1], look(name).icon || r[3], r[4], c[2]];
  }
  return out;
}

/** For a builder that is handed a colour pair and no name (the show pages' models): the pair's show, found in data.js. */
function byPair(SHOWS) {
  const names = {};
  for (const [name, r] of Object.entries(SHOWS)) names[(r[1] + r[2]).toLowerCase()] = names[(r[1] + r[2]).toLowerCase()] || name;
  return (c1, c2) => { const n = names[(String(c1) + c2).toLowerCase()]; return n ? colours(n, c1, c2) : [c1, c2, ""]; };
}

/** An icon's drawing by name, as the inside of a 24 by 24 svg. A name looks.json does not have stops the build. */
function icon(name) {
  if (!L.icons[name]) throw new Error(`src/render/looks.json has no icon called "${name}"`);
  return L.icons[name];
}

module.exports = { look, colours, style, vars, shows, byPair, icon, ICONS: L.icons };
