import json, os, re, subprocess, sys
# Every file is closed after use, and text is read and written as UTF-8 whatever the machine's locale (audit ENG-17).
def _read(p,mode="r"):
  with (open(p,mode) if "b" in mode else open(p,mode,encoding="utf-8")) as f: return f.read()
def _write(p,s):
  with open(p,"w",encoding="utf-8") as f: f.write(s)
# Staged build: everything is generated in a throwaway copy of the repo, checked as one bundle, and only then copied back.
# A failed or inconsistent build leaves the working tree exactly as it was, so a partial build can never be committed.
if not os.environ.get("CT_STAGE"):
  import shutil, tempfile, hashlib as _hl
  ROOT=os.getcwd()
  SKIP={".git","node_modules","__pycache__",".netlify","prefetch",".github","tests",".screenshots"}  # .screenshots: review images, never part of a build
  stage=tempfile.mkdtemp(prefix="ct-build-")
  shutil.copytree(ROOT,stage,dirs_exist_ok=True,ignore=lambda d,names:[n for n in names if n in SKIP or n.endswith(".tmp")])
  r=subprocess.run([sys.executable,"build.py"],cwd=stage,env={**os.environ,"CT_STAGE":"1","CT_ROOT":ROOT})
  if r.returncode:
    shutil.rmtree(stage,ignore_errors=True); sys.exit("build stopped: nothing was changed (see the errors above)")
  import validate
  probs=validate.bundle(stage,ROOT)
  if probs:
    shutil.rmtree(stage,ignore_errors=True)
    sys.exit("build stopped: the new build doesn't hang together, so nothing was changed:\n- "+"\n- ".join(probs))
  def files(base):
    out=set()
    for d,dirs,names in os.walk(base):
      dirs[:]=[x for x in dirs if x not in SKIP]
      # SKIP names stay out as files too: in a git worktree .git is a file, and the delete step below must not remove it
      out|={os.path.relpath(os.path.join(d,n),base) for n in names if n not in SKIP and not n.endswith(".tmp")}
    return out
  new,old=files(stage),files(ROOT)
  for f in sorted(new):
    a,b=os.path.join(stage,f),os.path.join(ROOT,f)
    if f in old and _read(a,"rb")==_read(b,"rb"): continue
    os.makedirs(os.path.dirname(b) or ".",exist_ok=True); shutil.copy2(a,b+".tmp"); os.replace(b+".tmp",b)
  for f in sorted(old-new):  # pages the build removed (shows no longer active)
    os.remove(os.path.join(ROOT,f))
  shutil.rmtree(stage,ignore_errors=True)
  print("published the checked build")
  sys.exit(0)
# Record that every upcoming row matching Bravo's grid was checked against it (dated by the grid's read day; see reconcile.py).
_grid=os.path.join(os.environ.get("CT_ROOT",os.getcwd()),"prefetch","bravo-grid.json")
if os.path.exists(_grid):
  _st=subprocess.run([sys.executable,"reconcile.py","--stamp","--grid",_grid])
  # A crash here used to pass in silence (audit ENG-17). It does not stop the build: check.js's freshness rules (C64-C66)
  # still decide whether the dates checked.json already has are recent enough. Making it stop is Brent's call.
  if _st.returncode:
    sys.stderr.write(f"WARNING: reconcile.py --stamp failed (exit {_st.returncode}; the error is above), so checked.json was not "
                     "stamped from Bravo's grid in this build. Fix the cause: until then no row is marked as checked against the grid.\n")
if subprocess.run(['node','check.js']).returncode: sys.exit('build stopped: fix the freshness errors above')
d=_read("data.js")
import hashlib
# build id: changes whenever the page or its data changes; open tabs and Home Screen apps compare it to /version.txt and reload
_h=hashlib.sha1((d+"".join(_read(f) for f in ("build.py","showpages.py","history.py","aifiles.py","weekly.py","calfeed.py","holiday.py","widget.js"))).encode())
# v2: every file under src/ counts too (the homepage template, the render code, the CSS and JS, the service worker, the checks),
# so a change to any of them reaches returning visitors
# Extras too (Phase 4A): its data, its rules and its builder. A saved Extras page is kept under its build's ID, so a
# change to what Extras says has to be a new build.
# (Phase 4B: extras/src/ is gone, every Extras template is under src/pages/extras/, which "src" covers.)
def _walk(top):
  for _dp,_dn,_fn in os.walk(top):
    _dn[:]=sorted(x for x in _dn if x!="__pycache__")
    for _f in sorted(_fn):
      _p=os.path.join(_dp,_f).replace(os.sep,"/"); _h.update(_p.encode()); _h.update(_read(_p,"rb"))
