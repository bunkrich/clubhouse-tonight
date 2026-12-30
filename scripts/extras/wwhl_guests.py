"""Makes data/extras/editorial/wwhl-guests.json, the WWHL guest archive's past nights, from TVmaze's episode list.

    curl -s "https://api.tvmaze.com/shows/2836/episodes?specials=1" -o list.json
    python3 scripts/extras/wwhl_guests.py list.json

Run by hand, not by the build: the past doesn't change. Every night since the site began (history.json) comes from the site's
own archive instead, which the daily refresh writes from Bravo, so this file stops the day before it.

TVmaze is a list its members keep. It spells one guest several ways ("Nene", "NeNe", "NeNe Leaks") and files specials
under a title. ONE gives each person one name, so their visits add up; it only joins names that are plainly the same person.
NIGHTS holds the entries that can't be read as "guest & guest". A title stays a title: nobody is guessed from it.
TVmaze's data is CC BY-SA 4.0; every page names it.
"""
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data", "extras", "editorial", "wwhl-guests.json")
SHOW = 2836   # Watch What Happens Live on TVmaze

# the name we use: every other way the list writes it
ONE = {
    "NeNe Leakes": ["Nene Leakes", "NeNe Leaks"], "Wendy Williams": ["Wendy WIlliams"], "RuPaul": ["Rupaul"], "Ricki Lake": ["RICKI LAKE"],
    "Patti LaBelle": ["Patti Labelle"], "Alex McCord": ["Alex Mccord"], "Lisa Vanderpump": ["Lisa VanderPump"],
    "Luann de Lesseps": ["Luann Delesseps", "LuAnn de Lesseps", "LuAnn DeLesseps", "Luann De Lesseps", "LuAnn De Lesseps", "LuAnn D'Agostino", "Luann D'Agostino"],
    "Diane von Furstenberg": ["Diane Von Furstenberg", "Diane Von Fürstenberg"], "Jackée Harry": ["Jackee Harry", "Jackee' Harry"],
    "Adriana de Moura": ["Adriana De Moura"], "Sandra Bernhard": ["SANDRA BERNHARD", "Sandra Bernhardt"], "Jerry O'Connell": ["Jerry O'connell"],
    "Wendi McLendon-Covey": ["Wendi Mclendon-Covey"], "Rosie O'Donnell": ["Rosie O'donnell"], "Mary J. Blige": ["Mary J Blige"],
    "Mercedes “MJ” Javid": ['Mercedes "MJ" Javid', "Mercedes \"MJ'' Javid", "Mercedes Javid", "Mercedeh Javid"],
    "Golnesa “GG” Gharachedaghi": ['Golnesa "GG" Gharachedaghi', 'Golnesa "GG" Gharachedgahi', "Golnesa Gharachedaghi"],
    "Soleil Moon Frye": ["Soleil Moon-Frye"], "Jenna Dewan": ["Jenna Dewan-Tatum", "Jenna Dewan Tatum"], "Joanna Garcia Swisher": ["Joanna Garcia-Swisher"],
    "Jenny McCarthy": ["Jenny Mccarthy", "Jenny McCarthy-Wahlberg"], "Jamie-Lynn Sigler": ["Jamie Lynn Sigler"], "Patti LuPone": ["Patti Lupone"],
    "Vivica A. Fox": ["Vivica A Fox"], "Dr. Jackie Walters": ["Dr Jackie Walters", "Dr. Jackie"], "Dr. Simone Whitmore": ["Dr Simone Whitmore", "Simone Whitmore"],
    "Dr. Heavenly Kimes": ["Heavenly Kimes"], "Dr. Contessa Metcalfe": ["Contessa Metcalfe"], "Dr. Wendy Osefo": ["Wendy Osefo"], "Dr. Nicole Martin": ["Nicole Martin"],
    "Dr. Mehmet Oz": ["Dr. Oz"], "Dr. Sanjay Gupta": ["Dr Sanjay Gupta"], "Toya Bush-Harris": ["Toya Bush-harris"], "Luis D. Ortiz": ["Luis D Ortiz"], "T.I.": ["TI", "T.I"],
    "Meghan McCain": ["Meghan Mccain", "Megan McCain"], "Dylan McDermott": ["Dylan Mcdermott"], "La La Anthony": ["Lala Anthony"], "Joel McHale": ["Joel Mchale"],
    "Kandi Burruss": ["Kandi Burruss Tucker", "Kandi Burruss-Tucker", "Kandi Burress"], "Mark-Paul Gosselaar": ["Mark-paul Gosselaar"],
    "Kim Zolciak": ["Kim Zolciak-Biermann", "Kim Zolciak Biermann", "Kim Zolciak-biermann", "Kim Biermann", "Kim Zolsiac-Bierman"],
    "T-Pain": ["T-pain"], "Keegan-Michael Key": ["Keegan Michael Key"], "Olivia Newton-John": ["Olivia Newton-john"], "D'Andra Simmons": ["D'andra Simmons"],
    "S.E. Cupp": ["Se Cupp", "S.e. Cupp", "S. E. Cupp"], "Colin Macy-O'Toole": ["Colin Macy-o'toole", "Colin Macy-O'toole"], "Reba McEntire": ["Reba Mcentire", "Reba"],
    "Priyanka Chopra Jonas": ["Priyanka Chopra-Jonas", "Priyanka Chopra"], "Braunwyn Windham-Burke": ["Braunwyn Windham-burke"], "Leah McSweeney": ["Leah Mcsweeney"],
    "Madison LeCroy": ["Madison Lecroy"], "Paige DeSorbo": ["Paige Desorbo"], "Alexia Nepola": ["Alexia Echavarria", "Alexia Echevarria"],
    "Ana Quincoces": ["Anna Quincoces"], "André Leon Talley": ["Andre Leon Talley"], "Shereé Whitfield": ["Sheree Whitfield"],
    "Candiace Dillard Bassett": ["Candiance Dillard Bassett", "Candiace Dillard"], "Kathie Lee Gifford": ["Katie Lee Gifford"], "Cynthia Bailey": ["Cythnia Bailey"],
    "João Franco": ["Joao Franco"], "Busy Philipps": ["Busy Phillips"], "Capt. Jason Chambers": ["Captain Jason Chambers"],
    "Capt. Lee Rosbach": ["Captain Lee Rosbach", "Captain Lee"], "Capt. Sandy Yawn": ["Captain Sandy Yawn", "Captain Sandy", "Sandy Yawn"],
    "Capt. Glenn Shephard": ["Glenn Shephard"], "Cat Ommanney": ["Cat Ommaney"], "Chloë Grace Moretz": ["Chloe Grace Moretz"], "Coco Austin": ["Coco", "Coco T"],
    "Craig Ferguson": ["Criag Ferguson"], "Jesse Tyler Ferguson": ["Jessie Tyler Ferguson"], "Daniel Radcliffe": ["Daniel Radcliff"], "Patti Stanger": ["Patti Stranger"],
    "Elisabeth Moss": ["Elizabeth Moss"], "George Takei": ["George Tekei"], "Teresa Giudice": ["Teresa Gudice", "Teresa Guidice"], "Gordon Ramsay": ["Gordan Ramsay"],
    "Heather McMahan": ["Heather Mcahan"], "Isaac Mizrahi": ["Issac Mizrahi"], "Jennifer Tilly": ["Jennifer Tilley"], "Jimmy Buffett": ["Jimmy Buffet"],
    "Will Ferrell": ["Will Farrell"], "Kim Fields": ["Kim Field"], "Kristen Wiig": ["Kirsten Wiig"], "Kristin Chenoweth": ["Kristen Chenoweth"],
    "Kyle Cooke": ["Kyle Cook"], "Lea Michele": ["Lea Michelle"], "Zoë Kravitz": ["Zoe Kravitz"], "Zoe Saldaña": ["Zoe Saldana"], "Madison Hildebrand": ["Madison Hilderbrand"],
    "Michael Bublé": ["Michael Buble"], "Michols Peña": ["Michols Pena"], "Mike Shouhed": ["Mike Shouted"], "Niecy Nash": ["Nicey Nash", "Niecey Nash"],
    "Rachael Ray": ["Rachel Ray"], "Tom Colicchio": ["Tom Cholicchio"], "Rebecca Romijn": ["Rebecca Romjin"], "Reneé Rapp": ["Renee Rapp"],
    "Willie Geist": ["Willie Giest"], "Tamra Judge": ["Tamra Barney", "Tamra Judge (Barney)"], "Kelly Bensimon": ["Kelly Killoren-Bensimon"],
    "Camille Grammer": ["Camille Grammer-Meyer"], "Tiffani Thiessen": ["Tiffani Amber Thiessen"], "John Benjamin Hickey": ["John Hickey"],
    "Asa Soltan Rahmati": ["Asa Rahmati"], "Kathy Wakile": ["Kathy Rich Wakile"], "Julie Chen Moonves": ["Julie Chen"], "Brandy": ["Brandy Norwood"],
    "Jax Taylor": ["Jax Taylor (400th episode)"], "Scheana Shay": ["Scheana Marie", "Scheana Marie Shay"], "Khloé Kardashian": ["Khloe Kardashian", "Khloe Kardashian Odom"],
    "Fantasia": ["Fantasia Barrino"], "Porsha Williams": ["Porsha Williams Guobadia", "Porsha Stewart"], "Katie Maloney": ["Katie Maloney-Schwartz"],
    "Tameka “Tiny” Harris": ['Tameka "Tiny" Harris', "Tiny"], "Shannon Storms Beador": ["Shannon Beador"], "Lisa Wu": ["Lisa Wu Hartwell"], "Barney Frank": ["Congressman Barney Frank"],
    "Quad Webb": ["Quad Webb-Lunceford"], "Ashlee Simpson": ["Ashlee Simpson Ross"], "Teddi Mellencamp": ["Teddi Mellencamp-Arroyave"], "Kathryn Dennis": ["Kathryn Calhoun Dennis"],
    "Karamo Brown": ["Karamo"], "Ziwe": ["Ziwe Fumudoh"], "Kaley Cuoco": ["Kaley Cuoco-Sweeting"], "Barbara “Barbie” Pascual": ['Barbara "Barbie" Pascual', "Barbara Pascual"],
    "Mzi “Zee” Dempers": ['Mzi "Zee" Dempers', "Mzi Dempers"], "Meghan King": ["Meghan King Edmonds"], "Izzy Wouters": ['Isabelle "izzy" Wouters'],
    "Erika Jayne": ["Erika Girardi"], "Yolanda Hadid": ["Yolanda Foster"], "Pink": ["P!nk"], "Lauri Peterson": ["Lauri Waring Paterson"],
    "Kelley Johnson": ["Kelly Johnson"], "Aisha Tyler": ["Aisha Taylor"], "Gabby Hernandez Huffman": ["Gabby Hernandez-Huffman"], "Rosie Pierri": ["Rosie Pierre"], "Rosie DiMare": ["Rosie Dimare"], "Angel Massie": ["Angela Massie"],
    # spelling and capitals only
    "Matthew McConaughey": ["Matthew Mcconaughey"], "Elizabeth McGovern": ["Elizabeth Mcgovern"], "Ryan McKeown": ["Ryan Mckeown"], "Parker McCown": ["Parker Mccown"],
    "Hayley de Sola Pinto": ["Hayley De Sola Pinto"], "Oscar de la Hoya": ["Oscar De La Hoya"], "Gretchen Mol": ["Gretchen Mol!"], "Babyface": ["Baby Face"], "Charlie Sheen": ["Charlie Scheen"],
    "Jason Priestley": ["Jason Priestly"], "Alexander Skarsgård": ["Alexander Skarsgard"], "Spike Mendelsohn": ["Spike Mendelson"], "Jesse Bradford": ["Jezsse Bradford"],
    "Kareem Abdul-Jabbar": ["Kareem Abdul Jabbar"], "LeVar Burton": ["Levar Burton"], "Penélope Cruz": ["Penelope Cruz"], "Edie Falco": ["Edith Falco"],
    "Adam DeVine": ["Adam Devine"], "François Arnaud": ["Francois Arnaud"], "Jenna MacGillivray": ["Jenna Macgillivray"], "LaKeith Stanfield": ["Lakeith Stanfield"],
    "Iain MacLean": ["Iain Maclean"], "Douglas Emhoff": ["Second Gentleman Douglas Emhoff"], "Gretchen Whitmer": ["Gov. Gretchen Whitmer"], "Al Sharpton": ["Rev. Al Sharpton"],
    "Robert Garcia": ["Rep. Robert Garcia"], "Tzarina Mace-Ralph": ["Chef Tzarina Mace-Ralph"], "Courtney B. Vance": ["Courtney Vance"], "Candace Cameron Bure": ["Candace Cameron-Bure"],
    "Martyn Lawrence Bullard": ["Martyn Lawrence-Bullard"], "Nicole “Snooki” Polizzi": ['Nicole "Snooki" Polizzi'], "Jenni “JWoww” Farley": ['Jenni "J-Woww" Farley'],
    "Angela “Big Ang” Raiola": ['Angela "Big Ang" Railoa'], "Sean “Diddy” Combs": ['Sean "Diddy" Combs'], "Tionne “T-Boz” Watkins": ['Tionne "T-Boz" Watkins'],
    "Cheryl “Coko” Gamble": ['Cheryl "Coko" Gamble'], "Nicholas “Nick” Arrington": ['Nicholas "Nick" Arrington'], "Caitlyn Jenner": ["Bruce Jenner"],
}
NAME = {v: k for k, vs in ONE.items() for v in vs}

