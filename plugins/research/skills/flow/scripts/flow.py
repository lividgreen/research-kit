#!/usr/bin/env python3
"""flow — the CLI, validator and index for a typed flow of work.

Records live as one Markdown file each, front matter plus a prose body, under the
directory `flow.toml` names.  Six kinds:

  idea       a thought not yet formed, any card's early stage; open | consumed | removed
  task       a unit of work, across the main axis; open | done | aborted | removed  (closed tasks move
             to the archive); its tags say what it is, it may carry a due date and a post-done instruction
  question   what we have to answer to move the research; open | answered | wrong | impossible | removed;
             its body says what counts as an answer, and it may serve goals and directions
  finding    a claim that is true or false and names its conditions: each evidence item is form:target, or `stated`
             alone, the form one of [evidence] forms (the kit ships formal, statistical, peer-reviewed, stated,
             reference), resolved by its shape; the forms it carries are its trust, unless it carries an `exception`
             (a person's direction, in a note) that lets an item be of another form the flow knows; standing | removed
             (a card that should not stand, most often one wrongly created)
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
no --summary, and an idea, a question and a task with no --body (`-` for the standard input), a goal and a direction may have none:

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
  flow remove ID --reason R      idea(open) | question(any but removed) | task(open, never started) | finding(standing) -> removed;
                                 a finding that answered a question prints it with `flow reopen` and `flow remove`, the check failing it (V25)
  flow consume IDEA              an open idea whose consumed_by lists a card -> consumed: fully processed
  flow reach G --reason R  |  flow giveup G --reason R  |  flow drop D --reason R
  flow evidence F FORM:TARGET... evidence added to a standing finding: its trust raised
  flow evidence F --replace OLD NEW  |  flow evidence F --retire OLD --reason R    an item whose file is gone, swapped
                                 or retired, the dated note in the body keeping what it was
  flow evidence --from FILE | --replace-from FILE | --retire-from FILE  many findings in one run, FILE or `-` for the standard
                                 input holding one JSON object a line: {"id", "evidence"} adds items, {"id", "old", "new"}
                                 swaps one, {"id", "old", "reason"} retires one; every row checked first, one bad row writes nothing
  flow evidence --move OLD NEW | --move-from FILE  in every finding, a removed one too, each item under the path OLD, form:path,
                                 swapped for the same item under NEW (--move repeatable; FILE's rows {"old", "new"}):
                                 whole path components, the longest OLD winning, the pairs applied at once, all or none
  flow crosscheck F --by WHO --body FILE  |  flow crosscheck --from FILE    who read a standing finding beyond the session
                                 that minted it, and the day, in its `crosscheck`, FILE a dated note of what was opened and what was
                                 not checked; --from takes one JSON object a line, {"id", "by", "body"}, all or none.  A change of
                                 its title, summary or evidence clears it (a path's move keeps it), the clearing said and noted
  flow park ID --reason R --revival V [--tag T]  |  flow unpark ID [--note N]     an open question or an open task
  flow block ID [--add|--replace] --on X... --reason R     |  flow unblock ID [--on X] [--note N]
                                 X a task's or a question's id, a date alone (YYYY-MM-DD) or words
  flow rank ID N [--insert]  |  rank --set ID...  |  rank ID --clear     an open idea, question or task;
                                 the ranked list is the file `[paths] ranks` binds, which no record holds a place on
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
  flow run add [AGENT...] --role ROLE [--for ID...] [--produced ID...] [--outcome W] [--verdict ID:W[:changed]...]
               [--model M] [--effort E] [--harness H] [--session ID] [--rest] [--elsewhere]
                                 a line a run in the record of runs `[paths] runs` binds: the subagents named, --rest every
                                 pending one, --elsewhere a run outside this session, with none of them the session itself;
                                 what a run ran on is the harness's statement, read from the session's spool.  `flow run
                                 pending [--all]` lists the subagents with no line, --all the project's
                                 other sessions' too and the recorded runs with no outcome yet, `flow run list [--count|--sum]` the record,
                                 --sum what the runs cost, `flow run line` the line a log entry carries; a finding's mint appends the writer's line
  flow role [NAME] [--harness H] a read: the model and the effort `[roles]` and `[tiers]` of flow.toml bind for a role's dispatch,
                                 every role where NAME is not given
  flow batch FILE                many transitions of one card in one run, all or none: FILE, or `-`, holds one JSON
                                 object a line, {"do": COMMAND, ...}; one markdownlint run and one index rebuild
  flow restate ID --body FILE [--note WHY]   a live record's statement, its body before the first dated note, replaced by FILE's
                                 text, and a dated note appended that holds what it read; a question's `checked` moves to today

A transition that changes a record's state, or parks, unparks, blocks or unblocks it, names the records that refer
to it, which may need a follow-up; it refuses nothing for them.

Views: find, show, about, table (the hands, the decks and the piles as they lie), graph, state (the cold-start bundle), directions, tags, artifacts, parts, forms, index [--check | --print],
check; `pages` (the dashboard's page manifest); `--json` on every command.

  flow show ID... [--all | --budget N]  each record's file, standing and links; where its print is over `[read] budget` (14000 where unset) the
                                 front matter, standing and links are kept, the statement is cut at a line's end where it does not
                                 fit with them, and the dated notes that do not fit, newest first, are left out for one line that
                                 counts them; --all prints the whole file, --budget N another bound, and --json is always whole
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
                                 then markdownlint; `--under HEADING`: as standing at the end of DEST's section
                                 of that heading
`flow init [--records DIR] [--log FILE] [--owner O]... [--force]` writes a project's `flow.toml`, its
directories and its inbox, and prints the paragraph the project's instructions should carry.
A goal and a direction are minted and closed on the owner's word alone; a question names them by id in
`serves`, which their closing leaves as it is.
A referred work is not a record: it is a card in the reference library the project binds
(`[library] command` in `flow.toml`).  A record cites one by the library's cite prefix and the
card's key, and `check` asks the library whether each cited key exists and how it was read.
Exit 0 applied / 1 refused or a violation / 2 could not run.  `--selftest [K/N]` builds a
temporary tree, runs the happy path and then plants one defect per invariant; K/N runs the Kth of N shares of its sections.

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
import fnmatch
import functools
import hashlib
import html
import importlib.util
import io
import json
import os
import posixpath
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
import traceback
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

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
    "idea": ("id", "type", "state", "title", "summary", "source", "references", "value", "owner", "drawn", "started",
             "consumed_by", "closed", "origin", "created", "tags"),
    "question": ("id", "type", "state", "title", "summary", "references", "size", "value", "owner", "drawn", "started", "checked",
                 "parked",
                 "blocked_by", "serves", "answered_by", "closed", "origin", "source", "created", "tags"),
    "task": ("id", "type", "state", "title", "summary", "references", "size", "value", "owner", "drawn", "started", "due", "after",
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
READ_BUDGET, READ_BUDGET_MIN = 14000, 2000  # the characters a read prints before it cuts, `[read] budget`, and the least it may be set to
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
    "paper": "a reference like any other", "rank": "the ranks file",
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
            "and a restart of the session; for remote hooks, the kit's `rev` set by hand (`prek autoupdate` or `pre-commit autoupdate` moves every repository's `rev` in the file)")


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
    return (f"the setup was last brought to {cfg.kit_release}; this is {cfg.script_version}: run `/research:migrate` before the records are "
            "committed, since a hook pinned at the older release can refuse what this one writes")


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


# The tables of flow.toml and, in each, the type of every key whose reader would take another for granted; `*` is every key
# of the table.  A key with a refusal of its own where it is read (`[card]`, `[read]`, `[roles]`, …) is not listed, and a key
# the flow does not read is left alone (`flow doctor` notes it).
BINDING_TYPES = {
    "paths": dict.fromkeys(("records", "index", "archive", "directions", "inbox", "ranks", "log", "log_archive",
                            "reflow_module", "markdownlint_config"), "string"),
    "prefixes": {**dict.fromkeys(TYPES, "string"), "id_width": "integer"},
    "hand": {"*": "integer", COMMON: None},  # a hand named COMMON has a refusal of its own
    "question": {"sizes": "words"},
    "evidence": {"probes": "string", "row_id": "string", "forms": "words", "offered": "words", "statement_words": "words"},
    "library": {"command": "words"},
    "index": {"recent_findings": "integer", "oldest_ideas": "integer"},
}


def _strings(v):
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _whole(v):
    """A whole number, `4.0` too, or a string that `int` reads as one, which loads as that number."""
    if isinstance(v, str):
        try:
            int(v)
        except ValueError:
            return False
        return True
    return isinstance(v, float) and v.is_integer() or isinstance(v, int) and not isinstance(v, bool)


# each type's test and the words its refusal uses
BINDING_KINDS = {
    "string": (lambda v: isinstance(v, str), "a string"),
    "integer": (_whole, "a whole number"),
    "words": (lambda v: isinstance(v, str) or _strings(v), "a string or a list of strings"),
}


def misplaced(key, value, belongs):
    """The refusal of a value of flow.toml that is not of its key's type."""
    return f"flow.toml: `{key}` is {json.dumps(value, default=str, ensure_ascii=False)}, where {belongs} belongs"


def directory_log(root, log):
    """The refusal of a `[paths] log` that names a directory of the project at `root`, else None."""
    if log and os.path.isdir(os.path.join(root, log)):  # a name no file system takes is not asked about: `isdir` says no
        return misplaced("[paths] log", log, "a file's path, not a directory's,")
    return None


def check_binding_types(raw, root):
    """Each table and key of BINDING_TYPES held to its type, a path of `[paths]` to holding no NUL character and `[paths] log`
    to naming no directory of the project at `root`: the first that is not is refused."""
    for table, keys in BINDING_TYPES.items():
        held = raw.get(table, {})
        if not isinstance(held, dict):
            raise Refused(misplaced(table, held, "a table") + f": write `[{table}]` and its keys under it")
        for key, value in held.items():
            kind = keys.get(key, keys.get("*"))
            if kind and not BINDING_KINDS[kind][0](value):
                raise Refused(misplaced(f"[{table}] {key}", value, BINDING_KINDS[kind][1]))
            if table == "paths" and (kind or key == "runs") and isinstance(value, str) and "\0" in value:
                raise Refused(misplaced(f"[{table}] {key}", value, "a path with no NUL character"))
    if why := directory_log(root, raw.get("paths", {}).get("log")):
        raise Refused(why)


class Config:
    @property
    def machine_checked(self):
        """The forms a command resolves in this project: `formal` only where its resolver is bound or found and not switched off
        (`formal = []`, or no formal.toml and no plugin), another form where one is bound; what `--crosscheck owed` counts as machine-checked."""
        return tuple(f for f, (c, _) in self.resolvers.items() if c)

    linked = False  # True under `check --staged`: its checkout of the index holds what git ignores as a link into the working tree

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
        check_binding_types(raw, self.root)
        # the research-kit release the setup last brought the project to, and this script's own
        kit = raw.get("kit", {})
        self.kit_release = kit.get("release") if isinstance(kit, dict) else None
        if self.kit_release is not None and not (isinstance(self.kit_release, str) and release_key(self.kit_release)):
            raise Refused(f"flow.toml: [kit] release {self.kit_release!r} is no release tag (vN.N.N): it names the release "
                          "the setup last brought the project to, which the verify step of `/research:migrate` moves")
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
        # the record of runs, one line a run in a file a month; unbound (None), no record is kept
        self.runs = None
        runs = paths.get("runs")
        if runs is not None:
            at = self.root / runs if isinstance(runs, str) else None
            if at is None or not runs.strip() or os.path.isabs(runs) or posixpath.isabs(runs) or self.root.resolve() == at.resolve() \
                    or not (self.linked or at.resolve().is_relative_to(self.root.resolve())) or any(p.is_file() for p in (at, *at.parents)):
                raise Refused(f"flow.toml: [paths] runs {runs!r} is not a directory of the project, written from the project root "
                              f"and inside it (`{rec_dir}/runs`)")
            self.runs = at
        # the roles a run is recorded under, each with its outcomes, and what `[roles]` and `[tiers]` bind for a dispatch
        self.roles, self.role_bindings, self.tiers = role_tables(raw)
        # what the person drops between sessions, read at the start of the next one (the `whatsnext` skill)
        self.inbox = self.root / paths.get("inbox", "INBOX.md")
        # the ranked list, first to last, one card a line: a file of its own, no record holding its place on it
        self.ranks = self.root / paths.get("ranks", f"{rec_dir}/RANKS.md")
        self.log = self.root / paths["log"] if paths.get("log") else None
        # where `flow log archive` moves the log's old entries, one file per month: beside the log unless bound
        self.log_archive = self.root / paths["log_archive"] if paths.get("log_archive") else \
            self.log.with_name(self.log.stem + "-archive") if self.log else None
        self.reflow_module = paths.get("reflow_module")
        self.abbreviations = reflow_abbreviations(raw, "flow.toml")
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
        sizes = raw.get("question", {}).get("sizes", ["small", "medium", "large"])
        self.sizes = tuple([sizes] if isinstance(sizes, str) and sizes else sizes)  # one string is one size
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
        # [read]: the characters a read prints before it cuts (`flow state`, `flow show`, `flow about`, `flow find` in pages); 14000 where unset
        read = raw.get("read", {})
        if not isinstance(read, dict):
            raise Refused("flow.toml: [read] is a table of budget, a number of characters")
        budget = read.get("budget", READ_BUDGET)
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < READ_BUDGET_MIN:
            raise Refused(f"flow.toml: [read] budget {budget!r} is not a whole number of characters ({READ_BUDGET_MIN} or more)")
        self.read_budget = budget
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
            self._reflow = fn or (lambda t: _builtin_reflow(t, self.abbreviations))
        return self._reflow(text)

    @property
    def reflow_source(self):
        if self.reflow_module and (self.root / self.reflow_module).is_file():
            return self.reflow_module
        return f"built-in with {len(self.abbreviations)} abbreviation(s) of the project's" if self.abbreviations else "built-in"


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
    __slots__ = ("path", "fm", "body", "ranks")

    def __init__(self, path, fm, body):
        self.path, self.fm, self.body = path, fm, body
        self.ranks = None  # the ranked list a loaded record answers its `rank` from; none for a record read alone

    @property
    def id(self):
        return self.fm.get("id")

    @property
    def type(self):
        return self.fm.get("type")

    def __getitem__(self, k):
        if k == "rank" and self.ranks is not None:  # a card's place on the ranked list, counted from 1, or None: no record holds it
            return self.ranks.place(self.fm.get("id")) if self.fm.get("type") in CARDS else None
        return self.fm.get(k)


class Ranks:
    """The ranked list as the ranks file holds it: the ids first to last, and the lines of the file that are no item."""

    def __init__(self, ids=(), bad=()):
        self.ids, self.bad = list(ids), list(bad)

    def place(self, id_):
        """The place of a card among the items, counted from 1; None where it is not in the list."""
        return self.ids.index(id_) + 1 if id_ in self.ids else None


class Recs(dict):
    """The records of a tree by id, with the tree's ranked list beside them."""
    ranks = None


RANKS_TITLE = "# Ranks"
RANKS_INTRO = "The ranked list, first to last, one card a line, written by `flow rank` and by a card's closing."
RANKS_ITEM = re.compile(r"^- (\S+)\s*$")


def ranks_text(ids):
    """The ranks file's text: the title, its paragraph, and one `- ID` a line; an empty list is the first three lines alone."""
    return "\n".join([RANKS_TITLE, "", RANKS_INTRO] + ([""] + [f"- {i}" for i in ids] if ids else [])) + "\n"


def parse_ranks(text):
    """The ranked list read from the ranks file's text: the kit's own title and paragraph (`RANKS_TITLE`, `RANKS_INTRO`) are passed
    where they stand first, then each line that is not blank is an item `- ID`, or is put down as a line that is no item (its
    number, from 1): any other line, one directly under the paragraph included, is a line the next write would drop."""
    lines = text.removeprefix("\ufeff").split("\n")
    ids, bad, i = [], [], 0
    for kit_line in (RANKS_TITLE, RANKS_INTRO):
        while i < len(lines) and not lines[i].strip():
            i += 1
        if i < len(lines) and lines[i].strip() == kit_line:
            i += 1
    for n in range(i, len(lines)):
        if not lines[n].strip():
            continue
        m = RANKS_ITEM.match(lines[n])
        if m:
            ids.append(m.group(1))
        else:
            bad.append((n + 1, lines[n]))
    return Ranks(ids, bad)


def read_ranks(cfg, text=None):
    """The ranked list of the tree `cfg` binds: an empty one where its file is missing."""
    if text is None:
        if not cfg.ranks.is_file():
            return Ranks()
        try:
            text = cfg.ranks.read_text(encoding="utf-8")
        except UnicodeDecodeError as e:
            raise Refused(f"{cfg.ranks}: not UTF-8 ({e.reason} at byte {e.start})")
    return parse_ranks(text)


def ranks_of(cfg, recs):
    """The ranked list loaded with `recs`, or, for a dict that was not loaded by `load_all`, the file's."""
    held = getattr(recs, "ranks", None)
    return held if held is not None else read_ranks(cfg)


def refuse_bad_ranks(cfg, ranks):
    """A write of the ranks file refused while the file holds a line that is no item: the kit rewrites the file from its items,
    so the line would be dropped.  Each such line is named, one a line, the way V14 names it."""
    if ranks.bad:
        where = rel(cfg, cfg.ranks)
        raise Refused("\n".join(f"{where}:{n} is no item (`{text.rstrip()}`): make it `- ID` or delete it, then run the command again" for n, text in ranks.bad))


def write_ranks(cfg, ranks):
    """The ranks file written once, journaled, where its text is not what it holds: a missing file is made.  Refused, nothing
    written, where the file holds a line that is no item."""
    refuse_bad_ranks(cfg, ranks)
    text = ranks_text(ranks.ids)
    old = cfg.ranks.read_text(encoding="utf-8") if cfg.ranks.is_file() else None
    if old == text:
        return
    make_dirs(cfg.ranks.parent)
    _JOURNAL.append(("file", cfg.ranks, old))
    write_whole(cfg.ranks, text)


def with_rank(r):
    """A record's front matter as the model before this one wrote it, the `rank` of an idea, a question or a task answered from
    the ranked list and put where it stood: what a reader sees of a card (`flow show`, `--json`)."""
    if r.type not in CARDS:
        return dict(r.fm)
    nxt = {"idea": "consumed_by", "question": "serves", "task": "parked"}[r.type]
    out = {}
    for k, v in r.fm.items():
        if k == nxt:
            out["rank"] = r["rank"]
        if k != "rank":
            out[k] = v
    out.setdefault("rank", r["rank"])
    return out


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
    recs = Recs()
    recs.ranks = read_ranks(cfg)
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
        r.ranks = recs.ranks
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


# The files one transition has touched, oldest first, so a transition refused halfway is undone whole:
# ("file", path, its text before or None where it did not exist), ("move", source, destination) and ("run", path, the bytes appended,
# the file's size before, whether the file was made, the directories made).
_JOURNAL = []


def rollback():
    """Undo what the journal records, newest first, and empty it.  A file that cannot be put back stops no other from
    being restored: the first such error is raised at the end."""
    failed, keep = None, _BATCH[0]["mark"] if _BATCH[0] else 0
    while len(_JOURNAL) > keep:
        entry = _JOURNAL[-1]  # taken off once undone: an undo that is cut short is done again
        if _BATCH[0] and entry[0] != "run":  # a run's file is undone by its own lines alone, never put back whole
            _BATCH[0]["touched"].add(entry[1])
        try:
            if entry[0] == "run":
                unappend(*entry[1:])
            elif entry[0] == "file":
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
        _JOURNAL.pop()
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
                "MD024": "MD024: another heading of the file reads the same, perhaps in a dated note above or below: name yours otherwise.",
                "MD033": "MD033: angle brackets in prose are read as HTML: put the text between backticks, as `<id>`.",
                "MD034": "MD034: a bare address in prose: write `<https://example.org>` (a URL with its scheme) or `<name@example.org>`, or put it between backticks."}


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
    if _BATCH[0]:  # linted once, at the batch's end
        for path, text in texts.items():
            make_dirs(path.parent)
            _JOURNAL.append(("file", path, path.read_text(encoding="utf-8") if path.is_file() else None))
            write_whole(path, text)
        return
    before = lint_files(cfg, [path for path in texts if path.is_file()])
    for path, text in texts.items():
        make_dirs(path.parent)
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
    """The file replaced in one step, its mode kept: a reader never sees it half-written, and a failure leaves the old file."""
    hold_file(path)
    replace_file(path, lambda tmp: tmp.write_text(text, encoding="utf-8"), path.stat().st_mode if path.is_file() else None)


def undo_hold():
    """Every file a stopped command wrote, moved, made or removed as it stood, its lines of the record of runs taken out and the
    directories it made removed.  A file that cannot be put back stops no other: the first such error is raised at the end."""
    held, failed = _HOLD[0], None
    for run in reversed(held["runs"]):  # the newest first: taking an earlier line out moves the later ones
        try:
            unappend(*run)
        except OSError as e:
            failed = failed or e
    for path, was in held["files"].items():
        try:
            put_back(path, was)
        except OSError as e:
            failed = failed or e
    prune_dirs(held["made"])
    if failed:
        raise failed


@contextlib.contextmanager
def writing():
    """A writing command: stopped by SIGINT or SIGTERM before `commit`, what it wrote is undone, with the signals held off."""
    with batch_signals() as hush:
        _HOLD[0] = {"files": {}, "made": [], "runs": [], "hush": hush, "done": False}
        try:
            yield
        except KeyboardInterrupt:
            while not _HOLD[0]["done"]:
                try:  # begun again where a second signal cuts in before the first is held off
                    hush()
                    undo_hold()
                    break
                except KeyboardInterrupt:
                    pass
            _BATCH[0] = None
            _JOURNAL.clear()
            raise
        finally:
            _HOLD[0] = None


def commit(whole=False):
    """The whole write stands: from here to the command's end no signal is taken, so it is done with its index.  A batch's row
    commits nothing; its run does (`whole`)."""
    if _HOLD[0] and (whole or not _BATCH[0]):
        _HOLD[0]["hush"]()
        _HOLD[0]["done"] = True
        _SAID[0] = ""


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
    check_card_body(type_, body)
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
    make_dirs(cfg.archive)
    if dest.exists():
        raise Refused(f"{rel(cfg, dest)} already exists: the archive holds a file of that name")
    _JOURNAL.append(("move", rec.path, dest))
    hold_file(rec.path)
    hold_file(dest)
    shutil.move(str(rec.path), str(dest))
    rec.path = dest


BODY_HELP = "a file whose text is the body; `-` reads it from the standard input"
RESOLUTION_HELP = "a file whose text is appended under the date as the resolution; `-` reads it from the standard input"
TEXT_OPENING = 30  # the characters quoted of a text given where a file is asked


