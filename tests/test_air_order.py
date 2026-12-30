"""Every city's episodes in the order they aired (/extras/rewatch/air-order/; Brent, Dec 30, 2026: "you should be able to
order the episodes in order that they aired"). One list, by date, that shares each guide's ticks."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "scripts", "extras"), os.path.join(ROOT, "src", "build")]
import extras  # noqa: E402
import rewatch  # noqa: E402

AO = os.path.join(ROOT, "extras", "rewatch", "air-order")


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


class AirOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.order = rewatch.order()

    def test_the_list_runs_by_date_and_each_show_keeps_its_own_order(self):
        dates = [d for d, _k, _e in self.order]
        self.assertEqual(dates, sorted(dates))
        for k in {k for _d, k, _e in self.order}:
            ids = [e["id"] for _d, x, e in self.order if x == k]
            self.assertEqual(ids, sorted(ids), f"{k}: an episode comes before an earlier one")
            self.assertEqual(len(ids), len(set(ids)))

    def test_a_guide_and_the_list_hold_the_same_episodes(self):
        """They share their ticks, so an episode in one and not the other could never be finished."""
        for k in rewatch.keys():
            self.assertEqual([e["id"] for _d, x, e in self.order if x == k], [e["id"] for e in rewatch.load(k)["episodes"]], k)

    def test_nothing_that_has_not_aired_is_listed(self):
        h = json.loads(read(ROOT, "history.json"))
        last = max([r[0] for r in h["episodes"]] + list(h["wwhl"]))
        self.assertLessEqual(self.order[-1][0], last)

    def test_every_episode_is_on_its_years_page_in_order(self):
        for y in sorted({d[:4] for d, _k, _e in self.order}):
            page = read(AO, y, "index.html")
            self.assertEqual(re.findall(r'<li id="([a-z]+-s\d\de\d\d)"', page), [e["id"] for d, _k, e in self.order if d[:4] == y], y)

    def test_a_link_to_a_guide_lands_on_the_episode(self):
        for y in ("2010", "2021"):
            for k, n, code in re.findall(r'href="/extras/rewatch/([a-z]+)/season-(\d+)/#e-(s\d\de\d\d)"', read(AO, y, "index.html")):
                self.assertIn(f'id="e-{code}"', read(ROOT, "extras", "rewatch", k, f"season-{n}", "index.html"))

    def test_up_next_reads_the_same_list(self):
        x = json.loads(read(ROOT, extras.ORDER_DATA))
        got = [f"{x['k'][int(a)]}-{c}" for y in sorted(x["y"]) for a, c in re.findall(r"(\d+?)(s\d\de\d\d)", x["y"][y])]
        self.assertEqual(got, [e["id"] for _d, _k, e in self.order])
        self.assertEqual([k for k, g in zip(x["k"], x["g"]) if g], [k for k in x["k"] if k in rewatch.keys()])


if __name__ == "__main__":
    unittest.main()
