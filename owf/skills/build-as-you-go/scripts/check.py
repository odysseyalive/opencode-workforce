#!/usr/bin/env python3
"""check.py — the build-as-you-go checks that need no browser, run on a page and its folder.

    python3 -I check.py [--root DIR] <page.html> [terms.txt]

Prints one line per check, `ok` or `FAIL` with what failed, and exits 1 on any failure and 2
on a page it cannot read. Relative paths resolve against `--root` (default: the current
directory). The page's folder is the rebuild kit: REFERENCES.md and README.md sit beside the
page, and the terms list must not be inside it.

Generalized from a real page's own check script. Standard library only, so it runs on any
machine with Python 3 and no install.
"""
import argparse
import os
import re
import sys
from collections import Counter
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
        "source", "track", "wbr"}
STATUSES = ("open", "answered", "decided", "dropped")
MARKER_CLASS = "qm"
CODE_RX = re.compile(r"\b(Q|REF)-(\d+)\b")
QUESTION_ID_RX = re.compile(r"q-\d+")
REF_ID_RX = re.compile(r"ref-\d+")
UNHYPHENATED_RX = re.compile(r"(?:q|r|ref)\d+", re.I)
REFMD_RX = re.compile(r"^#{1,6}\s+REF-(\d+)\b", re.M)
TERMS_NAME_RX = re.compile(r"(?:^|\.)terms\.txt$", re.I)
SHOWN = 8


class Page(HTMLParser):
    """One pass over the page: ids, in-page links, text, ref sources, markers, tag balance."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, id) of every open element
        self.errors = []
        self.ids = []
        self.status = {}         # question id -> data-status
        self.hrefs = set()
        self.sourced = set()     # ref ids that hold a link out
        self.text = []
        self.links = []          # [href, class tokens, text] of every in-page link to a question
        self.link = None
        self.skip = 0            # inside script, style or title

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        eid = a.get("id") or ""
        if eid:
            self.ids.append(eid)
            if QUESTION_ID_RX.fullmatch(eid):
                self.status[eid] = a.get("data-status")
        href = a.get("href") or ""
        if tag == "a":
            if href.startswith("#") and len(href) > 1:
                self.hrefs.add(href[1:])
                if QUESTION_ID_RX.fullmatch(href[1:]):
                    self.link = [href[1:], (a.get("class") or "").split(), ""]
                    self.links.append(self.link)
            elif href.startswith(("http://", "https://")):
                self.sourced.update(i for _t, i in self.stack if REF_ID_RX.fullmatch(i))
        if tag in ("script", "style", "title"):
            self.skip += 1
        if tag not in VOID:
            self.stack.append((tag, eid))

    def handle_startendtag(self, tag, attrs):
        eid = dict(attrs).get("id")
        if eid:
            self.ids.append(eid)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
            if tag in ("script", "style", "title"):
                self.skip -= 1
            if tag == "a":
                self.link = None
        else:
            self.errors.append("</%s> at line %d, open: %s"
                               % (tag, self.getpos()[0], [t for t, _i in self.stack[-3:]]))

    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)
        if self.link is not None:
            self.link[2] += data


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def shown(items):
    items = list(items)
    more = " and %d more" % (len(items) - SHOWN) if len(items) > SHOWN else ""
    return ", ".join(str(i) for i in items[:SHOWN]) + more


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=os.getcwd())
    ap.add_argument("page")
    ap.add_argument("terms", nargs="?")
    args = ap.parse_args()
    page = os.path.normpath(os.path.join(args.root, args.page))
    folder = os.path.dirname(page)
    try:
        html = read(page)
    except OSError as exc:
        print("cannot read the page: %s" % exc.strerror)
        return 2
    fails = []

    def check(name, bad):
        bad = list(bad)
        print(("FAIL " if bad else "ok   ") + name + (": " + shown(bad) if bad else ""))
        if bad:
            fails.append(name)

    p = Page()
    p.feed(html)
    p.close()
    ids = set(p.ids)
    check("tags balance", p.errors + ["<%s> never closed" % t for t, _i in p.stack])
    check("ids are unique", sorted(i for i, n in Counter(p.ids).items() if n > 1))
    check('every href="#x" has id="x"', sorted(p.hrefs - ids))
    check("questions are id q-NN and references id ref-NN",
          sorted(i for i in ids if UNHYPHENATED_RX.fullmatch(i)))

    text = "".join(p.text)
    codes = sorted({"%s-%s" % m.groups() for m in CODE_RX.finditer(text)})
    check("every Q-NN and REF-NN on the page has its entry",
          [c for c in codes if c.lower() not in ids])
    refs = sorted(i for i in ids if REF_ID_RX.fullmatch(i))
    check("every reference entry has a source link", [r for r in refs if r not in p.sourced])
    check("every question entry has data-status open, answered, decided or dropped",
          ["%s=%s" % (q, s) for q, s in sorted(p.status.items()) if s not in STATUSES])

    # A MARKER IS A LINK TO A QUESTION THAT READS "?" OR "✓", AND IT CARRIES CLASS `qm`. A
    # marker under another class name was invisible to the check that looked for `a.qm`, which
    # then passed on a page of a hundred markers it never read.
    markers = [(h, c, t.strip()) for h, c, t in p.links if t.strip()[:1] in ("?", "✓")]
    check('every question marker carries class="%s"' % MARKER_CLASS,
          [t for h, c, t in markers if MARKER_CLASS not in c])
    check("every marker reads ? exactly when its question is open",
          ["%s, question %s" % (t, p.status.get(h)) for h, c, t in markers
           if (t[:1] == "?") != (p.status.get(h) == "open")])

    refmd = os.path.join(folder, "REFERENCES.md")
    md = set(REFMD_RX.findall(read(refmd))) if os.path.isfile(refmd) else set()
    on_page = {r[4:] for r in refs}
    check("REFERENCES.md lists the same entries as the page",
          ["REF-%s only on the page" % n for n in sorted(on_page - md)]
          + ["REF-%s only in REFERENCES.md" % n for n in sorted(md - on_page)])
    readme = os.path.join(folder, "README.md")
    check("README.md beside the page has a Draft history",
          [] if os.path.isfile(readme) and re.search(r"^#+\s+Draft history", read(readme), re.M)
          else ["README.md missing, or it has no Draft history heading"])

    files = sorted(os.path.join(d, f) for d, _ds, fs in os.walk(folder) for f in fs)
    terms_path = os.path.normpath(os.path.join(args.root, args.terms)) if args.terms else ""
    check("no terms list inside the page folder",
          [os.path.relpath(f, folder) for f in files
           if TERMS_NAME_RX.search(os.path.basename(f)) or f == terms_path])
    if not terms_path:
        print("skip terms: pass the terms list's path to run it")
    else:
        try:
            terms = [t.strip() for t in read(terms_path).splitlines() if t.strip()]
        except OSError as exc:
            print("cannot read the terms list: %s" % exc.strerror)
            return 2
        # WHOLE WORDS, as `grep -w` reads them: a short term inside a longer word is no leak.
        rx = re.compile(r"(?<!\w)(?:%s)(?!\w)" % "|".join(map(re.escape, terms)), re.I) \
            if terms else None
        hits = []
        for f in files:
            if f == terms_path or rx is None:
                continue
            try:
                body = read(f)
            except OSError:
                continue
            hits += ["%s:%d" % (os.path.relpath(f, folder), n)
                     for n, line in enumerate(body.splitlines(), 1) if rx.search(line)]
        check("no term from the terms list in the page folder (whole words, any case)", hits)

    print("all checks passed" if not fails else "%d check(s) failed" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
