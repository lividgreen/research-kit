#!/usr/bin/env python3
"""library — the reference library: one card per referred work, a check, a ranked find.

A card is one Markdown file, `cards/<key>.md` under the directory `library.toml`
names: front matter (the work's fields, how it was read, an optional kept copy,
links to other cards) and a body of two sections, `## Notes` (ours) and
`## Extracts` (what the work says at a place).  A card is read alone: nothing on
it names a record of any other system.  Whoever cites a work writes the cite
prefix and the key (`lib:jen1990` here), and asks this tool whether the key exists.

Writers (the only writers of key, state, read, related and copy):

  library register TITLE --kind K [--author "Surname, I."]... [--year Y] [--venue V]
             [--doi D] [--arxiv A] [--openalex W] [--zbmath Z] [--isbn I] [--url U]
             [--key KEY] [--read GRADE] [--read-on DATE] [--read-what W] [--via KEY]
             [--tag T]... [--note TEXT]... [--notes FILE] [--seed] [--file PATH]
                                       a new card; --file makes it an internal document, a tracked
                                       file of the project that is its own copy and that no bound
                                       document may cite
  library read KEY --grade GRADE [--what W] [--on DATE | --undated] [--via KEY] [--note TEXT]
  library note KEY [--note TEXT]... [--notes FILE] [--tag T]...
                                       a dated note, tags: the body's writer for a load
  library extract KEY ID --at LOCATOR [--quote TEXT]... [--says TEXT] [--caveat TEXT] [--rule TEXT]
             [--on DATE] [--edition TEXT] [--unanchored WHY] [--replace]
                                       an addressed extract, cited as key#id and anchored by `check`
                                       in the kept copy's text (a line-end hyphen read both ways; a number
                                       fused to a word, a heuristic, matched with the word)
  library type KEY [--title T] [--author A]... [--year Y] [--venue V] [--kind K]
             [--doi D] [--arxiv A] [--openalex W] [--zbmath Z] [--isbn I] [--url U]
                                       a field or an identifier corrected by the hand, and marked; a corrected
                                       identifier clears `verified`
  library relate KEY KEY [--drop]      a symmetric, non-transitive link
  library exclude KEY --reason R | --undo
  library keep KEY FILE [--from URL | --redistributable] [--on DATE] [--version V] [--move] [--replace]
                                       a file obtained by hand taken in as the card's copy: under the tracked
                                       kept directory when the project names one, else in the store

  library batch FILE                   many of the writes above in one run, all or none, copies included: FILE, or
                                       `-`, holds one JSON object a line, {"do": COMMAND, ...}

Online, on demand and never part of `check` (no key needed; `LIBRARY_MAILTO`, `OPENALEX_API_KEY`
and `SEMANTIC_SCHOLAR_API_KEY` are read from the environment when set, never from a file):

  library resolve ENTRY [--doi D] [--arxiv A] [--openalex W] [--title T] [--at NAME] [--register]
             [--pick N] [--override REASON] [--key KEY] [--kind K] [--author A]... [--year Y]
             [--venue V] [--tag T]... [--note TEXT]... [--seed]
                                       candidates for a reference entry, each put to an identity
                                       check against it; --register writes the card from the one
                                       that passes, the tool typing the fields; a field given here
                                       by the hand is kept where the resolver's differs
  library verify REF... [--take FIELD]...   re-resolve a card's identifiers, compare, stamp `verified`
  library fetch KEY [--url U] [--version V] [--pdf] [--replace]
                                       a copy by the card's identifiers — arXiv's TeX source, else its
                                       PDF, else the card's address — kept in the store with its hash,
                                       date, version, address and page count, its text beside it by page
  library restore [KEY...]             every recorded copy the store has lost, fetched from its recorded
                                       address and checked against its hash; a copy obtained by hand named,
                                       restored from version control where the project keeps it tracked
  library watch [NAME...]              each watch looks once: the newest works citing a card, the works
                                       OpenAlex relates to it, the newest answers to a saved arXiv or GitHub
                                       query; what no run has seen and no card or candidate names is proposed.
                                       A check, not a schedule: it keeps what it has seen and no clock
  library watch --add NAME (--citing KEY | --related KEY | --arxiv QUERY | --github QUERY)
             [--since DATE] [--why TEXT]     a watch; --drop NAME, --list (both offline)
  library candidates [--excluded]      the works the watches surfaced (offline); --exclude ID... --reason R
                                       sets some aside for good

`library init [--dir library] [--kept] [--scan PATH]... [--documents GLOB]... [--internal DIR]...
[--force]` writes a project's `library.toml` and its directories; `library pages` prints the dashboard's page manifest.
`library resolve --url URL` takes a repository through its forge's API and any other page through
its citation metadata, for a project that cards tools and pages more than papers.

Views (one line per card; a card is named by its key or by any of its identifiers):

  library show REF...                  each card, its links resolved, its citing sites counted
  library find [WORDS...] [--tag T] [--grade G] [--state S] [--kind K] [--id V]
             [--limit N] [--from N]    ranked full-text search; its first line names the rankers
  library find --text WORDS...         the kept text searched: one line per page holding every word
  library page REF [N|N-M...]          the units of a kept copy — a PDF's pages, a TeX source's sections —
                                       or the text of each one named, a number or a range
  library related REF                  other cards by link, known-through, tags, cited together
  library cited REF                    where the key is cited, computed from the configured paths
  library entries [--untied]           the documents' reference entries, each with the card it is tied to
  library claims [DOC...] [--uncovered]   the documents' claim-shaped sentences naming a carded work,
                                       each with the extracts its card carries
  library citecheck [DOC...]           every author-year citation of a document's text answered by an
                                       entry of its own references, and every entry cited; exit 1 otherwise
  library keys                         every key with its state and grade, as JSON (the consumer's contract)
  library index [--check]              the generated INDEX.md
  library check                        every rule, and a coverage line saying what was not looked at

`--json` on every command.  Exit 0 applied / 1 refused or a violation / 2 could not run.
`--selftest` builds a temporary tree, runs the happy path and plants one defect per rule.

Standard library only.  Front matter is a small YAML subset this file reads and
writes itself: `field: scalar`, a block list of scalars, a one-level block map; a
string that is not a plain word is written in double quotes, JSON's escapes.
"""

import argparse
import contextlib
import datetime as dt
import difflib
import filecmp
import functools
import hashlib
import html
import http.client
import importlib.util
import io
import json
import os
import re
import select
import shlex
import shutil
import signal
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
import traceback
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

STATES = ("registered", "excluded")
# How a work was read: a claim about us, never about the work.  `ungraded` is a
# seeded card nobody has assessed.
GRADES = ("ungraded", "unread", "skimmed", "parts", "full")
IDENTS = ("doi", "arxiv", "openalex", "zbmath", "isbn")
FIELDS = ("key", "state", "excluded", "kind", "title", "authors", "year", "venue",
          "doi", "arxiv", "openalex", "zbmath", "isbn", "url",
          "metadata", "verified", "read", "via", "copy", "related", "tags", "seeded", "created")
# A card that names a tracked file of the project is an internal document — a report, a survey, a review:
# a work like any other, except that the file is its copy and no bound document may cite it.
OPTIONAL = ("file",)
LISTS = ("authors", "related", "tags")
MAPS = {"metadata": ("from", "on", "typed"), "verified": ("on", "by"), "read": ("grade", "on", "what"),
        "excluded": ("on", "reason"), "copy": ("path", "sha256", "fetched", "version", "from", "pages", "text")}
SECTIONS = ("Notes", "Extracts")
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FENCE = "---"
INDEX_VERSION = "2"


class Refused(Exception):
    pass


class NotRun(Refused):
    """A check that could not run — a file it was given is missing, no document to read — exits 2, never 1."""


# --- configuration -----------------------------------------------------------

def find_root(start):
    p = Path(start).resolve()
    for cand in (p, *p.parents):
        if (cand / "library.toml").is_file():
            return cand
    raise Refused(f"no library.toml found above {start}")


def reflow_abbreviations(raw, toml):
    """The words `[reflow] abbreviations` lists, each without its one trailing full stop; a value that is no list of
    words, or an entry that is no abbreviation, is refused."""
    table = raw.get("reflow", {})
    if not isinstance(table, dict):
        raise Refused(f"{toml}: [reflow] is a table, `abbreviations` a list of words")
    listed = table.get("abbreviations", [])
    if not isinstance(listed, list):
        raise Refused(f"{toml}: [reflow] abbreviations is a list of words")
    out = []
    for e in listed:
        word = e[:-1] if isinstance(e, str) and e.endswith(".") else e
        if not (isinstance(word, str) and re.fullmatch(r"[A-Za-z]+(?:\.[A-Za-z]+)*", word)):
            raise Refused(f"{toml}: [reflow] abbreviations holds {e!r}: an abbreviation is letters, with a full stop only inside it (`Phys`, `e.g`)")
        out.append(word)
    return tuple(dict.fromkeys(out))


class Config:
    def __init__(self, root):
        self.root = Path(root)
        try:
            raw = tomllib.loads((self.root / "library.toml").read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
            raise Refused(f"{self.root / 'library.toml'} does not parse: {e}")
        paths = raw.get("paths", {})
        self.dir_name = paths.get("library", "library")
        self.dir = self.root / self.dir_name
        self.cards = self.dir / "cards"
        self.index = self.dir / "INDEX.md"
        # The watches with what each has seen, and the works a watch surfaced: tracked, written by the tool.
        self.watch_file = self.dir / "watch.toml"
        self.cand_file = self.dir / "candidates.toml"
        # Kept copies and the derived full-text index; the project keeps it out of version control.
        self.store_name = paths.get("store")
        self.store = self.root / self.store_name if self.store_name else None
        # Copies nothing can fetch again — obtained by hand, with no address: a tracked directory when
        # the project names one ([paths] kept), the store otherwise; their text is derived under the store.
        self.kept_name = paths.get("kept")
        self.kept = self.root / self.kept_name if self.kept_name else None
        self.reflow_module = paths.get("reflow_module")
        self.abbreviations = reflow_abbreviations(raw, "library.toml")
        self.kinds = as_tuple(raw.get("card", {}).get("kinds", (
            "article", "book", "chapter", "preprint", "thesis", "report", "document", "web", "repository", "dataset")))
        cite = raw.get("cite", {})
        self.cite_prefix = cite.get("prefix", "lib:")
        self.scan = as_tuple(cite.get("scan", ()))
        self.cite_re = re.compile(r"(?<![A-Za-z0-9])%s([a-z0-9][a-z0-9-]*)" % re.escape(self.cite_prefix))
        self.cite_ex_re = re.compile(r"(?<![A-Za-z0-9])%s([a-z0-9][a-z0-9-]*)#([a-z0-9][a-z0-9-]*)" % re.escape(self.cite_prefix))
        self.limit = int(raw.get("find", {}).get("limit", 10))
        # Internal documents: the kinds a card naming a tracked file takes, and the directories whose
        # every file has such a card.
        internal = raw.get("internal", {})
        self.internal_kinds = as_tuple(internal.get("kinds", ("report", "document")))
        self.internal_dirs = as_tuple(internal.get("directories", ()))
        # The shapes of a sentence that credits the document against a named work: regular expressions.
        self.claim_shapes = as_tuple(raw.get("claims", {}).get("shapes", CLAIM_SHAPES))
        # The command that prints a PDF's text with a form feed between pages; `{file}` stands for the copy.
        tc = raw.get("copy", {}).get("text_command", ())
        self.text_command = tuple(shlex.split(tc)) if isinstance(tc, str) else tuple(tc)
        self.rederived = set()  # the keys of the copies whose kept text a read derived again, the record being absent or stale
        # The documents whose reference entries are tied to cards, and the heading their entries stand under.
        ent = raw.get("entries", {})
        self.entry_docs = as_tuple(ent.get("documents", ()))
        self.entry_heading = ent.get("heading", "References")
        for pattern in self.entry_docs:
            if found := directory_bound(self.root, str(pattern)):
                raise Refused(f"library.toml: [entries] documents holds \"{pattern}\", which {found[0]}: name the files by a glob, \"{found[1]}\"")
        self._reflow = None

    def reflow(self, text):
        if self._reflow is None:
            fn = None
            if self.reflow_module and (self.root / self.reflow_module).is_file():
                spec = importlib.util.spec_from_file_location("_reflow", self.root / self.reflow_module)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                fn = getattr(mod, "reflow_text", None)
            self._reflow = fn or (lambda t: _builtin_reflow(t, self.abbreviations))
        lines = text.split("\n")
        if not any(EX_HEAD_START.match(ln) for ln in lines):
            return self._reflow(text)
        # an extract's head line is structure, not prose: its locator ("p. 5") or edition is never split
        out, run = [], []
        for ln in lines + [None]:
            if ln is None or EX_HEAD_START.match(ln):
                if run:
                    out.append(self._reflow("\n".join(run)))
                    run = []
                if ln is not None:
                    out.append(ln)
            else:
                run.append(ln)
        return "\n".join(out)

    @property
    def reflow_source(self):
        if self.reflow_module and (self.root / self.reflow_module).is_file():
            return self.reflow_module
        return f"built-in with {len(self.abbreviations)} abbreviation(s) of the project's" if self.abbreviations else "built-in"

    def scan_files(self):
        out = []
        for s in self.scan:
            p = self.root / s
            if p.is_file():
                out.append(p)
            elif p.is_dir():
                out += sorted([*p.rglob("*.md"), *p.rglob("*.tex")])
        return out


def directory_bound(root, pattern):
    """Where `pattern`, an entry of `[entries] documents`, is a directory or a glob that matches one: what it is, and the glob to
    write in its place; None otherwise, a path that does not exist among them."""
    base = pattern.rstrip("/")
    if os.path.isabs(base):  # a glob is taken from the root alone: an absolute one ends in a traceback
        base = os.path.relpath(base, root)
    try:
        if (root / pattern).is_dir():
            what, d = "is a directory", root / pattern
            base = re.sub(r"([*?\[])", r"[\1]", base)  # the directory's own name, which the glob must not read as a pattern
        else:
            d = next((m for m in sorted(root.glob(pattern)) if m.is_dir()), None)
            if d is None:
                return None
            what = "matches the project's root" if d == root else f"matches the directory {d.relative_to(root).as_posix()}"
    except (ValueError, NotImplementedError):  # a pattern pathlib takes no glob of
        return None
    if base in ("", "."):
        base = "*"
    elif base.split("/")[-1] != "*":
        base += "/*"
    return what, base + (".tex" if any(d.glob("*.tex")) and not any(d.glob("*.md")) else ".md")


def as_tuple(v):
    """A list binding; one string written where a list is meant is that one item, not its characters."""
    return (v,) if isinstance(v, str) else tuple(v)


_SENT = re.compile(r"([.?!])([\"”’')\]*`]*)[ \t]+(?=[A-Z0-9*`(\[“\"§_])")
FENCE_RUN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
# The abbreviations the built-in reflow does not split after: the lowercase Latin ones are compared in any case, the capitalised
# ones as spelled, and `et al.` by the `et ` before it.  A project with others (journal names such as `Amer.` and `Math.`) lists
# them under `[reflow] abbreviations`, and binds its own reflow module only where it wants another splitter.
BUILTIN_ABBREVIATIONS = frozenset((
    "cf", "e.g", "i.e", "vs", "resp", "approx", "ibid",
    "Prop", "Thm", "Lem", "Def", "Eq", "Fig", "Sec", "Ch", "No", "Vol", "Eqs", "Figs", "Secs", "Thms", "Props"))
# The words after which a full stop is no sentence's end where a number follows (`p. 12`, `vol. 54`), compared in lowercase; a single
# capital letter (the matrix `P.`) is still a sentence's end.
BUILTIN_LOCATORS = frozenset(("p", "pp", "vol", "no", "eq", "eqs", "ch", "sec", "secs", "fig", "figs"))


def fence_after(fence, line):
    """The code fence open after `line`, by CommonMark's rule, given `fence`, the one open before it (its opening
    run of backticks or tildes, or None): a fence closes only on a run of its own character at least as long,
    with nothing after it."""
    m = FENCE_RUN.match(line)
    if fence is None:
        return m.group(1) if m and not (m.group(1)[0] == "`" and "`" in m.group(2)) else None
    return None if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip() else fence


def in_code_span(line, pos):
    """Whether `pos` of `line` lies where the reflow must not split: after an odd number of backticks, as the reflow has
    always counted, or inside a span whose fence is a longer run (CommonMark: a run of backticks opens a span that the next
    run of the same length closes), which that count splits though it holds a whole sentence."""
    if line.count("`", 0, pos) % 2 == 1:
        return True
    runs = [(m.start(), m.end()) for m in re.finditer(r"`+", line)]
    i = 0
    while i < len(runs) and runs[i][0] < pos:
        n = runs[i][1] - runs[i][0]
        close = next((j for j in range(i + 1, len(runs)) if runs[j][1] - runs[j][0] == n), None)
        if close is None:
            i += 1
        elif pos < runs[close][1]:
            return True
        else:
            i = close + 1
    return False


def _builtin_reflow(text, abbreviations=()):
    own = re.compile(r"(?<![A-Za-z])(?:%s)$" % "|".join(map(re.escape, sorted(abbreviations, key=len, reverse=True)))) if abbreviations else None
    out, fence = [], None
    for line in text.split("\n"):
        was, fence = fence, fence_after(fence, line)
        if was or fence or not line.strip() or line.lstrip().startswith(("#", "|", ">")) or line.startswith("    "):
            out.append(line)
            continue
        m = re.match(r"^( *)([-*+] |\d+[.)] )?", line)
        indent, marker = m.group(1), m.group(2) or ""
        body, cont = line[m.end():], indent + " " * len(marker)
        parts, start = [], 0
        for b in _SENT.finditer(body):
            word = re.search(r"(?:[A-Za-z]\.)*[A-Za-z]+$", body[:b.start()])
            if b.group(1) == "." and word and (word.group() in BUILTIN_ABBREVIATIONS or word.group().lower() in BUILTIN_ABBREVIATIONS
                                               or re.search(r"\bet al$", body[:b.start()])):  # `cf.`, `Thm.`, `et al.`, but `A.` is a sentence
                continue
            if b.group(1) == "." and word and word.group().lower() in BUILTIN_LOCATORS and body[b.end():b.end() + 1] in tuple("0123456789") \
                    and not (len(word.group()) == 1 and word.group().isupper()):  # `p. 12`, `pp. 3–4`, `vol. 54`; the matrix `P. 12` is a sentence
                continue
            if own and b.group(1) == "." and own.search(body[:b.start()]):  # a word of the project's `[reflow] abbreviations`, as spelled
                continue
            if in_code_span(body, b.start()) or re.match(r"^(?:[-*+](?:[ \t]|$)|\d+[.)](?:[ \t]|$)|#|>|\|)", body[b.end():]) \
                    or re.fullmatch(r"(\*\*|__)(?:[^*_\s]+ ){0,3}[^*_\s]+(?: \([^()]*\))?\.\1", body[start:b.end(2)].strip()) \
                    or not start and re.fullmatch(r"(\*\*\*|\*)(?:\([^()]*\) (?:[^*_\s]+ ){0,3}[^*_\s]+|(?:[^*_\s]+ ){0,3}[^*_\s]+(?: \([^()]*\))?)\.\1",
                                                  body[:b.end(2)].strip()):  # a label, **State.**, **Lemma 2 (Jen 1990).**; at the line's start, *Proof.* too
                continue
            parts.append(body[start:b.end(2)].strip())
            start = b.end()
        parts.append(body[start:].strip())
        parts = [p for p in parts if p]
        if len(parts) < 2:  # a line not split is left as written, a hard break's two trailing spaces with it
            out.append(line)
            continue
        out.append(indent + marker + parts[0])
        out += [cont + p for p in parts[1:]]
        if line.endswith("  "):  # a hard break's two trailing spaces stay where the line ends
            out[-1] += "  "
    return "\n".join(out)


# --- front matter: a YAML subset, read and written here ------------------------

BARE = re.compile(r"^[A-Za-z][A-Za-z0-9_./-]*$")
KEYWORDS = {"null", "true", "false", "yes", "no", "on", "off", "y", "n", "none"}


def scalar(v):
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, int):
        return str(v)
    s = str(v)
    return s if BARE.match(s) and s.lower() not in KEYWORDS else json.dumps(s, ensure_ascii=False)


def unscalar(s, where):
    s = s.strip()
    if s in ("null", "~"):
        return None
    if s in ("true", "false"):
        return s == "true"
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if s.startswith('"'):
        try:
            v = json.loads(s)
        except ValueError:
            v = None
        if isinstance(v, str):
            return v
        raise Refused(f"{where}: not a double-quoted string")
    if len(s) >= 2 and s[0] == s[-1] == "'" and "'" not in s[1:-1].replace("''", ""):
        return s[1:-1].replace("''", "'")  # read a single-quoted string; the tool writes double quotes
    if BARE.match(s) and s.lower() not in KEYWORDS:
        return s
    raise Refused(f"{where}: write the value in double quotes")


def dump_front(fm):
    out = []
    for k, v in fm.items():
        if isinstance(v, list):
            out += [f"{k}:"] + [f"- {scalar(x)}" for x in v] if v else [f"{k}: []"]
        elif isinstance(v, dict):
            out += [f"{k}:"] + [f"  {sk}: {scalar(sv)}" for sk, sv in v.items()]
        else:
            out.append(f"{k}: {scalar(v)}")
    return "\n".join(out)


def load_front(text, name):
    fm, lines, i = {}, text.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^([a-z_]+):(?: (.*))?$", line)
        if not m:
            raise Refused(f"{name}: front matter line {i + 2} is not `field: value`")
        k, rest = m.group(1), (m.group(2) or "").strip()
        if k in fm:
            raise Refused(f"{name}: field {k} twice")
        i += 1
        if rest == "[]":
            fm[k] = []
        elif rest:
            fm[k] = unscalar(rest, f"{name}: {k}")
        else:
            items, sub = [], {}
            while i < len(lines) and lines[i].startswith(("- ", "  ")):
                if lines[i].startswith("- "):
                    items.append(unscalar(lines[i][2:], f"{name}: {k}"))
                else:
                    sm = re.match(r"^  ([a-z0-9_]+): (.*)$", lines[i])
                    if not sm:
                        raise Refused(f"{name}: front matter line {i + 2} is not `  field: value`")
                    sub[sm.group(1)] = unscalar(sm.group(2), f"{name}: {k}.{sm.group(1)}")
                i += 1
            if items and sub or not (items or sub):
                raise Refused(f"{name}: field {k} has no value (an empty one is written null or [])")
            fm[k] = items or sub
    return fm


# --- cards -------------------------------------------------------------------

class Card:
    __slots__ = ("path", "fm", "body")

    def __init__(self, path, fm, body):
        self.path, self.fm, self.body = path, fm, body

    @property
    def key(self):
        return self.path.stem

    def __getitem__(self, k):
        return self.fm.get(k)

    @property
    def grade(self):
        r = self.fm.get("read")
        return r.get("grade") if isinstance(r, dict) else None


def parse(path):
    try:
        text = path.read_text(encoding="utf-8-sig")  # an editor's byte-order mark is not part of the record
    except UnicodeDecodeError as e:
        raise Refused(f"{path.name}: not UTF-8 ({e.reason} at byte {e.start})")
    if not text.startswith(FENCE + "\n"):
        raise Refused(f"{path.name}: no front matter")
    end = text.find("\n" + FENCE + "\n", len(FENCE))
    if end < 0 and text.endswith("\n" + FENCE):  # a record that is front matter alone, its last newline dropped
        end = len(text) - len(FENCE) - 1
    if end < 0:
        raise Refused(f"{path.name}: unterminated front matter")
    fm = load_front(text[len(FENCE) + 1:end], path.name)
    return Card(path, fm, text[end + len(FENCE) + 2:].lstrip("\n"))


def render(fm, body):
    body = body.rstrip("\n")
    return f"{FENCE}\n{dump_front(fm)}\n{FENCE}\n" + (f"\n{body}\n" if body else "")


def load_all(cfg):
    """Every card that parses, and one problem per card that does not."""
    cards, broken = {}, []
    if cfg.cards.is_dir():
        for p in sorted(cfg.cards.glob("*.md")):
            try:
                cards[p.stem] = parse(p)
            except Refused as e:
                broken.append({"code": "L0", "key": p.stem, "path": rel(cfg, p), "msg": str(e)})
    return cards, broken


def rel(cfg, path):
    try:
        return str(Path(path).resolve().relative_to(cfg.root.resolve()))
    except ValueError:
        return str(path)


def sections(body):
    """The body as {heading: text}, in order; text before the first heading is under ''."""
    out, cur = {"": []}, ""
    for line in body.split("\n"):
        m = re.match(r"^## (.+?)\s*$", line)
        if m:
            cur = m.group(1)
            out.setdefault(cur, [])
        else:
            out[cur].append(line)
    return {k: "\n".join(v).strip("\n") for k, v in out.items()}


def body_of(notes="", extracts="", sec=None):
    """The body: `## Notes`, `## Extracts`, and — so that a writer never drops a word it did not write —
    whatever else `sec` (the body's sections as read) carried before or after them, as it stood."""
    rest = {k: v for k, v in (sec or {}).items() if k not in ("Notes", "Extracts")}
    head = (rest.pop("", "").strip() + "\n\n") if rest.get("", "").strip() else ""
    tail = "".join(f"\n## {k}\n" + (f"\n{v.strip()}\n" if v.strip() else "") for k, v in rest.items() if k)
    return head + "## Notes\n" + (f"\n{notes.strip()}\n" if notes.strip() else "") + \
           "\n## Extracts\n" + (f"\n{extracts.strip()}\n" if extracts.strip() else "") + tail


def add_note(card, today, text):
    sec = sections(card.body)
    notes = (sec.get("Notes", "") + f"\n\n{today} — {text}").strip()
    card.body = body_of(notes, sec.get("Extracts", ""), sec)


# --- a batch: many writes in one run, all or none (the row's reader is duplicated byte-identical in flow.py and library.py) ---

BATCH_NAME = re.compile(r"^([+-]?)@([a-z][a-z0-9_-]*)$")
_BATCH = [None]  # what a running batch holds: `texts`, the text a row gives for an argument that reads a file; None outside one


_HOLD = [None]  # what a running writing command holds, to put back where it is stopped; None outside one
_SAID = [""]  # what the line of a stopped command says after `interrupted`; empty for a read and once the write stands
NOTHING = ", nothing was written"


def hold_file(path):
    """What stands at `path` before a writing command's first write to it, noted before the write: (where it links or None, its bytes
    or None where there is no file, its mode)."""
    held = _HOLD[0]
    if held is None or path in held["files"]:
        return
    link = os.readlink(path) if path.is_symlink() else None
    held["files"][path] = (link, path.read_bytes(), path.stat().st_mode) if path.is_file() else (link, None, None)


def make_dirs(d):
    """`d` made with its parents, each that was not there noted first, so that a stopped command leaves none behind."""
    if _HOLD[0] is not None:
        for p in (d, *d.parents):
            if p.exists():
                break
            _HOLD[0]["made"].append(p)
    d.mkdir(parents=True, exist_ok=True)


def prune_dirs(made):
    """The directories a command made, removed where nothing is left in them, the deepest first."""
    for d in sorted(made, reverse=True):
        with contextlib.suppress(OSError):
            d.rmdir()


def replace_file(path, write, mode):
    """The file replaced in one step by what `write` puts in a temporary file beside it, given `mode` where one is named."""
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        write(tmp)
        if mode is not None:
            os.chmod(tmp, mode & 0o7777)
        os.replace(tmp, path)
    except BaseException:  # no temporary file is left behind
        tmp.unlink(missing_ok=True)
        raise


def put_back(path, held):
    """A file as `hold_file` noted it: its bytes and its mode, or gone; one that stands so already is not written."""
    link, data, mode = held
    if link is not None:
        if not path.is_symlink():
            path.unlink(missing_ok=True)
            os.symlink(link, path)
        path = Path(os.path.realpath(path))
    if data is None:
        path.unlink(missing_ok=True)
    elif not (path.is_file() and path.stat().st_mode == mode and path.read_bytes() == data):
        replace_file(path, lambda tmp: tmp.write_bytes(data), mode)


@contextlib.contextmanager
def printed_after():
    """What a writing command prints on the standard output, held until what it wrote stands or is undone, and printed with the
    signals' own handlers back: a command blocked on a pipe nobody reads can still be stopped."""
    said = io.StringIO()

    def say():
        sys.stdout.write(said.getvalue())
        with contextlib.suppress(OSError):  # a closed pipe is told at exit, as it was
            sys.stdout.flush()
    try:
        with contextlib.redirect_stdout(said):
            yield
    except KeyboardInterrupt:
        raise
    except BaseException:
        say()
        raise
    _SAID[0] = ""  # nothing is left to write or to undo
    say()


def say_interrupted(tool):
    """The one line of a stopped run, with no wait on a pipe nobody reads: a stream that takes nothing now is dropped."""
    for fd in (1, 2):
        with contextlib.suppress(OSError, ValueError):
            if os.name != "nt" and not select.select([], [fd], [], 0)[1]:
                null = os.open(os.devnull, os.O_WRONLY)
                os.dup2(null, fd)
                os.close(null)
    print(f"{tool}: interrupted{_SAID[0]}", file=sys.stderr)


@contextlib.contextmanager
def batch_signals():
    """SIGTERM, what an agent's tool sends at a time limit, ends a run as Ctrl-C does, so that what it wrote is undone.
    Yields the call that holds both off, for the undo itself.  Off the main thread no signal can be taken, and none is."""
    held = {}

    def hush():
        for n in held:
            signal.signal(n, signal.SIG_IGN)

    def stop(num, frame):
        hush()
        raise KeyboardInterrupt
    try:
        for n in (signal.SIGINT, signal.SIGTERM):
            if signal.getsignal(n) != signal.SIG_IGN:
                held[n] = signal.signal(n, stop)
    except ValueError:
        pass
    try:
        yield hush
    finally:
        for n, old in held.items():
            signal.signal(n, old)


def batch_rows(text):
    """The rows of a batch's file, one JSON object a line: [(the line's number, the row or None, why it is refused or None)]."""
    out = []
    for n, line in enumerate(text.removeprefix("\ufeff").split("\n"), 1):  # a JSON string may hold what `splitlines` cuts at
        if not line.strip():
            continue
        twice = []

        def pairs(items):
            twice.extend(k for i, (k, _) in enumerate(items) if k in dict(items[:i]))
            return dict(items)
        try:
            row = json.loads(line, object_pairs_hook=pairs)
        except ValueError as e:
            out.append((n, None, f"not valid JSON ({e})"))
            continue
        if not (isinstance(row, dict) and isinstance(row.get("do"), str)):
            out.append((n, None, 'a row is a JSON object whose "do" names the command: {"do": "note", …}'))
        else:  # of two values JSON reads the last, and the other would be dropped with no word
            out.append((n, row, f"the row gives {json.dumps(twice[0])} twice" if twice else None))
    return out


def batch_name(row, given):
    """The name a row's "as" gives what it makes, or None; refused where it is no name or an earlier row's."""
    if "as" not in row:
        return None
    name = row["as"]
    if not (isinstance(name, str) and BATCH_NAME.match("@" + name)):
        raise Refused('"as" is a name of lowercase letters, digits, hyphens and underscores, a letter first')
    if name in given:
        raise Refused(f'"as": "{name}" is the name row {given[name]} gave already')
    return name


