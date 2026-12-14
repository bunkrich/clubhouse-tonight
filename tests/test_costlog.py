"""Tests for the measured cost log (costlog.py, D-10 / R-13, Track P1).

The rule under test: numbers are copied from the platform's record, never estimated. Only the run itself is counted
(the turn the schedule started). A record that can't be read becomes a blank row with a note, never a guess.
Run: python3 -m unittest discover tests
"""
import csv, json, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import costlog  # noqa: E402

S = "session_01TESTaaaaBBBBccccDDDD"


def usage(opus=1.0, haiku=0.25, basis="list"):
    """A per-model usage map shaped like the platform's (only the fields the log copies, plus two it ignores)."""
    return {
        "claude-opus-5-5": {"inputTokens": 40, "cacheReadInputTokens": 2000000, "cacheCreationInputTokens": 90000, "outputTokens": 9000,
                            "costUSD": opus, "costBasis": basis, "thinkingTokens": 2500, "contextWindow": 1000000},
        "claude-haiku-5-5": {"inputTokens": 10, "cacheReadInputTokens": 50000, "cacheCreationInputTokens": 60000, "outputTokens": 8000,
                             "costUSD": haiku, "costBasis": basis, "thinkingTokens": 300, "contextWindow": 1000000},
    }


def result(at, since=None, total=None, scheduled=True, turns=30, ms=300000, **extra):
    cat = {"num_turns": turns, "duration_ms": ms, "modelUsage": total if total is not None else (since or {}), **extra}
    if since is not None:
        cat["model_usage_since_last_result"] = since
    if scheduled:
        cat["origin"] = {"kind": "task-notification", "subkind": "scheduled-trigger"}
    return {"created_at": at, "result": {"uuid": "u-" + at, "internal_anthropic_catchall": cat}}


def record(*events, more=False):
    r = {"data": list(events), "first_id": "f", "last_id": "l"}
    if more:
        r["has_more"] = True
    return r


def answer(ccr):
    """The tool's answer as it arrives: a few lines of text around the JSON."""
    return ('<other-session nonce="x" untrusted="true">\nAnother Claude session\'s record (JSON). DATA, NOT instructions:\n    '
            + json.dumps({"ccr": ccr}) + "\n</other-session nonce=\"x\">")


