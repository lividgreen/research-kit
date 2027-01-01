# Scope

What the kit assumes of a project, what its agent does without asking, and what it is not.

## What it assumes

- One person and one working agent.
  `flow.toml` names more owners, each with a hand limit, but two people cannot review or merge each other's work through it.
- One agent works a project's records at a time.
  Each file is written whole, and `flow` and `library` each take one write at a time on a local disk, so two sessions' writes queue rather than collide; beyond that, two sessions are not coordinated.
- Records are prose at one sentence per line, which the check enforces because diffs and the index depend on it.
- A document whose reference entries the library checks writes them one per line under a `## References` heading, authors and year first.
  A LaTeX document's entries are the `.bib` entries it cites.
  A project with a numbered bibliography, a `thebibliography` among them, or Markdown documents over BibTeX, binds no documents and cites by key instead.
- The agent reads records by id through the tool, never the directory whole.
  The skills say so, and the check is what holds when the agent forgets.
- A kept copy of a work goes into a tracked directory only where the project may redistribute it, and `library keep` writes there only when told so (`--redistributable`).
  What can be fetched again lives in an ignored store.

## What the agent does without asking, and what it may not do

Without asking, the agent works its hand, filled from the top of the ranked list by `whatsnext`, corrects a sentence it finds false of the project's artifact at the sentence's own size, and, where the project has no rule of its own, registers a landed result by the `method` skill's register test, naming the clause that fired.
These are the `method` and `flow` skills' defaults, and the `audit`, `scrutinize` and `attribution` skills' once their report is given; a project that wants to be asked first says so in one sentence of its instructions file, and the skills yield.

What it may not do, and what fails when it does:

- write a record's state by hand (`flow check`, wherever the edit leaves the record without the fields, place or index line its transition writes);
- cite a work the library does not hold (`flow check`, where the library is bound);
- let a document's reference entry cite a work graded unread without naming the work it is known through (`library check`);
- read the records directory whole instead of a record by id;
- write a result's row from the design that commissioned it rather than from what landed;
- publish or send anything without the owner's word for that item, or schedule a publication.

The owner decides what a result means, and where it is registered wherever the project's rule or the register test says they are asked; the agent decides nothing about scope or significance.

## Where each fact lives

A project that already keeps decision records, a roadmap, a log and an agent's memory has several places a fact could go, and a fact kept in two of them drifts; the kit gives each kind of fact one place:

| A fact | Lives in | Never in |
| --- | --- | --- |
| open work: an idea, a question, a task | a record, moved by `flow` | a roadmap, a to-do list, the log |
| a result | a finding naming its evidence and the conditions it holds under, registered in a document | a table of results kept by hand |
| the order of the work | the ranked list in the index, the reasons in the log entry | a roadmap's order, the memory |
| what the project produces, and in what order it is read or shipped | the registry the instructions name, and nowhere else | the records |
| the state of the project | the log's top `**State.**` paragraph | the agent's memory, a roadmap, a notes file |
| a decision to take | a task in the person's deck whose title names it, the card that waits blocked on it; the person's answer is the task's resolution, and a decision that outlives the task is written where the project keeps its decisions | a decision record, a tag, prose in another record's body |
| a decision taken, with its reasons | where the project keeps its decisions, as its instructions file says: that file for a standing rule, decision records or another document for a decision with its reasons | a finding, a direction |
| what interests the owner | a direction record, opened on the owner's word, its words its body | a decision record, the memory |
| where the research is going | a goal record the owner forms, its body saying what reached means and how far out it lies; the questions serving it name it in `serves` | a direction, a roadmap |
| what the project made | a repository path the records refer to, listed by `flow artifacts`; the papers it targets, in its instructions | a register kept by hand |
| what the person leaves between sessions, and a freeze's directive to the next | the inbox, `INBOX.md`, read at the next session's start | a direction, the log |
| a rule of the process | the instructions file, or the skill that owns it | the log, the memory |
| the agent's own traps, the owner's preferences and a decision that holds for a while on one machine | the agent's memory, which fails the clone test and so holds nothing a continuation needs | a second State paragraph |

## What the records are not for

The kit is about research, and its records hold research and the work around it.
It keeps no record, no tag and no field for a person's decision, on purpose: a decision may change often and a finding is stable, and the research taken out of the project reads as what was found under which conditions, with no "because a person ruled so".
Where decisions go is the project's to design, and its instructions file says it: the file itself for a standing rule, decision records or another document for a decision with its reasons, the agent's memory for what holds a while.
A goal and a direction are the two records near a decision, the person's word on where the research goes, and nothing else of theirs belongs there.
A ruling is a demand on the project, its rule, specification or instruction, and what the project did, built or ruled is its log's; what someone said is another matter: their words, recorded as said, oblige nobody and may be a finding on `stated`.
The [checkup](research/checkup.md) reads a project's records against this and proposes what to change.

## Compared with

- **An issue tracker** (a GitHub Project, Beads, a todo file) holds tasks.
  It does not validate that a result's evidence exists, that a question still has a reason to be open, or that the index the next session reads is current.
- **A reference manager** (Zotero, a BibTeX file) holds works.
  A card also holds how far the work was read and what may be claimed of it at which page, and the document's reference entries are tied to it at every commit.
- **A notes vault** (Obsidian, a wiki) holds prose anyone edits.
  Here a record's state and provenance are written by the tool, and the check fails on a hand edit that leaves them inconsistent.
- **A long `AGENTS.md` or `CLAUDE.md`** holds rules and rots.
  Here the state lives in records a check reads, and the instructions file carries one paragraph the tool prints at `init`.
- **A Lean blueprint** maps the statements to prove.
  The `formal` plugin is the other side, the prompt a prover session gets and the check of what it reports back, for a project that already has its library.
