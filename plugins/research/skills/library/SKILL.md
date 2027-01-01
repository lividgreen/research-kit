---
name: library
description: The reference library — one card per referred work (a paper, a book, a preprint, a software library or tool, a dataset, a report handed in, a page) holding its fields, how it was read, our notes and what it says at a place, written and searched through the `library` CLI. Use when registering a work, recording how it was read, looking for a work or for what one states, finding related works or where one is cited, and before any sentence cites a work. For any project that refers to things, scientific or not. The project's own instructions bind the directory and the gates through `library.toml`; this skill names none of them.
license: Apache-2.0
compatibility: Python 3.11 or later, standard library only. Optional - pdftotext (poppler) or another text command for kept PDFs, SQLite with FTS5 for stemmed search (whole words otherwise), network access for resolve, verify, fetch, restore and watch (never needed by the check).
metadata:
  version: "0.19.3"
  script: scripts/library.py
---

# The reference library

The library is the registry of everything a project refers to: one card per work, and nothing else is a store.
It is a component of its own, with its own directory, tool, check and lifecycle.
A card is read alone: nothing on it names a record of any other system, and the library knows no other system's kinds.
The connection runs one way: whoever cites a work writes the cite prefix and the card's key, and asks the library whether the key exists and how the work was read.
`scripts/library.py` beside this file is the CLI, the check and the index generator, the selftest in `library_selftest.py` beside it; it uses the standard library alone; `library …` below is that script run by its path from the project root (`python3 ${CLAUDE_PLUGIN_ROOT}/skills/library/scripts/library.py …` under Claude Code), never a `library` found on PATH, which may be another version.
`library.toml` at the project root binds the paths, the kinds of work, the cite prefix and the files citing sites are computed from; `library init` writes one with the bindings filled in and the optional ones commented, and the directories beside it.
`library --help` lists every command and needs no bindings file.

## The card

A card is `cards/<key>.md` under the library's directory: front matter, then a body of two sections.
The `key` is pinned: the first author's surname and the year, a letter added on a clash, never regenerated, and it is the file's name.
An internal document's key is its file's stem instead (`reports/review-1.md` is `review-1`), since a project's reports share their author and carry no year of publication; `--key` pins another.
The work's fields are `kind`, `title`, `authors` as `Surname, I.`, `year`, `venue`, and whichever of `doi`, `arxiv`, `openalex`, `zbmath`, `isbn` and `url` exist; a preprint and its published version are one card carrying both identifiers.
`metadata` says where those fields came from and when — typed by a hand, or written by a named resolver — and which fields a hand typed over the resolver's.
`verified` is the date the fields were last checked against a resolver and which one answered, and is empty until one has been asked.
`read` says how the work was read, and it is a claim about us, never about the work: its `grade` is `unread`, `skimmed`, `parts` (with `what` naming them) or `full`, and a read carries the date it was made.
A reading done now is dated today; one from before the library whose date was never recorded is a seeded card (`register --seed`) read `--undated`, and a date is never guessed.
The grade `ungraded` marks a seeded card nobody has assessed, and no other card may carry it.
`via` names the card a work is known through when it was not opened itself, so a statement taken second-hand says so on the card.
`copy` is a kept file with its hash, the date it was obtained, its version, the address it was fetched from, its page count and whether it has text; a copy with an address lives in the store, which version control ignores, since it can be fetched again; a copy obtained by hand has no address and lives in the kept directory, which is tracked, since nothing can fetch it again; a recorded copy that is not on disk is counted by the check and never fails it, and one that is on disk must match its hash.
`related` links two cards symmetrically and not transitively.
`file`, on an internal document alone, names the tracked file of the project the card stands for.
`state` is `registered`, or `excluded` with a dated reason: a work looked at and set aside stays findable, so it is not looked at twice.
The body is `## Notes`, ours and in our words — what the work is, what we use it for, what we concluded about it — and `## Extracts`, what the work states at a named place, each extract addressed by an id.
Where a key is cited is computed from the files the project binds and never stored.

## Commands

