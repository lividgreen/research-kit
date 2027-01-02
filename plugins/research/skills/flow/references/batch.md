# Many writes in one run

This file holds `flow batch`, and a session opens it when three writes or more are known together.

`flow batch FILE` runs them in one process, all or none: FILE, or `-` for the standard input, holds one JSON object a line, each a command with its arguments.

```json
{"do": "finding", "as": "f1", "title": "The bound holds to 40", "summary": "…", "body": "The text of the body.", "evidence": ["statistical:probes/bound.md"], "ref": ["task-0012"]}
{"do": "make", "task": "task-0012", "resolution": "The probe ran to 40 and found no exception."}
{"do": "ref", "id": "question-0003", "changes": ["+@f1"]}
{"do": "note", "id": "question-0003", "body": "The bound is checked to 40, and no proof is known."}
```

- `do` names a transition; `flow split`, the log, a read, a command's own `--from` and the other forms of `flow evidence` for many are no rows.
- A key is the argument's name in `flow COMMAND --help`, a flag's without its dashes; the changes of `ref`, `serves` and `tag` are `changes`, the cards of `draw` and `checked` are `ids`, the items of `evidence` are `evidence`.
- A list gives a repeatable argument several times, and `true` a flag that takes no value.
- `body` and `resolution` hold the text itself and no file's path.
- `"as": "NAME"` names what the row makes, and `"@NAME"` stands for its id in a later row, `"+@NAME"` in the `changes` of `ref` and `serves`; inside a text it is not replaced.
- The rows run in their order, each reading what the ones above wrote.
- A line that several rows print in the same words, its indented lines with it, is printed once, under their numbers, `rows 1, 2, 3: changed finding-0008 …`; `--json` keeps every row's lines.
- One refused row refuses the run: nothing is written, every refused row is printed with its number and its reason, and the file is corrected and run again.
- markdownlint and the index run once, after the last row, so a violation is reported then, with the rows that wrote the file.

A write whose words depend on what an earlier one prints is a command of its own.
Where a run removed records, what still names one follows the rows, one line each, `names a record this run removed: ID (state) — title — IDs`, a live record, or `PATH:LINE (a document's part) — IDs`, a label that fails `flow check` (D1); under `--json` the keys `naming_removed` and `parts_naming_removed`.
The notices are printed row by row and are read after the run, as after a single command, and the log entry is written then, `flow touched --unnamed` naming what it lacks.
