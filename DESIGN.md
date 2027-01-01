# Clubhouse Tonight — Design Guidelines (v2: Afterglow)

The rulebook for how the v2 site looks and behaves: the schedule pages and Extras, as one site. Every v2 page, component and style follows this. If a change needs to break a rule, update this file in the same PR and say why.

- **Approved.** Brent picked Afterglow on Dec 11, 2026 (D-30), after Neon Night (Dec 8, D-17 and D-20). Afterglow was built in 8 steps, Dec 11 to 13 (D-30 to D-36); step 8 rewrote this file to it. The decisions behind each rule are in `docs/v2/DECISIONS.md`.
- **The pictures.** Afterglow's rules and canvas (the approved design doc and its 7 newer screens) are the reference when a rule here is unclear. The Neon Night mockups that lived in `/v2-design/` were deleted at cutover (they stay in git history).
- **Source of truth for values.** `src/ui/tokens.css`, and `src/render/looks.json` for each show's neon colour and icon. The token table below is held to `tokens.css` by `tests/test_ui.py`.
- **Live since the cutover (Dec 16, 2026).** Every page on the site is built by v2's code and follows this file.

**North star:** the fastest answer to "when is it on, and when is it on Peacock?", in a look that feels like the glow after a night out: a dark sky lit by tonight's shows, neon in dark mode and soft in light, glass cards. Polished on the newest iPhone first, still fine on older devices.

---

## 1. Core principles

1. **One look per job.** The same kind of thing always looks the same, everywhere: same component, same label, same spot. If two elements do the same job and look different, that's a bug.
2. **Answer first.** The top of every page answers the question in one line (next episode, time, Peacock day). Details come after.
3. **Time first.** A schedule is a timetable. The time leads every row, and the date leads every row on a show page, so the eye can run down one column.
4. **One site.** The schedule and Extras share the bar, the cards, the buttons, the switches and the footer. Extras takes the schedule's look, not the other way round (D-06, D-17).
5. **The theme follows the device.** Light and dark are designed together and both must pass contrast. There is no theme switch anywhere (D-11).
6. **Colour carries meaning.** Gold means Peacock. A show's colour means that show. Cyan to violet means "picked". Nothing else gets to use them (section 5).
7. **No bloat.** No repeated buttons, no filler copy, no cookie banner, no ads, no new trackers.
8. **A blank beats a guess.** Never show a made-up time, title or link. If it's unknown, show nothing (or "not announced yet").
9. **Progressive enhancement.** The base CSS works everywhere. Newer CSS is used only where a browser without it still gets a complete page: either behind `@supports`, or as a rule the old browser simply skips. Always respect `prefers-reduced-motion` and `prefers-reduced-transparency`.

---

## 2. Tokens

Light values sit in `:root`; dark values sit in `@media (prefers-color-scheme: dark)`. No `light-dark()` (it needs Safari 17.5+). Anything that differs between the themes is a token.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#f1ecff` | `#08051c` | Page background (pale lavender / violet-navy) |
| `--solid` | `#ffffff` | `#151227` | Opaque surface: fallbacks, "reduce transparency" |
| `--card` | white 74% | `rgba(26,20,54,.56)` | Glass card fill |
| `--card2` | white 60% | white 10% | Small controls: chips, inputs |
| `--ink` | `#1a1033` | `#f8f5ff` | Main text |
| `--mute` | `#574c78` | `#d6cfea` | Second-line text |
| `--faint` | `#5f5585` | `#a79fc4` | Fine print |
| `--line` / `--line2` | violet 11% / 22% | white 11% / 20% | Hairlines and borders |
| `--track` | violet 8% | white 7% | The groove of a switch, quiet fills |
| `--accent` → `--accent2` | `#c2187a` → `#6b3fe0` | `#ff5fb8` → `#b18cff` | Brand pink to violet, in words only |
| `--fill1` → `--fill2`, `--on-fill` | `#4dc9ff` → `#a67aff`, `#140b24` | `#5cc8ff` → `#a78bfa`, `#0b0620` | "Picked": switches, the main button, a pressed chip |
| `--g1` → `--g2`, `--on-gold` | `#ffd257` → `#ffb020`, `#1c1300` | same | Peacock, main action |
| `--gold-tint` / `--gold-line` / `--gold-text` | `#fff2cc` / `#e0bd5b` / `#6f4b00` | gold 10% / gold 38% / `#ffd257` | Peacock, action in a list; the "On Peacock now" tag |
| `--ok` on `--ok-bg` | `#063d22` on `#4be8a0` | `#4be8a0` on mint 13% | Status: Confirmed |
| `--bad` on `--bad-bg` | `#5e0a1f` on `#ffa3b6` | `#ffa3b6` on rose 15% | Status: Unconfirmed |
| `--rep` on `--rep-bg` | `#08305a` on `#a3d4ff` | `#9fd2ff` on sky 17% | Status: Reported |
| `--time` | `#1a1033` | `#f8f5ff` | Air times: the main text colour in both themes (D-30; D-18's warm yellow is retired) |
| `--link` | `#006f7a` | `#3ee6ea` | Text links |
| `--dn` | `#5b3fd6` | `#cdbdff` | Day names on day cards |
| `--pkc` | `#2a1d4d` | `#ddd3f5` | Words of the Peacock coming line |
| `--focus` | `#5b3fd6` | `#4dc9ff` | Keyboard focus ring, 3 px |
| `--rbase` | white 70% | `rgba(8,5,28,.7)` | A show row: the veil under its wash. It keeps the page's glow from showing through, so words on the wash pass contrast |
| `--ws` | `30%` | same | A show row: how strong its wash of the show's colour starts (26% on the Tonight card's tall rows) |
| `--wash2` at `--wstop` | white 62% at 46% | `rgba(9,5,30,.2)` at 58% | A show row: what the wash fades to, and how far across |
| `--rline`, `--rsh` | white 95%, a white top edge and a soft violet drop | white 11%, a faint top edge and a dark drop | A show row's border and shadow |
| `--icm` | `55%` | `100%` | A show's icon and its dot in the day strip: the show's colour mixed this far towards black. Darker in light mode, the neon colour itself in dark |
| `--lit` | `13%` | `17%` | A card of one show's own (the cards on its page, its Extras guide, its Christmas pick): how strongly the show's colour lights its left side (D-43) |
| `--tt` | `36%` | same | The day strip: how strong today's tile wears tonight's two colours, over the tile's card colour |
| `--tb` | `86%` | same | The menu sheet: how solid its glass is. The rest is the page behind it, blurred. Its words are measured over black and over white behind it, the two ends of what a page can scroll under it |
| `--nw` | `12%` | same | The Tonight card: how strong its tint of the first and the last show's colour is. The canvas draws 20%; at 20% a red heading and two status pills fail contrast on some shows' tints, so the contrast check holds it to 12% |
| `--pill`, `--pill-line` | white 60%, ink 20% | `rgba(8,5,28,.35)`, white 24% | The season pill beside a show's name |
| `--mesh1/2/3` | pink `#ff4fae`, cyan `#4dc9ff`, violet `#a67aff` | same, stronger | The three lights behind every page |
| `--r` | `22px` | same | Card radius. Pills and buttons are fully round |
| `--r2` | `18px` | same | The radius of a tile or a row inside a card |
| `--ease` | `cubic-bezier(.2,.8,.2,1)` | same | Every transition |
| `--edge` | `max(16px, 4vw)` | same | Page side padding |
| `--gl`, `--gr` | `--edge`, or the notch's inset if wider | same | The page's left and right gutters, as every page and every edge-to-edge strip uses them |
| `--pad` | 20 px, 24 px from 600 px | same | Inside a card |
| `--pad2` | 16 px | same | Inside a tile or a small card |
| `--gap` | 16 px | same | Between two cards |
| `--gap2` | 12 px | same | Between two tiles or rows |
| `--sep` | 36 px | same | Between two sections |
| `--ins` | `--pad` and 1 px | same | Where a section's heading starts |
| `--top` | `--bg` | same | The very top of the page: the strip behind the status bar and the bar. A show's page tints it (4.7) |

