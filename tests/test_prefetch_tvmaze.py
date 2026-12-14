"""Tests for the TVmaze half of the prefetch (.github/prefetch.py): which rows and fields go into prefetch/tvmaze-bravo.json.
The file is public on GitHub, so it must not carry TVmaze's episode summaries (network text, word for word).
Run: python3 -m unittest discover tests
"""
import datetime as dt, importlib.util, json, os, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("prefetch", os.path.join(ROOT, ".github", "prefetch.py"))
prefetch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prefetch)


def episode(network, show, name):
    return {"airdate": "2026-12-14", "airtime": "20:00", "runtime": 60, "season": 13, "number": 10, "name": name,
            "summary": "<p>Network words that must not be saved.</p>", "url": "https://www.tvmaze.com/episodes/1/x",
            "show": {"name": show, "network": {"name": network}, "summary": "<p>Show words.</p>"}}


class TVmazeRows(unittest.TestCase):
    def rows(self, per_day):
        answers = iter([per_day] + [[]] * prefetch.DAYS)
        with mock.patch.object(prefetch, "get_json", lambda url, errors: next(answers)), mock.patch.object(prefetch.time, "sleep", lambda s: None):
            rows, days_ok = prefetch.tvmaze(dt.date(2026, 12, 14), [])
        self.assertEqual(days_ok, prefetch.DAYS)
        return rows

    def test_the_fields_the_routines_use_and_nothing_else(self):
        rows = self.rows([episode("Bravo", "Below Deck", "Nauti &amp; Nice"), episode("NBC", "Other", "Not Bravo")])
        self.assertEqual(rows, [{"date": "2026-12-14", "time": "20:00", "runtime": 60, "show": "Below Deck", "season": 13, "episode": 10,
                                 "title": "Nauti & Nice", "url": "https://www.tvmaze.com/episodes/1/x"}])

    def test_no_summary_text_anywhere(self):
        text = json.dumps(self.rows([episode("Bravo", "Below Deck", "Nauti Boys")]))
        self.assertNotIn("summary", text)
        self.assertNotIn("words", text)


if __name__ == "__main__":
    unittest.main()