def reads_as_text(flag, value):
    """The refusal for a value given where a file is asked that names no file and holds a space or a line break, so it is the text
    itself; None for any other.  The value is never printed whole."""
    if value == "-" or os.path.exists(value) or not re.search(r"[ \r\n]", value):  # `os.path.exists`: a name too long is no file
        return None
    opening = " ".join(value.split())[:min(TEXT_OPENING, len(value) // 2)].rstrip()
    return (f"{flag} takes a file's path, and what was given reads as text ({len(value)} characters, opening \"{opening}…\"): write it to a file"
            + (", or use a row of flow batch, which takes the text" if flag in ("--body", "--resolution") else ""))


def read_body(path, flag="--body"):
    """A body's text from the file named, or from the standard input for `-`, so a one-off body needs no scratch file; in a
    batch, the text the row gives."""
    if _BATCH[0] and path in _BATCH[0]["texts"]:
        return _BATCH[0]["texts"][path]
    if not path:
        return ""
    if why := reads_as_text(flag, path):
        raise Refused(why)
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


# A line that opens a dated note: the day, a dash, a space (`append_note` writes every note so); a line that opens with a date and
# no dash ("2026-03-02 is the deadline") is the text's own, in a statement and in a note alike.
NOTE_START = re.compile(r"\d{4}-\d{2}-\d{2} — ")


def dated_notes(body):
    """The notes of a body: the text from a line that opens `YYYY-MM-DD — ` to the next such line, one string each."""
    notes = []
    for line in body.split("\n"):
        if NOTE_START.match(line):
            notes.append(line)
        elif notes:
            notes[-1] += "\n" + line
    return notes


def statement_of(body):
    """The statement of a body, the text before its first dated note, without the blank lines around it, and where the notes begin:
    (the statement, the line the first note opens at, or the number of lines where there is none).  The rest is the history."""
    lines = body.split("\n")
    first = next((i for i, l in enumerate(lines) if NOTE_START.match(l)), len(lines))
    return "\n".join(lines[:first]).strip("\n"), first


def check_card_body(type_, body):
    """The body an idea, a question and a task are minted with: written first, the title and the summary derived from it; a body
    that is empty or blank is refused, for these three kinds alone (a finding, a goal and a direction mint as they did)."""
    if type_ in CARDS and not (body or "").strip():
        raise Refused(f"{kind_word(type_)} is minted with its body, --body FILE or --body - with the text piped in: the body is written first, "
                      "and the title and the summary are derived from it")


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
EV_ANCHORED = re.compile(r"^([^#\s]+\.(?:md|tex))#(.+)$")  # a document and an anchor: a row, a statement or a heading
EV_PROBE = re.compile(r"^([^#\s]+/[^/#\s]+\.py)$")
EV_URL = re.compile(r"^[a-z][a-z0-9+.-]*://|^(?:mailto|doi|urn):", re.I)  # a scheme: the target is no repository path
EV_KEY = re.compile(r"^([a-z0-9][a-z0-9-]*)(?:#([a-z0-9][a-z0-9-]*))?$")  # a library key, with an extract after `#`
FORM_WORD = re.compile(r"^[a-z][a-z0-9-]*$")
LINK = re.compile(r"\]\((?:<([^>]+)>|([^)\s]+))\)")  # a Markdown link's target, in angle brackets where it holds a space


# The one form whose item may be the bare word: a fact the project was told and cannot validate needs no reference.
BARE_FORM = "stated"


def split_evidence(item):
    """(form, target) of an evidence item `form:target`; None where it carries no form.  The bare word of BARE_FORM is an item
    with no target, ("stated", ""): the one form that needs none."""
    if str(item) == BARE_FORM:
        return BARE_FORM, ""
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


def lacks_crosscheck(r):
    """A standing finding that carries no crosscheck: what `flow find --crosscheck none` lists."""
    return r.type == "finding" and r["state"] == "standing" and r["crosscheck"] is None


def owes_crosscheck(cfg, r):
    """A finding that lacks a crosscheck and carries no machine-checked form: what `flow find --crosscheck owed` lists."""
    return lacks_crosscheck(r) and not set(forms_of(r)) & set(cfg.machine_checked)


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
    if s is None or not s[1] or s[0] in opaque or EV_URL.match(s[1]) or outside_tree(s[1]):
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


def tex_labels(text):
    """The labels of a LaTeX document, `\\label{…}`, in its order: the names of its parts, their numbers being the typesetter's.  A run
    of blanks or a line's end inside one is one space; a macro's parameter is no label."""
    found = re.findall(r"\\label(?:\[[^\]]*\])?\s*\{([^{}]*)\}", tex_bare(text))
    return [" ".join(x.split()) for x in found if x.strip() and "#" not in x]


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
    text = _cached(cache, f, lambda: f.read_text(encoding="utf-8", errors="replace" if f.suffix == ".tex" else "strict"))
    if f.suffix == ".tex":
        labels = _cached(cache, (f, "#"), lambda: tex_labels(text))
        anchor = " ".join(anchor.split())
        if anchor in labels:
            return None
        if cfg.ev_stmt.match(f"x.md#{anchor}") or anchor.startswith("§"):
            return f"{anchor} is a number, which {doc}, a LaTeX document, leaves to the typesetter: cite its label, {doc}#LABEL"
        near = difflib.get_close_matches(anchor, labels, n=1, cutoff=0.6)
        return f"{doc} has no \\label{{{anchor}}}" + (f"; the nearest is {near[0]}" if near else "")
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
    existence and anything else unchecked.  The bare `stated` is held to the form alone: it names nothing to resolve."""
    s = split_evidence(item)
    if s is None:
        return (f"no form: an item is form:target, or `{BARE_FORM}` alone, the form one of {', '.join(cfg.forms)} "
                "(`flow doctor` names the prefix an older item takes)")
    form, target = s
    if form not in cfg.forms:
        if not exception:
            return (f"form {form!r} is not one [evidence] forms lists ({', '.join(cfg.forms)}): a finding outside them carries an exception, "
                    "on a person's direction (`flow finding … --exception NOTE`, or `flow set ID exception NOTE` on a standing one)")
        if form not in known_forms(cfg):
            return (f"form {form!r} is not one the flow knows ({', '.join(known_forms(cfg))}): an exception lets in a form the flow knows, "
                    "and a project binds a form of its own under [evidence.resolvers]")
    if not target:  # the bare `stated`: no reference, so nothing to resolve
        return None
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
        out.append(f"parked since {p.get('date')} — {str(p.get('reason', '')).split('. ')[0]}")
    left = index_waits_on(cfg, recs, r)
    if left:
        b = r["blocked_by"]
        out.append(f"blocked on {', '.join(left)}, since {b.get('date')} — {str(b.get('reason', '')).split('. ')[0]}")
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


def validate(cfg, recs, today, unread_ids=()):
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
    coverage["stated_bare"] = sum(e == BARE_FORM for r in live_findings for e in items_of(r))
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
        if t == "task" and r["state"] == "open" and r["due"] is not None and ISO.match(str(r["due"])) and str(r["due"]) < today:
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
                                f"(`flow task TITLE --summary S --body FILE --ref {r.id}`), park it, or `flow checked {r.id}`")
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
    # the ranked list: each item of the ranks file an open idea, question or task, named once
    rk, rpath, held = ranks_of(cfg, recs), rel(cfg, cfg.ranks), Counter()
    for i in rk.ids:
        held[i] += 1
        x = recs.get(i)
        why = (f"{i}, which is no record" if x is None else
               f"{i}, {kind_word(x.type)}: only ideas, questions and tasks are ranked" if x.type not in CARDS else
               f"{i}, which is {x['state']}: a closed card holds no rank" if not _rankable(cfg, x) else None)
        if why and held[i] == 1:
            problems.append({"code": "V14", "id": i if x is not None else None, "path": rpath, "msg": f"the ranks file names {why}"})
        if held[i] == 2:
            problems.append({"code": "V14", "id": i if x is not None else None, "path": rpath, "msg": f"the ranks file names {i} twice"})
    for n, line in rk.bad:
        problems.append({"code": "V14", "id": None, "path": rpath, "msg": f"{rpath}:{n} is no item of the ranked list"})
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
    problems += run_problems(cfg, recs, today, unread_ids)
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


def close_ranks(cfg, recs, r):
    """r taken off the ranked list, the ranks file written: the cards below it each move up by one place, no record written, each
    move recorded in _RERANKED.  A card not on the list changes nothing."""
    ranks = ranks_of(cfg, recs)
    if r.id not in ranks.ids:
        return
    here = ranks.ids.index(r.id)
    del ranks.ids[here]
    for n, i in enumerate(ranks.ids[here:], here + 1):
        _RERANKED.append((i, n + 1, n))
    write_ranks(cfg, ranks)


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
        raise Refused("a finding takes --evidence FORM:TARGET, one item or more (`stated` alone where there is no reference), "
                      "or --compose ID ID…, the findings it is made of")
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
    if q is not None:
        close_question(cfg, recs, q, "answered", today, by=f.id)
        ideas = [q] + ideas
    record_writer(cfg, f, today)  # last, so that a refusal above leaves no line
    return [f], ideas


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


def read_rows(source, what="rows", flag="--from"):
    """The text of a rows file, `-` the standard input; refused where it is no file or cannot be read."""
    if source == "-":
        return sys.stdin.read()
    if why := reads_as_text(flag, source):
        raise Refused(why)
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
        raise Refused("\"evidence\" is a list of one item or more, each a string FORM:TARGET or `stated`")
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


def file_rows(source, read, flag="--from"):
    """The rows of FILE (`-`, the standard input), each read by `read`: [(number, what it read)] for those that read, and
    [(number, the line, why)] for those refused.  A row's number is its line's in the file; a blank line is no row."""
    good, bad = [], []
    for n, line in enumerate(read_rows(source, flag=flag).splitlines(), 1):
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
        if recs[i]["state"] != "removed":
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
    good, bad = file_rows(source, replace_row, "--replace-from")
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
    good, bad = file_rows(source, retire_row, "--retire-from")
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
    """`flow evidence --move OLD NEW` (`given`, the command's pairs) or `--move-from FILE` (`source`): every item of a
    finding, a removed one too (its new item unresolved), under an OLD path swapped for the same item under its NEW, the pairs applied at once and so never chained.  Every
    pair is checked, every new item resolved as an added one is and no finding left holding one twice; then, nothing
    refused, the findings are written, each with one note.  Returns the answer's fields: `replaced` the items, `unchecked`
    the new items no resolver answered for (`why`, the first one's reason), `unmatched` the pairs that moved nothing."""
    rows, refused = [(None, pair) for pair in given or []], []

    def bad_pair(n, old, new, msg):
        return {**({} if n is None else {"row": n}), "old": old, "new": new, "msg": msg}

    if source is not None:
        rows, bad = file_rows(source, move_row, "--move-from")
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
        if f.type != "finding":
            continue
        items = list(f["evidence"] or [])
        hits = [(at, *m) for at, e in enumerate(items) if (m := moved_item(e, pairs))]
        if hits:
            moves[i] = items, [(at, new) for at, new, _ in hits]
            matched.update(key for _, _, key in hits)
    unmatched = [{"old": old, "new": new} for key, (_, _, old, new) in pairs.items() if key not in matched]
    if not matched and not refused:
        refused = [bad_pair(n, old, new, "no item of a finding is under OLD, and no other pair of the run matches one")
                   for _, n, old, new in pairs.values()]
    gone = {i for i in moves if recs[i]["state"] == "removed"}  # its evidence is history, which no resolver is asked about
    asked = ask_rows(cfg, recs, [(i, new) for i, (_, hits) in moves.items() if i not in gone for _, new in hits])
    held, swaps, unchecked = {}, {}, []
    for i, (items, hits) in moves.items():
        after = list(items)
        for at, new in hits:
            after[at] = new
        times = Counter(map(str, after))
        for at, new in [] if i in gone else hits:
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
    drawn, and a hand with no limit is refused.  With --dry-run the same cards are chosen and said, and none is written."""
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
        if not a.dry_run:
            draw_into(cfg, r, a.owner, today)
            drew.append(r)
        drawn.append({"id": r.id, "type": r.type, "rank": r["rank"], "title": r["title"]})
        walk.append(("drawn", drawn[-1]))
        n += 1
    unranked = sum(1 for r in recs.values() if r.type in CARDS and r["state"] == "open" and r["rank"] is None
                   and r["owner"] in (None, a.owner) and card_standing(cfg, recs, r, today) == ["ready"])
    _REFILL.clear()
    _REFILL.update({"owner": a.owner, "drawn": drawn, "skipped": skipped, "count": n, "limit": lim, "room": lim - n,
                    "walk": walk, "unranked_ready": unranked})
    return [], drew


def say_refill(cfg, recs, out, emit):
    """The lines of a refill, made or tried: each card drawn or passed over in rank order, then the hand."""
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
    if a.dry_run:
        raise Refused("--dry-run goes with --refill, whose cards it prints without drawing them: `flow draw --refill --owner O --dry-run`")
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
    t.fm.update({"state": state, "owner": None, "drawn": None, "parked": None, "blocked_by": None,
                 "closed": {"date": today, "reason": reason} if reason else {"date": today} if state == "done" else None})
    save(cfg, t)
    move_to_archive(cfg, t)
    close_ranks(cfg, recs, t)


def cmd_make(cfg, recs, a, today):
    """A task made: its resolution, what was done, appended under the date; it mints nothing, the follow-ups being
    minted after it (`flow task … --ref T`).  Any open task is closed, held or not: a task never drawn keeps the `drawn` and
    `started` it had, which are null."""
    t = get(recs, a.task, "task", ("open",))
    text = read_body(a.resolution, "--resolution")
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
        append_note(t, today, "resolution:", read_body(a.resolution, "--resolution"))
    close_task(cfg, recs, t, "aborted", today, a.reason)
    return [], [t]


def close_question(cfg, recs, q, state, today, reason=None, by=None):
    """A question closed: no task is asked about, since a question's closing is its own act and tasks stand across it."""
    q.fm.update({"state": state, "answered_by": by, "owner": None, "drawn": None, "parked": None, "blocked_by": None,
                 "closed": {"date": today, "reason": reason} if reason else None})
    save(cfg, q)
    close_ranks(cfg, recs, q)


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


def closing_words(q):
    """How a closed question stood, as the note of a reopening or a removal keeps it: its state, the finding that settled it,
    its closing's day and reason."""
    by, c = q["answered_by"], q["closed"]
    return (f"{q['state']}" + (f" by {by}" if by else "")
            + (f" ({c.get('date')}: {c.get('reason')})" if isinstance(c, dict) and c.get("reason") else ""))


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
    note = f"reopened: {a.reason.strip()}; it was {closing_words(q)}"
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
    i.fm.update({"state": "consumed", "owner": None, "drawn": None})
    save(cfg, i)
    close_ranks(cfg, recs, i)
    return [], [i]


_ORPHANED = []  # the answered questions a removed finding leaves, said in the command's output


def reopen_command(id_):
    """The command that opens a question again, its reason to be written by the session."""
    return f'`flow reopen {id_} --reason "REASON"`'


def remove_command(id_):
    """The command that removes a question that never was one; its reason to be written by the session."""
    return f'`flow remove {id_} --reason "REASON"`'


REASON_PLACEHOLDER = "REASON"  # what the printed `--reason "REASON"` forms carry; the transitions refuse it as a reason


def way_out_of_v25(id_):
    """The ways out of an answer by a removed finding, each with its command."""
    return (f"reopen the question ({reopen_command(id_)}), answer it again with a finding that stands, or, where it never was a question, "
            f"remove it with that reason ({remove_command(id_)})")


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
    if r.type == "finding":  # a finding wrongly created, or shown not to hold: removed, its card kept, what refers to it named by the notice
        if r["state"] != "standing":
            raise Refused(f"{r.id} is {r['state']} already")
        r.fm.update({"state": "removed", "closed": {"date": today, "reason": a.reason}})
        save(cfg, r)
        _ORPHANED.extend(sorted(q.id for q in recs.values() if q.type == "question" and q["state"] == "answered" and q["answered_by"] == r.id))
        return [], [r]
    if r.type not in ("idea", "question"):
        raise Refused(f"{r.id} is {kind_word(r.type)}: remove takes an open idea, a question not removed already, an open task never started or a standing finding")
    if r["state"] == "removed" or (r.type == "idea" and r["state"] != "open"):
        raise Refused(f"{r.id} is {r['state']} already")
    if r.type == "idea":
        r.fm.update({"state": "removed", "owner": None, "drawn": None, "closed": {"date": today, "reason": a.reason}})
        save(cfg, r)
        close_ranks(cfg, recs, r)
        return [], [r]
    if r["state"] != "open":  # a closed question that never was one: the note keeps the closing this one replaces
        append_note(r, today, f"removed: {a.reason.strip()}; it was {closing_words(r)}")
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
    one item does; a block that no longer holds is replaced, and one that never would is refused.  A block that holds is
    left as it is unless --add is given: the new items join those that hold, its date kept, its reason replaced, and one
    dated note says what it read.  With --replace the items and the reason replace those of a block that holds, its date
    kept, one dated note saying what it read; on a card that is not blocked it is a plain block."""
    r = waitable(recs, a.id)
    holds = blocked_now(cfg, recs, r, today)
    if a.add and a.replace:
        raise Refused("block takes --add or --replace, not both")
    if holds and not (a.add or a.replace):
        raise Refused(f"{r.id} is blocked already, on {', '.join(holds)}: `flow block {r.id} --add --on X --reason \"{REASON_PLACEHOLDER}\"` "
                      f"adds an item and replaces the reason, `flow block {r.id} --replace --on X --reason \"{REASON_PLACEHOLDER}\"` replaces both, "
                      f"`flow unblock {r.id}` takes the block off")
    if a.add and not holds:
        raise Refused(f"{r.id} is not blocked: `flow block {r.id} --on X --reason \"{REASON_PLACEHOLDER}\"`, without --add, blocks it")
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
    date = today
    if a.add:
        if twice := [o for o in ons if o in holds]:
            raise Refused(f"{r.id} waits on {', '.join(twice)} already")
        was = r["blocked_by"]
        append_note(r, today, f"block restated; the reason read: {was.get('reason') or 'none'}; the items read: {', '.join(blocked_on(was))}")
        date, ons = was.get("date") or today, holds + ons
    elif a.replace and holds:
        was = r["blocked_by"]
        if (sorted(ons), a.reason) == (sorted(blocked_on(was)), was.get("reason")):  # the items' order says nothing
            raise Refused(f"{r.id} is blocked on those already, with that reason: nothing to change")
        append_note(r, today, f"block replaced; the reason read: {was.get('reason') or 'none'}; the items read: {', '.join(blocked_on(was))}")
        date = was.get("date") or today
    r.fm["blocked_by"] = {"date": date, "on": ons, "reason": a.reason}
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
    """r placed at place n, the ranked cards from n down moved down by one, each move recorded as a re-rank; the ranks file written."""
    ranks = ranks_of(cfg, recs)
    others = [i for i in ranks.ids if i != r.id]
    now = others[:n - 1] + [r.id] + others[n - 1:]
    _SET_RANKS.append(("ranked", r.id, n))
    for place, i in enumerate(now, 1):
        if i != r.id and ranks.place(i) != place:
            _RERANKED.append((i, ranks.place(i), place))
    ranks.ids[:] = now
    write_ranks(cfg, ranks)


def cmd_rank(cfg, recs, a, today):
    """The ranked list changed, in the ranks file alone: no record holds a card's place.  A question given a rank by number or by
    --insert is the one record written, its `checked` date refreshed."""
    ranks = ranks_of(cfg, recs)
    if a.insert and (a.set or a.clear):
        raise Refused("--insert takes a rank: flow rank ID N --insert")
    if a.set:
        if len(set(a.set)) != len(a.set):
            raise Refused(f"--set names a record twice: {' '.join(a.set)}")
        rs = [get(recs, i) for i in a.set]
        for r in rs:
            if not _rankable(cfg, r):
                raise Refused(f"{r.id} cannot be ranked: it is {r['state'] or 'a ' + r.type}")
        for i in sorted(x for x in ranks.ids if x not in a.set):
            _SET_RANKS.append(("unranked", i, ranks.place(i)))
        for n, r in enumerate(rs, 1):  # an order only: no question's checked date moves (`flow checked` records a read)
            _SET_RANKS.append(("ranked", r.id, n))
        ranks.ids[:] = [r.id for r in rs]
        write_ranks(cfg, ranks)
        return [], []
    r = get(recs, a.id)
    if r.type not in CARDS:
        raise Refused(f"{r.id} is {kind_word(r.type)}: only ideas, questions and tasks are ranked")
    if a.clear:
        was = ranks.place(r.id)
        if was is not None:
            _SET_RANKS.append(("unranked", r.id, was))
            close_ranks(cfg, recs, r)
        return [], []
    if a.n is None:
        raise Refused("rank takes ID N, --set ID..., or ID --clear")
    if not _rankable(cfg, r):
        raise Refused(f"{r.id} cannot be ranked: it is {r['state']}")
    n = int(a.n)
    others = [i for i in ranks.ids if i != r.id]
    if not 1 <= n <= len(others) + 1:
        raise Refused(f"rank {n} would leave a gap: the ranks run 1..{len(others) + 1} with {r.id} among them")
    if not a.insert:
        holder = ranks.ids[n - 1] if n <= len(ranks.ids) else None
        if holder is not None and holder != r.id:
            raise Refused(f"rank {n} is held by {holder}: --insert puts {r.id} there and moves the rest down, "
                          f"and `flow rank --set ID…` writes the whole order at once")
    changed = []
    if r.type == "question":
        r.fm["checked"] = today
        save(cfg, r)
        changed = [r]
    if a.insert:  # the others keep their order around it
        insert_rank(cfg, recs, r, n)
    else:
        _SET_RANKS.append(("ranked", r.id, n))
        ranks.ids[:] = others[:n - 1] + [r.id] + others[n - 1:]
        write_ranks(cfg, ranks)
    return [], changed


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
    if value is None and (field == "exception" or field == "value" and r.type == "finding"):  # the attribute is absent where there is none; on
        r.fm.pop(field)  # a finding the value is optional, absent while nobody judged it, where another card's `value: null` is a field of its card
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
                raise Refused(f"the row has no \"{k}\": a row is {{\"id\", \"field\", \"value\"}}, a field a row")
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


HEADING = re.compile(r"^ {0,3}#{1,6}(?=[ \t]|$)(.*?)(?:[ \t]+#+)?[ \t]*$")  # an ATX heading: a `#` run closes it only after a space
# A code span or an escaped character, both kept as they stand, or else a mark of emphasis: a run of asterisks, or the two underscores
# that open or close bold, those inside a word left alone.
OWN_EMPHASIS = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)|\\.|(\*+|(?<!\w)__(?=[^\s_])|(?<=[^\s_])__(?!\w))")


def strong_mark(text):
    """The mark of the first bold in `text` outside code, `**` where it holds none: markdownlint holds a file to one (MD050)."""
    fence = None
    for line in text.split("\n"):
        was, fence = fence, fence_after(fence, line)
        for m in () if was or fence else OWN_EMPHASIS.finditer(line):
            if len(m.group(2) or "") > 1:
                return m.group(2)[:2]
    return "**"


def filed(text, mark="**"):
    """A statement as its dated note keeps it: each heading outside a code fence as a bold line, closed by a full stop where it ends with
    no punctuation (markdownlint reads a bold line without one as a heading, MD036), so that it is no heading of the record."""
    out, fence = [], None
    for line in text.split("\n"):
        was, fence = fence, fence_after(fence, line)
        m = None if was or fence else HEADING.match(line)
        words = OWN_EMPHASIS.sub(lambda x: "" if x.group(2) else x.group(0), m.group(1)).strip() if m else ""
        out.append(line if not m else f"{mark}{words}{'' if words[-1] in '.,;:!?' else '.'}{mark}" if words else "")
    return "\n".join(out)


def cmd_restate(cfg, recs, a, today):
    """`flow restate ID --body FILE [--note WHY]`: the statement of a live record, the body before its first dated note, replaced by
    FILE's text through the record's own write, and one dated note appended that holds what the statement read, so the history is kept."""
    r = get(recs, a.id)
    live = "standing" if r.type == "finding" else "open"
    if r["state"] != live:
        raise Refused(f"{r.id} is {r['state']}: a closed record's statement is its history")
    text = read_body(a.body)
    if not text.strip():
        raise Refused(f"{'the standard input' if a.body == '-' else a.body} is empty: a statement needs words")
    for n, ln in enumerate(text.split("\n"), 1):
        if NOTE_START.match(ln):
            raise Refused(f"line {n} opens as a dated note: a statement holds none")
    why = a.note.strip() if a.note is not None else ""
    if a.note is not None and (not why or "\n" in why or "\r" in why):
        raise Refused("--note is the reason in words, on one line")
    old, first = statement_of(r.body)
    new = cfg.reflow(text).strip("\n")
    if new == old:
        raise Refused("nothing to change: the statement reads so already")
    history = "\n".join(r.body.split("\n")[first:]).strip("\n")
    r.body = new + ("\n\n" + history if history else "") + "\n"
    append_note(r, today, "restated" + (f"; {why}" if why else "") + ("; it read:" if old else "; it had no statement"), filed(old, strong_mark(f"{r.body}\n{old}")))
    if r.type == "question":
        r.fm["checked"] = today  # a restate is a judgment about the record, a read of it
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


# --- splitting a card: the plan is a read, the apply is all or none ------------------------

SPLIT_IN = ("references", "answered_by", "serves", "blocked_by")  # how a record names the card: each such link is a row of the plan
SPLIT_OUT = ("references", "serves", "blocked_by")  # what the card holds that a part may take
WHOLE = "whole"  # in an `in` row's `to`: the link is about the whole and stays on the split card
SPLIT_REASON = "split into its parts"
SPLIT_PART_KEYS = ("part", "id", "title", "summary", "body", "tags", "value", "size")
# The keys of each other row, as `--plan` writes them: an `out` row names an `item` where it is a block's, else an `id` and its `title`.
SPLIT_ROW_KEYS = {"split": ("split", "kind", "title"), "evidence": ("evidence", "to"), "in": ("in", "id", "title", "state", "to"),
                  "out": {True: ("out", "item", "to"), False: ("out", "id", "title", "to")}}
# What the apply says of its run, for the line it prints and the keys of `--json`: the card, its parts, the links moved and kept.
_SPLIT = {}


def split_target(recs, ident):
    """The card a split takes: an open card, goal or direction, or a standing finding; a closed or removed record is refused."""
    x = get(recs, ident)
    if x["state"] != ("standing" if x.type == "finding" else "open"):
        raise Refused(f"{x.id} is {x['state']}: a closed card is not split, and what is left of it is a new card that references it")
    return x


def split_out_links(cfg, recs, x, today):
    """What the card holds that a plan decides, [(field, key)]: each id of its references, each goal or direction a question
    serves, each item of a block that holds today.  `consumed_by` is the mirror of a reference and has no row."""
    out = [("references", str(i)) for i in dict.fromkeys(x["references"] or [])]
    if x.type == "question":
        out += [("serves", str(i)) for i in dict.fromkeys(x["serves"] or [])]
    if x.type in ("question", "task"):
        out += [("blocked_by", o) for o in dict.fromkeys(blocked_now(cfg, recs, x, today))]
    return out


def split_in_links(recs, x):
    """The links that name the card, [(field, id of the record holding it)]: records in every state, a removed one too, each
    field a record names it by once; `consumed_by` is the mirror of a reference and has no row."""
    out = []
    for r in sorted(recs.values(), key=lambda r: r.id):
        if r.id != x.id:
            fields = {f for f, v in link_ids(r) if v == x.id}
            out += [(f, r.id) for f in SPLIT_IN if f in fields]
    return out


def split_plan(cfg, recs, ident, today):
    """The plan's rows for a card, one JSON object each: the header, two part rows to fill, a row for each evidence item, for
    each link the card holds and for each link that names it, every `to` empty.  Reads the tree and writes nothing."""
    x = split_target(recs, ident)
    rows = [{"split": x.id, "kind": x.type, "title": x["title"]}]
    for label in ("A", "B"):
        row = {"part": label, "title": "", "summary": "", "body": "", "tags": list(x["tags"] or [])}
        if x.type not in ("goal", "direction"):
            row["value"] = x["value"]
        if x.type in ("question", "task"):
            row["size"] = x["size"]
        rows.append(row)
    rows += [{"evidence": str(e), "to": []} for e in dict.fromkeys(x["evidence"] or [])] if x.type == "finding" else []
    for field, key in split_out_links(cfg, recs, x, today):
        rows.append({"out": field, "item": key, "to": []} if field == "blocked_by"
                    else {"out": field, "id": key, "title": title_of(recs, key), "to": []})
    for field, rid in split_in_links(recs, x):
        rows.append({"in": field, "id": rid, "title": title_of(recs, rid), "state": recs[rid]["state"], "to": []})
    return rows


def split_read(cfg, recs, x, source, today):
    """The plan in FILE (`-`, the standard input) checked against the tree, every row, before anything is written; refused, each
    refusal naming its row by its line, with the tree as it was.  Returns the plan: `parts` (each a dict with its `label`, the
    existing card's `id` or None, its fields and `body`), `evidence`, `out` and `in`, each {the row's key: [the labels it names]}."""
    rows, problems = [], []

    def bad(n, msg):
        problems.append((n, msg))

    def line(n, msg):
        bad(n, f"line {n}: {msg}")

    for n, text in enumerate(read_rows(source, "plan").splitlines(), 1):
        if not text.strip():
            continue
        try:
            row = json.loads(text)
        except ValueError as e:
            line(n, f"not valid JSON ({e})")
            continue
        if not isinstance(row, dict):
            line(n, "a row is a JSON object")
            continue
        which = [k for k in ("split", "part", "evidence", "out", "in") if k in row]
        if len(which) != 1:
            line(n, 'a row holds one of "split", "part", "evidence", "out" or "in"')
            continue
        rows.append((n, which[0], row))
    unreadable = bool(problems)  # a row that does not read: what the plan holds and lacks is not judged on the rest
    for n, k, row in rows:  # a key a row has not, as `--plan` writes the row: refused on its line, the row read as it stands
        if k == "part":
            continue
        keys = SPLIT_ROW_KEYS[k] if k != "out" else SPLIT_ROW_KEYS["out"][row["out"] == "blocked_by"]
        unknown = [key for key in row if key not in keys]
        if unknown:
            line(n, f"the {k} row has no key {', '.join(map(json.dumps, unknown))}; its keys are {', '.join(keys)}")
    heads = [(n, r) for n, k, r in rows if k == "split"]
    if not heads:
        raise Refused(f"the plan holds no header row, {{\"split\": \"{x.id}\", \"kind\": …, \"title\": …}}: run --plan again")
    n, head = heads[0]
    if head["split"] != x.id:
        raise Refused(f"line {n}: the plan is for {head['split']}, not {x.id}")
    if len(heads) > 1:
        line(heads[1][0], f"a plan has one header, {x.id}'s, and line {n} is it")
    if head.get("kind", x.type) != x.type:
        line(n, f"the plan is for {kind_word(str(head.get('kind')))}, and {x.id} is {kind_word(x.type)}")

    # the parts: new ones to mint, and open cards of the same kind that exist
    parts, by_label, by_id = [], {}, {}
    template = {"tags": list(x["tags"] or []), "value": x["value"], "size": x["size"]}
    for n, k, r in rows:
        if k != "part":
            continue
        label = r["part"]
        if not isinstance(label, str) or not label.strip():
            line(n, 'a part\'s label is a word, "A"')
            continue
        if label == WHOLE:
            line(n, f"{WHOLE} is the word that keeps a link on {x.id}: a part is labelled another way")
            continue
        if label in by_label:
            line(n, f"part {label} is named twice")
            continue
        part = {"label": label, "line": n, "id": None, "fields": {}, "body": ""}
        by_label[label] = part  # a part row refused below still names its label, so that a row sent to it is not refused for it too
        parts.append(part)
        unknown = [key for key in r if key not in SPLIT_PART_KEYS]
        if unknown:
            line(n, f"part {label} has no key {', '.join(map(json.dumps, unknown))}; its keys are {', '.join(SPLIT_PART_KEYS)}")
            continue
        if "id" in r:
            ident = r["id"]
            c = recs.get(ident) if isinstance(ident, str) else None
            if c is None:
                line(n, f"part {label} names {ident}, which does not exist: a part that exists is an open card of the split card's kind")
            elif c.id == x.id:
                line(n, f"part {label} names {x.id}, the card that is split: a part is another card")
            elif c.type != x.type or c["state"] != ("standing" if x.type == "finding" else "open"):
                line(n, f"part {label} names {c.id}, which is {c['state']} and {kind_word(c.type)}: a part that exists is an open card of the split card's kind")
            elif c.id in by_id:
                line(n, f"part {label} names {c.id}, which part {by_id[c.id]} names too")
            else:
                held = [key for key in ("title", "summary", "body") if str(r.get(key) or "").strip()]
                differs = [key for key in ("tags", "value", "size") if key in r and r[key] != template[key]]
                if held or differs:
                    line(n, f"part {label} names {c.id}, a card that exists: its title, summary, body, tags, value and size stay as they are, "
                            "and its row holds them as the plan wrote them")
                else:
                    part["id"] = c.id
                    by_id[c.id] = label
                    gain = [e for e in dict.fromkeys(c["evidence"] or []) if e not in (x["evidence"] or [])] if x.type == "finding" else []
                    out_of = outside_forms(cfg, gain)
                    if out_of and x["exception"] is None:  # the composite gains the part's items, and an item outside `forms` needs the exception
                        line(n, f"part {label} is {c.id}, which holds {', '.join(f'`{e}`' for e in out_of)}, outside `forms`: "
                                f"the composite {x.id} would gain it and holds no exception")
            continue
        try:
            for key in ("title", "summary", "body"):
                if r.get(key) is not None and not isinstance(r[key], str):
                    raise Refused(f"\"{key}\" is a string")
            check_card_body(x.type, r.get("body"))
            tags = r.get("tags", template["tags"])
            if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
                raise Refused("\"tags\" is a list of words")
            title = check_title(cfg, r.get("title"))
            summary = str(r.get("summary") or "").strip()
            if not summary and x.type in NEEDS_SUMMARY:
                raise Refused(f"{kind_word(x.type)} needs a summary: `--summary` gives a brief explanation of what it is, one paragraph of at most "
                              f"{cfg.summary_max} characters, where the title says what it is in a line")
            fields = {"title": title, "summary": check_summary(cfg, summary) if summary else None, "tags": tags}
            if x.type not in ("goal", "direction"):
                fields["value"] = check_value(cfg, r.get("value", template["value"]))
            if x.type in ("question", "task"):
                size = r.get("size", template["size"])
                if size not in (None, *cfg.sizes):
                    raise Refused(f"size {size!r} is not one of {', '.join(cfg.sizes)}")
                fields["size"] = size
            part["fields"], part["body"] = fields, r.get("body") or ""
        except Refused as e:
            line(n, f"part {label}: {e}")
    if sum(1 for _, k, _ in rows if k == "part") < 2 and not unreadable:
        bad(0, "a split makes two parts or more")
    labels = [p["label"] for p in parts]

    def names(n, row, allow_whole):
        """The labels a row's `to` names, each once; refused, the line naming it, for a word that is no part of the plan."""
        to = row.get("to")
        if not isinstance(to, list) or not all(isinstance(t, str) for t in to):
            line(n, '"to" is a list of part labels')
            return None
        for t in to:
            if t not in labels and not (allow_whole and t == WHOLE):
                if not unreadable:  # a part row that did not read may be the label's own
                    line(n, f"{t} is no part of the plan")
                return None
        return list(dict.fromkeys(to))

    # what the card holds, and the evidence: every row is of the card as it stands
    evidence = {}
    held = list(dict.fromkeys(str(e) for e in x["evidence"] or [])) if x.type == "finding" else []
    out_now = split_out_links(cfg, recs, x, today)
    out, seen = {}, {}
    for n, k, r in rows:
        if k == "evidence":
            key = r["evidence"]
            if not isinstance(key, str):
                line(n, '"evidence" is an item, FORM:TARGET or `stated`')
            elif key not in held:
                bad(n, f"the plan is stale: line {n} names an evidence item the card no longer has")
            elif key in seen:
                line(n, f"the row repeats line {seen[key]}")
            else:
                seen[key] = n
                to = names(n, r, False)
                if to is not None:
                    evidence[key] = to
                    if not to:
                        line(n, f"{key} goes to no part: a composite's evidence is its parts' evidence")
        elif k == "out":
            field = r["out"]
            key = r.get("item" if field == "blocked_by" else "id")
            if not isinstance(field, str) or not isinstance(key, str) or (field, key) not in out_now:
                bad(n, f"the plan is stale: line {n} names a link the card no longer has")
            elif (field, key) in seen:
                line(n, f"the row repeats line {seen[field, key]}")
            else:
                seen[field, key] = n
                to = names(n, r, False)
                if to is not None:
                    out[field, key] = to
    for e in held:
        if e not in seen and not unreadable:
            bad(0, f"the plan is stale: the card has an evidence item the plan does not hold (evidence of {x.id}: {e}): run --plan again")
    for field, key in out_now:
        if (field, key) not in seen and not unreadable:
            bad(0, f"the plan is stale: the card has a link the plan does not hold ({field} of {x.id}: {key}): run --plan again")

    # what names the card: each link a row, decided
    names_in = split_in_links(recs, x)
    inn, seen_in, undecided = {}, {}, []
    for n, k, r in rows:
        if k != "in":
            continue
        field, rid = r["in"], r.get("id")
        if not isinstance(field, str) or not isinstance(rid, str) or (field, rid) not in names_in:
            bad(n, f"the plan is stale: line {n} names a link the card no longer has")
        elif (field, rid) in seen_in:
            line(n, f"the row repeats line {seen_in[field, rid]}")
        else:
            seen_in[field, rid] = n
            to = names(n, r, True)
            if to is None:
                continue
            inn[field, rid] = to
            if not to:
                undecided.append(n)
                continue
            if field == "answered_by" and len(to) > 1:
                line(n, f"{rid} is answered by one finding: its row names one part, or \"{WHOLE}\"")
            mine = by_id.get(rid)  # a part that exists and names the card: its own row
            if mine in to:
                line(n, f"{rid} is part {mine}: a card does not name itself")
            elif mine is not None and field == "references" and x.type != "finding" and WHOLE not in to:
                line(n, f"{rid} is part {mine}, which names {x.id} in references as every part does: its row names \"{WHOLE}\"")
    for field, rid in names_in:
        if (field, rid) not in seen_in and not unreadable:
            bad(0, f"the plan is stale: the card has a link the plan does not hold ({field} of {rid}): run --plan again")
    if undecided:
        bad(undecided[0], f"{len(undecided)} link(s) to {x.id} are undecided (lines {', '.join(map(str, undecided))}): "
                          f"each names the parts it moves to, or \"{WHOLE}\" to keep it on {x.id}")
    if x.type == "finding":
        for p in parts:
            if p["id"] is None and p["fields"] and not any(p["label"] in to for to in evidence.values()):
                line(p["line"], f"part {p['label']} takes no evidence item: a finding rests on evidence")
    # a block's item goes to a part that is not the one it waits on
    for (field, key), to in out.items():
        for t in to:
            if field == "blocked_by" and by_label[t]["id"] == key:
                line(seen[field, key], f"part {t} is {key}, which it would wait on: a card does not wait on itself")
            elif field in ("references", "serves") and by_label[t]["id"] == key:
                line(seen[field, key], f"part {t} is {key}, which it would name: a card does not name itself")
    if problems:
        raise Refused("\n".join(m for _, m in sorted(problems, key=lambda p: p[0])))
    return {"parts": parts, "evidence": evidence,
            "out": {(f, k): out[f, k] for f, k in out_now}, "in": {fk: inn[fk] for fk in names_in}}


def cmd_split(cfg, recs, a, today):
    """`flow split ID --from FILE`: the plan applied or refused whole.  The parts are minted with every field they take, the
    records that name the card or that a part now names are written together, and the card itself is left standing over its
    parts, by its kind: a finding as their composite, a question or a task blocked on them, the others by what names them."""
    x = split_target(recs, a.id)
    plan = split_read(cfg, recs, x, a.from_file, today)
    labels = [p["label"] for p in plan["parts"]]
    forced, watched, snaps, tmp = {}, {}, {}, []  # the ideas whose consumed_by changed; the records a plan row may change, and as they were

    def touch(r):
        """A record the apply may change: written, and counted, only where its fields differ from what they were."""
        if r.id not in snaps:
            watched[r.id], snaps[r.id] = r, copy.deepcopy(r.fm)
        return r

    def mirror(rec, ids):
        """A reference written to an idea lists the record in its consumed_by."""
        tmp.clear()
        mirror_add(cfg, recs, rec, ids, unsaved=tmp)
        for i in tmp:
            forced[i.id] = i

    take = {l: {f: [] for f in SPLIT_OUT} for l in labels}  # what the card holds that each part takes
    for (field, key), to in plan["out"].items():
        for l in to:
            take[l][field].append(key)
    items = {l: [e for e, to in plan["evidence"].items() if l in to] for l in labels}
    movers = {l: [rid for (f, rid), to in plan["in"].items() if f == "references" and l in to] for l in labels}
    b = x["blocked_by"] if x.type in ("question", "task") else None
    holds = bool(blocked_now(cfg, recs, x, today))
    reason = str(b.get("reason") or "").strip() if holds and isinstance(b, dict) else ""
    ids, made = {}, []
    for p in plan["parts"]:  # the new parts, minted as the card's kind in the order of the rows
        if p["id"] is not None:
            ids[p["label"]] = p["id"]
            continue
        l = p["label"]
        fields = {**p["fields"], "source": f"split from {x.id}"}
        if x.type in CARDS:
            fields["owner"] = x["owner"]  # the card's deck, in no hand
        if x.type == "finding":
            fields.update(references=list(take[l]["references"]), evidence=list(items[l]))
            if outside_forms(cfg, items[l]) and x["exception"] is not None:
                fields["exception"] = x["exception"]
        else:
            fields["references"] = [x.id] + [i for i in take[l]["references"] if i != x.id]
        if x.type == "question":
            fields["serves"] = list(take[l]["serves"])
        if x.type in ("question", "task") and take[l]["blocked_by"]:
            fields["blocked_by"] = {"date": today, "on": list(take[l]["blocked_by"]), "reason": reason or SPLIT_REASON}
        if x.type == "idea":
            fields["consumed_by"] = list(movers[l])
        part = new_record(cfg, x.type, fields, p["body"], today)
        recs[part.id] = part
        ids[l] = part.id
        made.append(part)
        mirror(part, part["references"])
    for p in plan["parts"]:  # a part that exists gains what the plan gives it, where it lacks it
        if p["id"] is None:
            continue
        c, l = touch(recs[p["id"]]), p["label"]
        if x.type != "finding" and x.id not in (c["references"] or []):
            c.fm["references"] = list(c["references"] or []) + [x.id]
            mirror(c, [x.id])
        added = [i for i in take[l]["references"] if i not in (c["references"] or []) and i != c.id]
        if added:
            c.fm["references"] = list(c["references"] or []) + added
            mirror(c, added)
        if take[l]["serves"] and c.type == "question":
            c.fm["serves"] = list(c["serves"] or []) + [i for i in take[l]["serves"] if i not in (c["serves"] or [])]
        if take[l]["blocked_by"] and c.type in ("question", "task"):
            cb = c["blocked_by"] if isinstance(c["blocked_by"], dict) else {"date": today, "on": [], "reason": reason or SPLIT_REASON}
            more = [o for o in take[l]["blocked_by"] if o not in blocked_on(cb)]
            if more:
                c.fm["blocked_by"] = {**cb, "on": blocked_on(cb) + more}
                wait_return(c, "blocked")
        new_items = [e for e in items[l] if e not in (c["evidence"] or [])]
        if new_items and c.type == "finding":
            c.fm["evidence"] = list(c["evidence"] or []) + new_items
            if outside_forms(cfg, new_items) and c["exception"] is None and x["exception"] is not None:
                c.fm["exception"] = x["exception"]
                c.fm = {**{k: c.fm[k] for k in SCHEMA["finding"] if k in c.fm}, **{k: v for k, v in c.fm.items() if k not in SCHEMA["finding"]}}
            clear_crosscheck(c, today, "evidence added: " + ", ".join(f"`{e}`" for e in new_items))
    gained = {}  # a finding's composite gains each item a part that exists holds and it lacks: the parts in label order, each one's items in its order
    if x.type == "finding":
        for p in sorted((p for p in plan["parts"] if p["id"] is not None), key=lambda p: p["label"]):
            more = [e for e in dict.fromkeys(recs[p["id"]]["evidence"] or []) if e not in (x["evidence"] or [])]
            if more:
                x.fm["evidence"] = list(x["evidence"] or []) + more
                gained[p["id"]] = more
        if gained:
            clear_crosscheck(x, today, "evidence added: " + ", ".join(f"`{e}`" for more in gained.values() for e in more))
    for (field, rid), to in plan["in"].items():  # each link that names the card leaves it for the parts its row names
        r, keep, to_ids = touch(recs[rid]), WHOLE in to, [ids[l] for l in to if l != WHOLE]
        if field == "answered_by":
            if not keep:
                r.fm["answered_by"] = to_ids[0]
        elif field == "blocked_by":
            on = blocked_on(r["blocked_by"])
            r.fm["blocked_by"] = {**r["blocked_by"], "on": [o for o in on if o != x.id or keep] + [i for i in to_ids if i not in on]}
        else:
            was = list(r[field] or [])
            r.fm[field] = [i for i in was if i != x.id or keep] + [i for i in to_ids if i not in was and i != r.id]
            if field == "references":
                if not keep and x.type == "idea":
                    x.fm["consumed_by"] = [c for c in consumed_list(x) if c != r.id]
                mirror(r, to_ids)
    names = [f"{i} ({recs[i]['title']})" for i in ids.values()]
    words = [f"split: into {', '.join(names[:-1])} and {names[-1]}."]
    for l in labels:  # a sentence a part that took links, one for those kept on the card
        took = []
        for field in SPLIT_IN:
            got = [rid for (f, rid), to in plan["in"].items() if f == field and l in to]
            if got:
                took.append(f"the {field} of {', '.join(got)}")
        for field in SPLIT_OUT:
            got = [key for (f, key), to in plan["out"].items() if f == field and l in to]
            if got:
                took.append(f"its {field} {', '.join(got)}")
        if took:
            words.append(f"To {ids[l]}: {'; '.join(took)}.")
    for pid, more in gained.items():  # a sentence a part that gave the composite any item
        words.append(f"Gained from {pid}: {', '.join(f'`{e}`' for e in more)}.")
    stays = [(f, rid) for (f, rid), to in plan["in"].items() if WHOLE in to]
    if stays:
        words.append(f"Kept on {x.id}: " + "; ".join(f"the {f} of {', '.join(r for g, r in stays if g == f)}" for f in SPLIT_IN if any(g == f for g, _ in stays)) + ".")
    moved = sum(1 for to in [*plan["out"].values(), *plan["in"].values()] if any(t != WHOLE for t in to))
    kept = sum(1 for to in plan["in"].values() if WHOLE in to) + sum(1 for to in plan["out"].values() if not to)
    # the card, left standing over its parts by its kind
    if x.type == "finding":
        x.fm["references"] = list(x["references"] or []) + [i for i in ids.values() if i not in (x["references"] or [])]
    elif x.type in ("question", "task"):
        left = [o for o in blocked_on(b) if holds and not any(o == key and to for (f, key), to in plan["out"].items() if f == "blocked_by")]
        x.fm["blocked_by"] = {"date": today, "on": left + [i for i in ids.values() if i not in left],
                              "reason": f"{reason}; {SPLIT_REASON}" if reason else SPLIT_REASON}
        wait_return(x, "blocked")
        if x.type == "question":
            x.fm["checked"] = today
    append_note(x, today, " ".join(words))
    if x.type == "idea":  # the parts name the card in references, so its consumed_by lists them
        x.fm["consumed_by"] = consumed_list(x) + [i for i in ids.values() if i not in consumed_list(x)]
    changed = [x] + [r for i, r in {**watched, **forced}.items() if i != x.id and (i in forced or r.fm != snaps[i])]
    _SPLIT.clear()
    _SPLIT.update(id=x.id, parts=list(ids.values()), moved=moved, kept=kept)
    save_many(cfg, changed)
    return made, changed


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
        if r.returncode != 0 and not r.stdout.strip() and r.stderr.strip():  # refused before any answer: its own words
            return {"error": r.stderr.strip().split("\n")[-1]}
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
    if a.words is not None and not a.words.split():
        raise Refused("--words takes one word or more: flow find --words \"cache slow\"")
    if a.top is not None and a.words is None:
        raise Refused("--top bounds --words: flow find --words \"W W\" --top N")
    if a.top is not None and a.top < 1:
        raise Refused(f"--top {a.top}: the rows --words prints, 1 or more")
    if a.words is not None and a.by_value:
        raise Refused("--by-value orders the findings by value and --words by how the records hold the words: one of the two")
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
    if a.by_evidence and a.type != "finding":
        raise Refused("--by-evidence is read of the findings: flow find --type finding --by-evidence")
    if a.by_evidence and (a.by_value or a.words is not None):
        other = "--by-value by their value" if a.by_value else "--words by how the records hold the words"
        raise Refused(f"--by-evidence orders the findings by the files of their evidence and {other}: one of the two")
    if a.frm is not None and a.frm < 1:
        raise Refused(f"--from {a.frm}: the row the page starts at, 1 or more")
    if a.budget is not None and a.budget < 1:
        raise Refused(f"--budget {a.budget}: the characters printed, 1 or more")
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
    named = named_ids(cfg, recs) if a.unnamed else ()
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
        if a.crosscheck and not (owes_crosscheck(cfg, r) if a.crosscheck == "owed" else lacks_crosscheck(r)):
            continue
        if a.tag and a.tag not in (r["tags"] or []):
            continue
        if a.owner and r["owner"] != a.owner:
            continue
        if a.value and ("value" not in SCHEMA[r.type] or (r["value"] is not None if a.value == "none" else r["value"] != a.value)):  # a card's or a finding's value, `none` those not judged
            continue
        if naming is not None and r.id not in naming:
            continue
        if a.unnamed and r.id in named:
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


def named_ids(cfg, recs):
    """The ids some other record that is not removed names by a link (`consumed_by`, the mirror of a reference, left out), and
    those a part of a document `[documents] globs` names by its label."""
    out = set()
    for r in recs.values():
        if r["state"] == "removed":
            continue
        out.update(v for f, v in link_ids(r) if f != "consumed_by" and v != r.id)
    if cfg.doc_globs:
        out.update(p["id"] for d in read_documents(cfg, None) for p in d["parts"])
    return out


def words_match(r, words):
    """How a record holds the words of `flow find --words`: (the class, the number of words the file holds, the number the title
    holds, the number of the line of the file that first holds a word or None, that line's text).  The class is the narrowest
    place that holds every word: `title`; `summary`, the title, the summary and the tags together; `body`, the whole file;
    `some`, one word or more and not all.  None where the file holds none."""
    text = render(r.fm, r.body)
    low = text.lower()
    title = str(r["title"] or "").lower()
    head = " ".join([title, str(r["summary"] or "").lower(), *(str(t).lower() for t in r["tags"] or [])])
    held = sum(w in low for w in words)
    if not held:
        return None
    in_title = sum(w in title for w in words)
    cls = "title" if in_title == len(words) else "summary" if all(w in head for w in words) else "body" if held == len(words) else "some"
    line = body_line = None
    if cls == "body":  # the first line of the body that holds a word
        lines = text.split("\n")
        start = next((i + 1 for i in range(1, len(lines)) if lines[i] == FENCE), 0)
        found = next((i for i in range(start, len(lines)) if any(w in lines[i].lower() for w in words)), None)
        if found is not None:
            line, body_line = found + 1, lines[found].strip()
            body_line = body_line if len(body_line) <= FIND_LINE else body_line[:FIND_LINE - 1] + "…"
    return cls, held, in_title, line, body_line


FIND_TOP = 20  # the rows `flow find --words` prints where --top is not given
FIND_LINE = 200  # the longest a body line is printed under a `body` row


def rank_words(cfg, hits, words):
    """The records `hits` that hold a word of `words` (one string, split on spaces), ranked: the class (title, summary, body,
    some), live records (open, standing) before closed ones, the number of words the title holds, then the newest first.
    Returns [(record, match)], match = {"in", "words", "line"} with "text" the body line a `body` row prints."""
    ws = list(dict.fromkeys(w.lower() for w in words.split()))
    order = {"title": 0, "summary": 1, "body": 2, "some": 3}
    rows = []
    for r in sorted(hits, key=lambda r: (str(r["created"] or ""), r.id), reverse=True):
        m = words_match(r, ws)
        if m:
            rows.append((r, {"in": m[0], "words": m[1], "line": m[3], "text": m[4], "title": m[2], "of": len(ws)}))
    rows.sort(key=lambda x: (order[x[1]["in"]], closed_rank(x[0]), -x[1]["title"]))
    return rows


def closed_rank(r):
    """1 for a record that is neither open nor standing, else 0: a live record ranks before a closed one."""
    return 0 if r["state"] in ("open", "standing") else 1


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


STATED_GROUP = "stated, with no reference"  # the group of `flow find --by-evidence` for the bare item
NO_EVIDENCE_GROUP = "no evidence"  # and for a finding that carries no item at all


def evidence_files(cfg, r):
    """What a finding's items name, each once, as `flow find --by-evidence` groups by it: an item's target before any `#` (a path
    as the records compare it), STATED_GROUP for the bare item."""
    out = []
    for e in r["evidence"] or []:
        s = split_evidence(e)
        target = s[1] if s else str(e)
        out.append(STATED_GROUP if s and not target else evidence_path(e, cfg.opaque_forms) or target.split("#", 1)[0] or str(e))
    return list(dict.fromkeys(out)) or [NO_EVIDENCE_GROUP]


def by_evidence(cfg, findings):
    """The findings grouped by what their evidence names, each under one group alone, that of its names most of the listed findings
    share (then by name): returns ([(name, findings)], the most findings first, then by name; {id: its other names, in that order})."""
    files = {r.id: evidence_files(cfg, r) for r in findings}
    size = Counter(f for names in files.values() for f in names)
    under, also = defaultdict(list), {}
    for r in findings:
        first, *also[r.id] = sorted(files[r.id], key=lambda f: (-size[f], f))
        under[first].append(r)
    return sorted(under.items(), key=lambda g: (-len(g[1]), g[0])), also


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
    """`flow forms`: a read, nothing written but under --offered (see `offered_add`).  Returns (the forms' rows, drop) where drop is None, or {"kept", "left", "plan"} under --drop.
    A form's row: whether [evidence] forms and `offered` hold it, how many standing findings carry an item of it (of a form outside
    [evidence] forms, under an exception), of those how many would keep an item of another accepted form were its items gone, and
    how many would be left with none."""
    standing = forms_of_standing(cfg, recs)
    carried = []
    for _, items in standing:
        carried += [f for _, f in items if f]
    names = list(dict.fromkeys([*known_forms(cfg), *cfg.offered, *sorted(set(carried))]))
    drop = list(dict.fromkeys(a.drop or []))
    if a.offered and (drop or a.plan is not None):
        raise NotRun("--offered writes `[evidence] offered` and nothing else: it is run alone, not with --drop or --plan")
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


def label_pattern(cfg, tex=False):
    """The text of a label, the id as this project's `flow.toml` shapes ids: a prefix of a kind, a hyphen, digits; in a LaTeX
    document a comment of its own, `% finding-0012`."""
    return r"(?<!(?<!\\)\\)%%+[ \t]*((?:%s)-\d+)" % "|".join(map(re.escape, cfg.prefix.values())) if tex else r"<!--[ \t]*((?:%s)-\d+)[ \t]*-->" % "|".join(map(re.escape, cfg.prefix.values()))


def read_document(cfg, recs, path, text, strict=None):
    """The labels of one document's text (the lines outside code fences and a leading front matter block): returns
    `(parts, missing, problems)`.  `parts` are the labelled parts in the file's order, each `{"path", "line", "id", "text", "must"}`:
    `line` is the labelled line (1-based), `text` that line as written without its label, cut to 100 characters, `must` whether
    a `[documents] must` pattern matches it.  `missing` are the parts that must name a record and carry no label, `{"path", "line",
    "text"}`.  `problems` are the check's D1 to D5 in the shape `{"code", "id", "path", "msg"}`, the message opening `line N:`,
    in the file's order; D5 only where `strict` is true (None reads `[documents] strict`).  In a LaTeX document (`.tex`) a label is a comment of its own,
    `% finding-0012`.  A label is in one of two places: alone on
    its line, directly under a line of text (blank or code above it, another label or nothing, and it is misplaced, D3), or
    closing a line, after its text; the part is that line.  Two labels on one part are D3 and the first stands for it.
    `recs` is the project's records, None where the caller wants no D1, D2 or D4."""
    strict = cfg.doc_strict if strict is None else strict
    tex = path.endswith(".tex")
    lines = (tex_bare(text, verb=True, comments=True) if tex else text).split("\n")  # a label in a LaTeX document's hidden text is none
    pat = label_pattern(cfg, tex)
    alone, tail = re.compile(r"[ \t]*%s[ \t]*" % pat), re.compile(r"%s[ \t]*$" % pat)
    cands, found = {}, []  # line index -> {"text", "ids"}; (line index, problem)
    fence, above = None, None  # the line above: None, "blank", "code", "label", "text"

    def bad(n, code, id_, msg):
        found.append((n, {"code": code, "id": id_, "path": path, "msg": f"line {n + 1}: {msg}"}))

    for n in range(0 if tex else front_end(lines), len(lines)):
        line = lines[n]
        was, fence = fence, None if tex else fence_after(fence, line)
        if was is not None or fence is not None:
            above = "code"
            continue
        if not line.strip() or tex and line.lstrip().startswith("%") and not alone.fullmatch(line):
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
        cands[n] = {"text": (tex_bare(body, verb=True) if tex else body).strip(), "ids": ids}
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
            text = (cfg.root / f).read_text(encoding="utf-8", errors="replace" if f.endswith(".tex") else "strict")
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


def about_near(recs):
    """{id: the ids one link away, either direction} over the links `flow about` follows; a removed record is left out."""
    near = defaultdict(set)
    for r in recs.values():
        if r["state"] == "removed":
            continue
        for f, v in link_ids(r):
            if f in ABOUT_LINKS and v in recs and v != r.id and recs[v]["state"] != "removed":
                near[r.id].add(v)
                near[v].add(r.id)
    return near


def about_subject(recs, ids, depth, near=None):
    """{id: distance} of the given records and every record within `depth` links of one of them, either direction, over
    `references`, `answered_by`, `serves` and the records among `blocked_by`'s items; a goal or a direction that is reached
    is in it and not walked through, and a removed record is left out.  `near` is `about_near`'s answer where the caller has it."""
    near = about_near(recs) if near is None else near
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
    sections (what the subject hangs from, its findings, its done tasks, its open cards) under a character budget spent nearest first.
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
        """The sections' lines and records shown within a budget of characters, and the number of records cut: the records are
        taken nearest first (every record one link away before any two away, within a distance in the sections' order, then by
        id), an entry is whole or out, a section's heading goes with its first entry, and the first entry is always shown; the
        text keeps the sections and each section's own order."""
        used, taken, left, cut = len(head) + 1, set(), 0, False
        order = sorted(((dist[r.id], n, r.id) for n, (_, _, entries) in enumerate(sections) for r, _ in entries))
        lines_of = {(n, r.id): lines for n, (_, _, entries) in enumerate(sections) for r, lines in entries}
        opened = set()
        for d, n, i in order:
            cost = sum(len(l) + 1 for l in lines_of[(n, i)]) + (len(sections[n][0]) + 4 if n not in opened else 0)
            if not cut and (used + cost <= budget or not taken):
                used += cost
                taken.add((n, i))
                opened.add(n)
            else:
                cut, left = True, left + 1
        shown, text = {key: [] for _, key, _ in sections}, []
        for n, (title, key, entries) in enumerate(sections):
            body = []
            for r, lines in entries:
                if (n, r.id) in taken:
                    body += lines
                    shown[key].append(r)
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


BALANCE_TOP = 5  # the lines a heading of `flow balance` prints where --top is not given
INSTRUCTION_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "AGENTS.md", ".github/copilot-instructions.md", "GEMINI.md")  # the instruction files a session loads first, as setup.py keeps them


def cmd_balance(cfg, recs, a, today):
    """What may be out of balance in the records, read-only: the cards whose statement, with the parts `flow show` always prints, is over
    the read budget (so `flow show` cuts the statement), the cards where a note written since the statement is past what `flow show`
    prints, the cards returned most, the records named most, each open goal and direction with what lies under it, the loose records, the
    tags and what a session reads whole.  A signal, never a rule.  Returns (the print's sections [(heading or None, lines)], the JSON's
    keys)."""
    if a.top is not None and a.top < 1:
        raise Refused(f"--top {a.top}: the lines a heading prints, 1 or more")
    top = BALANCE_TOP if a.top is None else a.top
    budget = cfg.read_budget
    live = [r for r in sorted(recs.values(), key=lambda r: r.id)
            if (r.type in CARDS and r["state"] == "open") or (r.type == "finding" and r["state"] == "standing")]
    more = {}

    def listed(heading, rows):
        """The first `top` rows as lines, and the line `and N more: --top M` where there are others."""
        lines = [line for _, _, line in rows[:top]] or ["none"]
        if len(rows) > top:
            more[heading] = len(rows) - top
            lines.append(f"and {len(rows) - top} more: --top {len(rows)}")
        return lines

    title = lambda r: r["title"]
    over, history, returned = [], [], []
    incoming, where = backlink_index(recs), stated_index(cfg)  # read once for all the cards, `flow show`'s measure of each follows
    for r in live:
        statement, first = statement_of(r.body)
        rest = "\n".join(r.body.split("\n")[first:]).strip()
        notes = dated_notes(r.body)
        if len(show_whole(cfg, recs, r, today, incoming, where)) > budget:  # `flow show` cuts the print: the statement, or the notes alone
            shows = show_parts(cfg, recs, r, today, incoming, where)
            if show_sizes(shows)[1] > budget:
                over.append((len(statement), r, f"{r.id} — statement {len(statement)} characters — {title(r)}"))
            elif notes_past(shows, budget):
                day = notes[-1][:10] if notes else None
                history.append((len(rest), r, f"{r.id} — statement {len(statement)} characters, history {len(rest)} characters in {len(notes)} dated note(s)"
                                + (f", the newest of {day}" if day else "") + f" — {title(r)}"))
        sent = sum(NOTE_START.sub("", n, count=1).startswith("returned:") for n in notes) if r.type in CARDS else 0
        if sent >= 2:
            returned.append((sent, r, f"{r.id} — returned {sent} time(s), started {r['started'] or r['created']}, {len(notes)} dated note(s) — {title(r)}"))
    order = lambda rows: sorted(rows, key=lambda x: (-x[0], x[1].id))
    over, history, returned = order(over), order(history), order(returned)
    near = about_near(recs)
    named = defaultdict(set)
    for r in recs.values():
        if r["state"] == "removed":
            continue
        for f, v in link_ids(r):
            if f in ABOUT_LINKS and v in recs and v != r.id and recs[v]["state"] != "removed" and recs[v].type not in ("goal", "direction"):
                named[v].add(r.id)
    heavy = sorted(((len(ns), recs[i], ns) for i, ns in named.items() if len(ns) > SHOW_REFERRERS), key=lambda x: (-x[0], x[1].id))

    def kinds(ns):
        n = Counter(recs[i].type for i in ns)
        return dict(sorted(n.items(), key=lambda x: (-x[1], x[0])))

    heavy = [(n, r, f"{r.id} — named by {n} record(s): " + ", ".join(f"{c} {k}(s)" for k, c in kinds(ns).items()) + f" — {title(r)}") for n, r, ns in heavy]
    aims, aim_lines = [], []
    for g in (r for r in sorted(recs.values(), key=lambda r: (r.type != "goal", r.id)) if r.type in ("goal", "direction") and r["state"] == "open"):
        qs = [q for q in recs.values() if q.type == "question" and q["state"] != "removed" and g.id in [str(x) for x in q["serves"] or []]]
        qs.sort(key=lambda q: q.id)
        n_open = sum(q["state"] == "open" for q in qs)
        within = [i for i in about_subject(recs, [q.id for q in qs], ABOUT_DEPTH, near) if recs[i].type == "finding" and recs[i]["state"] == "standing"] if qs else []
        aims.append({"id": g.id, "type": g.type, "title": title(g), "questions": len(qs), "open_questions": n_open, "findings": len(within)})
        aim_lines.append(f"{g.id} — " + (f"{len(qs)} question(s) serve it, {n_open} open; {len(within)} finding(s) within two links" if qs else "no question serves it") + f" — {title(g)}")
    questions = [q for q in recs.values() if q.type == "question" and q["state"] != "removed"]
    reached = about_subject(recs, [q.id for q in questions], ABOUT_DEPTH, near)
    loose_q = [q.id for q in questions if q["state"] == "open" and not q["serves"]]
    far = [r.id for r in sorted(recs.values(), key=lambda r: r.id) if r.type == "finding" and r["state"] == "standing" and r.id not in reached]
    unlinked = [r.id for r in sorted(recs.values(), key=lambda r: r.id) if r["state"] != "removed" and not near.get(r.id)]
    tags, untagged = cmd_tags(cfg, recs, argparse.Namespace(type=None), None)
    single = sum(len(ids) == 1 for ids in tags.values())
    standing_f = [r for r in sorted(recs.values(), key=lambda r: r.id) if r.type == "finding" and r["state"] == "standing"]
    names = named_ids(cfg, recs)
    unnamed = [r.id for r in standing_f if r.id not in names]
    questions = [q for q in recs.values() if q.type == "question"]
    # str(), and `link_ids` below: a record edited by hand may hold a list where an id stands, which is the check's to say
    answering = {str(q["answered_by"]) for q in questions if q["state"] in ("answered", "impossible")}
    days = Counter(str(r["created"]) for r in standing_f)
    top_day = min(days.items(), key=lambda x: (-x[1], x[0])) if days else None
    own_word = [r.id for r in standing_f if set(forms_of(r)) == {"stated"}]
    no_ref = [i for i in own_word if all(str(e) == BARE_FORM for e in recs[i]["evidence"])]
    on_own = sorted(q.id for q in questions if q["state"] == "answered" and str(q["answered_by"]) in own_word)
    rest = defaultdict(lambda: (set(), set()))
    for r in standing_f:
        for e in r["evidence"] or []:
            path = evidence_path(e, cfg.opaque_forms)
            if path:
                rest[path][0].add(r.id)
                rest[path][1].add(evidence_form(e))
    rested = sorted(((len(ids), path, sorted(fs)) for path, (ids, fs) in rest.items() if len(ids) > 1), key=lambda x: (-x[0], x[1]))
    rested_rows = [(n, None, f"{path} — {n} standing finding(s) rest on it ({', '.join(fs)})") for n, path, fs in rested]
    cards = [r for r in sorted(recs.values(), key=lambda r: r.id) if r.type in CARDS and r["state"] == "open"]
    n_open = Counter(r.type for r in cards)
    asked = {q.id for q in questions if q["state"] != "removed"}
    from_question = {v for q in questions if q.id in asked for f, v in link_ids(q) if f == "references"}
    alone = [t.id for t in cards if t.type == "task" and t.id not in from_question
             and not any(f == "references" and v in asked for f, v in link_ids(t))]
    ranked = [r for r in cards if r["rank"] is not None]
    stand = Counter(", ".join(card_standing(cfg, recs, r, today)) for r in ranked)
    cleared = [r.id for r in cards if r.type in ("question", "task") and isinstance(r["blocked_by"], dict) and blocked_on(r["blocked_by"])
               and not blocked_now(cfg, recs, r, today)]
    fresh = sorted((r for r in cards if r.type == "idea" and r["started"] is None), key=lambda r: (str(r["created"]), r.id))
    whole = []
    if cfg.index.is_file():
        whole.append({"path": rel(cfg, cfg.index), "characters": len(cfg.index.read_text(encoding="utf-8")), "loaded": False})
    if cfg.log and cfg.log.is_file():
        ls = cfg.log.read_text(encoding="utf-8").split("\n")
        entries = log_entries(ls)
        if entries:
            whole.append({"path": "the log's top entry", "characters": len("\n".join(entry_lines(ls, entries[0][0], entries[0][1]))), "loaded": False})
    for name in INSTRUCTION_FILES:
        if (cfg.root / name).is_file():
            whole.append({"path": name, "characters": len((cfg.root / name).read_text(encoding="utf-8", errors="replace")), "loaded": True})
    sections = [
        (None, ["# Balance", "", f"read budget: {budget} characters"]),
        ("Statement over the budget", listed("statement_over", over)),
        ("Long history", listed("long_history", history)),
        ("Returned most", listed("returned_most", returned)),
        ("Named most", listed("named_most", heavy)),
        ("Goals and directions", aim_lines or ["none"]),
        ("Loose", [f"{len(loose_q)} open question(s) serve no goal and no direction",
                   f"{len(far)} standing finding(s) lie more than two links from every question",
                   f"{len(unlinked)} record(s) name no record and are named by none"]),
        ("Findings", ([f"{len(standing_f)} standing finding(s): {sum(r.id in answering for r in standing_f)} answer a question, {len(unnamed)} are named by no record "
                       "and no part of a document: flow find --type finding --unnamed",
                       f"the day most of them were minted: {top_day[0]}, {top_day[1]} finding(s)",
                       f"{len(own_word)} rest on `stated` alone"
                       + (f", {len(no_ref)} of them with no reference" if no_ref else "") + ": flow find --form stated --only"]
                      + ([f"{len(on_own)} answered question(s) rest on such a finding: {', '.join(on_own[:top])}"
                          + (f" and {len(on_own) - top} more" if len(on_own) > top else "")] if on_own else [])) if standing_f else ["none"]),
        ("Rested on most", listed("rested_most", rested_rows)),
        ("Cards", ([f"{len(cards)} open card(s): {n_open['task']} task(s), {n_open['question']} question(s), {n_open['idea']} idea(s); "
                    f"{len(alone)} of the tasks are connected to no question",
                    f"{len(ranked)} card(s) on the ranked list"
                    + (": " + ", ".join(f"{n} {w}" for w, n in sorted(stand.items(), key=lambda x: (-x[1], x[0]))) if ranked else "")
                    + (": flow find --ranked --ready" if stand["ready"] else "")]
                   + ([f"{len(cleared)} card(s) carry a block none of whose items holds, its reason to be read: {', '.join(cleared[:top])}"
                       + (f" and {len(cleared) - top} more" if len(cleared) > top else "")] if cleared else [])
                   + ([f"{len(fresh)} open idea(s) were never drawn: the oldest {fresh[0].id} of {fresh[0]['created']}"
                       + (f", half of them older than {fresh[len(fresh) // 2]['created']}" if len(fresh) > 1 else "")]
                      if fresh else [])) if cards else ["none"]),
        ("Tags", [f"{len(tags)} tag(s), {single} held by one record: flow tags --counts"] if tags else ["none"]),
        ("Read whole", [f"{w['path']} — {w['characters']} characters" + (", loaded by every session before its first command" if w["loaded"] else "") for w in whole] or ["none"]),
        (None, ["These are signals and no rules: nothing here is refused or failed."]),
    ]
    keys = {"budget": budget, "top": top, "more": more,
            "statement_over": [{"id": r.id, "title": title(r), "statement": n} for n, r, _ in over[:top]],
            "long_history": [{"id": r.id, "title": title(r), "statement": len(statement_of(r.body)[0]), "history": n, "notes": len(dated_notes(r.body)),
                              "newest": dated_notes(r.body)[-1][:10] if dated_notes(r.body) else None} for n, r, _ in history[:top]],
            "returned_most": [{"id": r.id, "title": title(r), "returned": n, "started": str(r["started"] or r["created"]), "notes": len(dated_notes(r.body))} for n, r, _ in returned[:top]],
            "named_most": [{"id": r.id, "title": title(r), "named": n, "by_kind": kinds(named[r.id])} for n, r, _ in heavy[:top]],
            "goals": aims, "loose_questions": loose_q, "far_findings": far, "unlinked": unlinked,
            "tags": {"count": len(tags), "held_by_one": single, "untagged": len(untagged)}, "read_whole": whole,
            "findings": {"standing": len(standing_f), "answering": sum(r.id in answering for r in standing_f), "unnamed": unnamed,
                         "top_day": {"day": top_day[0], "minted": top_day[1]} if top_day else None, "stated_alone": own_word, "stated_unreferenced": no_ref, "answered_on_stated_alone": on_own},
            "rested_most": [{"path": path, "findings": n, "forms": fs} for n, path, fs in rested[:top]],
            "cards": {"open": dict(n_open), "tasks_alone": alone, "ranked": len(ranked), "ranked_standing": dict(stand), "block_cleared": cleared,
                      "ideas_never_drawn": [r.id for r in fresh]}}
    return sections, keys


def balance_text(sections, markdown=False):
    """The balance as printed: the headings and their lines, a blank line between; with `markdown`, each line under a heading a list
    item, so that the dashboard's page does not run the lines into one paragraph."""
    out = []
    for heading, lines in sections:
        out += [""] if out else []
        if heading:
            out += [f"## {heading}"]
        out += [f"- {l}" for l in lines] if markdown and heading else lines
    return out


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


SHOW_RULE = "\n" + "=" * 72 + "\n"  # between two records of one `flow show`
SHOW_REFERRERS = 20  # the back-references `flow show` lists one by one within its budget; more are one line a field


def backlink_index(recs):
    """The back-references of every record at once, `{id: {field: [ids]}}`, each as `backlinks` answers for one: what a read of many
    cards (`flow balance`) takes in place of one pass over the records a card."""
    out = defaultdict(lambda: defaultdict(list))
    for r in sorted(recs.values(), key=lambda r: r.id):
        for f, v in link_ids(r):
            if v != r.id and r.id not in out[v][f]:
                out[v][f].append(r.id)
    return {i: dict(fs) for i, fs in out.items()}


def stated_index(cfg):
    """The parts of the scanned documents by the record their label names, `{id: [part]}`, each list as `stated_in` answers for one."""
    out = defaultdict(list)
    if cfg.doc_globs:
        for d in read_documents(cfg, None):
            for p in d["parts"]:
                out[p["id"]].append(p)
    return out


def show_tail(cfg, recs, r, today, count=False, incoming=None, where=None):
    """The lines of `flow show` after the file's text: the standing, the exception, the crosscheck, the links, the back-references
    (with `count`, and more than SHOW_REFERRERS of them, one line a field) and the parts of the documents that state the record.
    `incoming` (`backlink_index`) and `where` (`stated_index`), where given, are the back-references and the parts already read."""
    lines = []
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
    bl = backlinks(recs, r.id) if incoming is None else incoming.get(r.id, {})
    if bl:
        lines.append("back-references:")
        for f, ids in bl.items():
            if count and sum(len(v) for v in bl.values()) > SHOW_REFERRERS:
                lines.append(f"  {f} ← {len(ids)} record(s): flow find --refers {r.id}")
                continue
            for i in ids:
                lines.append(f"  {f} ← {i} — {recs[i]['title']}")
    stated = stated_in(cfg, r) if where is None else where.get(r.id, []) if r.type in ("finding", "question") else []
    if stated:
        lines.append("stated in:")
        lines += [f"  {p['path']}:{p['line']} — {p['text']}" for p in stated]
    return lines


RESTATED_NOTE = re.compile(r"^\d{4}-\d{2}-\d{2} — restated(?:;.*)?; it read:$")  # the first line of the note `flow restate` writes


def short_note(id_, note):
    """A restatement's dated note as `flow show` prints it without --all: the earlier statement it holds said by its length."""
    head, _, held = note.partition("\n")
    if not (RESTATED_NOTE.match(head) and held.strip()):
        return note
    return (f"{head} (the earlier statement, {len(held.strip())} characters: flow show {id_} --all)"
            + note[len(note.rstrip("\n")):])


def short_body(id_, body):
    """A body with each restatement's note shortened, the statement and the other notes as they are."""
    lines = body.split("\n")
    return "\n".join(lines[:statement_of(body)[1]] + [short_note(id_, n) for n in dated_notes(body)])


def show_whole(cfg, recs, r, today, incoming=None, where=None, short=True):
    """The path, the file, the standing and the links, every back-reference one by one: `flow show --all` with `short` False,
    and else with the earlier statements of restatements said by their length."""
    return "\n".join([rel(cfg, r.path), render(with_rank(r), short_body(r.id, r.body) if short else r.body).rstrip("\n"), "",
                      *show_tail(cfg, recs, r, today, incoming=incoming, where=where)])


def show_parts(cfg, recs, r, today, incoming=None, where=None):
    """What `flow show` is made of within a budget: the path, the front matter, the standing and the links (the back-references
    counted a field where they are many), which are always printed; the statement; and the dated notes, the oldest first."""
    statement, _ = statement_of(r.body)
    return {"id": r.id, "path": rel(cfg, r.path), "front": render(with_rank(r), "").rstrip("\n"), "statement": statement,
            "notes": [short_note(r.id, n).strip("\n") for n in dated_notes(r.body)], "tail": show_tail(cfg, recs, r, today, count=True, incoming=incoming, where=where)}


def show_build(p, upto=None, shown=0):
    """The print of `show_parts` with the first `upto` lines of the statement (all where None; none where 0) and the newest `shown`
    dated notes; where the statement is cut one line says how much goes on, and where notes are left out one line counts them."""
    lines = p["statement"].split("\n")
    upto = len(lines) if upto is None else upto
    text = "\n".join(lines[:upto]).rstrip("\n") if p["statement"] else ""
    if 0 < upto < len(lines):
        text += ("\n\n" if text else "") + f"[the statement goes on, {len(p['statement']) - len(text)} more character(s): flow show {p['id']} --all]"
    out = [p["path"], p["front"]] + (["", text] if text else [])
    notes = p["notes"]
    left = notes[:len(notes) - shown]
    if left:
        out += ["", f"[{len(left)} {'earlier' if shown else 'dated'} note(s), {left[0][:10]} to {left[-1][:10]}, not shown: flow show {p['id']} --all]"]
    if shown:
        out += ["", "\n\n".join(notes[len(notes) - shown:])]
    return "\n".join(out + ["", *p["tail"]])


def show_sizes(p):
    """The two sizes `flow show` and `flow balance` read a card by: the parts always printed (with the line that counts the notes
    where it has any), and the statement whole with them; the statement is cut where the second is over the budget."""
    return len(show_build(p, 0)), len(show_build(p))


def show_text(cfg, recs, r, today, budget=None):
    """What `flow show` prints: the path, the file, the standing and the links.  Within `budget` characters (None: no bound) it is
    whole where it fits; else the path, the front matter, the standing and the links are printed, the back-references one line a
    field where they are many, then the statement, whole where it fits with them and else cut at a line's end, then the dated
    notes, newest first, as many as the room left holds, and one line that counts the others.  The one case the print stands over
    the budget is where those always printed, with the first line of the statement, are over it alone."""
    whole = show_whole(cfg, recs, r, today, short=budget is not None)
    if budget is None or len(whole) <= budget:
        return whole
    p = show_parts(cfg, recs, r, today)
    return show_build(p, *show_cut(p, budget))


def show_cut(p, budget):
    """(the lines of the statement, None for all; the newest dated notes) a print of `show_parts` holds within `budget`."""
    upto = None
    if show_sizes(p)[1] > budget:  # the statement does not fit with the parts always printed: as many lines as do
        n = len(p["statement"].split("\n"))
        upto = next((k for k in range(n - 1, 0, -1) if len(show_build(p, k)) <= budget), 1)
    shown = 0
    while shown < len(p["notes"]) and len(show_build(p, upto, shown + 1)) <= budget:
        shown += 1
    return upto, shown


def notes_past(p, budget):
    """How many dated notes written since the statement, the last restatement's note and those above it left out, `flow show` does not
    print within `budget`: where there is one, the statement may no longer say where the card stands."""
    last = next((n for n in range(len(p["notes"]), 0, -1) if re.match(r"restated(?:;|$)", NOTE_START.sub("", p["notes"][n - 1], count=1).split("\n")[0])), 0)
    return max(0, len(p["notes"]) - last - show_cut(p, budget)[1])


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
        if r.type == "task" and r["state"] == "open" and r["due"] is not None and str(r["due"]) < today:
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
        found = newest_freeze(log_texts(cfg))
        day = found[0] if found else None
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


# --- the record of runs -------------------------------------------------------------
#
# `[paths] runs` names a directory of one file a month, `YYYY-MM.jsonl`, a JSON object a line, appended and never rewritten.
# What a run ran on is the harness's statement, which the plugin's hook `hooks/run_hook.py` appends to a spool of the
# session's on this machine; these commands read the spool and write the record.

# The roles the kit knows, each with the outcomes its line may carry: an empty tuple none, None any one lowercase word.
# `Config.roles` is a copy a project's bindings may extend.
RUN_ROLES = {"writer": (), "prover": ("landed", "walled", "refuted", "withdrawn"), "cold-reader": ("matched", "mismatch"),
             "second-reader": (), "other": None}
WRITER_ROLE = "writer"  # the role of the line a finding's mint appends, one a finding
VERDICT_ROLE = "second-reader"  # the role whose line carries a verdict a finding, and no outcome
VERDICTS = ("supported", "overstated", "not-supported", "could-not-check")
FLAGGING = ("overstated", "not-supported")  # the verdicts that flag a finding's words, as `flow run list --reads` counts them
RUN_KEYS = ("date", "session", "agent", "role", "harness", "harness_version", "model", "effort", "source", "named", "dispatcher",
            "tokens", "duration_ms", "ended", "for", "produced", "outcome", "verdicts")
RUN_LATER = ("ended",)  # the keys a line written before v0.19.2 lacks
RUN_TOKENS = ("input", "cache_write", "cache_read", "output")  # the counts of a line's `tokens`
RUN_SOURCES = ("harness", "session", "none")
RUN_FILE = re.compile(r"^\d{4}-\d{2}\.jsonl$")
RUN_WORD = re.compile(r"^[a-z]+(?:-[a-z]+)*$")
_RUNS = []  # the lines a mint appended, said in the command's output
# a role's, a tier's and a harness's name in `[roles]` and `[tiers]`
ROLE_NAME = re.compile(r"[a-z][a-z0-9-]*")
ROLE_KEYS = ("tier", "effort", "outcomes")


def role_tables(raw):
    """`[roles]` and `[tiers]` of flow.toml, as (every role with its outcomes, the kit's first; each bound role's `tier` and
    `effort`; each harness's tiers and the models' names).  A table of another shape is refused."""
    shape = "one lowercase word (letters, digits, hyphens)"
    named = lambda word: isinstance(word, str) and bool(ROLE_NAME.fullmatch(word))
    said = lambda value: isinstance(value, str) and bool(value.strip())
    tiers = raw.get("tiers", {})
    if not isinstance(tiers, dict):
        raise Refused("flow.toml: [tiers] is a table of tables, one a harness: `[tiers.claude-code]`, a tier and its model's name a line")
    for harness, table in tiers.items():
        if not named(harness):
            raise Refused(f"flow.toml: [tiers] {harness!r} is no harness's name, which is {shape}")
        if isinstance(table, str):  # `[tiers] default = "sonnet"`: the harness is left out
            raise Refused(f"flow.toml: [tiers] {harness} = {table!r} stands under no harness: a tier and its model's name go under "
                          "the harness's table, `[tiers.claude-code]`")
        if not isinstance(table, dict):
            raise Refused(f"flow.toml: [tiers] {harness} is a table of its own, `[tiers.{harness}]`, a tier and its model's name a line")
        for tier, model in table.items():
            if not named(tier):
                raise Refused(f"flow.toml: [tiers.{harness}] {tier!r} is no tier's name, which is {shape}")
            if not said(model):
                raise Refused(f"flow.toml: [tiers.{harness}] {tier} {model!r} is not a model's name: a string, not empty")
    table = raw.get("roles", {})
    if not isinstance(table, dict):
        raise Refused("flow.toml: [roles] is a table of tables, one a role: `[roles.prover]`, with tier, effort and outcomes")
    roles, bindings = dict(RUN_ROLES), {}
    for name, bound in table.items():
        if not named(name):
            raise Refused(f"flow.toml: [roles] {name!r} is no role's name, which is {shape}")
        if name in ROLE_KEYS and not isinstance(bound, dict):  # `[roles] tier = "default"`: the role is left out
            raise Refused(f"flow.toml: [roles] {name} stands under no role: it goes under the role's table, `[roles.prover]`")
        if not isinstance(bound, dict):
            raise Refused(f"flow.toml: [roles] {name} is a table of its own, `[roles.{name}]`, with tier, effort and outcomes")
        for key in bound:
            if key not in ROLE_KEYS:
                raise Refused(f"flow.toml: [roles.{name}] {key} is no key of the table: it holds tier, effort and outcomes")
        if "tier" in bound:
            tier = bound["tier"]
            if not named(tier):
                raise Refused(f"flow.toml: [roles.{name}] tier {tier!r} is no tier's name, which is {shape}")
            if not any(tier in t for t in tiers.values()):
                raise Refused(f"flow.toml: [roles.{name}] tier {tier!r} is bound by no [tiers.HARNESS] table: add `{tier} = \"MODEL\"` "
                              "under `[tiers.claude-code]`, the model's name as that harness's dispatch takes it")
        if "effort" in bound and not said(bound["effort"]):
            raise Refused(f"flow.toml: [roles.{name}] effort {bound['effort']!r} is not a word the harness's dispatch takes: a string, not empty")
        roles.setdefault(name, None)  # a role of the project's own with no `outcomes`: any one lowercase word, as `other`
        if "outcomes" in bound:
            words = bound["outcomes"]
            if name == VERDICT_ROLE:
                raise Refused(f"flow.toml: [roles.{name}] outcomes: a {name} carries no outcome, its line holding a verdict a finding "
                              f"({', '.join(VERDICTS)}): leave `outcomes` out")
            if not isinstance(words, list) or not all(isinstance(w, str) and RUN_WORD.fullmatch(w) for w in words):
                raise Refused(f"flow.toml: [roles.{name}] outcomes {words!r} is not a list of outcomes, each one lowercase word ([] for none)")
            roles[name] = tuple(dict.fromkeys(words))
        bindings[name] = {k: bound.get(k) for k in ("tier", "effort")}
    return roles, bindings, tiers


def role_row(cfg, name, harness):
    """What a dispatch of the role passes under `harness`, the keys `flow role --json` gives."""
    bound = cfg.role_bindings.get(name, {})
    tier, effort = bound.get("tier"), bound.get("effort")
    words = cfg.roles[name]
    return {"role": name, "bound": bool(tier or effort), "tier": tier, "model": cfg.tiers.get(harness, {}).get(tier), "effort": effort,
            "harness": harness, "outcomes": None if words is None else list(words)}


def role_said(x, listed):
    """One role's line of `flow role`; `listed`, whether `[roles]` has a table of it."""
    name, tier, harness = x["role"], x["tier"], x["harness"]
    if not x["bound"]:
        why = "no tier and no effort under [roles]" if listed else "not bound under [roles]"
        return f"{name}: {why}: the dispatch names no model and no effort"
    effort = f"effort {x['effort']}" if x["effort"] else "no effort"
    if not tier:
        return f"{name}: no model (no tier bound), {effort}"
    if not harness:
        return f"{name}: tier {tier}, {effort} (`--harness NAME` maps the tier to a model)"
    if x["model"]:
        return f"{name}: model {x['model']}, {effort} (tier {tier}, {harness})"
    return f"{name}: no model (tier {tier} has none under [tiers.{harness}]), {effort}"


def cmd_role(cfg, a):
    """`flow role [NAME]`, as (the lines printed, the keys of --json): a read of flow.toml alone."""
    if a.name is not None and a.name not in cfg.roles:
        raise Refused(no_role(a.name))
    if a.harness is not None and not ROLE_NAME.fullmatch(a.harness):
        raise Refused(bad_harness(a.harness))
    harness = a.harness or ("claude-code" if os.environ.get("CLAUDECODE") == "1" else None)
    rows = [role_row(cfg, name, harness) for name in (cfg.roles if a.name is None else [a.name])]
    return [role_said(x, x["role"] in cfg.role_bindings) for x in rows], {"roles": rows} if a.name is None else rows[0]


# whose run each of the kit's roles is: `flow run add --help` prints it, and the selftest holds `references/runs.md`'s table to it
ROLE_WHOSE = {"writer": "the session, or the subagent, that minted a finding or rewrote one's words", "prover": "a prover's run on a handoff",
              "cold-reader": "the landing's reader of the packet", "second-reader": "a fresh reader of findings' titles and summaries",
              "other": "any other run"}


def role_help(roles):
    """The roles and what each takes, as the table of `runs.md`: the end of `flow run add --help`.  `roles` is the project's
    `cfg.roles`, the kit's alone where none was read."""
    lines = ["the roles, whose run each is and the outcomes it takes:"]
    for name, words in roles.items():
        takes = (f"none; a verdict a finding, {', '.join(VERDICTS)}" if name == VERDICT_ROLE else
                 "any one lowercase word, or none" if words is None else ", ".join(words) or "none")
        whose = ROLE_WHOSE.get(name, "a role of [roles], the project's own")
        lines.append(f"  {name}: {whose}; outcomes: {takes}")
    return "\n".join(lines)


def no_role(role, how=True):
    return (f"{role!r} is no role of the kit's ({', '.join(RUN_ROLES)}) and none bound under [roles]"
            + (": `[roles.NAME]` in flow.toml binds one" if how else ""))


def bad_harness(word):
    return f"--harness {word!r}: a harness's name is one lowercase word (letters, digits, hyphens)"


def session_id(given=None):
    """The session a command is about: `--session`, else the harness's `CLAUDE_CODE_SESSION_ID`, else None."""
    return given or os.environ.get("CLAUDE_CODE_SESSION_ID") or None


def spool_path(session):
    """The session's spool, named as the hook names it (`ident` in `hooks/run_hook.py`)."""
    state = os.environ.get("RESEARCH_KIT_STATE")
    if not state:
        xdg = os.environ.get("XDG_STATE_HOME")
        state = (Path(xdg) if xdg else Path.home() / ".local" / "state") / "research-kit" / "runs"
    return Path(state) / (re.sub(r"[^A-Za-z0-9_.-]", "_", str(session))[:120] + ".jsonl")


def read_spool(session):
    """What the harness stated for a session, or None where there is no spool (`parse_spool`)."""
    return parse_spool(spool_path(session)) if session else None


def parse_spool(path):
    """A spool file, or None where it cannot be read: `stop` and `dispatch`, the newest line of each agent, `stop` in the order
    the agents first stopped; `agents`, every agent a line names; `own`, the `self` lines of the session itself in order;
    `self`, the newest `self` line of any context, or None; `session`, the id the lines name, or None; `roots`, by agent the
    projects' directories its `stop` and `dispatch` lines name.  A torn or unknown line is skipped."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    out = {"stop": {}, "dispatch": {}, "agents": {}, "own": [], "self": None, "session": None, "roots": {}}
    for line in text.split("\n"):
        try:
            x = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if not isinstance(x, dict) or x.get("event") not in ("stop", "dispatch", "self"):
            continue
        agent = x.get("agent")
        if agent is not None and not (isinstance(agent, str) and agent):
            continue
        out["session"] = stated_word(x, "session") or out["session"]
        if x["event"] == "self":
            out["self"] = x
            if agent is None:
                out["own"].append(x)
        elif agent is None:
            continue
        else:
            out[x["event"]][agent] = x
            if root := stated_word(x, "root"):
                out["roots"].setdefault(agent, set()).add(root)
        if agent:
            out["agents"][agent] = True
    return out


def root_test(cfg):
    """Whether a directory a spool's line names is this project's, both sides by real path."""
    here = os.path.realpath(cfg.root)

    def is_here(root):
        try:
            return os.path.realpath(root) == here
        except (OSError, ValueError):
            return False
    return is_here


def project_spools(cfg, session):
    """(session, spool, agents) of the project's other sessions on this machine.  `agents` are those of the session of which a
    `stop` or a `dispatch` line of their own names the project's root, both sides by real path: a session may work in two
    projects, so no other agent of its spool is listed, matched or named.  A spool with no such agent is not yielded."""
    is_here = root_test(cfg)
    own = spool_path(session or "")
    try:
        files = sorted(p for p in own.parent.iterdir() if p.suffix == ".jsonl" and not (session and p.name == own.name))
    except OSError:
        return
    for path in files:
        spool = parse_spool(path)
        if not spool or not spool["session"] or spool["session"] == session:
            continue
        if agents := {a for a, roots in spool["roots"].items() if any(map(is_here, roots))}:
            yield spool["session"], spool, agents


def stated_word(x, key):
    v = x.get(key) if isinstance(x, dict) else None
    return v if isinstance(v, str) and v else None


def pair(x, keys=("model", "effort")):
    return {k: stated_word(x, k) for k in keys}


def is_count(v):
    return isinstance(v, int) and not isinstance(v, bool)


def is_time(v):
    """Whether a value is a UTC time as the hook writes one, `2026-01-31T08:00:00Z`, so that two compare as text."""
    return isinstance(v, str) and bool(re.fullmatch(r"\d{4}-\d\d-\d\dT(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\dZ", v)) and is_date(v[:10])


def is_tokens(v):
    return isinstance(v, dict) and set(v) == set(RUN_TOKENS) and all(map(is_count, v.values()))


def run_cost(stop):
    """What a `stop` line states of its run's cost and end; null each where it states none, as any other line does."""
    stop = stop if isinstance(stop, dict) and stop.get("event") == "stop" else {}
    ended = stated_word(stop, "time")
    return {"tokens": {k: stop["tokens"][k] for k in RUN_TOKENS} if is_tokens(stop.get("tokens")) else None,
            "duration_ms": stop["duration_ms"] if is_count(stop.get("duration_ms")) else None,
            "ended": ended if is_time(ended) else None}


def run_entry(today, session, agent, role, spool, stated, for_=(), produced=(), outcome=None, verdicts=(), model=None, effort=None, harness=None):
    """One line of the record, its keys in their order: `stated` is the harness's statement of the run (a `stop` or a `self` line,
    or None), `spool` the session's, read for the subagent's dispatch, and `model`, `effort` and `harness` the command's own words."""
    dispatch = spool["dispatch"].get(agent) if spool and agent else None
    heard = pair(stated)
    cost = run_cost(stated)
    if cost["duration_ms"] is None and dispatch and is_count(dispatch.get("duration_ms")):
        cost["duration_ms"] = dispatch["duration_ms"]
    by = dispatch.get("dispatcher") if dispatch else None
    return {"date": today, "session": session, "agent": agent, "role": role,
            "harness": stated_word(stated, "harness") or harness, "harness_version": stated_word(stated, "harness_version"),
            "model": heard["model"] or model, "effort": heard["effort"] or effort,
            "source": "harness" if any(heard.values()) else "session" if model or effort else "none",
            "named": pair(dispatch.get("named")) if dispatch else None,
            "dispatcher": pair(by, ("agent", "model", "effort")) if dispatch else None,
            **cost,
            "for": list(for_), "produced": list(produced), "outcome": outcome, "verdicts": list(verdicts)}


def append_runs(cfg, today, entries):
    """The lines appended to the month's file in one write, journaled, so that a refused command takes its own lines out."""
    path = cfg.runs / f"{today[:7]}.jsonl"
    data = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries).encode("utf-8", "replace")
    try:
        dirs = [d for d in (path.parent, *path.parent.parents) if not d.exists()]
        make_dirs(path.parent)
        made = not path.exists()
        before = 0 if made else path.stat().st_size
        if before:
            with open(path, "rb") as fh:
                fh.seek(-1, os.SEEK_END)
                if fh.read(1) != b"\n":  # a torn line stays a line of its own
                    data = b"\n" + data
        _JOURNAL.append(("run", path, data, before, made, dirs))
        if _HOLD[0]:  # undone by its own lines alone, as the journal undoes them
            _HOLD[0]["runs"].append((path, data, before, made, dirs))
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o666)
        try:
            os.write(fd, data)
        finally:
            os.close(fd)
    except OSError as e:
        raise Refused(f"the record of runs cannot be written to {rel(cfg, path)}: {e.strerror or e}")


def unappend(path, data, before, made, dirs):
    """An append undone: exactly the bytes appended are cut out, what was appended after them stays; the file is removed where
    the command made it and nothing is left in it, and the directories it made with it."""
    try:
        have = path.read_bytes()
    except FileNotFoundError:
        have = None
    if have is not None:
        at = have.find(data, before)
        if at >= 0:
            have = have[:at] + have[at + len(data):]
            with open(path, "r+b") as fh:
                fh.seek(at)
                fh.write(have[at:])
                fh.truncate()
        if made and not have:
            path.unlink()
    for d in dirs:  # the deepest first
        try:
            d.rmdir()
        except OSError:
            break


def record_writer(cfg, f, today):
    """The line of role `writer` a mint of a finding appends, by the newest `self` line of the session's spool: that of the
    context whose command is running, unless two contexts of one session start a flow command in the same instant."""
    if not cfg.runs:
        return
    session = session_id()
    spool = read_spool(session)
    stated = spool["self"] if spool else None
    entry = run_entry(today, session, stated.get("agent") if stated else None, WRITER_ROLE, spool, stated, produced=[f.id])
    append_runs(cfg, today, [entry])
    _RUNS.append(entry)


def run_shape(x):
    """What is wrong with a line's shape, or None: the keys, and the kind of value each holds."""
    if not isinstance(x, dict):
        return "is no JSON object"
    if lacks := [k for k in RUN_KEYS if k not in x and k not in RUN_LATER]:
        return f"lacks the key `{lacks[0]}`"
    if unknown := [k for k in x if k not in RUN_KEYS]:
        return f"holds the unknown key `{unknown[0]}`"
    text = lambda v: isinstance(v, str)
    opt = lambda v: v is None or isinstance(v, str)
    count = lambda v: v is None or is_count(v)
    ids = lambda v: isinstance(v, list) and all(map(text, v))
    verdict = lambda v: isinstance(v, dict) and set(v) == {"id", "verdict", "changed"} and text(v["id"]) and text(v["verdict"]) \
        and isinstance(v["changed"], bool)
    kinds = {"date": text, "session": opt, "agent": opt, "role": text, "harness": opt, "harness_version": opt, "model": opt, "effort": opt,
             "source": text, "named": lambda v: v is None or isinstance(v, dict), "dispatcher": lambda v: v is None or isinstance(v, dict),
             "tokens": lambda v: count(v) or is_tokens(v), "duration_ms": count,
             "ended": lambda v: v is None or is_time(v), "for": ids, "produced": ids, "outcome": opt,
             "verdicts": lambda v: isinstance(v, list) and all(map(verdict, v))}
    for k, ok in kinds.items():
        if k in x and not ok(x[k]):
            return f"holds no value of its kind under `{k}`"
    return None


def run_file_lines(cfg):
    """Every line of the record as (file, line number, the value read or None where it is no JSON), the months in order."""
    if not cfg.runs or not cfg.runs.is_dir():
        return
    for path in sorted(p for p in cfg.runs.iterdir() if RUN_FILE.match(p.name) and p.is_file()):
        data = path.read_bytes().removesuffix(b"\n")
        for n, line in enumerate(data.split(b"\n") if data else [], 1):
            try:
                x = json.loads(line.decode("utf-8"))
            except (ValueError, RecursionError):
                x = None
            yield path, n, x


def recorded_runs(cfg):
    """(the record as it is read, the newest line of each run alone in the order written, the number of lines that do not read).
    A later line with the same `session` and `agent`, the agent not null, replaces the earlier one; a line of a session
    itself stands on its own, and so does a writer's, a finding each: a subagent that minted two findings has both, and its
    line under another role beside them."""
    held, unread = {}, 0
    for i, (_, _, x) in enumerate(run_file_lines(cfg)):
        if run_shape(x) is not None:
            unread += 1
            continue
        held[(x["session"], x["agent"]) if x["agent"] is not None and x["role"] != WRITER_ROLE else i] = (i, x)
    return [x for _, x in sorted(held.values(), key=lambda v: v[0])], unread


def harness_own(spool, agent):
    """Whether a stopped agent is one the harness ran for itself, a prompt suggestion's or a side question's: no `dispatch` line names
    it, and its `stop` names no type, or the type the session itself runs as (`claude --agent`) and no transcript kept."""
    stop = spool["stop"][agent]
    kind = stated_word(stop, "agent_type")
    return agent not in spool["dispatch"] and (kind is None or stop.get("transcript") is False and kind in {stated_word(x, "agent_type") for x in spool["own"]})


def pending_runs(cfg, session, spool, runs=None):
    """The subagents the spool holds a `stop` line for and the record holds no line for, oldest first, the harness's own left out;
    `runs` is the record where the caller has read it."""
    if not spool:
        return []
    held = {x["agent"] for x in (recorded_runs(cfg)[0] if runs is None else runs) if x["session"] == session}
    return [a for a in spool["stop"] if a not in held and not harness_own(spool, a)]


def run_problems(cfg, recs, today, unread_ids=()):
    """V26, one problem a line of a file of the record."""
    out = []
    known = set(recs) | set(unread_ids)
    for path, n, x in run_file_lines(cfg):
        why = run_shape(x)
        if why is None:
            role, outcome = x["role"], x["outcome"]
            named = [*x["for"], *x["produced"], *(v["id"] for v in x["verdicts"])]
            gone = [i for i in named if i not in known]
            if not is_date(x["date"]):
                why = f"`date` {x['date']!r} is no day"
            elif x["date"] > today:
                why = f"`date` {x['date']} lies in the future"
            elif x["date"][:7] != path.stem:
                why = f"`date` {x['date']} is of another month than its file"
            elif role not in cfg.roles:
                why = f"{no_role(role, False)}: bind `[roles.{role}]` in flow.toml again, a line of the record not being edited"
            elif gone:
                why = f"no record carries the id {gone[0]!r}"
            elif outcome is not None and not outcome_fits(cfg, role, outcome):
                why = f"{outcome!r} is no outcome of the role {role}"
                if cfg.roles[role] != RUN_ROLES.get(role):  # the list is the project's: say where it stands
                    why += f", for which `[roles.{role}] outcomes` of flow.toml lists {', '.join(cfg.roles[role]) or 'none'}"
            elif bad := [v["verdict"] for v in x["verdicts"] if v["verdict"] not in VERDICTS]:
                why = f"{bad[0]!r} is no verdict ({', '.join(VERDICTS)})"
            elif role == VERDICT_ROLE and not x["verdicts"]:
                why = f"a {VERDICT_ROLE} line holds no verdict"
            elif x["source"] not in RUN_SOURCES:
                why = f"`source` {x['source']!r} is none of {', '.join(RUN_SOURCES)}"
            elif x["source"] == "none" and (x["model"] is not None or x["effort"] is not None):
                why = "`source` is none and the line states a model or an effort"
            if why:
                why = "the line: " + why
        else:
            why = "the line " + why
        if why:
            out.append({"code": "V26", "id": None, "path": f"{rel(cfg, path)}:{n}", "msg": why})
    return out


def outcome_fits(cfg, role, outcome):
    words = cfg.roles.get(role, ())
    return bool(RUN_WORD.fullmatch(outcome)) if words is None else outcome in words


def ran_words(model, effort):
    return f"{model or 'unstated'} at {effort or 'unstated'}" if model or effort else "no model stated"


def named_words(named, absent="no dispatch seen"):
    if named is None:
        return absent
    m, e = named.get("model"), named.get("effort")
    return f"named {m or 'no model'}, {e or 'no effort'}" if m or e else "nothing named"


def verdict_words(verdicts):
    """The verdicts counted by word, `2 supported, 1 overstated (1 changed)`."""
    count = Counter(v["verdict"] for v in verdicts)
    changed = sum(v["changed"] for v in verdicts)
    return ", ".join(f"{count[w]} {w}" for w in (*VERDICTS, *sorted(set(count) - set(VERDICTS))) if count[w]) + (f" ({changed} changed)" if changed else "")


def run_said(x):
    s = f"run recorded: {x['role']} {x['agent'][:8] if x['agent'] else 'session'}"
    if x["model"] or x["effort"]:
        s += f" {ran_words(x['model'], x['effort'])}"
    if x["named"] and (x["named"].get("model") or x["named"].get("effort")):
        s += f" ({named_words(x['named'])})"
    if x["for"]:
        s += f" for {', '.join(x['for'])}"
    end = x["outcome"] or verdict_words(x["verdicts"])
    return s + (f": {end}" if end else "")


def unbound_runs(cfg):
    return f"no record of runs is bound: `[paths] runs` in flow.toml binds it (`runs = \"{cfg.records_name}/runs\"`)"


def run_add(cfg, recs, a, today):
    """`flow run add`: every refusal before the one write, so a run of several agents writes all or none."""
    if not cfg.runs:
        raise Refused(f"no record of runs is bound: add `runs = \"{cfg.records_name}/runs\"` under `[paths]` in flow.toml")
    role = a.role
    if role not in cfg.roles:
        raise Refused(no_role(role))
    if a.agent and a.rest:
        raise Refused("run add takes AGENT… or --rest, not both")
    if a.elsewhere and (a.agent or a.rest or a.session):
        raise Refused("--elsewhere is for a run outside this session and its subagents: it takes no AGENT, no --rest and no --session")
    for_, produced = (list(dict.fromkeys(v or [])) for v in (a.for_, a.produced))
    if a.outcome is not None:
        if role == VERDICT_ROLE:
            raise Refused(f"a {VERDICT_ROLE} carries no outcome: `--verdict ID:WORD` says what it found, a finding each")
        if not outcome_fits(cfg, role, a.outcome):
            words = cfg.roles[role]
            raise Refused(f"--outcome {a.outcome!r}: " + (f"the role {role} carries " + (f"one of {', '.join(words)}" if words else "none")
                                                          if words is not None else "an outcome is one lowercase word"))
    if a.verdict and role != VERDICT_ROLE:
        raise Refused(f"--verdict is the {VERDICT_ROLE}'s: the role {role} takes none")
    if role == VERDICT_ROLE and not a.verdict:
        raise Refused(f"a {VERDICT_ROLE} line takes `--verdict ID:WORD[:changed]`, one a finding read")
    verdicts = []
    for v in a.verdict or []:
        parts = v.split(":")
        if len(parts) not in (2, 3) or parts[2:] not in ([], ["changed"]):
            raise Refused(f"--verdict {v!r} is not ID:WORD or ID:WORD:changed")
        if parts[1] not in VERDICTS:
            raise Refused(f"--verdict {v!r}: {parts[1]!r} is no verdict, which is one of {', '.join(VERDICTS)}")
        if parts[0] in [x["id"] for x in verdicts]:
            raise Refused(f"--verdict names {parts[0]} twice")
        verdicts.append({"id": parts[0], "verdict": parts[1], "changed": len(parts) == 3})
    for flag, ids in (("--for", for_), ("--produced", produced), ("--verdict", [v["id"] for v in verdicts])):
        for i in ids:
            if i not in recs:
                raise Refused(f"{flag} {i}: no record has that id")
            if flag == "--verdict" and recs[i].type != "finding":
                raise Refused(f"--verdict {i}: a verdict is on a finding, and {i} is {kind_word(recs[i].type)}")
    for flag, word in (("--model", a.model), ("--effort", a.effort)):
        if word is not None and not word.strip():
            raise Refused(f"{flag} is empty")
    if a.harness is not None and not ROLE_NAME.fullmatch(a.harness):
        raise Refused(bad_harness(a.harness))
    session = None if a.elsewhere else session_id(a.session)
    spool = read_spool(session)
    agents = []  # (the session the agent ran in, the agent)
    if a.rest:
        if spool is None:
            raise Refused("--rest records the pending runs of the session's spool, and there is none for this session")
        agents = [(session, x) for x in pending_runs(cfg, session, spool)]
        if not agents:
            return []
    runs = recorded_runs(cfg)[0] if a.agent else []
    spools = {session: spool}  # the spools read, by session
    others = None  # (session, agent) of the other sessions and of the record, read at the first AGENT this spool lacks
    fit = lambda given, keys: [k for k in keys if k[1] == given] or [k for k in keys if given and k[1].startswith(given)]
    for given in a.agent:
        known = [(session, x) for x in spool["agents"]] if spool else []
        near = fit(given, known)
        if not near:
            if others is None:
                found = {}
                if not a.session:  # a named session is the only one looked in
                    for sid, other, of_here in project_spools(cfg, session):
                        spools[sid] = other
                        found.update(((sid, x), True) for x in other["agents"] if x in of_here)
                found.update(((x["session"], x["agent"]), True) for x in runs
                             if x["session"] is not None and x["agent"] is not None and (not a.session or x["session"] == a.session))
                others = list(found)
            near = fit(given, others)
        if len(near) > 1:
            raise Refused(f"AGENT {given!r} is a prefix of several agents: {', '.join(f'{x} (session {s})' for s, x in near)}; "
                          "a longer prefix, or `--session ID`, names one")
        if not near:
            holds = f", which holds {', '.join(x for _, x in known)}" if known else ", which holds none"
            raise Refused(f"AGENT {given!r} is no agent of the session's spool{holds}"
                          + ("" if a.session else ", and none of the project's other sessions or of the record"))
        if near[0] not in agents:
            agents.append(near[0])
    entries = []
    for sid, agent in agents or [(session, None)]:
        if sid not in spools:
            spools[sid] = read_spool(sid)
        heard_in = spools[sid]
        who = agent or "this session"
        earlier = None
        # this session's spool speaks of an agent by any line of it; another's by the two that state what the run ran on
        spoken = heard_in and (agent in heard_in["stop"] or agent in heard_in["dispatch"] or sid == session and agent in heard_in["agents"])
        if agent and sid is not None and not spoken:
            lines = [x for x in runs if x["session"] == sid and x["agent"] == agent]
            earlier = next((x for x in reversed(lines) if x["role"] != WRITER_ROLE), lines[-1] if lines else None)
        stated = None
        if earlier:  # the spool says nothing of the run: what the earlier line holds of it is carried whole
            stated = earlier if earlier["source"] == "harness" else None
        elif heard_in:
            stated = heard_in["stop"].get(agent) if agent else heard_in["own"][-1] if heard_in["own"] else None
            if agent and stated is None:  # it has not stopped: the dispatch's answer names its model, and nothing its effort
                stated = {"model": stated_word(heard_in["dispatch"].get(agent), "resolved_model")}
        heard = pair(stated)
        if any(heard.values()) and (a.model is not None or a.effort is not None):
            raise Refused(f"--model and --effort are for a run the harness stated neither of, and for {who} it stated "
                          f"{ran_words(heard['model'], heard['effort'])}")
        if stated_word(stated, "harness") and a.harness is not None:
            raise Refused(f"--harness is for a run the harness stated nothing of, and for {who} it stated "
                          f"{stated['harness']}")
        entry = run_entry(today, sid, agent, role, heard_in, stated, for_, produced, a.outcome, verdicts, a.model, a.effort, a.harness)
        if earlier:
            entry.update((k, earlier.get(k)) for k in ("harness_version", "named", "dispatcher", "tokens", "duration_ms", "ended"))
            entry["harness"] = a.harness or earlier["harness"]  # a.harness was refused above where the harness stated one
            if a.model is None and a.effort is None:
                entry.update((k, earlier[k]) for k in ("model", "effort", "source"))
        entries.append(entry)
    append_runs(cfg, today, entries)
    return entries


def pending_rows(cfg, session, spool, runs):
    """A row of `flow run pending` for each pending subagent of the session's spool, and the time of its stop."""
    for agent in pending_runs(cfg, session, spool, runs):
        stop, sent = spool["stop"][agent], spool["dispatch"].get(agent)
        yield str(stop.get("time")), {"agent": agent, "agent_type": stated_word(stop, "agent_type") or stated_word(sent, "subagent_type"),
                                      **pair(stop), "named": pair(sent.get("named")) if sent else None,
                                      "description": stated_word(sent, "description"), "session": session}


def pending_said(cfg, session, a):
    """`flow run pending [--all]`: this session's pending runs; with --all those of the project's other sessions after them,
    and then the recorded runs, of a role that carries a listed outcome, that have none yet."""
    if a.all and a.session:
        raise Refused("--all is every session of the project: it takes no --session")
    spool = read_spool(session)
    if spool is None and not a.all:
        return ["the harness stated nothing for this session: the plugin's hook writes a statement under Claude Code alone, "
                "and only where [paths] runs is bound"], {"bound": True, "pending": []}
    runs = recorded_runs(cfg)[0]
    rows = [row for _, row in pending_rows(cfg, session, spool, runs)]
    own = len(rows)
    if a.all:
        away = [x for sid, other, of_here in project_spools(cfg, session) for x in pending_rows(cfg, sid, other, runs)
                if x[1]["agent"] in of_here]
        rows += [row for _, row in sorted(away, key=lambda x: x[0])]
        rows = [{**x, "recorded": False} for x in rows]
    lines = ["  ".join([x["agent"], x["agent_type"] or "unknown type", f"ran {ran_words(x['model'], x['effort'])}", named_words(x["named"])]
                       + ([json.dumps(x["description"], ensure_ascii=False)] if x["description"] else [])
                       + ([f"session {x['session']}"] if n >= own else [])) for n, x in enumerate(rows)]
    if a.all:  # a line of no agent or of no session cannot be replaced, so no outcome can be added to it
        for x in runs:
            if x["outcome"] is None and cfg.roles.get(x["role"]) and x["agent"] is not None and x["session"] is not None:
                rows.append({"agent": x["agent"], "agent_type": None, **pair(x), "named": x["named"], "description": None,
                             "session": x["session"], "recorded": True, "role": x["role"], "for": x["for"]})
                lines.append("  ".join([x["agent"], f"recorded {x['role']}" + (f" for {', '.join(x['for'])}" if x["for"] else "") + ", no outcome",
                                        f"ran {ran_words(x['model'], x['effort'])}", f"session {x['session']}"]))
    return lines or ["no run is pending"], {"bound": True, "pending": rows}


def cmd_run(cfg, recs, a, today):
    """`flow run pending|add|list|line`, as (the lines printed, the keys of --json)."""
    if a.run_cmd == "add":
        _JOURNAL.clear()
        try:
            entries = run_add(cfg, recs, a, today)
            commit()
        except BaseException:
            rollback()
            raise
        _JOURNAL.clear()
        return [run_said(x) for x in entries] or ["no run is pending"], {"runs": entries}
    if not cfg.runs:
        return [unbound_runs(cfg)], {"bound": False}
    session = session_id(getattr(a, "session", None))
    if a.run_cmd == "pending":
        return pending_said(cfg, session, a)
    if a.run_cmd == "line":
        line = session_line(cfg, session, read_spool(session))
        return [line], {"bound": True, "line": line}
    since = run_since(a.since)
    runs, unread = recorded_runs(cfg)
    if a.reads and a.role is not None:
        raise Refused(f"--reads takes the lines of the {VERDICT_ROLE} and of the {WRITER_ROLE} together: it takes no --role")
    if a.sum:
        runs = agent_costs(cfg, session, a, runs)
    runs = [x for x in runs if (a.role is None or x["role"] == a.role) and since(x) and (a.session is None or x["session"] == a.session)]
    keys = {"bound": True, "runs": runs, "unread": unread}
    if a.reads:
        found = reads_of(runs)
        narrowed = (f" of session {a.session}" if a.session is not None else "") + (f" since {a.since}" if a.since is not None else "")
        lines, keys = reads_lines(found, narrowed), {"bound": True, "reads": found, "unread": unread}
    elif a.sum:
        lines, sums = sum_runs(runs)
        keys = {"bound": True, **sums, "unread": unread}
    elif a.count:
        lines, keys["counts"] = count_runs(runs)
    else:
        lines = ["  ".join([x["date"], x["role"], x["agent"][:8] if x["agent"] else "session", ran_words(x["model"], x["effort"])]
                           + ([named_words(x["named"])] if x["agent"] else [])
                           + ([x["outcome"]] if x["outcome"] else [verdict_words(x["verdicts"])] if x["verdicts"] else [])) for x in runs]
    if not runs and not a.reads:
        lines = ["no run is recorded"]
    if unread:
        lines = lines + [f"{unread} line(s) of the record do not read and are left out: `flow check` names them"]
    return lines, keys


def reads_of(runs):
    """`run list --reads`: a finding each that a second reader's line gives a verdict, with its reads and the writer's lines that name
    it, both in the record's order; the most often flagged first, then by id.  A read that could not check is no flag."""
    ran = lambda x: {k: x[k] for k in ("date", "model", "effort", "session", "agent")}
    reads, writers = defaultdict(list), defaultdict(list)
    for x in runs:
        if x["role"] == VERDICT_ROLE:
            for v in x["verdicts"]:
                reads[v["id"]].append({**ran(x), "verdict": v["verdict"], "changed": v["changed"]})
        elif x["role"] == WRITER_ROLE:
            for i in dict.fromkeys([*x["produced"], *x["for"]]):
                writers[i].append((i in x["produced"], ran(x)))
    out = []
    for i, held in reads.items():
        mint = next((n for n, (made, _) in enumerate(writers[i]) if made), None)
        out.append({"id": i, "flagged": sum(x["verdict"] in FLAGGING for x in held),
                    "reads": [{k: x[k] for k in ("date", "verdict", "changed", "model", "effort", "session", "agent")} for x in held],
                    "writers": [x for _, x in writers[i]], "mint": mint})
    return sorted(out, key=lambda x: (-x["flagged"], x["id"]))


def reads_lines(found, narrowed):
    """The lines of `run list --reads`, a finding each and the closing count; `mint`, the place of the mint's line among the
    writers, is read here and taken out of the keys of --json.  `narrowed`, what --session and --since left of the record, follows
    what is said of the writers' lines, which holds of the lines read alone."""
    lines = []
    for x in found:
        mint, writers = x.pop("mint"), x["writers"]
        line = f"{x['id']}: {len(x['reads'])} read(s), {x['flagged']} flagged: " \
            + ", ".join(f"{r['verdict']} ({ran_words(r['model'], r['effort'])})" for r in x["reads"])
        if mint is not None:
            w = writers[mint]
            by = ran_words(w["model"], w["effort"]) if w["model"] or w["effort"] else "an unstated model"
            line += f"; written by {by}, {len(writers) - 1} rewriting(s){narrowed}"
        else:
            line += (f"; {len(writers)} rewriting(s)" if writers else "; no writer line") + narrowed
        lines.append(line)
    once, more = (sum(map(test, (x["flagged"] for x in found))) for test in (lambda n: n == 1, lambda n: n >= 2))
    return lines + [f"{len(found)} finding(s) read, {once} flagged once, {more} flagged twice or more"]


def run_since(given):
    """`--since` as a test of a line: a day against the line's `date`, a UTC time against its `ended`, and against its `date` where it
    has none."""
    if given is None:
        return lambda x: True
    if is_date(given):
        return lambda x: x["date"] >= given
    time = re.sub(r"(T\d\d:\d\d)Z$", r"\1:00Z", given)
    if not is_time(time):
        raise Refused(f"--since {given!r} is no day (YYYY-MM-DD) and no UTC time (YYYY-MM-DDTHH:MMZ)")
    return lambda x: x["ended"] >= time if x.get("ended") else x["date"] >= time[:10]


def agent_costs(cfg, session, a, runs):
    """One line a subagent for `run list --sum`: the recorded ones, a writer's line only where the agent has no other, each with the cost
    its spool states now where there is one, since an agent continued after its line was written has cost more; then the pending
    ones of the project's sessions on this machine, their role `pending`; an agent whose lines name other projects alone is left out.
    A line's `date` is the local day its run ended, where the end is stated, whenever it was recorded."""
    is_here, spool = root_test(cfg), read_spool(session)
    spools = {session: (spool, {x for x in spool["agents"] if x not in spool["roots"] or any(map(is_here, spool["roots"][x]))} if spool else set())}
    if not a.session:
        spools.update((sid, (spool, of_here)) for sid, spool, of_here in project_spools(cfg, session))
    held = {}
    for i, x in enumerate(runs):
        if x["agent"] is None and x["session"] is not None:
            continue  # the session's own line, whose cost nothing states
        key = (x["session"], x["agent"]) if x["agent"] is not None else i
        if key not in held or x["role"] != WRITER_ROLE:
            held[key] = x
    out = []
    for x in held.values():
        spool = spools.get(x["session"], (None, None))[0] if x["session"] else None
        stop = spool["stop"].get(x["agent"]) if spool else None
        now = run_cost(stop)
        # a run recorded before it stopped may hold no model, which its stop then states
        out.append({**x, **now, **({} if x["model"] else pair(stop))} if now["tokens"] else dict(x))
    for sid, (spool, of_here) in spools.items():
        for agent in pending_runs(cfg, sid, spool, runs):
            if agent in of_here:
                stop = spool["stop"][agent]
                out.append({"date": "", "session": sid, "agent": agent, "role": "pending", **pair(stop), **run_cost(stop)})
    for x in out:
        if x.get("ended"):
            x["date"] = dt.datetime.fromisoformat(x["ended"]).astimezone().date().isoformat()
    return out


def sum_runs(runs):
    """`run list --sum`: a row for each role and model, and their total, over the runs whose tokens are stated; the others are counted
    alone.  A line's `tokens` that is one number, from before v0.19.2, was the size of a last request and is no cost."""
    rows = {}
    for x in runs:
        if is_tokens(x["tokens"]):
            for key in ((x["role"], x["model"] or "-"), None):
                row = rows.setdefault(key, {"role": key[0] if key else "total", "model": key[1] if key else "", "runs": 0,
                                            **dict.fromkeys(RUN_TOKENS, 0), "duration_ms": 0})
                row["runs"] += 1
                row["duration_ms"] += x["duration_ms"] or 0
                for k in RUN_TOKENS:
                    row[k] += x["tokens"][k]
    total = rows.pop(None, None)
    sums = [rows[k] for k in sorted(rows)]
    unstated = sum(not is_tokens(x["tokens"]) for x in runs)
    lines = []
    if total:
        table = [["role", "model", "runs", "input", "cache write", "cache read", "output", "minutes"]]
        table += [[r["role"], r["model"], str(r["runs"]), *(f"{r[k]:,}" for k in RUN_TOKENS), str(round(r["duration_ms"] / 60000))] for r in (*sums, total)]
        width = [max(len(r[i]) for r in table) for i in range(8)]
        lines = ["  ".join(c.ljust(w) if i < 2 else c.rjust(w) for i, (c, w) in enumerate(zip(r, width))) for r in table]
    if unstated:
        lines.append(f"{unstated} run(s) state no tokens and are not in the sum")
    return lines, {"sums": sums, "total": total, "unstated": unstated}


def count_runs(runs):
    """`run list --count`: a row for each role, model, effort and outcome or verdict that occurs; a second reader's line is counted
    once a verdict, and `changed` in a column of its own."""
    count, changed = Counter(), Counter()
    for x in runs:
        for word, was in [(v["verdict"], v["changed"]) for v in x["verdicts"]] or [(x["outcome"], False)]:
            key = (x["role"], x["model"] or "-", x["effort"] or "-", word or "-")
            count[key] += 1
            changed[key] += was
    rows = [{"role": k[0], "model": k[1], "effort": k[2], "outcome": k[3], "count": count[k], "changed": changed[k]} for k in sorted(count)]
    table = [["role", "model", "effort", "outcome or verdict", "count", "changed"]] + [[str(v) for v in r.values()] for r in rows]
    width = [max(len(r[i]) for r in table) for i in range(6)]
    return ["  ".join(c.ljust(w) for c, w in zip(r, width)).rstrip() for r in table], rows


def session_line(cfg, session, spool):
    """The one line a log entry carries for the session (`flow run line`)."""
    kit = f"research {cfg.script_version or 'of an unknown version'}"
    if spool is None:
        return f"Session unknown: the harness stated no model and no effort; {kit}."
    ran, last = [], None
    for x in spool["own"]:
        now = (stated_word(x, "model"), stated_word(x, "effort"))
        if now != last and any(now):
            at = re.search(r"T(\d\d:\d\d)", str(x.get("time")))
            ran.append(ran_words(*now) if not ran else f"then {ran_words(*now)}" + (f" from {at.group(1)}Z" if at else ""))
            last = now
    head = ", ".join(ran) if ran else "the harness stated no model and no effort"
    own = spool["own"][-1] if spool["own"] else None
    if harness := stated_word(own, "harness"):
        version = stated_word(own, "harness_version")
        head += f" ({harness} {version})" if version else f" ({harness})"
    recorded = len({x["agent"] for x in recorded_runs(cfg)[0] if x["session"] == session and x["agent"]})
    pending = len(pending_runs(cfg, session, spool))
    return f"Session {session[:8]}: {head}; {recorded} subagent run{'' if recorded == 1 else 's'} recorded, {pending} pending; {kit}."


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
    other fields and their order, and the body, are the same.  Only a commit made before the ranked list had a file of its
    own holds the field: a renumbering wrote the `rank` field and no other (it did not refresh `checked`, which only a rank
    given to a record set), and the migration to the ranks file deleted it, so the session did not work on a record it only
    moved.  Against a commit with no such field no record is only re-ranked: a ranking changes none."""
    old = git(cfg, "show", f"{base}:./{path}")
    if old is None:
        return False
    try:
        was, now = parse_text(cfg.root / path, old.lstrip("\ufeff")), parse(cfg.root / path)
    except (Refused, OSError, ValueError):
        return False
    return "rank" in was.fm and ("rank" not in now.fm or was.fm["rank"] != now.fm["rank"]) and without_rank(was.fm) == without_rank(now.fm) \
        and list(without_rank(was.fm)) == list(without_rank(now.fm)) and was.body == now.body


def without_rank(fm):
    """A front matter with its `rank` left out, which an older model wrote and the ranks file holds now."""
    return {k: v for k, v in fm.items() if k != "rank"}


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
    session = session_id()
    spool = read_spool(session) if cfg.runs else None
    if spool is not None:  # with no statement of the harness, nothing is decided and nothing failed
        checked.append("the record of runs")
        if n := len(pending_runs(cfg, session, spool)):
            fail(rel(cfg, cfg.runs), f"{n} subagent(s) of this session have no line in the record of runs: `flow run pending` lists them, "
                 "`flow run add AGENT --role ROLE` records each, `--rest --role other` those with no role")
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
    text = git(cfg, "show", f"{base}:./{rel(cfg, cfg.ranks)}")  # the base's ranked list, where that commit has the file; its records' `rank` fields where it has none
    ranks = parse_ranks(text) if text is not None else None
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
            r.ranks = ranks
            out[r.id] = r
    return out


def report_cell(text):
    """Text as a table cell: a pipe escaped, the backslashes right before it doubled so the escape stays one, a line break a space."""
    return re.sub(r"(\\*)\|", lambda m: m.group(1) * 2 + "\\|", str(text)).replace("\n", " ")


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
    """Whether a record differs from itself at the base in anything but its rank, which an older base held in the record
    and the ranks file holds now."""
    if was is None:
        return True
    if now.body != was.body:
        return True
    return without_rank(now.fm) != without_rank(was.fm) or list(without_rank(now.fm)) != list(without_rank(was.fm))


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
    """The files changed since the commit `base` that are no record, no index, no log, no file of the log's archive and no month's
    file of the record of runs, as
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
        if any(at == q or q in at.parents for q in skip) or cfg.runs and at.parent == cfg.runs.resolve() and RUN_FILE.match(at.name):
            continue
        out.append({"path": f, "added": added, "removed": removed})
    return out


FILES_LISTED = 20  # the files `flow report freeze` lists outside the records, then a count


def files_lines(files, base, every=False):
    """The section `## Files changed outside the records` as lines, or "Not compared." where `files` is None."""
    L = ["## Files changed outside the records", ""]
    if files is None:
        return L + ["Not compared.", ""]
    if not files:
        return L + [f"No file outside the records changed since `{base[:7]}`.", ""]
    L += [f"- `{x['path']}` (binary)" if x["added"] is None else f"- `{x['path']}` (+{x['added']} −{x['removed']})" for x in (files if every else files[:FILES_LISTED])]
    if not every and len(files) > FILES_LISTED:
        L += [f"- and {len(files) - FILES_LISTED} more: flow report freeze --all lists each"]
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
    L += ["- Ranked, and blocked or parked: " + ("; ".join(f"{tick(x['id'])}, {x['why']}" for x in passed) if passed else "none")]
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
                   "title or summary changed", "value changed", "removed", "references changed", "tags changed", "a note added", "other")
