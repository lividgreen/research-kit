# Changelog

Each release is a tag; the version is read from the tag and the version fields `docs/development.md` names, and each release's section is headed by its tag and date; a change not yet released goes under an `## Unreleased` heading above them, which becomes the tag and the date at the release.

## Unreleased

## v0.20.2 — 2027-01-02

**Upgrading**: move the plugins and the hooks' `rev` together, as [Install](docs/install.md#following-the-releases) says, and restart; no record changes and no check newly fails.
`flow report freeze` prints a fifth item under its checklist, `the second read`, which the script answers where a base was compared: the findings new or reworded since the base that carry no read.
A script of a project's own that reads the report meets the key `unread` under `--json`, a finding read again under `crosscheck written` where it was under `a note added`, and a finding's row that says its kinds of change where it read `AGENT: what happened`.

The `research` plugin:

- The freeze's report has a fifth checklist item, the second read, naming the findings new or reworded since the base that carry no read; under `--json`, `unread`.
- A single row of a finding in the freeze's report says its kinds of change where no note gives a clause and a named kind covers the change, such as `title or summary changed`.
- A finding read again is counted under `crosscheck written` in the freeze's report, not `a note added`.

## v0.20.1 — 2027-01-02

**Upgrading**: move the plugins and the hooks' `rev` together, as [Install](docs/install.md#following-the-releases) says, and restart; no record changes and no check newly fails.
A proper measurement's result is a finding whatever it was measured on, the project's own state one of its parameters; a rule of a project's own that says otherwise stays the project's, and `/research:checkup` says in its report which it applied.
A finding that a second reader flagged takes no crosscheck until a fresh reader has read its corrected words, and `flow find --crosscheck none` lists the findings with none.
A finding's summary may name a record by its id, which v0.20.0's text took out; its title may not, and a record that a summary or a body names is among the record's references (`flow ref ID +X`).
`flow evidence --move` and `--move-from` now swap the item in removed findings too.
`formal handback` lists fewer document sites: a word in backticks that `formal cite` reads as no citation is in a block of its own after them.
The hook `library-citecheck` is one a project adds by its own choice, and the move adds none.
Another agent's install by the `skills` CLI is made again as [Install](docs/install.md#agent-skills-only) says, the four setup skills having gained a file under `references/`.

The `research` plugin:

- A proper measurement's result is a finding, whatever it was measured on; what was made for the finding alone is described in its text, and a description of the project itself is no finding.
- A record's id stands in no title; a finding's summary may name a record by its id, and every record a summary or a body names is among the references; a version that says what was measured may stand in a finding's words.
- `/research:checkup` writes a restatement from the evidence, keeps every clause of a removed copy in the one that stays, and removes a line of the log that no task holds once its own log entry says it.
- `/research:checkup` on more than about a hundred findings reads them in pages, keeps its verdicts in a file and has the restated texts read before they are applied.
- The freeze records a read only for the words the reader read, has a corrected text read again, and on a second flag looks for the cause.
- A session that worked no card says no approach in its log entry, and a one-off approval is a line of that entry.
- `/research:migrate` moves `[kit] release` where a removal is left to the checkup, never moves it back, and searches the project's `## Records and method` for a word whose meaning changed.
- `### Reviews` may name the page that holds the review rules.
- `flow find` takes `--summaries`, the summary under each row, and `--type finding --by-evidence`, the findings under the files their evidence names.
- `flow find --from N` and `--budget CHARS` print the rows in pages, the last line naming the next page.
- `flow run list --reads` gives for each finding a second reader gave a verdict its reads, how often it was flagged, and who wrote and rewrote it.
- A hook `library-citecheck` runs `library citecheck` over the bound documents at a commit; a project whose documents pass it adds it by its own choice.
- The setup probe's step that replaces local hooks names `library-citecheck` where one of them runs `library citecheck`, so that the check is not lost.
- `/research:init` and `/research:migrate` keep the probe's step in `SKILL.md` and their later steps in a reference file, `references/procedure.md` and `references/steps.md`, so a migration that finds nothing to move reads no step; no sentence of either changed.
- `flow report freeze` reads a removed finding's row as `standing → removed`, names a change of a finding's references or tags and a new note, gives a closed card whose state did not change its newest note or what of its links changed, folds more than ten of them into one row a kind, and lists every file under `--all`.
- `flow batch` prints a line that several rows print in the same words once, under their numbers.
- `flow evidence --move` and `--move-from` swap an item in removed findings too.
- A text given where a command takes a file is refused by its length and opening, never printed whole.
- `flow run add --help` ends with the roles and what each takes, and the refusal of a name that is no role says how one is bound.
- `flow block --replace` replaces the items and the reason of a block that holds, in one command.
- `flow set --from`'s refusal of a row that lacks a key says the row's form.
- `flow show` without `--all` says an earlier statement that a restatement keeps by its length.

The `formal` plugin:

- A landing records a read only for the words the reader read, and has a corrected finding read again.
- A landing that states nothing new, a refactor, takes no cold read-back and mints no finding.
- `formal handback` no longer lists as a document site a word in backticks that only ends a touched name, a variable's letter for one: such words are in a block of their own after the sites, one line a word; a word that `formal cite` reads, that a `\lean{}` names, that moved upstream or whose line names its module's file stays a site.
- `formal handback` lists under a generic the new public instantiations, and counts the new private ones of that shape in one line.
- `/formal:init` and `/formal:migrate` keep their first steps in `SKILL.md` and the later ones in a reference file, in the same way.

## v0.20.0 — 2027-01-02

**Upgrading**: move the plugins and the hooks' `rev` together, as [Install](docs/install.md#following-the-releases) says, and restart; no record changes, and a check newly fails only over a `flow.toml` value of the wrong type (named at the end of this paragraph).
Two commands are renamed: `/research:research-init` is `/research:init`, which sets a project up and re-checks it, and `/research:migrate`, which moves it to a new release; `/formal:formal-init` is `/formal:init` and `/formal:migrate`.
After the restart the move goes on with `/research:migrate`, and the old names in a project's instructions file are replaced by hand.
Another agent's install by the `skills` CLI is made again as [Install](docs/install.md#agent-skills-only) says, and its old `research-init` folder removed.
The instructions file gains one item, which `flow init --print-instructions` prints: what the records hold, and where a decision goes, with the place this project keeps its decisions named in it.
A finding that holds a decision of the person's, a working value for a postponed question among them, is removed as wrongly created (`flow remove`), once the decision is written where the project keeps its decisions; a question parked on it is parked again with a reason that names that place (`flow park Q --reason "…" --revival "…"`).
`flow find --form stated --only` and `flow find --exception` are where to look for such findings first, and `/research:checkup`, which the migration offers at its end, reads the records and proposes the rest.
An evidence item may now be the bare word `stated`, which a hook left at an older `rev` fails (V6).
A `flow.toml` value of the wrong type, which an older script passed over or met with a traceback, is now refused with its key: `false` or `[]` for a path, a limit of a hand that is no whole number.
`library citecheck`, which no hook runs, reads `Smith and others (2020)` as a citation now where an entry is by Smith, so a wrong year there fails.

The `research` plugin:

- `flow balance` says how the records are filled, under `Findings`, `Rested on most` and `Cards`, and under `--json` in the keys `findings`, `rested_most` and `cards`.
- `flow find --unnamed` lists the records that no record and no part of a document names.
- `flow batch` names, after its rows, the records and the parts of documents that still name a record the run removed.
- `flow remove` takes a question that is answered, impossible or wrong in one command, keeping what it was in a dated note.
- An evidence item may be the bare word `stated`, for a fact accepted as stated with no reference; a script older than this release fails it (V6).
- The paragraph `flow init --print-instructions` prints says that the records hold research and no decision, and where a decision goes.
- The `flow` skill says what the records are for: research and the work around it, each finding readable without the project and contradicting no other, and a person's decision no record of any kind.
- A ruling, a demand on the project, is no finding, and neither is what the project did, built or decided; someone's words, recorded as said, may be one.
- `stated` is a fact that cannot be validated, accepted as stated; it is no longer the form that holds a person's decision, and a document compiled from the findings is never a finding's evidence.
- A removal says that a card should not stand, most often one wrongly created, and its reason opens `Wrongly created:`, `Dropped:` or `Shown not to hold:`.
- A question the person postpones with a working value takes three steps and mints no finding: the decision is written where the project keeps its decisions, and the parked question's reason names that place.
- A postponed idea stays an idea with no wait and no rank, and `whatsnext` reads the person's decisions about cards before it ranks.
- A landing mints a finding for each result that is one by the kinds' test, whether or not a record names it yet, and what a design round decided is no finding.
- The setup writes into the project's instructions where its decisions go.
- `library citecheck` lets a text leave off a `II`, `III`, `IV`, `Jr` or `Sr` an entry writes after the first surname, so `Culik II, K.` answers `Culik (1988)`.
- `library citecheck` reads a possessive with up to three lower-case words before the year, as `Kneser's theorem (1953)`, where an entry answers the name and the year, and fails nothing for it otherwise.
- `library citecheck` lets the entries say where in a list of names a citation starts, so the `Coq` of `In Coq, Gäher and Kunze (2021)` is no longer read as its first author; where the entry leaves authors out, a note says that the later names are not checked.
- `library citecheck` reads `Smith and others (2020)` as `Smith et al. (2020)` where an entry is by Smith; where no entry is by a name before it, `and others` is prose, which fails nothing and is noted, under `--json` in `notes`.
- `library citecheck` reads a letter typed as a base letter and a combining mark as the composed one, where such a name was passed over.
- `/research:checkup` is a new skill: it reads the records against what they are for, reports with counts and a plan before it writes anything, and applies on your word the parts you take.
- `flow reflow --as DEST DRAFT --under HEADING` checks a draft as standing at the end of DEST's section of that heading, so a reference entry is kept whole where something follows the references.
- A value in `flow.toml` of the wrong type, a NUL in a path and a log that is a directory are each refused with their key, where a command read the value as unset or ended in a traceback.
- A `[question] sizes` written as one string is one size, where it was read as its letters.
- The refusal of a bare address in prose (MD034) names the form for an e-mail address too.
- `flow log add` notes, and refuses nothing, where the entry's line for this session is not what `flow run line` prints at that moment.
- `/research:research-init` is now two skills: `/research:init` sets a project up, re-checks it and brings in its earlier material, and `/research:migrate` moves it to a new release and asks at the end whether to run the checkup.
- The setup probe ends its upgrade section with a line naming `/research:migrate` where something is to move, and `/research:init` for a project never set up (`upgrade.migrate` under `--json`).

The `formal` plugin:

- A landing adds no `stated` item for a document's row: the label closing the row's line ties it to its finding.
- `/formal:formal-init` is now `/formal:init`, which sets the prover side up and re-checks it, and `/formal:migrate`, which moves the pins and a stale generator to a new release.
- `formal probe` says in one line what `/formal:migrate` would take, or that `/formal:init` sets the prover side up (`migrate` under `--json`).

The repository:

- The install page gives one `skills` command a plugin, the `formal` plugin's `init` and `migrate` installed under other names.

## v0.19.3 — 2027-01-01

**Upgrading**: move the plugins and the hooks' `rev` together, as [Install](docs/install.md#following-the-releases) says, and restart; no record changes.
A directory under `[entries] documents` in `library.toml`, which ended `library check` in a traceback, now has every `library` command refused, and `flow check` with it (V23), until the glob the refusal prints is written in its place.
An ISBN left out of a card because another chapter of the book had it can be written back, `library type KEY --isbn …`, and a project that kept its reference entries or its italic labels from the reflow by a step of its own can drop that step.

The `research` plugin:

- `flow reflow --check`, `--write` and `--as` leave the reference entries of a document `library.toml` binds as written, so the reflow no longer breaks an entry the library reads from one line.
- The reflow keeps an italic label at a line's start with its sentence, as `*Proof.*` or `*(i) The bound.*`, as it keeps a bold one; `library` splits by the same rule.
- `flow block ID --add --on X --reason "…"` adds items to a block that holds, keeping its date, and the refusal without `--add` prints that command.
- `flow draw --refill --owner O --dry-run` prints what the refill would draw and pass over, and writes nothing.
- A write refused for a bare address (MD034) says how to write it.
- When a session commits is the agent's choice, as the `flow`, `whatsnext` and `freeze` skills now say; the freeze alone requires the work committed and pushed, so that a session on another computer can go on from it.
- The `whatsnext` skill reads the cards a refill would draw before it makes it: one whose remaining steps are the person's goes to their deck, one that waits on something is blocked on it, and an idea that waits loses its rank.
- `library citecheck` reads a possessive surname (`Smith's (1990)`), an en dash between surnames as two authors, the first of them the one an entry answers (`Jones–Brown (2004)`, and an entry that lists `Jones–Brown` as one surname still does), and a particle written with a capital, `El` among them (`El Yacoubi`, `Van den Broeck`).
- An ISBN is a book's: two cards that carry one are one work only where neither is a `chapter` and their DOIs do not differ, for `register`, `resolve --register`, `type` and L3; a command given an ISBN that several cards carry is refused with their keys.
- A directory under `[entries] documents`, or a glob that matches one, is refused with the glob to write, where `library.toml` is read and by `library init --documents`; it ended `library check` and `library show` in a traceback.
- `flow check` prints the library's own refusal where the library refuses `library.toml` (V23); it said that the answer was no JSON.

## v0.19.2 — 2026-12-31

**Upgrading**: move the plugins and the hooks' `rev` together, as [Install](docs/install.md#following-the-releases) says, and restart, which loads the changed hook.
A line of the record of runs written from now on has a key more, `ended`, and its `tokens` is a table of four counts; the older lines stand as they are and pass, and `flow check` of an older version fails the new ones (V26), so a hook left at the old `rev` refuses the commit.
What a run cost before the restart was not kept and is not filled in.

The `research` plugin:

- The record of runs holds what a subagent's run cost: at its stop the hook sums the usage of every request in its transcript into `tokens`, as `input`, `cache_write`, `cache_read` and `output`, and writes its time without the waits before it was continued; both were null for a subagent in the background, and `tokens` of one in the foreground was the size of its last request.
- `flow run list --sum` prints that cost for each role and model with the total, the pending runs of the project's sessions on this machine included, so a session can pace itself.
- `flow run list --since` takes a UTC time, `2026-01-31T08:00Z`, beside a day, held against a run's new key `ended`.
- `flow run pending`, `flow run add --rest` and the freeze's check leave out the agents Claude Code runs for itself, for a prompt suggestion or a side question, which had to be recorded as runs nobody dispatched; an agent whose dispatch the hook saw is always listed.
- The `whatsnext` skill asks nothing and draws nothing into the person's hand where the person has said that the session runs without them, and its report names the cards it would have proposed.

The repository:

- The repository may keep pages of its own for the website in a folder `site/`, served as they are at the same path: `docs/development.md` has the rules, and `tests/run.py` holds each file of the folder to them where there is one.

## v0.19.1 — 2026-12-27

**Upgrading**: move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says and restart, which loads the changed hook; no record changes and there is no step for the hand.
A session's runs from before the restart name no project, so another session reads them with `--session ID`, as before.

The `research` plugin:

- The setup's log entry carries the previous State paragraph forward with the sentences the setup itself made false corrected, and says which; it copied them unchanged before.
- `flow doctor` notes each table of `flow.toml` the flow does not read, and each key above the first table, such as `[role.prover]` for `[roles.prover]`, which bound nothing and drew no word; it fails nothing, and the setup's probe names them.
- `flow run pending --all` lists the pending runs of the project's other sessions on this machine too, and the recorded runs that have no outcome yet.
- `flow run add AGENT` finds an agent that another session of the project dispatched, and its line carries that session, so a landing gives the prover's run its outcome.
- The hook writes the project's directory in each line of a session's spool, so another session lists an agent only where a dispatch or stop line of its own names this project; a spool written before this release is still read with `--session ID`.
- `flow run pending --json` gives each row its `session`.
- The `freeze` skill records a prover that is still out or not landed as `prover` with no outcome, never as `other`.
- A `flow` or `library` command that writes, stopped by Ctrl-C or SIGTERM, leaves each file it wrote, moved, made or removed as it was, the bytes and the mode, as a stopped batch did; it prints one line, `interrupted, nothing was written`, and exits 130.
- Once a command's whole write stands, a signal no longer stops it before its index is written; one sent while it prints ends it with `interrupted`, the write standing.
- `flow doctor --fix` and `flow forms --offered` wait for another `flow` command that is writing, as every other write does.
- `library restore`, stopped, keeps each copy it had restored and undoes the one it was at.
- A record, a card or another text file that `flow` or `library` writes over keeps its mode.
- A `library` command refused or failed after it began to replace a copy puts the copy back as it was.

The `formal` plugin:

- The `land` skill finds a prover that another session dispatched with `flow run pending --all`.

## v0.19.0 — 2026-12-27