def batch_args(parser, row, n, may, bulk, texts, ids, names, failed):
    """The arguments a row's command reads, parsed by that command's own parser.  A key is the argument's name as the command's
    help gives it, a flag's without its dashes; a list gives an argument several times, `true` a flag alone.  The arguments
    `bulk` are the command's own forms for many and no row's.  A key of `texts` holds the text itself where the command line
    takes a file.  Under a key of `ids`, a value `@NAME` (`+@NAME`, `-@NAME`) is the id or the key the row carrying
    `"as": "NAME"` made (`names`; `failed`, those of the refused rows); under another key it is text, kept as written."""
    do = row["do"]
    subs = next(x for x in parser._actions if isinstance(x, argparse._SubParsersAction)).choices
    if do not in may:
        raise Refused(f"{do!r} is no command a batch runs: it runs {', '.join(sorted(may))}")
    sub, positional, flags = subs[do], [], {}
    for x in sub._actions:
        if x.dest == "help" or x.dest in bulk:
            continue
        if not x.option_strings:
            positional.append(x)
        else:
            flags.update({o[2:]: x for o in x.option_strings if o.startswith("--")})
    known = [x.dest for x in positional] + sorted(flags)
    given = {k: v for k, v in row.items() if k not in ("do", "as")}
    if unknown := [k for k in given if k not in known]:
        raise Refused(f"{do} has no {', '.join(map(json.dumps, unknown))} here; its keys are {', '.join(known)}")

    def value(k, v):
        if isinstance(v, bool) or v is None or isinstance(v, (dict, list)):
            raise Refused(f'"{k}" is a string, a number or a list of them')
        v = str(v)
        if "\0" in v or any("\ud800" <= c <= "\udfff" for c in v):  # a command line cannot give one, and no file takes a lone surrogate
            raise Refused(f'"{k}" holds a NUL or half of a surrogate pair')
        if k in texts:
            token = f"row {n}'s {k}"
            _BATCH[0]["texts"][token] = v
            return token
        if k in ids and (m := BATCH_NAME.match(v)):
            name = m.group(2)
            if name in failed:
                raise Refused(f"not tried: @{name} is what a refused row was to make")
            if name not in names:
                raise Refused(f'"{k}" names @{name}, which no row above made ("as": "{name}")')
            return m.group(1) + names[name]
        return v

    def values(k, x, v):
        if not isinstance(v, list):
            return [value(k, v)]
        if x.nargs in (None, "?") and not isinstance(x, argparse._AppendAction):  # the parser would keep the last alone
            raise Refused(f'"{k}" takes one value, not a list')
        return [value(k, i) for i in v]

    argv, tail, rest, absent = [], [], False, None
    for k, v in given.items():
        if k not in flags:
            continue
        x = flags[k]
        if x.nargs == 0:
            if v is not True:
                raise Refused(f'"{k}" is a flag: true, or the key left out')
            argv.append(f"--{k}")
        elif x.nargs in ("+", "*") or isinstance(x.nargs, int):
            argv += [f"--{k}"] + values(k, x, v if isinstance(v, list) else [v])
        else:
            argv += [f"--{k}={i}" for i in values(k, x, v)]
    for x in positional:
        if x.dest in given:
            if absent:  # the value would be read as the absent argument's
                raise Refused(f'{do} needs "{absent}" where "{x.dest}" is given')
            tail += values(x.dest, x, given[x.dest])
            rest = rest or x.nargs == argparse.REMAINDER
        elif x.nargs == "?":
            absent = absent or x.dest
        elif x.nargs not in ("*", argparse.REMAINDER):
            raise Refused(f'{do} needs "{x.dest}"')
    said = io.StringIO()
    try:
        with contextlib.redirect_stderr(said):
            a = sub.parse_args(argv + ([] if rest else ["--"]) + tail)
    except SystemExit:
        raise Refused(said.getvalue().strip().rsplit("error: ", 1)[-1])
    a.cmd = do
    return a


def write_whole(path, text):
    """The file replaced in one step, its mode kept: a reader never sees it half-written, and a failure leaves the old file."""
    hold_file(path)
    replace_file(path, lambda tmp: tmp.write_text(text, encoding="utf-8"), path.stat().st_mode if path.is_file() else None)


@contextlib.contextmanager
def project_lock(cfg, directory, tool):
    """One writer at a time: two writes at once would mint one id or key twice, or lose one of two edits
    to a file.  An OS lock, released by the OS when the process ends, so a crash leaves none behind: on
    the directory itself, or on Windows on a file outside the project named by it.  A writer that finds
    it held says so once and waits."""
    if not directory.is_dir():
        yield
        return
    waiting = f"{tool}: another {tool} command is writing {rel(cfg, directory)}; waiting for it to finish"
    if os.name != "nt":
        import fcntl
        try:
            fd = os.open(directory, os.O_RDONLY)
        except OSError as e:
            raise Refused(f"cannot lock {rel(cfg, directory)} for this write: {e}")
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                print(waiting, file=sys.stderr)
                fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)
        return
    import msvcrt
    name = f"{tool}-" + hashlib.sha256(str(directory.resolve()).lower().encode()).hexdigest()[:16] + ".lock"
    try:
        f = open(Path(tempfile.gettempdir()) / name, "a+")
    except OSError as e:
        raise Refused(f"cannot lock {rel(cfg, directory)} for this write: {e}")
    with f:
        said = False
        while True:
            try:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if not said:
                    print(waiting, file=sys.stderr)
                    said = True
                time.sleep(0.05)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def write_card(cfg, card):
    card.body = cfg.reflow(card.body) if card.body else card.body
    make_dirs(card.path.parent)
    write_whole(card.path, render(card.fm, card.body))


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", str(text)) if not unicodedata.combining(c)).lower()


def surname(author):
    """`Surname, I.` gives the surname; a name with no comma gives its last word."""
    a = str(author).strip()
    return a.split(",")[0].strip() if "," in a else (a.split()[-1] if a.split() else "")


def who_of(fm):
    """A work's authors as a card names them: the surname of one, two joined by `&`, the first and `et al.` for more."""
    names = [surname(a) if "," in str(a) else str(a).strip() for a in fm.get("authors") or []]  # a body's name stands whole
    return names[0] if len(names) == 1 else " & ".join(names) if len(names) == 2 else f"{names[0]} et al." if names else ""


def label(fm):
    who = who_of(fm)
    year = f" ({fm['year']})" if fm.get("year") else ""
    return f"{who}{year} — {fm.get('title')}" if who else f"{fm.get('title')}{year}"


def make_key(cards, authors, year, title, file=None):
    """The pinned key: first surname and year, a letter added on a clash; never regenerated afterwards.
    An internal document's is its file's stem, which names the work where an author and a year do not:
    a project's reports share their author and carry no year of publication."""
    stem = Path(file).stem if file else authors and surname(authors[0]) or (str(title).split() or ["work"])[0]
    letters = re.sub(r"[^a-z0-9]+", "-", fold(stem).encode("ascii", "ignore").decode()).strip("-")
    if not letters:
        raise Refused(f"no key can be made of {stem!r} in ASCII letters: give one with --key")
    base = letters + (str(year) if year and not file else "")
    key, n = base, 1
    while key in cards:
        n += 1
        key = base + "abcdefghijklmnopqrstuvwxyz"[n - 1] if n <= 26 else f"{base}-{n}"
    return key


def norm_ident(field, value):
    """An identifier as stored: no resolver prefix, an arXiv identifier without its version."""
    v = str(value).strip()
    if field == "doi":
        v = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", v, flags=re.I)
    elif field == "arxiv":
        v = re.sub(r"v\d+$", "", re.sub(r"^(https?://arxiv\.org/abs/|arxiv:)", "", v, flags=re.I))
    elif field == "openalex":
        v = re.sub(r"^https?://openalex\.org/", "", v, flags=re.I)
    return v


def one_work(f, a, b):
    """Whether two cards, or a card and the fields of a new one, that carry the same identifier `f` are one work by it.  An ISBN is a
    book's: every chapter and every paper of a volume carries it, so it makes no one work where either is a chapter or the two carry
    different DOIs."""
    if f != "isbn":
        return True
    dois = {norm_ident("doi", x["doi"]).lower() for x in (a, b) if x.get("doi")}
    return "chapter" not in (a.get("kind"), b.get("kind")) and len(dois) < 2


def by_ref(cards, ref):
    """A card by its key, or by any of its identifiers; an ISBN that several cards carry names none of them."""
    if ref in cards:
        return cards[ref]
    for f in IDENTS + ("url",):
        want = norm_ident(f, ref).lower()
        found = [c for c in cards.values() if c[f] and str(c[f]).lower() == want]
        if f == "isbn" and len(found) > 1:
            raise Refused(f"{f} {ref} is on {', '.join(sorted(c.key for c in found))}: name the card by its key")
        if found:
            return found[0]
    raise Refused(f"{ref} is neither a key nor an identifier of a card")


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --- reference entries of the configured documents ---------------------------------

# the date of an entry: a year (1990, 1990a, 1990/1991, 2005, March 3), or none yet (n.d., in press, forthcoming)
ENTRY_DATE = r"\((?:\d{4}[a-z]?(?:/\d{4})?(?:, [^()]{1,30}?)?|n\. ?d\.(?:-[a-z])?|in press|forthcoming)\)"
ENTRY_RE = re.compile(r"^(?:[-*+][ \t]+)?(?:\*\*?|__?)?((?:[a-z]+ |[a-z]{1,2}['’]){0,2}[A-ZÀ-Ž](?:[^()]|\((?!\d{4}|n\. ?d\.|in press|forthcoming)[^()]{1,20}\)){0,300}?)(" + ENTRY_DATE + ")")


def year_in(year, words):
    """Whether a year stands in the normalized words of an entry, a letter suffix (1990a) allowed."""
    return re.search(rf" {re.escape(str(year))}[a-z]? ", words) is not None


def cut_entry(line):
    """A reference entry without its list marker and without the annotation that follows the work's own data."""
    text = re.sub(r"^[-*+][ \t]+", "", line)
    m = re.search(ENTRY_DATE, text)
    k = re.search(r"\.\*? \((?!\d{4}\))|\.\*? — ", text[m.end():] if m else text)
    return (text[:(m.end() if m else 0) + k.start() + 1] if k else text).strip(), (text[(m.end() if m else 0) + k.end() - 1:].strip() if k else "")


def tex_bare(text, verb=False, comments=False):
    """A LaTeX text without what LaTeX reads as no command, every line kept at its number: comments, the bodies of verbatim, lstlisting,
    minted and comment environments and of `\\iffalse`, what follows `\\end{document}`, and the code of `\\verb` and `\\lstinline`.
    `verb` keeps that inline code, `comments` the comments."""
    def drop(m):
        for opening, body in (("env", "body"), ("off", "hidden"), ("end", "tail")):
            if m[opening]:
                return m[opening] + "\n" * m[body].count("\n")
        if m["inline"]:
            return m[0] if verb else m["inline"] + m["mark"]
        return m[0] if comments or not m[0].startswith("%") else ""
    return re.sub(r"(?P<env>\\begin\{(?P<name>verbatim\*?|Verbatim|lstlisting|minted|comment)\})(?P<body>[\s\S]*?)(?=\\end\{(?P=name)\}|\Z)"
                  r"|(?P<off>\\iffalse(?![a-zA-Z]))(?P<hidden>[\s\S]*?)(?=\\fi(?![a-zA-Z])|\Z)"
                  r"|(?P<end>\\end\{document\})(?P<tail>[\s\S]*)"
                  r"|(?P<inline>\\(?:verb\*?|lstinline(?:\[[^\]\n]*\])?|mintinline(?:\[[^\]\n]*\])?\{[^{}\n]*\})(?P<mark>[^\sa-zA-Z{*\[]))[^\n]*?(?P=mark)"
                  r"|\\(?:url|href|path|nolinkurl)\{[^{}\n]*\}|\\[\s\S]|%[^\n]*", drop, text)


# `\cite`, `\citet`, `\citep*`, `\autocite`, `\parencite`, `\nocite` and their like, `\…cites` with a key group after another
TEX_CITE = re.compile(r"\\[A-Za-z]*[Cc]ite(?:t|p|alt|alp|num|author|year|yearpar|title|url|date)?(?P<many>s)?\*?(?![A-Za-z])")
TEX_ARGS = re.compile(r"(?:\s*\[(?:\\[\s\S]|\{(?:[^{}]|\{[^{}]*\})*\}|[^\]{}\\])*\]|\s*\([^()]*\))*\s*\{([^{}]*)\}")  # its notes, then a group of keys
TEX_BIB = re.compile(r"\\(?:bibliography|addbibresource|addglobalbib|addsectionbib)(?:\s*\[[^\]]*\])?\s*\{([^{}]*)\}")
TEX_ITEM = re.compile(r"\\bibitem(?:\s*\[[^\]]*\])?\s*\{([^{}]*)\}")
ACCENTS = {'"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303", "=": "\u0304", ".": "\u0307", "c": "\u0327",
           "v": "\u030c", "u": "\u0306", "H": "\u030b", "k": "\u0328", "r": "\u030a", "d": "\u0323"}
LETTERS = {"ss": "ß", "o": "ø", "O": "Ø", "l": "ł", "L": "Ł", "ae": "æ", "AE": "Æ", "aa": "å", "AA": "Å", "i": "ı", "j": "ȷ",
           "oe": "œ", "OE": "Œ", "dh": "ð", "DH": "Ð", "th": "þ", "TH": "Þ", "dj": "đ", "DJ": "Đ", "ng": "ŋ", "NG": "Ŋ"}


def bib_text(v):
    """A BibTeX field as text: its accents as letters, its braces and commands dropped."""
    v = re.sub(r"\\([\"'`^~=.]|[cvuHkrd](?![a-zA-Z]))\s*\{?\\?([a-zA-Z])\}?", lambda m: unicodedata.normalize("NFC", m.group(2) + ACCENTS[m.group(1)]), v)
    v = re.sub(r"\\(ss|ae|AE|oe|OE|aa|AA|dh|DH|th|TH|dj|DJ|ng|NG|[oOlLij])(?![a-zA-Z])\s*(?:\{\})?", lambda m: LETTERS[m.group(1)], v)
    v = re.sub(r"\\[a-zA-Z]+\*?\s*", "", v.replace("\\&", "&").replace("\\-", "").replace("~", " "))
    return re.sub(r"\s+", " ", re.sub(r"[{}$\\]", "", v)).replace("---", "—").replace("--", "–").strip()


def bib_entries(text, strings=None):
    """The entries of a `.bib` file, {key: (line, type, {field: value as written})}, the first of a key repeated standing as BibTeX
    reads it.  `strings` holds the `@string` names, and is added to: BibTeX reads one list of files as one."""
    out, strings, i = {}, {} if strings is None else strings, 0
    while m := re.compile(r"@\s*([a-zA-Z]+)\s*([{(])").search(text, i):
        depth, k = 1, m.end()
        while k < len(text) and depth:
            depth += (text[k] == "{") - (text[k] == "}") if m.group(2) == "{" else (text[k] == "(") - (text[k] == ")")
            k += 1
        body, i, kind = text[m.end():k - 1], k, m.group(1).lower()
        if kind in ("comment", "preamble"):
            continue
        key, fields, at = "", {}, 0
        if kind != "string":
            key, _, body = body.partition(",")
        for f in re.finditer(r"([\w-]+)\s*=\s*", body):
            if f.start() < at:
                continue
            at, parts = f.end(), []
            while at < len(body):
                if body[at] == "{":
                    d, e = 1, at + 1
                    while e < len(body) and d:
                        d += (body[e] == "{") - (body[e] == "}"); e += 1
                    parts.append(body[at + 1:e - 1])
                elif body[at] == '"':
                    d, e = 0, at + 1
                    while e < len(body) and (body[e] != '"' or d):
                        d += (body[e] == "{") - (body[e] == "}"); e += 2 if body[e] == "\\" else 1
                    parts.append(body[at + 1:e]); e += 1
                else:
                    w = re.compile(r"[^\s,#]*").match(body, at)
                    parts.append(strings.get(w.group(0).lower(), w.group(0))); e = w.end()
                more = re.compile(r"\s*#\s*").match(body, e)
                at = more.end() if more else e
                if not more:
                    break
            fields[f.group(1).lower()] = "".join(parts)
        if kind == "string":
            strings.update(fields)
        elif key.strip():
            out.setdefault(key.strip(), (text.count("\n", 0, m.start()) + 1, kind, fields))
    return out


def bib_names(value):
    """The names of a `.bib` author field as a reference entry writes them, `Surname, Given`: split at each `and` outside braces, a
    name braced whole (a body's) kept as it stands."""
    parts, depth = [""], 0
    for tok in re.split(r"([{}]|\s+(?i:and)\s+)", value):
        depth += (tok == "{") - (tok == "}")
        if depth == 0 and re.fullmatch(r"\s+and\s+", tok, re.I):
            parts.append("")
        else:
            parts[-1] += tok
    out = []
    for part in (p.strip() for p in parts):
        inside, level = part.startswith("{") and part.endswith("}"), 0
        for c in part[:-1] if inside else "":
            level += (c == "{") - (c == "}")
            inside = inside and level > 0
        name = bib_text(part)
        if not name or name == "others":
            continue
        if not inside and "," not in name and " " in name:
            w = name.split()
            k = next((j for j, x in enumerate(w[1:-1], 1) if x.lower() in PARTICLES), len(w) - 1)
            name = f"{' '.join(w[k:])}, {' '.join(w[:k])}"
        out.append(name)
    return out


def bib_entry(fields):
    """A `.bib` entry written as a line of a References section is (authors, the year in parentheses, the title, where it appeared),
    with its authors, year and title."""
    plain = lambda name: bib_text(fields.get(name, ""))
    names = bib_names(fields.get("author") or fields.get("editor") or fields.get("organization") or "")
    y = re.search(r"\d{4}", plain("year") or plain("date"))
    ident = [f"arXiv:{plain('eprint')}"] if plain("eprint") and (plain("archiveprefix") or plain("eprinttype") or "arxiv").lower() == "arxiv" else []
    doi = re.sub(r"[{}\\]", "", fields.get("doi", "")).split("doi.org/")[-1].strip()
    ident += [f"doi:{doi}"] if doi else []
    where = next(filter(None, map(plain, ("journal", "journaltitle", "booktitle", "publisher", "howpublished"))), "")
    title = plain("title").rstrip(".")
    if plain("subtitle"):
        title += f": {plain('subtitle').rstrip('.')}"
    return (f"{', '.join(names)} ({y.group(0) if y else 'n.d.'}). {title}." + (f" {where.rstrip('.')}." if where else "")
            + "".join(f" {x}" for x in ident)), ", ".join(names), int(y.group(0)) if y else None, title


def tex_references(cfg, files=None):
    """What the configured LaTeX documents cite, or the ones among the files given: `entries`, the cited `.bib` entries as reference
    entries; `sites`, each citation as (file, line, the entry's place, the line); `lost`, the keys nothing holds, as (file, line, key,
    why); `items`, the keys only a `\\bibitem` holds, which is not read; `docs`, the files that cite.  The `.bib` files are the ones the
    documents name (`\\bibliography`, `\\addbibresource`), sought beside the naming file, beside the other documents and at the root; a
    key in two is read from the one the citing file names, else from the one named nearest to it."""
    docs = list(dict.fromkeys(f for f in (files if files is not None else (f for g in cfg.entry_docs for f in sorted(cfg.root.glob(g))))
                              if f.suffix == ".tex"))
    texts = {f: tex_bare(f.read_text(encoding="utf-8", errors="replace")) for f in docs}
    bibs, named, strings, absent = {}, {f: [] for f in docs}, {}, []
    for f, t in texts.items():
        for m in TEX_BIB.finditer(t):
            for name in filter(None, (x.strip() for x in m.group(1).split(","))):
                name = name if name.endswith(".bib") else name + ".bib"
                hit = next((d / name for d in dict.fromkeys([f.parent, *(x.parent for x in docs), *f.parents])
                            if d.is_relative_to(cfg.root) and (d / name).is_file()), None)
                if hit is None:
                    absent.append(name)
                    continue
                if hit not in bibs:
                    bibs[hit] = bib_entries(hit.read_text(encoding="utf-8", errors="replace"), strings)
                named[f].append(hit)
    items = {k.strip() for t in texts.values() for k in TEX_ITEM.findall(t)}
    none = ("no .bib file the documents name holds this key" + (f" ({', '.join(dict.fromkeys(absent))}, which they name, is not found)" if absent else "")
            if bibs or absent else "the documents name no .bib file (\\bibliography or \\addbibresource, in a file the globs take)")
    out, sites, lost, local, citing = {}, {}, [], [], set()
    for f, t in texts.items():
        near = sorted(docs, key=lambda g: -len(os.path.commonprefix([g.parent.parts, f.parent.parts])))
        order = list(dict.fromkeys(named[f] + [b for g in near for b in named[g]]))
        lines = t.split("\n")
        for m in TEX_CITE.finditer(t):
            n, at, groups = t.count("\n", 0, m.start()) + 1, m.end(), []
            while (g := TEX_ARGS.match(t, at)) and (m["many"] or not groups):
                groups.append(g.group(1))
                at = g.end()
            for key in (x.strip() for g in groups for x in g.split(",")):
                if not key or "#" in key or "\\" in key:  # a macro's parameter, or a macro, which is not expanded
                    continue
                citing.add(rel(cfg, f))
                for k in ([key] if key != "*" else [k for b in order for k in bibs[b]]):
                    b = next((b for b in order if k in bibs[b]), None)
                    if b is None:
                        (local if k in items else lost).append((rel(cfg, f), n, k) if k in items else (rel(cfg, f), n, k, none))
                        continue
                    line, _, fields = bibs[b][k]
                    parent = bibs[b].get(fields.get("crossref", "").strip())
                    if parent:  # what the entry does not say it takes from the one it cross-references, as BibTeX does
                        fields = {"booktitle": parent[2].get("title", ""), **{x: v for x, v in parent[2].items() if x not in ("title", "subtitle")}, **fields}
                    entry, authors, year, title = bib_entry(fields)
                    out.setdefault((b, k), {"doc": rel(cfg, b), "line": line, "entry": entry, "annotation": "", "authors": authors,
                                            "year": year, "title": title, "raw": entry, "tex": True})
                    sites[(rel(cfg, f), n, (rel(cfg, b), line))] = lines[n - 1].strip()
    return {"entries": list(out.values()), "sites": [(*k, v) for k, v in sites.items()], "lost": lost, "items": local, "docs": citing}


def reference_lines(cfg, files=None):
    """(file, line number, line) for every line under the bound heading of the configured documents, or of
    the files given, up to the next heading of its level or a rule."""
    for f in files if files is not None else (f for pattern in cfg.entry_docs for f in sorted(cfg.root.glob(pattern))):
        if f.suffix == ".tex":
            continue
        on = False
        for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
            if re.match(r"^#{1,2} ", line) or re.match(r"^---\s*$", line):
                on = bool(re.match(r"^## %s\s*$" % re.escape(cfg.entry_heading), line))
            elif on:
                yield f, n, line


# the lowercase words a run of author names carries: particles, conjunctions, an editor's mark, and the
# small words of a body's name (Bureau of Labor Statistics, Institut für …)
NAME_WORDS = {"and", "with", "et", "al", "ed", "eds", "van", "von", "der", "den", "de", "del", "della", "di", "da",
              "du", "dos", "das", "la", "le", "ten", "ter", "zu", "y", "bin", "ibn", "of", "the", "for", "on", "in",
              "at", "und", "für", "des"}
# the particles a surname opens with (van der Waals), kept with it
PARTICLES = {"van", "von", "de", "der", "den", "del", "della", "di", "da", "la", "le", "ten", "ter", "dos", "du"}


def names_only(text):
    """Whether text reads as a run of names: at most two lowercase words (The mathlib Community) beside the
    particles and small words above, where a sentence of prose has more; a word with a capital (d'Alembert,
    McKay) is a name."""
    return len([w for w in re.findall(r"[^\W\d_][\w'’-]*", text)
                if w[0].islower() and not any(c.isupper() for c in w) and w not in NAME_WORDS]) <= 2


def entry_shaped(line):
    """Whether a line reads as a reference entry: a list item, a line opening with a surname and an initial,
    or a year in parentheses with only names before it.  A paragraph of prose that mentions a year late is not."""
    if re.match(r"^\s*(?:[-*+]|\d+[.)]|\[\d+\])\s", line) or re.match(r"^\W*(?:[a-z]+ |[a-z]{1,2}['’]){0,2}[A-ZÀ-Ž][^\s,()]*,\s+[A-ZÀ-Ž]\.", line):
        return True
    m = re.search(r"\(\d{4}|\(n\. ?d\.\)", line)
    return bool(m) and names_only(line[:m.start()])


def unread_lines(cfg, files=None):
    """The lines under the bound heading written like an entry that are not read as one, so a document's
    reference the check cannot see is named, not skipped."""
    return [(rel(cfg, f), n, line) for f, n, line in reference_lines(cfg, files) if not entry_match(line) and entry_shaped(line)]


def entry_match(line):
    """The match of a reference entry: authors, then the date in parentheses — and only names before it, so a
    sentence of prose that reaches a year in parentheses is not read as an entry."""
    m = ENTRY_RE.match(line)
    return m if m and names_only(m.group(1)) else None


def reference_entries(cfg, files=None):
    """Every reference entry of the configured documents, or of the files given: a line under the bound
    heading, up to the next heading of its level or a rule, that opens with its authors and a year in parentheses."""
    out = []
    for f, n, line in reference_lines(cfg, files):
        m = entry_match(line)
        if m:
            entry, note = cut_entry(line)
            out.append({"doc": rel(cfg, f), "line": n, "entry": entry, "annotation": note,
                        "authors": m.group(1).strip(" *_"), "year": int(m.group(2)[1:5]) if m.group(2)[1:5].isdigit() else None,
                        "raw": line})
    return out + tex_references(cfg, files)["entries"]


# --- citing sites, computed and never stored -------------------------------------

def citing_sites(cfg, cards):
    """key -> [(file, line number, line)] over the configured paths; a card's own file never cites itself."""
    out, at = defaultdict(list), {}
    for e in tied_entries(cfg, cards):
        if len(e["keys"]) == 1:
            out[e["keys"][0]].append((e["doc"], e["line"], e["entry"]))
            at[(e["doc"], e["line"])] = e["keys"][0]
    for doc, n, place, line in tex_references(cfg)["sites"]:
        if place in at:
            out[at[place]].append((doc, n, line))
    for f in cfg.scan_files():
        own = f.stem if f.parent.resolve() == cfg.cards.resolve() else None
        try:
            lines = f.read_text(encoding="utf-8").split("\n")
        except (OSError, UnicodeDecodeError):
            continue
        for n, line in enumerate(lines, 1):
            for k in set(cfg.cite_re.findall(line)):
                if k != own:
                    out[k].append((rel(cfg, f), n, line.strip()))
    return out


def related_cards(cfg, cards, c):
    """Other cards ranked by an explicit link, known-through, tags in common and files citing both; each with its reasons."""
    sites = citing_sites(cfg, cards)
    files = {k: {s[0] for s in v} for k, v in sites.items()}
    mine, tags = files.get(c.key, set()), set(c["tags"] or [])
    rows = []
    for o in cards.values():
        if o.key == c.key:
            continue
        why, score = [], 0
        if o.key in (c["related"] or []):
            why.append("linked")
            score += 100
        if c["via"] == o.key or o["via"] == c.key:
            why.append("known through")
            score += 50
        common = sorted(tags & set(o["tags"] or []))
        if common:
            why.append("tags: " + ", ".join(common))
            score += 10 * len(common)
        both = sorted(mine & files.get(o.key, set()))
        if both:
            why.append("cited together in: " + ", ".join(both))
            score += 5 * len(both)
        if score:
            rows.append((score, o, why))
    rows.sort(key=lambda x: (-x[0], x[1].key))
    return rows


# --- find: ranked full-text search over the cards ---------------------------------

SEARCHED = ("key", "title", "authors", "venue", "ids", "tags", "notes", "extracts")
WEIGHTS = (6, 8, 4, 2, 4, 4, 1, 1)


def field_texts(c):
    sec = sections(c.body)
    return (c.key, str(c["title"] or ""), "; ".join(map(str, c["authors"] or [])), str(c["venue"] or ""),
            " ".join(str(c[f]) for f in IDENTS + ("url",) if c[f]), " ".join(map(str, c["tags"] or [])),
            sec.get("Notes", ""), sec.get("Extracts", ""))


def connect_index(cfg):
    """The derived index in the store, or one in memory where the store cannot be written."""
    con = None
    if cfg.store:
        try:
            cfg.store.mkdir(parents=True, exist_ok=True)
            con = sqlite3.connect(cfg.store / "index.sqlite")
            con.execute("create table if not exists meta (k text primary key, v text)")
        except (OSError, sqlite3.Error):
            con = None
    if con is None:
        con = sqlite3.connect(":memory:")
        con.execute("create table meta (k text primary key, v text)")
    return con


def open_index(cfg, cards):
    """The full-text index over the cards, rebuilt when any card changed; None where SQLite has no FTS5."""
    sig = hashlib.sha256(json.dumps([INDEX_VERSION] + sorted(
        (k, c.path.stat().st_mtime_ns, c.path.stat().st_size) for k, c in cards.items())).encode()).hexdigest()
    con = connect_index(cfg)
    row = con.execute("select v from meta where k = 'sig'").fetchone()
    if row and row[0] == sig:
        return con
    try:
        con.execute("drop table if exists cards")
        con.execute("create virtual table cards using fts5(%s, tokenize = 'porter unicode61 remove_diacritics 2')"
                    % ", ".join(SEARCHED))
    except sqlite3.OperationalError:
        con.close()
        return None
    con.executemany("insert into cards values (?, ?, ?, ?, ?, ?, ?, ?)", [field_texts(c) for c in cards.values()])
    con.execute("insert or replace into meta values ('sig', ?)", (sig,))
    con.commit()
    return con


def rank_fts(con, terms):
    cols = ", ".join(f"highlight(cards, {i}, char(1), char(2))" for i in range(len(SEARCHED)))
    q = " OR ".join(f'"{t}"' for t in terms)
    rows = con.execute(f"select key, {cols} from cards where cards match ? order by bm25(cards, %s)"
                       % ", ".join(map(str, WEIGHTS)), (q,)).fetchall()
    return [(r[0], [SEARCHED[i] for i in range(len(SEARCHED)) if "\x01" in r[i + 1]]) for r in rows]


def rank_words(cards, terms):
    want, rows = [fold(t) for t in terms], []
    for c in cards.values():
        score, matched = 0, []
        for name, text, w in zip(SEARCHED, field_texts(c), WEIGHTS):
            toks = set(re.findall(r"\w+", fold(text)))
            n = sum(1 for t in want if t in toks)
            if n:
                score += w * n
                matched.append(name)
        if score:
            rows.append((score, c.key, matched))
    rows.sort(key=lambda x: (-x[0], x[1]))
    return [(k, m) for _, k, m in rows]