# The kinds of change of a closed card whose state did not change, which the freeze's report groups by where they are many.
CLOSED_CHANGES = ("a note added", "references changed", "tags changed", "other")


def new_notes(was, now):
    """The dated notes of `now`'s body that `was`'s lacked, in the body's order."""
    old = set(dated_notes(was.body))
    return [n for n in dated_notes(now.body) if n not in old]


def linked_changes(was, now):
    """`references changed` and `tags changed`, each where the record holds another set of them."""
    return [f"{field} changed" for field in ("references", "tags") if set(map(str, was[field] or [])) != set(map(str, now[field] or []))]


def closed_changes(was, now):
    """The kinds of CLOSED_CHANGES of a card closed at the base and now in the same state, and its clause: the first sentence of the
    newest note it gained, else what of its links changed; None where neither."""
    fresh, linked = new_notes(was, now), linked_changes(was, now)
    if fresh:
        text = re.sub(r"^\d{4}-\d{2}-\d{2} — (?:returned: |passed from \S+ to \S+: |resolution:\s*|note:\s*)?", "", fresh[-1])
        clause = first_sentence(text).rstrip(".") or None
    else:
        clause = "; ".join(linked) or None
    return (["a note added"] if fresh else []) + linked or ["other"], clause


def read_again(was, now):
    """Whether a crosscheck set at the base was written again: its `by` or its `date` differs, or, the two equal, the finding
    gained a note of the form `set_crosscheck` writes for them, its first line alone."""
    old, new = was["crosscheck"], now["crosscheck"]
    if old is None or new is None:
        return False
    if old != new:
        return True
    if not isinstance(new, dict):
        return False
    head = f"{new.get('date')} — crosscheck by {new.get('by')}:"
    count = lambda r: sum(n.split("\n")[0] == head for n in dated_notes(r.body))
    return count(now) > count(was)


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
    if read_again(was, now):
        got.append("crosscheck written")
    if was["title"] != now["title"] or was["summary"] != now["summary"]:
        got.append("title or summary changed")
    if was["value"] != now["value"]:
        got.append("value changed")
    if now["state"] == "removed":
        got.append("removed")
    # a change of evidence, exception, crosscheck, title, summary or value may write a dated note of its own: a note beside none of them is the person's
    explained = set(got) & set(FINDING_CHANGES[:FINDING_CHANGES.index("removed")])
    if new_notes(was, now) and not explained:
        got.append("a note added")
    got += linked_changes(was, now)
    got.sort(key=FINDING_CHANGES.index)
    return got or ["other"]


