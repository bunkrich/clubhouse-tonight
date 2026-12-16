"""Reads netlify.toml the way the checks need it: which addresses are blocked, which moved, which headers a path gets.

The matching follows what Netlify was seen to do on a deploy preview (Dec 8, 2026):
  - a rule's "from" is a literal path, or a folder with a trailing /* ;
  - a page saved as x.html is also served at /x, and a rule for /x.html does NOT cover /x
    (v1 blocks /template.html, yet /template answered 200), so both addresses are checked;
  - netlify.toml and files whose name starts with a dot are never served (both answered 404 with no rule).

Python 3.11 and newer read the file with tomllib. Older Pythons use the small reader below, which the tests hold to
the same result, so the build needs nothing beyond the standard library on any Python 3.9 or newer.
"""
import json
import os
import re

try:
    import tomllib
except ImportError:  # Python older than 3.11
    tomllib = None


def load(base):
    with open(os.path.join(base, "netlify.toml"), "rb") as f:
        raw = f.read()
    return tomllib.loads(raw.decode("utf-8")) if tomllib else mini_toml(raw.decode("utf-8"))


_STR = r'"((?:[^"\\]|\\.)*)"'


def _value(text, line):
    text = text.strip()
    m = re.match("^" + _STR + r"\s*(?:#.*)?$", text)
    if m:
        return json.loads('"' + m.group(1) + '"')
    m = re.match(r"^'([^']*)'\s*(?:#.*)?$", text)
    if m:
        return m.group(1)
    m = re.match(r"^(true|false|-?\d+)\s*(?:#.*)?$", text)
    if m:
        return {"true": True, "false": False}.get(m.group(1), None) if m.group(1) in ("true", "false") else int(m.group(1))
    raise ValueError(f"netlify.toml: this reader does not understand the value in: {line.strip()}")


def mini_toml(text):
    """Enough TOML to read netlify.toml where Python has no tomllib (before 3.11): [table], [[list of tables]],
    a sub-table of the newest list entry ([headers.values]) and key = "text" / number / true / false.
    tests/test_output_rules.py requires it to read netlify.toml exactly as tomllib does."""
    doc = {}
    cur = doc
    for line in text.splitlines():
        t = line.strip()
        if not t or t.startswith("#"):
            continue
        m = re.match(r"^\[\[([A-Za-z0-9_.-]+)\]\]\s*(?:#.*)?$", t)
        if m:
            cur = {}
            doc.setdefault(m.group(1), []).append(cur)
            continue
        m = re.match(r"^\[([A-Za-z0-9_.-]+)\]\s*(?:#.*)?$", t)
        if m:
            cur = doc
            for part in m.group(1).split("."):
                nxt = cur.get(part)
                if isinstance(nxt, list):
                    nxt = nxt[-1]
                elif nxt is None:
                    nxt = cur[part] = {}
                cur = nxt
            continue
        m = re.match(r'^([A-Za-z0-9_-]+|"[^"]+")\s*=\s*(.+)$', t)
        if not m:
            raise ValueError(f"netlify.toml: this reader does not understand the line: {t}")
        cur[m.group(1).strip('"')] = _value(m.group(2), line)
    return doc


def _hit(pattern, url):
    if pattern.endswith("/*"):
        stem = pattern[:-2]
        return url == stem or url.startswith(stem + "/")
    return url == pattern or (len(pattern) > 1 and url.rstrip("/") == pattern.rstrip("/"))


def rule_for(cfg, url):
    """The first redirect rule that answers this site address, or None."""
    for r in cfg.get("redirects", []):
        if r.get("from", "").startswith("/") and _hit(r["from"], url):
            return r
    return None


def blocked(cfg, url):
    r = rule_for(cfg, url)
    return bool(r and r.get("status") == 404 and r.get("force"))


def moved(cfg, url):
    """Where a 301 sends this address, or None."""
    r = rule_for(cfg, url)
    return r["to"] if r and r.get("status") == 301 else None


def never_served(path):
    """Files Netlify does not publish at all."""
    return path == "netlify.toml" or any(part.startswith(".") for part in path.split("/"))


def addresses(path):
    """Every address Netlify serves a file at. The first one is the address people use."""
    if path == "index.html":
        return ["/", "/index.html"]
    if path.endswith("/index.html"):
        d = "/" + path[: -len("index.html")]
        return [d, d + "index.html", d.rstrip("/")]
    if path.endswith(".html"):
        return ["/" + path[: -len(".html")], "/" + path]
    return ["/" + path]


def is_public(cfg, path):
    """True when at least one of the file's addresses is not blocked."""
    return not never_served(path) and any(not blocked(cfg, u) for u in addresses(path))


def open_addresses(cfg, path):
    return [] if never_served(path) else [u for u in addresses(path) if not blocked(cfg, u)]


def _header_re(pat):
    return re.compile("^" + "".join(".*" if c == "*" else re.escape(c) for c in pat) + "$")


def headers_for(cfg, url):
    """All header values Netlify adds for this address (later blocks add to earlier ones)."""
    out = {}
    for h in cfg.get("headers", []):
        if _header_re(h.get("for", "")).match(url):
            for k, v in (h.get("values") or {}).items():
                out[k.lower()] = v if k.lower() not in out else out[k.lower()] + ", " + v
    return out