def find(cfg, cards, a):
    terms = [t for w in a.words for t in re.findall(r"\w+", w)]
    if terms:
        con = open_index(cfg, cards)
        if con is not None:
            rankers, hits = ["fts5 (stemmed, diacritics folded)"], rank_fts(con, terms)
            con.close()
        else:
            rankers, hits = ["words (this SQLite has no FTS5: whole words, diacritics folded, no stemming)"], rank_words(cards, terms)
    else:
        rankers, hits = ["none (no words: the cards by key)"], [(k, []) for k in sorted(cards)]
    state = a.state or "registered"
    want_id = a.id.lower() if a.id else None
    out = []
    for k, matched in hits:
        c = cards.get(k)
        if c is None or (state != "any" and c["state"] != state):
            continue
        if a.grade and c.grade != a.grade or a.kind and c["kind"] != a.kind or a.tag and a.tag not in (c["tags"] or []):
            continue
        if want_id and not any(c[f] and str(c[f]).lower() == norm_ident(f, want_id).lower() for f in IDENTS + ("url",)):
            continue
        out.append((c, matched))
    return rankers, out


# --- the generated index ----------------------------------------------------------

def render_index(cfg, cards):
    out = ["# Reference library", "",
           "*Generated by `library index`; never hand-edited; `library check` fails when it is stale.",
           "One line per card: the key, the label, how the work was read, its kind and its tags.",
           "Search with `library find`; past a few hundred cards this file is searched and not read.*", ""]
    reg = [c for _, c in sorted(cards.items()) if c["state"] != "excluded"]
    exc = [c for _, c in sorted(cards.items()) if c["state"] == "excluded"]
    out += ["## Registered", ""]
    out += [f"- `{c.key}` — {label(c.fm)} [{'; '.join(x for x in (str(c.grade), str(c['kind']), ', '.join(map(str, c['tags'] or []))) if x)}]"
            for c in reg] or ["none"]
    out += ["", "## Excluded", ""]
    out += [f"- `{c.key}` — {label(c.fm)} [{(c['excluded'] or {}).get('reason') if isinstance(c['excluded'], dict) else None}]"
            for c in exc] or ["none"]
    return "\n".join(out) + "\n"


# --- the check --------------------------------------------------------------------

def validate(cfg, cards, broken, today):
    problems = list(broken)
    grades, copies, origins = Counter(), Counter(), Counter()
    idents, stamps, by_hand, anchors = defaultdict(list), [], [], Counter()
    cfg.rederived = set()

    def bad(code, c, msg):
        problems.append({"code": code, "key": c.key if c else None, "path": rel(cfg, c.path) if c else None, "msg": msg})

    for c in cards.values():
        key = c["key"]
        if not KEY_RE.match(c.key):
            bad("L1", c, f"file name {c.path.name!r} is not lowercase letters, digits and hyphens")
        if key != c.key:
            bad("L1", c, f"key {key!r} is not the file's name")
        for k in FIELDS:
            if k not in c.fm:
                bad("L2", c, f"missing field {k}")
        for k in c.fm:
            if k not in FIELDS + OPTIONAL:
                bad("L2", c, f"unknown field {k}")
        for k in LISTS:
            if k in c.fm and not isinstance(c[k], list):
                bad("L2", c, f"{k} is not a list")
            elif k in c.fm and not all(isinstance(x, str) for x in c[k]):
                bad("L2", c, f"{k} holds an item that is not a string (quote it)")
        for k, subs in MAPS.items():
            v = c[k]
            if v is None and k in ("excluded", "copy", "verified"):
                continue
            if k in c.fm and (not isinstance(v, dict) or set(v) - set(subs)):
                bad("L2", c, f"{k} is not a block of {', '.join(subs)}")
        if c["kind"] not in cfg.kinds:
            bad("L2", c, f"kind {c['kind']!r} not in {cfg.kinds}")
        if not c["title"]:
            bad("L2", c, "a card needs a title")
        if c["year"] is not None and not isinstance(c["year"], int):
            bad("L2", c, f"year {c['year']!r} is not a number")
        if c["seeded"] not in (True, False):
            bad("L2", c, "seeded is true or false")
        for f in IDENTS:
            if c[f]:
                idents[(f, str(c[f]).lower())].append(c.key)
        md = c["metadata"] if isinstance(c["metadata"], dict) else {}
        if not md.get("from") or not md.get("on"):
            bad("L2", c, "metadata says where the fields came from and when (metadata.from, metadata.on)")
        origins["hand" if md.get("from") == "hand" else "resolver"] += 1
        if isinstance(c["verified"], dict):
            if not c["verified"].get("on") or not c["verified"].get("by"):
                bad("L2", c, "a verify stamp carries its date and the resolver that answered (verified.on, verified.by)")
            else:
                stamps.append(str(c["verified"]["on"]))
        r = c["read"] if isinstance(c["read"], dict) else {}
        g = r.get("grade")
        grades[(c["state"], g)] += 1
        if g not in GRADES:
            bad("L4", c, f"read grade {g!r} not in {GRADES}")
        elif g == "ungraded" and c["seeded"] is not True:
            bad("L4", c, "only a seeded card may be ungraded")
        elif g == "parts" and not r.get("what"):
            bad("L4", c, "a work read in parts says which parts (read.what)")
        elif g in ("skimmed", "parts", "full") and not r.get("on") and c["seeded"] is not True:
            bad("L4", c, "a read carries the date it was made (read.on); only a seeded card's read may be undated")
        if c["via"] is not None and (not isinstance(c["via"], str) or c["via"] == c.key or c["via"] not in cards):
            bad("L5", c, f"via names {c['via']!r}, which is not another card")
        for o in c["related"] if isinstance(c["related"], list) else []:
            if o == c.key or o not in cards:
                bad("L5", c, f"related names {o!r}, which is not another card")
            elif c.key not in (cards[o]["related"] or []):
                bad("L5", c, f"related to {o}, which does not name it back")
        for k in sorted(set(cfg.cite_re.findall(c.body))):
            if k not in cards:
                bad("L5", c, f"the body cites {cfg.cite_prefix}{k}, which is not a card")
        exs, wrong = parse_extracts(sections(c.body).get("Extracts", ""))
        for msg in wrong:
            bad("L16", c, msg)
        held = {}
        for e in exs:
            if not ISO.match(e["checked"]) or e["checked"] > today:
                bad("L16", c, f"extract {e['id']}: checked {e['checked']!r} is not a date, or is in the future")
            how, said = anchor(cfg, c, e, held)
            anchors[how if how != "unanchored" else "unanchored: " + said.split(":")[0]] += 1
            if how == "fail":
                bad("L15", c, f"extract {e['id']}: {said}")
        if exs and c.grade == "unread" and not c["via"]:
            bad("L16", c, "the card is graded unread and carries an extract: read the work, or name the card it is known through (via)")
        for k, i in sorted(set(cfg.cite_ex_re.findall(c.body))):
            if k in cards and i not in {e["id"] for e in parse_extracts(sections(cards[k].body).get("Extracts", ""))[0]}:
                bad("L5", c, f"the body cites {cfg.cite_prefix}{k}#{i}, and {k} has no extract {i}")
        cp = c["copy"]
        if isinstance(cp, dict):
            if not cp.get("path") or not cp.get("sha256"):
                bad("L6", c, "copy needs a path and a sha256")
            elif not cfg.store:
                bad("L6", c, "a copy is recorded and the project names no store")
            else:
                f = (cfg.root / str(cp["path"])).resolve()
                home = cfg.kept if cfg.kept and not cp.get("from") else cfg.store
                home_name = cfg.kept_name if home is cfg.kept else cfg.store_name
                if home.resolve() not in f.parents:
                    bad("L6", c, f"copy {cp['path']} is outside {home_name}"
                        + (" (a copy with no address is kept there, tracked)" if home is cfg.kept else " (a copy with an address is kept in the store)"))
                elif not f.is_file():
                    copies["absent"] += 1
                elif file_sha256(f) != cp["sha256"]:
                    bad("L6", c, f"copy {cp['path']} does not match its recorded hash")
                else:
                    copies["present"] += 1
                    try:
                        read_units(cfg, c)  # the text follows the bound command: a stale one is derived again here, once
                    except Refused:
                        pass  # the anchor check says the text could not be read, where an extract needs it
                if not cp.get("from"):
                    by_hand.append(c.key)
                if cp.get("text") == "none":
                    copies["no_text"] += 1
        ex = c["excluded"]
        if c["state"] not in STATES:
            bad("L7", c, f"state {c['state']!r} not in {STATES}")
        elif c["state"] == "excluded" and not (isinstance(ex, dict) and ex.get("reason") and ex.get("on")):
            bad("L7", c, "an excluded card carries its reason and its date")
        elif c["state"] == "registered" and ex is not None:
            bad("L7", c, "a registered card carries no exclusion")
        dates = [("created", c["created"]), ("read.on", r.get("on"))]
        dates += [(f"{k}.{s}", c[k].get(s)) for k, s in (("metadata", "on"), ("verified", "on"), ("excluded", "on"), ("copy", "fetched"))
                  if isinstance(c[k], dict)]
        for name, v in dates:
            if v is not None and not ISO.match(str(v)):
                bad("L8", c, f"{name} is not an ISO date")
            elif v is not None and str(v) > today:
                bad("L8", c, f"{name} is in the future")
        if not c["created"]:
            bad("L8", c, "a card carries the date it was created")
        if c.body and cfg.reflow(c.body) != c.body:
            bad("L9", c, "body is not one sentence per line (reflow changes it)")
        heads = re.findall(r"^(#+) (.+?)\s*$", c.body, re.M)
        if [h for lvl, h in heads if lvl == "##"] != list(SECTIONS) or any(lvl in ("#",) for lvl, _ in heads) \
                or sections(c.body).get("", "").strip():
            bad("L10", c, "the body is `## Notes` then `## Extracts`, with nothing before them and no other heading at that level")
    for (f, v), ks in idents.items():
        ks = [k for k in ks if any(o != k and one_work(f, cards[k].fm, cards[o].fm) for o in ks)]
        if len(ks) > 1:
            problems.append({"code": "L3", "key": None, "path": None, "msg": f"{f} {v} on {', '.join(ks)}"})
    files = defaultdict(list)
    for c in cards.values():
        if c["file"]:
            files[Path(rel(cfg, cfg.root / str(c["file"]))).as_posix()].append(c.key)
            if not (cfg.root / str(c["file"])).is_file():
                bad("L17", c, f"the card names the file {c['file']}, which is not in the tree")
            if c["kind"] not in cfg.internal_kinds:
                bad("L17", c, f"a card naming a file of the project is of an internal kind, one of {cfg.internal_kinds}")
            if c["copy"] is not None:
                bad("L17", c, "an internal document's tracked file is its copy: it records no other")
        elif c["kind"] in cfg.internal_kinds:
            bad("L17", c, f"a card of kind {c['kind']} names the project's file it stands for (file)")
    for f, ks in files.items():
        if len(ks) > 1:
            problems.append({"code": "L17", "key": None, "path": f, "msg": f"the file has {len(ks)} cards: {', '.join(ks)}"})
    uncarded = []
    for d in cfg.internal_dirs:
        for f in sorted((cfg.root / d).rglob("*")) if (cfg.root / d).is_dir() else []:
            if f.is_file() and not any(part.startswith(".") for part in f.relative_to(cfg.root / d).parts) and Path(rel(cfg, f)).as_posix() not in files:
                uncarded.append(rel(cfg, f))
                problems.append({"code": "L17", "key": None, "path": rel(cfg, f),
                                 "msg": "a document of the project with no card: register it with its kind and --file"})
    tied, tied_grades = set(), Counter()
    ents = tied_entries(cfg, cards)
    for e in ents:
        where = f"{e['doc']}:{e['line']}"
        if not e["keys"]:
            inside = ties(cards, e, internal=True)
            near = None if inside else nearest_miss(cards, e)
            problems.append({"code": "L12", "key": None, "path": where,
                             "msg": (f"this reference entry names an internal document ({', '.join(inside)}), which a bound document does not cite: "
                                     if inside else "no card agrees with this reference entry on title, first author and year"
                                     + (f" — {near}" if near else "") + ": ") + e["entry"][:110]})
        elif len(e["keys"]) > 1:
            problems.append({"code": "L12", "key": None, "path": where,
                             "msg": f"this reference entry agrees with {len(e['keys'])} cards ({', '.join(e['keys'])}): {e['entry'][:90]}"})
        else:
            tied.add(e["keys"][0])
    for doc, n, line in unread_lines(cfg):
        problems.append({"code": "L12", "key": None, "path": f"{doc}:{n}",
                         "msg": "this line under the references heading is not read as an entry (authors, then the year in "
                                "parentheses, one entry per line): " + line.strip()[:90]})
    latex = tex_references(cfg)
    for doc, n, k, why in latex["lost"]:
        problems.append({"code": "L12", "key": None, "path": f"{doc}:{n}", "msg": f"\\cite{{{k}}}: {why}"})
    for k in sorted(tied):
        tied_grades[str(cards[k].grade)] += 1
        if cards[k].grade == "unread" and not cards[k]["via"]:
            bad("L13", cards[k], "a work a document cites is graded unread and is known through no other card (read it, or name `via`)")
    if not cfg.index.is_file():
        problems.append({"code": "L11", "key": None, "path": rel(cfg, cfg.index), "msg": "index missing — run `library index`"})
    elif cfg.index.read_text(encoding="utf-8") != render_index(cfg, cards):
        problems.append({"code": "L11", "key": None, "path": rel(cfg, cfg.index),
                         "msg": f"{rel(cfg, cfg.index)} is stale — run `library index`"})
    try:
        watches, cands = load_watch(cfg)
    except Refused as e:
        watches, cands = [], []
        problems.append({"code": "L14", "key": None, "path": rel(cfg, cfg.watch_file), "msg": str(e)})
    names = Counter(w.get("name") for w in watches)
    for w in watches:
        where = {"code": "L14", "key": None, "path": rel(cfg, cfg.watch_file)}
        if not w.get("name") or not KEY_RE.match(str(w["name"])) or names[w["name"]] > 1:
            problems.append(dict(where, msg=f"watch name {w.get('name')!r} is missing, repeated, or not lowercase letters, digits and hyphens"))
        if w.get("kind") not in WATCH_KINDS or set(w) - set(WATCH_FIELDS):
            problems.append(dict(where, msg=f"watch {w.get('name')}: kind {w.get('kind')!r} not in {WATCH_KINDS}, or a field that is not a watch's"))
        elif w["kind"] in ("citing", "related") and w.get("card") not in cards:
            problems.append(dict(where, msg=f"watch {w.get('name')} names the card {w.get('card')!r}, which is not a card"))
        elif w["kind"] in ("arxiv", "github") and not w.get("query"):
            problems.append(dict(where, msg=f"watch {w.get('name')} has no query"))
        if not ISO.match(str(w.get("since") or "")) or str(w["since"]) > today:
            problems.append(dict(where, msg=f"watch {w.get('name')}: since {w.get('since')!r} is not a date, or is in the future"))
    for c in cands:
        where = {"code": "L14", "key": None, "path": rel(cfg, cfg.cand_file)}
        if not c.get("ids") or c.get("state") not in CAND_STATES or set(c) - set(CAND_FIELDS):
            problems.append(dict(where, msg=f"candidate {c.get('ids')}: no identifier, a state not in {CAND_STATES}, or a field that is not a candidate's"))
        elif c["state"] == "excluded" and not c.get("reason"):
            problems.append(dict(where, msg=f"candidate {c['ids'][0]} is set aside and gives no reason"))
    coverage = {"cards": len(cards),
                "watches": len(watches), "watch_seen": sum(len(w.get("seen") or []) for w in watches),
                "watch_never_run": sum("seen" not in w for w in watches),
                "candidates": sum(c.get("state") == "proposed" for c in cands),
                "candidates_excluded": sum(c.get("state") == "excluded" for c in cands),
                "registered": {g: grades[("registered", g)] for g in GRADES if grades[("registered", g)]},
                "excluded": sum(n for (s, _), n in grades.items() if s == "excluded"),
                "copies_present": copies["present"], "copies_absent": copies["absent"],
                "copies_no_text": copies["no_text"], "copies_by_hand": sorted(by_hand), "text_rederived": len(cfg.rederived),
                "internal": len(files), "internal_dirs": list(cfg.internal_dirs),
                "extracts": sum(anchors.values()), "extracts_anchored": anchors["anchored"],
                "extracts_unanchored": {k[len("unanchored: "):]: n for k, n in sorted(anchors.items()) if k.startswith("unanchored: ")},
                "store": cfg.store_name, "kept": cfg.kept_name, "reflow": cfg.reflow_source, "scan": list(cfg.scan),
                "from_resolver": origins["resolver"], "from_hand": origins["hand"],
                "verified": len(stamps), "verified_oldest": min(stamps) if stamps else None,
                "entries": len(ents), "entry_docs": len({e["doc"] for e in ents if not e.get("tex")} | latex["docs"]), "entry_globs": list(cfg.entry_docs),
                "bibitems": len({k for _, _, k in latex["items"]}),
                "tied_cards": len(tied), "tied_grades": {g: tied_grades[g] for g in GRADES if tied_grades[g]},
                "untied_cards": sum(1 for k, c in cards.items() if c["state"] == "registered" and k not in tied)}
    return problems, coverage


# --- writers ----------------------------------------------------------------------

def cmd_register(cfg, cards, a, today):
    if a.kind not in cfg.kinds:
        raise Refused(f"kind {a.kind!r} not in {cfg.kinds}")
    grade = a.read or ("ungraded" if a.seed else "unread")
    if grade not in GRADES:
        raise Refused(f"read grade {grade!r} not in {GRADES}")
    if grade == "ungraded" and not a.seed:
        raise Refused("a new card is graded; `ungraded` is for a seeded card (--seed)")
    if grade == "parts" and not a.read_what:
        raise Refused("a work read in parts says which parts (--read-what)")
    if a.read_on and (not ISO.match(a.read_on) or a.read_on > today):
        raise Refused(f"--read-on {a.read_on!r} is not a date, or is in the future")
    try:
        year = int(a.year) if a.year else None
    except ValueError:
        raise Refused(f"year {a.year!r} is not a number")
    authors = [x.strip() for x in a.author or []]
    if a.file:
        if not (cfg.root / a.file).is_file():
            raise Refused(f"--file {a.file}: no such file in the tree")
        a.file = Path(rel(cfg, cfg.root / a.file)).as_posix()
        if a.kind not in cfg.internal_kinds:
            raise Refused(f"a card naming a file of the project is of an internal kind, one of {cfg.internal_kinds}")
        if any(c["file"] and Path(rel(cfg, cfg.root / str(c["file"]))).as_posix() == a.file for c in cards.values()):
            raise Refused(f"{a.file} has a card already")
    elif a.kind in cfg.internal_kinds:
        raise Refused(f"a card of kind {a.kind} names the project's file it stands for (--file)")
    key = a.key or make_key(cards, authors, year, a.title, a.file)
    if not KEY_RE.match(key):
        raise Refused(f"key {key!r} is not lowercase letters, digits and hyphens")
    if key in cards or (cfg.cards / f"{key}.md").exists():
        raise Refused(f"key {key} is taken")
    ids = {f: norm_ident(f, getattr(a, f)) if getattr(a, f) else None for f in IDENTS}
    for c in cards.values():
        for f, v in ids.items():
            if v and c[f] and str(c[f]).lower() == v.lower() and one_work(f, {"kind": a.kind, **ids}, c.fm):
                raise Refused(f"{f} {v} is already {c.key}")
    if a.via and (a.via not in cards):
        raise Refused(f"--via names {a.via}, which is not a card")
    read = grade in ("skimmed", "parts", "full")
    fm = {"key": key, "state": "registered", "excluded": None, "kind": a.kind, "title": a.title,
          "authors": authors, "year": year, "venue": a.venue, **ids, "url": a.url,
          "metadata": {"from": "hand", "on": today, "typed": None}, "verified": None,
          "read": {"grade": grade, "on": (a.read_on or today) if read else None, "what": a.read_what},
          "via": a.via, "copy": None, "related": [], "tags": a.tag or [], "seeded": bool(a.seed), "created": today}
    if a.file:
        fm["file"] = a.file
    notes = "\n\n".join(([read_file(a.notes).strip()] if a.notes else []) + list(a.note or []))
    card = Card(cfg.cards / f"{key}.md", fm, body_of(notes))
    write_card(cfg, card)
    return [card], []


def read_file(path):
    if _BATCH[0] and path in _BATCH[0]["texts"]:  # in a batch, the text the row gives
        return _BATCH[0]["texts"][path]
    p = Path(path)
    if not p.is_file():
        raise Refused(f"file not found: {path}")
    return p.read_text(encoding="utf-8")


def cmd_read(cfg, cards, a, today):
    c = by_ref(cards, a.ref)
    if a.grade not in GRADES or a.grade == "ungraded":
        raise Refused(f"read grade {a.grade!r} not in {GRADES[1:]}")
    old = c["read"] if isinstance(c["read"], dict) else {}
    what = a.what or (old.get("what") if a.grade == "parts" else None)
    if a.grade == "parts" and not what:
        raise Refused("a work read in parts says which parts (--what)")
    if a.undated and c["seeded"] is not True:
        raise Refused("only a seeded card's read may be undated: a read made now carries its date")
    if a.on and (not ISO.match(a.on) or a.on > today):
        raise Refused(f"--on {a.on!r} is not a date, or is in the future")
    c.fm["read"] = {"grade": a.grade, "on": None if a.grade == "unread" or a.undated else (a.on or today), "what": what}
    if a.via:
        via = by_ref(cards, a.via)
        if via.key == c.key:
            raise Refused("a work is not known through itself")
        c.fm["via"] = via.key
    if a.note:
        add_note(c, today, a.note)
    write_card(cfg, c)
    return [], [c]


def cmd_note(cfg, cards, a, today):
    """A dated note and tags added to a card: the body's own writer, so that a load never edits a card
    as text.  A note is ours and is dated."""
    c = by_ref(cards, a.ref)
    note = "\n\n".join(([read_file(a.notes).strip()] if a.notes else []) + [x.strip() for x in a.note or []])
    tags = [t for t in a.tag or [] if t not in (c["tags"] or [])]
    if not (note or tags):
        raise Refused("nothing to add: give a note (--note, --notes FILE) or a new tag (--tag); an extract is written by `library extract`")
    if note:
        add_note(c, today, note)
    if tags:
        c.fm["tags"] = list(c["tags"] or []) + tags
    write_card(cfg, c)
    return [], [c]


def cmd_relate(cfg, cards, a, today):
    x, y = by_ref(cards, a.a), by_ref(cards, a.b)
    if x.key == y.key:
        raise Refused("a card is not related to itself")
    for m, o in ((x, y), (y, x)):
        others = [k for k in (m["related"] or []) if k != o.key]
        m.fm["related"] = others if a.drop else sorted(others + [o.key])
        write_card(cfg, m)
    return [], [x, y]


def cmd_exclude(cfg, cards, a, today):
    c = by_ref(cards, a.ref)
    if a.undo:
        if c["state"] != "excluded":
            raise Refused(f"{c.key} is not excluded")
        c.fm.update({"state": "registered", "excluded": None})
    else:
        if not a.reason:
            raise Refused("an exclusion says why (--reason)")
        c.fm.update({"state": "excluded", "excluded": {"on": today, "reason": a.reason}})
    write_card(cfg, c)
    return [], [c]


# --- kept copies: a file in the store, its text by page, the search of that text -----

TEXT_FLOOR = 20  # the characters a page must average for a copy to count as having text
PDF_MAGIC, GZ_MAGIC = b"%PDF", b"\x1f\x8b"


def copy_file(cfg, c):
    """Where a card's text is read from: an internal document's own tracked file, else the kept copy."""
    if c["file"]:
        return cfg.root / str(c["file"])
    cp = c["copy"]
    return (cfg.root / str(cp["path"])) if isinstance(cp, dict) and cp.get("path") else None


def markdown_units(text):
    """A Markdown document as units: cut at its headings of the first two levels, each labelled by its heading."""
    units, label, cur, fence = [], "front matter", [], False
    for line in text.split("\n"):
        if line.startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"^#{1,2}\s+(.+?)\s*#*\s*$", line)
        if m:
            if "".join(cur).strip():
                units.append((label, "\n".join(cur)))
            label, cur = re.sub(r"[*_`\\]", "", m.group(1)).strip()[:80], [line]
        else:
            cur.append(line)
    if "".join(cur).strip():
        units.append((label, "\n".join(cur)))
    return units


def form_of(data, name=""):
    """What a file is, by its first bytes and then its name: `pdf`, `source` (a TeX file or an archive
    of them, as arXiv serves a work's source), `page` (an HTML page, never a copy), else `text`."""
    if data[:4] == PDF_MAGIC or PDF_MAGIC in data[:1024]:
        return "pdf"
    if data[:2] == GZ_MAGIC or data[257:262] == b"ustar" or name.lower().endswith((".tex", ".tar", ".tgz")):
        return "source"
    if data.lstrip()[:15].lower().startswith((b"<!doctype", b"<html")):
        return "page"
    return "text"


def suffix_for(data, name):
    form = form_of(data, name)
    if form == "pdf":
        return ".pdf"
    if data[:2] == GZ_MAGIC:
        return ".gz"
    return "".join(Path(name).suffixes[-1:]) or (".tex" if form == "source" else ".txt")


def tex_files(data):
    """The TeX files of a source copy: a tar of them or one file, gzip'd or plain."""
    if data[:2] == GZ_MAGIC:
        try:
            gz = zlib.decompressobj(16 + zlib.MAX_WBITS)
            data = gz.decompress(data, MAX_BYTES)
        except zlib.error:
            return {}
        if gz.unconsumed_tail:  # it unpacks past the cap a download has: not a source anyone posted
            return {}
    if data[:4] == PDF_MAGIC:
        return {}
    try:
        files = {}
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            for m in tar.getmembers():
                if m.isfile() and m.name.lower().endswith(".tex") and m.size < 8_000_000:
                    files[m.name] = tar.extractfile(m).read().decode("utf-8", "replace")
        return files
    except tarfile.TarError:
        text = data.decode("utf-8", "replace")
        return {"main.tex": text} if "\\" in text else {}


def tex_units(files):
    r"""A TeX source as parts: the main file with its inputs put in and its comments dropped, cut at every
    \section, each part labelled by its section's title; with no main file, one part per file."""
    def clean(t):
        return re.sub(r"(?<!\\)%.*", "", t)

    mains = sorted((n for n, t in files.items() if "\\documentclass" in t or "\\documentstyle" in t),
                   key=lambda n: ("\\begin{document}" not in files[n], -len(files[n]), n))
    if not mains:
        return [(n, clean(t)) for n, t in sorted(files.items())]
    by_stem = {re.sub(r"\.tex$", "", n.lstrip("./")): n for n in files}

    def expand(text, depth=0):
        def put(m):
            n = by_stem.get(re.sub(r"\.tex$", "", m.group(1).strip().lstrip("./")))
            return expand(clean(files[n]), depth + 1) if n and depth < 6 else m.group(0)
        return re.sub(r"\\(?:input|include)\s*\{([^}]+)\}", put, text)

    body = expand(clean(files[mains[0]]))
    cuts = [(m.start(), m.end()) for m in re.finditer(r"\\section\*?\s*(?:\[[^\]]*\])?\s*\{", body)]
    if not cuts:
        return [("the whole source", body)]
    units = [("front matter", body[:cuts[0][0]])] if body[:cuts[0][0]].strip() else []
    for n, ((a, e), (b, _)) in enumerate(zip(cuts, cuts[1:] + [(len(body), 0)]), 1):
        depth, i = 1, e
        while i < b and depth:
            depth += {"{": 1, "}": -1}.get(body[i], 0)
            i += 1
        title = re.sub(r"\s+", " ", body[e:i - 1]).strip()[:80]
        units.append((f"§{n} {title}", body[a:b]))
    return units


def extract_units(cfg, path):
    """A copy's text as units — a PDF's pages through the command the project names, a TeX source's
    sections, any other file's pages at its form feeds — with the copy's form and whether it has text."""
    data = path.read_bytes()
    form = form_of(data, path.name)
    if form == "pdf":
        if not cfg.text_command:
            raise Refused("the project names no command that prints a PDF's text ([copy] text_command)")
        try:
            r = subprocess.run([x.replace("{file}", str(path)) for x in cfg.text_command], capture_output=True, timeout=900)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise Refused(f"the text command did not run: {e}")
        if r.returncode != 0:
            raise Refused(f"the text command failed on {path.name}: {r.stderr.decode('utf-8', 'replace').strip()[:200]}")
        pages = r.stdout.decode("utf-8", "replace").split("\f")
    elif form == "source":
        units = tex_units(tex_files(data))
        return form, units, bool(units)
    else:
        pages = data.decode("utf-8", "replace").split("\f")
    if len(pages) > 1 and not pages[-1].strip():
        pages.pop()
    units = [(f"p. {i}", t) for i, t in enumerate(pages, 1)]
    return form, units, sum(ch.isalnum() for _, t in units for ch in t) >= TEXT_FLOOR * len(units)


def write_text(cfg, key, units, form):
    """The kept text of a copy, with the record of what made it: the copy's form and, for a PDF, the
    text command as the project binds it."""
    d = cfg.store / key / "text"
    if _HOLD[0]:
        batch_hold(cfg, d)
    if d.is_dir():
        shutil.rmtree(d)
    make_dirs(d)
    for i, (_, t) in enumerate(units, 1):
        (d / f"{i:04d}.txt").write_text(t, encoding="utf-8")
    (d / "units.json").write_text(json.dumps([lab for lab, _ in units], ensure_ascii=False), encoding="utf-8")
    (d / "record.json").write_text(json.dumps({"form": form, "command": list(cfg.text_command) if form == "pdf" else None}), encoding="utf-8")


def kept_text_stale(cfg, key, form):
    """Whether the kept text of a store copy is to be derived again: it is absent, it has no record of what
    made it, or it is a PDF's and the command it records is not the one bound now.  A copy of another form
    is derived again for the absent record alone: a command is not what made its text."""
    d = cfg.store / key / "text"
    if not (d / "units.json").is_file():
        return True
    if form == "pdf" and not cfg.text_command:
        return False  # no command bound, nothing to follow: the text already kept is read as it was before the record
    try:
        rec = json.loads((d / "record.json").read_text(encoding="utf-8"))
        made, command = rec["form"], rec["command"]
    except (OSError, ValueError, KeyError, TypeError):
        return True
    return made != form or (form == "pdf" and command != list(cfg.text_command))


def unit_numbers(c, asked, count):
    """The units `library page KEY N…` prints, in the order asked, each once: a number, or a range `N-M`."""
    out = []
    for x in asked:
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", x)
        if not m:
            raise Refused(f"{x!r} is no unit's number and no range: `library page {c.key} 3 7-9`")
        lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
        if not 1 <= lo <= hi <= count:
            raise Refused(f"{c.key} has {count} unit(s); there is no {x}")
        out += range(lo, hi + 1)
    return list(dict.fromkeys(out))


