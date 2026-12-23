# research-kit

<img align="right" width="104" alt="research-kit logo" src="docs/assets/logo/logo.svg">

**Your agent forgets. Your research shouldn't.**

[![tests](https://github.com/lividgreen/research-kit/actions/workflows/tests.yml/badge.svg)](https://github.com/lividgreen/research-kit/actions/workflows/tests.yml)
[![release](https://img.shields.io/github/v/release/lividgreen/research-kit?display_name=tag)](https://github.com/lividgreen/research-kit/releases)
[![licence Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-blue)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23664863.svg)](https://doi.org/10.5281/zenodo.23664863)

research-kit turns a coding agent into a research partner that shows its work.
Your questions, findings and sources live in your own repository as plain Markdown, beside papers in Markdown or LaTeX: a finding names its evidence, a source says how far it was read, and a commit fails when a record does not hold together.
It is for one person working with one agent on a question that takes weeks: a study of the literature, a series of experiments, a library of Lean 4 proofs.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screenshots/hands-dark.webp">
  <img alt="The dashboard of a small project on its first day: one task in the person's hand, two questions in the agent's, and room for two more" src="docs/assets/screenshots/hands-light.webp">
</picture>

## Quick start

In Claude Code:

```text
/plugin marketplace add lividgreen/research-kit#latest
/plugin install research@research-kit
```

Then open your project and tell the agent: *"Set up research-kit in this project."*
It looks at what is there, proposes what is missing, and installs nothing before you answer.

It needs Python 3.11 or later and git.
For Codex, GitHub Copilot, Cursor and the others, see [Install in other agents](#install-in-other-agents).

## What it is like to use

You talk to the agent as you already do.

| You say | What happens |
| --- | --- |
| "At yesterday's talk someone claimed A might imply B. Keep that." | The idea is recorded, with the talk as its source. |
| "Let's look into it." | The idea becomes questions, each saying what would answer it, and tasks. |
| "Add Stuart and Humphries (1996) to the library; I read chapter 2." | The book gets a card saying you read chapter 2, and a citation of it is checked against that. |
| "What's next?" | The open work is ranked, with the reasons, and the agent takes the top of the list. |
| "Let's freeze here." | What the session found is saved, the checks run, and the work is committed for the next session. |

What it leaves in the repository is a file you can read, grep and diff.
This finding, shortened here, comes from [a small project](https://www.livid.work/blog/research-kit-by-example/) that looks for the best local LLM for an old laptop:

```yaml
id: finding-0002
state: standing
title: This machine's CPU reads RAM at about 38 GB/s, 89% of the memory's 42.7 GB/s ceiling
evidence:
- statistical:results/membw.md
references:
- question-0009
```

Rename the result it rests on, and the check on the next commit fails:

```text
records/findings/finding-0002-….md: V6 evidence statistical:results/membw.md:
results/membw.md is not in the tree
```

## Why it exists

A coding agent starts every session cold.
It asks again about things settled weeks before, a notes file drifts from what the project did, and a paper cites a work nobody read past the abstract.
Each of these happened in one research project, a series of papers with a Lean 4 library, and each became a check: [Why research-kit](docs/why.md) tells the stories.

## What is in it

The [`research` plugin](plugins/research/README.md), for any project:

- **Records** of ideas, questions, tasks and findings, one file each, and a ranked list of what to do next.
- **A library** with a card for each cited work: how far it was read, and what may be claimed from it.
- **Checks on every commit**: a state edited by hand, a broken link, a citation of a work nobody read.
- **A dashboard**, the read-only page pictured above, on localhost.
- **Reviews**: the documents against one another, one argument in depth, each claim about an outside result against its source.

The [`formal` plugin](plugins/formal/README.md), for a project with a Lean 4 library:

- **What a proof session reports is checked against the built library** before any document changes: what landed, what went missing, which new axiom came in.
- **The prompt it gets is checked** before it is sent.
- **Every Lean name your documents cite** has to exist.

Each tool is one Python script with no dependencies, and the data stays readable without the kit.

## Install in other agents

In Codex:

```sh
codex plugin marketplace add lividgreen/research-kit --ref latest
codex plugin add research@research-kit
```

In the GitHub Copilot CLI:

```sh
copilot plugin marketplace add lividgreen/research-kit#latest
copilot plugin install research@research-kit
```

[Install](docs/install.md) has Cursor, Grok Build, Factory Droid and every agent that reads [Agent Skills](https://agentskills.io), and the pre-commit hooks.
The `formal` plugin installs the same way, `formal` for `research`, and needs `lean` and `lake`.

## Does it hold up?

It runs a real research programme, whose three Lean 4 libraries are public: [classical theorems](https://github.com/lividgreen/lean-classical-upstream), [elementary cellular automata](https://github.com/lividgreen/lean-elementary-cellular-automata) and [reflective subsystems](https://github.com/lividgreen/lean-reflective-subsystems).

- **It keeps thousands of records in shape.** That project has over 2,000 records and 700 sources, and checking every record takes about two seconds.
- **A session starts light.** It opens with a summary of a few pages, not with the nine million characters behind it.
- **The papers and the proofs stay in step.** They mention Lean names more than 13,000 times, and every one exists in the built library.

What it does for the research itself is measured next: how many planted errors the checks catch, and the same work done with and without the kit.
The kit is young: it serves one person with one agent, and until 1.0 a release may change the format of the records, with the steps to move in the [changelog](CHANGELOG.md).

[Scope](docs/scope.md) says what the agent may do without asking, and how the kit compares with an issue tracker, a reference manager, a notes vault and a Lean blueprint.
[What goes online](docs/network.md) names every command that uses the network.

## Documentation

**[research-kit.livid.work](https://research-kit.livid.work)** has all of it; start with [Getting started](docs/research/getting-started.md) for a first project step by step, or [How to use](docs/how-to-use.md) for a whole research thread.

## Contributing, citing, licence

Issues and pull requests are welcome; [CONTRIBUTING.md](CONTRIBUTING.md) says what a change carries, and [SECURITY.md](SECURITY.md) how to report a vulnerability in private.
To cite the kit, use [CITATION.cff](CITATION.cff) or the DOI [10.5281/zenodo.23664863](https://doi.org/10.5281/zenodo.23664863), which resolves to the latest version.
The licence is Apache 2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)).

research-kit is not related to Apple's ResearchKit, a framework for medical studies on iOS.
