# The checkup

`/research:checkup` reads the project's records against what they are for, and says what to change where they hold something else.
It is the [`checkup`](../../plugins/research/skills/checkup/SKILL.md) skill, which has no script of its own and runs the [flow](flow.md)'s commands; with another agent, ask it to check the records.
This page is what it does, what it reads, what it reports, what is yours to say, and its words.

## When it runs

You call it: `/research:checkup`, or "are the records in good shape".
A scope may follow the command, `/research:checkup the findings`; without one it takes all of the records, and the report says which it took.
It is worth a run when the records have grown fast, after a project changes what it mints, and before a review of the open work.
A move to a new release ends by asking whether to run it, and "What's next?" never proposes it.

## What it does

The records hold research and the work around it: a finding is a fact that says under which conditions something is or was true, and it reads without the project.
A demand on the project, a list of what was built and a decision are no findings; [Flow cards](flow-cards.md) specifies a record.

1. The measures first: `flow state`, `flow balance` and `flow check`.
   No verdict comes from a measure; it says where to start reading.
2. The findings, in groups: those resting on the files many findings rest on, those on `stated` alone, those of the tasks many records name, and those nothing names.
   Each one read gets a verdict, from the table below.
   A proper measurement's result is a finding, whatever it was measured on; what was made for the finding alone, a probe, is part of it and described in its text; what is general to the project, how it is arranged and what it consists of, is no finding, and where a finding measures what the project made, the project's state is one of its parameters, named in its words and held by a `reference` item of its evidence; a run that gave no usable figure is a line of the log.
   A record's id is taken out of a title and left in a summary, and a record that the title, the summary or the body names is among the finding's references; a commit or a dataset's version that says what was measured stays, held by a `reference` item of its evidence too, and a commit that only says when the project did something is taken out.
   A restatement is written from the evidence and carries over no clause the evidence does not assert; of two copies the one that stays states every clause of the one removed; a finding whose kind is in doubt is reported as unsure.
   Where the standing findings are more than about a hundred, they are read a page at a time by evidence file (`flow find --type finding --by-evidence --summaries --budget 12000`, the next page by `--from N`), each verdict goes to a verdicts file that a note on the run's task names, or, where the run is no task's, the report and the log entry, fresh readers mark what does not read without the project, and the restated texts are read by fresh readers before they are written, so that the [freeze](freeze.md) has nothing left to read for them.
3. The questions that a decision answered, and the open ones that only a decision could settle.
4. The cards: a block that no longer holds while what it waited for has not come, a wait written in a card's body that no block holds, and the ideas never drawn.
5. The rules: the sentence of your instructions file that asks for such records, quoted, with the edit that would stop it.
6. The report, before any write.
7. The treatment, on your word.

| Verdict on a finding | What it is | What is proposed |
| --- | --- | --- |
| a finding | a fact that reads without the project, a person's words recorded as said among them | nothing |
| a finding to fix | a result with a record's id in its title, or a detail only the project explains in its words, a result inside a line of the log, or one that lacks the conditions it holds under | a restatement |
| a ruling | a demand on the project | removal, once the rule is written where your project keeps its rules |
| a line of the log | what the project did, built, changed or decided | removal, once the log or the task says it, the run's own log entry where no task holds it |
| a copy | it repeats another finding | removal, its evidence going to the one that stays |
| one of two that contradict | two standing findings that cannot both hold | one removed, or both restated with who said each and when |

## What it reads

- The records, through `flow balance`, `flow find` and `flow show`, and the evidence where a verdict turns on it.
- The instructions file, its `## Records and method` section whole, where your project's own rules for its records stand.
  `### Reviews` holds the rules or names the page of the project's that holds them, and a skill that reads the part reads that page.
- The log, the tasks and the places your project keeps its decisions, which a removed record's content must already be in, or be put in first.

## What it reports

A row a group: what was read, how many of how many, the verdicts with their counts, and what is proposed.
Under the table come three examples a verdict, each with its id and title, and the rules of the project's own with the edits proposed.
A group too large for the session is read as far as it goes, and nothing is proposed for the rest.
Where the agent is unsure, it says so and leaves the record out of the plan.
One table, its project invented:

| Group | Read | Verdicts | Proposed |
| --- | --- | --- | --- |
| findings on `doc/decisions.md` | 12 of 12 | 7 rulings, 3 lines of the log, 2 findings | 10 removals |
| findings on `stated` alone | 9 of 9 | 6 findings, 1 ruling, 2 that contradict each other | 1 removal, 2 restatements |
| findings nothing names | 30 of 84 | 24 findings, 4 findings to fix, 2 copies | 4 restatements, 2 removals |
| questions resting on `stated` | 3 of 3 | 2 settled by a decision, 1 a question | 2 removals |
| ideas never drawn | 11 of 11 | 2 overtaken, 1 yours to drop, 8 left | 2 removals, 1 question to you |

The plan itself is files you can read, kept outside the records: a [`flow batch`](flow.md) file of the notes, the evidence and references moved, the questions reopened and answered, the parks, the removals and the blocks, each removal with its reason, and a file of the restatements.
Both files are run once on a throwaway copy of the project, with `flow check` after them, before you see them.
Where the findings are many, it is a `flow batch` file a part you may take or leave instead: the removals, each with the rows it needs, the restatements, the other questions, the cards.
Each part is run on the throwaway copy alone, with `flow check` after it, then all of them in that order, and the parts you took are applied in the same order.
What a run left for another is given by ids, or as a task that lists them.

## What is yours to say

- Which parts of the plan are applied; many records change at once, so you see the plan first.
- Each edit of your instructions file, and where a decision goes; the checkup moves none into a file of your project's without your word.
- An idea, a question or a task minted from your own words is put to you, never removed on the agent's judgment.
- A label in one of your documents that names a finding to be removed is yours to edit, and the finding stays until it is gone.
- A question tagged `do-not-reopen` is put to you first.
- Who said two statements that contradict each other, and when, is asked of you where no record holds it.
- A goal and a direction are yours: the checkup says what it sees of one and proposes nothing for it.

Which findings are findings is the agent's judgment by the test, and it is not put to you as a choice.

The treatment starts from a tree whose records are committed, so that one revert undoes it.
A removed record keeps its card, and its reason opens `Wrongly created:`, `Dropped:` or `Shown not to hold:`.
A restated finding loses its crosscheck, and the next [freeze](freeze.md) reads it again, unless its new words were read before they were applied.

## Words

- **checkup** — a health check of the records: the measures, a look where they point, a report, and a treatment only where something is odd and you agree.
- **ruling** — a demand on the project, which can be obeyed or broken, where a fact can be true or false.
- **line of the log** — what the project did, built, changed or decided, its own history and no finding.
- **treatment** — the plan applied on your word.
