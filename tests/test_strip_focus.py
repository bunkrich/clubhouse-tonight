"""The day strip and the keyboard (audit A11Y-10, Dec 23, 2026): a tile that takes the focus is all on the screen.

    python3 -m unittest tests.test_strip_focus

On a phone the strip opens with tonight in the middle and earlier and later nights off both sides. Needs headless Chrome.
"""
import json
import os
import shutil
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from parity import draw, fixture_home  # noqa: E402
from test_iphone import FRAME_AT, READY  # noqa: E402

# each tile takes the focus in turn; what is left of it past each side of the screen, in px (under 0 = cut off)
TAB = """function(){
  var W=d.getElementById("fr").contentWindow,D=W.document,out=[];
  D.querySelectorAll(".strip .dt").forEach(function(t){
    t.focus();var b=t.getBoundingClientRect();
    out.push([D.activeElement===t,Math.round(b.left),Math.round(W.innerWidth-b.right)]);
  });
  return JSON.stringify(out)}"""


@unittest.skipUnless(draw.browser(), "the browser tests need headless Chrome")
class TheStripAndTheKeyboard(unittest.TestCase):
    def test_a_tile_that_takes_the_focus_is_all_on_the_screen_with_room_for_its_ring(self):
        folder = fixture_home.build()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        for width in (320, 390, 430):
            with self.subTest(width=width):
                got = draw.draw(folder, fixture_home.NOW, start="/", budget=8000,
                                taps=draw.steps('[["tabbed", %s, %s, %s]]' % (FRAME_AT % width, TAB, READY)))
                self.assertFalse(got.get("error"), got.get("error"))
                tiles = json.loads(draw.notes(got)["tabbed"])
                self.assertGreaterEqual(len(tiles), 7)
                self.assertTrue(all(t[0] for t in tiles), "every tile takes the focus")
                self.assertEqual([(i, t) for i, t in enumerate(tiles) if min(t[1:]) < 5], [], "a tile is cut off, or its 5 px ring is")


if __name__ == "__main__":
    unittest.main()
