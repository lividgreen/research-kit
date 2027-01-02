# The library

The library is the registry of everything a project refers to: one card per work — a paper, a book, a preprint, a dataset, a piece of software, a report of the project's own — recording how far it was actually read, what may be claimed from it and at which page, and what the project noted about it.
It is a component of its own, with its own directory, tool, check and lifecycle: a card names no record of any other system, and whoever cites a work writes the cite prefix and the card's key (`lib:jen1990`) and asks the library whether the key exists and how the work was read.
The tool is `scripts/library.py` of the [`library`](../../plugins/research/skills/library/SKILL.md) skill (`/research:library` in Claude Code), one Python 3.11 file with no dependencies: the CLI, the check and the index generator, the selftest in a file beside it; this page is the tool — its commands, the files it keeps, its bindings, its check and its words — and [Library cards](library-cards.md) is the specification of a card.

## What it does

A work is registered when it is first read or first cited, and its card records the reading: a grade that is a claim about the reader, never about the work, so a resolver's answer, a search engine's snippet or a subagent's report moves no grade.
The reference list of each document the project binds is tied to the cards, so citing a work that has no card, or one graded unread without naming the work it is known through, fails the check; `library citecheck` ties the document's text to its own reference entries, closing the chain from a sentence to a card.
An extract records what a work states at a named place, with the rule on what may be claimed of it, and is held to the kept copy's text where one is kept.
A survey of a subject is a search with a record of its own: the list of works and the criteria written before the first search, each search noted with its source, its query and its date, a near miss set aside with its reason, a list of what was not obtained, and a subagent's report read as a candidate and never as a read.
Online lookups — arXiv, Crossref, OpenAlex and others — fill in a card's fields, find open copies and watch for new citing works; they run on demand and never from the check.

## The commands

| Offline | Command |
| --- | --- |
| a new card | `library register "Title" --kind article --author "…" --year 1990 --doi …` |
| how far it was read | `library read KEY --grade parts --what "sections 1 to 3"` |
| a dated note, an addressed extract | `library note KEY --note "…"`, `library extract KEY ID --at "Theorem 4" --quote "…"` |
| a field, the kind or an identifier corrected by hand, a link, a work set aside | `library type KEY --title "…"` (also `--kind` and the identifiers, `--doi` among them; a corrected identifier clears `verified`), `library relate KEY KEY`, `library exclude KEY --reason "…"` |
| a copy obtained by hand, its pages, its text searched | `library keep KEY FILE`, `library page KEY`, `library find --text WORDS` |
| search, links, citing sites | `library find WORDS`, `library show REF`, `library related KEY`, `library cited KEY`, `library claims`, `library entries` |
| a document's citations against its own references | `library citecheck DOC` |
| many writes in one run, all or none | `library batch rows.jsonl`, `library batch -` |
| the check and the index | `library check`, `library index`; `library keys` is what a consumer's check reads |

| Online | Command |
| --- | --- |
| a card from a reference entry, an identifier or a URL | `library resolve "ENTRY" --register`, `library resolve --url URL --register` |
| a copy, a re-check, a lost copy back | `library fetch KEY`, `library verify KEY`, `library restore` |
| works citing a card, a saved query | `library watch --add NAME --citing KEY`, `library watch`, `library candidates` |

A card is named by its key or by any of its identifiers wherever a command takes `REF`, and an ISBN that several cards carry names none: the command is refused with their keys.
Every command takes `--json`; `library init` is the write behind the setup, and `library init --print-instructions` prints the paragraphs for the instructions file for the bindings as they stand, writing nothing and refusing nothing; `library --help` lists every command and `library <command> --help` its flags, and neither needs a bindings file.
A card's `--json` carries beside its fields `lines`, the list of `{"label", "text"}` pairs a card says beside its title, only the ones that hold something, in finished words: `by` (the authors, by surname, and the year, `Jen & Lovelace, 1990`, `Jen et al., 1990` for more than two) and `read` (what was read of the work, the words `library read --what` wrote); `library find`, `library show` and the other commands that answer cards carry it, and the [dashboard](dashboard.md) prints it at the foot of the card's face without reading a file.