def read_units(cfg, c):
    """The kept text of a card's copy, unit by unit, the one gate every reader of the derived text goes
    through: derived now where the store holds the copy and not yet its text, or where the text has no
    record of what made it or a PDF's was made by another command than the bound one."""
    f = copy_file(cfg, c)
    if f is None:
        raise Refused(f"{c.key} has no recorded copy")
    if c["file"]:
        if not f.is_file():
            raise Refused(f"{c.key}: its file {c['file']} is not in the tree")
        if f.suffix.lower() in (".md", ".markdown", ".qmd"):
            return markdown_units(f.read_text(encoding="utf-8", errors="replace"))
        return extract_units(cfg, f)[1]
    if not f.is_file():
        raise Refused(f"{c.key}: its copy {c['copy']['path']} is not on disk — `library restore {c.key}`")
    if not cfg.store:
        raise Refused(f"{c.key}: a copy is recorded and the project names no store ([paths] store)")
    d = cfg.store / c.key / "text"
    with f.open("rb") as fh:
        head = fh.read(1024)
    if kept_text_stale(cfg, c.key, form_of(head, f.name)):
        had = (d / "units.json").is_file()
        form, units, _ = extract_units(cfg, f)
        write_text(cfg, c.key, units, form)
        if had:
            cfg.rederived.add(c.key)
    labels = json.loads((d / "units.json").read_text(encoding="utf-8"))
    return [(lab, (d / f"{i:04d}.txt").read_text(encoding="utf-8")) for i, lab in enumerate(labels, 1)]


def store_copy(cfg, c, data, name, today, source, version):
    """The bytes kept as the card's copy, their text extracted, the card's `copy` block written."""
    if not cfg.store:
        raise Refused("the project names no store ([paths] store): there is nowhere to keep a copy")
    if form_of(data, name) == "page":
        raise Refused("that is an HTML page, not a copy of the work: convert the page whole to Markdown or to plain text and keep that file, "
                      "`--version` saying what it was converted from and the day")
    d, old = (cfg.kept if cfg.kept and not source else cfg.store) / c.key, copy_file(cfg, c)
    f = d / ("copy" + suffix_for(data, name))
    if _HOLD[0]:
        for x in {d, cfg.store / c.key} | ({old.parent} if old is not None else set()):
            batch_hold(cfg, x)
    make_dirs(d)
    tmp = d / ("copy.new" + suffix_for(data, name))
    tmp.write_bytes(data)
    try:
        form, units, has = extract_units(cfg, tmp)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    # the copy replaced goes only from the store or the kept directory: a recorded path elsewhere is a
    # problem the check reports, never a file this command deletes
    if (old is not None and old.is_file() and old.resolve() != f.resolve()
            and any(h and old.resolve().is_relative_to(h.resolve()) for h in (cfg.store, cfg.kept))):
        old.unlink()
    os.replace(tmp, f)
    write_text(cfg, c.key, units, form)
    c.fm["copy"] = {"path": rel(cfg, f), "sha256": hashlib.sha256(data).hexdigest(), "fetched": today, "version": version,
                    "from": source, "pages": len(units), "text": "yes" if has else "none"}
    write_card(cfg, c)
    return form, len(units), has


def copy_line(c, form, n, has):
    what = {"pdf": "page(s)", "source": "part(s) of TeX source", "text": "page(s) of text"}[form]
    return (f"{c.key}: kept {c['copy']['path']} — {n} {what}"
            + ("" if has else "; NO TEXT in it: read its pages as images")
            + ("" if c["copy"]["from"] else "; obtained by hand, with no address to fetch it from again"))


def cmd_keep(cfg, cards, a, today):
    """A file obtained by hand taken into the store as the card's copy."""
    c = by_ref(cards, a.ref)
    src = Path(a.file)
    if not src.is_file() or _HOLD[0] and any(src.resolve() == m.resolve() for m in _HOLD[0]["moved"]):
        raise Refused(f"file not found: {a.file}")  # a batch deletes what a row moved only at its end
    if c["file"]:
        raise Refused(f"{c.key} is an internal document: its tracked file {c['file']} is its copy")
    if isinstance(c["copy"], dict) and not a.replace:
        raise Refused(f"{c.key} has a copy recorded ({c['copy']['path']}); --replace takes this file in its place")
    if cfg.kept and not a.source and not a.redistributable:
        # The kept directory is tracked, so whoever receives the repository receives the copy.
        raise Refused(f"a copy with no address goes into {cfg.kept_name}, which is tracked and travels with the "
                      "repository: pass --redistributable when the project may redistribute this file, or --from URL "
                      "to record where it can be fetched again and keep it in the store")
    if a.on and not ISO.match(a.on):
        raise Refused(f"--on {a.on!r} is not a date")
    store_copy(cfg, c, src.read_bytes(), src.name, a.on or today, a.source, a.version)
    if a.move and src.resolve() != copy_file(cfg, c).resolve():
        _HOLD[0]["moved"].append(src) if _HOLD[0] else src.unlink(missing_ok=True)  # deleted once the write stands
    return [], [c]


def open_text_index(cfg, cards):
    """The full-text index over the kept text, one row per unit, rebuilt when any copy's text changed;
    the rows themselves where SQLite has no FTS5."""
    rows, held = [], []
    for k, c in sorted(cards.items()):
        f = copy_file(cfg, c)
        if f is None or not f.is_file():
            continue
        try:
            units = read_units(cfg, c)
        except Refused:
            continue
        u = f if c["file"] else cfg.store / c.key / "text" / "units.json"
        held.append((k, u.stat().st_mtime_ns, u.stat().st_size))
        rows += [(k, i, lab, t) for i, (lab, t) in enumerate(units, 1)]
    sig = hashlib.sha256(json.dumps([INDEX_VERSION] + held).encode()).hexdigest()
    con = connect_index(cfg)
    row = con.execute("select v from meta where k = 'textsig'").fetchone()
    if row and row[0] == sig:
        return con, rows
    try:
        con.execute("drop table if exists pages")
        con.execute("create virtual table pages using fts5(key unindexed, unit unindexed, label unindexed, text, "
                    "tokenize = 'porter unicode61 remove_diacritics 2')")
    except sqlite3.OperationalError:
        con.close()
        return None, rows
    con.executemany("insert into pages values (?, ?, ?, ?)", rows)
    con.execute("insert or replace into meta values ('textsig', ?)", (sig,))
    con.commit()
    return con, rows


def find_text(cfg, cards, words):
    """The units of kept text holding every word, best first: (key, unit number, label, snippet)."""
    terms = [t for w in words for t in re.findall(r"\w+", w)]
    if not terms:
        raise Refused("a search of the kept text needs words")
    con, rows = open_text_index(cfg, cards)
    if con is not None:
        hits = con.execute("select key, unit, label, snippet(pages, 3, '[', ']', ' … ', 24) from pages where pages match ? "
                           "order by bm25(pages)", (" ".join(f'"{t}"' for t in terms),)).fetchall()
        con.close()
        return "fts5 (stemmed, diacritics folded, every word on one page)", [(k, int(u), lab, re.sub(r"\s+", " ", sn)) for k, u, lab, sn in hits]
    want, hits = [fold(t) for t in terms], []
    for k, u, lab, t in rows:
        low = fold(t)
        if all(re.search(r"\b%s\b" % re.escape(w), low) for w in want):
            at = low.find(want[0])
            hits.append((k, u, lab, re.sub(r"\s+", " ", t[max(0, at - 80):at + 120])))
    return "words (this SQLite has no FTS5: whole words, diacritics folded, no stemming)", hits


# --- extracts: what a work says at a place, addressed and anchored in the kept text ---
#
#   **id** — locator — checked DATE, edition
#   Quote: "the work's own words"
#   Restated: what it says there, in ours
#   Caveat: the author's own caveat
#   Rule: what may be claimed of it
#   Unanchored: why the kept copy cannot bear it out
#
# One block to an extract, a blank line between blocks; a line that opens with no label continues the
# field above it.  An extract is cited as `key#id`.

EX_HEAD_START = re.compile(r"^\*\*[a-z0-9][a-z0-9-]*\*\* — ")
EX_HEAD = re.compile(r"^\*\*([a-z0-9][a-z0-9-]*)\*\* — (.+) — checked (\d{4}-\d{2}-\d{2})(?:, (.+))?$")
EX_FIELDS = ("Quote", "Restated", "Caveat", "Rule", "Unanchored")
EX_LABEL = re.compile(r"^(%s): (.*)$" % "|".join(EX_FIELDS))
LOC_NUM = re.compile(r"(theorem|proposition|lemma|corollary|definition|remark|equation|eq\.|section|§)\s*\(?(\d+(?:\.\d+)*)\)?", re.I)


def parse_extracts(text):
    """The extracts of a card's `## Extracts` section, and what is wrong with its form."""
    out, bad, cur, field = [], [], None, None
    for line in text.split("\n"):
        if not line.strip():
            field = None
            continue
        m = EX_HEAD.match(line)
        if m:
            cur = {"id": m.group(1), "at": m.group(2), "checked": m.group(3), "edition": m.group(4), "fields": []}
            out.append(cur)
            field = None
            continue
        if cur is None:
            bad.append(f"text before the first extract's head line: {line[:60]!r}")
            continue
        m = EX_LABEL.match(line)
        if m:
            field = [m.group(1), m.group(2)]
            cur["fields"].append(field)
        elif field is not None:
            field[1] += "\n" + line
        else:
            bad.append(f"extract {cur['id']}: a line with no label and no field above it: {line[:60]!r}")
    ids = Counter(e["id"] for e in out)
    bad += [f"extract id {i} twice" for i, n in ids.items() if n > 1]
    for e in out:
        names = [f for f, _ in e["fields"]]
        if "Quote" not in names and "Restated" not in names:
            bad.append(f"extract {e['id']} says nothing: it needs a Quote or a Restated line")
        for f in ("Restated", "Caveat", "Rule", "Unanchored"):
            if names.count(f) > 1:
                bad.append(f"extract {e['id']}: {f} twice")
    return out, bad


def ex_get(e, name):
    return [v for f, v in e["fields"] if f == name]


def render_extract(e):
    head = f"**{e['id']}** — {e['at']} — checked {e['checked']}" + (f", {e['edition']}" if e.get("edition") else "")
    return "\n".join([head] + [f"{f}: {v}" for f, v in e["fields"]])


HYPHEN = "\x01"  # in a text's words, the place of a hyphen that closed a line: its two readings both stand


# What a formula holds where it is a number alone, a sign, a separator of thousands, a percent sign or an escaped dollar
# sign (marked by then) with it: a figure of the text, and no formula.
FIGURE = re.compile(r"\s*\x02?\s*([+-]?\d(?:[\d.,]|\{,\}|\\,)*)(?:\s|~|\\,)*(?:\\?%)?\s*")
MATH = re.compile(r"\$\$(.*?)\$\$|\$([^$]*)\$|\\\(([^)]*)\\\)|\\\[([^\]]*)\\\]", re.S)


def lone_figure(body):
    """The figure a formula's body is where it is a number alone (`FIGURE`), its separators of thousands as commas; else None."""
    f = FIGURE.fullmatch(body)
    return f[1].replace("{,}", ",").replace("\\,", ",") if f else None


# The other commands whose argument a reader of the printed page never sees as written: a reference's and a label's
# name, the files read in, an environment's name, a link's address, what a blueprint says of its Lean.  A link's text and
# what `\url` prints are words of the text.  The citing commands are `TEX_CITE`'s.
TEX_UNPRINTED = re.compile(
    r"\\(?:[cC]refrange\*?(?:\s*\{[^{}]*\}){2}"
    r"|(?:(?:[cC]|eq|[aA]uto|page|name|[vV]|labelc)?ref\*?|label|input|include(?:graphics)?\*?|bibliography(?:style)?"
    r"|add(?:bibresource|globalbib|sectionbib)|begin|end|href|uses|lean|proves)(?:\s*\[[^\]]*\])*\s*\{[^{}]*\}"
    r"|hyperref\s*\[[^\]]*\])")


def tex_printed(t):
    """A TeX text without the citing commands and those of `TEX_UNPRINTED`, their arguments with them."""
    out, at = [], 0
    for m in TEX_CITE.finditer(t):
        if m.start() < at:
            continue
        end = m.end()
        while g := TEX_ARGS.match(t, end):
            end = g.end()
            if not m["many"]:
                break
        out.append(t[at:m.start()] + " ")
        at = end
    return TEX_UNPRINTED.sub(" ", "".join(out) + t[at:])


def text_words(t, tex, figures=False, keys=False):
    """A text as the anchor check compares it: lowercase words, diacritics folded; a TeX source loses its
    mathematics, its commands and its braces first (an escaped dollar sign is the figure's own text, read
    before any mathematics is cut, and an escaped underscore parts two words, as in a quotation; `figures` keeps a number
    that stands alone as a formula), and a PDF's line-end hyphen is marked, not closed: see `in_words`.  The keys, labels
    and other arguments the printed page does not show go with their commands (`tex_printed`) unless `keys` keeps them."""
    if tex:
        # the source's own macros of no argument stand for words: they are put back before the commands go
        macros = dict(re.findall(r"\\(?:re)?newcommand\*?\{?\\([a-zA-Z]+)\}?\{((?:[^{}]|\{[^{}]*\})*)\}", t))
        macros.update(re.findall(r"\\def\\([a-zA-Z]+)\{((?:[^{}]|\{[^{}]*\})*)\}", t))
        for _ in range(2):
            for name, body in macros.items():
                t = re.sub(r"\\%s(?![a-zA-Z])" % name, lambda m: " " + body + " ", t)
        t = t.replace("\\\\", "\x03").replace("\\$", "\x02").replace("\\_", " ")
        if not keys:
            t = tex_printed(t)

        def formula(m):  # the formulas are found in one pass, so that a number between two of them is in neither
            return f" {(figures and lone_figure(m[m.lastindex])) or ''} "
        t = MATH.sub(formula, t)
        t = re.sub(r"\\[a-zA-Z]+\*?|\\.", "", t).replace("~", " ").replace("\x02", " ").replace("\x03", " ")
        t = re.sub(r"[{}]", "", t)
    else:
        t = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", HYPHEN, t)
    return " " + " ".join(re.findall(r"[^\W_]+|" + HYPHEN, fold(t))).replace(f" {HYPHEN} ", HYPHEN) + " "


# A Markdown link, its text and then its address: a copy kept as Markdown is quoted with the address and without it.
MD_LINK = re.compile(r"(\[[^\]]*\])\((?:<[^>]*>|[^()\s]*(?:\([^()\s]*\)[^()\s]*)*)(?:\s+\"[^\"]*\")?\)")


# What a quoter left out of a quotation from any copy but a TeX source: an ellipsis, or square brackets no `(` follows.
# Brackets may hold one nested pair, `[$f([0,1])$]`.  Where they do not close so, a formula between dollar signs is left
# out whole, `[$x \in [0,1)$]`; it is tried second, so that two bracketed prices are not read as the ends of one.
QUOTE_CUT = re.compile(r"…|\.\.\.|\[(?:[^\[\]]|\[[^\[\]]*\])*\](?!\()|\[\s*\$[^$]*\$\s*\](?!\()")
# The same for a TeX source, where code spans and mathematics are left out too, all of them read in one pass from the left.
# Inside brackets a formula or a code span is one unit, so that a bracket in it closes none around it; there it opens with
# no space and no `]`, and closes after neither a space nor `[`, so that the sign in `[US$]` pairs with none beyond.
_UNIT = r"\$\$(?!\])[^$]+(?<!\[)\$\$|\$(?![\s\]$])[^$]*(?<![\s\[])\$|`(?!\])[^`]*(?<!\[)`"
_HELD = r"(?:%s|[^\[\]$`]|(?!%s)[$`])" % (_UNIT, _UNIT)
TEX_CUT = re.compile(r"\[(?:%s|\[%s*\])*\]|`[^`]*`|\$\$[^$]+\$\$|\$[^$]*\$|…|\.\.\.|\[[^\]]*\]" % (_HELD, _HELD))


def quote_pieces(q, tex, keys=False):
    """The stretches of a quotation that must each stand in the copy's words, as words, `tex` saying the copy is a TeX
    source: none where the quotation holds no word outside what is left out.  In a TeX source a number alone between dollar
    signs is compared, as `text_words` keeps it, unless it stands in brackets, and a command copied from the source goes as
    there, with the argument the page does not show (`tex_printed`), unless `keys` keeps it."""
    q = q.strip().strip('"“”')
    if tex:
        def cut(m):  # what is left out parts two stretches; a number alone between dollar signs stays in its stretch
            math = MATH.fullmatch(m[0])
            f = math and lone_figure(math[math.lastindex])
            return f" {f} " if f else "\x00"
        # a command leaves a mark, so that `$\\approx 5$` is not read as a number alone
        q = q.replace("\\$", " ")
        q = TEX_CUT.sub(cut, re.sub(r"\\[a-zA-Z]+\*?", "\x04", q if keys else tex_printed(q)))
        parts = re.sub(r"[{}\x04]", "", q).split("\x00")
    else:
        parts = QUOTE_CUT.split(q)
    return [x for x in (" ".join(re.findall(r"[^\W_]+", fold(p))) for p in parts) if x]


def in_words(words, piece):
    """Whether a quotation's piece stands in the words `text_words` made.  A line-end hyphen is read both
    ways, each place by itself: `near-` and `human` are the one word `nearhuman` or the two words `near human`,
    and a piece may begin at the second or end at the first.  A heuristic, for a text command that prints a
    reference number fused to the word before it (`inputs48`): a piece's word made of letters matches a word
    of the text that is it followed by digits alone."""
    if f" {piece} " in words:
        return True
    if HYPHEN not in words and not re.search(r" [^\W\d_]+\d+(?= )", words):
        return False
    word = lambda w: (HYPHEN + "?").join(map(re.escape, w)) + (r"\d*" if w.isalpha() else "")
    edge = f"[ {HYPHEN}]"
    return re.search(f"(?<={edge})" + edge.join(word(w) for w in piece.split()) + f"(?={edge})", words) is not None


def broken_at(words, piece, reach=60):
    """Where a quotation's piece stands in the text but for one interruption of at most `reach` words, a page's foot or head or
    a note's number: the words it breaks after and the ones the text then holds; None where it does not stand so.  Three
    words of the piece at least stand on each side, fewer being found anywhere; of several places the shortest interruption."""
    want, found = piece.split(), None
    n = len(want)
    if n < 6:
        return None
    for join in (" ", "") if HYPHEN in words else (" ",):  # a line-end hyphen read as two words and as one
        text = words.replace(HYPHEN, join).split()
        # where the piece's first three words stand, and its last three, each with how many of its words the text goes on
        # or back with from there: the head and the tail are then matched by their places, however often the words recur
        heads = {i: next((m for m in range(3, n) if i + m >= len(text) or text[i + m] != want[m]), n)
                 for i in range(len(text) - 2) if text[i:i + 3] == want[:3]}
        tails = {e: next((m for m in range(3, n) if m >= e or text[e - 1 - m] != want[-1 - m]), n)
                 for e in range(3, len(text) + 1) if text[e - 3:e] == want[-3:]} if heads else {}
        for gap in range(1, reach + 1):  # the shortest interruption first
            if found and found[0] <= gap:
                break
            for i, k in heads.items():
                head = min(k, n - 3)  # the longest, since the interruption may begin with the very words the piece goes on with
                if head >= n - tails.get(i + n + gap, 0):
                    found = (gap, " ".join(want[max(0, head - 4):head]), " ".join(text[i + head:i + head + min(gap, 6)]))
                    break
    return found[1:] if found else None


def copy_words(cfg, c):
    """(why the card's copy cannot be compared, None, None), or (None, whether it is a TeX source, a function that
    yields the words of its readings, the second made only when asked for)."""
    f = copy_file(cfg, c)
    if f is None:
        return "no copy is kept", None, None
    if not f.is_file():
        return "the copy is not on disk", None, None
    if not c["file"] and c["copy"].get("text") == "none":
        return "the copy has no text in it", None, None
    try:
        units = read_units(cfg, c)
    except Refused:
        return "the copy's text could not be read", None, None
    form = form_of(f.read_bytes()[:512], f.name)
    text = "\n".join(u for _, u in units)
    tex = form == "source"
    first = text_words(text, tex)

    def readings():
        yield first
        if tex:  # with the figures: a quotation that gives one must give the work's, and one that left it out stands in the
            # first; then both with the keys and names the commands hold, which a quotation may give as the source writes them
            for figures, keys in ((True, False), (False, True), (True, True)):
                if (figures, keys) not in made:
                    made[figures, keys] = text_words(text, True, figures, keys)
                yield made[figures, keys]
        if form == "text" and "bare" not in made:
            bare = MD_LINK.sub(r"\1", text)
            made["bare"] = text_words(bare, False) if bare != text else None
        if made.get("bare"):
            yield made["bare"]
    made = {}
    return None, tex, readings


def anchor(cfg, c, e, held=None):
    """Whether the kept copy bears an extract out: ("anchored", how), ("unanchored", why), or
    ("fail", what is missing).  Every quotation must hold a word to compare and stand in the kept text, and a
    numbered locator must occur in it; a TeX source carries no numbers of its own, so there the quotation alone
    is checked.  What leaves nothing to compare is unanchored, never anchored."""
    why = ex_get(e, "Unanchored")
    if why:
        return "unanchored", "declared: " + why[0].split("\n")[0]
    held = {} if held is None else held
    if not held:
        held.update(zip(("why", "tex", "readings"), copy_words(cfg, c)))
    if held["why"]:
        return "unanchored", held["why"]
    tex, readings = held["tex"], held["readings"]
    words = next(readings())
    for q in ex_get(e, "Quote"):
        pieces = quote_pieces(q, tex)
        if tex:  # a quotation copied out of the source may hold its commands: it stands reduced, as above, or as written
            forms = [p for p in (pieces, quote_pieces(q, tex, keys=True)) if p]
            pieces = next((p for p in forms if all(any(in_words(w, x) for w in readings()) for x in p)), forms[0] if forms else [])
        if not pieces:
            said = ", all of it being in brackets" + (", in mathematics" if tex else "") + " or left out"
            return "fail", ("the quotation holds no word to compare" + (said if re.search(r"[^\W_]", q) else "")  # signs alone are neither
                            + ": quote words of the text, or say why the copy cannot bear it out with `--unanchored`")
        lacks = None
        if tex:  # the readings of a TeX source differ in figures and command arguments alone: each stretch by itself
            lacks = next((x for x in pieces if not any(in_words(w, x) for w in readings())), None)
        else:  # of any other copy, one reading holds the whole quotation
            for w in readings():
                missing = [x for x in pieces if not in_words(w, x)]
                if not missing:
                    lacks = None
                    break
                lacks = lacks or missing[0]
        if lacks:
            at = next(filter(None, (broken_at(w, lacks) for w in readings())), None)
            return "fail", f"the quotation is not in the kept text: “{lacks[:70]}”" + (
                " (a formula this copy prints otherwise is put in brackets in the quotation, or left out by an ellipsis)"
                if not tex and re.search(r"[$\\`]", q) else "") + (
                f"; its words stand there but for a break after “{at[0]}”, where the text runs on with “{at[1]}”: quote those words, or put an ellipsis there where they are the page's own"
                if at else "")
    unchecked = 0
    for kind, num in LOC_NUM.findall(e["at"]):
        kind = kind.lower().rstrip(".")
        if tex:
            unchecked += 1  # a TeX source carries its numbers nowhere: they are the typesetter's
        elif kind in ("§", "section"):
            if not in_words(words, " ".join(num.split("."))):
                return "fail", f"the locator names section {num}, which is not in the kept text"
        else:
            names = {"eq": ("eq", "equation"), "equation": ("eq", "equation")}.get(kind, (kind,))
            num_w = " ".join(num.split("."))
            if not any(in_words(words, f"{n} {num_w}") for n in names) and not (kind in ("eq", "equation") and in_words(words, num_w)):
                return "fail", f"the locator names {kind} {num}, which is not in the kept text"
    if ex_get(e, "Quote"):
        return "anchored", "the quotation" + ("" if not unchecked else "; a numbered locator cannot be checked in a TeX source")
    if LOC_NUM.search(e["at"]) and not unchecked:
        return "anchored", "the locator alone, nothing being quoted"
    return "unanchored", "nothing in it to compare: restated, and no number the copy can show"


def cmd_extract(cfg, cards, a, today):
    """An addressed extract written under a card's Extracts: its id, where the work says it, the words
    quoted or restated, the author's caveat, the rule on what may be claimed, the date and the edition."""
    c = by_ref(cards, a.ref)
    if not KEY_RE.match(a.id):
        raise Refused(f"extract id {a.id!r} is not lowercase letters, digits and hyphens")
    if " — " in a.at or "\n" in a.at:
        raise Refused("a locator is one line and holds no long dash set off by spaces")
    if not (a.quote or a.says):
        raise Refused("an extract says something: give --quote, the work's words, or --says, a restatement in ours")
    on = a.on or today
    if not ISO.match(on) or on > today:
        raise Refused(f"--on {on!r} is not a date, or is in the future")
    if c.grade == "unread" and not c["via"]:
        raise Refused(f"{c.key} is graded unread: read the work first (`library read`), "
                      "or name the card it is known through (`library read --grade unread --via KEY`)")
    sec = sections(c.body)
    have, _ = parse_extracts(sec.get("Extracts", ""))
    if any(e["id"] == a.id for e in have) and not a.replace:
        raise Refused(f"{c.key} has an extract {a.id}; --replace writes this one in its place")
    one = lambda v: " ".join(str(v).split())
    fields = [["Quote", one(q) if one(q).startswith(('"', "“")) else f'"{one(q)}"'] for q in a.quote or []]
    fields += [[n, one(v)] for n, v in (("Restated", a.says), ("Caveat", a.caveat), ("Rule", a.rule), ("Unanchored", a.unanchored)) if v]
    new = {"id": a.id, "at": one(a.at), "checked": on, "edition": one(a.edition) if a.edition else None, "fields": fields}
    kept = [e for e in have if e["id"] != a.id] + [new]
    c.body = cfg.reflow(body_of(sec.get("Notes", ""), "\n\n".join(render_extract(e) for e in kept), sec))
    back, bad = parse_extracts(sections(c.body).get("Extracts", ""))
    if bad or [e["id"] for e in back] != [e["id"] for e in kept]:
        raise Refused("the extract does not read back as written" + (": " + "; ".join(bad) if bad else "")
                      + " — a locator or an edition that reads as two sentences is the usual cause")
    write_card(cfg, c)
    return [], [c]


# --- claims: the sentences of the bound documents that credit themselves against a named work ---

CLAIM_SHAPES = (
    r"\b(?:prov(?:e|es|ed|ing)|resolv(?:e|es|ed|ing)|settl(?:e|es|ed|ing)|establish(?:es|ed|ing)?|clos(?:e|es|ed|ing)|answer(?:s|ed|ing)?"
    r"|bypass(?:es|ed|ing)?|refut(?:e|es|ed|ing)|re-?deriv(?:e|es|ed|ing)|recover(?:s|ed|ing)?|generali[sz](?:e|es|ed|ing)|strengthen(?:s|ed|ing)?"
    r"|sharpen(?:s|ed|ing)?|extend(?:s|ed|ing)?|discharg(?:e|es|ed|ing))\b",
    r"\bthe first\b|\bfor the first time\b|\bto our knowledge\b|\bno prior\b|\bunclaimed\b",
    r"\bis (?:exactly |precisely )?(?:our|this paper's)\b|\bis an instance of\b|\bis the special case\b",
)


def claims(cfg, cards, docs=None):
    """Every claim-shaped sentence of the bound documents that names a carded work, with the extracts
    that card carries: (document, line, key, extract ids, sentence).  A work is named when the first
    author's surname and the year of a card the document's references are tied to both stand in the
    sentence; the references section itself is not read.  A worklist, not a verdict: whether an extract
    bears the sentence out is read by a person."""
    shapes = [re.compile(x, re.I) for x in cfg.claim_shapes]
    by_doc = defaultdict(set)
    for e in tied_entries(cfg, cards):
        if not e.get("tex"):  # a LaTeX document's sentences are not read
            by_doc[e["doc"]].update(e["keys"])
    out = []
    for doc, keys in sorted(by_doc.items()):
        if docs and not any(doc == d or doc.endswith("/" + d) or Path(doc).stem == d for d in docs):
            continue
        named = [(k, norm(surname(cards[k]["authors"][0])), str(cards[k]["year"])) for k in sorted(keys)
                 if cards[k]["authors"] and cards[k]["year"]]
        for n, line in enumerate((cfg.root / doc).read_text(encoding="utf-8", errors="replace").split("\n"), 1):
            if re.match(r"^#+\s+%s\s*$" % re.escape(cfg.entry_heading), line):
                break
            if not any(x.search(line) for x in shapes):
                continue
            words = f" {norm(line)} "
            for k, sur, year in named:
                if f" {sur} " in words and year_in(year, words):
                    ids = [e["id"] for e in parse_extracts(sections(cards[k].body).get("Extracts", ""))[0]]
                    out.append({"doc": doc, "line": n, "key": k, "extracts": ids, "sentence": line.strip()})
    return out


# --- citecheck: a document's author-year citations against its own reference entries ---
#
# `check` ties each reference entry to a card; this ties the text to its own list, so the two close
# the chain from a sentence to a card.  Offline, and read from the document alone.

# a particle opens a surname with a capital too (El Yacoubi, Van den Broeck), and a possessive is no part of the name (Smith's)
CITE_PARTICLES = PARTICLES | {"el"}
# a word of a line, a possessive 's apart from the word it follows
CITE_WORD = re.compile(r"['’]s\b|(?:(?!['’]s\b)[\w'’-])+")
CITE_CAPITAL = re.compile(r"[A-ZÀ-Ž]")
CITE_YEAR = r"(?:1[5-9]|20)\d\d[a-z]?|n\. ?d\.|in press|forthcoming"
# the years after the first of a list, a letter alone continuing the year before it: `Smith (2001a, b)` cites 2001a and 2001b
CITE_MORE = rf", ?(?:{CITE_YEAR}|[a-z](?=\s*(?:[,;)]|$)))"
# the year a run of names stands before: in parentheses of its own, which CITE_CLOSE ends, where a year that words follow is no part of
# the list (1990, 2001 edition); or inside a parenthesis
CITE_NARRATIVE = re.compile(rf" \((?P<years>(?:{CITE_YEAR})(?:{CITE_MORE}(?=[,;)]))*)")
CITE_CLOSE = re.compile(r"(?:[,;][^()]*)?\)")
CITE_PAREN = re.compile(rf",? (?P<years>(?:{CITE_YEAR})(?:{CITE_MORE})*)(?!\w)")
# a possessive with words of its own before the year (Kneser's theorem (1953)): at most three, all in lower case, none a conjunction or
# a preposition that hands the year to something else.  The year may be another's (Smith's lemma (1990)), so it is read only where an
# entry answers both the name and the year: it cites that entry, and fails nothing of its own
CITE_OWNED_WORD = re.compile(r"[a-zß-öø-ÿ]+(?:-[a-zß-öø-ÿ]+)*")
CITE_OWNED_ENDS = {"and", "or", "nor", "but", "in", "since", "until", "before", "after", "during", "from", "by"}
# a numeral of a generation, which an entry writes after the surname and a text leaves off (Culik II)
GENERATION = re.compile(r"(?<=\S) (?:II|III|IV|Jr\.?|Sr\.?)$")
# an entry that leaves some of its authors out: no co-author can be looked up in it
CITE_CUT = re.compile(r"\bet al\b|(?:\band|&) others\b|…|\.\.\.")
# the capitalized words a year follows in prose that are no author: (In 2020), (March 1990)
NOT_AUTHORS = {"in", "on", "at", "by", "since", "from", "until", "before", "after", "during", "the", "a", "an", "see", "cf",
               "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
               "december", "spring", "summer", "autumn", "fall", "winter"}