def unread_since(cfg, recs, was):
    """The findings that owe a crosscheck and are new since the base's records `was`, or whose evidence gained an item or whose
    title or summary changed since, by id."""
    words = {"evidence added or swapped", "title or summary changed"}
    return [i for i, r in sorted(recs.items()) if owes_crosscheck(cfg, r) and (i not in was or words & set(finding_changes(was[i], r)))]


def second_read_line(unread, every=False):
    """The checklist's item the script answers: the findings of `unread`, None where no base was compared."""
    if unread is None:
        return f"- the second read: {REPORT_MARK} the answer"
    if not unread:
        return "- the second read: no finding new or reworded since the base lacks one"
    ids = ", ".join(unread if every else unread[:FINDINGS_ROWS])
    if not every and len(unread) > FINDINGS_ROWS:
        ids += f" and {len(unread) - FINDINGS_ROWS} more (`flow report freeze --all` lists each)"
    return (f"- the second read: {len(unread)} finding(s) new or reworded since the base carry no read, {ids}: "
            f"{REPORT_MARK} read in this freeze, or why each was not")


def report_freeze(cfg, recs, a, today):
    data, base, was = report_data(cfg, recs, a, today, True)
    compared = data["compared"]
    rows, same = [], {}  # `same`: the kinds of change of each closed card whose state did not change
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
            if closed and not new and w.type == r.type and w["state"] == r["state"]:
                same[i], clause = closed_changes(w, r)
            else:
                clause = "minted" if new else clause_of(r, w)
            if not new and w.type == "finding" and w["state"] == "standing":  # an addition writes no note: the report names the items no new note names
                noted = clause is not None
                old_notes = set(dated_notes(w.body))
                gained = [n for n in dated_notes(r.body) if n not in old_notes]
                added = [x for x in dict.fromkeys(r["evidence"] or []) if x not in set(w["evidence"] or []) and not any(f"`{x}`" in n for n in gained)]
                if not noted:  # no note gives a clause: the kinds of change that name one do, the addition left to the words that name its items
                    clause = ", ".join(k for k in finding_changes(w, r) if k != "other" and not (added and k == "evidence added or swapped")) or None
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
    folded = len(same) > FINDINGS_ROWS and not a.all
    shown = [x for x in rows if not (grouped and x["id"] in set(stood) or folded and x["id"] in same)]
    data["groups"] = ["closed", "held", "returned", "new", "other"]
    data["checklist"] = list(SESSION_STEPS)
    data["unread"] = unread_since(cfg, recs, was) if compared else None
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
        if folded:  # one row a kind of change in place of the rows of the closed cards whose state did not change
            cells += [[count_of(n, "closed card"), k, "unchanged", ""] for k in CLOSED_CHANGES if (n := sum(k in v for v in same.values()))]
        if grouped:  # one row a kind of change in place of the rows of the findings that stood at the base
            cells += [[count_of(g["count"], "finding"), g["kind"], "standing → removed" if g["kind"] == "removed" else "standing → standing", ""] for g in data["finding_groups"]]
        L += report_table(["Card", "Title", "Was → now", "What happened"], cells) + [""]
        if folded:
            L += [f"The closed cards whose state did not change, {len(same)} of them, are one row a kind of change, a card under each kind that applies; "
                  "`flow report freeze --all` lists each.", ""]
        if grouped:
            L += [f"The findings that stood at the base and changed, {len(stood)} of them, are one row a kind of change, a finding under each kind that applies; "
                  "`flow report freeze --all` lists each.", ""]
    else:
        L += [f"No card changed since `{base[:7]}`." if compared else "No card is held.", ""]
    L += files_lines(data["files"] if compared else None, base or "", a.all)
    L += ["## Needs you", "", f"{REPORT_MARK} what needs the person, one item a line, or nothing", "", "## Also done", "",
          f"{REPORT_MARK} what is no card, one item a line: what the sweep corrected, a memory note, an archive, a message sent, or nothing", "",
          "## Checklist", ""]
    L += [f"- {s}: {REPORT_MARK} the answer" for s in SESSION_STEPS]
    L += [second_read_line(data["unread"], a.all)]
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
    """(day, the entry's heading line, how many entries of that heading stand below it in its text) of the newest Freeze paragraph of the
    texts, read in order, each text's entries from the top down; None where none holds one.  Entries are added at the top and a day's
    entries move to an archive file together, so the count from the bottom names the entry through the commits."""
    for text in texts:
        ls = text.split("\n")
        entries = log_entries(ls)
        for k, (s, e, _) in enumerate(entries):
            day = freeze_day(ls, s, e)
            if day:
                return day, ls[s], sum(1 for s2, _, _ in entries[k + 1:] if ls[s2] == ls[s])
    return None


