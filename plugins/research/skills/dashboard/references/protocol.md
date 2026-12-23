# The component protocol

A component is a command.
The dashboard asks it two things and nothing else: its page manifest, once, as `<command> --json pages`, and then each page as `<command> --json <subcommand> …`, exactly as the manifest said.
Every answer is one JSON object; an answer with `"ok": false` carries `problems`, a list of objects with a `msg`, which the dashboard shows (as a 404 when the message says the thing does not exist).

## The manifest

```json
{"component": "flow", "protocol": 1, "title": "Records", "workspace": "Research", "mount": "/flow", "home": "/flow",
 "faces": {"idea": {"word": "Idea", "sign": "bulb", "colour": "violet"}, "task": { … }},
 "nav": [{"label": "Table", "path": "/flow"}, {"label": "Check", "path": "/flow/check"}],
 "card": { … },
 "links": [{"pattern": "\\b(?:idea|task)-\\d{4}\\b", "path": "/flow/r/{0}"}],
 "routes": [ … ]}
```

- `protocol` is the number of the protocol the manifest speaks, a whole number from 1; a manifest without it, or with anything else, is read as 1.
  This dashboard speaks protocol 1.
  A manifest with a higher number is mounted all the same, its routes with a view this dashboard does not know laid as `lines`, and the page listing the components says its number is newer than the dashboard's.
- `workspace` is an optional name; the components of one name are one workspace of the dashboard, and a component without the key is a workspace of its own under its `title` (its name where it has none).
  The header carries the workspaces, in the order their first component was mounted, as plain links with the current one marked, and the navigation under it shows the entries of the current workspace's components alone.
  A workspace's link goes to the home of its first component that names one, else to the mount of its first component, and `/` opens the first workspace as its link does.
  Where that workspace holds several components and none names a home, `/` is the page listing the components.
  The `links` patterns apply across workspaces, as they do across components.
- `faces` declares the faces the component's records are laid on, below.
- `mount` is the path prefix every route of the component lives under; two components never share one, and none is `/components` or under it, which is the page listing the components, so a manifest that asks for it is not mounted and that page names it.
- `nav` is what the header shows for the component, in order; the entry of the page being read is marked.
- `home` is the component's home page, a path under its mount.
- `card` says how one of the component's records is laid on a card's face, below; a component with no `card` has its records shown as rows and fields.
- `problems` is an optional list of sentences, what the component could not serve; the page listing the components shows them under it, the header links to that page while any component has one, and `dashboard --list` prints them.
- `links` are regular expressions applied to the text of every page of every component; a match becomes a link to `path`, with `{0}` the whole match and `{1}`, `{2}` its groups (an unmatched group is empty, and a trailing `#` is dropped).
  So a record citing a card links to the card, and a card's citing site links to the record, whichever component rendered the page.

## The card

`card` is a map of paths into a record (dotted, `a.b`), and the dashboard lays every record of a `list` or a `record` page, and every card of a `table` page, on one face from it:

```json
"card": {"id": "id", "title": "title", "summary": "summary", "tags": "tags", "rank": "rank",
         "label": "type", "faces": {"idea": "idea", "question": "question", "task": "task",
                                    "finding": "finding", "goal": "goal", "direction": "direction"},
         "standing": ["standing", "state"], "place": "place", "lines": "lines", "link": "/flow/r/{id}",
         "meters": [{"label": "value", "field": "value", "scale": ["low", "medium", "high"],
                     "kinds": ["idea", "question", "task"], "frame": true},
                    {"label": "effort", "field": "size", "scale": ["small", "medium", "large"],
                     "kinds": ["question", "task"]}]}
```

A library's, whose works are all one face:

```json
"card": {"id": "key", "title": "title", "tags": "tags", "label": "kind", "face": "work",
         "standing": ["read.grade"], "lines": "lines", "link": "/library/{key}"}
```

Every value is a path into a record, but these:

