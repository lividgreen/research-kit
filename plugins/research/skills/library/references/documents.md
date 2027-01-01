# The project's documents

This file holds what is special about a card for a document of the project itself, the worklist of sentences that credit a document against a named work, and how a document's reference entries are tied to cards, and a session opens it when it registers such a document, runs `library claims` or meets a reference entry the check names.

## Internal documents

A document of the project itself — a deep-research report, a survey, a review, a dated record, anything made here or handed in — is a work like any other and has a card: a kind the project lists as internal, and `file`, the tracked path it stands for.
It is the special case in three ways and no more.
Its file is its copy: nothing is fetched, kept or hashed, `library page` reads it by its headings, `library find --text` searches it with the kept copies, and an extract on it is anchored in the file.
No bound document may cite it: a reference entry that agrees with an internal card fails the check, since a reader of the document cannot open it; a record, a log entry or another card cites it by its key as it cites any card.
Every file under the directories the project binds has its card, so a new document lands with one: `library register "Title" --kind report --file PATH`, with whoever produced it as its author where that is known and nobody where it is not.
Its notes are what the notes of any card are, and matter more: what of it was confirmed at a primary source or by a call, what was not, where it disagrees with another, and that nothing rests on it alone.

## Claims

`library claims` reads the bound documents for sentences of the shapes that credit the document against a named work — a verb of settling, a first, an identification — and lists each one that carries the first author's surname and the year of a card the document's references are tied to, with that card's extracts.
The shapes are regular expressions the project may replace in `library.toml` (`[claims] shapes`); the defaults are generic, and a project with a prover adds its own words there.
A sentence at a card with no extract is unverifiable from the library: the work is to be read and the extract written before the sentence is trusted; the `attribution` skill runs that check from this list.
The list is a worklist and never a verdict, and a sentence that names no carded work is not on it.

## Reference entries of the project's documents

A document's reference entry writes no key: it names the work, and the check ties it to a card.
An entry is a line of the section under the bound level-2 heading (`## References` by default) that opens with the authors and the year in parentheses — `Jen, E. (1990). *Title*. Venue.`, `(2005, March 3)` and `(n.d.)` or `(in press)` as well, an entry with no year tied only to a card with none — one entry per line; in Markdown a numbered bibliography or a level-3 heading is not read, and the check names each line under the heading that is written like an entry — a list item, a line opening with a surname and an initial, a year in parentheses with only names before it — and is not read as one, while a paragraph of prose under the heading that mentions a year late is left alone.
An entry is tied to a registered card when the card's title agrees with the entry's — the two normalized, agreeing at a similarity of at least 0.85 — and the card's first author's surname and its year both stand in the entry as words: the same check a candidate passes, made offline.
Every entry must be tied to exactly one card: an entry with no card fails, and so does an entry two cards agree with.
So a new entry in a document needs its card in the same change, and an entry whose year, title or first author is wrong fails until the document or the card is corrected — whichever the work's own record contradicts.
The failure names the nearest card and which of title, first author and year disagreed, and where the year disagreed and the card's venue names the entry's year, says so: a card typed from a preprint carries the preprint's year, and a work cited in its journal version takes the journal's.
A work a document cites that is graded `unread` and names no `via` fails: either it was read, or it is known through a work that was.
The title of an entry is read from its emphasized span where it has one, else from the first sentence after the year; an annotation after the work's own data is set aside.

A LaTeX document, a file ending `.tex`, writes no such section: its entries are the entries of its `.bib` files that it cites, by `\cite`, `\citet`, `\citep*`, `\autocite`, `\parencite`, `\nocite` and their like, each tied to a card by the same rule, the title taken from the `.bib` field (with its `subtitle`), what an entry does not say taken from the one it `crossref`s, and `library cited` lists each `\cite`.
The `.bib` is found by `\bibliography` or `\addbibresource`, so the bound globs take the file that names it along with the chapters; a key in two is read from the one the citing file names, else from the one named nearest to it, and of a key repeated in one file the first stands.
A key that no `.bib` holds fails; a key that only a `\bibitem` of a `thebibliography` holds is not checked, and the check's last line counts such keys.
Comments, `verbatim` and `lstlisting` blocks and `\iffalse` are not read, a macro is not expanded and `\input` is not followed; `library claims` and `library citecheck` do not read a LaTeX document.

`library check` ties each entry to a card; `library citecheck` ties the document's text to its entries, so the two close the chain from a sentence to a card.
It reads the author-year citations of the text outside the references section, its code and its front matter — `Jen (1990)`, `Brummitt and Rowland (2012)`, `Smith et al.'s (2001)`, `van der Waals (1873)`, `Smith's (1990)` as Smith's, `Jen and others (1990)` as `Jen et al. (1990)`, `Jones–Brown (2004)` as the work of two whose first is Jones (or of the one person an entry lists as `Jones–Brown`), `El Yacoubi (2008)` with its particle's capital, and, inside parentheses, `(Kneser, 1953; see also Jen, 1990a, b, p. 4)`, a letter alone continuing the year before it — and leaves a capitalized word before a year that is no author, such as `(In 2020)` or `(March 2021)`, alone.
A hyphen stays inside one name (`Garcia-Lopez`).
The names before a year are read as one list, and the entries say where in it the citation starts, so an opening word is no author (`Recently, Kapoor, Bloom and Lee (2017)`), even one with an entry of its own, while a list in the wrong order still fails.
An entry that leaves authors out (`et al.`, `and others`, an ellipsis) cannot be held to the later names of a list, so only its first author is looked for there, and where the citation starts after another name (`In Coq, Kapoor and Bloom (2017)`) a note says that the later ones are not checked.
A last name that only a comma parts from those before it is read by itself, since no list ends so (`However, Smith (2001)`).
`and others` is a citation only where a name of the list is some entry's first author; otherwise it fails nothing and a note says so.
A possessive with one to three lower-case words before the year, none of them `and`, `or`, `nor`, `but`, `in`, `since`, `until`, `before`, `after`, `during`, `from` or `by` (`Kneser's theorem (1953)`), is read only where an entry answers both the name and the year: it cites that entry and never fails a line of its own, since the year may be another's (`Smith's lemma (1990)`), and a wrong year there fails nothing by itself: it shows only where the entry is then cited nowhere.
A word written as no surname is — in capitals, with three capitals in one of its hyphen-joined parts (`NeurIPS`, never `Garcia-MacDonald`) or with a digit, such as `(NeurIPS 2019)` or `(Q3 2021)` — is read as a citation only where an entry's first author bears it, as `(OECD, 2019)` does.
A citation is answered by an entry whose first author's surname, the name before the first comma, `and` or `&`, is the cited name and whose date is the cited one, a letter suffix included (a `II`, `III`, `IV`, `Jr` or `Sr` after that surname may be left off, so `Culik II, K.` answers `Culik (1988)`), so `Jen (1990a)` needs the entry of `(1990a)` and a citation of the second author answers nothing; every entry must be cited at least once, and a line under the heading written like an entry and not read as one is named, since no citation reaches it.
A numbered citation, a key and a footnote are not read, and the last line says how many citations and entries were; a file that is not there, or no document given and none bound, exits 2.
