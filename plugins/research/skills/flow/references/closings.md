# Closings, questions, goals and directions

This file holds the closings, the notice a closing prints, questions in practice, and goals and directions, and a session opens it before a card is closed or a question answered, and where a goal or a direction is touched.

## The closings

| Transition | Consumes and produces | Command |
| --- | --- | --- |
| draw | a ready idea, question or task → in the owner's hand, from the common deck or the owner's own, under the owner's hand limit; it writes `owner`, `drawn` and, the first time, `started`; several IDs are drawn all or none, each checked first as a single draw is and the hand's limit counted across the call, a refusal naming its ID and nothing written; refused while the card is parked or its block holds, and for a card in another owner's deck, which `flow pass` moves first; `--refill` with no ID draws by rank from the top every ready card of the common deck or the owner's own until the hand's limit, and says each card it drew and each ranked card it passed over with why; `--refill --dry-run` says the same and writes nothing | `flow draw task-0001 --owner agent`; `flow draw task-0001 task-0002 --owner agent`; `flow draw --refill --owner agent`; `flow draw --refill --owner agent --dry-run` |
| return | a held card → out of the hand, into its owner's deck: `drawn` cleared, `owner` kept; the note is required | `flow return task-0001 --note "…"` |
| pass | a card, held or not → another owner's deck or the common one, out of the hand where it was held; the note, required, is written into the body under the date as `passed from A to B: …`; refused where the card is in that deck already and in no hand, and where it is in that owner's hand, which is a return | `flow pass question-0004 --to owner --note "…"`, `--to common` |
| make | open task, held or not → done and archived, its resolution appended under the date and its closing day stored, `closed: {date: DAY}`, with no reason; the task's `after` printed; it mints nothing | `flow make task-0001 --resolution FILE` (required, refused empty; `-` reads the standard input) |
| abort | started task, held or not → aborted and archived, with its dated reason | `flow abort task-0001 --reason "…"`; `--resolution FILE` |
| answer | open question → answered by a standing finding | `flow answer question-0001 --by finding-0002` |
| impossible | open question → impossible, by the standing finding that shows it | `flow impossible question-0001 --by finding-0002` |
| wrong | open question → wrong, with a dated reason | `flow wrong question-0001 --reason "…"` |
| reopen | any closed question (answered, impossible, wrong, removed) → open, in the common deck, its `answered_by` and its closing cleared, `checked` at today, a dated note keeping what it was; a consumed idea → open, in the common deck, its `consumed_by` kept | `flow reopen question-0001 --reason "…"`, `flow reopen idea-0001 --reason "…"` |
| remove | open idea, a question open or closed, open task never started or standing finding → removed with a dated reason that opens with which it is; a started task is aborted instead | `flow remove idea-0001 --reason "…"` |
| consume | open idea → consumed, fully processed: its `consumed_by` lists the cards it produced and is kept, its deck, hand and rank cleared; refused where `consumed_by` is empty | `flow consume idea-0001` |
| reach, giveup | open goal → reached or given up, with a dated reason | `flow reach goal-0001 --reason "…"` (what shows it reached), `flow giveup goal-0001 --reason "…"` |
| drop | open direction → closed, with a dated reason | `flow drop direction-0001 --reason "…"` |
| evidence | a standing finding → the same finding with more evidence, its trust raised | `flow evidence finding-0001 formal:Lib/Foo.lean#decl`; `--replace OLD NEW` swaps an item and `--retire OLD --reason R` removes one, each with a dated note in the body; in one run over many findings, `--from FILE` adds items, `--replace-from FILE` swaps them, `--retire-from FILE` retires them, and `--move OLD NEW` or `--move-from FILE` moves a path in every standing finding |