| Command | What it does |
| --- | --- |
| `library register "Title" --kind article --author "Jen, E." --year 1990 --doi …` | a new card; the identifiers `--doi`, `--arxiv`, `--isbn`, `--openalex`, `--zbmath`, `--url`; `--key` pins a key, `--venue`, `--tag`, `--note` and `--notes FILE` fill the notes, `--read GRADE --read-on DATE --read-what "…"` and `--via KEY` record a reading at once, `--file PATH` makes an internal document's card, `--seed` marks a card loaded from an older list |
| `library read KEY --grade parts --what "sections 1 to 3"` | how the work was read, with its date (`--on DATE`; `--undated` only on a seeded card, `register --seed`, for a reading from before the library whose date was never recorded); `--via KEY`, `--note "…"` |
| `library note KEY --note "…" --tag T` | a dated note under Notes, tags added; `--notes FILE` reads the text from a file |
| `library extract KEY ID --at "Theorem 4" --quote "…"` | an addressed extract under Extracts; `--says` a restatement in our words, `--caveat` the author's own, `--rule` what may be claimed, `--on DATE`, `--edition "…"`, `--unanchored "why"`, `--replace` |
| `library type KEY --title "…"` | a field of the work corrected by the hand over what a resolver wrote, and marked in `metadata.typed`; also `--author`, `--year`, `--venue`, `--kind` (checked as at a registration) and the identifiers, `--doi`, `--arxiv`, `--openalex`, `--zbmath`, `--isbn`, `--url`, each refused where another card of the same work holds it, as a `--kind` that makes two cards of one ISBN one work is; a corrected identifier clears `verified`, and `library verify KEY` stamps it again |
| `library relate KEY KEY` | a symmetric link; `--drop` removes it |
| `library exclude KEY --reason "…"` | sets a card aside with its reason; `--undo` |
| `library resolve "ENTRY" --register` | online: candidates for a reference entry, each checked against it; the card is written from the one that passes; an identifier given with `--doi`, `--arxiv` or `--openalex` is resolved where it lives, `--title` overrides the entry's, `--at NAME` asks that one interface alone and returns its answer, `crossref`, `openalex`, `zbmath` or `semantic-scholar`, `--pick N` takes the Nth candidate, `--override` writes over a failing match, and `--key`, `--kind`, `--author`, `--year`, `--venue`, `--tag`, `--note`, `--seed` fill the card as `register` does |
| `library resolve --url URL --register` | online: a repository through its forge's API (its name, owner, description, licence and last push), any other page through its citation metadata; for the tools and pages a project cards |
| `library verify KEY…` | online: re-resolves a card at its own identifiers, compares, and stamps `verified`; `--take FIELD` writes the resolver's value for one field |
| `library fetch KEY` | online: a copy by the card's identifiers — arXiv's TeX source, else its PDF, else the card's address — or from `--url`; `--pdf` takes the PDF, `--replace` a new copy over a recorded one |
| `library keep KEY FILE` | a file obtained by hand taken in as the card's copy — into the tracked kept directory with `--redistributable`, the word that the project may redistribute it, or into the store with `--from URL` recording where it can be fetched again; with neither it refuses where a kept directory is bound, and where none is bound the copy goes to the store and the check counts it as needing a backup; `--on DATE` when it was obtained, `--version`, `--move`, `--replace` |
| `library restore [KEY…]` | online: every recorded copy the store has lost, fetched from its recorded address and checked against its hash |
| `library batch FILE` | many writes in one run, all or none, copies included: FILE, or `-`, holds one JSON object a line, `{"do": "extract", "ref": "KEY", "id": "ID", "at": "p. 4", "quote": "…"}`, its keys the command's arguments, a flag's without its dashes, `notes` the text itself; `"as": "w"` names the card a `register` makes and `"@w"` stands for its key in a later row; every refused row is printed and nothing is then written |
| `library page REF [N…]` | the units of a kept copy, a PDF's pages or a TeX source's sections, each with its label; with `N`, or a range `N-M`, the text of each |
| `library find --text WORDS…` | the kept text searched: one line per page holding every word — the key, the unit, its label, a snippet |
| `library watch [NAME…]` | online: every watch, or the named ones, looks once and proposes what is new |
| `library watch --add NAME --citing KEY` | a watch on the works citing a card; `--related KEY` on the works OpenAlex relates to it, `--arxiv QUERY` and `--github QUERY` on a saved query; `--since DATE`, `--why "…"`; `--drop NAME`, `--list` |
| `library candidates` | the works the watches surfaced and nobody has registered; `--excluded` the ones set aside; `--exclude ID… --reason "…"` sets some aside |
| `library show REF…` | each card whole, its links resolved, its citing sites counted |
| `library find WORDS… --tag T --grade G --kind K --id V` | ranked full-text search, one line per hit: the key, the label, the grade, the fields that matched; `--limit N` and `--from N` page it, `--state excluded` or `--state any` reaches the cards set aside |
| `library related REF` | other cards by an explicit link, known-through, tags in common and files citing both, each with its reasons |
| `library cited REF` | every site citing the key, as file and line, the reference entries tied to it among them |
| `library claims [DOC…]` | the claim-shaped sentences of the bound documents that name a carded work, each with the extracts its card carries; `--uncovered` the ones whose card carries none |
| `library entries` | the reference entries of the documents the project binds, each with the card it is tied to; `--untied` lists the ones that are not |
| `library citecheck [DOC…]` | each document's text against its own reference entries, the bound documents where none is given: every author-year citation answered by an entry, every entry cited, a possessive (`Smith's (1990)`) read as its surname and one with words before the year (`Kneser's theorem (1953)`) only where an entry answers, a citation's start in a list of names told by the entries (`In Coq, Gäher and Kunze (2021)`), `and others` read as `et al.` where a name before it is an entry's first author and noted otherwise, an entry's `Culik II` answering Culik, an en dash between surnames as two authors and a particle with a capital as well (`El Yacoubi`); exit 1 with the file and line of each that is not |
| `library keys` | every key with its state and grade, as JSON: what a consumer's check reads |
| `library index`, `library check` | the generated index (`--check` reports drift and writes nothing); every rule, with a coverage line |
| `library init` | a project's `library.toml`, directories and index under `library/` (`--dir DIR` for another); `--kept` turns on the tracked kept directory (`<dir>/kept`), `--scan`, `--documents`, `--internal` name the paths (`--documents` files and globs of files, never a directory), `--force` overwrites; `--print-instructions` prints the paragraphs for the instructions file for `library.toml` as it stands and writes nothing |
| `library pages` | the page manifest the `dashboard` skill renders |

