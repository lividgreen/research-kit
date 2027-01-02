# Evidence and the documents that state it

This file holds evidence and trust and the documents compiled from findings, and a session opens it before a finding is minted or its evidence changed, and for a document's labels.

## Evidence and trust

An evidence item is `form:target`: the form one of the words `[evidence] forms` lists, unless the finding carries an exception (below), the target what the form takes, each resolved by the validator and by `flow finding`.
The bare word `stated` is an item too, the one that needs no target: a fact accepted as stated needs no reference.
The forms and the project's settings exist to carry the level of confidence in the findings and in the project, and an evidence item is what supports a finding.
An item that only points, to a record, a document or a work of the project's own, supports nothing and is no evidence: a record goes to `references`, and anything else to the body.
A finding that cites the project's own text beside its machine-checked evidence is a circular reference and adds no support.
The records come first and a document compiled from them after, so a document that states a finding is never that finding's evidence: a finding does not cite its own words.
No command moves an item from the evidence.
The kit ships five forms, words with no rank, and a project picks the ones it accepts at its setup and adds its own; what each means for the project is in its instructions as prose:

| Form | Example | Resolved against |
| --- | --- | --- |
| `formal` | `formal:Lib/Foo.lean#lemma_L`, or a whole module `formal:Lib/Foo.lean` | machine-checked, the path relative to the formal workspace, not to the project's root: asked of the resolver, `formal resolve --protocol` of the `formal` plugin, which answers from the manifests `formal.toml` binds and whose rules (the module a path names, the names a declaration answers to) are its own; the flow reads no manifest |
| `statistical` | `statistical:probes/p.py`; `statistical:results/run.md#FV-1`; `statistical:results/run.md#measured-rates` | the project's own data: a self-asserting script, named with its directory, listed in the probes register the project binds (`[evidence] probes`, a Markdown table whose first column holds the file's name in backticks); or a committed result by its path, with an anchor checked as a document's is where it has one; a result too big to commit is named by its probe alone |
| `peer-reviewed` | `peer-reviewed:jen1990`, `peer-reviewed:jen1990#lemma` | a card of the reference library the project binds, by its key, an extract after `#` |
| `stated` | `stated`; `stated:notes/client.md#2026-12-01`; `stated:notes/derivation.md#Lemma 2` | a fact that cannot be validated, accepted as stated, most often what someone said, recorded as said; like every finding it is portable and consistent, and it has no condition beyond that: it needs no target, who said it, when and why are no condition and usually help, so they go into its words where they are known, and the trust it is given is the project's to judge; where it has a target, that is the place the words were said or recorded, a document of the project and an anchor in it, never a document compiled from the findings; a demand on the project is a ruling and no finding, whatever it cites; the anchor: a table row whose first cell is the id, two or three capitals, a hyphen, then letters and digits (`\| FV-1 \|`; `[evidence] row_id` binds another pattern); a numbered statement — Theorem, Proposition, Lemma, Corollary, Definition, Remark, Fact, Conjecture or Example, then `N` or `N.M…`, found at a line start, after `**` or in a heading (`[evidence] statement_words` binds other words, a symbol such as `§` taking its number with no space); or a heading, by the anchor GitHub gives it, a repeated one numbered `-1`, `-2` |
| `reference` | `reference:https://doi.org/…`; `reference:https://example.org/owner/repo/tree/3f2a1c9/data` | any other source: a link, held to its form alone, or a repository path, held to its existence, a document's anchor checked as a stated item's is; a link may name a repository at a commit, the project's own included, where a version matters, a dataset's for one |

