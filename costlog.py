#!/usr/bin/env python3
"""Measured cost log (logs/cost-log.csv, decision D-10, Track P1).

One row per run: the daily refresh, the weekly deep dive, and each build session. Numbers are MEASURED by the
platform and copied, never estimated. They are API list prices, not Brent's bill. A record that can't be read
gets a row with the number cells blank and a note saying why.

SCHEDULED RUNS MEASURE THEMSELVES (Dec 9, 2026; Brent: "yes please do it"). Scheduled runs don't have the
claude-code-remote list_events tool, so the "record the run before" path below wrote a blank row every morning. Now the
daily and weekly routines run, as their last step before committing:

  python3 costlog.py self --kind daily        (or weekly)

It reads this session's own transcript (~/.claude/projects/*/<CLAUDE_CODE_SESSION_ID>.jsonl, plus any helper-agent
transcripts beside it), adds up every API call's measured token usage (each call counted once), and prices it at API
list prices (PRICES below). The work after this step (logcheck, commit, push, summary) is not in the row; the note says so.
If the transcript can't be read, it appends a blank row with the reason, as before.

A BUILD SESSION CAN MEASURE ITSELF TOO (Dec 14, 2026; Brent: "Yes, fix it"), and one run in the Claude desktop app has to:
it has no claude.ai/code link, so `previous build` can't find it and no tool can read its record later. As its last step:

  python3 costlog.py self --kind build --date YYYY-MM-DD      (the day of its first commit)

Its row holds "desktop_<session id>" where a cloud session's row holds a link, and minutes stay blank: the transcript's
start and end include the hours spent waiting for Brent. If it can't be measured, nothing is added.

Cloud build sessions (and any run whose record can be read with the tools) can still be recorded after the fact:

  1. python3 costlog.py previous daily        (or weekly, or build)
       -> names the earlier run(s) that have no row yet, found through the Claude-Session link in their commits.
  2. Read that session's record with the claude-code-remote tools (the same connector that attaches the repo):
       daily / weekly:  list_events  with session_id = that session, kinds = ["result"], limit = 100
       build:           get_session  with session_id = that session
  3. python3 costlog.py add --kind daily --date YYYY-MM-DD --session session_01...
       -> finds the tool's answer in this session's own transcript (~/.claude/projects), does the sums and appends the row.
          No numbers are typed by hand. If the transcript can't be found, save the tool's answer to a file and pass --events FILE.
     If the record can't be read at all:
     python3 costlog.py add --kind daily --date YYYY-MM-DD --session session_01... --unreadable "exact reason"

A daily or weekly `add` also prints the same row in the 14-cell shape of Brent's cross-project cost sheet
("cost sheet row: [...]"), for the routine to append to that sheet unchanged. The sheet's id lives in the scheduled
task's prompt, never in this public repo.

Columns (R-13): date, kind, minutes, model, steps, tokens_new, tokens_reread, tokens_written, tokens_out,
cost_usd_list, cost_by_model, session, note. See logs/README.md for what each one means.
The log is append-only (logcheck.py enforces it in every build).
"""
import argparse, csv, datetime as dt, glob, io, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "logs", "cost-log.csv")
HEADER = ["date", "kind", "minutes", "model", "steps", "tokens_new", "tokens_reread", "tokens_written", "tokens_out",
          "cost_usd_list", "cost_by_model", "session", "note"]
KINDS = ("daily", "weekly", "build")
SUBJECT = {"daily": r"^Daily refresh\b", "weekly": r"^Weekly deep dive\b"}
LOOK_BACK_DAYS = {"daily": 7, "weekly": 21, "build": 14}
LINK = "https://claude.ai/code/"
DESKTOP = re.compile(r"desktop_[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")  # a desktop-app session: no link to give
SHEET_TASK = {"daily": "clubhouse-daily", "weekly": "clubhouse-weekly", "build": "clubhouse-build"}
# API list prices, US dollars per million tokens: (input, cache write 5 min, cache write 1 hour, cache read, output).
# The Opus 5.5 row reproduces the platform's own measured totals already in logs/cost-log.csv to the cent (Dec 7 rows);
# the others match the table Brent's other scheduled tasks use. A model not listed here gets a blank cost and a note.
PRICES = {
    "claude-opus-5-5": (4.0, 5.0, 8.0, 0.2, 20.0),
    "claude-opus-5": (5.0, 6.25, 10.0, 0.5, 25.0),
    "claude-sonnet-5-5": (2.0, 2.5, 4.0, 0.1, 10.0),
    "claude-sonnet-5": (2.0, 2.5, 4.0, 0.2, 10.0),
    "claude-haiku-5-5": (0.1, 0.125, 0.2, 0.01, 0.5),
}


