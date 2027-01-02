# The freeze

`/research:freeze` ends a session so that a cold one, on another machine, can continue it without asking: what the conversation found and no record holds is saved, the records are checked, and the work is committed.
It is the [`freeze`](../../plugins/research/skills/freeze/SKILL.md) skill, which runs the [flow](flow.md)'s commands and has no script of its own; with another agent, ask it to freeze the session.
A freeze is a request of its own: when you say "freeze", "save the session" or "park the session" you mean the skill, called every time, even if it ran earlier in the session, with every step taken, so "… and freeze" at the end of another request is two requests, the work and then the skill.
It loads the `flow` skill first where that is not loaded, since no record is minted without it.
This page is what it does, the check under it, and its words.

## What it does

Its one rule is to save what is important for the work; its test is the clone: could a session reading only the inbox, the ranked list and the log's top State paragraph go on without asking?

1. The records say what the session knows: the log's top State paragraph is current, and its next action names the card the next session takes first, and not the route to take it by nor what to read first.
   A decision that waits on you is named there by the task that holds it, never carried as prose alone.
   The entry closes with the Freeze paragraph, `**Freeze.** 2026-03-02.`, which `flow log add FILE --freeze` adds with the day and an entry extended by hand takes by hand; its commit is the base of the next freeze's report.
   The State paragraph says where the work stands and the next move, and never the gates' result or the push, which are facts about the commit and go in the turn's report, step 7.
2. What only the conversation holds is flushed, turn by turn, your messages and the replies both: an idea in your words, a decision where the project keeps its decisions, never a card of its own, a reading into the record it is about, a correction as a dated line, an open question as a question or an idea, a decision still open that waits on you as a task in your deck whose title names it, the card that waits blocked on it; then everything the session created is closed or left with a note, and each card the session's hand holds is named in the log entry with what the session did on it, one left untouched being returned or passed with a note.
   A freeze ranks nothing; a directive for the next session goes to the inbox, one directive, never a summary.
3. The surfaces a reader sees are swept for what the session made stale, by meaning, not only in the files it touched; a stale claim the session may not correct, in a document only you change, goes to an idea or a task with the place and the proposed edit, and is named in the log entry.
4. A second reader checks the findings the session minted, and the standing ones whose title or summary it changed or whose evidence gained or swapped an item (a change that only retires an item or sets an exception owes no read; a finding read at a landing, or before its words were applied, and unchanged since is not read again; the findings owed from before the session are a backlog, read when you ask and not at a freeze): a fresh subagent, never a fork of the session and dispatched with what `flow role second-reader` prints of a model and an effort, neither where the role is not bound, is given each finding's id, title, summary and evidence items and none of the producer's reasoning, opens each item and reads it whole (the bare `stated` names no place, and a finding with no other item is one it could not check), lists every checkable assertion the title and the summary make, says where the evidence asserts each (a value a script only prints is a reading) and where the sentence claims more than the evidence, and gives one verdict a finding: supported, overstated with the exact words, not supported, or could not check; it says what it did not check.
   A read is recorded for the words the reader read: a finding it supports takes its crosscheck with `flow crosscheck`, one it could not check takes it with the reason in the note, and one it flags takes none.
   The session corrects what is flagged at its own size, and the corrected text goes to a fresh reader, in the same freeze where the session can; a finding whose corrected words nobody read stays without a crosscheck, which `flow find --crosscheck none` lists and the report's checklist names.
   Where the words were read before they were applied, the `set` rows and the `crosscheck` row are rows of one `flow batch` file, in that order.
   Where the project keeps the record of runs, `flow run add` records each read with its verdicts (`--role second-reader --verdict`), a verdict a finding, marked `changed` where the title or the summary was changed on it, and each rewriting with who wrote it (`--role writer --for`), so that the record says at which model and effort the words were written and read.
   A finding flagged a second time is not reworded a third time the same way: `flow run list --reads` gives its attempts where the project keeps the record of runs, the session says in the log entry what the cause was, and acts on the cause towards a finding that says what its evidence says, the claim cut to what the reader found asserted, the finding split, the assertion added to the probe, or the clause removed; where it cannot tell the cause, the finding goes to you as a task in your deck.
   The log entry gives the run's counts by round, the texts read and those flagged, with the models and efforts.
   Where the findings are more than about thirty, a reader takes a part of them, grouped by evidence file, and the readers run at once.
   A disagreement the session cannot settle goes to you as a task in your deck, and an agent with no subagent says in the report that the step was not taken, the findings staying owed.
   The read costs by the size of the evidence and not the length of the claim, some tens of thousands of tokens for a finding resting on a script and several times that for one resting on cited works.
5. `flow state --check`, `flow check` and the project's gates run, read by their exit codes.
6. A commit with named paths, and the push as the backup; steps 2 to 6 run on a clean tree too.
   The freeze requires the work committed and pushed, so that a session on another computer can go on from it; whether the session committed before it was the agent's choice, and no transition or ranking commits by itself.
   Where the tree holds unstaged changes outside those paths, another session's in a shared tree, the commit is made from a `git worktree` of its own, which takes the session's paths alone and none of the files another session has staged, or the turn says it is about to; the flow wrote the session's edits into the tree, uncommitted, so the worktree's commit is not taken in with `git merge --ff-only`, which git refuses over them: the changed paths are copied into the worktree, what a transition archived deleted there, the commit is made there, and the tree's branch is moved to it with `git update-ref`, then `git reset -q -- PATHS`, with an empty `git status --short -- PATHS` as the check ([Install](../install.md#several-sessions-in-one-tree) has the commands).
   Files an earlier session left, one that ended without a freeze and is not running beside this one (`flow state` named them at the start), are this session's to adopt: it reads them, names their records in its entry, says under `Decided alone` that it adopted them, and commits them with its own; the worktree is for a neighbour that is still running.
   Where no remote is configured no push is tried, and the report's lead line says that the freeze is committed and not backed up.
