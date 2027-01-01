# research: a coding agent's research records and references

A plugin for Claude Code and other coding agents that keeps a research project's ideas, questions, tasks, findings and cited works as checked Markdown files in the project's own repository.

The record side of research-kit: what a research project keeps in its own repository so that a coding agent works from it instead of from memory.
Ideas, questions, tasks and findings are Markdown records the `flow` command moves through their states; the works the project cites are cards in a library that records how far each was read; a dashboard shows both; a checkup says whether the records still hold research; three reviews hold the documents to one another, an argument to its premises and a claim to its source; three working rules say how the agent reviews, designs and debugs.
It needs nothing else, and the [`formal` plugin](../formal/README.md) builds on it for a project with a Lean 4 library.

In Claude Code it installs from the marketplace at `latest`, the branch that follows the releases; [Install](../../docs/install.md) covers every other agent:

```text
/plugin marketplace add lividgreen/research-kit#latest
/plugin install research@research-kit
```

Fourteen skills: four over a script each, one that moves a set-up project to a new release, two over the flow for a session's start and its freeze, one over it for a checkup of the records, three reviews, three working rules with no script behind them; the sections below take them one by one, and each tool has a page of its own in the documentation with its commands, the files it keeps, its bindings, its check and its words.

## Records that hold

Ideas, questions, tasks and findings are Markdown files, one per item, that the `flow` command creates and moves through their states.
You note an idea, mint a question from it whose body says what would answer it, mint the tasks it needs, close each task, and mint the finding that answers the question.
A finding names its evidence, such as a proved declaration or a script that asserts the result, and the check confirms that the evidence exists.

`flow check` fails when a hand-edited state leaves a record inconsistent, when a record points to an id that does not exist, when a finding's evidence does not resolve, or when the index is out of date; it checks that the records hold together, not who wrote them, runs offline as a pre-commit hook, and its last line lists what it did not look at.
A generated index keeps a ranked list of open work, and `flow state` prints the summary a new session reads first, so the agent goes on from its hand and the list instead of asking where things stand.

