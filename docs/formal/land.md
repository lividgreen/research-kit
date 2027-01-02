# Lean 4 proofs from a coding agent, checked against the tree

How research-kit checks a Lean 4 proof that a coding agent wrote: nothing is taken from the agent's report and everything from the repository.

The prover session left its work uncommitted and handed back a report; the report is a claim about the tree, and the landing reads the tree: the declaration manifest's diff, a cold read-back of every landed statement, the binders and the guards.
Then, where the research plugin is set up, the findings are minted from the read-back and read by a fresh reader; the document's rows are written from the landed proof, the summary sites swept, the records closed (where the research plugin is set up) and the commit made with named paths.
The tool is `scripts/formal.py` of the [`land`](../../plugins/formal/skills/land/SKILL.md) skill (`/formal:land` in Claude Code), the one CLI of the `formal` plugin: the handback diff, the read-back packet, the check, the three gates over the documents and what ships, the hypotheses ratchet and the witnesses report, beside `formal probe`, `formal init` and `formal handoffcheck`, which [The formal setup](init.md) and [The handoff](handoff.md) use.
This page is the tool — its commands, the generator and the manifest it reads, its checks and its words — and the skill is the procedure of a landing.

## What it does

1. `formal handback` first, and the whole diff is read, not the names the report lists: everything the report names must be there, and everything the diff shows that the report omits is the surplus that makes a document boundary stale; each absent commissioned declaration is named in the log entry.
   It reads no proof: a `sorry`, an `admit` or a `native_decide` is the build's warnings and the project's `#print axioms` guards to catch.
   A new `axiom` is in the diff: the generator writes an `axiom` row for each counted declaration that is an axiom in the compiled environment, and the handback marks each new one among the new declarations and prints the new ones in a block of their own, `NEW AXIOMS`, the exit code unchanged.
2. A read-back before anything is read at the binders: `formal readback` builds the packet, one fresh subagent given the packet and nothing else writes out what each declaration literally asserts, and says what value Lean gives outside the intended domain wherever a statement subtracts naturals, divides, takes an infimum, supremum, sum or limit that may be of an empty or divergent object, or coerces a number; that prose is compared to the document's statement quantifier by quantifier; a mismatch changes the row or sends the statement back, never reads the document into the Lean.
   A landing that states nothing new, a refactor, has no statement to read back: where the handback lists no new and no removed name, the session compares each touched statement with the base's (`git diff BASE -- FILES`); a statement that differs is read back as this step says, and where none differs the session mints no finding and says in the log entry that no cold read-back was taken and why.
   Where the flow is set up, each cold reader is dispatched with what `flow role cold-reader` prints of a model and an effort, and with neither where the role is not bound.
3. Every commissioned declaration is opened at its binders in the source, and every binder is tiered VERBATIM, ADAPTER, IMPLIED or UNANCHORED against the document's statement; guards commissioned together are read one by one.
   Each landed statement is held against the signature the handoff quoted, a difference named in the log entry with the prover's reason, and where the landing edits an existing definition the cited theorems elsewhere that use it are listed from the `uses` rows and their rows re-read.
4. `formal check`, then the three gates over what the landing touched, and the project's own figure check where it states tree-derived figures, the new total written and never a delta.
5. Where the research plugin is set up, each finding is minted before any row is written, `flow finding … --evidence formal:Path.lean#decl --ref TASK`, the path relative to the workspace, not to the project's root, its title and summary drafted from the cold reader's sentences and its evidence the landed declarations alone; a fresh reader holds it to the declarations, and only then is it used.
   A read is recorded for the words the reader read: a finding it supports takes its crosscheck (`flow crosscheck`), and one it flags takes none; what is flagged is corrected and read again by a fresh reader, as the [freeze](../research/freeze.md) does, and a finding whose corrected words nobody read stays without a crosscheck.
   Then the result is registered by the project's rule, else the `method` skill's register test, and the rows and the boundary paragraph are written from the landed proof, each ADAPTER binder named as such and each UNANCHORED one with its reason.