class Unreadable(Exception):
    """The record was found but can't be turned into a measured row."""


def norm_session(s):
    """Any way a session is written (link, session_..., cse_...) -> 'session_<id>'. A desktop session's id stays as it is."""
    if DESKTOP.fullmatch(s or ""):
        return s
    m = re.search(r"(?:session|cse)_([A-Za-z0-9]+)", s or "")
    if not m:
        raise ValueError(f"not a session id or link: {s!r}")
    return "session_" + m.group(1)


def session_cell(session):
    """What the session column holds: a link, or the bare id of a desktop session, which has no page to link to."""
    return session if DESKTOP.fullmatch(session) else LINK + session


def find_json(text):
    """The {"ccr": ...} object inside a claude-code-remote tool answer (it is wrapped in a few lines of text)."""
    i = (text or "").find('{"ccr"')
    if i < 0:
        return None
    try:
        return json.JSONDecoder().raw_decode(text[i:])[0].get("ccr")
    except ValueError:
        return None


def _sum_models(usage):
    """Per-model usage map -> totals. Raises Unreadable if a price isn't a list price or a number is missing."""
    if not isinstance(usage, dict) or not usage:
        raise Unreadable("the record has no per-model usage")
    tot = {"new": 0, "reread": 0, "written": 0, "out": 0, "cost": 0.0}
    by_model = []
    for model, u in usage.items():
        if u.get("costBasis") != "list":
            raise Unreadable(f"cost basis for {model} is {u.get('costBasis')!r}, not list prices")
        try:
            tot["new"] += int(u["inputTokens"]); tot["reread"] += int(u["cacheReadInputTokens"])
            tot["written"] += int(u["cacheCreationInputTokens"]); tot["out"] += int(u["outputTokens"])
            cost = float(u["costUSD"])
        except (KeyError, TypeError, ValueError):
            raise Unreadable(f"usage for {model} is missing a number")
        tot["cost"] += cost
        by_model.append((cost, model))
    by_model.sort(reverse=True)
    return tot, by_model


def _usage_of(cat, first_in_session):
    """The per-model usage of one turn. modelUsage is a running total for the whole session, so it only stands in
    for the first turn of a session."""
    if "model_usage_since_last_result" in cat:
        return cat["model_usage_since_last_result"] or {}
    return (cat.get("modelUsage") or {}) if first_in_session else None