Every closing clears the card's `owner` and `drawn` and keeps its `started`, and `flow reopen` brings the card back into the common deck.
A task closes one of three ways: made (state `done`), held or not, aborted when started and failed, held or not, or removed with a reason while never started.
A closed task moves to the archive at its closing transition, so the record directories show the live front of work.
A hook runner sets aside the unstaged changes to tracked files and leaves untracked files in place, a tree that never existed, so the project's hook is `flow check --staged`: the same check on a temporary checkout of the git index, which is what the commit holds, with the paths shown as the project's own and the temporary directory removed at the end.
A transition's move that is not staged, or a card minted and ranked first and not yet added, is no part of that commit and fails nothing; a path git ignores (a kept copy, a build's output an evidence line names) is read from the working tree, since the index holds none, and a tracked path from the index only.
A path marked with `git add -N` is in the index and in no commit, so `--staged` leaves it out and names it on the standard error; it is checked once it is added.
`--staged` is refused outside a git repository, and a plain `flow check` reads the working tree.
A commit made after a transition stages the records directory whole (`git add -A` on it), and a batch of transitions is committed at once.
A session that shares a working tree with another and commits only its own paths commits from a work tree of its own, since a commit there takes the records alone and none of the files the other session has staged.
A done task with no resolution is never legitimate: the resolution says what was done, and the archived task keeps what was asked and its notes.
A residue sharp enough to name becomes a task, a question or an idea of its own, minted after the make with `--ref T`, rather than prose in the resolution or a line appended to a question's body.
A design round on no question is a task tagged `design`: drawn before the round, closed by make or abort with the round record as its resolution and its discarded options one line each inside that record; a round on a question is the held question, its record a dated note (the session (`SKILL.md`), above).

A question is minted in the expectation of a finding, a part of the research and not of the conversation.
Where no form among `[evidence] forms` could take that finding's evidence, it is no question in this project.
A question closes one of four ways:

- answered, by the one finding that settles it: `flow finding … --answers Q` mints it and closes the question in one, `flow answer Q --by F` names a finding that exists; one finding may settle several questions;
- wrong, when it is shown to be stated incorrectly, with a reason and no finding; a re-stated question references the wrong one;
- impossible, when it is shown that it cannot be answered, a paradox for one, by a finding with its evidence like any other; with no such evidence the question is not impossible but removed;
- removed, dropped with a reason, its card kept but in none of the index's lists and out of `flow find` unless asked, the findings minted under it before staying.

No closing of a question is refused for a task that names it, and no task's closing closes a question; `answer`, `impossible` and `--answers` refuse a removed finding and a question that is not open, which is reopened first.
`flow reopen` is refused on a question or an idea tagged `do-not-reopen`, the person's mark that a matter stays settled: on that refusal the agent asks the person what to do and never lifts the tag (`flow tag Q -do-not-reopen`) unasked.
`flow remove` takes a question that carries the tag, nothing being reopened; a removed question is in none of the index's lists, so the agent removes one on the person's word alone, and the place the decision is written says that the matter is not asked again.
Its note reads `reopened: REASON; it was STATE`, with `by F` where a finding settled it and `(DATE: its closing reason)` where it carried one; an idea takes it only consumed, a removed idea staying final and restored from git where it was removed by mistake; no other kind is reopened, redone work being a new task that references the old one.

An idea removed keeps its `consumed_by`: an idea dropped partly worked keeps what it produced.
A removal says that a card should not stand, and it is one act for every kind that takes it, `flow remove ID --reason R`.
A card wrongly created is the first case and the one expected most: it is no card of its kind (a decision minted as a finding or as a question, what a task built minted as a finding), it repeats another, or it was minted by mistake.
The other reasons take the same act and have none of their own: an idea or a question dropped, a task never started that will not be done, a finding shown not to hold.
The reason opens with which it is, `Wrongly created: …`, `Dropped: …`, `Shown not to hold: …`, since the graveyard keeps it and nothing else tells them apart.
A finding that names its conditions does not go stale: one that a later change of the project made untrue was written without them, and is restated with them (`flow set F title "…"`, `flow set F summary "…"`) or removed as wrongly created.
A finding that a later result shows never held under its own conditions, a proof with a gap, a measurement with an error, is the other case: it is removed with `Shown not to hold:`, the reason naming what shows it, and is never restated to fit.
Two standing findings that contradict each other are settled when it is seen: the one overtaken or shown not to hold is removed, or, where both are facts accepted as stated, each says who said it and when, so that both stand.
Many removals known together are a project-level operation: a plan the person sees, then one `flow batch`.
A removed finding keeps its card, out of the index's lists and counts, and the notice names everything that refers to it.
What rested on it is the session's to review by hand, case by case, and where a finding was shown not to hold, the one that replaces it references the removed one.
A question it answered stays `answered`, and `flow remove` prints that question with the ways out and refuses nothing: the question is reopened (`flow reopen Q --reason "REASON"`), answered again by a finding that stands, or, where it never was a question, removed (`flow remove Q --reason "REASON"`).
A question is removed open or closed: one that was answered, impossible or wrong keeps what it was in a dated note, `removed: REASON; it was answered by F`, and its answer is cleared.
The tag `refuted` keeps its meaning, a finding whose claim is a negation.

