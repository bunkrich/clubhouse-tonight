"""The "Updated" pill when the morning refresh is late (src/ui/site.js section 6; audit DATA-02, EXP-09, UX-08, DES-20).

The refresh lands at about 6:18 AM ET. Until 9:00 AM ET yesterday's date is normal. From then on a page that still carries an
earlier day's date says so in its one pill and in a line under the top: on the homepage, a show's page, /wwhl and the
holiday page alike. The pages are the Dec 8 fixture day's, drawn in a browser at a chosen moment.
"""
import json
import os
import re
import shutil
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from parity import draw, fixture_home  # noqa: E402

SEE = """function(){var p=d.querySelectorAll("[data-upd]"),n=[].filter.call(d.querySelectorAll(".top .note"),function(x){return /update is running late/.test(x.textContent)&&!x.hidden});
  return JSON.stringify({pills:p.length,pill:p[0].textContent,cls:p[0].className,notes:n.length,note:n[0]?n[0].textContent:"",link:n[0]?n[0].querySelector("a").href:""})}"""
OFFLINE = 'Object.defineProperty(navigator,"onLine",{configurable:true,get:function(){return window.__on===true}});'
GO = 'function(){window.__on=%s;dispatchEvent(new Event("%s"))}'
GREEN = ("✓ Updated Dec 8", "st ok", 0)
LATE = ("Update late · last Dec 8", "st chk", 1)


def page_file(name, tag):
    """One committed page with its pill put back to Dec 8, the fixture's day."""
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        text = f.read()
    text, n = re.subn(r'(data-upd=")[^"]*("[^>]*>)✓ Updated \w{3} \d+<', r"\g<1>2026-12-08\g<2>✓ Updated Dec 8<", text)
    if n != 1:
        raise AssertionError("%s: %d 'Updated' pills that carry their date, not 1" % (name, n))
    path = os.path.join(FOLDER, tag)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return tag


def setUpModule():
    global FOLDER
    FOLDER = fixture_home.build()


def tearDownModule():
    shutil.rmtree(FOLDER, ignore_errors=True)


@unittest.skipUnless(draw.browser(), "no headless Chrome on this machine")
class Late(unittest.TestCase):
    def see(self, now, page=None, plan=None, before=""):
        taps = draw.steps(plan or '[["see", function(){}, %s]]' % SEE, before=before)
        got = draw.draw_file(FOLDER, page, now, taps=taps, budget=5000) if page else draw.draw(FOLDER, now, start="/", taps=taps, budget=5000)
        return {k: json.loads(v) for k, v in draw.notes(got).items() if v}

    def same(self, s, want):
        self.assertEqual((s["pill"], s["cls"], s["notes"]), want)
        self.assertEqual(s["pills"], 1, "one pill, never a green one beside a red one")

    def test_the_homepage_turns_at_nine(self):
        for now, want in (("2026-12-08T23:59:00-05:00", GREEN), ("2026-12-09T08:58:00-05:00", GREEN),
                          ("2026-12-09T09:00:30-05:00", LATE), ("2026-12-10T02:00:00-05:00", LATE), ("2026-12-11T15:00:00-05:00", LATE)):
            with self.subTest(now=now):
                self.same(self.see(now)["see"], want)

    def test_the_line_says_what_it_means_and_where_to_look(self):
        s = self.see("2026-12-09T15:00:00-05:00")["see"]
        self.assertEqual(s["note"], "Today's update is running late, so a time or a guest may have changed. Check Bravo's schedule")
        self.assertEqual(s["link"], "https://www.bravotv.com/schedule")

    def test_every_kind_of_page_with_the_pill_says_it(self):
        for name in ("rhony.html", "wwhl.html", "holiday-schedule.html"):
            with self.subTest(page=name):
                tag = page_file(name, "late-" + name)
                self.same(self.see("2026-12-09T08:58:00-05:00", tag)["see"], GREEN)
                self.same(self.see("2026-12-09T09:00:30-05:00", tag)["see"], LATE)

    def test_offline_comes_first_and_going_back_online_puts_it_right(self):
        plan = '[["off", function(){}, %s], ["on", %s, %s], ["again", %s, %s]]' % (SEE, GO % ("true", "online"), SEE, GO % ("false", "offline"), SEE)
        for now, on in (("2026-12-08T15:00:00-05:00", GREEN), ("2026-12-09T15:00:00-05:00", LATE)):
            with self.subTest(now=now):
                s = self.see(now, plan=plan, before=OFFLINE)
                self.same(s["off"], ("Offline · saved Dec 8", "st chk", 0))
                self.same(s["on"], on)
                self.same(s["again"], ("Offline · saved Dec 8", "st chk", 0))


if __name__ == "__main__":
    unittest.main()
