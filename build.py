import json, os, re, subprocess, sys
# Staged build: everything is generated in a throwaway copy of the repo, checked as one bundle, and only then copied back.
# A failed or inconsistent build leaves the working tree exactly as it was, so a partial build can never be committed.
if not os.environ.get("CT_STAGE"):
  import shutil, tempfile, hashlib as _hl
  ROOT=os.getcwd()
  SKIP={".git","node_modules","__pycache__",".netlify","prefetch",".github","tests"}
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
    if f in old and open(a,"rb").read()==open(b,"rb").read(): continue
    os.makedirs(os.path.dirname(b) or ".",exist_ok=True); shutil.copy2(a,b+".tmp"); os.replace(b+".tmp",b)
  for f in sorted(old-new):  # pages the build removed (shows no longer active)
    os.remove(os.path.join(ROOT,f))
  shutil.rmtree(stage,ignore_errors=True)
  print("published the checked build")
  sys.exit(0)
# Record that every upcoming row matching Bravo's grid was checked against it (dated by the grid's read day; see reconcile.py).
_grid=os.path.join(os.environ.get("CT_ROOT",os.getcwd()),"prefetch","bravo-grid.json")
if os.path.exists(_grid): subprocess.run([sys.executable,"reconcile.py","--stamp","--grid",_grid])
if subprocess.run(['node','check.js']).returncode: sys.exit('build stopped: fix the freshness errors above')
t=open("template.html").read(); d=open("data.js").read()
# Build into a candidate file; index.html is only replaced once the prerender succeeds (see the end).
CAND=".index.build.html"
import hashlib
# build id: changes whenever the page or its data changes; open tabs and Home Screen apps compare it to /version.txt and reload
BUILD=hashlib.sha1((t+d+"".join(open(f).read() for f in ("build.py","prerender.py","showpages.py","history.py","aifiles.py","weekly.py","calfeed.py","holiday.py","widget.js","widget.tpl.html","developers.tpl.html","sw.tpl.js"))).encode()).hexdigest()[:12]
m=re.search(r'UPDATED\s*=\s*"(\d{4}-\d{2}-\d{2})"',d)
lm=m.group(1) if m else ""

# per-show pages (remove pages for shows that are no longer active)
old=[]
try: old=json.load(open("showpages.json"))
except Exception: pass
import showpages
# Sitemap dates (Dec 14, 2026): a page's <lastmod> moves only when what it says changed, by the same fingerprint that
# decides what Bing hears about (scripts/indexnow.py). Before, every page said "changed today" every morning, which teaches
# search engines to ignore the date. The last build's pages and sitemap are the record: nothing extra to keep.
sys.path.insert(0,"scripts"); import indexnow
def _seen(slug): return indexnow.fingerprint(open(slug+".html").read()) if os.path.exists(slug+".html") else None
_before={s:_seen(s) for s in set(old)|{"holiday-schedule"}}
try: _prev=dict(re.findall(r"<loc>https://clubhousetonight\.com/([^<]*)</loc><lastmod>([^<]+)</lastmod>",open("sitemap.xml").read()))
except OSError: _prev={}
pages=showpages.run()
dates=showpages.sitemap_dates(pages+["holiday-schedule"],_before,{s:_seen(s) for s in pages+["holiday-schedule"]},_prev,lm)
for p in old:
  for f in (p+".html", "weekly-"+p+".md"):
    if p not in pages and os.path.exists(f): os.remove(f)