A card is named by its key or by any of its identifiers wherever a command takes `REF`.
An ISBN is a book's: two cards that carry one are one work unless either is a `chapter` or their DOIs differ, and a command given an ISBN that several cards carry is refused with their keys.
A source taken in at one sitting, its card, its copy where the file is in hand, how far it was read and its extracts, is one `library batch`, and so are several.
Under `--json` a card carries `lines` beside its fields: `{"label", "text"}` pairs, only the ones that hold something, `by` (the authors by surname and the year) and `read` (what was read of the work, as `library read --what` wrote it), which a dashboard prints on a card without reading the file.
The global flags are `--json` (any command emits one JSON object), `--root DIR` (the project, found upward otherwise) and `--today DATE`; `library --help` lists every command and `library <command> --help` its flags, neither needing a bindings file.
`find` prints first which rankers ran; it is stemmed and folds diacritics where the SQLite in use has full-text search, and matches whole words where it does not.
`find` prints a bounded count and names the continuation (`--from N`); `--state excluded` or `--state any` reaches the cards set aside.

## Writing a card from a resolver

`library resolve` asks the interfaces for the work a reference entry names, and `library verify` asks again at a card's own identifiers; `references/resolver.md` is how each decides, which interfaces it calls, and the keys it reads from the environment.
A candidate is accepted only past the identity check — title, first author's surname and year each found in the entry — and one that fails writes nothing; `--pick N --override "reason"` is for a later edition or a damaged record, never for a doubt.
Both commands are online, on demand and never part of `library check`, and a resolver's answer is a candidate for the card's fields, never a read: the grade does not move.

## Kept copies

A copy is one file per card, `<key>/copy.<ext>`, recorded on the card with the hash of its bytes; `references/copies.md` is where each copy lives, how `fetch`, `keep` and `restore` obtain it and how its text is derived.
A copy with an address goes to the store, which version control ignores; one with no address goes to the kept directory, which travels with the repository, so only with `--redistributable`.

## Internal documents

