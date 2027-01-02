# The record of runs

This file holds `flow run` and `flow role`, and a session opens it when it dispatches a subagent for a role, records what a subagent did, writes its log entry's model line, or meets the freeze check's failure on a run.

## The record

`[paths] runs` in `flow.toml` binds a directory; `flow init` writes it, `records/runs` by default, and a project without the key keeps no record.
It holds one file a month, `YYYY-MM.jsonl`, a JSON object a line, appended and never rewritten: a line is never edited by hand.
The keys, in this order: `date`, `session`, `agent` (the subagent's id, null for the session itself), `role`, `harness`, `harness_version`, `model`, `effort`, `source` (`harness` where the harness stated them, `session` where `--model` or `--effort` did, `none`), `named` (the model and effort the dispatch named), `dispatcher` (who dispatched it and what it ran at), `tokens`, `duration_ms`, `ended` (the run's cost and its end, in UTC, where the harness stated them), `for`, `produced`, `outcome`, `verdicts`.
A later line with the same session and agent, the agent not null, replaces the earlier one in every reading: that is how an outcome known later is written.
A `writer` line is of one finding, so it replaces none and none replaces it.

## The roles

| Role | Whose run | Outcomes |
| --- | --- | --- |
| `writer` | the session, or the subagent, that minted a finding or rewrote one's words | none |
| `prover` | a prover's run on a handoff | `landed`, `walled`, `refuted`, `withdrawn` |
| `cold-reader` | the landing's reader of the packet | `matched`, `mismatch` |
| `second-reader` | a fresh reader of findings' titles and summaries | none; a verdict a finding, `supported`, `overstated`, `not-supported`, `could-not-check` |
| `other` | any other run | any one lowercase word, or none |
| a role of `[roles]` | the project's own | those its `outcomes` lists; any one lowercase word where it lists none, as `other` |

## The bindings

`flow.toml` binds, both optional, what a dispatch passes for a role; `flow init` writes them commented.

```toml
[roles.prover]
tier = "default"
effort = "medium"

[tiers.claude-code]
default = "sonnet"
```

A role names a tier, a word of `[tiers.HARNESS]`, and an effort, the word the harness's dispatch takes, passed as written; `[tiers]` is the only place a model is named.
`flow run add --help` ends with this table, the project's own roles among its rows, and the refusal of a name that is no role says how one is bound.
A role bound beside the kit's five is a role `flow run add` takes; `outcomes` lists what its lines may carry, `[]` for none, and on a kit's role replaces the kit's list, `second-reader` taking none.
A role's, a tier's and a harness's name is one lowercase word (letters, digits, hyphens).

`flow role prover` prints what a dispatch of the role passes, and writes nothing: `prover: model sonnet, effort medium (tier default, claude-code)`.
Of a role not bound it prints that the dispatch names no model and no effort, and where the tier has no model for the harness, or no harness is known, it says so in the model's place.
With no name it prints every role; `--harness NAME` names a harness, `claude-code` where `CLAUDECODE` is `1`; `--json` gives `role`, `bound`, `tier`, `model`, `effort`, `harness` and `outcomes`.

## The commands

A finding's mint, `flow finding` or a `finding` row of `flow batch`, writes the writer's line itself and prints `run recorded: writer …`.

- `flow run pending` lists the session's subagents that stopped and have no line, each with what it ran on and what its dispatch named.
  An agent the harness ran for itself, for a prompt suggestion or a side question, is no run and is not listed.
  `--all` adds those of the project's other sessions on this machine, each with its session, and then the recorded runs that have no outcome yet, of any session and of a role that lists outcomes; it takes no `--session`.
  A recorded run is listed until a line of it carries an outcome, so it is ended by `flow run add` with `--outcome`, its `--for` and `--produced` given again, since the new line replaces the earlier one.
