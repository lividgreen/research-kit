# Install

Installing takes three steps: add the plugins or the skills to your agent, ask the agent to set the project up, and let the pre-commit hooks run the checks at each commit.
The agent runs each skill's script from the skill's own directory, so nothing is installed for it; the hooks install their own copy; the requirements below are what the machine needs.

## Requirements

### The `research` plugin

- **Required**: Python 3.11 or later, standard library only, for every script; git for the project; a pre-commit runner, `prek` or `pre-commit`, for the hooks (the setup names both where neither is on PATH).
- **Recommended**: `markdownlint` (markdownlint-cli) on PATH, in which case a record write that adds a violation is reverted — with the project's configuration where one is bound or kept at the root (a `.markdownlint-cli2.*` file alone is read through `markdownlint-cli2` where that is on PATH, and otherwise the built-in rules lint, with one line saying the file is not read by `markdownlint`), else a built-in one that reads a record's `title:` as the document's title, and not as a heading for the levels and the single top-level heading (MD001 and MD025), so a body may open below `##` or hold a `#` heading (the kit bundles no linter).
- **Optional**: `pdftotext` (poppler), or any command the project names in `library.toml`, for a kept PDF's text; the `markdown` package for the dashboard's rendered bodies (paragraphs otherwise); SQLite built with FTS5 for stemmed search (whole words otherwise).
- **Optional environment variables** for the library's online commands: `LIBRARY_MAILTO`, `OPENALEX_API_KEY` and `SEMANTIC_SCHOLAR_API_KEY`; [What goes online](network.md) says where each is sent.

Lean, a prover or a build are never needed by the `research` plugin; the flow reads no declaration manifest, it asks the `formal` plugin about it.

### The `formal` plugin

Python 3.11 or later, standard library only, and git, as the `research` plugin needs; the plugin runs on its own, and where the `research` plugin is set up in the project, the `formal` setup reads its bindings and its records are the flow's. Then:

- **Required**: a Lean 4 project (a Lake workspace with its lakefile) under the project root, with `lean` and `lake` on PATH; the manifest generator, `DeclManifest.lean`, is copied into it by `/formal:init` and run there after a build.
- **Recommended**: [`elan`](https://github.com/leanprover/elan), which installs `lean` and `lake` at the toolchain the workspace pins; a Lean language server registered for the agent in the project's `.mcp.json`, such as [lean-lsp-mcp](https://github.com/oOo0oOo/lean-lsp-mcp), since the prover agent works with whatever prover tools are registered and is blind without them.

## 1. The plugins or the skills, by agent

An agent takes the kit in one of three ways: as a plugin in its own format, as an [Agent Plugins](https://agent-plugins.org) 1.0 package, or as bare [Agent Skills](https://agentskills.io).
Every route needs an agent that can run shell commands, since each skill runs its script with Python.

### Native plugins: Claude Code's format

Claude Code, Grok Build and Factory Droid read Claude Code's marketplace and plugin manifests, `.claude-plugin/marketplace.json` and each plugin's `.claude-plugin/plugin.json`, and load the whole plugin: the skills and the `formal` plugin's `prover` agent.

#### Claude Code

Add this repository as a marketplace at `latest`, the branch each release moves to its tag ([Following the releases](#following-the-releases)), then install `research`, and `formal` where the project has a prover:

```text
/plugin marketplace add lividgreen/research-kit#latest
/plugin install research@research-kit
/plugin install formal@research-kit
```

A repository enables it for everyone in its committed `.claude/settings.json`; each collaborator still installs it once, `claude plugin install research@research-kit --scope project`:

```json
{
  "extraKnownMarketplaces": {
    "research-kit": { "source": { "source": "github", "repo": "lividgreen/research-kit", "ref": "latest" } }
  },
  "enabledPlugins": { "research@research-kit": true, "formal@research-kit": true }
}
```

From Claude Code 2.1.275, `/plugin install research --marketplace lividgreen/research-kit` adds the marketplace and installs in one step.
A marketplace added so follows the default branch; the setup probe names the move to `latest`.
[Getting started](research/getting-started.md#a-fresh-project-in-claude-code) runs the same commands from the shell before Claude Code starts, so that no restart is needed, and goes on to the first setup and the first day.
The skills are then `/research:flow`, `/research:library`, `/research:dashboard`, `/research:method`, `/formal:handoff`, `/formal:land` and so on, the prover agent `formal:prover`, and a skill runs its script by the path its text gives.
The `research` plugin also brings two Claude Code hooks, which run under no other agent.
The first asks for the skill: in a project with a `flow.toml` or a `library.toml`, a session's first flow or library command is refused once, with the way out, where that tool's skill is not loaded in that session ([The flow](research/flow.md#the-hook-that-asks-for-the-skill) and [the library](research/library.md#the-hook-that-asks-for-the-skill) say how it recognises one).
The second keeps the harness's statements for [the record of runs](research/flow.md), in a project whose `flow.toml` binds `[paths] runs`: it is registered where a subagent stops (`SubagentStop`), after a dispatch (`PostToolUse` of `Agent` or `Task`) and before a Bash command that names `flow` (`PreToolUse`), and it never prints and never refuses a call.
It appends to one file a session, the spool, under `$XDG_STATE_HOME/research-kit/runs` or `~/.local/state/research-kit/runs` (`RESEARCH_KIT_STATE` names another directory): ids, model names, effort words, the harness's version, a subagent's type, a dispatch's description, its tokens and duration, and nothing of a prompt or an answer.
The spool is the machine's and no part of the repository, private to your user, and a file older than thirty days is removed.
A plugin's skills, agents and hooks load when a session starts, so restart the session after an install or an update, before the next handoff or transition; in the session that installed `formal`, the `formal:prover` agent type is not loaded yet and the `handoff` skill takes its general-purpose fallback.
The repository has no `bin/` directory on purpose: claude.ai and Cowork refuse a plugin that has one.
A plugin is updated only when its `version` changes, so every release bumps every plugin's version (see [Development](development.md#releases)), and a user runs `/plugin marketplace update research-kit` or turns auto-update on.

#### Grok Build

Grok asks to trust a plugin whose skills run code, which `--trust` grants; it loads the `prover` agent from the plugin's `agents/`, on the session's own model:

```sh
grok plugin marketplace add lividgreen/research-kit
grok plugin install research@research-kit --trust
grok plugin install formal@research-kit --trust
```

#### Factory Droid

```sh
droid plugin marketplace add 'lividgreen/research-kit#latest'
droid plugin install research@research-kit
droid plugin install formal@research-kit
```

### Agent Plugins

Each plugin's `plugin.json` and its `skills/` make an Agent Plugins 1.0 package, which the agents below read.
The format carries skills and MCP servers, so these agents load the skills; agents are outside it, and a client reads one only from a directory of its own in the plugin.
The `formal` plugin carries the `prover` there for GitHub Copilot (`com.github.copilot/agents/`), OpenHands (`dev.openhands/agents/`) and Antigravity (`com.google.antigravity/agents/`, named in its `agents.json`, with the tools Antigravity otherwise withholds from an agent); in the other agents you open the prover session yourself and give it the checked prompt.

#### Codex

Add this repository as a marketplace, then install `research`, and `formal` where the project has a prover:

```sh
codex plugin marketplace add lividgreen/research-kit --ref latest
codex plugin add research@research-kit
codex plugin add formal@research-kit
```

Each plugin's `plugin.json` (under `plugins/<plugin>/`) is its Agent Plugins manifest, and `.agents/plugins/marketplace.json` lists both; `codex plugin marketplace upgrade` refreshes the marketplace for a new release.

#### GitHub Copilot

The Copilot CLI reads the same marketplace as Claude Code:

```sh
copilot plugin marketplace add lividgreen/research-kit#latest
copilot plugin install research@research-kit
copilot plugin install formal@research-kit
```

In VS Code, add the repository to the `chat.plugins.marketplaces` setting, then install `research` and `formal` from the Extensions view (search `@agentPlugins`):

```json
{ "chat.plugins.marketplaces": ["lividgreen/research-kit"] }
```

#### Cursor

A team imports the repository as a marketplace: Dashboard, Plugins & MCPs, Team Marketplaces, Import from Repo, with `https://github.com/lividgreen/research-kit`; Cursor reads `.cursor-plugin/marketplace.json`.
On your own, copy `plugins/research`, and `plugins/formal` where the project has a prover, from a clone into `~/.cursor/plugins/local/` and run *Developer: Reload Window*; `npx skills add` installs the same skills, with `-a cursor` ([Agent Skills only](#agent-skills-only)).

#### Kiro

Clone the repository, then in the Powers panel choose *Add Custom Power*, *Import power from a folder*, and select `plugins/research`, and `plugins/formal` where the project has a prover.

#### OpenHands

OpenHands, from `openhands-sdk` 1.49.2, loads a plugin from a directory of a repository: `github:lividgreen/research-kit/plugins/research`, and `github:lividgreen/research-kit/plugins/formal` where the project has a prover.

#### Devin

Devin Desktop, which was Windsurf, and the Devin CLI install a plugin from a directory of a repository:

```sh
devin plugins install lividgreen/research-kit#plugins/research
devin plugins install lividgreen/research-kit#plugins/formal
```

#### Cline and Goose

Both load plugins from `~/.agents/plugins/`: copy `plugins/research`, and `plugins/formal` where the project has a prover, from a clone into that directory.
Cline reads nothing else, so that a repository it opens cannot load a plugin; Goose also reads a project's `.agents/plugins/`.

#### Antigravity CLI

Google's Antigravity CLI installs a plugin from a local directory: from a clone, `agy plugin install ./research-kit/plugins/research`, and `./research-kit/plugins/formal` where the project has a prover.

### Agent Skills only

OpenCode, Pi, Amp, Zed, Warp and Kilo Code read skills, not plugins.
Every one of them reads `.agents/skills/` in the project and `~/.agents/skills/`, which is where the [`skills`](https://skills.sh) CLI installs them, symlinked to one canonical copy by default (`--copy` copies instead):

Give one command a plugin, each naming the plugin's folder of the repository:

```sh
npx skills add lividgreen/research-kit/plugins/research                    # interactive: pick skills and agents
npx skills add lividgreen/research-kit/plugins/research -a opencode -a pi  # the agents to install for
npx skills add lividgreen/research-kit/plugins/research -g -y              # every project, no prompts
```

Where the project has a prover, install the `formal` plugin's skills after them, its two setup skills under names of their own:

```sh
npx skills add lividgreen/research-kit/plugins/formal --skill handoff --skill land
npx skills add lividgreen/research-kit/plugins/formal --skill init --rename formal-init
npx skills add lividgreen/research-kit/plugins/formal --skill migrate --rename formal-migrate
```

Both plugins have an `init` and a `migrate` skill, and the `skills` CLI installs a skill by its name: over the whole repository it takes the first of two and says nothing, and a plain install of the second replaces the first.
So the `research` plugin's two keep their names, and the `formal` plugin's are renamed with `--rename`.
Give `-a` and `-g` to every command alike.

Skills installed by this route before v0.20.0 have the setup under `research-init` and `formal-init`.
The renamed install above writes over the old `formal-init`; the old `research-init` stays beside `init` until you remove it, with `npx skills remove research-init` (with `-g` where it was installed so).

The scripts need Python 3.11 and run by path; this route installs no command, and the agent needs none.
The `skills` CLI's [agents table](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) lists some seventy agents with their project and global directories; `npx skills add … -a <agent>` names any of them.
Some skills run another's script, so where you pick, install them together: `handoff` with `land` (`--skill handoff --skill land`); `whatsnext`, `freeze` and `checkup` with `flow` (`--skill flow --skill whatsnext --skill freeze --skill checkup`); `attribution` with `library` (`--skill library --skill attribution`); and `migrate` with `init`, `flow` and `library` (`--skill init --skill migrate --skill flow --skill library`).

### A copy

Copy a skill directory into the project; the script inside it is self-contained, and the skill's `SKILL.md` is the whole of what the agent reads.
A copy is the one route that does not update itself.

## 2. The setup, by the agent

In Claude Code say `/research:init`; with another agent, ask it to set research-kit up in the project.
The setup probes the project and the machine, proposes what is missing, installs it only on your word, writes the bindings files, the paragraphs for the instructions file and the hooks' block, runs the checks and reports.
[The research setup](research/init.md) says what it requires, recommends and leaves optional, and [Getting started](research/getting-started.md) shows what it writes, command by command.
[Getting started](research/getting-started.md#a-fresh-project-in-claude-code) also has the first day in Claude Code, from the install in the shell to the first commit.
With a Lean workspace, `/formal:init` follows for the prover side ([The formal setup](formal/init.md)).
A project set up before moves to a new release with `/research:migrate`, and its prover side with `/formal:migrate` ([Following the releases](#following-the-releases)).

## 3. The hooks

`.pre-commit-hooks.yaml` exposes `flow-check`, `library-check` and `formal-check`, and with a prover's documents and register bound in `formal.toml`, `formal-cite`, `formal-anchors` and `formal-register`; a project pins them by `rev` and keeps no copy of the scripts:

```yaml
- repo: https://github.com/lividgreen/research-kit
  rev: <tag>
  hooks:
    - id: flow-check
    - id: library-check
    - id: formal-check   # with a prover
    - id: formal-cite    # with [documents] bound
    - id: formal-anchors # with [anchors] keys bound
    - id: formal-register # with [[register.class]] bound
```

A project whose documents pass [`library citecheck`](research/library.md#library-citecheck) may add `- id: library-citecheck` by its own choice.
It is optional, the setup does not propose it, and it needs documents bound in `library.toml`.
It reads them from the working tree, which under a hook runner holds what is staged and the untracked files.

pre-commit, or `prek`, installs the kit at the pinned tag in an environment of its own at the first run, so the hooks need no other install; the runner itself is installed as its own page says, [prek](https://prek.j178.dev/) or [pre-commit](https://pre-commit.com/), and the setup names both where neither is on PATH.
A hook runner sets aside the unstaged changes to tracked files and leaves untracked files in place, a tree that never existed, so `flow-check` and `library-check` run as `flow check --staged` and `library check --staged`: the same checks on a temporary checkout of the git index, which is what the commit holds, with a path git ignores read from the working tree ([The flow](research/flow.md#flow-check) and [The library](research/library.md#library-check) say how).
A transition's move that is not staged, or a card minted and ranked first and not yet added, is no part of the commit and fails nothing; the four `formal` hooks read the working tree, where the workspace's build is.
A project pins the kit by `rev` and moves the `rev` with the plugins ([Following the releases](#following-the-releases)).
A commit made after a transition stages the records directory whole (`git add -A` on it), and a batch of transitions is committed at once.
A session that shares a working tree with another and commits only its own paths commits from a work tree of its own, as [Several sessions in one tree](#several-sessions-in-one-tree) says.
Each check reads its bindings file at the project root; a project with no `flow.toml`, `library.toml` or `formal.toml` leaves that hook out.
A bindings file names code that runs — the reflow module, the library's command, the resolvers of `[evidence.resolvers]` and the command for a PDF's text, which the checks run, and `formal.toml`'s `[manifest] generate`, which the prover session runs — so a project's bindings are trusted as its hooks are: read them before running a check in a repository you did not write; [What runs](network.md#what-runs) lists all of it.
To update the hooks, set the kit's `rev` by hand to the latest tag from [Releases](https://github.com/lividgreen/research-kit/releases) (`pre-commit autoupdate` or `prek autoupdate` moves every repository's `rev` in the file, the others' too); the plugins follow the releases through the marketplace's `latest`, as the next section says.

The hooks are the kit's own, pinned by `rev`, whichever way the agent has the plugins: a project keeps no runner over the kit's scripts and no `repo: local` hook running them.
The migration's pins step holds the `rev` and the plugins equal; where a project's hooks are `repo: local` entries running the kit's scripts, the probe proposes, as an upgrade step and not a failure, to replace them with the block above at the installed release, and names the entries.
Where one of them runs `library citecheck`, the step names `library-citecheck` too, so that the check is not lost.

### Following the releases

A marketplace added as `lividgreen/research-kit` follows the repository's default branch, which carries merged work before its release under the last release's version, so a plugin updated from it can run text and scripts no release has, and the cache may keep an older copy of the same version.
The kit keeps a branch `latest` that the release workflow moves to each release tag, so a marketplace at `latest` follows the releases and nothing else; a project declares it once, in the form each agent documents:

| Agent | The marketplace following the releases |
| --- | --- |
| Claude Code | `claude plugin marketplace add 'lividgreen/research-kit#latest' --scope project`, which writes `"ref": "latest"` beside `"repo"` in the source of `.claude/settings.json` |
| Codex | `codex plugin marketplace add lividgreen/research-kit --ref latest` |
| GitHub Copilot | `copilot plugin marketplace add lividgreen/research-kit#latest`; in VS Code, `"lividgreen/research-kit#latest"` in `chat.plugins.marketplaces` |
| Factory Droid | `droid plugin marketplace add 'lividgreen/research-kit#latest'` |

A release then reaches the project by updating the marketplace and the plugins: in Claude Code `claude plugin marketplace update research-kit` (or auto-update turned on for the marketplace), then `claude plugin update research@research-kit --scope project` and the same for `formal@research-kit`, then a restart; then [`/research:migrate`](research/migrate.md), and [`/formal:migrate`](formal/migrate.md) where `formal probe` proposes something, bring the project to it.
The restart is literal: until it, the session runs the old skills' text against the new scripts; a session that must mint a record before its restart runs the new version's script by the path its skill gives, and the records it writes pass the new check.
The hooks pin a tag by `rev`, since pre-commit takes no branch as a pin, and the kit's `rev` is set by hand to the latest release in the project's next commit (`prek autoupdate` or `pre-commit autoupdate` moves every repository's `rev` in the file).
Where the release changes the records' model, `flow-check` at the new version fails every commit that touches a record until the records are in the new form, so the project's next commit carries the migration; a project that must commit before it runs that commit with `SKIP=flow-check` (prek and pre-commit read it) and says so in the log entry.
`flow task`, `flow state` and `flow show` run on an unmigrated tree at the new version, so the migration task is minted first; `flow doctor --fix` then writes the mechanical part of the migration and lists the rest ([The flow](research/flow.md#flow-doctor)).
Grok Build documents no ref for a marketplace, and an agent that installs from a clone or a copy holds whatever was checked out; there the plugin and the hooks move by hand.
The setup probe, run from the installed plugin, asks GitHub for the kit's latest release and says whether the marketplace follows `latest`, and whether the hooks' `rev`, the version of each plugin Claude Code installed for the project and the plugin's own version are at the latest release.
A marketplace at a tag, or at no ref, is named as off with the move to `latest`, and each other pin that is off with its step, beside the releases from the oldest pin up to the latest whose **Upgrading** paragraphs to read.
Where the latest release cannot be read, offline or refused, the probe says so and compares the pins among themselves, against the newest of them; `formal probe` says the same of the `formal` plugin ([Migrating the research setup](research/migrate.md#the-pins-and-the-upgrade-steps)).

In Claude Code the marketplace is one per machine, known by its name to every project on it, and a project pinned to a tag moves to `latest` in four steps:

1. Edit the `ref` to `latest` in every settings file that holds the marketplace's entry: the project's `.claude/settings.json`, and the user's `~/.claude/settings.json` where the user's settings declare it too.
   The `add` of the next step refuses while an entry elsewhere names another ref (`its source doesn't match its extraKnownMarketplaces entry in user or managed settings`), and writes the `ref` itself only where no other settings file carries one.
2. `claude plugin marketplace add 'lividgreen/research-kit#latest' --scope project` points the marketplace at `latest` in place, re-cloning it there.
   It answers `Marketplace 'research-kit' already on disk — declared in project settings`, which reads as a no-op while it has moved the clone.
3. `claude plugin update research@research-kit --scope project`, and the same for `formal@research-kit`, moves the project's plugins to the latest release; every other project on the machine keeps the version it installed until it runs the update itself.
4. Run the setup probe, which says whether the pins are at the latest release and what of the migration is left (`flow doctor`'s count and a stale index), and restart the session before the next transition.

Editing the `ref` in `.claude/settings.json` alone moves nothing, since `claude plugin marketplace update` refreshes the ref the machine knows.
The probe also names a pin file with uncommitted changes, since a clone of the project reads the committed pin and not the one in the working tree.

Once the plugins move by `claude plugin update`, an install record outside the repository with no history, the pins no longer say which release the project's setup was last brought to; `[kit] release` in `flow.toml` does, a committed line ([The flow](research/flow.md#the-release-a-project-was-brought-to)).
`flow init` writes it and the verify step of [`/research:migrate`](research/migrate.md) moves it, once the steps up to the installed release are taken, so the order of an upgrade is: the plugins moved and the session restarted, then `/research:migrate`, whose probe names the **Upgrading** paragraphs of each release after the marker up to the installed one and whose last step moves the marker.
A `flow.toml` written before v0.7.0 has no such line: `flow doctor` names it for the hand, and the probe counts the releases from the oldest pin until the migration writes it.
On another computer, a checkout of a project migrated elsewhere carries the newer marker while that machine's plugin is older: there the flow's scripts refuse every write and `flow check`, naming both releases and the commands that move the plugin (`claude plugin marketplace update research-kit`, `claude plugin update research@research-kit --scope project`, a restart), since an older script misreads newer records and bindings; the reads still answer, with a warning.
The hooks' `rev` is committed, so the checkout gets the tag the migrating commit moved it to and pre-commit installs it.
Where the marker is older than the plugin, nothing refuses: `flow state` says to run `/research:migrate`.
Never remove the marketplace to upgrade: `claude plugin marketplace remove research-kit` uninstalls the plugins installed from it for every project on the machine, whose settings still enable them, and deletes the project's own entry from `.claude/settings.json`.
Claude Code 2.1.318 behaves so.

### Several sessions in one tree

Where several agent sessions work in one tree, a commit takes what the index holds, another session's staged files among them, and pre-commit and prek stash the unstaged changes while the hooks run and restore them after, so one session's commit briefly reverts the files another is editing or reading; there, each session commits from a `git worktree` of its own, which takes the session's paths alone.
The hooks no longer need it to pass: they check the index, not the working tree the stash leaves.
The flow writes a session's edits into the tree it runs in, uncommitted, so the worktree's commit cannot be taken in with `git merge --ff-only`, which git refuses over those edits; the edits are copied into the worktree, committed there, and the tree's branch is moved to the commit.
`OLD` is the commit the tree stands at, `WT` the worktree's path, `PATHS` the list of paths copied and deleted in the worktree, what a transition archived among them, a move's old path and its new path both:

```sh
OLD=$(git rev-parse HEAD)
WT=../freeze-wt
git worktree add -q --detach "$WT" "$OLD"
cp -p PATH "$WT/PATH"             # each changed path; mkdir -p its folder first where it is new
rm -f "${WT:?}/${p:?}"            # each deleted or moved path, as p
git -C "$WT" add -A -- PATHS
git -C "$WT" commit -m "…"
NEW=$(git -C "$WT" rev-parse HEAD)
git update-ref refs/heads/BRANCH "$NEW" "$OLD"
git reset -q -- PATHS
git status --short -- PATHS       # prints nothing
git worktree remove "$WT"
```

The worktree is detached because the tree holds the branch.
The removal is written with `:?`, which stops an empty `WT` or `p` from reaching `rm`, and which an agent's shell safety check accepts where a plain `rm -f "$WT/$p"` in a loop is refused.
The list `PATHS` stands for is read from the new commit by `git show --name-only --no-renames --format= NEW`, one path to a line, a move's old path and its new path both: without `--no-renames` a move is listed by its new path only, and the old path then stays in the index.
The commit and the hooks see the session's paths alone.
`git update-ref` is refused where another commit moved the branch since `OLD`, and then nothing has changed in the tree.
The reset brings the index to the new commit, the files already holding its content, and the empty `git status --short -- PATHS` is the check; another session's changes still show as they did.
A session opened in a subdirectory of the repository, in its own directory with its own `.claude` settings, is gated by the same hooks at its commits, while the plugins the root's settings enable are disabled for it, since Claude Code reads a project's settings from the directory the session opened in; `claude plugin list` there shows them so.
Such a session runs the checks as the hooks do, from the root: `prek run flow-check --all-files` and `prek run library-check --all-files` (or `pre-commit run …`), and reads a failure by its code on [The flow](research/flow.md) or [The library](research/library.md) page; a transition is run by the session that holds the plugins, which draws and makes the task for the one that did the work.

### Outside the agent

A Makefile target or a CI job runs the checks through the hooks, `prek run --all-files` or `pre-commit run --all-files`, which pin the tag and need no path to the kit.
For anything else, a skill's script runs by its path from the project root where the skills are installed into the project directory: `npx skills add` puts them in `.agents/skills/`, and Claude Code reads a project's `.claude/skills/`.

```sh
python3 .agents/skills/flow/scripts/flow.py check
python3 .claude/skills/flow/scripts/flow.py check
```

The other scripts lie under their skills the same way: `library/scripts/library.py`, `dashboard/scripts/dashboard.py`, and the `formal` plugin's `land/scripts/formal.py`.
A plugin install has no such path in the project: a session loads the skill and runs its script by the path the skill gives, which changes with each release, so no file of the project names it and the project keeps no wrapper or make target over the kit's scripts; the probe's `wrappers over the kit's scripts` lists the lines that do.

research-kit installs no command and is not published to PyPI: the agent runs the scripts from their skills, and the pre-commit hooks build their own environment from this repository at the pinned tag; the `research-kit` project on PyPI is an unrelated one.