A document of the project itself, a report, a survey, a review, anything made here or handed in, is a work like any other and has a card, of a kind the project lists as internal, with `file`, the tracked path it stands for: `library register "Title" --kind report --file PATH`; `references/documents.md` is what is special about it.

## Extracts

An extract is one block under `## Extracts`: a head line `**id** — locator — checked DATE, edition`, then labelled lines — `Quote:` the work's own words, `Restated:` what it says there in ours, `Caveat:` the author's own, `Rule:` the standing rule on what may be claimed of it, and `Unanchored:` why the kept copy cannot bear it out.
An extract says something: it has a quotation or a restatement, and it is written by `library extract`, which refuses a block that does not read back as written.
It is cited as the cite prefix, the key, `#` and the id.
The anchor check is part of `library check`: where the card's copy is kept and has text, every quotation must stand in that text and a numbered locator — a theorem, a proposition, an equation, a section — must occur in it, and an extract that fails is a failure of the check.
A quotation is compared by its words and whole: an ellipsis and what stands in square brackets, the quoter's own, are left out of the comparison, and each stretch between them must stand in the text, however short.
A figure, a price, a word in bold and a word in a code span are compared like any other, and a Markdown link stands in the text with its address or without it.
A formula that a PDF's or a page's text prints otherwise is put in brackets in the quotation, `[$x^2 \le 4$]`, or left out by an ellipsis, so the quotation itself shows what was not compared.
In a TeX source alone a quotation is cut at its mathematics and its code spans too, the source's own mathematics being dropped before the comparison; the source is read with its own macros of no argument put back and its commands dropped, and its numbers are not looked for, being the typesetter's.
In a TeX source an escaped dollar sign `\$` is the figure's own text, read before any mathematics is cut, and an escaped underscore `\_` parts two words, as in a quotation.
What the printed page does not show as written is no word of it: the keys of `\cite` and its like, the names in `\ref` and its like and in `\label`, the files of `\input`, `\include`, `\includegraphics` and `\bibliography`, an environment's name, `\href`'s address, and what a blueprint says in `\lean` and `\uses`.
A quotation may leave them out or copy them with their commands, and one that names them as the source writes them stands too; a printed citation, `[12]` or `(Jen, 1990)`, is not in the source, so it is put in brackets.
A number that stands alone as a formula there, `$292$`, is a figure and no mathematics: a quotation that gives it, written `292` or `$292$`, must give the work's, and one may leave it out; in brackets, `[$292$]`, it is not compared.
Where a stretch stands in the text but for one interruption of at most 60 words, a page's foot or head or a note's number, with three words of it at least on each side, the failure says where it breaks and what the text holds there: quote those words, or put an ellipsis there where they are the page's own.
A line-end hyphen of a PDF's text is read both ways, each place by itself: `near-` closing a line and `human` opening the next stand as `nearhuman` and as `near human`, and a quotation may begin at the second word or end at the first.
A quotation's word also matches a word of the text that is it followed by digits alone, since a text command prints a superscript reference number fused to the word before it (`inputs48`); this is a heuristic, and a quotation of a word that really bears digits after it is matched by it too.
The default text command, `pdftotext` with no `-layout`, prints a page's columns one after the other; `-layout` renders two columns side by side, so a quotation across a line of them fails, and a project whose `library.toml` still carries the flag drops it and runs `library check`.
The kept text follows the bound command: the store records beside each copy's text the copy's form and, for a PDF, the command that made it, and a read derives a PDF's text again where the record is absent or names another command, a copy of another form where the record is absent alone; `library check` says how many copies it derived again, and a changed `text_command` is followed by `library check`, which re-derives each text and fails the extract that no longer anchors.
An extract is counted unanchored, with the reason, and never passes silently, where no copy is kept, the copy is not on disk, the copy has no text, nothing in the extract can be compared (a restatement with no number the copy can show), or the extract was read in another edition than the kept one and says so under `Unanchored:`.
Where the copy is compared, a quotation that holds no word outside its brackets, its ellipses and, in a TeX source, its mathematics and its code spans fails.
A restatement is not judged by the check: whether it is faithful is read by a person, against the page.
A card graded unread carries no extract unless it names the card the work is known through.

## Claims

`library claims` lists the sentences of the bound documents that credit the document against a named work, a worklist and never a verdict; `references/documents.md` is how it reads them.

## The watch

