---
name: whatsnext
description: What we do next, for the whole project — review the cards the agent's hand holds, read the inbox and propose what to make of each item, rank the next list under the focus the person gives, refill the agent's hand by rank to its limit, propose additions to the person's hand, and write the log entry. Use as `/research:whatsnext`, optionally with a focus (`/research:whatsnext let's focus on the research tasks`), when the person asks what is next, when the agent recommends it and the person agrees, or when the ranked list is empty. Runs the `flow` skill's commands and decides nothing the person has not. When the person says 'what's next' or 'whatsnext', they mean this skill — call it every time, even if it ran earlier in the session, and take every step.
license: Apache-2.0
compatibility: The `flow` skill beside this one, whose script it runs, and the `method` skill, whose test its steps apply.
metadata:
  version: "0.19.3"
  requires: flow
---

# What is next

The ranked records are the schedule the agent's hand is filled from, and this is how they are filled or refreshed: when the person asks what is next, when the agent recommends it and the person agrees, or when the list is empty; never on a cadence, never as a per-landing triage.
The question is: what do we do next, for the whole project?
`flow …` below is the `flow` skill's `scripts/flow.py`, run by its path from the project root as that skill says.
Where the `flow` skill is not loaded, load it before the steps: no record is minted without it.
Where the `method` skill is not loaded, load it too: steps 1 and 8 apply its test under "Working with the owner", step 3 its part "Evidence", step 4 its rules under "With a prover" (its `references/targets.md`), and a wall its "Changing the target honestly" (its `references/targets.md`).
A focus the person gives with the command, "let's focus on the research tasks", biases the ranking as a direction does and never orders it.
It works no card: a card is read to be ranked, and what an idea holds, a goal, a direction, its open terms, is found out when the idea is worked from a hand, after the refill; no question about what an idea in a deck holds is put to the person here, and nothing is minted from one.

1. **Review the agent's hand.**
   `flow state` prints each hand's held cards with their drawn dates and ages.
   For each card the agent's hand holds, decide with a note: keep it, where its work goes on and the focus does not put it behind; return it, `flow return ID --note "…"`, where nothing is under way on it; pass it, `flow pass ID --to OWNER --note "…"`, where its remaining steps belong to another deck, the person's among them.
   A card waits on the person's decision only where the `method` skill's test under "Working with the owner" leaves the decision theirs: the agent asks with its question tool in the turn, and one still open becomes a task in the person's deck whose title names the decision, `flow task "…" --summary "…" --body FILE --for OWNER`, the card that waits blocked on it (`flow block ID --on TASK --reason "…"`), the task's summary saying why no test of the agent's settles it.
   The note says what was done on the card and why it goes, and the log entry names each card kept, returned or passed, one clause each.
   A task handed to a prover session stays held, since its handoff's landing closes it; the question it came from is blocked on it and stands in its deck, where the refill passes over it until the landing.
   A card whose work landed was closed by its own transition, which cleared its rank and took it out of the hand; one that stalled is returned or passed here, and parked only where it is set down by decision.
2. **Read the inbox.**
   `flow state` prints it first, or one line saying that it is empty, then the open goals and directions, the ranked list, the hands, the decks and the log's top State paragraph.
   For each item the person left, propose what it becomes: an idea, a question or a task minted, its kind named by the item's own word as the `flow` skill's part "What the person says" says, a goal or a direction the person opens (`flow goal`, `flow direction`, minted on their word alone), an act done in the turn, a decision written where the project keeps its decisions, on their word, or nothing, with the reason.
   Make the records the person agrees to, name each item in the log entry, and remove it from the inbox; an item the person has not answered stays.
   A directive a freeze left for this session is the first move, unless the person says otherwise.
3. **Inventory from the CURRENT records, through the CLI.**
   `flow find --ready` for the cards a refill may draw, of the three kinds, `flow find --type question --state open`, `flow find --type idea --state open`, `flow find --parked`, `flow find --blocked`, `flow find --held`, `flow find --deck NAME` for what an owner's deck holds beside the hand; `flow show ID` for one record with its links and back-references; the open goals and directions, `flow find --type goal --state open` and `flow directions`, which the index lists under `Goals`, each with the questions serving it, and `Directions`.
   A task's state is `open` and its standing is calculated, so `flow find --state ready` and `--state active` are refused.
   Never glob or read a record directory.
   Where the planning needs something found out that the records do not hold, the question is minted first, before the act that finds it out, and then goes the usual way, drawn and answered by a finding with its evidence, as the `method` skill's part "Evidence" says: a probe of the machine comes after the question "what are the parameters of this computer?", and its figures are the finding's, never prose in the body of a goal or another record.
   Before ranking a record, open what it points at — the document section, the module, the artifact — since records age.
   Look there and in the card's own body for a wait that stands in the prose alone, a date, an event or another card's outcome, which no block holds: step 7 settles it before the refill.
   The balance is read with the inventory, `flow balance`: a card it lists under its first four headings is read and, where it holds two things, its split is proposed among the session's proposals, by the `flow` skill's "When a card is split", a card that is one thing with a stale statement is restated when it is next held, and a ranking splits nothing.
   Its headings `Findings`, `Rested on most` and `Cards` are read with it and judged here in nothing, and nothing is proposed from them: the `checkup` skill reads them, and it is the person's to call.
   A block is calculated, so one on a record that has settled holds no more and needs no hand; a block on words is unblocked by hand once the words no longer hold (`flow unblock ID --on "…" --note "…"`).
4. **Rank.**
   The cards of the three kinds, an idea beside a question and a task, stand in one list for the whole project, across the decks, the person's cards among them.
   Before the ranking, what the person decided about particular cards is read where the project keeps its decisions, the agent's memory among the places, and in the cards' newest notes: an idea the person postponed is left unranked until what it waits for has come, and the report says which were left and what each waits for; a question or a task they postponed is parked and keeps its rank.
   With no goal and no direction, the cards are worked as the person says; with directions, the moves lean toward them without being bound, since a new direction may come; with a goal, reaching it is the main direction and the moves go there as fast as they can, the questions serving it (`serves`) first among them.
   Never so biased toward a direction or a goal that the rest is not seen: then whole-project value, then a fresh landing's cheap follow-on; a task's due date never moves a rank, but the `Due` list is read first and a passed date is named.
   A finding resting on `stated` evidence alone (`flow find --form stated --only`) whose fact something can check is work waiting, a proof to formalize, a probe to run, a work to cite, and a candidate task; so is an exception (`flow find --exception`) whose note says what would give it evidence.
   A card it ranks that is not judged (`flow find --value none` lists every idea, question, task and finding with no `value`, the closed among them, and `flow find --value none --state open` the live cards, which are the cards to judge and list no finding, a finding being `standing`) is judged first, `flow set ID value V --note "…"` with the level the work shows, as the `flow` skill's "Judging a value and a size" (`references/mints.md`) says.
   The value and, on a question and a task, the size are read when the cards are ordered, the way a due date is; neither moves a rank by itself, and the order stays the agent's judgment under the focus.
   Nothing is ranked down, parked or left off for lacking a route: a card with no known route is ranked, and finding the route is its first round's job.
   A parked or blocked card keeps its rank, and the list shows the wait; a card that waits on the person's decision is blocked on the task in the person's deck that holds the decision, and keeps its rank, and the refill of the agent's hand passes over it.
   Where the project pairs documents with a machine-checked library, the `method` skill's rules under "With a prover" (its `references/targets.md`) order ties among its formal targets.
5. **Write the ranks.**
   A rank is a number alone: `flow rank ID N` for one item, `flow rank ID 1 --insert` to take a rank another record holds, moving that record and the ones below it down by one, or `flow rank --set ID …` for the whole order at once, which clears every other rank, writes an order only, refreshing no question's checked date, and prints each record as `ranked ID (rank N) — Title` or `unranked ID (was N) — Title`.
   Why each item stands where it does, and its first move, or "none yet", go in the log entry for this ranking, one clause each, a pointer by ID and never a restatement.
   A goal or a direction a question serves is given with `flow serves Q +G`, on any open question, ranked or not.
   A list whose ranked records have not changed since its last refresh is left as it is.
   Where the run wrote nothing at all, no rank, no draw, no return or pass, no mint, no note and no inbox item removed, no log entry is written: the report's lead line says that the list stands as the ranking of that refresh's date left it, and the State paragraph is the freeze's to bring up to date where the session goes on.
   Where the run wrote something and the ranks stand, its entry says that the ranks are that refresh's, with its date.
   Draft the entry in a scratch file and pass it through the project's text gates before writing it.
6. **Intake.**
   Park or unpark only for a card set down by decision, with a reason the record carries with a date and a revival, what would bring it back, which a park cannot go without — `flow park ID --reason "…" --revival "…"`, and where the revival is the person's word `--revival "on the owner's word" --tag revival-owner`; `flow unpark ID` — never "no route"; a card waiting on the person's decision is blocked on the task that holds the decision, `flow block ID --on TASK --reason "…"`, and never parked for it.
   A decision the work needs is asked of the person and the card is blocked on the task in their deck; a card parked with the revival `on the owner's word` and the tag `revival-owner` asks nothing and sleeps until the person brings it up.
   Mint newly seen residues, each into a deck and never into the hand: `flow idea "…" --summary "…" --body FILE` for an idea, `flow question "…" --summary "…" --body FILE --ref IDEA` for a question from one (`flow consume IDEA` once the idea is fully processed), or `flow question "…" --summary "…" --body FILE --ref FINDING` from the finding that exposed it — a question of its own, its body saying what counts as an answer, never a line added to the question it came from — and the ones that are plainly the person's or the agent's `--for` that owner.
   Cards minted ahead stand in the decks; where two of them have an obvious order, the later one is blocked on the earlier, `flow block LATER --on EARLIER --reason "…"`, before the refill, which then passes over it, and cards that can be worked in parallel carry no block; a reference between cards says nothing of order.
   Record the read of each question the session opened in step 3 or touched here with `flow checked ID …`, where no `flow rank ID N` refreshed it already; `--set` asserts no read.
   Goals and directions are the person's: one the person names in an inbox item is step 2's, and one an idea holds is put to them while the idea is held and worked, as the `flow` skill's "The mints" (`references/mints.md`) says, and never here; one is minted or closed (`flow goal`, `flow reach`, `flow giveup`, `flow direction`, `flow drop`) only on their word; a goal reached or given up, or a direction dropped, clears nothing on its questions, and the notice it prints names them: each is decided on here, re-ranked, given another goal or direction with `flow serves`, or left.
