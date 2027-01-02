---
name: freeze
description: Freeze a session so a cold one can continue it — save what the work needs that the conversation alone holds, check the records with `flow state --check`, sweep what the session made stale, have a fresh reader check the findings it minted, run the gates and commit, then report item by item. Use as `/research:freeze`, and before a session ends that changed the records or the documents. Ranks nothing; the next list is the `whatsnext` skill's. When the person says 'freeze', 'save the session' or 'park the session', they mean this skill — call it every time, even if it ran earlier in the session, and take every step.
license: Apache-2.0
compatibility: The `flow` skill beside this one, whose script it runs; git for the check, the commit and the push.
metadata:
  version: "0.20.2"
  requires: flow
---

# The freeze

A session is frozen when a clone of the repository on another computer could continue from it: could a cold session, reading only the inbox, the ranked list and the log's top State paragraph, go on without asking?
That clone test rules out whatever does not travel: the agent's memory, the scratchpad, an untracked store, a subagent still running, a local tool's state.
A freeze is a request of its own: when the person says 'freeze', 'save the session' or 'park the session', they mean this skill, called every time, even if it ran earlier in the session, with every step taken; a request ending "… and freeze" is two requests, the work and then this skill.
The one rule is to save what is important for the work, anything useful the session found and did not record.
`flow …` below is the `flow` skill's `scripts/flow.py`, run by its path from the project root as that skill says.
Where the `flow` skill is not loaded, load it before the steps: no record is minted without it.

1. **The records say what the session knows.**
   The log's top State paragraph is current and its next action names the card the fresh session takes first, and not the route to take it by nor what to read first; where work happened after the entry, it is extended or a new entry added with `flow log add FILE`.
   The entry closes with the Freeze paragraph, `**Freeze.** DAY.` with the day of the freeze: `flow log add FILE --freeze` adds it at the entry's end where FILE holds none, and an entry extended by hand takes it by hand.
   What else the paragraph holds is the agent's; its commit is the base of the next freeze's report.
   The State paragraph says where the work stands and the next move, and never the gates' result or the push, which are facts about the commit and go in the turn's report, step 7.
   A decision that waits on the person is named there by the task in their deck that holds it (step 2), and never carried as prose alone.
   `flow touched --unnamed` lists the records changed since the newest committed entry that no line the log gained since that commit names, the ids the entry is to name, a record the committed entry named and that changed since among them; `--ids` prints them on one line, and, against a commit made before the ranked list had a file of its own, a record whose only change is its rank, or the loss of that field, is left out, not to be named; a ranking changes no record.
   The entry may write the ids out or name a run of them as a range, `finding-0015…0035` (an en dash or three dots for the ellipsis, written with no spaces around it), which the check reads as every id of that prefix from 0015 to 0035; `touched` lists each id on its own.
   At the month's first freeze, `flow log archive --before DATE` moves the older entries.
2. **Flush what only the context holds.**
   Inventory the conversation turn by turn, the person's messages and the replies both, under the test: if the transcript were deleted now, would anything the person said, or anything the person was told, be lost?
   Each item goes to its home by kind: an idea in the person's words, verbatim and dated (`flow idea`); a decision where the project keeps its decisions, never a card of its own; a reading given in a reply into the body of the record it is about, with its standing; a correction as a dated line in the record; an unanswered question as a question or an idea; a decision that waits on the person, asked with the agent's question tool in the turn and, where it stays open, a task in their deck, `flow task "…" --summary "…" --body FILE --for OWNER`, its title naming the decision, the card that waits blocked on it with `flow block ID --on TASK --reason "…"`; a preference about the process to the agent's memory.
   Then close the lifecycle of everything the session created: a task made or aborted, an idea consumed or left in the heap.
   Then the held cards: for each card the session's hand holds, the log entry says what the session did on it, and one left untouched is returned (`flow return ID --note "…"`) or passed (`flow pass ID --to OWNER --note "…"`) with a note.
   A freeze ranks nothing: a question minted is named unranked, and the list is the `whatsnext` skill's.
   A directive the next session should start from goes to the inbox, one directive, never a summary of the session.