def log_texts(cfg, at=None):
    """The log's text, then the monthly archive files' texts, the newest month first, as the tree holds them."""
    if not cfg.log:
        return []
    found = sorted(cfg.log_archive.glob("*.md"), reverse=True) if cfg.log_archive and cfg.log_archive.is_dir() else []
    return [p.read_text(encoding="utf-8") for p in [cfg.log] + found if p.is_file()]


def holds_mark(cfg, at, log_path, heading, below, day):
    """Whether, at the commit `at`, the entry opening `heading` with `below` entries of that heading under it holds the Freeze paragraph
    of `day`, in the log (at the path it had then) or in the archive file of the entry's month."""
    month = re.match(r"^## (\d{4}-\d{2})", heading)
    names = [log_path] + ([f"{rel(cfg, cfg.log_archive)}/{month.group(1)}.md"] if cfg.log_archive and month else [])
    for n in names:
        text = git(cfg, "show", f"{at}:./{n}")
        ls = text.split("\n") if text else []
        entries = log_entries(ls)
        if any(ls[s] == heading and freeze_day(ls, s, e) == day and sum(1 for s2, _, _ in entries[k + 1:] if ls[s2] == heading) == below
               for k, (s, e, _) in enumerate(entries)):
            return True
    return False


def marked_base(cfg):
    """(commit, day) of the previous freeze: the commit in which the newest committed Freeze paragraph first appeared.  The newest is
    the first one of HEAD's log and archive files, never one of the tree; its entry (by its heading and its place among the entries of that heading, counted from the bottom) is followed back through the commits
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
    (day, heading, below), base = found, None
    out = git(cfg, "log", "--follow", "--name-only", "--relative", "--format=%x00%H", "--", rel(cfg, cfg.log)) or ""
    for chunk in out.split("\x00")[1:]:  # newest first, each commit with the log's name at it
        sha, _, names = chunk.partition("\n")
        path = names.strip().split("\n")[0]
        if not path or not holds_mark(cfg, sha.strip(), path, heading, below, day):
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
    lines = read_body(a.file, "FILE").strip("\n").split("\n")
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
    if note := stale_session_line(cfg, lines):  # a note alone: the entry is in the log, and nothing is refused
        print(f"flow: note — {note}", file=sys.stderr)
    return [log], f"added {lines[0][3:]} at the top of {rel(cfg, log)}"


def stale_session_line(cfg, lines):
    """What `log add` says of an entry whose line for this session is not what `flow run line` prints now, else None: where
    no record of runs is kept, or the harness stated nothing for the session, there is nothing to compare with."""
    session = session_id() if cfg.runs else None
    spool = read_spool(session)
    if spool is None:
        return None
    opens = f"Session {session[:8]}: "  # the line's own form: a sentence that only names the session is none
    fence, held = None, []
    for line in blank_comments(cfg.reflow("\n".join(lines))).split("\n"):  # as the log takes it
        was, fence = fence, fence_after(fence, line)
        if not was and not fence and line.startswith(opens):
            held.append(line.rstrip())
    if not held:
        return None
    try:
        now = session_line(cfg, session, spool)
    except OSError:  # a record of runs that does not read: `run line` says so, and the entry is written already
        return None
    if all(x == now for x in held):
        return None
    return f"the entry's session line is not what `flow run line` prints now, which is: {now}"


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

def bound_entries(cfg):
    """What library.toml's `[entries]` binds, as (the pattern of the heading its entries stand under, a test of whether a
    file is a bound document); None where nothing is bound, or the file is not one the library could read, which is the
    library's to say.  The library's root is the project's; with no flow.toml there, the nearest library.toml above."""
    roots = (cfg.root,) if (cfg.root / "flow.toml").is_file() else (cfg.root, *cfg.root.parents)
    root = next((r for r in roots if (r / "library.toml").is_file()), None)
    if root is None:
        return None
    try:
        ent = tomllib.loads((root / "library.toml").read_text(encoding="utf-8")).get("entries", {})
    except (OSError, ValueError):
        return None
    if not isinstance(ent, dict):
        return None
    globs, heading = ent.get("documents", []), ent.get("heading", "References")
    globs = [globs] if isinstance(globs, str) else globs
    if not isinstance(globs, list) or not isinstance(heading, str):
        return None
    found = set()
    for g in globs:
        try:
            found.update(f.resolve() for f in root.glob(g))
        except (OSError, ValueError, TypeError, NotImplementedError):  # no pattern: the library's to say
            pass

    def named(parts, pattern):  # a file not written yet, which no glob lists: `**` is any directories, another part one name
        if not pattern:
            return not parts
        if pattern[0] == "**":
            return any(named(parts[i:], pattern[1:]) for i in range(len(parts)))
        return bool(parts) and fnmatch.fnmatchcase(parts[0], pattern[0]) and named(parts[1:], pattern[1:])

    def bound(path):
        at = Path(path).resolve()
        if at.suffix == ".tex":
            return False
        if at.exists():
            return at in found
        return at.is_relative_to(root.resolve()) and any(named(at.relative_to(root.resolve()).parts, PurePosixPath(g).parts)
                                                        for g in globs if isinstance(g, str))

    return re.compile(r"^## %s\s*$" % re.escape(heading)), bound


