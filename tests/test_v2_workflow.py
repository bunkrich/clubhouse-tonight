"""The one workflow v2 adds (.github/workflows/v2-checks.yml), held to what the plan allows (R-03, PLAN 2.4).

R-03: tests and parity on every PR into v2. No schedule, no secrets, nothing installed beyond what GitHub's runner has.
PLAN 2.4: v2 may add files under .github/, and never edits a workflow that main has (parity checks that part: .github/**
is in the identical class, so any change to one of main's workflows fails the comparison).
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, ".github", "workflows", "v2-checks.yml")


def lines():
    with open(FILE, encoding="utf-8") as f:
        return [x.rstrip("\n") for x in f]


def code():
    """The workflow without its comments."""
    return "\n".join(re.sub(r"(^|\s)#.*$", "", x) for x in lines())


class V2Workflow(unittest.TestCase):
    def test_it_runs_on_pull_requests_into_v2_and_nothing_else(self):
        text = code()
        block = text[text.index("\non:"):text.index("\npermissions:")]
        self.assertEqual([x.strip() for x in block.splitlines() if x.strip()], ["on:", "pull_request:", "branches: [v2]"])

    def test_no_schedule_no_secrets_no_write_access(self):
        text = code()
        for banned in ("schedule", "cron", "secrets.", "pull_request_target", "workflow_run", "id-token", "GITHUB_TOKEN"):
            self.assertNotIn(banned, text)
        perms = text[text.index("\npermissions:"):text.index("\nconcurrency:")]
        self.assertEqual([x.strip() for x in perms.splitlines() if x.strip()], ["permissions:", "contents: read"])

    def test_nothing_is_installed(self):
        text = code()
        for banned in ("pip install", "pip3 install", "npm i", "npm ci", "npx", "apt-get", "apt install", "brew ", "curl ", "wget ",
                       "setup-python", "setup-node"):
            self.assertNotIn(banned, text)

    def test_the_only_outside_actions_are_checkout_and_the_report_upload(self):
        uses = re.findall(r"uses:\s*(\S+)", code())
        self.assertEqual(uses, ["actions/checkout@v4", "actions/upload-artifact@v4"])

    def test_it_runs_every_test_then_parity(self):
        runs = [x.strip()[len("run: "):] for x in lines() if x.strip().startswith("run: ")]
        one_liners = [r for r in runs if r != "|"]   # the other two steps only print versions and the report
        self.assertEqual(one_liners, ["python3 -m unittest discover tests", "python3 tests/parity/run.py --no-fetch"])

    def test_the_checkout_brings_mains_history(self):
        self.assertRegex(code(), r"actions/checkout@v4\n\s+with:\n\s+fetch-depth: 0")

    def test_no_step_is_allowed_to_fail_quietly(self):
        self.assertNotIn("continue-on-error", code())
        self.assertNotIn("|| true", code())


if __name__ == "__main__":
    unittest.main()
