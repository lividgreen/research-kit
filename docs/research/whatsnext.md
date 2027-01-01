# What is next

`/research:whatsnext` answers what is next: it reviews the cards the agent's hand holds, reads what you left in the inbox, refreshes the ranked list under the focus you give, and refills the agent's hand by rank to its limit.
It is the [`whatsnext`](../../plugins/research/skills/whatsnext/SKILL.md) skill, which runs the [flow](flow.md)'s commands and has no script of its own; with another agent, ask it what is next.
When you say "what's next" or "whatsnext" you mean the skill: it is called every time, even if it ran earlier in the session, and every step is taken. ("What's on the table" asks for a report of what is current and pending, not a re-rank.)
It works no card: it reads a card to rank it, and what an idea holds is found out when the idea is worked from a hand, after the refill, so it asks you nothing about an idea in a deck.
It loads the `flow` skill first where that is not loaded, since no record is minted without it, and the `method` skill too: steps 1 and 8 apply its test under "Working with the owner", step 3 its part "Evidence", step 4 its rules under "With a prover", and a wall its "Changing the target honestly".
This page is what it does, what it reads and writes, and its words.

## What it does

You run it when you ask what is next, when the agent recommends it where your message leaves open what to do and you agree, or when the ranked list is empty; a session itself starts with `flow state` and does what your message asks, and the skill is never run on a cadence.
A focus may follow the command, `/research:whatsnext let's focus on the proofs`, and biases the ranking as a direction does without ordering it.

1. The review: each card the agent's hand holds is kept, returned with a note (`flow return ID --note "…"`) or passed to another deck with one (`flow pass ID --to OWNER --note "…"`), the log entry naming each, and a card waits on your decision only where the `method` skill's test leaves the decision yours, the decision then a task in your deck whose title names it and the card blocked on it; a task handed to a prover session stays held, since its handoff's landing closes it, the question it came from blocked on it and standing in its deck, where the refill passes over it until the landing, and a card that stalled is returned or passed here.
2. The inbox, which `flow state` prints first or says is empty in one line: for each item you left, the agent proposes what it becomes, an idea, a question or a task named by the item's own word, a goal or a direction you open, an act done in the turn, a decision written where the project keeps its decisions, on your word, or nothing, makes the records you agree to, and removes the item; a directive the last freeze left is the first move.
3. The inventory: the ready cards, the open questions and ideas, the parked, blocked and held cards, each deck, the open goals with the questions serving each and the open directions, read through `flow find`, `flow show` and `flow directions`, never by opening the record directories, and where the planning needs something found out that the records do not hold, a question minted first, before the act that finds it out; `flow find --state ready` and `--state active` are refused, a task's state being `open`.
   What a card points at is opened before it is ranked, and a wait that stands in the prose alone, which no block holds, is looked for there and in the card's body.
   The balance is read with it, `flow balance`: a card it lists under its first four headings is read and, where it holds two things, its split is proposed among the session's proposals, by the `flow` skill's "When a card is split", a card that is one thing with a stale statement is restated when it is next held, and a ranking splits nothing.
   Its headings `Findings`, `Rested on most` and `Cards` are judged here in nothing and nothing is proposed from them: the `checkup` skill reads them, and it is yours to call.
4. The ranking: ideas, questions and tasks in one list across the decks, toward a goal where one is set, toward the directions where there are some, never so far that the rest is not seen; the cards it ranks that are not judged get a value first, and a card's value and size are read when the cards are ordered and move no rank by themselves; nothing is ranked down for lacking a route, a parked or blocked card keeps its rank with its wait shown, and a due date never moves a rank.
   Before it, what you decided about particular cards is read where the project keeps its decisions and in the cards' newest notes: an idea you postponed is left unranked until what it waits for has come, and the report says which were left and what each waits for; a question or a task you postponed is parked and keeps its rank.
5. The ranks written with `flow rank`, a number alone, or the whole order at once with `flow rank --set`, which only orders and refreshes no question's checked date; why each item stands where it does and its first move go in the log entry, and the questions the agent opened are recorded as read by `flow checked`.
   A list whose ranked records have not changed since its last refresh is left as it is.
   Where the run wrote nothing at all, no rank, no draw, no return or pass, no mint, no note and no inbox item removed, no log entry is written: the report's lead line says that the list stands as the ranking of that refresh's date left it, and the State paragraph is the freeze's to bring up to date where the session goes on.
   Where the run wrote something and the ranks stand, its entry says that the ranks are that refresh's, with its date.
6. The intake: residues minted as ideas or questions, each into a deck and never into the hand, parks with a dated reason and a revival for a card set down by decision, a card waiting on your decision blocked on the task in your deck that holds the decision, cards minted ahead with an obvious order blocked the later on the earlier before the refill and cards that can be worked in parallel left unblocked, goals and directions left to you, one you name in an inbox item being the inbox step's and one an idea holds being put to you while the idea is worked from a hand, never here, and each minted or closed on your word only, and the questions a goal or a direction you closed named in its notice decided on one by one.
7. The refill, read before it is made: `flow draw --refill --owner agent --dry-run` prints the cards it would draw, and each is read whole; one whose remaining steps are yours is passed to your deck with a note, an idea put to you and not answered among them, a question or a task whose body names something it waits for is blocked on it, and an idea that waits, which no block holds, loses its rank, the log entry saying what it waits for; the dry run is repeated until every card it would draw is the agent's to work now, and a hand this leaves under its limit is right.
   Then `flow draw --refill --owner agent` draws by rank from the top every ready card of the common deck and the agent's own, of the three kinds, until the hand's limit, and prints each card drawn, each ranked card it passed over with why, and the hand as `3 of 4` with the room left; a card is worked as it stands, a question or an idea included, and a hand left under its limit is explained in the log entry from those lines.