3. **Sweep by meaning.**
   Search the surfaces a reader sees, the documents and the published pages, for the claims this session made stale, by the claims' own words, not only the files the session already touched.
   A stale claim the session may not correct, in a document the project's rules let only the person change, goes to a record — an idea (`flow idea`), or a task where the fix is work (`flow task`, `--ref` the record it is about) — with the place and the proposed edit in its body, and is named in the log entry, never left in the transcript.
4. **A second reader checks what the session minted.**
   The reader is given the findings the session minted, and the standing ones whose title or summary the session changed or whose evidence gained or swapped an item; a change that only retires an item or sets an exception owes no read.
   The session takes them from the checklist's item `the second read` of `flow report freeze`, which names each finding that carries no read and is new since the base, or since it changed its title or its summary or gained an evidence item (ten at most, `--all` each of them), and reads in the finding rows (`--all` where it groups them) what changed in each, a row that reads only a retire or a restated body owing none, the reader being given the title and the summary; `flow find --crosscheck owed` says which findings lack a read.
   The findings `flow find --crosscheck owed` lists from before the session are a backlog, read when the person asks and not at a freeze.
   A finding that a landing had read, or whose words were read before they were applied, and that has not changed since is not read again: a change of its title, summary or evidence clears the read, and `flow find --crosscheck none` lists the findings with none.
   Where there are such findings, a fresh subagent reads them, never a fork of the session.
   It is dispatched with what `flow role second-reader` prints of a model and an effort, passed in the dispatch tool's own parameters, and with neither where the role is not bound.
   It is given each finding's id, title, summary and evidence items and nothing of the producer's reasoning, with these rules:
   - open each evidence item at its place and read it whole; read no record, log or design note of the project;
   - the bare item `stated` names no place: a finding that carries no other item gets `could not check`, with that reason;
   - list every checkable assertion the title and the summary make: each number, each "every", "exactly", "at most", "no other", each named member or non-member;
   - for each assertion, say where the evidence asserts it, with the line; a value a script prints and does not assert is a reading, as the `method` skill's "Evidence" has it;
   - say where the sentence claims more than the evidence, in range or in kind;
   - give one verdict a finding: supported, overstated with the exact words, not supported, or could not check with the reason; an uncertain case is marked uncertain and no defect is invented;
   - say what was not checked.
   A read is recorded for the words the reader read: a finding it supports takes its crosscheck, one it could not check takes it with the reason in the note, and one it flags takes none.
   A crosscheck is written with `flow crosscheck F --by "WHO" --body FILE`, or `flow crosscheck --from FILE` for the findings of one read, the note saying what the reader opened and what it did not check.
   The session corrects what is flagged at its own size, and the corrected text goes to a fresh reader, in the same freeze where the session can; a finding whose corrected words nobody read stays without a crosscheck, which `flow find --crosscheck none` lists and the report's checklist names.
   Where the words were read before they were applied, the `set` rows and the `crosscheck` row are rows of one `flow batch` file, in that order.
   Where the project keeps the record of runs, each read is recorded with its verdicts (`flow run add AGENT --role second-reader --verdict …`), and each rewriting with who wrote it (`flow run add AGENT --role writer --for F…`, with no agent for the session's own), so that the record says at which model and effort the words were written and read.
   A verdict is `F:VERDICT`, one of `supported`, `overstated`, `not-supported` and `could-not-check` a finding, with `:changed` after it where the title or the summary was changed on it.
   A finding flagged a second time is not reworded a third time the same way: `flow run list --reads` gives its attempts where the project keeps the record of runs, the session says in the log entry what the cause was, and acts on the cause towards a finding that says what its evidence says, the claim cut to what the reader found asserted, the finding split, the assertion added to the probe, or the clause removed.
   Where it cannot tell the cause, the finding goes to the person, as a task in their deck.
   The log entry gives the run's counts by round, the texts read and those flagged, with the models and efforts `flow run list --reads` prints where the record is kept.
   Where the findings are more than about thirty, a reader takes a part of them, grouped by evidence file, and the readers run at once.
   A disagreement it cannot settle goes to the person as a decision does, a task in their deck (step 2).
   An agent with no subagent says in the freeze's report that the step was not taken, and the findings stay owed.
   The read costs by the size of the evidence and not the length of the claim, some tens of thousands of tokens for a finding resting on a script and several times that for one resting on cited works.
5. **The checks and the gates, by exit code.**
   `flow state --check` decides what a machine can see: the log's top entry dated today where the tree changed since the newest committed entry, that entry holding the Freeze paragraph where it is dated today, and every record changed since the newest committed entry named by a line the log gained since that commit, in an entry added or the committed one extended, a range of ids read and a ranking, which changes no record, naming no card; it prints each held card with its drawn date and its age in days, for the State paragraph, and fails on none.
   It exits 1 on a failure, 2 where a part could not be decided, never read as clean; `flow check` and the project's other checks run beside it.
   Where the project keeps the record of runs, it fails on a subagent of the session that has no line there: `flow run pending` lists them, each takes its role with `flow run add`, and `flow run add --rest --role other` records those that had no role of the kit's or the project's.
   A prover the session dispatched that is still out, or stopped and not landed, is recorded first, `flow run add AGENT --role prover --for TASK` with no `--outcome`, which its landing adds, and never by `--rest --role other`; the dispatch gave the id of one still out.
   The entry's model line counts these runs, so after the last of them is recorded it is replaced by what `flow run line` then prints, and `flow log add` notes an entry that carries an older one.
   Where no git remote is configured it prints a note and fails nothing.
   It also prints the steps that are the session's own as a checklist — the conversation's inventory item by item, the sweep by meaning, the agent's memory checked, the gates by exit code — which the report answers.
   In the report's checklist the script itself answers a fifth item where a base was compared, the second read, naming the findings new or reworded since the base that carry no read.
   Then run `flow report freeze` before the commit, while the tree still holds the session's changes (run after the commit it compares with that commit, and lists no card): it compares the records with the previous freeze, the commit in which the newest committed Freeze paragraph first appeared (`--since REV` names another base), and prints the report's frame, which step 7 pastes after the push.
   The Freeze paragraph in the tree and in no commit is this freeze's own and is not the base, so a session that committed an entry before its freeze is compared whole.
   The report's `Compared with` line shows which base it took: `the freeze of DATE`, or, where no committed entry holds a Freeze paragraph yet, the commit of the log's newest committed entry, with `no freeze being marked yet`, and a line after it saying that the base is the log's newest committed entry until a Freeze paragraph is committed, which the next freeze writes.
   Without git, or with no committed log entry, it prints the present state and says which comparison it did not make, and refuses nothing.
6. **A commit with named paths, then the push as the backup.**
   The freeze requires the work committed and pushed, so that a session on another computer can go on from it; whether the session committed before it was the agent's choice, and no transition and no ranking commits by itself.
   Before the commit, `git status --porcelain` shows whether the tree holds staged or unstaged changes outside the paths committed, another session's files in a shared tree among them: a plain commit takes what the index holds, another session's staged files among them, and the hook runner stashes the unstaged changes while the hooks run, so an edit written in that window can keep the stash from applying.
   Where there are some, commit from a `git worktree` of the freeze's own, as Install's "Several sessions in one tree" says, so that the commit holds the session's paths alone; the hooks are no reason for it, since they check the index and not the working tree.
   Or say in the turn that the runner is about to stash them.
   Files an earlier session left, one that ended without a freeze and is not running beside this one (`flow state` named them at the start), are this session's to adopt: it reads them, names their records in its entry, says under `Decided alone` that it adopted them, and commits them with its own; the worktree route below is for a neighbour that is still running.
   The flow wrote the session's own edits into the tree, uncommitted, so `git merge --ff-only` from the worktree is refused over them, and the edits travel by copy:
   - `OLD=$(git rev-parse HEAD)` and `WT=../freeze-wt`, then `git worktree add -q --detach "$WT" "$OLD"`, detached since the tree holds the branch;
   - `PATHS` is the list of paths copied and deleted in the worktree, a move's old path among them: each path the session changed is copied there with `cp -p`, the folder made first where it is new, and each path it deleted or moved, what a transition archived among them, is deleted there as `rm -f "${WT:?}/${p:?}"`, the guarded form, where `:?` stops an empty variable from reaching `rm` and which an agent's shell safety check accepts where a plain `rm -f "$WT/$p"` in a loop is refused; `git -C "$WT" add -A -- PATHS` stages them, and `git -C "$WT" status --short` shows what the commit holds, a move as a rename;
   - the commit is made there, `git -C "$WT" commit`, so it holds the session's paths alone;
   - in the tree, `NEW=$(git -C "$WT" rev-parse HEAD)`, `git update-ref refs/heads/BRANCH "$NEW" "$OLD"` and `git reset -q -- PATHS`, the paths listed from the new commit by `git show --name-only --no-renames --format= NEW` (one path to a line, a move's old path and its new path both; without `--no-renames` a move is listed by its new path only, and the old path then stays in the index): the update is refused if another commit moved the branch since `OLD`, and the reset brings the index to the new commit, the files already holding its content;
   - `git status --short -- PATHS` prints nothing, which is the check; another session's changes still show as they did;
   - `git worktree remove "$WT"`.
   Steps 2 to 6 run even on a clean tree: a clean tree says nothing about what the conversation still holds.
   A push stops on a non-fast-forward rather than forcing; where `flow state --check` noted that no remote is configured, no push is tried, and the report's lead line says that the freeze is committed and not backed up.
7. **Report, as the turn's final output.**
   Paste the output of `flow report freeze` from step 5, after the push, each line opening with `AGENT:` replaced by the agent's words, none left in the report.
   The script prints the tables and the lines it can compute exactly and leaves a marked place for each part that is the agent's; a title and a change (`was → now`) are never reworded, a clause may be, and a title is the record's, whole, a card backticked.
   Every section is printed, an empty one as one short line, and the clean checklist items share one line; an item that needs its own words keeps its line.
   The report, in this order:

   1. a lead line, the agent's: frozen, the commit, pushed or not, the tree;
   2. `Cards since the last freeze`, the script's: a table of card, title, change as `was → now` and one clause on what happened, closed cards first, then those still held, then returned, then newly minted, a new finding a row of its own with `new` as its change, and its clause `minted`, which the agent may reword; for any other record the clause is the first sentence of the note the transition wrote, and where the transition wrote none, the agent's, save that a finding that stood at the base then has its kinds of change, joined by commas (`title or summary changed`), where they name one; a closed card whose state did not change has the newest note it gained, else what of its links changed; where more than ten findings that stood at the base changed, or more than ten such cards, the table carries one row a kind of change in place of their rows, and `flow report freeze --all` lists each;
   3. `Files changed outside the records`, the script's: the paths with their lines added and removed, which `Also done` explains where a file is the session's work and no card says so;
   4. `Needs you`, the agent's;
   5. `Also done`, the agent's list of what is no card: what the sweep corrected, a memory note, an archive, a message sent;
   6. `Checklist`, every item `flow state --check` lists for the session, answered by the agent, and after them the script's `the second read`, the findings new or reworded since the base that carry no read, the clean ones on one line: the inventory with where each item went, the sweep with the terms searched and the documents read, the second reader's verdicts or that the step was not taken, the agent's memory checked, and the gates by exit code;
   7. `Next session starts with`, one line, the inbox's directive or the State paragraph's next action, "none" where there is none.

## The agent's memory

The agent's memory is per machine and fails the clone test, so nothing a continuation needs lives there alone.
It holds a fact about the process that no record owns — a trap paid for, a tool's behaviour, a preference of the person, a decision that holds for a while — and never what the repository records, and never a tree-derived figure.
An incident goes to the log, the rule it earned to the skill or the instructions that own it, the agent's own trap to its memory; a lesson that holds for every project moves from the memory into a skill.