6. The summary sites are swept — the status label, the abstract, the contributions, the settled-and-open lists, an earlier row's boundary, every negative-coverage sentence about the result's kind — found by the claims' own words.
7. Where the research plugin is set up, the flow closes the prover's task with `flow make` and answers the question by the one that settles it, `flow answer Q --by F`; a document's row names its finding by the label closing its line, which is the tie, and no `stated` item is added for the row, a finding never citing its own words, so the finding rests on the declaration alone; a failed handoff is `flow abort`, its refuting finding minted after it, tagged `refuted`, and read the same way.
   Every point the handback and the read-back raise has its line in the log entry, and the commit names its paths.
   Where the project keeps the record of runs, the landing records the prover's run, each cold reader's and the reader's of step 5 with `flow run add` before the commit, each with its outcome or its verdicts, a prover you ran in a session of your own with `--elsewhere`, a prover an earlier session dispatched found with `flow run pending --all`.

## The commands

| Command | What it does |
| --- | --- |
| `formal handback [--base REV] [--handoff DRAFT]` | the manifest diff against HEAD: the new public and private declarations, a new axiom marked among them and printed in a block of its own, `NEW AXIOMS`, the removals, the visibility flips, the field changes and the per-module counts; the instantiations of an existing generic, the new public ones listed and the private ones of that shape counted in one line after them; the joint-satisfiability witnesses owed; the guards added and removed in the workspace diff with the live total after the change; every document site citing a declaration of a touched module; and the commission, every name of the handoff's `Commissioned:` line sorted into four classes, landed, private (in the tree, not citable), already at base and absent; a cited name removed from the manifests that is in `[documents] upstream` moved upstream and is listed in a block of its own, `MOVED UPSTREAM`, one line a site, with no failure; exit 1 on a document citing a name now private or removed and not so listed, a citation being what `formal cite` reads as one, or such a name on a line that names its module's file; a word in backticks that only ends such a name, a variable's letter for one, is printed in a block of its own, `NOT READ AS CITATIONS`, one line a word with the count of its places, and the exit code does not count it; a word `formal cite` does not read, and that ends no name public now or at the base, is neither a failure nor listed; a word in backticks that ends any other touched name, one public now or at the base, and that `formal cite` reads as no citation, no `\lean{}` naming it, is no document site and is printed in a block of its own after the sites, `WORDS THAT END A TOUCHED NAME`, one line a word with the count of its places; such a word is a site all the same where its line names its module's file, with its boundary paragraph, or where it moved upstream, and that place is not in the block |
| `formal readback NAME… [-o FILE] [--depth N]` | the packet a cold reader writes each landed statement out from: the statement with its modifiers and scope lines (cut where the proof starts: the first `:=` outside brackets that no `let`, `letI`, `have` or `haveI` of the statement is still waiting for, so a local definition the statement binds is read whole), every project-local definition its elaborated statement refers to, to depth two (a definition's value too), read from the manifests' `uses` rows, so a projection, an inherited field, dot notation and an instance are Lean's and not guessed from the text, a helper declared under a definition's `where` clause or by a `let rec` shown with the definition it is declared in and named under its heading, docstrings and comments stripped, each scope line of a file once, a later declaration of the file followed only by the ones after those already shown, up to its own line; a manifest without the `uses` section is refused with the command that regenerates it, exit 2 |
| `formal rows [--json]` | every row of the manifests with its kind and fields, as `{"schema": 1, "rows": […]}` under `--json`, else each manifest's count per kind: the one read of the manifests outside the plugin; exit 1 where a row matches no kind |
| `formal resolve [--public] [--json] [--protocol] TARGET…` | whether each target (`Path.lean#name`, `Path.lean`, or a name; `-` reads them from the standard input) is a declaration or a module of the manifests, a line and the count for each that is not; `--public` also fails a private one; `--json` prints each target with every declaration its name could mean; `--protocol` is the research flow's call; exit 1 where one does not resolve, 2 where it could not run |
| `formal check [--json]` | the manifests parse and are the tree's, each read its named conditions under the project's own roots, the umbrellas import their modules where `umbrellas = true`, the packages import in order, the bindings resolve; `--json` prints `ok`, `problems`, `warnings` and `coverage` in the lines' place, the exit code the same |
| `formal modules [MODULE] [--grep WORDS] [--json]` | each module of the manifests with its package, its counted declarations and how many rows are public, private and axioms; with `MODULE`, its declarations with their kind and whether each is an axiom; `--grep` keeps the modules whose name holds each word; writes nothing |
| `formal decl NAME [--json]` | a declaration's module, file, kind, axiom flag, named conditions and instance classes, with what its `uses` rows say it uses and what uses it, and the same by its `proof` rows; a name several declarations carry lists each; exit 1 for a name none carries; writes nothing |
| `formal closure TARGET… [--from FILE] [--list] [--outside] [--json]` | what the targets rest on by statement, value and proof, a line a module, then how much lies outside; exit 1 for a target that does not resolve, 2 for a manifest without `proof` rows; writes nothing |
| `formal unused [--list] [--json]` | the declarations no other declaration names, counted a module, named with `--list`: where to look, not what to delete; exit 2 for a manifest without `proof` rows; writes nothing |
| `formal pages` | the page manifest the research [dashboard](../research/dashboard.md) mounts the formal component by, as JSON; writes nothing |
| `formal cite`, `formal anchors`, `formal register` | the three gates over the documents and what ships, each a pre-commit hook |
| `formal hypotheses [--base REV \| --baseline FILE [--update]]` | no public theorem shipped at the base gained a named condition |
| `formal witnesses [--base REV]` | the public theorems with two or more named conditions and no `_nonvacuous` witness, by module; a report |

Every command reads `formal.toml` at the project root (`--root DIR` for another, before the command or after it); `formal --help` prints every command and the manifest's row grammar, and needs no bindings file.
The [skill](../../plugins/formal/skills/land/SKILL.md) names every flag, and the kit's tests hold it to the script.

## The manifest

`scripts/DeclManifest.lean` beside the CLI generates a Lean package's declaration manifest after a genuine build: from the workspace, `lake env lean --run DeclManifest.lean --roots Root1,Root2 --out ../scripts/decls.txt`, with `--own` naming the roots whose Prop-valued definitions count as named conditions, by default every root built in the workspace's own packages; the roots taken are printed and written as the manifest's second line, `# own roots: A,B`, which `formal check` holds against `[packages]`, so a generate command passes `--own` only where the default is not the project's.
The setup copies the file into the workspace once and binds one command per package in `formal.toml`'s `[manifest] generate`; the prover session regenerates the manifests after the last declaration change, and the [flow](../research/flow.md) asks `formal resolve` about declaration evidence and reads none of them.
A manifest is a text file in a row grammar any prover's declaration list may follow, nine row kinds:

```text
module <module> <count>                a module and how many declarations it counts
<module> <name>                        a public declaration
private <module> <name>                a private one (counted, not citable from outside)
field <module> <name>                  a structure projection (citable, not counted)
hypothesis <module> <theorem> <cond>   a public theorem's named condition
instance <module> <theorem> <class>    a class one of its instance binders carries
uses <module> <decl> <const>           a project declaration the decl's elaborated statement refers to
axiom <module> <name>                  a counted declaration that is an axiom in the compiled environment, beside its own row
proof <module> <decl> <const>          a project declaration the decl's proof names, and no `uses` row of it does
```

The generator walks the compiled environment, so it needs the build current, and its counting rule is stated in its own header; another prover writes the same nine row kinds with its own tool.
The `uses` rows are the elaborated environment's answer to what a statement refers to: for each counted declaration, the project declarations its type uses and, for a definition, its value too, a structure projection mapped to its structure through the environment's projection info and a constructor, recursor or generated helper to the declaration it belongs to, an upstream name dropped; a `match` or an extracted proof that Lean shares between declarations is read as what it refers to, not as the declaration it is named under; the header line `# uses rows: N` says the section was written, so `formal readback`, the one command that reads them, refuses a manifest of an older generator and says to copy the generator over and regenerate.
The `axiom` rows are the compiled environment's answer to which counted declarations are axioms, never read from the source text; the header line `# axiom rows: N` says the section was written, and `formal handback` says of a manifest without it that it carries none and that the generator is to be copied over and the manifests regenerated.
The `proof` rows are what a proof names: for a theorem the project's declarations in its proof term and in the helpers Lean made for it, for any declaration those in the proofs Lean set apart from it, a helper's statement counted with it, and a constant that is a `uses` row of the same declaration left out.
A tactic that leaves no name in the term, such as a rewrite closed by unfolding, leaves no row; the header line `# proof rows: N` says the section was written, and `formal closure` and `formal unused` refuse a manifest without it.

## The checks

The `formal` plugin's checks report in words rather than codes.
Each exits 0 when clean, 1 when it found problems, each printed with its place, and 2 when it could not run, so a hook or a CI job never reads "did not run" as "clean"; each ends with a coverage line saying what it looked at.

### `formal rows` and `formal resolve`

`formal rows --json` prints `{"schema": 1, "rows": [{"kind": "decl", "file": "scripts/decls.txt", "line": 12, "module": "Lib.Foo", "name": "lemma_L"}, …]}`: every row in the manifests' order with `kind`, `file`, `line` and `module`, and the kind's own fields under the names the grammar gives them — `count` for `module`; `name` for `decl`, `private` and `field`; `theorem` and `condition` for `hypothesis`; `theorem` and `class` for `instance`; `decl` and `const` for `uses` and `proof`; `name` for `axiom` too.
A project's own script reads the manifests through it and filters the rows by the kinds it knows: a new kind is a new value of `kind` under the same schema number, which moves only when a kind's fields change, so an old reader ignores it.
A row matching no kind exits 1 with its file and line and prints no JSON, since a row is never absorbed into another kind; `formal check` stays the strict validator of a manifest.

`formal resolve` answers for a list of names of the project's own and for the research flow's `formal` evidence.
A target is `Path.lean#name`, `Path.lean` (a module) or a name with no path, the module scope left out.
The module is the path without `.lean`, `/` read as `.`, and its file under the directory `[packages]` binds for its root must exist; a module resolves where a `module` row names it, and a name where a `decl`, `private` or `field` row's name is it or ends in `.` and it, among the rows of the module where a `module` row names it, or where it is `Module.name`, a declaration with the base `name` in a module that `Module` ends on a component boundary.
It prints one line for each target that does not resolve, with why, then the count, and exits 0 where all resolve, 1 where one does not, and 2 where it could not run: no `formal.toml`, a manifest missing, or a row matching no kind.
`--public` also fails a target whose every reading is a private declaration; without it a private one resolves, which is the flow's claim, existence.
`--json` prints one JSON document in the lines' place, `{"schema": 1, "targets": [{"target": "Host.lemma", "readings": ["Root.Host.lemma"], "ok": true}, …], "ok": true}`, an object for each target in the order given.
Its `readings` are every declaration the name could mean, public and private and in no module's scope, so a project's own tool that counts every reading of a name, a visibility closure for one, reads them and keeps no copy of the rule that can drift from the gate's; a module has none, and a target that does not resolve carries its `why`.
The text's lines and exit code stay as they are.
`--protocol` is the flow's call: one JSON request on the standard input, `{"protocol": 1, "form": "formal", "items": […]}`, one JSON answer on the standard output, `{"protocol": 1, "items": {TARGET: {"ok": true} | {"ok": false, "why": "…"} | {"unchecked": "…"}}}`, with exit 0 whenever it answered; a manifest that is missing leaves every item unchecked, with the command that regenerates it, and the protocol is described on [the flow's page](../research/flow.md#evidence-resolvers).

### `formal modules`, `formal decl` and the dashboard's pages

`formal modules` prints a line for each module of the manifests, in their order, with its package (the root its name begins with), the declarations its `module` row counts, and the `decl`, `private` and `axiom` rows it holds as public, private and axioms; `--grep WORDS` keeps the modules whose name holds each word, in any case.
`formal modules MODULE` prints a line for each declaration of the module with its kind, `public`, `private` or `field`, and `(axiom)` where an `axiom` row stands beside its own.
`formal decl NAME` prints the declaration, its module, its file from the project root, its kind and whether it is an axiom, the named conditions and instance classes its `hypothesis` and `instance` rows give it, and the declarations its `uses` rows name and the ones whose rows name it.
Under `proof uses` and `used in proofs by` it prints the same two by the `proof` rows, and on a manifest without them it says ``proof uses: not read, the manifest predates the proof rows``.
A name is the declaration's full name where one carries it, else every declaration the name could mean as `formal resolve` reads it; where that is several, `formal decl` lists each, `Path.lean#name` keeping to that module's, and where it is none, it exits 1 with the words of `formal resolve`.
Each exits 1 where a module or a declaration is not in the manifests or a row matches no kind, and 2 where `formal.toml` or a manifest is missing, and each writes nothing.

`--json` goes before the command, as the dashboard asks it, or after it, and prints one object with `ok`.
`formal --json modules` answers `records`, a module each with `module`, `package`, `declarations`, `public`, `private` and `axioms`; `formal --json modules MODULE` answers `records`, a declaration each with `name`, `kind`, `axiom`, `module` and `file`.
`formal --json decl NAME` answers `records` with the one declaration and its `conditions` and `instances`, and four `refs` sections, `uses`, `used_by`, `proof_uses` and `proof_used_by`, with `proofs_read` false and the last two empty where a manifest has no `proof` rows, each item `{"id": "formal:Path.lean#name", "title": name, "type": "declaration"}`, so the dashboard links it; a name several declarations carry answers its `target` and its `readings` as `formal resolve --json` does, and `candidates`, an item for each the page links; a name none carries answers `"ok": false`.
`formal --json check` answers `ok`, `problems` (each a `msg`), `warnings` (none, the check has no warnings) and `coverage`, the manifests, the rows counted by kind, the packages, the documents and how the tree is read, as the plain line names them, and exits as `formal check` does; `formal rows --json` and `formal resolve` are as they were.
`formal --json pages` answers the manifest of the component `formal`.

With the `formal` plugin installed beside the `research` plugin and `formal.toml` at the project root, the [dashboard](../research/dashboard.md) mounts the component at `/formal`, in a workspace of its own, `Formal`.
Its pages are four reads that write nothing: `/formal`, the modules, which `?grep=WORD` narrows; `/formal/m/MODULE`, a module's declarations; `/formal/d/NAME`, one declaration with the declarations it uses and the ones that use it, by statement and by proof; and `/formal/check`, the result of `formal check`.
A `formal:Path.lean#name` in any page's text, the form a flow's `formal` evidence is written in, links to the declaration's page.

`formal closure TARGET…` and `formal unused` read the `uses` and `proof` rows of every bound manifest as one graph, so a declaration of one package that names one of another is followed across.
A target of `closure` is a declaration's name, a module (`Path.lean` or its name), or `Path.lean#name`, which keeps to that module; `--from FILE` adds one target a line.
A name a declaration carries in full is that declaration, a shorter one is every declaration it can mean, listed before the counts, and a structure's field is its structure.
Two `private` declarations of one name in two modules are two declarations.
`closure` prints a line a module of what lies inside, then how much lies outside, `--list` naming the former and `--outside` the latter.
`unused` counts, a module, the declarations no other names, and `--list` names them.
A declaration reads as unused where it is named only by a document, by a finding's evidence, by a tactic or an attribute at elaboration, or from outside the roots, and where a proof closed by unfolding left no name of it, so half of a library may read so, its headline results among them: this is where to look, not what to delete.
`--json` prints `ok` and, for `closure`, `targets`, `notes`, `declarations`, `of`, `inside` and `outside`, the last two the names of each module; for `unused`, `declarations`, `count` and `unused`.
Each exits 2, with the way on, where a manifest has no `proof` rows or holds another number of `uses` or `proof` rows than its header says.

### `formal check`

`formal check` reads `formal.toml` and reports:

- a workspace that is not a directory, or the prover session's instructions file missing;
- a package root with neither `<Root>.lean` nor `<Root>/` under the directory `[packages]` binds it to;
- a declaration manifest missing, with the command that regenerates it, or a row outside the grammar `formal --help` prints;
- with `[packages]` bound: the manifests' modules not the tree's (the files on disk under each root, those git ignores left out), the missing and the extra named with the command that regenerates them, and a module counted under a root `[packages]` does not bind;
- with `[packages]` bound, each manifest's `# own roots:` line, the roots whose Prop-valued definitions the generator read as named conditions, against `[packages]`: a manifest without the line (an older generator's, to copy over and regenerate), a root `[packages]` does not bind (a library required by path from outside the project), and a bound root the package's modules import, directly or through another module, left out (a package required by git, under `.lake/packages/`, or an explicit `--own` that misses it);
- with `umbrellas = true`, a root's umbrella `<Root>.lean` not importing a module under `<Root>/` itself, or importing one not in the tree (a module the package's lakefile declares as a library root of its own stands outside the umbrella);
  a new setup writes `false`, and nothing is lost: a module no root reaches is missing from the manifest and fails the line above either way, while a main file that imports some modules through others passes;
