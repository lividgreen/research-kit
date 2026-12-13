# Mints, titles and values

This file holds the mints, how a title and a summary are written, and how a value and a size are judged, and a session opens it before its first mint and before a value or a size is judged.

## The mints

Only the mints mint, one per kind, each the kind's name; every one takes the title as its one positional, `--summary "…"` (an idea, a question, a task and a finding are refused without one, a goal and a direction may have none), `--ref ID` (repeatable), `--tag T` (repeatable), `--source S` and `--body FILE` (required for an idea, a question and a task, `-` reading it from the standard input), and a mint of a card (an idea, a question, a task) `--value V` and `--for OWNER`, which puts the new card in that owner's deck and the common deck without it.
A tag is a word several records share, so that `flow find --tag` lists them: before a new one the session reads `flow tags --counts`, and a mint or a `flow tag` that writes a tag no other record holds says so.

| Mint | The kind's own flags |
| --- | --- |
| `flow idea "…" --summary "…" --body FILE` | `--value`; `--for OWNER` |
| `flow question "…" --summary "…" --body FILE` | `--serves ID` (repeatable): an open goal or direction; `--size`; `--value`; `--for OWNER` |
| `flow task "…" --summary "…" --body FILE` | `--size`, `--value`, `--due YYYY-MM-DD`, `--after "…"`, `--for OWNER` |
| `flow finding "…" --summary "…"` | `--evidence FORM:TARGET…` (one or more, repeatable, required unless `--compose` is given); `--compose ID ID…`, a composite of two standing findings or more (below, "A composite finding" (`evidence.md`)); `--answers Q`, the open question it settles, which closes answered; `--exception NOTE`, a person's direction, below in "Evidence and trust" (`evidence.md`); `--value` |
| `flow goal "…"` | none |
| `flow direction "…"` | none |

A title over `[card] title_max` characters (100 where unset) and a summary over `[card] summary_max` (500) are refused, the refusal giving the length, the limit, where the rest goes (the summary for a title and the body for a summary) and, on a line of its own, the text cut at the limit (`at the limit it reads: «…»`), so the rewrite has a mark; a summary is one paragraph on one line of the file, and a newline in one is refused.
`--value` is one of `[card] values`, `low`, `medium` and `high` in rising order where `flow.toml` binds none, and never required: a card minted without it is not judged and carries `value: null`; a word outside the list is refused, the refusal naming the list; a finding takes it as a card does, and one minted without it has no `value` key and reads as not judged.
A question is minted with its `checked` date at today; a finding it comes from, or a wrong question it re-states, is a `--ref`, and a document it is framed from, an ADR or a report, is its `--source PATH`.
A source with a path's shape (no space, a `/` or an extension) is held to the tree; one in words takes a space.
The words that went before this model are answered with the new way: `capture` is `flow idea`, `frame` is `flow question "…" --summary "…" --body FILE --ref IDEA` and `flow consume IDEA` once the idea is fully processed, and refining a question, the act of minting its first tasks, is `flow task "…" --summary "…" --body FILE --ref Q` for each, `flow question "…" --summary "…" --body FILE --ref Q` for a sub-question.

A minted task gets no rank by itself, whatever it references: ranks are written only by `flow rank`.
A task minted for work now is drawn with `flow draw ID` and ranked at the next ranking, the refill never drawing an unranked card; `flow ref T +Q` after the mint ranks nothing either.

