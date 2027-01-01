# The selftest of library.py, run by `library.py --selftest` in that script's own names, which is why it imports nothing.

SELFTEST_TOML = """
[paths]
library = "library"
store = "library/.store"
[cite]
prefix = "lib:"
scan = ["records", "library/cards"]
[find]
limit = 10
[copy]
text_command = ["PYTHON", "-c", "import sys; sys.stdout.buffer.write(open(sys.argv[1], 'rb').read()[5:])", "{file}"]
""".replace('"PYTHON"', json.dumps(sys.executable))


SOURCE = Path(__file__).read_text(encoding="utf-8")


def latex_selftest(expect):
    """A LaTeX document's reference entries, the `.bib` entries it cites, beside a Markdown document that says the same."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "library.toml").write_text(SELFTEST_TOML + '[entries]\ndocuments = ["papers/**/*.tex"]\n')
        papers = root / "papers"
        (papers / "chapter").mkdir(parents=True)
        today = "2026-12-23"
        run = lambda *argv: dispatch(Config(root), list(argv), today=today, as_json=True, quiet=True)
        for key, title, author, year in (("jen1990", "Aperiodic cellular automata dynamics", "Jen, E.", "1990"),
                                         ("muller2001", "On the theory of steps", "Müller, K.", "2001"),
                                         ("mathlib2020", "The Lean mathematical library", "The mathlib Community", "2020")):
            run("register", title, "--kind", "article", "--key", key, "--author", author, "--year", year, "--read", "skimmed")
        (root / "strings.bib").write_text('@string{pd = "Physica " # "D"}\n', encoding="utf-8")
        (root / "refs.bib").write_text(
            "@comment{ @article{jen1990, title = {Not read}} }\r\n"
            "@article{jen1990, author = {Jen, Erica}, title = {Aperiodic {cellular} automata dynamics}, journal = pd, year = 1990}\r\n"
            "@article{jen1990, author = {Other, O.}, title = {A repeated key stands second}, year = 1991}\r\n"
            '@book(muller2001, author = {M{\\"u}ller, Karl and John von Neumann}, title = "On the theory of {s}teps", date = {2001-03-01})\r\n'
            "@inproceedings{mathlib2020, author = {{The mathlib Community}}, title = {The {L}ean mathematical library}, year = {2020}}\r\n",
            encoding="utf-8")
        (papers / "main.tex").write_bytes(b"\\documentclass{article}\n\\bibliography{strings,refs}\n\\input{chapter/one}\n")
        (papers / "chapter" / "one.tex").write_text(
            "\\newcommand{\\see}[1]{\\citet{#1}}\n\\citestyle{authoryear}\n"
            "As \\citet{jen1990} and \\citep*[see][p.~3]{muller2001,\n mathlib2020} say. % \\cite{nobody}\n"
            "\\autocites[1]{jen1990}[2]{muller2001} \\verb|\\cite{inverb}| \\url{http://x/%20} \\parencite{jen1990}\n"
            "\\begin{lstlisting}\n\\cite{inlisting}\n\\end{lstlisting}\n", encoding="utf-8")
        ents = run("entries")[1]["entries"]
        expect("a LaTeX document's entries are the .bib entries it cites, in a chapter whose main file names the .bib: @string, "
               "a repeated key, nested braces, accents, a body's name and @comment read as BibTeX reads them, each tied to its card",
               sorted((e["doc"], e["keys"][0] if e["keys"] else None, e["year"]) for e in ents)
               == [("refs.bib", "jen1990", 1990), ("refs.bib", "mathlib2020", 2020), ("refs.bib", "muller2001", 2001)]
               and any(e["entry"].startswith("Jen, Erica (1990). Aperiodic cellular automata dynamics. Physica D.") for e in ents)
               and any("Müller, Karl, von Neumann, John (2001)" in e["entry"] for e in ents)
               and any(e["authors"] == "The mathlib Community" for e in ents))
        hard = bib_entries('@book{b, author = "Ann Lee AND Bo Ng", title = {{\\OE}uvres}, subtitle = {Vol.~1}, year = 2001}\n'
                           '@inproceedings{c, title={T}, crossref={p}}\n@proceedings{p, title={Proc}, year={1999}, publisher = {ACM Press.}}\n')
        entry = bib_entry(hard["b"][2])[0]
        expect("a .bib's ligature, its subtitle and an AND in capitals are read", entry == "Lee, Ann, Ng, Bo (2001). Œuvres: Vol. 1.")
        (root / "x.bib").write_text('@inproceedings{c, author={Lee, A.}, title={A title}, crossref={p}}\n@proceedings{p, title={Proc}, year={1999}, publisher={ACM Press.}}\n')
        (root / "x.tex").write_text("\\bibliography{x}\n\\cites[{see~[3]}]{absent}[p.~2]{c}\n", encoding="utf-8")
        got = tex_references(Config(root), [root / "x.tex"])["entries"]
        expect("an entry takes what it does not say from the one it cross-references, a note may hold brackets and \\cites takes each group",
               [e["entry"] for e in got] == ["Lee, A. (1999). A title. Proc."])
        (root / "x.bib").unlink()
        (root / "x.tex").unlink()
        cited = run("cited", "jen1990")[1]["sites"]
        expect("library cited lists each line that cites the key, beside the .bib entry, and no comment or verbatim",
               sorted((s["path"], s["line"]) for s in cited) == [("papers/chapter/one.tex", 3), ("papers/chapter/one.tex", 5), ("refs.bib", 2)])
        code, out = run("check")
        expect("the check passes: a comment, \\verb, lstlisting, \\citestyle and a macro's #1 cite nothing", code == 0 and not out["problems"])
        (root / "library.toml").write_text(SELFTEST_TOML + '[entries]\ndocuments = ["docs/*.md"]\n')
        (root / "docs").mkdir()
        (root / "docs" / "a.md").write_text("## References\n\nJen, E. (1990). Aperiodic cellular automata dynamics. Physica D.\n"
                                            "Müller, K. and von Neumann, J. (2001). On the theory of steps.\n"
                                            "The mathlib Community (2020). The Lean mathematical library.\n", encoding="utf-8")
        expect("a Markdown document that says the same ties to the same cards",
               sorted(e["keys"][0] for e in run("entries")[1]["entries"] if e["keys"]) == sorted(e["keys"][0] for e in ents if e["keys"]))
        (root / "library.toml").write_text(SELFTEST_TOML + '[entries]\ndocuments = ["papers/**/*.tex"]\n')
        other = papers / "other"
        other.mkdir()
        (other / "own.bib").write_text("@misc{jen1990, author = {Jen, E.}, title = {Another paper of the same key}, year = 1999}\n")
        (other / "o.tex").write_text("\\addbibresource{own.bib}\n\\cite{jen1990} \\cite{gone}\n\\begin{thebibliography}{9}\n\\bibitem[{A (2)}]{inline} A.\n"
                                     "\\end{thebibliography}\n\\cite{inline}\n", encoding="utf-8")
        ents = run("entries")[1]["entries"]
        expect("a key in two .bib files is read from the one the citing file names, and each entry has its own .bib",
               {(e["doc"], e["year"]) for e in ents if e["authors"].startswith("Jen")} == {("refs.bib", 1990), ("papers/other/own.bib", 1999)})
        out = run("check")[1]
        said = [p["msg"] for p in out["problems"] if "\\cite" in p["msg"]]
        expect("planted: a key no .bib holds → L12 in words of its own, at its line, and a \\bibitem's key is counted and no problem",
               said == ["\\cite{gone}: no .bib file the documents name holds this key"] and out["coverage"]["bibitems"] == 1
               and [p["path"] for p in out["problems"] if "\\cite" in p["msg"]] == ["papers/other/o.tex:2"])
        for f in (root / "refs.bib", other / "own.bib", root / "strings.bib"):
            f.unlink()
        said = [p["msg"] for p in run("check")[1]["problems"] if "\\cite" in p["msg"]]
        expect("planted: a .tex glob with no .bib → every cited key fails, the missing files named",
               said and all("is not found" in m and "refs.bib" in m for m in said))
        (papers / "main.tex").write_text("\\cite{jen1990}\n")
        (other / "o.tex").write_text("")
        (papers / "chapter" / "one.tex").write_text("")
        said = [p["msg"] for p in run("check")[1]["problems"] if "\\cite" in p["msg"]]
        expect("a document that names no .bib says so", len(said) == 1 and "the documents name no .bib file" in said[0])
        code, out = run("citecheck")
        expect("citecheck reads no LaTeX document and does not crash on one", code == 0 and not out["problems"] and out["coverage"]["documents"] == 0)
        expect("claims reads none", run("claims")[1]["claims"] == [])


def quotation_selftest(expect):
    """A quotation against a Markdown copy and against a PDF's text: every stretch of it must stand, the words of a copy
    made once a card."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "library.toml").write_text(SELFTEST_TOML)
        cfg, today = Config(root), "2026-10-13"

        def run(*argv):
            return dispatch(cfg, list(argv), today=today, as_json=True, quiet=True)[0]

        def failing():
            problems = validate(cfg, *load_all(cfg), today)[0]
            return {pr["msg"].split()[1].rstrip(":"): pr["msg"] for pr in problems if pr["code"] == "L15"}

        md = root / "page.md"
        md.write_text("The plan costs **$20** a month and then $0.90 per 1,000 emails sent.\n\n"
                      "The default of `max_tokens` is `4096` for every model.\n\n"
                      "See the [pricing page](https://example.org/p) for the limits of each plan.\n\n"
                      "| Pro | $20/mo | 50,000 | $0.90 |\n")
        run("register", "Limits", "--kind", "web", "--key", "lim", "--read", "full")
        run("keep", "lim", str(md))
        wrong = {"bad-pair": "The plan costs $99 a month and then $0.90 per 1,000 emails sent",
                 "bad-bold": "The plan costs **$99** a month and then $0.90 per 1,000 emails sent",
                 "bad-code": "The default of `max_tokens` is `9999` for every model",
                 "bad-short": "The plan costs … 99 … a month and then",
                 "bad-link": "See the [free plan](https://example.org/p) for the limits of each plan",
                 "bad-address": "See the [pricing page](https://example.org/q) for the limits of each plan",
                 "bad-joined": "The default of **$20** a month",  # bold cuts nothing: each half stands, the whole does not
                 "bad-mixed": "See the pricing page for the limits … https://example.org/p) for"}  # no one reading holds both
        true = {"ok-pair": "The plan costs **$20** a month and then $0.90 per 1,000 emails sent",
                "ok-row": "| Pro | $20/mo | 50,000 | $0.90 |",
                "ok-link": "See the pricing page for the limits of each plan",
                "ok-address": "See the [pricing page](https://example.org/p) for the limits",
                "ok-bracket": "The plan costs [now] $20 a month … $0.90 per 1,000 emails"}
        written = [run("extract", "lim", i, "--at", "the page", "--quote", q) for i, q in {**wrong, **true}.items()]
        got = failing()
        for i in wrong:
            expect(f"planted: a wrong quotation from a Markdown copy, {i} → L15", i in got)
        expect("the true quotations from a Markdown copy stand: a sentence, a table row, a link with and without its address, a bracket and an ellipsis",
               not any(written) and set(got) == set(wrong))

        pdf = root / "scan.pdf"
        pdf.write_bytes(b"%PDF\nthe bound x2 \xe2\x89\xa4 4 holds for every column\f")
        run("register", "A scan", "--kind", "article", "--key", "scan", "--read", "full")
        run("keep", "scan", str(pdf))
        run("extract", "scan", "typed", "--at", "page 1", "--quote", "the bound $x^2 \\le 4$ holds for every column")
        run("extract", "scan", "bracketed", "--at", "page 1", "--quote", "the bound [$x^2 \\le 4$] holds for every column")
        got = failing()
        expect("planted: a formula a PDF's text prints otherwise, written between dollar signs → L15, the failure saying what to do",
               "put in brackets in the quotation" in got.get("typed", ""))
        expect("the formula in brackets stands", "bracketed" not in got)
        for i, f in (("nested", "[$f([0,1]) \\le 4$]"), ("half-open", "[$x \\in [0,1)$]"), ("bare-nested", "[f([0,1]) ≤ 4]")):
            run("extract", "scan", i, "--at", "page 1", "--quote", f"the bound {f} holds for every column")
        expect("a bracketed formula that holds a bracket itself stands, between dollar signs or not",
               not {"nested", "half-open", "bare-nested"} & set(failing()))
        run("extract", "lim", "link-bracket", "--at", "the page", "--quote",
            "See the [free [sic] page](https://example.org/p) for the limits of each plan")
        run("extract", "lim", "open-bracket", "--at", "the page", "--quote", "[0,1) is nowhere in the plan [sic]")
        got = failing()
        expect("planted: a link's text that holds a bracket is still compared, and a bracket left open leaves nothing out → L15",
               {"link-bracket", "open-bracket"} <= set(got))

        tex = root / "paper.tex"
        tex.write_text("\\documentclass{article}\n\\begin{document}\n\n"
                       "The bound $f([0,1]) \\le 4$ holds for every column of the table and for each row in turn.\n\n\\end{document}\n")
        run("register", "A source", "--kind", "article", "--key", "src", "--read", "full")
        run("keep", "src", str(tex))
        for i, q in (("dollars", "The bound [$f([0,1]) \\le 4$] holds for every column"), ("bare", "The bound [f([0,1]) ≤ 4] holds for every column"),
                     ("interval", "The bound [$x \\in (0,1] \\cup A$] holds for every column"), ("open", "The bound [x in [0,1)] holds for every column"),
                     ("after", "The bound [$f([0,1]) \\le 4$] holds for no column"), ("formula", "$f([0,1]) \\le 4$")):
            run("extract", "src", i, "--at", "page 1", "--quote", q)
        run("extract", "lim", "left-out", "--at", "the page", "--quote", "[the whole of it] … [and more]")
        got = failing()
        expect("a bracketed formula that holds a bracket itself stands in a TeX source, between dollar signs or not, and one closing a half-open interval",
               not {"dollars", "bare", "interval", "open"} & set(got))
        expect("planted: a wrong word after such a bracket in a TeX source → L15, the failure naming the words after it",
               "“holds for no column”" in got.get("after", ""))
        expect("planted: a quotation all in brackets and ellipses holds no word to compare → L15",
               "no word to compare, all of it being in brackets or left out" in got.get("left-out", ""))
        expect("planted: a quotation all mathematics in a TeX source holds no word to compare → L15",
               "all of it being in brackets, in mathematics or left out" in got.get("formula", ""))

        tex.write_text("\\documentclass{article}\n\\begin{document}\n\nIt is $$E = m c^2$$ in each case, at \\$20 a month and \\$30 a year.\n\n\\end{document}\n")
        run("register", "Prices", "--kind", "article", "--key", "sums", "--read", "full")
        run("keep", "sums", str(tex))
        for i, q in (("display", "It is $$E = m c^2$$ in each case"), ("display-alone", "$$case$$"), ("unit", "at [US$] 20 a month and $30 a year"),
                     ("unit-wrong", "at [US$] 99 a month and $30 a year"), ("signs", "at [$]20 a month and [$]30 a year"), ("signs-wrong", "at [$]99 a month and [$]30 a year"),
                     ("units-wrong", "at [US$] 99 a month and [US$] 30 a year")):
            run("extract", "sums", i, "--at", "page 1", "--quote", q)
        run("extract", "lim", "symbols", "--at", "the page", "--quote", "§ → ±")
        got = failing()
        expect("display mathematics in a quotation from a TeX source is left out whole, one of it alone holding no word to compare",
               "display" not in got and "no word to compare" in got.get("display-alone", ""))
        expect("planted: a dollar sign in brackets pairs with none outside them, so a wrong figure after it in a TeX source → L15",
               not {"unit", "signs"} & set(got) and all("99 a month" in got.get(i, "") for i in ("unit-wrong", "signs-wrong", "units-wrong")))
        expect("planted: a quotation of signs alone → L15, the failure not saying it is bracketed or left out",
               "no word to compare: quote words" in got.get("symbols", ""))

        tex.write_text("\\documentclass{article}\n\\begin{document}\n\n"
                       "We solve $292$ of them with the \\texttt{prover\\_only} set, $1{,}000$ samples in $-3.5\\%$ less time.\n"
                       "Each of $n$ steps takes $292$ms between $a$ 7 $b$ of them, the loss grows as $10^3$ and costs \\(\\$20\\) a run.\n"
                       "A round of $\\approx 5$ moves and $\\alpha$ then $\\beta$ ends it.\n"
                       "\n\\end{document}\n")
        run("register", "Figures", "--kind", "article", "--key", "figs", "--read", "full")
        run("keep", "figs", str(tex))
        right = {"underscore": "We solve 292 of them with the prover_only set", "escaped": "with the prover\\_only set",
                 "no-figure": "We solve of them with the", "thousand": "1,000 samples in -3.5% less time",
                 "unit": "steps takes 292 ms", "between": "between 7 of them", "price": "and costs $20 a run",
                 "two-readings": "We solve 292 of them … Each of steps takes", "dollars": "We solve $292$ of them with the",
                 "dollars-both": "$1{,}000$ samples in $-3.5\\%$ less time", "bracketed": "We solve [$929$] of them with the",
                 "command": "A round of $\\approx 5$ moves"}
        wrong = {"figure": "We solve 929 of them with the prover only set", "other-thousand": "2,000 samples in -3.5% less time",
                 "percent": "samples in -5.3% less time", "one-word": "We solve 292 of them with the proveronly set",
                 "power": "the loss grows as 103 and costs", "piece": "We solve … 929 ms between",
                 "dollar-figure": "We solve $929$ of them with the", "between-formulas": "moves and $\\alpha$ now $\\beta$ ends it"}
        for i, q in {**right, **wrong}.items():
            run("extract", "figs", i, "--at", "page 1", "--quote", q)
        cards, broken = load_all(cfg)
        got = {pr["msg"].split()[1].rstrip(":") for pr in validate(cfg, {"figs": cards["figs"]}, broken, today)[0] if pr["code"] == "L15"}
        expect("in a TeX source an escaped underscore parts two words and a number alone between dollar signs is a figure, "
               "given with or without its dollar signs or left out, each stretch of a quotation by itself, a formula that holds a "
               "command being no figure", not set(right) & got)
        expect("planted: a wrong figure where the work has one between dollar signs, a formula given as a figure and "
               "two words joined that the source parts, and in the quotation a wrong figure between dollar signs or a wrong word "
               "between two formulas → L15", set(wrong) <= got)

        hidden = {"cite": r"~\cite{key}", "citet": r"~\citet{jen1990}", "citep": r"~\citep*[see][p.~3]{ab,cd}",
                  "autocite": r"~\autocite[5]{k}", "parencite": r"~\parencite{k}", "textcite": r"~\textcite{k}",
                  "footcite": r"~\footcite{k}", "nocite": r" \nocite{k}", "cites": r"~\autocites[1]{ab}[2]{cd}",
                  "ref": r"~\ref{thm:main}", "eqref": r"~\eqref{eq:one}", "cref": r"~\cref{sec:a,sec:b}",
                  "cap-cref": r"~\Cref{lem:x}", "crefrange": r"~\crefrange{eq:a}{eq:b}", "autoref": r"~\autoref{fig:y}",
                  "pageref": r" \pageref{p:z}", "label": r"\label{lab:q}", "hyperref": r" \hyperref[sec:q]", "input": r" \input{chap/two}",
                  "include": r" \include{chap}", "graphics": r" \includegraphics[width=2cm]{pics/a}", "begin": r" \begin{itemize}",
                  "end": r" \end{itemize}", "href": r" \href{http://a.org/b}", "bibliography": r" \bibliography{refs}",
                  "addbib": r" \addbibresource{refs.bib}", "uses": r" \uses{lem:q}", "lean": r" \lean{Nat.add}"}
        refs = root / "refs.tex"
        refs.write_text("\\documentclass{article}\n\\begin{document}\n\n"
                        + "".join(f"The {name} bound{cmd} holds for $3$ rows.\n" for name, cmd in hidden.items())
                        + "The mixed bound\\label{lab:m}~\\cite{key} holds.\n"
                        + "\\begin{corollary}[No forgetting]\nIt stays.\n\\end{corollary}\n"
                        + "Every map is onto.\n\\begin{proof}\nWe count the fibres at \\url{http://c.org}.\n\\end{proof}\n\n\\end{document}\n")
        run("register", "Referred", "--kind", "article", "--key", "refd", "--read", "full")
        run("keep", "refd", str(refs))
        right = {n: f"The {n} bound holds for 3 rows" for n in hidden}
        right |= {f"copied-{n}": f"The {n} bound{cmd} holds for $3$ rows" for n, cmd in hidden.items()}
        right |= {"env-name": "onto. Proof. We count the fibres", "address": "the fibres at http://c.org",
                  "printed": "The cite bound [12] holds for 3 rows",
                  "one-of-two": "The mixed bound~\\cite{key} holds",
                  "title-alone": "\\begin{corollary}[No forgetting]"}
        wrong = {"author-year": "The cite bound (Jen, 1990) holds for 3 rows"}
        for i, q in {**right, **wrong}.items():
            run("extract", "refd", i, "--at", "page 1", "--quote", q)
        cards, broken = load_all(cfg)
        got = {pr["msg"].split()[1].rstrip(":") for pr in validate(cfg, {"refd": cards["refd"]}, broken, today)[0] if pr["code"] == "L15"}
        expect("in a TeX source a citation's keys, a reference's and a label's name and the like are no words of the text, left "
               "out or copied with their commands; an environment's name and an address may still be quoted", not set(right) & got)
        expect("planted: a printed author and year, which the source does not hold → L15", set(wrong) <= got)

        filler = lambda n: " ".join(["foot"] * n)
        page = root / "broken.txt"
        page.write_text(f"The bound of the first kind {filler(60)} is sharp for every column.\n"
                        f"A limit of the second kind {filler(61)} is reached by every row.\n"
                        "We show that the map of the disc is onto 12 is onto the disc.\n"
                        "The method does not scale to large graphs.\n"
                        "A third kind of bound holds 1 2 3 4 5 6 7 8 for every tree of the class.\n"
                        "A third kind of bound holds 9 for every tree of the class.\n"
                        "The sharpest esti-\nmate of its sort 31 holds on all planar maps.\n")
        run("register", "Broken", "--kind", "web", "--key", "brk", "--read", "full")
        run("keep", "brk", str(page))
        for i, q in (("sixty", "The bound of the first kind is sharp for every column"),
                     ("longer", "A limit of the second kind is reached by every row"),
                     ("holds-next", "We show that the map of the disc is onto the disc"),
                     ("short-end", "The method not scale to large graphs"),
                     ("hyphened", "The sharpest estimate of its sort holds on all planar maps"),
                     ("nearest", "A third kind of bound holds for every tree of the class"),
                     ("ellipsis", "The bound of the first kind … is sharp for every column")):
            run("extract", "brk", i, "--at", "the page", "--quote", q)
        got = failing()
        said = "its words stand there but for a break after “"
        expect("planted: a quotation broken by at most 60 words of the text → L15, the failure saying where it breaks and what "
               "the text runs on with, though the break holds words the quotation goes on with",
               f"{said}of the first kind”, where the text runs on with “{filler(6)}”: quote those words, or put an ellipsis there where they "
               "are the page's own" in got.get("sixty", "")
               and f"{said}of the disc is”, where the text runs on with “onto 12 is”" in got.get("holds-next", ""))
        expect("planted: a break past a word the text hyphens at a line's end is told too → L15",
               "after “estimate of its sort”, where the text runs on with “31”:" in got.get("hyphened", ""))
        expect("planted: of two places the quotation stands broken at, the shorter interruption is named → L15",
               "where the text runs on with “9”:" in got.get("nearest", ""))
        expect("planted: a break of 61 words, and one within three words of the quotation's end or start, are no break → L15",
               said not in got.get("longer", "x " + said) and said not in got.get("short-end", "x " + said))
        expect("the ellipsis put where the failure says makes the quotation stand", "ellipsis" not in got)

        run("register", "Restated", "--kind", "article", "--key", "said", "--read", "full")
        pdf.write_bytes(b"%PDF\nTheorem 4 bounds every column\f")
        run("keep", "said", str(pdf))
        run("extract", "said", "numbered", "--at", "Theorem 4", "--says", "Columns are bounded.")
        run("extract", "said", "paged", "--at", "page 1", "--says", "Columns are bounded.")
        cards, broken = load_all(cfg)
        problems, cov = validate(cfg, {"said": cards["said"]}, broken, today)
        expect("a restatement with no number the copy can show is counted unanchored and fails nothing, one at a numbered place of a PDF borne out by its locator",
               not any(pr["code"] == "L15" for pr in problems) and cov["extracts_anchored"] == 1
               and cov["extracts_unanchored"] == {"nothing in it to compare": 1})

        run("register", "Three quotations", "--kind", "web", "--key", "three", "--read", "full")
        run("keep", "three", str(md))
        for n, q in enumerate(("The plan costs $20 a month", "for every model", "for the limits of each plan")):
            run("extract", "three", f"q{n}", "--at", "the page", "--quote", q)
        cards, broken = load_all(cfg)
        real, made = text_words, []
        globals()["text_words"] = lambda t, tex: (made.append(t), real(t, tex))[1]
        try:
            problems = validate(cfg, {"three": cards["three"]}, broken, today)[0]
        finally:
            globals()["text_words"] = real
        expect("a card with three quoted extracts has the words of its copy made once in a check",
               not any(pr["code"] == "L15" for pr in problems) and len(made) == 1)


