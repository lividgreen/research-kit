# Migrating the research setup

`/research:migrate` moves a project that is set up for the `research` plugin to the release of the kit the machine has installed: the pins, what each release between asks of the project, the records and the index, the evidence forms, the instructions and the hooks, and `[kit] release` last.
Nothing is installed or moved without your word.
It is the [`migrate`](../../plugins/research/skills/migrate/SKILL.md) skill, which reads the probe of [the setup](init.md) and writes by that skill's references.
With another agent, ask it to upgrade research-kit in the project.
The word "migration" means this in the kit: the move to a new release.

## The pins and the upgrade steps

The project's item `pins at one tag` compares the places a project pins the kit: the hooks' `rev` in `.pre-commit-config.yaml`, the marketplace's `ref` in `.claude/settings.json`, which is to be `latest`, the branch each release moves to its tag ([Install](../install.md#following-the-releases)), and the version of each plugin of the research-kit marketplace that Claude Code installed for the project, beside the version of the plugin the probe runs from.
A probe run in a linked git worktree reads the install of the main work tree as its own, where the record names the main work tree's path, which git alone says, and the entry's clause in the item says so.
A pin file with uncommitted changes, `.claude/settings.json` or `.pre-commit-config.yaml` by `git status --porcelain`, is named, since a clone reads its committed pin.
Where no hook names the kit's repository the item says that no hook pins the kit by `rev`, and, where the project's `repo: local` hooks run the kit's scripts, that the hooks are local and no `rev` pins them, which makes the item a step: replace those hooks, named by their ids, with the kit's, pinned by `rev` at the target; the report's `kit:` line gives the version and the release tag of the plugin the probe runs from, which are no pin of the hooks.
The installed versions come from Claude Code's install record, `~/.claude/plugins/installed_plugins.json` (`CLAUDE_CONFIG_DIR` moves `~/.claude`), where the project's own entry, of scope local or project, stands over a user one.
The probe asks GitHub for the kit's latest release, with one retry after a timeout, and the item names each pin that differs from it, a marketplace at a tag or at no ref with the move to `latest`, and a plugin the project's settings enable that is not installed; where the install record is absent, under another agent or with nothing installed, it says so and compares the hooks and the marketplace alone.
Where the latest release cannot be read, offline, refused or with `RESEARCH_KIT_OFFLINE=1` set, the item says so and why, and compares the pins among themselves, against the newest of them.
The **Upgrading** paragraphs are in the kit's changelog online and in no plugin, by decision until the kit's v1.0; the agent fetches the changelog at the raw address the probe prints, reads the paragraphs of the releases in the range, and decides from the project's tree which steps apply.

The report's `upgrade` section, in the text and under `--json`, names the steps a move to another release still asks, each with its command, in the order an upgrade takes them:

| Step | What the probe reads | What it names |
| --- | --- | --- |
| `pins` | the item above | the releases from the oldest pin up to the latest whose **Upgrading** paragraphs to read in the changelog at the latest release's tag, then the steps of [Install](../install.md#following-the-releases): the `ref` edited to `latest` and the marketplace added at it where it is not there, else the marketplace updated; each plugin off the release updated; a remote hooks' `rev` set by hand on the kit's entry, or the local hooks running the kit's scripts replaced by the kit's, pinned by `rev` (an upgrade step, never a failure); then "restart the session, then read the pins again" where a step before it moves a plugin, installs one, or adds, updates or re-points the marketplace, and "read the pins again" with no restart where the hooks' `rev` or the local hooks alone change |
| `setup` | `[kit] release` in `flow.toml`, against the installed release, the plugin the probe runs from | where the marker is behind, the **Upgrading** paragraphs of each release after it up to the installed one, then the migration's verify step (step 7), which writes the marker once the steps before it are taken; where it is ahead, the project brought further on another machine, the moves of this plugin; `--` where `flow.toml` has no such line, written before v0.7.0, the `pins` step's releases from the oldest pin standing in until the marker is written, after which the `pins` step names only the releases after the installed one |
| `records` | `flow doctor` of the `flow` skill beside this one | the mechanical edits `flow doctor --fix` writes, counted by class, and the things for the hand `flow doctor` lists ([The flow](flow.md#flow-doctor)), a missing `[kit] release` among them; the optional keys a newer `init` writes that the project's `flow.toml` lacks are counted, and the names in it the flow does not read are given, as noted, never pending |
| `index` | `flow index --check` | a stale index, which `flow index` rewrites |
| `forms` | `[evidence] offered` in `flow.toml`, read by the probe itself, against the forms the flow knows, the five it ships, each bound under `[evidence.resolvers]` and each of `[evidence] forms` | pending where a known form is not in `offered`, or where the key is absent; its line names the missing forms in two groups, those in `forms` and those in neither list, its commands `flow doctor --fix` for the first and for an absent key (except where the doctor cannot write the key, `offered` over several lines or no list, no `[evidence]` table or no `forms` line in it, or line ends mixed, when the command says what to add to `flow.toml` by hand and names no doctor), and for the second to put the form to the person in one question, then `flow forms --offered FORM` (the `offered` line added by hand where the doctor cannot write the key) ([The evidence forms](init.md#the-evidence-forms)); a key commented out is a decline, and the step is ok; `--` where `flow.toml` is absent, a first setup |
| `instructions` | the `reviews part` item | pending while a project already set up has no `## Records and method` section (the earlier `Research records` named to rename, a section of its own to rename or move), and while the project has documents with a References section and no `### Reviews` part inside it, the probe's condition for asking about `### Reviews`; its command is step 5 of the setup, which the migration takes too |

The probe runs the two flow commands, which write nothing, and the probe still writes nothing; a step marked `PENDING` is to take, `NOT RUN` could not be checked and says why (no flow script beside the skill, a `flow.toml` the flow cannot read), and `--` has nothing to bring.
The pins move to the latest release, so a project whose pins agree on an older tag is shown the upgrade all the same; where the latest release cannot be read, they move to the newest tag among them.
The probe prints the changelog's raw address (`raw.githubusercontent.com/…/CHANGELOG.md`, the file a fetch reads) at the tag that ends the range of releases it names, the latest release or the installed one, and at `main` only where that is no release tag.
Where there is something to move, the steps are followed by a line naming the command: `/research:migrate`, with the pending steps, where `flow.toml` stands and a step other than `instructions` is pending, and `/research:init` where there is no `flow.toml`; a project set up and current, or with `instructions` alone pending, has no such line; under `--json` it is `upgrade.migrate`, the line or null.
The skills act on that line and name no steps of their own.
Where `formal.toml` stands at the project root, the section ends with one more line, no step of its own: the formal plugin is set up here, so run `formal probe`, and [`/formal:migrate`](../formal/migrate.md) only where that probe proposes something, which sends on to `/formal:init` what is no upgrade, since this probe reads none of that plugin's files; under `--json` it is `upgrade.formal`, the line or null.

## What it does

The session loads the `flow` skill before the migration's first flow command other than `flow check`, `flow doctor` without `--fix` and `flow init --print-instructions`.

1. Probes, and reads the whole report.
   A project never set up is `/research:init`'s, and one with nothing to move is told so, with nothing written.
   A step that reads `NOT RUN` is settled first, and the probe run again.
2. Plans in one message and asks, for each pending step, whether to take it now; in a run nobody can answer it takes none and lists each.
3. Moves the pins.
   Where that moves a plugin or the marketplace, the session stops there: it names the files it edited and tells you to restart and to call `/research:migrate` again, so that the rest is done by the new release's text and scripts.
4. Reads the **Upgrading** paragraph of each release since `[kit] release` and takes what applies on your word, then `flow doctor --fix` and the list for the hand, `flow index` where the index is stale, and the evidence forms.
   Where a paragraph changes what a word of the skills means, your `## Records and method` section is searched for that word, and a sentence that defines it the old way is named with the edit.
5. Re-reads the instructions section against what `flow init` and `library init` print now, and adds or corrects on your word.
6. Re-checks the hooks' block.
7. Runs `flow check`, `library check` and `flow state`, then moves `[kit] release`, once every step the probe listed is taken.
   A removal of findings that an **Upgrading** paragraph asks for and you leave to the checkup is no step left pending: the marker moves, and the report names the checkup.
   `[kit] release` is never moved to an earlier release: where it names a later one than the installed, it is left and the report says so.
8. Reports what was written, installed and declined, the steps left pending, and `/formal:migrate` where the formal plugin is set up and its probe proposes something.
9. Writes the log entry, or takes as its own the one `flow doctor --fix` added, and proposes one commit, `research-kit vA to vB`, or `research-kit upgrade to vB` where `[kit] release` did not move.
10. Asks whether to run [`/research:checkup`](checkup.md) now, in every run that moved the project and in no other.
11. Tells you to start a new session, since a session loads the instructions file and the plugin's skills and hooks once, at its start, so this one does not hold what the migration wrote.

[Install](../install.md#following-the-releases) says how the releases reach a machine.

## Words

- **migration** — the move of a project that is set up to a new release of the kit; `/research:migrate`.
- **pins** — the places a project pins the kit: the hooks' `rev`, the marketplace's `ref` and the version of each installed plugin; at the latest release, the skills' text and scripts are the checks' release and the newest.
- **`latest`** — the kit's branch that the release workflow moves to each release tag; a marketplace at it follows the releases and never the default branch's unreleased work.
- **`[kit] release`** — the release the project's setup was last brought to, a committed line of `flow.toml` ([The flow](flow.md#the-release-a-project-was-brought-to)).
