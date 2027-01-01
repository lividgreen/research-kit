---
name: init
description: Sets a project up for the formal plugin — `formal.toml` over its Lean workspace, the manifest generator in the workspace, the prover session's standing instructions, the `formal-check` hook and the document gates' hooks — and checks an existing setup. Use as `/formal:init`, or when asked to set up the prover side, the formal plugin or the handoff and landing of Lean work in a project. Probes the workspace, the project and the machine with `formal probe`, proposes what is missing and installs it only on the person's word, re-checks on every run what exists against the workspace as it stands, adds what is missing on the person's word and rewrites nothing without it, takes no step of a move to another release and proposes `/formal:migrate` where the probe names the pins off or a generator stale, and reports. When the person says 'set up the prover side' or 'check the prover setup', they mean this skill — call it every time, even if it ran earlier in the session, and take every step.
license: Apache-2.0
compatibility: Python 3.11 or later for `scripts/formal.py` of the `land` skill; git; the prover, its build and `lake` are the project's, proposed when absent.
metadata:
  version: "0.20.0"
  requires: land
---

# Lean 4 workspace setup: the prover side for a coding agent

This skill sets a project's Lean 4 workspace up for proof sessions run by a coding agent, and checks a setup that exists.
What a move to another release asks of the prover side, the pins and a generator the release changed, is the `migrate` skill's (`/formal:migrate`), which reads the same probe.

