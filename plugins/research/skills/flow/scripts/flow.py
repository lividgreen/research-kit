#!/usr/bin/env python3
"""flow — the CLI, validator and index for a typed flow of work.

Records live as one Markdown file each, front matter plus a prose body, under the
directory `flow.toml` names.  Six kinds:

  idea       a thought not yet formed, any card's early stage; open | consumed | removed
  task       a unit of work, across the main axis; open | done | aborted | removed  (closed tasks move
             to the archive); its tags say what it is, it may carry a due date and a post-done instruction
  question   what we have to answer to move the research; open | answered | wrong | impossible | removed;
             its body says what counts as an answer, and it may serve goals and directions
  finding    a CHECKABLE claim: each evidence item is form:target, the form one of [evidence] forms (the kit
             ships formal, statistical, peer-reviewed, stated, reference), resolved by its shape; the forms it
             carries are its trust, unless it carries an `exception` (a person's direction, in a note) that lets an item
             be of another form the flow knows; standing | removed (a finding found false is removed)
  goal       a destination the owner forms, its body saying what reached means; open | reached | given_up
  direction  the owner's dated statement of where the research moves; open | closed

Five links: `references` on every kind, the general one with no rule; a question's `answered_by` (the finding
that settles it), `blocked_by` on a question or a task (a map of date, on and reason: blocked while an item of
`on` holds) and `serves` (goals and directions); an idea's `consumed_by` (the cards that name it in `references`).
An idea's `consumed_by` fills while the idea is open: the script writes it with the reference, at a mint with
`--ref IDEA` and by `flow ref`, and `flow consume IDEA` closes the idea once it is fully processed.
Ideas, questions and tasks are cards, and live in decks and hands: `owner` is the deck (a name of `[hand]`, or null for
the common one), `drawn` the hand (the date of the present hold, or null), `started` the date of the first draw.  A card's
standing is calculated and never stored: held (in a hand), parked, blocked, or ready (a refill may draw it now).
An open question or an open task may be parked (by decision) and blocked (by what it waits on), both at once;
it keeps its rank, and the lists mark the wait.  A park names its reason and its revival (what would bring the card back);
where the revival is the person's word, the revival reads `on the owner's word` and the card carries the tag `revival-owner`,
which an unpark or a restate removes (the script writes and reads neither phrase: the agent passes both).  A transition's
`changed` line gives a parked card's standing as `parked since DATE`.  A card closed with success is in the discard pile,
a removed or broken one in the graveyard; no file moves for a pile.

Every record carries a `title`, a line of at most `[card] title_max` characters (100) that says what the card is, and a
`summary`, one paragraph of at most `[card] summary_max` characters (500) that explains it, or null.  An idea, a question
and a task carry a `value`, one of `[card] values` (low, medium, high, in rising order) or null while nobody has judged it; a finding
carries one too, optional: a finding without the key reads as not judged.

Transitions (the only writers of state and links).  Every mint takes the title as its positional, --summary S, --ref ID
(repeatable), --tag T (repeatable), --source S and --body FILE; an idea, a question, a task and a finding are refused with
no --summary, a goal and a direction may have none:

  flow idea TITLE [--value V] [--for O]                        an open idea, in O's deck (the common deck without --for)
  flow question TITLE [--serves ID]... [--size s] [--value V] [--for O]    an open question
  flow task TITLE [--size s] [--value V] [--due YYYY-MM-DD] [--after A] [--for O]  an open task, placed below the
                                 ranked question it references
  flow finding TITLE --evidence FORM:TARGET... [--answers Q] [--value V] [--exception NOTE]   a standing finding; --answers Q closes
                                 Q answered by it; --exception NOTE, on a person's direction, lets its items be of a form outside [evidence] forms
  flow finding TITLE --compose ID ID... [--evidence ...]       a composite: the parts in references, their evidence its own
  flow goal TITLE  |  flow direction TITLE                     the owner's, minted and closed on the owner's word
  flow draw ID --owner O         a ready idea, question or task into O's hand (hand limit from flow.toml)
  flow return ID --note N        a held card out of the hand, into its owner's deck
  flow pass ID --to O|common --note N   a card, held or not, into another deck, out of any hand
  flow make T --resolution FILE                                active -> done, archived, `closed: {date}` the day; its `after` printed
  flow abort T --reason R [--resolution FILE]                  a started task -> aborted, archived
  flow answer Q --by F           question(open) -> answered by F
  flow impossible Q --by F       question(open) -> impossible, F the finding that shows it
  flow wrong Q --reason R        question(open) -> wrong
  flow reopen ID --reason R      a closed question, or a consumed idea -> open, a dated note keeping what it was
  flow remove ID --reason R      idea(open) | question(open) | task(open, never started) | finding(standing) -> removed;
                                 a finding that answered a question prints it with `flow reopen` and `flow remove`, the check failing it (V25)
  flow consume IDEA              an open idea whose consumed_by lists a card -> consumed: fully processed
  flow reach G --reason R  |  flow giveup G --reason R  |  flow drop D --reason R
  flow evidence F FORM:TARGET... evidence added to a standing finding: its trust raised
  flow evidence F --replace OLD NEW  |  flow evidence F --retire OLD --reason R    an item whose file is gone, swapped
                                 or retired, the dated note in the body keeping what it was
  flow evidence --from FILE | --replace-from FILE | --retire-from FILE  many findings in one run, FILE or `-` for the standard
                                 input holding one JSON object a line: {"id", "evidence"} adds items, {"id", "old", "new"}
                                 swaps one, {"id", "old", "reason"} retires one; every row checked first, one bad row writes nothing
  flow evidence --move OLD NEW | --move-from FILE  in every standing finding, each item under the path OLD, form:path,
                                 swapped for the same item under NEW (--move repeatable; FILE's rows {"old", "new"}):
                                 whole path components, the longest OLD winning, the pairs applied at once, all or none
  flow crosscheck F --by WHO --body FILE  |  flow crosscheck --from FILE    who read a standing finding beyond the session
                                 that minted it, and the day, in its `crosscheck`, FILE a dated note of what was opened and what was
                                 not checked; --from takes one JSON object a line, {"id", "by", "body"}, all or none.  A change of
                                 its title, summary or evidence clears it (a path's move keeps it), the clearing said and noted
  flow park ID --reason R --revival V [--tag T]  |  flow unpark ID [--note N]     an open question or an open task
  flow block ID --on X... --reason R     |  flow unblock ID [--on X] [--note N]
                                 X a task's or a question's id, a date alone (YYYY-MM-DD) or words
  flow rank ID N [--insert]  |  rank --set ID...  |  rank ID --clear     an open idea, question or task
  flow checked ID...             refresh an open question's last-checked date
  flow set ID FIELD VALUE        title (every kind, the old one kept in the body, or made the summary with --to-summary),
                                 summary (every kind; none clears it), size (question, task), value (idea, question,
                                 task, finding; none clears it), due | after (task), exception (finding; none clears it,
                                 refused while an item is of a form outside [evidence] forms)
  flow set --from FILE           many sets in one run: FILE, or `-` for the standard input, holds one JSON object a row,
                                 {"id", "field", "value"} with "note" and "to_summary": true where there are any; a row
                                 refused stops nothing, one markdownlint run and one index rebuild close the run
  flow ref ID +X -Y...           a record's references: +X adds one, -Y removes one
  flow serves Q +G -D...         an open question's goals and directions
  flow tag ID +T -U...           a record's tags after its mint: +T adds one, -U removes one, the rest kept
  flow note ID --body FILE       FILE's text appended to the record's body under today's date; no field changes

A transition that changes a record's state, or parks, unparks, blocks or unblocks it, names the records that refer
to it, which may need a follow-up; it refuses nothing for them.

Views: find, show, about, table (the hands, the decks and the piles as they lie), graph, state (the cold-start bundle), directions, tags, artifacts, parts, forms, index [--check | --print],
check; `pages` (the dashboard's page manifest); `--json` on every command.

  flow forms [--drop FORM]... [--plan FILE]  a read, no record written: each evidence form with whether [evidence] forms and `offered` hold it and
                                 how many standing findings carry it; --drop FORM the findings that keep an item of another accepted form
                                 (each with the items that would go) and those left with none (each with the question it answers); --plan
                                 FILE (`-`, the standard output) the first group as the rows of `flow evidence --retire-from`
  flow state --check             what a machine sees of a freeze: the log's top entry today's where the tree
                                 changed since the newest committed entry and, where it is dated today, holding a
                                 Freeze paragraph, every record changed since then named by a line
                                 the log gained since that commit; a note where no git remote is configured;
                                 the cards each hand holds printed, each with its drawn date and its age
  flow doctor [--fix] [--all]    every record and binding written in an older model's words, and what it reads
                                 now; --fix writes every edit whose line states it, the rest left to the hand,
                                 and adds one log entry naming each class and the records it wrote;
                                 --fix also writes `[evidence] offered` where flow.toml lacks the key, with
                                 every form the flow knows, and adds a form of `forms` the key lacks
  flow log add FILE [--freeze]   one entry at the top of the log, reflowed and linted as a record is; --freeze adds the entry's
                                 Freeze paragraph, `**Freeze.** TODAY.`, at its end where FILE holds none
  flow log archive --before DATE the older entries moved verbatim, one file per month, into `[paths] log_archive`
  flow reflow --check PATH...    the lines of the project's other prose that are not one sentence per line (the
                                 generated index is left out)
  flow reflow --as DEST DRAFT    a draft checked as if appended to DEST (a file or a record's id): the reflow,
                                 then markdownlint
`flow init [--records DIR] [--log FILE] [--owner O]... [--force]` writes a project's `flow.toml`, its
directories and its inbox, and prints the paragraph the project's instructions should carry.
A goal and a direction are minted and closed on the owner's word alone; a question names them by id in
`serves`, which their closing leaves as it is.
A referred work is not a record: it is a card in the reference library the project binds
(`[library] command` in `flow.toml`).  A record cites one by the library's cite prefix and the
card's key, and `check` asks the library whether each cited key exists and how it was read.
Exit 0 applied / 1 refused or a violation / 2 could not run.  `--selftest` builds a
temporary tree, runs the happy path and then plants one defect per invariant.

Standard library only (Python 3.11 or later).  Front matter is the YAML subset this file reads
and writes itself — `field: scalar`, a block list of scalars, a one-level block map, scalars
plain or quoted as PyYAML writes them — so a record written by an older PyYAML build reads back.
Bodies are reflowed to one sentence per line through the project's reflow module when
`flow.toml` names one (a built-in splitter otherwise), and every write is followed by a
markdownlint delta check when markdownlint is on PATH: a NEW violation reverts the write.
The index is a pure function of the records; `check` fails when the committed copy drifts.
"""

import argparse
import contextlib
import copy
import datetime as dt
import difflib
import hashlib
import html
import importlib.util
import io
import json
import os
import posixpath
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
import traceback
from collections import Counter, defaultdict
from pathlib import Path

TYPES = ("idea", "question", "task", "finding", "goal", "direction")
STATES = {
    "idea": ("open", "consumed", "removed"),
    "question": ("open", "answered", "wrong", "impossible", "removed"),
    "task": ("open", "done", "aborted", "removed"),
    "finding": ("standing", "removed"),
    "goal": ("open", "reached", "given_up"),
    "direction": ("open", "closed"),
}
CLOSED_TASK = ("done", "aborted", "removed")
SETTLED = (*CLOSED_TASK, "answered", "wrong", "impossible")  # a record a block waits on no longer holds it
SCHEMA = {
    "idea": ("id", "type", "state", "title", "summary", "source", "references", "value", "owner", "drawn", "started", "rank",
             "consumed_by", "closed", "origin", "created", "tags"),
    "question": ("id", "type", "state", "title", "summary", "references", "size", "value", "owner", "drawn", "started", "checked",
                 "parked",
                 "blocked_by", "rank", "serves", "answered_by", "closed", "origin", "source", "created", "tags"),
    "task": ("id", "type", "state", "title", "summary", "references", "size", "value", "owner", "drawn", "started", "due", "after",
             "rank",
             "parked", "blocked_by", "closed", "origin", "source", "created", "tags"),
    "finding": ("id", "type", "state", "title", "summary", "evidence", "references", "value", "exception", "crosscheck", "closed", "origin", "source", "created", "tags"),
    "goal": ("id", "type", "state", "title", "summary", "references", "closed", "origin", "source", "created", "tags"),
    "direction": ("id", "type", "state", "title", "summary", "references", "closed", "origin", "source", "created", "tags"),
}
# The fields a record may lack and read as it does today: a finding's value, absent until it is minted with one or judged,
# its exception, absent unless a person directed one, and its crosscheck, absent until a second reader's check is recorded.
OPTIONAL = {"finding": ("value", "exception", "crosscheck")}
LIST_FIELDS = ("references", "serves", "evidence", "consumed_by", "tags")
# The limits of a card's title and summary, in characters, where `[card]` of flow.toml binds none.
TITLE_MAX, SUMMARY_MAX = 100, 500
# The levels of a card's value, in rising order, where `[card] values` of flow.toml binds none.
VALUES = ("low", "medium", "high")
# The kinds whose mint is refused with no summary: a goal and a direction may have none.
NEEDS_SUMMARY = ("idea", "question", "task", "finding")
# The five links between records: `references` the general one, with no rule; the others each with its own.
LINKS = ("references", "answered_by", "blocked_by", "serves", "consumed_by")
# The five evidence forms the kit ships, the words a finding's trust is read from; a project picks the ones it
# accepts in [evidence] forms and adds its own.
SHIPPED_FORMS = ("formal", "statistical", "peer-reviewed", "stated", "reference")
# The forms the flow resolves itself; any other may be bound to a resolver in [evidence.resolvers], and `formal` is
# asked of the formal plugin's resolver when the project has a formal.toml.
OWN_FORMS = ("statistical", "peer-reviewed", "stated", "reference")
# The version of the protocol the flow speaks with a resolver, `formal resolve --protocol` the one the kit ships;
# tests/run.py holds it equal to formal.py's own.
RESOLVER_PROTOCOL = 1
# The words of the models before this one, which `flow doctor` names and the check refuses: states and fields
# renamed, and fields dropped, each with what it reads now.
OLD_STATES = {"abandoned", "decomposed"}
OLD_TASK_STATES = {"ready", "active"}  # a task's state held its place in the flow until v0.9.0; the standing is calculated now
# The three kinds of card, which live in decks and hands; findings, goals and directions are held by nobody.
CARDS = ("idea", "question", "task")
COMMON = "common"  # the word that names the common deck in the commands: `owner` null
OLD_FIELDS = {"abandoned": "closed", "derived_from": "references", "blocked": "blocked_by"}
MOVED_FIELDS = {
    "abandoned": "`closed`", "derived_from": "`references`", "blocked": "`blocked_by`",
    "parent": "an entry of `references`", "requires": "entries of `references`", "depends_on": "entries of `references`",
    "question": "an entry of `references`", "direction": "an entry of `serves`",
    "kill": "words in the body", "criterion": "words in the body", "dod": "words in the body", "horizon": "words in the body",
    "why_now": "words in the body", "first_move": "words in the body",
    "kind": "a tag", "rider": "the tag `rider`", "status": "the forms of the evidence, and the tag `refuted`",
    "paper": "a reference like any other",
}
DROPPED_FIELDS = {"idea": (), "question": ("parent", "kill", "criterion", "why_now", "first_move", "direction", "kind"),
                  "task": ("question", "kind", "requires", "dod", "why_now", "first_move", "rider"),
                  "finding": ("question", "status", "paper", "depends_on"), "goal": ("criterion", "horizon"), "direction": ()}
# the fields whose words move to the body, in the order the doctor writes them (`kill` the criterion's older name)
BODY_FIELDS = ("kill", "criterion", "dod", "horizon", "why_now", "first_move")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FENCE = "---"


class Refused(Exception):
    pass


class NotRun(Refused):
    """A check that could not run — a file it was given is missing, an owner not named — exits 2, never 1."""


# --- the release the setup last brought the project to ([kit] release) -------

RELEASE_TAG = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
# how an older plugin, or an older hooks' pin, is moved to the release a project was brought to elsewhere
KIT_MOVE = ("`claude plugin marketplace update research-kit`, then `claude plugin update research@research-kit --scope project` "
            "and a restart of the session; for remote hooks, `prek autoupdate` (or `pre-commit autoupdate`)")


def release_key(tag):
    """A release tag as a tuple to order by (`v0.7.0` -> (0, 7, 0)); None for anything else."""
    m = RELEASE_TAG.match(str(tag or ""))
    return tuple(int(g) for g in m.groups()) if m else None


def script_version():
    """This script's release: `v` + the `metadata.version` of the flow skill's SKILL.md beside it, or of the
    research-kit package the remote hooks install it in; None for a copy of the script alone, which then refuses
    nothing on the project's `[kit] release`."""
    try:
        fm = (Path(__file__).resolve().parent.parent / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
        m = re.search(r'^\s+version: "([^"]+)"', fm, re.M)
        if m:
            return "v" + m.group(1)
    except (OSError, IndexError):
        pass
    if __package__ == "research_kit":
        try:
            from importlib import metadata
            return "v" + metadata.version("research-kit")
        except Exception:  # an install with no metadata: no version to hold the project to
            return None
    return None


def kit_ahead(cfg):
    """Where flow.toml's `[kit] release` is newer than this script, the refusal's words: the project was brought to
    that release on another machine or checkout, this plugin (or this hook's pin) is behind it, and an older script
    over newer records and bindings misreads them.  None otherwise, and where either version is unknown."""
    mine, theirs = release_key(cfg.script_version), release_key(cfg.kit_release)
    if not mine or not theirs or theirs <= mine:
        return None
    return (f"flow.toml's [kit] release is {cfg.kit_release} and this flow script is {cfg.script_version}: the project was brought to "
            f"{cfg.kit_release} on another machine or checkout, and an older script misreads newer records and bindings; "
            f"move this plugin to {cfg.kit_release}: {KIT_MOVE}")


def kit_behind(cfg):
    """Where flow.toml's `[kit] release` is older than this script, the line `flow state` prints first; None otherwise."""
    mine, theirs = release_key(cfg.script_version), release_key(cfg.kit_release)
    if not mine or not theirs or theirs >= mine:
        return None
    return f"the setup was last brought to {cfg.kit_release}; this is {cfg.script_version}: run `/research:research-init`"


# --- configuration -----------------------------------------------------------

def find_root(start):
    p = Path(start).resolve()
    for cand in (p, *p.parents):
        if (cand / "flow.toml").is_file():
            return cand
    raise Refused(f"no flow.toml found above {start}")


def find_library(root):
    """The library command when flow.toml binds none: the library skill installed beside this one,
    else `library` on PATH (the hooks' environment, where no skill stands beside), either only where
    a library.toml stands at the root.  Returns the command and the words the coverage line says."""
    if not (root / "library.toml").is_file():
        return [], "no library.toml at the root"
    sibling = Path(__file__).resolve().parent.parent.parent / "library" / "scripts" / "library.py"
    if sibling.is_file():
        return [sys.executable, str(sibling)], "the library skill beside this one"
    on_path = shutil.which("library")
    if on_path:
        return [on_path], "the library command on PATH"
    return [], "library.toml at the root but no library skill beside this one or command on PATH"


def find_resolver(root, here=None):
    """The command that resolves `formal` evidence when flow.toml binds none: the formal plugin's `formal resolve
    --protocol` beside the research plugin, else `formal` on PATH (the hooks' environment, where the package installs
    it beside `flow`), either only where a formal.toml stands at the root.  The plugin is in one of three places, the
    first that is a file, P being the directory four above this script (the plugin's directory in a checkout, the
    version's in Claude Code's cache): beside P, beside P's parent under P's own version, or the `land` skill in the
    directory this one sits in, where the skills were installed flat.  Returns the command and the words the
    coverage line says (`here`, this script's path, is the selftest's to move)."""
    if not (root / "formal.toml").is_file():
        return [], "no formal.toml at the root"
    here = Path(here or __file__).resolve()
    places = []
    if len(here.parents) > 3:  # a path shallower than that has no plugin directory to look beside
        plugin = here.parents[3]
        places += [(plugin.parent / "formal" / "skills" / "land" / "scripts" / "formal.py", "the formal plugin beside the research plugin"),
                   (plugin.parent.parent / "formal" / plugin.name / "skills" / "land" / "scripts" / "formal.py", "the formal plugin beside the research plugin")]
    places.append((here.parent.parent.parent / "land" / "scripts" / "formal.py", "the land skill beside the flow skill"))
    for cand, words in places:
        if cand.is_file():
            return [sys.executable, str(cand), "resolve", "--protocol"], words
    on_path = shutil.which("formal")
    if on_path:
        return [on_path, "resolve", "--protocol"], "the formal command on PATH"
    return [], "formal.toml at the root but no formal plugin beside the research plugin or command on PATH"


class Config:
    @property
    def machine_checked(self):
        """The forms a command resolves in this project: `formal` only where its resolver is bound or found and not switched off
        (`formal = []`, or no formal.toml and no plugin), another form where one is bound; what `--crosscheck owed` counts as machine-checked."""
        return tuple(f for f, (c, _) in self.resolvers.items() if c)

    def __init__(self, root, bare=False):
        """The bindings of the project at `root`; `bare`, the defaults alone where no flow.toml stands there,
        for the commands that read prose and no record (`flow reflow`)."""
        self.root = Path(root)
        if not (self.root / "flow.toml").is_file():
            if not bare:
                raise Refused(f"no flow.toml at {self.root}")
            raw = {}
        else:
            try:
                raw = tomllib.loads((self.root / "flow.toml").read_text(encoding="utf-8"))
            except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
                raise Refused(f"{self.root / 'flow.toml'} does not parse: {e}")
        self.raw = raw
        # the research-kit release the setup last brought the project to, and this script's own
        kit = raw.get("kit", {})
        self.kit_release = kit.get("release") if isinstance(kit, dict) else None
        if self.kit_release is not None and not (isinstance(self.kit_release, str) and release_key(self.kit_release)):
            raise Refused(f"flow.toml: [kit] release {self.kit_release!r} is no release tag (vN.N.N): it names the release "
                          "the setup last brought the project to, which the setup's verify step writes")
        self.script_version = script_version()
        paths = raw.get("paths", {})
        self.kinds = TYPES
        rec_dir = paths.get("records", "records")
        self.research = self.root / rec_dir
        self.records_name = rec_dir
        self.index = self.root / paths.get("index", f"{rec_dir}/INDEX.md")
        self.archive = self.root / paths.get("archive", f"{rec_dir}/archive")
        if not self.archive.resolve().is_relative_to(self.research.resolve()):
            raise Refused(f"flow.toml: [paths] archive {paths.get('archive')!r} is not under the records directory "
                          f"{rec_dir!r}, where the records are read and their ids counted")
        # the directions file of the models before this one, read by `flow doctor` alone: directions are records
        self.directions_file = self.root / paths.get("directions", f"{rec_dir}/directions.md")
        # what the person drops between sessions, read at the start of the next one (the `whatsnext` skill)
        self.inbox = self.root / paths.get("inbox", "INBOX.md")
        self.log = self.root / paths["log"] if paths.get("log") else None
        # where `flow log archive` moves the log's old entries, one file per month: beside the log unless bound
        self.log_archive = self.root / paths["log_archive"] if paths.get("log_archive") else \
            self.log.with_name(self.log.stem + "-archive") if self.log else None
        self.reflow_module = paths.get("reflow_module")
        self.mdlint_config = paths.get("markdownlint_config")
        # Evidence ([evidence]): the forms, the probes register, the anchors a document's items take, and the
        # resolvers a form whose targets another tool owns is asked of.
        ev = raw.get("evidence", {})
        resolvers = ev.get("resolvers", {})
        if not isinstance(resolvers, dict):
            raise Refused("flow.toml: [evidence.resolvers] is a table of a form and the command that resolves it, `formal = [\"formal\", \"resolve\", \"--protocol\"]`")
        self.resolvers = {}
        for f, c in resolvers.items():
            if f in OWN_FORMS or not FORM_WORD.match(f):
                raise Refused(f"flow.toml: [evidence.resolvers] binds {f!r}: a form is one lowercase word, and the flow resolves {', '.join(OWN_FORMS)} itself; "
                              "any other form may be bound")
            words = [c] if isinstance(c, str) else c
            if not isinstance(words, list) or not all(isinstance(w, str) and w for w in words):
                raise Refused(f"flow.toml: [evidence.resolvers] {f} is {c!r}: the whole command, a list of strings (one string is one word); [] turns it off")
            self.resolvers[f] = (words, "flow.toml's [evidence.resolvers]" if words else "disabled in flow.toml's [evidence.resolvers]")
        if "formal" not in self.resolvers:
            self.resolvers["formal"] = find_resolver(self.root)
        # the forms whose targets are a resolver's: the flow reads no path out of them, and holds an item to `form:target`
        # and [evidence] forms alone.  `formal` always; another form once a command is bound to it.
        self.resolved = ("formal", *(f for f, (c, _) in self.resolvers.items() if c and f != "formal"))
        # the forms whose targets are no repository path of the tree (`flow artifacts`, `find --refers`): those, and the library's keys
        self.opaque_forms = ("peer-reviewed", *self.resolved)
        # An item of a declaration's shape, `Path.ext#name` or `Path.ext`: what `flow doctor` reads an item written
        # before the forms as, for any extension but a document's or a probe's.
        ext_rx = r"(?!(?:md|py)(?:#|$))[A-Za-z0-9]+"
        self.probes = ev.get("probes")
        self.ev_decl = re.compile(r"^([A-Za-z0-9_/]+\.(?:%s))#([A-Za-z0-9_.'!?]+)$" % ext_rx)
        self.ev_declfile = re.compile(r"^([A-Za-z0-9_/]+\.(?:%s))$" % ext_rx)
        # The evidence forms the project accepts: of the five the kit ships, and its own words; an item of a
        # form not listed is refused.  Unbound, the five shipped forms.
        forms = ev.get("forms", SHIPPED_FORMS)
        self.forms = tuple(str(f) for f in ([forms] if isinstance(forms, str) else forms))
        # The forms put to the person where the setup asked which to accept: read by `flow forms`, and `flow check` fails one the flow does not know.
        offered = ev.get("offered", ())
        self.offered = tuple(str(f) for f in ([offered] if isinstance(offered, str) else offered))
        for f in self.forms:
            if not re.fullmatch(r"[a-z][a-z0-9-]*", f):
                raise Refused(f"flow.toml: [evidence] forms names {f!r}: a form is one lowercase word (letters, digits, hyphens)")
        # What a document's anchor names, beside a heading: a numbered statement, a word of `statement_words`
        # then its number, and a table row, whose first cell matches `row_id`.  Unbound, the kit's words and ids.
        words = ev.get("statement_words", STMT_WORDS)
        self.stmt_words = tuple(str(w) for w in ([words] if isinstance(words, str) else words))
        for w in self.stmt_words:
            if not w.strip() or w != w.strip() or re.search(r"[#\s\d]", w):
                raise Refused(f"flow.toml: [evidence] statement_words names {w!r}: a statement word is one word with no digit, "
                              "space or `#` (Theorem, Law, §)")
        self.row_id = str(ev.get("row_id", ROW_ID))
        try:
            row_rx = re.compile(self.row_id)
        except re.error as e:
            raise Refused(f"flow.toml: [evidence] row_id {self.row_id!r} is no regular expression: {e}")
        if row_rx.fullmatch("") or row_rx.fullmatch(" "):
            raise Refused(f"flow.toml: [evidence] row_id {self.row_id!r} matches an empty or a blank anchor")
        self.ev_row = re.compile(r"^([^#\s]+\.md)#(%s)$" % self.row_id)
        self.ev_stmt = re.compile(r"^([^#\s]+\.md)#(%s)( ?)(\d+(?:\.\d+)*)$" % "|".join(map(re.escape, self.stmt_words))) \
            if self.stmt_words else re.compile(r"(?!)")
        pre = raw.get("prefixes", {})
        self.prefix = {t: pre.get(t, t) for t in TYPES}
        self.id_width = int(pre.get("id_width", 4))
        self.hand = raw.get("hand", {})
        if COMMON in self.hand:
            raise Refused(f"flow.toml: [hand] names an owner {COMMON!r}, the word that names the common deck in the commands "
                          "(`flow pass ID --to common`, `flow find --deck common`): name the hand otherwise")
        self.owners = tuple(self.hand.keys()) or ("agent",)
        self.sizes = tuple(raw.get("question", {}).get("sizes", ("small", "medium", "large")))
        # [card]: how long a card's title and its summary may be, in characters, and the levels of its value in rising order;
        # those where the section or a key is unset
        card = raw.get("card", {})
        if not isinstance(card, dict):
            raise Refused("flow.toml: [card] is a table of title_max and summary_max, each a number of characters, and values, a list of words")
        limits = {}
        for key, default in (("title_max", TITLE_MAX), ("summary_max", SUMMARY_MAX)):
            v = card.get(key, default)
            if isinstance(v, bool) or not isinstance(v, int) or v < 1:
                raise Refused(f"flow.toml: [card] {key} {v!r} is not a number of characters (1 or more)")
            limits[key] = v
        self.title_max, self.summary_max = limits["title_max"], limits["summary_max"]
        values = card.get("values", list(VALUES))
        if (not isinstance(values, list) or not values or not all(isinstance(v, str) and v.strip() and v == v.strip() for v in values)
                or len(set(values)) != len(values) or "none" in values):
            raise Refused(f"flow.toml: [card] values {values!r} is not a list of distinct words, in rising order, none of them `none` "
                          "(the word that clears a value)")
        self.values = tuple(values)
        # [documents]: the documents compiled from the records.  `globs` the files read (unset or empty: the feature is off),
        # `must` the regular expressions a line matches to be a part that must name a finding, `strict` whether the check
        # fails such a part with no label.
        docs = raw.get("documents", {})
        if not isinstance(docs, dict):
            raise Refused("flow.toml: [documents] is a table of globs, a list of patterns, must, a list of regular expressions, and strict, true or false")
        for key in docs:
            if key not in ("globs", "must", "strict"):
                raise Refused(f"flow.toml: [documents] {key} is no key of the table: it holds globs, must and strict")
        globs, must, strict = docs.get("globs", []), docs.get("must", []), docs.get("strict", False)
        if not isinstance(globs, list) or not all(isinstance(g, str) and g.strip() and not posixpath.isabs(g) and ".." not in g.split("/") for g in globs):
            raise Refused(f"flow.toml: [documents] globs {globs!r} is not a list of patterns, each written from the project root and inside it (`papers/*.md`)")
        if not isinstance(must, list) or not all(isinstance(p, str) for p in must):
            raise Refused(f"flow.toml: [documents] must {must!r} is not a list of regular expressions")
        if not isinstance(strict, bool):
            raise Refused(f"flow.toml: [documents] strict {strict!r} is not true or false")
        self.doc_globs, self.doc_strict, self.doc_must = tuple(globs), strict, []
        for p in must:
            try:
                self.doc_must.append(re.compile(p))
            except re.error as e:
                raise Refused(f"flow.toml: [documents] must {p!r} is no regular expression: {e}")
        # The reference library, when the project has one: the command that answers `keys`
        # with its cite prefix and every card's state and grade.  The flow knows no more of it.
        lib_cmd = raw.get("library", {}).get("command")
        if lib_cmd is None:
            self.library_cmd, self.library_route = find_library(self.root)
        else:
            self.library_cmd = [lib_cmd] if isinstance(lib_cmd, str) else list(lib_cmd)
            self.library_route = "flow.toml's [library] command" if self.library_cmd else "disabled in flow.toml"
        idx = raw.get("index", {})
        self.recent_findings = int(idx.get("recent_findings", 10))
        self.oldest_ideas = int(idx.get("oldest_ideas", 5))
        # how far ahead `flow state` lists the due dates, in days; the index lists them all, since it never reads the day
        self.due_within = idx.get("due_within")
        if self.due_within is not None and (isinstance(self.due_within, bool) or not isinstance(self.due_within, int) or self.due_within < 0):
            raise Refused(f"flow.toml: [index] due_within {self.due_within!r} is not a number of days (0 or more)")
        # any run of digits: the records written before `id_width` was widened keep their narrower ids
        self.id_re = re.compile(r"^(%s)-(\d+)(?:-[a-z0-9-]+)?\.md$" % "|".join(re.escape(self.prefix[t]) for t in TYPES))
        self.type_of_prefix = {self.prefix[t]: t for t in TYPES}
        self._reflow = None

    def has(self, type_):
        return type_ in self.kinds

    def dir_of(self, type_):
        return self.research / (type_ + "s")

    # the project's reflow module, else the built-in splitter
    def reflow(self, text):
        if self._reflow is None:
            fn = None
            if self.reflow_module and (self.root / self.reflow_module).is_file():
                spec = importlib.util.spec_from_file_location("_reflow", self.root / self.reflow_module)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                fn = getattr(mod, "reflow_text", None)
            self._reflow = fn or _builtin_reflow
        return self._reflow(text)

    @property
    def reflow_source(self):
        return self.reflow_module if self.reflow_module and (self.root / self.reflow_module).is_file() else "built-in"


_SENT = re.compile(r"([.?!])([\"”’')\]*`]*)[ \t]+(?=[A-Z0-9*`(\[“\"§_])")
FENCE_RUN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
# The abbreviations the built-in reflow does not split after: the lowercase Latin ones are compared in any case, the capitalised
# ones as spelled, and `et al.` by the `et ` before it.  A project with others (journal names such as `Amer.` and `Math.`) binds
# its own reflow module, which is the escape that exists.
BUILTIN_ABBREVIATIONS = frozenset((
    "cf", "e.g", "i.e", "vs", "resp", "approx", "ibid",
    "Prop", "Thm", "Lem", "Def", "Eq", "Fig", "Sec", "Ch", "No", "Vol", "Eqs", "Figs", "Secs", "Thms", "Props"))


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


def _builtin_reflow(text):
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
            if in_code_span(body, b.start()) or re.match(r"^(?:[-*+](?:[ \t]|$)|\d+[.)](?:[ \t]|$)|#|>|\|)", body[b.end():]) \
                    or re.fullmatch(r"(\*\*|__)(?:[^*_\s]+ ){0,3}[^*_\s]+(?: \([^()]*\))?\.\1", body[start:b.end(2)].strip()):  # a label, **State.**, **Lemma 2 (Jen 1990).**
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


# --- front matter: a YAML subset, read and written here -------------------------------
#
# What a record carries: `field: scalar`, a block list of scalars, a one-level block map.
# Scalars are read as PyYAML writes them (plain, 'single-quoted' with '' doubled, "double-quoted",
# null, true/false, integers) and written back in the same style, so a tree written by an
# older PyYAML build round-trips and a diff shows the field that changed, not the quoting.

_PLAIN_FORBID = re.compile(r"^[-?:,\[\]{}#&*!|>'\"%@`\s]|: | #|:$|\s$|[\x00-\x1f]")
_LOOKS_TYPED = re.compile(r"^(?:[-+]?(?:\d[\d_]*|0x[0-9a-fA-F_]+|0o?[0-7_]+|0b[01_]+)|[-+]?(?:\d[\d_]*)?\.\d+(?:[eE][-+]?\d+)?"
                          r"|[-+]?\d[\d_]*[eE][-+]?\d+|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN)|\d{4}-\d{1,2}-\d{1,2}(?:[Tt ].*)?"
                          r"|\d[\d_]*(?::[0-5]?\d)+(?:\.\d*)?|[-+]?[0-9][0-9_]*:[0-5]?[0-9](?::[0-5]?[0-9])*)$")
_KEYWORDS = {"null", "~", "true", "false", "yes", "no", "on", "off", "y", "n"}


def scalar(v):
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, int):
        return str(v)
    sv = str(v)
    if sv == "":
        return "''"
    if not _PLAIN_FORBID.search(sv) and not _LOOKS_TYPED.match(sv) and sv.lower() not in _KEYWORDS and "\n" not in sv:
        return sv
    if "\n" in sv or re.search(r"[\x00-\x1f\x7f]", sv):
        return json.dumps(sv, ensure_ascii=False)
    return "'" + sv.replace("'", "''") + "'"


def _unescape_double(s, where):
    try:
        v = json.loads(s)
    except ValueError:
        v = None
    if isinstance(v, str):
        return v
    # PyYAML's double-quoted escapes that JSON does not take
    body = s[1:-1]
    out, i = [], 0
    simple = {"0": "\0", "a": "\a", "b": "\b", "t": "\t", "n": "\n", "v": "\v", "f": "\f", "r": "\r",
              "e": "\x1b", " ": " ", '"': '"', "/": "/", "\\": "\\", "N": "\u0085", "_": "\u00a0",
              "L": "\u2028", "P": "\u2029", "'": "'"}
    while i < len(body):
        c = body[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        i += 1
        if i >= len(body):
            raise Refused(f"{where}: bad escape")
        c = body[i]
        if c in simple:
            out.append(simple[c])
            i += 1
        elif c in "xuU":
            n = {"x": 2, "u": 4, "U": 8}[c]
            digits = body[i + 1:i + 1 + n]
            if not re.fullmatch(r"[0-9A-Fa-f]{%d}" % n, digits) or int(digits, 16) > 0x10FFFF:
                raise Refused(f"{where}: bad escape \\{c}{digits}")
            out.append(chr(int(digits, 16)))
            i += 1 + n
        else:
            raise Refused(f"{where}: bad escape \\{c}")
    return "".join(out)


def unscalar(s, where):
    s = s.strip()
    if s in ("null", "~", ""):
        return None
    if s == "true":
        return True
    if s == "false":
        return False
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if s.startswith('"'):
        if not s.endswith('"') or len(s) < 2:
            raise Refused(f"{where}: unterminated double-quoted string")
        return _unescape_double(s, where)
    if s.startswith("'"):
        if not s.endswith("'") or len(s) < 2 or not re.fullmatch(r"'(?:[^']|'')*'", s):
            raise Refused(f"{where}: unterminated single-quoted string")
        return s[1:-1].replace("''", "'")
    if s.startswith(("[", "{")):
        if s in ("[]", "{}"):
            return [] if s == "[]" else {}
        raise Refused(f"{where}: a flow collection is not written here; use the block form")
    return s


def _continued(lines, i, indent):
    """The lines from i on that continue a scalar begun on the line before (PyYAML folds a long
    value at 80 columns): every line indented past `indent` columns, with the blank lines between."""
    more, pad = [], " " * (indent + 1)
    while i < len(lines):
        if not lines[i].strip():
            k = i
            while k < len(lines) and not lines[k].strip():
                k += 1
            if k == len(lines) or not lines[k].startswith(pad):
                break
            more += [""] * (k - i)
            i = k
        elif lines[i].startswith(pad):
            more.append(lines[i])
            i += 1
        else:
            break
    return more, i


def _fold(first, more):
    """A scalar continued on the next lines, folded as YAML folds it: a line break is a space, each
    blank line a newline, and a break escaped in a double-quoted scalar joins with nothing."""
    out, blanks = first.rstrip(), 0
    for seg in more:
        seg = seg.strip()
        if not seg:
            blanks += 1
            continue
        if blanks:
            out += "\n" * blanks
        elif first.lstrip().startswith('"') and (len(out) - len(out.rstrip("\\"))) % 2:
            out = out[:-1]
        else:
            out += " "
        out, blanks = out + seg, 0
    return out


def dump_front(fm):
    out = []
    for k, v in fm.items():
        if isinstance(v, list):
            out += [f"{k}:"] + [f"- {scalar(x)}" for x in v] if v else [f"{k}: []"]
        elif isinstance(v, dict):
            out += [f"{k}:"] if v else [f"{k}: {{}}"]
            for sk, sv in v.items():  # a map's value is a scalar, or a list of scalars (a block on several things)
                out += ([f"  {sk}:"] + [f"    - {scalar(x)}" for x in sv] if sv else [f"  {sk}: []"]) if isinstance(sv, list) else [f"  {sk}: {scalar(sv)}"]
        else:
            out.append(f"{k}: {scalar(v)}")
    return "\n".join(out)


def load_front(text, name):
    fm, lines, i = {}, text.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):(?: (.*))?$", line)
        if not m:
            raise Refused(f"{name}: front matter line {i + 2} is not `field: value`")
        k, rest = m.group(1), (m.group(2) or "").strip()
        if k in fm:
            raise Refused(f"{name}: field {k} twice")
        i += 1
        if rest.startswith("'") and not re.fullmatch(r"'(?:[^']|'')*'", rest):
            # a single-quoted scalar continued on the next lines: a line break folds to a space
            # and a blank line to a newline, as YAML folds it
            parts = [rest]
            while i < len(lines):
                if len(parts) == 1 and re.fullmatch(r"(?:[^']|'')*'", parts[-1]):
                    break
                if len(parts) > 1 and parts[-1] != "" and re.search(r"(?<!')'(?:'')*$", parts[-1]):
                    break
                parts.append(lines[i].strip())
                i += 1
                if re.fullmatch(r"(?:[^']|'')*'", parts[-1]) and parts[-1] != "":
                    break
            folded, buf = [], []
            for seg in parts:
                if seg == "":
                    folded.append(" ".join(buf))
                    buf = []
                else:
                    buf.append(seg)
            folded.append(" ".join(buf))
            text_ = "\n".join(folded)
            if not re.search(r"(?<!')'(?:'')*$", text_):
                raise Refused(f"{name}: the single-quoted value of {k} never closes")
            fm[k] = unscalar(text_, f"{name}: {k}")
            continue
        if rest:
            more, i = _continued(lines, i, 0)
            fm[k] = unscalar(_fold(rest, more), f"{name}: {k}")
            continue
        items, sub = [], {}
        while i < len(lines) and lines[i].startswith(("- ", "  ")):
            if lines[i].startswith("- "):
                more, j = _continued(lines, i + 1, 1)
                items.append(unscalar(_fold(lines[i][2:], more), f"{name}: {k}"))
            else:
                sm = re.match(r"^  ([A-Za-z_][A-Za-z0-9_]*):(?: (.*))?$", lines[i])
                if not sm:
                    raise Refused(f"{name}: front matter line {i + 2} is not `  field: value`")
                j, nested = i + 1, []
                while not sm.group(2) and j < len(lines) and lines[j].startswith("    - "):  # a list under the map's key
                    more, j2 = _continued(lines, j + 1, 5)
                    nested.append(unscalar(_fold(lines[j][6:], more), f"{name}: {k}.{sm.group(1)}"))
                    j = j2
                if nested:
                    sub[sm.group(1)] = nested
                else:
                    more, j = _continued(lines, i + 1, 2)
                    sub[sm.group(1)] = unscalar(_fold(sm.group(2) or "", more), f"{name}: {k}.{sm.group(1)}")
            i = j
        if items and sub:
            raise Refused(f"{name}: field {k} mixes a list and a map")
        fm[k] = items if items else (sub if sub else None)
    return fm


# --- records -----------------------------------------------------------------

class Record:
    __slots__ = ("path", "fm", "body")

    def __init__(self, path, fm, body):
        self.path, self.fm, self.body = path, fm, body

    @property
    def id(self):
        return self.fm.get("id")

    @property
    def type(self):
        return self.fm.get("type")

    def __getitem__(self, k):
        return self.fm.get(k)


def parse(path):
    try:
        text = path.read_text(encoding="utf-8-sig")  # an editor's byte-order mark is not part of the record
    except UnicodeDecodeError as e:
        raise Refused(f"{path}: not UTF-8 ({e.reason} at byte {e.start})")
    return parse_text(path, text)


def parse_text(path, text):
    """A record from its text, `path` naming it in a refusal."""
    if not text.startswith(FENCE + "\n"):
        raise Refused(f"{path}: no frontmatter")
    end = text.find("\n" + FENCE + "\n", len(FENCE))
    if end < 0 and text.endswith("\n" + FENCE):  # a record that is front matter alone, its last newline dropped
        end = len(text) - len(FENCE) - 1
    if end < 0:
        raise Refused(f"{path}: unterminated frontmatter")
    fm = load_front(text[len(FENCE) + 1:end], path.name)
    body = text[end + len(FENCE) + 2:]
    return Record(path, fm, body.lstrip("\n"))


def render(fm, body):
    front = dump_front(fm)
    body = body.rstrip("\n")
    return f"{FENCE}\n{front}\n{FENCE}\n" + (f"\n{body}\n" if body else "")


def load_all(cfg, broken=None):
    """Every record; a file that does not read is a refusal, or, when `broken` is a list (the check's
    way), one V0 problem appended to it so that the check can diagnose the rest of the tree."""
    recs = {}
    if not cfg.research.is_dir():
        return recs
    for p in sorted(cfg.research.rglob("*.md")):
        if not cfg.id_re.match(p.name):
            continue
        try:
            r = parse(p)
            if r.id in recs:
                raise Refused(f"duplicate id {r.id}: {recs[r.id].path} and {p}")
        except Refused as e:
            if broken is None:
                raise
            broken.append({"code": "V0", "id": None, "path": rel(cfg, p), "msg": f"the record cannot be read: {e}"})
            continue
        recs[r.id] = r
    for b in broken or []:  # a file named for a record that reads elsewhere: a stray beside it, most often a guessed name
        m = cfg.id_re.match(Path(b["path"]).name) if b["code"] == "V0" else None
        twin = recs.get(f"{m.group(1)}-{m.group(2)}") if m else None
        if twin is not None and rel(cfg, twin.path) != b["path"]:
            b["msg"] += (f"; {twin.id} is {rel(cfg, twin.path)}, so this file is a stray beside it: its text belongs in that record "
                         f"(`flow note {twin.id} --body FILE` appends a body), and this file goes")
    return recs


def slugify(title):
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s[:40].rstrip("-") or "record"


def next_id(cfg, type_):
    prefix = cfg.prefix[type_]
    n = 0
    if cfg.research.is_dir():
        for p in cfg.research.rglob(f"{prefix}-*.md"):
            m = cfg.id_re.match(p.name)
            if m and m.group(1) == prefix:
                n = max(n, int(m.group(2)))
    if n + 1 >= 10 ** cfg.id_width:
        raise Refused(f"the {type_} ids have reached the width [prefixes] id_width = {cfg.id_width} allows; widen it (the records written so far keep their ids)")
    return f"{prefix}-{n + 1:0{cfg.id_width}d}"


# The configuration markdownlint runs with when the project binds none and keeps none at its
# root: a record's `title:` is the document's title, so MD041 (first line a heading) does not fire on
# every body, and MD001 and MD025 (heading levels, one top-level heading) do not count that title as a
# heading either, as they do by default, so a body may open below `##` or hold a `#` heading; a record
# is one sentence per line, so MD013 (line length) is off; everything else is markdownlint's default.
MDLINT_DEFAULT = ('{"MD013": false, "MD041": {"front_matter_title": "^\\\\s*title\\\\s*:"}, '
                  '"MD001": {"front_matter_title": ""}, "MD025": {"front_matter_title": ""}}\n')
_MDLINT_ROOT_CONFIGS = (".markdownlint.jsonc", ".markdownlint.json", ".markdownlint.yaml", ".markdownlint.yml",
                        ".markdownlint-cli2.jsonc", ".markdownlint-cli2.yaml", ".markdownlint-cli2.cjs", ".markdownlint-cli2.mjs")


_MDLINT_TEMP = [None]
_MDLINT_SAID = set()  # what mdlint_cmd said on the standard error already, once to a run
_MDLINT_STATS = [0, 0.0]  # the times a run started the linter, and the seconds spent in it: the selftest prints both
_MDLINT_STANDIN = [False]  # the selftest's: a linter that starts no process and reports no violation, so the cases that do not test linting spend nothing on it


def mdlint_builtin(cfg):
    """The flow's built-in rules as a file `markdownlint -c` reads, written to a temporary one that `mdlint_done` removes when
    the lint that asked for it ends."""
    if _MDLINT_TEMP[0] is None or not _MDLINT_TEMP[0].is_file():
        fd, name = tempfile.mkstemp(prefix="flow-markdownlint-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(MDLINT_DEFAULT)
        _MDLINT_TEMP[0] = Path(name)
    return _MDLINT_TEMP[0]


def mdlint_done():
    """The temporary configuration removed, the lint that wrote it being over, whatever its result."""
    tmp, _MDLINT_TEMP[0] = _MDLINT_TEMP[0], None
    if tmp is not None:
        tmp.unlink(missing_ok=True)


def mdlint_present(cfg):
    """Whether markdownlint is there to lint with, no lint run and no temporary file left."""
    try:
        return bool(mdlint_cmd(cfg))
    finally:
        mdlint_done()


def mdlint_cmd(cfg):
    """The markdownlint command with the configuration a record's write runs under, or None where it is absent.  A root that
    holds a `.markdownlint-cli2.*` file and none of the plain `.markdownlint.*` ones, with no bound configuration, is linted
    by `markdownlint-cli2` where it is installed, which reads that file; otherwise `markdownlint` runs with the flow's built-in
    rules, and one line on the standard error says the file is not read by it."""
    if _MDLINT_STANDIN[0]:
        return ["standin-markdownlint"]
    exe = shutil.which("markdownlint")  # the path itself, so a Windows `markdownlint.cmd` runs too
    bound = bool(cfg.mdlint_config and (cfg.root / cfg.mdlint_config).is_file())
    has = lambda names: [c for c in names if (cfg.root / c).is_file()]
    plain = has(c for c in _MDLINT_ROOT_CONFIGS if not c.startswith(".markdownlint-cli2"))
    cli2 = has(c for c in _MDLINT_ROOT_CONFIGS if c.startswith(".markdownlint-cli2"))
    if cli2 and not plain and not bound:
        exe2 = shutil.which("markdownlint-cli2")
        if exe2:
            return [exe2]
        if exe:
            if cli2[0] not in _MDLINT_SAID:
                _MDLINT_SAID.add(cli2[0])
                print(f"flow: {cli2[0]} is not read by `markdownlint` (markdownlint-cli2 is not on PATH); "
                      "the lint used the flow's built-in rules", file=sys.stderr)
            return [exe, "-c", str(mdlint_builtin(cfg))]
        return None
    if not exe:
        return None
    cmd = [exe]
    if bound:
        cmd += ["-c", str(cfg.root / cfg.mdlint_config)]
    elif not plain and not cli2:
        cmd += ["-c", str(mdlint_builtin(cfg))]
    return cmd


def mdlint_run(cfg, cmd, paths):
    """One start of the linter over `paths`, counted and timed in _MDLINT_STATS."""
    began = time.monotonic()
    _MDLINT_STATS[0] += 1
    try:
        return subprocess.run(cmd + [str(p) for p in paths], capture_output=True, text=True, cwd=cfg.root)
    finally:
        _MDLINT_STATS[1] += time.monotonic() - began


def mdlint(cfg, path):
    cmd = mdlint_cmd(cfg)
    if not cmd:
        return None
    if _MDLINT_STANDIN[0]:
        return Counter(), ""
    try:
        r = mdlint_run(cfg, cmd, [path])
    except OSError:  # on PATH and yet not runnable: as absent
        return None
    finally:
        mdlint_done()
    return Counter(re.findall(r"\b(MD\d{3})\b", r.stdout + r.stderr)), (r.stdout + r.stderr).strip()


def mdlint_relative(cfg, path):
    """A path as `markdownlint-cli2` prints it, from the project's root, with forward slashes; the path itself where it has none."""
    try:
        return Path(os.path.relpath(path, cfg.root)).as_posix()
    except ValueError:
        return str(path)


def mdlint_many(cfg, paths, chunk=20000, unread=None):
    """markdownlint over many files in one run (more only where the command line would be too long): {path: (a Counter
    of its codes, its report lines)}, or None where markdownlint is absent.  `unread`, a list, gains the files of a run
    whose report cannot be trusted file by file: a line with a code names none of them (a project's own output format),
    the exit is neither 0 nor 1, or it is 1 and no line names a file (a linter that failed)."""
    cmd = mdlint_cmd(cfg)
    if not cmd:
        return None
    found = {p: (Counter(), []) for p in paths}
    if _MDLINT_STANDIN[0]:
        return found
    groups, size = [[]], 0
    for p in paths:
        if groups[-1] and size + len(str(p)) + 1 > chunk:
            groups.append([])
            size = 0
        groups[-1].append(p)
        size += len(str(p)) + 1
    try:
        for group in groups:
            try:
                r = mdlint_run(cfg, cmd, group)
            except OSError:
                return None
            named = stray = False
            for ln in (r.stdout + r.stderr).splitlines():
                codes = re.findall(r"\b(MD\d{3})\b", ln)
                for p in group:
                    if ln.startswith(f"{p}:") or ln.startswith(f"{mdlint_relative(cfg, p)}:"):  # markdownlint-cli2 names a file from the root
                        found[p][0].update(codes[:1])
                        found[p][1].append(ln)
                        named = True
                        break
                else:
                    stray = stray or bool(codes)
            if unread is not None and (stray or r.returncode not in (0, 1) or r.returncode == 1 and not named):
                unread.extend(group)
    finally:
        mdlint_done()
    return found


# The files one transition has touched, oldest first, so a transition refused halfway is undone whole:
# ("file", path, its text before or None where it did not exist) and ("move", source, destination).
_JOURNAL = []


def rollback():
    """Undo what the journal records, newest first, and empty it.  A file that cannot be put back stops no other from
    being restored: the first such error is raised at the end."""
    failed = None
    while _JOURNAL:
        entry = _JOURNAL.pop()
        try:
            if entry[0] == "file":
                _, path, old = entry
                if old is None:
                    path.unlink(missing_ok=True)
                else:
                    write_whole(path, old)
            else:
                _, src, dest = entry
                if dest.exists() and not src.exists():
                    shutil.move(str(dest), str(src))
        except OSError as e:
            failed = failed or e
    if failed:
        raise failed


def record_text(cfg, rec, reflow=True):
    """The text a record is written as: the empty lists of its list fields, its body reflowed (and kept so in `rec`)."""
    for f in LIST_FIELDS:
        if f in rec.fm and rec.fm[f] is None:
            rec.fm[f] = []
    rec.body = cfg.reflow(rec.body) if reflow and rec.body else rec.body
    return render(rec.fm, rec.body)


def save_many(cfg, recs):
    """The records a transition changed, written as one: markdownlint once over them before and once after, and each record
    refused for a code of its own that rose, as when it was written alone (a violation moved from one record to another is new)."""
    write_linted(cfg, {r.path: record_text(cfg, r) for r in recs}, apart=True)


def write_record(cfg, rec, reflow=True):
    """Write `rec` to its path: reflow the body, then refuse (and revert) on a NEW markdownlint code."""
    write_linted(cfg, {rec.path: record_text(cfg, rec, reflow)})
    return rec.path


# The fix for the two rules a body fails most, one line each, added to the refusal where that rule is the one that failed.
MDLINT_FIXES = {"MD032": "MD032: a list needs a blank line before it and after it, also under a sentence line.",
                "MD033": "MD033: angle brackets in prose are read as HTML: put the text between backticks, as `<id>`."}


def lint_files(cfg, paths):
    """markdownlint over `paths` in one run: {path: (a Counter of its codes, its report)}, or None where markdownlint is
    absent.  The files of a run that cannot be read file by file are linted again a run each, so a write of many refuses
    what a single one does."""
    found, each = {}, []
    if paths:
        many = mdlint_many(cfg, paths, unread=each)
        if many is None:
            return None
        found = {p: (codes, "\n".join(lines)) for p, (codes, lines) in many.items()}
    found.update({p: mdlint(cfg, p) for p in each})
    return None if None in found.values() else found


def write_linted(cfg, texts, apart=False):
    """Write each path's text, journaled, then refuse (and revert every one) when markdownlint reports more of
    a code over the files together than before: a violation moved verbatim from one to another is not new.  markdownlint runs
    once over the files before and once after, however many they are, and the refusal names only those whose own count of
    such a code rose.  `apart`, the files being records written one by one before: a code that rose in any file's own count is
    new, whatever the others' counts did."""
    olds = {}
    before = lint_files(cfg, [path for path in texts if path.is_file()])
    for path, text in texts.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        olds[path] = path.read_text(encoding="utf-8") if path.is_file() else None
        _JOURNAL.append(("file", path, olds[path]))
        write_whole(path, text)
    after = lint_files(cfg, list(texts)) if before is not None else None
    if after is None:
        return
    was, now = (sum((codes for codes, _ in found.values()), Counter()) for found in (before, after))
    failed = sorted(k for k, v in now.items() if v > was[k])
    if apart:
        failed = sorted({k for path in texts for k, v in after[path][0].items() if v > (before[path][0][k] if path in before else 0)})
    if failed:
        named = [path for path in texts
                 if any(after[path][0][k] > (before[path][0][k] if path in before else 0) for k in failed)]
        reports = [after[path][1] for path in named if after[path][1]]
        for path, old in olds.items():
            if old is None:
                path.unlink()
            else:
                write_whole(path, old)
        minted = [m.group(1) + "-" + m.group(2) for p, old in olds.items() if old is None for m in [cfg.id_re.match(p.name)] if m]
        said = "nothing was written" + (f", and {', '.join(minted)} {'is' if len(minted) == 1 else 'are'} not taken (the next mint may get "
                                        f"{'it' if len(minted) == 1 else 'them'})" if minted else "")
        raise Refused(f"markdownlint reports NEW violations in {', '.join(rel(cfg, p) for p in named)}: {said}:\n" + "\n".join(reports)
                      + "".join(f"\n{MDLINT_FIXES[k]}" for k in failed if k in MDLINT_FIXES))


def write_whole(path, text):
    """The file replaced in one step: a reader never sees it half-written, and a failure leaves the old file."""
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    except BaseException:  # no temporary file is left behind
        tmp.unlink(missing_ok=True)
        raise


def rel(cfg, path):
    try:
        return str(Path(path).resolve().relative_to(cfg.root))
    except ValueError:
        return str(path)


def check_title(cfg, title):
    """A title as it is written: stripped, never empty, one line, within `[card] title_max` characters; refused otherwise, the
    refusal naming its length, the limit and where the rest goes, the summary."""
    t = (title or "").strip()
    if not t:
        raise Refused("a title is never empty: it says what the card is, in a line")
    if "\n" in t or "\r" in t:
        raise Refused("a title is one line: a newline in it is refused")
    if len(t) > cfg.title_max:
        raise Refused(f"the title is {len(t)} characters, over the limit of {cfg.title_max} ([card] title_max): a title says what the card is "
                      "in a line, and what more there is to say goes in the summary (`--summary`, or `flow set ID summary \"…\"`)\n"
                      f"at the limit it reads: «{t[:cfg.title_max]}»")
    return t


def check_summary(cfg, summary):
    """A summary as it is written: stripped, never empty, one paragraph on one line of the file, within `[card] summary_max`
    characters; refused otherwise, the refusal naming its length, the limit and where the rest goes, the body."""
    t = (summary or "").strip()
    if not t:
        raise Refused("a summary is never empty: write it, or leave it out (`flow set ID summary none` clears one)")
    if "\n" in t or "\r" in t:
        raise Refused("a summary is one paragraph on one line of the file: a newline in it is refused")
    if len(t) > cfg.summary_max:
        raise Refused(f"the summary is {len(t)} characters, over the limit of {cfg.summary_max} ([card] summary_max): a summary explains "
                      "the card in a paragraph, and what more there is to say goes in the body (`--body FILE`, or `flow note ID --body FILE`)\n"
                      f"at the limit it reads: «{t[:cfg.summary_max]}»")
    return t


def check_value(cfg, value):
    """A value as a mint or a check reads it: one of `[card] values`, or None; refused otherwise, with the list."""
    if value not in (None, *cfg.values):
        raise Refused(f"value {value!r} is not one of {', '.join(cfg.values)}, the levels of [card] values, in rising order")
    return value


def new_record(cfg, type_, fields, body="", today=None):
    if fields.get("size") not in (None, *cfg.sizes):
        raise Refused(f"size {fields['size']!r} is not one of {', '.join(cfg.sizes)}")
    check_value(cfg, fields.get("value"))
    fm = {k: None for k in SCHEMA[type_] if k not in OPTIONAL.get(type_, ()) or fields.get(k) is not None}
    for f in LIST_FIELDS:
        if f in fm:
            fm[f] = []
    fm.update({"id": next_id(cfg, type_), "type": type_, "origin": "current", "created": today})
    fm["state"] = "standing" if type_ == "finding" else "open"
    if type_ == "question":
        fm["checked"] = today
    for k, v in fields.items():
        if k not in SCHEMA[type_]:
            raise Refused(f"{type_} has no field {k}")
        if k in fm:
            fm[k] = v
    fm["title"] = check_title(cfg, fm["title"])
    if fm["summary"] is None and type_ in NEEDS_SUMMARY:
        raise Refused(f"{kind_word(type_)} needs a summary: `--summary` gives a brief explanation of what it is, one paragraph of at most "
                      f"{cfg.summary_max} characters, where the title says what it is in a line (a goal and a direction may have none)")
    fm["summary"] = check_summary(cfg, fm["summary"]) if fm["summary"] is not None else None
    path = cfg.dir_of(type_) / f"{fm['id']}-{slugify(fm['title'])}.md"
    rec = Record(path, fm, body)
    write_record(cfg, rec)
    return rec


def move_to_archive(cfg, rec):
    dest = cfg.archive / rec.path.name
    if rec.path.resolve().parent == cfg.archive.resolve():
        return
    cfg.archive.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise Refused(f"{rel(cfg, dest)} already exists: the archive holds a file of that name")
    _JOURNAL.append(("move", rec.path, dest))
    shutil.move(str(rec.path), str(dest))
    rec.path = dest


BODY_HELP = "a file whose text is the body; `-` reads it from the standard input"
RESOLUTION_HELP = "a file whose text is appended under the date as the resolution; `-` reads it from the standard input"


def read_body(path):
    """A body's text from the file named, or from the standard input for `-`, so a one-off body needs no scratch file."""
    if not path:
        return ""
    p = Path(path)
    if path != "-" and p.is_dir():
        raise Refused(f"body file is a directory: {path}")
    try:  # any readable path: a pipe or a process substitution (`--body <(...)`, `/dev/fd/63`) is no regular file
        return sys.stdin.read() if path == "-" else p.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise Refused(f"body file not found: {path}") from None
    except OSError as e:
        raise Refused(f"body file cannot be read: {path} ({e.strerror or e})") from None
    except UnicodeDecodeError as e:
        raise Refused(f"{'the standard input' if path == '-' else path}: not UTF-8 ({e.reason} at byte {e.start})") from None


# A badge is a tag with this prefix: the claim an outside reader would notice, its evidence a dated note of the finding's body.
BADGE_PREFIX = "badge-"


def dated_notes(body):
    """The notes of a body: the text from a line that opens with a date (`YYYY-MM-DD`) to the next such line, one string each."""
    notes = []
    for line in body.split("\n"):
        if re.match(r"\d{4}-\d{2}-\d{2}\b", line):
            notes.append(line)
        elif notes:
            notes[-1] += "\n" + line
    return notes


def append_note(rec, today, text, block=""):
    """A dated note at the end of the body; a file's text after it is set apart by one blank line, so a heading
    or a list it opens with stays a block of its own."""
    note = f"{today} — {text}" + (f"\n\n{block.strip(chr(10))}" if block.strip() else "")
    rec.body = (rec.body.rstrip("\n") + f"\n\n{note}\n") if rec.body.strip() else f"{note}\n"


# --- evidence ----------------------------------------------------------------

# A document's anchor, unless the project binds its own ([evidence] row_id, statement_words): a table row's id, two or
# three capitals, a hyphen, then letters and digits; a numbered statement, one of these words then its number.
ROW_ID = r"[A-Z]{2,3}-[A-Za-z0-9]+"
STMT_WORDS = ("Theorem", "Proposition", "Lemma", "Corollary", "Definition", "Remark", "Fact", "Conjecture", "Example")
EV_ANCHORED = re.compile(r"^([^#\s]+\.md)#(.+)$")  # a document and an anchor: a row, a statement or a heading
EV_PROBE = re.compile(r"^([^#\s]+/[^/#\s]+\.py)$")
EV_URL = re.compile(r"^[a-z][a-z0-9+.-]*://|^(?:mailto|doi|urn):", re.I)  # a scheme: the target is no repository path
EV_KEY = re.compile(r"^([a-z0-9][a-z0-9-]*)(?:#([a-z0-9][a-z0-9-]*))?$")  # a library key, with an extract after `#`
FORM_WORD = re.compile(r"^[a-z][a-z0-9-]*$")
LINK = re.compile(r"\]\((?:<([^>]+)>|([^)\s]+))\)")  # a Markdown link's target, in angle brackets where it holds a space


def split_evidence(item):
    """(form, target) of an evidence item `form:target`; None where it carries no form."""
    form, sep, target = str(item).partition(":")
    if not sep or not target or not FORM_WORD.match(form):
        return None
    return form, target


def evidence_form(item):
    s = split_evidence(item)
    return s[0] if s else None


def forms_of(r):
    """The forms a finding's evidence carries, sorted: its trust, as words."""
    return sorted({f for f in (evidence_form(e) for e in r["evidence"] or []) if f})


def known_forms(cfg):
    """The forms the flow knows, which a finding under an exception may carry beside [evidence] forms: the five it ships, any
    form bound under [evidence.resolvers], and the project's own."""
    return tuple(dict.fromkeys([*SHIPPED_FORMS, *cfg.resolvers, *cfg.forms]))


def outside_forms(cfg, items):
    """The items of `items` whose form is none of [evidence] forms: what a finding carries only under an exception.  An item
    with no form is no item of a form, and is resolve_evidence's to refuse."""
    return [str(e) for e in items or [] if evidence_form(e) not in (None, *cfg.forms)]


def check_exception(text):
    """An exception's note as a mint or a set takes it: one paragraph on one line, never empty; refused otherwise."""
    t = (text or "").strip()
    if not t:
        raise Refused("an exception's note is never empty: it says whose direction it is, the day, and why this finding has no evidence "
                      "of an accepted form (`flow set ID exception none` removes one)")
    if "\n" in t or "\r" in t:
        raise Refused("an exception's note is one paragraph on one line of the file: a newline in it is refused")
    return t


# The findings a run took the exception from, as (id, what it read), said in the command's output.
_LIFTED = []


def lift_exception(cfg, f, today):
    """A finding left with items of [evidence] forms alone carries no exception: the attribute is removed, a dated note keeps
    what it read, and the run says so.  Returns whether it did; the caller writes the record."""
    if f["exception"] is None or outside_forms(cfg, f["evidence"]):
        return False
    old = str(f.fm.pop("exception"))
    append_note(f, today, f"exception removed, the items being of accepted forms alone; it read: {code_span(old)}")
    _LIFTED.append((f.id, old))
    return True


# The findings a run cleared the crosscheck of, as (id, the day it read), said in the command's output.
_CLEARED = []


def clear_crosscheck(f, today, what, fold=False):
    """A finding whose title, summary or evidence changed carries no crosscheck: the attribute is removed, a dated line says what
    changed, and the run says so.  Returns whether it did; the caller writes the record.  The read was of the claim as it stood.
    Where the change has a dated note of its own just written (`fold`), the clearing is one more sentence of it, the two saying
    one thing once."""
    c = f.fm.get("crosscheck") if f.type == "finding" else None
    if c is None:
        return False
    f.fm.pop("crosscheck")
    day = str(c.get("date")) if isinstance(c, dict) else str(c)
    by = c.get("by") if isinstance(c, dict) else None
    who = f"crosscheck of {day}" + (f" by {by}" if by else "")
    if fold and f.body.strip():
        text = f.body.rstrip("\n")
        f.body = text + ("" if text.endswith((".", "!", "?")) else ".") + f" {who[0].upper() + who[1:]} cleared.\n"
    else:
        append_note(f, today, f"{who} cleared: {what}")
    _CLEARED.append((f.id, day))
    return True


def say_cleared(out, recs, emit, kept=None):
    """The crosschecks a run cleared, in the output: a key under `--json` and a line each; `kept` the ids of the records it wrote."""
    done = [(i, d) for i, d in _CLEARED if kept is None or i in kept]
    out["crosschecks_cleared"] = [{"id": i, "date": d} for i, d in done]
    for i, d in done:
        emit(f"crosscheck of {d} cleared: {i}{dash_title(recs, i)}")


def norm_path(target):
    """A repository path as the records compare it: the part before any anchor, root-relative, `./` and doubled
    slashes folded, so `./papers//alpha.md` and `papers/alpha.md` are one path."""
    return posixpath.normpath(target.split("#", 1)[0]) if target else target


def outside_tree(target):
    """True for a path that leaves the tree: absolute, or climbing above the root by `..`; a repository path is
    written from the project root, `papers/alpha.md`, and `/papers/alpha.md` is the machine's."""
    p = norm_path(target)
    return bool(p) and (p.startswith("/") or p == ".." or p.startswith("../"))


OUTSIDE = "outside the tree: a repository path is written from the project root, with no leading `/` and no `..` above it"


def evidence_path(item, opaque=("formal", "peer-reviewed")):
    """The repository path an evidence item names, before any anchor: a probe, a result, a document; None for an
    item of a form whose targets are no path of the tree (`opaque`: a resolver's, or the library's), a URL or a
    path outside the tree."""
    s = split_evidence(item)
    if s is None or s[0] in opaque or EV_URL.match(s[1]) or outside_tree(s[1]):
        return None
    return norm_path(s[1])


def body_links(body):
    """The repository paths a body links, root-relative, each before its anchor: a Markdown link's target that is
    neither a URL nor a bare anchor; a path in backticks is prose."""
    out = []
    for m in LINK.finditer(body or ""):
        t = (m.group(1) or m.group(2) or "").strip()
        if not t or t.startswith("#") or EV_URL.match(t):
            continue
        out.append(norm_path(t))
    return out


def tree_links(body):
    """The body's links that are repository paths of the tree: `body_links` less those outside it, which V24 fails."""
    return [p for p in body_links(body) if not outside_tree(p)]


def ask_resolver(cfg, form, targets, cache):
    """What the form's resolver answers for `targets`, asked once for those not answered yet in `cache`: the request
    `{"protocol": 1, "form": FORM, "items": [TARGET, …]}` on its standard input, one JSON object back,
    `{"protocol": 1, "items": {TARGET: {"ok": true} | {"ok": false, "why": …} | {"unchecked": …}}}`.  Returns the
    state kept under the form: `answers` (a target's verdict as `resolve_evidence` words it: None, the reason, or
    "unchecked: …"), `error` (why the resolver did not answer: a nonzero exit, the limit passed, no JSON object, a
    target not answered; every item of the form is then unchecked), `unchecked` (the reason, where it answered in a
    protocol this flow does not read)."""
    st = cache.setdefault(("resolver", form), {"answers": {}, "error": None, "unchecked": None})
    todo = [t for t in dict.fromkeys(targets) if t not in st["answers"]]
    if st["error"] or st["unchecked"] or not todo:
        return st
    cmd = cfg.resolvers[form][0]
    try:
        r = subprocess.run(cmd, input=json.dumps({"protocol": RESOLVER_PROTOCOL, "form": form, "items": todo}),
                           capture_output=True, text=True, cwd=cfg.root, timeout=60)
        if r.returncode != 0:
            lines = lambda out: [ln.strip() for ln in out.splitlines() if ln.strip()]
            said = (lines(r.stderr) or lines(r.stdout) or [""])[-1]  # the last line: a traceback ends in its message
            raise ValueError(f"exit {r.returncode}" + (f" ({said[:200]})" if said else ""))
        ans = json.loads(r.stdout)
        if not isinstance(ans, dict) or isinstance(ans.get("protocol"), bool) or not isinstance(ans.get("protocol"), int):
            raise ValueError("no JSON object with a `protocol` number")
        if ans["protocol"] != RESOLVER_PROTOCOL:
            st["unchecked"] = f"the resolver for {form} answered in protocol {ans['protocol']}, which this flow does not read (it reads {RESOLVER_PROTOCOL})"
            return st
        if not isinstance(ans.get("items"), dict):
            raise ValueError("no `items` object")
        for t in todo:
            a = ans["items"].get(t)
            if not isinstance(a, dict):
                raise ValueError(f"no answer for {t}")
            if a.get("ok") is True:
                st["answers"][t] = None
            elif a.get("ok") is False:
                st["answers"][t] = str(a.get("why") or "the resolver refuses it")
            elif isinstance(a.get("unchecked"), str):
                st["answers"][t] = f"unchecked: {a['unchecked']}"
            else:
                raise ValueError(f"the answer for {t} is neither ok nor unchecked")
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        st["error"] = f"timed out after 60 seconds" if isinstance(e, subprocess.TimeoutExpired) else str(e)
    return st


def ask_resolvers(cfg, items, cache, extra=()):
    """Every item of a form a resolver answers for, asked of it in one run for each form; `extra` the items of a finding under an
    exception, asked whatever their form."""
    by = defaultdict(list)
    for e in [*items, *extra]:
        s = split_evidence(e)
        if s and (s[0] in cfg.forms or e in extra) and s[0] in cfg.resolved and cfg.resolvers[s[0]][0]:
            by[s[0]].append(s[1])
    for form, targets in by.items():
        ask_resolver(cfg, form, targets, cache)


def _resolve_by_resolver(cfg, form, target, cache):
    """An item of a form whose targets a resolver owns: its verdict, None where it resolves."""
    cmd, route = cfg.resolvers[form]
    if not cmd:
        return f"unchecked: no resolver for {form} ({route})"
    st = ask_resolver(cfg, form, [target], cache)
    if st["error"]:
        return f"unchecked: the resolver for {form} did not answer: {st['error']}"
    if st["unchecked"]:
        return f"unchecked: {st['unchecked']}"
    return st["answers"][target]


HTML_TAG = re.compile(r"<!--.*?-->|</?[A-Za-z][A-Za-z0-9-]*(?:\s[^<>]*)?/?>")
# emphasis by `_`, a run opening before a word and closing after one; an underscore inside a word, `snake_case`, is text
UNDERSCORE_EMPHASIS = re.compile(r"(?<![^\W_])(_+)(?=[^\s_])(.*?[^\s_])\1(?![^\W_])")


def heading_anchor(text):
    """A heading's anchor as GitHub writes it, from the text the heading renders: inline code as written, and
    outside it a link's target, an HTML tag and emphasis dropped (`*`, and `_` around words, not inside one), an
    entity read as its character; then lowercased, every character but a letter, a digit, a hyphen, an underscore
    or a space dropped, each space a hyphen."""
    parts = re.split(r"(`+)(.+?)(?<!`)\1(?!`)", text.strip())  # prose, then (ticks, code) pairs
    out = []
    for k in range(0, len(parts), 3):
        t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", parts[k])
        t = HTML_TAG.sub("", t).replace("\\_", "\0")  # an escaped underscore is text, kept from the emphasis
        while (u := UNDERSCORE_EMPHASIS.sub(r"\2", t)) != t:
            t = u
        out.append(html.unescape(t.replace("*", "").replace("\0", "_")))
        if k + 2 < len(parts):
            out.append(parts[k + 2])
    return re.sub(r"[^\w\- ]", "", "".join(out).lower()).replace(" ", "-")


# a line that opens a block of its own, ending a paragraph: a quote, a list item, a table row, a thematic break;
# a paragraph's lines before a `===` or `---` underline are a setext heading
NOT_PARAGRAPH = re.compile(r"^ {0,3}(?:>|[-*+](?:[ \t]|$)|\d{1,9}[.)](?:[ \t]|$)|\||([-*_])(?:[ \t]*\1){2,}[ \t]*$)")


def heading_places(text):
    """A document's headings, ATX (`## Title`) and setext (`Title` over `===` or `---`), outside code fences and a leading front
    matter block, as (anchor, line, level, title), the line 0-based; a repeated anchor gains `-1`, `-2`, as GitHub numbers them."""
    out, seen, fence, para = [], Counter(), None, []

    def add(title, at, level):
        a = heading_anchor(title)
        out.append((a if not seen[a] else f"{a}-{seen[a]}", at, level, title))
        seen[a] += 1

    lines = text.split("\n")
    start = front_end(lines)
    for n, line in enumerate(lines[start:], start):
        was, fence = fence, fence_after(fence, line)
        if was is not None or fence is not None:
            para = []
            continue
        m = re.match(r"^ {0,3}(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$", line)
        if m:
            add(m.group(2), n, len(m.group(1)))
            para = []
        elif para and re.match(r"^ {0,3}(?:=+|-+)[ \t]*$", line):
            add(" ".join(p for _, p in para), para[0][0], 1 if line.strip().startswith("=") else 2)
            para = []
        elif not line.strip() or NOT_PARAGRAPH.match(line) or (not para and line.startswith("    ")):
            para = []  # a blank line, a block that interrupts the paragraph, or an indented code block
        else:
            para.append((n, line.strip()))
    return out


def heading_anchors(text):
    """The anchors of a document's headings, in its order (`heading_places`)."""
    return [a for a, _, _, _ in heading_places(text)]


def _cached(cache, key, make):
    """The cache's value under `key`, made once: `setdefault` would read or scan on every call."""
    if key not in cache:
        cache[key] = make()
    return cache[key]


def _resolve_document(cfg, target, cache, form="stated"):
    """A row, a numbered statement or a heading of a document of the project: the file, then the anchor in it."""
    m = EV_ANCHORED.match(target)
    if not m:
        return (f"{form} takes a document and an anchor: a statement (doc.md#{cfg.stmt_words[0] if cfg.stmt_words else 'Theorem'} N[.M]), "
                "a row (doc.md#ROW) or a heading (doc.md#its-anchor)")
    doc, anchor = m.groups()
    f = cfg.root / doc
    if not f.is_file():
        return f"{doc} is not a file"
    text = _cached(cache, f, lambda: f.read_text(encoding="utf-8"))
    if cfg.ev_row.match(target):
        return None if re.search(r"^\| *%s *\|" % re.escape(anchor), text, re.M) else f"row {anchor} is not in {doc}"
    s = cfg.ev_stmt.match(target)
    if s:
        said = s.group(2) + s.group(3) + s.group(4)
        if not re.search(r"(^|\*\*|#+ )%s\b" % re.escape(said), text, re.M):
            return f"{said} is not in {doc}"
        return None
    anchors = _cached(cache, (f, "#"), lambda: heading_anchors(text))
    if anchor in anchors:
        return None
    near = difflib.get_close_matches(anchor.lower(), anchors, n=1, cutoff=0.6)
    return (f"#{anchor} is no row ({cfg.row_id}), statement ({', '.join(cfg.stmt_words) or 'none bound'} then a number) "
            f"or heading of {doc}" + (f"; the nearest heading's anchor is #{near[0]}" if near else ""))


def _resolve_probe(cfg, target, cache):
    if not (cfg.root / target).is_file():
        return f"{target} is not a file"
    if not cfg.probes or not (cfg.root / cfg.probes).is_file():
        return "unchecked: no probes register bound ([evidence] probes)"
    text = _cached(cache, cfg.root / cfg.probes, lambda: (cfg.root / cfg.probes).read_text(encoding="utf-8"))
    name = Path(target).name
    listed = {mm.group(1) for line in text.splitlines() if line.startswith("|")
              for mm in [re.fullmatch(r"`([^`]+\.py)`", line.split("|")[1].strip())] if mm}
    return None if name in listed else f"{name} is not listed in the probes register"


def resolve_evidence(cfg, item, cache, lib=None, exception=False):
    """None when the item resolves; 'unchecked: …' where no resolver is bound for it; else the reason.  The form is
    held to [evidence] forms, or under `exception` to any form the flow knows, the target to the shape its form takes: `formal`, and any form the project binds to a
    resolver, whatever the resolver answers for it (`cache` keeps its answers), `statistical` a probe of the
    register or a committed result by its path, `peer-reviewed` a card of the library
    (`lib` its `keys` answer, asked where None), `stated` a row, a numbered statement or a heading of a document of
    the project, `reference` a URL for its form alone or a path for its existence; a document's anchor, under
    `statistical` and `reference` as well, checked as a stated item's is; a form of the project's own, a path for its
    existence and anything else unchecked."""
    s = split_evidence(item)
    if s is None:
        return (f"no form: an item is form:target, the form one of {', '.join(cfg.forms)} "
                "(`flow doctor` names the prefix an older item takes)")
    form, target = s
    if form not in cfg.forms:
        if not exception:
            return (f"form {form!r} is not one [evidence] forms lists ({', '.join(cfg.forms)}): a finding outside them carries an exception, "
                    "on a person's direction (`flow finding … --exception NOTE`, or `flow set ID exception NOTE` on a standing one)")
        if form not in known_forms(cfg):
            return (f"form {form!r} is not one the flow knows ({', '.join(known_forms(cfg))}): an exception lets in a form the flow knows, "
                    "and a project binds a form of its own under [evidence.resolvers]")
    if form in cfg.resolved:  # the resolver's targets: the flow reads no path out of them
        return _resolve_by_resolver(cfg, form, target, cache)
    if form != "peer-reviewed" and not EV_URL.match(target) and outside_tree(target):
        return f"{norm_path(target)} is {OUTSIDE}"
    if form == "stated":
        return _resolve_document(cfg, target, cache)
    if form == "peer-reviewed":
        m = EV_KEY.match(target)
        if not m:
            return "peer-reviewed takes a library key (key, or key#extract)"
        lib = library_keys(cfg) if lib is None else lib
        if lib is None:
            return "unchecked: no library bound"
        if lib.get("error"):
            return f"unchecked: the library did not answer ({lib['error']})"
        if m.group(1) not in lib["cards"]:
            return f"the library holds no card {m.group(1)}"
        held = (lib["cards"][m.group(1)] or {}).get("extracts")
        if m.group(2) and held is not None and m.group(2) not in held:
            return f"the library's card {m.group(1)} carries no extract {m.group(2)}"
        return None
    if form == "statistical" and EV_PROBE.match(target):
        return _resolve_probe(cfg, target, cache)
    if EV_URL.match(target):
        return None if form == "reference" else f"unchecked: a form of the project's ({form}), its target no path"
    path = target.split("#", 1)[0]
    if form in ("statistical", "reference"):
        if not (cfg.root / path).exists():
            return f"{path} is not in the tree"
        if EV_ANCHORED.match(target):  # a document's row, statement or heading: checked as a stated item's is
            return _resolve_document(cfg, target, cache, form)
        return None
    if (cfg.root / path).exists():
        return None
    if "/" in path or re.search(r"\.\w+$", path):
        return f"{path} is not in the tree"
    return f"unchecked: a form of the project's ({form})"


def ask_once(cfg, items, extra=()):
    """What a run asks before it resolves `items`: each form's resolver once for all of them, and the library's `keys` once
    where one is the library's; `extra` the items of findings under an exception, which a form outside [evidence] forms does
    not keep from the asking.  Returns (the cache, that answer), as `resolve_evidence` takes them."""
    cache = {}
    lib = library_keys(cfg) if any(evidence_form(e) == "peer-reviewed" for e in [*items, *extra]) else None
    ask_resolvers(cfg, items, cache, extra)
    return cache, lib


def resolve_items(cfg, items, have=(), asked=None, exception=False):
    """Every item of a mint or an append resolved, or the first reason refused; an item already held refused.  `asked` is a
    bulk run's `ask_once` over the new items of all its rows; these items are asked about here where there is none.
    `exception`: the finding carries one, and its items may be of any form the flow knows."""
    cache, lib = asked or ask_once(cfg, items, items if exception else ())
    seen = set(have)
    for e in items:
        if e in seen:
            raise Refused(f"evidence {e} is there already")
        seen.add(e)
        why = resolve_evidence(cfg, e, cache, lib, exception)
        if why and not why.startswith("unchecked"):
            raise Refused(f"evidence {e}: {why}")


# --- validation --------------------------------------------------------------

def index_form(text):
    """An index with its form set aside — a table's delimiter row — so an index that differs from the render
    only in how a version of the flow lays it out is told from a stale one."""
    return "\n".join("|-|" if re.fullmatch(r"\|(?: ?:?-+:? ?\|)+", l.strip()) else l.rstrip() for l in text.split("\n"))


def blocked_on(b):
    """What a block waits on, as a list: `on` is a list, read as one where an older model wrote one value."""
    on = b.get("on") if isinstance(b, dict) else None
    return [str(x) for x in on] if isinstance(on, list) else [str(on)] if on else []


def blocker_kind(cfg, recs, item):
    """What a block's item is, told apart exactly: `record` where it has the shape of an id (the project's prefixes) or
    is one, `date` where it is `YYYY-MM-DD` and a day of the calendar, `words` for anything else (a date inside words
    is words)."""
    if item in recs or cfg.id_re.match(f"{item}.md"):
        return "record"
    return "date" if is_date(item) else "words"


def settled_item(cfg, recs, item):
    """Whether an item is a record that is settled (done, aborted, removed, answered, wrong or impossible): the one
    kind of item the index, which never reads the day, can tell no longer holds."""
    return blocker_kind(cfg, recs, item) == "record" and item in recs and recs[item]["state"] in SETTLED


def block_holds(cfg, recs, ons, today):
    """The items of a block that hold today: a record not settled, a date not reached, words until removed by hand.
    A record is blocked while one of them does: the state is calculated, never marked."""
    return [o for o in ons if not settled_item(cfg, recs, o) and not (blocker_kind(cfg, recs, o) == "date" and o <= today)]


def blocked_now(cfg, recs, r, today):
    """The items of r's block that hold today; empty where it carries none, or none holds."""
    b = r["blocked_by"] if r.type in ("question", "task") else None
    return block_holds(cfg, recs, blocked_on(b), today) if isinstance(b, dict) else []


def index_waits_on(cfg, recs, r):
    """The items of r's block the index lists: every one but a record that is settled, a date and words as written."""
    b = r["blocked_by"] if r.type in ("question", "task") else None
    return [o for o in blocked_on(b) if not settled_item(cfg, recs, o)] if isinstance(b, dict) else []


def waits(cfg, recs, r):
    """The waits a record carries, as words for the index: parked by decision, blocked by what it names that is left."""
    out = []
    p = r["parked"] if "parked" in r.fm else None
    if isinstance(p, dict):
        out.append(f"parked {p.get('date')} — {str(p.get('reason', '')).split('. ')[0]}")
    left = index_waits_on(cfg, recs, r)
    if left:
        b = r["blocked_by"]
        out.append(f"blocked on {', '.join(left)} {b.get('date')} — {str(b.get('reason', '')).split('. ')[0]}")
    return out


def in_references(r, id_):
    """Whether record r names id_ in its references."""
    return isinstance(r["references"], list) and id_ in r["references"]


def tasks_by_question(recs):
    """Each question's tasks: a task and a question are connected when either references the other, so a task naming the
    question and a question naming the task are both the question's task.  {question id: [task, …]} in record order."""
    out = defaultdict(list)
    for r in recs.values():
        refs = r["references"] if isinstance(r["references"], list) else []
        if r.type == "task":
            for x in refs:
                if x in recs and recs[x].type == "question" and r not in out[x]:
                    out[x].append(r)
        elif r.type == "question":
            for x in refs:
                if x in recs and recs[x].type == "task" and recs[x] not in out[r.id]:
                    out[r.id].append(recs[x])
    return out


RESOLUTION_NOTE = re.compile(r"^(\d{4}-\d{2}-\d{2}) — resolution:\n\n", re.M)  # the note's own form: `append_note` sets its text a blank line apart


def task_closed_day(t):
    """The day a closed task closed: `closed`'s date alone, which every closed task carries (a done task the date, an abort or a
    removal the date and a reason); None where it has none."""
    c = t["closed"]
    return str(c["date"]) if isinstance(c, dict) and c.get("date") else None


def resolution_day(t):
    """The date of the first `resolution:` note in a task's body, the form `flow make` wrote under the day it closed the task
    (a heuristic, only the doctor's: a dated line the resolution's own text quotes comes after the note, so the first is
    taken); None where the body has no such note."""
    days = RESOLUTION_NOTE.findall(t.body)
    return days[0] if days else None


def unread_after_tasks(recs, tasks_of, r):
    """Whether an open question is one the flow names as having its tasks all closed and not read since: not parked, not held,
    tasks (those that reference it and those it references) and every one of them closed, and `checked` absent or earlier
    than the latest day a task closed.  A read on that day counts as a read.  The check's warning and the index's section
    are one rule, this."""
    if r.type != "question" or r["state"] != "open" or r["parked"] is not None or is_held(r):
        return False
    ts = tasks_of.get(r.id, [])
    if not ts or not all(x["state"] in CLOSED_TASK for x in ts):
        return False
    last = max((d for d in map(task_closed_day, ts) if d), default=None)
    return last is not None and (not r["checked"] or str(r["checked"]) < last)


def questions_of_task(recs, t):
    """The questions a task is for, in the order the task names them and then the questions that name the task."""
    refs = t["references"] if isinstance(t["references"], list) else []
    own = [recs[i] for i in refs if i in recs and recs[i].type == "question"]
    return own + [q for q in recs.values() if q.type == "question" and q not in own and in_references(q, t.id)]


def consumed_list(r):
    """An idea's consumed_by as a list: the cards that name it in references (one id from an older model read as a list of one)."""
    v = r["consumed_by"]
    return list(v) if isinstance(v, list) else [v] if v else []


def kind_word(t):
    """A kind with its article: `a task`, `an idea`."""
    return ("an " if t[:1] in "aeiou" else "a ") + t


def is_held(r):
    """Whether a card is in a hand: open, and its `drawn` set (the date of the present hold)."""
    return r.type in CARDS and r["state"] == "open" and r["drawn"] is not None


def card_standing(cfg, recs, r, today):
    """A live card's standing, calculated and never stored, as a list of words: `held` (in a hand, which carries no wait),
    else `parked` and `blocked` as they hold today, else `ready` (a refill may draw it now).  An idea is only ever held
    or ready, since it is never parked or blocked.  None for a record that is no open card."""
    if r.type not in CARDS or r["state"] != "open":
        return None
    if is_held(r):
        return ["held"]
    out = (["parked"] if r["parked"] is not None else []) + (["blocked"] if blocked_now(cfg, recs, r, today) else [])
    return out or ["ready"]


def standing_words(cfg, recs, r, today):
    """The standing as it is printed: `held`, `parked, blocked`, `ready`; the empty string where the record is no open card."""
    return ", ".join(card_standing(cfg, recs, r, today) or [])


# The two piles a closed card goes to: a card closed with success is in the discard pile, a removed or broken one in the
# graveyard.  A pile is read from the state; no file moves for it.
PILES = {"idea": {"consumed": "discard", "removed": "graveyard"},
         "question": {"answered": "discard", "impossible": "discard", "wrong": "graveyard", "removed": "graveyard"},
         "task": {"done": "discard", "aborted": "graveyard", "removed": "graveyard"}}


def pile_of(r):
    """The pile a closed card is in, `discard` or `graveyard`; None for a live card and for a record that is no card."""
    return PILES.get(r.type, {}).get(r["state"])


def age_days(drawn, today):
    """The days between a hold's date and today, as words (`0 days`, `1 day`, `3 days`)."""
    try:
        n = (dt.date.fromisoformat(today) - dt.date.fromisoformat(str(drawn))).days
    except ValueError:
        return "an unreadable date"
    return f"{n} day{'' if n == 1 else 's'}"


def deck_of(r):
    """The deck a live card is in: its owner's name, or `common`."""
    return r["owner"] or COMMON


LIVE = {"idea": ("open",), "question": ("open",), "task": ("open",), "goal": ("open",), "direction": ("open",),
        "finding": ("standing",)}


def live(r):
    """Whether a record is at the front of work: open; a finding while it stands."""
    return r["state"] in LIVE.get(r.type, ())


def link_ids(r):
    """The records r names by a link, as (field, id): `references`, `answered_by`, `serves`, `consumed_by`, and the
    items of `blocked_by.on`, a date or words among them (a caller keeps the ids of records)."""
    out = []
    for f in LINKS:
        if f not in r.fm or r.fm[f] is None:
            continue
        v = r.fm[f]
        if f == "blocked_by":
            out += [(f, o) for o in blocked_on(v)]
        else:
            out += [(f, str(x)) for x in (v if isinstance(v, list) else [v])]
    return out


def validate(cfg, recs, today):
    problems, warnings = [], []
    cache = {}
    coverage = {"records": len(recs), "kinds": list(cfg.kinds), "forms": list(cfg.forms),
                "probes": bool(cfg.probes and (cfg.root / cfg.probes).is_file()),
                "reflow": cfg.reflow_source, "markdownlint": mdlint_present(cfg)}

    def bad(code, r, msg):
        problems.append({"code": code, "id": r.id if r else None,
                         "path": rel(cfg, r.path) if r else None, "msg": msg})

    by_owner = Counter()
    tasks_of = tasks_by_question(recs)
    named_by = defaultdict(set)
    for r in recs.values():
        for x in r["references"] if isinstance(r["references"], list) else []:
            named_by[x].add(r.id)
    ranks = defaultdict(list)
    lib = library_keys(cfg)
    cited, citers = Counter(), set()
    if lib is not None and lib.get("error"):
        problems.append({"code": "V23", "id": None, "path": None, "msg": f"the library did not answer: {lib['error']}"})
    # every item of a form a resolver answers for, asked of it once; one that does not answer is one problem, no record's
    live_findings = [r for r in recs.values() if r.type == "finding" and r["state"] != "removed"]
    held_under = lambda r: isinstance(r["exception"], str) and bool(r["exception"].strip())  # a finding under an exception
    items_of = lambda r: [str(e) for e in (r["evidence"] if isinstance(r["evidence"], list) else [])]
    ask_resolvers(cfg, [e for r in live_findings if not held_under(r) for e in items_of(r)], cache,
                  [e for r in live_findings if held_under(r) for e in items_of(r)])
    coverage["exceptions"] = sum(held_under(r) for r in live_findings)
    for form in cfg.resolved:
        st = cache.get(("resolver", form))
        if st and st["error"]:
            problems.append({"code": "V6", "id": None, "path": None, "msg": f"the resolver for {form} did not answer: {st['error']}"})
    for form in cfg.offered:
        if form not in known_forms(cfg):
            problems.append({"code": "V6", "id": None, "path": "flow.toml", "msg": f"[evidence] offered names {form!r}, a form the flow does not know "
                             f"({', '.join(known_forms(cfg))}): a form the flow ships, one bound under [evidence.resolvers], or one of [evidence] forms"})

    for r in recs.values():
        t = r.type
        if t not in TYPES:
            bad("V1", r, f"type {t!r} is not one of {TYPES}")
            continue
        if not isinstance(r.id, str) or not r.id:
            bad("V1", r, "the record has no id")
            continue
        if not r.path.name.startswith(r.id + "-") and r.path.name != r.id + ".md":
            bad("V1", r, "id does not match the filename prefix")
        if cfg.type_of_prefix.get(r.id.rsplit("-", 1)[0]) != t:
            bad("V1", r, f"prefix does not match type {t}")
        expected_dir = cfg.dir_of(t)
        in_archive = r.path.parent.resolve() == cfg.archive.resolve()
        if t == "task" and r["state"] in CLOSED_TASK and not in_archive:
            bad("V21", r, "a closed task must live in the archive")
        elif (t != "task" or r["state"] not in CLOSED_TASK) and r.path.parent.resolve() != expected_dir.resolve():
            bad("V21", r, f"expected under {rel(cfg, expected_dir)}")
        older = any(k in r.fm for k in MOVED_FIELDS)
        for k in SCHEMA[t]:
            if k not in r.fm and k not in OPTIONAL.get(t, ()):
                bad("V3", r, f"missing field {k}" + (" (`flow doctor` names the records of an older model)" if older else ""))
        for k in r.fm:
            if k not in SCHEMA[t]:
                bad("V3", r, f"unknown field {k}" + (f", of an older model: it reads {MOVED_FIELDS[k]} now (`flow doctor`)" if k in MOVED_FIELDS else ""))
        if r["state"] not in STATES[t]:
            bad("V3", r, f"state {r['state']!r} not in {STATES[t]}" + (" (`flow doctor`)" if r["state"] in OLD_STATES or (t == "task" and r["state"] in OLD_TASK_STATES) else ""))
        if t in ("question", "task") and r["size"] not in (None, *cfg.sizes):
            bad("V3", r, f"size {r['size']!r} not in {cfg.sizes}")
        if "value" in SCHEMA[t] and r["value"] not in (None, *cfg.values):
            bad("V3", r, f"value {r['value']!r} not in {cfg.values}")
        if "exception" in r.fm and (not isinstance(r["exception"], str) or not r["exception"].strip()):
            bad("V3", r, "exception is a note of one paragraph, never empty: delete the field where no person directed one")
        if "crosscheck" in r.fm and not (isinstance(r["crosscheck"], dict) and isinstance(r["crosscheck"].get("by"), str)
                                         and r["crosscheck"]["by"].strip() and r["crosscheck"].get("date") is not None):
            bad("V3", r, "crosscheck is who read the finding and the day, `by` and `date`: delete the field where no one did (`flow crosscheck`)")
        if t in CARDS and r["owner"] not in (None, *cfg.owners):
            bad("V3", r, f"owner {r['owner']!r} not in {cfg.owners}")
        if r["origin"] not in ("current", "legacy"):
            bad("V3", r, f"origin {r['origin']!r}")
        for f in ("created", "checked", "drawn", "started"):
            v = r[f] if f in SCHEMA[t] else None
            if v is not None and not ISO.match(str(v)):
                bad("V20", r, f"{f} is not an ISO date")
            elif v is not None and str(v) > today:
                bad("V20", r, f"{f} is in the future")
        if t == "task" and r["due"] is not None and not ISO.match(str(r["due"])):
            bad("V20", r, "due is not an ISO date")  # a due date lies ahead as a rule, so it is never held to today
        for f in ("parked", "blocked_by", "closed", "crosscheck"):
            block = r[f] if f in SCHEMA[t] else None
            d = block.get("date") if isinstance(block, dict) else None
            if d is not None and not ISO.match(str(d)):
                bad("V20", r, f"{f}.date is not an ISO date")
            elif d is not None and str(d) > today:
                bad("V20", r, f"{f}.date is in the future")
        # the links: each names a record that exists, the three with a kind of their own that kind
        for f, want in (("references", None), ("consumed_by", None), ("answered_by", ("finding",)), ("serves", ("goal", "direction"))):
            if f not in SCHEMA[t]:
                continue
            if f == "serves" and r[f] is not None and not isinstance(r[f], list):
                bad("V2", r, "serves is one value: it is a list of goals and directions (`flow doctor --fix`)")
                continue
            vals = r[f] if isinstance(r[f], list) else ([r[f]] if r[f] else [])
            for v in vals:
                if v not in recs:
                    bad("V2", r, f"{f} names {v}, which does not exist")
                elif want and recs[v].type not in want:
                    bad("V2", r, f"{f} names {v}, a {recs[v].type}, not a {' or a '.join(want)}")
        # the closing: a dated reason where the closing has one, and none on an open record
        closing = {"idea": ("removed",), "question": ("wrong", "removed"), "task": ("aborted", "removed"),
                   "finding": ("removed",), "goal": ("reached", "given_up"), "direction": ("closed",)}.get(t, ())
        c = r["closed"] if "closed" in SCHEMA[t] else None
        if t == "task" and r["state"] == "done":  # a done task stores its closing day, and no reason
            if not (isinstance(c, dict) and c.get("date")):
                bad("V17", r, "done without its closing day (`closed`: date; `flow doctor` names the day it can write from the resolution note, `flow doctor --fix` writes it)")
            elif c.get("reason"):
                bad("V17", r, "a closing reason on a task that is done: `closed` holds the date alone")
        elif r["state"] in closing and not (isinstance(c, dict) and c.get("date") and c.get("reason")):
            bad("V17", r, f"{r['state']} without a dated reason (`closed`: date, reason)")
        elif c is not None and r["state"] not in closing:
            bad("V17", r, f"a dated closing reason on a record that is {r['state']}")
        # the positions: parked and blocked_by on an open question or an open task, either or both
        if t in ("question", "task"):
            where = "an open question" if t == "question" else "an open task"
            ok_state = r["state"] == "open"
            p, b = r["parked"], r["blocked_by"]
            if p is not None and (not ok_state or not isinstance(p, dict) or not p.get("date") or not p.get("reason")):
                bad("V15", r, f"parked needs {where} with a date and a reason")
            if b is not None and (not ok_state or not isinstance(b, dict) or not b.get("date") or not b.get("on") or not b.get("reason")):
                bad("V15", r, f"blocked_by needs {where} with a date, what it waits on and a reason")
            elif isinstance(b, dict) and not isinstance(b.get("on"), list):
                bad("V15", r, "blocked_by.on is one value: it is a list, one item for each thing waited on (`flow doctor --fix`)")
        if t == "task" and r["state"] == "open" and r["due"] is not None and ISO.match(str(r["due"])) and str(r["due"]) <= today:
            warnings.append(f"{r.id}: due {r['due']} has passed")
        if t in CARDS:  # the decks and the hands: `owner` is the deck, `drawn` the hand
            if r["state"] == "open":
                if r["drawn"] is not None:  # held
                    if not r["owner"]:
                        bad("V9", r, "a held card has no owner: drawn is the hand, and a hand is an owner's")
                    else:
                        by_owner[r["owner"]] += 1
                    if r["started"] is None:
                        bad("V9", r, "a held card has no started date: the draw writes it")
                    if t != "idea" and (r["parked"] is not None or r["blocked_by"] is not None):
                        bad("V9", r, "a held card carries a parking or a block: a card that has to wait is returned by `flow park` or `flow block`, "
                                     "which take it out of the hand")
            elif (r["owner"] or r["drawn"]) and r["state"] in STATES[t]:  # a state of an older model is V3's
                bad("V9", r, f"a {r['state']} {t} carries an owner or a drawn date: a closed card is in no deck and no hand")
        if t == "finding" and r["state"] != "removed":  # a removed finding's evidence is history, no longer resolved
            if not r["evidence"]:
                bad("V6", r, "no evidence")
            seen = set()
            for e in r["evidence"] or []:
                if str(e) in seen:
                    bad("V6", r, f"evidence {e} twice")
                seen.add(str(e))
                if str(e) in outside_forms(cfg, [e]) and not held_under(r):  # a form outside [evidence] forms is the finding's by an exception alone
                    bad("V6", r, f"evidence {e}: form {evidence_form(e)!r} is outside [evidence] forms ({', '.join(cfg.forms)}), and the finding carries "
                                 "no exception: a person's direction in an `exception` (`flow set ID exception NOTE`), or the item replaced")
                    continue
                why = resolve_evidence(cfg, str(e), cache, lib, True)
                if why and why.startswith("unchecked"):
                    warnings.append(f"{r.id}: {e}: {why}")
                elif why:
                    bad("V6", r, f"evidence {e}: {why}")
        if t == "finding" and r["state"] != "removed" and held_under(r) and r["evidence"] and not outside_forms(cfg, r["evidence"]):
            warnings.append(f"{r.id}: carries an exception, and its items are of [evidence] forms alone: `flow set {r.id} exception none` removes it")
        if t == "finding" and r["state"] != "removed":  # a badge is a claim: a dated note of the body names the tag and holds its evidence
            for tag in r["tags"] or []:
                if str(tag).startswith(BADGE_PREFIX) and not any(re.search(re.escape(str(tag)) + r"(?![\w-])", n) for n in dated_notes(r.body)):
                    warnings.append(f"{r.id}: the tag {tag} is a badge, and no dated note of its body names it: `flow note {r.id} --body FILE` "
                                    "with the evidence of the claim, the note naming the tag")
        if t == "question":
            if r["state"] == "open" and not r["checked"]:
                bad("V12", r, "open without a checked date")
            by = r["answered_by"]
            if isinstance(by, list):
                bad("V18", r, "answered_by is one finding, not a list (`flow doctor`)")
            elif r["state"] in ("answered", "impossible"):
                if by is None and r["origin"] != "legacy":
                    bad("V18", r, f"{r['state']} needs the one finding that settles it in answered_by")
                elif by in recs and recs[by].type == "task":
                    bad("V18", r, f"{r['state']} by {by}, a task: a finding settles a question "
                                  f"(`flow finding … --ref TASK`, then `flow answer`), or the question reads as removed")
            elif by is not None:
                bad("V18", r, f"answered_by on a question that is {r['state']}")
            if r["state"] == "answered" and isinstance(by, str) and by in recs and recs[by].type == "finding" and recs[by]["state"] == "removed":
                bad("V25", r, f"answered by {by}, a finding that was removed: {way_out_of_v25(r.id)}")
            if unread_after_tasks(recs, tasks_of, r):
                warnings.append(f"{r.id}: its tasks are all closed and it was not read since: answer it, mint a task "
                                f"(`flow task TITLE --summary S --ref {r.id}`), park it, or `flow checked {r.id}`")
        if t == "idea":
            into = consumed_list(r)
            if not isinstance(r["consumed_by"], list) and r["consumed_by"]:
                bad("V17", r, "consumed_by lists the cards that name the idea in references, not one id (`flow doctor`)")
            else:
                for x in into:
                    if x not in named_by.get(r.id, set()):
                        bad("V17", r, f"consumed_by lists {x}, which does not name {r.id} in references")
                for x in sorted(named_by.get(r.id, set()) - set(into)):
                    bad("V17", r, f"consumed_by lacks {x}, which names {r.id} in references")
                if r["state"] == "consumed" and not into:
                    bad("V17", r, "consumed with no card in consumed_by: an idea that produced nothing is removed")
        if lib is not None and not lib.get("error"):
            for k in sorted(set(lib["cite_re"].findall(render(r.fm, r.body)))):
                cited[k] += 1
                citers.add(r.id)
                if k not in lib["cards"]:
                    bad("V23", r, f"cites {lib['cite_prefix']}{k}, which the library does not hold")
            for k, i in sorted(set(lib["cite_ex_re"].findall(render(r.fm, r.body)))):
                held = (lib["cards"].get(k) or {}).get("extracts")
                if held is not None and i not in held:
                    bad("V23", r, f"cites {lib['cite_prefix']}{k}#{i}, and the library's card {k} carries no extract {i}")
        if t in CARDS and r["rank"] is not None:
            if not _rankable(cfg, r):
                bad("V14", r, "rank on a closed record")
            if isinstance(r["rank"], int) and not isinstance(r["rank"], bool):
                ranks[r["rank"]].append(r.id)
            else:
                bad("V3", r, f"rank {r['rank']!r} is not a whole number")
        if cfg.reflow_source and r.body and cfg.reflow(r.body) != r.body:
            bad("V19", r, "body is not one sentence per line (reflow changes it)")
        # the artifacts a body links: a path that is gone fails a live record and is warned of on a closed one
        for p in sorted(set(body_links(r.body))):
            where = OUTSIDE if outside_tree(p) else None if (cfg.root / p).exists() else "not in the tree"
            if where:
                if live(r):
                    bad("V24", r, f"the body links {p}, which is {where}")
                else:
                    warnings.append(f"{r.id}: the body links {p}, which is {where}")
    for n, ids in ranks.items():
        if len(ids) > 1:
            problems.append({"code": "V14", "id": None, "path": None, "msg": f"rank {n} on {', '.join(ids)}"})
    if ranks and sorted(ranks) != list(range(1, len(ranks) + 1)):
        problems.append({"code": "V14", "id": None, "path": None, "msg": f"ranks are not 1..n: {sorted(ranks)}"})
    coverage["resolvers"] = {}
    for form in (f for f in (*cfg.forms, *(f for f in cfg.resolvers if f not in cfg.forms)) if f in cfg.resolvers
                 and (f in cfg.forms or ("resolver", f) in cache)):  # each form asked of a resolver: the route that answered, or why none did
        cmd, route = cfg.resolvers[form]
        st = cache.get(("resolver", form)) or {}
        coverage["resolvers"][form] = (f"unchecked ({route})" if not cmd else f"unchecked (did not answer: {st['error']}; {route})" if st.get("error")
                                       else f"unchecked ({st['unchecked']}; {route})" if st.get("unchecked") else f"via {route}")
    if lib is None or lib.get("error"):
        coverage["library"] = None
    else:
        held = [k for k in cited if k in lib["cards"]]
        coverage["library"] = {"cited": len(cited), "records": len(citers),
                               "grades": dict(Counter(str(lib["cards"][k].get("grade")) for k in held)),
                               "excluded": sum(1 for k in held if lib["cards"][k].get("state") == "excluded")}
    for o, n in by_owner.items():
        lim = int(cfg.hand.get(o, 0) or 0)
        if lim and n > lim:
            problems.append({"code": "V9", "id": None, "path": None, "msg": f"{o} holds {n} cards; limit {lim}"})
    # the documents compiled from the records: the labels' places and the records they name (D1 to D4, D5 where strict)
    docs = read_documents(cfg, recs)
    problems += [p for d in docs for p in d["problems"]]
    coverage["documents"] = {"files": len(docs), "labelled": sum(len(d["parts"]) for d in docs), "unlabelled": sum(len(d["missing"]) for d in docs),
                             "strict": cfg.doc_strict} if cfg.doc_globs else None
    # index freshness
    if cfg.index.is_file():
        have, want = cfg.index.read_text(encoding="utf-8"), render_index(cfg, recs)
        if have != want:
            problems.append({"code": "V11", "id": None, "path": rel(cfg, cfg.index),
                             "msg": f"{rel(cfg, cfg.index)} is in another version's form, its records unchanged — run `flow index` once after an upgrade"
                             if index_form(have) == index_form(want) else f"{rel(cfg, cfg.index)} is stale — run `flow index`"})
    else:
        problems.append({"code": "V11", "id": None, "path": rel(cfg, cfg.index), "msg": "index missing — run `flow index`"})
    return problems, warnings, coverage


# --- index -------------------------------------------------------------------

def _line(r, extra=""):
    return f"- `{r.id}` — {r['title']}" + (f" [{extra}]" if extra else "")


def deck_what(cfg, recs, r):
    """What the index says of a card in an owner's deck: its kind, tags, size and references, then its waits."""
    own = ", ".join(x for x in (r.type, *(str(t) for t in r["tags"] or []), r["size"] if "size" in r.fm else None,
                                *(r["references"] or [])) if x)
    return "; ".join([own] + waits(cfg, recs, r))


def render_index(cfg, recs):
    R = list(recs.values())
    out = ["# Records index", "",
           "*Generated by `flow index`; never hand-edited; `flow check` fails when it is stale.",
           "Start with `flow state`, then this file; open a record by its ID (`flow show ID`); never glob the record directories.*", ""]
    out += ["## Counts", "", "| type | state | n |", "| --- | --- | --- |"]
    counts = Counter((r.type, stat(r)) for r in R if r["state"] != "removed")  # a removed record is in no list and no count
    for (t, s), n in sorted(counts.items()):
        out.append(f"| {t} | {s} | {n} |")
    out.append("")

    def section(title, rows):
        out.extend([f"## {title}", ""])
        out.extend(rows if rows else ["none"])
        out.append("")

    # the due dates, soonest first: a date never moves a rank, and the index never reads the day, so a passed
    # one is marked by `flow state` and warned of by `flow check`, not here
    due = sorted((r for r in R if r.type == "task" and r["state"] == "open" and r["due"] is not None),
                 key=lambda r: (str(r["due"]), r.id))
    if due:
        section("Due", [_line(r, f"due {r['due']}" + (", held" if is_held(r) else "")) for r in due])

    ranked = sorted((r for r in R if r["rank"] is not None), key=lambda r: (0, r["rank"], "") if isinstance(r["rank"], int) else (1, 0, str(r["rank"])))
    rows = []
    for r in ranked:
        bits = [f"serves: {', '.join(map(str, r['serves']))}"] if r.type == "question" and r["serves"] else []
        bits += [f"waits: {w}" for w in waits(cfg, recs, r)]
        rows.append(f"{r['rank']}. `{r.id}` — {r['title']}")
        rows += [f"   {b}" for b in bits]
        if is_held(r):
            rows.append(f"   held by {r['owner']}")
    section("Next (ranked)", rows)

    rows = []
    for o in cfg.owners:
        rows.append(f"### {o}")
        rows.append("")
        held = held_by(recs, o)
        lim = int(cfg.hand.get(o, 0) or 0)

        def what(r):
            if r.type != "task":
                return f"{r.type}, drawn {r['drawn']}"
            return ", ".join([*(str(t) for t in r["tags"] or []), f"drawn {r['drawn']}"] + list(r["references"] or []))
        rows += ([f"{len(held)} of {lim}", ""] if lim and held else []) + ([_line(r, what(r)) for r in held] or ["none"])
        rows.append("")
        # the owner's deck: the cards that are theirs and in no hand, each with what it waits on (the index never reads the day)
        deck = sorted((r for r in R if r.type in CARDS and r["state"] == "open" and r["owner"] == o and r["drawn"] is None),
                      key=lambda r: r.id)
        if deck:
            rows += [f"{o}'s deck, {len(deck)} card{'' if len(deck) == 1 else 's'}:", ""] + [_line(r, deck_what(cfg, recs, r)) for r in deck] + [""]
    section("Hand", rows[:-1])

    # the goals and the directions, the pulls on the ranking: each open goal by its title, each open direction with
    # its date, and under each the open questions serving it
    def served(x):
        qs = sorted((q for q in R if q.type == "question" and q["state"] == "open" and x.id in (q["serves"] or [])), key=lambda q: q.id)
        return [f"  - `{q.id}` — {q['title']}" for q in qs] or ["  - no open question serves it"]
    goals = sorted((r for r in R if r.type == "goal" and r["state"] == "open"), key=lambda r: r.id)
    if goals:
        section("Goals", [row for g in goals for row in [_line(g)] + served(g)])
    dirs = sorted((r for r in R if r.type == "direction" and r["state"] == "open"), key=lambda r: r.id)
    if dirs:
        section("Directions", [row for d in dirs for row in [_line(d, str(d["created"]))] + served(d)])

    order = {s: i for i, s in enumerate(cfg.sizes)}
    ready = [r for r in R if r.type == "task" and r["state"] == "open" and not is_held(r)]
    ready.sort(key=lambda r: (order.get(r["size"], len(order)), r.id))
    section("Ready", [_line(r, "; ".join([", ".join(x for x in (*(str(t) for t in r["tags"] or []), r["size"], *(r["references"] or []),
                                                                  *([f"deck {r['owner']}"] if r["owner"] else [])) if x)] + waits(cfg, recs, r))) for r in ready])

    if cfg.has("question"):
        waiting = lambda r: r["parked"] is not None or bool(index_waits_on(cfg, recs, r))
        opn = [r for r in R if r.type == "question" and r["state"] == "open" and not waiting(r)]
        opn.sort(key=lambda r: (str(r["checked"]), r.id))
        section("Open questions", [_line(r, ", ".join(x for x in (r["size"], f"checked {r['checked']}", *map(str, r["serves"] or [])) if x)) for r in opn])

        wait = [r for r in R if r.type == "question" and r["state"] == "open" and waiting(r)]
        wait.sort(key=lambda r: r.id)
        section("Parked or blocked questions", [_line(r, "; ".join(waits(cfg, recs, r))) for r in wait])

        tasks_of = tasks_by_question(recs)
        need = [r for r in R if unread_after_tasks(recs, tasks_of, r)]
        section("Tasks all closed, not read since", [_line(r, f"{len(tasks_of[r.id])} tasks, all closed") for r in sorted(need, key=lambda r: r.id)])

    if cfg.has("finding"):
        fnd = sorted((r for r in R if r.type == "finding" and r["state"] != "removed"), key=lambda r: r.id, reverse=True)[:cfg.recent_findings]
        section("Recent findings", [_line(r, stat(r) + (f", {r['value']}" if r["value"] else "")) + (f" — exception: {r['exception']}" if r["exception"] else "")
                                    for r in by_value(cfg, recs, fnd)])

    if cfg.has("question"):
        settled = [r for r in R if r.type == "question" and (r["state"] in ("wrong", "impossible")
                                                              or (r["state"] != "removed" and "do-not-reopen" in (r["tags"] or [])))]
        section("Settled, do not re-open", [_line(r, r["state"]) for r in sorted(settled, key=lambda r: r.id)])

    ideas = [r for r in R if r.type == "idea" and r["state"] == "open" and not r["owner"]]
    ideas.sort(key=lambda r: (str(r["created"]), r.id))
    made = lambda r: f"produced {len(consumed_list(r))}" if consumed_list(r) else "fresh"  # a fresh idea produced nothing yet
    rows = [f"{len(ideas)} open ideas, {sum(not consumed_list(r) for r in ideas)} fresh; oldest:", ""] \
        + [_line(r, f"{r['created']}, {r['source'] or 'no source'}, {made(r)}") for r in ideas[:cfg.oldest_ideas]]
    section("Heap", rows if ideas else [])
    return "\n".join(out).rstrip("\n") + "\n"


# --- transitions -------------------------------------------------------------

def get(recs, id_, type_=None, states=None):
    r = recs.get(id_)
    if not r:
        raise Refused(f"{id_} does not exist")
    if type_ and r.type != type_:
        raise Refused(f"{id_} is {kind_word(r.type)}, not {kind_word(type_)}")
    if states and r["state"] not in states:
        raise Refused(f"{id_} is {r['state']}, not {' or '.join(states)}")
    return r


# The ranks a transition renumbered without being asked, (id, from, to): reported as re-ranks, not as changes.
_RERANKED = []
# What `flow rank --set` did to each record it touched, ("ranked", id, rank) or ("unranked", id, was): said as such.
_SET_RANKS = []


def rerank_lines(recs, moves):
    """The text lines for the ranks a transition renumbered: one `re-ranked ID (N → M) — Title` for each move, or, where more than
    three cards moved and every one by the same step in the same direction, the one line `re-ranked N cards, ranks LO…HI, each up by K`
    (`down` where the ranks rose), LO and HI the smallest and the largest rank the cards held before."""
    steps = {n - f for i, f, n in moves if isinstance(f, int) and isinstance(n, int)}
    if len(moves) > 3 and len(steps) == 1 and all(isinstance(f, int) and isinstance(n, int) for i, f, n in moves) and steps != {0}:
        step = steps.pop()
        before = [f for i, f, n in moves]
        return [f"re-ranked {len(moves)} cards, ranks {min(before)}…{max(before)}, each {'up' if step < 0 else 'down'} by {abs(step)}"]
    return [f"re-ranked {i} ({f} → {n}){dash_title(recs, i)}" for i, f, n in moves]


def close_ranks(cfg, recs):
    """The ranked records renumbered 1..n in their order, after a transition cleared one of them:
    the list stays contiguous without a hand on it.  Each move is recorded in _RERANKED."""
    ranked = sorted((r for r in recs.values() if r.type in CARDS and r["rank"] is not None),
                    key=lambda r: (r["rank"] if isinstance(r["rank"], int) else 10**9, r.id))
    moved = []
    for n, r in enumerate(ranked, 1):
        if r["rank"] != n:
            _RERANKED.append((r.id, r["rank"], n))
            r.fm["rank"] = n
            moved.append(r)
    if moved:
        save_many(cfg, moved)


def save(cfg, rec):
    write_record(cfg, rec)


def mint_refs(recs, ids, own=None):
    """The references a record is minted with, or given by `flow ref`: each an id that exists, in any state, a removed
    record's included; never the record's own and never twice.  No other rule: a reference obliges nothing."""
    out = []
    for i in ids or []:
        get(recs, i)
        if i == own:
            raise Refused(f"{i} is the record itself: a record does not reference itself")
        if i in out:
            raise Refused(f"{i} is named twice")
        out.append(i)
    return out


def mint_common(cfg, recs, a):
    """The fields every mint takes: --ref, --tag and --source."""
    return {"references": mint_refs(recs, a.ref), "source": mint_source(cfg, a.source), "tags": a.tag or []}


def deck_name(cfg, word, what="owner"):
    """The deck a word names: `common` for the common deck, which is `owner` null (None), else a name of `[hand]`."""
    if word == COMMON:
        return None
    if word not in cfg.owners:
        raise Refused(f"{what} {word!r} is not one of {', '.join(cfg.owners)}, nor `{COMMON}` for the common deck")
    return word


def mint_deck(cfg, a):
    """The owner a card is minted for with --for: the deck it lands in, the common one (None) where none is named."""
    return deck_name(cfg, a.for_, "--for") if getattr(a, "for_", None) else None


def check_serves(recs, ids):
    """What a question is given to serve: each an open goal or direction, named once."""
    out = []
    for i in ids or []:
        r = get(recs, i)
        if r.type not in ("goal", "direction"):
            raise Refused(f"{i} is {kind_word(r.type)}: a question serves a goal or a direction")
        if r["state"] != "open":
            raise Refused(f"{i} is {r['state']}: a question is given an open {r.type} to serve")
        if i in out:
            raise Refused(f"{i} is named twice")
        out.append(i)
    return out


def check_due(due):
    if due is not None and not ISO.match(str(due)):
        raise Refused("--due takes a date, YYYY-MM-DD")
    if due is not None and not is_date(str(due)):
        raise Refused(f"--due {due} is no day of the calendar: it takes a date, YYYY-MM-DD")
    return due


def mirror_add(cfg, recs, rec, ids, unsaved=None):
    """The mirror of a reference written: `rec` appended to the consumed_by of each idea among `ids`, in any state, and
    saved in one write (or, with `unsaved`, a list, appended to it for the caller to save with its own).  Returns the ideas
    among `ids`, which the command reports beside the record it wrote."""
    out, changed = [], []
    for i in ids or []:
        x = recs.get(i)
        if x is not None and x.type == "idea":
            held = consumed_list(x)
            if rec.id not in held:
                x.fm["consumed_by"] = held + [rec.id]
                changed.append(x)
            out.append(x)
    if unsaved is not None:
        unsaved.extend(changed)
    elif changed:
        save_many(cfg, changed)
    return out


def path_source(src):
    """The repository path a source names, root-relative, where it reads as one: a word with no space that is no
    URL, leaves no tree and carries a `/` or an extension; else None, the source being words."""
    if not isinstance(src, str) or not src or re.search(r"\s", src) or EV_URL.match(src) or not re.search(r"/|\.\w+$", src):
        return None
    return None if outside_tree(src) else norm_path(src)


def source_path(r):
    """The repository path a record's `source` names (`path_source`), listed whether or not it is still in the tree."""
    return path_source(r["source"] if "source" in r.fm else None)


def mint_source(cfg, src):
    """The source a record is minted with: words as given; one that reads as a repository path, root-relative, held
    to the tree, so a source in words with the shape of a path (`arXiv:2301.12345`, `v1.2`) is refused for its words
    rather than listed by `flow artifacts` as a missing path."""
    p = path_source(src)
    if p is None:
        return src
    if not (cfg.root / p).exists():
        raise Refused(f"--source {src} reads as a repository path (no space, a `/` or an extension) and {p} is not in "
                      "the tree: name a path of the tree, or write the source in words with a space (`arXiv 2301.12345`) "
                      "or as a URL")
    return p


# --- the mints: one per kind, each the kind's name ---------------------------------

def cmd_idea(cfg, recs, a, today):
    r = new_record(cfg, "idea", {"title": a.title, "summary": a.summary, "value": a.value, "owner": mint_deck(cfg, a),
                                 **mint_common(cfg, recs, a)},
                   read_body(a.body), today)
    return [r], mirror_add(cfg, recs, r, r["references"])


def cmd_question(cfg, recs, a, today):
    """A question, standing alone or not: an idea, a finding or a question it comes from is a --ref (an idea then lists it
    in consumed_by, whatever its state), a document its --source."""
    common = mint_common(cfg, recs, a)
    q = new_record(cfg, "question", {"title": a.title, "summary": a.summary, "size": a.size, "value": a.value,
                                     "owner": mint_deck(cfg, a), "serves": check_serves(recs, a.serves), **common}, read_body(a.body), today)
    return [q], mirror_add(cfg, recs, q, q["references"])


def cmd_task(cfg, recs, a, today):
    """A task, in the common deck or the owner's `--for`.  It gets no rank by itself, whatever it references: a rank is written
    only by `flow rank`, and a task minted for work now is drawn with `flow draw` and ranked at the next ranking."""
    r = new_record(cfg, "task", {"title": a.title, "summary": a.summary, "size": a.size, "value": a.value,
                                 "due": check_due(a.due), "after": a.after, "owner": mint_deck(cfg, a), **mint_common(cfg, recs, a)},
                   read_body(a.body), today)
    return [r], mirror_add(cfg, recs, r, r["references"])


def answerable(recs, qid):
    """An open question, which a finding may settle; a closed one is reopened first."""
    q = get(recs, qid, "question")
    if q["state"] != "open":
        by = q["answered_by"]
        if isinstance(by, list) or (by in recs and recs[by].type == "task"):
            raise Refused(f"{q.id} is {q['state']} in an older model's words (answered_by {by}): mint the finding "
                          f"without --answers and write it into answered_by by hand, as `flow doctor` says")
        raise Refused(f"{q.id} is {q['state']}" + (f" by {by}" if by else "")
                      + f": `flow reopen {q.id} --reason R` first, where it is to be settled again")
    return q


def standing(recs, fid):
    """A finding that stands, which may settle a question; a removed one settles nothing."""
    f = get(recs, fid, "finding")
    if f["state"] != "standing":
        raise Refused(f"{f.id} is {f['state']}: a removed finding settles nothing")
    return f


def finding_notes(recs, f, answers=None):
    """The open questions that a record the new finding `f` references itself references, and `f` neither references nor answers:
    for each, the record naming it and its title, one hop and no walk.  A task or a finding is read; a note, never a refusal."""
    notes, seen = [], set(f["references"] or []) | ({answers} if answers else set())
    for t in f["references"] or []:
        if t not in recs or recs[t].type not in ("task", "finding"):
            continue
        for q in recs[t]["references"] or []:
            if q in seen or q not in recs or recs[q].type != "question" or recs[q]["state"] != "open":
                continue
            seen.add(q)
            notes.append({"ref": t, "question": q, "title": recs[q]["title"]})
    return notes


def compose_parts(recs, ids):
    """The standing findings a composite is made of: two or more, each named once; anything else refused, naming it."""
    if len(ids) < 2:
        raise Refused("--compose takes two findings or more: a composite combines findings, and one finding is not restated under another title")
    for i in ids:
        if ids.count(i) > 1:
            raise Refused(f"{i} is named twice")
        standing(recs, i)
    return [recs[i] for i in ids]


def cmd_finding(cfg, recs, a, today):
    """The one mint of a finding, whatever produced it; --answers names the question it settles, which closes answered.
    --compose makes it a composite: the parts are added to its references and their evidence, each item once, to its own.
    --exception NOTE lets its items be of any form the flow knows; without it every item's form is one of [evidence] forms."""
    exception = check_exception(a.exception) if a.exception is not None else None
    common = mint_common(cfg, recs, a)
    q = answerable(recs, a.answers) if a.answers else None
    parts = compose_parts(recs, a.compose) if a.compose else []
    if not a.evidence and not parts:
        raise Refused("a finding takes --evidence FORM:TARGET, one item or more, or --compose ID ID…, the findings it is made of")
    items = []
    for p in parts:
        items += [e for e in p["evidence"] or [] if e not in items]
    taken = set(items)  # an --evidence item a part holds is not repeated and not refused; one given twice is, by resolve_items
    items += [e for e in a.evidence or [] if e not in taken]
    common["references"] += [p.id for p in parts if p.id not in common["references"]]
    if exception is None:
        for p in parts:
            if outside_forms(cfg, p["evidence"]):
                raise Refused(f"{p.id}'s evidence holds {outside_forms(cfg, p['evidence'])[0]}, of a form outside [evidence] forms "
                              f"({', '.join(cfg.forms)}): a composite of it carries an exception too, `--exception NOTE`, on a person's direction")
    resolve_items(cfg, items, exception=exception is not None)
    f = new_record(cfg, "finding", {"title": a.title, "summary": a.summary, "evidence": items, "value": a.value, "exception": exception, **common},
                   read_body(a.body), today)
    ideas = mirror_add(cfg, recs, f, f["references"])
    if q is None:
        return [f], ideas
    close_question(cfg, recs, q, "answered", today, by=f.id)
    return [f], [q] + ideas


def standing_finding(recs, ident, what="has evidence to change"):
    """A standing finding, refused otherwise: a removed one's evidence is history, kept as it was."""
    f = get(recs, ident, "finding")
    if f["state"] != "standing":
        raise Refused(f"{f.id} is {f['state']}: its evidence is history, kept as it was, and it {what} no more")
    return f


def standing_evidence(recs, ident):
    """The finding whose evidence is to change: a standing one."""
    f = get(recs, ident, "finding")
    if f["state"] != "standing":
        raise Refused(f"{f.id} is {f['state']}: its evidence is history, kept as it was")
    return f


def item_place(ident, held, old):
    """Where OLD, matched as written, stands among the finding's items; refused where it is not one.  A hand-edited finding
    may hold an item twice: one occurrence is acted on."""
    if old not in held:
        raise Refused(f"evidence {old} is not among {ident}'s items, which are {', '.join(held) or 'none'}")
    return held.index(old)


def swap_note(swaps):
    """The words of the dated note for the swaps (OLD, NEW) one run makes in a finding."""
    return "evidence " + "; ".join(f"`{old}` replaced by `{new}`" for old, new in swaps)


def cmd_evidence(cfg, recs, a, today):
    """Evidence added to a finding: the way its trust is raised, a proof formalized, a probe run, a work cited;
    each item resolved as at the mint.  An item whose file a later change deleted is swapped (`--replace OLD NEW`,
    NEW resolved as an added item is) or retired (`--retire OLD --reason R`, refused where it leaves the finding
    none, which V6 fails), the dated note in the body keeping what the evidence was."""
    f = standing_evidence(recs, a.finding)
    held = list(f["evidence"] or [])
    if (bool(a.evidence) + (a.replace is not None) + (a.retire is not None)) != 1:
        raise Refused("flow evidence takes one of the items to add, --replace OLD NEW or --retire OLD --reason R")
    if a.reason is not None and a.retire is None:
        raise Refused("--reason goes with --retire")
    under = f["exception"] is not None
    if a.evidence:
        resolve_items(cfg, a.evidence, have=held, exception=under)
        f.fm["evidence"] = held + list(a.evidence)
        clear_crosscheck(f, today, "evidence added: " + ", ".join(f"`{e}`" for e in a.evidence))
    else:
        old, new = a.replace if a.replace is not None else (a.retire, None)
        at = item_place(f.id, held, old)
        if new is not None:
            resolve_items(cfg, [new], have=held, exception=under)
            f.fm["evidence"] = held[:at] + [new] + held[at + 1:]
            append_note(f, today, swap_note([(old, new)]))
            clear_crosscheck(f, today, "evidence replaced", fold=True)
        else:
            if not (a.reason or "").strip():
                raise Refused("--retire needs --reason: the words kept in the note")
            left = held[:at] + held[at + 1:]
            if not left:
                raise Refused(f"evidence {old} is {f.id}'s only item, and a finding with none fails V6: --replace it")
            f.fm["evidence"] = left
            append_note(f, today, f"evidence `{old}` retired: {a.reason.strip()}")
            clear_crosscheck(f, today, "evidence retired", fold=True)
    lift_exception(cfg, f, today)
    save(cfg, f)
    return [], [f]


def read_rows(source, what="rows"):
    """The text of a rows file, `-` the standard input; refused where it is no file or cannot be read."""
    if source == "-":
        return sys.stdin.read()
    p = Path(source)
    if not p.exists() or p.is_dir():  # a pipe is no regular file, and `--from <(...)` reads it
        raise Refused(f"{what} file not found: {source}")
    try:
        return p.read_text(encoding="utf-8")
    except OSError as e:
        raise Refused(f"{what} file cannot be read: {source} ({e.strerror or e})")
    except UnicodeDecodeError as e:
        raise Refused(f"{source}: not UTF-8 ({e.reason} at byte {e.start})")


def json_row(line, keys, example):
    """A row of a rows file as a JSON object holding each of `keys` and no other; refused, saying what is wrong, for a line
    that is not one."""
    try:
        row = json.loads(line)
    except ValueError as e:
        raise Refused(f"not valid JSON ({e})")
    if not isinstance(row, dict):
        raise Refused(f"a row is a JSON object: {example}")
    for k in keys:
        if k not in row:
            raise Refused(f"the row has no \"{k}\"")
    unknown = [k for k in row if k not in keys]
    if unknown:
        raise Refused(f"the row has no key {', '.join(map(json.dumps, unknown))}; its keys are {', '.join(keys)}")
    return row


def evidence_row(line):
    """A row of `flow evidence --from` as (id, items)."""
    row = json_row(line, ("id", "evidence"), "{\"id\": \"finding-0012\", \"evidence\": [\"form:target\", …]}")
    if not isinstance(row["id"], str):
        raise Refused("\"id\" is a string")
    items = row["evidence"]
    if not isinstance(items, list) or not items or not all(isinstance(i, str) and i.strip() for i in items):
        raise Refused("\"evidence\" is a list of one item or more, each a string FORM:TARGET")
    return row["id"], items


def string_row(line, keys, example):
    """A row whose keys hold a string each, as the strings in the order of `keys`."""
    row = json_row(line, keys, example)
    for k in keys:
        if not isinstance(row[k], str):
            raise Refused(f"\"{k}\" is a string")
    return tuple(row[k] for k in keys)


def replace_row(line):
    """A row of `flow evidence --replace-from` as (id, OLD, NEW)."""
    return string_row(line, ("id", "old", "new"), "{\"id\": \"finding-0012\", \"old\": \"form:target\", \"new\": \"form:target\"}")


def move_row(line):
    """A row of `flow evidence --move-from` as (OLD, NEW)."""
    return string_row(line, ("old", "new"), "{\"old\": \"form:path\", \"new\": \"form:path\"}")


def file_rows(source, read):
    """The rows of FILE (`-`, the standard input), each read by `read`: [(number, what it read)] for those that read, and
    [(number, the line, why)] for those refused.  A row's number is its line's in the file; a blank line is no row."""
    good, bad = [], []
    for n, line in enumerate(read_rows(source).splitlines(), 1):
        if line.strip():
            try:
                good.append((n, read(line)))
            except Refused as e:
                bad.append((n, line, str(e)))
    return good, bad


def row_said(line, key):
    """The string a refused row holds under `key`, for its refusal; None where it holds none."""
    try:
        value = json.loads(line).get(key)
    except (ValueError, AttributeError):  # not JSON, or no object
        return None
    return value if isinstance(value, str) else None


def write_together(cfg, changed):
    """The findings a bulk run changed, written as one: markdownlint once over them before and once after, and a new
    violation reverts them all."""
    write_linted(cfg, {r.path: record_text(cfg, r) for r in changed})


def write_swapped(cfg, recs, held, swaps, today, moved=False):
    """Each finding of `swaps`, {id: its (OLD, NEW) in the run's order}, given its items `held[id]` and one dated note
    naming them, all written together; returns the findings changed.  A swap clears a finding's crosscheck; a path's
    move (`moved`) keeps it, the items being the same ones elsewhere."""
    changed = []
    for i, done in swaps.items():
        recs[i].fm["evidence"] = held[i]
        append_note(recs[i], today, swap_note(done))
        if not moved:
            clear_crosscheck(recs[i], today, "evidence replaced", fold=True)
        lift_exception(cfg, recs[i], today)
        changed.append(recs[i])
    write_together(cfg, changed)
    return changed


def ask_rows(cfg, recs, rows):
    """`ask_once` over the new items of a bulk run's rows, [(finding's id, item)]: an item of a finding under an exception is
    asked whatever its form."""
    under = lambda i: i in recs and recs[i].type == "finding" and recs[i]["exception"] is not None
    return ask_once(cfg, [e for i, e in rows if not under(i)], [e for i, e in rows if under(i)])


def batch_evidence(cfg, recs, source, today):
    """`flow evidence --from FILE`: the rows of FILE (`-`, the standard input) checked first, each as `flow evidence ID ITEM…`
    checks its own, the items an earlier row gave a finding counted as held; then, no row refused, every finding written
    and the whole undone if a write fails.  Returns the answer's fields, `written` the rows written (as `set --from`'s is) and
    `added` the items: nothing is written where `refused` is not empty."""
    good, bad = file_rows(source, evidence_row)
    refused = [{"row": n, "id": row_said(line, "id"), "msg": msg} for n, line, msg in bad]
    asked = ask_rows(cfg, recs, [(ident, e) for _, (ident, items) in good for e in items])
    added = {}
    for n, (ident, items) in good:
        try:
            f = standing_evidence(recs, ident)
            resolve_items(cfg, items, have=list(f["evidence"] or []) + added.get(ident, []), asked=asked, exception=f["exception"] is not None)
            added.setdefault(ident, []).extend(items)
        except Refused as e:
            refused.append({"row": n, "id": ident, "msg": str(e)})
    if refused:
        return {"written": 0, "added": 0, "refused": sorted(refused, key=lambda x: x["row"]), "changed": []}
    changed = []
    for i, items in added.items():
        recs[i].fm["evidence"] = list(recs[i]["evidence"] or []) + items
        clear_crosscheck(recs[i], today, "evidence added: " + ", ".join(f"`{e}`" for e in items))
        lift_exception(cfg, recs[i], today)
        changed.append(recs[i])
    write_together(cfg, changed)
    return {"written": len(good), "added": sum(map(len, added.values())), "refused": [], "changed": changed}


def batch_replace(cfg, recs, source, today):
    """`flow evidence --replace-from FILE`: the rows of FILE (`-`, the standard input) checked first, each as `flow evidence
    ID --replace OLD NEW` checks its own, over the items as the earlier rows left them; then, no row refused, every finding
    written with one note naming its swaps.  Returns the answer's fields, `written` the rows and `replaced` the items."""
    good, bad = file_rows(source, replace_row)
    refused = [{"row": n, "id": row_said(line, "id"), "msg": msg} for n, line, msg in bad]
    asked = ask_rows(cfg, recs, [(ident, new) for _, (ident, _, new) in good])
    held, swaps = {}, {}
    for n, (ident, old, new) in good:
        try:
            f = standing_evidence(recs, ident)
            items = held.get(ident, list(f["evidence"] or []))
            at = item_place(ident, items, old)
            resolve_items(cfg, [new], have=items, asked=asked, exception=f["exception"] is not None)
            held[ident] = items[:at] + [new] + items[at + 1:]
            swaps.setdefault(ident, []).append((old, new))
        except Refused as e:
            refused.append({"row": n, "id": ident, "msg": str(e)})
    if refused:
        return {"written": 0, "replaced": 0, "refused": sorted(refused, key=lambda x: x["row"]), "changed": []}
    changed = write_swapped(cfg, recs, held, swaps, today)
    return {"written": len(good), "replaced": len(good), "refused": [], "changed": changed}


def retire_row(line):
    """A row of `flow evidence --retire-from` as (id, OLD, reason)."""
    return string_row(line, ("id", "old", "reason"), "{\"id\": \"finding-0012\", \"old\": \"form:target\", \"reason\": \"why\"}")


def write_retired(cfg, recs, held, gone, today):
    """Each finding of `gone`, {id: its (OLD, reason) in the run's order}, given its items `held[id]` and one dated note
    naming what was retired and why, all written together; returns the findings changed.  A retire clears a finding's
    crosscheck, as the single one does."""
    changed = []
    for i, done in gone.items():
        recs[i].fm["evidence"] = held[i]
        append_note(recs[i], today, "evidence " + "; ".join(f"`{old}` retired: {why}" for old, why in done))
        clear_crosscheck(recs[i], today, "evidence retired", fold=True)
        lift_exception(cfg, recs[i], today)
        changed.append(recs[i])
    write_together(cfg, changed)
    return changed


def batch_retire(cfg, recs, source, today):
    """`flow evidence --retire-from FILE`: the rows of FILE (`-`, the standard input) checked first, each as `flow evidence
    ID --retire OLD --reason R` checks its own, over the items as the earlier rows left them, a row that would leave a
    finding none refused; then, no row refused, every finding written with one note naming its retired items.  Returns the
    answer's fields, `written` the rows and `retired` the items."""
    good, bad = file_rows(source, retire_row)
    refused = [{"row": n, "id": row_said(line, "id"), "msg": msg} for n, line, msg in bad]
    held, gone = {}, {}
    for n, (ident, old, reason) in good:
        try:
            f = standing_evidence(recs, ident)
            items = held.get(ident, list(f["evidence"] or []))
            at = item_place(ident, items, old)
            if not reason.strip():
                raise Refused("a retire needs a reason: the words kept in the note")
            left = items[:at] + items[at + 1:]
            if not left:
                raise Refused(f"evidence {old} is the last item {ident} would hold, and a finding with none fails V6: --replace it")
            held[ident] = left
            gone.setdefault(ident, []).append((old, reason.strip()))
        except Refused as e:
            refused.append({"row": n, "id": ident, "msg": str(e)})
    if refused:
        return {"written": 0, "retired": 0, "refused": sorted(refused, key=lambda x: x["row"]), "changed": []}
    changed = write_retired(cfg, recs, held, gone, today)
    return {"written": len(good), "retired": len(good), "refused": [], "changed": changed}


def move_pair(old, new):
    """A pair of `--move` as ((its form, OLD's path), NEW's path), a trailing `/` dropped from each; refused where the two are
    no two paths of one form."""
    ends = []
    for word, item in (("OLD", old), ("NEW", new)):
        s = split_evidence(item)
        path = s[1].rstrip("/") if s else ""
        if not path:
            raise Refused(f"{word} is not form:path, as `formal:Lib/Old`")
        if "#" in path:
            raise Refused(f"{word} holds `#`: a move names paths and keeps what follows `#`; one item is swapped by --replace")
        ends.append((s[0], path))
    if ends[0][0] != ends[1][0]:
        raise Refused(f"OLD and NEW are of two forms, {ends[0][0]} and {ends[1][0]}: a move keeps the form")
    if ends[0] == ends[1]:
        raise Refused("OLD and NEW are one path: nothing would move")
    return ends[0], ends[1][1]


def moved_item(item, pairs):
    """An item as `pairs`, {(form, old path): (new path, …)}, move it, with the key of the pair that does; None where none
    does.  A pair moves an item of its form whose target before any `#` is its old path or lies under it, by whole path
    components; the longest old path wins, and the rest of the target is kept."""
    s = split_evidence(item)
    if s is None:
        return None
    form, target = s
    parts = target.split("#", 1)[0].split("/")
    for k in range(len(parts), 0, -1):
        old = "/".join(parts[:k])
        if (form, old) in pairs:
            return f"{form}:{pairs[form, old][0]}{target[len(old):]}", (form, old)
    return None


def batch_move(cfg, recs, given, source, today):
    """`flow evidence --move OLD NEW` (`given`, the command's pairs) or `--move-from FILE` (`source`): every item of a standing
    finding under an OLD path swapped for the same item under its NEW, the pairs applied at once and so never chained.  Every
    pair is checked, every new item resolved as an added one is and no finding left holding one twice; then, nothing
    refused, the findings are written, each with one note.  Returns the answer's fields: `replaced` the items, `unchecked`
    the new items no resolver answered for (`why`, the first one's reason), `unmatched` the pairs that moved nothing."""
    rows, refused = [(None, pair) for pair in given or []], []

    def bad_pair(n, old, new, msg):
        return {**({} if n is None else {"row": n}), "old": old, "new": new, "msg": msg}

    if source is not None:
        rows, bad = file_rows(source, move_row)
        refused = [bad_pair(n, row_said(line, "old"), row_said(line, "new"), msg) for n, line, msg in bad]
    pairs = {}  # (form, old path) -> (new path, the row, OLD and NEW as written)
    for n, (old, new) in rows:
        try:
            key, to = move_pair(old, new)
            if key in pairs:
                raise Refused(f"OLD {key[0]}:{key[1]} is given twice: a path moves to one place")
            pairs[key] = (to, n, old, new)
        except Refused as e:
            refused.append(bad_pair(n, old, new, str(e)))
    refused.sort(key=lambda x: x.get("row", 0))  # a file's refusals in its order; the command's pairs as they were given
    if not pairs and not refused:
        raise Refused(f"{'the standard input' if source == '-' else source} holds no row, so no pair matches an item: nothing was written")
    moves, matched = {}, set()  # a finding's id -> its items, and (place, new item) for each that moves
    for i, f in sorted(recs.items()):
        if f.type != "finding" or f["state"] != "standing":
            continue
        items = list(f["evidence"] or [])
        hits = [(at, *m) for at, e in enumerate(items) if (m := moved_item(e, pairs))]
        if hits:
            moves[i] = items, [(at, new) for at, new, _ in hits]
            matched.update(key for _, _, key in hits)
    unmatched = [{"old": old, "new": new} for key, (_, _, old, new) in pairs.items() if key not in matched]
    if not matched and not refused:
        refused = [bad_pair(n, old, new, "no item of a standing finding is under OLD, and no other pair of the run matches one")
                   for _, n, old, new in pairs.values()]
    asked = ask_rows(cfg, recs, [(i, new) for i, (_, hits) in moves.items() for _, new in hits])
    held, swaps, unchecked = {}, {}, []
    for i, (items, hits) in moves.items():
        after = list(items)
        for at, new in hits:
            after[at] = new
        times = Counter(map(str, after))
        for at, new in hits:
            why = "the finding would hold it twice" if times[new] > 1 else resolve_evidence(cfg, new, *asked, exception=recs[i]["exception"] is not None)
            if why and why.startswith("unchecked"):
                unchecked.append(why)
            elif why:
                refused.append({"id": i, "old": items[at], "new": new, "msg": why})
        held[i], swaps[i] = after, [(items[at], new) for at, new in hits]
    if refused:
        return {"replaced": 0, "unchecked": 0, "why": None, "unmatched": unmatched, "refused": refused, "changed": []}
    changed = write_swapped(cfg, recs, held, swaps, today, moved=True)
    return {"replaced": sum(map(len, swaps.values())), "unchecked": len(unchecked), "why": unchecked[0] if unchecked else None,
            "unmatched": unmatched, "refused": [], "changed": changed}


def cmd_goal(cfg, recs, a, today):
    """A goal the owner forms: the title names the outcome, the body what reached means and how far out it lies."""
    r = new_record(cfg, "goal", {"title": a.title, "summary": a.summary, **mint_common(cfg, recs, a)}, read_body(a.body), today)
    return [r], mirror_add(cfg, recs, r, r["references"])


def cmd_direction(cfg, recs, a, today):
    """A direction the owner opens: its name the title, the owner's words its body, dated by `created`."""
    r = new_record(cfg, "direction", {"title": a.title, "summary": a.summary, **mint_common(cfg, recs, a)}, read_body(a.body), today)
    return [r], mirror_add(cfg, recs, r, r["references"])


# --- the hands, and the closings -----------------------------------------------------

def held_by(recs, owner):
    """What an owner's hand holds: the cards drawn into it, ideas, questions and tasks alike, by id."""
    return sorted((r for r in recs.values() if r["owner"] == owner and is_held(r)), key=lambda r: r.id)


def in_deck(recs, owner):
    """What an owner's deck holds beside their hand: the open cards that are theirs and in no hand, by id; the common
    deck for the owner None."""
    return sorted((r for r in recs.values() if r.type in CARDS and r["state"] == "open" and r["owner"] == owner and r["drawn"] is None),
                  key=lambda r: r.id)


# What a refill did, for the answer: the cards drawn, the ranked cards it passed over with why, the hand's count and limit.
_REFILL = {}


def draw_into(cfg, r, owner, today):
    """The writes of a draw: `owner`, `drawn` and, the first time, `started`; a block none of whose items holds goes with it."""
    r.fm.update({"owner": owner, "drawn": today, "started": r["started"] or today})
    if r.type != "idea":
        r.fm["blocked_by"] = None
    save(cfg, r)


def pass_over(cfg, recs, r, owner, today):
    """Why a refill for `owner` does not draw the ranked card r, in words; None where it may draw it (a ready card in the
    common deck or the owner's own)."""
    if is_held(r):
        return f"held by {r['owner']}"
    if r["owner"] not in (None, owner):
        return f"in {r['owner']}'s deck"
    why = (["parked"] if r["parked"] is not None else []) + \
          ([f"blocked on {', '.join(blocked_now(cfg, recs, r, today))}"] if blocked_now(cfg, recs, r, today) else [])
    return ", ".join(why) or None


def cmd_refill(cfg, recs, a, today):
    """A hand filled by rank: from the top of the ranked list, every card whose standing is ready in the common deck or the
    owner's own is drawn, until the hand's limit; the ranked cards passed over are said with why.  An unranked card is never
    drawn, and a hand with no limit is refused."""
    if a.ids:
        raise Refused("draw takes an ID or --refill, not both: `flow draw ID --owner O` draws one card, `flow draw --refill --owner O` fills the hand")
    if a.owner not in cfg.owners:
        raise Refused(f"owner {a.owner!r} not in {cfg.owners}")
    lim = int(cfg.hand.get(a.owner, 0) or 0)
    if not lim:
        raise Refused(f"{a.owner}'s hand has no limit: a refill fills a hand to its limit, so name the cards (`flow draw ID --owner {a.owner}`)")
    ranked = sorted((r for r in recs.values() if r.type in CARDS and r["state"] == "open" and isinstance(r["rank"], int)),
                    key=lambda r: (r["rank"], r.id))
    n = len(held_by(recs, a.owner))
    drawn, skipped, drew, walk = [], [], [], []
    for r in ranked:
        if n >= lim:
            break
        why = pass_over(cfg, recs, r, a.owner, today)
        if why:
            skipped.append({"id": r.id, "type": r.type, "rank": r["rank"], "why": why})
            walk.append(("passed over", skipped[-1]))
            continue
        draw_into(cfg, r, a.owner, today)
        drawn.append({"id": r.id, "type": r.type, "rank": r["rank"], "title": r["title"]})
        walk.append(("drawn", drawn[-1]))
        drew.append(r)
        n += 1
    unranked = sum(1 for r in recs.values() if r.type in CARDS and r["state"] == "open" and r["rank"] is None
                   and r["owner"] in (None, a.owner) and card_standing(cfg, recs, r, today) == ["ready"])
    _REFILL.clear()
    _REFILL.update({"owner": a.owner, "drawn": drawn, "skipped": skipped, "count": n, "limit": lim, "room": lim - n,
                    "walk": walk, "unranked_ready": unranked})
    return [], drew


def draw_refusal(cfg, recs, r, owner, today, held):
    """Why the card `r` cannot be drawn into `owner`'s hand now, `held` the cards that hand holds already, or None: every refusal
    of a single draw."""
    if r.type not in CARDS:
        return f"{r.id} is {kind_word(r.type)}: an idea, a question or a task is drawn into a hand"
    if r["state"] != "open":
        return f"{r.id} is {r['state']}, not open"
    if r["drawn"] is not None:
        return f"{r.id} is in {r['owner']}'s hand already" + ("" if r["owner"] == owner else f": `flow pass {r.id} --to {owner} --note …` moves it")
    if r["owner"] not in (None, owner):
        return f"{r.id} is in {r['owner']}'s deck: `flow pass {r.id} --to {owner} --note …` moves it first, or {r['owner']} draws it"
    holds = blocked_now(cfg, recs, r, today)
    why = (["parked (`flow unpark` it first)"] if r["parked"] is not None else []) + \
          ([f"blocked on {', '.join(holds)}, which still holds (`flow unblock {r.id} --on X` for words or a mistake)"] if holds else [])
    if why:
        return f"{r.id} is {' and '.join(why)}"
    lim = int(cfg.hand.get(owner, 0) or 0)
    if lim and held >= lim:
        return f"{owner}'s hand is full ({held} of {lim}); return or close a card first"
    return None


def cmd_draw(cfg, recs, a, today):
    """Cards into a hand: any of the three kinds whose standing is ready, from the common deck or the owner's own.  It writes
    `owner`, `drawn` and, the first time, `started`; a card in another owner's deck is passed first.  Several ids are drawn
    all or none: each is checked first, as a single draw is, the hand's limit counted across the call.  With --refill, no
    ID: the hand is filled by rank to its limit."""
    if a.refill:
        return cmd_refill(cfg, recs, a, today)
    if not a.ids:
        raise Refused("draw takes an ID (`flow draw ID --owner O`), or --refill to fill the hand by rank")
    cards = [get(recs, i) for i in a.ids]
    if a.owner not in cfg.owners:
        raise Refused(f"owner {a.owner!r} not in {cfg.owners}")
    if len(set(a.ids)) < len(a.ids):
        raise Refused(f"draw names {next(i for i in a.ids if a.ids.count(i) > 1)} twice")
    held = len(held_by(recs, a.owner))
    for n, r in enumerate(cards):
        why = draw_refusal(cfg, recs, r, a.owner, today, held + n)
        if why:
            raise Refused(why if len(cards) == 1 else f"{why if why.startswith(r.id) else f'{r.id}: {why}'}; nothing was written")
    for r in cards:
        draw_into(cfg, r, a.owner, today)
    return [], cards


def cmd_return(cfg, recs, a, today):
    """A held card out of the hand and into its owner's deck: `drawn` cleared, `owner` kept.  The note is what the session did
    on it and why it goes back."""
    r = get(recs, a.id)
    if r.type not in CARDS:
        raise Refused(f"{r.id} is {kind_word(r.type)}: only an idea, a question or a task is held in a hand")
    if not is_held(r):
        if r["state"] != "open":
            raise Refused(f"{r.id} is {r['state']}: a closed card is in no deck and no hand, and there is nothing to return")
        deck = f"{r['owner']}'s deck" if r["owner"] else "the common deck"
        raise Refused(f"{r.id} is in {deck} already, in no hand: there is nothing to return")
    if not (a.note or "").strip():
        raise Refused("return takes --note in words: what the session did on the card and why it goes back")
    r.fm["drawn"] = None
    made = consumed_list(r) if r.type == "idea" else []
    append_note(r, today, f"returned: {a.note.strip()}" + (f"; produced so far: {', '.join(made)}" if made else ""))  # an idea put back partly worked lists what it produced
    save(cfg, r)
    return [], [r]


def cmd_pass(cfg, recs, a, today):
    """A card into another deck, with a note, and out of the hand where it was held: `owner` the deck's, `drawn` cleared.
    A card whose remaining steps are the person's is passed to the person at that moment."""
    r = get(recs, a.id)
    if r.type not in CARDS:
        raise Refused(f"{r.id} is {kind_word(r.type)}: an idea, a question or a task is passed")
    if r["state"] != "open":
        raise Refused(f"{r.id} is {r['state']}, not open")
    to = deck_name(cfg, a.to, "--to")
    if not (a.note or "").strip():
        raise Refused("pass takes --note in words: why the card goes to that deck")
    if to == r["owner"]:
        if is_held(r):
            raise Refused(f"{r.id} is in {a.to}'s hand: `flow return {r.id} --note …` puts it back into the deck")
        raise Refused(f"{r.id} is in {a.to}'s deck already" if to else f"{r.id} is in the common deck already")
    was = deck_of(r)
    r.fm.update({"owner": to, "drawn": None})
    append_note(r, today, f"passed from {was} to {a.to}: {a.note.strip()}")
    save(cfg, r)
    return [], [r]


def close_task(cfg, recs, t, state, today, reason=None):
    """A task closed, the file moved to the archive: it leaves its deck and its hand, `owner` and `drawn` cleared, and keeps
    `started`, the day its work began; `closed` holds the day, and the reason of an abort or a removal."""
    had_rank = t["rank"] is not None
    t.fm.update({"state": state, "owner": None, "drawn": None, "rank": None, "parked": None, "blocked_by": None,
                 "closed": {"date": today, "reason": reason} if reason else {"date": today} if state == "done" else None})
    save(cfg, t)
    move_to_archive(cfg, t)
    if had_rank:
        close_ranks(cfg, recs)


def cmd_make(cfg, recs, a, today):
    """A task made: its resolution, what was done, appended under the date; it mints nothing, the follow-ups being
    minted after it (`flow task … --ref T`).  Any open task is closed, held or not: a task never drawn keeps the `drawn` and
    `started` it had, which are null."""
    t = get(recs, a.task, "task", ("open",))
    text = read_body(a.resolution)
    if not text.strip():
        raise Refused(f"the resolution {'from the standard input' if a.resolution == '-' else a.resolution} is empty: "
                      "a done task says what was done")
    append_note(t, today, "resolution:", text)
    close_task(cfg, recs, t, "done", today)
    return [], [t]


def cmd_abort(cfg, recs, a, today):
    t = get(recs, a.task, "task", ("open",))
    if t["started"] is None:
        raise Refused(f"{t.id} was never started: abort takes a task whose work began; `flow remove {t.id} --reason R` drops one that never did")
    if a.resolution:
        append_note(t, today, "resolution:", read_body(a.resolution))
    close_task(cfg, recs, t, "aborted", today, a.reason)
    return [], [t]


def close_question(cfg, recs, q, state, today, reason=None, by=None):
    """A question closed: no task is asked about, since a question's closing is its own act and tasks stand across it."""
    had_rank = q["rank"] is not None
    q.fm.update({"state": state, "answered_by": by, "owner": None, "drawn": None, "rank": None, "parked": None, "blocked_by": None,
                 "closed": {"date": today, "reason": reason} if reason else None})
    save(cfg, q)
    if had_rank:
        close_ranks(cfg, recs)


def cmd_answer(cfg, recs, a, today):
    q = answerable(recs, a.question)
    f = standing(recs, a.by)
    close_question(cfg, recs, q, "answered", today, by=f.id)
    return [], [q]


def cmd_impossible(cfg, recs, a, today):
    q = answerable(recs, a.question)
    f = standing(recs, a.by)
    close_question(cfg, recs, q, "impossible", today, by=f.id)
    return [], [q]


def cmd_wrong(cfg, recs, a, today):
    q = get(recs, a.question, "question", ("open",))
    close_question(cfg, recs, q, "wrong", today, reason=a.reason)
    return [], [q]


def cmd_reopen(cfg, recs, a, today):
    """A closed question back to open, whatever closed it: its answer and its closing cleared, a dated note keeping what
    it was; or a consumed idea back to open, its consumed_by kept.  The tag do-not-reopen, the person's mark, is refused
    on; the agent asks the person and never lifts it unasked."""
    q = get(recs, a.id)
    if q.type not in ("question", "idea"):
        raise Refused(f"{q.id} is {kind_word(q.type)}, not a question or an idea: reopen takes a closed question or a consumed idea")
    if q["state"] == "open":
        raise Refused(f"{q.id} is open already")
    if q.type == "idea" and q["state"] != "consumed":
        raise Refused(f"{q.id} is {q['state']}: a removed idea stays final, restored from git where it was removed by mistake")
    if "do-not-reopen" in (q["tags"] or []):
        raise Refused(f"{q.id} carries the tag do-not-reopen, the person's mark that it stays settled: ask the person; "
                      f"`flow tag {q.id} -do-not-reopen` lifts it, on their word")
    if q.type == "idea":
        q.fm.update({"state": "open", "owner": None, "drawn": None})  # back into the common deck
        append_note(q, today, f"reopened: {a.reason.strip()}; it was consumed")
        save(cfg, q)
        return [], [q]
    was, by, c = q["state"], q["answered_by"], q["closed"]
    note = (f"reopened: {a.reason.strip()}; it was {was}" + (f" by {by}" if by else "")
            + (f" ({c.get('date')}: {c.get('reason')})" if isinstance(c, dict) and c.get("reason") else ""))
    q.fm.update({"state": "open", "answered_by": None, "closed": None, "checked": today, "owner": None, "drawn": None})  # back into the common deck
    append_note(q, today, note)
    save(cfg, q)
    return [], [q]


def cmd_reach(cfg, recs, a, today):
    g = get(recs, a.goal, "goal", ("open",))
    g.fm.update({"state": "reached", "closed": {"date": today, "reason": a.reason}})
    save(cfg, g)
    return [], [g]


def cmd_giveup(cfg, recs, a, today):
    """A goal given up; the questions serving it keep it, the notice naming them for the session to decide on."""
    g = get(recs, a.goal, "goal", ("open",))
    g.fm.update({"state": "given_up", "closed": {"date": today, "reason": a.reason}})
    save(cfg, g)
    return [], [g]


def cmd_drop(cfg, recs, a, today):
    """A direction dropped; the questions serving it keep it, the notice naming them for the session to decide on."""
    d = get(recs, a.direction, "direction", ("open",))
    d.fm.update({"state": "closed", "closed": {"date": today, "reason": a.reason}})
    save(cfg, d)
    return [], [d]


def cmd_consume(cfg, recs, a, today):
    """An idea fully processed: everything in it is folded into the cards that name it, which consumed_by lists already.
    The closing is the idea's own act, no mint's; it writes the state and clears the hand, nothing else."""
    i = get(recs, a.idea, "idea", ("open",))
    if not consumed_list(i):
        raise Refused(f"{i.id} lists no card in consumed_by: an idea that produced nothing is removed with a reason "
                      f"(`flow remove {i.id} --reason R`), and one that produces something names it with `--ref {i.id}` as each card is minted")
    had_rank = i["rank"] is not None
    i.fm.update({"state": "consumed", "owner": None, "drawn": None, "rank": None})
    save(cfg, i)
    if had_rank:
        close_ranks(cfg, recs)
    return [], [i]


_ORPHANED = []  # the answered questions a removed finding leaves, said in the command's output


def reopen_command(id_):
    """The command that opens a question again, its reason to be written by the session."""
    return f'`flow reopen {id_} --reason "REASON"`'


def remove_command(id_):
    """The command that removes a question, once reopened, that never was one; its reason to be written by the session."""
    return f'`flow remove {id_} --reason "REASON"`'


REASON_PLACEHOLDER = "REASON"  # what the printed `--reason "REASON"` forms carry; the transitions refuse it as a reason


def way_out_of_v25(id_):
    """The three ways out of an answer by a removed finding, the two commands printed."""
    return (f"reopen the question ({reopen_command(id_)}), answer it again with a finding that stands, or, where it never was a question, "
            f"reopen it and remove it with that reason ({remove_command(id_)})")


def cmd_remove(cfg, recs, a, today):
    r = get(recs, a.id)
    if r.type == "task":
        if r["state"] != "open":
            raise Refused(f"{r.id} is {r['state']} already")
        if r["started"] is not None:
            raise Refused(f"{r.id} was started ({r['started']}): remove takes a task whose work never began; "
                          f"`flow abort {r.id} --reason R` closes a started one, held or not")
        close_task(cfg, recs, r, "removed", today, a.reason)
        return [], [r]
    if r.type == "finding":  # a finding found false: removed, its card kept, what refers to it named by the notice
        if r["state"] != "standing":
            raise Refused(f"{r.id} is {r['state']} already")
        r.fm.update({"state": "removed", "closed": {"date": today, "reason": a.reason}})
        save(cfg, r)
        _ORPHANED.extend(sorted(q.id for q in recs.values() if q.type == "question" and q["state"] == "answered" and q["answered_by"] == r.id))
        return [], [r]
    if r.type not in ("idea", "question"):
        raise Refused(f"{r.id} is {kind_word(r.type)}: remove takes an open idea, an open question, an open task never started or a standing finding")
    if r["state"] != "open":
        raise Refused(f"{r.id} is {r['state']} already")
    if r.type == "idea":
        had_rank = r["rank"] is not None
        r.fm.update({"state": "removed", "owner": None, "drawn": None, "rank": None, "closed": {"date": today, "reason": a.reason}})
        save(cfg, r)
        if had_rank:
            close_ranks(cfg, recs)
        return [], [r]
    close_question(cfg, recs, r, "removed", today, reason=a.reason)
    return [], [r]


# --- the positions ---------------------------------------------------------------------

# The cards a command returned to their owner's deck beside its own change, a held card made to wait: said as such.
_RETURNED = []
_RETURNED_BY = {}  # the word for what made each of them wait, `parked` or `blocked`, for the line the command prints
REVIVAL_OWNER = "revival-owner"  # the tag of a park whose revival is the person's word: the parking's, so an unpark or a restate removes it
_UNTAGGED = []  # the cards an unpark or a restate took the tag `revival-owner` from, said in the command's output


def waitable(recs, id_):
    """An open question or an open task, which may be parked or blocked; a held one is returned to its owner's deck in the
    same command (`wait_return`), a hand holding only what is being worked."""
    r = get(recs, id_)
    if r.type in ("question", "task") and r["state"] == "open":
        return r
    if r.type == "idea":
        raise Refused(f"{r.id} is an idea: an idea is never parked or blocked, it is ready or held")
    raise Refused(f"{r.id} is {'a ' + r['state'] if r['state'] else 'a'} {r.type}: an open question or an open task waits")


def wait_return(r, why):
    """A held card that is made to wait goes back to its owner's deck in the same command, and the command says so."""
    if is_held(r):
        _RETURNED.append((r.id, r["owner"]))
        _RETURNED_BY[r.id] = why
        r.fm["drawn"] = None


def cmd_park(cfg, recs, a, today):
    """A park, which names both its reason and its revival (what would bring the card back); on a card parked already, a
    restate: the reason and the revival replaced, the parking date kept, one dated note saying what they read, and a refusal
    where reason, revival and tags are all as they were.  `--tag T` is added to the card's tags in the same write; the tag
    `revival-owner` belongs to the parking, so a restate drops it unless it is given again.  The script never writes or looks
    for the words of a revival."""
    r = waitable(recs, a.id)
    if not (a.revival or "").strip():
        raise Refused("park takes --revival: what would bring the card back; where that is the person's word, "
                      "--revival \"on the owner's word\" --tag revival-owner")
    was = r["parked"]
    tags = [str(x) for x in r["tags"] or []]
    given = [str(x) for x in a.tag or []]
    if was is not None:
        was = was if isinstance(was, dict) else {"date": was}
        old_reason, old_revival = was.get("reason"), was.get("revival")
        kept = [x for x in tags if x != REVIVAL_OWNER or REVIVAL_OWNER in given]
        new_tags = kept + [x for x in dict.fromkeys(given) if x not in kept]
        if (a.reason, a.revival, new_tags) == (old_reason, old_revival, tags):
            raise Refused(f"{r.id} is parked already with that reason and that revival: nothing to change")
        said = f"park restated; the reason read: {old_reason or 'none'}; the revival read: {old_revival or 'none'}"
        added, dropped = [x for x in new_tags if x not in tags], [x for x in tags if x not in new_tags]
        if added:
            said += f"; tags added: {', '.join(added)}"
        if dropped:
            said += f"; tags dropped: {', '.join(dropped)}"
        append_note(r, today, said)
        r.fm["parked"] = {"date": was.get("date") or today, "reason": a.reason, "revival": a.revival}
        if REVIVAL_OWNER in tags and REVIVAL_OWNER not in new_tags:
            _UNTAGGED.append(r.id)
    else:
        new_tags = tags + [x for x in dict.fromkeys(given) if x not in tags]
        r.fm["parked"] = {"date": today, "reason": a.reason, "revival": a.revival}
    if new_tags != tags:
        r.fm["tags"] = new_tags
    wait_return(r, "parked")
    if r.type == "question":
        r.fm["checked"] = today
    save(cfg, r)
    return [], [r]


def cmd_unpark(cfg, recs, a, today):
    """An unpark; the tag `revival-owner`, the parking's, goes with it, and the command says so."""
    r = get(recs, a.id)
    if r.type not in ("question", "task") or r["parked"] is None:
        raise Refused(f"{r.id} is not parked")
    r.fm["parked"] = None
    if r.type == "question":
        r.fm["checked"] = today
    tags = [str(x) for x in r["tags"] or []]
    if REVIVAL_OWNER in tags:
        r.fm["tags"] = [x for x in tags if x != REVIVAL_OWNER]
        _UNTAGGED.append(r.id)
    if a.note:
        append_note(r, today, "unparked: " + a.note)
    save(cfg, r)
    return [], [r]


def cmd_block(cfg, recs, a, today):
    """A block: what the record waits on, each item a task's or a question's id, a date alone or words.  It holds while
    one item does; a block that no longer holds is replaced, and one that never would is refused."""
    r = waitable(recs, a.id)
    if r["blocked_by"] is not None:
        holds = blocked_now(cfg, recs, r, today)
        if holds:
            raise Refused(f"{r.id} is blocked already, on {', '.join(holds)}: unblock it first")
    ons = [o.strip() for o in a.on]
    for on in ons:
        if not on:
            raise Refused("block takes --on: a task or a question by its id, a date (YYYY-MM-DD) or words")
        kind = blocker_kind(cfg, recs, on)
        if kind == "words" and ISO.match(on):
            raise Refused(f"{on} is no day of the calendar: a date waited on is written YYYY-MM-DD, a day that exists")
        if kind == "record":
            w = get(recs, on)
            if w.type not in ("task", "question"):
                raise Refused(f"{on} is {kind_word(w.type)}: a record waits on a task or a question, a date or words")
            if w.id == r.id:
                raise Refused(f"{r.id} cannot wait on itself")
            if w["state"] in SETTLED:
                raise Refused(f"{on} is {w['state']}: a block on it would never hold")
        elif kind == "date" and on <= today:
            raise Refused(f"{on} is not after today ({today}): a block until it would never hold")
    if len(set(ons)) < len(ons):
        raise Refused("block names one thing twice in --on")
    r.fm["blocked_by"] = {"date": today, "on": ons, "reason": a.reason}
    wait_return(r, "blocked")
    if r.type == "question":
        r.fm["checked"] = today
    save(cfg, r)
    return [], [r]


def cmd_unblock(cfg, recs, a, today):
    """The block taken off, or with --on one of its items: for words, which hold until removed by hand, and for a
    mistake; a record that settles or a date reached stops holding without it."""
    r = get(recs, a.id)
    if r.type not in ("question", "task") or r["blocked_by"] is None:
        raise Refused(f"{r.id} is not blocked")
    if a.on is not None:
        held = blocked_on(r["blocked_by"])
        if a.on not in held:
            raise Refused(f"{r.id}'s block holds no {a.on!r}; it holds {', '.join(held)}")
        left = [o for o in held if o != a.on]
        r.fm["blocked_by"] = {**r["blocked_by"], "on": left} if left else None
    else:
        r.fm["blocked_by"] = None
    if r.type == "question":
        r.fm["checked"] = today
    if a.note:
        append_note(r, today, "unblocked" + (f" {a.on}" if a.on is not None else "") + ": " + a.note)
    save(cfg, r)
    return [], [r]


def _rankable(cfg, r):
    """Whether a record may stand on the ranked list: an open idea, question or task, a held one and a waiting one included."""
    return r.type in CARDS and r["state"] == "open"


def insert_rank(cfg, recs, r, n):
    """r placed at rank n, the ranked cards from n down moved down by one, each move recorded as a re-rank."""
    others = sorted((o for o in recs.values() if o is not r and o.type in CARDS and o["rank"] is not None), key=lambda o: o["rank"])
    r.fm["rank"] = n
    moved = [r]
    _SET_RANKS.append(("ranked", r.id, n))
    for i, o in enumerate(others[:n - 1] + [None] + others[n - 1:], 1):
        if o is not None and o["rank"] != i:
            _RERANKED.append((o.id, o["rank"], i))
            o.fm["rank"] = i
            moved.append(o)
    save_many(cfg, moved)


def cmd_rank(cfg, recs, a, today):
    changed = []
    if a.insert and (a.set or a.clear):
        raise Refused("--insert takes a rank: flow rank ID N --insert")
    if a.set:
        if len(set(a.set)) != len(a.set):
            raise Refused(f"--set names a record twice: {' '.join(a.set)}")
        rs = [get(recs, i) for i in a.set]
        for r in rs:
            if not _rankable(cfg, r):
                raise Refused(f"{r.id} cannot be ranked: it is {r['state'] or 'a ' + r.type}")
        for r in sorted(recs.values(), key=lambda r: r.id):
            if r.type in CARDS and r["rank"] is not None and r not in rs:
                _SET_RANKS.append(("unranked", r.id, r["rank"]))
                r.fm["rank"] = None
                changed.append(r)
        for n, r in enumerate(rs, 1):  # an order only: no question's checked date moves (`flow checked` records a read)
            _SET_RANKS.append(("ranked", r.id, n))
            r.fm["rank"] = n
            changed.append(r)
        save_many(cfg, changed)
        return [], changed
    r = get(recs, a.id)
    if r.type not in CARDS:
        raise Refused(f"{r.id} is {kind_word(r.type)}: only ideas, questions and tasks are ranked")
    if a.clear:
        had_rank = r["rank"] is not None
        r.fm["rank"] = None
        save(cfg, r)
        if had_rank:
            close_ranks(cfg, recs)
        return [], [r]
    if a.n is None:
        raise Refused("rank takes ID N, --set ID..., or ID --clear")
    if not _rankable(cfg, r):
        raise Refused(f"{r.id} cannot be ranked: it is {r['state']}")
    n = int(a.n)
    others = sorted((o for o in recs.values() if o is not r and o.type in CARDS and o["rank"] is not None),
                    key=lambda o: o["rank"])
    if not 1 <= n <= len(others) + 1:
        raise Refused(f"rank {n} would leave a gap: the ranks run 1..{len(others) + 1} with {r.id} among them")
    if not a.insert:
        for o in others:
            if o["rank"] == n:
                raise Refused(f"rank {n} is held by {o.id}: --insert puts {r.id} there and moves the rest down, "
                              f"and `flow rank --set ID…` writes the whole order at once")
    if r.type == "question":
        r.fm["checked"] = today
    if a.insert:  # the others keep their order around it, renumbered from 1
        insert_rank(cfg, recs, r, n)
    else:
        r.fm["rank"] = n
        save(cfg, r)
    return [], [r]


def cmd_checked(cfg, recs, a, today):
    out = []
    for i in a.ids:
        q = get(recs, i, "question", ("open",))
        q.fm["checked"] = today
        out.append(q)
    save_many(cfg, out)
    return [], out


# --- the fields changed after a mint ------------------------------------------------------

# The fields a record's prose owner may change at any time, through the CLI rather than by hand: which record types
# carry each.  State, the links and rank stay with their transitions.
SETTABLE = {"title": TYPES, "summary": TYPES, "size": ("question", "task"), "value": (*CARDS, "finding"), "due": ("task",), "after": ("task",),
            "exception": ("finding",)}
# the way a field `set` no longer takes goes now
SET_GONE = {**dict.fromkeys(BODY_FIELDS, "its words go in the body: `flow note ID --body FILE`"),
            **dict.fromkeys(("derived_from", "references", "parent", "requires", "depends_on", "question"), "`flow ref ID +X -Y` changes the references"),
            **dict.fromkeys(("serves", "direction"), "`flow serves Q +G -D` changes what an open question serves"),
            "rider": "the tag `rider` marks a hand-off: `flow tag T +rider`", "kind": "the tag `conjecture` marks one: `flow tag Q +conjecture`"}


def apply_set(cfg, r, field, text, note, to_summary, today, skip_standing=False):
    """One `set` on the record `r`, in memory: the field and its value checked, the note and the body's note written, the
    field set.  Refused with `r` as it was.  Shared by `flow set` and by each row of `flow set --from`, which passes
    `skip_standing`: a value that stands already changes nothing, no note, and the answer is False (True where `r` changed)."""
    if field not in SETTABLE:
        raise Refused(f"set takes one of {', '.join(SETTABLE)}; {field!r} is a transition's or no field"
                      + (f": {SET_GONE[field]}" if field in SET_GONE else ""))
    if r.type not in SETTABLE[field]:
        raise Refused(f"{r.id} is {kind_word(r.type)}; {field} is a field of {', '.join(SETTABLE[field])}")
    v = text.strip()
    if to_summary and field != "title":
        raise Refused("--to-summary goes with `flow set ID title \"NEW\"`: what the title read becomes the summary")
    if field == "title":
        value = check_title(cfg, v)
        if v == "none":
            raise Refused("a title is never empty, and `none` clears a summary: `flow set ID title \"…\"` takes the words")
    elif field == "summary":
        value = None if v == "none" else check_summary(cfg, v)
    elif field == "size":
        if v not in (*cfg.sizes, "none"):
            raise Refused(f"size takes one of {', '.join(cfg.sizes)} or none")
        value = None if v == "none" else v
    elif field == "value":
        if v not in (*cfg.values, "none"):
            raise Refused(f"value takes one of {', '.join(cfg.values)} or none")
        value = None if v == "none" else v
    elif field == "exception":
        if r["state"] != "standing":
            raise Refused(f"{r.id} is {r['state']}: its evidence is history, kept as it was, and carries no exception")
        value = None if v == "none" else check_exception(v)
        if value is None and outside_forms(cfg, r["evidence"]):
            raise Refused(f"{r.id} holds {outside_forms(cfg, r['evidence'])[0]}, an item of a form outside [evidence] forms ({', '.join(cfg.forms)}): "
                          "its exception stays while it does; `flow evidence` replaces or retires the item, and the exception goes with the last one")
    elif field == "due":
        value = None if v == "none" else check_due(v)
    elif field == "after":
        value = None if v == "none" else v
        if value == "":
            raise Refused(f"{field} takes words, or none")
    else:
        if not v:
            raise Refused(f"{field} cannot be empty")
        value = v
    if note is not None and not note.strip():
        raise Refused("set takes --note in words: an empty one says nothing")
    old = r[field]
    changes_claim = r.type == "finding" and (field in ("title", "summary") and (None if value is None else str(value)) != (None if old is None else str(old))
                                             or to_summary and r["summary"] is None)
    if skip_standing and (value is None and old is None or value is not None and old is not None and str(value) == str(old)) \
            and not (to_summary and r["summary"] is None):  # a title that stands, its row asking the summary too, still has that to write
        return False
    if to_summary:  # what the title read becomes the summary, which the record has none of yet
        if r["summary"] is not None:
            raise Refused(f"{r.id} has a summary already: --to-summary would overwrite it; `flow set {r.id} summary \"…\"` sets one, "
                          f"and `flow set {r.id} title \"…\"` without the flag keeps what the title read in the body")
        old = str(old or "")
        if len(old) > cfg.summary_max:
            raise Refused(f"the title reads {len(old)} characters, over the summary's limit of {cfg.summary_max} ([card] summary_max): "
                          f"write the summary by hand (`flow set {r.id} summary \"…\"`), the old title kept by a plain title set")
        if "\n" in old or "\r" in old:
            raise Refused("what the title reads has a newline in it, and a summary is one line of the file: write the summary by hand")
        r.fm["summary"] = old
        if note:
            append_note(r, today, f"title set: {note.strip()}")
    elif field == "title" and value != old:
        # the title says what the card is: what it read before stays in the body, dated, with the words for the change
        append_note(r, today, f"title set; it read: {code_span(old)}" + (f". {note.strip()}" if note else ""))
    elif field == "exception" and old is not None and value != old:  # what the exception read stays in the body, dated
        append_note(r, today, ("exception removed" if value is None else "exception reworded") + f"; it read: {code_span(old)}"
                    + (f". {note.strip()}" if note else ""))
    elif note:
        append_note(r, today, f"{field} set: {note.strip()}")
    r.fm[field] = value
    if field == "exception" and value is None:  # the attribute is absent where there is none
        r.fm.pop("exception")
    if r.type in OPTIONAL and field in OPTIONAL[r.type]:  # a field the record lacked is written in its place in the kind's order
        r.fm = {**{k: r.fm[k] for k in SCHEMA[r.type] if k in r.fm}, **{k: v for k, v in r.fm.items() if k not in SCHEMA[r.type]}}
    if changes_claim:  # the second reader read the claim as it stood
        titled = field == "title" and not to_summary  # the title's own note says what changed: the clearing is a sentence of it
        clear_crosscheck(r, today, f"the {field} changed" + (f"; it read: {code_span(old)}" if field == "summary" and old else "")
                         + ("; the summary was set" if to_summary else ""), fold=titled)
    return True


def cmd_set(cfg, recs, a, today):
    r = get(recs, a.id)
    apply_set(cfg, r, a.field, a.value, a.note, a.to_summary, today)
    save(cfg, r)
    return [], [r]


# The keys of a row of `flow set --from`, and the ones it must have.
SET_ROW_KEYS = ("id", "field", "value", "note", "to_summary")


def set_row(line):
    """A row of the file as (id, field, value, note, to_summary), each the type `set` takes; refused, the refusal saying
    what is wrong, for a line that is not a JSON object, a key it lacks or does not know, a value of the wrong type.
    The refusal carries the id and the field the row names, where it names them, as `.ident`."""
    ident = [None, None]
    try:
        try:
            row = json.loads(line)
        except ValueError as e:
            raise Refused(f"not valid JSON ({e})")
        if not isinstance(row, dict):
            raise Refused("a row is a JSON object: {\"id\", \"field\", \"value\"}, with \"note\" and \"to_summary\" where there are any")
        ident = [row.get("id") if isinstance(row.get("id"), str) else None, row.get("field") if isinstance(row.get("field"), str) else None]
        for k in ("id", "field", "value"):
            if k not in row:
                raise Refused(f"the row has no \"{k}\"")
        unknown = [k for k in row if k not in SET_ROW_KEYS]
        if unknown:
            raise Refused(f"the row has no key {', '.join(map(json.dumps, unknown))}; its keys are {', '.join(SET_ROW_KEYS)}")
        for k in ("id", "field", "value") + (("note",) if "note" in row else ()):
            if not isinstance(row[k], str):
                raise Refused(f"\"{k}\" is a string" + (" (`none` clears a field)" if k == "value" else ""))
        if not isinstance(row.get("to_summary", False), bool):
            raise Refused("\"to_summary\" is true or false")
        return row["id"], row["field"], row["value"], row.get("note"), row.get("to_summary", False)
    except Refused as e:
        e.ident = ident
        raise


def batch_set(cfg, recs, source, today):
    """`flow set --from FILE`: the rows of FILE (`-`, the standard input) applied to the tree `recs`, read once, as a
    `flow set` applies one each; the changed records written whole, markdownlint run once over them, a record that fails put
    back as it was; the index written once.  A row refused never stops the run.  Returns the answer's fields."""
    text = read_rows(source)
    written, unchanged, refused, applied, first = 0, 0, [], {}, {}
    for n, line in enumerate(text.splitlines(), 1):  # a row's number is its line's in the file; blank lines are no rows
        if not line.strip():
            continue
        ident = [None, None]
        try:
            id_, field, value, note, to_summary = set_row(line)
            ident = [id_, field]
            r = get(recs, id_)
            was = first.get(id_) or (copy.deepcopy(r.fm), r.body)
            if apply_set(cfg, r, field, value, note, to_summary, today, skip_standing=True):
                first.setdefault(id_, was)
                applied.setdefault(id_, []).append((n, field))
            else:
                unchanged += 1
        except Refused as e:
            who = getattr(e, "ident", None) or ident
            refused.append({"row": n, "id": who[0], "field": who[1], "msg": str(e)})
    changed = {i: recs[i] for i in applied}
    texts = {i: record_text(cfg, r) for i, r in changed.items()}
    olds = {i: r.path.read_text(encoding="utf-8") for i, r in changed.items()}
    paths = [r.path for r in changed.values()]
    before = mdlint_many(cfg, paths) if paths else None
    try:
        for i, r in changed.items():
            write_whole(r.path, texts[i])
        after = mdlint_many(cfg, paths) if before is not None else None
    except BaseException:  # the run happens whole or not at all: each record as it was
        for i, r in changed.items():
            write_whole(r.path, olds[i])
        raise
    failed = {}
    if before is not None and after is not None:
        for i, r in changed.items():
            rose = [k for k, v in after[r.path][0].items() if v > before[r.path][0].get(k, 0)]
            if rose:
                failed[i] = next(ln for ln in after[r.path][1] if re.search(rf"\b{rose[0]}\b", ln)).replace(f"{r.path}:", f"{rel(cfg, r.path)}:", 1)
    for i, line in failed.items():  # a record whose lint fails is put back whole, and each of its rows is refused
        write_whole(changed[i].path, olds[i])
        changed[i].fm, changed[i].body = first[i]
        refused += [{"row": n, "id": i, "field": field, "msg": f"markdownlint reports new violations, the record put back as it was: {line}"}
                    for n, field in applied[i]]
    kept = [i for i in changed if i not in failed]
    written = sum(len(applied[i]) for i in kept)
    refused.sort(key=lambda x: x["row"])
    half = [i for i in kept if any(x["id"] == i for x in refused)]
    return {"written": written, "unchanged": unchanged, "refused": refused, "half": half, "changed": [recs[i] for i in kept]}


def code_span(text):
    """The text as a Markdown code span: the fence one backtick longer than the longest run of backticks in it, and the text
    padded with a space where it opens or ends with a backtick, so a word in angle brackets is no HTML to the linter and a
    whole sentence is no sentence to the reflow."""
    text = str(text or "")
    longest = max((len(m) for m in re.findall(r"`+", text)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def plus_minus(changes, usage):
    """The +X and -Y of `flow ref` and `flow serves`, as (added, removed): refused with no change, a change that is no
    +X or -Y, and an entry both added and removed."""
    if not changes:
        raise Refused(f"{usage}: +X adds an entry and -Y removes one")
    add, drop = [], []
    for c in changes:
        if c[:1] not in "+-" or not c[1:].strip() or c[1:] != c[1:].strip():
            raise Refused(f"{c!r}: each change is +X to add an entry or -Y to remove one, X and Y ids")
        (add if c[0] == "+" else drop).append(c[1:])
    both = sorted(set(add) & set(drop))
    if both:
        raise Refused(f"{', '.join(both)} both added and removed")
    return list(dict.fromkeys(add)), list(dict.fromkeys(drop))


def cmd_ref(cfg, recs, a, today):
    """A record's references after its mint, any record in any state: an entry added is an id that exists, never the
    record's own and never one it holds; an entry removed is one it holds.  An idea among them lists the record in its
    consumed_by, written with the reference, whatever the idea's state; the last card a consumed idea lists is not removed."""
    r = get(recs, a.id)
    add, drop = plus_minus(a.changes, f"ref takes +X and -Y: flow ref {r.id} +X -Y")
    held = list(r["references"] or [])
    lacks = [x for x in drop if x not in held]
    if lacks:
        raise Refused(f"{r.id} references no {', '.join(lacks)}; its references: {', '.join(map(str, held)) or 'none'}")
    for x in drop:
        if x in recs and recs[x].type == "idea" and recs[x]["state"] == "consumed" and consumed_list(recs[x]) == [r.id]:
            raise Refused(f"{x} is consumed and {r.id} is the last card it lists: `flow reopen {x} --reason R` first")
    there = [x for x in add if x in held]
    if there:
        raise Refused(f"{r.id} references {', '.join(there)} already")
    mint_refs(recs, add, r.id)
    r.fm["references"] = [x for x in held if x not in drop] + add
    changed = [r]
    ideas = mirror_add(cfg, recs, r, add, unsaved=changed)
    for x in drop:
        if x in recs and recs[x].type == "idea":
            recs[x].fm["consumed_by"] = [c for c in consumed_list(recs[x]) if c != r.id]
            changed.append(recs[x])
            ideas.append(recs[x])
    save_many(cfg, changed)
    return [], [r] + ideas


def cmd_serves(cfg, recs, a, today):
    """What an open question serves after its mint: an entry added is an open goal or direction; one removed is one held."""
    q = get(recs, a.id, "question", ("open",))
    add, drop = plus_minus(a.changes, f"serves takes +G and -D: flow serves {q.id} +G -D")
    held = list(q["serves"] or [])
    lacks = [x for x in drop if x not in held]
    if lacks:
        raise Refused(f"{q.id} serves no {', '.join(lacks)}; it serves {', '.join(map(str, held)) or 'nothing'}")
    there = [x for x in add if x in held]
    if there:
        raise Refused(f"{q.id} serves {', '.join(there)} already")
    check_serves(recs, add)
    q.fm["serves"] = [x for x in held if x not in drop] + add
    save(cfg, q)
    return [], [q]


def cmd_tag(cfg, recs, a, today):
    """`+T` adds a tag, `-T` removes one, the record's other tags kept in their order; no vocabulary is checked."""
    r = get(recs, a.id)
    if not a.changes:
        raise Refused(f"tag takes +T to add a tag and -T to remove one: flow tag {r.id} +T -U")
    add, drop = [], []
    for c in a.changes:
        if c[:1] not in "+-" or not c[1:].strip() or c[1:] != c[1:].strip():
            raise Refused(f"{c!r}: each change is +T to add a tag or -T to remove one, T a word")
        (add if c[0] == "+" else drop).append(c[1:])
    both = sorted(set(add) & set(drop))
    if both:
        raise Refused(f"{', '.join(both)} both added and removed")
    tags = list(r["tags"] or [])
    lacks = [t for t in drop if t not in tags]
    if lacks:
        raise Refused(f"{r.id} carries no tag {', '.join(lacks)}; its tags: {', '.join(map(str, tags)) or 'none'}")
    new = [t for t in tags if t not in drop] + [t for t in dict.fromkeys(add) if t not in tags]
    if new == tags:
        raise Refused(f"{r.id} carries {', '.join(add)} already")
    r.fm["tags"] = new
    save(cfg, r)
    return [], [r]


def cmd_note(cfg, recs, a, today):
    """A file's text appended to a record's body under today's date, through the record's own write (the reflow,
    markdownlint and the revert on a new violation): a body is edited without its file name guessed."""
    r = get(recs, a.id)
    text = read_body(a.body)
    if not text.strip():
        raise Refused(f"{a.body} is empty: a note needs words")
    append_note(r, today, "note:", text)
    save(cfg, r)
    return [], [r]


def crosscheck_row(line):
    """A row of `flow crosscheck --from` as (id, by, body): the body is the note's text, as a row of `set --from` holds its note."""
    return string_row(line, ("id", "by", "body"), "{\"id\": \"finding-0012\", \"by\": \"WHO\", \"body\": \"what was opened and what was not checked\"}")


def check_crosscheck(f, by, body):
    """The words of a crosscheck as a finding takes them: who read it on one line, and a body that says something; refused otherwise."""
    if not by.strip() or "\n" in by or "\r" in by:
        raise Refused("--by names who read the finding, in words on one line")
    if not body.strip():
        raise Refused(f"the body of {f.id}'s crosscheck is empty: it says what was opened and what was not checked")


def set_crosscheck(f, by, body, today):
    """The record of the second reader's check on a standing finding, a dated note holding the body, replacing one it carried;
    the caller writes the record."""
    check_crosscheck(f, by, body)
    f.fm["crosscheck"] = {"by": by.strip(), "date": today}
    f.fm = {**{k: f.fm[k] for k in SCHEMA["finding"] if k in f.fm}, **{k: v for k, v in f.fm.items() if k not in SCHEMA["finding"]}}
    append_note(f, today, f"crosscheck by {by.strip()}:", body)


def cmd_crosscheck(cfg, recs, a, today):
    """`flow crosscheck F --by WHO --body FILE`: who read a standing finding beyond the session that minted it, and the day,
    written in its `crosscheck` with FILE as a dated note; `--from FILE` takes one row a finding, all or none."""
    if a.from_file is not None:
        if a.finding or a.by is not None or a.body is not None:
            raise Refused("--from takes no FINDING, --by or --body beside it: each row carries its own")
        good, bad = file_rows(a.from_file, crosscheck_row)
        refused = [f"row {n}" + (f", {row_said(line, 'id')}" if row_said(line, "id") else "") + f": {msg}" for n, line, msg in bad]
        seen, out = set(), []
        for n, (ident, by, body) in good:
            try:
                if ident in seen:
                    raise Refused("a finding is read once in a run: its id is in an earlier row")
                seen.add(ident)
                f = standing_finding(recs, ident, "carries a crosscheck")
                check_crosscheck(f, by, body)
                out.append((f, by, body))
            except Refused as e:
                refused.append(f"row {n}, {ident}: {e}")
        if refused:
            raise Refused(f"{len(refused)} row(s) refused, nothing written:\n" + "\n".join(refused))
        if not out:
            raise Refused(f"{'the standard input' if a.from_file == '-' else a.from_file} holds no row: nothing was written")
        for f, by, body in out:
            set_crosscheck(f, by, body, today)
        save_many(cfg, [f for f, _, _ in out])
        return [], [f for f, _, _ in out]
    if not a.finding or a.by is None or a.body is None:
        raise Refused("flow crosscheck takes FINDING --by \"WHO\" --body FILE, both required, or --from FILE")
    f = standing_finding(recs, a.finding, "carries a crosscheck")
    set_crosscheck(f, a.by, read_body(a.body), today)
    save(cfg, f)
    return [], [f]


# --- the reference library, asked and never read ----------------------------------

def stat(r):
    """What a listing shows after a record's id: its state, or the forms a standing finding's evidence carries, its
    trust; a removed finding is `removed`."""
    return (", ".join(forms_of(r)) or "no evidence") if r.type == "finding" and r["state"] != "removed" else r["state"]


def row_state(cfg, recs, r, today):
    """What a `flow find` row shows after the id: the state, with an open card's standing and a closed card's pile in
    brackets; a finding's forms."""
    if r.type in CARDS:
        extra = standing_words(cfg, recs, r, today) if r["state"] == "open" else f"{pile_of(r)} pile"
        return f"{r['state']} ({extra})"
    return stat(r)


def changed_words(cfg, recs, r, today):
    """What a transition's `changed` line says of a record inside its parentheses: the state, a card's standing or pile after
    a comma (`open, held`), a finding's forms.  A parked standing carries its day, `parked since DATE` (the lists and
    `--json` keep the bare word)."""
    st = row_state(cfg, recs, r, today) or ""
    st = st.replace(" (", ", ", 1)[:-1] if r.type in CARDS and st.endswith(")") else st
    p = r["parked"] if r.type in ("question", "task") and r["state"] == "open" else None
    day = p.get("date") if isinstance(p, dict) else p
    if day and ", parked" in st:
        st = re.sub(r", parked(?=,|$)", f", parked since {day}", st, count=1)
    return st


def library_keys(cfg):
    """What the bound library answers to `keys`: its cite prefix and each card's state and grade.
    None when the project binds no library; `{"error": …}` when the command does not answer."""
    if not cfg.library_cmd:
        return None
    try:
        r = subprocess.run(cfg.library_cmd + ["keys"], capture_output=True, text=True, cwd=cfg.root, timeout=60)
        ans = json.loads(r.stdout)
        ans["cite_re"] = re.compile(r"(?<![A-Za-z0-9])%s([a-z0-9][a-z0-9-]*)" % re.escape(ans["cite_prefix"]))
        ans["cite_ex_re"] = re.compile(r"(?<![A-Za-z0-9])%s([a-z0-9][a-z0-9-]*)#([a-z0-9][a-z0-9-]*)" % re.escape(ans["cite_prefix"]))
        if not isinstance(ans["cards"], dict):
            raise ValueError("no cards")
        if r.returncode != 0:
            return {"error": "; ".join(str(p.get("msg")) for p in ans.get("problems") or []) or f"exit {r.returncode}"}
        return ans
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as e:
        return {"error": f"{' '.join(cfg.library_cmd)} keys: {e}"}


# --- views -------------------------------------------------------------------

def refers_to(r, target, opaque=("formal", "peer-reviewed")):
    """Whether record r names `target`, a record's id or a repository path, by a link (`references`, `answered_by`,
    `serves`, `consumed_by`, an item of `blocked_by.on`), an evidence item, a source that is a path or a body link."""
    if any(v == target for _, v in link_ids(r)):
        return True
    if "evidence" in r.fm and any(evidence_path(e, opaque) == target for e in r["evidence"] or []):
        return True
    if source_path(r) == target:
        return True
    return target in tree_links(r.body)


def referrers(recs, target, deep=False, opaque=("formal", "peer-reviewed"), depth=1, also=()):
    """The ids of the records naming `target` within `depth` steps (1 the records naming it); with `deep`, of those naming
    them, and so on, with no bound.  `also` are records that name it besides, at the first step (the records a document's labels
    name, where `target` is that document)."""
    found, frontier, step = set(), [target], 0
    while frontier and (deep or step < depth):
        step += 1
        nxt = []
        for i in also if step == 1 else ():
            if i in recs and i not in found and i != target:
                found.add(i)
                nxt.append(i)
        for x in frontier:
            for r in recs.values():
                if r.id not in found and r.id != target and refers_to(r, x, opaque):
                    found.add(r.id)
                    nxt.append(r.id)
        frontier = nxt
    return found


def linked_by(recs, id_):
    """The records that refer to a record by a link, the notice's readers: (record, field) for each."""
    return [(r, f) for r in sorted(recs.values(), key=lambda r: r.id) for f, v in link_ids(r) if v == id_ and r.id != id_]


def cmd_find(cfg, recs, a, today):
    hits = []
    try:
        grep = re.compile(a.grep, re.I) if a.grep else None
    except re.error as e:
        raise Refused(f"--grep {a.grep!r} is not a regular expression: {e}")
    if a.deep and not a.refers:
        raise Refused("--deep follows --refers: flow find --refers ID --deep")
    if a.depth is not None and (not a.refers or a.deep):
        raise Refused("--depth bounds --refers: flow find --refers ID --depth N" if not a.refers else
                      "--deep follows --refers with no bound and --depth stops it at N steps: one of the two")
    if a.depth is not None and a.depth < 1:
        raise Refused(f"--depth {a.depth}: the steps --refers follows, 1 (plain --refers) or more; --deep for no bound")
    if a.only and not a.form:
        raise Refused("--only holds the forms of --form: flow find --form stated --only")
    if a.state in OLD_TASK_STATES:
        raise Refused(f"--state {a.state} went with the model's states: a task is `open` now, its standing calculated; "
                      "`flow find --ready` lists the cards a refill may draw, `--held` those in a hand, `--state open` every live card")
    if (a.signals or a.by_value) and a.type != "finding":
        raise Refused(f"{'--signals' if a.signals else '--by-value'} is read of the findings: flow find --type finding {'--signals' if a.signals else '--by-value'}")
    if a.pile and a.pile not in ("discard", "graveyard"):
        raise Refused(f"--pile {a.pile!r}: a pile is `discard` (a card closed with success) or `graveyard` (a removed or broken one)")
    if a.deck and a.deck != COMMON and a.deck not in cfg.owners:
        raise Refused(f"--deck {a.deck!r} is not one of {', '.join(cfg.owners)}, nor `{COMMON}`")
    if a.value and a.value != "none" and a.value not in cfg.values:
        raise Refused(f"--value {a.value!r} is not one of {', '.join(cfg.values)}, nor `none` (the records not judged)")
    target = a.refers if not a.refers or a.refers in recs else norm_path(a.refers)  # a path is compared as the records carry it
    # a document `[documents] globs` names: the records its labels name are among those naming it
    labelled = {p["id"] for d in read_documents(cfg, None, [target]) for p in d["parts"]} if a.refers and target not in recs and target in document_files(cfg) else ()
    naming = referrers(recs, target, a.deep, cfg.opaque_forms, a.depth or 1, labelled) if a.refers else None
    for r in recs.values():
        if a.type and r.type != a.type:
            continue
        if a.state and r["state"] != a.state:
            continue
        if not a.state and r["state"] == "removed" and not a.id_ and not a.pile:  # a removed record opens by its id, and is listed when asked by its state or its pile
            continue
        if a.id_ and r.id not in a.id_:
            continue
        if a.form and (r.type != "finding" or not set(a.form) <= set(forms_of(r)) or (a.only and set(a.form) != set(forms_of(r)))):
            continue
        if a.exception and (r.type != "finding" or r["exception"] is None):
            continue
        if a.crosscheck and (r.type != "finding" or r["state"] != "standing" or r["crosscheck"] is not None
                             or (a.crosscheck == "owed" and set(forms_of(r)) & set(cfg.machine_checked))):
            continue
        if a.tag and a.tag not in (r["tags"] or []):
            continue
        if a.owner and r["owner"] != a.owner:
            continue
        if a.value and ("value" not in SCHEMA[r.type] or (r["value"] is not None if a.value == "none" else r["value"] != a.value)):  # a card's or a finding's value, `none` those not judged
            continue
        if naming is not None and r.id not in naming:
            continue
        if a.parked and (r.type not in ("question", "task") or r["parked"] is None):
            continue
        if a.blocked and not blocked_now(cfg, recs, r, today):  # the records whose block holds today
            continue
        if a.held and not is_held(r):
            continue
        if a.ready and card_standing(cfg, recs, r, today) != ["ready"]:  # the cards a refill may draw now
            continue
        if a.deck and not (r.type in CARDS and r["state"] == "open" and r["drawn"] is None and deck_of(r) == a.deck):  # in the deck, in no hand
            continue
        if a.pile and pile_of(r) != a.pile:
            continue
        if a.ranked and r["rank"] is None:
            continue
        if a.grep and not grep.search(render(r.fm, r.body)):
            continue
        hits.append(r)
    return by_value(cfg, recs, hits) if a.by_value else hits


def referrer_counts(recs):
    """For each id, how many live records name it in `references` (a record naming itself, and a removed record, not counted)."""
    n = Counter()
    for r in recs.values():
        if r["state"] != "removed":
            n.update({str(x) for x in (r["references"] or []) if x != r.id})
    return n


def by_value(cfg, recs, findings):
    """The findings in the order calculated, none stored: the value's level highest first, then the records naming the finding in
    `references`, then newest first; those not judged (a word outside the levels too) last, in the same order among themselves."""
    counts = referrer_counts(recs)
    level = lambda r: cfg.values.index(r["value"]) if r["value"] in cfg.values else -1
    return sorted(findings, key=lambda r: (level(r), counts[r.id], str(r["created"] or ""), r.id), reverse=True)


def signals_of(cfg, recs, findings):
    """The inputs of the judgment of a finding's value, one dict each, by id: `answers` (the questions it settles), `serves` (the goals and
    directions those serve), `parts` (the parts of the documents whose label names it), `referrers` (the count of records naming it)."""
    counts = referrer_counts(recs)
    parts = [p for d in read_documents(cfg, None) for p in d["parts"]] if cfg.doc_globs else []
    out = {}
    for f in findings:
        qs = sorted((q for q in recs.values() if q.type == "question" and q["answered_by"] == f.id and q["state"] != "removed"), key=lambda q: q.id)
        served = list(dict.fromkeys(str(g) for q in qs for g in q["serves"] or []))
        out[f.id] = {"answers": refs(recs, [q.id for q in qs]), "serves": refs(recs, served),
                     "parts": [{k: p[k] for k in ("path", "line", "text")} for p in parts if p["id"] == f.id], "referrers": counts[f.id]}
    return out


def signal_lines(sig):
    """A finding's signals as the lines printed under its row."""
    named = lambda xs: "; ".join(f"{x['id']} — {x['title']}" if x["title"] else x["id"] for x in xs) or "none"
    return [f"  answers: {named(sig['answers'])}", f"  serves: {named(sig['serves'])}",
            "  parts: " + ("; ".join(f"{p['path']}:{p['line']} — {p['text']}" for p in sig["parts"]) or "none"),
            f"  referrers: {sig['referrers']}"]


def backlinks(recs, id_):
    """The records naming a record, by the link they name it in: the five fields, `blocked_by` for a block's item."""
    out = defaultdict(list)
    for r, f in linked_by(recs, id_):
        if r.id not in out[f]:
            out[f].append(r.id)
    return dict(out)


def links(r, recs=()):
    """The records r names, by field; `blocked_by` the records among what it waits on, a date and words being none."""
    out = {}
    for f, v in link_ids(r):
        if f == "blocked_by" and v not in recs:
            continue
        out.setdefault(f, [])
        if v not in out[f]:
            out[f].append(v)
    return out


def forms_of_standing(cfg, recs):
    """The standing findings, by id, with their items: [(finding, [(item, its form)])]."""
    return [(f, [(str(e), evidence_form(e)) for e in f["evidence"] or []]) for f in sorted(recs.values(), key=lambda r: r.id)
            if f.type == "finding" and f["state"] == "standing"]


def cmd_forms(cfg, recs, a):
    """`flow forms`: a read, nothing written.  Returns (the forms' rows, drop) where drop is None, or {"kept", "left", "plan"} under --drop.
    A form's row: whether [evidence] forms and `offered` hold it, how many standing findings carry an item of it (of a form outside
    [evidence] forms, under an exception), of those how many would keep an item of another accepted form were its items gone, and
    how many would be left with none."""
    standing = forms_of_standing(cfg, recs)
    carried = []
    for _, items in standing:
        carried += [f for _, f in items if f]
    names = list(dict.fromkeys([*known_forms(cfg), *cfg.offered, *sorted(set(carried))]))
    drop = list(dict.fromkeys(a.drop or []))
    if a.plan is not None and not drop:
        raise Refused("--plan writes the rows of --drop: flow forms --drop FORM --plan FILE")
    for f in drop:
        if f not in cfg.forms:
            raise Refused(f"--drop {f}: {f!r} is no form of [evidence] forms ({', '.join(cfg.forms)}): only an accepted form is dropped")

    def split(gone, f_items):
        """Of a finding's items, those of the forms in `gone`, and whether an item of another accepted form stays."""
        out = [e for e, form in f_items if form in gone]
        return out, any(form in cfg.forms and form not in gone for _, form in f_items) if out else None

    rows = []
    for name in names:
        carry = [(f, items) for f, items in standing if any(form == name for _, form in items)
                 and (name in cfg.forms or isinstance(f["exception"], str) and f["exception"].strip())]
        keep = sum(split({name}, items)[1] for _, items in carry)
        rows.append({"form": name, "accepted": name in cfg.forms, "offered": name in cfg.offered, "findings": len(carry),
                     "keep": keep, "none": len(carry) - keep})
    if not drop:
        return rows, None
    kept, left = [], []
    for f, items in standing:
        gone, stays = split(set(drop), items)
        if not gone:
            continue
        (kept if stays else left).append((f, gone, [e for e, _ in items]))
    sig = signals_of(cfg, recs, [f for f, _, _ in left])
    plan = [{"id": f.id, "old": e, "reason": f"the form {evidence_form(e)} is no longer accepted"} for f, gone, _ in kept for e in gone]
    return rows, {"drop": drop,
                  "kept": [{"id": f.id, "title": f["title"], "items": gone} for f, gone, _ in kept],
                  "left": [{"id": f.id, "title": f["title"], "items": gone, "answers": sig[f.id]["answers"], "serves": sig[f.id]["serves"]} for f, gone, _ in left],
                  "plan": plan}


def form_lines(rows):
    """The forms' rows as the lines `flow forms` prints."""
    return [f"{r['form']}: {'in forms' if r['accepted'] else 'not in forms'}, {'offered' if r['offered'] else 'not offered'}; "
            f"{r['findings']} standing finding(s) carry it" + (" under an exception" if not r["accepted"] else "")
            + f"; {r['keep']} would keep an item of another accepted form, {r['none']} would be left with none" for r in rows]


def drop_lines(d):
    """The groups of `flow forms --drop` as lines."""
    titled = lambda x: f"{x['id']} — {x['title']}" if x["title"] else x["id"]
    out = [f"dropping {', '.join(d['drop'])}: {len(d['kept'])} finding(s) keep an item of an accepted form, {len(d['left'])} finding(s) are left with none"]
    out.append("keep an item of an accepted form (the items that would go):")
    out += [f"  {titled(x)}: {'; '.join(x['items'])}" for x in d["kept"]] or ["  none"]
    out.append("left with none (removed, given other evidence, or given an exception, as the person rules):")
    for x in d["left"]:
        out.append(f"  {titled(x)}: {'; '.join(x['items'])}")
        named = lambda xs: "; ".join(titled(y) for y in xs) or "none"
        out += [f"    answers: {named(x['answers'])}", f"    serves: {named(x['serves'])}"]
    return out + ([] if d["left"] else ["  none"])


def cmd_tags(cfg, recs, a, today):
    """Every tag in use with the records carrying it, and the records carrying none; a removed record is in neither."""
    tags, untagged = defaultdict(list), []
    for r in sorted(recs.values(), key=lambda r: r.id):
        if r["state"] == "removed" or (a.type and r.type != a.type):
            continue
        if r["tags"]:
            for t in r["tags"]:
                tags[str(t)].append(r.id)
        else:
            untagged.append(r.id)
    return {t: tags[t] for t in sorted(tags)}, untagged


def cmd_artifacts(cfg, recs, a, today):
    """Every repository path a record refers to, by an evidence item, a body link or a source that is a path of the
    tree, with the records naming it and
    whether it is in the tree: the artifacts index, a pure function of the records."""
    paths = defaultdict(list)
    stated = defaultdict(set)  # a document `[documents] globs` names -> the records its labels name
    for d in read_documents(cfg, None):
        for part in d["parts"]:
            stated[d["path"]].add(part["id"])
    for r in sorted(recs.values(), key=lambda r: r.id):
        if r["state"] == "removed":
            continue
        for doc in sorted(stated):
            if r.id in stated[doc]:
                paths[doc].append({"id": r.id, "via": "label"})
        for e in (r["evidence"] or []) if "evidence" in r.fm else []:
            p = evidence_path(e, cfg.opaque_forms)
            if p:
                paths[p].append({"id": r.id, "via": "evidence"})
        for p in sorted(set(tree_links(r.body))):
            paths[p].append({"id": r.id, "via": "body"})
        p = source_path(r)  # a source in words is no path; one that is a path is listed whether or not it is still in the tree
        if p and r.id not in [x["id"] for x in paths[p]]:
            paths[p].append({"id": r.id, "via": "source"})
    return [{"path": p, "exists": (cfg.root / p).exists(), "records": paths[p]} for p in sorted(paths)]


def document_places(cfg, text):
    """The places of a Markdown document a finding's evidence could anchor to, in the file's order, outside code fences and a
    leading front matter block: each heading (its anchor as `heading_places` computes it), each numbered statement (one of
    `[evidence] statement_words`, then a number, opening a line after optional `**` or `#` marks; its anchor the word and the
    number) and each table row whose first cell matches `[evidence] row_id` (its anchor that cell), as dicts `kind`, `anchor`,
    `line` (1-based), `level` (a heading's, else None), `text`, `also` (a heading that opens a statement too is one place of
    kind `statement` that also answers to its heading's anchor).  The reading is the one `_resolve_document` makes of a target."""
    lines = text.split("\n")
    heads = {n: (a, lv, t) for a, n, lv, t in heading_places(text)}
    stmt = re.compile(r"^ {0,3}(?:#{1,6}[ \t]+)?(?:\*\*)?(%s)( ?)(\d+(?:\.\d+)*)\b" % "|".join(map(re.escape, cfg.stmt_words))) if cfg.stmt_words else None
    row = re.compile(r"^\| *([^|]*?) *\|")
    out, fence = [], None
    for n in range(front_end(lines), len(lines)):
        line = lines[n]
        was, fence = fence, fence_after(fence, line)
        if was is not None or fence is not None:
            continue
        m, r = (stmt.match(line) if stmt else None), row.match(line)
        if m:
            place = {"kind": "statement", "anchor": m.group(1) + m.group(2) + m.group(3), "line": n + 1, "level": None,
                     "text": line.strip(), "also": None}
            if n in heads:
                place.update(level=heads[n][1], also=heads[n][0])
            out.append(place)
        elif n in heads:
            out.append({"kind": "heading", "anchor": heads[n][0], "line": n + 1, "level": heads[n][1], "text": heads[n][2].strip(), "also": None})
        elif r and re.fullmatch(cfg.row_id, r.group(1)):
            out.append({"kind": "row", "anchor": r.group(1), "line": n + 1, "level": None, "text": line.strip(), "also": None})
    return out


def cited_place(cfg, places, anchor):
    """The index of the place an evidence target's anchor names among a document's places, in the order `_resolve_document`
    reads it (a row, a numbered statement, a heading); None where it names none."""
    target = f"x.md#{anchor}"
    if cfg.ev_row.match(target):
        return next((i for i, p in enumerate(places) if p["kind"] == "row" and p["anchor"] == anchor), None)
    s = cfg.ev_stmt.match(target)
    if s:
        said = s.group(2) + s.group(3) + s.group(4)
        hits = [i for i, p in enumerate(places) if p["kind"] == "statement"]
        found = next((i for i in hits if places[i]["anchor"] == said), None)
        return found if found is not None else next((i for i in hits if re.match(re.escape(said) + r"\b", places[i]["anchor"])), None)
    return next((i for i, p in enumerate(places) if anchor == (p["anchor"] if p["kind"] == "heading" else p["also"])), None)


def cmd_uncited(cfg, recs, path):
    """The places of one Markdown document of the project that no standing finding's evidence anchors to: (the uncited places,
    the number cited, the findings citing the file with no anchor).  A place is cited by an item of form `stated`,
    `statistical` or `reference` whose target is the file and that place; a heading also when a place in its section, up to the
    next heading of the same or a higher level, is cited."""
    norm = norm_path(path)
    if outside_tree(path) or not (cfg.root / norm).is_file():
        raise Refused(f"{path} is not a file of the tree: flow artifacts --uncited takes a Markdown document, written from the project root")
    if not norm.endswith(".md"):
        raise Refused(f"{path} is not Markdown (.md): a heading, a statement and a row are a Markdown document's anchors")
    places = document_places(cfg, (cfg.root / norm).read_text(encoding="utf-8"))
    direct, unanchored = set(), []
    for r in sorted(recs.values(), key=lambda r: r.id):
        if r.type != "finding" or r["state"] != "standing":
            continue
        bare = False
        for e in r["evidence"] or []:
            sp = split_evidence(e)
            if not sp or sp[0] not in ("stated", "statistical", "reference") or sp[0] in cfg.resolved or evidence_path(e, cfg.opaque_forms) != norm:
                continue
            if "#" not in sp[1]:
                bare = True
                continue
            i = cited_place(cfg, places, sp[1].split("#", 1)[1])
            if i is not None:
                direct.add(i)
        if bare:
            unanchored.append(r.id)
    if norm in document_files(cfg):  # a labelled part is cited where its label names a live record (a standing finding, an open question)
        labelled = {p["line"] for d in read_documents(cfg, None, [norm]) for p in d["parts"]  # its line, which a label alone under it names too
                    if p["id"] in recs and recs[p["id"]].type in ("finding", "question") and live(recs[p["id"]])}
        direct |= {i for i, p in enumerate(places) if p["line"] in labelled}
    cited = set(direct)
    for i, p in enumerate(places):
        if p["level"] is not None:
            end = next((j for j in range(i + 1, len(places)) if places[j]["level"] is not None and places[j]["level"] <= p["level"]), len(places))
            if any(j in direct for j in range(i, end)):
                cited.add(i)
    return [dict(p, text=p["text"][:100]) for i, p in enumerate(places) if i not in cited], len(cited), unanchored


# --- documents compiled from findings: the labels ------------------------------------
#
# A document of the project (`[documents] globs`) states results the records hold; a part of it names the record it states by a
# label, an HTML comment holding one record id, alone on the line directly under the part or closing its line.  One reader finds
# the labels and the parts that must carry one; the check (D1 to D5) and the views read its answer.

PART_CUT = 100  # the characters of a part's line that a part carries


def document_files(cfg):
    """The files `[documents] globs` names, as paths from the project root, sorted; none where `globs` is unset or empty."""
    found = set()
    for g in cfg.doc_globs:
        found |= {p.relative_to(cfg.root).as_posix() for p in cfg.root.glob(g) if p.is_file()}
    return sorted(found)


def label_pattern(cfg):
    """The text of a label, the id as this project's `flow.toml` shapes ids: a prefix of a kind, a hyphen, digits."""
    return r"<!--[ \t]*((?:%s)-\d+)[ \t]*-->" % "|".join(map(re.escape, cfg.prefix.values()))


def read_document(cfg, recs, path, text, strict=None):
    """The labels of one document's text (the lines outside code fences and a leading front matter block): returns
    `(parts, missing, problems)`.  `parts` are the labelled parts in the file's order, each `{"path", "line", "id", "text", "must"}`:
    `line` is the labelled line (1-based), `text` that line as written without its label, cut to 100 characters, `must` whether
    a `[documents] must` pattern matches it.  `missing` are the parts that must name a record and carry no label, `{"path", "line",
    "text"}`.  `problems` are the check's D1 to D5 in the shape `{"code", "id", "path", "msg"}`, the message opening `line N:`,
    in the file's order; D5 only where `strict` is true (None reads `[documents] strict`).  A label is in one of two places: alone on
    its line, directly under a line of text (blank or code above it, another label or nothing, and it is misplaced, D3), or
    closing a line, after its text; the part is that line.  Two labels on one part are D3 and the first stands for it.
    `recs` is the project's records, None where the caller wants no D1, D2 or D4."""
    strict = cfg.doc_strict if strict is None else strict
    lines = text.split("\n")
    pat = label_pattern(cfg)
    alone, tail = re.compile(r"[ \t]*%s[ \t]*" % pat), re.compile(r"%s[ \t]*$" % pat)
    cands, found = {}, []  # line index -> {"text", "ids"}; (line index, problem)
    fence, above = None, None  # the line above: None, "blank", "code", "label", "text"

    def bad(n, code, id_, msg):
        found.append((n, {"code": code, "id": id_, "path": path, "msg": f"line {n + 1}: {msg}"}))

    for n in range(front_end(lines), len(lines)):
        line = lines[n]
        was, fence = fence, fence_after(fence, line)
        if was is not None or fence is not None:
            above = "code"
            continue
        if not line.strip():
            above = "blank"
            continue
        m = alone.fullmatch(line)
        if m:
            if above == "text":
                cands[n - 1]["ids"].append((m.group(1), n))
            else:
                bad(n, "D3", m.group(1), f"the label {m.group(1)} is alone on its line with "
                    + {None: "nothing above it", "blank": "a blank line above it", "label": "another label alone on the line above it",
                       "code": "a code fence above it"}[above] + ": it stands directly under the line it labels")
            above = "label"
            continue
        body, ids = line.rstrip(), []
        while (m := tail.search(body)) and body[:m.start()].strip():
            ids.insert(0, (m.group(1), n))
            body = body[:m.start()].rstrip()
        if ids and re.fullmatch(pat, body.strip()):  # a line of nothing but labels is no part
            above = "label"
            continue
        cands[n] = {"text": body.strip(), "ids": ids}
        above = "text"
    parts, missing = [], []
    for n in sorted(cands):
        c = cands[n]
        must = any(rx.search(c["text"]) for rx in cfg.doc_must)
        if len(c["ids"]) > 1:
            bad(n, "D3", c["ids"][1][0], f"two labels on one part, {' and '.join(i for i, _ in c['ids'])}: a part names one record, "
                "and one that states several findings names their composite")
        if not c["ids"]:
            if must:
                missing.append({"path": path, "line": n + 1, "text": c["text"][:PART_CUT]})
                if strict:
                    bad(n, "D5", None, f"a part that must name a finding carries no label: {c['text'][:PART_CUT]}")
            continue
        id_ = c["ids"][0][0]
        parts.append({"path": path, "line": n + 1, "id": id_, "text": c["text"][:PART_CUT], "must": must})
        if recs is None:
            continue
        r = recs.get(id_)
        if r is None:
            bad(n, "D1", id_, f"the label {id_} names no record of the project")
        elif r["state"] == "removed":
            bad(n, "D1", id_, f"the label {id_} names a removed record")
        elif r.type not in ("finding", "question"):
            bad(n, "D1", id_, f"the label {id_} names {'an' if r.type[0] in 'aeiou' else 'a'} {r.type}: a label names a finding or a question")
        else:
            if (r.type == "finding" and r["state"] != "standing") or (r.type == "question" and r["state"] != "open"):
                bad(n, "D2", id_, f"the label {id_} names a {r.type} that is {r['state']}, not {'standing' if r.type == 'finding' else 'open'}")
            if must and r.type == "question":
                bad(n, "D4", id_, f"a part that must name a finding names {id_}, a question")
    return parts, missing, [p for _, p in sorted(found, key=lambda x: x[0])]


def read_documents(cfg, recs, paths=None, strict=None):
    """What the labels of the documents `[documents] globs` names say, one dict a document in path order, `[]` where the feature is
    off: `{"path", "parts", "missing", "problems"}`, each as `read_document` returns it.  `paths`, the documents wanted (each must
    be one of the globs' files, or it is refused naming it), narrows it.  This is the one reader of labels: the check, `flow parts`
    and the views that say where a record is stated all read it."""
    files = document_files(cfg)
    if paths is not None:
        want = []
        for p in paths:
            n = norm_path(p)
            if n not in files:
                raise Refused(f"{p} is not among the files [documents] globs names ({', '.join(cfg.doc_globs) or 'none bound'})")
            if n not in want:
                want.append(n)
        files = sorted(want)
    out = []
    for f in files:
        try:
            text = (cfg.root / f).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            raise Refused(f"{f}, named by [documents] globs, cannot be read as text: {e}")
        parts, missing, problems = read_document(cfg, recs, f, text, strict)
        out.append({"path": f, "parts": parts, "missing": missing, "problems": problems})
    return out


def stated_in(cfg, r):
    """The parts of the scanned documents whose labels name record `r`, in path and line order: where it is stated."""
    if not cfg.doc_globs or r.type not in ("finding", "question"):
        return []
    return [p for d in read_documents(cfg, None) for p in d["parts"] if p["id"] == r.id]


def cmd_parts(cfg, recs, a):
    """`flow parts`: the labelled parts of the scanned documents, the held parts with no label, the failures and the counts.
    Returns (the text's lines, the JSON's keys, the exit code's problems: D1 to D4, and D5 where `--strict`)."""
    if not cfg.doc_globs:
        return ["no documents bound: [documents] globs in flow.toml"], {"documents": [], "parts": [], "missing": [], "problems": []}, []
    docs = read_documents(cfg, recs, a.paths or None, bool(a.strict))
    parts, missing = [p for d in docs for p in d["parts"]], [m for d in docs for m in d["missing"]]
    problems = [p for d in docs for p in d["problems"]]
    summary = [{"path": d["path"], "held": sum(p["must"] for p in d["parts"]) + len(d["missing"]), "labelled": sum(p["must"] for p in d["parts"]),
                "other": sum(not p["must"] for p in d["parts"])} for d in docs]
    keys = {"documents": summary, "parts": parts, "missing": missing, "problems": problems}
    gone = [f"{m['path']}:{m['line']}: no label — {m['text']}" for m in missing]
    if a.missing:
        return gone or ["no held part without a label"], keys, problems
    title = lambda i: f"{i} ({recs[i]['title']})" if i in recs else f"{i} (no such record)"
    lines = [f"{p['path']}:{p['line']}: {title(p['id'])} — {p['text']}" for p in parts] + gone
    lines += [f"{p['path']}: {p['code']} {p['msg']}" for p in problems]
    lines += [f"{s['path']}: {s['labelled']} of {s['held']} held part(s) labelled, {s['other']} other part(s) naming a record" for s in summary]
    naming = lambda t, state: sum(1 for p in parts if p["id"] in recs and recs[p["id"]].type == t and recs[p["id"]]["state"] == state)
    lines.append(f"parts: {naming('finding', 'standing')} labelled naming a finding, {naming('question', 'open')} naming an open question, "
                 f"{len(missing)} held part(s) with no label, {len(problems)} failure(s)")
    lines.append("not checked: whether a part's text is its record's claim, and whether unlabelled text states a result")
    return lines, keys, problems


ABOUT_DEPTH = 2  # the links `flow about` follows from the records it is given where --depth is not given
ABOUT_LINKS = ("references", "answered_by", "serves", "blocked_by")  # `consumed_by` left out, the mirror of a reference


def first_sentence(text):
    """The first sentence of a text's first non-blank line, cut by the reflow's own rule."""
    line = next((l.strip() for l in text.split("\n") if l.strip()), "")
    return _builtin_reflow(line).split("\n")[0].strip()


def resolution_of(t):
    """The first sentence of the first `resolution:` note of a task's body, the note `flow make` writes; None where it has none."""
    m = RESOLUTION_NOTE.search(t.body or "")
    return first_sentence(t.body[m.end():]) or None if m else None


def about_subject(recs, ids, depth):
    """{id: distance} of the given records and every record within `depth` links of one of them, either direction, over
    `references`, `answered_by`, `serves` and the records among `blocked_by`'s items; a goal or a direction that is reached
    is in it and not walked through, and a removed record is left out."""
    near = defaultdict(set)
    for r in recs.values():
        if r["state"] == "removed":
            continue
        for f, v in link_ids(r):
            if f in ABOUT_LINKS and v in recs and v != r.id and recs[v]["state"] != "removed":
                near[r.id].add(v)
                near[v].add(r.id)
    dist, frontier = {i: 0 for i in ids}, list(ids)
    for step in range(1, depth + 1):
        nxt = []
        for x in frontier:
            if dist[x] and recs[x].type in ("goal", "direction"):
                continue
            for y in sorted(near[x]):
                if y not in dist:
                    dist[y] = step
                    nxt.append(y)
        frontier = nxt
    return dist


def about_entry(cfg, recs, r, dist, today):
    """One record of `flow about` as `--json` gives it: id, type, state, title, summary, distance; a finding's forms, an open
    card's standing, a done task's closing day and the first sentence of its resolution."""
    d = {"id": r.id, "type": r.type, "state": r["state"], "title": r["title"], "summary": r["summary"], "distance": dist[r.id]}
    if r.type == "finding":
        d["forms"] = forms_of(r)
    if r.type in CARDS and r["state"] == "open":
        d["standing"] = standing_words(cfg, recs, r, today)
    if r.type == "task" and r["state"] == "done":
        d["closed"], d["resolution"] = task_closed_day(r), resolution_of(r)
    return d


def cmd_about(cfg, recs, a, today):
    """What the records hold on a subject, read-only: the given records and those within `--depth` links of one of them, in
    sections (what the subject hangs from, its findings, its done tasks, its open cards) under a character budget.
    Returns (the text's lines, the JSON's keys)."""
    if a.depth < 1:
        raise Refused(f"--depth {a.depth}: the links flow about follows from the given records, 1 or more")
    ids = list(dict.fromkeys(a.ids))
    for i in ids:
        if i not in recs:
            raise Refused(f"{i} is no record of the project")
        if recs[i]["state"] == "removed":
            raise Refused(f"{i} is removed: a removed record is left out of flow about")
    dist = about_subject(recs, ids, a.depth)
    subject = sorted((recs[i] for i in dist), key=lambda r: (dist[r.id], r.id))  # nearer the given ones first, then by id
    row = lambda r: f"{r.id} — {row_state(cfg, recs, r, today)} — {r['title']}"
    done = sorted((r for r in subject if r.type == "task" and r["state"] == "done"), key=lambda r: str(task_closed_day(r)), reverse=True)
    sections = [
        ("Hangs from", "hangs_from", [(r, [row(r)] + ([f"  {r['summary']}"] if r.type == "question" and r["summary"] else []))
                                      for r in subject if r.type in ("goal", "direction", "question")]),
        ("Findings", "findings", [(r, [f"{r.id} — {r['title']} — forms: {', '.join(forms_of(r)) or 'none'}"] + ([f"  {r['summary']}"] if r["summary"] else []))
                                  for r in subject if r.type == "finding" and r["state"] == "standing"]),  # a finding is standing or removed
        ("Closed tasks", "closed_tasks", [(r, [f"{r.id} — closed {task_closed_day(r)} — {r['title']}"] + ([f"  {resolution_of(r)}"] if resolution_of(r) else []))
                                          for r in done]),
        ("Open cards", "open_cards", [(r, [row(r)]) for r in subject if r.type in ("idea", "task") and r["state"] == "open"]),
    ]
    head = "# About " + ", ".join(f"{i} ({recs[i]['title']})" for i in ids)

    def lay(budget):
        """The sections' lines and records shown within a budget of characters, and the number of records cut: an entry is whole
        or out, a section's heading goes with its first entry, and the first entry is always shown."""
        used, shown, text, left, cut = len(head) + 1, {key: [] for _, key, _ in sections}, [], 0, False
        for title, key, entries in sections:
            body = []
            for r, lines in entries:
                cost = sum(len(l) + 1 for l in lines) + (len(title) + 4 if not body else 0)
                if not cut and (used + cost <= budget or not any(shown.values())):
                    used += cost
                    body += lines
                    shown[key].append(r)
                else:
                    cut, left = True, left + 1
            if body:
                text += ["", f"## {title}", *body]
        return text, shown, left

    text, shown, left = lay(a.budget)
    counted = f"{len(subject)} record(s) within depth {a.depth} of {', '.join(ids)}"
    if left:
        full = lay(1 << 60)[0]
        need = len(head) + sum(len(l) + 1 for l in full) + 400  # the closing lines with room to spare
        counted += f"; {left} more beyond the budget: --budget {-(-need // 1000) * 1000}"
    lines = [head, *text, "", counted, f"searched: flow about {' '.join(ids)} --depth {a.depth}"]
    keys = {"about": ids, "depth": a.depth, **{key: [about_entry(cfg, recs, r, dist, today) for r in shown[key]] for _, key, _ in sections}, "left_out": left}
    return lines, keys


def render_directions(recs):
    """The open directions as the owner's list: the name, the date, the id and the words."""
    opn = sorted((r for r in recs.values() if r.type == "direction" and r["state"] == "open"), key=lambda r: r.id)
    out = ["# Directions", ""]
    for r in opn:
        words = " ".join(r.body.split())
        out.append(f"- **{r['title']}** ({r['created']}, `{r.id}`)" + (f" — {words}" if words else ""))
    return "\n".join(out + (["none"] if not opn else [])) + "\n"


def refs(recs, ids):
    """The items of a `refs` section: each id with its title and its type, both None for an id no record holds."""
    return [{"id": i, "title": recs[i]["title"] if i in recs else None, "type": recs[i].type if i in recs else None} for i in ids]


def standing_line(cfg, recs, r, today):
    """What `flow show` says of a card beside its fields: an open card's standing and its deck, a closed card's pile; None for
    a record that is no card."""
    if r.type not in CARDS:
        return None
    if r["state"] == "open":
        where = f"in {r['owner']}'s hand" if is_held(r) else f"in {r['owner']}'s deck" if r["owner"] else "in the common deck"
        return f"standing: {standing_words(cfg, recs, r, today)} ({where})"
    return f"pile: {pile_of(r)} (a card {r['state']} is in no deck and no hand)"


def show_text(cfg, recs, r, today):
    lines = [f"{rel(cfg, r.path)}", render(r.fm, r.body).rstrip("\n"), ""]
    if standing_line(cfg, recs, r, today):
        lines += [standing_line(cfg, recs, r, today), ""]
    if isinstance(r["exception"], str) and r["state"] != "removed":
        lines += [f"exception: {r['exception']}", ""]
    if isinstance(r["crosscheck"], dict):
        lines += [f"crosscheck: read by {r['crosscheck'].get('by')}, {r['crosscheck'].get('date')}", ""]
    lines.append("links:")
    for f, vals in links(r, recs).items():
        for v in vals:
            lines.append(f"  {f}: {v} — {recs[v]['title'] if v in recs else 'MISSING'}")
    bl = backlinks(recs, r.id)
    if bl:
        lines.append("back-references:")
        for f, ids in bl.items():
            for i in ids:
                lines.append(f"  {f} ← {i} — {recs[i]['title']}")
    stated = stated_in(cfg, r)
    if stated:
        lines.append("stated in:")
        lines += [f"  {p['path']}:{p['line']} — {p['text']}" for p in stated]
    return "\n".join(lines)


GRAPH_DEPTH = 2  # the links `flow graph --from ID` follows from ID where --depth is not given


def cmd_graph(cfg, recs, a, today):
    """The links of the records as text, every link but `consumed_by`, the mirror of a reference.  With --from ID the records
    within --depth links of ID (2 where not given), either direction, and the edges among them; --depth 0 the whole connected
    part.  Returns (text, left): the number of records of the connected part the bound left out."""
    if a.depth is not None and not a.frm:
        raise Refused("--depth bounds --from: flow graph --from ID --depth N")
    if a.depth is not None and a.depth < 0:
        raise Refused(f"--depth {a.depth}: the links --from follows, 1 or more, or 0 for the whole connected part")
    edges, left = [], 0
    for r in sorted(recs.values(), key=lambda r: r.id):
        for f, vals in links(r, recs).items():
            edges += [(r.id, v, f) for v in vals if f != "consumed_by"]
    depth = GRAPH_DEPTH if a.depth is None else a.depth
    if a.frm:
        reached, frontier, step = {a.frm}, [a.frm], 0
        keep = {a.frm}
        while frontier:
            step += 1
            nxt = []
            for x in frontier:
                for s, d, _ in edges:
                    for y in ((d,) if s == x else ()) + ((s,) if d == x else ()):
                        if y not in reached:
                            reached.add(y)
                            nxt.append(y)
                            if not depth or step <= depth:
                                keep.add(y)
            frontier = nxt
        left = len(reached) - len(keep)
        edges = [e for e in edges if e[0] in keep and e[1] in keep]
    more = f"{left} more record(s) beyond depth {depth}: --depth 0 for all" if left else None
    if a.dot:
        body = "\n".join(f'  "{s}" -> "{d}" [label="{f}"];' for s, d, f in edges)
        return f"digraph flow {{\n{body}\n}}" + (f"\n// {more}" if more else ""), left
    return "\n".join([f"{s} --{f}--> {d}" for s, d, f in edges] or ["no edges"]) + (f"\n{more}" if more else ""), left


# --- the cold-start bundle -------------------------------------------------------

def _section(lines, heading):
    """(start, end) of a `## heading` body, the heading line included; None when absent."""
    for i, l in enumerate(lines):
        m = re.match(r"^(#{1,6}) (.*?)\s*$", l)
        if m and m.group(2) == heading:
            lv = len(m.group(1))
            j = i + 1
            while j < len(lines) and not re.match(r"^#{1,%d} " % lv, lines[j]):
                j += 1
            return i, j
    return None


def passed_dates(cfg, recs, today):
    """The dates that have passed, as lines: a due date on an open task, a date a block waits on, with what the block
    still waits on where it holds on the rest."""
    out = []
    for r in sorted(recs.values(), key=lambda r: r.id):
        if r.type == "task" and r["state"] == "open" and r["due"] is not None and str(r["due"]) <= today:
            out.append(f"{rel(cfg, cfg.index)}: due {r['due']} has passed: {r.id} — {r['title']}")
        b = r["blocked_by"] if r.type in ("question", "task") and r["state"] == "open" else None
        holds = blocked_now(cfg, recs, r, today)
        for o in blocked_on(b):
            if blocker_kind(cfg, recs, o) == "date" and o <= today:
                out.append(f"{rel(cfg, cfg.index)}: the block's date has passed: {r.id} waits on {o} no longer"
                           + (f"; it still waits on {', '.join(holds)}" if holds else ""))
    return out


def hand_lines(cfg, recs, today):
    """Each owner's hand in full with its cards' ages, then each owner's deck with every card's standing, then the common deck
    as a count, its ranked cards being on the ranked list above.  Computed from the records, since the index never reads the day."""
    at = rel(cfg, cfg.index)
    out = [f"{at}: Hand"]
    for o in cfg.owners:
        held = held_by(recs, o)
        lim = int(cfg.hand.get(o, 0) or 0)
        out.append(f"{at}: {o}'s hand: {len(held)}" + (f" of {lim}" if lim else " held, no limit") + (":" if held else ""))
        out += [f"{at}:   {r.id} — {r['title']} ({r.type}, drawn {r['drawn']}, {age_days(r['drawn'], today)}; started {r['started']})"
                for r in held]
        deck = in_deck(recs, o)
        out.append(f"{at}: {o}'s deck: {len(deck)} card{'' if len(deck) == 1 else 's'}" + (":" if deck else ""))
        out += [f"{at}:   {r.id} — {r['title']} ({r.type}, {standing_words(cfg, recs, r, today)}"
                + (f", rank {r['rank']}" if r["rank"] is not None else "") + ")" for r in deck]
    common = in_deck(recs, None)
    out.append(f"{at}: the common deck: {len(common)} card{'' if len(common) == 1 else 's'}, "
               f"{sum(r['rank'] is not None for r in common)} on the ranked list above")
    out.append("")
    return out


def parameters(cfg):
    """The project's parameters a session needs before its first mint, read from flow.toml: the limits of a title and a summary,
    the values, the evidence forms, each hand's limit."""
    return {"title_max": cfg.title_max, "summary_max": cfg.summary_max, "values": list(cfg.values), "forms": list(cfg.forms),
            "hand": {o: int(cfg.hand.get(o, 0) or 0) for o in cfg.owners}}


def parameters_line(p, version=None):
    """The parameters as the one line `flow state` opens with, the flow script's version after them where it is known."""
    return (f"flow.toml: title ≤ {p['title_max']} characters, summary ≤ {p['summary_max']}; values {', '.join(p['values'])}; "
            f"evidence forms {', '.join(p['forms'])}; hands {', '.join(f'{o} {n}' for o, n in p['hand'].items())} (0 = no limit)"
            + (f"; flow script {version}" if version else ""))


def uncommitted_paths(cfg):
    """The paths `git status` lists at the project root, tracked or not, as paths relative to the root; None where git is absent or
    the root is in no work tree."""
    out = git(cfg, "status", "--porcelain", "-z", "--untracked-files=all", "--", ".")
    if out is None:
        return None
    prefix = (git(cfg, "rev-parse", "--show-prefix") or "").strip()
    paths, fields = [], out.split("\0")
    k = 0
    while k < len(fields):
        f = fields[k]
        k += 1
        if len(f) < 4:
            continue
        paths.append(f[3:].removeprefix(prefix))
        if f[0] in "RC" or f[1] in "RC":  # a rename's or a copy's second field is the path it came from
            k += 1
    return paths


def uncommitted_lines(cfg):
    """The line `flow state` prints after the Freeze paragraph's where the tree holds uncommitted paths, else none: how many, how many
    of them are records (a path under the records directory whose name is a record's), and, where the log's top entry holds a Freeze
    paragraph, that they came after that freeze.  A session that ends frozen leaves a clean tree, so the line at a session's start
    means an earlier session left work behind."""
    paths = uncommitted_paths(cfg)
    if not paths:
        return []
    research = cfg.research.resolve()
    records = [p for p in paths if cfg.id_re.match(Path(p).name) and (cfg.root / p).resolve().is_relative_to(research)]
    frozen = False
    if cfg.log and cfg.log.is_file():
        ls = cfg.log.read_text(encoding="utf-8").split("\n")
        entries = log_entries(ls)
        frozen = bool(entries) and freeze_day(ls, entries[0][0], entries[0][1]) is not None
    return [f"git: {len(paths)} uncommitted path(s), {len(records)} of them record(s)"
            + ("; the log's top entry is frozen, so they came after that freeze" if frozen else "") + " (`flow touched` lists the records)"]


def state_lines(cfg, skip=0, budget=14000, recs=None, today=None):
    """The inbox, the index's due list, open goals and directions (their top-level lines), ranked list and hands,
    the dates that have passed, and the log's top entry, every line carrying its FILE:LINE, under a byte budget; returns (lines, next_from).
    The project's parameters, one line and a blank one, open the bundle: a page that starts after them (`skip`) does not print them."""
    out = [parameters_line(parameters(cfg), getattr(cfg, "script_version", None))]
    if cfg.log and cfg.log.is_file():  # the day of the newest Freeze paragraph, the log's entries first and its archive files after them
        day = newest_freeze(log_texts(cfg))
        day = day[0] if day else None
        out.append(f"{rel(cfg, cfg.log)}: the newest Freeze paragraph is of {day}" if day else f"{rel(cfg, cfg.log)}: the log holds no Freeze paragraph")
    out += uncommitted_lines(cfg)
    out.append("")
    if cfg.inbox.is_file():
        ls = cfg.inbox.read_text(encoding="utf-8").rstrip("\n").split("\n")
        # an inbox holding only its heading (and the comment `flow init` writes under it) holds no item: one line says so
        if any(l.strip() and not l.startswith("# ") for l in re.sub(r"<!--.*?-->", "", "\n".join(ls), flags=re.S).split("\n")):
            out += [f"{rel(cfg, cfg.inbox)}:{i + 1}: {ls[i]}" for i in range(len(ls))] + [""]
        else:
            out += [f"{rel(cfg, cfg.inbox)}: the inbox is empty", ""]
    else:
        out += [f"{rel(cfg, cfg.inbox)}: missing — the person's inbox (`[paths] inbox`)", ""]
    if cfg.index.is_file():
        ls = cfg.index.read_text(encoding="utf-8").split("\n")
        computed = recs is not None and bool(today)  # the hands and the decks read the day: ages, standings
        for heading in ("Due", "Goals", "Directions", "Next (ranked)", "Hand"):
            if heading == "Hand" and computed:
                out += hand_lines(cfg, recs, today)
                continue
            sec = _section(ls, heading)
            if not sec:
                continue
            rows = range(*sec)
            if heading in ("Goals", "Directions"):  # the top-level lines only; the questions serving each are the ranked list's `serves`
                rows = [i for i in rows if i == sec[0] or ls[i].startswith("- ") or not ls[i].strip()]
            later = []
            if heading == "Due" and cfg.due_within is not None and today:  # the window: passed dates and those within it
                until = (dt.date.fromisoformat(today) + dt.timedelta(days=cfg.due_within)).isoformat()
                # the records say which tasks fall after it; the index's lines are what is printed, each by its id
                after = {r.id for r in (load_all(cfg) if recs is None else recs).values() if r.type == "task" and r["state"] == "open"
                         and r["due"] is not None and str(r["due"]) > until}
                row_id = lambda i: (re.match(r"^- `([^`]+)`", ls[i]) or [None, None])[1]
                later = [i for i in rows if row_id(i) in after]
                rows = [i for i in rows if i not in later]
            lines = [f"{rel(cfg, cfg.index)}:{i + 1}: {ls[i]}" for i in rows]
            if later:  # said before the section's closing blank line
                at = len(lines) - 1 if rows and not ls[rows[-1]].strip() else len(lines)
                lines.insert(at, f"{rel(cfg, cfg.index)}: {len(later)} more due after {until}, beyond [index] due_within = "
                                 f"{cfg.due_within} day(s); the index's `Due` lists them")
            out += lines
        if recs is not None and today:
            out += passed_dates(cfg, recs, today)
        out.append("")
    else:
        out += [f"{rel(cfg, cfg.index)}: missing — run `flow index`", ""]
    if cfg.log and cfg.log.is_file():
        ls = cfg.log.read_text(encoding="utf-8").split("\n")
        entries = log_entries(ls)
        if entries:
            out += [f"{rel(cfg, cfg.log)}:{i + 1}: {ls[i]}" for i in range(*entries[0][:2])]
        else:
            out.append(f"{rel(cfg, cfg.log)}: no `## ` entry")
    elif cfg.log:
        out.append(f"{rel(cfg, cfg.log)}: missing")
    while out and not out[-1]:
        out.pop()
    kept, size = [], 0
    for n, line in enumerate(out):
        if n < skip:
            continue
        size += len(line.encode("utf-8")) + 1
        if size > budget and kept:  # a line longer than the budget is printed alone, so --from moves on
            return kept, n
        kept.append(line)
    return kept, None


# --- the freeze: what a machine can see of a session's end --------------------------
#
# `flow state --check` decides what it can of a freeze and says what it could not: the
# conversation's inventory and the sweep by meaning stay the session's own.

def git(cfg, *args):
    """A git command's output at the project root; None where git is absent or the command fails."""
    exe = shutil.which("git")
    if not exe:
        return None
    try:
        r = subprocess.run([exe, *args], capture_output=True, text=True, errors="replace", cwd=cfg.root, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def hands(cfg, recs, today):
    """Each owner's hand as lines for the State paragraph: the cards held, each with its drawn date and its age in days."""
    out = []
    for o in cfg.owners:
        for r in held_by(recs, o):
            out.append(f"{o}: {r.id} — {r['title']} ({r.type}, drawn {r['drawn']}, {age_days(r['drawn'], today)})")
    return out


def freeze_base(cfg):
    """What the freeze's check reads the log by: (why not, the log's lines, its entries, the commit of the newest committed
    entry, that entry's date); `why` names what is missing where it cannot be read."""
    why = None if cfg.log and cfg.log.is_file() else ("none is bound (`[paths] log`)" if not cfg.log else f"{rel(cfg, cfg.log)} does not exist")
    ls = cfg.log.read_text(encoding="utf-8").split("\n") if why is None else []
    entries = log_entries(ls)
    if why is None and not entries:
        why = f"{rel(cfg, cfg.log)} has no `## ` entry"
    if why is None and git(cfg, "rev-parse", "--is-inside-work-tree") is None:
        why = f"git is absent, or {cfg.root} is not in a work tree"
    if why is None and not (git(cfg, "log", "-n", "1", "--format=%H", "--", rel(cfg, cfg.log)) or "").strip():
        why = f"{rel(cfg, cfg.log)} has never been committed"
    base, base_date = None, None
    for s, e, d in entries if why is None else []:
        base = (git(cfg, "log", "-n", "1", "--format=%H", "-S", ls[s], "--", rel(cfg, cfg.log)) or "").strip()
        if base:
            base_date = d
            break
    if why is None and not base:
        why = f"no entry of {rel(cfg, cfg.log)} is committed"
    return why, ls, entries, base, base_date


def changed_since(cfg, base):
    """The files changed since a commit, tracked or not, and the records among them by id, each with its path."""
    changed = set((git(cfg, "diff", "--name-only", "--relative", base) or "").split("\n")) \
        | set((git(cfg, "ls-files", "--others", "--exclude-standard") or "").split("\n"))
    changed.discard("")
    ids = {}
    for p in sorted(changed):
        m = cfg.id_re.match(Path(p).name)
        if m and (cfg.root / p).resolve().is_relative_to(cfg.research.resolve()):
            ids.setdefault(f"{m.group(1)}-{m.group(2)}", p)
    return changed, ids


def reranked_only(cfg, base, path):
    """Whether the record at `path`, a file at the commit, differs from it in its `rank` alone: the front matter's
    other fields and their order, and the body, are the same.  One `flow rank … --insert` renumbers every record below
    the one inserted, and a renumbering writes the `rank` field and no other (it does not refresh `checked`, which only
    a rank given to a record sets), so the session did not work on a record it only moved."""
    old = git(cfg, "show", f"{base}:./{path}")
    if old is None:
        return False
    try:
        was, now = parse_text(cfg.root / path, old.lstrip("﻿")), parse(cfg.root / path)
    except (Refused, OSError, ValueError):
        return False
    return was["rank"] != now["rank"] and list(was.fm) == list(now.fm) and was.body == now.body \
        and {k: v for k, v in was.fm.items() if k != "rank"} == {k: v for k, v in now.fm.items() if k != "rank"}


def names_id(text, id_):
    """Whether the log's text names a record: its id written out, or a range `PREFIX-NNNN…MMMM` (an en dash or three
    dots for the ellipsis, written with no spaces around it) of the same digit width with the id's number within it."""
    if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(id_), text):
        return True
    m = re.fullmatch(r"(.+)-(\d+)", id_)
    if not m:
        return False
    prefix, num = m.group(1), m.group(2)
    for a, b in re.findall(r"(?<![\w-])%s-(\d{%d})(?:…|–|\.\.\.)(\d{%d})(?![\w-])" % (re.escape(prefix), len(num), len(num)), text):
        if int(a) <= int(num) <= int(b):
            return True
    return False


def close_check(cfg, recs, today):
    """What a machine can see of a freeze, as (failures, what was checked, what could not be): the log's top entry
    dated today where the tree changed since the commit of the newest committed entry; every record changed since
    that commit named by a line the log gained since it (`log_gained`), the committed entry's own lines not counting: they
    describe a record as it stood then.  The hands are printed, never failed: each hand continues its own work."""
    fails, checked, undecided = [], [], []

    def fail(path, msg):
        fails.append({"code": "STATE", "id": None, "path": path, "msg": msg})

    why, ls, entries, base, base_date = freeze_base(cfg)
    if entries and entries[0][2] == today:  # the freeze's mark, which needs the log alone
        checked.append("the Freeze paragraph")
        if freeze_day(ls, entries[0][0], entries[0][1]) is None:
            fail(f"{rel(cfg, cfg.log)}:{entries[0][0] + 1}", f"the top entry is dated today ({today}) and holds no Freeze paragraph: add the line "
                 f"`**Freeze.** {today}.` as a paragraph of the entry, or write the entry with `flow log add FILE --freeze`")
    if why is not None:
        undecided.append(f"the log's date and the records it names: {why}")
        return fails, checked, undecided
    checked += ["the log's date", "the records the log names"]
    changed, ids = changed_since(cfg, base)
    top, _, top_date = entries[0]
    if top_date != today and changed:
        fail(f"{rel(cfg, cfg.log)}:{top + 1}", f"the top entry is dated {top_date or 'nothing'}, not today ({today}), and {len(changed)} "
             f"file(s) changed since {base[:12]}, the commit of the entry of {base_date}: today's entry is written (`flow log add FILE`)")
    text = log_gained(cfg, base)
    for i, p in sorted(ids.items()):
        if not names_id(text, i) and not reranked_only(cfg, base, p):
            fail(p, f"{i} changed since {base[:12]}, the commit of the log's entry of {base_date}, and no line the log gained since names it: "
                 "the entry that commit holds describes the record as it stood then (`flow touched --unnamed` lists them all)")
    return fails, checked, undecided


def log_gained(cfg, base):
    """The text of the lines the log holds now and did not hold at the commit `base`: the added lines of `git diff -U0 BASE -- LOG`
    (the diff's header left out), or the whole log where the commit holds no such file; "" where there is no log.  An entry added
    since the commit and a committed entry extended by hand both count, since both are added lines; the lines the commit holds
    do not, the entry it holds describing a record as it stood then."""
    if not (cfg.log and cfg.log.is_file()):
        return ""
    if git(cfg, "show", f"{base}:./{rel(cfg, cfg.log)}") is None:
        return cfg.log.read_text(encoding="utf-8")
    diff = git(cfg, "diff", "--no-color", "--no-ext-diff", "-U0", base, "--", rel(cfg, cfg.log)) or ""
    added, hunk = [], False
    for l in diff.split("\n"):
        if l.startswith("@@"):
            hunk = True
        elif hunk and l.startswith("+"):
            added.append(l[1:])
    return "\n".join(added)


def cmd_touched(cfg, recs, a, today):
    """The records changed since a commit, for the log's entry to name: by default since the commit of the log's
    newest committed entry, the base `flow state --check` reads, named by a line the log gained since that commit;
    `--since REV` since another commit, named by a line the log gained since REV;
    `--unnamed`, those no such line names.  A record whose only change is its rank (a renumbering moved it) is left
    out of the list and returned apart, as the third value: the log's entry need not name it."""
    if a.since:
        if git(cfg, "rev-parse", "--is-inside-work-tree") is None:
            raise NotRun(f"git is absent, or {cfg.root} is not in a work tree")
        base = (git(cfg, "rev-parse", "--verify", "--quiet", a.since + "^{commit}") or "").strip()
        if not base:
            raise Refused(f"--since {a.since}: no such commit")
        base_date = None
    else:
        why, ls, entries, base, base_date = freeze_base(cfg)
        if why is not None:
            raise NotRun(f"the base is the commit of the log's newest committed entry, and {why}; `--since REV` names another")
    _, ids = changed_since(cfg, base)
    text = log_gained(cfg, base)
    out, moved = [], []
    for i, p in sorted(ids.items(), key=lambda x: (x[0].rsplit("-", 1)[0], x[0])):
        if reranked_only(cfg, base, p):
            moved.append(i)
            continue
        if a.unnamed and names_id(text, i):
            continue
        r = recs.get(i)
        out.append({"id": i, "path": p, "type": r.type if r else None, "state": stat(r) if r else "gone",
                    "title": r["title"] if r else None, "named": names_id(text, i)})
    said = f"since {base[:12]}" + (f", the commit of the log's entry of {base_date}" if base_date else "")
    return out, said, moved


# --- the reports of `whatsnext` and `freeze`: the frame a session pastes ---------------
#
# `flow report whatsnext` and `flow report freeze` print what the script can compute exactly (the tables, the statuses,
# the rank changes, the due dates, the cards passed over, the inbox) and leave a marked place, a line or a part of one
# opening with REPORT_MARK, for each part that is the agent's.  They write nothing; the agent replaces each mark with
# its words and pastes the result.  A status is computed from the records now against the records at a base revision.

REPORT_MARK = "AGENT:"
REPORT_TOP = 5  # the cards `Next by rank` lists where --top is not given


UNMARKED_BASE_NOTE = "The base is the log's newest committed entry until a Freeze paragraph is committed, which the next freeze writes."


def freeze_compare(cfg):
    """(why not, base commit, how the report says it): the previous freeze, the commit in which the newest committed Freeze
    paragraph first appeared; else, a log with none marked yet, the commit of the log's newest committed entry."""
    marked = marked_base(cfg) if git(cfg, "rev-parse", "--is-inside-work-tree") is not None else None
    if marked:
        return None, marked[0], f"the freeze of {marked[1]}"
    why, _, _, base, base_date = freeze_base(cfg)
    return (why, None, None) if why is not None else (None, base, f"the commit of the log's entry of {base_date}, no freeze being marked yet")


def report_base(cfg, since, freeze):
    """(base commit, None), or (None, why no comparison was made): the commit --since names (an unknown one is refused);
    else, for the freeze, the previous freeze (see `freeze_compare`), and HEAD for whatsnext."""
    if git(cfg, "rev-parse", "--is-inside-work-tree") is None:
        return None, f"git is absent, or {cfg.root} is not in a work tree"
    if since:
        base = (git(cfg, "rev-parse", "--verify", "--quiet", since + "^{commit}") or "").strip()
        if not base:
            raise Refused(f"--since {since}: no such commit")
        return base, None
    if freeze:
        why, base, _ = freeze_compare(cfg)
        return (base, None) if why is None else (None, f"the base is the commit of the log's newest committed entry, and {why}")
    base = (git(cfg, "rev-parse", "--verify", "--quiet", "HEAD^{commit}") or "").strip()
    return (base, None) if base else (None, "the repository has no commit yet, so HEAD names none")


def records_at(cfg, base):
    """Every record as the commit `base` held it, {id: Record}: each file listed by the commit and read from it."""
    exe = shutil.which("git")
    listing = git(cfg, "ls-tree", "-r", "-z", base, "--", rel(cfg, cfg.research)) or ""
    shas = []
    for entry in listing.split("\0"):
        meta, _, path = entry.partition("\t")
        parts = meta.split()
        if len(parts) == 3 and parts[1] == "blob" and cfg.id_re.match(Path(path).name):
            shas.append((parts[2], path))
    out = {}
    if not (exe and shas):
        return out
    try:
        raw = subprocess.run([exe, "cat-file", "--batch"], input="".join(f"{s}\n" for s, _ in shas).encode(), capture_output=True,
                             cwd=cfg.root, timeout=120).stdout
    except (OSError, subprocess.TimeoutExpired):
        return out
    pos = 0
    for _, path in shas:
        end = raw.find(b"\n", pos)
        if end < 0:
            break
        head = raw[pos:end].split()
        if len(head) != 3:
            break
        size = int(head[2])
        body = raw[end + 1:end + 1 + size]
        pos = end + 1 + size + 1
        try:
            r = parse_text(cfg.root / path, body.decode("utf-8", errors="replace").lstrip("﻿"))
        except Refused:
            continue
        if r.id:
            out[r.id] = r
    return out


def report_cell(text):
    """Text as a table cell: a pipe escaped, a line break a space."""
    return str(text).replace("|", "\\|").replace("\n", " ")


def report_table(head, rows):
    return ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"] + \
           ["| " + " | ".join(report_cell(c) for c in row) + " |" for row in rows]


def tick(id_):
    return f"`{id_}`"


def clause_of(r, was):
    """The first sentence of the newest dated note of r's body that its body at the base lacked and that belongs to the transition
    which produced the state now (the words `returned:`, `passed from X to Y:`, `resolution:` and `note:` after the date left off):
    a closed card's closing, a returned or passed card's return or pass, and, where the card is held, not a reopening's;
    None where there is none.  A card with two transitions since the base reads the last one's: a question reopened and then
    removed reads the removal's reason, the reopening's note being the earlier transition's."""
    old = set(dated_notes(was.body)) if was is not None else set()
    fresh = [n for n in dated_notes(r.body) if n not in old]
    said = lambda n: re.sub(r"^\d{4}-\d{2}-\d{2} — ", "", n)
    closed_now = (r.type in CARDS and r["state"] != "open") or (r.type == "finding" and r["state"] == "removed")
    if closed_now:  # the closing's own note (a resolution); a reopening's, a return's or a pass's was an earlier transition's
        fresh = [n for n in fresh if said(n).startswith("resolution:")]
    elif is_held(r):  # drawn: the draw writes no note, and the notes of a reopening, a return, a pass, an unparking belong to transitions before it
        fresh = [n for n in fresh if not said(n).startswith(("reopened:", "returned:", "passed from ", "unparked:", "unblocked"))]
    else:  # a card parked or blocked now: the park's or the block's reason, written in no note, is the last transition's
        for field in ("parked", "blocked_by"):
            v = r[field] if r.type in ("question", "task") else None
            if isinstance(v, dict) and v.get("reason") and v != (was[field] if was is not None else None):
                return first_sentence(str(v["reason"])).rstrip(".") or None
        if was is not None and is_held(was):  # returned or passed
            own = [n for n in fresh if said(n).startswith(("returned:", "passed from "))]
            fresh = own or fresh
    if not fresh:  # a transition that writes no note: its reason, or what it closed by, or the draw
        if closed_now:  # `abort`, `remove`, `wrong` and `impossible` write the reason, no note
            closed = r["closed"]
            if isinstance(closed, dict) and closed.get("reason") and (was is None or closed != was["closed"]):
                return first_sentence(str(closed["reason"])).rstrip(".") or None
        for field in ("parked", "blocked_by"):
            v = r[field] if r.type in ("question", "task") else None
            if isinstance(v, dict) and v.get("reason") and v != (was[field] if was is not None else None):
                return first_sentence(str(v["reason"])).rstrip(".") or None
        by = r["answered_by"] if r.type == "question" and r["state"] in ("answered", "impossible") else None
        into = r["consumed_by"] if r.type == "idea" and r["state"] == "consumed" else None
        if by or into:
            return (f"answered by {tick(by)}" if r["state"] == "answered" else f"shown impossible by {tick(by)}") if by else f"consumed into {', '.join(tick(i) for i in into)}"
        return "drawn into the hand" if is_held(r) and not (was is not None and is_held(was) and was["drawn"] == r["drawn"]) else None
    text = re.sub(r"^\d{4}-\d{2}-\d{2} — (?:returned: |passed from \S+ to \S+: |resolution:\s*|note:\s*)?", "", fresh[-1])
    return first_sentence(text).rstrip(".") or None


def standing_text(cfg, recs, r, today, deck=False):
    """An open card's standing as the report prints it: `ready`, or `parked` and `blocked on X, Y` (a record backticked),
    with `in OWNER's deck` after it where the card is in another owner's deck than the agent's (`deck`: the owner's own deck's list, which says it once)."""
    parts = (["parked"] if r["parked"] is not None else [])
    holds = blocked_now(cfg, recs, r, today)
    if holds:
        parts.append("blocked on " + ", ".join(tick(o) if blocker_kind(cfg, recs, o) == "record" else o for o in holds))
    if r["owner"] not in (None, "agent") and not deck:
        parts.append(f"in {r['owner']}'s deck")
    return ", ".join(parts) or "ready"


def status_word(cfg, recs, r, today, was=None):
    """One record's word at a time: the state of a closed card or of a finding, a goal or a direction (`done`, `answered`,
    `consumed`, `removed`, `aborted`, `wrong`, `impossible`, `standing`, `open`, `reached`); `held` for a card in a hand;
    for an open card in a deck its standing, `parked` and `blocked`, else `ready`; where `was` (the same card at the base)
    was in a hand, `returned` or, in another owner's deck, `passed`, with the standing's `parked` and `blocked` after it."""
    if r.type not in CARDS or r["state"] != "open":
        return str(r["state"])
    if is_held(r):
        return "held"
    words = card_standing(cfg, recs, r, today)
    if was is not None and is_held(was):
        words = ["passed" if was["owner"] != r["owner"] else "returned"] + [w for w in words if w != "ready"]
    return ", ".join(words)


def changed_since_base(now, was):
    """Whether a record differs from itself at the base in anything but its rank, a renumbering's only write."""
    if was is None:
        return True
    if now.body != was.body:
        return True
    return {k: v for k, v in now.fm.items() if k != "rank"} != {k: v for k, v in was.fm.items() if k != "rank"} \
        or list(now.fm) != list(was.fm)


def hand_status(r, was, today, compared):
    """A held card's status: `drawn now` where it was not in the same hand at the base (a card newly minted says `new,`
    first), else `held since DATE (N days)`; with the rank after it, or `unranked`."""
    rank = f"rank {r['rank']}" if isinstance(r["rank"], int) else "unranked"
    since = f"held since {r['drawn']} ({age_days(r['drawn'], today)})"
    if not compared:
        return f"{since}, {rank}"
    if was is None:
        word = "new, drawn now"
    elif is_held(was) and was["owner"] == r["owner"] and was["drawn"] == r["drawn"]:
        word = since
    else:
        word = "drawn now"
    return f"{word}, {rank}"


def inbox_items(cfg):
    """The lines of the inbox that hold an item: not blank, not a heading, not inside a comment; None where there is no file."""
    if not cfg.inbox.is_file():
        return None
    text = re.sub(r"<!--.*?-->", "", cfg.inbox.read_text(encoding="utf-8"), flags=re.S)
    return [l for l in text.split("\n") if l.strip() and not l.startswith("#")]


def report_inbox_line(cfg):
    items = inbox_items(cfg)
    return (f"{rel(cfg, cfg.inbox)} is missing" if items is None else "empty" if not items else count_of(len(items), "item"))


def report_log(cfg, base):
    """The log's top entry as (date, headline, added since the base or None where not compared); None where no log is bound or it holds no entry."""
    if not (cfg.log and cfg.log.is_file()):
        return None
    ls = cfg.log.read_text(encoding="utf-8").split("\n")
    entries = log_entries(ls)
    if not entries:
        return None
    s, _, d = entries[0]
    added = None if base is None else ls[s] not in set((git(cfg, "show", f"{base}:./{rel(cfg, cfg.log)}") or "").split("\n"))
    return d, ls[s][3:].strip(), added


def files_outside(cfg, base):
    """The files changed since the commit `base` that are no record, no index, no log and no file of the log's archive, as
    [{path, added, removed}] sorted by path, `added` and `removed` None for a binary file: the tracked ones from
    `git diff --numstat`, the untracked ones with their count of lines as added."""
    skip = [cfg.research.resolve()] + [p.resolve() for p in (cfg.index, cfg.log, cfg.log_archive) if p]
    rows = {}
    parts = (git(cfg, "diff", "--numstat", "-z", "--no-renames", "--relative", base) or "").split("\0")
    for f in parts:
        n = f.split("\t", 2)
        if len(n) == 3:
            rows[n[2]] = (None, None) if n[0] == "-" else (int(n[0]), int(n[1]))
    for f in (git(cfg, "ls-files", "--others", "--exclude-standard", "-z") or "").split("\0"):
        if f and f not in rows:
            try:
                data = (cfg.root / f).read_bytes()
            except OSError:
                continue
            rows[f] = (None, None) if b"\0" in data[:8000] else (data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0), 0)
    out = []
    for f, (added, removed) in sorted(rows.items()):
        at = (cfg.root / f).resolve()
        if any(at == q or q in at.parents for q in skip):
            continue
        out.append({"path": f, "added": added, "removed": removed})
    return out


FILES_LISTED = 20  # the files `flow report freeze` lists outside the records, then a count


def files_lines(files, base):
    """The section `## Files changed outside the records` as lines, or "Not compared." where `files` is None."""
    L = ["## Files changed outside the records", ""]
    if files is None:
        return L + ["Not compared.", ""]
    if not files:
        return L + [f"No file outside the records changed since `{base[:7]}`.", ""]
    L += [f"- `{x['path']}` (binary)" if x["added"] is None else f"- `{x['path']}` (+{x['added']} −{x['removed']})" for x in files[:FILES_LISTED]]
    if len(files) > FILES_LISTED:
        L += [f"- and {len(files) - FILES_LISTED} more"]
    return L + [""]


def uncommitted_entries(cfg, base):
    """The log's entries whose heading the log at the commit `base` does not hold, as [{date, headline}], newest first: an
    earlier session's entry no commit has, whose changes the report's statuses carry."""
    if not (cfg.log and cfg.log.is_file()):
        return []
    ls = cfg.log.read_text(encoding="utf-8").split("\n")
    held = set((git(cfg, "show", f"{base}:./{rel(cfg, cfg.log)}") or "").split("\n"))
    return [{"date": d, "headline": re.sub(r"^##\s+(?:\d{4}-\d{2}-\d{2}\s+)?[—-]?\s*", "", ls[s]).strip()}
            for s, _, d in log_entries(ls) if ls[s] not in held]


def report_data(cfg, recs, a, today, freeze):
    base, why = report_base(cfg, a.since, freeze)
    was = records_at(cfg, base) if base else {}
    return {"report": "freeze" if freeze else "whatsnext", "today": today, "base": base, "compared": base is not None,
            "not_compared": None if base else why, "mark": REPORT_MARK}, base, was


def left_the_hand(cfg, recs, was, today):
    """The cards a hand held at the base that it does not hold now: where each went, and why, the first sentence of the note
    the transition wrote (None where there is none)."""
    rows = []
    for i, w in sorted(was.items()):
        if not is_held(w):
            continue
        r = recs.get(i)
        if r is not None and is_held(r) and r["owner"] == w["owner"]:
            continue
        if r is None:
            went = "removed from the tree"
        elif r["state"] != "open":
            went = str(r["state"])
        elif is_held(r):
            went = f"drawn into {r['owner']}'s hand"
        else:
            went = status_word(cfg, recs, r, today, w)
            if went.startswith("passed"):
                went = f"passed to {r['owner'] or 'the common deck'}" + went[len("passed"):]
        rows.append({"id": i, "title": (r or w)["title"], "went": went, "why": clause_of(r, w) if r is not None else None})
    return rows


def report_whatsnext(cfg, recs, a, today):
    if a.top < 1:
        raise Refused(f"--top {a.top}: the number of cards `Next by rank` lists, 1 or more")
    data, base, was = report_data(cfg, recs, a, today, False)
    compared = data["compared"]
    owners = sorted(cfg.owners, key=lambda o: o != "agent")  # the agent's hand first
    hands_ = []
    for o in owners:
        held = sorted(held_by(recs, o), key=lambda r: card_order(r, "drawn"))
        lim = int(cfg.hand.get(o, 0) or 0)
        hands_.append({"owner": o, "label": "Agent's" if o == "agent" else "Owner's" if o == "owner" else f"{o}'s", "held": len(held),
                       "limit": lim or None, "cards": [{"id": r.id, "title": r["title"], "status": hand_status(r, was.get(r.id), today, compared),
                                                       "rank": r["rank"]} for r in held]})
    data["hands"] = hands_
    left = left_the_hand(cfg, recs, was, today) if compared else []
    data["left_the_hand"] = left
    decks = []
    for o in [x for x in owners if x != "agent"]:
        rows = []
        for r in sorted(in_deck(recs, o), key=lambda r: card_order(r, "created")):
            w = was.get(r.id)
            word = None if not compared else "new" if w is None else "passed now" if w["owner"] != r["owner"] or is_held(w) else None
            st = standing_text(cfg, recs, r, today, True)
            rows.append({"id": r.id, "title": r["title"], "status": ", ".join(x for x in (word, st) if x)})
        decks.append({"owner": o, "cards": rows})
    data["decks"] = decks
    ranked = sorted((r for r in recs.values() if r.type in CARDS and r["state"] == "open" and isinstance(r["rank"], int) and not is_held(r)),
                    key=lambda r: (r["rank"], r.id))

    def change(r):
        b = was[r.id]["rank"] if compared and r.id in was else None
        return "not compared" if not compared else "new" if not isinstance(b, int) else "unchanged" if b == r["rank"] \
            else f"up from {b}" if r["rank"] < b else f"down from {b}"
    nxt = [{"rank": r["rank"], "id": r.id, "title": r["title"], "standing": standing_text(cfg, recs, r, today), "change": change(r)}
           for r in ranked]
    data["next"], data["next_rest"] = nxt[:a.top], Counter(x["change"].split(" from")[0] for x in nxt[a.top:])
    data["next_rest_count"] = len(nxt) - len(data["next"])
    passed = [{"id": r.id, "why": ", ".join(x for x in (["parked"] if r["parked"] is not None else [])
                                            + ([f"blocked on {', '.join(tick(o) if blocker_kind(cfg, recs, o) == 'record' else o for o in blocked_now(cfg, recs, r, today))}"]
                                               if blocked_now(cfg, recs, r, today) else []))}
              for r in ranked if r["parked"] is not None or blocked_now(cfg, recs, r, today)]
    until = (dt.date.fromisoformat(today) + dt.timedelta(days=cfg.due_within)).isoformat() if cfg.due_within is not None else None
    due = []
    for r in sorted((r for r in recs.values() if r.type == "task" and r["state"] == "open" and r["due"] is not None), key=lambda r: (str(r["due"]), r.id)):
        if until is None or str(r["due"]) <= until:
            days = (dt.date.fromisoformat(str(r["due"])) - dt.date.fromisoformat(today)).days
            due.append({"id": r.id, "title": r["title"], "due": str(r["due"]), "days": days,
                        "when": "due today" if days == 0 else f"passed {-days} day{'' if days == -1 else 's'} ago" if days < 0 else f"in {days} day{'' if days == 1 else 's'}"})
    data["watching"] = {"passed_over": passed, "due": due}
    items = inbox_items(cfg)
    data["housekeeping"] = {"inbox": None if items is None else len(items), "log": None, "inbox_line": report_inbox_line(cfg)}
    top = report_log(cfg, base)
    if top:
        data["housekeeping"]["log"] = {"date": top[0], "headline": top[1], "added": top[2]}
    data["agent"] = ["lead", "plan", "deck_status", "needs_you", "found_not_fixed", "decided_alone", "checks"]

    L = []
    if not compared:
        L += [f"Not compared: {data['not_compared']}; no `drawn now`, `new` or change of rank is computed, and `Left the hand` is not printed.", ""]
    L += [f"{REPORT_MARK} the lead line: what was done, and whether anything is committed", ""]
    data["base_note"], data["uncommitted_entries"] = None, []
    if compared:  # what the report compared with, and where an earlier session's work stands in the tree and in no commit
        if a.since:
            L += [f"Compared with `{base[:7]}` (`--since {a.since}`)."]
        else:
            day = (git(cfg, "log", "-n", "1", "--format=%cs", base) or "").strip()
            L += [f"Compared with `{base[:7]}`, `HEAD`" + (f", the commit of {day}" if day else "") + "."]
        gained = uncommitted_entries(cfg, base)
        data["uncommitted_entries"] = gained
        if len(gained) > 1 or gained and gained[0]["date"] != today:
            days = ", ".join(sorted({x["date"] or "no date" for x in gained}))
            data["base_note"] = f"The log holds {len(gained)} entr{'y' if len(gained) == 1 else 'ies'} no commit has, of {days}: " \
                                "the statuses below include what their sessions changed."
            L += [data["base_note"]]
        L += [""]
    for h in hands_:
        L += [f"**{h['label']} hand: {h['held']} of {h['limit']}**" if h["limit"] else f"**{h['label']} hand: {h['held']} held**", ""]
        if h["cards"]:
            L += report_table(["Card", "Title", "Status"], [[tick(c["id"]), c["title"], c["status"]] for c in h["cards"]]) + [""]
        if h["owner"] == "agent":
            if left:
                L += ["Left the hand since the base:", ""] + report_table(["Card", "Title", "Went", "Why"], [
                    [tick(x["id"]), x["title"], x["went"], x["why"] or f"{REPORT_MARK} why"] for x in left]) + [""]
            L += [f"{REPORT_MARK} the plan, one line, or delete this line where there is none", ""]
        else:
            deck = next(d for d in decks if d["owner"] == h["owner"])
            if deck["cards"]:
                L += [f"{h['label']} deck:", ""] + report_table(["Card", "Title", "Status"], [[tick(c["id"]), c["title"], c["status"]] for c in deck["cards"]]) + \
                     ["", f"{REPORT_MARK} complete each status above with what was proposed for the hand and what the person answered", ""]
            else:
                L += [f"{h['label']} deck: empty", ""]
    L += ["**Next by rank**", ""]
    if data["next"]:
        L += report_table(["Rank", "Card", "Title", "Standing", "Change"], [[x["rank"], tick(x["id"]), x["title"], x["standing"], x["change"]] for x in data["next"]]) + [""]
        rest = data["next_rest_count"]
        L += [(f"{count_of(rest, 'more ranked card')}" + (f" ({', '.join(f'{n} {w}' for w, n in sorted(data['next_rest'].items()))})" if compared else "") + ".")
              if rest else "No more ranked cards.", ""]
    else:
        L += ["No ranked card stands outside a hand.", ""]
    L += [f"**Needs you:** {REPORT_MARK} what needs the person, or nothing", "", "**Watching**", ""]
    L += ["- Passed over at the refill: " + ("; ".join(f"{tick(x['id'])}, {x['why']}" for x in passed) if passed else "none")]
    L += [f"- Due: {tick(x['id'])} {x['title']}, {x['due']} ({x['when']})" for x in due] or ["- Due: none"]
    L += [f"- {REPORT_MARK} what was found and not fixed, or nothing", f"- {REPORT_MARK} what the agent decided alone, or nothing", "",
          "**Housekeeping**", "", f"- Inbox: {data['housekeeping']['inbox_line']}"]
    lg = data["housekeeping"]["log"]
    L += [("- Log entry: " + ("not compared" if lg["added"] is None else "added" if lg["added"] else "not added since the base")
           + f" (top entry: {lg['headline']})") if lg else "- Log entry: none"]
    L += [f"- Checks: {REPORT_MARK} each by exit code", "", "Work the hand."]
    return data, L


# The most findings that stood at the base and changed which the freeze's report lists a row each; more are one row a kind of change.
FINDINGS_ROWS = 10
# The kinds of change of a finding the freeze's report groups by, in its order.
FINDING_CHANGES = ("evidence added or swapped", "evidence retired", "exception set", "exception removed", "crosscheck written", "crosscheck cleared",
                   "title or summary changed", "value changed", "removed", "other")


def finding_changes(was, now):
    """The kinds of FINDING_CHANGES a finding's fields at the base (`was`) and now (`now`, None where its file is gone) show, each
    that applies; `other` where it differs and none of the rest names it."""
    if now is None:
        return ["removed"]
    got = []
    held_was, held_now = set(was["evidence"] or []), set(now["evidence"] or [])
    if held_now - held_was:
        got.append("evidence added or swapped")
    elif held_was - held_now:
        got.append("evidence retired")
    for field, word in (("exception", "exception"), ("crosscheck", "crosscheck")):
        if was[field] is None and now[field] is not None:
            got.append(f"{word} {'set' if field == 'exception' else 'written'}")
        elif was[field] is not None and now[field] is None:
            got.append(f"{word} {'removed' if field == 'exception' else 'cleared'}")
    if was["title"] != now["title"] or was["summary"] != now["summary"]:
        got.append("title or summary changed")
    if was["value"] != now["value"]:
        got.append("value changed")
    if now["state"] == "removed":
        got.append("removed")
    got.sort(key=FINDING_CHANGES.index)
    return got or ["other"]


def report_freeze(cfg, recs, a, today):
    data, base, was = report_data(cfg, recs, a, today, True)
    compared = data["compared"]
    rows = []
    if compared:
        for i in sorted(set(recs) | set(was)):
            r, w = recs.get(i), was.get(i)
            if r is not None and not changed_since_base(r, w):
                continue
            if r is None:
                rows.append({"id": i, "title": w["title"], "type": w.type, "group": 4, "was": status_word(cfg, was, w, today), "now": "gone", "change": f"{status_word(cfg, was, w, today)} → gone", "clause": None})
                continue
            new = w is None
            now_w = status_word(cfg, recs, r, today, w)
            was_w = None if new else status_word(cfg, was, w, today)
            closed = r.type in CARDS and r["state"] != "open"
            group = 3 if new else 0 if closed and (w["state"] == "open" or w.type not in CARDS) else 1 if is_held(r) else 2 if w is not None and is_held(w) else 4
            if new:
                change = "new" + (", " + now_w if closed or r.type not in CARDS and r["state"] not in ("standing", "open") else
                                  (", rank " + str(r["rank"]) if isinstance(r["rank"], int) else ", unranked") if r.type in CARDS else "")
            else:
                change = f"{was_w} → {now_w}"
            clause = "minted" if new else clause_of(r, w)
            if not new and w.type == "finding" and w["state"] == "standing":  # an addition writes no note: the report names the items no new note names
                old_notes = set(dated_notes(w.body))
                gained = [n for n in dated_notes(r.body) if n not in old_notes]
                added = [x for x in dict.fromkeys(r["evidence"] or []) if x not in set(w["evidence"] or []) and not any(f"`{x}`" in n for n in gained)]
                if added:
                    said = "evidence " + ", ".join(tick(x) for x in added) + " added"
                    clause = f"{clause}; {said}" if clause else said
            rows.append({"id": i, "title": r["title"], "type": r.type, "group": group, "was": was_w, "now": now_w, "change": change,
                         "clause": clause})
    else:
        for o in table_owners(cfg):
            for r in sorted(held_by(recs, o), key=lambda r: card_order(r, "drawn")):
                rows.append({"id": r.id, "title": r["title"], "type": r.type, "group": 1, "was": None, "now": "held", "change": "→ held", "clause": None})
    rows.sort(key=lambda x: (x["group"], x["id"]))
    data["cards"] = rows
    # where no Freeze paragraph is committed yet, the base is the log's newest committed entry: said once, after the `Compared with` line
    data["base_note"] = (UNMARKED_BASE_NOTE if compared and not a.since and base == freeze_compare(cfg)[1] and marked_base(cfg) is None else None)
    stood = [i for i in sorted(was) if was[i].type == "finding" and was[i]["state"] == "standing" and (i not in recs or changed_since_base(recs[i], was[i]))]
    kinds = {k: [] for k in FINDING_CHANGES}
    for i in stood:
        for k in finding_changes(was[i], recs.get(i)):
            kinds[k].append(i)
    data["finding_groups"] = [{"kind": k, "count": len(ids), "ids": ids} for k, ids in kinds.items() if ids]
    grouped = len(stood) > FINDINGS_ROWS and not a.all
    shown = [x for x in rows if not (grouped and x["id"] in set(stood))]
    data["groups"] = ["closed", "held", "returned", "new", "other"]
    data["checklist"] = list(SESSION_STEPS)
    items = inbox_items(cfg)
    data["inbox"] = {"items": None if items is None else len(items), "line": report_inbox_line(cfg)}
    data["files"] = files_outside(cfg, base) if compared else []
    data["agent"] = ["lead", "clauses_without_a_note", "needs_you", "also_done", "checklist_answers", "next_session"]
    L = [f"{REPORT_MARK} the lead line: frozen, the commit, pushed or not, the tree", ""]
    L += ["## Cards since the last freeze", ""]
    if compared:  # the base said, so that a run after the freeze's commit, which compares with that commit, is not read as a freeze with no change
        fc = freeze_compare(cfg)
        said = fc[2] if base == fc[1] else None
        L += [f"Compared with `{base[:7]}`" + (f", {said}" if said else f" (`--since {a.since}`)" if a.since else "") + "."]
        if data["base_note"]:
            L += [data["base_note"]]
        L += [""]
    if not compared:
        L += [f"Not compared: {data['not_compared']}; the cards held now are listed, and no change is computed.", ""]
    if rows:
        cells = [[tick(x["id"]), x["title"], x["change"], x["clause"] or f"{REPORT_MARK} what happened"] for x in shown]
        if grouped:  # one row a kind of change in place of the rows of the findings that stood at the base
            cells += [[count_of(g["count"], "finding"), g["kind"], "→ removed" if g["kind"] == "removed" else "standing → standing", ""] for g in data["finding_groups"]]
        L += report_table(["Card", "Title", "Was → now", "What happened"], cells) + [""]
        if grouped:
            L += [f"The findings that stood at the base and changed, {len(stood)} of them, are one row a kind of change, a finding under each kind that applies; "
                  "`flow report freeze --all` lists each.", ""]
    else:
        L += [f"No card changed since `{base[:7]}`." if compared else "No card is held.", ""]
    L += files_lines(data["files"] if compared else None, base or "")
    L += ["## Needs you", "", f"{REPORT_MARK} what needs the person, one item a line, or nothing", "", "## Also done", "",
          f"{REPORT_MARK} what is no card, one item a line: what the sweep corrected, a memory note, an archive, a message sent, or nothing", "",
          "## Checklist", ""]
    L += [f"- {s}: {REPORT_MARK} the answer" for s in SESSION_STEPS]
    L += ["", f"{REPORT_MARK} the clean items may share one line", "", "## Next session starts with", "",
          f"{REPORT_MARK} one line, the inbox's directive or the State paragraph's next action (the inbox: {data['inbox']['line']})"]
    return data, L


def cmd_report(cfg, recs, a, today):
    """The frame of one of the two reports, as (data for --json, lines for the text); it writes nothing."""
    return (report_freeze if a.which == "freeze" else report_whatsnext)(cfg, recs, a, today)


# --- the log: an entry written at its top, the old ones archived by month ------------
#
# Dated entries, newest first, each a `## YYYY-MM-DD — headline` opening with a `**State.**`
# paragraph.  `flow log add` writes one at the top, reflowed and linted as a record is;
# `flow log archive` moves the old ones verbatim into one file per month beside the log.

# What a freeze holds that no machine sees: `flow state --check` prints them as the checklist the freeze's report answers.
SESSION_STEPS = (
    "the conversation's inventory, item by item: what it held, and the record, document or log entry each went to",
    "the sweep by meaning over the documents the session's records touch: every site a change reaches says the same",
    "the agent's memory checked: a note the session made stale is corrected or removed",
    "the gates by exit code: `flow check` and the project's hooks (`prek run --all-files` or `pre-commit run --all-files`)",
)
LOG_ENTRY = re.compile(r"^## (\d{4}-\d{2}-\d{2}) — \S")
STATE_LABEL = re.compile(r"^\*\*State(?: \([^()\n]*\))?\.\*\*")  # **State.**, or **State (…).** with a parenthesis of the project's
LOG_POINTER = re.compile(r"^Entries dated before (\d{4}-\d{2}-\d{2}) are archived ")
LINK_DEF = re.compile(r"^ {0,3}\[([^\]]+)\]:\s*\S")


def front_end(lines):
    """The index of the first line after a leading front matter block; 0 where there is none."""
    if lines and lines[0] == FENCE:
        end = next((i for i in range(1, len(lines)) if lines[i] == FENCE), None)
        return end + 1 if end is not None else 0
    return 0


def log_entries(lines):
    """(start, end, date) of every `## ` entry of a log's lines, after a front matter block and outside code fences;
    the date None where the heading opens with none.  The last entry ends before a block of link reference
    definitions closing the file, which is the file's rather than the entry's."""
    heads, fence, fenced = [], None, set()
    for i in range(front_end(lines), len(lines)):
        was, fence = fence, fence_after(fence, lines[i])
        if was or fence:
            fenced.add(i)
        elif lines[i].startswith("## "):
            m = re.match(r"^## (\d{4}-\d{2}-\d{2})\b", lines[i])
            heads.append((i, m.group(1) if m else None))
    end = len(lines)
    if heads:
        j = end
        while j > heads[-1][0] + 1 and j - 1 not in fenced and (not lines[j - 1].strip() or LINK_DEF.match(lines[j - 1])):
            j -= 1
        end = next((k for k in range(j, end) if LINK_DEF.match(lines[k])), end)  # the blank lines before it the entry's
    return [(i, heads[k + 1][0] if k + 1 < len(heads) else end, d) for k, (i, d) in enumerate(heads)]


def is_date(s):
    try:
        return bool(ISO.match(s)) and bool(dt.date.fromisoformat(s))
    except ValueError:
        return False


# The freeze's mark: a paragraph of a log entry opening `**Freeze.**` and the day, `**Freeze.** 2026-03-02.`, or the label alone on a
# line and the day opening the next, which a project's own reflow module may write; what else it holds is the agent's.
# `flow log add FILE --freeze` writes it, `flow state --check` asks for it in today's entry, and `flow report freeze` compares with
# the commit in which the newest committed one first appeared; `freeze_day` is the one reader of it.
FREEZE_MARK = re.compile(r"^\*\*Freeze\.\*\* (\d{4}-\d{2}-\d{2})\b")
FREEZE_LABEL = re.compile(r"^\*\*Freeze\.\*\*[ \t]*$")  # the label alone on its line, as a project's own reflow module may leave it
FREEZE_DAY = re.compile(r"^(\d{4}-\d{2}-\d{2})\b")  # the line after it, opening with the day


def freeze_day(lines, start, end):
    """The day of the Freeze paragraph of the entry `lines[start:end]`, outside code fences; None where it holds none."""
    fence = None
    for i in range(start + 1, end):
        was, fence = fence, fence_after(fence, lines[i])
        m = None if was or fence else FREEZE_MARK.match(lines[i])
        if m is None and not (was or fence) and FREEZE_LABEL.match(lines[i]) and i + 1 < end:  # the day on the line after the label
            m = FREEZE_DAY.match(lines[i + 1])
        if m and is_date(m.group(1)) and not lines[i - 1].strip():
            return m.group(1)
    return None


def newest_freeze(texts):
    """(day, the entry's heading line) of the newest Freeze paragraph of the texts, read in order, each text's entries from the top down;
    None where none holds one."""
    for text in texts:
        ls = text.split("\n")
        for s, e, _ in log_entries(ls):
            day = freeze_day(ls, s, e)
            if day:
                return day, ls[s]
    return None


def log_texts(cfg, at=None):
    """The log's text, then the monthly archive files' texts, the newest month first, as the tree holds them."""
    if not cfg.log:
        return []
    found = sorted(cfg.log_archive.glob("*.md"), reverse=True) if cfg.log_archive and cfg.log_archive.is_dir() else []
    return [p.read_text(encoding="utf-8") for p in [cfg.log] + found if p.is_file()]


def holds_mark(cfg, at, log_path, heading, day):
    """Whether, at the commit `at`, the entry opening `heading` holds the Freeze paragraph of `day`, in the log (at the path it had then)
    or in the archive file of the entry's month."""
    month = re.match(r"^## (\d{4}-\d{2})", heading)
    names = [log_path] + ([f"{rel(cfg, cfg.log_archive)}/{month.group(1)}.md"] if cfg.log_archive and month else [])
    for n in names:
        text = git(cfg, "show", f"{at}:./{n}")
        ls = text.split("\n") if text else []
        if any(ls[s] == heading and freeze_day(ls, s, e) == day for s, e, _ in log_entries(ls)):
            return True
    return False


def marked_base(cfg):
    """(commit, day) of the previous freeze: the commit in which the newest committed Freeze paragraph first appeared.  The newest is
    the first one of HEAD's log and archive files, never one of the tree; its entry (by its heading) is followed back through the commits
    that touched the log, a rename of the log followed, to the oldest at which the entry holds it, so that the same paragraph in two
    entries, an entry moved to an archive file and a log that was renamed leave the base where the paragraph first appeared.
    None where no commit holds one."""
    head = (git(cfg, "rev-parse", "--verify", "--quiet", "HEAD^{commit}") or "").strip()
    texts = [t for t in [git(cfg, "show", f"HEAD:./{rel(cfg, cfg.log)}")] if t is not None] if head and cfg.log else []
    if head and cfg.log and cfg.log_archive:
        names = [n for n in (git(cfg, "ls-tree", "-r", "--name-only", "HEAD", "--", rel(cfg, cfg.log_archive)) or "").split("\n") if n.endswith(".md")]
        texts += [t for t in (git(cfg, "show", f"HEAD:./{n}") for n in sorted(names, reverse=True)) if t is not None]
    found = newest_freeze(texts)
    if found is None:
        return None
    (day, heading), base = found, None
    out = git(cfg, "log", "--follow", "--name-only", "--relative", "--format=%x00%H", "--", rel(cfg, cfg.log)) or ""
    for chunk in out.split("\x00")[1:]:  # newest first, each commit with the log's name at it
        sha, _, names = chunk.partition("\n")
        path = names.strip().split("\n")[0]
        if not path or not holds_mark(cfg, sha.strip(), path, heading, day):
            break
        base = sha.strip()
    return (base or head, day)


def bound_log(cfg):
    if not cfg.log:
        raise Refused("no log is bound: `[paths] log` in flow.toml names it")
    if not cfg.log.is_file():
        raise Refused(f"the log {rel(cfg, cfg.log)} does not exist")
    return cfg.log


def entry_lines(lines, start, end):
    """An entry's lines, verbatim but for the blank lines after it."""
    out = lines[start:end]
    while out and not out[-1].strip():
        out.pop()
    return out


def link_label(text):
    """A link label as CommonMark matches one: case and runs of white space aside."""
    return " ".join(text.split()).casefold()


def link_uses(lines):
    """The labels `lines` use as link references, `[text][label]`, `[label][]` or `[label]`, outside code fences
    and code spans; a definition line and an inline link's text are none."""
    out, fence = set(), None
    for line in lines:
        was, fence = fence, fence_after(fence, line)
        if not was and not fence and not LINK_DEF.match(line):
            out.update(link_label(x) for x in re.findall(r"\[([^\[\]]+)\](?!\()", re.sub(r"`[^`]*`", "", line)))
    return out


def cmd_log_add(cfg, a, today):
    """The entry FILE holds, reflowed, at the top of the log: refused when it does not open with its dated
    heading and its State paragraph, or is older than the top entry.  Returns (files written, what was done)."""
    log = bound_log(cfg)
    lines = read_body(a.file).strip("\n").split("\n")
    m = LOG_ENTRY.match(lines[0])
    if not m or not is_date(m.group(1)):
        raise Refused(f"{a.file}: an entry opens with its heading, `## YYYY-MM-DD — headline`, not {lines[0]!r}")
    if m.group(1) > today:
        raise Refused(f"{a.file}: the entry is dated {m.group(1)}, after today ({today})")
    if not STATE_LABEL.match("\n".join(lines[1:]).strip()):
        raise Refused(f"{a.file}: an entry's first paragraph is its State paragraph, the one a cold session trusts, "
                      "labelled `**State.**` or `**State (…).**`")
    if len(log_entries(lines)) > 1:
        raise Refused(f"{a.file} holds more than one entry; the log takes one at a time")
    if a.freeze and freeze_day(lines, 0, log_entries(lines)[0][1]) is None:  # the mark closes the entry, above any link definitions
        end = log_entries(lines)[0][1]
        lines = entry_lines(lines, 0, end) + ["", f"**Freeze.** {today}."] + ([""] + lines[end:] if lines[end:] else [])
    insert_entry(cfg, log, lines, m.group(1))
    return [log], f"added {lines[0][3:]} at the top of {rel(cfg, log)}"


def insert_entry(cfg, log, lines, day):
    """The entry `lines` (its heading dated `day`) reflowed and written at the top of the log, below the title."""
    ls = log.read_text(encoding="utf-8").split("\n")
    entries = log_entries(ls)
    if entries and entries[0][2] and day < entries[0][2]:
        raise Refused(f"the log runs newest first, and its top entry is dated {entries[0][2]}, after {day}")
    at = entries[0][0] if entries else len(ls)
    parts = ("\n".join(ls[:at]).rstrip("\n"), cfg.reflow("\n".join(lines)).rstrip("\n"), "\n".join(ls[at:]).rstrip("\n"))
    write_linted(cfg, {log: "\n\n".join(x for x in parts if x) + "\n"})


def id_runs(ids):
    """Ids as the log names them: a run of three or more consecutive numbers of one prefix and one digit width as
    `PREFIX-NNNN…MMMM`, which `names_id` reads as every id within it, and the other ids one by one."""
    groups, loose, out = defaultdict(set), [], []
    for i in ids:
        m = re.fullmatch(r"(.+)-(\d+)", i)
        if m:
            groups[(m.group(1), len(m.group(2)))].add(int(m.group(2)))
        else:
            loose.append(i)
    for (prefix, width), nums in sorted(groups.items()):
        runs = []
        for n in sorted(nums):
            if runs and n == runs[-1][-1] + 1:
                runs[-1].append(n)
            else:
                runs.append([n])
        for run in runs:
            out += [f"{prefix}-{run[0]:0{width}d}…{run[-1]:0{width}d}"] if len(run) >= 3 else [f"{prefix}-{n:0{width}d}" for n in run]
    return out + sorted(loose)


def top_state(log):
    """The State paragraph of the log's top entry, its lines verbatim, or None where the log has no entry or the entry
    opens with none."""
    ls = log.read_text(encoding="utf-8").split("\n")
    entries = log_entries(ls)
    if not entries:
        return None
    body = entry_lines(ls, entries[0][0] + 1, entries[0][1])
    while body and not body[0].strip():
        body.pop(0)
    para = []
    for l in body:
        if not l.strip():
            break
        para.append(l)
    return para if para and STATE_LABEL.match(para[0]) else None


# The doctor's own sentence where the log held no State paragraph; a State that ends with it is the doctor's, not carried forward.
NO_STATE_SENTENCE = "The log held no State paragraph to carry forward."


def doctor_entry(fixed, changed, written, today, state=None, toml=False):
    """The log entry `flow doctor --fix` adds where it wrote an edit: the previous entry's State paragraph carried forward
    unchanged (the one a cold session trusts, which a mechanical edit does not move), a line of its own saying what it fixed,
    then each class with the records it was written on, named in the form `flow state --check` and `flow touched --unnamed`
    read, the ids in ranges where they run.  A `state` that ends with the doctor's own sentence for a log with no State is read
    as none, so the entry says it again and does not carry it forward."""
    edits = f"{sum(fixed.values())} mechanical edit{'' if sum(fixed.values()) == 1 else 's'} in {len(changed)} record{'' if len(changed) == 1 else 's'}"
    rows = [f"- `{cls}`, {DOCTOR_CLASSES[cls]}: {', '.join(id_runs(written[cls]))}" for cls in sorted(fixed)]
    own = f"`flow doctor --fix` wrote {edits}" + (" and `[evidence] offered` in flow.toml" if toml else "") + " and nothing else."
    if state and " ".join(l.strip() for l in state).endswith(NO_STATE_SENTENCE):
        state = None
    head = (state + ["", own + " The State paragraph above is the previous entry's, carried forward unchanged."] if state
            else [f"**State.** {own} {NO_STATE_SENTENCE}"])
    return [f"## {today} — flow doctor --fix wrote {edits}", ""] + head + ["", "The edits by class, each with the records it was written on:", ""] + rows


def cmd_log_archive(cfg, a, today):
    """Every entry dated before --before moved verbatim, newest first, into one file per month in the log's
    archive directory, and a pointer to it under the log's title; the top entry always stays.  A link definition
    closing the log goes to every file whose text uses its label, and stays in the log where the log's own text
    uses it too or no file does."""
    log = bound_log(cfg)
    if not is_date(a.before):
        raise Refused(f"--before {a.before!r} is not a date")
    ls = log.read_text(encoding="utf-8").split("\n")
    entries = log_entries(ls)
    undated = [s for s, _, d in entries if d is None]
    if undated:
        raise Refused(f"{rel(cfg, log)}:{undated[0] + 1}: {ls[undated[0]]!r} opens with no date, and the archive files an entry by its date")
    old = [e for e in entries if e[2] < a.before]
    if not old:
        raise Refused(f"no entry of {rel(cfg, log)} is dated before {a.before}")
    if entries[0][2] < a.before:
        raise Refused(f"the top entry is dated {entries[0][2]}, before {a.before}: it stays, the one a cold session trusts")
    fm = front_end(ls)  # a `# comment` of the front matter is no title
    title = next((l[2:].strip() for l in ls[fm:entries[0][0]] if l.startswith("# ")), "Log")
    months = defaultdict(list)
    for s, e, d in old:
        months[d[:7]].append((d, entry_lines(ls, s, e)))
    drop = {i for s, e, _ in old for i in range(s, e)}
    foot = entries[-1][1]  # the link definitions closing the log start here, where it has any
    defs = {i: link_label(LINK_DEF.match(ls[i]).group(1)) for i in range(foot, len(ls)) if LINK_DEF.match(ls[i])}
    texts, used = {}, link_uses(l for i, l in enumerate(ls[:foot]) if i not in drop)
    gone = set()
    for month, moved in sorted(months.items()):
        path = cfg.log_archive / f"{month}.md"
        had = path.read_text(encoding="utf-8").split("\n") if path.is_file() else None
        held = log_entries(had) if had else []
        head = entry_lines(had, 0, held[0][0] if held else len(had)) if had else [f"# {title} — {month}"]
        tail = entry_lines(had, held[-1][1], len(had)) if held else []  # the link definitions closing it, kept
        merged = sorted(moved + [(d or "", entry_lines(had, s, e)) for s, e, d in held], key=lambda x: x[0], reverse=True)
        blocks = ["\n".join(head)] + ["\n".join(b) for _, b in merged]
        uses = link_uses("\n".join(blocks).split("\n"))
        own = {link_label(m.group(1)) for l in had or [] for m in [LINK_DEF.match(l)] if m}
        tail += [ls[i] for i, lab in defs.items() if lab in uses and lab not in own]
        gone.update(i for i, lab in defs.items() if lab in uses and lab not in used)
        texts[path] = "\n\n".join(blocks + (["\n".join(tail)] if tail else [])) + "\n"
    rest = [l for i, l in enumerate(ls[:foot]) if i not in drop]
    left = [l for i, l in enumerate(ls) if i >= foot and i not in gone]
    rest += [l for k, l in enumerate(left) if l.strip() or k and left[k - 1].strip()]  # no blank line doubled
    above = range(fm, log_entries(rest)[0][0])  # the pointer stands above the entries, never inside one
    since = max([a.before] + [m.group(1) for i in above for m in [LOG_POINTER.match(rest[i])] if m])
    link = Path(os.path.relpath(cfg.log_archive, log.parent)).as_posix()
    pointer = f"Entries dated before {since} are archived verbatim, newest first, one file per month in [{link}/]({link}/)."
    at = next((i for i in above if LOG_POINTER.match(rest[i])), None)
    if at is not None:
        rest[at] = pointer
    else:
        h = next((i for i in above if rest[i].startswith("# ")), None)
        at = h + 1 if h is not None else fm  # under the title, else under the front matter
        rest[at:at] = ([""] if at else []) + [pointer] + ([] if at < len(rest) and not rest[at].strip() else [""])
    texts[log] = "\n".join(rest).rstrip("\n") + "\n"
    write_linted(cfg, texts)
    return list(texts), (f"moved {len(old)} entr{'y' if len(old) == 1 else 'ies'} dated before {a.before} into "
                         f"{', '.join(rel(cfg, p) for p in texts if p != log)}; a pointer under the title of {rel(cfg, log)}")


# --- the reflow of the project's other prose ----------------------------------------

def reflow_changes(cfg, text):
    """[(line number, line, the lines it would become)] for every line of `text` the reflow changes; a leading front matter
    block is not prose."""
    lines = text.split("\n")
    skip = 0
    if lines[0] == FENCE:
        end = next((i for i in range(1, len(lines)) if lines[i] == FENCE), None)
        skip = end + 1 if end is not None else 0
    body = lines[skip:]
    new = cfg.reflow("\n".join(body)).split("\n")
    out = {}
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, body, new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        for i in range(i1, min(max(i2, i1 + 1), len(body))):
            # one line replaced by its parts reads straight off the diff; of several, each is reflowed alone
            becomes = new[j1:j2] if i2 - i1 == 1 else cfg.reflow(body[i]).split("\n")
            out[skip + i + 1] = (body[i], becomes if becomes != [body[i]] else new[j1:j2])
    return [(n, line, becomes) for n, (line, becomes) in sorted(out.items())]


def reflow_misses(cfg, text):
    """(line number, line) of every line of `text` the reflow changes."""
    return [(n, line) for n, line, _ in reflow_changes(cfg, text)]


def reflow_problems(cfg, text, where):
    """The REFLOW problems of `text`: each line the reflow changes, at `where(n)`, with the lines it would become."""
    return [{"code": "REFLOW", "id": None, "path": where(n), "msg": line, "becomes": becomes} for n, line, becomes in reflow_changes(cfg, text)]


def is_index(cfg, path):
    """Whether `path` is the generated index, the file `flow.toml` binds as the index."""
    try:
        return path.resolve() == cfg.index.resolve()
    except OSError:
        return False


def without_index(cfg, paths, named):
    """`paths` without the generated index, which is no prose under the one-sentence rule: a table, one row to a line.
    Returns (the paths kept, the line saying the index was left out, or "").  The index named alone, `named` being the
    paths as the person gave them, is refused with that reason."""
    kept = [p for p in paths if not is_index(cfg, p)]
    if len(kept) == len(paths):
        return paths, ""
    why = f"{rel(cfg, cfg.index)} is the generated index, not prose under the one-sentence rule"
    if not any(not is_index(cfg, Path(n)) for n in named):
        raise NotRun(f"{why}: `flow index` writes it")
    return kept, f"left out: {why}"


def reflow_write(cfg, targets):
    """`--write TARGET…`: each target, a file's path or a record's id, has its body (the text after a leading front matter
    block, which is left as it is) rewritten one sentence per line by the reflow `--check` runs, and then markdownlint runs as
    on any write: a file that fails is put back as it was and is refused, the other targets of the run staying rewritten.
    The generated index is left out of the targets.
    Returns (the paths written, the paths already as the reflow leaves them, the problems of the refused, the line saying
    the index was left out, or "")."""
    recs = None
    paths = []
    for t in targets:  # every target is found before any is written
        path = Path(t)
        if not path.is_file():
            recs = load_all(cfg, []) if recs is None else recs
            if t not in recs:
                raise NotRun(f"{t}: no such file, and no record of that id")
            path = recs[t].path
        paths.append(path)
    paths, left = without_index(cfg, paths, targets)
    written, same, problems = [], [], []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as e:
            raise Refused(f"{path}: not UTF-8 ({e.reason} at byte {e.start})")
        head = ""
        if text.startswith(FENCE + "\n"):
            end = text.find("\n" + FENCE + "\n", len(FENCE))
            if end != -1:
                head, text = text[:end + len(FENCE) + 2], text[end + len(FENCE) + 2:]
        body = cfg.reflow(text)
        if body == text:
            same.append(rel(cfg, path))
            continue
        try:
            write_linted(cfg, {path: head + body})
        except Refused as e:
            problems.append({"code": "MARKDOWNLINT", "id": None, "path": rel(cfg, path), "msg": str(e)})
            continue
        written.append(rel(cfg, path))
    return written, same, problems, left


def cmd_reflow(cfg, a):
    """`--check PATH…`: the lines of each file (a directory's Markdown files) the reflow changes.  `--as DEST
    DRAFT`: the draft's lines the reflow changes, and the markdownlint violations the draft adds appended to
    DEST, under the configuration a record's write runs with; nothing is written.  Returns (problems, coverage)."""
    problems = []
    if a.check:
        files = []
        for p in map(Path, a.check):
            if not p.exists():
                raise NotRun(f"{p}: no such file or directory")
            files += sorted(p.rglob("*.md")) if p.is_dir() else [p]
        files, left = without_index(cfg, files, a.check)
        for f in files:
            try:
                text = f.read_text(encoding="utf-8")
            except UnicodeDecodeError as e:
                raise Refused(f"{f}: not UTF-8 ({e.reason} at byte {e.start})")
            problems += reflow_problems(cfg, text, lambda n, f=f: f"{rel(cfg, f)}:{n}")
        return problems, f"{len(files)} file(s) read; reflow via {cfg.reflow_source}" + (f"; {left}" if left else "")
    dest, draft = map(Path, a.as_)
    if not draft.exists() or draft.is_dir():  # a pipe is no regular file, and read_body reads it
        raise NotRun(f"{draft}: no such file")
    recs = load_all(cfg, []) if not dest.is_file() else {}
    if a.as_[0] in recs:  # a record named by its id: its file, whatever its name
        dest = recs[a.as_[0]].path
    inside = True
    try:
        dest.resolve().relative_to(cfg.root.resolve())
    except ValueError:
        inside = False
    if not inside:
        raise NotRun(f"{a.as_[0]} is outside the project ({cfg.root}): the draft is checked as appended to a file or a record of the project")
    m = cfg.id_re.match(dest.name) if not dest.is_file() else None
    if m:
        twin = recs.get(f"{m.group(1)}-{m.group(2)}")
        if twin is not None:
            raise Refused(f"{dest} does not exist; {twin.id} is {rel(cfg, twin.path)}: name the record by its id, `--as {twin.id}`")
    text = read_body(draft).strip("\n")
    problems += reflow_problems(cfg, text, lambda n: f"{draft}:{n}")
    # a record not minted yet: its body will stand under front matter whose `title:` is the document's title, as for any record;
    # a DEST that is no file and names no record: the draft is no record's body either, so MD041 (first line a heading) is off for it
    had = (dest.read_text(encoding="utf-8").rstrip("\n") if dest.is_file() else f"{FENCE}\ntitle: the record's\n{FENCE}" if m
           else "<!-- markdownlint-disable MD041 -->")
    try:
        fd, name = tempfile.mkstemp(prefix=f".{dest.stem}.", suffix=".flow-draft.md", dir=dest.parent if dest.parent.is_dir() else cfg.root)
    except OSError as e:
        raise NotRun(f"{a.as_[0]}: a temporary file cannot be made beside it ({e.strerror or e}); name a file in a directory of the project that can be written")
    os.close(fd)
    tmp = Path(name)
    try:
        tmp.write_text(had + "\n" if had else "", encoding="utf-8")
        before = mdlint(cfg, tmp)
        tmp.write_text(had + "\n\n" + text + "\n" if had else text + "\n", encoding="utf-8")
        after = mdlint(cfg, tmp)
    finally:
        tmp.unlink(missing_ok=True)
    if after is None:
        return problems, f"reflow via {cfg.reflow_source}; markdownlint ABSENT, so the draft is not linted"
    # DEST's own lines keep their numbers with the draft appended, so a violation reported in both runs, at its
    # line and with its words, is DEST's and not the draft's
    had_already = set(before[1].splitlines())
    off = len(had.split("\n")) + 1 if had else 0  # the draft's first line is the file's line off + 1
    for ln in after[1].splitlines():
        m = re.search(r":(\d+)(?::\d+)?\s+(?:[a-z]+\s+)?(MD\d{3})", ln)  # `file:line[:column] [severity] MDnnn/name …`
        if m and ln not in had_already:
            n = int(m.group(1))
            where = f"{draft}:{n - off}" if n > off else f"{dest}:{n}"
            problems.append({"code": "MARKDOWNLINT", "id": None, "path": where, "msg": ln[m.start(2):]})
    return problems, f"reflow via {cfg.reflow_source}; markdownlint as at {dest}, the draft appended to it"


# --- the dashboard's page manifest ------------------------------------------------
#
# A dashboard host asks `flow --json pages` for this and renders every page from the
# command each route names, with `--json`; it reads no record file itself.

# The faces the flow's kinds are laid on, named from the dashboard's palette (protocol.md lists the names).
PAGE_FACES = {"idea": {"word": "Idea", "sign": "bulb", "colour": "violet"},
              "question": {"word": "Question", "sign": "query", "colour": "blue"},
              "task": {"word": "Task", "sign": "check", "colour": "teal"},
              "finding": {"word": "Finding", "sign": "gem", "colour": "brick"},
              "goal": {"word": "Goal", "sign": "flag", "colour": "ink"},
              "direction": {"word": "Direction", "sign": "compass", "colour": "bronze"}}


def pages_manifest(cfg):
    ids = r"\b(?:%s)-\d+\b" % "|".join(re.escape(cfg.prefix[t]) for t in cfg.kinds)
    nav = [{"label": "Table", "path": "/flow"}]
    for t in cfg.kinds:
        if t == "direction":  # the owner's open list, below
            continue
        live_state = {"idea": "open", "question": "open", "task": "open", "goal": "open"}.get(t)
        nav.append({"label": t.capitalize() + "s", "path": "/flow/findings" if t == "finding"  # the findings in the order calculated
                    else f"/flow/list?type={t}" + (f"&state={live_state}" if live_state else "")})
    nav.append({"label": "Directions", "path": "/flow/directions"})
    nav.append({"label": "Index", "path": "/flow/index"})
    nav.append({"label": "Artifacts", "path": "/flow/artifacts"})
    nav.append({"label": "Tags", "path": "/flow/tags"})
    nav.append({"label": "Check", "path": "/flow/check"})
    columns = ["id", "type", "state", "standing"] + (["forms"] if cfg.has("finding") else []) + ["owner", "rank", "title"]
    selects = {"type": list(cfg.kinds), "value": [*cfg.values, "none"], "deck": [*table_owners(cfg), COMMON], "pile": ["discard", "graveyard"]}
    params = [{"name": n, "choices": selects[n]} if n in selects else n
              for n in ["type", "state", "tag", "owner", "value", "deck", "pile", "grep"] + (["form"] if cfg.has("finding") else []) + ["refers"]]
    flags = ["ranked", "ready", "held", "parked", "blocked", "deep"]
    link = {"column": "id", "path": "/flow/r/{id}"}
    card = {"id": "id", "title": "title", "summary": "summary", "tags": "tags", "rank": "rank", "label": "type",
            "faces": {t: t for t in cfg.kinds}, "standing": ["standing", "state"], "place": "place", "lines": "lines", "link": "/flow/r/{id}",
            "meters": [{"label": "value", "field": "value", "scale": list(cfg.values), "kinds": [*CARDS, "finding"], "frame": True},
                       {"label": "effort", "field": "size", "scale": list(cfg.sizes), "kinds": ["question", "task"]}]}
    return {
        "component": "flow", "protocol": 1, "title": "Records", "workspace": "Research", "mount": "/flow", "home": "/flow", "nav": nav,
        "faces": {t: PAGE_FACES[t] for t in cfg.kinds if t in PAGE_FACES}, "card": card,
        "links": [{"pattern": ids, "path": "/flow/r/{0}"}],
        "routes": [
            {"path": "/flow", "view": "table", "run": ["table"], "field": "zones", "params": ["top"], "list": "/flow/list", "title": "Table"},
            {"path": "/flow/index", "view": "markdown", "run": ["index", "--print"], "field": "text", "title": "Index"},
            {"path": "/flow/list", "view": "list", "run": ["find"], "params": params, "flags": flags,
             "columns": columns, "link": link, "title": "Records"},
            *([{"path": "/flow/findings", "view": "list", "run": ["find", "--type", "finding", "--by-value"],
                "params": [p for p in params if p != "type" and not (isinstance(p, dict) and p["name"] == "type")], "flags": flags,
                "columns": columns, "link": link, "title": "Findings"}] if cfg.has("finding") else []),
            {"path": "/flow/r/{id}", "view": "record", "run": ["show", "{id}"], "title": "{id}",
             "fields": "records.0", "body": "body", "hide": ["id", "place", "lines"],
             "sections": [{"field": "links", "title": "Links", "as": "refs"},
                          {"field": "backlinks", "title": "Back-references", "as": "refs"}]},
            {"path": "/flow/directions", "view": "list", "run": ["find", "--type", "direction", "--state", "open"],
             "columns": ["id", "state", "title"], "link": link, "title": "Directions"},
            {"path": "/flow/artifacts", "view": "lines", "run": ["artifacts"], "field": "lines", "title": "Artifacts"},
            {"path": "/flow/tags", "view": "lines", "run": ["tags"], "field": "lines", "title": "Tags"},
            {"path": "/flow/state", "view": "lines", "run": ["state"], "field": "lines", "title": "State"},
            {"path": "/flow/check", "view": "check", "run": ["check"], "title": "Check"},
        ],
    }


# --- the doctor: the records and bindings an older model wrote ----------------------
#
# The doctor names what an older model wrote and what it reads now, in two classes: the mechanical
# ones, whose line states the exact edit and which `--fix` applies in place (a field the record lacks,
# a word renamed, a kind to a tag, an evidence prefix read off its shape, a move out of a shard), and
# the judgment ones, which the agent settles by hand from the lines (a task in answered_by, a decision
# task, the directions file's bullets, a third hand, the bindings).  No migration logic for what needs
# judgment; after a fix, `flow index` is written and `flow check` says what is left.

def _item(path, was, now, cls=None, fix=None, rec=None, remark=None):
    """`remark`: words the doctor always prints beside the item, a remark and no thing for the hand."""
    return {"path": path, "was": was, "now": now, "cls": cls, "fix": fix, "rec": rec, "remark": remark}


# the mechanical classes, each the phrase its summary line carries
DOCTOR_CLASSES = {
    "title": "a record's `summary`, the title of the model before this one, renamed `title`, and `summary: null` added (the explanation, written by hand)",
    "field": "a field of this model the record lacks, written null or []",
    "derived-from": "`derived_from` renamed `references`",
    "parent": "a question's `parent` deleted, its question named in `references`",
    "requires": "a task's `requires` deleted, its findings named in `references`",
    "depends-on": "a finding's `depends_on` deleted, its findings named in `references`",
    "blocked": "`blocked` renamed `blocked_by`",
    "body": "a field whose words are the body's now (`criterion`, `dod`, `horizon`, `why_now`, `first_move`, `kill`) deleted, "
            "its words appended to the body as a dated line",
    "kind": "a `kind` made a tag (a task's, a question's `conjecture`) and deleted",
    "rider": "a task's `rider` deleted, the tag `rider` added where it was true",
    "serves-list": "a question's `serves` as one value made a list",
    "direction-serves": "a question's `direction` deleted, the direction named in `serves`",
    "finding-state": "a finding given `state: standing`",
    "abandoned": "`abandoned` renamed `closed`",
    "state-abandoned": "the state `abandoned` read as `aborted` (a task that was drawn) or `removed`",
    "state-decomposed": "the state `decomposed` read as `open`",
    "question": "a task's or a finding's `question` deleted, the question named in `references` where it was not",
    "status": "a finding's `status` deleted, the tag `refuted` added where it was that",
    "paper": "a finding's `paper` deleted",
    "evidence": "an evidence item given its form as a prefix, read off its shape",
    "shard": "a finding moved out of its shard into findings/",
    "answered-by": "`answered_by` as a list of one or none made one value",
    "consumed-by": "`consumed_by` as one id made a list",
    "consumed-null": "an idea's `consumed_by: null` written as `[]`, the empty list",
    "consumed-mirror": "an idea's `consumed_by` given the records that name it in `references`, as the fix leaves them, the missing ones appended",
    "blocked-on": "a block's `on` as one value made a list",
    "direction": "a question's `direction` by name deleted, the direction record's id named in `serves`",
    "ready-hand": "an owner or a drawn date on a ready task cleared",
    "task-state": "a task's state `ready` or `active` read as `open`: its standing is calculated now",
    "started": "a `started` written from `drawn`: an active task's and a drawn idea's, which stay held, and a closed task's, whose `drawn` is cleared",
    "closed-owner": "an owner on a closed record cleared",
    "archive": "a closed task moved into the archive",
    "done-day": "a done task given `closed: {date: DAY}`, the day of its first `resolution:` note",
    "inbox": "the inbox created, a `# Inbox` title and nothing else",
}


def doctor(cfg, today):
    """Every record and binding in an older model's words, each as an item: its path, what is written, what it
    reads now, and for a mechanical class the function that writes the edit."""
    out = []
    raw, task, fnd, ev = cfg.raw, cfg.raw.get("task", {}), cfg.raw.get("finding", {}), cfg.raw.get("evidence", {})
    for k in ("decision_kinds", "decision_owners"):
        if k in task:
            out.append(_item("flow.toml", f"[task] {k}", "goes: a decision is no card and no owner's work; delete the line"))
    if "question_optional_kinds" in task:
        out.append(_item("flow.toml", "[task] question_optional_kinds", "goes: any task may stand alone; delete the line"))
    for k in ("kinds", "default_kind"):
        if k in task:
            out.append(_item("flow.toml", f"[task] {k}", "goes: a task's kind is a tag now, written with --tag; delete the line, and the section once "
                             "empty, with the comments init wrote beside it"))
    if fnd:
        out.append(_item("flow.toml", "[finding]", "goes: a finding's status is read from the forms of its evidence, which [evidence] forms lists; "
                         "delete the section, with the comments init wrote beside it"))
    for k, now in (("manifest", "the declaration manifests are `formal.toml`'s alone ([manifest] files), and the flow asks `formal resolve` for formal evidence"),
                   ("manifest_roots", "a declaration's path is read under the package directories `formal.toml`'s [packages] binds"),
                   ("manifest_extension", "a declaration's path carries `.lean`, which the formal plugin owns")):
        if k in ev:
            out.append(_item("flow.toml", f"[evidence] {k}", f"goes: {now}; delete the line"))
    if "forms" not in ev:
        out.append(_item("flow.toml", "no [evidence] forms", f"forms = [{', '.join(json.dumps(f) for f in SHIPPED_FORMS)}]: "
                         "the forms the project accepts, of the five the kit ships and its own"))
    if cfg.kit_release is None:  # never mechanical: the machine does not know which release the project stood at
        now = cfg.script_version or "the release installed"
        out.append(_item("flow.toml", "no [kit] release", f"add `[kit] release = \"{cfg.script_version or 'vX.Y.Z'}\"` once the setup's steps up to "
                         f"{now} are taken: the release the setup last brought the project to; the setup's verify step "
                         "(`/research:research-init`) writes it"))
    if len(cfg.hand) > 2:
        out.append(_item("flow.toml", f"[hand] names {len(cfg.hand)} owners ({', '.join(cfg.hand)})",
                         "two hands, the agent's and the person's: a prover's task stays active in the agent's hand, the handoff's log entry "
                         "saying where it went, so its owner goes and its limit folds into the agent's (4 by default)"))
    legacy = list(fnd.get("statuses", ()))
    refuted = str(fnd.get("refuted", legacy[3] if len(legacy) > 3 else "refuted"))
    if "directions" in raw.get("paths", {}) or cfg.directions_file.is_file():
        dfile = cfg.directions_file.is_file()
        dpath = rel(cfg, cfg.directions_file)
        bullets = []
        if dfile:
            ls = cfg.directions_file.read_text(encoding="utf-8").split("\n")
            bullets = re.findall(r"^- \*\*(.+?)\*\*", re.sub(r"<!--.*?-->", "", "\n".join(ls), flags=re.S), re.M)
        out.append(_item(dpath if dfile else "flow.toml", "the directions file" if dfile else "[paths] directions",
                         ("directions are records now: `flow direction NAME --body FILE` for each bullet, its words in FILE; a question's "
                          "`direction` becomes the record's id in `serves` (--fix writes it once the record exists); then delete the file and the binding")
                         if bullets else "directions are records now, and the file holds none to carry: delete the file and the binding"))
        if dfile:
            sec = _section(ls, "Inbox")
            if sec:
                out.append(_item(f"{dpath}:{sec[0] + 1}", "an `## Inbox` section",
                                 f"the inbox is a file of its own: move its items to {rel(cfg, cfg.inbox)} and delete the section"))
            for name in bullets:
                out.append(_item(dpath, f"- **{name}**", f"`flow direction {json.dumps(name)} --body FILE`, the bullet's words in FILE"))
    if not cfg.inbox.is_file():
        def mk_inbox(cfg=cfg):
            cfg.inbox.parent.mkdir(parents=True, exist_ok=True)
            cfg.inbox.write_text("# Inbox\n", encoding="utf-8")
        out.append(_item(rel(cfg, cfg.inbox), "absent", "the person's inbox: create it, a `# Inbox` title and nothing else", "inbox", mk_inbox))
    recs = load_all(cfg, broken := [])
    for b in broken:
        out.append(_item(b["path"], "a record that does not read", b["msg"]))
    by_name = defaultdict(list)  # an open direction's name to its ids: one, or several where the hand must pick
    for d in recs.values():
        if d.type == "direction" and d["state"] == "open":
            by_name[str(d["title"] if "title" in d.fm else d["summary"])].append(d.id)  # a record of the older model is named by its summary

    def setter(fm, **kv):
        return lambda: fm.update(kv)

    def renamer(fm, old, new):
        def go():
            v = fm.pop(old)
            if isinstance(v, list) and isinstance(fm.get(new), list):  # a list another fix wrote first: the renamed entries lead
                v = v + [x for x in fm[new] if x not in v]
            fm[new] = v
        return go

    def deleter(fm, k):
        return lambda: fm.pop(k, None)

    def add_refs(fm, k, vals):
        """The field k dropped and its values added to `references` where they are not there yet."""
        def go():
            fm.pop(k, None)
            refs = list(fm.get("references") or [])
            fm["references"] = refs + [x for x in dict.fromkeys(vals) if x not in refs and x not in (fm.get("derived_from") or [])]
        return go

    def to_body(r, k, label, words):
        """The field k dropped and its words, where it has some, appended to the body under the date."""
        def go():
            r.fm.pop(k, None)
            if words:
                append_note(r, today, f"{label} (moved from the field): {words}")
        return go

    def to_serves(fm, v):
        """A question's direction dropped and added to `serves`, a list, where it is not there yet."""
        def go():
            fm.pop("direction", None)
            held = fm.get("serves")
            held = list(held) if isinstance(held, list) else [held] if held else []
            fm["serves"] = held + ([v] if v and v not in held else [])
        return go

    def tag_with(fm, k, tag):
        """The field k dropped and `tag` added to the tags where it is not there yet; no tag where `tag` is None."""
        def go():
            fm.pop(k, None)
            if tag is not None and str(tag) not in [str(x) for x in fm.get("tags") or []]:
                fm["tags"] = list(fm.get("tags") or []) + [str(tag)]
        return go

    def question_named(r):
        """Whether a task's or a finding's `question` is named in references once folded in: not where the finding or task answers it."""
        q = r["question"]
        by = recs[q]["answered_by"] if q in recs else None
        return bool(q) and not (q in recs and r.id in (by if isinstance(by, list) else [by]))

    def folded_refs(r):
        """What r's references hold once this run's fixes have folded the older fields into them."""
        as_list = lambda v: [str(x) for x in v] if isinstance(v, list) else [str(v)] if v else []
        out = as_list(r.fm.get("references")) + as_list(r.fm.get("derived_from"))
        for k in ("parent", "requires", "depends_on"):
            if k in r.fm and k in DROPPED_FIELDS.get(r.type, ()):
                out += as_list(r.fm[k])
        if "question" in r.fm and "question" in DROPPED_FIELDS.get(r.type, ()) and question_named(r):
            out.append(str(r["question"]))
        return set(out)

    named_after = defaultdict(set)  # an id to the records naming it in references as the fixes leave them: an idea's consumed_by
    for r in recs.values():
        if r.type in SCHEMA:
            for x in folded_refs(r):
                named_after[x].add(r.id)

    docs = {}  # the documents read while anchors are resolved

    for r in sorted(recs.values(), key=lambda r: r.id or ""):
        t, path, fm = r.type, rel(cfg, r.path), r.fm
        if t not in SCHEMA:
            continue
        st = r["state"]
        writes = set()  # the fields a fix below writes, which the last class does not add again
        add = lambda was, now, cls=None, fix=None, remark=None: out.append(_item(path, was, now, cls, fix, r, remark))
        if "summary" in fm and "title" not in fm:  # the model before this one: `summary` was the title
            def fix_title(fm=fm):
                fm["title"] = fm.pop("summary")
                fm["summary"] = None
            add("summary (the older model's title)", "title: rename the field, its words unchanged; and `summary: null`, the explanation the project writes by hand",
                "title", fix_title)
            writes.update(("title", "summary"))
        if "abandoned" in fm:
            add("abandoned", "closed: rename the field, its date and reason unchanged" + ("" if st == "abandoned" else "; null where the record is not closed"),
                "abandoned", renamer(fm, "abandoned", "closed"))
        final = st
        if st == "abandoned":
            final = "aborted" if t == "task" and r["drawn"] else "removed"
            add("state: abandoned", f"state: {final}" + (" (it was drawn, then given up)" if final == "aborted" else " (dropped while ready)" if t == "task" else ""),
                "state-abandoned", setter(fm, state=final))
        if st == "decomposed":
            final = "open"
            add("state: decomposed", "state: open (that it was refined is read from its tasks)", "state-decomposed", setter(fm, state="open"))
        if t == "task" and (r["kind"] == "decision" or "decision" in (r["tags"] or [])) and st in ("ready", "active", "open") \
                and r["parked"] is None and not r["owner"]:
            add("kind: decision", "a task waiting on a decision is passed to the person's deck with a note naming it (`flow pass T --to OWNER --note …`); or removed")
        by = r["answered_by"] if t == "question" and isinstance(r["answered_by"], list) else None
        if by is not None:
            tasks = [x for x in by if x in recs and recs[x].type == "task"]
            finds = [x for x in by if x in recs and recs[x].type == "finding"]
            settled = final in ("answered", "impossible")
            if tasks:
                add(f"answered_by: {', '.join(tasks)}", "a finding settles a question: mint it with "
                    f"`flow finding TITLE --summary S --evidence FORM:TARGET… --ref {tasks[0]}` and write its id in answered_by in place of the task, the migration's "
                    "one hand-write of that field; or, where no finding is to be had, read the question as removed (state, closed with the reason)")
            elif len(finds) > 1:
                add(f"answered_by: {', '.join(finds)}", "one finding answers a question: keep the one that settles it, as one value; each other names "
                    "the question in its references")
            elif len(by) > len(finds):
                add(f"answered_by: {', '.join(map(str, by))}", "one value, a finding, or null: an id here is no record")
            elif finds and not settled:
                add(f"answered_by: {finds[0]} on a question that is {final}", "clear it, or close the question answered by it, its state and "
                    "answered_by written together")
            elif not finds and settled and r["origin"] != "legacy":
                add(f"answered_by: [] on a question that is {final}", "the one finding that settles it, minted first (`flow finding … --ref T`) and "
                    "written here by hand; or the question read as removed (state, closed with the reason)")
            else:
                add("answered_by as a list", f"answered_by: {finds[0] if finds else 'null'} (one value, not a list)", "answered-by",
                    setter(fm, answered_by=finds[0] if finds else None))
        if t == "idea" and r["consumed_by"] and not isinstance(r["consumed_by"], list):
            add(f"consumed_by: {r['consumed_by']}", f"consumed_by as a list, `- {r['consumed_by']}` (every card it was folded into)", "consumed-by",
                setter(fm, consumed_by=[r["consumed_by"]]))
        if t == "idea" and "consumed_by" in fm and fm["consumed_by"] is None:  # the field is a list, and null is no list
            def fix_consumed_null(fm=fm):
                if fm.get("consumed_by") is None:  # not where the mirror's fix wrote the cards first
                    fm["consumed_by"] = []
            add("consumed_by: null", "consumed_by: [] (the field is a list, empty where no card names the idea)", "consumed-null", fix_consumed_null)
        if t == "idea":  # consumed_by is exactly the records naming the idea in references, whatever its state
            held, naming = consumed_list(r), named_after.get(r.id, set()) - {r.id}
            for x in held:
                if x not in naming:
                    add(f"consumed_by: {x}", f"{x} is no record" if x not in recs else f"{x} does not name {r.id} in references: remove it from consumed_by, "
                        f"or name the idea in that record with `flow ref {x} +{r.id}`")
            missing = sorted(naming - set(held))
            if missing:
                def fix_mirror(fm=fm, missing=missing):
                    v = fm.get("consumed_by")
                    have = list(v) if isinstance(v, list) else [v] if v else []
                    fm["consumed_by"] = have + [x for x in missing if x not in have]
                add(f"consumed_by lacks {', '.join(missing)}", f"consumed_by: {', '.join(missing)} appended (the records that name {r.id} in references)",
                    "consumed-mirror", fix_mirror)
                writes.add("consumed_by")
        # the links of v0.7.0: derived_from renamed, parent, requires and depends_on folded into references
        if "derived_from" in fm:
            add("derived_from", "references: rename the field, its entries unchanged", "derived-from", renamer(fm, "derived_from", "references"))
            writes.add("references")
        b = (fm.get("blocked") if "blocked" in fm else fm.get("blocked_by")) if t in ("question", "task") else None
        if "blocked" in fm and t in ("question", "task"):
            dated = [o for o in blocked_on(b) if blocker_kind(cfg, recs, o) == "words" and re.search(r"\d{4}-\d{2}-\d{2}", o)]
            add("blocked", "blocked_by: rename the field, its date, items and reason unchanged", "blocked", renamer(fm, "blocked", "blocked_by"),
                f"{', '.join(dated)} is words, which hold until removed by hand: a date waited on is an item written alone, "
                "YYYY-MM-DD (`flow unblock ID --on X`, then `flow block`)" if dated else None)
            writes.add("blocked_by")
        if isinstance(b, dict) and b.get("on") and not isinstance(b["on"], list):

            def fix_block(b=b):
                b["on"] = [b["on"]]
            add(f"blocked.on: {b['on']}", f"blocked_by.on as a list, `- {b['on']}` (every thing it waits on)", "blocked-on", fix_block)
        for k, cls in (("parent", "parent"), ("requires", "requires"), ("depends_on", "depends-on")):
            if k in fm and k in DROPPED_FIELDS.get(t, ()):
                vals = [str(x) for x in (fm[k] if isinstance(fm[k], list) else [fm[k]] if fm[k] else [])]
                add(f"{k}: {', '.join(vals) or 'none'}", "goes: delete the field" + (f", and name {', '.join(vals)} in references, where not yet" if vals else ""),
                    cls, add_refs(fm, k, vals))
                writes.add("references")
        for k in DROPPED_FIELDS.get(t, ()):
            if k not in fm:
                continue
            if k == "question":
                q = r[k]
                name_it = question_named(r)
                add(f"{k}: {q or 'null'}", "goes: a task or a finding no longer belongs to a question; delete the field"
                    + (f", and name {q} in references, where it is not yet" if name_it else ""), "question", add_refs(fm, "question", [q] if name_it else []))
                writes.add("references")
            elif k == "kind":
                v = r[k]
                tag = (str(v) if v is not None else None) if t == "task" else "conjecture" if v == "conjecture" else None
                add(f"kind: {v}", "goes: a kind is a tag now; " + (f"add {json.dumps(tag)} to tags, and delete the field" if tag else "delete the field"),
                    "kind", tag_with(fm, "kind", tag))
            elif k == "rider":
                add(f"rider: {str(r[k]).lower()}", "goes: a hand-off is the tag `rider`; " + ("add it to tags, and delete the field" if r[k] is True else "delete the field"),
                    "rider", tag_with(fm, "rider", "rider" if r[k] is True else None))
            elif k == "status":
                def fix_status(fm=fm, is_refuted=str(r[k]) == refuted):
                    fm.pop("status", None)
                    if is_refuted and "refuted" not in (fm.get("tags") or []):
                        fm["tags"] = list(fm.get("tags") or []) + ["refuted"]
                add(f"status: {r[k]}", "goes: the forms of the evidence stand for it; delete the field" + (", and add the tag `refuted`" if str(r[k]) == refuted else ""),
                    "status", fix_status)
            elif k == "paper":
                add(f"paper: {r[k] or 'null'}", "goes: delete the field; the document is a reference `flow find --refers PATH` groups by", "paper", deleter(fm, "paper"))
        for k in BODY_FIELDS:
            if k in fm and k in DROPPED_FIELDS.get(t, ()):
                words = " ".join(str(fm[k]).split()) if fm[k] not in (None, "", []) else ""
                label = "criterion" if k == "kill" else k
                add(f"{k}: {words or 'null'}", "goes: delete the field" + (f", its words appended to the body as `{today} — {label} (moved from the field): …`" if words else ""),
                    "body", to_body(r, k, label, words))
        if t == "question" and "serves" in fm and not isinstance(fm["serves"], list):
            v = fm["serves"]
            add(f"serves: {v if v is not None else 'null'}", "serves as a list" + (f", `- {v}`" if v else ", `[]`") + " (every goal and direction it serves)",
                "serves-list", setter(fm, serves=[v] if v else []))
        if t == "question" and "direction" in fm:
            v = fm["direction"]
            if not v or v in recs or cfg.id_re.match(f"{v}.md"):
                add(f"direction: {v or 'null'}", "goes: delete the field" + (f", and name {v} in serves, where it is not yet" if v else ""),
                    "direction-serves", to_serves(fm, v))
                writes.add("serves")
            else:
                hits = by_name.get(str(v), [])
                if len(hits) == 1:
                    add(f"direction: {v}", f"{hits[0]}, the record minted from that bullet, named in serves; the field deleted", "direction", to_serves(fm, hits[0]))
                    writes.add("serves")
                elif hits:
                    add(f"direction: {v}", f"the id of one of the open directions of that name, {', '.join(hits)}, named in serves: yours to pick")
                else:
                    add(f"direction: {v}", "the id of the direction record minted from that bullet (`direction-0001`), named in serves, once it is")
        if t == "finding" and "state" not in fm:
            add("no state", "state: standing (a finding stands until it is removed)", "finding-state", setter(fm, state="standing"))
            writes.add("state")
        if t == "finding":
            for n, e in enumerate(r["evidence"] or []):
                e = str(e)
                s_e = split_evidence(e)
                if s_e and s_e[0] in ("statistical", "reference") and EV_ANCHORED.match(s_e[1]) \
                        and (cfg.root / EV_ANCHORED.match(s_e[1]).group(1)).is_file():
                    why = _resolve_document(cfg, s_e[1], docs, s_e[0])
                    if why:  # an anchor the check held to the file's existence alone before v0.5.0
                        add(f"evidence {e}", f"{why}: a document's anchor under {s_e[0]} is checked as a stated item's is now; "
                            f"cite the row, the numbered statement or the heading's anchor, or the path alone")
                if s_e is None:
                    prefix = ("formal" if cfg.ev_decl.match(e) or cfg.ev_declfile.match(e) else "statistical" if EV_PROBE.match(e)
                              else "stated" if cfg.ev_row.match(e) or cfg.ev_stmt.match(e) else None)

                    def fix_evidence(fm=fm, n=n, p=prefix):
                        fm["evidence"][n] = f"{p}:{fm['evidence'][n]}"
                    add(f"evidence {e}", f"{prefix}:{e} (its form as a prefix)" if prefix else "form:TARGET, the form one of [evidence] forms",
                        "evidence" if prefix else None, fix_evidence if prefix else None)
            if r.path.parent.resolve() != cfg.dir_of("finding").resolve():
                add(f"under {rel(cfg, r.path.parent)}/", f"move to {rel(cfg, cfg.dir_of('finding'))}/: findings no longer shard by document", "shard",
                    ("move", cfg.dir_of("finding")))
        owner = r["owner"] if t in CARDS else None
        held = t in CARDS and final in ("open", "active") and bool(r["drawn"])
        if t == "task" and final in OLD_TASK_STATES:  # the state held a place in the flow; the standing is calculated now
            def fix_task_state(fm=fm, active=final == "active"):
                fm["state"] = "open"
                if active and fm.get("drawn") and "started" not in fm:
                    fm["started"] = fm["drawn"]  # an active task's drawn date is the present hold, the best date its work began
            add(f"state: {final}", "state: open" + (", started: its drawn date (the day its work began, as far as the record shows; it stays held)"
                                                   if final == "active" else ""), "task-state", fix_task_state)
            if final == "active" and r["drawn"]:
                writes.add("started")
        if t == "task" and final == "ready" and (owner or r["drawn"]):
            add(f"owner: {owner or 'null'}, drawn: {r['drawn'] or 'null'} on a ready task", "owner: null and drawn: null (a ready task is in no hand; "
                "a decision owner's task was minted into that hand)", "ready-hand", setter(fm, owner=None, drawn=None))
        elif t == "task" and final in CLOSED_TASK and owner:
            add(f"owner: {owner} on a task that is {final}", "owner: null (a closed card is in no deck and no hand)",
                "closed-owner", setter(fm, owner=None))
        elif t == "idea" and final != "open" and (owner or r["drawn"]):
            add(f"owner: {owner or 'null'}, drawn: {r['drawn'] or 'null'} on an idea that is {final}", "owner: null and drawn: null (a closed idea is in no hand)",
                "closed-owner", setter(fm, owner=None, drawn=None))
        elif held and owner and owner not in cfg.owners:
            add(f"owner: {owner}", f"an owner [hand] does not list ({', '.join(cfg.owners)}): `flow pass {r.id} --to OWNER --note …` moves it into a "
                "listed deck, from which it is drawn where it is still worked")
        if t == "task" and final in CLOSED_TASK and r["drawn"]:  # the day its work began is `started` now, and a closed card is in no hand
            def fix_closed_drawn(fm=fm):
                fm["started"] = fm.get("started") or fm["drawn"]
                fm["drawn"] = None
            add(f"drawn: {r['drawn']} on a task that is {final}", f"started: {r['drawn']} and drawn: null (the day its work began is `started` now, "
                "and a closed task is in no hand)", "started", fix_closed_drawn)
            writes.add("started")
        elif t == "idea" and final == "open" and r["drawn"] and "started" not in fm:
            add(f"drawn: {r['drawn']} on an idea in a hand", f"started: {r['drawn']} too, the day its work began as far as the record shows (it stays held)",
                "started", setter(fm, started=r["drawn"]))
            writes.add("started")
        if t == "task" and final in CLOSED_TASK and r.path.parent.resolve() != cfg.archive.resolve():
            add(f"a {final} task under {rel(cfg, r.path.parent)}/", f"move to {rel(cfg, cfg.archive)}/: a closed task lives in the archive", "archive",
                ("move", cfg.archive))
        if t == "task" and final == "done" and not (isinstance(r["closed"], dict) and r["closed"].get("date")):
            day = resolution_day(r)
            if day:
                def fix_done_day(fm=fm, day=day):
                    fm["closed"] = {"date": day}
                add("done with no `closed` day", f"closed: {{date: {day}}} (the day of its first `resolution:` note, which `flow make` wrote under the day it closed the task)",
                    "done-day", fix_done_day)
                writes.add("closed")
            else:
                add("done with no `closed` day and no `resolution:` note", "set `closed: {date: DAY}` by hand, the day the task closed, read from the file's history "
                    "(`git log` on the file): the body holds no `resolution:` note to read it from")
        renamed = {OLD_FIELDS.get(k, k) for k in fm} | writes  # a dropped field is named above, a missing one below
        for k in SCHEMA[t]:
            if k not in renamed and k not in OPTIONAL.get(t, ()):
                # written only where still absent at its turn: an earlier fix may have put the tag or the folded question there
                add(f"no {k}", f"{k}: {'[]' if k in LIST_FIELDS else 'null'} (a field of this model)", "field",
                    lambda fm=fm, k=k: fm.setdefault(k, [] if k in LIST_FIELDS else None))
    return out


# What reads each binding `flow init` writes, for `flow doctor`'s notes on a key a flow.toml written earlier lacks.
BINDING_READERS = {
    "paths.records": "every command: the records' directory", "paths.index": "`flow index` and `flow check`: the generated index",
    "paths.archive": "the closing transitions: where a closed task moves", "paths.inbox": "`flow state` and the `whatsnext` skill: the person's inbox",
    "paths.log": "`flow log add`, `flow state` and `flow state --check`: the dated log",
    "paths.log_archive": "`flow log archive`: where the log's old entries move, beside the log unless bound",
    "paths.reflow_module": "every write and `flow reflow`: the project's own sentence splitter",
    "paths.markdownlint_config": "every write: the markdownlint configuration a new violation is read by",
    "card.title_max": "`flow idea`, `flow question`, `flow task`, `flow finding`, `flow goal`, `flow direction` and `flow set … title`: the longest a title may be",
    "card.summary_max": "the same mints and `flow set … summary`: the longest a summary may be",
    "card.values": "`flow idea`, `flow question`, `flow task`, `flow set … value` and `flow find --value`: the levels of a card's value, in rising order",
    "question.sizes": "`flow question`, `flow task` and `flow set … size`: the sizes a question or a task takes",
    "evidence.offered": "`flow check` and `flow forms`: the forms put to the person where the setup asked which to accept; `flow check` fails one the flow does not know",
    "evidence.statement_words": "`flow check` and the evidence mints: the words a numbered statement's anchor takes",
    "evidence.row_id": "`flow check` and the evidence mints: the pattern a table row's id matches",
    "evidence.probes": "`flow check`: the probes register statistical evidence resolves against",
    "library.command": "`flow check`: the command that answers the library's keys",
    "documents.globs": "`flow check`, `flow parts`, `flow show`, `flow find --refers` and `flow artifacts`: the documents compiled from the records, whose labels are read",
    "documents.must": "`flow check` and `flow parts`: the lines that are parts which must name a finding",
    "documents.strict": "`flow check`: whether a part that must name a finding and carries no label fails",
    "index.recent_findings": "`flow index`: how many recent findings the index lists",
    "index.oldest_ideas": "`flow index`: how many of the oldest ideas the index lists",
    "index.due_within": "`flow state`: how far ahead the due list reaches",
}


def offered_lines():
    """The comment lines and the `offered` line `flow init` writes in `[evidence]`, as the template holds them."""
    ls = INIT_RESEARCH.split("\n")
    i = next(n for n, l in enumerate(ls) if l.startswith("offered = "))
    j = i
    while ls[j - 1].startswith("#"):
        j -= 1
    return ls[j:i]


def offered_plan(cfg):
    """What `flow doctor` finds of `[evidence] offered`, read from flow.toml's text: (state, forms, new text, why not).  `absent`: no
    such key, set or commented (a commented one is a project's decline, and is left), the forms every form the flow knows, the text
    with the key written where and as `flow init` writes it, after `forms`, a stray comment of `offered`'s with no key under it
    replaced by it; `lacks`: the key stands as a one-line list and a form of `forms` is not in it, the forms those, each added;
    `hand`: either is the case and the doctor cannot write it (the key over several lines, no `forms` line to write it after, a
    file whose line ends are mixed), the forms what is missing and the last item why; `ok` otherwise (a form that is shipped or
    bound and in neither list is left for the person).  A file with CRLF line ends is read and written with them."""
    ok = ("ok", [], None, None)
    try:
        raw = (cfg.root / "flow.toml").read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return ok
    crlf = "\r\n" in raw
    if crlf and raw.count("\n") != raw.count("\r\n"):
        text, mixed = raw, True
    else:
        text, mixed = raw.replace("\r\n", "\n"), False
    try:  # the file as it stands, not as cfg read it: a run after a write reads the write
        ev = tomllib.loads(text).get("evidence", {})
    except tomllib.TOMLDecodeError:
        return ok
    ls = text.split("\n")
    start = next((n for n, l in enumerate(ls) if re.match(r"^\[evidence\]\s*(#.*)?$", l)), None)
    if start is None:
        return ok
    end = next((n for n in range(start + 1, len(ls)) if re.match(r"^\[", ls[n])), len(ls))
    body = range(start + 1, end)
    key = next((n for n in body if re.match(r"^#?\s*offered\s*=", ls[n])), None)
    out = lambda new: new.replace("\n", "\r\n") if crlf else new
    if key is not None:
        listed = ev.get("forms", SHIPPED_FORMS)
        offered = ev.get("offered")
        missing = [f for f in ([listed] if isinstance(listed, str) else listed) if isinstance(offered, list) and f not in offered]
        if not missing:
            return ok
        m = re.match(r"^(offered\s*=\s*\[)(.*?)(\][ \t]*(?:#.*)?)$", ls[key])
        if mixed or not m or ls[key].startswith("#"):
            return "hand", missing, None, "the file's line ends are mixed" if mixed else "`offered` is written over several lines"
        inner = m.group(2).rstrip()
        ls[key] = m.group(1) + (inner + ", " if inner.strip() else "") + ", ".join(json.dumps(f) for f in missing) + m.group(3)
        return "lacks", missing, out("\n".join(ls)), None
    forms = list(known_forms(cfg))
    fk = next((n for n in body if re.match(r"^forms\s*=", ls[n])), None)
    if fk is None or mixed:
        return "hand", forms, None, ("the file's line ends are mixed" if mixed else "no `forms` line stands in `[evidence]` to write it after")
    last = fk
    while last < end:
        try:
            tomllib.loads("\n".join(ls[fk:last + 1]))
            break
        except tomllib.TOMLDecodeError:
            last += 1
    else:
        return "hand", forms, None, "the `forms` line cannot be placed"
    stray = last + 1
    while stray < end and ls[stray] in offered_lines():  # the comment of a key written by hand or half-removed: replaced, not said twice
        stray += 1
    ls[last + 1:stray] = [*offered_lines(), f"offered = [{', '.join(json.dumps(f) for f in forms)}]"]
    return "absent", forms, out("\n".join(ls)), None


def fix_offered(cfg):
    """`flow doctor --fix`'s write of `[evidence] offered`, in place, the file's other bytes kept: (state, forms, why not) as
    `offered_plan` reads them, the file written only where the state is `absent` or `lacks`."""
    state, forms, new, why = offered_plan(cfg)
    if new is not None:
        with open(cfg.root / "flow.toml", "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
    return state, forms, why


def doctor_notes(cfg):
    """The keys `flow init` writes now, set or commented, that the project's flow.toml has neither set nor commented
    (a file written by an earlier init): each with the default the template carries and what reads it.  Never a
    failure; `[kit] release` is a thing for the hand instead, `[evidence] forms` too, and `[hand]`'s keys are owners."""
    try:
        text = (cfg.root / "flow.toml").read_text(encoding="utf-8")
    except OSError:
        return []
    def toml_value(v):
        try:
            tomllib.loads(f"k = {v}")
            return True
        except tomllib.TOMLDecodeError:
            return False
    key_line = re.compile(r"^\s*#?\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*(?:#\s.*)?$")

    def keys(src):
        out, section = {}, None
        for line in src.split("\n"):
            m = re.match(r"^\s*#?\s*\[([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)\]\s*$", line)
            if m:
                section = m.group(1)
                continue
            m = key_line.match(line)
            # a commented line is a key only when its value reads as TOML: a prose comment is not
            if m and section and (not line.lstrip().startswith("#") or toml_value(m.group(2))):
                out.setdefault(f"{section}.{m.group(1)}", m.group(2))
        return out
    have = keys(text)
    notes = []
    log = cfg.raw.get("paths", {}).get("log") if isinstance(cfg.raw.get("paths"), dict) else None
    for k, default in keys(init_text(cfg.records_name, log, release=cfg.script_version)).items():
        section, key = k.rsplit(".", 1)
        if k in have or section in ("hand", "kit", "evidence.resolvers") or k == "evidence.forms":
            continue
        notes.append({"key": f"[{section}] {key}", "default": default,
                      "reads": BINDING_READERS.get(k, "the record ids of that type" if section == "prefixes" else "the flow's commands")})
    state, forms, _, why = offered_plan(cfg)
    for n in notes:
        if n["key"] == "[evidence] offered":
            n["default"] = f"offered = [{', '.join(json.dumps(f) for f in known_forms(cfg))}]"
            n["fix"] = ("`flow doctor --fix` writes it with every form the flow knows" if state == "absent" else
                        f"`flow doctor --fix` cannot write it ({why or 'no `[evidence]` table stands in flow.toml'}): write it by hand")
    if state == "lacks":
        notes.append({"key": "[evidence] offered", "default": ", ".join(forms), "reads": BINDING_READERS["evidence.offered"],
                      "text": f"[evidence] offered lacks {', '.join(forms)}, of `forms`, which the project accepts; `flow doctor --fix` adds "
                              f"{'it' if len(forms) == 1 else 'them'}, and no other form"})
    elif state == "hand" and not any(n["key"] == "[evidence] offered" for n in notes):
        notes.append({"key": "[evidence] offered", "default": ", ".join(forms), "reads": BINDING_READERS["evidence.offered"],
                      "text": f"[evidence] offered lacks {', '.join(forms)}, of `forms`, which the project accepts; `flow doctor --fix` cannot add "
                              f"{'it' if len(forms) == 1 else 'them'} ({why}): add {'it' if len(forms) == 1 else 'them'} to the list by hand"})
    return notes


def doctor_card_notes(cfg):
    """The two notes that never fail, on the live records (open, or a standing finding): those whose title is over
    `[card] title_max`, and the live ideas, questions, tasks and findings with no summary.  A record of the older model, which
    has `summary` and no `title`, is read as `--fix` leaves it: its summary the title, and no summary.  Each note is
    `{"note", "count", "text", "records"}`, `records` the ids (with the title's length for the first)."""
    over, bare = [], []
    for r in sorted(load_all(cfg, []).values(), key=lambda r: r.id or ""):
        if r.type not in TYPES or not live(r):
            continue
        title, summary = (r["title"], r["summary"]) if "title" in r.fm else (r["summary"], None)
        if isinstance(title, str) and len(title) > cfg.title_max:
            over.append({"id": r.id, "title": title, "length": len(title)})
        if r.type in NEEDS_SUMMARY and not summary:
            bare.append({"id": r.id, "title": title})
    return [{"note": "title-over-limit", "count": len(over), "records": over,
             "text": f"{len(over)} live record(s) carry a title over {cfg.title_max} characters ([card] title_max), which the check does not read "
                     "and a set or a mint refuses: the title says what the card is, and the rest goes in the summary"},
            {"note": "no-summary", "count": len(bare), "records": bare,
             "text": f"{len(bare)} live idea(s), question(s), task(s) and finding(s) carry no summary, which the check does not read "
                     "and a mint refuses: the project writes each by hand"}]


def doctor_fix(cfg, items):
    """Apply every mechanical item: each record's edits together, its front matter re-ordered to the schema, written
    without the lint, and the reflow only where a field's words were appended to the body, then moved where an item
    says; the index refreshed.
    Returns (the counts by class, the items left to the hand, the ids of the records changed, and for each class the records
    it was written on, a path for an edit that is no record's), an item whose move finds its destination taken among the
    items left."""
    fixed, left = Counter(), [it for it in items if it["fix"] is None]
    changed, written = set(), defaultdict(set)
    moves = defaultdict(list)
    for it in items:
        if it["fix"] is None:
            continue
        if isinstance(it["fix"], tuple):
            moves[it["rec"].id].append(it)
        elif it["rec"] is None:
            it["fix"]()
            fixed[it["cls"]] += 1
            written[it["cls"]].add(it["path"])
    by_rec = defaultdict(list)
    for it in items:
        if it["fix"] is not None and not isinstance(it["fix"], tuple) and it["rec"] is not None:
            by_rec[it["rec"].id].append(it)
    for rid, its in by_rec.items():
        r = its[0]["rec"]
        body = r.body
        for it in its:
            it["fix"]()
            fixed[it["cls"]] += 1
            written[it["cls"]].add(r.id)
        changed.add(r.id)
        if r.body != body:  # words a field held, appended to the body: reflowed as any write of a body is
            r.body = cfg.reflow(r.body)
        fm = {k: r.fm[k] for k in SCHEMA[r.type] if k in r.fm}
        fm.update({k: v for k, v in r.fm.items() if k not in SCHEMA[r.type]})
        r.fm = fm
        write_whole(r.path, render(r.fm, r.body))
    for rid, its in moves.items():
        for it in its:
            dest_dir = it["fix"][1]
            dest = dest_dir / it["rec"].path.name
            if dest.exists():
                left.append(_item(it["path"], it["was"], f"{it['now']}; a file of that name is there already, so the move is yours"))
                continue
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(it["rec"].path), str(dest))
            it["rec"].path = dest
            fixed[it["cls"]] += 1
            written[it["cls"]].add(rid)
            changed.add(rid)
    if fixed:
        cfg.index.parent.mkdir(parents=True, exist_ok=True)
        write_whole(cfg.index, render_index(cfg, load_all(cfg, [])))
    return fixed, left, changed, written


# --- init --------------------------------------------------------------------------

INIT_TOML = """# flow.toml — the flow's bindings for THIS project.  Every path is relative to this file's
# directory.  The `flow` skill reads it; the project's own instructions name the log, the
# gates and the rest.

[paths]
records = "{dir}"                 # one file per record: ideas/ tasks/ questions/ findings/ goals/ directions/ archive/
index = "{dir}/INDEX.md"          # generated by `flow index`; `flow check` fails on drift
archive = "{dir}/archive"         # closed tasks move here at their closing transition
inbox = "INBOX.md"                 # the person's inbox: dropped between sessions, read at the next one's start
{log}# reflow_module = "scripts/reflow.py"   # exports reflow_text(text): one sentence per line; built-in otherwise
# markdownlint_config = ".markdownlint.jsonc"  # a NEW violation after a write reverts it

[prefixes]
idea = "idea"
question = "question"
task = "task"
finding = "finding"
goal = "goal"
direction = "direction"
id_width = 4

[hand]
# The cards an owner's hand may hold at once, ideas, questions and tasks alike, 0 = unlimited: two hands,
# the agent's (across sessions; a subagent works on it) and the person's.  `common` names the common deck, no hand's name.
{owners}

[card]
title_max = 100     # the longest a card's title may be, in characters: it says what the card is; a mint or a set over it is refused
summary_max = 500   # the longest a card's summary may be: one paragraph that explains it; a mint or a set over it is refused
values = ["low", "medium", "high"]   # the levels of an idea's, a question's and a task's value, in rising order; a word outside is refused

{research}[index]
recent_findings = 10
oldest_ideas = 5
# due_within = 14   # `flow state` lists the tasks due within this many days, and every passed date; unset, all

[kit]
# The research-kit release the setup last brought this project to: written by `flow init`, moved by the
# setup's verify step (`/research:research-init`) once every step up to the installed release is taken.  A flow
# script older than it refuses to write, the project having been brought further on another machine.
{kit}
"""

INIT_RESEARCH = """[question]
sizes = ["small", "medium", "large"]

[evidence]
# The forms a finding's evidence takes, each item `form:target`, the finding's trust the forms it carries.
# The kit ships five: formal (a declaration of the prover's library, machine-checked), statistical (a probe of the
# register, or a committed result by its path), peer-reviewed (a card of the library), stated (a row, a
# statement or a heading of a document of the project: its own word, the trust to raise) and reference (any
# other source, a link).  Keep the ones the project accepts and add its own words; the instructions say what
# each means here.
forms = ["formal", "statistical", "peer-reviewed", "stated", "reference"]
# The forms put to the person where the setup asked which to accept: `flow forms` prints each with whether it is accepted.
# It records what was put and accepts nothing: `forms` alone decides what a finding may rest on.
# Each is a form the flow knows, which `flow check` holds it to.
offered = ["formal", "statistical", "peer-reviewed", "stated", "reference"]
# What a document's anchor names beside a heading (`doc.md#its-anchor`): a numbered statement, one of these
# words then its number (`doc.md#Theorem 2.1`, `doc.md#§4.2`), and a table row, whose first cell matches
# row_id (`doc.md#FV-1`).  Unset, the words and the id shown.
# statement_words = ["Theorem", "Proposition", "Lemma", "Corollary", "Definition", "Remark", "Fact", "Conjecture", "Example"]
# row_id = "[A-Z]{2,3}-[A-Za-z0-9]+"
# A probes register: a Markdown table whose first column names each self-asserting script.
# probes = "probes/README.md"
# A form whose targets another tool owns is asked of that tool: one request on its standard input holds every item
# of the form, one answer on its standard output says each resolves or why not (the flow's page names the
# protocol).  Unset, `formal` is asked of the formal plugin installed beside the research one, else `formal` on PATH,
# either only where a formal.toml stands at the root; `formal = []` asks none.  Another prover's, or a form of the
# project's own, binds the whole command here, run at the project root.
# [evidence.resolvers]
# formal = ["formal", "resolve", "--protocol"]

[library]
# The reference library, when the project has one: the command that answers `keys`.  Unset, the
# flow asks the library skill installed beside the flow skill, else `library` on PATH, either only
# where a library.toml stands at the root; `command = []` asks none.
# command = ["library"]

[documents]
# The documents compiled from the records: a part of one names the finding it states, or an open question,
# by a label in its source, `<!-- finding-0012 -->`, alone on the line under the part or closing its line.
# globs = ["papers/*.md"]     # the documents read, from the project root; unset, none, and the labels are not checked
# must = ['^\\*\\*(Theorem|Proposition|Lemma|Corollary) \\d+(\\.\\d+)*']   # regular expressions: a line one of them
#                                                                    # matches is a part that must name a finding
# strict = false              # true: `flow check` fails a `must` part with no label; false, `flow parts` reports it

"""

INSTRUCTIONS = """What the project's instructions (CLAUDE.md, AGENTS.md) should now carry, in their words:

- `flow …` here is the flow skill's script; a session loads the `flow` skill before its first flow command,
  and the skill gives the script's path, which changes with each release, so no file of the project names it
  and the project keeps no wrapper or make target over it.
- The records are `{records}/`, one file each, read through `flow find`, `flow show ID`
  and `flow state`, never by a glob; `flow.toml` binds the names.
- A record's state changes only through a `flow` transition; bodies are edited by hand,
  one sentence per line; `flow check` runs before a commit (a hook where the project has them).
- The ranked list in `{records}/INDEX.md` is the schedule of the work.
{log_line}- Where the project keeps a registry of its deliverables — what it produces and in what order —
  that file is named here and nowhere else; none is needed to start.
- `INBOX.md` is where the person leaves items between sessions; a session reads it at its start.
- `flow state` prints the cold-start bundle a session reads first; its first line gives the project's limits for
  a title and a summary.
- What the agent writes to the person names a record with its title: the first mention in a message is
  `task-0012 (the title)`, later mentions in the same message the id alone, however long the message; a few
  records are named each, never as a range of ids.
- A session starts with `flow state`, then does what the person's message asks; where the message leaves open
  what to do, the agent recommends the next moves, the `whatsnext` skill among them; a session ends with the
  `freeze` skill.
  When the person says "whatsnext" or "freeze", they mean these skills: each is called every time, even if it
  ran earlier in the session, and every step is taken; a request ending "… and freeze" is two requests, the work
  and then the `freeze` skill.
The `flow`, `whatsnext` and `freeze` skills are installed for the project's agent as well (the `research`
plugin, or `npx skills add`).
"""

LOG_BOUND = """- The log is `{log}`: dated entries, newest first, each `## YYYY-MM-DD — headline` opening with a
  `**State.**` paragraph, the top one the paragraph a cold session trusts; an entry is written by
  `flow log add FILE` in the same change as the transition it records. What else an entry carries, a
  `**Decided alone.**` paragraph, a line naming the model and the plugin's version, and at a freeze the
  `**Freeze.**` paragraph, the `flow` and `freeze` skills say; the project's own rules for its log add to
  them and replace none.
"""
LOG_UNBOUND = """- The log is not bound yet: `[paths] log` in `flow.toml` names it (dated entries, newest first,
  each `## YYYY-MM-DD — headline` opening with a `**State.**` paragraph, the top one authoritative).
"""


def init_text(records="records", log=None, owners=("agent", "owner"), release=None):
    """The flow.toml `flow init` writes, `release` this script's (a commented line where it is unknown)."""
    return INIT_TOML.format(
        dir=records,
        log=(f'log = "{log}"                 # the dated log whose top entry `flow state` prints\n'
             f'log_archive = "{Path(log).with_name(Path(log).stem + "-archive").as_posix()}"   '
             '# `flow log archive` moves the old entries here verbatim, one file per month\n') if log else
            '# log = "WORKLOG.md"             # the dated log whose top entry `flow state` prints\n'
            '# log_archive = "WORKLOG-archive"   # `flow log archive` moves the old entries here verbatim, one file per month\n',
        owners="\n".join(f"{o} = {0 if o == owners[-1] and len(owners) > 1 else 4}" for o in owners),
        research=INIT_RESEARCH,
        kit=f'release = "{release}"' if release else '# release = "vX.Y.Z"   # unknown: written by the setup\'s verify step')


def init_instructions(root):
    """The paragraphs `flow init` prints, for the bindings as they stand: the records directory and the log read from
    the project's flow.toml where one stands and reads, the defaults otherwise.  It writes nothing and refuses nothing."""
    try:
        paths = tomllib.loads((root / "flow.toml").read_text(encoding="utf-8")).get("paths", {})
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        paths = {}
    paths = paths if isinstance(paths, dict) else {}
    records, log = str(paths.get("records") or "records"), paths.get("log")
    return INSTRUCTIONS.format(records=records, log_line=LOG_BOUND.format(log=log) if log else LOG_UNBOUND)


def do_init(root, a):
    """Write flow.toml, the record directories and the index; refuse over an existing flow.toml, and with --force
    over one whose `[kit] release` is newer than this script."""
    toml = root / "flow.toml"
    if toml.is_file() and not a.force:
        raise Refused(f"{toml} exists (use --force to overwrite the bindings file alone)")
    mine, theirs, release = script_version(), None, script_version()
    if toml.is_file():
        try:
            theirs = tomllib.loads(toml.read_text(encoding="utf-8")).get("kit", {}).get("release")
        except (tomllib.TOMLDecodeError, UnicodeDecodeError, AttributeError):
            theirs = None
        # a rewrite keeps the release the setup last brought the project to: only the setup's verify step moves it,
        # and a file with none gets the commented line, which `flow doctor` names until the setup writes it
        release = theirs if release_key(theirs) else None
        if release_key(mine) and release_key(theirs) and release_key(theirs) > release_key(mine):
            raise Refused(f"{toml}'s [kit] release is {theirs} and this flow script is {mine}: the project was brought to {theirs} "
                          f"on another machine or checkout; move this plugin to {theirs} first: {KIT_MOVE}")
    kinds = list(TYPES)
    owners = a.owner or ["agent", "owner"]
    for o in owners:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", o):
            raise Refused(f"--owner {o!r}: an owner is one word of letters, digits, `_` and `-` (it is a key of flow.toml)")
    text = init_text(a.records, a.log, owners, release)
    written = []
    toml.write_text(text, encoding="utf-8")
    written.append("flow.toml")
    for d in [f"{a.records}/{t}s" for t in kinds] + [f"{a.records}/archive"]:
        (root / d).mkdir(parents=True, exist_ok=True)
        keep = root / d / ".gitkeep"
        if not any((root / d).iterdir()):
            keep.write_text("")
            written.append(f"{d}/.gitkeep")
    cfg = Config(root)
    if not cfg.inbox.is_file():
        cfg.inbox.parent.mkdir(parents=True, exist_ok=True)
        cfg.inbox.write_text("# Inbox\n\n<!-- what the person leaves between sessions, one item per line; "
                             "the next session's `whatsnext` skill reads it and proposes what to make of each -->\n", encoding="utf-8")
        written.append(rel(cfg, cfg.inbox))
    if cfg.log and not cfg.log.is_file():
        cfg.log.parent.mkdir(parents=True, exist_ok=True)
        cfg.log.write_text(f"# Log\n\n## {dt.date.today().isoformat()} — the flow set up\n\n"
                           "**State.** Nothing is in flight; the records are empty.\n", encoding="utf-8")
        written.append(rel(cfg, cfg.log))
    cfg.index.write_text(render_index(cfg, load_all(cfg)), encoding="utf-8")
    written.append(rel(cfg, cfg.index))
    return written


# --- selftest ----------------------------------------------------------------

SELFTEST_TOML = """
[paths]
records = "research"
index = "research/INDEX.md"
archive = "research/archive"
[evidence]
forms = ["formal", "statistical", "peer-reviewed", "stated", "reference", "benchmark"]
probes = "probes/README.md"
[evidence.resolvers]
formal = ["{python}", "resolver.py"]
[prefixes]
idea = "idea"
question = "question"
task = "task"
finding = "finding"
goal = "goal"
direction = "direction"
id_width = 4
[hand]
root = 2
author = 0
"""

# A resolver the selftest binds in place of `formal resolve --protocol`: it reads the manifest `decls.txt` and answers in the
# protocol, `resolver.mode` making it misbehave (`exit1`, `raise`, `say`, `nojson`, `v2`, `skip`) and `resolver.log` counting what it was asked.
SELFTEST_RESOLVER = """import json, sys
from pathlib import Path
mode = Path("resolver.mode").read_text().strip() if Path("resolver.mode").exists() else ""
if mode == "exit1":
    sys.exit(1)
if mode == "raise":
    raise ValueError("boom")
if mode == "say":
    print("first line")
    print("COULD NOT CHECK: no lake")
    sys.exit(1)
if mode == "nojson":
    print("hello")
    sys.exit(0)
req = json.load(sys.stdin)
with open("resolver.log", "a") as log:
    log.write(json.dumps(req["items"]) + "\\n")
rows = [l.split() for l in Path("decls.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
mods = {r[1] for r in rows if r[0] == "module"}
decls = {(r[0], r[1]) for r in rows if len(r) == 2 and r[0] != "module"} | {(r[1], r[2]) for r in rows if len(r) == 3 and r[0] in ("private", "field")}
items = {}
for t in req["items"]:
    path, _, name = t.partition("#")
    module = path[:-5].replace("/", ".")
    if not path.endswith(".lean"):
        items[t] = {"ok": False, "why": "formal takes a declaration (Path.lean#name) or a whole module (Path.lean)"}
    elif not name:
        items[t] = {"ok": True} if module in mods else {"ok": False, "why": "module " + module + " is not in the manifest"}
    elif any(m == module and (n == name or n.endswith("." + name)) for m, n in decls):
        items[t] = {"ok": True}
    else:
        items[t] = {"ok": False, "why": "`" + name + "` is not in the manifest"}
if mode == "skip":
    items.popitem()
print(json.dumps({"protocol": 2 if mode == "v2" else 1, "items": items}))
"""

SOURCE = Path(__file__).read_text(encoding="utf-8")


def selftest():
    """The selftest, under the linter's stand-in, which is left off however the run ends."""
    try:
        return _selftest()
    finally:
        _MDLINT_STANDIN[0] = False


def _selftest():
    failures = []
    _MDLINT_STANDIN[0] = True  # the linter's stand-in, but in the cases that test linting (they say so, and are skipped where markdownlint is not on PATH)

    def expect(name, cond):
        print(f"  {'ok ' if cond else 'BAD'} {name}")
        if not cond:
            failures.append(name)

    def minted(argv, bare=False):
        """A mint of an idea, a question, a task or a finding carries a summary of its own, which the kit refuses it without:
        the cases that plant the lack say `bare`."""
        return argv + ["--summary", f"an explanation of {argv[1]}"] if argv and argv[0] in NEEDS_SUMMARY and "--summary" not in argv and not bare else argv

    def dispatched(c, argv, **kw):
        """`dispatch` with a mint given the summary it is refused without (`minted`)."""
        return dispatch(c, minted(argv), **kw)

    def text_of(c, argv, day=None):
        """What a command prints to a person (not the JSON page), as a string, on `day` where one is given."""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            dispatch(c, minted(argv), today=day or today, as_json=False, quiet=False)
        return buf.getvalue()

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "flow.toml").write_text(SELFTEST_TOML.replace("{python}", json.dumps(sys.executable)[1:-1]))
        (root / "resolver.py").write_text(SELFTEST_RESOLVER)
        (root / "decls.txt").write_text("module Lib.Foo 1\nmodule Lib.Bar 1\nLib.Foo lemma_L\nLib.Bar lemma_B\nprivate Lib.Foo helper\nuses Lib.Bar lemma_B lemma_L\n")
        (root / "lean" / "Lib").mkdir(parents=True)
        (root / "lean" / "Lib" / "Foo.lean").write_text("theorem lemma_L : True := trivial\n")
        (root / "lean" / "Lib" / "Bar.lean").write_text("theorem lemma_B : True := trivial\n")
        (root / "papers").mkdir()
        (root / "papers" / "alpha.md").write_text("# Alpha\n\n**Theorem 2.1.** Something.\n\n| ID | Claim |\n|---|---|\n| FV-1 | the claim |\n")
        (root / "probes").mkdir()
        (root / "probes" / "p.py").write_text("print('ok')\n")
        (root / "probes" / "README.md").write_text("| file | claim |\n|---|---|\n| `p.py` | it |\n")
        (root / "results").mkdir()
        (root / "results" / "bench.md").write_text("# Bench\n\n| ID | rate |\n|---|---|\n| BR-1 | 0.9 |\n")
        (root / "research").mkdir()
        (root / "res.md").write_text("It is done.\n")
        res = str(root / "res.md")
        cfg = Config(root)
        today = "2026-09-25"
        expect("formal evidence is resolved by the resolver flow.toml binds, and the flow reads no manifest: the answer is the resolver's",
               cfg.resolvers["formal"] == ([sys.executable, "resolver.py"], "flow.toml's [evidence.resolvers]") and cfg.resolved == ("formal",)
               and resolve_evidence(cfg, "formal:Lib/Bar.lean#lemma_B", {}) is None
               and resolve_evidence(cfg, "formal:Lib/Bar.lean#lemma_L", {}) == "`lemma_L` is not in the manifest")

        def run(argv, ok=True, bare=False):
            rc, payload = dispatch(cfg, minted(argv, bare), today=today, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        new = lambda argv: run(argv)["created"][0]
        ids = lambda argv: [r["id"] for r in run(argv)["records"]]
        noticed = lambda p, id_: [x["id"] for n in p["notices"] if n["id"] == id_ for x in n["refers"]]
        (root / "bridge.md").write_text("The bridge between A and B.\n")
        d = new(["direction", "Bridge", "--body", str(root / "bridge.md")])
        expect("a direction is a record, open, the owner's words its body",
               load_all(cfg)[d]["state"] == "open" and load_all(cfg)[d].body == "The bridge between A and B.\n")
        idea = new(["idea", "an idea", "--source", "test"])
        (root / "answer.md").write_text("A finite counterexample answers it.\n")
        p = run(["question", "Does A imply B?", "--ref", idea, "--serves", d, "--body", str(root / "answer.md")])
        q = p["created"][0]
        recs = load_all(cfg)
        expect("a question minted --ref IDEA names the idea in its references and is listed in the idea's consumed_by, the idea open still and "
               "reported as changed beside the question; it serves what --serves names, is open, checked today, and its body says what counts as an answer",
               recs[q]["references"] == [idea] and recs[idea]["state"] == "open" and recs[idea]["consumed_by"] == [q]
               and recs[q]["serves"] == [d] and recs[q]["state"] == "open" and recs[q]["checked"] == today and p["changed"] == [idea]
               and "counterexample" in recs[q].body and not p["notices"])
        # the title and the summary: each held to its limit, a summary asked of four kinds and of no more, one line each
        files = lambda: sorted(x.name for x in (root / "research").rglob("*.md"))
        was = files()
        p = run(["idea", "t" * 101], ok=False)
        expect("planted: a title over its limit is refused with its length, the limit and where the rest goes, the summary",
               "101 characters" in p["problems"][0]["msg"] and "100" in p["problems"][0]["msg"] and "goes in the summary" in p["problems"][0]["msg"])
        p = run(["question", "Q", "--summary", "s" * 501], ok=False)
        expect("planted: a summary over its limit is refused with its length, the limit and where the rest goes, the body",
               "501 characters" in p["problems"][0]["msg"] and "500" in p["problems"][0]["msg"] and "goes in the body" in p["problems"][0]["msg"])
        p = run(["idea", "t", "--summary", "two\nlines"], ok=False)
        expect("planted: a newline in a summary is refused", "one line" in p["problems"][0]["msg"] and "newline" in p["problems"][0]["msg"])
        run(["idea", "t", "--summary", "   "], ok=False)  # a summary of nothing is no summary
        run(["idea", "   ", "--summary", "s"], ok=False)  # a title is never empty
        for bare in (["idea", "t"], ["question", "Q"], ["task", "T"], ["finding", "F", "--evidence", "stated:papers/alpha.md#FV-1"]):
            p = run(bare, ok=False, bare=True)
            expect(f"planted: a mint of {kind_word(bare[0])} with no summary is refused", "needs a summary" in p["problems"][0]["msg"])
        expect("a refused mint writes no file", files() == was)
        expect("a goal and a direction may have no summary", load_all(cfg)[d]["summary"] is None)
        p = run(["idea", "x" * 100, "--summary", "s" * 500])
        expect("a title of exactly its limit and a summary of exactly its limit are written, the summary one line of the file",
               p["created"][0] in load_all(cfg) and load_all(cfg)[p["created"][0]]["summary"] == "s" * 500
               and f"\nsummary: {'s' * 500}\n" in render(load_all(cfg)[p["created"][0]].fm, ""))
        run(["remove", p["created"][0], "--reason", "only for the limits"])
        fresh = new(["idea", "a fresh idea"])
        p = run(["consume", fresh], ok=False)
        expect("consume refuses a fresh idea, an idea that produced nothing being removed with a reason",
               "lists no card in consumed_by" in p["problems"][0]["msg"] and f"flow remove {fresh} --reason R" in p["problems"][0]["msg"]
               and load_all(cfg)[fresh]["state"] == "open")
        run(["remove", fresh, "--reason", "only for the refusal"])
        p = run(["question", "S", "--serves", fresh], ok=False)
        expect("a refusal names the kind with its article", f"{fresh} is an idea:" in p["problems"][0]["msg"])
        run(["question", "S", "--serves", "direction-0099"], ok=False)  # no such record
        run(["question", "S", "--serves", idea], ok=False)  # an idea is no goal or direction
        run(["question", "S", "--ref", "idea-0099"], ok=False)  # no such record
        run(["question", "S", "--ref", idea, "--ref", idea], ok=False)  # named twice
        t1 = new(["task", "prove L", "--ref", q, "--tag", "research"])
        t2 = new(["task", "design the route", "--ref", q, "--tag", "research"])
        sq = new(["question", "sub question", "--ref", q])
        recs = load_all(cfg)
        expect("a task and a sub-question minted from a question name it in their references, and the question is left as it was",
               recs[t1]["references"] == [q] and recs[sq]["references"] == [q] and recs[t1]["tags"] == ["research"]
               and recs[q]["state"] == "open" and recs[t1]["state"] == "open" and card_standing(cfg, recs, recs[t1], today) == ["ready"]
               and not {"kind", "rider", "dod"} & set(recs[t1].fm))
        run(["draw", t1, "--owner", "root"])
        run(["draw", t2, "--owner", "root"])
        t3 = new(["task", "third", "--ref", sq])
        run(["draw", t3, "--owner", "root"], ok=False)  # hand full
        run(["return", t2, "--note", "later"])
        p = run(["return", t3, "--note", "never held"], ok=False)
        expect("return on a card in no hand says it is in its deck already, whatever the kind, and gives no advice to draw it",
               "is in the common deck already, in no hand: there is nothing to return" in p["problems"][0]["msg"] and "draw" not in p["problems"][0]["msg"])
        tree = lambda: {x: x.read_text(encoding="utf-8") for x in sorted((root / "research").rglob("*.md"))}
        before = tree()
        run(["make", t1, "--resolution", "missing.md"], ok=False)
        (root / "empty.md").write_text("\n")
        p = run(["make", t1, "--resolution", str(root / "empty.md")], ok=False)
        expect("make refuses an empty resolution, and a refused make leaves the tree as it was",
               "is empty" in p["problems"][0]["msg"] and tree() == before)
        p = run(["make", t1, "--resolution", res])
        recs = load_all(cfg)
        expect("a made task is archived, its owner and its drawn date cleared, its started date kept, its resolution in the body, and nothing minted",
               "research/archive/" in p["records"][-1]["path"] and recs[t1]["owner"] is None and recs[t1]["drawn"] is None and recs[t1]["started"] == today
               and recs[t1].body.rstrip().endswith(f"{today} — resolution:\n\nIt is done.") and p["created"] == [])
        run(["make", t1, "--resolution", res], ok=False)  # done already
        p = run(["finding", "L holds", "--evidence", "formal:Lib/Foo.lean#lemma_L", "stated:papers/alpha.md#FV-1", "--ref", t1])
        f = p["created"][0]
        expect("a finding stands, lives under findings/, references the task it came from, and its trust is the forms it carries",
               "research/findings/" in p["records"][0]["path"] and load_all(cfg)[f]["references"] == [t1] and load_all(cfg)[f]["state"] == "standing"
               and not {"question", "status", "paper", "depends_on"} & set(load_all(cfg)[f].fm) and p["records"][0]["forms"] == "formal, stated")
        run(["draw", t2, "--owner", "root"])
        (root / "wall.md").write_text("The route hits a wall.\n")
        p = run(["abort", t2, "--reason", "wall", "--resolution", str(root / "wall.md")])
        body = Path(root / p["records"][-1]["path"]).read_text(encoding="utf-8")
        expect("a resolution is appended under its date, and the task's notes stay",
               "returned: later" in body and body.rstrip().endswith(f"{today} — resolution:\n\nThe route hits a wall."))
        recs = load_all(cfg)
        expect("an aborted task carries its state and its dated reason in closed",
               recs[t2]["state"] == "aborted" and recs[t2]["closed"] == {"date": today, "reason": "wall"})
        fr = new(["finding", "the route fails", "--evidence", "statistical:probes/p.py", "--ref", t2, "--tag", "refuted"])
        for had in ("", "A note.\n"):  # a resolution opening with a heading, on an empty body and after a note
            r = type("R", (), {"body": had})()
            append_note(r, today, "resolution:", "\n## Result\n\nIt is done.\n\n")
            expect("a resolution file's text is set apart from its dated line by one blank line" + (", after a note" if had else ", on an empty body"),
                   render({"id": "task-0001"}, r.body).endswith(f"---\n\n{had and had + chr(10)}{today} — resolution:\n\n## Result\n\nIt is done.\n"))
        # a question's closing is its own act: a ready task that names it holds nothing back, and the notice names who refers to it
        p = run(["finding", "B follows from L", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "--ref", t1, "--answers", q])
        fa = p["created"][0]
        recs = load_all(cfg)
        expect("a finding minted --answers Q closes Q answered by it, an open sub-question and its task notwithstanding",
               recs[q]["state"] == "answered" and recs[q]["answered_by"] == fa and p["changed"] == [q] and recs[sq]["state"] == "open")
        expect("the notice names every record referring to the closed question, each with its state, a closed one among them, "
               "never the finding the same command minted, and never the idea listing it in consumed_by, a question answered being a natural end",
               set(noticed(p, q)) == {t1, t2, sq} and {"id": t2, "state": "aborted"} in p["notices"][0]["refers"] and fa not in noticed(p, q))
        txt = text_of(cfg, ["note", q, "--body", res])
        expect("a note changes no state and prints no notice", "may need a follow-up" not in txt)
        p = run(["finding", "a second answer", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "--answers", q], ok=False)
        expect("a question answered already is reopened first, the refusal says", f"`flow reopen {q} --reason R` first" in p["problems"][0]["msg"])
        p = run(["finding", "a corollary", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "--ref", q])
        fc = p["created"][0]
        expect("a finding the answering produced references the question", load_all(cfg)[fc]["references"] == [q])
        # evidence is added: the trust raised, a proof formalized (an item whose file is gone is swapped or retired, below)
        run(["evidence", fa, "stated:papers/alpha.md#Theorem 2.1"], ok=False)  # there already
        run(["evidence", fa, "formal:Lib/Foo.lean#nope"], ok=False)
        p = run(["evidence", fa, "formal:Lib/Foo.lean#lemma_L"])
        expect("evidence appends an item it resolves, and the finding's forms grow with it",
               load_all(cfg)[fa]["evidence"] == ["stated:papers/alpha.md#Theorem 2.1", "formal:Lib/Foo.lean#lemma_L"] and p["records"][0]["forms"] == "formal, stated")
        expect("find --form lists the findings carrying a form",
               fa in ids(["find", "--form", "formal"]) and fc in ids(["find", "--form", "stated"]) and f not in ids(["find", "--form", "statistical"]))
        expect("find --form F --form G lists the findings carrying both, and --only those carrying no other",
               fa in ids(["find", "--form", "formal", "--form", "stated"]) and fc not in ids(["find", "--form", "formal", "--form", "stated"])
               and fc in ids(["find", "--form", "stated", "--only"]) and fa not in ids(["find", "--form", "stated", "--only"])
               and fa in ids(["find", "--form", "stated", "--form", "formal", "--only"]) and fa not in ids(["find", "--form", "formal", "--only"]))
        run(["find", "--only"], ok=False)  # --only holds the forms of --form
        qk = new(["question", "Is A true?", "--tag", "conjecture"])
        expect("a conjecture is a question tagged conjecture, found by the tag; a question may stand alone",
               ids(["find", "--tag", "conjecture"]) == [qk] and load_all(cfg)[qk]["references"] == [] and "kind" not in load_all(cfg)[qk].fm)
        run(["remove", qk, "--reason", "only for the find"])
        # an item whose file a later change deleted is swapped or retired, the note keeping what it was
        run(["evidence", fc, "formal:Lib/Foo.lean#lemma_L"])
        run(["evidence", fc, "--replace", "formal:Lib/Foo.lean#lemma_L", "statistical:probes/nothing.py"], ok=False)  # the new one resolved
        run(["evidence", fc, "--replace", "formal:Lib/Foo.lean#lemma_Z", "statistical:probes/p.py"], ok=False)  # not among the items
        run(["evidence", fc, "--replace", "formal:Lib/Foo.lean#lemma_L", "stated:papers/alpha.md#Theorem 2.1"], ok=False)  # there already
        run(["evidence", fc, "stated:papers/alpha.md#Theorem 2.1", "--retire", "formal:Lib/Foo.lean#lemma_L", "--reason", "r"], ok=False)  # one way at a time
        p = run(["evidence", fc, "--replace", "formal:Lib/Foo.lean#lemma_L", "statistical:probes/p.py"])
        expect("evidence --replace swaps the item in place and notes it in the body",
               load_all(cfg)[fc]["evidence"] == ["stated:papers/alpha.md#Theorem 2.1", "statistical:probes/p.py"]
               and f"{today} — evidence `formal:Lib/Foo.lean#lemma_L` replaced by `statistical:probes/p.py`" in load_all(cfg)[fc].body
               and not p["notices"])
        run(["evidence", fc, "--retire", "statistical:probes/p.py"], ok=False)  # no reason
        run(["evidence", fc, "--reason", "gone"], ok=False)  # a reason alone
        run(["evidence", fc, "--retire", "statistical:probes/q.py", "--reason", "gone"], ok=False)  # not among the items
        run(["evidence", fc, "--retire", "statistical:probes/p.py", "--reason", "the probe was deleted"])
        expect("evidence --retire removes the item and notes the reason in the body",
               load_all(cfg)[fc]["evidence"] == ["stated:papers/alpha.md#Theorem 2.1"]
               and f"{today} — evidence `statistical:probes/p.py` retired: the probe was deleted" in load_all(cfg)[fc].body)
        run(["evidence", fc, "--retire", "stated:papers/alpha.md#Theorem 2.1", "--reason", "gone"], ok=False)  # the last item: V6
        # a hand-edited finding may hold an item twice: one occurrence is acted on, and the last one is never retired
        twice = load_all(cfg)[fc]
        twice.fm["evidence"] = ["stated:papers/alpha.md#Theorem 2.1"] * 2
        twice.path.write_text(render(twice.fm, twice.body), encoding="utf-8")
        run(["evidence", fc, "--retire", "stated:papers/alpha.md#Theorem 2.1", "--reason", "r"])
        expect("evidence --retire of an item held twice removes one occurrence and leaves the other",
               load_all(cfg)[fc]["evidence"] == ["stated:papers/alpha.md#Theorem 2.1"])
        run(["evidence", fc, "--retire", "stated:papers/alpha.md#Theorem 2.1", "--reason", "r"], ok=False)  # the one left: V6
        twice = load_all(cfg)[fc]
        twice.fm["evidence"] = ["stated:papers/alpha.md#Theorem 2.1"] * 2
        twice.path.write_text(render(twice.fm, twice.body), encoding="utf-8")
        run(["evidence", fc, "--replace", "stated:papers/alpha.md#Theorem 2.1", "statistical:probes/p.py"])
        expect("evidence --replace of an item held twice swaps one occurrence only",
               load_all(cfg)[fc]["evidence"] == ["statistical:probes/p.py", "stated:papers/alpha.md#Theorem 2.1"])
        run(["evidence", fc, "--retire", "statistical:probes/p.py", "--reason", "back to the one item"])
        run(["remove", t3, "--reason", "not needed"])
        i2 = new(["idea", "a second idea"])
        q3 = new(["question", "Q2", "--ref", i2])
        run(["consume", i2])
        run(["rank", q3, "1"])
        run(["set", q3, "title", "Q2, put sharper", "--note", "the owner's words"])
        recs = load_all(cfg)
        expect("a title set keeps what it read in the body, dated, with the words given for the change",
               recs[q3]["title"] == "Q2, put sharper" and f"{today} — title set; it read: `Q2`. the owner's words" in recs[q3].body)
        was = recs[q3]["summary"]
        run(["set", q3, "summary", "Q2, asked more sharply, to decide the branch.", "--note", "the owner's words"])
        recs = load_all(cfg)
        expect("a summary set keeps nothing of what it read, and --note appends `summary set: N`",
               recs[q3]["summary"] == "Q2, asked more sharply, to decide the branch." and was not in recs[q3].body
               and f"{today} — summary set: the owner's words" in recs[q3].body and "summary set; it read" not in recs[q3].body)
        run(["set", q3, "summary", "none"])
        expect("`none` clears a summary", load_all(cfg)[q3]["summary"] is None)
        run(["set", q3, "title", "none"], ok=False)  # a title is never empty
        run(["set", q3, "title", "   "], ok=False)
        run(["set", q3, "title", "x" * 101], ok=False)
        run(["set", q3, "summary", "x" * 501], ok=False)
        run(["set", q3, "summary", "two\nlines"], ok=False)
        run(["set", q3, "summary", "a summary", "--to-summary"], ok=False)  # --to-summary goes with a title set
        run(["set", q3, "title", "Q2, put sharper still", "--to-summary"])
        recs = load_all(cfg)
        expect("`set ID title NEW --to-summary` makes what the title read the summary and writes no note of it",
               recs[q3]["title"] == "Q2, put sharper still" and recs[q3]["summary"] == "Q2, put sharper"
               and recs[q3].body.count("title set; it read") == 1)
        before = tree()
        p = run(["set", q3, "title", "Q2, once more", "--to-summary"], ok=False)
        expect("--to-summary is refused where the record has a summary, and a refused set leaves the tree as it was",
               "has a summary already" in p["problems"][0]["msg"] and tree() == before)
        run(["set", q3, "summary", "none"])
        wide = load_all(cfg)[q3]
        wide.fm["title"] = "w" * 501  # a title of an older model's, over the summary's limit: written by hand
        wide.path.write_text(render(wide.fm, wide.body), encoding="utf-8")
        p = run(["set", q3, "title", "Q2, short", "--to-summary"], ok=False)
        expect("--to-summary is refused where what the title read is over the summary's limit",
               "501 characters" in p["problems"][0]["msg"] and "500" in p["problems"][0]["msg"] and load_all(cfg)[q3]["summary"] is None)
        run(["set", q3, "title", "Q2, put sharper"])
        for old_title, span in (("Read <word> as the tag", "`Read <word> as the tag`"),
                                ("Run `make test`. Then `make lint` passes", "``Run `make test`. Then `make lint` passes``"),
                                ("Ends with a tick `x`", "`` Ends with a tick `x` ``"),
                                ("Quote a whole sentence. Then another one", "`Quote a whole sentence. Then another one`")):
            run(["set", q3, "title", old_title])
            run(["set", q3, "title", "Q2, put sharper", "--note", "reworded"])
            body_ = load_all(cfg)[q3].body
            expect(f"planted: a title set writes what it read in a code span ({span}), the fence one longer than the longest run, padded at a tick; "
                   "the write passes the linter and the reflow leaves it on one line",
                   f"title set; it read: {span}. reworded" in body_ and not reflow_misses(cfg, body_))
        for gone in ("criterion", "kill", "rider", "serves", "kind", "depends_on", "horizon", "dod", "why_now"):
            p = run(["set", q3, gone, "x"], ok=False)
            expect(f"set refuses {gone}, a field no longer, and says the way it goes now", "`flow " in p["problems"][0]["msg"])
        run(["set", q3, "size", "huge"], ok=False)  # not a size
        run(["set", q3, "state", "answered"], ok=False)  # a transition's field
        q4 = new(["question", "Q to park", "--ref", new(["idea", "an idea to park"])])
        run(["rank", q4, "2"])
        was = load_all(cfg)[q4]["checked"]
        p = run(["park", q4, "--reason", "waiting"], ok=False)
        refusal = ("park takes --revival: what would bring the card back; where that is the person's word, "
                   "--revival \"on the owner's word\" --tag revival-owner")
        expect("a park with no --revival is refused in the script's own words, the question left as it was, not by the parser",
               p["problems"][0]["msg"] == refusal and load_all(cfg)[q4]["parked"] is None and load_all(cfg)[q4]["checked"] == was)
        p = run(["park", q4, "--reason", "waiting", "--revival", "   "], ok=False)
        expect("a park with a blank --revival is refused the same way", p["problems"][0]["msg"] == refusal and load_all(cfg)[q4]["parked"] is None)
        rc, _ = dispatched(cfg, ["park", q4, "--reason", "waiting", "--revival", "the data lands"], today="2026-09-26", as_json=True, quiet=True)
        expect("park on a question refreshes its checked date, a judgment about one record", rc == 0 and load_all(cfg)[q4]["checked"] == "2026-09-26" != was)
        raw = load_all(cfg)[q4]
        raw.fm.update({"checked": today, "parked": {**raw["parked"], "date": today}})
        raw.path.write_text(render(raw.fm, raw.body), encoding="utf-8")
        p = run(["park", q4, "--reason", "waiting", "--revival", "the data lands"], ok=False)  # the reason and the revival as they stand
        expect("a restate with the reason and the revival as they stand is refused as nothing to change", "nothing to change" in p["problems"][0]["msg"])
        p = run(["park", q4, "--reason", "waiting longer"], ok=False)
        expect("a restate with no --revival is refused too: none clears a revival by omission",
               p["problems"][0]["msg"] == refusal and load_all(cfg)[q4]["parked"]["revival"] == "the data lands")
        rc, _ = dispatched(cfg, ["park", q4, "--reason", "waiting longer", "--revival", "when the data lands"], today="2026-09-27", as_json=True, quiet=True)
        raw = load_all(cfg)[q4]
        expect("park on a card parked already restates it: the reason and the revival replaced, the parking date kept, one dated note saying what they read, "
               "and the question's checked set to the day",
               rc == 0 and raw["parked"] == {"date": today, "reason": "waiting longer", "revival": "when the data lands"} and raw["checked"] == "2026-09-27"
               and raw.body.rstrip().endswith("2026-09-27 — park restated; the reason read: waiting; the revival read: the data lands"))
        rc, _ = dispatched(cfg, ["park", q4, "--reason", "waiting longer", "--revival", "when it lands"], today=today, as_json=True, quiet=True)
        expect("a second restate notes what the first one set, the note kept in order",
               rc == 0 and load_all(cfg)[q4].body.rstrip().endswith(f"{today} — park restated; the reason read: waiting longer; the revival read: when the data lands")
               and load_all(cfg)[q4].body.count("park restated") == 2)
        txt = text_of(cfg, ["park", q4, "--reason", "waiting", "--revival", "when it lands"])
        expect("a restate's line is a park's, with the kept date: `changed ID (open, parked since DATE; path) — Title`, then the index",
               txt.startswith(f"changed {q4} (open, parked since {today}; ") and txt.rstrip().endswith("index refreshed: " + rel(cfg, cfg.index)) and f" — Q to park\n" in txt)
        txt = text_of(cfg, ["find", "--parked"])
        expect("a list keeps the bare word: `flow find` shows `parked` with no date", f"{q4} | open (parked) | Q to park" in txt and "since" not in txt)
        run(["block", q4, "--on", q3, "--reason", "needs its answer"])
        run(["block", q4, "--on", "the release", "--reason", "again"], ok=False)  # blocked already, q3 open
        run(["block", q3, "--on", f, "--reason", "r"], ok=False)  # a finding is waited on by nothing
        run(["block", q3, "--on", q3, "--reason", "r"], ok=False)  # itself
        p = run(["block", q3, "--on", q, "--reason", "r"], ok=False)  # answered: it would never hold
        expect("a block on a record already settled is refused: it would never hold", "would never hold" in p["problems"][0]["msg"])
        run(["block", q3, "--on", today, "--reason", "r"], ok=False)  # a date not after today
        p = run(["block", q3, "--on", "2026-02-30", "--reason", "r"], ok=False)  # of the shape of a date, and no day of the calendar
        expect("a block on an item of the shape YYYY-MM-DD that is no day of the calendar is refused, not read as words",
               "is no day of the calendar" in p["problems"][0]["msg"] and load_all(cfg)[q3]["blocked_by"] is None)
        run(["block", q3, "--on", "the release of 2026-02-30", "--reason", "r"])  # words that merely contain a date stay words
        run(["unblock", q3])
        tz = new(["task", "a task to tag and note"])
        for verb in (["park", q3], ["block", q3, "--on", "the release"], ["remove", tz], ["abort", t1], ["reopen", q]):
            run(verb + ["--reason", "  "], ok=False)  # a reason is words, refused here and not left to V15
        for verb in (["park", q3], ["remove", tz], ["reopen", q]):
            p = run(verb + ["--reason", "REASON"], ok=False)  # the placeholder of the printed forms
            expect(f"{verb[0]} refuses `--reason REASON` as the placeholder", "placeholder" in p["problems"][0]["msg"])
            expect(f"{verb[0]} refuses `--reason REASON` with exit 2", dispatch(cfg, minted(verb + ["--reason", "REASON"], False), today=today, as_json=True, quiet=True)[0] == 2)
        run(["block", q3, "--on", "the release", "--reason", "REASON given by the owner"])  # words that merely contain the placeholder stay a reason
        run(["unblock", q3])
        # a record's tags changed after its mint, and a body appended to without its file name
        run(["tag", tz, "+upkeep"])
        run(["tag", tz, "+chore", "-upkeep", "+chore"])
        expect("tag adds and removes, the other tags kept in their order", load_all(cfg)[tz]["tags"] == ["chore"])
        for bad in ([], ["-upkeep"], ["+a", "-a"], ["chore"], ["+"], ["+chore"]):
            run(["tag", tz] + bad, ok=False)  # nothing, a tag it lacks, both ways, no sign, no word, there already
        (root / "note.md").write_text("A remark on it.\nIt has two sentences.\n")
        run(["note", tz, "--body", str(root / "note.md")])
        expect("note appends a file's text to the body under the date", load_all(cfg)[tz].body.endswith(f"{today} — note:\n\nA remark on it.\nIt has two sentences.\n"))
        (root / "note.md").write_text("\n")
        run(["note", tz, "--body", str(root / "note.md")], ok=False)  # an empty note
        # `-` reads a body from the standard input, so a one-off body needs no scratch file
        with contextlib.redirect_stdout(io.StringIO()):
            saved_in, sys.stdin = sys.stdin, io.StringIO("Read from the standard input.\n")
            try:
                run(["note", tz, "--body", "-"])
                sys.stdin = io.StringIO("An idea's body from a pipe.\n")
                piped = new(["idea", "an idea with a piped body", "--body", "-"])
            finally:
                sys.stdin = saved_in
        expect("--body - reads the body from the standard input, a note's and a mint's",
               load_all(cfg)[tz].body.endswith("note:\n\nRead from the standard input.\n")
               and "An idea's body from a pipe." in load_all(cfg)[piped].body)
        run(["idea", "an idea whose body is words", "--body", "words, not a file"], ok=False)
        expect("every --body that reads a file says FILE in its help, and `-`",
               all(act.metavar == "FILE" and "-" in (act.help or "") for sub in build_parser()._subparsers._group_actions[0].choices.values()
                   for act in sub._actions if "--body" in act.option_strings or "--resolution" in act.option_strings))
        mints = [sub for name, sub in build_parser()._subparsers._group_actions[0].choices.items()
                 if name in ("idea", "question", "task", "finding", "goal", "direction")]
        expect("every mint's help names the title's and the summary's limits, the defaults and where flow.toml sets another",
               len(mints) == 6 and all(f"{TITLE_MAX} characters" in act.help and "title_max" in act.help
                                       for sub in mints for act in sub._actions if act.dest == "title")
               and all(f"{SUMMARY_MAX} characters" in act.help and "summary_max" in act.help
                       for sub in mints for act in sub._actions if "--summary" in act.option_strings))
        # the references after a mint: added and removed, any record in any state, with tag's refusals
        run(["ref", tz, "+" + q])
        for bad in ([], ["+" + q], ["-" + q3], ["+" + tz], ["+idea-0999"], ["+" + q3, "-" + q3], [q3]):
            run(["ref", tz] + bad, ok=False)  # nothing, held, not held, itself, no such record, both ways, no sign
        run(["ref", tz, "+" + q3, "-" + q])
        p = run(["ref", q3, "-" + i2], ok=False)
        expect("ref adds and removes references, and refuses to remove the last card a consumed idea lists, with the way out",
               load_all(cfg)[tz]["references"] == [q3] and f"{i2} is consumed and {q3} is the last card it lists: `flow reopen {i2} --reason R` first"
               in p["problems"][0]["msg"] and load_all(cfg)[i2]["consumed_by"] == [q3])
        p = run(["ref", tz, "+" + i2])
        expect("ref +IDEA lists the record in the idea's consumed_by, a consumed idea's as an open one's, and reports both records changed",
               load_all(cfg)[i2]["consumed_by"] == [q3, tz] and load_all(cfg)[i2]["state"] == "consumed" and p["changed"] == [tz, i2])
        p = run(["ref", q3, "-" + i2])
        expect("ref -IDEA removes the record from the idea's consumed_by, a consumed idea keeping one card at least",
               load_all(cfg)[i2]["consumed_by"] == [tz] and load_all(cfg)[q3]["references"] == [] and p["changed"] == [q3, i2])
        run(["ref", tz, "-" + i2], ok=False)  # the last card of a consumed idea
        run(["ref", q3, "+" + i2])
        run(["ref", tz, "-" + i2])
        expect("the mirror holds whatever the idea's state: a card added to a consumed idea is listed, one removed is not",
               load_all(cfg)[i2]["consumed_by"] == [q3] and load_all(cfg)[tz]["references"] == [q3])
        run(["ref", tz, "-" + q3])
        # a block on several things, a record, a date written alone and words holding a date, each told apart exactly
        run(["block", tz, "--on", q3, "--on", q3, "--reason", "r"], ok=False)  # one thing twice
        run(["block", tz, "--on", q3, "--on", f, "--reason", "r"], ok=False)  # a finding among them
        run(["block", tz, "--on", q3, "--on", "2026-10-01", "--on", "the release of 2026-10-01", "--reason", "needs all three"])
        recs = load_all(cfg)
        p = run(["show", q3])
        expect("a block keeps a list, each record among them a back-reference, found by --refers, the index's wait naming all",
               recs[tz]["blocked_by"]["on"] == [q3, "2026-10-01", "the release of 2026-10-01"]
               and tz in [x["id"] for x in p["backlinks"].get("blocked_by", [])] and tz in ids(["find", "--refers", q3])
               and f"blocked on {q3}, 2026-10-01, the release of 2026-10-01" in cfg.index.read_text(encoding="utf-8"))
        expect("an item is a record by an id's shape, a date written alone and a day of the calendar, else words",
               [blocker_kind(cfg, recs, x) for x in (q3, "task-0999", "2026-10-01", "2026-02-30", "the release of 2026-10-01")]
               == ["record", "record", "date", "words", "words"])
        p = run(["unblock", tz, "--on", "the release"], ok=False)
        expect("unblock --on takes an item as written, and names the items the block holds", "2026-10-01" in p["problems"][0]["msg"])
        run(["unblock", tz, "--on", "the release of 2026-10-01", "--note", "it is out"])
        recs = load_all(cfg)
        expect("unblock --on removes the one item, the note dated", recs[tz]["blocked_by"]["on"] == [q3, "2026-10-01"]
               and f"{today} — unblocked the release of 2026-10-01: it is out" in recs[tz].body)
        later = "2026-10-02"
        rc, pl = dispatched(cfg, ["draw", tz, "--owner", "root"], today=later, as_json=True, quiet=True)
        expect("blocked is calculated: a date reached holds no more, an open question still does",
               rc == 1 and f"blocked on {q3}" in pl["problems"][0]["msg"] and "2026-10-01" not in pl["problems"][0]["msg"]
               and tz in ids(["find", "--blocked"]) and blocked_now(cfg, recs, recs[tz], later) == [q3])
        run(["unblock", tz])
        run(["tag", tz, "-chore", "+decision"])
        decision = lambda: [x for x in dispatched(cfg, ["doctor"], today=today, as_json=True, quiet=True)[1]["problems"] if "kind: decision" in x["msg"]]
        had = decision()
        run(["park", tz, "--reason", "the owner's choice of route", "--revival", "on the owner's word", "--tag", "revival-owner"])
        expect("the doctor's decision line fires on a ready task tagged decision, and settles once it is parked", had and not decision())
        tags_of = lambda i: list(load_all(cfg)[i]["tags"])
        expect("a park with --tag adds the tag to the card in the same write; the script wrote no phrase of its own, the revival being the words given",
               tags_of(tz) == ["decision", "revival-owner"] and load_all(cfg)[tz]["parked"]["revival"] == "on the owner's word")
        p = run(["park", tz, "--reason", "the owner's choice of route", "--revival", "on the owner's word"])
        expect("a restate that does not give --tag revival-owner again removes it, says so, and the other tags stay; the note names the tag dropped",
               tags_of(tz) == ["decision"] and p["untagged"] == [{"id": tz, "tag": "revival-owner"}]
               and load_all(cfg)[tz].body.rstrip().endswith("park restated; the reason read: the owner's choice of route; the revival read: on the owner's word; tags dropped: revival-owner"))
        txt = text_of(cfg, ["park", tz, "--reason", "the owner's choice of route", "--revival", "on the owner's word", "--tag", "revival-owner", "--tag", "waits"])
        expect("a restate that only adds tags changes something, so it goes through; --tag is repeatable, the tags added in order",
               tags_of(tz) == ["decision", "revival-owner", "waits"] and "untagged" not in txt and f"changed {tz} (open, parked since {today}; " in txt)
        p = run(["park", tz, "--reason", "the owner's choice of route", "--revival", "on the owner's word", "--tag", "revival-owner", "--tag", "waits"], ok=False)
        expect("a restate with reason, revival and tags all as they were is refused", "nothing to change" in p["problems"][0]["msg"] and tags_of(tz) == ["decision", "revival-owner", "waits"])
        later = (dt.date.fromisoformat(today) + dt.timedelta(days=3)).isoformat()
        txt = text_of(cfg, ["park", tz, "--reason", "the route is still the owner's", "--revival", "on the owner's word"], day=later)
        expect("a restate on a later day shows the kept first date, and says in one line under it that the tag revival-owner was removed",
               txt.startswith(f"changed {tz} (open, parked since {today}; ") and "since " + later not in txt
               and f"untagged {tz} (revival-owner removed: the tag belongs to the parking) — a task to tag and note\n" in txt and txt.count("untagged") == 1
               and tags_of(tz) == ["decision", "waits"])
        txt = text_of(cfg, ["park", tz, "--reason", "the route is still the owner's", "--revival", "on the owner's word", "--tag", "revival-owner"], day=later)
        expect("a restate that gives --tag revival-owner again keeps it and says nothing of it",
               tags_of(tz) == ["decision", "waits", "revival-owner"] and "untagged" not in txt)
        txt = text_of(cfg, ["block", tz, "--on", "the release", "--reason", "r"])
        expect("a card parked and blocked reads `parked since DATE, blocked` in the changed line",
               f"changed {tz} (open, parked since {today}, blocked; " in txt)
        run(["unblock", tz])
        txt = text_of(cfg, ["unpark", tz])
        expect("unpark removes the tag revival-owner and says so in one line, under the changed line; the other tags stay, the park is cleared",
               tags_of(tz) == ["decision", "waits"] and load_all(cfg)[tz]["parked"] is None
               and f"untagged {tz} (revival-owner removed: the tag belongs to the parking) — a task to tag and note\n" in txt and txt.count("untagged") == 1)
        run(["park", tz, "--reason", "r", "--revival", "v"])
        p = run(["unpark", tz])
        expect("unpark of a card that carries no revival-owner says nothing of it, and --json has no `untagged`", "untagged" not in p and tags_of(tz) == ["decision", "waits"])
        run(["tag", tz, "-waits"])
        run(["tag", tz, "-decision"])
        stray = load_all(cfg)[tz].path.with_name(tz + "-a-guess.md")
        stray.write_text("A body written beside the record.\n")
        p = run(["check"], ok=False)
        expect("planted: a file named for a record that reads elsewhere → V0 naming the record's path",
               any(x["code"] == "V0" and f"{tz} is {rel(cfg, load_all(cfg, [])[tz].path)}" in x["msg"] and "stray" in x["msg"] for x in p["problems"]))
        stray.unlink()
        run(["remove", tz, "--reason", "it stood here to test tag and note"])
        recs = load_all(cfg)
        expect("a parked and blocked question keeps its rank and both waits", recs[q4]["rank"] == 2
               and recs[q4]["parked"]["reason"] == "waiting" and recs[q4]["blocked_by"] == {"date": today, "on": [q3], "reason": "needs its answer"})
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        expect("the index marks the waits on the ranked list and lists the waiting question apart, with no why-now, first move or rider",
               f"   waits: parked {today} — waiting" in idx and f"   waits: blocked on {q3} {today} — needs its answer" in idx
               and "## Parked or blocked questions" in idx and "why now" not in idx and "first move" not in idx and "Rider" not in idx)
        p = run(["check"])
        expect("check green on the happy path", not p["problems"])
        q5 = new(["question", "Q4"])
        t4 = new(["task", "t", "--ref", q5])
        run(["draw", t4, "--owner", "root"])
        run(["make", t4, "--resolution", res])
        expect("flow make stores the closing day: `closed` holds the date of the command and no reason, and the resolution note is dated the same day",
               load_all(cfg)[t4]["state"] == "done" and load_all(cfg)[t4]["closed"] == {"date": today} and f"{today} — resolution:" in load_all(cfg)[t4].body)
        for bad in ("formal:Lib/Foo.lean#nope", "formal:Lib/Bar.lean#lemma_L", "stated:Lib/Foo.lean#lemma_L", "formal:papers/alpha.md#Theorem 2.1",
                    "nonsense:papers/alpha.md#Theorem 2.1", "papers/alpha.md#Theorem 2.1", "statistical:results/nope.md",
                    "statistical:results/bench.md#BR-9", "benchmark:results/none.csv"):
            run(["finding", "bad", "--evidence", bad, "--ref", t4], ok=False)  # not in the manifest, another module, no document, no form, …
        run(["finding", "bad", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "stated:papers/alpha.md#Theorem 2.1", "--ref", t4], ok=False)  # twice
        p = run(["finding", "fine", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "statistical:results/bench.md#BR-1", "--evidence",
                 "benchmark:results/bench.md", "benchmark:the run of 2026-09", "reference:https://example.org/x", "--ref", t4, "--answers", q5])
        fb = p["created"][0]
        expect("a finding carries a result's row, a form of the project's and a link, its forms the words it carries; --evidence repeats",
               p["records"][0]["forms"] == "benchmark, reference, stated, statistical" and len(load_all(cfg)[fb]["evidence"]) == 5)
        # a composite finding: the parts in references, their evidence its own in the parts' order, each item once
        fshare = new(["finding", "a part sharing an item", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", t4])
        p = run(["finding", "the whole", "--compose", f, fb])
        fw = p["created"][0]
        expect("a composite of two findings names both in references and carries their evidence items in the parts' order",
               load_all(cfg)[fw]["references"] == [f, fb] and load_all(cfg)[fw]["evidence"] == load_all(cfg)[f]["evidence"] + load_all(cfg)[fb]["evidence"]
               and load_all(cfg)[fw]["state"] == "standing")
        p = run(["finding", "the whole, overlapping", "--compose", f, fshare, "--evidence", "stated:papers/alpha.md#FV-1", "reference:https://example.org/y", "--ref", t4])
        fo = p["created"][0]
        expect("a part's item shared by two parts is taken once, --evidence items follow, one a part holds is neither repeated nor refused, --ref comes first",
               load_all(cfg)[fo]["evidence"] == load_all(cfg)[f]["evidence"] + ["reference:https://example.org/y"]
               and load_all(cfg)[fo]["references"] == [t4, f, fshare])
        run(["finding", "the whole, twice", "--compose", f, fshare, "--evidence", "reference:https://example.org/y", "reference:https://example.org/y"], ok=False)  # an item twice is refused as before
        p = run(["finding", "one part", "--compose", f], ok=False)
        expect("--compose with one id is refused", "two findings or more" in p["problems"][0]["msg"])
        run(["finding", "the same part twice", "--compose", f, f], ok=False)
        fgone = new(["finding", "a claim to remove", "--evidence", "stated:papers/alpha.md#FV-1"])
        run(["remove", fgone, "--reason", "found false"])
        p = run(["finding", "with a removed part", "--compose", f, fgone], ok=False)
        expect("a part that is no standing finding is refused, named", fgone in p["problems"][0]["msg"])
        p = run(["finding", "with a task part", "--compose", f, t4], ok=False)
        expect("a part that is no finding is refused, named", t4 in p["problems"][0]["msg"])
        p = run(["finding", "no evidence"], ok=False)
        expect("a finding with neither --evidence nor --compose is refused", "--compose" in p["problems"][0]["msg"] and "--evidence" in p["problems"][0]["msg"])
        (root / "results" / "rates.md").write_text("# Rates\n\n## Measured rates (2026)\n\n```text\n## not a heading\n```\n\n"
                                                   "## Measured rates (2026)\n\n### `R4` and *friends* ##\n")
        run(["evidence", fb, "statistical:results/rates.md#measured-rates-2026", "statistical:results/rates.md#measured-rates-2026-1",
             "reference:results/rates.md#r4-and-friends"])
        expect("a heading's anchor resolves under statistical and reference, a repeated heading numbered as GitHub numbers it",
               "reference:results/rates.md#r4-and-friends" in load_all(cfg)[fb]["evidence"])
        p = run(["evidence", fb, "statistical:results/rates.md#not-a-heading"], ok=False)  # inside a code fence
        expect("an anchor that is no row, statement or heading is refused, the nearest heading named",
               "no row" in p["problems"][0]["msg"] and "#measured-rates-2026" not in p["problems"][0]["msg"])
        p = run(["evidence", fb, "stated:results/rates.md#measured-rate-2026"], ok=False)
        expect("a misspelt heading anchor names the nearest", "the nearest heading's anchor is #measured-rates-2026" in p["problems"][0]["msg"])
        run(["evidence", fb, "reference:results/rates.md#BR-1"], ok=False)  # a row's id, and no such row
        (root / "results" / "gh.md").write_text("---\ntitle: front matter\n---\nRates by\nround\n=====\n\n## _Friends_ and **foes**\n\n"
                                                "## Rates <small>(2026)</small> &amp; `snake_case` __init__\n\n- an item\n---\n")
        expect("a heading's anchor is GitHub's: `_` emphasis and an HTML tag dropped, an entity read, code and an "
               "intraword underscore kept, a setext heading seen, a front matter block and a list item none",
               heading_anchors((root / "results" / "gh.md").read_text()) == ["rates-by-round", "friends-and-foes", "rates-2026--snake_case-init"])
        run(["evidence", fb, "stated:results/gh.md#friends-and-foes", "stated:results/gh.md#rates-by-round"])
        for outside in (str(root / "results" / "rates.md"), "../rates.md", "results/../../rates.md"):
            p = run(["evidence", fb, f"reference:{outside}"], ok=False)
            expect(f"an evidence path outside the tree is refused, though the file is there: {outside}",
                   "outside the tree" in p["problems"][0]["msg"])
        own = root / "own"
        own.mkdir()
        (own / "doc.md").write_text("# Doc\n\n**Law 3.** It holds.\n\nConfirmation 2 holds as well.\n\n§4.2 Rates\n\n| A2 | the round |\n")
        bindings = lambda ev: (own / "flow.toml").write_text("[evidence]\n" + ev)
        bindings('statement_words = ["Law", "Confirmation", "§"]\nrow_id = "[A-Z][0-9]+"\n')
        oc = Config(own)
        rv = lambda item: resolve_evidence(oc, item, {})
        expect("the statement words and the row id a project binds are read, a symbol's number written with no space",
               rv("stated:doc.md#Law 3") is None and rv("stated:doc.md#Confirmation 2") is None and rv("stated:doc.md#§4.2") is None
               and rv("stated:doc.md#A2") is None and "row A9 is not in" in rv("stated:doc.md#A9") and rv("stated:doc.md#Law 4") is not None)
        expect("a statement word the project does not bind is read as a heading's anchor, and fails",
               "no row" in rv("stated:doc.md#Theorem 1") and rv("stated:doc.md#doc") is None)
        for ev, why in (('statement_words = ["Main theorem"]\n', "statement word"), ('row_id = "[A-Z]*"\n', "empty"), ('row_id = "[A-Z"\n', "no regular")):
            bindings(ev)
            try:
                Config(own)
                said = ""
            except Refused as e:
                said = str(e)
            expect(f"flow.toml's {ev.split(' =')[0]} refused: {why}", why in said)
        (own / "flow.toml").write_text("[index]\ndue_within = -1\n")
        try:
            Config(own)
            said = ""
        except Refused as e:
            said = str(e)
        expect("flow.toml's due_within refused: not a number of days", "not a number of days" in said)
        p = run(["question", "Does the paper's bound hold?", "--source", "./papers/alpha.md"])
        qs = p["created"][0]
        recs = load_all(cfg)
        expect("a question minted from a document, no idea first, names it as its source, listed by artifacts and --refers",
               recs[qs]["source"] == "papers/alpha.md" and recs[qs]["references"] == [] and qs in ids(["find", "--refers", "papers/alpha.md"])
               and {"id": qs, "via": "source"} in next(x for x in run(["artifacts"])["artifacts"] if x["path"] == "papers/alpha.md")["records"])
        (cfg.root / "papers" / "draft.md").write_text("# Draft\n", encoding="utf-8")
        qd = run(["question", "Is the draft's claim right?", "--source", "papers/draft.md"])["created"][0]
        (cfg.root / "papers" / "draft.md").unlink()
        gone = next((x for x in run(["artifacts"])["artifacts"] if x["path"] == "papers/draft.md"), None)
        expect("a source that is a path, gone from the tree, stays in the artifacts index as MISSING, as a body link does",
               gone is not None and not gone["exists"] and {"id": qd, "via": "source"} in gone["records"])
        run(["remove", qd, "--reason", "minted for the test"])
        for words in ("arXiv:2301.12345", "v1.2", "notes/none.md"):
            p = run(["idea", "an idea", "--source", words], ok=False)
            expect(f"a source with a path's shape that is not in the tree is refused at mint, words asked for: {words}",
                   "reads as a repository path" in p["problems"][0]["msg"] and "in words" in p["problems"][0]["msg"])
        ia = new(["idea", "an idea from the paper", "--source", "./papers//alpha.md"])
        ib = new(["idea", "an idea from a machine's file", "--source", str(cfg.root / "papers" / "alpha.md")])
        recs = load_all(cfg)
        expect("a source that is a path of the tree is minted root-relative; one outside it is words, never an artifact",
               recs[ia]["source"] == "papers/alpha.md" and ia in ids(["find", "--refers", "papers/alpha.md"])
               and source_path(recs[ib]) is None and not any(x["path"].startswith("/") for x in run(["artifacts"])["artifacts"]))
        run(["remove", ia, "--reason", "minted for the test"])
        run(["remove", ib, "--reason", "minted for the test"])
        run(["remove", qs, "--reason", "minted for the test"])
        run(["index"])
        p = run(["check"])
        expect("a form of the project's with no path is reported unchecked, never failed",
               not p["problems"] and any(f"{fb}: benchmark:the run of 2026-09: unchecked" in w for w in p["warnings"]))
        rt = new(["task", "an upkeep chore", "--tag", "upkeep", "--due", "2026-10-01", "--after", "mint the same chore for the next month"])
        run(["task", "a chore due soon", "--due", "soon"], ok=False)
        p = run(["task", "a chore due in month 13", "--due", "2026-13-01"], ok=False)
        expect("a due date that is no day of the calendar is refused", "is no day of the calendar" in p["problems"][0]["msg"])
        run(["set", rt, "due", "2026-02-30"], ok=False)
        run(["set", rt, "due", "never"], ok=False)
        run(["set", rt, "due", "2026-10-02"])
        run(["set", rt, "after", ""], ok=False)
        run(["set", rt, "size", "small", "--note", "a chore"])
        recs = load_all(cfg)
        expect("set wrote the due date and the size, its note dated as `FIELD set: N`",
               recs[rt]["due"] == "2026-10-02" and recs[rt]["size"] == "small" and f"{today} — size set: a chore" in recs[rt].body)
        lt = new(["task", "a task with no question"])  # any task may stand alone
        tq0 = new(["task", "a task naming an answered question", "--ref", q])  # a reference obliges nothing
        run(["remove", lt, "--reason", "it stood alone to test it"])
        run(["remove", tq0, "--reason", "it stood here to test a reference"])
        # a ready task waits too: parked and blocked at once, and drawn only once neither holds
        run(["park", rt, "--reason", "after the release", "--revival", "the release is out"])
        run(["block", rt, "--on", "the next release", "--reason", "it needs the tag"])
        run(["draw", rt, "--owner", "root"], ok=False)
        run(["unpark", rt, "--note", "the release is out"])
        run(["draw", rt, "--owner", "root"], ok=False)  # still blocked: words hold until removed by hand
        run(["unblock", rt])
        tw = new(["task", "a task it waits on"])
        run(["block", rt, "--on", tw, "--on", "2026-09-30", "--reason", "the task and the day"])
        run(["draw", rt, "--owner", "root"], ok=False)
        run(["remove", tw, "--reason", "settled, so the block holds on the date alone"])
        expect("a record waited on that settles holds the block no more; the date still does", rt in ids(["find", "--blocked"]))
        rc, _ = dispatched(cfg, ["draw", rt, "--owner", "root"], today="2026-09-30", as_json=True, quiet=True)
        expect("on the day, nothing holds: the draw goes through and clears the block", rc == 0 and load_all(cfg)[rt]["blocked_by"] is None)
        dispatched(cfg, ["return", rt, "--note", "the draw was a test"], today="2026-09-30", as_json=True, quiet=True)
        back = load_all(cfg)[rt]  # the draw wrote a started date of a later day than the selftest's today: set back by hand
        back.fm["started"] = None
        back.path.write_text(render(back.fm, back.body), encoding="utf-8")
        run(["park", rt, "--reason", "r", "--revival", "v"])
        run(["unpark", rt])
        p = run(["set", rt, "question", q3], ok=False)
        expect("set names `flow ref` for a field of references", "flow ref" in p["problems"][0]["msg"])
        shallow, deep = set(ids(["find", "--refers", q])), set(ids(["find", "--refers", q, "--deep"]))
        expect("find --refers lists who names a record by any link, the idea listing it in consumed_by included, and --deep who names those",
               {idea, t1, t2, sq, fc} <= shallow and {f, fa, fr} <= deep and f not in shallow)
        expect("find --refers PATH lists the records whose evidence names a repository path", {f, fa, fc, fb} <= set(ids(["find", "--refers", "papers/alpha.md"])))
        run(["find", "--deep"], ok=False)  # --deep follows --refers
        # an idea drawn like a task, worked into other cards as they are minted, consumed once it is fully processed
        wi = new(["idea", "an idea to work"])
        run(["draw", wi, "--owner", "root"])
        run(["draw", wi, "--owner", "root"], ok=False)  # in hand already
        run(["consume", wi], ok=False)  # nothing references it yet
        sub = new(["idea", "a narrower idea", "--ref", wi])
        expect("an idea mints an idea with --ref as it mints a question: the mirror is the same", load_all(cfg)[wi]["consumed_by"] == [sub])
        p = run(["return", wi, "--note", "half worked"])
        expect("an idea put back partly worked lists what it produced so far",
               load_all(cfg)[wi].body.rstrip().endswith(f"returned: half worked; produced so far: {sub}"))
        run(["draw", wi, "--owner", "root"])
        wt = new(["task", "a chore it shows", "--tag", "upkeep", "--ref", wi])
        expect("an idea in a hand lists what it produced while it is open, in the order the references were written",
               load_all(cfg)[wi]["state"] == "open" and load_all(cfg)[wi]["consumed_by"] == [sub, wt])
        txt = text_of(cfg, ["consume", wi])
        recs = load_all(cfg)
        expect("an idea consumed is closed by its own act, consumed_by kept as it was, the hand cleared, and no notice printed",
               recs[wi]["state"] == "consumed" and recs[wi]["consumed_by"] == [sub, wt] and recs[wi]["owner"] is None and recs[wi]["drawn"] is None
               and f"changed {wi}" in txt and "may need a follow-up" not in txt)
        run(["draw", wi, "--owner", "root"], ok=False)  # consumed
        run(["consume", wi], ok=False)  # consumed already
        p = run(["reopen", wi, "--reason", "one more thing in it"])
        recs = load_all(cfg)
        expect("a consumed idea is reopened: open again, consumed_by kept, a dated note keeping that it was consumed, and the notice naming the cards that name it",
               recs[wi]["state"] == "open" and recs[wi]["consumed_by"] == [sub, wt] and recs[wi].body.rstrip().endswith(f"{today} — reopened: one more thing in it; it was consumed")
               and set(noticed(p, wi)) == {sub, wt})
        run(["reopen", wi, "--reason", "again"], ok=False)  # open already
        run(["consume", wi])
        # the notice reads consumed_by only where a card the idea produced ends badly or comes back
        iN = new(["idea", "an idea for the notice"])
        qN = new(["question", "QN", "--ref", iN])
        tN, tM, tO = (new(["task", name, "--ref", iN]) for name in ("TN", "TM", "TO"))
        fN = new(["finding", "FN", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", iN])
        expect("every mint with --ref IDEA lists the card in the idea's consumed_by", load_all(cfg)[iN]["consumed_by"] == [qN, tN, tM, tO, fN])
        p = run(["wrong", qN, "--reason", "badly put"])
        expect("a question closed wrong names the idea that produced it", noticed(p, qN) == [iN])
        p = run(["reopen", qN, "--reason", "after all"])
        expect("a question reopened names the idea that produced it", noticed(p, qN) == [iN])
        p = run(["park", qN, "--reason", "r", "--revival", "v"])
        expect("a question parked names no idea", noticed(p, qN) == [])
        run(["unpark", qN])
        p = run(["remove", qN, "--reason", "r"])
        expect("a question removed names the idea that produced it", noticed(p, qN) == [iN])
        run(["draw", tN, "--owner", "root"])
        run(["return", tN, "--note", "back for a moment"])
        run(["draw", tN, "--owner", "root"])
        p = run(["abort", tN, "--reason", "r"])
        expect("a task aborted names the idea that produced it", noticed(p, tN) == [iN])
        p = run(["remove", tM, "--reason", "r"])
        expect("a task removed names the idea that produced it", noticed(p, tM) == [iN])
        run(["draw", tO, "--owner", "root"])
        p = run(["make", tO, "--resolution", res])
        expect("a task done names no idea", noticed(p, tO) == [])
        p = run(["remove", fN, "--reason", "r"])
        expect("a finding removed names the idea that produced it", noticed(p, fN) == [iN])
        qO = new(["question", "QO", "--ref", iN])
        p = run(["finding", "FO", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", iN, "--answers", qO])
        expect("a question answered names no idea, and the mint reports the idea changed beside the question it closed",
               p["notices"] == [] and p["changed"] == [qO, iN])
        run(["consume", iN])
        txt = text_of(cfg, ["finding", "FP", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", iN])
        expect("a card minted from a consumed idea is listed in its consumed_by all the same, and a finding answering no question prints no closing line",
               f"changed {iN}" in txt and " closed " not in txt and load_all(cfg)[iN]["state"] == "consumed" and len(load_all(cfg)[iN]["consumed_by"]) == 8)
        iR = new(["idea", "an idea to remove"])
        cR = new(["task", "TR", "--ref", iR])
        p = run(["remove", iR, "--reason", "dropped partly worked"])
        expect("an idea removed names the cards that name it, and keeps what it produced",
               noticed(p, iR) == [cR] and load_all(cfg)[iR]["consumed_by"] == [cR])
        p = run(["reopen", iR, "--reason", "r"], ok=False)
        expect("a removed idea stays final, the refusal saying where it is restored from", "restored from git" in p["problems"][0]["msg"])
        run(["tag", iN, "+do-not-reopen"])
        p = run(["reopen", iN, "--reason", "r"], ok=False)
        expect("the tag do-not-reopen holds for an idea as for a question", "do-not-reopen" in p["problems"][0]["msg"])
        run(["tag", iN, "-do-not-reopen"])
        run(["reopen", tN, "--reason", "r"], ok=False)  # a task is not reopened
        run(["remove", sub, "--reason", "folded into the chore"])
        sub2 = new(["idea", "an idea referring to a removed one", "--ref", sub])
        expect("a removed record may be referenced: nothing is deleted, and nothing is refused for it", load_all(cfg)[sub2]["references"] == [sub])
        run(["remove", sub2, "--reason", "it stood here to test a reference"])
        run(["remove", sub, "--reason", "again"], ok=False)
        expect("find leaves a removed record out unless asked by its state or its id",
               sub not in ids(["find", "--type", "idea"]) and sub in ids(["find", "--state", "removed"]) and ids(["find", "--id", sub]) == [sub])
        # wrong and impossible, each a settled closing listed as such
        qw = new(["question", "Is the empty sum odd?"])
        run(["wrong", qw, "--reason", "parity is not defined for it"])
        qi = new(["question", "Does it halt?"])
        run(["impossible", qi, "--by", q], ok=False)  # not a finding
        fs = sorted(r.id for r in load_all(cfg).values() if r.type == "finding")
        run(["impossible", qi, "--by", fs[0]])
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        expect("wrong and impossible are listed as settled, a removed record nowhere",
               f"`{qw}` — Is the empty sum odd? [wrong]" in idx and f"`{qi}` — Does it halt? [impossible]" in idx and sub not in idx)
        heap = new(["idea", "an idea for the heap"])
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        shelf = [r for r in load_all(cfg).values() if r.type == "idea" and r["state"] == "open" and not r["owner"]]
        expect("the index's Heap says of each open idea it lists whether it is fresh or what it produced, and counts the fresh ones",
               f"{len(shelf)} open ideas, {sum(not r['consumed_by'] for r in shelf)} fresh; oldest:" in idx
               and f"- `{idea}` — an idea [{today}, test, produced 1]" in idx and "no source, fresh]" in idx)
        # the reference library, asked through its `keys` answer (a stub stands for it here)
        stub = root / "lib_stub.py"
        stub.write_text('import json\nprint(json.dumps({"ok": True, "cite_prefix": "lib:", "cards": '
                        '{"jen1990": {"state": "registered", "grade": "parts", "extracts": ["lemma"]}, '
                        '"aside": {"state": "excluded", "grade": "unread"}}, "problems": []}))\n')
        cfg.library_cmd = [sys.executable, str(stub)]
        run(["idea", "an idea citing lib:jen1990 twice over, lib:jen1990, and lib:aside"])
        for bad in ("peer-reviewed:nobody2000", "peer-reviewed:jen1990#theorem9", "peer-reviewed:Jen 1990"):
            run(["finding", "bad", "--evidence", bad, "--ref", t4], ok=False)  # no such card, no such extract, a key not words
        fp = new(["finding", "as Jen shows", "--evidence", "peer-reviewed:jen1990#lemma", "--ref", t4])
        run(["index"])
        p = run(["check"])
        expect("check green with a cited key the library holds and a peer-reviewed item it holds", not p["problems"])
        expect("the coverage counts the cited keys by grade and the excluded ones",
               p["coverage"]["library"] == {"cited": 2, "records": 1, "grades": {"parts": 1, "unread": 1}, "excluded": 1})
        txt = text_of(cfg, ["check"])
        expect("check says in words how many keys the records cite, and which route answered for formal and what the register bounds",
               "library: 2 key(s) cited from the records" in txt and "resolver formal via flow.toml's [evidence.resolvers]" in txt
               and f"probe evidence via {cfg.probes}" in txt and p["coverage"]["resolvers"] == {"formal": "via flow.toml's [evidence.resolvers]"}
               and "manifest" not in p["coverage"])
        keep = cfg.probes
        cfg.probes = "probes/gone.md"
        txt = text_of(cfg, ["check"])
        cfg.probes = keep
        expect("check says a bound register that is absent is not found, not that none is bound",
               "probe evidence unchecked (register probes/gone.md not found)" in txt and "no register bound" not in txt)
        # the resolver: asked once for every item of its form, and one that does not answer is one problem, no record's
        log = root / "resolver.log"
        log.unlink(missing_ok=True)
        p = run(["check"])
        asked = [json.loads(ln) for ln in log.read_text().splitlines()]
        expect("check asks the formal resolver once, with every formal item of the records on its standard input",
               len(asked) == 1 and set(asked[0]) >= {"Lib/Foo.lean#lemma_L"} and len(asked[0]) == len(set(asked[0])) and not p["problems"])
        log.unlink()
        run(["evidence", fa, "formal:Lib/Bar.lean#lemma_B"])
        expect("a mint asks the resolver once, for the items it mints", [json.loads(ln) for ln in log.read_text().splitlines()] == [["Lib/Bar.lean#lemma_B"]])
        run(["evidence", fa, "--retire", "formal:Lib/Bar.lean#lemma_B", "--reason", "it was a test of the resolver"])
        for mode, said in (("exit1", "exit 1"), ("raise", "(ValueError: boom)"), ("say", "(COULD NOT CHECK: no lake)"),
                           ("nojson", "Expecting value"), ("skip", "no answer for")):
            (root / "resolver.mode").write_text(mode)
            p = run(["check"], ok=False)
            ours = [x for x in p["problems"] if x["code"] == "V6"]
            expect(f"a resolver that does not answer ({mode}) is one V6 problem with no record, the formal items unchecked",
                   len(ours) == 1 and ours[0]["id"] is None and ours[0]["msg"].startswith("the resolver for formal did not answer: ") and said in ours[0]["msg"]
                   and "Traceback" not in ours[0]["msg"] and "first line" not in ours[0]["msg"]
                   and any("formal:Lib/Foo.lean#lemma_L: unchecked: the resolver for formal did not answer" in w for w in p["warnings"]))
            expect(f"a mint passes a formal item as unchecked while the resolver does not answer ({mode})",
                   resolve_evidence(cfg, "formal:Lib/Foo.lean#nope", {}).startswith("unchecked: the resolver for formal did not answer: "))
            txt = text_of(cfg, ["check"])
            expect(f"the coverage line says the route did not answer ({mode})", "formal unchecked (did not answer: " in txt)
        (root / "resolver.mode").write_text("v2")
        p = run(["check"])
        expect("an answer in a protocol this flow does not read leaves the items unchecked with that reason, and no problem",
               not p["problems"] and any("answered in protocol 2, which this flow does not read (it reads 1)" in w for w in p["warnings"])
               and p["coverage"]["resolvers"]["formal"].startswith("unchecked (the resolver for formal answered in protocol 2"))
        run(["finding", "unchecked", "--evidence", "formal:Lib/Foo.lean#nope", "--ref", t4])  # the mint passes it unchecked
        (root / "resolver.mode").unlink()
        fu = [r.id for r in load_all(cfg).values() if r.type == "finding" and "formal:Lib/Foo.lean#nope" in (r["evidence"] or [])][0]
        p = run(["check"], ok=False)
        expect("an item that passed unchecked is refused once the resolver answers", any(x["id"] == fu and x["code"] == "V6" and "`nope` is not in the manifest" in x["msg"] for x in p["problems"]))
        run(["remove", fu, "--reason", "a test of the unchecked mint"])
        cfg.resolvers["formal"] = ([], "disabled in flow.toml's [evidence.resolvers]")
        expect("a resolver turned off leaves formal evidence unchecked, said in the coverage",
               resolve_evidence(cfg, "formal:Lib/Foo.lean#lemma_L", {}).startswith("unchecked: no resolver for formal (disabled")
               and "formal unchecked (disabled in flow.toml's [evidence.resolvers])" in text_of(cfg, ["check"]))
        cfg.resolvers["formal"] = ([sys.executable, "resolver.py"], "flow.toml's [evidence.resolvers]")

        # goals: formed by the owner, served by questions, reached or given up
        (root / "reach.md").write_text("Reached means B is proved, before the talk.\n")
        g = new(["goal", "Reach B", "--ref", d, "--body", str(root / "reach.md")])
        recs = load_all(cfg)
        expect("a goal references the direction it was produced along, which stays open, and its body says what reached means",
               recs[g]["references"] == [d] and recs[d]["state"] == "open" and "Reached means" in recs[g].body)
        qg = new(["question", "Qg", "--ref", new(["idea", "an idea for the goal"]), "--serves", g])
        run(["question", "Qx", "--serves", "goal-0099"], ok=False)
        run(["rank", qg, "3"])
        run(["serves", q4, "+" + g])
        for bad in ([], ["+" + g], ["-" + d], ["+" + q], ["+" + g, "-" + g]):
            run(["serves", q4] + bad, ok=False)  # nothing, held, not held, a question, both ways
        run(["serves", q, "+" + g], ok=False)  # an answered question: what it served stays as history
        run(["serves", rt, "+" + g], ok=False)  # a task serves through the question it references
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        expect("the index lists the due task first, each goal and direction by its title with the questions serving it, "
               "and what a ranked question serves",
               idx.index("## Due") < idx.index("## Next (ranked)") and f"`{rt}` — an upkeep chore [due 2026-10-02]" in idx
               and f"## Goals\n\n- `{g}` — Reach B\n  - `{q4}` — Q to park\n  - `{qg}` — Qg\n" in idx
               and f"## Directions\n\n- `{d}` — Bridge [{today}]\n  - no open question serves it\n" in idx and f"   serves: {g}" in idx)
        expect("flow directions renders the open directions as the owner's list",
               f"- **Bridge** ({today}, `{d}`) — The bridge between A and B." in run(["directions"])["text"])
        p = run(["giveup", g, "--reason", "B is out of reach this year"])
        recs = load_all(cfg)
        expect("a goal given up clears nothing on its questions, which keep it and their ranks, and the notice names them",
               recs[g]["state"] == "given_up" and recs[g]["closed"] == {"date": today, "reason": "B is out of reach this year"}
               and recs[qg]["serves"] == [g] and recs[q4]["serves"] == [g] and recs[qg]["rank"] == 3
               and set(noticed(p, g)) == {q4, qg} and "released" not in p)
        run(["ref", rt, "+" + q4])
        txt = text_of(cfg, ["unpark", q4])
        expect("unpark prints the notice under the changed line, in the owner's words, a referring record that is not removed, "
               "and not the idea that produced the question, an unpark being no end or return of it",
               f"changed {q4} (" in txt and f"  refers to it, may need a follow-up:\n    {rt} (open){dash_title(load_all(cfg), rt)}\n" in txt.split(f"changed {q4}", 1)[1]
               and load_all(cfg)[q4]["references"][0] not in txt)
        run(["ref", rt, "-" + q4])
        raw = load_all(cfg)[q4]
        raw.fm["parked"] = {"date": today, "reason": "waiting", "revival": None}
        raw.path.write_text(render(raw.fm, raw.body), encoding="utf-8")
        run(["reach", g, "--reason", "r"], ok=False)  # given up already
        run(["serves", qg, "-" + g])
        run(["serves", qg, "+" + g], ok=False)  # not open
        run(["serves", q4, "-" + g])
        g2 = new(["goal", "Reach C", "--summary", "C, the destination after B, which the person named."])
        run(["serves", qg, "+" + g2])
        run(["set", g2, "title", "Reach C, formalized", "--note", "the owner: \"a proof on paper is not enough\""])
        body = load_all(cfg)[g2].body
        expect("a goal's title set leaves what it read in the body, dated, with the owner's words",
               f"{today} — title set; it read: `Reach C`. the owner: \"a proof on paper is not enough\"" in body)
        run(["reach", g2, "--reason", f"C is proved, {fa}"])
        recs = load_all(cfg)
        expect("a goal reached carries its date and what shows it", recs[g2]["state"] == "reached" and recs[g2]["closed"]["reason"] == f"C is proved, {fa}")
        run(["serves", qg, "-" + g2])
        # a direction dropped by the owner; a question keeps what it served
        qd = new(["question", "Qd", "--ref", new(["idea", "an idea for the bridge"]), "--serves", d])
        p = run(["drop", d, "--reason", "the bridge is crossed"])
        recs = load_all(cfg)
        expect("a direction dropped clears nothing on its questions, and the notice names who refers to it, a closed one among them",
               recs[d]["state"] == "closed" and recs[qd]["serves"] == [d] and recs[q]["serves"] == [d] and {qd, q, g} <= set(noticed(p, d)))
        run(["question", "Qz", "--serves", d], ok=False)
        run(["serves", qd, "-" + d])
        d2 = new(["direction", "Second"])
        text = run(["directions"])["text"]
        expect("flow directions lists the open directions alone", d not in text and d2 in text)
        # the tag report and the artifacts index
        p = run(["tags"])
        expect("tags lists each tag with its records, then the untagged, a removed record in neither",
               p["tags"]["research"] == [t1, t2] and p["tags"]["refuted"] == [fr] and q in p["untagged"] and sub not in p["untagged"]
               and q not in run(["tags", "--type", "task"])["untagged"])
        (root / "linked.md").write_text("See [the paper](<./papers//alpha.md#Theorem 2.1>) and [the probe](probes/p.py), "
                                        "not <https://example.org/x> nor `papers/prose.md`.\n")
        li = new(["idea", "a linked idea", "--body", str(root / "linked.md")])
        p = run(["artifacts"])
        by = {x["path"]: x for x in p["artifacts"]}
        expect("artifacts lists every path the records refer to, with who names it and how, a `./` and a doubled slash folded; "
               "a URL, a backticked path and a declaration are not paths",
               by["papers/alpha.md"]["exists"] and {"id": li, "via": "body"} in by["papers/alpha.md"]["records"]
               and {"id": f, "via": "evidence"} in by["papers/alpha.md"]["records"] and by["probes/p.py"]["exists"] and "results/bench.md" in by
               and "Lib/Foo.lean" not in by and not any("example.org" in k or "prose" in k or k.startswith(".") for k in by))
        expect("find --refers PATH lists the records naming a path in a body link too, the path given in any spelling",
               li in ids(["find", "--refers", "papers/alpha.md"]) and li in ids(["find", "--refers", "./papers/alpha.md"]))
        p = run(["show", q])
        g_edges = run(["graph"])["graph"].splitlines()
        expect("show keys the links by field, and graph draws each link labelled by its field, consumed_by left out",
               p["links"]["references"] == [{"id": idea, "title": "an idea", "type": "idea"}] and p["links"]["answered_by"][0]["id"] == fa
               and p["links"]["serves"][0]["id"] == d and {x["id"] for x in p["backlinks"]["references"]} >= {t1, t2, sq}
               and f"{q} --answered_by--> {fa}" in g_edges and f"{t1} --references--> {q}" in g_edges and f"{q4} --blocked_by--> {q3}" in g_edges
               and not any("consumed_by" in e for e in g_edges))

        # a closing transition closes the ranks up and reports the moves as re-ranks (q3 holds rank 1, q4 rank 2)
        run(["rank", qg, "--clear"])
        q6 = new(["question", "Q to close"])
        run(["rank", q6, "3"])
        run(["rank", q3, "--clear"])
        expect("clearing a rank closes the ranks up", [load_all(cfg)[i]["rank"] for i in (q4, q6)] == [1, 2])
        run(["rank", q3, "3"])
        p = run(["remove", q6, "--reason", "closed to test the ranks"])
        expect("removing a ranked question renumbers the rest and reports them as re-ranked, not changed",
               p["changed"] == [q6] and p["reranked"] == [{"id": q3, "from": 3, "to": 2}]
               and load_all(cfg)[q3]["rank"] == 2 and not validate(cfg, load_all(cfg), today)[0])
        run(["rank", qw, "1"], ok=False)  # wrong is closed
        run(["rank", q5, "1"], ok=False)  # answered
        q7 = new(["question", "Q late"])
        p = run(["rank", q7, "1"], ok=False)  # rank 1 is held
        expect("a rank refused as held names --insert and --set", "--insert" in p["problems"][0]["msg"] and "rank --set" in p["problems"][0]["msg"])
        p = run(["rank", q7, "1", "--insert"])
        expect("rank --insert puts a new record at N in one step and moves the rest down, reporting them as re-ranked",
               [load_all(cfg)[i]["rank"] for i in (q7, q4, q3)] == [1, 2, 3] and {x["id"] for x in p["reranked"]} == {q4, q3})
        txt = text_of(cfg, ["rank", q3, "1", "--insert"])
        expect("rank --insert moves a ranked record up, the rest closing round it",
               [load_all(cfg)[i]["rank"] for i in (q3, q7, q4)] == [1, 2, 3] and not validate(cfg, load_all(cfg), today)[0])
        expect("a transition's text lines name each record as `VERB ID (details) — Title`, the title last on its line: the changed line and each re-ranked one",
               f"changed {q3} (open, ready; " in txt and f"re-ranked {q7} (1 → 2){dash_title(load_all(cfg), q7)}\n" in txt
               and f"re-ranked {q4} (2 → 3){dash_title(load_all(cfg), q4)}\n" in txt)
        expect("rank --insert also says the record it placed, as `--set` does, after the changed line and before the re-ranked ones",
               f"ranked {q3} (rank 1){dash_title(load_all(cfg), q3)}\n" in txt
               and txt.index("changed ") < txt.index(f"ranked {q3} (rank 1)") < txt.index("re-ranked "))
        p = run(["rank", q3, "1", "--insert"])
        expect("rank --insert at the rank the record holds moves no one, prints no re-ranked line, and --json lists the placement",
               p["reranked"] == [] and p["ranked"] == [{"id": q3, "rank": 1}])
        run(["rank", q7, "4", "--insert"], ok=False)  # past the end of the ranks
        # a uniform renumbering of more than three cards prints one line; --json keeps every move
        top = len([r for r in load_all(cfg).values() if r.type in CARDS and r["rank"] is not None])
        bulk = [new(["question", f"Q bulk {k}"]) for k in range(6)]
        for k, b in enumerate(bulk, top + 1):
            run(["rank", b, str(k)])
        txt = text_of(cfg, ["rank", bulk[0], "--clear"])
        expect("a clear that moves five cards each up by one prints one line for them, and no line for each",
               f"re-ranked 5 cards, ranks {top + 2}…{top + 6}, each up by 1\n" in txt and txt.count("re-ranked ") == 1)
        txt = text_of(cfg, ["rank", bulk[0], str(top + 1), "--insert"])
        expect("an insert at the top of five ranked cards prints one line, each down by one",
               f"re-ranked 5 cards, ranks {top + 1}…{top + 5}, each down by 1\n" in txt and txt.count("re-ranked ") == 1)
        p = run(["rank", bulk[0], "--clear"])
        expect("--json keeps every move of a uniform renumbering",
               [(x["id"], x["from"], x["to"]) for x in p["reranked"]] == [(b, top + k + 1, top + k) for k, b in enumerate(bulk[1:], 1)])
        for b in reversed(bulk[1:]):
            run(["rank", b, "--clear"])
        for b in bulk:  # minted for the test alone
            run(["remove", b, "--reason", "minted to test the one-line renumbering"])
        # the line itself, for moves a transition may not produce together
        rr = load_all(cfg)
        expect("rerank_lines: four moves each up by two read as one line",
               rerank_lines(rr, [(q3, n, n - 2) for n in range(5, 9)]) == ["re-ranked 4 cards, ranks 5…8, each up by 2"])
        expect("rerank_lines: three moves, or moves of different steps, print a line each",
               len(rerank_lines(rr, [(q3, n, n - 1) for n in range(2, 5)])) == 3
               and len(rerank_lines(rr, [(q3, 2, 1), (q3, 3, 2), (q3, 4, 2), (q3, 6, 5)])) == 4)
        expect("rerank_lines: four moves of a step of 0, or with a rank that is no integer, never collapse into one line",
               len(rerank_lines(rr, [(q3, n, n) for n in range(2, 6)])) == 4
               and len(rerank_lines(rr, [(q3, 2, 1), (q3, 3, 2), (q3, 4, 3), (q3, "5", 4)])) == 4
               and len(rerank_lines(rr, [(q3, 2, 1), (q3, 3, 2), (q3, 4, 3), (q3, 5.0, 4)])) == 4)
        # --set writes an order and asserts no read: no question's checked date moves; a rank given to one record refreshes it
        later = "2026-09-20"  # another day than the one the questions were checked on (a later one would be in the future)
        was = {i: load_all(cfg)[i]["checked"] for i in (q3, q7, q4)}
        rc, _ = dispatched(cfg, ["rank", "--set", q4, q3, q7], today=later, as_json=True, quiet=True)
        expect("rank --set orders the list and leaves every question's checked date as it was",
               rc == 0 and [load_all(cfg)[i]["rank"] for i in (q4, q3, q7)] == [1, 2, 3]
               and {i: load_all(cfg)[i]["checked"] for i in was} == was and later not in was.values())
        rc, _ = dispatched(cfg, ["rank", q3, "1", "--insert"], today=later, as_json=True, quiet=True)
        expect("rank ID N on a question still refreshes its checked date, the records it moved keeping theirs",
               rc == 0 and load_all(cfg)[q3]["checked"] == later and load_all(cfg)[q4]["checked"] == was[q4])
        txt = text_of(cfg, ["rank", "--set", q3, q7])
        p = run(["rank", "--set", q3, q7, q4])
        expect("rank --set says each record it placed as `ranked ID — Title (rank N)`, one it cleared as `unranked ID — Title (was N)`, never as plain changed",
               f"ranked {q3} (rank 1){dash_title(load_all(cfg), q3)}\n" in txt and f"ranked {q7} (rank 2){dash_title(load_all(cfg), q7)}\n" in txt
               and f"unranked {q4} (was 2){dash_title(load_all(cfg), q4)}\n" in txt and "changed" not in txt
               and p["ranked"] == [{"id": q3, "rank": 1}, {"id": q7, "rank": 2}, {"id": q4, "rank": 3}] and p["unranked"] == []
               and set(p["changed"]) == {q3, q7, q4})
        run(["rank", q7, "--clear", "--insert"], ok=False)  # --insert takes a rank
        run(["rank", q7, "--clear"])
        run(["checked", qw], ok=False)  # a closed question: its read is history
        # a question closed, reopened, answered: none of it asks about the tasks naming it, and the notice names them
        q8 = new(["question", "Q with two tasks"])
        ta, tb = new(["task", "first", "--ref", q8]), new(["task", "second", "--ref", q8])
        p = run(["wrong", q8, "--reason", "badly put"])
        expect("a question with open tasks naming it closes, and the notice names them",
               load_all(cfg)[q8]["state"] == "wrong" and noticed(p, q8) == [ta, tb] and p["notices"][0]["refers"][0] == {"id": ta, "state": "open"})
        run(["reopen", q8, "--reason", "put better now"])
        recs = load_all(cfg)
        expect("reopen brings a wrong question back to open, its closing cleared, checked today, a note keeping what it was",
               recs[q8]["state"] == "open" and recs[q8]["closed"] is None and recs[q8]["checked"] == today
               and f"{today} — reopened: put better now; it was wrong ({today}: badly put)" in recs[q8].body)
        run(["reopen", q8, "--reason", "x"], ok=False)  # open already
        run(["reopen", ta, "--reason", "x"], ok=False)  # only a question is reopened
        run(["impossible", q8, "--by", fr])
        run(["reopen", q8, "--reason", "the proof has a gap"])
        expect("reopen of an impossible question names the finding that showed it", f"reopened: the proof has a gap; it was impossible by {fr}" in load_all(cfg)[q8].body)
        run(["tag", q8, "+do-not-reopen"])
        run(["remove", q8, "--reason", "set aside"])
        p = run(["reopen", q8, "--reason", "x"], ok=False)
        expect("reopen refuses a question tagged do-not-reopen, saying it is the person's mark and how it is lifted",
               "do-not-reopen" in p["problems"][0]["msg"] and "the person's mark" in p["problems"][0]["msg"]
               and f"`flow tag {q8} -do-not-reopen`" in p["problems"][0]["msg"])
        run(["tag", q8, "-do-not-reopen"])
        run(["reopen", q8, "--reason", "back on the table"])
        expect("a removed question reopens too", load_all(cfg)[q8]["state"] == "open"
               and f"reopened: back on the table; it was removed ({today}: set aside)" in load_all(cfg)[q8].body)
        run(["answer", q8, "--by", ta], ok=False)  # a task settles nothing
        txt = text_of(cfg, ["answer", q8, "--by", fa])
        expect("answer closes an open question answered by a finding, and says so",
               load_all(cfg)[q8]["state"] == "answered" and load_all(cfg)[q8]["answered_by"] == fa and f"closed {q8} (answered){dash_title(load_all(cfg), q8)}\n  by {with_title(load_all(cfg), fa)}\n" in txt)
        run(["answer", q8, "--by", fa], ok=False)  # answered already
        qt = new(["question", "Does a title with to, closed or a — dash end its line?"])
        txt = text_of(cfg, ["finding", "A finding closed by to — the answer", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "--answers", qt])
        ft = next(i for i, r in load_all(cfg).items() if r["title"] == "A finding closed by to — the answer")
        expect("a finding minted --answers Q prints the closing as `closed ID (answered) — Title` and, under it, `by ID — Title` of the finding it minted, each title the end of its line",
               f"closed {qt} (answered) — Does a title with to, closed or a — dash end its line?\n  by {ft} — A finding closed by to — the answer\n" in txt)
        # a finding found false: removed, its card kept, the notice naming what rests on it; the check fails the question it answered (V25)
        ff = new(["finding", "a claim found false", "--evidence", "stated:papers/alpha.md#Theorem 2.1"])
        run(["reopen", q8, "--reason", "a second look"])
        run(["answer", q8, "--by", ff])
        f2 = new(["finding", "the corrected claim", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", ff])
        p = removed_out = run(["remove", ff, "--reason", "a counterexample"])
        recs = load_all(cfg)
        expect("a finding found false is removed, with its dated reason, and the notice names the question it answered and the finding that replaces it",
               recs[ff]["state"] == "removed" and recs[ff]["closed"] == {"date": today, "reason": "a counterexample"}
               and set(noticed(p, ff)) == {q8, f2} and p["records"][0]["forms"] == "removed")
        run(["remove", ff, "--reason", "again"], ok=False)
        run(["evidence", ff, "stated:papers/alpha.md#FV-1"], ok=False)  # its evidence is history
        run(["answer", qd, "--by", ff], ok=False)  # a removed finding settles nothing
        run(["finding", "x", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", ff])  # a removed one is referenced still
        expect("a removed finding is found by its state and in no list of findings",
               ff in ids(["find", "--state", "removed"]) and ff not in ids(["find", "--type", "finding"]))
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        expect("a finding removed that answers a question is not refused, and the output carries that question and the command that reopens it",
               removed_out["orphaned"] == [{"id": q8, "command": f'flow reopen {q8} --reason "REASON"', "remove": f'flow remove {q8} --reason "REASON"'}])
        expect("the notice and the check's V25 message name the third way, where it never was a question, with both commands printed",
               way_out_of_v25(q8) in " ".join(x["msg"] for x in run(["check"], ok=False)["problems"])
               and f'`flow reopen {q8} --reason "REASON"`' in way_out_of_v25(q8) and f'`flow remove {q8} --reason "REASON"`' in way_out_of_v25(q8)
               and "where it never was a question, reopen it and remove it with that reason" in way_out_of_v25(q8))
        p = run(["check"], ok=False)
        expect("a removed finding is in no list and no count of the index, and the check fails (V25) the question it answered, naming the command that reopens it",
               f"`{ff}`" not in idx and [x["code"] for x in p["problems"]] == ["V25"] and p["problems"][0]["id"] == q8
               and f'`flow reopen {q8} --reason "REASON"`' in p["problems"][0]["msg"] and load_all(cfg)[q8]["answered_by"] == ff)
        run(["reopen", q8, "--reason", "its answer was removed"])
        p = run(["check"])
        expect("a question reopened is no problem of the check", not p["problems"])
        run(["answer", q8, "--by", f2])
        txt = text_of(cfg, ["remove", f2, "--reason", "a second counterexample"])
        expect("remove prints the question it leaves answered by the removed finding, and the two commands: reopen it, and remove it once reopened",
               f'{q8} was answered by {f2} and now fails `flow check`: reopen the question (`flow reopen {q8} --reason "REASON"`)' in txt
               and f'reopen it and remove it with that reason (`flow remove {q8} --reason "REASON"`)' in txt)
        run(["reopen", q8, "--reason", "its answer was removed again"])
        run(["remove", ta, "--reason", "done with"])
        run(["remove", tb, "--reason", "done with"])
        run(["index"])
        p = run(["check"])
        expect("check green after the rank, reopen and removal round", not p["problems"])
        # the post-done instruction, printed at the close for the agent to follow; the resolution read from a pipe
        run(["draw", rt, "--owner", "root"])
        with contextlib.redirect_stdout(io.StringIO()):
            saved_in, sys.stdin = sys.stdin, io.StringIO("The chore is done.\n")
            try:
                p = run(["make", rt, "--resolution", "-"])
            finally:
                sys.stdin = saved_in
        expect("make prints the task's post-done instruction, its resolution read from the standard input",
               p["after"] == "mint the same chore for the next month" and "The chore is done." in load_all(cfg)[rt].body)
        run(["index"])

        # the doctor's class for a done task with no closing day: the archived ones read too, the day that of the first resolution note
        saved_done = {i: (load_all(cfg)[i].path, load_all(cfg)[i].path.read_text(encoding="utf-8")) for i in (t4, rt)}
        r4, rr = load_all(cfg)[t4], load_all(cfg)[rt]
        r4.fm["closed"], r4.body = None, r4.body.replace(f"{today} — resolution:", "2026-09-01 — resolution:", 1) + "\n2026-12-30 — resolution:\n\nA later note.\n"
        rr.fm["closed"], rr.body = None, "A body with no resolution note.\n"
        for x in (r4, rr):
            x.path.write_text(render(x.fm, x.body), encoding="utf-8")
        rc, pl = dispatched(cfg, ["doctor"], today=today, as_json=True, quiet=True)
        expect("the doctor names a done task with no closing day, an archived one, as a mechanical line of the class `done-day`, the day that of its first "
               "`resolution:` note, and one with no such note as a line for the hand that says to set the day from the file's history",
               rc == 1 and pl["summary"].get("done-day") == 1 and "archive" in r4.path.parts
               and any(x["class"] == "done-day" and x["path"] == rel(cfg, r4.path) and "closed: {date: 2026-09-01}" in x["now"] for x in pl["mechanical"])
               and any(x["path"] == rel(cfg, rr.path) and "no `resolution:` note" in x["msg"] and "file's history" in x["msg"] for x in pl["problems"]))
        rc, pl = dispatched(cfg, ["check"], today=today, as_json=True, quiet=True)
        expect("the check fails V17 on both until the doctor has run, naming `flow doctor`",
               sorted(x["id"] for x in pl["problems"] if x["code"] == "V17") == sorted([t4, rt]) and all("flow doctor" in x["msg"] for x in pl["problems"] if x["code"] == "V17"))
        rc, pl = dispatched(cfg, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
        expect("doctor --fix writes `closed: {date}` from the first note's day, the second note ignored, and leaves the task with no note to the hand",
               pl["fixed"].get("done-day") == 1 and load_all(cfg)[t4]["closed"] == {"date": "2026-09-01"} and load_all(cfg)[rt]["closed"] is None
               and any(x["path"] == rel(cfg, rr.path) for x in pl["problems"]))
        for i, (path_, text) in saved_done.items():
            path_.write_text(text, encoding="utf-8")
        run(["index"])
        p = run(["check"])
        expect("the tasks restored, the check is green again", not p["problems"])

        # planted defects: each must be caught by the validator with its code
        planted = set()

        def plant(name, code, mutate):
            recs = load_all(cfg)
            saved = {r.id: (r.path, r.path.read_text()) for r in recs.values()}
            idx = cfg.index.read_text()
            mutate(recs)
            broken = []
            problems, _, _ = validate(cfg, load_all(cfg, broken), today)
            problems = broken + problems
            planted.add(code)
            expect(f"planted: {name} → {code}", any(p["code"] == code for p in problems))
            for stray in list(cfg.research.rglob("*.md")):
                if cfg.id_re.match(stray.name):
                    stray.unlink()
            for path, text in saved.values():
                path.write_text(text)
            cfg.index.write_text(idx)
            return problems

        def raw_edit(recs, id_, fn):
            r = recs[id_]
            fn(r.fm)
            r.path.write_text(render(r.fm, r.body))

        plant("bogus state", "V3", lambda R: raw_edit(R, q, lambda fm: fm.update(state="bogus")))
        plant("a finding's state that is not standing or removed", "V3", lambda R: raw_edit(R, f, lambda fm: fm.update(state="refuted")))
        plant("a state of the older model", "V3", lambda R: raw_edit(R, q3, lambda fm: fm.update(state="decomposed")))
        plant("a field of v0.7.0's model", "V3", lambda R: raw_edit(R, q3, lambda fm: fm.update(derived_from=fm.pop("references"))))
        plant("a field whose words are the body's now", "V3", lambda R: raw_edit(R, q3, lambda fm: fm.update(criterion="k")))
        plant("a task's kind, an older model's field", "V3", lambda R: raw_edit(R, wt, lambda fm: fm.update(kind="upkeep")))
        plant("a finding's status, an older model's field", "V3", lambda R: raw_edit(R, f, lambda fm: fm.update(status="verified")))
        plant("a record with no id", "V1", lambda R: raw_edit(R, q, lambda fm: fm.update(id=None)))
        plant("a record whose id names another prefix", "V1", lambda R: raw_edit(R, q, lambda fm: fm.update(id="task-9998")))
        plant("a record that does not read", "V0", lambda R: R[q].path.write_text("---\nid: 'unterminated\n---\n"))
        plant("a record that is not UTF-8", "V0", lambda R: R[q].path.write_bytes(b"---\nid: " + q.encode() + b"\ntitle: \xff\n---\n"))
        plant("a parking block that is not a map", "V15", lambda R: raw_edit(R, q4, lambda fm: fm.update(parked="later")))
        plant("a parking block with no reason", "V15", lambda R: raw_edit(R, q4, lambda fm: fm.update(parked={"date": today})))
        plant("a block that names nothing it waits on", "V15", lambda R: raw_edit(R, q4, lambda fm: fm.update(blocked_by={"date": today, "reason": "r"})))
        plant("a block naming what it waits on as one value, not a list", "V15", lambda R: raw_edit(R, q4, lambda fm: fm.update(blocked_by={"date": today, "on": q3, "reason": "r"})))
        plant("a done task parked", "V15", lambda R: raw_edit(R, t4, lambda fm: fm.update(parked={"date": today, "reason": "r"})))
        plant("a parking date that is not a date", "V20", lambda R: raw_edit(R, q4, lambda fm: fm.update(parked={"date": "soon", "reason": "r"})))
        plant("a due date that is not a date", "V20", lambda R: raw_edit(R, wt, lambda fm: fm.update(due="soon")))
        plant("a removed record with no reason", "V17", lambda R: raw_edit(R, t3, lambda fm: fm.update(closed={"date": today})))
        plant("a removed finding with no reason", "V17", lambda R: raw_edit(R, ff, lambda fm: fm.update(closed=None)))
        plant("a standing finding with a closing reason", "V17", lambda R: raw_edit(R, f, lambda fm: fm.update(closed={"date": today, "reason": "r"})))
        plant("a goal given up with no reason", "V17", lambda R: raw_edit(R, g, lambda fm: fm.update(closed=None)))
        plant("a closing dated in the future", "V20", lambda R: raw_edit(R, t3, lambda fm: fm.update(closed={"date": "2999-01-01", "reason": "r"})))
        done_msgs = lambda name, **kv: [x["msg"] for x in plant(name, "V17", lambda R: raw_edit(R, t4, lambda fm: fm.update(kv))) if x["code"] == "V17"]
        expect("V17 fails a done task with no closing day, its message naming `flow doctor`, and one whose `closed` has a reason or no date",
               any("closing day" in m and "flow doctor" in m for m in done_msgs("a done task with no closing day", closed=None))
               and any("closing reason" in m for m in done_msgs("a done task with a closing reason", closed={"date": today, "reason": "r"}))
               and any("closing day" in m for m in done_msgs("a done task whose closed has no date", closed={"reason": "r"})))
        plant("a question not closed wrong or removed carrying a closed date", "V17", lambda R: raw_edit(R, q, lambda fm: fm.update(closed={"date": today})))
        plant("a closing reason on an open question", "V17", lambda R: raw_edit(R, q3, lambda fm: fm.update(closed={"date": today, "reason": "r"})))
        plant("a consumed idea naming a card that does not reference it", "V17", lambda R: raw_edit(R, i2, lambda fm: fm.update(consumed_by=[q5])))
        plant("a consumed idea naming its card as one id", "V17", lambda R: raw_edit(R, i2, lambda fm: fm.update(consumed_by=q3)))
        v17 = lambda id_, **kv: [x["msg"] for x in plant(f"an idea's consumed_by set to {kv['consumed_by']}", "V17", lambda R: raw_edit(R, id_, lambda fm: fm.update(kv)))
                                 if x["code"] == "V17"]
        expect("V17 fails an idea, open or consumed, whose consumed_by names a record that does not name it in references",
               v17(heap, consumed_by=[q5]) == [f"consumed_by lists {q5}, which does not name {heap} in references"]
               and f"consumed_by lists {q5}, which does not name {i2} in references" in v17(i2, consumed_by=[q5, q3]))
        expect("V17 fails an idea whose consumed_by lacks a record that names it in references, whatever the idea's state",
               v17(idea, consumed_by=[]) == [f"consumed_by lacks {q}, which names {idea} in references"]
               and v17(wi, consumed_by=[sub]) == [f"consumed_by lacks {wt}, which names {wi} in references"])
        expect("V17 fails a consumed idea with an empty consumed_by, and one whose consumed_by is not a list",
               "consumed with no card in consumed_by: an idea that produced nothing is removed" in v17(i2, consumed_by=[])
               and v17(i2, consumed_by=q3) == [f"consumed_by lists the cards that name the idea in references, not one id (`flow doctor`)"])
        plant("a question answered by nothing", "V18", lambda R: raw_edit(R, q, lambda fm: fm.update(answered_by=None)))
        plant("a question answered by a task", "V18", lambda R: raw_edit(R, q, lambda fm: fm.update(answered_by=t1)))
        plant("a question answered by a list of findings", "V18", lambda R: raw_edit(R, q, lambda fm: fm.update(answered_by=[fa, f])))
        plant("an open question naming an answer", "V18", lambda R: raw_edit(R, q3, lambda fm: fm.update(answered_by=f)))
        plant("a task that names a question in an older model's field", "V3", lambda R: raw_edit(R, wt, lambda fm: fm.update(question=q3)))
        plant("a created date that is not a date", "V20", lambda R: raw_edit(R, q, lambda fm: fm.update(created="yesterday")))
        plant("a dangling reference", "V2", lambda R: raw_edit(R, t4, lambda fm: fm.update(references=["question-9999"])))
        plant("a question serving an idea", "V2", lambda R: raw_edit(R, q3, lambda fm: fm.update(serves=[i2])))
        plant("a question's serves as one value", "V2", lambda R: raw_edit(R, q3, lambda fm: fm.update(serves=g2)))
        plant("a question answered by a goal", "V2", lambda R: raw_edit(R, q, lambda fm: fm.update(answered_by=g)))
        plant("a question answered by a removed finding", "V25", lambda R: (
            raw_edit(R, f, lambda fm: fm.update(state="removed", closed={"date": today, "reason": "x"})),
            raw_edit(R, q, lambda fm: fm.update(state="answered", answered_by=f))))
        pr = plant("an open question naming a removed finding as its answer", "V18", lambda R: (
            raw_edit(R, f, lambda fm: fm.update(state="removed", closed={"date": today, "reason": "x"})),
            raw_edit(R, q3, lambda fm: fm.update(answered_by=f))))
        expect("V25 is for the state `answered` alone: an open question naming a removed finding is V18 and no V25", not any(p["code"] == "V25" for p in pr))
        plant("duplicate rank", "V14", lambda R: raw_edit(R, q8, lambda fm: fm.update(rank=1)))
        plant("rank on a closed question", "V14", lambda R: raw_edit(R, q5, lambda fm: fm.update(rank=4)))
        plant("stale index", "V11", lambda R: cfg.index.write_text(cfg.index.read_text() + "x\n"))
        idx = cfg.index.read_text()
        cfg.index.write_text(idx.replace("| --- | --- | --- |", "|---|---|---|"))
        msgs = [p["msg"] for p in validate(cfg, load_all(cfg), today)[0] if p["code"] == "V11"]
        cfg.index.write_text(idx + "x\n")
        msgs += [p["msg"] for p in validate(cfg, load_all(cfg), today)[0] if p["code"] == "V11"]
        cfg.index.write_text(idx)
        expect("an index differing from the render only in its form says so, and a stale one does not",
               len(msgs) == 2 and "another version's form" in msgs[0] and "is stale" in msgs[1])
        plant("open question without checked", "V12", lambda R: raw_edit(R, q3, lambda fm: fm.update(checked=None)))
        plant("closed task outside the archive", "V21", lambda R: shutil.move(str(R[t1].path), str(cfg.research / "tasks" / R[t1].path.name)))
        plant("a finding under a shard of the older model", "V21",
              lambda R: ((cfg.research / "findings" / "alpha").mkdir(), shutil.move(str(R[f].path), str(cfg.research / "findings" / "alpha" / R[f].path.name))))
        shutil.rmtree(cfg.research / "findings" / "alpha", ignore_errors=True)
        plant("finding without evidence", "V6", lambda R: raw_edit(R, f, lambda fm: fm.update(evidence=[])))
        plant("an evidence item with no form", "V6", lambda R: raw_edit(R, f, lambda fm: fm.update(evidence=["Lib/Foo.lean#lemma_L"])))
        plant("an evidence item of a form the project does not list", "V6", lambda R: raw_edit(R, f, lambda fm: fm.update(evidence=["folklore:Lib/Foo.lean#lemma_L"])))
        plant("an evidence item twice", "V6", lambda R: raw_edit(R, f, lambda fm: fm.update(evidence=["formal:Lib/Foo.lean#lemma_L"] * 2)))
        plant("finding whose declaration left the manifest", "V6", lambda R: (root / "decls.txt").write_text("module Lib.Foo 0\n"))
        (root / "decls.txt").write_text("module Lib.Foo 1\nLib.Foo lemma_L\n")
        recs = load_all(cfg)
        raw_edit(recs, ff, lambda fm: fm.update(evidence=["stated:papers/gone.md#x"]))
        expect("a removed finding's evidence is history: not resolved, never failed",
               not any(p["code"] == "V6" and p["id"] == ff for p in validate(cfg, load_all(cfg), today)[0]))
        raw_edit(load_all(cfg), ff, lambda fm: fm.update(evidence=["stated:papers/alpha.md#Theorem 2.1"]))
        plant("a body link to a path that is gone, on a live record", "V24",
              lambda R: R[li].path.write_text(render(R[li].fm, "See [gone](papers/gone.md).\n")))
        recs = load_all(cfg)
        recs[t1].path.write_text(render(recs[t1].fm, recs[t1].body + "\nSee [gone](papers/gone.md).\n"))
        recs[ff].path.write_text(render(recs[ff].fm, recs[ff].body + "\nSee [gone](papers/gone.md).\n"))
        problems, warnings, _ = validate(cfg, load_all(cfg), today)
        expect("a body link to a path that is gone, on an archived task or a removed finding, is warned of, never failed",
               not any(p["code"] == "V24" for p in problems) and any(f"{t1}: the body links papers/gone.md" in w for w in warnings)
               and any(f"{ff}: the body links papers/gone.md" in w for w in warnings))
        recs[t1].path.write_text(render(recs[t1].fm, recs[t1].body))
        recs[ff].path.write_text(render(recs[ff].fm, recs[ff].body))
        plant("a body link outside the tree, the file there, on a live record", "V24",
              lambda R: R[li].path.write_text(render(R[li].fm, f"See [it]({R[li].path}) and [up](../x.md).\n")))
        held_by_root = dict(owner="root", drawn=today, started=today)
        v9 = lambda name, id_, **kv: [x["msg"] for x in plant(name, "V9", lambda R: raw_edit(R, id_, lambda fm: fm.update(kv))) if x["code"] == "V9"]
        over = [x["msg"] for x in plant("a hand over its limit, the three kinds counted", "V9", lambda R: (
            raw_edit(R, wt, lambda fm: fm.update(held_by_root)),
            raw_edit(R, q3, lambda fm: fm.update(held_by_root)),
            raw_edit(R, heap, lambda fm: fm.update(held_by_root)))) if x["code"] == "V9"]
        expect("V9 counts an idea, a question and a task alike against the hand's limit", over == ["root holds 3 cards; limit 2"])
        expect("V9 fails a consumed idea in a hand, and a done task, with its owner or its drawn date",
               any("carries an owner or a drawn date" in m for m in v9("a consumed idea in a hand", wi, owner="root", drawn=today))
               and any("carries an owner or a drawn date" in m for m in v9("a done task in a deck", t1, owner="root"))
               and any("carries an owner or a drawn date" in m for m in v9("a done task with a drawn date", t1, drawn=today)))
        expect("V9 fails a held card with no owner, and one with no started date",
               any("has no owner" in m for m in v9("a held card with no owner", wt, owner=None, drawn=today, started=today))
               and any("has no started date" in m for m in v9("a held card with no started date", wt, owner="root", drawn=today, started=None)))
        expect("V9 fails a held card that carries a parking or a block, the block holding or not, and a card in a deck is no fault",
               any("parking or a block" in m for m in v9("a held task parked", wt, **held_by_root, parked={"date": today, "reason": "r", "revival": None}))
               and any("parking or a block" in m for m in v9("a held question blocked on a settled one", q3, **held_by_root, blocked_by={"date": today, "on": [q5], "reason": "r"}))
               and (lambda r: (raw_edit(r, wt, lambda fm: fm.update(owner="root", parked={"date": today, "reason": "r", "revival": None})),
                               not any(x["code"] == "V9" for x in validate(cfg, load_all(cfg), today)[0]))[1])(load_all(cfg)))
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(owner=None, parked=None))
        plant("a task's state of the model before v0.9.0", "V3", lambda R: raw_edit(R, wt, lambda fm: fm.update(state="ready")))
        plant("an active task, the state of the model before v0.9.0", "V3", lambda R: raw_edit(R, wt, lambda fm: fm.update(state="active")))
        plant("a started date in the future", "V20", lambda R: raw_edit(R, wt, lambda fm: fm.update(started="2999-01-01")))
        plant("a started date that is not a date", "V20", lambda R: raw_edit(R, q3, lambda fm: fm.update(started="then")))
        plant("a rank on a consumed idea", "V14", lambda R: raw_edit(R, i2, lambda fm: fm.update(rank=4)))
        plant("a card in a deck of an owner [hand] does not list", "V3", lambda R: raw_edit(R, q3, lambda fm: fm.update(owner="nobody")))
        plant("body not one sentence per line", "V19", lambda R: R[q].path.write_text(render(R[q].fm, "One sentence. Two sentences on a line.\n")))
        plant("a citation of a key the library does not hold", "V23",
              lambda R: R[q].path.write_text(render(R[q].fm, "As lib:nobody2000 states.\n")))
        plant("a citation of an extract the library's card does not carry", "V23",
              lambda R: R[q].path.write_text(render(R[q].fm, "As lib:jen1990#lemma states, and lib:jen1990#theorem9 does not.\n")))
        stub.write_text("raise SystemExit(3)\n")
        plant("a library that does not answer", "V23", lambda R: None)
        _, warnings, _ = validate(cfg, load_all(cfg), today)
        expect("a peer-reviewed item is unchecked, never failed, while the library does not answer",
               any(f"{fp}: peer-reviewed:jen1990#lemma: unchecked" in w for w in warnings))
        cfg.library_cmd = []
        recs = load_all(cfg)
        raw_edit(recs, q4, lambda fm: fm.update(blocked_by={"date": today, "on": [q5], "reason": "its answer"}))
        recs = load_all(cfg)
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        expect("a block whose records have all settled warns of nothing; the index lists no wait for it, and draw and find read it so",
               not any(q4 in w for w in validate(cfg, recs, today)[1]) and not blocked_now(cfg, recs, recs[q4], today)
               and "waits: blocked" not in idx and q4 not in ids(["find", "--blocked"]))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(blocked_by={"date": today, "on": ["2026-09-01"], "reason": "its tag"}))
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(due="2026-09-01"))
        _, warnings, _ = validate(cfg, load_all(cfg), today)
        expect("a due date that has passed is warned of, a block's date that has passed is not",
               any(f"{wt}: due 2026-09-01 has passed" in w for w in warnings) and not any(q4 in w for w in warnings))
        was = {k: load_all(cfg)[wt][k] for k in ("state", "references")}
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(state="done", references=[q4]))
        parked_q4, checked_q4 = load_all(cfg)[q4]["parked"], load_all(cfg)[q4]["checked"]  # a parked question draws no such warning, so the tests below read it unparked
        was_body = load_all(cfg)[wt].body

        def closed_on(day):
            """The task `wt` closed on `day`: the resolution note and the `closed` date `flow make` writes under the day."""
            r = load_all(cfg)[wt]
            r.body = was_body
            append_note(r, day, "resolution:", "It is done.")
            r.fm["closed"] = {"date": day}
            r.path.write_text(render(r.fm, r.body))

        WARN = (f"{q4}: its tasks are all closed and it was not read since: answer it, mint a task "
                f"(`flow task TITLE --summary S --ref {q4}`), park it, or `flow checked {q4}`")
        named = lambda: WARN in validate(cfg, load_all(cfg), today)[1]
        in_section = lambda: re.search(rf"## Tasks all closed, not read since\n\n(?:- .*\n)*?- `{q4}` — .*\[1 tasks, all closed\]", cfg.index.read_text(encoding="utf-8"))
        closed_on(today)
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(parked=None, checked="2026-09-01"))
        run(["index"])
        expect("an open question whose every task is closed and which was not read since is warned of in the words of the rule, and the index's section says so",
               named() and in_section() and "Needs a task or an answer" not in cfg.index.read_text(encoding="utf-8"))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked=today))
        run(["index"])
        expect("a read on the day the last task closed counts as a read: the warning and the section both go",
               not named() and not in_section())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked="2026-09-24"))
        run(["checked", q4])
        run(["index"])
        expect("`flow checked` clears the warning and the section", not named() and not in_section())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked=None))
        expect("a question with no checked date is named", named())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked="2026-09-01"))
        closed_on("2026-09-20")
        expect("a read before the last task closed does not count: the question is named", named())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked="2026-09-21"))
        expect("a read after the last task closed counts", not named())
        r = load_all(cfg)[wt]
        r.body = was_body
        append_note(r, "2026-09-20", "resolution:", "It quotes a note:\n\n2026-12-30 — resolution:\n\nElsewhere.")
        r.fm["closed"] = {"date": "2026-09-20"}
        r.path.write_text(render(r.fm, r.body))
        expect("a task's closing day is `closed`'s date alone, and the doctor's reading of the note takes the first `resolution:` note, not one the resolution's own text quotes",
               task_closed_day(load_all(cfg)[wt]) == "2026-09-20" and resolution_day(load_all(cfg)[wt]) == "2026-09-20" and not named())
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(closed=None))
        expect("a done task with no `closed` has no closing day for the rule, whatever its body says", task_closed_day(load_all(cfg)[wt]) is None and not named())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked="2026-09-01"))
        closed_on(today)
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(owner="root", drawn=today))
        run(["index"])
        expect("a question held, worked as it stands, is not named by the warning and not listed by the section", not named() and not in_section())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(owner=None, drawn=None))
        run(["index"])
        expect("the same question put back in its deck is named again, warning and section alike", named() and in_section())
        was_q4 = load_all(cfg)[q4]["references"]
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(references=[]))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(references=[*was_q4, wt]))
        run(["index"])
        expect("planted: a question referencing a closed task that references nothing is named, and the index's section counts the task", named() and in_section())
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(state="open"))
        expect("planted: the same task open, the question referencing it is not warned of", not any(f"{q4}: its tasks" in w for w in validate(cfg, load_all(cfg), today)[1]))
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(state="done"))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(parked={"date": today, "reason": "set down", "revival": "when it matters"}))
        run(["index"])
        expect("a parked question whose every task is closed is not warned of, and not in the section", not named() and not in_section())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(parked=None))
        run(["index"])
        expect("the same question unparked is named again", named() and in_section())
        r = load_all(cfg)[wt]
        r.body = was_body
        r.path.write_text(render(r.fm, r.body))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked=checked_q4))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(parked=parked_q4))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(references=was_q4))
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(**was))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(blocked_by={"date": today, "on": ["2026-09-01", q3], "reason": "both"}))
        recs = load_all(cfg)
        said = [l for l in passed_dates(cfg, recs, today) if q4 in l]
        expect("a block on a passed date and an open record holds: state's line names what it still waits on",
               recs[q3]["state"] == "open" and said == [f"{rel(cfg, cfg.index)}: the block's date has passed: {q4} waits on 2026-09-01 no longer; it still waits on {q3}"])
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(blocked_by={"date": today, "on": ["2026-09-01", q5], "reason": "both"}))
        recs = load_all(cfg)
        said = [l for l in passed_dates(cfg, recs, today) if q4 in l]
        expect("once the rest of a block has settled, state's line names no wait left", len(said) == 1 and "still waits" not in said[0])
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(blocked_by={"date": today, "on": [q3], "reason": "needs its answer"}))
        run(["index"])
        # the library found with no command bound: by library.toml at the root, then the sibling skill or PATH
        with tempfile.TemporaryDirectory() as t2:
            r2 = Path(t2)
            do_init(r2, build_parser().parse_args(["init", "--log", "LOG.md"]))
            c2 = Config(r2)
            expect("init writes no directions file: directions are records, with a directory of their own",
                   not (r2 / "records" / "directions.md").exists() and (r2 / "records" / "directions").is_dir() and (r2 / "records" / "goals").is_dir())
            mdl = shutil.which("markdownlint")
            if mdl:  # init's files and the flow's writes, under the built-in configuration (no project one here)
                _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
                (r2 / "body.md").write_text("A sentence well past eighty characters, " + "and on " * 12 + "until it ends.\n", encoding="utf-8")
                rc, _ = dispatched(c2, ["idea", "A long sentence", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("a body sentence longer than 80 characters is written under the built-in configuration", rc == 0)
                dispatched(c2, ["task", "An upkeep", "--tag", "upkeep", "--due", "2026-12-01"], today=today, as_json=True, quiet=True)
                dispatched(c2, ["goal", "A goal"], today=today, as_json=True, quiet=True)
                dispatched(c2, ["direction", "A direction"], today=today, as_json=True, quiet=True)
                (r2 / "body.md").write_text("A line.\n## A heading with no blank line above it\n", encoding="utf-8")
                rc, pl = dispatched(c2, ["idea", "A violation", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("a write adding a violation of the built-in configuration is refused and reverted",
                       rc == 1 and len(list((r2 / "records" / "ideas").glob("*.md"))) == 1)
                msg = pl["problems"][0]["msg"]
                expect("the refusal says that nothing was written and that the id a mint names is not taken, and adds no fix line for a rule of another kind",
                       "nothing was written, and idea-0002 is not taken (the next mint may get it)" in msg and "MD022" in msg
                       and "MD032:" not in msg and "MD033:" not in msg)
                (r2 / "body.md").write_text("A line before a list.\n- one\n- two\n", encoding="utf-8")
                rc, pl = dispatched(c2, ["idea", "A list", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("planted: a list under a sentence line is refused, and one line gives the fix for MD032 alone",
                       rc == 1 and "MD032: a list needs a blank line before it and after it" in pl["problems"][0]["msg"]
                       and "MD033:" not in pl["problems"][0]["msg"])
                (r2 / "body.md").write_text("A line naming <cell> as prose.\n", encoding="utf-8")
                rc, pl = dispatched(c2, ["idea", "An element", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("planted: angle brackets in prose are refused, and one line gives the fix for MD033 alone",
                       rc == 1 and "MD033: angle brackets in prose" in pl["problems"][0]["msg"] and "MD032:" not in pl["problems"][0]["msg"]
                       and len(list((r2 / "records" / "ideas").glob("*.md"))) == 1)
                (r2 / "body.md").write_text("A line.\n## A heading with no blank line above it\n", encoding="utf-8")
                (r2 / "body.md").write_text("### A body that opens below a second-level heading\n\nA line.\n", encoding="utf-8")
                rc, _ = dispatched(c2, ["idea", "A deep opening", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("planted: a body opening at `###` is written, the record's title not counted as a heading by MD001", rc == 0)
                (r2 / "body.md").write_text("# A top heading in the body\n\nA line.\n", encoding="utf-8")
                rc, _ = dispatched(c2, ["idea", "A top heading", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("planted: a body holding a `#` heading is written, the record's title not counted as one by MD025", rc == 0)
                (r2 / "body.md").unlink()
                (r2 / "mdl.json").write_text(MDLINT_DEFAULT, encoding="utf-8")
                r = subprocess.run([mdl, "-c", str(r2 / "mdl.json")] + [str(f) for f in sorted(r2.rglob("*.md"))], capture_output=True, text=True)
                expect("the files init writes, and an index with records, a due task, a goal and a direction, pass the built-in configuration", r.returncode == 0)
                if r.returncode:
                    print("      ", (r.stdout + r.stderr).strip())
                (r2 / "mdl.json").unlink()
                _MDLINT_STANDIN[0] = True
            elif os.environ.get("CI"):
                expect("markdownlint is on PATH in CI, where the built-in configuration is tested", False)
            else:
                print("  --  the built-in markdownlint configuration not tested: no markdownlint on PATH")
            if os.name != "nt":  # the command mdlint_cmd chooses, with stand-ins for the two linters on the PATH (nothing is run)
                _MDLINT_STANDIN[0] = False  # these ask mdlint_cmd and mdlint_many themselves
                stubs = r2 / "stubs"
                stubs.mkdir()
                for name in ("markdownlint", "markdownlint-cli2"):
                    (stubs / name).write_text("#!/bin/sh\nexit 0\n")
                    (stubs / name).chmod(0o755)
                was_path, was_cfg = os.environ["PATH"], c2.mdlint_config
                said = io.StringIO()

                def chosen(*root_files, cli2=True, bound=None):
                    for f in root_files:
                        (r2 / f).write_text("{}\n", encoding="utf-8")
                    only = [str(stubs)] if cli2 else [str(stubs / "only-markdownlint")]
                    if not cli2:
                        (stubs / "only-markdownlint").mkdir(exist_ok=True)
                        (stubs / "only-markdownlint" / "markdownlint").write_text("#!/bin/sh\nexit 0\n")
                        (stubs / "only-markdownlint" / "markdownlint").chmod(0o755)
                    os.environ["PATH"] = os.pathsep.join(only)
                    c2.mdlint_config = bound
                    _MDLINT_SAID.clear()
                    said.seek(0)
                    said.truncate()
                    try:
                        with contextlib.redirect_stderr(said):
                            cmd = mdlint_cmd(c2)
                            mdlint_done()
                    finally:
                        os.environ["PATH"] = was_path
                        c2.mdlint_config = was_cfg
                        for f in root_files:
                            (r2 / f).unlink()
                    return [Path(c).name if i == 0 else c for i, c in enumerate(cmd)] if cmd else cmd

                expect("a root holding a .markdownlint-cli2 file and no plain one is linted by markdownlint-cli2 where it is installed, on no -c and with nothing said",
                       chosen(".markdownlint-cli2.jsonc") == ["markdownlint-cli2"] and said.getvalue() == "")
                cmd = chosen(".markdownlint-cli2.yaml", cli2=False)
                expect("without markdownlint-cli2 the flow's built-in rules lint it, and one line says the file is not read by markdownlint",
                       cmd[:2] == ["markdownlint", "-c"] and said.getvalue().count("\n") == 1
                       and ".markdownlint-cli2.yaml is not read by `markdownlint`" in said.getvalue() and "built-in rules" in said.getvalue())
                expect("a plain file beside the cli2 one is read by markdownlint as before: no -c, nothing said",
                       chosen(".markdownlint-cli2.yaml", ".markdownlint.json") == ["markdownlint"] and said.getvalue() == "")
                cmd = chosen(".markdownlint-cli2.yaml", "bound.json", bound="bound.json")
                expect("a configuration the project binds comes before the cli2 file: markdownlint with -c on it, nothing said",
                       cmd[:2] == ["markdownlint", "-c"] and cmd[2].endswith("bound.json") and said.getvalue() == "")
                (stubs / "markdownlint-cli2").write_text("#!/bin/sh\necho 'records/x.md:3 error MD012/no-multiple-blanks Multiple consecutive blank lines'\nexit 1\n")
                (r2 / ".markdownlint-cli2.jsonc").write_text("{}\n", encoding="utf-8")
                os.environ["PATH"] = str(stubs)
                try:
                    found = mdlint_many(c2, [r2 / "records" / "x.md"])
                finally:
                    os.environ["PATH"] = was_path
                    (r2 / ".markdownlint-cli2.jsonc").unlink()
                expect("a line of markdownlint-cli2, which names a file from the root, is read as the file's own",
                       found is not None and found[r2 / "records" / "x.md"][0] == Counter({"MD012": 1}))
                _MDLINT_STANDIN[0] = True
            expect("with no library.toml the flow asks no library and says why", c2.library_cmd == [] and "no library.toml" in c2.library_route)
            (r2 / "library.toml").write_text("", encoding="utf-8")
            c2 = Config(r2)
            sibling = Path(__file__).resolve().parent.parent.parent / "library" / "scripts" / "library.py"
            expect("with library.toml at the root the library skill beside this one comes first, else PATH",
                   c2.library_cmd == ([sys.executable, str(sibling)] if sibling.is_file() else [shutil.which("library")] if shutil.which("library") else []))
            (r2 / "flow.toml").write_text((r2 / "flow.toml").read_text(encoding="utf-8").replace('# command = ["library"]', 'command = []'), encoding="utf-8")
            c2 = Config(r2)
            expect("command = [] asks no library", c2.library_cmd == [] and c2.library_route == "disabled in flow.toml")
        reportable = set(re.findall(r'bad\("(V\d+)"', SOURCE)) | set(re.findall(r'"code": "(V\d+)"', SOURCE)) \
            | set(re.findall(r'else "(V\d+)", r, f"a ', SOURCE))
        expect(f"every code the check can report is planted ({', '.join(sorted(reportable - planted)) or 'none missing'})",
               reportable <= planted)
        _, _, cov = validate(cfg, load_all(cfg), today)
        expect("with no library bound the coverage says so", cov["library"] is None)
        # the cold-start bundle and the page manifest
        (root / "WORKLOG.md").write_text("# Log\n\n## 2026-09-25 — the top entry\n\n**State.** All is well.\n\n## 2026-09-24 — older\n\nx\n")
        cfg.log = root / "WORKLOG.md"
        (root / "INBOX.md").write_text("# Inbox\n\n- one item\n")
        dispatched(cfg, ["draw", wt, "--owner", "root"], today=today, as_json=True, quiet=True)
        dispatched(cfg, ["index"], today=today, as_json=True, quiet=True)
        lines, more = state_lines(cfg, recs=load_all(cfg), today=today)
        expect("state prints the inbox, the due list, the ranked list, the hands, the dates that have passed and the top log entry with FILE:LINE",
               any(l.startswith("INBOX.md:3:") and "one item" in l for l in lines)
               and any("## Due" in l for l in lines) and any("## Next (ranked)" in l for l in lines) and any(wt in l and "## Hand" not in l for l in lines)
               and any(f"due 2026-09-01 has passed: {wt}" in l for l in lines)
               and any(l.startswith("WORKLOG.md:") and "the top entry" in l for l in lines)
               and not any("older" in l for l in lines) and more is None)
        with tempfile.TemporaryDirectory() as t3:  # a project of its own: the goals and directions are closed by now in this one
            r3 = Path(t3)
            do_init(r3, build_parser().parse_args(["init", "--log", "LOG.md"]))
            c3 = Config(r3)
            quiet = lambda argv: dispatched(c3, argv, today=today, as_json=True, quiet=True)
            lines3 = state_lines(c3, recs=load_all(c3), today=today)[0]
            expect("state prints no goal or direction line where there are none", not any("## Goals" in l or "## Directions" in l for l in lines3))
            (r3 / "INBOX.md").write_text("# Inbox\n\n\n", encoding="utf-8")
            empty3 = lambda ls: [l for l in ls if l.startswith("INBOX.md")]
            expect("state says in one line that the inbox is empty where it holds only its heading, with the comment init writes under it, and prints none of its lines",
                   empty3(lines3) == ["INBOX.md: the inbox is empty"] and lines3[lines3.index("INBOX.md: the inbox is empty") + 1] == "")
            expect("the same with blank lines under the heading",
                   empty3(state_lines(c3, recs=load_all(c3), today=today)[0]) == ["INBOX.md: the inbox is empty"])
            (r3 / "INBOX.md").write_text("# Inbox\n\n- an item\n", encoding="utf-8")
            expect("and each line of an inbox with an item, the heading's too, with its line number",
                   [l for l in state_lines(c3, recs=load_all(c3), today=today)[0] if l.startswith("INBOX.md")]
                   == ["INBOX.md:1: # Inbox", "INBOX.md:2: ", "INBOX.md:3: - an item"])
            g3 = quiet(["goal", "Reach the far shore"])[1]["created"][0]
            d3 = quiet(["direction", "Along the coast"])[1]["created"][0]
            quiet(["question", "A question the goal needs", "--summary", "S.", "--serves", g3])
            lines3 = state_lines(c3, recs=load_all(c3), today=today)[0]
            at = lambda needle: next(i for i, l in enumerate(lines3) if needle in l)
            expect("state prints each open goal and direction as its index line with FILE:LINE before the ranked list, and not the questions serving it",
                   any(l.startswith("records/INDEX.md:") and f"`{g3}` — Reach the far shore" in l for l in lines3)
                   and any(l.startswith("records/INDEX.md:") and f"`{d3}` — Along the coast" in l for l in lines3)
                   and not any("A question the goal needs" in l for l in lines3)
                   and at("## Goals") < at("## Next (ranked)") and at("## Directions") < at("## Next (ranked)"))
        far = dispatched(cfg, ["task", "a chore due in December", "--due", "2026-12-01"], today=today, as_json=True, quiet=True)[1]["created"][0]
        cfg.due_within = 7
        lines, _ = state_lines(cfg, recs=load_all(cfg), today=today)
        expect("[index] due_within narrows state's due list to the window and the passed dates, and says how many more the index lists",
               any(wt in l and "due 2026-09-01" in l for l in lines) and not any(far in l for l in lines)
               and any("1 more due after 2026-10-02, beyond [index] due_within = 7 day(s)" in l for l in lines)
               and far in cfg.index.read_text(encoding="utf-8"))
        idx = cfg.index.read_text(encoding="utf-8")
        cfg.index.write_text(idx.replace("[due 2026-12-01]", "[due: 1 December]"), encoding="utf-8")
        lines, _ = state_lines(cfg, recs=load_all(cfg), today=today)
        cfg.index.write_text(idx, encoding="utf-8")
        cfg.due_within = None
        expect("the window is the records' due dates, the index's lines named by id, however a line writes its date",
               not any(far in l for l in lines) and any("1 more due after 2026-10-02" in l for l in lines))
        dispatched(cfg, ["remove", far, "--reason", "it stood here to test the window"], today=today, as_json=True, quiet=True)
        lines, more = state_lines(cfg, 0, 200)
        expect("state stops at the budget and names the continuation", more is not None and len(lines) < 10)
        lines, more = state_lines(cfg, 0, 5)
        expect("a line longer than the budget is printed alone, and the continuation moves past it", len(lines) == 1 and more == 1)
        pm = pages_manifest(cfg)
        expect("the page manifest names a mount, routes and an id pattern",
               pm["mount"] == "/flow" and any(r["view"] == "record" for r in pm["routes"])
               and re.search(pm["links"][0]["pattern"], "see question-0003 here") and re.search(pm["links"][0]["pattern"], "goal-0001"))

    # front matter: what PyYAML wrote reads back, and what is written reads back unchanged
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "flow.toml").write_text(SELFTEST_TOML)
        (root / "research" / "questions").mkdir(parents=True)
        pyyaml_text = (
            "---\nid: question-0001\ntype: question\nkind: question\nstate: open\n"
            "title: 'Design round: the split, with a ''quoted'' word'\nderived_from:\n- idea-0001\nparent: null\nsize: medium\n"
            "kill: the author's words, and lib:jen1990 cited\nchecked: '2026-10-22'\nparked:\n  date: '2026-10-01'\n  reason: waiting\n"
            "  revival: null\nrank: 2\nwhy_now: x\nfirst_move: a \"double\" one\ndirection: null\nanswered_by: []\nabandoned: null\n"
            "origin: current\nsource: null\ncreated: '2026-10-05'\ntags: []\n---\n\nA body.\n")
        path = root / "research" / "questions" / "question-0001-x.md"
        path.write_text(pyyaml_text)
        r = parse(path)
        expect("PyYAML's single quotes, doubled quotes, plain scalars, ints and maps read back",
               r["title"] == "Design round: the split, with a 'quoted' word" and r["kill"] == "the author's words, and lib:jen1990 cited"
               and r["checked"] == "2026-10-22" and r["rank"] == 2 and r["parked"] == {"date": "2026-10-01", "reason": "waiting", "revival": None}
               and r["first_move"] == 'a "double" one' and r["answered_by"] == [] and r["parent"] is None)
        expect("the record renders back byte for byte", render(r.fm, r.body) == pyyaml_text)
        path.write_text("\ufeff" + pyyaml_text.split("\n---\n\n")[0] + "\n---")
        expect("a byte-order mark and a closing fence with no newline after it read", parse(path)["rank"] == 2 and parse(path).body == "")
        d = load_front('a: "tab\\there \\"q\\""\nb: \'two\n\n  lines\'\nc: \'one\n  folded\'\nd: x', "t")
        expect("PyYAML's double-quoted escapes and multi-line single-quoted scalars read back",
               d == {"a": 'tab\there "q"', "b": "two\nlines", "c": "one folded", "d": "x"})
        d = load_front('a: plain words\n  folded\nb: "tab\\there\\\n  \\ next"\nc:\n- an item\n  folded\n- \'two\n\n  lines\'\n'
                       'd:\n  reason: a reason\n    folded\ne: x', "t")
        expect("PyYAML's values folded at 80 columns read back: plain, double-quoted, list items and map values",
               d == {"a": "plain words folded", "b": "tab\there next", "c": ["an item folded", "two\nlines"],
                     "d": {"reason": "a reason folded"}, "e": "x"})
        fm = {"a": "plain words, with a comma", "b": "with: a colon", "c": "2026-01-01", "d": "yes", "e": 7, "f": "", "g": "- leading",
              "h": "ends with colon:", "i": "has # hash", "j": "a\nnewline", "k": "it's", "l": "lib:key#ex", "m": True, "n": None, "o": "1.5"}
        back = load_front(dump_front(fm), "t")
        expect("every scalar shape round-trips", back == fm)
        expect("plain where PyYAML is plain, quoted where it quotes",
               dump_front({"a": fm["a"], "k": fm["k"], "l": fm["l"]}) == "a: plain words, with a comma\nk: it's\nl: lib:key#ex"
               and dump_front({"b": fm["b"], "c": fm["c"], "d": fm["d"], "o": fm["o"]}) == "b: 'with: a colon'\nc: '2026-01-01'\nd: 'yes'\no: '1.5'")

    # the cards' model: ideas, questions and tasks live in decks and hands, their standing calculated, their piles read from the state
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        cfg = Config(root)
        today, yesterday = "2026-11-13", "2026-11-12"
        (root / "res.md").write_text("Done.\n")
        res = str(root / "res.md")

        def go(argv, ok=True, day=today):
            rc, payload = dispatched(cfg, argv, today=day, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        mint = lambda argv, day=today: go(argv, day=day)["created"][0]
        card = lambda i: load_all(cfg)[i]
        stand = lambda i: standing_words(cfg, load_all(cfg), card(i), today)
        said = lambda p: p["problems"][0]["msg"]

        def usage_error(argv):
            with contextlib.redirect_stderr(io.StringIO()):
                try:
                    dispatched(cfg, argv, today=today, as_json=True, quiet=True)
                except SystemExit as e:
                    return e.code == 2
            return False

        # the decks: a card lands in the common deck unless it is minted for someone
        i1, q1, t1 = mint(["idea", "an idea"]), mint(["question", "a question", "--for", "agent"]), mint(["task", "a task", "--for", "owner"])
        t2, t3 = mint(["task", "a common task", "--for", "common"]), mint(["task", "another common task"])
        expect("a card is minted into the common deck, owner null, unless --for names an owner, whose deck it lands in; `common` names the common deck",
               [card(i)["owner"] for i in (i1, q1, t1, t2, t3)] == [None, "agent", "owner", None, None]
               and all(card(i)["drawn"] is None and card(i)["started"] is None and card(i)["state"] == "open" for i in (i1, q1, t1))
               and all(stand(i) == "ready" for i in (i1, q1, t1)))
        go(["task", "x", "--for", "nobody"], ok=False)
        try:
            (root / "bad.toml").write_text("[hand]\ncommon = 2\n")
            shutil.copy(root / "flow.toml", root / "flow.toml.keep")
            shutil.copy(root / "bad.toml", root / "flow.toml")
            Config(root)
            expect("flow.toml's [hand] refuses an owner named common, the word for the common deck", False)
        except Refused as e:
            expect("flow.toml's [hand] refuses an owner named common, the word for the common deck", "common" in str(e) and "common deck" in str(e))
        finally:
            shutil.copy(root / "flow.toml.keep", root / "flow.toml")

        # drawn into a hand: any of the three kinds, from the common deck or the draw's owner's own; `started` written the first time
        p = go(["draw", i1, "--owner", "agent"])
        expect("an idea is drawn into a hand like a task: owner, drawn and started written, the standing held",
               card(i1)["owner"] == "agent" and card(i1)["drawn"] == today and card(i1)["started"] == today and stand(i1) == "held"
               and p["records"][0]["standing"] == "held" and p["records"][0]["pile"] is None)
        p = go(["draw", i1, "--owner", "owner"], ok=False)
        expect("a card in a hand is refused, the holder named", "in agent's hand already" in said(p) and "flow pass" in said(p))
        p = go(["draw", t1, "--owner", "agent"], ok=False)
        expect("a card in another owner's deck is refused, `flow pass` named", "in owner's deck" in said(p) and "flow pass" in said(p))
        go(["draw", q1, "--owner", "agent"], day=yesterday)
        expect("a question is drawn from its owner's own deck", card(q1)["drawn"] == yesterday and card(q1)["started"] == yesterday and stand(q1) == "held")
        # return: out of the hand into the owner's deck, owner kept, the note required
        expect("return without a note is a usage error", usage_error(["return", q1]))
        go(["return", q1, "--note", "  "], ok=False)
        go(["return", q1, "--note", "nothing came of it today"])
        expect("return puts the card into its owner's deck: drawn cleared, owner and started kept, a returned note in the body, ready again",
               card(q1)["owner"] == "agent" and card(q1)["drawn"] is None and card(q1)["started"] == yesterday and stand(q1) == "ready"
               and card(q1).body.rstrip().endswith(f"{today} — returned: nothing came of it today"))
        p = go(["return", q1, "--note", "again"], ok=False)
        expect("return on a card in no hand says it is in its owner's deck already and advises no draw",
               f"{q1} is in agent's deck already, in no hand" in said(p) and "draw" not in said(p))
        with tempfile.TemporaryDirectory() as tb:  # a body read from any readable path: a pipe, as `--body <(...)` is, no regular file
            def refused_as(path):
                try:
                    read_body(path)
                except Refused as e:
                    return str(e)
            expect("a missing path is refused as it was, and a directory is refused too",
                   refused_as(str(Path(tb) / "no-such.md")) == f"body file not found: {Path(tb) / 'no-such.md'}"
                   and refused_as(tb) == f"body file is a directory: {tb}")
            (Path(tb) / "latin.md").write_bytes(b"\xff\xfe not utf-8\n")
            expect("a file that is not UTF-8 is refused in words, naming the byte, and not with a traceback",
                   "latin.md: not UTF-8 (invalid start byte at byte 0)" in (refused_as(str(Path(tb) / "latin.md")) or ""))
            if hasattr(os, "geteuid") and os.geteuid() != 0:
                (Path(tb) / "locked.md").write_text("x\n", encoding="utf-8")
                (Path(tb) / "locked.md").chmod(0)
                expect("an unreadable file is refused as one that cannot be read, not as one not found",
                       (refused_as(str(Path(tb) / "locked.md")) or "").startswith(f"body file cannot be read: {Path(tb) / 'locked.md'} ("))
            if os.name != "nt" and Path("/dev/fd").is_dir():
                rfd, wfd = os.pipe()
                os.write(wfd, "A body from a pipe.\n".encode())
                os.close(wfd)
                try:
                    expect("read_body reads a pipe, as `--body <(…)` names one", read_body(f"/dev/fd/{rfd}") == "A body from a pipe.\n")
                finally:
                    os.close(rfd)
        tx = go(["task", "a task removed before any return"])["created"][0]
        go(["remove", tx, "--reason", "it stood here to test a return"])
        p = go(["return", tx, "--note", "too late"], ok=False)
        expect("return on a closed card says it is in no deck and no hand, with nothing to return", f"{tx} is removed: a closed card is in no deck and no hand" in said(p))
        go(["draw", q1, "--owner", "agent"])
        expect("a second draw writes the new hold and keeps the first started date", card(q1)["drawn"] == today and card(q1)["started"] == yesterday)
        # pass: one transition between decks, a note required, out of any hand
        p = go(["pass", i1, "--to", "owner", "--note", "the person's to decide"])
        expect("pass moves a held card to another deck, out of its hand, started kept, the note dated `passed from A to B`",
               card(i1)["owner"] == "owner" and card(i1)["drawn"] is None and card(i1)["started"] == today and stand(i1) == "ready"
               and card(i1).body.rstrip().endswith(f"{today} — passed from agent to owner: the person's to decide") and p["notices"] == [])
        p = go(["pass", i1, "--to", "owner", "--note", "again"], ok=False)
        expect("pass refuses a card in that deck already", "in owner's deck already" in said(p))
        p = go(["pass", q1, "--to", "agent", "--note", "again"], ok=False)
        expect("pass to the owner whose hand holds the card is a return, named", "flow return" in said(p))
        go(["pass", t1, "--to", "common", "--note", "  "], ok=False)
        go(["pass", t1, "--to", "nobody", "--note", "n"], ok=False)
        expect("pass without a note is a usage error", usage_error(["pass", t1, "--to", "common"]))
        r = subprocess.run([sys.executable, __file__, "--root", str(root), "pass", t1, "--to", "common", "--note", "nobody is on it"],
                           capture_output=True, text=True)
        expect("the command line reads `pass --to` as the pass's flag, never as an abbreviation of the global --today",
               r.returncode == 0 and card(t1)["owner"] is None and card(t1)["drawn"] is None and "passed from owner to common" in card(t1).body)
        flow_cmd = [sys.executable, __file__, "--root", str(root), "--today", today]
        was_clean = subprocess.run(flow_cmd + ["check"], capture_output=True, text=True).returncode == 0
        pipe = subprocess.Popen([flow_cmd[0], "-u", *flow_cmd[1:]] + ["idea", "An idea minted with the output closed", "--summary", "s"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        pipe.stdout.close()  # unbuffered, so the first print meets the closed pipe, as `| head -1` goes
        pipe.wait()
        r = subprocess.run(flow_cmd + ["check"], capture_output=True, text=True)
        expect("a transition whose output is closed early still writes the index first: the check is as clean as before it",
               was_clean and r.returncode == 0 and any(x["title"] == "An idea minted with the output closed" for x in load_all(cfg).values()))
        for x in [x for x in load_all(cfg).values() if x["title"] == "An idea minted with the output closed"]:
            x.path.unlink()  # the tree goes on as it was
        dispatched(cfg, ["index"], today=today, as_json=True, quiet=True)
        p = go(["pass", t1, "--to", "common", "--note", "again"], ok=False)
        expect("a card passed to the common deck has owner null, and pass refuses the common deck's own", card(t1)["owner"] is None and "common deck already" in said(p))
        # a held card that must wait is returned by the park or the block in the same command, which says so
        go(["draw", t2, "--owner", "agent"])
        txt = text_of(cfg, ["block", t2, "--on", "the vendor's reply", "--reason", "needs the vendor"])
        expect("block on a held card returns it to its owner's deck in the same command and says so; its standing is blocked",
               card(t2)["drawn"] is None and card(t2)["owner"] == "agent" and stand(t2) == "blocked" and f"returned {t2} (left agent's hand for agent's deck; a blocked card is not held){dash_title(load_all(cfg), t2)}\n" in txt and f"changed {t2} (" in txt)
        go(["unblock", t2])
        expect("a block cleared leaves the card in its owner's deck until a draw", stand(t2) == "ready" and card(t2)["owner"] == "agent")
        go(["draw", t2, "--owner", "agent"])
        p = go(["park", t2, "--reason", "set down", "--revival", "when asked"])
        expect("park on a held card returns it too, `returned` in the answer; the standing is parked, and a parked card is not drawn",
               p["returned"] == [{"id": t2, "owner": "agent"}] and card(t2)["drawn"] is None and stand(t2) == "parked")
        go(["unpark", t2])
        go(["draw", t2, "--owner", "agent"])
        txt = text_of(cfg, ["park", t2, "--reason", "set down again", "--revival", "when asked"])
        expect("park on a held card says a parked card is not held, as block says a blocked one is not",
               f"returned {t2} (left agent's hand for agent's deck; a parked card is not held){dash_title(load_all(cfg), t2)}\n" in txt)
        go(["draw", t2, "--owner", "agent"], ok=False)
        go(["block", t3, "--on", "the release", "--reason", "r"])
        go(["park", t3, "--reason", "r", "--revival", "v"])
        expect("a card both parked and blocked reads `parked, blocked`", stand(t3) == "parked, blocked")
        p = go(["park", i1, "--reason", "r", "--revival", "v"], ok=False)
        expect("an idea is never parked or blocked", "never parked or blocked" in said(p))
        go(["unpark", t3])
        go(["unblock", t3])
        go(["unpark", t2])
        raw = load_all(cfg)[t3]
        raw.fm.update(owner="agent", drawn=today, started=today, parked={"date": today, "reason": "r", "revival": None})
        raw.path.write_text(render(raw.fm, raw.body))
        expect("a held card carrying a wait fails the check, V9", any(x["code"] == "V9" and "parking or a block" in x["msg"] for x in validate(cfg, load_all(cfg), today)[0]))
        raw.fm.update(owner=None, drawn=None, started=None, parked=None)
        raw.path.write_text(render(raw.fm, raw.body))
        go(["index"])
        # the hand's limit counts the three kinds
        cfg.hand["agent"] = 2
        go(["draw", t3, "--owner", "agent"])  # q1 is in the hand already
        p = go(["draw", t2, "--owner", "agent"], ok=False)
        expect("the hand's limit counts the three kinds alike", "hand is full (2 of 2)" in said(p))
        cfg.hand["agent"] = 4
        go(["return", t3, "--note", "the limit was a test"])
        go(["return", q1, "--note", "the limit was a test"])
        # ranks: an idea is ranked beside a question and a task, in every form
        go(["rank", i1, "1"])
        go(["rank", q1, "2"])
        go(["rank", t3, "3"])
        go(["rank", "--set", t3, i1, q1])
        go(["rank", i1, "1", "--insert"])
        expect("an idea is ranked, by number, by --insert and by --set, like a question and a task",
               [card(x)["rank"] for x in (i1, t3, q1)] == [1, 2, 3])
        go(["draw", i1, "--owner", "owner"])
        txt = text_of(cfg, ["index", "--print"])
        expect("the index marks a held card on the ranked list with its holder, and lists each owner's deck beside the hand",
               "1. `" + i1 + "` — an idea\n   held by owner" in txt and "agent's deck, " in txt and f"- `{q1}` — a question [question" in txt)
        # a task minted from a ranked question takes no place: ranks are written only by `flow rank`
        go(["rank", "--set", t3, q1])
        qa = mint(["question", "a second ranked question"])
        go(["rank", qa, "3"])
        p = go(["task", "prove the lemma", "--ref", q1])
        ta = p["created"][0]
        expect("planted: a task minted --ref a ranked question gets no rank, and the ranked list stays as it was",
               card(ta)["rank"] is None and card(qa)["rank"] == 3 and card(q1)["rank"] == 2 and not p.get("ranked") and not p["reranked"]
               and card(ta)["owner"] is None)
        txt = text_of(cfg, ["task", "second move", "--ref", q1])
        tb = next(i for i in load_all(cfg) if i.startswith("task-") and card(i)["title"] == "second move")
        expect("the next task of the same question is unranked too, and the text prints no `ranked` or `re-ranked`",
               card(tb)["rank"] is None and "ranked" not in txt and card(qa)["rank"] == 3)
        tc = mint(["task", "with two questions", "--ref", qa, "--ref", q1])
        td = mint(["task", "from a task and an unranked idea", "--ref", ta, "--ref", i1])
        te = mint(["task", "from an unranked question", "--ref", mint(["question", "an unranked question"])])
        expect("no mint places a task: with two ranked questions, a task, an idea or an unranked question referenced, each is unranked",
               all(card(x)["rank"] is None for x in (tc, td, te)) and card(qa)["rank"] == 3)
        go(["rank", "--set", t3, q1, qa, tc])
        expect("a ranking places a task, as it places any card", [card(x)["rank"] for x in (t3, q1, qa, tc)] == [1, 2, 3, 4])
        go(["rank", tc, "--clear"])
        go(["check"])
        # closings: a card leaves its deck and its hand, keeps started, and goes to a pile
        go(["draw", tb, "--owner", "agent"])
        p = go(["remove", tb, "--reason", "r"], ok=False)
        expect("remove refuses a started task and names abort", "flow abort" in said(p) and "was started" in said(p))
        p = go(["abort", td, "--reason", "r"], ok=False)
        expect("abort refuses a task never started and names remove", "never started" in said(p) and "flow remove" in said(p))
        go(["return", tb, "--note", "later"])
        tm = mint(["task", "a task made at once"])
        p = go(["make", tm, "--resolution", res])
        expect("planted: make closes a task that is in no hand and was never drawn, saying nothing of the hand: archived, owner and drawn cleared, "
               "started still null, its resolution in the body, in the discard pile",
               card(tm)["state"] == "done" and card(tm)["owner"] is None and card(tm)["drawn"] is None and card(tm)["started"] is None
               and pile_of(card(tm)) == "discard" and "archive" in str(card(tm).path) and "resolution:" in card(tm).body
               and not any("hand" in str(x) for x in p["problems"]) and p["ok"])
        go(["abort", tb, "--reason", "a started task, in its deck", "--resolution", res])
        expect("abort takes a started task that is held or not: it is archived, owner and drawn cleared, started kept, in the graveyard",
               card(tb)["state"] == "aborted" and card(tb)["owner"] is None and card(tb)["drawn"] is None and card(tb)["started"] == today
               and "archive" in str(card(tb).path) and pile_of(card(tb)) == "graveyard" and card(tb)["rank"] is None)
        go(["draw", ta, "--owner", "agent"])
        go(["make", ta, "--resolution", res])
        expect("a task made is in the discard pile, in no deck and no hand", pile_of(card(ta)) == "discard" and card(ta)["owner"] is None and card(ta)["started"] == today)
        go(["remove", td, "--reason", "never started"])
        expect("a task removed, never started, is in the graveyard", pile_of(card(td)) == "graveyard" and card(td)["started"] is None)
        go(["check"])
        go(["draw", q1, "--owner", "agent"])
        go(["finding", "F", "--evidence", "reference:https://example.org/f", "--answers", q1])
        expect("a question answered is in the discard pile, its hand and its deck cleared, started kept, its rank closed up",
               pile_of(card(q1)) == "discard" and card(q1)["owner"] is None and card(q1)["drawn"] is None and card(q1)["started"] == yesterday)
        go(["reopen", q1, "--reason", "a second look"])
        expect("reopen brings the card back into the common deck, ready", card(q1)["owner"] is None and stand(q1) == "ready" and pile_of(card(q1)) is None)
        qw = mint(["question", "to be wrong"])
        go(["wrong", qw, "--reason", "badly put"])
        qi = mint(["question", "to be impossible"])
        go(["impossible", qi, "--by", next(i for i in load_all(cfg) if i.startswith("finding-"))])
        iw = mint(["idea", "an idea to consume"])
        go(["question", "from the idea", "--ref", iw])
        go(["rank", iw, "1", "--insert"])
        go(["draw", iw, "--owner", "agent"])
        go(["consume", iw])
        expect("an idea consumed is in the discard pile and leaves the ranked list; wrong is in the graveyard, impossible in the discard pile",
               pile_of(card(iw)) == "discard" and card(iw)["rank"] is None and card(iw)["owner"] is None and card(iw)["started"] == today
               and pile_of(card(qw)) == "graveyard" and pile_of(card(qi)) == "discard")
        ir = mint(["idea", "an idea to remove"])
        go(["rank", ir, "1", "--insert"])
        go(["remove", ir, "--reason", "r"])
        expect("an idea removed is in the graveyard and leaves the ranked list", pile_of(card(ir)) == "graveyard" and card(ir)["rank"] is None)
        go(["rank", ir, "1"], ok=False)
        # the views
        ready = [r["id"] for r in go(["find", "--ready"])["records"]]
        expect("find --ready lists the cards a refill may draw, of the three kinds, never a held, parked or blocked one",
               {q1, t3} <= set(ready) and i1 not in ready and ta not in ready and all(stand(i) == "ready" for i in ready)
               and {card(i).type for i in ready} >= {"question", "task"})
        go(["park", t3, "--reason", "r", "--revival", "v"])
        expect("a parked card is out of --ready and in --parked", t3 not in [r["id"] for r in go(["find", "--ready"])["records"]]
               and t3 in [r["id"] for r in go(["find", "--parked"])["records"]])
        go(["unpark", t3])
        expect("find --held lists the cards in a hand, of every kind", [r["id"] for r in go(["find", "--held"])["records"]] == [i1])
        deck_agent = [r["id"] for r in go(["find", "--deck", "agent"])["records"]]
        deck_common = [r["id"] for r in go(["find", "--deck", "common"])["records"]]
        expect("find --deck lists an owner's cards that are in no hand, --deck common the common deck's",
               t2 in deck_agent and i1 not in deck_agent and q1 in deck_common and i1 not in deck_common and t2 not in deck_common)
        go(["find", "--deck", "nobody"], ok=False)
        discard = [r["id"] for r in go(["find", "--pile", "discard"])["records"]]
        grave = [r["id"] for r in go(["find", "--pile", "graveyard"])["records"]]
        expect("find --pile lists a pile: done, consumed, answered and impossible in the discard, removed, aborted and wrong in the graveyard",
               {ta, iw, qi} <= set(discard) and {tb, td, qw, ir} <= set(grave) and not set(discard) & set(grave))
        go(["find", "--pile", "attic"], ok=False)
        for word in ("ready", "active"):
            p = go(["find", "--state", word], ok=False)
            expect(f"--state {word} is refused with the new way", "--ready" in said(p) and "--held" in said(p))
        txt = text_of(cfg, ["find", "--id", t3, "--id", ta])
        expect("find's rows show the standing of an open card and the pile of a closed one", f"{t3} | open (ready) |" in txt and f"{ta} | done (discard pile) |" in txt)
        txt = text_of(cfg, ["show", ta]) + text_of(cfg, ["show", i1])
        expect("show names a closed card's pile and an open card's standing and place",
               "pile: discard" in txt and "standing: held (in owner's hand)" in txt)
        # state: each owner's hand with the ages, each deck with its cards' standings, the common deck as a count
        lines = state_lines(cfg, recs=load_all(cfg), today="2026-11-16")[0]
        expect("state prints each owner's hand in full with the ages, each owner's deck with every card's standing, the common deck as a count",
               any("owner's hand: 1 held, no limit:" in l for l in lines) and any(f"{i1} — an idea (idea, drawn {today}, 3 days; started {today})" in l for l in lines)
               and any("agent's deck: " in l for l in lines) and any(f"{t2} — a common task (task, ready)" in l for l in lines)
               and any("the common deck: " in l and "on the ranked list above" in l for l in lines) and not any("## Hand" in l for l in lines))
        p = dispatched(cfg, ["state", "--check"], today="2026-11-16", as_json=True, quiet=True)[1]
        expect("state --check prints each held card with its drawn date and its age in days, and fails on none",
               any(h.startswith(f"owner: {i1}") and f"drawn {today}, 3 days" in h for h in p["hands"]) and not p["problems"])
        pm = pages_manifest(cfg)
        lst = next(r for r in pm["routes"] if r["path"] == "/flow/list")
        expect("the page manifest lists the standing and the new filters, and a task's live state is open",
               "standing" in lst["columns"] and "ready" in lst["flags"] and {"deck", "pile"} <= {p["name"] if isinstance(p, dict) else p for p in lst["params"]}
               and any(n["label"] == "Tasks" and "state=open" in n["path"] for n in pm["nav"]))
        go(["index"])
        expect("the cards' tree checks green", go(["check"])["problems"] == [])

    # the refill: a hand filled by rank to its limit, each ranked card passed over said with why
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        cfg = Config(root)
        today = "2026-11-13"

        def go(argv, ok=True):
            rc, payload = dispatched(cfg, argv, today=today, as_json=True, quiet=True)
            expect(" ".join(argv[:3]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        mint = lambda argv: go(argv)["created"][0]
        card = lambda i: load_all(cfg)[i]
        said = lambda p: p["problems"][0]["msg"]
        i1, tp, tb = mint(["idea", "an idea"]), mint(["task", "a parked task"]), mint(["task", "a blocked task"])
        qd, tr, qr = mint(["question", "in the person's deck", "--for", "owner"]), mint(["task", "a ready task"]), mint(["question", "a ready question"])
        tu, tz = mint(["task", "an unranked task"]), mint(["task", "one more ready task"])
        go(["park", tp, "--reason", "set down", "--revival", "when asked"])
        go(["block", tb, "--on", "2099-01-01", "--reason", "later"])
        go(["rank", "--set", i1, tp, tb, qd, tr, qr, tz])
        p = go(["draw", "--refill", "--owner", "agent"])
        expect("a refill draws by rank every ready card of the common deck or the owner's own, of the three kinds, and writes owner, drawn and started",
               [d["id"] for d in p["drawn"]] == [i1, tr, qr, tz] and all(card(i)["owner"] == "agent" and card(i)["drawn"] == today
                                                                          and card(i)["started"] == today for i in (i1, tr, qr, tz)))
        expect("a refill passes over the parked card, the card whose block holds and the card in the person's deck, each said with why, in rank order",
               p["skipped"] == [{"id": tp, "type": "task", "rank": 2, "why": "parked"},
                                {"id": tb, "type": "task", "rank": 3, "why": "blocked on 2099-01-01"},
                                {"id": qd, "type": "question", "rank": 4, "why": "in owner's deck"}])
        expect("a refill reports the hand's count and limit, and stops at the limit: the card ranked below it is not touched",
               p["hand"] == {"owner": "agent", "count": 4, "limit": 4, "room": 0} and card(tz)["drawn"] == today)
        go(["return", tz, "--note", "room again"])
        go(["rank", tz, "--clear"])
        p = go(["draw", "--refill", "--owner", "agent"])
        expect("a refill never draws an unranked card, even a ready one in the common deck, and says how many there are",
               p["drawn"] == [] and card(tz)["drawn"] is None and card(tu)["drawn"] is None and p["hand"]["count"] == 3 and p["hand"]["room"] == 1
               and p["unranked_ready"] == 2)
        txt = text_of(cfg, ["draw", "--refill", "--owner", "agent"])
        expect("the text lists each card in rank order, drawn or passed over, then the hand as `3 of 4` with the room left",
               "passed over " + tp + f" (rank 2, task){dash_title(load_all(cfg), tp)}\n  why: parked\n" in txt and "agent's hand: 3 of 4, room for 1" in txt
               and txt.index("passed over " + tb) < txt.index("passed over " + qd) and "unranked and a refill never draws one" in txt)
        go(["return", i1, "--note", "q"])
        go(["return", tr, "--note", "q"])
        go(["rank", tr, "1", "--insert"])
        go(["rank", tz, "7"])
        p = go(["draw", "--refill", "--owner", "agent"])
        expect("a refill fills a hand left under its limit by rank from the top: the card ranked first goes in first",
               [d["id"] for d in p["drawn"]] == [tr, i1, tz] and p["hand"]["count"] == 4)
        p = go(["draw", "--refill", "--owner", "agent"])
        txt = text_of(cfg, ["draw", "--refill", "--owner", "agent"])
        expect("a hand already full draws nothing and says so, exit 0", p["drawn"] == [] and p["changed"] == [] and p["hand"]["room"] == 0
               and "nothing drawn: agent's hand is full" in txt and "agent's hand: 4 of 4, full" in txt)
        p = go(["draw", "--refill", "--owner", "owner"], ok=False)
        expect("a refill is refused for a hand with no limit, the way to draw named", "no limit" in said(p) and "flow draw ID" in said(p))
        p = go(["draw", i1, "--refill", "--owner", "agent"], ok=False)
        expect("an ID with --refill is refused", "not both" in said(p))
        p = go(["draw", "--owner", "agent"], ok=False)
        expect("a draw with neither an ID nor --refill is refused", "--refill" in said(p))
        go(["draw", "--refill", "--owner", "nobody"], ok=False)
        go(["check"])

    # the doctor reads v0.8.0's shape: a task ready or active, a closed task with its drawn date, a question with no owner
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        cfg = Config(root)
        today = "2026-11-13"
        (root / "res.md").write_text("Done.\n")
        run8 = lambda argv: dispatched(cfg, argv, today=today, as_json=True, quiet=True)
        for argv in (["idea", "a drawn idea"], ["question", "a question"], ["task", "a ready task"], ["task", "an active task"],
                     ["task", "a closed task"], ["task", "a decision task", "--tag", "decision"]):
            run8(argv)
        for argv in (["draw", "idea-0001", "--owner", "agent"], ["draw", "task-0002", "--owner", "agent"], ["draw", "task-0003", "--owner", "agent"],
                     ["make", "task-0003", "--resolution", str(root / "res.md")]):
            run8(argv)
        recs = load_all(cfg)

        def v08(id_, fn):
            fm = dict(recs[id_].fm)
            fn(fm)
            recs[id_].path.write_text(render(fm, recs[id_].body))
        v08("idea-0001", lambda fm: (fm.pop("started"), fm.pop("rank")))
        v08("question-0001", lambda fm: [fm.pop(k) for k in ("owner", "drawn", "started")])
        v08("task-0001", lambda fm: fm.update(state="ready") or fm.pop("started"))
        v08("task-0002", lambda fm: fm.update(state="active") or fm.pop("started"))
        v08("task-0003", lambda fm: fm.update(drawn="2026-11-10") or fm.pop("started"))
        v08("task-0004", lambda fm: fm.update(state="ready") or fm.pop("started"))
        rc, pl = run8(["check"])
        expect("a v0.8.0 tree fails V3 on a task's old state, with `flow doctor` named",
               rc == 1 and any(x["code"] == "V3" and "'ready'" in x["msg"] and "flow doctor" in x["msg"] for x in pl["problems"]))
        rc, pl = run8(["doctor"])
        said8 = [x["was"] + " — " + x["now"] for x in pl["mechanical"]]
        expect("the doctor reads a task's ready and active as open, an active task's and a drawn idea's started from drawn, a closed task's drawn as started, "
               "and adds the fields the three kinds lack",
               pl["summary"].get("task-state") == 3 and pl["summary"].get("started") == 2 and pl["summary"].get("field") == 6
               and any("state: active — state: open, started: its drawn date" in x for x in said8)
               and any("drawn: 2026-11-10 on a task that is done — started: 2026-11-10 and drawn: null" in x for x in said8))
        if pl["summary"].get("task-state") != 3:
            print("      ", pl["summary"], "\n       ", "\n        ".join(said8))
        expect("the doctor's line on a decision task says the pass where it said the park",
               any("kind: decision" in x["msg"] and "flow pass T --to OWNER --note" in x["msg"] for x in pl["problems"]))
        rc, pl = run8(["doctor", "--fix"])
        recs = load_all(cfg)
        expect("doctor --fix writes the cards' fields: states open, the held cards stay held with their started, the closed task's day moved, a ready task in the common deck",
               pl["fixed"].get("task-state") == 3 and recs["task-0001"]["state"] == "open" and recs["task-0001"]["owner"] is None and recs["task-0001"]["started"] is None
               and recs["task-0002"]["state"] == "open" and recs["task-0002"]["owner"] == "agent" and recs["task-0002"]["drawn"] == today
               and recs["task-0002"]["started"] == today and recs["idea-0001"]["started"] == today and recs["idea-0001"]["drawn"] == today
               and recs["idea-0001"]["rank"] is None and recs["question-0001"]["owner"] is None and recs["question-0001"]["started"] is None
               and recs["task-0003"]["drawn"] is None and recs["task-0003"]["started"] == "2026-11-10" and recs["task-0003"]["owner"] is None
               and all(list(r.fm) == list(SCHEMA[r.type]) for r in recs.values()))
        rc, pl = run8(["pass", "task-0004", "--to", "owner", "--note", "the person's decision"])
        rc, pl = run8(["doctor"])
        expect("a decision task passed to the person's deck settles the doctor's line", not any("kind: decision" in x["msg"] for x in pl["problems"]))
        rc, pl = run8(["check"])
        expect("the migrated tree passes the check, and the hands hold what they held", rc == 0 and not pl["problems"]
               and [r.id for r in held_by(load_all(cfg), "agent")] == ["idea-0001", "task-0002"])
        rc, pl = run8(["doctor"])
        expect("and the doctor finds nothing left", rc == 0 and not pl["problems"] and not pl["mechanical"])

    # init: a fresh project, checked green at once
    for _ in (0,):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = argparse.Namespace(records="records", log=None, owner=None, force=False)
            written = do_init(root, a)
            cfg = Config(root)
            problems, _, cov = validate(cfg, load_all(cfg), "2026-10-23")
            expect("init: a tree that checks green",
                   not problems and cfg.kinds == TYPES and "flow.toml" in written
                   and all((cfg.research / d).is_dir() for d in ("archive", "findings", "goals", "directions")))
            rc, payload = dispatched(cfg, ["idea", "the first idea"], today="2026-10-23", as_json=True, quiet=True)
            expect("init: the first idea lands", rc == 0 and payload["created"] == ["idea-0001"])
            try:
                do_init(root, a)
                expect("init refuses over an existing flow.toml", False)
            except Refused:
                expect("init refuses over an existing flow.toml", True)

    # the bindings a hand writes: the defaults the kit knows no prover by, and the refusals
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "flow.toml").write_text("[hand]\nroot = 2\n")
        cfg = Config(root)
        expect("a bare flow.toml: records/, INBOX.md at the root, the five shipped evidence forms",
               cfg.records_name == "records" and cfg.inbox == root / "INBOX.md" and cfg.forms == SHIPPED_FORMS
               and cfg.ev_decl.match("src/Foo.agda#bar") and not cfg.ev_decl.match("papers/a.md#x"))
        expect("formal evidence with no formal.toml at the root is unchecked, not failed, and the coverage says why",
               cfg.resolvers["formal"] == ([], "no formal.toml at the root")
               and resolve_evidence(cfg, "formal:src/Foo.agda#bar", {}).startswith("unchecked: no resolver for formal (no formal.toml at the root)"))
        (root / "flow.toml").write_text("[evidence]\nmanifest = \"decls.txt\"\nmanifest_roots = \"lean\"\n")
        old = Config(root)
        expect("a flow.toml with the manifest bindings of the models before is read, and nothing refuses on them", old.resolvers["formal"][0] == [])
        for ev, why in (('[evidence.resolvers]\nstated = ["x"]\n', "resolves"), ('[evidence.resolvers]\nBench = ["x"]\n', "one lowercase word"),
                        ('[evidence.resolvers]\nformal = [1]\n', "list of strings"), ('[evidence]\nresolvers = "x"\n', "is a table")):
            (root / "flow.toml").write_text(ev)
            try:
                Config(root)
                said = ""
            except Refused as e:
                said = str(e)
            expect(f"flow.toml's resolvers refused: {why}", why in said)
        (root / "flow.toml").write_text('[evidence]\nforms = ["formal", "benchmark"]\n[evidence.resolvers]\nformal = "frm"\nbenchmark = ["bench", "run"]\nother = []\n')
        c4 = Config(root)
        expect("a bound command is the whole command: a string is one word, [] turns a form's resolver off, and a bound form is the resolver's",
               c4.resolvers == {"formal": (["frm"], "flow.toml's [evidence.resolvers]"), "benchmark": (["bench", "run"], "flow.toml's [evidence.resolvers]"),
                                "other": ([], "disabled in flow.toml's [evidence.resolvers]")}
               and c4.resolved == ("formal", "benchmark") and c4.opaque_forms == ("peer-reviewed", "formal", "benchmark"))
        # the formal resolver found as the library is: formal.toml at the root, then the plugin beside the research one in one of
        # three places, then PATH
        with tempfile.TemporaryDirectory() as t5:
            base = Path(t5)
            proj = base / "proj"
            proj.mkdir()
            words = lambda here: find_resolver(proj, here)
            expect("with no formal.toml at the root no resolver is looked for", words(base / "x" / "a" / "b" / "c" / "flow.py") == ([], "no formal.toml at the root"))
            (proj / "formal.toml").write_text("", encoding="utf-8")
            land = lambda d: (d / "skills" / "land" / "scripts").mkdir(parents=True) or (d / "skills" / "land" / "scripts" / "formal.py").write_text("")
            flow_at = lambda d: d / "skills" / "flow" / "scripts" / "flow.py"
            land(base / "checkout" / "formal")
            cmd, route = words(flow_at(base / "checkout" / "research"))
            expect("a checkout: the formal plugin beside the research plugin, asked `resolve --protocol`",
                   cmd == [sys.executable, str(base / "checkout" / "formal" / "skills" / "land" / "scripts" / "formal.py"), "resolve", "--protocol"]
                   and route == "the formal plugin beside the research plugin")
            land(base / "cache" / "formal" / "0.8.0")
            land(base / "cache" / "formal" / "0.7.0")
            cmd, route = words(flow_at(base / "cache" / "research" / "0.8.0"))
            expect("Claude Code's cache: the formal plugin of the same version, and no other",
                   cmd[1:2] == [str(base / "cache" / "formal" / "0.8.0" / "skills" / "land" / "scripts" / "formal.py")]
                   and route == "the formal plugin beside the research plugin")
            expect("the cache holds another version of formal only: not that one",
                   words(flow_at(base / "cache" / "research" / "0.9.0"))[1] != "the formal plugin beside the research plugin")
            land(base / "flat")
            cmd, route = words(base / "flat" / "skills" / "flow" / "scripts" / "flow.py")
            expect("skills installed flat: the land skill beside the flow skill", cmd[1:2] == [str(base / "flat" / "skills" / "land" / "scripts" / "formal.py")]
                   and route == "the land skill beside the flow skill")
            cmd, route = words(flow_at(base / "alone" / "research"))
            cmd, route = words(Path("/a/flow.py"))
            expect("a script shallower than four directories raises nothing: the places beside it are skipped, then PATH or none",
                   (cmd, route) == (([shutil.which("formal"), "resolve", "--protocol"], "the formal command on PATH") if shutil.which("formal")
                                    else ([], "formal.toml at the root but no formal plugin beside the research plugin or command on PATH")))
            expect("with none beside it: `formal` on PATH where there is one, else none and why",
                   (cmd, route) == (([shutil.which("formal"), "resolve", "--protocol"], "the formal command on PATH") if shutil.which("formal")
                                    else ([], "formal.toml at the root but no formal plugin beside the research plugin or command on PATH")))
        # a form of the project's own bound to a resolver: its targets are the resolver's, read as no path
        with tempfile.TemporaryDirectory() as t6:
            r6 = Path(t6)
            (r6 / "bres.py").write_text('import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({"protocol": 1, "items": {t: {"ok": True} if t == "run-1" '
                                        'else {"unchecked": "not run yet"} if t == "run-2" else {"ok": False, "why": "no such run"} for t in req["items"]}}))\n')
            (r6 / "flow.toml").write_text('[evidence]\nforms = ["benchmark", "reference"]\n[evidence.resolvers]\n'
                                          f'benchmark = [{json.dumps(sys.executable)}, "bres.py"]\n')
            (r6 / "results").mkdir()
            (r6 / "results" / "run-1").write_text("x\n")
            c6 = Config(r6)
            rc6 = lambda argv: dispatched(c6, argv, today="2026-09-25", as_json=True, quiet=True)
            expect("a bound form is held to form:target, the resolver's word taken: ok, unchecked, or refused with its why",
                   resolve_evidence(c6, "benchmark:run-1", {}) is None and resolve_evidence(c6, "benchmark:run-2", {}) == "unchecked: not run yet"
                   and resolve_evidence(c6, "benchmark:run-3", {}) == "no such run" and resolve_evidence(c6, "benchmark:../outside", {}) == "no such run")
            rc, pl = rc6(["finding", "ran", "--evidence", "benchmark:run-1", "benchmark:run-2", "reference:results/run-1"])
            rc_bad, _ = rc6(["finding", "ran", "--evidence", "benchmark:run-3"])
            expect("a mint takes the unchecked item and refuses the one the resolver refuses", rc == 0 and rc_bad == 1)
            rc, pl = rc6(["artifacts"])
            expect("the flow reads no path out of a bound form's target: only the reference is a path", [a["path"] for a in pl["artifacts"]] == ["results/run-1"])
            rc, pl = rc6(["find", "--refers", "run-1"])
            expect("find --refers names no record for a bound form's target taken as a path", rc == 0 and pl["records"] == [])
        (root / "flow.toml").write_text("[evidence]\nforms = [\"Peer Reviewed\"]\n")
        try:
            Config(root)
            expect("a form that is not one lowercase word is refused", False)
        except Refused as e:
            expect("a form that is not one lowercase word is refused", "forms" in str(e))
        a = argparse.Namespace(records="records", log="LOG.md", owner=["me"], force=True)
        written = do_init(root, a)
        cfg = Config(root)
        expect("init --log writes the log with a State paragraph, --owner the owner with a hand of four, the inbox, "
               "and the five shipped evidence forms",
               "LOG.md" in written and "**State.**" in (root / "LOG.md").read_text() and cfg.owners == ("me",) and cfg.hand == {"me": 4}
               and "INBOX.md" in written and cfg.forms == SHIPPED_FORMS and "task" not in cfg.raw and "finding" not in cfg.raw)
        lines, _ = state_lines(cfg)
        expect("flow state prints the new log's top entry", any("the flow set up" in ln for ln in lines))
        (root / "research").mkdir(exist_ok=True)
        txt = text_of(cfg, ["check"])
        expect("check says in words that no resolver is found for formal, and no register and no library is bound",
               "resolver formal unchecked (no formal.toml at the root)" in txt and "probe evidence unchecked (no register bound)" in txt
               and "library: none bound" in txt and "NOT CONFIGURED" not in txt)
        r = subprocess.run([sys.executable, __file__, "--help"], capture_output=True, text=True, cwd=tempfile.gettempdir())
        expect("--help works with no bindings file", r.returncode == 0 and "reopen" in r.stdout and "init" in r.stdout)
        with tempfile.TemporaryDirectory() as bare:
            (Path(bare) / "a.md").write_text("# A\n\nOne. Two on a line.\n", encoding="utf-8")
            r = subprocess.run([sys.executable, __file__, "reflow", "--check", "a.md"], capture_output=True, text=True, cwd=bare)
            expect("reflow --check runs where no flow.toml stands, with the built-in reflow", r.returncode == 1 and "a.md:3" in r.stdout)
            r = subprocess.run([sys.executable, __file__, "done", "task-0001"], capture_output=True, text=True, cwd=bare)
            expect("a guessed verb is answered with its way, not the list of every command",
                   r.returncode == 2 and "no command 'done'" in r.stderr and "`make T --resolution FILE`" in r.stderr and "idea, question" not in r.stderr)
            words = {w: subprocess.run([sys.executable, __file__, w, "x"], capture_output=True, text=True, cwd=bare) for w in ("capture", "frame", "refine")}
            expect("a command that went is answered with the new way: capture, frame and refine",
                   all(r.returncode == 2 for r in words.values()) and "`idea TITLE --summary S`" in words["capture"].stderr
                   and "`question TITLE --summary S`" in words["frame"].stderr and "`task TITLE --summary S --ref Q`" in words["refine"].stderr)
            r = subprocess.run([sys.executable, __file__, "chekced"], capture_output=True, text=True, cwd=bare)
            expect("a misspelt verb is answered with the nearest names", r.returncode == 2 and "the nearest: checked" in r.stderr)

    # the log written at its top and archived by month, a freeze checked, the other prose reflowed
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        cfg = Config(root)
        today = "2026-10-27"
        mdl = shutil.which("markdownlint")
        (root / "LOG.md").write_text("# Log\n\n## 2026-10-20 — set up\n\n**State.** Nothing is in flight.\n\n## 2026-09-30 — late\n\n"
                                     "**State.** Late.\n\n```text\n## 2026-01-01 — in a fence, no entry\n```\n\n## 2026-09-02 — early\n\n"
                                     "**State.** Early.\n\n## 2026-08-15 — august\n\n**State.** August.\n", encoding="utf-8")

        def go(argv, ok=True, day=today):
            rc, payload = dispatched(cfg, argv, today=day, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        entry = root / "entry.md"
        for text in ("**State.** No heading.\n", "## 2026-10-27 — no State paragraph\n\nA paragraph.\n",
                     "## 2026-10-19 — older than the top entry\n\n**State.** Old.\n", "## 2026-10-28 — tomorrow\n\n**State.** Not yet.\n",
                     "## 2026-10-27 — two\n\n**State.** One.\n\n## 2026-10-27 — entries\n\n**State.** Two.\n"):
            entry.write_text(text, encoding="utf-8")
            go(["log", "add", str(entry)], ok=False)
        before = (root / "LOG.md").read_text(encoding="utf-8")
        if mdl:
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            entry.write_text("## 2026-10-27 — glued\n**State.** A heading with no blank line below it.\n", encoding="utf-8")
            go(["log", "add", str(entry)], ok=False)
            expect("a log entry adding a markdownlint violation is refused and the log left as it was", (root / "LOG.md").read_text(encoding="utf-8") == before)
            _MDLINT_STANDIN[0] = True
        else:
            print("  --  a log entry's lint not tested: no markdownlint on PATH")
        entry.write_text("## 2026-10-27 — a label of the project's\n\n**State (round 3).** Labelled as the project does.\n", encoding="utf-8")
        go(["log", "add", str(entry)])
        expect("log add takes a State label with a parenthesis of the project's", "**State (round 3).** Labelled" in (root / "LOG.md").read_text(encoding="utf-8"))
        (root / "LOG.md").write_text(before, encoding="utf-8")
        entry.write_text("## 2026-10-27 — a longer label\n\n**State of the art.** Not the label.\n", encoding="utf-8")
        go(["log", "add", str(entry)], ok=False)
        entry.write_text("## 2026-10-27 — the round closed\n\n**State.** The round closed. Nothing is in flight.\n", encoding="utf-8")
        go(["log", "add", str(entry), "--freeze"])
        log = (root / "LOG.md").read_text(encoding="utf-8")
        expect("log add writes the entry at the top under the title, reflowed, a bold label kept with its sentence",
               log.startswith("# Log\n\n## 2026-10-27 — the round closed\n\n**State.** The round closed.\nNothing is in flight.\n\n**Freeze.** 2026-10-27.\n\n## 2026-10-20 — set up\n")
               and log.endswith(before.split("\n\n", 1)[1]))
        go(["log", "archive", "--before", "2026-10-28"], ok=False)  # the top entry stays
        go(["log", "archive", "--before", "2026-08-01"], ok=False)  # nothing older
        go(["log", "archive", "--before", "soon"], ok=False)
        go(["log", "archive", "--before", "2026-09-15"])
        go(["log", "archive", "--before", "2026-10-01"])
        arch, log = root / "LOG-archive", (root / "LOG.md").read_text(encoding="utf-8")
        expect("log archive moves the older entries verbatim, newest first, one file per month, a second run merged into its month",
               sorted(p.name for p in arch.iterdir()) == ["2026-08.md", "2026-09.md"]
               and (arch / "2026-09.md").read_text(encoding="utf-8") == "# Log — 2026-09\n\n## 2026-09-30 — late\n\n**State.** Late.\n\n"
               "```text\n## 2026-01-01 — in a fence, no entry\n```\n\n## 2026-09-02 — early\n\n**State.** Early.\n")
        expect("and leaves one pointer under the log's title, dated by the latest run",
               log.startswith("# Log\n\nEntries dated before 2026-10-01 are archived verbatim, newest first, one file per month in "
                              "[LOG-archive/](LOG-archive/).\n\n## 2026-10-27 — the round closed\n")
               and log.count("Entries dated before") == 1 and "## 2026-09" not in log)
        (root / "LOG.md").write_text(log + "\n## Notes\n\nAn undated heading.\n", encoding="utf-8")
        go(["log", "archive", "--before", "2026-10-25"], ok=False)  # an entry with no date
        (root / "LOG.md").write_text(log, encoding="utf-8")
        cfg.log = None
        go(["log", "add", str(entry)], ok=False)  # no log bound
        # a log with front matter, a four-backtick fence holding a shorter one, and link definitions closing it
        cfg.log, cfg.log_archive = root / "L2.md", root / "L2-archive"
        cfg.log.write_text("---\n# a YAML comment, no title\nkind: log\n---\n\n## 2026-10-20 — kept\n\n**State.** Kept.\n\n"
                           "## 2026-09-10 — moved\n\n**State.** Moved.\n\n````text\n```\n## 2026-01-01 — inside the fence\n````\n\n"
                           "[ref]: https://example.org\n", encoding="utf-8")
        go(["log", "archive", "--before", "2026-10-01"])
        expect("planted: log archive reads a log's front matter as none of its title, puts the pointer under it, keeps a fence "
               "open until a run as long closes it, and leaves the link definitions closing the log in it",
               cfg.log.read_text(encoding="utf-8") == "---\n# a YAML comment, no title\nkind: log\n---\n\nEntries dated before 2026-10-01 "
               "are archived verbatim, newest first, one file per month in [L2-archive/](L2-archive/).\n\n## 2026-10-20 — kept\n\n"
               "**State.** Kept.\n\n[ref]: https://example.org\n"
               and (cfg.log_archive / "2026-09.md").read_text(encoding="utf-8") == "# Log — 2026-09\n\n## 2026-09-10 — moved\n\n"
               "**State.** Moved.\n\n````text\n```\n## 2026-01-01 — inside the fence\n````\n")
        # the link definitions closing the log given to the files that use them, into a month's file closed by its own
        cfg.log, cfg.log_archive = root / "L4.md", root / "L4-archive"
        cfg.log.write_text("# Log\n\n## 2026-10-20 — kept\n\n**State.** Kept, as [both] say.\n\n## 2026-09-10 — moved\n\n"
                           "**State.** Moved, as [Both] and [the spec] say.\n\n[both]: https://example.org/both\n"
                           "[the spec]: https://example.org/spec\n[unused]: https://example.org/unused\n", encoding="utf-8")
        cfg.log_archive.mkdir()
        (cfg.log_archive / "2026-09.md").write_text("# Log — 2026-09\n\n## 2026-09-05 — earlier\n\n**State.** See [old].\n\n"
                                                    "[old]: https://example.org/old\n", encoding="utf-8")
        go(["log", "archive", "--before", "2026-10-01"])
        expect("planted: log archive keeps the link definitions closing a month's file it merges into, moves to it a definition "
               "only an archived entry uses, copies one the log uses too, and leaves an unused one in the log",
               cfg.log.read_text(encoding="utf-8") == "# Log\n\nEntries dated before 2026-10-01 are archived verbatim, newest first, "
               "one file per month in [L4-archive/](L4-archive/).\n\n## 2026-10-20 — kept\n\n**State.** Kept, as [both] say.\n\n"
               "[both]: https://example.org/both\n[unused]: https://example.org/unused\n"
               and (cfg.log_archive / "2026-09.md").read_text(encoding="utf-8") == "# Log — 2026-09\n\n## 2026-09-10 — moved\n\n"
               "**State.** Moved, as [Both] and [the spec] say.\n\n## 2026-09-05 — earlier\n\n**State.** See [old].\n\n"
               "[old]: https://example.org/old\n[both]: https://example.org/both\n[the spec]: https://example.org/spec\n")
        if mdl:  # a violation the archive file alone would have: both files stay as they were
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            cfg.log, cfg.log_archive = root / "L3.md", root / "L3-archive"
            cfg.log.write_text("# Log\n\n## 2026-10-20 — kept\n\n**State.** Kept.\n\n## 2026-09-12 — twice\n\n**State.** Moved.\n", encoding="utf-8")
            cfg.log_archive.mkdir()
            (cfg.log_archive / "2026-09.md").write_text("# Log — 2026-09\n\n## 2026-09-12 — twice\n\n**State.** An earlier copy.\n", encoding="utf-8")
            files = lambda: (cfg.log.read_text(encoding="utf-8"), (cfg.log_archive / "2026-09.md").read_text(encoding="utf-8"))
            had = files()
            go(["log", "archive", "--before", "2026-10-01"], ok=False)
            expect("planted: a log archive whose archive file alone trips markdownlint (MD024) leaves the log and the file as they were",
                   files() == had)
            _MDLINT_STANDIN[0] = True
        else:
            print("  --  a log archive's lint not tested: no markdownlint on PATH")
        cfg.log, cfg.log_archive = root / "LOG.md", root / "LOG-archive"

        # the freeze: decided where git and the log can say, and said where they cannot
        with tempfile.TemporaryDirectory() as t2:
            do_init(Path(t2), build_parser().parse_args(["init", "--log", "LOG.md"]))
            c2 = Config(Path(t2))
            if git(c2, "rev-parse", "--is-inside-work-tree") is None:
                rc, pl = dispatched(c2, ["state", "--check"], today=today, as_json=True, quiet=True)
                expect("state --check outside a work tree says the log's part is not decided and exits 2",
                       rc == 2 and any("git is absent" in u for u in pl["undecided"]) and pl["checked"] == [] and not pl["problems"]
                       and pl["remote"] is None and "no git remote" not in text_of(c2, ["state", "--check"], day=today))
                expect("state prints no git line outside a work tree", not any(l.startswith("git:") for l in state_lines(c2, recs=load_all(c2), today=today)[0]))
        if shutil.which("git"):
            gitc = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false"]
            for argv in (["init", "-q"], ["add", "-A"], ["commit", "-q", "--no-verify", "-m", "the log"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            p = go(["state", "--check"])
            expect("state --check passes a clean freeze and says what it checked", not p["problems"] and len(p["checked"]) == 3 and not p["undecided"])
            expect("state --check lists the steps that are the session's own, the checklist the freeze's report answers",
                   p["session_steps"] == list(SESSION_STEPS) and len(SESSION_STEPS) == 4
                   and all(f"  [ ] {s}" in text_of(cfg, ["state", "--check"]) for s in SESSION_STEPS))
            idea = go(["idea", "an idea"])["records"][0]["path"]
            p = go(["state", "--check"], ok=False)
            expect("planted: a record changed since the top entry's commit that no entry names fails the freeze",
                   [x["path"] for x in p["problems"]] == [idea])
            p = go(["touched", "--unnamed"])
            expect("touched --unnamed lists the record the freeze would fail on, with what the log's entry names it by",
                   [x["path"] for x in p["touched"]] == [idea] and p["touched"][0]["id"] == "idea-0001" and not p["touched"][0]["named"]
                   and "the commit of the log's entry of" in p["base"])
            go(["touched", "--since", "no-such-rev"], ok=False)
            p = go(["state", "--check"], ok=False, day="2026-10-30")
            expect("planted: a top entry not dated today, the tree changed since its commit, fails the freeze",
                   any("not today (2026-10-30)" in x["msg"] for x in p["problems"]))
            entry.write_text("## 2026-10-27 — an idea\n\n**State.** The idea idea-0001 is captured.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            p = go(["state", "--check"])
            expect("an entry above the committed one naming the changed record passes the freeze", not p["problems"])
            expect("touched lists a record an entry names as named, and --unnamed leaves it out",
                   go(["touched"])["touched"][0]["named"] and go(["touched", "--unnamed"])["touched"] == []
                   and [x["id"] for x in go(["touched", "--since", "HEAD"])["touched"]] == ["idea-0001"])
            # --since REV: named by a line the log gained since REV
            head0, log0 = (git(cfg, "rev-parse", "HEAD") or "").strip(), cfg.log.read_text(encoding="utf-8")
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "the idea and the entry naming it"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            entry.write_text("## 2026-10-27 — nothing new\n\n**State.** No record changed.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "an entry naming nothing"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            t0 = go(["touched", "--since", head0])["touched"]
            expect("touched --since REV names a record by the entries since REV, an entry below the newest committed one among them",
                   [x["id"] for x in t0] == ["idea-0001"] and t0[0]["named"] and go(["touched", "--since", head0, "--unnamed"])["touched"] == []
                   and go(["touched", "--since", "HEAD"])["touched"] == [] and "the commit of the log's entry" not in go(["touched", "--since", head0])["base"])
            subprocess.run(gitc + ["reset", "-q", head0], cwd=root, capture_output=True, text=True)
            cfg.log.write_text(log0, encoding="utf-8")
            cfg.inbox.write_text("# Inbox\n\n- look at the bound\n", encoding="utf-8")
            p = go(["state", "--check"])
            expect("an inbox holding items is no failure of the freeze: the next session reads it", not p["problems"])
            t = go(["task", "an upkeep chore", "--tag", "upkeep"])["created"][0]
            go(["draw", t, "--owner", "owner"])
            go(["draw", "idea-0001", "--owner", "agent"])
            entry.write_text(f"## 2026-10-27 — a chore\n\n**State.** The chore {t} is in the person's hand, idea-0001 in the agent's.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            p = go(["state", "--check"])
            expect("the hands' active tasks and ideas are printed for the State paragraph, and fail nothing, whoever holds them",
                   not p["problems"] and any(h.startswith(f"owner: {t}") for h in p["hands"]) and any(h.startswith("agent: idea-0001") for h in p["hands"]))
            # a renumbering moves the records below the one inserted: a record whose only change is its rank is no change the log must name
            t1 = go(["task", "a ranked chore"])["created"][0]
            t2 = go(["task", "a second ranked chore"])["created"][0]
            go(["rank", t1, "1"])
            go(["rank", t2, "2"])
            entry.write_text("## 2026-10-27 — two ranked chores\n\n**State.** Two chores are ranked.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "two ranked chores"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            t3 = go(["task", "a chore ranked first"])["created"][0]
            go(["rank", t3, "1", "--insert"])
            entry.write_text(f"## 2026-10-27 — a chore ranked first\n\n**State.** The chore {t3} is ranked first.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            p = go(["state", "--check"])
            expect("a record whose only change since the base is its rank passes the freeze with no entry naming it", not p["problems"])
            p = go(["touched"])
            expect("touched leaves the records only re-ranked out of its list and reports them apart",
                   [x["id"] for x in p["touched"]] == [t3] and p["reranked_only"] == sorted([t1, t2]))
            expect("touched says in its text which records were only re-ranked, and --ids lists the new task alone",
                   f"re-ranked only: {', '.join(sorted([t1, t2]))}" in text_of(cfg, ["touched"]) and text_of(cfg, ["touched", "--ids"]).split() == [t3])
            p2 = next(cfg.research.rglob(f"{t2}*.md"))
            p2.write_text(p2.read_text(encoding="utf-8").replace("a second ranked chore", "a second ranked chore, reworded"), encoding="utf-8")
            p = go(["state", "--check"], ok=False)
            expect("planted: a record whose summary changed with its rank is held by the freeze until an entry names it",
                   [x["path"] for x in p["problems"]] == [rel(cfg, p2)] and go(["touched"])["reranked_only"] == [t1])
            p2.write_text(p2.read_text(encoding="utf-8").replace(", reworded", ""), encoding="utf-8")
            # a record re-saved with only its quoting changed has the same rank: it is no record only moved, and stays an unnamed change
            moved2 = p2.read_text(encoding="utf-8")
            p2.write_text(moved2.replace(f"id: {t2}", f"id: '{t2}'").replace("rank: 3", "rank: 2"), encoding="utf-8")
            expect("planted: a record whose rank did not change is not labelled re-ranked only",
                   go(["touched"])["reranked_only"] == [t1] and t2 in [x["id"] for x in go(["touched"])["touched"]])
            p2.write_text(moved2, encoding="utf-8")
            # a question `rank --set` only moved is re-ranked only: an order asserts no read, so its checked date stands
            qx = go(["question", "a ranked question", "--ref", go(["idea", "an idea behind a ranked question"])["created"][0]],
                    day="2026-10-26")["created"][0]
            go(["rank", qx, "4"], day="2026-10-26")
            entry.write_text(f"## 2026-10-27 — a ranked question\n\n**State.** The question {qx} and the chore {t3} are ranked.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "a ranked question"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            go(["rank", "--set", qx, t3, t1, t2])
            p = go(["touched"])
            expect("a question `rank --set` only moved keeps its checked date and reads as re-ranked only in touched",
                   load_all(cfg)[qx]["checked"] == "2026-10-26" and qx in p["reranked_only"] and qx not in [x["id"] for x in p["touched"]])
            # a range in the log's entry names every id of its prefix within it
            expect("an entry's range of ids (an ellipsis, an en dash or three dots, written with no spaces) names the ids within it and not outside",
                   all(names_id(f"The findings finding-0015{sep}0035 are in.", f"finding-{n:04d}") for sep in ("…", "–", "...")
                       for n in (15, 20, 35))
                   and not any(names_id(f"The findings finding-0015{sep}0035 are in.", i) for sep in ("…", "–", "...")
                               for i in ("finding-0014", "finding-0036", "task-0020", "finding-00200", "finding-020"))
                   and not any(names_id(f"The findings finding-0015{sep}0035 are in.", f"finding-{n:04d}") for sep in (" … ", " – ", " ... ")
                               for n in (20, 35))
                   and names_id("finding-0007 – 2024 runs", "finding-0007") and not names_id("finding-0007 – 2024 runs", "finding-0100")
                   and not names_id("finding-0035…0015", "finding-0020") and names_id("finding-0035…0015", "finding-0035")
                   and not names_id("finding-0015…0035x", "finding-0020"))
            # `flow doctor --fix` names what it wrote in one log entry, so the freeze check reads those records as named
            wide = [go(["idea", f"a doctored idea {n}"])["created"][0] for n in range(4)]
            for i in wide:
                pth = load_all(cfg)[i].path
                pth.write_text(pth.read_text(encoding="utf-8").replace("consumed_by: []", "consumed_by: null"), encoding="utf-8")
            entry.write_text("## 2026-10-27 — four ideas\n\n**State.** Four ideas are minted and nothing else is in flight.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "four ideas, consumed_by null"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            rc, pl = dispatched(cfg, ["doctor"], today=today, as_json=True, quiet=True)
            expect("the doctor names an idea with `consumed_by: null` as a mechanical line of the class `consumed-null`",
                   pl["summary"].get("consumed-null") == 4 and all(any(x["class"] == "consumed-null" and x["path"].endswith(f"{i}-a-doctored-idea-{n}.md")
                                                                       for x in pl["mechanical"]) for n, i in enumerate(wide)))
            log1 = cfg.log.read_text(encoding="utf-8")
            rc, pl = dispatched(cfg, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            top = cfg.log.read_text(encoding="utf-8").split("\n## ")[1]
            expect("doctor --fix writes `[]` for `consumed_by: null` and adds one dated entry to the log, the class named with its records as one range",
                   pl["fixed"].get("consumed-null") == 4 and all(load_all(cfg)[i]["consumed_by"] == [] for i in wide)
                   and pl["log"] == rel(cfg, cfg.log) and cfg.log.read_text(encoding="utf-8").count("— flow doctor --fix wrote") == 1
                   and top.startswith("2026-10-27 — flow doctor --fix wrote ") and "\n\n**State.** " in top and "- `consumed-null`, " in top
                   and f"{wide[0]}…{wide[-1].rsplit('-', 1)[1]}" in top)
            carried = "**State.** Four ideas are minted and nothing else is in flight."
            expect("the doctor's entry opens with the previous entry's State paragraph unchanged, then a line of its own saying what it fixed",
                   top.split("\n\n")[1] == carried and top.split("\n\n")[2].startswith("`flow doctor --fix` wrote 4 mechanical edits in 4 records and nothing else.")
                   and "carried forward unchanged" in top.split("\n\n")[2])
            txt = text_of(cfg, ["state"], day=today)
            expect("`flow state` shows the carried State paragraph, and not a pointer to the entry below",
                   carried in txt and "wrote 4 mechanical edits" in txt and "as the entry below this one says" not in txt)
            p = go(["state", "--check"], ok=False)
            expect("after a commit the freeze check does not fail on the records the doctor changed, the entry naming them as a session's would; "
                   "the doctor's entry is no freeze, so its Freeze paragraph is the one thing asked",
                   len(p["problems"]) == 1 and "holds no Freeze paragraph" in p["problems"][0]["msg"]
                   and go(["touched", "--unnamed"])["touched"] == [])
            fixed_log = cfg.log.read_text(encoding="utf-8")
            cfg.log.write_text(log1, encoding="utf-8")
            p = go(["state", "--check"], ok=False)
            expect("planted: without the doctor's entry the same records fail the freeze as unnamed",
                   sorted(x["path"].rsplit("/", 1)[1].split("-a-")[0] for x in p["problems"]) == sorted(wide))
            cfg.log.write_text(fixed_log, encoding="utf-8")
            rc, pl = dispatched(cfg, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            expect("a run that writes nothing adds no entry", pl["fixed"] == {} and pl.get("log") is None and cfg.log.read_text(encoding="utf-8") == fixed_log)
            expect("id_runs names three consecutive ids as one range and two as two ids, by prefix and digit width",
                   id_runs(["task-0007", "task-0008", "task-0009", "task-0011", "task-0012", "idea-0001", "idea-0002", "idea-0003", "idea-0004",
                            "task-9999", "task-10000", "INBOX.md"])
                   == ["idea-0001…0004", "task-0007…0009", "task-0011", "task-0012", "task-9999", "task-10000", "INBOX.md"])
        elif os.environ.get("CI"):
            expect("git is on PATH in CI, where the freeze's log part is tested", False)
        else:
            print("  --  the freeze's log part not tested: no git on PATH")

        # the tree's uncommitted paths said by `flow state`, a record the committed entry named and changed since, a project with no remote
        if shutil.which("git"):
            with tempfile.TemporaryDirectory() as tg:
                tday = dt.date.today().isoformat()  # `flow init` dates the log's first entry by the real day
                rg = Path(tg)
                do_init(rg, build_parser().parse_args(["init", "--log", "LOG.md"]))
                cg = Config(rg)

                def gx(argv, ok=True, c=None):
                    rc, payload = dispatched(c or cg, argv, today=tday, as_json=True, quiet=True)
                    expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
                    if (rc == 0) != ok:
                        for pr in payload["problems"]:
                            print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
                    return payload

                git_g = lambda *argv: subprocess.run(gitc + list(argv), cwd=rg, capture_output=True, text=True).stdout.strip()
                git_lines = lambda: [l for l in state_lines(cg, recs=load_all(cg), today=tday)[0] if l.startswith("git:")]
                eg = rg / "entry.md"

                def freeze_g(headline, body):
                    eg.write_text(f"## {tday} — {headline}\n\n**State.** {body}\n", encoding="utf-8")
                    gx(["log", "add", str(eg), "--freeze"])

                def commit_g(msg):
                    git_g("add", "-A")
                    git_g("commit", "-q", "--no-verify", "-m", msg)

                git_g("init", "-q")
                i1 = gx(["idea", "an idea"])["created"][0]
                freeze_g("an idea", f"The idea {i1} is captured.")
                commit_g("the idea and its entry")
                expect("state prints no git line for a clean tree", git_lines() == [])
                rec_path = load_all(cg)[i1].path
                rec_path.write_text(rec_path.read_text(encoding="utf-8").rstrip("\n") + "\n\nA later thought.\n", encoding="utf-8")
                (rg / "data.csv").write_text("a,b\n1,2\n", encoding="utf-8")
                lines_g = state_lines(cg, recs=load_all(cg), today=tday)[0]
                expect("a changed record and an untracked data file print `2 uncommitted path(s), 1 of them record(s)`, the frozen words after a frozen top "
                       "entry, one line directly after the Freeze paragraph's",
                       git_lines() == ["git: 2 uncommitted path(s), 1 of them record(s); the log's top entry is frozen, so they came after that freeze "
                                       "(`flow touched` lists the records)"]
                       and lines_g[lines_g.index(f"LOG.md: the newest Freeze paragraph is of {tday}") + 1].startswith("git: 2 uncommitted"))
                log_g = cg.log.read_text(encoding="utf-8")
                cg.log.write_text(log_g.replace("**Freeze.** ", "**Freezer.** "), encoding="utf-8")
                expect("the frozen words come only where the top entry holds a Freeze paragraph",
                       git_lines() == ["git: 3 uncommitted path(s), 1 of them record(s) (`flow touched` lists the records)"])
                cg.log.write_text(log_g, encoding="utf-8")
                # the committed entry names the record as it stood then: a record changed after that commit is asked for again
                base_g = git_g("rev-parse", "HEAD")
                for extra in ([], ["--since", "HEAD"]):
                    t = gx(["touched", "--unnamed"] + extra)["touched"]
                    expect(f"a record the committed entry names and that changed after it is listed by touched --unnamed {' '.join(extra)}".rstrip(),
                           [x["id"] for x in t] == [i1] and not t[0]["named"])
                p = gx(["state", "--check"], ok=False)
                expect("planted: state --check fails it, saying that the entry the commit holds describes the record as it stood then",
                       [x["path"] for x in p["problems"]] == [rel(cg, rec_path)] and f"{i1} changed since {base_g[:12]}" in p["problems"][0]["msg"]
                       and "no line the log gained since names it" in p["problems"][0]["msg"] and "as it stood then" in p["problems"][0]["msg"])
                freeze_g("the idea again", f"The idea {i1} is read again.")
                p = gx(["state", "--check"])
                expect("an entry added since the commit and naming it passes the check, and touched --unnamed lists nothing, also under --since REV",
                       not p["problems"] and gx(["touched", "--unnamed"])["touched"] == [] and gx(["touched", "--unnamed", "--since", "HEAD"])["touched"] == [])
                for what, tail in (("the committed entry extended by a line that names it", f"\nThe idea {i1} was read again.\n"),
                                   ("a range the log gained that holds its number", "\nThe ideas idea-0001…0003 were read again.\n")):
                    cg.log.write_text(log_g.rstrip("\n") + "\n" + tail, encoding="utf-8")
                    p = gx(["state", "--check"])
                    expect(f"{what} passes the check, in touched too, also under --since REV",
                           not p["problems"] and gx(["touched", "--unnamed"])["touched"] == []
                           and gx(["touched", "--unnamed", "--since", "HEAD"])["touched"] == []
                           and gx(["touched", "--since", "HEAD"])["touched"][0]["named"])
                cg.log.write_text(log_g, encoding="utf-8")
                # a project with no remote hears it, and the note fails nothing
                rc0, p0 = dispatched(cg, ["state", "--check"], today=tday, as_json=True, quiet=True)
                txt0 = text_of(cg, ["state", "--check"], day=tday)
                expect("state --check notes that no git remote is configured, and the key `remote` is false",
                       p0["remote"] is False and "note: no git remote is configured, so the freeze's commit has no backup beyond this clone" in txt0)
                git_g("remote", "add", "origin", "https://example.org/x.git")
                rc1, p1 = dispatched(cg, ["state", "--check"], today=tday, as_json=True, quiet=True)
                expect("with a remote the note is gone, `remote` is true, and the exit code is the same",
                       p1["remote"] is True and "no git remote" not in text_of(cg, ["state", "--check"], day=tday) and rc0 == rc1)
                # a project in a subdirectory of its repository: the paths are the project's own, a file outside it not counted
                with tempfile.TemporaryDirectory() as ts:
                    top = Path(ts)
                    sub = top / "proj"
                    sub.mkdir()
                    do_init(sub, build_parser().parse_args(["init", "--log", "LOG.md"]))
                    cs = Config(sub)
                    gs = lambda *argv: subprocess.run(gitc + list(argv), cwd=top, capture_output=True, text=True).stdout.strip()
                    gs("init", "-q")
                    rs = dispatched(cs, ["idea", "an idea", "--summary", "An idea."], today=tday, as_json=True, quiet=True)[1]["created"][0]
                    gs("add", "-A")
                    gs("commit", "-q", "--no-verify", "-m", "the project")
                    rp = load_all(cs)[rs].path
                    rp.write_text(rp.read_text(encoding="utf-8").rstrip("\n") + "\n\nA later thought.\n", encoding="utf-8")
                    (sub / "data.csv").write_text("a,b\n1,2\n", encoding="utf-8")
                    (top / "outside.txt").write_text("not the project's\n", encoding="utf-8")
                    gl = [l for l in state_lines(cs, recs=load_all(cs), today=tday)[0] if l.startswith("git:")]
                    expect("in a subdirectory of the repository the line counts the project's paths alone, the record among them found by its path under the project",
                           len(gl) == 1 and gl[0].startswith("git: 2 uncommitted path(s), 1 of them record(s)"))
                    expect("and the files outside the records are the project's paths, `data.csv` and not `proj/data.csv`, a file outside the project not listed",
                           files_outside(cs, gs("rev-parse", "HEAD")) == [{"path": "data.csv", "added": 2, "removed": 0}])

        # the release the setup last brought the project to: init writes it; an older script refuses to write over a newer one
        with tempfile.TemporaryDirectory() as t3:
            r3 = Path(t3)
            do_init(r3, build_parser().parse_args(["init", "--log", "LOG.md"]))
            toml3 = (r3 / "flow.toml").read_text(encoding="utf-8")
            mine = script_version()
            expect("init writes [kit] release at this script's release, or a commented line where it is unknown",
                   (f'\nrelease = "{mine}"\n' in toml3) if mine else '\n# release = "vX.Y.Z"' in toml3)

            def at(release, version="v1.2.0"):
                (r3 / "flow.toml").write_text(re.sub(r"(?m)^#? ?release = .*$", release, toml3), encoding="utf-8")
                c = Config(r3)
                c.script_version = version
                return c

            def answer(c, argv):
                return dispatched(c, argv, today=today, as_json=True, quiet=True)
            c3 = at('release = "v1.3.0"')
            (r3 / "entry.md").write_text(f"## {today} — x\n\n**State.** X.\n", encoding="utf-8")
            refusals = {" ".join(argv): answer(c3, argv) for argv in (["idea", "an idea"], ["doctor", "--fix"], ["log", "add", str(r3 / "entry.md")], ["index"])}
            expect("a newer [kit] release refuses every write, naming both releases and the commands that move the plugin",
                   all(rc == 1 and "v1.3.0" in pl["problems"][0]["msg"] and "this flow script is v1.2.0" in pl["problems"][0]["msg"]
                       and "claude plugin update research@research-kit --scope project" in pl["problems"][0]["msg"]
                       and "prek autoupdate" in pl["problems"][0]["msg"] for rc, pl in refusals.values())
                   and not list((r3 / "records" / "ideas").glob("idea-*.md")))
            rc, pl = answer(c3, ["check"])
            expect("a newer [kit] release makes `flow check` report the mismatch as a problem, exit 1, with the same words", rc == 1 and "v1.3.0" in pl["problems"][0]["msg"])
            reads = [answer(c3, argv) for argv in (["state"], ["find", "--type", "idea"], ["index", "--check"], ["doctor"])]
            expect("a newer [kit] release lets the reads answer, each with the warning",
                   all(rc == 0 and "v1.3.0" in pl.get("kit_ahead", "") for rc, pl in reads))
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(io.StringIO()):
                dispatched(c3, ["state"], today=today)
            expect("the warning is printed first, on the standard error, so a read's output stays as it is", buf.getvalue().startswith("flow: warning — "))
            expect("a script of unknown release refuses nothing on the marker", answer(at('release = "v1.3.0"', None), ["idea", "an idea"])[0] == 0)
            c3 = at('release = "v1.1.0"')
            rc, pl = answer(c3, ["state"])
            expect("an older [kit] release has `flow state` say so first, and `flow check` say nothing",
                   rc == 0 and pl["lines"][0] == "the setup was last brought to v1.1.0; this is v1.2.0: run `/research:research-init`"
                   and answer(c3, ["check"])[0] == 0 and "v1.1.0" not in text_of(c3, ["check"]))
            expect("the same release asks nothing", answer(at('release = "v1.2.0"'), ["state"])[1]["kit_behind"] is None)
            c3 = at("")
            rc, pl = answer(c3, ["doctor"])
            expect("a flow.toml without [kit] release is a thing for the hand, never a mechanical edit",
                   rc == 1 and any("no [kit] release" in x["msg"] and 'add `[kit] release = "v1.2.0"`' in x["msg"] for x in pl["problems"])
                   and not pl["mechanical"])
            for bad in ('release = "0.7.0"', 'release = "latest"', "release = 7"):
                (r3 / "flow.toml").write_text(re.sub(r"(?m)^#? ?release = .*$", bad, toml3), encoding="utf-8")
                try:
                    Config(r3)
                    expect(f"planted: [kit] {bad} is refused when flow.toml is read", False)
                except Refused as e:
                    expect(f"planted: [kit] {bad} is refused when flow.toml is read", "no release tag" in str(e))
            if mine:
                (r3 / "flow.toml").write_text(re.sub(r"(?m)^release = .*$", 'release = "v99.0.0"', toml3), encoding="utf-8")
                try:
                    do_init(r3, build_parser().parse_args(["init", "--force"]))
                    expect("init --force over a newer [kit] release is refused", False)
                except Refused as e:
                    expect("init --force over a newer [kit] release is refused", "v99.0.0" in str(e) and "flow.toml" in (r3 / "flow.toml").read_text())
            (r3 / "flow.toml").write_text(re.sub(r"(?m)^#? ?release = .*$", 'release = "v0.0.1"', toml3), encoding="utf-8")
            do_init(r3, build_parser().parse_args(["init", "--force"]))
            expect("init --force keeps an older [kit] release: only the setup's verify step moves it",
                   '\nrelease = "v0.0.1"\n' in (r3 / "flow.toml").read_text(encoding="utf-8"))
            (r3 / "flow.toml").write_text(re.sub(r"(?m)^#? ?release = .*\n", "", toml3), encoding="utf-8")
            do_init(r3, build_parser().parse_args(["init", "--force"]))
            expect("init --force over a flow.toml with no [kit] release writes the line commented, for the setup to write",
                   '\n# release = "vX.Y.Z"' in (r3 / "flow.toml").read_text(encoding="utf-8"))
            (r3 / "flow.toml").write_text(toml3, encoding="utf-8")
            # the paragraphs init prints, for the bindings as they stand, with nothing written
            (r3 / "flow.toml").write_text(toml3.replace('records = "records"', 'records = "notes/records"'), encoding="utf-8")
            snap = lambda d: {q: q.read_bytes() for q in sorted(Path(d).rglob("*")) if q.is_file()}
            before = snap(r3)
            r = subprocess.run([sys.executable, __file__, "init", "--print-instructions"], cwd=r3 / "records", capture_output=True, text=True)
            expect("init --print-instructions prints the paragraphs for the bindings as they stand, found from a subdirectory, and writes nothing",
                   r.returncode == 0 and "The records are `notes/records/`" in r.stdout and "The log is `LOG.md`" in r.stdout and snap(r3) == before)
            with tempfile.TemporaryDirectory() as t4:
                r = subprocess.run([sys.executable, __file__, "init", "--print-instructions"], cwd=t4, capture_output=True, text=True)
                expect("init --print-instructions with no flow.toml prints the defaults and writes nothing",
                       r.returncode == 0 and "The records are `records/`" in r.stdout and "The log is not bound yet" in r.stdout and not any(Path(t4).iterdir()))
            owes = ("What else an entry carries, a `**Decided alone.**` paragraph, a line naming the model and the plugin's version, and at a freeze "
                    "the `**Freeze.**` paragraph, the `flow` and `freeze` skills say; the project's own rules for its log add to them and replace none.")
            with tempfile.TemporaryDirectory() as t5:
                flat = lambda d: " ".join(init_instructions(Path(d)).split())
                expect("the paragraph on a bound log names what an entry owes, by pointing at the skills, once, and an unbound log's paragraph holds no such sentence",
                       flat(r3).count(owes) == 1 and "it records. What else an entry carries" in flat(r3) and owes not in flat(t5) and "Decided alone" not in flat(t5))
            expect("the paragraphs say the person's bare words mean the session skills, called every time, and a request ending in a freeze is two",
                   "they mean these skills" in INSTRUCTIONS and "is two requests" in INSTRUCTIONS)
            expect("the paragraphs say a session starts with flow state and then does what the person asks, recommending the next moves where that is open, and no longer start it with whatsnext",
                   "A session starts with `flow state`, then does what the person's message asks;" in INSTRUCTIONS
                   and "the agent recommends the next moves, the `whatsnext` skill among them" in INSTRUCTIONS
                   and "ends with the\n  `freeze` skill" in INSTRUCTIONS and "starts with the `whatsnext` skill" not in INSTRUCTIONS)
            expect("the paragraphs name no plugin-cache path and no wrapper: the script's path is the skill's to give, and the project keeps none",
                   "plugins/cache" not in INSTRUCTIONS and "<version>" not in INSTRUCTIONS and "the skill gives the script's path" in INSTRUCTIONS
                   and "keeps no wrapper or make target over it" in INSTRUCTIONS)
            expect("the paragraphs name neither a skill's steps nor what flow state lists, which the skills and the command carry",
                   "the hands" not in INSTRUCTIONS and "the hand reviewed" not in INSTRUCTIONS and "the hand is filled" not in INSTRUCTIONS
                   and "the cold-start bundle a session reads first" in INSTRUCTIONS)
            # a flow.toml of the v0.5.0 shape: the keys a later init writes are noted, never failed
            older = re.sub(r"(?m)^(log_archive|# statement_words|# row_id) = .*\n", "", toml3)
            # a prose comment that reads like `key = words` is no commented key, so the key it resembles is still noted
            older = older.replace("[evidence]\n", "[evidence]\n# row_id = whatever the project likes, in words\n", 1)
            (r3 / "flow.toml").write_text(older, encoding="utf-8")
            c3 = Config(r3)
            rc, pl = answer(c3, ["doctor"])
            noted = {n["key"]: n for n in pl["notes"]}
            expect("the doctor notes each key the current init writes that a flow.toml written earlier lacks, with its default and its reader, failing nothing",
                   rc == 0 and set(noted) == {"[paths] log_archive", "[evidence] statement_words", "[evidence] row_id"}
                   and noted["[paths] log_archive"]["default"].startswith('"LOG-archive"') and "flow log archive" in noted["[paths] log_archive"]["reads"]
                   and not pl["problems"])
            expect("the doctor's text counts the notes", "3 optional key(s) the current init writes, noted" in text_of(c3, ["doctor"]))
            expect("each note says how the key is declined: kept commented in its table, as init writes it",
                   text_of(c3, ["doctor"]).count("to decline it, keep it commented in its table, as `flow init` writes it") == 3)
            (r3 / "flow.toml").write_text(toml3, encoding="utf-8")
            expect("a key the project keeps commented, as init writes it, is no note", not answer(Config(r3), ["doctor"])[1]["notes"])
            expect("init writes no manifest binding, and the resolvers commented",
                   not re.search(r"manifest", toml3) and "# [evidence.resolvers]\n# formal = " in toml3)
            # a flow.toml of the models before the resolver: the three manifest bindings are read, refused by nothing, and named for the hand
            (r3 / "flow.toml").write_text(toml3.replace("[evidence]\n", '[evidence]\nmanifest = ["decls.txt"]\nmanifest_roots = ["lean"]\nmanifest_extension = "lean"\n', 1), encoding="utf-8")
            rc, pl = answer(Config(r3), ["doctor"])
            named = [x for x in pl["problems"] if x["path"] == "flow.toml" and "[evidence] manifest" in x["msg"]]
            expect("the doctor names the three manifest bindings for the hand, each as one line to delete, and --fix writes none of them",
                   len(named) == 3 and all("goes:" in x["msg"] and "delete the line" in x["msg"] for x in named)
                   and not any("manifest" in x["msg"] for x in pl["mechanical"]))
            (r3 / "flow.toml").write_text(toml3, encoding="utf-8")

        # the doctor: the words of the model before 0.3, named with what each reads now
        with tempfile.TemporaryDirectory() as t2:
            r2 = Path(t2)
            do_init(r2, build_parser().parse_args(["init", "--log", "LOG.md"]))
            c2 = Config(r2)
            rc, pl = dispatched(c2, ["doctor"], today=today, as_json=True, quiet=True)
            expect("the doctor finds nothing in a tree init wrote", rc == 0 and not pl["problems"])
            (r2 / "res.md").write_text("Done.\n", encoding="utf-8")
            res2 = str(r2 / "res.md")
            for argv in (["idea", "i"], ["question", "Q", "--ref", "idea-0001"], ["consume", "idea-0001"],
                         ["task", "t", "--ref", "question-0001"], ["draw", "task-0001", "--owner", "agent"], ["make", "task-0001", "--resolution", res2],
                         ["task", "a chore", "--tag", "upkeep"], ["task", "a chore given up", "--tag", "upkeep"],
                         ["finding", "F", "--evidence", "reference:https://example.org/f", "--ref", "task-0001"]):
                dispatched(c2, argv, today=today, as_json=True, quiet=True)
            recs = load_all(c2)

            def old(id_, fn, v09=False):
                fm = dict(recs[id_].fm)
                fn(fm)
                for k in () if v09 else ("started", *(("owner", "drawn") if fm["type"] == "question" else ()), *(("rank",) if fm["type"] == "idea" else ())):
                    fm.pop(k, None)  # the fields v0.9.0 added: a record of the model before has none
                recs[id_].path.write_text(render(fm, recs[id_].body))
            old("question-0001", lambda fm: (fm.update(state="decomposed", kill="k", answered_by=[], direction="Bridge"), fm.pop("blocked_by")))
            old("task-0001", lambda fm: fm.update(abandoned={"date": today, "reason": "a wall"}, state="abandoned", drawn=today, owner="prover") or fm.pop("closed"))
            old("task-0002", lambda fm: fm.update(abandoned=None, state="ready", drawn=today, question="question-0001", kind="work") or fm.pop("closed"))
            old("task-0003", lambda fm: fm.update(abandoned={"date": today, "reason": "given up while ready"}, state="abandoned") or fm.pop("closed"))
            # a record of the first model, with no tags and no references, a kind to carry over and a listed owner on a done task;
            # a consumed idea still in a hand; a question answered by a list of one finding, and an open one naming one
            for argv in (["idea", "j"], ["task", "an old chore"], ["question", "Q2", "--ref", "idea-0002"], ["consume", "idea-0002"],
                         ["draw", "task-0004", "--owner", "agent"], ["make", "task-0004", "--resolution", res2],
                         ["finding", "G", "--evidence", "reference:https://example.org/g", "--ref", "task-0004", "--answers", "question-0002"],
                         ["idea", "k"], ["question", "Q3", "--ref", "idea-0003"]):
                dispatched(c2, argv, today=today, as_json=True, quiet=True)
            recs = load_all(c2)
            old("task-0004", lambda fm: (fm.update(kind="survey", owner="agent", drawn=today), fm.pop("tags"), fm.pop("references"), fm.pop("after")))
            old("idea-0002", lambda fm: fm.update(owner="agent", drawn=today))
            old("question-0002", lambda fm: fm.update(answered_by=[fm["answered_by"]]))
            old("question-0003", lambda fm: (fm.update(answered_by=["finding-0002"], blocked={"date": today, "on": "the release", "reason": "r"}), fm.pop("blocked_by")))
            old("idea-0001", lambda fm: fm.update(consumed_by="question-0001"))
            old("finding-0001", lambda fm: fm.update(status="refuted", paper="alpha",
                                                     evidence=["papers/alpha.md#Theorem 2.1", "probes/p.py", "Lib/Foo.lean#lemma_L",
                                                               "reference:papers/alpha.md#Section 2"]))  # an anchor held to the file's existence before v0.5.0
            (r2 / "papers").mkdir()
            (r2 / "papers" / "alpha.md").write_text("# Alpha\n\n**Theorem 2.1.** It holds.\n\n## Section 2\n", encoding="utf-8")
            toml0 = (r2 / "flow.toml").read_text(encoding="utf-8")
            (r2 / "flow.toml").write_text(toml0 + '\n[task]\ndefault_kind = "work"\ndecision_owners = ["owner"]\n[finding]\nstated = "proven"\n', encoding="utf-8")
            (r2 / "records" / "directions.md").write_text("# Directions\n\n## Inbox\n\n- an item\n\n## Directions\n\n- **Bridge** (2026-01-01) — the words.\n", encoding="utf-8")
            c2 = Config(r2)
            rc, pl = dispatched(c2, ["doctor"], today=today, as_json=True, quiet=True)
            said = [x["path"] + ": " + x["msg"] for x in pl["problems"]] + [x["path"] + ": " + x["was"] + " — " + x["now"] for x in pl["mechanical"]]
            want = ("decision_owners", "[task] default_kind — goes: a task's kind is a tag now", "[finding] — goes", "an `## Inbox` section",
                    "the directions file — directions are records now", '- **Bridge** — `flow direction "Bridge" --body FILE`',
                    "direction: Bridge — the id of the direction record",
                    "state: decomposed — state: open", "kill: k — goes: delete the field, its words appended to the body", "no blocked_by — blocked_by: null",
                    "state: abandoned — state: aborted", "abandoned — closed", f"drawn: {today} on a ready task",
                    "owner: prover on a task that is aborted — owner: null", "owner: agent on a task that is done — owner: null",
                    "kind: survey — goes: a kind is a tag now", "no tags — tags: []", "no references — references: []",
                    "on an idea that is consumed — owner: null and drawn: null", "answered_by as a list — answered_by: finding-0002",
                    "question: question-0001 — goes", "name question-0001 in references",
                    "kind: work — goes: a kind is a tag now", "status: refuted — goes: the forms of the evidence stand for it; delete the field, and add the tag `refuted`",
                    "paper: alpha — goes", "evidence papers/alpha.md#Theorem 2.1 — stated:papers/alpha.md#Theorem 2.1",
                    "evidence probes/p.py — statistical:probes/p.py", "evidence Lib/Foo.lean#lemma_L — formal:Lib/Foo.lean#lemma_L",
                    "evidence reference:papers/alpha.md#Section 2 — #Section 2 is no row", "the nearest heading's anchor is #section-2: a document's anchor under reference is checked",
                    "consumed_by: question-0001 — consumed_by as a list", "answered_by as a list — answered_by: null", "blocked — blocked_by: rename the field")
            expect("the doctor names each old word and field with what it reads now, and exits 1",
                   rc == 1 and all(any(w in x for x in said) for w in want))
            if rc != 1 or not all(any(w in x for x in said) for w in want):
                print("      ", "\n       ".join(said))
            ok = (pl["summary"].get("field") == 19 and pl["summary"].get("task-state") == 1 and pl["summary"].get("started") == 2 and pl["summary"].get("evidence") == 3 and pl["summary"].get("kind") == 2 and pl["summary"].get("archive") == 1
                  and pl["summary"].get("closed-owner") == 3 and pl["summary"].get("answered-by") == 2
                  and any("answered_by: finding-0002 on a question that is open" in x["msg"] for x in pl["problems"])
                  and not any("kill" in x["msg"] or "no blocked" in x["msg"] for x in pl["problems"]) and any("decision_owners" in x["msg"] for x in pl["problems"]))
            expect("the doctor summarizes the mechanical classes with a count each and keeps the judgment lines apart", ok)
            if not ok:
                print("      ", pl["summary"], "\n       ", "\n        ".join(x["msg"] for x in pl["problems"]))
            # the fix: the mechanical classes written in place, the judgment ones left to the hand, then a green check;
            # the hand's part first: the anchor of the old shape rewritten to the heading's
            recs = load_all(c2)
            old("finding-0001", lambda fm: fm["evidence"].__setitem__(3, "reference:papers/alpha.md#section-2"))
            (r2 / "probes").mkdir()
            (r2 / "probes" / "p.py").write_text("print('ok')\n", encoding="utf-8")
            rc, pl = dispatched(c2, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            fixed, left = pl["fixed"], [x["msg"] for x in pl["problems"]]
            expect("doctor --fix writes the mechanical classes, counts them by class, and leaves the judgment ones",
                   rc == 1 and fixed.get("body") == 1 and fixed.get("abandoned") == 3 and fixed.get("state-abandoned") == 2 and fixed.get("state-decomposed") == 1
                   and fixed.get("kind") == 2 and fixed.get("question") == 1 and fixed.get("status") == 1 and fixed.get("paper") == 1 and fixed.get("evidence") == 3
                   and fixed.get("answered-by") == 2 and fixed.get("consumed-by") == 1 and fixed.get("blocked-on") == 1 and fixed.get("blocked") == 1
                   and fixed.get("ready-hand") == 1 and fixed.get("closed-owner") == 3 and fixed.get("archive") == 1 and fixed.get("field") == 19
                   and fixed.get("task-state") == 1 and fixed.get("started") == 2
                   and any("decision_owners" in m for m in left) and any("- **Bridge**" in m for m in left) and any("direction: Bridge" in m for m in left)
                   and not any("kill" in m or "paper:" in m or "no blocked" in m for m in left))
            if rc != 1 or not left or fixed.get("archive") != 1:
                print("      ", fixed, "\n       ", "\n        ".join(left))
            recs = load_all(c2)
            expect("after the fix: the words renamed, the states read, the tag, the prefixes, the moves, the fields added",
                   recs["question-0001"]["state"] == "open" and f"{today} — criterion (moved from the field): k" in recs["question-0001"].body
                   and "kill" not in recs["question-0001"].fm
                   and recs["question-0001"]["answered_by"] is None and recs["question-0001"]["blocked_by"] is None and recs["question-0001"]["serves"] == []
                   and recs["task-0001"]["state"] == "aborted" and recs["task-0001"]["closed"] == {"date": today, "reason": "a wall"}
                   and recs["task-0001"]["owner"] is None and recs["task-0001"]["drawn"] is None and recs["task-0001"]["started"] == today and recs["task-0001"].path.parent.resolve() == c2.archive.resolve()
                   and recs["task-0002"]["tags"] == ["upkeep", "work"] and recs["task-0002"]["references"] == ["question-0001"] and "question" not in recs["task-0002"].fm
                   and recs["task-0002"]["drawn"] is None and recs["task-0002"]["closed"] is None and recs["task-0002"]["due"] is None
                   and recs["idea-0001"]["consumed_by"] == ["question-0001"]
                   and recs["task-0003"]["state"] == "removed" and recs["task-0003"].path.parent.resolve() == c2.archive.resolve()
                   and recs["task-0004"]["tags"] == ["survey"] and recs["task-0004"]["references"] == [] and recs["task-0004"]["after"] is None
                   and recs["task-0004"]["owner"] is None and recs["task-0004"]["drawn"] is None and recs["task-0004"]["started"] == today
                   and recs["idea-0002"]["owner"] is None and recs["idea-0002"]["drawn"] is None
                   and recs["question-0002"]["answered_by"] == "finding-0002" and recs["question-0003"]["answered_by"] == ["finding-0002"]
                   and recs["question-0003"]["blocked_by"]["on"] == ["the release"]
                   and recs["finding-0001"]["evidence"] == ["stated:papers/alpha.md#Theorem 2.1", "statistical:probes/p.py", "formal:Lib/Foo.lean#lemma_L",
                                                            "reference:papers/alpha.md#section-2"]
                   and recs["finding-0001"]["tags"] == ["refuted"] and not {"status", "paper"} & set(recs["finding-0001"].fm)
                   and list(recs["finding-0001"].fm) == [k for k in SCHEMA["finding"] if k not in OPTIONAL["finding"]])
            # the hand's part: the bindings and the file, the open question's answer cleared, and the direction minted; two of that name
            # leave the choice to the hand, one lets a second --fix name its id in serves
            (r2 / "flow.toml").write_text(toml0, encoding="utf-8")
            (r2 / "records" / "directions.md").unlink()
            c2 = Config(r2)
            recs = load_all(c2)
            old("question-0003", lambda fm: fm.update(answered_by=None), v09=True)
            dispatched(c2, ["direction", "Bridge"], today=today, as_json=True, quiet=True)
            dispatched(c2, ["direction", "Bridge"], today=today, as_json=True, quiet=True)
            stamp = c2.index.stat().st_mtime_ns
            rc, pl = dispatched(c2, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            expect("two open directions of the bullet's name leave the question's direction to the hand, and a fix that wrote nothing leaves the index alone",
                   rc == 1 and not pl["fixed"] and any("yours to pick" in x["msg"] for x in pl["problems"]) and c2.index.stat().st_mtime_ns == stamp)
            dispatched(c2, ["drop", "direction-0002", "--reason", "minted twice"], today=today, as_json=True, quiet=True)
            rc, pl = dispatched(c2, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            expect("a second --fix, one direction record of the name left open, names its id in serves and exits 0",
                   rc == 0 and pl["fixed"] == {"direction": 1} and not pl["problems"] and load_all(c2)["question-0001"]["serves"] == ["direction-0001"]
                   and "direction" not in load_all(c2)["question-0001"].fm)
            rc, pl = dispatched(c2, ["check"], today=today, as_json=True, quiet=True)
            expect("the migrated tree checks green", rc == 0 and not pl["problems"])
            for x in pl["problems"]:
                print("      ", x["code"], x["path"], x["msg"])
            rc, pl = dispatched(c2, ["doctor"], today=today, as_json=True, quiet=True)
            expect("the doctor finds nothing left", rc == 0 and not pl["problems"] and not pl["mechanical"])

        # a tree as the v0.7.0 script wrote it, every field this release removes in use: `flow doctor --fix` brings it to
        # this model, and the fixed tree passes `flow check`
        with tempfile.TemporaryDirectory() as t2:
            r2 = Path(t2)
            do_init(r2, build_parser().parse_args(["init", "--log", "LOG.md"]))
            c2 = Config(r2)
            day = "2026-10-01"
            base = lambda id_, type_, state, summary, **kv: {"id": id_, "type": type_, **({"state": state} if state else {}), "summary": summary, **kv}
            tail = {"origin": "current", "source": None, "created": day, "tags": []}
            v07 = {
                "directions/direction-0001-bridge.md": base("direction-0001", "direction", "open", "Bridge", derived_from=[], closed=None, **tail),
                "goals/goal-0001-reach-b.md": base("goal-0001", "goal", "open", "Reach B", criterion="B is proved. On paper first.",
                                                   horizon="this year", derived_from=["direction-0001"], closed=None, **tail),
                "ideas/idea-0001-an-idea.md": {"id": "idea-0001", "type": "idea", "state": "consumed", "summary": "an idea", "source": "a talk",
                                               "derived_from": [], "owner": None, "drawn": None, "consumed_by": ["question-0001"], "closed": None,
                                               "origin": "current", "created": day, "tags": []},
                "ideas/idea-0002-an-open-idea.md": {"id": "idea-0002", "type": "idea", "state": "open", "summary": "an open idea", "source": None,
                                                    "derived_from": [], "owner": None, "drawn": None, "consumed_by": [], "closed": None,
                                                    "origin": "current", "created": day, "tags": []},
                "questions/question-0001-does-a-imply-b.md": {
                    "id": "question-0001", "type": "question", "kind": "conjecture", "state": "open", "summary": "Does A imply B?",
                    "derived_from": ["idea-0001"], "parent": None, "size": "medium",
                    "criterion": "A finite counterexample answers it. A proof settles it too.", "checked": day, "parked": None,
                    "blocked": {"date": day, "on": ["task-0001", "the release of 2026-12-01"], "reason": "needs the lemma"},
                    "rank": 1, "why_now": "the talk is soon", "first_move": "read the lemma", "direction": "direction-0001", "serves": "goal-0001",
                    "answered_by": None, "closed": None, **tail},
                "questions/question-0002-a-sub-question.md": {
                    "id": "question-0002", "type": "question", "kind": "question", "state": "answered", "summary": "a sub-question",
                    "derived_from": ["question-0001"], "parent": "question-0001", "size": None, "criterion": "k", "checked": day, "parked": None,
                    "blocked": None, "rank": None, "why_now": None, "first_move": None, "direction": None, "serves": None,
                    "answered_by": "finding-0002", "closed": None, **tail},
                "tasks/task-0001-prove-the-lemma.md": {
                    "id": "task-0001", "type": "task", "state": "ready", "summary": "prove the lemma", "derived_from": ["question-0001", "idea-0002"],
                    "requires": ["finding-0001"], "size": "small", "owner": None, "drawn": None, "dod": "the lemma is proved", "due": None,
                    "after": "mint the next", "rank": 2, "why_now": "w", "first_move": "m", "rider": True, "parked": None, "blocked": None,
                    "closed": None, **{**tail, "tags": ["research"]}},
                "archive/task-0002-read-the-paper.md": {
                    "id": "task-0002", "type": "task", "state": "done", "summary": "read the paper", "derived_from": ["question-0001"],
                    "requires": [], "size": None, "owner": None, "drawn": day, "dod": None, "due": None, "after": None, "rank": None,
                    "why_now": None, "first_move": None, "rider": False, "parked": None, "blocked": None, "closed": None, **tail},
                "findings/finding-0001-the-paper-s-lemma.md": base("finding-0001", "finding", None, "the paper's lemma",
                                                                   evidence=["reference:https://example.org/a"], derived_from=["task-0002"], depends_on=[],
                                                                   question="idea-0002", **tail),
                "findings/finding-0002-it-follows.md": base("finding-0002", "finding", None, "it follows", evidence=["reference:https://example.org/b"],
                                                            derived_from=["question-0002"], depends_on=["finding-0001"], **tail),
            }
            for rel_path, fm in v07.items():
                (c2.research / rel_path).parent.mkdir(parents=True, exist_ok=True)
                body = "Its body.\n\n2026-10-02 — resolution:\n\nRead it.\n" if fm["type"] == "task" and fm["state"] == "done" else "Its body.\n"
                (c2.research / rel_path).write_text(render(fm, body), encoding="utf-8")
            rc, pl = dispatched(c2, ["check"], today=today, as_json=True, quiet=True)
            expect("a v0.7.0 tree fails V3 on each field this release removes, with what it reads now and `flow doctor`",
                   rc == 1 and any(x["code"] == "V3" and "unknown field derived_from, of an older model: it reads `references` now" in x["msg"] for x in pl["problems"])
                   and any(x["code"] == "V3" and "unknown field why_now" in x["msg"] and "words in the body" in x["msg"] for x in pl["problems"]))
            rc, pl = dispatched(c2, ["doctor"], today=today, as_json=True, quiet=True)
            said = [x["was"] + " — " + x["now"] for x in pl["mechanical"]]
            expect("the doctor lists the mirror of an open idea as one mechanical item, read from the references as the fix leaves them: "
                   "a card's derived_from and a finding's question among them, the ids in order",
                   "consumed_by lacks finding-0001, task-0001 — consumed_by: finding-0001, task-0001 appended (the records that name idea-0002 in references)" in said
                   and pl["summary"].get("consumed-mirror") == 1 and not any("idea-0001" in x and "consumed_by lacks" in x for x in said))
            expect("the doctor says a block's words holding a date are words, a date being an item written alone",
                   len(pl["remarks"]) == 1 and pl["remarks"][0]["path"].endswith("question-0001-does-a-imply-b.md")
                   and "the release of 2026-12-01 is words" in pl["remarks"][0]["text"] and "written alone" in pl["remarks"][0]["text"]
                   and not any("written alone" in x for x in said) and not pl["problems"])
            plain = text_of(c2, ["doctor"])
            expect("plain `flow doctor`, without --all, prints a line with the record's path and the remark, which is no thing for the hand",
                   "question-0001-does-a-imply-b.md: the release of 2026-12-01 is words" in plain and "written alone" in plain
                   and "flow doctor: 0 thing(s) for the hand and" in plain)
            expect("`flow doctor --all` prints the remark once", text_of(c2, ["doctor", "--all"]).count("written alone") == 1)
            with tempfile.TemporaryDirectory() as t2b:  # a copy, fixed with the text a person reads; the tree itself is fixed below with the JSON
                shutil.copytree(r2, Path(t2b) / "p", dirs_exist_ok=True)
                fixed_text = text_of(Config(Path(t2b) / "p"), ["doctor", "--fix"])
            expect("`flow doctor --fix` prints the remark too, naming the record it fixed",
                   "question-0001-does-a-imply-b.md: the release of 2026-12-01 is words" in fixed_text and "written alone" in fixed_text
                   and "flow doctor: 0 thing(s) for the hand" in fixed_text)
            said_n = re.search(r"^wrote (\d+) mechanical edit\(s\) in (\d+) record\(s\)$", fixed_text, re.M)
            expect("planted: `flow doctor --fix` prints one line of the edits written and the records changed, above the count by class",
                   said_n is not None and int(said_n.group(2)) >= 1 and re.search(r"^fixed \d+: ", fixed_text[said_n.end():], re.M) is not None)
            rc, pl = dispatched(c2, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            expect("planted: `flow doctor --fix --json` carries the same as `written`",
                   pl["written"] == {"edits": int(said_n.group(1)), "records": int(said_n.group(2)), "classes": pl["fixed"]})
            expect("`flow doctor --fix --json` carries the remark", len(pl["remarks"]) == 1 and "written alone" in pl["remarks"][0]["text"])
            expect("one `flow doctor --fix` writes the mirror, the class counted once", pl["fixed"].get("consumed-mirror") == 1)
            recs = load_all(c2)
            q1, t1_, g1 = recs["question-0001"], recs["task-0001"], recs["goal-0001"]
            expect("doctor --fix moves every v0.7.0 field: the links to references and serves, the block renamed, the words to the body "
                   "as dated lines, reflowed, the kinds and the rider to tags, a finding standing",
                   rc == 0 and q1["references"] == ["idea-0001"] and q1["serves"] == ["goal-0001", "direction-0001"]
                   and q1["blocked_by"] == {"date": day, "on": ["task-0001", "the release of 2026-12-01"], "reason": "needs the lemma"}
                   and q1["tags"] == ["conjecture"] and list(q1.fm) == list(SCHEMA["question"])
                   and f"{today} — criterion (moved from the field): A finite counterexample answers it.\nA proof settles it too.\n" in q1.body
                   and f"{today} — why_now (moved from the field): the talk is soon" in q1.body
                   and q1.body.index("criterion (moved") < q1.body.index("why_now (moved") < q1.body.index("first_move (moved")
                   and recs["question-0002"]["references"] == ["question-0001"] and recs["question-0002"]["serves"] == []
                   and t1_["references"] == ["question-0001", "idea-0002", "finding-0001"] and t1_["tags"] == ["research", "rider"]
                   and recs["finding-0001"]["references"] == ["task-0002", "idea-0002"] and recs["idea-0002"]["consumed_by"] == ["finding-0001", "task-0001"]
                   and recs["idea-0002"]["state"] == "open" and recs["idea-0001"]["consumed_by"] == ["question-0001"]
                   and f"{today} — dod (moved from the field): the lemma is proved" in t1_.body and t1_["after"] == "mint the next"
                   and recs["task-0002"]["tags"] == [] and recs["task-0002"]["references"] == ["question-0001"]
                   and recs["task-0002"]["closed"] == {"date": "2026-10-02"}
                   and recs["finding-0002"]["references"] == ["question-0002", "finding-0001"]
                   and recs["finding-0002"]["state"] == "standing" and recs["finding-0002"]["closed"] is None
                   and g1["references"] == ["direction-0001"] and f"{today} — criterion (moved from the field): B is proved.\nOn paper first." in g1.body
                   and f"{today} — horizon (moved from the field): this year" in g1.body and not set(MOVED_FIELDS) & {k for r in recs.values() for k in r.fm})
            rc, pl = dispatched(c2, ["check"], today=today, as_json=True, quiet=True)
            expect("the v0.7.0 tree passes `flow check` after `flow doctor --fix`", rc == 0 and not pl["problems"])
            for x in pl["problems"]:
                print("      ", x["code"], x["path"], x["msg"])
            rc, pl = dispatched(c2, ["doctor"], today=today, as_json=True, quiet=True)
            expect("and the doctor finds nothing left in it, and no remark: words holding a date are legitimate words once fixed",
                   rc == 0 and not pl["problems"] and not pl["mechanical"] and pl["remarks"] == [])
            # an entry whose record does not name the idea is for the hand, with the two ways out
            stray = load_all(c2)["idea-0001"]
            stray.fm["consumed_by"] = ["question-0001", "task-0002", "task-0099"]
            stray.path.write_text(render(stray.fm, stray.body), encoding="utf-8")
            rc, pl = dispatched(c2, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            msgs = [x["msg"] for x in pl["problems"]]
            expect("a consumed_by entry whose record does not name the idea is for the hand: remove it, or name the idea in that record; no record at all, remove it",
                   rc == 1 and not pl["fixed"] and len(msgs) == 2
                   and any("consumed_by: task-0002" in m and "task-0002 does not name idea-0001 in references: remove it from consumed_by, "
                           "or name the idea in that record with `flow ref task-0002 +idea-0001`" in m for m in msgs)
                   and any("consumed_by: task-0099" in m and "task-0099 is no record" in m for m in msgs))

        # the reflow offered for the project's other prose
        (root / "prose.md").write_text("---\ntitle: A. B on one line\n---\n\n# Prose\n\nOne. Two on a line.\n\n**Theorem 1.** It holds.\n\n"
                                       "A line ending in a hard break.  \nIts next line.\n\n**Do not merge this branch yet.** The tests fail.\n\n"
                                       "**Proposition 5.3 (see Smith 2001).** It holds.\n\n````text\n```\nOne. Two in code.\n````\n", encoding="utf-8")
        p = go(["reflow", "--check", str(root / "prose.md")], ok=False)
        expect("planted: reflow --check names each line not one sentence per line, a bold sentence among them; "
               "its front matter, a short bold label, one with a parenthetical, a hard break and a fence a shorter run does not close aside",
               [(x["path"], x["msg"]) for x in p["problems"]] == [("prose.md:7", "One. Two on a line."),
                                                                  ("prose.md:14", "**Do not merge this branch yet.** The tests fail.")])
        expect("planted: a line the reflow splits keeps its hard break on its last part",
               cfg.reflow("One. Two.  \nThree.\n- A. B.  \n  C.") == "One.\nTwo.  \nThree.\n- A.\n  B.  \n  C.")
        expect("the built-in reflow leaves the scholarly abbreviations unsplit: Prop., Thm., Cf., i.e., e.g.",
               _builtin_reflow("By Prop. 3.4 and Thm. 2 it holds.") == "By Prop. 3.4 and Thm. 2 it holds."
               and _builtin_reflow("Cf. Smith (1990), i.e. the lemma, e.g. here.") == "Cf. Smith (1990), i.e. the lemma, e.g. here."
               and _builtin_reflow("See Smith et al. 1990 for it.") == "See Smith et al. 1990 for it.")
        expect("the built-in reflow still splits after a journal's abbreviations, which a project's bound module lists (the escape for others)",
               _builtin_reflow("See Amer. J. Math. 60 for it.").startswith("See Amer.\n"))
        expect("the built-in reflow splits after a single capital, Theorem A. and the matrix A., and after Fig. 2. only at the 2",
               _builtin_reflow("Theorem A. Then it holds.") == "Theorem A.\nThen it holds."
               and _builtin_reflow("Take the matrix A. The rest follows.") == "Take the matrix A.\nThe rest follows."
               and _builtin_reflow("See Fig. 2. Then it holds.") == "See Fig. 2.\nThen it holds.")
        expect("planted: the built-in reflow leaves a sentence unsplit inside a span fenced by two backticks, and still leaves alone a line "
               "after a stray backtick and one after a span holding a backtick, which it never split; a span closed splits after it",
               _builtin_reflow("Read ``Run `make test`. Then `make lint` passes`` here.") == "Read ``Run `make test`. Then `make lint` passes`` here."
               and _builtin_reflow("A lone ` tick. Then another sentence.") == "A lone ` tick. Then another sentence."
               and _builtin_reflow("Use ``a`b`` here. Then more.") == "Use ``a`b`` here. Then more."
               and _builtin_reflow("Run `make test`. Then stop.") == "Run `make test`.\nThen stop.")
        (root / "docs").mkdir()
        (root / "docs" / "a.md").write_text("# A\n\nIt is fine.\n", encoding="utf-8")
        go(["reflow", "--check", str(root / "docs"), str(root / "LOG.md")])
        expect("reflow --check on a file that is not there could not run: exit 2",
               dispatched(cfg, ["reflow", "--check", str(root / "absent.md")], today=today, as_json=True, quiet=True)[0] == 2)
        draft = root / "draft.md"
        draft.write_text("A draft. Two sentences on a line.\n", encoding="utf-8")
        p = go(["reflow", "--as", str(root / "docs" / "a.md"), str(draft)], ok=False)
        expect("planted: reflow --as names a draft's line not one sentence per line", [x["code"] for x in p["problems"]] == ["REFLOW"])
        if mdl:
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            draft.write_text("A line.\n## A heading glued to it\n", encoding="utf-8")
            p = go(["reflow", "--as", str(root / "docs" / "a.md"), str(draft)], ok=False)
            expect("planted: reflow --as names the markdownlint violation the draft adds at DEST, at the draft's own line",
                   [(x["code"], x["path"]) for x in p["problems"]] == [("MARKDOWNLINT", f"{draft}:2")])
            (root / "docs" / "b.md").write_text("# B\n## Glued in DEST already\n\nIt is not fine.\n", encoding="utf-8")
            p = go(["reflow", "--as", str(root / "docs" / "b.md"), str(draft)], ok=False)
            expect("planted: reflow --as names only the violations the draft adds, never DEST's own of the same rule",
                   [(x["code"], x["path"]) for x in p["problems"]] == [("MARKDOWNLINT", f"{draft}:2")])
            (root / "docs" / "b.md").unlink()
            _MDLINT_STANDIN[0] = True
        else:
            print("  --  reflow --as's lint not tested: no markdownlint on PATH")
        draft.write_text("A clean draft.\n", encoding="utf-8")
        tr = go(["task", "a task to append to"])["created"][0]
        p = go(["reflow", "--as", tr, str(draft)])
        expect("reflow --as takes a record's id for DEST", p["coverage"].endswith(f"markdownlint as at {load_all(cfg)[tr].path}, the draft appended to it"))
        p = go(["reflow", "--as", str(cfg.research / "tasks" / f"{tr}-a-guess.md"), str(draft)], ok=False)
        expect("reflow --as refuses a missing DEST named for a record that is elsewhere, naming its path",
               f"{tr} is {rel(cfg, load_all(cfg)[tr].path)}" in p["problems"][0]["msg"])
        p = go(["reflow", "--as", str(cfg.research / "tasks" / "task-0099-not-yet.md"), str(draft)])
        expect("reflow --as on a record not minted yet lints the draft as a body under front matter, no MD041",
               not p["problems"] and not (cfg.research / "tasks" / "task-0099-not-yet.md").exists())
        go(["reflow", "--as", str(root / "docs" / "a.md"), str(draft)])
        expect("reflow --as writes nothing", (root / "docs" / "a.md").read_text(encoding="utf-8") == "# A\n\nIt is fine.\n"
               and sorted(p.name for p in (root / "docs").iterdir()) == ["a.md"])
        rc, out = dispatched(cfg, ["reflow", "--as", "/nonexistent/x.md", str(draft)], today=today, as_json=True, quiet=True)
        expect("reflow --as with a DEST outside the project refuses with a message, exit 2, and no traceback",
               rc == 2 and "outside the project" in out["problems"][0]["msg"])
        rc, out = dispatched(cfg, ["reflow", "--as", str(root.parent / "elsewhere.md"), str(draft)], today=today, as_json=True, quiet=True)
        expect("reflow --as with an existing-looking DEST that is another place refuses the same", rc == 2 and "outside the project" in out["problems"][0]["msg"])
        if mdl:
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            draft.write_text("Prose first, no heading.\n", encoding="utf-8")
            p = go(["reflow", "--as", str(root / "docs" / "not-a-record.md"), str(draft)])
            expect("reflow --as with a DEST that names no minted record lints the draft with MD041 off", not p["problems"])
            p = go(["reflow", "--as", str(root / "docs" / "a.md"), str(draft)])
            expect("reflow --as with a DEST that is a file lints as appended to it, as before", not p["problems"])
            draft.write_text("A clean draft.\n", encoding="utf-8")
            _MDLINT_STANDIN[0] = True
        else:
            print("  --  reflow --as's lint of a draft at a DEST that is no record not tested: no markdownlint on PATH")
        # the generated index is no prose under the one-sentence rule: left out of --check and --write, refused when named alone
        index_was = cfg.index.read_text(encoding="utf-8")
        cfg.index.write_text(index_was + "| a row | two sentences. A reason on one line. |\n", encoding="utf-8")
        p = go(["reflow", "--check", str(cfg.index.parent), str(root / "docs")])
        expect("reflow --check leaves the generated index out of a directory among the targets and says so in one line",
               not any(x["path"].startswith(rel(cfg, cfg.index)) for x in p["problems"]) and "generated index" in p["coverage"] and "left out" in p["coverage"])
        p = go(["reflow", "--check", str(cfg.index), str(root / "docs")])
        expect("reflow --check leaves the index out where it is named among others", "generated index" in p["coverage"] and not p["problems"])
        for argv in (["reflow", "--check", str(cfg.index)], ["reflow", "--write", str(cfg.index)]):
            rc, out = dispatched(cfg, argv, today=today, as_json=True, quiet=True)
            expect(f"reflow {argv[1]} with the index named alone is refused with that reason, exit 2",
                   rc == 2 and "generated index" in out["problems"][0]["msg"])
        cfg.index.write_text(index_was, encoding="utf-8")
        # --write: a file or a record rewritten one sentence per line, the front matter as it was, markdownlint after
        wf = root / "docs" / "w.md"
        wf.write_text("# W\n\nOne thing. Another thing.\n\n- A list. With two.\n", encoding="utf-8")
        p = go(["reflow", "--check", str(wf)], ok=False)
        expect("planted: reflow --check prints, under each line the reflow changes, the lines it would become",
               [(x["msg"], x["becomes"]) for x in p["problems"]] == [("One thing. Another thing.", ["One thing.", "Another thing."]),
                                                                      ("- A list. With two.", ["- A list.", "  With two."])]
               and "    becomes: Another thing." in text_of(cfg, ["reflow", "--check", str(wf)]))
        p = go(["reflow", "--write", str(wf)])
        expect("planted: reflow --write rewrites a file by its path one sentence per line, prints it, and the check then passes",
               p["written"] == ["docs/w.md"] and wf.read_text(encoding="utf-8") == "# W\n\nOne thing.\nAnother thing.\n\n- A list.\n  With two.\n"
               and go(["reflow", "--check", str(wf)])["problems"] == [])
        p = go(["reflow", "--write", str(wf)])
        expect("reflow --write on what is already one sentence per line writes nothing and says so", p["written"] == [] and p["unchanged"] == ["docs/w.md"])
        rec_path = load_all(cfg)[tr].path
        was_text = rec_path.read_text(encoding="utf-8")
        rec_path.write_text(was_text.rstrip("\n") + "\nA record's line. Two sentences on it.\n", encoding="utf-8")
        was_head = was_text[:was_text.index("\n---\n", 4) + 5]
        p = go(["reflow", "--write", tr, str(wf)])
        now = rec_path.read_text(encoding="utf-8")
        expect("planted: reflow --write takes a record's id, rewrites its body and leaves its front matter as it was",
               p["written"] == [rel(cfg, rec_path)] and now.startswith(was_head) and now.endswith("\nA record's line.\nTwo sentences on it.\n") and p["unchanged"] == ["docs/w.md"])
        wf.write_text("Two. Sentences.\n", encoding="utf-8")
        p = go(["reflow", "--write", str(wf), "task-9999"], ok=False)
        expect("reflow --write on a target that is neither a file nor a record could not run, and writes none of the others",
               "task-9999" in p["problems"][0]["msg"] and wf.read_text(encoding="utf-8") == "Two. Sentences.\n"
               and dispatched(cfg, ["reflow", "--write", str(wf), "task-9999"], today=today, as_json=True, quiet=True)[0] == 2)
        if mdl:
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            lf = root / "docs" / "l.md"
            lf.write_text("# L\n\nFine. It is.\n", encoding="utf-8")
            wf.write_text("# W\n\nOne. Two.\n", encoding="utf-8")
            had_reflow = cfg._reflow
            cfg._reflow = lambda t: _builtin_reflow(t).replace("Fine.", "Fine.\n## Glued")  # a project's reflow that breaks the lint
            try:
                rc, p = dispatched(cfg, ["reflow", "--write", str(lf), str(wf)], today=today, as_json=True, quiet=True)
            finally:
                cfg._reflow = had_reflow
            expect("planted: reflow --write puts back a file markdownlint refuses, names the lint's line and exits 1; the other target stays rewritten",
                   rc == 1 and lf.read_text(encoding="utf-8") == "# L\n\nFine. It is.\n" and [x["path"] for x in p["problems"]] == ["docs/l.md"]
                   and "MD022" in p["problems"][0]["msg"] and p["written"] == ["docs/w.md"]
                   and wf.read_text(encoding="utf-8") == "# W\n\nOne.\nTwo.\n")
            _MDLINT_STANDIN[0] = True
        else:
            print("  --  reflow --write's lint not tested: no markdownlint on PATH")
    # the title and the summary: the [card] bindings, a check that reads no limit, the doctor's rename and its two notes
    with tempfile.TemporaryDirectory() as t7:
        r7 = Path(t7)
        do_init(r7, build_parser().parse_args(["init", "--log", "LOG.md"]))
        toml7 = (r7 / "flow.toml").read_text(encoding="utf-8")
        c7 = Config(r7)
        expect("flow init writes [card] title_max = 100 and summary_max = 500, and Config reads them",
               "[card]\ntitle_max = 100" in toml7 and "\nsummary_max = 500" in toml7 and (c7.title_max, c7.summary_max) == (100, 500))
        expect("those numbers stand where the section or a key is unset",
               all((Config(r7).title_max, Config(r7).summary_max) == (100, 500) for _ in [(r7 / "flow.toml").write_text(
                   re.sub(r"\[card\].*?\n\n", "", toml7, flags=re.S), encoding="utf-8")]))
        (r7 / "flow.toml").write_text(toml7.replace("title_max = 100", "title_max = 12").replace("summary_max = 500", "summary_max = 40"), encoding="utf-8")
        c7 = Config(r7)
        say = lambda argv: dispatched(c7, argv, today=today, as_json=True, quiet=True)
        expect("[card] sets the limits the mints hold to, counted in characters",
               (c7.title_max, c7.summary_max) == (12, 40) and say(["idea", "a" * 13, "--summary", "ok"])[0] == 1
               and say(["idea", "ab", "--summary", "s" * 41])[0] == 1 and say(["idea", "é" * 12, "--summary", "é" * 40])[0] == 0)
        rc, pl = say(["idea", "a" * 13, "--summary", "ok"])
        expect("the refusal names the length and the limit [card] binds", "13 characters" in pl["problems"][0]["msg"] and "limit of 12" in pl["problems"][0]["msg"])
        for bad in ("0", "-3", '"100"', "true"):
            (r7 / "flow.toml").write_text(toml7.replace("title_max = 100", f"title_max = {bad}"), encoding="utf-8")
            try:
                Config(r7)
                refused_ = False
            except Refused as e:
                refused_ = "[card] title_max" in str(e)
            expect(f"[card] title_max = {bad} is refused when flow.toml is read", refused_)
        (r7 / "flow.toml").write_text(toml7.replace("title_max = 100", "title_max = 5"), encoding="utf-8")
        c7 = Config(r7)
        rc, pl = say(["check"])
        expect("the check reads neither limit on a record already written", rc == 0 and not pl["problems"])
        # a record of the model before this one: `summary` is its title, and it has no `title`
        (r7 / "flow.toml").write_text(toml7.replace("title_max = 100", "title_max = 200"), encoding="utf-8")
        c7 = Config(r7)
        old7 = {}
        for argv in (["idea", "w" * 130, "--summary", "x"], ["question", "A short question?", "--summary", "x"], ["goal", "A goal"],
                     ["finding", "A claim", "--evidence", "reference:https://example.org/f", "--summary", "What it states."],
                     ["task", "A task", "--summary", "What it does."]):
            old7[say(argv)[1]["created"][0]] = argv
        (r7 / "flow.toml").write_text(toml7, encoding="utf-8")
        c7 = Config(r7)
        for i, argv in old7.items():
            rec = load_all(c7)[i]
            rec.fm = {("summary" if k == "title" else k): v for k, v in rec.fm.items() if k != "summary"}
            rec.path.write_text(render(rec.fm, rec.body), encoding="utf-8")
        wide7 = next(i for i, argv in old7.items() if argv[0] == "idea")
        rc, pl = say(["check"])
        expect("a record with `summary` and no `title` fails V3 as a record lacking a field does, no refusal beside it",
               rc == 1 and any(x["code"] == "V3" and "missing field title" in x["msg"] for x in pl["problems"]))
        rc, pl = say(["table"])
        shown7 = [c for z in pl["zones"] for c in z["cards"]]
        said7 = text_of(c7, ["table"])
        expect("planted: flow table on a tree of the older model lays the table with no refusal, as flow find answers: a card with `summary` "
               "and no `title` shows no title, and its place, lines and standing are read",
               rc == 0 and pl["ok"] and any(c["id"] == wide7 for c in shown7) and all("title" not in c for c in shown7 if c["id"] in old7)
               and all(c["place"] == "common deck" and [x["label"] for x in c["lines"]] == ["fresh"] and c["standing"] == "ready"
                   for c in shown7 if c["id"] == wide7)
               and f"{wide7} — None (idea, ready)" in said7)
        rc, pl = say(["find"])
        expect("planted: flow find answers on the same tree, the records the table laid", rc == 0 and {r["id"] for r in pl["records"]} >= set(old7))
        rc, pl = say(["doctor"])
        expect("planted: the doctor names a record of the older model, `summary` renamed `title`, as one mechanical class",
               rc == 1 and pl["summary"] == {"title": 5} and all(x["class"] == "title" for x in pl["mechanical"]) and not pl["problems"])
        by_note = {n["note"]: n for n in pl["card_notes"]}
        expect("planted: the doctor's note on titles over the limit counts the live ones, a record of the older model read as it will be",
               by_note["title-over-limit"]["count"] == 1 and by_note["title-over-limit"]["records"][0]["length"] == 130
               and "[card] title_max" in by_note["title-over-limit"]["text"])
        expect("planted: the doctor's note on records with no summary counts the live ideas, questions, tasks and findings, a goal not among them",
               by_note["no-summary"]["count"] == 4 and not any(x["id"].startswith("goal-") for x in by_note["no-summary"]["records"]))
        out7 = io.StringIO()
        with contextlib.redirect_stdout(out7):
            rc_t, _ = dispatch(c7, ["doctor"], today=today, as_json=False, quiet=False)
        lines7 = out7.getvalue().splitlines()
        notes7 = [l for l in lines7 if l.startswith("note: ")]
        expect("the notes are one line each with a count, and `--all` lists the records under them",
               len(notes7) == 2 and notes7[0].startswith("note: 1 live record(s)") and notes7[1].startswith("note: 4 live idea(s)")
               and wide7 not in out7.getvalue().split("note: 1 live")[1].split("note: 4 live")[0])
        out7 = io.StringIO()
        with contextlib.redirect_stdout(out7):
            dispatch(c7, ["doctor", "--all"], today=today, as_json=False, quiet=False)
        expect("doctor --all lists the records of each note", f"  {wide7} — " in out7.getvalue() and "(130 characters)" in out7.getvalue()
               and "  question-0001 — A short question?" in out7.getvalue())
        rc, pl = say(["doctor", "--fix"])
        recs7 = load_all(c7)
        expect("planted: doctor --fix renames `summary` to `title` and adds `summary: null`, the fields in their order, then the check is green",
               pl["fixed"] == {"title": 5} and all("title" in recs7[i].fm and recs7[i]["summary"] is None for i in old7)
               and recs7[wide7]["title"] == "w" * 130 and list(recs7[wide7].fm)[3:5] == ["title", "summary"] and say(["check"])[0] == 0 and say(["doctor"])[0] == 0)
        expect("planted: doctor --fix names the edits and the records it wrote, one edit in each of five records",
               pl["written"] == {"edits": 5, "records": 5, "classes": {"title": 5}})
        rc, pl = say(["doctor"])
        by_note = {n["note"]: n for n in pl["card_notes"]}
        expect("the notes are the same after the fix, and never a failure", rc == 0 and by_note["title-over-limit"]["count"] == 1 and by_note["no-summary"]["count"] == 4)
        say(["set", "question-0001", "summary", "Asks whether A holds, to decide the branch."])
        rc, pl = say(["doctor"])
        expect("a summary written by hand leaves the note's count", rc == 0 and {n["note"]: n["count"] for n in pl["card_notes"]}["no-summary"] == 3)
        rc_rm, _ = say(["remove", wide7, "--reason", "planted: the idea is dropped"])
        rc, pl = say(["doctor"])
        by_note = {n["note"]: n for n in pl["card_notes"]}
        expect("a closed record drops out of both notes: the idea over the limit and with no summary, removed, leaves each count one fewer",
               rc_rm == 0 and rc == 0 and by_note["title-over-limit"]["count"] == 0 and by_note["no-summary"]["count"] == 2
               and all(x["id"] != wide7 for n in by_note.values() for x in n["records"]))
    # the value: [card] values, the three mints, set and its clear, find, the check and the doctor's fix
    with tempfile.TemporaryDirectory() as t8:
        r8 = Path(t8)
        do_init(r8, build_parser().parse_args(["init", "--log", "LOG.md"]))
        toml8 = (r8 / "flow.toml").read_text(encoding="utf-8")
        c8 = Config(r8)
        expect('flow init writes [card] values = ["low", "medium", "high"], and Config reads them in that order',
               'values = ["low", "medium", "high"]' in toml8.split("[card]")[1].split("[index]")[0] and c8.values == ("low", "medium", "high"))
        (r8 / "flow.toml").write_text(re.sub(r"(?m)^values = .*\n", "", toml8, count=1), encoding="utf-8")
        expect("those levels stand where [card] has no values", Config(r8).values == ("low", "medium", "high"))
        for bad in ("[]", '["a", "a"]', '["a", 1]', '["none", "a"]', '"high"', '[""]', '[" a"]'):
            (r8 / "flow.toml").write_text(toml8.replace('["low", "medium", "high"]', bad), encoding="utf-8")
            try:
                Config(r8)
                refused_ = False
            except Refused as e:
                refused_ = "[card] values" in str(e)
            expect(f"[card] values = {bad} is refused when flow.toml is read", refused_)
        (r8 / "flow.toml").write_text(toml8.replace('["low", "medium", "high"]', '["one", "two", "three", "four"]'), encoding="utf-8")
        c8 = Config(r8)
        say = lambda argv, day=today, c=None: dispatched(c or c8, argv, today=day, as_json=True, quiet=True)
        rc, pl = say(["idea", "a four-level idea", "--value", "four"])
        rc2, pl2 = say(["idea", "a three-level idea", "--value", "high"])
        expect("[card] values binds the levels: a list of another length is read, and a word of the default list outside it is refused with it",
               rc == 0 and load_all(c8)[pl["created"][0]]["value"] == "four" and rc2 == 1 and "one, two, three, four" in pl2["problems"][0]["msg"])
        load_all(c8)[pl["created"][0]].path.unlink()  # the tree goes on with the default levels
        (r8 / "flow.toml").write_text(toml8, encoding="utf-8")
        c8 = Config(r8)
        earlier = "2026-01-05"
        files8 = lambda: sorted(p.name for p in r8.rglob("*.md"))
        i1 = say(["idea", "An idea worth a lot", "--value", "high"])[1]["created"][0]
        q1 = say(["question", "Does it hold for the small case?", "--value", "medium", "--size", "small"], day=earlier)[1]["created"][0]
        t1 = say(["task", "Write the survey of the small case", "--value", "low", "--size", "large"])[1]["created"][0]
        i0, q0, t0 = (say([k, f"A {k} nobody has judged"])[1]["created"][0] for k in ("idea", "question", "task"))
        recs8 = load_all(c8)
        expect("a mint with --value writes it, and a mint without leaves it null, in an idea, a question and a task",
               [recs8[i]["value"] for i in (i1, q1, t1)] == ["high", "medium", "low"] and [recs8[i]["value"] for i in (i0, q0, t0)] == [None] * 3
               and all("value" in recs8[i].fm for i in (i0, q0, t0)))
        keys = lambda i: list(recs8[i].fm)
        expect("value is written after size on a question and a task, and after references on an idea",
               keys(q1)[keys(q1).index("size") + 1] == "value" and keys(t1)[keys(t1).index("size") + 1] == "value"
               and keys(i1)[keys(i1).index("references") + 1] == "value" and "\nvalue: high\n" in recs8[i1].path.read_text(encoding="utf-8"))
        others8 = [say(argv)[1]["created"][0] for argv in (["finding", "A claim", "--evidence", "reference:https://example.org/f"],
                                                          ["goal", "A goal"], ["direction", "A direction"])]
        recs8 = load_all(c8)
        expect("a finding minted with no value, a goal and a direction carry no `value` key", not any("value" in recs8[i].fm for i in others8))
        before8 = files8()
        for kind in ("idea", "question", "task"):
            rc, pl = say([kind, f"A {kind} of a huge value", "--value", "huge"])
            expect(f"a word outside the list is refused at a {kind}'s mint, naming the list, and no file is written",
                   rc == 1 and "low, medium, high" in pl["problems"][0]["msg"] and "huge" in pl["problems"][0]["msg"] and files8() == before8)
        rc, pl = say(["idea", "An idea valued none", "--value", "none"])
        expect("`none` is no level a mint takes: a card is minted not judged by leaving --value out", rc == 1 and files8() == before8)
        bodytext8 = lambda i: load_all(c8)[i].body
        rc, pl = say(["set", i0, "value", "medium", "--note", "the person calls it central"])
        recs8 = load_all(c8)
        expect("set value writes the level, its --note appended to the body under the date as `value set: WHY`",
               rc == 0 and recs8[i0]["value"] == "medium" and f"{today} \u2014 value set: the person calls it central" in recs8[i0].body)
        rc, pl = say(["set", i0, "value", "none"])
        expect("set value none clears it, the note absent where none is given", rc == 0 and load_all(c8)[i0]["value"] is None and bodytext8(i0).count("value set") == 1)
        expect("set value takes a question and a task as well",
               say(["set", q0, "value", "high"])[0] == 0 and say(["set", t0, "value", "low"])[0] == 0
               and (load_all(c8)[q0]["value"], load_all(c8)[t0]["value"]) == ("high", "low"))
        expect("set value leaves a question's `checked` as it is, as set size does",
               say(["set", q1, "value", "high"])[0] == 0 and say(["set", q1, "size", "large"])[0] == 0
               and load_all(c8)[q1]["checked"] == earlier and load_all(c8)[q1]["value"] == "high")
        tree8 = {p: p.read_bytes() for p in r8.rglob("*.md")}
        rc, pl = say(["set", i0, "value", "huge"])
        expect("set refuses a word outside the list, naming it, and leaves the tree as it was",
               rc == 1 and "low, medium, high or none" in pl["problems"][0]["msg"] and {p: p.read_bytes() for p in r8.rglob("*.md")} == tree8)
        f8 = next(i for i, r in load_all(c8).items() if r.type == "finding")
        rc, pl = say(["set", f8, "value", "high"])
        expect("set value takes a finding: a field it lacked is written in the kind's order, and `none` clears it", rc == 0 and load_all(c8)[f8]["value"] == "high"
               and list(load_all(c8)[f8].fm)[list(load_all(c8)[f8].fm).index("references") + 1] == "value"
               and say(["set", f8, "value", "none"])[0] == 0 and load_all(c8)[f8]["value"] is None)
        found = lambda argv: sorted(r["id"] for r in say(argv)[1]["records"])
        expect("find --value lists the records of that level, and `none` those not judged, a finding among them, a goal and a direction never",
               found(["find", "--value", "high"]) == sorted([i1, q0, q1]) and found(["find", "--value", "none"]) == sorted([i0, f8])
               and found(["find", "--value", "low", "--type", "task"]) == sorted([t1, t0]))
        qw = say(["question", "A question found wrong, never judged"])[1]["created"][0]
        rc, pl = say(["wrong", qw, "--reason", "it asks the wrong thing"])
        expect("find --value none lists a closed card too, and --state open with it only the live ones",
               rc == 0 and qw in found(["find", "--value", "none"]) and qw not in found(["find", "--value", "none", "--state", "open"])
               and found(["find", "--value", "none", "--state", "open"]) == [i0])
        load_all(c8)[qw].path.unlink()
        say(["index"])
        rc, pl = say(["find", "--value", "huge"])
        expect("find --value refuses a word outside the list, naming it and `none`", rc == 1 and "low, medium, high, nor `none`" in pl["problems"][0]["msg"])
        rc, pl = say(["check"])
        expect("the check passes on the cards as minted and set", rc == 0 and not pl["problems"])
        # planted: a hand-edited word outside the list, and the field on a kind that carries none
        bad8 = load_all(c8)[i1]
        bad8.fm["value"] = "huge"
        bad8.path.write_text(render(bad8.fm, bad8.body), encoding="utf-8")
        gl8 = next(r for r in load_all(c8).values() if r.type == "goal")
        gl8.fm["value"] = "high"
        gl8.path.write_text(render(gl8.fm, gl8.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: V3 fails a value outside the list, and a goal carrying a value is an unknown field",
               rc == 1 and any(x["code"] == "V3" and "value 'huge' not in" in x["msg"] and x["id"] == i1 for x in pl["problems"])
               and any(x["code"] == "V3" and "unknown field value" in x["msg"] for x in pl["problems"]))
        bad8.fm["value"] = "high"
        bad8.path.write_text(render(bad8.fm, bad8.body), encoding="utf-8")
        gl8.fm.pop("value")
        gl8.path.write_text(render(gl8.fm, gl8.body), encoding="utf-8")
        # planted: records of the model before this one, with no `value`
        for i in (i1, q1, t1, i0):
            rec = load_all(c8)[i]
            rec.fm.pop("value")
            rec.path.write_text(render(rec.fm, rec.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("a card lacking value fails V3 as a record lacking a field does", rc == 1 and sum("missing field value" in x["msg"] for x in pl["problems"]) == 4)
        rc, pl = say(["doctor"])
        expect("planted: the doctor names a card lacking value as the mechanical class of a field the record lacks, with no new line",
               rc == 1 and pl["summary"] == {"field": 4} and all(x["was"] == "no value" and x["now"].startswith("value: null") for x in pl["mechanical"])
               and [n["note"] for n in pl["card_notes"]] == ["title-over-limit", "no-summary"])
        rc, pl = say(["doctor", "--fix"])
        recs8 = load_all(c8)
        expect("planted: doctor --fix adds `value: null` in its place, the kind's order kept, and the check and the doctor are green",
               pl["fixed"] == {"field": 4} and all(recs8[i]["value"] is None and "value" in recs8[i].fm for i in (i1, q1, t1, i0))
               and list(recs8[q1].fm)[list(recs8[q1].fm).index("size") + 1] == "value" and say(["check"])[0] == 0 and say(["doctor"])[0] == 0)
        (r8 / "flow.toml").write_text(re.sub(r"(?m)^values = .*\n", "", toml8, count=1), encoding="utf-8")
        rc, pl = say(["doctor"], c=Config(r8))
        expect("the doctor notes a flow.toml with no [card] values, the key flow init writes now, without failing",
               rc == 0 and any(n["key"] == "[card] values" and "levels" in n["reads"] for n in pl["notes"]))
    # a finding's value: the mint, set, find, the order, the signals, the index's list, the badge's warning
    with tempfile.TemporaryDirectory() as t10:
        r10 = Path(t10)
        do_init(r10, build_parser().parse_args(["init", "--log", "LOG.md"]))
        tm10 = (r10 / "flow.toml").read_text(encoding="utf-8")
        (r10 / "flow.toml").write_text(tm10.replace('# globs = ["papers/*.md"]', 'globs = ["papers/*.md"]'), encoding="utf-8")
        (r10 / "papers").mkdir()
        (r10 / "papers" / "survey.md").write_text("# Survey\n\nEleven trees stand on each block.\n<!-- finding-0001 -->\n", encoding="utf-8")
        c10 = Config(r10)
        say = lambda argv, day=today, c=None: dispatched(c or c10, argv, today=day, as_json=True, quiet=True)
        ev10 = ["--evidence", "reference:https://example.org/f"]
        d1, d2, d3 = "2026-03-01", "2026-03-02", "2026-03-03"
        g10 = say(["goal", "Count the trees"])[1]["created"][0]
        dr10 = say(["direction", "Seasonal shade"])[1]["created"][0]
        q10 = say(["question", "How many trees stand on a block?", "--serves", g10, "--serves", dr10])[1]["created"][0]
        mint10 = lambda title, *more, day=today: say(["finding", title, *ev10, *more], day=day)[1]["created"][0]
        f1 = mint10("Eleven trees stand on a block", "--value", "high", "--answers", q10, day=d1)
        f2 = mint10("Shade peaks in July", "--value", "medium", day=d2)
        f3 = mint10("A row of crown widths", "--value", "medium", day=d3)
        f4 = mint10("A helper count", "--value", "low", day=d2)
        f5 = mint10("An unjudged early finding", day=d2)
        f6 = mint10("An unjudged late finding", day=d3)
        f7 = mint10("Another medium finding", "--value", "medium", day=d3)
        say(["idea", "Compare the shade with the canopy", "--ref", f2])
        recs10 = load_all(c10)
        expect("a finding minted with --value carries it after its references, and one without carries no key: a record without reads as before",
               [recs10[i]["value"] for i in (f1, f2, f4)] == ["high", "medium", "low"] and all("value" not in recs10[i].fm for i in (f5, f6))
               and list(recs10[f1].fm)[list(recs10[f1].fm).index("references") + 1] == "value" and say(["check"])[0] == 0 and say(["doctor"])[0] == 0)
        rc, pl = say(["finding", "A finding of a huge value", *ev10, "--value", "huge"])
        expect("a word outside the levels is refused at a finding's mint, naming them", rc == 1 and "low, medium, high" in pl["problems"][0]["msg"]
               and len([r for r in load_all(c10).values() if r.type == "finding"]) == 7)
        ids10 = lambda argv: [r["id"] for r in say(argv)[1]["records"]]
        order10 = [f1, f2, f7, f3, f4, f6, f5]
        expect("--by-value: the level highest first, then the records naming the finding, then newest first (a later id on one day), the unjudged last in the same order",
               ids10(["find", "--type", "finding", "--by-value"]) == order10)
        expect("find --value reads a finding: a level, and `none` the findings not judged; `--value none --state open` lists no finding",
               ids10(["find", "--value", "medium", "--type", "finding"]) == sorted([f2, f3, f7]) and sorted(ids10(["find", "--value", "none", "--type", "finding"])) == [f5, f6]
               and not any(i.startswith("finding") for i in ids10(["find", "--value", "none", "--state", "open"])))
        rc, pl = say(["find", "--type", "finding", "--signals"])
        sig = {r["id"]: r for r in pl["records"]}
        expect("--signals: the question a finding answers and what it serves, the document parts naming it, and the records naming it in references, under --json",
               rc == 0 and sig[f1]["answers"] == [{"id": q10, "title": "How many trees stand on a block?", "type": "question"}]
               and [x["id"] for x in sig[f1]["serves"]] == [g10, dr10] and [(x["path"], x["line"]) for x in sig[f1]["parts"]] == [("papers/survey.md", 3)]
               and sig[f1]["referrers"] == 0 and sig[f2]["referrers"] == 1 and sig[f2]["answers"] == [] and sig[f2]["serves"] == [] and sig[f2]["parts"] == [])
        txt10 = text_of(c10, ["find", "--type", "finding", "--signals", "--value", "high"])
        expect("the signals' text: four lines under each row, the questions and goals with their titles, `none` where there is nothing",
               txt10.splitlines()[1:5] == [f"  answers: {q10} \u2014 How many trees stand on a block?", f"  serves: {g10} \u2014 Count the trees; {dr10} \u2014 Seasonal shade",
                                           "  parts: papers/survey.md:3 \u2014 Eleven trees stand on each block.", "  referrers: 0"]
               and "answers: none\n  serves: none\n  parts: none\n  referrers: 1" in text_of(c10, ["find", "--id", f2, "--type", "finding", "--signals"]))
        expect("no value is calculated from the signals: a value printed beside them is the record's own, and --signals alone keeps the find's order",
               "value" not in "".join(txt10.splitlines()[1:5]) and all(k not in say(["find", "--type", "finding"])[1]["records"][0] for k in ("answers", "referrers")))
        for flag in ("--signals", "--by-value"):
            rc, pl = say(["find", flag])
            rc2, pl2 = say(["find", "--type", "idea", flag])
            expect(f"{flag} is refused where the records listed are not findings, naming the way", rc == 1 and rc2 == 1 and "flow find --type finding" in pl["problems"][0]["msg"])
        rc, pl = say(["set", f5, "value", "low", "--note", "a measurement, nothing rests on it"])
        recs10 = load_all(c10)
        expect("set value on a finding writes it in its place, with the note under the date as for a card",
               rc == 0 and recs10[f5]["value"] == "low" and f"{today} \u2014 value set: a measurement, nothing rests on it" in recs10[f5].body
               and list(recs10[f5].fm)[list(recs10[f5].fm).index("references") + 1] == "value" and say(["check"])[0] == 0)
        rows10 = r10 / "rows.jsonl"
        rows10.write_text(json.dumps({"id": f6, "field": "value", "value": "medium", "note": "read from the survey"}) + "\n"
                          + json.dumps({"id": f5, "field": "value", "value": "none"}) + "\n", encoding="utf-8")
        rc, pl = say(["set", "--from", str(rows10)])
        recs10 = load_all(c10)
        expect("set --from sets a finding's value as a card's, `none` clearing it", rc == 0 and pl["written"] == 2 and recs10[f6]["value"] == "medium" and recs10[f5]["value"] is None)
        rc, pl = say(["find", "--type", "finding", "--value", "none"])
        expect("the finding whose value was cleared is listed as not judged", [r["id"] for r in pl["records"]] == [f5])
        say(["index"])
        index10 = c10.index.read_text(encoding="utf-8")
        listed = re.findall(r"- `(finding-\d+)`", index10.split("## Recent findings")[1].split("\n## ")[0])
        expect("the index lists the findings in the same order, a level beside each", listed == ids10(["find", "--type", "finding", "--by-value"])
               and f"- `{f1}` \u2014 Eleven trees stand on a block [reference, high]" in index10)
        pm10 = pages_manifest(c10)
        expect("the dashboard frames a finding by its value as a card, and lists the findings in that order on a route of their own: no filter of the other lists offers --by-value",
               "finding" in pm10["card"]["meters"][0]["kinds"] and pm10["card"]["meters"][0]["frame"] is True and not any("by-value" in r.get("flags", []) for r in pm10["routes"])
               and next(r for r in pm10["routes"] if r["path"] == "/flow/findings")["run"] == ["find", "--type", "finding", "--by-value"]
               and not any("type" in [p if isinstance(p, str) else p["name"] for p in r["params"]] for r in pm10["routes"] if r["path"] == "/flow/findings")
               and any(n["label"] == "Findings" and n["path"] == "/flow/findings" for n in pm10["nav"]))
        # planted: a word outside the levels on a finding, hand-edited
        bad10 = load_all(c10)[f1]
        bad10.fm["value"] = "huge"
        bad10.path.write_text(render(bad10.fm, bad10.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: V3 fails a finding's value outside the levels", rc == 1 and any(x["code"] == "V3" and "value 'huge' not in" in x["msg"] and x["id"] == f1 for x in pl["problems"]))
        bad10.fm["value"] = "high"
        bad10.path.write_text(render(bad10.fm, bad10.body), encoding="utf-8")
        # the badge: a warning that fails nothing, until a dated note of the body names the tag
        say(["tag", f1, "+badge-novel"])
        rc, pl = say(["check"])
        expect("planted: a finding with a `badge-` tag no dated note names is warned of, and nothing fails",
               rc == 0 and not pl["problems"] and any(w.startswith(f"{f1}: the tag badge-novel is a badge") for w in pl["warnings"]))
        f1rec = load_all(c10)[f1]
        f1rec.body = "A paragraph of the body that names badge-novel with no date.\n"
        f1rec.path.write_text(render(f1rec.fm, f1rec.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: the tag named in an undated paragraph is not a note: the warning stands", rc == 0 and any("badge-novel is a badge" in w for w in pl["warnings"]))
        f1rec.body = "2026-03-04 \u2014 badge-first: a note that names another badge, badge-novel-ish being no name of this one.\n"
        f1rec.path.write_text(render(f1rec.fm, f1rec.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: a dated note naming a different badge, or a longer word that starts with the tag, does not clear the warning",
               rc == 0 and any("badge-novel is a badge" in w for w in pl["warnings"]))
        note10 = r10 / "note.md"
        note10.write_text("badge-novel: the prior-art read of 2026-03 swept the survey's bibliography and found no earlier count.\n", encoding="utf-8")
        say(["note", f1, "--body", str(note10)])
        rc, pl = say(["check"])
        expect("a dated note that names the tag, written by `flow note`, clears the warning", rc == 0 and not any("badge" in w for w in pl["warnings"]))
        q10b = say(["question", "How tall is a tree?", "--summary", "The height of one."])[1]["created"][0]
        say(["answer", q10b, "--by", f1])
        rc, pl = say(["find", "--type", "finding", "--signals", "--id", f1])
        expect("--signals of a finding answering two questions lists both, in the order of their ids, and does not fail",
               rc == 0 and [x["id"] for x in pl["records"][0]["answers"]] == sorted([q10, q10b]))
        say(["tag", f2, "+badge-first"])
        say(["remove", f2, "--reason", "planted: the badge's finding is dropped"])
        rc, pl = say(["check"])
        expect("a removed finding is not warned of", rc == 0 and not any(w.startswith(f"{f2}:") for w in pl["warnings"]))
    # a finding's exception: items of a form outside [evidence] forms, on a person's direction
    with tempfile.TemporaryDirectory() as t11:
        r11 = Path(t11)
        do_init(r11, build_parser().parse_args(["init", "--log", "LOG.md"]))
        tm11 = (r11 / "flow.toml").read_text(encoding="utf-8")
        narrowed = tm11.replace('forms = ["formal", "statistical", "peer-reviewed", "stated", "reference"]', 'forms = ["statistical", "reference"]')
        assert narrowed != tm11
        (r11 / "flow.toml").write_text(narrowed + f'\n[evidence.resolvers]\nbenchmark = [{json.dumps(sys.executable)}, "bres.py"]\n', encoding="utf-8")
        (r11 / "bres.py").write_text('import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({"protocol": 1, "items": {t: {"ok": True} if t.startswith("run-") '
                                     'else {"ok": False, "why": "no such run"} for t in req["items"]}}))\n', encoding="utf-8")
        (r11 / "papers").mkdir()
        (r11 / "papers" / "note.md").write_text("# Note\n\n## Row counts\n\nSix rows.\n", encoding="utf-8")
        c11 = Config(r11)
        say = lambda argv, day=today: dispatched(c11, argv, today=day, as_json=True, quiet=True)
        ref11, stated11, bench11 = "reference:https://example.org/a", "stated:papers/note.md#row-counts", "benchmark:run-1"
        why = "On the person's direction of 2026-12-01: the project holds no accepted-form evidence of it yet; a proof would give it some."
        rc, pl = say(["finding", "Six rows", "--evidence", ref11, stated11])
        expect("an item of a form outside [evidence] forms is refused at the mint, the refusal naming the accepted forms and `--exception`",
               rc == 1 and "form 'stated' is not one [evidence] forms lists (statistical, reference)" in pl["problems"][0]["msg"] and "--exception NOTE" in pl["problems"][0]["msg"])
        for bad_note, word in (("", "never empty"), ("   ", "never empty"), ("one\ntwo", "one line")):
            rc, pl = say(["finding", "Six rows", "--evidence", stated11, "--exception", bad_note])
            expect(f"an exception note {bad_note!r} is refused", rc == 1 and word in pl["problems"][0]["msg"])
        rc, pl = say(["finding", "Six rows", "--evidence", "invented:x", "--exception", why])
        expect("a form the flow does not know is refused under an exception too, the forms it knows named",
               rc == 1 and "form 'invented' is not one the flow knows (formal, statistical, peer-reviewed, stated, reference, benchmark)" in pl["problems"][0]["msg"] and "[evidence.resolvers]" in pl["problems"][0]["msg"])
        rc, pl = say(["finding", "Six runs", "--evidence", "benchmark:nope", "--exception", why])
        expect("a form bound under [evidence.resolvers] is resolved as it is today under an exception: the resolver's refusal stands",
               rc == 1 and "no such run" in pl["problems"][0]["msg"])
        rc, pl = say(["finding", "Six rows", "--evidence", ref11, stated11, bench11, "--exception", why])
        e1 = pl["created"][0]
        rec11 = load_all(c11)[e1]
        keys11 = list(rec11.fm)
        expect("with --exception a finding takes items of any form the flow knows, each resolved as it is, and carries the note after its references",
               rc == 0 and rec11["exception"] == why and keys11[keys11.index("references") + 1] == "exception" and "value" not in rec11.fm)
        rc, pl = say(["finding", "Two rows", "--evidence", "stated:papers/note.md#nowhere", "--exception", why])
        expect("an item under an exception that does not resolve is refused as before", rc == 1 and "nowhere" in pl["problems"][0]["msg"])
        plain = say(["finding", "Plain", "--evidence", "reference:https://example.org/p"])[1]["created"][0]
        rc, pl = say(["check"])
        txt = text_of(c11, ["check"])
        expect("check passes the standing finding whose outside items an exception covers, and counts it in its green line",
               rc == 0 and not pl["problems"] and not pl["warnings"] and pl["coverage"]["exceptions"] == 1 and "evidence forms statistical, reference, 1 exception;" in txt)
        # planted: the exception gone from a finding that holds an item outside the forms
        rec11 = load_all(c11)[e1]
        saved11 = dict(rec11.fm)
        rec11.fm.pop("exception")
        rec11.path.write_text(render(rec11.fm, rec11.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: a finding with an item outside [evidence] forms and no exception fails V6, once for each such item",
               rc == 1 and len([x for x in pl["problems"] if x["code"] == "V6" and x["id"] == e1 and "carries no exception" in x["msg"]]) == 2
               and pl["coverage"]["exceptions"] == 0)
        rc, pl = say(["set", e1, "exception", why])
        expect("flow set sets the exception on a standing finding, in its place, and the check is green again",
               rc == 0 and load_all(c11)[e1]["exception"] == why and say(["check"])[0] == 0)
        again = "Reworded on the person's direction of 2026-12-02: the benchmark's run is the proof meanwhile."
        rc, pl = say(["set", e1, "exception", again])
        body11 = load_all(c11)[e1].body
        expect("flow set rewords it, the old words kept in a dated note", rc == 0 and load_all(c11)[e1]["exception"] == again and f"{today} — exception reworded; it read: " in body11 and why in body11)
        rc, pl = say(["set", e1, "exception", "none"])
        expect("set exception none is refused while an item is outside [evidence] forms, naming the item and the forms",
               rc == 1 and "stated:papers/note.md#row-counts" in pl["problems"][0]["msg"] and "statistical, reference" in pl["problems"][0]["msg"] and load_all(c11)[e1]["exception"] == again)
        rc, pl = say(["set", e1, "exception", ""])
        expect("set exception with no words is refused", rc == 1 and "never empty" in pl["problems"][0]["msg"])
        # show, find, the index and the dashboard's face carry the note
        expect("flow show prints the note", again in text_of(c11, ["show", e1]))
        found = text_of(c11, ["find", "--exception"])
        expect("find --exception lists the findings that carry one, each with its note, and no other",
               e1 in found and plain not in found and f"  exception: {again}" in found and "1 record(s)" in found)
        expect("the index's line of the finding carries the note", f"exception: {again}" in c11.index.read_text(encoding="utf-8"))
        card11 = [x for x in say(["find", "--exception"])[1]["records"]][0]
        expect("the dashboard's face of the finding says the exception on a line of its own", {"label": "exception", "text": again} in card11["lines"])
        # item 6: what leaves the finding with accepted forms alone takes the attribute with it
        rc, pl = say(["evidence", e1, "--retire", stated11, "--reason", "the document went"])
        expect("retiring an outside item leaves the exception, the other outside item still held",
               rc == 0 and load_all(c11)[e1]["exception"] == again and "exceptions_removed" not in pl)
        txt = text_of(c11, ["evidence", e1, "--replace", bench11, "reference:https://example.org/b"])
        recs11 = load_all(c11)
        expect("replacing the last outside item removes the exception, says so, and leaves a dated note of what it read",
               "exception" not in recs11[e1].fm and f"removed the exception of {e1}" in txt and f"  it read: {again}" in txt
               and f"{today} — exception removed, the items being of accepted forms alone; it read: " in recs11[e1].body and again in recs11[e1].body
               and say(["check"])[0] == 0)
        expect("the check's closing line counts no exception where there is none, and reads as it did",
               "evidence forms statistical, reference; resolver" in text_of(c11, ["check"]) and not any("exception" in ln for ln in text_of(c11, ["check"]).splitlines() if ln.startswith("flow check:")))
        # an outside item is refused without an exception, on `flow evidence` too, and taken with one
        rc, pl = say(["evidence", e1, stated11])
        expect("flow evidence refuses an outside item on a finding with no exception, naming `--exception`", rc == 1 and "--exception NOTE" in pl["problems"][0]["msg"])
        say(["set", e1, "exception", why])
        rc, pl = say(["check"])
        expect("an exception on a finding of accepted forms alone is warned of, and fails nothing",
               rc == 0 and any(w.startswith(f"{e1}: carries an exception, and its items are of [evidence] forms alone") for w in pl["warnings"]))
        rc, pl = say(["evidence", e1, stated11])
        expect("flow evidence adds an outside item to a finding that carries an exception, and the exception stays",
               rc == 0 and load_all(c11)[e1]["exception"] == why and say(["check"])[0] == 0)
        rc, pl = say(["evidence", e1, "--retire", stated11, "--reason", "gone"])
        expect("retiring the last outside item removes the exception", rc == 0 and pl["exceptions_removed"] == [{"id": e1, "exception": why}] and "exception" not in load_all(c11)[e1].fm)
        # the bulk forms: a row never carries an exception, the finding's own is read
        rows11 = r11 / "rows.jsonl"
        rows11.write_text(json.dumps({"id": e1, "evidence": [stated11]}) + "\n", encoding="utf-8")
        rc, pl = say(["evidence", "--from", str(rows11)])
        expect("evidence --from refuses an outside item on a finding with no exception, the refusal naming `--exception`",
               rc == 1 and pl["written"] == 0 and "--exception NOTE" in pl["refused"][0]["msg"])
        say(["set", e1, "exception", why])
        rc, pl = say(["evidence", "--from", str(rows11)])
        expect("evidence --from takes it where the finding carries an exception", rc == 0 and pl["written"] == 1 and load_all(c11)[e1]["exception"] == why)
        rows11.write_text(json.dumps({"id": e1, "old": stated11, "new": "reference:https://example.org/c"}) + "\n", encoding="utf-8")
        txt = text_of(c11, ["evidence", "--replace-from", str(rows11)])
        expect("evidence --replace-from that leaves accepted forms alone removes the exception and says so, the note kept",
               "exception" not in load_all(c11)[e1].fm and f"removed the exception of {e1}" in txt and f"exception removed, the items being of accepted forms alone; it read: " in load_all(c11)[e1].body)
        say(["set", e1, "exception", why])
        say(["evidence", e1, stated11])
        rows11.write_text(json.dumps({"id": e1, "old": stated11, "reason": "the document went"}) + "\n", encoding="utf-8")
        txt = text_of(c11, ["evidence", "--retire-from", str(rows11)])
        expect("evidence --retire-from that leaves accepted forms alone removes the exception and says so, the note kept",
               "exception" not in load_all(c11)[e1].fm and f"removed the exception of {e1}" in txt and f"  it read: {why}" in txt
               and f"exception removed, the items being of accepted forms alone; it read: " in load_all(c11)[e1].body
               and f"evidence `{stated11}` retired: the document went" in load_all(c11)[e1].body and say(["check"])[0] == 0)
        # set --from
        say(["set", e1, "exception", why])
        rows11.write_text(json.dumps({"id": plain, "field": "exception", "value": why}) + "\n" + json.dumps({"id": e1, "field": "exception", "value": "none"}) + "\n", encoding="utf-8")
        rc, pl = say(["set", "--from", str(rows11)])
        expect("set --from takes the field: it sets one, and `none` clears a finding of accepted forms alone", rc == 0 and pl["written"] == 2
               and load_all(c11)[plain]["exception"] == why and "exception" not in load_all(c11)[e1].fm)
        say(["set", plain, "exception", "none"])
        # a composite
        o1 = say(["finding", "Outside one", "--evidence", stated11, "--exception", why])[1]["created"][0]
        o2 = say(["finding", "Outside two", "--evidence", bench11, "--exception", why])[1]["created"][0]
        rc, pl = say(["finding", "Both", "--compose", o1, o2])
        expect("a composite whose parts' evidence holds an item outside [evidence] forms is refused without --exception, naming the part and the item",
               rc == 1 and o1 in pl["problems"][0]["msg"] and stated11 in pl["problems"][0]["msg"] and "--exception NOTE" in pl["problems"][0]["msg"])
        rc, pl = say(["finding", "Both", "--compose", o1, o2, "--exception", why])
        expect("--compose with --exception takes them", rc == 0 and load_all(c11)[pl["created"][0]]["evidence"] == [stated11, bench11])
        rc, pl = say(["finding", "Both and a plain one", "--compose", plain, o2, "--exception", why])
        expect("a composite of parts of accepted forms and one outside needs and takes the exception too", rc == 0)
        # planted: a note the check cannot read
        rec11 = load_all(c11)[o1]
        rec11.fm["exception"] = ""
        rec11.path.write_text(render(rec11.fm, rec11.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: an empty exception fails V3", rc == 1 and any(x["code"] == "V3" and x["id"] == o1 and "exception is a note" in x["msg"] for x in pl["problems"]))
        rec11.fm["exception"] = why
        rec11.path.write_text(render(rec11.fm, rec11.body), encoding="utf-8")
        rc, pl = say(["doctor"])
        expect("the doctor skips a finding's exception as it skips a value: a tree with and without it is clean", rc == 0 and say(["check"])[0] == 0)
    # a second reader's check kept on the finding: the record, the clearing, the view
    with tempfile.TemporaryDirectory() as t13:
        r13 = Path(t13)
        do_init(r13, build_parser().parse_args(["init", "--log", "LOG.md"]))
        tm13 = (r13 / "flow.toml").read_text(encoding="utf-8")
        wide = tm13.replace('forms = ["formal", "statistical", "peer-reviewed", "stated", "reference"]',
                            'forms = ["formal", "statistical", "peer-reviewed", "stated", "reference", "benchmark"]')
        assert wide != tm13
        (r13 / "flow.toml").write_text(wide + f'\n[evidence.resolvers]\nbenchmark = [{json.dumps(sys.executable)}, "bres.py"]\n', encoding="utf-8")
        (r13 / "bres.py").write_text('import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({"protocol": 1, "items": {t: {"ok": True} for t in req["items"]}}))\n',
                                     encoding="utf-8")
        (r13 / "papers").mkdir()
        (r13 / "papers" / "note.md").write_text("# Note\n\n## Row counts\n\nSix rows.\n\n## Other\n\nText.\n", encoding="utf-8")
        c13 = Config(r13)
        say = lambda argv, day=today, c=None: dispatched(c or c13, argv, today=day, as_json=True, quiet=True)
        read13 = lambda i: load_all(c13)[i]
        stated13, ref13, bench13 = "stated:papers/note.md#row-counts", "reference:https://example.org/a", "benchmark:run-1"
        k1 = say(["finding", "Six rows", "--summary", "Six rows.", "--evidence", stated13])[1]["created"][0]
        k2 = say(["finding", "A run", "--summary", "One run.", "--evidence", bench13, ref13])[1]["created"][0]
        k3 = say(["finding", "A link", "--summary", "A link.", "--evidence", ref13])[1]["created"][0]
        body13 = r13 / "read.md"
        body13.write_text("Opened the note whole.\n\nNot checked: the figure in the summary.\n", encoding="utf-8")
        expect("a finding minted carries no crosscheck, and the field is not in its keys", all("crosscheck" not in read13(i).fm for i in (k1, k2, k3)))
        expect("find --crosscheck none lists the standing findings with no record, and owed those of them with no machine-checked item",
               [r["id"] for r in say(["find", "--crosscheck", "none"])[1]["records"]] == [k1, k2, k3]
               and [r["id"] for r in say(["find", "--crosscheck", "owed"])[1]["records"]] == [k1, k3])
        k4 = say(["finding", "A proof", "--summary", "A proof.", "--evidence", "formal:Lib/Foo.lean#lemma_L"])[1]["created"][0]
        owed = lambda: [r["id"] for r in say(["find", "--crosscheck", "owed"])[1]["records"]]
        expect("a finding resting on `formal` is owed where no formal resolver is bound (no formal.toml at the root), the form being resolved by none",
               c13.resolvers["formal"][0] == [] and k4 in owed())
        c13.resolvers["formal"] = (["frm", "resolve", "--protocol"], "flow.toml's [evidence.resolvers]")
        expect("where the formal resolver is bound and not switched off, a finding resting on `formal` is machine-checked and not owed",
               k4 not in owed() and owed() == [k1, k3])
        c13.resolvers["formal"] = ([], "disabled in flow.toml's [evidence.resolvers]")
        expect("with `formal = []` it is owed again", k4 in owed())
        c13.resolvers["formal"] = ([], "no formal.toml at the root")
        rc, pl = say(["remove", k4, "--reason", "only here for the owed cases"])
        rc, pl = say(["crosscheck", k1, "--by", "a fresh reader"])
        expect("a crosscheck with no --body is refused, both being required", rc == 1 and "both required" in pl["problems"][0]["msg"] and "crosscheck" not in read13(k1).fm)
        rc, pl = say(["crosscheck", k1, "--body", str(body13)])
        expect("a crosscheck with no --by is refused", rc == 1 and "both required" in pl["problems"][0]["msg"])
        empty13 = r13 / "empty.md"
        empty13.write_text("\n", encoding="utf-8")
        rc, pl = say(["crosscheck", k1, "--by", "a fresh reader", "--body", str(empty13)])
        expect("an empty body is refused and nothing is written", rc == 1 and "empty" in pl["problems"][0]["msg"] and "crosscheck" not in read13(k1).fm)
        rc, pl = say(["crosscheck", k1, "--by", "two\nlines", "--body", str(body13)])
        expect("a --by of two lines is refused", rc == 1 and "one line" in pl["problems"][0]["msg"])
        rc, pl = say(["crosscheck", k1, "--by", "a fresh reader", "--body", str(body13)])
        r1 = read13(k1)
        expect("a crosscheck writes who and the day after the exception's place, and the file as a dated note",
               rc == 0 and r1["crosscheck"] == {"by": "a fresh reader", "date": today}
               and list(r1.fm)[list(r1.fm).index("references") + 1] == "crosscheck"
               and f"{today} \u2014 crosscheck by a fresh reader:\n\nOpened the note whole." in r1.body and "Not checked: the figure" in r1.body)
        expect("the check passes it, the doctor leaves it, and find --crosscheck none no longer lists it",
               say(["check"])[0] == 0 and say(["doctor"])[0] == 0 and [r["id"] for r in say(["find", "--crosscheck", "none"])[1]["records"]] == [k2, k3])
        expect("flow show prints the record", "crosscheck: read by a fresh reader, " + today in text_of(c13, ["show", k1]))
        rc, pl = say(["crosscheck", k1, "--by", "another reader", "--body", str(body13)])
        expect("a second read replaces the first and adds its note", rc == 0 and read13(k1)["crosscheck"]["by"] == "another reader" and read13(k1).body.count("crosscheck by") == 2)
        rc, pl = say(["crosscheck", "idea-0001", "--by", "x", "--body", str(body13)])
        expect("a crosscheck of no finding is refused", rc == 1)
        # --from: one object a line, all or none
        rows13 = r13 / "rows.jsonl"
        rows13.write_text(json.dumps({"id": k2, "by": "reader B", "body": "Opened the run.\n\nNot checked: the resolver."}) + "\n"
                          + json.dumps({"id": k3, "by": "reader B", "body": "Opened the link."}) + "\n", encoding="utf-8")
        rc, pl = say(["crosscheck", "--from", str(rows13)])
        expect("crosscheck --from writes every row, the body the note's text, each finding with its own note",
               rc == 0 and pl["changed"] == [k2, k3] and read13(k2)["crosscheck"]["by"] == "reader B" and "Not checked: the resolver." in read13(k2).body
               and "Opened the link." in read13(k3).body)
        for what, rows in (("a missing key", [{"id": k1, "by": "x"}]), ("an unknown key", [{"id": k1, "by": "x", "body": "b", "why": "y"}]),
                           ("a body that is no string", [{"id": k1, "by": "x", "body": 3}]), ("an empty body", [{"id": k1, "by": "x", "body": "  "}]),
                           ("an id twice", [{"id": k1, "by": "x", "body": "b"}, {"id": k1, "by": "y", "body": "b"}]),
                           ("an id that is no finding", [{"id": k1, "by": "x", "body": "b"}, {"id": "idea-0001", "by": "x", "body": "b"}])):
            before13 = read13(k1).body
            rows13.write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
            rc, pl = say(["crosscheck", "--from", str(rows13)])
            expect(f"planted: a rows file with {what} is refused whole, each bad row named, and nothing is written", rc == 1 and "row" in pl["problems"][0]["msg"] and read13(k1).body == before13)
        rows13.write_text("not json\n", encoding="utf-8")
        rc, pl = say(["crosscheck", "--from", str(rows13)])
        expect("a line that is no JSON is refused with its row number", rc == 1 and "row 1" in pl["problems"][0]["msg"])
        rc, pl = say(["crosscheck", "--from", str(rows13), k1])
        expect("--from takes no finding beside it", rc == 1 and "beside it" in pl["problems"][0]["msg"])
        # the clearing: title, summary, evidence; a path's move keeps it
        def reread(i):
            say(["crosscheck", i, "--by", "reader C", "--body", str(body13)])
            return read13(i)["crosscheck"]
        folded13 = f"Crosscheck of {today} by reader C cleared."
        for what, argv, said in (("a title set", ["set", k1, "title", "Seven rows"], folded13),
                                 ("a summary set", ["set", k1, "summary", "Seven rows, at most."], f"{today} \u2014 crosscheck of {today} by reader C cleared: the summary changed; it read: "),
                                 ("an item added", ["evidence", k1, ref13], f"crosscheck of {today} by reader C cleared: evidence added: `{ref13}`"),
                                 ("an item replaced", ["evidence", k1, "--replace", ref13, "reference:https://example.org/b"], folded13),
                                 ("an item retired", ["evidence", k1, "--retire", "reference:https://example.org/b", "--reason", "gone"], folded13)):
            reread(k1)
            rc, pl = say(argv)
            r1 = read13(k1)
            expect(f"{what} clears the crosscheck, reports it in the output and leaves a dated line saying what changed",
                   rc == 0 and "crosscheck" not in r1.fm and pl["crosschecks_cleared"] == [{"id": k1, "date": today}]
                   and said in r1.body.rsplit("\n\n", 1)[-1] and ("cleared:" not in r1.body.rsplit("\n\n", 1)[-1]) == (said == folded13))
        reread(k1)
        out13 = text_of(c13, ["set", k1, "summary", "Eight rows."])
        expect("the output says `crosscheck of DATE cleared`", f"crosscheck of {today} cleared: {k1}" in out13)
        reread(k1)
        rc, pl = say(["set", k1, "summary", "Eight rows."])
        expect("a set that changes nothing keeps the crosscheck", rc == 0 and read13(k1)["crosscheck"]["by"] == "reader C" and pl["crosschecks_cleared"] == [])
        rc, pl = say(["set", k1, "value", "high"])
        expect("a value set, a tag and a note keep it, none of them touching the claim",
               rc == 0 and say(["tag", k1, "+x"])[0] == 0 and say(["note", k1, "--body", str(body13)])[0] == 0 and "crosscheck" in read13(k1).fm)
        rows13.write_text(json.dumps({"id": k1, "field": "title", "value": "Nine rows"}) + "\n" + json.dumps({"id": k1, "field": "title", "value": "Ten rows"}) + "\n"
                          + json.dumps({"id": k2, "field": "value", "value": "low"}) + "\n", encoding="utf-8")
        reread(k2)
        rc, pl = say(["set", "--from", str(rows13)])
        expect("set --from clears it once for a record whose rows changed the title, and keeps it where a row changed nothing of the claim",
               rc == 0 and pl["crosschecks_cleared"] == [{"id": k1, "date": today}] and "crosscheck" not in read13(k1).fm and "crosscheck" in read13(k2).fm)
        reread(k2)
        reread(k3)
        rows13.write_text(json.dumps({"id": k2, "evidence": ["reference:https://example.org/c"]}) + "\n", encoding="utf-8")
        rc, pl = say(["evidence", "--from", str(rows13)])
        expect("evidence --from clears the crosscheck of the findings it adds to and no other",
               rc == 0 and pl["crosschecks_cleared"] == [{"id": k2, "date": today}] and "crosscheck" not in read13(k2).fm and "crosscheck" in read13(k3).fm)
        reread(k2)
        rows13.write_text(json.dumps({"id": k2, "old": "reference:https://example.org/c", "new": "reference:https://example.org/d"}) + "\n", encoding="utf-8")
        rc, pl = say(["evidence", "--replace-from", str(rows13)])
        expect("evidence --replace-from clears it", rc == 0 and pl["crosschecks_cleared"] == [{"id": k2, "date": today}] and "crosscheck" not in read13(k2).fm)
        say(["evidence", k2, "reference:https://example.org/g"])
        reread(k2)
        rows13.write_text(json.dumps({"id": k2, "old": "reference:https://example.org/g", "reason": "gone"}) + "\n", encoding="utf-8")
        rc, pl = say(["evidence", "--retire-from", str(rows13)])
        expect("evidence --retire-from clears it", rc == 0 and pl["crosschecks_cleared"] == [{"id": k2, "date": today}] and "crosscheck" not in read13(k2).fm)
        reread(k2)
        reread(k3)
        rc, pl = say(["evidence", "--move", "reference:https://example.org/d", "reference:https://example.org/e"])
        expect("a path's move keeps the crosscheck, and so does --move-from: the items are the same ones elsewhere",
               rc == 0 and pl["replaced"] == 1 and pl["crosschecks_cleared"] == [] and read13(k2)["crosscheck"]["by"] == "reader C" and "crosscheck of" not in read13(k2).body.split("example.org/e")[-1])
        rows13.write_text(json.dumps({"old": "reference:https://example.org/e", "new": "reference:https://example.org/f"}) + "\n", encoding="utf-8")
        rc, pl = say(["evidence", "--move-from", str(rows13)])
        expect("--move-from keeps it too", rc == 0 and pl["replaced"] == 1 and "crosscheck" in read13(k2).fm and say(["check"])[0] == 0)
        # planted: a record the check cannot read
        rec13 = read13(k3)
        rec13.fm["crosscheck"] = "reader C"
        rec13.path.write_text(render(rec13.fm, rec13.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: a crosscheck that is no who-and-day fails V3", rc == 1 and any(x["code"] == "V3" and x["id"] == k3 and "crosscheck is who read" in x["msg"] for x in pl["problems"]))
        rec13.fm["crosscheck"] = {"by": "reader C", "date": "2999-01-01"}
        rec13.path.write_text(render(rec13.fm, rec13.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: a crosscheck dated in the future fails V20", rc == 1 and any(x["code"] == "V20" and x["id"] == k3 for x in pl["problems"]))
        rec13.fm.pop("crosscheck")
        rec13.path.write_text(render(rec13.fm, rec13.body), encoding="utf-8")
        expect("a finding with no crosscheck at all fails nothing", say(["check"])[0] == 0)
        # a removed finding is no one's to read
        say(["remove", k3, "--reason", "planted"])
        rc, pl = say(["crosscheck", k3, "--by", "x", "--body", str(body13)])
        expect("a removed finding takes no crosscheck and is not listed as owing one", rc == 1 and k3 not in [r["id"] for r in say(["find", "--crosscheck", "none"])[1]["records"]])
        # flow state's first line names the script's version, after the parameters
        c13.script_version = "v9.9.9"
        expect("flow state's first line ends with the script's version, the parameters before it as they were",
               state_lines(c13, recs=load_all(c13), today=today)[0][0].startswith("flow.toml: title \u2264 100 characters")
               and state_lines(c13, recs=load_all(c13), today=today)[0][0].endswith("(0 = no limit); flow script v9.9.9")
               and say(["state"])[1]["script_version"] == "v9.9.9")
        c13.script_version = None
        expect("with no version known the line is as it was", state_lines(c13, recs=load_all(c13), today=today)[0][0].endswith("(0 = no limit)"))
    # the card's face: `place` and `lines` from one function, `flow table`, and the manifest's `card`, `home` and routes
    with tempfile.TemporaryDirectory() as t9:
        r9 = Path(t9)
        do_init(r9, build_parser().parse_args(["init", "--log", "LOG.md"]))
        toml9 = (r9 / "flow.toml").read_text(encoding="utf-8")
        (r9 / "flow.toml").write_text(re.sub(r"(?m)^agent = \d+\nowner = \d+$", "mentor = 2\nagent = 4\nowner = 0", toml9, count=1), encoding="utf-8")  # three hands, the file's order
        c9 = Config(r9)
        d0, d3, d9 = "2026-11-13", "2026-11-10", "2026-11-04"
        (r9 / "res.md").write_text("Done.\n")
        say = lambda argv, day=d0, c=None: dispatched(c or c9, argv, today=day, as_json=True, quiet=True)
        made = lambda argv, day=d0: say(argv, day)[1]["created"][0]
        by9 = lambda i, day=d0: next(r for r in say(["find", "--id", i], day)[1]["records"])
        lines9 = lambda i, day=d0: {x["label"]: x["text"] for x in by9(i, day)["lines"]}
        g1 = made(["goal", "Know every street tree's health by spring"])
        d1 = made(["direction", "Sample by street segment"])
        g2 = made(["goal", "A goal nobody serves yet"])
        # ideas: fresh, and consumed, which produced a question and a task
        i_fresh = made(["idea", "Photos could date the leaf drop", "--value", "high", "--for", "agent"])
        i_made = made(["idea", "Street age may predict canopy loss"])
        i_gone = made(["idea", "Plant a species mix by postcode"])
        # questions: serving, blocked (a record, a date and words, the date past one), parked, held, answered
        q_serves = made(["question", "Does a photo agree with the crew's count?", "--serves", g1, "--serves", d1, "--size", "medium", "--value", "high", "--ref", i_made])
        t_for = made(["task", "Photograph the old trees of one street", "--ref", q_serves, "--size", "small", "--due", "2026-11-20", "--for", "owner"])
        q_block = made(["question", "How many trees are missing from the inventory?", "--serves", g1, "--for", "agent"])
        say(["block", q_block, "--on", t_for, "--on", "2026-12-01", "--on", "2026-11-10", "--on", "the parks office's permit", "--reason", "Needs the street photos and the permit."], d9)
        q_park = made(["question", "Is the old street list complete?", "--for", "owner"])
        say(["park", q_park, "--reason", "Waits on the new export.", "--revival", "The export lands."])
        q_held = made(["question", "Which species lose the most canopy?", "--for", "agent"])
        say(["draw", q_held, "--owner", "agent"], d3)
        q_plain = made(["question", "A question that serves nothing"])
        q_done = made(["question", "Does the photo method work on evergreens?", "--for", "owner"])
        (r9 / "papers").mkdir(exist_ok=True)
        (r9 / "papers" / "note.md").write_text("# Note\n\n## Note\n\nEvergreens keep their leaves.\n")
        f_ans = made(["finding", "The photo method fails on evergreens", "--evidence", "reference:https://example.org/evergreens", "--evidence", "stated:papers/note.md#note", "--ref", q_done, "--answers", q_done])
        made(["task", "A task with nothing to say"])
        t_held = made(["task", "Count the missing trees on one road", "--for", "agent"])
        say(["draw", t_held, "--owner", "agent"], d0)
        t_done = made(["task", "Export the inventory"])
        say(["draw", t_done, "--owner", "agent"])
        say(["make", t_done, "--resolution", str(r9 / "res.md")])
        t_abort = made(["task", "Fly the canopy with a drone", "--for", "agent"])
        say(["draw", t_abort, "--owner", "agent"])
        say(["abort", t_abort, "--reason", "Not allowed over the harbour."])
        made(["task", "A task for the next question", "--ref", i_made])
        say(["remove", i_gone, "--reason", "Unrelated."])
        i_made_q = made(["question", "Whether street age predicts loss", "--ref", i_made, "--serves", g1, "--for", "owner"])
        say(["consume", i_made])
        # place: where the card is, in words
        place9 = lambda i, day=d0: by9(i, day)["place"]
        expect("place: a held card is its holder and the days since drawn, `today` for none, `1 day` and `N days` otherwise",
               place9(q_held) == "agent, 3 days" and place9(t_held) == "agent, today" and place9(q_held, "2026-11-11") == "agent, 1 day")
        expect("place: a live card in no hand is its owner's deck or the common deck, a closed one its pile",
               place9(q_park) == "owner's deck" and place9(q_plain) == "common deck" and place9(i_fresh) == "agent's deck"
               and place9(t_done) == "discard pile" and place9(q_done) == "discard pile" and place9(t_abort) == "graveyard" and place9(i_gone) == "graveyard")
        expect("place: null for a finding, a goal and a direction, which are no cards", all(by9(i)["place"] is None for i in (f_ans, g1, d1)))
        # lines: each label where it holds something, in the brief's order, and absent where nothing
        w = lines9(q_block)
        expect("lines waits: each item of the block that holds today, a record by its title, a date and words as written, then the reason; a date reached is not named",
               list(w) == ["waits", "serves"] and w["waits"] == "Photograph the old trees of one street; 2026-12-01; the parks office's permit \u2014 Needs the street photos and the permit."
               and "2026-11-01" not in w["waits"])
        expect("lines parked: the reason", lines9(q_park) == {"parked": "Waits on the new export."})
        expect("lines due and for: a task's due date, and the questions it references by title",
               lines9(t_for) == {"due": "2026-11-20", "for": "Does a photo agree with the crew's count?"})
        t_back = made(["task", "Count the street's trees by hand", "--size", "small"])
        q_back = made(["question", "How many trees does the street hold?", "--ref", t_back])
        expect("planted: lines for reads a connection from the question's side: a question referencing a task that references nothing is the task's for line",
               by9(t_back)["references"] == [] and lines9(t_back) == {"for": "How many trees does the street hold?"} and by9(q_back)["references"] == [t_back])
        expect("lines serves: a question's goals and directions by title, in the order written; the labels stand in order",
               lines9(q_serves) == {"serves": "Know every street tree's health by spring; Sample by street segment"}
               and [x["label"] for x in by9(q_serves)["lines"]] == ["serves"])
        expect("lines answered by and answers: the finding's title on the question, the question's title on the finding, and the finding's evidence forms",
               lines9(q_done) == {"answered by": "The photo method fails on evergreens"}
               and lines9(f_ans) == {"answers": "Does the photo method work on evergreens?", "evidence": "reference, stated"})
        expect("lines fresh: an open idea that produced nothing; produced: the titles of what a consumed idea made",
               lines9(i_fresh) == {"fresh": "it has produced nothing yet"} and lines9(i_made) == {"produced": "Does a photo agree with the crew's count?; A task for the next question; Whether street age predicts loss"})
        expect("lines served by: the open questions a goal or a direction has, none where there are none",
               lines9(g1) == {"served by": "3 open questions"} and lines9(d1) == {"served by": "1 open question"} and lines9(g2) == {})
        expect("lines: a record with nothing to say has none, and a removed idea neither fresh nor produced",
               by9(q_plain)["lines"] == [] and by9(i_gone)["lines"] == [])
        expect("a ranked, held card carries both keys under `show` as under `find`",
               all("place" in x and "lines" in x for x in say(["show", t_for])[1]["records"]))
        # the table: three hands, the goals and the directions, decks, the common deck and two piles, in the order of the brief
        zs = say(["table"])[1]["zones"]
        expect("flow table: a hand for each owner but `agent` in the file's order and then `agent`'s, the goals and the directions of the board, the decks in the same order, the common deck, the discard pile, the graveyard",
               [(z["kind"], z["owner"], z["title"]) for z in zs] == [
                   ("hand", "mentor", "mentor's hand"), ("hand", "owner", "owner's hand"), ("hand", "agent", "agent's hand"),
                   ("board", None, "the goals"), ("board", None, "the directions"),
                   ("deck", "mentor", "mentor's deck"), ("deck", "owner", "owner's deck"), ("deck", "agent", "agent's deck"),
                   ("deck", None, "the common deck"), ("pile", None, "the discard pile"), ("pile", None, "the graveyard")]
               and all(list(z) == ["kind", "owner", "title", "count", "note", "room", "find", "cards"] for z in zs))
        zone = lambda title, top=None: next(z for z in say(["table"] + (["--top", str(top)] if top else []))[1]["zones"] if z["title"] == title)
        h_men, h_own, h_ag = zone("mentor's hand"), zone("owner's hand"), zone("agent's hand")
        expect("a hand with a limit says `N of L` and its room, an empty one too; a hand with no limit says `N held, no limit` and no room",
               (h_men["note"], h_men["room"], h_men["count"], h_men["cards"]) == ("0 of 2", 2, 0, [])
               and (h_ag["note"], h_ag["room"], h_ag["count"]) == ("2 of 4", 2, 2) and (h_own["note"], h_own["room"], h_own["count"]) == ("0 held, no limit", None, 0))
        for n in range(1, 5):
            made(["task", f"Common task {n}"], f"2026-11-0{n}")
        c_rank = made(["task", "A late ranked common task"])
        c_rank2 = made(["task", "An earlier ranked common task"])
        say(["rank", "--set", q_held, t_for, c_rank2, c_rank])
        # a hand: its cards by rank and then the unranked by drawn
        say(["draw", q_plain, "--owner", "owner"], d9)
        say(["draw", t_for, "--owner", "owner"], d3)
        h_ag, h_own = zone("agent's hand"), zone("owner's hand")
        expect("a hand lists all its cards, the ranked by rank and then the unranked by drawn, each as `flow find --json` gives it",
               [c["id"] for c in h_ag["cards"]] == [q_held, t_held] and [c["id"] for c in h_own["cards"]] == [t_for, q_plain]
               and h_own["note"] == "2 held, no limit" and h_own["cards"][0]["place"] == "owner, 3 days" and h_own["cards"][1]["place"] == "owner, 9 days"
               and h_own["cards"][0] == by9(t_for))
        # a deck: the ranked by rank, then the unranked oldest first, the top five, `N` in all, whatever the standing
        com = zone("the common deck")
        ids = [c["id"] for c in com["cards"]]
        expect("a deck shows its top five by default, the ranked first by rank, then the unranked oldest first, and counts every card of it",
               len(ids) == 5 and ids[:2] == [c_rank2, c_rank] and [by9(i)["rank"] for i in ids[:2]] == [3, 4] and com["count"] == len(say(["find", "--deck", "common"])[1]["records"]) and com["count"] > 5
               and [by9(i)["created"] for i in ids[2:]] == sorted(by9(i)["created"] for i in ids[2:]))
        expect("the common deck's note says what is on the ranked list before the standings, each count of a standing that holds a card",
               re.fullmatch(r"2 on the ranked list, \d+ ready", com["note"]) is not None)
        expect("--top N cuts a deck to N, the count staying whole; a hand and a pile are no deck's to cut",
               len(zone("the common deck", 2)["cards"]) == 2 and zone("the common deck", 2)["count"] == com["count"]
               and len(zone("the common deck", 50)["cards"]) == com["count"] and len(zone("owner's hand", 1)["cards"]) == 2
               and zone("the graveyard", 1)["cards"] == [])
        rc, pl = say(["table", "--top", "0"])
        expect("--top below 1 is refused", rc == 1 and "--top 0" in pl["problems"][0]["msg"])
        od = zone("owner's deck")
        expect("an owner's deck lists its cards in the same order, with the standings of all of them counted",
               od["count"] == 2 and re.fullmatch(r"1 ready, 1 parked", od["note"]) is not None and od["room"] is None)
        goals9, dirs9 = zone("the goals"), zone("the directions")
        expect("the board's zones hold every open goal and every open direction, the oldest first, each as `flow find --json` gives it, with no room; `--top` cuts neither",
               [c["id"] for c in goals9["cards"]] == [g1, g2] and [c["id"] for c in dirs9["cards"]] == [d1] and goals9["cards"][0] == by9(g1)
               and (goals9["count"], goals9["note"], goals9["room"], dirs9["count"], dirs9["note"], dirs9["room"]) == (2, "2 open", None, 1, "1 open", None)
               and {x["label"]: x["text"] for x in goals9["cards"][0]["lines"]} == {"served by": "3 open questions"}
               and len(zone("the goals", 1)["cards"]) == 2 and zone("the goals", 1)["count"] == 2)
        discard, grave = zone("the discard pile"), zone("the graveyard")
        expect("a pile holds no cards and says what it holds, by state",
               (discard["cards"], discard["count"], discard["note"]) == ([], 3, "1 done, 1 answered, 1 consumed")
               and (grave["cards"], grave["count"], grave["note"]) == ([], 2, "1 aborted, 1 removed"))
        # each zone's `find` selects exactly the zone's cards
        def via(find):
            argv = ["find"]
            for k, v in find.items():
                argv += ["--" + k] + ([] if v is True else [v])
            return sorted(r["id"] for r in say(argv)[1]["records"])
        zs = say(["table"])[1]["zones"]
        expect("each zone's `find` is flags `flow find` takes, and selects exactly the zone's `count` cards, the shown ones among them",
               all(len(via(z["find"])) == z["count"] and {c["id"] for c in z["cards"]} <= set(via(z["find"])) for z in zs)
               and [z["find"] for z in zs] == [{"held": True, "owner": "mentor"}, {"held": True, "owner": "owner"}, {"held": True, "owner": "agent"},
                                               {"type": "goal", "state": "open"}, {"type": "direction", "state": "open"},
                                               {"deck": "mentor"}, {"deck": "owner"}, {"deck": "agent"}, {"deck": "common"}, {"pile": "discard"}, {"pile": "graveyard"}])
        txt = text_of(c9, ["table", "--top", "2"])
        expect("flow table in text: a heading for each zone with its note, and a line for each card shown",
               txt.count(" \u2014 ") >= 11 + sum(len(z["cards"]) for z in say(["table", "--top", "2"])[1]["zones"])
               and "mentor's hand \u2014 0 of 2; room for 2" in txt and "the graveyard \u2014 1 aborted, 1 removed" in txt
               and f"the goals \u2014 2 open\n  {g1} \u2014 Know every street tree's health by spring (goal, open)\n  {g2} \u2014" in txt
               and f"the directions \u2014 1 open\n  {d1} \u2014 Sample by street segment (direction, open)\nmentor's deck" in txt
               and f"{c_rank2} \u2014 An earlier ranked common task (task, ready, rank 3)" in txt and "cards, the top 2 shown" in txt)
        # a board zone with none: still printed, its note saying none is set; a goal reached leaves the open ones
        with tempfile.TemporaryDirectory() as t9e:
            r9e = Path(t9e)
            do_init(r9e, build_parser().parse_args(["init", "--log", "LOG.md"]))
            ce = Config(r9e)
            zbe = [z for z in dispatched(ce, ["table"], today=d0, as_json=True, quiet=True)[1]["zones"] if z["kind"] == "board"]
            txte = text_of(ce, ["table"])
            expect("a board zone with no record is still there: `none set`, no cards, no room, its `find` selecting nothing; the text prints its heading as a hand's",
                   [(z["title"], z["count"], z["note"], z["room"], z["cards"]) for z in zbe] == [("the goals", 0, "none set", None, []), ("the directions", 0, "none set", None, [])]
                   and "the goals \u2014 none set\nthe directions \u2014 none set\nowner's deck" in txte
                   and dispatched(ce, ["find", "--type", "goal", "--state", "open"], today=d0, as_json=True, quiet=True)[1]["records"] == [])
        say(["reach", g2, "--reason", "done"])
        expect("a goal reached leaves the goals' zone, which counts the open ones",
               [c["id"] for c in zone("the goals")["cards"]] == [g1] and zone("the goals")["note"] == "1 open")
        # the manifest: card, home, the routes and the navigation
        pm = pages_manifest(c9)
        routes9 = {r["path"]: r for r in pm["routes"]}
        card9 = pm["card"]
        expect("the manifest's card: the paths into a record, the faces, the standing, the place and the lines, the link, and the meters built from the bindings",
               card9["id"] == "id" and card9["title"] == "title" and card9["summary"] == "summary" and card9["tags"] == "tags" and card9["rank"] == "rank"
               and card9["label"] == "type" and card9["faces"] == {t: t for t in TYPES} and card9["standing"] == ["standing", "state"]
               and card9["place"] == "place" and card9["lines"] == "lines" and card9["link"] == "/flow/r/{id}"
               and card9["meters"] == [{"label": "value", "field": "value", "scale": ["low", "medium", "high"], "kinds": ["idea", "question", "task", "finding"], "frame": True},
                                       {"label": "effort", "field": "size", "scale": ["small", "medium", "large"], "kinds": ["question", "task"]}])
        (r9 / "flow.toml").write_text((r9 / "flow.toml").read_text(encoding="utf-8").replace('values = ["low", "medium", "high"]', 'values = ["a", "b", "c", "d"]')
                                      + "\n", encoding="utf-8")
        expect("the meters' scales follow the project's bindings: [card] values for the value, [question] sizes for the effort",
               pages_manifest(Config(r9))["card"]["meters"][0]["scale"] == ["a", "b", "c", "d"] and pages_manifest(Config(r9))["card"]["meters"][1]["scale"] == ["small", "medium", "large"])
        expect("the manifest's protocol is 1, its workspace Research, and it declares a face for each kind, the word, a sign and a colour of the dashboard's palette",
               pm["protocol"] == 1 and pm["workspace"] == "Research" and list(pm["faces"]) == list(TYPES)
               and all(set(f) == {"word", "sign", "colour"} and f["word"] == k.capitalize() for k, f in pm["faces"].items())
               and len({f["colour"] for f in pm["faces"].values()}) == 6 and len({f["sign"] for f in pm["faces"].values()}) == 6
               and {k: (f["sign"], f["colour"]) for k, f in pm["faces"].items()} == {"idea": ("bulb", "violet"), "question": ("query", "blue"), "task": ("check", "teal"),
                                                                                       "finding": ("gem", "brick"), "goal": ("flag", "ink"), "direction": ("compass", "bronze")}
               and all(card9["faces"][t] in pm["faces"] for t in TYPES))
        expect("the manifest's home is /flow, the table, and the index moves to /flow/index",
               pm["home"] == "/flow" and routes9["/flow"]["view"] == "table" and routes9["/flow"]["run"] == ["table"] and routes9["/flow"]["list"] == "/flow/list"
               and routes9["/flow/index"]["run"] == ["index", "--print"] and routes9["/flow/index"]["view"] == "markdown")
        lst9 = routes9["/flow/list"]
        choices = {p["name"]: p["choices"] for p in lst9["params"] if isinstance(p, dict)}
        expect("the list's params type, value, deck and pile are given as {name, choices}, the others stay words",
               list(choices) == ["type", "value", "deck", "pile"] and choices["type"] == list(TYPES) and choices["value"] == ["low", "medium", "high", "none"]
               and choices["deck"] == ["mentor", "owner", "agent", "common"] and choices["pile"] == ["discard", "graveyard"]
               and all(isinstance(p, str) for p in lst9["params"] if not isinstance(p, dict)) and "owner" in lst9["params"] and "held" in lst9["flags"])
        expect("the directions route lists the open directions as a find of them",
               routes9["/flow/directions"]["view"] == "list" and routes9["/flow/directions"]["run"] == ["find", "--type", "direction", "--state", "open"])
        expect("the navigation: Table, Ideas, Questions, Tasks, Findings, Goals, Directions, Index, Artifacts, Tags, Check",
               [n["label"] for n in pm["nav"]] == ["Table", "Ideas", "Questions", "Tasks", "Findings", "Goals", "Directions", "Index", "Artifacts", "Tags", "Check"]
               and pm["nav"][0]["path"] == "/flow" and pm["nav"][7]["path"] == "/flow/index")
        expect("a record's page asks for the links as refs, each {id, title, type}, the type the kind of the record the id names",
               all(set(x) == {"id", "title", "type"} for x in say(["show", q_serves])[1]["links"]["serves"])
               and all(x["type"] in TYPES for x in say(["show", q_serves])[1]["links"]["serves"])
               and refs({}, ["task-0009"]) == [{"id": "task-0009", "title": None, "type": None}])
    # `flow set --from FILE`: many sets in one run, each row validated and applied as a single `flow set` is
    with tempfile.TemporaryDirectory() as t8:
        r8 = Path(t8)
        do_init(r8, build_parser().parse_args(["init", "--log", "LOG.md"]))
        c8 = Config(r8)
        say8 = lambda argv, **kw: dispatched(c8, argv, today=today, as_json=True, quiet=True, **kw)
        tree8 = lambda: {x: x.read_text(encoding="utf-8") for x in sorted((r8 / "records").rglob("*.md"))}
        ids8 = [say8(["idea", f"Street trees, block {n}", "--summary", f"Shade on block {n}."])[1]["created"][0] for n in range(1, 7)]
        i1, i2, i3, i4, i5, i6 = ids8
        say8(["set", i6, "summary", "none"])
        rows = r8 / "rows.jsonl"

        def batch(lines, **kw):
            rows.write_text("".join(json.dumps(x) + "\n" if not isinstance(x, str) else x + "\n" for x in lines), encoding="utf-8")
            return say8(["set", "--from", str(rows)], **kw)

        def row(id_, field, value, **more):
            return {"id": id_, "field": field, "value": value, **more}

        # a single set of the same, for the rows to be read against
        say8(["set", i5, "title", "Shade by species", "--note", "shorter"])
        single_body = load_all(c8)[i5].body
        counts = {"load": 0, "index": 0}
        real_load, real_index = load_all, render_index

        def counting_load(*a, **kw):
            counts["load"] += 1
            return real_load(*a, **kw)

        def counting_index(*a, **kw):
            counts["index"] += 1
            return real_index(*a, **kw)

        over = "t" * 101
        first = [row(i1, "title", "Shade by species", **{"note": "shorter"}), row(i1, "summary", "Which species shade block 1."),
                 row(i2, "value", "high"), row(i2, "summary", "Shade on block 2, by species."),
                 row(i3, "title", over), row(i3, "value", "low"),
                 row(i4, "title", "Shade, block 4"), row(i4, "summary", "s" * 501),
                 row(i6, "title", "Block 6 shade", to_summary=True),
                 row(i5, "title", "Shade by species", note="shorter")]
        index_before = (r8 / "records" / "INDEX.md").read_text(encoding="utf-8") if (r8 / "records" / "INDEX.md").is_file() else ""
        globals()["load_all"], globals()["render_index"] = counting_load, counting_index
        try:
            rc, p = batch(first)
        finally:
            globals()["load_all"], globals()["render_index"] = real_load, real_index
        recs8 = load_all(c8)
        expect("planted: a file of several records is applied row by row and exits 1 where a row was refused; the closing counts and the records changed",
               rc == 1 and p["written"] == 7 and p["unchanged"] == 1 and len(p["refused"]) == 2 and sorted(p["changed"]) == sorted([i1, i2, i3, i4, i6])
               and recs8[i1]["title"] == "Shade by species" and recs8[i1]["summary"] == "Which species shade block 1."
               and recs8[i2]["value"] == "high" and recs8[i2]["summary"] == "Shade on block 2, by species." and recs8[i4]["title"] == "Shade, block 4")
        expect("planted: an over-limit title among good rows is refused with the row's number, id, field and the single set's words, and the good rows around it are written",
               [(x["row"], x["id"], x["field"]) for x in p["refused"] if x["row"] == 5] == [(5, i3, "title")]
               and "101 characters" in [x for x in p["refused"] if x["row"] == 5][0]["msg"] and recs8[i3]["title"] == "Street trees, block 3"
               and recs8[i3]["value"] == "low")
        expect("planted: a title and a summary of one record with the summary refused leave the record half written, and `half` names it, "
               "as it names the record whose title was refused beside a value written",
               p["half"] == [i3, i4] and [x["row"] for x in p["refused"] if x["id"] == i4] == [8] and recs8[i4]["summary"] == "Shade on block 4.")
        expect("a row is validated and applied as a single `flow set` is: the title's note in its code span and `to_summary` alike, a value that stands unchanged and noteless",
               recs8[i1].body.replace("block 1", "block 5") == single_body and recs8[i6]["summary"] == "Street trees, block 6" and "title set" not in recs8[i6].body
               and recs8[i5].body == single_body and recs8[i5]["title"] == "Shade by species")
        expect("the tree is read once, the index rendered and written once, at the end",
               counts == {"load": 1, "index": 1} and (r8 / "records" / "INDEX.md").read_text(encoding="utf-8") != index_before
               and (r8 / "records" / "INDEX.md").read_text(encoding="utf-8") == real_index(c8, recs8))
        before = tree8()
        rc, p = batch(first)
        expect("planted: a second run of the same file writes nothing: every row that stood is unchanged and noteless, the two refused are refused again, no record and no index written",
               rc == 1 and p["written"] == 0 and p["unchanged"] == 8 and [x["row"] for x in p["refused"]] == [5, 8] and p["changed"] == []
               and p["half"] == [] and p["index"] is None and tree8() == before)
        expect("rows of one record are applied in the file's order, each read against what the rows before it wrote",
               batch([row(i1, "title", "First"), row(i1, "title", "Second"), row(i1, "title", "First")])[1]["written"] == 3
               and load_all(c8)[i1]["title"] == "First" and load_all(c8)[i1].body.count("title set; it read:") == 4)
        # a line that is not JSON, a row missing a key, naming an unknown id, a field that is none, a key it does not know: each a refused row, none stops the run
        lines = ["this is not JSON", "[1, 2]", json.dumps({"id": i2}), json.dumps(row(i2, "title", None)), json.dumps({**row(i2, "value", "low"), "colour": "red"}),
                 json.dumps(row(i2, "value", "low", to_summary="yes")), json.dumps(row("idea-0099", "title", "None such")), json.dumps(row(i2, "colour", "red")),
                 json.dumps(row(i2, "value", "enormous")), json.dumps(row(i2, "title", "none")), "", json.dumps(row(i2, "value", "low"))]
        rc, p = batch(lines)
        expect("planted: a line that is not JSON, a row missing a key or of the wrong type, or naming an unknown id or field is a refused row like any other, and the run goes on to the row after",
               rc == 1 and p["written"] == 1 and [x["row"] for x in p["refused"]] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
               and "not valid JSON" in p["refused"][0]["msg"] and p["refused"][0]["id"] is None and "JSON object" in p["refused"][1]["msg"]
               and p["refused"][2]["msg"] == 'the row has no "field"' and p["refused"][2]["id"] == i2
               and p["refused"][6]["msg"] == "idea-0099 does not exist" and p["refused"][6]["id"] == "idea-0099"
               and "set takes one of" in p["refused"][7]["msg"] and "value takes one of" in p["refused"][8]["msg"] and "a title is never empty" in p["refused"][9]["msg"]
               and load_all(c8)[i2]["value"] == "low")
        # standard input: `-`
        had_stdin = sys.stdin
        sys.stdin = io.StringIO(json.dumps(row(i2, "value", "medium")) + "\n")
        try:
            rc, p = say8(["set", "--from", "-"])
        finally:
            sys.stdin = had_stdin
        expect("`--from -` reads the rows from the standard input", rc == 0 and p["written"] == 1 and load_all(c8)[i2]["value"] == "medium")
        rc, p = say8(["set", "--from", str(r8 / "nowhere.jsonl")])
        expect("a rows file that is not there is refused whole", rc == 1 and "not found" in p["problems"][0]["msg"])
        for argv in (["set", i1, "title", "x", "--from", str(rows)], ["set", "--from", str(rows), "--note", "x"], ["set", i1], ["set"]):
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    dispatched(c8, argv, today=today, as_json=True, quiet=True)
                usage = False
            except SystemExit as e:
                usage = e.code == 2
            expect(f"`flow set` takes ID FIELD VALUE or --from FILE, not both and not neither ({' '.join(argv[:3])})", usage)
        i7 = say8(["idea", "Block seven", "--summary", "Shade on block 7."])[1]["created"][0]
        say8(["set", i7, "summary", "none"])
        rc, p = batch([row(i7, "title", "Block seven", to_summary=True)])
        expect("a title that stands, its row asking for the summary too, writes the summary where the record has none",
               rc == 0 and p["written"] == 1 and load_all(c8)[i7]["summary"] == "Block seven" and "title set" not in load_all(c8)[i7].body)
        before, calls, real_whole, real_replace = tree8(), [], write_whole, os.replace

        def failing_whole(path, text):
            calls.append(path)
            if len(calls) == 2:
                raise OSError("no space left")
            return real_whole(path, text)

        def failing_replace(src, dst):
            raise OSError("no rename")

        globals()["write_whole"] = failing_whole
        try:
            batch([row(i1, "value", "low"), row(i2, "value", "low")])
            broke = False
        except OSError:
            broke = True
        finally:
            globals()["write_whole"] = real_whole
        expect("planted: a write that fails halfway through the batch leaves every record as it was", broke and tree8() == before and not list((r8 / "records").rglob("*.tmp")))
        os.replace = failing_replace
        try:
            write_whole(r8 / "records" / "ideas" / "probe.md", "x")
            broke = False
        except OSError:
            broke = True
        finally:
            os.replace = real_replace
        expect("planted: a whole-file write that fails leaves no temporary file behind", broke and not list((r8 / "records").rglob("*.tmp")) and tree8() == before)
        if shutil.which("markdownlint"):
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            before = tree8()
            rc, p = batch([row(i1, "value", "high"), row(i2, "title", "Block 2 shade", note="see <b>this</b>"), row(i2, "value", "none"), row(i3, "value", "high")])
            now = tree8()
            changed_files = [x.name for x in now if now[x] != before[x]]
            expect("planted: a record whose lint fails is put back whole with all its rows refused with the lint's line, the other records written",
                   rc == 1 and p["written"] == 2 and [(x["row"], x["id"], x["field"]) for x in p["refused"]] == [(2, i2, "title"), (3, i2, "value")]
                   and all("MD033" in x["msg"] and f"{i2}-" in x["msg"] for x in p["refused"]) and p["half"] == []
                   and sorted(n for n in changed_files if n.startswith("idea-")) == sorted(x.name for x in now if x.name.startswith((i1, i3)))
                   and sorted(p["changed"]) == sorted([i1, i3])
                   and load_all(c8)[i2]["value"] == "medium" and load_all(c8)[i2]["title"] == "Street trees, block 2" and load_all(c8)[i1]["value"] == "high"
                   and not list((r8 / "records").rglob("*.tmp")))
            expect("a put-back record stays out of the index",
                   (r8 / "records" / "INDEX.md").read_text(encoding="utf-8") == real_index(c8, load_all(c8)) and "see <b>" not in tree8()[load_all(c8)[i2].path])
            _MDLINT_STANDIN[0] = True
        elif os.environ.get("CI"):
            expect("markdownlint is on PATH in CI, where the batch's lint is tested", False)
        else:
            print("  --  the batch's lint not tested: no markdownlint on PATH")
    # `flow evidence --replace-from`, `--move` and `--move-from`, and what the bulk forms ask and lint once
    with tempfile.TemporaryDirectory() as t10:
        r10 = Path(t10)
        do_init(r10, build_parser().parse_args(["init"]))
        (r10 / "resolver.py").write_text(SELFTEST_RESOLVER)
        declared = [("Lib.A.One", "one"), ("Lib.A.Sub.Two", "two"), ("Lib.AB", "ab"), ("Lib.C.One", "one"), ("Lib.D.Two", "two")] \
            + [(f"Lib.{d}.M", "p") for d in ("P", "Q", "H1", "H2", "H3", "R", "S", "T")]
        (r10 / "decls.txt").write_text("module Lib.A 1\nmodule Lib.C 1\n" + "".join(f"{m} {n}\n" for m, n in declared))
        (r10 / "lib.py").write_text("import json\nopen('lib.log', 'a').write('keys\\n')\n"
                                    "print(json.dumps({'cite_prefix': 'lib:', 'cards': {k: {} for k in ('k1', 'k2', 'k3', 'k4')}}))\n")
        for n in ("a", "b", "c", "d", "x/e", "y/e"):
            (r10 / n).parent.mkdir(exist_ok=True)
            (r10 / f"{n}.csv").write_text(f"{n}\n", encoding="utf-8")
        c10 = Config(r10)
        c10.resolvers["formal"] = ([sys.executable, "resolver.py"], "flow.toml's [evidence.resolvers]")
        c10.library_cmd = [sys.executable, "lib.py"]
        say10 = lambda argv: dispatched(c10, argv, today=today, as_json=True, quiet=True)
        formal = lambda m: f"formal:Lib/{m}"
        csv = lambda n: f"reference:{n}.csv"
        mk10 = lambda *items: say10(["finding", f"Held {items[0][-12:]}", "--summary", "S.", "--evidence", *items])[1]["created"][0]
        held = lambda i: load_all(c10)[i]["evidence"]
        noted = lambda i: [ln.partition(" — ")[2] for ln in load_all(c10)[i].body.splitlines() if " — evidence " in ln]
        tree10 = lambda: {x: x.read_text(encoding="utf-8") for x in sorted((r10 / "records").rglob("*.md"))}
        rows10 = r10 / "rows.jsonl"

        def asked10(argv, stdin=None):
            """The command's answer, the targets of each resolver run it made, and the library runs it made."""
            for name in ("resolver.log", "lib.log"):
                (r10 / name).unlink(missing_ok=True)
            had = sys.stdin
            sys.stdin = io.StringIO(stdin) if stdin is not None else had
            try:
                rc, p = say10(argv)
            finally:
                sys.stdin = had
            runs = [json.loads(ln) for ln in (r10 / "resolver.log").read_text().splitlines()] if (r10 / "resolver.log").is_file() else []
            keys = (r10 / "lib.log").read_text().count("keys") if (r10 / "lib.log").is_file() else 0
            return rc, p, runs, keys

        jsonl = lambda lines: "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines)

        def rowed(flag, lines):
            rows10.write_text(jsonl(lines), encoding="utf-8")
            return asked10(["evidence", flag, str(rows10)])

        def usage10(argv):
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    say10(argv)
                return False
            except SystemExit as e:
                return e.code == 2

        swap = lambda i, old, new: {"id": i, "old": old, "new": new}
        g1, g2, g3 = mk10(csv("a"), csv("b")), mk10(csv("a")), mk10(csv("a"))
        gone = mk10(csv("a"))
        say10(["remove", gone, "--reason", "planted"])
        task10 = say10(["task", "A chore", "--summary", "S."])[1]["created"][0]
        rc, p, runs, keys = rowed("--replace-from", [swap(g1, csv("a"), csv("c")), "", swap(g2, csv("a"), csv("b")), swap(g1, csv("c"), csv("d"))])
        say10(["evidence", g3, "--replace", csv("a"), csv("b")])
        expect("evidence --replace-from swaps each row's item over the items the earlier rows left, rebuilding the index once",
               rc == 0 and p["written"] == 3 and p["replaced"] == 3 and p["refused"] == [] and sorted(p["changed"]) == sorted([g1, g2])
               and held(g1) == [csv("d"), csv("b")] and held(g2) == [csv("b")]
               and (r10 / "records" / "INDEX.md").read_text(encoding="utf-8") == render_index(c10, load_all(c10)))
        expect("one dated note a finding a run names its swaps, and one swap reads as --replace's note does",
               noted(g1) == [f"evidence `{csv('a')}` replaced by `{csv('c')}`; `{csv('c')}` replaced by `{csv('d')}`"]
               and noted(g2) == noted(g3) == [f"evidence `{csv('a')}` replaced by `{csv('b')}`"] and f"{today} — evidence" in load_all(c10)[g1].body)
        before10 = tree10()
        rc, p, runs, keys = rowed("--replace-from", [
            "not json", "[1]", {"id": g1, "old": csv("b")}, {**swap(g1, csv("b"), csv("a")), "x": 1}, {"id": g1, "old": csv("b"), "new": 3},
            swap("finding-9999", csv("a"), csv("b")), swap(task10, csv("a"), csv("b")), swap(gone, csv("a"), csv("b")),
            swap(g1, csv("c"), csv("a")), swap(g1, csv("d"), csv("c")), swap(g1, csv("d"), csv("a")), swap(g1, csv("b"), "reference:nowhere.csv"),
            swap(g1, csv("b"), csv("c")), swap(g2, csv("b"), csv("b"))])
        bad10 = {x["row"]: x["msg"] for x in p["refused"]}
        expect("planted: every bad row of --replace-from is reported with its number, id and reason, and one writes nothing",
               rc == 1 and p["written"] == p["replaced"] == 0 and p["changed"] == [] and sorted(bad10) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14]
               and "not valid JSON" in bad10[1] and "JSON object" in bad10[2] and 'no "new"' in bad10[3] and "no key" in bad10[4]
               and '"new" is a string' in bad10[5] and "does not exist" in bad10[6] and "not a finding" in bad10[7] and "removed" in bad10[8]
               and "not among" in bad10[9] and "not among" in bad10[11] and "not in the tree" in bad10[12] and "there already" in bad10[13]
               and "there already" in bad10[14] and [x["id"] for x in p["refused"][:4]] == [None, None, g1, g1] and tree10() == before10)
        rows10.write_text(jsonl([swap(g2, csv("b"), csv("b"))]), encoding="utf-8")
        txt = text_of(c10, ["evidence", "--replace-from", str(rows10)])
        expect("a refused --replace-from says so in a line, then one line a bad row", "0 row(s) written, 1 refused, nothing written" in txt
               and f"  row 1, {g2}: evidence {csv('b')} is there already" in txt)
        rc, p, runs, keys = asked10(["evidence", "--replace-from", "-"], jsonl([swap(g2, csv("b"), csv("a"))]))
        expect("`--replace-from -` reads the rows from the standard input", rc == 0 and p["replaced"] == 1 and held(g2) == [csv("a")])
        index10 = r10 / "records" / "INDEX.md"
        index10.write_text("stale\n", encoding="utf-8")
        before10 = tree10()
        rc, p, runs, keys = rowed("--replace-from", ["", " "])
        expect("a --replace-from file with no row writes nothing, the index neither, and is no refusal",
               rc == 0 and p["written"] == 0 and p["changed"] == [] and p["refused"] == [] and tree10() == before10)
        rc, p, runs, keys = rowed("--from", ["", " "])
        expect("a --from file with no row rebuilds a stale index, as it did", rc == 0 and p["written"] == 0 and p["index"] == "records/INDEX.md"
               and index10.read_text(encoding="utf-8") == render_index(c10, load_all(c10)))

        # one resolver run, one `keys` run
        m1, m2 = mk10(csv("a")), mk10(csv("b"))
        rc, p, runs, keys = rowed("--from", [{"id": m1, "evidence": [formal("R/M.lean#p"), "peer-reviewed:k1"]},
                                             {"id": m2, "evidence": [formal("S/M.lean#p"), "peer-reviewed:k2"]}])
        expect("evidence --from asks the formal resolver once and the library's keys once for all its rows' items",
               rc == 0 and runs == [["Lib/R/M.lean#p", "Lib/S/M.lean#p"]] and keys == 1)
        rc, p, runs, keys = rowed("--replace-from", [swap(m1, formal("R/M.lean#p"), formal("T/M.lean#p")), swap(m2, formal("S/M.lean#p"), formal("R/M.lean#p")),
                                                     swap(m1, "peer-reviewed:k1", "peer-reviewed:k3"), swap(m2, "peer-reviewed:k2", "peer-reviewed:k4")])
        expect("evidence --replace-from asks the same once", rc == 0 and runs == [["Lib/T/M.lean#p", "Lib/R/M.lean#p"]] and keys == 1)

        # the moves
        f1 = mk10(formal("A/One.lean#one"), formal("A/Sub/Two.lean#two"), csv("a"))
        f2 = mk10(formal("A.lean"), formal("AB.lean#ab"))
        f3 = mk10(formal("P/M.lean#p"), formal("Q/M.lean#p"))
        f4 = mk10(formal("A/One.lean#one"))
        say10(["remove", f4, "--reason", "planted"])
        f5 = mk10("reference:x/e.csv", "reference:y/e.csv")
        mv = lambda *pairs: ["evidence"] + [x for old, new in pairs for x in ("--move", old, new)]
        before10 = tree10()
        planted = ((("Lib/A", formal("C")), "OLD is not form:path"), ((formal("A"), "formal:/"), "NEW is not form:path"),
                   ((formal("A"), "reference:Lib/C"), "of two forms"), ((formal("A#x"), formal("C")), "OLD holds `#`"),
                   ((formal("A"), formal("C#y")), "NEW holds `#`"), ((formal("A"), formal("A/")), "one path"),
                   ((formal("P"), formal("R")), None), ((formal("P/"), formal("S")), "given twice"))
        rc, p = say10(mv(*(pair for pair, _ in planted)))
        expect("planted: each bad pair of --move is refused with its words, a trailing `/` dropped first, and nothing is written",
               rc == 1 and p["replaced"] == 0 and len(p["refused"]) == 7 and tree10() == before10
               and all(why in x["msg"] and (x["old"], x["new"]) == pair and set(x) == {"old", "new", "msg"}
                       for x, (pair, why) in zip(p["refused"], [(pr, w) for pr, w in planted if w])))
        rc, p, runs, keys = rowed("--move-from", ["not json", "", {"old": formal("A")}, {"old": formal("A"), "new": formal("C"), "id": f1},
                                                  {"old": formal("A"), "new": 1}, {"old": formal("A"), "new": "reference:C"}, "oops"])
        bad10 = {x["row"]: x for x in p["refused"]}
        expect("planted: a bad row of --move-from is refused with its row number, in the file's order",
               rc == 1 and [x["row"] for x in p["refused"]] == [1, 3, 4, 5, 6, 7] and "not valid JSON" in bad10[1]["msg"] and bad10[1]["old"] is None
               and 'no "new"' in bad10[3]["msg"] and bad10[3]["old"] == formal("A") and "no key" in bad10[4]["msg"]
               and '"new" is a string' in bad10[5]["msg"] and "two forms" in bad10[6]["msg"] and tree10() == before10)
        rc, p = say10(mv((formal("A"), formal("Nowhere"))))
        expect("planted: a new item that does not resolve is refused with the finding's id and the two items, and nothing is written",
               rc == 1 and p["replaced"] == 0 and [(x["id"], x["old"], x["new"]) for x in p["refused"]]
               == [(f1, formal("A/One.lean#one"), formal("Nowhere/One.lean#one")), (f1, formal("A/Sub/Two.lean#two"), formal("Nowhere/Sub/Two.lean#two"))]
               and all("not in the manifest" in x["msg"] and "row" not in x for x in p["refused"]) and tree10() == before10)
        rc, p = say10(mv(("reference:x", "reference:y")))
        expect("planted: a finding that would hold an item twice is refused",
               rc == 1 and [(x["id"], x["new"]) for x in p["refused"]] == [(f5, "reference:y/e.csv")] and "twice" in p["refused"][0]["msg"] and tree10() == before10)
        rc, p = say10(mv((formal("Zed"), formal("Yed")), (formal("A/On"), formal("C"))))
        expect("planted: a run in which no pair matches an item is refused",
               rc == 1 and p["replaced"] == 0 and len(p["refused"]) == 2 == len(p["unmatched"]) and "no item of a standing finding" in p["refused"][0]["msg"]
               and tree10() == before10)
        txt = text_of(c10, mv((formal("Zed"), formal("Yed"))))
        expect("its text names each such pair once", "0 item(s) swapped, 1 refused, nothing written" in txt and txt.count(formal("Zed")) == 1)
        rc, p, runs, keys = rowed("--move-from", [""])
        expect("planted: a --move-from file with no row is refused", rc == 1 and "no row" in p["problems"][0]["msg"] and p["replaced"] == 0)
        rc, p, runs, keys = asked10(mv((formal("A/"), formal("C/")), (formal("A/Sub"), formal("D")), (formal("Zed"), formal("Yed"))))
        expect("--move swaps the items under OLD by whole components, so Lib/A moves neither Lib/AB.lean nor Lib/A.lean, the longest OLD winning; "
               "a removed finding is left, a pair that matches nothing listed, and the resolver asked once",
               rc == 0 and p["replaced"] == 2 and p["changed"] == [f1] and p["refused"] == [] and p["unchecked"] == 0
               and p["unmatched"] == [{"old": formal("Zed"), "new": formal("Yed")}]
               and held(f1) == [formal("C/One.lean#one"), formal("D/Two.lean#two"), csv("a")] and held(f2) == [formal("A.lean"), formal("AB.lean#ab")]
               and held(f4) == [formal("A/One.lean#one")] and runs == [["Lib/C/One.lean#one", "Lib/D/Two.lean#two"]])
        expect("a move writes one note a finding, naming its swaps",
               noted(f1) == [f"evidence `{formal('A/One.lean#one')}` replaced by `{formal('C/One.lean#one')}`; "
                             f"`{formal('A/Sub/Two.lean#two')}` replaced by `{formal('D/Two.lean#two')}`"])
        rows10.write_text(jsonl([{"old": formal("A.lean"), "new": formal("C.lean")}, {"old": formal("Zed"), "new": formal("Yed")}]), encoding="utf-8")
        txt = text_of(c10, ["evidence", "--move-from", str(rows10)]).splitlines()
        expect("--move-from moves a root file by a pair of its own, and its text is a summary and the pairs that matched nothing, no line a finding",
               held(f2) == [formal("C.lean"), formal("AB.lean#ab")]
               and txt == [f"flow evidence --move-from {rows10}: 1 item(s) swapped in 1 finding(s)", f"  matched nothing: {formal('Zed')} → {formal('Yed')}"])
        rc, p, runs, keys = asked10(["evidence", "--move-from", "-"], jsonl([{"old": formal("P"), "new": formal("Q")}, {"old": formal("Q"), "new": formal("P")}]))
        expect("two paths are swapped by one run, read from the standard input",
               rc == 0 and p["replaced"] == 2 and held(f3) == [formal("Q/M.lean#p"), formal("P/M.lean#p")] and len(runs) == 1)
        h1, h2 = mk10(formal("H1/M.lean#p")), mk10(formal("H2/M.lean#p"))
        rc, p = say10(mv((formal("H1"), formal("H2")), (formal("H2"), formal("H3"))))
        expect("the pairs apply at once and never chain", rc == 0 and held(h1) == [formal("H2/M.lean#p")] and held(h2) == [formal("H3/M.lean#p")])
        rc, p = say10(["check"])
        expect("flow check passes after the swaps", rc == 0 and p["problems"] == [])
        (r10 / "resolver.mode").write_text("exit1")
        txt = text_of(c10, mv((formal("H2"), formal("R")), (formal("H3"), formal("S"))))
        (r10 / "resolver.mode").unlink()
        expect("a move whose resolver does not answer is written, the unchecked items counted with the first reason",
               held(h1) == [formal("R/M.lean#p")] and "2 item(s) swapped in 2 finding(s)" in txt
               and "  2 new item(s) unchecked, the first: the resolver for formal did not answer: exit 1" in txt)

        for flag in (["--replace-from", str(rows10)], ["--retire-from", str(rows10)], ["--move", formal("A"), formal("C")], ["--move-from", str(rows10)]):
            others = [x for x in (["--replace-from", "r"], ["--retire-from", "r"], ["--move", "a", "b"], ["--move-from", "r"]) if x[0] != flag[0]] \
                + [["--from", "r"], ["--replace", "a", "b"], ["--retire", "a"], ["--reason", "x"]]
            expect(f"planted: {flag[0]} beside a finding, an item or another of evidence's flags is a usage error",
                   usage10(["evidence", f1, *flag]) and usage10(["evidence", f1, csv("a"), *flag]) and all(usage10(["evidence", *flag, *o]) for o in others))

        # the whole run undone: a write that fails, and a lint that does
        before10, calls, real_whole = tree10(), [], write_whole

        def failing10(path, text):
            calls.append(path)
            if len(calls) == 2:
                raise OSError("no space left")
            return real_whole(path, text)

        globals()["write_whole"] = failing10
        try:
            say10(mv((formal("R"), formal("H1")), (formal("S"), formal("H2"))))
            broke = False
        except OSError:
            broke = True
        finally:
            globals()["write_whole"] = real_whole
        expect("planted: a write that fails halfway through a move leaves every record as it was", broke and tree10() == before10)
        (r10 / "w").mkdir()
        (r10 / "v").mkdir()
        for n in ("1", "2", "3"):
            (r10 / "w" / f"{n}.csv").write_text(f"{n}\n", encoding="utf-8")
            (r10 / "v" / f"{n}.csv").write_text(f"{n}\n", encoding="utf-8")
        w = [mk10(f"reference:w/{n}.csv") for n in ("1", "2", "3")]
        w_move = mv(("reference:w", "reference:v"))

        def broken10(argv, refuses):
            """The command run with `write_whole` raising where `refuses(path, the paths written so far)`: whether it raised."""
            seen = []

            def write(path, text):
                seen.append(path)
                if refuses(path, seen):
                    raise OSError("read-only")
                return real_whole(path, text)

            globals()["write_whole"] = write
            try:
                say10(argv)
                return False
            except OSError:
                return True
            finally:
                globals()["write_whole"] = real_whole

        before10 = tree10()
        broke = broken10(w_move, lambda path, seen: w[1] + "-" in path.name and (seen.count(path) > 1 or any(w[2] + "-" in x.name for x in seen))
                         or w[2] + "-" in path.name)
        left = [x.name for x, text in tree10().items() if before10[x] != text]
        expect("planted: a record that cannot be put back stops no other from being restored",
               broke and len(left) == 1 and left[0].startswith(w[1] + "-"))
        for x, text in before10.items():
            real_whole(x, text)
        rows10.write_text(jsonl([swap(w[0], "reference:w/1.csv", csv("a")), swap(w[1], "reference:w/2.csv", formal("R/M.lean#p"))]), encoding="utf-8")
        broke = broken10(["evidence", "--replace-from", str(rows10)], lambda path, seen: path == c10.index)
        expect("planted: an index that cannot be written undoes the whole run", broke and tree10() == before10)

        # --retire-from, modelled on --replace-from and checked as the single --retire is
        retire = lambda i, old, why="the file is gone": {"id": i, "old": old, "reason": why}
        (r10 / "cc.md").write_text("Opened the files.\n", encoding="utf-8")
        rt1, rt2, rt3, rt4 = mk10(csv("a"), csv("b"), csv("c")), mk10(csv("a"), csv("b")), mk10(csv("c")), mk10(csv("a"), csv("b"))
        say10(["crosscheck", rt1, "--by", "a reader", "--body", str(r10 / "cc.md")])
        say10(["evidence", rt4, "--retire", csv("a"), "--reason", "the file is gone"])
        rc, p, runs, keys = rowed("--retire-from", [retire(rt1, csv("a")), "", retire(rt2, csv("a")), retire(rt1, csv("b"), "moved elsewhere")])
        expect("evidence --retire-from retires each row's item over the items the earlier rows left, rebuilding the index once",
               rc == 0 and p["written"] == 3 and p["retired"] == 3 and p["refused"] == [] and sorted(p["changed"]) == sorted([rt1, rt2])
               and held(rt1) == [csv("c")] and held(rt2) == [csv("b")] and held(rt3) == [csv("c")]
               and (r10 / "records" / "INDEX.md").read_text(encoding="utf-8") == render_index(c10, load_all(c10)))
        expect("one dated note a finding a run names its retired items with their reasons, and one retire reads as --retire's note does",
               noted(rt2) == noted(rt4) == [f"evidence `{csv('a')}` retired: the file is gone"]
               and noted(rt1)[0].startswith(f"evidence `{csv('a')}` retired: the file is gone; `{csv('b')}` retired: moved elsewhere"))
        expect("a retire clears the crosscheck as the single one does, printed under --json and said in the note",
               p["crosschecks_cleared"] == [{"id": rt1, "date": today}] and "crosscheck" not in load_all(c10)[rt1].fm and "Crosscheck of" in load_all(c10)[rt1].body
               and p["exceptions_removed"] == [])
        rb = mk10(csv("a"), csv("b"))
        before10 = tree10()
        rc, p, runs, keys = rowed("--retire-from", [
            "not json", "[1]", {"id": rb, "old": csv("a")}, {**retire(rb, csv("a")), "x": 1}, {"id": rb, "old": csv("a"), "reason": 3},
            retire("finding-9999", csv("a")), retire(task10, csv("a")), retire(gone, csv("a")), retire(rb, csv("z")), retire(rb, csv("a"), "  "),
            retire(rb, csv("a")), retire(rb, csv("a")), retire(rb, csv("b"))])
        bad10 = {x["row"]: x["msg"] for x in p["refused"]}
        expect("planted: every bad row of --retire-from is reported with its number, id and reason, and one writes nothing",
               rc == 1 and p["written"] == p["retired"] == 0 and p["changed"] == [] and sorted(bad10) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13]
               and "not valid JSON" in bad10[1] and "JSON object" in bad10[2] and 'no "reason"' in bad10[3] and "no key" in bad10[4]
               and '"reason" is a string' in bad10[5] and "does not exist" in bad10[6] and "not a finding" in bad10[7] and "removed" in bad10[8]
               and "not among" in bad10[9] and "needs a reason" in bad10[10] and "not among" in bad10[12] and "last item" in bad10[13]
               and [x["id"] for x in p["refused"][:4]] == [None, None, rb, rb] and tree10() == before10)
        rc, p, runs, keys = rowed("--retire-from", [retire(rt3, csv("c"))])
        expect("planted: a row that would leave a finding no evidence is refused, as the single retire is, and nothing is written",
               rc == 1 and "last item" in p["refused"][0]["msg"] and tree10() == before10
               and say10(["evidence", rt3, "--retire", csv("c"), "--reason", "gone"])[0] == 1)
        rg1, rg2 = mk10(csv("a"), csv("b")), mk10(csv("a"), csv("b"))
        before10 = tree10()
        rc, p, runs, keys = rowed("--retire-from", [retire(rg1, csv("a")), retire(rg2, csv("a")), retire(rg1, csv("a"), "twice")])
        expect("planted: a bad row after two good ones holds every file's bytes, the good rows included",
               rc == 1 and [x["row"] for x in p["refused"]] == [3] and p["written"] == 0 and tree10() == before10)
        rows10.write_text(jsonl([retire(rb, csv("z"))]), encoding="utf-8")
        txt = text_of(c10, ["evidence", "--retire-from", str(rows10)])
        expect("a refused --retire-from says so in a line, then one line a bad row", "0 row(s) written, 1 refused, nothing written" in txt
               and f"  row 1, {rb}: evidence {csv('z')} is not among" in txt)
        rc, p, runs, keys = asked10(["evidence", "--retire-from", "-"], jsonl([retire(rb, csv("a"))]))
        expect("`--retire-from -` reads the rows from the standard input", rc == 0 and p["retired"] == 1 and held(rb) == [csv("b")])
        before10 = tree10()
        rc, p, runs, keys = rowed("--retire-from", ["", " "])
        expect("a --retire-from file with no row writes nothing, the index neither, and is no refusal",
               rc == 0 and p["written"] == 0 and p["changed"] == [] and p["refused"] == [] and tree10() == before10)
        rt7, rt8 = mk10(csv("a"), csv("b")), mk10(csv("a"), csv("b"))
        rows10.write_text(jsonl([retire(rt7, csv("a")), retire(rt8, csv("a"))]), encoding="utf-8")
        before10 = tree10()
        broke = broken10(["evidence", "--retire-from", str(rows10)], lambda path, seen: len(seen) == 2 and path != c10.index)
        expect("planted: a write that fails halfway through a retire leaves every record as it was", broke and tree10() == before10)
        rt5, rt6 = mk10(formal("Q/M.lean#p"), csv("a")), mk10(formal("Q/M.lean#p"), csv("a"))
        rows10.write_text(jsonl([retire(rt5, formal("Q/M.lean#p")), retire(rt6, formal("Q/M.lean#p"))]), encoding="utf-8")
        before10 = tree10()
        broke = broken10(["evidence", "--retire-from", str(rows10)], lambda path, seen: path == c10.index)
        expect("planted: an index that cannot be written undoes the whole retire", broke and tree10() == before10)
        (r10 / "fakelint.py").write_text(
            "import sys\n"
            "mode, files = open('lint.mode').read(), sys.argv[1:]\n"
            "if mode == 'crash' and len(files) > 1:\n"
            "    sys.exit('the linter failed')\n"
            "bad = [f for f in files if ' replaced by ' in open(f, encoding='utf-8').read() or ' retired: ' in open(f, encoding='utf-8').read()]\n"
            "for f in bad:\n"
            "    print(f + '\\n  line 1: MD013')\n"
            "sys.exit(1 if bad else 0)\n", encoding="utf-8")
        real_cmd = mdlint_cmd
        globals()["mdlint_cmd"] = lambda cfg: [sys.executable, str(r10 / "fakelint.py")]
        rl = [mk10(csv("a"), csv("b")) for _ in range(3)]
        rl_rows = jsonl([retire(i, csv("a")) for i in rl])
        before10 = tree10()
        _MDLINT_STANDIN[0] = False  # a linter of the case's own runs, not the stand-in
        try:
            for mode, what in (("grouped", "names a file on a line of its own"), ("crash", "fails over many files and not over one")):
                (r10 / "lint.mode").write_text(mode)
                rc, p = say10(w_move)
                expect(f"planted: a bulk run under a linter that {what} is refused as a single write is, the files linted a run each",
                       rc == 1 and p["replaced"] == 0 and "MD013" in p["problems"][0]["msg"] and all(f"{i}-" in p["problems"][0]["msg"] for i in w)
                       and tree10() == before10)
                rows10.write_text(rl_rows, encoding="utf-8")
                rc, p = say10(["evidence", "--retire-from", str(rows10)])
                expect(f"planted: a bulk retire under a linter that {what} is refused as a single write is, and the whole run undone",
                       rc == 1 and p["retired"] == 0 and "MD013" in p["problems"][0]["msg"] and tree10() == before10)
        finally:
            globals()["mdlint_cmd"] = real_cmd
            _MDLINT_STANDIN[0] = True
        if shutil.which("markdownlint"):
            many10 = [mk10(csv("a"), csv("b"), csv("c"), csv("d")) for _ in range(100)]
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            runs10, real_one, real_many = [], mdlint, mdlint_many
            globals()["mdlint"] = lambda *a: (runs10.append("one"), real_one(*a))[1]
            globals()["mdlint_many"] = lambda *a, **k: (runs10.append(len(a[1])), real_many(*a, **k))[1]
            try:
                rc, p = say10(mv((formal("R"), formal("H1")), (formal("S"), formal("H2"))))
            finally:
                globals()["mdlint"], globals()["mdlint_many"] = real_one, real_many
            expect("a bulk run runs markdownlint once over all its files before and once after, never a run a file",
                   rc == 0 and len(p["changed"]) == 3 and runs10 == [3, 3])
            rows10.write_text(jsonl([retire(i, csv(n)) for i in many10 for n in "abc"]), encoding="utf-8")
            runs10.clear()
            globals()["mdlint"] = lambda *a: (runs10.append("one"), real_one(*a))[1]
            globals()["mdlint_many"] = lambda *a, **k: (runs10.append(len(a[1])), real_many(*a, **k))[1]
            try:
                rc, p = say10(["evidence", "--retire-from", str(rows10)])
            finally:
                globals()["mdlint"], globals()["mdlint_many"] = real_one, real_many
            expect("a retire of 300 items of 100 findings starts markdownlint twice, once over the 100 before and once after",
                   rc == 0 and p["retired"] == 300 and len(p["changed"]) == 100 and runs10 == [100, 100] and all(held(i) == [csv("d")] for i in many10))
            (r10 / "short.json").write_text('{"default": false, "MD013": {"line_length": 60, "strict": true}}', encoding="utf-8")
            c10.mdlint_config, before10 = "short.json", tree10()
            rc, p = say10(mv((formal("H1"), formal("R")), (formal("H2"), formal("S"))))
            c10.mdlint_config = None
            expect("planted: a move the lint fails is undone whole, the refusal naming the files",
                   rc == 1 and p["replaced"] == 0 and p["changed"] == [] and "MD013" in p["problems"][0]["msg"]
                   and all(f"{i}-" in p["problems"][0]["msg"] for i in (h1, h2)) and tree10() == before10)
            _MDLINT_STANDIN[0] = True
        elif os.environ.get("CI"):
            expect("markdownlint is on PATH in CI, where a bulk run's lint is tested", False)
        else:
            print("  --  a bulk run's lint not tested: no markdownlint on PATH")

    # the bounded views, several ids in one call, `flow evidence --from`, the parameters line, the notice at a finding's mint
    with tempfile.TemporaryDirectory() as t9, tempfile.TemporaryDirectory() as tmp9:
        r9 = Path(t9)
        do_init(r9, build_parser().parse_args(["init", "--log", "LOG.md"]))
        c9 = Config(r9)
        say9 = lambda argv, **kw: dispatched(c9, argv, today=today, as_json=True, quiet=True, **kw)
        mk9 = lambda argv: say9(argv)[1]["created"][0]
        for n in "abcd":
            (r9 / f"{n}.csv").write_text(f"{n}\n", encoding="utf-8")
        ref = lambda *items: [x for i in items for x in ("--evidence", f"reference:{i}.csv")]
        # a chain of findings, each referencing the one before it, the first the question's
        q9 = mk9(["question", "Is the chain long", "--summary", "A question."])
        chain = [mk9(["finding", "link 1", "--summary", "S.", *ref("a"), "--ref", q9])]
        for n in range(2, 6):
            chain.append(mk9(["finding", f"link {n}", "--summary", "S.", *ref("a"), "--ref", chain[-1]]))
        text9 = lambda argv: text_of(c9, argv).splitlines()
        edge_lines = lambda argv: [l for l in text9(argv) if "-->" in l]
        hub = chain[2]
        near = text9(["graph", "--from", hub])
        expect("graph --from ID is the records within two links, either direction, the edges among them, and says how many it left out",
               len([l for l in near if "-->" in l]) == 4 and near[-1] == f"1 more record(s) beyond depth 2: --depth 0 for all"
               and not any(q9 in l for l in near))
        expect("--depth N is N links, and --depth 0 the whole connected part with no line about a bound",
               len(edge_lines(["graph", "--from", hub, "--depth", "1"])) == 2
               and text9(["graph", "--from", hub, "--depth", "1"])[-1] == "3 more record(s) beyond depth 1: --depth 0 for all"
               and len(edge_lines(["graph", "--from", hub, "--depth", "0"])) == 5 and "beyond" not in "\n".join(text9(["graph", "--from", hub, "--depth", "0"]))
               and text9(["graph", "--from", hub, "--depth", "5"]) == text9(["graph", "--from", hub, "--depth", "0"]))
        expect("graph without --from is the whole graph as before", len(edge_lines(["graph"])) == 5 and "beyond" not in "\n".join(text9(["graph"])))
        dot = text9(["graph", "--from", hub, "--dot"])
        expect("under --dot the bound's line is a comment", dot[0] == "digraph flow {" and dot[-2] == "}" and dot[-1].startswith("// 1 more record(s) beyond depth 2:"))
        rc, p = say9(["graph", "--from", hub])
        expect("--json gives the count of records beyond the bound as a new key", p["beyond_depth"] == 1 and p["graph"].count("-->") == 4)
        rc, p = say9(["graph", "--depth", "1"])
        expect("--depth without --from is refused", rc == 1 and "--depth bounds --from" in p["problems"][0]["msg"])
        found9 = lambda argv: sorted(r["id"] for r in say9(["find"] + argv)[1]["records"])
        expect("find --refers is the records naming ID, --depth N those within N steps, --deep with no bound",
               found9(["--refers", chain[0]]) == [chain[1]] and found9(["--refers", chain[0], "--depth", "1"]) == [chain[1]]
               and found9(["--refers", chain[0], "--depth", "2"]) == sorted(chain[1:3])
               and found9(["--refers", chain[0], "--deep"]) == sorted(chain[1:]) and found9(["--refers", chain[0], "--depth", "9"]) == sorted(chain[1:]))
        for argv, why in ((["--refers", chain[0], "--deep", "--depth", "2"], "--deep with --depth"), (["--depth", "2"], "--depth without --refers"),
                          (["--refers", chain[0], "--depth", "0"], "--depth 0")):
            expect(f"planted: {why} is refused", say9(["find"] + argv)[0] == 1)

        # several ids in one call
        t9s = [mk9(["task", f"Chore {n}", "--summary", "S."]) for n in range(1, 7)]
        rc, p = say9(["draw", *t9s[:3], "--owner", "agent"])
        expect("flow draw takes several ids, each drawn in the order given and reported on its own", rc == 0 and p["changed"] == t9s[:3]
               and all(load_all(c9)[i]["drawn"] is not None for i in t9s[:3]))
        say9(["return", t9s[0], "--note", "put back"])
        say9(["return", t9s[1], "--note", "put back"])
        say9(["return", t9s[2], "--note", "put back"])
        say9(["draw", t9s[3], t9s[4], "--owner", "agent"])  # two in hand of four
        parked = mk9(["task", "Parked chore", "--summary", "S."])
        say9(["park", parked, "--reason", "waits", "--revival", "when asked"])
        before9 = {x: x.read_text(encoding="utf-8") for x in sorted((r9 / "records").rglob("*.md"))}
        rc, p = say9(["draw", t9s[0], parked, "--owner", "agent"])
        expect("planted: one card refused in a call writes none, and the refusal names its id",
               rc == 1 and parked in p["problems"][0]["msg"] and "nothing was written" in p["problems"][0]["msg"]
               and {x: x.read_text(encoding="utf-8") for x in sorted((r9 / "records").rglob("*.md"))} == before9)
        rc, p = say9(["draw", t9s[0], t9s[1], t9s[2], "--owner", "agent"])
        expect("planted: the hand's limit is counted across the call (two in hand of four, three more)",
               rc == 1 and t9s[2] in p["problems"][0]["msg"] and "hand is full (4 of 4)" in p["problems"][0]["msg"] and load_all(c9)[t9s[0]]["drawn"] is None)
        rc, p = say9(["draw", t9s[0], t9s[0], "--owner", "agent"])
        expect("planted: an id named twice is refused", rc == 1 and "twice" in p["problems"][0]["msg"])
        rc, p = say9(["draw", t9s[0], "--refill", "--owner", "agent"])
        expect("--refill still takes no id", rc == 1 and "not both" in p["problems"][0]["msg"])
        w1, w2 = mk9(["task", "Waits on A", "--summary", "S."]), mk9(["task", "Waits on B", "--summary", "S."])
        rc, p = say9(["block", w1, "--on", t9s[5], q9, "--reason", "both"])
        rc2, p2 = say9(["block", w2, "--on", t9s[5], "--on", q9, "--reason", "both"])
        expect("--on takes several values, and `--on A B` is one block, as `--on A --on B`",
               rc == rc2 == 0 and load_all(c9)[w1]["blocked_by"]["on"] == [t9s[5], q9] == load_all(c9)[w2]["blocked_by"]["on"])
        for argv, word in ((["draw", t9s[0], "--bogus", "--owner", "agent"], "usage: flow draw"), (["block", w1], "usage: flow block"),
                           (["evidence", "--bogus"], "usage: flow evidence"), (["log", "add"], "usage: flow log add")):
            err = io.StringIO()
            try:
                with contextlib.redirect_stderr(err):
                    dispatched(c9, argv, today=today, as_json=True, quiet=True)
                code = 0
            except SystemExit as e:
                code = e.code
            expect(f"an argument error in a subcommand prints that subcommand's usage line, exit 2 ({' '.join(argv[:2])})",
                   code == 2 and err.getvalue().startswith(word) and "{idea," not in err.getvalue())

        # `flow evidence --from FILE`
        ev9 = mk9(["finding", "Evidence one", "--summary", "S.", *ref("a")])
        ev8 = mk9(["finding", "Evidence two", "--summary", "S.", *ref("a")])
        rows9 = r9 / "ev.jsonl"
        evrows = lambda lines: rows9.write_text("".join((json.dumps(x) if not isinstance(x, str) else x) + "\n" for x in lines), encoding="utf-8")
        evrows([{"id": ev9, "evidence": ["reference:b.csv"]}, "", {"id": ev8, "evidence": ["reference:b.csv", "reference:c.csv"]},
                {"id": ev9, "evidence": ["reference:c.csv"]}])
        rc, p = say9(["evidence", "--from", str(rows9)])
        expect("evidence --from adds each row's items, a finding named twice taking both, and rebuilds the index once",
               rc == 0 and p["written"] == 3 and p["added"] == 4 and sorted(p["changed"]) == sorted([ev9, ev8]) and p["refused"] == []
               and load_all(c9)[ev9]["evidence"] == ["reference:a.csv", "reference:b.csv", "reference:c.csv"]
               and load_all(c9)[ev8]["evidence"] == ["reference:a.csv", "reference:b.csv", "reference:c.csv"]
               and (r9 / "records" / "INDEX.md").read_text(encoding="utf-8") == render_index(c9, load_all(c9)))
        before9 = {x: x.read_text(encoding="utf-8") for x in sorted((r9 / "records").rglob("*.md"))}
        gone = mk9(["finding", "Evidence three", "--summary", "S.", *ref("a")])
        say9(["remove", gone, "--reason", "planted"])
        before9 = {x: x.read_text(encoding="utf-8") for x in sorted((r9 / "records").rglob("*.md"))}
        evrows([{"id": ev9, "evidence": ["reference:d.csv"]}, {"id": ev9, "evidence": ["reference:b.csv"]}, "not json",
                {"id": "finding-9999", "evidence": ["reference:d.csv"]}, {"id": t9s[0], "evidence": ["reference:d.csv"]},
                {"id": gone, "evidence": ["reference:d.csv"]}, {"id": ev8, "evidence": ["reference:d.csv", "reference:d.csv"]},
                {"id": ev8, "evidence": ["reference:nowhere.csv"]}, {"id": ev8}, {"id": ev8, "evidence": []}, {"id": ev8, "evidence": ["reference:d.csv"], "x": 1}])
        rc, p = say9(["evidence", "--from", str(rows9)])
        bad9 = {x["row"]: x["msg"] for x in p["refused"]}
        expect("planted: every bad row is reported with its row number (its line in the file) and reason, and one bad row writes nothing",
               rc == 1 and p["written"] == 0 and sorted(bad9) == [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
               and "there already" in bad9[2] and "not valid JSON" in bad9[3] and "does not exist" in bad9[4] and "not a finding" in bad9[5]
               and "removed" in bad9[6] and "there already" in bad9[7] and "not in the tree" in bad9[8] and "no \"evidence\"" in bad9[9]
               and "one item or more" in bad9[10] and "no key" in bad9[11]
               and {x: x.read_text(encoding="utf-8") for x in sorted((r9 / "records").rglob("*.md"))} == before9)
        txt = text_of(c9, ["evidence", "--from", str(rows9)])
        expect("a refused run says so in a line, then one line a bad row", "11 refused, nothing written" not in txt and "0 row(s) written, 10 refused, nothing written" in txt
               and "  row 3: not valid JSON" in txt)
        had_stdin = sys.stdin
        sys.stdin = io.StringIO(json.dumps({"id": ev9, "evidence": ["reference:d.csv"]}) + "\n")
        try:
            rc, p = say9(["evidence", "--from", "-"])
        finally:
            sys.stdin = had_stdin
        expect("`--from -` reads the rows from the standard input", rc == 0 and p["written"] == 1 and "reference:d.csv" in load_all(c9)[ev9]["evidence"])
        for argv, why in ((["evidence", ev9, "reference:d.csv", "--from", str(rows9)], "a finding"), (["evidence", "--from", str(rows9), "--replace", "a", "b"], "--replace"),
                          (["evidence", "--from", str(rows9), "--retire", "a", "--reason", "x"], "--retire"), (["evidence"], "nothing")):
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    dispatched(c9, argv, today=today, as_json=True, quiet=True)
                usage = False
            except SystemExit as e:
                usage = e.code == 2
            expect(f"planted: `flow evidence --from` with {why}, or neither, is refused as a usage error", usage)
        rc, p = say9(["evidence", "--from", str(r9 / "nowhere.jsonl")])
        expect("a rows file that is not there is refused whole", rc == 1 and "not found" in p["problems"][0]["msg"])
        evrows([])
        rc, p = say9(["evidence", "--from", str(rows9)])
        expect("a rows file with no row writes nothing and is no refusal, as `set --from`'s", rc == 0 and p["written"] == 0 and p["changed"] == [] and p["refused"] == [])

        # the parameters line of `flow state`, and the cut text of a length refusal
        lines, _ = state_lines(c9, recs=load_all(c9), today=today)
        expect("flow state opens with the project's parameters, then the day of the newest Freeze paragraph (the log holds none here), then a blank line",
               lines[0] == "flow.toml: title ≤ 100 characters, summary ≤ 500; values low, medium, high; evidence forms formal, statistical, peer-reviewed, stated, "
                           "reference; hands agent 4, owner 0 (0 = no limit)" + (f"; flow script {c9.script_version}" if c9.script_version else "")
               and lines[1].endswith(": the log holds no Freeze paragraph") and lines[2] == "")
        rc, p = say9(["state"])
        expect("under --json the same as a key, the first page only", p["parameters"] == {"title_max": 100, "summary_max": 500, "values": ["low", "medium", "high"],
               "forms": list(SHIPPED_FORMS), "hand": {"agent": 4, "owner": 0}} and p["lines"][0].startswith("flow.toml: title")
               and say9(["state", "--from", "3"])[1]["parameters"] is None and not any(l.startswith("flow.toml:") for l in say9(["state", "--from", "3"])[1]["lines"]))
        rc, p = say9(["state", "--check"])
        expect("state --check prints no parameters line", "parameters" not in p and not any(str(l).startswith("flow.toml:") for l in p.get("hands", [])))
        c9.title_max, c9.summary_max = 12, 20
        rc, p = say9(["idea", "a title that is quite long", "--summary", "S."])
        rc2, p2 = say9(["idea", "short", "--summary", "a summary that is long enough"])
        expect("a length refusal ends with the text cut at the limit, on a line of its own",
               rc == 1 and p["problems"][0]["msg"].endswith("\nat the limit it reads: «a title that»") and "is 26 characters, over the limit of 12" in p["problems"][0]["msg"]
               and rc2 == 1 and p2["problems"][0]["msg"].endswith("\nat the limit it reads: «a summary that is lo»"))
        c9.title_max, c9.summary_max = TITLE_MAX, SUMMARY_MAX
        expect("the instructions flow init prints say that `flow state`'s first line gives the limits",
               "its first line gives the project's limits for\n  a title and a summary" in INSTRUCTIONS)

        # the notice at the mint of a finding
        t_q = mk9(["task", "A task bearing on a question", "--summary", "S.", "--ref", q9])
        q_parked = mk9(["question", "A parked question", "--summary", "S."])
        say9(["park", q_parked, "--reason", "waits", "--revival", "when asked"])
        say9(["ref", t_q, f"+{q_parked}"])
        q_done = mk9(["question", "A question to answer", "--summary", "S."])
        say9(["ref", t_q, f"+{q_done}"])
        rc, p = say9(["finding", "Found on the task", "--summary", "S.", *ref("a"), "--ref", t_q, "--answers", q_done])
        expect("a finding minted with --ref T, T referencing an open question the finding neither references nor answers, gets a note a question, "
               "the parked one among them, changing no record",
               rc == 0 and [(n["ref"], n["question"]) for n in p["notes"]] == [(t_q, q9), (t_q, q_parked)]
               and p["notes"][0]["title"] == "Is the chain long" and set(p["changed"]) == {q_done} and load_all(c9)[t_q]["references"] == [q9, q_parked, q_done])
        txt = text_of(c9, ["finding", "Found again", "--summary", "S.", *ref("a"), "--ref", t_q, "--ref", q9])
        last = txt.splitlines()[-1]
        minted9 = re.search(r"^created (\S+)", txt, re.M).group(1)
        expect("the note is the last line, naming the way to add the reference",
               last == f"note: {t_q} references {q_parked} (A parked question), which this finding does not: flow ref {minted9} +{q_parked} if it bears on it"
               and txt.count("note: ") == 1 and q9 not in last and q_done not in txt)
        rc, p = say9(["finding", "Found plainly", "--summary", "S.", *ref("a"), "--ref", ev9])
        expect("a finding with no such question has no note", p["notes"] == [])
        # no markdownlint configuration left in the temporary directory
        if shutil.which("markdownlint"):
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            was_tmp = tempfile.tempdir
            tempfile.tempdir = tmp9
            try:
                say9(["check"])
                say9(["idea", "A linted idea", "--summary", "S."])
                say9(["set", mk9(["idea", "Another idea", "--summary", "S."]), "value", "high"])
                run_ = subprocess.run([sys.executable, __file__, "--root", str(r9), "check"], capture_output=True, text=True, env={**os.environ, "TMPDIR": tmp9})
                try:
                    say9(["set", "--from", str(r9 / "nowhere.jsonl")])
                except Exception:
                    pass
            finally:
                tempfile.tempdir = was_tmp
            expect("flow check and every write leave no flow-markdownlint file in the temporary directory", not list(Path(tmp9).glob("flow-markdownlint-*")) and run_.returncode == 0)
            _MDLINT_STANDIN[0] = True
        elif os.environ.get("CI"):
            expect("markdownlint is on PATH in CI, where the temporary configuration is tested", False)
        else:
            print("  --  the temporary markdownlint configuration not tested: no markdownlint on PATH")
    # `flow about`, and `flow artifacts --uncited`
    with tempfile.TemporaryDirectory() as t10:
        r10 = Path(t10)
        do_init(r10, build_parser().parse_args(["init"]))
        c10 = Config(r10)
        say10 = lambda argv, day=None: dispatched(c10, argv, today=day or today, as_json=True, quiet=True)
        text10 = lambda argv, day=None: text_of(c10, argv, day=day).splitlines()
        mk10 = lambda argv, day=None: say10(argv, day)[1]["created"][0]
        res10 = r10 / "res.md"
        done10 = lambda t, words, day: (res10.write_text(words + "\n", encoding="utf-8"), say10(["make", t, "--resolution", str(res10)], day))
        (r10 / "d.csv").write_text("d\n", encoding="utf-8")
        g10 = mk10(["goal", "Know the streets"])
        d10 = mk10(["direction", "Count the trees"])
        q10 = mk10(["question", "How many trees", "--summary", "The count of trees on one street.", "--serves", g10, "--serves", d10])
        q20 = mk10(["question", "Another question of the goal", "--summary", "Elsewhere.", "--serves", g10])
        t_old, t_new = mk10(["task", "Count by hand", "--summary", "S.", "--ref", q10]), mk10(["task", "Count by drone", "--summary", "S.", "--ref", q10])
        done10(t_old, "Counted 40 trees. Then checked twice.", "2026-11-10")
        done10(t_new, "Counted 41 trees.", "2026-11-12")
        t_open = mk10(["task", "Count at night", "--summary", "S.", "--ref", q10])
        t_wait = mk10(["task", "Wait for the count", "--summary", "S."])
        say10(["block", t_wait, "--on", q10, "--reason", "needs it"])
        i_open = mk10(["idea", "Use a satellite", "--summary", "S.", "--ref", q10])
        t_gone = mk10(["task", "Never mind", "--summary", "S.", "--ref", q10])
        say10(["remove", t_gone, "--reason", "no"])
        f10 = mk10(["finding", "Forty-one trees", "--summary", "There are 41 trees.", "--evidence", "reference:d.csv", "--ref", t_new, "--answers", q10])
        f_far = mk10(["finding", "Night count agrees", "--summary", "S.", "--evidence", "reference:d.csv", "--ref", t_open])
        ab = lambda *argv, day=None: say10(["about", *argv], day)[1]
        p = ab(q10)
        expect("about lists what hangs from the subject, its findings, its done tasks newest first with the resolution's first sentence, its open cards",
               [x["id"] for x in p["hangs_from"]] == [q10, d10, g10] and [x["id"] for x in p["findings"]] == [f10, f_far]
               and [x["id"] for x in p["closed_tasks"]] == [t_new, t_old] and p["closed_tasks"][1]["resolution"] == "Counted 40 trees."
               and p["closed_tasks"][1]["closed"] == "2026-11-10" and [x["id"] for x in p["open_cards"]] == [i_open, t_open, t_wait]
               and p["findings"][0]["forms"] == ["reference"] and p["findings"][1]["distance"] == 2 and p["left_out"] == 0 and p["depth"] == 2 and p["about"] == [q10])
        expect("a goal that is reached is listed and not walked through, a removed record is left out, a link by `blocked_by` is walked",
               q20 not in [x["id"] for x in p["hangs_from"]] and t_gone not in json.dumps(p) and t_wait in [x["id"] for x in p["open_cards"]])
        expect("a given goal is walked", {q10, q20} <= {x["id"] for x in ab(g10)["hangs_from"]})
        expect("--depth 1 stops at one link, several ids are one subject",
               f_far not in [x["id"] for x in ab(q10, "--depth", "1")["findings"]] and f_far in [x["id"] for x in ab(t_open, f10)["findings"]]
               and ab(q10, "--depth", "1")["depth"] == 1)
        lines = text10(["about", q10])
        expect("the text opens with the subject, holds the sections in order and ends with the search it quotes",
               lines[0] == f"# About {q10} (How many trees)" and [l for l in lines if l.startswith("## ")] == ["## Hangs from", "## Findings", "## Closed tasks", "## Open cards"]
               and lines[lines.index("## Hangs from") + 1] == f"{q10} — answered (discard pile) — How many trees" and lines[lines.index("## Hangs from") + 2] == "  The count of trees on one street."
               and f"{f10} — Forty-one trees — forms: reference" in lines and lines[lines.index(f"{t_new} — closed 2026-11-12 — Count by drone") + 1] == "  Counted 41 trees."
               and f"{t_open} — open (ready) — Count at night" in lines and lines[-2] == f"10 record(s) within depth 2 of {q10}"
               and lines[-1] == f"searched: flow about {q10} --depth 2")
        small = ab(q10, "--budget", "300")
        small_text = text10(["about", q10, "--budget", "300"])
        expect("the budget cuts whole entries, counts the records left out and names the budget that holds all",
               small["left_out"] > 0 and small["hangs_from"] and re.search(r"; \d+ more beyond the budget: --budget \d+$", small_text[-2])
               and sum(len(x) + 1 for x in small_text) < 700)
        expect("a budget of one character still shows the first entry", len(ab(q10, "--budget", "1")["hangs_from"]) == 1)
        for argv, why in (([q10, "nope-0001"], "an unknown id"), ([t_gone], "a removed record"), ([q10, "--depth", "0"], "--depth 0")):
            rc, p = say10(["about", *argv])
            expect(f"planted: {why} is refused", rc == 1 and ("nope-0001" in p["problems"][0]["msg"] if "nope-0001" in argv else True))
        # `artifacts --uncited`
        (r10 / "paper.md").write_text("---\ntitle: x\n---\n# The paper\n\n## Results\n\n**Theorem 1.** Every thing holds and this statement runs on for a long while, "
                                       "long enough that the line is cut where it reaches a hundred characters, which is this far.\n\nLemma 2. A lemma.\n\n"
                                       "### Theorem 3\n\n| ID | What |\n|----|------|\n| FV-1 | first |\n| FV-2 | second |\n\nSetext heading\n---------------\n\n"
                                       "```\nTheorem 9 in a fence\n```\n\n## Method\n\nNothing numbered.\n", encoding="utf-8")
        un = lambda *argv: say10(["artifacts", "--uncited", *argv])
        rc, p = un("paper.md")
        places = {(x["kind"], x["anchor"]): x["line"] for x in p["uncited"]}
        expect("artifacts --uncited lists every place no finding cites, in the file's order, a line number the file's own (front matter counted), the text cut at 100",
               rc == 0 and len(p["uncited"]) == 9
               and places[("heading", "the-paper")] == 4 and places[("statement", "Theorem 1")] == 8 and places[("statement", "Lemma 2")] == 10
               and places[("statement", "Theorem 3")] == 12 and places[("row", "FV-2")] == 17 and places[("heading", "setext-heading")] == 19 and places[("heading", "method")] == 26
               and ("statement", "Theorem 9") not in places and p["cited"] == 0 and p["unanchored"] == [] and p["path"] == "paper.md"
               and len(next(x for x in p["uncited"] if x["anchor"] == "Theorem 1")["text"]) == 100 and [x["line"] for x in p["uncited"]] == sorted(x["line"] for x in p["uncited"]))
        mk10(["finding", "Theorem one", "--summary", "S.", "--evidence", "stated:paper.md#Theorem 1"])
        mk10(["finding", "The first row", "--summary", "S.", "--evidence", "statistical:paper.md#FV-1"])
        mk10(["finding", "Setext section", "--summary", "S.", "--evidence", "reference:./paper.md#setext-heading"])
        mk10(["finding", "Whole file", "--summary", "S.", "--evidence", "reference:paper.md"])
        f_gone = mk10(["finding", "Lemma two", "--summary", "S.", "--evidence", "stated:paper.md#Lemma 2"])
        say10(["remove", f_gone, "--reason", "planted"])
        f_whole = mk10(["finding", "Whole file again", "--summary", "S.", "--evidence", "reference:paper.md", "--evidence", "stated:paper.md#FV-2"])
        rc, p = un("paper.md")
        places = {(x["kind"], x["anchor"]) for x in p["uncited"]}
        expect("a place is cited by a standing finding's evidence of a form the flow resolves, a heading also by a place of its section, a removed finding's evidence counts for none",
               rc == 0 and places == {("statement", "Lemma 2"), ("heading", "method")}
               and p["cited"] == 7 and len(p["unanchored"]) == 2 and f_whole in p["unanchored"])
        txt = text10(["artifacts", "--uncited", "paper.md"])
        expect("the text is a line a place and a closing line, exit 0", txt[0].startswith("paper.md:10: statement — Lemma 2. A lemma.") and txt[-1] == "2 place(s) of paper.md no finding cites; 7 cited; 2 finding(s) cite the file with no anchor")
        for argv, why in (([str(r10 / "nowhere.md")[len(str(r10)) + 1:]], "a path that is no file"), (["d.csv"], "a file that is not Markdown"), (["../paper.md"], "a path outside the tree")):
            rc, p = un(*argv)
            expect(f"planted: {why} is refused", rc == 1)
    # the documents compiled from findings: `[documents]`, the labels' reader, D1 to D5, `flow parts`
    with tempfile.TemporaryDirectory() as t11:
        r11 = Path(t11)
        do_init(r11, build_parser().parse_args(["init"]))
        init11 = (r11 / "flow.toml").read_text(encoding="utf-8")
        cfg11 = lambda: Config(r11)
        say11 = lambda argv: dispatched(cfg11(), argv, today=today, as_json=True, quiet=True)
        text11 = lambda argv: text_of(cfg11(), argv).splitlines()
        mk11 = lambda argv: say11(argv)[1]["created"][0]

        def bind11(body):
            """The project's flow.toml with the `[documents]` table holding `body` (init's own, every key commented, where None)."""
            text = init11 if body is None else re.sub(r"(?s)\[documents\]\n.*?\n\n\[index\]", lambda m: f"[documents]\n{body}\n\n[index]", init11)
            (r11 / "flow.toml").write_text(text, encoding="utf-8")

        documents = init11.split("[documents]\n", 1)[1].split("\n\n[index]", 1)[0].splitlines()
        expect("flow init writes [documents] with every key commented, the way a label reads, and Config reads it as off",
               len(documents) == 6 and all(l.startswith("#") for l in documents) and "<!-- finding-0012 -->" in documents[1]
               and documents[2].startswith('# globs = ["papers/*.md"]') and documents[3].startswith("# must = ['^\\*\\*(Theorem|Proposition|Lemma|Corollary) \\d+(\\.\\d+)*']")
               and documents[5].startswith("# strict = false") and (cfg11().doc_globs, cfg11().doc_must, cfg11().doc_strict) == ((), [], False))
        expect("flow doctor's notes name no key of [documents] where flow init wrote the table", not any(n["key"].startswith("[documents]") for n in doctor_notes(cfg11())))
        old11 = init11.split("\n[documents]\n", 1)[0] + "\n[index]" + init11.split("\n[index]", 1)[1]
        (r11 / "flow.toml").write_text(old11, encoding="utf-8")
        expect("flow doctor's notes name the three keys of a flow.toml written before [documents], with what reads them",
               {n["key"] for n in doctor_notes(cfg11())} == {"[documents] globs", "[documents] must", "[documents] strict"}
               and all("flow check" in n["reads"] for n in doctor_notes(cfg11())))
        bind11(None)
        rc, p = say11(["parts"])
        expect("with no globs flow parts prints one line and exits 0, flow check says nothing of documents and reads no file",
               rc == 0 and text11(["parts"]) == ["no documents bound: [documents] globs in flow.toml"] and p["documents"] == [] and p["parts"] == [] and p["missing"] == []
               and say11(["check"])[1]["coverage"]["documents"] is None and not any(l.startswith("documents:") for l in text11(["check"])))
        bind11("globs = []\nmust = ['^Theorem']")
        expect("globs empty is as unset: the feature is off", text11(["parts"]) == ["no documents bound: [documents] globs in flow.toml"] and read_documents(cfg11(), {}) == [])
        for body, why, word in (('globs = "papers/*.md"', "globs that is no list", "globs"), ("globs = [3]", "a glob that is no string", "globs"),
                                ('globs = ["/papers/*.md"]', "an absolute glob", "globs"), ('globs = ["../papers/*.md"]', "a glob climbing out of the tree", "globs"),
                                ('globs = [""]', "an empty glob", "globs"), ("must = '^Theorem'", "must that is no list", "must"), ("must = [3]", "a pattern that is no string", "must"),
                                ("must = ['^(Theorem']", "an invalid regular expression", "'^(Theorem'"), ('strict = "yes"', "strict that is no boolean", "strict"),
                                ("strict = 1", "strict that is a number", "strict"), ('globs = ["a.md"]\nlabels = true', "another key", "labels")):
            bind11(body)
            try:
                Config(r11)
                refused_ = ""
            except Refused as e:
                refused_ = str(e)
            expect(f"planted: [documents] with {why} is refused when flow.toml is read, naming it", "[documents]" in refused_ and word in refused_)
        (r11 / "flow.toml").write_text("documents = 3\n" + old11, encoding="utf-8")
        try:
            Config(r11)
            refused_ = ""
        except Refused as e:
            refused_ = str(e)
        expect("planted: [documents] that is no table is refused", "[documents]" in refused_)
        # the records the labels name
        bind11(None)
        EV11 = ["--evidence", "reference:https://example.org/x"]
        f1, f2, f_old = (mk11(["finding", t, "--summary", "A result.", *EV11]) for t in ("Result one", "Result two", "Result gone"))
        q_open, q_done = (mk11(["question", t, "--summary", "A question."]) for t in ("Open question", "Answered question"))
        f_ans = mk11(["finding", "The answer", "--summary", "It is so.", *EV11, "--answers", q_done])
        t11 = mk11(["task", "A task", "--summary", "A task."])
        say11(["remove", f_old, "--reason", "planted: false"])
        MUST11 = "'^\\*\\*(Theorem|Lemma) \\d+', '^Fact \\d+'"
        bind11(f'globs = ["papers/*.md", "notes/**/*.md"]\nmust = [{MUST11}]')
        (r11 / "papers").mkdir()
        (r11 / "notes" / "deep").mkdir(parents=True)
        doc = "\n".join([
            "---", "title: Paper", "<!-- finding-0001 -->", "---",                      # 1-4: front matter: no label
            f"<!-- {f1} -->",                                                          # 5: nothing above it (the front matter is no line above)
            "# Paper", "",
            "**Theorem 1.** One.", f"<!-- {f1} -->",                                    # the statement form, 8-9
            "**Lemma 2.** Two. " + f"<!-- {f2} -->",                                     # a statement closing its line
            "**Theorem 3.** Unlabelled.", "",                                           # held, no label
            "- an item stating one " + f"<!-- {f1} -->", "- an item that is not held",   # list items
            "| ID | Claim |", "|---|---|", f"| FV-1 | the claim | <!-- {f2} -->", "",      # a table row
            "Fact 4. A question's part.", f"<!-- {q_open} -->", "",                       # a held part naming a question
            "**Theorem 5.** Blank between.", "", f"<!-- {f1} -->", "",                   # misplaced: blank line above
            "A line, labelled.", f"<!-- {f1} -->", f"<!-- {f2} -->", "",                 # the second label is misplaced: another label above
            "**Theorem 6.** Two labels. " + f"<!-- {f1} --> <!-- {f2} -->", "",           # two labels on one part
            "**Theorem 7.** Gone. " + f"<!-- {f_old} -->", "**Theorem 8.** Never. <!-- finding-0099 -->",
            "**Theorem 9.** A task. " + f"<!-- {t11} -->",
            "- Closed. " + f"<!-- {q_done} -->", "",
            "```", "**Theorem 11.** In code. <!-- finding-0099 -->", "```", "",
            "Text <!-- a note --> and <!-- finding-0099 extra --> and <!-- Finding-0001 --> and <!-- finding-0001 --><!-- --> after.", "",
            f"A part <!-- {f1} --> not at the end, then words.", "",
            "<!-- " + f2 + " --><!-- " + f1 + " -->", "last line"])
        (r11 / "papers" / "p.md").write_text(doc + "\n", encoding="utf-8")
        at = lambda start: next(i for i, l in enumerate(doc.split("\n"), 1) if l.startswith(start))
        parts, missing, problems = read_document(cfg11(), load_all(cfg11()), "papers/p.md", doc + "\n", strict=True)
        got = {(p["line"], p["id"], p["must"]) for p in parts}
        expect("the reader finds a statement labelled by the line under it and by a closing label, a list item, a table row; the part is the labelled line",
               {(at("**Theorem 1."), f1, True), (at("**Lemma 2."), f2, True), (at("- an item stating"), f1, False), (at("| FV-1"), f2, False)} <= got
               and next(p for p in parts if p["line"] == at("**Theorem 1."))["text"] == "**Theorem 1.** One."
               and next(p for p in parts if p["line"] == at("| FV-1"))["text"] == "| FV-1 | the claim |"
               and next(p for p in parts if p["line"] == at("**Lemma 2."))["text"] == "**Lemma 2.** Two."
               and all(set(p) == {"path", "line", "id", "text", "must"} and p["path"] == "papers/p.md" for p in parts))
        expect("a label in the front matter, one in a code fence, a comment that is no id, an id with words, a capital or a mid-line label are no labels",
               at("**Theorem 11.") not in {p["line"] for p in parts} and not any(p["line"] in (3,) for p in parts)
               and not any(p["id"] == "finding-0099" and p["line"] == at("Text <!--") for p in parts) and at("A part <!--") not in {p["line"] for p in parts}
               and not [x for x in parts if x["line"] == at("Text <!--")])
        codes11 = lambda code: sorted(int(p["msg"].split(":")[0][5:]) for p in problems if p["code"] == code)  # the lines of a code's problems
        expect("D3: an alone label with nothing above it, with a blank line above it, under another alone label; two labels on one part",
               codes11("D3") == [5, at("**Theorem 5.") + 2, at("A line, labelled.") + 2, at("**Theorem 6.")])
        expect("D3 names the label's record and the document", all(p["id"] and p["path"] == "papers/p.md" for p in problems if p["code"] == "D3"))
        d3 = {p["msg"].split(":")[0]: p for p in problems if p["code"] == "D3"}
        expect("D3 gives each reading: nothing above, a blank line, another label, two labels on one part",
               "nothing above it" in d3["line 5"]["msg"] and "a blank line above it" in d3[f"line {at('**Theorem 5.') + 2}"]["msg"]
               and "another label alone" in d3[f"line {at('A line, labelled.') + 2}"]["msg"] and "two labels on one part" in d3[f"line {at('**Theorem 6.')}"]["msg"])
        expect("D1: a label naming no record, a removed record, a task", sorted((int(p["msg"].split(":")[0][5:]), p["id"]) for p in problems if p["code"] == "D1")
               == sorted([(at("**Theorem 7."), f_old), (at("**Theorem 8."), "finding-0099"), (at("**Theorem 9."), t11)]))
        expect("D2: a label naming a question that is not open; D4: a held part naming a question", [(p["id"]) for p in problems if p["code"] == "D2"] == [q_done]
               and [(p["id"]) for p in problems if p["code"] == "D4"] == [q_open])
        expect("D5 where strict: each held part with no label, naming its line", sorted(int(p["msg"].split(":")[0][5:]) for p in problems if p["code"] == "D5")
               == sorted(m["line"] for m in missing) and at("**Theorem 3.") in [m["line"] for m in missing] and at("**Theorem 5.") in [m["line"] for m in missing])
        expect("without strict the reader reports no D5, the missing parts as ever",
               not [p for p in read_document(cfg11(), load_all(cfg11()), "papers/p.md", doc + "\n", strict=False)[2] if p["code"] == "D5"]
               and len(read_document(cfg11(), load_all(cfg11()), "papers/p.md", doc + "\n", strict=False)[1]) == len(missing))
        expect("recs None asks no record: no D1, D2 or D4", {p["code"] for p in read_document(cfg11(), None, "papers/p.md", doc + "\n")[2]} == {"D3"})
        (r11 / "notes" / "deep" / "n.md").write_text(f"Fact 1. Elsewhere.\n<!-- {f1} -->\n\nFact 2. Bare.\n", encoding="utf-8")
        (r11 / "notes" / "skip.txt").write_text(f"Fact 1. Not read. <!-- finding-0099 -->\n", encoding="utf-8")
        rd = read_documents(cfg11(), load_all(cfg11()))
        expect("the globs name the files, from the root, ** reaching down, in path order, a file the globs do not name unread",
               [d["path"] for d in rd] == ["notes/deep/n.md", "papers/p.md"] and rd[0]["parts"][0]["line"] == 1 and [m["line"] for m in rd[0]["missing"]] == [4]
               and document_files(cfg11()) == ["notes/deep/n.md", "papers/p.md"])
        expect("several parts, in one document or in several, may name one record", sum(1 for d in rd for p in d["parts"] if p["id"] == f1) >= 5)
        # flow parts
        rc, p = say11(["parts"])
        expect("flow parts exits 1 for a D1 to D4 problem, and carries the keys documents, parts, missing, problems",
               rc == 1 and {"documents", "parts", "missing", "problems"} <= set(p) and {x["code"] for x in p["problems"]} == {"D1", "D2", "D3", "D4"})
        pd = {d["path"]: d for d in p["documents"]}
        expect("the documents' counts: held parts, those labelled, the other parts naming a record",
               pd["notes/deep/n.md"] == {"path": "notes/deep/n.md", "held": 2, "labelled": 1, "other": 0}
               and pd["papers/p.md"] == {"path": "papers/p.md", "held": 9, "labelled": 7, "other": 4})
        lines = text11(["parts"])
        n_lines = [l for l in lines if l.startswith("notes/deep/n.md:")]
        expect("the text: a line a labelled part, `PATH:LINE: ID (title) — the line`, then the held parts with no label, then the failures, the document lines, the totals, the last line",
               lines[0] == f"notes/deep/n.md:1: {f1} (Result one) — Fact 1. Elsewhere." and f"papers/p.md:{at('**Theorem 3.')}: no label — **Theorem 3.** Unlabelled." in lines
               and lines.index(f"papers/p.md:{at('**Theorem 3.')}: no label — **Theorem 3.** Unlabelled.") > lines.index(f"papers/p.md:{at('- an item stating')}: {f1} (Result one) — - an item stating one")
               and "notes/deep/n.md: 1 of 2 held part(s) labelled, 0 other part(s) naming a record" in lines
               and any(l.startswith("papers/p.md: D3 line 5:") for l in lines)
               and lines[-2].startswith("parts: ") and lines[-1] == "not checked: whether a part's text is its record's claim, and whether unlabelled text states a result")
        expect("a label naming no record is listed as such", any(l.endswith("Never.") and "finding-0099 (no such record)" in l for l in lines))
        tot = next(l for l in lines if l.startswith("parts: "))
        expect("the totals: findings standing, open questions, held parts with no label, failures", tot == f"parts: {sum(1 for x in p['parts'] if x['id'] in (f1, f2))} labelled naming a finding, "
               f"{sum(1 for x in p['parts'] if x['id'] == q_open)} naming an open question, {len(p['missing'])} held part(s) with no label, {len(p['problems'])} failure(s)")
        rc, p1 = say11(["parts", "notes/deep/n.md"])
        expect("flow parts PATH reads that document alone, and a path beside the globs is refused naming it",
               rc == 0 and [d["path"] for d in p1["documents"]] == ["notes/deep/n.md"] and say11(["parts", "README.md"])[0] == 1
               and "README.md" in say11(["parts", "README.md"])[1]["problems"][0]["msg"] and say11(["parts", "notes/skip.txt"])[0] == 1)
        expect("a path is read as the records read one: ./notes//deep/n.md is the same file", say11(["parts", "./notes//deep/n.md"])[0] == 0)
        rc, pm = say11(["parts", "--missing", "notes/deep/n.md"])
        expect("--missing prints the held parts with no label alone, and without strict exits 0 for them",
               rc == 0 and text11(["parts", "--missing", "notes/deep/n.md"]) == ["notes/deep/n.md:4: no label — Fact 2. Bare."])
        rc, _ = say11(["parts", "--strict", "notes/deep/n.md"])
        expect("--strict exits 1 where a held part has no label, whatever strict in flow.toml says", rc == 1 and say11(["parts", "notes/deep/n.md"])[0] == 0)
        expect("--missing with nothing missing says so", text11(["parts", "--missing", "notes/deep/n.md"]) != [] and
               (r11 / "notes" / "deep" / "n.md").write_text(f"Fact 1. Elsewhere.\n<!-- {f1} -->\n", encoding="utf-8") is not None
               and text11(["parts", "--missing", "notes/deep/n.md"]) == ["no held part without a label"])
        # flow check
        rc, pc = say11(["check"])
        found = {x["code"] for x in pc["problems"]}
        expect("flow check fails D1 to D4 with strict unset, each problem shaped {code, id, path, msg} and naming the document and the line",
               rc == 1 and found >= {"D1", "D2", "D3", "D4"} and "D5" not in found
               and all(set(x) == {"code", "id", "path", "msg"} and x["path"] == "papers/p.md" and x["msg"].startswith("line ") for x in pc["problems"] if x["code"].startswith("D")))
        expect("flow check says what it read of the documents", pc["coverage"]["documents"] == {"files": 2, "labelled": 11 + 1, "unlabelled": 2, "strict": False})
        bind11(f'globs = ["papers/*.md", "notes/**/*.md"]\nmust = [{MUST11}]\nstrict = true')
        rc, pc = say11(["check"])
        expect("with strict = true flow check fails each held part with no label as D5, and flow parts without --strict still exits for D1 to D4 alone",
               "D5" in {x["code"] for x in pc["problems"]} and sum(x["code"] == "D5" for x in pc["problems"]) == 2
               and "documents: 2 file(s) read" in "\n".join(text11(["check"])) and "a failure: [documents] strict is true" in "\n".join(text11(["check"])))
        (r11 / "papers" / "p.md").write_text("**Theorem 1.** Alone.\n", encoding="utf-8")
        rc_strict, pc = say11(["check"])
        rc_parts, pp = say11(["parts"])
        expect("with D1 to D4 clean and a held part bare: the check fails it only under strict, flow parts exits 0 without --strict and 1 with it",
               rc_strict == 1 and [x["code"] for x in pc["problems"]] == ["D5"] and rc_parts == 0 and pp["problems"] == [] and len(pp["missing"]) == 1
               and say11(["parts", "--strict"])[0] == 1)
        bind11(f'globs = ["papers/*.md"]\nmust = [{MUST11}]')
        (r11 / "papers" / "p.md").write_text(f"**Theorem 1.** Alone.\n<!-- {f1} -->\n**Theorem 2.** Two.\n<!-- {f2} -->\n", encoding="utf-8")
        rc, pc = say11(["check"])
        expect("a corpus clean of every code: the check is green, flow parts exits 0 with the counts", rc == 0 and pc["problems"] == [] and
               text11(["parts"])[-2] == "parts: 2 labelled naming a finding, 0 naming an open question, 0 held part(s) with no label, 0 failure(s)")
        # every D code the check can report is planted above
        planted11 = {x["code"] for x in pc["problems"]} | found | {"D5"}
        reportable11 = set(re.findall(r'bad\(n, "(D\d+)"', SOURCE))
        expect(f"every document code the check can report is planted ({', '.join(sorted(reportable11 - planted11)) or 'none missing'})", reportable11 <= planted11 and reportable11 == {"D1", "D2", "D3", "D4", "D5"})
        # where a record is stated: show, find --refers, artifacts, artifacts --uncited, the notice
        bind11(f'globs = ["papers/*.md"]\nmust = [{MUST11}]')
        for old in (r11 / "papers").glob("*.md"):
            old.unlink()
        pdoc = ["# Paper", "", "## Results", "**Theorem 1.** Alone.", f"<!-- {f1} -->", f"**Lemma 2.** Two. <!-- {f2} -->", "Fact 3. Not labelled.", "",
                "| ID | Claim |", "|---|---|", f"| FV-1 | a row | <!-- {f2} -->", "| FV-2 | another row |", "", "## Elsewhere", "Fact 4. Open one.", f"<!-- {q_open} -->"]
        (r11 / "papers" / "p.md").write_text("\n".join(pdoc) + "\n", encoding="utf-8")
        rc, p = say11(["show", f1])
        expect("flow show ID gives a block `stated in:` of the parts naming it, `PATH:LINE — the part's line`, and under --json the key stated_in",
               rc == 0 and p["stated_in"] == [{"path": "papers/p.md", "line": 4, "text": "**Theorem 1.** Alone."}]
               and text_of(cfg11(), ["show", f1]).splitlines()[-2:] == ["stated in:", "  papers/p.md:4 — **Theorem 1.** Alone."])
        rc, p = say11(["show", f2])
        expect("a record several parts name lists each, in the file's order, a closing label's line without the label",
               [(x["line"], x["text"]) for x in p["stated_in"]] == [(6, "**Lemma 2.** Two."), (11, "| FV-1 | a row |")])
        expect("a question a label names is shown with its parts too", [x["line"] for x in say11(["show", q_open])[1]["stated_in"]] == [15])
        rc, p = say11(["show", f_ans])
        expect("a record no label names has no block and the key an empty list", p["stated_in"] == [] and "stated in:" not in text_of(cfg11(), ["show", f_ans]))
        ids11 = lambda argv: sorted(r["id"] for r in say11(argv)[1]["records"])
        expect("find --refers PATH lists the records a label in PATH names, and with no globs naming PATH, none of them",
               ids11(["find", "--refers", "papers/p.md"]) == sorted([f1, f2, q_open]) and ids11(["find", "--refers", "./papers//p.md"]) == sorted([f1, f2, q_open])
               and ids11(["find", "--refers", "notes/deep/n.md"]) == [])
        by = {x["path"]: x for x in say11(["artifacts"])[1]["artifacts"]}
        expect("flow artifacts lists a scanned document with the records its labels name, via label, once a record",
               by["papers/p.md"]["records"] == sorted([{"id": i, "via": "label"} for i in (f1, f2, q_open)], key=lambda x: x["id"]) and by["papers/p.md"]["exists"]
               and "notes/deep/n.md" not in by)
        rc, p = say11(["artifacts", "--uncited", "papers/p.md"])
        expect("--uncited counts a labelled part's line, a statement, a row and a heading by its section, as cited; the places left are the unlabelled ones",
               rc == 0 and {(x["kind"], x["anchor"]) for x in p["uncited"]} == {("statement", "Fact 3"), ("row", "FV-2")} and p["cited"] == 7 and p["unanchored"] == [])
        keep11 = (r11 / "papers" / "p.md").read_text(encoding="utf-8")
        (r11 / "papers" / "p.md").write_text(f"Fact 1. Live. <!-- {f1} -->\nFact 2. Gone. <!-- {f_old} -->\nFact 3. Nowhere. <!-- finding-0099 -->\nFact 4. A task. <!-- {t11} -->\n"
                                             f"Fact 5. Closed. <!-- {q_done} -->\nFact 6. Open. <!-- {q_open} -->\n", encoding="utf-8")
        expect("--uncited counts a label as citing only where it names a live record: not a removed one, one that is none, a task, a question answered",
               {x["anchor"] for x in say11(["artifacts", "--uncited", "papers/p.md"])[1]["uncited"]} == {"Fact 2", "Fact 3", "Fact 4", "Fact 5"})
        (r11 / "papers" / "p.md").write_text(keep11, encoding="utf-8")
        (r11 / "papers" / "q.md").write_text("Fact 1. A statement, no label.\n", encoding="utf-8")
        bind11(f'globs = ["papers/p.md"]\nmust = [{MUST11}]')
        expect("--uncited reads no label of a document the globs do not name",
               [(x["kind"], x["anchor"]) for x in say11(["artifacts", "--uncited", "papers/q.md"])[1]["uncited"]] == [("statement", "Fact 1")])
        bind11(f'globs = ["papers/*.md"]\nmust = [{MUST11}]')
        rc, p = say11(["remove", f2, "--reason", "planted: false"])
        expect("the notice lists the parts naming a record whose state changed, beside its referrers, under --json a key parts",
               p["notices"] == [{"id": f2, "refers": [], "parts": [{"path": "papers/p.md", "line": 6}, {"path": "papers/p.md", "line": 11}]}])
        lines = text11(["remove", f1, "--reason", "planted: false"])
        i = next((n for n, l in enumerate(lines) if l.startswith(f"changed {f1} ")), None)
        expect("the text prints each part as `PATH:LINE (a document's part)` under the changed line, after the referrers",
               i is not None and lines[i + 1:i + 3] == ["  refers to it, may need a follow-up:", "    papers/p.md:4 (a document's part)"])
        # a project's own prefixes shape the labels
        bind11(f'globs = ["papers/*.md"]')
        (r11 / "flow.toml").write_text((r11 / "flow.toml").read_text(encoding="utf-8").replace('finding = "finding"', 'finding = "fnd"'), encoding="utf-8")
        (r11 / "papers" / "p.md").write_text("A one. <!-- finding-0001 --> \nB two. <!-- fnd-0001 -->\n", encoding="utf-8")
        rd = read_documents(cfg11(), None)
        expect("a label's id is shaped as the project's flow.toml shapes ids", [p["id"] for p in rd[0]["parts"]] == ["fnd-0001"])
    # a write of several records lints them in one run before and one after, whichever the transition; the stand-in starts no process
    with tempfile.TemporaryDirectory() as t12:
        r12 = Path(t12)
        do_init(r12, build_parser().parse_args(["init"]))
        c12 = Config(r12)
        for n in "ABC":
            dispatched(c12, ["idea", f"Idea {n}", "--source", "t"], today=today, as_json=True, quiet=True)
        calls12, real_one, real_many = [], mdlint, mdlint_many
        globals()["mdlint"] = lambda *a: (calls12.append("one"), real_one(*a))[1]
        globals()["mdlint_many"] = lambda *a, **k: (calls12.append(len(a[1])), real_many(*a, **k))[1]
        started12 = _MDLINT_STATS[0]
        try:
            rc, _ = dispatched(c12, ["rank", "--set", "idea-0003", "idea-0001", "idea-0002"], today=today, as_json=True, quiet=True)
            set_calls = list(calls12)
            calls12.clear()
            rc2, _ = dispatched(c12, ["ref", "idea-0003", "+idea-0001", "+idea-0002"], today=today, as_json=True, quiet=True)
        finally:
            globals()["mdlint"], globals()["mdlint_many"] = real_one, real_many
        expect("rank --set over three records runs the linter once over them before and once after, never a run a file",
               rc == 0 and set_calls == [3, 3])
        expect("ref adding two ideas writes the record and both ideas in one lint before and one after", rc2 == 0 and calls12 == [3, 3])
        expect("under the stand-in no process is started and no violation is reported", _MDLINT_STATS[0] == started12)
        # a violation moved from one record of a write to another is new to the second, as when each was written alone
        (r12 / "fakelint.py").write_text(
            "import sys\n"
            "bad = [f for f in sys.argv[1:] if '\\nrank: 1\\n' in open(f, encoding='utf-8').read()]\n"
            "for f in bad:\n"
            "    print(f + ':13 MD013/line-length too long')\n"
            "sys.exit(1 if bad else 0)\n", encoding="utf-8")
        real_cmd = mdlint_cmd
        globals()["mdlint_cmd"] = lambda cfg: [sys.executable, str(r12 / "fakelint.py")]
        _MDLINT_STANDIN[0] = False  # a linter of the case's own runs, not the stand-in
        try:
            tree12 = lambda: {x: x.read_text(encoding="utf-8") for x in sorted((r12 / "records").rglob("*.md"))}
            dispatched(c12, ["rank", "--set", "idea-0001", "idea-0002", "idea-0003"], today=today, as_json=True, quiet=True)
            before12 = tree12()
            rc3, p3 = dispatched(c12, ["rank", "--set", "idea-0002", "idea-0001", "idea-0003"], today=today, as_json=True, quiet=True)
        finally:
            globals()["mdlint_cmd"] = real_cmd
            _MDLINT_STANDIN[0] = True
        expect("planted: a ranking that moves a violation from one record to another is refused, every record left as it was",
               rc3 == 1 and "idea-0002-" in p3["problems"][0]["msg"] and "MD013" in p3["problems"][0]["msg"] and tree12() == before12)
    # the reports of whatsnext and freeze: the frame the script prints, a statuses computed against the base, a mark for the agent's lines
    with tempfile.TemporaryDirectory() as t13:
        r13 = Path(t13)
        do_init(r13, build_parser().parse_args(["init", "--log", "LOG.md"]))
        c13 = Config(r13)
        d_old, d_new = "2026-12-01", "2026-12-05"
        txt13 = lambda argv, day=d_new, c=None: text_of(c or c13, argv, day=day)
        js13 = lambda argv, day=d_new, c=None: dispatched(c or c13, argv, today=day, as_json=True, quiet=True)
        if not shutil.which("git"):
            if os.environ.get("CI"):
                expect("git is on PATH in CI, where the reports' comparison is tested", False)
            else:
                print("  --  the reports' comparison not tested: no git on PATH")
        else:
            (r13 / "LOG.md").write_text((r13 / "LOG.md").read_text(encoding="utf-8").replace(
                (r13 / "LOG.md").read_text(encoding="utf-8").split("\n")[2][3:13], d_old), encoding="utf-8")
            (r13 / "ev.md").write_text("# Ev\n\n| ID | Claim |\n|---|---|\n| EV-1 | the bound holds |\n| EV-2 | the bound is sharp |\n| EV-3 | the bound is tight |\n", encoding="utf-8")
            empty = txt13(["report", "whatsnext"], c=c13)
            expect("whatsnext's report in a project with no commit says which comparison it did not make, exits 0, and prints every section, an empty one as one short line",
                   "Not compared: git is absent, or" in empty and "- Inbox: empty" in empty and "- Due: none" in empty
                   and "- Passed over at the refill: none" in empty and "No ranked card stands outside a hand." in empty
                   and "**Owner's hand: 0 held**" in empty and "Owner's deck: empty" in empty and empty.rstrip().endswith("Work the hand."))
            gitc = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false"]
            git13 = lambda *argv: subprocess.run(gitc + list(argv), cwd=r13, capture_output=True, text=True).stdout.strip()
            git13("init", "-q")
            p13 = js13(["report", "freeze"])[1]
            expect("freeze's report with no committed log entry prints the present state and says why nothing was compared",
                   not p13["compared"] and "has never been committed" in p13["not_compared"] and p13["base"] is None)
            expect("whatsnext's report in a repository with no commit says so, as HEAD names none",
                   "no commit yet" in js13(["report", "whatsnext"])[1]["not_compared"])
            expect("a report that compared nothing prints `Not compared.` under the files' heading and holds no `Compared with` line, no base note",
                   "## Files changed outside the records\n\nNot compared.\n" in txt13(["report", "freeze"]) and p13["files"] == []
                   and "Compared with" not in txt13(["report", "whatsnext"]) and js13(["report", "whatsnext"])[1]["base_note"] is None
                   and js13(["report", "whatsnext"])[1]["uncommitted_entries"] == [])
            q1 = js13(["question", "Does every A have the property B?"], d_old)[1]["created"][0]
            t_ = {}
            for k, title in (("hold", "Write up the table of cases"), ("ret", "Send the note to the list"), ("pas", "Refresh the pins"),
                             ("fresh", "Read the three surveys on C"), ("done", "Draft the budget overrides rule"), ("blk", "Archive the old pilot notes"),
                             ("same", "Check the lockfile"), ("due", "Reply to the reviewer"), ("rm", "Retire the stale list")):
                t_[k] = js13(["task", title] + (["--due", "2026-12-07", "--for", "owner"] if k == "due" else []), d_old)[1]["created"][0]
            q2, q3 = (js13(["question", t], d_old)[1]["created"][0] for t in ("Is the bound sharp at rank two?", "Which solver is fastest?"))
            order = [q1, t_["hold"], t_["ret"], q2, t_["pas"], t_["fresh"], t_["done"], q3, t_["blk"], t_["same"], t_["due"]]
            js13(["rank", "--set"] + order, d_old)
            js13(["draw", t_["hold"], "--owner", "agent"], "2026-11-28")
            js13(["draw", q1, t_["ret"], t_["pas"], "--owner", "agent"], d_old)
            stood13 = [js13(["finding", f"Stood {n}", "--evidence", "stated:ev.md#EV-1"], d_old)[1]["created"][0] for n in range(12)]
            q4 = js13(["question", "Is the bound shown by a probe?"], d_old)[1]["created"][0]
            xs = {k: js13(["finding", f"Held {k}", "--evidence", "stated:ev.md#EV-1"] + (["--evidence", "stated:ev.md#EV-2"] if k == "ret" else []), d_old)[1]["created"][0]
                  for k in ("add", "ret", "note", "rm")}
            (r13 / "e1.md").write_text(f"## {d_old} — set up\n\n**State.** Set up; next is {q1}.\n\n- Named {q1}, {t_['hold']}.\n", encoding="utf-8")
            js13(["log", "add", str(r13 / "e1.md")], d_old)
            git13("add", "-A"); git13("commit", "-q", "-m", "set up")
            base13 = git13("rev-parse", "HEAD")
            # the session: an answer by a new finding, a task returned and one passed with notes, a task done, one parked and one blocked, new cards, rank moves
            fin = js13(["finding", "Every A has the property B", "--evidence", "stated:ev.md#EV-1", "--answers", q1])[1]["created"][0]
            (r13 / "n.md").write_text("Rewrote the table and found a gap in row three.\n", encoding="utf-8")
            js13(["note", t_["hold"], "--body", str(r13 / "n.md")])
            js13(["return", t_["ret"], "--note", "Nothing is under way on it. The table comes first."])
            js13(["pass", t_["pas"], "--to", "owner", "--note", "The send is the owner's. Nothing else remains."])
            js13(["draw", t_["fresh"], t_["done"], "--owner", "agent"])
            (r13 / "res.md").write_text("Written and checked.\n", encoding="utf-8")
            js13(["make", t_["done"], "--resolution", str(r13 / "res.md")])
            js13(["park", q2, "--reason", "set down until the table is done", "--revival", "when the table is complete"])
            js13(["block", t_["blk"], "--on", q3, "--reason", "the solver comes first"])
            fresh = js13(["task", "Check the pins"])[1]["created"][0]
            js13(["rank", t_["fresh"], "1", "--insert"])
            js13(["rank", fresh, "4", "--insert"])
            with (r13 / "INBOX.md").open("a", encoding="utf-8") as f:
                f.write("- Carry the pilot item to the kit session\n- Which solver next?\n")
            (r13 / "e2.md").write_text(f"## {d_new} — the table\n\n**State.** Rewritten; next is {t_['fresh']}.\n\n- Named {q1}.\n", encoding="utf-8")
            js13(["log", "add", str(r13 / "e2.md")])
            rc, fz = js13(["report", "freeze"])
            by = {x["id"]: x for x in fz["cards"]}
            expect("freeze's report compares the records with the commit of the log's newest committed entry and lists each word as was → now",
                   rc == 0 and fz["compared"] and fz["base"] == base13 and by[q1]["change"] == "held → answered"
                   and by[t_["done"]]["change"] == "ready → done" and by[t_["hold"]]["change"] == "held → held"
                   and by[t_["fresh"]]["change"] == "ready → held" and by[t_["ret"]]["change"] == "held → returned"
                   and by[t_["pas"]]["change"] == "held → passed" and by[q2]["change"] == "ready → parked"
                   and by[t_["blk"]]["change"] == "ready → blocked" and by[fin]["change"] == "new" and by[fresh]["change"] == "new, rank 4")
            unranked = js13(["task", "An unranked one"])[1]["created"][0]
            fz = js13(["report", "freeze"])[1]
            by = {x["id"]: x for x in fz["cards"]}
            groups = [x["group"] for x in fz["cards"]]
            expect("a new card unranked reads `new, unranked`, and the table lists closed cards first, then held, returned, new and the rest",
                   by[unranked]["change"] == "new, unranked" and groups == sorted(groups) and fz["cards"][0]["id"] == q1
                   and {x["id"] for x in fz["cards"] if x["group"] == 3} == {fin, fresh, unranked}
                   and not {t_["same"], t_["due"]} & set(by))
            expect("a card whose only change is its rank is left out of the freeze's table, and a title is the record's, whole",
                   t_["same"] not in by and by[q1]["title"] == "Does every A have the property B?")
            expect("the clause is the first sentence of the note the transition wrote, or the reason, or what it closed by, or `minted`; none invented",
                   by[t_["ret"]]["clause"] == "Nothing is under way on it" and by[t_["pas"]]["clause"] == "The send is the owner's"
                   and by[t_["hold"]]["clause"] == "Rewrote the table and found a gap in row three" and by[t_["done"]]["clause"] == "Written and checked"
                   and by[q1]["clause"] == f"answered by `{fin}`" and by[q2]["clause"] == "set down until the table is done"
                   and by[t_["blk"]]["clause"] == "the solver comes first" and by[fin]["clause"] == "minted" and by[t_["fresh"]]["clause"] == "drawn into the hand")
            ftxt = txt13(["report", "freeze"])
            expect("freeze's text opens with the agent's lead, lists the sections in order, the checklist as `flow state --check` lists it, and marks each line of the agent's",
                   ftxt.startswith("AGENT: ") and [l for l in ftxt.split("\n") if l.startswith("## ")] == [
                       "## Cards since the last freeze", "## Files changed outside the records", "## Needs you", "## Also done", "## Checklist",
                       "## Next session starts with"]
                   and all(f"- {s}: AGENT: " in ftxt for s in SESSION_STEPS) and f"| `{q1}` | Does every A have the property B? | held → answered |" in ftxt
                   and "(the inbox: 2 items)" in ftxt and js13(["report", "freeze"])[1]["checklist"] == list(SESSION_STEPS))
            fz = js13(["report", "freeze"])[1]
            fx = {x["path"]: x for x in fz["files"]}
            sect = ftxt.split("## Files changed outside the records\n\n")[1].split("\n\n")[0].split("\n")
            expect("freeze's report lists the files changed outside the records with their lines, a tracked file's from the diff and an untracked one's from its "
                   "count, sorted by path; the records, the index and the log are not listed; under --json a key `files`",
                   fx["INBOX.md"] == {"path": "INBOX.md", "added": 2, "removed": 0} and fx["n.md"] == {"path": "n.md", "added": 1, "removed": 0}
                   and fx["e2.md"]["added"] == 5 and [x["path"] for x in fz["files"]] == sorted(fx)
                   and "- `INBOX.md` (+2 −0)" in sect and "- `n.md` (+1 −0)" in sect
                   and not any(x["path"].startswith("records/") or x["path"] == "LOG.md" for x in fz["files"]) and not any("LOG.md" in l for l in sect))
            (r13 / "blob.bin").write_bytes(b"\0\1\2\3")
            fz = js13(["report", "freeze"])[1]
            expect("a binary file is listed as binary, `added` and `removed` null under --json",
                   "- `blob.bin` (binary)" in txt13(["report", "freeze"]) and {x["path"]: x for x in fz["files"]}["blob.bin"] == {"path": "blob.bin", "added": None, "removed": None})
            (r13 / "blob.bin").unlink()
            (r13 / "bulk").mkdir()
            for n in range(22):
                (r13 / "bulk" / f"f{n:02d}.txt").write_text("x\n", encoding="utf-8")
            bulk_n = len(js13(["report", "freeze"])[1]["files"])
            btxt = txt13(["report", "freeze"]).split("## Files changed outside the records\n\n")[1].split("\n\n")[0].split("\n")
            expect("more than twenty files print twenty and `and N more`, while --json holds every file",
                   len(btxt) == 21 and btxt[-1] == f"- and {bulk_n - 20} more" and bulk_n >= 22
                   and sum(1 for x in js13(["report", "freeze"])[1]["files"] if x["path"].startswith("bulk/")) == 22)
            for f in (r13 / "bulk").iterdir():
                f.unlink()
            (r13 / "bulk").rmdir()
            gone = js13(["task", "Duplicate of another"])[1]["created"][0]
            js13(["remove", gone, "--reason", "duplicate of another. Nothing was started."])
            js13(["remove", t_["rm"], "--reason", "the list is stale. Nothing was started."])
            odd = js13(["task", "Pipe | tick `x` star *y*"])[1]["created"][0]
            fz = js13(["report", "freeze"])[1]
            byg = {x["id"]: x for x in fz["cards"]}
            expect("a title holding a pipe, a backtick and a star stays whole in the table, the pipe escaped, the row as many cells as the head",
                   f"| `{odd}` | Pipe \\| tick `x` star *y* | new, unranked |" in txt13(["report", "freeze"]) and byg[odd]["title"] == "Pipe | tick `x` star *y*")
            expect("a card closed with a reason and no note (removed, aborted, wrong, impossible) has the reason's first sentence as its clause, not a place for the agent",
                   byg[t_["rm"]]["change"] == "ready → removed" and byg[t_["rm"]]["clause"] == "the list is stale")
            expect("a record new since the base has `minted` as its clause, a removal's reason notwithstanding",
                   byg[gone]["change"] == "new, removed" and byg[gone]["clause"] == "minted")
            fin2 = js13(["finding", "Every B has the property A", "--evidence", "stated:ev.md#EV-1"])[1]["created"][0]
            (r13 / "cc.md").write_text("Opened the table and read row one.\n", encoding="utf-8")
            js13(["crosscheck", fin2, "--by", "a fresh second reader (one cold read), corrected: two", "--body", str(r13 / "cc.md")])
            fz = js13(["report", "freeze"])[1]
            byf = {x["id"]: x for x in fz["cards"]}
            expect("planted: a finding minted and then read by `flow crosscheck` in the session reads `minted`, not the reader's words, in the table",
                   byf[fin2]["clause"] == "minted" and f"| `{fin2}` | Every B has the property A | new | minted |" in txt13(["report", "freeze"]))
            expect("the freeze's checklist ends with the line that lets the clean items share one line",
                   [l for l in txt13(["report", "freeze"]).split("\n") if "clean items" in l] == ["AGENT: the clean items may share one line"])
            for i in stood13[:8]:
                js13(["set", i, "value", "high", "--note", "judged"])
            fz = js13(["report", "freeze"])[1]
            ftxt = txt13(["report", "freeze"])
            expect("findings that stood at the base and changed, ten or fewer, are a row each, with finding_groups under --json",
                   all(f"| `{i}` | Stood {n} |" in ftxt for n, i in enumerate(stood13[:8])) and "findings |" not in ftxt and "freeze --all`" not in ftxt
                   and fz["finding_groups"] == [{"kind": "value changed", "count": 8, "ids": stood13[:8]}])
            for i in stood13[8:10]:
                js13(["set", i, "value", "high", "--note", "judged"])
            ftxt = txt13(["report", "freeze"])
            expect("exactly ten findings that stood at the base and changed are a row each, none grouped",
                   all(f"| `{i}` |" in ftxt for i in stood13[:10]) and "findings |" not in ftxt and "freeze --all`" not in ftxt)
            js13(["set", stood13[10], "value", "high", "--note", "judged"])
            ftxt = txt13(["report", "freeze"])
            expect("the eleventh is the first to group them, a row a kind and no row of a finding that stood",
                   "| 11 findings | value changed | standing → standing |  |" in ftxt and not any(f"| `{i}` |" in ftxt for i in stood13[:11]))
            for n, i in enumerate(stood13[8:11]):
                js13(["set", i, "value", "high", "--note", "judged"])
                js13(["set", i, "title", f"Stood again {n}", "--note", "reworded"])
            js13(["remove", stood13[11], "--reason", "no longer wanted"])
            fz = js13(["report", "freeze"])[1]
            ftxt = txt13(["report", "freeze"])
            expect("more than ten of them are one row a kind of change, the card's cell `N findings`, the clause empty, a line saying --all lists each",
                   "| 11 findings | value changed | standing → standing |  |" in ftxt and "| 3 findings | title or summary changed | standing → standing |  |" in ftxt
                   and "| 1 finding | removed | → removed |  |" in ftxt and "`flow report freeze --all` lists each." in ftxt
                   and not any(f"| `{i}` |" in ftxt for i in stood13) and f"| `{fin}` |" in ftxt and f"| `{fin2}` |" in ftxt)
            expect("under --json the rows are all there and finding_groups carries the kinds with counts and ids",
                   set(stood13) <= {x["id"] for x in fz["cards"]}
                   and {g["kind"]: (g["count"], g["ids"]) for g in fz["finding_groups"]} == {
                       "title or summary changed": (3, stood13[8:11]), "value changed": (11, stood13[:11]), "removed": (1, [stood13[11]])})
            allt = txt13(["report", "freeze", "--all"])
            expect("--all prints every finding's row and no grouped one",
                   all(f"| `{i}` |" in allt for i in stood13) and "findings |" not in allt and "finding |" not in allt and "lists each" not in allt)

            class Fields(dict):
                __getitem__ = dict.get
            base_f = Fields(evidence=["a"], exception=None, crosscheck=None, title="T", summary="S", value=None, state="standing")
            kind = lambda **kw: finding_changes(base_f, Fields({**base_f, **kw}))
            expect("each kind of change of a finding is computed from its fields at the base and now, one finding under each that applies, `other` for none named",
                   kind(evidence=["a", "b"]) == ["evidence added or swapped"] and kind(evidence=["b"]) == ["evidence added or swapped"]
                   and kind(evidence=[]) == ["evidence retired"] and kind(exception="x") == ["exception set"]
                   and finding_changes(Fields({**base_f, "evidence": ["a", "b"]}), Fields({**base_f, "evidence": ["a"]})) == ["evidence retired"]
                   and finding_changes(Fields({**base_f, "evidence": ["a", "b"]}), Fields({**base_f, "evidence": ["b", "c"]})) == ["evidence added or swapped"]
                   and finding_changes(Fields({**base_f, "evidence": ["a", "b"]}), Fields({**base_f, "evidence": ["b", "a"]})) == ["other"]
                   and finding_changes(Fields({**base_f, "exception": "x"}), base_f) == ["exception removed"] and kind(crosscheck={"by": "w"}) == ["crosscheck written"]
                   and finding_changes(Fields({**base_f, "crosscheck": {"by": "w"}}), base_f) == ["crosscheck cleared"]
                   and kind(summary="S2", value="high") == ["title or summary changed", "value changed"]
                   and kind(evidence=["b"], crosscheck={"by": "w"}, state="removed") == ["evidence added or swapped", "crosscheck written", "removed"]
                   and kind(tags=["x"]) == ["other"] and finding_changes(base_f, None) == ["removed"])

            # an impossible question and a removed finding read their own clause; a retire and an addition are named
            js13(["impossible", q4, "--by", fin])
            js13(["set", xs["note"], "value", "high", "--note", "judged"])
            js13(["remove", xs["note"], "--reason", "The probe was wrong. Second sentence."])
            js13(["remove", xs["rm"], "--reason", "The probe was wrong. Second sentence."])
            js13(["evidence", xs["add"], "stated:ev.md#EV-3"])
            js13(["evidence", xs["ret"], "--retire", "stated:ev.md#EV-2", "--reason", "The probe b repeats a. It adds nothing."])
            fz = js13(["report", "freeze"])[1]
            byx = {x["id"]: x["clause"] for x in fz["cards"]}
            expect("a question shown impossible by a finding reads `shown impossible by` the finding, and a removed finding the first sentence of its reason",
                   byx[q4] == f"shown impossible by `{fin}`" and byx[xs["rm"]] == "The probe was wrong")
            expect("planted: a finding that took a dated note and was then removed reads the reason, not the note",
                   byx[xs["note"]] == "The probe was wrong")
            expect("an item added to a finding that stood at the base is named in its clause, with no note written, and a retire reads its note",
                   byx[xs["add"]] == "evidence `stated:ev.md#EV-3` added"
                   and byx[xs["ret"]] == "evidence `stated:ev.md#EV-2` retired: The probe b repeats a")
            expect("the groups of the two evidence kinds come in the order the kinds are listed, the addition's first, each holding its finding",
                   [(g["kind"], g["ids"]) for g in fz["finding_groups"] if g["kind"].startswith("evidence")]
                   == [("evidence added or swapped", [xs["add"]]), ("evidence retired", [xs["ret"]])])
            js13(["evidence", xs["ret"], "stated:ev.md#EV-3"])
            fz = js13(["report", "freeze"])[1]
            byx = {x["id"]: x["clause"] for x in fz["cards"]}
            kinds13 = {g["kind"]: g["ids"] for g in fz["finding_groups"]}
            expect("after a retire and an addition in one session the clause holds the retire's note, then the addition, joined with `; `, and the finding is under the addition's kind alone",
                   byx[xs["ret"]] == "evidence `stated:ev.md#EV-2` retired: The probe b repeats a; evidence `stated:ev.md#EV-3` added"
                   and kinds13["evidence added or swapped"] == [xs["add"], xs["ret"]] and "evidence retired" not in kinds13 and "evidence changed" not in kinds13)
            xtxt = txt13(["report", "freeze", "--all"])
            expect("the text's row of a finding with an item added and no note reads the addition",
                   f"| `{xs['add']}` | Held add | standing → standing | evidence `stated:ev.md#EV-3` added |" in xtxt)
            js13(["evidence", xs["add"], "--retire", "stated:ev.md#EV-3", "--reason", "A swap undone."])
            js13(["evidence", xs["add"], "--replace", "stated:ev.md#EV-1", "stated:ev.md#EV-2"])
            fz = js13(["report", "freeze"])[1]
            byx = {x["id"]: x["clause"] for x in fz["cards"]}
            expect("an item swapped in by --replace is named by the replace's note, so the report adds no `added` clause for it",
                   "added" not in (byx[xs["add"]] or "") and "replaced by" in (byx[xs["add"]] or ""))

            expect("the freeze's text says which commit it compares with, so a run after the commit is not read as a freeze with no change",
                   f"Compared with `{base13[:7]}`, the commit of the log's entry of {d_old}, no freeze being marked yet." in ftxt)
            # whatsnext: HEAD is the base, so the session's changes are uncommitted
            rc, wn = js13(["report", "whatsnext"])
            hand = {c["id"]: c["status"] for h in wn["hands"] for c in h["cards"]}
            expect("whatsnext's report compares with HEAD: a card drawn since reads `drawn now`, one held at HEAD `held since DATE (N days)`, each with its rank",
                   rc == 0 and wn["base"] == git13("rev-parse", "HEAD") and hand[t_["fresh"]] == "drawn now, rank 1"
                   and hand[t_["hold"]] == "held since 2026-11-28 (7 days), rank 2")
            wtxt = txt13(["report", "whatsnext"])
            day13 = git13("log", "-n", "1", "--format=%cs")
            expect("whatsnext's report says what it compared with after the lead line; one entry of today that no commit has adds no sentence",
                   f"Compared with `{base13[:7]}`, `HEAD`, the commit of {day13}.\n" in wtxt and wtxt.index("AGENT: the lead line") < wtxt.index("Compared with")
                   and "no commit has" not in wtxt and wn["base_note"] is None and wn["uncommitted_entries"] == [{"date": d_new, "headline": "the table"}])
            wlater = txt13(["report", "whatsnext"], day="2026-12-06")
            expect("one entry no commit has, dated before today, adds the sentence naming it, its day, and what the statuses include; under --json base_note and uncommitted_entries",
                   f"The log holds 1 entry no commit has, of {d_new}: the statuses below include what their sessions changed.\n" in wlater
                   and js13(["report", "whatsnext"], "2026-12-06")[1]["base_note"] == f"The log holds 1 entry no commit has, of {d_new}: the statuses below include what their sessions changed."
                   and js13(["report", "whatsnext"], "2026-12-06")[1]["uncommitted_entries"] == [{"date": d_new, "headline": "the table"}])
            log13 = (r13 / "LOG.md").read_text(encoding="utf-8")
            (r13 / "e3.md").write_text(f"## {d_new} — a second session\n\n**State.** Again.\n", encoding="utf-8")
            js13(["log", "add", str(r13 / "e3.md")])
            expect("two entries of today no commit has add the sentence too, with the day once",
                   f"The log holds 2 entries no commit has, of {d_new}: the statuses below include what their sessions changed.\n" in txt13(["report", "whatsnext"]))
            (r13 / "LOG.md").write_text(log13, encoding="utf-8")
            (r13 / "e3.md").unlink()
            left = {x["id"]: x for x in wn["left_the_hand"]}
            expect("under the agent's hand a table lists the cards that left it, where each went and why (the note's first sentence): a closed card by its state, a returned and a passed card",
                   left[q1]["went"] == "answered" and left[t_["ret"]]["went"] == "returned" and left[t_["ret"]]["why"] == "Nothing is under way on it"
                   and left[t_["pas"]]["went"] == "passed to owner" and "Left the hand since the base:" in wtxt)
            allnext = {x["id"]: x["change"] for x in js13(["report", "whatsnext", "--top", "20"])[1]["next"]}
            expect("Next by rank compares each rank with its rank at the base: down from, up from, unchanged, new",
                   allnext[fresh] == "new" and allnext[t_["ret"]] == "unchanged" and allnext[q2] == "down from 4"
                   and allnext[q3] == "up from 8" and allnext[t_["same"]] == "up from 10")
            expect("a deck's card that arrived since the base reads `passed now`, and the owner's deck's status is completed by the agent, marked",
                   any(c["id"] == t_["pas"] and c["status"].startswith("passed now") for d in wn["decks"] for c in d["cards"])
                   and f"AGENT: complete each status above" in wtxt)
            two = js13(["report", "whatsnext", "--top", "2"])[1]
            expect("--top N lists N cards of `Next by rank` and counts the rest in one line",
                   len(two["next"]) == 2 and two["next_rest_count"] == len(allnext) - 2 and f"{len(allnext) - 2} more ranked cards" in txt13(["report", "whatsnext", "--top", "2"]))
            rc, bad = js13(["report", "whatsnext", "--top", "0"])
            expect("planted: --top 0 is refused", rc == 1 and "--top 0" in bad["problems"][0]["msg"])
            expect("Watching prints the ranked cards the refill passes over with why, and the due dates; the agent's two lines are marked",
                   f"`{q2}`, parked" in wtxt and f"`{t_['blk']}`, blocked on `{q3}`" in wtxt and f"`{t_['due']}` Reply to the reviewer, 2026-12-07 (in 2 days)" in wtxt
                   and wtxt.count("- AGENT: ") == 2)
            expect("Housekeeping prints the inbox's count and whether the log's top entry was added since the base, the checks left to the agent",
                   "- Inbox: 2 items" in wtxt and "- Log entry: added (top entry: " in wtxt and "- Checks: AGENT: " in wtxt)
            expect("every line the script leaves to the agent opens with or holds the one mark, and none holds prose in its place",
                   wtxt.startswith("AGENT: ") and "**Needs you:** AGENT: " in wtxt and wn["mark"] == "AGENT:" and "lead" in wn["agent"])
            # --since REV
            git13("add", "-A"); git13("commit", "-q", "-m", "the session")
            rc, same = js13(["report", "whatsnext"])
            expect("with the session committed, HEAD is the base and nothing since it is a draw, a pass or a new card",
                   rc == 0 and all("drawn now" not in c["status"] for h in same["hands"] for c in h["cards"]) and same["left_the_hand"] == [])
            expect("run after the session's commit, the freeze's report names the new base and says no card changed since it",
                   f"No card changed since `{git13('rev-parse', 'HEAD')[:7]}`." in txt13(["report", "freeze"]))
            rc, since = js13(["report", "whatsnext", "--since", base13])
            hs = {c["id"]: c["status"] for h in since["hands"] for c in h["cards"]}
            expect("--since REV compares with that commit, as the freeze's base does", rc == 0 and since["base"] == base13 and hs[t_["fresh"]] == "drawn now, rank 1"
                   and js13(["report", "freeze", "--since", base13])[1]["base"] == base13)
            expect("--since REV is named in the `Compared with` line in its own form",
                   f"Compared with `{base13[:7]}` (`--since {base13}`).\n" in txt13(["report", "whatsnext", "--since", base13]))
            expect("run after the session's commit, the freeze's report lists no file outside the records",
                   f"No file outside the records changed since `{git13('rev-parse', 'HEAD')[:7]}`." in txt13(["report", "freeze"])
                   and js13(["report", "freeze"])[1]["files"] == [])
            rc, nope = js13(["report", "freeze", "--since", "no-such-rev"])
            expect("planted: --since a commit that does not exist is refused", rc == 1 and "no such commit" in nope["problems"][0]["msg"])
            # the tree without git: the present state, and the comparison said not made, nothing refused
            with tempfile.TemporaryDirectory() as t14:
                r14 = Path(t14)
                shutil.copytree(r13, r14, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
                c14 = Config(r14)
                rc, ng = js13(["report", "freeze"], c=c14)
                rc2, ng2 = js13(["report", "whatsnext"], c=c14)
                expect("without git, both reports print the present state, name the comparison they did not make, and refuse nothing",
                       rc == 0 and rc2 == 0 and not ng["compared"] and not ng2["compared"] and "not in a work tree" in ng["not_compared"]
                       and "Not compared:" in txt13(["report", "whatsnext"], c=c14) and "Not compared:" in txt13(["report", "freeze"], c=c14)
                       and {c["id"] for c in ng["cards"]} == {t_["hold"], t_["fresh"]}
                       and any(c["status"].startswith("held since") for h in ng2["hands"] for c in h["cards"]))
            expect("a report writes nothing: the tree is as it was", git13("status", "--porcelain") == "")
    # the freeze's mark: the report's base is the previous freeze, read from the commits and not from the tree
    with tempfile.TemporaryDirectory() as t16:
        r16 = Path(t16)
        do_init(r16, build_parser().parse_args(["init", "--log", "LOG.md"]))
        c16 = Config(r16)
        d0, d1, d2, d3 = "2026-11-20", "2026-12-01", "2026-12-05", "2026-12-08"
        js16 = lambda argv, day=d2: dispatched(c16, argv, today=day, as_json=True, quiet=True)
        txt16 = lambda argv, day=d2: text_of(c16, argv, day=day)
        if not shutil.which("git"):
            if os.environ.get("CI"):
                expect("git is on PATH in CI, where the freeze's mark is tested", False)
            else:
                print("  --  the freeze's mark not tested: no git on PATH")
        else:
            gitc = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false"]
            git16 = lambda *argv: subprocess.run(gitc + list(argv), cwd=r16, capture_output=True, text=True).stdout.strip()
            commit16 = lambda msg: (git16("add", "-A"), git16("commit", "-q", "--no-verify", "-m", msg), git16("rev-parse", "HEAD"))[2]
            put16 = lambda day, head, state, *more: ((r16 / "e.md").write_text(f"## {day} — {head}\n\n**State.** {state}\n" + "".join(f"\n{m}\n" for m in more),
                                                     encoding="utf-8"), js16(["log", "add", str(r16 / "e.md")] + (["--freeze"] if head.endswith("(frozen)") else []), day))
            log16 = r16 / "LOG.md"
            git16("init", "-q")
            log16.write_text("# Log\n", encoding="utf-8")
            q = js16(["question", "Does every A have the property B?"], d0)[1]["created"][0]
            js16(["wrong", q, "--reason", "the question was ill posed. Nothing was read."], d0)
            t0 = js16(["task", "Write up the table of cases"], d0)[1]["created"][0]
            q2 = js16(["question", "Is B bounded?"], d0)[1]["created"][0]
            js16(["wrong", q2, "--reason", "the question was ill posed. Nothing was read."], d0)
            t0b = js16(["task", "Check the bound"], d0)[1]["created"][0]
            js16(["draw", t0b, "--owner", "agent"], d0)
            put16(d0, "set up", f"Set up; {q} and {t0} are named.")
            c0 = commit16("set up")
            # a log with no mark takes today's base, and says so
            t1 = js16(["task", "Check the lockfile"], d1)[1]["created"][0]
            rc, fz = js16(["report", "freeze"], d1)
            expect("a log with no Freeze paragraph takes today's base, the commit of its newest committed entry, and the report says so",
                   rc == 0 and fz["base"] == c0 and {x["id"] for x in fz["cards"]} == {t1}
                   and f"Compared with `{c0[:7]}`, the commit of the log's entry of {d0}, no freeze being marked yet." in txt16(["report", "freeze"], d1)
                   and "the log holds no Freeze paragraph" in txt16(["state"], d1))
            expect("the same report adds, after its `Compared with` line, one line on the base until a Freeze paragraph is committed, and `--json` carries it",
                   f"no freeze being marked yet.\n{UNMARKED_BASE_NOTE}\n" in txt16(["report", "freeze"], d1) and fz["base_note"] == UNMARKED_BASE_NOTE
                   and js16(["report", "freeze", "--since", c0], d1)[1]["base_note"] is None
                   and UNMARKED_BASE_NOTE not in txt16(["report", "freeze", "--since", c0], d1))
            # `flow log add --freeze` writes the paragraph, once
            put16(d1, "frozen (frozen)", f"Frozen; {t1} is named.")
            marked = log16.read_text(encoding="utf-8")
            expect("`flow log add --freeze` adds `**Freeze.** TODAY.` as the last paragraph of the entry, above the next entry",
                   f"named.\n\n**Freeze.** {d1}.\n\n## {d0} — set up" in marked and marked.count("**Freeze.**") == 1)
            put16(d1, "again (frozen)", "Frozen again.", f"**Freeze.** {d1}. The gates passed.")
            again = log16.read_text(encoding="utf-8")
            expect("`--freeze` adds no second paragraph where the entry holds one, and keeps what that paragraph says",
                   again.count("**Freeze.**") == 2 and f"**Freeze.** {d1}.\nThe gates passed." in again)
            log16.write_text(marked, encoding="utf-8")
            f1 = commit16("freeze one")
            # a question closed at the base, reopened and then removed in the session: the removal's reason is the clause
            js16(["reopen", q, "--reason", "the proof had a gap"])
            js16(["remove", q, "--reason", "duplicate of another. Nothing was started."])
            js16(["reopen", q2, "--reason", "the proof had a gap"])
            js16(["park", q2, "--reason", "waits for the reviewer. Nothing was read.", "--revival", "on the owner's word", "--tag", "revival-owner"])
            js16(["return", t0b, "--note", "back in the deck. Nothing was read."])
            js16(["draw", t0b, "--owner", "agent"])
            t2 = js16(["task", "Draft the budget overrides rule"])[1]["created"][0]
            put16(d2, "mid-session", f"Under way; {t2} is drafted.")
            m = commit16("mid-session")
            t3 = js16(["task", "Reply to the reviewer"])[1]["created"][0]
            rc, p = js16(["state", "--check"])
            expect("planted: a top entry dated today and holding no Freeze paragraph fails `flow state --check`, with the line to add",
                   rc == 1 and sum("holds no Freeze paragraph" in x["msg"] for x in p["problems"]) == 1
                   and f"`**Freeze.** {d2}.`" in p["problems"][0]["msg"] and "flow log add FILE --freeze" in p["problems"][0]["msg"])
            rc, fz = js16(["report", "freeze"])
            by = {x["id"]: x for x in fz["cards"]}
            expect("an entry committed mid-session without the paragraph leaves the report's base at the freeze before: the session's cards are all listed",
                   rc == 0 and fz["base"] == f1 != m and {t2, t3} <= set(by) and by[t2]["change"] == "new, unranked"
                   and f"Compared with `{f1[:7]}`, the freeze of {d1}." in txt16(["report", "freeze"])
                   and UNMARKED_BASE_NOTE not in txt16(["report", "freeze"]) and js16(["report", "freeze"])[1]["base_note"] is None)
            expect("a card reopened and then removed in one session reads the removal's reason, not the reopening's note",
                   by[q]["change"] == "wrong → removed" and by[q]["clause"] == "duplicate of another")
            expect("a card reopened and then parked reads the park's reason, a card returned and drawn again the draw",
                   by[q2]["clause"] == "waits for the reviewer" and by[t0b]["clause"] == "drawn into the hand")
            p = js16(["touched"])[1]
            expect("`flow touched` keeps its base, the commit of the newest committed entry, and lists what changed since it",
                   f"since {m[:12]}, the commit of the log's entry of {d2}" in p["base"] and [x["id"] for x in p["touched"]] == [t3])
            # the entry extended with the paragraph at the freeze: in the tree and in no commit, it is this freeze's own and no base
            log16.write_text(log16.read_text(encoding="utf-8").replace(f"\n\n## {d1} — frozen", f"\n\n**Freeze.** {d2}. {t3} is named.\n\n## {d1} — frozen", 1), encoding="utf-8")
            rc, p = js16(["state", "--check"])
            expect("the entry extended with the paragraph passes `flow state --check`", rc == 0 and not p["problems"])
            kept = log16.read_text(encoding="utf-8")
            log16.write_text(kept.replace(f"**Freeze.** {d2}. {t3} is named.", f"**Freeze.**\n{d2}. {t3} is named."), encoding="utf-8")
            rc, p = js16(["state", "--check"])
            expect("a Freeze paragraph whose label stands alone on its line and whose day opens the next passes `flow state --check`",
                   rc == 0 and not p["problems"])
            ls_split = ["## 2026-03-02 — x", "", "**State.** s.", "", "**Freeze.** ", "2026-03-02. Gates.", "", "**Freeze.**", "2026-03-03."]
            expect("freeze_day reads the split mark, trailing blanks allowed, as the first paragraph opening with the label and a day",
                   freeze_day(ls_split, 0, 6) == "2026-03-02" and freeze_day(ls_split, 0, len(ls_split)) == "2026-03-02"
                   and newest_freeze(["\n".join(ls_split)]) == ("2026-03-02", ls_split[0]))
            expect("a split mark needs a day on the next line, a paragraph of its own, and no code fence",
                   freeze_day(["## 2026-03-02 — x", "", "**Freeze.**", "", "2026-03-02."], 0, 5) is None
                   and freeze_day(["## 2026-03-02 — x", "", "**Freeze.**", "the day", "2026-03-02."], 0, 5) is None
                   and freeze_day(["## 2026-03-02 — x", "text", "**Freeze.**", "2026-03-02."], 0, 4) is None
                   and freeze_day(["## 2026-03-02 — x", "", "**Freeze.** now", "2026-03-02."], 0, 4) is None
                   and freeze_day(["## 2026-03-02 — x", "", "```", "**Freeze.**", "2026-03-02.", "```"], 0, 6) is None
                   and freeze_day(["## 2026-03-02 — x", "", "**Freeze.**", "2026-13-45."], 0, 4) is None)
            log16.write_text(kept, encoding="utf-8")
            put16(d1, "split (frozen)", "Frozen once more.", f"**Freeze.**\n{d1}. The gates passed.")
            expect("`--freeze` adds no second mark to a file holding the split one",
                   log16.read_text(encoding="utf-8").count("**Freeze.**") == marked.count("**Freeze.**") + 1)
            log16.write_text(kept, encoding="utf-8")
            expect("`flow state` prints the day of the newest Freeze paragraph on a line of its own after its first line",
                   txt16(["state"]).split("\n")[1] == f"LOG.md: the newest Freeze paragraph is of {d2}")
            fz = js16(["report", "freeze"])[1]
            expect("a Freeze paragraph in the tree and in no commit is not the base", fz["base"] == f1 and {t2, t3} <= {x["id"] for x in fz["cards"]})
            f2 = commit16("freeze two")
            fz = js16(["report", "freeze"])[1]
            expect("once committed, the paragraph's commit is the base, the report run after it lists no card and says which freeze",
                   fz["base"] == f2 and fz["cards"] == [] and f"Compared with `{f2[:7]}`, the freeze of {d2}." in txt16(["report", "freeze"]))
            # two freezes on one day, the same paragraph text in both entries: the newest one's commit is the base
            t5 = js16(["task", "Second pass"])[1]["created"][0]
            put16(d2, "again (frozen)", f"Frozen again; {t5} is named.")
            f2b = commit16("freeze two again")
            fz = js16(["report", "freeze"])[1]
            expect("the same paragraph text in two entries: the base is the commit of the newest entry's, not the first of that text",
                   fz["base"] == f2b != f2 and fz["cards"] == [])
            # the mark in an archive file: the entries archived, the newest committed Freeze paragraph read there, its first commit still the base
            put16(d3, "after", "A later entry.")
            commit16("a later entry")
            js16(["log", "archive", "--before", "2026-12-07"], d3)
            commit16("archive")
            expect("the archive files hold the entries moved, the log's own text none of the marks", "**Freeze.**" not in log16.read_text(encoding="utf-8")
                   and newest_freeze([log16.read_text(encoding="utf-8")]) is None and (r16 / "LOG-archive" / "2026-12.md").is_file())
            t4 = js16(["task", "Archive the old notes"], d3)[1]["created"][0]
            rc, fz = js16(["report", "freeze"], d3)
            expect("the mark is found in an archive file, and its first appearance, in the log before the move, is the base",
                   rc == 0 and fz["base"] == f2b and [x["id"] for x in fz["cards"]] == [t4]
                   and f"the freeze of {d2}." in txt16(["report", "freeze"], d3) and txt16(["state"], d3).split("\n")[1] == f"LOG.md: the newest Freeze paragraph is of {d2}")
            expect("`--since` stays a flag of the report", js16(["report", "freeze", "--since", c0], d3)[1]["base"] == c0)
            # the log renamed: the paragraph's first appearance is followed under the old name
            git16("mv", "LOG.md", "HIST.md")
            toml16 = r16 / "flow.toml"
            toml16.write_text(toml16.read_text(encoding="utf-8").replace('log = "LOG.md"', 'log = "HIST.md"'), encoding="utf-8")
            c16 = Config(r16)
            commit16("the log renamed")
            expect("a renamed log leaves the base at the commit where the paragraph first appeared, not the rename's",
                   js16(["report", "freeze"], d3)[1]["base"] == f2b)

    # `flow forms`: the forms' numbers, the plan of a dropped form, `[evidence] offered`
    with tempfile.TemporaryDirectory() as t15, tempfile.TemporaryDirectory() as out15:
        r15 = Path(t15)
        do_init(r15, build_parser().parse_args(["init"]))
        toml15 = (r15 / "flow.toml").read_text(encoding="utf-8")
        accepted15 = 'forms = ["reference", "stated"]'
        (r15 / "flow.toml").write_text(re.sub(r'^forms = .*$', accepted15, toml15, count=1, flags=re.M), encoding="utf-8")
        (r15 / "papers").mkdir()
        (r15 / "papers" / "notes.md").write_text("# Notes\n\n## Method\n\nThe text.\n", encoding="utf-8")
        c15 = Config(r15)
        say15 = lambda argv, c=None: dispatched(c or c15, argv, today=today, as_json=True, quiet=True)
        text15 = lambda argv: text_of(c15, argv).splitlines()
        mk15 = lambda argv: say15(argv)[1]["created"][0]
        tree15 = lambda: {str(x.relative_to(r15)): x.read_bytes() for x in sorted(r15.rglob("*")) if x.is_file()}
        st15, ref15, rv15 = "stated:papers/notes.md#method", "reference:https://example.org/rate", "peer-reviewed:smith2020"
        goal15 = mk15(["goal", "Know the rate"])
        q15 = mk15(["question", "What is the rate?", "--summary", "The rate of the thing.", "--serves", goal15])
        fa = mk15(["finding", "Rate by two forms", "--evidence", st15, ref15])
        fb = mk15(["finding", "Rate by the notes alone", "--evidence", st15, "--answers", q15])
        fc = mk15(["finding", "Rate by a link", "--evidence", ref15])
        fd = mk15(["finding", "Rate by a paper", "--evidence", rv15, "--exception", "The person directed it on 2026-12-01: the paper is not yet in the library."])
        fe = mk15(["finding", "Rate by a paper and the notes", "--evidence", rv15, st15, "--exception", "The person directed it on 2026-12-01."])
        fg = mk15(["finding", "Rate found false", "--evidence", st15, ref15])
        say15(["remove", fg, "--reason", "found false"])  # a removed finding is counted nowhere
        expect("init writes `offered` beside `forms`, the forms it writes, and a project's flow.toml with it is read",
               re.search(r'^offered = \["formal", "statistical", "peer-reviewed", "stated", "reference"\]$', toml15, re.M) and c15.offered == tuple(SHIPPED_FORMS)
               and say15(["check"])[0] == 0)
        rc, pl = say15(["forms"])
        by15 = {x["form"]: x for x in pl["forms"]}
        expect("flow forms: a line a form, the forms the flow knows first, whether in forms and offered, the findings carrying it and what they would keep",
               rc == 0 and [x["form"] for x in pl["forms"]] == [*SHIPPED_FORMS]
               and by15["stated"] == {"form": "stated", "accepted": True, "offered": True, "findings": 3, "keep": 1, "none": 2}
               and by15["reference"] == {"form": "reference", "accepted": True, "offered": True, "findings": 2, "keep": 1, "none": 1}
               and by15["statistical"]["findings"] == 0 and not by15["statistical"]["accepted"] and len(text15(["forms"])) == len(SHIPPED_FORMS))
        expect("for a form outside forms the counts are of the findings carrying it under an exception: a finding with an accepted form beside keeps it",
               by15["peer-reviewed"] == {"form": "peer-reviewed", "accepted": False, "offered": True, "findings": 2, "keep": 1, "none": 1}
               and "peer-reviewed: not in forms, offered; 2 standing finding(s) carry it under an exception; 1 would keep an item of another accepted form, 1 would be left with none"
               in text15(["forms"]))
        before15 = tree15()
        rc, pl = say15(["forms", "--drop", "stated"])
        expect("--drop lists the findings that keep an item of an accepted form with the items that would go, and those left with none with the question and what it serves",
               rc == 0 and pl["drop"] == ["stated"] and [(x["id"], x["items"]) for x in pl["kept"]] == [(fa, [st15])]
               and [(x["id"], x["items"]) for x in pl["left"]] == [(fb, [st15]), (fe, [st15])]
               and pl["left"][0]["answers"] == [{"id": q15, "title": "What is the rate?", "type": "question"}] and pl["left"][0]["serves"] == [{"id": goal15, "title": "Know the rate", "type": "goal"}]
               and pl["left"][1]["answers"] == [] and pl["plan"] == [{"id": fa, "old": st15, "reason": "the form stated is no longer accepted"}])
        lines15 = text15(["forms", "--drop", "stated"])
        expect("the text of --drop: the two groups, the second with each finding's question and goal",
               f"  {fa} \u2014 Rate by two forms: {st15}" in lines15 and f"    answers: {q15} \u2014 What is the rate?" in lines15
               and f"    serves: {goal15} \u2014 Know the rate" in lines15 and f"    answers: none" in lines15
               and "dropping stated: 1 finding(s) keep an item of an accepted form, 2 finding(s) are left with none" in lines15)
        expect("--drop of two forms together: a finding keeps what neither form covers; the dropped forms are read as one set",
               [x["id"] for x in say15(["forms", "--drop", "stated", "--drop", "reference"])[1]["kept"]] == []
               and sorted(x["id"] for x in say15(["forms", "--drop", "stated", "--drop", "reference"])[1]["left"]) == sorted([fa, fb, fc, fe]))
        plan15 = Path(out15) / "plan.jsonl"
        rc, pl = say15(["forms", "--drop", "stated", "--plan", str(plan15)])
        expect("--plan FILE writes the first group's rows for --retire-from and no row for the second group",
               rc == 0 and [json.loads(l) for l in plan15.read_text(encoding="utf-8").splitlines()]
               == [{"id": fa, "old": st15, "reason": "the form stated is no longer accepted"}] and fb not in plan15.read_text(encoding="utf-8"))
        expect("--plan - prints the rows to the standard output and nothing else",
               [json.loads(l) for l in text15(["forms", "--drop", "stated", "--plan", "-"])] == [{"id": fa, "old": st15, "reason": "the form stated is no longer accepted"}])
        expect("flow forms writes no file of the tree, with --drop or without; the plan file is the only file a run writes",
               before15 == tree15())
        for argv, why in ((["forms", "--drop", "peer-reviewed"], "no form of [evidence] forms"), (["forms", "--drop", "nonesuch"], "no form of [evidence] forms"),
                          (["forms", "--plan", str(Path(out15) / "x.jsonl")], "--plan writes the rows of --drop")):
            rc, pl = say15(argv)
            expect(f"planted: `flow {' '.join(argv[:3])}` is refused, saying why", rc == 1 and why in pl["problems"][0]["msg"] and before15 == tree15())
        bad15 = (r15 / "flow.toml").read_text(encoding="utf-8")
        (r15 / "flow.toml").write_text(bad15.replace('offered = [', 'offered = ["invented", ', 1), encoding="utf-8")
        rc, pl = say15(["check"], c=Config(r15))
        expect("planted: `flow check` fails an `offered` entry that is no form the flow knows, naming it",
               rc == 1 and any("[evidence] offered names 'invented'" in x["msg"] for x in pl["problems"]))
        (r15 / "flow.toml").write_text(re.sub(r'^offered = .*\n', '', bad15, flags=re.M), encoding="utf-8")
        c15 = Config(r15)
        expect("the doctor notes the absence of `offered` as it notes any key the current init writes, and `check` fails nothing for it",
               any(n["key"] == "[evidence] offered" for n in doctor_notes(c15)) and say15(["check"], c=c15)[0] == 0)
        # `flow doctor --fix` writes `[evidence] offered`: absent, as init writes it; lacking a form of `forms`, that form; a commented key, nothing
        absent15 = (r15 / "flow.toml").read_text(encoding="utf-8")
        own15 = re.sub(r'^forms = \[(.*)\]$', r'forms = [\1, "measured"]', absent15.replace("\n".join(offered_lines()) + "\n", "", 1), count=1, flags=re.M)
        (r15 / "flow.toml").write_text(own15, encoding="utf-8")
        c15 = Config(r15)
        note15 = [n for n in doctor_notes(c15) if n["key"] == "[evidence] offered"]
        expect("the doctor notes an absent `offered` with every form the flow knows, `forms`' own among them, and the fix that writes it",
               len(note15) == 1 and "measured" in note15[0]["default"] and "--fix" in note15[0]["fix"])
        rc, dj = say15(["doctor", "--fix"], c=c15)
        wrote15 = (r15 / "flow.toml").read_text(encoding="utf-8")
        i15 = wrote15.index("\noffered = ") + 1
        expect("`doctor --fix` writes an absent `offered` after `forms`, with init's comment and every form known, and nothing else of the file changes",
               dj["offered"] == {"state": "absent", "forms": ["formal", "statistical", "peer-reviewed", "stated", "reference", "measured"], "why": None}
               and wrote15[:i15].endswith("\n".join(offered_lines()) + "\n") and wrote15.index("offered = ") > wrote15.index('"measured"]')
               and wrote15.replace("\n".join([*offered_lines(), wrote15[i15:].split("\n")[0]]) + "\n", "", 1) == own15
               and Config(r15).offered == ("formal", "statistical", "peer-reviewed", "stated", "reference", "measured"))
        expect("the comment init writes above `offered` says it accepts nothing and `forms` alone decides", any("accepts nothing" in l and "`forms` alone" in l for l in offered_lines()))
        rc, dj = say15(["doctor", "--fix"], c=Config(r15))
        expect("a second `doctor --fix` changes nothing", (r15 / "flow.toml").read_text(encoding="utf-8") == wrote15 and dj["offered"] is None)
        lacking15 = re.sub(r'^offered = .*$', 'offered = ["formal", "stated"]   # kept', wrote15, flags=re.M)
        (r15 / "flow.toml").write_text(lacking15, encoding="utf-8")
        c15 = Config(r15)
        expect("the doctor notes a form of `forms` the standing `offered` lacks, as it notes the absent key, naming it and no shipped form beside it",
               any(n["key"] == "[evidence] offered" and "lacks" in n["text"] and "measured" in n["text"] for n in doctor_notes(c15)))
        rc, dj = say15(["doctor", "--fix"], c=c15)
        expect("`doctor --fix` adds the forms of `forms` the key lacks, no other, the line's comment kept, then changes nothing",
               dj["offered"]["state"] == "lacks" and (r15 / "flow.toml").read_text(encoding="utf-8")
               == lacking15.replace('"formal", "stated"]   # kept', ", ".join(json.dumps(f) for f in ["formal", "stated", *[x for x in c15.forms if x not in ("formal", "stated")]]) + "]   # kept")
               and say15(["doctor", "--fix"], c=Config(r15))[1]["offered"] is None)
        declined15 = re.sub(r'^offered = .*\n', '', wrote15, flags=re.M).replace("forms = [", "# offered = [\"formal\"]\nforms = [", 1)
        (r15 / "flow.toml").write_text(declined15, encoding="utf-8")
        rc, dj = say15(["doctor", "--fix"], c=Config(r15))
        expect("planted: an `offered` commented out, a decline, is left as it is", dj["offered"] is None and (r15 / "flow.toml").read_text(encoding="utf-8") == declined15)
        # what the doctor cannot write it says, and leaves the file as it is; line ends and a stray comment
        multi15 = re.sub(r'^offered = .*$', 'offered = [\n  "formal",\n]', wrote15, flags=re.M)
        for what, txt in (("an `offered` over several lines", multi15), ("an `[evidence]` with no `forms` line", own15.replace("forms = [", "# forms = [", 1))):
            (r15 / "flow.toml").write_text(txt, encoding="utf-8")
            rc, dj = say15(["doctor", "--fix"], c=Config(r15))
            expect(f"`doctor --fix` leaves {what} as it is and says that it did not write it and what to do by hand",
                   (r15 / "flow.toml").read_text(encoding="utf-8") == txt and dj["offered"]["state"] == "hand" and dj["offered"]["why"]
                   and any("not written" in l and "by hand" in l for l in text_of(Config(r15), ["doctor", "--fix"]).splitlines()))
        k15 = next(iter(DOCTOR_CLASSES))
        expect("a doctor entry written beside the `offered` write says so, and not that it wrote nothing else",
               "wrote 1 mechanical edit in 1 record and `[evidence] offered` in flow.toml and nothing else." in doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, None, True)[2]
               and "in 1 record and nothing else." in doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, None)[2])
        first15 = doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, None)
        second15 = doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, [first15[2]])
        wrapped15 = doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, [first15[2].replace(" The log held", "\nThe log held")])
        own_state15 = ["**State.** Four ideas are minted."]
        carried15 = doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, own_state15)
        expect("planted: a doctor entry over a State that is the doctor's own fallback does not carry it: the sentence is said once, no `carried forward unchanged`",
               second15[2] == first15[2] and second15[2].count(NO_STATE_SENTENCE) == 1 and not any("carried forward unchanged" in l for l in second15)
               and wrapped15[2] == first15[2] and not any("carried forward unchanged" in l for l in wrapped15))
        expect("a State paragraph of the session's own is carried forward as before, under the doctor's line with the closing sentence",
               carried15[2] == own_state15[0] and "carried forward unchanged" in carried15[4] and NO_STATE_SENTENCE not in "\n".join(carried15))
        crlf15 = own15.replace("\n", "\r\n")
        (r15 / "flow.toml").write_bytes(crlf15.encode())
        rc, dj = say15(["doctor", "--fix"], c=Config(r15))
        got15 = (r15 / "flow.toml").read_bytes().decode()
        expect("`doctor --fix` writes a file with CRLF line ends in CRLF, its other bytes kept", got15.count("\n") == got15.count("\r\n") and got15.replace("\r\n", "\n") == wrote15)
        (r15 / "flow.toml").write_text(own15.replace('"measured"]\n', '"measured"]\n' + "\n".join(offered_lines()) + "\n", 1), encoding="utf-8")
        rc, dj = say15(["doctor", "--fix"], c=Config(r15))
        expect("`doctor --fix` writes the key under a comment of its own left with no key, the comment once", (r15 / "flow.toml").read_text(encoding="utf-8") == wrote15)
        (r15 / "flow.toml").write_text(bad15, encoding="utf-8")
        c15 = Config(r15)
        # the plan applied: the finding left with none given other evidence, the rows applied, the form dropped, the check clean
        say15(["evidence", fb, ref15])
        say15(["evidence", fe, ref15])
        rc, pl = say15(["forms", "--drop", "stated", "--plan", str(plan15)])
        expect("a finding given other evidence moves to the first group, and the plan then holds a row for each finding carrying the form",
               [x["id"] for x in pl["left"]] == [] and sorted(x["id"] for x in pl["kept"]) == sorted([fa, fb, fe]) and len(plan15.read_text(encoding="utf-8").splitlines()) == 3)
        rc, pl = say15(["evidence", "--retire-from", str(plan15)])
        expect("the plan's rows are applied by --retire-from, one dated note a finding", rc == 0 and pl["retired"] == 3
               and all(f"`{st15}` retired: the form stated is no longer accepted" in load_all(c15)[i].body for i in (fa, fb, fe)))
        (r15 / "flow.toml").write_text(bad15.replace(accepted15, 'forms = ["reference"]'), encoding="utf-8")
        c15 = Config(r15)
        rc, pl = say15(["check"], c=c15)
        expect("with the form dropped from `forms`, `flow check` is clean", rc == 0 and pl["problems"] == [])
        rc, pl = say15(["forms", "--drop", "stated"], c=c15)
        expect("a form dropped from `forms` is dropped no more: only an accepted form is dropped", rc == 1 and "no form of [evidence] forms" in pl["problems"][0]["msg"])
    staged_selftest(expect)
    _MDLINT_STANDIN[0] = False
    print(f"flow selftest: markdownlint started {_MDLINT_STATS[0]} time(s), {_MDLINT_STATS[1]:.1f} s spent in it")
    print(f"flow selftest: {'OK' if not failures else str(len(failures)) + ' FAILED: ' + '; '.join(failures)}")
    return 0 if not failures else 1


# --- dispatch ----------------------------------------------------------------

class SubParser(argparse.ArgumentParser):
    """A subcommand's parser, which refuses an argument it does not know itself: its own usage line and the error, where
    the parent would print the usage of the whole command list."""

    def parse_known_args(self, args=None, namespace=None):
        ns, extras = super().parse_known_args(args, namespace)
        if extras:
            self.error(f"unrecognized arguments: {' '.join(extras)}")
        return ns, extras


def build_parser():
    ap = argparse.ArgumentParser(prog="flow", description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root")
    ap.add_argument("--today")
    ap.add_argument("--selftest", action="store_true")
    sp = ap.add_subparsers(dest="cmd", parser_class=SubParser)

    def mint(kind, help_):
        p = sp.add_parser(kind, help=help_)
        # the parser is built before flow.toml is read, so the help names the defaults and where another limit is set
        p.add_argument("title", help=("what the card is, in one line" if kind != "direction" else "its name")
                       + f", at most {TITLE_MAX} characters unless flow.toml's [card] title_max says another")
        p.add_argument("--summary", help="a brief explanation of what it is: one paragraph" + (", required" if kind in NEEDS_SUMMARY else "")
                       + f", at most {SUMMARY_MAX} characters unless flow.toml's [card] summary_max says another")
        p.add_argument("--ref", action="append", metavar="ID", help="a record it references, in any state; repeatable")
        p.add_argument("--tag", action="append", help="repeatable")
        p.add_argument("--source", help="where it came from, in words, a URL or a repository path of the tree")
        p.add_argument("--body", metavar="FILE", help=BODY_HELP)
        return p
    for_help = "the owner whose deck it lands in, `common` or none for the common deck"
    value_help = "how much the card is worth, one of `[card] values` in flow.toml (low, medium, high where unset); never required, judged later by `flow set ID value V`"
    p = mint("idea", "an open idea"); p.add_argument("--for", dest="for_", metavar="OWNER", help=for_help)
    p.add_argument("--value", help=value_help)
    p = mint("question", "an open question; its body says what counts as an answer"); p.add_argument("--for", dest="for_", metavar="OWNER", help=for_help)
    p.add_argument("--serves", action="append", metavar="ID", help="an open goal or direction it serves; repeatable"); p.add_argument("--size")
    p.add_argument("--value", help=value_help)
    p = mint("task", "an open task; its body says what done means"); p.add_argument("--for", dest="for_", metavar="OWNER", help=for_help)
    p.add_argument("--size"); p.add_argument("--value", help=value_help)
    p.add_argument("--due", metavar="YYYY-MM-DD", help="its due date: surfaced as it nears, never a rank")
    p.add_argument("--after", help="what follows its completion, in words; printed at the close")
    p = mint("finding", "a standing finding, with its evidence")
    p.add_argument("--evidence", action="extend", nargs="+", metavar="FORM:TARGET", help="one item or more; repeatable; required unless --compose is given")
    p.add_argument("--compose", action="extend", nargs="+", metavar="ID", help="a composite of two standing findings or more: each is added to its references, "
                   "their evidence items, once each, in their order, to its own, and --evidence items follow")
    p.add_argument("--answers", metavar="Q", help="the open question it settles, which closes answered")
    p.add_argument("--exception", metavar="NOTE", help="on a person's direction alone: lets its items be of any form the flow knows, beside the ones `[evidence] forms` lists; "
                   "NOTE, one paragraph, says whose direction it is, the day, and why this finding has no evidence of an accepted form")
    p.add_argument("--value", help="what it gives toward the open goals and the directions after them, one of `[card] values`; judged at the mint, never required, "
                   "set later by `flow set ID value V --note WHY`")
    mint("goal", "the owner's goal: the title names the outcome, the body what reached means and how far out it lies")
    mint("direction", "the owner's direction, its words the body")
    p = sp.add_parser("draw", help="cards into a hand, or with --refill the hand filled by rank to its limit")
    p.add_argument("ids", nargs="*", metavar="ID", help="one card or more, all drawn or none")
    p.add_argument("--owner", required=True)
    p.add_argument("--refill", action="store_true", help="no ID: draw by rank from the top every ready card of the common deck or the owner's own, until the hand's limit")
    p = sp.add_parser("return"); p.add_argument("id"); p.add_argument("--note", required=True, help="what the session did on the card and why it goes back")
    p = sp.add_parser("pass", help="a card into another deck, with a note, and out of its hand"); p.add_argument("id")
    p.add_argument("--to", required=True, metavar="OWNER|common", help="the deck it goes to")
    p.add_argument("--note", required=True, help="why it goes there, written into the body")
    p = sp.add_parser("make"); p.add_argument("task"); p.add_argument("--resolution", required=True, metavar="FILE", help=RESOLUTION_HELP + "; required")
    p = sp.add_parser("abort"); p.add_argument("task"); p.add_argument("--reason", required=True); p.add_argument("--resolution", metavar="FILE", help=RESOLUTION_HELP)
    p = sp.add_parser("answer"); p.add_argument("question"); p.add_argument("--by", required=True, help="the standing finding that settles it")
    p = sp.add_parser("evidence"); p.add_argument("finding", nargs="?"); p.add_argument("evidence", nargs="*", metavar="FORM:TARGET", help="added: how a finding's trust is raised")
    p.set_defaults(evidence_parser=p)
    p.add_argument("--from", dest="from_file", metavar="FILE",
                   help="many additions in one run instead of FINDING ITEM…: FILE (`-` for the standard input) holds one JSON object a line, "
                        "{\"id\": \"finding-0012\", \"evidence\": [\"form:target\", …]}; every row is checked first, one bad row refuses the run")
    p.add_argument("--replace", nargs=2, metavar=("OLD", "NEW"), help="the item OLD, as written, swapped for NEW, resolved as an added item is; a dated note in the body")
    p.add_argument("--retire", metavar="OLD", help="the item OLD removed, with --reason; a dated note in the body")
    p.add_argument("--reason", help="with --retire: why the item goes, kept in the note")
    p.add_argument("--replace-from", dest="replace_from", metavar="FILE",
                   help="many swaps in one run, alone: FILE (`-` for the standard input) holds one JSON object a line, "
                        "{\"id\": \"finding-0012\", \"old\": \"form:target\", \"new\": \"form:target\"}, each checked as --replace checks it; "
                        "one bad row refuses the run")
    p.add_argument("--retire-from", dest="retire_from", metavar="FILE",
                   help="many retires in one run, alone: FILE (`-` for the standard input) holds one JSON object a line, "
                        "{\"id\": \"finding-0012\", \"old\": \"form:target\", \"reason\": \"why\"}, each checked as --retire --reason checks it, "
                        "a row that would leave a finding no evidence refused; one bad row refuses the run")
    p.add_argument("--move", nargs=2, action="append", metavar=("OLD", "NEW"),
                   help="a path's move, alone, OLD and NEW each form:path with no `#`: in every standing finding, each item under OLD, by whole "
                        "path components, is swapped for the same item under NEW; repeatable, the longest OLD winning and the pairs applied at once; "
                        "all or none")
    p.add_argument("--move-from", dest="move_from", metavar="FILE",
                   help="--move's pairs from FILE (`-` for the standard input), one JSON object a line, {\"old\": \"form:path\", \"new\": \"form:path\"}")
    p = sp.add_parser("reach"); p.add_argument("goal"); p.add_argument("--reason", required=True, help="what shows it reached")
    p = sp.add_parser("giveup"); p.add_argument("goal"); p.add_argument("--reason", required=True)
    p = sp.add_parser("drop"); p.add_argument("direction"); p.add_argument("--reason", required=True)
    p = sp.add_parser("consume"); p.add_argument("idea")
    p = sp.add_parser("remove"); p.add_argument("id"); p.add_argument("--reason", required=True)
    p = sp.add_parser("wrong"); p.add_argument("question"); p.add_argument("--reason", required=True)
    p = sp.add_parser("impossible"); p.add_argument("question"); p.add_argument("--by", required=True, help="the standing finding that shows it")
    p = sp.add_parser("reopen"); p.add_argument("id"); p.add_argument("--reason", required=True, help="why it is to be settled again, or worked again")
    p = sp.add_parser("park", help="an open question or an open task set down by decision: its reason and its revival")
    p.add_argument("id"); p.add_argument("--reason", required=True, help="why it waits")
    p.add_argument("--revival", help="what would bring the card back (the script refuses a park without it, in its own words); where that is the person's word, "
                   "--revival \"on the owner's word\" --tag revival-owner")
    p.add_argument("--tag", action="append", help="added to the card's tags in the same write; repeatable; a restate drops the tag revival-owner unless it is given again")
    p = sp.add_parser("unpark", help="a parked card back to waiting no more; the tag revival-owner, if it carries it, is removed"); p.add_argument("id"); p.add_argument("--note")
    p = sp.add_parser("block"); p.add_argument("id")
    p.add_argument("--on", required=True, action="extend", nargs="+", metavar="X",
                   help="one item or more, each a task's or a question's id, a date alone (YYYY-MM-DD) or words; repeatable")
    p.add_argument("--reason", required=True)
    p = sp.add_parser("unblock"); p.add_argument("id"); p.add_argument("--on", metavar="X", help="one item removed, as written; none, the block taken off")
    p.add_argument("--note")
    p = sp.add_parser("rank"); p.add_argument("id", nargs="?"); p.add_argument("n", nargs="?", type=int); p.add_argument("--set", nargs="+")
    p.add_argument("--clear", action="store_true"); p.add_argument("--insert", action="store_true")
    p = sp.add_parser("checked"); p.add_argument("ids", nargs="+")
    p = sp.add_parser("set"); p.add_argument("id", nargs="?"); p.add_argument("field", nargs="?"); p.add_argument("value", nargs="?")
    p.set_defaults(set_parser=p)
    p.add_argument("--from", dest="from_file", metavar="FILE",
                   help="many sets in one run instead of ID FIELD VALUE: FILE (`-` for the standard input) holds one JSON object a row, "
                        "{\"id\", \"field\", \"value\"} with \"note\" and \"to_summary\": true where there are any")
    p.add_argument("--note", help="words appended to the body under the date: why, the owner's own for a goal's title")
    p.add_argument("--to-summary", action="store_true", dest="to_summary",
                   help="with `set ID title`: what the title read becomes the record's summary, and no note keeps it; refused where the record has a summary")
    p = sp.add_parser("ref", help="+X adds a reference, -Y removes one"); p.add_argument("id")
    p.add_argument("changes", nargs=argparse.REMAINDER, metavar="+X|-Y", help="each +X adds a reference and -Y removes one, the others kept")
    p = sp.add_parser("serves", help="+G adds a goal or a direction an open question serves, -D removes one"); p.add_argument("id")
    p.add_argument("changes", nargs=argparse.REMAINDER, metavar="+G|-D", help="each +G adds an open goal or direction and -D removes one")
    p = sp.add_parser("tag", help="+T adds a tag, -T removes one"); p.add_argument("id")
    p.add_argument("changes", nargs=argparse.REMAINDER, metavar="+T|-T", help="each +T adds a tag and -T removes one, the others kept")
    p = sp.add_parser("note", help="a file's text appended to a record's body under today's date"); p.add_argument("id")
    p.add_argument("--body", required=True, metavar="FILE", help="a file, or `-` for the standard input, whose text is appended, set apart under the date")
    p = sp.add_parser("crosscheck", help="who read a standing finding beyond the session that minted it, and the day, with a dated note of what was opened")
    p.add_argument("finding", nargs="?")
    p.add_argument("--by", metavar="WHO", help="who read it: the reader, in words on one line; required with FINDING")
    p.add_argument("--body", metavar="FILE", help="a file, or `-` for the standard input, whose text is appended under the date: what was opened and what was not checked; required with FINDING")
    p.add_argument("--from", dest="from_file", metavar="FILE",
                   help="many findings of one read, instead of FINDING: FILE (`-` for the standard input) holds one JSON object a line, "
                        "{\"id\": \"finding-0012\", \"by\": \"WHO\", \"body\": \"the note's text\"}; all or none")
    p = sp.add_parser("find")
    for f in ("type", "state", "tag", "owner", "grep"):
        p.add_argument("--" + f)
    p.add_argument("--value", help="the ideas, questions, tasks and findings of that value, one of `[card] values`; `none` every one not judged, the closed among them (`--state open` with it, the live cards; a finding is `standing`)")
    p.add_argument("--signals", action="store_true", help="with --type finding: beside each finding the question it answers and what that question serves, the parts of the documents "
                   "whose label names it, and how many records name it in `references`; the inputs of a judgment, never its verdict")
    p.add_argument("--by-value", action="store_true", help="with --type finding: the findings in the order of their value, highest first, then the records naming each in `references`, "
                   "then newest first, the findings not judged last")
    p.add_argument("--form", action="append", help="a finding's evidence form; repeatable, a finding listed when it carries every one given")
    p.add_argument("--exception", action="store_true", help="the findings that carry an exception, each with its note on the line after it")
    p.add_argument("--crosscheck", choices=("none", "owed"),
                   help="the standing findings with no crosscheck (`none`), or, of those, the ones carrying no item of a machine-checked form, `formal` or a form bound under "
                        "`[evidence.resolvers]` (`owed`)")
    p.add_argument("--only", action="store_true", help="with --form: the findings whose evidence carries those forms and no other")
    p.add_argument("--refers", metavar="ID|PATH", help="the records naming ID or PATH by a link, an evidence item, a source that is a path or a body link")
    p.add_argument("--deep", action="store_true", help="with --refers: the records naming those, and so on, with no bound")
    p.add_argument("--depth", type=int, metavar="N", help="with --refers: the records naming ID within N steps (1 is plain --refers)")
    p.add_argument("--parked", action="store_true"); p.add_argument("--ranked", action="store_true")
    p.add_argument("--blocked", action="store_true", help="the records whose block holds today")
    p.add_argument("--held", action="store_true", help="the cards in a hand")
    p.add_argument("--ready", action="store_true", help="the cards a refill may draw now: open, in no hand, not parked, not blocked")
    p.add_argument("--deck", metavar="OWNER|common", help="the cards of that deck that are in no hand")
    p.add_argument("--pile", metavar="discard|graveyard", help="the closed cards of a pile")
    p.add_argument("--id", action="append", dest="id_", metavar="ID", help="these records, a removed one among them; repeatable")
    p = sp.add_parser("table", help="the table as it lies: each owner's hand and deck, the common deck, the two piles")
    p.add_argument("--top", type=int, default=5, help="the cards a deck shows, from its top (five where not given)")
    p = sp.add_parser("show"); p.add_argument("id")
    p = sp.add_parser("graph"); p.add_argument("--from", dest="frm", metavar="ID"); p.add_argument("--dot", action="store_true")
    p.add_argument("--depth", type=int, metavar="N", help="with --from: the records within N links of ID, either direction (2 where not given); 0 the whole connected part")
    p = sp.add_parser("index"); p.add_argument("--check", action="store_true"); p.add_argument("--print", action="store_true", dest="print_")
    p = sp.add_parser("check")
    p.add_argument("--staged", action="store_true", help="check what a commit will hold, the git index, not the working tree (the commit hook's entry)")
    p = sp.add_parser("state"); p.add_argument("--from", dest="frm", type=int, default=0); p.add_argument("--budget", type=int, default=14000)
    p.add_argument("--check", action="store_true", help="what a machine can see of a freeze; exit 1 on a failure, "
                                                         "2 where a part could not be decided")
    p = sp.add_parser("log"); lp = p.add_subparsers(dest="log_cmd", required=True, metavar="{add,archive}")
    p = lp.add_parser("add", help="FILE: one entry, written at the top of the log; `-` reads it from the standard input")
    p.add_argument("file")
    p.add_argument("--freeze", action="store_true", help="the entry closes a freeze: its Freeze paragraph, `**Freeze.** TODAY.`, is added at its end where FILE holds none")
    lp.add_parser("archive", help="--before DATE: the older entries moved, one file per month").add_argument("--before", required=True)
    p = sp.add_parser("reflow"); g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", nargs="+", metavar="PATH", help="exit 1 on a line the reflow changes, each printed with the lines it would become")
    g.add_argument("--as", nargs=2, metavar=("DEST", "DRAFT"), dest="as_", help="the draft checked as if appended to DEST, a file or a record's id: the reflow and markdownlint")
    g.add_argument("--write", nargs="+", metavar="TARGET", help="rewrite each target's body, a file or a record's id, one sentence per line, then run markdownlint; a file that fails is put back")
    p = sp.add_parser("doctor", help="the records and bindings an older model wrote, and what each reads now")
    p.add_argument("--fix", action="store_true", help="write every edit whose line states it, in place; what needs judgment stays for the hand; "
                   "`[evidence] offered` is written where absent, with every form the flow knows, and a form of `forms` is added where the key lacks it, no other")
    p.add_argument("--all", action="store_true", help="list each mechanical edit, not only the count per class")
    sp.add_parser("directions", help="the open directions as the owner's list")
    p = sp.add_parser("tags", help="every tag in use with its records, then the untagged"); p.add_argument("--type")
    p = sp.add_parser("touched", help="the records changed since the log's newest committed entry, for today's entry to name")
    p.add_argument("--since", metavar="REV", help="since this commit instead")
    p.add_argument("--unnamed", action="store_true", help="only those no line the log gained since the base names")
    p.add_argument("--ids", action="store_true", help="the ids alone, on one line")
    p = sp.add_parser("report", help="the frame of the report of `whatsnext` or `freeze`: the tables and statuses the script computes, a marked place for each line that is the agent's")
    p.add_argument("which", choices=("whatsnext", "freeze"), help="the report")
    p.add_argument("--since", metavar="REV", help="the base revision to compare the records with: HEAD for whatsnext, the previous freeze for the freeze (the commit in which the newest committed Freeze paragraph first appeared; where none is committed, the log's newest committed entry, said in a line after `Compared with`, and in `base_note` under --json)")
    p.add_argument("--all", action="store_true", help="freeze: a row of its own for every finding that stood at the base and changed, where there are more than "
                   f"{FINDINGS_ROWS} and they are otherwise one row a kind of change; under --json the rows are always all there")
    p.add_argument("--top", type=int, default=REPORT_TOP, help="whatsnext: the cards `Next by rank` lists (five where not given)")
    p = sp.add_parser("artifacts", help="every repository path a record refers to, with the records naming it")
    p.add_argument("--uncited", metavar="PATH", help="instead, the places of one Markdown document (headings, numbered statements, table rows) that no finding's evidence anchors to")
    p = sp.add_parser("about", help="what the records hold on a subject: the given records and those within --depth links, in sections")
    p.add_argument("ids", nargs="+", metavar="ID", help="a record of any kind")
    p.add_argument("--depth", type=int, default=ABOUT_DEPTH, metavar="N", help=f"the links followed from the given records, either direction ({ABOUT_DEPTH} where not given)")
    p.add_argument("--budget", type=int, default=14000, metavar="N", help="the characters printed (14000 where not given); the records cut are counted in the closing line")
    p = sp.add_parser("parts", help="the parts of the documents compiled from the records, by the labels naming their records, and those that must carry one and do not")
    p.add_argument("paths", nargs="*", metavar="PATH", help="the documents to read, each one of [documents] globs' files; all of them where none is given")
    p.add_argument("--missing", action="store_true", help="only the parts that must name a finding and carry no label")
    p.add_argument("--strict", action="store_true", help="exit 1 where a part that must carry a label has none, whatever `strict` in flow.toml says")
    p = sp.add_parser("forms", help="each evidence form with whether the project accepts and was offered it and how many standing findings carry it; a read")
    p.add_argument("--drop", action="append", metavar="FORM", help="repeatable: the findings that keep an item of another accepted form were these forms dropped "
                   "(each with the items that would go), and those left with none (each with the question it answers and what that serves)")
    p.add_argument("--plan", metavar="FILE", help="with --drop: the first group as rows for `flow evidence --retire-from`, {\"id\", \"old\", \"reason\"}, "
                   "written to FILE or, for `-`, to the standard output; no row for the second group")
    sp.add_parser("pages")
    p = sp.add_parser("init"); p.add_argument("--records", default="records")
    p.add_argument("--log"); p.add_argument("--owner", action="append", help="repeatable"); p.add_argument("--force", action="store_true")
    p.add_argument("--print-instructions", action="store_true", dest="print_instructions",
                   help="print the paragraphs for the instructions file, for the bindings as they stand, and write nothing")
    return ap


TRANSITIONS = {"idea": cmd_idea, "question": cmd_question, "task": cmd_task, "finding": cmd_finding, "goal": cmd_goal,
               "direction": cmd_direction, "draw": cmd_draw, "return": cmd_return, "pass": cmd_pass, "make": cmd_make, "abort": cmd_abort,
               "answer": cmd_answer, "impossible": cmd_impossible, "wrong": cmd_wrong, "reopen": cmd_reopen,
               "consume": cmd_consume, "remove": cmd_remove, "reach": cmd_reach, "giveup": cmd_giveup, "drop": cmd_drop,
               "park": cmd_park, "unpark": cmd_unpark, "block": cmd_block, "unblock": cmd_unblock,
               "rank": cmd_rank, "checked": cmd_checked, "set": cmd_set, "ref": cmd_ref, "serves": cmd_serves,
               "tag": cmd_tag, "note": cmd_note, "evidence": cmd_evidence, "crosscheck": cmd_crosscheck}
# What a transition's notice reads of a record: a change of any of it is a change the records referring to it may follow.
NOTICED = ("state", "parked", "blocked_by")


def ends_badly(r, was, now):
    """Whether a state change is a card ending badly or coming back: a question closed wrong, removed or reopened, a task
    aborted or removed, a finding removed.  Only these name the idea that produced the card (`consumed_by`)."""
    if was == now:
        return False
    if r.type == "question":
        return now in ("wrong", "removed") or (now == "open" and was in ("answered", "impossible", "wrong", "removed"))
    return (r.type == "task" and now in ("aborted", "removed")) or (r.type == "finding" and now == "removed")


def notices(recs, before, created, changed, stated=None):
    """For each record a transition changed in its state, or parked, unparked, blocked or unblocked, the records that refer to
    it by a link, each with its state: who may need a follow-up.  A removed record is left out, and so is one the same
    command minted or changed; nothing is refused or failed for them.  The link `consumed_by` is read only where the
    record ended badly or came back (`ends_badly`), and an idea consumed names no one: the closing is its own act.  `stated` maps
    a record's id to the parts of the documents that name it, each `{"path", "line"}`: they are listed beside the referrers."""
    touched = {r.id for r in created + changed}
    out = []
    for r in changed:
        now = json.dumps([r.fm.get(k) for k in NOTICED], sort_keys=True, default=str)
        if before.get(r.id) in (None, now) or (r.type == "idea" and r["state"] == "consumed"):
            continue
        bad_end = ends_badly(r, json.loads(before[r.id])[NOTICED.index("state")], r["state"])
        refs = []
        for x, f in linked_by(recs, r.id):
            if (f != "consumed_by" or bad_end) and x["state"] != "removed" and x.id not in touched and x.id not in [y["id"] for y in refs]:
                refs.append({"id": x.id, "state": x["state"]})
        parts = [{"path": p["path"], "line": p["line"]} for p in (stated or {}).get(r.id, [])]
        if refs or parts:
            out.append({"id": r.id, "refers": refs, **({"parts": parts} if parts else {})})
    return out


# --- what the flow answers for a card's face ----------------------------------------
#
# The dashboard reads no file and knows no rule of the flow, so everything a card prints is calculated here, in finished
# words, from one function each: where the card is (`place`), and the lines under its summary (`lines`).

def card_place(cfg, recs, r, today):
    """Where a card is, in words: `agent, 3 days` for a held card (the holder and the days since `drawn`, `today` for none),
    `agent's deck` or `common deck` for a live card in no hand, `discard pile` or `graveyard` for a closed one; None for a
    record that is no card."""
    if r.type not in CARDS:
        return None
    if r["state"] == "open":
        if is_held(r):
            days = age_days(r["drawn"], today)
            return f"{r['owner']}, {'today' if days == '0 days' else days}"
        return f"{r['owner']}'s deck" if r["owner"] else "common deck"
    return {"discard": "discard pile", "graveyard": "graveyard"}.get(pile_of(r))


def title_of(recs, id_):
    """A record named by its title; its id where the record is not there."""
    return str(recs[id_]["title"]) if id_ in recs and recs[id_]["title"] else str(id_)


def with_title(recs, id_):
    """A record as the mints name it, `ID — Title`, the title printed whole; the id alone where the record has no title."""
    return f"{id_} — {recs[id_]['title']}" if id_ in recs and recs[id_]["title"] else str(id_)


def dash_title(recs, id_):
    """` — Title` to end a line that names a record, the title printed whole and last, so it is read to the end of the line; nothing where the record has none."""
    return f" — {recs[id_]['title']}" if id_ in recs and recs[id_]["title"] else ""


def titles(recs, ids):
    return "; ".join(title_of(recs, i) for i in ids)


def count_of(n, noun):
    return f"{n} {noun}{'' if n == 1 else 's'}"


def card_lines(cfg, recs, r, today):
    """What a card says beside its summary, as `{"label", "text"}`, only the ones that hold something, in this order: `waits`
    (each item of a block that holds today, a record by its title, a date and words as written, then the reason), `parked`
    (the reason), `due`, `for` (a task's questions), `serves` (a question's goals and directions), `answered by`, `answers`
    (the questions a finding settles), `evidence` (a finding's forms), `exception` (its note, where it carries one), `fresh` (an open idea that produced nothing) or
    `produced`, `served by` (the open questions a goal or a direction has).  A record is named by its title."""
    out = []

    def add(label, text):
        if text:
            out.append({"label": label, "text": text})

    live_card = r.type in CARDS and r["state"] == "open"
    if r.type in ("question", "task") and live_card:
        holds = blocked_now(cfg, recs, r, today)
        if holds:
            b = r["blocked_by"]
            reason = str(b.get("reason") or "").strip()
            add("waits", "; ".join(title_of(recs, o) if blocker_kind(cfg, recs, o) == "record" else o for o in holds)
                + (f" — {reason}" if reason else ""))
        p = r["parked"]
        if isinstance(p, dict):
            add("parked", str(p.get("reason") or "").strip())
    if r.type == "task" and live_card and r["due"] is not None:
        add("due", str(r["due"]))
    refs = r["references"] if isinstance(r["references"], list) else []
    if r.type == "task":
        add("for", titles(recs, [q.id for q in questions_of_task(recs, r)]))
    if r.type == "question":
        serves = r["serves"] if isinstance(r["serves"], list) else []
        add("serves", titles(recs, serves))
        by = r["answered_by"]
        add("answered by", titles(recs, by if isinstance(by, list) else [by] if by else []))
    if r.type == "finding":
        add("answers", titles(recs, sorted(x.id for x in recs.values() if x.type == "question" and x["answered_by"] == r.id)))
        add("evidence", ", ".join(forms_of(r)) if r["state"] != "removed" else "")
        add("exception", r["exception"] if r["state"] != "removed" and isinstance(r["exception"], str) else "")
    if r.type == "idea":
        made = consumed_list(r)
        if made:
            add("produced", titles(recs, made))
        elif r["state"] == "open":
            add("fresh", "it has produced nothing yet")
    if r.type in ("goal", "direction"):
        n = sum(1 for x in recs.values() if x.type == "question" and x["state"] == "open"
                and isinstance(x["serves"], list) and r.id in x["serves"])
        add("served by", count_of(n, "open question") if n else "")
    return out


def card_order(r, unranked):
    """A zone's order: the ranked cards by rank, then the unranked by `unranked` (a hand's `drawn`, a deck's `created`),
    the oldest first, the id last."""
    ranked = isinstance(r["rank"], int)
    return (not ranked, r["rank"] if ranked else 0, str(r[unranked] or ""), r.id)


def table_owners(cfg):
    """The owners in the order of the table: every owner but `agent` first, in the file's order, then `agent`."""
    return [o for o in cfg.owners if o != "agent"] + (["agent"] if "agent" in cfg.owners else [])


def table_zones(cfg, recs, today, top=5):
    """The table as it lies: one hand for each owner, the board's two zones (the open goals and the open directions), one deck
    for each owner, the common deck, the discard pile and the graveyard.
    A zone is {kind, owner, title, count, note, room, find, cards}; `find` is the query that lists the whole zone, as
    `flow find`'s flags, and `cards` the ones shown: a hand's all, a board zone's all, a deck's first `top`, a pile's none."""
    def shown(rs):
        return [summary_of(cfg, r, recs, today) for r in rs]

    zones = []
    owners = table_owners(cfg)
    for o in owners:
        held = sorted(held_by(recs, o), key=lambda r: card_order(r, "drawn"))
        lim = int(cfg.hand.get(o, 0) or 0)
        zones.append({"kind": "hand", "owner": o, "title": f"{o}'s hand", "count": len(held),
                      "note": f"{len(held)} of {lim}" if lim else f"{len(held)} held, no limit",
                      "room": max(0, lim - len(held)) if lim else None, "find": {"held": True, "owner": o}, "cards": shown(held)})
    for t, title in (("goal", "the goals"), ("direction", "the directions")):  # what stands on the board, no card's: every open one, the oldest first
        if not cfg.has(t):
            continue
        open_ = sorted((r for r in recs.values() if r.type == t and r["state"] == "open"), key=lambda r: (str(r["created"] or ""), r.id))
        zones.append({"kind": "board", "owner": None, "title": title, "count": len(open_), "note": f"{len(open_)} open" if open_ else "none set",
                      "room": None, "find": {"type": t, "state": "open"}, "cards": shown(open_)})
    for o in owners + [None]:
        deck = sorted(in_deck(recs, o), key=lambda r: card_order(r, "created"))
        standings = Counter(w for r in deck for w in card_standing(cfg, recs, r, today))
        note = [f"{standings[w]} {w}" for w in ("ready", "parked", "blocked") if standings[w]]
        if o is None and deck:
            note.insert(0, f"{sum(isinstance(r['rank'], int) for r in deck)} on the ranked list")
        zones.append({"kind": "deck", "owner": o, "title": f"{o}'s deck" if o else "the common deck", "count": len(deck),
                      "note": ", ".join(note), "room": None, "find": {"deck": o or COMMON}, "cards": shown(deck[:top])})
    for pile, states in (("discard", ("done", "answered", "impossible", "consumed")), ("graveyard", ("aborted", "wrong", "removed"))):
        held = [r for r in recs.values() if pile_of(r) == pile]
        by_state = Counter(r["state"] for r in held)
        zones.append({"kind": "pile", "owner": None, "title": f"the {pile} pile" if pile == "discard" else "the graveyard", "count": len(held),
                      "note": ", ".join(f"{by_state[s]} {s}" for s in states if by_state[s]), "room": None,
                      "find": {"pile": pile}, "cards": []})
    return zones


def table_text(zones):
    """The table in text: a heading for each zone and a line for each card shown."""
    out = []
    for z in zones:
        out.append(f"{z['title']} — {z['note'] or 'no cards'}"
                   + (f"; {count_of(z['count'], 'card')}, the top {len(z['cards'])} shown" if z["kind"] == "deck" and z["count"] > len(z["cards"]) else "")
                   + (f"; room for {z['room']}" if z["room"] else ""))
        for c in z["cards"]:
            out.append(f"  {c['id']} — {c.get('title')} ({c['type']}, {c.get('standing') or c['state']}" + (f", rank {c['rank']}" if c.get("rank") is not None else "") + ")")
    return out


def summary_of(cfg, r, recs=None, today=None):
    d = dict(r.fm)
    d["path"] = rel(cfg, r.path)
    if r.type == "finding":
        d["forms"] = stat(r)
    if r.type in CARDS and recs is not None and today:  # calculated, never stored: an open card's standing, a closed card's pile
        d["standing"] = standing_words(cfg, recs, r, today) or None
        d["pile"] = pile_of(r)
    if recs is not None and today:  # and what the card's face says: where it is, the lines under its summary
        d["place"] = card_place(cfg, recs, r, today)
        d["lines"] = card_lines(cfg, recs, r, today)
    return d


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


@contextlib.contextmanager
def staged_tree(root):
    """The git index as a directory, for `check --staged`: `git checkout-index -a --prefix=TMP/` from the repository's top
    level; yields the project's counterpart in it and a function that puts the real paths back into a text, and removes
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
        if made.returncode != 0:
            raise Refused(f"--staged: git checkout-index of the index failed: {made.stderr.decode(errors='replace').strip()}")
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
        yield here, shown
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
        with staged_tree(root) as (here, shown):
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
    return rc


def staged_selftest(expect):
    """`check --staged` against a scratch git repository: what a hook runner leaves (the unstaged changes of tracked files
    stashed, the untracked files left) is a tree that never existed, and the index is the commit's own."""
    if not shutil.which("git"):
        print("  --  `check --staged` not tested: git is not on PATH")
        return
    def ok(name, cond, detail=""):
        expect(name, cond)
        if not cond:
            print(f"      {str(detail).strip()[-600:]}")

    with tempfile.TemporaryDirectory() as tmp:
        repo, scratch = Path(tmp).resolve() / "repo", Path(tmp).resolve() / "scratch"  # `check --staged` makes its checkout in TMPDIR
        repo.mkdir()
        scratch.mkdir()
        gitc = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
        g = lambda *argv: subprocess.run(gitc + list(argv), cwd=repo, capture_output=True, text=True)
        f = lambda *argv: subprocess.run([sys.executable, __file__, *argv], cwd=repo, capture_output=True, text=True, env=dict(os.environ, TMPDIR=str(scratch)))
        g("init", "-q")
        f("init")
        for title in ("first", "second"):
            f("task", title, "--summary", f"the {title} task")
        f("rank", "task-0001", "1")
        f("rank", "task-0002", "2")
        (repo / ".gitignore").write_text("build/\n", encoding="utf-8")
        g("add", "-A")
        g("commit", "-q", "-m", "the records")
        ok("--staged passes a clean tree as the check does, its output the check's own and no path of the checkout in it",
               f("check", "--staged").stdout == f("check").stdout and f("check", "--staged").returncode == 0 and str(scratch) not in f("check", "--staged").stdout)
        # (a) a card minted and ranked first: the tracked cards' ranks and the index change, unstaged, the new card untracked
        f("task", "third", "--summary", "the third task")
        f("rank", "task-0003", "1", "--insert")
        stat = g("status", "--short").stdout
        ok("an untracked card ranked first moves the tracked cards' ranks and the index, unstaged",
               "?? records/tasks/task-0003-third.md" in stat and " M records/tasks/task-0001-first.md" in stat and " M records/INDEX.md" in stat)
        g("stash", "push", "-q")  # what the hook runner does: the unstaged changes of tracked files set aside, the untracked left
        plain, staged = f("check"), f("check", "--staged")
        g("stash", "pop", "-q")
        ok("planted: the tree a hook runner leaves, an untracked card at rank 1 beside the old ranks, fails the plain check",
               plain.returncode == 1 and "V14" in plain.stdout, plain.stdout)
        ok("the index passes `check --staged` there: the untracked card is no part of the commit, 2 records",
               staged.returncode == 0 and "flow check: 2 records" in staged.stdout and "0 problem(s)" in staged.stdout, staged.stdout + staged.stderr)
        g("add", "-A")
        g("commit", "-q", "-m", "the third")
        # (b) a closed task's file moved to the archive, unstaged: the old path deleted, the new one untracked
        f("draw", "task-0001", "--owner", "agent")
        g("add", "-A")
        g("commit", "-q", "-m", "drawn")
        (repo / "resolution.md").write_text("Done: the first task is made.\n", encoding="utf-8")
        made = f("make", "task-0001", "--resolution", "resolution.md")
        stat = g("status", "--short").stdout
        ok("a closed task's move to the archive is, in the tree, a deletion and an untracked file",
               made.returncode == 0 and " D records/tasks/task-0001-first.md" in stat and "?? records/archive/task-0001-first.md" in stat, made.stdout + made.stderr + stat)
        g("stash", "push", "-q")
        plain, staged = f("check"), f("check", "--staged")
        g("stash", "pop", "-q")
        ok("planted: the archived file and the restored one in the tree a hook runner leaves are one id twice, a failed plain check",
               plain.returncode == 1 and "duplicate id task-0001" in plain.stdout + plain.stderr, plain.stdout)
        ok("the index passes `check --staged` there, and nothing of the checkout is left in the output",
               staged.returncode == 0 and "0 problem(s)" in staged.stdout and str(repo) not in staged.stderr, staged.stdout + staged.stderr)
        g("add", "-A")
        g("commit", "-q", "-m", "made")
        # (c) a staged record that breaks a rule fails, whatever the working tree holds
        second = repo / "records" / "tasks" / "task-0002-second.md"
        good = second.read_text(encoding="utf-8")
        second.write_text(re.sub(r"(?m)^rank: .*$", "rank: 7", good), encoding="utf-8")
        g("add", "records/tasks/task-0002-second.md")
        second.write_text(good, encoding="utf-8")
        plain, staged = f("check"), f("check", "--staged")
        ok("the working tree is sound while the staged record is not: the plain check passes, `check --staged` fails on what is staged, with the paths the project's",
               plain.returncode == 0 and staged.returncode == 1 and "V14" in staged.stdout and "ranks are not 1..n" in staged.stdout
               and str(scratch) not in staged.stdout, plain.stdout + staged.stdout)
        ok("a failure says to reproduce it with `flow check --staged`, the plain check reading another tree",
               "to reproduce: `flow check --staged` at the project root" in staged.stdout, staged.stdout)
        g("reset", "-q")
        # (d) a path git ignores is read from the working tree, a tracked path from the index only, an untracked one not at all
        (repo / "build").mkdir()
        (repo / "build" / "out.csv").write_text("a,b\n", encoding="utf-8")
        (repo / "kept.csv").write_text("a,b\n", encoding="utf-8")
        g("add", "kept.csv")
        for target in ("build/out.csv", "kept.csv"):
            made = f("finding", f"finds {target}", "--summary", "a finding", "--evidence", f"reference:{target}")
            ok(f"a finding names {target} as evidence", made.returncode == 0, made.stdout + made.stderr)
        g("add", "-A")
        g("commit", "-q", "-m", "the findings")
        (repo / "loose.csv").write_text("a,b\n", encoding="utf-8")
        loose = f("finding", "finds loose", "--summary", "a finding", "--evidence", "reference:loose.csv")
        g("add", "records")
        ok("a finding names an untracked path, which is there to the plain check", loose.returncode == 0 and f("check").returncode == 0, loose.stdout + loose.stderr)
        staged = f("check", "--staged")
        ok("planted: an evidence line naming an untracked, unignored path is not found by `check --staged`",
               staged.returncode == 1 and "loose.csv is not in the tree" in staged.stdout, staged.stdout + staged.stderr)
        g("reset", "-q")
        (repo / "kept.csv").unlink()
        staged = f("check", "--staged")
        ok("a tracked path is read from the index only: kept.csv gone from the tree, still staged, is found; the ignored build/out.csv is found in the tree",
               staged.returncode == 0 and "0 problem(s)" in staged.stdout, staged.stdout + staged.stderr)
        (repo / "build" / "out.csv").unlink()
        staged = f("check", "--staged")
        ok("planted: an ignored file gone from the working tree is not found",
               staged.returncode == 1 and "build/out.csv is not in the tree" in staged.stdout, staged.stdout + staged.stderr)
        (repo / "build" / "out.csv").write_text("a,b\n", encoding="utf-8")
        ok("`check --staged` leaves the ignored file where it was, and no checkout behind",
           (repo / "build" / "out.csv").read_text(encoding="utf-8") == "a,b\n" and not list(scratch.glob("staged-*")), [p.name for p in scratch.glob("staged-*")])
        with tempfile.TemporaryDirectory() as bare:
            r = subprocess.run([sys.executable, __file__, "--root", bare, "check", "--staged"], capture_output=True, text=True)
            ok("outside a git repository `--staged` is refused, said clearly, exit 2", r.returncode == 2, r.stdout + r.stderr)
            (Path(bare) / "flow.toml").write_text("", encoding="utf-8")
            r = subprocess.run([sys.executable, __file__, "--root", bare, "check", "--staged"], capture_output=True, text=True)
            ok("where git knows no repository the refusal names it", r.returncode == 2 and "in no git repository" in r.stderr, r.stdout + r.stderr)


def refresh_index(cfg, recs):
    """The index written where it differs from what the records render, after a run of many writes: its path, or None where
    it stood."""
    text = render_index(cfg, recs)
    if cfg.index.is_file() and cfg.index.read_text(encoding="utf-8") == text:
        return None
    cfg.index.parent.mkdir(parents=True, exist_ok=True)
    write_whole(cfg.index, text)
    return rel(cfg, cfg.index)


def dispatch(cfg, argv, today=None, as_json=False, quiet=False):
    a = build_parser().parse_args(argv)
    if a.cmd == "set":  # ID FIELD VALUE, or --from FILE: one of the two
        if a.from_file is not None and (a.id or a.field or a.value is not None or a.note is not None or a.to_summary):
            a.set_parser.error("set takes ID FIELD VALUE (with --note, --to-summary) or --from FILE, whose rows carry their own, not both")
        if a.from_file is None and (a.id is None or a.field is None or a.value is None):
            a.set_parser.error("set takes ID FIELD VALUE, or --from FILE for many")
    if a.cmd == "evidence":  # a FINDING's items, --replace or --retire, or one of the forms for many, alone
        many = sum(v is not None for v in (a.from_file, a.replace_from, a.retire_from, a.move, a.move_from))
        if many and (many > 1 or a.finding or a.evidence or a.replace is not None or a.retire is not None or a.reason is not None):
            a.evidence_parser.error("evidence takes FINDING ITEM…, --replace, --retire, or one of --from, --replace-from, --retire-from, --move and "
                                    "--move-from alone, not together")
        if not many and a.finding is None:
            a.evidence_parser.error("evidence takes FINDING ITEM…, or for many --from FILE, --replace-from FILE, --retire-from FILE, --move OLD NEW "
                                    "or --move-from FILE")
    writes = a.cmd in TRANSITIONS or a.cmd == "log" or (a.cmd == "index" and not a.print_ and not a.check) or (a.cmd == "reflow" and a.write)
    with project_lock(cfg, cfg.research, "flow") if writes else contextlib.nullcontext():
        return _dispatch(cfg, a, today, as_json, quiet)


def _dispatch(cfg, a, today, as_json, quiet):
    today = today or a.today or dt.date.today().isoformat()
    as_json = as_json or a.json
    out = {"ok": True, "command": a.cmd, "created": [], "changed": [], "reranked": [], "records": [], "problems": []}
    not_run = False  # exit 2: the check could not run, or could not decide a part

    def emit(text=""):
        if not quiet and not as_json and text:
            print(text)

    try:
        ahead = kit_ahead(cfg)  # the project was brought to a newer release elsewhere: no write, a check that reports it, a warning on a read
        if ahead and (a.cmd in TRANSITIONS or a.cmd == "log" or a.cmd == "check" or a.cmd == "index" and not (a.print_ or a.check) or a.cmd == "doctor" and a.fix or a.cmd == "reflow" and a.write):
            raise Refused(ahead)  # `check` too: the mismatch is a problem found, exit 1, never "could not run"
        if ahead:
            out["kit_ahead"] = ahead
            if not quiet and not as_json:
                print(f"flow: warning — {ahead}", file=sys.stderr)
        broken = []
        recs = load_all(cfg, broken) if a.cmd == "check" else {} if a.cmd in ("log", "reflow", "doctor") else load_all(cfg)
        if a.cmd == "set" and a.from_file is not None:
            out.update(written=0, unchanged=0, refused=[], half=[])  # on every path, a refusal of the whole file's too
            _CLEARED.clear()
            res = batch_set(cfg, recs, a.from_file, today)
            for k in ("written", "unchanged", "refused", "half"):
                out[k] = res[k]
            out["changed"] = [r.id for r in res["changed"]]
            out["records"] = [summary_of(cfg, r, recs, today) for r in res["changed"]]
            out["index"] = refresh_index(cfg, recs)
            emit(f"flow set --from {a.from_file}: {res['written']} row(s) written, {res['unchanged']} unchanged, {len(res['refused'])} refused; "
                 f"{len(res['changed'])} record(s) changed" + (f"; index refreshed: {out['index']}" if out["index"] else ""))
            for x in res["refused"]:
                emit(f"  row {x['row']}" + (f", {x['id']}" if x["id"] else "") + (f", {x['field']}" if x["field"] else "") + f": {x['msg']}")
            if res["half"]:
                emit(f"  left half written (a row written, another refused): {', '.join(res['half'])}")
            say_cleared(out, recs, emit, {r.id for r in res["changed"]})
            if res["refused"]:
                out["ok"] = False
        elif a.cmd == "evidence" and a.finding is None:  # many findings in one run: --from, --replace-from, --retire-from, --move, --move-from
            moving = a.move is not None or a.move_from is not None
            keys = {"replaced": 0, "unchecked": 0, "unmatched": [], "refused": []} if moving else \
                {"written": 0, "added" if a.from_file is not None else "retired" if a.retire_from is not None else "replaced": 0, "refused": []}
            out.update(keys)  # on every path, a refusal of the whole file's too
            _JOURNAL.clear()
            _LIFTED.clear()
            _CLEARED.clear()
            try:
                res = batch_move(cfg, recs, a.move, a.move_from, today) if moving \
                    else batch_evidence(cfg, recs, a.from_file, today) if a.from_file is not None \
                    else batch_retire(cfg, recs, a.retire_from, today) if a.retire_from is not None \
                    else batch_replace(cfg, recs, a.replace_from, today)
                if not res["refused"]:  # inside the run, so an index that cannot be written undoes it; a swap of nothing leaves it alone
                    out["index"] = refresh_index(cfg, recs) if res["changed"] or a.from_file is not None else None
            except BaseException:  # the run happens whole or not at all
                rollback()
                raise
            _JOURNAL.clear()
            out.update({k: res[k] for k in keys})
            out["changed"] = [r.id for r in res["changed"]]
            out["records"] = [summary_of(cfg, r, recs, today) for r in res["changed"]]
            out["exceptions_removed"] = [{"id": i, "exception": e} for i, e in _LIFTED] if not res["refused"] else []
            if res["refused"]:
                out["ok"] = False
            run = next((f"{flag} {source}" for flag, source in (("--from", a.from_file), ("--replace-from", a.replace_from), ("--retire-from", a.retire_from),
                                                 ("--move-from", a.move_from))
                        if source is not None), "--move")
            refreshed = f"; index refreshed: {out['index']}" if out.get("index") else ""
            if res["refused"]:
                emit(f"flow evidence {run}: {'0 item(s) swapped' if moving else '0 row(s) written'}, {len(res['refused'])} refused, nothing written")
                for x in res["refused"]:
                    where = (f"row {x['row']}" if x.get("row") else None, x.get("id"),
                             f"{x['old']} → {x['new']}" if x.get("old") is not None and x.get("new") is not None else None)
                    emit(f"  {', '.join(w for w in where if w)}: {x['msg']}")
            elif moving:
                emit(f"flow evidence {run}: {res['replaced']} item(s) swapped in {len(res['changed'])} finding(s){refreshed}")
            else:
                done = f"{res['added']} item(s) added to" if a.from_file is not None else f"{res['retired']} item(s) retired from" \
                    if a.retire_from is not None else f"{res['replaced']} item(s) replaced in"
                emit(f"flow evidence {run}: {res['written']} row(s) written, 0 refused; {done} {len(res['changed'])} record(s){refreshed}")
                for r in res["changed"]:
                    emit(f"changed {r.id} ({changed_words(cfg, recs, r, today)}; {rel(cfg, r.path)}){dash_title(recs, r.id)}")
            for i, e in (_LIFTED if not res["refused"] else []):
                emit(f"removed the exception of {i} (its items are of accepted forms alone){dash_title(recs, i)}")
                emit(f"  it read: {e}")
            say_cleared(out, recs, emit, set() if res["refused"] else None)
            if moving:
                named = [(x["old"], x["new"]) for x in res["refused"] if "id" not in x]  # a pair its refusal's line already names
                for x in res["unmatched"]:
                    if (x["old"], x["new"]) not in named:
                        emit(f"  matched nothing: {x['old']} → {x['new']}")
                if res["unchecked"]:
                    emit(f"  {res['unchecked']} new item(s) unchecked, the first: {res['why'].removeprefix('unchecked: ')}")
        elif a.cmd in TRANSITIONS:
            if a.cmd == "rank" and not a.set and not a.id:
                raise Refused("rank takes ID N, --set ID..., or ID --clear")
            if getattr(a, "reason", None) is not None and not a.reason.strip():  # what V15 and the closings need, refused here
                raise Refused(f"{a.cmd} takes --reason in words: an empty one says nothing")
            if getattr(a, "reason", None) is not None and a.reason.strip() == REASON_PLACEHOLDER:  # the word the printed forms carry
                raise NotRun(f"{a.cmd} was given --reason \"{REASON_PLACEHOLDER}\", the placeholder the printed command carries: write the reason in words")
            _JOURNAL.clear()
            _RERANKED.clear()
            _SET_RANKS.clear()
            _RETURNED.clear()
            _RETURNED_BY.clear()
            _UNTAGGED.clear()
            _LIFTED.clear()
            _CLEARED.clear()
            _ORPHANED.clear()
            before = {i: json.dumps([r.fm.get(k) for k in NOTICED], sort_keys=True, default=str) for i, r in recs.items()}
            try:
                created, changed = TRANSITIONS[a.cmd](cfg, recs, a, today)
            except BaseException:
                rollback()  # a transition happens whole or not at all
                raise
            _JOURNAL.clear()
            out["created"] = [r.id for r in created]
            out["changed"] = [r.id for r in changed]
            out["records"] = [summary_of(cfg, r, recs, today) for r in created + changed]
            try:
                stated = {}
                for d in read_documents(cfg, None) if cfg.doc_globs else []:
                    for p in d["parts"]:
                        stated.setdefault(p["id"], []).append(p)
            except Refused:
                stated = {}  # a document that cannot be read is the check's to say; the notice refuses nothing
            out["notices"] = notices(recs, before, created, changed, stated)
            said = {n["id"]: n for n in out["notices"]}
            recs = load_all(cfg)  # the records as the transition wrote them, so a record it minted has its title for the lines below
            cfg.index.parent.mkdir(parents=True, exist_ok=True)
            write_whole(cfg.index, render_index(cfg, recs))  # before the first line is printed: an output closed early leaves no stale index
            for r in created:
                emit(f"created {r.id} — {r['title']}  ({rel(cfg, r.path)})")
            if a.cmd == "task":  # a task minted from a ranked question takes its place on the list
                out["ranked"] = [{"id": i, "rank": n} for w, i, n in _SET_RANKS if w == "ranked"]
                for w, i, n in _SET_RANKS:
                    emit(f"ranked {i} (rank {n}){dash_title(recs, i)}")
            if a.cmd == "rank" and a.set:  # an order written: each record said as placed or cleared, never as plain `changed`
                out["ranked"] = [{"id": i, "rank": n} for w, i, n in _SET_RANKS if w == "ranked"]
                out["unranked"] = [{"id": i, "was": n} for w, i, n in _SET_RANKS if w == "unranked"]
                for w, i, n in _SET_RANKS:
                    emit(f"ranked {i} (rank {n}){dash_title(recs, i)}" if w == "ranked" else f"unranked {i} (was {n}){dash_title(recs, i)}")
            elif a.cmd == "draw" and a.refill:  # a refill: each card said as drawn or passed over, then the hand
                f = _REFILL
                out["drawn"], out["skipped"] = f["drawn"], f["skipped"]
                out["hand"] = {"owner": f["owner"], "count": f["count"], "limit": f["limit"], "room": f["room"]}
                out["unranked_ready"] = f["unranked_ready"]
                for word, d in f["walk"]:  # in rank order, each card drawn or passed over
                    emit(f"{word} {d['id']} (rank {d['rank']}, {d['type']}){dash_title(recs, d['id'])}")
                    if word != "drawn":  # why is free text (a block's item among it), so it never follows a title on the line
                        emit(f"  why: {d['why']}")
                if not f["room"] and not f["drawn"]:
                    emit(f"nothing drawn: {f['owner']}'s hand is full")
                if f["room"]:
                    emit(("nothing drawn: " if not f["drawn"] else "") + "the ranked list holds no more ready card this hand may draw"
                         + (f"; {f['unranked_ready']} ready card(s) are unranked and a refill never draws one" if f["unranked_ready"] else ""))
                emit(f"{f['owner']}'s hand: {f['count']} of {f['limit']}" + (f", room for {f['room']}" if f["room"] else ", full"))
            else:
                for r in changed:
                    emit(f"changed {r.id} ({changed_words(cfg, recs, r, today)}; {rel(cfg, r.path)}){dash_title(recs, r.id)}")
                    if r.id in said:  # who refers to it, for the session to decide on: never a refusal
                        emit("  refers to it, may need a follow-up:")
                        for x in said[r.id]["refers"]:  # one to a line, the title ending it
                            emit(f"    {x['id']} ({x['state']}){dash_title(recs, x['id'])}")
                        for x in said[r.id].get("parts", []):  # the parts of the documents naming it
                            emit(f"    {x['path']}:{x['line']} (a document's part)")
            if a.cmd == "rank" and a.insert:  # the record placed, said as `--set` says one, after the changed line the insert has always printed
                out["ranked"] = [{"id": i, "rank": n} for w, i, n in _SET_RANKS]
                for w, i, n in _SET_RANKS:
                    emit(f"ranked {i} (rank {n}){dash_title(recs, i)}")
            out["returned"] = [{"id": i, "owner": o} for i, o in _RETURNED]
            for i, o in _RETURNED:  # a held card made to wait goes back to its owner's deck in the same command
                emit(f"returned {i} (left {o}'s hand for {o}'s deck; a {_RETURNED_BY[i]} card is not held){dash_title(recs, i)}")
            if _UNTAGGED:  # a park's tag `revival-owner` taken off by an unpark or a restate
                out["untagged"] = [{"id": i, "tag": REVIVAL_OWNER} for i in _UNTAGGED]
                for i in _UNTAGGED:
                    emit(f"untagged {i} ({REVIVAL_OWNER} removed: the tag belongs to the parking){dash_title(recs, i)}")
            out["orphaned"] = [{"id": i, "command": f'flow reopen {i} --reason "REASON"',
                              "remove": f'flow remove {i} --reason "REASON"'} for i in _ORPHANED]
            for i in _ORPHANED:  # a question the removed finding answered stays answered, and `flow check` fails it (V25) until it is reopened
                emit(f"{i} was answered by {a.id} and now fails `flow check`: {way_out_of_v25(i)}{dash_title(recs, i)}")
            out["reranked"] = [{"id": i, "from": f, "to": n} for i, f, n in _RERANKED]
            for line in rerank_lines(recs, _RERANKED):
                emit(line)
            say_cleared(out, recs, emit)
            if _LIFTED:  # an evidence change left a finding with items of accepted forms alone: its exception goes, its words kept in a dated note
                out["exceptions_removed"] = [{"id": i, "exception": e} for i, e in _LIFTED]
                for i, e in _LIFTED:
                    emit(f"removed the exception of {i} (its items are of accepted forms alone){dash_title(recs, i)}")
                    emit(f"  it read: {e}")
            if (a.cmd in ("answer", "impossible") or (a.cmd == "finding" and a.answers)) and changed:  # the question is changed[0], ideas after it
                emit(f"closed {changed[0].id} ({changed[0]['state']}){dash_title(recs, changed[0].id)}")
                emit(f"  by {with_title(recs, changed[0]['answered_by'])}")
            if a.cmd == "finding":
                out["notes"] = finding_notes(recs, created[0], a.answers)
            if a.cmd in ("make", "abort") and changed and changed[0]["after"]:  # the post-done instruction, for the agent to follow
                out["after"] = changed[0]["after"]
                emit(f"after {with_title(recs, changed[0].id)}")  # the instruction is free text, so it is a line of its own
                emit(f"  {changed[0]['after']}")
            emit(f"index refreshed: {rel(cfg, cfg.index)}")
            for n in out.get("notes") or []:
                emit(f"note: {n['ref']} references {n['question']} ({n['title']}), which this finding does not: "
                     f"flow ref {created[0].id} +{n['question']} if it bears on it")
        elif a.cmd == "find":
            hits = cmd_find(cfg, recs, a, today)
            out["records"] = [summary_of(cfg, r, recs, today) for r in hits]
            sigs = signals_of(cfg, recs, hits) if a.signals else {}
            for rec, r in zip(out["records"], hits):
                rec.update(sigs.get(r.id, {}))
                emit(f"{r.id} | {row_state(cfg, recs, r, today)} | {r['title']}")
                if a.exception:
                    emit(f"  exception: {r['exception']}")
                for ln in signal_lines(sigs[r.id]) if a.signals else []:
                    emit(ln)
            emit(f"{len(hits)} record(s)")
        elif a.cmd == "table":
            if a.top < 1:
                raise Refused(f"--top {a.top}: the number of cards a deck shows, 1 or more")
            out["zones"] = table_zones(cfg, recs, today, a.top)
            for ln in table_text(out["zones"]):
                emit(ln)
        elif a.cmd == "show":
            r = get(recs, a.id)
            out["records"] = [summary_of(cfg, r, recs, today)]
            out["body"] = r.body
            out["links"] = {f: refs(recs, ids) for f, ids in links(r, recs).items()}
            out["backlinks"] = {f: refs(recs, ids) for f, ids in backlinks(recs, r.id).items()}
            out["stated_in"] = [{k: p[k] for k in ("path", "line", "text")} for p in stated_in(cfg, r)]
            emit(show_text(cfg, recs, r, today))
        elif a.cmd == "state" and a.check:
            problems, checked, undecided = close_check(cfg, recs, today)
            out["problems"], out["checked"], out["undecided"] = problems, checked, undecided
            out["hands"] = hands(cfg, recs, today)
            for h in out["hands"]:
                emit(f"hand: {h}")
            remotes = git(cfg, "remote")  # None without git; a note, never a failure: the freeze's commit has no backup beyond this clone
            out["remote"] = None if remotes is None else bool(remotes.strip())
            if out["remote"] is False:
                emit("note: no git remote is configured, so the freeze's commit has no backup beyond this clone")
            for p in problems:
                emit(f"{p['path']}: {p['msg']}")
            for u in undecided:
                emit(f"undecided: {u}")
            out["session_steps"] = list(SESSION_STEPS)
            emit("the session's own, which this command cannot see; the freeze's report answers each:")
            for s in SESSION_STEPS:
                emit(f"  [ ] {s}")
            emit(f"flow state --check: {len(problems)} failure(s); checked {', '.join(checked)}"
                 + (f"; {len(undecided)} not decided" if undecided else "")
                 + f"; {len(SESSION_STEPS)} step(s) above are the session's own")
            if problems or undecided:  # a failure exits 1; else a part not decided exits 2, never read as clean
                out["ok"], not_run = False, not problems
        elif a.cmd == "doctor":
            items = doctor(cfg, today)
            mech = [it for it in items if it["fix"] is not None]
            hand = [it for it in items if it["fix"] is None]
            remarks = [{"path": it["path"], "text": it["remark"]} for it in items if it["remark"]]  # always printed, never a thing for the hand
            out["remarks"] = remarks
            if a.fix:
                fixed, hand, changed, written = doctor_fix(cfg, items)
                out["fixed"] = dict(fixed)
                out["written"] = {"edits": sum(fixed.values()), "records": len(changed), "classes": dict(fixed)}
                if a.all:
                    for it in mech:
                        emit(f"{it['path']}: {it['was']} — {it['now']}")
                if fixed:
                    emit(f"wrote {sum(fixed.values())} mechanical edit(s) in {len(changed)} record(s)")
                for cls, n in sorted(fixed.items(), key=lambda x: (-x[1], x[0])):
                    emit(f"fixed {n}: {DOCTOR_CLASSES[cls]}")
                state, forms, why = fix_offered(cfg)
                out["offered"] = {"state": state, "forms": forms, "why": why} if forms else None
                if forms and state == "hand":
                    emit(f"[evidence] offered not written in flow.toml: {why}; {', '.join(forms)} to be added by hand")
                elif forms:
                    emit(f"wrote [evidence] offered in flow.toml: " + (f"the key, with {', '.join(forms)}" if state == "absent" else f"{', '.join(forms)} added"))
                if fixed:
                    emit(f"index refreshed: {rel(cfg, cfg.index)}")
                    out["log"] = None
                    try:  # one entry a run, naming each class and its records as the freeze check reads a record named
                        if not cfg.log:
                            raise Refused("no log is bound (`[paths] log`)")
                        insert_entry(cfg, bound_log(cfg), doctor_entry(fixed, changed, written, today, top_state(bound_log(cfg)), state in ("absent", "lacks")), today)
                        out["log"] = rel(cfg, cfg.log)
                        emit(f"log entry added at the top of {rel(cfg, cfg.log)}: the classes written and the records, so the freeze check reads them as named")
                    except Refused as e:  # the records are written: the session names them in its own entry
                        emit(f"no log entry added ({e}): name the records in the session's own entry")
            else:
                summary = Counter(it["cls"] for it in mech)
                out["summary"] = dict(summary)
                out["mechanical"] = [{"path": it["path"], "was": it["was"], "now": it["now"], "class": it["cls"]} for it in mech]
                if a.all:
                    for it in mech:
                        emit(f"{it['path']}: {it['was']} — {it['now']}")
                for cls, n in sorted(summary.items(), key=lambda x: (-x[1], x[0])):
                    emit(f"{n} × {DOCTOR_CLASSES[cls]}")
                if mech:
                    emit(f"`flow doctor --fix` writes these {len(mech)} edit(s) in place" + ("" if a.all else "; `--all` lists each"))
            for rm in remarks:
                emit(f"{rm['path']}: {rm['text']}")
            out["problems"] = [{"code": "DOCTOR", "id": None, "path": it["path"], "msg": f"{it['was']} — {it['now']}"} for it in hand]
            for it in hand:
                emit(f"{it['path']}: {it['was']} — {it['now']}")
            out["notes"] = doctor_notes(cfg)  # never a failure: a key an earlier init did not write, and its default
            for n in out["notes"]:
                emit("note: " + (n["text"] if "text" in n else
                                 f"flow.toml has no {n['key']}, which `flow init` writes now ({n['default']}); read by {n['reads']}; "
                                 + (n["fix"] + "; " if "fix" in n else "") + "to decline it, keep it commented in its table, as `flow init` writes it"))
            out["card_notes"] = doctor_card_notes(cfg)  # never a failure either: counts, `--all` listing the records
            for n in out["card_notes"]:
                if n["count"]:
                    emit(f"note: {n['text']}" + ("" if a.all else "; `--all` lists them"))
                    for x in n["records"] if a.all else []:
                        emit(f"  {x['id']} — {x['title']}" + (f" ({x['length']} characters)" if "length" in x else ""))
            emit(f"flow doctor: {len(hand)} thing(s) for the hand" + (f" and {len(mech)} mechanical edit(s)" if mech and not a.fix else "")
                 + (f"; {len(out['notes'])} optional key(s) the current init writes, noted" if out["notes"] else "")
                 + ("; settle each by hand from its line, then `flow index` and `flow check`" if hand else
                    "; then `flow check`" if a.fix else ""))
            if hand or (mech and not a.fix):
                out["ok"] = False
        elif a.cmd == "state":
            lines, more = state_lines(cfg, a.frm, a.budget, recs, today)
            behind = kit_behind(cfg) if not a.frm else None
            out["kit_behind"] = behind
            out["parameters"] = parameters(cfg) if not a.frm else None
            out["script_version"] = cfg.script_version
            lines = ([behind] if behind else []) + lines
            out["lines"], out["next_from"] = lines, more
            for ln in lines:
                emit(ln)
            if more is not None:
                emit(f"…output budget reached; continue with --from {more}")
        elif a.cmd == "log":
            _JOURNAL.clear()
            try:
                written, said = (cmd_log_add if a.log_cmd == "add" else cmd_log_archive)(cfg, a, today)
            except BaseException:
                rollback()  # the log and its archive files are written whole or not at all
                raise
            _JOURNAL.clear()
            out["written"] = [rel(cfg, p) for p in written]
            emit(said)
        elif a.cmd == "reflow" and a.write:
            written, same, problems, left = reflow_write(cfg, a.write)
            out["written"], out["unchanged"], out["problems"] = written, same, problems
            if left:
                out["left_out"] = left
                emit(left)
            for w in written:
                emit(f"reflowed {w}")
            for p in problems:
                emit(f"{p['path']}: refused, put back as it was: {p['msg']}")
            emit(f"flow reflow --write: {len(written)} file(s) rewritten, {len(same)} already one sentence per line, {len(problems)} refused; "
                 f"reflow via {cfg.reflow_source}" + ("" if mdlint_present(cfg) else "; markdownlint ABSENT, so the files are not linted"))
            if problems:
                out["ok"] = False
        elif a.cmd == "reflow":
            problems, said = cmd_reflow(cfg, a)
            out["problems"], out["coverage"] = problems, said
            for p in problems:
                emit(f"{p['path']}: {p['msg']}")
                for line in p.get("becomes", []):
                    emit(f"    becomes: {line}")
            emit(f"flow reflow: {sum(p['code'] == 'REFLOW' for p in problems)} line(s) not one sentence per line"
                 + (f", {sum(p['code'] == 'MARKDOWNLINT' for p in problems)} new markdownlint violation(s)" if a.as_ else "") + f"; {said}")
            if problems:
                out["ok"] = False
        elif a.cmd == "directions":
            out["text"] = render_directions(recs)
            emit(out["text"].rstrip("\n"))
        elif a.cmd == "tags":
            tags, untagged = cmd_tags(cfg, recs, a, today)
            out["tags"], out["untagged"] = tags, untagged
            out["lines"] = [f"{t} ({len(ids)}): {', '.join(ids)}" for t, ids in tags.items()] + [f"(none) ({len(untagged)}): {', '.join(untagged) or '-'}"]
            for ln in out["lines"]:
                emit(ln)
        elif a.cmd == "report":
            data, lines = cmd_report(cfg, recs, a, today)
            out.update(data)
            if not quiet and not as_json:
                print("\n".join(lines))
        elif a.cmd == "touched":
            rows, said, moved = cmd_touched(cfg, recs, a, today)
            out["touched"], out["base"], out["reranked_only"] = rows, said, moved
            if a.ids:
                emit(" ".join(x["id"] for x in rows))
            else:
                for x in rows:
                    emit(f"{x['id']} — {x['title']} ({x['type']}, {x['state']})" if x["type"] else f"{x['id']} — gone ({x['path']})")
                emit(f"{len(rows)} record(s) changed {said}" + (", not named by a line the log gained since" if a.unnamed else ""))
                if moved:
                    emit(f"re-ranked only: {', '.join(moved)}")
        elif a.cmd == "about":
            lines, keys = cmd_about(cfg, recs, a, today)
            out.update(keys)
            if not quiet and not as_json:
                print("\n".join(lines))  # the blank lines between the sections are printed, which `emit` leaves out
        elif a.cmd == "parts":
            lines, keys, failed = cmd_parts(cfg, recs, a)
            out.update(keys)
            for ln in lines:
                emit(ln)
            if failed or (a.strict and keys["missing"]):
                out["ok"] = False
        elif a.cmd == "artifacts" and a.uncited is not None:
            places, cited, unanchored = cmd_uncited(cfg, recs, a.uncited)
            out.update(path=norm_path(a.uncited), uncited=[{k: p[k] for k in ("line", "kind", "anchor", "text")} for p in places], cited=cited, unanchored=unanchored)
            for p in places:
                emit(f"{out['path']}:{p['line']}: {p['kind']} — {p['text']}")
            emit(f"{len(places)} place(s) of {out['path']} no finding cites; {cited} cited; {len(unanchored)} finding(s) cite the file with no anchor")
        elif a.cmd == "artifacts":
            arts = cmd_artifacts(cfg, recs, a, today)
            out["artifacts"] = arts
            out["lines"] = [f"{x['path']}{'' if x['exists'] else '  MISSING'} — " + ", ".join(f"{y['id']} ({y['via']})" for y in x["records"]) for x in arts]
            for ln in out["lines"]:
                emit(ln)
            emit(f"{len(arts)} path(s) referred to, {sum(not x['exists'] for x in arts)} missing")
        elif a.cmd == "forms":
            rows, d = cmd_forms(cfg, recs, a)
            out["forms"] = rows
            lines = form_lines(rows)
            if d is not None:
                out.update(drop=d["drop"], kept=d["kept"], left=d["left"], plan=d["plan"])
                lines += drop_lines(d)
            if a.plan is not None:
                text = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in d["plan"])
                if a.plan == "-":
                    lines = [json.dumps(x, ensure_ascii=False) for x in d["plan"]]  # the standard output holds the rows alone
                else:
                    Path(a.plan).write_text(text, encoding="utf-8")
                    out["plan_file"] = a.plan
                    lines.append(f"{len(d['plan'])} row(s) written to {a.plan}: `flow evidence --retire-from {a.plan}` applies them once each is read")
            out["lines"] = lines
            for ln in lines:
                emit(ln)
        elif a.cmd == "pages":
            out["pages"] = pages_manifest(cfg)
            if not as_json:
                print(json.dumps(out["pages"], ensure_ascii=False, indent=1))
        elif a.cmd == "graph":
            text, left = cmd_graph(cfg, recs, a, today)
            out["graph"] = text
            out["beyond_depth"] = left
            emit(text)
        elif a.cmd == "index":
            text = render_index(cfg, recs)
            out["text"] = text
            if a.print_:
                emit(text.rstrip("\n"))
            elif a.check:
                stale = not cfg.index.is_file() or cfg.index.read_text(encoding="utf-8") != text
                out["stale"] = stale
                emit(f"index {'STALE' if stale else 'fresh'}: {rel(cfg, cfg.index)}")
                if stale:
                    out["ok"] = False
            else:
                cfg.index.parent.mkdir(parents=True, exist_ok=True)
                write_whole(cfg.index, text)
                emit(f"wrote {rel(cfg, cfg.index)}")
        elif a.cmd == "check":
            problems, warnings, cov = validate(cfg, recs, today)
            problems = broken + problems
            out["problems"], out["warnings"], out["coverage"] = problems, warnings, cov
            for p in problems:
                emit(f"{p['path'] or p['id'] or '-'}: {p['code']} {p['msg']}")
            for w in warnings:
                emit(f"warning: {w}")
            counted = f", {cov['exceptions']} exception{'' if cov['exceptions'] == 1 else 's'}" if cov["exceptions"] else ""  # none counted, none said
            emit(f"flow check: {len(recs)} records of the kinds {', '.join(cov['kinds'])}; {len(problems)} problem(s), {len(warnings)} warning(s); "
                 + (f"evidence forms {', '.join(cov['forms'])}{counted}; resolver{'s' if len(cov['resolvers']) > 1 else ''} {', '.join(f'{f} {w}' for f, w in cov['resolvers'].items()) or 'none asked'}; "
                    f"probe evidence {f'via {cfg.probes}' if cov['probes'] else f'unchecked (register {cfg.probes} not found)' if cfg.probes else 'unchecked (no register bound)'}; " if cfg.has("finding") else "")
                 + f"reflow via {cov['reflow']}; markdownlint {'present' if cov['markdownlint'] else 'ABSENT'}")
            lc = cov["library"]
            emit("library: " + (f"none bound ({cfg.library_route}) — a cited key is not checked" if not cfg.library_cmd else
                                f"DID NOT ANSWER ({cfg.library_route})" if lc is None else
                                f"{lc['cited']} key(s) cited from the records, {lc['records']} record(s) citing"
                                + (", by read grade: " + ", ".join(f"{n} {g}" for g, n in sorted(lc["grades"].items())) if lc["grades"] else "")
                                + f"; {lc['excluded']} of them excluded cards; the papers' reference entries and the documents the library's scan binds are not read here; asked through {cfg.library_route}"))
            if cov["documents"]:
                dc = cov["documents"]
                emit(f"documents: {dc['files']} file(s) read, {dc['labelled']} labelled part(s), {dc['unlabelled']} held part(s) with no label "
                     f"({'a failure' if dc['strict'] else 'not a failure'}: [documents] strict is {str(dc['strict']).lower()}); "
                     "whether a part's text is its record's claim and whether unlabelled text states a result are not read")
            if problems:
                out["ok"] = False
                emit(f"to reproduce: `flow check{' --staged' if a.staged else ''}` at the project root, the flow skill's scripts/flow.py; "
                     "where no skill is loaded, `pre-commit run flow-check --all-files`")
        else:
            raise Refused("no command (see --help)")
    except Refused as e:
        out["ok"], not_run = False, isinstance(e, NotRun)
        out["problems"].append({"code": "REFUSED", "id": None, "path": None, "msg": str(e)})
        if not quiet and not as_json:
            print(f"flow: {'could not run' if not_run else 'refused'} — {e}", file=sys.stderr)
    if as_json and not quiet:
        print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    return (0 if out["ok"] else 2 if not_run else 1), out


# The words a session reaches for that are no command here, each with the way it goes (`unknown_command`).
USUAL_WORDS = {
    **dict.fromkeys(("done", "close", "finish", "complete"), "a task closes with `make T --resolution FILE` (or `abort T --reason R`), "
                    "a question with the finding that settles it, `answer Q --by F` or `finding TITLE --summary S --evidence FORM:TARGET… --answers Q`"),
    "capture": "an idea is minted by `idea TITLE --summary S`",
    "frame": "a question is minted by `question TITLE --summary S`, `--ref ID` for an idea, a finding or a question it comes from; `consume IDEA` closes an idea once it is fully processed",
    "refine": "a question's tasks are minted by `task TITLE --summary S --ref Q`, a sub-question by `question TITLE --summary S --ref Q`",
    "kill": "`remove ID --reason R` for an idea, an open question or a task never started; `abort T --reason R` for a started task",
    **dict.fromkeys(("out", "release", "putback"), "`return ID --note N` puts a held card back into its deck, `pass ID --to O --note N` moves a card to another deck"),
    **dict.fromkeys(("start", "take", "claim"), "`draw ID --owner O`"),
    **dict.fromkeys(("list", "ls", "search"), "`find` lists records, `state` prints the cold-start bundle"),
    "status": "`state` prints the cold-start bundle, `show ID` one record",
    **dict.fromkeys(("edit", "update"), "`set ID FIELD VALUE` changes a field, `note ID --body FILE` appends to a body"),
    **dict.fromkeys(("comment", "append"), "`note ID --body FILE` appends to a record's body"),
    "untag": "`tag ID -T` removes a tag, `tag ID +T` adds one",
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
        print(json.dumps({"ok": False, "command": command, "problems": [{"code": "REFUSED", "id": None, "path": None, "msg": msg}]},
                         ensure_ascii=False, indent=1))
    else:
        print(f"flow: {msg}", file=sys.stderr)


def main():
    """The command line; a crash exits 2, could not run, never 1, which says problems were found."""
    try:
        return _main()
    except Exception:
        traceback.print_exc()
        print("flow: could not run (the error above)", file=sys.stderr)
        return 2


def _main():
    if "--selftest" in sys.argv:
        return selftest()
    pre = argparse.ArgumentParser(add_help=False, allow_abbrev=False)  # `pass --to` is no abbreviation of `--today`
    pre.add_argument("--root")
    pre.add_argument("--json", action="store_true")
    pre.add_argument("--today")
    known, rest = pre.parse_known_args()
    # the global flags are read wherever they stand (`flow check --json` as well as `flow --json check`)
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
            print(INSTRUCTIONS.format(records=a.records, log_line=LOG_BOUND.format(log=a.log) if a.log else LOG_UNBOUND))
        return 0
    if rest[0] == "check" and build_parser().parse_args(rest).staged:
        try:
            root = Path(known.root).resolve() if known.root else find_root(os.getcwd())
        except Refused as e:
            refused(rest[0], str(e), known.json)
            return 2
        return check_staged(root, argv, known.json, "flow.toml")
    try:
        if rest[0] == "reflow" and not known.root:  # the prose check needs no bindings: the defaults where no flow.toml stands above
            try:
                root = find_root(os.getcwd())
            except Refused:
                root = Path(os.getcwd()).resolve()
            cfg = Config(root, bare=True)
        else:
            root = Path(known.root).resolve() if known.root else find_root(os.getcwd())
            cfg = Config(root)
    except Refused as e:
        refused(rest[0], str(e), known.json)
        return 2
    rc, _ = dispatch(cfg, argv)
    return rc


if __name__ == "__main__":
    sys.exit(main())
