"""The one loader, Python face (PLAN 4.2). Every value comes from loader.js, so Python and Node always read the same thing.

    from src.data import loader
    c = loader.data()                 # every list in data.js, by name (what showpages.load() used to return)
    script = loader.page_script(skip) # data.js as the compact script the homepage carries
    h = loader.history()              # history.json
    ch = loader.checked()             # checked.json

root is the folder that holds data.js (the staged build passes its own folder; the default is the current one).
"""
import json
import os
import subprocess

_JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "loader.js")


class LoadError(RuntimeError):
    """The data could not be read. The message carries what Node said."""


def _node(root, *args):
    r = subprocess.run(["node", _JS, root, *args], capture_output=True, text=True)
    if r.returncode:
        raise LoadError(f"could not read {args[0]} from {os.path.abspath(root)}:\n{r.stderr.strip()[-1200:]}")
    return r.stdout


def data(root="."):
    return json.loads(_node(root, "data"))


def page_script(skip, root="."):
    return _node(root, "page", json.dumps(list(skip)))


def history(root="."):
    return json.loads(_node(root, "history"))


def checked(root="."):
    return json.loads(_node(root, "checked"))