- `faces` maps the value of `label` to one of the manifest's own faces, those its top-level `faces` declares; `face` instead gives one face to every record.
  A record whose face is none of the manifest's, or has none, is laid on a neutral grey face with no sign.
  The `label`'s value is also the kind's word on the card (`Idea`, `Article`); a record with no `label` takes the word of its face.
- `standing` is a list of paths, the first that holds something being the standing: a badge, `ready`, `held`, `parked`, `blocked` coloured and any other word grey; a card parked or blocked lies on greyer paper (a standing `parked, blocked` is two badges).
- `place` is the line after the badge at the card's foot; `lines` is a list of `{"label", "text"}`, of which the card shows the first two at the foot of its text box, one line each, cut with an ellipsis.
- `link` is the record's page, filled from the record's scalar fields (`{id}`); the whole card is one link to it.
- `summary`, where the component has one: the card shows it folded to six lines, and `no summary yet` where the record's is empty; a component with no `summary` path shows no such words.
- `body`, where the component has one: a Markdown string a record carries, of which the card shows the first lines as plain text where the `summary` is empty, in place of `no summary yet`; headings, rules, tables, fenced code and comments are passed over, and a body that leaves no text keeps the words.
- `meters` are the parameters, each `{"label", "field", "scale", "kinds"}` with `scale` the levels in rising order and `kinds` the values of `label` the meter is shown on (every kind where it is left out).
  The meter with `"frame": true` is drawn as three gems and decides the card's frame, the others as three bars; a field that holds none of the levels is not judged, three empty outlines in grey.
  The frame is none for a card not judged, a plain one for the first level, gold for the last and silver for those between, and the gems or bars fill in proportion where the scale is not three levels long.

## The faces

The dashboard holds no kind.
A manifest declares the faces its records are laid on under `faces`, a map from the face's name to `{"word", "sign", "colour"}`: the word of the kind, which the card's type line prints where the record has no `label`, a sign and a colour, the last two each a name from the palette the dashboard owns.
A face's name is a lowercase word (`idea`, `work`), and `card.faces` and `card.face` refer to it.

```json
"faces": {"idea": {"word": "Idea", "sign": "bulb", "colour": "violet"},
          "work": {"word": "Work", "sign": "book", "colour": "slate"}}
```

A face whose sign or colour is no name of the palette is not declared, and a card that names it is laid on the neutral face: the grey band `#5b6068`, with no sign.
Two components that name a face alike and colour it alike share its look; one that colours a name differently has it styled under a class of its own, so that no component changes how another's cards look.
The band's text and sign are white, on every colour of the palette at 4.5:1 or better.

The palette holds twelve colours:

| Name | Colour | Look |
| --- | --- | --- |
| `violet` | `#6a4c9c` | a muted purple |
| `blue` | `#2a5599` | a mid blue |
| `teal` | `#1d6b5c` | a deep green-blue |
| `brick` | `#9a3a2e` | a red-brown |
| `ink` | `#1f2a36` | a near-black blue |
| `bronze` | `#8a5a1c` | a brown gold |
| `slate` | `#4a5560` | a grey blue |
| `indigo` | `#1616c5` | a saturated deep blue |
| `green` | `#0e810e` | a full green |
| `magenta` | `#c5167f` | a strong pink |
| `orchid` | `#b416c5` | a bright purple |
| `wine` | `#6b2447` | a dark red-purple |

and twelve signs, each drawn as a white outline on the band:

| Name | Look |
| --- | --- |
| `bulb` | a light bulb |
| `query` | a question mark in a circle |
| `check` | a tick in a rounded square |
| `gem` | a cut diamond |
| `flag` | a flag on a pole |
| `compass` | a needle in a circle |
| `book` | a book with its spine at the left |
| `star` | a five-pointed star |
| `bolt` | a lightning bolt |
| `eye` | an eye |
| `bubble` | a speech bubble |
| `flask` | a conical flask |