The [`flow`](skills/flow/SKILL.md) skill, `/research:flow` in Claude Code; [The flow](../../docs/research/flow.md) is its page, and [Flow cards](../../docs/research/flow-cards.md) the specification of the records.
In Claude Code the plugin also ships a hook that refuses a session's first flow or library command once, with the way out, where that tool's skill is not loaded in that session; under another agent nothing of it runs ([The flow](../../docs/research/flow.md#the-hook-that-asks-for-the-skill) and [the library](../../docs/research/library.md#the-hook-that-asks-for-the-skill)).

## A session's start and its freeze

A session starts with `flow state` and then does what your message asks; a fresh project starts from the idea of the project in your own words, minted as an idea card, and where the message leaves open what to do the agent recommends the next moves, `/research:whatsnext` among them.
`/research:whatsnext` is what is next: the cards the agent's hand holds are reviewed, what you left in the inbox is read and a record proposed for each item, the ranked list is refreshed under the focus you give, and the agent's hand is refilled from the top of it.
A session ends with `/research:freeze`: what the conversation found and no record holds is saved, `flow state --check` and the gates run, and the work is committed, so a cold session on another machine continues without asking.

The [`whatsnext`](skills/whatsnext/SKILL.md) and [`freeze`](skills/freeze/SKILL.md) skills; [What is next](../../docs/research/whatsnext.md) and [The freeze](../../docs/research/freeze.md) are their pages.

## A checkup of the records

`/research:checkup` reads the records against what they are for: a standing finding is a fact that reads without the project and contradicts no other, and a decision is no record.
It looks for findings that demand something or only say what the project did, copies, questions a decision answered, cards that wait for something no block names, and the project's own rules that made them so.
It reports with counts and a plan before it writes anything, and applies on your word the parts you take, removed cards being kept.
You call it, and a move to a new release proposes it; nothing else does.

The [`checkup`](skills/checkup/SKILL.md) skill; [The checkup](../../docs/research/checkup.md) is its page.

## Three reviews

`/research:audit` checks that the documents agree: each import read at the statement it comes from, a condition stated with the same constants, a status labelled alike, a definition used as defined, a sentence saying what the documents lack held to the artifact.
`/research:scrutinize` reads one argument for its claims and their status, its gaps and the steps it leans on hardest; it is checking, not verification.
`/research:attribution` holds each sentence crediting the project with a named external result to that result's primary source, and writes each verdict on the work's card as an extract.
Each runs the mechanical checks it needs, reports first and edits nothing while it does, then corrects in the same session each sentence it found false, of the artifact or of a source; what the project holds its documents to is formed with you by the setup and written in its instructions file, which the reviews read.

The [`audit`](skills/audit/SKILL.md), [`scrutinize`](skills/scrutinize/SKILL.md) and [`attribution`](skills/attribution/SKILL.md) skills; [The audit](../../docs/research/audit.md), [Scrutiny](../../docs/research/scrutinize.md) and [The attribution check](../../docs/research/attribution.md) are their pages.

## A reference library that refuses an unread citation

`library` keeps one card per work the project refers to: a paper, a book, a preprint, a dataset, a piece of software.
A card records how far the work was actually read, what may be claimed from it and at which page, and what the project noted about it.
The reference list of each bound document is tied to the cards, so citing a work that has no card, or one marked unread without naming the source it is known through, fails the check.
Optional online lookups (arXiv, Crossref, OpenAlex and others) fill in the metadata, find open copies and watch for new citing work.

The [`library`](skills/library/SKILL.md) skill, `/research:library` in Claude Code; [The library](../../docs/research/library.md) is its page, and [Library cards](../../docs/research/library-cards.md) the specification of a card.

## A dashboard

`dashboard` serves the records and the cards as a read-only page on localhost: the table of hands, goals and directions, decks and piles, the records laid as cards, each with its links and back-references, each library card with its notes and extracts, and the verdicts of `flow check` and `library check`.
Every page is the answer of a command with `--json`, so the page and the command line cannot disagree.

The [`dashboard`](skills/dashboard/SKILL.md) skill, `/research:dashboard` in Claude Code; [The dashboard](../../docs/research/dashboard.md) is its page.

## A setup the agent proposes and you approve

`/research:init` inspects the project and the machine, proposes what is missing, and installs nothing without your confirmation.
It writes the bindings files, the records and the cards directories, the paragraphs for the agent's instructions file and the pre-commit hooks, then runs the checks and reports.

The [`init`](skills/init/SKILL.md) skill, `/research:init` in Claude Code; with another agent, ask it to set research-kit up in the project; [The research setup](../../docs/research/init.md) is its page.

## A move to a new release

`/research:migrate` brings a project that is set up to the installed release: the pins, what each release between asks, the records, the evidence forms, the instructions and the hooks, each step on your word.
It ends by asking whether to run the checkup.

The [`migrate`](skills/migrate/SKILL.md) skill, `/research:migrate` in Claude Code; [Migrating the research setup](../../docs/research/migrate.md) is its page.

## Working rules for the agent

Three skills with no script behind them, each triggered by the conversation itself.
`method` says how to answer a review, what to call things, what a document holds and when a landed result enters one, what counts as evidence, what to check before pricing a piece of work, how to change a target honestly when a wall is hit, and how to work with the project's owner.
`design` runs a design pass before anything new is built, whenever you say "let's add X" or "what about Y".
`debug` insists on the root cause before a fix, and again before anything is called fixed.
They came out of one research project and are optional; the tools work without them.

[`method`](skills/method/SKILL.md), [`design`](skills/design/SKILL.md) and [`debug`](skills/debug/SKILL.md), as `/research:method`, `/research:design` and `/research:debug` in Claude Code; [The working rules](../../docs/research/working-rules.md) is their page.

## The scripts

The four scripts are single Python 3.11 files in their skills' `scripts/` directories, standard library only; the agent runs them through their skills, and the pre-commit hooks run `flow check` and `library check` from a copy of their own.
A project binds them in `flow.toml` and `library.toml` at its root, which [The flow](../../docs/research/flow.md) and [The library](../../docs/research/library.md) show whole; the skills name no project path themselves.
