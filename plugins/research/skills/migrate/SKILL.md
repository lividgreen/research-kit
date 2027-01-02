---
name: migrate
description: Moves a project that is set up for the research plugin to the installed release of research-kit — the pins, what each release between asks of the project, the records and the index, the evidence forms, the instructions and the hooks — and moves `[kit] release` last. Use as `/research:migrate`, or when asked to upgrade or update research-kit in a project, or to bring a project's records and bindings to a new release. Probes with `scripts/setup.py probe` of the `init` skill, whose `upgrade` section names the pending steps, takes each only on the person's word, stops for a restart where the plugin itself moved, verifies, writes the log entry, proposes one commit, asks whether to run `/research:checkup` and tells the person to start a new session. When the person says 'update the research setup', 'upgrade research-kit' or 'migrate the project', they mean this skill — call it every time, even if it ran earlier in the session, and take every step.
license: Apache-2.0
compatibility: Python 3.11 or later, standard library only, for `scripts/setup.py` of the `init` skill; git for the project; the `init`, `flow` and `library` skills beside this one, whose scripts and references the migration reads.
metadata:
  version: "0.20.2"
  requires: init
---

# Moving a project to the installed release

A migration moves a project that is set up to the release of the kit the machine has installed: the pins, what each release between asks of the project, the records and the bindings in the model the new scripts read, and `[kit] release` last.
The probe is the `init` skill's `scripts/setup.py`, which writes nothing and installs nothing; its `upgrade` section names the steps a move to another release still asks, each with its command, in the order an upgrade takes them: `pins`, `setup`, `records`, `index`, `forms`, `instructions`; `references/probe.md` of the `init` skill is what each step reads, opened where a line of the report does not say enough to plan from.
The **Upgrading** paragraphs are in the kit's changelog online and in no plugin, by decision until the kit's v1.0: the agent fetches the changelog at the raw address the probe prints and reads the paragraphs of each release the `pins` and `setup` steps name.
The setup itself, a project's first one, the re-check alone and the bringing in of what the project kept before, is the `init` skill's (`/research:init`); this skill writes the bindings, the instructions and the hooks by that skill's references, named below with their path, and copies none of them.

## The procedure

The session loads the `flow` skill before the migration's first flow command other than `flow check`, `flow doctor` without `--fix` and `flow init --print-instructions`, which the skill's hook lets run before it: `flow doctor --fix`, step 7's `flow state` or step 9's log entry, whichever comes first.

1. Probe.
   Run the probe with the project root as the working directory: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/init/scripts/setup.py probe` under Claude Code, the `init` skill's own `scripts/setup.py` by its full path under any other agent (`--root DIR` for another project; `--json` for the same as data) and read the whole report: the environment, the project with its pins, the kit's version and layout, the proposals, the upgrade steps, the coverage line.
   Where the probe finds no `flow.toml`, the project was never set up: say that `/research:init` sets it up, and stop.
   A step that reads `NOT RUN` is no answer: its reason, a `flow.toml` value the flow refuses for one, is settled on the person's word and the probe run again before anything is concluded.
   Where the upgrade section has no line naming `/research:migrate` and this is the call after a restart, the pin files the earlier session edited still uncommitted, go on from step 7.
   Where it has no such line otherwise, there is nothing to move: say so, with the release `[kit] release` names, write nothing and stop; a re-check of the setup alone, and an `instructions` step pending by itself, are `/research:init`'s.

Where something is to move, or the run goes on from step 7 after a restart, the steps 2 to 11 are in `references/steps.md` beside this file, read whole before the first of them is taken, and taken in their order.

## Rules

- Nothing is installed or moved without the person's word, and an upgrade step is shown as the command that would run.
- A project never set up is `/research:init`'s, and so are the questions of a first setup and the bringing in of what a project kept before; this skill sets nothing up.
- Nothing that exists is overwritten without the person's word: a bindings file, an instructions section, a hook block naming the kit; what is stale in one is named with the edit proposed.
- The probe is the evidence for what it reads — the pins, the upgrade steps: a step it reports pending is not talked around; a file it reports present is still read by the agent, since presence says nothing of what it holds.
- `[kit] release` moves last, and only once every step the probe listed is taken.
- The migration ends with the two checks green or the report saying which problem stands.