The watch answers what is new since it last looked, and is a check and not a schedule; `references/watch.md` is what each of its four looks asks, what it records and how a candidate becomes a card or is set aside.
A candidate is not a card, and a run is online and never part of `library check`.

## Reference entries of the project's documents

A document's reference entry writes no key: it names the work, and the check ties it to a card; `references/documents.md` is how an entry is matched, what the check fails and how a failure is mended.

## Searching

Search runs cheapest first, and never by listing the cards' directory.
A known work: `show` with its key or an identifier.
A topic: `find` with a few words; on a miss, other words for the same thing, or a filter by tag, since ranking by words is weak on a paraphrase.
A place inside a work whose copy is kept: `find --text` with the words, then `page` for the one unit; a kept text is read a page at a time, never whole.
The neighbourhood of a work: `related` and `cited`.
Every view is one line per card; open one card at a time, by `show`.
The generated index is one line per card and is read whole only while the library is small; past a few hundred cards it is searched.
The card is the memory between sessions: the grade says what was read, in which form and when, and an extract says what the work states at which place.

## Before a sentence cites a work

Show the card.
Where no extract on it covers the claim, open the work at the place, write the extract, and set the grade, in the same session.
Then cite: the key for the work, the extract for what it states.
Register a work when it is first read or first cited, before the sentence that cites it is written.
Whatever a resolver, a search engine or a subagent's report says about a work is a candidate for the card and its notes, never a read: the grade moves only when the work itself was opened.

## A survey

A survey of what has been written on a subject is a search with a record of its own, kept in the project's documents and never on a card.
The list of works looked for and the criteria for taking one in are written before the first search.
Each search is noted with its source, its query and its date.
A near miss is set aside with the reason.
A list of what was not obtained is kept.
A subagent's report is a candidate and never a read, as above.

## Rules the check enforces

`library check` prints each failure with its code and what failed; `references/checks.md` lists what it holds a card and a document to.

## Writing discipline

`key`, `state`, `excluded`, `metadata`, `verified`, `read`, `via`, `related` and `copy` are written by the commands and never by hand.
A work's own fields are corrected with `library type`, which marks them; a note, an extract and a tag are added with `library note`, which dates the note and reflows the body; an identifier, `tags` and the body may also be edited by hand, where the project's commit gates re-check the file.
The front matter is the subset the tool writes: a field name in lowercase letters and underscores, a value that is a plain word, an integer, `null`, `true`/`false` or a double-quoted string (a single-quoted one is read too), a block list or a one-level map; the library runs no markdownlint of its own.
Notes say what we think and extracts say what the work says at a place, with the rule on what may be claimed of it; a quotation is never written as a note, and the history of a verdict — what a document said and how it was corrected — is a note.
Run `library check` before committing; the project's hook runs `library check --staged` as well, the same check on a temporary checkout of the git index, which is what the commit holds, not the working tree a hook runner has stashed half of.
A path git ignores, a kept copy among them, is read from the working tree, since the index holds none, and `--staged` is refused outside a git repository.
A path marked with `git add -N` is in the index and in no commit, so `--staged` leaves it out and names it on the standard error; it is checked once it is added.

## What the project binds

`library.toml` names the library's directory, the store, the kept directory, the reflow module, the abbreviations the built-in reflow keeps (`[reflow] abbreviations`), the kinds of work, the cite prefix, the files citing sites are computed from, the documents whose reference entries are tied to cards and the heading they stand under, the command that prints a PDF's text with a form feed between pages, the kinds an internal document takes and the directories whose every file has a card, the shapes of a claim sentence where the defaults do not fit, and the count a view prints before it names the continuation.
A document ending `.tex` is read as LaTeX: its reference entries are the `.bib` entries it cites (`\cite` and its like, the `.bib` found by `\bibliography` or `\addbibresource` in a file the globs take), a key no `.bib` holds fails, and `library claims` and `library citecheck` do not read it (`references/documents.md`).
`[entries] documents` takes files and globs of files: a directory, or a glob that matches one, is refused with the glob to write (`papers/*.md`).
A project whose documents cite by key alone binds no `[entries] documents`; a project with no reports binds no internal directories; both halves of the check then say they looked at nothing there.
The project's instructions name the gates that cover the cards and what else in the project checks a cited key against the library.
