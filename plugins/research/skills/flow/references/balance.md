# Balance: splitting a card

This file holds the criterion for a split, the plan and what a split leaves, and a session opens it before it splits a card or reads `flow balance`.

## When a card is split

A card is one thing that can be closed, changed or cited on its own.
It is split where it holds two such things or more: a question that bundles questions each answerable alone, a task whose pieces different sessions could finish, a finding whose clauses are cited apart, an idea that holds several thoughts, a goal or a direction the person divides.
Size is a prompt to read the card and never the reason: a long card that is one thing stays one card, and its length is its notes', which `flow show` cuts.
A card is not split to file its history: a dated note stays where it was written.
A goal and a direction are split on the person's word alone, as they are minted.

## The plan

`flow split ID --plan FILE` writes the plan as rows: the parts to write, the card's evidence items, the links it holds and every link that names it.
The agent writes each part as a card that reads alone, its title and summary by "Writing a title and a summary" (`mints.md`), its body saying what the part asks, claims or does and never restating the whole.
A card that already holds a part is named in the part's row by its id and is not minted again.
Every evidence item goes to one part or more.
Every link that names the card is decided: it moves to the part or parts it is about, or it is about the whole and stays, `"whole"`; a row left empty refuses the plan.
A closed record's link is decided as an open one's is, by what the record was about.
The person sees the plan before it is applied where the card is in their deck or is a goal or a direction, and where the split moves more than a screen of links.
`flow split ID --from FILE` applies it or refuses it whole.

## What a split leaves

The card stays, since it is the whole that the parts make.
A finding stands as the composite of its parts, with its evidence as it was.
A question and a task are blocked on their parts and leave the hand; a part drawn into the slot is no deviation, one card standing for the other.
When the parts are closed the card is closed by its own act: a question is answered by the finding that settles it, a composite of the parts' answers where they are several (`flow finding … --compose … --answers Q`), and a task is made with a resolution that names what the parts did.
An idea is consumed (`flow consume`) once nothing of it is left outside its parts.
The log entry names the split card and its parts, and `flow touched` lists the records whose links moved.

## The signals

`flow balance` reads the records and prints what may be out of balance, five lines a heading unless `--top N` asks for more; nothing it prints is refused or failed, and each line is a card, a file or a count to look at.
A card whose statement is over the budget is read whole (`flow show ID --all`): where it holds two things it is split, and where it is one thing its statement is restated shorter, what it argued at length staying in the history.
A card with a long history has a statement that may no longer say where it stands: it is read with its newest notes and restated (`flow restate`), and a note that holds a result no finding states becomes a finding.
`flow note` says so too, when a note written since the statement is past what `flow show` prints, and a card leaves this heading once it is restated.
A card returned most is one that no session finishes: its remaining step is named, and what is too big for one session becomes parts.
A card named most is the entry to a region: where its referrers are about different things, it is split and each link goes to its part.
A goal or a direction that many questions serve is the person's to divide; one that no question serves is said to the person and never dropped unasked.
A loose question is given what it serves (`flow serves`) where it serves something, and is left where it stands alone, since a record needs nothing above it.
A tag one record holds lists nothing: it is replaced by the tag the others use or taken off.
The files read whole are each session's first cost: an instructions file that has grown is the person's to cut, by what the project's setup wrote into it and what gathered since.
`Findings`, `Rested on most` and `Cards` say how the records are filled and are no verdict on any record: a finding nothing names may be sound, and a file many findings rest on may be a report of many results.
They are where the `checkup` skill starts to read; a session judges nothing by them, and the checkup is the person's to call and the migration's to propose.

## Re-balancing a project

It is done on the person's word, or proposed by `whatsnext` where the signals of the first four headings name a card of the hand or of the top of the ranked list.

1. `flow balance`, and `flow balance --json` where the loose records are wanted by id.
2. Each card named under the first four headings is read and judged by "When a card is split"; a card left as it is costs one clause in the log entry, so the next reading does not judge it again.
3. A restate for a card that is one thing, and a plan for a card that is two, `flow split ID --plan FILE`, filled and read through.
4. The person sees the plans where "The plan" says so.
5. `flow split ID --from FILE` for each, then `flow check`.
6. `flow balance` again, and the log entry: what was split, into what, what was restated, and what was left with its reason.

No command re-balances a project in one step.