**Show colours.** Each show has an everyday pair, a bright and a deep colour, from `data.js` (or `src/pages/extras/shows.json` for a show only Extras draws), passed to a component as `--c1` and `--c2`. Light mode wears the everyday pair. In dark mode a show wears its **neon** colour in place of the bright one, when Afterglow gives it one (D-30). The neon colours, and the few light pairs that differ from `data.js`, live in `src/render/looks.json`; `data.js` itself is frozen until cutover and is not changed. A page hands the neon colour over as `--n1`, and one rule in `tokens.css` turns it into `--c1` in dark mode, so a component only ever reads `--c1` and `--c2`.

| Show | Light (everyday) | Dark (neon) | Icon |
|---|---|---|---|
| Southern Charm | `#b4e06c` | `#b6ff3a` | palm |
| WWHL | `#22d3f0` | same | mic |
| RHOP | `#ff8ccc` | `#ff4bd2` | flute |
| RHOSLC | `#5ab0ff` | `#3da5ff` | snowflake |
| RHONY | `#ff2d55` | same | city |
| Below Deck | `#ffc53d` | same | anchor |
| Small Town Trouble: Texas | `#ff7a1a` | `#ff5f1f` | star |
| Wife Swap: RH Edition | `#ffe14a` | same | house |
| RHONJ | `#ffa451` | `#ff9f43` | sunrise |
| RHOBH | `#6fe6b8` | `#3dffc0` | diamond |
| RHOA | `#ffab91` | same | peach |
| RHORI | `#8fa8ff` | same | sailboat |
| Summer House | `#7be38f` | `#5dff7a` | umbrella |
| Married to Medicine | `#ff8fb1` | same | cross |

