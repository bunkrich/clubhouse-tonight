"""Generate one static page per active show (e.g. /rhoslc, /wwhl) from data.js.
Run by build.py. Pages are plain HTML (no JS needed to read them) so search engines
index each show's schedule, Peacock drops and WWHL guests."""
import datetime as dt, html, json, re, subprocess

SITE = "https://clubhousetonight.com"


def load():
    js = r"""const fs=require('fs'),vm=require('vm');const c={};vm.createContext(c);
vm.runInContext(fs.readFileSync('data.js','utf8').replace(/^const /gm,'var '),c);
const o={};for(const k of Object.keys(c))o[k]=c[k];process.stdout.write(JSON.stringify(o));"""
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


def slug(s):
    return re.sub(r"(^-|-$)", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))


def e(s):
    return html.escape(str(s), quote=True)


def D(s):
    return dt.date.fromisoformat(s)


def nice(s, year=False):
    d = D(s)
    out = d.strftime("%a, %b ") + str(d.day)
    return out + (f", {d.year}" if year else "")


def t12(t):
    if not t:
        return "TBA"
    h, m = map(int, t.split(":"))
    return f"{h % 12 or 12}:{m:02d} {'PM' if h >= 12 else 'AM'}"


from zoneinfo import ZoneInfo  # required: never fall back to the server's own date

NY = ZoneInfo("America/New_York")


def today_ny():
    """A TV day: rolls over at 6 AM New York time (same as the homepage and widget)."""
    return (dt.datetime.now(NY) - dt.timedelta(hours=6)).date()


def at_ny(date, hhmm, minutes=0):
    """ISO timestamp (with ET offset) for a date + HH:MM, plus optional minutes."""
    h, m = map(int, (hhmm or "20:00").split(":"))
    return (dt.datetime.combine(D(date), dt.time(h, m), NY) + dt.timedelta(minutes=minutes)).isoformat()