7. The report, whose frame `flow report freeze` prints at the checks step, before the commit, and the agent pastes after the push (see below).

## The report

The script prints the tables it can compute exactly, from the records now against the records at the previous freeze, the commit in which the newest committed Freeze paragraph first appeared (or `--since REV`), and leaves a line opening with `AGENT:` for each part that is the agent's, which the agent replaces with its words.
A title is the record's, whole, a card backticked, and a change is `was → now` in the fixed words (`held`, `answered`, `done`, `returned`, `passed`, `blocked`, `parked`, `new`, or a closing state's own word); the clause is the first sentence of the note the transition wrote, which the agent may reword.
A finding that stood at the base and has no such note has for its clause its kinds of change, joined by commas (`title or summary changed`), a crosscheck written again being `crosscheck written`; where none of the named kinds covers the change, the clause stays the agent's.
The rows are the closed cards first, then those still held, then returned, then newly minted, a new finding a row of its own; the clause of a record new since the base is `minted`, which the agent may reword.
Where more than ten findings that stood at the base changed, the table has one row a kind of change in their place, and `flow report freeze --all` lists each.
A card closed at the base and closed now in the same state has for its clause the first sentence of the newest note it gained, else `references changed` or `tags changed`; where more than ten such cards changed, they are one row a kind, and `--all` lists each.
A section of its own, `Files changed outside the records`, lists the files changed since the base outside the records, the index and the log, each with its lines added and removed, twenty at most and then a count with the flag that lists each, `flow report freeze --all`; under `--json` they are `files`, all of them.
A Freeze paragraph in the tree and in no commit is this freeze's own and is not the base, so a session that committed an entry before its freeze is compared whole.
Where no committed entry holds a Freeze paragraph yet, the base is the commit of the log's newest committed entry.
The line under the heading names the commit compared with and which it is, `the freeze of 2026-03-02` or `the commit of the log's entry of 2026-03-02, no freeze being marked yet`: run after the freeze's commit, the report compares with that commit and lists no card, which is why it is run before it.
Where no Freeze paragraph is committed yet, a line follows saying that the base is the log's newest committed entry until one is, which the next freeze writes; under `--json` it is `base_note`.
Every section is printed, an empty one as one short line; the checklist lists every item `flow state --check` lists for the session, answered by the agent, the clean ones on one line, an item that needs its own words keeping its line.
After them the script answers an item of its own, `the second read`: the findings new or reworded since the base that carry no read, ten at most and `--all` for each, under `--json` the key `unread`, all of them, null where no base was compared.
Without git, or with no committed log entry, the report prints the present state and says which comparison it did not make.
One report, its titles invented:

```markdown
`question-0004` is answered and the session is frozen: committed as `abc1234` and pushed, the tree clean.

## Cards since the last freeze

Compared with `f3a9c21`, the freeze of 2026-03-02.

| Card | Title | Was → now | What happened |
| --- | --- | --- | --- |
| `question-0004` | Does every A have the property B? | held → answered | sixty works read by four readers |
| `finding-0007` | Of sixteen practices the literature reports, the tool has nine | new | minted |
| `task-0012` | Review the budget overrides and write the rule | new, unranked | minted at the owner's word |

## Needs you

- Carrying the item to the kit's session.

## Also done

- Four reader reports saved with their cards.
- One memory note updated.

## Checklist

- The conversation's inventory: the owner's seven answers are on the question and the finding in their words.
- The sweep, the agent's memory, the gates by exit code: clean.
- the second read: no finding new or reworded since the base lacks one

## Next session starts with

The agent's hand is empty; the ranked list's first card is `question-0009`.
```

## The check under it

`flow state --check` decides what a machine can see of a freeze and fails on four things: the log's top entry not dated today while the tree changed since the newest committed entry, the log's top entry dated today and holding no Freeze paragraph, a record changed since then that no line the log gained since that commit names, a record the committed entry named and that changed since among them, and, where the project keeps [the record of runs](flow.md#the-record-of-runs), a subagent of the session that has no line there.
`flow run pending` lists such subagents, each takes its role with `flow run add`, and `flow run add --rest --role other` records those that had none.
A prover the session dispatched that is still out, or stopped and not landed, is recorded with `--role prover --for TASK` and no outcome, never as `other`: its landing, in this session or a later one, adds the outcome.
A ranking changes no record, the ranked list being a file of its own, so no card is asked to be named for its place on the list; against a commit made before that, a record whose only change is its rank, or the loss of that field, is not asked either.
An entry may name a range of ids written `finding-0015…0035` where it would otherwise write each out.
`flow touched --unnamed` lists those records before the entry is written, so it names them without the ids gathered by hand.
It prints each held card, a task handed to a prover session among them, with its drawn date and its age in days, for the State paragraph, and fails on none, since each hand continues its own work.
An inbox holding items is no failure: the next session reads it.
Where no git remote is configured it prints a note and fails nothing.
It prints the steps that are the session's own as a checklist the report answers, since a freeze run from memory still calls this command and so still meets the current steps.
It exits 1 on a failure and 2 where git or a committed log is missing and a part could not be decided, so a freeze it could not see whole is never read as clean.

## Words

- **freeze** — a session's end, as far as the work is concerned: everything a continuation needs is in the repository.
- **clone test** — whether a clone of the repository on another computer could continue; the agent's memory, the scratchpad and a running subagent fail it.
- **inventory** — the conversation read turn by turn for what was said or found and recorded nowhere.
