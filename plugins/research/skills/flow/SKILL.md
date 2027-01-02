---
name: flow
description: The typed flow of research work — ideas, tasks, questions, findings whose evidence a machine resolves, the goals the owner forms and the directions they set, one Markdown record each, linked by references and four links with a rule, moved through the `flow` CLI, with a validator, a generated index with a ranked next list, and a cold-start bundle. Use when reading a project's records to pick up work, when the person says an idea, a question or a task of their own in a session, when minting an idea, a question, a task, a finding, a goal or a direction, drawing or closing a task, answering, closing or reopening a question, removing a card that was wrongly created, adding evidence, reaching or giving up a goal, dropping a direction, parking or blocking a record, linking records, ranking the next list, or restructuring the records. The project's own instructions bind the directory, the prefixes and the gates through `flow.toml`; this skill names none of them.
license: Apache-2.0
compatibility: Python 3.11 or later, standard library only. Optional - markdownlint on PATH (a write that adds a violation is reverted), git (the log's part of the freeze check), a project reflow module (one sentence per line; built in otherwise); a resolver for the findings' formal evidence (the formal plugin's, where a formal.toml stands), a probes register and a reference library, without which formal, probe and peer-reviewed evidence is reported unchecked.
metadata:
  version: "0.20.2"
  script: scripts/flow.py
---

# The flow

Work is records: one Markdown file each, front matter plus a prose body, connected by links and moved by transitions.
The records hold data only; rules live in the project's instructions, the skills and the hooks the project runs.
`scripts/flow.py` beside this file is the CLI, the validator and the index generator, the selftest in `flow_selftest.py` beside it; `flow …` below is that script run by its path from the project root (`python3 ${CLAUDE_PLUGIN_ROOT}/skills/flow/scripts/flow.py …` under Claude Code), never a `flow` found on PATH, which may be another version.
`flow.toml` at the project root binds the paths and the vocabulary.

## What the records are for

The records hold research and the work around it: what the project set out to find, the work toward it, and what it found.
Taken out of the project, the standing findings together are what the research knows on that day, and each reads alone: under these conditions or parameters this is or was true, or gave these numbers.
Every finding meets two conditions, whatever its evidence: it is portable, it can live without the project; and it is consistent, it contradicts no standing finding.
A finding is a fact, and a ruling is a demand on the project: a fact can be true or false and cannot be obeyed, and a demand can be obeyed or broken and cannot be true or false.
"The page is written in British spelling" is a fact, and "The page must be written in British spelling" is a ruling.
A ruling makes a rule, a specification or an instruction of the project; it may steer the research and is no part of its result, so no finding states one, and nothing is done because a finding says so.
That a ruling was made, like anything else the project did, built, changed or decided, is the project's own history, a line of its log, and no finding: "The owner ruled on 2026-12-10 that the page covers n up to 12".
What someone said is another matter: their words, recorded as said, may be a finding, whoever they are and whatever the words ask for, since recorded words oblige nobody.
"The owner said that n up to 12 works well for us" may be one, and so may "The client said the report should be set in Times New Roman", which the client may say otherwise tomorrow and which becomes a specification only when the project decides so, where it keeps its specifications.
A fact that cannot be validated is accepted as stated, its form `stated`: it needs no reference, and who said it, when and why are no condition of it and usually help.
A decision of the person's is no kind of record, and the kit keeps no card for one, on purpose: a decision may change often and a finding is stable, which is the line between the two.
Where a decision goes is the project's to say: a standing rule into its instructions file (`CLAUDE.md`, `AGENTS.md`), a decision with its reasons into a document of the project's own, one that holds for a while and that no session on another machine needs into the agent's memory, or another place the project's instructions name.
A one-off approval, the person's yes to a plan, is a line of the log entry of the work it approved.
A goal and a direction alone hold the person's word, on where the research goes, and nothing else of theirs is put there.
A card still carries what was decided about that card, as its history and never as its claim: the person's answer in a dated note on the card it moves, a choice that holds for one case in the task's resolution, the reason of a park, a block or a removal, an exception's note, the tag `do-not-reopen`.
A decision still to be made is work, the person's, and is a task in their deck; once it is made, its resolution says what was chosen, and a decision that outlives the task is written where the project keeps its decisions.
What a task built, changed or chose is said in its resolution and the log, and is no finding; what the work found out is.
The `checkup` skill reads a project's records against this part and proposes what to change.

## The kinds

| Kind | What it is | States |
| --- | --- | --- |
| idea | a thought not yet formed, the early stage of anything: it may become any other card, several of them, or a decision of the project's outside the research, and may stay an idea; a card is better small, so an idea that holds several things is split where that makes sense | open, consumed, removed |
| question | what we think we have to answer to move the research; its body says what counts as an answer, or points at where that is stated | open, answered, wrong, impossible, removed |
| task | a unit of work one owner can finish within its size: a design round, a prose sweep, upkeep, a community item; its body says what done means | open, done, aborted, removed |
| finding | a result of the research, a claim that is true or false and names its conditions: under these conditions or parameters this is or was true, or gave these numbers; each item of its evidence names its form and its target, `formal:Lib/Foo.lean#decl`, the bare word `stated` alone needing no target, and the forms it carries are its trust | standing, removed |
| goal | a destination the owner commits to: its title names the outcome, its body what reached means and how far out it lies | open, reached, given_up |
| direction | the owner's dated statement of where the research moves, its name the title and their words the body | open, closed |

Distinguishing tests: can one owner finish it within its size? then it is a task, not an idea.
Is it a thing you want to know rather than a thing to do? then it is a question.
Can you say what would count as an answer? then it is a question, not an idea.
Can its evidence be named in a form the project accepts and resolved by a machine where the form allows? then it may be a finding, by the next test; otherwise it is a claim inside a task's resolution until it earns evidence.
And can it live without the project, read as true by someone who has only the findings, its title and summary naming the conditions that bound it? then it is a finding; a demand on the project is a ruling and no record, what the project did, built, changed or decided is a line of its log, and a result that the project's next change makes untrue was written without its conditions: it is restated with them, the day, the machine or the parameters it was measured at.
A proper measurement's result is a finding, whatever it was measured on.
What was made for the finding alone, a probe, is part of it, and is described in the finding's text.
What is general to the project describes itself, how it is arranged and what it consists of, and that description is no finding; where a finding measures what the project made, the project's state is one of its parameters, named in its words and held by a `reference` item of its evidence.
What went wrong on the way to a measurement, a run that gave no usable figure, is a line of the log.
A record's id stands in no title, a finding's or a card's.
A finding's summary is written from its body, and may name a record by its id as the body may; every record that a summary or a body names is among the record's references too.
A version that says what was measured, a dataset's or the project's own commit, may stand in a finding's words, and is a `reference` item of its evidence too; a commit that only says when the project did something is taken out.
Whether another record names a finding is no part of the test, in either direction: a sound finding may be used nowhere yet, and one wrongly created may be named by many.
A finding that contradicts a standing one is not minted beside it: the two are settled first, the earlier one removed where it is overtaken or shown not to hold, or, where both are facts accepted as stated, each written with who said it and when, so that both stand.
Name the form, among `[evidence] forms`, that the answering finding's evidence would take: where none could, it is no question in this project.
A card that reads "whether to do X" is restated as what doing X would show, which is a question; where nothing is left to find out it is an idea, the decision itself never being a record.
A conjecture is a question tagged `conjecture` (`flow question … --tag conjecture`), never a finding; a dead end is an aborted task's resolution, never a finding.

Tasks stand across the main axis, idea to question to finding: a task is a unit of work, and a question's closing is its own act, never a consequence of a task's.
A record needs nothing above it: a question may stand alone, a task may come from nothing, a finding needs no question and no goal.

## The links

Five fields connect the records, one general and four with a rule.

| Field | On | Holds | Its rule |
| --- | --- | --- | --- |
| `references` | every kind | a list of record ids | none: the general link |
| `answered_by` | question | one finding | the finding that settles it, answered or impossible |
| `blocked_by` | question, task | a map of `date`, `on` (a list) and `reason` | `draw` is refused while an item of `on` holds |
| `serves` | question | a list of goal and direction ids | biases the ranking; the index lists each goal's and direction's questions |
| `consumed_by` | idea | a list of record ids | the cards that name the idea in `references`, written with the reference |

`references` is a connection with no obligation in the flow, a clue that persists: a record names what it came from, rests on or is about.
A record that a summary or a body names is among the record's references as well.
Its target is a record of any kind in any state, a closed or a removed one included, since nothing is deleted.
It is written at any mint with `--ref ID`, repeatable, and changed afterwards with `flow ref ID +X -Y`; an entry is an id that exists, never the record's own and never one it holds already, and nothing else is refused, warned of or failed because one exists.
Where the entry is an idea, the script writes the card into the idea's `consumed_by` in the same command, whatever the idea's state, and `flow ref ID -X` takes it out again: `consumed_by` is exactly the records that name the idea in `references`, and the command reports the idea as changed beside the record.
A task and a question are connected when either references the other, and the kit reads the connection from either side: the task's `for` line, the check's warning on an open question whose tasks are all closed and not read since, and the index's section on the same questions, count a task the question names as they count one that names the question; a follow-up task that is not connected to a question does not name it, and nothing is inherited from the task it follows.
A reference says nothing of order.
Cards may be minted ahead; where they have an obvious order, the later one is blocked on the earlier, `flow block LATER --on EARLIER --reason "…"`, and cards that can be worked in parallel carry no block.

## Cards, decks and hands

An idea, a question and a task are cards, and live in decks and hands; a finding, a goal and a direction are held by nobody and stand on the board.
There is one common deck and one deck for each owner, the sense of "assigned to" in a task tracker: a card's `owner` is its deck, a name of `[hand]`, or `null` for the common one, which the commands call `common`.
A new card lands in the common deck unless it is minted `--for` an owner, and a card that leaves a hand stays in that owner's deck.
A hand is what its owner is working on now, an idea being processed, a question being answered, a task being made, within the limit `[hand]` sets, the three kinds counting alike; a card's `drawn` is the hand, the date of the present hold, `null` where the card is in no hand.
`started` is the date of the card's first draw, written by that draw and kept through a return, a pass and the closing, `null` for a card never drawn.
There are two hands: the agent's, which spans its sessions and holds what its subagents do, and the person's.
The skills write `agent` and `owner` for them, the names `[hand]` gives them by default, and the names a project's `[hand]` sets are what the commands take; `common` is no owner's name, and a `[hand]` that names one is refused when `flow.toml` is read.
A task handed to another session, a prover's, stays held in the agent's hand; the handoff's log entry says where it went.
A question whose remaining step is such a task waits on it and is not held beside it: it is blocked on the task (`flow block Q --on T --reason "…"`), which returns it to its deck with its rank kept, and the task takes its slot in the hand; the task's closing ends the block, and a refill draws the question back by its rank.
A card that has to wait leaves the hand, since the hand holds only what is being worked: `flow block` and `flow park` on a held card return it to its owner's deck in the same command, and a card whose remaining steps are the person's is passed to the person's deck at that moment.

`state` stores a card's life only: every live card is `open`, a task as an idea and a question are, and a closed one is `done`, `aborted`, `consumed`, `answered`, `wrong`, `impossible` or `removed`.
The standing of a live card is calculated and never stored, the same four words for the three kinds:

| Standing | When |
| --- | --- |
| `held` | the card is in a hand: `drawn` is set; a held card carries no wait |
| `parked` | set down by decision |
| `blocked` | an item of its block holds today |
| `ready` | none of these: a refill may draw it now |

A card both parked and blocked reads `parked, blocked`; an idea is only ever `held` or `ready`, since an idea is never parked or blocked.
`flow show`, `flow find` and `flow state` print the standing, which the index, never reading the day, leaves to the block's items as written.

A closed card is in no deck and no hand, and in a pile read from its state, no file moving for it: the discard pile holds a task done, an idea consumed, a question answered or impossible (a finding settled it), the graveyard any card removed, a task aborted and a question wrong.
`flow find --pile discard|graveyard` lists one, and `flow show` names a closed card's pile.

## The session

A session is dedicated to its hand: it works the held cards that are its own work one by one until each is closed or walled, then freezes, reports what was done and stops; with four such cards in the hand it processes four cards.
A card handed to another session stays held and is not worked here.
A subagent is part of the agent that started it and no other session: a card it works is worked by this session, held in the same hand and counted against the same limit, since one hand a session is what keeps the session's context in bounds.
Every card minted on the way goes to a deck and not to the hand, a task a question spawns in the common deck unless it is minted `--for` an owner, and ranked by no mint.
A question may be answered with no task at all.
A task it spawns may be a side story, off the list (`flow rank T --clear`); it blocks the question (`flow block Q --on T`) only where the question cannot move without it.
A design round on a question is the held question itself: its record is a dated note on the question (`flow note Q --body FILE`), its discarded options one line each inside it, and no design task is minted for the round; the round mints tasks where a piece of the work is too big.
Where a round changes what a card asks or where it stands, the session restates it in the same turn (`flow restate`), so the next reader meets the present state before the history.
A round on no question, on tooling or a process, is a task tagged `design`, its record the resolution.
A decision of the person's with many tasks behind it is its design task and the tasks that reference it, the decision written where the project keeps its decisions and in the log, and a goal only where the person commits to the outcome as one; no question is minted to group them.
Where the agent needs the person's answer it asks, with its question tool where it has one, in the turn it meets the decision.
Before it asks, or puts a decision to the person's deck, it applies the `method` skill's test under "Working with the owner": a choice a test settles is the agent's, run, decided and recorded, and what is correct is never put to the person as a choice.
If the person answers, the work goes on, the answer written into the card's body (`flow note`) and the log entry.
A decision still open at the turn's end, the person having postponed it or the turn having ended first, becomes a task in the person's deck whose title names the decision, `flow task "…" --summary "…" --body FILE --for OWNER`, and the card that waits is blocked on it, `flow block ID --on TASK --reason "…"`, which returns it to its deck if it was held.
The log's State paragraph names that task and never carries the decision as prose alone; the task is drawn into the person's hand at their word, and made with the answer as its resolution.
The answer is sorted by what it is, in the same turn.
A standing rule of the project goes into the project's instructions file, where its rules live.
A change of aim is written on the goal or the direction it changes (`flow set`, `flow note`), or a new one is minted on the person's word.
Something that was found out is a finding.
A choice that holds for this one case stays in the task's resolution, where `flow about` finds it.
No card is minted to hold a decision, whoever made it, and no finding states one; a goal and a direction alone hold the person's word, on where the research goes, and the word "ruling" is not used for a record ("What the records are for", above).
A card whose remaining steps are the person's own work is passed to their deck (`flow pass ID --to owner --note "…"`, the note saying why), and leaves the agent's hand at that moment.
Parking stays for a card set down by decision, and for nothing waited on: a date and an outside event's words are items of a block.
Deviations are the person's to rule and the agent's to propose: drawing a card in the middle of a session, taking another after one that took little effort, or drawing a task straight from the deck for a prover that runs in parallel while the session works on something else.
A task drawn into the slot of the question that is blocked on it is no deviation, one card standing for the other.
A card drawn by a deviation counts against the hand's limit, one number and no second class of held card; a deviation that finds the hand full is the person's to settle with the ruling, a card returned or the limit raised.
The person's instructions, for a project or for one session, may set another way, such as drawing the next ranked card as one lands; the session then follows them and asks no leave card by card.
When a session commits is the agent's choice; a transition or a ranking commits nothing by itself, and the freeze alone requires the work committed and pushed, so that a session on another computer can go on from it.
In what the agent writes to the person, a record's first mention in a message carries its title, as `task-0012 (the title)`; later mentions in the same message are the id alone, however long the message; a few records are named each and never as a range of ids.

## What the person says

This part is guidance and no rule of the flow: the agent judges which card a thought of the person's is, and the script reads none of it.

The person's own word for a thing names the card's kind: an idea is minted with `flow idea`, a question with `flow question`, a task with `flow task`, and a goal or a direction is opened on their word alone, as ever.
A thought not yet formed is an idea, the early stage of anything: it may become any other card, several of them, or a decision of the project's outside the research, and it may stay an idea.
An idea is held to no one thing; a card is better small, so an idea that holds several things is split where that makes sense.
A fresh project starts from the idea of the project, which, as it is worked, may grow into a goal, a direction and other cards, as "The mints" (`references/mints.md`) says: where the person names no other kind, the agent starts from an idea, and the next `whatsnext` ranks and draws it and the session works it from the hand.
Elsewhere, where they name no kind and the agent is not sure, it proposes the kind in one question and mints on the answer.
The agent writes the body first, from the dialog, keeping the person's words and adding context where it is needed, then derives the title and the summary from it as "Writing a title and a summary" (`references/mints.md`) says, and mints with `--body`, which a mint of an idea, a question or a task is refused without; the source says the record came from the person, and the day, `--source "the person, 2026-03-02"`.
The card is minted into a deck, and is drawn, `flow draw ID --owner agent`, only where the person's message asks for work on it now, as any card is.
An idea is then worked as "The mints" (`references/mints.md`) says: what it produces names it with `--ref`, and `flow consume IDEA` closes it once it is folded.
An idea that became a decision of the project's and produced no card is removed, `flow remove IDEA --reason "Dropped: it became a decision, written at PLACE"`, the decision written where the project keeps its decisions and in the log.
An idea the person asks to postpone stays an idea and gains no wait, an idea being never parked or blocked: the postponement is a decision about that card, written where the project keeps its decisions, the agent's memory where its instructions name nothing else, with what it waits for, and as a dated note on the idea; its rank is cleared (`flow rank IDEA --clear`), one held in a hand is returned (`flow return IDEA --note "…"`), and no ranking places it again until what it waits for has come.

## Reading discipline

Start with `flow state`: the inbox, the due tasks, the ranked next list, the hands, the dates that have passed and the log's top entry, every line carrying its file and line.
The log is dated entries, newest first, each a level-2 heading `## YYYY-MM-DD — headline` opening with a State paragraph; `flow state` prints the whole top entry, and its State paragraph is the one a cold session trusts.
A freeze's entry closes with the Freeze paragraph, `**Freeze.** DAY.`, and `flow state` prints, on a line of its own after its first line, the day of the newest one, or says the log holds none.
Where the inbox holds no item it prints one line saying so, and where the tree holds uncommitted paths it prints one line after the Freeze paragraph's, `git: N uncommitted path(s), M of them record(s)`, adding that they came after the freeze where the log's top entry is a frozen one: a session that ended frozen leaves a clean tree, so such a line at a session's start means an earlier session left work behind, which this session reads (`git status`, `flow touched`) before it begins.
Then the generated index, which lists the ranked list with each question's `serves`, each record's waits and, on a held card, its holder, each owner's hand and deck, the open goals and directions with the questions serving each, the open tasks in no hand (each with its deck where it is an owner's), the open, parked and blocked questions, the questions whose tasks are all closed and not read since, and the settled ones.
Locate records with `flow find --words "…"`, which ranks the records that hold the words, the title's before the summary's before the body's, the first twenty unless `--top N` asks for more, with `flow find`'s filters or with `flow show ID`; open record files only by ID.
`flow about` gives the records nearest its subject first, within the same budget `flow show` keeps to.
Before a session analyses, reviews or plans on a subject, it collects what the records hold on it, with `flow about` on the subject's question, task or finding, and its report opens with what it found.
"Not measured" and "no record tracks it" are written only after a search of the records (`flow about …`, `flow find --grep …`), and "not ruled" and "never decided" only after a read of the place the project keeps its decisions as well; the sentence names what was read.
Never glob the record directories, and never read a record directory whole.
A session starts with `flow state` and then does what the person's message asks; where the message leaves open what to do, the agent recommends the next moves, the `whatsnext` skill among them.
The `whatsnext` skill reviews the agent's hand, reads the inbox, proposes what to make of each item, ranks under the focus the person gives, and refills the hand by rank; it runs when the person asks what is next, when the agent recommends it and the person agrees, or when the ranked list is empty.

## Writing discipline

Transitions go through `flow`.
A body is edited freely, by hand or with `flow note ID --body FILE`, which appends the file's text under today's date and needs no file name.
A body is a statement and a history: the statement, the text before the first dated note, says what the card is, what counts as its answer or as done, and where it stands now, and it is kept current with `flow restate ID --body FILE` (`--note "why"` adds the reason), which files what it read as a dated note, its headings as bold lines, so that the new statement may keep them; the dated notes are the history, which `flow show` prints as far as the project's budget, `[read] budget`, allows (`flow show ID --budget N` takes another bound) and `flow show ID --all` prints whole.
Every field of the front matter is written by its command — `flow set`, `flow tag`, `flow ref`, `flow serves` and the transitions — and `tags` alone also by hand.
The one record written by hand is one imported from before the flow: its whole file, with `origin: legacy`, which lets an answered question name no finding; no transition writes that value.
A body is one sentence per line, and a write that adds a markdownlint violation is reverted where markdownlint is on PATH (with the project's configuration where `flow.toml` binds one or the root keeps one, else a built-in one under which a record's `title:` is the document's title).
A transition is one shell call, or `&&` stands between transitions, so a refused mint is not read past: the commands that follow it would name a record that does not exist.
A transition's output is never piped inside such a chain (`flow make … | head -3 && flow finding …`): a pipe exits with its last command's code, so a refusal no longer stops the chain, and the lines cut may be the notice or the notes a mint prints after its first line; where the output is long, the transition is a call of its own.
Three writes or more that are known together are one `flow batch FILE`, a JSON object a line, written whole or not at all: one run of the linter, one of the index, and every refused row named at once (`references/batch.md`).
A question's body says what counts as an answer, or points at where that is stated; a goal's body what reached means and how far out it lies; a task's body what done means.
The script reads none of these: they are the session's practice, and the title is the one field stating a goal or a question, the summary explaining it.
A body refers to a repository path, a document, a probe, a dataset, by a Markdown link whose target is the path from the project root (`[the theorem](<papers/alpha.md#Theorem 2.1>)`, the angle brackets where the target holds a space), an absolute path or one climbing above the root by `..` being outside the tree and failing V24 as an evidence item's fails V6; a URL, a bare `#anchor` and a path in backticks are prose, so the check never fails on a guess.
A URL is prose to that check alone: markdownlint refuses a bare address in prose (MD034), which is written `<https://example.org>`, a URL with its scheme, or `<name@example.org>`, or put between backticks.
The front matter is the subset of YAML the script writes: plain scalars, single-quoted strings (a quote doubled inside), double-quoted strings with escapes, `null`, `true`/`false`, integers, block lists (`- item`) and one-level maps; a hand edit stays inside that subset, and `flow check` reads every record back.
A record points at where its subject is STATED and never restates it, because the statement moves and a copy does not.
A finding is the one record that says its subject: its title and summary state the claim with the conditions that bound it, the regime, the range, the version, and never less than the statement does; where the conditions are the hypotheses of a statement a machine checked or a document numbers, the evidence item is where they stand in full.
A design record is never authority: a record points at a round for its reasoning or its history, never cites it for a rule, a criterion or a method, since the criteria a round fixed bound that round alone.
Run `flow check` before committing; the project's hook runs `flow check --staged`, the same check on the index, as well.

## The log entry

`flow log add FILE` writes the entry FILE holds at the top of the log, under its title: reflowed to one sentence per line, a bold label of at most four words ending in a period, such as `**State.**` or `**Theorem 2.1.**`, a parenthetical allowed after its words as in `**Proposition 5.3 (Jen 1990).**`, or an italic label at a line's start such as `*Proof.*` or `*(i) The bound.*`, kept with its sentence, and reverted where markdownlint reports a violation the log did not have, as a record's write is.
`--freeze` adds the freeze's mark, the paragraph `**Freeze.** TODAY.` with today's date, at the entry's end where FILE holds none; an entry extended by hand takes the paragraph by hand, and what else it holds is the agent's.
It refuses an entry that does not open with its `## YYYY-MM-DD — headline` and its State paragraph, labelled `**State.**` or `**State (…).**` with a parenthesis of the project's, one dated after today or before the top entry, and a file holding two entries.
An entry and a note are dated the day they are written: a session that crosses midnight dates its entry by the day of its freeze, and where the work was the day before, the State paragraph or the note's first sentence says so.
A session that lands one thing after another adds an entry at each landing, several on one day, and rewrites none: the newest entry's State paragraph and headline are the present ones, and the checks read the records' names from every line the log gained.
A session's entry says in one sentence what its own approach to a card was, formed before it read what earlier work left, and which approach it took, as the `method` skill's "The problem before the plan" has it.
An entry of a session that worked no card, as a migration or a checkup may, says none.
Every entry carries a paragraph labelled `**Decided alone.**` of what the agent decided without the person, `nothing` where it decided nothing, so that a reversal costs the person one word.
Every entry names, in one line, the model and the plugin's version the session ran on, the version being at the end of `flow state`'s first line; where the project keeps the record of runs (`[paths] runs`), that line is the one `flow run line` prints, carried as printed.
`flow log add` notes on standard error, and refuses nothing, where the entry's line for this session is not what `flow run line` prints at that moment.

`flow state --check`, at the freeze, decides what a machine can see of it and prints one line per failure:

- the log's top entry is not dated today while the tree has changed since the commit of the newest committed entry — any commit since, on a shared repository another's as well;
- the log's top entry is dated today and holds no Freeze paragraph, the line saying what to add; it is read from the log alone, without git;
- a record changed since that commit, and no line the log gained since that commit names its id, in an entry added or in the committed entry extended: written out, or within a range of the same prefix and width, `finding-0015…0035` (an en dash or three dots for the ellipsis, written with no spaces around it) naming every id from 0015 to 0035; the entry the commit holds describes a record as it stood then, so a record it names and that changed since is asked for again; a ranking changes no record, the ranked list being a file of its own, so the entry names no card for its place on the list;
- a subagent of this session, by the harness's own statement, has no line in the record of runs, where the project keeps one; `flow run pending` lists them.

It prints each hand's held cards for the State paragraph, each with its drawn date and its age in days, and fails on none: each hand continues its own work.
An inbox holding items fails nothing, since the next session reads it.
Where no git remote is configured it prints a note and fails nothing: the freeze's commit has no backup beyond this clone.
The date and the names need git and a committed log; where either is missing, the check says which part it did not decide.
`flow touched` lists the records the second part reads, those changed since the commit of the newest committed entry, each with its title, type and state, so today's entry names them without the ids gathered by hand: `--unnamed` only those no line the log gained since that commit names, `--ids` the ids alone on one line, `--since REV` since another commit, a record then named by a line the log gained since REV.
Against a commit made before the ranked list had a file of its own, a record whose only change is its rank, or the loss of that field, is left out of the list and printed on one line at the end (`re-ranked only: id, id, …`), under `--json` as `reranked_only`, and out of `--ids`; the entry does not name it.
A ranking is no read: `flow rank --set` writes an order and refreshes no `checked` date, while `flow rank ID N`, a judgment about that one record, refreshes a question's, and `flow checked ID …` records a read, so a question the session reviewed is named.
It exits 1 when a part fails, else 2 when a part could not be decided, so a freeze it could not see whole is never read as clean, else 0.
What it cannot see stays the session's, and it prints those steps as a checklist the freeze's report answers (under `--json` the list `session_steps`): the conversation's inventory item by item, the sweep by meaning over the documents the session's records touch, the agent's memory checked, and the gates by exit code; the `freeze` skill is the whole of it.

## The commands and where the rest is

The rest of this skill is in nine files under `references/` beside this one, each opened when the work reaches it; a session that only reads the state, writes a note and a log entry and runs the checks needs none of them.
Each is read with the agent's file tool at this skill's own path (`${CLAUDE_PLUGIN_ROOT}/skills/flow/references/…` under Claude Code).

| The work | The commands | Read first |
| --- | --- | --- |
| reading | `flow state`, `flow find`, `flow show`, `flow about`, `flow table`, `flow graph`, `flow tags`, `flow directions`, `flow artifacts`, `flow parts`, `flow forms` (its `--offered` writes `[evidence] offered`, `references/fields.md`), `flow balance` (`references/balance.md`), and `flow pages`, which the dashboard asks and a session does not run | nothing; `references/fields.md` for a view's options |
| a note, the log, the checks | `flow note`, `flow restate`, `flow log add`, `flow touched`, `flow state --check`, `flow check`, `flow index` | nothing; "The log entry" above |
| minting a card or a finding | `flow idea`, `flow question`, `flow task`, `flow finding`, `flow goal`, `flow direction` | `references/mints.md`, since a title, a summary and a value are judged by its rules and a refused mint costs a round; `references/evidence.md` before a finding |
| the hand and the list | `flow draw`, `flow return`, `flow pass`, `flow rank`, `flow park`, `flow unpark`, `flow block`, `flow unblock`, `flow checked` | nothing; `references/fields.md` for what a block's item may be |
| closing | `flow make`, `flow abort`, `flow remove`, `flow consume`, `flow answer`, `flow wrong`, `flow impossible`, `flow reopen`, `flow reach`, `flow giveup`, `flow drop` | `references/closings.md`, since each closing has its own conditions and the wrong one is refused |
| splitting a card | `flow split`, `flow balance` | `references/balance.md`, since a split is judged by its criterion and its plan decides every link |
| a record's fields | `flow set`, `flow ref`, `flow serves`, `flow tag` | `references/fields.md` |
| evidence | `flow evidence`, `flow crosscheck` | `references/evidence.md` |
| the record of runs | `flow run pending`, `flow run add`, `flow run list`, `flow run line`, `flow role` | `references/runs.md` |
| the reports, the log's archive, other prose | `flow report`, `flow log archive`, `flow reflow` | `references/log.md` |
| many writes in one run | `flow batch` | `references/batch.md` |
| the project | `flow init`, `flow doctor`, a bulk operation with `--from` or `--plan` | `references/project.md` |
