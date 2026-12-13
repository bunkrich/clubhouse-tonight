/* ===== DATA: edit this block each day =====
   SOURCE PRIORITY (accuracy): 1) Bravo: bravotv.com/schedule (today's episodes, titles, synopses, "Network Premiere" = new),
   Daily Dish schedule/premiere posts, official Bravo social; 2) Peacock episode pages (after air); 3) TV listings
   (whenitsout, TV Weekly) for future titles = status "li"; 4) press/fan reports (EntertainmentNow, Bravo and Cocktails) = "rep".
   SETTLE THE PAST (Dec 3, 2026): once a date has passed, "li"/"rep" is no longer true. By the 2nd morning after any
   episode, WWHL night/guests, off week or event, re-check it on Peacock or Bravo and set "ok" (it happened), "chk" (sources
   still disagree) or remove it / add to SKIPS (it never aired). check.js fails the build otherwise. Archived rows that data.js
   no longer holds are settled in history.json (editing a status there to settle it is allowed).
   Two sources that disagree = "chk" until Bravo settles it. Synopses: short paraphrase in our own words, never copied.
   READING BRAVO (found Dec 1, 2026): bravotv.com/schedule, /schedule/watch-what-happens-live and each show's Bravo schedule page
   only have TODAY's rows in their HTML; the date tabs are JavaScript (href "#"), so WebFetch can't open future dates. That is a
   known limit, not an unreadable source: confirm today/tonight there, and use Daily Dish, Peacock season pages, TVmaze, TV Guide
   and whenitsout for later nights ("li" until Bravo confirms). To get bravotv.com/schedule as a search result, search
   "Bravo TV schedule today what's on Bravo tonight listings bravotv.com/schedule". Peacock links: search "peacocktv.com <show>
   season <N>", fetch that season page and copy each episode link exactly as it appears. Times are written "8:00 PM". */
