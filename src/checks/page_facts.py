"""The facts a v2 page states, read off its HTML (PLAN 6.3). Standard library only.

v2's render code tags what it shows: data-facts="<kind>" starts a record (a day, a row, a premiere card ...) and
data-fact="<field>" marks one fact inside it. tagged(html) returns them as a flat list:

    [("week[1]/day[2026-12-09]/ep[1]/time", "8:00 PM"), ("week[1]/day[2026-12-09]/ep[1]/pk@", "https://..."), ...]

A record's key is its data-key or data-date, else its position among records of its kind. A fact on a link gives two
entries: its words, and its address under "<field>@" (a field written "name@" gives the address only). Anything under
an element with the hidden attribute is not on the page, so it is not read.

Nothing about v2's layout is known here, so a restyle cannot break the reader, and a fact that loses its tag goes
missing. Who uses it: the build's JavaScript-off check (N17 in output.py) and the parity script (tests/parity/facts.py),
which compares this list with the same facts read off v1's page.

say(path, value) puts one value into the single wording both sites are compared in. What it evens out is listed in
SAME and in its own comments, and nowhere else.
"""
import re

from . import dom

# v2's wording on the left, v1's on the right. Only the listed fields are touched, and only when the whole value matches.
SAME = {
    "guests": {"Guests not announced yet": ["Guests TBA"]},
    "quiet": {"On Peacock now": ["Streaming now"], "Nothing new": ["Nothing new tonight", "Nothing new today", "Nothing new on Bravo tonight"]},   # the quiet Tonight card names Bravo (Afterglow step 7)
    "state": {"Running now": ["● Running now"]},
    "pk": {"Watch on Peacock": ["Peacock · streaming now", "Peacock · already streaming", "On Peacock now"], "Peacock": ["▶ Peacock"]},
    "page": {"Show page": ["All episodes", "All guests"]},   # a row's small pill names the page it opens (Afterglow step 5); the address is compared on its own
}
# A schedule row's source in words (Afterglow step 7, src/render/schedule.js tag()), and the pill word it stands for.
TAGS = {"per TV listings": "Listing", "per press reports": "Reported", "sources disagree": "Unconfirmed",
        "Guests per TV listings": "Guests: Listing", "Guests per press reports": "Guests: Reported", "Guest sources disagree": "Guests: Unconfirmed"}
ET = re.compile(r"\b((?:1[0-2]|[1-9]):[0-5]\d [AP]M) ET\b")
DAY_DATE = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{1,2}\b")


def say(path, value):
    """One fact's value, in the single wording both sides are compared in. Addresses (a path ending in @) are never touched."""
    v = " ".join(str(value).split())
    field = path.rsplit("/", 1)[-1]
    if field.endswith("@"):
        return v
    if v.startswith("✓ "):                       # v2 draws the tick as text; v1 drew it as an icon
        v = v[2:]
    if field == "date" and "/day[" in path:      # a day card's date line: "Wed, Dec 9 · times ET", "Dec 9 · ET", "6:00 AM ET · Dec 9"
        m = DAY_DATE.search(v)
        return (m.group(0) if m else v) + (" · 6:00 AM" if "6:00 AM" in v else "")
    v = ET.sub(r"\1", v)                         # "9:00 PM ET" and "9:00 PM" are the same time: every time on the site is Eastern
    for mine, theirs in SAME.get(field, {}).items():
        if v in theirs:
            v = mine
    if field == "pk":                            # when it lands: "Peacock · Thu 6 AM" (Bravo view) and "Drops Thu 6 AM" (v1's Peacock view)
        v = re.sub(r"^(?:Peacock · |Drops )", "", v)
    if field == "status":                        # v1 put a screen-reader "Source: " in front of an unconfirmed pill
        v = re.sub(r"^Source: ", "", v)
        v = TAGS.get(v, v)                       # a schedule row names its source in words (Afterglow step 7): the same fact as the pill
    if field == "src":                           # v2 names the publisher on a Source link ("Source: Bravo", D-23); v1 said "Source". The address is compared on its own
        v = re.sub(r"^Source: .+$", "Source", v)
    if field == "time":                          # a late-night airing in a show page's list: "Late night · airs Mon 3:00 AM" (Afterglow step 6); v1 said "Late Sun · airs ..."
        v = re.sub(r"^Late [A-Z][a-z]{2} · airs ", "Late night · airs ", v)
    if field == "when":                          # a show page's next-up card (Afterglow step 6): "· Late night · airs" and "· Time TBA"; v1 said "· late night, airs" and "· time TBA"
        v = v.replace("· late night, airs ", "· Late night · airs ").replace("· time TBA", "· Time TBA")
    if field == "aired":                         # v2 says "Airs on Bravo" until the episode has aired; v1 always said "Aired"
        v = re.sub(r"^Airs on Bravo\b", "Aired on Bravo", v)
    return v


# ------------------------------------------------------------------------------------------------------------- v2
def tagged(html, hidden=False):
    """Every tagged fact on a v2 page, in page order. hidden=True also reads what sits under a hidden attribute: a show
    page's next-up cards wait there for their turn, and the browser shows them later in the day (src/ui/show.js)."""
    out = []
    root = html if isinstance(html, dom.Node) else dom.parse(html)

    def visit(node, path, counts):
        for k in node.children():
            if k.tag in dom.UNSEEN or (k.hidden and not hidden):
                continue
            here, kids_counts = path, counts
            kind = k.get("data-facts")
            if kind:
                key = k.get("data-key") or k.get("data-date")
                if not key:
                    counts[kind] = counts.get(kind, 0) + 1
                    key = str(counts[kind])
                here, kids_counts = path + [f"{kind}[{key}]"], {}
            field = k.get("data-fact")
            if field:
                name = field.rstrip("@")
                if not field.endswith("@"):
                    words = k.text_of(skip=lambda n: n.get("data-fact") is not None or n.get("data-facts") is not None)
                    if words:
                        out.append(("/".join(here + [name]), say("/".join(here + [name]), words)))
                if k.tag == "a" and k.get("href"):
                    out.append(("/".join(here + [name + "@"]), k.get("href")))
            visit(k, here, kids_counts)

    visit(root, [], {})
    return out