7. **Refill the agent's hand.**
   Before the refill, `flow draw --refill --owner agent --dry-run` prints the cards it would draw and writes nothing, and each is read whole (`agent` is the agent's name as `[hand]` names it by default, and a project that names its hands otherwise uses its own name here and below).
   One whose remaining steps are the person's, an idea put to them and not answered among them, is passed to their deck, `flow pass ID --to owner --note "…"`.
   A question or a task whose body names something it waits for, a date or an event's words included, is blocked on it, `flow block ID --on X --reason "…"`.
   An idea that waits, which no block holds, loses its rank, `flow rank ID --clear`, the log entry saying what it waits for, since a refill draws no unranked card.
   The dry run is repeated until every card it would draw is the agent's to work now, and a hand this leaves under its limit is right.
   `flow draw --refill --owner agent` draws by rank from the top every ready card of the common deck and the agent's own, ideas, questions and tasks alike, until the hand's limit.
   It prints each card drawn, each ranked card it passed over with why, and the hand as `3 of 4` with the room left; an unranked card is never drawn by it, and a card parked or blocked is unparked or unblocked first only with a reason.
   A card drawn is worked as it stands, a question or an idea included: no task is minted to hold its place.
   A hand left under its limit is explained in the log entry for the ranking, from the lines the command printed: which cards it passed over and why, and the ready cards that stand unranked.
8. **The person's side.**
   Name the person's deck in rank order and what the person's hand holds, both printed by `flow state`.
   Read each card of the person's deck against the `method` skill's test under "Working with the owner" before proposing it: a card a test of the agent's settles is taken back, `flow pass ID --to agent --note "…"`, the note saying the test, named in the log entry and not proposed, and the next refill draws it by rank.
   The take-back is made without asking, a pass being reversible.
   Propose which cards of the deck go into the person's hand with the agent's question tool where it has one and in the turn otherwise, in a form the tool accepts, which refuses a question of one option: with several cards, a multi-select question, a card to an option, and where the deck holds more cards than the tool takes options (at most four) the fewest such questions the tool allows, their sizes as even as the count allows, so that none has one option and no card is left out; with one card, a question of two options, draw it and leave it in the deck; with none, no question.
   A draw into the person's hand, `flow draw ID --owner owner`, is made only on that answer.
   Where the person has said that the session runs without them, no question is asked and no card is drawn into their hand: the report's `Needs you` names the cards that would have been proposed and says that nothing was.

**On a wall**, in the round an item commissions: change whatever reaches the goal — the statement, the definition, the object or the currency — under the `method` skill's "Changing the target honestly" (its `references/targets.md`) invariants, the statement before and after written in the round's record, the question's body and the log entry; a result about the changed statement is never registered as settling the original.

**Output.** Run `flow report whatsnext` at the end, once the ranks, the refill and, where the run wrote something, the log entry are written, and answer with its output: the script prints the tables and the lines it can compute exactly, and leaves a line, or a part of one, opening with `AGENT:` for each part that is the agent's, which the agent replaces with its words, none left in the report.
`--since REV` names the base the statuses are computed against (`HEAD` where it is not given), `--top N` the cards `Next by rank` lists (five where not given); without git the view prints the present state and says which comparison it did not make, and nothing is refused.
The report's `Compared with` line names that base; where it adds that the log holds entries no commit has, an earlier session left its ranking or its work in the tree, and the lead line says so and whose statuses the tables carry, the agent never rewording a status.
A title is the record's, whole, and a card is backticked; every section is printed, an empty one as one short line (`Inbox: empty`, `Needs you: nothing`), and a status or a change is never reworded, only completed where the list says so.
The report, in this order:

1. a lead line, the agent's: what was done, and whether anything is committed;
2. `Agent's hand: N of M`, a table of card, title and status, the status the script's (`drawn now`, or `held since DATE (N days)`) with the rank; under it, printed where cards left the hand since the base, a table of card, title, where it went and why, the why the first sentence of the note the transition wrote; then one line of plan, the agent's, where there is one;
3. `Owner's hand: N held`, the same table; then the owner's deck as a table of card, title and status, the status the script's (`passed now`, `new`, its standing) which the agent completes with what was proposed and what the person answered;
4. `Next by rank`, the script's: the first five cards in no hand, each with its rank, title, standing and change (`new`, `up from 8`, `down from 1`, `unchanged`), then one line counting the rest;
5. `Needs you`, the agent's;
6. `Watching`, a list: the ranked cards that are blocked or parked, each with why, and the due dates, the script's, then what was found and not fixed and what the agent decided alone, the agent's;
7. `Housekeeping`, one line each: the inbox's count and whether the log's top entry was added since the base, the script's, and the checks by exit code (`flow check` and the project's offline gates), the agent's;
8. `Work the hand.`, the script's: the go-word the person types to have the session work the agent's hand.

The skill stops there, a ranking and a refill, and works no card; it commits nothing by itself, when a session commits being the agent's choice, and only the freeze requires the work committed and pushed.
