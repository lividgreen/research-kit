---
name: checkup
description: A checkup of the project's records — whether they hold what the flow says records are for, and what to change where they do not. The measures `flow balance` prints are read first, then the findings in groups against the test of a finding (a result that names its conditions and stands outside the project), findings that contradict each other, the questions a decision answered, the cards that wait, the ideas never drawn, and the project's own rules that made the shape; reported with counts and a plan before any write, then applied on the person's word. Use as `/research:checkup`, optionally with a scope (`/research:checkup the findings`), when the records have grown fast, after a project changes what it mints, before a review of the open work, and when a migration to a new release proposes it. When the person says 'checkup', 'check the records' or 'are the records in good shape', they mean this skill — call it every time, even if it ran earlier in the session, and take every step.
license: Apache-2.0
compatibility: No script of its own; runs the `flow` skill's script (`flow state`, `flow balance`, `flow check`, `flow find`, `flow show`, `flow batch`, `flow set --from`, `flow log add`).
metadata:
  version: "0.20.1"
  requires: flow
---

# A checkup of the records

The records hold research, and a project that works fast fills them with other things: a decision minted as a finding, what a task built minted as a result, a question a person's word answered, a card that waits for something nobody wrote down.
The checkup is the health check of a project that feels well: the measures first, then a look where they point, a report, and a treatment only where something is odd and the person agrees.
It judges by the `flow` skill's tests and adds none of its own.

`flow …` below is the `flow` skill's script, run as that skill says.
Where the `flow` skill is not loaded, load it before the steps, and read "What the records are for" and "The kinds" in its `SKILL.md`, "The closings" and "Questions in practice" in its `references/closings.md`, and, before a restatement, "Writing a title and a summary" in its `references/mints.md`.

## The project's part

The project's own rules for its records stand in its instructions file, under `## Records and method`: what it mints a finding for, what it holds a report to, where its decisions go.
The checkup reads that section whole, since a rule of the project's own is the likeliest cause of what it finds, and a rule the kit's text contradicts is said in the report and never applied silently either way.
`### Reviews` holds the rules or names the page of the project's that holds them, and a skill that reads the part reads that page.
The scope of a run is what the person gives with the command, and otherwise all of it; the report says which it took.

## The procedure

1. **The measures.**
   `flow state`, then `flow balance --top 20`, and `flow balance --json` where the ids are wanted; `flow check`, whose failure is named in the report and mended on the person's word, as the treatment's first act.
   Nothing is judged from a measure: a finding that nothing names may be sound, a file many findings rest on may be a report of many results, and a day of many mints may be the one the project's earlier material was brought in.
   The measures give the order of reading, and the counts the report opens with.