def row_from_results(ccr, kind, date, session, note=""):
    """A daily or weekly row from list_events(kinds=["result"]). Counts only the run itself: the turn(s) the schedule
    started. Other turns in the same session (someone asking a follow-up) are not part of the run and are noted.
    If the scheduled turn stopped before doing any work (a usage limit, say), the next turn did the run and is counted."""
    ccr = ccr or {}
    results = []
    for ev in ccr.get("data") or []:
        cat = ((ev.get("result") or {}).get("internal_anthropic_catchall")) or {}
        if "num_turns" in cat or "modelUsage" in cat:
            results.append((ev.get("created_at") or "", cat))
    results.sort(key=lambda r: r[0])
    more = bool(ccr.get("has_more"))
    if not results:
        raise Unreadable("no result event in the session record" + (" (older pages not read)" if more else ""))
    ended = {id(cat): at for at, cat in results}
    turns = []  # (result, usage, started by the schedule?)
    for i, (_, cat) in enumerate(results):
        usage = _usage_of(cat, first_in_session=(i == 0 and not more))
        turns.append((cat, usage, (cat.get("origin") or {}).get("subkind") == "scheduled-trigger"))
    sched = [t for t in turns if t[2]]
    notes = [note] if note else []
    if not sched and more:
        raise Unreadable("the scheduled turn isn't in the pages that were read; read the older pages (before_id = first_id) and try again")
    if any(t[1] is None for t in sched):
        raise Unreadable("a scheduled turn has no usage of its own in the record")
    counted = [t for t in sched if t[1]]
    if len(counted) > 1:
        notes.append(f"{len(counted)} turns started by the schedule, added together")
    if not counted:
        after = turns[turns.index(sched[-1]) + 1:] if sched else turns
        nxt = next((t for t in after if t[1]), None)
        if nxt is None:
            raise Unreadable("no turn in the session record has any usage" + (f" (the scheduled turn stopped with {sched[0][0].get('api_error')})" if sched and sched[0][0].get("api_error") else ""))
        counted = [nxt]
        if sched:
            why = sched[0][0].get("api_error") or "no work done"
            notes.append(f"the scheduled turn stopped at once ({why}); the next turn did the run and is the one counted")
        else:
            notes.append("first turn of the session; it was not started by the schedule")
    others = sum(1 for t in turns if t[1] and not any(t is c for c in counted))
    if others:
        notes.append(f"{'at least ' if more else ''}{others} other turn{'s' if others != 1 else ''} in the same session not counted")
    tot = {"new": 0, "reread": 0, "written": 0, "out": 0, "cost": 0.0}
    per_model, ms, steps = {}, 0.0, 0
    for cat, usage, _ in counted:
        t, by_model = _sum_models(usage)
        for k in tot:
            tot[k] += t[k]
        for cost, model in by_model:
            per_model[model] = per_model.get(model, 0.0) + cost
        try:
            ms += float(cat["duration_ms"]); steps += int(cat["num_turns"])
        except (KeyError, TypeError, ValueError):
            raise Unreadable("the result event has no duration or step count")
    by_model = sorted(((c, m) for m, c in per_model.items()), reverse=True)
    row = _row(date, kind, f"{ms / 60000:.1f}", by_model[0][1], str(steps), tot, by_model, session, "; ".join(notes))
    first = counted[0][0]
    row["_started"] = ny_clock(ended.get(id(first), ""), first.get("duration_ms"))  # not a log column; only for the cost sheet
    return row


def row_from_totals(ccr, kind, date, session, note=""):
    """A build-session row from get_session: whole-session totals. Steps, minutes and the per-model split aren't in that record."""
    usage = ((ccr or {}).get("external_metadata") or {}).get("usage")
    if not isinstance(usage, dict):
        raise Unreadable("the session record has no usage totals")
    try:
        tot = {"new": int(usage["input_tokens"]), "reread": int(usage["cache_read_tokens"]), "written": int(usage["cache_write_tokens"]),
               "out": int(usage["output_tokens"]), "cost": float(usage["cost_usd"])}
    except (KeyError, TypeError, ValueError):
        raise Unreadable("the session's usage totals are missing a number")
    model = ((ccr.get("external_metadata") or {}).get("last_served_model") or (ccr.get("session_context") or {}).get("model") or "")
    notes = ["whole-session totals as read on " + dt.date.today().isoformat() + "; steps, minutes and per-model split not in the record"]
    if note:
        notes.insert(0, note)
    return _row(date, kind, "", model, "", tot, [], session, "; ".join(notes))


def _row(date, kind, minutes, model, steps, tot, by_model, session, note):
    return {"date": date, "kind": kind, "minutes": minutes, "model": model, "steps": steps,
            "tokens_new": str(tot["new"]), "tokens_reread": str(tot["reread"]), "tokens_written": str(tot["written"]),
            "tokens_out": str(tot["out"]), "cost_usd_list": f"{tot['cost']:.4f}",
            "cost_by_model": ";".join(f"{m}={c:.4f}" for c, m in by_model), "session": session_cell(session), "note": note}


def blank_row(date, kind, session, why):
    row = dict.fromkeys(HEADER, "")
    row.update(date=date, kind=kind, session=session_cell(session), note="not measured: " + why)
    return row


def ny_clock(ended_iso, duration_ms):
    """When a turn started, as HH:MM in New York: its end time minus how long it ran. "" if either is unreadable."""
    try:
        end = dt.datetime.fromisoformat(str(ended_iso).replace("Z", "+00:00"))
        start = end - dt.timedelta(milliseconds=float(duration_ms))
        from zoneinfo import ZoneInfo
        return start.astimezone(ZoneInfo("America/New_York")).strftime("%H:%M")
    except Exception:
        return ""


