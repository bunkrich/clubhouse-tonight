"""A very small HTML tree for the parity script's facts readers (PLAN 6.3). Standard library only.

    root = parse(html_text)
    for row in root.all(".day .row"): row.one(".nm").text

It reads what a browser would show: the text of <script>, <style>, <svg>, <noscript> and <template> is left out, and so
is anything under an element with the hidden attribute. Selectors are deliberately few: tag, .class, #id, [attr],
[attr=value], joined without spaces ("div.row[data-date]"), and a space for "anywhere inside".
"""
import functools
import re
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
UNSEEN = {"script", "style", "svg", "noscript", "template", "head"}


class Node:
    def __init__(self, tag, attrs=None, parent=None):
        self.tag, self.attrs, self.parent, self.kids = tag, dict(attrs or []), parent, []

    def __repr__(self):
        return f"<{self.tag} {self.attrs}>"

    @property
    def classes(self):
        return (self.attrs.get("class") or "").split()

    def get(self, name, default=None):
        return self.attrs.get(name, default)

    @property
    def hidden(self):
        return "hidden" in self.attrs

    def walk(self, seen_only=True):
        """Every element under this one, in page order."""
        for k in self.kids:
            if isinstance(k, Node):
                if seen_only and (k.tag in UNSEEN or k.hidden):
                    continue
                yield k
                yield from k.walk(seen_only)

    def texts(self, skip=None):
        for k in self.kids:
            if isinstance(k, str):
                yield k
            elif k.tag not in UNSEEN and not k.hidden and not (skip and skip(k)):
                yield from k.texts(skip)

    def text_of(self, skip=None):
        """The words a reader sees, single-spaced. skip(node) leaves an element's words out."""
        return " ".join("".join(self.texts(skip)).split())

    @property
    def text(self):
        return self.text_of()

    def matches(self, compound):
        tag, rest = re.match(r"^([a-zA-Z0-9]*)(.*)$", compound).groups()
        if tag and self.tag != tag:
            return False
        for kind, name, _, value in re.findall(r"([.#\[])([\w-]+)(=\"?([^\"\]]*)\"?)?\]?", rest):
            if kind == "." and name not in self.classes:
                return False
            if kind == "#" and self.attrs.get("id") != name:
                return False
            if kind == "[" and (name not in self.attrs or (_ and self.attrs.get(name) != value)):
                return False
        return True

    def all(self, selector):
        """Elements matching "a b c": c anywhere inside b anywhere inside a, all inside this element."""
        steps = selector.split()
        found = [self]
        for step in steps:
            nxt = []
            for f in found:
                for n in f.walk():
                    if n.matches(step) and n not in nxt:
                        nxt.append(n)
            found = nxt
        return found

    def one(self, selector):
        got = self.all(selector)
        return got[0] if got else None

    def inside(self, compound):
        """The nearest element above this one that matches, or None."""
        p = self.parent
        while p is not None and not p.matches(compound):
            p = p.parent
        return p

    def children(self, compound=None):
        return [k for k in self.kids if isinstance(k, Node) and (compound is None or k.matches(compound))]


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root")
        self.at = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, [(k, "" if v is None else v) for k, v in attrs], self.at)
        self.at.kids.append(n)
        if tag not in VOID:
            self.at = n

    def handle_startendtag(self, tag, attrs):
        self.at.kids.append(Node(tag, [(k, "" if v is None else v) for k, v in attrs], self.at))

    def handle_endtag(self, tag):
        n = self.at
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.at = n.parent

    def handle_data(self, data):
        self.at.kids.append(data)


@functools.lru_cache(maxsize=400)
def parse(text):
    """The tree of a page. Five checks read every page, so a page already read is handed back as it is: never change a tree."""
    b = _Builder()
    b.feed(text)
    b.close()
    return b.root