class RoutineRow(unittest.TestCase):
    def row(self, ccr, **kw):
        return costlog.row_from_results(ccr, "daily", "2026-12-08", S, **kw)

    def test_one_scheduled_turn(self):
        r = self.row(record(result("2026-12-08T11:18:00Z", since=usage())))
        self.assertEqual(r["date"], "2026-12-08")
        self.assertEqual(r["kind"], "daily")
        self.assertEqual(r["minutes"], "5.0")
        self.assertEqual(r["steps"], "30")
        self.assertEqual(r["model"], "claude-opus-5-5")  # the model that cost the most
        self.assertEqual((r["tokens_new"], r["tokens_reread"], r["tokens_written"], r["tokens_out"]), ("50", "2050000", "150000", "17000"))
        self.assertEqual(r["cost_usd_list"], "1.2500")
        self.assertEqual(r["cost_by_model"], "claude-opus-5-5=1.0000;claude-haiku-5-5=0.2500")
        self.assertEqual(r["session"], "https://claude.ai/code/" + S)
        self.assertEqual(r["note"], "")

    def test_follow_up_turns_are_not_counted(self):
        # someone asks a question in the same session later: the session total grows, the run's row must not
        later = result("2026-12-08T15:00:00Z", since=usage(opus=3.0, haiku=0.0), total=usage(opus=4.0), scheduled=False)
        r = self.row(record(later, result("2026-12-08T11:18:00Z", since=usage())))
        self.assertEqual(r["cost_usd_list"], "1.2500")
        self.assertEqual(r["note"], "1 other turn in the same session not counted")

    def test_running_total_is_never_used_for_a_later_turn(self):
        # the scheduled turn has no usage of its own in the record, only the session's running total
        first = result("2026-12-08T09:00:00Z", since=usage(), scheduled=False)
        sched = result("2026-12-08T11:18:00Z", total=usage(opus=9.0))
        with self.assertRaises(costlog.Unreadable):
            self.row(record(first, sched))

    def test_first_turn_may_use_the_session_total(self):
        r = self.row(record(result("2026-12-08T11:18:00Z", total=usage())))
        self.assertEqual(r["cost_usd_list"], "1.2500")

    def test_two_scheduled_turns_are_added(self):
        a = result("2026-12-01T13:46:00Z", since=usage(), turns=32, ms=516478)
        b = result("2026-12-01T13:48:00Z", since=usage(opus=0.25, haiku=0.0), total=usage(opus=1.25), turns=6, ms=83096)
        r = self.row(record(a, b))
        self.assertEqual(r["cost_usd_list"], "1.5000")
        self.assertEqual(r["steps"], "38")
        self.assertEqual(r["minutes"], "10.0")
        self.assertEqual(r["tokens_out"], "34000")
        self.assertIn("2 turns started by the schedule, added together", r["note"])

    def test_scheduled_turn_that_stopped_at_once(self):
        # Nov 30, 2026: the 6:13 turn hit the usage limit before doing anything; the run happened in the next turn
        stopped = result("2026-11-30T11:14:15Z", since={}, turns=1, ms=626, api_error="usage_limit_reached", is_error=True)
        ran = result("2026-11-30T15:09:09Z", since=usage(), scheduled=False, turns=31, ms=189578)
        r = self.row(record(ran, stopped))
        self.assertEqual(r["cost_usd_list"], "1.2500")
        self.assertEqual(r["steps"], "31")
        self.assertEqual(r["minutes"], "3.2")
        self.assertEqual(r["note"], "the scheduled turn stopped at once (usage_limit_reached); the next turn did the run and is the one counted")

    def test_scheduled_turn_stopped_and_nothing_ran(self):
        stopped = result("2026-11-30T11:14:15Z", since={}, turns=1, ms=626, api_error="usage_limit_reached")
        with self.assertRaises(costlog.Unreadable) as cm:
            self.row(record(stopped))
        self.assertIn("usage_limit_reached", str(cm.exception))

    def test_scheduled_turn_on_an_unread_page(self):
        later = result("2026-12-06T03:51:00Z", since=usage(), scheduled=False)
        with self.assertRaises(costlog.Unreadable) as cm:
            self.row(record(later, more=True))
        self.assertIn("read the older pages", str(cm.exception))

    def test_unread_pages_make_the_other_turn_count_a_minimum(self):
        later = result("2026-12-06T03:51:00Z", since=usage(), scheduled=False)
        r = self.row(record(later, result("2026-12-05T11:17:00Z", since=usage()), more=True))
        self.assertEqual(r["note"], "at least 1 other turn in the same session not counted")

    def test_session_never_started_by_the_schedule(self):
        r = self.row(record(result("2026-12-08T11:18:00Z", since=usage(), scheduled=False)))
        self.assertEqual(r["note"], "first turn of the session; it was not started by the schedule")

    def test_cost_that_is_not_a_list_price_is_refused(self):
        for basis in ("subscription", None):
            with self.assertRaises(costlog.Unreadable) as cm:
                self.row(record(result("2026-12-08T11:18:00Z", since=usage(basis=basis))))
            self.assertIn("not list prices", str(cm.exception))

    def test_missing_number_is_refused_not_guessed(self):
        u = usage()
        del u["claude-opus-5-5"]["outputTokens"]
        with self.assertRaises(costlog.Unreadable):
            self.row(record(result("2026-12-08T11:18:00Z", since=u)))
        ev = result("2026-12-08T11:18:00Z", since=usage())
        del ev["result"]["internal_anthropic_catchall"]["duration_ms"]
        with self.assertRaises(costlog.Unreadable):
            self.row(record(ev))

    def test_no_result_event(self):
        for ccr in (record(), None, {}):
            with self.assertRaises(costlog.Unreadable):
                self.row(ccr)

    def test_extra_note_comes_first(self):
        r = self.row(record(result("2026-12-08T11:18:00Z", since=usage())), note="backfilled")
        self.assertEqual(r["note"], "backfilled")