def sheet_row(row):
    """The row in the 14-cell shape of Brent's cross-project cost sheet (one sheet for all his scheduled tasks):
    date, start time (New York), task, minutes, model(s), steps, the four token counts, cost, cost by model, session, note.
    Every number is the log row's own number; nothing is recalculated. Blank cells stay blank."""
    def num(text, kind):
        return kind(text) if text != "" else ""

    def short(model):
        return model[len("claude-"):] if model.startswith("claude-") else model

    pairs = [part.split("=", 1) for part in row["cost_by_model"].split(";") if "=" in part]
    models = "+".join(sorted(short(m) for m, _ in pairs)) or short(row["model"])
    return [row["date"], row.get("_started", ""), SHEET_TASK[row["kind"]], num(row["minutes"], float), models, num(row["steps"], int),
            num(row["tokens_new"], int), num(row["tokens_reread"], int), num(row["tokens_written"], int), num(row["tokens_out"], int),
            num(row["cost_usd_list"], float), "; ".join(f"{short(m)} ${c}" for m, c in pairs), row["session"], row["note"]]


def read_log(path=LOG):
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def logged_sessions(path=LOG):
    out = set()
    for r in read_log(path):
        try:
            out.add(norm_session(r.get("session", "")))
        except ValueError:
            pass
    return out


def append(row, path=LOG):
    """Append one row (creating the file with its header first). Never rewrites anything. False if that session already has a row."""
    if norm_session(row["session"]) in logged_sessions(path):
        return False
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    if not new:
        with open(path, "rb") as f:
            f.seek(-1, os.SEEK_END)
            ends_clean = f.read(1) == b"\n"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(HEADER)
        elif not ends_clean:
            f.write("\n")
        w.writerow([row[h] for h in HEADER])
    return True


# ---- finding the tool's answer in this session's own transcript ------------------------------------------------

def _texts(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(x.get("text", "") for x in content if isinstance(x, dict))
    return ""


def answers_in_transcript(path, session, tool):
    """Every answer the `tool` gave for `session` inside one transcript file (.jsonl), in order."""
    want, ids, pending, out = norm_session(session), set(), [], []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if "tool_use" not in line and "tool_result" not in line:
                    continue
                try:
                    content = (json.loads(line).get("message") or {}).get("content")
                except (ValueError, AttributeError):
                    continue
                for it in content if isinstance(content, list) else []:
                    if not isinstance(it, dict):
                        continue
                    if it.get("type") == "tool_use" and str(it.get("name", "")).endswith(tool):
                        try:
                            if norm_session((it.get("input") or {}).get("session_id", "")) == want:
                                ids.add(it.get("id"))
                        except ValueError:
                            pass
                    elif it.get("type") == "tool_result":
                        pending.append((it.get("tool_use_id"), _texts(it.get("content"))))
    except OSError:
        return out
    for tid, text in pending:
        if tid in ids:
            m = re.search(r"Full output saved to: (\S+)", text)  # very long answers are saved beside the transcript
            if m and '{"ccr"' not in text:
                try:
                    with open(m.group(1), encoding="utf-8", errors="replace") as f:
                        text = f.read()
                except OSError:
                    pass
            out.append(text)
    return out


def transcript_answers(session, tool, base=None):
    """Every answer the `tool` (list_events or get_session) gave for `session` in the transcripts on this machine, oldest first."""
    base = base or os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "projects")
    out = []
    for path in sorted(glob.glob(os.path.join(base, "**", "*.jsonl"), recursive=True), key=os.path.getmtime):
        out += answers_in_transcript(path, session, tool)
    return out


def answers_in_file(path, session, tool):
    """--events FILE: either a transcript (.jsonl, e.g. a helper agent's) or the tool's answer saved as text."""
    found = answers_in_transcript(path, session, tool)
    if found:
        return found
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    return [text] if '{"ccr"' in text else []


