---
name: research-init
description: Sets a project up for the research plugin — the flow, the reference library, the instructions paragraphs and the pre-commit hooks — and checks an existing setup. Use as `/research:research-init`, or when asked to set up research-kit, the flow or the library in a project, or to bring a project's existing notes, plans and bibliography into the records and the cards. Probes the project and the machine with `scripts/setup.py probe`, which also holds the pins to the kit's latest release and names the pending upgrade steps, proposes what is missing and installs it only on the person's word, re-checks on every run what exists, adds what is missing and rewrites nothing without the person's word, and reports what was written, installed and declined. When the person says 'setup the research', 'check the research setup' or 'update the research setup', they mean this skill — call it every time, even if it ran earlier in the session, and take every step.
license: Apache-2.0
compatibility: Python 3.11 or later, standard library only, for `scripts/setup.py`; git for the project; a pre-commit runner (`prek` or `pre-commit`) for the hooks, proposed when absent; the `flow` and `library` skills beside this one, whose scripts the setup runs.
metadata:
  version: "0.19.3"
  script: scripts/setup.py
---

# Setting a project up

The setup is what the flow needs to run as the skills describe it, and the probe says which parts the project has.
`scripts/setup.py` beside this file is the probe, its selftest in `setup_selftest.py` beside it; it writes nothing and installs nothing.
The writes are the `flow` and `library` skills' own `init` commands, run through their scripts (`scripts/flow.py` and `scripts/library.py` beside those skills), and the edits below.

## What a setup is

Required, each for the reason it gives (the flow itself runs without a library, but a research project cites works):

- a git repository, since the records are tracked and the checks are commit hooks;
- `flow.toml`, the records directory and a bound log, written by `flow init --log FILE`;
- `library.toml` and the cards directory, written by `library init`, since a research project cites works and the flow's check asks the library for every cited key;
- the paragraphs both inits print, in the project's instructions file (`CLAUDE.md`, `AGENTS.md` or the agent's own), since they are what makes the next session read the records through the tool;
- where the project has documents, what its reviews hold them to, under a `### Reviews` heading at the end of the `## Records and method` section, since the `audit`, `scrutinize` and `attribution` skills read it there and no script does;
- `[kit] release` in `flow.toml`, the release the setup last brought the project to: `flow init` writes it, the verify step (step 7) moves it, and a flow script older than it refuses to write, so a project migrated on one machine is not misread on another whose plugin is behind;
- the hooks `flow-check` and `library-check`, through `prek` or `pre-commit`, since a check that runs only when remembered is not a gate.

The probe labels each item recommended, optional or information beside the required ones, ok or MISSING, and its `upgrade` section names the steps a move to another release still asks, each with its command, in the order an upgrade takes them: `pins`, `setup`, `records`, `index`, `forms`, `instructions`; `references/probe.md` is what each item and each step reads, opened where a line of the report does not say enough to plan from.
The **Upgrading** paragraphs are in the kit's changelog online and in no plugin, by decision until the kit's v1.0: the agent fetches the changelog at the raw address the probe prints and reads the paragraphs of each release the `pins` step names.

## The procedure

The session loads the `flow` skill before the setup's first flow command other than `flow check`, `flow doctor` without `--fix` and `flow init --print-instructions`, which the skill's hook lets run before it: `flow doctor --fix`, step 7's `flow state` or step 9's log entry, whichever comes first.

