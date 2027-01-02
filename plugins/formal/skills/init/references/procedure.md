# The procedure of the prover side's setup

This file holds what a setup is, how the probe reads a workspace's packages and the steps 2 to 10, and a run opens it after the probe of step 1.

<!-- markdownlint-disable MD029 -->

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