8. Your side: your deck named in rank order and read against the `method` skill's test, a card a test of the agent's settles taken back to the agent's deck with a note, without asking, and not proposed; what your hand holds, and the cards the agent proposes for your hand, asked with the agent's question tool where it has one and in the turn otherwise, in a form the tool accepts: with several cards a multi-select question, a card to an option, and where the deck holds more cards than the tool takes options (at most four) the fewest such questions the tool allows, their sizes as even as the count allows, so that none has one option and no card is left out; with one card a question of two options, draw it and leave it in the deck; with none no question; a card is drawn into your hand only on your answer; where you have said that the session runs without you, nothing is asked or drawn and the report's `Needs you` names the cards.

It ends with its report, whose frame the script prints: `flow report whatsnext` computes the tables and the statuses from the records now against the records at a base revision (`HEAD`, or `--since REV`), names that base in a `Compared with` line, and leaves a line opening with `AGENT:` for each part that is the agent's, which the agent replaces with its words.
The skill stops there, a ranking and a refill, and works no card; it commits nothing by itself, when a session commits being the agent's choice, and only the freeze requires the work committed and pushed.

## The report

The script prints a title as the record's, whole, a card backticked, and a status as one of its fixed words: `drawn now`, `held since DATE (N days)`, `new`, `passed now`, and for a card that left the hand `answered`, `done`, `consumed`, `returned`, `passed to owner`, `blocked`, `parked`, or a closing state's own word; a rank change is `new`, `up from 8`, `down from 1` or `unchanged`.
Every section is printed, an empty one as one short line, and `--top N` sets how many cards `Next by rank` lists (five where not given).
Without git the report prints the present state and says which comparison it did not make.
A line under the lead names the commit compared with; where the log holds entries no commit has, from an earlier day or more than one, a sentence says that the statuses include what those sessions changed, an earlier session having left its ranking or its work in the tree, and the agent never rewords a status for it.
The agent's lines are the lead, the plan, the completion of the owner's deck's statuses, `Needs you`, what was found and not fixed, what the agent decided alone, and the checks by exit code.
One report, its titles invented:

```markdown
Reviewed the hand, read the inbox, ranked and refilled; nothing is committed.

**Agent's hand: 2 of 4**

| Card | Title | Status |
| --- | --- | --- |
| `question-0004` | Does every A have the property B? | drawn now, rank 1 |
| `task-0012` | Write up the table of cases | held since 2026-03-02 (3 days), rank 2 |

Left the hand since the base:

| Card | Title | Went | Why |
| --- | --- | --- | --- |
| `task-0010` | Send the note to the list | passed to owner | the send is the owner's |

The plan: the table of cases first, then the survey.

**Owner's hand: 0 held**

Owner's deck:

| Card | Title | Status |
| --- | --- | --- |
| `task-0010` | Send the note to the list | passed now, ready; proposed for the hand, not answered |

**Next by rank**

| Rank | Card | Title | Standing | Change |
| --- | --- | --- | --- | --- |
| 3 | `question-0006` | Is the bound sharp at rank two? | blocked on `question-0004` | unchanged |
| 4 | `task-0010` | Send the note to the list | in owner's deck | unchanged |
| 5 | `task-0016` | Refresh the pins | ready | down from 4 |
| 6 | `task-0018` | Check the lockfile | ready | unchanged |
| 7 | `idea-0003` | Try a smaller grid | ready | new |

9 more ranked cards (8 unchanged, 1 up).

**Needs you:** nothing.

**Watching**

- Ranked, and blocked or parked: `question-0006`, blocked on `question-0004`
- Due: `task-0021` Reply to the reviewer, 2026-03-09 (in 4 days)
- Decided alone: `task-0015` ranked above the upkeep.

**Housekeeping**

- Inbox: empty
- Log entry: added (top entry: 2026-03-05 — the table of cases)
- Checks: `flow check` exit 0

Work the hand.
```

## What it reads and writes

- `INBOX.md` at the project root, or the file `flow.toml`'s `[paths] inbox` names: it reads it, and removes each item it acted on.
- The records, through the flow's transitions only: `idea`, `question`, `task`, `rank`, `serves`, `park`, `unpark`, `block`, `unblock`, `draw`, `return`, `pass`, `checked`; `goal`, `reach`, `giveup`, `direction` and `drop` on your word alone.
- `flow report whatsnext` at the end, which reads the records now and at the base revision and writes nothing.
- The log, one entry through `flow log add` where the run wrote something; the goals and the directions are read, and minted or closed only when you say so.

## Words

- **inbox** — the file where you leave items between sessions and a freeze leaves one directive for the next; no rule empties it at a freeze.
- **focus** — what you ask the session to lean toward, a bias like a direction and never an order.
- **goal, direction** — the records you form and set: a goal is a destination, its body saying what reached means, the stronger pull where one is set; a direction is the way the research moves, a lean on the next moves; a goal or a direction an idea holds is put to you with the agent's question tool while the idea is worked from a hand, and none is minted unasked.
- **hand** — what an owner is working on now, within a limit: the agent's, across its sessions, and yours; a card waits in its owner's deck until a draw puts it in the hand.
- **refill** — `flow draw --refill`: the hand filled by rank from the top of the list, every ready card of the common deck and the owner's own, until its limit.