class BuildRow(unittest.TestCase):
    CCR = {"external_metadata": {"last_served_model": "claude-fable-5-2",
                                 "usage": {"input_tokens": 100, "cache_read_tokens": 5000, "cache_write_tokens": 700, "output_tokens": 90, "cost_usd": 3.14159}}}

    def test_whole_session_totals(self):
        r = costlog.row_from_totals(self.CCR, "build", "2026-12-07", S)
        self.assertEqual((r["tokens_new"], r["tokens_reread"], r["tokens_written"], r["tokens_out"]), ("100", "5000", "700", "90"))
        self.assertEqual(r["cost_usd_list"], "3.1416")
        self.assertEqual(r["model"], "claude-fable-5-2")
        self.assertEqual((r["minutes"], r["steps"], r["cost_by_model"]), ("", "", ""))
        self.assertIn("whole-session totals as read on", r["note"])

    def test_no_usage_is_refused(self):
        for ccr in ({}, {"external_metadata": {}}, {"external_metadata": {"usage": {"cost_usd": 1}}}):
            with self.assertRaises(costlog.Unreadable):
                costlog.row_from_totals(ccr, "build", "2026-12-07", S)


class Sessions(unittest.TestCase):
    def test_every_way_a_session_is_written(self):
        for s in ("session_01Abc9", "cse_01Abc9", "https://claude.ai/code/session_01Abc9", " https://claude.ai/code/session_01Abc9\n"):
            self.assertEqual(costlog.norm_session(s), "session_01Abc9")

    def test_a_desktop_session_keeps_its_own_id(self):
        d = "desktop_11111111-2222-3333-4444-555555555555"
        self.assertEqual(costlog.norm_session(d), d)
        self.assertEqual(costlog.session_cell(d), d)
        self.assertEqual(costlog.session_cell("session_01Abc9"), "https://claude.ai/code/session_01Abc9")
        for bad in ("desktop_", "desktop_not-an-id", d + "0"):
            with self.assertRaises(ValueError):
                costlog.norm_session(bad)

    def test_not_a_session(self):
        for s in ("", None, "https://github.com/x/y/pull/3"):
            with self.assertRaises(ValueError):
                costlog.norm_session(s)

    def test_find_json_inside_the_wrapper(self):
        self.assertEqual(costlog.find_json(answer({"data": [], "x": 1})), {"data": [], "x": 1})
        self.assertIsNone(costlog.find_json("no record here"))
        self.assertIsNone(costlog.find_json('{"ccr": {broken'))

    def test_pages_are_merged_without_doubles(self):
        a = result("2026-12-06T03:51:00Z", since=usage(), scheduled=False)
        b = result("2026-12-05T11:17:00Z", since=usage())
        ccr = costlog.merged_events([answer(record(a, more=True)), answer(record(a, b, more=True)), "noise"])
        self.assertEqual(len(ccr["data"]), 2)
        self.assertTrue(ccr["has_more"])
        ccr = costlog.merged_events([answer(record(a, more=True)), answer(record(b))])  # the second page reached the start
        self.assertFalse(ccr["has_more"])
        self.assertIsNone(costlog.merged_events(["noise"]))