## The notice

A transition that changes a record's state, or parks, unparks, blocks or unblocks it, prints under that record's `changed` line the records that refer to it by any link, each on a line of its own with its state: `task-0002 (open) — Write up the table`, under `refers to it, may need a follow-up:`, the parts of the project's documents that name the record (the labels (`evidence.md`), below) after them, each as `papers/alpha.md:42 (a document's part)`; under `--json` the list `notices`, `{"id": …, "refers": [{"id": …, "state": …}]}` for each, with a key `parts`, `[{"path": …, "line": …}]`, where the parts of a document that name the record are to be listed too.
A removed record is left out, and so is a record the same command minted or changed; a closed one is listed.
The link `consumed_by` is read only where the record ended badly or came back, so an idea is named for a card it produced only then: a question closed wrong, removed or reopened, a task aborted or removed, a finding removed; it is not named where a question is answered or impossible or a task done, nor on a park, an unpark, a block, an unblock, a draw or a return, and `flow consume IDEA` prints no notice.
The other links are read on every change, so `flow remove IDEA` and `flow reopen IDEA` name the cards that name the idea.
It is printed by the command that makes the change and nowhere else: `flow state --check`, `flow touched` and `flow check` repeat none of it, and `flow show ID` lists what refers to a record for whoever looks again.
It refuses nothing, fails nothing and asks for no reference to be removed: what follows is the session's to decide, record by record, the task done anyway, removed with a reason, or something else.

A finding's mint prints one more kind of line, a note, where a record the finding names with `--ref` (a task or a finding) itself references an open question, a parked one included, that the new finding neither references nor answers: `note: T references question-NNNN (title), which this finding does not: flow ref FINDING +question-NNNN if it bears on it`, one line a question after the mint's own lines, one hop and no walk; under `--json` the list `notes`, `{"ref", "question", "title"}` for each.
It refuses nothing and changes no record.

## Questions in practice

On the usual path a task is made first and its finding minted after it: `flow make T --resolution FILE`, then `flow finding … --evidence … --ref T --answers Q`.
A question is named, by `flow check`'s warning and by the index's section `Tasks all closed, not read since` alike, where it is open, not parked, not held, has tasks (those that reference it and those it references), every one of them closed, and its `checked` is absent or earlier than the latest day a task closed; a read on the day the last task closed counts as a read, and a task's closing day is the date of its `closed`, which every closed task carries.
The warning reads `` ID: its tasks are all closed and it was not read since: answer it, mint a task (`flow task TITLE --summary S --body FILE --ref ID`), park it, or `flow checked ID` ``: the question is answered, a next task is minted, it is parked, or it is read and `flow checked ID` says so.
A question worked as it stands, as `whatsnext` step 7 has it, is held and so not named.
A question asks one thing, and its body says what answers it.
A question whose answer is not the person's to rule, but whose search the person may postpone, using a working value meanwhile, is real and stays open; it is set down in three steps:
the person's decision, the working value and that the search waits, is written where the project keeps its decisions, a file of the repository and never the agent's memory alone, which does not travel, and no finding is minted for it;
the question is parked, its reason saying that the search waits on the person's decision and naming the place that decision is written, and its revival what reopens the search; the working value is read at that place and never copied into the card, since it may change there;
when the answer lands, its finding answers the question (`--answers`), and the agent tells the person that the working value is superseded and proposes the edit at the place it is written, made on their word.
Such a question is never closed `wrong`, since it is not stated incorrectly, and it is never answered by the working value, which is a decision and no finding.
A question that a decision of the person's settled was none of the research: it is removed as wrongly created, open or answered (`flow remove Q --reason "Wrongly created: …"`), the decision written where the project keeps its decisions and the finding that held it removed the same way.
A question in a hand is worked where it stands: a design round on it is a dated note (`flow note Q --body FILE`), and the tasks the work needs are minted where a piece is too big.
An open end a round finds beyond that is a question of its own, referencing the finding that exposed it (`flow question "…" --summary "…" --body FILE --ref finding-0001`) or minted from an idea captured first (`--ref IDEA`), and is never appended to the first question's body as what stays open: a question that gathers its residues has no answer anyone can reach, and the next list can no longer rank it by how near it is to done.
A question whose parts each carry weight alone is split: at its mint, into one question per part; at answering, the part answered closes the question, and each part still open is minted on its own with a pointer to where it is stated.
That split is for a question that bundled separate questions, each answerable alone.
A question whose cases together are its answer, every case of a census, every member of a finite list, is neither split nor closed on the cases decided: it stays open, a question is minted for each case still undecided, and the first is blocked on them (`flow block Q --on Q2 --reason "…"`), the findings on the decided cases referenced from it (`flow ref Q +F`) and answering nothing until the last case is in.
Its body is never narrowed to the decided cases so that a finding can answer it, as the `method` skill's "Changing the target honestly" (its `references/targets.md`) has it.
Both are one command where the parts are written at once: `flow split Q --plan FILE` and `flow split Q --from FILE`, by "Balance: splitting a card" (`balance.md`).
A wrong or impossible question is listed by the index under "Settled, do not re-open" with its word; so is any question but a removed one tagged `do-not-reopen` (`--tag` at its mint, or `flow tag`), the person's mark for a matter that must not be asked again; a removed record is in none of the index's lists and none of its counts, listed only by `flow find --state removed` or `--id`.
Minting a question's first tasks is the commitment point: anything ready may be drawn without further approval, so mint them with that weight.
The last cheap "no" is there; most ideas should be removed, and a removal keeps its reason.
Before a question is answered, the session re-reads what the question's body says counts as an answer, version control showing any change of it since the mint, and names each shortfall of the finding against it in the finding's summary or in the log entry.
What a question takes as its answer is fixed at its mint; the probes and criteria a round fixes bind that round alone, and the `method` skill's honest-change invariants (the `method` skill's `references/targets.md`) say how a target may change.
A question's body points at where the question is STATED (a document's section, a module) and never restates it.
No question is parked, ranked down or excluded for lacking a route; parking carries a dated reason and a revival, what would bring the card back, and a park without one is refused.
A result is registered in a document as a specific numbered statement with its rows and boundary, never as a thesis rewrite, and the finding that records it is written from the landed artifact, never from the design record that commissioned it.
A landing mints a finding for each result of the artifact that is one by the kinds' test (`SKILL.md`), not the headline alone and whether or not a record names it yet, and says in the task's resolution which results it left without one and what the task built, changed or chose, which is no finding; `flow artifacts --uncited PATH` lists what no finding cites.

## Goals and directions

A goal is a destination the project commits to, formed by the owner alone, possibly after the work has started; there may be several, one may appear while the research runs, and a goal may be absent, yet to be formed.
A direction is the way the research moves, not a boundary or a gate: the owner's dated statement of what interests them; the next moves lean toward the directions without being bound by them, a goal being the stronger pull where one is set, and the list stays open to new directions.
A goal implies its own direction, towards itself, so no direction record stands behind one; a direction needs no goal, and may produce goals along the way (`flow goal "…" --ref D`), staying open.
Both are records minted and closed on the owner's word alone, which is the skill's rule and not the script's: `flow goal TITLE --body FILE`, `flow reach G --reason "…"`, `flow giveup G --reason "…"`; `flow direction NAME --body FILE`, `flow drop D --reason "…"`; a session puts one an idea holds, while it works that idea from a hand, to the person with the agent's question tool, as "The mints" (`mints.md`) says, and mints none unasked.
A question names the goals and directions it serves in `serves`, a list (`flow question … --serves ID`, `flow serves Q +G -D`), the entry added an open one, on any open question, ranked or not.
A task serves a goal only through the question it references: a task minted from no question stands alone, its link to a goal prose in its body or a reference, never read as a route.
A goal's title is the owner's words: `flow set G title "…" --note "…"` leaves what it read in the body, dated, with the owner's words for the change.
Reaching, giving up or dropping clears nothing on the questions: each keeps what it served, and the notice names them for the session to decide on by hand, re-ranked, served elsewhere, or left.
`flow directions` renders the open directions as the owner's list; the index lists the open goals under `Goals` and the open directions under `Directions`, each with the open questions serving it, and `whatsnext` reads its case off them: no goal and no direction, directions and no goal, a goal.