2. **The findings, in groups.**
   Where the standing findings are more than about a hundred, read `references/many-findings.md` before this step: it holds how so many are read, judged, read again and laid out.
   The groups, in this order, a finding read once where it is in several: each file under `Rested on most` (`flow find --refers PATH --type finding`); the findings on `stated` alone (`flow find --form stated --only`); each task under `Named most` that many findings name (`flow find --refers TASK --type finding`); the findings nothing names (`flow find --type finding --unnamed`).
   A finding is read by its title, which is its claim, and by its summary where the title does not settle it (`flow show ID`); the evidence is opened where the verdict turns on what it is.
   Each finding read gets one verdict:
   - **a finding**: a fact that can live without the project, under which conditions or parameters something is or was true, or gave which numbers; a person's words recorded as said are one, whoever said them and whatever they ask for, with or without a reference; it is left as it is, and where its words lack who said it and when, the report says that the context would help and proposes nothing;
   - **a finding to fix**: a result with a record's id in its title, a commit that only says when the project did something or another detail only the project explains in its words, or without the conditions it holds under, the day, the machine, the parameters; it is restated, the detail out and the conditions in, a version that says what was measured staying and held by a `reference` item of its evidence too; the conditions are read from the evidence, opened, and where it does not give them the finding is reported as unsure and left;
     an id is taken out of a title and left in a summary, and a record that the title named, or that the summary or the body names, is added to the finding's references where it is not there (`flow ref F +ID`), in the same run; where the id stood for evidence, that item is moved onto the finding;
   - **a ruling**: a demand on the project, which can be obeyed or broken, such as "The page must be written in British spelling"; it is proposed for removal as wrongly created, its reason naming the place the rule is written, and it stays standing until the rule is written there on the person's word;
   - **a line of the log**: what the project did, built, changed, decided or ruled, such as "The results page has three sections and one table" or "The owner ruled on 2026-12-10 that the page covers n up to 12"; it is removed as wrongly created once the log or the task's resolution says it, a note added to the task first in the same run where neither does (`flow note TASK --body FILE`), and where no task holds it the run's own log entry says what the finding said, by its id, and the finding is removed;
     a line of the log with a result inside it is a finding to fix: it is restated to the result, what was built going to the task's note;
     a proper measurement's result is a finding, whatever it was measured on, and no line of the log; what was made for the finding alone, a probe, is part of it, and is described in the finding's text; what is general to the project describes itself, how it is arranged and what it consists of, and that description is no finding; where a finding measures what the project made, the project's state is one of its parameters, named in its words and held by a `reference` item of its evidence; what went wrong on the way to a measurement, a run that gave no usable figure, is a line of the log;
   - **a copy**: it repeats another finding; it is removed, the reason naming the one that stays, after the evidence items and the references the copy holds and the other lacks have gone to the other; a composite and its parts are no copies;
     the two wordings are compared before one is chosen to stay; the one that stays states every clause of the one removed, the clause it lacks being moved into it, or the earlier finding restated as that clause alone where it says something the later does not; an earlier stage of a result is treated so;
   - **one of two that contradict each other**: no two standing findings may; where one is overtaken or shown not to hold it is removed with that reason, and where both are facts accepted as stated, each is restated with who said it and when, as the records, the log or the person give them and never guessed, so that both stand, or the earlier one is removed for the later; where neither is known, the pair is put to the person.
   Whether another record names a finding is no part of any verdict.
   A finding whose kind is in doubt is reported as unsure.
   A restatement is written from the evidence, opened, and carries over no clause of the old words that the evidence was not seen to assert.
   Before a removal is proposed, `flow show ID` is read for what rests on the finding: a question it answers, a part of a document whose label names it (`stated in:`), a composite it is a part of.
   A composite holds its parts' claims and evidence, so it is read, and given its own verdict, with the part.
   A question a copy answered is reopened and answered by the finding that stays (`flow reopen Q --reason "…"`, `flow answer Q --by F`), in the same run, one tagged `do-not-reopen` on the person's word alone: on that word the tag is lifted and put back by rows of the same file (`flow tag Q -do-not-reopen`, `+do-not-reopen`), and without it the copy stays.
   A question answered by a finding removed for another cause is likewise reopened, and answered where a standing finding settles it.
   A parked question whose reason names a finding proposed for removal, which no link shows and `flow find --parked --grep finding-NNNN` finds, is parked again in the same run with a reason that names the place of the decision (`flow park Q --reason "…" --revival "…"`).
   A label that names a finding proposed for removal is put in the plan with the edit of the document, which is the person's to take, and the finding stays until the label is gone.
   A verdict is given to a finding that was read and to no other: a group too large for the session is read as far as it goes, the report says how many of how many were read, and nothing is proposed for the rest.
3. **The questions.**
   Each answered question `flow balance` names as resting on a finding on `stated` alone is read with that finding, and the measure says nothing of it: a question that a fact accepted as stated answers may be a question of the research.
   A question answered by a finding that step 2 gave the verdict of a ruling or of a line of the log is held to the kinds' test: where a finding with evidence could answer it, it is reopened, and where none could, it was no question of the research and is proposed for removal as wrongly created (`flow remove Q --reason "Wrongly created: …"`, which takes an answered question), the decision kept where the project keeps its decisions.
   A question tagged `do-not-reopen` is put to the person first, and the place the decision is written says that the matter is not asked again, since a removed question is in none of the index's lists.
   Each open question is held to the kinds' test, whether a finding with evidence of a form the project accepts could answer it; one that only a decision could settle is restated as what the choice would show where something is left to find out, and otherwise proposed for removal, with the task in the person's deck that holds the decision where they have not taken it.