- `flow run add 1a2b3c --role prover --for task-0012 --outcome landed` records a run; the agent's id, or a prefix of one, comes from that list; several agents, or `--rest` for every pending one, take the same arguments; with no agent and no `--rest` the line is the session's own.
  An agent this session's spool does not hold is looked for among the project's other sessions and in the record, so the run one session dispatched is recorded, or given its outcome, by another; an id or a prefix that fits several is refused with each one's session.
  The line carries the session the agent ran in, so it replaces that agent's earlier line; where that session's spool is gone, the model, the effort and the rest the harness stated are carried from that line.
  `--rest` takes this session's pending runs alone.
  A run outside this session, such as a prover the person ran in a session of their own, takes `--elsewhere`, with `--model` and `--effort` where they are known.
  A second reader takes `--verdict finding-0003:supported finding-0004:overstated:changed` and no `--outcome`.
- `flow run list --count` prints a row for each role, model, effort and outcome or verdict; `flow run list` prints the runs, and `--json` the lines whole.
- `flow run list --reads` prints a line for each finding that a `second-reader` line gives a verdict, the findings flagged most often first: `finding-0008: 3 read(s), 2 flagged: overstated (sonnet at medium), overstated (sonnet at medium), supported (sonnet at medium); written by opus at high, 2 rewriting(s)`.
  The reads stand in the record's order, each with the model and effort of its line; `overstated` and `not-supported` flag a finding, and `could-not-check` does not.
  The writer is read from the `writer` lines that name the finding: the one that produced it, the mint's, says who wrote it, and each other one is a rewriting; where no line produced it the row gives the rewritings alone, and `no writer line` where there is none.
  The closing line is `N finding(s) read, M flagged once, K flagged twice or more`.
  `--since` and `--session` narrow the lines read as they narrow the list, and what a row then says of the writer's lines names the narrowing, as in `no writer line since 2026-01-31` or `1 rewriting(s) since 2026-01-31`, since an earlier line may name the finding.
  It reads the newest line of each run, as the list does, so a second reader recorded again counts with its later verdicts alone.
  `--sum`, `--count` and `--role` are refused with it.
  Under `--json` the key `reads` is `[{"id", "flagged", "reads": [{"date", "verdict", "changed", "model", "effort", "session", "agent"}], "writers": [{"date", "model", "effort", "session", "agent"}]}]`.
  A rewriting of a finding's words is recorded with `flow run add AGENT --role writer --for F…`, with no AGENT for the session's own.
- `flow run list --sum` prints what the subagents' runs cost, a row for each role and model and a total: the tokens, in four counts, and the minutes.
  `--since 2026-01-31T08:00Z` takes the runs that ended at that UTC time or after it, each counted whole, and `--since 2026-01-31` those that ended on that day or after it.
  The runs not recorded yet are in it, as `pending`; the session's own requests and an agent still at work are not.
  A subagent that only minted findings has `writer` lines and no line of its cost: the sum has it while the session's spool stands, thirty days.
  A session told to stay under a limit reads it before each dispatch; how the harness weighs the four counts against its limit is not stated, so the figure is compared with an earlier one and never read as a share of the limit.
- `flow run line` prints the one line a log entry carries, to be carried as printed; the pending runs are recorded first, since the line counts them.
  `flow log add` writes an entry whose line for this session differs from what it prints at that moment, and notes it with the current line on standard error; it says nothing where no record of runs is kept or the harness stated nothing for the session.

## What the harness states

Under Claude Code the plugin's hook appends what the harness states, at a subagent's stop, at a dispatch and before a flow command, to a spool of the session's on this machine: `SESSION.jsonl` in the directory `RESEARCH_KIT_STATE` names, else `$XDG_STATE_HOME/research-kit/runs`, else `~/.local/state/research-kit/runs`.
The commands read the model and the effort from it, and never from what a dispatch asked for.
At a subagent's stop the hook sums the usage of every request in its transcript into `tokens`: `input`, `cache_write`, `cache_read` and `output`.
The one number the harness gives for a subagent when it ends is the size of its last request and no sum, so it is not kept.
Each line names the project's directory.
An agent of another session is listed or matched only where a `dispatch` or a `stop` line of its own names this project's; a spool that names no directory, written before the hook did, is read with `--session ID`.
Another agent has no such hook: its session records a run with `--model` and `--effort`, or with neither.
