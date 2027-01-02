# The flow

The flow is the tool that keeps a project's research work as records: ideas, questions, tasks, findings whose evidence a machine resolves, the goals the owner forms and the directions they set, one Markdown file each, moved through their states by the `flow` command.
The records, not the chat, are the memory between sessions: a session starts from the inbox, a ranked list of what to do next and the log's top entry, reads records by id, and changes a state only through a transition.
The tool is `scripts/flow.py` of the [`flow`](../../plugins/research/skills/flow/SKILL.md) skill (`/research:flow` in Claude Code), one Python 3.11 file with no dependencies: the CLI, the validator and the index generator, the selftest in a file beside it; the skill says how to work with it, and this page is the tool itself — its commands, the files it keeps, its bindings, its check and its words.
[Flow cards](flow-cards.md) is the specification of the records, and [Getting started](getting-started.md) shows the first commands with the files they write.
A session's start and its end are two skills over these commands: [What is next](whatsnext.md) (`/research:whatsnext`) and [The freeze](freeze.md) (`/research:freeze`).

## What it does

You note an idea, mint a question from it whose body says what would answer it, mint the tasks the question needs, and close each task with its resolution.
A finding is minted after the work that produced it, names its evidence, such as a proved declaration or a script that asserts the result, and may answer the question; the check confirms that the evidence exists.
The forms and the project's settings exist to carry the level of confidence in the findings and in the project, so evidence is what supports a finding: an item that only points, to a record, a document or a work of the project's own, is no evidence (a record goes to `references`, anything else to the body), and a finding citing the project's own text beside its machine-checked evidence is a circular reference that adds no support.
Records link to each other: every kind by `references`, the general link with no rule, and a question by `answered_by`, `blocked_by` and `serves`, an idea by `consumed_by`, each with its own.
A generated index keeps a ranked list of open work and what each ranked record waits on, and `flow state` prints what a new session reads first, so the agent goes on from its hand and the list instead of asking where things stand.
`flow check` fails when a hand-edited state leaves a record inconsistent, when a record links an id that does not exist, when a finding's evidence does not resolve, or when the index is out of date; it checks that the records hold together, not who wrote them, and runs offline as a pre-commit hook.

## What the records are for

The records hold research and the work around it: what the project set out to find, the work toward it, and what it found.
Taken out of the project, the standing findings together are what the research knows on that day, and each reads alone, under the conditions or parameters it names.
A finding is portable, it can live without the project, and consistent, it contradicts no standing finding.
It is a fact and never a ruling, a demand on the project: "The page is written in British spelling" is a fact, "The page must be written in British spelling" is a ruling, and a ruling is no record.
What the project did, built, changed, decided or ruled is a line of its log.
A proper measurement's result is a finding, whatever it was measured on.
What was made for the finding alone, a probe, is part of it, and is described in the finding's text.
What is general to the project describes itself, how it is arranged and what it consists of, and that description is no finding; where a finding measures what the project made, the project's state is one of its parameters, named in its words and held by a `reference` item of its evidence.
What went wrong on the way to a measurement, a run that gave no usable figure, is a line of the log.
A record's id stands in no title, a finding's or a card's.
A finding's summary is written from its body, and may name a record by its id as the body may; every record that a summary or a body names is among the record's references too.
A version that says what was measured, a dataset's or the project's own commit, may stand in a finding's words, and is a `reference` item of its evidence too; a commit that only says when the project did something is taken out.
What someone said is another matter: their words, recorded as said, may be a finding on `stated`, whatever they ask for, since recorded words oblige nobody.
A decision of yours is no kind of record, on purpose, since a decision may change often and a finding is stable: a standing rule goes into the project's instructions file, a decision with its reasons into a document of the project's own, one that holds for a while and that no other machine needs into the agent's memory, or another place the instructions name.
A one-off approval, your yes to a plan, is a line of the log entry of the work it approved.
A goal and a direction alone hold your word, on where the research goes, and a card carries what was decided about that card as its history, never as its claim.

## The session

A session is dedicated to its hand: it works the held cards that are its own work one by one until each is closed or walled, then freezes, reports what was done and stops; with four such cards in the hand it processes four cards.
A card handed to another session stays held and is not worked here.
A subagent is part of the agent that started it and no other session: a card it works is worked by this session, held in the same hand and counted against the same limit, since one hand a session is what keeps the session's context in bounds.
A question whose remaining step is a task handed to another session is blocked on that task, which returns the question to its deck with its rank kept and takes its slot in the hand; the task's closing ends the block, and a refill draws the question back by its rank.
Every card minted on the way goes to a deck and not to the hand, a task a question spawns in the common deck unless it is minted `--for` an owner, and ranked by no mint.
A question may be answered with no task at all.
A task it spawns may be a side story, off the list (`flow rank T --clear`); it blocks the question (`flow block Q --on T`) only where the question cannot move without it.
A design round on a question is the held question itself: its record is a dated note on the question (`flow note Q --body FILE`), its discarded options one line each inside it, and no design task is minted for the round; the round mints tasks where a piece of the work is too big.
A round on no question, on tooling or a process, is a task tagged `design`, its record the resolution.
A decision of the person's with many tasks behind it is its design task and the tasks that reference it, the decision written where the project keeps its decisions and in the log, and a goal only where the person commits to the outcome as one; no question is minted to group them.
Where the agent needs the person's answer it asks, with its question tool where it has one, in the turn it meets the decision.
Before it asks, or puts a decision to the person's deck, it applies the `method` skill's test, whether a test settles the choice: one that does is the agent's to run, decide and record, and what is correct is never put to the person as a choice.
If the person answers, the work goes on, the answer written into the card's body (`flow note`) and the log entry.
A decision still open at the turn's end becomes a task in the person's deck whose title names the decision, `flow task "…" --summary "…" --body FILE --for OWNER`, and the card that waits is blocked on it (`flow block ID --on TASK --reason "…"`); the log's State paragraph names that task and never carries the decision as prose alone, and the task is drawn into the person's hand at their word, and made with the answer as its resolution.
The answer is sorted by what it is, in the same turn: a standing rule of the project goes into the project's instructions file, where its rules live; a change of aim is written on the goal or the direction it changes (`flow set`, `flow note`), or a new one is minted on the person's word; something that was found out is a finding; a choice that holds for this one case stays in the task's resolution, where `flow about` finds it.
No card is minted to hold a decision, whoever made it, and no finding states one; the word "ruling" is not used for a record.
A card whose remaining steps are the person's own work is passed to their deck (`flow pass ID --to owner --note "…"`) and leaves the agent's hand at that moment.
Parking stays for a card set down by decision, and for nothing waited on: a date and an outside event's words are items of a block.
A decision the work needs is asked of the person, and the card is blocked on the task in their deck that holds it; a card parked with the revival `on the owner's word` and the tag `revival-owner` asks nothing and sleeps until the person brings it up.
Every park names its reason and its revival, what would bring the card back; `flow park` without `--revival`, or with an empty one, is refused.
Where the revival is the person's word, the park reads `flow park ID --reason "…" --revival "on the owner's word" --tag revival-owner`, `--tag` being repeatable and adding to the card's tags in the same write, and `flow find --tag revival-owner` lists the cards that wait on the person's word.
The tag belongs to the parking: `flow unpark` removes it and says so in one line, and a restate removes it too unless `--tag revival-owner` is given again; the script itself writes and checks neither the tag nor the phrase.
`flow park` on a card parked already restates it: the reason and the revival are replaced, the parking date is kept, one dated note says what they read (`park restated; the reason read: OLD; the revival read: OLD`, with the tags it added or dropped), and a restate that changes neither reason, revival nor tags is refused as nothing to change.
A card parked before a revival was required stands as it is, and its restate names both.
A transition's `changed` line gives a parked card's standing with its date, `parked since DATE`, or `parked since DATE, blocked` where the card is blocked too; the lists and `--json` keep the bare word.
A question whose answer is not the person's to rule, but whose search they may postpone, using a working value meanwhile, stays open: the decision, the working value and that the search waits, is written where the project keeps its decisions, a file of the repository, and no finding is minted for it; the question is parked, its reason naming that place and never the value, and its revival what reopens the search; when the answer lands, its finding answers the question, and the agent proposes the edit at the place the decision is written.
Such a question is never closed `wrong`, and never answered by the working value.
A question that a decision of the person's settled was none of the research: it is removed as wrongly created, open or answered, the decision written where the project keeps its decisions and a finding that held it removed the same way.
Before a question is answered, the session re-reads what the question's body says counts as an answer, version control showing any change of it since the mint, and names each shortfall of the finding against it in the finding's summary or the log entry.
Deviations are the person's to rule and the agent's to propose: drawing a card in the middle of a session, taking another after one that took little effort, or drawing a task straight from the deck for a prover that runs in parallel while the session works on something else.
A task drawn into the slot of the question that is blocked on it is no deviation, one card standing for the other.
A card drawn by a deviation counts against the hand's limit, one number and no second class of held card; a deviation that finds the hand full is the person's to settle with the ruling, a card returned or the limit raised.
The person's instructions, for a project or for one session, may set another way, such as drawing the next ranked card as one lands; the session then follows them and asks no leave card by card.
When a session commits is the agent's choice; a transition or a ranking commits nothing by itself, and the freeze alone requires the work committed and pushed, so that a session on another computer can go on from it.
In what the agent writes to the person, a record's first mention in a message carries its title, as `task-0012 (the title)`; later mentions in the same message are the id alone, however long the message; a few records are named each and never as a range of ids.

### What the person says

This is guidance and no rule of the flow: the agent judges which card a thought of the person's is, and the script reads none of it.
The person's own word for a thing names the card's kind: an idea is minted with `flow idea`, a question with `flow question`, a task with `flow task`, and a goal or a direction is opened on their word alone.
A thought not yet formed is an idea, the early stage of anything: it may become any other card, several of them, or a decision of the project's outside the research, and it may stay an idea.
An idea is held to no one thing; a card is better small, so an idea that holds several things is split where that makes sense.
A fresh project starts from the idea of the project, which, as it is worked, may grow into a goal, a direction and other cards, as "The mints" of the skill (`references/mints.md`) says: where the person names no other kind, the agent starts from an idea, and the next `whatsnext` ranks and draws it and the session works it from the hand.
Elsewhere, where they name no kind and the agent is not sure, it proposes the kind in one question and mints on the answer.
The agent writes the body from the dialog, keeping the person's words and adding context where it is needed, and the title, which says what the card is, and the summary, which explains it, as at any mint (below); the source says the record came from the person, and the day.
The card is minted into a deck, and drawn only where the person's message asks for work on it now.
An idea is then worked, what it produces naming it with `--ref`, and `flow consume` closes it once it is folded.
An idea that became a decision of the project's and produced no card is removed, `flow remove IDEA --reason "Dropped: it became a decision, written at PLACE"`, the decision written where the project keeps its decisions and in the log.
An idea you ask to postpone stays an idea and gains no wait: the postponement is written where the project keeps its decisions, the agent's memory where its instructions name nothing else, with what it waits for, and as a dated note on the idea; its rank is cleared, one held in a hand is returned, and no ranking places it again until what it waits for has come.
Reading an idea for a destination you would commit to and for where your interest points is part of working it: it is done while the idea is held, before it is consumed, and never while the idea stands in a deck, the project's first ideas being the likeliest to hold them; what it finds it puts to you with its question tool where it has one, in the turn, the goal's title drafted from your words, and mints on your answer (`flow goal "…" --ref IDEA`, `flow direction "…" --ref IDEA`), giving the questions it minted from the same idea `--serves`.
One left unanswered is a decision open at the turn's end: a task in your deck whose title names it, minted `--ref IDEA`.
No card is blocked on it, an idea being never blocked; the decision is folded into that task, which is among what the idea produced, so the idea is consumed like any other once the rest of it is folded.
On your answer the task is made with it, the goal or the direction is minted `--ref IDEA`, and the idea's questions are given it with `flow serves Q +G`.
A goal and a direction stay yours: none is minted unasked, and an idea that holds neither produces neither.
One in an idea not yet drawn waits for that idea's working; one the agent meets in a finding or in your own words is put to you in the turn in the same way.
A reference says nothing of order: cards may be minted ahead, and where they have an obvious order the later one is blocked on the earlier (`flow block LATER --on EARLIER --reason "…"`), while cards that can be worked in parallel carry no block.

## The commands

