"""The Housewives Dictionary (/extras/dictionary/, Jan 1, 2027).

The data: the rules in validate.py catch a wrong name, episode or source, and every guide's terms join by themselves. The pages:
every word in full in plain HTML, on the page the index and the search send you to. The search and the quiz run in headless
Chrome when there is one.
"""
import copy
import datetime
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "tests"), os.path.join(ROOT, "scripts", "extras")):
    sys.path.insert(0, p)

import dictionary  # noqa: E402
from parity import draw  # noqa: E402
from src.build import extras  # noqa: E402
from src.checks import dom  # noqa: E402

HAVE_CHROME = draw.browser() is not None


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


class TheData(unittest.TestCase):
    def test_how_a_word_files(self):
        self.assertEqual([dictionary.sort_key(w) for w in ("The help", "A cockie", "'mercial", "Chateau Shereé")], ["help", "cockie", "mercial", "chateau sheree"])
        self.assertEqual([dictionary.page_of(w) for w in ("265 days", "The help", "'mercial", "Zen Wen")], ["a-b", "h-k", "l-n", "t-z"])
        self.assertEqual(dictionary.slug("Who gon' check me, boo?"), "who-gon-check-me-boo")
        letters = "".join(g for _, g in dictionary.GROUPS)
        self.assertEqual(sorted(letters), sorted("#abcdefghijklmnopqrstuvwxyz"), "every letter has one page")

    def test_every_guides_term_is_in_it_once(self):
        doc, es = dictionary.load(), dictionary.entries()
        self.assertEqual(len({e["id"] for e in es}), len(es), "two entries share an address")
        have = {dictionary.sort_key(e["word"]) for e in es} | {dictionary.sort_key(w["guide"]) for w in doc["words"] if w.get("guide")}
        for k in extras.rewatch_keys():
            for t in extras.rewatch_doc(k)["dictionary"]:
                self.assertIn(dictionary.sort_key(t["term"]), have, f"{k}: {t['term']}")

    def test_a_new_term_in_a_guide_joins_by_itself(self):
        guides = [copy.deepcopy(extras.rewatch_doc(k)) for k in extras.rewatch_keys()]
        guides[0]["dictionary"].append({"term": "TEST FIXTURE", "means": "A test.", "eps": []})
        self.assertEqual([e["kind"] for e in dictionary.entries(guides=guides) if e["word"] == "TEST FIXTURE"], ["joke"])

    def test_no_insult_or_illness_is_the_word_of_the_day(self):
        es = dictionary.entries()
        day = datetime.date(2027, 1, 1)
        seen = [dictionary.of_the_day(es, str(day + datetime.timedelta(n))) for n in range(sum(map(dictionary.fair, es)))]
        self.assertEqual(len({w["id"] for w in seen}), len(seen), "a word comes round again before the others have had a day")
        self.assertFalse([w["word"] for w in seen if w.get("quiet") or w["kind"] in ("fight", "joke")])
        for bad in ("Slam pig", "Prostitution whore", "Munchausen", "White trash"):
            self.assertNotIn(bad, [w["word"] for w in seen])

    def test_the_searchs_file_holds_the_same_words(self):
        d = extras.dict_data()
        self.assertEqual(json.loads(read(extras.DICT_DATA)), json.loads(json.dumps(d)), "the built file is behind: run python3 build.py")
        for w in d["w"]:
            self.assertIn(f' id="w-{w[1]}"', read("extras", "dictionary", d["p"][w[2]], "index.html"), w[0])

    def test_words_checked_against_the_recap(self):
        """Ones that were easy to get wrong: who said it, or to whom."""
        by = {w["word"]: w for w in dictionary.load()["words"]}
        self.assertEqual(by["besmirch"]["who"], ["Ramona Singer", "Carole Radziwill", "Aviva Drescher"])
        self.assertEqual(by["Herman Munster shoes"]["who"][0], "Kelly Bensimon")
        self.assertIn("nobody agrees", by["non-factor"]["story"])