# entries that aren't "guest & guest": the date, then the guests and, for a special, its title. (date, the list's own name) when a date has two
JG = ["Teresa Giudice", "Joe Giudice"]
NIGHTS = {
    "2009-12-17": (["Sarah Jessica Parker"], ""), "2010-02-09": (["Patti Stanger"], "Matchmaking special"), "2010-10-07": (["NeNe Leakes", "Michaele Salahi", "Tareq Salahi"], ""), "2019-10-27": (JG, "One-on-one"), "2020-06-28": (["Patti LaBelle"], "A virtual wedding"),
    "2011-01-23": (["RuPaul", "Miss Lawrence"], ""),
    "2011-04-10": (["Jay Mohr", "Peggy Tanous"], "100th episode"), "2011-07-10": (["Kathy Wakile", "Jay Mohr"], "Jay Mohr hosts"),
    ("2011-07-17", "Melissa & Joe Gorga"): (["Melissa Gorga", "Joe Gorga"], ""), "2011-09-26": (["Tia Mowry", "Tamera Mowry"], ""), "2011-10-09": (["Melissa Gorga", "Joe Gorga"], ""),
    "2011-10-31": (["Chris March", "Gail Simmons", "Phaedra Parks", "Apollo Nida", "Alex McCord", "Simon van Kempen"], "Halloween Spectacular"),
    "2012-01-19": (["Ralph Fiennes"], "Pajama party"), "2012-05-06": (["Joe Gorga", "Melissa Gorga"], ""),
    "2012-10-10": (["Mike “The Situation” Sorrentino", "Pauly D", "Vinny Guadagnino", "Ronnie Ortiz-Magro"], ""), "2013-01-06": (["NeNe Leakes", "Gregg Leakes"], ""),
    "2013-02-27": ([], "Top Chef winner and runner-up"), "2013-07-16": (["Giuliana Rancic", "Bill Rancic"], ""), "2013-09-16": (["Tamra Judge", "Eddie Judge"], ""),
    "2013-09-18": (["Chris Tamburello", "Paula Meronek", "Ruthie Alcaide", "Danny Roberts"], "The Real World All-Stars"), "2013-09-29": (JG, "One-on-one"),
    "2013-11-17": (["Phaedra Parks", "Ben Tankard", "Jewel Tankard"], ""), "2014-02-16": (["Demetria Lucas", "Melyssa Ford", "Geneva Thomas"], "Blood, Sweat & Heels"),
    "2014-08-03": (["Melissa Gorga", "Joe Gorga"], ""), "2014-08-11": (["Heather Dubrow", "Terry Dubrow"], ""), "2014-09-21": (["Melissa Gorga", "Joe Gorga"], ""),
    "2014-10-06": (JG, "One-on-one"), "2014-10-09": (JG, "One-on-one, part 2"), "2014-10-07": (["Kate Chastain", "Amy Johnson", "Kelley Johnson"], "Below Deck"),
    "2014-10-12": (["Amber Marchese", "Jim Marchese"], ""), "2015-10-05": (["Shannon Storms Beador", "David Beador"], "One-on-one"),
    "2016-02-09": (["Teresa Giudice"], "One-on-one"), ("2016-02-10", "WWHL One on One with Teresa Giudice: Part 2"): (["Teresa Giudice"], "One-on-one, part 2"),
    "2016-12-14": (["Kim Zolciak", "Kroy Biermann"], ""), "2017-03-16": (["Stanley Tucci", "Susan Sarandon"], ""), "2017-09-06": (["Luann de Lesseps"], "One-on-one"),
    "2018-04-11": (["Dorinda Medley"], "The Night of 31 Doorbells"), "2018-12-23": ([], "O Come OG Faithful, part 2"),
    "2019-02-04": (["James Kennedy", "Raquel Leviss", "Billie Lee"], "Vanderpump Rules"), "2020-01-07": (["Brittany Cartwright", "Jax Taylor"], "Vanderpump Rules"),
    "2020-04-13": (["Capt. Glenn Shephard", "Ciara Duggan", "Paget Berry"], "Below Deck Sailing Yacht"), "2020-06-08": (["Porsha Williams", "W. Kamau Bell"], "Part 1"),
    "2020-06-09": (["Porsha Williams", "W. Kamau Bell"], "Part 2"), "2021-01-19": (["Evan Ross Katz", "Sasha Morfaw", "Samantha Bush", "Danny Pellegrino"], "Bravo Experts"),
    "2020-05-12": (["Ariana Madix", "Tom Sandoval", "James Kennedy", "Raquel Leviss"], "Vanderpump Rules"), "2021-07-01": (["Gail Simmons", "Padma Lakshmi", "Tom Colicchio"], "Top Chef"),
    "2021-10-12": (["Scheana Shay", "Shangela"], ""), "2022-05-08": (["Kandi Burruss"], "Kandi & The Gang"),
    "2023-07-17": ([], "Below Deck Sailing Yacht S4 reunion, part 1"), "2023-07-18": ([], "Below Deck Sailing Yacht S4 reunion, part 2"),
    # The list has someone else for these nights. Bravo's own WWHL podcast was compared on Dec 30, 2026 (its last 200 episodes), and each
    # difference settled by Peacock's episode page and Bravo's clips from the night. Apr 28, 2026: the podcast's title says Kaitlan Collins,
    # Bravo's clips show Lindsay Hubbard; May 20, 2026: Tom Schwartz stood in for Danny Booko
    "2026-01-25": (["Stacey Rusch", "Dr. Heavenly Kimes"], ""), "2026-04-28": (["Lindsay Hubbard", "Bailey Taylor"], ""), "2026-05-20": (["Tom Schwartz", "Luke Broderick"], ""),
    "2026-04-02": (["Alicia Carmody", "Rosie DiMare", "Ashley Iaconetti", "Liz McGraw", "Rulla Nehme Pontarelli", "Kelsey Swanson", "Jo-Ellen Tiberi"], "The Real Housewives of Rhode Island"),
    "2024-12-01": (["Mia Thornton", "Dr. Wendy Osefo", "Toya Bush-Harris", "Dr. Simone Whitmore"], "Doctors & Wives"),
}
# a title, not a guest: a cast, a group night, a special, a clip show (a band is a guest and keeps its name)
TITLE = re.compile(r"reunion|special|housewives|househusbands|housekids|bravocon|bravo fan fest|million dollar listing|anniversary|part(y|ies)\b|awards|bravos\b|best of|outrageous|clip show|"
                   r"doorbells|faithful|friendsgiving|spectacular|holiday|legends ball|blasts|plead the fifth|\bcast\b|\bladies\b|\bmen of\b|\bwomen of\b|\bgirls\b|finale|finalists|yachties|thrills|snowflakes|"
                   r"guys & gals|reading room|days of our wives|golden robes|podcast superstars|queer eye|summer house|southern charm|family karma|vanderpump rules|jersey shore|"
                   r"top 10|birthday|la week|virtual wedding|bienvenidos|good times|downton|schitt|handmaid|horror story|kardashian sisters|people's couch|in the city", re.I)