def batch_selftest(expect):
    """`library batch`: many writes in one run, all or none, copies included; several units and several cards in one view."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "lib"
        root.mkdir()
        (root / "library.toml").write_text(SELFTEST_TOML.replace('store = "library/.store"', 'store = "library/.store"\nkept = "library/kept"'))
        cfg, today = Config(root), "2026-10-13"
        cfg.cards.mkdir(parents=True)
        rows = Path(tmp) / "rows.jsonl"
        tree = lambda: {x.relative_to(root).as_posix(): x.read_bytes() for x in sorted(root.rglob("*")) if x.is_file()}

        def batch(lines, as_json=False):
            rows.write_text("".join(x + "\n" if isinstance(x, str) else json.dumps(x) + "\n" for x in lines), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc, p = dispatch(cfg, ["batch", str(rows)], today=today, as_json=as_json, quiet=False)
            return rc, p, out.getvalue() + err.getvalue()

        def said(*argv, as_json=False):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                rc, p = dispatch(cfg, list(argv), today=today, as_json=as_json, quiet=False)
            return rc, p, out.getvalue()

        src = lambda name, text: (root / name).write_text(text, encoding="utf-8") and str(root / name)
        a = src("a.txt", "The value is 42 units.\n\fSecond page: the bound is sharp.\n\fThird page.\n")
        counts, real_index = [], render_index
        globals()["render_index"] = lambda *x: (counts.append(1), real_index(*x))[1]
        try:
            rc, p, out = batch([{"do": "register", "as": "w", "title": "A work", "kind": "article", "author": ["Jen, E."], "year": 1990, "read": "full", "notes": "@first"},
                                {"do": "keep", "ref": "@w", "file": a, "from": "https://example.org/a.txt"},
                                {"do": "extract", "ref": "@w", "id": "value", "at": "p. 1", "quote": "The value is 42 units."},
                                {"do": "extract", "ref": "@w", "id": "bound", "at": "p. 2", "quote": ["the bound is sharp"], "caveat": "@one case"},
                                {"do": "register", "as": "v", "title": "Another", "kind": "article", "author": ["Ng, B."], "year": 1992, "read": "full", "via": "@w"},
                                {"do": "relate", "a": "@w", "b": "@v"},
                                {"do": "note", "ref": "@w", "note": "Read whole.", "tag": "batch"}])
        finally:
            globals()["render_index"] = real_index
        cards = load_all(cfg)[0]
        expect("library batch: a source registered, copied, extracted from and noted, `@NAME` naming the card a row made, is written, the index rendered once",
               rc == 0 and len(counts) == 1 and p["created"] == ["jen1990", "ng1992"] and p["changed"] == [] and "7 row(s) written; 2 card(s) created" in out
               and cards["jen1990"]["copy"]["pages"] == 3 and cards["ng1992"]["via"] == "jen1990" and cards["jen1990"]["related"] == ["ng1992"]
               and "@first" in cards["jen1990"].body and "@one case" in cards["jen1990"].body
               and not any(pr["code"] == "L15" for pr in validate(cfg, cards, [], today)[0]))

        b, b2 = src("b.txt", "Another text.\n"), src("b2.txt", "Another text.\n")
        before = tree()
        rc, p, out = batch([{"do": "register", "as": "n", "title": "New", "kind": "article", "author": ["New, B."], "year": 2002, "read": "full"},
                            {"do": "keep", "ref": "@n", "file": b, "from": "https://example.org/b.txt", "move": True},
                            {"do": "keep", "ref": "jen1990", "file": b2, "replace": True, "redistributable": True},
                            {"do": "keep", "ref": "ng1992", "file": b2, "from": "https://example.org/b.txt"},
                            {"do": "extract", "ref": "@n", "id": "Bad Id", "at": "p. 1", "quote": "Another"}], as_json=True)
        expect("planted: one refused row leaves cards, index and copies as they were: a new copy's directory removed, a replaced copy put back, a file `move` names still there, no copy set aside left",
               rc == 1 and [r["row"] for r in p["refused"]] == [5] and p["created"] == [] and tree() == before and not list(root.rglob(".batch-*"))
               and not (cfg.store / "new2002").exists() and json.loads(out)["refused"] == p["refused"])
        rc, p, out = batch([{"do": "register", "as": "x", "title": "No kind", "kind": "nothing"},
                            {"do": "note", "ref": "@x", "note": "n"},
                            {"do": "resolve", "entry": "x"},
                            {"do": "note", "ref": "jen1990", "note": ["one"], "notes": ["a", "b"]},
                            {"do": "note", "ref": "@nobody", "note": "n"},
                            {"do": "note", "ref": "jen1990", "note": "n", "as": "m"},
                            '{"do": "note", "ref": "jen1990", "note": "a", "note": "b"}'], as_json=True)
        why = {r["row"]: r["msg"] for r in p["refused"]}
        expect("planted: a row of a refused row's card is said as not tried, an online command, a list for one value, a name nobody gave, a name on a row that makes nothing and a key given twice each refused",
               rc == 1 and sorted(why) == [1, 2, 3, 4, 5, 6, 7] and why[2].startswith("not tried: @x") and "no command a batch runs" in why[3]
               and "takes one value" in why[4] and "no row above made" in why[5] and "makes nothing" in why[6] and "twice" in why[7] and tree() == before)
        nothing = [batch(x)[0] for x in ([], ["", "  "])]
        rows.unlink()
        rc, p, out = said("batch", str(rows))
        expect("planted: a batch whose file is empty, holds blank lines alone or does not exist is refused",
               nothing == [1, 1] and rc == 1 and "rows file not found" in out and tree() == before)

        real = WRITERS["note"]

        def broken(*x):
            raise OSError("no space left")
        WRITERS["note"] = broken
        try:
            batch([{"do": "keep", "ref": "jen1990", "file": b, "replace": True, "from": "https://example.org/b.txt", "move": True},
                   {"do": "note", "ref": "jen1990", "note": "n"}])
            raised = False
        except OSError:
            raised = True
        finally:
            WRITERS["note"] = real
        expect("planted: an error that is no refusal inside a row leaves cards and copies as they were", raised and tree() == before and _BATCH[0] is None)

        # a fresh clone: the tracked copy is there and the store is not
        rc, p, out = batch([{"do": "keep", "ref": "ng1992", "file": a, "redistributable": True}])
        shutil.rmtree(cfg.store)
        before = tree()
        rc2, p2, out2 = batch([{"do": "keep", "ref": "ng1992", "file": b, "replace": True, "redistributable": True}, {"do": "note", "ref": "nobody", "note": "n"}])
        expect("planted: a refused run over a kept copy with no store yet puts the copy back", rc == 0 and rc2 == 1 and tree() == before)

        rc, p, out = batch([{"do": "keep", "ref": "jen1990", "file": b, "replace": True, "from": "https://example.org/b.txt", "move": True}])
        expect("a written run deletes the file `move` names", rc == 0 and not Path(b).exists())
        batch([{"do": "keep", "ref": "jen1990", "file": a, "replace": True, "from": "https://example.org/a.txt"}])

        rc, p, out = said("page", "jen1990", "3", "1-2", "3")
        rc1, p1, _ = said("page", "jen1990", "2", as_json=True)
        rc2, p2, _ = said("page", "jen1990", "1-2", as_json=True)
        expect("`page` prints several units and ranges, each once in the order asked; one unit answers as before",
               rc == 0 and [ln for ln in out.splitlines() if ln.startswith("jen1990 ")] == ["jen1990 3 | p. 3", "jen1990 1 | p. 1", "jen1990 2 | p. 2"]
               and p1["unit"] == 2 and "pages" not in p1 and [x["unit"] for x in p2["pages"]] == [1, 2])
        bad = [said("page", "jen1990", x) for x in ("4", "2-1", "1-99999999999", "one")]
        expect("planted: a unit that is not there, a range backwards and a word that is no number are refused", all(r[0] == 1 for r in bad))
        rc, p, out = said("show", "ng1992", "jen1990")
        rc1, p1, _ = said("show", "jen1990", as_json=True)
        rc2, p2, _ = said("show", "jen1990", "ng1992", as_json=True)
        rc3, p3, out3 = said("show", "jen1990", "nobody")
        expect("`show` prints several cards whole, each with its own body and sites under --json, one card as before, none where one is unknown",
               rc == 0 and out.index("key: ng1992") < out.index("key: jen1990") and p1["body"] and "sites" in p1 and len(p1["records"]) == 1
               and [bool(r["body"]) for r in p2["records"]] == [True, True] and "body" not in p2 and rc3 == 1 and "key: jen1990" not in out3)

        # a file a row moved is gone for the rows after it, as after the command alone
        c = src("c.txt", "A third text.\n")
        before = tree()
        rc, p, out = batch([{"do": "keep", "ref": "jen1990", "file": c, "replace": True, "from": "https://example.org/c.txt", "move": True},
                            {"do": "keep", "ref": "ng1992", "file": c, "replace": True, "redistributable": True}])
        expect("planted: a row that names a file an earlier row moves is refused", rc == 1 and [r["row"] for r in p["refused"]] == [2]
               and "file not found" in p["refused"][0]["msg"] and tree() == before)

        # a refused run leaves a card's mode and no directory it made
        card = cfg.cards / "jen1990.md"
        card.chmod(0o600)
        shutil.rmtree(cfg.store)
        mode = card.stat().st_mode
        rc, p, out = batch([{"do": "keep", "ref": "jen1990", "file": c, "replace": True, "from": "https://example.org/c.txt"}, {"do": "note", "ref": "nobody", "note": "n"}])
        expect("planted: a refused run leaves a card's mode as it was, and no store it made", rc == 1 and card.stat().st_mode == mode and not cfg.store.exists())
        card.chmod(0o644)

        # SIGTERM inside a row, a copy already replaced
        real, before = WRITERS["note"], tree()

        def killed(*x):
            signal.raise_signal(signal.SIGTERM)
            return real(*x)
        WRITERS["note"] = killed
        try:
            batch([{"do": "keep", "ref": "jen1990", "file": c, "replace": True, "from": "https://example.org/c.txt"}, {"do": "note", "ref": "jen1990", "note": "n"}])
            raised = False
        except KeyboardInterrupt:
            raised = True
        finally:
            WRITERS["note"] = real
        expect("planted: SIGTERM inside a row leaves cards and copies as they were", raised and tree() == before and not list(root.rglob(".batch-*")))

        # a candidate leaves the list at the row that makes it a card, whatever a later row types
        cfg.cand_file.parent.mkdir(parents=True, exist_ok=True)
        cfg.cand_file.write_text('[[candidate]]\nids = ["doi:10.1/c"]\ntitle = "C"\nstate = "proposed"\n', encoding="utf-8")
        rc, p, out = batch([{"do": "register", "as": "c", "title": "Cand", "kind": "article", "author": ["Ca, C."], "year": 2003, "read": "full", "doi": "10.1/c"},
                            {"do": "type", "ref": "@c", "doi": "10.1/d"}])
        expect("a candidate a row registers leaves the list, as after the command alone", rc == 0 and "10.1/c" not in cfg.cand_file.read_text(encoding="utf-8"))

        rc, p, out = batch([{"do": "note", "ref": "jen1990", "note": "a\ud800"}])
        expect("planted: half a surrogate pair refuses its row", rc == 1 and "surrogate" in p["refused"][0]["msg"])

        # the lock: held over every row
        if os.name != "nt":
            import fcntl
            held, real = [], WRITERS["note"]

            def watching(*x):
                fd = os.open(cfg.dir, os.O_RDONLY)
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    held.append(False)
                except BlockingIOError:
                    held.append(True)
                finally:
                    os.close(fd)
                return real(*x)
            WRITERS["note"] = watching
            try:
                batch([{"do": "note", "ref": "jen1990", "note": "a"}, {"do": "note", "ref": "ng1992", "note": "b"}])
            finally:
                WRITERS["note"] = real
            expect("a batch holds the writers' lock over every row", held == [True, True])


def interrupted_selftest(expect):
    """A writing command stopped by SIGTERM at each of its writes leaves the tree as it was, or as the finished command leaves it,
    byte for byte and mode for mode; then the line and the exit code of a stopped process."""
    snapshot = lambda root: {p.relative_to(root).as_posix(): (p.read_bytes() if p.is_file() else None, p.stat().st_mode) for p in root.rglob("*")}

    def restore(root, pristine):
        shutil.rmtree(root)
        shutil.copytree(pristine, root, symlinks=True)

    def stopped_at(root, pristine, run):
        """(the number of points at which the run was stopped, the points that left some third tree)"""
        before = snapshot(root)
        run()
        finished, stopped, bad, n = snapshot(root), 0, [], 0
        real = hold_file, os.replace, shutil.move, os.write
        while True:
            restore(root, pristine)
            n, seen = n + 1, [0]

            def after(f):
                def ticked(*args, **kw):
                    result = f(*args, **kw)
                    seen[0] += 1
                    if seen[0] >= n and _HOLD[0] is not None:  # every later point too, the undo's own among them: a second signal
                        signal.raise_signal(signal.SIGTERM)
                    return result
                return ticked
            globals()["hold_file"], os.replace, shutil.move, os.write = map(after, real)
            try:
                run()
                left = snapshot(root) != finished
            except KeyboardInterrupt:
                stopped += 1
                left = snapshot(root) != before
            finally:
                globals()["hold_file"], os.replace, shutil.move, os.write = real
            bad += [n] if left else []
            if seen[0] < n:
                restore(root, pristine)
                return stopped, bad

    def child(root, patch, *argv):
        """The command in a process of its own with `patch` run in the script's names first: (its exit code, its standard error)."""
        code = ("import importlib.util, signal, sys\n"
                "spec = importlib.util.spec_from_file_location('kit', sys.argv[1])\n"
                "kit = importlib.util.module_from_spec(spec)\n"
                "spec.loader.exec_module(kit)\n" + patch + "\nsys.argv = sys.argv[1:]\nsys.exit(kit.main())\n")
        r = subprocess.run([sys.executable, "-c", code, str(Path(__file__).resolve()), "--root", str(root), *argv], capture_output=True, text=True)
        return r.returncode, r.stderr

    def after_write(name):
        return (f"real = kit.{name}\ndef stop(*a, **k):\n    real(*a, **k)\n    signal.raise_signal(signal.SIGTERM)\nkit.{name} = stop")

    def blocked(root, *argv):
        """The command printing into a pipe that is full and that nobody reads, sent SIGTERM once it prints: its exit code and
        its standard error, or None where it did not end."""
        r, w = os.pipe()
        os.set_blocking(w, False)
        for chunk in (b"x" * 4096, b"x"):
            with contextlib.suppress(BlockingIOError):
                while True:
                    os.write(w, chunk)
        os.set_blocking(w, True)
        told, tell = os.pipe()  # the child writes a byte there at its first write to the standard output: its handlers stand by then
        code = ("import os, runpy, sys\n"
                "tell = int(sys.argv[1])\n"
                "class Out:\n"
                "    def __init__(self, f): self.f = f\n"
                "    def __getattr__(self, k): return getattr(self.f, k)\n"
                "    def write(self, s): os.write(tell, b'.'); return self.f.write(s)\n"
                "sys.stdout = Out(sys.stdout)\n"
                "sys.argv = sys.argv[2:]\n"
                "runpy.run_path(sys.argv[0], run_name='__main__')\n")
        p = subprocess.Popen([sys.executable, "-c", code, str(tell), str(Path(__file__).resolve()), "--root", str(root), *argv], stdout=w, stderr=subprocess.PIPE, text=True,
                             pass_fds=(tell,))
        os.close(w)
        os.close(tell)
        try:
            os.read(told, 1)  # empty where the child ended with nothing printed
            time.sleep(0.2)  # on to the write that blocks; the outcome is the same before it
            p.send_signal(signal.SIGTERM)
            return p.wait(timeout=20), p.stderr.read()
        except subprocess.TimeoutExpired:
            return None
        finally:
            p.kill()
            p.wait()
            p.stderr.close()
            os.close(r)
            os.close(told)

    today = "2026-10-13"
    with tempfile.TemporaryDirectory() as tmp:
        root, pristine, outside = Path(tmp) / "tree", Path(tmp) / "pristine", Path(tmp)
        root.mkdir()
        (root / "library.toml").write_text(SELFTEST_TOML)
        run = lambda *argv: dispatch(Config(root), list(argv), today=today, as_json=True, quiet=True)

        def file(name, text):
            (outside / name).write_text(text, encoding="utf-8")
            return str(outside / name)
        register = ("--kind", "article", "--year", "2001", "--read", "full", "--author", "A, B.")
        assert run("register", "One", "--key", "one", *register)[0] == 0
        assert run("register", "Two", "--key", "two", *register)[0] == 0
        old, new = file("old.txt", "An old text.\n"), file("new.txt", "A new text.\n")
        assert run("keep", "one", old, "--from", "https://example.org/old.txt")[0] == 0
        (root / "library" / "cards" / "one.md").chmod(0o600)
        rows = file("rows.jsonl", json.dumps({"do": "keep", "ref": "two", "file": new, "from": "https://example.org/new.txt"}) + "\n"
                    + json.dumps({"do": "note", "ref": "one", "note": "n"}) + "\n")
        shutil.copytree(root, pristine, symlinks=True)
        real_download = download
        globals()["download"] = lambda url, *a: (200, b"A fetched text.\n" if "new" in url else b"An old text.\n")
        try:
            for name, argv in (("`register`", ("register", "Three", "--key", "three", *register)),
                               ("`keep` over a copy", ("keep", "one", new, "--replace", "--from", "https://example.org/new.txt")),
                               ("`fetch`", ("fetch", "two", "--url", "https://example.org/new.txt")), ("`library batch`", ("batch", rows))):
                assert run(*argv)[0] == 0, (argv, run(*argv)[1]["problems"])
                restore(root, pristine)
                stopped, bad = stopped_at(root, pristine, lambda: run(*argv))
                expect(f"planted: {name} stopped at any of its writes is undone whole, the store included, or done with its index{f', not at {bad}' if bad else ''}",
                       stopped > 1 and not bad)

            # `restore` keeps each copy it has restored, and undoes the one it is at
            assert run("keep", "two", new, "--from", "https://example.org/new.txt")[0] == 0
            shutil.rmtree(root / "library" / ".store")
            lost = snapshot(root)
            globals()["download"] = lambda url, *a: (200, b"A new text.\n" if "new" in url else b"An old text.\n")
            real_write = write_text

            def stop_at_two(cfg, key, units, form):
                real_write(cfg, key, units, form)
                if key == "two":
                    signal.raise_signal(signal.SIGTERM)
            globals()["write_text"] = stop_at_two
            try:
                run("restore")
                raised = False
            except KeyboardInterrupt:
                raised = True
            finally:
                globals()["write_text"] = real_write
            expect("planted: a stopped `restore` keeps the copy it had restored and leaves nothing of the one it was at",
                   raised and (root / "library" / ".store" / "one" / "copy.txt").is_file() and not (root / "library" / ".store" / "two").exists()
                   and all(snapshot(root)[k] == v for k, v in lost.items()) and not list(root.rglob(".batch-*"))
                   and _SAID[0] == ", nothing was written past the 1 copy already restored")
        finally:
            globals()["download"] = real_download

        card = root / "library" / "cards" / "one.md"
        mode = card.stat().st_mode
        assert run("note", "one", "--note", "kept")[0] == 0
        expect("a card written over keeps its mode", card.stat().st_mode == mode)
        before = snapshot(root)
        single = child(root, after_write("write_whole"), "note", "one", "--note", "n")
        many = child(root, after_write("write_whole"), "batch", rows)
        read = child(root, "def stop(*a, **k):\n    signal.raise_signal(signal.SIGINT)\nkit.load_all = stop", "show", "one")
        expect("a stopped command exits 130 with one line, a batch the same, a read with `interrupted` alone",
               single == many == (130, "library: interrupted, nothing was written\n") and read == (130, "library: interrupted\n")
               and snapshot(root) == before)

        # a command refused or failed past a copy's directory leaves it as it was, and nothing set aside
        assert run("keep", "one", old, "--replace", "--from", "https://example.org/old.txt")[0] == 0
        before = snapshot(root)
        keep = ("keep", "one", new, "--replace", "--from", "https://example.org/new.txt")
        real_extract, real_card = extract_units, write_card

        def refuse(*x):
            raise Refused("planted")

        def full(*x):
            raise OSError("planted")
        left = []
        for name, planted in (("extract_units", refuse), ("write_card", full)):
            globals()[name] = planted
            try:
                left.append(run(*keep)[0])
            except OSError as e:
                left.append(str(e))
            finally:
                globals()["extract_units"], globals()["write_card"] = real_extract, real_card
            left.append(snapshot(root) == before)
        expect("planted: a `keep` refused, and one that fails after the copy is replaced, leave the store as it was and nothing set aside, "
               "the error said being its own", left == [1, True, "planted", True])
        copy = root / "library" / ".store" / "one"
        try:
            with writing():
                for d in (copy / "text", copy):  # the one inside first, then the one over it
                    batch_hold(Config(root), d)
                    (copy / "text" / "0001.txt").write_text(f"changed at {d.name}\n", encoding="utf-8")
                signal.raise_signal(signal.SIGTERM)
        except KeyboardInterrupt:
            pass
        expect("a directory held after one inside it is put back first, so both end as they stood", snapshot(root) == before)
        if os.name != "nt":
            card = root / "library" / "cards" / "one.md"
            assert run("register", "Long " * 600, "--key", "long", *register)[0] == 0  # its line, 150 times, is more than any buffer holds
            card = root / "library" / "cards" / "long.md"
            many_rows = "".join(json.dumps({"do": "note", "ref": "long", "note": f"stalled {n}"}) + "\n" for n in range(150))
            held = blocked(root, "batch", file("many.jsonl", many_rows))
            expect("a command blocked on a pipe nobody reads still ends at SIGTERM, its write and its index standing",
                   held == (130, "library: interrupted\n") and "stalled" in card.read_text(encoding="utf-8")
                   and run("index", "--check")[0] == 0)


