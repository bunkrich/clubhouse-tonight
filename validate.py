"""Bundle check, run by build.py on the staged build before anything is copied back.

Every public output must describe the same week from the same data: the homepage (pre-rendered for search engines),
schedule.json, tonight.txt, the show pages and the archive. Returns a list of problems; empty = safe to publish.

v2: this is still the gate (PLAN 2.7.3). The bundle rules V01 to V20 now live in src/checks/bundle.py, where each one
has a test (tests/test_bundle.py). Never drop, loosen or skip a rule to get a build through.
"""
import sys

from src.checks import bundle as rules

IDS = rules.SECTIONS


def bundle(stage, root):
    found, finished = rules.check(stage, root)   # V01 to V20, in v1's order, with v1's messages
    p = [msg for _, msg in found]
    if not finished:   # v1 stopped here too: the homepage, schedule.json or its days are missing, so nothing else can be judged
        return p

    # 6. run logs are append-only (N21): nothing committed may be lost or changed (see logcheck.py)
    import logcheck
    p += logcheck.problems(root)

    # 7. the output rules new in v2 (N01 to N20: sizes in every folder, titles, private files, JS syntax, feed formats,
    #    sitemap, old addresses, the preview guard, noindex, third-party loads, cookies, contrast). See src/checks/output.py
    from src.checks import output
    p += output.run(stage, root)
    for line in output.heads_up(stage):   # close to a limit, not over it: said out loud, never a reason to stop
        print(line)
    return p


if __name__ == "__main__":
    probs = bundle(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ".")
    print("\n".join(probs) or "bundle ok")
    sys.exit(1 if probs else 0)