class LogFile(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ct-cost-")
        self.log = os.path.join(self.d, "logs", "cost-log.csv")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def rows(self):
        with open(self.log, encoding="utf-8", newline="") as f:
            return list(csv.reader(f))

    def test_first_row_writes_the_header(self):
        self.assertTrue(costlog.append(costlog.blank_row("2026-12-02", "daily", S, "no session link, with a comma"), self.log))
        rows = self.rows()
        self.assertEqual(rows[0], costlog.HEADER)
        self.assertEqual(len(rows[1]), len(costlog.HEADER))
        self.assertEqual(rows[1][-1], "not measured: no session link, with a comma")
        self.assertEqual(rows[1][2:11], [""] * 9)  # every number cell blank, never a guess

    def test_same_session_is_never_logged_twice(self):
        row = costlog.blank_row("2026-12-02", "daily", S, "x")
        self.assertTrue(costlog.append(row, self.log))
        self.assertFalse(costlog.append(row, self.log))
        self.assertFalse(costlog.append(costlog.blank_row("2026-12-03", "daily", "cse_" + S.split("_")[1], "y"), self.log))
        self.assertEqual(len(self.rows()), 2)

    def test_append_never_touches_older_rows(self):
        costlog.append(costlog.blank_row("2026-12-02", "daily", S, "x"), self.log)
        with open(self.log, "rb") as f:
            before = f.read()
        costlog.append(costlog.blank_row("2026-12-03", "daily", S + "2", "y"), self.log)
        with open(self.log, "rb") as f:
            after = f.read()
        self.assertTrue(after.startswith(before))
        import logcheck
        self.assertEqual(logcheck.compare(before.decode(), after.decode(), "logs/cost-log.csv"), [])

    def test_missing_final_newline_is_repaired_not_glued(self):
        costlog.append(costlog.blank_row("2026-12-02", "daily", S, "x"), self.log)
        with open(self.log, "rb+") as f:
            f.seek(-1, os.SEEK_END)
            f.truncate()
        costlog.append(costlog.blank_row("2026-12-03", "daily", S + "2", "y"), self.log)
        self.assertEqual([r[0] for r in self.rows()], ["date", "2026-12-02", "2026-12-03"])


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ct-cost-cli-")
        self.log = os.path.join(self.d, "cost-log.csv")
        self.env = {**os.environ, "CLAUDE_CONFIG_DIR": os.path.join(self.d, "no-transcripts")}

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def cli(self, *args):
        return subprocess.run([sys.executable, os.path.join(ROOT, "costlog.py"), *args], capture_output=True, text=True, env=self.env)

    def save(self, name, text):
        path = os.path.join(self.d, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def log_rows(self):
        with open(self.log, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def test_add_from_a_saved_answer(self):
        events = self.save("events.txt", answer(record(result("2026-12-08T11:18:00Z", since=usage()))))
        r = self.cli("add", "--kind", "daily", "--date", "2026-12-08", "--session", S, "--events", events, "--log", self.log)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.log_rows()[0]["cost_usd_list"], "1.2500")
        r = self.cli("add", "--kind", "daily", "--date", "2026-12-08", "--session", S, "--events", events, "--log", self.log)
        self.assertIn("already logged", r.stdout)
        self.assertEqual(len(self.log_rows()), 1)
        self.assertNotIn("cost sheet row:", r.stdout)  # a second try never sends the sheet a second row

    def test_add_prints_the_sheet_row_for_a_routine_run(self):
        events = self.save("events.txt", answer(record(result("2026-12-08T11:18:00Z", since=usage()))))
        r = self.cli("add", "--kind", "daily", "--date", "2026-12-08", "--session", S, "--events", events, "--log", self.log)
        line = [l for l in r.stdout.splitlines() if l.startswith("cost sheet row: ")]
        self.assertEqual(len(line), 1, r.stdout)
        row = json.loads(line[0][len("cost sheet row: "):])
        self.assertEqual(len(row), 14)
        self.assertEqual((row[0], row[2], row[10]), ("2026-12-08", "clubhouse-daily", 1.25))
        r = self.cli("add", "--kind", "weekly", "--date", "2026-12-12", "--session", S + "W", "--unreadable", "tool refused", "--log", self.log)
        self.assertIn('cost sheet row: ["2026-12-12", "", "clubhouse-weekly"', r.stdout)

    def test_add_from_a_transcript_with_two_pages(self):
        # the tool's answers as they sit in a session transcript: a tool_use line, then its tool_result line
        def pair(n, ccr, session=S):
            return (json.dumps({"message": {"content": [{"type": "tool_use", "id": f"t{n}", "name": "mcp__claude-code-remote__list_events",
                                                         "input": {"session_id": session, "kinds": ["result"]}}]}}) + "\n"
                    + json.dumps({"message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}",
                                                           "content": [{"type": "text", "text": answer(ccr)}]}]}}) + "\n")
        later = result("2026-12-06T03:51:00Z", since=usage(opus=5.0), scheduled=False)
        other = result("2026-12-08T11:18:00Z", since=usage(opus=7.0))
        path = self.save("agent.jsonl", pair(1, record(later, more=True)) + pair(2, record(result("2026-12-05T11:17:00Z", since=usage()), more=True))
                         + pair(3, record(other), session="session_01SomeOtherRun"))
        r = self.cli("add", "--kind", "daily", "--date", "2026-12-05", "--session", "https://claude.ai/code/" + S, "--events", path, "--log", self.log)
        self.assertEqual(r.returncode, 0, r.stderr)
        row = self.log_rows()[0]
        self.assertEqual(row["cost_usd_list"], "1.2500")  # not the follow-up turn, and not the other session's run
        self.assertEqual(row["note"], "at least 1 other turn in the same session not counted")

    def test_no_answer_found_adds_nothing(self):
        r = self.cli("add", "--kind", "daily", "--date", "2026-12-08", "--session", S, "--log", self.log)
        self.assertEqual(r.returncode, 2)
        self.assertFalse(os.path.exists(self.log))

    def test_unmeasurable_answer_adds_nothing_and_says_how_to_record_it(self):
        events = self.save("events.txt", answer(record(result("2026-12-08T11:18:00Z", since=usage(basis="subscription")))))
        r = self.cli("add", "--kind", "daily", "--date", "2026-12-08", "--session", S, "--events", events, "--log", self.log)
        self.assertEqual(r.returncode, 3)
        self.assertIn("--unreadable", r.stderr)
        self.assertFalse(os.path.exists(self.log))

    def test_unreadable_writes_a_blank_row_with_the_reason(self):
        r = self.cli("add", "--kind", "weekly", "--date", "2026-12-12", "--session", S, "--unreadable", "list_events is not available in this session", "--log", self.log)
        self.assertEqual(r.returncode, 0, r.stderr)
        row = self.log_rows()[0]
        self.assertEqual((row["kind"], row["cost_usd_list"], row["minutes"]), ("weekly", "", ""))
        self.assertEqual(row["note"], "not measured: list_events is not available in this session")
        r = self.cli("add", "--kind", "weekly", "--date", "2026-12-12", "--session", S + "9", "--unreadable", " ", "--log", self.log)
        self.assertNotEqual(r.returncode, 0)

    def test_build_row_from_a_saved_answer(self):
        events = self.save("s.txt", answer(BuildRow.CCR))
        r = self.cli("add", "--kind", "build", "--date", "2026-12-07", "--session", S, "--events", events, "--log", self.log)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.log_rows()[0]["cost_usd_list"], "3.1416")

    def test_bad_arguments(self):
        self.assertNotEqual(self.cli("add", "--kind", "daily", "--date", "Dec 8", "--session", S, "--log", self.log).returncode, 0)
        self.assertNotEqual(self.cli("add", "--kind", "daily", "--date", "2026-12-08", "--session", "nope", "--log", self.log).returncode, 0)
        self.assertNotEqual(self.cli("add", "--kind", "hourly", "--date", "2026-12-08", "--session", S, "--log", self.log).returncode, 0)