# a title in the list's own words, put the way the site writes one
TIDY = [(r"\bRhony\b", "RHONY"), (r"\bNyc Ya\b", "NYC Ya"), (r"\bBravocon\b", "BravoCon"), (r"(?<=[A-Za-z0-9] )(Of|At|The|From|With|In|A)\b(?! Housewives\"|$)", lambda m: m.group(0).lower()), (r" - ", ": "), (r'"', ""),
        (r"\bLA$", "Los Angeles"), (r": NY$", ": New York"), (r"Reunion Part (\d)", r"reunion, part \1"), (r"Reunion$", "reunion"), (r"Vol (\d)", r"Vol. \1"), (r"!$", "")]
ADD = [["2026-05-19", ["Lindsay Hubbard", "Kyle Cooke"], ""]]   # a night TVmaze's list leaves out, from Bravo's episode page and its WWHL podcast
SKIP = {641138, 2714484}   # listed twice: Kim Richards, Mar 8, 2016; Winter House reunion, Dec 19, 2023
DATES = {252034: "2015-04-27"}   # listed as 2014, between Apr 26 and Apr 28, 2015: a date the list has wrong, by TVmaze's episode number


def split(name):
    name = re.sub(r"\s*\*?\s*\(?virtual\)?\s*$", "", name, flags=re.I)
    out = []
    for p in re.split(r"\s*[;,]\s*(?:and\s+|&\s*)?|\s+&\s+|\s+and\s+", name, flags=re.I):
        p = p.strip()
        if p:
            out.append(NAME.get(p, p.replace("’", "'")))
    return out