# Slim what the browser downloads (data.js and template.html stay readable for editing):
# the page gets data.js as compact JSON, minus its comments and the fields only other pages use,
# and the CSS loses its comments. validate.py holds the page to a size budget.
PAGE_SKIP={"CAST","TBA_CHECK","SKIPS","PEACOCK_DROP"}  # show pages / checks only; the homepage script never reads them
names=re.findall(r'^const\s+([A-Z_][A-Z0-9_]*)\s*=',d,re.M)
slim=subprocess.run(["node","-e","const s=require('fs').readFileSync(0,'utf8');const n=JSON.parse(process.argv[1]);const o=new Function(s+';return {'+n.join(',')+'}')();process.stdout.write(n.map(k=>'const '+k+'='+JSON.stringify(o[k])+';').join('\\n'))",json.dumps([n for n in names if n not in PAGE_SKIP])],input=d,capture_output=True,text=True,check=True).stdout
import aifiles, html as _hh
# tonight's + tomorrow's lineup as the search snippet (aifiles.describe, made during showpages.run above)
_seo_desc=_hh.escape(aifiles.SEO_DESC or aifiles.SEO_LEAD)
_desc=_hh.escape(aifiles.DESC or "What's new on Bravo tonight and the next 7 nights: air times, WWHL guests and Peacock drops, updated every morning.")
t_page=re.sub(r'<style>(.*?)</style>',lambda m:'<style>'+re.sub(r'/\*.*?\*/','',m.group(1),flags=re.S)+'</style>',t,flags=re.S)
open(CAND,"w").write(t_page.replace("/*DATA*/",slim).replace("__BUILD__",BUILD).replace("__PAGES__",json.dumps(pages)).replace("__UPDATED__",lm).replace("__SEO_DESC__",_seo_desc).replace("__DESC__",_desc))

# widget setup page (code embedded from widget.js so it never drifts)
import html as _h
code=open("widget.js").read()
open("widget.html","w").write(open("widget.tpl.html").read().replace("/*WIDGET_CODE*/",_h.escape(code)))
# developers page (lists the per-show weekly Markdown files that exist this build)
wk=[("weekly.md","All shows")]+[(f"weekly-{p}.md",showpages.SHORT.get(p,p)) for p in pages if os.path.exists(f"weekly-{p}.md")]
links="".join(f'<a class="pill" href="/{f}">{_h.escape(n)}</a>' for f,n in wk)
open("developers.html","w").write(open("developers.tpl.html").read().replace("__WEEKLY__",links))
urls=[("https://clubhousetonight.com/",lm,"daily")]+[(f"https://clubhousetonight.com/{p}",dates[p],"daily") for p in pages]+[("https://clubhousetonight.com/holiday-schedule",dates["holiday-schedule"],"daily"),("https://clubhousetonight.com/about","",""),("https://clubhousetonight.com/widget","",""),("https://clubhousetonight.com/developers","","")]+[(f"https://clubhousetonight.com/extras/{x}","","") for x in ["","watch/","watch/christmas/","trips/","episodes/rhobh/season-1/","iconic/"]+[f"watch/{f['key']}/" for f in json.load(open("data/extras/franchises.json"))["franchises"]]]
body="".join(f"<url><loc>{u}</loc>"+(f"<lastmod>{l}</lastmod>" if l else "")+(f"<changefreq>{c}</changefreq>" if c else "")+"</url>" for u,l,c in urls)
open("sitemap.xml","w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n')
# service worker: per-build cache of every page so taps between pages are instant (see sw.tpl.js)
sw_pages=["/"]+[f"/{p}" for p in pages]+["/holiday-schedule","/about","/widget","/developers"]
open("sw.js","w").write(open("sw.tpl.js").read().replace("__BUILD__",BUILD).replace("__PAGES__",json.dumps(sw_pages)))
print("built index.html + sitemap.xml", lm)
import prerender, shutil
if prerender.chrome() is None:
  # No Chrome here: publish the plain page (it still renders with JavaScript) rather than block the daily update.
  # No Chrome here: reuse the last good pre-render (a day old at most) so search engines and no-JS readers never get an empty
  # schedule. The page still re-renders fresh data with JavaScript as usual.
  got=prerender.reuse_last(CAND)
  if not got:
    os.remove(CAND)
    sys.exit("build stopped: Chrome isn't installed here and there's no saved pre-render, so the page would ship with an empty schedule. Build on a machine with Chrome.")
  print("WARNING: Chrome not found; reused the saved pre-render"+(" (it matches this data)" if got=="fresh" else " from an earlier build: the baked HTML is out of date until a build with Chrome runs (the page still shows fresh data with JavaScript)"))
  os.replace(CAND,"index.html"); open("version.txt","w").write(BUILD)
elif prerender.run(CAND):
  os.replace(CAND,"index.html"); open("version.txt","w").write(BUILD)
else:
  os.remove(CAND)
  sys.exit("build stopped: Chrome is installed but the pre-render came back incomplete, so index.html was left unchanged. Fix the page script (it is probably throwing an error) and rebuild.")
