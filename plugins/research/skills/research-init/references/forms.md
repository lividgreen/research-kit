# The evidence forms' options

This file holds how the forms are put to the person and what each option says, and a session opens it at a first setup and where the probe's `forms` step names a form.

Wherever the plan states or the question asks the forms, it shows what `flow forms` prints, run by the agent: for each form whether it is in `forms`, whether it is in `offered`, and how many standing findings carry an item of it, and of those how many would keep an item of another accepted form and how many would be left with none.
A first setup has no `flow.toml` and no findings, so it shows no numbers.
Where the person narrows the list, the agent follows the `flow` skill's part on a project-level operation (`references/project.md`) and repeats none of it here.

Each form put as an option says what the form is, gives one example and says which findings cannot be made without it, and says that the list is changed later in `flow.toml`, `[evidence] forms`; as a multi-select, one option a form, and where the tool takes fewer options than the forms put the question is split, with no form left out:

- `formal` — a declaration a prover has checked, resolved by the `formal` plugin; `formal:Lib/Foo.lean#lemma_L`; a finding that a statement is proved in a machine-checked library; where the probe finds no `formal.toml`, the option adds what taking it brings: the `formal` plugin installed and its setup run, which needs a Lean workspace.
- `statistical` — the project's own script that asserts a result, or a committed result file; `statistical:probes/p.py`; a finding that rests on a computation or a measurement.
- `peer-reviewed` — a card of the project's reference library, by its key; `peer-reviewed:jen1990`; a finding that rests on a published work the library holds.
- `stated` — a fact that cannot be validated, accepted as stated, most often what someone said, recorded as said; `stated`, with no target, or `stated:notes/client.md#2026-12-01` where a document of the project records it; "The client said the report should be set in Times New Roman"; a finding that obliges nobody and that nothing can validate, whose trust is the project's to judge; who said it and when are no condition and usually help; a demand on the project is a ruling and no finding.
- `reference` — any other source, a link or a path; `reference:https://doi.org/…`; a finding that rests on a source outside the library.

A project's own word added to the list takes its place beside these.
A part of the question left unanswered means the forms it lists stay as `flow.toml` has them, and the forms are never narrowed on silence.
