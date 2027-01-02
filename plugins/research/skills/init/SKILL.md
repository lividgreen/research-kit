---
name: init
description: Sets a project up for the research plugin — the flow, the reference library, the instructions paragraphs and the pre-commit hooks — and checks an existing setup. Use as `/research:init`, or when asked to set up research-kit, the flow or the library in a project, or to bring a project's existing notes, plans and bibliography into the records and the cards. Probes the project and the machine with `scripts/setup.py probe`, proposes what is missing and installs it only on the person's word, re-checks on every run what exists, adds what is missing and rewrites nothing without the person's word, takes no step of a move to another release and proposes `/research:migrate` where the probe names one pending, and reports what was written, installed and declined. When the person says 'setup the research' or 'check the research setup', they mean this skill — call it every time, even if it ran earlier in the session, and take every step.
license: Apache-2.0
compatibility: Python 3.11 or later, standard library only, for `scripts/setup.py`; git for the project; a pre-commit runner (`prek` or `pre-commit`) for the hooks, proposed when absent; the `flow` and `library` skills beside this one, whose scripts the setup runs.
metadata:
  version: "0.20.1"
  script: scripts/setup.py
---

# Setting a project up

The setup is what the flow needs to run as the skills describe it, and the probe says which parts the project has.
`scripts/setup.py` beside this file is the probe, its selftest in `setup_selftest.py` beside it; it writes nothing and installs nothing.
The writes are the `flow` and `library` skills' own `init` commands, run through their scripts (`scripts/flow.py` and `scripts/library.py` beside those skills), and the edits below.
This skill is the first setup of a project, the re-check of one already set up and the bringing in of what the project kept before; the move of a project that is set up to another release is the `migrate` skill's (`/research:migrate`), which reads the same probe.

## The procedure

The session loads the `flow` skill before the setup's first flow command other than `flow check`, `flow doctor` without `--fix` and `flow init --print-instructions`, which the skill's hook lets run before it: step 7's `flow state` or step 9's log entry, whichever comes first.

1. Probe.
   Run the probe with the project root as the working directory: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/init/scripts/setup.py probe` under Claude Code, this skill's own `scripts/setup.py` by its full path under any other agent (`--root DIR` for another project; `--json` for the same as data) and read the whole report: the environment, the project with its pins, the kit's version and layout, the proposals, the upgrade steps, the coverage line.

What a setup is and the steps 2 to 10 are in `references/procedure.md` beside this file, read whole after the probe.

## Rules

- Nothing is installed without the person's word, and a proposal is shown as the command that would run.
- Every run re-checks everything the setup covers that exists — the bindings files, the instructions section, the hook block — against the project as it stands, and adds what is missing; a project set up before is set up again the same way, never taken as done because its files are present.
- No step of a move to another release is taken here: the pins, the **Upgrading** paragraphs, `flow doctor --fix` and `[kit] release` are `/research:migrate`'s, proposed at the end and never run unasked.
- The setup proposes no checkup of the records: `/research:checkup` is the person's to call, and `/research:migrate` is what asks about it; a contradiction or a record the re-check happens to see is named and left.
- The instructions state no card, and no description of what the project is about; a sentence that restates one is named at the re-check, never rewritten unasked.
- The instructions say where the project's decisions go, since no record holds one; a section that does not say it is named at the re-check, with the place proposed.
- Nothing that exists is overwritten without the person's word: a bindings file (`--force` only when they ask), an instructions section, a hook block naming the kit; what is stale in one is named with the edit proposed.
- The probe is the evidence for what it reads — the machine, which files are present, the pins, the upgrade steps: a required item it reports missing is not talked around; a file it reports present is still read by the agent, since presence says nothing of what it holds.
- The setup ends with the two checks green or the report saying which problem stands.
