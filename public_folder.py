"""Makes _public/, the folder Netlify serves: a copy of the repo without the private files.

Why (Dec 9, 2026): Netlify finds a file whatever the letter case of the address (/Build.py serves build.py), but it
matches the 404 rules in netlify.toml exactly. So a private address written with a capital letter got past its rule,
and no number of extra rules can cover every spelling. Leaving the private files out of the published folder does:
what isn't there can't be served at any address.

What is private is still decided in one place: the 404 rules in netlify.toml (status = 404 with force = true).
To make a file private, add a rule there. This script leaves out every file a rule covers, in any letter case,
and the rules stay as a second lock.

Netlify runs it on every deploy (netlify.toml: command = "python3 public_folder.py", publish = "_public").
It only copies files; build.py still makes the site and the built files are still committed.
Standard library only, and it must keep working on an old Python 3 (Netlify picks the version).

By hand: python3 public_folder.py            (makes _public/ here; it is in .gitignore)
"""
import os, re, shutil, sys

OUT = "_public"
NEVER = {"node_modules", "__pycache__", "netlify.toml"}  # Netlify never serves these (nor anything starting with a dot)
KEEP_DOT = {".well-known"}                               # the one dot-folder a site may need to serve
MUST_HAVE = ("index.html", "404.html")                   # a folder without these is broken: stop, so nothing is deployed


CLEAN_LINE = re.compile(r'^(\w+)\s*=\s*(?:"([^"\\\n]*)"|([A-Za-z0-9_.+-]+))$')   # key = "text" | key = 404 | key = true


def redirects(toml):
    """Every [[redirects]] rule in a netlify.toml, as a dict of its keys (values as text: 404 -> "404", true -> "true").

    Python 3.11 and later read the file as real TOML (tomllib). An older Python uses the small reader below, which stops
    the deploy on a 404 rule it can't read cleanly instead of guessing: "status = 404 # note" once read as the value
    "404 # note", so the rule didn't count and the file it protects was published (audit SEC-10)."""
    try:
        import tomllib
    except ImportError:
        return simple_redirects(toml)
    try:
        rules = tomllib.loads(toml).get("redirects", [])
    except tomllib.TOMLDecodeError as e:
        sys.exit("public folder: netlify.toml isn't valid TOML (%s), so its 404 rules can't be trusted. Stopping." % e)
    return [{k: (str(v).lower() if isinstance(v, bool) else str(v)) for k, v in r.items()} for r in rules]


def simple_redirects(toml):
    """The reader for a Python without tomllib: one `key = value` per line, nothing else in a table that mentions 404."""
    rules = []
    for t in re.split(r"^\s*(?=\[)", toml, flags=re.M):
        if not t.startswith("[[redirects]]"):
            continue
        rule = {}
        for line in t.splitlines()[1:]:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = CLEAN_LINE.match(line)
            if m:
                rule[m.group(1)] = m.group(2) if m.group(2) is not None else m.group(3)
            elif "404" in t:
                sys.exit("public folder: can't read this line of a 404 rule in netlify.toml without Python 3.11 (tomllib): "
                         "%r. Write it as key = \"value\" with nothing after it. Stopping." % line)
        rules.append(rule)
    return rules


def blocks(toml):
    """The addresses that answer 404 whatever file exists there: status 404 and force (without force the file wins)."""
    return [r["from"] for r in redirects(toml) if r.get("status") == "404" and r.get("force") == "true"]


def blocked(path, froms):
    """Does a block rule cover this address? Netlify ignores a trailing slash, and "/dir/*" also covers "/dir"."""
    path = path.rstrip("/") or "/"
    for f in froms:
        if f.endswith("/*"):
            if path == f[:-2] or path.startswith(f[:-1]):
                return True
        elif path == (f.rstrip("/") or "/"):
            return True
    return False


def private(path, froms):
    """Is this file private? Same as blocked(), but in any letter case, because Netlify finds files in any letter case."""
    return blocked(path.lower(), [f.lower() for f in froms])


def public_files(root, froms, out=None):
    """Every file Netlify should serve, as paths like "extras/watch/index.html": all files except the private ones,
    the ones Netlify never serves, and the output folder itself (also one left in the repo by an earlier run)."""
    own = {os.path.abspath(os.path.join(root, OUT))} | ({os.path.abspath(out)} if out else set())
    found = []
    for d, dirs, names in os.walk(root):
        rel = os.path.relpath(d, root).replace(os.sep, "/")
        rel = "" if rel == "." else rel + "/"
        skip = lambda n: n in NEVER or (n.startswith(".") and n not in KEEP_DOT)
        dirs[:] = sorted(x for x in dirs if not skip(x) and os.path.abspath(os.path.join(d, x)) not in own
                         and not private("/" + rel + x, froms))
        found += [rel + n for n in sorted(names) if not skip(n) and not private("/" + rel + n, froms)]
    return found


def make(root=".", out=None):
    """Build the folder from scratch. Returns (files copied, private files left out). Raises SystemExit if it would
    publish a broken site, so a bad build fails the deploy and the last good deploy stays live."""
    root = os.path.abspath(root)
    out = os.path.abspath(out or os.path.join(root, OUT))
    if os.path.basename(out) != OUT or root == out or root.startswith(out + os.sep):
        sys.exit("public folder: the output folder must be named %s and must not hold the repo (got %s)" % (OUT, out))
    with open(os.path.join(root, "netlify.toml"), encoding="utf-8") as f:
        froms = blocks(f.read())
    if not froms:
        sys.exit("public folder: found no 404 rules in netlify.toml, so every file would be published. Stopping.")
    files = public_files(root, froms, out)
    missing = [m for m in MUST_HAVE if m not in files]
    if missing:
        sys.exit("public folder: %s would be missing from the site. Stopping." % " and ".join(missing))
    everything = public_files(root, [], out)
    shutil.rmtree(out, ignore_errors=True)
    for f in files:
        dest = os.path.join(out, *f.split("/"))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(os.path.join(root, *f.split("/")), dest)
    return files, sorted(set(everything) - set(files))


if __name__ == "__main__":
    args = sys.argv[1:]
    out = args[args.index("--out") + 1] if "--out" in args else None
    copied, left_out = make(".", out)
    print("public folder: %d files in %s/, %d private files left out" % (len(copied), out or OUT, len(left_out)))
