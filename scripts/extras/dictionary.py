"""The Housewives Dictionary (/extras/dictionary/, Jan 1, 2027): every word, in order, and the page it is on.

Two sources: data/extras/editorial/dictionary.json (the words the cast looked up, got wrong, made up or fought over, each
with who, when and a source) and the inside jokes already in the rewatch guides' own dictionaries (rewatch-<key>.json),
which join by themselves, so a term the weekly deep dive adds to a guide shows up here too.

Used by src/build/extras.py (the pages and the search's file) and validate.py (the rules).
"""
import hashlib
import json
import os
import re

import rewatch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(ROOT, "data", "extras", "editorial", "dictionary.json")

# What kind of moment it was: the key in the data, the words on the page, the words in the search's drop-down.
KINDS = [("looked", "Looked it up", "Words they looked up"), ("said", "Said it wrong", "Words said wrong"),
         ("wrong", "Wrong word", "Wrong word, right spirit"), ("made", "Made it up", "Words they made up"),
         ("fight", "Started a fight", "Words that started a fight"), ("big", "Big word", "Big words"),
         ("joke", "Inside joke", "Inside jokes")]
LABEL = {k: a for k, a, _ in KINDS}
# The pages. The addresses are fixed, so a link to a word keeps working: a page that outgrows its 12,000 bytes is split
# into two new ones here and in src/checks/output.py, and the old address gets a 301.
GROUPS = [("a-b", "#ab"), ("c-d", "cd"), ("e-g", "efg"), ("h-k", "hijk"), ("l-n", "lmn"), ("o-r", "opqr"), ("s", "s"), ("t-z", "tuvwxyz")]


def load():
    with open(PATH, encoding="utf-8") as f:
        return json.load(f)


def sort_key(word):
    """How a word files: no capitals, no "the" or "a" in front, no opening apostrophe."""
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"^(the|a) ", "", word.lower().replace("é", "e"))).strip()


def letter(word):
    c = sort_key(word)[0]
    return "#" if c.isdigit() else c


def page_of(word):
    return next(slug for slug, letters in GROUPS if letter(word) in letters)


def slug(word):
    return re.sub(r"[^a-z0-9]+", "-", word.lower().replace("é", "e").replace("'", "")).strip("-")


def entries(doc=None, guides=None):
    """Every entry, in dictionary order, each with its id. A guide's term that an entry of ours stands in for is left out, and
    so is an Ultimate Girls Trip term that is already in its own city's guide."""
    doc = doc or load()
    guides = guides or [rewatch.load(k) for k in rewatch.keys()]
    taken = {(w["show"], w["guide"]) for w in doc["words"] if w.get("guide")}
    ours = {sort_key(w["word"]) for w in doc["words"]}
    home = {sort_key(t["term"]) for g in guides if g["franchise"] != "rhugt" for t in g["dictionary"]}
    out = [dict(w, word=w["word"][0].upper() + w["word"][1:]) for w in doc["words"]]   # written as the guides write theirs
    for g in guides:
        k = g["franchise"]
        for t in g["dictionary"]:
            if (k, t["term"]) in taken or sort_key(t["term"]) in ours or (k == "rhugt" and sort_key(t["term"]) in home):
                continue
            out.append({"word": t["term"], "kind": "joke", "show": k, "who": [], "eps": t["eps"], "means": t["means"]})
    out.sort(key=lambda w: (letter(w["word"]) != "#", sort_key(w["word"]), w["show"]))
    for w in out:
        w["id"] = "w-" + slug(w["word"])
    ids = [w["id"] for w in out]
    for w in out:
        if ids.count(w["id"]) > 1:
            w["id"] += "-" + w["show"]
    return out


def fair(w):
    """Good for the word of the day and the quiz: has a story, and isn't an insult, an illness or a fight."""
    return w["kind"] not in ("joke", "fight") and not w.get("quiet")


def of_the_day(words, iso):
    """The day's word: a shuffled list that stays put, one step a day."""
    import datetime
    xs = sorted((w for w in words if fair(w)), key=lambda w: hashlib.md5(w["id"].encode()).hexdigest())
    return xs[datetime.date.fromisoformat(iso).toordinal() % len(xs)]