4. **The cards.**
   The ranked list: how many cards are ready and how many wait, and each card `flow balance` names as carrying a block none of whose items holds, its reason read against what has happened since: where what it really waited for has not come, it is proposed for a block on that (`flow block ID --on … --reason "…"`), and where it has, it is left ready.
   Each ready question or task of the ranked list whose body names a wait that no block holds is proposed for the block.
   The ideas never drawn, oldest first: each is read, and one that the work has overtaken, or that repeats a card minted since, is proposed for removal with that reason.
   A card minted from the person's own words, an idea, a question or a task, is theirs to drop: it is put to them as a question and never removed on the agent's judgment; one they postpone loses its rank, the postponement written where the project keeps its decisions and as a note on the card.
   A task connected to no question is nothing odd, tasks standing across the main axis; the share is reported and no task is proposed for anything because of it.
5. **The rules.**
   For each group of steps 2 to 4 that got a verdict other than "left", the cause is looked for in the project's own rules: the sentence of the instructions file that asks for such a record, quoted with its place, and the edit that would stop it.
   A page of the project's that gathers decisions and that findings rested on is named as a document of the project's, and where its decisions should go is the person's to say.
   The size of the instructions file is reported from `Read whole` beside what the section holds that restates a skill.
6. **The report, before any write.**
   The checkup has written nothing so far, the note that names a large run's verdicts file apart.
   The report opens with the counts `flow balance` printed: the standing findings, how many of them rest on `stated` alone and how many no record names, and the open cards.
   Then comes a table, a row a group: what was read, how many of how many, the verdicts with their counts, and what is proposed; under it three examples a verdict, each with its id and title, and the rules of step 5 with the edits proposed.
   The treatment is laid out as files the person can read, kept outside the records: one `flow batch` file of the notes, the evidence and references moved, the questions reopened and answered, the parks, the removals and the blocks, in that order, each row with its reason in full, and one file for `flow set --from` of the restatements.
   A row of `flow set --from` is `{"id", "field", "value"}`, a field a row.
   Both files are run once on a throwaway copy of the project (`flow --root COPY batch FILE`, then `flow --root COPY set --from FILE`), with `flow check` after them, so that the plan the person is shown is one that applies and leaves the check passing, and the report says what `flow balance` reads there.
   What was not read is said, and so is each place where the checkup was unsure, which stays out of the files.
   Which findings are findings is the agent's judgment by the test and is not put to the person as a choice; that many records change at once is a project-level operation, so the person sees the plan and says which parts are applied.
7. **The treatment, on the person's word.**
   It starts from a tree whose records are committed, so that one revert undoes it.
   The parts they took are applied, what must be written first: the edits of the instructions file and of the places decisions go, each on the person's word, a removal whose text they did not take being dropped from the file; then `flow batch FILE`, all or none, whose closing lines name each live record and each part of a document that names a record the run removed, every one of which is then decided, its reference dropped where its words no longer name the record, its text restated or the card left with a reason; then `flow set --from FILE`, a row it refuses being settled with a single `flow set`; then `flow check`, which passes, or the report names each problem that stands.
   A restated finding loses its crosscheck, and the freeze's reader takes it again, unless its new words were read before they were applied; the report says how many.
   `flow balance` is run again, and the log entry says what was read, what was removed, restated and blocked, by ranges of ids, with the counts before and after, and what was left for another run.
   What was left for another run is given by ids, or as a task that lists them.

## Rules

- The checkup reports before it writes, the note that names a large run's verdicts file apart, and writes only what the person took.
- No verdict comes from a measure, a count or a tag: a record is read before anything is proposed for it.
- A goal and a direction are the person's: the checkup says what it sees of one and proposes nothing for it.
- A removal keeps the card, and a record removed by mistake is restored from git; the reason opens with `Wrongly created:`, `Dropped:` or `Shown not to hold:`, whichever it was.
- A finding that is sound and that nothing names is left alone, and so are a person's words recorded as said, with or without their context.
- Nothing is removed whose content is written nowhere else: the task's note, or the place of the decision, comes first; a line of the log that no task holds is the one case written after, in the run's own log entry.
- The findings are the agent's to judge, and the person's decisions are the person's to place: the checkup moves no decision into a file of the project's without their word.