def citing_forms_selftest(expect):
    """citecheck: a possessive surname, an en dash between surnames, a particle written with a capital, an entry's numeral, `and others`
    and a possessive with words before the year."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "library.toml").write_text(SELFTEST_TOML)
        entries = ("Smith, A. (1990). One. *J.* 1.\n\nO'Connor, B. (1991). Two. *J.* 2.\n\nJames, C. (1992). Three. *J.* 3.\n\n"
                   "Jones, D., & Brown, E. (2004). Four. *J.* 4.\n\nKermack, F., Brown, E., & Lee, G. (1927). Five. *J.* 5.\n\n"
                   "Bagnoli, F., El Yacoubi, S., & Rechtman, R. (2016). Six. *J.* 6.\n\nEl Yacoubi, S. (2008). Seven. *J.* 7.\n\n"
                   "Van den Broeck, J. (2010). Eight. *J.* 8.\n\nGarcia-Lopez, H. (2003). Nine. *J.* 9.\n\n"
                   "Vries, I. de (1995). Ten. *J.* 10.\n\nOwen–Park, C. (1990). Eleven. *J.* 11.\n\n"
                   "Culik II, K., & Yu, S. (1988). Twelve. *J.* 12.\n\nReed Jr., A. (1961). Thirteen. *J.* 13.\n\n"
                   "Hale Sr (1962). Fourteen. *J.* 14.\n\nAmes III, B. (1963). Fifteen. *J.* 15.\n\n"
                   "Boyd IV (1964). Sixteen. *J.* 16.\n\nIto, K., & Park II, L. (1970). Seventeen. *J.* 17.\n")

        def checked(body, refs=entries):
            """What citecheck answers for a document of `body` over the references `refs`."""
            doc = root / "doc.md"
            doc.write_text(f"# A\n\n{body}\n\n## References\n\n{refs}", encoding="utf-8")
            return dispatch(Config(root), ["citecheck", str(doc)], today="2026-10-13", as_json=True, quiet=True)[1]

        def unanswered(body):
            """The citations of `body` no entry answers, as (name, year)."""
            return [re.search(r"is by (.*) and dated (.*)$", p["msg"]).groups() for p in checked(body)["problems"]
                    if ": no entry under" in p["msg"]]

        for what, text, name, year in (
                ("a possessive, either apostrophe, leaves the surname", "Smith's (1990) and Smith’s (1990) bound; O'Connor's (1991) and James' (1992).", "Smith", "1990"),
                ("a possessive inside parentheses", "It is known (Smith's 1990 bound; see O’Connor’s, 1991; James's 1992).", "Smith", "1990"),
                ("an apostrophe inside a name, and a possessive after it", "O'Connor's (1991) and O’Connor (1991).", "O'Connor", "1991"),
                ("an en dash joins authors, the first answered by the entry",
                 "Jones–Brown (2004), Jones–Brown's (2004) and Jones–Brown et al. (2004); Kermack–Brown–Lee (1927).", "Jones", "2004"),
                ("an en dash inside parentheses", "Known (Jones–Brown, 2004; Kermack–Brown–Lee 1927; Jones–Brown et al. 2004).", "Jones", "2004"),
                ("en-dash pairs in a list of authors", "Jones–Brown and Smith (2004) and Kermack, Brown–Lee & Smith (1927).", "Jones", "2004"),
                ("a particle with a capital, El among them", "Bagnoli, El Yacoubi & Rechtman (2016), El Yacoubi (2008) and Van den Broeck (2010).",
                 "El Yacoubi", "2008"),
                ("a particle with a capital inside parentheses", "Known (Bagnoli, El Yacoubi & Rechtman 2016; El Yacoubi, 2008; Van den Broeck 2010).",
                 "El Yacoubi", "2008"),
                ("a particle in the other case than the entry's", "See el Yacoubi (2008), van den Broeck (2010) and De Vries (1995).",
                 "el Yacoubi", "2008"),
                ("a hyphen stays inside one name", "Garcia-Lopez's (2003) result (Garcia-Lopez, 2003).", "Garcia-Lopez", "2003"),
                ("an entry's numeral after the surname is left off by the text", "Culik and Yu (1988) proved it.", "Culik", "1988"),
                ("an entry's numeral is left off inside parentheses", "Known (Culik and Yu, 1988).", "Culik", "1988"),
                ("`and others` is read as `et al.`", "Jones and others (2004) and Jones and others' (2004) bound.", "Jones", "2004"),
                ("`and others` inside parentheses", "Known (Jones and others, 2004; see Jones and others 2004).", "Jones", "2004")):
            expect(f"citecheck: {what}", unanswered(text) == [])
            wrong = str(int(year) + 31)
            expect(f"citecheck: {what}; a wrong year still fails", (name, wrong) in unanswered(text.replace(year, wrong)))
        expect("citecheck: one person's name listed with an en dash is answered whole, and a wrong year still fails",
               unanswered("Owen–Park (1990), (Owen–Park, 1990) and Owen–Park's (1990).") == []
               and unanswered("Owen–Park (2021).") == [("Owen", "2021")])
        expect("citecheck: a hyphenated name is not answered by its first part's entry", unanswered("Jones-Brown (2004).") == [("Jones-Brown", "2004")])
        expect("citecheck: a second author of an en-dash pair answers nothing", unanswered("Brown–Jones (2004).") == [("Brown", "2004")])
        expect("citecheck: each numeral an entry may write, Jr., Sr, III and IV, is left off by the text, and one written with no period "
               "is answered as before", unanswered("Reed (1961), Hale (1962), Ames (1963), Boyd (1964) and Reed Jr (1961).") == [])
        expect("citecheck: a second author's numeral answers nothing", unanswered("Park (1970).") == [("Park", "1970")])
        expect("citecheck: a wrong year after an entry's numeral or `and others` fails on its line",
               [p["path"] for p in checked("Fine.\nCulik and Yu (1989).\nJones and others (2005).")["problems"]
                if ": no entry under" in p["msg"]] == ["doc.md:4", "doc.md:5"])
        expect("citecheck: a possessive with words before the year that no entry answers fails nothing, and a word before the names in "
               "one parenthesis is read as the first name",
               unanswered("Nobody's lemma (1999) and (Coq, Nobody & Never 2021).") == [("Coq", "2021")])
        expect("citecheck: a possessive with words before another work's year passes, in the text and inside parentheses",
               unanswered("Smith's lemma (1990) and Turing's death (1954); (after Smith's lemma (1999) and Turing's death (1954)).") == [])

        expect("citecheck: a list of names before `et al.` or `and others` is answered by its first, in the text and inside parentheses",
               unanswered("Kermack, Brown et al. (1927) and Kermack, Brown and others' (1927) bound (Kermack, Brown et al., 1927) and "
                          "Kermack, Brown, Lee et al. (1927).") == [])
        expect("citecheck: an opening word and its comma are no first name of a list, and stay out of the line's message",
               [p["msg"] for p in checked("However, Jones et al. (2005) differ.")["problems"] if ": no entry under" in p["msg"]]
               == ["Jones et al. (2005): no entry under `## References` is by Jones and dated 2005"])
        expect("citecheck: a comma between two names with no `et al.` or `and others` starts no list",
               unanswered("Kermack, Nobody (1927).") == [("Nobody", "1927")])
        expect("citecheck: where the name before `et al.` is answered, the list's first name cites nothing",
               any("Four" in p["msg"] for p in checked("Kermack, Bagnoli et al. (2016).", "Bagnoli, F. (2016). Six. *J.* 6.\n\n"
                                                       "Kermack, F. (2016). Four. *J.* 4.\n")["problems"]))

        body = "Known (OECD, 1999)."
        expect("citecheck: a name in capitals that an entry writes with a numeral is read as a citation",
               checked(body, "OECD II (1999). Five. *J.* 5.\n")["coverage"]["citations"] == 1
               and checked(body, "OECD II (1999). Five. *J.* 5.\n")["problems"] == [])

        one = "Kneser, M. (1953). Abschätzung. *Math. Z.* 58.\n"

        def reads(body):
            """The citations read in `body` over Kneser's one entry, and whether the entry stays uncited; no other problem may show."""
            out = checked(body, one)
            assert all("is cited nowhere" in p["msg"] for p in out["problems"]), out["problems"]
            return out["coverage"]["citations"], bool(out["problems"])

        for what, text in (("in the text", "Kneser's theorem (1953) gives it."),
                           ("inside parentheses", "It follows (by Kneser’s theorem (1953, p. 4))."),
                           ("of three words, one hyphenated", "Kneser's lower-bound sumset theorem (1953)."),
                           ("with a hyphenated word that opens like a preposition", "Kneser's by-product bound (1953)."),
                           ("with an accented letter", "Kneser's théorème (1953)."),
                           ("after `and others`", "Kneser and others' theorem (1953)."),
                           ("with a second year no entry has", "Kneser's theorems (1953, 1999).")):
            expect(f"citecheck: a possessive with words before the year {what} cites the entry that answers it", reads(text) == (1, False))
        expect("citecheck: a possessive with words before a wrong year cites nothing, so the entry shows as uncited",
               reads("Kneser's theorem (1954).") == (0, True) and reads("(Kneser's theorem (1954))") == (0, True))
        expect("citecheck: four words, a capitalized word, a conjunction or a preposition before the year end the possessive",
               all(reads(f"Kneser's {words} (1953).") == (0, True) for words in
                   ["very long sumset theorem", "Addition theorem"] +
                   [f"bound {w}" for w in "and or nor but in since until before after during from by".split()]))
        expect("citecheck: an en dash between years or pages is no author, a word joined to a name by one hides no citation, and a "
               "capitalized word that is no author stays so",
               unanswered("Over 1990–1995 (March 2021), pp. 3–4 (In 2019); the pre–Nobody (1999) bound.") == [("Nobody", "1999")])


