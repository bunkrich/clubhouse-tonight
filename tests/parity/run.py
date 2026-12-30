#!/usr/bin/env python3
"""Parity: prove that v2 publishes what the live site publishes (PLAN section 6).

    python3 tests/parity/run.py                 # today's main, at mid-afternoon on the data's own day, plus every fixture
    python3 tests/parity/run.py --case live     # only today's main
    python3 tests/parity/run.py --now 2026-12-08T05:59:00-05:00     # today's main at one exact moment
    python3 tests/parity/run.py --list          # the cases and their moments, nothing built

What one case does:
  1. Makes two throwaway copies of the repo: main (origin/main) and v2 (this working tree, uncommitted changes included).
     They are clones, not git worktrees: v1's build.py deletes a worktree's ".git" file when it publishes.
  2. Puts the same data into both: main's data.js, history.json, checked.json, prefetch/ and logs/ (or a fixture day's),
     and commits that state inside each copy, so "the last commit" the build checks against is the data under test.
  3. Freezes the clock on both sides at one moment (CT_NOW) with the shims in tests/parity/freeze/. No code is edited.
  4. Runs python3 build.py in each copy.
  5. Compares every file either copy holds, by its class in tests/parity/manifest.json. A file in no class fails.
  6. Runs the output checks that need both sides (calendar IDs, feed formats, old addresses).
  7. Writes .parity/report.md (git-ignored) and exits 1 on any difference.

Standard library only. Needs git, node and a headless Chrome on PATH; without Chrome the homepage step is reported
as NOT RUN and the run fails (R-07). It is never skipped silently.
"""
import argparse
import datetime as dt
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import draw as drawing  # noqa: E402  (the homepage, drawn in headless Chrome at the frozen moment)
import facts  # noqa: E402  (what the homepage states, read off main's markup and off v2's)
FREEZE = os.path.join(HERE, "freeze")
MANIFEST = os.path.join(HERE, "manifest.json")
FIXTURES = os.path.join(REPO, "tests", "fixtures")
OUT = os.path.join(REPO, ".parity")

# What "the same data" means: the files main owns under the merge rule (PLAN 2.4) that are data, not code.
SYNC = ["data.js", "history.json", "checked.json", "prefetch", "logs"]
# A fixture day holds some or all of these. It never holds a log: the logs are append-only and stay main's.
FIXTURE_FILES = ["data.js", "history.json", "checked.json", "prefetch/bravo-grid.json", "data/next-season.json"]
CHROMES = ("google-chrome", "chromium", "chromium-browser", "google-chrome-stable")  # the names v1's prerender.py looks for
NEVER = {".git", "__pycache__", ".pytest_cache", "node_modules", ".netlify", ".screenshots", ".parity", ".lighthouseci"}
CLASSES = ("identical", "facts", "by-design", "new", "retired")
BUILD_ID = re.compile(r"^[0-9a-f]{12}$")


class ParityError(Exception):
    """The run could not be carried out (as opposed to: it ran and found a difference)."""


# ---------------------------------------------------------------------------------------------------- small helpers
def sh(cmd, cwd=None, env=None, check=True):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if check and r.returncode:
        raise ParityError(f"{' '.join(cmd)} failed in {cwd or os.getcwd()}:\n{(r.stderr or r.stdout).strip()[-800:]}")
    return r


def browser(path=None):
    for name in CHROMES:
        p = shutil.which(name, path=path)
        if p:
            return p
    return None


def glob_re(pat):
    """'*' stays inside one folder, '**' crosses folders."""
    out, i = "", 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pat.startswith("**", i):
            out += ".*"
            i += 2
        elif pat[i] == "*":
            out += "[^/]*"
            i += 1
        elif pat[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pat[i])
            i += 1
    return re.compile("^" + out + "$")


def load_manifest(path=MANIFEST):
    """The rules, in order; the first rule whose pattern matches a file decides its class."""
    m = read_json(path)
    rules = []
    for n, r in enumerate(m["rules"]):
        if r.get("class") not in CLASSES:
            raise ParityError(f"manifest rule {n}: class must be one of {', '.join(CLASSES)}")
        if not r.get("why"):
            raise ParityError(f"manifest rule {n}: every rule says why")
        if r["class"] == "by-design" and not (r.get("decision") and r.get("check")):
            raise ParityError(f"manifest rule {n}: a by-design rule names its decision and how it is checked")
        if r["class"] != "by-design" and r.get("check"):
            raise ParityError(f"manifest rule {n}: only a by-design rule has a check")
        rules.append(dict(r, _res=[glob_re(p) for p in r["match"]]))
    return rules


def classify(path, rules):
    for r in rules:
        if any(x.match(path) for x in r["_res"]):
            return r
    return None


def walk(base):
    out = {}
    for d, dirs, names in os.walk(base):
        dirs[:] = sorted(x for x in dirs if x not in NEVER)
        for n in names:
            if n in NEVER:
                continue
            full = os.path.join(d, n)
            out[os.path.relpath(full, base).replace(os.sep, "/")] = full
    return out


def read(path):
    with open(path, "rb") as f:
        return f.read()


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def build_id(base):
    try:
        v = read(os.path.join(base, "version.txt")).decode().strip()
    except OSError:
        return None
    return v if BUILD_ID.match(v) else None


def where(a, b):
    """A short, human pointer to the first place two files differ."""
    if a is None or b is None:
        return ""
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    line = a.count(b"\n", 0, n) + 1
    cut = lambda s: s[max(0, n - 40):n + 40].decode("utf-8", "replace").replace("\n", "⏎")
    return f"first difference at line {line}: main has …{cut(a)}… and v2 has …{cut(b)}…"


# ------------------------------------------------------------------------------------------------ making the copies
def clone(ref, dest):
    """A throwaway clone of this repo at ref (shares the object store, so it is quick and has real git history)."""
    sha = sh(["git", "rev-parse", "--verify", ref + "^{commit}"], cwd=REPO).stdout.strip()
    sh(["git", "clone", "-q", "--shared", "--no-checkout", REPO, dest])
    # git ignores --shared when this checkout is shallow (a cloud session's is) and copies only what the local
    # branches reach. A main that no local branch has merged yet would then be missing, and the checkout below would
    # stop with "reference is not a tree". So the object store is shared by hand when git did not share it.
    alternates = os.path.join(dest, ".git", "objects", "info", "alternates")
    if not os.path.exists(alternates):
        objects = sh(["git", "rev-parse", "--path-format=absolute", "--git-path", "objects"], cwd=REPO).stdout.strip()
        os.makedirs(os.path.dirname(alternates), exist_ok=True)
        write_text(alternates, objects + "\n")
    sh(["git", "checkout", "-q", "--detach", sha], cwd=dest)
    return sha


def overlay_working_tree(dest):
    """Carry this working tree's uncommitted work into the v2 copy: edited, new and deleted files."""
    out = sh(["git", "ls-files", "-z", "-m", "-o", "-d", "--exclude-standard"], cwd=REPO).stdout
    out += sh(["git", "diff", "-z", "--name-only", "HEAD"], cwd=REPO).stdout   # staged work too (a file removed with git rm)
    changed = sorted({p for p in out.split("\0") if p})
    for p in changed:
        src, dst = os.path.join(REPO, p), os.path.join(dest, p)
        if os.path.isfile(src):
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            shutil.copy2(src, dst)
        elif os.path.lexists(dst):
            os.remove(dst)
    return changed


def put_data(src, dest, names):
    """Copy the data files from src into dest. Returns the ones that were different before the copy."""
    differed = []
    for n in names:
        s, d = os.path.join(src, n), os.path.join(dest, n)
        if os.path.isdir(s):
            a, b = walk(s), walk(d) if os.path.isdir(d) else {}
            for k in sorted(set(a) | set(b)):
                if k not in a or k not in b or read(a[k]) != read(b[k]):
                    differed.append(f"{n}/{k}")
            shutil.rmtree(d, ignore_errors=True)
            shutil.copytree(s, d)
        elif os.path.isfile(s):
            if not os.path.isfile(d) or read(s) != read(d):
                differed.append(n)
            shutil.copy2(s, d)
    return differed


def apply_fixture(fx_dir, dest):
    """Lay a fixture day's data over dest. A fixture may sit on a base day and hold only the files it changes."""
    spec = read_json(os.path.join(fx_dir, "parity.json"))
    if spec.get("base"):
        apply_fixture(os.path.join(FIXTURES, spec["base"]), dest)
    for n in FIXTURE_FILES:
        s = os.path.join(fx_dir, n)
        if os.path.isfile(s):
            os.makedirs(os.path.dirname(os.path.join(dest, n)), exist_ok=True)
            shutil.copy2(s, os.path.join(dest, n))


def commit_copy(base):
    """Commit the prepared state inside a throwaway copy. The build compares its archive and logs with "the last commit",
    and in a copy that has to mean the data under test, not whatever this repo's HEAD happens to hold."""
    sh(["git", "add", "-A"], cwd=base)
    sh(["git", "-c", "user.name=parity", "-c", "user.email=parity@localhost", "-c", "commit.gpgsign=false", "commit", "-q",
        "--no-verify", "--allow-empty", "-m", "parity: the state under test"], cwd=base)