def merged_events(texts):
    """Several list_events pages for one session -> one record (events de-duplicated).
    Pages are read newest first, so older events may still be unread unless one page reached the start of the session
    (that page has no has_more)."""
    seen, data, pages = set(), [], []
    for t in texts:
        ccr = find_json(t)
        if not ccr:
            continue
        pages.append(ccr)
        for ev in ccr.get("data") or []:
            key = ((ev.get("result") or {}).get("uuid")) or json.dumps(ev, sort_keys=True)[:200]
            if key not in seen:
                seen.add(key); data.append(ev)
    if not pages:
        return None
    return {"data": data, "has_more": all(bool(p.get("has_more")) for p in pages)}


# ---- a run measuring itself from its own transcript ------------------------------------------------------------

def own_transcripts(sid, base=None):
    """This session's transcript files: the main one plus helper-agent transcripts kept beside it."""
    base = base or os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "projects")
    if not sid:
        return []
    files = glob.glob(os.path.join(base, "*", sid + ".jsonl"))
    files += glob.glob(os.path.join(base, "*", sid, "**", "*.jsonl"), recursive=True)
    return sorted(set(files))


def _model_key(model):
    m = re.sub(r"\[.*?\]$", "", model or "")
    m = re.sub(r"-\d{8}$", "", m)
    return m if m.startswith("claude-") else "claude-" + m


def row_from_transcripts(paths, kind, date, session, note=""):
    """A row for the run that is still going, from its own transcript(s). Each API call is counted once (a call's
    content blocks share one message id). Raises Unreadable when nothing measurable is found."""
    calls, stamps = {}, []
    for path in paths:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    try:
                        d = json.loads(line)
                    except ValueError:
                        continue
                    if d.get("timestamp"):
                        stamps.append(d["timestamp"])
                    m = d.get("message")
                    if d.get("type") != "assistant" or not isinstance(m, dict):
                        continue
                    u = m.get("usage") or {}
                    if not (u.get("output_tokens") or u.get("input_tokens") or u.get("cache_read_input_tokens")):
                        continue
                    calls[(path, m.get("id") or len(calls))] = (_model_key(m.get("model")), u)
        except OSError:
            continue
    if not calls:
        raise Unreadable("no API usage found in this session's transcript")
    tot = {"new": 0, "reread": 0, "written": 0, "out": 0, "cost": 0.0}
    per_model, unpriced = {}, set()
    for model, u in calls.values():
        new = int(u.get("input_tokens") or 0); read = int(u.get("cache_read_input_tokens") or 0)
        out = int(u.get("output_tokens") or 0)
        cc = u.get("cache_creation") or {}
        if cc:
            w5, w1 = int(cc.get("ephemeral_5m_input_tokens") or 0), int(cc.get("ephemeral_1h_input_tokens") or 0)
        else:
            w5, w1 = int(u.get("cache_creation_input_tokens") or 0), 0
        tot["new"] += new; tot["reread"] += read; tot["written"] += w5 + w1; tot["out"] += out
        p = PRICES.get(model)
        if not p:
            unpriced.add(model)
            continue
        per_model[model] = per_model.get(model, 0.0) + (new * p[0] + w5 * p[1] + w1 * p[2] + read * p[3] + out * p[4]) / 1e6
    tot["cost"] = sum(per_model.values())
    by_model = sorted(((c, m) for m, c in per_model.items()), reverse=True)
    notes = [note] if note else []
    if kind == "build":
        notes.append("measured by the session itself from its own transcript at the cost step; anything after it is not included")
    else:
        notes.append("measured by the run itself from its own transcript at the cost step; the commit and push after it are not included")
    if len(paths) > 1:
        notes.append(f"includes {len(paths) - 1} helper transcript{'s' if len(paths) > 2 else ''}")
    stamps.sort()
    try:
        t0 = dt.datetime.fromisoformat(stamps[0].replace("Z", "+00:00"))
        t1 = dt.datetime.fromisoformat(stamps[-1].replace("Z", "+00:00"))
        minutes = f"{(t1 - t0).total_seconds() / 60:.1f}"
    except (IndexError, ValueError):
        t0, minutes = None, ""
    if kind == "build":
        minutes = ""  # start to finish includes the hours a chat session waits for Brent
    model = by_model[0][1] if by_model else sorted(unpriced)[0]
    row = _row(date, kind, minutes, model, str(len(calls)), tot, by_model, session, "")
    if unpriced:
        row["cost_usd_list"], row["cost_by_model"] = "", ""
        notes.append("no list price for " + ", ".join(sorted(unpriced)) + ", so no cost")
    row["note"] = "; ".join(notes)
    if t0 is not None:
        try:
            from zoneinfo import ZoneInfo
            row["_started"] = t0.astimezone(ZoneInfo("America/New_York")).strftime("%H:%M")
        except Exception:
            pass
    return row


