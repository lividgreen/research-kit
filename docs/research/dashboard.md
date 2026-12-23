# The dashboard

The dashboard serves the records and the cards as a read-only card table on localhost: the table of hands, goals, directions and decks, the lists of cards, each record with its links and back-references, the directions, the artifacts, the tags, the balance and the validator's verdict; each work of the library with its notes, extracts and citing sites, the candidates and the watches and the check.
The tool is `scripts/dashboard.py` of the [`dashboard`](../../plugins/research/skills/dashboard/SKILL.md) skill (`/research:dashboard` in Claude Code), one Python 3.11 file on the standard library; the `markdown` package renders bodies where it is installed, paragraphs otherwise.
This page is the tool: its commands, its pages, what it mounts, how a component is written, and its words.

## What it does

It is a renderer and nothing else: every page is the answer of a component's command with `--json`, so the page and the command line cannot disagree.
It reads no record or card file itself, writes nothing, serves no path into the library's store, and re-asks on every request, so a transition run in another terminal shows on the next reload.

## The commands

`dashboard` serves on port 8765 and answers only a request addressed to it by name.
The person asks the agent, which runs the script by the skill's path and gives the address; no other start is offered.
Its flags:

| Flag | What it does |
| --- | --- |
| `--port N`, `--host ADDR` | another port; `--host 0.0.0.0` serves other devices under this machine's names and addresses |
| `--allow-host NAME` | another name it answers to, behind a proxy or a tunnel |
| `--root DIR` | the project, found upward from the working directory otherwise |
| `--component CMD…` | a command mounted by hand, after the kit's own components |
| `--list` | what would be mounted, each component's workspace with it, every page of `dashboard.toml` with its command or file, and nothing served |
| `--json pages`, `--json page PATH`, `--workspace NAME` | the project's own pages answered as a component, which the dashboard asks of itself; `--workspace` picks the workspace the manifest is of |

`dashboard.py --selftest` mounts stub components, one with a `card` and faces and one with none, in two workspaces, and renders every view.

## The pages

The header carries the workspaces as plain links, the current one marked, and the navigation under it shows the entries of the current workspace alone.
A component's manifest names its workspace; the flow and the library are `Research`, and a component that names none is a workspace of its own under its title.
A workspace's link goes to the home page of its first component that names one, else to the mount of its first component.
`/` opens the first workspace, that of the first component mounted, which is `Research` wherever the flow or the library is mounted, a project's own component of another name standing after them; it is the page listing the components where that workspace holds several and none names a home.
The page listing the components is also at `/components`, a path no component's mount may take, and the header links to it, after the navigation, only while a component reports a problem: a manifest's `problems`, a manifest of a newer protocol, or a component that did not answer its manifest.
A component that did not answer, or whose mount is `/components` or lies under it, is not mounted, and the page names it with the reason.
A component that did not answer is asked again each time the page is opened, and one that now answers a manifest the dashboard can mount is mounted from then on; no other request asks again.
The flow names the table, `/flow`, and the library none.

**The table** is the flow's home page, the zones of `flow table` in its order, each a heading in the serif, then a row of cards that wraps:

- a hand is its note beside the heading, then its cards and, where it has a limit and room left, one narrow dashed place, `room for N more`, which lies flat where it wraps under the cards;
- the goals and the directions are each a row of the open ones face up, the oldest first, with its note beside the heading, no dashed place and no stack, and the two share one wrapping row of their own, right after the hands' and before the decks; one with none set is its heading and its note;
- a deck is a stack of card backs with the number of its cards on the top one, its note under the stack and a link, *The whole deck*, to the list of all of it, then its top cards face up; the empty decks, each its heading and `no cards`, share one line after the others;
- the two piles are one row under *Piles*, each a small stack with its count and its note beside it, the whole a link to its list.

![The table of a project on its first day: the person's hand holds a task, the agent's hand two questions and room for two more, and below them the open goal and the open direction](../assets/screenshots/dashboard-table.webp)

Findings are in no hand and no deck and are reached from the navigation, as cards, listed in the order of their value (`flow find --type finding --by-value`), and so are the goals and the directions that are no longer open.

**The balance** is the flow's page `/flow/balance`, the `markdown` view of `flow balance`'s text: each heading of the command's print with its lines as a list, the ids linked to their records.

**A list** lays the same cards for the flow's `list` route, for the open directions and for the library, under the filter form the route names: a filter with a fixed set of values is a select, any other a text input, and a flag a checkbox.
A component that has not told the dashboard how to lay its records on a card keeps its table of rows.

**A record** is its card at the left, enlarged, and beside it a paper panel with the title as its heading, the summary whole, the body, and under them the fields the face does not carry; its links and back-references are a row of small cards each, the band with the id and the name of the link, and the title under it.