The flow declares `idea` (`bulb`, `violet`), `question` (`query`, `blue`), `task` (`check`, `teal`), `finding` (`gem`, `brick`), `goal` (`flag`, `ink`) and `direction` (`compass`, `bronze`), and the library `work` (`book`, `slate`).

The face is 240 px wide, from the top: the band (the rank in a white pip where there is one, the kind's sign, the id), the title, whole and never cut, the type line (the kind's word and the tags), the text box, the parameters, and the foot.
The dashboard prints what the record holds and calculates nothing: a record is named in `lines` by the component's own words, and where a card is, its `place`, is the component's own sentence.

## Routes

A route is `{"path": …, "view": …, "run": […], "title": …}` plus the keys its view takes.
`path` may carry `{name}` segments, bound from the request and substituted into `run` and `title`; fixed paths are matched before templated ones.
`run` is the subcommand and its arguments, to which the view adds what the query string gives.

| View | Reads from the answer | Keys |
| --- | --- | --- |
| `markdown` | `field` (default `text`), a Markdown string | `field` |
| `lines` | `field` (default `lines`), a list of lines, shown in a block with links | `field` |
| `list` | `records`, a list of objects; `total`, `next`, `rankers` when present | `words` (the query parameter whose words become positional arguments), `params` (query parameters passed as `--name value`, each a name or `{"name", "choices"}`), `flags` (passed as `--name` when set), `note`; with no `card` in the manifest also `columns` (dotted paths into a record) and `link` (`{"column": "id", "path": "/flow/r/{id}"}`, the path filled from the record's own scalar fields) |
| `table` | `field` (default `zones`), a list of zones, below | `field`, `list` (the route's list path, which a zone's link is made from), `params` |
| `record` | `fields` (default `records.0`), `body` (a Markdown string), and each section's `field` | `fields`, `body`, `heading` (the field shown as the page heading; where the route names none, the card's title heads the page), `hide` (fields never shown, `a.b` for a key inside a map), `hrefs` (`{"doi": "https://doi.org/{}"}`), `sections` (`{"field": …, "title": …, "as": "refs" \| "sites" \| "lines"}`) |
| `tables` | one answer per table | `tables` (`{"title": …, "run": […], "field": …, "columns": […]}`), `note` |
| `check` | `problems`, `warnings`, `coverage` | — |

A route whose `view` is none of these, as one of a newer protocol may be, is rendered as `lines`.

A `refs` section is `{field: [{"id": …, "title": …, "type": …}]}`; a `sites` section is `[{"path": …, "line": …, "text": …}]`.
A `state`, `status` or `grade` value is shown as a badge wherever it appears.

**The `list` view** lays each record as a card where the manifest has `card`, and as a row of `columns` where it has none, with its filter form and its paging as they are: a `params` entry given as `{"name": "type", "choices": ["idea", "task"]}` is a select (with `any`), a name alone a text input, each flag a checkbox, and an answer carrying `next` (an offset) gets a next-page link that passes it as `--from`.
The filter's query is what a zone's link carries: `/flow/list?held=1&owner=ann` runs the route's command with `--held --owner ann`.

**The `table` view** renders a list of zones, `{"kind", "owner", "title", "count", "note", "room", "find", "cards"}`, in the answer's order, each card of `cards` laid on the face as the `list` view lays it:

- a `hand` (`kind`): its heading with its `note` beside it, its cards, and one narrow dashed place, `room for N more`, where `room` is N above zero (`null`, no limit, for none);
- a `deck`: its heading, then a stack of card backs carrying `count`, the `note` under it and a link `The whole deck`, then its cards face up; an empty deck (a `count` of 0) is its heading and `no cards`, and all the empty decks share one line, after the other decks;
- a `pile`: the piles together in one row under the heading `Piles`, each a small stack with its `count`, its `title` and its `note`, the whole a link.

