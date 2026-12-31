"""IndexNow: only real page changes are sent, only from the live site, and nothing here can break a build.
SHARED FILE with tools/indexnow.py and netlify/functions/deploy-succeeded.mjs (New Site Playbook)."""
import io
import json
import shutil
import subprocess
import tempfile
import unittest
import urllib.error
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "netlify.toml").exists())
TOOL = next(p for p in (ROOT / "tools/indexnow.py", ROOT / "scripts/indexnow.py", ROOT / "indexnow.py") if p.exists())
FUNCTION = ROOT / "netlify/functions/deploy-succeeded.mjs"

import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("indexnow", TOOL)
ix = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ix)

KEY = "0123456789abcdef0123456789abcdef"
PROD = {"CONTEXT": "production", "DEPLOY_ID": "d2"}


def page(words, title="T", head="", menu="Menu"):
    return f'<html><head><title>{title}</title><meta name="description" content="D">{head}</head><body><nav>{menu}</nav><main>{words}</main></body></html>'


def answers(data):
    def opener(req, timeout=0):
        if isinstance(data, Exception):
            raise data
        return io.BytesIO(data if isinstance(data, bytes) else json.dumps(data).encode())
    return opener


class Build(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)

    def site(self, files, extra=()):
        for path, html in files.items():
            f = self.dir / path.strip("/") / "index.html"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(html)
        locs = "".join(f"<url><loc>https://x.com{p}</loc></url>" for p in [*files, *extra])
        (self.dir / "sitemap.xml").write_text(f"<urlset>{locs}</urlset>")
        (self.dir / f"{KEY}.txt").write_text(KEY)

    def run_tool(self, live, env=PROD, numbers=True):
        return ix.run(self.dir, "x.com", numbers, env, answers(live))

    def test_only_added_changed_and_removed_pages(self):
        self.site({"/": page("home"), "/a/": page("old"), "/b/": page("same")})
        before = self.run_tool({"pages": {}})["pages"]
        self.site({"/": page("home"), "/a/": page("new words"), "/b/": page("same"), "/c/": page("added")})
        out = self.run_tool({"pages": before | {"https://x.com/gone/": "1"}})
        self.assertEqual(out["changed"], ["https://x.com/a/", "https://x.com/c/", "https://x.com/gone/"])
        self.assertEqual((out["key"], out["deploy"]), (KEY, "d2"))
        self.assertEqual(json.loads((self.dir / "indexnow.json").read_text()), out)

    def test_the_same_build_twice_sends_nothing(self):
        self.site({"/": page("home")})
        before = self.run_tool({"pages": {}})
        self.assertEqual(self.run_tool(before)["changed"], [])

    def test_stamps_menus_and_scripts_are_not_changes(self):
        same = [page("Updated Dec 14, 2026. Elf"), page("Updated Dec 15, 2026. Elf"), page("Updated Dec 15, 2026. Elf", menu="New menu"),
                page("Updated Dec 15, 2026. Elf<script>x=1</script>"), page("Last checked: Monday, December 14, 2026 at 6:13 AM ET. Elf").replace("Last c", "C")]
        self.assertEqual(len({ix.fingerprint(h) for h in same[:4]}), 1)
        row = lambda t: page(f'Elf<section class="r" data-indexnow="skip">{t}</section>')
        self.assertEqual(ix.fingerprint(row("a")), ix.fingerprint(row("b")))

    def test_a_date_that_is_news_still_counts(self):
        self.assertNotEqual(ix.fingerprint(page("New episode Dec 14, 9:00 PM")), ix.fingerprint(page("New episode Dec 15, 9:00 PM")))
        self.assertNotEqual(ix.fingerprint(page("x", title="A")), ix.fingerprint(page("x", title="B")))

    def test_numbers_can_be_left_out(self):
        a, b = page("Elf 12,987 votes #45 on Hulu"), page("Elf 12,994 votes #46 on Hulu")
        self.assertNotEqual(ix.fingerprint(a), ix.fingerprint(b))
        self.assertEqual(ix.fingerprint(a, False), ix.fingerprint(b, False))
        self.assertNotEqual(ix.fingerprint(a, False), ix.fingerprint(page("Elf 12,994 votes #46 on Netflix"), False))

    def test_private_pages_never_make_the_list(self):
        self.site({"/": page("home"), "/hidden/": page("x", head='<meta name="robots" content="noindex, follow">'),
                   "/copy/": page("x", head='<link rel="canonical" href="https://x.com/">')}, extra=["/no-file/"])
        (self.dir / "m").mkdir()
        (self.dir / "m/index.html").write_text(page("not in the sitemap"))
        self.assertEqual(list(self.run_tool({"pages": {}})["pages"]), ["https://x.com/"])

    def test_nothing_is_sent_when_we_can_not_compare(self):
        self.site({"/": page("home")})
        gone = urllib.error.HTTPError("u", 404, "no", {}, None)
        for live in (gone, urllib.error.URLError("down"), b"<html>the app</html>", {"pages": None}):
            self.assertEqual(self.run_tool(live)["changed"], [], live)
        self.assertEqual(self.run_tool({"pages": {}}, env={"CONTEXT": "deploy-preview"})["changed"], [])
        self.assertEqual(self.run_tool({"pages": {}}, env={})["changed"], [])

    def test_lastmod_is_the_day_we_saw_a_page_change(self):
        run = lambda live, day: ix.run(self.dir, "x.com", True, PROD, answers(live), day)
        self.site({"/": page("home"), "/a/": page("old"), "/b/": page("same")}); one = run({"pages": {}}, "2026-12-01")
        one["since"].pop("https://x.com/b/")   # a page we have never seen change
        self.site({"/": page("home"), "/a/": page("new"), "/b/": page("same")}); two = run(one, "2026-12-05")
        self.assertEqual(two["since"], {"https://x.com/": "2026-12-01", "https://x.com/a/": "2026-12-05"})
        sm = (self.dir / "sitemap.xml").read_text()
        self.assertIn("<loc>https://x.com/a/</loc><lastmod>2026-12-05</lastmod>", sm); self.assertIn("<loc>https://x.com/b/</loc></url>", sm)
        self.site({"/": page("home")}); run(urllib.error.URLError("down"), "2026-12-06")
        self.assertNotIn("lastmod", (self.dir / "sitemap.xml").read_text())   # can't compare: no date rather than a guess

    def test_a_date_the_build_already_gave_is_kept(self):
        """The show pages' dates come from build.py (showpages.sitemap_dates); only Extras and the utility pages, which had none, get one here."""
        self.site({"/": page("new"), "/b/": page("new")})
        sm = self.dir / "sitemap.xml"
        sm.write_text(sm.read_text().replace("<loc>https://x.com/</loc>", "<loc>https://x.com/</loc><lastmod>2026-12-02</lastmod>"))
        ix.run(self.dir, "x.com", True, PROD, answers({"pages": {}}), "2026-12-05")
        self.assertEqual(sm.read_text().count("<lastmod>"), 2)
        self.assertIn("<loc>https://x.com/</loc><lastmod>2026-12-02</lastmod>", sm.read_text())

    def test_a_broken_run_still_exits_0(self):
        r = subprocess.run(["python3", str(TOOL), str(self.dir / "nope"), "x.com"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("skipped", r.stdout)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class Send(unittest.TestCase):
    def node(self, code):
        out = subprocess.run(["node", "--input-type=module", "-e", f'import * as f from {json.dumps(FUNCTION.as_uri())};\n{code}'],
                             capture_output=True, text=True, check=True, timeout=60)
        return json.loads(out.stdout.strip().splitlines()[-1])

    def test_when_to_send(self):
        got = self.node('''
          const found = {host: "x.com", key: "k", deploy: "d2", changed: ["https://x.com/a/", "https://x.com/a/", "https://evil.com/"]};
          const p = (d, f = found) => f2(f.deploy, d, f); const f2 = (_, d, x) => f.plan(d, x);
          console.log(JSON.stringify([p({context: "production", id: "d2"}), p({context: "deploy-preview", id: "d2"}), p({context: "production", id: "d1"}),
            p({context: "production", id: "d2"}, {...found, changed: []}), p({context: "production", id: "d2"}, {...found, key: ""})]));''')
        self.assertEqual(got[0], {"urls": ["https://x.com/a/"]})
        self.assertTrue(all("skip" in g for g in got[1:]), got)

    def test_retries_once_when_busy_and_never_when_refused(self):
        got = self.node('''
          const go = async (...codes) => { const waits = []; let n = 0;
            const status = await f.send("x.com", "k", ["u"], async () => { const c = codes[n++]; if (!c) throw new Error("down");
              return {status: c, headers: new Map([["retry-after", c === 429 ? "3" : c === 503 ? "600" : null]])}; }, async (ms) => waits.push(ms));
            return [status, n, waits]; };
          console.log(JSON.stringify([await go(200), await go(429, 200), await go(429, 429), await go(403), await go(0, 202), await go(503)]));''')
        self.assertEqual(got, [[200, 1, []], [200, 2, [3000]], [429, 2, [3000]], [403, 1, []], [202, 2, [2000]], [503, 1, []]])

    def test_a_host_that_never_answers_is_given_up_on(self):
        """Audit SEC-16 (Dec 23, 2026): both requests carry a timeout, so a silent host can't use up the function's 10 s."""
        got = self.node('''
          const alive = setInterval(() => {}, 1000);   // Node's timeout timers don't keep a process alive; Netlify's runtime does
          const hang = (seen) => (url, o = {}) => new Promise((_, fail) => { seen.push(!!o.signal); if (o.signal) o.signal.addEventListener("abort", () => fail(o.signal.reason)); });
          const sendSeen = [], waits = [];
          let t = Date.now();
          const status = await f.send("x.com", "k", ["u"], hang(sendSeen), async (ms) => waits.push(ms), 50);
          const sendMs = Date.now() - t;
          const log = console.log; console.log = () => {}; process.env.URL = "https://x.com";
          const listSeen = []; globalThis.fetch = hang(listSeen);
          t = Date.now();
          const res = await f.handler({body: JSON.stringify({payload: {id: "d2", context: "production"}})});
          const handlerMs = Date.now() - t;
          clearInterval(alive);
          log(JSON.stringify({status, sendSeen, waits, sendMs, listSeen, res, handlerMs}));''')
        self.assertEqual((got["status"], got["sendSeen"], got["waits"]), (0, [True, True], [2000]), "two tries, then gives up")
        self.assertLess(got["sendMs"], 2000)
        self.assertEqual(got["listSeen"], [True])
        self.assertEqual(got["res"]["statusCode"], 200)
        self.assertRegex(got["res"]["body"], r"^failed, ignored: .*(timed out|aborted|TimeoutError)", got["res"])
        self.assertLess(got["handlerMs"], 9000)

    def test_the_whole_thing_and_a_failure_never_throws(self):
        got = self.node('''
          const log = console.log; console.log = () => {}; process.env.URL = "https://x.com"; const sent = [];
          globalThis.fetch = async (url, o) => { if (o && o.body) { sent.push(JSON.parse(o.body)); return {status: 202, headers: new Map()}; }
            return {ok: true, json: async () => ({host: "x.com", key: "k", deploy: "d2", changed: ["https://x.com/a/"]})}; };
          const ev = {body: JSON.stringify({payload: {id: "d2", context: "production"}})};
          const ok = await f.handler(ev);
          globalThis.fetch = async () => { throw new Error("down"); };
          const bad = [await f.handler(ev), await f.handler({body: "not json"})];
          log(JSON.stringify([ok, sent, bad.map((b) => b.statusCode)]));''')
        self.assertIn("1 pages, 202 accepted", got[0]["body"])
        self.assertEqual(got[1], [{"host": "x.com", "key": "k", "keyLocation": "https://x.com/k.txt", "urlList": ["https://x.com/a/"]}])
        self.assertEqual(got[2], [200, 200])


class ThisSite(unittest.TestCase):
    def test_the_build_runs_it_last_and_the_key_is_published(self):
        self.assertRegex((ROOT / "netlify.toml").read_text(), r'command = ".*indexnow\.py \S+ [\w.]+(?: --ignore-numbers)?(?: \|\| true\))?"')
        keys = [f for d in (ROOT, ROOT / "site", ROOT / "src", ROOT / "public") if d.is_dir() for f in d.glob("*.txt")
                if len(f.stem) == 32 and f.read_text().strip() == f.stem]
        self.assertEqual(len(keys), 1, keys)


if __name__ == "__main__":
    unittest.main()
