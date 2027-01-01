---
name: migrate
description: Moves a project whose prover side is set up to the installed release of research-kit — the pins, what each release between asks of `formal.toml` and the workspace, and the manifest generator where a release changed it, with the manifests regenerated. Use as `/formal:migrate`, or when asked to upgrade or update the formal plugin or the prover side of a project. Probes with `formal probe`, whose proposals `pins` and `generator of DIR` are what a release moves, takes each only on the person's word, stops for a restart where the plugin itself moved, runs `formal check`, proposes one commit and tells the person to start a new session, and leaves the re-check of the setup to `/formal:init`. When the person says 'update the prover setup' or 'migrate the prover side', they mean this skill — call it every time, even if it ran earlier in the session, and take every step.
license: Apache-2.0
compatibility: Python 3.11 or later for `scripts/formal.py` of the `land` skill; git; `lake` and the workspace's build, for the manifests a changed generator rewrites.
metadata:
  version: "0.19.3"
  requires: land
---

# Moving the prover side to the installed release

A release asks little of the prover side: the pins, what the **Upgrading** paragraphs of the releases between say of `formal.toml`, the workspace or the hooks, and the manifest generator where the release changed it.
`formal probe` (the `land` skill's `scripts/formal.py`) is the evidence; it writes nothing and installs nothing.
The prover side has no marker of its own and no log: `[kit] release` is the research setup's, moved by `/research:migrate`, which moves the pins of both plugins where the research plugin is set up and is run first there.
The setup itself, `formal.toml`, the instructions, the hooks and the re-check of each, is the `init` skill's (`/formal:init`).

## The procedure

1. Probe.
   Run `formal probe` from the project root (`--root DIR` for another; `--json` for the same as data) and read the whole report, the project's item `pins at one tag`, each workspace's generator and the proposals `pins` and `generator of DIR` first.
   The project's item `pins at one tag` holds the hooks' `rev`, the marketplace's `ref` in `.claude/settings.json` (to be `latest`, which each release moves to its tag; a tag or no ref is off), the version of each research-kit plugin Claude Code installed for the project (its install record `~/.claude/plugins/installed_plugins.json`; where that is absent the item says so; a linked git worktree reads the install of the main work tree as its own) and this plugin's version to the kit's latest release, which the probe asks GitHub for, and where one is off, the proposal `pins` lists the releases from the oldest pin up to the latest whose **Upgrading** paragraphs to read and the steps that move every pin to it, as the research plugin's setup probe does; where the hooks are `repo: local` entries running the kit's scripts, one of the steps replaces them, named by their ids, with the kit's hooks pinned by `rev`, an upgrade step and never a failure.
   The probe asks with one retry after a timeout; where the latest release cannot be read, offline, refused or with `RESEARCH_KIT_OFFLINE=1` set, the item says so and why, and compares the pins among themselves, against the newest of them; a pin file with uncommitted changes is named, since a clone reads its committed pin.
   Where the probe finds no `formal.toml`, the prover side was never set up: say that `/formal:init` sets it up, and stop.
2. Read the releases between, then plan, in one message, and ask.
   The releases are those the proposal `pins` lists.
   Where the pins are at one tag already, they are the releases after the one the project stood at: after a restart, the `rev` the committed `.pre-commit-config.yaml` still holds; after `/research:migrate`, the A of its commit `research-kit vA to vB`; and where neither says, ask the person.
   Read their **Upgrading** paragraphs in the kit's changelog online, at the raw address the probe prints, or, where it prints none, `https://raw.githubusercontent.com/lividgreen/research-kit/vB/CHANGELOG.md`, B the release the probe names for this plugin.
   Where the probe carries no line naming `/formal:migrate` and the **Upgrading** paragraphs of those releases ask nothing of the prover side that the tree lacks, say so, write nothing and stop.
   Otherwise say what the `pins` proposal moves, what the paragraphs ask and which workspace's generator is stale, and ask the person once, in one question, through the agent's question tool where it has one and in the turn otherwise, which of them to take.
   A proposal other than `pins` and `generator of DIR` is no upgrade: name it and send it on to `/formal:init`.
   Take no step before the answer; in a run nobody can answer, take none and list each as left to the person.
3. Move the pins, with the proposal's commands in their order.
   Where the proposal ends with "restart the session, then read the pins again", a command before it having moved a plugin or the marketplace, the session stops there: it names the files the step edited, tells the person to restart the session and to call `/formal:migrate` again, and takes no further step, so that the rest is done by the new release's text and scripts.
   Where it ends with "read the pins again", run the probe again and go on.
4. Take what the **Upgrading** paragraphs of step 2 ask.
   Decide from the project's tree which of their steps concern `formal.toml`, the workspace, the prover's instructions or the hooks; each is taken on the person's word.
5. Replace a stale generator.
   Where the probe reports the workspace's generator stale, replace it with the `land` skill's copy on the person's word, as the proposal `generator of DIR` shows, and regenerate each manifest with the project's `[manifest] generate` commands, run in the workspace after a build: a manifest written by the older generator lacks what the new one writes.
   A difference that is the project's own edit, kept on purpose, is left in place when the person says so.
6. Verify and report.
   `formal check`, and `flow check` where the research plugin is set up; then what was moved, replaced, regenerated and declined, each declined step with its command.
   Where the probe still proposes something, or the paragraphs changed what the setup writes, the report names `/formal:init` as the next step, which re-checks `formal.toml`, the instructions file and the hooks.
7. Propose one commit.
   Name the files this migration wrote or changed, by path, the pin files a step edited before a restart among them, and ask the person once, through the agent's question tool where it has one, whether to commit them, with the message `research-kit vB on the prover side`, B the release the probe names for this plugin; on a yes, stage those files alone and commit.
   Where the folder is no repository, say so in the report and leave the commit.
8. Tell the person to start a new session, and why: a session loads the instructions file and the plugin's skills, agents and hooks once, at its start, so this one does not hold what the migration wrote.

## Rules

- Nothing is moved, replaced or regenerated without the person's word; a step is shown as the command that would run.
- A prover side never set up is `/formal:init`'s, and so is the re-check of what the setup wrote; this skill sets nothing up.
- The probe is the evidence: a generator it does not report stale is not replaced, and a pin it does not name off is not moved.
- A workspace never learns of the project's records through this skill, as through the setup.
