---
name: migrate
description: Moves a project that is set up for the research plugin to the installed release of research-kit — the pins, what each release between asks of the project, the records and the index, the evidence forms, the instructions and the hooks — and moves `[kit] release` last. Use as `/research:migrate`, or when asked to upgrade or update research-kit in a project, or to bring a project's records and bindings to a new release. Probes with `scripts/setup.py probe` of the `init` skill, whose `upgrade` section names the pending steps, takes each only on the person's word, stops for a restart where the plugin itself moved, verifies, writes the log entry, proposes one commit, asks whether to run `/research:checkup` and tells the person to start a new session. When the person says 'update the research setup', 'upgrade research-kit' or 'migrate the project', they mean this skill — call it every time, even if it ran earlier in the session, and take every step.
license: Apache-2.0
compatibility: Python 3.11 or later, standard library only, for `scripts/setup.py` of the `init` skill; git for the project; the `init`, `flow` and `library` skills beside this one, whose scripts and references the migration reads.
metadata:
  version: "0.20.0"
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
2. Plan, in one message, then ask.
   The plan is prose and carries no question list: the release `[kit] release` names and the installed one, each pending upgrade step with its commands and the releases whose **Upgrading** paragraphs to read first, and what exists and is left alone.
   Every choice among options in the migration goes through the agent's question tool where it has one, each question with its options and the recommended one first, and in the turn only where the agent has no such tool.
   The questions go in one call of the tool: for each pending step, whether to take it now; and, where the probe's `forms` step names a form as in neither list, that form alone, with no question where that step is ok or only writes `offered` through `flow doctor --fix` (`references/forms.md` of the `init` skill).
   Where the probe's `instructions` step is pending for want of a `### Reviews` part, what the project's reviews hold its documents to is put after the call, as `references/first-setup.md` of the `init` skill says, "The instructions".
   Take no step before the answer.
   In a run nobody can answer, take no step and list each, with its commands, as left to the person.
3. Move the pins, where the `pins` step is pending: its commands in their order, the **Upgrading** paragraphs it names read first, and local hooks replaced by the kit's block as `references/first-setup.md` of the `init` skill says, "The hooks".
   Where the step ends with "restart the session, then read the pins again", a command before it having moved a plugin or the marketplace, the session stops there: it names the files the step edited, tells the person to restart the session and to call `/research:migrate` again, and takes no further step, so that the rest is done by the new release's text and scripts.
   Where it ends with "read the pins again", the hooks' `rev` or the local hooks alone having moved, run the probe again and go on.
4. Bring the records and the bindings to the release.
   Fetch the changelog at the raw address the `setup` step prints, read the **Upgrading** paragraph of each release after the marker up to the installed one, and decide from the project's tree which of their steps apply; each is taken on the person's word.
   Where a paragraph changes what a word of the skills means, the project's `## Records and method` is searched for that word, and a sentence that defines it the old way is named with the edit.
   Then the `records` step: `flow doctor --fix` writes the mechanical edits and refreshes the index, and each thing for the hand that `flow doctor` lists is settled from its line (the `flow` skill's `references/project.md`); the optional keys the step notes that a newer `init` writes are named, and written on the person's word.
   A proposal of the probe that edits a bindings file is taken as `references/first-setup.md` of the `init` skill says, "The bindings".
   Then `flow index` where the `index` step is still pending, and the `forms` step, by `references/forms.md` of the `init` skill; where the person takes `formal` there and `formal.toml` is absent, what follows is as `references/first-setup.md` of the `init` skill says, "The bindings".
5. Re-check the instructions: `references/first-setup.md` of the `init` skill, "The instructions".
   The section is re-read whole against the project as it stands and against the paragraphs `flow init --print-instructions` and `library init --print-instructions` print, writing nothing: what it lacks is added on the person's word, what is stale, and a sentence that restates a card, are named with the edit proposed, a sentence naming a command the release no longer has and a section that does not say where the project's decisions go among them, and nothing in it is rewritten without their word, what the file holds outside the section being the project's and left.
   The probe's `instructions` step names this as step 5 of the setup, whose text it is.
6. Re-check the hooks: `references/first-setup.md` of the `init` skill, "The hooks", the kit's block re-checked for a hook it lacks and the index staged first where step 4 re-rendered it.
7. Verify.
   `flow check`, `library check`, `flow state`; a problem either reports is fixed before the report, or named in it.
   Then, once the steps the probe listed are taken, move `[kit] release` in `flow.toml` to the probe's installed release (the `kit:` line's tag), on the person's word as every bindings edit is, or add the line where `flow.toml` lacks it; run the probe once more, whose `setup` step reads ok.
   Where the comment `flow init` wrote over that line names a command the installed release no longer has, it is corrected in the same edit.
   A step left pending leaves the marker where it is, so the next run names the paragraphs again.
   A removal of findings that an **Upgrading** paragraph asks for and the person leaves to the checkup is no step left pending: the marker moves, and the report names the checkup.
   `[kit] release` is never moved to an earlier release: where it names a later one than the installed, it is left and the report says so.
8. Report.
   What was written, file by file; what was installed; what was declined, with the command to do it later; the upgrade steps left pending, with their commands; the release `[kit] release` now names; the task minted for the formal plugin, where step 4 minted one; and, where the probe's upgrade section ends with the line on `formal.toml`, `formal probe` and `/formal:migrate` as the next step, as that line says.
9. Propose one commit.
   Where the records step's `flow doctor --fix` added an entry of today at the top of the log, that entry is the migration's: its heading becomes the migration's, its State paragraph and the sentence on it are corrected where the migration's other steps made it false (a State the doctor wrote for a log that held none is replaced by the one for such a log), its own sentence and its list of classes go under `**Migration.**`, and the paragraphs it lacks are added by hand; no second entry is written.
   Where the doctor added none and a log is bound, the migration's entry is written first.
   The entry, the files named and the one question are as `references/first-setup.md` of the `init` skill says, "The log entry and the commit".
   The heading and the message are `research-kit vA to vB` where the migration moved `[kit] release`, and `research-kit upgrade to vB` where it did not, B the installed release.
   The pin files the `pins` step edited before a restart, which the probe's `pins at one tag` item names as differing from the commit, are among the files named.
10. Ask about the checkup.
    One question, through the agent's question tool where it has one: whether to run `/research:checkup` now, on the records as the migration left them; on a yes it is called next, and on a no the report says that it can be called at any time.
    It is asked in every run that moved the project, one that took a step of the upgrade or finished one begun before a restart, and in no other: a run that stopped at step 1 or step 3, or took no step, asks nothing.
11. Tell the person to start a new session, and why: a session loads the instructions file and the plugin's skills and hooks once, at its start, so this one does not hold what the migration wrote; where the checkup runs, after it.

## Rules

- Nothing is installed or moved without the person's word, and an upgrade step is shown as the command that would run.
- A project never set up is `/research:init`'s, and so are the questions of a first setup and the bringing in of what a project kept before; this skill sets nothing up.
- Nothing that exists is overwritten without the person's word: a bindings file, an instructions section, a hook block naming the kit; what is stale in one is named with the edit proposed.
- The probe is the evidence for what it reads — the pins, the upgrade steps: a step it reports pending is not talked around; a file it reports present is still read by the agent, since presence says nothing of what it holds.
- `[kit] release` moves last, and only once every step the probe listed is taken.
- The migration ends with the two checks green or the report saying which problem stands.