**Upgrading**: move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says and restart, which loads the new hook; no record changes.
A project that wants the record of runs adds `runs = "records/runs"` under `[paths]` in `flow.toml`, with its own records directory in the place of `records`; `flow doctor` notes the key until it is there, or stands commented to decline it.
From then on a finding's mint writes its line, and the freeze's check asks for a line for each subagent of the session.
A project that wants its dispatches at a chosen model and effort binds [`[roles]` and `[tiers]`](docs/research/flow.md#roles-and-tiers); unbound, every dispatch is as it was.
The landing now mints its findings and has them read before a row is written: read again a project's instructions that restate its order.

The `research` plugin:

- A record of runs, where `[paths] runs` binds it (`flow init` writes it set; a project set up earlier adds the line, which `flow doctor` notes): one line a run of a model, with its role, its model and effort, what the dispatch named and what came of it, in one `.jsonl` file a month.
- A new hook, on a subagent's stop, a dispatch and a flow command, keeps what Claude Code states of each run in a spool on the machine; a restart loads it.
- `flow run pending`, `flow run add`, `flow run list` and `flow run line` record and read the runs; a finding's mint writes its writer's line, and `flow run line` is the model line of a log entry.
- `flow check` holds the record (V26), and `flow state --check` fails a session with a subagent that has no line.
- `flow.toml` can bind a role's tier and effort under `[roles]` and the models' names under `[tiers]`, the only place a model is named; `flow init` writes both commented.
- `flow role` prints the model and the effort a dispatch passes for a role, and writes nothing.
- A project's own role under `[roles]` is one `flow run add` takes, with the outcomes it lists.
- The `freeze` skill dispatches the second reader with what `flow role second-reader` prints, and records its run where the project keeps the record of runs.
- The `freeze` skill does not read again a finding a landing had read and that has not changed since.

The `formal` plugin:

- The `handoff` and `land` skills pass what `flow role` prints of a model and an effort at each dispatch where the flow is set up, and the landing records its runs where the project keeps the record of runs.
- The landing mints its findings before it writes a row: their titles and summaries are drafted from the cold reader's sentences, a fresh reader holds them to the declarations, and only then does a row, an answer or another finding rest on them.
- A question is answered by `flow answer Q --by F` once the finding's read is recorded, and a document's row is added to the finding afterwards, where the project accepts `stated`.
- Every point the handback and the read-back raise has its line in the landing's log entry before the commit.

The repository:

- Six page titles are 60 characters or fewer and lead with the words people search for, the project card's summary is under 160 characters, and the tests hold both limits.
- `docs/development.md` no longer links into the website's private repository, and its link to the project's page carries `www.`.

## v0.18.0 — 2026-12-23

**Upgrading**: move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says and restart; no record changes, and the index is the same.
A project with the `formal` plugin then takes the probe's proposal `generator of DIR`, after the pins have moved, since an older `formal check` refuses a manifest with the new `proof` rows: copy `DeclManifest.lean`, build, run the generate commands, and commit the manifests by themselves.
Their counts fall where helpers Lean makes were counted, so a document that quotes a count is read again, and a `formal handback` whose base is the older manifest lists those names as removed.
`formal.toml` stays as it is.
A project whose document globs already name `.tex` files has them read from now on: run `formal cite`, `flow check` and `library check` once and settle what they name.
`library check` fails, L15, a quotation from a TeX source with a wrong figure between dollar signs, or with words between two formulas that are not the text's, both of which it passed over before: correct the quotation.

The `research` plugin:

- `flow report whatsnext` names its list of ranked cards that are blocked or parked for what it is, `Ranked, and blocked or parked:`; it called them passed over at the refill, which a refill that filled the hand higher up never reached.
- `flow state`'s first line on a project set up by an older release says to run the setup before the records are committed, since a hook pinned at the older release can refuse what the newer script writes.
- On the dashboard's table a hand's free places are one narrow slot, `room for N more`, in place of an empty card for each, so two hands stand in one row on a narrower screen; the decks with no cards share one line.
- A goal or a direction with no summary shows the first lines of its body on its card, in place of `no summary yet`; under `--json` such a record now carries its `body` wherever a `flow` command lists it, `flow table`'s cards and `flow find` included.
- `flow batch FILE` and `library batch FILE` run many writes in one process from a file of one JSON object a line, each a command with its arguments, written whole or not at all, a run stopped by Ctrl-C or SIGTERM included: every refused row is printed with its number, a later row names what an earlier one made as `@NAME`, the index and the flow's linter run once, and in the library a refused run puts the copies back.
- `library page` takes several units and ranges of them, `library page KEY 3 7-9`, and `library show` several cards; one unit and one card answer as before.
- A paper may be written in LaTeX: in a document whose name ends `.tex`, evidence cites a `\label` as `stated:paper.tex#LABEL`, and a comment `% finding-0012` names the record a part states.
- The library takes the `.bib` entries a LaTeX document cites as its reference entries, each tied to a card, and fails a `\cite` of a key no `.bib` holds; the keys of a hand-written `thebibliography` are counted and not checked.
- The setup probe names the LaTeX documents it finds, one answer fills the document globs of the three tools, and one that writes a bibliography counts as a document for the instructions' `### Reviews` part.
- `library check` no longer fails a right quotation from a TeX source for an escaped underscore, `prover\_only`, or for a figure between dollar signs, `$292$`; a quotation that gives that figure, with or without its dollar signs, must give the work's, so one that gave a wrong figure between them now fails.
- A quotation from a TeX source may run across a citation, a cross-reference or a label: their keys and names, which the printed page does not show, no longer break it; a citation as printed, `[12]`, goes in brackets.
- Words a quotation from a TeX source holds between two formulas of commands alone, `$\alpha$ now $\beta$`, are compared, where they were skipped with them.
- A quotation that fails because the text is broken inside it, by a page's foot or a note's number, is told where it breaks and what the text holds there, to be quoted, or left out by an ellipsis where it is the page's own.

The `formal` plugin:

- `formal probe` finds the workspace of a project whose documentation build is a nested package requiring it, where it found none and `formal init` wrote placeholders.
- `formal init` and the probe's proposals take only the libraries a manifest can be made of: left out, and named with why, is one with no root module, one that is no default target where another library is, and one whose package the workspace does not require; a package left with none has no manifest.
- A library under `srcDir` is bound at the directory its files are in, where it was bound at its package's, which holds none of them.
- A `lakefile.lean` is read without its comments, a library's `roots` are read from it, and a `require` path written in parts (`".." / "lib"`) is read whole.
- The proposed commands begin with the `lake build` that names the libraries, and `formal init` makes the directory the manifests go to.
- Where the workspace is the project's root, `formal init` binds `PROVER.md` as the prover's standing instructions in place of the root's `AGENTS.md` or `CLAUDE.md`, and keeps `formal.toml` out of what ships.
- `formal handoffcheck` in such a workspace takes a path into `papers/` or `docs/` as it is, where it asked for a `../` that leads out of the project.
- A new setup writes `umbrellas = false`, so a main file that imports some modules through others passes `formal check`; a module no root reaches still fails it, and an existing `formal.toml` is read as before.
- The manifest generator writes a ninth row kind, `proof`: the project's declarations a proof names and the statement does not; the copy in a workspace is to be replaced and the manifests regenerated, and an older `formal check` refuses a manifest with the new rows.
- `formal closure` prints what named declarations or modules rest on by statement, value and proof, and how much lies outside; `formal unused` lists the declarations no other names, which is where to look and not what to delete.
- `formal decl` and the dashboard's page of a declaration show what its proof uses and which proofs use it.
- `formal decl` keeps apart two `private` declarations of one name in two modules, where it listed the other module's users and uses as its own, and `formal decl Path.lean#name` answers that module's.
- The counting rule no longer counts helpers Lean made that no source writes, such as a `match`'s `congr_eq` lemmas, `ctorElim`, `brecOn.go` or the `default` of a derived `Inhabited`, so counts fall where they were counted.
- The manifest generator no longer gives a declaration a `uses` row for another it only shares a `match` or an extracted proof with, which put definitions a statement never names into a read-back packet.
- The manifest generator follows a helper that Lean made under a `private` name, as it does in a `module` file, to its declaration, so the references it held are no longer lost.
- A `formal readback` packet printed a file's scope lines once, those above its first declaration, so a `variable` line further down was nowhere in the packet; a later declaration of the file now has the lines not yet shown.
- `formal cite` and `formal handback` read LaTeX documents, a leanblueprint among them: each name of a `\lean{…}` is held against the manifests, failing `formal cite` where its statement is marked `\leanok` and counted as planned where it is not yet; a statement of Mathlib is marked `\mathlibok`, or its name goes in `[documents] upstream`, since `formal cite` fails it otherwise.
- A name in `\texttt`, `\verb`, `\lstinline` or `\mintinline` is read as a backticked one is in Markdown.
- `formal anchors` refuses a numbered `[Key] §N` into a LaTeX document, whose label is cited instead (no check reads it), and `formal probe` names the LaTeX documents it finds.

The repository:

- The README is rewritten: what the kit is for and how to install it come first, then what it is like to use, a finding with the check that fails on it, what it holds up to, and the dashboard's picture in light and dark; its table is shorter than the site's.

## v0.17.4 — 2026-12-23

**Upgrading**: move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says and restart; no record changes, and two checks read what they passed over before.
`formal cite` reads a name with `?`, `!`, a part in «…» or a letter past ASCII: a document that cites a dotted one no declaration has now fails, and so does a `formal handback` that removes a cited one, which v0.17.3 let pass; correct the name, or bind it in `[documents]` where it is upstream's or a target still open.
`library check` fails, L15, a quotation with no word to compare, all of it in brackets, in mathematics or left out, which it counted as borne out: quote words of the text, or say why with `--unanchored`; an extract that only restates, with no number the copy can show, is counted unanchored and fails nothing.

The `research` plugin:

- A `flow` command starts in about half the time: the selftests are files of their own beside the scripts, `flow_selftest.py` for `flow.py`, so no other command compiles them; the package the hooks install carries none, and `--selftest` there says so and exits 2.
- `library check` counts as borne out only what it compared: a quotation with no word to compare, all of it in brackets, in the mathematics of a TeX source or left out, now fails L15 where a kept copy is compared, and an extract that only restates, with no number the copy can show, is counted unanchored, nothing in it to compare, and fails nothing.
- A bracketed formula that holds a bracket stands in a quotation from a TeX source as it does elsewhere: `[$f([0,1]) \le 4$]` was cut at its first `]` there, and the quotation failed.
- Display mathematics, `$$…$$`, in a quotation from a TeX source is left out as inline mathematics is: its letters were compared with a text that has the mathematics dropped.

The `formal` plugin:

- `formal cite` and `formal handback` read a name with `?`, `!`, a part in «…» or a letter past ASCII, so a landing that removes such a cited name fails again, where v0.17.3's handback exited 0; a bare one has to end a declaration's name, a `Commissioned:` line keeps a «…» name with a space whole, and a declared name under an `ambiguous_namespaces` entry that is also a declaration's last part resolves, where it drifted.
- A draft with no `Commissioned:` line has its names read whole: `theorem lookup?_eq` was taken for `lookup`, and a full stop after a name went into it.
- A dotted token that no declaration answers and that names a file of the project (`Host.md` beside a namespace `Host`) is no longer drift: `formal cite` lists it, under `files` in `--json`.
- `formal cite` and the handback look a cited token up among the names' endings and no longer hold it against every name, so both take far less time over large manifests.

The repository:

- The tests take less time: the flow's selftest runs in three shares (`flow.py --selftest K/N`), and the selftests run beside the other checks, as does each subcommand's `--help` beside the next.
- `markdownlint-cli` in the workflows is 0.50.1, and a push to a pull request ends the tests of the commit before it.

## v0.17.3 — 2026-12-23

**Upgrading**: move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says and restart; no record changes.
Then run `flow index` once and stage the index with the commit that moves the pins: its `waits:` lines now say `since` before the day, and `flow check` calls the old index stale until it has run.
Then run `library check`: a quotation from any copy but a TeX source is now compared whole, where a figure between two dollar signs, in bold or in a code span was dropped from it and never compared, so an extract that passed with a wrong figure fails L15; read the place again and write the extract again with `library extract KEY ID … --replace`.
A stretch of one or two words between two ellipses is now compared too, in a TeX source as well.
A quotation from a PDF or a page that holds a formula the copy's text prints otherwise fails too: put the formula in brackets, or an ellipsis in its place.
The first line of `library check` counts the copies obtained by hand and no longer lists them; a script that reads their keys takes them from `--json`, `coverage.copies_by_hand`.

The `research` plugin:

- A quotation is compared whole, outside a TeX source: a green check did not cover a figure between two dollar signs, in bold or in a code span, since it was dropped from the quotation, as was a short stretch such as a number alone between two ellipses; now only ellipses and square brackets that no `(` follows are left out, a Markdown link stands with its address or without it, and a formula a PDF's or a page's text prints otherwise fails L15 until it is bracketed or elided; in a TeX source too a short stretch is now compared.
- `library check` makes the words of a kept copy once a card and no longer once an extract.
- The first line of `library check` counts the copies obtained by hand and no longer lists their keys, which stay under `--json`, `coverage.copies_by_hand`.
- `library keep` refuses an HTML page with the way on: convert the page whole to Markdown or to plain text and keep that file; the skill says that lines retyped or picked out of a work are no copy of it.
- `flow check --staged` and `library check --staged` leave out a path marked with `git add -N`, which no commit holds, where they read it as an empty file and failed it; the paths left out under the project's root are named on the standard error, three at most and the others counted, and the exit code is the check's.
- The index's `waits:` lines say since when: `blocked on X, Y, since DATE — …` and `parked since DATE — …`; `flow check` calls the old index stale until `flow index` runs.
- `flow restate` files each heading of the old statement, outside code fences, as a bold line, so that a card is restated again under the same headings; a refusal for MD024 says that the other heading may stand in a dated note.
- `flow show` takes several ids and prints each record in turn, each within its own budget; under `--json`, each of several records under `records` has its own `body`, `links`, `backlinks` and `stated_in`.
- `flow note` says when a note written since the statement no longer fits in what `flow show` prints, and gives the count as `notes_past` under `--json`; `flow balance` lists a card under `Long history` only for such notes, so a restated card leaves that heading.
- `references/fields.md` gives the recipe for a second path taken only where a first one fails: blocked on a review task that is itself blocked on a date.
- The `flow` skill: a session that lands one thing after another adds a log entry at each landing and rewrites none.
- The `flow` skill: a subagent is part of the agent that started it, so its card is held in the same hand; the person's instructions, for a project or for one session, may set another way of taking cards, such as drawing the next ranked one as a card lands.

The `formal` plugin:

- `formal handback` reads a citation as `formal cite` does: a landing that made a name private, removed it or renamed it no longer fails over a word in backticks that only ends that name, such as a variable's letter; a name `formal cite` reads, or one on a line that names its module's file, fails as before, and the other words that end a name removed or made private are printed under `NOT READ AS CITATIONS`, the exit code not counting them.

The repository:

- `flow.py` and `library.py` build their command line once a process, where each command run in a process built it again: the flow's selftest, which runs thousands of commands in one process, spent much of its time there.
- `tests/run.py` runs the five selftests at once, as many as the machine has processors and five at most, prints their lines in the order it did, and fails one still running after 600 s by its name and last line, where it stopped with a traceback.
- The dashboard's selftest keeps its scratch plugins a directory of their own, so two runs on one machine no longer mount each other's: a dashboard reads the plugins beside its own, and beside the first run's stood the second's.

## v0.17.2 — 2026-12-14

**Upgrading**: move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says and restart; nothing in a project changes, and a project at v0.17.0 moves straight to this release, v0.17.1's paragraph asking nothing more.
Under Claude Code a session's first library command is now refused once where the `library` skill is not loaded, as a flow command is where the `flow` skill is not loaded; `library check` and `library init --print-instructions` pass.
A ranks file whose title or paragraph was edited by hand, or that holds a line written under its paragraph, now fails `flow check` until the line is made an item or deleted; a file the kit wrote reads as before.

The `research` plugin:

- The hook asks for the `library` skill as it asks for the `flow` skill: a session's first library command, in a project whose `library.toml` stands at or above the working directory, is refused once with the way out where the `library` skill is not loaded; a help request, `library check` and `library init --print-instructions` pass unloaded, a flow load covers no library command nor the reverse, and a line that runs both is refused for the first of them that is unloaded; the script is renamed `hooks/skill_hook.py`, and `docs/research/library.md` gains the section that says how it recognises a command.
- The pins step names the kit's `rev` as edited by hand: the probe's step reads "set the hooks' `rev` to T in .pre-commit-config.yaml, on the kit's entry by hand (`prek autoupdate` or `pre-commit autoupdate` moves every repository's `rev` in the file, the others' too)", and the step a flow script behind the project's release prints says the same of remote hooks, since `prek autoupdate` moves every repository's pin of the file.
- The setup probe no longer judges the root `Makefile`'s `check` target: its `Makefile` item and the make imitation behind it are removed, how a project runs its checks being its own business; the wrapper scan over the Makefile's recipe lines stays.
- `flow split` on a finding gives the composite the evidence of a part that exists: each item such a part holds and the composite lacks is added after the composite's own, the parts in label order, the composite's `crosscheck` is cleared as an added item clears a part's, and the dated note says ``Gained from ID: `form:target`.``; where an item so gained is outside `[evidence] forms` and the composite holds no `exception`, the plan is refused on the part's row before anything is written, and where it holds one the items are gained and the exception stays.
- A command that would write the ranks file while a line of it is no item refuses, naming each such line as ``RANKS:N is no item (`TEXT`): make it `- ID` or delete it, then run the command again``, a ranking, a card's closing and `flow doctor --fix` moving the ranks out of the records having dropped the line before, and `flow check` now names a line written directly under the kit's paragraph or in place of its title or paragraph, which it read as part of them.
- `flow touched` counts the cards re-ranked only where more than twenty are, `re-ranked only: N card(s), the ids under --json`, where it printed every id on one line; twenty or fewer are named as before and `reranked_only` under `--json` is unchanged.
- A split plan refuses an unknown key in every row: a header, an evidence, an `out` or an `in` row is refused on its line, ``the ROW row has no key "KEY"; its keys are …``, as a part row is, where such a row was read and the key ignored.

The `formal` plugin:

- The `formal` probe's pins step names the kit's `rev` as edited by hand, in the same words as the `research` plugin's.

## v0.17.1 — 2026-12-14

**Upgrading**: move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says and restart; nothing in a project changes.

The `research` plugin:

- The setup's log entry is the doctor's where the records step's `flow doctor --fix` added one: `research-init` step 9 takes that entry as the setup's, its heading becoming the setup's, its sentence and its list of classes going under `**Setup.**`, and the paragraphs it lacks added by hand, so the log no longer holds two entries of one day; `flow doctor --fix` says, where it adds its entry, that the entry is the session's own of that day, to be extended with its `**Decided alone.**` paragraph and the model line, and the `flow` skill's `project.md` and the page say so.
- A task due today is not past due: `flow check` warns of a due date and `flow state` names it from the day after it, where both did on the day itself; a block that waits on a date still ends on its day.
- `flow show ID` keeps to the budget where the statement fits alone and the print does not: the path, the front matter, the standing and the links are always printed, then the statement, whole where it fits with them and else cut at a line's end, then the dated notes the room left holds, newest first, none printed that does not fit, the newest one included, and one line counts the others, `[N dated note(s), DAY to DAY, not shown: flow show ID --all]` where none is shown; the one print that stands over the budget is where the parts always printed with the statement's first line are over it by themselves.
- `flow balance` reads a card by the measure `flow show` prints by: `Statement over the budget` lists the cards whose statement with the parts `flow show` always prints is over the budget, so `flow show` cuts the statement, and `Long history` those whose statement fits with them and whose notes `flow show` cuts alone; the headings, the line forms and the `--json` keys stay, and a line's statement length is the statement's own.

## v0.17.0 — 2026-12-14

**Upgrading**: this release moves each card's place on the ranked list out of the records into one file.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
Then run `/research:research-init`: its `records` step runs `flow doctor --fix`, which writes the ranks file, `RANKS.md` in the records directory unless `[paths] ranks` binds another, deletes the `rank` field from every card and re-renders the index; until it has run, `flow check` fails each card that holds the field.
`flow doctor` also notes three optional keys an older `flow.toml` lacks, `[paths] ranks`, `[read] budget` and `[reflow] abbreviations`; none is needed, the default standing where it is absent.
Stage the ranks file with the records, the index among them: the hook's check reads the staged tree, and where the ranks file is left out it fails the index as stale.
A script of the project's that reads a card's `rank` from its file reads the ranks file instead, a card's place being its line among the items; `flow find --json` and `flow show --json` give `rank` as before.
`flow rank ID N` prints `ranked ID (rank N) — Title` where it printed `changed ID (…) — Title`, and under `--json` its `changed` list holds only a question, whose `checked` date it writes, the cards placed and cleared being in `ranked` and `unranked`; a script of the project's that reads that line or that list reads the new ones.
A mint of an idea, a question or a task now takes `--body`, a file or `-` for text piped in, and is refused without one or with a blank one; a script of the project's that mints a card passes it.
`flow show ID` now prints within the read budget, 14,000 characters unless `[read] budget` in `flow.toml` sets another, and counts the dated notes it leaves out; `flow show ID --all` prints the card whole.
A dated note is a line that opens with the day, an em dash and a space (`YYYY-MM-DD —`), which every transition writes; a line written by hand that opens with a day in another form (`2026-03-02: …`, `2026-03-02 …`) is no longer a note but text of the statement or of the note above it, so a badge's evidence written so no longer names its tag, and `flow check` warns of it.
The built-in reflow no longer splits after a locator before a number (`p. 12`, `vol. 54`, `no. 7`) and never after a word listed under `[reflow] abbreviations` in `flow.toml` and `library.toml`; a project that bound a reflow module only for its abbreviations lists them there and unbinds the module, and a line the reflow split at such a place before stays split until it is joined by hand.

The `research` plugin:

- The `library` skill's body is cut to what a session reads each time: "Internal documents", "Claims" and "Reference entries of the project's documents" moved, each whole and word for word, to `references/documents.md`, and "Rules the check enforces" to `references/checks.md`, a short sentence staying in each part to say when to open the file.
- The `research-init` skill's body is cut to what a run that only moves a version reads: the probe's items and the upgrade section's steps moved, word for word, to `references/probe.md`, the bodies of steps 4, 5 and 6 to `references/first-setup.md` and the evidence forms' options to `references/forms.md`, a short sentence or a one-line step staying in each place to say when to open the file.
- The ranked list is one file, `[paths] ranks` (`<records>/RANKS.md` where none is bound), which `flow init` creates and writes into `flow.toml`: a title, a paragraph and one `- ID` a line in order, a card's rank its place among the items, counted from 1.
  No record holds a `rank`: one `flow rank ID 1 --insert` writes the file and no record, the closings take their card out of it, and every reader, `--json` and the index included, answers the same ranks.
- `flow rank ID N` on a question still writes its `checked` date, the one record a ranking writes; it prints `ranked ID (rank N) — Title` as `--insert` and `--set` do, and `flow rank ID --clear` prints `unranked ID (was N) — Title` and writes nothing; under `--json` the placed cards are `records`, and `ranked` and `unranked` answer every form of the command.
- `flow check` fails a record that holds `rank` as an unknown field of an older model, and V14 reads the ranks file: an item that is no record, a closed card, a card that is no idea, question or task, a card named twice, and a line that is no item, each by its words; "ranks are not 1..n" and "rank N on A, B" are gone, a place being a position.
- `flow doctor --fix` moves a card's `rank` into the ranks file (the class `rank-file`), the open cards in the order of their numbers and then of their ids, a rank that is no whole number last, and deletes the field of every record that holds it, `rank: null` included; where the file holds items already it wins and the fields are only deleted; the class `field` no longer adds `rank`.
- `flow touched` and `flow state --check` ask the log to name no card for a ranking, which changes no record; against a commit made before the file, a record whose only change is its rank or the loss of that field is still left out of the list (`re-ranked only`), so the commit that migrates a tree asks for no entry; `flow report` reads each card's rank at the base from the base's ranks file, or from its records where it has none.
- The built-in reflow, of `flow.py` and `library.py` alike, no longer splits after a locator before a number: `p.`, `pp.`, `vol.`, `no.`, `eq.`, `eqs.`, `ch.`, `sec.`, `secs.`, `fig.` and `figs.`, in any case, where the first character after the space is a digit (`on p. 12 of`, `vol. 54, no. 7`); a single capital such as the matrix `P.` still ends a sentence, and `The answer is no. Then it holds.` is split as before.
- A project lists its own abbreviations under `[reflow] abbreviations` in `flow.toml` (and `library.toml` for the library's cards), each as spelled and without its last full stop (`"Phys"`, `"Rev"`, `"e.g"`), and the built-in reflow never splits after one, so a journal's abbreviated name no longer needs a bound reflow module; an entry that is not letters with a full stop only inside it, or a value that is no list, is refused when the file is read, nothing written; `flow init` and `library init` write the key commented, `flow doctor` notes it where a `flow.toml` lacks it, and a check's coverage line reads `reflow via built-in with N abbreviation(s) of the project's` where the list is used; a bound reflow module that exists still wins.
- The setup's probe expands a Makefile's simple variables (`NAME = value`, `:=`, `::=`, `?=`, `+=`, also after `export` or `override` and over a backslash-continued line, read as `$(NAME)` or `${NAME}`) before it reads the `check` target's recipe and its prerequisites', so `HOOK = prek run --all-files` with `@$(HOOK) flow-check` reads as running the hooks; where the recipes hold none and still a variable the probe does not expand, the item says so and names it, instead of reading the target as having no such check.
- `flow split ID --plan FILE` and `flow split ID --from FILE` split a card of any kind, an open idea, question, task, goal or direction or a standing finding, as every project-level operation does: the read writes the plan as JSON rows alone (`-` for the standard output), a header, two part rows to fill, a row for each evidence item, for each link the card holds and for each link that names it, every `to` empty, and the command applies the plan or refuses it whole, each refusal naming its row by its line and nothing written.
  The agent fills the plan, a part row able to name a card that exists in place of a new one, and every link that names the card is a row decided: moved to the parts its `to` names, or kept on the card with `"whole"`.
  The apply mints the parts as the card's kind with `source: split from ID`, rewrites each record whose link moved (a closed or removed one too, an idea's `consumed_by` following the reference), leaves the card standing over its parts (a finding as their composite, a question and a task blocked on them under the reason `split into its parts`, the others by the parts' references) with a dated note, prints the parts, the card and one line of counts with no notice of referrers, and reverts the whole split on a new markdownlint violation.
  It closes nothing: the skill's new `references/balance.md` has the criterion for a split and what a split leaves.
- An idea, a question and a task are minted with their body, which the title and the summary are derived from: `flow idea`, `flow question` and `flow task` are refused with no `--body` and with a blank one (``an idea is minted with its body, --body FILE or --body - with the text piped in: the body is written first, and the title and the summary are derived from it``), and so is a part of those kinds in a `flow split` plan, the refusal naming its line; a finding, a goal and a direction mint as before, and no check reads a card that exists for its body.
  Every example of the skills and the pages that mints one of the three kinds carries `--body FILE`, and so do the hints the script prints for minting them.
- `flow restate ID --body FILE [--note "why"]` replaces the statement of a live record, the body before its first dated note, with FILE's text, reflowed and linted as any write of a body is, and appends one dated note that keeps what it read (`DAY — restated; it read:` and the old text, or `DAY — restated; it had no statement`, the `--note` words after the semicolon); it takes an open card, a standing finding, an open goal or direction, sets a question's `checked` to today, leaves a finding's `crosscheck`, and refuses a closed record, an empty file, a text with a line that opens as a dated note, and a text equal to the statement.
  A dated note is a line that opens with the day, a dash and a space (`YYYY-MM-DD —`), which every transition writes; a line that opens with a day and words ("2026-03-02 is the deadline") is the text's own, in a statement, in the reports and in the badge's warning alike.
- `[read] budget` in `flow.toml`, a whole number of characters of 2000 or more (14000 where the key is absent, which `flow init` now writes with its comment), is the bound that `flow state`, `flow show` and `flow about` keep to, their `--budget` defaulting to it; `flow doctor` notes the key where a `flow.toml` lacks it.
- `flow show ID` keeps to the budget: where the whole print is over it, the path, the front matter and the statement are kept, one line (`[N earlier note(s), DAY to DAY, not shown: flow show ID --all]`) stands for the dated notes left out, the newest notes that fit follow, the newest one always, and then the standing and the links, the back-references as one line a field where they are over twenty; a statement over the budget alone is cut at a line's end, saying how many characters it goes on.
  `--all` prints the whole file as before, `--budget N` takes another bound, and `--json` is whole.
- `flow about` spends its budget nearest first: every record one link away is shown before any two away, within a distance in the order of its sections and then by id, so the budget cuts the farthest records and no longer the last section; the print keeps its sections and its closing lines.
- `flow find --words "W W …"` ranks the records that hold the words, split on spaces and matched without case as parts of words, by the narrowest place that holds all of them (`title`, `summary` with the title and the tags, `body`, else `some`), the live records before the closed in a class, then by the words the title holds and the newest; each row ends `— in: title`, `summary`, `body` or `K of M words`, a `body` row has a line of the file that holds a word, and a closing line counts the classes.
  It prints the first twenty, `--top N` another number, goes with every other filter of `flow find` and is refused with `--by-value`; under `--json` each record carries `match` (`in`, `words`, `line`) and `found` the counts; `--grep` is as it was.
- `flow tags --counts` prints one line a tag, `tag (N)`, the most held first, then how many tags are in use, how many one record holds and how many records are untagged.
  A mint's `--tag T`, `flow tag ID +T` and a part of `flow split` that write a tag no other record holds print after their lines ``tag T is new: no other record holds it (`flow tags --counts` lists the tags in use)``, nothing refused, and under `--json` the key `new_tags`.
- `flow balance [--top N]` reads the records and writes nothing: under headings of its own, the open cards and the standing findings whose statement is over `[read] budget`, those whose history is long, the cards returned most, the records named most, each open goal and direction with the questions that serve it and the findings within two links, three counts of loose records (ids under `--json`), the tags and the files a session reads whole; it is a list of signals and refuses nothing.
  `flow pages` gives the dashboard a page for it, `/flow/balance`; the `flow` skill's `references/balance.md` gains "The signals" and "Re-balancing a project", and `whatsnext` reads the balance with its inventory.
- The `method` skill's body is cut to what a session reads each time: "Review", "Terminology" and "Documents" moved, each whole and word for word, to `references/documents.md`, and "Before pricing a target", "Changing the target honestly" and "With a prover" to `references/targets.md`, a table at the end of `SKILL.md`, "Where the rest is", saying which file to open for which work; the sentences of other skills that name a moved part name its file after it.
- The `flow` skill no longer restates what the script's own message says: nine sentences are gone or shortened, on what a refused write reports (nothing written, the id not taken, the fix for MD032 and MD033), a title, a summary and a due date out of bounds, a value outside `[card] values`, a `--reason` that is the placeholder, the question `flow check` fails after its finding is removed, a block that would never hold, the refusals `flow ref` and `flow serves` share with `flow tag`, and the bullets of "Invariants the validator enforces", which are now one sentence saying that each failure carries its code, says what failed and names the command that mends it.

The documentation:

- The titles of the two plugins' READMEs, of the three `formal` skills and of the three `formal` pages now say what each is in a stranger's words, and each of them but the page of `formal-init` opens with a sentence that stands alone; the bold line of `README.md` names the two plugins, and the project card's `summary` names them and what they are for.

The repository:

- `tests/run.py` reads each skill's `SKILL.md` and every file under its `references/` together for the subcommands and flags a skill names, and checks for every skill with a `references/` directory that each file in it is named in its `SKILL.md`, as it did for the `flow` skill alone.
- `tests/run.py` holds `INSTRUCTION_FILES`, the five instruction-file names `flow balance` reads, equal in `flow.py` and `setup.py`.

## v0.16.2 — 2026-12-13

**Upgrading**: a release that migrates no record.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
`/research:research-init` now writes its own entry in the log before its commit, so `flow state --check` asks for that entry's Freeze paragraph until the next freeze.
A script of the project's that reads a finding's `value` reads a cleared one as an absent key, no longer as `null`.

The `research` plugin:

- Opening `/components` asks again each component that did not answer its manifest, and mounts one that now answers, its workspace in the header and its mount served; one that still fails shows its latest reason, and no other request asks again.
- The hook lets `flow check`, `flow doctor` without `--fix` and `flow init --print-instructions` pass with no marker and no refusal spent, told by the subcommand; every other flow command is refused once as before.
- The `research-init` skill writes the setup's own entry in the log where one is bound, `flow state --check` then naming the Freeze paragraph until the next freeze, and loads the `flow` skill before its first flow command the hook does not let pass.
- `flow report` writes a title's backslashes right before a pipe doubled, so a title that holds `\|` stays one cell of a table and reads back as the title.
- `flow report freeze` takes the base from the right entry where two entries of one day share a heading and each holds a Freeze paragraph: an entry is told by its heading and its place among the entries of that heading counted from the bottom, and the base is the commit in which that entry first held the paragraph, no longer the first freeze's.
- `flow forms --offered FORM` (repeatable) adds each FORM to `[evidence] offered` in place, as `flow doctor --fix` writes it, and prints the forms; it is refused, exit 2 and nothing written, for a form the flow does not know, one already there, an `offered` that is absent, commented out or one the doctor cannot write, and with `--drop` or `--plan`; under `--json` the key `offered_added` lists the forms written.
- `flow doctor --fix` and `flow forms --offered` extend an `offered` list that ends in a comma without doubling it, which left a `flow.toml` that did not parse.
- The setup's probe reads, for a form in neither `forms` nor `offered`, "put FORM alone to the person, in one question, then run `flow forms --offered FORM` whatever the answer", where the doctor can write the key; the `research-init` skill and its page say the same.
- `flow set F value none` on a finding removes the `value` key, as `exception none` does, in `flow set --from` too; on an idea, a question or a task `value: null` stays.

The `formal` plugin:

- The `formal` probe's proposal `prover language server` prints the `uvx` line only where `uv` is on PATH, else `pip install lean-lsp-mcp` and a `.mcp.json` that runs `lean-lsp-mcp`.

## v0.16.1 — 2026-12-13

**Upgrading**: a release that migrates no record.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, and restart.
A script of the project's that reads `flow report freeze --json` finds the kind `evidence changed` of `finding_groups` under two names, `evidence added or swapped` and `evidence retired`.
The setup's probe names a missing tool with its own page and no installer's command, and its environment no longer holds the item `installers`.

The `research` plugin:

- `flow report freeze` reads a question shown impossible by a finding as ``shown impossible by `finding-0001` `` and a finding removed with a reason as the reason's first sentence, in place of a place for the agent's words; `clause: null` under `--json` no longer stands for either.
- `flow report freeze` tells a finding's evidence added or swapped from one retired: `finding_groups` holds the kinds `evidence added or swapped` and `evidence retired` in the place of `evidence changed`, a finding under the first where it holds an item it lacked at the base, else under the second, and a list that differs in order alone under neither; the clause of a finding that holds an item it lacked and no new note names reads ``evidence `statistical:probes/e.py` added``, joined by a semicolon to what the clause already says; the `freeze` skill says that a row that reads only a retire owes no second read.
- `flow doctor --fix` does not carry its own sentence forward: where the log held no State paragraph, the next entry it writes opens with its own line and the sentence "The log held no State paragraph to carry forward." again, and not with the first entry's paragraph and "carried forward unchanged".
- `flow init --print-instructions` adds, where the log is bound, the sentence "What else an entry carries, a `**Decided alone.**` paragraph, a line naming the model and the plugin's version, and at a freeze the `**Freeze.**` paragraph, the `flow` and `freeze` skills say; the project's own rules for its log add to them and replace none."
- `/components` names a component whose command fails by its exit code: `COMMAND pages: exited 3: it broke` with the last line of its standard error, `COMMAND pages: exited 3` where that is empty, and `COMMAND pages: printed no JSON object` where it exits 0; a command that prints a JSON object and exits non-zero is taken as its answer, as `flow check` does.
- The dashboard's header marks the page alone in bold: the current workspace shows in the text colour and the other workspaces muted, and a card's id carries itself as its `title`, so a long `formal:PATH#NAME` id shows whole on hover.
- The setup's probe names a missing tool with its own page and no installer's command, the environment no longer holds the item `installers`, and the `research-init` skill says the way to install is this machine's, picked with the person; the Install page names `prek` and `pre-commit` by their pages.

## v0.16.0 — 2026-12-12

**Upgrading**: a release that migrates no record.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
Where the `formal` plugin is set up, run `/formal:formal-init` once: it re-reads the prover's instructions against the template, which gained a sentence on what the prover leaves alone.
Where a project's instructions name a part of the `flow` skill by its heading, check the name: six parts moved to files under the skill's `references/`.
`flow state --check` reads the log more strictly: a record changed after the commit of the log's newest committed entry is named by a line the log gained since, and no longer by that entry.

The `research` plugin:

- `library type` also corrects `--kind`, checked as a registration checks it, and the identifiers `--doi`, `--arxiv`, `--openalex`, `--zbmath`, `--isbn` and `--url`, each normalized and refused where another card holds it; each is marked in `metadata.typed`, and a corrected identifier clears `verified` and says to run `library verify KEY`.
- `library resolve --register` refuses a kind the project holds as internal, the resolver's type `report` among them, which `library check` failed under L17 once the card was written, and says to give `--kind` with the work's kind.
- `flow state` prints one line, `INBOX.md: the inbox is empty`, where the inbox holds no item, as `flow report whatsnext` prints `Inbox: empty`.
- `flow state` prints, after the Freeze paragraph's line, `git: N uncommitted path(s), M of them record(s)` where the tree holds uncommitted paths, adding that they came after the freeze where the log's top entry is a frozen one; the `freeze` skill says that files an earlier session left are adopted by the session that finds them.
- A record changed after the commit of the log's newest committed entry is named by what the log gained since that commit, an entry added or the committed one extended, and no longer by that entry itself: `flow state --check`, `flow touched` and `flow touched --since` read it so, and the failure line says that the committed entry describes the record as it stood then.
- `flow report freeze` lists, in a section `Files changed outside the records`, the files changed since the base that are no record, index or log, each with its lines added and removed, twenty at most and then a count; under `--json` the key `files` lists all of them.
- `flow state --check` notes, and fails nothing, where no git remote is configured, the key `remote` giving it under `--json`; the setup's probe gains the recommended item `git remote`.
- `flow report whatsnext` says in a `Compared with` line which commit it compared with, and where the log holds an entry no commit has from an earlier day, or more than one, that the statuses include what those sessions changed (`base_note`, `uncommitted_entries` under `--json`).
- A transition that renumbers more than three cards by the same step prints one line, `re-ranked 29 cards, ranks 2…30, each up by 1`, in place of one for each, `--json` keeping every move; the `flow` skill says that a transition's output is never piped inside a chain joined by `&&`, since a pipe hides a refusal's exit code and may cut a mint's notes.
- The `flow` skill says that a question whose remaining step is a task handed to another session is blocked on that task, not held beside it, and that a task drawn into the slot of the question blocked on it is no deviation; the `whatsnext` skill says that the question stands in its deck until the landing.
- The `flow` and `method` skills say that a question whose cases together are its answer stays open, blocked on a question minted for each case still undecided, and that a question's criterion is never narrowed in place so that a finding can answer it.
- The `whatsnext` skill writes no log entry where a ranking wrote nothing, and says that an entry for a run that wrote something over standing ranks gives the earlier refresh's date.
- The `whatsnext` skill asks to load the `method` skill beside `flow`, since its steps apply that skill's test.
- The `flow` skill says that an entry and a note are dated the day they are written, and says where the work was the day before.
- The `flow` skill's body is a quarter of its size: six parts moved, each whole and word for word, to files under `references/`, `mints.md`, `closings.md`, `evidence.md`, `fields.md`, `log.md` and `project.md`, which a part of the body, "The commands and where the rest is", says when to open; the `whatsnext`, `method` and `research-init` skills and the `flow` and `research-init` pages name the file with each part they name.

The `formal` plugin:

- `formal readback` shows a helper declared under a definition's `where` clause (at column 0 or indented) or by a `let rec` with the definition it is declared in, a line under the definition's heading saying ``Declared inside it: `P.h` ``, in place of listing it under "Used, with no source line of their own"; the match is on the source's text, a heuristic, and a helper of a proof is still listed.
- The read-back cuts a statement at its proof's `:=` past a `letI` or a `haveI` of the statement, as past a `let` or a `have`.
- The `prover` agent, in each of its five copies, the handoff skill and the workspace instructions' template say that the prover restores, reverts, stashes, resets, checks out and deletes nothing outside its write scope or that it did not write, a record the root session modified among it; `/formal:formal-init` re-reads the instructions against the template.
- The `handoff` skill blocks a held question on the prover's task it mints (`flow block Q --on T`) and draws the task into the slot the question left, so the draw takes no slot the hand did not have and the person is not asked about the hand; the landing closes the task and the next refill draws the question back.

## v0.15.3 — 2026-12-07

**Upgrading**: a release that asks no step of a project, and changes what the probe prints.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.

The `research` plugin:

- `research-init`'s step 9 and its page say when `flow state --check` fails after the setup's commit and when it passes (the log's newest entry of today, with its Freeze paragraph and every record changed since named), and that the `flow` skill is loaded before step 1, step 5's `flow init --print-instructions` being a flow command too.
- The probe's `setup` step names what moves `[kit] release`, the verify step by its number, in place of a line that sends the agent back to the skill it runs from, and its `instructions` commands name step 5 of the setup alone.
- The probe's `pins at one tag` row prints `PENDING` in place of `MISSING` where the pins differ, the word its upgrade section uses for it.
- Where `flow doctor --fix` cannot write `[evidence] offered` (the key over several lines or no list, no `[evidence]` table or no `forms` line in it, mixed line ends), the probe's `forms` command says what to add to `flow.toml` by hand and names no doctor.
- The Freeze paragraph is read with its day on the line after the label too, `**Freeze.**` alone on its line as a project's own reflow module may leave it, by `flow state --check`, `flow report freeze` and `flow log add --freeze`; the `flow` page and skill say that a bound reflow module keeps a short bold label opening a paragraph with the sentence after it.
- A `--reason` of exactly `REASON`, the placeholder of the printed `flow reopen Q --reason "REASON"` and `flow remove Q --reason "REASON"`, is refused with exit 2.

The `formal` plugin:

- The probe's `pins at one tag` row prints `PENDING` in place of `MISSING` where the pins differ, as the `research` plugin's does.

## v0.15.2 — 2026-12-06

**Upgrading**: a release that asks one step of a project that accepts a form of its own, and changes what the setup and two reports print.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
A project that accepts a form of its own (a word it keeps in `[evidence] forms` beside the five the kit ships) runs `flow doctor --fix`, which adds it to `[evidence] offered`.

The `research` plugin:

- The setup's `forms` step knows the forms the flow knows, the five shipped, each bound under `[evidence.resolvers]` and each of the project's `[evidence] forms`, and its line names the forms missing from `[evidence] offered` in two groups: those in `forms`, which the person accepted, and those in neither list.
  The skill and its page add the first to `offered` with no question and put the second alone to the person; a key commented out is a decline, and the step is ok.
- `flow doctor --fix` writes `[evidence] offered` where the key is absent, after `forms` and with the comment `flow init` writes, with every form the flow knows, and adds to a key that stands the forms of `forms` it lacks and no other; a key commented out is a decline and is left, a second run changes nothing, and where it cannot write the key (it stands over several lines, or `[evidence]` has no `forms` line) it says so and what to add by hand.
  `flow doctor` notes both cases without `--fix`.
- The comment `flow init` writes above `offered`, the `research-init` skill's sentence on the plan, and the `flow` page say what the key means: it records the forms put to the person and accepts nothing, `forms` alone deciding what a finding may rest on.
- `flow report freeze` adds a line after `Compared with` where no Freeze paragraph is committed yet: the base is the log's newest committed entry until one is, which the next freeze writes; `--json` carries it as `base_note`.
- `research-init`'s step 9 and its page say that the setup writes no log entry, so `flow state --check` fails until the next freeze, whose entry says what the setup moved.

The `formal` plugin:

- The probe prints the kit's changelog at its raw address (`raw.githubusercontent.com`), the file an agent's fetch reads, in place of the page GitHub draws; the `research` plugin's probe does the same.

## v0.15.1 — 2026-12-06

**Upgrading**: a release that asks no step of a project, and changes one thing it may see: where a `dashboard.toml` component opened at `/`, `Research` now opens there, and the project's own workspace stands beside it in the header.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.

The `research` plugin:

- The dashboard mounts the kit's own components first, those beside its skill and a sibling plugin's such as the formal plugin's, then a `--component` and the `[[component]]` tables of `dashboard.toml`, then the project's `[[page]]` pages.
  A `[[component]]` that names a component the kit already has replaces it and stands in its place; `/` opens `Research` wherever the flow or the library is mounted, and the header lists it first.
- The page listing the components is at `/components`, a path no component's mount may take; a manifest that asks for it, or for a path under it, is not mounted and the page says why.
  The header links to it, `Problems`, after the navigation, only while a component reports a problem: a manifest's `problems`, a manifest of a newer protocol, or a component that did not answer its manifest; with no problem the header is as it was.
- A component that does not answer `--json pages` with a manifest no longer stops the dashboard from starting: it is left out, the others are mounted, and the page listing the components names it with the reason; the dashboard refuses only where no component answers.
- The three screenshots of the README and the pages, the table, a record and the library's card, are retaken with the header's workspace link.

## v0.15.0 — 2026-12-05

**Upgrading**: a release that asks one step of a project already set up, and whose freeze writes a new paragraph.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
A project runs `/research:research-init`, which writes `[evidence] offered`.
A project's next freeze writes the Freeze paragraph (`flow log add FILE --freeze`, or by hand for an entry extended at the freeze), and until one is committed `flow report freeze` compares as before.

The `research` plugin:

- `research-init` asks the restart only where a plugin or the marketplace moves: the pins step closes with "restart the session, then read the pins again" where a step before it moves a plugin, installs one, or adds, updates or re-points the marketplace, and with "read the pins again" where the hooks' `rev` or the local hooks alone change.
- The line on the formal plugin says to run `formal probe`, and `/formal:formal-init` only where that probe proposes something.
- The probe's item `tracked files naming the kit's scripts` lists, by path and line, each line of the tracked shell, make, Python and `#!` files that holds `scripts/` and the name of a script of the kit; it is a text search that proposes nothing and fails nothing, sees no path built from parts, and says it did not look where git is not there.
- The probe's upgrade step `forms` is pending where a form the flow knows, the five it ships and each bound under `[evidence.resolvers]`, is not in `[evidence] offered` of `flow.toml`, or where the key is absent.
  The skill puts every form to the person at a first setup; at a later run it asks nothing where every known form is offered and states `[evidence] forms` as it stands, puts a form alone, in one question, where it is known and not offered, and writes the key with every form known and asks nothing where it is absent.
  Wherever it states or asks the forms it shows what `flow forms` prints; "all five are offered in every project" is gone.
- `research-init` asks for `### Reviews` where the probe's `instructions` step says so, the project having documents with a References section, in its steps 2 and 5.
- The setup's commit is `research-kit vA to vB` where the setup moved `[kit] release`, the two tags as the probe printed them, and `research-kit set up` otherwise, a first setup included.
- The skill's `pins` item and the page say that the **Upgrading** paragraphs are in the changelog online and in no plugin, by decision until the kit's v1.0, and that the agent reads those of the releases in the range at the URL the probe prints and decides from the project's tree which steps apply.
- `[evidence] offered`, an optional list in `flow.toml`, holds the forms put to the person; `flow init` writes it with the forms it writes in `forms`, `flow check` fails an entry that is no form the flow knows (V6, no record named), and nothing else reads it but `flow forms`.
  `flow doctor` notes its absence as it notes any key the current init writes.
- `flow forms` is a read that writes no record: one line a form, the forms the flow knows first and then any other form an item of a standing finding carries, with whether it is in `forms`, whether it is in `offered`, how many standing findings carry an item of it, how many of those would keep an item of another accepted form were its items gone, and how many would be left with none.
  For a form outside `forms` the counts are of the findings that carry it under an exception; under `--json` the key `forms`.
- `flow forms --drop FORM`, repeatable, reads the same for those forms dropped together and lists the findings in two groups: those that keep an item of an accepted form, each with the items that would go, and those left with none, each with the question it answers and what that question serves, as `flow find --signals` reads them.
  `--plan FILE` with `--drop` (`-` for the standard output) writes the first group as rows for `flow evidence --retire-from`, the reason reading `the form FORM is no longer accepted`, and writes no row for the second group.
  `--drop` of a form that is not in `forms` is refused, and so is `--plan` without `--drop`; under `--json` the keys `drop`, `kept`, `left` and `plan`.
- The `flow` skill has a part on a project-level operation: the script applies no rule across the project in one command, a read computes the plan as a file of rows, the agent reads and edits it, the person sees it where the change is theirs to rule, and the all-or-none bulk command applies it.
  For a dropped form it gives the order: `flow forms --drop F --plan FILE`, each row read before it is applied, the second group put to the person with its questions, `flow evidence --retire-from FILE`, then the form leaves `[evidence] forms`.
- The `flow` skill and its pages say an idea is a thought not yet formed, the early stage of anything: it may become any other card, several of them, or a decision of the project's outside the research, and may stay an idea; "not yet a question" and "one thing, not a basket of several" are gone, a card is better small and an idea that holds several things is split where that makes sense, and an idea that became a decision and produced no card is removed with that as its reason.
- A question's title is never "whether to do X", which states a decision; the tests that tell a question from a task add the form, among `[evidence] forms`, that the answering finding's evidence would take (where none could, it is no question in this project, said again where a question is minted), and a "whether to do X" card is restated as what doing X would show, or is an idea where nothing is left to find out.
- A decision with many tasks behind it is its design task and the tasks that reference it, with no question minted to group them; a question whose task in `answered_by` left no claim a machine or a source could check was work, and is reopened and removed.
- V25's message and `flow remove`'s print name the third way for a question a removed finding answered: reopen it, answer it again with a finding that stands, or, where it never was a question, reopen it and remove it with that reason, the two commands printed (`--json` carries the second as `remove` in each item of `orphaned`).
- The skill hook's refusal says that nothing of the command ran, the other commands chained with the flow command among them.
- The doctor's note on an optional key says how it is declined: a key kept commented in its table of `flow.toml`, as `flow init` writes it, is not noted again.
- The freeze's mark is a paragraph of the freeze's log entry opening `**Freeze.**` and the day, `**Freeze.** 2026-03-02.`.
  `flow log add FILE --freeze` adds it with today's date at the entry's end where FILE holds none; an entry extended by hand takes it by hand.
  `flow state --check` fails where the log's top entry is dated today and holds no Freeze paragraph, with the line to add, and reads the log alone, with no git.
  `flow state` prints the day of the newest Freeze paragraph, the log's entries read first and its archive files after them, or that the log holds none, on a line of its own after its first line.
- The default base of `flow report freeze` is the previous freeze: the commit in which the newest committed Freeze paragraph first appeared, read from the history of the log and its archive files and not from the tree.
  A Freeze paragraph in the tree and in no commit is this freeze's own, so an entry committed in the session without it and extended with it at the freeze leaves the base at the freeze before.
  Where no committed entry holds one, the base is the commit of the log's newest committed entry; the `Compared with` line says `the freeze of DATE` or `the commit of the log's entry of DATE, no freeze being marked yet`.
  `flow touched` and `flow state --check` keep their base, and `--since` stays a flag of the report.
- The `freeze` skill's step 1 says the entry closes with the Freeze paragraph and how it is added; its step 5 no longer sends a session that committed since the last freeze to `--since`.
- A card with two transitions since the base reads the last one's clause in `flow report freeze`: a question reopened and then removed reads the removal's reason, one reopened and then parked the park's, a card returned and drawn again the draw, not the earlier note.
- The dashboard's component protocol is numbered and carries its faces in the manifests.
  A manifest carries `"protocol": 1`, a manifest without it read as 1; a route whose view the dashboard does not know is rendered as `lines`, and a manifest of a higher number is mounted, with a line on the components' page saying its number is newer.
- A manifest declares its faces under `faces`, each `{"word", "sign", "colour"}` with a sign and a colour named from a palette the dashboard owns: twelve colours (`violet`, `blue`, `teal`, `brick`, `ink`, `bronze`, `slate`, `indigo`, `green`, `magenta`, `orchid`, `wine`) and twelve signs (`bulb`, `query`, `check`, `gem`, `flag`, `compass`, `book`, `star`, `bolt`, `eye`, `bubble`, `flask`), listed with their looks in `references/protocol.md`.
  The dashboard holds no kind any more: the seven faces of the flow and the library are declared by their manifests and render as they did, the selftest holding the card's HTML of each of the seven; a face, a sign or a colour the dashboard does not know is the neutral grey face with no sign.
- The items of a `refs` section are `{"id", "title", "type"}`, `flow show` adding `type` to its links and back-references under `--json` (and `flow find --signals` to its `answers` and `serves`); the small card's band takes the face `card.faces` gives that type, and an item with no type, whatever its id opens with, the neutral band.
- A manifest may name a `workspace`; the flow and the library are `Research`, and a component without the key is a workspace of its own under its title.
  The header carries the workspaces as plain links, the current one marked, with the navigation under it showing that workspace's entries alone; `/` opens the first workspace, and the `links` patterns work across workspaces.
  `dashboard --list` prints each component's workspace.
- A project adds pages of its own with `[[page]]` tables in `dashboard.toml`: a `title`, a `path`, a `view` of the protocol's seven, and one of `run`, a command list started without a shell at the project root whose standard output is the JSON answer, and `file`, a JSON file under the project root; the view's other keys are written in the same table, and an optional `workspace` names the page's workspace, `Project` otherwise.
  The dashboard answers them as a component of its own, `dashboard.py --json pages` and `dashboard.py --json page PATH`, one component a workspace at `/pages` or `/pages-<workspace>`, mounted like any other.
  A command that exits non-zero, runs past 30 seconds or prints no JSON object, and a file that is absent or outside the root, show as the page's problem; a bad entry is named by `dashboard --list` and on the components' page, with the other pages served, and `--list` shows every page with its command or file.
  A manifest may carry `problems`, a list of sentences for the components' page.
- The `formal` plugin's component is mounted where its plugin stands beside this one and `formal.toml` is at the project root: a workspace `Formal` with the modules, a module's declarations, a declaration and the check, a `formal:Path.lean#name` in a page linking to the declaration.

The `formal` plugin:

- `formal probe`'s pins step closes as the research setup's does: with the restart where a plugin or the marketplace moves, and with "read the pins again" where the hooks alone change.
- `formal modules [MODULE] [--grep WORDS]` and `formal decl NAME` print the manifests' modules and one declaration (its kind, axiom flag, named conditions, instance classes, what it uses and what uses it), and `formal check --json` prints `problems`, `warnings` and `coverage`; `formal --json pages` answers the page manifest of the formal component the dashboard mounts, with a `component.toml` in the `land` skill.

## v0.14.1 — 2026-12-05

**Upgrading**: a release that asks one step of a project that dropped `-layout` at v0.14.0, and one of a project where a question was answered by a finding since removed.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
A project that dropped `-layout` from `text_command` at v0.14.0 runs `library check` again, the first run deriving every copy's text anew, and re-quotes the extracts that fail; the v0.14.0 run proved nothing, the kept text having stayed what the layout rendering made it.
A project with findings runs `flow check` and, for each question it names (V25, answered by a removed finding), reopens it with `flow reopen Q --reason R`, or answers it again with a finding that stands.

The `research` plugin:

- The library's kept text follows the bound text command.
  The store records beside each copy's `units.json` the copy's form and, for a PDF, the command that made the text; a read derives a PDF's text again where the record is absent or names another command, and a copy of another form (a TeX source) again where the record is absent alone.
  A store written before this release is derived once at its first read, and a changed `[copy] text_command` once more; every reader of the text goes through that one gate, and a read rewrites no card.
  `library check` reads every kept copy, prints `kept text: derived again for N copies` where it derived any, and carries the count under `--json` as `coverage.text_rederived`.
- `research-init` says, each once and in its step, that the session loads the `flow` skill before the first flow command of the procedure; that an index re-rendered by an upgrade step is staged before the hooks run over all files; that, where records the setup did not write sit uncommitted, the index committed with the setup is rendered from the committed records by the `freeze` skill's detached-worktree recipe; and that a part of the evidence-forms question left unanswered leaves the forms as `flow.toml` has them.
- The skill hook lets a flow command that only asks for help (`-h` or `--help` among its arguments) through before the `flow` skill is loaded; a script named through a shell variable is still not seen.
- The `dashboard` skill, its page and its `--help` say that the agent starts the dashboard, by the skill's path, and that no other start is offered.
- `flow report freeze`'s clause for a record new since the base is `minted`, whatever notes it carries: a finding minted and then read by `flow crosscheck` in one session no longer reads the reader's words, cut at the colon, on every row.
- `flow report freeze` groups the findings that stood at the base and changed where they are more than ten: one row a kind of change (`evidence changed`, `exception set`, `exception removed`, `crosscheck written`, `crosscheck cleared`, `title or summary changed`, `value changed`, `removed`, `other`), the card's cell `N findings`, and a line saying `flow report freeze --all` lists each.
  A finding new since the base stays a row of its own; `--all` prints every finding's row, and under `--json` the rows are always all there and the key `finding_groups` carries each kind with its `count` and `ids`.
- The `freeze` skill's checks step says that a session which committed since the last freeze runs the report with `--since` the commit before its first, the `Compared with` line showing the base; the default base is unchanged.
  Its report step says an item of the checklist that needs its own words keeps its line, and the checklist's last line of the frame reads `AGENT: the clean items may share one line`.
- `flow evidence --retire-from FILE` (`-` for the standard input) retires many items in one run, one JSON object a line, `{"id", "old", "reason"}`.
  Each row is checked as `--retire OLD --reason R` checks it over the items the earlier rows left, a row that would leave a finding no evidence is a bad row, and one bad row refuses the run with every bad row reported by its number, id and reason.
  It writes as `--replace-from` does: one dated note a finding naming each retired item with its reason, one markdownlint run before and one after, the whole run undone where a write or the lint fails, the index rebuilt once; the exception and the crosscheck are removed as the single retire removes them.
  Under `--json` the keys `written`, `retired`, `refused`, `changed`, `exceptions_removed` and `crosschecks_cleared`.
- The `flow` skill's "Evidence and trust" says that the forms and the project's settings carry the level of confidence in the findings and in the project, that an evidence item is what supports a finding, that an item which only points to a record, a document or a work of the project's own is no evidence (a record goes to `references`, anything else to the body), and that a finding citing the project's own text beside its machine-checked evidence is a circular reference.
  "Documents compiled from findings" says a table row is tied by the label closing its line, a `stated:DOC#ROW` item tying one only where the project accepts `stated`, and no tie being inferred from shared declarations.
- The `freeze` skill's second reader takes the findings the session minted and the standing ones whose title or summary the session changed or whose evidence gained or swapped an item; a change that only retires an item or sets an exception owes no read, and the findings `flow find --crosscheck owed` lists from before the session are a backlog, read when the person asks.
- `flow find --crosscheck owed` counts `formal` as machine-checked only where the formal resolver is bound or found and not switched off, and a form bound under `[evidence.resolvers]`: in a project with `formal = []`, a finding resting on `formal` is owed.
- `flow check` fails a question in the state `answered` whose `answered_by` names a removed finding (V25), with the command that reopens it, where it said nothing.
  `flow remove` of a finding that answers a question prints that question and the command, `flow reopen Q --reason R`, refuses nothing, and carries the key `orphaned` under `--json`.
- `flow doctor --fix`'s log entry carries the previous entry's State paragraph forward unchanged and says in a line of its own what it fixed, so `flow state` shows the State a cold session trusts and not a pointer to the entry below.

The `formal` plugin:

- `formal probe`'s proposals `generator of DIR` and `manifest of DIR` print the commands `formal.toml` binds in `[manifest] generate`, as bound, and the default ones only where none is bound.

## v0.14.0 — 2026-12-05

**Upgrading**: a release that asks one step of every project with findings, one where the library's text command carries the layout flag, and one where the `formal` plugin is set up.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
A project whose `library.toml` binds `text_command` with `-layout` drops the flag, runs `library check` and re-quotes the extracts that fail; an extract that anchored only in the layout rendering, a quotation across a table's cells for one, fails then.
Where the `formal` plugin is set up, copy the `land` skill's `scripts/DeclManifest.lean` over the workspace's and regenerate the manifests, minutes on a current build, so that the manifests carry the `axiom` rows and `formal handback` marks a new axiom.
A project with findings runs `flow index` once, which re-orders the index's findings by value.
A project's own script that reads the first line of `flow state` finds it ending with `; flow script vX.Y.Z`, the parameters before it as they were.

The `research` plugin:

- `library check`'s anchor check reads a TeX source's escaped dollar sign `\$` as the figure's own text before it cuts any mathematics, so a quotation between two `\$` anchors and one from inside true mathematics, inline or display, still does not.
  An escaped backslash `\\` before a mathematical dollar sign is read first, so the dollar still opens the mathematics.
- The default `text_command` `library init` writes is `["pdftotext", "{file}", "-"]`: `-layout` rendered two columns side by side.
  A project's `library.toml` is not rewritten; `/research:research-init` lists a `text_command` carrying `-layout` among its proposals.
- A line-end hyphen of a PDF's text is read both ways, each place by itself, as one word and as two: a quotation holding `near-human` anchors where the text breaks `near-` and `human`, and so does one beginning at `human` or ending at `near`.
- A quotation's word matches a word of the text that is it followed by digits alone, for the reference number a text command prints fused to the word before it (`inputs48`); this is a heuristic.
- The flow's selftest runs under a stand-in linter that starts no process and reports no violation; the real `markdownlint` runs only in the cases that test linting, which say so and are skipped where it is not on PATH.
  It prints, in its last lines, the times it started the linter and the seconds spent there; with `markdownlint` on PATH it takes about a minute where it took nearly five.
- `reflow --as` taking a record's id for DEST is tested without `markdownlint` on PATH, where it failed.
- A write of several records (a ranking, a reference with its ideas) lints them in one run before and one after, where it linted a file at a time.
  Nothing a user of `flow` sees changes.
- A finding carries an optional `value`, one of `[card] values`: `flow finding … --value V`, `flow set F value V --note "why"` (`none` clears it) and `flow set --from FILE` as for a card, and the check's V3 reads it.
  A finding minted without it, or written before the field, has no key and reads as not judged; no doctor step adds one.
  `flow find --value V` and `--value none` list every record that can carry a value, findings among them, `--type finding` narrowing it; `--value none --state open` still lists the cards alone, a finding being `standing`.
- The `flow` skill's "Judging a value and a size" says how a finding's value is judged at its mint, from what it gives toward the open goals and the directions after them: high, medium and low as the skill words them.
- `flow find --type finding --signals` prints under each finding the question it answers and what that question serves, the parts of the documents whose label names it, and the count of records naming it in `references`; under `--json` the keys `answers`, `serves`, `parts` and `referrers`.
  The signals are the judgment's inputs and are never turned into a value by the script.
- `flow find --type finding --by-value` lists the findings in a calculated order, no rank stored: the value's level highest first, then the count of records naming the finding in `references`, then newest first, the findings not judged last in the same order.
  The index's `Recent findings` are in that order, a finding's level beside its forms, and the dashboard frames a finding by its value as it frames a card and lists the findings in that order.
- Badges, in the `flow` skill under "Evidence and trust": a tag with the prefix `badge-`, awarded by the agent together with a dated note of the finding's body that holds its evidence and names the tag (`badge-novel`, `badge-open-problem`, `badge-first`; a project adds its own).
  A badge moves no order and sets no value; `flow check` warns, and fails nothing, on a finding with a `badge-` tag that no dated note of its body names.
- A finding carries an optional `exception`, a note of one paragraph for a finding whose evidence the person directs outside `[evidence] forms`; the rule is one clause added to today's, every item's form being one of `forms` unless the finding carries it.
  `flow finding … --exception NOTE` mints a finding whose items may be of any form the flow knows, the shipped five and any form bound under `[evidence.resolvers]`, each resolved as it is; an empty note and an unknown form are refused, and without the flag a form outside `forms` is refused as before, the refusal now naming the accepted forms and `--exception`.
  `flow set F exception NOTE` sets or rewords it (the old words kept in a dated note), `none` clears it and is refused while an item is outside `forms`, and `flow set --from FILE` takes the field; `--compose` refuses parts holding such an item without `--exception`.
  `flow check` fails an item outside `forms` on a finding with no exception, passes one the exception covers, warns on an exception whose finding holds accepted forms alone, and counts the exceptions in its closing line where there are any (`… 3 exceptions`).
  A `flow evidence` command that leaves the finding with items of accepted forms alone (adding, replacing, retiring, and the bulk forms) removes the attribute, says so and leaves a dated note of what it read.
  `flow find --exception` lists the findings carrying one; `flow show`, the index's `Recent findings` and the dashboard's face of the finding show the note.
  A record without the field reads as before, and no doctor step adds one.
- The `flow` skill's "Evidence and trust" says that the attribute is written on the person's direction alone, the agent asking before it mints or sets one and the note saying whose direction it was, and that the level of proof is `forms` with the exceptions counted; "Questions in practice" says a working-value finding rests on `stated` where the project accepts it and is an exception where it does not; `whatsnext` step 4 reads an exception whose note says what would give it evidence as work waiting; `research-init` asks which forms the project rests results on as a matter of course and says an exception covers the rare finding outside them.
- A finding carries an optional `crosscheck`, `by` and `date`: who read its claim against its evidence beyond the session that minted it, and the day.
  `flow crosscheck F --by WHO --body FILE` writes it on a standing finding and appends FILE under the date as a note of what was opened and what was not checked, both required; `flow crosscheck --from FILE` takes the findings of one read, one JSON object a line, `{"id", "by", "body"}`, the `body` the note's text, all or none.
  A command that changes the finding's title, summary or evidence (`flow set`, `flow set --from`, `flow evidence` in its single and bulk forms) clears the field, prints `crosscheck of DATE cleared` and leaves a dated line in the body saying what changed; a path's move keeps it.
  `flow find --crosscheck none` lists the standing findings with no record and `--crosscheck owed` those with no item of a machine-checked form; `flow show` prints it, V3 reads its shape and V20 its date.
  A record without the field reads as before, no doctor step adds one, and no command or check refuses for want of one.
- The `freeze` skill gains a step after the sweep, a second reader: one fresh subagent reads the findings the session minted that `flow find --crosscheck owed` lists, against their evidence and with six rules, the session corrects what is flagged and records each read with `flow crosscheck`, and an agent with no subagent says in the report that the step was not taken.
  The checks, the commit and the report are steps 5, 6 and 7.
- `flow state`'s first line ends with the flow script's version, `; flow script vX.Y.Z`, where the script knows it; under `--json` the key `script_version`.
- The `method` skill's Evidence says a finding resting on a probe states only what the probe asserts, at the scope it asserts, and that what a probe only prints is a reading, and points to the `library` skill's new part "A survey" (the list and the criteria before the first search, each search noted, near misses set aside with a reason, what was not obtained listed, a subagent's report a candidate); its Documents say a document for an outside reader says how AI was used and names the released version its results were checked at; its "Working with the owner" and the `flow` skill's part on the log say every log entry carries a paragraph `**Decided alone.**`, and the `flow` skill's log part that it names the model and the plugin's version the session ran on.
- The `flow` skill's "Questions in practice" says that before a question is answered the session re-reads what the question's body says counts as an answer, version control showing any change of it since the mint, and names each shortfall in the finding's summary or the log entry.
- `flow report whatsnext` and `flow report freeze` print the frame of the two skills' reports, as text and under `--json`, and write nothing.
  Each compares the records now with the records at a base revision, read from their files at that commit: `--since REV`, else `HEAD` for `whatsnext` and the commit `flow touched` reads for `freeze`; `--top N` sets the cards of `Next by rank`, five where not given.
  The script prints what it can compute exactly: the tables, the statuses (`drawn now`, `held since DATE (N days)`, `done`, `answered`, `returned`, `passed`, `blocked`, `parked`, `new` and a closing state's own word), the rank changes (`new`, `up from 8`, `down from 1`, `unchanged`), the cards the refill passes over, the due dates, the inbox's count and the log's top entry, each title the record's, whole.
  Each line that is the agent's (the lead, the plan, `Needs you`, `Also done`, the checks, the checklist's answers, the clause where the transition wrote no note) is left as a place opening with `AGENT:` for the agent to replace.
  The freeze's report names the commit it compares with, so a run after the freeze's commit is not read as a freeze with no change.
  Without git, or with no committed log entry, the report prints the present state and says which comparison it did not make; nothing is refused for it.
- The `whatsnext` skill's Output paragraph and the `freeze` skill's report step are replaced by the two reports' lists, each saying which lines the script prints; the freeze's frame is run at its checks step, before the commit, and pasted into the report after the push.
  `docs/research/whatsnext.md` and `freeze.md` show one invented report each.

The `formal` plugin:

- The generator `DeclManifest.lean` writes an eighth row kind, `axiom <module> <name>`, for each counted declaration that is an axiom in the compiled environment, beside that declaration's own row, and the header line `# axiom rows: N`.
- `formal handback` marks a new axiom among the new declarations and prints the new ones in a block of their own, `NEW AXIOMS`, the exit code unchanged; a manifest with no `axiom` section line, an older generator's, is said to carry none, with the copy-and-regenerate step.
  `formal rows --json` prints the kind with `name` under the same schema number, and `formal check` and the grammar in `formal --help` read it.
- The `land` skill's step 1 says a new `axiom` is in the diff, `sorry`, `admit` and `native_decide` staying the build's warnings and the guards'.
- `land`, step 3: each landed statement is held against the signature the handoff quoted, a difference named in the log entry with the prover's reason; where a landing edits an existing definition, the cited theorems in other modules that use it are listed from the `uses` rows and their rows re-read.
- `land`, step 2: the cold reader says what value Lean gives outside the intended domain wherever a statement uses natural-number subtraction, a division, an infimum, supremum, sum or limit that may be of an empty or divergent object, or a numeric coercion.
- The workspace template's bar: a proof that needs more than the default elaboration budget is decomposed before a limit is raised, an override is named in the report with its reason and a limit is never removed; its report-back list gains the overrides added, the library search before a commissioned definition, and, for a commissioned declaration that did not land, what was tried, the fact it would need and any counterexample it suspects.
- `handoff`: a target that commissions a new definition names one to three basic properties that pin it to the document's notion, proved as small lemmas beside it, and the prover searches the library before it defines; a target walled on the proof's difficulty is next dispatched at a higher reasoning effort or on a stronger model before it is dispatched again as it was.
- The `land` skill says that before the question is answered the session re-reads what its body says counts as an answer, version control showing any change of it since the mint, and names each shortfall in the finding's summary or the log entry.
- The `land` skill's mint adds the document's row as a `stated` item where the project's `[evidence] forms` accepts `stated`, and leaves it out where it does not, minting no exception for it.

The repository:

- `tools/release.py` runs `tests/run.py --no-selftests`: the checks of the versions, the manifests and the documentation; the full tests at the tag, in the release workflow, are the gate of the Release.
- `docs/development.md` says which run belongs to whom: the builder runs the tests once, the reviewer the selftest of the scripts a pull request touches, and the pull request's jobs and the tag's job everything.

## v0.13.1 — 2026-11-28

**Upgrading**: nothing is to be done in a project beyond moving the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says.
Move `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.

The `research` plugin:

- `flow evidence --replace-from FILE` (`-` for the standard input) swaps evidence items in many findings in one run, from one JSON object a line, `{"id": "finding-0012", "old": "form:target", "new": "form:target"}`: each row is checked as `flow evidence ID --replace OLD NEW` checks it, over the items as the earlier rows left them, and one bad row refuses the run with every bad row reported by its row number, id and reason.
  Under `--json` the keys `written`, `replaced`, `refused` and `changed`.
- `flow evidence --move OLD NEW`, repeatable, or `--move-from FILE` with rows `{"old": "form:path", "new": "form:path"}`, moves a path in the evidence of every standing finding, as after a reorganization of a prover's library: each item whose target before any `#` is OLD's path or lies under it, by whole path components, is swapped for the same item under NEW, the longest OLD winning and the pairs applied at once, never chained.
  Every new item is resolved as an added one is and no finding is left holding one twice, all or none; a run in which no pair matches an item is refused, and a pair that matches nothing beside others is listed.
  The output is a summary, not a line a finding; under `--json` the keys `replaced`, `unchecked`, `unmatched`, `refused` and `changed`.
- A run that swaps items writes one dated note a finding naming each of its swaps.
- `flow evidence --from` and the two forms above ask each form's resolver once for all the run's new items and the library's `keys` once, run markdownlint once over the written findings before and once after, undo the whole run where a write or the lint fails, and rebuild the index once.
  Each of `--replace-from`, `--move` and `--move-from` takes no finding, item or other flag of the command beside it.
- A write that is undone restores every file it can, where before the first file that could not be put back left the rest changed.

## v0.13.0 — 2026-11-28

**Upgrading**: a release that asks a step of a project that ran the kit's scripts through a wrapper, and one of a project whose documents are compiled from its findings.
Move the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
A project that ran the kit's scripts through a wrapper of its own or through `repo: local` hooks replaces the local hooks with the kit's, pinned by `rev`, makes its instructions file name the skills and not the wrapper, and drops the make targets over the kit's scripts; `/research:research-init` proposes the hooks and lists what is left under `wrappers over the kit's scripts`.
`flow graph --from ID` now prints the records within two links, and `--depth 0` gives what it printed before.
`flow state` opens with one more line, the project's parameters, which matters for a project's own script that reads its output.
A project whose documents are compiled from its findings writes `[documents] globs` and `must` in `flow.toml` (the setup asks), labels the parts and runs `flow parts`.
One that kept labels of its own with a part id (`<!-- part-NNNN: finding-NNNN -->`) rewrites each to `<!-- finding-NNNN -->` and retires the evidence items of its own form that cited the part ids, since the kit stores nothing in the finding.
Nothing else is to be done: every other change adds a command, a flag or a line.

The `research` plugin:

- `flow graph --from ID` prints the records within `--depth N` links of ID, either direction, and the edges among them, 2 links where `--depth` is not given and `--depth 0` the whole connected part; where the bound left records out its last line says how many, `N more record(s) beyond depth D: --depth 0 for all` (a comment under `--dot`), and under `--json` the key `beyond_depth` gives the count.
  `--depth` without `--from` is refused.
- `flow find --refers ID --depth N` lists the records naming ID within N steps, 1 being plain `--refers`; `--deep` stays and follows with no bound, and `--depth` with `--deep` or without `--refers` is refused.
- `flow draw ID… --owner O` draws one card or several, all or none: each id is checked first as a single draw is, the hand's limit counted across the call, a refusal names its id and writes nothing, and each card is reported on its own line.
- `flow block ID --on A B` takes several items in one flag, one block on all of them as the repeated flag gives; `--on A --on B` still works.
- An argument error inside a command prints that command's usage line and the error, not the list of all commands; the exit code is as it was.
- `flow evidence --from FILE` (`-` for the standard input) adds evidence to many findings in one run, from one JSON object a line, `{"id": "finding-0012", "evidence": ["form:target", …]}`: every row is checked as `flow evidence ID ITEM…` checks it before any is written, one bad row refuses the run with every bad row reported by its row number, its line in the file, and reason, and the findings are written and the index rebuilt once.
  It takes no finding, item, `--replace` or `--retire` beside it; under `--json` the keys `written`, `added` and `refused`, as `flow set --from`'s.
- `flow state` opens with one line of the project's parameters read from `flow.toml`, `flow.toml: title ≤ 100 characters, summary ≤ 500; values low, medium, high; evidence forms formal, statistical, …; hands agent 2, human 0 (0 = no limit)`, then a blank line; under `--json` the key `parameters`.
  The first page only: not on a page after the first, nor under `--check`.
- A refusal for the length of a title or a summary ends with a line `at the limit it reads: «…»`, the text cut at the limit.
- `flow finding … --ref T`, where the task or finding `T` itself references an open question (a parked one included) that the new finding neither references nor answers, prints after the mint's own lines one note a question, `note: T references question-NNNN (title), which this finding does not: flow ref FINDING +question-NNNN if it bears on it`; it refuses nothing and changes no record, and under `--json` the list `notes` carries them.
- `flow check` and every write that runs markdownlint under the flow's built-in rules remove the temporary configuration file when the lint ends.
- `flow about ID…` is a read-only view of what the records hold on a subject: the given records, of any kind, and every record within `--depth N` links of one of them (2 where not given), either direction, over `references`, `answered_by`, `serves` and the records among a block's items; a goal or a direction that is reached is listed and not walked through, and a removed record is left out.
  It prints `Hangs from` (goals, directions, questions), `Findings` (with their forms and summaries), `Closed tasks` (newest first, with the first sentence of each `resolution:` note) and `Open cards`, each section left out where empty, nearer records first, then a closing count and `searched: flow about ID… --depth D`; `--budget N` bounds the output in characters (14000 where not given) and the closing line counts the records it left out.
  An unknown id is refused; under `--json` the keys `about`, `depth`, `hangs_from`, `findings`, `closed_tasks`, `open_cards` and `left_out`.
- `flow artifacts --uncited PATH` lists, for one Markdown document of the tree, the headings, numbered statements and table rows that no standing finding's evidence anchors to, one line a place, `PATH:LINE: heading|statement|row — its text`, in the file's order, and a closing line with the counts of places uncited, places cited and findings citing the file with no anchor.
  A heading counts as cited when a place in its section is; a path that is no Markdown file of the tree is refused; under `--json` the keys `path`, `uncited`, `cited` and `unanchored`.
- The `flow` skill and the `method` skill say what the commands above do and the practice around them: a session collects what the records hold on a subject before it analyses, reviews or plans and names the search behind a "not measured" or "never decided"; a landing mints a finding for each result another record could need and says which it left without one; a decision's answer is sorted by what it is, the word "ruling" is not used for a record, and a decision of the person's is checked against the flow's rules and the project's own before it is applied; whoever picks up a card forms an approach from what is asked before reading the approach earlier work left, and the log entry says which one the session took.
- `flow finding "…" --compose ID ID…` mints a composite finding: each ID a standing finding (anything else is refused, naming it), two or more, each added to the new finding's `references`, and the finding's evidence the parts' items in the order of the parts, each item once.
  `--evidence` is optional beside `--compose` and its items follow the parts'; one a part holds is neither repeated nor refused.
  A finding with neither `--evidence` nor `--compose` is refused as before; the `flow` skill's "Evidence and trust" says when a composite is minted.
- `flow.toml` has a table `[documents]`, written by `flow init` with every key commented: `globs`, the documents compiled from the records, `must`, regular expressions that a line of them matches to be a part that must name a finding, and `strict`.
  A part of a document names the finding it states, or an open question, by a label, an HTML comment holding one record id (`<!-- finding-0090 -->`), alone on the line directly under the part or closing its line; several parts may name one record, and the kit stores nothing in the finding.
  With `globs` unset nothing is read; an invalid pattern, a glob outside the tree, a value of the wrong type and another key are refused when `flow.toml` is read, and `flow doctor` names the three keys in a `flow.toml` written before.
- `flow check` reports, for the documents `[documents] globs` names, D1 (a label naming no record, a removed record or a record that is neither a finding nor a question), D2 (a finding that is not standing, a question that is not open), D3 (a misplaced label, or two on one part), D4 (a part that must name a finding and names a question) and D5 (such a part with no label, only where `strict = true`), each naming the document, the line and the record; its coverage line counts the documents read.
- `flow parts [PATH…]` lists the labelled parts of the scanned documents, `PATH:LINE: ID (title) — the part's line`, then the parts that must name a finding and have no label, the failures and the counts, and ends with what it does not look at; `--missing` prints the unlabelled parts alone, `--strict` exits 1 where there is one, and without it the exit is 1 for a D1 to D4 problem alone; under `--json` the keys `documents`, `parts`, `missing` and `problems`; with no globs it says so and exits 0.
- Where a record is stated is read from the labels: `flow show ID` prints a block `stated in:`, one line a part, `PATH:LINE — the part's line` (under `--json` the key `stated_in`); `flow find --refers PATH` lists the records a label in the document names beside those naming the path; `flow artifacts` lists a scanned document with those records, `via: "label"`; `flow artifacts --uncited PATH` counts a part whose label names a live record (a standing finding, an open question) as cited; and the notice of a state change lists the parts naming the record, `PATH:LINE (a document's part)` (under `--json` a key `parts` in the notice).
- The `flow` skill's new section "Documents compiled from findings" says the principle, the label and its two places, the binding, the codes, what `flow parts` reports and what neither looks at, how a corpus is brought under the labels, and that the level of proof is the project's list of accepted forms, a document setting none of its own; the `method` skill's "Documents" says that a document states what the records hold and names each result by its label.
- The `research-init` setup asks whether the project has documents compiled from its findings and which files and heads, and on yes writes `[documents] globs` and `must`; its probe reports `[documents]` unset as information, a project item `documents compiled from findings`, where the tree holds Markdown files with numbered statements, and never as a required item.
- The `freeze` skill's next action names the card to take, and not the route to take it by nor what to read first.
- The `flow` skill says what the commands above now do, its "Writing a title and a summary" says that the limits are the project's and that `flow state` prints them in its first line, and the instructions paragraph `flow init` prints says the same of that line.
- The paragraphs `flow init` and `library init` print for the project's instructions name no path under the plugin cache: `flow …` and `library …` there are the skill's script, a session loads the skill before its first command and the skill gives the path, which changes with each release, so no file of the project names it and the project keeps no wrapper or make target over it.
- The `research-init` probe proposes, where the hooks are `repo: local` entries running the kit's scripts, to replace them with the kit's hooks pinned by `rev` at the installed release, naming the entries, as a step of `pins` and no failure.
  A project item `wrappers over the kit's scripts` lists, by file and line, each code span or fenced line of the instructions files and each recipe line of the root `Makefile` that runs the kit's scripts through something other than the skill's own path (a plugin-cache path included); it is information and never a failure.
  The `research-init` skill says the same in its steps for the instructions and the hooks, and where the person asks how to run a script outside the agent.

The `formal` plugin:

- `formal handback` reads `[documents] upstream`: a cited name that left the manifests and is on that allowlist is printed in a block of its own, `MOVED UPSTREAM`, one line a site (document, line, token), and is no failure; a removed name not on the allowlist still fails, and the exit code does not count the block.
  The `land` skill and its page say so.
- `formal readback` cuts a theorem at the first `:=` outside brackets that no `let` or `have` of its statement is still waiting for, so a statement that binds a local definition (`∃ n, let f : A → B := fun _ => 0; P f`) is read back whole; a declaration with no such binding reads back as before.
- The paragraph `formal init` prints for the project's instructions names no path under the plugin cache, and says what the research paragraphs say of the script's path; `formal probe` proposes, as a step of `pins` and no failure, to replace `repo: local` hooks running the kit's scripts with the kit's hooks pinned by `rev`, naming the entries.
  The `formal-init` skill says so.

The documentation:

- The flow page describes `flow about` and `flow artifacts --uncited`, and the flow, working-rules and freeze pages carry the sentences the skills above gained.
- The flow page's bindings file holds `[documents]`, its table of codes D1 to D5, and a section on documents compiled from findings: the label, the binding, `flow parts` and the places a record's statement is read back; the `research-init` page describes the setup's question and the probe's item.
- The `land` page says that a name under a namespace in `[documents] ambiguous_namespaces` that is also a declaration's base name is still read as a declaration-scoped name.
- [Install](docs/install.md) describes the kit's hooks pinned by `rev` as the one way, says the setup's pins step holds `rev` and the plugins equal and proposes replacing local hooks that run the kit's scripts, and that a project keeps no runner, wrapper or make target over the kit's scripts; "Outside the agent" keeps the paths of skills installed into the project and says a plugin install has none.
- The `research-init` and `formal-init` pages describe the pins step's replacement of local hooks, the probe's item `wrappers over the kit's scripts` and the instructions' sentence on the script's path.

## v0.12.1 — 2026-11-20

**Upgrading**: nothing is to be done in a project beyond moving the plugins and the hooks' `rev` as [Install](docs/install.md#following-the-releases) says.
`flow rank ID N --insert` prints one more line, `ranked ID (rank N) — Title`, which matters for a project's own script that matches its output, and `formal cite --json` gains the key `unread`, which a tool that reads the keys it knows does not meet.

The `research` plugin:

- `flow rank ID N --insert` prints `ranked ID (rank N) — Title` for the record it placed, as `--set` does, after the `changed` line and before the `re-ranked` lines, every line it printed before kept; under `--json` the list `ranked` is added beside `reranked`.
- The help of every mint names the limits: the title is at most 100 characters and the summary at most 500, unless `flow.toml`'s `[card] title_max` or `summary_max` says another.
- The `method` skill's "Working with the owner" says how a decision is asked: a question carries what the decision rests on, since the question tool's dialog covers what the turn wrote before it, and a review of content, a text to read or a design to change, is asked in prose and answered in the person's own words, the tool kept for a choice among options.
- The `research-init` skill's setup puts what the reviews hold the documents to as a text to correct, in prose after its question call and answered in the person's own words, where it was one of that call's questions; the choices among options stay with the tool.
- The `whatsnext` skill's step 8 says how the person's question is put where the deck holds more cards than the tool takes options (at most four): as the fewest multi-select questions the tool allows, their sizes as even as the count allows, so that none has one option and no card is left out.
- The `freeze` skill's worktree recipe removes a deleted or moved path as `rm -f "${WT:?}/${p:?}"`, the guarded form, and says that `PATHS` is the list of paths copied and deleted in the worktree, a move's old path among them, listed from the new commit by `git show --name-only --no-renames --format= NEW`.

The `formal` plugin:

- `formal cite --json` lists under `unread` each dotted token the gate left unread because its first component is in `[documents] ambiguous_namespaces` and would otherwise have been read, as a namespace segment at any depth or a module's last component: its `doc`, `line`, `token` and `namespace`.
  A token whose first component is simply unknown is not listed; the other keys, the text output and the exit code are as they were.
  The `land` skill and its page describe the key.

The documentation:

- The documentation's index names the site's `llms-full.txt`, every page as one Markdown file for an agent to read, rebuilt at each release.
- Install's "Following the releases" says that a project whose hooks are `repo: local` entries has no `rev` to set: it reads the release's changelog for a changed hook entry and edits its own entries to match.
- The `flow`, `whatsnext` and `land` pages say what their skills now say.
- Install's "Several sessions in one tree" gives the worktree recipe's removal in the guarded form and says what `PATHS` is and how to list it from the new commit.

## v0.12.0 — 2026-11-19

**Upgrading**: a release that can fail a commit that passed before, in two places.
Move the plugins as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, set the hooks' `rev` to the release with them, and restart.
The `flow-check` and `library-check` hooks now check what is being committed, the git index, and no longer the working tree: a commit that stages part of a transition's records fails, and so does every commit of a project whose `flow.toml` or `library.toml` is not in the index, until it is added.
Run `formal cite` once: it now reads a dotted name scoped by a namespace below the library root or by a module's last component, and a new drift line is a typo to correct, an upstream name for `[documents] upstream`, or, where an upstream library shares the namespace or the module's name, a word for `[documents] ambiguous_namespaces`.
Run `flow doctor --fix` once where a record carries `consumed_by: null`; the entry it adds to the log is the doctor's own and names the records it wrote.
Under Claude Code the first flow command of a session is refused once where the `flow` skill is not loaded, and passes when run again.
Two output lines change, which matters for a project's own script that matches them: the `returned` line of `flow block` and `flow park`, and the first line of a markdownlint refusal; `--json` keeps its fields, the doctor's page gaining `log`.

The `research` plugin:

- `flow check --staged` and `library check --staged` run the same check on a temporary checkout of the git index (`git checkout-index -a`, from the repository's top level), print the paths as the project's own, exit with the check's code and remove the checkout however they end; without the flag both read the working tree as before, and outside a git repository `--staged` is refused with exit 2.
  A tracked path is read from the index only, and a path git ignores (a kept copy, a build's output an evidence line names) is read from the working tree, since the index holds none.
- The `flow-check` and `library-check` hooks of `.pre-commit-hooks.yaml` run `flow check --staged` and `library check --staged`, since the runner stashes the unstaged changes of tracked files and leaves the untracked ones, a tree that never existed: a card minted and ranked first and not yet added, or a closed task's file moved to the archive and not staged, no longer fails a commit of something else, and a staged record that breaks a rule fails whatever the working tree holds.
  The four `formal` hooks still read the working tree.
  To move a project: set the hooks' `rev` to the release along with the plugins; the entries need no other edit, and a project's `repo: local` hooks add `--staged` to their two entries.
- The `freeze` skill and Install keep the recipe of a commit from a detached `git worktree`, with a new reason: it commits the session's paths alone, past another session's staged files, and the hooks are no reason for it.
- The plugin ships a Claude Code hook, `hooks/hooks.json` over `hooks/flow_skill.py`: a Skill call that loads `research:flow` and a typed `/research:flow` write a marker under `${CLAUDE_PLUGIN_DATA}`, and a Bash call that runs the flow script in a project with a `flow.toml`, with no marker, is denied once with "load the `flow` skill (research:flow), then run this again".
  The session's next flow command passes, loaded or not, a subagent counts apart from its session, anything the hook cannot read passes it, and under another agent than Claude Code nothing runs.
  To move a project: restart the session after the plugin update; the first flow command of a session is refused once where the skill is not loaded, and the command is run again after loading it.
- A write that markdownlint reverts is refused in clearer words: `markdownlint reports NEW violations in PATH: nothing was written, and ID is not taken (the next mint may get it):` on a mint, `nothing was written:` otherwise, the linter's lines after it, and one line with the fix where the rule that failed is MD032 (a blank line before a list and after it) or MD033 (angle brackets in prose put in backticks), none for another rule.
- `flow doctor --fix` adds one dated entry at the top of the log where it wrote at least one edit, headed `## DAY — flow doctor --fix wrote N mechanical edits in M records`, with a State paragraph and a list of each class with the records it was written on, the ids in ranges (`task-0041…0055`) where three or more run; `flow state --check` and `flow touched --unnamed` read those records as named, so the freeze check no longer fails on what the doctor wrote.
  A run that writes nothing adds no entry, and a log that is not bound or refuses the entry leaves the records written and says so in one line; under `--json` the page carries `log`, the log's path or `null`.
- `flow doctor` names an idea with `consumed_by: null` as a mechanical line of the new class `consumed-null`, and `--fix` writes `[]`.
- `flow block` and `flow park` on a held card print `returned ID (left OWNER's hand for OWNER's deck; a blocked card is not held)` or `(…; a parked card is not held)`, where they printed `to OWNER's deck; a held card that waits is not held`.
  `flow return` on a card in no hand is refused with `ID is in OWNER's deck already, in no hand: there is nothing to return` (`the common deck` for a card of no owner) and on a closed card with `ID is STATE: a closed card is in no deck and no hand, and there is nothing to return`; neither advises drawing it.
- `--body`, `--resolution` and every other flag that reads a body's file take any readable path, a process substitution (`--body <(…)`, `/dev/fd/63`) among them; a missing path is refused as before, `body file not found: PATH`, a directory as `body file is a directory: PATH`, an unreadable file as `body file cannot be read: PATH (REASON)` and a file that is not UTF-8 as `PATH: not UTF-8 (…)`, none with a traceback; `flow set --from` takes a pipe the same way.
- `flow state` prints nothing of the inbox where it holds no item, only its heading and blank lines or the comment `flow init` writes under it, where it printed `INBOX.md:1: # Inbox`.
- The `flow` skill says one transition a shell call, or `&&` between them, so a refused mint is not read past, and its sentence on the session holds for the held cards that are the session's own work, a card handed to another session staying held and not worked here.
- The `flow` and `whatsnext` skills say, beside the rule that a card waiting on the person's decision is blocked on a task and never parked for it, that a decision the work needs is asked of the person and the card blocked on the task in their deck, and that a card parked with the revival `on the owner's word` and the tag `revival-owner` asks nothing and sleeps until the person brings it up.

The `formal` plugin:

- `formal cite` reads a citation scoped by a namespace below the library root: a backticked dotted name whose first component is a namespace segment at any depth of a manifest declaration's name, or a module's last component, resolves to every declaration it ends on a component boundary (`Host.lemma` for `Root.Host.lemma`), and is drift where none does; it used to read only a first component that was the declaration's own first one, so a typo scoped lower passed the gate.
  A dotted name whose first component is no namespace segment, no module's last component and no base name of the manifests stays unread, being an upstream name, and the allowlists and `[documents] ambiguous_namespaces` are read first, as before.
  After the move, run `formal cite` once; a new drift line is a typo to correct, an upstream name for `[documents] upstream`, or, where an upstream library shares a namespace or a module's last component with the project, a word for `[documents] ambiguous_namespaces`.
- `formal cite` and `formal resolve` read the module-qualified form by one rule: `Module.name`, a declaration with the base `name` in a module whose path `Module` ends on a component boundary, resolves, and in `formal cite` is drift where the module has no such name.
  A module path written from below a root (`Code.BitGates` for `Root.Code.BitGates`) is a module citation by suffix.
- `formal cite --json` lists each such citation in `resolved` with its `declarations`, the kinds being `namespaced` and `module-qualified`, and the text's coverage line counts them.
- `formal resolve --json` prints one JSON document in the lines' place, an object for each target with its `readings`, every declaration its name could mean, public and private, in no module's scope, and `ok`, with `why` where it does not resolve; the text mode and the exit codes are as they were, and `--protocol` takes no `--json`.
- The `land` skill says what `formal cite` reads below the root, the module-qualified form and `formal resolve --json`.

The documentation:

- The `land` page says the same, and that `[documents] ambiguous_namespaces` also holds a module's last component an upstream library shares.
- The flow's page says the same of the doctor's class and its log entry, the `returned` line and the session, and the cards page of the markdownlint refusal; the library's page says its generated index is left out of a project's line-length checks, as the flow's index is.

## v0.11.6 — 2026-11-18

A patch release that corrects five readings of v0.11.5: a done task stores the day it closed, a park's `changed` line carries its date, every park names its revival, and the pipeline's diagram loses two arrows and gains one.

**Upgrading**: not a breaking release, though it asks one step of a project.
Move the plugins as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
Run `flow doctor --fix` once before `flow check`: a done task now carries `closed: {date: DAY}`, and `flow check` fails V17 on every done task until the doctor has written it, from the date of the task's first `resolution:` note; a done task with no such note is a line for the hand, which sets the day from the file's history.
A park's `changed` line now reads `parked since DATE` where it read `parked`, and `parked since DATE, blocked` where the card is blocked too, which matters for a project's own script that matches the line; the lists and `--json` are unchanged.
`flow park` now needs `--revival`: a park without one, or with an empty one, is refused, and a restate names both the reason and the revival.

The `research` plugin:

- `flow make` writes `closed: {date: DAY}` on the task it closes, the day of the command and no reason; `flow check` fails V17 on a done task without the date, its message naming `flow doctor`, and on a done task that carries a reason; an aborted or removed task keeps its date and reason, and no other good ending takes a `closed`.
  A task's closing day is the date of its `closed` alone, so the warning on a question whose tasks are all closed and the index's section read it from there and no longer from the `resolution:` note.
- `flow doctor` names each done task with no `closed` day, an archived one included, as a mechanical class, `done-day`, and `flow doctor --fix` writes `closed: {date: DAY}`, DAY being the date of the task's first `resolution:` note in the form `flow make` writes; a done task with no such note is a line for the hand, which says to set the day from the file's history.
- A transition's `changed` line that gives a card's standing as parked reads `parked since DATE`, as in `changed ID (open, parked since DATE; path) — Title`, for a first park and for a restate, which shows the kept date, and `parked since DATE, blocked` where the card is blocked too.
- `flow park` is refused without `--revival`, or with an empty one, on a first park and on a restate alike, in the words `park takes --revival: what would bring the card back; where that is the person's word, --revival "on the owner's word" --tag revival-owner`, so a restate no longer clears a revival by leaving it out.
- `flow park` takes `--tag T`, repeatable as a mint's is, added to the card's tags in the same write; a restate that changes neither the reason, the revival nor the tags is refused as nothing to change, and one that adds or drops a tag goes through, its note naming the tags.
- `flow unpark` removes the tag `revival-owner` where the card carries it and says so in one line of its output, `untagged ID (revival-owner removed: the tag belongs to the parking) — Title`; a restate removes it too unless `--tag revival-owner` is given again, the tag belonging to the parking and not to the card.
  The script writes and looks for neither the tag nor the phrase `on the owner's word`: the `flow` skill names both for a revival that is the person's word, and `flow find --tag revival-owner` lists the cards that wait on it.
  A card parked before this release with no revival stands as it is, with no check on it.
- The `flow`, `whatsnext` and `land` skills show a park with its revival, and the `flow` skill describes the closing day, V17, the tag `revival-owner` and the doctor's new class.

The documentation:

- The flow's page and the cards page say the closing day of a done task, V17 and the doctor's class for it, the park's revival and its `--tag`, the tag `revival-owner` and what removes it, and the date in a park's `changed` line; the `whatsnext` page says a park carries a reason and a revival.
- The pipeline's diagram on the project card loses the arrows from a goal and from a direction to a question, so neither has an arrow out and no two arrows between cards cross, and gains the arrow from the conversation into a task, so every card has one; the page's sentence says a goal and a direction are what a question serves.

## v0.11.5 — 2026-11-18

A patch release on a few rules left open: `flow park` on a parked card restates it, the warning on a question whose tasks are all closed and the index's section of the same meaning become one rule that a read answers, the setup proposes one commit, and the flow reads the markdownlint configuration a project keeps.

**Upgrading**: not a breaking release.
Move the plugins as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
The index's section is renamed, so run `flow index` before `flow check`: the old bytes fail the check.
A question whose tasks are all closed and which was read since, or which is held, no longer prints the `needs a task` warning, so a project's check output may have fewer lines, and the lines that remain read differently.

The `research` plugin:

- `flow park ID --reason … --revival …` on a card that is parked already restates the parking instead of refusing it: the reason and the revival are replaced, the parking date is kept, and one dated note, `park restated; the reason read: OLD; the revival read: OLD`, is appended; a question's `checked` is set to the day as a park sets it, the transition's line is a park's, and a restate that changes neither the reason nor the revival is refused as nothing to change.
- `flow check`'s warning and the index's section name a question by one rule: it is open, not parked, not held, has tasks (those that reference it and those it references), every one of them closed, and its `checked` is absent or earlier than the latest day a task closed, a read on that day counting as a read; a done task, which carries no `closed`, closed on the date of its `resolution:` note.
  The warning reads `` ID: its tasks are all closed and it was not read since: answer it, mint a task (`flow task TITLE --summary S --ref ID`), park it, or `flow checked ID` ``, and the index's section is `Tasks all closed, not read since`, where both read `needs a task or an answer` before.
  The `flow` skill states the rule once and says that a question worked as it stands, as `whatsnext` step 7 has it, is held and so not named.
- The `flow` and `method` skills name a question the person cannot answer but may postpone, and its four steps: the person's decision written where the project keeps its own word, a finding that says what is true (the working value and whose decision of which day it is) with `stated:FILE#anchor` as its evidence and `--ref QUESTION`, the question parked with its reason naming the finding and its revival what reopens the search, and, when the answer lands, its finding answering the question and the working-value finding removed; such a question is never closed `wrong`.
  The `research-init` skill says, where it asks for the evidence forms, that `stated` is the form that holds a person's decision, so a project that wants working values lists it.
- The `research-init` skill ends with a step that names the files the setup wrote or changed and asks the person once whether to commit them, with the message `research-kit set up`; on a yes it stages those files alone and commits, and where the folder is no repository it says so and initialises none.
- Where the root holds a `.markdownlint-cli2.*` file and none of the plain `.markdownlint.*` ones, and `[paths] markdownlint_config` binds none, the flow lints with `markdownlint-cli2` where it is on PATH, and otherwise lints with its built-in rules and says in one line on the standard error that the file is not read by `markdownlint`; a bare `markdownlint` had read neither.
- The probe's item `markdownlint config` reads `[paths] markdownlint_config` of `flow.toml` first and reports the bound file as present, in place of the root's files and the proposal of `.markdownlint.jsonc`.

The `formal` plugin:

- The `formal-init` skill ends with the same step: the files its setup wrote or changed, one question, the message `research-kit set up`, those files alone staged, no repository initialised unasked.

The documentation:

- The flow's page and the cards page say the restate, the one rule of the warning and the section, the markdownlint configuration the lint reads and the postponed question; the setup's page says the commit step and the bound configuration, the formal setup's page the commit step, and Install the `markdownlint-cli2` reading.
- The project card shows the pipeline as a diagram, `docs/assets/diagrams/pipeline.svg`: the six kinds of record in two rows, the cards drawn into a hand above the rest, and an arrow from each to what it can produce.

## v0.11.4 — 2026-11-18

A patch release on small details: `flow check` no longer warns that a parked question needs a task, a `formal:` path written from the project's root is answered with the workspace-relative one, a transition writes the index before it prints, and the skills and the install page say how `flow find --value none` reads and how a commit after a transition stages the move.

**Upgrading**: not a breaking release.
Move the plugins as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
A parked question no longer prints the `needs a task` warning, so a project's check output has one line fewer for each.

The `research` plugin:

- `flow check` skips the `needs a task or an answer` warning on a question that is parked, since parking is the decision to set it down; an open question that is not parked warns as before.
- A transition writes the index straight after the transition's records, before it prints its first line, so an output pipe closed early (`| head -1`) leaves no stale index; `index refreshed: …` stays the last line.
- `flow find --value none` is said, in the `flow` and `whatsnext` skills and the parser's help, to list every card with no value, the closed among them, and `--state open` with it the live ones, which are the cards to judge; the command is unchanged.
- The `flow` skill says that a `formal:` path is relative to the formal workspace, and that a commit after a transition stages the records directory whole, since a hook runner leaves an untracked move out of its stash and `flow-check` then fails a commit of anything else.

The `formal` plugin:

- `formal resolve`, and so the flow's `formal:` evidence, answers a path written from the project's root with the workspace's directory in front (`ws/Lib/A.lean#decl`) with `a path is relative to the workspace ws/, did you mean Lib/A.lean#decl?`; any other path that is no file keeps its message.
- The `land` skill says that a `formal:` path is relative to the workspace.

The documentation:

- Install, by the hooks, says how a commit after a transition stages the move, and the flow's page and the cards page say the sentences of the skills on the parked question's warning, `--value none` and the `formal:` path.

## v0.11.3 — 2026-11-17

A patch release before the kit is shown publicly, on the details the first test projects showed: a transition's line names the record by its title, `flow reflow` stops failing on the index and on a draft's first line, the setup proposes a markdownlint configuration, `whatsnext` asks only what the agent's tool accepts, and the README and the entry pages are brought to the kit as it stands, with its pre-1.0 status stated.

**Upgrading**: not a breaking release.
Move the plugins as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
The setup proposes `.markdownlint.jsonc` at its next run where the project has none of the files the flow's lint reads, and writes it on the person's word.
A project's own script that matches a transition's text line finds the record's title on it, after the id.

The `research` plugin:

- Every text line a transition prints that names a record gives its title after the id, in the form a mint's `created ID — Title` has, the title printed whole, so the agent names a record to the person without a read: `changed ID (state, standing; path) — Title`, `ranked ID (rank N) — Title`, `unranked ID (was N) — Title`, `re-ranked ID (N → M) — Title`, `returned ID (to OWNER's deck; why) — Title`, the refill's `passed over ID (rank N, type) — Title`, `closed ID (answered) — Title` and `after ID — Title`.
  The title is always the end of its line, so a title with words like "to" or "closed" or a dash is read whole; what is free text goes before it or on a line of its own beneath: the passed-over card's reason, the closed question's `by ID — Title`, the instruction after a make, and each record of the follow-up notice, one to a line.
  `--json` is unchanged.
- `flow reflow --check` and `--write` leave the generated index out of the targets, a directory's among them, and say so in one line, since a row of it holds a block's reason on one line; named alone, the index is refused with that reason, exit 2.
- `flow reflow --as DEST DRAFT` refuses a DEST outside the project, or in a directory that cannot be written, with a message and exit 2, where it ended in a `PermissionError`; with a DEST that names no minted record the draft is linted with MD041 off, since a record's `title:` front matter, which serves as its heading, is not in the draft.
- The probe reports a project item `markdownlint config`, present with the file's name where the root holds one of the files the flow's own lint reads there (`.markdownlint.jsonc`, `.json`, `.yaml` and `.yml`, and the `.markdownlint-cli2` files; a `.markdownlintrc` alone does not count), else absent; where it is absent the setup proposes `.markdownlint.jsonc` holding the flow's built-in rules with one line of comment, so a bare `markdownlint` and an editor agree with the flow's lint, and a project with its own configuration is left alone.
  The tests hold the proposed rules equal to the flow's built-in ones.
- `whatsnext` step 8 puts the question for the person's hand with options the agent's tool accepts: a multi-select of the cards where the person's deck holds several, two options, draw it and leave it in the deck, where it holds one, no question where it holds none.
  Its report ends with one line, `Work the hand.`, for the person to type to have the session work the agent's hand; the skill stays a ranking and a refill.

The README and the documentation:

- The README puts `## Documentation` before `## How to use`, shows the dashboard's table in a screenshot under the "How to use" table, and says in `## Install` that the kit is before 1.0, a release may change the records' model, each release's **Upgrading** paragraph says how a project moves, and the setup names the steps a project still needs, with a link to Install's "Following the releases".
  The dashboard's page gains two screenshots and the library's page one.
- Two sentences before the README's "How to use" table and the index's "Try it" table say that ideas, questions and tasks are cards, each in a deck or in a hand, and that a session ends with a freeze.
- The two tables' rows "Let's look into it." and "What's next?" say what the skills do: the idea is drawn into the agent's hand and worked, its questions and tasks minted from it, a goal or a direction it holds put to the person; the reasons for the ranks go in the log entry.
  The page of `whatsnext` no longer says it runs on "what is on the table", which the skill does not name.
- How to use drops the design pass from `whatsnext` and "autonomous mode", which exists nowhere, moves "What's on the table?" to the dashboard, says a rank is a number with no check on a reason, and has the agent work the cards in its hand, then freeze and stop.
- Why research-kit says what would settle a question is fixed when it is minted, not a kill criterion before the work, and that evidence is resolved by the check or reported unchecked; Scope says `whatsnext` fills the hand, not a session's opening, and keeps the rank's reason in the log entry.
- The plugins' READMEs install at `latest`, as the root README shows, and no longer say the check fails a rank without a reason.

## v0.11.2 — 2026-11-17

A patch release on three details of the first day: a goal is read from an idea while the idea is worked, the project's instructions state no card, and `formal` is always among the evidence forms offered.

**Upgrading**: not a breaking release.
Move the plugins as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
A project may take a sentence that restates a goal or the idea of the project out of its own instructions, which the setup's step 5 names at its next run.
`flow state` now prints the open goals and the open directions, one line each, before the ranked list; a project's own script that reads its lines finds them there.

The `research` plugin:

- `whatsnext` works no card: it reads a card to rank it, and what an idea holds, a goal, a direction, its open terms, is found out when the idea is worked from a hand, after the refill; it puts no question to the person about what an idea in a deck holds and mints nothing from one.
  Step 6 leaves a goal or a direction an idea holds to that working, and the `flow` skill's "The mints" says the reading of an idea for them is part of working it, done while the idea is held and before it is consumed; one in an idea not yet drawn waits for it, and one the agent meets in a finding or in the person's own words is put to them in the turn.
  "The next `whatsnext` processes it" becomes that the next `whatsnext` ranks and draws the idea and the session works it from the hand.
- The setup's instructions state no card: the section `## Records and method` holds how the project works with its records, the bindings, the rules that stand before a skill is loaded and what each evidence form means, and no idea, goal, direction, question or task, in its own words or reworded, and no description of what the project is about, which the records say and `flow state` prints.
  A file the setup creates holds a title, one line saying that what the project is for is in its records, and the section; at a re-check a sentence of the section that restates a card is named with the edit proposed, on the person's word, and the rest of the file is left.
- `freeze` sends a ruling to where the project keeps its rules and never a card's content.
- `flow state` prints the open goals and the open directions, each with its `FILE:LINE`, between the due list and the ranked list, and nothing where there are none; the questions serving each are not printed, the ranked list carrying each question's `serves`.
- The setup offers the five evidence forms in every project, `formal` among them, where v0.11.1 offered it only where the probe found a Lean workspace or `formal.toml`; the question is split in two where the agent's tool takes fewer than five options, and no form is left out.
  The `formal` option says, where the probe finds no `formal.toml`, that taking it brings the `formal` plugin installed and its setup run, which needs a Lean workspace.
  Where the person takes it and `formal.toml` is absent, the setup keeps `formal` in `[evidence] forms`, proposes the plugin's install where it is not installed (`claude plugin install formal@research-kit --scope project` under Claude Code, `docs/install.md` for another agent) and runs it on the person's word, and mints one task in the person's deck for what is left to them: a new session or a plugin reload, then `/formal:formal-init`, until which `flow check` reports formal evidence unchecked; the report names that task among the first moves.
  The setup creates no Lean workspace and installs no prover.
- The probe's `Lean workspace` item, where none is found, says that the `formal` plugin is needed only where the project accepts `formal` evidence.

## v0.11.1 — 2026-11-16

A patch release on how a session talks with the person: the setup asks with the agent's question tool instead of a list in prose, the agent names a record with its title, and an idea worked can produce a goal and a direction, put to the person first.
The dashboard's home page shows the open goals and directions right after the hands, and Getting started gains the first day in Claude Code, from the shell to the first commit.

**Upgrading**: not a breaking release.
Move the plugins as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
A project's instructions add the bullet `flow init --print-instructions` prints now, that what the agent writes to the person names a record with its title, the first mention in a message as `task-0012 (the title)`; the setup's step 5 proposes it at its next run.
A project's own script that reads `flow table --json` finds two zones of the new kind `board` in `zones`, "the goals" and "the directions", between the last hand and the first deck; a script that takes every zone for a hand, a deck or a pile reads or skips them as it chooses.

The `research` plugin:

- The setup's questions all go through the agent's question tool where it has one, each with its options and the recommended one first, and in the turn only where the agent has no such tool: the plan stays one message of prose with no question list.
  The idea of the project comes first, where `flow.toml` is absent and no document has a References section: the agent proposes it in one sentence of its own where the folder's name and the probe say what the project is, with the options to take it and to record no idea now, and asks for it in the turn as free text where they do not.
  The install, the evidence forms as a multi-select, and the reviews' question follow in one call; `formal` is offered among the forms only where the probe finds a Lean workspace or `formal.toml`.
  A proposed idea taken by the person is minted with a body that says the wording is the agent's reading of the folder's name, taken by the person on that day.
- The agent names a record to the person with its title: a first mention in a message is `task-0012 (the title)`, later mentions in the same message the id alone, a few records are named each and never as a range of ids.
  The rule stands in the `flow` skill's "The session", in `flow.md` and in the paragraphs `flow init --print-instructions` prints; the log keeps its own rule, a pointer by id.
- An idea worked can produce goals and directions: before an idea is consumed the agent reads it for a destination the person would commit to and for where their interest points, puts what it finds to the person with its question tool, the goal's title drafted from their words, and mints on their answer (`flow goal "…" --ref IDEA`, `flow direction "…" --ref IDEA`), giving the questions it minted from the same idea `--serves`.
  One left unanswered is a decision open at the turn's end, a task in the person's deck whose title names the decision, minted `--ref IDEA`; no card is blocked on it, an idea being never blocked, and the idea is consumed like any other once the rest of it is folded.
  On the person's answer the task is made with it, the goal or the direction is minted `--ref IDEA`, and the idea's questions are given it with `flow serves`; a goal or a direction the agent sees elsewhere is put to the person in the same way, and none is minted unasked.
  "Propose in the log entry" leaves the `flow` skill's "Goals and directions" and `whatsnext` step 6, and the pages that repeated it.
- Getting started opens with "A fresh project in Claude Code": the shell commands before Claude Code starts, the first session with the setup's questions, a new session for the work, `whatsnext`, the dashboard and the freeze, and when a restart is needed; Install and the setup's page point at it.
- `flow table` has a fourth kind of zone, `board`: "the goals" and "the directions", two zones after the last hand and before the first deck, each holding every open record of its kind as a card, the oldest first, with `--top` cutting neither; `count` is their number, `note` says `2 open` or `none set`, `room` is null, and `find` is `{"type": "goal", "state": "open"}` or the same for a direction.
  A zone with none is still printed, and the text prints a board zone as it prints a hand.
- The dashboard's home page lays the goals and the directions right after the hands: a row of cards on their own faces, no free places and no stack of backs, the two sharing a wrapping row of their own, right after the hands' row and before the decks, an empty one showing its note; a zone of a kind the dashboard does not know is laid as before.

The `formal` plugin:

- `formal-init` asks its one question through the agent's question tool where it has one, and in the turn otherwise.

## v0.11.0 — 2026-11-16

What a session does with the person's own words: a thought they call an idea, a question or a task is minted as that card, a fresh project starts from the idea of the project, and a session starts with the flow's state and then does what their message asks.
Three more things change in how a session works: a decision that waits on the person is a task in their deck, a session commits at its freeze, and the freeze carries its commit past another session's edits in the tree.
The flow reads a question and a task from either side, three commands change, `flow set --from FILE` writes many sets in one run, and a round of fixes from the first days at v0.10.0 follows.

**Upgrading**: not a breaking release.
Move the plugins as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart.
Then run `flow index` and `flow check`, since the index's section on a question's tasks reads a reference from either side now.
A project's instructions that carry "A session starts with the `whatsnext` skill and ends with the `freeze` skill" take the sentences `flow init --print-instructions` prints now.
A project with a markdownlint configuration of its own adds `"MD001": {"front_matter_title": ""}` and `"MD025": {"front_matter_title": ""}`, where its records' bodies open below `##` or hold a `#` heading.
`flow make` no longer refuses a task that is not held, and a task minted with `--ref` to a ranked question gets no rank by itself, so a ranking places it.
A project still writing its titles and summaries by hand after the v0.10.0 migration writes them with `flow set --from FILE`.

The `research` plugin:

- The `flow` skill's new part "What the person says", guidance and no rule of the flow: the person's own word for a thing names the card's kind, `flow idea`, `flow question` or `flow task`, and a goal or a direction is opened on their word alone; a fresh project starts from the idea of the project, where the person names no other kind, and the next `whatsnext` processes it; elsewhere, where the agent is not sure of the kind, it proposes one in one question and mints on the answer.
  The body is written from the dialog with the person's words kept, the title and the summary by "Writing a title and a summary", the source naming the person and the day; the card is minted into a deck and drawn only where the message asks for work on it now.
- A reference says nothing of order: cards may be minted ahead, and where they have an obvious order the later one is blocked on the earlier with `flow block`, while cards that can be worked in parallel carry no block; `whatsnext` blocks such a card before its refill.
- The `method` skill's part "Evidence" says where the work needs something found out that the records do not hold, the question is minted first, before the act that finds it out; `whatsnext` says the same of a planning turn, and the figures of a probe are the finding's, never prose in another record's body.
- A decision that waits on the person is asked with the agent's question tool in the turn; one still open at the turn's end becomes a task in the person's deck whose title names the decision, the card that waits is blocked on it, and the log's State paragraph names the task and never carries the decision as prose alone.
  A card whose remaining steps are the person's own work is still passed to their deck.
  The `flow`, `method`, `whatsnext` and `freeze` skills and the pages say so where they said a card is passed for a decision.
- A session commits at its freeze, or when the person asks; a transition or a ranking commits nothing by itself, and `whatsnext` no longer ends with a commit.
- The `whatsnext` and `freeze` skills load the `flow` skill first where it is not loaded, and mint no record without it.
- The `whatsnext` skill runs when the person asks what is next, when the agent recommends it and the person agrees, or when the ranked list is empty, no longer at a session's start; its description and opening paragraph say so, and so do the plugin's README, Getting started and the skill's page.

The `freeze` skill:

- Step 5 and Install's "Several sessions in one tree" say how the session's own edits travel into a commit made from a `git worktree`: the flow writes them into the tree, uncommitted, so `git merge --ff-only` is refused over them.
  The changed paths are copied into a detached worktree made at the tree's commit, what a transition archived deleted there, and staged with `git add -A`; the commit is made there; then, in the tree, `git update-ref refs/heads/BRANCH NEW OLD` moves the branch, refused if another commit moved it meanwhile, and `git reset -q -- PATHS` brings the index to it, with an empty `git status --short -- PATHS` as the check.

The setup:

- Where the probe finds no `flow.toml`, and so no records, and no documents with a References section, `research-init` proposes first that the person describe the idea of the project in their own words, in the turn; they may decline, and the setup's questions are put against what they say.
  Once `flow init` has run, the description is minted as the project's first idea, in the common deck and not drawn, for the first `whatsnext` to process.
- The question of the evidence forms puts each form as an option that says what it is, gives one example and says which findings cannot be made without it, and says the list is changed later in `flow.toml`, `[evidence] forms`.

The flow script:

- `flow init --print-instructions` says a session starts with `flow state`, then does what the person's message asks, the agent recommending the next moves where the message leaves open what to do, the `whatsnext` skill among them, and ends with the `freeze` skill; the sentence that a session starts with `whatsnext` goes, and the sentences on the person's bare words and on a request ending "… and freeze" stay.
  The selftest holds the printed text to it.
- A task and a question are connected when either references the other: the `for` line of a card's `lines`, the check's warning on an open question whose tasks are all closed and the index's section `Needs a task or an answer` with its count of tasks read the connection from both sides, where they read the task's side alone; `flow show`'s links and back-references are as they were.
  `flow.md` and `flow-cards.md` say a reference between the two may stand on either record.
- `flow make` closes any open task, held or not, and prints nothing about the hand: the refusal `is in no hand: draw it first` goes, `drawn` and `started` staying as they were on a task never drawn, and the skill and the pages lose the rule that a task is drawn before it is made.
- A minted task gets no rank by itself, whatever it references: the placing of a task just below the ranked question it references goes, and ranks are written only by `flow rank`; a task minted for work now is drawn with `flow draw ID` and ranked at the next ranking, the refill never drawing an unranked card.
- `flow reflow --write TARGET…` rewrites each target, a file's path or a record's id, one sentence per line by the reflow the check runs, leaving the front matter as it is, and prints each file it changed; markdownlint runs after it as on any write, and a file that fails is put back as it was and refused with the lint's line, exit 1, the other targets staying rewritten.
  `--check` prints, under each line the reflow changes, the lines it would become.
  The built-in reflow leaves a sentence unsplit inside a code span fenced by two or more backticks, where its count of backticks split it; a line it left alone before, a stray backtick among them, it still leaves alone.
- `flow table` on a tree of the older model, a record with `summary` and no `title`, lays the table as `flow find` answers on it, where it stopped with a traceback and `flow --json table` printed nothing parseable.
- The built-in markdownlint configuration carries `"MD001": {"front_matter_title": ""}` and `"MD025": {"front_matter_title": ""}` beside its MD041: `title:` in the front matter matched the default `front_matter_title` of both, so a record whose body opened below `##` failed MD001 and one whose body held a `#` heading failed MD025, where both passed before v0.10.0.
- `flow set ID title` writes what the title read into the body's note in a code span, `title set; it read:` and the old title between backticks, the fence one longer than the longest run of backticks in it and padded with a space where it opens or ends with one: raw, an old title with a word in angle brackets failed MD033 and the write was reverted, and one quoting a whole sentence was split by the reflow.
- `flow doctor --fix` prints, after its edits, one line with the count of mechanical edits written and of records changed, then the count by class; under `--json` the same is `written`.
- The `flow` skill and `flow.md` name the envelope of `--json`: `flow show --json` answers the record under `records[0]`, beside `ok`, `command`, `body`, `links` and `backlinks`, and say which commands answer `records`.
- `flow set --from FILE` writes many sets in one run, its rows JSON Lines, one object a row, `{"id", "field", "value"}` with `"note"` and, on a title's row, `"to_summary": true`; `-` reads the standard input, and every field `flow set` takes is taken: after the v0.10.0 migration every title over the limit and every missing summary was two `flow set` runs, each reading every record and rebuilding the whole index; `--from` takes none of the ID, field and value, `--note` and `--to-summary` beside it, each row carrying its own.
  The tree is read once; each row is validated and applied as a single `flow set` is, the limits, the title's note and `--to-summary`'s refusals included, rows of one record in the file's order; a row whose value already stands is skipped and counted as unchanged, with no note, so the same file is run again after an interruption.
  A row refused, a line that is not JSON or a row that lacks a key or names no record or no field among them, never stops the run and leaves the other rows written; each changed record is written whole through a temporary file and a rename, markdownlint runs once over the written records, a record that fails is put back as it was with all its rows refused with the lint's line, and the index is rebuilt once, at the end.
  The closing line gives the rows written, unchanged and refused and the records changed, under it each refused row with its number, id, field and why, then each record left half written; `--json` carries `written`, `unchanged`, `refused` and `half`, and the exit is 1 where a row was refused.

## v0.10.0 — 2026-11-15

The dashboard becomes a card table: the flow's table of hands and decks, its lists and its records and the library's works, laid as cards.
A card gains what the table shows: a `title`, which is what its `summary` was, a new `summary` that explains it in a paragraph, and for an idea, a question and a task a `value`.

**Upgrading**: a breaking release for the records and for anything that reads `summary` from `--json`, which is now the explanation, the title being `title`.
Move the plugins as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, and restart; then run `flow doctor --fix`, which renames every record's `summary` to `title` and adds `summary: null` to it, and adds `value: null` to every idea, question and task, then `flow index` and `flow check`.
The doctor's two notes count the live records whose title is over 100 characters and the live ideas, questions, tasks and findings with no summary, which the project writes by hand, record by record; nothing refuses a tree not yet fixed, and `flow check` fails V3 on a record that still has no `title`.
A mint of an idea, a question, a task or a finding is refused without `--summary`, so a script or a project's instructions that mint one add it, and the positional is the title.
A project's `flow.toml` needs no `[card]` section, the limits being 100 and 500 characters and the levels `low`, `medium` and `high` where it is missing, and `flow doctor` notes the three keys `flow init` writes now.
A project's next `whatsnext` judges the value of the cards it ranks that are not judged, and its agent judges the value of every card it mints from then on.
The titles and the summaries the doctor counts are written by hand, the cards on the table first, the held cards, the ranked ones and each owner's deck, since the dashboard shows them.
Anything that read the flow's index at the dashboard's `/flow` now finds it at `/flow/index`, `/flow` being the table, and a bookmark or a script of a project's own is moved there.
A component of a project's own with no `card` in its manifest is rendered as before, as rows and fields.

The flow:

- A record carries `title`, a line of at most `[card] title_max` characters (100 where unset), never empty, and `summary`, one paragraph of at most `[card] summary_max` characters (500) on one line of the file, or `null`, in the front matter where `summary` stood: `id`, `type`, `state`, `title`, `summary`, then the rest.
  The check reads neither limit on a record already written, and a record lacking either field fails V3 as ever.
- `flow init` writes the `[card]` section with `title_max = 100` and `summary_max = 500`; a mint or a set over a limit is refused with the length, the limit and where the rest goes, the summary for a title and the body for a summary, and a newline in a summary is refused.
- The mints take the title as their positional and `--summary S`; an idea, a question, a task and a finding are refused with none, a goal and a direction may have none.
- `flow set ID title "…"` and `flow set ID summary "…"`: a title set appends `title set; it read: OLD` to the body under the date, with `--note`'s words after it, as a summary set did; a summary set keeps nothing of what it read, `--note N` appends `summary set: N`, and `none` clears a summary.
  `flow set ID title "NEW" --to-summary` makes what the title read the summary and writes no such note; it is refused where the record has a summary and where what the title read is over the summary's limit.
- The index, `flow state`, `flow show`, a row of `flow find`, `flow touched`, the notice and every refusal that named a record by its summary name it by its title, and the slug of a new file is cut from the title; under `--json` a record's keys are `title` and `summary`, and a link and a back-reference of `flow show`, and the cards `flow draw --refill` drew, are `{"id", "title"}` and carry a `title`.
- The built-in markdownlint configuration reads `title:` as the document's title, where it read `summary:`.
- `flow doctor` reads a record with `summary` and no `title` as the older model's, its line mechanical, and `--fix` renames the field and adds `summary: null`; after its lines it prints two notes that never fail, each one line with a count, `--all` listing the records and `--json` carrying them as `card_notes`: the live records whose title is over the limit, and the live ideas, questions, tasks and findings with no summary.
  The doctor's note on a key `flow init` writes now names `[card]`'s three where a project's `flow.toml` has none of them.
- An idea, a question and a task carry `value`, one of `[card] values` or `null` while nobody has judged it, in the front matter after `size` on a question and a task and after `references` on an idea; a finding, a goal and a direction carry none.
  `[card] values` is `["low", "medium", "high"]` in rising order where unset, and `flow init` writes it.
- `--value V` at `flow idea`, `flow question` and `flow task`, never required; `flow set ID value V [--note "why"]` changes it, `none` clears it, and a question's `checked` stays as it was, as after `flow set … size`; `flow find --value V` lists the cards of that value and `--value none` the cards not judged.
  A word outside the list is refused with the list at a mint, at `set` and at `find`, and `flow check` fails one in a record (V3).
- `flow doctor` reads a card with no `value` as a field the record lacks, a mechanical line, and `--fix` adds `value: null`; it writes no new line for it, and notes a `flow.toml` with no `[card] values` as it notes any key `flow init` writes now.
  The index shows no value, and nothing warns on a card not judged.
- Under `--json` every record carries `place` and `lines` beside `standing` and `pile`, calculated by one function and never stored: `place` says where a card is, `agent, 3 days` for a held card (`today` for none), `agent's deck` or `common deck` for a live card in no hand, `discard pile` or `graveyard` for a closed one, and `null` for a finding, a goal and a direction; `lines` is a list of `{"label", "text"}` pairs, only the ones that hold something, in the order `waits`, `parked`, `due`, `for`, `serves`, `answered by`, `answers`, `evidence`, `fresh` or `produced`, `served by`, in finished words with a record named by its title.
- `flow table [--top N]` prints the table as it lies, one heading a zone and one line a card, and under `--json` the key `zones`: each owner's hand (the person's first, then `agent`'s), each owner's deck in the same order, the common deck, the discard pile and the graveyard, each `{"kind", "owner", "title", "count", "note", "room", "find", "cards"}`; a hand shows all its cards, a deck its top five (`--top N`) by rank and then the oldest unranked, a pile none, and `find` is the `flow find` flags that list the whole zone and select exactly its `count` cards.
- `flow pages` answers the manifest for the table: a `card` key laying a record on a face (its `meters` scales built from `[card] values` and `[question] sizes`), a `home` key, `/flow` as the table (view `table`) with the index moved to `/flow/index`, `/flow/directions` listing the open directions, the list's `type`, `value`, `deck` and `pile` filters given as `{"name", "choices"}`, and the navigation Table, Ideas, Questions, Tasks, Findings, Goals, Directions, Index, Artifacts, Tags, Check.

The library:

- Under `--json` a card carries `lines` beside its fields, `by` (the authors and the year) and `read` (what was read), each only where it holds something; `library pages` answers a `card` key laying a work on a face.

The dashboard:

- A manifest's `card` key says how one of a component's records is laid on a face: the paths of its `id`, `title`, `summary`, `tags`, `rank`, `label`, `place` and `lines`, the `faces` (or one `face`), the `standing` as the first path that holds something, the `link` and the `meters`, each with its `label`, `field`, `scale`, `kinds` and `frame`.
  The face is 240 px wide: the band in the kind's colour with the rank, the sign and the id, the title whole, the type line, the summary folded to six lines with the first two `lines` at the foot of the box, the value as three gems and the effort as three bars, and the standing as a badge with the place.
  A card not judged has a flat frame, the lowest level a plain one, a middle level a silver one and the highest a gold one, whatever the length of the scale, the gems filling in proportion; a parked or blocked card lies on greyer paper; seven faces and a neutral one for a kind it does not know; `no summary yet` where the component has a summary field and the record's is empty.
- The manifest's `home` names a component's home page, and `/` goes to the first mounted component that names one and stays as it was where none does; the new view `table` renders a list of zones, a hand with a dashed place for each free one, a deck behind a stack of card backs carrying its count with its note and a link to the whole deck, and the piles in one row, a zone's link being the route's `list` path with the zone's `find` as its query.
- The `list` view lays cards where the manifest has `card`, with its filter form and paging as they were; a `params` entry given as `{"name", "choices"}` is a select.
  The `record` view is the card enlarged at the left with a paper panel beside it, the title as its heading, the summary whole, the body and the fields the face does not carry, and a `refs` section is a row of small cards, each the band with the id and the link's field and the title under it.
- The ground follows the browser's light or dark setting, the paper is the same in both, the page is up to 1500 px wide and nothing scrolls sideways at a phone's width; the page holds no script and fetches nothing from another host.
  `dashboard.py --selftest` plants a card for each face, each frame, the meters and a scale of another length, a waiting card, a missing summary, two of three lines, a select for `choices`, every kind of zone, the home page with and without `home`, the record's card and panel, small `refs` cards and the escaping of a title and a summary, with a second stub that has no `card`.

The `research` plugin:

- The `flow` skill's new part "Writing a title and a summary": a title says what the card is to a reader of the project with no other record open, a question's the question, a task's the act with its verb first, a finding's the claim as one sentence, an idea's the thought, a goal's the outcome, a direction's its name, never an id, a section number or a bare label of a topic as its subject and never ending with a colon; a summary is one to four sentences saying what the record states, asks or does, in which setting and what it is for, naming another record by what it is, and leaving where the thing is stated and its history to the body.
  The `method` skill refers to it where it says how a record is written, and `whatsnext` mints with `--summary`.
- The `flow` skill's new part "Judging a value and a size": the agent judges `value` at every mint of a card and `size` at a question's and a task's, and changes either with `flow set … --note` when the person says so or the work shows otherwise; the `whatsnext` skill's ranking step judges the cards it ranks that are not judged and reads value and size when it orders them, neither moving a rank by itself.
- The `dashboard` renders a component with no `card` as it did, rows and fields, and a `refs` section's items are `{"id", "title"}`.
- The `dashboard` skill describes the table, the lists of cards, the record and the `card` key; the flow's `/flow` is the table and its index is at `/flow/index`.
- The `flow` skill names `flow table` and the keys `place` and `lines`, and the `library` skill the card's `lines`.

The `formal` plugin:

- Its `handoff` and `land` skills mint the prover's task, a finding and a residue with `--summary`.

The pages:

- [The flow](docs/research/flow.md): the commands, `[card]`, the doctor and its notes, `flow table`, the keys of `--json`, and the words *title*, *summary*, *value*, *place*, *lines* and *zone*.
- [Flow cards](docs/research/flow-cards.md): the common fields, the three kinds' field lists and tables, the form and each transition's table.
- [Getting started](docs/research/getting-started.md): a first card with its title and its summary.
- [The library](docs/research/library.md): `lines`.
- [The dashboard](docs/research/dashboard.md) and its protocol: the table, the lists, the record, the face, the words *table*, *zone* and *face*, `card`, `home`, the `table` view and `zones`, `params` given as `{"name", "choices"}` and the `refs` section's small cards.

## v0.9.1 — 2026-11-13

Five changes from the consumers' first day at v0.9.0: the setup probe reads the install in a linked git worktree, the flow names an open question with every task closed as needing a task or an answer, the probe names the changelog at the release's tag, the paragraph `flow init --print-instructions` prints stops restating what the skills say, and the skills say how to tell whether a decision is the person's.

**Upgrading**: not a breaking release.
Move the plugins as [Install](docs/install.md#following-the-releases) says and restart, then run `flow index` to regenerate the index, whose section heading is renamed, before `flow check`.
A project that copied the paragraph `flow init --print-instructions` prints into its instructions may drop the three lines it no longer prints (the hand filled from the top of the ranked list, what `flow state` prints, and the steps of the two session skills in parentheses), and take the shorter ones; nothing fails where it keeps them.
At its next `whatsnext`, a project reads the person's deck against the new test of the `method` skill, and takes back the cards a test of the agent's settles.

The flow:

- The warning of `flow check` on an open question whose every task is closed reads `needs a task (`flow task SUMMARY --ref ID`) or an answer (every task closed)`, and the index's section is `Needs a task or an answer`, where both said `refine`, an act the flow has not had since v0.8.0; regenerating the index (`flow index`) writes the new heading.
- The paragraph `flow init --print-instructions` prints holds the project's bindings and the rules that stand before a skill is loaded, and no longer restates a skill's steps or a command's output: the ranked list is the schedule of the work, `flow state` prints the cold-start bundle a session reads first, and a session starts with the `whatsnext` skill and ends with the `freeze` skill.
  The sentences on the person's bare words and on a request ending "… and freeze" are as they were.

The setup probes:

- A probe run in a linked git worktree reads the install of the main work tree as its own: an entry of scope local or project whose `projectPath` is the root's counterpart in the main work tree, found from `git worktree list --porcelain` and nothing else, is read as the root's, the root's own entry first, and the entry's clause in the `pins` item says it was read for the main work tree; the probe said no plugin was installed there, and proposed an install, where the `freeze` skill sends a session to commit.
  Nothing is read where git is not on PATH, the root is in the main work tree or the main one is a bare repository's.
- The probe's line on the Upgrading paragraphs names the changelog at the tag that ends its range, the latest release, the installed one or the pins' target, where it named `blob/main`, which carries the Unreleased section and any wording revised after a tag; `main` stays only for a target that is no release tag.
  `KIT_CHANGELOG`, the constant, is the function `kit_changelog(tag)` of the pins block in both scripts.

The `research` plugin:

- The `method` skill says how to tell whether a decision is the person's: before a question is put to them, or a piece of work handed to them as their decision, the agent asks whether a test settles it, what each option does for the goal or whether the object meets the criterion as written, runs it, decides and records the decision with the test; what is correct is never their choice, a term the criterion leaves open is a question, and what goes to them is the goal and the directions, an outward act and options a test leaves apart that lead to different programmes.
- The `flow` skill's section "The session" and `whatsnext` apply it where a card is passed to the person's deck: the note names the decision and why no test of the agent's settles it, and `whatsnext` reads each card of the person's deck against the test before proposing it, taking a card a test settles back with `flow pass ID --to agent --note`, without asking, the note saying the test.
- The pages of the flow, `whatsnext`, the working rules and the research setup say the same, and the setup's step 5 and the flow's skill say what the instructions paragraph holds.

The `formal` plugin:

- `formal probe` has the two changes of the setup probes above, as it has their pins block.

## v0.9.0 — 2026-11-13

The flow's cards: ideas, questions and tasks live in decks and hands, a card's standing is calculated, and a closed card is in a pile.

**Upgrading**: a breaking release, which takes a v0.7.0 tree and a v0.8.0 one alike; a project coming from v0.7.0 reads v0.8.0's **Upgrading** paragraph below as well, since the same run of the doctor and the same steps take what it lists.
Move the plugins as [Install](docs/install.md#following-the-releases) says, `research` and, where the `formal` plugin is set up, `formal` to the same release, since its handoff skill names the flow's commands, and restart; then run `flow doctor --fix` before any other flow command.
It reads a task's state `ready` or `active` as `open`, writes an active task's and a drawn idea's `started` from their `drawn` date (both stay held, in their owner's hand), moves a closed task's `drawn` to `started` and clears it, and adds `started` to the three kinds of card, `owner` and `drawn` to a question and `rank` to an idea, each `null`; a ready task had no owner and is in the common deck, and a task returned before the upgrade lost its date with the return, so its `started` stays `null`.
The doctor's line on a decision task now says the pass: `flow pass T --to OWNER --note …` in place of a park.
Then settle the lines it leaves for the hand, read each parked card once (`flow find --parked`), one whose reason names the person's decision being unparked and passed to the person and the rest staying parked, and put each held card through `whatsnext`'s review, kept, returned with `flow return ID --note`, or passed with `flow pass ID --to OWNER --note`.
No line of the doctor's guards these steps, so they are the hand's own; run `flow check`, and only then mint.
The words a project's instructions and scripts change: `--state ready` and `--state active` are refused, a task's state being `open` (`flow find --ready` lists the cards a refill may draw, `--held` those in a hand, and a rider is read with `flow find --tag rider --ready`), so a script that reads a task's `state` of `ready` or `active` reads `open` and the standing, and a closed task's work date is its `started`, its `drawn` being cleared; `flow return` takes `--note`, required now; `flow remove` refuses a started task, which `flow abort` closes; `flow rank` takes an idea; `flow draw` takes a question as it takes a task; and `flow block` and `flow park` take a held card, which they return to its owner's deck, where the refusal "is active: return it first" stood.
The paragraph `flow init --print-instructions` prints for a project's instructions says the agent's hand is filled from the top of the ranked list and a session works its hand, where it said a session works from the top, so a project that copied it into its instructions takes the new one.
Where the `formal` plugin is set up, its handoff no longer draws the prover's task as a matter of course: the task is minted into the agent's deck where the hand holds the question, and its draw for a prover that runs beside the session is a deviation the person rules, or a standing ruling the project's instructions carry, so a project's own instructions that tell the agent to draw it say that ruling.

The flow:

- Cards, decks and hands: an idea, a question and a task are cards, and a finding, a goal and a direction are held by nobody.
  There is one common deck and one deck for each owner of `[hand]`; a card's `owner` is its deck (`null` for the common one, `common` in the commands), and its `drawn` its hand, the date of the present hold.
  A new card lands in the common deck unless it is minted `--for` an owner, and a card that leaves a hand stays in that owner's deck.
  A `[hand]` that names an owner `common` is refused when `flow.toml` is read.
- The state and the standing: `state` stores a card's life only, so a task is `open`, `done`, `aborted` or `removed` as an idea and a question are open or closed, and a live card's standing is calculated, `held`, `parked`, `blocked` or `ready`, printed by `flow show`, `flow find`'s rows and `flow state`; a card both parked and blocked reads `parked, blocked`.
  `started`, a new field on the three kinds, is the date of the card's first draw, kept through a return, a pass and the closing, where a closed task's `drawn` was kept until now.
- `flow draw` takes an idea, a question or a task whose standing is ready, from the common deck or the owner's own, and writes `owner`, `drawn` and, the first time, `started`; a card in another owner's deck is refused with `flow pass` named.
  `flow return ID --note "…"` puts a held card back into its owner's deck, `owner` kept.
  `flow pass ID --to OWNER|common --note "…"` moves any open card, held or not, between decks, out of its hand, the note written into the body as `passed from A to B: …`.
  The three kinds count alike against a hand's limit.
- `flow block` and `flow park` on a held card return it to its owner's deck in the same command and say so, and the card stays there after the block clears until a draw; an idea is never parked or blocked.
- `flow rank` takes an open idea beside a question and a task, in every form, and an idea's closing clears its rank.
  A task minted with `--ref` of a ranked question takes the question's place: it is ranked just below it and below the run of ranked tasks directly under it that reference it, the rest moving down, and the mint prints `ranked task-0013 3` and each `re-ranked`; the agent may put it elsewhere or off the list.
- The closings: every closing clears `owner` and `drawn` and keeps `started`, and `flow reopen` brings a card back into the common deck; `flow abort` takes a started task, held or not, and `flow remove` refuses a started one and names `flow abort`.
- The piles: a card closed with success is in the discard pile (a task done, an idea consumed, a question answered or impossible) and a removed or broken one in the graveyard (any card removed, a task aborted, a question wrong); no file moves for a pile, `flow find --pile discard|graveyard` lists one and `flow show` names a closed card's pile.
- The views: `flow find` has `--ready`, `--held`, `--parked` and `--blocked` reading the three kinds, `--deck NAME` (an owner's cards in no hand, `--deck common` the common deck's) and `--pile`; `flow state` prints each owner's hand in full with its cards' ages, each owner's deck with every card's standing and the common deck as a count, and `flow state --check` prints each held card with its drawn date and its age in days; the index's `Hand` section gains each owner's deck, `Next (ranked)` marks a held card with its holder, and `Ready` lists the open tasks in no hand, each with its deck where it is an owner's.
- The check: V9 reads the new model, a held card being open, with its owner and its `started` date and no parking and no block (whether or not the block holds), a closed card having neither owner nor drawn date, and a hand's limit counting the three kinds; V3 reads a task's `ready` or `active` as an older model's state, V14 holds an idea's rank to the same rule, and V20 reads `started` as a date.
- `flow doctor` reads a v0.8.0 tree as above, and `flow init`'s `[hand]` comment counts cards.
- `flow draw --refill --owner O` fills a hand by rank: from the top of the ranked list it draws every card whose standing is `ready` in the common deck or O's own, until the hand's limit, and prints each card drawn, each ranked card it passed over with why (`parked`, `blocked on …`, `in owner's deck`, `held by owner`) and the hand as `3 of 4` with the room left; an unranked card is never drawn by it, a hand with no limit and `flow draw ID --refill` are refused, a hand already full draws nothing and says so, and under `--json` the answer has the lists `drawn` and `skipped` and the hand's `count`, `limit` and `room`.
- The flow skill's section "The session": a session is dedicated to its hand and works the held cards one by one until each is closed or walled, then freezes, reports and stops; every card minted on the way goes to a deck and not to the hand; a question may be answered with no task, and a task it spawns may be a side story; a design round on a question is the held question itself, its record a dated note on it, a round on no question staying a task tagged `design`; where the agent needs the person's answer it asks, and a card the person postpones is passed to their deck; parking is for a card set down by decision; and a deviation from the session, drawing a card in its middle, taking another after one that took little effort or drawing a task for a prover running in parallel, is the person's to rule, a card it draws counting against the hand's limit.

The `research` plugin:

- `whatsnext` reviews every held card first, keeping it, returning it with a note or passing it with one, then reads the inbox, takes the inventory (`flow find --ready`, `--held`, `--deck`, `--state open`), ranks the three kinds of card, does the intake, refills the agent's hand with `flow draw --refill --owner agent`, explaining a hand left under its limit in the log entry from the lines the command prints, names the person's deck in rank order and what the person's hand holds, proposes additions to the person's hand in one multi-select question, and draws into it only on the answer; it reports both hands after.
  A card waiting on the person's decision is passed to the person's deck and never parked for it, and a question at the top of the list is drawn and worked as it stands, no task minted to hold its place.
- `freeze` names, for each card the session's hand holds, what the session did on it, a card left untouched being returned or passed with a note, and its `flow state --check` prints each held card with its drawn date and age.
- `design` takes a round on a question as the held question itself, its record a dated note on it (`flow note Q --body FILE`), and mints tasks where a piece of the work is too big; a round on no question stays a task tagged `design`.

The `formal` plugin:

- The `handoff` skill and its page say the prover's task in the cards' model: a task the agent's hand holds is handed over as it is, a hand that holds the question has the task minted into the agent's deck (`--for agent`), and its draw for a prover running in parallel is a deviation from the session, proposed to the person and drawn on their word, a project's instructions possibly carrying a standing ruling; the drawn task is held, not active, counts toward the hand's limit and is closed by the landing; the riders are read with `flow find --tag rider --ready`.
  The `land` skill says that the made task leaves the agent's hand and its deck, and that a task never started is removed where a started one is aborted.
- The `formal-init` skill and its page name the `land` skill where the probe compares the generator with its copy, as the step that replaces it already did.

The pages:

- The pages of `whatsnext`, `freeze` and the working rules, the overview pages and the flow's glossary say the session and the refill.
- The flow's three pages and the dashboard's styles say the cards' model: a state's word is `open` for a task, the standing is `held`, `parked`, `blocked` or `ready`, and the dashboard's list gains a standing column and the `--ready`, `--deck` and `--pile` filters.

## v0.8.0 — 2026-11-13

The flow's model made robust before v1.0, from a review of every operation and every card's states: five links, `references` the general one with no rule beside `answered_by`, `blocked_by`, `serves` and `consumed_by`, each with its own; one mint per kind, each the kind's name; a question's closing its own act, refused for no task that names it, and undone by `flow reopen`; an idea's closing its own act as well, its `consumed_by` filling while it is worked; a finding found false removed; a block calculated from what it waits on; and a transition naming the records that refer to the one it changed, for the session to decide on.
The flow is freed of the prover as well: it asks the `formal` plugin about its formal evidence over one protocol (`formal resolve`, with `formal rows` the one read of the manifests outside the plugin) where it read the manifests itself.
And the setups name what an upgrade asks: `/formal:formal-init` takes the Lean step of a stale generator, the research setup points at it where `formal.toml` stands, and a freeze's State paragraph never states the gates or the push.

**Upgrading**: a breaking release.
Move the plugins as [Install](docs/install.md#following-the-releases) says and restart, then run `flow doctor --fix` before any other flow command: it brings a v0.7.0 tree to this model, renaming `derived_from` to `references` and `blocked` to `blocked_by`, folding a question's `parent`, a task's `requires` and a finding's `depends_on` into `references` and a question's `direction` into `serves`, now a list, appending the words of `criterion`, `dod`, `horizon`, `why_now` and `first_move` to the body as dated lines, making a question's `kind: conjecture` and a task's `rider: true` tags, giving every finding `state: standing`, and filling each idea's `consumed_by` with the records that name it in `references`, read as the fix leaves them; then settle the lines it leaves for the hand, run `flow check`, and only then mint, the migration's own task among the mints.
Nothing refuses on a tree not yet fixed: `flow check` fails V3 on each field of v0.7.0's model until the fix has run, and no transition asks whether it has.
A block on words holding a date stays words, which hold until removed by hand; a date waited on is an item written alone, `--on 2026-12-01`, and `flow doctor` and `flow doctor --fix` name each such record, with or without `--all`, under `--json` in the list `remarks`.
The commands that went, each with its new way: `flow capture` is `flow idea`; `flow frame` is `flow question`, `--ref ID` for an idea, a finding or a question it comes from, `--source PATH` for a document, and `flow consume IDEA` once an idea is fully processed; `flow refine Q` is `flow task "…" --ref Q` for each task and `flow question "…" --ref Q` for a sub-question; `make --task`, `--question`, `--idea` and `--tag` are the follow-ups minted after the make with `--ref T`; `--from` and `--depends-on` are `--ref`; `--criterion`, `--dod` and `--horizon` are words in the body, and a rank's `--why` and `--first-move` words in the log entry; `--direction` and `flow set Q serves` are `--serves` and `flow serves Q +G -D`; `--kind conjecture` is `--tag conjecture`; `flow set T rider on` is `flow tag T +rider`; a finding's evidence is `--evidence FORM:TARGET…`; and `flow make` requires `--resolution FILE`.
A project's own scripts that read `derived_from`, `depends_on` or `blocked` read `references` and `blocked_by`, and under `--json` a `giveup` or a `drop` no longer carries `released`, the list `notices` naming the referring records instead.
`flow.toml` loses `[evidence] manifest`, `manifest_roots` and `manifest_extension`: the manifests are `formal.toml`'s `[manifest] files` alone, `flow doctor` names the three lines to delete by hand, and nothing refuses on them meanwhile.
The flow no longer reads a text file of `Module.Path name` lines: it asks `formal resolve --protocol` of the `formal` plugin, and a project whose `formal` evidence the flow resolved from a manifest it bound itself, with a prover of its own or no `formal.toml`, binds a command that speaks the protocol under `[evidence.resolvers]` (the flow's page has it), else those items are reported unchecked.
A project's own script that parses a manifest reads `formal rows --json` instead, and one that checks a list of names runs `formal resolve`.
A project where the `formal` plugin is set up then runs `/formal:formal-init`: it re-checks the setup and takes the Lean step, replacing the workspace's `DeclManifest.lean` with the release's copy on the person's word where they differ and regenerating each manifest with the project's `generate` commands, and the research setup's upgrade section now says to run it where `formal.toml` stands; the release's generator is the one v0.7.0 shipped, so a project that took that step then has nothing to replace.

The flow:

- The links: `references` on every kind, a list of records in any state, a removed one included, written at any mint with `--ref ID` and changed with `flow ref ID +X -Y`; it obliges nothing, and the check holds it to existence alone.
  `answered_by` stays one finding; `blocked_by` is the block renamed; `serves`, a question's list of goals and directions, takes the `direction` field in and is changed with `flow serves Q +G -D` on any open question, ranked or not; `consumed_by` stays an idea's and is exactly the records that name it in `references`, whatever the idea's state, written by the script with the reference at any mint with `--ref IDEA` and by `flow ref`; a fresh idea is an open one whose `consumed_by` is empty.
  Reaching or giving up a goal and dropping a direction clear nothing on the questions serving it.
- The mints: `flow idea`, `flow question`, `flow task`, `flow finding`, `flow goal` and `flow direction`, each `flow KIND SUMMARY` with `--ref`, `--tag`, `--source` and `--body FILE`; `flow question` takes `--serves ID` and `--size`, standing alone where nothing is given; `flow finding` takes `--evidence FORM:TARGET…` and `--answers Q`.
  A mint with `--ref IDEA` lists the new card in the idea's `consumed_by` and reports the idea as changed beside it; no mint closes an idea.
  `flow make` and `flow abort` mint nothing, and the words `capture`, `frame` and `refine` are answered with the new way.
- The fields that go: `derived_from`, a question's `parent`, a task's `requires`, a finding's `depends_on` and a question's `direction` (links now); a question's and a goal's `criterion`, a task's `dod`, a goal's `horizon`, `why_now` and `first_move` (words in the body: a question's body says what counts as an answer, a goal's what reached means and how far out it lies, a task's what done means); a question's `kind` (the tag `conjecture`) and a task's `rider` (the tag `rider`, which `flow find --tag rider --state ready` reads).
  A rank is a number alone; `flow set` takes `summary`, `size`, `due` and `after`, and a summary set keeps what it read in the body, dated.
- The closings: `flow answer Q --by F` closes an open question answered by a finding that exists, as `flow impossible` does; no closing of a question is refused for an open task that names it.
  `flow reopen Q --reason R` brings any closed question back to open, its answer and its closing cleared and a dated note keeping what it was, and is refused on a question tagged `do-not-reopen`, which the agent asks the person about.
  A finding has a state, `standing` or `removed`: `flow remove F --reason R` removes one found false, its card kept and out of the index's lists and counts, its evidence no longer resolved.
  `flow make` requires its resolution and refuses an empty one.
  An idea's closing is its own act: `flow consume IDEA` closes an open idea that is fully processed, its `consumed_by` kept and its hand cleared, and is refused on a fresh one, an idea that produced nothing being removed with a reason.
  `flow reopen IDEA --reason R` brings a consumed idea back to open, its `consumed_by` kept and a dated note recording that it was consumed; a removed idea stays final, and `flow ref CARD -IDEA` is refused only where it would take the last card out of a consumed idea.
- The notice: a transition that changes a record's state, or parks, unparks, blocks or unblocks it, prints under it the records that refer to it by any link, each with its state, `refers to it, may need a follow-up: task-0002 (ready)`, under `--json` the list `notices`; it refuses and fails nothing.
  An idea is named for a card it produced only where that card ends badly or comes back, a question closed wrong, removed or reopened, a task aborted or removed, a finding removed; `flow consume IDEA` prints no notice.
- Blocked is calculated: a record is blocked while an item of its `blocked_by.on` holds, a record until it is settled, a date written alone until that day, words until removed with `flow unblock ID --on "…"`; `draw` reads it and clears a block that no longer holds, `block` refuses an item that would never hold, including one written `YYYY-MM-DD` that is no day of the calendar, `--due` takes only a day of the calendar, and the check's warning on a block whose blockers closed or whose date passed goes, with the search for a date inside words.
- `flow park`, `flow block` and `flow unblock` on a question set its `checked` to today; `flow checked` is refused on a closed question; `flow rank --set` prints each record as `ranked ID N` or `unranked ID (was N)`, under `--json` the lists `ranked` and `unranked`.
- The check: V5, V8, V13, V16 and V22 go with what they checked; V2 reads the links, V3 a finding's state and every field of v0.7.0's model, and V14 no longer asks a ranked record for a why-now and a first move; V17 holds an idea's `consumed_by` to the records that name it in `references`, both ways, and a consumed idea to at least one.
- The index lists each goal by its summary and each direction with its date, each with the open questions serving it, the ranked list with what a question serves and its waits, and no why-now, first move or rider line; `flow find` loses `--from`, `--requires`, `--depends-on` and `--kind`, `flow show` and `flow graph` read the five links, and `flow find --blocked` lists the records whose block holds today; the `Heap` says of each open idea it lists `fresh` or `produced N` and counts the fresh ones.
- `flow return` on a ready task says it is in no hand, as for an idea; a refusal names a kind with its article, "is an idea, not a question".
- The flow is freed of the prover: it keeps an evidence item's syntax, `form:target`, and resolves what it owns, a path of the tree, a document's anchor, a URL's shape, and a form whose targets another tool owns is asked of that tool, as the library is asked `keys`.
  The flow runs the form's resolver once with every item of the form on its standard input and reads one JSON object back, `{"protocol": 1, "items": {TARGET: {"ok": true} | {"ok": false, "why": …} | {"unchecked": …}}}`; an answer in another protocol leaves the items unchecked with that reason, and a resolver that does not answer leaves them unchecked at a mint and fails `flow check` once, V6 with no record.
  `formal` evidence is asked of `formal resolve --protocol`, found as the library is: `[evidence.resolvers] formal = […]` in `flow.toml`, the whole command, else the `formal` plugin installed beside the research one, else `formal` on PATH, the last two only where a `formal.toml` stands at the root; with none found, or `formal = []`, the items are unchecked.
  Another prover, or a form of a project's own, binds its command under `[evidence.resolvers]`, any form but `statistical`, `peer-reviewed`, `stated` and `reference`; the targets of such a form are the resolver's, so the flow reads no path out of them.
- `flow.toml` has no `manifest`, `manifest_roots` or `manifest_extension`, and `flow init` writes a commented `[evidence.resolvers]` in their place; `flow doctor` names the three keys for the hand.
  `flow check`'s coverage line says, for each form asked of a resolver, the route that answered or why none did, where it said "declaration evidence via …"; under `--json` `coverage.resolvers` replaces `coverage.manifest`.

The `research` plugin:

- `freeze`'s step 1 says the State paragraph states where the work stands and the next move, and never the gates' result or the push, which are facts about the commit and go in the turn's report, step 6.

The setup:

- The probe's `upgrade` section ends, where `formal.toml` stands at the project root, with one line that the `formal` plugin is set up here and `/formal:formal-init` is to run too, no step of its own and nothing of the plugin's files read; under `--json` it is `upgrade.formal`, the line or null.

The `formal` plugin:

- `formal resolve TARGET…` says whether each target, `Path.lean#name`, `Path.lean` (a module) or a name with no path, is a declaration or a module of the manifests, `-` reading the targets from the standard input: a line for each that does not, then the count, exit 0 where all resolve, 1 where one does not and 2 where it could not run; `--public` also fails a name whose every reading is a private declaration.
  It answers `--protocol` for the flow with the rules the flow lost (the path-to-module rule, the names a declaration answers to, the rows that name a declaration), over the strict reader, so a row matching no kind is exit 2 and nothing is absorbed into another kind.
- `formal rows --json` prints every row of the manifests in their order with its `kind`, `file`, `line` and `module` and the kind's own fields, under a schema number, the one read of the manifests outside the plugin: a new kind is a new value of `kind`, ignored by a reader that does not know it; without `--json` it prints each manifest's count per kind, and a row matching no kind is exit 1 with its file and line.
- `formal init` and `formal probe` no longer read `flow.toml`'s `[evidence]`: the manifests are named by the kit's defaults, one for a package or `<package>-decls.txt` for several, and the probe has no item on the flow's evidence.
- `/formal:formal-init` names the Lean step its probe already sees: a workspace's `DeclManifest.lean` that differs from the `land` skill's copy is replaced on the person's word, where it was copied only where absent, and each manifest is regenerated with the project's `generate` commands.

The pages:

- The project card's summary is one quoted value with a colon where a dash stood.

## v0.7.0 — 2026-11-09

The consumers' first sessions at v0.6.1, a setup re-run after an upgrade, a `whatsnext`, a `freeze` and a migration check: the release a project's setup was last brought to is a committed line of its bindings, which an older script refuses to write under; the setup probe reads what the instructions file holds and names a pin file with uncommitted changes; the inits print their paragraphs without writing; `flow rank --set` orders without asserting a read; a freeze is invoked as a request of its own, its steps a checklist; the skills that stand for a command are called by the person's bare words every time; `formal readback` reads what a statement uses from the elaborated environment, through the manifest; and the `formal` plugin stands on its own.

**Upgrading**: move the plugins as [Install](docs/install.md#following-the-releases) says and restart, then run `/research:research-init` once: the section of the instructions file holding the records rules is `## Records and method` with `### Reviews` inside it, and its probe names the step to rename an earlier `## Research records` or to move a section of the project's own and its Reviews there, which the setup does on the person's word; the verify step writes `[kit] release = "v0.7.0"` into `flow.toml`, which `flow doctor` names for the hand until it is there.
A project with a Lean workspace then copies the `land` skill's `scripts/DeclManifest.lean` over the workspace's copy (`/formal:formal-init` names the step) and regenerates every manifest, since `formal readback` reads a `uses` section the earlier generator did not write and refuses a manifest without it.
Nothing in the records changes.
A project whose plugins are at v0.7.0 on one machine and behind on another sees the flow's writes refused and `flow check` report the mismatch as a problem there, with the commands that move the plugin; its remote hooks' `rev`, committed, follows the commit that moved it.
The `formal` plugin no longer needs the research setup: a project may run it alone, and the two plugins are kept at one version by the pins step.

The flow:

- `[kit] release = "vX.Y.Z"` in `flow.toml` is the release the setup last brought the project to: `flow init` writes it at the running plugin's version (`--force` keeps the one a `flow.toml` holds), the setup's verify step moves it, and a value that is no `vN.N.N` is refused when `flow.toml` is read.
  The script reads its own release from the flow skill's `SKILL.md` beside it, or from the package the remote hooks install.
  Where the marker is newer than the script, the project was migrated on another machine or checkout: every write (a transition, `init --force`, `doctor --fix`, `log add`, `index`) is refused and `flow check` reports the mismatch as a problem, exit 1, naming both releases and the commands that move the plugin; the reads answer, with a warning on the standard error.
  Where it is older, `flow state` prints one line first, to run `/research:research-init`; a `flow.toml` without the line is a thing for `flow doctor`'s hand, never mechanical.
- `flow rank --set ID…` writes the order and no `checked` date, where it refreshed every ranked question's: a question it only moved is re-ranked only, left out of `flow touched` and not asked of the log's entry; `flow rank ID N`, a judgment about one record, still refreshes it, and `flow checked ID…` records a read.
  The v0.6.0 entry that chose the refresh stands as history; no date already stamped changes.
- `flow init --print-instructions` prints the paragraphs for the instructions file, for the bindings as they stand (the records directory and the log read from `flow.toml` where it exists), and writes and refuses nothing, so an existing section is compared with them.
- `flow doctor` notes, after the things for the hand and never failing, each key `flow init` writes now, set or commented, that the project's `flow.toml` has neither set nor commented, as an earlier init wrote it (`[paths] log_archive`, `[evidence] statement_words`, `[evidence] row_id` for a file of v0.5.0), with its default and the command that reads it; under `--json` the list `notes`.
- Every `--body` and `--resolution` says `FILE` in its help, and `-` reads the text from the standard input, as `flow log add -` does, so a one-off body needs no scratch file; inline words are refused as a file not found, as before.
- `flow state --check` prints the steps that are the session's own as a checklist the freeze's report answers — the conversation's inventory, the sweep by meaning, the agent's memory checked, the gates by exit code — where it printed one line naming two of them; under `--json` the list `session_steps`.
- The paragraph `flow init` prints says that "whatsnext" and "freeze" mean the `whatsnext` and `freeze` skills, called every time even if one ran earlier in the session, and that a request ending "… and freeze" is two requests.

The `research` plugin:

- The descriptions of every skill that stands for a command the person can give more than once in a session — `freeze`, `whatsnext`, `research-init`, `audit`, `scrutinize`, `attribution`, `design`, `debug`, and the `formal` plugin's `formal-init`, `handoff` and `land` — end with a line naming the person's bare words for it (for `freeze`, 'freeze', 'save the session' or 'park the session') and saying they mean this skill — call it every time, even if it ran earlier in the session, and take every step; a skill loaded earlier is not read again by the harness, so the line asks for the call, not for a re-read.
  `freeze` says so at its head, and its report answers the checklist `flow state --check` prints; `whatsnext` no longer answers "what is on the table", which asks for a report and not a re-rank.
- `freeze`'s step 5 checks for unstaged changes outside the paths it commits and, where there are some, commits from a `git worktree` of its own taken in by `git merge --ff-only`, or says the hook runner is about to stash them; its step 3 sends a stale claim the session may not correct to an idea or a task with the place and the proposed edit, named in the log entry.
- `whatsnext`'s step 4 says `--set` orders only, and that a list whose ranked records have not changed since its last refresh is left as it is, the log entry saying so with that refresh's date; step 5 records the read of each question opened with `flow checked`.
- The review skills read their part under a `### Reviews` heading inside the instructions file's `## Records and method` section, the setup putting it at the end of that section; each part names which documents a review may correct in the session and which it reports and asks first about, and a correction follows it.
- `audit` runs the hooks of `.pre-commit-config.yaml` as its gates by default, with those its part names, and holds a negative-coverage sentence to the artifact at its committed state; `attribution`'s traps check a claim of absence or presence in an upstream at its committed state or live, never at a working tree.
- `library init --print-instructions` prints the paragraphs for the instructions file for `library.toml` as it stands, writing nothing.

The setup:

- The probe's `upgrade` section gains a `setup` step reading `[kit] release` against the installed release: behind, the **Upgrading** paragraphs of each release after the marker up to the installed one and the setup, whose verify step moves it; ahead, the moves of this plugin; `--` where `flow.toml` has no such line, the pins' releases from the oldest pin standing in; once the marker is read, the `pins` step names only the releases after the installed one up to the latest.
- The probe reads what the instructions file holds, not that it exists, and by its headings exactly: `instructions section`, a `Records and method` heading (a trailing parenthesis such as "(author, 2026-09-14)" allowed, at any level), by file, heading and line, the earlier `Research records` named as a step to rename; and `reviews part`, a `Reviews` heading inside that section with the heading above it, one outside it named to be moved in; no words of a section are guessed from; an `instructions` upgrade step is pending in a project already set up that has no `Records and method` section, and while documents with a References section exist and the part does not.
- The `records` step relays the count of the optional keys `flow doctor` notes.
- The pins name a pin file, `.claude/settings.json` or `.pre-commit-config.yaml`, with uncommitted changes, since a clone reads its committed pin, and the latest release is asked once more, at ten seconds, after a timeout.
- `/research:research-init` writes the section `## Records and method` — the data and how the project works with it: the tools, the records discipline, the session procedures, the project's specialization of the method — with `### Reviews` inside it; where the records rules stand under another heading, found by the agent reading the file, it proposes once, on the person's word, to rename or move that section and its Reviews into place; it compares an existing section with what the inits print under `--print-instructions`, asks with the reviews part which documents a review may correct and which gates an audit runs, and moves `[kit] release` at its verify step once the steps the probe listed are taken.
- [Install](docs/install.md#following-the-releases) says what the marker is, the order of an upgrade with it, and how a checkout on a machine whose plugin is behind resolves.

The `formal` plugin:

- `formal readback` reads what a statement refers to from the compiled project, not from its text: `DeclManifest.lean` writes a trailing `uses <module> <decl> <const>` section, for each counted declaration the project declarations its elaborated type uses and, for a definition, its value too, a structure projection mapped to its structure through the environment's projection info (so a binder's `L.missCount`, an inherited field, dot notation and a class method all reach a declaration), a constructor, a recursor or a generated helper to the declaration it belongs to, an upstream name dropped; the header line `# uses rows: N` says the section was written.
  The packet follows those rows to the depth and reads the source only to show each block; a declaration used that no line of its file declares by name (an instance Lean named, a derived one) is listed, not shown; a manifest without the section is refused, exit 2, with the command that regenerates it; the heuristics that matched tokens, binder types and `extends` clauses in the text are gone.
  `flow` skips a `uses` row where it reads the manifest for evidence, as it skips a `hypothesis` row; an older `formal` refuses a manifest that has the section, a reason the plugins move together.
- `formal probe` is independent of the research setup's marker: it reads no `[kit] release`, makes no `setup` proposal, and says, as information and never a refusal, that no `flow.toml` is there; the two plugins are kept at one version by the shared `pins` step.
- The formal plugin runs on its own: `formal init` fills `[handoff]`'s `records`, `id_prefixes`, `meta_names` and `key_patterns` from `flow.toml` and `library.toml` only where they exist and leaves them empty otherwise, `formal-init` binds the flow's `[evidence]` only where `flow.toml` exists, `handoff` mints the task and reads the riders only where the flow is set up, `land` closes the records, writes the entry and runs `/research:audit` only where the research plugin is set up (the landing is otherwise recorded by the document rows and the commit), and `/research:research-init`, finding `formal.toml`, binds the flow's evidence to its manifests or proposes running `/formal:formal-init` again; "needs the research plugin's setup first" is gone from `formal-init`.
- `formal init --print-instructions` prints the paragraphs for the instructions file for `formal.toml` as it stands, writing nothing.

## v0.6.1 — 2026-11-08

A marketplace follows the releases: the kit keeps a branch `latest` that each release moves to its tag, and a project's marketplace at `ref` `latest` gets every release from a marketplace update, never the default branch's unreleased work, where it was pinned to a tag it moved by hand.

**Upgrading**, in Claude Code, once: edit the marketplace's `ref` to `latest` in the project's `.claude/settings.json` and in `~/.claude/settings.json` where the user's settings declare it, run `claude plugin marketplace add 'lividgreen/research-kit#latest' --scope project`, then `claude plugin update research@research-kit --scope project` and the same for `formal@research-kit`, and restart; [Install](docs/install.md#following-the-releases) has the steps, and the setup probe names them.

- The release workflow moves the branch `latest` to each release tag by a fast-forward, after the GitHub Release is made; a resend for an older tag leaves it where it is.
- The setup probes (`setup.py probe` and `formal probe`) read a marketplace at `latest` as following the releases, no pin to compare, its step for a plugin behind the latest release `claude plugin marketplace update research-kit`; a marketplace at a tag, the latest one included, or at no ref is off, its steps the `ref` edited to `latest` and the marketplace added at it; a remote hooks' `rev` behind is moved by `prek autoupdate` or `pre-commit autoupdate`.
- [Install](docs/install.md), the READMEs, the setup skills and their pages add the marketplace at `latest` (`#latest`, Codex's `--ref latest`), and "The plugins at the hooks' tag" is "Following the releases".

## v0.6.0 — 2026-11-08

The two consumers' first sessions at v0.5.0, a post-upgrade check and a first `whatsnext` and `freeze`: the freeze no longer holds the log to a renumbering, an entry may name a range of ids, an evidence item is replaced or retired by the CLI, a filter for the findings resting on one form alone, and the checks' summaries read as sentences; and from the first consumer's cut of its layers over the kit, the setup probe stating only the hooks pin it read, the built-in reflow leaving the common abbreviations unsplit, `formal cite --json`, and three review skills, an audit across the documents, scrutiny of one argument and an attribution check against a named result's primary source.
**Upgrading**: no step is required, the records and the bindings being unchanged; a project set up before that will use the review skills runs `/research:research-init` once, which re-checks the setup and forms the `### Reviews` part of its instructions with the person.

The flow:

- `flow state --check` no longer asks the log to name a record whose only change is its rank: one `flow rank T 7 --insert` renumbers every ranked record below it, which the session did not work on, and each failed the check until the entry named it; a record whose file differs from the base commit's in `rank` alone is left out of `flow touched`'s list and `--ids`, printed on one line at the end (`re-ranked only: id, id, …`) and listed under `--json` as `reranked_only`, while a moved record whose summary or body changed too is held as before, as is a question `flow rank --set` names, whose checked date it refreshes, a review the entry names, and a record whose rank did not change (re-saved with only its quoting changed, say) is not so labelled but stays an unnamed change.
- The log's entry may name a range of ids, `finding-0015…0035`, with an en dash or three dots for the ellipsis, written with no spaces around it: it names every id of that prefix and digit width from the first number to the second, where the check read only the ids written out; a range whose second number is smaller than the first, such as `finding-0035…0015`, names only the first id, which is written out.
- `flow evidence F --replace OLD NEW` swaps an evidence item for another, NEW resolved as an added item is, and `flow evidence F --retire OLD --reason R` removes one, so a finding whose file a later change deleted is mended by the CLI rather than by the hand in the front matter; each writes a dated note into the finding's body as `flow note` does, so the record keeps what the evidence was, OLD not among the items is refused naming them, a retire that would leave the finding no evidence is refused, since V6 fails a finding with none, and an item a hand-edited finding holds twice is acted on once, the first occurrence swapped or removed and the other kept.
- `flow find --form` is repeatable, a finding listed when it carries every form given, and `--only` holds its forms to exactly those given, so `flow find --form stated --only` lists the findings resting on `stated` alone, which the `whatsnext` skill's step 3 now asks for where `--form stated` listed every finding carrying the form.
- `flow find --kind` takes only `question` or `conjecture`, as `flow frame --kind` does, with a help line, where any word was taken and listed nothing; the refusal comes from the command and not from the argument parser, so a caller that reads the page under `--json`, the dashboard's filter among them, still gets an answer to parse.
- `flow check`'s coverage line reads an unbound manifest or register as a sentence (`declaration evidence unchecked (no manifest bound)`, `probe evidence unchecked (no register bound)`), and, where the manifest or register is bound and its file is absent, `unchecked (manifest X not found)` or `unchecked (register X not found)`, not `NOT CONFIGURED` in either case; its library line reads `none bound` where no library is bound, and says its count is the keys cited from the records, with the number of records citing, and that the documents the library's scan binds are not read there, so a project whose records cite nothing and whose scan binds citing documents no longer reads as a dead library.

- The built-in reflow no longer splits a sentence after the common scholarly abbreviations (`cf.`, `e.g.`, `i.e.`, `vs.`, `et al.`, `Prop.`, `Thm.`, `Lem.`, `Def.`, `Eq.`, `Fig.`, `Sec.`, `Ch.`, `No.`, `Vol.` and their plurals), so `By Prop. 3.4 and Thm. 2 it holds.` is one line to `flow reflow --check`, while a single capital initial such as `Theorem A.` still ends a sentence; a project whose prose carries others, a journal's `Amer.` and `Math.`, binds its own reflow module, and the library's copy of the splitter changes with it.

The `research` plugin:

- `library check` and `library entries` say "no document bound" in a sentence where `[entries] documents` is empty, in place of "of NO DOCUMENT CONFIGURED", and `library check` says "no store bound", "no path bound" and "no directory is bound" where it printed `NOT CONFIGURED`, `NO PATH CONFIGURED` and `NO DIRECTORY CONFIGURED`.
- The `whatsnext` skill and its page say what the draw does when the top of the ranked list is a question: the agent refines it into the task that is its first move (`flow refine Q --task "…"`) and draws that, or leaves the hand as it is where the question waits on something the hand cannot do.
- The `freeze` skill says that an entry's range of ids is read and that a record only re-ranked need not be named.
- [The flow](docs/research/flow.md) and the flow skill say that a task serves a goal only through the question it came from: one meant to serve a goal is framed from a question that serves it (`flow frame … --serves G`, then `flow refine Q --task "…"`), and a task minted from no question stands alone, its link to a goal prose in its body; a `derived_from` naming a goal is not read as a route.
- [Install](docs/install.md), under "Outside the agent", says a project on the plugin install that wants a Makefile target writes its own runner locating the script under the plugin cache at the pinned version, and that the kit ships none.

- The setup probe states only the hooks pin it read: it reads `.pre-commit-config.yaml` by its lines, a comment naming research-kit no longer counting as the kit's hooks, and tells three forms apart, a hook repo naming the kit, `repo: local` hooks whose entries run the installed plugin's scripts, and neither; for local hooks `pins at one tag` says that no hook pins the kit by `rev` and that the hooks follow the plugins' pins, the init leaves such a file as it is, and the `kit:` line gives the plugin's version and release tag where it called the tag the hooks' pin.
- [Install](docs/install.md) describes that install-run form beside the remote hooks: a plugin-install project wanting one version everywhere writes its hooks as `repo: local`, `language: system`, each entry its own runner followed by the script's command, the marketplace `ref` then the one pin.
- The skills write `agent` and `owner` for the two hands, the names `[hand]` gives them by default, and the skills and [The flow](docs/research/flow.md) say that the names a project's `[hand]` sets are what the commands take.

- Three review skills, each with a page of its own, carry as steps what the `method` skill stated as rules, so a project need not keep a local command for each: [`/research:audit`](docs/research/audit.md), a consistency audit across the documents, the mechanical checks first and then every import read at its exporting statement, a regime condition's constants, a status's label, definitional drift and every negative-coverage sentence against the artifact; [`/research:scrutinize`](docs/research/scrutinize.md), argument-level scrutiny of one target, its claims with their status, its gaps as a missing result or a missing method, its load-bearing steps read hardest, checking and not verification; and [`/research:attribution`](docs/research/attribution.md), every sentence crediting the project with a named external result held to the primary source on four axes, the resource, the quantifiers, the scope and the author's caveats, from `library claims` and `--uncovered` and the shapes they miss, each verdict written on the work's card as an extract.
  Each reports first and edits nothing while it does, then corrects in the same session each sentence it found false, of the artifact or of a source, at its own size and at every summary site, unless the project's instructions file says the person is asked first.
- `/research:research-init` and `/formal:formal-init` re-check on every run everything their setup covers that exists, the bindings, the instructions and the hooks, against the project as it stands, and add what is missing on the person's word, where they wrote what was absent and left what existed as it was; nothing is rewritten without the person's word, what is stale is named with the edit proposed, and the probe's report of a file present no longer stands for what the file holds.
- What a project's reviews hold its documents to — its corpus, which document imports which, its regime conditions with their constants, the definitions compared, its own rules, the documents a reader sees beyond the bound ones — is formed with the person by the setup, `/research:research-init`, and written under `### Reviews` in the instructions file's `## Research records` section, since no script reads it; a project set up before gets that part from a run of the setup, and a review that finds the part missing advises the setup, or asks for its own part in place where a full setup is not needed.
  `method`'s `references/reviews.md` keeps answering and triaging a review and the outsider pass, and `method` names the three skills where it stated the audit's and scrutiny's rules.

The tests:

- The workflow runs the tests on Python 3.12 too, so every release from 3.11, the oldest the scripts accept, to the newest is tried, where 3.12 was skipped.

The `formal` plugin:

- `formal cite --json` prints one JSON document in place of the text: every citation that resolved with its document, line, token, kind and the sorted manifest names it resolved to, the allowlisted tokens by list, the drift and `ok`, exiting as the text mode does, so a tool that needs the cited declarations reads them rather than copying the rule; without `--json` the output is unchanged.
- `formal probe` reads the hooks as the research probe does: with no hook naming the kit's repository it says no hook pins the kit by `rev`, and its `formal-check hook` item is met by a local hook whose entry runs `formal check` under any id, where it matched the word `formal-check` anywhere in the file, a comment included.

## v0.5.0 — 2026-11-06

The consumers' pieces after v0.4.3: a pins check held to the latest release for both plugins, the setup probe naming what an upgrade still asks, a document's anchors the project binds and its headings, a block on several things, a question framed from a document, the records a freeze's log is to name, a window on the due list, and a file class for the register.

**Upgrading**, from v0.4.3 or earlier:

1. Move the pins to the latest release, as [Install](docs/install.md#following-the-releases) says, and restart; `research-init`'s probe now asks GitHub for the latest release, names each pin that is off it with its command, and the releases from the oldest pin whose **Upgrading** paragraphs to read.
2. A block's `on` is a list now: run `flow doctor --fix`, which writes each block's one value as a one-item list, then `flow check`. The `flow-check` hook at the new tag fails every record-touching commit while a block of the old shape stands, so the bump and this edit land in one commit, as in v0.4.1; a project with no block has nothing to fix.
3. With the `formal` plugin: copy the `land` skill's `scripts/DeclManifest.lean` over the workspace's copy (`formal probe` names it stale) and regenerate every manifest; each gains a second line, `# own roots: …`, and its rows are unchanged, and `formal check` fails on a manifest without the line. An explicit `--own` in `[manifest] generate` that lists the project's roots can go: the default takes the same roots, and the check now holds them against `[packages]`.
4. A `statistical:` or `reference:` item naming a Markdown document with an anchor is checked as a `stated` one is now, where it was held to the file's existence alone: an anchor that is no row, numbered statement or heading's anchor fails V6, `flow doctor` names each such item for the hand with the nearest heading's anchor, and the hand rewrites it to the row, the statement, the heading's anchor or the path alone. Nothing else in the records changes; `[evidence] statement_words` and `row_id` default to the words and the id pattern the check read before.
5. An evidence item or a body link naming an absolute path, or one climbing above the project root by `..`, fails `flow check` now (V6, V24), where the check read the machine's file and passed while it was there: rewrite it from the project root (`papers/alpha.md`); `flow check` names each.

The flow:

- A document's anchor in evidence may be a heading, by the anchor GitHub gives it (`stated:docs/adr/0003.md#decision`, `statistical:reports/rates.md#measured-rates-2026-10`, a repeated heading numbered `-1`, `-2`), beside a row and a numbered statement, an ATX or a setext heading, its emphasis, HTML tags and entities read as GitHub renders them; `statistical` and `reference` items naming a Markdown document with an anchor are checked as a `stated` one is, and a refusal names the nearest heading's anchor.
- `[evidence] statement_words` binds the words a numbered statement takes (the nine the check read, unset; "Law", "Confirmation", or a symbol such as `§` taking its number with no space) and `[evidence] row_id` the pattern a table row's id matches (two or three capitals, a hyphen, then letters and digits, unset; `[A-Z][0-9]+` for rounds named `A2`, `M3`); `flow init` writes both commented, and a word with a space or a pattern matching an empty anchor is refused when `flow.toml` is read.
- `flow block ID --on X --on Y --reason R` waits on several things at once, the records among them followed by the index's wait, `flow show`'s back-references and `flow find --refers`; a block's `on` is always a list, one item for one thing, V15 failing one value with `flow doctor --fix` writing it as a list, and the check warns when every one of them has closed or passed; `flow state`'s line for a block's date that has passed names what a block on several still waits on.
- `flow frame --source PATH --summary … --criterion …` frames a question from a document of the tree, an ADR or a report, with no idea captured first; a record's `source` that is a path of the tree is read by `flow artifacts` and `flow find --refers`. A `--source` with a path's shape (no space, no URL, a `/` or an extension) is held to the tree at every mint that takes one, so `arXiv:2301.12345` or `v1.2` is refused for words with a space rather than listed as a missing path.
- A repository path a record names, an evidence item's, a body link's or a source's, is written from the project root: an absolute one or one climbing above the root by `..` is outside the tree, refused by `flow frame --source` and `flow evidence`, failing V6 or V24, a source of that shape read as words, and never listed by `flow artifacts` or matched by `--refers`.
- `flow touched` lists the records changed since the commit of the log's newest committed entry, each with its summary, type and state, the ones `flow state --check` holds today's entry to name: `--unnamed` only those no entry names yet, `--ids` the ids on one line, `--since REV` since another commit, a record then named by an entry from the top down to the newest the log held at REV; the check's failure line names it.
- `flow set G criterion "…"` and `flow set G horizon "…"` on a goal leave what the field read in the body under the date, and `--note "…"` on any `set` appends the words given, the owner's for a goal.
- `[index] due_within = N` narrows `flow state`'s due list to the tasks due within N days and every passed date, with a line counting the later ones; the index keeps the whole list, since it never reads the day, and `flow init` writes the binding commented.
- The records' front matter takes a list under a map's key, the shape a block's `on` writes, which PyYAML reads as the same list.

The `research` plugin:

- The setup probe's `pins at one tag` asks GitHub's API for the kit's latest release (`releases/latest`, 5 s, nothing of the project sent; [What goes online](docs/network.md) names it) and holds every pin to it: the hooks' `rev`, the marketplace's `ref`, the plugin the probe runs from and every plugin of the research-kit marketplace that Claude Code installed for the project, from its install record `~/.claude/plugins/installed_plugins.json` (`CLAUDE_CONFIG_DIR` moving `~/.claude`; the project's own entry, local or project scope, over a user one). It names each pin off the latest release, and a plugin the settings enable and the record lacks, with the commands that move every pin to it; where the record is absent it says so and compares the rest. Where the latest release cannot be read (offline, refused, or `RESEARCH_KIT_OFFLINE=1` set) it says so and why, and compares the pins among themselves against the newest of them.
- The setup probe's new `upgrade` section, in the text and under `--json`, names the steps a move to another release still asks, each with its command: the pins' steps with the releases from the oldest pin up to the latest whose **Upgrading** paragraphs to read (by tag and the changelog's URL); what `flow doctor` of the flow skill beside it finds, as N mechanical edits for `flow doctor --fix` and M things for the hand; a stale index for `flow index`. It runs the two flow commands read-only and still writes nothing.
- [Install](docs/install.md#outside-the-agent) says how a Makefile target or a script runs a skill's script outside the agent: by its path from the project root where the skills are installed into the project (`python3 .agents/skills/flow/scripts/flow.py check` after `npx skills add`, `.claude/skills/…` for Claude Code), since a plugin install's path in the agent's cache changes with each version.
- The migration guide says what a project of measurements brings — a report's heading or a row id the project binds as a finding's evidence, the roadmap as the registry beside the records, how its workstreams are pointed at asked of the person, an ADR's open point framed `--source` it — and gives a worked survey and the mapping message the person approves.
- `/research:freeze` names `flow touched --unnamed` for the ids the log's entry is to name.

The `formal` plugin:

- `formal register` holds a package to the files it names: a `[[register.files]]` class reads every `.lean` file name its `scope` mentions, bare or with a path, and fails where it is no module of the class's `packages` (omitted: each file's own package and those before it in `package_order`) and no `allow` expression, written for another project's files, matches it as written: `^Average\.lean$` allows a bare `Average.lean` and not `ALT/Ergodic/Average.lean`, which needs an expression of its own (`^Mathlib/`).
- A `packages` entry that is no package directory, an empty list or a key the class does not read is refused when `formal.toml` is read. A file class reaching no shipped file, or naming a package with no tracked `.lean` file, fails as rot. A package directory outside the repository, a library required by path, is listed by what its own repository tracks, or by its `.lean` files on disk where it is in none. `formal register` runs with only file classes bound.
- `formal probe` holds the pins to the kit's latest release as the setup probe does (the helpers held byte-identical by the tests): the hooks' `rev`, the marketplace's `ref`, each installed research-kit plugin and the `formal` plugin's own version. Where one is off, the proposal `pins` names the releases from the oldest pin up to the latest and the steps that move every pin to it; where the latest release cannot be read it says so and compares the pins among themselves.
- `DeclManifest.lean` writes the roots whose Prop-valued definitions it read as named conditions, given by `--own` or its default, as the manifest's second line, `# own roots: A,B`; `formal check` fails where a manifest lacks the line, where it names a root `[packages]` does not bind (a library required by path from outside the project, read as the project's own), and where a bound root the package's modules import, directly or through another module, is left out (a package required by git, under `.lake/packages/`, or an explicit `--own` that misses one). `formal init` and the probe no longer write `--own` into the generate commands, the default with the check standing for the list each command repeated.

## v0.4.3 — 2026-11-06

Two consumers' first sessions under v0.4.1's model, read for where a command and its validator disagree, where an instruction misled and where a refusal left the session guessing; nothing in the records changes.

**Upgrading**, from v0.4.1 or v0.4.2: move the three pins, as [Install](docs/install.md#following-the-releases) says, and restart.
Where the project's instructions call `flow …` or `library …` bare, add the line the inits now print: it means the skill's script by its installed path, no command on PATH.
A migration that brought only the recent results in as findings has more to mint: every committed measurement whose evidence resolves is one (the migration guide's third principle, below).

The flow:

- `flow tag ID +T -U…` adds and removes a record's tags after its mint, the others kept in their order; a tag it lacks, one both added and removed, or a change with no sign is refused.
- `flow note ID --body FILE` appends a file's text to a record's body under today's date (`YYYY-MM-DD — note:`), through the record's own write, the reflow and markdownlint with it; a body is edited without its file name guessed.
- The check's V0 on a file named for a record that reads at another path (a guessed name, most often) names that record's path and calls the file a stray, where it said "no frontmatter" alone.
- `flow reflow --as DEST DRAFT` takes a record's id for DEST; a missing DEST named for a record that is elsewhere is refused with the record's path, and one named for a record not minted yet lints the draft as a record's body, under front matter whose `summary:` waives MD041, where it linted the draft alone and reported MD041.
- An empty or blank `--reason` is refused by every command taking one (`park`, `block`, `abort`, `remove`, `wrong`, `reach`, `giveup`, `drop`), where `flow check` flagged the record after the write (V15).
- `flow set T rider true|false`, the words the record stores, as well as `on|off`.
- `make`, `abort` and `return` on a ready task say to draw it first, with the command.
- `flow doctor`'s `kind: decision` line settles once the task is parked, as its own remedy says; it fired on a parked task tagged `decision` all the same.

The three scripts:

- A command that does not exist is answered with the way the usual word for it goes (`flow done` → `make T` or `finding … --answers Q`, `library grade` → `read KEY --grade GRADE`, `formal landing` → `handback`, `readback`) and the nearest names, in place of argparse's list of every command.
- The paragraphs `flow init`, `library init` and `formal init` print for the project's instructions say that `flow …`, `library …` and `formal …` there mean the skill's script run by its installed path, the plugin cache's under Claude Code.

The `research` plugin:

- The README opens with what the kit is for and its *How to use* table, and points at the site for the agents, the reasons and the page list, which it no longer repeats.
- The migration guide's third principle carries the open work and every finding: findings never close, so every committed measurement, evaluation or result whose evidence resolves today is a finding, the oldest as well as the newest, where "carry the live front, not the history" led a migration to fold 14 of about 35 evaluations.

## v0.4.2 — 2026-11-06

A logo: `docs/assets/logo/` holds `logo.svg`, a small-size `favicon.svg`, the 1200×630 `og.png` for link previews and the original `logo.jpg`; the README shows it, and the project's site reads the folder from the tag for its header mark, favicon and link preview.
`tests/run.py` checks the folder: the files' sizes, nothing active in an SVG, the preview's dimensions.

## v0.4.1 — 2026-11-05

The migration to v0.4.0's model, made a procedure for a project of any size: `flow doctor --fix` writes the mechanical part, the upgrade steps say how the bump and the migration go under the hooks, and the doctor's text, the install page's pin order and the flow script's own usage are corrected from two consumers' upgrades.

**Upgrading**, from v0.4.0: move the three pins, as [Install](docs/install.md#following-the-releases) now says in five steps, and restart; nothing in the records changes.
From v0.3.0 or earlier: the steps of v0.4.0 below hold, with two corrections — step 2's "edit each file by hand" is `flow doctor --fix` for the mechanical classes, then the by-hand list it prints; and the bump and the migration land in one commit, since `flow-check` at the new tag fails every record-touching commit until the migration is done (or the intermediate commit runs with `SKIP=flow-check`, said so in the log); `flow task`, `flow state` and `flow show` run on the unmigrated tree, so the migration task is minted first.
Rewrite the comments `flow init` wrote beside the `flow.toml` lines the doctor says to delete, which it does not read.

The flow:

- `flow doctor --fix` writes every edit whose line states it, in place: a field the record lacks, `kill`, `abandoned`, the states `abandoned` and `decomposed`, a task's `kind` to a tag, `question` into `derived_from`, a finding's `status` (the tag `refuted` where it was that) and `paper`, an evidence item's form prefix read off its shape, a finding moved out of a shard, a closed task moved into the archive, `answered_by` and `consumed_by` between a list and one value, a question's `direction` by name rewritten to its record's id once the record exists, an owner cleared on a ready or a closed record, and the inbox created; each record's front matter is re-ordered to the schema and the index refreshed. What needs judgment — a task or several findings in `answered_by`, a decision task, the directions file's bullets, a third hand, an owner on a held record, the bindings — stays printed for the hand, and `--fix` exits 1 while any is left.
- `flow doctor` without `--fix` counts the mechanical classes one line each ("645 × a field of this model the record lacks") instead of one line per record per field; `--all` lists each; under `--json` they are `mechanical` with a `class` and `summary`, the judgment lines `problems` as before, and `--fix` reports `fixed`.
- The doctor's text: the third-hand line no longer names `flow out`, a command that does not exist, and says the prover's task stays active in the agent's hand; the line for a task in `answered_by` mints the finding in this model's form (`flow finding SUMMARY FORM:TARGET… --from T`); `paper: null` prints as such; a directions file with no bullets is told to go, not to mint each bullet; a decision task is found by its tag once its kind is one.
- The flow script's module docstring describes this model (it still gave the v0.2.0 usage; nothing printed it).
- Python 3.15 joins the test matrix: the kit's tests pass on 3.11, 3.13, 3.14 and 3.15, and every selftest runs clean with deprecation warnings as errors, so nothing the scripts use is slated for removal.

The `formal` plugin:

- `formal probe` names a workspace's `DeclManifest.lean` stale where it differs from the land skill's copy, with the copy as a proposal: the one upgrade step no check saw.

The pages:

- Install's pin order for Claude Code: edit the `ref` in every settings file that holds the entry first, since `marketplace add` refuses while a user-level entry names another ref, then `add`, then `plugin update` per plugin; the bump and the migration in one commit, or `SKIP=flow-check` said in the log; a session that must mint before its restart runs the new script by its cache path.

## v0.4.0 — 2026-11-05

The flow gains the two ends of its chain, goals above the questions and the artifacts below the findings, a finding's trust read off the forms of its evidence in place of a status, tags in place of task kinds, and a task's due date and post-done instruction; a project's records and `flow.toml` are brought to it by hand, from what `flow doctor` prints.

**Upgrading**:

1. Move the hooks' `rev`, the marketplace's `ref` and the plugins to this release, as [Install](docs/install.md#following-the-releases) says, and restart the session before the next transition.
2. Run `flow doctor` and edit each file it names by hand, as it says; no transition migrates a record. A task's `kind` goes, its value a tag where it says something; a finding's `status` and `paper` go, each evidence item gains its form as a prefix (`formal:` for a declaration, `statistical:` for a probe, `stated:` for a statement or row of the project's own document), a refuted finding gains the tag `refuted`, and a finding under a shard directory moves to `findings/`; every task gains `due` and `after`, every question `serves`. Then `flow index`; the `flow-check` hook fails until `flow check` is green.
3. Directions are records: for each bullet of the directions file, `flow direction "Name" --body FILE` with the bullet's words in FILE, then write the new id into each question's `direction` in place of the bold name, and delete the file and `[paths] directions`; the doctor lists the bullets.
4. In `flow.toml`, delete the `[task]` and `[finding]` sections, and add `[evidence] forms = ["formal", "statistical", "peer-reviewed", "stated", "reference"]`, keeping the forms the project accepts and adding its own words; say in the project's instructions what each form means for it.
5. Where the project's instructions, scripts or notes call a command that is gone, name its replacement: `flow task … --kind K` is `flow task … --tag K`; `--task SUMMARY KIND` on `refine` and `make` is `--task SUMMARY`, with `--tag T` for the tasks minted; `flow finding SUMMARY STATUS EVIDENCE…` is `flow finding SUMMARY FORM:TARGET…`, `--tag refuted` for a disproof and no `--paper`; `flow find --status S` is `--form F`, `--paper P` is `--refers PATH`; the directions file is `flow directions`.
6. A goal the project has is formed on the owner's word, `flow goal "…" --criterion "…" [--horizon "…"]`, and the questions serving it name it with `flow set Q serves G`.

The flow:

- Two record types, `goal` and `direction`, both the owner's: a goal is formed with what reached means and a horizon in words (`flow goal`, `flow reach G --reason R`, `flow giveup G --reason R`), a question names the goal it serves in `serves` (`frame --serves`, `rank --serves`, `flow set Q serves G|none`), and a goal given up releases its open questions, which keep their ranks; a direction is a record with its name as summary and the owner's words as body (`flow direction NAME --body FILE`, `flow drop D --reason R`), a question's `direction` names it by its id, a dropped direction clears it on the open questions, and `flow directions` renders the open ones in place of the directions file, which is gone with `[paths] directions`. A goal implies its own direction and may be produced along one (`goal --from D`), which stays open. The index gains `Goals`, each with the questions serving it, and `Directions`; V22 holds an open question's direction and goal to open records.
- A finding's `status` is gone, and so are `[finding]`, `paper`, `--paper` and the shards: each evidence item is `form:target`, the form one of the words `[evidence] forms` lists, and the set of forms a finding carries is its trust, shown where the status stood and filtered by `flow find --form F`. The kit ships five forms — `formal`, `statistical`, `peer-reviewed`, `stated`, `reference` — resolved by their shape against the manifest, the probes register or a committed result, the library, a document of the project, or a link; a project adds its own, held to a path's existence or reported unchecked; a form not listed, an item with no form and an item twice fail V6. `flow finding SUMMARY EVIDENCE…` takes no status and gains `--tag`; `flow evidence F ITEM…` adds evidence and never removes it, the way a finding's trust is raised, and `refuted` is a tag.
- A task's `kind` is gone, with `[task] kinds`, `default_kind`, `--kind` and the second word of `--task`: tags carry what a kind said, `research` and `upkeep` the usual ones, written by the agent at the mint (`--tag` on `task`, `refine` and `make`), no vocabulary validated; `flow tags` reports every tag with its records and the untagged (`--type` narrows).
- A task carries a due date (`--due YYYY-MM-DD`, `flow set T due DATE|none`), which never moves a rank: the index lists the open tasks that have one under `Due`, soonest first, `flow state` prints that list before the ranked one and names a date that has passed, as it does a block on a condition whose date has passed, and `flow check` warns on both; and a post-done instruction (`--after "…"`, `flow set T after "…"|none`), which `make` and `abort` print at the close.
- `flow artifacts` lists every repository path the records refer to, by an evidence item or a Markdown link in a body (root-relative; a URL, a bare anchor and a path in backticks are prose), with the records naming each and `MISSING` where it is gone; the check's V24 fails a live record whose body links a path that is not in the tree and warns on a closed one.
- `flow find --refers ID|PATH` lists the records naming a record or a path in any reference field, an evidence item or a body link, and `--deep` the records naming those and so on; `flow show` and the back-references list `direction` and `serves`.
- `flow doctor` names a task's `kind`, a finding's `status` and `paper`, an evidence item with no form and the prefix it takes, a finding under a shard, a question's `direction` holding a bold name, the directions file and its bullets, `[task] kinds` and `default_kind`, the `[finding]` section and a missing `[evidence] forms`; `flow init` writes `goals/` and `directions/`, the five forms, and no directions file.
- The dashboard's record list shows a finding's forms, and gains the Artifacts and Tags pages.

The `research` plugin:

- The flow skill carries the tests for an idea's size (independence, not length), a task (big, or outliving the turn; an operation on a card never one, and one that finds work recommends a task), a task's size (one definition of done), and how a body refers to a repository path.
- `/research:whatsnext` reads the open goals and directions off the index, ranks the questions serving a goal first under it, mints or closes a goal or a direction only on the person's word, re-ranks the questions a given-up goal released, and names a finding resting on `stated` evidence alone as work waiting.
- The setup asks which evidence forms the project accepts and writes them into `[evidence] forms`, and the instructions section says what each means for the project.

The `formal` plugin:

- The handoff mints the prover's task with `--tag research`, and the landing mints each finding with `formal:Path.lean#decl` among its evidence, a failed handoff's refuting finding tagged `refuted`.

## v0.3.0 — 2026-11-05

The flow's model is re-settled in this release: its states, its closings, its hands and the session's start and end; a project's records and `flow.toml` are brought to it by hand, from what `flow doctor` prints.

**Upgrading**:

1. Move the hooks' `rev`, the marketplace's `ref` and the plugins to this release, as [Install](docs/install.md#following-the-releases) says, and restart the session before the next transition.
2. Run `flow doctor` and edit each file it names by hand, as it says; no transition migrates a record. `abandoned` becomes `closed`, its state `removed`, or `aborted` for a task that was drawn; `decomposed` becomes `open`; `kill` becomes `criterion`; every record gains the fields it lacks; a task's and a finding's `question` field goes, the question named in `derived_from` where it is not; `answered_by` becomes one value and `consumed_by` a list. A question answered by a task gains a finding: mint it with `flow finding … --from TASK`, without `--answers`, which refuses a question that is not open, then write the finding's id into the question's `answered_by`, one value, in place of the list; where no finding is to be had, the question reads as removed, with `closed` holding the date and the reason. A question answered by several findings keeps the one that settles it in `answered_by`, and each other names the question in its `derived_from`. Then `flow index`; the `flow-check` hook fails until `flow check` is green.
3. In `flow.toml`, delete `decision_kinds`, `decision_owners`, `question_optional_kinds` and the `decision` kind, park each open decision task with a reason naming the decision, and fold a prover's hand into the agent's (`agent = 4` is the new default).
4. Move the directions file's `## Inbox` items to `INBOX.md` at the root (`[paths] inbox` names another) and delete the section.
5. Where the project's instructions, scripts or notes call a command that is gone, name its replacement: `flow kill ID` is `flow remove ID --reason R` for an idea, an open question or a ready task, and `flow abort T --reason R` for an active task; `flow answer Q --by F` is `flow finding … --answers Q`, the finding minted with it; `flow make T --finding …` and `flow abort T --finding …` are the make or the abort, then `flow finding … --from T`; `--kill` is `--criterion`, on `frame`, and on `--subq` and `--question` as their second word; `flow task --question Q` and `flow find --question Q` are `--from Q`; `flow state --check --owner O` is `flow state --check`, and the freeze around it is `/research:freeze`; the flow's `references/closing.md` is `/research:freeze` and its `references/next-list.md` is `/research:whatsnext`.
6. The paragraph `flow init` prints for the instructions file now names the inbox and the two skills; bring the project's own paragraph to it in the project's words.
7. With the `formal` plugin, copy the `land` skill's `scripts/DeclManifest.lean` over the workspace's copy (its usage line changed), and remove a prover owner from `[hand]`.

The flow:

- A question closes answered, wrong, impossible or removed, each by its own verb: `flow finding … --answers Q`, `flow wrong Q --reason R`, `flow impossible Q --by F` and `flow remove ID --reason R`; a task closes made (state `done`), aborted or removed; an idea is consumed or removed. The dated reason is in one map, `closed`, and `flow kill` and the states `abandoned` and `decomposed` are gone; that a question was refined is read from its tasks.
- `flow finding SUMMARY STATUS EVIDENCE… [--from ID]… [--answers Q]` is the one mint of a finding, whatever produced it; `make` and `abort` mint none, and `flow answer` is gone. One finding answers a question, and a later one names it with `--from Q`; a task id in `answered_by` fails V18.
- A question's kill criteria are its `criterion`, read as what would answer it or show it wrong or impossible: the field, `flow frame --criterion`, `--subq SUMMARY CRITERION`, `--question SUMMARY CRITERION` and `flow set Q criterion`.
- An open question or a ready task may be parked, by decision, and blocked, on a task, a question or a condition in words (`flow block ID --on X --reason R`, `flow unblock ID`), both at once; it keeps its rank, the index marks the wait, and `draw` refuses it until it is unparked and unblocked. A drawn task that must wait is returned first.
- An idea is drawn into a hand like a task, works into cards that name it (`flow capture --from`, `flow task --from`, `flow finding --from`), and is consumed with `flow consume IDEA` into every card it was folded into, which `consumed_by` lists; one put back partly worked is returned with a note listing what it produced so far.
- Two hands, the agent's and the person's: `flow init` writes `agent = 4`; a task handed to a prover session stays active in the agent's hand; the `decision` kind, `decision_kinds`, `decision_owners` and the index's Owner-only section are gone, and a task waiting on a decision is parked with a reason naming it.
- Tasks no longer belong to questions: a task's `question` field, `flow task --question`, `[task] question_optional_kinds` and the check's V4 are gone, any task may stand alone, and a task names the question, idea or task it came from in `derived_from` (`flow task --from ID`, `flow find --from ID`); a question's closing is refused while a task that came from it is open.
- A question's `answered_by` is one value, the finding that settles it; a finding has no `question` field and names what it came from in `derived_from`.
- The inbox is `INBOX.md` at the root, written by `flow init`; `flow state` prints it, the ranked list, the hands and the log's top entry.
- `flow state --check` is the freeze's check: `--owner`, its owner rule and its inbox rule are gone, and it prints the hands' active tasks; its help names both exit codes.
- `flow doctor` names every record and binding written in an older model's words, with what each reads now.
- The index lists wrong and impossible questions under "Settled, do not re-open", the parked and blocked questions together, and a removed record in no list and no count; `flow find` leaves a removed record out unless asked by `--state removed` or `--id`, and gains `--blocked` and `--held`.
- A rank a closing moves is printed `re-ranked ID N → M`, not as a change; a rank refused as held names `rank --set`.
- `flow log add` takes a State label with a parenthesis of the project's, `**State (…).**`.
- `flow reflow --check` runs where no `flow.toml` stands, with the built-in reflow.
- A failed `flow check` or `library check` names the command that reproduces it where no skill is loaded.

The `research` plugin:

- `/research:whatsnext` reads the inbox and proposes what to make of each item, ranks under the focus the person gives, draws the top work into the agent's hand and returns what no longer fits; it replaces the flow's `references/next-list.md`.
- `/research:freeze` saves what only the conversation holds, runs `flow state --check` and the gates, commits and reports item by item; it replaces the flow's `references/closing.md`.
- The flow skill says that a declaration resolves when it exists in the manifest, a private one included, and that citability is the `formal` gates' claim.
- The library skill says that `library keep` with neither `--from` nor `--redistributable` refuses only where a kept directory is bound, and that `resolve --at NAME` asks that interface alone, any of the four; the flow skill calls `--grep` a regular expression and names the library's command once.
- The setup skill says that the machine's items carry a need word and the project's what was found.

The `formal` plugin:

- `formal` takes `--root DIR` after its subcommand as well as before it, as `flow` and `library` do.
- `formal handoffcheck` leaves an absolute path, and a path under a directory the project does not name, alone; it no longer fails a draft naming a file under the plugin's own install for a segment that equals the workspace's name or a root directory.
- `formal init` takes the workspace's own instructions file, the manifests `flow.toml` binds (with the generate commands writing them), and the handoff's records, id prefixes, log name and citation-key pattern from `flow.toml` and `library.toml` where those exist.
- The manifest generator's usage line names a neutral `<manifest>.txt`, so a project whose register forbids paths into its private tree no longer fails `formal register` on the kit's copy.
- `formal handback` prints the live guard total after the change beside the delta, and counts the guards of a deleted file in the delta.
- The handoff skill says the turn's order plainly: the records, the gates and the commit first, then the draft, its check and the dispatch, and nothing after.
- The handoff keeps the prover's task active in the agent's hand, one handoff in flight at a time, and the landing closes it with `flow make` before minting each finding with `flow finding … --from T`; the prover owner in `[hand]` is gone.
- The land skill names the four classes `formal handback` sorts a commission into: landed, private, already at base and absent.
- The setup's report says the `formal:prover` agent type appears after a restart, and the handoff's fallback subagent is given the project root's absolute path.
- The setup skill says the generate commands pass `--own` only where the workspace has several packages.

The documentation:

- [What is next](docs/research/whatsnext.md) and [The freeze](docs/research/freeze.md) are the two new skills' pages, listed by the README, the site's home and the documentation's index; Scope's table gains the inbox and says where a decision to take lives.
- The README and the citation's abstract say a question carries a criterion; the dashboard colours the new states and no longer the old ones.
- The marketplaces and the `research` plugin's manifests name a session's start and its freeze among what the plugin holds.

- One page per tool: `docs/research/` holds the flow, the library, the dashboard, the working rules and the setup, `docs/formal/` the setup, the handoff and the landing, each page with the tool's commands, the files it keeps, its bindings file as `init` writes it, every code its check reports and its words, so the pages that mixed the tools' bindings, checks and glossary are gone; `docs/README.md` lists the pages, which is the site's navigation, and the tests read `docs/` whole.
- `docs/research/flow-cards.md` and `docs/research/library-cards.md` specify the records and the cards: the files and their names, the front matter's form, every field and who writes it, the states, the grades and the transitions between them; the tests hold the field lists to the scripts' schemas.
- Install says what the upgrade commands print and that the session is restarted before the next transition, that the `formal:prover` agent type is loaded at the next start, and how a session opened in a subdirectory, where the plugins are disabled, runs the checks that gate its commits.
- Scope gains a table of where each kind of fact lives: a record, the log, the registry, a decision record, a direction, the agent's memory.
- The pages read alike: a tool's page opens with what the tool is and what the page holds, then what it does, its commands, its files, its bindings, its check and its words; Install's pin table names `<tag>` rather than a release, its Claude Code pin is four numbered steps, and the sessions that share one tree have a section of their own; the plugin READMEs and Getting started point at the tool pages instead of repeating them.

## v0.2.1 — 2026-10-27

- `docs/project-card.md`, the project's card on [www.livid.work](https://livid.work/projects/research-kit/), which the website copies at each release, held to the card's rules by the tests.

## v0.2.0 — 2026-10-27

**Upgrading**:

1. Move the hooks' `rev`, the marketplace's `ref` and the plugins to this release; in Claude Code, add the marketplace again at the tag with `--scope project` and run `claude plugin update`, and never remove the marketplace, which uninstalls the plugins for every project on the machine. [Install](docs/install.md#following-the-releases) gives the commands.
2. Copy the `land` skill's `scripts/DeclManifest.lean` over the workspace's copy: its `--own` now defaults to every root of the workspace's own packages, so the regenerated manifests can gain `hypothesis` rows for conditions defined in another package. Regenerate and commit the manifests before running `formal hypotheses` against an older revision.
3. With `[packages]` bound, `formal check` now reads the tree, and the `formal-check` hook fails on a stale manifest, an umbrella that leaves a module out, a module under a root `[packages]` does not bind, an untracked file under a root that git does not ignore, and an import against `[workspace] package_order`; regenerate or fix, or set `umbrellas = false` where an umbrella leaves modules out on purpose.
4. For the new gates, add `[anchors]`, `[register]` and the `[documents]` allowlists to `formal.toml` by hand, as [The formal setup](docs/formal/formal-init.md) shows them (`formal init` leaves an existing file alone), then the `formal-cite`, `formal-anchors` and `formal-register` hooks.

`[handoff] records` still reads a string, and the log's archive defaults to a directory beside the log.

The `formal` plugin:

- `formal cite` checks that every declaration name the documents cite resolves in the manifests, and that none is private only, retired yet present, or an API-docs link to a module not in the tree ([The landing](docs/formal/land.md#formal-cite-formal-anchors-formal-register) has the resolution order).
- `formal anchors` checks every `[Key] §N`, `[Key] Theorem N.M` and `[Key] Appendix X` of the Lean files against the numbered headings, bold statements and appendices of the document the key is bound to.
- `formal register` checks that the tracked files that ship carry none of the bound pattern classes, matched after the sanctioned expressions are cut from each line; an empty scope fails.
- `formal hypotheses` fails where a public theorem shipped at a base revision, or listed in a `--baseline` file, gained a named condition; `--update` locks a discharge and a new declaration into the baseline and never a growth, and a manifest with no `hypothesis` row is reported INERT, with exit 0 and nothing compared.
- `formal witnesses` reports, by module, the public theorems with two or more named conditions and no `_nonvacuous` witness.
- The three gates are hooks: `formal-cite`, `formal-anchors` and `formal-register`.
- `formal check` reads the tree: the manifests' modules against the files under each root, each root's umbrella, and the import direction of `package_order`.
- The handback compares each manifest with its own package's edited modules, and an edited umbrella of imports and guards needs no regenerated manifest.
- The handoff check reads a record named by any of `[handoff] records`' path prefixes, a file of `meta_names` or a reference key of `key_patterns`.
- `formal probe` and `formal init` read a lakefile under a workspace, or one it requires by path, as a package of it: one generator in the workspace, one manifest and command per package, `[packages]` and the package order filled; the probe marks an item not written yet `--`.
- `DeclManifest.lean`'s `--own` defaults to every root built in the workspace's own packages, so a condition defined in another package is no longer dropped; it prints the roots it took.

The `research` plugin:

- `flow log add FILE` writes an entry at the top of the log, reflowed and linted as a record's write is; `flow log archive --before DATE` moves the older entries verbatim into one file per month in `[paths] log_archive`, each link definition going with every file that uses it, and leaves a pointer under the log's title.
- `flow state --check --owner O` checks what a machine can see of a session's close: the inbox emptied, the active tasks in O's hand, the log's top entry dated today, every changed record named; it exits 2 for a part it could not decide.
- `flow reflow --check PATH…` holds the project's other prose to one sentence per line, and `flow reflow --as DEST DRAFT` checks a draft before it is placed, reporting only the markdownlint violations it would add.
- `library citecheck [DOC…]` checks that every author-year citation in a document has an entry in its own references, by first author and date, and that every entry is cited.
- An internal document's card takes its key from its file's stem (`reports/review-1.md` is `review-1`); a card already written keeps its key.
- `flow refine --body FILE` says that the body went to the question and names `flow task --question Q --body FILE` for a task's own body.
- The built-in reflow keeps a short bold label such as `**State.**` or `**Proposition 5.3 (Jen 1990).**` with the sentence it opens, keeps a Markdown hard break, and reads code fences by CommonMark's rule, as `library citecheck` does.

The skills and the documentation:

- `land` reads a guard pair one guard at a time, splits a read-back packet too large for one reader, and sweeps the proof paragraph's "the only named hypothesis" sentence; `handoff` falls back to a general-purpose subagent where the prover agent is not loaded and keeps the task's id out of the prompt; the workspace template gains the dependency and toolchain bump procedure and the nested-package trap.
- `method` gains Terminology, Documents (with a register test for a project that has none), Working with the owner, Evidence rules and `references/reviews.md`; `flow` says a design record is never authority and gains `references/closing.md` for a session's close; `debug` reads a background command's exit code from the tool.
- Install says how a Claude Code project moves its pin without removing the marketplace, as tested with Claude Code 2.1.310, and how sessions sharing a tree keep the hooks' stash from reverting each other's files.

## v0.1.1 — 2026-10-26

**Upgrading**: after moving the hooks' `rev`, the marketplace's `ref` and the plugin to this release, run `flow index` once and commit the index: the flow renders its table in a new form, and `flow check` fails V11, naming the cause, until the index is regenerated; the library's index is unchanged.
A directions file written by v0.1.0 keeps its title `# Directions` beside its `## Directions` section, which markdownlint's MD024 flags where a project lints all its Markdown; rename the title by hand.

- The Zenodo concept DOI, 10.5281/zenodo.23664863, in `CITATION.cff` and the README, and the citation abstract names the agents the kit supports.
- `library check`'s L12 reads a line under the references heading as an entry, or names it as one it cannot read, only where it is written like one — a list item, a line opening with a surname and an initial, or a year in parentheses with names before it — so a paragraph of prose that mentions a year is left alone; an author with a particle such as d'Alembert is read.
- L12 names, for an entry no card agrees with, the nearest card and which of title, first author and year disagreed, and where the card's venue names the entry's year, says so: the mark of a card typed from its preprint.
- `flow rank ID N --insert` takes a rank another record holds and moves the rest down, so a new item goes to the top of the ranked list in one step; the next-list reference says so.
- A resolution or a refinement file appended to a record is set apart from its dated line by one blank line, so one opening with a heading no longer fails markdownlint's MD022 and is reverted.
- The flow's built-in markdownlint configuration, used where a project has none, turns MD013 off, since a record is one sentence per line; the files `flow init` writes pass it — the directions file is titled `# The owner's directions`, and the index's table has a delimiter row markdownlint's MD060 accepts — and the form of a direction in that file's comment is no longer read as a direction.
- V11 says when an index differs from the render only in its form, its records unchanged.
- The setup probe skips a git submodule or a vendored clone when it looks for documents and Lean workspaces; shows a log or an instructions file not yet written as absent, marked `--`, rather than as present or missing; says when it runs from a git clone of the kit; compares the hooks' `rev`, the marketplace's `ref` in the project's settings and the plugin's own version; and reads a Makefile for a `check` target that runs the hooks rather than assuming one.
- The `method` skill checks a probe that ports a machine-checked statement against the prover, and counts a library docstring that summarizes a result among the summary sites a correction reaches; the `handoff` skill's refactor warning says the sweep touches names, visibility and file boundaries only.
- Install says how a project pins each agent's marketplace to the tag its hooks pin, and how a Makefile, a CI job or a script runs the kit outside the agent; Development says how a local trial of the plugins is cleared from Claude Code's cache, and the workflows install markdownlint, which the flow's selftest needs in CI.

## v0.1.0 — 2026-10-26

The first release: two plugins in one repository, installed as plugins in Claude Code, Grok Build and Factory Droid, as Agent Plugins in Codex, GitHub Copilot, Cursor, Kiro, OpenHands, Devin, Cline, Goose and Antigravity CLI, and as skills in any agent that reads the Agent Skills layout.

- `research`: the setup (`/research:research-init`), the flow of ideas, questions with kill criteria, tasks and findings as typed Markdown records with transitions, a check, a ranked index and a session summary; the reference library of cards with read grades, extracts and online lookups, and the check that ties a document's reference entries to the cards; the read-only dashboard over both; the method, design and debug working rules — seven skills over four self-contained Python 3.11 scripts, standard library only.
- `formal`: the prover side for a project with a Lean 4 library — the `formal-init`, `handoff` and `land` skills over the `formal` script (the handoff check, the handback's manifest diff, the read-back packet), the prover session as an agent, and the declaration manifest's generator.
- The Agent Plugins 1.0 and Claude Code manifests over each plugin, and marketplaces for Claude Code (also read by GitHub Copilot and VS Code), Codex and Cursor; the pre-commit hooks `flow-check`, `library-check` and `formal-check`; the tests and their workflow; the release workflow; the documentation, published at [research-kit.livid.work](https://research-kit.livid.work).
