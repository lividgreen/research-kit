# The record of runs

This file holds `flow run`, and a session opens it when it records what a subagent did, writes its log entry's model line, or meets the freeze check's failure on a run.

## The record

`[paths] runs` in `flow.toml` binds a directory; `flow init` writes it, `records/runs` by default, and a project without the key keeps no record.
It holds one file a month, `YYYY-MM.jsonl`, a JSON object a line, appended and never rewritten: a line is never edited by hand.
The keys, in this order: `date`, `session`, `agent` (the subagent's id, null for the session itself), `role`, `harness`, `harness_version`, `model`, `effort`, `source` (`harness` where the harness stated them, `session` where `--model` or `--effort` did, `none`), `named` (the model and effort the dispatch named), `dispatcher` (who dispatched it and what it ran at), `tokens`, `duration_ms`, `for`, `produced`, `outcome`, `verdicts`.
A later line with the same session and agent, the agent not null, replaces the earlier one in every reading: that is how an outcome known later is written.
A `writer` line is of one finding, so it replaces none and none replaces it.

## The roles

| Role | Whose run | Outcomes |
| --- | --- | --- |
| `writer` | the session, or the subagent, that minted a finding | none |
| `prover` | a prover's run on a handoff | `landed`, `walled`, `refuted`, `withdrawn` |
| `cold-reader` | the landing's reader of the packet | `matched`, `mismatch` |
| `second-reader` | a fresh reader of findings' titles and summaries | none; a verdict a finding, `supported`, `overstated`, `not-supported`, `could-not-check` |
| `other` | any other run | any one lowercase word, or none |

## The commands

A finding's mint, `flow finding` or a `finding` row of `flow batch`, writes the writer's line itself and prints `run recorded: writer …`.

- `flow run pending` lists the session's subagents that stopped and have no line, each with what it ran on and what its dispatch named.
- `flow run add 1a2b3c --role prover --for task-0012 --outcome landed` records a run; the agent's id, or a prefix of one, comes from that list; several agents, or `--rest` for every pending one, take the same arguments; with no agent and no `--rest` the line is the session's own.
  A run outside this session, such as a prover the person ran in a session of their own, takes `--elsewhere`, with `--model` and `--effort` where they are known.
  A second reader takes `--verdict finding-0003:supported finding-0004:overstated:changed` and no `--outcome`.
- `flow run list --count` prints a row for each role, model, effort and outcome or verdict; `flow run list` prints the runs, and `--json` the lines whole.
- `flow run line` prints the one line a log entry carries, to be carried as printed; the pending runs are recorded first, since the line counts them.

## What the harness states

Under Claude Code the plugin's hook appends what the harness states, at a subagent's stop, at a dispatch and before a flow command, to a spool of the session's on this machine: `SESSION.jsonl` in the directory `RESEARCH_KIT_STATE` names, else `$XDG_STATE_HOME/research-kit/runs`, else `~/.local/state/research-kit/runs`.
The commands read the model and the effort from it, and never from what a dispatch asked for.
Another agent has no such hook: its session records a run with `--model` and `--effort`, or with neither.
