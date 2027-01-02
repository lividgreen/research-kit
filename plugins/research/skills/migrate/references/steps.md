# The steps of a migration

This file holds the steps 2 to 11 of a migration, and a run opens it where the probe of step 1 finds something to move.

<!-- markdownlint-disable MD029 -->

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
