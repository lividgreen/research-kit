# Migrating the prover side

`/formal:migrate` moves a project whose prover side is set up to the installed release of the kit: the pins, what each release between asks of `formal.toml`, the workspace or the hooks, and the manifest generator where a release changed it.
Nothing is moved, replaced or regenerated without your word.
It is the [`migrate`](../../plugins/formal/skills/migrate/SKILL.md) skill, which reads `formal probe`.
The prover side has no marker of its own and no log: `[kit] release` is the research setup's, moved by [`/research:migrate`](../research/migrate.md), which is run first where the `research` plugin is set up.

## What the probe reads for a move

The pins are the hooks' `rev`, the marketplace's `ref` in `.claude/settings.json`, to be `latest` ([Install](../install.md#following-the-releases)), the version of each research-kit plugin Claude Code installed for the project (a linked git worktree reads the install of the main work tree as its own) and the `formal` plugin's own version, held to the kit's latest release, which the probe asks GitHub for, as [Migrating the research setup](../research/migrate.md#the-pins-and-the-upgrade-steps) says; where one is off, the proposal `pins` names the releases from the oldest pin up to the latest whose **Upgrading** paragraphs to read and the steps that move every pin to it, one of which, where the hooks are `repo: local` entries running the kit's scripts, replaces them with the kit's hooks pinned by `rev` (an upgrade step and never a failure).
It asks with one retry after a timeout; where the latest release cannot be read, offline or refused, the item says so and compares the pins among themselves, against the newest of them; a pin file with uncommitted changes is named, since a clone reads its committed pin.
The item `flow.toml` appears where the research setup is absent, as information and never a refusal; the marker `[kit] release` is the research setup's, read by its own probe, and the two plugins are kept at one version by the pins.
The probe ends with a line naming `/formal:migrate` where the pins differ or a generator is stale, and `/formal:init` where there is no `formal.toml`; under `--json` it is `migrate`, the line or null.

## What it does

1. Probes; a prover side never set up is `/formal:init`'s.
2. Reads the **Upgrading** paragraphs of the releases between, then plans in one message and asks once which to take, or says there is nothing to move; in a run nobody can answer it takes none.
   The releases are those the probe names, or, where the pins are at one tag already, those since the release the project stood at: the committed `rev` after a restart, or the research migration's commit `research-kit vA to vB`.
3. Moves the pins; where that moves a plugin or the marketplace, it stops and tells you to restart and to call `/formal:migrate` again.
4. Takes what those paragraphs ask of the prover side, on your word.
5. Replaces a stale generator with the `land` skill's copy on your word, as the proposal `generator of DIR` shows, and regenerates each manifest with the project's `[manifest] generate` commands, run in the workspace after a build, since a manifest written by the older generator lacks what the new one writes.
   A difference that is your own edit, kept on purpose, stays when you say so.
6. Runs `formal check`, and `flow check` where the research plugin is set up, and reports; whatever is no upgrade is sent on to `/formal:init`, which re-checks the setup.
7. Proposes one commit, `research-kit vB on the prover side`.
8. Tells you to start a new session, since a session loads the instructions file and the plugin's skills, agents and hooks once, at its start.

## Words

- **migration** — the move of a project that is set up to a new release of the kit; `/formal:migrate`.
- **generator** — `DeclManifest.lean`, copied from the `land` skill into the workspace; stale where it differs from the skill's copy.