def year_token(text):
    """A citation's or an entry's date as one comparable word: 1990, 1990a, n.d., in press, forthcoming."""
    t = re.sub(r"\s+", " ", text.strip("() ").lower())
    m = re.match(r"\d{4}[a-z]?", t)
    return m.group(0) if m else "n.d." if t.startswith(("n. d", "n.d")) else t


def run_before(line, words, ends, at):
    """The run of names that ends at `at` of the line, or None: names, each with what an en dash joins to it, parted by commas, `and` or
    `&`, and at the end perhaps `et al.` or `and others`.  Returns ([(start, name, name with what is joined to it, "," or "&" for what
    parts it from the name before)], "et al", "and others" or ""): read once, back from its year, so a long line takes time by its
    length.  Names that commas alone part are no list (However, Smith): the last is the run."""
    def word(i):
        return words[i].group()

    def gap(i):
        return line[words[i - 1].end():words[i].start()]

    def name_from(i):  # the word the name at i starts at, its particles taken in
        while i and gap(i) == " " and word(i - 1)[0].lower() + word(i - 1)[1:] in CITE_PARTICLES:
            i -= 1
        return i

    if line[at - 2:at] in ("'s", "’s"):
        at -= 2
    dot = line[at - 1:at] == "."
    i, tail = ends.get(at - dot), ""
    if i is None:
        return None
    if i >= 2 and gap(i) == " " and (word(i - 1), word(i)) == ("et", "al"):
        tail = "et al"
    elif i >= 2 and not dot and gap(i) == " " and word(i - 1) == "and" and word(i) in ("others", "others'", "others’"):
        tail = "and others"
    if tail:
        if gap(i - 1) not in (" ", ", "):
            return None
        i -= 2
    elif dot:
        return None
    items = []
    while CITE_CAPITAL.match(word(i)):
        first = own = name_from(i)
        while first and gap(first) == "–" and CITE_CAPITAL.match(word(first - 1)):
            own, first = first, name_from(first - 1)
        end = words[i].end()
        name_end = end if own == first else words[own - 1].end()  # the first of what an en dash joins
        start, before, sep = words[first].start(), first - 1, ""
        if first:
            between = gap(first)
            if between == ", ":
                sep = ","
            elif between in (" & ", ", & "):
                sep = "&"
            elif between == " " and word(before) == "and" and before and gap(before) in (" ", ", "):
                sep, before = "&", before - 1
        if not sep or not CITE_CAPITAL.match(word(before)):
            items.append((start, line[start:name_end], line[start:end], ""))
            break
        items.append((start, line[start:name_end], line[start:end], sep))
        i = before
    if not items:
        return None
    items.reverse()
    if not tail and len(items) > 1 and items[-1][3] == ",":
        items = items[-1:]
    return items, tail


def owner_end(line, words, ends, at):
    """Where a possessive ends that one to three words of its own part from `at`, or None."""
    i = ends.get(at)
    for _ in range(3):
        if not i or not CITE_OWNED_WORD.fullmatch(words[i].group()) or words[i].group() in CITE_OWNED_ENDS:
            return None
        end = words[i].start() - 1
        if line[end:end + 1] != " ":
            return None
        if line[end - 2:end] in ("'s", "’s", "s'", "s’"):
            return end
        i = ends.get(end)
    return None


def cited_runs(line):
    """(position, the text read, the run's names, its tail, whether words part its possessive from the year, the years, the end of the
    citation) of every run of names a year follows, in the line's order."""
    def split(text):
        words = list(CITE_WORD.finditer(text))
        return words, {m.end(): i for i, m in enumerate(words)}

    found, words, ends = [], None, None
    for m in CITE_NARRATIVE.finditer(line):
        close = CITE_CLOSE.match(line, m.end())
        if not close:
            continue
        if words is None:
            words, ends = split(line)
        run, owned = run_before(line, words, ends, m.start()), False
        if not run:
            end = owner_end(line, words, ends, m.start())
            run, owned = run_before(line, words, ends, end) if end else None, True
        if run:
            found.append((run[0][0][0], line, *run, owned, m.group("years"), close.end()))
    for group in re.finditer(r"\(([^()]*)\)", line):
        for part in group.group(1).split(";"):
            read = None
            for m in CITE_PAREN.finditer(part):
                read = read or split(part)
                run = run_before(part, *read, m.start())
                if run:
                    found.append((group.start(), part, *run, False, m.group("years"), m.end()))
    return sorted(found, key=lambda x: x[0])


def no_surname(name):
    """A word written as no surname is: in capitals (ICML), with three capitals in one of its hyphen-joined parts
    (NeurIPS, never Garcia-MacDonald), or with a digit (Q3)."""
    word = name.split()[-1]
    return any(c.isdigit() for c in word) or (len(word) > 1 and word.isupper()) \
        or any(sum(c.isupper() for c in part) >= 3 for part in word.split("-"))


def surname_index(surnames):
    """The entries a cited name is of, found without a pass over them for each name: `surnames` is (entry, surname) pairs, and the
    function returned maps a normalized name to the set of its entries.  The name is a surname or its last words, or the surname behind
    the particles the name opens with (`De Jong` cited, `Jong, P. de` listed)."""
    ends, whole, widest = {}, {}, 0
    for i, sur in surnames:
        words = sur.split()
        widest = max(widest, len(words))
        whole.setdefault(sur, set()).add(i)
        for k in range(len(words)):
            ends.setdefault(" ".join(words[k:]), set()).add(i)

    def answered(name):
        words = name.split()
        found = set(ends.get(name, ()))
        for k in range(1, len(words)):
            if words[k - 1] not in CITE_PARTICLES:
                break
            if len(words) - k <= widest:
                found |= whole.get(" ".join(words[k:]), set())
        return found

    return answered


def run_shape(items, tail, names, borne, authored, year_of):
    """What a run of names and the entries say before a year is asked, gone over once however many years follow it: where the closing
    list starts (the last name before `et al.`), the places a citation can start, the first and last place of each name, the names
    from the last place back, the names an entry is by from the first, the entries by a name of the run, by year, and for each entry
    the names of the run it is an author of.  `borne(name)` is the entries whose first author is the name, `authored(name)` the ones
    that list it.  An opening word ends in a comma (However, Kapoor, Bloom and Lee), so a later name starts a citation behind a comma
    alone, or where the closing list does."""
    closing = len(items) - 1 if tail else max((k for k in range(1, len(items) - 1) if items[k][3] == "&"), default=0)
    starts = {0, closing} | {k for k, item in enumerate(items) if item[3] == ","}
    where, cand, written = {}, {}, {}
    for k, name in enumerate(names):
        where[name] = (where.get(name, (k, k))[0], k)
    for name in where:
        for i in borne(name):
            cand.setdefault(year_of(i), set()).add(i)
        for i in authored(name):
            written.setdefault(i, set()).add(name)
    back = sorted(where, key=lambda name: -where[name][1])
    return closing, starts, where, back, [name for name in where if borne(name)], cand, written


def citation_index(names, shape, year, borne, cut):
    """Which name of a run the citation of one year starts at, or None: the document's entries say so, and no list of opening words.
    `cut(i)` is whether entry i leaves authors out, so that none after its first can be missed in it.  The leftmost name an entry is
    by, with every later name an author of it and none before, starts the citation.  Where no entry has the whole of what follows a
    name, the first name answers alone, and then the name the closing list starts at."""
    closing, starts, where, back, _, cand, written = shape
    dated, best = cand.get(year, ()), None
    if len(names) == 1:
        return 0 if dated else None
    for i in dated:
        here = written.get(i, set())
        unwritten = 0 if cut(i) else next((where[name][1] for name in back if name not in here), 0)
        for k in (0, min((where[name][0] for name in here), default=0)):
            if k >= unwritten and k in starts and i in borne(names[k]) and (best is None or k < best):
                best = k
    if best is not None:
        return best
    return next((k for k in (0, closing) if borne(names[k]) & dated), None) if dated else None


def citecheck(cfg, files):
    """Every author-year citation of each file's text that no entry of its references section answers, and every
    entry its text never cites, as problems; the runs ending `and others` read as no citation, and the lists whose
    later names an entry cut short does not give, as notes; and the counts the coverage line says.  A citation is
    answered by an entry whose first author's surname is the cited name and whose date is the cited one, a letter
    suffix (1990a) included; a second author's name answers nothing, and says only where a run of names starts.
    A code span is not read.  A name written as no surname is (NeurIPS 2019, Q3 2021) is read as a citation only
    where an entry's first author bears it (OECD)."""
    problems, notes, n_cites, n_entries = [], [], 0, 0
    for f in files:
        doc = rel(cfg, f)
        lines = f.read_text(encoding="utf-8", errors="replace").split("\n")
        under = {n for _, n, _ in reference_lines(cfg, [f])}
        heading = {n for n, l in enumerate(lines, 1) if re.match(r"^## %s\s*$" % re.escape(cfg.entry_heading), l)}
        text, fence = [], None
        for n, line in enumerate(lines, 1):
            was, fence = fence, fence_after(fence, line)
            if not was and not fence and n not in under and n not in heading:
                text.append((n, line))
        if lines[0] == FENCE:  # a front matter block is not the text
            end = next((i for i in range(1, len(lines)) if lines[i] == FENCE), 0)
            text = [(n, l) for n, l in text if n > end + 1]
        entries = []
        for e in reference_entries(cfg, [f]):
            names = [a.strip() for a in re.split(r",|;| and | & |…|\.\.\.", e["authors"])]
            surs = {norm(names[0]), norm(GENERATION.sub("", names[0]))}  # `Culik II` answers to Culik too
            authors = {norm(x) for a in names for x in (a, GENERATION.sub("", a))} - {""}
            entries.append((surs, year_token(entry_match(e["raw"]).group(2)), e, authors, bool(CITE_CUT.search(e["authors"]))))
        firsts = {sur for surs, *_ in entries for sur in surs}
        answered = surname_index((i, sur) for i, (surs, *_) in enumerate(entries) for sur in surs)
        listed = surname_index((i, sur) for i, (_, _, _, authors, _) in enumerate(entries) for sur in authors)
        dated = {y for _, y, *_ in entries}
        memo, spelled = {}, {}

        def plain(name):  # `norm`, once for each name however often the text repeats it
            if name not in spelled:
                spelled[name] = norm(name)
            return spelled[name]

        def quoted(said):  # a message quotes a citation, not a line: one run may stand before thousands of years
            return said if len(said) <= 300 else said[:300] + "…"

        def known(key, ask):
            if key not in memo:
                memo[key] = ask()
            return memo[key]

        def borne(who):  # the entries, of any year, that are by a name
            return known(who, lambda: answered(who[0]) | answered(who[1]))

        def authored(who):  # `who` is a name and the name with what an en dash joins to it: one person's name typed with one is the whole
            return listed(who[0]) | listed(who[1])

        def answering(who, year):
            return known((who, year), lambda: sorted(i for i in borne(who) if entries[i][1] == year))

        def uncounted(name):  # a month or an opening word before a year, or a venue's or a quarter's name that no entry bears
            return plain(name) in NOT_AUTHORS or (no_surname(name) and plain(name) not in firsts)

        hit = set()
        for n, line in text:
            line = unicodedata.normalize("NFC", re.sub(r"`[^`]*`", "", line))  # a combining mark would split a name in two
            for _, part, items, tail, owned, years, end in cited_runs(line):
                keys = [(plain(name), plain(joined)) for _, name, joined, _ in items]

                year, read, nobody = "", {}, tail == "and others" and not any(map(borne, keys))
                shape = run_shape(items, tail, keys, borne, authored, lambda i: entries[i][1])
                closing, _, where, _, known_names, _, written = shape
                for y in re.split(r", ?", years):
                    year = year[:4] + y if len(y) == 1 and year[:4].isdigit() else year_token(y)
                    # the years no entry has are all read alike, so a run is gone over once for each year of the entries at most
                    of = year if year in dated else ""
                    if of not in read:
                        at = citation_index(keys, shape, of, borne, lambda i: entries[i][4])
                        found = at is not None
                        if not found:  # the name a reader would look for: one an entry is by under another year
                            at = next((where[name][0] for name in known_names if not answering(name, of)), closing)
                            while keys[at][0] in NOT_AUTHORS and at + 1 < len(items) and items[at + 1][3] == ",":  # In March, Smith and Lee
                                at += 1
                        # the rest is the run's and not the year's, and each takes time by the name's length
                        start, name = items[at][0], items[at][1]
                        read[of] = found, uncounted(name), keys[at], quoted(name), quoted(part[start:end].strip())
                        after = set(keys[at + 1:]) if found and at and not read[of][1] else set()  # begun after another name
                        if after and all(entries[i][4] and not after <= written[i] for i in answering(keys[at], of)):
                            notes.append({"path": f"{doc}:{n}", "msg": f"{read[of][4]} is read as by {read[of][3]}, and the names after it are not "
                                          "checked: the entry leaves authors out"})
                    found, skipped, who, name, said = read[of]
                    if not found:
                        if owned:
                            continue
                        if nobody:
                            if not uncounted(items[closing][1]):
                                notes.append({"path": f"{doc}:{n}", "msg": f"{quoted(part[items[0][0]:end].strip())} is read as no citation: "
                                              f"no entry is by {quoted(' or '.join(name for _, name, _, _ in items))}"})
                            break
                    if skipped:
                        continue
                    n_cites += 1
                    match = answering(who, year)
                    hit.update(match)
                    if not match:
                        problems.append({"code": "CITE", "key": None, "path": f"{doc}:{n}",
                                         "msg": f"{said}: no entry under `## {cfg.entry_heading}` is by {name} and dated {year}"})
        n_entries += len(entries)
        for i, (_, _, e, *_) in enumerate(entries):
            if i not in hit:
                problems.append({"code": "CITE", "key": None, "path": f"{doc}:{e['line']}",
                                 "msg": f"the entry {e['entry'][:160]} is cited nowhere in the text"})
        for doc, n, line in unread_lines(cfg, [f]):
            problems.append({"code": "CITE", "key": None, "path": f"{doc}:{n}",
                             "msg": f"a line written like an entry is not read as one, so no citation reaches it: {line.strip()[:160]}"})
    return sorted(problems, key=lambda p: (p["path"].rsplit(":", 1)[0], int(p["path"].rsplit(":", 1)[1]))), notes, n_cites, n_entries


# --- online: resolvers answering candidates; nothing below is reached from `check` ---

TYPE_KINDS = {"journal-article": "article", "article-journal": "article", "article": "article",
              "proceedings-article": "article", "paper-conference": "article", "review": "article",
              "book": "book", "monograph": "book", "edited-book": "book", "reference-book": "book",
              "book-chapter": "chapter", "chapter": "chapter", "book-section": "chapter", "book-part": "chapter",
              "posted-content": "preprint", "preprint": "preprint", "dissertation": "thesis", "thesis": "thesis",
              "report": "report", "dataset": "dataset", "software": "repository", "webpage": "web"}
ARXIV_ID = r"(\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7})"
DEFAULT_ORDER = ("crossref", "openalex")
ADAPTERS = ("crossref", "openalex", "zbmath", "semantic-scholar")
_last_call = {}
_TIMEOUT = [25]  # seconds one call may take; a download raises it for its own duration


def setup():
    """The optional setup, read from the environment and from nowhere else."""
    return {"mailto": os.environ.get("LIBRARY_MAILTO"), "openalex_key": os.environ.get("OPENALEX_API_KEY"),
            "s2_key": os.environ.get("SEMANTIC_SCHOLAR_API_KEY")}


def setup_line():
    s = setup()
    on = [n for n, v in (("a contact address", s["mailto"]), ("an OpenAlex key", s["openalex_key"]),
                         ("a Semantic Scholar key", s["s2_key"])) if v]
    return "setup: " + (", ".join(on) + ", from the environment" if on else "none (no key, no contact address)")


MAX_BYTES = 256 * 2**20  # the most one answer may carry; a copy of a work is far smaller


class _WebOnly(urllib.request.HTTPRedirectHandler):
    """A redirect is followed only to another http or https address, never to a file or ftp one."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme.lower() not in ("http", "https"):
            raise urllib.error.HTTPError(newurl, code, "a redirect away from http(s) is not followed", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_WebOnly)


def http_get(url, headers):
    """One GET: (status, body); status 0 when nothing answered.  The selftest replaces FETCH."""
    if urllib.parse.urlsplit(url).scheme.lower() not in ("http", "https"):
        return 0, b"not an http or https address, so nothing is fetched"
    host = urllib.parse.urlsplit(url).netloc
    gap = 3.1 if "arxiv" in host else 1.1  # arXiv asks for three seconds between calls
    for attempt in (1, 2):  # one more try, after a pause, where the interface was busy or silent
        wait = (gap if attempt == 1 else 3 * gap) - (time.monotonic() - _last_call.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        _last_call[host] = time.monotonic()
        deadline = time.monotonic() + _TIMEOUT[0]  # for the whole answer: a socket's timeout bounds one read only
        try:
            with _OPENER.open(urllib.request.Request(url, headers=headers), timeout=_TIMEOUT[0]) as r:
                chunks, got = [], 0
                while got <= MAX_BYTES:
                    if time.monotonic() > deadline:
                        raise TimeoutError(f"the answer took longer than {_TIMEOUT[0]} s")
                    chunk = r.read1(min(1 << 16, MAX_BYTES + 1 - got))  # what one read brings, not a full block
                    if not chunk:
                        break
                    chunks.append(chunk)
                    got += len(chunk)
                body = b"".join(chunks)
                if len(body) > MAX_BYTES:
                    return 0, f"the answer runs past {MAX_BYTES // 2**20} MiB; nothing is kept".encode()
                if r.length:  # fewer bytes than the answer announced
                    raise http.client.IncompleteRead(body, r.length)
                return r.status, body
        except urllib.error.HTTPError as e:
            status, body = e.code, b""
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError, ValueError) as e:
            status, body = 0, str(e).encode()
        if status not in (0, 429, 503):
            break
    return status, body


FETCH = http_get


def silence(status, body):
    """Why nothing answered, where the call says: a status of 0 carries its reason as the body."""
    return f" — {body.decode('utf-8', 'replace')[:200]}" if status == 0 and body else ""


def get(url, params=None, accept=None, extra=None):
    s = setup()
    if params:
        url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    headers = {"User-Agent": "research-kit library (python-urllib)" + (f" (mailto:{s['mailto']})" if s["mailto"] else "")}
    if accept:
        headers["Accept"] = accept
    headers.update(extra or {})
    status, body = FETCH(url, headers)
    _CALLS[0] += 1
    _CALLS[1] += bool(status)
    return status, body


_CALLS = [0, 0]  # the calls one online command made, and how many of them anything answered


def initials(given):
    return "-".join("".join(w[0].upper() + "." for w in re.split(r"[\s.]+", part) if w) for part in str(given).split("-") if part)


def name_of(family, given):
    """`Surname, I.`, the form a card's authors take."""
    family, given = str(family or "").strip(), str(given or "").strip()
    return f"{family}, {initials(given)}" if family and given else family or given


def split_name(full):
    """`Given Names Surname` as (surname, given): the last word, with the particles before it."""
    full = str(full or "").strip()
    if "," in full:
        fam, _, giv = full.partition(",")
        return fam.strip(), giv.strip()
    words = full.split()
    if len(words) < 2:
        return full, ""
    i = len(words) - 1
    while i > 1 and words[i - 1].lower() in PARTICLES:
        i -= 1
    return " ".join(words[i:]), " ".join(words[:i])


def _first(v):
    return (v[0] if v else None) if isinstance(v, list) else v


def clean(text):
    """A resolver's string without its markup: tags dropped, entities read (twice: some arrive escaped twice)."""
    if not text:
        return None
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(html.unescape(str(text))))).strip() or None


def _csl(item, origin):
    """A candidate from a CSL-shaped answer: DOI content negotiation and Crossref's items."""
    years = []  # a record may carry the year it went online and the year of its printed issue: both are its years
    for f in ("issued", "published-print", "published", "published-online"):
        parts = (item.get(f) or {}).get("date-parts") or [[None]]
        if parts and parts[0] and parts[0][0] and int(parts[0][0]) not in years:
            years.append(int(parts[0][0]))
    year = years[0] if years else None
    authors = [a.get("literal") or a.get("name") or name_of(a.get("family"), a.get("given"))
               for a in item.get("author") or item.get("editor") or []]
    return {"from": origin, "kind": TYPE_KINDS.get(item.get("type")), "title": clean(_first(item.get("title"))),
            "authors": [a for a in authors if a], "year": year, "years": years,
            "venue": clean(_first(item.get("container-title")) or item.get("publisher")),
            "doi": item.get("DOI"), "isbn": _first(item.get("ISBN")), "score": item.get("score")}


def at_doi(doi):
    status, body = get("https://doi.org/" + urllib.parse.quote(doi, safe="/()"), accept="application/vnd.citationstyles.csl+json")
    if status != 200:
        return [], f"doi: no answer for {doi} (status {status})"
    try:
        return [dict(_csl(json.loads(body), "doi"), doi=doi)], "doi: 1 answer"
    except ValueError:
        return [], f"doi: the answer for {doi} is not the citation form asked for"


def at_arxiv(ident):
    status, body = get("https://export.arxiv.org/api/query", {"id_list": ident})
    if status != 200:
        return [], f"arxiv: no answer for {ident} (status {status})"
    ns = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
    try:
        entries = ET.fromstring(body).findall("a:entry", ns)
    except ET.ParseError:
        return [], "arxiv: the answer is not a feed"
    out = []
    for e in entries:
        title = e.findtext("a:title", None, ns)
        if not title or not e.findtext("a:published", None, ns):
            continue
        names = [split_name(re.sub(r"\s+", " ", n.text or "").strip()) for n in e.findall("a:author/a:name", ns)]
        out.append({"from": "arxiv", "kind": "preprint", "title": re.sub(r"\s+", " ", title).strip(),
                    "authors": [name_of(f, g) for f, g in names], "year": int(e.findtext("a:published", "", ns)[:4]),
                    "years": sorted({int(e.findtext("a:published", "", ns)[:4]), int((e.findtext("a:updated", "", ns) or e.findtext("a:published", "", ns))[:4])}),
                    "venue": e.findtext("x:journal_ref", None, ns) or "arXiv", "arxiv": norm_ident("arxiv", ident),
                    "doi": e.findtext("x:doi", None, ns)})
    return out, f"arxiv: {len(out)} answer(s)"


def at_crossref(entry, title):
    status, body = get("https://api.crossref.org/works", {
        "query.bibliographic": entry, "rows": 3, "mailto": setup()["mailto"],
        "select": "DOI,title,author,editor,issued,published-print,published-online,container-title,publisher,type,ISBN,score"})
    if status != 200:
        return [], f"crossref: no answer (status {status})"
    try:
        items = json.loads(body)["message"]["items"]
    except (ValueError, KeyError):
        return [], "crossref: the answer is not a list of works"
    return [_csl(i, "crossref") for i in items], f"crossref: {len(items)} answer(s)"


def at_openalex(entry, title):
    s = setup()
    status, body = get("https://api.openalex.org/works", {
        "filter": "title.search:" + re.sub(r"[^\w\s-]", " ", title) if title else None, "search": None if title else entry,
        "per-page": 3, "mailto": s["mailto"], "api_key": s["openalex_key"],
        "select": "id,doi,title,publication_year,authorships,primary_location,locations,type"})
    if status != 200:
        return [], f"openalex: no answer (status {status})"
    try:
        items = json.loads(body)["results"]
    except (ValueError, KeyError):
        return [], "openalex: the answer is not a list of works"
    out = [_openalex(i) for i in items]
    return out, f"openalex: {len(out)} answer(s), by {'title' if title else 'the whole entry'}"


def _openalex(i):
    arx = None
    for loc in i.get("locations") or []:
        m = re.search(r"arxiv\.org/abs/" + ARXIV_ID, str(loc.get("landing_page_url") or ""))
        if m:
            arx = m.group(1)
    names = [split_name(a.get("author", {}).get("display_name")) for a in i.get("authorships") or []]
    return {"from": "openalex", "kind": TYPE_KINDS.get(i.get("type")), "title": clean(i.get("title")),
            "authors": [name_of(f, g) for f, g in names], "year": i.get("publication_year"),
            "venue": ((i.get("primary_location") or {}).get("source") or {}).get("display_name"),
            "doi": norm_ident("doi", i["doi"]) if i.get("doi") else None, "arxiv": arx,
            "openalex": norm_ident("openalex", i["id"]) if i.get("id") else None}


def at_openalex_id(ident):
    s = setup()
    status, body = get("https://api.openalex.org/works/" + urllib.parse.quote(ident), {
        "mailto": s["mailto"], "api_key": s["openalex_key"],
        "select": "id,doi,title,publication_year,authorships,primary_location,locations,type"})
    if status != 200:
        return [], f"openalex: no answer for {ident} (status {status})"
    try:
        return [_openalex(json.loads(body))], "openalex: 1 answer, by identifier"
    except (ValueError, KeyError, AttributeError):
        return [], "openalex: the answer is not a work"


def at_zbmath(entry, title):
    status, body = get("https://api.zbmath.org/v1/document/_search", {"search_string": title or entry, "results_per_page": 3})
    if status != 200:
        return [], f"zbmath: no answer (status {status})"
    try:
        items = json.loads(body).get("result") or []
    except ValueError:
        return [], "zbmath: the answer is not a list of works"
    out = []
    for i in items:
        links = {ln.get("type"): ln.get("identifier") for ln in i.get("links") or []}
        names = [split_name(a.get("name")) for a in (i.get("contributors") or {}).get("authors") or []]
        series = ((i.get("source") or {}).get("series") or [{}])[0]
        code = (i.get("document_type") or {}).get("code")
        out.append({"from": "zbmath", "kind": {"j": "article", "b": "book", "a": "chapter"}.get(code),
                    "title": (i.get("title") or {}).get("title"), "authors": [name_of(f, g) for f, g in names],
                    "year": int(i["year"]) if str(i.get("year") or "").isdigit() else None,
                    "venue": series.get("title") or (i.get("source") or {}).get("source"),
                    "doi": links.get("doi"), "arxiv": links.get("arxiv"), "zbmath": i.get("identifier") or None})
    return out, f"zbmath: {len(out)} answer(s)"


def at_semantic_scholar(entry, title):
    key = setup()["s2_key"]
    status, body = get("https://api.semanticscholar.org/graph/v1/paper/search", {
        "query": title or entry, "limit": 3, "fields": "title,authors,year,venue,externalIds,publicationTypes"},
        extra={"x-api-key": key} if key else None)
    if status != 200:
        return [], f"semantic-scholar: no answer (status {status})" + ("" if key else "; it refuses most calls made with no key")
    try:
        items = json.loads(body).get("data") or []
    except ValueError:
        return [], "semantic-scholar: the answer is not a list of works"
    out = []
    for i in items:
        ids = i.get("externalIds") or {}
        names = [split_name(a.get("name")) for a in i.get("authors") or []]
        out.append({"from": "semantic-scholar", "kind": None, "title": i.get("title"),
                    "authors": [name_of(f, g) for f, g in names], "year": i.get("year"), "venue": i.get("venue") or None,
                    "doi": ids.get("DOI"), "arxiv": ids.get("ArXiv")})
    return out, f"semantic-scholar: {len(out)} answer(s)"


SEARCHERS = {"crossref": at_crossref, "openalex": at_openalex, "zbmath": at_zbmath, "semantic-scholar": at_semantic_scholar}


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", fold(text)).strip()


def title_match(title, text):
    """How well `title` reads inside `text`, 0 to 1: 1 when it stands there, else the best window's likeness."""
    a, b = norm(title), norm(text)
    if not a or not b:
        return 0.0
    if re.search(rf"(?<!\w){re.escape(a)}(?!\w)", b) or (len(b.split()) >= 3 and re.search(rf"(?<!\w){re.escape(b)}(?!\w)", a)):
        return 1.0
    words, n, best = b.split(), len(a.split()), 0.0
    for i in range(max(1, len(words) - n + 2)):
        for m in (n - 1, n, n + 1):
            if m > 0:
                best = max(best, SequenceMatcher(None, a, " ".join(words[i:i + m])).ratio())
    return best


ROMAN = {r: n for n, r in enumerate(("", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii",
                                     "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx"))}
NUMBERED = {"part", "vol", "volume", "book", "chapter", "series", "no", "number"}


def numerals(words):
    """The part or volume numbers a normalized title carries, in order: Arabic, and Roman where a Roman
    numeral is a number (the title's last word, or after part, volume, book …), never a stray "i" or "x"."""
    ws, out = words.split(), []
    for k, w in enumerate(ws):
        if w.isdigit():
            out.append(int("".join(str(unicodedata.digit(ch)) for ch in w)))
        elif w in ROMAN and w and (k == len(ws) - 1 or (k and ws[k - 1] in NUMBERED)):
            out.append(ROMAN[w])
    return out


def title_same(a, b):
    """How alike two whole titles are, 0 to 1: a short title standing inside a longer one is not that title,
    though a title of four words or more that the other continues with a subtitle is."""
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    short, long_ = sorted((a, b), key=len)
    if len(short.split()) >= 4 and long_.startswith(short + " "):
        return 0.9
    na, nb = numerals(a), numerals(b)
    if na and nb and na != nb:  # "… graphs I" and "… graphs II", "volume 1" and "volume 2": two works
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def identity(cand, entry, title=None):
    """The check a candidate passes before it is accepted: its title, its first author's surname and its
    year, each against the entry.  Where the entry's title is known the two titles are compared whole;
    where it is not, the candidate's title is looked for inside the entry."""
    like = title_same(cand.get("title") or "", title) if title else title_match(cand.get("title") or "", entry)
    sur = norm(surname(cand["authors"][0])) if cand.get("authors") else ""
    words = f" {norm(entry)} "
    ok_sur = bool(sur) and f" {sur} " in words
    seen = [y for y in cand.get("years") or ([cand["year"]] if cand.get("year") else []) if year_in(y, words)]
    return {"title": round(like, 2), "surname": ok_sur, "year": bool(seen), "year_seen": seen[0] if seen else None,
            "same_work": like >= 0.85 and ok_sur, "pass": like >= 0.85 and ok_sur and bool(seen)}


def entry_title(entry):
    """The title of a reference entry: the `.bib` field where the entry is one, else read from its line (`guess_title`); None for one
    word, which is matched in the whole line."""
    if "title" in entry:
        return entry["title"] if len(entry["title"].split()) >= 2 else None
    return guess_title(entry["entry"])


def guess_title(entry):
    """The title of an entry written `Authors (Year). Title. Venue …`: the emphasized span where the title
    is set in one, else the first sentence after the year; None where the entry is not written so."""
    m = re.search(ENTRY_DATE + r"\.\s+\*([^*]+)\*", entry) or \
        re.search(ENTRY_DATE + r"\.\s+(.+?)(?:(?<=[.?!])\s|$)", entry.replace("*", ""))
    title = m.group(1).strip().rstrip(".") if m else ""
    return title if len(title.split()) >= 2 else None


