# Development

## Layout

```text
.claude-plugin/marketplace.json   the repository as its own marketplace, listing the two plugins
.agents/plugins/marketplace.json  the same for Codex
.cursor-plugin/marketplace.json   the same for Cursor's team marketplaces (GitHub Copilot and VS Code read Claude Code's)
plugins/<plugin>/                 one plugin each: research and formal
  .claude-plugin/plugin.json      its Claude Code plugin manifest
  plugin.json                     its Agent Plugins manifest (Codex and others)
  skills/<name>/SKILL.md          one skill each; scripts/ and references/ beside it; component.toml where the
                                  skill adds pages to the dashboard
  skills/init/, skills/migrate/   each plugin's setup and migration: research's over scripts/setup.py, formal's over `formal probe`
  hooks/hooks.json, hooks/skill_hook.py, hooks/run_hook.py
                                  the research plugin's Claude Code hooks, one Python file each: the `flow` and `library` skills'
                                  check, and the harness's statements for the record of runs
  agents/<name>.md                the plugin's agents (formal: the prover session), on the session's own model
  claude-agents/<name>.md         Claude Code's copy, which its manifest names: the same text, on a model it picks
  com.github.copilot/, dev.openhands/, com.google.antigravity/
                                  the agents' copies for the Agent Plugins clients that read agents, each from its
                                  own directory (Antigravity's through agents.json, with the tools it must list)
docs/                             this documentation: the kit's pages at the top, docs/research/ and docs/formal/ one per
                                  plugin with one page per tool and the cards' specifications; CHANGELOG.md beside the README
.markdownlint.jsonc               the Markdown rules the repository's own files are held to
packaging/                        the package stub the console scripts import through
tests/run.py                      the tests
tools/release.py                  cuts a release: the version fields, the changelog, the commit and the tag
.github/workflows/tests.yml       the same tests on every push, on five Python versions, plus a wheel build
.github/workflows/changelog.yml   every pull request adds a line under the changelog's `## Unreleased`
.github/workflows/release.yml     a pushed tag v*: the tests, the GitHub Release from the changelog, `latest` moved, the website told
pyproject.toml, .pre-commit-hooks.yaml, CITATION.cff, LICENSE, NOTICE
CONTRIBUTING.md, SECURITY.md      what a change carries; how a vulnerability is reported
```

Each script is one file on purpose: a per-skill install carries the skill directory and nothing beside it.
Its selftest is a second file beside it, `flow_selftest.py` for `flow.py`, which `--selftest` runs in the script's own names and no other command reads, since Python compiles the whole of a script at each start.
The helpers the scripts share (the sentence splitter and the code-fence rule it reads by, the two setup probes' reading of the pins and of a tree's LaTeX documents, the reading of a LaTeX source's comments and verbatim blocks that `flow`, `library` and `formal` share, and the setup probe's copy of the flow's list of markdownlint configuration files) are duplicated and held byte-identical by the tests.
The package build carries the four command scripts, `flow`, `library`, `dashboard` and `formal`, from their skill directories into one package (`pyproject.toml`'s force-include), without their selftests, so the scripts stay where the skills are.

A change is welcome as an issue or a pull request; [CONTRIBUTING.md](../CONTRIBUTING.md) says what a pull request carries, and [SECURITY.md](../SECURITY.md) how a vulnerability is reported privately.

## Tests

```sh
python3 tests/run.py
```

runs each script's `--selftest` (one planted defect per rule; `formal`'s over a synthetic workspace) and checks that:

- the duplicated helpers agree;
- the three marketplaces list the two plugins, and each plugin's manifests agree on name, version and description;
- every `SKILL.md` has the frontmatter the standard asks for and names a script that exists;
- every subcommand of each CLI and every flag it takes is named in its skill, a skill's `SKILL.md` and its `references/` read together, and every skill's `metadata.version` is its plugin's;
- every file under a skill's `references/` is named in its `SKILL.md` or in a reference file that `SKILL.md` names, and every part of the `flow` skill that a skill names in the form `` `flow` skill's "X" `` or `` `flow` skill's part "X" `` is a heading of `SKILL.md` or of one reference;
- the research plugin's hook script, fed the JSON Claude Code gives it for each case: the skill loaded, the first flow or library command refused once, a command that only names a script, no `flow.toml` or `library.toml`, one tool's load not covering the other's commands, a subagent keyed apart, input it cannot read;
- the research plugin's other hook, fed the same way: a stopped subagent's, a foreground and a background dispatch's and a Bash command's line in the session's spool, a `self` line not repeated for the same context, an unbound project and input it cannot read writing nothing, old spool files removed;
- the hooks' entries, `flow check --staged` and `library check --staged`, and the two scripts' `--staged`, each selftest running it against a scratch git repository (skipped where `git` is not on PATH, run in CI);
- the shell blocks of [Getting started](research/getting-started.md) run in order in one fresh directory;
- every picture the README shows is a file of the repository, the logo among them;
- every file of `site/`, where the repository has one, follows the rules in [The website](#the-website), and the check refuses a planted file for each rule;
- every relative link of the README, `CONTRIBUTING.md`, `SECURITY.md`, this documentation and the plugins' READMEs resolves, and every repository path their prose names in backticks exists;
- [The flow](research/flow.md), [The library](research/library.md) and [The formal setup](formal/init.md) show the bindings files as each `init` writes them, the first two name every code their checks can report, and [Flow cards](research/flow-cards.md) and [Library cards](research/library-cards.md) list the fields as the tools write them.

It also runs `markdownlint` over the repository's Markdown with `.markdownlint.jsonc` where it is on PATH, and `claude plugin validate --strict` where the Claude CLI is on PATH.
The selftests run at once and beside the other checks, as many as the machine has processors, the flow's in three shares (`flow.py --selftest 1/3`); their lines are printed last.
Nothing the tests run asks the network: they set `RESEARCH_KIT_OFFLINE=1`, which keeps the two setup probes from asking GitHub for the latest release, and the probes' selftests answer that request with stand-ins.
The flow's selftest runs under a stand-in linter that starts no process and reports no violation; the real `markdownlint`, under the built-in configuration, runs only in the cases that test linting, which print a line saying they are skipped where `markdownlint` is not on PATH (the cases that need it fail without it in CI, `CI` set, where the workflows install it).
It ends by printing how many times it started the linter and the seconds spent there.
`python3 tests/run.py --no-selftests` runs the rest, which is what `tools/release.py` runs.
The workflow in `.github/workflows/tests.yml` runs the same on every push and pull request, on every Python release from 3.11, the oldest the scripts accept, to 3.15, the newest, then builds the wheel the hooks install and runs each of its four console scripts.
A checkout's hooks are tried in a project with `prek try-repo /path/to/research-kit flow-check --all-files` (or `pre-commit try-repo`); the package is the hooks' alone, and its console scripts import the skills' scripts the wheel build carries into it, so an editable install does not work.
A checkout's plugins are tried in Claude Code by adding the checkout as a marketplace by its path, `/plugin marketplace add /path/to/research-kit`, which takes the name `research-kit` the released marketplace has.
A trial install can stay in `~/.claude/plugins/cache/research-kit/<plugin>/<version>/`, and Claude Code reuses a cached copy whose version matches, so a release carrying the version the trial carried would run the trial's files: after a trial, remove the marketplace (`/plugin marketplace remove research-kit`) and delete `~/.claude/plugins/cache/research-kit` before adding the released one.

### Which run belongs to whom

The full tests are one run among several, so each run has its owner:

- the builder runs `python3 tests/run.py` once, before opening the pull request;
- the reviewer runs the selftest of the scripts the pull request touches, not the whole tests;
- the pull request's jobs run everything, on each Python version, and so does the job at the tag, which is the gate of the Release;
- `tools/release.py` runs the checks of the versions and the manifests, with no selftest.

## Releases

A release is a tag, cut on a clean `main` by one command:

```sh
python3 tools/release.py 0.2.0            # --date YYYY-MM-DD for another day than today, --dry-run to see the files first
git push --atomic origin main v0.2.0
```

The script writes the version into each plugin's `.claude-plugin/plugin.json` and `plugin.json`, the `metadata.version` of each of its skills, and research-kit's `pyproject.toml`; Claude Code refreshes an installed plugin only when the manifest's `version` changes.
It turns the changelog's `## Unreleased` heading into the tag and the date (`## v0.2.0 — 2026-11-30`, the heading opening with the tag), runs the tests without the selftests (`tests/run.py --no-selftests`: the version fields, the manifests, the skills and the documentation), commits and tags.
Then it opens a fresh `## Unreleased` in a second commit, after the tag, so the changelog the website publishes at the tag carries no empty heading.
It refuses an empty `## Unreleased`, a version not above the last release, an existing tag, a dirty tree or another branch, and a failed check leaves nothing committed; it pushes nothing, and the atomic push sends both commits and the tag or none of them.
The tests hold the version fields equal to each other and to the changelog's last release, and every changelog heading to `## Unreleased` or `## vX.Y.Z — YYYY-MM-DD`.
The marketplace entry carries no version of its own.
The release workflow then moves the branch `latest` to the tag, by a fast-forward, so a marketplace at `latest` follows the releases ([Install](install.md#following-the-releases)); a resend for an older tag leaves it where it is.
The tag is what a project's remote hooks pin (pre-commit's `rev`) and what Zenodo archives; no file names the current version outside those version fields and the changelog's headings; a past release named as history is allowed.

The pushed tag starts `.github/workflows/release.yml`, which does the rest: it runs the full tests at the tag, which are the gate of the Release, refuses a tag that is not the version the manifests carry, creates the GitHub Release titled with the tag and with the tag's section of `CHANGELOG.md` as its notes (no section, no release), and tells the website's repository, which records the release on the project card and publishes the documentation at the tag.
Run by hand with a tag, the workflow creates a Release that is missing and resends the announcement for one that exists.
The announcement needs the repository secret `WWW_DISPATCH_TOKEN`, a fine-grained token with contents write on `lividgreen/www.livid.work` and nothing else.

## The website

[research-kit.livid.work](https://research-kit.livid.work) is this repository's Markdown at the latest tag, rendered by the `www.livid.work` repository (a private repository), with the files of `site/` beside it where there are any; nothing here builds or configures it.
What it renders:

| Repository path | Route | Notes |
| --- | --- | --- |
| `docs/index.md` | `/` | The site's home page |
| `docs/README.md` | `/docs/` | Also the navigation: its link list, one line per document with the title, the file and a description, gives the order and labels of the documentation |
| `docs/<name>.md`, `docs/<plugin>/<name>.md` | `/docs/<name>/`, `/docs/<plugin>/<name>/` | A page `docs/README.md` does not list is rendered all the same and appended to the navigation |
| `CHANGELOG.md` | `/changelog/` | Linked from the version in the header |
| `plugins/<plugin>/README.md` | `/plugins/<plugin>/` | |
| `plugins/<plugin>/skills/<skill>/SKILL.md` | `/plugins/<plugin>/skills/<skill>/` | The frontmatter's `name` and `description` feed the skills list of the navigation |
| `docs/project-card.md` | not rendered | The project's card on [www.livid.work](https://www.livid.work/projects/research-kit/), copied there at each release with its links rewritten; the tests hold it to the card's rules |
| `site/**` | the same path without `site` | Optional; served as it is, not rendered: `site/demo/index.html` is `/demo/` |
| anything else, `README.md` included | not rendered | A relative link to it is rewritten to the file on GitHub at the tag; an image to its raw URL |

On every page the first heading is the page title, removed from the body, and every page also exists as `<route>.md`, the source file as is.
`README.md` is GitHub's front page and is not rendered: it follows README conventions, with the badges and the install commands, and points at the site; `docs/index.md` is the site's home and carries no badges.
The card's rules are the website's project convention: a front matter with `title`, `summary`, `tags` and `status`, a body starting at a level-2 heading, and relative links.
So the documents link each other by relative path only, as the tests already require (every relative link must resolve), and carry no HTML; the README alone does, for its logo and the dashboard's picture in light and dark, which Markdown cannot say; `docs/README.md` does not list `index.md`, which the site's header links; a document is added to the site by a line in `docs/README.md`, whose sections order the list by the kit and then by plugin while the site's navigation is that list flat, so a page's label says what it is of (`The formal setup`).

### Pages served as they are

`site/`, a folder the repository need not have, is for what a rendered page cannot be: a demo, a form, a page with a look of its own.
The documentation stays in Markdown: a file of `site/` gets no header, navigation, `.md` copy, line in `llms.txt`, sitemap entry or count of its views, and a document links to it by its full URL, since a relative link goes to the file on GitHub.
The rules are the website's project convention, and a file that breaks one of the first three stops the release on the website's side, with nothing published until the next tag, so the tests refuse it first:

- at the root of `site/`, no name the website keeps: `index.*`, `404.*`, `og.*`, `docs`, `changelog` and `plugins` as a directory or with any extension, `robots.txt`, `llms*.txt`, `sitemap*`, `favicon.svg`, `logo.svg`, and any name that starts with `_`; below a directory of its own any name is free;
- no symbolic link, and no hidden file outside `.well-known/`;
- no file over 25 MiB;
- scripts, styles, fonts and what a script fetches come from the site's own host, with no inline script and no event handler attribute, which the site's response headers block; an inline `<style>` works;
- images come from the site's own host, `https://*.livid.work` or `https://raw.githubusercontent.com`, and no `data:` address loads as an image, a script, a style or a font;
- audio and video come from the site's own host, and nothing loads in a frame, an `<object>` or an `<embed>`, a page of the site included;
- no form is submitted, to any address: a script sends what it holds with `fetch`, to the site's own host.

The tests read the last four rules in the HTML and the CSS; what a script does when it runs they do not see.
