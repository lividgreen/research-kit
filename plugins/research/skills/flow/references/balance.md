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