- a module importing a module of a later package of `[workspace] package_order`.

Its coverage line names the manifests with their row counts by kind, the packages bound and the documents scanned, and says the prover tree itself is not built.

### `formal cite`, `formal anchors`, `formal register`

Three gates over the documents and what ships, each bound in `formal.toml`, each exiting 1 with every site named and 2 when it could not run:

- `formal cite`: no document matching `[documents] scan`; a declaration name a document cites that resolves nowhere, resolves only to private declarations, or is a dotted name scoped by a namespace or a module of the manifests and names no declaration; a cited `X.lean` that is not a module; an API-docs link to a module not in the tree; a name bound as retired that the manifests still hold.
  A dotted name is read where its first component is a namespace segment at any depth of a declaration's name or a module's last component: it resolves to every declaration it ends on a component boundary (`Host.lemma` for `Root.Host.lemma`), to a declaration of a module by `Module.name` (`Code.thing` for a declaration with the base `thing` in `Root.Code`, the form `formal resolve` reads too), or to a module by the path written from below a root (`Code.BitGates` for `Root.Code.BitGates`), and is drift where it is none of these.
  The allowlists and `[documents] ambiguous_namespaces` are read first, and a dotted name whose first component is none of these, no module's last component and no base name of the manifests is an upstream name and stays unread.
  A name an upstream library shares with a module's last component (`Basic`, `Matrix`) or with a namespace segment goes in `ambiguous_namespaces`, which leaves the names under it unread.
  A name under such a namespace that is also a declaration's base name is still read as a declaration-scoped name, and resolves where it is itself declared.
  Names are read as Lean writes them: a part may hold `?`, `!` or a letter past ASCII, or stand in «…» with dots and spaces inside.
  A bare name has the shape asked of any bare name, four characters or more with an underscore or a case hump, and one with such a sign or letter must also end a name of the manifests, so a document's own notation (`η_max`, `n_t!`) is passed over.
  So is a bare name of that kind whose declaration has gone, which `formal handback` is there to catch.
  A dotted token that would drift and is the very name of a file the project holds, `Host.md` beside a namespace `Host`, is taken for that file and not for a citation: the files are those git tracks and those it does not ignore, or the tree's where git does not answer; a workspace that is a repository of its own has its files counted too.
  Its coverage lines count the resolutions by kind and the allowlisted names by list, and `formal cite --json` prints in their place one JSON document listing each citation that resolved (document, line, token, kind and the sorted declarations it resolved to), the allowlisted tokens by list, `unread` (each dotted token left unread because its first component is in `ambiguous_namespaces` and would otherwise be read: document, line, token and that namespace), the tokens read as files of the project (`files`, which the text lists too), the drift and `ok`, with the text's exit code, so a tool that needs the cited declarations reads them rather than copying the rule;