![A question's page: its card at the left, waiting on another question, and the panel with its body, its fields, its links and its back-references](../assets/screenshots/dashboard-record.webp)

**The face** is one for every entity, 240 px wide, from the top:

1. the band, in the kind's colour, with the rank in a white pip where the card has one, the kind's sign and the id;
2. the title, whole and never cut, on a plate that takes the value's look;
3. the type line, the kind's word in bold and the tags;
4. the text box, the summary folded to six lines (a folded summary does not unfold in place, the page having no script), and at its foot the first two of the card's `lines`, one line each; where the summary is empty, a goal or a direction shows the first lines of its body in its place, as plain text with headings, tables, fenced code and comments passed over, and any other card with a summary field, or one whose body leaves no text, says `no summary yet`;
5. the parameters where the kind has them, the value as three gems and the effort as three bars, each filled to its level, a parameter not judged three empty outlines in grey; an idea and a finding show value alone (a finding's value is optional, and one not judged shows three empty outlines), and a goal, a direction and a work show none;
6. the foot, the standing as a badge, then the place.

The value is the card's strongest signal, and the only place metal goes: a card not judged has a 1 px flat frame, the lowest level the same with one gem, a middle level a silver frame and the highest a gold one; where a project's levels are more or fewer than three, the first is plain, the last gold, those between silver, and the gems fill in proportion.
A parked or a blocked card lies on greyer paper, with its text at the same contrast.
The kind is told by its sign and its word as well as its colour.
The dashboard holds no kind: the flow's manifest declares the faces of idea, question, task, finding, goal and direction and the library's that of work, each a word, a sign and a colour named from the palette the dashboard owns, and an extension declares its own the same way.
A face the manifest does not declare, or one whose sign or colour is not in the palette, is a neutral grey one with no sign.
The ground follows the browser's light or dark setting and the paper is the same in both; nothing on a card moves.

## What it mounts

Components are mounted in this order: first the kit's own, the skill directories beside the dashboard's and the sibling plugins' whose `component.toml` names a `command` and a `bindings` file, mounted when the bindings file exists at the project root, then the `flow` and `library` commands on PATH when their bindings file exists; then a `--component` on the command line and the `[[component]]` tables of `dashboard.toml` at the project root, each naming a `command` list; then the project's `[[page]]` pages.
A `[[component]]` that names a component the kit already has replaces it, and stands in its place, so the kit's workspace stays first.
So a skill adds its pages to the one dashboard by being installed beside it — in the same skills directory, or as a sibling plugin of the same marketplace — and bound in the project: with `flow.toml` at the root the records are mounted, with `library.toml` the cards.
The `formal` plugin adds a workspace, `Formal`, where `formal.toml` stands at the root and the plugin's directory is beside the research plugin's: the modules of the declaration manifests, a module's declarations, one declaration with what it uses and what uses it, by statement and by proof, and the check, at `/formal`; its [page](../formal/land.md#formal-modules-formal-decl-and-the-dashboards-pages) names the commands behind them.

## A project's own pages

A project adds pages of its own with `[[page]]` tables in `dashboard.toml`, beside its `[[component]]` tables:

```toml
[[page]]
title = "Benchmarks"
path = "benchmarks"
view = "tables"
run = ["python3", "tools/bench_report.py", "--json"]
tables = [{title = "Timings", field = "timings"}]

[[page]]
title = "Glossary"
path = "glossary"
view = "markdown"
file = "build/glossary.json"
```

`title`, `path` and `view` are required, and one of `run` and `file`.
`run` is a command list, started without a shell at the project root, whose standard output is the JSON answer; `file` is a JSON file under the project root, read as that answer.
`view` is one of the seven views, and the other keys the view takes (`field`, `columns`, `tables`, `note` and the rest of the table in the protocol) are written in the same table.
`path` is one or more segments of letters, digits and hyphens.
An optional `workspace` names the page's workspace, `Project` otherwise.

The dashboard answers the pages as a component of its own, one a workspace, and mounts it as it mounts any other: the pages of `Project` are at `/pages`, those of another workspace at `/pages-` and the workspace's name in lowercase.
The command is the project's own, run at each request and expected to write nothing.
A command that exits non-zero, runs past 30 seconds or prints no JSON object, and a file that is absent or outside the project root, show as the page's problem.
A bad entry, a key missing, an unknown view, two pages on one path, a bad `path`, both or neither of `run` and `file`, is named by `--list` and on the page listing the components, and the other pages are served.
`--list` shows every page with its command or file.

## Writing a component

A component is any command that answers `<command> --json pages` with a page manifest — its mount, its navigation entries, the link patterns that turn an id in any text into a link across components, its home page, its `protocol` number, its `workspace`, the `faces` it declares, the `card` key that says how a record is laid on a face, and its routes with their views (`markdown`, `lines`, `list`, `table`, `record`, `tables`, `check`) — and every other page as `<command> --json <subcommand> …`.
A route with a view the dashboard does not know is laid as `lines`, and a manifest of a higher protocol number than the dashboard's is mounted all the same, the page listing the components saying so.
The palette of twelve colours and twelve signs, with their looks, is in the protocol.
The skill's [`references/protocol.md`](../../plugins/research/skills/dashboard/references/protocol.md) is the manifest's shape; a component ships a `component.toml` beside its `SKILL.md` naming its command relative to the skill directory and the project's bindings file.

## Words

- **component** — a skill whose CLI answers `--json pages`, which the dashboard mounts.
- **table** — the flow's home page: its zones laid out as hands, the goals and the directions, decks and piles of cards; also the `table` view a component's route may name.
- **zone** — one place of the table, a hand, the goals or the directions, a deck or a pile, the dashboard laying it from the component's own `zones`: its title, its count, its note, its free places, the query that lists all of it and the cards on top.
- **face** — what one entity looks like as a card, laid from the component's `card` key: one the manifest declares under `faces` (a word, a sign and a colour of the dashboard's palette), or a neutral one.
- **page** — a `[[page]]` table of `dashboard.toml`: a title, a path, a view and the command or the file that answers it.
- **workspace** — a name a manifest gives its pages, so that the header shows one workspace's navigation at a time; a component with none is a workspace of its own.
