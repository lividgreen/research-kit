# The handoff: briefing a Lean 4 proof session

How research-kit sends proof work to a separate Lean 4 agent session, in a prompt that carries everything the session needs.

When work goes to a prover session, the agent composes the prompt statement-first from the document's own text, with the declarations quoted, a refute-first line, the bundle's shape and the witnesses commissioned, checks it with `formal handoffcheck`, and either dispatches it to the prover agent or emits it for your own prover session.
A prover session has none of the conversation, so everything it needs is in the prompt, and everything the prompt decides is checked before it goes anywhere; what comes back is landed by [The landing](land.md), which reads the tree and not the report.
The [`handoff`](../../plugins/formal/skills/handoff/SKILL.md) skill, `/formal:handoff` in Claude Code, is the procedure; the check is a command of the `formal` script, which lives in the `land` skill.

## What a handoff carries

- One title line saying what the bundle is, inside literal `<prompt session=fresh>` or `<prompt session=continue>` tags, a `continue` stating its reason after the title, with nothing after the closing tag.
- Numbered targets, each with the goal, its sources (the record, the document section or row quoted, the modules) and its own bar; a target with two or more hypotheses commissions a `<theorem>_nonvacuous` witness beside it, and a target that commissions a new definition names one to three basic properties that pin it to the document's notion, proved as small lemmas beside it, and the prover searches the library for an existing notion before it defines; a bundle of more than one piece lands sink-first, its `Bundle shape:` line saying so or why not.
- Target-specific warnings only — a known trap of the workspace, a refactor's byte-identical set, the docstring-register warning wherever a record is named as a source — since the standing rules live in the workspace's instructions and load in every prover session.
- The close, a `Refute first:` line naming the smallest parameters at which the commissioned statement can be computed, and a `Commissioned:` line listing every declaration the prompt commissions, which the landing looks up in the manifests.

It assigns no work on the root's side, restates no standing rule, carries none of the phrases `formal.toml` bans, writes every path relative to the workspace (`../papers/x.md` where the workspace is a directory of the project), and names the drawn task's id nowhere, since a session cites what it was given; a record it names as a source carries the docstring-register warning.
The turn has two parts and nothing after them: first the records, the gates and the commit; then the draft, its check and the dispatch, or the prompt emitted as the turn's last output.
Where the research plugin is set up, the work is among the records, in the flow, as the prover's task in the agent's hand: where the hand already holds the task it is handed over as it is, and where the hand holds the question the task is minted into the agent's deck (`flow task "…" --summary "…" --body FILE --ref Q --tag research --for agent`), the question is blocked on it (`flow block Q --on T --reason "its next step is the prover's task"`), which returns the question to its deck with its rank kept, and the task is drawn into the slot the question left (`flow draw T --owner agent`).
The question waits on the task and is not held beside it, so the draw takes no slot the hand did not have and is no deviation; the landing closes the task, which ends the block, and the next refill draws the question back by its rank.
Where the hand holds neither the task nor the question it came from, the draw of a task for a prover that runs in parallel while the session works on something else is a deviation from the session, so the agent proposes it and draws on your word, a project's instructions possibly carrying your standing ruling for it.
The drawn task is held in the agent's hand while the prover works and counts toward the hand's limit, the handoff's log entry says where it went, and the landing closes it.
A target that came back walled on the proof's difficulty, its statement not in doubt, is next dispatched at a higher reasoning effort or on a stronger model before it is dispatched again as it was.
One handoff is in flight at a time, since the prover session leaves its work uncommitted in the shared tree: the log's top State paragraph says whether one is.
The root session may go on working beside a running prover, outside the workspace, and the prover leaves alone what it did not write: it never restores, reverts, stashes, resets, checks out or deletes a path outside its write scope, a record or document the root session modified among them, and names such a change in its report.

## The prover agent

The [`prover`](../../plugins/formal/agents/prover.md) agent, `formal:prover` in Claude Code, is the prover session as a subagent: it reads the workspace's standing instructions first, never commits, and ends with the report the landing verifies.
Claude Code's copy, [`claude-agents/prover.md`](../../plugins/formal/claude-agents/prover.md), pins `model: sonnet`, on which a prover session follows a checked handoff well at less cost than a larger model; the portable copy under `agents/` inherits the session's model, and GitHub Copilot, OpenHands and Antigravity read the agent from a directory of their own in the plugin, each holding the same text.
The agent type is loaded when a session starts, so it appears after a restart, and in the session that installed the plugin the skill falls back to a general-purpose subagent given the agent's text, the project root's absolute path and the prompt; where no agent runs, the prompt is emitted and you paste the report back.
Where the flow is set up, the dispatch passes what `flow role prover` prints of a model and an effort, and names neither where the role is not bound under [`[roles]`](../research/flow.md#roles-and-tiers), the run then being as the agent's definition and the harness have it.
A target that came back walled on the proof's difficulty is dispatched again with the model and the effort that are meant, both, and where the project keeps the record of runs the walled run is recorded with `--outcome walled`.
The workspace's standing instructions — the build gate, the manifest regeneration, the known traps, the report-back list — are the project's, written by the setup from the skill's [`references/workspace-instructions.md`](../../plugins/formal/skills/handoff/references/workspace-instructions.md).

## The check

The check exits 0 when the draft passes, 1 with each failure named, and 2 when there was nothing to check; the skill writes the draft to a scratch file outside the repository, re-runs to exit 0, and keeps the draft until the landing, which passes it to `formal handback --handoff DRAFT`.
A pass does not replace re-reading the prompt against the current text it quotes: a prose correction invalidates any handoff built on it.

`formal handoffcheck DRAFT` checks the decidable shape of a prover handoff before it is sent, never its content:

- one `<prompt session=fresh>` or `<prompt session=continue>` block, closed, with nothing after the closing tag, and a `continue` that states its reason;
- none of the phrases `formal.toml` bans;
- a record named as a source — a path under `[handoff] records`, a record id, a file of `meta_names`, a key of `key_patterns` — carries the docstring-register warning;
- paths relative to the workspace, the project's own directories written `../` where the workspace is a directory of the project; an absolute path, or one under a directory the project does not name, is left alone;
- a `Refute first:` line and a `Commissioned:` line naming the declarations (or `none —` and why);
- a bundle of two or more pieces with a `Bundle shape:` line and a sentence keeping its own words out of the docstrings.

A draft with no prompt block exits 2, since there was nothing to check; the [skill](../../plugins/formal/skills/handoff/SKILL.md) says what each line is for.

## Words

- **handoff, handback** — the prompt a prover session is given and the report it returns, landed only after verification at the tree.
- **commission, commissioned** — what a handoff asks the prover session to produce: the declarations named on its `Commissioned:` line, which the landing looks up in the manifests.
- **witness, joint-satisfiability witness** — a `<theorem>_nonvacuous` declaration showing a theorem's hypotheses hold at once, commissioned beside any theorem with two or more; a theorem with none is the finding.
- **refute first** — the prover session's opening move: a bounded computation at the smallest parameters where the commissioned statement can be computed, reported either way.
- **sink-first** — a bundle lands its composite statement, the one nothing in the bundle depends on, before its predecessors are proved.