class ThePages(unittest.TestCase):
    def test_every_word_is_whole_in_plain_html(self):
        text = {slug: " ".join(dom.parse(read("extras", "dictionary", slug, "index.html")).text.split()) for slug, _ in dictionary.GROUPS}
        for e in dictionary.entries():
            page = text[dictionary.page_of(e["word"])]
            for part in (e["word"], e["means"], e.get("story", ""), e.get("origin", "")):
                self.assertIn(" ".join(part.split()), page, e["word"])

    def test_the_index_reaches_every_word(self):
        links = re.findall(r'href="/extras/dictionary/([a-z-]+)/#(w-[a-z0-9-]+)"', read(extras.DICT))
        for e in dictionary.entries():
            self.assertIn((dictionary.page_of(e["word"]), e["id"]), links)

    def test_an_episode_link_lands_on_that_episode(self):
        for slug, _ in dictionary.GROUPS:
            for path, at in set(re.findall(r'href="/(extras/rewatch/[a-z]+/season-\d+/)#(e-s\d\d[a-z]\d\d)"', read("extras", "dictionary", slug, "index.html"))):
                self.assertIn(f'id="{at}"', read(path, "index.html"), path)

    def test_the_hub_and_the_cast_pages_lead_here(self):
        self.assertIn('href="/extras/dictionary/"', read("extras", "index.html"))
        self.assertIn('href="/extras/dictionary/"', read("extras", "rewatch", "rhonj", "cast", "index.html"))


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class TheScript(unittest.TestCase):
    PLAN = """[
      ["asked in the address", function(){}, snap],
      ["a word", function(){type("malap"); type("ingred")}, snap],
      ["by kind and show", function(){type("");pick("ds","rhoc");pick("dk","3")}, snap],
      ["nobody", function(){pick("ds","");pick("dk","");type("zzqx <b>")}, snap],
      ["empty", function(){type("")}, snap],
      ["every joke", function(){pick("dk","6")}, snap],
      ["more", function(){document.getElementById("dmore").click()}, snap],
      ["quiz", function(){document.getElementById("quiz").click()}, quiz],
      ["answer", function(){document.querySelector(".dopt button").click()}, quiz],
      ["next", function(){document.getElementById("quiz").click()}, quiz]]"""

    def test_the_search_and_the_quiz(self):
        before = ('var type=function(s){var b=document.getElementById("dq");b.value=s;b.dispatchEvent(new Event("input"))};'
                  'var pick=function(i,v){var b=document.getElementById(i);b.value=v;b.dispatchEvent(new Event("change"))};'
                  'var snap=function(){return JSON.stringify({say:document.getElementById("say").textContent,'
                  'words:[].map.call(document.querySelectorAll("#found b"),function(x){return x.textContent}),'
                  'bold:document.querySelectorAll("#say b").length,at:(document.activeElement.querySelector("b")||{}).textContent||""})};'
                  'var quiz=function(){return JSON.stringify({n:document.querySelectorAll(".dopt button").length,off:document.querySelectorAll(".dopt button:disabled").length,'
                  'yes:document.querySelectorAll(".dopt .yes").length,res:(document.getElementById("dres")||{}).textContent||"",next:document.getElementById("quiz").hidden})};')
        drawn = draw.draw_extras(ROOT, extras.DICT, "2027-01-01T15:00:00-05:00", start="/?q=ramona", taps=draw.steps(self.PLAN, before=before), budget=12000)
        self.assertNotIn("error", drawn)
        got = {k: json.loads(v) for k, v in draw.notes(drawn).items()}
        self.assertIn("Besmirch", got["asked in the address"]["words"])
        self.assertEqual(got["a word"]["words"], ["Ingredientses"])
        self.assertIn("Fla-mingle", got["by kind and show"]["words"])
        self.assertEqual((got["nobody"]["words"], got["nobody"]["bold"]), ([], 0))
        self.assertIn("No word matches", got["nobody"]["say"])
        self.assertEqual((got["empty"]["words"], got["empty"]["say"]), ([], ""))
        self.assertEqual(len(got["every joke"]["words"]), 24)
        self.assertEqual((len(got["more"]["words"]), got["more"]["at"]), (48, got["more"]["words"][24]))
        self.assertEqual((got["quiz"]["n"], got["quiz"]["off"], got["quiz"]["next"]), (3, 0, True))
        self.assertEqual((got["answer"]["off"], got["answer"]["yes"], got["answer"]["next"]), (3, 1, False))
        self.assertRegex(got["answer"]["res"], r"^(Right|Not that one)\. [01] of 1 so far\. See who said it$")
        self.assertEqual((got["next"]["n"], got["next"]["off"]), (3, 0))


if __name__ == "__main__":
    unittest.main()