for _top in ("src","data/extras","scripts/extras"): _walk(_top)
_h.update(_read("extras/make.py","rb"))
_h.update(_read("data/past-seasons.json","rb"))   # the returning shows' past seasons (scripts/past_seasons.py)
_h.update(_read("data/next-season.json","rb"))   # where each show's next season stands (src/build/next_season.py)
BUILD=_h.hexdigest()[:12]
m=re.search(r'UPDATED\s*=\s*"(\d{4}-\d{2}-\d{2})"',d)
lm=m.group(1) if m else ""

# per-show pages (remove pages for shows that are no longer active)
old=[]
try: old=json.loads(_read("showpages.json"))
except Exception: pass
import showpages
# Sitemap dates (Dec 14, 2026): a page's <lastmod> moves only when what it says changed, by the same fingerprint that
# decides what Bing hears about (scripts/indexnow.py). Before, every page said "changed today" every morning, which teaches
# search engines to ignore the date. The last build's pages and sitemap are the record: nothing extra to keep.
sys.path.insert(0,"scripts"); import indexnow
def _seen(slug): return indexnow.fingerprint(_read(slug+".html")) if os.path.exists(slug+".html") else None
_before={s:_seen(s) for s in set(old)|{"holiday-schedule","premieres"}}
try: _prev=dict(re.findall(r"<loc>https://clubhousetonight\.com/([^<]*)</loc><lastmod>([^<]+)</lastmod>",_read("sitemap.xml")))
except OSError: _prev={}
pages=showpages.run()
for p in old:
  for f in (p+".html", "weekly-"+p+".md"):
    if p not in pages and os.path.exists(f): os.remove(f)
# The homepage (v2, Phase 2): src/pages/home.html, drawn in Node by the same render code the browser loads (src/render/schedule.js).
# No browser is needed, so there is no pre-render and no saved copy of yesterday's page to fall back on (D-02):
# if the page cannot be drawn the build stops here, and because this is the staged copy, nothing is published.
import aifiles, html as _hh
# the search snippet names this week's lineup by weekday (aifiles.describe_week); the social one is tonight's and tomorrow's lineup
# (aifiles.describe). Both are made during showpages.run above.
_seo_desc=_hh.escape(aifiles.SEO_DESC or aifiles.SEO_LEAD)
_desc=_hh.escape(aifiles.DESC or "What's new on Bravo tonight and the next 7 nights: air times, WWHL guests and Peacock drops, updated every morning.")
if subprocess.run(["node","src/build/assets.js","."]).returncode: sys.exit("build stopped: the shared CSS and JS could not be built (see the error above)")
_home=subprocess.run(["node","src/build/home.js"],input=json.dumps({"root":".","build":BUILD,"pages":pages,"desc":_desc,"seo":_seo_desc}),capture_output=True,text=True)
if _home.returncode or "</html>" not in _home.stdout:
  sys.stderr.write(_home.stderr)
  sys.exit("build stopped: the homepage could not be drawn, so nothing was changed. Fix the render code (the error is above) and rebuild.")
_write("index.html",_home.stdout)
# The show pages, /wwhl and /holiday-schedule (v2, Phase 3A): showpages.run() above worked out what each page says;
# src/build/shows.js draws them from src/pages/show.html and src/pages/holiday.html. A page that cannot be drawn stops the build.
_shows=subprocess.run(["node","src/build/shows.js"],input=json.dumps({"root":".","build":BUILD,"models":showpages.MODELS}),capture_output=True,text=True)
if _shows.returncode:
  sys.stderr.write(_shows.stderr)
  sys.exit("build stopped: the show pages could not be drawn, so nothing was changed. Fix the render code (the error is above) and rebuild.")
# Sitemap dates, v2: main reads each page's new fingerprint right after showpages.run(), which writes the pages there.
# On v2 the pages exist only now that shows.js has drawn them, so this is the first moment "after" means this build's page.
dates=showpages.sitemap_dates(pages+["holiday-schedule"],_before,{s:_seen(s) for s in pages+["holiday-schedule"]},_prev,lm)

