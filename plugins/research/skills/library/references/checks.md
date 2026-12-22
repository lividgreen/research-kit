# What the check enforces

This file holds the rules `library check` holds a card and a document to, and a session opens it where a failure's own line does not settle what to do.

## Rules the check enforces

- A card's front matter is in the form the tool writes, its fields are the card's fields and no other, and its kind is one the project lists.
- The key is the file's name, in lowercase letters, digits and hyphens.
- No two cards share a DOI, an arXiv identifier or any other identifier.
- The read grade is legal, a read in parts names the parts, a read carries its date unless the card is seeded and the date was never recorded, and only a seeded card is ungraded.
- `via` and `related` name other cards, every related link is named back, and a card's body cites only keys that are cards.
- A recorded copy lies inside the store when it has an address and inside the kept directory when it has none, and, when it is on disk, matches its hash.
- The extracts are in the addressed form, each id once on its card, each saying something, each dated; a card graded unread carries one only with a `via`; a body cites an extract only where the card carries it.
- Where a copy with text is kept and the extract does not declare itself unanchored, its quotations and its numbered locator stand in the kept text, and each quotation holds a word to compare.
- A card naming a file of the project is of an internal kind and its file exists; a card of an internal kind names its file; no file has two cards; an internal card records no other copy; every file under a bound directory has a card; no reference entry of a bound document is tied to an internal card.
- An excluded card carries its reason and date, and a registered one carries no exclusion.
- Every date is a date and none is in the future.
- The body is one sentence per line, and is `## Notes` then `## Extracts` with no other section.
- The committed index equals a fresh render.
- The watches and the candidates parse: a watch has a name of its own, one of the four kinds, a card that exists or a query, and a `since` that is a date; a candidate has an identifier and a state, and one set aside gives its reason.
- Every reference entry of the bound documents is tied to exactly one registered card, and every line under the heading written like an entry is read as one.
- A card an entry is tied to is not graded `unread` without a `via`.

`library check` ends with six coverage lines, so a green says what it did not look at, and that it asked no resolver:

1. the cards by grade, the cards set aside, the copies verified, the copies recorded but not on disk, the copies with no text and the count of the copies obtained by hand, their keys under `--json`, the store, the kept directory, and the files citing sites are computed from;
2. the cards written by a resolver and the cards typed by hand, how many carry a verify stamp and the oldest stamp's date;
3. the internal documents and the directories held to them;
4. the extracts, how many a kept copy bears out and how many are unanchored for which reason;
5. the watches, how many have never run, the identifiers seen and the candidates proposed and set aside, with the statement that no run is due;
6. the entries read, in how many documents, the cards they are tied to by read grade, and the registered cards no entry cites.

`library.py --selftest` plants one defect per code the check reports, fails when one is planted nowhere, and must stay green.