| Transitions | Command |
| --- | --- |
| an idea, a question, a task, a finding, a goal or a direction minted, the title its positional, each with `--summary S`, `--ref ID`, `--tag T`, `--source S` and `--body FILE` (required for an idea, a question and a task), and a card (an idea, a question, a task) with `--value V` and `--for OWNER` into that owner's deck, a finding with `--value V` too and, on a person's direction, `--exception NOTE` | `flow idea "…" --summary "…" --body FILE --value high --for agent`; `flow question "…" --summary "…" --body FILE --ref idea-0001 --serves goal-0001 --size medium --value medium`; `flow task "…" --summary "…" --body FILE --ref question-0001 --tag research --value low --due YYYY-MM-DD --after "…"`; `flow finding "…" --summary "…" --evidence formal:Lib/Foo.lean#decl --ref task-0001 --answers question-0001`; `flow finding "…" --summary "…" --compose finding-0001 finding-0002`; `flow finding "…" --summary "…" --evidence stated:notes/client.md#2026-12-01 --exception "…"`; `flow goal "…"`; `flow direction "Name" --body FILE` |
| a card into a hand, a hand filled by rank, a card back out into its deck, or into another deck | `flow draw task-0001 --owner agent`, `flow draw task-0001 task-0002 --owner agent`, `flow draw --refill --owner agent` (`--dry-run` prints it and writes nothing), `flow return task-0001 --note "…"`, `flow pass question-0004 --to owner --note "…"`, `--to common` |
| many of these transitions in one run, all or none, from rows of JSON Lines | `flow batch rows.jsonl`, `flow batch -` |
| close a task with its resolution | `flow make task-0001 --resolution FILE`, `flow abort task-0001 --reason "…"` |
| close a question, or open it again | `flow answer question-0001 --by finding-0002`, `flow impossible question-0001 --by finding-0002`, `flow wrong question-0001 --reason "…"`, `flow reopen question-0001 --reason "…"` |
| a card split into parts, every link that names it decided | `flow split question-0001 --plan plan.jsonl`, `flow split question-0001 --from plan.jsonl` |
| add evidence to a finding, or swap or retire an item | `flow evidence finding-0001 stated:notes/client.md#2026-12-01`, `flow evidence finding-0001 --replace OLD NEW`, `flow evidence finding-0001 --retire OLD --reason "…"` |
| evidence added to many findings in one run, from rows of JSON Lines | `flow evidence --from rows.jsonl`, `flow evidence --from -` |
| evidence items swapped in many findings in one run, from rows of JSON Lines | `flow evidence --replace-from rows.jsonl`, `flow evidence --replace-from -` |
| evidence items retired from many findings in one run, from rows of JSON Lines | `flow evidence --retire-from rows.jsonl`, `flow evidence --retire-from -` |
| the evidence forms with the findings carrying each, and the plan of a form dropped, a read; a form recorded as offered, a write of `flow.toml` | `flow forms`, `flow forms --drop stated`, `flow forms --drop stated --plan plan.jsonl`, `flow forms --offered stated` |
| a path moved in every finding's evidence, a removed one's too, in one run | `flow evidence --move formal:Old formal:New --move formal:Old.lean formal:New.lean`, `flow evidence --move-from rows.jsonl` |
| a second reader's check of a finding, kept on it | `flow crosscheck finding-0001 --by "a fresh reader" --body read.md`, `flow crosscheck --from rows.jsonl`, `flow find --crosscheck none`, `flow find --crosscheck owed` |
| a goal reached or given up, a direction dropped, on the owner's word | `flow reach goal-0001 --reason "…"`, `flow giveup goal-0001 --reason "…"`, `flow drop direction-0001 --reason "…"` |
| an idea fully processed, closed as consumed, or a consumed idea opened again | `flow consume idea-0001`, `flow reopen idea-0001 --reason "…"` |
| remove an open idea, a question open or closed, a task never started or a standing finding, most often one wrongly created | `flow remove ID --reason "…"` |
| set aside by decision, wait on something; a held card is returned to its owner's deck by the command | `flow park ID --reason "…" --revival "…" [--tag T]`, `flow unpark ID --note "…"`, `flow block ID --on question-0002 --on 2026-12-01 --on "the vendor's reply" --reason "…"` (or `--on question-0002 2026-12-01`, several items in one flag, one block on all of them), `flow block ID --add --on task-0003 --reason "…"` (items joined to a block that holds, its date kept), `flow block ID --replace --on task-0003 --reason "…"` (the block's items and reason replaced, a dated note saying what they read), `flow unblock ID --on "the vendor's reply" --note "…"` |
| the ranked next list, of open ideas, questions and tasks | `flow rank task-0001 1`, `--insert`, `flow rank --set ID…`, `flow rank task-0001 --clear` |
| refresh an open question's checked date | `flow checked question-0001` |
| a field changed after the mint | `flow set task-0001 size small`, `flow set idea-0001 value high --note "…"`, `flow set idea-0001 value none`, `flow set finding-0001 value medium --note "…"`, `flow set finding-0001 exception "…"`, `flow set finding-0001 exception none`, `flow set task-0001 due 2026-12-01`, `flow set goal-0001 title "…" --note "…"`, `flow set question-0001 summary "…"`, `flow set idea-0001 title "…" --to-summary` |
| many fields changed in one run, from rows of JSON Lines | `flow set --from rows.jsonl`, `flow set --from -` |
| the links changed after the mint | `flow ref task-0001 +question-0002 -idea-0004`, `flow serves question-0001 +goal-0001 -direction-0002` |
| a record's tags after its mint | `flow tag task-0001 +upkeep -research` |
| a body appended to, under the date, with no file name guessed | `flow note task-0001 --body FILE` |
| a card's statement replaced, what it read kept in a dated note | `flow restate task-0001 --body FILE`, `flow restate task-0001 --body FILE --note "why"` |
| a line in [the record of runs](#the-record-of-runs) for a subagent's run or the session's own | `flow run add 1a2b3c --role prover --for task-0001 --outcome landed`, `flow run add --rest --role other`, `flow run add 4d5e6f --role second-reader --verdict finding-0001:supported` |

A record has two fields for what it is: `title`, a line that says what the card is, and `summary`, a paragraph that explains it, or `null`.
A title is at most `[card] title_max` characters (100 where unset) and never empty, a summary at most `[card] summary_max` (500), one line of the file with no newline in it, both counted in characters; a mint or a set over a limit is refused, the refusal giving the length, the limit, where the rest goes, the summary for a title and the body for a summary, and, on a line of its own, the text cut at the limit (`at the limit it reads: «…»`).
`flow state` prints the project's limits in its first line, with the values, the evidence forms and each hand's limit, so a session reads them before its first mint, and ends that line with the flow script's version (`; flow script vX.Y.Z`), so the session has it at hand for its log entry.
A mint of an idea, a question, a task or a finding with no `--summary` is refused, a goal and a direction may have none; a mint of an idea, a question or a task with no `--body` is refused too, as "A card's body" (below) says.
An idea, a question and a task carry a third field, `value`: how much the card is worth to the project, one of `[card] values` (`low`, `medium` and `high` in rising order where unset) or `null` while nobody has judged it; a finding carries one too, optional (one minted without it, or written before the field, has no key and reads as not judged, and nothing rewrites it), and a goal and a direction carry none.
`--value V` at a mint is never required, `flow set ID value V` changes it and `none` clears it (on an idea, a question or a task the field is then `null`, and on a finding the key is removed, as `none` removes an exception, a row of `flow set --from` the same), `--note "why"` appended to the body under the date as `value set: why`, and a question's `checked` stays as it was, as it does after `flow set ID size`; a word outside the list is refused at a mint and at `set`, the refusal naming the list, and `flow check` fails one in a record (V3).
`flow find --value V` lists the ideas, questions, tasks and findings of that value, and `flow find --value none` every one not judged, the closed among them, `--state open` with it giving the live cards, which are the cards to judge and list no finding, a finding being `standing`; `--type finding` narrows either to the findings; nothing warns on a record not judged, and the index shows a card no value and a finding's beside its forms.

A finding's value is judged by the agent at its mint, from what the finding gives toward the open goals and the directions after them: high where it settles or narrows a part of a goal (the answer to a question that serves one, a headline result of a document, or what much of the later work rests on), medium for a step, the answer to a question serving a direction alone, a numbered statement of a document or a result several records rest on, low for support, a row, a helper or a measurement.
`flow find --type finding --signals` prints under each finding the inputs of that judgment and never its verdict: `answers`, the question it answers, and `serves`, what that question serves; `parts`, the parts of the documents `[documents] globs` names whose label names it; `referrers`, how many records name it in `references`; the same four keys under `--json`.
The value is judged and not calculated: a rule over the three signals puts a finding much work rests on in the middle when no document heading names it and it answers no question.
`flow find --type finding --by-value` lists the findings in the order calculated, the value's level highest first, then the records naming each in `references`, then newest first, the findings not judged last in the same order among themselves; no rank is stored on a finding, the index's `Recent findings` and the dashboard's list of findings are in that order, and a project that upgrades regenerates its index once with `flow index`.
The agent judges a card's value at its mint, and a question's and a task's size, and changes either when the person says so or the work shows otherwise; a value moves no rank by itself, and the `whatsnext` skill judges the cards it ranks that are not judged and reads value and size when it orders them.
`flow set ID title "…"` appends `title set; it read:` and what the title read, in a code span (`` `OLD` ``, the fence one backtick longer than the longest run of backticks in it, a space inside it where it opens or ends with a backtick), to the body under the date, with the words of `--note` after it, and `flow set ID summary "…"` keeps nothing of what it read (`--note N` appends `summary set: N`), `none` clearing it; `flow set ID title "NEW" --to-summary` makes what the title read the summary and writes no such note, and is refused where the record has a summary and where what the title read is longer than a summary may be.
`flow set --from FILE` writes many sets in one run, where a tree has many titles and summaries to write: FILE, or `-` for the standard input, holds one JSON object a row, `{"id", "field", "value"}`, with `"note"` and, on a title's row, `"to_summary": true` where there are any, and every field `flow set` takes is taken, `none` clearing what it clears there.
`--from` takes none of ID, FIELD, VALUE, `--note` and `--to-summary` beside it: each row carries its own.
Each row is validated and applied as a single `flow set` is, its limits, the title's note and `--to-summary`'s refusals included, and the rows of one record are applied in the file's order.
A row whose value already stands is skipped and writes no note, so the same file is run again after an interruption.
A row refused never stops the run and leaves the other rows written; a line that is not JSON, a row that lacks a key and a row that names no record or no field are rows refused like any other.
Each changed record is written whole, markdownlint runs once over the written records, and a record that fails is put back as it was and all its rows are refused with the lint's line; the index is rebuilt once, at the end.
The closing line gives the rows written, unchanged and refused and the records changed, and under it each refused row with its number (its line in the file), its id, its field and why, then each record left half written, a row of it written and another refused, which is settled with a single `flow set`.
`--json` carries `written`, `unchanged`, `refused` (each `{"row", "id", "field", "msg"}`) and `half`, and the exit is 1 where a row was refused.
`flow evidence --from FILE` adds evidence to many findings in one run: FILE, or `-` for the standard input, holds one JSON object a line, `{"id": "finding-0012", "evidence": ["form:target", …]}`.
It is all or none: every row is checked first as `flow evidence ID ITEM…` checks it (the finding exists and is standing, each item resolves, none is held already or given twice, the items an earlier row gave the same finding counted as held), and one bad row refuses the run, every bad row reported with its row number, its line in the file, and its reason.
Then every finding is written and the index rebuilt once.
`--json` carries `written` (the rows), `added` (the items), `refused` (each `{"row", "id", "msg"}`) and `changed` (the findings), and the exit is 1 where a row was refused.
`flow evidence --replace-from FILE` swaps many items in one run: FILE, or `-` for the standard input, holds one JSON object a line, `{"id": "finding-0012", "old": "form:target", "new": "form:target"}`, those three keys and no other: each row is checked as `flow evidence ID --replace OLD NEW` checks it (the finding is standing, OLD is among its items as the earlier rows left them, NEW resolves and is not held), and the run is all or none as `--from`'s is.
A file with no row writes nothing; `--json` carries `written` (the rows), `replaced` (the items), `refused` and `changed` as above.
`flow evidence --retire-from FILE` retires many items in one run: FILE, or `-` for the standard input, holds one JSON object a line, `{"id": "finding-0012", "old": "form:target", "reason": "why"}`, those three keys and no other, and a project makes its rows from `flow find --form F --json`.
Each row is checked as `flow evidence ID --retire OLD --reason R` checks it, over the items as the earlier rows left them, and a row that would leave a finding no evidence is a bad row as the single retire's refusal is; the run is all or none as `--from`'s is, every bad row reported with its row number, id and reason.
It writes as `--replace-from` does, one dated note a finding naming each retired item with its reason, one markdownlint run before and one after, the whole run undone where a write or the lint fails, the index rebuilt once; a finding left with items of accepted forms alone loses its `exception`, and one that carried a `crosscheck` loses it, each as the single retire does, printed and noted.
`--json` carries `written` (the rows), `retired` (the items), `refused`, `changed`, `exceptions_removed` and `crosschecks_cleared`.
`flow evidence --move OLD NEW` moves a path, for a reorganization that puts a prover's modules at new paths and leaves their declarations unchanged: in every finding, a removed one too, each item under the path OLD is swapped for the same item under NEW.
OLD and NEW are `form:path`, both of one form and neither with a `#`, a trailing `/` dropped; OLD equal to NEW, and one OLD given twice, are refused.
`--move` is repeatable, and `--move-from FILE` (`-` for the standard input) takes the pairs as rows instead, `{"old": "form:path", "new": "form:path"}`; a run takes one of the two.
An item moves where its form is OLD's and its target before any `#` is OLD's path or begins with it and `/`, whole path components as written, so `formal:Lib/A` moves `Lib/A/One.lean#x` and neither `Lib/AB.lean` nor `Lib/A.lean`; the rest of the item, the further components and `#…`, is kept.
Of two OLDs that match an item the longest wins, and the pairs apply at once and never chain, so `A → B` beside `B → C`, or a swap of two paths, is right.
A library root renamed takes two pairs, the directory and its root file, `formal:Old` and `formal:Old.lean`.
Every new item of a standing finding is resolved as an added one is, and a finding that would then hold an item twice is refused; a removed finding's evidence is history, and its new item is not resolved; the run is all or none, every failure reported with the finding's id and the old and new item, a bad pair of the file with its row number.
A run in which no pair matches any item is refused, and a pair that matches nothing beside others that match is listed and fails nothing.
The output is a summary and not a line a finding: the items and findings swapped, how many of them removed (`2 item(s) swapped in 2 finding(s), 1 of them removed`), the index where it was refreshed, each pair that matched nothing, and, where no resolver answered for new items, their count and the first reason.
`--json` carries `replaced` (the items), `unchecked` (the new items no resolver answered for, counted), `unmatched` (each `{"old", "new"}`), `refused` (`{"id", "old", "new", "msg"}` for a finding's item and `{"row", "old", "new", "msg"}` for a pair, `row` only from a file) and `changed`, and the exit is 1 where anything was refused.
`--from`, `--replace-from`, `--retire-from`, `--move` and `--move-from` each stand alone, with no FINDING, ITEM, `--replace`, `--retire`, `--reason` or one another beside them (a usage error, exit 2).
Each asks a form's resolver once for all the run's new items and the library's `keys` once, writes the findings together with one markdownlint run before and one after, undoes the whole run where a write or the lint fails, and rebuilds the index once.
Where the report of such a run cannot be read file by file, as under an output format of the project's own or a linter that fails, its files are linted one at a time, so the run refuses what single writes would.
A run that swaps items leaves one dated note in each finding it changed, naming each swap, as in ``evidence `a` replaced by `b`; `c` replaced by `d` ``.
No check reads a limit on a record already written, and a file's slug is cut from its title at the mint and never changes.
A composite finding is a finding that states as one result what the records hold as several, the clauses of one theorem or the cases of one statement: `flow finding "…" --summary "…" --compose ID ID…` takes two standing findings or more, refuses any other by name, and adds each to the new finding's `references`.
Its evidence is the parts' items in the order of the parts, each item once; `--evidence` becomes optional beside `--compose`, its items follow the parts', and one a part holds is neither repeated nor refused.
A finding with neither flag is refused as before, and so is `--compose` with one id.
Nothing is recalculated later: the composite owns its items from the mint on, and a part that changes state notifies its referrers by the usual notice.
Where the whole is more than the parts side by side, a formula or an argument over them, it is a finding of its own with evidence of its own and plain `--ref` references.
A finding's exception lets its evidence rest outside the accepted forms: the rule is one clause added to `[evidence] forms`, every evidence item's form being one of them unless the finding carries `exception`.
`forms` names every form the project rests results on as a matter of course, and an exception is for the rare finding outside them; there is no second list, no "at least one of" and no companion form.
`flow finding … --exception "NOTE"` mints a finding whose items may be of any form the flow knows, the five the kit ships and any form bound under `[evidence.resolvers]`, each resolved as that form is anywhere; an empty note, a note of more than one line and a form the flow does not know are refused.
The note is one paragraph: whose direction it is, the day, and why the finding has no evidence of an accepted form and what would give it some.
Without the flag an item of a form outside `forms` is refused as before, the refusal naming the accepted forms and `--exception`.
`flow set F exception "NOTE"` sets or rewords it on a standing finding, the old words kept in a dated note, and `flow set --from FILE` takes the field; `flow set F exception none` removes it and is refused while an item of the finding is of a form outside `forms`.
`flow evidence`, in its single and its bulk forms, takes an item outside `forms` only on a finding that carries an exception (a row of `--from`, `--replace-from` or `--retire-from` carries none of its own), and a composite whose parts' evidence holds such an item is refused without `--exception`.
A command that leaves an exception's finding with items of accepted forms alone (`flow evidence` adding, replacing, retiring or moving) removes the attribute, prints `removed the exception of ID`, then `it read:` and the note, and leaves a dated note in the body, ``exception removed, the items being of accepted forms alone; it read: `NOTE` ``; under `--json` the key `exceptions_removed` lists each `{"id", "exception"}`.
`flow find --exception` lists the findings that carry one, the note under each; `flow show` prints it on a line of its own, the index's `Recent findings` line ends with `— exception: NOTE`, and the dashboard's face of the finding says it in a line labelled `exception`.
The attribute is written on the person's direction alone, as a goal is minted on their word; that is the `flow` skill's rule, and the script asks for no approval.

A finding carries an optional `crosscheck`, who read it beyond the session that minted it and the day, written as `by` and `date`.
`flow crosscheck F --by "WHO" --body FILE` writes it on a standing finding and appends FILE under the date as a note saying what was opened and what was not checked; both are required, and a second read replaces the first, its note added.
`flow crosscheck --from FILE` (`-` for the standard input) takes the findings of one read, one JSON object a line, `{"id": "finding-0012", "by": "WHO", "body": "the note's text"}`, the `body` being the text of the note as the `note` of a row of `flow set --from` is the note's text and no file's path; every row is checked first, one bad row refuses the run with each bad row named by its number, and nothing is written.
A command that changes a finding's title, its summary or its evidence (`flow set F title`, `flow set F summary` and `flow set --from FILE` rows of them, `flow evidence` adding, replacing or retiring, singly or in bulk) clears the field, prints `crosscheck of DATE cleared`, the finding after it, and leaves a dated line in the body, ``crosscheck of DATE by WHO cleared: the summary changed; it read: `OLD` `` (a title set, a replacement or a retirement, which has a dated note of its own, ends that note with `Crosscheck of DATE by WHO cleared.` instead); under `--json` the key `crosschecks_cleared` lists each `{"id", "date"}`.
A path's move (`flow evidence --move`, `--move-from`) keeps it, the items being the same ones elsewhere; a value, a tag and a note leave it as they are.
`flow find --crosscheck none` lists the standing findings with no record, and `--crosscheck owed` those of them that carry no item of a machine-checked form, which is `formal` where its resolver is bound or found and not switched off (in a project with `formal = []` a finding resting on `formal` is owed) or a form bound under `[evidence.resolvers]`; `flow show` prints the record on a line of its own.
No command refuses at an answer for want of one and no check fails a finding for lacking one: the second reader's check is the `freeze` skill's step, and the record is what it leaves.
Only the mints mint: `flow make` and `flow abort` close a task and mint nothing, a follow-up being `flow task "…" --summary "…" --body FILE --ref T` after it, and a task's finding is minted after it with `flow finding … --ref task-0001`, `--answers Q` where it settles a question; both print the task's `after`, the post-done instruction, for the agent to follow.
`flow make` closes any open task, held or not, and requires its resolution and refuses an empty one: a done task says what was done, and carries the day it closed in `closed: {date: DAY}`, the day of the command, with no reason.
A minted task gets no rank by itself, whatever it references: ranks are written only by `flow rank`, and a task minted for work now is drawn with `flow draw ID` and ranked at the next ranking, the refill never drawing an unranked card.
A card is in a deck and in at most one hand: `owner` is its deck, a name of `[hand]` or `null` for the common one, `drawn` its hand; `draw` takes any ready card from the common deck or the owner's own, `return` puts a held card back into its owner's deck, `pass` moves a card between decks with a note and out of the hand where it was held, and `park` and `block` on a held card return it in the same command and say so.
`flow draw ID… --owner O` draws one card or several, all or none: each is checked first as a single draw is, the hand's limit counted across the call, and a refusal names its card and writes nothing.
`flow draw --refill --owner O` fills a hand with a limit by rank: from the top of the ranked list, every ready card of the common deck or O's own is drawn until the limit, each ranked card it passes over is printed with why (`parked`, `blocked on …`, `in owner's deck`, `held by owner`), then the hand as `3 of 4` with the room left; an unranked card is never drawn by it, a hand with no limit and an ID given with the flag are refused, a hand already full draws nothing and says so, and under `--json` the lists `drawn` and `skipped` and the hand's `count`, `limit` and `room` are its answer.
`flow draw --refill --owner O --dry-run` prints the cards the refill would draw and pass over, in the refill's own lines, and writes nothing, the index neither: one line on the standard error says so, `--json` adds `dry_run`, and it is refused without `--refill` and as a row of a batch.
`abort` takes a started task, held or not, and `remove` refuses a started task and names `abort`; every closing clears `owner` and `drawn` and keeps `started`, and `reopen` brings a card back into the common deck.
A removal says that a card should not stand, most often one that was wrongly created, and its reason opens with which it is: `Wrongly created: …`, `Dropped: …` or `Shown not to hold: …`.
A finding that names its conditions does not go stale: one that a later change of the project made untrue is restated with them or removed as wrongly created, and one that a later result shows never held is removed and never restated to fit.
A question's closing is its own act, refused for no task that references it; `answer`, `impossible` and `--answers` take a standing finding and an open question, and a closed question is reopened first with `flow reopen`, which a question or an idea tagged `do-not-reopen` refuses.
An idea's closing is its own act too, never a mint's: a card minted from an idea names it with `--ref IDEA`, which lists the card in the idea's `consumed_by` at once, and `flow consume IDEA` closes the idea once it is fully processed, refused where `consumed_by` is empty, since an idea that produced nothing is removed with a reason.
Views: `flow state` (the cold-start bundle, opening with the project's parameters, with the open goals and directions), `flow table` (the hands, the goals and the directions, the decks and the two piles as they lie, below), `flow find` (`--type`, `--state`, `--value` (a card's value, `none` the cards not judged), `--form` (repeatable: a finding carrying every form given; `--only`: those carrying no other), `--tag`, `--owner`, `--deck` (an owner's cards in no hand, `--deck common` the common deck's), `--pile` (`discard` or `graveyard`), `--refers`, `--deep`, `--depth`, `--ready` (the cards a refill may draw now), `--unnamed` (the records nothing names, below), `--parked`, `--blocked`, `--held` (each reading the three kinds of card), `--ranked`, `--id`, `--grep`, `--words` (with `--top`, below), `--summaries`, `--by-evidence`, `--from`, `--budget` (below), `--signals` and `--by-value` (with `--type finding`, below); `--refers ID|PATH` lists the records naming a record or a repository path by any link, an evidence item, a `source` that is a path of the tree or a body link, `--deep` the records naming those and so on with no bound, `--depth N` those within N steps (1 is plain `--refers`), `--blocked` the records whose block holds today, `--unnamed` the records no record that is not removed names by a link and no part of a document by its label (an idea's `consumed_by`, the mirror of a reference, is left out; with `--type finding` it lists the standing findings nothing names, a list to read and never a verdict), and a removed record is left out unless `--state removed`, `--pile graveyard` or `--id` asks for it; `--state ready` and `--state active` are refused, a task's state being `open`, and each row prints a card's standing or a closed card's pile), `flow show ID…` (one record or several; a card's standing and place or a closed card's pile, its links and back-references by field), `flow about ID…` (what the records hold on a subject, below), `flow graph --from ID` (the neighbourhood of ID: the records within `--depth N` links of it, either direction, 2 where not given, and the edges among them, `--depth 0` the whole connected part, the last line saying how many records the bound left out; each link an edge labelled by its field), `flow directions` (the open directions as the owner's list), `flow tags` (every tag with its records, then the untagged; `--type`; `--counts`, below), `flow balance` (what may be out of balance, below), `flow artifacts` (every repository path the records refer to, with the records naming each and whether it is in the tree), `flow forms` (the evidence forms with the findings carrying each, below), `flow parts` (the parts of the documents that name a record by a label, below), `flow index`, `flow check`, and `flow doctor`, which names every record and binding written in an older model's words.
`flow about ID…` is the view a session reads before it analyses, reviews or plans on a subject: what the records already hold on it, from the records alone, written to nothing.
Its arguments are one record id or more, of any kind, `--depth N` (2 where not given), `--budget N` (`[read] budget` where not given, 14000 characters where that is unset, as `flow state`) and `--json`.
The subject is the given records and every record within N links of one of them, either direction, over `references`, `answered_by`, `serves` and the record ids among `blocked_by`'s items, `consumed_by` left out as the mirror of a reference; a goal or a direction that is reached is listed and not walked through, since everything serves one, and a removed record is left out.
The text opens `# About ID (title)` and holds these sections, each left out where empty, a record one entry, nearer the given records first and then by id; the budget is spent nearest first, so that every record one link away is shown before any two away, within a distance in the order of the sections below and then by id, and what the budget cuts is the farthest records, whatever their section:

- `Hangs from`: the goals, directions and questions, each `ID — state or standing — title`, a question's summary on the next line;
- `Findings`: the standing findings, each `ID — title — forms: f1, f2` with its summary on the next line;
- `Closed tasks`: the done tasks, newest first by their closing day, each `ID — closed DAY — title`, and under it the first sentence of its first `resolution:` note, the note `flow make` writes, left out where the task has none;
- `Open cards`: the open ideas and tasks, each with its standing as `flow find` prints it.

The closing lines count the records within the depth, say how many the budget left out and the budget that holds them all (`N record(s) within depth D of …; M more beyond the budget: --budget N`), and end with `searched: flow about ID… --depth D`, the sentence a report quotes.
An unknown id is refused, naming it.
`--json` carries `about`, `depth`, `hangs_from`, `findings`, `closed_tasks`, `open_cards` and `left_out`, each record `{"id", "type", "state", "title", "summary", "distance"}` with `forms` for a finding, `standing` for an open card and `closed` and `resolution` for a done task.
A session that analyses, reviews or plans collects what the records hold on its subject with it, on the subject's question, task or finding, and its report opens with what it found; "not measured" and "no record tracks it" are written only after a search of the records (`flow about …`, `flow find --grep …`), and "not ruled" and "never decided" only after a read of the place the project keeps its decisions as well; the sentence names what was read.
`flow find --words "W W …"` ranks the records that hold the words, which are split on spaces and matched without case as parts of words, and it goes with every other filter of `flow find` and hides a removed record as `flow find` does.
A record's class is the narrowest place that holds every word: `title`; else `summary`, the title, the summary and the tags together; else `body`, the whole file; else `some`, where it holds one word or more and not all.
The order is the class, then the live records (open, standing) before the closed ones, then the number of the words the title holds, then the newest first.
Each row is `flow find`'s with a dash and `in: title`, `in: summary`, `in: body` or `in: K of M words` after it, and a `body` row has a second line, indented by two spaces, `PATH:LINE: the first body line that holds a word`, cut at 200 characters; the first twenty are printed, `--top N` another number.
The closing line is ``N record(s) hold the words: A in the title, B in the summary, C in the body, D hold some; the first 20 shown: --top N``, the last clause only where rows were left out.
Under `--json` each record carries `"match": {"in": "title", "words": 3, "line": null}`, `line` being the body line's number for a `body` row, and `found` counts the records by class and those left out.
`--grep` stays a regular expression over the record's file, its matches in id order with no rank, and `--by-value` with `--words` is refused, each being an order.
`flow find --summaries` prints under each row the record's summary on one line, indented by two spaces, and no line for a record with none.
`flow find --type finding --by-evidence` prints the findings under a heading for each file their evidence names, `PATH — N finding(s)`, N the rows under it, the largest group first, then by name: the file of an item is its target up to `#`, a declaration's or a library key's too, and the bare `stated` is the group `stated, with no reference`.
A finding is printed once, under the one of its files that the most listed findings name, the first by name where several are equal, its row ending `(also: PATH, PATH)` for the others; `--by-evidence` is refused without `--type finding`, and with `--by-value` or `--words`.
`flow find --from N` and `--budget CHARS` print a page: with either, the rows are counted from 1 in the order printed, the page starts at row N (1 where not given) and ends before the row that would pass the budget (`[read] budget` where not given, 14000 characters where that is unset), with one row at least; the rows, the lines under them and the headings count towards it, the closing lines do not.
Under `--by-evidence` a page that starts inside a group opens with that group's heading, its count the whole group's.
Its last line is `rows 1 to 62 of 875; the next page: --from 63`, and on the last page `rows 801 to 875 of 875`; where nothing is found there is no such line, a `--from` past the last row is refused, and with neither flag every row is printed and no page line.
Under `--json` each row carries `summary` (null where the record has none) with any of the four flags and `group` under `--by-evidence`, and with `--from` or `--budget` the keys `from`, `next` (null on the last page) and `total`, `records` holding the page's alone.
`flow tags --counts` prints one line a tag, `tag (N)`, the most held first and then by name, then ``N tag(s), M held by one record; K record(s) untagged``, and under `--json` `held_by_one` beside the records of each tag.
A tag is a word several records share; a mint's `--tag T` and `flow tag ID +T` (and a part of `flow split` whose row carries a tag) that write a tag no other record holds print after their lines ``tag T is new: no other record holds it (`flow tags --counts` lists the tags in use)``, and under `--json` the key `new_tags`; nothing is refused, and `flow set` writes no tag.
A tag that two parts of one split carry is shared and is said of neither.
`flow balance [--top N]` reads the records and writes nothing, and prints what may be out of balance under these headings, `none` standing under a heading with no line, five lines a heading unless `--top N` asks for more, and after them `and N more: --top M`:

```text
# Balance

read budget: 14000 characters

## Statement over the budget
question-0001 — statement 18420 characters — Title

## Long history
question-0002 — statement 3150 characters, history 41200 characters in 31 dated note(s), the newest of 2026-03-02 — Title

## Returned most
question-0003 — returned 6 time(s), started 2026-02-02, 19 dated note(s) — Title

## Named most
question-0004 — named by 31 record(s): 26 finding(s), 5 task(s) — Title

## Goals and directions
goal-0001 — 9 question(s) serve it, 4 open; 61 finding(s) within two links — Title
direction-0001 — no question serves it — Title

## Loose
8 open question(s) serve no goal and no direction
17 standing finding(s) lie more than two links from every question
3 record(s) name no record and are named by none

## Findings
11 standing finding(s): 2 answer a question, 9 are named by no record and no part of a document: flow find --type finding --unnamed
the day most of them were minted: 2027-01-02, 11 finding(s)
8 rest on `stated` alone, 3 of them with no reference: flow find --form stated --only
1 answered question(s) rest on such a finding: question-0002

## Rested on most
doc/decisions.md — 4 standing finding(s) rest on it (stated)
doc/results.md — 4 standing finding(s) rest on it (stated, statistical)

## Cards
5 open card(s): 2 task(s), 1 question(s), 2 idea(s); 2 of the tasks are connected to no question
2 card(s) on the ranked list: 2 ready: flow find --ranked --ready
1 card(s) carry a block none of whose items holds, its reason to be read: task-0004
2 open idea(s) were never drawn: the oldest idea-0001 of 2027-01-02, half of them older than 2027-01-02

## Tags
24 tag(s), 11 held by one record: flow tags --counts

## Read whole
records/INDEX.md — 9120 characters
the log's top entry — 2400 characters
CLAUDE.md — 7600 characters, loaded by every session before its first command

These are signals and no rules: nothing here is refused or failed.
```

- `Statement over the budget`: the open cards and the standing findings whose statement, the text before the first dated note, with the parts `flow show` always prints (the path, the front matter, the standing, the links and, where the card has dated notes, the line that counts them), is longer than `[read] budget`, so that `flow show` cuts the statement, the longest statement first; a line's "statement N characters" is the statement's own length;
- `Long history`: the open cards and the standing findings whose statement fits with those parts and whose whole print does not, so that `flow show` cuts dated notes alone, at least one of them written since the statement (after its last `restated` note, where it has one), the longest history first, with the dated notes counted and the day of the newest;
- `Returned most`: the open cards whose body holds two dated notes that open with `returned:` or more, most first;
- `Named most`: the records, goals and directions left out, that more than twenty other records name by a link of those `flow about` follows (the number at which `flow show` stops listing back-references one by one), most first, the count broken down by the naming records' kinds;
- `Goals and directions`: every open one, goals first and then by id; the questions counted are those that serve it, the open ones among them, and the findings the standing ones within two links of such a question, by the links `flow about` follows and no goal or direction walked through;
- `Loose`: three counts, the open questions whose `serves` is empty, the standing findings farther than two links from every question, and the records that name no record and are named by none, by the links `flow about` follows; under `--json` the ids, keys `loose_questions`, `far_findings` and `unlinked`;
- `Findings`: how the standing findings are filled: how many, how many answer a question and how many nothing names (`flow find --type finding --unnamed`), the day most of them were minted, how many rest on `stated` alone (and of those how many with no reference, where there are any), and, where there are any, the answered questions that rest on such a finding, `--top` bounding their ids; `none` with no standing finding;
- `Rested on most`: each repository path that two standing findings or more name in an evidence item, with the forms of those items, most findings first; a form whose targets are a resolver's or the library's, and a bare `stated`, name no path;
- `Cards`: the open cards by kind, with the tasks connected to no question; the cards of the ranked list by standing, with the command that lists the ready ones where there are any; and, where there are any, the cards that carry a block none of whose items holds, and the open ideas never drawn, with the oldest and, of two or more, the day half of them are older than; `none` with no open card;
- `Tags`: how many tags are in use and how many one record holds, `none` where no record carries one;
- `Read whole`: the index, the log's top entry and each file of `CLAUDE.md`, `.claude/CLAUDE.md`, `AGENTS.md`, `GEMINI.md` and the Copilot instructions file in the `.github` directory that the project's root holds, the characters of each; `--top` does not cut it.

Under `--json` the keys are `budget`, `top`, `more`, `statement_over`, `long_history`, `returned_most`, `named_most`, `goals`, `loose_questions`, `far_findings`, `unlinked`, `tags`, `read_whole`, `findings`, `rested_most`, `cards` and `text`, which is the print as Markdown, what the dashboard's `/flow/balance` page shows.
A line is a card, a file or a count to look at and nothing is refused or failed by it; the `flow` skill's `references/balance.md` says what a session does with each.
The headings `Findings`, `Rested on most` and `Cards` say how the records are filled and are no verdict on any record: a session judges nothing by them, and the [`checkup` skill](checkup.md), which starts from them, is yours to call.
`flow table [--top N]` prints the table as it lies, one heading a zone and one line a card, and under `--json` the key `zones`.
A *zone* is a place cards lie in: one hand for each owner of `[hand]`, every owner but `agent` first in the file's order and then `agent`, the board's two zones, the goals and the directions, one deck for each owner in the same order, the common deck, the discard pile and the graveyard, in that order; each is `{"kind", "owner", "title", "count", "note", "room", "find", "cards"}`.
`kind` is `hand`, `board`, `deck` or `pile`, `owner` the owner's name (`null` for a board zone, the common deck and a pile), `title` is `agent's hand`, `the goals`, `the directions`, `agent's deck`, `the common deck`, `the discard pile` or `the graveyard`, and `count` is every card of the zone.
`cards` are the ones shown, each as `flow find --json` gives a record: a hand's all, by rank and then the unranked by the date they were drawn; a board zone's all, every open goal or every open direction, the oldest first, which `--top` does not cut; a deck's first `--top` (five where not given), the ranked by rank and then the unranked by the date they were created, the oldest first, whatever their standing; a pile's none.
`note` is `2 held, no limit` or `3 of 4` for a hand, `2 open` or `none set` for a board zone, the standings' counts for a deck (`2 ready, 1 parked, 1 blocked`, a card both parked and blocked counted under each, and `5 on the ranked list` before them for the common deck) and what a pile holds by state (`3 done, 1 answered, 1 consumed`), empty for a deck with no card; `room` is the free places of a hand with a limit and `null` otherwise.
`find` is the query that lists the whole zone as `flow find`'s flags, `{"held": true, "owner": "agent"}` for a hand, `{"type": "goal", "state": "open"}` or `{"type": "direction", "state": "open"}` for a board zone, `{"deck": "agent"}` or `{"deck": "common"}` for a deck and `{"pile": "discard"}` or `{"pile": "graveyard"}` for a pile, and selects exactly the zone's `count` cards.
The [dashboard](dashboard.md) lays the zones as its home page, a hand's cards, the goals and the directions face up and a deck's top behind a stack of backs, and each `find` is the query of the link to the whole zone.
The log and the freeze: `flow log add FILE [--freeze]` writes an entry at the top of the log, `--freeze` adding the entry's Freeze paragraph, `**Freeze.** TODAY.`, where FILE holds none, `flow log archive --before DATE` moves the old ones to one file per month, `flow state --check` checks what a machine can see of a freeze, and `flow touched` lists the records changed since the log's newest committed entry, those a line the log gained since that commit names or does not name (`--unnamed` only those it does not, `--ids`, `--since REV`), a record only re-ranked left out and named on a line of its own; `flow reflow --check PATH…` holds the project's other prose to one sentence per line, with no `flow.toml` needed, `flow reflow --write TARGET…` rewrites files and records to it, and `flow reflow --as DEST DRAFT` checks a draft before it is placed, DEST a file or a record's id, `--under HEADING` naming the section of DEST the draft goes into.
`flow report whatsnext` and `flow report freeze` print the frame of the two skills' reports and write nothing: the tables, the statuses and the rank changes, computed from the records now against the records at a base revision (`--since REV`, else `HEAD` for `whatsnext` and for `freeze` the previous freeze, the commit in which the newest committed Freeze paragraph first appeared, or the commit `flow touched` reads where none is marked yet; `--top N` the cards of `Next by rank`; `--all` the freeze's every changed finding and every closed card a row, where more than ten of either are otherwise one row a kind of change, every file changed outside the records and every id of the checklist's second read, the rows under `--json` always all there with the findings' groups in `finding_groups`), the freeze's report gives a finding that stood at the base, where no note gives its row a clause, its kinds of change (`title or summary changed`; a crosscheck written again is `crosscheck written`; a change no named kind covers leaves the clause the agent's), names in its checklist's item `the second read` the findings new or reworded since the base that carry no read (`unread` under `--json`, null where no base was compared), and lists the files changed since the base outside the records, each with its lines added and removed, twenty at most and then `- and N more: flow report freeze --all lists each` (`files` under `--json`, all of them), the report of `whatsnext` says in a `Compared with` line which commit it compared with and, where the log holds an entry no commit has from before the run, that the statuses include that entry's session (`base_note`, `uncommitted_entries`), and a place opening with `AGENT:` for each line that is the agent's; without git, or with no committed log entry, they print the present state and say which comparison they did not make, and under `--json` they give `report`, `base`, `compared`, `not_compared`, `mark`, `agent` and the report's own keys.
Every command takes `--json`: a record's keys are its fields, `title` and `summary` among them, and a link or a back-reference of `flow show` is `{"id", "title", "type"}`, the `type` that of the record the id names (`null` where none exists).
The envelope of `--json` is `ok`, `command`, `created`, `changed`, `reranked`, `records` and `problems`, with the keys a command adds.
`flow show --json` answers the record under `records[0]`, beside `body`, `links`, `backlinks` and `stated_in`, and several ids each under `records` with those keys of its own; `flow find` answers the records found under `records`, a transition the records it created or changed, and `flow table` answers `zones`, its `records` empty.
A record's `--json` carries beside its fields the keys the flow calculates and never stores: `standing` and `pile` of a card, `place` and `lines` of every record.
`place` says where a card is, in words: `agent, 3 days` for a held card (the holder and the days since it was drawn, `today` for none), `agent's deck` or `common deck` for a live card in no hand, `discard pile` or `graveyard` for a closed one, and `null` for a finding, a goal and a direction, which are no cards.
`lines` is a list of `{"label", "text"}`, only the ones that hold something, in this order, each in finished words and a record named by its title and never by its id alone: `waits` (each item of a block that holds today, a record by its title, a date and words as written, then the reason), `parked` (the reason), `due` (a task's date), `for` (the questions a task is connected to, those it references and those that reference it), `serves` (the goals and directions a question serves), `answered by` (the finding that settled a question), `answers` (the questions a finding settles), `evidence` (a finding's forms), `exception` (a finding's note, where it carries one), `fresh` (`it has produced nothing yet`, an open idea that produced nothing) or `produced` (the titles of what a consumed or a worked idea produced), and `served by` (`N open questions`, on a goal and a direction).
`flow init` is the write behind the setup, and `flow init --print-instructions` prints the paragraphs for the instructions file for the bindings as they stand, writing nothing and refusing nothing; `flow --help` lists every command and `flow <command> --help` its flags, and neither needs a bindings file; an argument error inside a command (an unrecognised argument, a missing required one) prints that command's usage line and the error, with exit 2; a command that does not exist is answered with the nearest ones and, for a usual word such as `done` or `close`, or a command that went, `capture`, `frame` or `refine`, the way it goes.
A `--reason` is words: an empty one is refused, as an empty `--on` is, and so is `REASON`, the placeholder the printed `flow reopen Q --reason "REASON"` carries, with exit 2.
A `--body` or `--resolution` is a file, `--body FILE`, whose text the command takes, never inline words, which are refused as a file not found; `-` reads the text from the standard input, for `flow log add -` too.
Every text line of a transition that names a record is `VERB ID (details) — Title`, as a mint's `created ID — Title` is, so the record is named to you without a read: `changed ID (state, standing; path) — Title`, `ranked ID (rank N) — Title`, `unranked ID (was N) — Title`, `re-ranked ID (N → M) — Title`, `returned ID (left OWNER's hand for OWNER's deck; why) — Title`, `passed over ID (rank N, type) — Title`, `closed ID (answered) — Title` and `after ID — Title`; the title is printed whole and is always the end of its line, and what is free text comes before it or on a line of its own beneath (the passed-over card's reason, the closed question's `by ID — Title`, the instruction after a make, each record of the follow-up notice); `--json` is unchanged.
A transition that closes a ranked card takes it out of the ranks file and prints each card below it, moved up a place, as `re-ranked ID (N → M) — Title`, or, where more than three cards move by the same step, one line for them all, `re-ranked 29 cards, ranks 2…30, each up by 1`, with `--json` listing each under `reranked`; `flow rank` prints each card it placed as `ranked ID (rank N) — Title` and each it cleared as `unranked ID (was N) — Title`.
A command that would write the ranks file while a line of it is no item refuses and names the line, so a line written by hand is never dropped.
`flow rank ID N --insert` prints, after the `changed` line of a question's `checked` date, which is the one record a ranking writes, `ranked ID (rank N) — Title` for the card it placed, then a `re-ranked` line for each card it moved.
The [skill](../../plugins/research/skills/flow/SKILL.md) names every flag, and the kit's tests hold it to the script.

### The record of runs

A project can keep, beside its records, what model and effort each run of a model ran at and what came of it: `[paths] runs` names the directory, and with no such key nothing is written.
It is the instrument and no more: the flow records and counts, and claims nothing about the effect of a model or an effort.

The record is one file a month, `YYYY-MM.jsonl`, the month of each line's date, one JSON object a line, appended and never rewritten.

| Key | What it holds |
| --- | --- |
| `date` | the day the line was written |
| `session`, `agent` | the session's id as the harness gives it, or `null`; the subagent's, or `null` for the session itself |
| `role` | `writer`, `prover`, `cold-reader`, `second-reader`, `other` or a role of the project's own |
| `harness`, `harness_version` | `claude-code` and its version, the word `--harness` gave, or `null` |
| `model`, `effort` | what the run ran at, as stated, or `null` |
| `source` | `harness` where the hook's statement gave them, `session` where `--model` or `--effort` did, `none` |
| `named` | the model and effort the dispatch named; `null` for the session itself and where no dispatch was seen |
| `dispatcher` | who dispatched the run and what it ran at then; `null` as `named` is |
| `tokens` | what the run's requests add up to, `{"input": …, "cache_write": …, "cache_read": …, "output": …}`, or `null`; one number in a line from before v0.19.2, the size of a last request |
| `duration_ms` | the run's time in milliseconds, without the waits before the messages that continued it, or `null` |
| `ended` | when the run last stopped, in UTC, or `null`; absent from a line from before v0.19.2 |
| `for`, `produced` | the ids of the records the run worked on or read, and of those it produced |
| `outcome` | one word of the role's: `landed`, `walled`, `refuted`, `withdrawn` for a prover, `matched`, `mismatch` for a cold reader, any lowercase word for `other`, none for a writer, or what [`[roles]`](#roles-and-tiers) lists |
| `verdicts` | a second reader's, a finding each: `supported`, `overstated`, `not-supported` or `could-not-check`, and whether the finding was changed |

A later line with the same session and agent, the agent not `null`, replaces the earlier one in every reading, which is how an outcome known later is written.
A `writer` line is of one finding, so it replaces none and none replaces it.

What a run ran at is the harness's statement and never what a dispatch asked for.
Under Claude Code the plugin's hook appends it to a *spool* of the session's on this machine, `SESSION.jsonl` in the directory `RESEARCH_KIT_STATE` names, else `$XDG_STATE_HOME/research-kit/runs`, else `~/.local/state/research-kit/runs`; the spool is no part of the repository.
Each of its lines names the real path of the project's directory, `root`.
At a subagent's stop the hook reads the subagent's transcript, sums the usage of its requests, each once and a fork's without the one that dispatched it, and writes the four counts, the time and whether there was a transcript, and nothing else of it.
An agent of another session is listed, matched or named only where a `dispatch` or a `stop` line of its own names this project's, since one session may work in two projects.
Another agent has no such hook, and its session records a run with `--model` and `--effort`, or with neither.

A finding's mint, `flow finding` or a `finding` row of `flow batch`, appends the line of role `writer` with the record and prints `run recorded: writer …`; a refused mint or batch leaves no line, and `flow split` and a composite's parts write none.
The writer is taken from the newest statement of a running context in the spool, which is the command's own unless two contexts of one session start a flow command in the same instant: a heuristic at that one point.

- `flow run pending` lists the session's subagents that stopped and have no line, oldest first, each with its id, type, what it ran at, what its dispatch named and the dispatch's description.
  The harness ends agents of its own the same way, for a prompt suggestion or a side question; one that no dispatch names, and that has no type, or the type the session itself was started as and no transcript, is left out here, by `--rest` and by `flow state --check`.
  `--all` lists after them those of the project's other sessions on this machine, each with its session, and then the recorded runs, of any session, that have no outcome yet and whose role lists outcomes, each said as recorded, with its role and what it was for; it takes no `--session`.
  A recorded run is listed until a line of it carries an outcome, one that ended without any included: `flow run add AGENT --role ROLE --outcome WORD` ends it, with its `--for` and `--produced` again, since the new line replaces the earlier one.
  A spool that names no directory, written before the hook named it, is read with `--session ID`.
  Under `--json` each row has its `session`, and under `--all` a `recorded` key, true for a recorded run, which also has `role` and `for`.
- `flow run add [AGENT…] --role ROLE [--for ID…] [--produced ID…] [--outcome WORD] [--verdict ID:WORD[:changed]…]` writes a line a run; AGENT is an agent's id or a prefix of exactly one, `--rest` takes every pending run, and with neither the line is the session's own.
  An AGENT this session's spool does not hold is looked for among the spools of the project's other sessions and the lines of the record; the line written carries the session the agent ran in, so it replaces that agent's earlier line.
  Its model and effort come from that session's spool, and where the spool is gone the earlier line's model, effort, source, harness, version, dispatch, tokens, duration and end are carried whole.
  An id or a prefix that fits several agents is refused, each named with its session, and `--session ID` names one; `--rest` takes this session's pending runs alone, as `flow state --check` counts them alone.
  `--elsewhere` records a run outside this session, such as a prover the person ran in a session of their own: its line names no session, and the spool is not read for it.
  `--model`, `--effort` and `--harness` are taken only where the harness stated nothing for the run.
  Every refusal comes before the one write, so several agents are recorded all or none.
- `flow run list [--role R] [--since DAY|TIME] [--session ID]` prints the record, the newest line of each run; `--count` prints a row for each role, model, effort and outcome or verdict with its count, a second reader's line counted once a verdict and `changed` in a column of its own; `--json` prints the lines whole, as `runs`.
  `--since` takes a day, held against a line's `date`, or a UTC time such as `2026-01-31T08:00Z`, held against its `ended`, or its `date` where it has none; under `--sum` a day is held against the local day the run ended.
- `flow run list --reads` prints a line for each finding that a `second-reader` line gives a verdict, the findings flagged most often first: `finding-0008: 3 read(s), 2 flagged: overstated (sonnet at medium), overstated (sonnet at medium), supported (sonnet at medium); written by opus at high, 2 rewriting(s)`.
  The reads stand in the record's order, each with the model and effort of its line; `overstated` and `not-supported` flag a finding, and `could-not-check` does not.
  The writer is read from the `writer` lines that name the finding: the one that produced it, the mint's, says who wrote it, and each other one is a rewriting; where no line produced it the row gives the rewritings alone, and `no writer line` where there is none.
  The closing line is `N finding(s) read, M flagged once, K flagged twice or more`.
  `--since` and `--session` narrow the lines read as they narrow the list, and what a row then says of the writer's lines names the narrowing, as in `no writer line since 2026-01-31` or `1 rewriting(s) since 2026-01-31`, since an earlier line may name the finding.
  It reads the newest line of each run, as the list does, so a second reader recorded again counts with its later verdicts alone.
  `--sum`, `--count` and `--role` are refused with it.
  Under `--json` the key `reads` is `[{"id", "flagged", "reads": [{"date", "verdict", "changed", "model", "effort", "session", "agent"}], "writers": [{"date", "model", "effort", "session", "agent"}]}]`.
  A rewriting of a finding's words is recorded with `flow run add AGENT --role writer --for F…`, with no AGENT for the session's own.
- `flow run list --sum` prints what the subagents' runs cost: a row for each role and model with the runs, the four counts of tokens and the minutes, and the total; `--json` gives them as `sums` and `total`, the time as `duration_ms`.
  The pending runs of the project's sessions on this machine are in it under the role `pending`, and a recorded run counts what its spool states now, where the spool is there, since an agent continued after its line was written has cost more.
  A subagent that only minted findings has no line that holds its cost, so it is in the sum while its spool stands, thirty days.
  The session's own requests are not in it, nor an agent that has not stopped; a run that states no tokens is counted in a line below, as `unstated` under `--json`.
  How the harness weighs the four counts against a usage limit is not stated, and the command adds no weight of its own.
- `flow run line` prints the one line a log entry carries: the session's models and efforts in order, the harness, the subagent runs recorded and pending, and the plugin's version.
  `flow log add` compares an entry's line for this session, one that opens with the word `Session` and the session's first eight characters, outside a code fence and a list, with what this command prints at that moment.
  Where they differ it writes the entry all the same and notes the current line on standard error; a count of runs or a version that moved since the line was printed differs too.

`--session ID` names a session other than the one the command runs in, `CLAUDE_CODE_SESSION_ID`, for `pending`, `add` and `line`.

#### Roles and tiers

`flow.toml` can bind what a dispatch of a subagent passes, so the model and the effort are chosen once and are not the harness's default of the month.
`[roles.NAME]` gives a role a `tier` and an `effort`; `[tiers.HARNESS]` gives each tier the model's name that harness's dispatch takes, and is the only place a model is named.
The effort is passed as written, and a role left unbound is dispatched as the harness has it.
Both tables are optional, written commented by `flow init`, and `flow doctor` notes neither.

`flow run add --help` ends with the roles and what each takes, the project's own among them, and the refusal of a name that is no role says how one is bound.
A role bound beside the kit's five is a role of the project's own, which `flow run add` takes: `outcomes` lists the words its lines may carry, `[]` for none, and where the key is absent any one lowercase word is taken, as for `other`.
`outcomes` on a kit's role replaces the kit's list; a second reader carries verdicts, so it takes none.
A role's, a tier's and a harness's name is one lowercase word (letters, digits, hyphens); a table of another shape, an unknown key, and a tier no `[tiers]` table binds are refused when `flow.toml` is read.

`flow role [NAME] [--harness H]` prints what the dispatch passes, a line a role where no NAME is given, and writes nothing:

- bound, the tier mapped: `prover: model sonnet, effort medium (tier default, claude-code)`;
- no model for the harness: `prover: no model (tier default has none under [tiers.claude-code]), effort medium`;
- not bound: `prover: not bound under [roles]: the dispatch names no model and no effort`.

The harness is `--harness`, else `claude-code` where `CLAUDECODE` is `1`, else none, and the line then gives the tier in the model's place.
It exits 0, and 1 for a name that is neither the kit's nor bound; `--json` gives `role`, `bound`, `tier`, `model`, `effort`, `harness` and `outcomes`, under `roles` where no NAME is given.

### `flow forms`

`flow forms` is a read that writes no record, and `--offered` below is its one write, of a line of `flow.toml`.
Without a flag it prints one line a form: the forms the flow knows first, then any other form an item of a standing finding carries.
A line says whether the form is in `[evidence] forms`, whether it is in `[evidence] offered`, how many standing findings carry an item of it, how many of those would keep an item of another accepted form were its items gone, and how many would be left with none.
For a form outside `forms` the counts are of the findings that carry it under an exception.
`--json` carries the forms under `forms`, each `{"form", "accepted", "offered", "findings", "keep", "none"}`.

`--drop FORM`, repeatable, reads the same for those forms dropped together, and lists the findings in two groups.
The first is the findings that keep an item of an accepted form, each with the items that would go.
The second is the findings left with none, each with the question it answers and what that question serves, as `flow find --signals` reads them: such a finding is removed, given other evidence or given the person's exception, and the person decides with the questions in view.
`--drop` of a form that is not in `forms` is refused.
Under `--json` the keys `drop`, `kept` and `left` carry the ids and the items, `left` also `answers` and `serves`, and `plan` the rows below.

`--plan FILE` with `--drop` (`-` for the standard output, where the rows stand alone) writes the first group as rows for `flow evidence --retire-from`, `{"id", "old", "reason"}`, the reason reading `the form FORM is no longer accepted`, and writes no row for the second group; `--plan` without `--drop` is refused.
The flow applies no rule across the project in one command: the plan is a file the agent reads and edits, the person sees the second group where the change is theirs to rule, and `flow evidence --retire-from FILE` applies the rows all or none, each checked as the single `--retire` checks it, with a dated note and the undo.
The `flow` skill's part on a project-level operation (`references/project.md`) gives the order.
No command retires a form in one step.

`--offered FORM`, repeatable and run alone (with `--drop` or `--plan` it is refused), adds each FORM to `[evidence] offered` in `flow.toml`, in place, by the writer `flow doctor --fix` uses: the one-line list extended, the file's other bytes, its comment after the list and its line ends kept.
The setup and the migration run it for a form that is in neither `forms` nor `offered`, once the person has been asked about it, whatever the answer.
It prints one line, `flow.toml: [evidence] offered now holds FORM, FORM`, then the forms' rows as `flow forms` does; a FORM that is there already is named in that line, and a run where every FORM is there already is refused.
It is refused, exit 2 and nothing written, for a FORM that is no form the flow knows (the five it ships, those bound under `[evidence.resolvers]`, those of `forms`, named in the refusal), where `offered` is absent (`flow doctor --fix` writes it), where it is commented out (a decline: nothing is recorded), and where the doctor cannot write it, the key over several lines or no list, no `forms` line to write it after, or line ends mixed, each said, with what to add by hand.
It writes no log entry, as `flow doctor --fix` writes none for `offered`; under `--json` the rows stand as before and `offered_added` lists the forms written.

## Many writes in one run

`flow batch FILE` runs many writes in one process, all or none: FILE, or `-` for the standard input, holds one JSON object a line, `{"do": COMMAND, …}`, its other keys the command's arguments.

```json
{"do": "task", "as": "t", "title": "Prove the lemma", "summary": "…", "body": "Done when the lemma is proved.", "ref": ["question-0001"]}
{"do": "block", "id": "question-0001", "on": ["@t"], "reason": "the proof comes first"}
{"do": "draw", "ids": ["@t"], "owner": "agent"}
```

A row is read by its command's own parser and run by its own code, so it is refused for what the command alone is refused for, a key the command has no argument for, a key given twice and a list where an argument takes one value besides.
`do` names a transition; `flow split`, the log, a read, a command's own `--from` and the other forms of `flow evidence` for many are no rows.
A key is the argument's name in `flow COMMAND --help`, a flag's without its dashes; the changes of `ref`, `serves` and `tag` are `changes`, the cards of `draw` and `checked` are `ids`, the items of `evidence` are `evidence`.
A list gives a repeatable argument several times, and `true` a flag that takes no value; `body` and `resolution` hold the text itself and no file's path.
`"as": "NAME"` names what the row makes, `NAME` of lowercase letters, digits, hyphens and underscores, and `"@NAME"` stands for its id in a later row, `"+@NAME"` and `"-@NAME"` in the `changes` of `ref` and `serves`.
It is read where an argument takes a record's id: a title, a summary, a body or a note that begins with `@` stays as written.
A name is given once, and only by a row that makes a record.
The rows run in their order, each reading what the ones above wrote.
A line that several rows print in the same words, its indented lines with it, is printed once, under their numbers, `rows 1, 2, 3: changed finding-0008 …`; `--json` keeps every row's lines.
One refused row refuses the run: nothing is written and no id is taken, every row is tried, each refused one is printed with its line's number and its reason, and one that needs what a refused row was to make is said as not tried.
markdownlint runs once over the files written, and the index is rebuilt once, after the last row, so a violation is reported then, with the rows that wrote the file, beside any row already refused, and refuses the run too.
A run that is stopped is undone as [any command that writes](#a-command-that-is-stopped) is.
Each written row's own lines are printed after its number, the notices among them; where the run removed records, what still names one follows, one line each; then one closing line.

```text
names a record this run removed: question-0002 (open) — Does the probe finish at n = 16 within the new machine's memory? — finding-0004, finding-0005
names a record this run removed: papers/alpha.md:3 (a document's part) — finding-0001
```

A record named so is one still live, open or standing, as the run left it, and a part is one whose label names a removed record, which fails `flow check` (D1).
A row's line saying that a question now fails the check, its answer removed, is not printed where a later row mended the question.
The run holds the lock the single writes hold, so a second writer waits for it.
`--json` carries `rows` (each `{"row", "do", "created", "changed", "lines"}`), `refused` (each `{"row", "do", "msg"}`), `created`, `changed` (the records that stood before and were changed) and `index`, a run that was written `naming_removed` (each `{"id", "state", "title", "names"}`) and `parts_naming_removed` (each `{"path", "line", "names"}`) besides, and the exit is 1 where anything was refused.
A project that a newer release was brought to refuses the run once, as it refuses a single write.

## A command that is stopped

A command that writes, stopped by Ctrl-C or by SIGTERM, which an agent's tool sends at a time limit, leaves each file it wrote, moved, made or removed as it was: its bytes, its mode, and no directory it made.
That holds for every transition, `flow batch`, `flow log`, `flow run add`, `flow index`, `flow reflow --write`, `flow doctor --fix` and `flow forms --offered`, and for the records, the ranked list, the index, the log and its archive, the record of runs and `flow.toml`.
It prints one line, `flow: interrupted, nothing was written`, and exits 130.
Once the whole write stands, no signal is taken until its index is written.
One sent after that, while the command prints, ends it with `flow: interrupted`, the write standing.
A command that writes nothing prints `flow: interrupted`; `flow check --staged` stopped by SIGTERM only removes its checkout and ends.
`flow init` is not undone, and a process killed outright (SIGKILL) may leave part of a write.

## A card's body

A body is a statement and a history.
The statement is the text before the first dated note, and it says what the card is, what counts as its answer or as done, and where it stands now.
The history is the dated notes, each a line that opens with a day and a dash, `YYYY-MM-DD —`, with the lines after it, which the transitions append and `flow note ID --body FILE` adds to.
An idea, a question and a task are minted with their body, written first and given as `--body FILE` or `--body -` with the text piped in, and the title and the summary are derived from it: a mint of one of them with no body, or a blank one, is refused, ``an idea is minted with its body, --body FILE or --body - with the text piped in: the body is written first, and the title and the summary are derived from it``, and a part of those kinds in the plan of `flow split` is held to the same.
A finding, a goal and a direction mint as before, and no check reads a card that exists for its body.

`flow restate ID --body FILE` keeps the statement current.
It replaces the statement with FILE's text, reflowed and linted as a write of a body is, and appends one dated note that holds what the statement read, ``DAY — restated; it read:`` with the old text after a blank line, or ``DAY — restated; it had no statement`` where there was none.
`--note "why"` puts its words after the semicolon, ``DAY — restated; why; it read:``, on one line.
The note holds each heading of the old statement, outside a code fence, as a bold line in the bold mark the card uses, its own emphasis dropped and a full stop added where it ends with none of `.,;:!?`, so that the new statement may keep the same headings.
A heading an earlier restatement filed stays as it was, and a new statement that repeats it is refused by markdownlint's MD024, the refusal saying that the other heading may stand in a dated note.
It takes an open card, a standing finding, an open goal or an open direction.
On a question it sets `checked` to today, a restate being a judgment about that record, and a finding's `crosscheck` stays, the claim being its title, its summary and its evidence.
It refuses, writing nothing:

- a closed record, ``ID is STATE: a closed record's statement is its history``;
- an empty FILE, ``FILE is empty: a statement needs words``;
- a text one of whose lines opens as a dated note, ``line N opens as a dated note: a statement holds none``;
- a text equal to the statement it would replace, ``nothing to change: the statement reads so already``;
- a `--note` that is blank or runs over two lines.

`flow show ID` keeps to the project's budget, `[read] budget`, the characters a read prints before it cuts (14000 where unset), which `flow state`, `flow about` and `flow find` under `--from` or `--budget` keep to as well.
`flow show ID…` prints each record in turn, each within that budget, a blank line, 72 equals signs and a blank line between two; an id given twice is printed once, and an unknown one refuses the run before anything is printed.
Where the whole print fits, it is the whole.
Where it does not, it keeps the file's order: the path, the front matter, the statement, the dated notes the statement leaves room for, then the standing and the lines after it as before, `links:` whole and `back-references:` whole where they are twenty or fewer, else one line a field, ``references ← N record(s): flow find --refers ID``, indented as the lines above it.
The path, the front matter, the standing and the links are always printed; the statement is whole where it fits with them and is otherwise cut at a line's end, with ``[the statement goes on, N more character(s): flow show ID --all]``; the notes fill what is left, newest first, and a note is printed only where it fits, the newest one included, so that a large newest note is left out and the older ones with it.
Without `--all`, what follows `it read:` in a restatement's note is printed as `(the earlier statement, 48 characters: flow show ID --all)`; `--all` and `--json` give it whole.
One line in place of the notes left out counts them, ``[N dated note(s), DAY to DAY, not shown: flow show ID --all]``, reading `earlier` for `dated` where some notes are shown.
The print stands over the budget in one case alone: where the parts always printed, with the first line of the statement, are over it by themselves, as under a budget near its floor of 2000 on a card with many links, the statement is cut to its first line and no note is printed.
Where `flow note` leaves a card or a finding, open or standing, with a note written since its statement that `flow show` does not print within the budget, it prints under its `changed` line ``N dated note(s) written since its statement are not in what `flow show ID` prints: where the statement no longer says where it stands, `flow restate ID --body FILE` ``; the notes up to the last `restated` one are not counted, and `--json` carries the count as `notes_past`.
`--all` prints the whole file as before, `--budget N` takes another bound (the two together are refused), and `--json` is whole whatever the bound, the dashboard reading it.

## Splitting a card

`flow split ID` splits one card into parts, and it has two forms, as every project-level operation has: a read that writes a plan, and the command that applies the plan or refuses it whole.
The card is an open idea, question, task, goal or direction, or a standing finding; a closed or removed record is refused, ``ID is STATE: a closed card is not split, and what is left of it is a new card that references it``.
The `flow` skill's `references/balance.md` holds the criterion for a split and the order the session follows.

`flow split ID --plan FILE` reads the tree and writes nothing but FILE, which is `-` for the standard output, where the rows stand alone.
FILE holds one JSON object a line, every `to` empty:

- the header, `{"split": "ID", "kind": "question", "title": "…"}`;
- two part rows to fill, `{"part": "A", "title": "", "summary": "", "body": "", "tags": […], "value": …}`, the second labelled `B`, the tags and the value the card's, a `"size"` on a question and a task and no `"value"` on a goal or a direction;
- on a finding, a row for each evidence item, `{"evidence": "form:target", "to": []}`;
- a row for each link the card holds, `{"out": "references", "id": "task-0007", "title": "…", "to": []}`, the same for `serves`, and `{"out": "blocked_by", "item": "task-0100", "to": []}` for each item of a block that holds;
- a row for each link that names the card, `{"in": "references", "id": "finding-0100", "title": "…", "state": "standing", "to": []}`, the field being `references`, `answered_by`, `serves` or `blocked_by`, every record listed in every state, the removed ones too.

`consumed_by` has no row, being the mirror of a reference.
The agent fills the plan: a part's title and summary, as a mint takes them, and its body.
A part row may name a card that exists in place of a new one, `{"part": "C", "id": "question-0218"}`, an open card of the same kind (a standing finding for a finding), which is taken as a part and not minted.
Every `to` is a list of part labels.
In an `in` row the word `"whole"` may stand in it, alone or beside labels, and keeps the link on the split card; every link that names the card is decided, so a row left empty refuses the plan.

`flow split ID --from FILE` applies the plan or refuses it whole, nothing written.
The plan is checked against the tree as it stands, every row, before the first write, and each refusal names its row by its line:

- ``the plan is for OTHER, not ID`` for a header that names another record, and ``a split makes two parts or more``;
- ``part LABEL is named twice`` and ``LABEL is no part of the plan`` for a `to` that names none;
- a part's title or summary missing or over the project's limit, in the words the mint refuses with;
- a part of an idea, a question or a task with no body or a blank one, in the words a mint refuses with, after its line and its part (``line 3: part B: a question is minted with its body, …``);
- ``the plan is stale: ROW names a link the card no longer has`` and ``the plan is stale: the card has a link the plan does not hold (FIELD of X): run --plan again``, the same for an evidence item;
- ``N link(s) to ID are undecided (lines L, L, …): each names the parts it moves to, or "whole" to keep it on ID``;
- on a finding, ``ITEM goes to no part: a composite's evidence is its parts' evidence`` and ``part LABEL takes no evidence item: a finding rests on evidence``, and for a part that exists holding an item outside `[evidence] forms` that a composite with no `exception` would gain, ``part LABEL is X, which holds `ITEM`, outside `forms`: the composite ID would gain it and holds no exception``, on the part's row (where the composite has an exception, the items are gained and the exception stays as it is);
- ``QUESTION is answered by one finding: its row names one part, or "whole"`` for an `answered_by` row that names two, a part and `"whole"` too;
- ``part LABEL names X, which is STATE and KIND: a part that exists is an open card of the split card's kind``, and for an X that does not exist, ``part LABEL names X, which does not exist``;
- a part that names the split card (``a part is another card``), a card another part names (``part B names X, which part A names too``), or a card that exists with a title, summary, body, tags, value or size of its own in its row, which stays as it is;
- a part row with a key it has no (``part LABEL has no key "KEY"; its keys are …``) and, the same, a header, an evidence, an `out` or an `in` row (``the ROW row has no key "KEY"; its keys are …``, the keys those `--plan` writes for that row), a label that is no word or is `whole`, and a `to` that is no list of labels, and `"whole"` in an `out` row or an evidence row, where it is no part;
- a row that repeats another (``the row repeats line N``), a second header (``a plan has one header, ID's, and line N is it``), a header of another kind, a plan with no header row, and a line that is no JSON object or holds none or more than one of `split`, `part`, `evidence`, `out` and `in`;
- a part that would wait on itself or name itself (``part C is X, which it would wait on: a card does not wait on itself``), and a part that exists and names the split card in `references`, as every part does, whose `in` row does not name `"whole"`;
- a plan file that is not there, a plan that cannot be written, and neither or both of `--plan` and `--from`, a usage error of exit 2;
- a write that adds a markdownlint violation, as a mint's does.

A refusal prints every line of the plan that fails, sorted by line, the tree as it was; the checks that need the plan whole (the two parts, what the plan lacks) wait until every line reads.
A labelled part of a compiled document that names the card is no row of the plan: the card stays, and the label keeps naming it.

What it writes, in this order, the index refreshed once at the end:

- each new part, minted as the card's kind in the order of the rows, with its title, summary, body, tags, value and size, `source: split from ID`, the card's deck, in no hand and not ranked;
- a part of any kind but a finding names the card in `references`, a part that exists gaining the reference where it lacks it; every part takes the `out` links assigned to it, `references` and `serves` added, a block's item making the part blocked on it under the block's reason and today's date;
- a part of a finding holds the evidence items assigned to it, in the card's order, and no reference to the card, and where one of its items is of a form outside `[evidence] forms` it takes the card's `exception` word for word;
- the card itself, by its kind: a finding gains the parts in `references` and keeps its evidence and gains each item a part that exists holds and it lacks, the parts in label order and each part's items in its order, so it stands as their composite, its `crosscheck` cleared as an added item clears a part's; a question and a task are blocked on the parts, `blocked_by` holding today's date, the items of an earlier block that no row moved to a part followed by the parts, and the reason ``split into its parts``, an earlier reason kept before it and a semicolon, and a held one returns to its deck as `flow block` returns it, a question's `checked` set to today; an idea, a goal and a direction are written only by the parts' references, the idea's `consumed_by` gaining them;
- each `in` row: the link leaves the card for the parts its `to` names, staying on the card too where `"whole"` is among them; `references` and `serves` lose the card and gain the parts, a block's `on` likewise, and `answered_by` becomes the one part named;
- a dated note on the card, ``DAY — split: into ID (Title) and ID (Title).``, then one sentence a part that took links, ``To ID: the references of X, Y; the serves of Z.``, one a part that exists and gave the composite any item, ``Gained from ID: `form:target`, `form:target`.``, and one for those kept, ``Kept on ID: the references of X.``

It prints `created ID — Title  (path)` for each new part, `changed ID (…) — Title` for the card, then one line, ``split ID into N part(s): M link(s) moved, K kept on it, R record(s) changed``, then the index line; no notice of referrers follows, every referrer being a row of the plan.
Under `--json` the keys `split`, `parts`, `moved`, `kept` and `changed` carry the card, its parts, the two counts and the records written.
A write that adds a markdownlint violation reverts the whole split, as it reverts a mint; there is no undo command, a split being applied before the freeze's commit, and git holds the tree before it.
A referrer's `crosscheck` stays, a reference being no part of a claim.

The command closes nothing.
The card stays open under its parts; when they are closed its block no longer holds, and it is closed by its own act: a question answered by a finding that composes the parts' answers where they are several (`flow finding … --compose … --answers Q`), a task made with a resolution, an idea consumed.

## The notice

A transition that changes a record's state, or parks, unparks, blocks or unblocks it, prints under that record's `changed` line the records that refer to it by any link — `references`, `answered_by`, `serves`, `consumed_by` or an item of `blocked_by.on` — each on a line of its own with its state: `task-0002 (open) — Write up the table`, under `refers to it, may need a follow-up:`; the parts of the project's documents whose labels name the record follow, each as `papers/alpha.md:42 (a document's part)`.
Under `--json` it is the list `notices`, `[{"id": "question-0003", "refers": [{"id": "task-0002", "state": "open"}]}]`, empty where there is none, with a key `parts`, `[{"path", "line"}]`, where a part names the record.
A removed record is left out, and so is one the same command minted or changed; a closed one is listed, since a removed finding reaches closed work.
A mint changes no state and prints none for the record it mints; a finding's evidence replaced or retired prints none.
A finding's mint prints a note of its own, one line a question after the mint's own lines, where a task or a finding it names with `--ref` itself references an open question, a parked one included, that the new finding neither references nor answers: `note: task-0002 references question-0003 (the title), which this finding does not: flow ref finding-0009 +question-0003 if it bears on it`; one hop and no walk, no record changed, under `--json` the list `notes`, `[{"ref", "question", "title"}]`.
The link `consumed_by` is read only where a card ended badly or came back, so an idea is named for a card it produced only when a question is closed wrong, removed or reopened, a task aborted or removed, or a finding removed; a question answered or impossible, a task done, a park, an unpark, a block, an unblock, a draw and a return name no idea, and `flow consume IDEA` prints no notice.
It is printed by the command that makes the change and nowhere else: `flow state --check`, `flow touched` and `flow check` repeat none of it, and `flow show ID` lists what refers to a record for whoever looks again.
It refuses nothing, fails nothing, warns of nothing afterwards and asks for no reference to be removed: what to do with an open task whose question closed, or with the work that rested on a finding removed as false, is the session's to decide by hand.

## The files it keeps

The records live under the directory `flow.toml` binds (`records/` by default), one subdirectory per kind and an archive for the closed tasks; [Flow cards](flow-cards.md) specifies them.
Three files stand beside them, and the directory of [the record of runs](#the-record-of-runs) where `[paths] runs` is bound.

`INDEX.md` is written by `flow index`, and refreshed by every transition, never by hand; `flow check` fails when it differs from a fresh render.
Its sections, in order: the counts by kind and state, a finding's by the forms its evidence carries; `Due`, where an open task has a due date, soonest first; `Next (ranked)`, each item by its title, a question with what it serves, a `waits:` line for each parking or block it carries, `parked since DATE — …` or `blocked on X, Y, since DATE — …` and, on a held card, `held by` its holder; `Hand`, one subsection per owner with the cards held, each with its kind or its tags, its drawn date and its references, then the owner's deck, the cards that are theirs and in no hand, each with what it waits on; `Goals`, where a goal is open, each by its title with the open questions serving it; `Directions`, the open ones with their dates and the open questions serving each; `Ready`, the open tasks in no hand by size, with their tags, their references, their deck where it is an owner's and their waits; `Open questions`, those neither parked nor blocked, by their checked date; `Parked or blocked questions`; `Tasks all closed, not read since`, the open questions the check's warning names, by the same rule; `Recent findings`, the newest `[index] recent_findings` of them, in the order of their value, each with its forms and, where it is judged, its level; `Settled, do not re-open`, the wrong and impossible questions and those tagged `do-not-reopen`; and `Heap`, the open ideas in the common deck, the oldest listed, each closing its bracket with `fresh` where it produced nothing or `produced N` for the cards its `consumed_by` lists, and its count line saying how many of them are fresh.
A removed record, a finding among them, is in no list and no count; `flow find --state removed` lists it, and `flow find --id ID` opens it.
The index never reads the day, so it is the same render until a record changes: a block's item that is a record settled is left out of its wait, and a question none of whose items is left stands under `Open questions`, while a date and words are listed as written; `flow state` names a due date or a block's date that has passed, `flow check` warns of a due date, and `draw` and `flow find --blocked` read the day.

`INBOX.md` at the project root, or the file `[paths] inbox` names, is where the person leaves items between sessions and a freeze leaves one directive for the next; `flow init` writes it as a title and a comment.
No check reads it: the next session's `/research:whatsnext` proposes what to make of each item and removes the ones it acted on.

The log is bound by `[paths] log` and is not a record: its entries are level-2 headings `## YYYY-MM-DD — headline`, newest first, each opening with a State paragraph labelled `**State.**` or `**State (…).**`, written by `flow log add FILE` and archived by month by `flow log archive`; a freeze's entry closes with the Freeze paragraph, `**Freeze.** DAY.`, which `flow log add FILE --freeze` adds and `flow state` reports the newest day of; an entry and a note are dated the day they are written, a session that crosses midnight dating its entry by the day of its freeze; an entry says in one sentence what the session's own approach to a card was, formed before it read what earlier work left, and which approach it took, and an entry of a session that worked no card, as a migration or a checkup may, says none; it carries a paragraph labelled `**Decided alone.**` of what the agent decided without the person, `nothing` where it decided nothing, so that a reversal costs the person one word; a session that lands one thing after another adds an entry at each landing, several on one day, and rewrites none, the newest entry's State paragraph and headline being the present ones; and it carries one line naming the model and the plugin's version the session ran on, the version being at the end of `flow state`'s first line; the [flow](../../plugins/research/skills/flow/SKILL.md) skill says the rest.

Directions are records, not a file: `flow directions` renders the open ones as the owner's list, `- **Name** (date, id) — the words`, from their titles and bodies; a question's `serves` names one by its id.

`flow state` prints, first, one line of the project's parameters read from `flow.toml`, `flow.toml: title ≤ 100 characters, summary ≤ 500; values low, medium, high; evidence forms formal, statistical, …; hands agent 2, human 0 (0 = no limit)` (ending, where the script knows its version, with `; flow script vX.Y.Z`; under `--json` the key `parameters`, with the key `script_version` beside it, `{"title_max", "summary_max", "values", "forms", "hand"}`; not on the pages after the first, nor under `--check`), then, every line with its file and line, the inbox (one line saying so where it holds no item), the index's `Due` (within `[index] due_within` days where that is bound, with a line counting the later ones the index lists), `Goals`, `Directions` (the open ones, one line each with its id and title, and none of the questions serving each, the ranked list carrying each question's `serves`; a section absent where there are none) and `Next (ranked)` sections, then each owner's hand in full with its cards' drawn dates and ages, each owner's deck with every card's standing and the common deck as a count, its ranked cards being on the list above (computed from the records, since the index never reads the day), a line for each due date that has passed and each date a block waits on that has, naming what a block on several still waits on where it holds on the rest, and the log's top entry; the index is what a session reads next.
After the parameters it prints the day of the newest Freeze paragraph, or says the log holds none, and, where the tree holds uncommitted paths, one line `git: N uncommitted path(s), M of them record(s)`, adding that they came after the freeze where the log's top entry is a frozen one: a session that ended frozen leaves a clean tree, so such a line at a session's start means an earlier session left work behind, which the session reads (`git status`, `flow touched`) before it begins.
`flow artifacts` lists every repository path the records refer to — a probe, a result, a document, by an evidence item, a body link or a `source` that is a path of the tree — with the records naming each and `MISSING` where it is not in the tree: the artifacts index, generated from the records as `INDEX.md` is, with no register to keep consistent.
`flow artifacts --uncited PATH` lists, for one Markdown document of the tree (a [LaTeX one](#a-document-in-latex) is not read), the places in it that no finding's evidence anchors to: each heading (by its anchor), each numbered statement (one of `[evidence] statement_words` then a number opening a line, after optional `**` or `#` marks) and each table row whose first cell matches `[evidence] row_id`.
A place is cited by an evidence item of a standing finding, of a form the flow resolves itself (`stated`, `statistical` or `reference`), whose target is `PATH#anchor` and resolves to that place; a heading is cited too when a place in its section, up to the next heading of the same or a higher level, is cited, and a heading that opens a numbered statement is one place, of kind `statement`.
It prints one line a place not cited, `PATH:LINE: heading|statement|row — its text`, cut at 100 characters, in the file's order, then `N place(s) of PATH no finding cites; M cited; K finding(s) cite the file with no anchor`, a finding citing `PATH` with no anchor citing no place.
It is a view and exits 0; a path that is not a Markdown file of the tree is refused; `--json` carries `path`, `uncited` (each `{"line", "kind", "anchor", "text"}`), `cited` and `unanchored`, the findings citing the file with no anchor.
A landing mints a finding for each result of the artifact that passes the kinds' test, not the headline alone and whether or not a record names it yet, and says in the task's resolution which results it left without one and what the task built, changed or chose; this view lists what no finding cites.
A place whose line is a part of a document `[documents] globs` names, labelled with a live record (a standing finding, an open question), counts as cited, and `flow artifacts` lists such a document with the records its labels name, `"via": "label"`.

### Documents compiled from findings

A document of the project states results the records already hold as findings, and never the reverse: a result is minted as a finding, with its evidence, before a document states it.
A document that states a finding is never that finding's evidence: a finding does not cite its own words.
A part of a document says which record it states by a label, a comment in the document's source that no output renders, in Markdown `<!-- finding-0090 -->` and in [LaTeX](#a-document-in-latex) `% finding-0090`, holding exactly one record id, a finding's or a question's, the id as the project's `flow.toml` shapes ids; any other comment is no label.
A label stands outside a code fence and the front matter, alone on a line directly under the line it labels, with no blank line between, the form for a numbered statement under its heading line, or closing a line, after its text, the form for a list item or a table row.
The part a label names is that one line.
A table row is tied by the label closing its line, and no tie is inferred from declarations the row and a finding share.
One label names one record and a part that states several findings names their composite; several parts, in one document or in several, may name the same record.
The kit stores nothing in the finding and gives a part no id of its own: where a record is stated is calculated from the documents.
The level of proof is the project's `[evidence] forms` with the exceptions counted, the same for every finding but those that carry one, and a document sets none of its own.

The binding is the table `[documents]` of `flow.toml`, written commented by `flow init`: `globs` names the documents read, `must` the regular expressions a line is a part that must name a finding by, searched on each line of the scanned documents outside code fences, `strict` whether `flow check` fails such a part with no label.
With `globs` unset or empty nothing is read and `flow check` and `flow parts` say nothing of documents.
A `must` pattern that is no regular expression, a glob that is absolute or climbs out of the tree, a value of the wrong type and another key are refused when `flow.toml` is read, naming them.
`flow check` reports the codes D1 to D5 of the table below, each naming the document, the line and the record where there is one, and its coverage line says how many documents it read.

`flow parts [PATH…]` lists the labelled parts of the scanned documents, or of the given ones, each of which must be one of the globs' files: one line a part, `PATH:LINE: ID (title) — the part's line`, cut at 100 characters, in the file's order; then each part that must name a finding and has no label, `PATH:LINE: no label — the line`; then the failures; then one line a document, `PATH: N of M held part(s) labelled, K other part(s) naming a record`, and `parts: N labelled naming a finding, Q naming an open question, U held part(s) with no label, F failure(s)`.
Its last line says what it does not look at: whether a part's text is its record's claim, and whether unlabelled text states a result.
`--missing` prints the parts with no label alone; `--strict` exits 1 where there is one, whatever `strict` says in `flow.toml`, and without it the exit is 1 for a D1 to D4 problem alone.
With no globs it prints `no documents bound: [documents] globs in flow.toml` and exits 0.
`--json` carries `documents` (each `{"path", "held", "labelled", "other"}`), `parts` (each `{"path", "line", "id", "text", "must"}`), `missing` (each `{"path", "line", "text"}`) and `problems`.

Where a record is stated is read back from the labels: `flow show ID` prints a block `stated in:` after the links, one line a part, `PATH:LINE — the part's line`, and under `--json` the key `stated_in`; `flow find --refers PATH` lists the records a label in the document names beside those naming the path; `flow artifacts` and `flow artifacts --uncited PATH` count the labels as above; and the notice of a state change lists the parts naming the record, `PATH:LINE (a document's part)`, beside the records that refer to it.

### A document in LaTeX

A document whose name ends `.tex` is read as LaTeX and any other as Markdown, with no setting, so a project may have both; the records, the cards and the log stay Markdown.
This table is what the `flow` and `library` commands read of such a document.

| | Read in a LaTeX document | Not read |
| --- | --- | --- |
| evidence | `stated:paper.tex#LABEL`, and `reference:` or `statistical:` likewise, where the document has `\label{LABEL}`; a refusal names the nearest label | the number of a section, a statement or an equation, which the typesetter writes: the label is cited; `flow artifacts --uncited` |
| labels of records | `% finding-0012`, a comment of its own, alone on the line under the part or closing its line; a `[documents] must` pattern matches the line, as `^\\begin\{theorem\}` | a label inside a longer comment |
| reference entries of [the library](library.md) | the `.bib` entries the document cites, by `\cite`, `\citet`, `\citep*`, `\autocite`, `\parencite`, `\nocite` and their like; the `.bib` found by `\bibliography` or `\addbibresource`, so the globs take the file that names it too | the `\bibitem` lines of a `thebibliography`, whose keys are counted and not checked; `library claims` and `library citecheck` |
| the source | each file of the globs, on its own | comments; `verbatim`, `lstlisting`, `minted` and `comment` environments; `\iffalse`; what follows `\end{document}`; what a macro of `\newcommand` stands for; `\input` and `\include`, which are not followed |

## `flow.toml`

`flow init --log WORKLOG.md` writes the bindings file at the project root, with the bindings filled in and the optional ones commented; `[card]` holds the two limits of a card's title and summary, in characters, and the levels of a card's value, in rising order, and `[read]` the budget, in characters, that `flow state`, `flow show` and `flow about` print before they cut (14000 where unset, 2000 the least); it is the schema, with every binding explained where it stands, and the kit's tests hold this page to what `init` writes.
It writes two hands: `agent`, the agent's across its sessions, with a limit of four, and `owner`, the person's, with none (0 is unlimited); `--owner` names others.
It writes the five evidence forms the kit ships in `[evidence] forms`; the project keeps the ones it accepts and adds its own words, and an item of a form not listed is refused.
It writes the same five in `[evidence] offered`, the forms the setup puts to the person: it records what was put and accepts nothing, `forms` alone deciding what a finding may rest on; `flow check` fails an entry that is no form the flow knows, and nothing else reads the list but `flow forms`.
The project's instructions name the log, the registry, the gates that cover the records, the archive rule and what each evidence form means for the project; the skill names no project path itself.
It writes `[kit] release`, the release the setup last brought the project to, at the running plugin's version, and `--force` keeps the one the file holds; the verify step of [`/research:migrate`](migrate.md) moves it, on the person's word, once every step up to the installed release is taken, and the page shows it as `vX.Y.Z`.
A value that is no `vN.N.N` is refused when `flow.toml` is read.
A value of the wrong type is refused with its key.

```toml
# flow.toml — the flow's bindings for THIS project.  Every path is relative to this file's
# directory.  The `flow` skill reads it; the project's own instructions name the log, the
# gates and the rest.

[paths]
records = "records"                 # one file per record: ideas/ tasks/ questions/ findings/ goals/ directions/ archive/
index = "records/INDEX.md"          # generated by `flow index`; `flow check` fails on drift
archive = "records/archive"         # closed tasks move here at their closing transition
inbox = "INBOX.md"                 # the person's inbox: dropped between sessions, read at the next one's start
ranks = "records/RANKS.md"          # the ranked list, first to last, one card a line; written by `flow rank` and the closings
runs = "records/runs"               # the record of runs, one line a run in a file a month; written by `flow run add` and by a finding's mint
log = "WORKLOG.md"                 # the dated log whose top entry `flow state` prints
log_archive = "WORKLOG-archive"   # `flow log archive` moves the old entries here verbatim, one file per month
# reflow_module = "scripts/reflow.py"   # exports reflow_text(text): one sentence per line; built-in otherwise
# markdownlint_config = ".markdownlint.jsonc"  # a NEW violation after a write reverts it

# [reflow]
# abbreviations = ["Phys", "Rev"]   # words the built-in reflow never splits after, as spelled, without the last full stop: a journal's names, the project's own; unused where reflow_module is bound

[prefixes]
idea = "idea"
question = "question"
task = "task"
finding = "finding"
goal = "goal"
direction = "direction"
id_width = 4

[hand]
# The cards an owner's hand may hold at once, ideas, questions and tasks alike, 0 = unlimited: two hands,
# the agent's (across sessions; a subagent works on it) and the person's.  `common` names the common deck, no hand's name.
agent = 4
owner = 0

[card]
title_max = 100     # the longest a card's title may be, in characters: it says what the card is; a mint or a set over it is refused
summary_max = 500   # the longest a card's summary may be: one paragraph that explains it; a mint or a set over it is refused
values = ["low", "medium", "high"]   # the levels of an idea's, a question's and a task's value, in rising order; a word outside is refused

[read]
budget = 14000      # the characters a read prints before it cuts: `flow state`, `flow show`, `flow about`, `flow find` in pages; `flow balance` lists a card whose statement is over it

# Roles: each names a tier and an effort, and `[tiers]` is the only place a model is named;
# a role left unbound is dispatched as the harness has it.
# [roles.prover]
# tier = "default"      # a word of [tiers.HARNESS]
# effort = "medium"     # the word the harness's dispatch takes, passed as written
# outcomes = ["landed", "walled", "refuted", "withdrawn"]   # a role of the project's own lists its outcomes here; the kit's roles have theirs
# [tiers.claude-code]
# strong = "opus"       # tier = the model's name as that harness's dispatch takes it
# default = "sonnet"
# light = "haiku"

[question]
sizes = ["small", "medium", "large"]

[evidence]
# The forms a finding's evidence takes, each item `form:target`, the finding's trust the forms it carries; `stated`
# may also stand alone, and it holds no ruling.
# The kit ships five: formal (a declaration of the prover's library, machine-checked), statistical (a probe of the
# register, or a committed result by its path), peer-reviewed (a card of the library), stated (a fact that
# cannot be validated, accepted as stated; its target, where it has one, a row, a statement or a heading of a
# document of the project) and reference (any other source, a link).  Keep the ones the project accepts and
# add its own words; the instructions say what each means here.
forms = ["formal", "statistical", "peer-reviewed", "stated", "reference"]
# The forms put to the person where the setup asked which to accept: `flow forms` prints each with whether it is accepted.
# It records what was put and accepts nothing: `forms` alone decides what a finding may rest on.
# Each is a form the flow knows, which `flow check` holds it to.
offered = ["formal", "statistical", "peer-reviewed", "stated", "reference"]
# What a document's anchor names beside a heading (`doc.md#its-anchor`): a numbered statement, one of these
# words then its number (`doc.md#Theorem 2.1`, `doc.md#§4.2`), and a table row, whose first cell matches
# row_id (`doc.md#FV-1`).  Unset, the words and the id shown.
# statement_words = ["Theorem", "Proposition", "Lemma", "Corollary", "Definition", "Remark", "Fact", "Conjecture", "Example"]
# row_id = "[A-Z]{2,3}-[A-Za-z0-9]+"
# A probes register: a Markdown table whose first column names each self-asserting script.
# probes = "probes/README.md"
# A form whose targets another tool owns is asked of that tool: one request on its standard input holds every item
# of the form, one answer on its standard output says each resolves or why not (the flow's page names the
# protocol).  Unset, `formal` is asked of the formal plugin installed beside the research one, else `formal` on PATH,
# either only where a formal.toml stands at the root; `formal = []` asks none.  Another prover's, or a form of the
# project's own, binds the whole command here, run at the project root.
# [evidence.resolvers]
# formal = ["formal", "resolve", "--protocol"]

[library]
# The reference library, when the project has one: the command that answers `keys`.  Unset, the
# flow asks the library skill installed beside the flow skill, else `library` on PATH, either only
# where a library.toml stands at the root; `command = []` asks none.
# command = ["library"]

[documents]
# The documents compiled from the records: a part of one names the finding it states, or an open question,
# by a label in its source, `<!-- finding-0012 -->` (LaTeX: `% finding-0012`), alone on the line under the part or closing its line.
# globs = ["papers/*.md"]     # the documents read, from the project root; unset, none, and the labels are not checked
# must = ['^\*\*(Theorem|Proposition|Lemma|Corollary) \d+(\.\d+)*']   # regular expressions: a line one of them
#                                                                    # matches is a part that must name a finding
# strict = false              # true: `flow check` fails a `must` part with no label; false, `flow parts` reports it

[index]
recent_findings = 10
oldest_ideas = 5
# due_within = 14   # `flow state` lists the tasks due within this many days, and every passed date; unset, all

[kit]
# The research-kit release the setup last brought this project to: written by `flow init`, moved by the
# verify step of `/research:migrate` once every step up to the installed release is taken.  A flow
# script older than it refuses to write, the project having been brought further on another machine.
release = "vX.Y.Z"
```

### Evidence resolvers

An evidence item is `form:target`, or the bare word `stated`, which needs no target.
The bare item is accepted where a `stated:…` item is and resolves against nothing; `stated` is the only form that may stand alone, and a finding still carries one item or more.
`flow check` counts the bare items in its closing line where there are any (`, 2 stated items with no reference`; under `--json` the key `coverage.stated_bare`), and `flow balance` on its `stated` line.
The flow resolves what it owns: a path of the tree, a document's anchor, a URL's shape, a probe of the register, a card of the library.
A form whose targets another tool owns is asked of that tool, as the library is asked `keys` and never read: `formal` evidence is asked of the `formal` plugin, and the flow reads no manifest.
It runs the form's resolver once with every item of that form on the standard input, one JSON object, and reads back one on the standard output:

```json
{"protocol": 1, "form": "formal", "items": ["Lib/Foo.lean#lemma_L", "Lib/Foo.lean"]}
{"protocol": 1, "items": {"Lib/Foo.lean#lemma_L": {"ok": true}, "Lib/Foo.lean": {"ok": false, "why": "module Lib.Foo is not in the manifest"}}}
```

Each item is the target as written after `form:`, and the answer holds one key of `items` for each target asked: `{"ok": true}`, `{"ok": false, "why": "…"}` or `{"unchecked": "…"}`, with exit 0 whenever the resolver answered, whatever the items say.
An answer in another protocol than the flow's own (the number `RESOLVER_PROTOCOL`, both scripts carrying it) leaves every item unchecked, with that reason, and is no problem.
A resolver that does not answer (a nonzero exit, the limit of 60 seconds passed, no JSON object, a target asked and not answered) leaves its items unchecked at a mint, as the library does, and `flow check` reports one problem, V6 with no record, `the resolver for formal did not answer: …`.

The `formal` resolver is found in this order, the last two only where a `formal.toml` stands at the root:

1. the binding `[evidence.resolvers] formal = […]`, the whole command as a list of strings (one string is one word), run as written at the project root; `formal = []` asks none;
2. the `formal` plugin installed beside the research one, its `skills/land/scripts/formal.py` run as `formal resolve --protocol`: next to the research plugin's directory in a checkout, in the directory of the same version beside it in Claude Code's cache, or in the `land` skill's directory beside the `flow` skill where the skills were installed flat;
3. `formal` on PATH, where the package installs it beside `flow`, which is the hooks' environment.

With none found, `formal` evidence is reported unchecked, as `peer-reviewed` is with no library, and the coverage line says which route answered or why none did.
Another prover, or a form of the project's own, binds a command that speaks the protocol under its form's word, any form but `statistical`, `peer-reviewed`, `stated` and `reference`, which the flow resolves itself.
The targets of a bound form are the resolver's, so the flow reads no path out of them (`flow artifacts` and `flow find --refers` name none) and holds the item to `form:target` and `[evidence] forms` alone.

### The release a project was brought to

`[kit] release` is a committed fact of the project, so a script on any machine reads the same answer.
The flow's script reads its own release from the `SKILL.md` beside it, or from the package the remote hooks install; a copy of the script alone has none and refuses nothing on the marker.
Where the marker is newer than the script, the project was migrated on another machine or checkout and this plugin, or this hook's pinned tag, is behind: every write (a transition, `flow init --force`, `flow doctor --fix`, `flow log add`, `flow index`) is refused and `flow check` reports the mismatch as a problem (exit 1), each naming both releases and the commands that move the plugin, `claude plugin marketplace update research-kit`, `claude plugin update research@research-kit --scope project` and a restart, or, for remote hooks, the kit's `rev` set by hand (`prek autoupdate` or `pre-commit autoupdate` moves every repository's `rev` in the file); the reads answer, with a warning on the standard error first.
The hooks' `rev` is committed, so a checkout gets the tag the migrating commit moved it to.
Where the marker is older than the script, nothing refuses: `flow state` prints one line first, `the setup was last brought to vX; this is vY: run /research:migrate before the records are committed, since a hook pinned at the older release can refuse what this one writes`, and `flow check` says nothing.
A `flow.toml` without the line, written before v0.7.0, is a thing for `flow doctor`'s hand, never mechanical, since the machine does not know which release the project stood at.

## The check

Every check exits 0 when clean, 1 when it found problems, each printed with its place, and 2 when it could not run: no bindings file at the root, or one that does not parse.
The 2 is its own code so that a hook or a CI job never reads "did not run" as "clean".
`flow check --staged` outside a git repository is refused with exit 2 as well, and `flow reflow --check` given a path that is not there; `flow state --check` exits 1 when a part fails, else 2 when a part could not be decided, else 0; `flow doctor` exits 1 when it names anything.
Each check ends with coverage lines saying what it looked at and what it did not — which route answered for each form asked of a resolver, whether the library answered — so a green says what it did not look at; on a failure, `flow check` adds a line naming the command that reproduces it, for a session where no skill is loaded.
`flow.py --selftest` plants one defect per code and fails when a code it can report is planted nowhere, and the kit's tests hold the table below to the script.

### `flow check`

`flow check --staged` is the same check on what a commit will hold, the git index.
It makes a temporary checkout of the index (`git checkout-index -a` into a directory of its own, from the repository's top level), runs the check with the project's counterpart in it as the root, prints what the check prints with the paths shown as the project's own, exits with the check's code, and removes the directory however it ends; without the flag the check reads the working tree exactly as before.
A tracked path is read from the index only, and a path git ignores, a kept copy or a build's output an evidence line names, is read from the working tree, since the index holds none; a file that is neither tracked nor ignored is no part of the commit and is not found.
A path marked with `git add -N` is in the index and in no commit, so `--staged` leaves it out, whether or not the working tree still holds it, and after the check's output names on the standard error the marked paths under the project's root, three at most and the others counted; the exit code is the check's, and the path is checked once it is added.
The hooks' entry is `flow check --staged`, because the runner sets aside the unstaged changes to tracked files and leaves the untracked ones, so a plain check in a hook reads a tree that never existed: a card minted and ranked first but not yet added, or a closed task's file moved to the archive and not staged, failed a commit of something else.
A commit that stages some of a transition's files and not the rest fails, as the commit would be inconsistent.
`library check --staged` is the library's, on [The library](library.md#the-check).

| Code | What it says |
| --- | --- |
| V0 | a record file cannot be read: no front matter, a value outside the subset the tool writes, a byte that is not UTF-8, or an id another file carries; a file named for a record that reads at another path is named a stray beside that record; the check reads the rest of the tree without it |
| V1 | the record's type is not one of the six, it has no id, or its id does not match its filename or its type's prefix |
| V2 | `references` or `consumed_by` names an id that does not exist, `answered_by` names a record that is not a finding, or `serves` one that is not a goal or a direction, or is one value instead of a list |
| V3 | a field is missing or unknown, a field of an older model among them (`flow doctor` says what it reads now), or a state (a task's `ready` or `active` among them), a size, a value, an owner or an origin is not a legal value, or a `crosscheck` holds no `by` or no `date` |
| V6 | an entry of `[evidence] offered` is no form the flow knows (no record named), a finding has no evidence, an evidence item has no form (the bare word `stated` is an item) or a form `[evidence] forms` does not list where the finding carries no `exception`, does not resolve by its form's shape (a document's anchor among them: a row, a numbered statement or a heading; a path outside the tree, absolute or climbing above the root by `..`, never resolves), appears twice, or is of a form a resolver answers for and the resolver did not answer (once, with no record named: `the resolver for formal did not answer: …`) |
| V9 | a held card (`drawn` set) has no owner or no `started` date, or carries a parking or a block, whether or not the block holds; a closed card carries an owner or a drawn date; or an owner holds more cards than its hand limit, the three kinds counting alike |
| V11 | the index is missing or stale — run `flow index`; or in another version's form, its records unchanged — run `flow index` once after an upgrade |
| V12 | an open question has no last-checked date |
| V14 | the ranks file names a record that does not exist, a closed card (an idea included), a card that is no idea, question or task, or a card twice, or holds a line that is no item |
| V15 | a parking or a block not on an open question or an open task, or without its date and reason, or a block without what it waits on, or with it as one value instead of a list |
| V17 | a removed, aborted or wrong record, a removed finding, a reached or given-up goal or a closed direction has no dated reason in `closed`, or a record of another state carries one, a done task alone excepted: it carries `closed` with its date and no reason, and a done task without the date fails with a message naming `flow doctor`; an idea's `consumed_by` is a single id instead of a list, names a record that does not name the idea in `references`, or lacks a record that does, whatever the idea's state; or a consumed idea lists no card |
| V18 | an answered or impossible question does not name in `answered_by` the one finding that settles it (it names a task or a record that is not a finding, or none, which only a legacy question may), `answered_by` is a list instead of one value, or a question of another state carries one |
| V19 | a body is not one sentence per line |
| V20 | a date — `created`, `checked`, `drawn`, `started`, or that of a `parked`, `blocked_by`, `closed` or `crosscheck` — is not an ISO date or is in the future, or a task's `due` is not an ISO date (it may lie ahead) |
| V21 | a record is not in its type's directory (a finding under a shard directory of an older model among them), a closed task is not in the archive, or an open one is |
| V23 | a record cites a library key the library does not hold, or an extract its card does not carry; or the library did not answer |
| V24 | a live record's body links a repository path that is not in the tree, or one outside it, absolute or climbing above the root by `..` (a Markdown link's target, root-relative; a URL, a bare anchor and a path in backticks are prose) |
| V25 | a question in the state `answered` names in `answered_by` a finding that was removed; the message carries the two commands, `flow reopen Q --reason R` and `flow remove Q --reason R`, and the question is reopened, answered again with a finding that stands, or, where it never was a question, removed with that reason |
| V26 | a line of the record of runs is no JSON object, lacks a key or holds an unknown one, or a value of the wrong kind; its `date` is no day, lies in the future or is of another month than its file; its role is neither the kit's nor bound; an id of `for`, `produced` or a verdict that no record carries (a removed record is a record still); an outcome outside its role's; a verdict's word outside the four; a `second-reader` line with no verdict; a `source` outside the three, or `none` with a model or an effort; each named by its file and line |
| D1 | a label in a document `[documents] globs` names, `<!-- ID -->` or in LaTeX `% ID`, names no record of the project, a removed record, or a record that is neither a finding nor a question |
| D2 | a label names a finding that is not standing, or a question that is not open |
| D3 | a label is misplaced: alone on its line with a blank line above it, under another label alone on its line, or with nothing above it; or a part carries two labels |
| D4 | a part that matches a `[documents] must` pattern carries a label that names a question and not a finding |
| D5 | a part that matches a `[documents] must` pattern carries no label, reported only where `[documents] strict` is `true` |

The codes are names, not a sequence: V4, V5, V7, V8, V10, V13, V16 and V22 are unassigned; the D codes are the documents', each problem naming the document and the line (`line N:` opens its message) and the record where there is one.
No link has a cycle rule, an open task may reference a closed question, a question may serve a closed goal or direction, and a removed finding's evidence is not resolved: the notice names who refers to a record whose state changes, and the rest is the session's, with one exception: a question a removed finding answered is a problem of the check (V25), and `flow remove` of a finding that answers one prints that question and the two commands, `flow reopen Q --reason R` and `flow remove Q --reason R`, and refuses nothing (`--json` carries the key `orphaned`, each item with both commands).
The check fails a finding with an item of a form outside `[evidence] forms` and no exception, V6, and passes one the exception covers; it warns on an exception whose finding holds accepted forms alone, and counts the exceptions in its closing line where there are any, `evidence forms …, 3 exceptions`, so that a pass hides none.
Warnings do not fail the check: an open question, not parked and not held, whose tasks, those that reference it and those it references, are all closed and which was not read since, its `checked` being absent or earlier than the day the latest of those tasks closed (a read on that day counts as a read; a task closes on its `closed` date, which every closed task carries), and the warning says to answer it, mint a task, park it, or run `flow checked ID`; a question worked as it stands, which is held, is not named; a task whose due date has passed; a closed or removed record whose body links a path that is gone; a finding with a `badge-` tag that no dated note of its body names (a badge is a claim the agent awards with the tag and a dated note holding its evidence, `badge-novel`, `badge-open-problem` and `badge-first` being the skill's, a project adding its own under the prefix); and evidence reported unchecked because no resolver, register or library is found for its form, because a resolver answered in a protocol the flow does not read, or because its form is the project's own and its target no path.

A declaration resolves when it exists in the manifests, whatever its row's kind, a private declaration's included: the flow's claim is existence, and the [`formal`](../formal/land.md) plugin's resolver answers it.
Whether a document may cite it is another claim, the [`formal`](../formal/land.md) plugin's gates' at the document row and the citation, and a finding resting on a private declaration is one no document row can cite.

### `flow state --check`

`flow state --check` checks what a machine can see of a freeze, and prints one line per failure, each with its file:

- the log's top entry is not dated today, and the tree has changed since the commit of the newest committed entry, another's commit on a shared repository included;
- the log's top entry is dated today and holds no Freeze paragraph, the line saying what to add; this part reads the log alone, with no git;
- a record changed since that commit, and no line the log gained since that commit names its id, in an entry added or in the committed entry extended: the entry the commit holds describes a record as it stood then, so a record it names and that changed since is asked for again;
- where the record of runs is bound, a subagent of this session, `CLAUDE_CODE_SESSION_ID`'s, has stopped and has no line there; with no spool for the session, or no such variable, this part decides nothing and fails nothing.

An entry names an id by writing it out, or by a range of the same prefix and digit width, `finding-0015…0035` (an en dash or three dots for the ellipsis, written with no spaces around it), which names every id of that prefix from 0015 to 0035; a range whose second number is smaller than the first, such as `finding-0035…0015`, names only the first id, which is written out.
A ranking changes no record, the ranked list being a file of its own, so the entry names no card for its place on the list.
Against a commit made before the ranked list had a file of its own, a record whose only change is its rank, or the loss of that field — the front matter's other fields and their order, and the body, as the commit has them — is not a change the entry must name: one `flow rank T 7 --insert` renumbered every ranked record below the one inserted, and the migration deleted the field, and the session did not work on those.
A ranking is no read: `flow rank --set` writes an order and refreshes no `checked` date, while `flow rank ID N`, a judgment about that one record, refreshes a question's, and `flow checked ID …` records a read, so a question the session reviewed is named.
`flow touched` leaves such a record, against such an older commit, out of its list and out of `--ids`, prints it on one line at the end (`re-ranked only: id, id, …`), and under `--json` lists the ids as `reranked_only`.
Where more than twenty records are re-ranked only, the line is a count, `re-ranked only: N card(s), the ids under --json`, as `flow show` counts back-references above twenty.

It prints each hand's held cards first, as lines for the State paragraph, each with its drawn date and its age in days, and fails on none, since each hand continues its own work; an inbox holding items fails nothing either, since the next session reads it.
Where no git remote is configured it prints a note and fails nothing: the freeze's commit has no backup beyond this clone; under `--json` the key `remote` is `true`, `false`, or `null` without git.
Before its last line it prints, as a checklist, the steps that are the session's own and that it cannot see: the conversation's inventory item by item, the sweep by meaning over the documents the session's records touch, the agent's memory checked, and the gates by exit code; the freeze's report answers each, and under `--json` they are the list `session_steps`.
Its last line says what it checked; a part it could not decide — no log bound, no git, no committed entry — is named on a line of its own and is not counted as passed: with no failure, the check exits 2.
Under `--json` each failure is a problem of code `STATE`, and the hands are a list of their own.

### `flow doctor`

`flow doctor` prints one line per thing an older model wrote, with what it reads now.
Of v0.16's model: a card's `rank` field, the class `rank-file` (the ranks moved into the ranks file in the order they gave, open cards only, ordered by the number and then by id, and the field deleted from every record that holds it, `rank: null` included; where the ranks file holds items already, it wins and the fields are only deleted).
Of v0.9's model: a record's `summary`, which was its title, with no `title` (the field renamed `title`, its words unchanged, and `summary: null` added, the explanation the project writes by hand) and an idea, a question or a task with no `value` (`value: null` added, the level the agent judges at its next `whatsnext`).
Of any model: an idea with `consumed_by: null` (`[]` written, the empty form of a list field), the class `consumed-null`.
Of v0.11.5's model: a done task with no `closed` day, archived or not (`closed: {date: DAY}` written, DAY the date of the task's first `resolution:` note in the form `flow make` writes; a done task with no such note is a line for the hand, which says to set the day from the file's history).
Of v0.8.0's model: a task's state `ready` or `active` (now `open`; the standing is calculated), an active task's and a drawn idea's `started` (their `drawn` date, the day the present hold began; both stay held in their owner's hand), a closed task's `drawn` (moved to `started`, `drawn` cleared) and the fields a card lacks: `started` on an idea, a question and a task, `owner` and `drawn` on a question, each `null`; a ready task had no owner and is in the common deck, and a `started` a record cannot show stays `null`.
Of v0.7.0's model: `derived_from` (now `references`), a question's `parent`, a task's `requires` and a finding's `depends_on` (each value added to `references` where it is not there, the field dropped), a question's `direction` (added to `serves`, which becomes a list), `blocked` (now `blocked_by`; an item of words holding a date stays words, and `flow doctor` and `flow doctor --fix` print a line for each such record, with or without `--all`, saying a date waited on is an item written alone), a question's or a goal's `criterion`, a task's `dod`, a goal's `horizon`, `why_now` and `first_move` (the words appended to the body as a dated line, `DATE — criterion (moved from the field): …`, in that order, a null or an empty one dropped with no line), a question's `kind` (the tag `conjecture` where it was that), a task's `rider` (the tag `rider` where it was true), a finding with no `state` (`standing`) or `closed` (`null`), and an idea's `consumed_by` lacking the records that name it in `references` (read from the references as the fix leaves them, so the older fields folded in are counted, and the missing ones appended in the ids' order).
Of the models before it: a record's `abandoned` field (now `closed`) or state (now `removed`, or `aborted` for a task that was drawn), `decomposed` (now `open`), `kill` (the body's words, as `criterion`), a task or several findings in a question's `answered_by`, `answered_by` written as a list (now one value), `consumed_by` written as one id (now a list), a task's or a finding's `question` field (it goes, and the question is added to `references` where it is not there, unless the question names that finding as its answer), a task's `kind` (a tag now), a finding's `status` (it goes, the forms of its evidence standing for it; a refuted one gains the tag `refuted`) and `paper` (it goes; the document is a reference `flow find --refers PATH` groups by), an evidence item with no form (the prefix read off its shape: `formal:` for a declaration, `statistical:` for a probe, `stated:` for a statement or row), a `statistical` or `reference` item whose document anchor is no row, numbered statement or heading's anchor (checked as a `stated` item's is since v0.5.0; the line names the nearest heading, and the hand rewrites the item), a finding under a shard directory (one `findings/` directory now), a question's `direction` holding a bold name (the id of a direction record, named in `serves`), a task of the `decision` kind or tag that is neither parked nor in an owner's deck, an owner or a drawn date on a ready task, an owner `[hand]` does not list on a task or an idea, a field the record lacks; the directions file and `[paths] directions` (directions are records, `flow direction NAME --body FILE` for each bullet, which it lists), the `[task]` section's `kinds`, `default_kind`, `decision_kinds`, `decision_owners` and `question_optional_kinds`, the `[finding]` section, a missing `[evidence] forms`, the three manifest bindings `[evidence] manifest`, `manifest_roots` and `manifest_extension` (the manifests are `formal.toml`'s alone, and the lines are deleted by hand), a third hand, the directions file's `## Inbox` section, a missing inbox, and a missing `[kit] release`.
The lines are of two classes: the mechanical ones, whose line states the exact edit (a field the record lacks, a word renamed, a state read into this model's, a link folded into `references` or `serves`, an idea's `consumed_by` given the records that name it, a field's words moved to the body, a kind or a rider made a tag, a finding given its state, `status` and `paper` deleted, an evidence item prefixed by its shape, a finding moved out of a shard, a closed task moved into the archive, a done task given its `closed` day, `answered_by` and `consumed_by` between a list and one value, an idea's `consumed_by: null` written `[]`, a direction's name rewritten to its record's id once that record exists, an owner cleared on a ready or a closed record, a task's state read as `open`, a `started` written from `drawn`, a `summary` that was a title renamed `title`, the inbox created, a card's `rank` moved into the ranks file), and the judgment ones (a task or several findings in `answered_by`, an entry of an idea's `consumed_by` whose record does not name the idea, to be removed or the idea named in that record with `flow ref`, a decision task (passed to the person's deck with `flow pass`, or removed), the directions file's bullets, a third hand, an owner on a held record, the bindings, `[kit] release` among them).
After them it prints the notes, which never fail: each key `flow init` writes now, set or commented, that the project's `flow.toml` has neither set nor commented, as an earlier init wrote it — `[paths] log_archive`, `[evidence] statement_words` and `[evidence] row_id` for a file of v0.5.0 — with the default the template carries and the command that reads it; a project declines a key by keeping it commented in its table of `flow.toml`, as `flow init` writes it, and the note does not come again; under `--json` they are the list `notes`, and the setup probe relays their count.
After those it notes, failing nothing, each name in `flow.toml` the flow does not read and which so binds nothing: a table (`[role.prover]` for `[roles.prover]`), a key above the first table, and a table under `[evidence]` other than `[evidence.resolvers]`, with the nearest table the flow reads where one is near; a table a project keeps there for itself may stay, and `--json` carries them as the list `unknown`.
Two notes follow, each one line with a count, that never fail either, `--all` listing the records under each and `--json` carrying them as the list `card_notes`: the live records, open or a standing finding, whose title is over `[card] title_max`, and the live ideas, questions, tasks and findings with no summary; both read a record of the older model as `--fix` leaves it, and the project writes the shorter titles and the missing summaries by hand.
`flow doctor` prints the judgment lines one per record and the mechanical classes as one line each with a count (`--all` lists each edit); `flow doctor --fix` writes every mechanical edit in place — each record's edits together, its front matter re-ordered to the schema, no lint, and the reflow only on a body a field's words were appended to — refreshes the index, and prints one line, the count of mechanical edits written and of records changed, then what it fixed by class and what is left to the hand; where it wrote an edit it also adds one dated entry at the top of the log, carrying the previous entry's State paragraph forward unchanged (so `flow state` still shows the State a cold session trusts), saying in a line of its own what it fixed, and naming each class and the records it was written on, the ids in ranges where they run, so that `flow state --check` and `flow touched --unnamed` read those records as named (the entry is the session's own of that day, which the session extends with what every entry carries, and a setup renames its heading), and where it wrote nothing it adds none; it exits 1 while anything is left, 0 otherwise, and a second run after the hand's part settles what the first could not (a direction's name, once its record exists).
`flow doctor` also notes `[evidence] offered` where the key is absent and where it lacks a form of `forms`, which the person accepted; `flow doctor --fix` writes the key, after `forms` and with the comment `flow init` writes, with every form the flow knows, or adds the forms of `forms` the key lacks and no other, so that a shipped or bound form in neither list is left for the person to be asked.
It writes the file in place, its other bytes kept, leaves a key commented out as a decline, and adds no log entry for it; a second run changes nothing.
Where it cannot write the key (it stands over several lines, or `[evidence]` has no `forms` line) it says so and what to add by hand.
No migration logic exists for the judgment classes: each is settled by hand from its line, then `flow check` runs; the one hand-write of a field a command owns is a migrated question's `answered_by`, once its finding is minted.
Nothing refuses on a tree not yet fixed: after an upgrade `flow doctor --fix` runs first, then the hand's part and `flow check`, and only then any mint; `flow state` prints its line where `[kit] release` is behind, and `flow check` fails V3 on each field of an older model until then.
Under `--json` the judgment lines are problems of code `DOCTOR`, the mechanical ones `mechanical` with their `class`, the counts `summary`, and what `--fix` wrote `fixed` (the counts by class) and `written` (`edits`, `records` and `classes`), `log` the log's path where an entry was added.

### `flow reflow`

`flow reflow --check PATH…` prints each line, as file and line, that the reflow would change, and under it the lines it would become.
The generated index, the file `flow.toml` binds as the index, is not prose under the one-sentence rule, since a row of it holds a block's reason on one line: `--check` and `--write` leave it out where it is among the targets, a directory's among them, and say so in one line, and named alone it is refused with that reason, exit 2.
`flow reflow --write TARGET…` rewrites each target, a file's path or a record's id, one sentence per line by that reflow, leaving a record's front matter as it is, and prints each file it changed.
Markdownlint runs after the rewrite as on any write: a file that fails is put back as it was and refused with the lint's line, the command exits 1, and the other targets of the run stay rewritten.
`flow reflow --as DEST DRAFT` prints each line of the draft that the reflow would change and each markdownlint violation the draft adds appended to DEST, never one DEST had already.
`--under HEADING` checks the draft as standing at the end of DEST's section of that heading instead, just before the next heading of its level or a higher one, which is where a reference entry goes in a document where something follows its references.
The heading is given by its words without `#` marks, matched exactly, and headings inside a code fence or an HTML comment are not counted; marks given, no such heading, a heading that occurs twice and `--under` without `--as` are refused, exit 2.
In a document `library.toml`'s `[entries] documents` names, `--check`, `--write` and `--as` leave every line under its `[entries] heading` (`References` where it is unbound) as written, up to the next heading of the first two levels or a rule, since the library reads an entry from one line; `--as` reads the draft where it will stand, appended to DEST or at the end of the section `--under` names, so an entry for a DEST that ends in its references, or for the section of its references, is left, and a draft's own heading counts.
The library's heading is a `##` line and a rule ends what stands under it, so under a heading written with an underline, or after a rule, an entry is split.
DEST is a file or a record's id of the project: one outside the project, or in a directory that cannot be written, is refused with a message, exit 2.
A DEST that names a minted record is linted as appended to that record, and one named for a record not minted yet as a body under its front matter; any other file that is not there stands for the draft alone, linted with MD041 off, since a record's `title:` front matter, which serves as its heading, is not in the draft.
Under `--json` they are problems of code `REFLOW` and `MARKDOWNLINT`; the last line says which reflow ran and whether markdownlint did.
The built-in reflow leaves a sentence unsplit after the common scholarly abbreviations (`cf.`, `e.g.`, `i.e.`, `et al.`, `Prop.`, `Thm.`, `Fig.` and their like) and after a locator before a number (`p. 12`, `pp. 3–4`, `vol. 54`, `no. 7`, `eq. 3`, `ch. 2`, `sec. 4`, `fig. 1`) but splits after a single capital, as in `Theorem A. Then it holds.`, and a project that wants another splitter binds its own reflow module.
A project lists its own abbreviations, a journal's names for one, under `[reflow] abbreviations` in `flow.toml`, each as spelled and without its last full stop, and the built-in reflow never splits after one; the library reads the same key of `library.toml`.
A bound module keeps a short bold label that opens a paragraph with the sentence after it, as the built-in reflow does for a label of at most four words, and the Freeze paragraph is read either way: `**Freeze.** 2026-03-02.` on one line, or the label alone on its line and the day opening the next.
An italic label at a line's start, after a list marker too, stays with its sentence as well, as `*Proof.*` and `*(i) The bound.*` do: at most four words and a parenthetical, before or after them.

## The hook that asks for the skill

The skill's text is where the closing forms, the order of a transition and the commands' flags are in one place, and a session that never loads it learns them by being refused.
Claude Code has no way for a skill to name a skill it needs, so the `research` plugin ships a hook, `hooks/hooks.json` over `hooks/skill_hook.py`, one Python file on the standard library, that asks for it:

- A Skill call that loads `research:flow` (or `flow`), and a typed `/research:flow`, write a marker file under the plugin's data directory, `${CLAUDE_PLUGIN_DATA}`, named from the session's id and, in a subagent, the agent's id as well.
- A Bash call that runs the flow script (`python3 PATH/flow.py …`, with an environment assignment, `uv run`, `timeout` or an interpreter's option before it, the script run by its own name, a `bash -c` over one, or the `flow` console script) in a project whose `flow.toml` stands at or above the working directory, and that finds no marker, is denied once, with the reason "nothing of this command ran, the other commands chained with the flow command among them: load the `flow` skill (research:flow), then run it again", and the refusal is recorded.
- The session's, or the subagent's, next flow command passes, loaded or not, so one refusal at most and a command taken for a flow command by mistake locks nobody out.
A flow command that only asks for help, `-h` or `--help` among its arguments, is not refused, so `python3 PATH/flow.py evidence --help` runs before the skill is loaded.
Nor are three reads an upgrade runs, `flow check`, `flow doctor` without `--fix` and `flow init --print-instructions`, each passing with no marker and spending no refusal; every other command, the other reads included, asks for the skill.
The same file asks for the `library` skill in the same way, each tool's marker and refusal kept apart; [the library's page](library.md#the-hook-that-asks-for-the-skill) says how.
The hook reads the command's text, so a script named through a shell variable is not seen; nothing is built for that case.
A command that only names the script, in quotes (a commit message of several lines among them), in a comment or in a here-document, is not a flow command.
Anything the hook cannot read, a missing data directory included, passes it with no output, and a pass prints nothing; markers older than a few days are removed when a new one is written.

It is Claude Code's alone: another agent that installs the plugin runs no hook, and loses nothing but the reminder.
The `whatsnext` and `freeze` skills still open by loading `flow` where it is not loaded.

## Words

- **record** — one Markdown file with YAML front matter and a prose body, of one of six kinds; the records, not the chat, are the memory between sessions.
- **idea** — a thought not yet formed, the early stage of anything, which may become any other card, several of them, or a decision of the project's outside the research, and may stay an idea; held to no one thing, though a card is better small, so an idea that holds several things is split where that makes sense; drawn into a hand and worked, it produces cards, goals and directions among them, that reference it and are listed in its `consumed_by`, until it is consumed, fully processed, or removed.
- **task** — work that is big or must outlive the turn, which one owner finishes within its size, its body saying what done means; it references what it is connected to — a question, an idea, another task — or stands alone, and stands across the main axis, its closing never a question's; a task serves a goal only through the question it references; its tags say what it is, `research` and `upkeep` the usual ones, `rider` one riding the next hand-over; it may carry a due date and a post-done instruction; closed — done, aborted or removed — it moves to the archive.
- **question** — what the project has to answer to move the research, its body saying what counts as an answer; a conjecture is one tagged `conjecture`; it may serve goals and directions; it closes answered, wrong, impossible or removed, and is reopened by `flow reopen`; one whose parts each carry weight alone is split, and one whose cases together are its answer, every case of a census or member of a finite list, stays open, blocked on a question minted for each case still undecided, the findings on the decided cases referenced from it, and its body is never narrowed to the decided cases so that a finding can answer it.
- **finding** — a result of the research, a claim that is true or false and names its conditions and whose evidence a machine resolves where its form allows, each item `form:target` or the bare `stated`; the forms it carries are its trust, evidence is added, and an item whose file is gone is replaced or retired with a dated note in the body; it stands until it is removed, most often as wrongly created.
- **title** — a record's field that says what the card is, in a line of at most `[card] title_max` characters, never empty; it is what a list, the index and a refusal print for the record, and what a link names it by.
- **summary** — a record's field that explains the card, one paragraph of at most `[card] summary_max` characters, or `null`: what the record states, asks or does, in which setting, and what it is for; an idea, a question, a task and a finding are minted with one, a goal and a direction may have none.
- **value** — a card's field, an idea's, a question's or a task's, that says how much the card is worth to the project: one of `[card] values` in rising order, or `null` while nobody has judged it; the agent judges it at the mint and changes it when the person says so or the work shows otherwise, and it moves no rank by itself.
- **goal** — a destination the owner commits to, its title the outcome and its body what reached means and how far out it lies, formed by the owner alone, served by questions, reached or given up; it implies its own direction.
- **direction** — the way the research moves, the owner's dated statement of what interests them, a record its name the title and the words the body; a lean on the next moves, never a gate and never an order; it may produce goals along the way, and is dropped by the owner.
- **references** — the general link, on every kind: a list of the records a record came from, rests on or is about, in any state, a removed one included; it obliges nothing, and `flow ref` changes it.
- **answered_by, blocked_by, serves, consumed_by** — the four links with a rule: the finding that settles a question; what a question or a task waits on; the goals and directions a question serves; the cards that name an idea in `references`, written with the reference.
- **mint** — the one way a record comes to be, one per kind, each the kind's name: `idea`, `question`, `task`, `finding`, `goal`, `direction`.
- **transition** — a command that writes the records: the mints, `draw`, `return`, `pass`, `make`, `abort`, `answer`, `impossible`, `wrong`, `reopen`, `remove`, `consume`, `evidence`, `reach`, `giveup`, `drop`, `park`, `unpark`, `block`, `unblock`, `rank`, `checked`, `set`, `ref`, `serves`, `tag`, `note`; every field of the front matter is written by its command, and `tags` alone also by hand.
- **draw, refill, return, pass, make, abort** — a ready card is drawn into an owner's hand, from the common deck or the owner's own, or with `--refill` a hand is filled by rank from the top of the list to its limit; a held card is returned into its owner's deck, or passed, held or not, into another deck with a note; a task is made (done, with its resolution) held or not, and a started task aborted (with its dated reason), held or not.
- **answered, wrong, impossible** — a question settled by the one finding that answers it; shown stated incorrectly, with a reason; shown unanswerable by a finding; wrong and impossible ones are listed under "Settled, do not re-open".
- **reopen** — a closed question back to open, its answer and its closing cleared, a dated note keeping what it was; refused on a question tagged `do-not-reopen`.
- **remove** — an open idea, a question open or closed, an open task never started or a standing finding removed with a dated reason in `closed`, most often one wrongly created; a question that was closed keeps what it was in a dated note, its answer cleared; its card is kept, opened by its id, and in no list or count of the index.
- **run** — one run of a model: a session, or a subagent of one.
- **role** — what a run was for, which says what outcomes its line may carry, and what `[roles]` binds a tier and an effort to for its dispatch.
- **tier** — a project's word for a class of model, which `[tiers]` maps to a model's name for each harness.
- **spool** — the file on this machine in which the hook keeps what the harness stated of one session.
- **the notice** — the line a transition prints under a record whose state it changed, or that it parked, unparked, blocked or unblocked, naming the records that refer to it; it refuses nothing.
- **park, block** — an open question or an open task set aside by decision, with a date, a reason and revival triggers where known, or waiting on a task, a question, a date written alone or words; both may hold at once, the rank stays, and the lists mark the wait; never for lacking a route.
- **blocked** — calculated, never marked: a record is blocked while an item of its block holds, a record until it is settled, a date until that day, words until removed by hand.
- **card, deck, hand** — an idea, a question and a task are cards, and live in decks and hands, where a finding, a goal and a direction are held by nobody; a card's `owner` is its deck, an owner's name or `null` for the common deck (`common` in the commands), and its `drawn` the hand, the date of the present hold; a new card lands in the common deck unless minted `--for` an owner, and a card that leaves a hand stays in its owner's deck.
- **standing** — a live card's `held`, `parked`, `blocked` or `ready`, calculated and never stored; a card both parked and blocked reads `parked, blocked`, a held card carries no wait, and an idea is only held or ready; printed by `flow show`, `flow find` and `flow state`.
- **started** — the date of a card's first draw, written by that draw and kept through a return, a pass and the closing.
- **place** — where a card is, in words, calculated by `flow find --json` and `flow show --json` and never stored: `agent, 3 days` for a held card, `agent's deck` or `common deck` for a live card in no hand, `discard pile` or `graveyard` for a closed one, `null` for a record that is no card.
- **lines** — the `{"label", "text"}` pairs a record's `--json` carries for what its card says beside its summary (`waits`, `parked`, `due`, `for`, `serves`, `answered by`, `answers`, `evidence`, `fresh` or `produced`, `served by`), each only where it holds something, in finished words, a record named by its title.
- **zone** — one place of the table `flow table` lays out: an owner's hand, the goals, the directions, an owner's deck, the common deck, the discard pile or the graveyard, each with its count, its note, its room where a hand has a limit, the `flow find` flags that list the whole of it and the cards on top of it.
- **pile** — where a closed card is, read from its state: the discard pile holds a task done, an idea consumed, a question answered or impossible; the graveyard any card removed, a task aborted and a question wrong; `flow find --pile` lists one.
- **session** — the work between a first `flow state` and a `/research:freeze`, dedicated to the agent's hand: it works the held cards that are its own work one by one until each is closed or walled, then freezes, reports and stops, a card handed to another session staying held and not worked here; every card minted on the way goes to a deck and not to the hand, a question may be answered with no task, and a design round on a question is the held question itself, its record a dated note on it, a round on no question being a task tagged `design`.
- **hand, hand limit** — what an owner holds, the cards drawn into it of the three kinds, and how many at once `flow.toml`'s `[hand]` allows; the agent's spans its sessions, and the person's is the other; a task handed to a prover's session stays held in the agent's hand, and the handoff's log entry says it is with the prover, the question it came from blocked on it in its deck.
- **owner** — a name in `[hand]`: `agent` and `owner`, the person, by default, and the deck a card is in; the skills write those two, and the names a project's `[hand]` sets are what the commands take.
- **the ranked list, the next list** — the cards named in the ranks file, in order, a place among them and no more, listed in `INDEX.md`: the schedule of the work, the agent's hand filled from its top, refreshed by `/research:whatsnext` when the person asks, when the agent recommends it and the person agrees, or when it is empty, why each stands where it does said in the log's entry.
- **due date, after** — a task's date, which never moves a rank: the index lists the open tasks that have one under `Due`, `flow state` names one that has passed and `flow check` warns on it; and the words that follow a task's completion, printed by `make` and `abort` for the agent to follow.
- **tag** — a free word on a record, no vocabulary validated; `flow tags` reports every one in use with its records and the untagged.
- **artifact** — a repository path a record refers to, a paper, a dataset, a probe, a figure, by an evidence item or a Markdown link in its body; `flow artifacts` lists them with the records naming each, and the check fails a live record whose path is gone; no record, no register, a stale artifact being a task.
- **the inbox** — `INBOX.md`, where the person leaves items between sessions and a freeze leaves one directive; the next session reads it first, and no rule empties it at a freeze.
- **the log** — dated entries, newest first, each opening with a State paragraph; the top one is what a cold session trusts; `flow log add` writes one at the top, `flow log archive` moves the old ones to one file per month.
- **the freeze** — a session's end: what a machine can see of it, `flow state --check` decides — the log's date and the records it names — and the rest is the session's, `/research:freeze`.
- **the registry** — the one place the project's deliverables and their order are stated; the ranked list orders the work, the registry the products.
- **evidence, form, trust** — a finding's evidence items, each `form:target` or the bare `stated`; the form one of the words `[evidence] forms` lists — the kit ships `formal` (a declaration or a module of the prover's library, asked of the resolver), `statistical` (a probe or a committed result), `peer-reviewed` (a card of the library), `stated` (a row, a numbered statement or a heading of a document of the project; a fact that cannot be validated, accepted as stated) and `reference` (any other source) — and the project adds its own; the set of forms a finding carries is its trust, words with no rank, and a finding resting on `stated` alone is the trust to raise where it can be; an item of a form the list lacks is the finding's by an exception alone.
- **declaration manifest** — a text file a prover's build regenerates, one `Module.Path name` line per declaration, in the [`formal`](../formal/land.md) plugin's grammar; the flow never reads it, and the plugin's resolver answers `formal` items from it, whose claim is existence, not citability.
- **resolver** — the command that answers for the evidence items of one form, as `formal resolve --protocol` does for `formal`; it speaks the protocol under [Evidence resolvers](#evidence-resolvers), and the flow asks it once for every item of its form.
- **probe** — a self-asserting script, exiting non-zero when its own checks fail, listed in the project's probes register; a `statistical` item.
- **badge** — a tag with the prefix `badge-` on a finding, awarded by the agent with no approval asked together with a dated note of the body that holds its evidence and names the tag; it moves no order and sets no value, and `flow find --tag badge-novel` lists those awarded; `flow check` warns where no dated note names the tag.
- **do-not-reopen** — a tag on a question the index lists under "Settled, do not re-open", so a settled matter is seen before it is asked again; `flow reopen` refuses it, and the agent asks the person.
- **legacy** — the `origin` of a record imported from before the flow, the one record written by hand; an answered legacy question may name no finding.
- **text gates** — the project's own checks on prose, such as a linter or a one-sentence-per-line rule, run on a draft before a body or a row is written.
- **clone test** — a session is frozen when a clone of the repository on another computer could continue from it; the agent's memory, the scratchpad and a running subagent do not travel.
- **annex** — an optional directory for the artifacts a recorded claim depends on that no other container owns.
- **coverage line** — the last line of a check, saying which route answered for each form asked of a resolver, so a green says what it did not look at (also `library`).