def today_ny():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    except Exception:
        return dt.date.today().isoformat()


# ---- which earlier runs still need a row ------------------------------------------------------------------------

def _git(*args):
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, text=True).stdout


def ny_date(iso):
    """A commit's date as a New York calendar date (standard library only; falls back to the commit's own offset)."""
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))  # git writes UTC as Z, which Python 3.9 and 3.10 can't read
    try:
        from zoneinfo import ZoneInfo
        return t.astimezone(ZoneInfo("America/New_York")).date().isoformat()
    except Exception:
        return t.date().isoformat()


def previous(kind, today=None):
    """Earlier runs of this kind whose session has no row yet: [(date, session, short commit, subject)], oldest first."""
    today = today or dt.date.today()
    since = (today - dt.timedelta(days=LOOK_BACK_DAYS[kind])).isoformat()
    fmt = "%h%x09%aI%x09%s%x09%(trailers:key=Claude-Session,valueonly,separator=%x20)"
    lines = _git("log", "--all" if kind == "build" else "HEAD", f"--since={since}", "--reverse", f"--format={fmt}").splitlines()
    me = os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID", "")
    mine = norm_session(me) if me else None
    done, out, seen = logged_sessions(), [], set()
    routine = re.compile("|".join(SUBJECT.values()))
    for line in lines:
        parts = line.split("\t")
        if len(parts) < 4 or not parts[3].strip():
            continue
        try:
            sess = norm_session(parts[3])
        except ValueError:
            continue
        subj = parts[2]
        if kind == "build":
            if routine.search(subj):
                seen.add(sess)  # a routine's session is never a build session, even if it committed again later
                continue
        elif not re.search(SUBJECT[kind], subj):
            continue
        if sess in done or sess in seen or sess == mine:
            continue
        seen.add(sess)
        out.append((ny_date(parts[1]), sess, parts[0], subj))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Measured cost log: logs/cost-log.csv (see the top of costlog.py)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("previous", help="list earlier runs that have no row yet")
    p.add_argument("kind", choices=KINDS)
    me = sub.add_parser("self", help="measure THIS run or build session from its own transcript and append its row")
    me.add_argument("--kind", required=True, choices=KINDS)
    me.add_argument("--date", default=None, help="the run's day (New York), YYYY-MM-DD; default today. A build needs it: the day of its first commit")
    me.add_argument("--note", default="", help="extra note for the row")
    me.add_argument("--log", default=LOG, help=argparse.SUPPRESS)
    me.add_argument("--transcripts", default=None, help=argparse.SUPPRESS)  # tests: a projects folder to read instead
    a = sub.add_parser("add", help="append one measured row")
    a.add_argument("--kind", required=True, choices=KINDS)
    a.add_argument("--date", required=True, help="the day the run happened (New York), YYYY-MM-DD")
    a.add_argument("--session", required=True, help="the run's session id or link")
    a.add_argument("--events", action="append", metavar="FILE",
                   help="a file holding the tool's answer, or a transcript (.jsonl) that holds it; may be repeated "
                        "(default: look in this session's transcripts)")
    a.add_argument("--unreadable", metavar="WHY", help="the record can't be read: append a blank row with this note")
    a.add_argument("--note", default="", help="extra note for the row")
    a.add_argument("--log", default=LOG, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)

    if args.cmd == "previous":
        runs = previous(args.kind)
        if not runs:
            print(f"Nothing to record: every {args.kind} run found in the last {LOOK_BACK_DAYS[args.kind]} days of commits already has a row.")
            return 0
        tool = "get_session" if args.kind == "build" else 'list_events (kinds ["result"], limit 100)'
        for date, sess, commit, subj in runs:
            print(f"Record this {args.kind} run: {date}  {sess}  (commit {commit}: {subj[:60]})")
            print(f"  1. call {tool} with session_id \"{sess}\"")
            print(f"  2. python3 costlog.py add --kind {args.kind} --date {date} --session {sess}")
        return 0

    if args.cmd == "self":
        if args.kind == "build" and not args.date:
            ap.error("a build needs --date: the day of its first commit (New York), YYYY-MM-DD")
        date = args.date or today_ny()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            ap.error("--date must be YYYY-MM-DD")
        raw = os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID", "")
        if not raw and args.kind == "build":
            raw = "desktop_" + os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        try:
            session = norm_session(raw)
        except ValueError:
            if args.kind == "build":
                print("This session's id (CLAUDE_CODE_SESSION_ID) isn't set, so its transcript can't be found; nothing added.", file=sys.stderr)
                return 2
            print("This session's id (CLAUDE_CODE_REMOTE_SESSION_ID) isn't set, so the row can't be linked to the run; nothing added.", file=sys.stderr)
            return 2
        if session in logged_sessions(args.log):
            print(f"already logged: {session} has a row in the cost log; nothing added")
            return 0
        paths = own_transcripts(os.environ.get("CLAUDE_CODE_SESSION_ID", ""), args.transcripts)
        try:
            if not paths:
                raise Unreadable("this session's transcript was not found")
            row = row_from_transcripts(paths, args.kind, date, session, args.note)
        except Unreadable as ex:
            if args.kind == "build":  # no blank row: one row per session, so it would keep the real numbers out later
                print(f"Could not measure this session ({ex}); nothing added.", file=sys.stderr)
                return 3
            row = blank_row(date, args.kind, session, str(ex))
            print(f"Could not measure this run ({ex}); appending a blank row with that reason. Add a fail-log row (source cost_log).", file=sys.stderr)
        append(row, args.log)
        out = io.StringIO()
        csv.writer(out, lineterminator="\n").writerow([row[h] for h in HEADER])
        print("added to logs/cost-log.csv: " + out.getvalue().strip())
        if args.kind != "build":  # the sheet is for scheduled runs
            print("cost sheet row: " + json.dumps(sheet_row(row), ensure_ascii=False))
        return 0

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.date):
        ap.error("--date must be YYYY-MM-DD")
    try:
        session = norm_session(args.session)
    except ValueError as ex:
        ap.error(str(ex))
    if session in logged_sessions(args.log):
        print(f"already logged: {session} has a row in the cost log; nothing added")
        return 0
    if args.unreadable is not None:
        if not args.unreadable.strip():
            ap.error("--unreadable needs the exact reason")
        row = blank_row(args.date, args.kind, session, args.unreadable.strip())
    else:
        tool = "get_session" if args.kind == "build" else "list_events"
        texts = transcript_answers(session, tool)
        for path in args.events or []:
            texts += answers_in_file(path, session, tool)
        if not texts:
            print(f"No {tool} answer for {session} was found. Call {tool} for that session first (see `python3 costlog.py previous {args.kind}`), "
                  f"or pass --events FILE, or record it as not measured with --unreadable \"why\".", file=sys.stderr)
            return 2
        try:
            if args.kind == "build":
                ccr = find_json(texts[-1])
                if not ccr:
                    raise Unreadable("the tool's answer holds no session record")
                row = row_from_totals(ccr, args.kind, args.date, session, args.note)
            else:
                ccr = merged_events(texts)
                if not ccr or not ccr["data"]:
                    raise Unreadable("the tool's answer holds no events")
                row = row_from_results(ccr, args.kind, args.date, session, args.note)
        except Unreadable as ex:
            print(f"Could not measure {session}: {ex}.\nIf it really can't be read, record that honestly:\n"
                  f"  python3 costlog.py add --kind {args.kind} --date {args.date} --session {session} --unreadable \"{ex}\"", file=sys.stderr)
            return 3
    if not append(row, args.log):
        print(f"already logged: {session}; nothing added")
        return 0
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerow([row[h] for h in HEADER])
    print("added to logs/cost-log.csv: " + out.getvalue().strip())
    if args.kind != "build":
        print("cost sheet row: " + json.dumps(sheet_row(row), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
