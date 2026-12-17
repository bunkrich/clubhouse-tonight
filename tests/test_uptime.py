"""Tests for the hourly site check (netlify/functions/uptime.mjs, Dec 14, 2026): what counts as down or stale, which ping is sent, and
that it does nothing until it has a ping address. Runs the real function in Node with a stand-in for the network.
Run: python3 -m unittest discover tests
"""
import json, os, re, subprocess, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUNCTION = os.path.join(ROOT, "netlify", "functions", "uptime.mjs")
PING = "https://ping.invalid/check"
HOME = '<title>Bravo Schedule Tonight · Clubhouse Tonight</title><script>{"dateModified":"%s"}</script>'
MORNING, NOON, NIGHT = "2026-12-14T16:41:00Z", "2026-12-14T17:41:00Z", "2026-12-15T04:41:00Z"  # 11:41 AM, 12:41 PM, 11:41 PM ET

HARNESS = """
const { run } = await import(process.argv[1]);
const c = JSON.parse(process.argv[2]);
const calls = [], waits = [];
const fetcher = async (url, o = {}) => {
  calls.push({ url, method: o.method || "GET", body: o.body || null, ua: (o.headers || {})["user-agent"] || null });
  if (url.startsWith("https://ping.invalid")) { if (c.pingDown) throw new Error("secret " + url); return new Response("OK"); }
  const answers = c.pages[new URL(url).pathname];
  const a = answers.length > 1 ? answers.shift() : answers[0];
  if (a === "timeout") throw new Error("The operation timed out");
  return typeof a === "number" ? new Response("x", { status: a }) : new Response(a);
};
const said = await run({ url: c.url, fetcher, sleep: async (ms) => { waits.push(ms); }, now: new Date(c.now) });
console.log(JSON.stringify({ said, calls, waits }));
"""


class Uptime(unittest.TestCase):
    def check(self, home=None, version=None, now=NOON, url=PING, **more):
        case = {"url": url, "now": now, "pages": {"/": home or [HOME % "2026-12-14"], "/version.txt": version or ["fb132dd75cc6"]}, **more}
        r = subprocess.run(["node", "--input-type=module", "-e", HARNESS, "file://" + FUNCTION.replace(" ", "%20"), json.dumps(case)],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.text = r.stdout
        out = json.loads(r.stdout.strip().splitlines()[-1])
        self.pings = [c for c in out["calls"] if c["url"].startswith(PING)]
        return out

    def fails(self, words, **case):
        out = self.check(**case)
        self.assertEqual([p["url"] for p in self.pings], [PING + "/fail"])
        self.assertIn(words, self.pings[0]["body"])
        return out

    def passes(self, **case):
        out = self.check(**case)
        self.assertEqual([p["url"] for p in self.pings], [PING])
        return out

    def test_off_until_it_has_an_address(self):
        for url in (None, ""):
            out = self.check(url=url)
            self.assertEqual(out["calls"], [])
            self.assertIn("off", out["said"])

    def test_up_and_current(self):
        out = self.passes()
        self.assertEqual({c["url"] for c in out["calls"]}, {"https://clubhousetonight.com/", "https://clubhousetonight.com/version.txt", PING})

    def test_down(self):
        self.fails("/ answered 503", home=[503])
        self.fails("/ The operation timed out", home=["timeout"])
        self.fails("/version.txt answered 404", version=[404])

    def test_one_bad_answer_is_tried_again(self):
        self.assertEqual(self.passes(home=[502, HOME % "2026-12-14"])["waits"], [3000])

    def test_the_wrong_page(self):
        self.fails("looks wrong", home=["<title>Site not found</title>"])
        self.fails("isn't a build id", version=["<html>404</html>"])

    def test_stale_only_from_noon(self):
        yesterday, older = [HOME % "2026-12-13"], [HOME % "2026-12-12"]
        self.passes(home=yesterday, now=MORNING)
        self.fails("stale: it still shows 2026-12-13", home=yesterday, now=NOON)
        self.fails("stale: it still shows 2026-12-12", home=older, now=MORNING)
        self.passes(now=NIGHT)  # still Dec 14 in New York

    def test_healthchecks_down_never_breaks_it_or_prints_the_address(self):
        self.check(pingDown=True)
        self.assertNotIn(PING, self.text.split("\n")[0])

    def test_the_hit_counter_does_not_count_it(self):
        out = self.check()
        agent = next(c["ua"] for c in out["calls"] if c["url"].endswith(".com/"))
        with open(os.path.join(ROOT, "netlify", "edge-functions", "hits.js"), encoding="utf-8") as f:
            hits = f.read()
        bots = re.findall(r'\["([^"]+)", "(?:ai|search|social|other)"\]', hits)
        self.assertGreater(len(bots), 20)
        self.assertEqual([b for b in bots if b.lower() in agent.lower()], [])
        self.assertIn('"/version.txt"', hits[hits.index("excludedPath"):])

    def test_the_built_home_page_has_what_it_looks_for(self):
        with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
            page = f.read()
        self.assertRegex(page, r'"dateModified":"\d{4}-\d{2}-\d{2}"')
        self.assertRegex(page, r"<title>[^<]*Clubhouse Tonight")
        with open(os.path.join(ROOT, "version.txt"), encoding="utf-8") as f:
            self.assertRegex(f.read().strip(), r"^[0-9a-f]{12}$")


if __name__ == "__main__":
    unittest.main()