The dark column and the icons are Afterglow's own. The light colours of RHOBH, RHORI, Summer House and Married to Medicine are Claude's picks to match (Afterglow gives one light colour, Southern Charm's), for Brent to judge. A show Afterglow does not list keeps its `data.js` colour in both themes and the icon `data.js` names (crown, tv, glass, anchor, star). RHOC (`#ff6a3d`) and RHOD (`#c084fc`) moved on Dec 11 because they sat on top of RHOA's peach and RHORI's periwinkle: also Claude's picks (section 10).

**Show icons.** A line drawing per show, 24 by 24, stroke only, in `src/render/looks.json`. Step 1 added the set and its checks; the show row draws them from step 2. An icon is decoration: the show's name is always written beside it.

**Type.**
- `--font`: the system font (San Francisco on Apple devices). No web font is downloaded.
- `--num`: the device's rounded number face, for air times, countdowns and big numbers, always with tabular numerals so a column lines up.
- Body is 17 px on a phone. Reading text on show pages is 16 px, titles 18 px. Nothing is smaller than 11 px, except the 10.5 px Watch pill on an aired tile (D-36).
- Headings are heavy (780 to 800) and tight. Section headings have no trailing full stop.
- Times are written `9:00 PM ET` (never "p.m.", never "TBA" for something that already aired).

---

## 3. Layout

- Content width is 1200 px, 1840 px for the homepage, 820 px for reading pages. Side padding is `--gl` and `--gr`, safe-area aware.
- **Spacing comes from the tokens in section 2, never from a number typed into a component** (D-42). A card's inside is `--pad`, a tile's is `--pad2`, cards sit `--gap` apart, tiles `--gap2`, sections `--sep`.
- **A section's heading starts at the outer left edge of the card under it** (D-44; D-42 inset it to the card's words, and Brent's Dec 15 review asked for it back at the edge). So do the line under the heading and a note under a card. The page's own title and the line under it stay at the page's edge too, so every left edge on a page is one line.
- **Nothing makes the page scroll sideways.** A strip that scrolls (the day strip, the Extras rail) runs edge to edge: it takes back the page's gutters, pads itself by the same amount so its first item lines up with the cards, moves sideways only (`overflow: auto hidden`) and keeps its scroll to itself (`overscroll-behavior-x: contain`).
- **Day cards: 1 column or a full 7-day strip, never anything in between.**
  - Under 1440 px: one column, everything stacked (D-52: phones, and iPads in either direction).
  - 1440 to 1839 px: two panes. Day cards stay in one column (at most 860 px); Coming Up and Schedule Notes sit beside them (D-18, D-52).
  - 1840 px and up: the 7-day strip, 1,920 px wide at most, so each day card is at least 240 px (D-44: at 1440 a card was 180 px and its titles were cut off).
- **Homepage order:** the week (Tonight first), Coming Up, Schedule Notes, Current Weekly Lineup, About This Schedule, and last the calendar card ("Put it in your calendar", D-44: once you know what's on, you add it). There is no "More" drawer: every section sits with its topic.
  - Coming Up: premiere cards, then On the radar, Reunions, Events.
  - Schedule Notes: What changed, After shows, Recent premieres.
  - About This Schedule: What's covered, Sources.
- **A Source link names whose page it is** (D-23): "Source: Bravo", not a bare "Source". The name is the one in front of the colon in the Sources list for that site, else the site's address. It sits close under the words it backs.
- A folded section is always one column wide, so opening one never moves its neighbours.
- Cards are `.card`: frosted glass, a 1 px `--line` border, 22 px radius, a soft shadow.
- Check every change at **320, 375, 390 and 430 px (phones), 768 and 1180 px (iPad) and 1440, 1839, 1840 and 1920 px (desktop), in light and dark**, before a PR.

---

## 4. Components

### 4.1 The shared header and the site's links
- One bar on every page, sticky and frosted: the mark and the words "Clubhouse **Tonight**" (the second word pink to violet). It is the way home.
- The mark is the site icon's TV and play button, drawn dark on a pink-to-amber tile (D-19).
- **The site's links are one menu, the same on every page and every screen** (D-44; it replaces the tab bar, the row of links in the bar, the More sheet and the Extras menu of D-32 and D-42). A round glass button at the bar's top-right corner (three lines that turn into an X while the menu is open, Dec 16; the lines alone at every width, Dec 20, D-47) opens a Liquid Glass sheet hung from that corner. The links sit in three groups, Schedule, Extras and Site, each a line icon and a word, one column of two on a phone and three columns from 700 px. It is the browser's own popover: Esc, a tap outside or the button closes it, and so does following a link. Without popovers the list shows as a plain row of links under the bar.
  - The list is `MENU` in `src/build/page.js`; the icons are one drawing in `kit.css` (`--mi`), picked by each link's place in the list (`--i`), so change the two together. Extras pages use the same drawing for their own icons (`.ic`): Extras draws no emoji.
- **Week and Coming up jump down the homepage** (`/#week`, `/#coming`). The homepage stays one long page; there is no separate Week or Coming up screen.
  - The link to the page you are on is marked (`aria-current="page"`); on a page inside a section (a show's page, an Extras guide) the section's link is marked `aria-current="true"`.
- **A press shows as a tint, never as the browser's blue flash** (`-webkit-tap-highlight-color: transparent` with an `:active` look, D-42).
- **The Bravo / Peacock switch sits in the bar just left of the menu button, on the homepage only**: it is the one page with two views, and it never moves into the menu. On a narrow phone the mark, the switch and the button shrink a step at 460, 400 and 370 px so the bar stays one line.
- The menu's icons are one drawing in the stylesheet, never in the page: every page has a 12,000-byte budget.
- **The bar reaches the top of the screen** (D-23). It starts in the page colour, which is the colour a phone paints behind its clock and battery, and turns to frosted glass on the way down, so the two read as one. The bar, the page's sides and the footer keep clear of the notch and the home bar (`env(safe-area-inset-*)`). The bar's glass is a layer of its own (`.bar::before`): a blur on the bar itself would trap the menu sheet inside it. A fixed strip in the bar's starting colour (`--top`) sits behind the status bar (`body::after`, the safe area's height, D-41): Safari paints the very top from the top bar, and follows a change of theme only if the bar has a colour of its own, so `.bar` always has one: a trace of `--top` where that is the page's colour, all of it on a show's page (D-43).
- A jump must land its heading just below the bar, every time. The page measures the real bar height (`--barH`). Don't hard-code header heights. 
- The swipe between nights is a later feature (D-32). `goNight(id)` in `src/ui/home.js` is the one place that moves the page to a night; a swipe calls it.

### 4.2 Peacock actions
There are exactly three Peacock states. Each has one look, used everywhere:

| State | Component | Label | Where |
|---|---|---|---|
| **Coming** (not on Peacock yet) | plain words beside an empty gold ring, `.pk`: no fill and no border (D-42) | `Peacock · Fri 6 AM` | Any episode that hasn't dropped |
| **Watch now, the main action** | gold gradient pill `.pk.live`, with its soft gold glow | `▶ Watch on Peacock` | The "Tonight / Next new episode" card on a show page; the open row on the homepage, where it is a small pill (30 px tall, 44 px tap area; Afterglow step 5) |
| **Watch now, in a list** | soft gold tint pill `.pk.pko` | `▶ Watch on Peacock` | Every aired episode in a list, every row the same |
| **Watch now, compact** | `.pk.pko.lpk` | `▶ Peacock` | Tight one-line layouts only: the homepage Weekly Lineup, and the Last night card (4.5) |

- Same label, same place in every row: under the title and synopsis, left-aligned. **Inside a show row** every Peacock pill is small: 30 px tall, 12.5 px words, a 44 px tap area (step 5). The play triangle is drawn only inside a Watch pill; the coming line carries its ring and words only. The ring is the gold "On Peacock now" dot before it fills in. In the lineup on the 7-day strip the pill sits on the time's line, at the right.
- Every button gets an `aria-label` naming the episode ("Watch S12 E2 on Peacock"). The label must hold the words printed on the button, in order: a button that reads "Watch on Peacock" is named "Watch on Peacock: New Jersey Season 7 Episode 1, …".
- Only real Peacock links found on Peacock. Never build one. No link, no button.
- The Bravo / Peacock switch: the Peacock side is gold when picked. In the Peacock view the Today heading, its "On Peacock now" tag and the page's glow turn gold too (D-18), and rows drop the time column because every drop is 6:00 AM. The ring and the glow on today's card are the colours of the shows on it, in both views (step 3).

### 4.3 Buttons, switches and chips
- `.btn` is a glass pill. `.btn.p` is the one main action on a page, filled cyan to violet. Most pages have none. A card of equal choices (the calendar card: Apple Calendar, Google Calendar, Copy link) uses plain buttons only.
- A switch (`.seg`) shows the picked side filled cyan to violet with dark letters. A pressed chip looks the same.
- **A show's chip** (What's covered, More Bravo Schedules) carries the show's icon in its colour and the same colour on its edge, on the row's veil. No glow (section 5). (D-42)
- **The trailer link** (`.trl`, `trailer()` in `src/build/page.js`) is one full-width quiet tile: a film strip in the show's colour, the word "Trailer", and the site it opens at the right, because some of Bravo's are an article with the video in it. Never the play triangle: that is Watch on Peacock's alone (D-34). (D-42)
- Text links (`.txt`) are `--link` with a small line icon. **Inside a show row** the link to the show's page is a small pill that reads **Show page** (WWHL's too), 30 px tall with a 44 px tap area, edged and tinted in the show's colour, with plain `--ink` words and no icon: a coloured link on a colour wash cannot pass contrast (Afterglow step 5). There is no calendar pill for now.
- A show's name is a link wherever the site has a page for that show (premiere cards, Recent premieres, the lineup). No page, plain text.
- Visible height is 32 to 44 px; the **tap target is always 44 px** (padded with `::after` when the pill is smaller). Neighbours' targets may meet but never overlap.
- Order inside an open row: line 1 is facts (time and the source pill), line 2 is actions, the Peacock action first, then the text link.
- **A drop-down** wears the form field's box (46 px, 14 px corners) with a small chevron in `--mute`. `appearance: none` is what makes Safari use our box and not its own (D-42).
- Always a visible `:focus-visible` ring.