def _lum(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def needs_ink(c1, c2):
    """Dark badge text when it has more contrast than white on the middle of the show's gradient (where the letters sit)."""
    mid = "#" + "".join(f"{(int(c1[i:i + 2], 16) + int(c2[i:i + 2], 16)) // 2:02x}" for i in (1, 3, 5))
    lm = _lum(mid)
    return (lm + .05) / (_lum("#160c02") + .05) > 1.05 / (lm + .05)


def runtime(ep):
    """Minutes, from Bravo's grid (9th field); default an hour."""
    try:
        return int(ep[8]) if len(ep) > 8 and ep[8] else 60
    except (TypeError, ValueError):
        return 60


def ep_window(ep):
    """(start, end) ISO timestamps with ET offset; untimed episodes run to the end of their day."""
    if not ep[1]:
        return at_ny(ep[0], "00:00"), at_ny(ep[0], "23:59")
    return at_ny(ep[0], ep[1]), at_ny(ep[0], ep[1], runtime(ep))


def ww_window(a):
    mins = int(a[3]) if len(a) > 3 and a[3] else 30
    return at_ny(a[1][:10], a[1][11:]), at_ny(a[1][:10], a[1][11:], mins)


def wwhl_airing(w, night):
    """[ep, "YYYY-MM-DD HH:MM", st] or None for a WWHL viewing night."""
    return (w.get("airings") or {}).get(night)


def at_time(t):
    """' at 8:00 PM ET', or ', time TBA' for an episode Bravo hasn't timed yet."""
    return f" at {t12(t)} ET" if t else ", time TBA"


def ep_phrase(x):
    """Plain-English name of an EPISODES row: 'Season 11, Episode 8 (“Surprise Surprise”)' or 'the Season 15 premiere'."""
    head = [p.strip() for p in x[3].split(" · ")]
    m = re.match(r"S(\d+) E(\d+)(?:[–-](\d+))?$", head[0])
    if m:
        sn, a, b = m.groups()
        out = f"Season {sn}, Episodes {a}–{b}" if b else f"Season {sn}, Episode {a}"
        t = head[1] if len(head) > 1 else ""
        return out + (f" (“{t}”)" if t and not t[0].islower() and not b else "")
    m = re.match(r"S(\d+) premiere", head[0])
    return f"the Season {m.group(1)} premiere" if m else "the next episode"


def wwhl_when(night, at):
    ad, t = at[:10], at[11:]
    if ad > night:
        return f"Late {D(night).strftime('%a')} · airs {D(ad).strftime('%a')} {t12(t)} ET"
    return f"{t12(t)} ET"


CSS = """:root{--bg:#07041a;--ink:#f7f3ff;--mut:#b9aed6;--dim:#9488b5;--line:rgba(255,255,255,.11);--glass:rgba(255,255,255,.055);--pea1:#ffe000;--pea2:#ffa800;
--font:system-ui,-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;--num:ui-rounded,"SF Pro Rounded",system-ui,-apple-system,sans-serif;--ease:cubic-bezier(.2,.7,.2,1)}
*,*::before,*::after{box-sizing:border-box}html{background:var(--bg);color-scheme:dark;padding-top:env(safe-area-inset-top);-webkit-text-size-adjust:100%;-webkit-tap-highlight-color:transparent}
body{margin:0;min-height:100vh;min-height:100dvh;color:var(--ink);background:var(--bg);font:16px/1.6 var(--font);-webkit-font-smoothing:antialiased}
/* every show page is lit in that show's own colours (from its Bravo key art) */
body::before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background:radial-gradient(46vmax 46vmax at 0% -6%,color-mix(in srgb,var(--c1) 34%,transparent),transparent 62%),radial-gradient(42vmax 42vmax at 104% 30%,color-mix(in srgb,var(--c2) 30%,transparent),transparent 62%),radial-gradient(40vmax 40vmax at 40% 112%,rgba(166,122,255,.16),transparent 62%),var(--bg)}
@supports not (color:color-mix(in srgb,red 50%,blue)){body::before{background:radial-gradient(46vmax 46vmax at 0% -6%,rgba(255,79,174,.26),transparent 62%),radial-gradient(42vmax 42vmax at 104% 30%,rgba(77,201,255,.16),transparent 62%),var(--bg)}}
a{color:inherit}:focus-visible{outline:2px solid var(--c1);outline-offset:2px}[hidden]{display:none!important}
.wrap{width:min(820px,100% - 2*max(16px,4vw,env(safe-area-inset-left),env(safe-area-inset-right)));margin-inline:auto}
.bar{position:sticky;top:0;z-index:5;background:rgba(7,4,26,.6);-webkit-backdrop-filter:blur(22px) saturate(170%);backdrop-filter:blur(22px) saturate(170%);border-bottom:1px solid var(--line)}
.bar .wrap{display:flex;align-items:center;justify-content:space-between;min-height:60px;gap:12px}
.brand{display:inline-flex;align-items:center;min-height:44px;font-weight:800;letter-spacing:-.025em;font-size:20px;text-decoration:none;white-space:nowrap}
.brand span{color:#ff4fae;background:linear-gradient(90deg,#ff4fae,#ffd25a);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
@media(max-width:360px){.brand{font-size:17px}.back{padding:0 8px!important;font-size:13px!important}}
.back{display:inline-flex;align-items:center;min-height:44px;font-size:14px;font-weight:650;color:var(--mut);text-decoration:none;padding:0 14px;border-radius:99px}.back:hover{background:rgba(255,255,255,.1);color:var(--ink)}
.hero{display:flex;gap:18px;align-items:center;margin:34px 0 8px}
.badge{flex:none;width:64px;height:64px;border-radius:18px;display:grid;place-items:center;font:800 17px/1 var(--font);letter-spacing:-.01em;color:#fff;text-shadow:0 1px 2px rgba(0,0,0,.4);background:linear-gradient(145deg,var(--c1),var(--c2));box-shadow:inset 0 1px 0 rgba(255,255,255,.45),inset 0 -10px 18px rgba(0,0,0,.18),0 0 0 1px rgba(255,255,255,.12),0 4px 18px -8px var(--c1)}
.badge.sm{font-size:13.5px}.badge.ink{color:#160c02;text-shadow:0 1px 0 rgba(255,255,255,.35)}
h1{font-size:clamp(27px,4.6vw,40px);line-height:1.1;letter-spacing:-.03em;margin:0;text-wrap:balance}h1 .fnm{display:block;margin-top:6px;font-size:15px;font-weight:650;letter-spacing:0;color:var(--mut)}
.lead{color:var(--mut);margin:8px 0 24px;font-size:16.5px;text-wrap:pretty}
.card{background:var(--glass);border:1px solid var(--line);border-radius:22px;padding:20px 22px;margin:0 0 14px;box-shadow:inset 0 1px 0 rgba(255,255,255,.14),0 12px 32px rgba(0,0,0,.28);-webkit-backdrop-filter:blur(22px) saturate(160%);backdrop-filter:blur(22px) saturate(160%)}
.card.next{border-color:color-mix(in srgb,var(--c1) 55%,transparent);background:linear-gradient(160deg,color-mix(in srgb,var(--c1) 16%,transparent),var(--glass) 60%);box-shadow:inset 0 1px 0 rgba(255,255,255,.16),0 0 32px -18px var(--c1),0 12px 32px rgba(0,0,0,.28)}
h2{font-size:19px;margin:0 0 10px;letter-spacing:-.015em}
.k{font-size:12.5px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;color:var(--c1)}
.next .when{font:800 23px/1.25 var(--num);letter-spacing:-.02em;margin:4px 0}.next .ttl{font-weight:700;line-height:1.35;margin-top:4px}
.mut{color:var(--mut)}p{margin:0 0 8px}
.lead b{color:var(--ink);font-weight:700}.lead{line-height:1.45}.lead .slot{display:block;margin-top:8px;font-size:14.5px;color:var(--dim)}
.faq details{border-top:1px solid var(--line)}.faq details:first-of-type{border-top:0}
.faq summary{list-style:none;cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:48px;padding:6px 0;font-weight:700;font-size:15.5px}
.faq summary::-webkit-details-marker{display:none}.faq summary::after{content:"+";flex:none;font:600 22px/1 var(--num);color:var(--c1);transition:transform .2s var(--ease)}
.faq details[open] summary::after{transform:rotate(45deg)}.faq details p{color:var(--mut);margin:0 0 12px;font-size:15px;text-wrap:pretty}
.foot .cta{margin-top:14px}
.drawer summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:8px;min-height:44px;border-top:1px solid var(--line);font-weight:700;font-size:14.5px;color:var(--ink)}
.drawer summary::-webkit-details-marker{display:none}.drawer summary::after{content:"+";color:var(--c1);font:600 20px/1 var(--num);transition:transform .2s var(--ease)}
.drawer[open] summary::after{transform:rotate(45deg)}.drawer ul.eps li:first-child{border-top:1px solid var(--line)}
.ep.pl{display:grid;grid-template-columns:1fr auto;gap:2px 14px;align-items:start}.ep.pl .pli{margin:-6px 0}
.pli{position:relative;display:inline-grid;place-items:center;width:34px;height:34px;border-radius:50%;color:var(--pea1);background:rgba(255,224,0,.12);box-shadow:inset 0 0 0 1px rgba(255,224,0,.32);text-decoration:none;transition:background .2s,color .2s}
.pli::after{content:"";position:absolute;inset:-5px}.pli:hover,.pli:focus-visible{background:linear-gradient(135deg,var(--pea1),var(--pea2));color:#1a1200}
.pli svg{width:12px;height:12px;fill:currentColor;margin-left:2px}
.src{font-size:13.5px;margin:8px 0 0}.src a{color:var(--mut);text-underline-offset:3px}
.gap{margin:12px 0 0;padding-top:12px;border-top:1px solid var(--line);font-size:14.5px}.gap a{color:var(--ink);font-weight:700;text-decoration-color:var(--c1);text-underline-offset:3px}
ul.eps{list-style:none;margin:0;padding:0}ul.eps li{display:grid;grid-template-columns:128px 1fr;gap:4px 14px;padding:12px 0;border-top:1px solid var(--line)}ul.eps li:first-child{border-top:0}
.dt{font-weight:700;font-size:14px}.dt span{display:block;color:#ffd25a;font:700 14px/1.4 var(--num)}
.ep b{display:block}.ep .syn{color:var(--mut);font-size:14px;text-wrap:pretty}
@media(max-width:560px){ul.eps li{grid-template-columns:1fr}.hero{gap:14px;margin-top:26px}.badge{width:56px;height:56px;border-radius:16px;font-size:15px}.card{padding:18px}}
.pk{position:relative;display:inline-flex;align-items:center;gap:6px;min-height:36px;margin-top:8px;padding:0 14px;border-radius:99px;font-size:13px;font-weight:800;text-decoration:none;background:rgba(255,255,255,.08);border:1px solid var(--line)}a.pk::after{content:"";position:absolute;inset:-4px -2px}/* 44px tap target */
.pk.pko{color:var(--pea1);background:rgba(255,224,0,.10);border:1px solid rgba(255,224,0,.38)}.pk.pko:hover,.pk.pko:focus-visible{color:#1a1200;background:linear-gradient(90deg,var(--pea1),var(--pea2));border-color:transparent}
.pk.live{color:#1a1200;background:linear-gradient(90deg,var(--pea1),var(--pea2));border:0;box-shadow:0 0 16px -4px var(--pea2)}
.tag{display:inline-block;font-size:11.5px;font-weight:800;padding:2px 8px;border-radius:99px;background:rgba(255,255,255,.1);color:var(--mut);margin-left:6px;vertical-align:1px}
.shows{display:flex;flex-wrap:wrap;gap:8px}.shows a{display:inline-flex;align-items:center;gap:7px;min-height:44px;padding:0 14px;border-radius:99px;background:rgba(255,255,255,.07);border:1px solid var(--line);font-size:14px;font-weight:700;text-decoration:none;transition:border-color .2s,box-shadow .2s}
.shows a::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--c1);box-shadow:0 0 5px -1px var(--c1)}
.shows a:hover{border-color:var(--c1);box-shadow:0 0 16px -6px var(--c1)}
.cta{display:inline-flex;align-items:center;min-height:44px;margin-top:6px;padding:0 20px;border-radius:99px;background:linear-gradient(90deg,#ff4fae,#ffd25a);color:#140b24;font-weight:800;text-decoration:none;}
footer{padding:22px 0 calc(48px + env(safe-area-inset-bottom));color:var(--dim);font-size:13px}footer a{color:var(--mut)}
/* wide screens (Dec 3): episodes on the left, cast / After Show / Quick Answers / more shows on the right; phones keep one column in the same order */
@media(min-width:1100px){.wrap{width:min(1240px,100% - 2*max(32px,4vw,env(safe-area-inset-left),env(safe-area-inset-right)))}.cols{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:0 18px;align-items:start}.hero{margin-top:42px}.lead{max-width:62ch}}
@media(min-width:1700px){.wrap{width:min(1440px,100% - 8vw)}}
@media (color-gamut:p3){@supports (color:oklch(from red l c h)){.badge{background:linear-gradient(145deg,oklch(from var(--c1) l calc(c * 1.22) h),oklch(from var(--c2) l calc(c * 1.18) h))}}}
@supports (animation-timeline:view()){@media (prefers-reduced-motion:no-preference){.card{animation:rise linear both;animation-timeline:view();animation-range:entry 0% entry 35%}@keyframes rise{from{opacity:0;transform:translateY(20px)}to{opacity:1;transform:none}}}}
@view-transition{navigation:auto}
::view-transition-old(root),::view-transition-new(root){animation-duration:.14s}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}"""

FAST = r'''<script type="speculationrules">{"prerender":[{"where":{"and":[{"href_matches":"/*"},{"not":{"href_matches":"/me"}},{"not":{"href_matches":"/*\\.*"}}]},"eagerness":"moderate"}]}</script>
<script>/* app-speed: instant page changes from a per-build cache (sw.js); reload once when a new build takes over */
if("serviceWorker"in navigator&&(location.protocol==="https:"||location.hostname==="localhost"||location.hostname==="127.0.0.1")){const had=!!navigator.serviceWorker.controller;
navigator.serviceWorker.addEventListener("message",e=>{if(e.data&&e.data.type==="ct-build"&&had){try{if(sessionStorage.getItem("ctSwFor")===e.data.build)return;sessionStorage.setItem("ctSwFor",e.data.build)}catch(x){return}location.reload()}});
const go=()=>navigator.serviceWorker.register("/sw.js").catch(()=>{});document.readyState==="complete"?go():addEventListener("load",go,{once:true})}</script>'''

TRACK = FAST + """<script>(()=>{let me=false;try{me=!!localStorage.getItem("umami.disabled")}catch(e){}
const LIVE=["clubhousetonight.com","www.clubhousetonight.com"].includes(location.hostname);if(me||!LIVE)return;
const load=()=>{const c=document.createElement("script");c.defer=true;c.src="https://static.cloudflareinsights.com/beacon.min.js";c.dataset.cfBeacon=JSON.stringify({token:"e327c2f1f9b24f13bec12fed2dfbdeb0"});document.head.appendChild(c);
const s=document.createElement("script");s.defer=true;s.src="https://cloud.umami.is/script.js";s.dataset.websiteId="cfb9dce1-a6ac-41b5-8f97-0c982d277fe9";s.dataset.domains="clubhousetonight.com,www.clubhousetonight.com";document.head.appendChild(s)};
/* a page prerendered for an instant tap only counts as a visit once it is actually shown */
if(document.prerendering)document.addEventListener("prerenderingchange",load,{once:true});else load();
const t=(n,d)=>{try{window.umami&&umami.track(n,d)}catch(e){}};
document.addEventListener("click",ev=>{const a=ev.target.closest("a");if(!a)return;const sh=document.body.dataset.show;
if(a.classList.contains("pk")||a.classList.contains("pli"))t("peacock",{show:sh,area:"show_page"});else if(a.closest(".shows"))t("show_page_nav",{from:sh,to:a.textContent.trim()});});})();</script>"""


PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m7 4 13 8-13 8z"/></svg>'

# Show pages are rebuilt once a day: once the featured airing has ended, roll the card on to the next one.
ROLL = """<script>(()=>{const C=[...document.querySelectorAll(".card.next[data-end]")];if(!C.length)return;
const roll=()=>{const n=Date.now();let cur=C.find(c=>Date.parse(c.dataset.end)>n);C.forEach(c=>{c.hidden=c!==cur});
if(!cur){cur=C[C.length-1];cur.hidden=false;const k=cur.querySelector(".k");if(k)k.textContent="Latest episode \u00b7 aired"}
else if(Date.parse(cur.dataset.start)<=n){const k=cur.querySelector(".k");if(k)k.textContent="On now"}
const A=document.getElementById("ans");if(A&&cur.dataset.ans){if(Date.parse(cur.dataset.end)>n)A.innerHTML=Date.parse(cur.dataset.start)<=n?cur.dataset.ans.replace(/^<b>(Next new episode|Season premiere|Next WWHL)/,"<b>On now"):cur.dataset.ans;else A.textContent="No new episode listed yet. This page updates every morning."}
document.querySelectorAll("li[data-key]").forEach(li=>{li.hidden=(!!li.dataset.end&&Date.parse(li.dataset.end)<=n)||li.dataset.key===cur.dataset.key});
document.querySelectorAll("ul.roll").forEach(u=>{u.closest(".card").hidden=![...u.children].some(li=>!li.hidden)})};
roll();document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible")roll()});setInterval(roll,60000)})();</script>"""


TITLE_MAX = 62   # Google cuts a title at about this many characters


def first_fit(titles):
    return next((t for t in titles if len(t) <= TITLE_MAX), titles[-1])


def page_title(label, wrapped=""):
    """A show page's <title>, in the words people search (Search Console, Dec 14, 2026). It is the same every day and
    never says a new episode is on tonight: Google can show a title days after it read the page. The Housewives are
    looked up as "is RHONY on tonight", the other shows as "what night / what time is Southern Charm on".
    wrapped: the season number when the season has ended and nothing new is scheduled."""
    if wrapped:
        return first_fit([f"When Is {label} Back? Season {wrapped} Episodes & Peacock", f"{label} – Season {wrapped} Episodes & Peacock", f"{label} – Episodes & Peacock"])
    if label.startswith("RH"):
        return first_fit([f"Is {label} On Tonight? Next New Episode, Time & Peacock", f"{label} – Next Episode & Peacock"])
    return first_fit([f"What Night & Time Is {label} On? Next Episode & Peacock", f"{label} – Next Episode, Night & Time", f"{label} – Next Episode & Peacock",
                      f"{label} – Episodes & Peacock"])


def wwhl_title(nights, today):
    """nights: the dates still to come. "Tonight" only on a day with a show, "This Week" only with one in the next 7 days."""
    days = [(D(d) - today).days for d in nights]
    if 0 in days:
        return "WWHL Guests Tonight & This Week: Watch What Happens Live"
    if any(0 < n < 7 for n in days):
        return "WWHL Guests This Week: Watch What Happens Live Schedule"
    return "WWHL Guests & Schedule: Watch What Happens Live"


SHORT = {}  # page slug -> data.js show name ("RHOP", "Below Deck"); filled by run(), used by weekly.py and build.py


def run():
    c = load()
    today = today_ny()
    tstr = today.isoformat()
    import history
    arch = history.update(c, tstr)  # copies aired rows into history.json before data.js drops them
    full = c.get("FULL", {})
    shows_meta = c.get("SHOWS", {})
    fn = lambda s: full.get(s, s)

    active = []
    for s in [x[2] for x in c["EPISODES"]] + [s[1] for g in c["GRID"] for s in g[1]] + [p.get("show") for p in c["PREMIERES"] if p.get("show")]:
        if s and s not in active:
            active.append(s)
    active.append("WWHL")
    # A show page is permanent once it exists (SEO, Dec 4): when a season wraps the page stays up in a
    # "between seasons" state instead of turning into a 404, so the ranking it built carries into next season.
    # Sources: every show in the episode archive, plus every page an earlier build published.
    onair = list(active)
    known = {slug(n): n for n in list(shows_meta) + list(full) + [r[2] for r in arch["episodes"]]}
    try:
        published = json.load(open("showpages.json"))
    except (OSError, ValueError):
        published = []
    for s in [r[2] for r in arch["episodes"]] + [known.get(p) for p in published]:
        if s and s not in active:
            active.append(s)
    page_names = {}

    def colours(s):
        m = shows_meta.get(s)
        return (m[0], m[1], m[2]) if m else (re.sub(r"[^A-Z]", "", s)[:3] or s[:2].upper(), "#7b6be0", "#3f2f9c")

    def cvars(s):
        _, c1, c2 = colours(s)
        return f"--c1:{c1};--c2:{c2}"

    def badge(s):
        code, c1, c2 = colours(s)
        cls = (" ink" if needs_ink(c1, c2) else "") + (" sm" if len(code) > 3 else "")
        return f'<span class="badge{cls}" aria-hidden="true">{e(code)}</span>'

    def peacock_url(s):
        if s == "WWHL":
            return c["WWHL"].get("peacock", "")
        m = shows_meta.get(s)
        return m[4] if m and len(m) > 4 else ""

    def streaming(ep):
        return len(ep) > 6 and ep[6] == "streaming"

    def drop_of(ep):
        if streaming(ep):
            return ep[0]
        return ep[6] if len(ep) > 6 and ep[6] else (D(ep[0]) + dt.timedelta(days=1)).isoformat()

    def is_live(drop):
        now = dt.datetime.now(NY)
        return drop < tstr or (drop == tstr and now.hour >= 6)

    def ep_li(ep, past, quiet=False):
        drop = drop_of(ep)
        url = (ep[7] if len(ep) > 7 and ep[7] else "") or peacock_url(ep[2])
        live = is_live(drop)
        btn = ""
        syn = f'<div class="syn">{e(ep[5])}</div>' if len(ep) > 5 and ep[5] else ""
        if quiet and url and (live or streaming(ep)):
            # season lists: every aired episode gets the same outline pill, same spot (design rule: one look per job)
            label = f"Watch {ep[3].split(' · ')[0]} on Peacock"
            btn = f'<a class="pk pko" href="{e(url)}" aria-label="{e(label)}">▶ Watch on Peacock</a>'
        elif url and streaming(ep):
            btn = f'<a class="pk live" href="{e(url)}">▶ Already on Peacock</a>'
        elif url:
            btn = (f'<a class="pk live" href="{e(url)}">▶ Watch on Peacock</a>' if live
                   else f'<a class="pk" href="{e(url)}">Peacock · {e(D(drop).strftime("%a"))} 6 AM</a>')
        status = {"li": "Listing", "rep": "Reported", "chk": "Unconfirmed"}.get(ep[4], "")
        tag = f'<span class="tag">{status}</span>' if status and not past else ""
        # an aired episode with no confirmed time just shows its date (never "TBA" for something that already aired)
        tm = f'<span>{e(t12(ep[1]))}</span>' if ep[1] or not past else ""
        return f'<li><div class="dt">{e(nice(ep[0]))}{tm}</div><div class="ep"><b>{e(ep[3])}{tag}</b>{syn}{btn}</div></li>'

    def plain(x):
        """An archived row as the season list shows it: 'S E · title' without dated notes ('back after a break')."""
        parts = x[3].split(" · ")
        keep = parts[:2] if len(parts) > 1 and parts[1][:1] and not parts[1][0].islower() else parts[:1]
        return list(x[:3]) + [" · ".join(keep)] + list(x[4:])

    def ep_list(rows, shown=4, what="episodes"):
        """The newest few rows, then the rest in a drawer (still in the HTML, so search engines read them)."""
        # every aired row uses the same outline pill; solid gold is kept for the single next-episode card
        out = f'<ul class="eps">{"".join(ep_li(plain(x), True, True) for x in rows[:shown])}</ul>'
        if rows[shown:]:
            out += (f'<details class="drawer"><summary>{len(rows) - shown} earlier {what}</summary>'
                    f'<ul class="eps">{"".join(ep_li(plain(x), True, True) for x in rows[shown:])}</ul></details>')
        return out

    def cast_of(s, season):
        """(sentence, names, source URL) for the show's current season, from CAST in data.js; None if not listed."""
        cd = (c.get("CAST") or {}).get(s)
        if not cd or not season or str(cd.get("season")) != str(season):
            return None
        roles = cd.get("roles") or {}
        join = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
        main = [f"{roles[n]} {n}" if n in roles else n for n in cd["cast"]]
        new = cd.get("newcomer") or []
        main += [("newcomers " if len(new) > 1 else "newcomer ") + join(new)] if new else []
        line = join(main)
        fr = cd.get("friends") or []
        if fr:
            line += (", with friends " if len(fr) > 1 else ", with friend ") + join(fr)
        return line, cd["cast"] + new + fr, cd["src"]

    def faq_html(qa):
        return ('<section class="card faq"><h2>Quick Answers</h2>'
                + "".join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in qa) + '</section>') if qa else ""

    def skip_line(s):
        """'No new RHOP on Sun, Dec 27 (holiday break) · back Sun, Jan 3', from SKIPS in data.js, plus the holiday page link in season."""
        soon = (today + dt.timedelta(days=21)).isoformat()
        out = []
        for k in sorted(x for x in (c.get("SKIPS") or []) if x[1] == s and tstr <= x[0] <= soon):
            nxt = next((x for x in sorted(c["EPISODES"], key=lambda x: x[0]) if x[2] == s and x[0] > k[0]), None)
            out.append(f"No new episode {'tonight' if k[0] == tstr else e(nice(k[0]))} ({e(k[2])})"
                       + (f" · back {e(nice(nxt[0]))}" if nxt else " · next episode not listed yet") + ".")
        if dt.date(today.year, 12, 1) <= today or today <= dt.date(today.year, 1, 3):
            out.append('<a href="/holiday-schedule">Christmas &amp; New Year\'s schedule</a>')
        return " ".join(out)

    pages = []
    for s in active:
        sl = slug(s)
        name = fn(s)
        eps = [x for x in c["EPISODES"] if x[2] == s]
        now_iso = dt.datetime.now(NY).isoformat()
        is_up = lambda x: dt.datetime.fromisoformat(ep_window(x)[1]) > dt.datetime.fromisoformat(now_iso)
        up = sorted([x for x in eps if is_up(x)], key=lambda x: (x[0], x[1]))
        nowdt_ = dt.datetime.fromisoformat(now_iso)
        # three separate answers: what airs this TV night, the next broadcast still to come (up[0]), and the next Peacock drop
        tonight = sorted([x for x in eps if x[0] == tstr], key=lambda x: x[1] or "")
        drops = sorted([x for x in eps if not (len(x) > 6 and x[6] == "streaming")
                        and dt.datetime.fromisoformat(at_ny(x[6] if len(x) > 6 and x[6] else (D(x[0]) + dt.timedelta(days=1)).isoformat(), "06:00")) > nowdt_],
                       key=lambda x: (x[6] if len(x) > 6 and x[6] else (D(x[0]) + dt.timedelta(days=1)).isoformat(), x[0], x[1] or ""))
        past = sorted([x for x in eps if not is_up(x)], key=lambda x: (x[0], x[1]), reverse=True)
        season = ""
        for x in (up + past):
            m = re.search(r"\bS(\d+)\b", x[3])
            if m:
                season = m.group(1)
                break
        if not season:  # between seasons: the newest season in the archive
            seasons = [int(m.group(1)) for r in arch["episodes"] if r[2] == s for m in [re.match(r"S(\d+) E", r[3])] if m]
            season = str(max(seasons)) if seasons else ""
        off_air = s not in onair
        slots =[(g[0], sl_[0]) for g in c["GRID"] for sl_ in g[1] if sl_[1] == s and "After Show" not in sl_[2]]
        days_full = {"Sun": "Sundays", "Mon": "Mondays", "Tue": "Tuesdays", "Wed": "Wednesdays", "Thu": "Thursdays", "Fri": "Fridays", "Sat": "Saturdays"}
        sections = []

        if s == "WWHL":
            w = c["WWHL"]
            since = (today - dt.timedelta(days=8)).isoformat()
            nights = sorted(set([d for d in w.get("guests", {}) if d >= since] + [d for d in (w.get("airings") or {}) if d >= since]))
            lead = "Bravo moves WWHL around night to night, sometimes past midnight, so every time here is copied from Bravo's own schedule."
            offs = [o for o in w.get("off", []) if o[1] >= tstr]
            nowdt = dt.datetime.now(NY)
            upn = [d for d in nights if wwhl_airing(w, d) and dt.datetime.fromisoformat(ww_window(wwhl_airing(w, d))[1]) > nowdt]

            def ww_when_txt(d):
                a = wwhl_airing(w, d)
                if a[1][:10] > d:
                    return f"late {D(d).strftime('%a')} night, {D(a[1][:10]).strftime('%a')} {t12(a[1][11:])} ET"
                return f"{'tonight' if d == tstr else nice(d)} at {t12(a[1][11:])} ET"

            def ww_ans(d):
                """The one-line answer at the top of the page for a WWHL night (rolls forward with the cards)."""
                g = w.get("guests", {}).get(d)
                src = "" if not g or g[1] == "ok" else " (from TV listings)"
                return f"<b>Next WWHL: {e(ww_when_txt(d))}</b> · " + (f"guests {e(g[0])}{src}." if g else "guests not announced yet.")

            def card(d, label, hidden=False):
                a = wwhl_airing(w, d)
                g = w.get("guests", {}).get(d)
                start, end = ww_window(a)
                gw = {"li": "Listing", "rep": "Reported", "chk": "Unconfirmed"}.get(g[1], "") if g else ""
                who = (f"Guests: {e(g[0])}" + (f'<span class="tag">{gw}</span>' if gw else "")) if g else "Guests not announced yet"
                return (f'<section class="card next" data-key="{e(d)}" data-start="{e(start)}" data-end="{e(end)}" data-ans="{e(ww_ans(d))}"{" hidden" if hidden else ""}><div class="k">{e(label)}</div>'
                        f'<div class="when">{e(nice(d))} · {e(wwhl_when(d, a[1]).replace("Late " + D(d).strftime("%a") + " · ", "late night, "))}</div><div class="ttl">{who}</div>'
                        f'<p class="mut">Episode {e(a[0])} · on Peacock {e(nice((D(d) + dt.timedelta(days=1)).isoformat()))} at 6:00 AM ET.</p></section>')
            if upn:
                sections.append(card(upn[0], "Tonight's episode" if upn[0] == tstr else "Next episode"))
                for d2 in upn[1:]:
                    sections.append(card(d2, "Next episode", hidden=True))
            elif offs:
                sections.append(f'<section class="card next"><div class="k">Next episode</div><div class="ttl">{e(offs[0][2])}</div><p class="mut">Through {e(nice(offs[0][1]))}.</p></section>')
            if nights:
                def li(d):
                    a = wwhl_airing(w, d)
                    g = w.get("guests", {}).get(d)
                    tm = e(wwhl_when(d, a[1])) if a else "Time not tracked"
                    live = is_live((D(d) + dt.timedelta(days=1)).isoformat())
                    icon = (f'<a class="pk pko" href="{e(w.get("peacock"))}" aria-label="{e("Watch the " + nice(d) + " WWHL on Peacock")}">▶ Watch on Peacock</a>'
                            if live and w.get("peacock") else "")
                    body = (f'<b>{e(g[0]) if g else "Guests not announced yet"}</b>' + (f'<div class="syn">Episode {e(a[0])}</div>' if a else ""))
                    # the list never repeats the card above: tonight's row starts hidden, and the roll script swaps it as the card rolls on
                    key = f' data-key="{e(d)}"' + (" hidden" if upn and d == upn[0] else "") if d in upn else ""
                    return (f'<li{key}><div class="dt">{e(nice(d))}<span>{tm}</span></div>'
                            + f'<div class="ep">{body}{icon}</div></li>')
                sections.append(f'<section class="card"><h2>WWHL Nights &amp; Guests</h2><ul class="eps">{"".join(li(d) for d in [x for x in nights if x >= tstr] + sorted([x for x in nights if x < tstr], reverse=True))}</ul></section>')
            # older nights from the archive: who was on, newest first
            older = [d for d in sorted(arch["wwhl"], reverse=True) if d < since and arch["wwhl"][d].get("guests")]
            if older:
                def old_li(d):
                    n = arch["wwhl"][d]
                    tm = e(wwhl_when(d, n["at"])) if n.get("at") else ""
                    return (f'<li><div class="dt">{e(nice(d, D(d).year != today.year))}<span>{tm}</span></div><div class="ep"><b>{e(n["guests"])}</b>'
                            + (f'<div class="syn">Episode {e(n["ep"])}</div>' if n.get("ep") else "") + '</div></li>')
                body = f'<ul class="eps">{"".join(old_li(d) for d in older[:5])}</ul>'
                if older[5:]:
                    body += f'<details class="drawer"><summary>{len(older) - 5} earlier nights</summary><ul class="eps">{"".join(old_li(d) for d in older[5:])}</ul></details>'
                pk = w.get("peacock")
                sections.append('<section class="card"><h2>Earlier WWHL Guests</h2>' + body
                                + (f'<p class="gap">Past episodes are <a href="{e(pk)}">streaming on Peacock</a>.</p>' if pk else "") + '</section>')
            if offs:
                sections.append('<section class="card side"><h2>Weeks Off</h2>' + "".join(f'<p>{e(nice(o[0]))} – {e(nice(o[1]))}: {e(o[2])}</p>' for o in offs) + '</section>')
            answer = ww_ans(upn[0]) if upn else "No new WWHL on the schedule right now."
            lead = f'<span id="ans">{answer}</span>' + (f'<span class="slot">{e(lead)}</span>' if lead else "")
            qa = []
            if upn:
                g0 = w.get("guests", {}).get(upn[0])
                qa.append(("Who's on WWHL tonight?" if upn[0] == tstr else "Who's on the next WWHL?",
                           (f"{g0[0]}, on {nice(upn[0])}" + ("." if g0[1] == "ok" else ", per TV listings (Bravo hasn't confirmed yet).") if g0 else f"Bravo hasn't announced guests for {nice(upn[0])} yet. This page updates every morning.")))
            if upn:
                a0 = wwhl_airing(w, upn[0])
                qa.append(("What time is WWHL on tonight?" if upn[0] == tstr else "What time is the next WWHL?",
                           f"Episode {a0[0]} airs {ww_when_txt(upn[0])} on Bravo. The time changes night to night, and some episodes air after midnight; "
                           "every time here is copied from Bravo's own schedule."))
            else:
                qa.append(("What time is WWHL on tonight?", "It changes night to night, and some episodes air after midnight. Every time on this page is copied from Bravo's own schedule, in Eastern time."))
            qa.append(("When does WWHL come out on Peacock?", "Each episode streams on Peacock the next morning at 6:00 AM ET."))
            title = wwhl_title(upn, today)
            # this week's guests by name: the next 7 days, each night once, per Bravo or TV listings
            week = [(d, w["guests"][d]) for d in upn if d in w.get("guests", {}) and (D(d) - today).days < 7]
            if week:
                per = "Bravo" if all(g[1] == "ok" for _, g in week) else "TV listings" if all(g[1] != "ok" for _, g in week) else "Bravo and TV listings"
                qa.insert(1, ("Who are the WWHL guests this week?", "; ".join(f"{nice(d)}: {g[0]}" for d, g in week) + f". Guests are from {per}, and can change."))
            # The description stays true whenever Google shows it (it can be a week after it read the page): this week's
            # guests by name are on the page itself, in the answer above, not in the search result.
            if upn:
                desc = "Who's on Watch What Happens Live this week: every guest Bravo has announced, each air time and Peacock drop, checked every morning."
            else:
                desc = "No new WWHL on the schedule right now. Who's on Watch What Happens Live, every air time and Peacock drop, updated daily."
        else:
            when_bits = []
            if slots:
                when_bits.append(" and ".join(f"{days_full[d]} at {t12(t)}" for d, t in slots) + " on Bravo")
            lead = (f"Season\u00a0{season}" + (" · " if when_bits else "") if season else "") + (when_bits[0].replace(" on Bravo", " ET") if when_bits else ("" if season else "On Bravo")) + "."
            if off_air:
                lead = ""  # the answer line already names the season
            answers = []
            def next_card(n, label, hidden=False):
                drop = drop_of(n)
                url = (n[7] if len(n) > 7 and n[7] else "") or peacock_url(s)
                syn = f'<p class="mut">{e(n[5])}</p>' if len(n) > 5 and n[5] else ""
                if streaming(n):
                    pk = '<p class="mut">Already streaming on Peacock.</p>' + (f'<a class="pk live" href="{e(url)}">▶ Watch on Peacock</a>' if url else "")
                else:
                    # the answer line above and the button already say when it hits Peacock; spell it out only when there's no button
                    pk = (f'<a class="pk" href="{e(url)}">Peacock · {e(D(drop).strftime("%a"))} 6 AM</a>' if url
                          else f'<p class="mut">On Peacock {e(nice(drop))} at 6:00 AM ET.</p>')
                st, en = ep_window(n)
                if not n[1]:
                    st = en  # no confirmed clock: never show "On now" for it
                when_ = ("tonight" if n[0] == tstr else nice(n[0])) + at_time(n[1])
                when_card = ("Tonight" if n[0] == tstr else nice(n[0])) + (f" · {t12(n[1])} ET" if n[1] else " · time TBA")
                st_word = {"li": "Listing", "rep": "Reported", "chk": "Unconfirmed"}.get(n[4], "")
                st_tag = f'<span class="tag">{st_word}</span>' if st_word else ""
                what = "Season premiere" if ep_phrase(n).endswith("premiere") else "Next new episode"
                ans = (f"<b>{what}: {e(when_)}</b> on Bravo · "
                       + ("already streaming on Peacock." if streaming(n) else f"streaming on Peacock {e('tomorrow' if n[0] == tstr else nice(drop))} at 6 AM."))
                answers.append(ans)
                attrs = f' data-key="{e(n[0] + n[1])}" data-start="{e(st)}" data-end="{e(en)}" data-ans="{e(ans)}"' + (" hidden" if hidden else "")
                return (f'<section class="card next"{attrs}><div class="k">{e(label)}</div>'
                        f'<div class="when">{e(when_card)}</div><div class="ttl">{e(n[3])}{st_tag}</div>{syn}{pk}</section>')
            if up:
                sections.append(next_card(up[0], "Tonight's new episode" if up[0][0] == tstr else "Next new episode"))
                for n2 in up[1:]:
                    sections.append(next_card(n2, "Next new episode", hidden=True))
            if answers:
                ans0 = answers[0]
            elif drops:
                d0 = drops[0]
                ans0 = (f"<b>Latest episode: {e(ep_phrase(d0))}</b> aired {e('tonight' if d0[0] == tstr else nice(d0[0]))} · "
                        f"streaming on Peacock {e(nice(drop_of(d0)))} at 6 AM.")
            elif off_air and season:
                last = max((r[0] for r in arch["episodes"] if r[2] == s and re.match(rf"S{season} E", r[3])), default="")
                ans0 = (f"<b>Season {e(season)} has wrapped</b>" + (f" · the last episode aired {e(nice(last, True))}" if last else "")
                        + ". No new season is on Bravo's schedule yet; this page updates the morning one is announced.")
            else:
                ans0 = f"No new {e(s if s != name else name)} episodes on the schedule right now."
            skip_txt = skip_line(s)
            lead = ('<span id="ans">' + ans0 + "</span>" + (f'<span class="slot">{e(lead)}</span>' if lead else "")
                    + (f'<span class="slot">{skip_txt}</span>' if skip_txt else ""))
            prem = [p for p in c["PREMIERES"] if p.get("show") == s and p["date"] >= tstr]
            for p in prem:
                eplist = "".join(f'<li><div class="dt">{e(x[0])}</div><div class="ep"><b>{e(x[1])}</b></div></li>' for x in p.get("eps", []))
                sections.append(f'<section class="card"><h2>Premiere: {e(p["title"])}</h2><p><b>{e(nice(p["date"], True))}</b> · {e(p.get("when", ""))}</p>' + (f'<ul class="eps">{eplist}</ul>' if eplist else "") + '</section>')
            if off_air:  # what's known about the next season, from RADAR in data.js (same source tags as the homepage)
                for r in c.get("RADAR", []):
                    if r[0].startswith(s + " S") or r[0].startswith(name + " S"):
                        tag = {"rep": "Reported", "chk": "Unconfirmed"}.get(r[2], "")
                        sections.append(f'<section class="card"><h2>Next Season</h2><p><b>{e(r[0])}</b>: {e(r[1])}'
                                        + (f'<span class="tag">{tag}</span>' if tag else "")
                                        + f'</p><p class="mut src"><a href="{e(r[3])}">Source</a></p></section>')
            if up[1:]:
                # the first item is the episode the card above rolls on to once tonight's airing ends; the roll script hides it then
                items = "".join(ep_li(x, False).replace("<li>", f'<li data-key="{e(x[0] + x[1])}" data-end="{e(ep_window(x)[1])}">', 1) for x in up[1:])
                sections.append(f'<section class="card"><h2>Coming Up</h2><ul class="eps roll">{items}</ul></section>')
            # every aired episode of this season: the archive (history.json) plus anything that aired since this morning's build
            seen = {}
            for x in [r for r in arch["episodes"] if r[2] == s and season and re.match(rf"S{season} E", r[3])] + past:
                k = history.key(x)
                seen[k] = history.merge_row(seen[k], x) if k in seen else list(x)
            aired = sorted(seen.values(), key=lambda x: (x[0], x[1] or ""), reverse=True)
            this_season = season and aired and all(re.match(rf"S{season} E", x[3]) for x in aired)
            if aired:
                nums = [int(m.group(1)) for x in aired for m in [re.match(rf"S{season} E(\d+)", x[3])] if m]
                gap = ""
                if this_season and nums and min(nums) > 1 and peacock_url(s):
                    first = min(nums) - 1
                    gap = (f'<p class="gap">Episode{"s 1–" if first > 1 else " "}{first if first > 1 else 1} '
                           f'{"are" if first > 1 else "is"} <a href="{e(peacock_url(s))}">streaming on Peacock</a>.</p>')
                head = (f"Season {season} Episodes" if off_air else f"Season {season} So Far") if this_season else "Recent Episodes"
                sections.append(f'<section class="card"><h2>{head}</h2>{ep_list(aired)}{gap}</section>')
            cast = cast_of(s, season)
            if cast:
                sections.append(f'<section class="card side"><h2>Season {e(season)} Cast</h2><p>{e(cast[0])}.</p>'
                                f'<p class="mut src">From <a href="{e(cast[2])}">Bravo\'s official cast announcement</a>.</p></section>')
            extras = []
            for a in c.get("AFTERSHOWS", []):
                if a.get("show") == s and a.get("on"):
                    extras.append(f'<p><b>{e(a["title"])}</b>: {e(a.get("when", ""))} · {e(a.get("where", ""))}</p>' + (f'<p class="mut">{e(a.get("note", ""))}</p>' if a.get("note") else ""))
            for r in c.get("REUNIONS", []):
                if r[0] == s:
                    extras.append(f'<p><b>{e(r[1])}</b>: {e(r[2])}</p>')
            if extras:
                sections.append('<section class="card side"><h2>After Show &amp; Reunion</h2>' + "".join(extras) + '</section>')
            label = s if s != name else name  # fans search the short name (RHONY), so titles lead with it
            title = page_title(label, season if off_air and season else "")
            slot_txt = " and ".join(f"{days_full[d]} at {t12(t)} ET" for d, t in slots)
            # meta description: the answer first (Google shows ~155 characters), then what the page is
            # the usual night leads ("what night is ... on"), but only when the next episode keeps to it
            usual = bool(up and len(slots) == 1 and up[0][1] == slots[0][1] and D(up[0][0]).strftime("%a") == slots[0][0])
            if up:
                n0 = up[0]
                pk_ = "already streaming on Peacock." if streaming(n0) else f"on Peacock {nice(drop_of(n0))} at 6 AM."
                # No dates in the description: Google showed one for days after it passed (Southern Charm, "Dec 3", seen
                # Dec 14, 2026). The usual night stays true all season; the next date is on the page itself.
                if usual:
                    who = f"{name} ({label})" if label != name and ":" not in label else label
                    desc = f"{who} airs {slot_txt} on Bravo. When the next new episode airs and when it hits Peacock."
                else:
                    desc = f"When the next new {label} episode airs on Bravo and when it hits Peacock."
            elif drops:
                desc = f"When the latest {label} episode hits Peacock, and the next new one once Bravo schedules it."
            elif off_air and season:
                desc = f"{label} Season {season} has wrapped. Every episode, where to stream it on Peacock, and the next season's premiere date once Bravo announces it."
            else:
                desc = f"No new {label} episodes are on the schedule right now."
            if not (off_air and season):
                # the longest ending that still fits, so Google doesn't cut the sentence
                tails = ([f" {name} schedule, updated every morning."] if label != name and not usual else []) + [" Updated every morning.", ""]
                desc += next(t for t in tails if len(desc + t) <= 158 or not t)
            qa = []
            cap = lambda t: t[0].upper() + t[1:]
            if tonight:
                t0 = tonight[0]
                ph = ep_phrase(t0)
                aired_ = not is_up(t0)
                pk_t = "already streaming on Peacock." if streaming(t0) else f"it streams on Peacock {nice(drop_of(t0))} at 6 AM ET."
                qa.append((f"Is there a new {label} tonight?",
                           f"Yes. {cap(ph)} {'aired' if aired_ else 'airs'} tonight{at_time(t0[1])} on Bravo, and {pk_t}"))
            elif up:
                n0 = up[0]
                why = next((k[2] for k in (c.get("SKIPS") or []) if k[0] == tstr and k[1] == s), "")
                qa.append((f"Is there a new {label} tonight?",
                           f"Not tonight{' (' + why + ')' if why else ''}. Next up is {ep_phrase(n0)}, {nice(n0[0])}{at_time(n0[1])} on Bravo."))
            if slot_txt:
                qa.append((f"What night and time is {label} on?", f"{slot_txt}, on Bravo. Holidays and specials sometimes shift it, so this page follows Bravo's own schedule."))
            pk_next = drops[0] if drops else None
            qa.append((f"When does {label} come out on Peacock?",
                       "New episodes stream on Peacock the next morning at 6:00 AM ET."
                       + (f" The next one, {ep_phrase(pk_next)}, lands {nice(drop_of(pk_next))} at 6 AM ET." if pk_next else "")))
            if cast:
                qa.append((f"Who's in the {label} Season {season} cast?", f"{cast[0]}, per Bravo's official cast announcement."))

        nav = "".join(f'<a href="/{slug(x)}" style="{cvars(x)}">{e(fn(x) if len(fn(x)) <= 28 else x)}</a>' for x in onair if x != s)
        ld = {"@context": "https://schema.org", "@type": "TVSeries", "name": name, "url": f"{SITE}/{sl}",
              "productionCompany": {"@type": "Organization", "name": "Bravo"}}
        if season:
            ld["numberOfSeasons"] = int(season)
        if s != "WWHL" and cast_of(s, season):
            ld["actor"] = [{"@type": "Person", "name": n} for n in cast_of(s, season)[1]]
        # The episodes shown on this page, so search engines can match "next episode of ..." to a dated airing
        since8 = (today - dt.timedelta(days=8)).isoformat()
        ld_eps = []
        if s == "WWHL":
            w = c["WWHL"]
            for night, a in sorted((w.get("airings") or {}).items()):
                if night < since8:
                    continue
                g = w.get("guests", {}).get(night)
                item = {"@type": "TVEpisode", "episodeNumber": a[0],
                        "releasedEvent": {"@type": "PublicationEvent", "startDate": at_ny(a[1][:10], a[1][11:]), "publishedOn": {"@type": "BroadcastService", "name": "Bravo"}}}
                if g:
                    item["description"] = f"Guests: {g[0]}"
                ld_eps.append(item)
            for night, n in sorted(arch["wwhl"].items(), reverse=True):  # archived nights the schedule no longer lists
                if night >= since8 or not n.get("guests"):
                    continue
                item = {"@type": "TVEpisode", "description": f"Guests: {n['guests']}"}
                if n.get("ep"):
                    item["episodeNumber"] = n["ep"]
                if n.get("at"):
                    item["releasedEvent"] = {"@type": "PublicationEvent", "startDate": at_ny(n["at"][:10], n["at"][11:]), "publishedOn": {"@type": "BroadcastService", "name": "Bravo"}}
                ld_eps.append(item)
        else:
            ld_rows = {}
            for x in [r for r in arch["episodes"] if r[2] == s and season and re.match(rf"S{season} E", r[3])] + [x for x in c["EPISODES"] if x[2] == s and x[0] >= since8]:
                k = history.key(x)
                ld_rows[k] = history.merge_row(ld_rows[k], x) if k in ld_rows else list(x)
            for x in sorted(ld_rows.values(), key=lambda x: (x[0], x[1] or "")):
                m = re.match(r"S(\d+) E(\d+)(?:[–-](\d+))?(?: · ([^·]+))?", x[3])
                if not m:
                    continue
                first, last = int(m.group(2)), int(m.group(3) or m.group(2))
                for num in range(first, last + 1):
                    item = {"@type": "TVEpisode", "partOfSeason": {"@type": "TVSeason", "seasonNumber": int(m.group(1))}, "episodeNumber": num}
                    t = (m.group(4) or "").strip()
                    if t and not t[0].islower() and first == last:
                        item["name"] = t  # a two-episode row has one combined title, so neither episode gets it
                    if len(x) > 5 and x[5] and first == last:
                        item["description"] = x[5]
                    if num == first:  # date and time when confirmed, otherwise just the air date
                        item["releasedEvent"] = {"@type": "PublicationEvent", "startDate": at_ny(x[0], x[1]) if x[1] else x[0], "publishedOn": {"@type": "BroadcastService", "name": "Bravo"}}
                    if len(x) > 7 and x[7] and first == last:
                        item["url"] = x[7]
                    ld_eps.append(item)
        if ld_eps:
            ld["episode"] = ld_eps
        faq_ld = ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}) + '</script>') if qa else ""
        page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#0b0718">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}/{sl}">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="website"><meta property="og:site_name" content="Clubhouse Tonight">
