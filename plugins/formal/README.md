# formal: Lean 4 proofs by a coding agent, handed off, checked

A plugin for Claude Code and other coding agents that hands Lean 4 proof work to a separate agent session and checks what comes back before any of it enters a document.

The prover side of research-kit: the harness of a prover session for a project that pairs its documents with a machine-checked library.
It is built for Lean 4, the only prover it has run with: the manifest generator is a Lean program, and the agent's tools are Lean's language server.
The bar it assumes is no `sorry`, `admit` or `native_decide` behind a landed declaration; `formal.toml`'s `banned` is another list, the phrases a handoff prompt may not carry.
Another prover would need its own generator writing the same nine row kinds, and none is written.
It needs the `research` plugin; nothing in `research` needs it.

In Claude Code it installs after the `research` plugin from the same marketplace at `latest`, the branch that follows the releases; [Install](../../docs/install.md) covers every other agent:

```text
/plugin marketplace add lividgreen/research-kit#latest
/plugin install formal@research-kit
```

Four skills, an agent and a generator; the sections below take them one by one, and each skill has a page of its own in the documentation.

## A prover handoff that is checked before it is sent

When work goes to a prover session, the agent composes the prompt statement-first from the document's own text, with the declarations quoted, a refute-first line, the bundle's shape and the witnesses commissioned, and checks it before dispatch.
The prover session runs as a subagent, or the prompt is emitted for your own session.
`formal handoffcheck DRAFT` checks a drafted prompt's decidable invariants before it is dispatched or emitted.
The [`prover`](agents/prover.md) agent, `formal:prover`, is the prover session as a subagent: it reads the workspace's standing instructions first, never commits, and ends with the report the landing verifies; a template of those instructions is [`workspace-instructions.md`](skills/handoff/references/workspace-instructions.md), which the setup fills in for the project.

The [`handoff`](skills/handoff/SKILL.md) skill, `/formal:handoff` in Claude Code; [The handoff](../../docs/formal/handoff.md) is its page: what a prompt carries, the prover agent and the check.

## A landing that reads the tree, not the report

Before any document changes, what the prover session reports is checked against the built library: the declaration manifest's diff, a cold read-back of every landed statement, the binders and guards.
The document's rows are written from the landed proof, the summary sites swept, the records closed, and the commit names its paths.
`formal handback` prints the manifest diff, the instantiations, the witnesses owed, the guard delta with the live total, the document sites to re-read and the commission against the manifest; `formal readback NAME…` builds the docstring-stripped packet a cold reader writes each statement out from; `formal check` confirms the manifests parse and are the tree's, each root's umbrella imports its modules where `umbrellas = true`, the packages import in order and the bindings resolve.
`formal rows --json` prints every row of the manifests with its kind and fields, the one read of them outside the plugin, and `formal resolve` says whether a list of names resolves in them, as it does for the research flow's `formal` evidence, which reads no manifest.
`formal closure` prints what named declarations rest on by statement, value and proof, and how much of the library lies outside, and `formal unused` counts the declarations no other names, which is where to look and not what to delete.
Three gates read what a landing touches: `formal cite` resolves every declaration name the documents cite, in Markdown or in [LaTeX](../../docs/formal/land.md#a-document-in-latex) with leanblueprint's `\lean{…}`, `formal anchors` every `[Key] §N` of the Lean files against the document the key names, and `formal register` holds what ships to the public register; `formal hypotheses` fails where a shipped theorem gained a named condition, and `formal witnesses` reports the theorems owing a joint-satisfiability witness.
[`DeclManifest.lean`](skills/land/scripts/DeclManifest.lean), beside the script, generates a Lean package's declaration manifest after a genuine build, writing the nine row kinds the CLI reads.

The [`land`](skills/land/SKILL.md) skill, `/formal:land` in Claude Code; [The landing](../../docs/formal/land.md) is its page: the commands, the manifest's grammar and the checks.

## The prover-side setup

`/formal:init` reads the Lean workspaces under the root with their roots and toolchains, proposes what is missing, writes `formal.toml`, places the manifest generator, writes the prover session's standing instructions from the template, and adds the `formal-check` hook, and `formal-cite`, `formal-anchors` and `formal-register` where their bindings are filled.
`formal probe` reports the workspaces, the tools and what the setup is missing, and writes nothing.

The [`init`](skills/init/SKILL.md) skill, `/formal:init` in Claude Code; [The formal setup](../../docs/formal/init.md) is its page, with `formal.toml` as `formal init` writes it.
A move to a new release, the pins and a generator the release changed, is the [`migrate`](skills/migrate/SKILL.md) skill's, `/formal:migrate`; [Migrating the prover side](../../docs/formal/migrate.md) is its page.

## The script and the bindings

The plugin has one CLI, `formal`, and its script lives in the `land` skill (`skills/land/scripts/formal.py`, beside the generator), since landing is where every check of a report runs; the `handoff` skill calls the same script for `handoffcheck` and requires `land`.
`formal init` writes `formal.toml` at the project root: the workspace and its instructions file, the manifests and how they are regenerated, the library roots with the directories they sit in, the documents whose cited names and anchors are read, what ships and the register it never carries, the handoff's bans; [The formal setup](../../docs/formal/init.md) shows the file whole.
The prover's language server is registered by the project itself (its own `.mcp.json`), since the workspace path is the project's; the agent uses whatever prover tools are registered.
The prover agent's copies for each client, and the model Claude Code's copy pins, are on [The handoff](../../docs/formal/handoff.md).
Which statement is proved next, how ties are ordered and what a wall is are the `research` plugin's `method` skill, under "With a prover" (its `references/targets.md`).
The rules these skills are written around come from that project, each contestable; the incidents behind them stay in its log, which is not public.
