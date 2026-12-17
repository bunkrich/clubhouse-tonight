"""A v2 homepage built from a fixture day at a frozen moment, in a folder of its own (tests only).

    folder = fixture_home.build()                          Dec 8, 2026 at 3:00 PM ET, exactly as the live site had it
    folder = fixture_home.build(now="2026-12-08T21:10:00-05:00", version="123456abcdef")

The folder holds what a browser needs to open the page: data.js, index.html, /assets/ and version.txt. The page is
drawn by the real build steps (src/build/assets.js and src/build/home.js), so the test sees the code that ships.
Today's data is never used: a test that taps a Peacock button must not depend on tonight having one.
The caller removes the folder (shutil.rmtree).
"""
import json
import os
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIXTURES = os.path.join(ROOT, "tests", "fixtures")
NOW = "2026-12-08T15:00:00-05:00"
BUILD = "abcdefabcdef"
# the show pages the Dec 8 build made (showpages.json that morning)
PAGES = ["rhony", "rhoslc", "small-town-trouble-texas", "southern-charm", "rhop", "below-deck", "wife-swap-rh-edition", "rhonj", "wwhl"]


class BuildError(Exception):
    pass


def data_file(fixture):
    """The fixture's data.js: its own, or its base day's."""
    folder = os.path.join(FIXTURES, fixture)
    own = os.path.join(folder, "data.js")
    if os.path.isfile(own):
        return own
    with open(os.path.join(folder, "parity.json"), encoding="utf-8") as f:
        return data_file(json.load(f)["base"])


def render(folder, now=NOW, build=BUILD, src=None):
    """Draw the homepage for the data in folder at now. Returns (page text, what the build step said).
    src is the folder the build code is read from (a test may point it at a copy it has broken on purpose)."""
    step = os.path.join(src or os.path.join(ROOT, "src"), "build", "home.js")
    r = subprocess.run(["node", step], input=json.dumps({"root": folder, "build": build, "pages": PAGES, "desc": "A test page.", "seo": "A test page for search."}),
                       capture_output=True, text=True, env=dict(os.environ, CT_NOW=now), timeout=60)
    return (r.stdout if r.returncode == 0 else ""), r.stderr


def build(fixture="day-dec08", now=NOW, build=BUILD, version=None):
    """A folder with the fixture's homepage in it. version is what /version.txt says (the page's own build if not given)."""
    folder = tempfile.mkdtemp(prefix="ct-home-")
    shutil.copy(data_file(fixture), os.path.join(folder, "data.js"))
    r = subprocess.run(["node", os.path.join(ROOT, "src", "build", "assets.js"), folder], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise BuildError("the shared CSS and JS could not be built: " + r.stderr.strip()[-300:])
    page, said = render(folder, now, build)
    if "</html>" not in page:
        raise BuildError("the homepage could not be drawn: " + said.strip()[-300:])
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    with open(os.path.join(folder, "version.txt"), "w", encoding="utf-8") as f:
        f.write((version or build) + "\n")
    return folder