# --------------------------------------------------------------------------------------------------------- building
def run_build(base, now, label, path=None):
    """python3 build.py in base with the clock frozen at now. Returns what happened."""
    log = os.path.join(tempfile.mkdtemp(prefix="ct-freeze-"), "freeze.log")
    env = {k: v for k, v in os.environ.items() if k not in ("CT_STAGE", "CT_ROOT")}
    env.update(CT_NOW=now, CT_FREEZE_LOG=log, PYTHONPATH=FREEZE, PYTHONDONTWRITEBYTECODE="1",
               NODE_OPTIONS=f'--require "{os.path.join(FREEZE, "freeze.js")}"')
    if path is not None:
        env["PATH"] = path
    r = subprocess.run([sys.executable, "build.py"], cwd=base, env=env, capture_output=True, text=True)
    notes = read(log).decode().split() if os.path.exists(log) else []
    shutil.rmtree(os.path.dirname(log), ignore_errors=True)
    return {"label": label, "ok": r.returncode == 0, "out": (r.stdout + r.stderr).strip(),
            "frozen": {k: notes.count(k) for k in ("python", "node", "chrome")}}


def run_main_extras(main_dir, now, path=None):
    """main's Extras pages for the frozen day. main's build.py does not run extras/make.py (a workflow does, weekly), so
    the pages in a checkout of main were built on whatever day that ran; here they are built for the day under test,
    as v2's build does. Returns what went wrong, or None. (Phase 4A)"""
    from zoneinfo import ZoneInfo
    day = dt.datetime.fromisoformat(now.replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York")).date().isoformat()
    env = {k: v for k, v in os.environ.items() if k not in ("CT_STAGE", "CT_ROOT", "CT_BUILD")}
    env.update(EXTRAS_TODAY=day, CT_NOW=now, PYTHONPATH=FREEZE, PYTHONDONTWRITEBYTECODE="1")
    if path is not None:
        env["PATH"] = path
    r = subprocess.run([sys.executable, "extras/make.py"], cwd=main_dir, env=env, capture_output=True, text=True)
    return None if r.returncode == 0 else "main's extras/make.py stopped: " + (r.stderr or r.stdout).strip()[-400:]


def stopped_text(b):
    """A failed build's message with the throwaway folder names taken out, so two sides can be compared."""
    t = re.sub(r"/[^\s\"']*ct-(?:parity|build|freeze)-[^\s\"'/]*", "<tmp>", b["out"])
    return "\n".join(x for x in t.splitlines() if x.strip())


# -------------------------------------------------------------------------------------------------------- comparing
def sw_handover(main_sw, v2_sw):
    """sw.js differs by design (PLAN 7). What must hold instead: v2's worker passes every handover case of section 7.3
    against the worker main really built, in both directions (cutover and rollback). Returns the cases that failed."""
    script = os.path.join(REPO, "src", "checks", "sw_rules.js")
    r = subprocess.run(["node", script, v2_sw, main_sw], capture_output=True, text=True)
    if r.returncode:
        return ["the handover cases could not be run: " + (r.stderr or r.stdout).strip()[-300:]]
    got = json.loads(r.stdout)
    if len(got) < 7:
        return [f"only {len(got)} handover cases ran; PLAN 7.3 lists seven"]
    return [f"service worker handover: {name}: {x['why']}" for name, x in got.items() if not x["ok"]]


PINS = {"rhony-6-032": "Missoula Montana Airport", "rhony-9-041": "Tequila, Jalisco"}   # legacy trip id: the stop v2 marks as not confirmed


def trip_pins(a, b):
    """Trip Atlas's data, in either of its two forms (data/extras/editorial/trips.json, which is hand-owned, and
    extras/data/trips.json, which extras/make.py makes from it): v2 differs from main in the status of the two stops
    in PINS and in nothing else (PLAN Phase 4, R-12). Returns what is wrong, or None."""
    try:
        A, B = json.loads(a), json.loads(b)
    except ValueError as ex:
        return f"not valid JSON on one side ({ex})"
    field = "confidence" if any("confidence" in t for t in A.get("trips", [])) else "status"   # the hand-owned file says confidence; the built one, status
    seen = set()
    for t in B.get("trips", []):
        tid = t.get("legacyId") or t.get("id")
        if tid not in PINS:
            continue
        hit = [s for s in t.get("stops", []) if s.get("name") == PINS[tid]]
        if len(hit) != 1 or len(t["stops"]) != 1:
            return f"{tid}: expected one stop, {PINS[tid]!r}; v2 has {[s.get('name') for s in t.get('stops', [])]}"
        if hit[0].get(field) != "unconfirmed":
            return f"{tid}: v2 no longer marks {PINS[tid]!r} as unconfirmed (it says {hit[0].get(field)!r}). If main now does it too, take this file off the by-design list"
        if t.get(field) != "confirmed":
            return f"{tid}: the trip itself must stay confirmed (only its pin is in doubt); v2 says {t.get(field)!r}"
        hit[0][field] = "confirmed"   # put main's value back: everything else must then be equal
        seen.add(tid)
    if seen != set(PINS):
        return f"v2's file has no trip {sorted(set(PINS) - seen)}"
    if A != B:
        ta, tb = {t.get("legacyId") or t.get("id"): t for t in A.get("trips", [])}, {t.get("legacyId") or t.get("id"): t for t in B.get("trips", [])}
        diff = sorted(k for k in set(ta) | set(tb) if ta.get(k) != tb.get(k))
        return "differs in more than the two stops' status" + (f": trips {diff[:6]}" if diff else ": outside the list of trips")
    return None


def manifest_colours(a, b):
    """site.webmanifest: v2 changes the two colours to its own page background (PLAN 2.7.7) and nothing else."""
    try:
        ja, jb = json.loads(a), json.loads(b)
    except ValueError as ex:
        return f"not readable as JSON ({ex})"
    keys = ("background_color", "theme_color")
    if {k: v for k, v in ja.items() if k not in keys} != {k: v for k, v in jb.items() if k not in keys}:
        return "differs in more than its two colours"
    for k in keys:
        if not re.match(r"^#[0-9a-f]{6}$", str(jb.get(k, ""))):
            return f"{k} is not a #rrggbb colour"
    return None


STATE_NAMES = {"peacock": "the Peacock view (/?view=peacock)", "bravo": "the Bravo view", "bravo-past": "the Bravo view with Past 7 days",
               "peacock-past": "the Peacock view with Past 7 days"}


def check_views(main_dir, v2_dir, now, path=None):
    """Both homepages drawn in headless Chrome at the frozen moment, compared view by view (PLAN 6.1, 6.3, 6.4).
    Also: what v2's script draws for the Bravo view is what its build wrote into the HTML, so a visitor with
    JavaScript off reads the same facts as one with it on (N17)."""
    try:
        A = drawing.draw(main_dir, now, path)
        B = drawing.draw(v2_dir, now, path)
    except drawing.DrawError as ex:
        return [f"homepage views: NOT RUN. {ex}. Parity fails rather than skip them (R-07)"]
    out = []
    for st in drawing.STATES:
        if st not in A or st not in B:
            out.append(f"homepage, {STATE_NAMES[st]}: NOT DRAWN on {'main' if st not in A else 'v2'}")
            continue
        out += [f"homepage, {STATE_NAMES[st]}: {x}" for x in facts.compare_pages(A[st], B[st])]
    built = facts.v2(read(os.path.join(v2_dir, "index.html")).decode("utf-8", "replace"))
    out += [f"v2's built page against the same page after its script ran: {x}"
            for x in facts.differences(built, facts.v2(B.get("bravo", "")), "the built HTML", "the page with JavaScript on")]
    return out


# A show page is built once a day, and its script rolls the next-up card forward as episodes air (PLAN 2.7.7). So each
# one is opened in a browser on both sides at the build's moment and at three later ones, and compared as it then reads.
SHOW_MOMENTS = [(0, "at the build's moment"), (375, "6 hours 15 minutes later"), (30 * 60, "30 hours later"), (60 * 24 * 60, "60 days later")]


def _migrated(v2_dir):
    if REPO not in sys.path:
        sys.path.insert(0, REPO)
    from src.checks import output  # noqa: E402
    return output


def check_show_views(main_dir, v2_dir, now, path=None):
    """Every show page and /wwhl, drawn in headless Chrome on both sides at four moments and compared as shown: the
    card on show, the answer line and the lists under it (Phase 3A). After 60 days every listed airing is over, so
    each v2 page with a next-up card must read "Latest episode · aired"; that proves its script ran at all."""
    output = _migrated(v2_dir)
    pages = [f[:-5] for f, kind in output.show_pages(v2_dir) if kind != "holiday" and os.path.isfile(os.path.join(v2_dir, f))]
    lost = [p for p in pages if not os.path.isfile(os.path.join(main_dir, p + ".html"))]
    if lost or not pages:
        return ["show pages in a browser: NOT RUN. " + ("v2 lists no show pages" if not pages else "main has no page for " + ", ".join(lost))]
    out = []
    for mins, label in SHOW_MOMENTS:
        at = (dt.datetime.fromisoformat(now) + dt.timedelta(minutes=mins)).isoformat()
        try:
            A, B = drawing.draw_pages(main_dir, at, pages, path), drawing.draw_pages(v2_dir, at, pages, path)
        except drawing.DrawError as ex:
            out.append(f"show pages in a browser, {label}: NOT RUN. {ex}. Parity fails rather than skip them (R-07)")
            continue
        for p in pages:
            out += [f"/{p} in a browser, {label}: {x}" for x in facts.compare_show_pages(A[p], B[p], hidden=False)]
            if mins == SHOW_MOMENTS[-1][0] and 'data-end="' in B[p]:
                labels = [v for k, v in facts.v2(B[p]) if re.match(r"^next\[[^\]]+\]/label$", k)]
                if labels != ["Latest episode · aired"]:
                    out.append(f"/{p} in a browser, {label}: v2's page should show one card labelled 'Latest episode · aired' once every airing is over; it shows {labels}")
    return out


# ---------------------------------------------------------------------------------- /me and the beta page, in a browser
# Phase 3B. Both pages draw their words with their own script, so the built HTML cannot show that v2 says what main
# says. Each is opened in headless Chrome on both sides and walked through every state it has; after each step the
# page is read back and compared block for block (facts.compare_utility), with what the step left behind: the stored
# switch on /me; on the beta page the stage picked, the address, and the link the Copy button offers.
ME_PLAN = r"""[
  ["as it opens", function(){}, snap],
  ["after its button", function(){tap("#b")}, snap],
  ["after its button again", function(){tap("#b")}, snap]
]"""
ME_SNAP = 'function snap(){return JSON.stringify({html:d.body.outerHTML,stored:localStorage.getItem("umami.disabled")})}'
BETA_STAGES = ["premiere", "finale", "reunion2", "reunion3", "all"]   # PLAN 2.7.5: every ?through= value
BETA_PLAN = "[\n" + ",\n".join(
    ['  ["opened at ?through=reunion2", function(){}, snap]']
    + ['  ["%s picked", function(){pick("%s")}, snap]' % (x, x) for x in BETA_STAGES]
    + ['  ["Back", function(){history.back()}, snap]',
       '  ["an address with a stage nobody knows", function(){history.pushState(null,"","?through=nonsense");dispatchEvent(new PopStateEvent("popstate"))}, snap]',
       '  ["an address with no stage", function(){history.pushState(null,"",location.pathname);dispatchEvent(new PopStateEvent("popstate"))}, snap]',
       '  ["Copy this timeline", function(){clip(true);pick("finale");tap("#share")}, snap]',
       '  ["Copy this timeline, in a browser that will not copy", function(){clip(false);pick("reunion3");tap("#share")}, snap]']) + "\n]"
# headless Chrome will not copy for a page nobody is looking at, so the clipboard is a stand-in: one that takes the
# link and one that refuses it, the same on both sides
BETA_SNAP = ('function pick(v){var c=q("#cut");c.value=v;c.dispatchEvent(new Event("change"))}\n'
             '  function clip(ok){window.__clip=[];Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:function(t){'
             'if(!ok)return Promise.reject(new Error("no"));__clip.push(t.replace(location.origin,""));return Promise.resolve()}}})}\n'
             '  function snap(){var l=q("#link");return JSON.stringify({html:d.body.outerHTML,picked:q("#cut").value,address:location.search,'
             'entries:d.querySelectorAll("#timeline article:not([hidden])").length,status:q("#status").textContent,copied:window.__clip||null,'
             'link:l.hidden?null:l.value.replace(location.origin,"")})}')
UTILITY_VIEWS = [("me.html", "/me", "/", ME_PLAN, ME_SNAP), ("beta/slc-receipts/index.html", "/beta/slc-receipts/", "/?through=reunion2", BETA_PLAN, BETA_SNAP)]
_DRAWN = {}   # these pages do not change from one fixture day to the next, so one drawing serves every case with the same two files


def utility_views(main_dir, v2_dir, now, path=None):
    """{page: (main's steps, v2's steps)}, each step {name, note}. Raises drawing.DrawError."""
    ids = {main_dir: build_id(main_dir), v2_dir: build_id(v2_dir)}
    out = {}
    for page, _, start, plan, snap in UTILITY_VIEWS:
        both = []
        for side in (main_dir, v2_dir):
            data = read(os.path.join(side, page))
            key = (page, hashlib.sha256(data.replace(ids[side].encode(), b"<BUILD>") if ids[side] else data).hexdigest())
            if key not in _DRAWN:
                _DRAWN[key] = drawing.draw_file(side, page, now, start=start, taps=drawing.steps(plan, before=snap), budget=12000, path=path)["steps"]
            both.append(_DRAWN[key])
        out[page] = tuple(both)
    return out


def check_utility_views(main_dir, v2_dir, now, path=None):
    """/me in both its states and the beta page at every ?through= stage, drawn in headless Chrome on both sides and
    compared as shown (Phase 3B)."""
    try:
        drawn = utility_views(main_dir, v2_dir, now, path)
    except (drawing.DrawError, OSError) as ex:
        return [f"/me and the beta page in a browser: NOT RUN. {ex}. Parity fails rather than skip them (R-07)"]
    out = []
    for page, address, _, _, _ in UTILITY_VIEWS:
        A, B = drawn[page]
        if [s["name"] for s in A] != [s["name"] for s in B] or not A:
            out.append(f"{address} in a browser: the two sides did not run the same steps")
            continue
        states = {"main": [], "v2": []}
        for a, b in zip(A, B):
            try:
                na, nb = json.loads(a["note"]), json.loads(b["note"])
            except ValueError:
                out.append(f"{address} in a browser, {a['name']}: the page could not be read back")
                continue
            out += [f"{address} in a browser, {a['name']}: {x}" for x in facts.compare_utility(page, na.pop("html"), nb.pop("html"), drawn=True)]
            out += [f"{address} in a browser, {a['name']}: main's page leaves {k} = {na[k]!r} and v2's leaves {nb.get(k)!r}" for k in sorted(na) if na[k] != nb.get(k)]
            states["main"].append(na)
            states["v2"].append(nb)
        # the steps did something: a drawing in which nothing ever changed would compare as equal and prove nothing
        for side, got in states.items():
            if page == "me.html" and [x.get("stored") for x in got] != [None, "1", None]:
                out.append(f"/me in a browser: on {side} the button should switch the stored opt-out on and off again; it went {[x.get('stored') for x in got]}")
            if page != "me.html" and got:
                by = {x.get("picked"): x.get("entries") for x in got[1:6]}
                if set(by) != set(BETA_STAGES) or not (0 < by["premiere"] < by["all"]) or sorted(by.values()) != [by[k] for k in BETA_STAGES]:
                    out.append(f"{address} in a browser: on {side} the five stages should show more of the timeline one after the other; they showed {by}")
                if [x.get("picked") for x in got[6:9]] != ["reunion3", "premiere", "premiere"]:
                    out.append(f"{address} in a browser: on {side} Back, an unknown stage and no stage should give reunion3, premiere, premiere; they gave {[x.get('picked') for x in got[6:9]]}")
                copies = [(x.get("copied"), x.get("link")) for x in got[9:11]]
                if copies != [(["/?through=finale"], None), ([], "/?through=reunion3")]:
                    out.append(f"{address} in a browser: on {side} Copy this timeline should copy the link with the stage, and show it selected when the browser will not copy; it gave {copies}")
    return out


# Phase 4A. Two Extras pages are drawn by a script on main: the RHOBH Season 1 episode guide (one view for the season
# and one for each episode) and Trip Atlas (the map, the tiles, the charts and the list, all from trips.json).
#   - The episode guide: main's page is opened in headless Chrome and walked through every view; what the views say,
#     together, is compared with v2's built page, which holds every episode in its HTML ("is it said": a line main
#     repeats in 18 views is on v2's page once).
#   - Trip Atlas: both pages are opened in Chrome and put through the same taps. v2's page is given MAIN's trips.json, so
#     any difference is the page's doing, not the data's (the data's own difference, two stops, is the "trip-pins" check).
#     main's numbers count up on screen, so the page runs on the real clock and is read once they have settled.
#     Differences made on purpose, and how each is held:
#       * a stop that is not confirmed gets no pin until "+ Unverified" (PLAN Phase 4, R-12). With Confirmed picked,
#         v2's pins are main's less exactly the stops that are not confirmed, the Pins tile is lower by that count and
#         v2 says how many are hidden. With "+ Unverified" picked, the pins and the tiles are the same on both sides.
#       * v2 lists the first 12 trips and a "Show all" button; the button is tapped before each view is read.
#       * v2's legend under the map is new (facts.EXTRAS); it is lifted out before the pages are read.
EPISODES_PAGE, TRIPS_PAGE, TRIPS_DATA = "extras/episodes/rhobh/season-1/index.html", "extras/trips/index.html", "extras/data/trips.json"
TRIPS_SNAP = r"""function snap(){var m=d.querySelector("#more");if(m&&!m.closest("[hidden]"))m.click();
  var c=d.body.cloneNode(true),tiles={};
  ["nS","nV","nH"].forEach(function(id){var n=c.querySelector("#"+id+",[data-n="+id+"]");tiles[id]=n?n.textContent:null;if(n)n.textContent=""});
  var lg=c.querySelector("#legend");if(lg)lg.parentNode.removeChild(lg);
  return JSON.stringify({html:c.outerHTML,tiles:tiles,sure:q('.seg [data-s="sure"]').getAttribute("aria-pressed")==="true",
    listed:d.querySelectorAll("#list button.trip").length,sheet:(q("#sheet").textContent||"").length,
    pins:[].map.call(d.querySelectorAll("#pins circle[data-id]"),function(p){return [p.getAttribute("data-id"),p.getAttribute("cx"),p.getAttribute("cy")]})})}
  function set(sel,v){var e=q(sel);e.value=v;e.dispatchEvent(new Event(e.tagName==="SELECT"?"change":"input",{bubbles:true}))}
  function season(i){var s=q("#season");s.selectedIndex=i;s.dispatchEvent(new Event("change",{bubbles:true}))}"""
TRIPS_PLAN = r"""[
  ["as it opens", function(){}, snap],
  ["a trip picked from the list", function(){tap('#list [data-id="rhony-9-041"]')}, snap],
  ["the trip closed with Escape", function(){d.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}))}, snap],
  ["+ Unverified", function(){tap('.seg [data-s="all"]')}, snap],
  ["a title-only trip picked", function(){tap('#list [data-id="rhoc-6-080"]')}, snap],
  ["one franchise", function(){tap('#chips [data-k="RHONY"]')}, snap],
  ["one season of it", function(){season(2)}, snap],
  ["every season again, and a search for mexico", function(){season(0);tap('#chips [data-k="*"]');set("#q","mexico")}, snap],
  ["the search cleared, Confirmed only", function(){set("#q","");tap('.seg [data-s="sure"]')}, snap]
]"""


# Phase 4B. The Watch guide is whole in its HTML on both sides (the default plan, with night numbers), and its planner
# redraws the plan card, the itinerary, the city bars and the numbers on every choice. Both pages are opened in Chrome
# at the same frozen moment and put through the same choices; a second visit opens a shared link and a third opens a
# plan saved on the device. Each view is compared as what it says, and so are the address the page writes for
# sharing, the choices it saves ("hwg") and which controls read as pressed.
WATCH_PAGE, WATCH_DATA = "extras/watch/index.html", "extras/data/watch.json"
WATCH_SNAP = r"""function snap(){return JSON.stringify({html:d.body.outerHTML,url:location.search+location.hash,saved:localStorage.getItem("hwg"),
    pressed:[].map.call(d.querySelectorAll('#chips [aria-pressed="true"],.seg [aria-pressed="true"],#bars [aria-pressed="true"]'),function(b){return b.id||b.getAttribute("data-k")}),
    open:d.querySelectorAll("#itin details[open]").length,folds:d.querySelectorAll("#itin details").length,pace:q("#pace").value,nights:q("#nights").value,
    ticket:q("#ticket").textContent,itin:q("#itin").textContent,bars:q("#bars").textContent,facts:q("#facts").textContent})}
  function set(sel,v){var e=q(sel);e.value=v;e.dispatchEvent(new Event("input",{bubbles:true}))}"""
WATCH_PLAN = r"""[
  ["as it opens", function(){}, snap],
  ["one franchise", function(){tap('#chips [data-k="rhony"]')}, snap],
  ["from Season 1", function(){tap("#p-one")}, snap],
  ["three a night, every night", function(){set("#pace",3);set("#nights",7)}, snap],
  ["TV time", function(){tap("#m-tv")}, snap],
  ["a city picked from the bars", function(){tap('#bars [data-k="rhoslc"]')}, snap],
  ["a franchise picked on the timeline", function(){tap('#tl .tr[data-k="rhoa"] .tl-lab')}, snap],
  ["the first plan again", function(){tap('#chips [data-k="all"]');tap("#p-rec");tap("#m-st");set("#pace",2);set("#nights",5)}, snap]
]"""
WATCH_ONE = '[["%s", function(){}, snap]]'
WATCH_LINK = "/?f=rhobh&start=s1&pace=6&nights=1&time=tv#plan"
WATCH_SAVED = 'try{localStorage.setItem("hwg",JSON.stringify({f:"rhop",rec:false,pace:4,nights:3,st:false}))}catch(e){}\n  '


def _draw_key(side, page, extra=b""):
    data, bid = read(os.path.join(side, page)), build_id(side)
    return (page, hashlib.sha256((data.replace(bid.encode(), b"<BUILD>") if bid else data) + extra).hexdigest())


def extras_views(main_dir, v2_dir, now, path=None):
    """{"episodes": main's views, "trips": (main's views, v2's views)}. Raises drawing.DrawError."""
    n = len(re.findall(r"""<details\b[^>]*\bid=["']e\d+["']""", read(os.path.join(v2_dir, EPISODES_PAGE)).decode("utf-8", "replace")))
    if n < 2:
        raise drawing.DrawError("v2's episode guide holds no episodes in its HTML")
    key = _draw_key(main_dir, EPISODES_PAGE, str(n).encode())
    if key not in _DRAWN:
        plan = "[\n" + ",\n".join(['  ["the season", function(){}, snap]'] + ['  ["episode %d", function(){location.hash="e%d"}, snap]' % (i, i) for i in range(1, n + 1)]) + "\n]"
        _DRAWN[key] = drawing.draw_extras(main_dir, EPISODES_PAGE, now, taps=drawing.steps(plan, before="function snap(){return d.body.outerHTML}", wait=120),
                                          budget=20000, path=path)["steps"]
    out = {"episodes": _DRAWN[key]}
    mains = read(os.path.join(main_dir, TRIPS_DATA))
    world = read(os.path.join(main_dir, "extras/data/world.json")) + read(os.path.join(v2_dir, "extras/data/world.json"))
    both = []
    for side in (main_dir, v2_dir):
        script = b"".join(read(os.path.join(side, f)) for f in ("assets/trips.js", "assets/extras.css", "assets/site.js") if os.path.isfile(os.path.join(side, f)))
        key = _draw_key(side, TRIPS_PAGE, mains + world + script)
        if key not in _DRAWN:
            _DRAWN[key] = drawing.draw_extras(side, TRIPS_PAGE, now, swap={TRIPS_DATA: mains}, path=path, real=60,
                                              taps=drawing.steps(TRIPS_PLAN, before=TRIPS_SNAP, wait=1300, real=True))["steps"]
        both.append(_DRAWN[key])
    out["trips"] = tuple(both)
    both = []
    for side in (main_dir, v2_dir):
        script = b"".join(read(os.path.join(side, f)) for f in (WATCH_DATA, "assets/watch.js", "assets/extras.css", "assets/site.js", "extras/ui/watch.js", "extras/ui/plan.js", "extras/ui/extras.js")
                          if os.path.isfile(os.path.join(side, f)))
        key = _draw_key(side, WATCH_PAGE, script + now.encode())   # the plan's dates count from the day it is opened
        if key not in _DRAWN:
            visits = [("/", WATCH_PLAN, ""), (WATCH_LINK, WATCH_ONE % "a shared link", ""), ("/", WATCH_ONE % "a plan saved on this device", WATCH_SAVED)]
            _DRAWN[key] = [s for start, plan, before in visits
                           for s in drawing.draw_extras(side, WATCH_PAGE, now, start=start, path=path, budget=12000, taps=drawing.steps(plan, before=before + WATCH_SNAP, wait=600))["steps"]]
        both.append(_DRAWN[key])
    out["watch"] = tuple(both)
    return out


def check_watch_views(A, B):
    """The Watch guide, view by view (Phase 4B). A, B: main's and v2's steps, from extras_views."""
    if [s["name"] for s in A] != [s["name"] for s in B] or not A:
        return ["the Watch guide in a browser: the two sides did not run the same steps"]
    out, seen = [], {"main": [], "v2": []}
    for a, b in zip(A, B):
        at = f"the Watch guide in a browser, {a['name']}"
        try:
            na, nb = json.loads(a["note"]), json.loads(b["note"])
        except ValueError:
            out.append(f"{at}: the page could not be read back")
            continue
        ra, rb = facts.dom.parse(na["html"]), facts.dom.parse(nb["html"])
        out += [f"{at}: {x}" for x in facts.compare_extras(WATCH_PAGE, facts.said(ra.one("body")), facts.said(rb.one("main")))]
        out += [f"{at}: {x}" for x in facts.extras_links(ra, rb)]
        for k, what in (("url", "the address the page writes for sharing"), ("saved", "the choices saved on the device"), ("pressed", "the controls that read as pressed"),
                        ("open", "the itinerary folds that are open"), ("folds", "the itinerary's folds"), ("pace", "the episodes-a-night slider"), ("nights", "the nights-a-week slider")):
            if na[k] != nb[k]:
                out.append(f"{at}: {what}: main has {na[k]!r} and v2 has {nb[k]!r}")
        seen["main"].append(na)
        seen["v2"].append(nb)
    # the choices did something: a drawing in which nothing ever changed would compare as equal and prove nothing
    for side, got in seen.items():
        if len(got) != len(A):
            continue
        walk, link, saved = got[:-2], got[-2], got[-1]
        for i in range(1, len(walk)):
            if walk[i]["ticket"] == walk[i - 1]["ticket"] and walk[i]["facts"] == walk[i - 1]["facts"] and walk[i]["bars"] == walk[i - 1]["bars"]:
                out.append(f"the Watch guide in a browser: on {side}, \"{A[i]['name']}\" changed nothing on the page")
        if not re.search(r"[A-Z][a-z]{2} \d{1,2}, 20\d\d", walk[0]["ticket"]) or "Night" in walk[0]["itin"]:
            out.append(f"the Watch guide in a browser: on {side} the plan should open with dates, not night numbers; its card says {walk[0]['ticket'][:160]!r}")
        if walk[0]["folds"] < 2 or walk[1]["folds"] != 1 or walk[1]["open"] != 1:
            out.append(f"the Watch guide in a browser: on {side} one franchise should leave one open fold in the itinerary; there were {walk[1]['folds']}, {walk[1]['open']} open")
        if walk[-1]["ticket"] != walk[0]["ticket"]:
            out.append(f"the Watch guide in a browser: on {side} the first plan did not come back when its choices were picked again")
        if link["url"] != WATCH_LINK[1:] or "Beverly Hills" not in link["ticket"] or (link["pace"], link["nights"]) != ("6", "1"):
            out.append(f"the Watch guide in a browser: on {side} a shared link should open its own plan; the page shows {link['url']!r}, {link['ticket'][:60]!r}")
        if "Potomac" not in saved["ticket"] or (saved["pace"], saved["nights"]) != ("4", "3") or "time=tv" not in saved["url"] or "start=s1" not in saved["url"]:
            out.append(f"the Watch guide in a browser: on {side} a plan saved on the device should open again; the page shows {saved['url']!r}, {saved['ticket'][:60]!r}")
    return out


def check_extras_views(main_dir, v2_dir, now, path=None):
    """The RHOBH Season 1 episode guide and Trip Atlas (Phase 4A) and the Watch guide (Phase 4B) as a browser draws them."""
    from collections import Counter
    try:
        drawn = extras_views(main_dir, v2_dir, now, path)
    except (drawing.DrawError, OSError) as ex:
        return [f"the episode guide, Trip Atlas and the Watch guide in a browser: NOT RUN. {ex}. Parity fails rather than skip them (R-07)"]
    out = check_watch_views(*drawn["watch"])
    # ---- the episode guide: every view of main's, against v2's built page
    said = Counter()
    for s in drawn["episodes"]:
        body = facts.dom.parse(s["note"]).one("body")
        got = facts.said(body) if body is not None else Counter()
        if len(got) < 8:
            out.append(f"the episode guide in a browser: main's view \"{s['name']}\" drew next to nothing, so it cannot be compared")
        said |= got
    v2_page = facts.dom.parse(read(os.path.join(v2_dir, EPISODES_PAGE)).decode("utf-8", "replace"))
    out += [f"the episode guide, main's views in a browser against v2's page: {x}" for x in facts.compare_extras(EPISODES_PAGE, said, facts.said(v2_page.one("main")), as_sets=True)]
    # ---- Trip Atlas: view by view
    A, B = drawn["trips"]
    if [s["name"] for s in A] != [s["name"] for s in B] or not A:
        return out + ["Trip Atlas in a browser: the two sides did not run the same steps"]
    data = read_json(os.path.join(main_dir, TRIPS_DATA))
    unsure = Counter(t["id"] for t in data["trips"] for s in t["stops"] if s.get("status") != "confirmed")   # stops that are not confirmed, by trip
    seen = {"main": [], "v2": []}
    for a, b in zip(A, B):
        at = f"Trip Atlas in a browser, {a['name']}"
        try:
            na, nb = json.loads(a["note"]), json.loads(b["note"])
        except ValueError:
            out.append(f"{at}: the page could not be read back")
            continue
        ra, rb = facts.dom.parse(na["html"]), facts.dom.parse(nb["html"])
        out += [f"{at}: {x}" for x in facts.compare_extras(TRIPS_PAGE, facts.said(ra.one("body")), facts.said(rb.one("main")))]
        out += [f"{at}: {x}" for x in facts.extras_links(ra, rb)]
        if na["sure"] != nb["sure"] or na["listed"] != nb["listed"]:
            out.append(f"{at}: main lists {na['listed']} trips (Confirmed only: {na['sure']}) and v2 lists {nb['listed']} (Confirmed only: {nb['sure']})")
        pa, pb = Counter(p[0] for p in na["pins"]), Counter(p[0] for p in nb["pins"])
        num = lambda t: int(re.sub(r"\D", "", t or "") or 0)
        if nb["sure"]:
            gone = pa - pb
            want = Counter({k: n for k, n in unsure.items() if k in pa})
            if pb - pa or gone != want:
                out.append(f"{at}: with Confirmed picked, v2's pins must be main's less the stops that are not confirmed. Missing from v2: {dict(gone)}; expected: {dict(want)}; only on v2: {dict(pb - pa)}")
            hidden = sum(gone.values())
            if num(na["tiles"]["nS"]) - num(nb["tiles"]["nS"]) != hidden:
                out.append(f"{at}: the Pins tile says {nb['tiles']['nS']!r} on v2 and {na['tiles']['nS']!r} on main; they should differ by the {hidden} hidden pins")
            if num(nb["tiles"]["nH"]) != hidden or (hidden and "hidden" not in (nb["tiles"]["nH"] or "")):
                out.append(f"{at}: v2 hides {hidden} pins and says {nb['tiles']['nH']!r}")
        else:
            if sorted(map(tuple, na["pins"])) != sorted(map(tuple, nb["pins"])):
                out.append(f"{at}: with + Unverified picked the pins must be the same on both sides, each in the same place (main {len(na['pins'])}, v2 {len(nb['pins'])})")
            if (na["tiles"]["nS"], na["tiles"]["nV"]) != (nb["tiles"]["nS"], nb["tiles"]["nV"]) or (nb["tiles"]["nH"] or "").strip():
                out.append(f"{at}: with + Unverified picked the Pins tile must read the same: main {na['tiles']}, v2 {nb['tiles']}")
        seen["main"].append(na)
        seen["v2"].append(nb)
    # the taps did something: a drawing in which nothing ever changed would compare as equal and prove nothing
    for side, got in seen.items():
        if len(got) != len(A):
            continue
        counts, sheets, pins = [x["listed"] for x in got], [x["sheet"] for x in got], [len(x["pins"]) for x in got]
        if not (counts[3] > counts[0] > counts[5] > counts[6] > 0 and counts[8] == counts[0] and 0 < counts[7] < counts[3]):
            out.append(f"Trip Atlas in a browser: on {side} the filters should change how many trips are listed; they listed {counts}")
        if not (sheets[1] > sheets[0] and sheets[2] == sheets[0] and sheets[4] > sheets[0]):
            out.append(f"Trip Atlas in a browser: on {side} picking a trip should fill the sheet and Escape should empty it; its length went {sheets[:5]}")
        if not pins[3] > pins[0] > 0:
            out.append(f"Trip Atlas in a browser: on {side} + Unverified should add pins; there were {pins[0]} and then {pins[3]}")
    return out


def check_migrated_list(v2_dir, rows):
    """The pages the build's own checks hold as v2's (output.migrated) are exactly the pages compared as facts here."""
    output = _migrated(v2_dir)
    mine = set(output.migrated(v2_dir))
    out = [f"{p}: the build's checks treat it as a page v2 builds, but parity compares it as {c}, not as facts" for p, c, _ in rows if p in mine and c != "facts"]
    out += [f"{p}: compared as facts, but the build's checks (output.migrated) do not hold it as a page v2 builds" for p, c, _ in rows if c == "facts" and p not in mine]
    return out


def compare(main_dir, v2_dir, rules, facts_readers=None):
    """Every file either side holds, judged by its class. Returns (rows, problems)."""
    facts_readers = facts_readers or {}
    A, B = walk(main_dir), walk(v2_dir)
    ids = {"main": build_id(main_dir), "v2": build_id(v2_dir)}
    rows, problems = [], []

    def masked(data, side):
        return data.replace(ids[side].encode(), b"<BUILD>") if ids[side] else data

    for p in sorted(set(A) | set(B)):
        r = classify(p, rules)
        a = read(A[p]) if p in A else None
        b = read(B[p]) if p in B else None
        if r is None:
            rows.append((p, "none", "FAIL"))
            problems.append(f"{p}: in no class. Every file a build holds must be listed in tests/parity/manifest.json "
                            f"({'only v2 has it' if a is None else 'only main has it' if b is None else 'both sides have it'})")
            continue
        c, bad = r["class"], None
        if c == "new":
            if a is not None:
                bad = "listed as new in v2, but main has it too"
        elif c == "retired":
            if b is not None:
                bad = "listed as retired, but v2 still has it"
        elif a is None:
            bad = f"only v2 has it (class {c} needs it on both sides; list it as new if that is intended)"
        elif b is None:
            bad = f"v2 is missing it (class {c} needs it on both sides; list it as retired if that is intended)"
        elif c == "identical":
            if a != b:
                if r.get("mask") == "build-id" and masked(a, "main") == masked(b, "v2"):
                    pass
                else:
                    bad = "differs, and it must be the same byte for byte"
                    if r.get("mask") == "build-id":
                        bad += " once each side's own build ID is masked"
                    bad += ". " + where(masked(a, "main") if r.get("mask") else a, masked(b, "v2") if r.get("mask") else b)
        elif c == "facts":
            reader = facts_readers.get(r.get("reader"))
            if reader is None:
                bad = f"class facts, but no facts reader called {r.get('reader')!r} exists yet, so it cannot be compared"
            else:
                diff = reader(p, a, b)
                if diff:
                    bad = "facts differ: " + "; ".join(diff[:6]) + (" …" if len(diff) > 6 else "")
        elif c == "by-design":
            k = r["check"]
            if k == "build-id":
                if not (ids["main"] and ids["v2"]):
                    bad = "a side has no readable build ID in version.txt"
                elif masked(a, "main") != masked(b, "v2"):
                    bad = "differs in more than the build ID. " + where(masked(a, "main"), masked(b, "v2"))
            elif k == "additions-only":
                la, lb = a.decode("utf-8", "replace").splitlines(), b.decode("utf-8", "replace").splitlines()
                gone = [x for tag, i1, i2, _, _ in difflib.SequenceMatcher(None, la, lb, autojunk=False).get_opcodes()
                        if tag in ("delete", "replace") for x in la[i1:i2]]
                if gone:
                    bad = f"v2 may only add lines to it, but {len(gone)} of main's lines are gone or changed, first: {gone[0].strip()[:90]!r}"
            elif k == "sw-handover":
                bad = "; ".join(sw_handover(A[p], B[p])) or None
            elif k == "manifest-colours":
                bad = manifest_colours(a, b)
            elif k == "trip-pins":
                bad = trip_pins(a, b)
            elif k != "source":
                bad = f"the manifest names a check ({k!r}) that parity does not know"
        rows.append((p, c, "FAIL" if bad else "ok"))
        if bad:
            problems.append(f"{p}: {bad}")
    return rows, problems


# ----------------------------------------------------------------------------- checks that need both sides (step 7)
def calendar_uids(text):
    return [m.group(1).strip() for m in re.finditer(r"^UID:(.*)$", text, re.M)]


def check_calendar(main_dir, v2_dir):
    """N10: the calendar's event IDs are exactly v1's. A changed ID gives every subscriber a duplicate event."""
    try:
        a = calendar_uids(read(os.path.join(main_dir, "calendar.ics")).decode())
        b = calendar_uids(read(os.path.join(v2_dir, "calendar.ics")).decode())
    except OSError as ex:
        return [f"calendar.ics: could not be read ({ex.filename})"]
    out = []
    if len(set(b)) != len(b):
        out.append("calendar.ics: v2 lists an event ID twice")
    lost, extra = sorted(set(a) - set(b)), sorted(set(b) - set(a))
    if lost:
        out.append(f"calendar.ics: v2 lost {len(lost)} event ID(s) that main has: {', '.join(lost[:4])}{' …' if len(lost) > 4 else ''}")
    if extra:
        out.append(f"calendar.ics: v2 has {len(extra)} event ID(s) main does not: {', '.join(extra[:4])}{' …' if len(extra) > 4 else ''}")
    return out


FEEDS = ["schedule.json", "history.json", "calendar.ics", "tonight.txt", "llms.txt", "weekly.md", "weekly-*.md", "sitemap.xml", "showpages.json"]


def json_fields(value, at=""):
    """Every field of a JSON value as a path: "days[].bravo[].time"."""
    out = set()
    if isinstance(value, dict):
        for k, v in value.items():
            out.add(f"{at}.{k}" if at else k)
            out |= json_fields(v, f"{at}.{k}" if at else k)
    elif isinstance(value, list):
        for v in value:
            out |= json_fields(v, at + "[]")
    return out


def feed_lists(main_dir, v2_dir):
    """The before and after lists PLAN section 8 asks Phase 3A for: every calendar.ics event ID and every schedule.json
    field, on main ("before") and on v2 ("after"), and each feed's size and fingerprint on both sides. It only reports;
    the comparing is done by the manifest's "identical" class and by check_calendar."""
    import hashlib
    A, B = walk(main_dir), walk(v2_dir)
    names = sorted(p for p in set(A) | set(B) if "/" not in p and any(glob_re(g).match(p) for g in FEEDS))
    side = lambda files, p: read(files[p]) if p in files else None
    mark = lambda d: "missing" if d is None else f"{len(d):,} bytes · sha256 {hashlib.sha256(d).hexdigest()[:16]}"
    feeds = [(p, mark(side(A, p)), mark(side(B, p)), side(A, p) is not None and side(A, p) == side(B, p)) for p in names]
    ids = [calendar_uids(d.decode()) if d is not None else [] for d in (side(A, "calendar.ics"), side(B, "calendar.ics"))]
    fields = [sorted(json_fields(json.loads(d))) if d is not None else [] for d in (side(A, "schedule.json"), side(B, "schedule.json"))]
    return {"feeds": feeds, "ids": ids, "fields": fields}


def feeds_section(name, f, full=True):
    same = lambda a, b: "the same list, in the same order" if a == b else "DIFFERENT"
    L = [f"## {name}", "",
         f"- `calendar.ics` event IDs: main {len(f['ids'][0])}, v2 {len(f['ids'][1])}: **{same(*f['ids'])}**",
         f"- `schedule.json` fields: main {len(f['fields'][0])}, v2 {len(f['fields'][1])}: **{same(*f['fields'])}**",
         "", "| Feed | main (before) | v2 (after) | Byte for byte |", "|---|---|---|---|"]
    L += [f"| `{p}` | {a} | {b} | {'✅ identical' if ok else '❌ differs'} |" for p, a, b, ok in f["feeds"]]
    if full:
        for title, (a, b) in (("Every `schedule.json` field", f["fields"]), ("Every `calendar.ics` event ID", f["ids"])):
            L += ["", f"### {title}", "", "| # | main (before) | v2 (after) |", "|---|---|---|"]
            L += [f"| {n + 1} | `{a[n] if n < len(a) else '—'}` | `{b[n] if n < len(b) else '—'}` |" for n in range(max(len(a), len(b)))]
    return L


def check_recorded_ids(fx_dir, main_dir):
    """The ID list recorded for a fixture day (calendar-uids.txt) is still what main makes from that day's data.
    tests/test_output_rules.py holds v2 to the recorded list, so a list that has gone stale would hold v2 to the wrong IDs."""
    day, rec = os.path.basename(fx_dir), os.path.join(fx_dir, "calendar-uids.txt")
    if not os.path.isfile(rec):
        return [f"tests/fixtures/{day}/calendar-uids.txt is missing, so nothing holds v2 to v1's calendar IDs on this day. "
                "Run: python3 tests/fixtures/record_uids.py"]
    want = [x for x in read(rec).decode("utf-8").splitlines() if x and not x.startswith("#")]
    try:
        have = calendar_uids(read(os.path.join(main_dir, "calendar.ics")).decode("utf-8"))
    except OSError as ex:
        return [f"calendar.ics: could not be read ({ex.filename})"]
    if want == have:
        return []
    gone, new = sorted(set(want) - set(have)), sorted(set(have) - set(want))
    what = "; ".join(x for x in (f"recorded but no longer made: {', '.join(gone[:3])}" if gone else "",
                                 f"made but not recorded: {', '.join(new[:3])}" if new else "",
                                 "" if gone or new else "same IDs in a different order") if x)
    return [f"tests/fixtures/{day}/calendar-uids.txt no longer matches the calendar main makes from this day ({what}). "
            "If main changed how IDs are made, that needs Brent before anything is re-recorded"]


V1_COPIES = [   # (main's file, v2's frozen copy of it, where v2 keeps those rules, how to refresh the copy)
    ("check.js", "tests/js/v1_check.js", "src/checks/data_rules.js"),
    ("validate.py", "tests/v1_validate.py", "src/checks/bundle.py"),
    ("sw.tpl.js", "src/checks/v1_sw.js", "src/sw/sw.js"),   # v1's worker: the build's handover check (N13) runs v2's worker against it
]


def check_rules_in_step(main_dir, v2_dir):
    """main still keeps its rules inside check.js and validate.py; v2 keeps them in src/checks/. The rule tests compare
    the two through frozen copies of main's files. If main changes a rule, a copy goes stale and the comparison would
    keep passing against yesterday's rules, so parity stops here until the rule is ported."""
    out = []
    for theirs, copy, home in V1_COPIES:
        try:
            a = read(os.path.join(main_dir, theirs))
        except OSError:
            out.append(f"{theirs} is missing from main")
            continue
        try:
            b = read(os.path.join(v2_dir, *copy.split("/")))
        except OSError:
            out.append(f"{copy} is missing from v2, so nothing proves v2's rules match main's {theirs}")
            continue
        if a != b:
            out.append(f"main's {theirs} is no longer the file {copy} was copied from: main changed a rule. Port the change "
                       f"into {home}, refresh the copy (git show origin/main:{theirs} > {copy}) and run the tests, "
                       "which then prove the port matches")
    return out


# The three analytics values (N07, PLAN 2.7.3). Each of v1's pages pastes its own loader, with the Cloudflare token, the
# Umami website ID and data-domains written into it. v2 keeps them once, in the shared script every public page loads.
# Since Phase 3B no page on v2 carries a loader, so nothing built on v2 shows that its values are still main's: this
# does. main's side is read off /about, /widget and /developers, the pages this phase moved. (main's homepage also
# lists the site's old address in data-domains; v2 dropped that on purpose in Phase 2: PLAN 2.7.10, "one data-domains
# value everywhere", and N07 fails on the old address.)
ANALYTICS_MAIN = ["about.html", "widget.html", "developers.html"]
ANALYTICS_V2 = ["assets/site.js"]


def analytics_values(base, files=None):
    """{what: every value of it found} in the files of one build that load the analytics (v2's shared script by default)."""
    output = _migrated(base)
    out = {"Cloudflare token": set(), "Umami website ID": set(), "data-domains value": set()}
    for f in (files if files is not None else ANALYTICS_V2):
        full = os.path.join(base, f)
        if not os.path.isfile(full):
            continue
        text = read(full).decode("utf-8", "replace")
        if output.UMAMI_SCRIPT not in text and output.CF_HOST not in text:
            continue
        for name, rx in (("Cloudflare token", output._CF), ("Umami website ID", output._UM), ("data-domains value", output._DM)):
            out[name] |= set(rx.findall(text))
    return {k: sorted(v) for k, v in out.items()}


def check_analytics_values(main_dir, v2_dir):
    a, b = analytics_values(main_dir, ANALYTICS_MAIN), analytics_values(v2_dir)
    out = []
    for name in a:
        if len(a[name]) != 1:
            out.append(f"analytics: main's /about, /widget and /developers should send one {name}; found {a[name] or 'none'}, so there is nothing to hold v2 to")
        elif b[name] != a[name]:
            out.append(f"analytics: main's pages send the {name} {a[name][0]!r} and v2's shared script sends {b[name] or 'none'}")
    return out


def both_sides_checks(main_dir, v2_dir):
    """Returns (name, problems) pairs. The feed-format and old-address checks live in src/checks and join in here."""
    out = [("calendar IDs (N10)", check_calendar(main_dir, v2_dir)),
           ("rules in step with main (C01 to C69, V01 to V20)", check_rules_in_step(main_dir, v2_dir)),
           ("the analytics values v2's shared script sends are the ones main's /about, /widget and /developers send (N07)", check_analytics_values(main_dir, v2_dir))]
    try:
        sys.path.insert(0, v2_dir)
        try:
            for k in [k for k in sys.modules if k == "src" or k.startswith("src.")]:
                del sys.modules[k]
            from src.checks import output as output_checks  # noqa: E402  (v2's own copy of the rules)
        finally:
            sys.path.pop(0)
    except ImportError:
        out.append(("feed formats (N09) and old addresses (N12)", ["src/checks/output.py is missing from v2, so these were NOT RUN"]))
        return out
    out.append(("feed formats (N09)", output_checks.feed_formats(v2_dir)))
    out.append(("old addresses (N12)", output_checks.old_addresses(main_dir, v2_dir)))
    return out


# ------------------------------------------------------------------------------------------- what the freeze covers
# The shims freeze Date, Intl.DateTimeFormat, datetime and time.time. These are the other ways code can learn the time.
# None of them is used by a build today. If one appears in code that runs during a build (or in the page v1 bakes in
# Chrome), the frozen clock would miss it without anyone noticing, so parity stops and says where.
UNFROZEN = [
    (r"\.(?:js|html)$", r"performance\.(?:now|timeOrigin)|\bTemporal\.|document\.lastModified|process\.(?:hrtime|uptime)"),
    (r"\.py$", r"time\.(?:monotonic|perf_counter|process_time)|\bget[mc]time\b|\bst_[mc]time\b|\bos\.times\b"),
]
BUILD_CODE = ["*.py", "check.js", "template.html", "sw.tpl.js", "src/**"]   # what runs in a build, or in the baked page
NOT_BUILD = {"costlog.py", "apply_grid.py"}   # routine tools in the root that no build runs


def clock_coverage(base, label):
    out, pats = [], [glob_re(x) for x in BUILD_CODE]
    for p, full in walk(base).items():
        if p in NOT_BUILD or not any(x.match(p) for x in pats):
            continue
        for ext, rx in UNFROZEN:
            if re.search(ext, p):
                for n, line in enumerate(read(full).decode("utf-8", "replace").splitlines(), 1):
                    m = re.search(rx, line)
                    if m:
                        out.append(f"{label} {p}:{n} reads the time with {m.group(0)}, which the frozen clock does not cover. "
                                   "Extend tests/parity/freeze/ before trusting this run")
    return out


# ------------------------------------------------------------------------------------------------------------ cases
def updated_of(base):
    m = re.search(r'UPDATED\s*=\s*"(\d{4}-\d{2}-\d{2})"', read(os.path.join(base, "data.js")).decode("utf-8", "replace"))
    return m.group(1) if m else None


def et(day, hhmm):
    """That wall-clock time in New York, as an instant with its UTC offset."""
    from zoneinfo import ZoneInfo
    h, m = map(int, hhmm.split(":"))
    return dt.datetime.combine(dt.date.fromisoformat(day), dt.time(h, m), ZoneInfo("America/New_York")).isoformat()


def fixture_cases():
    out = []
    if not os.path.isdir(FIXTURES):
        return out
    for name in sorted(os.listdir(FIXTURES)):
        spec = os.path.join(FIXTURES, name, "parity.json")
        if os.path.isfile(spec):
            s = read_json(spec)
            for mnt in s["moments"]:
                out.append({"name": f"{name} @ {mnt['label']}", "data": os.path.join(FIXTURES, name), "now": mnt["now"],
                            "expect": mnt.get("expect", "builds"), "covers": s.get("covers", [])})
    return out


def run_case(case, main_dir, v2_dir, rules, path=None, keep_out=None):
    """Build both sides for one case and compare. Returns a dict for the report."""
    res = {"name": case["name"], "now": case["now"], "problems": [], "rows": [], "checks": [], "notes": []}
    if browser(path) is None:
        res["problems"].append("homepage: NOT RUN. No headless Chrome was found (looked for " + ", ".join(CHROMES) + "). v1 bakes "
                               "its homepage in Chrome, so without one the frozen clock never reaches that page and it cannot be compared. "
                               "Parity fails rather than skip it (R-07)")
        return res
    for side in (main_dir, v2_dir):
        if case.get("data"):
            apply_fixture(case["data"], side)
        commit_copy(side)
    builds = [run_build(main_dir, case["now"], "main", path), run_build(v2_dir, case["now"], "v2", path)]
    res["frozen"] = {b["label"]: b["frozen"] for b in builds}
    if keep_out:
        for b in builds:
            write_text(os.path.join(keep_out, f"{re.sub(r'[^A-Za-z0-9]+', '-', case['name'])}-{b['label']}.log"), b["out"] + "\n")
    if not all(b["ok"] for b in builds):
        m, v = builds
        if not m["ok"] and not v["ok"]:
            if stopped_text(m) != stopped_text(v):
                res["problems"].append("both builds stopped, with different messages:\n--- main\n" + stopped_text(m)[-1500:] + "\n--- v2\n" + stopped_text(v)[-1500:])
            elif case.get("expect") == "stops":
                res["notes"].append("both builds stopped with the same message, as this case expects")
            else:
                res["problems"].append("both builds stopped at this moment (same message), so nothing was compared:\n" + stopped_text(m)[-1500:])
        else:
            bad = v if m["ok"] else m
            res["problems"].append(f"the {bad['label']} build stopped and the other side built:\n" + stopped_text(bad)[-1500:])
        return res
    if case.get("expect") == "stops":
        res["problems"].append("this case expects both builds to stop, but both built")
    bad = run_main_extras(main_dir, case["now"], path)
    if bad:
        res["problems"].append(bad)
    for b in builds:
        if os.path.exists(os.path.join(main_dir if b["label"] == "main" else v2_dir, "prerender.py")) and b["frozen"]["chrome"] != 1:
            res["problems"].append(f"{b['label']}: the frozen clock reached the pre-render {b['frozen']['chrome']} times (expected once), "
                                   "so the homepage may have been baked at the real time")
        if b["frozen"]["python"] < 1 or b["frozen"]["node"] < 1:
            res["problems"].append(f"{b['label']}: the frozen clock was not loaded (python {b['frozen']['python']}, node {b['frozen']['node']})")
    res["problems"] += clock_coverage(main_dir, "main") + clock_coverage(v2_dir, "v2")
    rows, problems = compare(main_dir, v2_dir, rules, facts.READERS)
    res["rows"], res["problems"] = rows, res["problems"] + problems
    res["feeds"] = feed_lists(main_dir, v2_dir)
    checks = both_sides_checks(main_dir, v2_dir)
    checks.append(("homepage views drawn in a browser: Bravo, Peacock, each with Past 7 days (PLAN 6.3)", check_views(main_dir, v2_dir, case["now"], path)))
    checks.append(("show pages and /wwhl drawn in a browser at four moments: the card rolls forward the same on both sides (PLAN 2.7.7)", check_show_views(main_dir, v2_dir, case["now"], path)))
    checks.append(("/me in both states and the beta page at every ?through= stage, drawn in a browser on both sides (Phase 3B)", check_utility_views(main_dir, v2_dir, case["now"], path)))
    checks.append(("the episode guide (every view of main's), Trip Atlas (nine views, both sides) and the Watch guide (ten views, both sides) drawn in a browser (Phases 4A and 4B)", check_extras_views(main_dir, v2_dir, case["now"], path)))
    checks.append(("the pages compared as facts are the pages the build's checks hold as v2's", check_migrated_list(v2_dir, rows)))
    if case.get("data"):
        checks.append(("recorded calendar IDs still match main (N10)", check_recorded_ids(case["data"], main_dir)))
    for name, probs in checks:
        res["checks"].append((name, probs))
        res["problems"] += probs
    return res


# ----------------------------------------------------------------------------------------------------------- report
def summary_table(rows):
    counts = {}
    for _, c, state in rows:
        k = counts.setdefault(c, [0, 0])
        k[0] += 1
        k[1] += state != "ok"
    lines = ["| Class | Files | Differences |", "|---|---|---|"]
    for c in list(CLASSES) + ["none"]:
        if c in counts:
            lines.append(f"| {c if c != 'none' else 'in no class'} | {counts[c][0]} | {counts[c][1]} |")
    lines.append(f"| **all** | **{len(rows)}** | **{sum(v[1] for v in counts.values())}** |")
    return "\n".join(lines)


def page_status(rows):
    """The site's pages, by who builds them on v2: (built by v2's own code, not yet migrated, anything else).
    A page is an HTML file the public can open; the mockups are not site pages. Which pages v2 builds is the list the
    build's own checks use (MIGRATED in src/checks/output.py), so this cannot drift from what N06 and N22 hold."""
    if REPO not in sys.path:
        sys.path.insert(0, REPO)
    from src.checks import netlify_rules, output  # noqa: E402
    cfg = netlify_rules.load(REPO)
    done, waiting, other = [], [], []
    for path, cls, _ in rows:
        if not path.endswith(".html") or path.startswith(output.MOCKUPS) or not netlify_rules.is_public(cfg, path):
            continue
        if path in output.MIGRATED or cls == "facts":   # the show pages follow data.js; check_migrated_list holds the two lists together
            done.append((path, cls))
        elif cls == "identical":
            waiting.append(path)
        else:
            other.append((path, cls))
    return done, waiting, other


def pages_section(rows):
    """The report's list of pages: which ones v2 builds, and which are not yet migrated."""
    done, waiting, other = page_status(rows)
    L = ["## Pages on v2", "",
         f"- **Built by v2's own code ({len(done)}):** " + (", ".join(f"`{p}` (compared as {c})" for p, c in done) or "none yet") + ".",
         f"- **Not yet migrated ({len(waiting)}):** still made by v1's code on v2, and compared with main byte for byte. "
         + (", ".join(f"`{p}`" for p in waiting) or "none") + "."]
    if other:
        L.append(f"- **Neither ({len(other)}):** " + ", ".join(f"`{p}` ({c})" for p, c in other) + ".")
    return L


def write_report(meta, results):
    os.makedirs(OUT, exist_ok=True)
    bad = sum(len(r["problems"]) for r in results)
    L = ["# Parity report", "",
         f"- Result: **{'PASS: zero differences' if not bad else f'FAIL: {bad} problem(s)'}**",
         f"- main: `{meta['main_sha'][:7]}` ({meta['main_ref']}{', fetched now' if meta['fetched'] else ', NOT fetched'})",
         f"- v2: `{meta['v2_sha'][:7]}` on `{meta['branch']}`" + (f", plus {meta['dirty']} uncommitted file(s)" if meta["dirty"] else ""),
         f"- Browser for v1's pre-render: {meta['browser'] or 'none found'}",
         f"- Run at {meta['ran']} (the real time; each case below names its frozen moment)"]
    if meta["behind"]:
        L.append(f"- v2's copy differed from main in {len(meta['behind'])} data or log file(s) before parity made them the same: "
                 + ", ".join(meta["behind"][:8]) + (" …" if len(meta["behind"]) > 8 else "") + ". Merge main into v2 before shipping.")
    else:
        L.append("- v2's data and logs already matched main's.")
    L += ["", "| Case | Frozen at | Files | Result |", "|---|---|---|---|"]
    for r in results:
        L.append(f"| {r['name']} | {r['now']} | {len(r['rows']) or 'n/a'} | {'✅ same' if not r['problems'] else '❌ ' + str(len(r['problems'])) + ' problem(s)'} |")
    first = next((r for r in results if r["rows"]), None)
    if first:
        L += [""] + pages_section(first["rows"])
    for r in results:
        L += ["", f"## {r['name']}", "", f"Frozen at `{r['now']}`."]
        if r.get("frozen"):
            L.append("Clock shim loaded: " + "; ".join(f"{k}: {v['python']} Python, {v['node']} Node, {v['chrome']} Chrome" for k, v in r["frozen"].items()) + ".")
        for n in r["notes"]:
            L.append(f"Note: {n}.")
        if r["rows"]:
            L += ["", summary_table(r["rows"])]
        for name, probs in r["checks"]:
            L.append(f"\n{name}: {'ok' if not probs else 'FAIL'}")
        if r["problems"]:
            L += ["", "Problems:", ""] + [f"- {p}" for p in r["problems"]]
    if results and results[0]["rows"]:
        L += ["", "## Every file in the first case", "", "| File | Class | Result |", "|---|---|---|"]
        L += [f"| `{p}` | {c} | {s} |" for p, c, s in results[0]["rows"]]
    write_text(os.path.join(OUT, "report.md"), "\n".join(L) + "\n")
    fed = [r for r in results if r.get("feeds")]
    if fed:
        F = ["# Feeds, before and after", "",
             f"main `{meta['main_sha'][:7]}` (before) and v2 `{meta['v2_sha'][:7]}` on `{meta['branch']}` (after), built from the same data with the clock frozen. "
             "Made by `python3 tests/parity/run.py`; the pass or fail is in `report.md`. The first case lists every calendar event ID and every "
             "`schedule.json` field side by side; the other cases give the counts and each feed's fingerprint.", ""]
        for n, r in enumerate(fed):
            F += feeds_section(f"{r['name']} (frozen at `{r['now']}`)", r["feeds"], full=not n) + [""]
        write_text(os.path.join(OUT, "feeds-before-after.md"), "\n".join(F))
    return bad


def v1_is_gone(ref="origin/main"):
    """True once the cutover is merged: the live branch itself is v2 (its stage says live and v1's pre-render is gone), so
    there is no v1 left to compare with. Until then, the cutover PR included, main is v1 and parity runs in full.
    Both signs are needed. A ref that can't be read is not a sign: the run carries on and fails the way it always has."""
    show = lambda path: sh(["git", "show", f"{ref}:{path}"], cwd=REPO, check=False)
    stage = show("src/stage.json")
    if stage.returncode or show("prerender.py").returncode == 0:
        return False
    try:
        return json.loads(stage.stdout).get("stage") == "live"
    except (ValueError, AttributeError):
        return False


V1_GONE = "main is v2 now (the cutover is merged), so there is no v1 build left to compare with. Parity's job ended there"


def prepare(main_ref, fetch, tmp):
    """The two copies, with main's data in both. Returns (main_dir, v2_dir, meta)."""
    fetched = False
    if fetch:
        r = sh(["git", "fetch", "-q", "origin", "main"], cwd=REPO, check=False)
        if r.returncode:
            raise ParityError("could not fetch origin/main, so 'that day's main' is unknown:\n" + r.stderr.strip()[-400:]
                              + "\nRun with --no-fetch to compare against the main this clone already has.")
        fetched = True
    main_dir, v2_dir = os.path.join(tmp, "main"), os.path.join(tmp, "v2")
    main_sha = clone(main_ref, main_dir)
    v2_sha = clone("HEAD", v2_dir)
    dirty = overlay_working_tree(v2_dir)
    behind = put_data(main_dir, v2_dir, SYNC)
    meta = {"main_ref": main_ref, "main_sha": main_sha, "v2_sha": v2_sha, "fetched": fetched, "dirty": len(dirty), "behind": behind,
            "branch": sh(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=REPO).stdout.strip(), "browser": browser(),
            "ran": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    return main_dir, v2_dir, meta


def reset_copy(base, sha):
    """Back to a clean checkout between cases (a build leaves its outputs behind)."""
    sh(["git", "checkout", "-q", "-f", "--detach", sha], cwd=base)
    sh(["git", "clean", "-q", "-f", "-d", "-x"], cwd=base)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compare v2's build with the live site's (PLAN section 6).")
    ap.add_argument("--case", default="all", help="live, all (default), or part of a fixture case's name")
    ap.add_argument("--now", help="freeze today's main at this instant (with a UTC offset) instead of mid-afternoon on its own day")
    ap.add_argument("--main-ref", default="origin/main")
    ap.add_argument("--no-fetch", action="store_true", help="compare against the main this clone already has")
    ap.add_argument("--list", action="store_true", help="print the cases and stop")
    ap.add_argument("--keep", action="store_true", help="keep the two copies and the build output for looking at")
    a = ap.parse_args(argv)

    tmp = tempfile.mkdtemp(prefix="ct-parity-")
    try:
        rules = load_manifest()
        if v1_is_gone(a.main_ref):
            raise ParityError(V1_GONE + ". To compare with v1 anyway, pass --main-ref with a commit from before the cutover.")
        main_dir, v2_dir, meta = prepare(a.main_ref, not a.no_fetch and not a.list, tmp)
        day = updated_of(main_dir)
        if not day:
            raise ParityError("main's data.js has no readable UPDATED date")
        live = [{"name": "today's main @ " + (a.now or f"3:00 PM ET on {day}"), "now": a.now or et(day, "15:00")}]
        if not a.now:
            live += [{"name": f"today's main @ 5:59 AM ET on {day} (before the TV day rolls over)", "now": et(day, "05:59")},
                     {"name": f"today's main @ 6:00 AM ET on {day} (the TV day rolls over)", "now": et(day, "06:00")}]
        cases = live if a.case == "live" or a.now else live + fixture_cases() if a.case == "all" else \
            [c for c in live + fixture_cases() if a.case.lower() in c["name"].lower()]
        if a.list:
            for c in cases:
                print(f"{c['now']}  {c['name']}")
            return 0
        if not cases:
            raise ParityError(f"no case matches {a.case!r}")
        keep_out = OUT if a.keep else None
        if keep_out:
            os.makedirs(OUT, exist_ok=True)
        results = []
        for n, c in enumerate(cases):
            if n:
                reset_copy(main_dir, meta["main_sha"])
                reset_copy(v2_dir, meta["v2_sha"])
                overlay_working_tree(v2_dir)
                put_data(main_dir, v2_dir, SYNC)
            print(f"[{n + 1}/{len(cases)}] {c['name']} …", flush=True)
            results.append(run_case(c, main_dir, v2_dir, rules, keep_out=keep_out))
            print("      " + ("same" if not results[-1]["problems"] else f"{len(results[-1]['problems'])} problem(s)"), flush=True)
        bad = write_report(meta, results)
        print()
        print(f"main {meta['main_sha'][:7]} vs v2 {meta['v2_sha'][:7]}" + (f" + {meta['dirty']} uncommitted file(s)" if meta["dirty"] else ""))
        if results[0]["rows"]:
            print(summary_table(results[0]["rows"]))
            done, waiting, _ = page_status(results[0]["rows"])
            print(f"\npages built by v2: {len(done)} ({', '.join(p for p, _ in done) or 'none yet'}) · "
                  f"not yet migrated, still v1's code and byte-identical to main: {len(waiting)} (listed in the report)")
        for r in results:
            for p in r["problems"]:
                print(f"FAIL [{r['name']}] {p}")
        print(f"\n{'PARITY PASS: zero differences in ' + str(len(results)) + ' case(s)' if not bad else f'PARITY FAIL: {bad} problem(s)'}"
              f" · report: .parity/report.md")
        return 1 if bad else 0
    except ParityError as ex:
        print(f"PARITY COULD NOT RUN: {ex}", file=sys.stderr)
        return 2
    finally:
        if a.keep:
            print(f"kept the copies in {tmp}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