### 4.4 Status pills
`✓ Confirmed` (mint; Bravo or Peacock confirmed it) · `Reported` (sky; a press or fan report) · `Unconfirmed` (rose; sources disagree) · `Listing` (grey; a TV listing). Same words and the same colours on every page (D-42). The word always says it; the colour only repeats it. Small, never louder than the episode title.
- In dark the colour is the words, on a dim pill. In light the colour is the pill, with dark words (D-19). Bright words on a light card can't pass contrast.
- No status is amber, so none looks related to a gold Peacock button.
- **A pill's tint sits on a solid fill, everywhere**, so no wash, band or glow behind it reaches the words.
- **A schedule row names its source in words, not a pill** (Afterglow step 7). A confirmed row carries no tag. Anything else says so on the closed row's second line, in `--mute`, with no badge and no colour: "per TV listings", "per press reports", "sources disagree". The open row says it in full ("Bravo's own schedule doesn't list this yet. It comes from TV listings.") and links the Sources fold. The open panel shows the pill only for `✓ Confirmed`. A quick scan never reads a listing as Bravo's word.
- WWHL keeps guest and airtime confidence apart: an unconfirmed guest pair reads "Guests per TV listings" (`Guests: Listing` in a pill); an unconfirmed time reads "per TV listings".
- **The "Updated" pill** (D-53) is one pill at the top of the homepage, a show's page, `/wwhl` and the holiday page. Green `✓ Updated Dec 30` while the page carries today's schedule. From 9:00 AM ET with an earlier day's schedule it turns rose, `Update late · last Dec 29`, and one note line under the page's answer (on the homepage, under its top) says a time or a guest may have changed and links Bravo's schedule. Offline it reads `Offline · saved Dec 29`, with no line. Never a green pill beside a rose one. The shared script does all of it (`src/ui/site.js`, section 6; `tests/test_late.py`).
- On Coming up the status sits at the right of its card. From Dec 11 to 13 it was a shape there and not a colour; Brent's iPhone feedback asked for one set of coloured pills on the whole site (D-42).

### 4.5 Day cards and rows
The row is Afterglow's (D-30, step 2). It is built the same in every list on the homepage.
- A row is a real `<button aria-expanded>` plus a panel. Its parts, in order: the time, a 3 px bar in the show's colour, the show's name with its season pill and the episode title under it, an arrow. There is no show tile in a row.
- **The wash.** The whole row is a rounded block with a wash of the show's colour that fades from left to right, over a veil (`--rbase`). The panel opens inside the same block.
- **Two sizes.** The Tonight card's rows are tall (at least 92 px, 22 px corners, name 16 px) and carry the show's icon above the time. Every other row is short (at least 58 px, 18 px corners, name 15.5 px). **A night with 4 or more shows keeps the short row on the Tonight card too**, with no icon.
- **The day-of card on a phone** (Brent, Dec 21, 2026, D-48). Under 900 px the Tonight card's tall rows lead with the show: its glyph at the left (28 px, no tile), the time as a small line (a word in its place, "Off this week" too, is on that same line, flush left), then the name at 21 px, the episode title in the main text colour at 15 px, and the episode's summary under it (three lines at most, hidden from screen readers, who hear it in the panel). There is no colour bar. The summary goes when the row opens, since the panel shows it whole. From 900 px the card keeps the compact rows. The countdown stays the small pill; a big timer and a timeline under the rows were tried in the mock-up and turned down.
- **The icon.** A closed row outside the Tonight card has none. An open row shows it above the time. It is decoration (`aria-hidden`): the name is always beside it. In light mode it is the show's colour darkened (`--icm`), in dark the neon colour with a soft glow.
- **The season pill** ("S11 E10") sits beside the last word of the name, also when the name runs to two lines. When it does not fit it drops under the name, flush left. The pill and the title are one fact in the page ("S11 E10 · Proud Mother"); the dot between them is not drawn.
- **The episode title** is one line in a closed row, cut with "…" when it is too long. An open row, and a page with JavaScript off, shows all of it.
- **Long names:** a name over 20 characters is set at 15 px, so it fits on two lines.
- **The time column is 62 px.** A real time sits flush left. A word in place of a time ("On now", "Aired", "TBA", "Off this week") is centred. "Off this week" is two lines ("Off" over "this week") so it fits the column; in the 7-day strip it is one line. "TBA" is `--mute`. In the 7-day strip there is no time column, so a word sits flush left like the times.
- **Padding:** on the Tonight card words start 16 px from the row's left wall and end 12 px from its right, and the heading lines up with them (17 px in).
- **Every other night's rows are roomier** (D-42, from Brent's iPhone): 18 px at the left, 14 px at the right, 17 px above and below, at least 74 px tall, 12 px apart. The day's name and date start and end where the words in the rows do. In the 7-day strip the rows stay compact. **Every card on the page is as wide as the next**, the Tonight card and the calendar card included, at every width (D-43; D-41 had let these come out 6 px further on a phone).
- **Past 7 days / Back to tonight** sits at the left under the page's title and its line, and beside the title from 900 px. Going back, its icon is a back arrow (D-42).
- **Nothing in a row uses `--faint`.** Second-line words, the summary and the arrow are `--mute`.
- **Every row starts closed, in both views** (D-23). The visitor opens what they want. With JavaScript off every panel shows.
- **Open:** the arrow flips up, the bar stays, and the panel shows the summary, a facts line, then the actions (4.3).
- **The Peacock view** (Afterglow step 5, Brent, Dec 12): the same row with **no time and no colour bar**. The show's icon sits at the left (24 px; 20 px in the 7-day strip), closed or open, and the name starts 12 px after it. Every row starts closed.
  - **Open:** the arrow flips up, then the summary, then **the Peacock line**, then the small pills: the Peacock pill (Watch on Peacock once it has dropped, `Peacock · Tue 6 AM` until then) and Show page.
  - **The Peacock line** is the row's own line about where the episode came from ("Aired on Bravo Sun 8:00 PM ET", an After Show's "Online Tue 9:00 PM ET"), in the secondary text colour (`--mute`, 12.5 px) with the small gold dot (6 px, a 1 px gold ring, no glow) in front. The dot stays with the first word when the line wraps. A WWHL row has no Peacock line: its facts line holds a status pill only.
  - Gold only ever means Peacock. The Watch pill keeps its soft gold glow; nothing else in the row glows.