def library_entries(bound, path, text):
    """The numbers of the lines of `text`, the file at `path`, that the library reads as its reference entries' lines: those
    under the bound heading of a bound document, up to the next heading of the first two levels or a rule, code fences and
    front matter counted as the library counts them, not at all."""
    if bound is None or not bound[1](path):
        return frozenset()
    on, out = False, set()
    for n, line in enumerate(text.split("\n"), 1):
        if re.match(r"^#{1,2} ", line) or re.match(r"^---\s*$", line):
            on = bool(bound[0].match(line))
        elif on:
            out.add(n)
    return frozenset(out)


def reflow_around(cfg, text, kept):
    """`text` reflowed, the lines numbered in `kept` left as written.  The reflow is given the runs between them, without the
    blank lines at a run's ends, so a project's module that strips its input loses none.  A code fence's lines are the
    reflow's to leave and stay in their run, so that no run is cut inside a fence."""
    lines, fence, cut = text.split("\n"), None, set()
    for n, line in enumerate(lines, 1):
        was, fence = fence, fence_after(fence, line)
        if n in kept and not was and not fence:
            cut.add(n)
    if not cut:
        return cfg.reflow(text)
    out, run = [], []
    for n, line in enumerate(lines + [None], 1):
        if line is not None and n not in cut:
            run.append(line)
            continue
        full = [i for i, l in enumerate(run) if l.strip()]
        if full:
            run[full[0]:full[-1] + 1] = cfg.reflow("\n".join(run[full[0]:full[-1] + 1])).strip("\n").split("\n")
        out, run = out + run + ([] if line is None else [line]), []
    return "\n".join(out)


def reflow_changes(cfg, text, kept=frozenset()):
    """[(line number, line, the lines it would become)] for every line of `text` the reflow changes; a leading front matter
    block is not prose, and a line numbered in `kept` is left as written."""
    lines = text.split("\n")
    skip = 0
    if lines[0] == FENCE:
        end = next((i for i in range(1, len(lines)) if lines[i] == FENCE), None)
        skip = end + 1 if end is not None else 0
    body = lines[skip:]
    kept = {n - skip for n in kept if n > skip}
    new = reflow_around(cfg, "\n".join(body), kept).split("\n")
    out = {}
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, body, new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        for i in range(i1, min(max(i2, i1 + 1), len(body))):
            if i + 1 in kept:
                continue
            # one line replaced by its parts reads straight off the diff; of several, each is reflowed alone
            becomes = new[j1:j2] if i2 - i1 == 1 else cfg.reflow(body[i]).split("\n")
            out[skip + i + 1] = (body[i], becomes if becomes != [body[i]] else new[j1:j2])
    return [(n, line, becomes) for n, (line, becomes) in sorted(out.items())]


def reflow_problems(cfg, text, where, kept=frozenset()):
    """The REFLOW problems of `text`: each line the reflow changes, at `where(n)`, with the lines it would become."""
    return [{"code": "REFLOW", "id": None, "path": where(n), "msg": line, "becomes": becomes} for n, line, becomes in reflow_changes(cfg, text, kept)]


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
    written, same, problems, bound = [], [], [], bound_entries(cfg)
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
        past = head.count("\n")
        body = reflow_around(cfg, text, {n - past for n in library_entries(bound, path, head + text)})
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


def blank_comments(text):
    """`text` with what its HTML comments hold taken out, line for line; a `<!--` in a code fence or a code span opens none."""
    out, fence, inside = [], None, False
    for line in text.split("\n"):
        if not inside:
            was, fence = fence, fence_after(fence, line)
            if was or fence:
                out.append(line)
                continue
        kept, at = "", 0
        while at < len(line):
            if inside:
                end = line.find("-->", at)
                if end < 0:
                    break
                inside, at = False, end + 3
            else:
                start = line.find("<!--", at)
                while start >= 0 and in_code_span(line, start):
                    start = line.find("<!--", start + 4)
                if start < 0:
                    kept += line[at:]
                    break
                kept, inside, at = kept + line[at:start], True, start + 2  # `<!-->` closes itself
        out.append(kept)
    return "\n".join(out)


def under_heading(dest, named, given):
    """`--under HEADING`: DEST cut at the end of the section of that heading, just before the next heading of its level or a
    higher one, as (what stands above the cut, what follows it without its blank lines at the ends, the number of that
    part's first line in DEST)."""
    want = given.strip()
    if re.match(r"#{1,6}(?:[ \t]|$)", want):
        raise NotRun(f"--under takes the heading's words without its `#` marks, not {given!r}")
    text = dest.read_text(encoding="utf-8", errors="replace") if dest.is_file() else ""
    places = heading_places(blank_comments(text))  # a heading commented out is none
    found = [(at, level) for _, at, level, title in places if title == want]
    if not found:
        raise NotRun(f"{named} has no heading {want!r}")
    if len(found) > 1:
        raise NotRun(f"{named} has the heading {want!r} {len(found)} times, at lines {', '.join(str(at + 1) for at, _ in found)}: "
                     "--under takes a heading that stands once")
    at, level = found[0]
    lines = text.split("\n")
    end = next((n for _, n, lv, _ in places if n > at and lv <= level), len(lines))
    first = next((i for i in range(end, len(lines)) if lines[i].strip()), len(lines))
    return "\n".join(lines[:end]).rstrip("\n"), "\n".join(lines[first:]).rstrip("\n"), first + 1


def cmd_reflow(cfg, a):
    """`--check PATH…`: the lines of each file (a directory's Markdown files) the reflow changes.  `--as DEST
    DRAFT`: the draft's lines the reflow changes, and the markdownlint violations the draft adds appended to
    DEST, or with `--under` at the end of one section of it, under the configuration a record's write runs with;
    nothing is written.  Returns (problems, coverage)."""
    problems = []
    if a.check:
        files = []
        for p in map(Path, a.check):
            if not p.exists():
                raise NotRun(f"{p}: no such file or directory")
            files += sorted(p.rglob("*.md")) if p.is_dir() else [p]
        files, left = without_index(cfg, files, a.check)
        bound = bound_entries(cfg)
        for f in files:
            try:
                text = f.read_text(encoding="utf-8")
            except UnicodeDecodeError as e:
                raise Refused(f"{f}: not UTF-8 ({e.reason} at byte {e.start})")
            problems += reflow_problems(cfg, text, lambda n, f=f: f"{rel(cfg, f)}:{n}", library_entries(bound, f, text))
        return problems, f"{len(files)} file(s) read; reflow via {cfg.reflow_source}" + (f"; {left}" if left else "")
    if why := reads_as_text("DRAFT", a.as_[1]):
        raise NotRun(why)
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
    head, tail, tail_at = None, "", 0  # --under: DEST to the end of the named section, what follows it, and that part's first line
    if a.under is not None:
        head, tail, tail_at = under_heading(dest, a.as_[0], a.under)
    bound = bound_entries(cfg)  # the draft is read where it will stand: an entry for a DEST or a section of references is one
    above = ""
    if bound and dest.is_file():
        above = (dest.read_text(encoding="utf-8", errors="replace").rstrip("\n") if head is None else head) + "\n\n"
    past = above.count("\n")
    problems += reflow_problems(cfg, text, lambda n: f"{draft}:{n}", {n - past for n in library_entries(bound, dest, above + text) if n > past})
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
        lead = had if head is None else head  # what stands above the draft
        tmp.write_text((lead + "\n\n" if lead else "") + text + ("\n\n" + tail if tail else "") + "\n", encoding="utf-8")
        after = mdlint(cfg, tmp)
    finally:
        tmp.unlink(missing_ok=True)
    if after is None:
        return problems, f"reflow via {cfg.reflow_source}; markdownlint ABSENT, so the draft is not linted"
    # DEST's own lines above the draft keep their numbers, and those below it are numbered back to DEST's, so a violation reported in both runs, at its
    # line and with its words, is DEST's and not the draft's
    had_already = set(before[1].splitlines())
    off = len(lead.split("\n")) + 1 if lead else 0  # the draft's first line is the file's line off + 1
    end = off + len(text.split("\n")) + 1  # the blank line after the draft, where DEST goes on below it
    for ln in after[1].splitlines():
        m = re.search(r":(\d+)(?::\d+)?\s+(?:[a-z]+\s+)?(MD\d{3})", ln)  # `file:line[:column] [severity] MDnnn/name …`
        if not m:
            continue
        n, msg, mine = int(m.group(1)), ln[m.start(2):], True
        if tail and n > end:  # a line of DEST below the draft: back to the number it has there
            n, mine = n - end - 1 + tail_at, False
            ln = f"{ln[:m.start(1)]}{n}{ln[m.end(1):]}"
        if ln not in had_already:
            where = f"{draft}:{n - off}" if mine and n > off else f"{dest}:{n}"
            problems.append({"code": "MARKDOWNLINT", "id": None, "path": where, "msg": msg})
    stands = "appended to it" if head is None else f"at the end of its section {a.under.strip()!r}"
    return problems, f"reflow via {cfg.reflow_source}; markdownlint as at {dest}, the draft {stands}"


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
    nav.append({"label": "Balance", "path": "/flow/balance"})
    nav.append({"label": "Check", "path": "/flow/check"})
    columns = ["id", "type", "state", "standing"] + (["forms"] if cfg.has("finding") else []) + ["owner", "rank", "title"]
    selects = {"type": list(cfg.kinds), "value": [*cfg.values, "none"], "deck": [*table_owners(cfg), COMMON], "pile": ["discard", "graveyard"]}
    params = [{"name": n, "choices": selects[n]} if n in selects else n
              for n in ["type", "state", "tag", "owner", "value", "deck", "pile", "grep"] + (["form"] if cfg.has("finding") else []) + ["refers"]]
    flags = ["ranked", "ready", "held", "parked", "blocked", "deep"]
    link = {"column": "id", "path": "/flow/r/{id}"}
    card = {"id": "id", "title": "title", "summary": "summary", "body": "body", "tags": "tags", "rank": "rank", "label": "type",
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
            {"path": "/flow/balance", "view": "markdown", "run": ["balance"], "field": "text", "title": "Balance"},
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
    "rank-file": "a card's `rank` moved into the ranks file, in the order the ranks gave, and the field deleted",
}


def doctor(cfg, today):
    """Every record and binding in an older model's words, each as an item: its path, what is written, what it
    reads now, and for a mechanical class the function that writes the edit."""
    out = []
    raw, task, fnd, ev = cfg.raw, cfg.raw.get("task", {}), cfg.raw.get("finding", {}), cfg.raw.get("evidence", {})
    for name, table in (("task", task), ("finding", fnd)):  # an older model's tables, which the doctor alone reads
        if not isinstance(table, dict):
            raise NotRun(f"flow.toml: `{name}` is {json.dumps(table, default=str, ensure_ascii=False)}, where a table belongs: "
                         f"`[{name}]` is an older model's, so delete the line")
    if not isinstance(fnd.get("statuses", []), (list, str, dict)):  # read as a list below: what cannot be one is refused
        raise NotRun(misplaced("[finding] statuses", fnd["statuses"], "a list of strings"))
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
        out.append(_item("flow.toml", "no [kit] release", f"add `[kit] release = \"{cfg.script_version or 'vX.Y.Z'}\"` once the steps up to "
                         f"{now} are taken: the release the setup last brought the project to; the verify step "
                         "of `/research:migrate` writes it"))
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
            make_dirs(cfg.inbox.parent)
            hold_file(cfg.inbox)
            cfg.inbox.write_text("# Inbox\n", encoding="utf-8")
        out.append(_item(rel(cfg, cfg.inbox), "absent", "the person's inbox: create it, a `# Inbox` title and nothing else", "inbox", mk_inbox))
    recs = load_all(cfg, broken := [])
    for b in broken:
        out.append(_item(b["path"], "a record that does not read", b["msg"]))
    # the records that hold a `rank`: the open cards among them, ordered by the number and then by id (a rank that is no whole
    # number last), are the ranks file's items, where the file holds none; where it holds some, it wins and the fields only go
    have_ranks = bool(recs.ranks.ids)
    holding = [r for r in recs.values() if "rank" in r.fm and r.fm["rank"] is not None and r.type in CARDS
               and (r.fm.get("state") == "open" or r.type == "task" and r.fm.get("state") in OLD_TASK_STATES or r.fm.get("state") == "decomposed")]
    whole = lambda v: isinstance(v, int) and not isinstance(v, bool)
    rank_plan = None if have_ranks else [r.id for r in sorted(holding, key=lambda r: (0, r.fm["rank"], r.id) if whole(r.fm["rank"]) else (1, 0, r.id))]
    rank_written = []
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
        if "rank" in fm:  # the ranked list is a file of its own now: the field moves into it, in the order the ranks gave, and goes
            if rank_plan and r.id in rank_plan:
                now = f"moved into {rel(cfg, cfg.ranks)} as its item {rank_plan.index(r.id) + 1}, and the field deleted"
            elif rank_plan is None and have_ranks:
                now = f"the field deleted: {rel(cfg, cfg.ranks)} holds the ranked list already, and it wins"
            else:
                now = "the field deleted: the card holds no place on the ranked list"

            def fix_rank(fm=fm):
                if rank_plan and not rank_written:
                    rank_written.append(True)
                    make_dirs(cfg.ranks.parent)
                    write_whole(cfg.ranks, ranks_text(rank_plan))
                fm.pop("rank", None)
            add(f"rank: {scalar(fm['rank'])}", now, "rank-file", fix_rank)
            out[-1]["ranks_write"] = bool(rank_plan)  # the fix writes the ranks file, which a line that is no item refuses
    return out


# What reads each binding `flow init` writes, for `flow doctor`'s notes on a key a flow.toml written earlier lacks.
BINDING_READERS = {
    "paths.records": "every command: the records' directory", "paths.index": "`flow index` and `flow check`: the generated index",
    "paths.archive": "the closing transitions: where a closed task moves", "paths.inbox": "`flow state` and the `whatsnext` skill: the person's inbox",
    "paths.log": "`flow log add`, `flow state` and `flow state --check`: the dated log",
    "paths.ranks": "every command that ranks or closes a card, `flow check` and the index: the ranked list, one card a line",
    "paths.runs": "`flow run`, a finding's mint, `flow check` and `flow state --check`: the record of runs",
    "paths.log_archive": "`flow log archive`: where the log's old entries move, beside the log unless bound",
    "paths.reflow_module": "every write and `flow reflow`: the project's own sentence splitter",
    "paths.markdownlint_config": "every write: the markdownlint configuration a new violation is read by",
    "reflow.abbreviations": "every write and `flow reflow`: words the built-in reflow never splits after",
    "card.title_max": "`flow idea`, `flow question`, `flow task`, `flow finding`, `flow goal`, `flow direction` and `flow set … title`: the longest a title may be",
    "card.summary_max": "the same mints and `flow set … summary`: the longest a summary may be",
    "card.values": "`flow idea`, `flow question`, `flow task`, `flow set … value` and `flow find --value`: the levels of a card's value, in rising order",
    "read.budget": "`flow state`, `flow show` and `flow about`, and `flow find` in pages: the characters a read prints before it cuts",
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


def evidence_table(cfg):
    """flow.toml's `[evidence]` table as the file stands, not as cfg read it: (the lines, with the line ends turned to `\\n`, whether the
    file has CRLF line ends, whether they are mixed, the table as parsed, the range of the table's body lines), or None where the file
    is unreadable, not TOML or holds no `[evidence]` table.  The two writers of `[evidence] offered` read the file through it."""
    try:
        raw = (cfg.root / "flow.toml").read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    crlf = "\r\n" in raw
    mixed = crlf and raw.count("\n") != raw.count("\r\n")
    text = raw if mixed else raw.replace("\r\n", "\n")
    try:
        ev = tomllib.loads(text).get("evidence", {})
    except tomllib.TOMLDecodeError:
        return None
    ls = text.split("\n")
    start = next((n for n, l in enumerate(ls) if re.match(r"^\[evidence\]\s*(#.*)?$", l)), None)
    if start is None:
        return None
    end = next((n for n in range(start + 1, len(ls)) if re.match(r"^\[", ls[n])), len(ls))
    return ls, crlf, mixed, ev, range(start + 1, end)


def extend_list_line(m, forms):
    """The one-line list `m` matched (`key = [`, the items, `]` and what follows) with `forms` added after its items, a trailing comma
    of the list kept as the separator and not doubled."""
    inner = m.group(2).rstrip()
    sep = " " if inner.endswith(",") else ", "
    return m.group(1) + (inner + sep if inner.strip() else "") + ", ".join(json.dumps(f) for f in forms) + m.group(3)


def offered_plan(cfg):
    """What `flow doctor` finds of `[evidence] offered`, read from flow.toml's text: (state, forms, new text, why not).  `absent`: no
    such key, set or commented (a commented one is a project's decline, and is left), the forms every form the flow knows, the text
    with the key written where and as `flow init` writes it, after `forms`, a stray comment of `offered`'s with no key under it
    replaced by it; `lacks`: the key stands as a one-line list and a form of `forms` is not in it, the forms those, each added;
    `hand`: either is the case and the doctor cannot write it (the key over several lines, no `forms` line to write it after, a
    file whose line ends are mixed), the forms what is missing and the last item why; `ok` otherwise (a form that is shipped or
    bound and in neither list is left for the person).  A file with CRLF line ends is read and written with them."""
    ok = ("ok", [], None, None)
    found = evidence_table(cfg)  # the file as it stands, not as cfg read it: a run after a write reads the write
    if found is None:
        return ok
    ls, crlf, mixed, ev, body = found
    end = body.stop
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
        ls[key] = extend_list_line(m, missing)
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
        hold_file(cfg.root / "flow.toml")
        with open(cfg.root / "flow.toml", "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
    return state, forms, why


def offered_add(cfg, forms):
    """`flow forms --offered`'s write: each of `forms` added to the one-line `[evidence] offered` list of flow.toml, in place, the file's
    other bytes and its line ends kept, by the extension `offered_plan` makes for `flow doctor --fix`.  Returns (the forms added, the forms
    already there, the new text); refused (`NotRun`, exit 2), nothing written, where a form is none the flow knows, every form is there already, the key
    stands absent or commented out (the doctor writes the first, the second is a decline), or the doctor could not write it either."""
    known = known_forms(cfg)
    unknown = [f for f in forms if f not in known]
    if unknown:
        raise NotRun(f"--offered {', '.join(unknown)}: no form the flow knows; they are {', '.join(known)}")
    found = evidence_table(cfg)
    if found is None:
        raise NotRun(f"flow.toml holds no `[evidence]` table to hold `offered`: add {', '.join(forms)} to `[evidence] offered` by hand")
    ls, crlf, mixed, ev, body = found
    key = next((n for n in body if re.match(r"^#?\s*offered\s*=", ls[n])), None)
    if key is None:
        state, _, _, why = offered_plan(cfg)
        raise NotRun("flow.toml has no `[evidence] offered` key: `flow doctor --fix` writes it" if state == "absent"
                      else f"flow.toml has no `[evidence] offered` key and the doctor cannot write it ({why}): write `offered = [...]` after `forms` by hand, holding {', '.join(forms)}")
    if ls[key].startswith("#"):
        raise NotRun("`[evidence] offered` is commented out in flow.toml, which is a decline: nothing is recorded; remove the comment mark to record a form")
    listed = ev.get("offered")
    m = re.match(r"^(offered\s*=\s*\[)(.*?)(\][ \t]*(?:#.*)?)$", ls[key])
    if mixed or not m or not isinstance(listed, list):
        raise NotRun(f"`[evidence] offered` cannot be written in flow.toml ({'the file' + chr(39) + 's line ends are mixed' if mixed else 'it is not a one-line list'}): "
                      f"add {', '.join(forms)} to it by hand")
    present = [f for f in dict.fromkeys(forms) if f in listed]
    added = [f for f in dict.fromkeys(forms) if f not in listed]
    if not added:
        raise NotRun(f"--offered {', '.join(present)}: already in [evidence] offered")
    ls[key] = extend_list_line(m, added)
    new = "\n".join(ls)
    return added, present, new.replace("\n", "\r\n") if crlf else new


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
            m = re.match(r"^\s*#?\s*\[([A-Za-z_][A-Za-z0-9_-]*(?:\.[A-Za-z_][A-Za-z0-9_-]*)*)\]\s*$", line)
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
        if k in have or section in ("hand", "kit", "evidence.resolvers") or k == "evidence.forms" or section.split(".")[0] in ("roles", "tiers"):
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


# The tables of flow.toml the flow reads, `task` and `finding` those of an older model, which the doctor names by their keys.
FLOW_TABLES = ("kit", "paths", "prefixes", "hand", "card", "read", "question", "evidence", "reflow", "roles", "tiers", "documents",
               "library", "index", "task", "finding")


def doctor_unknown(cfg):
    """What stands in flow.toml under a name the flow does not read, so that it binds nothing: a table at the top, a key above every
    table, a table under `[evidence]` other than `[evidence.resolvers]`.  Never a failure: a project may keep a table of its own there."""
    out = []
    known = tuple(t for t in FLOW_TABLES if t not in ("task", "finding"))  # an older model's two are never suggested

    def near(word, among=known):
        # 0.85: a letter too many or too few (`[role]`, `[kits]`), not a word of the project's own (`[probes]`, `[rules]`)
        return (difflib.get_close_matches(word.lower(), among, n=1, cutoff=0.85) or [None])[0]

    def key(word):  # as TOML writes it: `["role.prover"]` is not `[role.prover]`
        return word if re.fullmatch(r"[A-Za-z0-9_-]+", word) else json.dumps(word, ensure_ascii=False)

    def add(name, close=None):
        out.append({"key": name, "near": close, "text": f"flow.toml: the flow reads no {name}, so it binds nothing here"
                    + (f"; the nearest the flow reads is {close}" if close else "") + "; one the project keeps for itself may stay"})
    for k, v in cfg.raw.items():
        if k in FLOW_TABLES:
            continue
        if not isinstance(v, (dict, list)) or isinstance(v, list) and not (v and all(isinstance(x, dict) for x in v)):
            add(f"`{key(k)}` above the first table")
            continue
        c = near(k)
        if isinstance(v, dict) and v and all(isinstance(x, dict) for x in v.values()):  # `[role.prover]`: named as it is written
            for s in v:  # a role's or a harness's own table is suggested where its name is one they take
                add(f"`[{key(k)}.{key(s)}]`", f"`[{c}.{s}]`" if c in ("roles", "tiers") and ROLE_NAME.fullmatch(s) else f"`[{c}]`" if c else None)
        else:
            add(f"`[{key(k)}]`", f"`[{c}]`" if c else None)
    ev = cfg.raw.get("evidence", {})
    for k, v in ev.items() if isinstance(ev, dict) else ():
        if isinstance(v, dict) and k != "resolvers":
            add(f"`[evidence.{key(k)}]`", "`[evidence.resolvers]`" if near(k, ("resolvers",)) else None)
    return out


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
    if any(it.get("ranks_write") for it in items if it["fix"] is not None):  # before the first edit: the ranks file is rewritten from its items
        refuse_bad_ranks(cfg, read_ranks(cfg))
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
            make_dirs(dest_dir)
            hold_file(it["rec"].path)
            hold_file(dest)
            shutil.move(str(it["rec"].path), str(dest))
            it["rec"].path = dest
            fixed[it["cls"]] += 1
            written[it["cls"]].add(rid)
            changed.add(rid)
    if fixed:
        make_dirs(cfg.index.parent)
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
ranks = "{dir}/RANKS.md"          # the ranked list, first to last, one card a line; written by `flow rank` and the closings
runs = "{dir}/runs"               # the record of runs, one line a run in a file a month; written by `flow run add` and by a finding's mint
{log}# reflow_module = "scripts/reflow.py"   # exports reflow_text(text): one sentence per line; built-in otherwise
# markdownlint_config = ".markdownlint.jsonc"  # a NEW violation after a write reverts it

# [reflow]
# abbreviations = ["Phys", "Rev"]   # words the built-in reflow never splits after, as spelled, without the last full stop: a journal's names, the project's own; unused where reflow_module is bound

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

[read]
budget = 14000      # the characters a read prints before it cuts: `flow state`, `flow show`, `flow about`, `flow find` in pages; `flow balance` lists a card whose statement is over it

# Roles: each names a tier and an effort, and `[tiers]` is the only place a model is named;
# a role left unbound is dispatched as the harness has it.
# [roles.prover]
# tier = "default"      # a word of [tiers.HARNESS]
# effort = "medium"     # the word the harness's dispatch takes, passed as written
# outcomes = ["landed", "walled", "refuted", "withdrawn"]   # a role of the project's own lists its outcomes here; the kit's roles have theirs
# [tiers.claude-code]
# strong = "opus"       # tier = the model's name as that harness's dispatch takes it
# default = "sonnet"
# light = "haiku"

{research}[index]
recent_findings = 10
oldest_ideas = 5
# due_within = 14   # `flow state` lists the tasks due within this many days, and every passed date; unset, all

[kit]
# The research-kit release the setup last brought this project to: written by `flow init`, moved by the
# verify step of `/research:migrate` once every step up to the installed release is taken.  A flow
# script older than it refuses to write, the project having been brought further on another machine.
{kit}
"""

INIT_RESEARCH = """[question]
sizes = ["small", "medium", "large"]

[evidence]
# The forms a finding's evidence takes, each item `form:target`, the finding's trust the forms it carries; `stated`
# may also stand alone, and it holds no ruling.
# The kit ships five: formal (a declaration of the prover's library, machine-checked), statistical (a probe of the
# register, or a committed result by its path), peer-reviewed (a card of the library), stated (a fact that
# cannot be validated, accepted as stated; its target, where it has one, a row, a statement or a heading of a
# document of the project) and reference (any other source, a link).  Keep the ones the project accepts and
# add its own words; the instructions say what each means here.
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
# by a label in its source, `<!-- finding-0012 -->` (LaTeX: `% finding-0012`), alone on the line under the part or closing its line.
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
- The records hold the research and the work around it, and no decision: a finding is a result that says under
  which conditions or parameters something is or was true, or gave which numbers, so that the findings taken out
  of this project still stand.  A decision of the person's is no record, since it may change and a finding does
  not: a standing rule is written in this file, a decision with its reasons in the place this project keeps them
  (named here: its decision records, a document of its own, or this file), and only a decision on where the
  research goes becomes a goal or a direction, on the person's word.
- A record's state changes only through a `flow` transition; bodies are edited by hand,
  one sentence per line; `flow check` runs before a commit (a hook where the project has them).
- The ranked list in `{records}/INDEX.md` is the schedule of the work.
{log_line}{runs_line}- Where the project keeps a registry of its deliverables — what it produces and in what order —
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
RUNS_BOUND = ("- The record of runs is `{runs}/`, one line a run, written by `flow run add` and by a finding's mint and never by hand; "
              "`flow.toml`'s `[roles]` binds each role's tier and effort and `[tiers]` the models' names, the only place of the project "
              "that names a model.\n")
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
        kit=f'release = "{release}"' if release else '# release = "vX.Y.Z"   # unknown: written by the verify step of `/research:migrate`')


def init_instructions(root):
    """The paragraphs `flow init` prints, for the bindings as they stand: the records directory and the log read from
    the project's flow.toml where one stands and reads, the defaults otherwise.  It writes nothing and refuses nothing."""
    try:
        paths = tomllib.loads((root / "flow.toml").read_text(encoding="utf-8")).get("paths", {})
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        paths = {}
    paths = paths if isinstance(paths, dict) else {}
    records, log, runs = str(paths.get("records") or "records"), paths.get("log"), paths.get("runs")
    return INSTRUCTIONS.format(records=records, log_line=LOG_BOUND.format(log=log) if log else LOG_UNBOUND,
                               runs_line=RUNS_BOUND.format(runs=str(runs).rstrip("/")) if runs else "")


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
        # a rewrite keeps the release the setup last brought the project to: only the verify step of `/research:migrate` moves it,
        # and a file with none gets the commented line, which `flow doctor` names until a migration writes it
        release = theirs if release_key(theirs) else None
        if release_key(mine) and release_key(theirs) and release_key(theirs) > release_key(mine):
            raise Refused(f"{toml}'s [kit] release is {theirs} and this flow script is {mine}: the project was brought to {theirs} "
                          f"on another machine or checkout; move this plugin to {theirs} first: {KIT_MOVE}")
    kinds = list(TYPES)
    owners = a.owner or ["agent", "owner"]
    for o in owners:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", o):
            raise Refused(f"--owner {o!r}: an owner is one word of letters, digits, `_` and `-` (it is a key of flow.toml)")
    if why := directory_log(root, a.log):  # before anything is written: the bindings would be refused after
        raise Refused(why)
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
    if not cfg.ranks.is_file():
        cfg.ranks.parent.mkdir(parents=True, exist_ok=True)
        cfg.ranks.write_text(ranks_text([]), encoding="utf-8")
        written.append(rel(cfg, cfg.ranks))
    cfg.index.write_text(render_index(cfg, load_all(cfg)), encoding="utf-8")
    written.append(rel(cfg, cfg.index))
    return written


# --- selftest ----------------------------------------------------------------


def selftest():
    """The selftest, a file beside this one, run in this script's own names: no other command compiles it."""
    script = Path(__file__).resolve()  # the file a symlink leads to, whatever the link is named
    path = script.with_name(script.stem + "_selftest.py")
    if not path.is_file():
        print(f"the selftest is not beside this script: {path.name}", file=sys.stderr)
        return 2
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), globals())
    return selftest_run()