# The utility pages (v2, Phase 3B): /about, /me, /widget, /developers, the 404 page and /beta/slc-receipts/, drawn by
# src/build/pages.js from the templates in src/pages/. The widget page's code box is widget.js itself, so it never drifts;
# the developers page lists the per-show weekly Markdown files that exist this build. A page that cannot be drawn stops the build.
wk=[("weekly.md","All shows")]+[(f"weekly-{p}.md",showpages.SHORT.get(p,p)) for p in pages if os.path.exists(f"weekly-{p}.md")]
_util=subprocess.run(["node","src/build/pages.js"],input=json.dumps({"root":".","build":BUILD,"weekly":wk,"premieres":showpages.PREMIERE}),capture_output=True,text=True)
if _util.returncode:
  sys.stderr.write(_util.stderr)
  sys.exit("build stopped: the utility pages (about, me, widget, developers, 404, beta, premieres) could not be drawn, so nothing was changed. Fix the cause (the error is above) and rebuild.")
dates.update(showpages.sitemap_dates(["premieres"],_before,{"premieres":_seen("premieres")},_prev,lm))
# Clubhouse Extras (v2, Phases 4A and 4B): extras/make.py builds every Extras page and data file. Every page is v2's
# (src/build/extras.py and extras.js, stamped with this build's ID). A page that cannot be drawn stops the build.
_x=subprocess.run([sys.executable,"extras/make.py"],env={**os.environ,"CT_BUILD":BUILD})
if _x.returncode: sys.exit("build stopped: the Extras pages could not be built, so nothing was changed. Fix the cause (the error is above) and rebuild.")
from src.build import extras as _extras
urls=[("https://clubhousetonight.com/",lm,"daily")]+[(f"https://clubhousetonight.com/{p}",dates[p],"daily") for p in pages]+[("https://clubhousetonight.com/holiday-schedule",dates["holiday-schedule"],"daily"),("https://clubhousetonight.com/premieres",dates["premieres"],"daily"),("https://clubhousetonight.com/about","",""),("https://clubhousetonight.com/widget","",""),("https://clubhousetonight.com/developers","","")]+[(f"https://clubhousetonight.com/extras/{x}","","") for x in ["","watch/","watch/christmas/","trips/","iconic/"]+[f"watch/{f['key']}/" for f in json.loads(_read("data/extras/franchises.json"))["franchises"]]+["spots/","watch/holidays/"]+[p[len("extras/"):-len("index.html")] for p in _extras.REWATCH_PAGES if _extras.guides.in_search(p)]+[f"watch/{h['page']}/" for h in json.loads(_read("data/extras/editorial/holidays.json"))["holidays"] if h["page"]]+["confessional/"]+[p[len("extras/"):-len("index.html")] for p in _extras.WWHL_PAGES+_extras.DICT_PAGES]]
body="".join(f"<url><loc>{u}</loc>"+(f"<lastmod>{l}</lastmod>" if l else "")+(f"<changefreq>{c}</changefreq>" if c else "")+"</url>" for u,l,c in urls)
_write("sitemap.xml",f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n')
# service worker: per-build cache of every page, plus the shared CSS and JS, so taps between pages are instant (see src/sw/sw.js)
sw_pages=["/"]+[f"/{p}" for p in pages]+["/holiday-schedule","/premieres","/about","/widget","/developers"]
# SHARED is saved at install and required. Extras is not part of it (PLAN 7.2.6): its pages (LATER) and the files only
# they load (LAZY) are saved the first time a visitor asks for them, so nobody downloads Trip Atlas to read tonight's schedule.
# west.js is LAZY too: only a browser on Pacific time asks for it (src/ui/site.js).
sw_lazy=[f"/assets/{f}?v={BUILD}" for f in _extras.ASSETS+["west.js"]]
sw_shared=[f"/assets/{f}?v={BUILD}" for f in sorted(os.listdir("assets")) if f not in _extras.ASSETS+["west.js"]]
sw_later=["/"+p[:-len("index.html")] for p in _extras.PAGES]
_write("sw.js",_read("src/sw/sw.js").replace("__BUILD__",BUILD).replace("__PAGES__",json.dumps(sw_pages)).replace("__SHARED__",json.dumps(sw_shared)).replace("__LATER__",json.dumps(sw_later)).replace("__LAZY__",json.dumps(sw_lazy)))
_write("version.txt",BUILD)
print("built index.html + sitemap.xml", lm)