A form the project adds (`forms = […, "benchmark"]`) is held to its path's existence where its target is one, and otherwise reported unchecked, unless the project binds a resolver to it (below); a form the project did not pick is refused, and so is an item with no form; the refusal of a form outside `forms` names the accepted forms and `--exception`.
A form whose targets another tool owns is asked of that tool, as the library is asked `keys` and never read: the flow runs the form's resolver once with every item of the form on its standard input, one JSON object `{"protocol": 1, "form": "formal", "items": [TARGET, …]}`, and reads back one, `{"protocol": 1, "items": {TARGET: {"ok": true} | {"ok": false, "why": "…"} | {"unchecked": "…"}}}`, the exit 0 whenever it answered, whatever the items say.
The flow finds the `formal` resolver first in the binding `[evidence.resolvers] formal = […]`, with or without a `formal.toml`, the whole command as a list of strings, run at the project root with a limit of 60 seconds; else, only where a `formal.toml` stands at the root, the `formal` plugin installed beside the research one (`formal resolve --protocol`); else `formal` on PATH, the hooks' environment; `formal = []` asks none.
Another prover, or a form of the project's own, binds a command that speaks the protocol under its form's word, any form but `statistical`, `peer-reviewed`, `stated` and `reference`; the targets of such a form are the resolver's, so the flow reads no path out of them (`flow artifacts` and `flow find --refers` name none) and holds the item to `form:target` and `[evidence] forms` alone.
With no resolver found, or one turned off, the form's items are reported unchecked, as `peer-reviewed` is with no library; an answer in a protocol other than 1 leaves every item unchecked with that reason; a resolver that does not answer (a nonzero exit, the limit passed, no JSON object, a target left unanswered) leaves its items unchecked at a mint and fails the check once, V6 with no record, `the resolver for formal did not answer: …`.
A declaration resolves when it exists in the manifests, whatever its row's kind, a private declaration's included: that claim is existence (`formal resolve --public` is the plugin's command for the stricter reading, run by hand over a list of names).
Whether a document may cite it is another claim, the `formal` plugin's gates' at the document row and the citation, and a finding resting on a private declaration is one no document row can cite.
A finding's trust is the set of forms its evidence carries, read and never set, and the level of proof a project holds is `[evidence] forms` with the exceptions counted: the index and `flow find` show them where a status stood, a removed finding showing `removed`, and `flow find --form F` lists the findings carrying one (`--form F --form G` those carrying both, `--only` those carrying no other).
The forms give a finding's evidence a direction to improve in: a finding resting on `stated` alone (`flow find --form stated --only`) whose fact something can check, and an exception whose note says what would give it evidence, is work waiting, a proof to formalize, a probe to run, a work to cite, and `flow evidence F ITEM…` adds the evidence that raises its trust, each item resolved as at the mint.
An item whose file a later change deleted is swapped for its successor by `flow evidence F --replace OLD NEW`, OLD matched exactly as written and NEW resolved as an added item is, or removed by `flow evidence F --retire OLD --reason R`, which is refused where it would leave the finding no evidence, the check failing a finding with none; either writes a dated note into the finding's body, as `flow note` does, so the record keeps what the evidence was.
Where one change moved many files, `flow evidence --move OLD NEW` swaps the items under a path in every finding at once, a removed one too (`--move-from` takes the pairs from a file), and `--replace-from FILE` swaps and `--retire-from FILE` retires listed items, one run and one note a finding in place of a command an item ([the positions and the fields](fields.md#the-positions-and-the-fields) has both).
`[evidence] offered` is an optional list of the forms the setup put to the person, and `flow init` writes it with the forms it writes in `forms`; it records what was put and accepts nothing, `forms` alone deciding what a finding may rest on; `flow forms --offered FORM` adds a form put to the person to that list, in place, and `flow doctor --fix` adds the forms of `forms` it lacks.
`flow check` fails an entry that is no form the flow knows, and nothing else reads it but `flow forms`.
Where no resolver, register or library is found, such evidence is reported unchecked, and the coverage line of `flow check` says so: it names, for each form asked of a resolver, the route that answered (`via the formal plugin beside the research plugin`) or why none did.
**An exception.**
The rule is one clause added to the rest: every evidence item's form is one of `[evidence] forms`, unless the finding carries `exception`.
`forms` names every form the project rests results on as a matter of course, and an exception is for the rare finding outside them; there is no second list, no "at least one of" and no companion form.
The attribute is optional, a note of one paragraph: whose direction it is, the day, and the context the person gives, why this finding has no evidence of an accepted form and what would give it some.
It is written on the person's direction alone, as a goal is minted on their word: the agent asks before it mints or sets one, and the note says whose direction it was; no script asks for the approval.
The exception is the person's word on what evidence a finding may rest on, never on whether its claim is true.
`flow finding … --exception "NOTE"` mints a finding whose items may be of any form the flow knows, the five shipped forms and any form bound under `[evidence.resolvers]`, each resolved as that form is anywhere; an empty note and a form the flow does not know are refused.
`flow set F exception "NOTE"` sets or rewords it on a standing finding (a reworded one keeps what it read in a dated note), and `flow set --from FILE` takes the field, for a project that narrows its forms and sets it on the findings the person names; `flow set F exception none` is refused while an item of the finding is of a form outside `forms`.
A composite (`--compose`) whose parts' evidence holds such an item is refused without `--exception`.
`flow evidence` takes an item of a form outside `forms` only where the finding carries an exception, its rows of `--from` and `--replace-from` the same; a command that leaves the finding with items of accepted forms alone (adding, replacing, retiring, moving) removes the attribute, says so, and writes a dated note of what it read.
`flow check` fails a finding with an item outside `forms` and no exception, passes one the exception covers, warns on an exception whose finding holds accepted forms alone, and counts the exceptions in its closing line where there are any (`… 3 exceptions`) so that a pass hides none; `flow find --exception` lists them, and `flow show`, the index and the dashboard's face of the finding show the note.
**A second reader's check.**
A finding carries an optional `crosscheck`, `by` and `date`: who read its claim against its evidence beyond the session that minted it, and the day; the `freeze` skill's step is the read, and `flow crosscheck F --by "WHO" --body FILE` writes it on a standing finding, FILE appended under the date as a note saying what was opened and what was not checked, both required.
`flow crosscheck --from FILE` takes the findings of one read as one JSON object a line, `{"id", "by", "body"}`, all or none, each `body` being the text of the note as the `note` of a row of `flow set --from` is the text of its note and no file's path.
A command that changes the finding's title, its summary or its evidence (`flow set F title`, `flow set F summary`, `flow evidence` adding, replacing or retiring, singly or in bulk, and the rows of `flow set --from` that do the same) clears the field, prints `crosscheck of DATE cleared`, and leaves a dated line in the body saying what changed, since a read of a claim holds for the claim as it stood; a path's move (`flow evidence --move`, `--move-from`) keeps it, the items being the same ones elsewhere, and a value, a tag or a note leave it as it is.
`flow find --crosscheck none` lists the standing findings with no record and `--crosscheck owed` those of them that carry no item of a machine-checked form, a form a resolver is bound to and resolves: `formal` where the formal resolver is bound or found and not switched off, and a form bound under `[evidence.resolvers]`; in a project with `formal = []`, or with no `formal.toml` and no plugin to resolve it, a finding resting on `formal` alone is owed; `flow show` prints the record.
No command refuses at an answer for want of one and no check fails a finding for lacking one; no card of its own holds it.
**Badges.**
A badge is a tag with the prefix `badge-`, awarded by the agent with no approval asked, and it is a claim: the tag is written together with a dated note on the finding that holds its evidence and names the tag (`flow tag F +badge-novel`, then `flow note F --body FILE`), and `flow find --tag badge-novel` is the list.

- `badge-novel`: a prior-art read found no earlier statement; the note names the read, what it swept and its date.
- `badge-open-problem`: a step on a named open problem, or its solution; the note names the problem at its primary source, with the library extract that states it open, and says in one sentence how far the step falls short.
- `badge-first`: something the project did before others, the first proof or the first formalization in a prover; the note says which, and names the read that found none earlier, or the later work's card.

A badge moves no order and sets no value: the value says what a finding gives the goal, a badge what an outside reader would notice.
A project adds badges of its own under the prefix, each with its test and what its note owes, in its instructions.
`flow check` warns, and fails nothing, on a finding with a `badge-` tag that no dated note of its body names.
**A composite finding.** It is minted when an artifact states as one result what the records hold as several findings, the clauses of one theorem or the cases of one statement: `flow finding "…" --summary "…" --compose ID ID…`, each ID a standing finding, any other refused by name, two or more.
It is an ordinary finding that states the whole result and names its parts in `references`; it has no kind, no link and no field of its own.
Its evidence is the parts' evidence items in the order of the parts, each item once, and where `--evidence` is given too its items follow, an item a part already holds neither repeated nor refused; the evidence is copied on purpose, the one place the records hold it twice.
Nothing is recalculated afterwards: the composite owns its items from the mint on, and a part that changes state notifies its referrers by the usual notice.
A composite is never minted to restate a single finding under another title, and never to hide that a clause has no finding: the composite waits until the clause has one, or its summary says which clause it leaves out.
Where the whole is more than the parts side by side, a formula or an argument over them, it is a finding of its own, with evidence of its own and plain `--ref` references.

Findings live in one directory, and the document a finding belongs to is a reference `flow find --refers papers/alpha.md` groups by.

## Documents compiled from findings

A document of the project (a paper, a report) states results the records already hold as findings, and never the reverse: a result is minted as a finding, with its evidence, before a document states it.
A part of a document says which record it states by a label in the document's source that no output renders, an HTML comment holding exactly one record id, a finding's or an open question's: `<!-- finding-0090 -->`, the id as the project's `flow.toml` shapes ids; any other comment is no label and is ignored.
In a LaTeX document, a file ending `.tex`, the label is `% finding-0090`, a comment of its own in the same two places, and a `must` pattern matches the LaTeX line (`'^\\begin\{theorem\}'`).
Nothing is stored in the finding and a part has no id of its own: where a record is stated is calculated from the documents.
A label stands outside a code fence and outside the front matter, in one of two places:

- alone on a line, directly under the line it labels with no blank line between, the form for a numbered statement under its heading line;
- closing a line, after that line's text, the form for a list item or a table row.

The part a label names is that one line.
One label names one record, and several parts, in one document or in several, may name the same record; a part that states several findings names their composite (`flow finding … --compose`), never two labels.
The level of proof is the project's list of accepted forms, `[evidence] forms`, the same for every finding, and a document sets none of its own.

The binding is `[documents]` in `flow.toml`, every key commented as `flow init` writes it: `globs`, the documents read, patterns from the project root (`papers/*.md`); `must`, regular expressions, a line one of them matches in the scanned documents, outside code fences, being a part that must name a finding (`'^\*\*(Theorem|Lemma) \d+'`); `strict`, `false` where not given.
With `globs` unset or empty nothing is read, `flow check` and `flow parts` say nothing of documents, and the labels are not checked; a pattern that is no regular expression, a glob outside the project and any other key are refused when `flow.toml` is read.
Of a LaTeX document, evidence cites a label, `stated:paper.tex#LABEL` for `\label{LABEL}`, never a number, and comments, `verbatim`, `lstlisting`, `minted` and `comment` environments, `\iffalse` and what follows `\end{document}` are not read; macros are not expanded and `\input` is not followed, each file being read where the globs take it; `flow artifacts --uncited` does not read it.

`flow check` (and so the commit hook) fails, each problem naming the document, the line and the record where there is one:

- D1, a label that names no record of the project, a removed record, or a record that is neither a finding nor a question;
- D2, a label that names a finding that is not standing or a question that is not open;
- D3, a misplaced label, alone on its line with a blank line above it, under another label alone on its line or with nothing above it, or two labels on one part;
- D4, a part that must name a finding and whose label names a question;
- D5, a part that must name a finding and carries no label, only where `[documents] strict` is `true`.

`flow parts [PATH…]` is the view: the labelled parts of the scanned documents (of the given ones, each one of the globs' files), one line each, `PATH:LINE: ID (title) — the part's line`, then the parts that must name a finding and carry no label, then the counts and, last, what it does not look at.
`--missing` prints those unlabelled parts alone, and `--strict` exits 1 where there is one, whatever `strict` in `flow.toml` says; without it the exit is 1 for a D1 to D4 problem alone.
Neither the check nor the view reads whether a part's text is its record's claim, nor whether unlabelled text states a result: that stays the session's reading.

Where a record is stated is read back from the labels: `flow show ID` lists the parts under `stated in:`, `flow find --refers PATH` lists the records a label in the document names beside those naming the path, `flow artifacts` lists a scanned document with those records as `via: "label"`, `flow artifacts --uncited PATH` counts a part whose label names a live record (a standing finding, an open question) as cited, and the notice of a state change lists the parts naming the record as `PATH:LINE (a document's part)`.

A corpus is brought under the labels one way: label the parts whose findings exist; for each result that has no finding, mint one with the evidence it has, the part that states it being none of it, or reword the part so that it claims no more than a finding holds; a table row is tied by the label closing its line, and no tie is inferred from declarations the row and a finding share.