- **In the 7-day strip** (1840 px and up) the time takes a line of its own and the bar runs beside both lines.
- **The Tonight card** (Afterglow step 3, D-31) sits first, with 30 px corners. Top to bottom: the date line, the heading with the pill beside it, the rows, the Peacock line. All of them start 17 px in, like the words in a row. Whenever the card has a row, the room under its last line matches the room above the date line (18 px padding, Brent, Dec 18).
  - **Its colours are the shows on it.** A tint of the first show's colour on the left and the last show's on the right (`--nw`), and a glow in the same two colours on its left and right edges. With 4 or more shows the heading, the tint, the glow and today's tile still take only the first and the last show; the ring takes every show.
  - **The date line** ("SUN, DEC 13 · TIMES ET") is 11.5 px capitals above the heading. Its words are unchanged.
  - **The heading** is 31 px, weight 800. Light: pink to violet. Dark: the first show's colour running to the last show's. The Peacock view keeps its gold "Today" (gold means Peacock).
  - **The pill** says "Starts in 20 min" before the first show, "On now · until 10:15 PM" while one is on the air (with a pulsing dot in the first show's colour), "Next in 40 min" between two, and is gone once the last one has aired. The end is the latest end of what is on, by the runtime rule below (step 7). It counts Bravo airings only (an After Show is online), an after-midnight WWHL included. The page's script fills it every minute; the built page leaves it empty, so a page with no script never shows a stale count. On a holiday with nothing counting down, it names the day instead ("Christmas Eve").
  - **The Peacock line** ("Both land on Peacock tomorrow at 6 AM", "All 3 land…", "Lands…") is said only when every row on the card lands the next morning at 6:00 AM, which is what each row's own Peacock pill says. One early drop, one season already streaming, one row with no Peacock fact, one row with no air time, or one row marked Unconfirmed or Sources disagree, and there is no line. After midnight it says "this morning". It has no dot: plain `--mute` words under a hairline (Brent, Dec 18, 2026).
  - **The ring** is 1 px, 55% strong, one turn in 9 seconds, **dark mode only**. **The glow** is still in light and a slow pulse (3.8 s) in dark. Reduced motion stops both. It is the only card with a ring.
  - **A quiet night** is a plain card: no ring, no glow, no tint, "Tonight" in plain text, then "Nothing new on Bravo tonight", a "Next new episode" label, the next new episode as one compact row (its day under its time), and when it lands on Peacock, with the Tonight card's own "leave it out when unsure" rule. It is only as tall as what it holds (D-40), so on a quiet night the day strip sits higher. The page's light turns pink and purple.
  - **A holiday** is the same card. The pill names the day, a show that skips the night gets a dimmed row that reads "Off this week" with Bravo's reason under its name. It opens like any row: the whole reason, and the Show page pill (Brent, Dec 18), and a small pill links to the holiday schedule.
  - **The page's light** behind every page is tonight's: the first and the last show's colours (soft in light mode, neon in dark). The Peacock view keeps its gold.
- **Last night, now on Peacock** (D-55): from 6:00 AM ET until tonight's first show starts (midnight on a night with none), a slim plain card sits over the Tonight card in the Bravo view. Its heading is "Last night" with the gold "On Peacock now" tag; each episode is one line: the show's icon, its name and season pill over the episode title, and the compact Peacock pill. Under 900 px the lines stack; from 900 px the card is one bar with the lines beside the heading, across all 7 columns on the 7-day strip. It has no ring, glow or wash, so Tonight still leads. A line shows only when its own facts say the episode is there to watch: it aired, its drop has come, no press report or disagreeing source stands behind it, and there is a real Peacock link. Nothing to show, no card. The homepage's script has `blocking="render"`, so an evening visitor never sees the card appear and go. `tests/test_last_night.py` holds it.
- **The day strip** sits right under the Tonight card on phones and tablets. From 1840 px the 7 cards are the strip and it is hidden. Its tiles carry no dots (D-44): the weekday and the date, with the count said to screen readers only.
  - One tile per day, 7 back and 6 ahead: the same 14 days the cards cover. A tile is 45 by 60 px: the weekday, the day of the month, and a dot per show in its colour (5 at most; the tile's hidden words say the real count).
  - A dash means "Nothing new". A dashed tile with no mark means not listed (or not tracked) yet. An earlier day's number is `--mute`.
  - Today's tile is `aria-current="date"`, wears tonight's two colours, and its dots are the text colour.
  - A tile is a link to that day's card. An earlier day has no card yet, so the page's script turns on Past 7 days first. With JavaScript off the earlier days' tiles are not shown.
  - It opens with today's tile in the middle. The words are never smaller than 11 px.
- A night with nothing new says so in one line ("Nothing new tonight") and keeps the card.
- **On now** (step 7): the row looks like every other row (no outline, no stronger wash, Dec 20, D-47), "On now" with its pulsing dot takes the time's place (the time stays in the page for screen readers), and the icon pulses. The Tonight card's ring goes to full strength. It lasts the episode's runtime, as in v1: an hour unless the data says otherwise, 30 minutes for WWHL.
- **Aired**, on the Tonight card only: the row's wash, icon and bar dim and "Aired" takes the time's place. The words keep their contrast. The week's other nights keep their times.
- **Once a row has aired**, on any night: its panel says "Aired on Bravo Tue 8:00 PM ET" (WWHL: the night it really aired, so a late Tuesday says Wednesday) and drops the Confirmed pill, since it happened. A press report or disagreeing sources keep their tag. A Peacock-view WWHL row says when it aired (or airs) on Bravo, like an episode's (D-47).

### 4.6 Show tiles and dots
- The tile (`.badge`) is a glossy square in the show's bright colour with the show's short code in dark letters. It is on Extras; a schedule row has a colour bar in its place (4.5), and a premiere card and a show page's next-up card have the date tile (4.7). The code always passes contrast on its colour.
- **Coming up** (step 8): a dated premiere's card has the show page's 66 px date tile. A card on On the radar or Reunions about a show is a plain card (`--card2`, no wash) led by the show's icon alone, 28 px, in its colour, with no tile and no glow (D-47; D-45 had a 52 px tile), with the status at the right, the line in `--mute` and the source under it, a 13 px underlined link in `--mute` (Brent's pick, Option A, D-45). "Holiday weeks" wears the holiday page's red and its tree, so its words line up with the rest. Every Event card stays plain.
- **A card opens the page the site has for its show** (D-42): the show's own page, else its Watch guide in Extras. The name is the link, stretched over the card, with a small arrow; the Source link sits on top of it, so no link is inside another. A show with no page (Summer House, Married to Medicine) has a card that opens nothing. Never link to a season page that does not exist.
- **After shows** are the same cards: whose it is, whether it is running (a dot in the show's colour; one that is not steps back), then When, Where and Next across the card, then the note. **Recent premieres** is a list: the show's icon (a plain TV for a show with none), its name over what premiered, the date at the right.
- The dot (`.dot`) is the same colour, for chips and tight lists.
- Yellow show tiles (Below Deck, Wife Swap, Vanderpump Rules, RHUGT) stay yellow (D-18).

### 4.7 Show pages and the WWHL page
Afterglow step 6 (D-36). The look is `src/ui/showpage.css`, built to `assets/showpage.css`, which only a show's page, the WWHL page and the holiday schedule load (`body.showpg`). Since the polish pass (D-40) the holiday schedule has the open top too, in a festive red with a tree drawn in it; its night cards keep `src/ui/show.css`.
- **The top is open, with no bubble.** A band of the show's colour runs behind the header and fades out down the page; the show's icon is scattered across it seven times, in faint white in dark mode and the show's colour, darker, in light. **The strip behind the status bar, the top bar and the band's start are one surface** (D-42): the page colour with 22% of the show's colour in it (32% in dark), with no line under the bar, and the page's `theme-color` is the same mix. The bar is solid here, not glass. **A colour that turns to mud at that strength has its own** (`band` in `looks.json`, D-43): orange on navy is brown, so Small Town Trouble's is 42% in light and 59% in dark, and in dark its icons are lit in its orange like a neon sign, with a pool of the same light at the right, where no words are. The logo word turns deeper on it in light (`#8c0c55` to `#4a25b5`) and lighter in dark (`#ffc9e8` to `#e4d7ff`), so it passes on every show's tint.
- **The top is as wide as the cards** (D-43; it was inset to their words before). The back link ("‹ Tonight's schedule"), the fan name (40 px, 800), the full name, the one-line answer and the notes start at the cards' left edge and on a phone run to their right edge (60 characters a line at most on a wide screen), with a section's space (`--sep`) before the first card.
- **The next-up card and the tiles are see-through glass** (`--pane`, D-43) with a light touch of the show's colour at the left (`--lit`), no coloured frame and no glow. The date sits in a 66 px square tile (weekday, day, month); the card's line beside it says the time, and the date in full for screen readers. Then the title with its season pill after the words, the summary, and Peacock. The coming line has its ring and no play triangle.
- **Section headings** are plain text above their card or tiles, 22 px, with no colour bar, at the tiles' left edge (D-44). Tiles sit 12 px apart with 16 px above and below their words and 20 px at the left (D-42).
- **One tile build** for Coming Up and the season so far (and the drawer's rows): the weekday over the date, centred in a 44 px column, the show's colour in a 3 px bar (glowing faintly in dark mode), the time line, then the title with its season pill. The summary runs the full width under it. A night Bravo has not listed has a dashed edge.
- **Watch on an aired tile** is the small pill: 22 px tall, 10.5 px words, a 44 px tap area, top right, inside the row height.
- **WWHL** is the same build in its cyan, **guests first** (D-42): the guests are the biggest words on the card and the first line of every tile, then when, then "Episode 203" in the season pill's look with Watch at the end of its line. A late-night airing reads "Late night · airs Mon 3:00 AM ET": the tile beside it already names the night.
- "Guests not announced yet" is quieter than a real guest list. The guest-type pill follows the names.
- Long lists show the newest few; the rest sit in a drawer whose rows are the same tiles.
- **A list never repeats the next-up card.**
- Quick Answers are folds in one card, under a plain heading.
- **Where It Stands** (D-56): five steps in a row (Renewed, Filming, Filmed, Trailer, Date), each a 4 px line over its word, lit in the show's colour as far as the season has got. Then the newest report with its tag and source. **Our guess** sits in a dashed box (the look of a night Bravo has not listed) with a neutral pill, so it never looks like a fact.

### 4.8 Extras
- The hub and guides use the editorial hero: a big headline with one pink-to-violet word, left-aligned like every other page top (D-40).
- The Christmas pages use a red-to-pink headline word and a red and green glow. The Christmas banner runs red into violet. Never blend red into green: it goes brown.
- A Christmas pick carries the show's tile, a light wash of that show's colour (`--lit`, no line on the edge) and its number.
- The Christmas guide's full list orders itself by "Most Christmassy" or "Most good" with the Watch guide's `.seg` toggle (equal halves, words centred). Each scored episode says "Christmas 9.5/10 · Drama 6/10" in the list's small grey type, the numbers in `--ink`; a screen reader hears "out of 10". The look is written into the page (`src/pages/extras/christmas.css`), so no other Extras page carries it. (D-46)
- The "★ Iconic" chip is brand pink at an 8% tint, not gold.
- Bravo Spots (`/extras/spots/`, Dec 25, 2026) is Trip Atlas's map, filters and card, for real places: pins in the show's colour, a closed spot's pin dashed, town names once zoomed in, and the index of every spot by place in plain HTML. A show only Extras draws keeps its colours in `src/pages/extras/shows.json`, keyed by its name in lower case so `looks.json` dresses it.
- Trip Atlas pins use the schedule's show colours. Doubtful pins are hidden by default, with the count shown. One pin at a time is in the Tab order; the arrow keys move between pins.
- The Watch guide (Phase 4B): the controls are a glass card, with chips for the franchise, the `.seg` switch for the two-way choices and a slider for each number. The plan is a glass card lit by the franchise it plans (plain when it plans all of them). Each franchise wears its own colour everywhere: its dot, its timeline row, its guide's page.
- The timeline is one Tab stop. Up and Down move between franchises, Left and Right walk a franchise's seasons, Home and End go to the first and last, and Enter plans that franchise. The season in focus is named in a line under the timeline, so a tap does what a hover would. The season table under it holds every number the picture draws.
- A franchise guide is lit by its show's colours (`body.lit`), with the show's tile above the headline. Its "Start here" card and its season cards are glass lit by the show's colour from the left (`--lit`), with no line on the edge (D-43); the other way in is a plain card.
- The WWHL guest archive (`/extras/wwhl-guests/`, Dec 30, 2026): a search box in a glass card, answers as Quick Answers folds, and a card a month on each year's page. A night is one line: the date in its own column in `--mute`, then the guests. `/wwhl` has the same search box (`.find`), and says a break under its answer line, with its source.
- The Housewives Dictionary (`/extras/dictionary/`, Jan 1, 2027): a cover with the search (one box, two drop-downs), the word of the day, a three-answer quiz and every word in a list, then eight pages by letter. A word is a card lit by its show's colour from the left (`.dw`), always in the same order: show and kind, the word, how to say it, what it means in bold, the story, who and which episode, the source. The cards run in columns, like the book. The kind is said in words, never in a colour of its own. The right answer in the quiz gets a border and bold text, the wrong pick a line through it.
- The Receipts (beta) uses the shared kit, lit in the show's colour.
- **Two guides per show, two questions** (Brent, Dec 31, 2026). `/extras/watch/<key>/` is "New to Dallas? Start here." and says only where to start. `/extras/rewatch/<key>/` is "Rewatching Dallas?" and has the episodes, trips and big nights. Each opens on a card (`.tool`) to the other. Trip Atlas and the guides name the same trips (`trips_agree()` stops the build).
- **The rewatch guides** (`/extras/rewatch/`, overhauled Dec 30, 2026; Brent: "it's just like a wall of text"). Show it before you say it:
  - Every guide page opens with its show's colour band (`band()`, the same one a show's page has). The list of guides and the air order pages belong to no one city, so they wear the site's purple and pink.
  - Each cast member has one colour in a guide and keeps it on every page: her initial in a round `.av`, dark letters on the colour. A guide with `portraits` in its data (Dallas first, Dec 31, 2026) shows an illustrated portrait on that colour, and two initials for anyone without one. A season can have portraits of its own, and then every page shows them for that season: its card on the guide's front page, the friendship web and the cast table. On a comic panel, somebody without a portrait has her name written out. Only portraits Brent supplied or approved, all in one style: flat color, clear background, 160 px. Never a cast photo. The name is always written beside it or read out by a screen reader. `web.hue` in the guide's data picks a colour by hand.
  - An episode is a hook in bold, then two to five scenes: who (one or two faces), a small mood mark, and one line of at most 125 characters. The longer story is folded under "The whole story". An episode with no scenes yet has its story cut into lines by the script.
  - In a guide with portraits, a scene is a comic panel (Brent picked it from three, Dec 31, 2026): each woman in her half, on her colour, split on a slant, with the mood icon on the split. One woman gets the whole panel and the icon in its corner. Two panels to a row on a phone (an odd last one lies on its side), one row from 900 px.
  - Cards use the whole width (Brent, Dec 31, 2026: "it's just too narrow ... we're kind of wasting space"). On a phone these pages have 10 px gutters and 16 px inside a card, and nothing but a scene's own face is ever indented beside its words. From 900 px, scenes stand two to a row, and so do the graphic, the game, the outfit and the fact; one left over takes the whole row.
  - An episode has at most one small graphic, from a source it names: a quote, messages, a price tag, dots, one big number, a thermometer, or a flight with its miles. The first episode of a cast trip gets its flight by itself. The price tag's yellow is a tag, not a Peacock button: it is never a link.
  - A feud is a card with a title, its moments tied to their episodes, one marked as the turning point (the line is solid before it and dashed after) and how it ended. No scores and no invented numbers. In Dallas each one opens with a picture (Brent, Dec 31, 2026): the two women on two bold colors, a jagged gold split and one big thing from the real scene. They wear looks from any season. A feud about racism has no bolt and no joke, and whoever would be smiling in it is in shadow. Somebody with no portrait is shown by a thing of hers, never by a guessed face.
  - "Before you watch" is a who-gets-on-with-whom drawing, a dated line of what happened in between, and a card a person. "Before the reunion" is lines with faces, and the seats when a source gives them.
  - Every season ends with its map and its viewers. A map leaves out a name it has no room for; the list under it has every one.
  - A season page stays within 12,000 bytes compressed. Graphics are drawn at build or by CSS, and colour is never the only sign.
  - No stock photos (Brent, Dec 31, 2026: "hate these stock images"). Twenty free-licence ones were tried on Dallas Season 3 and taken out before it went live.
- The iPhone widget preview is always dark, like the real widget.

### 4.9 Loading, empty and messages
- Loading: grey skeleton bars in the row's own layout, with a slow sweep.
- Empty: one card, one plain sentence, one way out ("No trips match “Aspenn”", then a "Clear filters" button).
- Messages: a quiet inline bar. Failures say so: a failed copy shows a selectable link, and, as in v1, offline shows "Offline · saved <date>" and an unsaved page offline gets the offline page, never the homepage under another address.

### 4.10 Footer
**`/premieres`** (D-59) is a utility page: three cards of the shared date list (`.kv.dated`), the show's full name as the link, its season and time under it, then the status pill. No show colours and no guesses. Its few rules are `src/pages/premieres.css`.

The same footer on every page: three short lines (D-42; the list of links above them went in D-44, since the menu holds every one): who we are not (fan-made, not affiliated, whose trademarks), how to read it (Eastern times, updated every morning, Bravo first, the rest tagged), and where it comes from (our own words, official links, TVmaze under CC BY-SA 4.0). It is the one place that says these: no page repeats them above it. No personal credit: that lives on `/about`. 

---

## 5. Colour rules

- **Gold on a button, a switch or a tag means Peacock, and nothing else.** The gold gradient is the main Watch action; lists use the soft tint.
- **Two warm yellows are allowed that are not Peacock** (D-18, D-30): the amber end of the logo mark, and a show whose own colour is yellow (its tile, and in dark its countdown numbers, D-23). Air times are no longer yellow in dark mode (D-30). Nothing else may be yellow or gold.
- **A show's colour is identity.** The tile, the dot, the light on an open row's edge, the glow on that show's own page, the wash on its Christmas pick, and in dark the numbers of its premiere countdown (D-23). Never a button, never a status.
- **Cyan to violet is "picked".** Switches, the one main button, a pressed chip. Always with dark letters.
- **Pink to violet is the brand, in words only:** the Tonight heading in light mode and one headline word per page. In dark the Tonight heading wears its shows' colours (step 3).
- **Status is mint, sky, rose or grey** (section 4.4).
- **Glow is for three things only** (Brent, Dec 11): the Tonight card (its ring and edge glow, only in the colours of the shows on it), the Bravo and Peacock switch, and the main Peacock button. Week and day cards don't glow. In dark mode a show's neon marks (its icon, its countdown numbers, its tile and its bar on a show page) carry a faint light of their own colour, the way neon does; that is the show's colour, not a glow, and it never sits behind words. Headings and plain buttons don't glow.
- **Every text and control pair passes WCAG AA** (4.5 to 1 for text, 3 to 1 for large text), in both themes, measured over the plain page **and** over every glow colour at full strength. The table is worked out from the tokens every time the pages are built, and a failing pair is fixed before a PR opens. Phase D's table had 33 pairs and 24 show tiles, all passing; the lowest text pair was the ★ Iconic chip at 4.57 to 1.

---

## 6. Motion

- Transitions run 0.2 to 0.35 s on `--ease`. Nothing bounces. One stated exception (Brent, Dec 12, 2026): a card's edge light fades **in** over 0.7 s on a gentle ease-in-out (`cubic-bezier(.4,0,.2,1)`), so it never snaps on; it fades out at the usual 0.35 s.
- **Motion never moves the thing you're about to tap.** Only light, the show tile and the arrow move.
- **A mouse gets hover; a finger gets the press.** Hover styles sit inside `@media (hover: hover)`.
  - A card's edge lights up under the pointer, in the show's colours where the card has them. The light is on the edge only, so it never sits behind text.
  - On a row, the show tile tips and glows, the edge light previews, and the arrow dips.
  - A text link's underline rises into place. The play mark on a Peacock pill steps forward.
  - On a press, the show tile shrinks slightly.
- **Opening a row** (Brent, Dec 12, 2026): the row you tapped never moves. Its panel grows open from nothing and shrinks back closed (0.35 s; a browser that cannot animate to "auto" just shows it). The show's icon turns in from half size and flares in the show's colour as it lands, with no overshoot; in the Bravo view the room it takes above the time grows, so the time glides up. The panel's lines rise in one after another, 50 ms apart. An open row has 18 px of room below it and the row's own side padding at the bottom of its panel. **Its wash slides across to the far edge as it opens, and back as it closes** (0.7 s, `--wstop`, D-42): only where the colour ends moves, never how strong it starts, so the words' contrast is the same all the way. Reduced motion turns all of it off.
- **The menu** (Brent, Dec 16, 2026; the one place a sheet's links move, at his ask): the sheet grows out of the button's corner from 94% size while it fades in (0.22 s), its links rise 6 px and fade in one after another in the menu's order (9 ms apart after a 60 ms wait), and it leaves with the same motion, faster (0.18 s). The three lines on the button turn into an X while the sheet is open (0.25 s) and back as it closes. No overshoot. A browser that cannot animate a closing popover just closes it at once.
- On every device: an opening row fades and settles in, a fold glides open and shut, and one page cross-fades into the next.
- Always-on motion is limited to tonight's card: the ring and the glow's slow pulse (both dark mode only), the slow drift of its rows' wash (16 s, there and back), the "On now" pulse (the pill's dot and the row's icon).
- `prefers-reduced-motion: reduce` turns all of it off: transitions, animations and smooth scroll.
- The fold glide (`interpolate-size`) and the page cross-fade (`@view-transition`) are new. A browser without them opens a fold and changes page at once. That is a complete experience, not a bug.

---

## 7. Copy

- Short, plain, fan-friendly. Lead with the fan name (RHONY, not "The Real Housewives of New York City") in titles. On a show's page the small line with the full name sits inside the main heading (D-57), so a search engine reads both; it looks the same as before.
- Synopses in our own words, one or two lines.
- Numbers and times: `S12 E3`, `8:00 PM ET`, `Fri 6 AM ET`.
- Section headings have no trailing full stop.
- No exclamation points in UI. No "click here."
- Bravo's own schedule is the top source. Anything else is tagged (section 4.4).

---

## 8. Accessibility checklist (every PR)

- [ ] 44 px tap targets
- [ ] Visible focus on everything interactive
- [ ] `aria-label` on any button whose text doesn't name the episode or show
- [ ] Contrast AA in **both** themes (the build's table has no failures)
- [ ] No sideways scrolling at 430 px
- [ ] Works with JavaScript off, with reduced motion and with reduced transparency (glass turns solid, blur stops)
- [ ] Failures say so (section 4.9)
- [ ] Section jumps land correctly at 430 px

## 9. Before you ship

1. Does anything that does the same job look different? Fix it (rule 1.1).
2. Is anything gold that isn't Peacock, or coloured like a show that isn't that show? Fix it (section 5).
3. Rebuild (never hand-edit generated files) and check 430 / 1180 / 1920 in light and dark.
4. Stay inside the size budgets in `docs/v2/PLAN.md` section 2.9: the homepage's HTML plus shared CSS and JS is 43,000 bytes after gzip (D-54). Make the page leaner before asking for more; only Brent can change a budget.
5. Open a PR; Brent checks it before merging (there are no Netlify deploy previews since PR 154, so name the pages to look at).

## 10. Not settled yet

These are honest gaps, not rules. Each is decided in the phase named.

- **Never tested on a real iPhone.** Every check of Afterglow ran in headless Chromium: no iPhone, no Safari, no screen reader. The ring's mask, the glass blur on older iPhones, the tab bar beside Safari's own toolbar and the 16 px form fields need Brent's iPhone pass before cutover.
- **Not drawn by Afterglow:** loading states (the pages are built ahead, so nothing waits), Past 7 days, the Watch guide and the open row on the desktop week list. They keep v2's look in Afterglow's colours.
- **Tool cards on the Extras hub no longer lift on hover.** Phase 4A (Dec 11) took the 3 px lift out, as section 6 says; Brent can ask for it back as a stated exception.
- **One line of v1 copy breaks section 7:** the contact form's "Thanks, your message was sent! 💌". Phase 3B (the About page) rewrites it or Brent keeps it.
- **Proposed show colours.** RHOM still wears the colour Claude chose for Trip Atlas (D-27). Since Afterglow step 1 (D-30): RHOBH and RHOA wear Afterglow's hues; RHOC is `#ff6a3d` / `#a63412` and RHOD `#c084fc` / `#5b21b6`, Claude's picks to stop them sitting on top of RHOA and RHORI. None is checked against Bravo's key art; Brent can change any of them.
- **Extras pages with no mockup** (Iconic, RHOBH season 1) were built in Phase 4A from the approved parts (D-26), and the Watch guide and its 13 franchise guides in Phase 4B (D-28). Brent judges them on the preview and they can be polished later. Extras has one look on `v2` now.
- **Two more proposed show colours** (Phase 4B): Dubai `#c8e66a` / `#55741a` (tile code `DXB`) and D.C. `#b4c7e0` / `#3d5578`. Claude's picks, not checked against Bravo's key art; they pass the contrast rule (N20).
- **The planner reports nothing** to the stats. None of the 19 event names fits a planner control; a new one is Brent's call.
- **Three labels are 10.5 px, under the 11 px floor** (found by the Dec 23 audit): the season pill on show pages (`.spl`, Afterglow step 6) and the day and month letters of the date tiles (`.dt` on show pages, step 6; `.pt` on the homepage, step 8). No decision covers them; step 2 kept the homepage row's season pill at 11 px for this rule. Brent decides whether they go to 11 px or join the Watch pill's exception.
- **The homepage weight** is measured on every build (N01). After the consistency pass (D-42) it was within about 300 bytes of its budget, then 42,000 bytes (43,000 since D-54), with the styles no homepage part uses already moved off it, so the next homepage feature needs a trim first or Brent's call on the budget.

*Last updated Dec 13, 2026 — the consistency pass from Brent's iPhone feedback (D-42): shared spacing, one set of status colours, one top surface. Rewritten to Afterglow in its step 8 (D-30). Before that: rewritten for v2 at the end of Phase D (Dec 8, D-20). The v1 rulebook this replaces is `DESIGN.md` on `main`.*
