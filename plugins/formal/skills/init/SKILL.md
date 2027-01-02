---
name: init
description: Sets a project up for the formal plugin — `formal.toml` over its Lean workspace, the manifest generator in the workspace, the prover session's standing instructions, the `formal-check` hook and the document gates' hooks — and checks an existing setup. Use as `/formal:init`, or when asked to set up the prover side, the formal plugin or the handoff and landing of Lean work in a project. Probes the workspace, the project and the machine with `formal probe`, proposes what is missing and installs it only on the person's word, re-checks on every run what exists against the workspace as it stands, adds what is missing on the person's word and rewrites nothing without it, takes no step of a move to another release and proposes `/formal:migrate` where the probe names the pins off or a generator stale, and reports. When the person says 'set up the prover side' or 'check the prover setup', they mean this skill — call it every time, even if it ran earlier in the session, and take every step.
license: Apache-2.0
compatibility: Python 3.11 or later for `scripts/formal.py` of the `land` skill; git; the prover, its build and `lake` are the project's, proposed when absent.
metadata:
  version: "0.20.2"
  requires: land
---

# Lean 4 workspace setup: the prover side for a coding agent

This skill sets a project's Lean 4 workspace up for proof sessions run by a coding agent, and checks a setup that exists.
What a move to another release asks of the prover side, the pins and a generator the release changed, is the `migrate` skill's (`/formal:migrate`), which reads the same probe.

The prover side is what the `handoff` and `land` skills need: a workspace the probe can name, `formal.toml` binding it, a declaration manifest the landing reads and the flow asks about, the standing instructions the prover session reads first, and the check as a hook.
`formal probe` (the `land` skill's `scripts/formal.py`) is the evidence; it writes nothing and installs nothing.

## The procedure

1. Probe.
   Run `formal probe` from the project root (`--root DIR` for another; `--json` for the same as data) and read the whole report: the tools, each workspace with its package, roots, toolchain and generator (present, absent, or stale where the workspace's `DeclManifest.lean` differs from the `land` skill's copy, a release having changed it), the project's bindings and its pins, the proposals, the coverage line.
   Where the report carries a line naming `/formal:migrate`, what that line names is a move to another release's: it is named in the plan and the report and left as it stands.
   The item `flow.toml` appears where the research setup is absent, as information and never a refusal; the marker `[kit] release` is the research setup's, read by its own probe, and the two plugins are kept at one version by the `pins` step.

What a setup is, how the probe reads a workspace's packages and the steps 2 to 10 are in `references/procedure.md` beside this file, read whole after the probe.

## Rules

- Nothing is installed or registered without the person's word; a proposal is shown as the command or the entry that would be written.
- Every run re-checks everything the setup covers that exists — `formal.toml`, the instructions file, the generator, the hooks — against the workspace as it stands, and adds what is missing; a project set up before is never taken as done because its files are present.
- No step of a move to another release is taken here: the pins and a stale generator are `/formal:migrate`'s, proposed at the end and never run unasked.
- Nothing that exists is overwritten without the person's word: `formal.toml` (`--force` only when they ask), the instructions file, the generator, a hook block naming `formal-check`; what is stale in one is named with the edit proposed.
- The probe is the evidence: a root it did not read from the lakefile is not invented, and a slot it cannot fill is asked, never guessed.
- A workspace never learns of the project's records through this setup: the instructions file carries the prover session's rules and nothing of the records or the documents beyond the bans `formal.toml` names.