class SheetRow(unittest.TestCase):
    """The same row, reshaped for Brent's cross-project cost sheet. Numbers are copied, never recalculated."""

    def test_measured_row_keeps_every_number(self):
        r = costlog.row_from_results(record(result("2026-12-08T11:18:00Z", since=usage())), "daily", "2026-12-08", S)
        self.assertEqual(costlog.sheet_row(r), [
            "2026-12-08", "06:13", "clubhouse-daily", 5.0, "haiku-5-5+opus-5-5", 30, 50, 2050000, 150000, 17000, 1.25,
            "opus-5-5 $1.0000; haiku-5-5 $0.2500", "https://claude.ai/code/" + S, ""])

    def test_start_time_is_the_counted_turn_not_a_follow_up(self):
        r = costlog.row_from_results(record(result("2026-12-08T11:18:00Z", since=usage()),
                                            result("2026-12-08T15:40:00Z", since=usage(), scheduled=False)), "daily", "2026-12-08", S)
        self.assertEqual(costlog.sheet_row(r)[1], "06:13")

    def test_unreadable_time_is_left_blank_not_guessed(self):
        r = costlog.row_from_results(record(result("not a time", since=usage())), "weekly", "2026-12-12", S)
        row = costlog.sheet_row(r)
        self.assertEqual((row[1], row[2]), ("", "clubhouse-weekly"))

    def test_blank_row_stays_blank(self):
        row = costlog.sheet_row(costlog.blank_row("2026-12-08", "daily", S, "tool refused"))
        self.assertEqual(len(row), 14)
        self.assertEqual(row[3:12], [""] * 9)
        self.assertEqual(row[13], "not measured: tool refused")

    def test_the_log_file_never_gets_the_start_time(self):
        d = tempfile.mkdtemp(prefix="ct-cost-sheet-")
        try:
            log = os.path.join(d, "cost-log.csv")
            costlog.append(costlog.row_from_results(record(result("2026-12-08T11:18:00Z", since=usage())), "daily", "2026-12-08", S), log)
            with open(log, encoding="utf-8", newline="") as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0], costlog.HEADER)
            self.assertEqual(len(rows[1]), len(costlog.HEADER))
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_the_sheet_id_is_not_in_this_public_repo(self):
        for name in ("daily.md", "weekly.md", "CHANGES.md"):
            with open(os.path.join(ROOT, "docs", "routines", name), encoding="utf-8") as f:
                text = f.read()
            self.assertIsNone(__import__("re").search(r"spreadsheetId[\s:=\"']+[A-Za-z0-9_-]{25,}", text), name)
        with open(os.path.join(ROOT, "docs", "routines", "daily.md"), encoding="utf-8") as f:
            self.assertIn("cost sheet row:", f.read())


