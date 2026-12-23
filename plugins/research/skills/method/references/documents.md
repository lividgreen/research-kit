# Reviews, terms and documents

This file holds how a review is answered, what things are called, what a document holds and when a result enters one, and a session opens it before a review pass and before it writes or changes a document.

## Review

- A structural pass and a correctness pass find disjoint defect classes; a section is reviewed only after both.
- The citation discipline applies inward: open the exporting statement before citing it, even when it sits three paragraphs up in the same file.
- A correction reaches every summary site — the headline, the abstract, the registry, the companion prose, a library docstring that summarizes the result — not only the detailed site where it was found; the project binds the list.
- A scope qualifier sits on the claim, not on the sentence's conclusion.
- A negative-coverage sentence ("nothing in this work does X") is a claim about every document at once; its counterexample is usually a companion's own headline result under a hypothesis — and every landing re-reads such sentences for the landed result's kind, since no gate does.
- A sentence found false of the artifact is corrected by the session that finds it, at its exact size, in that session; it is never put to the project's owner as a choice. The owner decides scope and significance; whether a false sentence stands is not a decision. A project whose instructions file says the owner is asked before any correction has opted out, and the session then puts the sentence, its evidence and the correction to them instead.
- Crediting the work with settling a NAMED external result requires reading that result's primary source first — its quantifiers, its resources and the author's own caveats; a partial match names the special case proved and the gap; the `attribution` skill runs the check.
- A consistency audit across documents is the `audit` skill, and argument-level scrutiny the `scrutinize` skill; answering a review, triaging a review of a public artifact and an outsider pass follow [`references/reviews.md`](reviews.md).

## Terminology

- An object the literature names is called by that name, verified at a primary source before it is written; a term of the project's own stands only where no established one exists, defined once where it is introduced.
- One invented term is never replaced by another invented term.
- The rule reaches names in code: a declaration, a file or a namespace carrying a term the literature names otherwise is renamed to the literature's.
- A dependency graph has sources (what depends on nothing) and sinks (what nothing depends on); a directory or module tree has roots and leaves; the two vocabularies are not mixed, and "leaf" never means light or small.

## Documents

- Where the documents form a dependency graph, a core document never cites the sink: a citation of the capstone that imports the others runs against the direction; if the citing sentence is load-bearing, the documents are reorganized — the content moves to the capstone or the dependency is cut — and that is put to the owner; if it is not, the citation goes.
- One document holds a class and its generalization, never two siblings; when two documents fit a result, the later one in the graph takes it and cites the earlier, or the statement is split so each part lands where it is owned.
- A document states results the records hold as findings and names each by its label (`<!-- finding-0090 -->`, in LaTeX `% finding-0090`, the flow skill's "Documents compiled from findings" (`references/evidence.md`)); a result is minted as a finding before a document states it.
- Where the project has no rule of its own, a landed result enters a document when it:
  - changes a sentence the document already has — settles or narrows a stated open, falsifies a negative-coverage sentence, closes a gap a boundary names;
  - is a step on an open the document names, registered as a step with one sentence saying how it falls short;
  - is a statement over a class a reader recognizes that continues a section's own story;
  - is interesting on its own, registered as a labelled side story.

  Otherwise it is library content, described where the artifact is described and registered in no document.
  The form is a specific numbered result with its rows and boundary, never a thesis rewrite, and the headline gets one sentence at most.
  The landing names the clause that fired, or why none did, so that reversing it costs the owner one word; the owner is asked first only when the result needs a new section or document, changes an abstract or a headline, or meets a clause while a clear reason keeps it in the library.
- A published document points only at what its reader can open: no path into the development repository, no record id, no note that scripts are kept there; the development's computation may be stated as provenance, which asks the reader to open nothing.
- A document for an outside reader posts fresh, with no "updated since" note and no version diary; the development dates in an artifact's rows are provenance and stay.
- A document for an outside reader says how AI was used in it.
- A class claim is kept apart from an instance claim, and each sentence says which it makes.
- A document reviewed whole is iterated by draft, rigorous review and full rewrite, not by incremental patches.
- No file names a version or a version DOI except where the version is its subject — release notes, a changelog, a comparison, a dated record — and the rest point at the releases page and the concept DOI, since a version DOI exists only after its tag and is always one behind; a document that goes out names the released version its results were checked at, which is where the version is its subject.
- A release's title and notes say what the release changes and nothing the front page already promises, and a commit names the version only when it is the bump.