def night(e):
    """[date, [guests], title or ""] for one entry of the list."""
    d, n = DATES.get(e["id"], e["airdate"]), " ".join(e["name"].split())
    if (d, n) in NIGHTS or d in NIGHTS:
        g, t = NIGHTS.get((d, n)) or NIGHTS[d]
        return [d, list(g), t]
    if TITLE.search(n):
        t = re.sub(r"\s*\(Clip Show\)$", "", n).rstrip(".")
        for a, b in TIDY:
            t = re.sub(a, b, t)
        return [d, [], t[0].upper() + t[1:]]
    return [d, split(n), ""]


def make(entries, before):
    out = [night(e) for e in entries if e["id"] not in SKIP and DATES.get(e["id"], e["airdate"]) < before]
    return sorted(out + ADD, key=lambda x: x[0])


def main():
    entries = json.load(open(sys.argv[1], encoding="utf-8"))
    first = min(json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))["wwhl"])
    rows = make(entries, first)
    head = {"about": "Past WWHL nights and who was on, from TVmaze's episode list (CC BY-SA 4.0). Made by scripts/extras/wwhl_guests.py; nights since history.json began come from there.",
            "source": "https://www.tvmaze.com/shows/%d/watch-what-happens-live" % SHOW, "read": datetime.date.today().isoformat(), "before": first}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "nights": [\n' + ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in rows) + "\n ]\n}\n")
    print(f"{len(rows)} nights before {first}")


if __name__ == "__main__":
    main()