- `formal anchors`: no file matching `[anchors] scan`; an anchor by number into a [LaTeX document](#a-document-in-latex); a `[Key] §N`, `[Key] Theorem N.M` or `[Key] Appendix X` naming no heading, statement of that kind or appendix of the key's document, or a statement riding a section it is not in; the bare keys and the § lines with no key are counted, not checked;
- `formal register`: a line of a shipped file matching a bound pattern class after the sanctioned expressions are cut; a `.lean` file name a shipped file in a file class's scope mentions that is no module of the class's packages and that no `allow` expression matches as written (a bare-name expression lets no path-qualified mention through); a class reaching no file, a file class naming a package with no tracked `.lean` file, or an empty scope. A package directory outside the repository, a library required by path, is listed by what its own repository tracks, or by its `.lean` files on disk where it is in none, a build's `.lake/` left out.
  Its coverage line counts the files each class reads, and the modules of each package where a file class is bound.

`formal hypotheses` exits 1 where a public theorem shipped at the base, or listed in a baseline, gained a named condition, and says INERT, exiting 0, where the manifests carry no `hypothesis` row; `formal witnesses` is a report and exits 0.

### A document in LaTeX

A file of `[documents] scan` or of `[anchors]` whose name ends `.tex` is read as LaTeX and any other as Markdown, with no setting, so a project may have both.

| Command | Read in a LaTeX document | Not read |
| --- | --- | --- |
| `formal cite` | leanblueprint's `\lean{A, B}`, each name whole: where the innermost environment around it is marked `\leanok`, a name the manifests lack is drift; where `\mathlibok`, it is Mathlib's; with neither, it is counted as planned, a `\leanok` in the proof alone among these | |
| `formal cite` | `\texttt`, `\verb`, `\lstinline` and `\mintinline`, read as backticked names are | a name in another macro |
| `formal handback` | the same sites, as document sites to re-read | boundary paragraphs |
| `formal anchors` | a `[Key] §N`, numbered statement or appendix whose document is LaTeX is refused: cite its label | the numbers, which the typesetter writes; a label after a key is not checked |
| all | each file of the globs, on its own | comments; `verbatim`, `lstlisting`, `minted` and `comment` environments; `\iffalse`; what follows `\end{document}`; what a macro of `\newcommand` stands for; `\input` and `\include`, which are not followed |

## Words

- **guard, guard family** — a checked expectation beside a theorem (`#guard_msgs` over `#print axioms` in Lean) that a declaration's axioms, or a named instance's value, are as stated; a family is the set of instances that pin a theorem's hypotheses as load-bearing.
- **instantiation of an existing generic** — a landed declaration that is an existing generic theorem at one instance (`mul_comm_int` under `mul_comm`), the shape a report compresses into a clause.
- **drift, drift list** — the document sites a landing makes false or stale — figures, boundaries, citations — reported verbatim by the prover session and swept by the root session.
- **read-back packet** — a landed statement with the project-local definitions it names, docstrings and comments stripped, for a reader who has not seen the document.
- **binder tiers** — VERBATIM, ADAPTER, IMPLIED, UNANCHORED: what each binder of a landed declaration is against the document's statement.
- **umbrella** — a library root's file `<Root>.lean`, importing the modules under `<Root>/`; `formal check` reads it.
- **named condition** — a binder of a public theorem whose type is one of the workspace's own Prop-valued definitions, applied in full; the manifest's `hypothesis` rows, which `formal hypotheses` ratchets.
- **internal register** — the words of the project's own process (record ids, stage labels, private paths), which a docstring never carries since it renders into the public API docs; `formal register` reads what ships for them.