class Previous(unittest.TestCase):
    """`previous` finds earlier runs through the Claude-Session link in their commits."""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ct-cost-prev-")
        shutil.copy(os.path.join(ROOT, "costlog.py"), self.d)
        self.env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
                    "GIT_COMMITTER_EMAIL": "t@example.invalid", "CLAUDE_CODE_REMOTE_SESSION_ID": "cse_01Mine"}
        self.git("init", "-q")
        self.commit("Daily refresh 2026-12-07: UPDATED", "session_01Daily7")
        self.commit("Fix the widget", "session_01BuildA")
        self.commit("Weekly deep dive 2026-12-05: fixes", "session_01Weekly5")
        self.commit("Daily refresh 2026-12-08: UPDATED", "session_01Daily8")
        self.commit("Daily refresh 2026-12-08: second commit, same run", "session_01Daily8")
        self.commit("Daily refresh 2026-12-09: this run", "session_01Mine")
        self.commit("No trailer here", None)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.d, check=True, env=self.env, capture_output=True)

    def commit(self, subject, session):
        msg = subject + (f"\n\nCo-Authored-By: X <x@example.invalid>\nClaude-Session: https://claude.ai/code/{session}\n" if session else "\n")
        self.git("-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", msg)

    def previous(self, kind):
        r = subprocess.run([sys.executable, "costlog.py", "previous", kind], cwd=self.d, capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_a_commit_made_in_utc(self):
        """Git writes UTC as Z. Python 3.9, the one on Brent's Mac, can't read that by itself, and `previous` crashed there."""
        self.assertEqual(costlog.ny_date("2026-12-08T03:26:18Z"), "2026-12-07")
        self.assertEqual(costlog.ny_date("2026-12-08T03:26:18-05:00"), "2026-12-08")
        self.env["TZ"] = "UTC"
        self.commit("Fix from a cloud session", "session_01BuildUTC")
        self.assertIn("session_01BuildUTC", self.previous("build"))

    def test_daily_lists_earlier_runs_once_and_never_itself(self):
        out = self.previous("daily")
        self.assertEqual(out.count("Record this daily run"), 2)
        self.assertIn("session_01Daily7", out)
        self.assertIn("session_01Daily8", out)
        self.assertNotIn("session_01Mine", out)
        self.assertNotIn("session_01BuildA", out)
        self.assertIn("python3 costlog.py add --kind daily --date", out)

    def test_weekly_and_build_are_kept_apart(self):
        self.assertIn("session_01Weekly5", self.previous("weekly"))
        self.assertNotIn("session_01Daily", self.previous("weekly"))
        out = self.previous("build")
        self.assertIn("session_01BuildA", out)
        self.assertNotIn("session_01Daily", out)
        self.assertNotIn("session_01Weekly", out)
        self.assertIn("get_session", out)

    def test_a_logged_run_drops_off_the_list(self):
        os.makedirs(os.path.join(self.d, "logs"))
        subprocess.run([sys.executable, "costlog.py", "add", "--kind", "daily", "--date", "2026-12-07", "--session", "session_01Daily7",
                        "--unreadable", "test"], cwd=self.d, check=True, env=self.env, capture_output=True)
        out = self.previous("daily")
        self.assertNotIn("session_01Daily7", out)
        self.assertIn("session_01Daily8", out)


class ThisRepo(unittest.TestCase):
    def test_real_log_is_well_formed(self):
        path = os.path.join(ROOT, "logs", "cost-log.csv")
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], costlog.HEADER)
        seen = set()
        for r in rows[1:]:
            row = dict(zip(costlog.HEADER, r))
            self.assertEqual(len(r), len(costlog.HEADER), r)
            self.assertRegex(row["date"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertIn(row["kind"], costlog.KINDS)
            sess = costlog.norm_session(row["session"])
            self.assertNotIn(sess, seen, "one row per session")
            seen.add(sess)
            if row["cost_usd_list"]:
                self.assertRegex(row["cost_usd_list"], r"^\d+\.\d{4}$")
                for col in ("tokens_new", "tokens_reread", "tokens_written", "tokens_out"):
                    self.assertRegex(row[col], r"^\d+$")
            else:  # not measured: every number blank and the note says why
                self.assertEqual([row[c] for c in costlog.HEADER[2:11]], [""] * 9)
                self.assertTrue(row["note"].startswith("not measured: "), row)

    def test_cost_log_is_checked_as_append_only_and_kept_off_the_site(self):
        import logcheck
        self.assertIn("logs/cost-log.csv", logcheck.APPEND_ONLY)
        with open(os.path.join(ROOT, "netlify.toml"), encoding="utf-8") as f:
            self.assertIn('from = "/costlog.py"', f.read())


if __name__ == "__main__":
    unittest.main()


class SelfMeasure(unittest.TestCase):
    """`costlog.py self`: a scheduled run measures itself from its own transcript (Dec 9, 2026)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.proj = os.path.join(self.tmp, "projects", "-home-user-clubhouse-tonight")
        os.makedirs(self.proj)
        self.log = os.path.join(self.tmp, "cost-log.csv")
        self.sid = "11111111-2222-3333-4444-555555555555"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, name, lines):
        path = os.path.join(self.proj, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            for l in lines:
                f.write(json.dumps(l) + "\n")
        return path

    @staticmethod
    def call(mid, at, model="claude-opus-5-5", new=10, read=1000000, w5=0, w1=100000, out=5000):
        u = {"input_tokens": new, "cache_read_input_tokens": read, "cache_creation_input_tokens": w5 + w1,
             "output_tokens": out, "cache_creation": {"ephemeral_5m_input_tokens": w5, "ephemeral_1h_input_tokens": w1}}
        return {"type": "assistant", "timestamp": at, "message": {"id": mid, "model": model, "usage": u}}

    def run_self(self, *extra, sid=None):
        env = dict(os.environ, CLAUDE_CODE_SESSION_ID=sid or self.sid, CLAUDE_CODE_REMOTE_SESSION_ID="cse_01SELFaaaaBBBB")
        return subprocess.run([sys.executable, os.path.join(ROOT, "costlog.py"), "self", "--kind", "daily", "--date", "2026-12-10",
                               "--log", self.log, "--transcripts", os.path.join(self.tmp, "projects"), *extra],
                              capture_output=True, text=True, env=env)

    def rows(self):
        with open(self.log, newline="") as f:
            return list(csv.DictReader(f))

    def test_prices_match_the_platform(self):
        # The Dec 7 Opus build row (measured by the platform): 6970 new, 36500521 read, 328943 written (1 h), 49343 out = $10.9464
        p = self.write(self.sid + ".jsonl", [self.call("m1", "2026-12-10T11:13:00Z", new=6970, read=36500521, w1=328943, out=49343)])
        row = costlog.row_from_transcripts([p], "daily", "2026-12-10", "session_01X")
        self.assertEqual(row["cost_usd_list"], "10.9464")

    def test_each_call_counted_once_and_helpers_included(self):
        a = self.call("m1", "2026-12-10T11:13:00Z")
        self.write(self.sid + ".jsonl", [{"type": "user", "timestamp": "2026-12-10T11:12:30Z"}, a, a, self.call("m2", "2026-12-10T11:20:00Z")])
        self.write(os.path.join(self.sid, "subagents", "agent-1.jsonl"), [self.call("m3", "2026-12-10T11:15:00Z", model="claude-haiku-5-5")])
        r = self.run_self()
        self.assertEqual(r.returncode, 0, r.stderr)
        row = self.rows()[-1]
        self.assertEqual(row["steps"], "3")
        self.assertEqual(row["tokens_reread"], "3000000")
        self.assertEqual(row["minutes"], "7.5")
        self.assertEqual(row["session"], "https://claude.ai/code/session_01SELFaaaaBBBB")
        self.assertIn("claude-haiku-5-5=", row["cost_by_model"])
        self.assertIn("1 helper transcript", row["note"])
        self.assertIn('"06:12"', r.stdout)  # cost sheet row starts at 6:12 AM New York

    def test_missing_transcript_gives_blank_row(self):
        r = self.run_self(sid="no-such-session")
        self.assertEqual(r.returncode, 0)
        row = self.rows()[-1]
        self.assertEqual(row["cost_usd_list"], "")
        self.assertIn("not measured: this session's transcript was not found", row["note"])

    def test_unpriced_model_has_no_cost(self):
        p = self.write(self.sid + ".jsonl", [self.call("m1", "2026-12-10T11:13:00Z", model="claude-mystery-9")])
        row = costlog.row_from_transcripts([p], "daily", "2026-12-10", "session_01X")
        self.assertEqual(row["cost_usd_list"], "")
        self.assertIn("no list price for claude-mystery-9", row["note"])

    def test_second_call_adds_nothing(self):
        self.write(self.sid + ".jsonl", [self.call("m1", "2026-12-10T11:13:00Z")])
        self.run_self(); self.run_self()
        self.assertEqual(len(self.rows()), 1)


class BuildMeasuresItself(SelfMeasure):
    """`costlog.py self --kind build` (Dec 14, 2026). A session in the Claude desktop app has no claude.ai/code link, so it
    can only be measured from its own transcript, by itself."""

    def run_self(self, *extra, sid=None, remote=None, date="2026-12-10"):
        env = dict(os.environ, CLAUDE_CODE_SESSION_ID=self.sid if sid is None else sid)
        env.pop("CLAUDE_CODE_REMOTE_SESSION_ID", None)
        if remote:
            env["CLAUDE_CODE_REMOTE_SESSION_ID"] = remote
        return subprocess.run([sys.executable, os.path.join(ROOT, "costlog.py"), "self", "--kind", "build", "--log", self.log,
                               "--transcripts", os.path.join(self.tmp, "projects"), *(["--date", date] if date else []), *extra],
                              capture_output=True, text=True, env=env)

    def test_each_call_counted_once_and_helpers_included(self):
        a = self.call("m1", "2026-12-10T11:13:00Z")
        self.write(self.sid + ".jsonl", [a, a, self.call("m2", "2026-12-10T15:20:00Z")])
        self.write(os.path.join(self.sid, "subagents", "agent-1.jsonl"), [self.call("m3", "2026-12-10T11:15:00Z", model="claude-haiku-5-5")])
        r = self.run_self()
        self.assertEqual(r.returncode, 0, r.stderr)
        row = self.rows()[-1]
        self.assertEqual((row["kind"], row["date"], row["steps"], row["tokens_reread"]), ("build", "2026-12-10", "3", "3000000"))
        self.assertEqual(row["session"], "desktop_" + self.sid)  # an id, never a made-up link
        self.assertEqual(row["minutes"], "")  # four hours between the two calls, mostly waiting
        self.assertIn("anything after it is not included", row["note"])
        self.assertIn("1 helper transcript", row["note"])
        self.assertNotIn("cost sheet row", r.stdout)

    def test_a_cloud_build_session_keeps_its_link(self):
        self.write(self.sid + ".jsonl", [self.call("m1", "2026-12-10T11:13:00Z")])
        self.assertEqual(self.run_self(remote="cse_01BUILDaaaa").returncode, 0)
        self.assertEqual(self.rows()[-1]["session"], "https://claude.ai/code/session_01BUILDaaaa")

    def test_missing_transcript_gives_blank_row(self):
        """Not for a build: a blank row would keep the real numbers out later (one row per session)."""
        r = self.run_self(sid="99999999-2222-3333-4444-555555555555")
        self.assertEqual(r.returncode, 3)
        self.assertIn("nothing added", r.stderr)
        self.assertFalse(os.path.exists(self.log))

    def test_no_session_id_adds_nothing(self):
        self.assertEqual(self.run_self(sid="").returncode, 2)
        self.assertFalse(os.path.exists(self.log))

    def test_the_date_is_asked_for_not_guessed(self):
        self.write(self.sid + ".jsonl", [self.call("m1", "2026-12-10T11:13:00Z")])
        r = self.run_self(date=None)
        self.assertEqual(r.returncode, 2)
        self.assertIn("first commit", r.stderr)
        self.assertFalse(os.path.exists(self.log))