def ties(cards, entry, internal=False):
    """The registered cards an entry agrees with: the card's title against the entry's, the card's first
    author's surname and the card's year each found in the entry.  Offline: the same check a candidate passes."""
    text = entry["entry"].replace("*", "")
    words, title = f" {norm(text)} ", entry_title(entry)
    out = []
    for c in cards.values():
        if c["state"] != "registered" or (c["file"] and not internal):
            continue
        if (c["year"] or entry.get("year")) and not (c["year"] and year_in(c["year"], words)):
            continue  # an entry with no year yet (n.d., in press) ties only a card with none
        sur = norm(surname(c["authors"][0])) if c["authors"] else ""
        if not sur or f" {sur} " not in words:
            continue
        like = title_same(c["title"] or "", title) if title else title_match(c["title"] or "", text)
        if like >= 0.85:
            out.append(c.key)
    return out


def nearest_miss(cards, entry):
    """Of an entry no card agrees with, the registered card nearest it and what of title, first author and
    year disagreed, as a clause; a year the card's venue names that stands in the entry is said, the mark of a
    card typed from its preprint.  Only a card agreeing on the first author or the year is weighed, so the
    titles compared are few and a check over many cards and failing entries stays quick; None where none of
    those agrees on the title or the first author."""
    text = entry["entry"].replace("*", "")
    words, title = f" {norm(text)} ", entry_title(entry)
    best = None
    for c in cards.values():
        if c["state"] != "registered" or c["file"]:
            continue
        sur = norm(surname(c["authors"][0])) if c["authors"] else ""
        agree = {"first author": bool(sur) and f" {sur} " in words,
                 "year": bool(c["year"]) and year_in(c["year"], words) if (c["year"] or entry.get("year")) else True}
        if not agree["first author"] and not agree["year"]:
            continue
        like = title_same(c["title"] or "", title) if title else title_match(c["title"] or "", text)
        agree = {"title": like >= 0.85, **agree}
        rank = (agree["title"] + agree["first author"], agree["year"], like)
        if (agree["title"] or agree["first author"]) and (best is None or rank > best[0]):
            best = (rank, c, agree)
    if best is None:
        return None
    _, c, agree = best
    off = [k for k, v in agree.items() if not v]
    said = f"the nearest card, {c.key}, disagrees on {' and '.join(off)}"
    if "year" in off:
        said += f" (the card's {c['year'] or 'none'}"
        y = str(entry.get("year") or "")
        said += f"; its venue names {y}, the entry's: a year typed from a preprint?)" \
            if y and y != str(c["year"]) and re.search(rf"(?<![\d-]){y}(?![\d-])", str(c["venue"] or "")) else ")"
    return said


def tied_entries(cfg, cards):
    """Every reference entry with the keys it is tied to."""
    return [dict(e, keys=ties(cards, e)) for e in reference_entries(cfg)]


def idents_in(entry):
    arx = re.search(r"arxiv[: ]\s*" + ARXIV_ID, entry, re.I)
    doi = re.search(r"\b(10\.\d{4,9}/[^\s;,]+)", entry)
    d = doi.group(1).rstrip(".") if doi else None
    if d and d.endswith(")") and d.count("(") < d.count(")"):
        d = d[:-1]
    return (norm_ident("arxiv", arx.group(1)) if arx else None), d


_META = re.compile(r"<meta\s+[^>]*?(?:name|property)\s*=\s*[\"']([^\"']+)[\"'][^>]*?content\s*=\s*[\"']([^\"']*)[\"']|"
                   r"<meta\s+[^>]*?content\s*=\s*[\"']([^\"']*)[\"'][^>]*?(?:name|property)\s*=\s*[\"']([^\"']+)[\"']", re.I | re.S)


def page_metadata(text):
    """The citation, Dublin Core and Open Graph metadata of a page, each name to its values in order."""
    out = defaultdict(list)
    for m in _META.finditer(text):
        name, content = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        out[name.strip().lower()].append(html.unescape(content.strip()))
    t = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    if t:
        out["title"].append(html.unescape(re.sub(r"\s+", " ", t.group(1)).strip()))
    return out


def at_url(url):
    """A candidate from a web address: a repository through its forge's API, any other page through its
    citation metadata (Highwire `citation_*`, Dublin Core, Open Graph, the title element)."""
    m = re.match(r"https?://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?/?(?:[#?].*)?$", url)
    if m:
        status, body = get(f"https://api.github.com/repos/{m.group(1)}/{m.group(2)}", accept="application/vnd.github+json")
        if status != 200:
            return [], f"github: no answer for {m.group(1)}/{m.group(2)} (status {status})"
        try:
            d = json.loads(body)
            full = d["full_name"]
        except (ValueError, KeyError, TypeError):
            return [], "github: the answer is not a repository"
        year = int(str(d.get("created_at") or "")[:4] or 0) or None
        return [{"from": "github", "kind": "repository", "title": full, "authors": [str((d.get("owner") or {}).get("login") or m.group(1))],
                 "year": year, "years": [year] if year else [], "venue": "GitHub", "url": d.get("html_url") or url,
                 "description": d.get("description"), "license": (d.get("license") or {}).get("spdx_id"),
                 "pushed": str(d.get("pushed_at") or "")[:10] or None}], "github: 1 answer"
    status, body = get(url, accept="text/html,application/xhtml+xml")
    if status != 200:
        return [], f"web: no answer for {url} (status {status})"
    meta = page_metadata(body.decode("utf-8", "replace"))

    def first(*names):
        for n in names:
            if meta.get(n):
                return meta[n][0]
        return None

    title = first("citation_title", "dc.title", "dcterms.title", "og:title", "twitter:title", "title")
    if not title:
        return [], f"web: {url} names no title"
    authors = meta.get("citation_author") or meta.get("dc.creator") or meta.get("dcterms.creator") or meta.get("author") or []
    authors = [name_of(*split_name(x)) if "," not in x else x.strip() for x in authors if x.strip()]
    date = first("citation_publication_date", "citation_date", "citation_online_date", "dc.date", "dcterms.date",
                 "dcterms.issued", "article:published_time", "date") or ""
    ym = re.search(r"(\d{4})", date)
    year = int(ym.group(1)) if ym else None
    venue = first("citation_journal_title", "citation_conference_title", "citation_publisher", "dc.publisher", "og:site_name")
    doi, arx = first("citation_doi", "dc.identifier.doi"), first("citation_arxiv_id")
    kind = "article" if doi or first("citation_journal_title") else "preprint" if arx else "web"
    return [{"from": "web", "kind": kind, "title": re.sub(r"\s+", " ", title), "authors": authors, "year": year,
             "years": [year] if year else [], "venue": venue, "url": url,
             "doi": norm_ident("doi", doi) if doi else None, "arxiv": norm_ident("arxiv", arx) if arx else None}], "web: 1 answer"


def candidates_for(a):
    """Every candidate the resolvers answer for the entry, with the line each resolver's call earned.
    An identifier is resolved where it lives; a free-text entry goes to the search interfaces in
    order, the next one asked only while no candidate has passed the check."""
    url = getattr(a, "url", None)
    if not url and re.match(r"https?://\S+$", (a.entry or "").strip()):
        url = a.entry.strip()
    entry = (a.entry or "").replace("*", "")
    if not entry and not url:
        raise Refused("resolve takes a reference entry, or --url")
    title = a.title or guess_title(entry)
    arx, doi = idents_in(entry)
    arx, doi = (norm_ident("arxiv", a.arxiv) if a.arxiv else arx), (norm_ident("doi", a.doi) if a.doi else doi)
    cands, log = [], []

    def take(found, line):
        log.append(line)
        for c in found:
            c["check"] = identity(c, entry, title)
            if url and c["from"] in ("github", "web") and entry.strip() in ("", url):
                # the address IS the entry: the page's own fields are the candidate, and the check is that it has a title
                c["check"].update({"pass": bool(c.get("title")), "title": 1.0 if c.get("title") else 0.0})
            cands.append(c)

    if url:
        take(*at_url(url))
        if any(c["check"]["pass"] for c in cands):
            return cands, log
    if a.at:
        if a.at not in SEARCHERS:
            raise Refused(f"--at {a.at!r} is not one of {ADAPTERS}")
        take(*SEARCHERS[a.at](entry, title))
        return cands, log
    if arx:
        take(*at_arxiv(arx))
    if doi:
        take(*at_doi(doi))
    if a.openalex:
        take(*at_openalex_id(norm_ident("openalex", a.openalex)))
    for name in DEFAULT_ORDER:
        if any(c["check"]["pass"] for c in cands) or (a.pick and cands):
            break
        take(*SEARCHERS[name](entry, title))
    return cands, log


def cand_line(n, c):
    k = c["check"]
    ids = " ".join(f"{f}:{c[f]}" for f in IDENTS if c.get(f))
    return (f"{n}. {'PASS' if k['pass'] else 'FAIL'}  {c['from']}  {label(c)}  {ids}  "
            f"[title {k['title']:.2f}, surname {'yes' if k['surname'] else 'no'}, year {'yes' if k['year'] else 'no'}]")


def cmd_resolve(cfg, cards, a, today):
    cands, log = candidates_for(a)
    lines = [setup_line(), f"entry: {a.entry}"] + log + [cand_line(n, c) for n, c in enumerate(cands, 1)]
    passing = [c for c in cands if c["check"]["pass"]]
    if a.override and not a.pick:
        raise Refused("--override takes a candidate by --pick N: it writes over that one's failed identity check")
    if a.pick:
        if not 1 <= a.pick <= len(cands):
            raise Refused(f"--pick {a.pick}: there are {len(cands)} candidate(s)")
        chosen = cands[a.pick - 1]
        if not chosen["check"]["pass"] and not a.override:
            raise Refused(f"candidate {a.pick} fails the identity check; taking it needs --override with the reason")
    else:
        chosen = passing[0] if passing else None
    if chosen is None:
        lines.append("no candidate passes the identity check; nothing is written")
        return [], lines, False
    if not a.register:
        lines.append(f"candidate {cands.index(chosen) + 1} passes; --register writes its card")
        return [], lines, True
    ids = {f: chosen.get(f) for f in IDENTS}
    for c in cands:  # the same work at another interface lends its identifiers, never its fields
        if c is not chosen and c["check"]["same_work"]:
            for f in IDENTS:
                ids[f] = ids[f] or c.get(f)
    ids = {f: norm_ident(f, v) if v else None for f, v in ids.items()}
    for c in cards.values():
        for f, v in ids.items():
            if v and c[f] and str(c[f]).lower() == v.lower() and one_work(f, {"kind": a.kind or chosen.get("kind"), **ids}, c.fm):
                raise Refused(f"{f} {v} is already {c.key}")
    title_typed = a.title
    if "\ufffd" in str(chosen.get("title") or "") and not title_typed:
        title_typed = guess_title(a.entry)  # a record's damaged character is never written: the entry's title stands
        if not title_typed:
            raise Refused("the record's title carries a damaged character and the entry's title cannot be read off it; give --title")
    typed = {"title": title_typed, "authors": [x.strip() for x in a.author] if a.author else None,
             "year": int(a.year) if a.year else None, "venue": a.venue}
    fields, hand = {}, []
    if chosen["check"].get("year_seen") and chosen["check"]["year_seen"] != chosen.get("year"):
        lines.append(f"year: the record carries {' and '.join(map(str, chosen['years']))}; the entry's {chosen['check']['year_seen']} is written")
        chosen = dict(chosen, year=chosen["check"]["year_seen"])
    for f, v in typed.items():  # a field typed by the hand is never written over: the difference is printed
        fields[f] = chosen.get(f) if v is None else v
        if v is not None and v != chosen.get(f):
            hand.append(f)
            lines.append(f"{f} is kept as typed — typed {v!r}, {chosen['from']} {chosen.get(f)!r}")
    kind = a.kind or chosen.get("kind")
    if kind not in cfg.kinds:
        raise Refused(f"the resolver names no kind the library has; give --kind, one of {cfg.kinds}")
    if kind in cfg.internal_kinds:
        raise Refused(f"the resolver names the kind {kind}, which is internal here (a card of that kind stands for a file "
                      "of the project): give --kind with the work's kind")
    if not fields["title"]:
        raise Refused("the candidate has no title; give --title")
    key = a.key or make_key(cards, fields["authors"] or [], fields["year"], fields["title"])
    if not KEY_RE.match(key):
        raise Refused(f"key {key!r} is not lowercase letters, digits and hyphens")
    if key in cards or (cfg.cards / f"{key}.md").exists():
        raise Refused(f"key {key} is taken")
    if a.kind and a.kind != chosen.get("kind"):
        hand.append("kind")
    fm = {"key": key, "state": "registered", "excluded": None, "kind": kind, "title": fields["title"],
          "authors": fields["authors"] or [], "year": fields["year"], "venue": fields["venue"], **ids, "url": chosen.get("url"),
          "metadata": {"from": chosen["from"], "on": today, "typed": ", ".join(hand) or None},
          "verified": None if a.override else {"on": today, "by": chosen["from"]},
          "read": {"grade": "ungraded" if a.seed else "unread", "on": None, "what": None},
          "via": None, "copy": None, "related": [], "tags": a.tag or [], "seeded": bool(a.seed), "created": today}
    notes = list(a.note or [])
    if chosen["from"] == "github":
        notes.append(f"{today} — {chosen.get('description') or 'No description on the repository.'}"
                     + (f" Licence {chosen['license']}." if chosen.get("license") else "")
                     + (f" Last pushed {chosen['pushed']}." if chosen.get("pushed") else ""))
    if a.override:
        notes.append(f"{today} — Registered from a candidate that failed the identity check "
                     f"(title {chosen['check']['title']:.2f}, surname {'yes' if chosen['check']['surname'] else 'no'}, "
                     f"year {'yes' if chosen['check']['year'] else 'no'}): {a.override}")
    card = Card(cfg.cards / f"{key}.md", fm, body_of("\n\n".join(notes)))
    write_card(cfg, card)
    lines.append(f"registered {key}"
                 + (f"; typed by hand and not taken from the resolver: {', '.join(hand)}" if hand else ""))
    return [card], lines, True


def download(url):
    """One file by its address, with the time a large file needs: (status, bytes)."""
    _TIMEOUT[0] = 300
    try:
        return get(url)
    finally:
        _TIMEOUT[0] = 25


def arxiv_version(ident):
    """The latest version of an arXiv work, read off the address its own record gives."""
    status, body = get("https://export.arxiv.org/api/query", {"id_list": ident})
    m = re.search(rb"<id>\s*https?://arxiv\.org/abs/[^<\s]*?v(\d+)\s*</id>", body or b"") if status == 200 else None
    return f"v{int(m.group(1))}" if m else None


def addresses(c, a):
    """Where a copy of the work may be fetched, in order, each with the version it names: an address
    given on the command line; arXiv's source and then its PDF (the PDF alone with --pdf); the card's own
    address; and, only under the optional contact address, the open-access location Unpaywall names."""
    if a.url:
        return [(a.url, a.version)], []
    out, lines = [], []
    if c["arxiv"]:
        v = arxiv_version(c["arxiv"])
        if v is None:
            lines.append(f"arxiv: no version read for {c['arxiv']}; the latest is fetched and its version left unrecorded")
        vid = f"{c['arxiv']}{v or ''}"
        out += ([] if a.pdf else [(f"https://arxiv.org/e-print/{vid}", v)]) + [(f"https://arxiv.org/pdf/{vid}", v)]
    if c["url"]:
        out.append((str(c["url"]), a.version))
    if c["doi"] and setup()["mailto"]:
        status, body = get("https://api.unpaywall.org/v2/" + urllib.parse.quote(str(c["doi"]), safe="/()"), {"email": setup()["mailto"]})
        try:
            loc = (json.loads(body).get("best_oa_location") or {}).get("url_for_pdf") if status == 200 else None
        except ValueError:
            loc = None
        lines.append(f"unpaywall: {'an open-access copy at ' + loc if loc else 'no open-access copy named'}")
        if loc:
            out.append((loc, a.version))
    return out, lines


def cmd_fetch(cfg, cards, a, today):
    """A copy fetched by the card's identifiers or from a given address, kept in the store with its hash,
    date, version and page count; a TeX source where arXiv has one, a PDF otherwise."""
    c = by_ref(cards, a.ref)
    lines = [setup_line()]
    if c["file"]:
        raise Refused(f"{c.key} is an internal document: its tracked file {c['file']} is its copy")
    if isinstance(c["copy"], dict) and not a.replace:
        raise Refused(f"{c.key} has a copy recorded ({c['copy']['path']}); --replace fetches another in its place")
    tries, more = addresses(c, a)
    lines += more
    if not tries:
        raise Refused(f"no address to fetch {c.key} from: the card has no arXiv identifier and no address"
                      + (", and no contact address is set for the open-access lookup of its DOI" if c["doi"] and not setup()["mailto"] else "")
                      + "; give --url, or take in a file obtained by hand with `library keep`")
    for url, version in tries:
        status, data = download(url)
        if status != 200:
            lines.append(f"{url}: no answer (status {status}){silence(status, data)}")
            continue
        form = form_of(data, urllib.parse.urlsplit(url).path)
        if form == "page" or (form == "text" and not a.url):
            lines.append(f"{url}: answered a page, not a file")
            continue
        if form == "source" and not tex_files(data):
            lines.append(f"{url}: a source with no TeX file in it")
            continue
        form, n, has = store_copy(cfg, c, data, urllib.parse.urlsplit(url).path, today, url, version)
        lines.append(copy_line(c, form, n, has) + (f"; version {version}" if version else ""))
        return [c], lines, True
    lines.append(f"nothing fetched for {c.key}; nothing is written")
    return [], lines, False


def cmd_restore(cfg, cards, a, today):
    """Every recorded copy the store has lost, fetched again from the address its card records and
    checked against the recorded hash — the case of a reinstalled machine.  A copy obtained by hand has
    no address and is named as needing a backup; an address that now answers other bytes writes nothing."""
    lines, ok = [setup_line()], True
    want = [by_ref(cards, r) for r in a.refs] or [c for _, c in sorted(cards.items()) if isinstance(c["copy"], dict)]
    tally = Counter()
    for c in want:
        cp, f = c["copy"], copy_file(cfg, c)
        if not isinstance(cp, dict) or f is None:
            lines.append(f"{c.key}: no copy is recorded")
            continue
        if f.is_file():
            if file_sha256(f) != cp["sha256"]:
                lines.append(f"{c.key}: on disk and NOT matching its recorded hash")
                ok = False
            else:
                tally["on disk"] += 1
                read_units(cfg, c)
                keep_held()
            continue
        if not cp.get("from"):
            lines.append(f"{c.key}: obtained by hand, no address to fetch it from ({cp['path']}); "
                         + (f"it is tracked under {cfg.kept_name}: restore it from version control" if cfg.kept else "NEEDS A BACKUP"))
            tally["by hand and lost"] += 1
            continue
        status, data = download(str(cp["from"]))
        if status != 200:
            lines.append(f"{c.key}: {cp['from']} did not answer (status {status}){silence(status, data)}")
            ok = False
        elif hashlib.sha256(data).hexdigest() != cp["sha256"]:
            lines.append(f"{c.key}: {cp['from']} now answers other bytes than the recorded hash; nothing is written — "
                         f"`library fetch {c.key} --replace` records what it answers today")
            ok = False
        elif not any(h and f.resolve().is_relative_to(h.resolve()) for h in (cfg.store, cfg.kept)):
            lines.append(f"{c.key}: its recorded path {cp['path']} is outside the store and the kept directory; nothing is written")
            ok = False
        else:
            if _HOLD[0]:
                batch_hold(cfg, f.parent)
            make_dirs(f.parent)
            hold_file(f)
            f.write_bytes(data)
            form, units, _ = extract_units(cfg, f)
            write_text(cfg, c.key, units, form)
            keep_held(restored=tally["restored"] + 1)
            lines.append(f"{c.key}: restored from {cp['from']}")
            tally["restored"] += 1
    lines.append("restore: " + (", ".join(f"{n} {k}" for k, n in tally.items()) or "nothing to do"))
    return [], lines, ok


# --- the watch: what is new since it last looked -----------------------------------
# A check and not a schedule.  It keeps what it has seen and no clock: a run right after a run
# reports nothing and changes no file, and when it runs is the business of whoever runs it.

WATCH_KINDS = ("citing", "related", "arxiv", "github")
WATCH_FIELDS = ("name", "kind", "card", "query", "since", "why", "openalex", "seen")
CAND_FIELDS = ("ids", "title", "authors", "date", "surfaced", "watch", "why", "state", "reason")
CAND_STATES = ("proposed", "excluded")
WINDOW = 200  # the newest works one look takes in
TITLES = 25   # the hits whose title is fetched one by one in a run, where an interface names a work by identifier alone
WATCH_HEAD = ("# The library's watches and what each has already seen.  Written by `library watch`;\n"
              "# a watch is added and dropped by the command, and its `seen` list is the tool's alone.")
CAND_HEAD = ("# Works a watch surfaced, not yet registered.  Written by `library watch` and `library candidates`;\n"
             "# a candidate registered as a card leaves this file, one set aside keeps its reason and is never proposed again.")


def toml_tables(head, table, rows, order):
    """A list of flat tables as TOML: a string, or a list of strings one to a line."""
    out = [head, ""]
    for r in rows:
        out.append(f"[[{table}]]")
        for k in order:
            v = r.get(k)
            if isinstance(v, list):
                out += [f"{k} = ["] + [f"  {json.dumps(str(x), ensure_ascii=False)}," for x in v] + ["]"] if v else [f"{k} = []"]
            elif v is not None:
                out.append(f"{k} = {json.dumps(str(v), ensure_ascii=False)}")
        out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def load_watch(cfg):
    """The watches and the candidates, each a list of tables; a file that is not there is an empty list."""
    def rows(path, table):
        if not path.is_file():
            return []
        try:
            return [dict(r) for r in tomllib.loads(path.read_text(encoding="utf-8")).get(table, [])]
        except (tomllib.TOMLDecodeError, TypeError, ValueError) as e:
            raise Refused(f"{rel(cfg, path)} does not parse: {e}")
    return rows(cfg.watch_file, "watch"), rows(cfg.cand_file, "candidate")


def save_watch(cfg, watches=None, cands=None):
    """Each file written only where its text changed, so a run that found nothing touches nothing."""
    for path, text in ((cfg.watch_file, None if watches is None else toml_tables(WATCH_HEAD, "watch", watches, WATCH_FIELDS)),
                       (cfg.cand_file, None if cands is None else toml_tables(CAND_HEAD, "candidate", cands, CAND_FIELDS))):
        if text is not None and (not path.is_file() or path.read_text(encoding="utf-8") != text):
            make_dirs(path.parent)
            write_whole(path, text)


def work_ids(doi=None, arxiv=None, openalex=None, github=None):
    """The names one work goes by, as the watch compares them; an arXiv DOI is also its arXiv identifier."""
    ids = []
    if doi:
        d = norm_ident("doi", doi).lower()
        ids.append("doi:" + d)
        m = re.match(r"10\.48550/arxiv\.(.+)$", d)
        arxiv = arxiv or (m.group(1) if m else None)
    if arxiv:
        ids.append("arxiv:" + norm_ident("arxiv", arxiv).lower())
    if openalex:
        ids.append("openalex:" + norm_ident("openalex", openalex).upper())
    if github:
        ids.append("github:" + str(github).lower())
    return ids


def card_ids(cards):
    """Every name a card's work goes by: its identifiers, and the repository its address names."""
    known = set()
    for c in cards.values():
        known.update(work_ids(doi=c["doi"], arxiv=c["arxiv"], openalex=c["openalex"]))
        m = re.search(r"github\.com/([^/\s]+/[^/\s#?]+)", str(c["url"] or ""))
        if m:
            known.add("github:" + re.sub(r"\.git$", "", m.group(1)).lower())
    return known


def sync_candidates(cfg, cards):
    """A candidate that has become a card leaves the list."""
    if not cfg.cand_file.is_file():
        return
    _, cands = load_watch(cfg)
    known = card_ids(cards)
    save_watch(cfg, cands=[c for c in cands if not set(c.get("ids") or []) & known])


def _names(people):
    people = [x for x in people if x]
    return people[0] if len(people) == 1 else " & ".join(people) if len(people) == 2 else f"{people[0]} et al." if people else None


def _oa_hit(w):
    return {"ids": work_ids(doi=w.get("doi"), openalex=w.get("id")), "title": clean(w.get("title") or ""),
            "authors": _names([surname(name_of(*split_name((a.get("author") or {}).get("display_name") or "")))
                               for a in w.get("authorships") or [] if (a.get("author") or {}).get("display_name")]),
            "date": w.get("publication_date")}


def _oa(path, params):
    st = setup()
    status, body = get("https://api.openalex.org/" + path, dict(params, mailto=st["mailto"], api_key=st["openalex_key"]))
    try:
        return (json.loads(body) if status == 200 else None), status
    except ValueError:
        return None, status


def _oa_id(w, c):
    """The work's OpenAlex identifier: the card's, the one the watch found before, or one lookup by its DOI."""
    if c["openalex"] or w.get("openalex"):
        return norm_ident("openalex", c["openalex"] or w["openalex"])
    doi = c["doi"] or (f"10.48550/arXiv.{c['arxiv']}" if c["arxiv"] else None)
    if not doi:
        return None
    data, _ = _oa("works/doi:" + urllib.parse.quote(str(doi), safe="/()"), {"select": "id"})
    if data and data.get("id"):
        w["openalex"] = norm_ident("openalex", data["id"])
    return w.get("openalex")


def look_citing(cfg, cards, w):
    """The newest works citing the card's work: OpenAlex's citing filter, and the OpenCitations index
    where OpenAlex does not answer.  The index names a citing work by identifier alone."""
    c = cards[w["card"]]
    oid = _oa_id(w, c)
    if oid:
        data, status = _oa("works", {"filter": f"cites:{oid}", "sort": "publication_date:desc", "per-page": WINDOW,
                                     "select": "id,doi,title,publication_date,authorships"})
        if data is not None:
            return [_oa_hit(x) for x in data.get("results") or []], f"OpenAlex, {(data.get('meta') or {}).get('count')} citing in all"
    if not c["doi"]:
        return None, "OpenAlex did not answer, and the card has no DOI to ask the OpenCitations index with"
    status, body = get("https://api.opencitations.net/index/v2/citations/doi:" + urllib.parse.quote(str(c["doi"]), safe="/()"))
    try:
        rows = json.loads(body) if status == 200 else None
    except ValueError:
        rows = None
    if not isinstance(rows, list):
        return None, f"neither OpenAlex nor the OpenCitations index answered (status {status})"
    hits = []
    for r in rows:
        named = dict(t.split(":", 1) for t in str(r.get("citing") or "").split() if ":" in t)
        ids = work_ids(doi=named.get("doi"), arxiv=named.get("arxiv"), openalex=named.get("openalex"))
        if ids:
            hits.append({"ids": ids, "title": None, "authors": None, "date": r.get("creation") or None})
    hits.sort(key=lambda h: h["date"] or "", reverse=True)
    return hits[:WINDOW], f"the OpenCitations index, {len(rows)} citing in all"


def look_related(cfg, cards, w):
    """The works OpenAlex calls related to the card's work."""
    oid = _oa_id(w, cards[w["card"]])
    data, status = _oa("works/" + oid, {"select": "related_works"}) if oid else (None, 0)
    if data is None:
        return None, f"OpenAlex did not answer (status {status})" if oid else "the card has no identifier OpenAlex can be asked by"
    rel_ids = [norm_ident("openalex", x) for x in data.get("related_works") or []][:50]
    if not rel_ids:
        return [], "OpenAlex, no related work named"
    data, status = _oa("works", {"filter": "openalex:" + "|".join(rel_ids), "per-page": 50,
                                 "select": "id,doi,title,publication_date,authorships"})
    if data is None:
        return None, f"OpenAlex did not answer (status {status})"
    return [_oa_hit(x) for x in data.get("results") or []], "OpenAlex's related works"


def look_arxiv(cfg, cards, w):
    """The newest arXiv entries answering a query written in arXiv's own syntax."""
    status, body = get("https://export.arxiv.org/api/query", {"search_query": w["query"], "sortBy": "submittedDate",
                                                             "sortOrder": "descending", "max_results": 50})
    ns = {"a": "http://www.w3.org/2005/Atom"}
    try:
        entries = ET.fromstring(body).findall("a:entry", ns) if status == 200 else None
    except ET.ParseError:
        entries = None
    if entries is None:
        return None, f"arXiv did not answer (status {status})"
    hits = []
    for e in entries:
        ident, title = e.findtext("a:id", "", ns), e.findtext("a:title", None, ns)
        if "/abs/" not in ident or not title:
            continue
        names = [split_name(re.sub(r"\s+", " ", n.text or "").strip()) for n in e.findall("a:author/a:name", ns)]
        hits.append({"ids": work_ids(arxiv=ident.split("/abs/", 1)[1]), "title": re.sub(r"\s+", " ", title).strip(),
                     "authors": _names([surname(name_of(f, g)) for f, g in names]), "date": (e.findtext("a:published", "", ns) or "")[:10] or None})
    return hits, "arXiv"


def look_github(cfg, cards, w):
    """The repositories answering a query written in GitHub's search syntax, the most recently updated first."""
    status, body = get("https://api.github.com/search/repositories", {"q": w["query"], "sort": "updated", "order": "desc", "per_page": 50},
                       accept="application/vnd.github+json")
    try:
        items = json.loads(body).get("items") if status == 200 else None
    except (ValueError, AttributeError):
        items = None
    if items is None:
        return None, f"GitHub did not answer (status {status})"
    return [{"ids": work_ids(github=r["full_name"]), "title": r["full_name"] + (f" — {r['description']}" if r.get("description") else ""),
             "authors": None, "date": (r.get("created_at") or "")[:10] or None} for r in items if r.get("full_name")], "GitHub"


LOOKS = {"citing": look_citing, "related": look_related, "arxiv": look_arxiv, "github": look_github}


def name_hit(h):
    """The title and authors of a hit an interface named by identifier alone, asked where the identifier lives."""
    for i in h["ids"]:
        kind, _, v = i.partition(":")
        found, _ = at_doi(v) if kind == "doi" else at_arxiv(v) if kind == "arxiv" else ([], "")
        if found:
            h["title"] = found[0].get("title")
            h["authors"] = _names([surname(a) for a in found[0].get("authors") or []])
            return


def watch_why(w):
    return {"citing": f"cites {w.get('card')}", "related": f"related to {w.get('card')}",
            "arxiv": f"answers the arXiv query {w.get('query')}",
            "github": f"answers the GitHub query {w.get('query')}"}.get(w.get("kind"), f"of the unknown kind {w.get('kind')!r}")


def candidate_line(c):
    who = " — ".join(x for x in (c.get("authors"), c.get("date")) if x)
    return (f"{(c.get('ids') or ['?'])[0]} | {c.get('title') or '(title not fetched)'}" + (f" | {who}" if who else "")
            + f" | {c.get('surfaced')}, {c.get('watch')}: {c.get('why')}"
            + (f" | excluded: {c.get('reason')}" if c.get("state") == "excluded" else ""))