A zone's link is the route's `list` path with `find` as its query: a key with a `true` value is a flag set (`held=1`), any other value a parameter.
The page has no link where the route names no `list`.
A component with no `card` has its zones' cards laid on the neutral face from the fields `id` and `title`.

**The `record` view** puts the record's card at the left, enlarged 1.6 times, and beside it a paper panel: the title as its heading (the route's `heading` field where it names one), the summary whole, the body, and under them the fields the face does not carry, which are every field but the ones the `card` paths name (the standing's first path that held something, and the meters that apply to the card's kind) and those `hide` names.
A `refs` section is a row of small cards, each the band with the id and the name of the link's field and the title under it; the band takes the colour of the face `card.faces` gives the item's `type`, a neutral one where the item has no `type` or its type maps to no face, and the card is a link where a pattern of `links` matches the whole id.
The id is never read for its prefix.
A `sites` section stays a list of lines.
A route of a component with no `card` renders its record as it always did, a table of the fields under the page's title, with its `refs` as small cards.

The dashboard serves one stylesheet in each page and no script, and fetches nothing from another host.
Its ground follows the browser's light or dark setting and a card's paper is the same in both.

## Mounting

A component skill carries `component.toml` beside its `SKILL.md`:

```toml
command = ["python3", "scripts/flow.py"]   # relative to this directory; python3 is the dashboard's own interpreter
bindings = "flow.toml"                     # the file whose presence at the project root mounts the component
```

An optional `name = "formal"` names the component where the skill directory's name is not the name a person reads (`dashboard --list` prints it).

The kit's own components, those beside the dashboard's skill and a sibling plugin's, are mounted first, so that `Research` is the first workspace and `/` opens it.

A project may instead list components in `dashboard.toml` at its root:

```toml
[[component]]
name = "flow"
command = ["flow"]
```

A `[[component]]` is mounted after the kit's own, and one that names a component the kit already has replaces it, standing in its place; the project's `[[page]]` pages come last.
A component that does not answer `--json pages` with a manifest is not mounted, and the page listing the components, at `/components`, names it with the reason; the header links to that page only while a component reports a problem, a manifest of a newer protocol included.

The dashboard never reads the files behind a component; a component that wants a page to exist answers it.

## A project's own pages

A project adds pages of its own with `[[page]]` tables in the same `dashboard.toml`, beside its `[[component]]` tables:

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
workspace = "Notes"
```

`title`, `path` and `view` are required, and exactly one of `run` and `file`.
`run` is a command list, started without a shell at the project root, whose standard output is one JSON object, the page's answer; `file` is a JSON file under the project root, read as that answer.
The command is the project's own, run at each request, and is expected to write nothing.
`view` is one of the seven above; the other keys of a route that the view takes (`field`, `columns`, `tables`, `note` and the rest of the table of routes) are written in the same table and passed through to the route, a `tables` entry needing no `run` of its own, since each table is read from the page's one answer.
`path` is one or more segments of letters, digits and hyphens, with no `{name}` segment.
An optional `workspace` names the page's workspace, `Project` otherwise.

The dashboard answers them as a component of its own, the same script: `dashboard.py --json pages` answers the manifest of a component `pages`, mounted at `/pages`, one route and one navigation entry a page, and `dashboard.py --json page PATH` answers one page.
A component has one workspace, so the pages of each workspace are a component of their own: those naming `Notes` are the component `pages-notes`, mounted at `/pages-notes`, whose home is its first page.
The dashboard mounts these components where `dashboard.toml` holds a `[[page]]`, through the same path as any other, and reads no file behind them.
A command that exits non-zero, runs past 30 seconds or prints no JSON object, and a file that is absent or whose real path (symlinks resolved) is outside the project root, answer `"ok": false` with the reason as the problem.
A bad entry, a key missing, an unknown view, two pages on one path, a bad `path`, both or neither of `run` and `file`, is named in the manifest's `problems`, so by `dashboard --list` and on the page listing the components, and the other pages are served.