def citing_runs_selftest(expect):
    """citecheck: the names before a year are one run, and the document's entries say where in it the citation starts; `and others`."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "library.toml").write_text(SELFTEST_TOML)
        refs = ("Gäher, L., & Kunze, M. (2021). One. *J.* 1.\n\nKapoor, A., Bloom, B., & Lee, C. (2017). Two. *J.* 2.\n\n"
                "Turing, A. (2021). Three. *J.* 3.\n\nSolo, S. (2010). Four. *J.* 4.\n\nWang, A., & Wang, B. (2012). Five. *J.* 5.\n\n"
                "van der Berg, J., Roe, P., & Lee, C. (2019). Six. *J.* 6.\n")
        doc = root / "doc.md"

        def checked(body, as_json=True):
            """(exit status, the answer) of citecheck for a document of `body` over `refs`."""
            doc.write_text(f"# A\n\n{body}\n\n## References\n\n{refs}", encoding="utf-8")
            return dispatch(Config(root), ["citecheck", str(doc)], today="2026-10-13", as_json=as_json, quiet=as_json)

        def read(body):
            """The citations read, those no entry answers as (name, year), and the entries cited, by their titles' number."""
            out = checked(body)[1]
            failed = [re.search(r"is by (.*) and dated (.*)$", p["msg"]).groups() for p in out["problems"] if ": no entry under" in p["msg"]]
            uncited = {re.search(r"\*J\.\* (\d)", p["msg"]).group(1) for p in out["problems"] if "is cited nowhere" in p["msg"]}
            return out["coverage"]["citations"], failed, "".join(sorted(set("123456") - uncited))

        for what, names, year, cited in (
                ("an opening word before one name", "However, Solo", "2010", "4"),
                ("an opening word before two names", "In Coq, Gäher and Kunze", "2021", "1"),
                ("an opening word before two names parted by `&`", "in Coq, Gäher & Kunze", "2021", "1"),
                ("an opening word before three names", "Recently, Kapoor, Bloom and Lee", "2017", "2"),
                ("an opening word before a list that `et al.` ends", "However, Kapoor, Bloom et al.", "2017", "2"),
                ("a month before a list", "In March, Kapoor, Bloom, and Lee", "2017", "2"),
                ("a comma before `et al.`", "Kapoor, Bloom, et al.", "2017", "2"),
                ("a comma before `&`", "However, Kapoor, Bloom, & Lee", "2017", "2"),
                ("an entry of one author cited by a longer list that `et al.` ends", "Solo, Nobody et al.", "2010", "4"),
                ("an entry of one author before a list with two `and`s", "Solo and Never, Nobody and Nix", "2010", "4"),
                ("an entry of one author behind an `and` that ends no list", "Coq and Solo, Nobody and Never", "2010", "4"),
                ("a particle and an en dash in a run", "However, van der Berg–Roe and Lee", "2019", "6"),
                ("a name listed twice", "However, Wang and Wang", "2012", "5"),
                ("an opening name that has an entry of its own", "Unlike Turing, Gäher and Kunze", "2021", "1"),
                ("an entry of one author cited by a longer list", "Solo, Nobody and Never", "2010", "4")):
            for text in (f"{names} ({year}) show it.", f"It is known ({names} {year})."):
                expect(f"citecheck: {what}: {text}", read(text) == (1, [], cited))
        expect("citecheck: a wrong year after an opening word names the author the entries know",
               read("Recently, Kapoor, Bloom and Lee (2018); (in Coq, Gäher & Kunze 2022).")[1] == [("Kapoor", "2018"), ("Gäher", "2022")])
        expect("citecheck: a name known under another year takes nothing from the one behind the `and` that has this one",
               read("Turing and Solo, Nobody and Never (2010).") == (1, [], "4"))
        expect("citecheck: a month before a list no entry is by leaves the next name cited and failing",
               read("In March, Nobody and Never (2010).")[1] == [("Nobody", "2010")])
        long = checked("Solo, " + "Nobody, " * 200 + "and Never (2011).")[1]["problems"]
        expect("citecheck: a message quotes the start of a long run, not the whole of it",
               all(len(p["msg"]) < 500 for p in long if "no entry under" in p["msg"]))
        expect("citecheck: a list in the wrong order fails, in the text and inside parentheses",
               read("Bloom, Kapoor and Lee (2017); (Bloom, Kapoor & Lee 2017).")[1] == [("Bloom", "2017"), ("Bloom", "2017")])
        expect("citecheck: a second author behind an opening word is not answered, and `and` is no place an opening word ends",
               read("However, Kunze (2021) and Nobody and Solo (2010).")[1] == [("Kunze", "2021"), ("Nobody", "2010")])
        expect("citecheck: a year that words follow ends the list of years, and the citation before it stands",
               read("Solo (2010, 2031 edition) shows it.") == (1, [], "4"))
        for text in ("Gäher and Kunze (2021) and Kapoor et al. (2017) agree.", "Known (Gäher & Kunze 2021, Kapoor et al. 2017).",
                     "As Gäher and Kunze (2021), Kapoor et al. (2017) agree."):
            expect(f"citecheck: two citations whose runs touch are two: {text}", read(text) == (2, [], "12"))

        for text in ("Kapoor and others (2017) and (Kapoor and others, 2017).", "However, Kapoor, Bloom and others' (2017) bound."):
            expect(f"citecheck: `and others` with the entry's year is a citation: {text}", read(text)[1:] == ([], "2"))
        expect("citecheck: `and others` with a wrong year, a name being an entry's first author, fails",
               read("Kapoor and others (2018); (Coq, Gäher and others 2022).")[1] == [("Kapoor", "2018"), ("Gäher", "2022")])
        body = ("Germany and others (2020) did.\nFrance, Germany and others (2020) too.\n"
                "Germany and others' (2020) bill (and see Germany and others, 2020).")
        code, out = checked(body)
        said = " is read as no citation: no entry is by "
        notes = [{"path": "doc.md:3", "msg": f"Germany and others (2020){said}Germany"},
                 {"path": "doc.md:4", "msg": f"France, Germany and others (2020){said}France or Germany"},
                 {"path": "doc.md:5", "msg": f"Germany and others' (2020){said}Germany"},
                 {"path": "doc.md:5", "msg": f"Germany and others, 2020{said}Germany"}]
        expect("citecheck: `and others` where no entry is by a name of the run is no citation, and `--json` says so under `notes`",
               out["notes"] == notes and out["coverage"]["citations"] == 0 and not [p for p in out["problems"] if "no entry under" in p["msg"]])
        refs = "Kapoor, A., Bloom, B., & Lee, C. (2017). Two. *J.* 2.\n\nBloom, B., & Lee, C. (2017). Three. *J.* 3.\n"
        expect("citecheck: of two entries that hold a run, the one whose author stands first in it is cited",
               read("However, Kapoor, Bloom and Lee (2017).") == (1, [], "12456"))
        for left in (" et al.", ", et al.", " and others", ", & others", ", …", ", ..."):
            refs = f"Gäher, L.{left} (2021). One. *J.* 1.\n"
            expect(f"citecheck: an entry that leaves authors out ({left.strip()}) is held to its first author alone",
                   read("In Coq, Gäher and Kunze (2021).")[:2] == (1, []) and read("However, Kunze (2021).")[1] == [("Kunze", "2021")])
        refs = "Gäher, L., Kunze, M., et al. (2021). One. *J.* 1.\n"
        unchecked = "Gäher and Lee (2021, 2021) is read as by Gäher, and the names after it are not checked: the entry leaves authors out"
        expect("citecheck: a list begun after another name, which an entry cut short does not bear out, passes with one note",
               checked("In Coq, Gäher and Lee (2021, 2021).")[1]["notes"] == [{"path": "doc.md:3", "msg": unchecked}]
               and read("In Coq, Gäher and Lee (2021).")[1] == [])
        for text in ("In Coq, Gäher and Kunze (2021).", "Gäher and Lee (2021).", "However, Gäher et al. (2021).", "In Coq, Gäher and Lee (2022)."):
            expect(f"citecheck: no note where the entry lists the later names, none is there, the first name is the author or none answers: {text}",
                   checked(text)[1]["notes"] == [])
        refs += "\nGäher, L., & Lee, C. (2021). Two. *J.* 2.\n"
        expect("citecheck: no note where another entry bears the whole list out", checked("In Coq, Gäher and Lee (2021).")[1]["notes"] == [])
        refs = "Gäher, L., & Kunze, M. (2021). One. *J.* 1.\n"
        expect("citecheck: no note where the entry leaves no author out",
               checked("Nobody and Gäher and Lee (2021).")[1]["notes"] == [])
        decomposed = unicodedata.normalize("NFD", "However, Gäher and Kunze (2021); (Gäher & Kunze 2022).")
        expect("citecheck: a letter typed with a combining mark is read as the composed one",
               read(decomposed)[:2] == (2, [("Gäher", "2022")]))
        expect("citecheck: a last name that only a comma parts from those before it is read by itself",
               read("Gäher, Kunze (2021).")[1] == [("Kunze", "2021")])
        refs = "Kneser, M. (1953). Abschätzung. *Math. Z.* 58.\n"
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = checked("Kneser (1953) holds.\nGermany and others (2020) did.", as_json=False)[0]
        expect("citecheck: a note is printed with the coverage and leaves the exit status alone",
               code == 0 and f"doc.md:4: Germany and others (2020){said}Germany\ncitecheck:" in printed.getvalue())

        def taken(names):
            """The seconds citecheck takes for one line of `names` names."""
            checked("Alpha, Beta, Gamma, " * (names // 3) + "Lee and Kim (2004).")
            started = time.perf_counter()
            checked("Alpha, Beta, Gamma, " * (names // 3) + "Lee and Kim (2004).")
            return time.perf_counter() - started

        expect("citecheck: a line of names twice as long takes about twice the time, not its square", taken(24000) < 3 * taken(12000) + 1)

        refs = "".join(f"Name{chr(97 + i // 26)}{chr(97 + i % 26)}, A. ({1900 + i}). T. *J.* 1.\n\n" for i in range(100))

        def dated(n):
            """The seconds citecheck takes for `n` names the entries know before `n` years."""
            names = ", ".join(f"Name{chr(97 + i % 100 // 26)}{chr(97 + i % 26)}" for i in range(n))
            started = time.perf_counter()
            checked(f"{names} and Lee ({', '.join(str(1500 + i % 600) for i in range(n))}).")
            return time.perf_counter() - started

        expect("citecheck: a long run before many years takes no time by their product", dated(4000) < 3 * dated(2000) + 1)

        def long_name(n):
            """The seconds citecheck takes for one name of `n` particles before `n` years."""
            started = time.perf_counter()
            checked(f"{'De ' * n}Aa and Lee ({', '.join(str(1500 + i % 600) for i in range(n))}).")
            return time.perf_counter() - started

        expect("citecheck: a long name is gone over once, not for each year after it", long_name(24000) < 3 * long_name(12000) + 1)

def shared_isbn_selftest(expect):
    """An ISBN is a book's: register, type, the reference by identifier and L3."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "library.toml").write_text(SELFTEST_TOML)
        today, isbn = "2026-10-13", "9780000000002"
        run = lambda *argv: dispatch(Config(root), list(argv), today=today, as_json=True, quiet=True)
        said = lambda out: " ".join(p["msg"] for p in out["problems"])

        def add(key, kind, *more):
            return run("register", f"Work {key}", "--kind", kind, "--key", key, "--isbn", isbn, *more)

        def l3():
            cfg = Config(root)
            cards, broken = load_all(cfg)
            return [p["msg"] for p in validate(cfg, cards, broken, today)[0] if p["code"] == "L3"]

        ok = [add("first", "chapter"), add("second", "chapter"), add("volume", "book")]
        expect("two chapters of one book and the book itself carry its ISBN", all(rc == 0 for rc, _ in ok) and l3() == [])
        rc, out = run("show", isbn)
        expect("show of an ISBN several cards carry is refused with their keys",
               rc != 0 and "first, second, volume" in said(out) and not out["records"])
        rc, out = run("note", isbn, "--note", "x")
        expect("a writer given such an ISBN is refused with their keys, nothing written", rc != 0 and "first, second, volume" in said(out))
        rc, out = add("again", "book")
        expect("the same book twice is refused", rc != 0 and "is already volume" in said(out))
        rc, out = run("type", "first", "--kind", "book")
        expect("type --kind that makes a second book of one ISBN is refused", rc != 0 and f"isbn {isbn} is already volume" in said(out))
        ok = [add("paper1", "article", "--doi", "10.1/a"), add("paper2", "article", "--doi", "10.1/b")]
        expect("two articles with two DOIs carry the volume's ISBN, beside a book with none and one DOI between the two",
               ok[1][0] != 0 and "is already volume" in said(ok[0][1]))
        run("type", "volume", "--doi", "10.1/volume")
        ok = [add("paper1", "article", "--doi", "10.1/a"), add("paper2", "article", "--doi", "https://doi.org/10.1/B")]
        expect("two articles with two DOIs, and a book with its own, share an ISBN", all(rc == 0 for rc, _ in ok) and l3() == [])
        rc, out = add("paper3", "article", "--doi", "https://doi.org/10.1/A")
        expect("the same DOI in another case and with its resolver's prefix is the same work", rc != 0 and "10.1/A is already paper1" in said(out))
        run("register", "Loose", "--kind", "article", "--key", "loose")
        rc, out = run("type", "loose", "--isbn", isbn)
        expect("type --isbn of a card with no DOI, where an article with one carries it, is refused", rc != 0 and "is already" in said(out))
        rc, out = run("type", "loose", "--kind", "chapter", "--isbn", isbn)
        expect("type --isbn takes a book's ISBN for a chapter", rc == 0)
        rc, out = run("show", "10.1/a")
        expect("another identifier still names its card", rc == 0 and out["records"][0]["key"] == "paper1")
        card = Config(root).cards / "first.md"
        card.write_text(card.read_text().replace("kind: chapter", "kind: book"))
        msgs = l3()
        expect("planted: the same book twice, a chapter's card beside them left out → L3",
               msgs == [f"isbn {isbn} on first, volume"] or msgs == [f"isbn {isbn} on first, paper1, paper2, volume"])
        rc, out = run("type", "first", "--kind", "article")
        expect("type --kind of a card already one work with another is written: it duplicates nothing new", rc == 0)
        rc, out = run("type", "first", "--kind", "chapter")
        expect("type --kind that ends the duplication is written", rc == 0 and l3() == [])
        paper = Config(root).cards / "paper2.md"
        held = paper.read_text()
        paper.write_text(held.replace("10.1/B", "10.1/A"))
        expect("two DOIs that differ in case alone are one: planted, L3 names the DOI and the ISBN",
               any(m.startswith("doi ") for m in l3()) and any(m.startswith(f"isbn {isbn}") and "paper1, paper2" in m for m in l3()))
        paper.write_text(held)
        run("type", "first", "--kind", "article", "--doi", "10.1/first")
        run("type", "paper1", "--kind", "book")
        rc, out = run("type", "paper1", "--doi", "https://doi.org/")
        expect("type --doi that leaves a card no DOI, and so one work with another of its ISBN, is refused",
               rc != 0 and f"isbn {isbn} is already" in said(out) and l3() == [])
        rc, out = run("register", "Alone", "--kind", "book", "--key", "alone", "--isbn", "9780000000019")
        add_two = [run("register", f"Two {k}", "--kind", "chapter", "--key", k, "--isbn", "9780000000026") for k in ("two-a", "two-b")]
        rc, out = run("show", "9780000000026")
        expect("show of an ISBN two cards carry is refused with both keys", rc != 0 and "two-a, two-b" in said(out))
        rc, out = run("show", "9780000000019")
        expect("an ISBN one card carries names it", rc == 0 and out["records"][0]["key"] == "alone")

        entry = {"title": "A chapter", "authors": ["Jen, E."], "year": 1990, "venue": "A book", "isbn": isbn, "kind": "chapter", "from": "crossref",
                 "check": {"pass": True, "same_work": True, "title": 1.0, "surname": True, "year": True}}
        held = globals()["candidates_for"]
        try:
            globals()["candidates_for"] = lambda a: ([dict(entry)], [])
            rc, out = run("resolve", "Jen, E. (1990). A chapter.", "--register", "--key", "resolved")
            expect("resolve --register writes a chapter's card with its book's ISBN", rc == 0 and out["created"] == ["resolved"])
            entry["kind"] = "book"
            rc, out = run("resolve", "Jen, E. (1990). A chapter.", "--register", "--key", "resolved2")
            expect("resolve --register refuses the same book twice", rc != 0 and "is already" in said(out))
        finally:
            globals()["candidates_for"] = held


def document_directory_selftest(expect):
    """A directory under `[entries] documents`, refused where library.toml is read and by init."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "papers" / "sub").mkdir(parents=True)
        (root / "papers" / "a.md").write_text("# A\n")
        (root / "tex").mkdir()
        (root / "tex" / "a.tex").write_text("\\documentclass{article}\n")
        for pattern, glob in (("papers", "papers/*.md"), ("papers/", "papers/*.md"), ("papers/*", "papers/*.md"), ("pap*", "pap*/*.md"),
                              ("papers/**", "papers/**/*.md"), ("tex", "tex/*.tex"), (".", "*.md")):
            (root / "library.toml").write_text(SELFTEST_TOML + f'[entries]\ndocuments = ["{pattern}"]\n')
            try:
                Config(root)
                got = ""
            except Refused as e:
                got = str(e)
            expect(f"[entries] documents = [\"{pattern}\"], a directory, is refused with the glob to write",
                   "directory" in got and f'name the files by a glob, "{glob}"' in got)
        for command in ("check", "show"):
            r = subprocess.run([sys.executable, __file__, command, "--root", str(root), *(["k"] if command == "show" else [])],
                               capture_output=True, text=True)
            expect(f"library {command} under a directory binding refuses, no traceback",
                   r.returncode == 2 and "name the files by a glob" in r.stdout + r.stderr and "Traceback" not in r.stderr)
        (root / "library.toml").write_text(SELFTEST_TOML + '[entries]\ndocuments = ["papers/*.md", "later", "later/*.md"]\n')
        expect("a glob of files, and a path that does not exist, are read", Config(root).entry_docs[1] == "later")
        (root / "library.toml").unlink()
        a = argparse.Namespace(dir="library", kept=False, scan=["papers"], documents=["papers"], internal=None, force=False)
        before = sorted(root.rglob("*"))
        try:
            do_init(root, a)
            got = ""
        except Refused as e:
            got = str(e)
        expect("init --documents of a directory is refused with the glob, before anything is written",
               'papers/*.md' in got and sorted(root.rglob("*")) == before)
        for more, made in ((dict(internal=["reports"]), "reports"), (dict(internal=["reports/sub"]), "reports"), (dict(), "library/cards/"),
                           (dict(kept=True), "library/kept")):
            before = sorted(root.rglob("*"))
            try:
                do_init(root, argparse.Namespace(**{**vars(a), "internal": None, "documents": [made], **more}))
                got = ""
            except Refused as e:
                got = str(e)
            expect(f"init --documents \"{made}\", a directory this init would make, is refused before anything is written",
                   f'"{made.rstrip("/")}/*.md"' in got and sorted(root.rglob("*")) == before)
        (root / "old [1]").mkdir()
        (root / "old [1]" / "a.md").write_text("# A\n")
        for pattern, what, glob in (("old [1]", "is a directory", "old [[]1]/*.md"), (str(root / "papers"), "is a directory", "papers/*.md"),
                                    ("t*", "matches the directory tex", "t*/*.tex"), ("**", "matches the project's root", "**/*.md")):
            found = directory_bound(root, pattern)
            expect(f"a directory binding {pattern!r}: what it is, and a glob that reads its files",
                   found == (what, glob) and (pattern == "**" or any(f.is_file() for f in root.glob(glob))))
        a.documents = ["later"]
        do_init(root, a)
        expect("init --documents of a path that does not exist, and --scan of a directory, are written",
               Config(root).entry_docs == ("later",) and Config(root).scan == ("papers",))


def selftest_run():
    failures = []

    planted = set()

    def expect(name, cond):
        print(f"  {'ok ' if cond else 'BAD'} {name}")
        if not cond:
            failures.append(name)
        if name.startswith("planted:"):
            planted.update(re.findall(r"→ (L\d+)", name))

    r = subprocess.run([sys.executable, __file__, "grade", "k"], capture_output=True, text=True)
    expect("a guessed verb is answered with its way, not the list of every command",
           r.returncode == 2 and "`read KEY --grade GRADE`" in r.stderr and "register, read" not in r.stderr)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "library.toml").write_text(SELFTEST_TOML)
        (root / "records").mkdir()
        cfg = Config(root)
        today = "2026-10-13"

        def run(argv, ok=True):
            rc, payload = dispatch(cfg, argv, today=today, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("key"), pr["msg"])
            return payload

        p = run(["register", "Aperiodicity in cellular automata", "--kind", "article", "--author", "Jen, E.",
                 "--year", "1990", "--doi", "https://doi.org/10.1/x", "--tag", "automata",
                 "--note", "States the lemma on columns. It is used in one section."])
        s1 = p["created"][0]
        expect("key is first surname and year", s1 == "jen1990")
        expect("a new card is unread, typed by hand", p["records"][0]["read"]["grade"] == "unread"
               and p["records"][0]["metadata"]["from"] == "hand")
        expect("an identifier is stored without its resolver prefix", p["records"][0]["doi"] == "10.1/x")
        expect("the card is cards/<key>.md", (cfg.cards / "jen1990.md").is_file())
        expect("a note is reflowed to one sentence per line",
               "columns.\nIt is used" in (cfg.cards / "jen1990.md").read_text())
        p = run(["register", "A second paper", "--kind", "article", "--author", "Jen, E.", "--year", "1990", "--tag", "automata"])
        s2 = p["created"][0]
        expect("a key clash gains a letter", s2 == "jen1990b")
        run(["register", "A duplicate", "--kind", "article", "--author", "Other, A.", "--year", "1991", "--doi", "10.1/X"], ok=False)
        run(["register", "Ungraded and new", "--kind", "book", "--read", "ungraded"], ok=False)
        run(["register", "Parts unnamed", "--kind", "book", "--read", "parts"], ok=False)
        run(["register", "Read tomorrow", "--kind", "book", "--read", "full", "--read-on", "2999-01-01"], ok=False)
        run(["register", "No such kind", "--kind", "scroll"], ok=False)
        run(["register", "A taken key", "--kind", "book", "--key", "jen1990"], ok=False)
        p = run(["register", "Étude sur les suites: substitutions", "--kind", "book", "--author", "Queffélec, M.",
                 "--year", "1987", "--arxiv", "arXiv:0903.1627v2", "--seed"])
        s3 = p["created"][0]
        expect("a seeded card is ungraded, its key folded to ascii",
               p["records"][0]["read"]["grade"] == "ungraded" and s3 == "queffelec1987")
        expect("an arXiv identifier is stored without prefix or version", p["records"][0]["arxiv"] == "0903.1627")
        c = parse(cfg.cards / "queffelec1987.md")
        expect("front matter round-trips a title with a colon, an accent and a numeric identifier",
               c["title"] == "Étude sur les suites: substitutions" and c["arxiv"] == "0903.1627" and c["year"] == 1987)
        run(["read", "jen1990", "--grade", "parts"], ok=False)
        p = run(["read", "jen1990", "--grade", "parts", "--what", "sections 1 to 3", "--note", "Lemma 2 read at the journal."])
        expect("read sets the grade and its date", p["records"][0]["read"] == {"grade": "parts", "on": today, "what": "sections 1 to 3"})
        expect("a read's note is dated under Notes", f"{today} — Lemma 2 read" in sections(parse(cfg.cards / "jen1990.md").body)["Notes"])
        run(["read", s3, "--grade", "unread", "--via", s1])
        run(["read", s3, "--grade", "unread", "--via", s3], ok=False)
        run(["note", s1, "--note", "A second remark. It is ours.", "--tag", "columns", "--tag", "automata"])
        t1 = (cfg.cards / "jen1990.md").read_text()
        expect("a note is dated, reflowed and lands under Notes",
               f"{today} — A second remark.\nIt is ours." in t1 and t1.index("A second remark") < t1.index("## Extracts"))
        expect("a tag is added once", parse(cfg.cards / "jen1990.md")["tags"] == ["automata", "columns"])
        (cfg.cards / "jen1990.md").write_text(t1.rstrip("\n") + "\n\n## By hand\n\nA section the tool did not write.\n")
        run(["note", s1, "--note", "A third remark."])
        t1 = (cfg.cards / "jen1990.md").read_text()
        expect("a note keeps a section the tool did not write, after Extracts, as it stood",
               "A third remark." in t1 and t1.endswith("## By hand\n\nA section the tool did not write.\n")
               and t1.index("## Extracts") < t1.index("## By hand"))
        (cfg.cards / "jen1990.md").write_text(t1[:t1.index("\n## By hand")] + "\n")
        run(["note", s1], ok=False)
        run(["relate", s1, s1], ok=False)
        run(["relate", s1, "jen1990b"])
        (root / "records" / "a.md").write_text("An idea citing lib:jen1990 and lib:queffelec1987 together.\n")
        rc, pl = dispatch(cfg, ["related", "jen1990"], today=today, as_json=True, quiet=True)
        why = {r["key"]: " ".join(r["why"]) for r in pl["records"]}
        expect("related ranks a linked card first, with its reasons",
               rc == 0 and pl["records"][0]["key"] == s2 and "linked" in why[s2] and "tags" in why[s2])
        expect("related finds a card cited in the same file", "cited together" in why.get(s3, "") and "known through" in why.get(s3, ""))
        rc, pl = dispatch(cfg, ["cited", "jen1990"], today=today, as_json=True, quiet=True)
        expect("cited computes the sites from the configured paths", rc == 0 and [s["path"] for s in pl["sites"]] == ["records/a.md"])
        rc, pl = dispatch(cfg, ["show", "10.1/X"], today=today, as_json=True, quiet=True)
        expect("show takes an identifier", rc == 0 and pl["records"][0]["key"] == "jen1990" and pl["cited"] == 1)
        rc, pl = dispatch(cfg, ["show", "nobody2000"], today=today, as_json=True, quiet=True)
        expect("show refuses a key that is no card", rc == 1)
        rc, pl = dispatch(cfg, ["find", "cellular", "lemma"], today=today, as_json=True, quiet=True)
        expect("find ranks the card matching in title and notes first, naming the fields",
               rc == 0 and pl["records"][0]["key"] == "jen1990" and {"title", "notes"} <= set(pl["records"][0]["matched"]))
        fts = pl["rankers"][0].startswith("fts5")
        expect("find's first line names the rankers that ran", bool(pl["rankers"]))
        rc, pl = dispatch(cfg, ["find", "etude"], today=today, as_json=True, quiet=True)
        expect("find folds diacritics", [r["key"] for r in pl["records"]] == [s3])
        if fts:
            rc, pl = dispatch(cfg, ["find", "aperiodic"], today=today, as_json=True, quiet=True)
            expect("find stems a word", [r["key"] for r in pl["records"]] == [s1])
            expect("the index is kept in the store", (cfg.store / "index.sqlite").is_file())
        else:
            print("  --  stemming not tested: this SQLite has no FTS5")
        rc, pl = dispatch(cfg, ["find", "--grade", "parts"], today=today, as_json=True, quiet=True)
        expect("find filters by read grade", [r["key"] for r in pl["records"]] == [s1])
        rc, pl = dispatch(cfg, ["find", "--tag", "automata", "--limit", "1"], today=today, as_json=True, quiet=True)
        expect("find is bounded and says where to continue", len(pl["records"]) == 1 and pl["total"] == 2 and pl["next"] == 1)
        rc, pl = dispatch(cfg, ["find", "--id", "arXiv:0903.1627"], today=today, as_json=True, quiet=True)
        expect("find filters by an identifier", [r["key"] for r in pl["records"]] == [s3])
        run(["register", "A work to set aside", "--kind", "web", "--key", "aside"])
        run(["exclude", "aside"], ok=False)
        run(["exclude", "aside", "--reason", "not the work the entry meant"])
        rc, pl = dispatch(cfg, ["find", "aside"], today=today, as_json=True, quiet=True)
        expect("an excluded card is not found unless asked for", pl["records"] == [])
        rc, pl = dispatch(cfg, ["find", "aside", "--state", "excluded"], today=today, as_json=True, quiet=True)
        expect("an excluded card is found by its state", [r["key"] for r in pl["records"]] == ["aside"])
        rc, pl = dispatch(cfg, ["keys"], today=today, as_json=True, quiet=True)
        expect("keys answers a consumer: the cite prefix, each key's state and grade",
               pl["cite_prefix"] == "lib:" and pl["cards"]["jen1990"] == {"state": "registered", "grade": "parts", "extracts": []}
               and pl["cards"]["aside"]["state"] == "excluded")
        (cfg.store / "jen1990").mkdir(parents=True, exist_ok=True)
        (cfg.store / "jen1990" / "copy.pdf").write_bytes(b"the copy")
        p = run(["check"])
        expect("check green on the happy path", not p["problems"])
        expect("a writer refreshes the index", "`jen1990` — Jen (1990) — Aperiodicity" in cfg.index.read_text())

        # planted defects: each must be caught by the check with its code
        def snapshot():
            return {p: p.read_bytes() for p in list(cfg.cards.glob("*.md")) + [cfg.index]}

        def plant(name, code, mutate):
            saved = snapshot()
            mutate()
            cards, broken = load_all(cfg)
            problems, _ = validate(cfg, cards, broken, today)
            expect(f"planted: {name} → {code}", any(p["code"] == code for p in problems))
            for stray in cfg.cards.glob("*.md"):
                if stray not in saved:
                    stray.unlink()
            for path, data in saved.items():
                path.write_bytes(data)

        def edit(key, fn):
            c = parse(cfg.cards / f"{key}.md")
            fn(c.fm)
            c.path.write_text(render(c.fm, c.body))

        def text_edit(key, fn):
            p = cfg.cards / f"{key}.md"
            p.write_text(fn(p.read_text()))

        plant("front matter outside the subset", "L0", lambda: text_edit(s2, lambda t: t.replace("title: \"A second paper\"", "title: A second: paper")))
        plant("two cards with one key", "L1", lambda: edit(s2, lambda fm: fm.update(key="jen1990")))
        plant("a file name outside the key's character set", "L1", lambda: (cfg.cards / "jen1990b.md").rename(cfg.cards / "Jen_1990.md"))
        plant("unknown field", "L2", lambda: edit(s2, lambda fm: fm.update(mood="good")))
        plant("unknown kind", "L2", lambda: edit(s2, lambda fm: fm.update(kind="scroll")))
        plant("two cards with one DOI", "L3", lambda: edit(s2, lambda fm: fm.update(doi="10.1/X")))
        plant("unknown read grade", "L4", lambda: edit(s2, lambda fm: fm["read"].update(grade="glanced")))
        plant("a card that was not seeded ungraded", "L4", lambda: edit(s2, lambda fm: fm["read"].update(grade="ungraded")))
        plant("read in parts with the parts unnamed", "L4", lambda: edit(s1, lambda fm: fm["read"].update(what=None)))
        plant("read with no date", "L4", lambda: edit(s1, lambda fm: fm["read"].update(on=None)))
        plant("a one-sided related link", "L5", lambda: edit(s2, lambda fm: fm.update(related=[])))
        plant("known through a card that does not exist", "L5", lambda: edit(s3, lambda fm: fm.update(via="nobody2000")))
        plant("known through something that is not a card", "L5", lambda: edit(s3, lambda fm: fm.update(via="question-0001")))
        plant("a body citing a key that is no card", "L5", lambda: text_edit(s2, lambda t: t.replace("## Notes\n", "## Notes\n\nSee lib:nobody2000.\n")))
        plant("a copy that does not match its hash", "L6",
              lambda: edit(s1, lambda fm: fm.update(copy={"path": "library/.store/jen1990/copy.pdf", "sha256": "0" * 64, "fetched": today, "version": None})))
        plant("a copy outside the store", "L6",
              lambda: edit(s1, lambda fm: fm.update(copy={"path": "records/a.md", "sha256": "0" * 64, "fetched": today, "version": None})))
        plant("excluded with no reason", "L7", lambda: edit(s2, lambda fm: fm.update(state="excluded")))
        plant("a date in the future", "L8", lambda: edit(s2, lambda fm: fm.update(created="2027-01-01")))
        plant("body not one sentence per line", "L9", lambda: text_edit(s2, lambda t: t.replace("## Notes\n", "## Notes\n\nOne sentence. Two sentences on a line.\n")))
        plant("a section that is neither Notes nor Extracts", "L10", lambda: text_edit(s2, lambda t: t + "\n## Verdict\n"))
        plant("a title changed with the index left as it was", "L11", lambda: edit(s1, lambda fm: fm.update(title="Another title")))
        plant("a hand-edited index", "L11", lambda: cfg.index.write_text(cfg.index.read_text() + "x\n"))
        good = {"path": "library/.store/jen1990/copy.pdf", "sha256": file_sha256(cfg.store / "jen1990" / "copy.pdf"),
                "fetched": today, "version": None}
        edit(s1, lambda fm: fm.update(copy=good))
        cards, broken = load_all(cfg)
        problems, cov = validate(cfg, cards, broken, today)
        expect("a copy matching its hash is counted as verified", not problems and cov["copies_present"] == 1)
        (cfg.store / "jen1990" / "copy.pdf").unlink()
        problems, cov = validate(cfg, cards, broken, today)
        expect("a recorded copy not on disk is counted, never failed", not problems and cov["copies_absent"] == 1)

        # kept copies: a file taken in by hand, its text by page, the search of that text
        hand = root / "scan.pdf"
        hand.write_bytes(b"%PDF\nthe first page states the lemma on columns\fthe second page proves aperiodicity\f")
        p = run(["keep", s2, str(hand)])
        cp = p["records"][0]["copy"] if p["records"] else {}
        expect("a file obtained by hand is kept in the store with its hash, date and page count",
               cp.get("path") == f"library/.store/{s2}/copy.pdf" and cp["pages"] == 2 and cp["text"] == "yes" and cp["from"] is None
               and cp["sha256"] == file_sha256(hand) and cp["fetched"] == today)
        run(["keep", s2, str(hand)], ok=False)
        run(["keep", s2, str(cfg.root / cp["path"]), "--replace", "--move"])
        expect("re-keeping the copy from its own path with --move leaves it on disk", (cfg.root / cp["path"]).is_file())
        run(["keep", s2, str(hand), "--on", "someday", "--replace"], ok=False)
        rc, pl = dispatch(cfg, ["page", s2, "2"], today=today, as_json=True, quiet=True)
        expect("one page of the kept text is printed", rc == 0 and pl["text"].strip() == "the second page proves aperiodicity")
        rc, pl = dispatch(cfg, ["find", "--text", "aperiodicity", "proves"], today=today, as_json=True, quiet=True)
        expect("a text query returns a snippet addressed by key and page",
               [(h["key"], h["unit"], h["label"]) for h in pl["hits"]] == [(s2, 2, "p. 2")] and "aperiodicity" in pl["hits"][0]["snippet"])
        tex = root / "paper.tex"
        tex.write_text("\\documentclass{article}\n\\begin{document}\nAn abstract. % a remark to ourselves\n"
                       "\\section{Preliminaries}\nWe fix notation.\n\\section*{The main theorem}\nEvery column is periodic.\n"
                       "Each idea costs less than \\$15 per paper. The reviewer is near-human and the system runs \\$0.50 per review; later text stands here. "
                       "Where $a plus b equals c$ it holds. A break \\\\$ hidden words appear here $ and $$display words stay hidden$$ end of it.\n\\end{document}\n")
        p = run(["keep", s3, str(tex), "--from", "https://example.org/paper.tex", "--version", "v2", "--on", "2026-09-01"])
        cp = p["records"][0]["copy"] if p["records"] else {}
        rc, pl = dispatch(cfg, ["page", s3], today=today, as_json=True, quiet=True)
        expect("a TeX source is kept by section under each section's title, its comments dropped",
               cp.get("pages") == 3 and cp["version"] == "v2" and cp["fetched"] == "2026-09-01"
               and [u["label"] for u in pl["units"]] == ["front matter", "§1 Preliminaries", "§2 The main theorem"]
               and "remark to ourselves" not in (cfg.store / s3 / "text" / "0001.txt").read_text())
        blank = root / "image.pdf"
        blank.write_bytes(b"%PDF\n\f\f")
        p = run(["keep", "aside", str(blank), "--move"])
        expect("a copy with no text in it is recorded as such, and --move takes the file",
               p["records"] and p["records"][0]["copy"]["text"] == "none" and p["records"][0]["copy"]["pages"] == 2 and not blank.exists())
        cards, broken = load_all(cfg)
        problems, cov = validate(cfg, cards, broken, today)
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            dispatch(cfg, ["check"], today=today)
        line = said.getvalue().split("\n")[0]
        rc, pl = dispatch(cfg, ["check"], today=today, as_json=True, quiet=True)
        expect("the check counts the copies obtained by hand and the ones with no text, their keys under --json and not on its line",
               not problems and cov["copies_no_text"] == 1 and "3 obtained by hand" in line and "(the keys under --json)" in line
               and s2 not in line and pl["coverage"]["copies_by_hand"] == sorted(["aside", s1, s2]))
        kept = cfg.store / s2 / "copy.pdf"
        saved = kept.read_bytes()
        kept.write_bytes(saved + b" a later hand")
        problems, _ = validate(cfg, cards, broken, today)
        expect("planted: a kept copy changed on disk → L6", any(pr["code"] == "L6" and pr["key"] == s2 for pr in problems))
        kept.write_bytes(saved)
        # extracts: addressed, and borne out by the kept text where a copy is kept
        hand.write_bytes(b"%PDF\nTheorem 4. the first page states the lemma on columns\fthe second page proves aperi-\nodicity of every column and the reviewer is near-\nhuman when it reads the inputs48 closely\fTheo-\nrem 5 holds here\f")
        victim = cfg.root / "not-a-copy.txt"
        victim.write_text("the project's own file")
        edit(s2, lambda fm: fm["copy"].update(path="not-a-copy.txt"))
        run(["keep", s2, str(hand), "--replace"])
        expect("a replaced copy recorded outside the store and the kept directory is left on disk", victim.is_file())
        run(["read", s2, "--grade", "parts", "--what", "both pages"])
        run(["extract", s2, "thm4", "--at", "Theorem 4", "--says", "Later.", "--on", "2999-01-01"], ok=False)  # dated in the future
        p = run(["extract", s2, "thm4", "--at", "Theorem 4", "--quote", "the first page states the lemma on columns",
                 "--quote", "proves aperiodicity of `every` column", "--caveat", "On the line only.", "--rule", "Cite it for columns. Never for rows.",
                 "--edition", "the scan"])
        t2 = (cfg.cards / f"{s2}.md").read_text()
        exs, wrong = parse_extracts(sections(parse(cfg.cards / f"{s2}.md").body)["Extracts"])
        expect("an extract is written with its id, locator, date and edition, and reads back",
               not wrong and [(e["id"], e["at"], e["checked"], e["edition"]) for e in exs] == [("thm4", "Theorem 4", today, "the scan")]
               and f"**thm4** — Theorem 4 — checked {today}, the scan" in t2 and ex_get(exs[0], "Rule") == ["Cite it for columns.\nNever for rows."])
        cards, broken = load_all(cfg)
        problems, cov = validate(cfg, cards, broken, today)
        expect("a quotation and a numbered locator found in the kept text anchor the extract, a line-end hyphen closed",
               not problems and cov["extracts"] == 1 and cov["extracts_anchored"] == 1)
        run(["extract", s2, "thm4", "--at", "Theorem 4", "--says", "again"], ok=False)
        # a line-end hyphen read both ways, a reference number fused to its word
        anchored_of = lambda _: not [pr for pr in validate(cfg, *load_all(cfg), today)[0] if pr["code"] == "L15"]
        run(["extract", s2, "fuse", "--at", "Theorem 4", "--quote", "the reviewer is near human when it reads",
             "--quote", "human when it reads the inputs closely", "--quote", "and the reviewer is near"])
        expect("a hyphen at a line's end is read as one word and as two, from either side of it", anchored_of(0))
        quotation_selftest(expect)
        batch_selftest(expect)
        latex_selftest(expect)
        interrupted_selftest(expect)
        run(["extract", s2, "fuse", "--at", "Theorem 4", "--quote", "the reviewer is nearhuman when it reads", "--replace"])
        expect("the hyphen closed is read too", anchored_of(0))
        run(["extract", s2, "fuse", "--at", "Theorem 4", "--quote", "the reviewer is nearly human when it reads", "--replace"])
        expect("planted: a word the text lacks beside a hyphen → L15", not anchored_of(0))
        run(["extract", s2, "fuse", "--at", "Theorem 4", "--quote", "when it reads the inputs closely", "--replace"])
        expect("a number fused to a word of the text is no part of the word a quotation matches", anchored_of(0))
        run(["extract", s2, "fuse", "--at", "Theorem 4", "--quote", "when it reads the input closely", "--replace"])
        expect("planted: a word that is the text's only with letters added → L15", not anchored_of(0))
        run(["extract", s2, "fuse", "--at", "Theorem 4", "--says", "A restatement.", "--replace"])
        run(["extract", s2, "split", "--at", "Theorem 5", "--says", "A locator across a line-end hyphen."])
        expect("a locator whose words cross a line-end hyphen is found", anchored_of(0))
        run(["extract", s2, "split", "--at", "Theorem 6", "--says", "A locator the text lacks.", "--replace"])
        expect("planted: a locator absent beside a line-end hyphen → L15", not anchored_of(0))
        run(["extract", s2, "split", "--at", "Theorem 5", "--says", "A restatement.", "--replace"])
        run(["extract", s2, "thm9", "--at", "Theorem 9", "--says", "It restates the lemma."])
        problems, _ = validate(cfg, *load_all(cfg), today)
        expect("planted: a theorem number absent from the kept text → L15",
               any(pr["code"] == "L15" and "theorem 9" in pr["msg"] for pr in problems))
        run(["extract", s2, "thm9", "--at", "Theorem 4", "--quote", "the second page disproves it", "--replace"])
        problems, _ = validate(cfg, *load_all(cfg), today)
        expect("planted: a quotation that is not in the kept text → L15",
               any(pr["code"] == "L15" and "quotation is not in the kept text" in pr["msg"] for pr in problems))
        run(["extract", s2, "thm9", "--at", "Theorem 9 of the journal version", "--says", "It restates the lemma.", "--replace",
             "--unanchored", "read in the journal's version; the kept copy is the scan of the preprint"])
        run(["extract", s3, "main", "--at", "§2, the main theorem", "--quote", "Every column is periodic."])
        run(["extract", s3, "none", "--at", "§5", "--says", "A fifth section."])
        run(["extract", s3, "dollar", "--at", "§2", "--quote", "The reviewer is near-human and the system runs"])
        run(["extract", s3, "maths", "--at", "§2", "--quote", "a plus b equals c"])
        run(["extract", s3, "bslash", "--at", "§2", "--quote", "hidden words appear here"])
        run(["extract", s3, "display", "--at", "§2", "--quote", "display words stay hidden"])
        run(["extract", s3, "after", "--at", "§2", "--quote", "and end of it"])
        problems, _ = validate(cfg, *load_all(cfg), today)
        expect("an escaped dollar sign is the figure's text, so a quotation across it anchors, and one from inside true mathematics → L15",
               [(pr["code"], "maths" in pr["msg"]) for pr in problems if "dollar" in pr["msg"] or "maths" in pr["msg"]] == [("L15", True)])
        expect("planted: mathematics after an escaped backslash, and display mathematics, are not text; the text after them is → L15",
               sorted("bslash" in pr["msg"] or "display" in pr["msg"] for pr in problems if any(k in pr["msg"] for k in ("bslash", "display", "after"))) == [True, True])
        for xid in ("maths", "bslash", "display"):
            run(["extract", s3, xid, "--at", "§2", "--says", "Mathematics is not text.", "--replace"])
        run(["extract", s3, "wrong", "--at", "§2", "--quote", "Every column is aperiodic."])
        run(["read", "aside", "--grade", "skimmed"])
        run(["extract", "aside", "blank", "--at", "page 1", "--says", "Nothing can be read on it."])
        run(["extract", s1, "lemma", "--at", "§3", "--says", "Two periodic columns bound the columns between."])
        cards, broken = load_all(cfg)
        problems, cov = validate(cfg, cards, broken, today)
        expect("another edition, a copy with no text and a copy not on disk are counted unanchored with their reasons; in a TeX source a quotation is looked for and a number is not",
               [(pr["code"], "wrong" in pr["msg"]) for pr in problems] == [("L15", True)] and cov["extracts_anchored"] == 6
               and cov["extracts_unanchored"] == {"declared": 1, "nothing in it to compare": 4, "the copy has no text in it": 1, "the copy is not on disk": 1})
        run(["extract", s3, "wrong", "--at", "§2", "--says", "The second section.", "--replace"])
        rc, pl = dispatch(cfg, ["keys"], today=today, as_json=True, quiet=True)
        expect("keys answers a consumer with each card's extract ids", sorted(pl["cards"][s3]["extracts"]) == sorted(["main", "none", "dollar", "maths", "bslash", "display", "after", "wrong"]))
        (root / "records" / "r.md").write_text(f"As lib:{s3}#main states, and lib:{s3}#nowhere does not.\n")
        add = cfg.cards / "citer.md"
        run(["register", "A card citing an extract", "--kind", "web", "--key", "citer", "--note", f"See lib:{s3}#nowhere."])
        expect("planted: a card citing an extract that is not there → L5",
               any(pr["code"] == "L5" and "#nowhere" in pr["msg"] for pr in validate(cfg, *load_all(cfg), today)[0]))
        add.unlink()
        (root / "records" / "r.md").unlink()
        expect("an extract on an unread card known through another card is allowed", parse(cfg.cards / f"{s3}.md")["via"] == s1
               and not [pr for pr in validate(cfg, *load_all(cfg), today)[0] if pr["code"] == "L16"])
        run(["read", s2, "--grade", "unread"])
        run(["extract", s2, "late", "--at", "Theorem 5", "--says", "More."], ok=False)  # unread, known through no card
        expect("planted: an extract on a card graded unread and known through no card → L16",
               any(pr["code"] == "L16" and "unread" in pr["msg"] for pr in validate(cfg, *load_all(cfg), today)[0]))
        run(["read", s2, "--grade", "parts", "--what", "both pages"])
        body = parse(cfg.cards / f"{s3}.md")
        (cfg.cards / f"{s3}.md").write_text((cfg.cards / f"{s3}.md").read_text() + "\nA line with no head above it and no label.\n\n**bad** — nowhere\n")
        expect("planted: an extract section not in the addressed form → L16",
               any(pr["code"] == "L16" for pr in validate(cfg, *load_all(cfg), today)[0]))
        (cfg.cards / f"{s3}.md").write_text(render(body.fm, body.body))
        run(["index"])
        kept = cfg.store / s2 / "copy.pdf"
        saved = kept.read_bytes()
        page = root / "page.html"
        page.write_text("<!DOCTYPE html><html><body>a landing page</body></html>")
        refusal = run(["keep", s2, str(page), "--replace"], ok=False)["problems"][0]["msg"]
        expect("an HTML page is refused with the way on: converted whole, kept, the version saying from what and when",
               refusal == "that is an HTML page, not a copy of the work: convert the page whole to Markdown or to plain text and keep that file, "
                          "`--version` saying what it was converted from and the day")
        expect("a refused replacement leaves the kept copy in place", kept.read_bytes() == saved)

        # online, against canned answers in each interface's own shape: no call leaves the machine
        global FETCH
        real, calls = FETCH, []
        csl = lambda **kw: json.dumps(kw).encode()
        kari = csl(type="journal-article", title="Reversibility of 2D cellular automata is undecidable",
                   author=[{"given": "Jarkko", "family": "Kari"}], issued={"date-parts": [[1990, 9]]},
                   **{"container-title": "Physica D: Nonlinear Phenomena", "DOI": "10.1016/0167-2789(90)90195-u"})
        soliton = {"DOI": "10.1016/0167-2789(90)90191-q", "type": "journal-article", "score": 46.8,
                   "title": ["Soliton turbulence in one-dimensional cellular automata"], "issued": {"date-parts": [[1990, 9]]},
                   "author": [{"family": "Aizawa", "given": "Y."}], "container-title": ["Physica D: Nonlinear Phenomena"]}
        brummitt = {"DOI": "10.25088/ComplexSystems.21.2.85", "type": "journal-article", "score": 71.0,
                    "title": ["Boundary Growth in One-Dimensional Cellular Automata"], "issued": {"date-parts": [[2012, 6, 15]]},
                    "author": [{"family": "Brummitt", "given": "Charles D."}, {"family": "Rowland", "given": "Eric"}],
                    "container-title": ["Complex Systems"]}
        barany = {"DOI": "10.1088/0951-7715/25/6/1753", "type": "journal-article", "score": 60.0,
                  "title": ["Slicing the Sierpiński gasket"], "issued": {"date-parts": [[2012, 5, 15]]},
                  "author": [{"family": "Bárány", "given": "Balázs"}, {"family": "Ferguson", "given": "Andrew"},
                             {"family": "Simon", "given": "Károly"}], "container-title": ["Nonlinearity"]}
        feed = ('<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom"><entry>'
                '<id>http://arxiv.org/abs/%sv3</id><title>%s</title><published>%s-08-08T19:59:11Z</published>'
                '%s</entry></feed>')
        name = "<author><name>%s</name></author>"
        net = [("doi.org/10.1016/0167-2789(90)90195-u", (200, kari)),
               ("doi.org/10.9/kneser", (200, csl(type="journal-article", title="Absch�tzung der asymptotischen Dichte von Summenmengen",
                                               author=[{"given": "Martin", "family": "Kneser"}], issued={"date-parts": [[1953]]},
                                               **{"container-title": "Mathematische Zeitschrift", "DOI": "10.9/kneser"}))),
               ("doi.org/10.9/gone", (404, b"")),
               ("doi.org/10.9/rep", (200, csl(type="report", title="A technical report on bounds", author=[{"given": "Ann", "family": "Reporter"}],
                                            issued={"date-parts": [[2004]]}, **{"container-title": "Lab Series", "DOI": "10.9/rep"}))),
               ("doi.org/10.9/nipkow", (200, csl(type="journal-article", title="Amortized Complexity Verified",
                                               author=[{"given": "Tobias", "family": "Nipkow"}, {"given": "Hauke", "family": "Brinkop"}],
                                               issued={"date-parts": [[2018, 3, 15]]}, **{"published-print": {"date-parts": [[2019, 3]]},
                                               "container-title": "Journal of Automated Reasoning", "DOI": "10.9/nipkow"}))),
               ("crossref.org/works?query.bibliographic=Brummitt", (200, json.dumps({"message": {"items": [soliton, brummitt]}}).encode())),
               ("crossref.org/works?query.bibliographic=B%C3%A1r%C3%A1ny", (200, json.dumps({"message": {"items": [barany]}}).encode())),
               ("crossref.org/works?query.bibliographic=Ceccherini", (200, json.dumps({"message": {"items": [{
                   "DOI": "10.1007/978-3-642-14034-1_1", "type": "book-chapter", "title": ["Cellular Automata"],
                   "issued": {"date-parts": [[2010]]}, "container-title": ["Cellular Automata and Groups"],
                   "author": [{"family": "Ceccherini-Silberstein", "given": "Tullio"}, {"family": "Coornaert", "given": "Michel"}]}]}}).encode())),
               ("crossref.org/works?query.bibliographic=Turing", (200, json.dumps({"message": {"items": [{
                   "DOI": "10.1112/plms/s2-45.1.161", "type": "journal-article", "issued": {"date-parts": [[1939]]},
                   "title": ["Systems of Logic Based on Ordinals<sup>\u2020</sup> &amp;amp; more"],
                   "author": [{"family": "Turing", "given": "A. M."}],
                   "container-title": ["Proceedings of the London Mathematical Society"]}]}}).encode())),
               ("crossref.org/works", (200, json.dumps({"message": {"items": [soliton]}}).encode())),
               ("openalex.org/works", (200, json.dumps({"results": [{
                   "id": "https://openalex.org/W1974030502", "doi": "https://doi.org/10.1088/0951-7715/6/6/010",
                   "title": "Partially permutive cellular automata", "publication_year": 1993, "type": "article",
                   "authorships": [{"author": {"display_name": "Kari Eloranta"}}],
                   "primary_location": {"source": {"display_name": "Nonlinearity"}}, "locations": []}]}).encode())),
               ("id_list=1108.1791", (200, (feed % ("1108.1791", "Why Philosophers Should Care About\n  Computational Complexity",
                                                   "2011", name % "Scott Aaronson")).encode())),
               ("id_list=1301.7077", (200, (feed % ("1301.7077", "Slicing the Sierpiński gasket", "2013",
                                                   "".join(name % n for n in ("Balázs Bárány", "Andrew Ferguson", "Károly Simon")))).encode())),
               ("zbmath.org", (200, json.dumps({"result": [{
                   "identifier": "0729.68057", "title": {"title": "Aperiodicity in one-dimensional cellular automata"}, "year": "1990",
                   "document_type": {"code": "j"}, "contributors": {"authors": [{"name": "Jen, Erica"}]},
                   "source": {"series": [{"title": "Physica D"}]},
                   "links": [{"type": "doi", "identifier": "10.1016/0167-2789(90)90169-P"}]}]}).encode()))]

        def fake(url, headers):
            calls.append((url, headers))
            return next((ans for part, ans in net if part in url), (0, b"nothing answers"))

        FETCH = fake
        os.environ.pop("LIBRARY_MAILTO", None)
        before = set(cfg.cards.glob("*.md"))
        p = run(["resolve", "Kari, J. (1990). Reversibility of 2D cellular automata is undecidable. *Physica D* 45, 379–385. "
                            "doi:10.1016/0167-2789(90)90195-u.", "--register"])
        k = p["records"][0] if p["records"] else {}
        expect("an entry carrying a DOI is resolved at it and the tool types the card",
               p["created"] == ["kari1990"] and k["authors"] == ["Kari, J."] and k["kind"] == "article" and k["year"] == 1990
               and k["metadata"] == {"from": "doi", "on": today, "typed": None} and k["verified"] == {"on": today, "by": "doi"})
        expect("one call, no search made once a candidate has passed, no address sent with no setup",
               len(calls) == 1 and "csl+json" in calls[0][1]["Accept"] and "mailto" not in calls[0][1]["User-Agent"])
        calls.clear()
        p = run(["resolve", "Nobody, A. (2001). An unfindable work on nothing. Journal of Nothing 1.", "--register"], ok=False)
        expect("planted: a wrong-paper candidate at every interface → nothing written",
               set(cfg.cards.glob("*.md")) - before == {cfg.cards / "kari1990.md"} and sum("FAIL" in ln for ln in p["lines"]) == 2
               and ["crossref" in calls[0][0], "openalex" in calls[1][0]] == [True, True])
        jen = "Jen, E. (1990). Aperiodicity in one-dimensional cellular automata. Physica D 45, 3–18."
        p = run(["resolve", jen, "--doi", "10.1016/0167-2789(90)90195-u", "--pick", "1", "--register"], ok=False)
        expect("planted: a DOI that resolves to another work → refused, the candidate printed beside the entry",
               not p["created"] and any("needs --override" in pr["msg"] for pr in p["problems"]))
        nobody = "Nobody, A. (2001). An unfindable work on nothing. Journal of Nothing 1."
        run(["resolve", nobody, "--override", "a damaged record", "--register"], ok=False)  # --override takes --pick
        p = run(["resolve", nobody, "--pick", "1", "--override", "a damaged record", "--register", "--key", "nobody2001x"])
        ov = parse(cfg.cards / "nobody2001x.md")
        expect("an override registers the candidate with the reason in its notes and no verify stamp",
               p["created"] == ["nobody2001x"] and ov["verified"] is None and "a damaged record" in ov.body)
        (cfg.cards / "nobody2001x.md").unlink()
        calls.clear()
        p = run(["resolve", "Brummitt, C.D. & Rowland, E. (2012). Boundary growth in one-dimensional cellular automata. "
                            "*Complex Systems* 21, 85–116.", "--register", "--venue", "Complex Systems 21"])
        k = p["records"][0] if p["records"] else {}
        expect("a free-text entry: the second candidate passes, the first is printed as failing, the next interface is not asked",
               p["created"] == ["brummitt2012"] and k["authors"] == ["Brummitt, C.D.", "Rowland, E."] and len(calls) == 1
               and k["doi"] == "10.25088/ComplexSystems.21.2.85" and "1. FAIL" in "\n".join(p["lines"]))
        expect("a field typed by the hand is kept and marked, the difference printed",
               k.get("venue") == "Complex Systems 21" and k["metadata"]["typed"] == "venue"
               and any("venue is kept as typed" in ln for ln in p["lines"]))
        p = run(["resolve", "Bárány, B., Ferguson, A. & Simon, K. (2012). Slicing the Sierpiński gasket. *Nonlinearity* 25, "
                            "1753–1770; arXiv:1301.7077.", "--register"])
        k = p["records"][0] if p["records"] else {}
        expect("a preprint and its published version are one card carrying both identifiers",
               p["created"] == ["barany2012"] and k["doi"] == "10.1088/0951-7715/25/6/1753" and k["arxiv"] == "1301.7077"
               and k["metadata"]["from"] == "crossref" and k["year"] == 2012)
        p = run(["resolve", "Aaronson, S. (2011). Why philosophers should care about computational complexity. arXiv:1108.1791.",
                 "--register", "--seed"])
        k = p["records"][0] if p["records"] else {}
        expect("an arXiv identifier is resolved at arXiv; a seeded card is ungraded",
               p["created"] == ["aaronson2011"] and k["kind"] == "preprint" and k["authors"] == ["Aaronson, S."]
               and k["title"] == "Why Philosophers Should Care About Computational Complexity" and k["read"]["grade"] == "ungraded")
        run(["resolve", "Kari, J. (1990). Reversibility of 2D cellular automata is undecidable. doi:10.1016/0167-2789(90)90195-u.",
             "--register"], ok=False)  # the DOI is a card already
        p = run(["resolve", "Ceccherini-Silberstein, T. & Coornaert, M. (2010). *Cellular Automata and Groups.* Springer.", "--register"], ok=False)
        expect("planted: a chapter by the same authors whose short title stands inside the book's → fails the check",
               not p["created"] and "1. FAIL" in "\n".join(p["lines"]))
        p = run(["resolve", "Turing, A. M. (1939). *Systems of logic based on ordinals & more*. Proc. London Math. Soc. s2-45(1), 161–228."])
        expect("a resolver's markup is read out of a title before it is compared or written",
               any("Systems of Logic Based on Ordinals\u2020 & more" in ln and "PASS" in ln for ln in p["lines"]))
        p = run(["resolve", jen, "--at", "zbmath"])
        expect("an optional interface is asked only by name", "zbmath:0729.68057" in "\n".join(p["lines"]) and "1. PASS" in "\n".join(p["lines"]))
        run(["resolve", jen, "--at", "nowhere"], ok=False)
        p = run(["resolve", "Nipkow, T. & Brinkop, H. (2019). Amortized complexity verified. *Journal of Automated Reasoning* 62(3).",
                 "--doi", "10.9/nipkow", "--register"])
        expect("a record's print year is one of its years: the entry's is the one written, and verify does not call it a difference",
               p["records"] and p["records"][0]["year"] == 2019 and any("the entry's 2019 is written" in ln for ln in p["lines"]))
        p = run(["verify", "nipkow2019"])
        expect("verify accepts either year of the record", not any("year differs" in ln for ln in p["lines"]))
        os.environ["LIBRARY_MAILTO"] = "someone@example.org"
        calls.clear()
        p = run(["resolve", "Nobody, A. (2001). An unfindable work on nothing."], ok=False)
        expect("a contact address is sent only when the environment sets one",
               "mailto=someone%40example.org" in calls[0][0] and "mailto:someone@example.org" in calls[0][1]["User-Agent"]
               and "a contact address" in p["lines"][0])
        del os.environ["LIBRARY_MAILTO"]
        run(["register", "Abschätzung der asymptotischen Dichte von Summenmengen", "--kind", "article", "--author", "Kneser, M.",
             "--year", "1953", "--doi", "10.9/kneser"])
        p = run(["verify", "kneser1953"])
        c = parse(cfg.cards / "kneser1953.md")
        expect("planted: a resolver's damaged title → the hand-typed title is left unwritten, the difference printed, the card stamped",
               c["title"] == "Abschätzung der asymptotischen Dichte von Summenmengen" and c["verified"] == {"on": today, "by": "doi"}
               and any("title differs and is left as typed" in ln for ln in p["lines"]))
        (cfg.cards / "kneser1953.md").rename(root / "kneser-kept.md")
        p = run(["resolve", "Kneser, M. (1953). Abschätzung der asymptotischen Dichte von Summenmengen. *Math. Z.* 58, 459–484.",
                 "--doi", "10.9/kneser", "--register", "--key", "kneser-tool"])
        expect("planted: a record's damaged title on a card the tool types → the entry's title is written, and marked",
               p["records"] and p["records"][0]["title"] == "Abschätzung der asymptotischen Dichte von Summenmengen"
               and p["records"][0]["metadata"]["typed"] == "title")
        p = run(["type", "kneser-tool", "--author", "Kneser, Martin"])
        expect("type corrects a field over the resolver's and marks it", p["records"][0]["authors"] == ["Kneser, Martin"]
               and p["records"][0]["metadata"]["typed"] == "title, authors")
        run(["type", "kneser-tool", "--author", "Kneser, Martin"], ok=False)
        p = run(["type", "kneser-tool", "--kind", "preprint"])
        expect("type corrects the kind and marks it", p["records"][0]["kind"] == "preprint"
               and p["records"][0]["metadata"]["typed"] == "title, authors, kind")
        run(["type", "kneser-tool", "--kind", "preprint"], ok=False)  # nothing differs
        p = run(["type", "kneser-tool", "--kind", "novel"], ok=False)
        expect("a kind outside the library's is refused as a registration refuses it",
               any("not in" in pr["msg"] for pr in p["problems"]) and parse(cfg.cards / "kneser-tool.md")["kind"] == "preprint")
        p = run(["type", "kneser-tool", "--kind", "report"], ok=False)
        expect("an internal kind is refused on a card that names no file",
               any("names the project's file it stands for" in pr["msg"] for pr in p["problems"]))
        expect("a field that is no identifier leaves the stamp", parse(cfg.cards / "kneser-tool.md")["verified"] is not None)
        p = run(["type", "kneser-tool", "--doi", "https://doi.org/10.9/Kneser2"])
        c = parse(cfg.cards / "kneser-tool.md")
        expect("a DOI is corrected in its normalized form, marked, and the stamp of the one before is cleared",
               c["doi"] == "10.9/Kneser2" and c["verified"] is None and c["metadata"]["typed"] == "title, authors, kind, doi"
               and any("verified cleared" in ln and "library verify kneser-tool" in ln for ln in p.get("lines", [])))
        p = run(["type", "kneser-tool", "--doi", "10.1/X"], ok=False)
        expect("a DOI another card holds is refused, compared without case",
               any("doi 10.1/X is already jen1990" in pr["msg"] for pr in p["problems"]) and parse(cfg.cards / "kneser-tool.md")["doi"] == "10.9/Kneser2")
        run(["type", "kneser-tool"], ok=False)  # a call that changes nothing
        p = run(["resolve", "Reporter, A. (2004). A technical report on bounds. Lab Series.", "--doi", "10.9/rep", "--register"], ok=False)
        expect("a resolver's type report is refused, the kind being internal here",
               not p["created"] and any("the resolver names the kind report, which is internal here" in pr["msg"] for pr in p["problems"]))
        p = run(["resolve", "Reporter, A. (2004). A technical report on bounds. Lab Series.", "--doi", "10.9/rep", "--register", "--kind", "article"])
        expect("the same answer registers with the work's kind given", p["created"] == ["reporter2004"] and p["records"][0]["kind"] == "article")
        (cfg.cards / "reporter2004.md").unlink()
        (cfg.cards / "kneser-tool.md").unlink()
        (root / "kneser-kept.md").rename(cfg.cards / "kneser1953.md")
        p = run(["verify", "kneser1953", "--take", "venue"])
        expect("verify writes a field only where it is told to", parse(cfg.cards / "kneser1953.md")["venue"] == "Mathematische Zeitschrift")
        run(["register", "Aperiodicity in one-dimensional cellular automata", "--kind", "article", "--author", "Jen, E.",
             "--year", "1990", "--doi", "10.1016/0167-2789(90)90195-U", "--key", "jenwrong"], ok=False)  # that DOI is kari1990's
        (cfg.cards / "kari1990.md").unlink()
        run(["register", "Aperiodicity in one-dimensional cellular automata", "--kind", "article", "--author", "Jen, E.",
             "--year", "1990", "--doi", "10.1016/0167-2789(90)90195-u", "--key", "jenwrong"])
        p = run(["verify", "jenwrong"], ok=False)
        expect("planted: a card whose DOI resolves to another title → verify fails and stamps nothing",
               parse(cfg.cards / "jenwrong.md")["verified"] is None and any("answers another work" in ln for ln in p["lines"]))
        run(["register", "A work whose DOI is gone", "--kind", "article", "--author", "Gone, A.", "--year", "2000", "--doi", "10.9/gone"])
        run(["verify", "gone2000"], ok=False)
        run(["verify", "jen1990b"], ok=False)  # no identifier to ask at
        expect("a card no resolver answered for is not stamped", parse(cfg.cards / "gone2000.md")["verified"] is None)
        p = run(["check"])
        cov = p["coverage"]
        expect("the check counts the cards by where their fields came from and by verify stamp, and asks no resolver",
               not p["problems"] and cov["from_resolver"] == 4 and cov["from_hand"] == 7 and cov["verified"] == 5
               and cov["verified_oldest"] == today)
        plant("a verify stamp that names no resolver", "L2", lambda: edit("kneser1953", lambda fm: fm.update(verified={"on": today, "by": None})))
        expect("a title is guessed only from an entry written in the usual form",
               guess_title("Jen, E. (1990). Aperiodicity in one-dimensional cellular automata. *Physica D* 45.") ==
               "Aperiodicity in one-dimensional cellular automata" and guess_title("some words with no year") is None
               and guess_title("Chalmers, D.J. (1996). Does a rock implement every automaton? *Synthese* 108.") ==
               "Does a rock implement every automaton?"
               and guess_title("Bauer, A. (2024). *Partial combinatory algebras* (Lean 4 development), `a/b`.") == "Partial combinatory algebras")
        expect("names take the card's form", name_of(*split_name("Ludwig van Beethoven")) == "van Beethoven, L."
               and name_of("Bárány", "Balázs") == "Bárány, B." and name_of("Serre", "Jean-Pierre") == "Serre, J.-P.")
        # kept copies, online: a fetch by the card's identifiers, the restore of an emptied store
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for name, body in (("main.tex", "\\documentclass{article}\\begin{document}Slices of the gasket.\n"
                                            "\\section{Rational slopes}\\input{defs}\n\\end{document}"),
                               ("defs.tex", "A slice through a corner. % not for print\n")):
                info, raw = tarfile.TarInfo(name), body.encode()
                info.size = len(raw)
                tar.addfile(info, io.BytesIO(raw))
        src, pdf = buf.getvalue(), b"%PDF\nreversibility\fundecidable in two dimensions\f"
        net[:0] = [("export.arxiv.org/api/query?id_list=1301.7077", (200, b"<feed><entry><id>http://arxiv.org/abs/1301.7077v3</id></entry></feed>")),
                   ("arxiv.org/e-print/1301.7077v3", (200, src)), ("example.org/kari.pdf", (200, pdf)),
                   ("example.org/landing", (200, b"<!DOCTYPE html><html>a landing page</html>"))]
        p = run(["fetch", "barany2012"])
        cp = p["records"][0]["copy"] if p["records"] else {}
        expect("an arXiv work is fetched as its TeX source at its latest version, with hash, date, version and part count",
               cp.get("from") == "https://arxiv.org/e-print/1301.7077v3" and cp["version"] == "v3" and cp["pages"] == 2
               and cp["sha256"] == hashlib.sha256(src).hexdigest() and cp["fetched"] == today and cp["path"].endswith("barany2012/copy.gz"))
        rc, pl = dispatch(cfg, ["find", "--text", "corner"], today=today, as_json=True, quiet=True)
        rc, no = dispatch(cfg, ["find", "--text", "print"], today=today, as_json=True, quiet=True)
        expect("an input file's text is searched inside its section, a comment is not kept",
               [(h["key"], h["unit"], h["label"]) for h in pl["hits"]] == [("barany2012", 2, "§1 Rational slopes")] and not no["hits"])
        run(["register", "A work known by its address", "--kind", "article", "--key", "addressed"])
        run(["fetch", "addressed"], ok=False)
        p = run(["fetch", "addressed", "--url", "https://example.org/landing"], ok=False)
        expect("planted: an address answering a page → nothing kept",
               any("a page, not a file" in ln for ln in p["lines"]) and parse(cfg.cards / "addressed.md")["copy"] is None)
        p = run(["fetch", "addressed", "--url", "https://example.org/kari.pdf"])
        expect("a given address is fetched and recorded as where the copy came from",
               p["records"] and p["records"][0]["copy"]["from"] == "https://example.org/kari.pdf" and p["records"][0]["copy"]["pages"] == 2)
        for k in ("barany2012", "addressed", s2):
            shutil.rmtree(cfg.store / k)
        p = run(["restore"])
        expect("restore rebuilds an emptied store for the fetchable copies, checks their hashes and names the rest",
               (cfg.store / "barany2012" / "copy.gz").read_bytes() == src and (cfg.store / "addressed" / "copy.pdf").read_bytes() == pdf
               and (cfg.store / "addressed" / "text" / "0002.txt").read_text() == "undecidable in two dimensions"
               and sorted(ln.split(":")[0] for ln in p["lines"] if "NEEDS A BACKUP" in ln) == sorted([s1, s2]))
        shutil.rmtree(cfg.store / "addressed")
        net.insert(0, ("example.org/kari.pdf", (200, b"%PDF\nanother printing\f")))
        p = run(["restore", "addressed"], ok=False)
        expect("planted: an address that now answers other bytes → nothing written",
               not (cfg.store / "addressed" / "copy.pdf").exists() and any("other bytes" in ln for ln in p["lines"]))

        # the watch: what is new since it last looked, with no clock kept
        oa = lambda *works: json.dumps({"meta": {"count": len(works)}, "results": [
            {"id": f"https://openalex.org/{i}", "doi": d and f"https://doi.org/{d}", "title": t, "publication_date": on,
             "authorships": [{"author": {"display_name": who}}]} for i, d, t, on, who in works]}).encode()
        fresh, old, carded = (("W222", "10.9/new", "A new slice of the gasket", "2026-05-01", "Ada Newcomer"),
                              ("W223", "10.9/old", "An old slice", "2019-01-01", "Otto Elder"),
                              ("W224", "10.25088/ComplexSystems.21.2.85", "Boundary growth", "2026-02-02", "Charles Brummitt"))
        net[:0] = [("works/doi:10.1088", (200, b'{"id": "https://openalex.org/W111"}')),
                   ("filter=cites%3AW111", (200, oa(fresh, old, carded))),
                   ("works/W111?", (200, b'{"related_works": ["https://openalex.org/W222", "https://openalex.org/W333"]}')),
                   ("filter=openalex%3AW222%7CW333", (200, oa(fresh, ("W333", "10.9/rel", "A related classic", "2001-01-01", "Rhea Lated")))),
                   ("opencitations.net/index/v2/citations/doi:10.25088", (200, json.dumps([
                       {"citing": "omid:br/1 doi:10.9/oc", "creation": "2026-06"}, {"citing": "omid:br/2", "creation": "2026"}]).encode())),
                   ("doi.org/10.9/oc", (200, csl(type="journal-article", title="Growth, cited", author=[{"given": "Cy", "family": "Ting"}],
                                                 issued={"date-parts": [[2026, 6]]}))),
                   ("search_query=", (200, b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2601.00001v1</id>'
                                           b'<title>Automata in a prover</title><published>2026-01-05T00:00:00Z</published>'
                                           b'<author><name>Pat Prover</name></author></entry><entry><id>http://arxiv.org/abs/1108.1791v3</id>'
                                           b'<title>Why philosophers</title><published>2011-08-08T00:00:00Z</published></entry></feed>')),
                   ("api.github.com/search/repositories", (200, json.dumps({"items": [
                       {"full_name": "Someone/ca-lean", "description": "Cellular automata in Lean", "created_at": "2026-03-01T10:00:00Z"},
                       {"full_name": "old/repo", "description": None, "created_at": "2020-01-01T00:00:00Z"}]}).encode()))]
        run(["watch", "--add", "citing-barany", "--citing", "barany2012", "--since", "2026-01-01", "--why", "the slices"])
        run(["watch", "--add", "citing-barany", "--citing", "barany2012"], ok=False)
        run(["watch", "--add", "nameless", "--citing", "addressed"], ok=False)
        run(["watch", "--add", "two-kinds", "--citing", "barany2012", "--arxiv", "all:x"], ok=False)
        p = run(["watch"])
        _, cands = load_watch(cfg)
        expect("planted: an unseen identifier is proposed once; a work dated before the watch and a work that is a card are not",
               [c["ids"] for c in cands] == [["doi:10.9/new", "openalex:W222"]] and cands[0]["authors"] == "Newcomer"
               and sum(ln.startswith("new: ") for ln in p["lines"]) == 1 and any("1 dated before 2026-01-01" in ln and "1 already a card" in ln for ln in p["lines"]))
        held = (cfg.watch_file.read_bytes(), cfg.cand_file.read_bytes(), cfg.watch_file.stat().st_mtime_ns)
        p = run(["watch"])
        expect("a second run right after the first reports nothing new and writes no file",
               not any(ln.startswith("new: ") for ln in p["lines"]) and any("0 new" in ln for ln in p["lines"])
               and held == (cfg.watch_file.read_bytes(), cfg.cand_file.read_bytes(), cfg.watch_file.stat().st_mtime_ns)
               and "since" in load_watch(cfg)[0][0] and not set(load_watch(cfg)[0][0]) & {"checked", "last", "every", "due"})
        run(["candidates", "--exclude", "doi:10.9/new"], ok=False)
        run(["candidates", "--exclude", "doi:10.9/new", "--reason", "about another gasket"])
        run(["watch", "--add", "related-barany", "--related", "barany2012"])
        p = run(["watch", "related-barany"])
        _, cands = load_watch(cfg)
        expect("planted: a candidate set aside is proposed by no other watch, and keeps its reason",
               [(c["ids"][0], c["state"]) for c in cands] == [("doi:10.9/new", "excluded"), ("doi:10.9/rel", "proposed")]
               and "about another gasket" in cands[0]["reason"] and any("1 already a card or a candidate" in ln for ln in p["lines"]))
        run(["watch", "--add", "citing-brummitt", "--citing", "brummitt2012", "--since", "2026-01-01"])
        p = run(["watch", "citing-brummitt"])
        got = [c for c in load_watch(cfg)[1] if c["watch"] == "citing-brummitt"]
        expect("where OpenAlex does not answer the OpenCitations index is asked, and a work it names by identifier alone gets its title where the identifier lives",
               [(c["ids"], c["title"], c["authors"]) for c in got] == [(["doi:10.9/oc"], "Growth, cited", "Ting")]
               and "OpenCitations" in got[0]["why"])
        run(["watch", "--add", "provers", "--arxiv", "all:automata AND all:prover", "--since", "2026-01-01"])
        run(["watch", "--add", "lean-ca", "--github", "cellular automata language:Lean", "--since", "2026-01-01"])
        p = run(["watch", "provers", "lean-ca"])
        got = [c["ids"][0] for c in load_watch(cfg)[1] if c["watch"] in ("provers", "lean-ca")]
        expect("a saved query proposes the new arXiv entry and the new repository, not the carded work nor the old repository",
               got == ["arxiv:2601.00001", "github:someone/ca-lean"])
        run(["register", "ca-lean", "--kind", "repository", "--url", "https://github.com/Someone/ca-lean", "--key", "someone-ca-lean"])
        expect("a candidate registered as a card leaves the list",
               "github:someone/ca-lean" not in [c["ids"][0] for c in load_watch(cfg)[1]])
        run(["watch", "--add", "silent", "--citing", "aaronson2011"])
        before_seen = [w.get("seen") for w in load_watch(cfg)[0]]
        p = run(["watch", "silent"], ok=False)
        expect("an interface that does not answer is said so, and nothing is recorded as seen",
               any("silent: no look" in ln for ln in p["lines"]) and [w.get("seen") for w in load_watch(cfg)[0]] == before_seen)
        rc, pl = dispatch(cfg, ["watch", "--list"], today=today, as_json=True, quiet=True)
        expect("the watches are listed with what each has seen, a watch never run said so",
               any("silent" in ln and "never run" in ln for ln in pl["lines"]) and any("citing-barany" in ln and "6 seen" in ln for ln in pl["lines"]))
        run(["watch", "--drop", "silent"])
        cards, broken = load_all(cfg)
        problems, cov = validate(cfg, cards, broken, today)
        expect("the check counts the watches and the candidates and asks no interface",
               not [pr for pr in problems if pr["code"] == "L14"] and cov["watches"] == 5 and cov["candidates"] == 3 and cov["candidates_excluded"] == 1)
        kept_files = (cfg.watch_file.read_text(), cfg.cand_file.read_text())
        cfg.watch_file.write_text(kept_files[0].replace('card = "brummitt2012"', 'card = "nobody1900"'))
        expect("planted: a watch on a card that is not there → L14", any(pr["code"] == "L14" for pr in validate(cfg, cards, broken, today)[0]))
        cfg.watch_file.write_text(kept_files[0])
        cfg.cand_file.write_text(re.sub(r'reason = .*\n', "", kept_files[1]))
        expect("planted: a candidate set aside with no reason → L14", any(pr["code"] == "L14" for pr in validate(cfg, cards, broken, today)[0]))
        cfg.cand_file.write_text(kept_files[1])
        FETCH = lambda url, headers: (0, b"no route to the host")
        rc, _ = dispatch(cfg, ["resolve", "Nobody, N. (1900). Nothing.", "--arxiv", "1706.03762"], today=today, as_json=True, quiet=True)
        expect("an online command nothing answered exits 2, could not run", rc == 2)
        FETCH = real

        # a document's author-year citations against its own reference entries, offline
        rc, _ = dispatch(cfg, ["citecheck"], today=today, as_json=True, quiet=True)
        expect("citecheck with no document given and none bound could not run: exit 2", rc == 2)
        rc, _ = dispatch(cfg, ["citecheck", str(root / "absent.md")], today=today, as_json=True, quiet=True)
        expect("citecheck on a file that is not there could not run: exit 2", rc == 2)
        cite = root / "cite.md"
        text = ("# A paper\n\nJen (1990) proves it, as Brummitt and Rowland (2012) and van der Waals (1873) note.\n"
                "The bound is known (Kneser, 1953; see also Jen, 1990a, b, p. 4), and Smith et al.'s (2001) result is here.\n"
                "In 2020 it was revisited (March 2021) by everybody (In 2019), and `Code (1999)` is not read.\n"
                "It was shown at a venue (NeurIPS 2019) in a quarter (Q3 2021), and counted by a body (OECD, 2019).\n\n"
                "````text\n```\nFenced (1999) is not read, a shorter run closing no fence.\n````\n\n## References\n\n"
                "Jen, E. (1990). Aperiodicity in cellular automata. *Physica D* 45.\n\nJen, E. (1990a). A second paper. *Physica D* 46.\n\n"
                "Jen, E. (1990b). A third paper. *Physica D* 47.\n\n"
                "- Brummitt & Rowland (2012). Boundary growth. *Complex Systems* 21.\n\n"
                "van der Waals, J. D. (1873). On the continuity. Thesis.\n\nKneser, M. (1953). Abschätzung. *Math. Z.* 58.\n\n"
                "Smith, A., Jones, B., & Lee, C. (2001). A result. *J.* 1.\n\nOECD (2019). *Counting the counts*. OECD.\n\n"
                "## Appendix\n\nNothing here.\n")
        cite.write_text(text)
        p = run(["citecheck", str(cite)])
        expect("citecheck passes a text whose every author-year citation has its entry and every entry a citation, in the forms it reads: "
               "a letter continuing a year, a body's name in capitals that an entry bears, no venue or quarter, and nothing inside a "
               "fence a shorter run does not close",
               p["coverage"] == {"documents": 1, "citations": 8, "entries": 8})
        cite.write_text(text.replace("Nothing here.", "Nobody (2005) is cited, Garcia-MacDonald (2003) too, and Rowland (2012), "
                                     "the second author.")
                        .replace("Jen, E. (1990a). A second paper.", "Jen, E. (1990c). A second paper.")
                        + "\n## References\n\n1. Numbered, N. (2000). Not read as an entry.\n")
        p = run(["citecheck", str(cite)], ok=False)
        expect("planted: a citation no entry answers, a hyphenated surname's among them, one of the second author of an entry "
               "written with no comma, an entry its text never cites, a line written like an entry and not read as one",
               [(pr["path"], pr["msg"][:12]) for pr in p["problems"]] == [("cite.md:4", "Jen, 1990a, "), ("cite.md:17", "the entry Je"),
                                                                       ("cite.md:33", "Nobody (2005"), ("cite.md:33", "Garcia-MacDo"),
                                                                       ("cite.md:33", "Rowland (201"), ("cite.md:37", "a line writt")])
        cite.unlink()

        # the tie between a document's reference entries and the cards, offline
        (root / "library.toml").write_text(SELFTEST_TOML + '[entries]\ndocuments = ["papers/*.md"]\n')
        cfg = Config(root)
        (root / "papers").mkdir()
        doc = root / "papers" / "alpha.md"
        head = "# Alpha\n\nBody citing Kneser (1953).\n\n## References\n\nA line that is no entry.\n\n"
        good = ("Kneser, M. (1953). Abschätzung der asymptotischen Dichte von Summenmengen. *Math. Z.* 58, 459–484. (Read at the primary.)\n\n"
                "- Brummitt, C.D. & Rowland, E. (2012). Boundary growth in one-dimensional cellular automata. *Complex Systems* 21. — Read in full.\n\n"
                "van Aaronson, S. (2011). Not an entry of this library.\n")
        doc.write_text(head + good.replace("van Aaronson, S. (2011). Not an entry of this library.\n", "") + "\n## Appendix\n\nJen, E. (1990). Outside the section.\n")
        rc, pl = dispatch(cfg, ["entries"], today=today, as_json=True, quiet=True)
        expect("the entries of a document are read under its heading alone, a list marker and an annotation set aside, each tied to its card",
               [(e["keys"], e["annotation"][:4]) for e in pl["entries"]] == [(["kneser1953"], "(Rea"), (["brummitt2012"], "Read")])
        rc, pl = dispatch(cfg, ["cited", "kneser1953"], today=today, as_json=True, quiet=True)
        expect("cited names the entry tied to the card", [s["path"] for s in pl["sites"]] == ["papers/alpha.md"])
        claimed = head.replace("Body citing Kneser (1953).", "Body citing Kneser (1953).\nWe prove the density bound of Kneser (1953) on the line.\n"
                               "This resolves a question of Brummitt & Rowland (2012).\nKneser (1953) is named here and nothing is claimed.")
        doc.write_text(claimed + good.replace("van Aaronson, S. (2011). Not an entry of this library.\n", "") + "\n## Appendix\n\nJen, E. (1990). Outside the section.\n")
        run(["read", "kneser1953", "--grade", "full"])
        run(["extract", "kneser1953", "density", "--at", "Satz 1", "--says", "It bounds the density of a sum set from below."])
        rc, pl = dispatch(cfg, ["claims"], today=today, as_json=True, quiet=True)
        expect("planted: a claim-shaped sentence naming a work whose card carries no extract is reported as uncovered, a covered one with its extract, a bare mention not at all",
               [(c["key"], c["extracts"], c["line"]) for c in pl["claims"]] == [("kneser1953", ["density"], 4), ("brummitt2012", [], 5)]
               and pl["uncovered"] == 1)
        doc.write_text(head + good.replace("van Aaronson, S. (2011). Not an entry of this library.\n", "") + "\n## Appendix\n\nJen, E. (1990). Outside the section.\n")
        run(["read", "kneser1953", "--grade", "parts", "--what", "the statement", "--undated"], ok=False)  # not seeded
        run(["read", "aaronson2011", "--grade", "full", "--undated"])
        run(["read", "kneser1953", "--grade", "full"])
        run(["read", "brummitt2012", "--grade", "full"])
        p = run(["check"])
        expect("check green with every entry tied; the coverage counts the entries and the tied cards by grade",
               not p["problems"] and p["coverage"]["entries"] == 2 and p["coverage"]["tied_cards"] == 2
               and p["coverage"]["tied_grades"] == {"full": 2} and p["coverage"]["untied_cards"] >= 1)

        def doc_plant(name, code, text, also=None):
            keep = doc.read_text()
            doc.write_text(text)
            plant(name, code, also or (lambda: None))
            doc.write_text(keep)

        # internal documents: a card naming a tracked file, read by section, cited by no bound document
        (root / "library.toml").write_text(SELFTEST_TOML + '[entries]\ndocuments = ["papers/*.md"]\n[internal]\ndirectories = ["reports"]\n')
        cfg = Config(root)
        (root / "reports").mkdir()
        rpt = root / "reports" / "A Survey 2026.md"
        rpt.write_text("# A survey of slices\n\nIt opens here.\n\n## Findings\n\nNobody prices the decoder, the survey finds.\n\n## Sources\n\nMany.\n")
        expect("planted: a document of the project with no card → L17",
               any(pr["code"] == "L17" and pr["path"] == "reports/A Survey 2026.md" for pr in validate(cfg, *load_all(cfg), today)[0]))
        run(["register", "A survey of slices", "--kind", "article", "--file", "reports/A Survey 2026.md"], ok=False)
        run(["register", "A survey with no file", "--kind", "report"], ok=False)
        run(["register", "A survey of slices", "--kind", "report", "--file", "reports/A Survey 2026.md", "--author", "Surveyor, A.",
             "--year", "2026", "--key", "report-survey", "--read", "full"])
        run(["register", "The same survey again", "--kind", "report", "--file", "reports/A Survey 2026.md", "--key", "report-twice"], ok=False)
        p = run(["type", "report-survey", "--kind", "article"], ok=False)
        expect("a non-internal kind is refused on a card that names a file",
               any("is of an internal kind" in pr["msg"] for pr in p["problems"]) and parse(cfg.cards / "report-survey.md")["kind"] == "report")
        p = run(["type", "report-survey", "--kind", "document"])
        expect("an internal kind is taken on a card that names a file", p["records"][0]["kind"] == "document")
        # an internal document's key is its file's stem: a project's reports share an author and carry no year
        (root / "reports" / "cycles").mkdir()
        for f in ("review-1.md", "review-2.md", "cycles/review-1.md"):
            (root / "reports" / f).write_text("# A review\n\nIt reviews.\n")
        keys = [run(["register", f"Review of the kit, cycle {n}", "--kind", "report", "--file", f"reports/{f}", *who])["created"][0]
                for n, f, who in ((1, "review-1.md", ["--author", "Doe, J.", "--year", "2026"]), (2, "review-2.md", ["--author", "Doe, J."]),
                                  (3, "cycles/review-1.md", []))]
        expect("planted: an internal document's key is its file's stem, with or without an author, with no year though it has one, a letter added on a clash",
               keys == ["review-1", "review-2", "review-1b"])
        for k in keys:
            (cfg.cards / f"{k}.md").unlink()
        shutil.rmtree(root / "reports" / "cycles")
        for f in ("review-1.md", "review-2.md"):
            (root / "reports" / f).unlink()
        rc, pl = dispatch(cfg, ["page", "report-survey"], today=today, as_json=True, quiet=True)
        expect("an internal document is read from its tracked file, by section",
               [u["label"] for u in pl["units"]] == ["A survey of slices", "Findings", "Sources"])
        rc, pl = dispatch(cfg, ["find", "--text", "decoder", "prices"], today=today, as_json=True, quiet=True)
        expect("its text is searched with the kept copies", [(h["key"], h["label"]) for h in pl["hits"]] == [("report-survey", "Findings")])
        run(["extract", "report-survey", "decoder", "--at", "Findings", "--quote", "Nobody prices the decoder", "--rule", "A lead, never a source."])
        run(["extract", "report-survey", "absent", "--at", "Findings", "--quote", "Everybody prices the decoder"])
        problems, cov = validate(cfg, *load_all(cfg), today)
        expect("an extract on an internal document is anchored in its file, and a quotation the file lacks → L15",
               [pr["code"] for pr in problems] == ["L15"] and cov["internal"] == 1)
        run(["extract", "report-survey", "absent", "--at", "Findings", "--says", "It finds nobody does.", "--replace"])
        run(["fetch", "report-survey"], ok=False)
        run(["keep", "report-survey", str(rpt)], ok=False)
        doc_plant("a reference entry naming an internal document", "L12",
                  head + good + "\nSurveyor, A. (2026). A survey of slices. An internal report.\n")
        saved_rpt = rpt.read_text()
        rpt.unlink()
        expect("planted: a card whose file is gone → L17", any(pr["code"] == "L17" and "not in the tree" in pr["msg"] for pr in validate(cfg, *load_all(cfg), today)[0]))
        rpt.write_text(saved_rpt)
        doc_plant("a reference entry with no card", "L12", head + good)
        keep_doc = doc.read_text()
        doc.write_text(keep_doc.replace("Kneser, M. (1953).", "Kneser, M. (1953a).", 1))
        expect("a year with a letter suffix (1953a) ties to the card of 1953",
               not [pr for pr in validate(cfg, *load_all(cfg), today)[0] if pr["code"] == "L12"])
        doc.write_text(keep_doc.replace("Kneser, M. (1953).", "Kneser, M. (ed.) (1953).", 1))
        expect("an editor's mark before the year still reads as an entry, and ties",
               [e["entry"] for e in reference_entries(cfg) if "(ed.)" in e["entry"]]
               and not [pr for pr in validate(cfg, *load_all(cfg), today)[0] if pr["code"] == "L12"])
        doc.write_text(keep_doc.replace("Kneser, M. (1953).", "**Kneser, M.** (1953, June 2).", 1))
        expect("bold authors and a year with a day read as an entry, and tie",
               [e["authors"] for e in reference_entries(cfg) if "June" in e["entry"]] == ["Kneser, M."]
               and not [pr for pr in validate(cfg, *load_all(cfg), today)[0] if pr["code"] == "L12"])
        doc.write_text(keep_doc.replace("Kneser, M. (1953).", "1. Kneser, M. (1953).", 1))
        expect("a line under the heading written like an entry and not read as one → L12",
               [(pr["code"], "not read as an entry" in pr["msg"]) for pr in validate(cfg, *load_all(cfg), today)[0]] == [("L12", True)])
        doc.write_text(keep_doc.replace("Kneser, M. (1953).", "- Kneser, M. 1953.", 1))
        expect("a list item under the heading that does not parse → L12",
               [(pr["code"], "not read as an entry" in pr["msg"]) for pr in validate(cfg, *load_all(cfg), today)[0]] == [("L12", True)])
        doc.write_text(keep_doc.replace("Kneser, M. (1953).", "Kneser, M. 1953.", 1))
        expect("a line opening with a surname and an initial, its year not in parentheses → L12",
               [(pr["code"], "not read as an entry" in pr["msg"]) for pr in validate(cfg, *load_all(cfg), today)[0]] == [("L12", True)])
        doc.write_text(keep_doc.replace("\n## Appendix", "\nTools cited by repository rather than author-year: `org/audit` (2026; an audit tool), "
                                        "`org/replay` (2025).\n\nTools cited by repository: `org/replay` (2025).\n\nThe entries below follow APA; a work republished later, "
                                        "as Hilbert (1899) was, gives its first year.\n\nde Bruijn, N. G. & van Lint, J. H. (1953; reprinted). "
                                        "Names before the year.\n\n## Appendix", 1))
        expect("prose under the heading passes, a year in parentheses late or well-formed; names before a year that does not parse → L12",
               [(pr["code"], "de Bruijn" in pr["msg"]) for pr in validate(cfg, *load_all(cfg), today)[0]] == [("L12", True)])
        doc.write_text(keep_doc.replace("\n## Appendix", "\nBureau of Labor Statistics (2020). A table of wages.\n\n"
                                        "d'Alembert, J. (1743). Traité de dynamique.\n\nThe mathlib Community (2020). The Lean mathematical library.\n\n## Appendix", 1))
        expect("a body's name with its small words or a lowercase word, and a name with a lowercase particle, read as authors",
               [e["authors"] for e in reference_entries(cfg)][-3:] == ["Bureau of Labor Statistics", "d'Alembert, J.", "The mathlib Community"])
        doc.write_text(keep_doc.replace("Kneser, M. (1953).", "Kneser, M. (n.d.).", 1))
        expect("an entry with no year (n.d.) is read, and ties no card that carries one",
               [e["year"] for e in reference_entries(cfg) if "n.d." in e["entry"]] == [None]
               and [pr["code"] for pr in validate(cfg, *load_all(cfg), today)[0]] == ["L12"])
        doc.write_text(keep_doc)
        bad_card = cfg.cards / "zz-bytes.md"
        bad_card.write_bytes(b"---\nkey: zz-bytes\ntitle: \xff\n---\n")
        expect("planted: a card that is not UTF-8 → L0", any(pr["code"] == "L0" and pr["key"] == "zz-bytes" for pr in validate(cfg, *load_all(cfg), today)[0]))
        bad_card.unlink()
        doc_plant("a reference entry whose year no card carries", "L12", head + good.split("\n\n")[0].replace("1953", "1955") + "\n")
        doc.write_text(head + good.split("\n\n")[0].replace("1953", "1955") + "\n")
        keep_card = (cfg.cards / "kneser1953.md").read_text()
        l12 = lambda: [pr["msg"] for pr in validate(cfg, *load_all(cfg), today)[0] if pr["code"] == "L12"]
        msgs = l12()
        expect("L12 names the nearest card and what of it disagreed",
               len(msgs) == 1 and "the nearest card, kneser1953, disagrees on year (the card's 1953)" in msgs[0])
        edit("kneser1953", lambda fm: fm.update(venue="Math. Z. 58 (1955)"))
        msgs = l12()
        expect("L12 says where the nearest card's venue names the entry's year, the mark of a preprint's year",
               len(msgs) == 1 and "its venue names 1955" in msgs[0])
        edit("kneser1953", lambda fm: fm.update(venue="Math. Z. 58, 1601-1605"))
        doc.write_text(head + good.split("\n\n")[0].replace("1953", "1955").replace("459–484", "1601-1605") + "\n")
        msgs = l12()
        expect("a page range in the venue is not read as the year it names", len(msgs) == 1 and "its venue names" not in msgs[0])
        (cfg.cards / "kneser1953.md").write_text(keep_card)
        doc.write_text(head + good.split("\n\n")[0].replace("Kneser, M.", "Knesser, M.") + "\n")
        msgs = l12()
        expect("L12 names a first author the nearest card disagrees on",
               len(msgs) == 1 and "kneser1953, disagrees on first author:" in msgs[0])
        doc.write_text(keep_doc)
        doc_plant("a reference entry two cards agree with", "L12", doc.read_text(),
                  lambda: (cfg.cards / "kneser1953b.md").write_text((cfg.cards / "kneser1953.md").read_text().replace(
                      "key: kneser1953", "key: kneser1953b").replace('doi: "10.9/kneser"', "doi: null")))
        run(["read", "brummitt2012", "--grade", "unread"])
        p = run(["check"], ok=False)
        expect("planted: a work a document cites, graded unread and known through no card → L13",
               any(pr["code"] == "L13" for pr in p["problems"]))
        run(["read", "brummitt2012", "--grade", "unread", "--via", "kneser1953"])
        run(["check"])

    # the kept text follows the bound text command: a stub command that counts its runs
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "records").mkdir()
        counts = root / "runs.txt"
        stub = ["PYTHON", "-c", "import sys; open(sys.argv[1], 'a').write('x'); d = open(sys.argv[2], 'rb').read()[5:]; "
                "sys.stdout.buffer.write(d.replace(b'OLDONLY ', b'') if len(sys.argv) > 3 else d)", str(counts), "{file}"]
        stub[0] = sys.executable
        tomls = [SELFTEST_TOML.replace(SELFTEST_TOML[SELFTEST_TOML.index("text_command"):], "text_command = " + json.dumps(stub + extra) + "\n")
                 for extra in ([], ["strip"])]
        (root / "library.toml").write_text(tomls[0])
        today = "2026-10-13"
        cfg = Config(root)

        def go(argv, ok=True):
            rc, payload = dispatch(cfg, argv, today=today, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            return payload

        runs = lambda: len(counts.read_text()) if counts.is_file() else 0
        p = go(["register", "A layout paper", "--kind", "article", "--author", "Ames, T.", "--year", "1999", "--read", "full", "--read-on", today])
        k1 = p["created"][0]
        p = go(["register", "A TeX paper", "--kind", "article", "--author", "Bell, U.", "--year", "2003", "--read", "full", "--read-on", today])
        k2 = p["created"][0]
        pdf = root / "two.pdf"
        pdf.write_bytes(b"%PDF\nthe page says OLDONLY layout words stand here in full and more\fa second page of plain words stands here too\f")
        go(["keep", k1, str(pdf)])
        tex = root / "t.tex"
        tex.write_text("\\documentclass{article}\n\\begin{document}\n\\section{One}\nOLDONLY words of a TeX source stand here.\n\\end{document}\n")
        go(["keep", k2, str(tex)])
        rec = json.loads((cfg.store / k1 / "text" / "record.json").read_text())
        expect("the kept text records its form and, for a PDF, the bound command",
               rec == {"form": "pdf", "command": list(cfg.text_command)}
               and json.loads((cfg.store / k2 / "text" / "record.json").read_text()) == {"form": "source", "command": None})
        base = runs()
        go(["page", k1, "1"])
        go(["page", k1, "2"])
        expect("the same command read twice runs once, the keep having run it", runs() == base)
        go(["extract", k1, "old", "--at", "p. 1", "--quote", "OLDONLY layout words stand here"])
        go(["extract", k2, "old", "--at", "§1", "--quote", "OLDONLY words of a TeX source"])
        p = go(["check"])
        expect("a check with the command unchanged derives nothing again", p["coverage"]["text_rederived"] == 0 and runs() == base)
        card_before = (cfg.cards / f"{k1}.md").read_text()
        (root / "library.toml").write_text(tomls[1])
        cfg = Config(root)
        go(["page", k1, "1"])
        go(["page", k1, "2"])
        expect("a changed command runs again, once", runs() == base + 1)
        expect("a read rewrites no card", (cfg.cards / f"{k1}.md").read_text() == card_before)
        rc, pl = dispatch(cfg, ["page", k1, "1"], today=today, as_json=True, quiet=True)
        expect("the new command's text is the one kept", "OLDONLY" not in pl["text"] and "layout words" in pl["text"])
        expect("a TeX source's copy is not derived again for a changed command", runs() == base + 1
               and "OLDONLY" in (cfg.store / k2 / "text" / "0002.txt").read_text())
        (cfg.store / k1 / "text" / "record.json").unlink()
        (cfg.store / k2 / "text" / "record.json").unlink()
        go(["page", k1, "1"])
        go(["page", k2])
        expect("a text directory with no record is derived once, a source's too", runs() == base + 2
               and (cfg.store / k1 / "text" / "record.json").is_file() and (cfg.store / k2 / "text" / "record.json").is_file())
        (root / "library.toml").write_text(tomls[0])
        cfg = Config(root)
        go(["page", k1, "1"])
        k3 = go(["register", "A paper with no extract", "--kind", "article", "--author", "Cole, V.", "--year", "2005", "--read", "full", "--read-on", today])["created"][0]
        go(["keep", k3, str(pdf)])
        shutil.rmtree(cfg.store / k2 / "text")
        (root / "library.toml").write_text(tomls[1])
        cfg = Config(root)
        p = go(["check"], ok=False)
        expect("planted: an extract that anchors in the old command's text and not the new one's fails the first check after the change → L15",
               any(pr["code"] == "L15" and pr["key"] == k1 for pr in p["problems"]))
        expect("the check reads every kept copy: the one with no extract is derived again too, and a text directory that was gone is derived, not derived again",
               p["coverage"]["text_rederived"] == 2 and (cfg.store / k2 / "text" / "record.json").is_file())
        expect("the check says how many copies' text it derived again, and a second check none",
               go(["check"], ok=False)["coverage"]["text_rederived"] == 0)
        n = runs()
        (root / "library.toml").write_text(SELFTEST_TOML[:SELFTEST_TOML.index("[copy]")])
        cfg = Config(root)
        rc, pl = dispatch(cfg, ["page", k1, "1"], today=today, as_json=True, quiet=True)
        expect("with no text command bound the kept text of a PDF is read as it stands, as before the record",
               rc == 0 and "layout words" in pl["text"] and runs() == n and go(["check"], ok=False)["coverage"]["text_rederived"] == 0)

    # the kept directory: a copy with no address is tracked there, a copy with an address stays in the store
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "library.toml").write_text(SELFTEST_TOML.replace('store = "library/.store"\n', 'store = "library/.store"\nkept = "library/kept"\n'))
        (root / "records").mkdir()
        cfg = Config(root)
        today = "2026-10-13"

        def run(argv, ok=True):
            rc, payload = dispatch(cfg, argv, today=today, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            return payload

        p = run(["register", "A scanned book", "--kind", "book", "--author", "Hand, B.", "--year", "1980"])
        k1 = p["created"][0]
        p = run(["register", "An addressed paper", "--kind", "article", "--author", "Net, A.", "--year", "2001"])
        k2 = p["created"][0]
        scan = root / "scan.pdf"
        scan.write_bytes(b"%PDF\nthe first page states the lemma on columns\fthe second page proves aperiodicity\f")
        run(["keep", k1, str(scan)], ok=False)
        expect("without --redistributable nothing is written into the tracked directory", not (cfg.kept / k1).exists())
        p = run(["keep", k1, str(scan), "--redistributable"])
        cp = p["records"][0]["copy"] if p["records"] else {}
        expect("a copy with no address is kept under the tracked kept directory",
               cp.get("path") == f"library/kept/{k1}/copy.pdf" and (root / cp["path"]).is_file() and cp["from"] is None)
        expect("its text is derived under the store, not beside it",
               (cfg.store / k1 / "text" / "0002.txt").read_text() == "the second page proves aperiodicity"
               and not (cfg.kept / k1 / "text").exists())
        p = run(["keep", k2, str(scan), "--from", "https://example.org/paper.pdf"])
        cp = p["records"][0]["copy"] if p["records"] else {}
        expect("a copy with an address is kept in the store", cp.get("path") == f"library/.store/{k2}/copy.pdf")
        rc, pl = dispatch(cfg, ["page", k1, "2"], today=today, as_json=True, quiet=True)
        expect("a kept copy's page is read from the derived text", rc == 0 and pl["text"].strip() == "the second page proves aperiodicity")
        run(["index"])
        cards, broken = load_all(cfg)
        problems, cov = validate(cfg, cards, broken, today)
        expect("the check passes and names the kept directory", not problems and cov["kept"] == "library/kept" and cov["copies_by_hand"] == [k1])
        moved = cfg.store / k1 / "copy.pdf"
        shutil.move(cfg.kept / k1 / "copy.pdf", moved)
        c1 = parse(cfg.cards / f"{k1}.md")
        c1.fm["copy"]["path"] = f"library/.store/{k1}/copy.pdf"
        write_card(cfg, c1)
        problems, _ = validate(cfg, *load_all(cfg), today)
        expect("planted: a copy with no address kept in the store while the project names a kept directory → L6",
               any(pr["code"] == "L6" and pr["key"] == k1 for pr in problems))
        shutil.move(moved, cfg.kept / k1 / "copy.pdf")
        c1.fm["copy"]["path"] = f"library/kept/{k1}/copy.pdf"
        write_card(cfg, c1)
        (cfg.kept / k1 / "copy.pdf").unlink()
        p = run(["restore", k1])
        expect("restore names a lost hand copy as tracked under the kept directory",
               any("restore it from version control" in ln for ln in p["lines"]))
    # the web and repository resolver, answered by a stub
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "library.toml").write_text(SELFTEST_TOML)
        (root / "records").mkdir()
        cfg = Config(root)
        today = "2026-10-23"
        answers = {
            "https://api.github.com/repos/acme/tool": (200, json.dumps({"full_name": "acme/tool", "owner": {"login": "acme"}, "created_at": "2021-03-04T00:00:00Z",
                                                                        "html_url": "https://github.com/acme/tool", "description": "A tool.", "license": {"spdx_id": "MIT"},
                                                                        "pushed_at": "2026-01-02T00:00:00Z"}).encode()),
            "https://example.org/paper": (200, b'<html><head><title>Fallback</title><meta name="citation_title" content="A Page About Columns">'
                                               b'<meta content="Jen, Erica" name="citation_author"><meta name="citation_author" content="Ada Lovelace">'
                                               b'<meta name="citation_publication_date" content="1990/05/01"><meta name="citation_journal_title" content="J. Things">'
                                               b'<meta name="citation_doi" content="10.1000/xyz"></head></html>'),
            "https://example.org/plain": (200, b'<html><head><title>Just a Title &amp; More</title><meta property="og:site_name" content="Example"></head></html>'),
        }
        real = FETCH
        FETCH = lambda url, headers: answers.get(url.split("?")[0], (404, b""))
        rc, pl = dispatch(cfg, ["resolve", "--url", "https://github.com/acme/tool", "--register"], today=today, as_json=True, quiet=True)
        expect("a repository resolves through its forge's API and registers with its address and a note",
               rc == 0 and pl["created"] == ["acme2021"] and pl["records"][0]["kind"] == "repository" and pl["records"][0]["url"] == "https://github.com/acme/tool"
               and "A tool." in parse(cfg.cards / "acme2021.md").body and "MIT" in parse(cfg.cards / "acme2021.md").body)
        rc, pl = dispatch(cfg, ["resolve", "https://example.org/paper", "--register"], today=today, as_json=True, quiet=True)
        expect("a page resolves through its citation metadata: title, authors in either attribute order, year, venue, DOI",
               rc == 0 and pl["records"][0]["title"] == "A Page About Columns" and pl["records"][0]["authors"] == ["Jen, Erica", "Lovelace, A."]
               and pl["records"][0]["year"] == 1990 and pl["records"][0]["doi"] == "10.1000/xyz" and pl["records"][0]["kind"] == "article")
        rc, pl = dispatch(cfg, ["resolve", "--url", "https://example.org/plain"], today=today, as_json=True, quiet=True)
        expect("a page with a title element alone is a web candidate that passes", rc == 0 and any("PASS" in ln and "web" in ln for ln in pl["lines"]))
        rc, pl = dispatch(cfg, ["resolve", "--url", "https://example.org/nowhere"], today=today, as_json=True, quiet=True)
        expect("an address that does not answer writes nothing", rc == 1 and not pl["created"] and any("no answer" in ln for ln in pl["lines"]))
        FETCH = real
        rc, pl = dispatch(cfg, ["pages"], today=today, as_json=True, quiet=True)
        expect("the page manifest names a mount, a record route and the cite pattern",
               rc == 0 and pl["pages"]["mount"] == "/library" and any(r["view"] == "record" for r in pl["pages"]["routes"])
               and re.search(pl["pages"]["links"][0]["pattern"], "see lib:acme2021#x"))
        rc, pl = dispatch(cfg, ["show", "acme2021"], today=today, as_json=True, quiet=True)
        expect("show answers the citing sites as a list", rc == 0 and pl["sites"] == [])
        card = pages_manifest(cfg)["card"]
        pm_ = pages_manifest(cfg)
        expect("the page manifest's protocol is 1, its workspace Research, and it declares the work's face from the dashboard's palette, the one its card names",
               pm_["protocol"] == 1 and pm_["workspace"] == "Research" and pm_["faces"] == {"work": {"word": "Work", "sign": "book", "colour": "slate"}}
               and pm_["card"]["face"] in pm_["faces"])
        expect("the page manifest's card lays a work on a face: its key, title, tags, kind, the work's face, the read grade as its standing, its lines and its link",
               card == {"id": "key", "title": "title", "tags": "tags", "label": "kind", "face": "work", "standing": ["read.grade"],
                        "lines": "lines", "link": "/library/{key}"}
               and [r["path"] for r in pages_manifest(cfg)["routes"] if r["view"] != "record"] == ["/library", "/library/candidates", "/library/check"]
               and [r["view"] for r in pages_manifest(cfg)["routes"][:3]] == ["list", "tables", "check"])
        lone = {"authors": ["Jen, Erica"], "year": 1990, "read": {"grade": "parts", "on": today, "what": "sections 1 to 3"}}
        expect("lines: `by` the authors and the year and `read` what was read, in that order, each only where it holds something",
               card_lines(lone) == [{"label": "by", "text": "Jen, 1990"}, {"label": "read", "text": "sections 1 to 3"}]
               and card_lines(dict(lone, authors=["Jen, Erica", "Lovelace, A."], read={"grade": "full", "what": None})) == [{"label": "by", "text": "Jen & Lovelace, 1990"}]
               and card_lines(dict(lone, authors=["Jen, Erica", "Lovelace, A.", "Kari, B."], year=None, read=None)) == [{"label": "by", "text": "Jen et al."}]
               and card_lines({"authors": [], "year": 2001, "read": {"what": "  "}}) == [{"label": "by", "text": "2001"}]
               and card_lines({"authors": None, "year": None, "read": {"grade": "unread", "what": None}}) == [])
        rc, pl = dispatch(cfg, ["find", "--limit", "100"], today=today, as_json=True, quiet=True)
        rc2, pl2 = dispatch(cfg, ["show", "acme2021"], today=today, as_json=True, quiet=True)
        expect("find answers `lines` on each card, as the same function gives them, and show answers them for the record's page",
               rc == 0 and pl["records"] and all(r["lines"] == card_lines(r) for r in pl["records"]) and rc2 == 0 and pl2["records"][0]["lines"] == card_lines(pl2["records"][0]))

    # init: a fresh project, checked green at once
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        a = argparse.Namespace(dir="library", kept=True, scan=["docs"], documents=None, internal=["reports"], force=False)
        written = do_init(root, a)
        cfg = Config(root)
        cards, broken = load_all(cfg)
        problems, cov = validate(cfg, cards, broken, "2026-10-23")
        expect("init: a tree that checks green, with the store ignored and the kept directory tracked",
               not problems and "library.toml" in written and (root / "library" / ".gitignore").read_text() == ".store/\n"
               and cfg.kept_name == "library/kept" and (root / "library" / "kept").is_dir() and cfg.internal_dirs == ("reports",))
        (root / "library.toml").write_text((root / "library.toml").read_text(encoding="utf-8").replace('library = "library"', 'library = "refs"', 1), encoding="utf-8")
        snap = lambda d: {q: q.read_bytes() for q in sorted(Path(d).rglob("*")) if q.is_file()}
        before = snap(root)
        r = subprocess.run([sys.executable, __file__, "init", "--print-instructions"], cwd=root / "library", capture_output=True, text=True)
        expect("init --print-instructions prints the paragraphs for library.toml as it stands, found from a subdirectory, and writes nothing",
               r.returncode == 0 and "The reference library is `refs/`" in r.stdout and snap(root) == before)
        expect("the paragraphs name no plugin-cache path and no wrapper: the script's path is the skill's to give, and the project keeps none",
               "plugins/cache" not in r.stdout and "<version>" not in r.stdout and "the skill gives the script's path" in r.stdout
               and "keeps no wrapper or make target over it" in r.stdout)
        with tempfile.TemporaryDirectory() as t2:
            r = subprocess.run([sys.executable, __file__, "init", "--print-instructions"], cwd=t2, capture_output=True, text=True)
            expect("init --print-instructions with no library.toml prints the default and writes nothing",
                   r.returncode == 0 and "The reference library is `library/`" in r.stdout and not any(Path(t2).iterdir()))
        (root / "library.toml").write_text((root / "library.toml").read_text(encoding="utf-8").replace('library = "refs"', 'library = "library"', 1), encoding="utf-8")
        rc, pl = dispatch(cfg, ["register", "A first work", "--kind", "book", "--author", "Hand, B.", "--year", "1980"], today="2026-10-23", as_json=True, quiet=True)
        expect("init: the first register lands", rc == 0 and pl["created"] == ["hand1980"])
        init_toml = (root / "library.toml").read_text(encoding="utf-8")
        listed = init_toml.replace("# [reflow]\n# abbreviations", "[reflow]\nabbreviations")
        expect("library init writes [reflow] abbreviations as two commented lines after [paths] and before [card], and a file with them uncommented parses",
               '# [reflow]\n# abbreviations = ["Phys", "Rev"]   # words the built-in reflow never splits after' in init_toml
               and init_toml.index("# [reflow]") < init_toml.index("[card]") and "\n\n# [reflow]\n" in init_toml and "\n\n[card]" in init_toml
               and tomllib.loads(listed)["reflow"]["abbreviations"] == ["Phys", "Rev"])
        (root / "library.toml").write_text(listed, encoding="utf-8")
        cfgl = Config(root)
        rc, pl = dispatch(cfgl, ["note", "hand1980", "--note", "Published in Phys. Rev. D in 2025."], today="2026-10-23", as_json=True, quiet=True)
        expect("a note with a journal's name the project lists under [reflow] abbreviations stays one line on the card, and the coverage line says how many",
               rc == 0 and f"2026-10-23 \u2014 Published in Phys. Rev. D in 2025.\n" in (root / "library" / "cards" / "hand1980.md").read_text(encoding="utf-8")
               and cfgl.abbreviations == ("Phys", "Rev") and cfgl.reflow_source == "built-in with 2 abbreviation(s) of the project's"
               and cfgl.reflow("It is p. 12 of Phys. Rev. D.") == "It is p. 12 of Phys. Rev. D.")
        rc, pl = dispatch(cfg, ["note", "hand1980", "--note", "Published in Phys. Rev. D in 2025."], today="2026-10-23", as_json=True, quiet=True)
        expect("with no list the same note is split after each abbreviated word",
               rc == 0 and "Published in Phys.\nRev.\nD in 2025." in (root / "library" / "cards" / "hand1980.md").read_text(encoding="utf-8")
               and cfg.reflow_source == "built-in")
        for bad, said in (('["Phys. Rev"]', "holds 'Phys. Rev': an abbreviation is letters, with a full stop only inside it (`Phys`, `e.g`)"),
                          ('[""]', "holds '': an abbreviation is letters"), ('[1]', "holds 1: an abbreviation is letters"),
                          ('"Phys"', "[reflow] abbreviations is a list of words")):
            (root / "library.toml").write_text(listed.replace('["Phys", "Rev"]', bad, 1), encoding="utf-8")
            try:
                Config(root)
                refused_ = False
            except Refused as e:
                refused_ = "library.toml: [reflow] abbreviations" in str(e) and said in str(e)
            expect(f"[reflow] abbreviations = {bad} is refused when library.toml is read, in the words of the binding", refused_)
        (root / "library.toml").write_text(init_toml, encoding="utf-8")
        expect("a project's abbreviation is compared as spelled and as a whole word: phys. and Aphys. are split by Phys, kept at a line's start, before a quote and a bracket",
               _builtin_reflow("See phys. Then it holds.", ("Phys",)) == "See phys.\nThen it holds."
               and _builtin_reflow("See Aphys. Then it holds.", ("Phys",)) == "See Aphys.\nThen it holds."
               and _builtin_reflow("See Maths. Then it holds.", ("Math",)) == "See Maths.\nThen it holds."
               and _builtin_reflow("Phys. Rev. D holds.", ("Phys", "Rev")) == "Phys. Rev. D holds."
               and _builtin_reflow('See "Phys." Then (Rev.) Then it holds.', ("Phys", "Rev")) == 'See "Phys." Then (Rev.) Then it holds.'
               and _builtin_reflow("See Ph.D. Then X.", ("Ph.D",)) == "See Ph.D. Then X.")
        expect("the built-in reflow keeps a locator before a number whole, splits after `no.` and a capital `P.` as it did, and keeps a listed journal name",
               all(_builtin_reflow(t) == t for t in (
                   "The bound is stated on p. 12 of the book.", "See pp. 3\u20134 for the proof.", "It appeared in vol. 54, no. 7 of the journal.",
                   "Compare eq. 3 with the display above.", "This is ch. 2 of the monograph.", "See sec. 4 and Sec. 5 there."))
               and _builtin_reflow("The answer is no. Then it holds.") == "The answer is no.\nThen it holds."
               and _builtin_reflow("See matrix P. 12 rows follow.") == "See matrix P.\n12 rows follow."
               and _builtin_reflow("Published in Phys. Rev. D in 2025.").startswith("Published in Phys.\n")
               and _builtin_reflow("Published in Phys. Rev. D in 2025.", ("Phys", "Rev")) == "Published in Phys. Rev. D in 2025.")
        try:
            do_init(root, a)
            expect("init refuses over an existing library.toml", False)
        except Refused:
            expect("init refuses over an existing library.toml", True)
        expect("the front matter reads a single-quoted string and writes a double-quoted one",
               unscalar("'it''s'", "t") == "it's" and scalar("it's") == '"it\'s"' and unscalar('"a b"', "t") == "a b")
        r = subprocess.run([sys.executable, __file__, "--help"], capture_output=True, text=True, cwd=tempfile.gettempdir())
        expect("--help works with no bindings file", r.returncode == 0 and "register" in r.stdout and "init" in r.stdout)

    reportable = set(re.findall(r'bad\("(L\d+)"', SOURCE)) | set(re.findall(r'"code": "(L\d+)"', SOURCE))
    expect(f"every code the check can report is planted ({', '.join(sorted(reportable - planted)) or 'none missing'})",
           reportable <= planted)
    staged_selftest(expect)
    citing_forms_selftest(expect)
    citing_runs_selftest(expect)
    shared_isbn_selftest(expect)
    document_directory_selftest(expect)
    print(f"library selftest: {'OK' if not failures else str(len(failures)) + ' FAILED: ' + '; '.join(failures)}")
    return 0 if not failures else 1


def staged_selftest(expect):
    """`check --staged` against a scratch git repository: what a hook runner leaves (the unstaged changes of tracked files
    stashed, the untracked files left) is a tree that never existed, and the index is the commit's own."""
    if not shutil.which("git"):
        print("  --  `check --staged` not tested: git is not on PATH")
        return

    def ok(name, cond, detail=""):
        expect(name, cond)
        if not cond:
            print(f"      {str(detail).strip()[-600:]}")

    with tempfile.TemporaryDirectory() as tmp:
        repo, scratch = Path(tmp).resolve() / "repo", Path(tmp).resolve() / "scratch"  # `check --staged` makes its checkout in TMPDIR
        repo.mkdir()
        scratch.mkdir()
        gitc = ["git", "-c", "user.name=library", "-c", "user.email=library@selftest", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
        g = lambda *argv: subprocess.run(gitc + list(argv), cwd=repo, capture_output=True, text=True)
        lib = lambda *argv: subprocess.run([sys.executable, __file__, *argv], cwd=repo, capture_output=True, text=True, env=dict(os.environ, TMPDIR=str(scratch)))
        g("init", "-q")
        lib("init")
        lib("register", "Aperiodicity", "--kind", "article", "--author", "Jen, E.", "--year", "1990")
        g("add", "-A")
        g("commit", "-q", "-m", "the library")
        ok("--staged passes a clean tree as the check does, its output the check's own",
           lib("check", "--staged").stdout == lib("check").stdout and lib("check", "--staged").returncode == 0)
        # a card registered and not added: the card untracked, the index file changed and unstaged
        lib("register", "A second paper", "--kind", "article", "--author", "Lee, A.", "--year", "1991")
        g("stash", "push", "-q")  # what the hook runner does
        plain, staged = lib("check"), lib("check", "--staged")
        g("stash", "pop", "-q")
        ok("planted: the tree a hook runner leaves, an untracked card beside the old index, fails the plain check",
           plain.returncode == 1 and "L11" in plain.stdout, plain.stdout)
        ok("the index passes `check --staged` there: the untracked card is no part of the commit, 1 card",
           staged.returncode == 0 and "library check: 1 card(s); 0 problem(s)" in staged.stdout, staged.stdout + staged.stderr)
        # a staged card that breaks a rule fails, whatever the working tree holds
        card = repo / "library" / "cards" / "jen1990.md"
        good = card.read_text(encoding="utf-8")
        card.write_text(good.replace("state: registered", "state: bogus"), encoding="utf-8")
        g("add", "library/cards/jen1990.md")
        card.write_text(good, encoding="utf-8")
        staged = lib("check", "--staged")
        ok("a staged card that breaks a rule fails `check --staged`, the paths the project's, no checkout behind",
           staged.returncode == 1 and "library/cards/jen1990.md" in staged.stdout and str(scratch) not in staged.stdout
           and not list(scratch.glob("staged-*")), staged.stdout + staged.stderr)
        ok("a failure says to reproduce it with `library check --staged`", "to reproduce: `library check --staged` at the project root" in staged.stdout, staged.stdout)
        # a path marked with `git add -N` is in the index and in no commit: left out, and named on the standard error
        g("add", "-A")
        g("commit", "-q", "-m", "the second")
        lib("register", "A third paper", "--kind", "article", "--author", "Ng, B.", "--year", "1992")
        third = repo / "library" / "cards" / "ng1992.md"
        g("add", "-N", "library/cards/ng1992.md")
        said = "not checked: 1 path(s) marked with `git add -N`, which no commit holds until they are added: library/cards/ng1992.md\n"
        staged = lib("check", "--staged")
        ok("`check --staged` leaves out a card marked with `git add -N`, counts the committed ones alone and names it on the standard error, exit 0",
           staged.returncode == 0 and "library check: 2 card(s); 0 problem(s)" in staged.stdout and staged.stderr == said, staged.stdout + staged.stderr)
        staged = lib("check", "--staged", "--json")
        ok("under --json the answer is one object, the line on the standard error", staged.returncode == 0 and json.loads(staged.stdout)["ok"] and staged.stderr == said,
           staged.stdout + staged.stderr)
        third.unlink()
        staged = lib("check", "--staged")
        ok("a marked card that was then deleted from the working tree is left out and named too",
           staged.returncode == 0 and "library check: 2 card(s); 0 problem(s)" in staged.stdout and staged.stderr == said, staged.stdout + staged.stderr)
        g("reset", "-q")
        (repo / "library" / "cards" / "empty.md").write_text("", encoding="utf-8")
        g("add", "library/cards/empty.md")
        staged = lib("check", "--staged")
        ok("planted: a file staged empty is read and fails", staged.returncode == 1 and "empty.md" in staged.stdout and "not checked" not in staged.stderr,
           staged.stdout + staged.stderr)
        g("rm", "-q", "--cached", "library/cards/empty.md")
        (repo / "library" / "cards" / "empty.md").unlink()
        (repo / "link").symlink_to("library.toml")
        g("add", "-N", "link")
        staged = lib("check", "--staged")
        ok("a marked symlink, which the checkout cannot make, is left out and named too",
           staged.returncode == 0 and staged.stderr.endswith("until they are added: link\n"), staged.stdout + staged.stderr)
        with tempfile.TemporaryDirectory() as bare:
            (Path(bare) / "library.toml").write_text("", encoding="utf-8")
            r = subprocess.run([sys.executable, __file__, "--root", bare, "check", "--staged"], capture_output=True, text=True)
            ok("outside a git repository `--staged` is refused, said clearly, exit 2", r.returncode == 2 and "in no git repository" in r.stderr, r.stdout + r.stderr)