def cmd_watch(cfg, cards, a, today):
    """Run the watches, or with --add, --drop or --list keep them.  A run asks each watch's interface for
    the newest works, proposes the ones no run has seen and no card or candidate already names, and records
    what it saw; at a watch's first run a work dated before the watch's `since` is recorded and not proposed."""
    watches, cands = load_watch(cfg)
    by_name = {w.get("name"): w for w in watches}
    if a.add:
        given = [(k, v) for k, v in (("citing", a.citing), ("related", a.related), ("arxiv", a.arxiv), ("github", a.github)) if v]
        if len(given) != 1:
            raise Refused("a watch is one of --citing KEY, --related KEY, --arxiv QUERY, --github QUERY")
        if not KEY_RE.match(a.add) or a.add in by_name:
            raise Refused(f"watch name {a.add!r} is taken, or is not lowercase letters, digits and hyphens")
        kind, v = given[0]
        since = a.since or today
        if not ISO.match(since):
            raise Refused(f"--since {since!r} is not a date")
        w = {"name": a.add, "kind": kind, "since": since, "why": a.why}
        if kind in ("citing", "related"):
            c = by_ref(cards, v)
            if not (c["doi"] or c["arxiv"] or c["openalex"]):
                raise Refused(f"{c.key} has no DOI, arXiv or OpenAlex identifier: nothing can be asked what cites it")
            w["card"] = c.key
        else:
            w["query"] = v
        save_watch(cfg, watches=watches + [w])
        return [], [f"watching {a.add}: {watch_why(w)}; a work dated before {since} is recorded at the first run and not proposed"], True
    if a.drop:
        if a.drop not in by_name:
            raise Refused(f"no watch named {a.drop}")
        save_watch(cfg, watches=[w for w in watches if w.get("name") != a.drop])
        return [], [f"dropped {a.drop}; what it surfaced stays among the candidates"], True
    if a.list:
        lines = [f"{w.get('name')} | {watch_why(w)} | since {w.get('since')} | "
                 + (f"{len(w['seen'])} seen" if "seen" in w else "never run") + (f" | {w['why']}" if w.get("why") else "") for w in watches]
        return [], lines + [f"{len(watches)} watch(es); {sum(c.get('state') == 'proposed' for c in cands)} candidate(s) proposed, "
                            f"{sum(c.get('state') == 'excluded' for c in cands)} set aside"], True
    for n in a.names:
        if n not in by_name:
            raise Refused(f"no watch named {n}")
    lines, ok, fresh, titles = [setup_line()], True, [], TITLES
    known = card_ids(cards) | {i for c in cands for i in c.get("ids") or []}
    for w in watches:
        if a.names and w.get("name") not in a.names:
            continue
        if w.get("kind") not in LOOKS or (w["kind"] in ("citing", "related") and w.get("card") not in cards):
            lines.append(f"{w.get('name')}: no look — {watch_why(w)}, which `library check` reports (L14); drop or fix the watch")
            ok = False
            continue
        hits, said = LOOKS[w["kind"]](cfg, cards, w)
        if hits is None:
            lines.append(f"{w['name']}: no look — {said}")
            ok = False
            continue
        first, seen = "seen" not in w, set(w.get("seen") or [])
        older = named = 0
        for h in hits:
            if set(h["ids"]) & seen:
                continue
            seen.update(h["ids"])
            if first and w["kind"] != "related" and h.get("date") and str(h["date"]) < str(w.get("since") or ""):
                older += 1
            elif set(h["ids"]) & known:
                named += 1
            else:
                if not h.get("title") and titles > 0:
                    titles -= 1
                    name_hit(h)
                known.update(h["ids"])
                fresh.append({"ids": h["ids"], "title": h.get("title"), "authors": h.get("authors"), "date": h.get("date"),
                              "surfaced": today, "watch": w["name"], "why": watch_why(w) + f", by {said.split(',')[0]}", "state": "proposed"})
        new = sum(c["watch"] == w["name"] for c in fresh)
        w["seen"] = sorted(seen)
        lines.append(f"{w['name']}: {said}; {len(hits)} looked at, {new} new"
                     + (f", {older} dated before {w.get('since')} and recorded unproposed" if older else "")
                     + (f", {named} already a card or a candidate" if named else ""))
    save_watch(cfg, watches=watches, cands=cands + fresh)
    lines += ["new: " + candidate_line(c) for c in fresh]
    lines.append(f"watch: {len(fresh)} new candidate(s)" + ("" if not fresh else "; `library candidates` lists them, "
                 "`library resolve … --register` makes one a card, `library candidates --exclude ID --reason …` sets one aside"))
    return [], lines, ok


def cmd_candidates(cfg, cards, a, today):
    """The works the watches surfaced; with --exclude, one set aside with its reason so that no watch proposes it again."""
    _, cands = load_watch(cfg)
    if a.exclude:
        hit = []
        for i in a.exclude:
            found = [c for c in cands if i in (c.get("ids") or [])]
            if not found:
                raise Refused(f"no candidate goes by {i}")
            hit.append(found[0])
        if not a.reason:
            raise Refused("a candidate set aside says why (--reason)")
        for c in hit:
            c.update({"state": "excluded", "reason": f"{today}: {a.reason}"})
        save_watch(cfg, cands=cands)
        return [], [f"set aside {candidate_line(c)}" for c in hit], True
    want = "excluded" if a.excluded else "proposed"
    shown = [c for c in cands if c.get("state") == want]
    return [], [candidate_line(c) for c in shown] + [f"{len(shown)} candidate(s) {want if want == 'proposed' else 'set aside'}"], True


def cmd_verify(cfg, cards, a, today):
    """Re-resolve each card at its own identifiers and compare.  A card passes when every answer is the
    card's work by title and first author and one of them carries its year; it is then stamped, and a
    differing field is printed and written only where --take names it."""
    if a.take and len(a.refs) != 1:
        raise Refused("--take corrects one card: name one")
    for f in a.take or []:
        if f not in ("title", "authors", "year", "venue"):
            raise Refused(f"--take {f}: one of title, authors, year, venue")
    lines, changed, ok = [setup_line()], [], True
    for ref in a.refs:
        c = by_ref(cards, ref)
        answers = []
        for f, at in (("arxiv", at_arxiv), ("doi", at_doi)):
            if c[f]:
                found, line = at(str(c[f]))
                answers.append((f, found[0] if found else None, line))
        if not answers:
            lines.append(f"{c.key}: FAIL — the card has no identifier a resolver is asked at (arxiv, doi)")
            ok = False
            continue
        entry = f"{'; '.join(c['authors'] or [])} {c['year']} {c['title']}"
        bad, year_seen, diffs = [], False, []
        for f, cand, line in answers:
            if cand is None:
                bad.append(line)
                continue
            k = identity(cand, entry, c["title"])
            year_seen = year_seen or k["year"]
            if not k["same_work"]:
                bad.append(f"{f} {c[f]} answers another work: {label(cand)} [title {k['title']:.2f}, surname {'yes' if k['surname'] else 'no'}]")
            for g in ("title", "authors", "year", "venue"):
                if cand.get(g) and cand.get(g) != c[g] and not (g == "year" and c[g] in (cand.get("years") or [])):
                    diffs.append((g, f, cand[g]))
        if not bad and c["year"] and not year_seen:
            bad.append(f"no answer carries the card's year {c['year']}: " + ", ".join(f"{f} says {cand['year']}" for f, cand, _ in answers))
        if bad:
            lines += [f"{c.key}: FAIL — {b}" for b in bad] + [f"{c.key}: not stamped; the card stands as it was"]
            ok = False
            continue
        typed = [x.strip() for x in str((c["metadata"] or {}).get("typed") or "").split(",") if x.strip()]
        for g, f, v in diffs:
            if g in (a.take or []) and c[g] != v:
                c.fm[g] = v
                typed = [x for x in typed if x != g]
                lines.append(f"{c.key}: {g} taken from {f}: {v!r}")
            elif c[g] != v:
                lines.append(f"{c.key}: {g} differs and is left as typed — card {c[g]!r}, {f} {v!r}")
        if isinstance(c["metadata"], dict) and c["metadata"].get("from") != "hand":
            c.fm["metadata"]["typed"] = ", ".join(typed) or None
        c.fm["verified"] = {"on": today, "by": ", ".join(f for f, _, _ in answers)}
        write_card(cfg, c)
        changed.append(c)
        lines.append(f"{c.key}: verified {today} at {c['verified']['by']}")
    return changed, lines, ok


NOTES = []  # lines a writer has to say beside the cards it wrote: printed after them, and in the payload as `lines`


def cmd_type(cfg, cards, a, today):
    """A work's own fields and identifiers corrected by the hand over what a resolver wrote, and marked so."""
    c = by_ref(cards, a.ref)
    new = {"title": a.title, "authors": [x.strip() for x in a.author] if a.author else None,
           "year": int(a.year) if a.year else None, "venue": a.venue, "kind": a.kind}
    new.update({f: norm_ident(f, getattr(a, f)) if getattr(a, f) else None for f in IDENTS + ("url",)})
    changed = [f for f, v in new.items() if v is not None and v != c[f]]
    if not changed:
        raise Refused("nothing to type: give a field that differs (--title, --author, --year, --venue, --kind, "
                      "--doi, --arxiv, --openalex, --zbmath, --isbn, --url)")
    if "kind" in changed:  # refused as a registration refuses one
        if a.kind not in cfg.kinds:
            raise Refused(f"kind {a.kind!r} not in {cfg.kinds}")
        if c["file"]:
            if a.kind not in cfg.internal_kinds:
                raise Refused(f"a card naming a file of the project is of an internal kind, one of {cfg.internal_kinds}")
        elif a.kind in cfg.internal_kinds:
            raise Refused(f"a card of kind {a.kind} names the project's file it stands for (--file)")
    after = {**c.fm, **{f: new[f] for f in changed}}
    for f in IDENTS + ("url",):
        # a corrected identifier, and the card's ISBN where its new kind, or a DOI given up, makes another card of it the same work
        v = after[f]
        if v and (f in changed or f == "isbn" and ("kind" in changed or "doi" in changed)):
            for other in cards.values():
                if other is not c and other[f] and str(other[f]).lower() == str(v).lower() and one_work(f, after, other.fm) \
                        and (f in changed or not one_work(f, c.fm, other.fm)):
                    raise Refused(f"{f} {v} is already {other.key}")
    for f in changed:
        c.fm[f] = new[f]
    md = c["metadata"] if isinstance(c["metadata"], dict) else {"from": "hand", "on": today, "typed": None}
    if md.get("from") != "hand":
        was = [x.strip() for x in str(md.get("typed") or "").split(",") if x.strip()]
        md["typed"] = ", ".join(was + [f for f in changed if f not in was])
    c.fm["metadata"] = md
    if c["verified"] and any(f in changed for f in IDENTS + ("url",)):
        c.fm["verified"] = None
        NOTES.append(f"{c.key}: verified cleared, the stamp being of the identifier before: run `library verify {c.key}`")
    write_card(cfg, c)
    return [], [c]


WRITERS = {"type": cmd_type, "register": cmd_register, "read": cmd_read, "note": cmd_note, "relate": cmd_relate,
           "exclude": cmd_exclude, "keep": cmd_keep, "extract": cmd_extract}
ONLINE = {"resolve": cmd_resolve, "verify": cmd_verify, "fetch": cmd_fetch, "restore": cmd_restore,
          "watch": cmd_watch, "candidates": cmd_candidates}


# --- the dashboard's page manifest ------------------------------------------------
#
# A dashboard host asks `library --json pages` for this and renders every page from the
# command each route names, with `--json`; it reads no card file and serves no path into the store.

def pages_manifest(cfg):
    pre = re.escape(cfg.cite_prefix)
    return {
        "component": "library", "protocol": 1, "title": "Library", "workspace": "Research", "mount": "/library",
        "faces": {"work": {"word": "Work", "sign": "book", "colour": "slate"}},
        "card": {"id": "key", "title": "title", "tags": "tags", "label": "kind", "face": "work", "standing": ["read.grade"],
                 "lines": "lines", "link": "/library/{key}"},
        "nav": [{"label": "Library", "path": "/library"}, {"label": "Candidates", "path": "/library/candidates"},
                {"label": "Library check", "path": "/library/check"}],
        "links": [{"pattern": r"(?<![A-Za-z0-9])%s([a-z0-9][a-z0-9-]*)(?:#([a-z0-9][a-z0-9-]*))?" % pre, "path": "/library/{1}#{2}"}],
        "routes": [
            {"path": "/library", "view": "list", "run": ["find", "--limit", "100"], "words": "q",
             "params": ["tag", "grade", "kind", "state", "id", "from"], "flags": [],
             "columns": ["key", "label", "kind", "read.grade", "tags", "matched"],
             "link": {"column": "key", "path": "/library/{key}"}, "title": "Library",
             "note": "The command line's own answer, ranked as it ranks; no work is shown."},
            {"path": "/library/candidates", "view": "tables", "title": "Candidates and watches",
             "note": "A watch looks when it is run and keeps no clock; this page runs none.",
             "tables": [{"title": "Proposed", "run": ["candidates"], "field": "candidates",
                         "columns": ["ids", "title", "authors", "date", "surfaced", "watch", "why"]},
                        {"title": "Set aside", "run": ["candidates", "--excluded"], "field": "candidates",
                         "columns": ["ids", "title", "authors", "date", "surfaced", "reason"]},
                        {"title": "Watches", "run": ["watch", "--list"], "field": "watches",
                         "columns": ["name", "looks_at", "since", "seen", "why"]}]},
            {"path": "/library/check", "view": "check", "run": ["check"], "title": "Library check"},
            {"path": "/library/{key}", "view": "record", "run": ["show", "{key}"], "title": "{key}", "heading": "label",
             "fields": "records.0", "body": "body", "hide": ["key", "path", "label", "lines", "copy.path", "copy.sha256", "seeded"],
             "hrefs": {"doi": "https://doi.org/{}", "arxiv": "https://arxiv.org/abs/{}", "openalex": "https://openalex.org/{}", "url": "{}"},
             "sections": [{"field": "sites", "title": "Cited at", "as": "sites"}]},
        ],
    }


# --- init --------------------------------------------------------------------------

INIT_TOML = """# library.toml — the reference library's bindings for THIS project.  Every path is relative
# to this file's directory.  The `library` skill reads it.

[paths]
library = "{dir}"                 # cards/<key>.md, one per work; INDEX.md, generated by `library index`
store = "{dir}/.store"            # IGNORED by version control: fetched copies and the derived full-text index
{kept}# reflow_module = "scripts/reflow.py"   # exports reflow_text(text): one sentence per line; built-in otherwise

# [reflow]
# abbreviations = ["Phys", "Rev"]   # words the built-in reflow never splits after, as spelled, without the last full stop: a journal's names, the project's own; unused where reflow_module is bound

[card]
kinds = ["article", "book", "chapter", "preprint", "thesis", "report", "document", "web", "repository", "dataset"]

[cite]
# A work is cited by this prefix and its card's key, `lib:jen1990`.  `library cited` and
# `library related` compute the citing sites from these files and directories (*.md and *.tex
# under a directory) and store nothing.
prefix = "lib:"
scan = [{scan}]

[entries]
# The documents whose `## References` entries are tied to cards; each entry must agree with exactly
# one card.  Empty where the documents cite by key.  A LaTeX document (`.tex`) has for entries the
# `.bib` entries it cites.
documents = [{documents}]
heading = "References"

[internal]
# A card naming a tracked file of the project (`file`) is an internal document — a report, a survey,
# anything made here or handed in.  Every file under these directories has its card; no bound
# document's reference entry may be tied to one.
kinds = ["report", "document"]
directories = [{internal}]

[claims]
# The shapes of a sentence that credits a document against a named work, as regular expressions;
# the defaults are generic — a project with a prover adds its own words (`first formalization`,
# `machine-checked`, `in any prover`).
# shapes = []

[copy]
# Prints a PDF's text with a form feed between pages; `{{file}}` stands for the kept copy.
text_command = ["pdftotext", "{{file}}", "-"]

[find]
limit = 10
"""

INSTRUCTIONS = """What the project's instructions (CLAUDE.md, AGENTS.md) should now carry, in their words:

- `library …` here is the library skill's script; a session loads the `library` skill before its first
  library command, and the skill gives the script's path, which changes with each release, so no file of
  the project names it and the project keeps no wrapper or make target over it.
- The reference library is `{dir}/`: one card per work, found with `library find WORDS` or
  `library show KEY`, never by a glob over the cards; `library.toml` binds the names.
- A work is cited as `lib:<key>`; a sentence that cites a work is written after `library show`
  and, where the claim needs it, an extract on the card.
- `library check` runs before a commit (a hook where the project has them); `resolve`, `verify`,
  `fetch`, `restore` and `watch` are online and on demand, never from a gate.
The `library` skill is installed for the project's agent as well (the `research` plugin, or `npx skills add`).
"""


def init_instructions(root):
    """The paragraphs `library init` prints, for the bindings as they stand: the library's directory read from the
    project's library.toml where one stands and reads, the default otherwise.  It writes nothing and refuses nothing."""
    try:
        paths = tomllib.loads((root / "library.toml").read_text(encoding="utf-8")).get("paths", {})
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        paths = {}
    return INSTRUCTIONS.format(dir=str((paths if isinstance(paths, dict) else {}).get("library") or "library"))


def do_init(root, a):
    """Write library.toml and the library's directories; refuse over an existing library.toml."""
    toml = root / "library.toml"
    if toml.is_file() and not a.force:
        raise Refused(f"{toml} exists (use --force to overwrite the bindings file alone)")
    made = [a.dir, f"{a.dir}/cards", *([f"{a.dir}/kept"] if a.kept else []), *(a.internal or [])]  # the directories this init makes
    for pattern in a.documents or []:
        d = os.path.normpath(pattern)
        here = next((m for m in map(os.path.normpath, made) if m == d or m.startswith(d + os.sep)), None)
        if found := directory_bound(root, pattern) or here and ("names a directory init makes", d + "/*.md"):
            raise Refused(f"--documents \"{pattern}\" {found[0]}: name the files by a glob, --documents \"{found[1]}\"")
    q = lambda xs: ", ".join(f'"{x}"' for x in xs)
    text = INIT_TOML.format(dir=a.dir, kept=f'kept = "{a.dir}/kept"             # TRACKED: copies nothing can fetch again\n' if a.kept else
                            f'# kept = "{a.dir}/kept"           # TRACKED: copies nothing can fetch again (obtained by hand, no address)\n',
                            scan=q(a.scan or [f"{a.dir}/cards"]), documents=q(a.documents or []), internal=q(a.internal or []))
    toml.write_text(text, encoding="utf-8")
    written = ["library.toml"]
    cfg = Config(root)
    cfg.cards.mkdir(parents=True, exist_ok=True)
    gi = cfg.dir / ".gitignore"
    if not gi.is_file():
        gi.write_text(".store/\n", encoding="utf-8")
        written.append(rel(cfg, gi))
    if a.kept:
        (root / a.dir / "kept").mkdir(parents=True, exist_ok=True)
        keep = root / a.dir / "kept" / ".gitkeep"
        keep.write_text("")
        written.append(rel(cfg, keep))
    for d in a.internal or []:
        (root / d).mkdir(parents=True, exist_ok=True)
    cards, _ = load_all(cfg)
    write_whole(cfg.index, render_index(cfg, cards))
    written.append(rel(cfg, cfg.index))
    return written


# --- selftest ---------------------------------------------------------------------


def selftest():
    """The selftest, a file beside this one, run in this script's own names: no other command compiles it."""
    script = Path(__file__).resolve()  # the file a symlink leads to, whatever the link is named
    path = script.with_name(script.stem + "_selftest.py")
    if not path.is_file():
        print(f"the selftest is not beside this script: {path.name}", file=sys.stderr)
        return 2
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), globals())
    return selftest_run()


# --- dispatch ---------------------------------------------------------------------

@functools.cache  # built once a process: a selftest runs hundreds of commands in one, and a build asks gettext for every option
def build_parser():
    ap = argparse.ArgumentParser(prog="library", description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root")
    ap.add_argument("--today")
    ap.add_argument("--selftest", action="store_true")
    sp = ap.add_subparsers(dest="cmd")
    p = sp.add_parser("register"); p.add_argument("title"); p.add_argument("--kind", required=True)
    p.add_argument("--author", action="append", help="repeatable"); p.add_argument("--year", type=int); p.add_argument("--venue")
    for f in IDENTS + ("url", "key", "read", "via", "notes", "file"):
        p.add_argument("--" + f)
    p.add_argument("--read-on", dest="read_on"); p.add_argument("--read-what", dest="read_what")
    p.add_argument("--tag", action="append", help="repeatable"); p.add_argument("--note", action="append", help="repeatable"); p.add_argument("--seed", action="store_true")
    p = sp.add_parser("read"); p.add_argument("ref"); p.add_argument("--grade", required=True); p.add_argument("--what")
    p.add_argument("--on"); p.add_argument("--via"); p.add_argument("--note"); p.add_argument("--undated", action="store_true")
    p = sp.add_parser("note"); p.add_argument("ref"); p.add_argument("--note", action="append", help="repeatable"); p.add_argument("--notes")
    p.add_argument("--tag", action="append", help="repeatable")
    p = sp.add_parser("extract"); p.add_argument("ref"); p.add_argument("id"); p.add_argument("--at", required=True)
    p.add_argument("--quote", action="append", help="repeatable"); p.add_argument("--says"); p.add_argument("--caveat"); p.add_argument("--rule")
    p.add_argument("--on"); p.add_argument("--edition"); p.add_argument("--unanchored"); p.add_argument("--replace", action="store_true")
    p = sp.add_parser("type"); p.add_argument("ref"); p.add_argument("--title"); p.add_argument("--author", action="append", help="repeatable")
    p.add_argument("--year", type=int); p.add_argument("--venue"); p.add_argument("--kind")
    for f in IDENTS + ("url",):
        p.add_argument("--" + f)
    p = sp.add_parser("relate"); p.add_argument("a"); p.add_argument("b"); p.add_argument("--drop", action="store_true")
    p = sp.add_parser("exclude"); p.add_argument("ref"); p.add_argument("--reason"); p.add_argument("--undo", action="store_true")
    p = sp.add_parser("resolve"); p.add_argument("entry", nargs="?", default=""); p.add_argument("--doi"); p.add_argument("--arxiv")
    p.add_argument("--openalex"); p.add_argument("--url")
    p.add_argument("--title"); p.add_argument("--at"); p.add_argument("--register", action="store_true")
    p.add_argument("--pick", type=int); p.add_argument("--override"); p.add_argument("--key"); p.add_argument("--kind")
    p.add_argument("--author", action="append", help="repeatable"); p.add_argument("--year", type=int)
    p.add_argument("--venue"); p.add_argument("--tag", action="append", help="repeatable"); p.add_argument("--note", action="append", help="repeatable")
    p.add_argument("--seed", action="store_true")
    p = sp.add_parser("verify"); p.add_argument("refs", nargs="+"); p.add_argument("--take", action="append", help="repeatable")
    p = sp.add_parser("keep"); p.add_argument("ref"); p.add_argument("file"); p.add_argument("--from", dest="source")
    p.add_argument("--redistributable", action="store_true")
    p.add_argument("--version"); p.add_argument("--on"); p.add_argument("--replace", action="store_true")
    p.add_argument("--move", action="store_true")
    p = sp.add_parser("fetch"); p.add_argument("ref"); p.add_argument("--url"); p.add_argument("--version")
    p.add_argument("--pdf", action="store_true"); p.add_argument("--replace", action="store_true")
    p = sp.add_parser("restore"); p.add_argument("refs", nargs="*")
    p = sp.add_parser("page"); p.add_argument("ref"); p.add_argument("n", nargs="*", metavar="N|N-M", help="the units printed, each a number or a range; none, the list of them")
    p = sp.add_parser("watch"); p.add_argument("names", nargs="*"); p.add_argument("--add"); p.add_argument("--drop")
    p.add_argument("--list", action="store_true")
    for f in ("citing", "related", "arxiv", "github", "since", "why"):
        p.add_argument("--" + f)
    p = sp.add_parser("candidates"); p.add_argument("--excluded", action="store_true"); p.add_argument("--exclude", nargs="+")
    p.add_argument("--reason")
    p = sp.add_parser("show"); p.add_argument("refs", nargs="+", metavar="REF", help="one card or more, each printed in turn")
    p = sp.add_parser("find"); p.add_argument("words", nargs="*"); p.add_argument("--text", action="store_true")
    for f in ("tag", "grade", "state", "kind", "id"):
        p.add_argument("--" + f)
    p.add_argument("--limit", type=int); p.add_argument("--from", dest="frm", type=int, default=0)
    p = sp.add_parser("related"); p.add_argument("ref")
    p = sp.add_parser("cited"); p.add_argument("ref")
    p = sp.add_parser("entries"); p.add_argument("--untied", action="store_true")
    p = sp.add_parser("claims"); p.add_argument("docs", nargs="*"); p.add_argument("--uncovered", action="store_true")
    p = sp.add_parser("citecheck"); p.add_argument("docs", nargs="*", metavar="DOC", help="the bound documents where none is given")
    sp.add_parser("keys")
    p = sp.add_parser("index"); p.add_argument("--check", action="store_true")
    p = sp.add_parser("check", description="the check; it derives a kept copy's text again where the text command bound now is not the one that made it, "
                                           "and says how many copies it did so for (`--json`: `coverage.text_rederived`)")
    p.add_argument("--staged", action="store_true", help="check what a commit will hold, the git index, not the working tree (the commit hook's entry)")
    p = sp.add_parser("batch", help="many writes in one run, all or none: a file of one JSON object a line, each naming a command and its arguments")
    p.add_argument("file", metavar="FILE", help='the rows, or `-` for the standard input')
    sp.add_parser("pages")
    p = sp.add_parser("init"); p.add_argument("--dir", default="library"); p.add_argument("--kept", action="store_true")
    p.add_argument("--scan", action="append", help="repeatable"); p.add_argument("--documents", action="append", help="repeatable"); p.add_argument("--internal", action="append", help="repeatable")
    p.add_argument("--force", action="store_true")
    p.add_argument("--print-instructions", action="store_true", dest="print_instructions",
                   help="print the paragraphs for the instructions file, for the bindings as they stand, and write nothing")
    return ap


def line_of(c, extra=""):
    return f"{c.key} | {label(c.fm)} | {c.grade}" + (f" | {extra}" if extra else "")


def card_lines(fm):
    """What a card says beside its title, as `{"label", "text"}`, only the ones that hold something: `by` (the authors and the
    year) and `read` (what was read of the work)."""
    who, year = who_of(fm), fm.get("year")
    what = fm["read"].get("what") if isinstance(fm.get("read"), dict) else None
    return [{"label": k, "text": t} for k, t in (("by", ", ".join(str(x) for x in (who, year) if x)), ("read", str(what).strip() if what else "")) if t]


def summary_of(cfg, c):
    return dict(c.fm, path=rel(cfg, c.path), label=label(c.fm), lines=card_lines(c.fm))


@contextlib.contextmanager
def staged_tree(root):
    """The git index as a directory, for `check --staged`: `git checkout-index -a --prefix=TMP/` from the repository's top
    level; yields the project's counterpart in it, a function that puts the real paths back into a text and the paths under
    the project's root marked with `git add -N`, which no commit holds and which are taken out of TMP, and removes
    TMP however the block ends.  A tracked path is read from the index only; a path git ignores (a kept copy, a build's
    output an evidence line names) is in no index, so it is linked in from the working tree where TMP has none."""
    exe = shutil.which("git")
    if not exe:
        raise Refused("--staged reads the git index, and git is not on PATH")
    env = dict(os.environ)
    if env.get("GIT_INDEX_FILE"):  # the index of a commit by paths is a temporary one, named from the hook's directory
        env["GIT_INDEX_FILE"] = os.path.abspath(env["GIT_INDEX_FILE"])

    def git(*args, cwd):
        try:
            return subprocess.run([exe, *args], capture_output=True, env=env, cwd=cwd, timeout=300)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise Refused(f"--staged: git {args[0]} did not run: {e}")
    root = Path(root).resolve()
    top = git("rev-parse", "--show-toplevel", cwd=root)
    if top.returncode != 0 or not top.stdout.strip():
        raise Refused(f"--staged reads the git index, and {root} is in no git repository")
    top = Path(top.stdout.decode(errors="replace").strip()).resolve()
    tmp, saved = None, []
    try:
        for name in ("SIGTERM", "SIGHUP"):  # a kill ends the run through the `finally` below, the checkout removed
            try:
                saved.append((getattr(signal, name), signal.signal(getattr(signal, name), lambda num, frame: sys.exit(128 + num))))
            except (AttributeError, ValueError, OSError):  # no such signal here, or not the main thread
                pass
        tmp = Path(tempfile.mkdtemp(prefix="staged-")).resolve()
        made = git("checkout-index", "-a", f"--prefix={tmp}/", cwd=top)
        # `git add -N` leaves an empty entry in the index and none in a commit: the paths the index lists against the empty tree with
        # such entries shown, less those it lists with them hidden, whether or not the working tree still holds the file
        empty = git("hash-object", "-t", "tree", "/dev/null", cwd=top).stdout.decode(errors="replace").strip()
        both = [git("diff-index", "--cached", "--name-only", "--no-renames", "-z", ita, empty, cwd=top)  # plumbing: no `diff.*` setting
                for ita in ("--ita-visible-in-index", "--ita-invisible-in-index")]
        marked = []
        if all(p.returncode == 0 for p in both):
            every, held = ([os.fsdecode(n) for n in p.stdout.split(b"\0") if n] for p in both)
            marked = sorted(set(every) - set(held))
        if made.returncode != 0:
            # checkout-index fails on a marked symlink, which it cannot make with an empty target, and writes every other path
            said = made.stderr.decode(errors="replace").strip()
            if not marked or not all(any(f"{tmp}/{n}:" in line for n in marked) for line in said.splitlines()):
                raise Refused(f"--staged: git checkout-index of the index failed: {said}")
        for name in marked:
            (tmp / name).unlink(missing_ok=True)
        left = [(top / n).relative_to(root).as_posix() for n in marked if (top / n).is_relative_to(root)]
        ignored = git("ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z", cwd=top)
        for name in ignored.stdout.decode(errors="replace").split("\0") if ignored.returncode == 0 else []:
            src, dst = top / name.rstrip("/"), tmp / name.rstrip("/")
            if not name or dst.exists() or dst.is_symlink():
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                dst.symlink_to(src)
            except OSError:  # where a link cannot be made, a copy
                shutil.copytree(src, dst, symlinks=True) if src.is_dir() else shutil.copy2(src, dst)
        here = tmp / root.relative_to(top)
        pairs = [(str(p), str(real)) for tmpd, real in ((here, root), (tmp, top)) for p in (tmpd, tmpd.resolve())]

        def shown(text):
            for a, b in pairs:
                text = text.replace(a, b)
            return text
        yield here, shown, left
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)  # a link is unlinked, never followed
        for num, handler in saved:
            signal.signal(num, handler)