# --- dispatch ----------------------------------------------------------------

class SubParser(argparse.ArgumentParser):
    """A subcommand's parser, which refuses an argument it does not know itself: its own usage line and the error, where
    the parent would print the usage of the whole command list."""

    def parse_known_args(self, args=None, namespace=None):
        ns, extras = super().parse_known_args(args, namespace)
        if extras:
            self.error(f"unrecognized arguments: {' '.join(extras)}")
        return ns, extras


@functools.cache  # built once a process: a selftest runs thousands of commands, and a build asks gettext for every option
def build_parser(roles=None):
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
        p.add_argument("--body", metavar="FILE", help=BODY_HELP + (", required: the body is written first, and the title and the summary are derived from it" if kind in CARDS else ""))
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
    p.add_argument("--evidence", action="extend", nargs="+", metavar="FORM:TARGET", help="one item or more (`stated` alone where there is no reference); repeatable; required unless --compose is given")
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
    p.add_argument("--dry-run", action="store_true", help="with --refill: print what the refill would draw and pass over, and write nothing")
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
                   help="a path's move, alone, OLD and NEW each form:path with no `#`: in every finding, a removed one too, each item under OLD, by whole "
                        "path components, is swapped for the same item under NEW; repeatable, the longest OLD winning and the pairs applied at once; "
                        "all or none")
    p.add_argument("--move-from", dest="move_from", metavar="FILE",
                   help="--move's pairs from FILE (`-` for the standard input), one JSON object a line, {\"old\": \"form:path\", \"new\": \"form:path\"}")
    p = sp.add_parser("reach"); p.add_argument("goal"); p.add_argument("--reason", required=True, help="what shows it reached")
    p = sp.add_parser("giveup"); p.add_argument("goal"); p.add_argument("--reason", required=True)
    p = sp.add_parser("drop"); p.add_argument("direction"); p.add_argument("--reason", required=True)
    p = sp.add_parser("consume"); p.add_argument("idea")
    p = sp.add_parser("remove", help="an open idea, a question open or closed, an open task never started or a standing finding removed, its card kept: "
                      "most often one that was wrongly created")
    p.add_argument("id"); p.add_argument("--reason", required=True, help="why the card should not stand, kept with the day: `Wrongly created: …`, `Dropped: …`, `Shown not to hold: …`")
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
    p.add_argument("--add", action="store_true", help="the items join the block that holds: its date kept, its reason replaced, a dated note saying what it read")
    p.add_argument("--replace", action="store_true", help="the items and the reason replace those of the block that holds: its date kept, a dated note saying what it read; "
                   "on a card not blocked, a plain block")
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
    p = sp.add_parser("restate", help="a live record's statement, the body before its first dated note, replaced by a file's text, what it read kept in a dated note")
    p.add_argument("id")
    p.add_argument("--body", required=True, metavar="FILE", help="a file, or `-` for the standard input, whose text is the new statement: it holds no line that opens as a dated note")
    p.add_argument("--note", metavar="WHY", help="why it is restated, one line, in the dated note after `restated;`")
    p = sp.add_parser("crosscheck", help="who read a standing finding beyond the session that minted it, and the day, with a dated note of what was opened")
    p.add_argument("finding", nargs="?")
    p.add_argument("--by", metavar="WHO", help="who read it: the reader, in words on one line; required with FINDING")
    p.add_argument("--body", metavar="FILE", help="a file, or `-` for the standard input, whose text is appended under the date: what was opened and what was not checked; required with FINDING")
    p.add_argument("--from", dest="from_file", metavar="FILE",
                   help="many findings of one read, instead of FINDING: FILE (`-` for the standard input) holds one JSON object a line, "
                        "{\"id\": \"finding-0012\", \"by\": \"WHO\", \"body\": \"the note's text\"}; all or none")
    p = sp.add_parser("split", help="a card split into parts, every link that names it decided: --plan writes the plan, --from applies it, all or none")
    p.add_argument("id"); p.set_defaults(split_parser=p)
    p.add_argument("--plan", metavar="FILE", help="the plan's rows, one JSON object a line, written to FILE or, for `-`, to the standard output; nothing else is written")
    p.add_argument("--from", dest="from_file", metavar="FILE", help="the plan, filled, applied or refused whole (`-` for the standard input)")
    p = sp.add_parser("find")
    for f in ("type", "state", "tag", "owner", "grep"):
        p.add_argument("--" + f)
    p.add_argument("--value", help="the ideas, questions, tasks and findings of that value, one of `[card] values`; `none` every one not judged, the closed among them (`--state open` with it, the live cards; a finding is `standing`)")
    p.add_argument("--signals", action="store_true", help="with --type finding: beside each finding the question it answers and what that question serves, the parts of the documents "
                   "whose label names it, and how many records name it in `references`; the inputs of a judgment, never its verdict")
    p.add_argument("--by-value", action="store_true", help="with --type finding: the findings in the order of their value, highest first, then the records naming each in `references`, "
                   "then newest first, the findings not judged last")
    p.add_argument("--by-evidence", action="store_true", help="with --type finding: the findings under a heading for each file their evidence names, the largest first, each printed once")
    p.add_argument("--summaries", action="store_true", help="under each row the record's summary, on one line")
    p.add_argument("--from", dest="frm", type=int, metavar="N", help="a page of the rows, from row N (1 where only --budget is given); the closing line names the next page's")
    p.add_argument("--budget", type=int, metavar="CHARS", help="a page of the rows, ending before the row that would pass CHARS characters, one row at least "
                   "(`[read] budget` where only --from is given, 14000 where that is unset)")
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
    p.add_argument("--unnamed", action="store_true", help="the records no record that is not removed names by a link, and no part of a document by its label; "
                   "`--type finding` with it, the standing findings nothing names: a list to read, never a verdict")
    p.add_argument("--deck", metavar="OWNER|common", help="the cards of that deck that are in no hand")
    p.add_argument("--pile", metavar="discard|graveyard", help="the closed cards of a pile")
    p.add_argument("--id", action="append", dest="id_", metavar="ID", help="these records, a removed one among them; repeatable")
    p.add_argument("--words", metavar="\"W W …\"", help="the records that hold the words, split on spaces and matched without case as parts of words, ranked: title, then summary "
                   "(with the title and the tags), then body, then some of the words; the live records before the closed, the first twenty (--top N for another number)")
    p.add_argument("--top", type=int, metavar="N", help="with --words: the rows printed (20 where not given)")
    p = sp.add_parser("table", help="the table as it lies: each owner's hand and deck, the common deck, the two piles")
    p.add_argument("--top", type=int, default=5, help="the cards a deck shows, from its top (five where not given)")
    p = sp.add_parser("show"); p.add_argument("ids", nargs="+", metavar="ID", help="one or more, each printed in turn within its own budget")
    p.add_argument("--all", action="store_true", help="the whole file, every dated note, whatever the budget")
    p.add_argument("--budget", type=int, metavar="N", help="the characters printed before the statement and the dated notes are cut (`[read] budget` where not given, 14000 where that is unset); under --json the record is always whole")
    p = sp.add_parser("graph"); p.add_argument("--from", dest="frm", metavar="ID"); p.add_argument("--dot", action="store_true")
    p.add_argument("--depth", type=int, metavar="N", help="with --from: the records within N links of ID, either direction (2 where not given); 0 the whole connected part")
    p = sp.add_parser("index"); p.add_argument("--check", action="store_true"); p.add_argument("--print", action="store_true", dest="print_")
    p = sp.add_parser("check")
    p.add_argument("--staged", action="store_true", help="check what a commit will hold, the git index, not the working tree (the commit hook's entry)")
    p = sp.add_parser("state"); p.add_argument("--from", dest="frm", type=int, default=0); p.add_argument("--budget", type=int, help="the characters printed (`[read] budget` where not given, 14000 where that is unset)")
    p.add_argument("--check", action="store_true", help="what a machine can see of a freeze; exit 1 on a failure, "
                                                         "2 where a part could not be decided")
    p = sp.add_parser("run", help="the record of runs: what model and effort each run ran at, by the harness's own statement")
    rp = p.add_subparsers(dest="run_cmd", required=True, metavar="{pending,add,list,line}")
    of_session = "the session's id; CLAUDE_CODE_SESSION_ID where not given"
    q = rp.add_parser("pending", help="the subagents that stopped and have no line in the record"); q.add_argument("--session", metavar="ID", help=of_session)
    q.add_argument("--all", action="store_true", help="the project's other sessions on this machine too, and the recorded runs with no outcome yet")
    q = rp.add_parser("add", help="a line a run: the subagents named, --rest every pending one, with neither the session itself",
                      formatter_class=argparse.RawDescriptionHelpFormatter, epilog=role_help(dict(roles or RUN_ROLES.items())))
    q.add_argument("agent", nargs="*", metavar="AGENT", help="an agent's id, or a prefix of exactly one: of the session's spool, else of the project's other sessions or of the record")
    q.add_argument("--role", required=True, help="writer, prover, cold-reader, second-reader, other or a role of the project's `[roles]`")
    q.add_argument("--for", dest="for_", nargs="+", action="extend", metavar="ID", help="the records the run worked on or read")
    q.add_argument("--produced", nargs="+", action="extend", metavar="ID", help="the records it produced")
    q.add_argument("--outcome", metavar="WORD", help="what came of it, a word of the role's outcomes")
    q.add_argument("--verdict", nargs="+", action="extend", metavar="ID:WORD[:changed]", help="a second reader's verdict, a finding each")
    q.add_argument("--model", help="only where the harness stated neither model nor effort")
    q.add_argument("--effort", help="only where the harness stated neither model nor effort")
    q.add_argument("--harness", help="the harness's name, only where the harness stated none")
    q.add_argument("--session", metavar="ID", help=of_session)
    q.add_argument("--rest", action="store_true", help="every pending run")
    q.add_argument("--elsewhere", action="store_true", help="a run outside this session, such as a prover the person ran in a session of their own: the spool is not read, and --model and --effort say what is known")
    q = rp.add_parser("list", help="the record, the newest line of each run, oldest first")
    q.add_argument("--role"); q.add_argument("--since", metavar="DAY|TIME", help="the lines from a day on, or the runs that ended at or after a UTC time, 2026-01-31T08:00Z")
    q.add_argument("--session", metavar="ID")
    g = q.add_mutually_exclusive_group()
    g.add_argument("--sum", action="store_true", help="what the subagents' runs cost, the pending ones too: tokens and minutes for each role and model, and the total")
    g.add_argument("--count", action="store_true", help="a row for each role, model, effort and outcome or verdict, with its count")
    g.add_argument("--reads", action="store_true", help="a line a finding a second reader gave a verdict: its reads with their verdicts, who wrote it and how often it was rewritten, "
                   "the most often flagged first")
    q = rp.add_parser("line", help="the one line a log entry carries for the session"); q.add_argument("--session", metavar="ID", help=of_session)
    p = sp.add_parser("role", help="the model and the effort flow.toml binds for a role's dispatch; writes nothing")
    p.add_argument("name", nargs="?", metavar="NAME", help="a role of the kit's or of `[roles]`; every role where not given")
    p.add_argument("--harness", help="the harness whose `[tiers]` maps the tier; claude-code where CLAUDECODE is 1")
    p = sp.add_parser("log"); lp = p.add_subparsers(dest="log_cmd", required=True, metavar="{add,archive}")
    p = lp.add_parser("add", help="FILE: one entry, written at the top of the log; `-` reads it from the standard input")
    p.add_argument("file")
    p.add_argument("--freeze", action="store_true", help="the entry closes a freeze: its Freeze paragraph, `**Freeze.** TODAY.`, is added at its end where FILE holds none")
    lp.add_parser("archive", help="--before DATE: the older entries moved, one file per month").add_argument("--before", required=True)
    p = sp.add_parser("reflow"); g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", nargs="+", metavar="PATH", help="exit 1 on a line the reflow changes, each printed with the lines it would become")
    g.add_argument("--as", nargs=2, metavar=("DEST", "DRAFT"), dest="as_", help="the draft checked as if appended to DEST, a file or a record's id, or standing where --under says: the reflow and markdownlint")
    p.add_argument("--under", metavar="HEADING", help="with --as: the draft checked as standing at the end of DEST's section of this heading, its words without the `#` marks")
    p.set_defaults(reflow_parser=p)
    g.add_argument("--write", nargs="+", metavar="TARGET", help="rewrite each target's body, a file or a record's id, one sentence per line, then run markdownlint; a file that fails is put back")
    p = sp.add_parser("doctor", help="the records and bindings an older model wrote, and what each reads now")
    p.add_argument("--fix", action="store_true", help="write every edit whose line states it, in place; what needs judgment stays for the hand; "
                   "`[evidence] offered` is written where absent, with every form the flow knows, and a form of `forms` is added where the key lacks it, no other")
    p.add_argument("--all", action="store_true", help="list each mechanical edit, not only the count per class")
    sp.add_parser("directions", help="the open directions as the owner's list")
    p = sp.add_parser("tags", help="every tag in use with its records, then the untagged"); p.add_argument("--type")
    p.add_argument("--counts", action="store_true", help="one line a tag, `tag (N)`, the most held first, then how many tags, how many held by one record and how many records are untagged")
    p = sp.add_parser("touched", help="the records changed since the log's newest committed entry, for today's entry to name")
    p.add_argument("--since", metavar="REV", help="since this commit instead")
    p.add_argument("--unnamed", action="store_true", help="only those no line the log gained since the base names")
    p.add_argument("--ids", action="store_true", help="the ids alone, on one line")
    p = sp.add_parser("report", help="the frame of the report of `whatsnext` or `freeze`: the tables and statuses the script computes, a marked place for each line that is the agent's")
    p.add_argument("which", choices=("whatsnext", "freeze"), help="the report")
    p.add_argument("--since", metavar="REV", help="the base revision to compare the records with: HEAD for whatsnext, the previous freeze for the freeze (the commit in which the newest committed Freeze paragraph first appeared; where none is committed, the log's newest committed entry, said in a line after `Compared with`, and in `base_note` under --json)")
    p.add_argument("--all", action="store_true", help="freeze: a row of its own for every finding that stood at the base and changed and for every closed card whose state did not "
                   f"change, where either are more than {FINDINGS_ROWS} and otherwise one row a kind of change, every file changed outside the "
                   "records and every id of the checklist's second read; under --json the rows and the files are always all there")
    p.add_argument("--top", type=int, default=REPORT_TOP, help="whatsnext: the cards `Next by rank` lists (five where not given)")
    p = sp.add_parser("artifacts", help="every repository path a record refers to, with the records naming it")
    p.add_argument("--uncited", metavar="PATH", help="instead, the places of one Markdown document (headings, numbered statements, table rows) that no finding's evidence anchors to")
    p = sp.add_parser("about", help="what the records hold on a subject: the given records and those within --depth links, in sections")
    p.add_argument("ids", nargs="+", metavar="ID", help="a record of any kind")
    p.add_argument("--depth", type=int, default=ABOUT_DEPTH, metavar="N", help=f"the links followed from the given records, either direction ({ABOUT_DEPTH} where not given)")
    p.add_argument("--budget", type=int, metavar="N", help="the characters printed, the nearest records first (`[read] budget` where not given, 14000 where that is unset); the records cut are counted in the closing line")
    p = sp.add_parser("balance", help="what may be out of balance in the records, read-only: statements over the read budget, long histories, cards returned most, records named most, the goals' regions, loose records, tags and what a session reads whole")
    p.add_argument("--top", type=int, metavar="N", help=f"the lines a heading prints ({BALANCE_TOP} where not given)")
    p = sp.add_parser("parts", help="the parts of the documents compiled from the records, by the labels naming their records, and those that must carry one and do not")
    p.add_argument("paths", nargs="*", metavar="PATH", help="the documents to read, each one of [documents] globs' files; all of them where none is given")
    p.add_argument("--missing", action="store_true", help="only the parts that must name a finding and carry no label")
    p.add_argument("--strict", action="store_true", help="exit 1 where a part that must carry a label has none, whatever `strict` in flow.toml says")
    p = sp.add_parser("forms", help="each evidence form with whether the project accepts and was offered it and how many standing findings carry it; a read, but under --offered")
    p.add_argument("--drop", action="append", metavar="FORM", help="repeatable: the findings that keep an item of another accepted form were these forms dropped "
                   "(each with the items that would go), and those left with none (each with the question it answers and what that serves)")
    p.add_argument("--offered", action="append", metavar="FORM", help="repeatable: add FORM to `[evidence] offered` in flow.toml, in place, then print "
                   "the rows; refused, nothing written, for a form the flow does not know, one already there, or an `offered` the doctor cannot write; not with --drop or --plan")
    p.add_argument("--plan", metavar="FILE", help="with --drop: the first group as rows for `flow evidence --retire-from`, {\"id\", \"old\", \"reason\"}, "
                   "written to FILE or, for `-`, to the standard output; no row for the second group")
    p = sp.add_parser("batch", help="many writes in one run, all or none: a file of one JSON object a line, each naming a command and its arguments")
    p.add_argument("file", metavar="FILE", help='the rows, or `-` for the standard input: {"do": "note", "id": "task-0012", "body": "the text"}; "as": "x" names what '
                   'the row makes, and "@x" stands for its id in a later row')
    sp.add_parser("pages")
    p = sp.add_parser("init"); p.add_argument("--records", default="records")
    p.add_argument("--log"); p.add_argument("--owner", action="append", help="repeatable"); p.add_argument("--force", action="store_true")
    p.add_argument("--print-instructions", action="store_true", dest="print_instructions",
                   help="print the paragraphs for the instructions file, for the bindings as they stand, and write nothing")
    return ap


TAG_WRITERS = ("idea", "question", "task", "finding", "goal", "direction", "tag", "split")  # the commands that write a tag the person chose: a mint's --tag, `tag ID +T`, a split part's "tags"
TRANSITIONS = {"idea": cmd_idea, "question": cmd_question, "task": cmd_task, "finding": cmd_finding, "goal": cmd_goal,
               "direction": cmd_direction, "draw": cmd_draw, "return": cmd_return, "pass": cmd_pass, "make": cmd_make, "abort": cmd_abort,
               "answer": cmd_answer, "impossible": cmd_impossible, "wrong": cmd_wrong, "reopen": cmd_reopen,
               "consume": cmd_consume, "remove": cmd_remove, "reach": cmd_reach, "giveup": cmd_giveup, "drop": cmd_drop,
               "park": cmd_park, "unpark": cmd_unpark, "block": cmd_block, "unblock": cmd_unblock,
               "rank": cmd_rank, "checked": cmd_checked, "set": cmd_set, "ref": cmd_ref, "serves": cmd_serves,
               "tag": cmd_tag, "note": cmd_note, "restate": cmd_restate, "evidence": cmd_evidence, "crosscheck": cmd_crosscheck, "split": cmd_split}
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
    d = with_rank(r)
    d["path"] = rel(cfg, r.path)
    if r.type not in NEEDS_SUMMARY and not r["summary"] and r.body.strip():  # a goal or a direction with none: its face shows how the body begins
        d["body"] = r.body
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


def refresh_index(cfg, recs):
    """The index written where it differs from what the records render, after a run of many writes: its path, or None where
    it stood."""
    text = render_index(cfg, recs)
    if cfg.index.is_file() and cfg.index.read_text(encoding="utf-8") == text:
        return None
    make_dirs(cfg.index.parent)
    write_whole(cfg.index, text)
    return rel(cfg, cfg.index)


BATCHED = tuple(c for c in TRANSITIONS if c != "split")  # what a row may do: every transition of one card; a split has a plan of its own
# the arguments that take a record's id, where a row writes `@NAME`; a crosscheck's `by` is a reader
BATCH_IDS = ("id", "ids", "ref", "serves", "compose", "answers", "by", "set", "task", "question", "idea", "goal", "direction", "finding", "changes", "on")


def batch_bulk(do):
    """The arguments of a command that are its own forms for many, which no row takes."""
    return ("from_file", "replace_from", "retire_from", "move", "move_from") if do == "evidence" else ("from_file",)


def reread(cfg, recs):
    """The records after a batch's row: the files the row wrote read again, the others kept, in the order `load_all` gives."""
    for entry in _JOURNAL[_BATCH[0]["mark"]:]:
        path = entry[-1] if entry[0] == "move" else entry[1]
        if path == cfg.ranks:
            recs.ranks = read_ranks(cfg)
            for r in recs.values():
                r.ranks = recs.ranks
        elif cfg.id_re.match(path.name) and path.is_file():
            r = parse(path)
            r.ranks = recs.ranks
            recs[r.id] = r
    held = sorted(recs.items(), key=lambda x: x[1].path)
    recs.clear()
    recs.update(held)
    return recs


def batch_documents(cfg):
    """The compiled documents' parts, read once a batch: no row writes a document."""
    if not _BATCH[0]:
        return read_documents(cfg, None)
    if _BATCH[0]["documents"] is None:
        _BATCH[0]["documents"] = read_documents(cfg, None)
    return _BATCH[0]["documents"]


def naming_removed(recs, gone):
    """The live records that name one of `gone`, the records a batch removed, by a link: one entry a record, with the ids."""
    naming = defaultdict(list)
    for i in sorted(gone):
        for x, _ in linked_by(recs, i):
            if live(x) and i not in naming[x.id]:
                naming[x.id].append(i)
    return [{"id": i, "state": recs[i]["state"], "title": recs[i]["title"], "names": ids} for i, ids in sorted(naming.items())]


def parts_naming_removed(cfg, gone):
    """The parts of the documents whose label names one of `gone`: `flow check` fails each (D1).  A document that cannot be read
    is left out, the check's to say: a list after the rows refuses nothing."""
    naming = defaultdict(list)
    for f in document_files(cfg) if gone else []:
        try:
            parts = read_documents(cfg, None, [f])[0]["parts"]
        except Refused:
            continue
        for p in parts:
            if p["id"] in gone and p["id"] not in naming[p["path"], p["line"]]:
                naming[p["path"], p["line"]].append(p["id"])
    return [{"path": path, "line": line, "names": ids} for (path, line), ids in sorted(naming.items())]


def mended(recs, line):
    """Whether a row's line saying that a question now fails `flow check`, its answer removed, is no longer so."""
    m = re.match(r"(\S+) was answered by (\S+) and now fails `flow check`: ", line)
    return bool(m) and not (recs[m[1]]["state"] == "answered" and recs[m[1]]["answered_by"] == m[2])


def batch_lint(cfg, wrote):
    """What markdownlint newly reports in the files a batch wrote, as [(the rows that wrote the file, what a refusal says)]:
    the files as they stand and, only where one that stood before is reported, as it was, put back for the read."""
    first, moved = {}, object()  # the file where it stands now -> its text before the batch, None where it is new
    for entry in _JOURNAL:
        if entry[0] == "run":  # a line of the record of runs is no Markdown
            continue
        if entry[0] == "file":
            if first.get(entry[1], moved) is moved:
                first[entry[1]] = entry[2]
        else:
            first[entry[2]] = first.pop(entry[1], moved)
    first = {path: path.read_text(encoding="utf-8") if old is moved else old for path, old in first.items() if path != cfg.ranks and path.is_file()}
    after = lint_files(cfg, list(first))
    if after is None:
        return []
    was = {path: Counter() for path in first}
    if again := [path for path, old in first.items() if old is not None and after[path][0]]:
        news = {path: path.read_text(encoding="utf-8") for path in again}
        try:
            for path in again:
                write_whole(path, first[path])
            was.update({path: codes for path, (codes, _) in (lint_files(cfg, again) or {}).items()})
        finally:
            for path, text in news.items():
                write_whole(path, text)
    found = []
    for path in first:
        if failed := sorted(k for k, n in after[path][0].items() if n > was[path][k]):
            rows = list(dict.fromkeys(wrote.get(path, ())))
            found.append((rows, f"markdownlint reports NEW violations in {rel(cfg, path)}"
                          + (f", which rows {', '.join(map(str, rows))} wrote" if len(rows) > 1 else "") + f":\n{after[path][1]}"
                          + "".join(f"\n{MDLINT_FIXES[k]}" for k in failed if k in MDLINT_FIXES)))
    return found


def shared_lines(rows):
    """The lines of a batch's rows as [(a line with its indented lines, the rows that print it)], in the order first printed: a
    line several rows print in the same words is said once."""
    said = {}
    for r in rows:
        blocks = []
        for ln in r["lines"]:
            if ln[:1].isspace() and blocks:
                blocks[-1].append(ln)
            else:
                blocks.append([ln])
        for block in blocks:
            at = said.setdefault(tuple(block), [])
            if r["row"] not in at:
                at.append(r["row"])
    return list(said.items())


