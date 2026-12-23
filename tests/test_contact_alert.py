"""Tests for the contact form's Discord alert (netlify/functions/submission-created.js, audit SEC-08, Dec 23, 2026).

Discord refuses a whole post when a field value passes 1,024 characters, the description 4,096, or one message's embeds
6,000 in all, and the alert was then lost. A "[text](link)" in a message showed as a link whose address was hidden.
Runs the real function in Node with a stand-in for fetch: nothing is ever sent.
Run: python3 -m unittest tests.test_contact_alert
"""
import json, os, re, subprocess, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUNCTION = os.path.join(ROOT, "netlify", "functions", "submission-created.js")
HOOK = "https://discord.invalid/api/webhooks/TEST-FIXTURE"

HARNESS = r"""
const f = require(process.argv[1]);
const c = JSON.parse(process.argv[2]);
const sent = [];
globalThis.fetch = (url, o = {}) => new Promise((done, fail) => {
  sent.push({ url, body: JSON.parse(o.body), timeout: !!o.signal });
  if (c.hang) { if (o.signal) o.signal.addEventListener("abort", () => fail(o.signal.reason)); return; }
  done(new Response("", { status: 204 }));
});
const errors = []; console.error = (...a) => errors.push(a.map(String).join(" "));
const alive = setInterval(() => {}, 1000);   // Node's own timeout timers don't keep a process alive; Netlify's runtime does
(async () => {
  if (c.env) process.env.DISCORD_FORMS_WEBHOOK = c.env; else delete process.env.DISCORD_FORMS_WEBHOOK;
  const t = Date.now();
  const res = await f.handler({ body: JSON.stringify({ payload: c.payload }) });
  console.log(JSON.stringify({ res, sent, errors, ms: Date.now() - t, built: c.payload ? f.buildMessage(c.payload) : null }));
  clearInterval(alive);
})();
"""


def payload(**data):
    return {"form_name": "contact", "created_at": "2026-12-23T20:00:00.000Z", "data": {"topic": "Schedule fix", **data}}


def total(card):
    e = card["embeds"][0]
    return len(e["title"]) + len(e["description"]) + len(e["footer"]["text"]) + sum(len(x["name"]) + len(x["value"]) for x in e["fields"])


class ContactAlert(unittest.TestCase):
    def run_it(self, p, env=HOOK, hang=False):
        r = subprocess.run(["node", "-e", HARNESS, FUNCTION, json.dumps({"payload": p, "env": env, "hang": hang})],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_a_long_submission_still_fits_discords_limits(self):
        long = "x" * 5000
        out = self.run_it(payload(name=long, email=long, referrer=long, message=long))
        self.assertEqual(len(out["sent"]), 1)
        card = out["sent"][0]["body"]
        e = card["embeds"][0]
        self.assertLessEqual(total(card), 6000)
        self.assertLessEqual(len(e["description"]), 4096)
        self.assertLessEqual(len(e["title"]), 256)
        for x in e["fields"]:
            self.assertLessEqual(len(x["value"]), 1024, x["name"])
        self.assertEqual([x["name"] for x in e["fields"]], ["Name", "Reply to", "Sent from"])
        self.assertTrue(e["description"].endswith("…"))

    def test_markdown_that_escapes_still_fits(self):
        # every character escaped doubles in length: the card must still fit, with no half escape at the end
        heavy = "[]" * 4000
        card = self.run_it(payload(name="*" * 3000, email="_" * 3000, referrer="(" * 3000, message=heavy))["sent"][0]["body"]
        e = card["embeds"][0]
        self.assertLessEqual(total(card), 6000)
        self.assertLessEqual(len(e["description"]), 4096)
        for text in [e["description"]] + [x["value"] for x in e["fields"]]:
            body = text[:-1] if text.endswith("…") else text
            self.assertEqual(len(re.search(r"\\*$", body).group(0)) % 2, 0, "a lone backslash would escape the next character")
            self.assertEqual(re.sub(r"\\.", "", body), "", "every Markdown character is escaped")

    def test_a_masked_link_shows_as_typed(self):
        msg = "Fix the time here: [clubhousetonight.com/fix](https://example.invalid/phish) **now** @everyone <@123> `x` ~~y~~ > quote"
        e = self.run_it(payload(name="Brent_Fan", message=msg))["sent"][0]["body"]["embeds"][0]
        self.assertNotRegex(e["description"], r"(?<!\\)\]\(", "an unescaped ](...) would be a masked link")
        self.assertNotRegex(e["description"], r"(?<!\\)[*_~`|>#\[\]()<@]")
        self.assertEqual(re.sub(r"\\(.)", r"\1", e["description"]), msg, "unescaped, it is exactly what was typed")
        self.assertEqual(e["fields"][0]["value"], "Brent\\_Fan")

    def test_nobody_is_pinged(self):
        card = self.run_it(payload(message="@everyone @here"))["sent"][0]["body"]
        self.assertEqual(card["allowed_mentions"], {"parse": []})

    def test_an_ordinary_message_is_unchanged(self):
        out = self.run_it(payload(name="Sam", email="sam@example.com", referrer="https://clubhousetonight.com/rhony", message="Love the site. RHONY is on at 8:00 PM ET!"))
        e = out["sent"][0]["body"]["embeds"][0]
        self.assertEqual(e["title"], "📅 Schedule fix")
        self.assertEqual(e["description"], "Love the site. RHONY is on at 8:00 PM ET!")
        self.assertEqual([x["value"] for x in e["fields"]], ["Sam", "sam\\@example.com", "https://clubhousetonight.com/rhony"])
        self.assertEqual(out["res"], {"statusCode": 200, "body": "ok"})

    def test_a_discord_that_never_answers_is_given_up_on(self):
        out = self.run_it(payload(message="hello"), hang=True)
        self.assertTrue(out["sent"][0]["timeout"], "the post must carry a timeout")
        self.assertEqual(out["res"], {"statusCode": 200, "body": "ok"})
        self.assertLess(out["ms"], 9000, "inside the function's 10 seconds")
        self.assertEqual(len(out["errors"]), 1)
        self.assertIn("TimeoutError", out["errors"][0])
        self.assertNotIn("discord.invalid", out["errors"][0], "the webhook address is never logged")

    def test_no_webhook_or_another_form_sends_nothing(self):
        self.assertEqual(self.run_it(payload(message="hi"), env=None)["sent"], [])
        self.assertEqual(self.run_it({**payload(message="hi"), "form_name": "other"})["sent"], [])


if __name__ == "__main__":
    unittest.main()