![A work's page on the dashboard: its card at the left, with its authors and what was read of it, and the panel with the notes, the extracts with their pages and the fields](../assets/screenshots/dashboard-library-card.webp)
The [skill](../../plugins/research/skills/library/SKILL.md) names every flag, and the kit's tests hold it to the script.

`library page KEY 3 7-9` prints the text of each unit named, a number or a range, each once and in the order asked, and `library show KEY KEY` each card whole.
Under `--json` several units are `pages`, each `{"key", "unit", "label", "text"}`, and several cards carry each its own `body`, `cited` and `sites` in `records`; one unit and one card answer with those keys on the answer itself.

## Many writes in one run

`library batch FILE` runs many of the writes in one process, all or none: FILE, or `-` for the standard input, holds one JSON object a line, `{"do": COMMAND, …}`, its other keys the command's arguments.

```json
{"do": "register", "as": "w", "title": "A work", "kind": "article", "author": ["Jen, E."], "year": 1990, "read": "full"}
{"do": "keep", "ref": "@w", "file": "work.txt", "from": "https://example.org/work.txt"}
{"do": "extract", "ref": "@w", "id": "bound", "at": "p. 2", "quote": "the bound is sharp"}
```

`do` names one of the offline writes, `register`, `read`, `note`, `extract`, `type`, `relate`, `exclude` or `keep`.
`library resolve` and `library fetch` are no rows: they go online, where one address that does not answer would throw away the rows that did.
A row is read by its command's own parser and run by its own code, so it is refused for what the command alone is refused for, a key the command has no argument for, a key given twice and a list where an argument takes one value besides.
A key is the argument's name in `library COMMAND --help`, a flag's without its dashes; a list gives a repeatable argument several times, `true` a flag that takes no value, and `notes` holds the text itself and no file's path.
`"as": "NAME"` names the card a `register` makes, `NAME` of lowercase letters, digits, hyphens and underscores, and `"@NAME"` stands for its key in a later row, under `ref`, `via`, `a` and `b`; other text that begins with `@` stays as written.
The rows run in their order, each reading what the ones above wrote.
One refused row refuses the run: every row is tried, each refused one is printed with its line's number and its reason, one that needs the card a refused row was to make is said as not tried, and nothing is written.
That covers the copies: a copy's directory the run made is removed, one it replaced is put back, and a file `move` names is deleted only when every row is written.
A quotation that does not stand in its copy refuses no row: `library check` says it, as after a single `library extract`.
The index is rebuilt once, after the last row, and the run holds the lock the single writes hold.
A run that is stopped is undone as [any command that writes](#a-command-that-is-stopped) is.
`--json` carries `rows` (each `{"row", "do", "created", "changed", "lines"}`), `refused` (each `{"row", "do", "msg"}`), `created`, `changed` (the cards that stood before and were changed) and `index`, and the exit is 1 where anything was refused.

## A command that is stopped

A command that writes, stopped by Ctrl-C or by SIGTERM, which an agent's tool sends at a time limit, leaves each file it wrote, made or removed as it was: its bytes, its mode, and no directory it made.
That holds for the cards, the index, the watches, the candidates and the copies with their text, and `keep --move` deletes the file it names only once the whole write stands.
It prints one line, `library: interrupted, nothing was written`, and exits 130.
`library restore` keeps each copy it had restored, undoes the one it was at, and says how many it keeps: `library: interrupted, nothing was written past the 2 copies already restored`.
Once the whole write stands, no signal is taken until its index is written.
One sent after that, while the command prints, ends it with `library: interrupted`, the write standing.
A command that writes nothing prints `library: interrupted`; `library check --staged` stopped by SIGTERM only removes its checkout and ends.
`library init` is not undone, and a process killed outright (SIGKILL) may leave part of a write.

## The files it keeps

- The cards, `cards/<key>.md` under the library's directory, one per work; [Library cards](library-cards.md) specifies them.
- The index, `INDEX.md` beside them, written by `library index` and never by hand, one line per card.
  It is generated, not prose, and a card's line may run past a hundred characters: a project's line-length checks leave it out, as the flow's index is left out of the reflow.
- The store, ignored by version control, holding the copies that can be fetched again with the address each came from and the derived full-text index and the kept text, which follows the project's bound text command (below); and the kept directory, tracked, holding the copies nothing can fetch again, which `library keep` writes only with `--redistributable`, since a copy there is redistributed with the repository.
  Where no kept directory is bound, a copy obtained by hand goes to the store; `library check` counts such copies on its first line, and `--json` holds their keys, `coverage.copies_by_hand`.
  A web page is kept as its text: it is converted whole to Markdown or to plain text, and that file is kept with `library keep KEY FILE --version "converted from the page, DATE"`, with `--redistributable` where a kept directory is bound, the card's `url` holding the address.
  It is kept with no `--from`, the address answering the page and not these bytes, unless a kept directory is bound and the page may not be redistributed: `--from URL` then keeps the file in the store, and a lost store loses it.
  A converted table is read against the page before it is quoted, and lines retyped or picked out of a page are no copy: they are quoted with `--unanchored "why"`.
- The watches file and the candidates file, written by `library watch` and `library candidates`: what each watch has already seen, and the works surfaced that nobody has registered.
- The documents the project binds are read and never written: each entry of their `## References` section, or of a LaTeX document each `.bib` entry it cites, is tied to exactly one card at every check.
  A `\cite` of a key that no `.bib` file the documents name holds fails too; what else is and is not read of LaTeX is [the flow page's table](flow.md#a-document-in-latex).

Where a key is cited is computed from the files `[cite] scan` names and never stored.

## `library.toml`

`library init --kept --scan records --scan WORKLOG.md` writes the bindings file at the project root, with the bindings filled in and the optional ones commented; it is the schema, with every binding explained where it stands, and the kit's tests hold this page to what `init` writes.
`[entries] documents` takes files and globs of files: a directory, or a glob that matches one, is refused with the glob to write, by `library init --documents` too, while `[cite] scan` takes directories.
A project whose documents cite by key alone binds no `[entries] documents`; a project with no reports binds no internal directories; both halves of the check then say they looked at nothing there.

```toml
# library.toml — the reference library's bindings for THIS project.  Every path is relative
# to this file's directory.  The `library` skill reads it.

[paths]
library = "library"                 # cards/<key>.md, one per work; INDEX.md, generated by `library index`
store = "library/.store"            # IGNORED by version control: fetched copies and the derived full-text index
kept = "library/kept"             # TRACKED: copies nothing can fetch again
# reflow_module = "scripts/reflow.py"   # exports reflow_text(text): one sentence per line; built-in otherwise

# [reflow]
# abbreviations = ["Phys", "Rev"]   # words the built-in reflow never splits after, as spelled, without the last full stop: a journal's names, the project's own; unused where reflow_module is bound

[card]
kinds = ["article", "book", "chapter", "preprint", "thesis", "report", "document", "web", "repository", "dataset"]

[cite]
# A work is cited by this prefix and its card's key, `lib:jen1990`.  `library cited` and
# `library related` compute the citing sites from these files and directories (*.md and *.tex
# under a directory) and store nothing.
prefix = "lib:"
scan = ["records", "WORKLOG.md"]

[entries]
# The documents whose `## References` entries are tied to cards; each entry must agree with exactly
# one card.  Empty where the documents cite by key.  A LaTeX document (`.tex`) has for entries the
# `.bib` entries it cites.
documents = []
heading = "References"

[internal]
# A card naming a tracked file of the project (`file`) is an internal document — a report, a survey,
# anything made here or handed in.  Every file under these directories has its card; no bound
# document's reference entry may be tied to one.
kinds = ["report", "document"]
directories = []

[claims]
# The shapes of a sentence that credits a document against a named work, as regular expressions;
# the defaults are generic — a project with a prover adds its own words (`first formalization`,
# `machine-checked`, `in any prover`).
# shapes = []

[copy]
# Prints a PDF's text with a form feed between pages; `{file}` stands for the kept copy.
text_command = ["pdftotext", "{file}", "-"]

[find]
limit = 10
```

## The check

Every check exits 0 when clean, 1 when it found problems, each printed with its place, and 2 when it could not run: no bindings file at the root, or one that does not parse.
The 2 is its own code so that a hook or a CI job never reads "did not run" as "clean".
`library citecheck` given a file that is not there, or with no document given and none bound, exits 2 as well, and so does `library check --staged` outside a git repository.
`library check` ends with six coverage lines — the cards by grade and the copies by state, the cards a resolver wrote and the verify stamps, the internal documents, the extracts and how many a kept copy bears out, the watches, the reference entries read — so a green says what it did not look at, and that it asked no resolver; a line of its own precedes them where a read derived a copy's kept text again, `kept text: derived again for N copies`, and `--json` carries the count as `coverage.text_rederived`; `library.py --selftest` plants one defect per code and fails when a code it can report is planted nowhere, and the kit's tests hold the table below to the script.

### `library check`

The kept text of a PDF follows the command `[copy] text_command` binds: the store records, with the text, the copy's form and the command that made it, and a read of a PDF's text derives it again where the record is absent or names another command; a copy of another form, a TeX source for one, is derived again where the record is absent alone, a command not being what made its text.
A store written before the record is derived once at its first read, and the check, which reads every kept copy, does it at its first run; an extract that anchored only in the old command's text fails that run.
A read rewrites no card.

`library check --staged` is the same check on what a commit will hold, the git index: a temporary checkout of it (`git checkout-index -a`, from the repository's top level) with the project's counterpart as the root, the output printed with the paths shown as the project's own, the exit code the check's, the directory removed however it ends.
A tracked path is read from the index only, and a path git ignores, a kept copy among them, is read from the working tree, since the index holds none.
A path marked with `git add -N` is in the index and in no commit, so `--staged` leaves it out, whether or not the working tree still holds it, and after the check's output names on the standard error the marked paths under the project's root, three at most and the others counted; the exit code is the check's, and the path is checked once it is added.
The hooks' entry is `library check --staged`, because the runner sets aside the unstaged changes to tracked files and leaves the untracked ones; without the flag the check reads the working tree as before.

| Code | What it says |
| --- | --- |
| L0 | a card's front matter cannot be read: it is outside the subset the tool writes |
| L1 | the file's name is not lowercase letters, digits and hyphens, or the key is not the file's name |
| L2 | a field is missing, unknown or of the wrong shape, a kind the project does not list, a title missing, a year that is not a number, `metadata` or `verified` incomplete |
| L3 | two cards carry the same identifier; an ISBN makes no two of them one work where either is a `chapter` or their DOIs differ |
| L4 | a read grade is not one of the four, a read without its date or, for a work read in parts, without which parts; an ungraded card that is not seeded |
| L5 | `via`, `related` or a body citation names a card that does not exist, a related card that does not name this one back, or an extract the cited card does not carry |
| L6 | a copy without a path and a hash, outside the store or the kept directory, or not matching its recorded hash |
| L7 | a state not among the legal ones, an excluded card without its reason and date, a registered card with an exclusion |
| L8 | a date that is not an ISO date or is in the future, or a card without its created date |
| L9 | a body is not one sentence per line |
| L10 | a body that is not `## Notes` then `## Extracts` with nothing before them |
| L11 | the index is missing or stale — run `library index` |
| L12 | a reference entry of a bound document that no card agrees with, that two cards agree with, or that names an internal document |
| L13 | a work a bound document cites is graded unread and names no `via` |
| L14 | the watch file or the candidates file cannot be read |
| L15 | an extract the kept copy does not bear out: its quotation holds no word to compare or is not in the kept text, or its locator names a section, page or statement that is not |
| L16 | an extract is malformed — its id, locator, words, caveat, rule or date — or its `checked` date is not a date or is in the future, or an unread card with no `via` carries an extract |
| L17 | a card naming a project file whose file is not in the tree or whose kind is not internal, an internal document recording another copy, or a card of an internal kind naming no file |

### `library citecheck`

`library citecheck [DOC…]` reads each document's text against its own `## References` section, the bound documents where none is given, and prints, as file and line:

- an author-year citation that no entry answers: none whose first author is the cited name, with the cited date, a letter suffix included;
- an entry the text never cites;
- a line under the heading written like an entry and not read as one, which no citation can reach.

A `II`, `III`, `IV`, `Jr` or `Sr` after an entry's first surname (`Culik II, K.`) may be left off (`Culik (1988)`).
The entries say where in a list of names the citation starts, so an opening word is no author (`In Coq, Gäher and Kunze (2021)`).
An entry that leaves authors out (`et al.`, `and others`, an ellipsis) answers such a list by its first author alone, and where the citation starts after an opening word a note says that the later names are not checked.
`and others` is read as `et al.` where a name before it is some entry's first author, and otherwise it fails nothing and a note says so.
A possessive right after the surname is no part of it (`Smith's (1990)` cites Smith), an en dash between surnames joins two authors, the first of them the one an entry answers (`Jones–Brown (2004)`), as is an entry that lists the whole of it as one surname, where a hyphen stays inside one name, and a particle is read with a capital as well (`El Yacoubi`, `Van den Broeck`).
A possessive with one to three lower-case words before the year (`Kneser's theorem (1953)`) is read only where an entry answers both the name and the year, and never fails a line of its own, since the year may be another's (`Smith's lemma (1990)`).

Under `--json` each is a problem of code `CITE` and the notes are under `notes`; the last line counts the documents, the citations and the entries read.
It ties no entry to a card, which is `library check`'s L12, and it does not read a LaTeX document, whose citations `library check` holds to the `.bib`.
A project whose documents pass it may add the optional hook `library-citecheck` to its [hooks](../install.md#3-the-hooks), which the setup does not propose.
The hook reads the bound documents from the working tree, which under a hook runner holds what is staged and the untracked files.

## What goes online

`resolve`, `verify`, `fetch`, `restore` and `watch` call arXiv, doi.org, Crossref, OpenAlex, the OpenCitations index, GitHub's API and, when asked, zbMATH, Semantic Scholar and Unpaywall; they read three optional environment variables and never a file.
[What goes online, and what runs](../network.md) lists the hosts, the variables and the limits; nothing else in the kit leaves the machine.

## The hook that asks for the skill

The skill's text is where the commands' flags and the card's forms are in one place, and a session that never loads it learns them by being refused.
Claude Code has no way for a skill to name a skill it needs, so the `research` plugin ships a hook, `hooks/hooks.json` over `hooks/skill_hook.py`, one Python file on the standard library, that asks for it; the same hook asks for the `flow` skill, and the library's markers and refusals are kept apart from the flow's:

- A Skill call that loads `research:library` (or `library`), and a typed `/research:library`, write a marker file under the plugin's data directory, `${CLAUDE_PLUGIN_DATA}`, named from the library, the session's id and, in a subagent, the agent's id as well.
- A Bash call that runs the library script (`python3 PATH/library.py …`, with an environment assignment, `uv run`, `timeout` or an interpreter's option before it, the script run by its own name, a `bash -c` over one, or the `library` console script) in a project whose `library.toml` stands at or above the working directory, and that finds no library marker, is denied once, with the reason "nothing of this command ran, the other commands chained with the library command among them: load the `library` skill (research:library), then run it again", and the refusal is recorded.
- The session's, or the subagent's, next library command passes, loaded or not, so one refusal at most and a command taken for a library command by mistake locks nobody out.
A library command that only asks for help, `-h` or `--help` among its arguments, is not refused, so `python3 PATH/library.py register --help` runs before the skill is loaded.
Nor are two reads an upgrade runs, `library check` and `library init --print-instructions`, each passing with no marker and spending no refusal; every other command, the other reads included, asks for the skill.
A line that runs both a flow command and a library command is refused for the first of them, in the line's order, whose skill is not loaded and which has not been refused yet, once; the other is asked for at its next command.
The hook reads the command's text, so a script named through a shell variable is not seen; nothing is built for that case.
A command that only names the script, in quotes (a commit message of several lines among them), in a comment or in a here-document, is not a library command.
Anything the hook cannot read, a missing data directory included, passes it with no output, and a pass prints nothing; markers older than a few days are removed when a new one is written.

It is Claude Code's alone: another agent that installs the plugin runs no hook, and loses nothing but the reminder.

## Words

- **card** — one file per referred work: its fields, how it was read, our notes, its extracts, its copy.
- **key** — a card's pinned name, the first author's surname and the year by default and an internal document's file stem, `--key` for another; a record cites a work as `lib:<key>`.
- **register (a work)** — `library register`: a new card for a work; distinct from registering a result, below.
- **read grade** — `unread`, `skimmed`, `parts`, `full`: a claim about the reader, not the work; a resolver's answer is never a read.
- **via** — the card a work is known through when it was not read itself.
- **extract** — what a work says at a place: a locator, the words quoted or restated, the author's caveat, the rule on what may be claimed; cited as `lib:<key>#<id>`.
- **copy, kept copy, the store** — a work's file: in the ignored store with the address it can be fetched from again, or in the tracked kept directory when nothing can, where it is redistributed with the repository, so `keep` writes there only with `--redistributable`.
- **resolver** — an online interface the library asks for a work's fields: arXiv, DOI, Crossref, OpenAlex and the others `docs/network.md` lists; never asked by a check.
- **watch** — a standing look for new works citing or related to a card, run by hand, keeping what it has seen and no clock.
- **candidate** — a work a watch surfaced and nobody has registered, kept in the candidates file until it is registered or set aside.
- **seeded** — a card loaded from an older list of works rather than registered for a citation, marked so.
- **internal document** — a document of the project itself with a card of an internal kind naming its tracked file; cited by key, never from a document's reference entries.
- **reference entry** — a line of a document's `## References` section, or a `.bib` entry a LaTeX document cites, tied to exactly one card by title, first author and year.
- **author-year citation** — `Jen (1990)` or `(Jen, 1990)` in a document's text, answered by the entry of its references with that first author and date; `library citecheck` holds the two to each other.