An idea is worked, not only framed: drawn into a hand like any card, it produces what it holds, ideas, questions, tasks, findings, goals and directions, each naming it with `--ref` and listed in its `consumed_by` as it is minted, until everything in it is folded into them and the idea is fully processed, when `flow consume IDEA` closes it, or it is removed; an idea put back partly worked is returned, its note listing what it produced so far.
Reading an idea for a destination the person would commit to and for where their interest points is part of working it: it is done while the idea is held, before it is consumed, and never while the idea stands in a deck; the project's first ideas are the likeliest to hold them.
What it finds it puts to the person with its question tool where it has one, in the turn, the goal's title drafted from the person's words; each is minted on their answer, `flow goal "…" --ref IDEA` or `flow direction "…" --ref IDEA`, and the questions minted from the same idea are given `--serves`.
One put to the person and left unanswered is a decision open at the turn's end: a task in the person's deck whose title names the decision, minted `--ref IDEA`.
No card is blocked on it, an idea being never blocked; the decision is folded into that task, which is among what the idea produced, so the idea is consumed like any other once the rest of it is folded.
On the person's answer the task is made with it, the goal or the direction is minted `--ref IDEA`, and the idea's questions are given it with `flow serves Q +G`.
A goal and a direction stay the owner's: none is minted unasked, and an idea that holds neither produces neither.
One in an idea not yet drawn waits for that idea's working; one the agent meets in a finding or in the person's own words is put to the person in the turn in the same way, and none is minted unasked.
A fresh idea is an open one whose `consumed_by` is empty, calculated and never stored; no mint closes an idea, and `flow consume IDEA` is refused on a fresh one, since an idea that produced nothing is removed with a reason.
A thought that holds several things produces one idea per thing while it is worked; there is no split command.
An idea's size is its independence, not its length: two thoughts that can be framed, worked or dropped apart are two ideas, and a long body that gives one thought its context stays one idea.

A task is work that is big, or that must outlive the turn: a later session or the other hand needs to know it is underway or done, or its result has to be linked; either test is enough, applied with judgment rather than a limit.
Work that passes neither is done in the turn and named in the log entry, and an operation on a card is never a task.
An operation that finds a big piece of work recommends a task and does not do it: `flow task "…" --summary "…" --body FILE --ref ID` mints it, its body saying what was being attempted and what done means.
Independent pieces of work are not bundled into one task, and a task whose done cannot be stated at once is split; `size` is an estimate for ordering.
A task may carry a due date (`--due YYYY-MM-DD`, `flow set T due DATE|none`), which never moves a rank: the index lists the open tasks that have one under `Due`, soonest first, `flow state` prints that list first, within `[index] due_within` days where `flow.toml` binds it (the index keeps the whole list, since it never reads the day), and names a date that has passed, and `flow check` warns on one, never fails; a not-before date is a block on the date written alone (`flow block T --on 2026-12-01 --reason "…"`), which holds until that day.
A due date is a day of the calendar: `--due 2026-13-01` is refused.
A task may carry a post-done instruction (`--after "…"`, `flow set T after "…"|none`), free text written at the open and printed by `make` and `abort` at the close for the agent to follow; a repeat is the agent minting the follow-up after the make, no interval in the script.
Tags are free words and no vocabulary is validated: `research` and `upkeep` are the usual ones, written at the mint (`--tag`) and changed after it with `flow tag ID +T -U`, a project's own words beside them; `flow tags` reports every tag in use with the records carrying it and the records carrying none, and a project's rule that rides on a tag is unchecked.
The tag `rider` marks a task riding the next piece of work handed to another session, read by `flow find --tag rider --ready`; the tag `conjecture` marks a conjecture.
The tag `revival-owner` marks a card parked until the person says so, whose park reads `--revival "on the owner's word"`; `flow find --tag revival-owner` lists the cards that wait on the person's word.
The park owns the tag: `flow unpark` removes it and says so in one line of its output, and a restate removes it too unless `--tag revival-owner` is given again; the script writes and looks for neither the tag nor the phrase on its own, so the agent passes both.

## Writing a title and a summary

A record has two fields for what it is, each written for a reader who has no other record open, the person looking at a card on a list and the agent reading one before it opens the file: the title says what the card is, and the summary explains it.
Both are derived from the body, which is written first: an idea's body holds the thought, in the person's words where it came from them, a question's what counts as an answer, a task's what done means.
The agent writes both at the mint and changes either with `flow set` when the person says so or the work shows the card was misread.
Before a mint the session looks for the card that may already hold the thing, `flow find --words "…"` with the words of the title it is about to write, and adds to that card where there is one.

The limits are the project's, and `flow state` prints them in its first line: a session reads them there before its first mint, and a refusal for length is for a session that did not.

A title is a line that says what the card is, whole, at most `[card] title_max` characters:

- a question's title is the question, asked or opening with *whether*, and "whether to do X" states a decision and is no question's title;
- a task's is the act, its verb first;
- a finding's is the claim as one sentence;
- an idea's is the thought;
- a goal's is the outcome;
- a direction's is its name.

A title's subject is never an id, a section number or a row's code, it is never a bare label of a topic (a word or a noun phrase that names where the thing is and says nothing of what it is), and it ends with no colon.

A summary is one to four sentences in one paragraph, at most `[card] summary_max` characters: what the record states, asks or does, in which setting, and what it is for.
It holds the words a search for the card would use: the project's own term for its subject and, where the thing has another common name, that name too; and it names every thing it speaks of, with no "this" or "the above" for something outside the card.
It names another record by what that record is, the id after it in parentheses where it helps, and it does not say where the thing is stated or what became of it: where the thing is stated, with the argument and the evidence, is the body's, and the card's history is the body's dated notes.

An invented card, to show the two together:

- title: `Does every A have the property B?`
- summary: `Asks whether every A has the property B in the finite case, the case the first draft of the argument covers; the answer decides whether the hunch from the talk (idea-0001) is worth a proof.`

A title that was the whole statement, and fits a summary, becomes the summary with `flow set ID title "NEW" --to-summary`; elsewhere the summary is written from the body.
`flow doctor` notes the live records whose title is over the limit and the live ideas, questions, tasks and findings with no summary, and fails nothing for them.

## Judging a value and a size

An idea, a question and a task carry a `value`, how much the card is worth to the project, one of `[card] values` or `null` while nobody has judged it; a question and a task carry a `size` besides, an estimate of the effort, one of `[question] sizes`.
A finding carries a `value` too, optional: one minted without it, or written before the field, has no key and reads as not judged, and nothing rewrites it.
A goal and a direction carry neither.
The agent judges the `value` at every mint of a card, and the `size` at a question's and a task's, from the card's title, its summary and the work it opens; it leaves `--value` out only where it cannot judge, and the card is judged later.
It changes either with `flow set ID value V --note "why"` or `flow set ID size S --note "why"` when the person says so or the work shows the judgment was wrong (a consequence, a discussion, a finding), the note saying what changed it; `none` clears one (a card's `value` is then `null`, a finding's key is removed), and a question's `checked` stays as it was.
A value is a judgment, never a rank: it moves no card up the ranked list by itself, and a rank is still the agent's order, `whatsnext` reading the value and the size when it sets it.
`flow find --value V` lists the ideas, questions, tasks and findings of that value, and `flow find --value none` every one not judged, the closed among them, `--state open` with it giving the live cards, which are the cards to judge and list no finding, a finding being `standing`; `--type finding` narrows either to the findings.
The check fails a value outside `[card] values`, on a finding as on a card, and nothing warns on a record not judged.

### A finding's value

The agent judges a finding's value at its mint, `flow finding … --value V`, from what the finding gives toward the open goals, and toward the directions after them; it is set later with `flow set F value V --note "why"` (`none` clears it, removing the key), or in many with `flow set --from FILE`.

- High: the finding settles or narrows a part of a goal, as the answer to a question that serves one or as a headline result of a document, or much of the later work rests on it.
- Medium: a step; the answer to a question serving a direction alone; a numbered statement of a document; a result several records rest on.
- Low: support, a row, a helper, a measurement, a working value.

The signals are the judgment's inputs and never its verdict.
`flow find --type finding --signals` prints under each finding the question it answers and what that question serves (`answers`, `serves`), the parts of the documents `[documents] globs` names whose label names it (`parts`), and how many records name it in `references` (`referrers`), the same four under `--json`; with `--value none` it is the one read from which a tree of findings is judged, and the judgments are written with `flow set --from FILE`.
The value is judged and not calculated from the signals, because a rule over them is wrong where the signals are silent: a finding that much later work rests on lands in the middle when no document heading names it and it answers no question.
The agent reads the signals, then the finding, and writes the level it shows.

A finding's value is the order of the findings and nothing stored: `flow find --type finding --by-value` lists them by the value's level, highest first, then by how many records name the finding in `references`, then newest first, the findings not judged last in the same order among themselves, and the index's list of findings and the dashboard's are in that order; no rank is written on a finding.