def run_batch(cfg, a, rows, today, as_json, quiet):
    """`flow batch FILE`: each row one transition, in the file's order, a later row reading what an earlier one wrote; written
    whole or not at all, every refused row named, markdownlint and the index once."""
    out = {"ok": True, "command": "batch", "rows": [], "refused": [], "created": [], "changed": [], "index": None, "problems": []}
    if ahead := kit_ahead(cfg):  # once for the run, not once a row
        raise Refused(ahead)
    given, names, wrote, failed = {}, {}, {}, set()
    recs = load_all(cfg)
    _JOURNAL.clear()
    _BATCH[0] = {"texts": {}, "mark": 0, "recs": recs, "documents": None, "touched": set()}
    done = False
    found = {p: (p.read_bytes(), p.stat().st_mode) for p in (*cfg.research.rglob("*"), cfg.ranks, cfg.index) if p.is_file()}
    stood = {d for d in cfg.research.rglob("*") if d.is_dir()}
    hush = _HOLD[0]["hush"]  # the signals of the command that holds this run (`writing`)
    try:
        for n, row, why in rows:
            _BATCH[0]["mark"] = len(_JOURNAL)
            do = row["do"] if row else None
            name = None
            try:
                if row:
                    name = batch_name(row, given)
                    if name:
                        given[name] = n
                if why:
                    raise Refused(why)
                ids = tuple(k for k in BATCH_IDS if (do, k) not in (("crosscheck", "by"), ("tag", "changes")))
                args = batch_args(build_parser(), row, n, BATCHED, batch_bulk(do), ("body", "resolution"), ids, names, failed)
                if wrong := misshaped(args):
                    raise Refused(wrong[1])
                args.json, args.root, args.today = False, None, None
                said, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(said), contextlib.redirect_stderr(err):
                    _, res = _dispatch(cfg, args, today, False, False)
                if not res["ok"]:
                    raise Refused(res["problems"][-1]["msg"])
                if name and not res["created"]:
                    raise Refused(f'"as" names what a row makes, and {do} makes nothing')
                sys.stderr.write(err.getvalue())  # a warning of a row that wrote
            except Refused as e:
                rollback()
                _BATCH[0]["recs"] = load_all(cfg)  # a refused transition may have touched the ones in memory
                out["refused"].append({"row": n, "do": do, "msg": str(e)})
                if name:
                    failed.add(name)
                continue
            for entry in _JOURNAL[_BATCH[0]["mark"]:]:
                if entry[0] == "run":
                    continue
                if entry[0] == "move":
                    wrote[entry[2]] = wrote.pop(entry[1], []) + [n]
                else:
                    wrote.setdefault(entry[1], []).append(n)
            if name:
                names[name] = res["created"][0]
            out["rows"].append({"row": n, "do": do, "created": res["created"], "changed": res["changed"],
                                "lines": [ln for ln in said.getvalue().splitlines() if not ln.startswith("index refreshed: ")]})
        # the linter reads what the other rows wrote even where one is refused, so that one run names everything
        out["refused"] += [{"row": at[-1] if at else None, "do": None, "msg": msg} for at, msg in batch_lint(cfg, wrote)]
        out["refused"].sort(key=lambda r: r["row"] or 0)
        if not out["refused"]:
            _JOURNAL.append(("file", cfg.index, cfg.index.read_text(encoding="utf-8") if cfg.index.is_file() else None))
            last = load_all(cfg)
            out["index"] = refresh_index(cfg, last)
            gone = {i for row_ in out["rows"] if row_["do"] == "remove" for i in row_["changed"] if last[i]["state"] == "removed"}
            out["naming_removed"] = naming_removed(last, gone)
            out["parts_naming_removed"] = parts_naming_removed(cfg, gone)
            for row_ in out["rows"]:  # a row's line that a removed finding leaves a question failing is dropped where a later row mended it
                row_["lines"] = [ln for ln in row_["lines"] if not mended(last, ln)]
            commit(whole=True)
            done = True
    finally:  # an interrupt, or an error that is no refusal, leaves the tree as a refused row does
        hush()
        try:
            if not done:
                _BATCH[0]["mark"] = 0
                rollback()
                for p in _BATCH[0]["touched"] & found.keys():  # the undo writes text: each file's own bytes and mode go back
                    p.write_bytes(found[p][0])
                    p.chmod(found[p][1])
                for d in sorted((d for d in cfg.research.rglob("*") if d.is_dir() and d not in stood), reverse=True):
                    if not any(d.iterdir()):
                        d.rmdir()  # made for a file that is now gone
        finally:
            _JOURNAL.clear()
            _BATCH[0] = None
    if out["refused"]:
        out.update(ok=False, rows=[], problems=[{"code": "REFUSED", "id": None, "path": None, "msg": f"row {r['row']}: {r['msg']}"}
                                                for r in out["refused"]])
    else:
        out["created"] = [i for r in out["rows"] for i in r["created"]]
        out["changed"] = [i for i in dict.fromkeys(i for r in out["rows"] for i in r["changed"]) if i not in out["created"]]
    if as_json and not quiet:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    elif not quiet:
        for block, at in shared_lines(out["rows"]):
            head = f"row {at[0]}" if len(at) == 1 else f"rows {', '.join(map(str, at))}"
            for ln in block:
                print(f"{head}: {ln}")
        for r in out["refused"]:
            print(f"row {r['row']}{', ' + r['do'] if r['do'] else ''}: {r['msg']}", file=sys.stderr)
        for x in out.get("naming_removed", []):
            print(f"names a record this run removed: {x['id']} ({x['state']}) — {x['title']} — {', '.join(x['names'])}")
        for x in out.get("parts_naming_removed", []):
            print(f"names a record this run removed: {x['path']}:{x['line']} (a document's part) — {', '.join(x['names'])}")
        bad = len({r["row"] for r in out["refused"]})
        print(f"flow batch {a.file}: " + (f"{bad} of {len(rows)} row(s) refused, nothing written" if out["refused"] else
              f"{len(rows)} row(s) written; {len(out['created'])} record(s) created, {len(out['changed'])} changed"
              + (f"; index refreshed: {out['index']}" if out["index"] else "")))
    return (1 if out["refused"] else 0), out


def misshaped(a):
    """What the parser cannot say of `set`, `evidence` and `split`, whose arguments go in alternatives: (the parser, why), or
    None where the command has what it takes."""
    if a.cmd == "set":  # ID FIELD VALUE, or --from FILE: one of the two
        if a.from_file is not None and (a.id or a.field or a.value is not None or a.note is not None or a.to_summary):
            return a.set_parser, "set takes ID FIELD VALUE (with --note, --to-summary) or --from FILE, whose rows carry their own, not both"
        if a.from_file is None and (a.id is None or a.field is None or a.value is None):
            return a.set_parser, "set takes ID FIELD VALUE, or --from FILE for many"
    if a.cmd == "evidence":  # a FINDING's items, --replace or --retire, or one of the forms for many, alone
        many = sum(v is not None for v in (a.from_file, a.replace_from, a.retire_from, a.move, a.move_from))
        if many and (many > 1 or a.finding or a.evidence or a.replace is not None or a.retire is not None or a.reason is not None):
            return a.evidence_parser, ("evidence takes FINDING ITEM…, --replace, --retire, or one of --from, --replace-from, --retire-from, --move and "
                                       "--move-from alone, not together")
        if not many and a.finding is None:
            return a.evidence_parser, ("evidence takes FINDING ITEM…, or for many --from FILE, --replace-from FILE, --retire-from FILE, --move OLD NEW "
                                       "or --move-from FILE")
    if a.cmd == "split" and (a.plan is None) == (a.from_file is None):  # the plan written, or the plan applied: one of the two
        return a.split_parser, "split takes ID --plan FILE, which writes the plan, or ID --from FILE, which applies it, one of the two"
    if a.cmd == "reflow" and a.under is not None and a.as_ is None:
        return a.reflow_parser, "--under HEADING goes with --as DEST DRAFT"
    return None


def dispatch(cfg, argv, today=None, as_json=False, quiet=False):
    a = build_parser().parse_args(argv)
    if a.cmd == "batch":
        today, as_json = today or a.today or dt.date.today().isoformat(), as_json or a.json
        try:
            rows = batch_rows(read_rows(a.file, flag="FILE"))  # read before the lock: a slow pipe holds up no other writer
            if not rows:
                raise Refused(f"{'the standard input' if a.file == '-' else a.file} holds no row: nothing was written")
            _SAID[0] = NOTHING
            with printed_after(), project_lock(cfg, cfg.research, "flow"), writing():
                return run_batch(cfg, a, rows, today, as_json, quiet)
        except Refused as e:
            if not quiet:
                refused("batch", str(e), as_json)
            return 1, {"ok": False, "command": "batch", "problems": [{"code": "REFUSED", "id": None, "path": None, "msg": str(e)}]}
    if wrong := misshaped(a):
        wrong[0].error(wrong[1])
    writes = (a.cmd in TRANSITIONS and not (a.cmd == "split" and a.plan is not None) and not (a.cmd == "draw" and a.dry_run)) or a.cmd == "log" or (a.cmd == "run" and a.run_cmd == "add") or (a.cmd == "index" and not a.print_ and not a.check) or (a.cmd == "reflow" and a.write) \
        or (a.cmd == "doctor" and a.fix) or (a.cmd == "forms" and bool(a.offered))
    _SAID[0] = NOTHING if writes else ""
    with printed_after() if writes else contextlib.nullcontext():
        with project_lock(cfg, cfg.research, "flow") if writes else contextlib.nullcontext():
            with writing() if writes else contextlib.nullcontext():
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
        if ahead and ((a.cmd in TRANSITIONS and not (a.cmd == "split" and a.plan is not None) and not (a.cmd == "draw" and a.dry_run)) or a.cmd == "log" or a.cmd == "run" and a.run_cmd == "add" or a.cmd == "check" or a.cmd == "index" and not (a.print_ or a.check) or a.cmd == "doctor" and a.fix or a.cmd == "reflow" and a.write or a.cmd == "forms" and a.offered):
            raise Refused(ahead)  # `check` too: the mismatch is a problem found, exit 1, never "could not run"
        if ahead:
            out["kit_ahead"] = ahead
            if not quiet and not as_json:
                print(f"flow: warning — {ahead}", file=sys.stderr)
        broken = []
        recs = load_all(cfg, broken) if a.cmd == "check" else {} if a.cmd in ("log", "reflow", "doctor", "role") or a.cmd == "run" and a.run_cmd != "add" else _BATCH[0]["recs"] if _BATCH[0] else load_all(cfg)
        if a.cmd == "set" and a.from_file is not None:
            out.update(written=0, unchanged=0, refused=[], half=[])  # on every path, a refusal of the whole file's too
            _CLEARED.clear()
            res = batch_set(cfg, recs, a.from_file, today)
            commit()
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
                    commit()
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
                removed = sum(r["state"] == "removed" for r in res["changed"])
                emit(f"flow evidence {run}: {res['replaced']} item(s) swapped in {len(res['changed'])} finding(s)"
                     + (f", {removed} of them removed" if removed else "") + refreshed)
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
        elif a.cmd == "split" and a.plan is not None:  # the plan: a read, FILE the one file written
            rows = split_plan(cfg, recs, a.id, today)
            out["plan"] = rows
            lines = [json.dumps(x, ensure_ascii=False) for x in rows]
            if a.plan != "-":
                try:
                    Path(a.plan).write_text("".join(ln + "\n" for ln in lines), encoding="utf-8")
                except OSError as e:
                    raise Refused(f"the plan cannot be written to {a.plan}: {e.strerror or e}")
                out["plan_file"] = a.plan
                lines = [f"{len(rows)} row(s) written to {a.plan}: fill each `to` with the parts it goes to, then `flow split {a.id} --from {a.plan}` applies the plan"]
            for ln in lines:
                emit(ln)
        elif a.cmd == "draw" and a.dry_run:  # the refill's choice and its lines, as a read: no record and no index is written
            if _BATCH[0]:
                raise Refused("--dry-run writes nothing and is no row of a batch: `flow draw --refill --owner O --dry-run` alone")
            cmd_draw(cfg, recs, a, today)
            out.update(dry_run=True, records=[])
            say_refill(cfg, recs, out, emit)
            if not quiet and not as_json:
                print("flow: dry run, nothing was written", file=sys.stderr)
        elif a.cmd in TRANSITIONS:
            if a.cmd == "rank" and not a.set and not a.id:
                raise Refused("rank takes ID N, --set ID..., or ID --clear")
            if getattr(a, "reason", None) is not None and not a.reason.strip():  # what V15 and the closings need, refused here
                raise Refused(f"{a.cmd} takes --reason in words: an empty one says nothing")
            if getattr(a, "reason", None) is not None and a.reason.strip() == REASON_PLACEHOLDER:  # the word the printed forms carry
                raise NotRun(f"{a.cmd} was given --reason \"{REASON_PLACEHOLDER}\", the placeholder the printed command carries: write the reason in words")
            if not _BATCH[0]:
                _JOURNAL.clear()
            _RERANKED.clear()
            _SET_RANKS.clear()
            _RETURNED.clear()
            _RETURNED_BY.clear()
            _UNTAGGED.clear()
            _LIFTED.clear()
            _CLEARED.clear()
            _ORPHANED.clear()
            _RUNS.clear()
            before = {i: json.dumps([r.fm.get(k) for k in NOTICED], sort_keys=True, default=str) for i, r in recs.items()}
            tags_before = {i: [str(t) for t in r["tags"] or []] for i, r in recs.items()} if a.cmd in TAG_WRITERS else {}
            held_before = {t for i, ts in tags_before.items() if recs[i]["state"] != "removed" for t in ts}
            try:
                created, changed = TRANSITIONS[a.cmd](cfg, recs, a, today)
                commit()
            except BaseException:
                rollback()  # a transition happens whole or not at all
                raise
            if not _BATCH[0]:
                _JOURNAL.clear()
            out["created"] = [r.id for r in created]
            out["changed"] = [r.id for r in changed]
            out["records"] = [summary_of(cfg, r, recs, today) for r in created + changed]
            try:
                stated = {}
                for d in batch_documents(cfg) if cfg.doc_globs else []:
                    for p in d["parts"]:
                        stated.setdefault(p["id"], []).append(p)
            except Refused:
                stated = {}  # a document that cannot be read is the check's to say; the notice refuses nothing
            out["notices"] = [] if a.cmd == "split" else notices(recs, before, created, changed, stated)  # every referrer of a split card is a row of its plan
            said = {n["id"]: n for n in out["notices"]}
            recs = reread(cfg, recs) if _BATCH[0] else load_all(cfg)  # the records as the transition wrote them, so a record it minted has its title for the lines below
            if a.cmd == "rank":  # a ranking writes no record, and the cards it placed or cleared are what the command answers
                out["records"] += [summary_of(cfg, recs[i], recs, today) for i in dict.fromkeys(i for _, i, _ in _SET_RANKS)
                                   if i in recs and i not in out["changed"]]
            if not _BATCH[0]:
                make_dirs(cfg.index.parent)
                write_whole(cfg.index, render_index(cfg, recs))  # before the first line is printed: an output closed early leaves no stale index
            for r in created:
                emit(f"created {r.id} — {r['title']}  ({rel(cfg, r.path)})")
            if _RUNS:  # a mint's line of the record of runs
                out["runs"] = list(_RUNS)
                for x in _RUNS:
                    emit(run_said(x))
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
                say_refill(cfg, recs, out, emit)
            elif a.cmd == "split":  # the card changed, then what the split did in one line
                out.update({k: _SPLIT[k] for k in ("parts", "moved", "kept")}, split=_SPLIT["id"])
                emit(f"changed {changed[0].id} ({changed_words(cfg, recs, changed[0], today)}; {rel(cfg, changed[0].path)}){dash_title(recs, changed[0].id)}")
                emit(f"split {_SPLIT['id']} into {len(_SPLIT['parts'])} part(s): {_SPLIT['moved']} link(s) moved, {_SPLIT['kept']} kept on it, "
                     f"{len(changed)} record(s) changed")
            else:
                for r in changed:
                    emit(f"changed {r.id} ({changed_words(cfg, recs, r, today)}; {rel(cfg, r.path)}){dash_title(recs, r.id)}")
                    if r.id in said:  # who refers to it, for the session to decide on: never a refusal
                        emit("  refers to it, may need a follow-up:")
                        for x in said[r.id]["refers"]:  # one to a line, the title ending it
                            emit(f"    {x['id']} ({x['state']}){dash_title(recs, x['id'])}")
                        for x in said[r.id].get("parts", []):  # the parts of the documents naming it
                            emit(f"    {x['path']}:{x['line']} (a document's part)")
            if a.cmd == "rank" and not a.set:  # the card placed or cleared, said as `--set` says one, after the changed line of a question's `checked`
                out["ranked"] = [{"id": i, "rank": n} for w, i, n in _SET_RANKS if w == "ranked"]
                out["unranked"] = [{"id": i, "was": n} for w, i, n in _SET_RANKS if w == "unranked"]
                for w, i, n in _SET_RANKS:
                    emit(f"ranked {i} (rank {n}){dash_title(recs, i)}" if w == "ranked" else f"unranked {i} (was {n}){dash_title(recs, i)}")
            out["returned"] = [{"id": i, "owner": o} for i, o in _RETURNED]
            for i, o in _RETURNED:  # a held card made to wait goes back to its owner's deck in the same command
                emit(f"returned {i} (left {o}'s hand for {o}'s deck; a {_RETURNED_BY[i]} card is not held){dash_title(recs, i)}")
            if _UNTAGGED:  # a park's tag `revival-owner` taken off by an unpark or a restate
                out["untagged"] = [{"id": i, "tag": REVIVAL_OWNER} for i in _UNTAGGED]
                for i in _UNTAGGED:
                    emit(f"untagged {i} ({REVIVAL_OWNER} removed: the tag belongs to the parking){dash_title(recs, i)}")
            out["orphaned"] = [{"id": i, "command": f'flow reopen {i} --reason "REASON"',
                              "remove": f'flow remove {i} --reason "REASON"'} for i in _ORPHANED]
            for i in _ORPHANED:  # a question the removed finding answered stays answered, and `flow check` fails it (V25) until it is reopened or removed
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
            if a.cmd == "note" and changed[0].type in CARDS + ("finding",):
                r = recs[changed[0].id]
                whole = len(show_whole(cfg, recs, r, today)) <= cfg.read_budget  # `flow show` prints every note of it
                out["notes_past"] = 0 if whole else notes_past(show_parts(cfg, recs, r, today), cfg.read_budget)
                # a closed record's statement is its history, which `flow restate` refuses to replace
                if out["notes_past"] and r["state"] == ("standing" if r.type == "finding" else "open"):
                    emit(f"  {out['notes_past']} dated note(s) written since its statement are not in what `flow show {r.id}` prints: "
                         f"where the statement no longer says where it stands, `flow restate {r.id} --body FILE`")
            emit(f"index refreshed: {rel(cfg, cfg.index)}")
            for n in out.get("notes") or []:
                emit(f"note: {n['ref']} references {n['question']} ({n['title']}), which this finding does not: "
                     f"flow ref {created[0].id} +{n['question']} if it bears on it")
            if a.cmd in TAG_WRITERS:  # a tag the command wrote that no record held before: said, never refused
                held_now = Counter(str(x) for r in recs.values() if r["state"] != "removed" for x in r["tags"] or [])  # a tag two parts of a split carry is shared, not new
                out["new_tags"] = list(dict.fromkeys(t for r in created + changed for t in (str(x) for x in r["tags"] or [])
                                                     if t not in tags_before.get(r.id, ()) and t not in held_before and held_now[t] == 1))
                for t in out["new_tags"]:
                    emit(f"tag {t} is new: no other record holds it (`flow tags --counts` lists the tags in use)")
        elif a.cmd == "find":
            hits = cmd_find(cfg, recs, a, today)
            ranked = rank_words(cfg, hits, a.words) if a.words is not None else None  # [(record, match)], the best first
            if ranked is not None:
                ranked = ranked[:FIND_TOP if a.top is None else a.top], ranked
                hits, match = [r for r, _ in ranked[0]], dict((r.id, m) for r, m in ranked[0])
            group, also = {}, {}  # under --by-evidence: each record's (group, the records under it), and its other names
            if a.by_evidence:
                groups, also = by_evidence(cfg, hits)
                group = {r.id: (name, len(under)) for name, under in groups for r in under}
                hits = [r for _, under in groups for r in under]
            sigs = signals_of(cfg, recs, hits) if a.signals else {}

            def row(r):
                m = match[r.id] if ranked is not None else None
                lines = [f"{r.id} | {row_state(cfg, recs, r, today)} | {r['title']}"
                         + (f" — in: {m['words']} of {m['of']} words" if m and m["in"] == "some" else f" — in: {m['in']}" if m else "")
                         + (f" (also: {', '.join(also[r.id])})" if also.get(r.id) else "")]
                if a.summaries and (summary := " ".join(str(r["summary"] or "").split())):
                    lines.append(f"  {summary}")
                if m and m["text"]:
                    lines.append(f"  {rel(cfg, r.path)}:{m['line']}: {m['text']}")
                if a.exception:
                    lines.append(f"  exception: {r['exception']}")
                return lines + (signal_lines(sigs[r.id]) if a.signals else [])

            paging = a.frm is not None or a.budget is not None
            start, total = 1 if a.frm is None else a.frm, len(hits)
            if start > max(total, 1):
                raise Refused(f"--from {start}: past the last of {total} row(s)")
            budget = cfg.read_budget if a.budget is None else a.budget
            page, printed, used, heading = [], [], 0, None  # the records of the page and their lines, each group's heading before its first
            for r in hits[start - 1:]:
                lines = row(r)
                if r.id in group and group[r.id][0] != heading:
                    lines = [f"{group[r.id][0]} — {group[r.id][1]} finding(s)", *lines]
                used += sum(len(x) + 1 for x in lines)
                if paging and page and used > budget:  # one row at least
                    break
                heading = group[r.id][0] if r.id in group else None
                page.append(r)
                printed += lines
            out["records"] = [summary_of(cfg, r, recs, today) for r in page]
            for rec, r in zip(out["records"], page):
                rec.update(sigs.get(r.id, {}))
                m = match[r.id] if ranked is not None else None
                if m:
                    rec["match"] = {k: m[k] for k in ("in", "words", "line")}
                if a.summaries or a.by_evidence or paging:
                    rec.setdefault("summary", None)
                if r.id in group:
                    rec["group"] = group[r.id][0]
            for ln in printed:
                emit(ln)
            if ranked is not None:
                counts = Counter(m["in"] for _, m in ranked[1])
                out["found"] = {"records": len(ranked[1]), **{k: counts[k] for k in ("title", "summary", "body", "some")}, "left_out": len(ranked[1]) - total}
                emit(f"{len(ranked[1])} record(s) hold the words: {counts['title']} in the title, {counts['summary']} in the summary, "
                     f"{counts['body']} in the body, {counts['some']} hold some" + (f"; the first {total} shown: --top {len(ranked[1])}" if out["found"]["left_out"] else ""))
            if paging:
                end = start + len(page) - 1
                out["from"], out["next"], out["total"] = start, end + 1 if end < total else None, total
                if total:
                    emit(f"rows {start} to {end} of {total}" + (f"; the next page: --from {end + 1}" if end < total else ""))
            if ranked is None and not (paging and total):
                emit(f"{total} record(s)")
        elif a.cmd == "table":
            if a.top < 1:
                raise Refused(f"--top {a.top}: the number of cards a deck shows, 1 or more")
            out["zones"] = table_zones(cfg, recs, today, a.top)
            for ln in table_text(out["zones"]):
                emit(ln)
        elif a.cmd == "show":
            if a.all and a.budget is not None:
                raise Refused("--all prints the whole file: it takes no --budget")
            if a.budget is not None and a.budget < 1:
                raise Refused(f"--budget {a.budget}: the characters printed, 1 or more")
            shown = [get(recs, i) for i in dict.fromkeys(a.ids)]  # every id read before the first is printed
            whole = lambda r: {"body": r.body, "links": {f: refs(recs, ids) for f, ids in links(r, recs).items()},
                               "backlinks": {f: refs(recs, ids) for f, ids in backlinks(recs, r.id).items()},
                               "stated_in": [{k: p[k] for k in ("path", "line", "text")} for p in stated_in(cfg, r)]}
            out["records"] = [summary_of(cfg, r, recs, today) for r in shown]
            if len(shown) == 1:
                out.update(whole(shown[0]))
            else:  # several: each record carries its own
                out["records"] = [dict(x, **whole(r)) for x, r in zip(out["records"], shown)]
            for n, r in enumerate(shown):
                if n:
                    emit(SHOW_RULE)
                emit(show_text(cfg, recs, r, today, None if a.all else cfg.read_budget if a.budget is None else a.budget))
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
                        emit(f"log entry added at the top of {rel(cfg, cfg.log)}: the classes written and the records, so the freeze check reads them as named; "
                             "the session's entry of today is this one, extended with its `**Decided alone.**` paragraph and the model line")
                    except Refused as e:  # the records are written: the session names them in its own entry
                        emit(f"no log entry added ({e}): name the records in the session's own entry")
                commit()  # the records, the index, flow.toml and the log are one write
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
            out["unknown"] = doctor_unknown(cfg)  # never a failure either
            for n in out["unknown"]:
                emit("note: " + n["text"])
            out["card_notes"] = doctor_card_notes(cfg)  # never a failure either: counts, `--all` listing the records
            for n in out["card_notes"]:
                if n["count"]:
                    emit(f"note: {n['text']}" + ("" if a.all else "; `--all` lists them"))
                    for x in n["records"] if a.all else []:
                        emit(f"  {x['id']} — {x['title']}" + (f" ({x['length']} characters)" if "length" in x else ""))
            emit(f"flow doctor: {len(hand)} thing(s) for the hand" + (f" and {len(mech)} mechanical edit(s)" if mech and not a.fix else "")
                 + (f"; {len(out['notes'])} optional key(s) the current init writes, noted" if out["notes"] else "")
                 + (f"; {len(out['unknown'])} name(s) in flow.toml the flow does not read, noted" if out["unknown"] else "")
                 + ("; settle each by hand from its line, then `flow index` and `flow check`" if hand else
                    "; then `flow check`" if a.fix else ""))
            if hand or (mech and not a.fix):
                out["ok"] = False
        elif a.cmd == "state":
            lines, more = state_lines(cfg, a.frm, cfg.read_budget if a.budget is None else a.budget, recs, today)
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
                commit()
            except BaseException:
                rollback()  # the log and its archive files are written whole or not at all
                raise
            _JOURNAL.clear()
            out["written"] = [rel(cfg, p) for p in written]
            emit(said)
        elif a.cmd == "reflow" and a.write:
            written, same, problems, left = reflow_write(cfg, a.write)
            commit()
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
            if a.counts:  # one line a tag, the most held first, and what the vocabulary comes to
                held = sorted(tags.items(), key=lambda x: (-len(x[1]), x[0]))
                out["held_by_one"] = sum(len(ids) == 1 for _, ids in held)
                out["lines"] = [f"{t} ({len(ids)})" for t, ids in held] + [f"{len(held)} tag(s), {out['held_by_one']} held by one record; {len(untagged)} record(s) untagged"]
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
                    emit(f"re-ranked only: {', '.join(moved)}" if len(moved) <= SHOW_REFERRERS
                         else f"re-ranked only: {len(moved)} card(s), the ids under --json")
        elif a.cmd == "about":
            if a.budget is None:
                a.budget = cfg.read_budget
            lines, keys = cmd_about(cfg, recs, a, today)
            out.update(keys)
            if not quiet and not as_json:
                print("\n".join(lines))  # the blank lines between the sections are printed, which `emit` leaves out
        elif a.cmd == "balance":
            sections, keys = cmd_balance(cfg, recs, a, today)
            out.update(keys)
            out["text"] = "\n".join(balance_text(sections, markdown=True)) + "\n"  # the dashboard's page: each line a list item
            if not quiet and not as_json:
                print("\n".join(balance_text(sections)))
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
            lines = []
            if a.offered:
                added, present, new = offered_add(cfg, a.offered)
                hold_file(cfg.root / "flow.toml")
                with open(cfg.root / "flow.toml", "w", encoding="utf-8", newline="") as fh:
                    fh.write(new)
                commit()
                for r in rows:
                    r["offered"] = r["offered"] or r["form"] in added
                out["offered_added"] = added
                lines.append(f"flow.toml: [evidence] offered now holds {', '.join(added)}"
                             + (f"; {', '.join(present)} {'was' if len(present) == 1 else 'were'} there already" if present else ""))
            out["forms"] = rows
            lines += form_lines(rows)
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
                make_dirs(cfg.index.parent)
                write_whole(cfg.index, text)
                commit()
                emit(f"wrote {rel(cfg, cfg.index)}")
        elif a.cmd == "role":
            lines, keys = cmd_role(cfg, a)
            out.update(keys)
            for ln in lines:
                emit(ln)
        elif a.cmd == "run":
            lines, keys = cmd_run(cfg, recs, a, today)
            out.update(keys)
            for ln in lines:
                emit(ln)
        elif a.cmd == "check":
            unread = [f"{m.group(1)}-{m.group(2)}" for b in broken if (m := cfg.id_re.match(Path(b["path"]).name))]
            problems, warnings, cov = validate(cfg, recs, today, unread)
            problems = broken + problems
            out["problems"], out["warnings"], out["coverage"] = problems, warnings, cov
            for p in problems:
                emit(f"{p['path'] or p['id'] or '-'}: {p['code']} {p['msg']}")
            for w in warnings:
                emit(f"warning: {w}")
            counted = f", {cov['exceptions']} exception{'' if cov['exceptions'] == 1 else 's'}" if cov["exceptions"] else ""  # none counted, none said
            if cov.get("stated_bare"):  # none counted, none said
                counted += f", {cov['stated_bare']} stated item{'' if cov['stated_bare'] == 1 else 's'} with no reference"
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
    "capture": "an idea is minted by `idea TITLE --summary S --body FILE`",
    "frame": "a question is minted by `question TITLE --summary S --body FILE`, `--ref ID` for an idea, a finding or a question it comes from; `consume IDEA` closes an idea once it is fully processed",
    "refine": "a question's tasks are minted by `task TITLE --summary S --body FILE --ref Q`, a sub-question by `question TITLE --summary S --body FILE --ref Q`",
    "kill": "`remove ID --reason R` for an open idea, a question or a task never started; `abort T --reason R` for a started task",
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
                say_interrupted("flow")
                return 130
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
        roles = None
        if rest[:2] == ["run", "add"]:  # its help lists the project's own roles, where its bindings read
            with contextlib.suppress(Refused, OSError):
                roles = tuple(Config(Path(known.root).resolve() if known.root else find_root(os.getcwd())).roles.items())  # the parser is cached
        build_parser(roles).parse_args(rest)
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
            print(init_instructions(root))
        return 0
    if rest[0] == "check" and build_parser().parse_args(rest).staged:
        try:
            root = Path(known.root).resolve() if known.root else find_root(os.getcwd())
        except Refused as e:
            refused(rest[0], str(e), known.json)
            return 2
        Config.linked = True
        try:
            return check_staged(root, argv, known.json, "flow.toml")
        finally:
            Config.linked = False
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