1. Probe.
   Run the probe with the project root as the working directory: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/research-init/scripts/setup.py probe` under Claude Code, this skill's own `scripts/setup.py` by its full path under any other agent (`--root DIR` for another project; `--json` for the same as data) and read the whole report: the environment, the project with its pins, the kit's version and layout, the proposals, the upgrade steps, the coverage line.
2. Plan, in one message, then ask.
   The plan is prose and carries no question list: what exists and is left alone, what will be written, what is missing with the proposal's line for each, and, in a project set up before, each pending upgrade step with its commands and the releases whose **Upgrading** paragraphs to read first.
   Every choice among options in the setup goes through the agent's question tool where it has one, each question with its options and the recommended one first, and in the turn only where the agent has no such tool.
   Where the probe finds `flow.toml` absent, and so no records, and no documents with a References section, the idea of the project is asked first, before the other questions, which are put against it.
   Where the folder's name and what the probe found say what the project is, propose the idea in one sentence of the agent's own as the question, with the options to take it and to record no idea now; the person's own words are the tool's free-text answer.
   Where they do not say enough, propose nothing and ask for the idea in the turn, as free text, which the person may decline.
   The other questions follow in one call of the tool:
   which proposals to install, with the pins step among them, and the log's name (`WORKLOG.md` unless they say otherwise) and whether copies the project keeps by hand may be redistributed with the repository (`--kept`, no unless they say so) as its options where they are asked at all;
   where the probe's `LaTeX documents` item names some and none of `flow.toml`, `library.toml` and `formal.toml` binds them yet, which of them are the project's documents, asked once with the globs it names, and none of them, as the options, the answer filling all three (`references/first-setup.md`, "The bindings");
   whether the project has documents compiled from its findings, a part of one naming the finding it states by a label (the flow skill's "Documents compiled from findings" (`references/evidence.md`)), and which files and which heads, the heads being the lines that must name a finding (`Theorem 1`, `Lemma 2`), asked in every project where the probe's `documents compiled from findings` item reports `[documents]` unset with numbered statements found, proposing the files that item names and the heads from the statement words, and not asked where `[documents] globs` is bound or no such file exists;
   which evidence forms the project rests results on as a matter of course, asked as "The evidence forms' options" below says: every form at a first setup, a form alone where the probe's `forms` step names it as in neither list, and no question where that step is ok or only writes `offered` through `flow doctor --fix`;
   and, where an upgrade step is pending, whether to take it now.
   Where the probe's `instructions` item is pending for want of a `### Reviews` part, the project having documents with a References section, what its reviews hold them to (step 5) is a text to correct, not a choice among options: after the call it is put in prose, proposed from the documents, which the agent reads first, with which documents a review may correct in the session and which it reports and asks first about, and the gates an audit runs first, by name, where they are more than the hooks, and the person answers in their own words.
   Install nothing before the answer.
   In a run nobody can answer, write the project files with the defaults and list every proposal as left to the person.
3. Install what was chosen: a proposal that names a tool gives its own page, and the way to install it is this machine's, picked with the person where more than one is at hand; then run the probe again.
4. Write the bindings, where one is absent or a proposal the person took edits one: `references/first-setup.md`, "The bindings".
5. Write the instructions, where the probe's `instructions section` or `reviews part` is absent or pending: `references/first-setup.md`, "The instructions".
   Where the section exists, it is re-read whole against the project as it stands: what it lacks — `### Reviews` where it has none, an item of it a document now needs — is added on the person's word, what it says that is stale, and a sentence that restates a card, are named with the edit proposed, and nothing in it is rewritten without their word, what the file holds outside the section being the project's and left; a project with no documents yet gets `### Reviews` from a later run.
   The paragraphs to compare an existing section with are printed by `flow init --print-instructions` and `library init --print-instructions`, for the bindings as they stand, writing nothing.
6. Write the hooks, where the probe names them absent or their `rev` moves: `references/first-setup.md`, "The hooks".
7. Verify.
   `flow check`, `library check`, `flow state`; a problem either reports is fixed before the report, or named in it.
   Then, once the steps the probe listed are taken, move `[kit] release` in `flow.toml` to the probe's installed release (the `kit:` line's tag), on the person's word as every bindings edit is, or add the line where `flow.toml` lacks it; run the probe once more, whose `setup` step reads ok.
   A step left pending leaves the marker where it is, so the next run names the paragraphs again.
8. Report.
   What was written, file by file; what was installed; what was declined, with the command to do it later; the upgrade steps left pending, with their commands; the release `[kit] release` now names; the first move — `/research:whatsnext` on the project's first idea where one was minted, else capture an idea, mint a task, rank — and, where the probe found a Lean workspace, `/formal:formal-init` as the next step; where `formal` was taken and `formal.toml` is absent, the task minted for the formal plugin, named with its title among the first moves; where `formal` was not taken and no Lean workspace is found, nothing of the plugin.