The prover side is what the `handoff` and `land` skills need: a workspace the probe can name, `formal.toml` binding it, a declaration manifest the landing reads and the flow asks about, the standing instructions the prover session reads first, and the check as a hook.
`formal probe` (the `land` skill's `scripts/formal.py`) is the evidence; it writes nothing and installs nothing.

## What a setup is

Required, since a handoff or a landing does not run without it:

- a Lean workspace under the project root with its lakefile, `lean` and `lake` on PATH;
- `formal.toml`, written by `formal init --workspace DIR`, its `[packages]` naming each library root the probe found, one manifest per package with a library and `[manifest] generate` the command that writes each;
- `DeclManifest.lean` in the workspace, copied from the `land` skill's `scripts/`, and the manifest it writes after a build, since `formal check` and the landing read it, and `formal resolve`, which the flow asks, answers from it;
- the prover session's standing instructions at the path `formal.toml` names, from `references/workspace-instructions.md` of the `handoff` skill, its angle-bracket slots filled;
- the `formal-check` hook beside the flow's and the library's;
- each library to bind builds with `lake build` and has a main file, `Name.lean`, that imports its modules, itself or through one another; the generator imports that file, so a library without one is left out and named.

The formal plugin runs on its own: with no research setup (no `flow.toml`, no `library.toml`) the handoff and the landing work from the document rows and the commit, and `formal.toml`'s record bindings stay empty; where the research plugin is set up, the setup reads its bindings to fill its own, and the flow, finding `formal.toml` at the root, asks the plugin's `formal resolve` for its formal evidence, with no binding to write in `flow.toml`.

Recommended: the prover's language server registered in the project's `.mcp.json`, since the prover agent uses whatever prover tools are registered and works blind without them; `elan`, which installs `lean` and `lake` at the workspace's pin.

## The procedure

1. Probe.
   Run `formal probe` from the project root (`--root DIR` for another; `--json` for the same as data) and read the whole report: the tools, each workspace with its package, roots, toolchain and generator (present, absent, or stale where the workspace's `DeclManifest.lean` differs from the `land` skill's copy, a release having changed it), the project's bindings and its pins, the proposals, the coverage line.
   Where the report carries a line naming `/formal:migrate`, what that line names is a move to another release's: it is named in the plan and the report and left as it stands.
   The item `flow.toml` appears where the research setup is absent, as information and never a refusal; the marker `[kit] release` is the research setup's, read by its own probe, and the two plugins are kept at one version by the `pins` step.
A lakefile under a workspace's directory, or one it requires by path, is a package of that workspace, listed under it, never a workspace of its own: the generator goes into the workspace once and runs there for every package, since Lake started inside a nested package resolves that package alone.
A package that requires the workspace it lies in, as a documentation build does, is a package of that workspace all the same, and one with no library takes no manifest; the probe names each library it leaves out and why: it has no root module, which the generator imports, or the lakefile does not build it by default.
A library of a package that lies under the workspace and that the workspace does not require is left out too, since Lake cannot build it from there.
2. Plan, in one message.
   Say which workspace the setup binds (ask when the probe found several), what exists and is left alone, what will be written, and what is missing with the proposal for each; ask the person once, in one question, through the agent's question tool where it has one and in the turn otherwise: which proposals to install, which LaTeX documents are the project's where the probe names some that no bindings file holds, and the slots of the instructions the probe cannot fill (the exact commands that re-verify a module, the build time, where the audit modules live).
   Install nothing and register nothing before the answer; in a run nobody can answer, write what the defaults allow and list the rest as left to the person.
3. Install what was chosen, with the proposal's command as shown, then run the probe again.
4. Write the bindings.
   `formal init --workspace DIR` where `formal.toml` is absent: it fills `[packages]` with the roots of every library the probe does not leave out, each at its directory, one manifest and one generate command per package that has one, with no `--own` (the generator's default reads a condition defined in another package of the workspace as a named one, and `formal check` holds the roots it took against `[packages]`), and `package_order` from the requirements.
   It binds a library's `srcDir` with its package's directory and makes the directory the manifests go to.
   It takes what the project already says: `[workspace] instructions` is the instructions file a workspace in a directory of the project has (`AGENTS.md`, else `CLAUDE.md`); the manifests are `scripts/decls.txt` for one package and `scripts/<package>-decls.txt` for several, and the generate commands write those; `[handoff]`'s `records`, `id_prefixes` and `meta_names` come from `flow.toml`'s `[paths]` and `[prefixes]`, and `key_patterns` from `library.toml`'s cite prefix, each only where that file exists and binds it and empty otherwise; it prints each binding it took that way.
   Where the workspace is the project's root, `[workspace] instructions` is `PROVER.md`, a file of its own: every session of the project reads the root's `AGENTS.md` or `CLAUDE.md`, and the prover's rules bind the prover alone.
   Where `formal.toml` exists and `flow.toml` or `library.toml` has come since, its empty `[handoff]` bindings are compared with what those files bind and the ones to fill are proposed on the person's word.
   Read what it wrote against the probe, and bind `[documents]`, `[anchors]` and `[register]` from the project's own gates where it has them; where the probe's `documents` item names LaTeX documents, `[documents] scan` takes the globs `flow.toml` or `library.toml` already bind, else the ones the person chooses in step 2's question, and the same answer goes into those two files where they stand; `--force` only when the person asks for the file to be rewritten.
   In `[register]`, a scrub of words that must not ship is a pattern class (`[[register.class]]`), and a check that a lower package names only files of its own or of the packages below it is a file class (`[[register.files]]`), whose `allow` matches another project's files as the mention is written, so a bare name and a path each need their own expression (`^Average\.lean$`, `^Mathlib/`).
5. Place the generator.
   Copy `scripts/DeclManifest.lean` of the `land` skill into the workspace where it is absent, never into a package inside it, and leave the manifests to the prover's first run after a genuine build, as the report says.
   The probe's proposal prints the build before the generate commands, `lake build` with each library's name, since a bare one builds the default targets alone.
   A generator the probe reports stale is left in place: replacing it and regenerating the manifests is `/formal:migrate`'s.
6. Write the instructions.
   Where the file `formal.toml` names is absent, write it from `references/workspace-instructions.md` of the `handoff` skill with the slots filled from the probe and the answers; where it exists, re-read it against the template and the workspace, add what it lacks on the person's word, and name what is stale with the edit proposed.
   The paragraphs for the project's own instructions file are compared the same way, against what `formal init --print-instructions` prints for `formal.toml` as it stands, writing nothing; they say that a session loads the `land` skill and runs its script by the path the skill gives, so no file of the project names it and the project keeps no wrapper or make target over it, and a line that does is replaced on the person's word.
7. Add the hook.
   Add `formal-check` to the kit's block in `.pre-commit-config.yaml`, and `formal-cite`, `formal-anchors` and `formal-register` where their bindings are filled.
8. Verify and report.
   `formal check`, and `flow check` where the research plugin is set up; a manifest not yet generated is a problem `formal check` reports and leaves the flow's formal items unchecked, named in the report as the prover's first move with the generate command; then what was written, installed and declined, and the first handoff as the next step.
   Run the probe once more after the writes, for step 10.
   Where the plugin was installed in this session, the report says that the `formal:prover` agent type is loaded when a session starts and appears after a restart; until then a handoff takes the `handoff` skill's general-purpose fallback.
9. Propose one commit.
   Name the files this setup wrote or changed, by path, and ask the person once, through the agent's question tool where it has one, whether to commit them, with the message `research-kit set up`; on a yes, stage those files alone and commit.
   The setup initialises no repository unasked: where the folder is none, say so in the report and leave the commit.
10. Close.
    Where the last probe carries a line naming `/formal:migrate`, propose it as the first thing to run in the next session; it is proposed and never started from here.
    Tell the person to start a new session before the first handoff, and why: a session loads the instructions file and the plugin's skills, agents and hooks once, at its start, so this one does not hold what the setup wrote or installed.

## Rules

- Nothing is installed or registered without the person's word; a proposal is shown as the command or the entry that would be written.
- Every run re-checks everything the setup covers that exists — `formal.toml`, the instructions file, the generator, the hooks — against the workspace as it stands, and adds what is missing; a project set up before is never taken as done because its files are present.
- No step of a move to another release is taken here: the pins and a stale generator are `/formal:migrate`'s, proposed at the end and never run unasked.
- Nothing that exists is overwritten without the person's word: `formal.toml` (`--force` only when they ask), the instructions file, the generator, a hook block naming `formal-check`; what is stale in one is named with the edit proposed.
- The probe is the evidence: a root it did not read from the lakefile is not invented, and a slot it cannot fill is asked, never guessed.
- A workspace never learns of the project's records through this setup: the instructions file carries the prover session's rules and nothing of the records or the documents beyond the bans `formal.toml` names.