<meta property="og:title" content="{e(name)} schedule · Clubhouse Tonight"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}/{sl}"><meta property="og:image" content="{SITE}/og.jpg?v=3"><meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld)}</script>
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "WebPage", "url": f"{SITE}/{sl}", "name": title, "dateModified": c["UPDATED"], "isPartOf": {"@type": "WebSite", "name": "Clubhouse Tonight", "url": SITE + "/"}})}</script>
{faq_ld}
<style>html{{background:#0b0718;padding-top:env(safe-area-inset-top)}}{CSS}</style>
</head>
<body data-show="{e(s)}" style="{cvars(s)}">
<div class="bar"><div class="wrap"><a class="brand" href="/">Clubhouse <span>Tonight</span></a><a class="back" href="/">← Tonight's schedule</a></div></div>
<main class="wrap">
  <div class="hero">{badge(s)}<h1>{e(s)}{f'<span class="fnm">{e(name)}</span>' if name != s else ""}</h1></div>
  <p class="lead">{lead}</p>
  <div class="cols"><div class="cm">
  {''.join(x for x in sections if 'class="card side' not in x) or '<section class="card"><p class="mut">No new episodes on the schedule right now.</p></section>'}
  </div><div class="cs">
  {''.join(x for x in sections if 'class="card side' in x)}
  {faq_html(qa)}
  <section class="card foot" data-nosnippet><h2>More Bravo Schedules</h2><div class="shows">{nav}</div><a class="cta" href="/">Tonight's full Bravo lineup</a></section>
  </div></div>
</main>
<footer><div class="wrap" data-nosnippet>Updated {e(nice(c["UPDATED"], True))}. All times Eastern. Not affiliated with Bravo, NBCUniversal or Peacock. · <a href="/about">About &amp; contact</a></div></footer>
{ROLL}
{TRACK}
</body>
</html>
"""
        open(f"{sl}.html", "w").write(page)
        pages.append(sl)
        page_names[sl] = name
        SHORT[sl] = s
    # compact feed for the home-screen widget
    ET_TZ = ZoneInfo("America/New_York")
    def start_iso(d, t):  # real start instant with its ET offset, so the widget can show "on now"
        if not re.fullmatch(r"\d{2}:\d{2}", t or ""): return None
        return dt.datetime.fromisoformat(f"{d}T{t}").replace(tzinfo=ET_TZ).isoformat()
    def ep_mins(x):
        if len(x) > 8 and x[8]: return int(x[8])
        return 90 if re.search(r"90 min", x[3], re.I) else 120 if re.search(r"two.hour|2 hours", x[3], re.I) else 60
    days = []
    for i in range(-1, 9):
        dd = (today + dt.timedelta(days=i)).isoformat()
        bravo = []
        for x in sorted([x for x in c["EPISODES"] if x[0] == dd], key=lambda x: x[1]):
            m = shows_meta.get(x[2]) or [x[2][:3], "#7b6be0", "#3f2f9c"]
            bravo.append({"show": x[2], "code": m[0], "color": m[1], "time": t12(x[1]), "title": x[3], "url": f"{SITE}/{slug(x[2])}",
                          "start": start_iso(dd, x[1]), "mins": ep_mins(x), "status": x[4]})
        ww = c["WWHL"]
        a = wwhl_airing(ww, dd)
        if a:
            g = ww.get("guests", {}).get(dd)
            late = a[1][:10] > dd
            bravo.append({"show": "WWHL", "code": "WWHL", "color": (shows_meta.get("WWHL") or ["", "#22d3f0"])[1], "time": (D(a[1][:10]).strftime("%a ") if late else "") + t12(a[1][11:]),
                          "title": g[0] if g else "Guests TBA", "url": f"{SITE}/wwhl",
                          "start": start_iso(a[1][:10], a[1][11:16]), "mins": int(a[3]) if len(a) > 3 and a[3] else 30,
                          "status": a[2] if not g or g[1] == "ok" else g[1]})
        peacock = []
        for x in sorted([x for x in c["EPISODES"] if not streaming(x) and drop_of(x) == dd], key=lambda x: x[1]):
            m = shows_meta.get(x[2]) or [x[2][:3], "#7b6be0", "#3f2f9c"]
            peacock.append({"show": x[2], "code": m[0], "color": m[1], "time": "6:00 AM", "title": x[3], "url": (x[7] if len(x) > 7 and x[7] else "") or peacock_url(x[2])})
        prev = (D(dd) - dt.timedelta(days=1)).isoformat()
        for a_ in c.get("AFTERSHOWS", []):
            if a_.get("on") and a_.get("pk") and any(x[2] == a_["show"] and x[0] == prev for x in c["EPISODES"]):
                m = shows_meta.get(a_["show"]) or [a_["show"][:3], "#7b6be0"]
                peacock.append({"show": a_["show"], "code": m[0], "color": m[1], "time": "6:00 AM", "title": a_["title"], "url": a_.get("pkurl", "")})  # only a verified Peacock page; url is Bravo's how-to-watch article
        if wwhl_airing(ww, prev):
            g = ww.get("guests", {}).get(prev)
            peacock.append({"show": "WWHL", "code": "WWHL", "color": (shows_meta.get("WWHL") or ["", "#22d3f0"])[1], "time": "6:00 AM", "title": g[0] if g else "Guests TBA", "url": ww.get("peacock", "")})
        days.append({"date": dd, "bravo": bravo, "peacock": peacock})
    json.dump({"version": 1, "docs": f"{SITE}/developers", "updated": c["UPDATED"], "site": SITE, "source": "Clubhouse Tonight", "attribution": f"If you use this schedule, please link to {SITE}",
               "timezone": "America/New_York", "note": "Times are Eastern. TV days roll over at 6:00 AM ET. New Bravo episodes usually land on Peacock at 6:00 AM ET the next morning.",
               "text": f"{SITE}/tonight.txt", "days": days}, open("schedule.json", "w"), separators=(",", ":"))
    import holiday, sys as _sys
    holiday.build(c, _sys.modules[__name__], onair, cvars)
    import aifiles
    aifiles.write(c, days, pages, page_names, today, fn, nice, t12)
    import weekly
    weekly.write(c, arch, pages, page_names, SHORT, today, t12, history)
    import calfeed
    calfeed.write(c, SHORT)
    json.dump(pages, open("showpages.json", "w"))
    print(f"show pages: {len(pages)} ({', '.join(pages)})")
    return pages


def sitemap_dates(slugs, before, after, previous, today):
    """Each page's <lastmod>: the day it last changed what it says. before/after are its fingerprints from the last build
    and this one (scripts/indexnow.py), previous the dates in the last sitemap. New, changed or undated: today."""
    return {s: previous[s] if before.get(s) and before.get(s) == after.get(s) and previous.get(s) else today for s in slugs}


if __name__ == "__main__":
    run()