9. Propose one commit.
   Where the records step's `flow doctor --fix` added an entry of today at the top of the log, that entry is the setup's: its heading becomes the setup's below, its State paragraph and the sentence on it are corrected as below where the setup's other steps made it false (a State the doctor wrote for a log that held none is replaced by the one below for such a log), its own sentence and its list of classes go under `**Setup.**`, and the paragraphs below that it lacks are added by hand; no second entry is written.
   Where the doctor added none and a log is bound, write the setup's entry first: one entry of today in a scratch file, added with `flow log add FILE`, headed `## TODAY — research-kit vA to vB`, or `## TODAY — research-kit set up`, the commit's message below; it opens with the previous entry's State paragraph, the sentences the setup itself made false corrected and nothing else of it changed, and the sentence "The State paragraph above is the previous entry's, carried forward unchanged.", or, where any was corrected, "The State paragraph above is the previous entry's, carried forward with what this setup made false corrected: WHICH.", each correction named; or, where the log holds none, a State paragraph saying that the project was set up and which cards are held; then a paragraph `**Setup.**` naming each step the setup applied by the probe's item, and what the checks of step 7 changed, each record by its id, the ids in ranges where they run.
   The log is among the files named for the commit.
   `flow state --check` then fails on that entry, of today and holding no Freeze paragraph, until the next freeze adds one; the setup is no freeze and adds none.
   Name the files the setup wrote or changed, by path, and ask the person once, through the agent's question tool where it has one, whether to commit them, with the message `research-kit vA to vB` where the setup moved `[kit] release`, A the marker it stood at and B the release it was moved to, the two tags as the probe printed them, and `research-kit set up` otherwise, a first setup included; on a yes, stage those files alone and commit.
   Files the person had changed before the setup, or the setup left alone, are never staged.
   Where records the setup did not write sit uncommitted, the index committed with the setup is the one rendered from the committed records, by the detached-worktree recipe of the `freeze` skill's step 6.
   The setup initialises no repository unasked: where the folder is none, say so in the report and leave the commit.
   Where the commit is declined, or the hooks fail it, the files stay written and the report names them.

A project that already keeps its research elsewhere — notes, a roadmap, a to-do list, a bibliography — is set up the same way first; its material is then brought into the records and the cards by `references/migration.md`, as its own step with its own plan and the person's word.

Where the person asks how to run a script outside the agent, from a Makefile target or a script of the project's: by its path from the project root where the skills are installed into the project, `python3 .agents/skills/flow/scripts/flow.py check` after `npx skills add` and `.claude/skills/…` likewise for Claude Code; a plugin install has no such path, its script's path changing with each release, so the project keeps no wrapper over it; the checks themselves run through the hooks.

## The evidence forms' options

`flow.toml` records the forms put to the person in `[evidence] offered`, a list.
The probe's `forms` step is pending where a form the flow knows, the five it ships and each bound under `[evidence.resolvers]`, is not in `offered`, or where the key is absent.
The question asks which forms the project rests results on as a matter of course, and says that a rare finding outside them is an exception, a note the person directs (the `flow` skill's "Evidence and trust" (`references/evidence.md`)):

- at a first setup every form is put to the person as `references/forms.md` says, and `offered` is written with them;
- at a later run, where every known form is in `offered`, no question is asked: the plan states `[evidence] forms` as it stands and that it is changed on the person's word in `flow.toml`, and that `offered` records the forms put to the person and accepts nothing, `forms` alone deciding what a finding may rest on;
- where a form is in `forms` and not in `offered`, the person has accepted it: `flow doctor --fix` adds it to `offered` with no question;
- where a form is known, in neither list, that form alone is put to the person, in one question, and `flow forms --offered FORM` records it whatever the answer;
- where the key is absent, a project set up before it was written, `flow doctor --fix` writes it with every form the flow knows and the agent asks nothing, the person having been asked at v0.14.0.

How the question is put and what each option says is `references/forms.md`.

## Rules

- Nothing is installed without the person's word, and a proposal or an upgrade step is shown as the command that would run.
- Every run re-checks everything the setup covers that exists — the bindings files, the instructions section, the hook block — against the project as it stands, and adds what is missing; a project set up before is set up again the same way, never taken as done because its files are present.
- The instructions state no card, and no description of what the project is about; a sentence that restates one is named at the re-check, never rewritten unasked.
- The instructions say where the project's decisions go, since no record holds one; a section that does not say it is named at the re-check, with the place proposed.
- Nothing that exists is overwritten without the person's word: a bindings file (`--force` only when they ask), an instructions section, a hook block naming the kit; what is stale in one is named with the edit proposed.
- The probe is the evidence for what it reads — the machine, which files are present, the pins, the upgrade steps: a required item it reports missing is not talked around; a file it reports present is still read by the agent, since presence says nothing of what it holds.
- The setup ends with the two checks green or the report saying which problem stands.