const UPDATED = "2026-12-12";
const TBA_CHECK = {date:"2026-12-12", sources:["Bravo schedule (prefetch grid read 2026-12-12 11:14 UTC)","TVmaze Bravo listing (prefetch)","Interbridge lineups (updated 12/11)","Interbridge lineups by date","Peacock WWHL season 23","TV Buzz Daily (search)","LateNighter (search)"], note:"Every episode in the next 7 nights has an airtime. WWHL Dec 15-17 guests added (TVmaze + Interbridge agree); Dec 13-14 re-confirmed. Dec 20-21 guests not listed anywhere yet. TV Buzz Daily and LateNighter not returned by search."}; /* when TBA items were last searched for; check.js requires today's date while anything in the next few nights is still TBA */
const LISTED_THROUGH = "2026-12-25";
const SKIPS = [["2026-12-24","Southern Charm","Christmas Eve: Bravo's grid has holiday movies all evening, no new episode"]]; /* ["YYYY-MM-DD","Show","why"]: a night Bravo really skips a show that has a weekly GRID slot (holiday, special). check.js fails on a missing weekly episode otherwise. */ /* last date episode listings are filled in */
const SHOWS = { /* code, colour pair [bright, deep] taken from each show's current Bravo key art/logo, icon, Peacock page */
  "WWHL":["WWHL","#22d3f0","#c40e26","mic","https://www.peacocktv.com/watch-online/tv/watch-what-happens-live-with-andy-cohen/8809822949267363112"],
  "Still Flipping Out":["SFO","#a78bfa","#6d28d9","tv","https://www.peacocktv.com/watch-online/tv/still-flipping-out/7620720323445966112"],
  "RHUGT: Roaring 20th":["UGT","#f5c46b","#8a5a12","crown","https://www.peacocktv.com/watch-online/tv/the-real-housewives-ultimate-girls-trip/7959978440999457112/seasons/5"],
  "Next Gen NYC":["NGN","#60a5fa","#1d4ed8","tv","https://www.peacocktv.com/watch-online/tv/next-gen-nyc/4677501932570333112"],
  "RHORI":["RI","#5fe3d3","#1f6aa5","crown","https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-rhode-island/8574798914766255112/seasons/1"],
  "Ladies of London: The New Reign":["LOL","#c48bff","#5b21b6","crown","https://www.peacocktv.com/watch-online/tv/ladies-of-london/5120482410719617112"],
  "Southern Hospitality":["SH","#34d399","#047857","glass","https://www.peacocktv.com/watch-online/tv/southern-hospitality/6614170128718896112"],
  "Below Deck Down Under":["BDU","#3fd4ff","#0b5c9e","anchor","https://www.peacocktv.com/watch-online/tv/below-deck-down-under/7603676207447885112/seasons/4"],
  "The Valley: Persian Style":["VPS","#fb923c","#c2410c","tv","https://www.peacocktv.com/watch-online/tv/the-valley-persian-style/8097961647034034112"],
  "RHOSLC":["SLC","#5ab0ff","#1f31a8","crown","https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-salt-lake-city/8062314053813296112/seasons/7"],
  "RHONY":["NY","#ff2d55","#a3001f","crown","https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-new-york-city/8023583101930400112/seasons/16"],
  "RHOP":["POT","#ff8ccc","#c2307a","crown","https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-potomac/8038056425113847112/seasons/11"],
  "RHONJ":["NJ","#ffa451","#6d2fb0","crown","https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-new-jersey/6825525389042832112"],
  "Below Deck":["BD","#ffc53d","#1e3a8a","anchor","https://www.peacocktv.com/watch-online/tv/below-deck/7650158968969233112/seasons/13"],
  "Southern Charm":["SC","#b4e06c","#3d6b1d","glass","https://www.peacocktv.com/watch-online/tv/southern-charm/8058982241606202112/seasons/12"],
  "Vanderpump Rules: Lisa Las Vegas":["LV","#fbbf24","#b45309","star",""],
  "Small Town Trouble: Texas":["STT","#ff7a3d","#8c2a12","star","https://www.peacocktv.com/watch-online/tv/small-town-trouble-texas/4841643441022334112/seasons/1"],
  "Married at First Sight":["MAF","#ff6b8b","#a10f40","star","https://www.peacocktv.com/watch-online/tv/married-at-first-sight/6006834051739908112/seasons/20"],
  "Wife Swap: RH Edition":["WS","#ffe14a","#ff8a00","house","https://www.peacocktv.com/watch-online/tv/wife-swap-the-real-housewives-edition/6519457940197890112"]
};
const FULL = { /* official full show names, used on the page for search. Every show used anywhere needs one (check.js enforces it). */
  "RHOSLC":"The Real Housewives of Salt Lake City",
  "RHONY":"The Real Housewives of New York City",
  "RHOP":"The Real Housewives of Potomac",
  "RHONJ":"The Real Housewives of New Jersey",
  "RHOBH":"The Real Housewives of Beverly Hills",
  "RHOA":"The Real Housewives of Atlanta",
  "RHORI":"The Real Housewives of Rhode Island",
  "RHUGT: Roaring 20th":"The Real Housewives Ultimate Girls Trip: Roaring 20th",
  "Wife Swap: RH Edition":"Wife Swap: The Real Housewives Edition",
  "WWHL":"Watch What Happens Live with Andy Cohen",
  "Married at First Sight":"Married at First Sight",
  "Below Deck":"Below Deck",
  "Below Deck Down Under":"Below Deck Down Under",
  "Southern Charm":"Southern Charm",
  "Southern Hospitality":"Southern Hospitality",
  "Small Town Trouble: Texas":"Small Town Trouble: Texas",
  "Still Flipping Out":"Still Flipping Out",
  "Next Gen NYC":"Next Gen NYC",
  "Ladies of London: The New Reign":"Ladies of London: The New Reign",
  "The Valley: Persian Style":"The Valley: Persian Style",
  "Vanderpump Rules: Lisa Las Vegas":"Vanderpump Rules: Lisa Las Vegas"
};
const TRAILERS = { /* show -> official trailer page */
  "RHONY":"https://www.bravotv.com/the-daily-dish/rhony-season-16-midseason-trailer-hailey-glassman-cries-lindsay-hubbard-cameo",
  "RHOSLC":"https://www.bravotv.com/the-daily-dish/rhoslc-season-7-trailer-teases-whitney-angie-bronwyn-splits",
  "RHOP":"https://www.bravotv.com/the-daily-dish/rhop-season-11-everything-to-know",
  "Southern Charm":"https://www.bravotv.com/the-daily-dish/southern-charm-season-12-everything-to-know",
  "Small Town Trouble: Texas":"https://www.peacocktv.com/watch-online/tv/small-town-trouble-texas/4841643441022334112",
  "Wife Swap: RH Edition":"https://www.bravotv.com/the-daily-dish/wife-swap-real-housewives-edition-season-2-everything-to-know"
};
const REUNIONS = [ /* show, title, status text, st, source URL */
  ["RHONY","RHONY Season 16 reunion","Taped in November; air date and number of parts not announced","rep","https://entertainmentnow.com/real-housewives/rhony-season-16-reunion-hot-seat-2/"],
  ["RHOSLC","RHOSLC Season 7 reunion","Taped Dec 3 in NYC; air date and number of parts not announced","chk","https://www.bravotv.com/the-daily-dish/rhoslc-season-7-reunion-everything-to-know"],
  ["RHOP","RHOP Season 11 reunion","Nothing announced yet","chk",""]
];
const PEACOCK_DROP = "06:00"; /* new episodes land on Peacock the next morning */
const WWHL = { /* Watch What Happens Live. Bravo moves its airtime night to night, sometimes past midnight, so there is NO default time:
   the page only shows nights listed in "airings". */
  peacock:"https://www.peacocktv.com/watch-online/tv/watch-what-happens-live-with-andy-cohen/8809822949267363112",
  off:[["2026-11-22","2026-11-28","Off for Thanksgiving week \u00b7 Peacock goes from E191 (Nov 19) to E192 (Nov 29)","ok"]],
  airings:{ /* viewing night "YYYY-MM-DD" -> [episode no., actual Bravo airtime "YYYY-MM-DD HH:MM" ET (can be after midnight, i.e. the next date), st, runtime minutes (optional; default 30)].
     Copy each airtime from bravotv.com/schedule/watch-what-happens-live (rows marked NETWORK PREMIERE). Peacock: next morning, 6 AM. */
    "2026-12-02":[195,"2026-12-02 22:00","ok"],"2026-12-03":[196,"2026-12-04 03:30","ok"],"2026-12-06":[197,"2026-12-07 03:31","ok",29],
    "2026-12-07":[198,"2026-12-08 03:30","ok"],"2026-12-08":[199,"2026-12-09 03:30","ok"],"2026-12-09":[200,"2026-12-10 03:00","ok"],
    "2026-12-10":[201,"2026-12-10 21:00","ok"],"2026-12-13":[202,"2026-12-14 03:00","ok"],
    "2026-12-14":[203,"2026-12-14 21:00","ok"],"2026-12-15":[204,"2026-12-16 03:30","ok"],"2026-12-16":[205,"2026-12-16 22:15","ok"],
    "2026-12-17":[206,"2026-12-17 21:00","ok"],"2026-12-20":[207,"2026-12-20 21:00","ok"],"2026-12-21":[208,"2026-12-21 21:00","ok"]
  },
  guests:{ /* viewing night "YYYY-MM-DD":["Guest & Guest","st"]. Guests are confirmed separately from airtimes. */
    "2026-12-02":["Idris Elba & Natalie Portman","ok"],
    "2026-12-03":["Gail Simmons & Austen Kroll","ok"],
    "2026-12-06":["Hannah John-Kamen & Robyn Dixon","ok"],"2026-12-07":["Moe Vilomar & Capt. Kerry Titheradge","ok"],
    "2026-12-08":["Jessel Taank & Devyn Simone","ok"],"2026-12-09":["Gabby Hernandez Huffman & Whitney Rose","chk"],
    "2026-12-10":["Cameron Diaz & Ezra Frech","chk"],
    "2026-12-13":["CJ Perry & Sherri Shepherd","li"],"2026-12-14":["Julianne Moore & Jesse Eisenberg","li"],
    "2026-12-15":["Matt Rogers & Carole Radziwill","li"],"2026-12-16":["Ashe & Heather Gay","li"],"2026-12-17":["Carla Gugino & Regina King","li"]
  }
};
const HISTORY = [ /* past premieres, newest first: date, show, season, night/time, source */
  ["2026-11-18","Small Town Trouble: Texas","S1 series premiere","Wed 9:00 PM \u00b7 two hours"],
  ["2026-11-12","Southern Charm","S12","Thu 9:00 PM"],
  ["2026-10-20","Vanderpump Rules: Lisa Las Vegas","Limited series (3 episodes)","Tue 9:00 PM \u00b7 finale Wed"],
  ["2026-10-12","Below Deck","S13","Mon 8:00 PM"],
  ["2026-10-11","RHOP","S11","Sun 8:00 PM"],
  ["2026-09-28","Still Flipping Out","S1 series premiere","Mon 9:00 PM"],
  ["2026-09-16","RHOSLC","S7","Wed 8:00 PM"],
  ["2026-09-08","RHONY","S16","Tue 8:00 PM"],
  ["2026-08-09","RHUGT: Roaring 20th","Ultimate Girls Trip","Sun 8:00 PM"],
  ["2026-06-24","Next Gen NYC","S2","Wed"],
  ["2026-04-02","RHORI","S1 series premiere","Thu, then Sun 9:00 PM"],
  ["2026-03-05","Ladies of London: The New Reign","Series premiere","Thu 9:00 PM \u00b7 two hours"],
  ["2026-03-04","Southern Hospitality","S4","Wed"],
  ["2026-02-02","Below Deck Down Under","S4","Mon 8:00 PM"],
  ["2026-01-08","The Valley: Persian Style","S1 series premiere","Thu 9:00 PM"]
];
const EPISODES = [ /* date, time, show, "S E · title · note", status, synopsis (optional), Peacock: early drop date, or "streaming" if already on Peacock before the Bravo airing, or null (= next day 6 AM), Peacock episode URL (optional), runtime in minutes from Bravo's grid (optional; default 60) */
  ["2026-12-02","20:00","RHOSLC","S7 E12 \u00b7 Lei Down the Law","ok","Day two in Maui puts Heather's behavior under the microscope, Angie confides in Mary about her marriage, Bronwyn, Angie and Whitney land in hot water, and Quai stands her ground.",null,"https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-salt-lake-city/8062314053813296112/seasons/7/episodes/lei-down-the-law-episode-12/0eee525e-c349-3d39-a27a-aec6061c169d"],
  ["2026-12-02","21:00","Small Town Trouble: Texas","S1 E3 \u00b7 All Hail the Corn Queen","ok","Aaryn and Gabby grow closer, leaving Annari to sort out her feelings; Alli reveals her pageant-queen past, and tension between Hailey and Gabby threatens a Fourth of July party.",null,"https://www.peacocktv.com/watch-online/tv/small-town-trouble-texas/4841643441022334112/seasons/1/episodes/all-hail-the-corn-queen-episode-3/1ba12478-1550-3317-920d-ebe6717f73d8"],
  ["2026-12-03","20:00","Southern Charm","S12 E4 \u00b7 A Historic Divide","ok","Whitner hosts a dinner party hoping to win Allie back, while Austen and Shep sit down to talk through their brunch blowup.",null,"https://www.peacocktv.com/watch-online/tv/southern-charm/8058982241606202112/seasons/12/episodes/a-historic-divide-episode-4/1b8fad3a-6696-3865-88ac-e761f85ef3cc",90],
  ["2026-12-06","20:00","RHOP","S11 E9 \u00b7 Sorori-Tea! Fun","ok","Karen and Gizelle tell clashing stories about Wendy's surprise birthday party, Stacey keeps sidestepping questions about her past, and a surprise guest crashes the celebration for Gizelle's daughters.",null,"",90],
  ["2026-12-07","20:00","Below Deck","S13 E9 \u00b7 Smoke and Mirrors","ok","A crew member gets too friendly with the charter guests, spilling secrets and slacking off; Rainbeau and Rosa both lean on Fraser, and two crew couples head out on dates.",null,"https://www.peacocktv.com/watch-online/tv/below-deck/7650158968969233112/seasons/13/episodes/smoke-and-mirrors-episode-9/633d979c-3f06-3ea8-a8dc-4faa826d0ffc",90],
  ["2026-12-08","20:00","RHONY","S16 E13 \u00b7 Good Vibes Only","ok","At Sai's rooftop party Hailey has it out with Daisy, Erika accuses Daisy of talking behind her back, and Carole is uneasy about Hailey's Martha's Vineyard trip.",null,"https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-new-york-city/8023583101930400112/seasons/16/episodes/good-vibes-only-episode-13/2b4d01cd-29fc-3dcc-9b1c-734d7ef4b07b",90],
  ["2026-12-09","20:00","RHOSLC","S7 E13 \u00b7 Hostess With the Roastest","ok","Heather struggles to keep pace in Maui, Whitney shares a decision about her separation, Bronwyn tries to patch things up with Mary, and Angie's roast torches one friendship."],
  ["2026-12-09","21:00","Small Town Trouble: Texas","S1 E4 \u00b7 The Forbidden Apple","ok","A reset trip to Fredericksburg doesn't spare Annari blame for the July 4 party, Alli weighs leaving her career, Gabby looks outside her marriage, and Hailey learns the truth about Aaryn and Josh.",null,"https://www.peacocktv.com/watch-online/tv/small-town-trouble-texas/4841643441022334112/seasons/1/episodes/the-forbidden-apple-episode-4/acd85862-c7a5-3cc0-8f77-8ea118d57815",90],
  ["2026-12-10","20:00","Southern Charm","S12 E5 \u00b7 Ready, Aim, Blame","ok","The guys spend a weekend at Shep's family farm, where Austen and Craig's renewed friendship turns heads, and Salley clears the air with Venita and Molly on a girls' night.",null,"https://www.peacocktv.com/watch-online/tv/southern-charm/8058982241606202112/seasons/12/episodes/ready-aim-blame-episode-5/73df0a38-aee0-34ca-82e3-635ee795534f"],
  ["2026-12-13","20:00","RHOP","S11 E10 \u00b7 Proud Mother","ok","Karen finally faces Wendy's mom at Gizelle's Sorori-tea, the group celebrates DC Pride, and Tia tells her mother what's been bothering her about their relationship.",null,"",90],
  ["2026-12-14","20:00","Below Deck","S13 E10 \u00b7 Nauti Boys","ok","Captain Kerry weighs what to do after learning secrets were leaked, Rainbeau feels left out on the crew's day off, and Alex upsets Jessenia."],
  ["2026-12-15","20:00","RHONY","S16 E14 \u00b7 The Princess And The Private Plane","ok","Hailey's Martha's Vineyard bonding trip starts badly when Daisy flies herself, Erin and Carole there privately; Erika apologizes to Daisy but isn't happy with the apology she gets back, and Carole returns to the island for the first time since losing her husband.",null,"",90],
  ["2026-12-16","20:00","RHOSLC","S7 E14 \u00b7 Roast Redux","ok","On the last day in Maui the group splits up and rehashes the roast, news about someone's marriage surfaces, and a rebuttal at the luau reopens old wounds."],
  ["2026-12-16","21:00","Small Town Trouble: Texas","S1 E5 \u00b7 Stand By Your Woman","ok","A heated dinner in Fredericksburg turns Aaryn against Annari until their relationship takes a surprise turn, Hailey and Gabby start doubting their friendship with Aaryn, and Alli's housewarming sets up another clash.",null,"",75],
  ["2026-12-17","20:00","Southern Charm","S12 E6 \u00b7 Draggin' a Wagon","ok","Craig and Austen question Shep's intentions on the guys' trip, and Rodrigo's Cinco de Mayo party sparks an unexpected new romance."],
  ["2026-12-20","20:00","RHOP","S11 E11 \u00b7 Glitch, Please","ok","Tia invites the group to London and everyone wonders who will actually go, Courtney and Alexis vent after their double date with the Rusches, and Ashley has a hard talk with her boyfriend, Josh."],
  ["2026-12-21","20:00","Below Deck","S13 E11 \u00b7 New Sheriff On Deck","ok","Captain Kerry keeps an eye on Chef Moe as the galley heats up, a heartbroken stew stirs tension on the interior, and a leadership shake-up causes trouble from day one."],
  ["2026-12-22","20:00","RHONY","S16 E15","ok","",null,"",75],
  ["2026-12-23","20:00","RHOSLC","S7 E15 \u00b7 Your Energy Is Tragic, Tragic","ok","Lisa debuts her new song at Premiere with a selective guest list, Whitney and Justin talk about their future, Bronwyn opens up about her relationship, and Meredith and Seth try to end a year-long feud.",null,"",75],
  ["2026-12-23","21:15","Small Town Trouble: Texas","S1 E6\u20137 \u00b7 Cowgirls Don\u2019t Cry / Witchful Thinking","ok","In two back-to-back episodes, Aaryn takes Annari to the family ranch she has long avoided, Alli makes a big career move, a ghost hunt stirs up tension, and an unexpected guest at the Watermelon Thump rattles Gabby.",null,"",135],
  ["2026-12-30","21:00","Wife Swap: RH Edition","S2 E1\u20132 \u00b7 Nine Kids and a Baby Gorgeous / Mommy Cheerest","rep","Lisa Barlow and Angela Oakley swap lives in the two-episode premiere."],
  ["2027-01-06","21:00","Wife Swap: RH Edition","S2 E3 \u00b7 There's No Crying in Trapeze!","rep","Featuring Gina Kirschenheiter."],
  ["2027-01-13","21:00","Wife Swap: RH Edition","S2 E4 \u00b7 Everything's Running Smoothie","rep","Featuring Stephanie Hollman."],
  ["2027-01-19","","RHONJ","S15 premiere \u00b7 time not announced","rep",""],
  ["2027-01-20","21:00","Wife Swap: RH Edition","S2 E5 \u00b7 Ranch Realness","rep","Featuring Phaedra Parks."],
  ["2027-01-27","21:00","Wife Swap: RH Edition","S2 E6 \u00b7 9021-Oh No \u00b7 finale","rep","Featuring Crystal Kung-Minkoff."]
];
const PREMIERES = [
  {date:"2026-12-30",time:"21:00",show:"Wife Swap: RH Edition",title:"Wife Swap: The Real Housewives Edition S2",when:"9:00 PM · two-episode premiere, then Wednesdays",st:"rep",
   eps:[["Dec 30","Lisa Barlow and Angela Oakley"],["Jan 6","Gina Kirschenheiter"],["Jan 13","Stephanie Hollman"],["Jan 20","Phaedra Parks"],["Jan 27","Crystal Kung-Minkoff · finale"]]},
  {date:"2027-01-19",time:"",show:"RHONJ",title:"The Real Housewives of New Jersey S15",when:"Time not announced yet",st:"rep",
   eps:[["Cast","Teresa, Melissa and Dolores, plus five new Housewives"]]}
];
const EVENTS = [ /* ISO date or text, name, detail, st, source URL */
  ["2026-12-14","Watch Party by Bravo, NYC","VERSA NYC \u00b7 advance screening of a new RHOSLC S7 episode, surprise Bravolebs and games. Tickets through Bravo.","ok","https://www.bravotv.com/the-daily-dish/rhoslc-season-7-episode-watch-party-date-location-tickets-details"],
  ["2027-10-22","BravoCon 2027","Fri Oct 22 \u2013 Sun Oct 24, 2027 \u00b7 Caesars Forum, Las Vegas \u00b7 tickets not on sale yet; hotel booking open","ok","https://www.bravotv.com/the-daily-dish/bravocon-2027-everything-to-know"]
];
const AFTERSHOWS = [ /* on:true + time = shown in Next 7 nights on every night that show has a new episode; pk:true = also lands on Peacock the next morning at 6 AM (Bravo says so).
   url = Bravo's where-to-watch page; pkurl (optional) = the After Show's own Peacock page, only once found on Peacock (feeds leave the Peacock link blank without it) */
  {show:"RHONY",title:"RHONY After Show S16",on:true,time:"21:00",pk:true,url:"https://www.bravotv.com/the-daily-dish/how-to-watch-rhony-after-show-season-16",pkurl:"https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-nyc-after-show-podcast/8290726174266591112",when:"Tuesdays, 9:00 PM",where:"BravoTV.com + YouTube; Peacock Wed 6:00 AM",next:"Dec 15, after RHONY E14",note:"Cast trios and solo sit-downs breaking down each episode. Started after Episode 5.",st:"ok"},
  {show:"Southern Charm",title:"Southern Charm After Show S12",on:false,when:"Not announced",where:"Last season: BravoTV.com + YouTube, Wed 10:00 PM",next:"Watch for a mid-season launch",note:"Season 11's After Show started mid-season (Jan. 7), so Season 12's may follow the same pattern.",st:"rep"},
  {show:"RHOSLC",title:"RHOSLC After Show S7",on:false,when:"No Season 7 After Show announced",where:"Past seasons: BravoTV.com + YouTube",next:"—",note:"Bravo hasn't listed one for this season.",st:"chk"}
];
const GRID = [
  ["Sun",[["20:00","RHOP","S11",""]]],
  ["Mon",[["20:00","Below Deck","S13",""]]],
  ["Tue",[["20:00","RHONY","S16","RHONJ premieres Jan 19 \u00b7 time TBA"],["21:00","RHONY","After Show","Online only"]]],
  ["Wed",[["20:00","RHOSLC","S7",""],["21:00","Small Town Trouble: Texas","S1","Wife Swap S2 from Dec 30"]]],
  ["Thu",[["20:00","Southern Charm","S12",""]]],
  ["Fri",[]],
  ["Sat",[]]
];
const CHANGES = [ /* logged, change (may use <b>), status, source URL */
  ["Dec 11","<b>Southern Charm</b> has no new episode on Thu Dec 24: Bravo\u2019s grid shows holiday movies all Christmas Eve","ok","https://www.bravotv.com/schedule"],
  ["Dec 10","<b>RHONY</b> Ep. 15 (75 min) set for Tue Dec 22 at 8:00 PM; <b>RHOSLC</b> Ep. 15 \u201cYour Energy Is Tragic, Tragic\u201d Wed Dec 23 at 8:00 PM, then <b>Small Town Trouble</b> Eps. 6\u20137 back to back from 9:15 PM (Bravo\u2019s grid)","ok","https://www.bravotv.com/schedule"],
  ["Dec 7","<b>RHOP</b> Ep. 11 \u201cGlitch, Please\u201d set for Sun Dec 20 at 8:00 PM, with a new <b>WWHL</b> at 9:00 PM that night (Bravo\u2019s grid)","ok","https://www.bravotv.com/schedule"],
  ["Dec 5","<b>WWHL</b> Dec 14\u201317 airtimes on Bravo\u2019s grid: Mon 9:00 PM, Tue night 3:30 AM, Wed 10:15 PM, Thu 9:00 PM","ok","https://www.bravotv.com/schedule"],
  ["Dec 5","<b>Southern Charm</b> Ep. 6 set for Thu Dec 17 at 8:00 PM; <b>Small Town Trouble</b> Ep. 5 runs 75 minutes on Dec 16","ok","https://www.bravotv.com/schedule"],
  ["Dec 5","<b>BravoCon 2027</b> dates set: Oct 22\u201324, 2027 at Caesars Forum, Las Vegas","ok","https://www.bravotv.com/the-daily-dish/bravocon-2027-everything-to-know"],
  ["Nov 30","<b>Southern Charm</b> Ep. 5 \u201cReady, Aim, Blame\u201d confirmed for Thu Dec 10 at 8:00 PM on Bravo's grid","ok","https://www.bravotv.com/schedule"],
  ["Nov 28","<b>Southern Charm</b> Ep. 5 \u201cReady, Aim, Blame\u201d listed for Thu Dec 10; airtime not confirmed yet","li","https://epguides.com/SouthernCharm/"],
  ["Nov 26","<b>WWHL</b> returns Sun Nov 29. Bravo's airtimes move night to night: Mon 9:00 PM, Wed 10:00 PM, other nights after midnight","ok","https://www.bravotv.com/schedule/watch-what-happens-live"],
  ["Nov 26","<b>Southern Charm</b> stays at 8:00 PM on Dec 3 (Bravo listing), not back to 9:00 PM","ok","https://www.bravotv.com/schedule"],
  ["Nov 25","<b>Southern Charm</b> Ep. 3 moves an hour early to 8:00 PM on Thanksgiving","ok","https://www.bravotv.com/schedule"],
  ["Nov 25","<b>RHONY</b> skipped Nov 24 for Thanksgiving week; returns Dec 1 with Ep. 12 and its After Show","ok","https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-new-york-city/8023583101930400112/seasons/16/episodes/echoes-of-the-past-episode-12/2bb9f0cd-eb45-3071-bbe6-40e66f762271"],
  ["Nov 25","<b>WWHL</b> off for Thanksgiving week (Nov 22\u201328); last new episode listed Nov 19","ok","https://www.peacocktv.com/watch-online/tv/watch-what-happens-live-with-andy-cohen/8809822949267363112"],
  ["Nov 20","<b>Wife Swap S2</b> takes Wed 9:00 PM from Dec 30, Small Town Trouble's slot. STT's end date isn't announced","ok","https://www.bravotv.com/the-daily-dish/wife-swap-real-housewives-edition-season-2-everything-to-know"],
  ["Nov","<b>Still Flipping Out</b> S1 ended; Mon 9:00 PM is open","li","https://whenitsout.com/tv/channel/bravo/"]
];
const RADAR = [ /* item, detail, status, source URL, last verified (YYYY-MM-DD). Remove an item the day it premieres and add it to HISTORY. check.js fails the build if any item is unverified for 7+ days. */
  ["RHOBH S16","Expected February, after RHOSLC; Leah Remini and Tracy Tutor reported joining","rep","https://entertainmentnow.com/real-housewives/bravo-2027-real-housewives-premiere-schedule/","2026-12-12"],
  ["RHOA S18","Expected March, after RHOP","rep","https://entertainmentnow.com/real-housewives/bravo-2027-real-housewives-premiere-schedule/","2026-12-12"],
  ["RHORI S2","Renewed in May; expected April","rep","https://entertainmentnow.com/real-housewives/bravo-2027-real-housewives-premiere-schedule/","2026-12-12"],
  ["Summer House S11","Filmed this summer; 2027, no date announced (TV Insider expects February)","rep","https://www.tvinsider.com/1254555/summer-house-season-11-premiere-date-cast-trailer-details","2026-12-12"],
  ["Married to Medicine S13","Renewed at May upfronts; no date yet","ok","https://www.nbcuniversal.com/article/bravo-unveils-new-series-vanderpump-rules-lisa-las-vegas-and-secrets-lies-texas-wives-alongside","2026-12-12"],
  ["Holiday weeks","Bravo's grid has holiday movies on Thu Dec 24, so no new Southern Charm that night; New Year's week not on the grid yet","ok","https://www.bravotv.com/schedule","2026-12-12"]
];
const SOURCES = [
  ["Bravo: Winter 2026 schedule","https://www.bravotv.com/the-daily-dish/bravo-winter-2026-schedule-full-lineup"],
  ["Bravo: Wife Swap S2 episode guide","https://www.bravotv.com/the-daily-dish/wife-swap-real-housewives-edition-season-2-everything-to-know"],
  ["Bravo: RHONJ S15 premiere date","https://www.bravotv.com/the-daily-dish/when-does-rhonj-season-15-premiere-air-date-revealed"],
  ["Bravo: RHONY S16 After Show","https://www.bravotv.com/the-daily-dish/how-to-watch-rhony-after-show-season-16"],
  ["Bravo: RHONY S16 reunion","https://www.bravotv.com/the-daily-dish/rhony-season-16-reunion-everything-to-know"],
  ["Bravo: How to watch Southern Charm S12","https://www.bravotv.com/the-daily-dish/how-to-watch-stream-southern-charm-season-12"],
  ["Bravo: RHOSLC Watch Party NYC","https://www.bravotv.com/the-daily-dish/rhoslc-season-7-episode-watch-party-date-location-tickets-details"],
  ["Bravo: daily schedule","https://www.bravotv.com/schedule"],
  ["EntertainmentNow: 2027 Housewives schedule","https://entertainmentnow.com/real-housewives/bravo-2027-real-housewives-premiere-schedule/"],
  ["NBCUniversal: 2026 upfront renewals","https://www.nbcuniversal.com/article/bravo-unveils-new-series-vanderpump-rules-lisa-las-vegas-and-secrets-lies-texas-wives-alongside"],
  ["Bravo: BravoCon 2027","https://www.bravotv.com/the-daily-dish/bravocon-2027-everything-to-know"],
  ["Bravo: Who's on WWHL this week","https://www.bravotv.com/the-daily-dish/whos-on-wwhl-this-week-schedule-guests-clips-details"],
  ["Interbridge: late-night guest lineups (WWHL)","https://www.interbridge.com/lineups.html"],
  ["LateNighter: WWHL guest lineups","https://latenighter.com/lineups-by-show/"],
  ["Seat42F: weekly WWHL guest lineups","https://seat42f.com/watch-what-happens-live-guests-november-15-19-2026/"],
  ["Peacock: WWHL episodes","https://www.peacocktv.com/watch-online/tv/watch-what-happens-live-with-andy-cohen/8809822949267363112"],
  ["Peacock: Bravo collection","https://www.peacocktv.com/collections/bravo"],
  ["TV Weekly listings","https://www.iwantmytvmagazine.com/listings/bravo"],
  ["WhenItsOut episode listings","https://whenitsout.com/tv/channel/bravo/"]
];
const CAST = { /* show -> official cast for one season, from Bravo's cast announcement. Shown on the show page only while that
   season is the current one. cast: names in Bravo's order; roles: optional title shown before a name; newcomer/friends: Bravo's
   labels. src: the Bravo page; checked: last verified (YYYY-MM-DD). Spelling follows Bravo; if Bravo spells a name two ways, use
   the spelling on Bravo's own profile of that person and note it. Updated by the weekly deep dive when a new season's cast is announced. */
  "RHONY": {season: 16, cast: ["Sai De Silva","Erin Lichy","Jessel Taank","Carole Radziwill","Hailey Glassman","Erika Hammond","Daisy Toye"],
    src: "https://www.bravotv.com/the-daily-dish/the-real-housewives-of-new-york-city-season-16-cast", checked: "2026-11-29"},
  "RHOSLC": {season: 7, cast: ["Lisa Barlow","Mary Cosby","Heather Gay","Angie Katsanevas","Meredith Marks","Bronwyn Newport","Whitney Rose"],
    friends: ["Britani Bateman","Ashley Quai"],
    src: "https://www.bravotv.com/the-daily-dish/the-real-housewives-of-salt-lake-city-season-7-cast-bios-photos", checked: "2026-11-29"},
  "RHOP": {season: 11, cast: ["Karen Huger","Wendy Osefo","Gizelle Bryant","Ashley Darby","Stacey Rusch","Tia Glover"],
    newcomer: ["Courtney Ajinça"], friends: ["Robyn Dixon","Monique Samuels"],
    src: "https://www.bravotv.com/the-daily-dish/how-to-watch-stream-the-real-housewives-of-potomac-season-11", checked: "2026-11-29"},
  "Below Deck": {season: 13, cast: ["Kerry Titheradge","Fraser Olender","Rainbeau de Roos","Moe Vilomar","Alex Wright","James Bishop","Matthew Fitzpatrick-Buck","Jessenia Stidger","Kaylee Brown","Rosa Simms-Preston"],
    roles: {"Kerry Titheradge": "Captain", "Fraser Olender": "chief stew", "Rainbeau de Roos": "second stew", "Moe Vilomar": "Chef"},
    src: "https://www.bravotv.com/the-daily-dish/below-deck-season-13-cast-bios-photos", checked: "2026-11-29"},
  "Southern Charm": {season: 12, cast: ["Craig Conover","Austen Kroll","Rodrigo Reyes","Shep Rose","Whitner Slagsvol","Venita Aspen","Salley Carson","Madison LeCroy","Molly O'Connell","Allie Newman"],
    src: "https://www.bravotv.com/the-daily-dish/how-to-watch-stream-southern-charm-season-12", checked: "2026-11-29"},
  "Small Town Trouble: Texas": {season: 1, cast: ["Aaryn Williams","Annari Uys","Gabby Hernandez Huffman","Alli McAnelly","Hailey Head"],
    src: "https://www.bravotv.com/the-daily-dish/small-town-trouble-texas-season-1-cast-bios-photos", checked: "2026-11-29"},
  "RHONJ": {season: 15, cast: ["Dolores Catania","Teresa Giudice","Melissa Gorga","Malvina Blloshmi","Xio Cammarota","Juliette Collazo","Deeba Patel","Natia Rufolo"],
    friends: ["Vanessa Barrera"], /* Bravo's cast page says "Barerra"; Bravo's own profile of her and other coverage say "Barrera" */
    src: "https://www.bravotv.com/the-daily-dish/real-housewives-new-jersey-season-15-cast-bios-photos", checked: "2026-11-29"}
};
/* ===== END DATA ===== */