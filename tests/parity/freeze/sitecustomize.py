"""Python start-up shim for the frozen clock (parity only, PLAN 6.1 step 4). Never loaded by the live site.

Python imports a module called sitecustomize when it starts, if one is on PYTHONPATH. The parity script runs both
builds with:

    PYTHONPATH=<repo>/tests/parity/freeze   CT_NOW=<instant with a UTC offset>

With CT_NOW unset this file does nothing, so a stray PYTHONPATH can never change a real build.
A CT_NOW that cannot be read stops the process: a build must never run half-frozen.

What it freezes (the clock does not tick: every read in one build returns the same instant):
  datetime.datetime.now() / .utcnow() / .today(), datetime.date.today()
  time.time(), time.time_ns(), and time.gmtime() / localtime() / strftime() / ctime() / asctime() called with no time
What it leaves alone: dates built from a value, time.monotonic() and time.perf_counter() (timeouts need those).

It also carries the frozen clock into v1's pre-render. prerender.py opens a temporary copy of the homepage in headless
Chrome (subprocess.run([... "--dump-dom", "file://..."])) and the page's own script reads the browser's clock. Just before
that command runs, this shim pastes clock.js into the top of that temporary file, so the page draws itself at CT_NOW.
The temporary file is deleted by prerender.py and only the drawn sections are kept, so nothing of the shim reaches
index.html. Neither code base is edited (D-13).
"""
import os

_RAW = os.environ.get("CT_NOW")
if _RAW:
    import datetime as _dt
    import re as _re
    import subprocess as _sp
    import time as _time

    _real_datetime, _real_date = _dt.datetime, _dt.date
    if not _re.search(r"(Z|[+-]\d\d:\d\d)$", _RAW):
        raise SystemExit(f'frozen clock: CT_NOW="{_RAW}" is not an instant with a UTC offset (like 2026-12-08T15:00:00-05:00)')
    try:
        _NOW = _real_datetime.fromisoformat(_RAW.replace("Z", "+00:00")).astimezone(_dt.timezone.utc)
    except ValueError:
        raise SystemExit(f'frozen clock: CT_NOW="{_RAW}" is not an instant with a UTC offset (like 2026-12-08T15:00:00-05:00)')
    _MICROS = (_NOW - _real_datetime(1970, 1, 1, tzinfo=_dt.timezone.utc)) // _dt.timedelta(microseconds=1)
    _EPOCH = _MICROS / 1_000_000

    def _note(what):
        path = os.environ.get("CT_FREEZE_LOG")
        if path:
            try:
                with open(path, "a") as f:
                    f.write(what + "\n")
            except OSError:
                pass  # the log is only evidence

    class _Same(type):
        """isinstance(x, datetime.datetime) must stay true for real datetimes that C code hands back."""

        def __instancecheck__(cls, obj):
            return isinstance(obj, cls._real)

        def __subclasscheck__(cls, sub):
            return issubclass(sub, cls._real)

    class datetime(_real_datetime, metaclass=_Same):
        _real = _real_datetime

        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(_EPOCH, tz)

        @classmethod
        def today(cls):
            return cls.fromtimestamp(_EPOCH)

        @classmethod
        def utcnow(cls):
            return cls(_NOW.year, _NOW.month, _NOW.day, _NOW.hour, _NOW.minute, _NOW.second, _NOW.microsecond)

    class date(_real_date, metaclass=_Same):
        _real = _real_date

        @classmethod
        def today(cls):
            t = _real_localtime(_EPOCH)
            return cls(t.tm_year, t.tm_mon, t.tm_mday)

    _real_gmtime, _real_localtime, _real_strftime = _time.gmtime, _time.localtime, _time.strftime
    _real_ctime, _real_asctime = _time.ctime, _time.asctime
    _dt.datetime, _dt.date = datetime, date
    _time.time = lambda: _EPOCH
    _time.time_ns = lambda: _MICROS * 1000
    _time.gmtime = lambda secs=None: _real_gmtime(_EPOCH if secs is None else secs)
    _time.localtime = lambda secs=None: _real_localtime(_EPOCH if secs is None else secs)
    _time.strftime = lambda fmt, t=None: _real_strftime(fmt, _real_localtime(_EPOCH) if t is None else t)
    _time.ctime = lambda secs=None: _real_ctime(_EPOCH if secs is None else secs)
    _time.asctime = lambda t=None: _real_asctime(_real_localtime(_EPOCH) if t is None else t)

    # --- headless Chrome (v1's pre-render) ---
    _HERE = os.path.dirname(os.path.abspath(__file__))
    _real_run = _sp.run

    def _freeze_page(path):
        with open(os.path.join(_HERE, "clock.js"), encoding="utf-8") as f:
            clock = f.read()
        with open(path, encoding="utf-8") as f:
            page = f.read()
        tag = "<script>" + clock + "\nfreezeClock(window, %d);</script>" % (_MICROS // 1000)
        m = _re.search(r"<head\b[^>]*>", page, _re.I)
        page = page[: m.end()] + tag + page[m.end():] if m else tag + page  # first thing the page runs
        with open(path, "w", encoding="utf-8") as f:
            f.write(page)
        _note("chrome")

    def _run(*args, **kw):
        cmd = args[0] if args else kw.get("args")
        if isinstance(cmd, (list, tuple)) and "--dump-dom" in cmd:
            url = next((x for x in cmd if isinstance(x, str) and x.startswith("file://")), None)
            if url is None:
                raise SystemExit("frozen clock: a headless Chrome run was started without a file:// page, so its clock could not be frozen")
            try:
                _freeze_page(url[len("file://"):])
            except OSError as ex:
                raise SystemExit(f"frozen clock: could not freeze the pre-render page: {ex}")
        return _real_run(*args, **kw)

    _sp.run = _run
    _note("python")