def check_staged(root, argv, as_json, bindings):
    """`check --staged`: the same check run on the project's counterpart in a checkout of the index, its output and exit code
    as they are, its paths shown as the project's own: what a commit will hold, not the working tree a hook runner has
    stashed half of."""
    out, err, shown = io.StringIO(), io.StringIO(), str
    try:
        with staged_tree(root) as (here, shown, left):
            if not (here / bindings).is_file():
                raise Refused(f"{bindings} is not in the git index, so there is nothing staged to check: `git add` it, or leave `--staged` out")
            cfg = Config(here)
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc, _ = dispatch(cfg, argv)
    except Refused as e:
        refused("check", shown(str(e)), as_json)
        return 2
    sys.stdout.write(shown(out.getvalue()))
    sys.stderr.write(shown(err.getvalue()))
    if left:  # on the standard error, so that --json stays one object
        print(f"not checked: {len(left)} path(s) marked with `git add -N`, which no commit holds until they are added: "
              + ", ".join(left[:3]) + (f" and {len(left) - 3} more" if len(left) > 3 else ""), file=sys.stderr)
    return rc


BATCH_IDS = ("ref", "via", "a", "b")  # the arguments that take a card, where a row writes `@NAME`


def batch_hold(cfg, d):
    """A copy's directory as it stood before the command's first write to it, set aside in the store so that a refused batch or a
    stopped command puts it back; one that is not there is removed again."""
    held = _HOLD[0]["dirs"]
    if not any(h and h.resolve() in d.resolve().parents for h in (cfg.store, cfg.kept)):
        return
    if d.is_symlink():
        d = d.resolve()
    if d in held or any(p in held for p in d.parents):  # held with the directory above it
        return
    if d.is_dir():
        if not _HOLD[0]["aside"]:
            make_dirs(cfg.store)  # a fresh clone has a kept copy and no store yet
            _HOLD[0]["aside"] = cfg.store / f".batch-{os.getpid()}-{os.urandom(4).hex()}"
            _HOLD[0]["aside"].mkdir()
        _HOLD[0]["n"] += 1
        aside = _HOLD[0]["aside"] / str(_HOLD[0]["n"])
        shutil.copytree(d, aside, symlinks=True)
    else:
        aside = None
    held[d] = aside  # only once the copy is whole: a directory half set aside is never put back


def stands(d, aside):
    """Whether a directory is as it was set aside, byte for byte and mode for mode: one that is, is not touched."""
    def look(top):
        return {p.relative_to(top).as_posix(): (p.lstat().st_mode, os.readlink(p) if p.is_symlink() else None, p) for p in top.rglob("*")}
    a, b = look(d), look(aside)
    return a.keys() == b.keys() and all(a[k][:2] == b[k][:2] and (not a[k][2].is_file() or a[k][1] is not None
                                                                   or filecmp.cmp(a[k][2], b[k][2], shallow=False)) for k in a)


def drop_aside(aside):
    """What was set aside, removed once it is of no more use; a directory copied read-only is opened first."""
    for p in (aside, *aside.rglob("*")):
        with contextlib.suppress(OSError):
            if p.is_dir() and not p.is_symlink():
                p.chmod(p.stat().st_mode | 0o200)
    shutil.rmtree(aside, ignore_errors=True)


def batch_undo():
    """Every file and every copy's directory as they stood before the command, and no directory it made.  One that cannot be put
    back stops no other: the first such error is raised at the end, and what was set aside stays, as it may hold the one copy."""
    held, failed = _HOLD[0], None
    for d, aside in reversed(list(held["dirs"].items())):  # the newest first: a directory held after one inside it holds that one changed
        try:
            if aside is not None and d.is_dir() and stands(d, aside):
                del held["dirs"][d]
                continue
            now = d.with_name(f".{d.name}.undone-{os.urandom(4).hex()}") if d.is_dir() else None
            if now:
                os.rename(d, now)  # out of the way whole: nothing of it is deleted before what was set aside stands
            if aside is not None:
                try:
                    d.parent.mkdir(parents=True, exist_ok=True)
                    mode = aside.stat().st_mode
                    aside.chmod(mode | 0o200)  # a directory is moved to another parent only where it may be written
                    shutil.move(aside, d)  # a rename where it can be: it takes no room on a full disk
                    d.chmod(mode)
                except OSError:
                    if now:
                        shutil.rmtree(d, ignore_errors=True)
                        os.rename(now, d)
                    raise
            del held["dirs"][d]  # put back once: a second pass finds what was set aside gone
            if now:
                drop_aside(now)
        except OSError as e:
            failed = failed or e
    for path, was in held["files"].items():
        try:
            put_back(path, was)
        except OSError as e:
            failed = failed or e
    if failed:
        held["aside"] = None
        raise failed
    aside, made = held["aside"], held["made"]
    held.update(files={}, dirs={}, made=[], aside=None)  # undone once: what is put back is not put back again from a copy that is gone
    if aside:
        drop_aside(aside)
    prune_dirs(made)


@contextlib.contextmanager
def writing(every=False):
    """A writing command: stopped by SIGINT or SIGTERM before `commit`, what it wrote is undone, with the signals held off;
    `every`, a batch's, undone at any error."""
    with batch_signals() as hush:
        _HOLD[0] = {"files": {}, "dirs": {}, "made": [], "moved": [], "aside": None, "n": 0, "hush": hush, "done": False}
        try:
            yield
        except BaseException as e:
            while not _HOLD[0]["done"] and (every or isinstance(e, KeyboardInterrupt)):
                try:  # begun again where a second signal cuts in before the first is held off
                    hush()
                    batch_undo()
                    break
                except KeyboardInterrupt:
                    pass
            raise
        finally:
            if not _HOLD[0]["done"] and _HOLD[0]["dirs"]:  # refused, or failed, past a copy's directory: it goes back as at a stop
                hush()
                try:
                    batch_undo()
                except OSError as e:  # the command's own error stands; this one is said beside it
                    print(f"library: a copy could not be put back: {e}; what it held is under a `.batch-` directory of the store",
                          file=sys.stderr)
            if _HOLD[0]["aside"]:
                drop_aside(_HOLD[0]["aside"])
            _HOLD[0] = _BATCH[0] = None


def keep_held(restored=0):
    """What is written so far stands: a later signal undoes only what follows.  `restored`, the copies `library restore` holds as
    restored by now."""
    if _HOLD[0] is None:
        return
    _HOLD[0].update(files={}, dirs={}, made=[])  # in one call, which no signal cuts in two
    if restored:
        _SAID[0] = f", nothing was written past the {restored} cop{'y' if restored == 1 else 'ies'} already restored"


def commit():
    """The whole write stands: from here to the command's end no signal is taken, so it is done with its index; what a row or a
    command moved is deleted."""
    held = _HOLD[0]
    if held:
        held["hush"]()
        held["done"] = True
        _SAID[0] = ""
        for src in held["moved"]:
            src.unlink(missing_ok=True)


def run_batch(cfg, a, rows, today, as_json, quiet):
    """`library batch FILE`: each row one write, in the file's order, a later row reading what an earlier one wrote; written
    whole or not at all, copies in the store included, every refused row named, the index once."""
    out = {"ok": True, "command": "batch", "rows": [], "refused": [], "created": [], "changed": [], "index": None, "problems": []}
    given, names, failed = {}, {}, set()
    cards, broken = load_all(cfg)
    if not quiet:
        for x in broken:
            print(f"library: skipped {x['path']}: {x['msg']}", file=sys.stderr)
    _BATCH[0] = {"texts": {}}
    for n, row, why in rows:
        do = row["do"] if row else None
        name = None
        try:
            if row:
                name = batch_name(row, given)
                if name:
                    given[name] = n
            if why:
                raise Refused(why)
            args = batch_args(build_parser(), row, n, tuple(WRITERS), (), ("notes",), BATCH_IDS, names, failed)
            NOTES.clear()
            created, changed = WRITERS[do](cfg, cards, args, today)
            if name and not created:
                raise Refused(f'"as" names what a row makes, and {do} makes nothing')
        except Refused as e:
            out["refused"].append({"row": n, "do": do, "msg": str(e)})
            if name:
                failed.add(name)
            cards, _ = load_all(cfg)  # a refused write may have touched the ones in memory
            continue
        for c in created + changed:
            cards[c.key] = parse(c.path)
        sync_candidates(cfg, cards)  # per row, as after a single write: a card's identifiers may change in a later one
        if name:
            names[name] = created[0].key
        out["rows"].append({"row": n, "do": do, "created": [c.key for c in created], "changed": [c.key for c in changed],
                            "lines": [f"{w} {line_of(c)}  ({rel(cfg, c.path)})" for w, cs in (("created", created), ("changed", changed)) for c in cs] + list(NOTES)})
    if not out["refused"]:
        cards, _ = load_all(cfg)
        make_dirs(cfg.dir)
        write_whole(cfg.index, render_index(cfg, cards))
        out["index"] = rel(cfg, cfg.index)
        commit()
    else:  # an interrupt, or an error that is no refusal, is undone the same way by `writing`
        _HOLD[0]["hush"]()
        batch_undo()
    if out["refused"]:
        out.update(ok=False, rows=[], problems=[{"code": "REFUSED", "key": None, "path": None, "msg": f"row {r['row']}: {r['msg']}"}
                                                for r in out["refused"]])
    else:
        out["created"] = [i for r in out["rows"] for i in r["created"]]
        out["changed"] = [i for i in dict.fromkeys(i for r in out["rows"] for i in r["changed"]) if i not in out["created"]]
    if as_json and not quiet:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    elif not quiet:
        for r in out["rows"]:
            for ln in r["lines"]:
                print(f"row {r['row']}: {ln}")
        for r in out["refused"]:
            print(f"row {r['row']}{', ' + r['do'] if r['do'] else ''}: {r['msg']}", file=sys.stderr)
        print(f"library batch {a.file}: " + (f"{len(out['refused'])} of {len(rows)} row(s) refused, nothing written" if out["refused"] else
              f"{len(rows)} row(s) written; {len(out['created'])} card(s) created, {len(out['changed'])} changed; index refreshed: {out['index']}"))
    return (1 if out["refused"] else 0), out


def batch_text(source):
    """The text of a batch's file, `-` the standard input; refused where it is no file or cannot be read."""
    if source == "-":
        return sys.stdin.read()
    p = Path(source)
    if not p.exists() or p.is_dir():  # a pipe is no regular file
        raise Refused(f"rows file not found: {source}")
    try:
        return p.read_text(encoding="utf-8")
    except OSError as e:
        raise Refused(f"rows file cannot be read: {source} ({e.strerror or e})")
    except UnicodeDecodeError as e:
        raise Refused(f"{source}: not UTF-8 ({e.reason} at byte {e.start})")


def dispatch(cfg, argv, today=None, as_json=False, quiet=False):
    a = build_parser().parse_args(argv)
    if a.cmd == "batch":
        today, as_json = today or a.today or dt.date.today().isoformat(), as_json or a.json
        try:
            rows = batch_rows(batch_text(a.file))  # read before the lock: a slow pipe holds up no other writer
            if not rows:
                raise Refused(f"{'the standard input' if a.file == '-' else a.file} holds no row: nothing was written")
            _SAID[0] = NOTHING
            with printed_after(), project_lock(cfg, cfg.dir, "library"), writing(every=True):
                return run_batch(cfg, a, rows, today, as_json, quiet)
        except Refused as e:
            if not quiet:
                refused("batch", str(e), as_json)
            return 1, {"ok": False, "command": "batch", "problems": [{"code": "REFUSED", "key": None, "path": None, "msg": str(e)}]}
    writes = a.cmd in WRITERS or a.cmd in ONLINE or (a.cmd == "index" and not a.check)
    _SAID[0] = NOTHING if writes else ""
    with printed_after() if writes else contextlib.nullcontext():
        with project_lock(cfg, cfg.dir, "library") if writes else contextlib.nullcontext():
            with writing() if writes else contextlib.nullcontext():
                return _dispatch(cfg, a, today, as_json, quiet)


def _dispatch(cfg, a, today, as_json, quiet):
    offline = False
    today = today or a.today or dt.date.today().isoformat()
    as_json = as_json or a.json or a.cmd == "keys"
    out = {"ok": True, "command": a.cmd, "created": [], "changed": [], "records": [], "problems": []}

    def emit(text=""):
        if not quiet and not as_json and text:
            print(text)

    try:
        cards, broken = load_all(cfg)
        if broken and a.cmd != "check" and not quiet:
            for b in broken:
                print(f"library: skipped {b['path']}: {b['msg']}", file=sys.stderr)
        if a.cmd in WRITERS:
            NOTES.clear()
            created, changed = WRITERS[a.cmd](cfg, cards, a, today)
            commit()
            out["created"] = [c.key for c in created]
            out["changed"] = [c.key for c in changed]
            out["records"] = [summary_of(cfg, c) for c in created + changed]
            for c in created:
                emit(f"created {line_of(c)}  ({rel(cfg, c.path)})")
            for c in changed:
                emit(f"changed {line_of(c)}  ({rel(cfg, c.path)})")
            if NOTES:
                out["lines"] = list(NOTES)
            for line in NOTES:
                emit(line)
            cards, _ = load_all(cfg)
            make_dirs(cfg.dir)
            write_whole(cfg.index, render_index(cfg, cards))
            emit(f"index refreshed: {rel(cfg, cfg.index)}")
            sync_candidates(cfg, cards)
        elif a.cmd in ONLINE:
            _CALLS[:] = [0, 0]
            touched, lines, ok = ONLINE[a.cmd](cfg, cards, a, today)
            commit()
            out["lines"], out["ok"] = lines, ok
            offline = not ok and _CALLS[0] > 0 and not _CALLS[1]  # nothing answered: could not run
            if a.cmd == "candidates" and not a.exclude:
                out["candidates"] = [dict(c, ids=", ".join(c.get("ids") or [])) for c in load_watch(cfg)[1]
                                     if c.get("state") == ("excluded" if a.excluded else "proposed")]
            if a.cmd == "watch" and a.list:
                out["watches"] = [dict(w, seen=len(w.get("seen") or []), looks_at=watch_why(w)) for w in load_watch(cfg)[0]]
            out["created" if a.cmd == "resolve" else "changed"] = [c.key for c in touched]
            out["records"] = [summary_of(cfg, c) for c in touched]
            for line in lines:
                emit(line)
            if touched:
                cards, _ = load_all(cfg)
                write_whole(cfg.index, render_index(cfg, cards))
                emit(f"index refreshed: {rel(cfg, cfg.index)}")
                sync_candidates(cfg, cards)
        elif a.cmd == "show":
            shown, all_sites = [by_ref(cards, r) for r in dict.fromkeys(a.refs)], citing_sites(cfg, cards)  # every ref is found before one is printed
            for i, c in enumerate(shown):
                sites = all_sites.get(c.key, [])
                one = {"body": c.body, "cited": len(sites), "sites": [{"path": p_, "line": n_, "text": t_} for p_, n_, t_ in sites]}
                out["records"] = out["records"] + [summary_of(cfg, c) if len(shown) == 1 else {**summary_of(cfg, c), **one}]
                if len(shown) == 1:
                    out.update(one)
                if i and not quiet and not as_json:
                    print()
                emit(rel(cfg, c.path))
                emit(render(c.fm, c.body).rstrip("\n"))
                emit(f"label: {label(c.fm)}")
                for f, ks in (("via", [c["via"]] if c["via"] else []), ("related", c["related"] or [])):
                    for k in ks:
                        emit(f"{f}: {k} — {label(cards[k].fm) if k in cards else 'MISSING'}")
                emit(f"cited at {len(sites)} site(s) in {len({s[0] for s in sites})} file(s)" + (f" — `library cited {c.key}`" if sites else ""))
        elif a.cmd == "find" and a.text:
            ranker, hits = find_text(cfg, cards, a.words)
            limit = a.limit or cfg.limit
            page = hits[a.frm:a.frm + limit]
            nxt = a.frm + limit if a.frm + limit < len(hits) else None
            out.update({"rankers": [ranker], "total": len(hits), "next": nxt,
                        "hits": [{"key": k, "unit": u, "label": lab, "snippet": sn} for k, u, lab, sn in page]})
            emit("rankers: " + ranker)
            for k, u, lab, sn in page:
                emit(f"{k} {u} | {lab} | {sn}")
            emit(f"{len(page)} of {len(hits)} page(s) of kept text" + (f"; more: --from {nxt}" if nxt is not None else "")
                 + "; `library page KEY N` prints one")
        elif a.cmd == "page":
            c = by_ref(cards, a.ref)
            units = read_units(cfg, c)
            cp = c["copy"] if not c["file"] else {"path": c["file"], "text": "yes"}
            if not a.n:
                out["units"] = [{"unit": i, "label": lab, "chars": len(t)} for i, (lab, t) in enumerate(units, 1)]
                emit(f"{c.key}: {cp['path']} — {len(units)} unit(s)" + ("" if cp.get("text") != "none" else "; NO TEXT in it"))
                for i, (lab, t) in enumerate(units, 1):
                    emit(f"{i} | {lab} | {len(t)} characters")
            else:
                wanted = unit_numbers(c, a.n, len(units))
                printed = [{"key": c.key, "unit": n, "label": units[n - 1][0], "text": units[n - 1][1]} for n in wanted]
                out.update(printed[0] if len(printed) == 1 else {"key": c.key, "pages": printed})
                for i, x in enumerate(printed):
                    if i and not quiet and not as_json:
                        print()
                    emit(f"{c.key} {x['unit']} | {x['label']}")
                    emit(x["text"].rstrip("\n") if x["text"].strip() else
                         f"(no text on this page; read it as an image, for one: pdftoppm -r 110 -f {x['unit']} -l {x['unit']} -png {cp['path']} OUT)")
        elif a.cmd == "find":
            rankers, hits = find(cfg, cards, a)
            limit = a.limit or cfg.limit
            page = hits[a.frm:a.frm + limit]
            nxt = a.frm + limit if a.frm + limit < len(hits) else None
            out.update({"rankers": rankers, "total": len(hits), "next": nxt,
                        "records": [dict(summary_of(cfg, c), matched=m) for c, m in page]})
            emit("rankers: " + "; ".join(rankers))
            for c, m in page:
                emit(line_of(c, ", ".join(m)))
            emit(f"{len(page)} of {len(hits)} card(s)" + (f"; more: --from {nxt}" if nxt is not None else ""))
        elif a.cmd == "claims":
            found = claims(cfg, cards, a.docs)
            bare = [c for c in found if not c["extracts"]]
            out.update({"claims": found, "uncovered": len(bare)})
            for c in (bare if a.uncovered else found):
                emit(f"{c['doc']}:{c['line']} | {c['key']} | "
                     + ("UNCOVERED: the card carries no extract" if not c["extracts"] else "extracts: " + ", ".join(c["extracts"]))
                     + f" | {c['sentence'][:200]}")
            emit(f"claims: {len(found)} claim-shaped sentence(s) naming a carded work in {len({c['doc'] for c in found})} document(s); "
                 f"{len(bare)} at a card with no extract, so unverifiable from the library; a sentence naming no carded work is not listed"
                 + ("; a LaTeX document is not read" if any(f.suffix == ".tex" for g in cfg.entry_docs for f in cfg.root.glob(g)) else ""))
        elif a.cmd == "citecheck":
            files = [Path(d) for d in a.docs] or [f for pattern in cfg.entry_docs for f in sorted(cfg.root.glob(pattern))]
            latex = [f for f in files if f.suffix == ".tex"]
            files = [f for f in files if f.suffix != ".tex"]
            if not files and not latex:
                raise NotRun("citecheck takes DOC…, and no document is bound ([entries] documents in library.toml)")
            for f in files:
                if not f.is_file():
                    raise NotRun(f"{f}: no such file")
            problems, notes, n_cites, n_entries = citecheck(cfg, files)
            out.update({"problems": problems, "notes": notes, "coverage": {"documents": len(files), "citations": n_cites, "entries": n_entries}})
            for p in problems + notes:
                emit(f"{p['path']}: {p['msg']}")
            emit(f"citecheck: {len(files)} document(s), {n_cites} author-year citation(s) in their text, {n_entries} "
                 f"entr{'y' if n_entries == 1 else 'ies'} under `## {cfg.entry_heading}`; {len(problems)} problem(s); "
                 "a numbered citation, a key or a footnote is not read, and `library check` ties the entries to cards"
                 + (f"; {len(latex)} LaTeX document(s) not read, `library check` holding each \\cite to its .bib" if latex else ""))
            if problems:
                out["ok"] = False
        elif a.cmd == "related":
            c = by_ref(cards, a.ref)
            rows = related_cards(cfg, cards, c)
            out["records"] = [dict(summary_of(cfg, o), why=why) for _, o, why in rows]
            for _, o, why in rows:
                emit(line_of(o, "; ".join(why)))
            emit(f"{len(rows)} related card(s)")
        elif a.cmd == "cited":
            c = by_ref(cards, a.ref)
            sites = citing_sites(cfg, cards).get(c.key, [])
            out["records"] = [summary_of(cfg, c)]
            out["sites"] = [{"path": p, "line": n, "text": t} for p, n, t in sites]
            for p, n, t in sites:
                emit(f"{p}:{n}: {t[:160]}")
            emit(f"{cfg.cite_prefix}{c.key} cited at {len(sites)} site(s); read: {', '.join(cfg.scan) or 'no path configured'}")
        elif a.cmd == "entries":
            ents = tied_entries(cfg, cards)
            if a.untied:
                ents = [e for e in ents if len(e["keys"]) != 1]
            out["entries"] = ents
            for e in ents:
                emit(f"{e['doc']}:{e['line']}: {' + '.join(e['keys']) or 'NO CARD'} | {e['entry'][:180]}")
            emit(f"{len(ents)} reference entr{'y' if len(ents) == 1 else 'ies'} under `## {cfg.entry_heading}`"
                 + (" or cited from a .bib" if any(e.get("tex") for e in ents) else "")
                 + (" in: " + ", ".join(cfg.entry_docs) if cfg.entry_docs else "; no document bound"))
        elif a.cmd == "pages":
            out["pages"] = pages_manifest(cfg)
            if not as_json:
                print(json.dumps(out["pages"], ensure_ascii=False, indent=1))
        elif a.cmd == "keys":
            out = {"ok": not broken, "cite_prefix": cfg.cite_prefix,
                   "cards": {k: {"state": c["state"], "grade": c.grade,
                                 "extracts": [e["id"] for e in parse_extracts(sections(c.body).get("Extracts", ""))[0]]}
                             for k, c in sorted(cards.items())},
                   "problems": broken}
        elif a.cmd == "index":
            text = render_index(cfg, cards)
            if a.check:
                stale = not cfg.index.is_file() or cfg.index.read_text(encoding="utf-8") != text
                out["stale"] = stale
                emit(f"index {'STALE' if stale else 'fresh'}: {rel(cfg, cfg.index)}")
                if stale:
                    out["ok"] = False
            else:
                make_dirs(cfg.dir)
                write_whole(cfg.index, text)
                commit()
                emit(f"wrote {rel(cfg, cfg.index)}")
        elif a.cmd == "check":
            problems, cov = validate(cfg, cards, broken, today)
            out["problems"], out["coverage"] = problems, cov
            for p in problems:
                emit(f"{p['path'] or p['key'] or '-'}: {p['code']} {p['msg']}")
            emit(f"library check: {cov['cards']} card(s); {len(problems)} problem(s); registered: "
                 + (", ".join(f"{n} {g}" for g, n in cov["registered"].items()) or "none")
                 + f"; excluded {cov['excluded']}; copies {cov['copies_present']} verified, "
                 f"{cov['copies_absent']} recorded and not on disk, {cov['copies_no_text']} with no text in them, "
                 f"{len(cov['copies_by_hand'])} obtained by hand"
                 + (f" and tracked under {cov['kept']}" if cov["kept"] else " and needing a backup outside the store")
                 + (" (the keys under --json)" if cov["copies_by_hand"] else "")
                 + f"; store {cov['store'] or 'no store bound'}; kept {cov['kept'] or 'not named: a copy obtained by hand goes to the store'}; "
                 f"reflow via {cov['reflow']}; citing sites are computed from: {', '.join(cov['scan']) or 'no path bound'}")
            if cov["text_rederived"]:
                emit(f"kept text: derived again for {cov['text_rederived']} cop{'y' if cov['text_rederived'] == 1 else 'ies'}, "
                     "the record of what made it being absent or another text command being bound")
            emit(f"fields: {cov['from_resolver']} card(s) written by a resolver, {cov['from_hand']} typed by hand; "
                 + (f"{cov['verified']} verified against a resolver, the oldest on {cov['verified_oldest']}" if cov["verified"]
                    else "none verified against a resolver")
                 + "; no resolver is asked here (`library verify` is online and on demand)")
            emit(f"internal documents: {cov['internal']} card(s) naming a file of the project; "
                 + (f"every file under {', '.join(cov['internal_dirs'])} has one" if cov["internal_dirs"] else "no directory is bound")
                 + "; no bound document's reference entry may be tied to one")
            emit(f"extracts: {cov['extracts']} extract(s), {cov['extracts_anchored']} borne out by a kept copy"
                 + "".join(f", {n} unanchored — {k}" for k, n in cov["extracts_unanchored"].items())
                 + "; a quotation and a numbered locator are looked for in the kept text, a restatement is not judged")
            emit(f"watch: {cov['watches']} watch(es), {cov['watch_never_run']} never run, {cov['watch_seen']} identifier(s) seen; "
                 f"{cov['candidates']} candidate(s) proposed, {cov['candidates_excluded']} set aside; "
                 "no interface is asked here and no run is due: `library watch` looks when it is run")
            emit(f"entries: {cov['entries']} reference entr{'y' if cov['entries'] == 1 else 'ies'}"
                 + (f" in {cov['entry_docs']} document(s) of {', '.join(cov['entry_globs'])}" if cov["entry_globs"] else " (no document bound)")
                 + f", tied to {cov['tied_cards']} card(s)"
                 + (" — by read grade: " + ", ".join(f"{n} {g}" for g, n in cov["tied_grades"].items()) if cov["tied_grades"] else "")
                 + f"; {cov['untied_cards']} registered card(s) no entry cites; a work a document names outside its entries is not read"
                 + (f"; {cov['bibitems']} cited key(s) that only a \\bibitem holds are not read" if cov.get("bibitems") else ""))
            if problems:
                out["ok"] = False
                emit(f"to reproduce: `library check{' --staged' if a.staged else ''}` at the project root, the library skill's scripts/library.py; "
                     "where no skill is loaded, `pre-commit run library-check --all-files`")
        else:
            raise Refused("no command (see --help)")
    except Refused as e:
        out["ok"], offline = False, offline or isinstance(e, NotRun)
        out["problems"].append({"code": "REFUSED", "key": None, "path": None, "msg": str(e)})
        if not quiet and not as_json:
            print(f"library: {'could not run' if isinstance(e, NotRun) else 'refused'} — {e}", file=sys.stderr)
    if as_json and not quiet:
        print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    return (0 if out["ok"] else 2 if offline else 1), out


# The words a session reaches for that are no command here, each with the way it goes (`unknown_command`).
USUAL_WORDS = {
    "grade": "`read KEY --grade GRADE` records how far a work was read",
    **dict.fromkeys(("add", "new", "cite"), "`register` adds a work's card"),
    **dict.fromkeys(("list", "ls", "search"), "`find WORDS` lists cards, `show KEY` one card"),
    **dict.fromkeys(("tag", "comment"), "`note KEY --note … --tag T` adds a dated note and tags"),
    **dict.fromkeys(("edit", "update", "set"), "`type KEY …` corrects a work's own fields"),
    "quote": "`extract KEY ID --at … --quote …` adds an addressed extract",
}


def unknown_command(parser, word, usual):
    """The refusal for a subcommand that does not exist, or None where `word` is one (or a flag): the way the
    usual word for it goes, and the nearest names, in place of argparse's list of every choice."""
    names = [n for act in parser._actions if isinstance(act, argparse._SubParsersAction) for n in act.choices]
    if not word or word.startswith("-") or word in names:
        return None
    near = difflib.get_close_matches(word, names, n=3, cutoff=0.6)
    return (f"no command {word!r}" + (f": {usual[word]}" if word in usual else "")
            + (f"; the nearest: {', '.join(near)}" if near else "") + f"; `{parser.prog} --help` lists every command")


def refused(command, msg, as_json):
    """A refusal before any command ran, in the answer's own shape under --json."""
    if as_json:
        print(json.dumps({"ok": False, "command": command, "problems": [{"code": "REFUSED", "key": None, "path": None, "msg": msg}]},
                         ensure_ascii=False, indent=1))
    else:
        print(f"library: {msg}", file=sys.stderr)


def main():
    """The command line; a crash exits 2, could not run, never 1, which says problems were found.  A run stopped by SIGINT or SIGTERM
    exits 130 with one line."""
    _SAID[0] = ""
    try:
        with contextlib.nullcontext() if "--selftest" in sys.argv else batch_signals() as hush:
            try:
                rc = _main()
                with contextlib.suppress(OSError):  # printed here, where a blocked pipe can still be stopped; a closed one is told at exit
                    sys.stdout.flush()
                return rc
            except KeyboardInterrupt:
                if hush:
                    hush()
                say_interrupted("library")
                return 130
    except Exception:
        traceback.print_exc()
        print("library: could not run (the error above)", file=sys.stderr)
        return 2


def _main():
    if "--selftest" in sys.argv:
        return selftest()
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--root")
    pre.add_argument("--json", action="store_true")
    pre.add_argument("--today")
    known, rest = pre.parse_known_args()
    # the global flags are read wherever they stand (`library check --json` as well as `library --json check`)
    argv = (["--json"] if known.json else []) + (["--root", known.root] if known.root else []) \
        + (["--today", known.today] if known.today else []) + rest
    if not rest or rest[0] in ("-h", "--help"):  # the command list needs no bindings file
        build_parser().print_help()
        return 0
    msg = unknown_command(build_parser(), rest[0], USUAL_WORDS)
    if msg:  # a guessed verb: its way and the nearest names, not the whole list
        refused(rest[0], msg, known.json)
        return 2
    if "-h" in rest or "--help" in rest:  # a subcommand's flags need none either
        build_parser().parse_args(rest)
        return 0
    if rest and rest[0] == "init":
        a = build_parser().parse_args(["init"] + rest[1:])
        if a.print_instructions:  # the paragraphs to compare an instructions file with: nothing written, nothing refused
            try:  # the project's root, found upward as every command finds it; the working directory where none stands
                where = Path(known.root).resolve() if known.root else find_root(os.getcwd())
            except Refused:
                where = Path(os.getcwd()).resolve()
            text = init_instructions(where)
            print(json.dumps({"ok": True, "command": "init", "instructions": text}, indent=1) if known.json else text, end="" if not known.json else "\n")
            return 0
        try:
            root = Path(known.root).resolve() if known.root else Path(os.getcwd()).resolve()
            written = do_init(root, a)
        except Refused as e:
            refused("init", str(e), known.json)
            return 1
        if known.json:
            print(json.dumps({"ok": True, "command": "init", "written": written}, indent=1))
        else:
            for w in written:
                print(f"wrote {w}")
            print()
            print(INSTRUCTIONS.format(dir=a.dir))
        return 0
    if rest[0] == "check" and build_parser().parse_args(rest).staged:
        try:
            root = Path(known.root).resolve() if known.root else find_root(os.getcwd())
        except Refused as e:
            refused(rest[0], str(e), known.json)
            return 2
        return check_staged(root, argv, known.json, "library.toml")
    try:
        root = Path(known.root).resolve() if known.root else find_root(os.getcwd())
        cfg = Config(root)
    except Refused as e:
        refused(rest[0], str(e), known.json)
        return 2
    rc, _ = dispatch(cfg, argv)
    return rc


if __name__ == "__main__":
    sys.exit(main())
