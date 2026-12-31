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
const UPDATED = "2026-12-30";
const TBA_CHECK = {date:"2026-12-30", sources:["Bravo schedule (prefetch grid read 2026-12-30 11:15 UTC)","TVmaze Bravo listing (prefetch, read today)","Wikipedia: RHOSLC Season 7 episode list","Peacock: WWHL episodes","Web search: RHOSLC S7 Dec 30 episode number and title","Web search: WWHL Jan 4 2027 guests"], note:"Every episode in the next 7 nights has a time. Tonight's RHOSLC still has no title on Bravo's grid (placeholder episode number 50); TVmaze and Wikipedia both go from E15 on Dec 23 to E16 on Jan 6 and list nothing for tonight, so it stays unnumbered. No guests are published yet for WWHL's Mon Jan 4 return."};
const LISTED_THROUGH = "2027-01-12";
const SKIPS = [["2026-12-24","Southern Charm","Christmas Eve: Bravo's grid has holiday movies all evening, no new episode"],["2026-12-27","RHOP","Bravo's grid has a Married at First Sight marathon and Wife Swap repeats all evening, no new episode"],["2026-12-31","Southern Charm","New Year's Eve: Bravo's grid has movies all evening, no new episode"]]; /* ["YYYY-MM-DD","Show","why"]: a night Bravo really skips a show that has a weekly GRID slot (holiday, special). check.js fails on a missing weekly episode otherwise. */ /* last date episode listings are filled in */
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
  "RHOBH":["BH","#6fe6b8","#0e6b52","crown","https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-beverly-hills/5893707088515488112"],
  "RHOA":["ATL","#ffab91","#a8442a","crown","https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-atlanta/6574381223813355112"],
  "RHONJ":["NJ","#ffa451","#6d2fb0","crown","https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-new-jersey/6825525389042832112"],
  "Below Deck":["BD","#ffc53d","#1e3a8a","anchor","https://www.peacocktv.com/watch-online/tv/below-deck/7650158968969233112/seasons/13"],
  "Southern Charm":["SC","#b4e06c","#3d6b1d","glass","https://www.peacocktv.com/watch-online/tv/southern-charm/8058982241606202112/seasons/12"],
  "Vanderpump Rules: Lisa Las Vegas":["LV","#fbbf24","#b45309","star",""],
  "Small Town Trouble: Texas":["STT","#ff7a3d","#8c2a12","star","https://www.peacocktv.com/watch-online/tv/small-town-trouble-texas/4841643441022334112/seasons/1"],
  "Married at First Sight":["MAF","#ff6b8b","#a10f40","star","https://www.peacocktv.com/watch-online/tv/married-at-first-sight/6006834051739908112/seasons/20"],
  "Summer House":["SUM","#7be38f","#1c7a34","house","https://www.peacocktv.com/watch-online/tv/summer-house/7133794868863897112"],
  "Married to Medicine":["M2M","#ff8fb1","#a3214f","tv","https://www.peacocktv.com/watch-online/tv/married-to-medicine/7623413358148078112"],
  "Top Chef":["TC","#e5c698","#7c5a1e","tv","https://www.peacocktv.com/watch-online/tv/top-chef/5172289448907967112"],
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
  "Married to Medicine":"Married to Medicine",
  "Top Chef":"Top Chef",
  "Married at First Sight":"Married at First Sight",
  "Summer House":"Summer House",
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
  ["RHONY","RHONY Season 16 reunion","Three parts: Tue Jan 5 and Tue Jan 12 at 8:00 PM (both on Bravo's grid), then Part 3 on Tue Jan 19 at 9:15 PM (press reports)","rep","https://www.thepinknews.com/2026/12/29/rhony-season-16-reunion-dates-trailer/"],
  ["RHOSLC","RHOSLC Season 7 reunion","Taped Dec 3 in NYC; air date and number of parts not announced","rep","https://www.realitytea.com/2026/12/03/rhoslc-season-7-reunion-seating-chart/"],
  ["RHOP","RHOP Season 11 reunion","Nothing announced yet","chk",""]
];
const PEACOCK_DROP = "06:00"; /* new episodes land on Peacock the next morning */
const WWHL = { /* Watch What Happens Live. Bravo moves its airtime night to night, sometimes past midnight, so there is NO default time:
   the page only shows nights listed in "airings". */
  peacock:"https://www.peacocktv.com/watch-online/tv/watch-what-happens-live-with-andy-cohen/8809822949267363112",
  off:[["2026-11-22","2026-11-28","Off for Thanksgiving week \u00b7 Peacock goes from E191 (Nov 19) to E192 (Nov 29)","ok"],["2026-12-22","2027-01-03","Off for the holidays \u00b7 New episodes return Mon Jan 4 with Season 24","ok"]],
  airings:{ /* viewing night "YYYY-MM-DD" -> [episode no., actual Bravo airtime "YYYY-MM-DD HH:MM" ET (can be after midnight, i.e. the next date), st, runtime minutes (optional; default 30)].
     Copy each airtime from bravotv.com/schedule/watch-what-happens-live (rows marked NETWORK PREMIERE). Peacock: next morning, 6 AM. */
    "2027-01-04":[1,"2027-01-05 03:30","ok"],"2027-01-05":[2,"2027-01-05 21:00","ok"],"2027-01-06":[3,"2027-01-06 22:15","ok"],"2027-01-07":[4,"2027-01-08 03:30","ok"],"2027-01-10":[5,"2027-01-11 03:31","ok",29],"2027-01-11":[6,"2027-01-11 21:00","ok"],"2027-01-12":[7,"2027-01-12 21:00","ok"]
  },
  guests:{ /* viewing night "YYYY-MM-DD":["Guest & Guest","st"]. Guests are confirmed separately from airtimes. */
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
  ["2026-12-22","20:00","RHONY","S16 E15 \u00b7 Alpaca Your Bags","ok","On day two in Martha's Vineyard the group heads into town without Jessel, Erika tells Erin something about Devyn that shakes her trust, and a phone call to Daisy rattles the whole friend group.",null,"https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-new-york-city/8023583101930400112/seasons/16/episodes/alpaca-your-bags-episode-15/2d997908-24d4-3d74-9577-fb15594501b6",75],
  ["2026-12-23","20:00","RHOSLC","S7 E15 \u00b7 Your Energy Is Tragic, Tragic","ok","Lisa debuts her new song at Premiere with a selective guest list, Whitney and Justin talk about their future, Bronwyn opens up about her relationship, and Meredith and Seth try to end a year-long feud.",null,"https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-salt-lake-city/8062314053813296112/seasons/7/episodes/your-energy-is-tragic-tragic-episode-15/e925443c-f224-3aa0-af43-7f7eca2ab57a",75],
  ["2026-12-23","21:15","Small Town Trouble: Texas","S1 E6\u20137 \u00b7 Cowgirls Don\u2019t Cry / Witchful Thinking \u00b7 finale","ok","In two back-to-back episodes, Aaryn takes Annari to the family ranch she has long avoided, Alli makes a big career move, a ghost hunt stirs up tension, and an unexpected guest at the Watermelon Thump rattles Gabby.",null,"https://www.peacocktv.com/watch-online/tv/small-town-trouble-texas/4841643441022334112/seasons/1/episodes/cowgirls-dont-cry-episode-6/00e2b30c-9fa2-332e-8f60-04366935b4e2",135],
  ["2026-12-28","20:00","Below Deck","S13 E12 \u00b7 Baddies On Deck","ok","Rosa and Kaylee's feud keeps building, Chef Moe's anxiety spirals as the guests' demands pile up, and things heat up between Jessenia and Alex.",null,"https://www.peacocktv.com/watch-online/tv/below-deck/7650158968969233112/seasons/13/episodes/baddies-on-deck-episode-12/c8135015-7c0c-3c48-abb5-2e4bd177868b"],
  ["2026-12-29","20:00","RHONY","S16 E16 \u00b7 Bridge Over Troubled Friendships","ok","On the last day in Martha's Vineyard, Hailey leads a bike ride to a famous bridge, Jessel reveals potentially damaging information about Daisy, and Carole takes time to remember her late husband.",null,"https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-new-york-city/8023583101930400112/seasons/16/episodes/bridge-over-troubled-friendships-episode-16/4ae3b33c-7c55-31e4-87ed-f30ad852f75a",75],
  ["2026-12-30","20:00","RHOSLC","S7 \u00b7 new episode, number not posted yet","ok",""],
  ["2026-12-30","21:00","Wife Swap: RH Edition","S2 E2\u20131 \u00b7 Mommy Cheerest / Nine Kids And A Baby Gorgeous","ok","Two back-to-back episodes: RHOA's hands-off mom Angela Oakley trades homes with a devoted cheer mom at 9:00 PM, then at 10:00 PM RHOSLC's Lisa Barlow swaps lives with a mother of nine.",null,"",120],
  ["2027-01-03","20:00","RHOP","S11 E12 \u00b7 London Calling","ok","The group tries to rescue the London trip at Stacey's bachelorette party, Tia shows everyone her hometown and uncovers a secret, and unsettling news for Wendy puts a friendship to the test."],
  ["2027-01-04","20:00","Below Deck","S13 E13 \u00b7 Grill Or Be Grilled","ok","Chef Moe makes a shocking decision, a new crew member catches Kaylee's eye, Fraser handles a clash between two stews over hurtful comments, and James isn't sure about the leadership on deck.",null,"",90],
  ["2027-01-05","20:00","RHONY","S16 E17 \u00b7 Reunion Part 1","ok","The Season 16 reunion begins, looking back on a season of friendships that grew stronger, new ones that formed and others that took unexpected turns."],
  ["2027-01-06","20:00","RHOSLC","S7 E16 \u00b7 A Prom To Remember","ok","Whitney throws a '90s prom to bring everyone together, but not all the women are on board; Angie and Shawn talk about their future, and Bronwyn keeps her distance from Lisa and Meredith, who want answers and know who to call to get them.",null,"",75],
  ["2027-01-06","21:15","Wife Swap: RH Edition","S2 E3 \u00b7 There's No Crying In Trapeze!","ok","RHOC's Gina Kirschenheiter, who outsources everything from meals to chores, trades lives with April Chodkowski, a disciplined trapeze performer who travels by RV: Gina tries circus life on the road in Florida while April teaches Gina's family about teamwork."],
  ["2027-01-07","20:00","Southern Charm","S12 E7 \u00b7 Something Old, Something New","ok","Austen and Molly come clean about their late night together and Salley is stunned, a run-in with an ex stirs up old feelings for Shep, and Whitner gets an unsettling text from an unknown number.",null,"",90],
  ["2027-01-10","20:00","RHOP","S11 E13 \u00b7 Cry Me A River Thames","ok","On the second day in London the group goes shopping and walks through Notting Hill, Ashley digs into what went wrong between Wendy and Stacey, Karen raises a problem about Stacey's wedding, and Wendy opens up about how her legal fight has worn on her.",null,"",90],
  ["2027-01-11","20:00","Below Deck","S13 E14 \u00b7 Love At First Charter","ok","The galley gets tense, Rainbeau finds a new footing with the stews, Rosa and Kaylee's friendship stays rocky, Jessenia loses patience with James and Alex hits her with a surprise, while a new flirtation starts up."],
  ["2027-01-12","20:00","RHONY","S16 E18 \u00b7 Reunion Part 2","ok",""],
  ["2027-01-13","21:00","Wife Swap: RH Edition","S2 E4 \u00b7 Everything's Running Smoothie","rep","Featuring Stephanie Hollman."],
  ["2027-01-19","20:00","RHONJ","S15 premiere","rep",""],
  ["2027-01-19","21:15","RHONY","S16 E19 \u00b7 Reunion Part 3","rep",""],
  ["2027-01-20","21:00","Wife Swap: RH Edition","S2 E5 \u00b7 Ranch Realness","rep","Featuring Phaedra Parks."],
  ["2027-01-27","21:00","Wife Swap: RH Edition","S2 E6 \u00b7 9021-Oh No \u00b7 finale","rep","Featuring Crystal Kung-Minkoff."]
];
const PREMIERES = [
  {date:"2026-12-30",time:"21:00",show:"Wife Swap: RH Edition",title:"Wife Swap: The Real Housewives Edition S2",when:"9:00 PM · two-episode premiere, then Wednesdays",st:"ok",
   eps:[["Dec 30","Lisa Barlow and Angela Oakley"],["Jan 6","Gina Kirschenheiter"],["Jan 13","Stephanie Hollman"],["Jan 20","Phaedra Parks"],["Jan 27","Crystal Kung-Minkoff · finale"]]},
  {date:"2027-01-19",time:"20:00",show:"RHONJ",title:"The Real Housewives of New Jersey S15",when:"8:00 PM (press report)",st:"rep",
   eps:[["Cast","Teresa, Melissa and Dolores, plus five new Housewives"]]},
  {date:"2027-02-15",time:"21:00",show:"Summer House",title:"Summer House S11",when:"9:00 PM (press report)",st:"rep",
   eps:[["Cast","Eight returning, plus Davia Esther, Jane Motion and Relly Phelps"]]}
];
const EVENTS = [ /* ISO date or text, name, detail, st, source URL */
  ["2027-10-22","BravoCon 2027","Fri Oct 22 \u2013 Sun Oct 24, 2027 \u00b7 Caesars Forum, Las Vegas \u00b7 tickets not on sale yet; hotel booking open","ok","https://www.bravotv.com/the-daily-dish/bravocon-2027-everything-to-know"]
];
const AFTERSHOWS = [ /* on:true + time = shown in Next 7 nights on every night that show has a new episode; pk:true = also lands on Peacock the next morning at 6 AM (Bravo says so).
   url = Bravo's where-to-watch page; pkurl (optional) = the After Show's own Peacock page, only once found on Peacock (feeds leave the Peacock link blank without it) */
  {show:"RHONY",title:"RHONY After Show S16",on:false,url:"https://www.bravotv.com/the-daily-dish/how-to-watch-rhony-after-show-season-16",pkurl:"https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-nyc-after-show-podcast/8290726174266591112",when:"Not announced for the reunion",where:"During the season: BravoTV.com + YouTube, Tue 9:00 PM; Peacock Wed 6:00 AM",next:"—",note:"The regular season ended Dec 29 with Episode 16. No After Show has been listed for the reunion nights.",st:"chk"},
  {show:"Southern Charm",title:"Southern Charm After Show S12",on:false,when:"Not announced",where:"Last season: BravoTV.com + YouTube, Wed 10:00 PM",next:"Watch for a mid-season launch",note:"Season 11's After Show started mid-season (Jan. 7), so Season 12's may follow the same pattern.",st:"rep"},
  {show:"RHOSLC",title:"RHOSLC After Show S7",on:false,when:"No Season 7 After Show announced",where:"Past seasons: BravoTV.com + YouTube",next:"—",note:"Bravo hasn't listed one for this season.",st:"chk"}
];
const GRID = [
  ["Sun",[["20:00","RHOP","S11",""]]],
  ["Mon",[["20:00","Below Deck","S13",""]]],
  ["Tue",[["20:00","RHONY","S16","Reunion from Jan 5; RHONJ premieres Jan 19"]]],
  ["Wed",[["20:00","RHOSLC","S7",""],["21:00","Wife Swap: RH Edition","S2","Premieres Dec 30"]]],
  ["Thu",[["20:00","Southern Charm","S12",""]]],
  ["Fri",[]],
  ["Sat",[]]
];
const CHANGES = [ /* logged, change (may use <b>), status, source URL */
  ["Dec 30","The <b>RHONY</b> S16 reunion has three parts, not two: Tue Jan 5 and Tue Jan 12 at 8:00 PM (Bravo\u2019s grid), then Part 3 on Tue Jan 19 at 9:15 PM, after the <b>RHONJ</b> premiere (press reports, not on Bravo\u2019s grid yet)","rep","https://www.thepinknews.com/2026/12/29/rhony-season-16-reunion-dates-trailer/"],
  ["Dec 26","<b>Summer House</b> S11 has a premiere date: Mon Feb 15, 2027 at 9:00 PM (press report, not on Bravo\u2019s grid yet)","rep","https://www.tvinsider.com/1254555/summer-house-season-11-premiere-date-cast-trailer-details"],
  ["Dec 26","<b>Small Town Trouble: Texas</b> S1 is done: the two episodes on Wed Dec 23 were the finale. <b>Wife Swap</b> S2 takes over Wednesdays from Dec 30","rep","https://www.tvinsider.com/1344996/bravo-christmas-2026-schedule-holidays-new-episodes/"],
  ["Dec 26","<b>Southern Charm</b> is back Thu Jan 7 at 8:00 PM with a 90-minute Ep. 7, \u201cSomething Old, Something New\u201d, and that night\u2019s <b>WWHL</b> airs late, at 3:30 AM (Bravo\u2019s grid)","ok","https://www.bravotv.com/schedule"],
  ["Dec 25","TVLine\u2019s January calendar lists <b>RHONY</b> Reunion Part 2 of 2 for Tue Jan 12 at 8:00 PM, <b>RHONJ</b> S15 at 8:00 PM on Tue Jan 19, the <b>RHOSLC</b> S7 finale on Wed Jan 6 and the <b>Below Deck</b> S13 finale on Mon Jan 25 at 8:00 PM (press report, not on Bravo\u2019s grid yet)","rep","https://www.tvline.com/2350915/january-2027-tv-schedule-what-to-watch-printable-calendar-premieres-finales-streaming-list/"],
  ["Dec 24","<b>WWHL</b> returns Mon Jan 4 with Season 24 (Mon night 3:30 AM, Tue 9:00 PM, Wed 10:15 PM). <b>RHONY</b> Reunion Part 1 airs Tue Jan 5 at 8:00 PM, <b>RHOP</b> is back Sun Jan 3 with Ep. 12, and <b>Wife Swap</b> Ep. 3 moves to 9:15 PM on Wed Jan 6 after a 75-minute <b>RHOSLC</b> (Bravo\u2019s grid)","ok","https://www.bravotv.com/schedule"],
  ["Dec 19","<b>Southern Charm</b> has no new episode on Thu Dec 31: Bravo\u2019s grid has movies all New Year\u2019s Eve. No new <b>WWHL</b> is listed from Dec 22 through Jan 2","ok","https://www.bravotv.com/schedule"],
  ["Dec 17","<b>Wife Swap: RH Edition</b> S2 premiere on Bravo\u2019s grid for Wed Dec 30: \u201cMommy Cheerest\u201d at 9:00 PM, then \u201cNine Kids And A Baby Gorgeous\u201d at 10:00 PM. <b>RHONY</b> Ep. 16 (75 min) set for Tue Dec 29 at 8:00 PM; new <b>RHOSLC</b> Wed Dec 30 at 8:00 PM","ok","https://www.bravotv.com/schedule"],
  ["Dec 15","<b>RHOP</b> has no new episode on Sun Dec 27: Bravo\u2019s grid has a Married at First Sight marathon and Wife Swap repeats that night. <b>Below Deck</b> Ep. 12 \u201cBaddies On Deck\u201d set for Mon Dec 28 at 8:00 PM","ok","https://www.bravotv.com/schedule"],
  ["Dec 11","<b>Southern Charm</b> has no new episode on Thu Dec 24: Bravo\u2019s grid shows holiday movies all Christmas Eve","ok","https://www.bravotv.com/schedule"],
  ["Dec 10","<b>RHONY</b> Ep. 15 (75 min) set for Tue Dec 22 at 8:00 PM; <b>RHOSLC</b> Ep. 15 \u201cYour Energy Is Tragic, Tragic\u201d Wed Dec 23 at 8:00 PM, then <b>Small Town Trouble</b> Eps. 6\u20137 back to back from 9:15 PM (Bravo\u2019s grid)","ok","https://www.bravotv.com/schedule"],
];
const RADAR = [ /* item, detail, status, source URL, last verified (YYYY-MM-DD). Remove an item the day it premieres and add it to HISTORY. check.js fails the build if any item is unverified for 7+ days. */
  ["RHOBH S16","Expected February, after RHOSLC; Leah Remini and Tracy Tutor reported joining","rep","https://entertainmentnow.com/real-housewives/bravo-2027-real-housewives-premiere-schedule/","2026-12-30"],
  ["RHOA S18","Expected March, after RHOP","rep","https://entertainmentnow.com/real-housewives/bravo-2027-real-housewives-premiere-schedule/","2026-12-30"],
  ["RHORI S2","Renewed in May; expected April","rep","https://entertainmentnow.com/real-housewives/bravo-2027-real-housewives-premiere-schedule/","2026-12-30"],
  ["Married to Medicine S13","Renewed at May upfronts; no date yet","ok","https://www.nbcuniversal.com/article/bravo-unveils-new-series-vanderpump-rules-lisa-las-vegas-and-secrets-lies-texas-wives-alongside","2026-12-30"],
  ["Below Deck Down Under S5","Renewed at May upfronts; no date yet","ok","https://www.nbcuniversal.com/article/bravo-unveils-new-series-vanderpump-rules-lisa-las-vegas-and-secrets-lies-texas-wives-alongside","2026-12-30"],
  ["The Valley: Persian Style S2","Renewed at May upfronts; no date yet","ok","https://www.nbcuniversal.com/article/bravo-unveils-new-series-vanderpump-rules-lisa-las-vegas-and-secrets-lies-texas-wives-alongside","2026-12-30"],
  ["Top Chef S24","Renewed at May upfronts; no date yet","ok","https://www.nbcuniversal.com/article/bravo-unveils-new-series-vanderpump-rules-lisa-las-vegas-and-secrets-lies-texas-wives-alongside","2026-12-30"],
  ["Holiday weeks","No new WWHL Dec 22\u2013Jan 3 (back Mon Jan 4); New Year's week: new RHOSLC and the Wife Swap S2 premiere Wed Dec 30, movies on New Year's Eve (no new Southern Charm Thu Dec 31)","ok","https://www.bravotv.com/schedule","2026-12-30"]
];
const RETURNING = { /* shows on their way back that get a page before a premiere date is out (/rhobh, /rhoa, /rhori, and since Dec 30, 2026 four smaller shows). season: the one to come.
   The timing comes from the show's RADAR row, so keep that row current. news: [date reported, text, status, source URL, last day to show it (optional)].
   Once PREMIERES or EPISODES has the season, the page follows those rows by itself; delete the entry after the season premieres. */
  "RHOBH":{season:16, news:[
    ["2026-12-29","Some TV listings show a premiere on Thu, Jan 7. Bravo's own schedule for that night has Southern Charm at 8:00 PM ET, and no RHOBH through Jan 12.","ok","https://www.bravotv.com/schedule","2027-01-07"],
    ["2026-08-26","Leah Remini is joining the cast.","rep","https://en.wikipedia.org/wiki/The_Real_Housewives_of_Beverly_Hills"],
    ["2026-08-19","Tracy Tutor, from Million Dollar Listing Los Angeles, is joining the cast.","rep","https://en.wikipedia.org/wiki/The_Real_Housewives_of_Beverly_Hills"]]},
  "RHOA":{season:18, news:[]},
  "RHORI":{season:2, news:[
    ["2026-07-01","Liz McGraw is leaving after one season.","rep","https://en.wikipedia.org/wiki/The_Real_Housewives_of_Rhode_Island"],
    ["2026-05-11","Renewed for Season 2.","rep","https://en.wikipedia.org/wiki/The_Real_Housewives_of_Rhode_Island"]]},
  "Married to Medicine":{season:13, news:[
    ["2026-12-30","Many TV listings show a premiere on Sun, Jan 3 at 9:00 PM. Bravo's own schedule for that hour has Nelly & Ashanti: We Belong Together, and no new Married to Medicine through Jan 12.","ok","https://www.bravotv.com/schedule","2027-01-04"]]},
  "Below Deck Down Under":{season:5, news:[]},
  "Top Chef":{season:24, news:[
    ["2026-12-30","Kristen Kish, Tom Colicchio and Gail Simmons are back, and the season is reported to film later than usual.","rep","https://www.hollywoodreporter.com/tv/tv-news/top-chef-renewed-season-24-1236592138/"]]},
  "The Valley: Persian Style":{season:2, news:[]}
};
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
  ["TVLine: January 2027 TV calendar","https://www.tvline.com/2350915/january-2027-tv-schedule-what-to-watch-printable-calendar-premieres-finales-streaming-list/"],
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