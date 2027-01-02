# The procedure of a setup

This file holds what a setup is and the steps 2 to 10 of one, and a run opens it after the probe of step 1.

<!-- markdownlint-disable MD029 -->

## What a setup is

Required, each for the reason it gives (the flow itself runs without a library, but a research project cites works):

- a git repository, since the records are tracked and the checks are commit hooks;
- `flow.toml`, the records directory and a bound log, written by `flow init --log FILE`;
- `library.toml` and the cards directory, written by `library init`, since a research project cites works and the flow's check asks the library for every cited key;
- the paragraphs both inits print, in the project's instructions file (`CLAUDE.md`, `AGENTS.md` or the agent's own), since they are what makes the next session read the records through the tool;
- where the project has documents, what its reviews hold them to, under a `### Reviews` heading at the end of the `## Records and method` section, since the `audit`, `scrutinize` and `attribution` skills read it there and no script does;
- `[kit] release` in `flow.toml`, the release the project's setup was last brought to: `flow init` writes it, the `migrate` skill's verify step moves it, and a flow script older than it refuses to write, so a project migrated on one machine is not misread on another whose plugin is behind;
- the hooks `flow-check` and `library-check`, through `prek` or `pre-commit`, since a check that runs only when remembered is not a gate.

The probe labels each item recommended, optional or information beside the required ones, ok or MISSING, and its `upgrade` section names the steps a move to another release still asks, each with its command; `references/probe.md` is what each item and each step reads, opened where a line of the report does not say enough to plan from.
The steps of that section are the `migrate` skill's, and the setup takes none of them but `instructions`, which its own step 5 covers.
Where the section holds a line naming `/research:migrate`, the setup re-checks what it covers, leaves `[kit] release` as it stands and ends by proposing that skill (step 10).

2. Plan, in one message, then ask.
   The plan is prose and carries no question list: what exists and is left alone, what will be written, what is missing with the proposal's line for each, and, in a project set up before, each pending upgrade step but `instructions` as one `/research:migrate` takes.
   Every choice among options in the setup goes through the agent's question tool where it has one, each question with its options and the recommended one first, and in the turn only where the agent has no such tool.
   Where the probe finds `flow.toml` absent, and so no records, and no documents with a References section, the idea of the project is asked first, before the other questions, which are put against it.
   Where the folder's name and what the probe found say what the project is, propose the idea in one sentence of the agent's own as the question, with the options to take it and to record no idea now; the person's own words are the tool's free-text answer.
   Where they do not say enough, propose nothing and ask for the idea in the turn, as free text, which the person may decline.
   The other questions follow in one call of the tool:
   which proposals to install, and the log's name (`WORKLOG.md` unless they say otherwise) and whether copies the project keeps by hand may be redistributed with the repository (`--kept`, no unless they say so) as its options where they are asked at all;
   where the probe's `LaTeX documents` item names some and none of `flow.toml`, `library.toml` and `formal.toml` binds them yet, which of them are the project's documents, asked once with the globs it names, and none of them, as the options, the answer filling all three (`references/first-setup.md`, "The bindings");
   whether the project has documents compiled from its findings, a part of one naming the finding it states by a label (the flow skill's "Documents compiled from findings" (`references/evidence.md`)), and which files and which heads, the heads being the lines that must name a finding (`Theorem 1`, `Lemma 2`), asked in every project where the probe's `documents compiled from findings` item reports `[documents]` unset with numbered statements found, proposing the files that item names and the heads from the statement words, and not asked where `[documents] globs` is bound or no such file exists;
   and which evidence forms the project rests results on as a matter of course, every form at a first setup, asked as `references/forms.md` says, and no question at a later run, where the plan states `[evidence] forms` as it stands and a form the probe's `forms` step names is `/research:migrate`'s to put.
   Where the probe's `instructions` item is pending for want of a `### Reviews` part, the project having documents with a References section, what its reviews hold them to (step 5) is a text to correct, not a choice among options, put after the call as `references/first-setup.md` says, "The instructions".
   Install nothing before the answer.
   In a run nobody can answer, write the project files with the defaults and list every proposal as left to the person.
3. Install what was chosen: a proposal that names a tool gives its own page, and the way to install it is this machine's, picked with the person where more than one is at hand; then run the probe again.
4. Write the bindings, where one is absent or a proposal the person took edits one: `references/first-setup.md`, "The bindings".
5. Write the instructions, where the probe's `instructions section` or `reviews part` is absent or pending: `references/first-setup.md`, "The instructions".
   Where the section exists, it is re-read whole against the project as it stands: what it lacks — `### Reviews` where it has none, an item of it a document now needs — is added on the person's word, what it says that is stale, and a sentence that restates a card, are named with the edit proposed, and nothing in it is rewritten without their word, what the file holds outside the section being the project's and left; a project with no documents yet gets `### Reviews` from a later run.
   The paragraphs to compare an existing section with are printed by `flow init --print-instructions` and `library init --print-instructions`, for the bindings as they stand, writing nothing.
6. Write the hooks, where the probe names them absent or the kit's block lacks one: `references/first-setup.md`, "The hooks"; a `rev` that is to move, and local hooks to replace, are the `pins` step's, which `/research:migrate` takes.
7. Verify.
   `flow check`, `library check`, `flow state`; a problem either reports is fixed before the report, or named in it, and one that a pending upgrade step accounts for is named as `/research:migrate`'s and left.
   `[kit] release` is left as it stands, `flow init` having written it at a first setup; run the probe once more.
8. Report.
   What was written, file by file; what was installed; what was declined, with the command to do it later; the upgrade steps the last probe names pending, with their commands; the release `[kit] release` names; the first move — `/research:whatsnext` on the project's first idea where one was minted, else capture an idea, mint a task, rank — and, where the probe found a Lean workspace, `/formal:init` as the next step; where `formal` was taken and `formal.toml` is absent, the task minted for the formal plugin, named with its title among the first moves; where `formal` was not taken and no Lean workspace is found, nothing of the plugin.
9. Propose one commit: the setup's entry in the log, headed `## TODAY — research-kit set up`, then the files the setup wrote or changed, named, and the person asked once whether to commit them with the message `research-kit set up`, as `references/first-setup.md` says, "The log entry and the commit".
10. Close.
    Where the upgrade section of the last probe holds a line naming `/research:migrate`, propose it, with the steps that line names, as the first thing to run in the next session; it is proposed and never started from here.
    Tell the person to start a new session before the project's next work, and why: a session loads the instructions file and the plugin's skills and hooks once, at its start, so this one does not hold what the setup wrote or installed.

A project that already keeps its research elsewhere — notes, a roadmap, a to-do list, a bibliography — is set up the same way first; its material is then brought into the records and the cards by `references/existing-material.md`, as its own step with its own plan and the person's word.

Where the person asks how to run a script outside the agent, from a Makefile target or a script of the project's: by its path from the project root where the skills are installed into the project, `python3 .agents/skills/flow/scripts/flow.py check` after `npx skills add` and `.claude/skills/…` likewise for Claude Code; a plugin install has no such path, its script's path changing with each release, so the project keeps no wrapper over it; the checks themselves run through the hooks.
