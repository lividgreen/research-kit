# The selftest of flow.py, run by `flow.py --selftest` in that script's own names, which is why it imports nothing.

def reflow_misses(cfg, text):
    """(line number, line) of every line of `text` the reflow changes."""
    return [(n, line) for n, line, _ in reflow_changes(cfg, text)]


SELFTEST_TOML = """
[paths]
records = "research"
index = "research/INDEX.md"
archive = "research/archive"
[evidence]
forms = ["formal", "statistical", "peer-reviewed", "stated", "reference", "benchmark"]
probes = "probes/README.md"
[evidence.resolvers]
formal = ["{python}", "resolver.py"]
[prefixes]
idea = "idea"
question = "question"
task = "task"
finding = "finding"
goal = "goal"
direction = "direction"
id_width = 4
[hand]
root = 2
author = 0
"""


# A resolver the selftest binds in place of `formal resolve --protocol`: it reads the manifest `decls.txt` and answers in the
# protocol, `resolver.mode` making it misbehave (`exit1`, `raise`, `say`, `nojson`, `v2`, `skip`) and `resolver.log` counting what it was asked.
SELFTEST_RESOLVER = """import json, sys
from pathlib import Path
mode = Path("resolver.mode").read_text().strip() if Path("resolver.mode").exists() else ""
if mode == "exit1":
    sys.exit(1)
if mode == "raise":
    raise ValueError("boom")
if mode == "say":
    print("first line")
    print("COULD NOT CHECK: no lake")
    sys.exit(1)
if mode == "nojson":
    print("hello")
    sys.exit(0)
req = json.load(sys.stdin)
with open("resolver.log", "a") as log:
    log.write(json.dumps(req["items"]) + "\\n")
rows = [l.split() for l in Path("decls.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
mods = {r[1] for r in rows if r[0] == "module"}
decls = {(r[0], r[1]) for r in rows if len(r) == 2 and r[0] != "module"} | {(r[1], r[2]) for r in rows if len(r) == 3 and r[0] in ("private", "field")}
items = {}
for t in req["items"]:
    path, _, name = t.partition("#")
    module = path[:-5].replace("/", ".")
    if not path.endswith(".lean"):
        items[t] = {"ok": False, "why": "formal takes a declaration (Path.lean#name) or a whole module (Path.lean)"}
    elif not name:
        items[t] = {"ok": True} if module in mods else {"ok": False, "why": "module " + module + " is not in the manifest"}
    elif any(m == module and (n == name or n.endswith("." + name)) for m, n in decls):
        items[t] = {"ok": True}
    else:
        items[t] = {"ok": False, "why": "`" + name + "` is not in the manifest"}
if mode == "skip":
    items.popitem()
print(json.dumps({"protocol": 2 if mode == "v2" else 1, "items": items}))
"""


SOURCE = Path(__file__).read_text(encoding="utf-8")


failures = []

def expect(name, cond):
    print(f"  {'ok ' if cond else 'BAD'} {name}")
    if not cond:
        failures.append(name)

def minted(argv, bare=False):
    """A mint of an idea, a question, a task or a finding carries a summary of its own, which the kit refuses it without: the
    cases that plant the lack say `bare`.  A mint of an idea, a question or a task carries a body too, which it is refused
    without; the cases that plant that lack call `dispatch` and not this."""
    if argv and argv[0] in NEEDS_SUMMARY and "--summary" not in argv and not bare:
        argv = argv + ["--summary", f"an explanation of {argv[1]}"]
    return argv + ["--body", mint_body] if argv and argv[0] in CARDS and "--body" not in argv else argv

def dispatched(c, argv, **kw):
    """`dispatch` with a mint given the summary it is refused without (`minted`)."""
    return dispatch(c, minted(argv), **kw)

shown_prints = []  # every `flow show` print the selftest makes under a budget: (id, its length, the budget, whether the parts always printed with the statement's first line are over it)
real_show = show_text

def recording_show(cfg, recs, r, today, budget=None):
    text = real_show(cfg, recs, r, today, budget)
    if budget is not None:
        shown_prints.append((r.id, len(text), budget, len(show_build(show_parts(cfg, recs, r, today), 1, 0)) > budget))
    return text


def text_of(c, argv, day=None):
    """What a command prints to a person (not the JSON page), as a string, on `day` where one is given."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        dispatch(c, minted(argv), today=day or today, as_json=False, quiet=False)
    return buf.getvalue()

today = "2026-09-25"  # the day of a section that sets none


def section_01():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "flow.toml").write_text(SELFTEST_TOML.replace("{python}", json.dumps(sys.executable)[1:-1]))
        (root / "resolver.py").write_text(SELFTEST_RESOLVER)
        (root / "decls.txt").write_text("module Lib.Foo 1\nmodule Lib.Bar 1\nLib.Foo lemma_L\nLib.Bar lemma_B\nprivate Lib.Foo helper\nuses Lib.Bar lemma_B lemma_L\n")
        (root / "lean" / "Lib").mkdir(parents=True)
        (root / "lean" / "Lib" / "Foo.lean").write_text("theorem lemma_L : True := trivial\n")
        (root / "lean" / "Lib" / "Bar.lean").write_text("theorem lemma_B : True := trivial\n")
        (root / "papers").mkdir()
        (root / "papers" / "alpha.md").write_text("# Alpha\n\n**Theorem 2.1.** Something.\n\n| ID | Claim |\n|---|---|\n| FV-1 | the claim |\n")
        (root / "probes").mkdir()
        (root / "probes" / "p.py").write_text("print('ok')\n")
        (root / "probes" / "README.md").write_text("| file | claim |\n|---|---|\n| `p.py` | it |\n")
        (root / "results").mkdir()
        (root / "results" / "bench.md").write_text("# Bench\n\n| ID | rate |\n|---|---|\n| BR-1 | 0.9 |\n")
        (root / "research").mkdir()
        (root / "res.md").write_text("It is done.\n")
        res = str(root / "res.md")
        cfg = Config(root)
        today = "2026-09-25"
        expect("formal evidence is resolved by the resolver flow.toml binds, and the flow reads no manifest: the answer is the resolver's",
               cfg.resolvers["formal"] == ([sys.executable, "resolver.py"], "flow.toml's [evidence.resolvers]") and cfg.resolved == ("formal",)
               and resolve_evidence(cfg, "formal:Lib/Bar.lean#lemma_B", {}) is None
               and resolve_evidence(cfg, "formal:Lib/Bar.lean#lemma_L", {}) == "`lemma_L` is not in the manifest")

        def run(argv, ok=True, bare=False):
            rc, payload = dispatch(cfg, minted(argv, bare), today=today, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        new = lambda argv: run(argv)["created"][0]
        ids = lambda argv: [r["id"] for r in run(argv)["records"]]
        noticed = lambda p, id_: [x["id"] for n in p["notices"] if n["id"] == id_ for x in n["refers"]]
        (root / "bridge.md").write_text("The bridge between A and B.\n")
        d = new(["direction", "Bridge", "--body", str(root / "bridge.md")])
        expect("a direction is a record, open, the owner's words its body",
               load_all(cfg)[d]["state"] == "open" and load_all(cfg)[d].body == "The bridge between A and B.\n")
        idea = new(["idea", "an idea", "--source", "test"])
        (root / "answer.md").write_text("A finite counterexample answers it.\n")
        p = run(["question", "Does A imply B?", "--ref", idea, "--serves", d, "--body", str(root / "answer.md")])
        q = p["created"][0]
        recs = load_all(cfg)
        expect("a question minted --ref IDEA names the idea in its references and is listed in the idea's consumed_by, the idea open still and "
               "reported as changed beside the question; it serves what --serves names, is open, checked today, and its body says what counts as an answer",
               recs[q]["references"] == [idea] and recs[idea]["state"] == "open" and recs[idea]["consumed_by"] == [q]
               and recs[q]["serves"] == [d] and recs[q]["state"] == "open" and recs[q]["checked"] == today and p["changed"] == [idea]
               and "counterexample" in recs[q].body and not p["notices"])
        # the title and the summary: each held to its limit, a summary asked of four kinds and of no more, one line each
        files = lambda: sorted(x.name for x in (root / "research").rglob("*.md"))
        was = files()
        p = run(["idea", "t" * 101], ok=False)
        expect("planted: a title over its limit is refused with its length, the limit and where the rest goes, the summary",
               "101 characters" in p["problems"][0]["msg"] and "100" in p["problems"][0]["msg"] and "goes in the summary" in p["problems"][0]["msg"])
        p = run(["question", "Q", "--summary", "s" * 501], ok=False)
        expect("planted: a summary over its limit is refused with its length, the limit and where the rest goes, the body",
               "501 characters" in p["problems"][0]["msg"] and "500" in p["problems"][0]["msg"] and "goes in the body" in p["problems"][0]["msg"])
        p = run(["idea", "t", "--summary", "two\nlines"], ok=False)
        expect("planted: a newline in a summary is refused", "one line" in p["problems"][0]["msg"] and "newline" in p["problems"][0]["msg"])
        run(["idea", "t", "--summary", "   "], ok=False)  # a summary of nothing is no summary
        run(["idea", "   ", "--summary", "s"], ok=False)  # a title is never empty
        for bare in (["idea", "t"], ["question", "Q"], ["task", "T"], ["finding", "F", "--evidence", "stated:papers/alpha.md#FV-1"]):
            p = run(bare, ok=False, bare=True)
            expect(f"planted: a mint of {kind_word(bare[0])} with no summary is refused", "needs a summary" in p["problems"][0]["msg"])
        expect("a refused mint writes no file", files() == was)
        expect("a goal and a direction may have no summary", load_all(cfg)[d]["summary"] is None)
        shown = lambda id_: run(["show", id_])["records"][0]
        expect("a goal or a direction with no summary is answered with its body, for its card to show the beginning of; a card with a summary is not",
               shown(d).get("body") == load_all(cfg)[d].body and "body" not in shown(q))
        files_of = [load_all(cfg)[x].path for x in (q, d)]
        kept = [f.read_text(encoding="utf-8") for f in files_of]  # by hand, as no command takes a summary away
        files_of[0].write_text(re.sub(r"(?m)^summary: .*\n", "", kept[0]), encoding="utf-8")
        files_of[1].write_text(re.sub(r"(?m)^summary:.*\n", "", kept[1]).replace("\ntitle: ", "\nsummary: in a line\ntitle: ", 1), encoding="utf-8")
        expect("a question that lost its summary is not answered with its body, nor is a direction that has one",
               "body" not in shown(q) and shown(d)["summary"] == "in a line" and "body" not in shown(d))
        for f, text in zip(files_of, kept):
            f.write_text(text, encoding="utf-8")
        p = run(["idea", "x" * 100, "--summary", "s" * 500])
        expect("a title of exactly its limit and a summary of exactly its limit are written, the summary one line of the file",
               p["created"][0] in load_all(cfg) and load_all(cfg)[p["created"][0]]["summary"] == "s" * 500
               and f"\nsummary: {'s' * 500}\n" in render(load_all(cfg)[p["created"][0]].fm, ""))
        run(["remove", p["created"][0], "--reason", "only for the limits"])
        fresh = new(["idea", "a fresh idea"])
        p = run(["consume", fresh], ok=False)
        expect("consume refuses a fresh idea, an idea that produced nothing being removed with a reason",
               "lists no card in consumed_by" in p["problems"][0]["msg"] and f"flow remove {fresh} --reason R" in p["problems"][0]["msg"]
               and load_all(cfg)[fresh]["state"] == "open")
        run(["remove", fresh, "--reason", "only for the refusal"])
        p = run(["question", "S", "--serves", fresh], ok=False)
        expect("a refusal names the kind with its article", f"{fresh} is an idea:" in p["problems"][0]["msg"])
        run(["question", "S", "--serves", "direction-0099"], ok=False)  # no such record
        run(["question", "S", "--serves", idea], ok=False)  # an idea is no goal or direction
        run(["question", "S", "--ref", "idea-0099"], ok=False)  # no such record
        run(["question", "S", "--ref", idea, "--ref", idea], ok=False)  # named twice
        t1 = new(["task", "prove L", "--ref", q, "--tag", "research"])
        t2 = new(["task", "design the route", "--ref", q, "--tag", "research"])
        sq = new(["question", "sub question", "--ref", q])
        recs = load_all(cfg)
        expect("a task and a sub-question minted from a question name it in their references, and the question is left as it was",
               recs[t1]["references"] == [q] and recs[sq]["references"] == [q] and recs[t1]["tags"] == ["research"]
               and recs[q]["state"] == "open" and recs[t1]["state"] == "open" and card_standing(cfg, recs, recs[t1], today) == ["ready"]
               and not {"kind", "rider", "dod"} & set(recs[t1].fm))
        run(["draw", t1, "--owner", "root"])
        run(["draw", t2, "--owner", "root"])
        t3 = new(["task", "third", "--ref", sq])
        run(["draw", t3, "--owner", "root"], ok=False)  # hand full
        run(["return", t2, "--note", "later"])
        p = run(["return", t3, "--note", "never held"], ok=False)
        expect("return on a card in no hand says it is in its deck already, whatever the kind, and gives no advice to draw it",
               "is in the common deck already, in no hand: there is nothing to return" in p["problems"][0]["msg"] and "draw" not in p["problems"][0]["msg"])
        tree = lambda: {x: x.read_text(encoding="utf-8") for x in sorted((root / "research").rglob("*.md"))}
        before = tree()
        run(["make", t1, "--resolution", "missing.md"], ok=False)
        (root / "empty.md").write_text("\n")
        p = run(["make", t1, "--resolution", str(root / "empty.md")], ok=False)
        expect("make refuses an empty resolution, and a refused make leaves the tree as it was",
               "is empty" in p["problems"][0]["msg"] and tree() == before)
        p = run(["make", t1, "--resolution", res])
        recs = load_all(cfg)
        expect("a made task is archived, its owner and its drawn date cleared, its started date kept, its resolution in the body, and nothing minted",
               "research/archive/" in p["records"][-1]["path"] and recs[t1]["owner"] is None and recs[t1]["drawn"] is None and recs[t1]["started"] == today
               and recs[t1].body.rstrip().endswith(f"{today} — resolution:\n\nIt is done.") and p["created"] == [])
        run(["make", t1, "--resolution", res], ok=False)  # done already
        p = run(["finding", "L holds", "--evidence", "formal:Lib/Foo.lean#lemma_L", "stated:papers/alpha.md#FV-1", "--ref", t1])
        f = p["created"][0]
        expect("a finding stands, lives under findings/, references the task it came from, and its trust is the forms it carries",
               "research/findings/" in p["records"][0]["path"] and load_all(cfg)[f]["references"] == [t1] and load_all(cfg)[f]["state"] == "standing"
               and not {"question", "status", "paper", "depends_on"} & set(load_all(cfg)[f].fm) and p["records"][0]["forms"] == "formal, stated")
        run(["draw", t2, "--owner", "root"])
        (root / "wall.md").write_text("The route hits a wall.\n")
        p = run(["abort", t2, "--reason", "wall", "--resolution", str(root / "wall.md")])
        body = Path(root / p["records"][-1]["path"]).read_text(encoding="utf-8")
        expect("a resolution is appended under its date, and the task's notes stay",
               "returned: later" in body and body.rstrip().endswith(f"{today} — resolution:\n\nThe route hits a wall."))
        recs = load_all(cfg)
        expect("an aborted task carries its state and its dated reason in closed",
               recs[t2]["state"] == "aborted" and recs[t2]["closed"] == {"date": today, "reason": "wall"})
        fr = new(["finding", "the route fails", "--evidence", "statistical:probes/p.py", "--ref", t2, "--tag", "refuted"])
        for had in ("", "A note.\n"):  # a resolution opening with a heading, on an empty body and after a note
            r = type("R", (), {"body": had})()
            append_note(r, today, "resolution:", "\n## Result\n\nIt is done.\n\n")
            expect("a resolution file's text is set apart from its dated line by one blank line" + (", after a note" if had else ", on an empty body"),
                   render({"id": "task-0001"}, r.body).endswith(f"---\n\n{had and had + chr(10)}{today} — resolution:\n\n## Result\n\nIt is done.\n"))
        # a question's closing is its own act: a ready task that names it holds nothing back, and the notice names who refers to it
        p = run(["finding", "B follows from L", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "--ref", t1, "--answers", q])
        fa = p["created"][0]
        recs = load_all(cfg)
        expect("a finding minted --answers Q closes Q answered by it, an open sub-question and its task notwithstanding",
               recs[q]["state"] == "answered" and recs[q]["answered_by"] == fa and p["changed"] == [q] and recs[sq]["state"] == "open")
        expect("the notice names every record referring to the closed question, each with its state, a closed one among them, "
               "never the finding the same command minted, and never the idea listing it in consumed_by, a question answered being a natural end",
               set(noticed(p, q)) == {t1, t2, sq} and {"id": t2, "state": "aborted"} in p["notices"][0]["refers"] and fa not in noticed(p, q))
        txt = text_of(cfg, ["note", q, "--body", res])
        expect("a note changes no state and prints no notice", "may need a follow-up" not in txt)
        p = run(["finding", "a second answer", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "--answers", q], ok=False)
        expect("a question answered already is reopened first, the refusal says", f"`flow reopen {q} --reason R` first" in p["problems"][0]["msg"])
        p = run(["finding", "a corollary", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "--ref", q])
        fc = p["created"][0]
        expect("a finding the answering produced references the question", load_all(cfg)[fc]["references"] == [q])
        # evidence is added: the trust raised, a proof formalized (an item whose file is gone is swapped or retired, below)
        run(["evidence", fa, "stated:papers/alpha.md#Theorem 2.1"], ok=False)  # there already
        run(["evidence", fa, "formal:Lib/Foo.lean#nope"], ok=False)
        p = run(["evidence", fa, "formal:Lib/Foo.lean#lemma_L"])
        expect("evidence appends an item it resolves, and the finding's forms grow with it",
               load_all(cfg)[fa]["evidence"] == ["stated:papers/alpha.md#Theorem 2.1", "formal:Lib/Foo.lean#lemma_L"] and p["records"][0]["forms"] == "formal, stated")
        expect("find --form lists the findings carrying a form",
               fa in ids(["find", "--form", "formal"]) and fc in ids(["find", "--form", "stated"]) and f not in ids(["find", "--form", "statistical"]))
        expect("find --form F --form G lists the findings carrying both, and --only those carrying no other",
               fa in ids(["find", "--form", "formal", "--form", "stated"]) and fc not in ids(["find", "--form", "formal", "--form", "stated"])
               and fc in ids(["find", "--form", "stated", "--only"]) and fa not in ids(["find", "--form", "stated", "--only"])
               and fa in ids(["find", "--form", "stated", "--form", "formal", "--only"]) and fa not in ids(["find", "--form", "formal", "--only"]))
        run(["find", "--only"], ok=False)  # --only holds the forms of --form
        qk = new(["question", "Is A true?", "--tag", "conjecture"])
        expect("a conjecture is a question tagged conjecture, found by the tag; a question may stand alone",
               ids(["find", "--tag", "conjecture"]) == [qk] and load_all(cfg)[qk]["references"] == [] and "kind" not in load_all(cfg)[qk].fm)
        run(["remove", qk, "--reason", "only for the find"])
        # an item whose file a later change deleted is swapped or retired, the note keeping what it was
        run(["evidence", fc, "formal:Lib/Foo.lean#lemma_L"])
        run(["evidence", fc, "--replace", "formal:Lib/Foo.lean#lemma_L", "statistical:probes/nothing.py"], ok=False)  # the new one resolved
        run(["evidence", fc, "--replace", "formal:Lib/Foo.lean#lemma_Z", "statistical:probes/p.py"], ok=False)  # not among the items
        run(["evidence", fc, "--replace", "formal:Lib/Foo.lean#lemma_L", "stated:papers/alpha.md#Theorem 2.1"], ok=False)  # there already
        run(["evidence", fc, "stated:papers/alpha.md#Theorem 2.1", "--retire", "formal:Lib/Foo.lean#lemma_L", "--reason", "r"], ok=False)  # one way at a time
        p = run(["evidence", fc, "--replace", "formal:Lib/Foo.lean#lemma_L", "statistical:probes/p.py"])
        expect("evidence --replace swaps the item in place and notes it in the body",
               load_all(cfg)[fc]["evidence"] == ["stated:papers/alpha.md#Theorem 2.1", "statistical:probes/p.py"]
               and f"{today} — evidence `formal:Lib/Foo.lean#lemma_L` replaced by `statistical:probes/p.py`" in load_all(cfg)[fc].body
               and not p["notices"])
        run(["evidence", fc, "--retire", "statistical:probes/p.py"], ok=False)  # no reason
        run(["evidence", fc, "--reason", "gone"], ok=False)  # a reason alone
        run(["evidence", fc, "--retire", "statistical:probes/q.py", "--reason", "gone"], ok=False)  # not among the items
        run(["evidence", fc, "--retire", "statistical:probes/p.py", "--reason", "the probe was deleted"])
        expect("evidence --retire removes the item and notes the reason in the body",
               load_all(cfg)[fc]["evidence"] == ["stated:papers/alpha.md#Theorem 2.1"]
               and f"{today} — evidence `statistical:probes/p.py` retired: the probe was deleted" in load_all(cfg)[fc].body)
        run(["evidence", fc, "--retire", "stated:papers/alpha.md#Theorem 2.1", "--reason", "gone"], ok=False)  # the last item: V6
        # a hand-edited finding may hold an item twice: one occurrence is acted on, and the last one is never retired
        twice = load_all(cfg)[fc]
        twice.fm["evidence"] = ["stated:papers/alpha.md#Theorem 2.1"] * 2
        twice.path.write_text(render(twice.fm, twice.body), encoding="utf-8")
        run(["evidence", fc, "--retire", "stated:papers/alpha.md#Theorem 2.1", "--reason", "r"])
        expect("evidence --retire of an item held twice removes one occurrence and leaves the other",
               load_all(cfg)[fc]["evidence"] == ["stated:papers/alpha.md#Theorem 2.1"])
        run(["evidence", fc, "--retire", "stated:papers/alpha.md#Theorem 2.1", "--reason", "r"], ok=False)  # the one left: V6
        twice = load_all(cfg)[fc]
        twice.fm["evidence"] = ["stated:papers/alpha.md#Theorem 2.1"] * 2
        twice.path.write_text(render(twice.fm, twice.body), encoding="utf-8")
        run(["evidence", fc, "--replace", "stated:papers/alpha.md#Theorem 2.1", "statistical:probes/p.py"])
        expect("evidence --replace of an item held twice swaps one occurrence only",
               load_all(cfg)[fc]["evidence"] == ["statistical:probes/p.py", "stated:papers/alpha.md#Theorem 2.1"])
        run(["evidence", fc, "--retire", "statistical:probes/p.py", "--reason", "back to the one item"])
        run(["remove", t3, "--reason", "not needed"])
        i2 = new(["idea", "a second idea"])
        q3 = new(["question", "Q2", "--ref", i2])
        run(["consume", i2])
        run(["rank", q3, "1"])
        run(["set", q3, "title", "Q2, put sharper", "--note", "the owner's words"])
        recs = load_all(cfg)
        expect("a title set keeps what it read in the body, dated, with the words given for the change",
               recs[q3]["title"] == "Q2, put sharper" and f"{today} — title set; it read: `Q2`. the owner's words" in recs[q3].body)
        was = recs[q3]["summary"]
        run(["set", q3, "summary", "Q2, asked more sharply, to decide the branch.", "--note", "the owner's words"])
        recs = load_all(cfg)
        expect("a summary set keeps nothing of what it read, and --note appends `summary set: N`",
               recs[q3]["summary"] == "Q2, asked more sharply, to decide the branch." and was not in recs[q3].body
               and f"{today} — summary set: the owner's words" in recs[q3].body and "summary set; it read" not in recs[q3].body)
        run(["set", q3, "summary", "none"])
        expect("`none` clears a summary", load_all(cfg)[q3]["summary"] is None)
        run(["set", q3, "title", "none"], ok=False)  # a title is never empty
        run(["set", q3, "title", "   "], ok=False)
        run(["set", q3, "title", "x" * 101], ok=False)
        run(["set", q3, "summary", "x" * 501], ok=False)
        run(["set", q3, "summary", "two\nlines"], ok=False)
        run(["set", q3, "summary", "a summary", "--to-summary"], ok=False)  # --to-summary goes with a title set
        run(["set", q3, "title", "Q2, put sharper still", "--to-summary"])
        recs = load_all(cfg)
        expect("`set ID title NEW --to-summary` makes what the title read the summary and writes no note of it",
               recs[q3]["title"] == "Q2, put sharper still" and recs[q3]["summary"] == "Q2, put sharper"
               and recs[q3].body.count("title set; it read") == 1)
        before = tree()
        p = run(["set", q3, "title", "Q2, once more", "--to-summary"], ok=False)
        expect("--to-summary is refused where the record has a summary, and a refused set leaves the tree as it was",
               "has a summary already" in p["problems"][0]["msg"] and tree() == before)
        run(["set", q3, "summary", "none"])
        wide = load_all(cfg)[q3]
        wide.fm["title"] = "w" * 501  # a title of an older model's, over the summary's limit: written by hand
        wide.path.write_text(render(wide.fm, wide.body), encoding="utf-8")
        p = run(["set", q3, "title", "Q2, short", "--to-summary"], ok=False)
        expect("--to-summary is refused where what the title read is over the summary's limit",
               "501 characters" in p["problems"][0]["msg"] and "500" in p["problems"][0]["msg"] and load_all(cfg)[q3]["summary"] is None)
        run(["set", q3, "title", "Q2, put sharper"])
        for old_title, span in (("Read <word> as the tag", "`Read <word> as the tag`"),
                                ("Run `make test`. Then `make lint` passes", "``Run `make test`. Then `make lint` passes``"),
                                ("Ends with a tick `x`", "`` Ends with a tick `x` ``"),
                                ("Quote a whole sentence. Then another one", "`Quote a whole sentence. Then another one`")):
            run(["set", q3, "title", old_title])
            run(["set", q3, "title", "Q2, put sharper", "--note", "reworded"])
            body_ = load_all(cfg)[q3].body
            expect(f"planted: a title set writes what it read in a code span ({span}), the fence one longer than the longest run, padded at a tick; "
                   "the write passes the linter and the reflow leaves it on one line",
                   f"title set; it read: {span}. reworded" in body_ and not reflow_misses(cfg, body_))
        for gone in ("criterion", "kill", "rider", "serves", "kind", "depends_on", "horizon", "dod", "why_now"):
            p = run(["set", q3, gone, "x"], ok=False)
            expect(f"set refuses {gone}, a field no longer, and says the way it goes now", "`flow " in p["problems"][0]["msg"])
        run(["set", q3, "size", "huge"], ok=False)  # not a size
        run(["set", q3, "state", "answered"], ok=False)  # a transition's field
        q4 = new(["question", "Q to park", "--ref", new(["idea", "an idea to park"])])
        run(["rank", q4, "2"])
        was = load_all(cfg)[q4]["checked"]
        p = run(["park", q4, "--reason", "waiting"], ok=False)
        refusal = ("park takes --revival: what would bring the card back; where that is the person's word, "
                   "--revival \"on the owner's word\" --tag revival-owner")
        expect("a park with no --revival is refused in the script's own words, the question left as it was, not by the parser",
               p["problems"][0]["msg"] == refusal and load_all(cfg)[q4]["parked"] is None and load_all(cfg)[q4]["checked"] == was)
        p = run(["park", q4, "--reason", "waiting", "--revival", "   "], ok=False)
        expect("a park with a blank --revival is refused the same way", p["problems"][0]["msg"] == refusal and load_all(cfg)[q4]["parked"] is None)
        rc, _ = dispatched(cfg, ["park", q4, "--reason", "waiting", "--revival", "the data lands"], today="2026-09-26", as_json=True, quiet=True)
        expect("park on a question refreshes its checked date, a judgment about one record", rc == 0 and load_all(cfg)[q4]["checked"] == "2026-09-26" != was)
        raw = load_all(cfg)[q4]
        raw.fm.update({"checked": today, "parked": {**raw["parked"], "date": today}})
        raw.path.write_text(render(raw.fm, raw.body), encoding="utf-8")
        p = run(["park", q4, "--reason", "waiting", "--revival", "the data lands"], ok=False)  # the reason and the revival as they stand
        expect("a restate with the reason and the revival as they stand is refused as nothing to change", "nothing to change" in p["problems"][0]["msg"])
        p = run(["park", q4, "--reason", "waiting longer"], ok=False)
        expect("a restate with no --revival is refused too: none clears a revival by omission",
               p["problems"][0]["msg"] == refusal and load_all(cfg)[q4]["parked"]["revival"] == "the data lands")
        rc, _ = dispatched(cfg, ["park", q4, "--reason", "waiting longer", "--revival", "when the data lands"], today="2026-09-27", as_json=True, quiet=True)
        raw = load_all(cfg)[q4]
        expect("park on a card parked already restates it: the reason and the revival replaced, the parking date kept, one dated note saying what they read, "
               "and the question's checked set to the day",
               rc == 0 and raw["parked"] == {"date": today, "reason": "waiting longer", "revival": "when the data lands"} and raw["checked"] == "2026-09-27"
               and raw.body.rstrip().endswith("2026-09-27 — park restated; the reason read: waiting; the revival read: the data lands"))
        rc, _ = dispatched(cfg, ["park", q4, "--reason", "waiting longer", "--revival", "when it lands"], today=today, as_json=True, quiet=True)
        expect("a second restate notes what the first one set, the note kept in order",
               rc == 0 and load_all(cfg)[q4].body.rstrip().endswith(f"{today} — park restated; the reason read: waiting longer; the revival read: when the data lands")
               and load_all(cfg)[q4].body.count("park restated") == 2)
        txt = text_of(cfg, ["park", q4, "--reason", "waiting", "--revival", "when it lands"])
        expect("a restate's line is a park's, with the kept date: `changed ID (open, parked since DATE; path) — Title`, then the index",
               txt.startswith(f"changed {q4} (open, parked since {today}; ") and txt.rstrip().endswith("index refreshed: " + rel(cfg, cfg.index)) and f" — Q to park\n" in txt)
        txt = text_of(cfg, ["find", "--parked"])
        expect("a list keeps the bare word: `flow find` shows `parked` with no date", f"{q4} | open (parked) | Q to park" in txt and "since" not in txt)
        run(["block", q4, "--on", q3, "--reason", "needs its answer"])
        run(["block", q4, "--on", "the release", "--reason", "again"], ok=False)  # blocked already, q3 open
        run(["block", q3, "--on", f, "--reason", "r"], ok=False)  # a finding is waited on by nothing
        run(["block", q3, "--on", q3, "--reason", "r"], ok=False)  # itself
        p = run(["block", q3, "--on", q, "--reason", "r"], ok=False)  # answered: it would never hold
        expect("a block on a record already settled is refused: it would never hold", "would never hold" in p["problems"][0]["msg"])
        run(["block", q3, "--on", today, "--reason", "r"], ok=False)  # a date not after today
        p = run(["block", q3, "--on", "2026-02-30", "--reason", "r"], ok=False)  # of the shape of a date, and no day of the calendar
        expect("a block on an item of the shape YYYY-MM-DD that is no day of the calendar is refused, not read as words",
               "is no day of the calendar" in p["problems"][0]["msg"] and load_all(cfg)[q3]["blocked_by"] is None)
        run(["block", q3, "--on", "the release of 2026-02-30", "--reason", "r"])  # words that merely contain a date stay words
        run(["unblock", q3])
        tz = new(["task", "a task to tag and note"])
        for verb in (["park", q3], ["block", q3, "--on", "the release"], ["remove", tz], ["abort", t1], ["reopen", q]):
            run(verb + ["--reason", "  "], ok=False)  # a reason is words, refused here and not left to V15
        for verb in (["park", q3], ["remove", tz], ["reopen", q]):
            p = run(verb + ["--reason", "REASON"], ok=False)  # the placeholder of the printed forms
            expect(f"{verb[0]} refuses `--reason REASON` as the placeholder", "placeholder" in p["problems"][0]["msg"])
            expect(f"{verb[0]} refuses `--reason REASON` with exit 2", dispatch(cfg, minted(verb + ["--reason", "REASON"], False), today=today, as_json=True, quiet=True)[0] == 2)
        run(["block", q3, "--on", "the release", "--reason", "REASON given by the owner"])  # words that merely contain the placeholder stay a reason
        run(["unblock", q3])
        # a record's tags changed after its mint, and a body appended to without its file name
        run(["tag", tz, "+upkeep"])
        run(["tag", tz, "+chore", "-upkeep", "+chore"])
        expect("tag adds and removes, the other tags kept in their order", load_all(cfg)[tz]["tags"] == ["chore"])
        for bad in ([], ["-upkeep"], ["+a", "-a"], ["chore"], ["+"], ["+chore"]):
            run(["tag", tz] + bad, ok=False)  # nothing, a tag it lacks, both ways, no sign, no word, there already
        (root / "note.md").write_text("A remark on it.\nIt has two sentences.\n")
        run(["note", tz, "--body", str(root / "note.md")])
        expect("note appends a file's text to the body under the date", load_all(cfg)[tz].body.endswith(f"{today} — note:\n\nA remark on it.\nIt has two sentences.\n"))
        (root / "note.md").write_text("\n")
        run(["note", tz, "--body", str(root / "note.md")], ok=False)  # an empty note
        # `-` reads a body from the standard input, so a one-off body needs no scratch file
        with contextlib.redirect_stdout(io.StringIO()):
            saved_in, sys.stdin = sys.stdin, io.StringIO("Read from the standard input.\n")
            try:
                run(["note", tz, "--body", "-"])
                sys.stdin = io.StringIO("An idea's body from a pipe.\n")
                piped = new(["idea", "an idea with a piped body", "--body", "-"])
            finally:
                sys.stdin = saved_in
        expect("--body - reads the body from the standard input, a note's and a mint's",
               load_all(cfg)[tz].body.endswith("note:\n\nRead from the standard input.\n")
               and "An idea's body from a pipe." in load_all(cfg)[piped].body)
        run(["idea", "an idea whose body is words", "--body", "words, not a file"], ok=False)
        expect("every --body that reads a file says FILE in its help, and `-`",
               all(act.metavar == "FILE" and "-" in (act.help or "") for sub in build_parser()._subparsers._group_actions[0].choices.values()
                   for act in sub._actions if "--body" in act.option_strings or "--resolution" in act.option_strings))
        mints = [sub for name, sub in build_parser()._subparsers._group_actions[0].choices.items()
                 if name in ("idea", "question", "task", "finding", "goal", "direction")]
        expect("every mint's help names the title's and the summary's limits, the defaults and where flow.toml sets another",
               len(mints) == 6 and all(f"{TITLE_MAX} characters" in act.help and "title_max" in act.help
                                       for sub in mints for act in sub._actions if act.dest == "title")
               and all(f"{SUMMARY_MAX} characters" in act.help and "summary_max" in act.help
                       for sub in mints for act in sub._actions if "--summary" in act.option_strings))
        # the references after a mint: added and removed, any record in any state, with tag's refusals
        run(["ref", tz, "+" + q])
        for bad in ([], ["+" + q], ["-" + q3], ["+" + tz], ["+idea-0999"], ["+" + q3, "-" + q3], [q3]):
            run(["ref", tz] + bad, ok=False)  # nothing, held, not held, itself, no such record, both ways, no sign
        run(["ref", tz, "+" + q3, "-" + q])
        p = run(["ref", q3, "-" + i2], ok=False)
        expect("ref adds and removes references, and refuses to remove the last card a consumed idea lists, with the way out",
               load_all(cfg)[tz]["references"] == [q3] and f"{i2} is consumed and {q3} is the last card it lists: `flow reopen {i2} --reason R` first"
               in p["problems"][0]["msg"] and load_all(cfg)[i2]["consumed_by"] == [q3])
        p = run(["ref", tz, "+" + i2])
        expect("ref +IDEA lists the record in the idea's consumed_by, a consumed idea's as an open one's, and reports both records changed",
               load_all(cfg)[i2]["consumed_by"] == [q3, tz] and load_all(cfg)[i2]["state"] == "consumed" and p["changed"] == [tz, i2])
        p = run(["ref", q3, "-" + i2])
        expect("ref -IDEA removes the record from the idea's consumed_by, a consumed idea keeping one card at least",
               load_all(cfg)[i2]["consumed_by"] == [tz] and load_all(cfg)[q3]["references"] == [] and p["changed"] == [q3, i2])
        run(["ref", tz, "-" + i2], ok=False)  # the last card of a consumed idea
        run(["ref", q3, "+" + i2])
        run(["ref", tz, "-" + i2])
        expect("the mirror holds whatever the idea's state: a card added to a consumed idea is listed, one removed is not",
               load_all(cfg)[i2]["consumed_by"] == [q3] and load_all(cfg)[tz]["references"] == [q3])
        run(["ref", tz, "-" + q3])
        # a block on several things, a record, a date written alone and words holding a date, each told apart exactly
        run(["block", tz, "--on", q3, "--on", q3, "--reason", "r"], ok=False)  # one thing twice
        run(["block", tz, "--on", q3, "--on", f, "--reason", "r"], ok=False)  # a finding among them
        run(["block", tz, "--on", q3, "--on", "2026-10-01", "--on", "the release of 2026-10-01", "--reason", "needs all three"])
        recs = load_all(cfg)
        p = run(["show", q3])
        expect("a block keeps a list, each record among them a back-reference, found by --refers, the index's wait naming all",
               recs[tz]["blocked_by"]["on"] == [q3, "2026-10-01", "the release of 2026-10-01"]
               and tz in [x["id"] for x in p["backlinks"].get("blocked_by", [])] and tz in ids(["find", "--refers", q3])
               and f"blocked on {q3}, 2026-10-01, the release of 2026-10-01" in cfg.index.read_text(encoding="utf-8"))
        expect("an item is a record by an id's shape, a date written alone and a day of the calendar, else words",
               [blocker_kind(cfg, recs, x) for x in (q3, "task-0999", "2026-10-01", "2026-02-30", "the release of 2026-10-01")]
               == ["record", "record", "date", "words", "words"])
        p = run(["unblock", tz, "--on", "the release"], ok=False)
        expect("unblock --on takes an item as written, and names the items the block holds", "2026-10-01" in p["problems"][0]["msg"])
        run(["unblock", tz, "--on", "the release of 2026-10-01", "--note", "it is out"])
        recs = load_all(cfg)
        expect("unblock --on removes the one item, the note dated", recs[tz]["blocked_by"]["on"] == [q3, "2026-10-01"]
               and f"{today} — unblocked the release of 2026-10-01: it is out" in recs[tz].body)
        later = "2026-10-02"
        rc, pl = dispatched(cfg, ["draw", tz, "--owner", "root"], today=later, as_json=True, quiet=True)
        expect("blocked is calculated: a date reached holds no more, an open question still does",
               rc == 1 and f"blocked on {q3}" in pl["problems"][0]["msg"] and "2026-10-01" not in pl["problems"][0]["msg"]
               and tz in ids(["find", "--blocked"]) and blocked_now(cfg, recs, recs[tz], later) == [q3])
        run(["unblock", tz])
        run(["tag", tz, "-chore", "+decision"])
        decision = lambda: [x for x in dispatched(cfg, ["doctor"], today=today, as_json=True, quiet=True)[1]["problems"] if "kind: decision" in x["msg"]]
        had = decision()
        run(["park", tz, "--reason", "the owner's choice of route", "--revival", "on the owner's word", "--tag", "revival-owner"])
        expect("the doctor's decision line fires on a ready task tagged decision, and settles once it is parked", had and not decision())
        tags_of = lambda i: list(load_all(cfg)[i]["tags"])
        expect("a park with --tag adds the tag to the card in the same write; the script wrote no phrase of its own, the revival being the words given",
               tags_of(tz) == ["decision", "revival-owner"] and load_all(cfg)[tz]["parked"]["revival"] == "on the owner's word")
        p = run(["park", tz, "--reason", "the owner's choice of route", "--revival", "on the owner's word"])
        expect("a restate that does not give --tag revival-owner again removes it, says so, and the other tags stay; the note names the tag dropped",
               tags_of(tz) == ["decision"] and p["untagged"] == [{"id": tz, "tag": "revival-owner"}]
               and load_all(cfg)[tz].body.rstrip().endswith("park restated; the reason read: the owner's choice of route; the revival read: on the owner's word; tags dropped: revival-owner"))
        txt = text_of(cfg, ["park", tz, "--reason", "the owner's choice of route", "--revival", "on the owner's word", "--tag", "revival-owner", "--tag", "waits"])
        expect("a restate that only adds tags changes something, so it goes through; --tag is repeatable, the tags added in order",
               tags_of(tz) == ["decision", "revival-owner", "waits"] and "untagged" not in txt and f"changed {tz} (open, parked since {today}; " in txt)
        p = run(["park", tz, "--reason", "the owner's choice of route", "--revival", "on the owner's word", "--tag", "revival-owner", "--tag", "waits"], ok=False)
        expect("a restate with reason, revival and tags all as they were is refused", "nothing to change" in p["problems"][0]["msg"] and tags_of(tz) == ["decision", "revival-owner", "waits"])
        later = (dt.date.fromisoformat(today) + dt.timedelta(days=3)).isoformat()
        txt = text_of(cfg, ["park", tz, "--reason", "the route is still the owner's", "--revival", "on the owner's word"], day=later)
        expect("a restate on a later day shows the kept first date, and says in one line under it that the tag revival-owner was removed",
               txt.startswith(f"changed {tz} (open, parked since {today}; ") and "since " + later not in txt
               and f"untagged {tz} (revival-owner removed: the tag belongs to the parking) — a task to tag and note\n" in txt and txt.count("untagged") == 1
               and tags_of(tz) == ["decision", "waits"])
        txt = text_of(cfg, ["park", tz, "--reason", "the route is still the owner's", "--revival", "on the owner's word", "--tag", "revival-owner"], day=later)
        expect("a restate that gives --tag revival-owner again keeps it and says nothing of it",
               tags_of(tz) == ["decision", "waits", "revival-owner"] and "untagged" not in txt)
        txt = text_of(cfg, ["block", tz, "--on", "the release", "--reason", "r"])
        expect("a card parked and blocked reads `parked since DATE, blocked` in the changed line",
               f"changed {tz} (open, parked since {today}, blocked; " in txt)
        run(["unblock", tz])
        txt = text_of(cfg, ["unpark", tz])
        expect("unpark removes the tag revival-owner and says so in one line, under the changed line; the other tags stay, the park is cleared",
               tags_of(tz) == ["decision", "waits"] and load_all(cfg)[tz]["parked"] is None
               and f"untagged {tz} (revival-owner removed: the tag belongs to the parking) — a task to tag and note\n" in txt and txt.count("untagged") == 1)
        run(["park", tz, "--reason", "r", "--revival", "v"])
        p = run(["unpark", tz])
        expect("unpark of a card that carries no revival-owner says nothing of it, and --json has no `untagged`", "untagged" not in p and tags_of(tz) == ["decision", "waits"])
        run(["tag", tz, "-waits"])
        run(["tag", tz, "-decision"])
        stray = load_all(cfg)[tz].path.with_name(tz + "-a-guess.md")
        stray.write_text("A body written beside the record.\n")
        p = run(["check"], ok=False)
        expect("planted: a file named for a record that reads elsewhere → V0 naming the record's path",
               any(x["code"] == "V0" and f"{tz} is {rel(cfg, load_all(cfg, [])[tz].path)}" in x["msg"] and "stray" in x["msg"] for x in p["problems"]))
        stray.unlink()
        run(["remove", tz, "--reason", "it stood here to test tag and note"])
        recs = load_all(cfg)
        expect("a parked and blocked question keeps its rank and both waits", recs[q4]["rank"] == 2
               and recs[q4]["parked"]["reason"] == "waiting" and recs[q4]["blocked_by"] == {"date": today, "on": [q3], "reason": "needs its answer"})
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        expect("the index marks the waits on the ranked list and lists the waiting question apart, with no why-now, first move or rider",
               f"   waits: parked since {today} — waiting" in idx and f"   waits: blocked on {q3}, since {today} — needs its answer" in idx
               and "## Parked or blocked questions" in idx and "why now" not in idx and "first move" not in idx and "Rider" not in idx)
        p = run(["check"])
        expect("check green on the happy path", not p["problems"])
        q5 = new(["question", "Q4"])
        t4 = new(["task", "t", "--ref", q5])
        run(["draw", t4, "--owner", "root"])
        run(["make", t4, "--resolution", res])
        expect("flow make stores the closing day: `closed` holds the date of the command and no reason, and the resolution note is dated the same day",
               load_all(cfg)[t4]["state"] == "done" and load_all(cfg)[t4]["closed"] == {"date": today} and f"{today} — resolution:" in load_all(cfg)[t4].body)
        for bad in ("formal:Lib/Foo.lean#nope", "formal:Lib/Bar.lean#lemma_L", "stated:Lib/Foo.lean#lemma_L", "formal:papers/alpha.md#Theorem 2.1",
                    "nonsense:papers/alpha.md#Theorem 2.1", "papers/alpha.md#Theorem 2.1", "statistical:results/nope.md",
                    "statistical:results/bench.md#BR-9", "benchmark:results/none.csv"):
            run(["finding", "bad", "--evidence", bad, "--ref", t4], ok=False)  # not in the manifest, another module, no document, no form, …
        run(["finding", "bad", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "stated:papers/alpha.md#Theorem 2.1", "--ref", t4], ok=False)  # twice
        p = run(["finding", "fine", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "statistical:results/bench.md#BR-1", "--evidence",
                 "benchmark:results/bench.md", "benchmark:the run of 2026-09", "reference:https://example.org/x", "--ref", t4, "--answers", q5])
        fb = p["created"][0]
        expect("a finding carries a result's row, a form of the project's and a link, its forms the words it carries; --evidence repeats",
               p["records"][0]["forms"] == "benchmark, reference, stated, statistical" and len(load_all(cfg)[fb]["evidence"]) == 5)
        # a composite finding: the parts in references, their evidence its own in the parts' order, each item once
        fshare = new(["finding", "a part sharing an item", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", t4])
        p = run(["finding", "the whole", "--compose", f, fb])
        fw = p["created"][0]
        expect("a composite of two findings names both in references and carries their evidence items in the parts' order",
               load_all(cfg)[fw]["references"] == [f, fb] and load_all(cfg)[fw]["evidence"] == load_all(cfg)[f]["evidence"] + load_all(cfg)[fb]["evidence"]
               and load_all(cfg)[fw]["state"] == "standing")
        p = run(["finding", "the whole, overlapping", "--compose", f, fshare, "--evidence", "stated:papers/alpha.md#FV-1", "reference:https://example.org/y", "--ref", t4])
        fo = p["created"][0]
        expect("a part's item shared by two parts is taken once, --evidence items follow, one a part holds is neither repeated nor refused, --ref comes first",
               load_all(cfg)[fo]["evidence"] == load_all(cfg)[f]["evidence"] + ["reference:https://example.org/y"]
               and load_all(cfg)[fo]["references"] == [t4, f, fshare])
        run(["finding", "the whole, twice", "--compose", f, fshare, "--evidence", "reference:https://example.org/y", "reference:https://example.org/y"], ok=False)  # an item twice is refused as before
        p = run(["finding", "one part", "--compose", f], ok=False)
        expect("--compose with one id is refused", "two findings or more" in p["problems"][0]["msg"])
        run(["finding", "the same part twice", "--compose", f, f], ok=False)
        fgone = new(["finding", "a claim to remove", "--evidence", "stated:papers/alpha.md#FV-1"])
        run(["remove", fgone, "--reason", "found false"])
        p = run(["finding", "with a removed part", "--compose", f, fgone], ok=False)
        expect("a part that is no standing finding is refused, named", fgone in p["problems"][0]["msg"])
        p = run(["finding", "with a task part", "--compose", f, t4], ok=False)
        expect("a part that is no finding is refused, named", t4 in p["problems"][0]["msg"])
        p = run(["finding", "no evidence"], ok=False)
        expect("a finding with neither --evidence nor --compose is refused", "--compose" in p["problems"][0]["msg"] and "--evidence" in p["problems"][0]["msg"])
        (root / "results" / "rates.md").write_text("# Rates\n\n## Measured rates (2026)\n\n```text\n## not a heading\n```\n\n"
                                                   "## Measured rates (2026)\n\n### `R4` and *friends* ##\n")
        run(["evidence", fb, "statistical:results/rates.md#measured-rates-2026", "statistical:results/rates.md#measured-rates-2026-1",
             "reference:results/rates.md#r4-and-friends"])
        expect("a heading's anchor resolves under statistical and reference, a repeated heading numbered as GitHub numbers it",
               "reference:results/rates.md#r4-and-friends" in load_all(cfg)[fb]["evidence"])
        p = run(["evidence", fb, "statistical:results/rates.md#not-a-heading"], ok=False)  # inside a code fence
        expect("an anchor that is no row, statement or heading is refused, the nearest heading named",
               "no row" in p["problems"][0]["msg"] and "#measured-rates-2026" not in p["problems"][0]["msg"])
        p = run(["evidence", fb, "stated:results/rates.md#measured-rate-2026"], ok=False)
        expect("a misspelt heading anchor names the nearest", "the nearest heading's anchor is #measured-rates-2026" in p["problems"][0]["msg"])
        run(["evidence", fb, "reference:results/rates.md#BR-1"], ok=False)  # a row's id, and no such row
        (root / "results" / "gh.md").write_text("---\ntitle: front matter\n---\nRates by\nround\n=====\n\n## _Friends_ and **foes**\n\n"
                                                "## Rates <small>(2026)</small> &amp; `snake_case` __init__\n\n- an item\n---\n")
        expect("a heading's anchor is GitHub's: `_` emphasis and an HTML tag dropped, an entity read, code and an "
               "intraword underscore kept, a setext heading seen, a front matter block and a list item none",
               heading_anchors((root / "results" / "gh.md").read_text()) == ["rates-by-round", "friends-and-foes", "rates-2026--snake_case-init"])
        run(["evidence", fb, "stated:results/gh.md#friends-and-foes", "stated:results/gh.md#rates-by-round"])
        for outside in (str(root / "results" / "rates.md"), "../rates.md", "results/../../rates.md"):
            p = run(["evidence", fb, f"reference:{outside}"], ok=False)
            expect(f"an evidence path outside the tree is refused, though the file is there: {outside}",
                   "outside the tree" in p["problems"][0]["msg"])
        own = root / "own"
        own.mkdir()
        (own / "doc.md").write_text("# Doc\n\n**Law 3.** It holds.\n\nConfirmation 2 holds as well.\n\n§4.2 Rates\n\n| A2 | the round |\n")
        bindings = lambda ev: (own / "flow.toml").write_text("[evidence]\n" + ev)
        bindings('statement_words = ["Law", "Confirmation", "§"]\nrow_id = "[A-Z][0-9]+"\n')
        oc = Config(own)
        rv = lambda item: resolve_evidence(oc, item, {})
        expect("the statement words and the row id a project binds are read, a symbol's number written with no space",
               rv("stated:doc.md#Law 3") is None and rv("stated:doc.md#Confirmation 2") is None and rv("stated:doc.md#§4.2") is None
               and rv("stated:doc.md#A2") is None and "row A9 is not in" in rv("stated:doc.md#A9") and rv("stated:doc.md#Law 4") is not None)
        expect("a statement word the project does not bind is read as a heading's anchor, and fails",
               "no row" in rv("stated:doc.md#Theorem 1") and rv("stated:doc.md#doc") is None)
        for ev, why in (('statement_words = ["Main theorem"]\n', "statement word"), ('row_id = "[A-Z]*"\n', "empty"), ('row_id = "[A-Z"\n', "no regular")):
            bindings(ev)
            try:
                Config(own)
                said = ""
            except Refused as e:
                said = str(e)
            expect(f"flow.toml's {ev.split(' =')[0]} refused: {why}", why in said)
        (own / "flow.toml").write_text("[index]\ndue_within = -1\n")
        try:
            Config(own)
            said = ""
        except Refused as e:
            said = str(e)
        expect("flow.toml's due_within refused: not a number of days", "not a number of days" in said)
        p = run(["question", "Does the paper's bound hold?", "--source", "./papers/alpha.md"])
        qs = p["created"][0]
        recs = load_all(cfg)
        expect("a question minted from a document, no idea first, names it as its source, listed by artifacts and --refers",
               recs[qs]["source"] == "papers/alpha.md" and recs[qs]["references"] == [] and qs in ids(["find", "--refers", "papers/alpha.md"])
               and {"id": qs, "via": "source"} in next(x for x in run(["artifacts"])["artifacts"] if x["path"] == "papers/alpha.md")["records"])
        (cfg.root / "papers" / "draft.md").write_text("# Draft\n", encoding="utf-8")
        qd = run(["question", "Is the draft's claim right?", "--source", "papers/draft.md"])["created"][0]
        (cfg.root / "papers" / "draft.md").unlink()
        gone = next((x for x in run(["artifacts"])["artifacts"] if x["path"] == "papers/draft.md"), None)
        expect("a source that is a path, gone from the tree, stays in the artifacts index as MISSING, as a body link does",
               gone is not None and not gone["exists"] and {"id": qd, "via": "source"} in gone["records"])
        run(["remove", qd, "--reason", "minted for the test"])
        for words in ("arXiv:2301.12345", "v1.2", "notes/none.md"):
            p = run(["idea", "an idea", "--source", words], ok=False)
            expect(f"a source with a path's shape that is not in the tree is refused at mint, words asked for: {words}",
                   "reads as a repository path" in p["problems"][0]["msg"] and "in words" in p["problems"][0]["msg"])
        ia = new(["idea", "an idea from the paper", "--source", "./papers//alpha.md"])
        ib = new(["idea", "an idea from a machine's file", "--source", str(cfg.root / "papers" / "alpha.md")])
        recs = load_all(cfg)
        expect("a source that is a path of the tree is minted root-relative; one outside it is words, never an artifact",
               recs[ia]["source"] == "papers/alpha.md" and ia in ids(["find", "--refers", "papers/alpha.md"])
               and source_path(recs[ib]) is None and not any(x["path"].startswith("/") for x in run(["artifacts"])["artifacts"]))
        run(["remove", ia, "--reason", "minted for the test"])
        run(["remove", ib, "--reason", "minted for the test"])
        run(["remove", qs, "--reason", "minted for the test"])
        run(["index"])
        p = run(["check"])
        expect("a form of the project's with no path is reported unchecked, never failed",
               not p["problems"] and any(f"{fb}: benchmark:the run of 2026-09: unchecked" in w for w in p["warnings"]))
        rt = new(["task", "an upkeep chore", "--tag", "upkeep", "--due", "2026-10-01", "--after", "mint the same chore for the next month"])
        run(["task", "a chore due soon", "--due", "soon"], ok=False)
        p = run(["task", "a chore due in month 13", "--due", "2026-13-01"], ok=False)
        expect("a due date that is no day of the calendar is refused", "is no day of the calendar" in p["problems"][0]["msg"])
        run(["set", rt, "due", "2026-02-30"], ok=False)
        run(["set", rt, "due", "never"], ok=False)
        run(["set", rt, "due", "2026-10-02"])
        run(["set", rt, "after", ""], ok=False)
        run(["set", rt, "size", "small", "--note", "a chore"])
        recs = load_all(cfg)
        expect("set wrote the due date and the size, its note dated as `FIELD set: N`",
               recs[rt]["due"] == "2026-10-02" and recs[rt]["size"] == "small" and f"{today} — size set: a chore" in recs[rt].body)
        lt = new(["task", "a task with no question"])  # any task may stand alone
        tq0 = new(["task", "a task naming an answered question", "--ref", q])  # a reference obliges nothing
        run(["remove", lt, "--reason", "it stood alone to test it"])
        run(["remove", tq0, "--reason", "it stood here to test a reference"])
        # a ready task waits too: parked and blocked at once, and drawn only once neither holds
        run(["park", rt, "--reason", "after the release", "--revival", "the release is out"])
        run(["block", rt, "--on", "the next release", "--reason", "it needs the tag"])
        run(["draw", rt, "--owner", "root"], ok=False)
        run(["unpark", rt, "--note", "the release is out"])
        run(["draw", rt, "--owner", "root"], ok=False)  # still blocked: words hold until removed by hand
        run(["unblock", rt])
        tw = new(["task", "a task it waits on"])
        run(["block", rt, "--on", tw, "--on", "2026-09-30", "--reason", "the task and the day"])
        run(["draw", rt, "--owner", "root"], ok=False)
        run(["remove", tw, "--reason", "settled, so the block holds on the date alone"])
        expect("a record waited on that settles holds the block no more; the date still does", rt in ids(["find", "--blocked"]))
        rc, _ = dispatched(cfg, ["draw", rt, "--owner", "root"], today="2026-09-30", as_json=True, quiet=True)
        expect("on the day, nothing holds: the draw goes through and clears the block", rc == 0 and load_all(cfg)[rt]["blocked_by"] is None)
        dispatched(cfg, ["return", rt, "--note", "the draw was a test"], today="2026-09-30", as_json=True, quiet=True)
        back = load_all(cfg)[rt]  # the draw wrote a started date of a later day than the selftest's today: set back by hand
        back.fm["started"] = None
        back.path.write_text(render(back.fm, back.body), encoding="utf-8")
        run(["park", rt, "--reason", "r", "--revival", "v"])
        run(["unpark", rt])
        p = run(["set", rt, "question", q3], ok=False)
        expect("set names `flow ref` for a field of references", "flow ref" in p["problems"][0]["msg"])
        shallow, deep = set(ids(["find", "--refers", q])), set(ids(["find", "--refers", q, "--deep"]))
        expect("find --refers lists who names a record by any link, the idea listing it in consumed_by included, and --deep who names those",
               {idea, t1, t2, sq, fc} <= shallow and {f, fa, fr} <= deep and f not in shallow)
        expect("find --refers PATH lists the records whose evidence names a repository path", {f, fa, fc, fb} <= set(ids(["find", "--refers", "papers/alpha.md"])))
        run(["find", "--deep"], ok=False)  # --deep follows --refers
        # an idea drawn like a task, worked into other cards as they are minted, consumed once it is fully processed
        wi = new(["idea", "an idea to work"])
        run(["draw", wi, "--owner", "root"])
        run(["draw", wi, "--owner", "root"], ok=False)  # in hand already
        run(["consume", wi], ok=False)  # nothing references it yet
        sub = new(["idea", "a narrower idea", "--ref", wi])
        expect("an idea mints an idea with --ref as it mints a question: the mirror is the same", load_all(cfg)[wi]["consumed_by"] == [sub])
        p = run(["return", wi, "--note", "half worked"])
        expect("an idea put back partly worked lists what it produced so far",
               load_all(cfg)[wi].body.rstrip().endswith(f"returned: half worked; produced so far: {sub}"))
        run(["draw", wi, "--owner", "root"])
        wt = new(["task", "a chore it shows", "--tag", "upkeep", "--ref", wi])
        expect("an idea in a hand lists what it produced while it is open, in the order the references were written",
               load_all(cfg)[wi]["state"] == "open" and load_all(cfg)[wi]["consumed_by"] == [sub, wt])
        txt = text_of(cfg, ["consume", wi])
        recs = load_all(cfg)
        expect("an idea consumed is closed by its own act, consumed_by kept as it was, the hand cleared, and no notice printed",
               recs[wi]["state"] == "consumed" and recs[wi]["consumed_by"] == [sub, wt] and recs[wi]["owner"] is None and recs[wi]["drawn"] is None
               and f"changed {wi}" in txt and "may need a follow-up" not in txt)
        run(["draw", wi, "--owner", "root"], ok=False)  # consumed
        run(["consume", wi], ok=False)  # consumed already
        p = run(["reopen", wi, "--reason", "one more thing in it"])
        recs = load_all(cfg)
        expect("a consumed idea is reopened: open again, consumed_by kept, a dated note keeping that it was consumed, and the notice naming the cards that name it",
               recs[wi]["state"] == "open" and recs[wi]["consumed_by"] == [sub, wt] and recs[wi].body.rstrip().endswith(f"{today} — reopened: one more thing in it; it was consumed")
               and set(noticed(p, wi)) == {sub, wt})
        run(["reopen", wi, "--reason", "again"], ok=False)  # open already
        run(["consume", wi])
        # the notice reads consumed_by only where a card the idea produced ends badly or comes back
        iN = new(["idea", "an idea for the notice"])
        qN = new(["question", "QN", "--ref", iN])
        tN, tM, tO = (new(["task", name, "--ref", iN]) for name in ("TN", "TM", "TO"))
        fN = new(["finding", "FN", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", iN])
        expect("every mint with --ref IDEA lists the card in the idea's consumed_by", load_all(cfg)[iN]["consumed_by"] == [qN, tN, tM, tO, fN])
        p = run(["wrong", qN, "--reason", "badly put"])
        expect("a question closed wrong names the idea that produced it", noticed(p, qN) == [iN])
        p = run(["reopen", qN, "--reason", "after all"])
        expect("a question reopened names the idea that produced it", noticed(p, qN) == [iN])
        p = run(["park", qN, "--reason", "r", "--revival", "v"])
        expect("a question parked names no idea", noticed(p, qN) == [])
        run(["unpark", qN])
        p = run(["remove", qN, "--reason", "r"])
        expect("a question removed names the idea that produced it", noticed(p, qN) == [iN])
        run(["draw", tN, "--owner", "root"])
        run(["return", tN, "--note", "back for a moment"])
        run(["draw", tN, "--owner", "root"])
        p = run(["abort", tN, "--reason", "r"])
        expect("a task aborted names the idea that produced it", noticed(p, tN) == [iN])
        p = run(["remove", tM, "--reason", "r"])
        expect("a task removed names the idea that produced it", noticed(p, tM) == [iN])
        run(["draw", tO, "--owner", "root"])
        p = run(["make", tO, "--resolution", res])
        expect("a task done names no idea", noticed(p, tO) == [])
        p = run(["remove", fN, "--reason", "r"])
        expect("a finding removed names the idea that produced it", noticed(p, fN) == [iN])
        qO = new(["question", "QO", "--ref", iN])
        p = run(["finding", "FO", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", iN, "--answers", qO])
        expect("a question answered names no idea, and the mint reports the idea changed beside the question it closed",
               p["notices"] == [] and p["changed"] == [qO, iN])
        run(["consume", iN])
        txt = text_of(cfg, ["finding", "FP", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", iN])
        expect("a card minted from a consumed idea is listed in its consumed_by all the same, and a finding answering no question prints no closing line",
               f"changed {iN}" in txt and " closed " not in txt and load_all(cfg)[iN]["state"] == "consumed" and len(load_all(cfg)[iN]["consumed_by"]) == 8)
        iR = new(["idea", "an idea to remove"])
        cR = new(["task", "TR", "--ref", iR])
        p = run(["remove", iR, "--reason", "dropped partly worked"])
        expect("an idea removed names the cards that name it, and keeps what it produced",
               noticed(p, iR) == [cR] and load_all(cfg)[iR]["consumed_by"] == [cR])
        p = run(["reopen", iR, "--reason", "r"], ok=False)
        expect("a removed idea stays final, the refusal saying where it is restored from", "restored from git" in p["problems"][0]["msg"])
        run(["tag", iN, "+do-not-reopen"])
        p = run(["reopen", iN, "--reason", "r"], ok=False)
        expect("the tag do-not-reopen holds for an idea as for a question", "do-not-reopen" in p["problems"][0]["msg"])
        run(["tag", iN, "-do-not-reopen"])
        run(["reopen", tN, "--reason", "r"], ok=False)  # a task is not reopened
        run(["remove", sub, "--reason", "folded into the chore"])
        sub2 = new(["idea", "an idea referring to a removed one", "--ref", sub])
        expect("a removed record may be referenced: nothing is deleted, and nothing is refused for it", load_all(cfg)[sub2]["references"] == [sub])
        run(["remove", sub2, "--reason", "it stood here to test a reference"])
        run(["remove", sub, "--reason", "again"], ok=False)
        expect("find leaves a removed record out unless asked by its state or its id",
               sub not in ids(["find", "--type", "idea"]) and sub in ids(["find", "--state", "removed"]) and ids(["find", "--id", sub]) == [sub])
        # wrong and impossible, each a settled closing listed as such
        qw = new(["question", "Is the empty sum odd?"])
        run(["wrong", qw, "--reason", "parity is not defined for it"])
        qi = new(["question", "Does it halt?"])
        run(["impossible", qi, "--by", q], ok=False)  # not a finding
        fs = sorted(r.id for r in load_all(cfg).values() if r.type == "finding")
        run(["impossible", qi, "--by", fs[0]])
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        expect("wrong and impossible are listed as settled, a removed record nowhere",
               f"`{qw}` — Is the empty sum odd? [wrong]" in idx and f"`{qi}` — Does it halt? [impossible]" in idx and sub not in idx)
        heap = new(["idea", "an idea for the heap"])
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        shelf = [r for r in load_all(cfg).values() if r.type == "idea" and r["state"] == "open" and not r["owner"]]
        expect("the index's Heap says of each open idea it lists whether it is fresh or what it produced, and counts the fresh ones",
               f"{len(shelf)} open ideas, {sum(not r['consumed_by'] for r in shelf)} fresh; oldest:" in idx
               and f"- `{idea}` — an idea [{today}, test, produced 1]" in idx and "no source, fresh]" in idx)
        # the reference library, asked through its `keys` answer (a stub stands for it here)
        stub = root / "lib_stub.py"
        stub.write_text('import json\nprint(json.dumps({"ok": True, "cite_prefix": "lib:", "cards": '
                        '{"jen1990": {"state": "registered", "grade": "parts", "extracts": ["lemma"]}, '
                        '"aside": {"state": "excluded", "grade": "unread"}}, "problems": []}))\n')
        cfg.library_cmd = [sys.executable, str(stub)]
        run(["idea", "an idea citing lib:jen1990 twice over, lib:jen1990, and lib:aside"])
        for bad in ("peer-reviewed:nobody2000", "peer-reviewed:jen1990#theorem9", "peer-reviewed:Jen 1990"):
            run(["finding", "bad", "--evidence", bad, "--ref", t4], ok=False)  # no such card, no such extract, a key not words
        fp = new(["finding", "as Jen shows", "--evidence", "peer-reviewed:jen1990#lemma", "--ref", t4])
        run(["index"])
        p = run(["check"])
        expect("check green with a cited key the library holds and a peer-reviewed item it holds", not p["problems"])
        expect("the coverage counts the cited keys by grade and the excluded ones",
               p["coverage"]["library"] == {"cited": 2, "records": 1, "grades": {"parts": 1, "unread": 1}, "excluded": 1})
        txt = text_of(cfg, ["check"])
        expect("check says in words how many keys the records cite, and which route answered for formal and what the register bounds",
               "library: 2 key(s) cited from the records" in txt and "resolver formal via flow.toml's [evidence.resolvers]" in txt
               and f"probe evidence via {cfg.probes}" in txt and p["coverage"]["resolvers"] == {"formal": "via flow.toml's [evidence.resolvers]"}
               and "manifest" not in p["coverage"])
        keep = cfg.probes
        cfg.probes = "probes/gone.md"
        txt = text_of(cfg, ["check"])
        cfg.probes = keep
        expect("check says a bound register that is absent is not found, not that none is bound",
               "probe evidence unchecked (register probes/gone.md not found)" in txt and "no register bound" not in txt)
        # the resolver: asked once for every item of its form, and one that does not answer is one problem, no record's
        log = root / "resolver.log"
        log.unlink(missing_ok=True)
        p = run(["check"])
        asked = [json.loads(ln) for ln in log.read_text().splitlines()]
        expect("check asks the formal resolver once, with every formal item of the records on its standard input",
               len(asked) == 1 and set(asked[0]) >= {"Lib/Foo.lean#lemma_L"} and len(asked[0]) == len(set(asked[0])) and not p["problems"])
        log.unlink()
        run(["evidence", fa, "formal:Lib/Bar.lean#lemma_B"])
        expect("a mint asks the resolver once, for the items it mints", [json.loads(ln) for ln in log.read_text().splitlines()] == [["Lib/Bar.lean#lemma_B"]])
        run(["evidence", fa, "--retire", "formal:Lib/Bar.lean#lemma_B", "--reason", "it was a test of the resolver"])
        for mode, said in (("exit1", "exit 1"), ("raise", "(ValueError: boom)"), ("say", "(COULD NOT CHECK: no lake)"),
                           ("nojson", "Expecting value"), ("skip", "no answer for")):
            (root / "resolver.mode").write_text(mode)
            p = run(["check"], ok=False)
            ours = [x for x in p["problems"] if x["code"] == "V6"]
            expect(f"a resolver that does not answer ({mode}) is one V6 problem with no record, the formal items unchecked",
                   len(ours) == 1 and ours[0]["id"] is None and ours[0]["msg"].startswith("the resolver for formal did not answer: ") and said in ours[0]["msg"]
                   and "Traceback" not in ours[0]["msg"] and "first line" not in ours[0]["msg"]
                   and any("formal:Lib/Foo.lean#lemma_L: unchecked: the resolver for formal did not answer" in w for w in p["warnings"]))
            expect(f"a mint passes a formal item as unchecked while the resolver does not answer ({mode})",
                   resolve_evidence(cfg, "formal:Lib/Foo.lean#nope", {}).startswith("unchecked: the resolver for formal did not answer: "))
            txt = text_of(cfg, ["check"])
            expect(f"the coverage line says the route did not answer ({mode})", "formal unchecked (did not answer: " in txt)
        (root / "resolver.mode").write_text("v2")
        p = run(["check"])
        expect("an answer in a protocol this flow does not read leaves the items unchecked with that reason, and no problem",
               not p["problems"] and any("answered in protocol 2, which this flow does not read (it reads 1)" in w for w in p["warnings"])
               and p["coverage"]["resolvers"]["formal"].startswith("unchecked (the resolver for formal answered in protocol 2"))
        run(["finding", "unchecked", "--evidence", "formal:Lib/Foo.lean#nope", "--ref", t4])  # the mint passes it unchecked
        (root / "resolver.mode").unlink()
        fu = [r.id for r in load_all(cfg).values() if r.type == "finding" and "formal:Lib/Foo.lean#nope" in (r["evidence"] or [])][0]
        p = run(["check"], ok=False)
        expect("an item that passed unchecked is refused once the resolver answers", any(x["id"] == fu and x["code"] == "V6" and "`nope` is not in the manifest" in x["msg"] for x in p["problems"]))
        run(["remove", fu, "--reason", "a test of the unchecked mint"])
        cfg.resolvers["formal"] = ([], "disabled in flow.toml's [evidence.resolvers]")
        expect("a resolver turned off leaves formal evidence unchecked, said in the coverage",
               resolve_evidence(cfg, "formal:Lib/Foo.lean#lemma_L", {}).startswith("unchecked: no resolver for formal (disabled")
               and "formal unchecked (disabled in flow.toml's [evidence.resolvers])" in text_of(cfg, ["check"]))
        cfg.resolvers["formal"] = ([sys.executable, "resolver.py"], "flow.toml's [evidence.resolvers]")

        # goals: formed by the owner, served by questions, reached or given up
        (root / "reach.md").write_text("Reached means B is proved, before the talk.\n")
        g = new(["goal", "Reach B", "--ref", d, "--body", str(root / "reach.md")])
        recs = load_all(cfg)
        expect("a goal references the direction it was produced along, which stays open, and its body says what reached means",
               recs[g]["references"] == [d] and recs[d]["state"] == "open" and "Reached means" in recs[g].body)
        qg = new(["question", "Qg", "--ref", new(["idea", "an idea for the goal"]), "--serves", g])
        run(["question", "Qx", "--serves", "goal-0099"], ok=False)
        run(["rank", qg, "3"])
        run(["serves", q4, "+" + g])
        for bad in ([], ["+" + g], ["-" + d], ["+" + q], ["+" + g, "-" + g]):
            run(["serves", q4] + bad, ok=False)  # nothing, held, not held, a question, both ways
        run(["serves", q, "+" + g], ok=False)  # an answered question: what it served stays as history
        run(["serves", rt, "+" + g], ok=False)  # a task serves through the question it references
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        expect("the index lists the due task first, each goal and direction by its title with the questions serving it, "
               "and what a ranked question serves",
               idx.index("## Due") < idx.index("## Next (ranked)") and f"`{rt}` — an upkeep chore [due 2026-10-02]" in idx
               and f"## Goals\n\n- `{g}` — Reach B\n  - `{q4}` — Q to park\n  - `{qg}` — Qg\n" in idx
               and f"## Directions\n\n- `{d}` — Bridge [{today}]\n  - no open question serves it\n" in idx and f"   serves: {g}" in idx)
        expect("flow directions renders the open directions as the owner's list",
               f"- **Bridge** ({today}, `{d}`) — The bridge between A and B." in run(["directions"])["text"])
        p = run(["giveup", g, "--reason", "B is out of reach this year"])
        recs = load_all(cfg)
        expect("a goal given up clears nothing on its questions, which keep it and their ranks, and the notice names them",
               recs[g]["state"] == "given_up" and recs[g]["closed"] == {"date": today, "reason": "B is out of reach this year"}
               and recs[qg]["serves"] == [g] and recs[q4]["serves"] == [g] and recs[qg]["rank"] == 3
               and set(noticed(p, g)) == {q4, qg} and "released" not in p)
        run(["ref", rt, "+" + q4])
        txt = text_of(cfg, ["unpark", q4])
        expect("unpark prints the notice under the changed line, in the owner's words, a referring record that is not removed, "
               "and not the idea that produced the question, an unpark being no end or return of it",
               f"changed {q4} (" in txt and f"  refers to it, may need a follow-up:\n    {rt} (open){dash_title(load_all(cfg), rt)}\n" in txt.split(f"changed {q4}", 1)[1]
               and load_all(cfg)[q4]["references"][0] not in txt)
        run(["ref", rt, "-" + q4])
        raw = load_all(cfg)[q4]
        raw.fm["parked"] = {"date": today, "reason": "waiting", "revival": None}
        raw.path.write_text(render(raw.fm, raw.body), encoding="utf-8")
        run(["reach", g, "--reason", "r"], ok=False)  # given up already
        run(["serves", qg, "-" + g])
        run(["serves", qg, "+" + g], ok=False)  # not open
        run(["serves", q4, "-" + g])
        g2 = new(["goal", "Reach C", "--summary", "C, the destination after B, which the person named."])
        run(["serves", qg, "+" + g2])
        run(["set", g2, "title", "Reach C, formalized", "--note", "the owner: \"a proof on paper is not enough\""])
        body = load_all(cfg)[g2].body
        expect("a goal's title set leaves what it read in the body, dated, with the owner's words",
               f"{today} — title set; it read: `Reach C`. the owner: \"a proof on paper is not enough\"" in body)
        run(["reach", g2, "--reason", f"C is proved, {fa}"])
        recs = load_all(cfg)
        expect("a goal reached carries its date and what shows it", recs[g2]["state"] == "reached" and recs[g2]["closed"]["reason"] == f"C is proved, {fa}")
        run(["serves", qg, "-" + g2])
        # a direction dropped by the owner; a question keeps what it served
        qd = new(["question", "Qd", "--ref", new(["idea", "an idea for the bridge"]), "--serves", d])
        p = run(["drop", d, "--reason", "the bridge is crossed"])
        recs = load_all(cfg)
        expect("a direction dropped clears nothing on its questions, and the notice names who refers to it, a closed one among them",
               recs[d]["state"] == "closed" and recs[qd]["serves"] == [d] and recs[q]["serves"] == [d] and {qd, q, g} <= set(noticed(p, d)))
        run(["question", "Qz", "--serves", d], ok=False)
        run(["serves", qd, "-" + d])
        d2 = new(["direction", "Second"])
        text = run(["directions"])["text"]
        expect("flow directions lists the open directions alone", d not in text and d2 in text)
        # the tag report and the artifacts index
        p = run(["tags"])
        expect("tags lists each tag with its records, then the untagged, a removed record in neither",
               p["tags"]["research"] == [t1, t2] and p["tags"]["refuted"] == [fr] and q in p["untagged"] and sub not in p["untagged"]
               and q not in run(["tags", "--type", "task"])["untagged"])
        (root / "linked.md").write_text("See [the paper](<./papers//alpha.md#Theorem 2.1>) and [the probe](probes/p.py), "
                                        "not <https://example.org/x> nor `papers/prose.md`.\n")
        li = new(["idea", "a linked idea", "--body", str(root / "linked.md")])
        p = run(["artifacts"])
        by = {x["path"]: x for x in p["artifacts"]}
        expect("artifacts lists every path the records refer to, with who names it and how, a `./` and a doubled slash folded; "
               "a URL, a backticked path and a declaration are not paths",
               by["papers/alpha.md"]["exists"] and {"id": li, "via": "body"} in by["papers/alpha.md"]["records"]
               and {"id": f, "via": "evidence"} in by["papers/alpha.md"]["records"] and by["probes/p.py"]["exists"] and "results/bench.md" in by
               and "Lib/Foo.lean" not in by and not any("example.org" in k or "prose" in k or k.startswith(".") for k in by))
        expect("find --refers PATH lists the records naming a path in a body link too, the path given in any spelling",
               li in ids(["find", "--refers", "papers/alpha.md"]) and li in ids(["find", "--refers", "./papers/alpha.md"]))
        p = run(["show", q])
        g_edges = run(["graph"])["graph"].splitlines()
        expect("show keys the links by field, and graph draws each link labelled by its field, consumed_by left out",
               p["links"]["references"] == [{"id": idea, "title": "an idea", "type": "idea"}] and p["links"]["answered_by"][0]["id"] == fa
               and p["links"]["serves"][0]["id"] == d and {x["id"] for x in p["backlinks"]["references"]} >= {t1, t2, sq}
               and f"{q} --answered_by--> {fa}" in g_edges and f"{t1} --references--> {q}" in g_edges and f"{q4} --blocked_by--> {q3}" in g_edges
               and not any("consumed_by" in e for e in g_edges))

        # a closing transition closes the ranks up and reports the moves as re-ranks (q3 holds rank 1, q4 rank 2)
        run(["rank", qg, "--clear"])
        q6 = new(["question", "Q to close"])
        run(["rank", q6, "3"])
        run(["rank", q3, "--clear"])
        expect("clearing a rank closes the ranks up", [load_all(cfg)[i]["rank"] for i in (q4, q6)] == [1, 2])
        run(["rank", q3, "3"])
        p = run(["remove", q6, "--reason", "closed to test the ranks"])
        expect("removing a ranked question renumbers the rest and reports them as re-ranked, not changed",
               p["changed"] == [q6] and p["reranked"] == [{"id": q3, "from": 3, "to": 2}]
               and load_all(cfg)[q3]["rank"] == 2 and not validate(cfg, load_all(cfg), today)[0])
        run(["rank", qw, "1"], ok=False)  # wrong is closed
        run(["rank", q5, "1"], ok=False)  # answered
        q7 = new(["question", "Q late"])
        p = run(["rank", q7, "1"], ok=False)  # rank 1 is held
        expect("a rank refused as held names --insert and --set", "--insert" in p["problems"][0]["msg"] and "rank --set" in p["problems"][0]["msg"])
        p = run(["rank", q7, "1", "--insert"])
        expect("rank --insert puts a new record at N in one step and moves the rest down, reporting them as re-ranked",
               [load_all(cfg)[i]["rank"] for i in (q7, q4, q3)] == [1, 2, 3] and {x["id"] for x in p["reranked"]} == {q4, q3})
        txt = text_of(cfg, ["rank", q3, "1", "--insert"])
        expect("rank --insert moves a ranked record up, the rest closing round it",
               [load_all(cfg)[i]["rank"] for i in (q3, q7, q4)] == [1, 2, 3] and not validate(cfg, load_all(cfg), today)[0])
        expect("a transition's text lines name each record as `VERB ID (details) — Title`, the title last on its line: the changed line and each re-ranked one",
               f"changed {q3} (open, ready; " in txt and f"re-ranked {q7} (1 → 2){dash_title(load_all(cfg), q7)}\n" in txt
               and f"re-ranked {q4} (2 → 3){dash_title(load_all(cfg), q4)}\n" in txt)
        expect("rank --insert also says the record it placed, as `--set` does, after the changed line and before the re-ranked ones",
               f"ranked {q3} (rank 1){dash_title(load_all(cfg), q3)}\n" in txt
               and txt.index("changed ") < txt.index(f"ranked {q3} (rank 1)") < txt.index("re-ranked "))
        p = run(["rank", q3, "1", "--insert"])
        expect("rank --insert at the rank the record holds moves no one, prints no re-ranked line, and --json lists the placement",
               p["reranked"] == [] and p["ranked"] == [{"id": q3, "rank": 1}])
        run(["rank", q7, "4", "--insert"], ok=False)  # past the end of the ranks
        # a uniform renumbering of more than three cards prints one line; --json keeps every move
        top = len([r for r in load_all(cfg).values() if r.type in CARDS and r["rank"] is not None])
        bulk = [new(["question", f"Q bulk {k}"]) for k in range(6)]
        for k, b in enumerate(bulk, top + 1):
            run(["rank", b, str(k)])
        txt = text_of(cfg, ["rank", bulk[0], "--clear"])
        expect("a clear that moves five cards each up by one prints one line for them, and no line for each",
               f"re-ranked 5 cards, ranks {top + 2}…{top + 6}, each up by 1\n" in txt and txt.count("re-ranked ") == 1)
        txt = text_of(cfg, ["rank", bulk[0], str(top + 1), "--insert"])
        expect("an insert at the top of five ranked cards prints one line, each down by one",
               f"re-ranked 5 cards, ranks {top + 1}…{top + 5}, each down by 1\n" in txt and txt.count("re-ranked ") == 1)
        p = run(["rank", bulk[0], "--clear"])
        expect("--json keeps every move of a uniform renumbering",
               [(x["id"], x["from"], x["to"]) for x in p["reranked"]] == [(b, top + k + 1, top + k) for k, b in enumerate(bulk[1:], 1)])
        for b in reversed(bulk[1:]):
            run(["rank", b, "--clear"])
        for b in bulk:  # minted for the test alone
            run(["remove", b, "--reason", "minted to test the one-line renumbering"])
        # the line itself, for moves a transition may not produce together
        rr = load_all(cfg)
        expect("rerank_lines: four moves each up by two read as one line",
               rerank_lines(rr, [(q3, n, n - 2) for n in range(5, 9)]) == ["re-ranked 4 cards, ranks 5…8, each up by 2"])
        expect("rerank_lines: three moves, or moves of different steps, print a line each",
               len(rerank_lines(rr, [(q3, n, n - 1) for n in range(2, 5)])) == 3
               and len(rerank_lines(rr, [(q3, 2, 1), (q3, 3, 2), (q3, 4, 2), (q3, 6, 5)])) == 4)
        expect("rerank_lines: four moves of a step of 0, or with a rank that is no integer, never collapse into one line",
               len(rerank_lines(rr, [(q3, n, n) for n in range(2, 6)])) == 4
               and len(rerank_lines(rr, [(q3, 2, 1), (q3, 3, 2), (q3, 4, 3), (q3, "5", 4)])) == 4
               and len(rerank_lines(rr, [(q3, 2, 1), (q3, 3, 2), (q3, 4, 3), (q3, 5.0, 4)])) == 4)
        # --set writes an order and asserts no read: no question's checked date moves; a rank given to one record refreshes it
        later = "2026-09-20"  # another day than the one the questions were checked on (a later one would be in the future)
        was = {i: load_all(cfg)[i]["checked"] for i in (q3, q7, q4)}
        rc, _ = dispatched(cfg, ["rank", "--set", q4, q3, q7], today=later, as_json=True, quiet=True)
        expect("rank --set orders the list and leaves every question's checked date as it was",
               rc == 0 and [load_all(cfg)[i]["rank"] for i in (q4, q3, q7)] == [1, 2, 3]
               and {i: load_all(cfg)[i]["checked"] for i in was} == was and later not in was.values())
        rc, _ = dispatched(cfg, ["rank", q3, "1", "--insert"], today=later, as_json=True, quiet=True)
        expect("rank ID N on a question still refreshes its checked date, the records it moved keeping theirs",
               rc == 0 and load_all(cfg)[q3]["checked"] == later and load_all(cfg)[q4]["checked"] == was[q4])
        txt = text_of(cfg, ["rank", "--set", q3, q7])
        p = run(["rank", "--set", q3, q7, q4])
        expect("rank --set says each record it placed as `ranked ID — Title (rank N)`, one it cleared as `unranked ID — Title (was N)`, never as plain changed",
               f"ranked {q3} (rank 1){dash_title(load_all(cfg), q3)}\n" in txt and f"ranked {q7} (rank 2){dash_title(load_all(cfg), q7)}\n" in txt
               and f"unranked {q4} (was 2){dash_title(load_all(cfg), q4)}\n" in txt and "changed" not in txt
               and p["ranked"] == [{"id": q3, "rank": 1}, {"id": q7, "rank": 2}, {"id": q4, "rank": 3}] and p["unranked"] == []
               and p["changed"] == [] and parse_ranks(cfg.ranks.read_text(encoding="utf-8")).ids == [q3, q7, q4])
        run(["rank", q7, "--clear", "--insert"], ok=False)  # --insert takes a rank
        run(["rank", q7, "--clear"])
        run(["checked", qw], ok=False)  # a closed question: its read is history
        # a question closed, reopened, answered: none of it asks about the tasks naming it, and the notice names them
        q8 = new(["question", "Q with two tasks"])
        ta, tb = new(["task", "first", "--ref", q8]), new(["task", "second", "--ref", q8])
        p = run(["wrong", q8, "--reason", "badly put"])
        expect("a question with open tasks naming it closes, and the notice names them",
               load_all(cfg)[q8]["state"] == "wrong" and noticed(p, q8) == [ta, tb] and p["notices"][0]["refers"][0] == {"id": ta, "state": "open"})
        run(["reopen", q8, "--reason", "put better now"])
        recs = load_all(cfg)
        expect("reopen brings a wrong question back to open, its closing cleared, checked today, a note keeping what it was",
               recs[q8]["state"] == "open" and recs[q8]["closed"] is None and recs[q8]["checked"] == today
               and f"{today} — reopened: put better now; it was wrong ({today}: badly put)" in recs[q8].body)
        run(["reopen", q8, "--reason", "x"], ok=False)  # open already
        run(["reopen", ta, "--reason", "x"], ok=False)  # only a question is reopened
        run(["impossible", q8, "--by", fr])
        run(["reopen", q8, "--reason", "the proof has a gap"])
        expect("reopen of an impossible question names the finding that showed it", f"reopened: the proof has a gap; it was impossible by {fr}" in load_all(cfg)[q8].body)
        run(["tag", q8, "+do-not-reopen"])
        run(["remove", q8, "--reason", "set aside"])
        p = run(["reopen", q8, "--reason", "x"], ok=False)
        expect("reopen refuses a question tagged do-not-reopen, saying it is the person's mark and how it is lifted",
               "do-not-reopen" in p["problems"][0]["msg"] and "the person's mark" in p["problems"][0]["msg"]
               and f"`flow tag {q8} -do-not-reopen`" in p["problems"][0]["msg"])
        run(["tag", q8, "-do-not-reopen"])
        run(["reopen", q8, "--reason", "back on the table"])
        expect("a removed question reopens too", load_all(cfg)[q8]["state"] == "open"
               and f"reopened: back on the table; it was removed ({today}: set aside)" in load_all(cfg)[q8].body)
        run(["answer", q8, "--by", ta], ok=False)  # a task settles nothing
        txt = text_of(cfg, ["answer", q8, "--by", fa])
        expect("answer closes an open question answered by a finding, and says so",
               load_all(cfg)[q8]["state"] == "answered" and load_all(cfg)[q8]["answered_by"] == fa and f"closed {q8} (answered){dash_title(load_all(cfg), q8)}\n  by {with_title(load_all(cfg), fa)}\n" in txt)
        run(["answer", q8, "--by", fa], ok=False)  # answered already
        qt = new(["question", "Does a title with to, closed or a — dash end its line?"])
        txt = text_of(cfg, ["finding", "A finding closed by to — the answer", "--evidence", "stated:papers/alpha.md#Theorem 2.1", "--answers", qt])
        ft = next(i for i, r in load_all(cfg).items() if r["title"] == "A finding closed by to — the answer")
        expect("a finding minted --answers Q prints the closing as `closed ID (answered) — Title` and, under it, `by ID — Title` of the finding it minted, each title the end of its line",
               f"closed {qt} (answered) — Does a title with to, closed or a — dash end its line?\n  by {ft} — A finding closed by to — the answer\n" in txt)
        # a finding found false: removed, its card kept, the notice naming what rests on it; the check fails the question it answered (V25)
        ff = new(["finding", "a claim found false", "--evidence", "stated:papers/alpha.md#Theorem 2.1"])
        run(["reopen", q8, "--reason", "a second look"])
        run(["answer", q8, "--by", ff])
        f2 = new(["finding", "the corrected claim", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", ff])
        p = removed_out = run(["remove", ff, "--reason", "a counterexample"])
        recs = load_all(cfg)
        expect("a finding found false is removed, with its dated reason, and the notice names the question it answered and the finding that replaces it",
               recs[ff]["state"] == "removed" and recs[ff]["closed"] == {"date": today, "reason": "a counterexample"}
               and set(noticed(p, ff)) == {q8, f2} and p["records"][0]["forms"] == "removed")
        run(["remove", ff, "--reason", "again"], ok=False)
        run(["evidence", ff, "stated:papers/alpha.md#FV-1"], ok=False)  # its evidence is history
        run(["answer", qd, "--by", ff], ok=False)  # a removed finding settles nothing
        run(["finding", "x", "--evidence", "stated:papers/alpha.md#FV-1", "--ref", ff])  # a removed one is referenced still
        expect("a removed finding is found by its state and in no list of findings",
               ff in ids(["find", "--state", "removed"]) and ff not in ids(["find", "--type", "finding"]))
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        expect("a finding removed that answers a question is not refused, and the output carries that question and the command that reopens it",
               removed_out["orphaned"] == [{"id": q8, "command": f'flow reopen {q8} --reason "REASON"', "remove": f'flow remove {q8} --reason "REASON"'}])
        expect("the notice and the check's V25 message name the third way, where it never was a question, with both commands printed",
               way_out_of_v25(q8) in " ".join(x["msg"] for x in run(["check"], ok=False)["problems"])
               and f'`flow reopen {q8} --reason "REASON"`' in way_out_of_v25(q8) and f'`flow remove {q8} --reason "REASON"`' in way_out_of_v25(q8)
               and "where it never was a question, remove it with that reason" in way_out_of_v25(q8))
        p = run(["check"], ok=False)
        expect("a removed finding is in no list and no count of the index, and the check fails (V25) the question it answered, naming the command that reopens it",
               f"`{ff}`" not in idx and [x["code"] for x in p["problems"]] == ["V25"] and p["problems"][0]["id"] == q8
               and f'`flow reopen {q8} --reason "REASON"`' in p["problems"][0]["msg"] and load_all(cfg)[q8]["answered_by"] == ff)
        run(["reopen", q8, "--reason", "its answer was removed"])
        p = run(["check"])
        expect("a question reopened is no problem of the check", not p["problems"])
        run(["answer", q8, "--by", f2])
        txt = text_of(cfg, ["remove", f2, "--reason", "a second counterexample"])
        expect("remove prints the question it leaves answered by the removed finding, and the two commands: reopen it, or remove it where it never was one",
               f'{q8} was answered by {f2} and now fails `flow check`: reopen the question (`flow reopen {q8} --reason "REASON"`)' in txt
               and f'where it never was a question, remove it with that reason (`flow remove {q8} --reason "REASON"`)' in txt)
        run(["reopen", q8, "--reason", "its answer was removed again"])
        run(["remove", ta, "--reason", "done with"])
        run(["remove", tb, "--reason", "done with"])
        run(["index"])
        p = run(["check"])
        expect("check green after the rank, reopen and removal round", not p["problems"])
        # the post-done instruction, printed at the close for the agent to follow; the resolution read from a pipe
        run(["draw", rt, "--owner", "root"])
        with contextlib.redirect_stdout(io.StringIO()):
            saved_in, sys.stdin = sys.stdin, io.StringIO("The chore is done.\n")
            try:
                p = run(["make", rt, "--resolution", "-"])
            finally:
                sys.stdin = saved_in
        expect("make prints the task's post-done instruction, its resolution read from the standard input",
               p["after"] == "mint the same chore for the next month" and "The chore is done." in load_all(cfg)[rt].body)
        run(["index"])

        # the doctor's class for a done task with no closing day: the archived ones read too, the day that of the first resolution note
        saved_done = {i: (load_all(cfg)[i].path, load_all(cfg)[i].path.read_text(encoding="utf-8")) for i in (t4, rt)}
        r4, rr = load_all(cfg)[t4], load_all(cfg)[rt]
        r4.fm["closed"], r4.body = None, r4.body.replace(f"{today} — resolution:", "2026-09-01 — resolution:", 1) + "\n2026-12-30 — resolution:\n\nA later note.\n"
        rr.fm["closed"], rr.body = None, "A body with no resolution note.\n"
        for x in (r4, rr):
            x.path.write_text(render(x.fm, x.body), encoding="utf-8")
        rc, pl = dispatched(cfg, ["doctor"], today=today, as_json=True, quiet=True)
        expect("the doctor names a done task with no closing day, an archived one, as a mechanical line of the class `done-day`, the day that of its first "
               "`resolution:` note, and one with no such note as a line for the hand that says to set the day from the file's history",
               rc == 1 and pl["summary"].get("done-day") == 1 and "archive" in r4.path.parts
               and any(x["class"] == "done-day" and x["path"] == rel(cfg, r4.path) and "closed: {date: 2026-09-01}" in x["now"] for x in pl["mechanical"])
               and any(x["path"] == rel(cfg, rr.path) and "no `resolution:` note" in x["msg"] and "file's history" in x["msg"] for x in pl["problems"]))
        rc, pl = dispatched(cfg, ["check"], today=today, as_json=True, quiet=True)
        expect("the check fails V17 on both until the doctor has run, naming `flow doctor`",
               sorted(x["id"] for x in pl["problems"] if x["code"] == "V17") == sorted([t4, rt]) and all("flow doctor" in x["msg"] for x in pl["problems"] if x["code"] == "V17"))
        rc, pl = dispatched(cfg, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
        expect("doctor --fix writes `closed: {date}` from the first note's day, the second note ignored, and leaves the task with no note to the hand",
               pl["fixed"].get("done-day") == 1 and load_all(cfg)[t4]["closed"] == {"date": "2026-09-01"} and load_all(cfg)[rt]["closed"] is None
               and any(x["path"] == rel(cfg, rr.path) for x in pl["problems"]))
        for i, (path_, text) in saved_done.items():
            path_.write_text(text, encoding="utf-8")
        run(["index"])
        p = run(["check"])
        expect("the tasks restored, the check is green again", not p["problems"])

        # planted defects: each must be caught by the validator with its code
        planted = set()

        def plant(name, code, mutate):
            recs = load_all(cfg)
            saved = {r.id: (r.path, r.path.read_text()) for r in recs.values()}
            idx = cfg.index.read_text()
            ranked_was = cfg.ranks.read_text() if cfg.ranks.is_file() else None
            mutate(recs)
            broken = []
            problems, _, _ = validate(cfg, load_all(cfg, broken), today)
            problems = broken + problems
            planted.add(code)
            expect(f"planted: {name} → {code}", any(p["code"] == code for p in problems))
            for stray in list(cfg.research.rglob("*.md")):
                if cfg.id_re.match(stray.name):
                    stray.unlink()
            for path, text in saved.values():
                path.write_text(text)
            cfg.index.write_text(idx)
            if ranked_was is None:
                cfg.ranks.unlink(missing_ok=True)
            else:
                cfg.ranks.write_text(ranked_was)
            return problems

        def raw_edit(recs, id_, fn):
            r = recs[id_]
            fn(r.fm)
            r.path.write_text(render(r.fm, r.body))

        plant("bogus state", "V3", lambda R: raw_edit(R, q, lambda fm: fm.update(state="bogus")))
        plant("a finding's state that is not standing or removed", "V3", lambda R: raw_edit(R, f, lambda fm: fm.update(state="refuted")))
        plant("a state of the older model", "V3", lambda R: raw_edit(R, q3, lambda fm: fm.update(state="decomposed")))
        plant("a field of v0.7.0's model", "V3", lambda R: raw_edit(R, q3, lambda fm: fm.update(derived_from=fm.pop("references"))))
        plant("a field whose words are the body's now", "V3", lambda R: raw_edit(R, q3, lambda fm: fm.update(criterion="k")))
        plant("a task's kind, an older model's field", "V3", lambda R: raw_edit(R, wt, lambda fm: fm.update(kind="upkeep")))
        plant("a finding's status, an older model's field", "V3", lambda R: raw_edit(R, f, lambda fm: fm.update(status="verified")))
        plant("a record with no id", "V1", lambda R: raw_edit(R, q, lambda fm: fm.update(id=None)))
        plant("a record whose id names another prefix", "V1", lambda R: raw_edit(R, q, lambda fm: fm.update(id="task-9998")))
        plant("a record that does not read", "V0", lambda R: R[q].path.write_text("---\nid: 'unterminated\n---\n"))
        plant("a record that is not UTF-8", "V0", lambda R: R[q].path.write_bytes(b"---\nid: " + q.encode() + b"\ntitle: \xff\n---\n"))
        plant("a parking block that is not a map", "V15", lambda R: raw_edit(R, q4, lambda fm: fm.update(parked="later")))
        plant("a parking block with no reason", "V15", lambda R: raw_edit(R, q4, lambda fm: fm.update(parked={"date": today})))
        plant("a block that names nothing it waits on", "V15", lambda R: raw_edit(R, q4, lambda fm: fm.update(blocked_by={"date": today, "reason": "r"})))
        plant("a block naming what it waits on as one value, not a list", "V15", lambda R: raw_edit(R, q4, lambda fm: fm.update(blocked_by={"date": today, "on": q3, "reason": "r"})))
        plant("a done task parked", "V15", lambda R: raw_edit(R, t4, lambda fm: fm.update(parked={"date": today, "reason": "r"})))
        plant("a parking date that is not a date", "V20", lambda R: raw_edit(R, q4, lambda fm: fm.update(parked={"date": "soon", "reason": "r"})))
        plant("a due date that is not a date", "V20", lambda R: raw_edit(R, wt, lambda fm: fm.update(due="soon")))
        plant("a removed record with no reason", "V17", lambda R: raw_edit(R, t3, lambda fm: fm.update(closed={"date": today})))
        plant("a removed finding with no reason", "V17", lambda R: raw_edit(R, ff, lambda fm: fm.update(closed=None)))
        plant("a standing finding with a closing reason", "V17", lambda R: raw_edit(R, f, lambda fm: fm.update(closed={"date": today, "reason": "r"})))
        plant("a goal given up with no reason", "V17", lambda R: raw_edit(R, g, lambda fm: fm.update(closed=None)))
        plant("a closing dated in the future", "V20", lambda R: raw_edit(R, t3, lambda fm: fm.update(closed={"date": "2999-01-01", "reason": "r"})))
        done_msgs = lambda name, **kv: [x["msg"] for x in plant(name, "V17", lambda R: raw_edit(R, t4, lambda fm: fm.update(kv))) if x["code"] == "V17"]
        expect("V17 fails a done task with no closing day, its message naming `flow doctor`, and one whose `closed` has a reason or no date",
               any("closing day" in m and "flow doctor" in m for m in done_msgs("a done task with no closing day", closed=None))
               and any("closing reason" in m for m in done_msgs("a done task with a closing reason", closed={"date": today, "reason": "r"}))
               and any("closing day" in m for m in done_msgs("a done task whose closed has no date", closed={"reason": "r"})))
        plant("a question not closed wrong or removed carrying a closed date", "V17", lambda R: raw_edit(R, q, lambda fm: fm.update(closed={"date": today})))
        plant("a closing reason on an open question", "V17", lambda R: raw_edit(R, q3, lambda fm: fm.update(closed={"date": today, "reason": "r"})))
        plant("a consumed idea naming a card that does not reference it", "V17", lambda R: raw_edit(R, i2, lambda fm: fm.update(consumed_by=[q5])))
        plant("a consumed idea naming its card as one id", "V17", lambda R: raw_edit(R, i2, lambda fm: fm.update(consumed_by=q3)))
        v17 = lambda id_, **kv: [x["msg"] for x in plant(f"an idea's consumed_by set to {kv['consumed_by']}", "V17", lambda R: raw_edit(R, id_, lambda fm: fm.update(kv)))
                                 if x["code"] == "V17"]
        expect("V17 fails an idea, open or consumed, whose consumed_by names a record that does not name it in references",
               v17(heap, consumed_by=[q5]) == [f"consumed_by lists {q5}, which does not name {heap} in references"]
               and f"consumed_by lists {q5}, which does not name {i2} in references" in v17(i2, consumed_by=[q5, q3]))
        expect("V17 fails an idea whose consumed_by lacks a record that names it in references, whatever the idea's state",
               v17(idea, consumed_by=[]) == [f"consumed_by lacks {q}, which names {idea} in references"]
               and v17(wi, consumed_by=[sub]) == [f"consumed_by lacks {wt}, which names {wi} in references"])
        expect("V17 fails a consumed idea with an empty consumed_by, and one whose consumed_by is not a list",
               "consumed with no card in consumed_by: an idea that produced nothing is removed" in v17(i2, consumed_by=[])
               and v17(i2, consumed_by=q3) == [f"consumed_by lists the cards that name the idea in references, not one id (`flow doctor`)"])
        plant("a question answered by nothing", "V18", lambda R: raw_edit(R, q, lambda fm: fm.update(answered_by=None)))
        plant("a question answered by a task", "V18", lambda R: raw_edit(R, q, lambda fm: fm.update(answered_by=t1)))
        plant("a question answered by a list of findings", "V18", lambda R: raw_edit(R, q, lambda fm: fm.update(answered_by=[fa, f])))
        plant("an open question naming an answer", "V18", lambda R: raw_edit(R, q3, lambda fm: fm.update(answered_by=f)))
        plant("a task that names a question in an older model's field", "V3", lambda R: raw_edit(R, wt, lambda fm: fm.update(question=q3)))
        plant("a created date that is not a date", "V20", lambda R: raw_edit(R, q, lambda fm: fm.update(created="yesterday")))
        plant("a dangling reference", "V2", lambda R: raw_edit(R, t4, lambda fm: fm.update(references=["question-9999"])))
        plant("a question serving an idea", "V2", lambda R: raw_edit(R, q3, lambda fm: fm.update(serves=[i2])))
        plant("a question's serves as one value", "V2", lambda R: raw_edit(R, q3, lambda fm: fm.update(serves=g2)))
        plant("a question answered by a goal", "V2", lambda R: raw_edit(R, q, lambda fm: fm.update(answered_by=g)))
        plant("a question answered by a removed finding", "V25", lambda R: (
            raw_edit(R, f, lambda fm: fm.update(state="removed", closed={"date": today, "reason": "x"})),
            raw_edit(R, q, lambda fm: fm.update(state="answered", answered_by=f))))
        pr = plant("an open question naming a removed finding as its answer", "V18", lambda R: (
            raw_edit(R, f, lambda fm: fm.update(state="removed", closed={"date": today, "reason": "x"})),
            raw_edit(R, q3, lambda fm: fm.update(answered_by=f))))
        expect("V25 is for the state `answered` alone: an open question naming a removed finding is V18 and no V25", not any(p["code"] == "V25" for p in pr))
        rpath = rel(cfg, cfg.ranks)
        v14 = lambda name, text: [x["msg"] for x in plant(name, "V14", lambda R: cfg.ranks.write_text(text)) if x["code"] == "V14"]
        expect("V14 fails a ranks file that names a card twice, a closed card, a record that is none, a finding and a line that is no item, each in its words",
               f"the ranks file names {q3} twice" in v14("the ranks file names a card twice", ranks_text([q3, q4, q3]))
               and f"the ranks file names {q5}, which is answered: a closed card holds no rank" in v14("the ranks file names a closed question", ranks_text([q3, q5]))
               and "the ranks file names question-9999, which is no record" in v14("the ranks file names a record that is none", ranks_text(["question-9999"]))
               and f"the ranks file names {f}, a finding: only ideas, questions and tasks are ranked" in v14("the ranks file names a finding", ranks_text([f]))
               and f"{rpath}:6 is no item of the ranked list" in v14("the ranks file holds a line that is no item", ranks_text([q3]) + "a stray line\n")
               and f"{rpath}:5 is no item of the ranked list" in v14("the ranks file holds an item with a word after it", ranks_text([]) + f"\n- {q3} first\n"))
        plant("stale index", "V11", lambda R: cfg.index.write_text(cfg.index.read_text() + "x\n"))
        idx = cfg.index.read_text()
        cfg.index.write_text(idx.replace("| --- | --- | --- |", "|---|---|---|"))
        msgs = [p["msg"] for p in validate(cfg, load_all(cfg), today)[0] if p["code"] == "V11"]
        cfg.index.write_text(idx + "x\n")
        msgs += [p["msg"] for p in validate(cfg, load_all(cfg), today)[0] if p["code"] == "V11"]
        cfg.index.write_text(idx)
        expect("an index differing from the render only in its form says so, and a stale one does not",
               len(msgs) == 2 and "another version's form" in msgs[0] and "is stale" in msgs[1])
        plant("open question without checked", "V12", lambda R: raw_edit(R, q3, lambda fm: fm.update(checked=None)))
        plant("closed task outside the archive", "V21", lambda R: shutil.move(str(R[t1].path), str(cfg.research / "tasks" / R[t1].path.name)))
        plant("a finding under a shard of the older model", "V21",
              lambda R: ((cfg.research / "findings" / "alpha").mkdir(), shutil.move(str(R[f].path), str(cfg.research / "findings" / "alpha" / R[f].path.name))))
        shutil.rmtree(cfg.research / "findings" / "alpha", ignore_errors=True)
        plant("finding without evidence", "V6", lambda R: raw_edit(R, f, lambda fm: fm.update(evidence=[])))
        plant("an evidence item with no form", "V6", lambda R: raw_edit(R, f, lambda fm: fm.update(evidence=["Lib/Foo.lean#lemma_L"])))
        plant("an evidence item of a form the project does not list", "V6", lambda R: raw_edit(R, f, lambda fm: fm.update(evidence=["folklore:Lib/Foo.lean#lemma_L"])))
        plant("an evidence item twice", "V6", lambda R: raw_edit(R, f, lambda fm: fm.update(evidence=["formal:Lib/Foo.lean#lemma_L"] * 2)))
        plant("finding whose declaration left the manifest", "V6", lambda R: (root / "decls.txt").write_text("module Lib.Foo 0\n"))
        (root / "decls.txt").write_text("module Lib.Foo 1\nLib.Foo lemma_L\n")
        recs = load_all(cfg)
        raw_edit(recs, ff, lambda fm: fm.update(evidence=["stated:papers/gone.md#x"]))
        expect("a removed finding's evidence is history: not resolved, never failed",
               not any(p["code"] == "V6" and p["id"] == ff for p in validate(cfg, load_all(cfg), today)[0]))
        raw_edit(load_all(cfg), ff, lambda fm: fm.update(evidence=["stated:papers/alpha.md#Theorem 2.1"]))
        plant("a body link to a path that is gone, on a live record", "V24",
              lambda R: R[li].path.write_text(render(R[li].fm, "See [gone](papers/gone.md).\n")))
        recs = load_all(cfg)
        recs[t1].path.write_text(render(recs[t1].fm, recs[t1].body + "\nSee [gone](papers/gone.md).\n"))
        recs[ff].path.write_text(render(recs[ff].fm, recs[ff].body + "\nSee [gone](papers/gone.md).\n"))
        problems, warnings, _ = validate(cfg, load_all(cfg), today)
        expect("a body link to a path that is gone, on an archived task or a removed finding, is warned of, never failed",
               not any(p["code"] == "V24" for p in problems) and any(f"{t1}: the body links papers/gone.md" in w for w in warnings)
               and any(f"{ff}: the body links papers/gone.md" in w for w in warnings))
        recs[t1].path.write_text(render(recs[t1].fm, recs[t1].body))
        recs[ff].path.write_text(render(recs[ff].fm, recs[ff].body))
        plant("a body link outside the tree, the file there, on a live record", "V24",
              lambda R: R[li].path.write_text(render(R[li].fm, f"See [it]({R[li].path}) and [up](../x.md).\n")))
        held_by_root = dict(owner="root", drawn=today, started=today)
        v9 = lambda name, id_, **kv: [x["msg"] for x in plant(name, "V9", lambda R: raw_edit(R, id_, lambda fm: fm.update(kv))) if x["code"] == "V9"]
        over = [x["msg"] for x in plant("a hand over its limit, the three kinds counted", "V9", lambda R: (
            raw_edit(R, wt, lambda fm: fm.update(held_by_root)),
            raw_edit(R, q3, lambda fm: fm.update(held_by_root)),
            raw_edit(R, heap, lambda fm: fm.update(held_by_root)))) if x["code"] == "V9"]
        expect("V9 counts an idea, a question and a task alike against the hand's limit", over == ["root holds 3 cards; limit 2"])
        expect("V9 fails a consumed idea in a hand, and a done task, with its owner or its drawn date",
               any("carries an owner or a drawn date" in m for m in v9("a consumed idea in a hand", wi, owner="root", drawn=today))
               and any("carries an owner or a drawn date" in m for m in v9("a done task in a deck", t1, owner="root"))
               and any("carries an owner or a drawn date" in m for m in v9("a done task with a drawn date", t1, drawn=today)))
        expect("V9 fails a held card with no owner, and one with no started date",
               any("has no owner" in m for m in v9("a held card with no owner", wt, owner=None, drawn=today, started=today))
               and any("has no started date" in m for m in v9("a held card with no started date", wt, owner="root", drawn=today, started=None)))
        expect("V9 fails a held card that carries a parking or a block, the block holding or not, and a card in a deck is no fault",
               any("parking or a block" in m for m in v9("a held task parked", wt, **held_by_root, parked={"date": today, "reason": "r", "revival": None}))
               and any("parking or a block" in m for m in v9("a held question blocked on a settled one", q3, **held_by_root, blocked_by={"date": today, "on": [q5], "reason": "r"}))
               and (lambda r: (raw_edit(r, wt, lambda fm: fm.update(owner="root", parked={"date": today, "reason": "r", "revival": None})),
                               not any(x["code"] == "V9" for x in validate(cfg, load_all(cfg), today)[0]))[1])(load_all(cfg)))
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(owner=None, parked=None))
        plant("a task's state of the model before v0.9.0", "V3", lambda R: raw_edit(R, wt, lambda fm: fm.update(state="ready")))
        plant("an active task, the state of the model before v0.9.0", "V3", lambda R: raw_edit(R, wt, lambda fm: fm.update(state="active")))
        plant("a started date in the future", "V20", lambda R: raw_edit(R, wt, lambda fm: fm.update(started="2999-01-01")))
        plant("a started date that is not a date", "V20", lambda R: raw_edit(R, q3, lambda fm: fm.update(started="then")))
        plant("the ranks file names a consumed idea", "V14", lambda R: cfg.ranks.write_text(ranks_text([i2])))
        expect("a record that holds a `rank` fails V3 as an unknown field of an older model, `flow doctor` named",
               "unknown field rank, of an older model: it reads the ranks file now (`flow doctor`)"
               in [x["msg"] for x in plant("a rank field of an older model on a record", "V3", lambda R: raw_edit(R, q3, lambda fm: fm.update(rank=1)))])
        plant("a card in a deck of an owner [hand] does not list", "V3", lambda R: raw_edit(R, q3, lambda fm: fm.update(owner="nobody")))
        plant("body not one sentence per line", "V19", lambda R: R[q].path.write_text(render(R[q].fm, "One sentence. Two sentences on a line.\n")))
        def bad_run(recs):
            cfg.runs = root / "runs"
            cfg.runs.mkdir()
            (cfg.runs / f"{today[:7]}.jsonl").write_text("no line\n", encoding="utf-8")
        plant("a line of the record of runs that is no JSON object", "V26", bad_run)
        (cfg.runs / f"{today[:7]}.jsonl").unlink()
        cfg.runs.rmdir()
        cfg.runs = None
        plant("a citation of a key the library does not hold", "V23",
              lambda R: R[q].path.write_text(render(R[q].fm, "As lib:nobody2000 states.\n")))
        plant("a citation of an extract the library's card does not carry", "V23",
              lambda R: R[q].path.write_text(render(R[q].fm, "As lib:jen1990#lemma states, and lib:jen1990#theorem9 does not.\n")))
        stub.write_text("raise SystemExit(3)\n")
        plant("a library that does not answer", "V23", lambda R: None)
        _, warnings, _ = validate(cfg, load_all(cfg), today)
        expect("a peer-reviewed item is unchecked, never failed, while the library does not answer",
               any(f"{fp}: peer-reviewed:jen1990#lemma: unchecked" in w for w in warnings))
        cfg.library_cmd = []
        recs = load_all(cfg)
        raw_edit(recs, q4, lambda fm: fm.update(blocked_by={"date": today, "on": [q5], "reason": "its answer"}))
        recs = load_all(cfg)
        run(["index"])
        idx = cfg.index.read_text(encoding="utf-8")
        expect("a block whose records have all settled warns of nothing; the index lists no wait for it, and draw and find read it so",
               not any(q4 in w for w in validate(cfg, recs, today)[1]) and not blocked_now(cfg, recs, recs[q4], today)
               and "waits: blocked" not in idx and q4 not in ids(["find", "--blocked"]))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(blocked_by={"date": today, "on": ["2026-09-01"], "reason": "its tag"}))
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(due="2026-09-01"))
        _, warnings, _ = validate(cfg, load_all(cfg), today)
        expect("a due date that has passed is warned of, a block's date that has passed is not",
               any(f"{wt}: due 2026-09-01 has passed" in w for w in warnings) and not any(q4 in w for w in warnings))
        yesterday = (dt.date.fromisoformat(today) - dt.timedelta(days=1)).isoformat()
        said_due = {}
        for day in (today, yesterday):
            raw_edit(load_all(cfg), wt, lambda fm: fm.update(due=day))
            said_due[day] = (any(f"{wt}: due {day} has passed" in w for w in validate(cfg, load_all(cfg), today)[1]),
                             any(f"due {day} has passed: {wt}" in l for l in passed_dates(cfg, load_all(cfg), today)))
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(due="2026-09-01"))
        expect("a task due today is neither warned of by flow check nor named by flow state, one due yesterday is, both: a due date has passed from the day after it",
               said_due[today] == (False, False) and said_due[yesterday] == (True, True))
        was = {k: load_all(cfg)[wt][k] for k in ("state", "references")}
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(state="done", references=[q4]))
        parked_q4, checked_q4 = load_all(cfg)[q4]["parked"], load_all(cfg)[q4]["checked"]  # a parked question draws no such warning, so the tests below read it unparked
        was_body = load_all(cfg)[wt].body

        def closed_on(day):
            """The task `wt` closed on `day`: the resolution note and the `closed` date `flow make` writes under the day."""
            r = load_all(cfg)[wt]
            r.body = was_body
            append_note(r, day, "resolution:", "It is done.")
            r.fm["closed"] = {"date": day}
            r.path.write_text(render(r.fm, r.body))

        WARN = (f"{q4}: its tasks are all closed and it was not read since: answer it, mint a task "
                f"(`flow task TITLE --summary S --body FILE --ref {q4}`), park it, or `flow checked {q4}`")
        named = lambda: WARN in validate(cfg, load_all(cfg), today)[1]
        in_section = lambda: re.search(rf"## Tasks all closed, not read since\n\n(?:- .*\n)*?- `{q4}` — .*\[1 tasks, all closed\]", cfg.index.read_text(encoding="utf-8"))
        closed_on(today)
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(parked=None, checked="2026-09-01"))
        run(["index"])
        expect("an open question whose every task is closed and which was not read since is warned of in the words of the rule, and the index's section says so",
               named() and in_section() and "Needs a task or an answer" not in cfg.index.read_text(encoding="utf-8"))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked=today))
        run(["index"])
        expect("a read on the day the last task closed counts as a read: the warning and the section both go",
               not named() and not in_section())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked="2026-09-24"))
        run(["checked", q4])
        run(["index"])
        expect("`flow checked` clears the warning and the section", not named() and not in_section())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked=None))
        expect("a question with no checked date is named", named())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked="2026-09-01"))
        closed_on("2026-09-20")
        expect("a read before the last task closed does not count: the question is named", named())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked="2026-09-21"))
        expect("a read after the last task closed counts", not named())
        r = load_all(cfg)[wt]
        r.body = was_body
        append_note(r, "2026-09-20", "resolution:", "It quotes a note:\n\n2026-12-30 — resolution:\n\nElsewhere.")
        r.fm["closed"] = {"date": "2026-09-20"}
        r.path.write_text(render(r.fm, r.body))
        expect("a task's closing day is `closed`'s date alone, and the doctor's reading of the note takes the first `resolution:` note, not one the resolution's own text quotes",
               task_closed_day(load_all(cfg)[wt]) == "2026-09-20" and resolution_day(load_all(cfg)[wt]) == "2026-09-20" and not named())
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(closed=None))
        expect("a done task with no `closed` has no closing day for the rule, whatever its body says", task_closed_day(load_all(cfg)[wt]) is None and not named())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked="2026-09-01"))
        closed_on(today)
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(owner="root", drawn=today))
        run(["index"])
        expect("a question held, worked as it stands, is not named by the warning and not listed by the section", not named() and not in_section())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(owner=None, drawn=None))
        run(["index"])
        expect("the same question put back in its deck is named again, warning and section alike", named() and in_section())
        was_q4 = load_all(cfg)[q4]["references"]
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(references=[]))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(references=[*was_q4, wt]))
        run(["index"])
        expect("planted: a question referencing a closed task that references nothing is named, and the index's section counts the task", named() and in_section())
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(state="open"))
        expect("planted: the same task open, the question referencing it is not warned of", not any(f"{q4}: its tasks" in w for w in validate(cfg, load_all(cfg), today)[1]))
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(state="done"))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(parked={"date": today, "reason": "set down", "revival": "when it matters"}))
        run(["index"])
        expect("a parked question whose every task is closed is not warned of, and not in the section", not named() and not in_section())
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(parked=None))
        run(["index"])
        expect("the same question unparked is named again", named() and in_section())
        r = load_all(cfg)[wt]
        r.body = was_body
        r.path.write_text(render(r.fm, r.body))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(checked=checked_q4))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(parked=parked_q4))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(references=was_q4))
        raw_edit(load_all(cfg), wt, lambda fm: fm.update(**was))
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(blocked_by={"date": today, "on": ["2026-09-01", q3], "reason": "both"}))
        recs = load_all(cfg)
        said = [l for l in passed_dates(cfg, recs, today) if q4 in l]
        expect("a block on a passed date and an open record holds: state's line names what it still waits on",
               recs[q3]["state"] == "open" and said == [f"{rel(cfg, cfg.index)}: the block's date has passed: {q4} waits on 2026-09-01 no longer; it still waits on {q3}"])
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(blocked_by={"date": today, "on": ["2026-09-01", q5], "reason": "both"}))
        recs = load_all(cfg)
        said = [l for l in passed_dates(cfg, recs, today) if q4 in l]
        expect("once the rest of a block has settled, state's line names no wait left", len(said) == 1 and "still waits" not in said[0])
        raw_edit(load_all(cfg), q4, lambda fm: fm.update(blocked_by={"date": today, "on": [q3], "reason": "needs its answer"}))
        run(["index"])
        # the library found with no command bound: by library.toml at the root, then the sibling skill or PATH
        with tempfile.TemporaryDirectory() as t2:
            r2 = Path(t2)
            do_init(r2, build_parser().parse_args(["init", "--log", "LOG.md"]))
            c2 = Config(r2)
            expect("init writes no directions file: directions are records, with a directory of their own",
                   not (r2 / "records" / "directions.md").exists() and (r2 / "records" / "directions").is_dir() and (r2 / "records" / "goals").is_dir())
            mdl = shutil.which("markdownlint")
            if mdl:  # init's files and the flow's writes, under the built-in configuration (no project one here)
                _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
                (r2 / "body.md").write_text("A sentence well past eighty characters, " + "and on " * 12 + "until it ends.\n", encoding="utf-8")
                rc, _ = dispatched(c2, ["idea", "A long sentence", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("a body sentence longer than 80 characters is written under the built-in configuration", rc == 0)
                dispatched(c2, ["task", "An upkeep", "--tag", "upkeep", "--due", "2026-12-01"], today=today, as_json=True, quiet=True)
                dispatched(c2, ["goal", "A goal"], today=today, as_json=True, quiet=True)
                dispatched(c2, ["direction", "A direction"], today=today, as_json=True, quiet=True)
                (r2 / "body.md").write_text("A line.\n## A heading with no blank line above it\n", encoding="utf-8")
                rc, pl = dispatched(c2, ["idea", "A violation", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("a write adding a violation of the built-in configuration is refused and reverted",
                       rc == 1 and len(list((r2 / "records" / "ideas").glob("*.md"))) == 1)
                msg = pl["problems"][0]["msg"]
                expect("the refusal says that nothing was written and that the id a mint names is not taken, and adds no fix line for a rule of another kind",
                       "nothing was written, and idea-0002 is not taken (the next mint may get it)" in msg and "MD022" in msg
                       and "MD032:" not in msg and "MD033:" not in msg)
                (r2 / "body.md").write_text("A line before a list.\n- one\n- two\n", encoding="utf-8")
                rc, pl = dispatched(c2, ["idea", "A list", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("planted: a list under a sentence line is refused, and one line gives the fix for MD032 alone",
                       rc == 1 and "MD032: a list needs a blank line before it and after it" in pl["problems"][0]["msg"]
                       and "MD033:" not in pl["problems"][0]["msg"])
                (r2 / "body.md").write_text("A line naming <cell> as prose.\n", encoding="utf-8")
                rc, pl = dispatched(c2, ["idea", "An element", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("planted: angle brackets in prose are refused, and one line gives the fix for MD033 alone",
                       rc == 1 and "MD033: angle brackets in prose" in pl["problems"][0]["msg"] and "MD032:" not in pl["problems"][0]["msg"]
                       and len(list((r2 / "records" / "ideas").glob("*.md"))) == 1)
                (r2 / "body.md").write_text("A line naming https://example.org bare.\n", encoding="utf-8")
                rc, pl = dispatched(c2, ["idea", "An address", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("planted: a bare address is refused, and one line gives the fix for MD034 alone",
                       rc == 1 and "MD034: a bare address in prose: write `<https://example.org>` (a URL with its scheme) or `<name@example.org>`, or put it "
                       "between backticks." in pl["problems"][0]["msg"] and "MD033:" not in pl["problems"][0]["msg"])
                (r2 / "body.md").write_text("A line.\n## A heading with no blank line above it\n", encoding="utf-8")
                (r2 / "body.md").write_text("### A body that opens below a second-level heading\n\nA line.\n", encoding="utf-8")
                rc, _ = dispatched(c2, ["idea", "A deep opening", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("planted: a body opening at `###` is written, the record's title not counted as a heading by MD001", rc == 0)
                (r2 / "body.md").write_text("# A top heading in the body\n\nA line.\n", encoding="utf-8")
                rc, _ = dispatched(c2, ["idea", "A top heading", "--source", "t", "--body", str(r2 / "body.md")], today=today, as_json=True, quiet=True)
                expect("planted: a body holding a `#` heading is written, the record's title not counted as one by MD025", rc == 0)
                (r2 / "body.md").unlink()
                (r2 / "mdl.json").write_text(MDLINT_DEFAULT, encoding="utf-8")
                r = subprocess.run([mdl, "-c", str(r2 / "mdl.json")] + [str(f) for f in sorted(r2.rglob("*.md"))], capture_output=True, text=True)
                expect("the files init writes, and an index with records, a due task, a goal and a direction, pass the built-in configuration", r.returncode == 0)
                if r.returncode:
                    print("      ", (r.stdout + r.stderr).strip())
                (r2 / "mdl.json").unlink()
                _MDLINT_STANDIN[0] = True
            elif os.environ.get("CI"):
                expect("markdownlint is on PATH in CI, where the built-in configuration is tested", False)
            else:
                print("  --  the built-in markdownlint configuration not tested: no markdownlint on PATH")
            if os.name != "nt":  # the command mdlint_cmd chooses, with stand-ins for the two linters on the PATH (nothing is run)
                _MDLINT_STANDIN[0] = False  # these ask mdlint_cmd and mdlint_many themselves
                stubs = r2 / "stubs"
                stubs.mkdir()
                for name in ("markdownlint", "markdownlint-cli2"):
                    (stubs / name).write_text("#!/bin/sh\nexit 0\n")
                    (stubs / name).chmod(0o755)
                was_path, was_cfg = os.environ["PATH"], c2.mdlint_config
                said = io.StringIO()

                def chosen(*root_files, cli2=True, bound=None):
                    for f in root_files:
                        (r2 / f).write_text("{}\n", encoding="utf-8")
                    only = [str(stubs)] if cli2 else [str(stubs / "only-markdownlint")]
                    if not cli2:
                        (stubs / "only-markdownlint").mkdir(exist_ok=True)
                        (stubs / "only-markdownlint" / "markdownlint").write_text("#!/bin/sh\nexit 0\n")
                        (stubs / "only-markdownlint" / "markdownlint").chmod(0o755)
                    os.environ["PATH"] = os.pathsep.join(only)
                    c2.mdlint_config = bound
                    _MDLINT_SAID.clear()
                    said.seek(0)
                    said.truncate()
                    try:
                        with contextlib.redirect_stderr(said):
                            cmd = mdlint_cmd(c2)
                            mdlint_done()
                    finally:
                        os.environ["PATH"] = was_path
                        c2.mdlint_config = was_cfg
                        for f in root_files:
                            (r2 / f).unlink()
                    return [Path(c).name if i == 0 else c for i, c in enumerate(cmd)] if cmd else cmd

                expect("a root holding a .markdownlint-cli2 file and no plain one is linted by markdownlint-cli2 where it is installed, on no -c and with nothing said",
                       chosen(".markdownlint-cli2.jsonc") == ["markdownlint-cli2"] and said.getvalue() == "")
                cmd = chosen(".markdownlint-cli2.yaml", cli2=False)
                expect("without markdownlint-cli2 the flow's built-in rules lint it, and one line says the file is not read by markdownlint",
                       cmd[:2] == ["markdownlint", "-c"] and said.getvalue().count("\n") == 1
                       and ".markdownlint-cli2.yaml is not read by `markdownlint`" in said.getvalue() and "built-in rules" in said.getvalue())
                expect("a plain file beside the cli2 one is read by markdownlint as before: no -c, nothing said",
                       chosen(".markdownlint-cli2.yaml", ".markdownlint.json") == ["markdownlint"] and said.getvalue() == "")
                cmd = chosen(".markdownlint-cli2.yaml", "bound.json", bound="bound.json")
                expect("a configuration the project binds comes before the cli2 file: markdownlint with -c on it, nothing said",
                       cmd[:2] == ["markdownlint", "-c"] and cmd[2].endswith("bound.json") and said.getvalue() == "")
                (stubs / "markdownlint-cli2").write_text("#!/bin/sh\necho 'records/x.md:3 error MD012/no-multiple-blanks Multiple consecutive blank lines'\nexit 1\n")
                (r2 / ".markdownlint-cli2.jsonc").write_text("{}\n", encoding="utf-8")
                os.environ["PATH"] = str(stubs)
                try:
                    found = mdlint_many(c2, [r2 / "records" / "x.md"])
                finally:
                    os.environ["PATH"] = was_path
                    (r2 / ".markdownlint-cli2.jsonc").unlink()
                expect("a line of markdownlint-cli2, which names a file from the root, is read as the file's own",
                       found is not None and found[r2 / "records" / "x.md"][0] == Counter({"MD012": 1}))
                _MDLINT_STANDIN[0] = True
            expect("with no library.toml the flow asks no library and says why", c2.library_cmd == [] and "no library.toml" in c2.library_route)
            (r2 / "library.toml").write_text("", encoding="utf-8")
            c2 = Config(r2)
            sibling = Path(__file__).resolve().parent.parent.parent / "library" / "scripts" / "library.py"
            expect("with library.toml at the root the library skill beside this one comes first, else PATH",
                   c2.library_cmd == ([sys.executable, str(sibling)] if sibling.is_file() else [shutil.which("library")] if shutil.which("library") else []))
            (r2 / "flow.toml").write_text((r2 / "flow.toml").read_text(encoding="utf-8").replace('# command = ["library"]', 'command = []'), encoding="utf-8")
            c2 = Config(r2)
            expect("command = [] asks no library", c2.library_cmd == [] and c2.library_route == "disabled in flow.toml")
            c2.library_cmd = [sys.executable, "-c", "import sys; print('library: library.toml: no such key', file=sys.stderr); sys.exit(2)"]
            expect("a library that refuses before it answers is quoted in its own words, not as an answer that is no JSON",
                   library_keys(c2) == {"error": "library: library.toml: no such key"})
        reportable = set(re.findall(r'bad\("(V\d+)"', SOURCE)) | set(re.findall(r'"code": "(V\d+)"', SOURCE)) \
            | set(re.findall(r'else "(V\d+)", r, f"a ', SOURCE))
        expect(f"every code the check can report is planted ({', '.join(sorted(reportable - planted)) or 'none missing'})",
               reportable <= planted)
        _, _, cov = validate(cfg, load_all(cfg), today)
        expect("with no library bound the coverage says so", cov["library"] is None)
        # the cold-start bundle and the page manifest
        (root / "WORKLOG.md").write_text("# Log\n\n## 2026-09-25 — the top entry\n\n**State.** All is well.\n\n## 2026-09-24 — older\n\nx\n")
        cfg.log = root / "WORKLOG.md"
        (root / "INBOX.md").write_text("# Inbox\n\n- one item\n")
        dispatched(cfg, ["draw", wt, "--owner", "root"], today=today, as_json=True, quiet=True)
        dispatched(cfg, ["index"], today=today, as_json=True, quiet=True)
        lines, more = state_lines(cfg, recs=load_all(cfg), today=today)
        expect("state prints the inbox, the due list, the ranked list, the hands, the dates that have passed and the top log entry with FILE:LINE",
               any(l.startswith("INBOX.md:3:") and "one item" in l for l in lines)
               and any("## Due" in l for l in lines) and any("## Next (ranked)" in l for l in lines) and any(wt in l and "## Hand" not in l for l in lines)
               and any(f"due 2026-09-01 has passed: {wt}" in l for l in lines)
               and any(l.startswith("WORKLOG.md:") and "the top entry" in l for l in lines)
               and not any("older" in l for l in lines) and more is None)
        with tempfile.TemporaryDirectory() as t3:  # a project of its own: the goals and directions are closed by now in this one
            r3 = Path(t3)
            do_init(r3, build_parser().parse_args(["init", "--log", "LOG.md"]))
            c3 = Config(r3)
            quiet = lambda argv: dispatched(c3, argv, today=today, as_json=True, quiet=True)
            lines3 = state_lines(c3, recs=load_all(c3), today=today)[0]
            expect("state prints no goal or direction line where there are none", not any("## Goals" in l or "## Directions" in l for l in lines3))
            (r3 / "INBOX.md").write_text("# Inbox\n\n\n", encoding="utf-8")
            empty3 = lambda ls: [l for l in ls if l.startswith("INBOX.md")]
            expect("state says in one line that the inbox is empty where it holds only its heading, with the comment init writes under it, and prints none of its lines",
                   empty3(lines3) == ["INBOX.md: the inbox is empty"] and lines3[lines3.index("INBOX.md: the inbox is empty") + 1] == "")
            expect("the same with blank lines under the heading",
                   empty3(state_lines(c3, recs=load_all(c3), today=today)[0]) == ["INBOX.md: the inbox is empty"])
            (r3 / "INBOX.md").write_text("# Inbox\n\n- an item\n", encoding="utf-8")
            expect("and each line of an inbox with an item, the heading's too, with its line number",
                   [l for l in state_lines(c3, recs=load_all(c3), today=today)[0] if l.startswith("INBOX.md")]
                   == ["INBOX.md:1: # Inbox", "INBOX.md:2: ", "INBOX.md:3: - an item"])
            g3 = quiet(["goal", "Reach the far shore"])[1]["created"][0]
            d3 = quiet(["direction", "Along the coast"])[1]["created"][0]
            quiet(["question", "A question the goal needs", "--summary", "S.", "--serves", g3])
            lines3 = state_lines(c3, recs=load_all(c3), today=today)[0]
            at = lambda needle: next(i for i, l in enumerate(lines3) if needle in l)
            expect("state prints each open goal and direction as its index line with FILE:LINE before the ranked list, and not the questions serving it",
                   any(l.startswith("records/INDEX.md:") and f"`{g3}` — Reach the far shore" in l for l in lines3)
                   and any(l.startswith("records/INDEX.md:") and f"`{d3}` — Along the coast" in l for l in lines3)
                   and not any("A question the goal needs" in l for l in lines3)
                   and at("## Goals") < at("## Next (ranked)") and at("## Directions") < at("## Next (ranked)"))
        far = dispatched(cfg, ["task", "a chore due in December", "--due", "2026-12-01"], today=today, as_json=True, quiet=True)[1]["created"][0]
        cfg.due_within = 7
        lines, _ = state_lines(cfg, recs=load_all(cfg), today=today)
        expect("[index] due_within narrows state's due list to the window and the passed dates, and says how many more the index lists",
               any(wt in l and "due 2026-09-01" in l for l in lines) and not any(far in l for l in lines)
               and any("1 more due after 2026-10-02, beyond [index] due_within = 7 day(s)" in l for l in lines)
               and far in cfg.index.read_text(encoding="utf-8"))
        idx = cfg.index.read_text(encoding="utf-8")
        cfg.index.write_text(idx.replace("[due 2026-12-01]", "[due: 1 December]"), encoding="utf-8")
        lines, _ = state_lines(cfg, recs=load_all(cfg), today=today)
        cfg.index.write_text(idx, encoding="utf-8")
        cfg.due_within = None
        expect("the window is the records' due dates, the index's lines named by id, however a line writes its date",
               not any(far in l for l in lines) and any("1 more due after 2026-10-02" in l for l in lines))
        dispatched(cfg, ["remove", far, "--reason", "it stood here to test the window"], today=today, as_json=True, quiet=True)
        lines, more = state_lines(cfg, 0, 200)
        expect("state stops at the budget and names the continuation", more is not None and len(lines) < 10)
        lines, more = state_lines(cfg, 0, 5)
        expect("a line longer than the budget is printed alone, and the continuation moves past it", len(lines) == 1 and more == 1)
        pm = pages_manifest(cfg)
        expect("the page manifest names a mount, routes and an id pattern",
               pm["mount"] == "/flow" and any(r["view"] == "record" for r in pm["routes"])
               and re.search(pm["links"][0]["pattern"], "see question-0003 here") and re.search(pm["links"][0]["pattern"], "goal-0001"))


def section_02():
    # front matter: what PyYAML wrote reads back, and what is written reads back unchanged
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "flow.toml").write_text(SELFTEST_TOML)
        (root / "research" / "questions").mkdir(parents=True)
        pyyaml_text = (
            "---\nid: question-0001\ntype: question\nkind: question\nstate: open\n"
            "title: 'Design round: the split, with a ''quoted'' word'\nderived_from:\n- idea-0001\nparent: null\nsize: medium\n"
            "kill: the author's words, and lib:jen1990 cited\nchecked: '2026-10-22'\nparked:\n  date: '2026-10-01'\n  reason: waiting\n"
            "  revival: null\nrank: 2\nwhy_now: x\nfirst_move: a \"double\" one\ndirection: null\nanswered_by: []\nabandoned: null\n"
            "origin: current\nsource: null\ncreated: '2026-10-05'\ntags: []\n---\n\nA body.\n")
        path = root / "research" / "questions" / "question-0001-x.md"
        path.write_text(pyyaml_text)
        r = parse(path)
        expect("PyYAML's single quotes, doubled quotes, plain scalars, ints and maps read back",
               r["title"] == "Design round: the split, with a 'quoted' word" and r["kill"] == "the author's words, and lib:jen1990 cited"
               and r["checked"] == "2026-10-22" and r["rank"] == 2 and r["parked"] == {"date": "2026-10-01", "reason": "waiting", "revival": None}
               and r["first_move"] == 'a "double" one' and r["answered_by"] == [] and r["parent"] is None)
        expect("the record renders back byte for byte", render(r.fm, r.body) == pyyaml_text)
        path.write_text("\ufeff" + pyyaml_text.split("\n---\n\n")[0] + "\n---")
        expect("a byte-order mark and a closing fence with no newline after it read", parse(path)["rank"] == 2 and parse(path).body == "")
        d = load_front('a: "tab\\there \\"q\\""\nb: \'two\n\n  lines\'\nc: \'one\n  folded\'\nd: x', "t")
        expect("PyYAML's double-quoted escapes and multi-line single-quoted scalars read back",
               d == {"a": 'tab\there "q"', "b": "two\nlines", "c": "one folded", "d": "x"})
        d = load_front('a: plain words\n  folded\nb: "tab\\there\\\n  \\ next"\nc:\n- an item\n  folded\n- \'two\n\n  lines\'\n'
                       'd:\n  reason: a reason\n    folded\ne: x', "t")
        expect("PyYAML's values folded at 80 columns read back: plain, double-quoted, list items and map values",
               d == {"a": "plain words folded", "b": "tab\there next", "c": ["an item folded", "two\nlines"],
                     "d": {"reason": "a reason folded"}, "e": "x"})
        fm = {"a": "plain words, with a comma", "b": "with: a colon", "c": "2026-01-01", "d": "yes", "e": 7, "f": "", "g": "- leading",
              "h": "ends with colon:", "i": "has # hash", "j": "a\nnewline", "k": "it's", "l": "lib:key#ex", "m": True, "n": None, "o": "1.5"}
        back = load_front(dump_front(fm), "t")
        expect("every scalar shape round-trips", back == fm)
        expect("plain where PyYAML is plain, quoted where it quotes",
               dump_front({"a": fm["a"], "k": fm["k"], "l": fm["l"]}) == "a: plain words, with a comma\nk: it's\nl: lib:key#ex"
               and dump_front({"b": fm["b"], "c": fm["c"], "d": fm["d"], "o": fm["o"]}) == "b: 'with: a colon'\nc: '2026-01-01'\nd: 'yes'\no: '1.5'")


def section_03():
    # the cards' model: ideas, questions and tasks live in decks and hands, their standing calculated, their piles read from the state
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        cfg = Config(root)
        today, yesterday = "2026-11-13", "2026-11-12"
        (root / "res.md").write_text("Done.\n")
        res = str(root / "res.md")

        def go(argv, ok=True, day=today):
            rc, payload = dispatched(cfg, argv, today=day, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        mint = lambda argv, day=today: go(argv, day=day)["created"][0]
        card = lambda i: load_all(cfg)[i]
        stand = lambda i: standing_words(cfg, load_all(cfg), card(i), today)
        said = lambda p: (p["problems"] or [{"msg": ""}])[0]["msg"]

        def usage_error(argv):
            with contextlib.redirect_stderr(io.StringIO()):
                try:
                    dispatched(cfg, argv, today=today, as_json=True, quiet=True)
                except SystemExit as e:
                    return e.code == 2
            return False

        # the decks: a card lands in the common deck unless it is minted for someone
        i1, q1, t1 = mint(["idea", "an idea"]), mint(["question", "a question", "--for", "agent"]), mint(["task", "a task", "--for", "owner"])
        t2, t3 = mint(["task", "a common task", "--for", "common"]), mint(["task", "another common task"])
        expect("a card is minted into the common deck, owner null, unless --for names an owner, whose deck it lands in; `common` names the common deck",
               [card(i)["owner"] for i in (i1, q1, t1, t2, t3)] == [None, "agent", "owner", None, None]
               and all(card(i)["drawn"] is None and card(i)["started"] is None and card(i)["state"] == "open" for i in (i1, q1, t1))
               and all(stand(i) == "ready" for i in (i1, q1, t1)))
        go(["task", "x", "--for", "nobody"], ok=False)
        try:
            (root / "bad.toml").write_text("[hand]\ncommon = 2\n")
            shutil.copy(root / "flow.toml", root / "flow.toml.keep")
            shutil.copy(root / "bad.toml", root / "flow.toml")
            Config(root)
            expect("flow.toml's [hand] refuses an owner named common, the word for the common deck", False)
        except Refused as e:
            expect("flow.toml's [hand] refuses an owner named common, the word for the common deck", "common" in str(e) and "common deck" in str(e))
        finally:
            shutil.copy(root / "flow.toml.keep", root / "flow.toml")

        # drawn into a hand: any of the three kinds, from the common deck or the draw's owner's own; `started` written the first time
        p = go(["draw", i1, "--owner", "agent"])
        expect("an idea is drawn into a hand like a task: owner, drawn and started written, the standing held",
               card(i1)["owner"] == "agent" and card(i1)["drawn"] == today and card(i1)["started"] == today and stand(i1) == "held"
               and p["records"][0]["standing"] == "held" and p["records"][0]["pile"] is None)
        p = go(["draw", i1, "--owner", "owner"], ok=False)
        expect("a card in a hand is refused, the holder named", "in agent's hand already" in said(p) and "flow pass" in said(p))
        p = go(["draw", t1, "--owner", "agent"], ok=False)
        expect("a card in another owner's deck is refused, `flow pass` named", "in owner's deck" in said(p) and "flow pass" in said(p))
        go(["draw", q1, "--owner", "agent"], day=yesterday)
        expect("a question is drawn from its owner's own deck", card(q1)["drawn"] == yesterday and card(q1)["started"] == yesterday and stand(q1) == "held")
        # return: out of the hand into the owner's deck, owner kept, the note required
        expect("return without a note is a usage error", usage_error(["return", q1]))
        go(["return", q1, "--note", "  "], ok=False)
        go(["return", q1, "--note", "nothing came of it today"])
        expect("return puts the card into its owner's deck: drawn cleared, owner and started kept, a returned note in the body, ready again",
               card(q1)["owner"] == "agent" and card(q1)["drawn"] is None and card(q1)["started"] == yesterday and stand(q1) == "ready"
               and card(q1).body.rstrip().endswith(f"{today} — returned: nothing came of it today"))
        p = go(["return", q1, "--note", "again"], ok=False)
        expect("return on a card in no hand says it is in its owner's deck already and advises no draw",
               f"{q1} is in agent's deck already, in no hand" in said(p) and "draw" not in said(p))
        with tempfile.TemporaryDirectory() as tb:  # a body read from any readable path: a pipe, as `--body <(...)` is, no regular file
            def refused_as(path):
                try:
                    read_body(path)
                except Refused as e:
                    return str(e)
            expect("a missing path is refused as it was, and a directory is refused too",
                   refused_as(str(Path(tb) / "no-such.md")) == f"body file not found: {Path(tb) / 'no-such.md'}"
                   and refused_as(tb) == f"body file is a directory: {tb}")
            (Path(tb) / "latin.md").write_bytes(b"\xff\xfe not utf-8\n")
            expect("a file that is not UTF-8 is refused in words, naming the byte, and not with a traceback",
                   "latin.md: not UTF-8 (invalid start byte at byte 0)" in (refused_as(str(Path(tb) / "latin.md")) or ""))
            if hasattr(os, "geteuid") and os.geteuid() != 0:
                (Path(tb) / "locked.md").write_text("x\n", encoding="utf-8")
                (Path(tb) / "locked.md").chmod(0)
                expect("an unreadable file is refused as one that cannot be read, not as one not found",
                       (refused_as(str(Path(tb) / "locked.md")) or "").startswith(f"body file cannot be read: {Path(tb) / 'locked.md'} ("))
            if os.name != "nt" and Path("/dev/fd").is_dir():
                rfd, wfd = os.pipe()
                os.write(wfd, "A body from a pipe.\n".encode())
                os.close(wfd)
                try:
                    expect("read_body reads a pipe, as `--body <(…)` names one", read_body(f"/dev/fd/{rfd}") == "A body from a pipe.\n")
                finally:
                    os.close(rfd)
        tx = go(["task", "a task removed before any return"])["created"][0]
        go(["remove", tx, "--reason", "it stood here to test a return"])
        p = go(["return", tx, "--note", "too late"], ok=False)
        expect("return on a closed card says it is in no deck and no hand, with nothing to return", f"{tx} is removed: a closed card is in no deck and no hand" in said(p))
        go(["draw", q1, "--owner", "agent"])
        expect("a second draw writes the new hold and keeps the first started date", card(q1)["drawn"] == today and card(q1)["started"] == yesterday)
        # pass: one transition between decks, a note required, out of any hand
        p = go(["pass", i1, "--to", "owner", "--note", "the person's to decide"])
        expect("pass moves a held card to another deck, out of its hand, started kept, the note dated `passed from A to B`",
               card(i1)["owner"] == "owner" and card(i1)["drawn"] is None and card(i1)["started"] == today and stand(i1) == "ready"
               and card(i1).body.rstrip().endswith(f"{today} — passed from agent to owner: the person's to decide") and p["notices"] == [])
        p = go(["pass", i1, "--to", "owner", "--note", "again"], ok=False)
        expect("pass refuses a card in that deck already", "in owner's deck already" in said(p))
        p = go(["pass", q1, "--to", "agent", "--note", "again"], ok=False)
        expect("pass to the owner whose hand holds the card is a return, named", "flow return" in said(p))
        go(["pass", t1, "--to", "common", "--note", "  "], ok=False)
        go(["pass", t1, "--to", "nobody", "--note", "n"], ok=False)
        expect("pass without a note is a usage error", usage_error(["pass", t1, "--to", "common"]))
        r = subprocess.run([sys.executable, __file__, "--root", str(root), "pass", t1, "--to", "common", "--note", "nobody is on it"],
                           capture_output=True, text=True)
        expect("the command line reads `pass --to` as the pass's flag, never as an abbreviation of the global --today",
               r.returncode == 0 and card(t1)["owner"] is None and card(t1)["drawn"] is None and "passed from owner to common" in card(t1).body)
        flow_cmd = [sys.executable, __file__, "--root", str(root), "--today", today]
        was_clean = subprocess.run(flow_cmd + ["check"], capture_output=True, text=True).returncode == 0
        pipe = subprocess.Popen([flow_cmd[0], "-u", *flow_cmd[1:]] + minted(["idea", "An idea minted with the output closed", "--summary", "s"]), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        pipe.stdout.close()  # unbuffered, so the first print meets the closed pipe, as `| head -1` goes
        pipe.wait()
        r = subprocess.run(flow_cmd + ["check"], capture_output=True, text=True)
        expect("a transition whose output is closed early still writes the index first: the check is as clean as before it",
               was_clean and r.returncode == 0 and any(x["title"] == "An idea minted with the output closed" for x in load_all(cfg).values()))
        for x in [x for x in load_all(cfg).values() if x["title"] == "An idea minted with the output closed"]:
            x.path.unlink()  # the tree goes on as it was
        dispatched(cfg, ["index"], today=today, as_json=True, quiet=True)
        p = go(["pass", t1, "--to", "common", "--note", "again"], ok=False)
        expect("a card passed to the common deck has owner null, and pass refuses the common deck's own", card(t1)["owner"] is None and "common deck already" in said(p))
        # a held card that must wait is returned by the park or the block in the same command, which says so
        go(["draw", t2, "--owner", "agent"])
        txt = text_of(cfg, ["block", t2, "--on", "the vendor's reply", "--reason", "needs the vendor"])
        expect("block on a held card returns it to its owner's deck in the same command and says so; its standing is blocked",
               card(t2)["drawn"] is None and card(t2)["owner"] == "agent" and stand(t2) == "blocked" and f"returned {t2} (left agent's hand for agent's deck; a blocked card is not held){dash_title(load_all(cfg), t2)}\n" in txt and f"changed {t2} (" in txt)
        go(["unblock", t2])
        expect("a block cleared leaves the card in its owner's deck until a draw", stand(t2) == "ready" and card(t2)["owner"] == "agent")
        go(["draw", t2, "--owner", "agent"])
        p = go(["park", t2, "--reason", "set down", "--revival", "when asked"])
        expect("park on a held card returns it too, `returned` in the answer; the standing is parked, and a parked card is not drawn",
               p["returned"] == [{"id": t2, "owner": "agent"}] and card(t2)["drawn"] is None and stand(t2) == "parked")
        go(["unpark", t2])
        go(["draw", t2, "--owner", "agent"])
        txt = text_of(cfg, ["park", t2, "--reason", "set down again", "--revival", "when asked"])
        expect("park on a held card says a parked card is not held, as block says a blocked one is not",
               f"returned {t2} (left agent's hand for agent's deck; a parked card is not held){dash_title(load_all(cfg), t2)}\n" in txt)
        go(["draw", t2, "--owner", "agent"], ok=False)
        go(["block", t3, "--on", "the release", "--reason", "r"])
        go(["park", t3, "--reason", "r", "--revival", "v"])
        expect("a card both parked and blocked reads `parked, blocked`", stand(t3) == "parked, blocked")
        p = go(["park", i1, "--reason", "r", "--revival", "v"], ok=False)
        expect("an idea is never parked or blocked", "never parked or blocked" in said(p))
        go(["unpark", t3])
        go(["unblock", t3])
        go(["unpark", t2])
        raw = load_all(cfg)[t3]
        raw.fm.update(owner="agent", drawn=today, started=today, parked={"date": today, "reason": "r", "revival": None})
        raw.path.write_text(render(raw.fm, raw.body))
        expect("a held card carrying a wait fails the check, V9", any(x["code"] == "V9" and "parking or a block" in x["msg"] for x in validate(cfg, load_all(cfg), today)[0]))
        raw.fm.update(owner=None, drawn=None, started=None, parked=None)
        raw.path.write_text(render(raw.fm, raw.body))
        go(["index"])
        # the hand's limit counts the three kinds
        cfg.hand["agent"] = 2
        go(["draw", t3, "--owner", "agent"])  # q1 is in the hand already
        p = go(["draw", t2, "--owner", "agent"], ok=False)
        expect("the hand's limit counts the three kinds alike", "hand is full (2 of 2)" in said(p))
        cfg.hand["agent"] = 4
        go(["return", t3, "--note", "the limit was a test"])
        go(["return", q1, "--note", "the limit was a test"])
        # ranks: an idea is ranked beside a question and a task, in every form
        go(["rank", i1, "1"])
        go(["rank", q1, "2"])
        go(["rank", t3, "3"])
        go(["rank", "--set", t3, i1, q1])
        go(["rank", i1, "1", "--insert"])
        expect("an idea is ranked, by number, by --insert and by --set, like a question and a task",
               [card(x)["rank"] for x in (i1, t3, q1)] == [1, 2, 3])
        go(["draw", i1, "--owner", "owner"])
        txt = text_of(cfg, ["index", "--print"])
        expect("the index marks a held card on the ranked list with its holder, and lists each owner's deck beside the hand",
               "1. `" + i1 + "` — an idea\n   held by owner" in txt and "agent's deck, " in txt and f"- `{q1}` — a question [question" in txt)
        # a task minted from a ranked question takes no place: ranks are written only by `flow rank`
        go(["rank", "--set", t3, q1])
        qa = mint(["question", "a second ranked question"])
        go(["rank", qa, "3"])
        p = go(["task", "prove the lemma", "--ref", q1])
        ta = p["created"][0]
        expect("planted: a task minted --ref a ranked question gets no rank, and the ranked list stays as it was",
               card(ta)["rank"] is None and card(qa)["rank"] == 3 and card(q1)["rank"] == 2 and not p.get("ranked") and not p["reranked"]
               and card(ta)["owner"] is None)
        txt = text_of(cfg, ["task", "second move", "--ref", q1])
        tb = next(i for i in load_all(cfg) if i.startswith("task-") and card(i)["title"] == "second move")
        expect("the next task of the same question is unranked too, and the text prints no `ranked` or `re-ranked`",
               card(tb)["rank"] is None and "ranked" not in txt and card(qa)["rank"] == 3)
        tc = mint(["task", "with two questions", "--ref", qa, "--ref", q1])
        td = mint(["task", "from a task and an unranked idea", "--ref", ta, "--ref", i1])
        te = mint(["task", "from an unranked question", "--ref", mint(["question", "an unranked question"])])
        expect("no mint places a task: with two ranked questions, a task, an idea or an unranked question referenced, each is unranked",
               all(card(x)["rank"] is None for x in (tc, td, te)) and card(qa)["rank"] == 3)
        go(["rank", "--set", t3, q1, qa, tc])
        expect("a ranking places a task, as it places any card", [card(x)["rank"] for x in (t3, q1, qa, tc)] == [1, 2, 3, 4])
        go(["rank", tc, "--clear"])
        go(["check"])
        # closings: a card leaves its deck and its hand, keeps started, and goes to a pile
        go(["draw", tb, "--owner", "agent"])
        p = go(["remove", tb, "--reason", "r"], ok=False)
        expect("remove refuses a started task and names abort", "flow abort" in said(p) and "was started" in said(p))
        p = go(["abort", td, "--reason", "r"], ok=False)
        expect("abort refuses a task never started and names remove", "never started" in said(p) and "flow remove" in said(p))
        go(["return", tb, "--note", "later"])
        tm = mint(["task", "a task made at once"])
        p = go(["make", tm, "--resolution", res])
        expect("planted: make closes a task that is in no hand and was never drawn, saying nothing of the hand: archived, owner and drawn cleared, "
               "started still null, its resolution in the body, in the discard pile",
               card(tm)["state"] == "done" and card(tm)["owner"] is None and card(tm)["drawn"] is None and card(tm)["started"] is None
               and pile_of(card(tm)) == "discard" and "archive" in str(card(tm).path) and "resolution:" in card(tm).body
               and not any("hand" in str(x) for x in p["problems"]) and p["ok"])
        go(["abort", tb, "--reason", "a started task, in its deck", "--resolution", res])
        expect("abort takes a started task that is held or not: it is archived, owner and drawn cleared, started kept, in the graveyard",
               card(tb)["state"] == "aborted" and card(tb)["owner"] is None and card(tb)["drawn"] is None and card(tb)["started"] == today
               and "archive" in str(card(tb).path) and pile_of(card(tb)) == "graveyard" and card(tb)["rank"] is None)
        go(["draw", ta, "--owner", "agent"])
        go(["make", ta, "--resolution", res])
        expect("a task made is in the discard pile, in no deck and no hand", pile_of(card(ta)) == "discard" and card(ta)["owner"] is None and card(ta)["started"] == today)
        go(["remove", td, "--reason", "never started"])
        expect("a task removed, never started, is in the graveyard", pile_of(card(td)) == "graveyard" and card(td)["started"] is None)
        go(["check"])
        go(["draw", q1, "--owner", "agent"])
        go(["finding", "F", "--evidence", "reference:https://example.org/f", "--answers", q1])
        expect("a question answered is in the discard pile, its hand and its deck cleared, started kept, its rank closed up",
               pile_of(card(q1)) == "discard" and card(q1)["owner"] is None and card(q1)["drawn"] is None and card(q1)["started"] == yesterday)
        go(["reopen", q1, "--reason", "a second look"])
        expect("reopen brings the card back into the common deck, ready", card(q1)["owner"] is None and stand(q1) == "ready" and pile_of(card(q1)) is None)
        qw = mint(["question", "to be wrong"])
        go(["wrong", qw, "--reason", "badly put"])
        qi = mint(["question", "to be impossible"])
        go(["impossible", qi, "--by", next(i for i in load_all(cfg) if i.startswith("finding-"))])
        iw = mint(["idea", "an idea to consume"])
        go(["question", "from the idea", "--ref", iw])
        go(["rank", iw, "1", "--insert"])
        go(["draw", iw, "--owner", "agent"])
        go(["consume", iw])
        expect("an idea consumed is in the discard pile and leaves the ranked list; wrong is in the graveyard, impossible in the discard pile",
               pile_of(card(iw)) == "discard" and card(iw)["rank"] is None and card(iw)["owner"] is None and card(iw)["started"] == today
               and pile_of(card(qw)) == "graveyard" and pile_of(card(qi)) == "discard")
        ir = mint(["idea", "an idea to remove"])
        go(["rank", ir, "1", "--insert"])
        go(["remove", ir, "--reason", "r"])
        expect("an idea removed is in the graveyard and leaves the ranked list", pile_of(card(ir)) == "graveyard" and card(ir)["rank"] is None)
        go(["rank", ir, "1"], ok=False)
        # the views
        ready = [r["id"] for r in go(["find", "--ready"])["records"]]
        expect("find --ready lists the cards a refill may draw, of the three kinds, never a held, parked or blocked one",
               {q1, t3} <= set(ready) and i1 not in ready and ta not in ready and all(stand(i) == "ready" for i in ready)
               and {card(i).type for i in ready} >= {"question", "task"})
        go(["park", t3, "--reason", "r", "--revival", "v"])
        expect("a parked card is out of --ready and in --parked", t3 not in [r["id"] for r in go(["find", "--ready"])["records"]]
               and t3 in [r["id"] for r in go(["find", "--parked"])["records"]])
        go(["unpark", t3])
        expect("find --held lists the cards in a hand, of every kind", [r["id"] for r in go(["find", "--held"])["records"]] == [i1])
        deck_agent = [r["id"] for r in go(["find", "--deck", "agent"])["records"]]
        deck_common = [r["id"] for r in go(["find", "--deck", "common"])["records"]]
        expect("find --deck lists an owner's cards that are in no hand, --deck common the common deck's",
               t2 in deck_agent and i1 not in deck_agent and q1 in deck_common and i1 not in deck_common and t2 not in deck_common)
        go(["find", "--deck", "nobody"], ok=False)
        discard = [r["id"] for r in go(["find", "--pile", "discard"])["records"]]
        grave = [r["id"] for r in go(["find", "--pile", "graveyard"])["records"]]
        expect("find --pile lists a pile: done, consumed, answered and impossible in the discard, removed, aborted and wrong in the graveyard",
               {ta, iw, qi} <= set(discard) and {tb, td, qw, ir} <= set(grave) and not set(discard) & set(grave))
        go(["find", "--pile", "attic"], ok=False)
        for word in ("ready", "active"):
            p = go(["find", "--state", word], ok=False)
            expect(f"--state {word} is refused with the new way", "--ready" in said(p) and "--held" in said(p))
        txt = text_of(cfg, ["find", "--id", t3, "--id", ta])
        expect("find's rows show the standing of an open card and the pile of a closed one", f"{t3} | open (ready) |" in txt and f"{ta} | done (discard pile) |" in txt)
        txt = text_of(cfg, ["show", ta]) + text_of(cfg, ["show", i1])
        expect("show names a closed card's pile and an open card's standing and place",
               "pile: discard" in txt and "standing: held (in owner's hand)" in txt)
        # state: each owner's hand with the ages, each deck with its cards' standings, the common deck as a count
        lines = state_lines(cfg, recs=load_all(cfg), today="2026-11-16")[0]
        expect("state prints each owner's hand in full with the ages, each owner's deck with every card's standing, the common deck as a count",
               any("owner's hand: 1 held, no limit:" in l for l in lines) and any(f"{i1} — an idea (idea, drawn {today}, 3 days; started {today})" in l for l in lines)
               and any("agent's deck: " in l for l in lines) and any(f"{t2} — a common task (task, ready)" in l for l in lines)
               and any("the common deck: " in l and "on the ranked list above" in l for l in lines) and not any("## Hand" in l for l in lines))
        p = dispatched(cfg, ["state", "--check"], today="2026-11-16", as_json=True, quiet=True)[1]
        expect("state --check prints each held card with its drawn date and its age in days, and fails on none",
               any(h.startswith(f"owner: {i1}") and f"drawn {today}, 3 days" in h for h in p["hands"]) and not p["problems"])
        pm = pages_manifest(cfg)
        lst = next(r for r in pm["routes"] if r["path"] == "/flow/list")
        expect("the page manifest lists the standing and the new filters, and a task's live state is open",
               "standing" in lst["columns"] and "ready" in lst["flags"] and {"deck", "pile"} <= {p["name"] if isinstance(p, dict) else p for p in lst["params"]}
               and any(n["label"] == "Tasks" and "state=open" in n["path"] for n in pm["nav"]))
        go(["index"])
        expect("the cards' tree checks green", go(["check"])["problems"] == [])


def section_04():
    # the refill: a hand filled by rank to its limit, each ranked card passed over said with why
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        cfg = Config(root)
        today = "2026-11-13"

        def go(argv, ok=True):
            rc, payload = dispatched(cfg, argv, today=today, as_json=True, quiet=True)
            expect(" ".join(argv[:3]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        mint = lambda argv: go(argv)["created"][0]
        card = lambda i: load_all(cfg)[i]
        said = lambda p: (p["problems"] or [{"msg": ""}])[0]["msg"]
        i1, tp, tb = mint(["idea", "an idea"]), mint(["task", "a parked task"]), mint(["task", "a blocked task"])
        qd, tr, qr = mint(["question", "in the person's deck", "--for", "owner"]), mint(["task", "a ready task"]), mint(["question", "a ready question"])
        tu, tz = mint(["task", "an unranked task"]), mint(["task", "one more ready task"])
        go(["park", tp, "--reason", "set down", "--revival", "when asked"])
        go(["block", tb, "--on", "2099-01-01", "--reason", "later"])
        go(["rank", "--set", i1, tp, tb, qd, tr, qr, tz])
        p = go(["draw", "--refill", "--owner", "agent"])
        expect("a refill draws by rank every ready card of the common deck or the owner's own, of the three kinds, and writes owner, drawn and started",
               [d["id"] for d in p["drawn"]] == [i1, tr, qr, tz] and all(card(i)["owner"] == "agent" and card(i)["drawn"] == today
                                                                          and card(i)["started"] == today for i in (i1, tr, qr, tz)))
        expect("a refill passes over the parked card, the card whose block holds and the card in the person's deck, each said with why, in rank order",
               p["skipped"] == [{"id": tp, "type": "task", "rank": 2, "why": "parked"},
                                {"id": tb, "type": "task", "rank": 3, "why": "blocked on 2099-01-01"},
                                {"id": qd, "type": "question", "rank": 4, "why": "in owner's deck"}])
        expect("a refill reports the hand's count and limit, and stops at the limit: the card ranked below it is not touched",
               p["hand"] == {"owner": "agent", "count": 4, "limit": 4, "room": 0} and card(tz)["drawn"] == today)
        go(["return", tz, "--note", "room again"])
        go(["rank", tz, "--clear"])
        p = go(["draw", "--refill", "--owner", "agent"])
        expect("a refill never draws an unranked card, even a ready one in the common deck, and says how many there are",
               p["drawn"] == [] and card(tz)["drawn"] is None and card(tu)["drawn"] is None and p["hand"]["count"] == 3 and p["hand"]["room"] == 1
               and p["unranked_ready"] == 2)
        txt = text_of(cfg, ["draw", "--refill", "--owner", "agent"])
        expect("the text lists each card in rank order, drawn or passed over, then the hand as `3 of 4` with the room left",
               "passed over " + tp + f" (rank 2, task){dash_title(load_all(cfg), tp)}\n  why: parked\n" in txt and "agent's hand: 3 of 4, room for 1" in txt
               and txt.index("passed over " + tb) < txt.index("passed over " + qd) and "unranked and a refill never draws one" in txt)
        go(["return", i1, "--note", "q"])
        go(["return", tr, "--note", "q"])
        go(["rank", tr, "1", "--insert"])
        go(["rank", tz, "7"])
        p = go(["draw", "--refill", "--owner", "agent"])
        expect("a refill fills a hand left under its limit by rank from the top: the card ranked first goes in first",
               [d["id"] for d in p["drawn"]] == [tr, i1, tz] and p["hand"]["count"] == 4)
        p = go(["draw", "--refill", "--owner", "agent"])
        txt = text_of(cfg, ["draw", "--refill", "--owner", "agent"])
        expect("a hand already full draws nothing and says so, exit 0", p["drawn"] == [] and p["changed"] == [] and p["hand"]["room"] == 0
               and "nothing drawn: agent's hand is full" in txt and "agent's hand: 4 of 4, full" in txt)
        expect("whatsnext's report names the ranked cards that are blocked or parked as that, after a refill that reached none of them",
               p["skipped"] == [] and f"- Ranked, and blocked or parked: `{tp}`, parked; `{tb}`, blocked on 2099-01-01\n" in text_of(cfg, ["report", "whatsnext"]))
        p = go(["draw", "--refill", "--owner", "owner"], ok=False)
        expect("a refill is refused for a hand with no limit, the way to draw named", "no limit" in said(p) and "flow draw ID" in said(p))
        p = go(["draw", i1, "--refill", "--owner", "agent"], ok=False)
        expect("an ID with --refill is refused", "not both" in said(p))
        p = go(["draw", "--owner", "agent"], ok=False)
        expect("a draw with neither an ID nor --refill is refused", "--refill" in said(p))
        go(["draw", "--refill", "--owner", "nobody"], ok=False)
        go(["check"])

        # the dry run: the refill's choice and its words, nothing written
        go(["return", tz, "--note", "q"])
        go(["return", tr, "--note", "q"])
        tree = lambda: {p: (p.stat().st_mtime_ns, p.stat().st_mode, None if p.is_dir() else p.read_bytes()) for p in (root, *root.rglob("*"))}
        stood = tree()
        note = io.StringIO()
        with contextlib.redirect_stderr(note):
            dry = text_of(cfg, ["draw", "--refill", "--owner", "agent", "--dry-run"])
        held, locked = globals()["project_lock"], []
        globals()["project_lock"] = lambda *a: locked.append(a) or contextlib.nullcontext()
        try:
            p = go(["draw", "--refill", "--owner", "agent", "--dry-run"])
        finally:
            globals()["project_lock"] = held
        expect("a dry run takes no lock, so it waits for no writer", locked == [])
        expect("a dry run of the refill writes nothing: no record, no index, no file made, no mode or time changed", tree() == stood)
        expect("a dry run answers with the cards it would draw and the hand it would leave, and names none as changed",
               [d["id"] for d in p["drawn"]] == [tr, tz] and p["hand"]["count"] == 4 and p["changed"] == [] and p["records"] == [] and p["dry_run"] is True)
        expect("a dry run says on the standard error that nothing was written", note.getvalue() == "flow: dry run, nothing was written\n")
        made = text_of(cfg, ["draw", "--refill", "--owner", "agent"])
        expect("the refill that follows a dry run prints what the dry run printed, and the line of the index it wrote",
               dry != "" and made == dry + f"index refreshed: {rel(cfg, cfg.index)}\n")
        go(["return", tr, "--note", "q"])
        stood = tree()
        p = go(["draw", tr, "--owner", "agent", "--dry-run"], ok=False)
        expect("--dry-run without --refill is refused, nothing written", "--dry-run goes with --refill" in said(p) and tree() == stood)
        p = go(["draw", "--refill", "--owner", "owner", "--dry-run"], ok=False)
        expect("a dry run is refused where the refill is", "no limit" in said(p))
        (root / "rows.jsonl").write_text(json.dumps({"do": "draw", "refill": True, "owner": "agent", "dry-run": True}) + "\n", encoding="utf-8")
        stood = tree()
        p = go(["batch", str(root / "rows.jsonl")], ok=False)
        expect("a dry run is no row of a batch", "no row of a batch" in said(p) and tree() == stood)


def section_05():
    # the doctor reads v0.8.0's shape: a task ready or active, a closed task with its drawn date, a question with no owner
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        cfg = Config(root)
        today = "2026-11-13"
        (root / "res.md").write_text("Done.\n")
        run8 = lambda argv: dispatched(cfg, argv, today=today, as_json=True, quiet=True)
        for argv in (["idea", "a drawn idea"], ["question", "a question"], ["task", "a ready task"], ["task", "an active task"],
                     ["task", "a closed task"], ["task", "a decision task", "--tag", "decision"]):
            run8(argv)
        for argv in (["draw", "idea-0001", "--owner", "agent"], ["draw", "task-0002", "--owner", "agent"], ["draw", "task-0003", "--owner", "agent"],
                     ["make", "task-0003", "--resolution", str(root / "res.md")]):
            run8(argv)
        recs = load_all(cfg)

        def v08(id_, fn):
            fm = dict(recs[id_].fm)
            fn(fm)
            recs[id_].path.write_text(render(fm, recs[id_].body))
        v08("idea-0001", lambda fm: fm.pop("started"))
        v08("question-0001", lambda fm: [fm.pop(k) for k in ("owner", "drawn", "started")])
        v08("task-0001", lambda fm: fm.update(state="ready") or fm.pop("started"))
        v08("task-0002", lambda fm: fm.update(state="active") or fm.pop("started"))
        v08("task-0003", lambda fm: fm.update(drawn="2026-11-10") or fm.pop("started"))
        v08("task-0004", lambda fm: fm.update(state="ready") or fm.pop("started"))
        rc, pl = run8(["check"])
        expect("a v0.8.0 tree fails V3 on a task's old state, with `flow doctor` named",
               rc == 1 and any(x["code"] == "V3" and "'ready'" in x["msg"] and "flow doctor" in x["msg"] for x in pl["problems"]))
        rc, pl = run8(["doctor"])
        said8 = [x["was"] + " — " + x["now"] for x in pl["mechanical"]]
        expect("the doctor reads a task's ready and active as open, an active task's and a drawn idea's started from drawn, a closed task's drawn as started, "
               "and adds the fields the three kinds lack",
               pl["summary"].get("task-state") == 3 and pl["summary"].get("started") == 2 and pl["summary"].get("field") == 5
               and any("state: active — state: open, started: its drawn date" in x for x in said8)
               and any("drawn: 2026-11-10 on a task that is done — started: 2026-11-10 and drawn: null" in x for x in said8))
        if pl["summary"].get("task-state") != 3:
            print("      ", pl["summary"], "\n       ", "\n        ".join(said8))
        expect("the doctor's line on a decision task says the pass where it said the park",
               any("kind: decision" in x["msg"] and "flow pass T --to OWNER --note" in x["msg"] for x in pl["problems"]))
        rc, pl = run8(["doctor", "--fix"])
        recs = load_all(cfg)
        expect("doctor --fix writes the cards' fields: states open, the held cards stay held with their started, the closed task's day moved, a ready task in the common deck",
               pl["fixed"].get("task-state") == 3 and recs["task-0001"]["state"] == "open" and recs["task-0001"]["owner"] is None and recs["task-0001"]["started"] is None
               and recs["task-0002"]["state"] == "open" and recs["task-0002"]["owner"] == "agent" and recs["task-0002"]["drawn"] == today
               and recs["task-0002"]["started"] == today and recs["idea-0001"]["started"] == today and recs["idea-0001"]["drawn"] == today
               and recs["idea-0001"]["rank"] is None and recs["question-0001"]["owner"] is None and recs["question-0001"]["started"] is None
               and recs["task-0003"]["drawn"] is None and recs["task-0003"]["started"] == "2026-11-10" and recs["task-0003"]["owner"] is None
               and all(list(r.fm) == list(SCHEMA[r.type]) for r in recs.values()))
        rc, pl = run8(["pass", "task-0004", "--to", "owner", "--note", "the person's decision"])
        rc, pl = run8(["doctor"])
        expect("a decision task passed to the person's deck settles the doctor's line", not any("kind: decision" in x["msg"] for x in pl["problems"]))
        rc, pl = run8(["check"])
        expect("the migrated tree passes the check, and the hands hold what they held", rc == 0 and not pl["problems"]
               and [r.id for r in held_by(load_all(cfg), "agent")] == ["idea-0001", "task-0002"])
        rc, pl = run8(["doctor"])
        expect("and the doctor finds nothing left", rc == 0 and not pl["problems"] and not pl["mechanical"])


def section_06():
    # init: a fresh project, checked green at once
    for _ in (0,):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = argparse.Namespace(records="records", log=None, owner=None, force=False)
            written = do_init(root, a)
            cfg = Config(root)
            problems, _, cov = validate(cfg, load_all(cfg), "2026-10-23")
            expect("init: a tree that checks green",
                   not problems and cfg.kinds == TYPES and "flow.toml" in written
                   and all((cfg.research / d).is_dir() for d in ("archive", "findings", "goals", "directions")))
            rc, payload = dispatched(cfg, ["idea", "the first idea"], today="2026-10-23", as_json=True, quiet=True)
            expect("init: the first idea lands", rc == 0 and payload["created"] == ["idea-0001"])
            try:
                do_init(root, a)
                expect("init refuses over an existing flow.toml", False)
            except Refused:
                expect("init refuses over an existing flow.toml", True)


def section_07():
    # the bindings a hand writes: the defaults the kit knows no prover by, and the refusals
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "flow.toml").write_text("[hand]\nroot = 2\n")
        cfg = Config(root)
        expect("a bare flow.toml: records/, INBOX.md at the root, the five shipped evidence forms",
               cfg.records_name == "records" and cfg.inbox == root / "INBOX.md" and cfg.forms == SHIPPED_FORMS
               and cfg.ev_decl.match("src/Foo.agda#bar") and not cfg.ev_decl.match("papers/a.md#x"))
        expect("formal evidence with no formal.toml at the root is unchecked, not failed, and the coverage says why",
               cfg.resolvers["formal"] == ([], "no formal.toml at the root")
               and resolve_evidence(cfg, "formal:src/Foo.agda#bar", {}).startswith("unchecked: no resolver for formal (no formal.toml at the root)"))
        (root / "flow.toml").write_text("[evidence]\nmanifest = \"decls.txt\"\nmanifest_roots = \"lean\"\n")
        old = Config(root)
        expect("a flow.toml with the manifest bindings of the models before is read, and nothing refuses on them", old.resolvers["formal"][0] == [])
        for ev, why in (('[evidence.resolvers]\nstated = ["x"]\n', "resolves"), ('[evidence.resolvers]\nBench = ["x"]\n', "one lowercase word"),
                        ('[evidence.resolvers]\nformal = [1]\n', "list of strings"), ('[evidence]\nresolvers = "x"\n', "is a table")):
            (root / "flow.toml").write_text(ev)
            try:
                Config(root)
                said = ""
            except Refused as e:
                said = str(e)
            expect(f"flow.toml's resolvers refused: {why}", why in said)
        (root / "flow.toml").write_text('[evidence]\nforms = ["formal", "benchmark"]\n[evidence.resolvers]\nformal = "frm"\nbenchmark = ["bench", "run"]\nother = []\n')
        c4 = Config(root)
        expect("a bound command is the whole command: a string is one word, [] turns a form's resolver off, and a bound form is the resolver's",
               c4.resolvers == {"formal": (["frm"], "flow.toml's [evidence.resolvers]"), "benchmark": (["bench", "run"], "flow.toml's [evidence.resolvers]"),
                                "other": ([], "disabled in flow.toml's [evidence.resolvers]")}
               and c4.resolved == ("formal", "benchmark") and c4.opaque_forms == ("peer-reviewed", "formal", "benchmark"))
        # the formal resolver found as the library is: formal.toml at the root, then the plugin beside the research one in one of
        # three places, then PATH
        with tempfile.TemporaryDirectory() as t5:
            base = Path(t5)
            proj = base / "proj"
            proj.mkdir()
            words = lambda here: find_resolver(proj, here)
            expect("with no formal.toml at the root no resolver is looked for", words(base / "x" / "a" / "b" / "c" / "flow.py") == ([], "no formal.toml at the root"))
            (proj / "formal.toml").write_text("", encoding="utf-8")
            land = lambda d: (d / "skills" / "land" / "scripts").mkdir(parents=True) or (d / "skills" / "land" / "scripts" / "formal.py").write_text("")
            flow_at = lambda d: d / "skills" / "flow" / "scripts" / "flow.py"
            land(base / "checkout" / "formal")
            cmd, route = words(flow_at(base / "checkout" / "research"))
            expect("a checkout: the formal plugin beside the research plugin, asked `resolve --protocol`",
                   cmd == [sys.executable, str(base / "checkout" / "formal" / "skills" / "land" / "scripts" / "formal.py"), "resolve", "--protocol"]
                   and route == "the formal plugin beside the research plugin")
            land(base / "cache" / "formal" / "0.8.0")
            land(base / "cache" / "formal" / "0.7.0")
            cmd, route = words(flow_at(base / "cache" / "research" / "0.8.0"))
            expect("Claude Code's cache: the formal plugin of the same version, and no other",
                   cmd[1:2] == [str(base / "cache" / "formal" / "0.8.0" / "skills" / "land" / "scripts" / "formal.py")]
                   and route == "the formal plugin beside the research plugin")
            expect("the cache holds another version of formal only: not that one",
                   words(flow_at(base / "cache" / "research" / "0.9.0"))[1] != "the formal plugin beside the research plugin")
            land(base / "flat")
            cmd, route = words(base / "flat" / "skills" / "flow" / "scripts" / "flow.py")
            expect("skills installed flat: the land skill beside the flow skill", cmd[1:2] == [str(base / "flat" / "skills" / "land" / "scripts" / "formal.py")]
                   and route == "the land skill beside the flow skill")
            cmd, route = words(flow_at(base / "alone" / "research"))
            cmd, route = words(Path("/a/flow.py"))
            expect("a script shallower than four directories raises nothing: the places beside it are skipped, then PATH or none",
                   (cmd, route) == (([shutil.which("formal"), "resolve", "--protocol"], "the formal command on PATH") if shutil.which("formal")
                                    else ([], "formal.toml at the root but no formal plugin beside the research plugin or command on PATH")))
            expect("with none beside it: `formal` on PATH where there is one, else none and why",
                   (cmd, route) == (([shutil.which("formal"), "resolve", "--protocol"], "the formal command on PATH") if shutil.which("formal")
                                    else ([], "formal.toml at the root but no formal plugin beside the research plugin or command on PATH")))
        # a form of the project's own bound to a resolver: its targets are the resolver's, read as no path
        with tempfile.TemporaryDirectory() as t6:
            r6 = Path(t6)
            (r6 / "bres.py").write_text('import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({"protocol": 1, "items": {t: {"ok": True} if t == "run-1" '
                                        'else {"unchecked": "not run yet"} if t == "run-2" else {"ok": False, "why": "no such run"} for t in req["items"]}}))\n')
            (r6 / "flow.toml").write_text('[evidence]\nforms = ["benchmark", "reference"]\n[evidence.resolvers]\n'
                                          f'benchmark = [{json.dumps(sys.executable)}, "bres.py"]\n')
            (r6 / "results").mkdir()
            (r6 / "results" / "run-1").write_text("x\n")
            c6 = Config(r6)
            rc6 = lambda argv: dispatched(c6, argv, today="2026-09-25", as_json=True, quiet=True)
            expect("a bound form is held to form:target, the resolver's word taken: ok, unchecked, or refused with its why",
                   resolve_evidence(c6, "benchmark:run-1", {}) is None and resolve_evidence(c6, "benchmark:run-2", {}) == "unchecked: not run yet"
                   and resolve_evidence(c6, "benchmark:run-3", {}) == "no such run" and resolve_evidence(c6, "benchmark:../outside", {}) == "no such run")
            rc, pl = rc6(["finding", "ran", "--evidence", "benchmark:run-1", "benchmark:run-2", "reference:results/run-1"])
            rc_bad, _ = rc6(["finding", "ran", "--evidence", "benchmark:run-3"])
            expect("a mint takes the unchecked item and refuses the one the resolver refuses", rc == 0 and rc_bad == 1)
            rc, pl = rc6(["artifacts"])
            expect("the flow reads no path out of a bound form's target: only the reference is a path", [a["path"] for a in pl["artifacts"]] == ["results/run-1"])
            rc, pl = rc6(["find", "--refers", "run-1"])
            expect("find --refers names no record for a bound form's target taken as a path", rc == 0 and pl["records"] == [])
        (root / "flow.toml").write_text("[evidence]\nforms = [\"Peer Reviewed\"]\n")
        try:
            Config(root)
            expect("a form that is not one lowercase word is refused", False)
        except Refused as e:
            expect("a form that is not one lowercase word is refused", "forms" in str(e))
        a = argparse.Namespace(records="records", log="LOG.md", owner=["me"], force=True)
        written = do_init(root, a)
        cfg = Config(root)
        expect("init --log writes the log with a State paragraph, --owner the owner with a hand of four, the inbox, "
               "and the five shipped evidence forms",
               "LOG.md" in written and "**State.**" in (root / "LOG.md").read_text() and cfg.owners == ("me",) and cfg.hand == {"me": 4}
               and "INBOX.md" in written and cfg.forms == SHIPPED_FORMS and "task" not in cfg.raw and "finding" not in cfg.raw)
        lines, _ = state_lines(cfg)
        expect("flow state prints the new log's top entry", any("the flow set up" in ln for ln in lines))
        (root / "research").mkdir(exist_ok=True)
        txt = text_of(cfg, ["check"])
        expect("check says in words that no resolver is found for formal, and no register and no library is bound",
               "resolver formal unchecked (no formal.toml at the root)" in txt and "probe evidence unchecked (no register bound)" in txt
               and "library: none bound" in txt and "NOT CONFIGURED" not in txt)
        r = subprocess.run([sys.executable, __file__, "--help"], capture_output=True, text=True, cwd=tempfile.gettempdir())
        expect("--help works with no bindings file", r.returncode == 0 and "reopen" in r.stdout and "init" in r.stdout)
        with tempfile.TemporaryDirectory() as bare:
            (Path(bare) / "a.md").write_text("# A\n\nOne. Two on a line.\n", encoding="utf-8")
            r = subprocess.run([sys.executable, __file__, "reflow", "--check", "a.md"], capture_output=True, text=True, cwd=bare)
            expect("reflow --check runs where no flow.toml stands, with the built-in reflow", r.returncode == 1 and "a.md:3" in r.stdout)
            r = subprocess.run([sys.executable, __file__, "done", "task-0001"], capture_output=True, text=True, cwd=bare)
            expect("a guessed verb is answered with its way, not the list of every command",
                   r.returncode == 2 and "no command 'done'" in r.stderr and "`make T --resolution FILE`" in r.stderr and "idea, question" not in r.stderr)
            words = {w: subprocess.run([sys.executable, __file__, w, "x"], capture_output=True, text=True, cwd=bare) for w in ("capture", "frame", "refine")}
            expect("a command that went is answered with the new way: capture, frame and refine",
                   all(r.returncode == 2 for r in words.values()) and "`idea TITLE --summary S --body FILE`" in words["capture"].stderr
                   and "`question TITLE --summary S --body FILE`" in words["frame"].stderr and "`task TITLE --summary S --body FILE --ref Q`" in words["refine"].stderr)
            r = subprocess.run([sys.executable, __file__, "chekced"], capture_output=True, text=True, cwd=bare)
            expect("a misspelt verb is answered with the nearest names", r.returncode == 2 and "the nearest: checked" in r.stderr)


def section_08():
    # the log written at its top and archived by month, a freeze checked, the other prose reflowed
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        cfg = Config(root)
        today = "2026-10-27"
        mdl = shutil.which("markdownlint")
        (root / "LOG.md").write_text("# Log\n\n## 2026-10-20 — set up\n\n**State.** Nothing is in flight.\n\n## 2026-09-30 — late\n\n"
                                     "**State.** Late.\n\n```text\n## 2026-01-01 — in a fence, no entry\n```\n\n## 2026-09-02 — early\n\n"
                                     "**State.** Early.\n\n## 2026-08-15 — august\n\n**State.** August.\n", encoding="utf-8")

        def go(argv, ok=True, day=today):
            rc, payload = dispatched(cfg, argv, today=day, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        entry = root / "entry.md"
        for text in ("**State.** No heading.\n", "## 2026-10-27 — no State paragraph\n\nA paragraph.\n",
                     "## 2026-10-19 — older than the top entry\n\n**State.** Old.\n", "## 2026-10-28 — tomorrow\n\n**State.** Not yet.\n",
                     "## 2026-10-27 — two\n\n**State.** One.\n\n## 2026-10-27 — entries\n\n**State.** Two.\n"):
            entry.write_text(text, encoding="utf-8")
            go(["log", "add", str(entry)], ok=False)
        before = (root / "LOG.md").read_text(encoding="utf-8")
        if mdl:
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            entry.write_text("## 2026-10-27 — glued\n**State.** A heading with no blank line below it.\n", encoding="utf-8")
            go(["log", "add", str(entry)], ok=False)
            expect("a log entry adding a markdownlint violation is refused and the log left as it was", (root / "LOG.md").read_text(encoding="utf-8") == before)
            _MDLINT_STANDIN[0] = True
        else:
            print("  --  a log entry's lint not tested: no markdownlint on PATH")
        entry.write_text("## 2026-10-27 — a label of the project's\n\n**State (round 3).** Labelled as the project does.\n", encoding="utf-8")
        go(["log", "add", str(entry)])
        expect("log add takes a State label with a parenthesis of the project's", "**State (round 3).** Labelled" in (root / "LOG.md").read_text(encoding="utf-8"))
        (root / "LOG.md").write_text(before, encoding="utf-8")
        entry.write_text("## 2026-10-27 — a longer label\n\n**State of the art.** Not the label.\n", encoding="utf-8")
        go(["log", "add", str(entry)], ok=False)
        entry.write_text("## 2026-10-27 — the round closed\n\n**State.** The round closed. Nothing is in flight.\n", encoding="utf-8")
        go(["log", "add", str(entry), "--freeze"])
        log = (root / "LOG.md").read_text(encoding="utf-8")
        expect("log add writes the entry at the top under the title, reflowed, a bold label kept with its sentence",
               log.startswith("# Log\n\n## 2026-10-27 — the round closed\n\n**State.** The round closed.\nNothing is in flight.\n\n**Freeze.** 2026-10-27.\n\n## 2026-10-20 — set up\n")
               and log.endswith(before.split("\n\n", 1)[1]))
        go(["log", "archive", "--before", "2026-10-28"], ok=False)  # the top entry stays
        go(["log", "archive", "--before", "2026-08-01"], ok=False)  # nothing older
        go(["log", "archive", "--before", "soon"], ok=False)
        go(["log", "archive", "--before", "2026-09-15"])
        go(["log", "archive", "--before", "2026-10-01"])
        arch, log = root / "LOG-archive", (root / "LOG.md").read_text(encoding="utf-8")
        expect("log archive moves the older entries verbatim, newest first, one file per month, a second run merged into its month",
               sorted(p.name for p in arch.iterdir()) == ["2026-08.md", "2026-09.md"]
               and (arch / "2026-09.md").read_text(encoding="utf-8") == "# Log — 2026-09\n\n## 2026-09-30 — late\n\n**State.** Late.\n\n"
               "```text\n## 2026-01-01 — in a fence, no entry\n```\n\n## 2026-09-02 — early\n\n**State.** Early.\n")
        expect("and leaves one pointer under the log's title, dated by the latest run",
               log.startswith("# Log\n\nEntries dated before 2026-10-01 are archived verbatim, newest first, one file per month in "
                              "[LOG-archive/](LOG-archive/).\n\n## 2026-10-27 — the round closed\n")
               and log.count("Entries dated before") == 1 and "## 2026-09" not in log)
        (root / "LOG.md").write_text(log + "\n## Notes\n\nAn undated heading.\n", encoding="utf-8")
        go(["log", "archive", "--before", "2026-10-25"], ok=False)  # an entry with no date
        (root / "LOG.md").write_text(log, encoding="utf-8")
        cfg.log = None
        go(["log", "add", str(entry)], ok=False)  # no log bound
        # a log with front matter, a four-backtick fence holding a shorter one, and link definitions closing it
        cfg.log, cfg.log_archive = root / "L2.md", root / "L2-archive"
        cfg.log.write_text("---\n# a YAML comment, no title\nkind: log\n---\n\n## 2026-10-20 — kept\n\n**State.** Kept.\n\n"
                           "## 2026-09-10 — moved\n\n**State.** Moved.\n\n````text\n```\n## 2026-01-01 — inside the fence\n````\n\n"
                           "[ref]: https://example.org\n", encoding="utf-8")
        go(["log", "archive", "--before", "2026-10-01"])
        expect("planted: log archive reads a log's front matter as none of its title, puts the pointer under it, keeps a fence "
               "open until a run as long closes it, and leaves the link definitions closing the log in it",
               cfg.log.read_text(encoding="utf-8") == "---\n# a YAML comment, no title\nkind: log\n---\n\nEntries dated before 2026-10-01 "
               "are archived verbatim, newest first, one file per month in [L2-archive/](L2-archive/).\n\n## 2026-10-20 — kept\n\n"
               "**State.** Kept.\n\n[ref]: https://example.org\n"
               and (cfg.log_archive / "2026-09.md").read_text(encoding="utf-8") == "# Log — 2026-09\n\n## 2026-09-10 — moved\n\n"
               "**State.** Moved.\n\n````text\n```\n## 2026-01-01 — inside the fence\n````\n")
        # the link definitions closing the log given to the files that use them, into a month's file closed by its own
        cfg.log, cfg.log_archive = root / "L4.md", root / "L4-archive"
        cfg.log.write_text("# Log\n\n## 2026-10-20 — kept\n\n**State.** Kept, as [both] say.\n\n## 2026-09-10 — moved\n\n"
                           "**State.** Moved, as [Both] and [the spec] say.\n\n[both]: https://example.org/both\n"
                           "[the spec]: https://example.org/spec\n[unused]: https://example.org/unused\n", encoding="utf-8")
        cfg.log_archive.mkdir()
        (cfg.log_archive / "2026-09.md").write_text("# Log — 2026-09\n\n## 2026-09-05 — earlier\n\n**State.** See [old].\n\n"
                                                    "[old]: https://example.org/old\n", encoding="utf-8")
        go(["log", "archive", "--before", "2026-10-01"])
        expect("planted: log archive keeps the link definitions closing a month's file it merges into, moves to it a definition "
               "only an archived entry uses, copies one the log uses too, and leaves an unused one in the log",
               cfg.log.read_text(encoding="utf-8") == "# Log\n\nEntries dated before 2026-10-01 are archived verbatim, newest first, "
               "one file per month in [L4-archive/](L4-archive/).\n\n## 2026-10-20 — kept\n\n**State.** Kept, as [both] say.\n\n"
               "[both]: https://example.org/both\n[unused]: https://example.org/unused\n"
               and (cfg.log_archive / "2026-09.md").read_text(encoding="utf-8") == "# Log — 2026-09\n\n## 2026-09-10 — moved\n\n"
               "**State.** Moved, as [Both] and [the spec] say.\n\n## 2026-09-05 — earlier\n\n**State.** See [old].\n\n"
               "[old]: https://example.org/old\n[both]: https://example.org/both\n[the spec]: https://example.org/spec\n")
        if mdl:  # a violation the archive file alone would have: both files stay as they were
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            cfg.log, cfg.log_archive = root / "L3.md", root / "L3-archive"
            cfg.log.write_text("# Log\n\n## 2026-10-20 — kept\n\n**State.** Kept.\n\n## 2026-09-12 — twice\n\n**State.** Moved.\n", encoding="utf-8")
            cfg.log_archive.mkdir()
            (cfg.log_archive / "2026-09.md").write_text("# Log — 2026-09\n\n## 2026-09-12 — twice\n\n**State.** An earlier copy.\n", encoding="utf-8")
            files = lambda: (cfg.log.read_text(encoding="utf-8"), (cfg.log_archive / "2026-09.md").read_text(encoding="utf-8"))
            had = files()
            go(["log", "archive", "--before", "2026-10-01"], ok=False)
            expect("planted: a log archive whose archive file alone trips markdownlint (MD024) leaves the log and the file as they were",
                   files() == had)
            _MDLINT_STANDIN[0] = True
        else:
            print("  --  a log archive's lint not tested: no markdownlint on PATH")
        cfg.log, cfg.log_archive = root / "LOG.md", root / "LOG-archive"

        # the freeze: decided where git and the log can say, and said where they cannot
        with tempfile.TemporaryDirectory() as t2:
            do_init(Path(t2), build_parser().parse_args(["init", "--log", "LOG.md"]))
            c2 = Config(Path(t2))
            if git(c2, "rev-parse", "--is-inside-work-tree") is None:
                rc, pl = dispatched(c2, ["state", "--check"], today=today, as_json=True, quiet=True)
                expect("state --check outside a work tree says the log's part is not decided and exits 2",
                       rc == 2 and any("git is absent" in u for u in pl["undecided"]) and pl["checked"] == [] and not pl["problems"]
                       and pl["remote"] is None and "no git remote" not in text_of(c2, ["state", "--check"], day=today))
                expect("state prints no git line outside a work tree", not any(l.startswith("git:") for l in state_lines(c2, recs=load_all(c2), today=today)[0]))
        if shutil.which("git"):
            gitc = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false"]
            for argv in (["init", "-q"], ["add", "-A"], ["commit", "-q", "--no-verify", "-m", "the log"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            p = go(["state", "--check"])
            expect("state --check passes a clean freeze and says what it checked", not p["problems"] and len(p["checked"]) == 3 and not p["undecided"])
            expect("state --check lists the steps that are the session's own, the checklist the freeze's report answers",
                   p["session_steps"] == list(SESSION_STEPS) and len(SESSION_STEPS) == 4
                   and all(f"  [ ] {s}" in text_of(cfg, ["state", "--check"]) for s in SESSION_STEPS))
            idea = go(["idea", "an idea"])["records"][0]["path"]
            p = go(["state", "--check"], ok=False)
            expect("planted: a record changed since the top entry's commit that no entry names fails the freeze",
                   [x["path"] for x in p["problems"]] == [idea])
            p = go(["touched", "--unnamed"])
            expect("touched --unnamed lists the record the freeze would fail on, with what the log's entry names it by",
                   [x["path"] for x in p["touched"]] == [idea] and p["touched"][0]["id"] == "idea-0001" and not p["touched"][0]["named"]
                   and "the commit of the log's entry of" in p["base"])
            go(["touched", "--since", "no-such-rev"], ok=False)
            p = go(["state", "--check"], ok=False, day="2026-10-30")
            expect("planted: a top entry not dated today, the tree changed since its commit, fails the freeze",
                   any("not today (2026-10-30)" in x["msg"] for x in p["problems"]))
            entry.write_text("## 2026-10-27 — an idea\n\n**State.** The idea idea-0001 is captured.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            p = go(["state", "--check"])
            expect("an entry above the committed one naming the changed record passes the freeze", not p["problems"])
            expect("touched lists a record an entry names as named, and --unnamed leaves it out",
                   go(["touched"])["touched"][0]["named"] and go(["touched", "--unnamed"])["touched"] == []
                   and [x["id"] for x in go(["touched", "--since", "HEAD"])["touched"]] == ["idea-0001"])
            # --since REV: named by a line the log gained since REV
            head0, log0 = (git(cfg, "rev-parse", "HEAD") or "").strip(), cfg.log.read_text(encoding="utf-8")
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "the idea and the entry naming it"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            entry.write_text("## 2026-10-27 — nothing new\n\n**State.** No record changed.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "an entry naming nothing"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            t0 = go(["touched", "--since", head0])["touched"]
            expect("touched --since REV names a record by the entries since REV, an entry below the newest committed one among them",
                   [x["id"] for x in t0] == ["idea-0001"] and t0[0]["named"] and go(["touched", "--since", head0, "--unnamed"])["touched"] == []
                   and go(["touched", "--since", "HEAD"])["touched"] == [] and "the commit of the log's entry" not in go(["touched", "--since", head0])["base"])
            subprocess.run(gitc + ["reset", "-q", head0], cwd=root, capture_output=True, text=True)
            cfg.log.write_text(log0, encoding="utf-8")
            cfg.inbox.write_text("# Inbox\n\n- look at the bound\n", encoding="utf-8")
            p = go(["state", "--check"])
            expect("an inbox holding items is no failure of the freeze: the next session reads it", not p["problems"])
            t = go(["task", "an upkeep chore", "--tag", "upkeep"])["created"][0]
            go(["draw", t, "--owner", "owner"])
            go(["draw", "idea-0001", "--owner", "agent"])
            entry.write_text(f"## 2026-10-27 — a chore\n\n**State.** The chore {t} is in the person's hand, idea-0001 in the agent's.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            p = go(["state", "--check"])
            expect("the hands' active tasks and ideas are printed for the State paragraph, and fail nothing, whoever holds them",
                   not p["problems"] and any(h.startswith(f"owner: {t}") for h in p["hands"]) and any(h.startswith("agent: idea-0001") for h in p["hands"]))
            # a ranking changes no record: the ranked list is a file of its own, and no entry names a card for its place on it
            t1 = go(["task", "a ranked chore"])["created"][0]
            t2 = go(["task", "a second ranked chore"])["created"][0]
            go(["rank", t1, "1"])
            go(["rank", t2, "2"])
            entry.write_text("## 2026-10-27 — two ranked chores\n\n**State.** Two chores are ranked.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "two ranked chores"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            t3 = go(["task", "a chore ranked first"])["created"][0]
            go(["rank", t3, "1", "--insert"])
            entry.write_text(f"## 2026-10-27 — a chore ranked first\n\n**State.** The chore {t3} is ranked first.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            p = go(["state", "--check"])
            expect("an insert at the top of the ranked list passes the freeze with no entry naming the cards below it", not p["problems"])
            p = go(["touched"])
            expect("touched lists the new task alone: no record is only re-ranked, an insert having written none",
                   [x["id"] for x in p["touched"]] == [t3] and p["reranked_only"] == [] and "re-ranked only" not in text_of(cfg, ["touched"])
                   and text_of(cfg, ["touched", "--ids"]).split() == [t3])
            expect("the ranks file holds the order, and git shows the ranks file and the new card changed, no record of the cards below it",
                   parse_ranks(cfg.ranks.read_text(encoding="utf-8")).ids == [t3, t1, t2]
                   and sorted(l[3:] for l in (git(cfg, "status", "--porcelain") or "").splitlines() if "records/" in l and "INDEX" not in l)
                   == sorted([rel(cfg, cfg.ranks), rel(cfg, load_all(cfg)[t3].path)]))
            # a commit made before the ranked list had a file: its records hold `rank`, and the migration that deletes the field names no card
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "a chore ranked first"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            cards = [r for r in load_all(cfg).values() if r.type in CARDS]
            was_text = {r.id: render(with_rank(r), r.body) for r in cards}  # the cards as v0.16 wrote them: `rank` in its place
            for r in cards:
                r.path.write_text(was_text[r.id], encoding="utf-8")
            cfg.ranks.unlink()
            entry.write_text("## 2026-10-27 — the older model\n\n**State.** The ranks are fields of the records.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "the ranks as fields"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            older = (git(cfg, "rev-parse", "HEAD") or "").strip()
            cfg.ranks.write_text(ranks_text([t3, t1, t2]), encoding="utf-8")  # the migration, by hand: the ranks in the file, the field out of each card
            for r in cards:
                r.path.write_text(render(r.fm, r.body), encoding="utf-8")
            go(["index"])
            go(["check"])
            entry.write_text("## 2026-10-27 — the ranks in a file\n\n**State.** The ranks are a file of their own.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            p = go(["state", "--check"])
            expect("the commit after the migration names no card: every record whose only change is the loss of its `rank` passes the freeze", not p["problems"])
            p = go(["touched", "--since", older])
            expect("touched against such an older base reports the cards apart as re-ranked only, and lists none",
                   p["touched"] == [] and p["reranked_only"] == sorted(r.id for r in cards)
                   and f"re-ranked only: {', '.join(sorted(r.id for r in cards))}" in text_of(cfg, ["touched", "--since", older]))
            p2 = next(cfg.research.rglob(f"{t2}*.md"))
            now2 = p2.read_text(encoding="utf-8")
            p2.write_text(now2.replace("a second ranked chore", "a second ranked chore, reworded"), encoding="utf-8")
            p = go(["state", "--check"], ok=False)
            expect("planted: a record whose summary changed with the loss of its rank is held by the freeze until an entry names it",
                   [x["path"] for x in p["problems"]] == [rel(cfg, p2)] and t2 not in go(["touched", "--since", older])["reranked_only"])
            p2.write_text(was_text[t2].replace(f"id: {t2}", f"id: '{t2}'"), encoding="utf-8")
            expect("planted: a record that kept its `rank` unchanged, only re-saved, is not labelled re-ranked only",
                   t2 not in go(["touched", "--since", older])["reranked_only"] and t2 in [x["id"] for x in go(["touched", "--since", older])["touched"]])
            p2.write_text(now2, encoding="utf-8")
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "the ranks in a file"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            # a question given its place by `rank --set` is no record changed: its checked date stands, and the freeze and touched name nothing
            qx = go(["question", "a ranked question", "--ref", go(["idea", "an idea behind a ranked question"])["created"][0]],
                    day="2026-10-26")["created"][0]
            go(["rank", qx, "4"], day="2026-10-26")
            entry.write_text(f"## 2026-10-27 — a ranked question\n\n**State.** The question {qx} and the chore {t3} are ranked.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "a ranked question"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            go(["rank", "--set", qx, t3, t1, t2])
            p = go(["touched"])
            expect("a question `rank --set` moved keeps its checked date, and touched lists no record: the order is a file's",
                   load_all(cfg)[qx]["checked"] == "2026-10-26" and p["touched"] == [] and p["reranked_only"] == []
                   and go(["state", "--check"])["problems"] == [])
            # a range in the log's entry names every id of its prefix within it
            expect("an entry's range of ids (an ellipsis, an en dash or three dots, written with no spaces) names the ids within it and not outside",
                   all(names_id(f"The findings finding-0015{sep}0035 are in.", f"finding-{n:04d}") for sep in ("…", "–", "...")
                       for n in (15, 20, 35))
                   and not any(names_id(f"The findings finding-0015{sep}0035 are in.", i) for sep in ("…", "–", "...")
                               for i in ("finding-0014", "finding-0036", "task-0020", "finding-00200", "finding-020"))
                   and not any(names_id(f"The findings finding-0015{sep}0035 are in.", f"finding-{n:04d}") for sep in (" … ", " – ", " ... ")
                               for n in (20, 35))
                   and names_id("finding-0007 – 2024 runs", "finding-0007") and not names_id("finding-0007 – 2024 runs", "finding-0100")
                   and not names_id("finding-0035…0015", "finding-0020") and names_id("finding-0035…0015", "finding-0035")
                   and not names_id("finding-0015…0035x", "finding-0020"))
            # `flow doctor --fix` names what it wrote in one log entry, so the freeze check reads those records as named
            wide = [go(["idea", f"a doctored idea {n}"])["created"][0] for n in range(4)]
            for i in wide:
                pth = load_all(cfg)[i].path
                pth.write_text(pth.read_text(encoding="utf-8").replace("consumed_by: []", "consumed_by: null"), encoding="utf-8")
            entry.write_text("## 2026-10-27 — four ideas\n\n**State.** Four ideas are minted and nothing else is in flight.\n", encoding="utf-8")
            go(["log", "add", str(entry), "--freeze"])
            for argv in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "four ideas, consumed_by null"]):
                subprocess.run(gitc + argv, cwd=root, capture_output=True, text=True)
            rc, pl = dispatched(cfg, ["doctor"], today=today, as_json=True, quiet=True)
            expect("the doctor names an idea with `consumed_by: null` as a mechanical line of the class `consumed-null`",
                   pl["summary"].get("consumed-null") == 4 and all(any(x["class"] == "consumed-null" and x["path"].endswith(f"{i}-a-doctored-idea-{n}.md")
                                                                       for x in pl["mechanical"]) for n, i in enumerate(wide)))
            log1 = cfg.log.read_text(encoding="utf-8")
            rc, pl = dispatched(cfg, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            top = cfg.log.read_text(encoding="utf-8").split("\n## ")[1]
            expect("doctor --fix writes `[]` for `consumed_by: null` and adds one dated entry to the log, the class named with its records as one range",
                   pl["fixed"].get("consumed-null") == 4 and all(load_all(cfg)[i]["consumed_by"] == [] for i in wide)
                   and pl["log"] == rel(cfg, cfg.log) and cfg.log.read_text(encoding="utf-8").count("— flow doctor --fix wrote") == 1
                   and top.startswith("2026-10-27 — flow doctor --fix wrote ") and "\n\n**State.** " in top and "- `consumed-null`, " in top
                   and f"{wide[0]}…{wide[-1].rsplit('-', 1)[1]}" in top)
            carried = "**State.** Four ideas are minted and nothing else is in flight."
            expect("the doctor's entry opens with the previous entry's State paragraph unchanged, then a line of its own saying what it fixed",
                   top.split("\n\n")[1] == carried and top.split("\n\n")[2].startswith("`flow doctor --fix` wrote 4 mechanical edits in 4 records and nothing else.")
                   and "carried forward unchanged" in top.split("\n\n")[2])
            txt = text_of(cfg, ["state"], day=today)
            expect("`flow state` shows the carried State paragraph, and not a pointer to the entry below",
                   carried in txt and "wrote 4 mechanical edits" in txt and "as the entry below this one says" not in txt)
            p = go(["state", "--check"], ok=False)
            expect("after a commit the freeze check does not fail on the records the doctor changed, the entry naming them as a session's would; "
                   "the doctor's entry is no freeze, so its Freeze paragraph is the one thing asked",
                   len(p["problems"]) == 1 and "holds no Freeze paragraph" in p["problems"][0]["msg"]
                   and go(["touched", "--unnamed"])["touched"] == [])
            fixed_log = cfg.log.read_text(encoding="utf-8")
            cfg.log.write_text(log1, encoding="utf-8")
            p = go(["state", "--check"], ok=False)
            expect("planted: without the doctor's entry the same records fail the freeze as unnamed",
                   sorted(x["path"].rsplit("/", 1)[1].split("-a-")[0] for x in p["problems"]) == sorted(wide))
            cfg.log.write_text(fixed_log, encoding="utf-8")
            rc, pl = dispatched(cfg, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            expect("a run that writes nothing adds no entry", pl["fixed"] == {} and pl.get("log") is None and cfg.log.read_text(encoding="utf-8") == fixed_log)
            pth = load_all(cfg)[wide[0]].path
            pth.write_text(pth.read_text(encoding="utf-8").replace("consumed_by: []", "consumed_by: null"), encoding="utf-8")
            said = [l for l in text_of(cfg, ["doctor", "--fix"], day=today).split("\n") if l.startswith("log entry added at the top of ")]
            cfg.log.write_text(fixed_log, encoding="utf-8")
            expect("flow doctor --fix says, where it adds its entry, that the entry is the session's own of that day, to be extended with its `**Decided alone.**` paragraph and the model line",
                   said == [f"log entry added at the top of {rel(cfg, cfg.log)}: the classes written and the records, so the freeze check reads them as named; "
                            "the session's entry of today is this one, extended with its `**Decided alone.**` paragraph and the model line"])
            expect("id_runs names three consecutive ids as one range and two as two ids, by prefix and digit width",
                   id_runs(["task-0007", "task-0008", "task-0009", "task-0011", "task-0012", "idea-0001", "idea-0002", "idea-0003", "idea-0004",
                            "task-9999", "task-10000", "INBOX.md"])
                   == ["idea-0001…0004", "task-0007…0009", "task-0011", "task-0012", "task-9999", "task-10000", "INBOX.md"])
        elif os.environ.get("CI"):
            expect("git is on PATH in CI, where the freeze's log part is tested", False)
        else:
            print("  --  the freeze's log part not tested: no git on PATH")

        # the tree's uncommitted paths said by `flow state`, a record the committed entry named and changed since, a project with no remote
        if shutil.which("git"):
            with tempfile.TemporaryDirectory() as tg:
                tday = dt.date.today().isoformat()  # `flow init` dates the log's first entry by the real day
                rg = Path(tg)
                do_init(rg, build_parser().parse_args(["init", "--log", "LOG.md"]))
                cg = Config(rg)

                def gx(argv, ok=True, c=None):
                    rc, payload = dispatched(c or cg, argv, today=tday, as_json=True, quiet=True)
                    expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
                    if (rc == 0) != ok:
                        for pr in payload["problems"]:
                            print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
                    return payload

                git_g = lambda *argv: subprocess.run(gitc + list(argv), cwd=rg, capture_output=True, text=True).stdout.strip()
                git_lines = lambda: [l for l in state_lines(cg, recs=load_all(cg), today=tday)[0] if l.startswith("git:")]
                eg = rg / "entry.md"

                def freeze_g(headline, body):
                    eg.write_text(f"## {tday} — {headline}\n\n**State.** {body}\n", encoding="utf-8")
                    gx(["log", "add", str(eg), "--freeze"])

                def commit_g(msg):
                    git_g("add", "-A")
                    git_g("commit", "-q", "--no-verify", "-m", msg)

                git_g("init", "-q")
                i1 = gx(["idea", "an idea"])["created"][0]
                freeze_g("an idea", f"The idea {i1} is captured.")
                commit_g("the idea and its entry")
                expect("state prints no git line for a clean tree", git_lines() == [])
                rec_path = load_all(cg)[i1].path
                rec_path.write_text(rec_path.read_text(encoding="utf-8").rstrip("\n") + "\n\nA later thought.\n", encoding="utf-8")
                (rg / "data.csv").write_text("a,b\n1,2\n", encoding="utf-8")
                lines_g = state_lines(cg, recs=load_all(cg), today=tday)[0]
                expect("a changed record and an untracked data file print `2 uncommitted path(s), 1 of them record(s)`, the frozen words after a frozen top "
                       "entry, one line directly after the Freeze paragraph's",
                       git_lines() == ["git: 2 uncommitted path(s), 1 of them record(s); the log's top entry is frozen, so they came after that freeze "
                                       "(`flow touched` lists the records)"]
                       and lines_g[lines_g.index(f"LOG.md: the newest Freeze paragraph is of {tday}") + 1].startswith("git: 2 uncommitted"))
                log_g = cg.log.read_text(encoding="utf-8")
                cg.log.write_text(log_g.replace("**Freeze.** ", "**Freezer.** "), encoding="utf-8")
                expect("the frozen words come only where the top entry holds a Freeze paragraph",
                       git_lines() == ["git: 3 uncommitted path(s), 1 of them record(s) (`flow touched` lists the records)"])
                cg.log.write_text(log_g, encoding="utf-8")
                # the committed entry names the record as it stood then: a record changed after that commit is asked for again
                base_g = git_g("rev-parse", "HEAD")
                for extra in ([], ["--since", "HEAD"]):
                    t = gx(["touched", "--unnamed"] + extra)["touched"]
                    expect(f"a record the committed entry names and that changed after it is listed by touched --unnamed {' '.join(extra)}".rstrip(),
                           [x["id"] for x in t] == [i1] and not t[0]["named"])
                p = gx(["state", "--check"], ok=False)
                expect("planted: state --check fails it, saying that the entry the commit holds describes the record as it stood then",
                       [x["path"] for x in p["problems"]] == [rel(cg, rec_path)] and f"{i1} changed since {base_g[:12]}" in p["problems"][0]["msg"]
                       and "no line the log gained since names it" in p["problems"][0]["msg"] and "as it stood then" in p["problems"][0]["msg"])
                freeze_g("the idea again", f"The idea {i1} is read again.")
                p = gx(["state", "--check"])
                expect("an entry added since the commit and naming it passes the check, and touched --unnamed lists nothing, also under --since REV",
                       not p["problems"] and gx(["touched", "--unnamed"])["touched"] == [] and gx(["touched", "--unnamed", "--since", "HEAD"])["touched"] == [])
                for what, tail in (("the committed entry extended by a line that names it", f"\nThe idea {i1} was read again.\n"),
                                   ("a range the log gained that holds its number", "\nThe ideas idea-0001…0003 were read again.\n")):
                    cg.log.write_text(log_g.rstrip("\n") + "\n" + tail, encoding="utf-8")
                    p = gx(["state", "--check"])
                    expect(f"{what} passes the check, in touched too, also under --since REV",
                           not p["problems"] and gx(["touched", "--unnamed"])["touched"] == []
                           and gx(["touched", "--unnamed", "--since", "HEAD"])["touched"] == []
                           and gx(["touched", "--since", "HEAD"])["touched"][0]["named"])
                cg.log.write_text(log_g, encoding="utf-8")
                # a project with no remote hears it, and the note fails nothing
                rc0, p0 = dispatched(cg, ["state", "--check"], today=tday, as_json=True, quiet=True)
                txt0 = text_of(cg, ["state", "--check"], day=tday)
                expect("state --check notes that no git remote is configured, and the key `remote` is false",
                       p0["remote"] is False and "note: no git remote is configured, so the freeze's commit has no backup beyond this clone" in txt0)
                git_g("remote", "add", "origin", "https://example.org/x.git")
                rc1, p1 = dispatched(cg, ["state", "--check"], today=tday, as_json=True, quiet=True)
                expect("with a remote the note is gone, `remote` is true, and the exit code is the same",
                       p1["remote"] is True and "no git remote" not in text_of(cg, ["state", "--check"], day=tday) and rc0 == rc1)
                # a project in a subdirectory of its repository: the paths are the project's own, a file outside it not counted
                with tempfile.TemporaryDirectory() as ts:
                    top = Path(ts)
                    sub = top / "proj"
                    sub.mkdir()
                    do_init(sub, build_parser().parse_args(["init", "--log", "LOG.md"]))
                    cs = Config(sub)
                    gs = lambda *argv: subprocess.run(gitc + list(argv), cwd=top, capture_output=True, text=True).stdout.strip()
                    gs("init", "-q")
                    rs = dispatched(cs, ["idea", "an idea", "--summary", "An idea."], today=tday, as_json=True, quiet=True)[1]["created"][0]
                    gs("add", "-A")
                    gs("commit", "-q", "--no-verify", "-m", "the project")
                    rp = load_all(cs)[rs].path
                    rp.write_text(rp.read_text(encoding="utf-8").rstrip("\n") + "\n\nA later thought.\n", encoding="utf-8")
                    (sub / "data.csv").write_text("a,b\n1,2\n", encoding="utf-8")
                    (top / "outside.txt").write_text("not the project's\n", encoding="utf-8")
                    gl = [l for l in state_lines(cs, recs=load_all(cs), today=tday)[0] if l.startswith("git:")]
                    expect("in a subdirectory of the repository the line counts the project's paths alone, the record among them found by its path under the project",
                           len(gl) == 1 and gl[0].startswith("git: 2 uncommitted path(s), 1 of them record(s)"))
                    expect("and the files outside the records are the project's paths, `data.csv` and not `proj/data.csv`, a file outside the project not listed",
                           files_outside(cs, gs("rev-parse", "HEAD")) == [{"path": "data.csv", "added": 2, "removed": 0}])

        # the release the setup last brought the project to: init writes it; an older script refuses to write over a newer one
        with tempfile.TemporaryDirectory() as t3:
            r3 = Path(t3)
            do_init(r3, build_parser().parse_args(["init", "--log", "LOG.md"]))
            toml3 = (r3 / "flow.toml").read_text(encoding="utf-8")
            mine = script_version()
            expect("init writes [kit] release at this script's release, or a commented line where it is unknown",
                   (f'\nrelease = "{mine}"\n' in toml3) if mine else '\n# release = "vX.Y.Z"' in toml3)

            def at(release, version="v1.2.0"):
                (r3 / "flow.toml").write_text(re.sub(r"(?m)^#? ?release = .*$", release, toml3), encoding="utf-8")
                c = Config(r3)
                c.script_version = version
                return c

            def answer(c, argv):
                return dispatched(c, argv, today=today, as_json=True, quiet=True)
            c3 = at('release = "v1.3.0"')
            (r3 / "entry.md").write_text(f"## {today} — x\n\n**State.** X.\n", encoding="utf-8")
            refusals = {" ".join(argv): answer(c3, argv) for argv in (["idea", "an idea"], ["doctor", "--fix"], ["log", "add", str(r3 / "entry.md")], ["index"], ["forms", "--offered", "stated"])}
            expect("a newer [kit] release refuses every write, naming both releases and the commands that move the plugin",
                   all(rc == 1 and "v1.3.0" in pl["problems"][0]["msg"] and "this flow script is v1.2.0" in pl["problems"][0]["msg"]
                       and "claude plugin update research@research-kit --scope project" in pl["problems"][0]["msg"]
                       and "the kit's `rev` set by hand (`prek autoupdate` or `pre-commit autoupdate` moves every repository's `rev` in the file)" in pl["problems"][0]["msg"] for rc, pl in refusals.values())
                   and not list((r3 / "records" / "ideas").glob("idea-*.md")))
            rc, pl = answer(c3, ["check"])
            expect("a newer [kit] release makes `flow check` report the mismatch as a problem, exit 1, with the same words", rc == 1 and "v1.3.0" in pl["problems"][0]["msg"])
            reads = [answer(c3, argv) for argv in (["state"], ["find", "--type", "idea"], ["index", "--check"], ["doctor"], ["forms"],
                                                  ["draw", "--refill", "--owner", "agent", "--dry-run"])]
            expect("a newer [kit] release lets the reads answer, each with the warning",
                   all(rc == 0 and "v1.3.0" in pl.get("kit_ahead", "") for rc, pl in reads))
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(io.StringIO()):
                dispatched(c3, ["state"], today=today)
            expect("the warning is printed first, on the standard error, so a read's output stays as it is", buf.getvalue().startswith("flow: warning — "))
            expect("a script of unknown release refuses nothing on the marker", answer(at('release = "v1.3.0"', None), ["idea", "an idea"])[0] == 0)
            c3 = at('release = "v1.1.0"')
            rc, pl = answer(c3, ["state"])
            expect("an older [kit] release has `flow state` say so first, and `flow check` say nothing",
                   rc == 0 and pl["lines"][0] == "the setup was last brought to v1.1.0; this is v1.2.0: run `/research:migrate` before the records are committed, "
                   "since a hook pinned at the older release can refuse what this one writes"
                   and answer(c3, ["check"])[0] == 0 and "v1.1.0" not in text_of(c3, ["check"]))
            expect("the same release asks nothing", answer(at('release = "v1.2.0"'), ["state"])[1]["kit_behind"] is None)
            c3 = at("")
            rc, pl = answer(c3, ["doctor"])
            expect("a flow.toml without [kit] release is a thing for the hand, never a mechanical edit",
                   rc == 1 and any("no [kit] release" in x["msg"] and 'add `[kit] release = "v1.2.0"`' in x["msg"] for x in pl["problems"])
                   and not pl["mechanical"])
            for bad in ('release = "0.7.0"', 'release = "latest"', "release = 7"):
                (r3 / "flow.toml").write_text(re.sub(r"(?m)^#? ?release = .*$", bad, toml3), encoding="utf-8")
                try:
                    Config(r3)
                    expect(f"planted: [kit] {bad} is refused when flow.toml is read", False)
                except Refused as e:
                    expect(f"planted: [kit] {bad} is refused when flow.toml is read", "no release tag" in str(e))
            if mine:
                (r3 / "flow.toml").write_text(re.sub(r"(?m)^release = .*$", 'release = "v99.0.0"', toml3), encoding="utf-8")
                try:
                    do_init(r3, build_parser().parse_args(["init", "--force"]))
                    expect("init --force over a newer [kit] release is refused", False)
                except Refused as e:
                    expect("init --force over a newer [kit] release is refused", "v99.0.0" in str(e) and "flow.toml" in (r3 / "flow.toml").read_text())
            (r3 / "flow.toml").write_text(re.sub(r"(?m)^#? ?release = .*$", 'release = "v0.0.1"', toml3), encoding="utf-8")
            do_init(r3, build_parser().parse_args(["init", "--force"]))
            expect("init --force keeps an older [kit] release: only a migration's verify step moves it",
                   '\nrelease = "v0.0.1"\n' in (r3 / "flow.toml").read_text(encoding="utf-8"))
            (r3 / "flow.toml").write_text(re.sub(r"(?m)^#? ?release = .*\n", "", toml3), encoding="utf-8")
            do_init(r3, build_parser().parse_args(["init", "--force"]))
            expect("init --force over a flow.toml with no [kit] release writes the line commented, for the setup to write",
                   '\n# release = "vX.Y.Z"' in (r3 / "flow.toml").read_text(encoding="utf-8"))
            (r3 / "flow.toml").write_text(toml3, encoding="utf-8")
            # the paragraphs init prints, for the bindings as they stand, with nothing written
            (r3 / "flow.toml").write_text(toml3.replace('records = "records"', 'records = "notes/records"'), encoding="utf-8")
            snap = lambda d: {q: q.read_bytes() for q in sorted(Path(d).rglob("*")) if q.is_file()}
            before = snap(r3)
            r = subprocess.run([sys.executable, __file__, "init", "--print-instructions"], cwd=r3 / "records", capture_output=True, text=True)
            expect("init --print-instructions prints the paragraphs for the bindings as they stand, found from a subdirectory, and writes nothing",
                   r.returncode == 0 and "The records are `notes/records/`" in r.stdout and "The log is `LOG.md`" in r.stdout and snap(r3) == before)
            with tempfile.TemporaryDirectory() as t4:
                r = subprocess.run([sys.executable, __file__, "init", "--print-instructions"], cwd=t4, capture_output=True, text=True)
                expect("init --print-instructions with no flow.toml prints the defaults and writes nothing",
                       r.returncode == 0 and "The records are `records/`" in r.stdout and "The log is not bound yet" in r.stdout and not any(Path(t4).iterdir()))
            owes = ("What else an entry carries, a `**Decided alone.**` paragraph, a line naming the model and the plugin's version, and at a freeze "
                    "the `**Freeze.**` paragraph, the `flow` and `freeze` skills say; the project's own rules for its log add to them and replace none.")
            with tempfile.TemporaryDirectory() as t5:
                flat = lambda d: " ".join(init_instructions(Path(d)).split())
                expect("the paragraph on a bound log names what an entry owes, by pointing at the skills, once, and an unbound log's paragraph holds no such sentence",
                       flat(r3).count(owes) == 1 and "it records. What else an entry carries" in flat(r3) and owes not in flat(t5) and "Decided alone" not in flat(t5))
            expect("the paragraphs say the person's bare words mean the session skills, called every time, and a request ending in a freeze is two",
                   "they mean these skills" in INSTRUCTIONS and "is two requests" in INSTRUCTIONS)
            expect("the paragraphs say a session starts with flow state and then does what the person asks, recommending the next moves where that is open, and no longer start it with whatsnext",
                   "A session starts with `flow state`, then does what the person's message asks;" in INSTRUCTIONS
                   and "the agent recommends the next moves, the `whatsnext` skill among them" in INSTRUCTIONS
                   and "ends with the\n  `freeze` skill" in INSTRUCTIONS and "starts with the `whatsnext` skill" not in INSTRUCTIONS)
            expect("the paragraphs name no plugin-cache path and no wrapper: the script's path is the skill's to give, and the project keeps none",
                   "plugins/cache" not in INSTRUCTIONS and "<version>" not in INSTRUCTIONS and "the skill gives the script's path" in INSTRUCTIONS
                   and "keeps no wrapper or make target over it" in INSTRUCTIONS)
            expect("the paragraphs name neither a skill's steps nor what flow state lists, which the skills and the command carry",
                   "the hands" not in INSTRUCTIONS and "the hand reviewed" not in INSTRUCTIONS and "the hand is filled" not in INSTRUCTIONS
                   and "the cold-start bundle a session reads first" in INSTRUCTIONS)
            # a flow.toml of the v0.5.0 shape: the keys a later init writes are noted, never failed
            older = re.sub(r"(?m)^(log_archive|# statement_words|# row_id) = .*\n", "", toml3)
            # a prose comment that reads like `key = words` is no commented key, so the key it resembles is still noted
            older = older.replace("[evidence]\n", "[evidence]\n# row_id = whatever the project likes, in words\n", 1)
            (r3 / "flow.toml").write_text(older, encoding="utf-8")
            c3 = Config(r3)
            rc, pl = answer(c3, ["doctor"])
            noted = {n["key"]: n for n in pl["notes"]}
            expect("the doctor notes each key the current init writes that a flow.toml written earlier lacks, with its default and its reader, failing nothing",
                   rc == 0 and set(noted) == {"[paths] log_archive", "[evidence] statement_words", "[evidence] row_id"}
                   and noted["[paths] log_archive"]["default"].startswith('"LOG-archive"') and "flow log archive" in noted["[paths] log_archive"]["reads"]
                   and not pl["problems"])
            expect("the doctor's text counts the notes", "3 optional key(s) the current init writes, noted" in text_of(c3, ["doctor"]))
            expect("each note says how the key is declined: kept commented in its table, as init writes it",
                   text_of(c3, ["doctor"]).count("to decline it, keep it commented in its table, as `flow init` writes it") == 3)
            (r3 / "flow.toml").write_text(toml3, encoding="utf-8")
            expect("a key the project keeps commented, as init writes it, is no note", not answer(Config(r3), ["doctor"])[1]["notes"])
            # names the flow does not read: noted with the nearest it does, failing nothing
            tops = set(re.findall(r"(?m)^#? ?\[([a-z]+)[a-z.-]*\]$", toml3))
            expect("every table flow init writes, set or commented, is one the flow reads, and none of them is noted",
                   "roles" in tops and tops <= set(FLOW_TABLES) and answer(Config(r3), ["doctor"])[1]["unknown"] == [])
            (r3 / "flow.toml").write_text('runs = "records/runs"\n' + toml3 + '\n[role.prover]\ntier = "x"\n[tier.claude-code]\nx = "y"\n[path]\nlog = "L.md"\n'
                                          '[evidence.resolver]\nx = ["y"]\n[gate]\nstrict = true\n[empty]\n[[gates]]\na = 1\n', encoding="utf-8")
            rc, pl = answer(Config(r3), ["doctor"])
            expect("planted: a misspelled table, a key above the first table and a table of the project's own are noted, the near ones with the table the flow reads, failing nothing",
                   rc == 0 and pl["ok"] and not pl["problems"] and {n["key"]: n["near"] for n in pl["unknown"]} == {
                       "`runs` above the first table": None, "`[role.prover]`": "`[roles.prover]`", "`[tier.claude-code]`": "`[tiers.claude-code]`",
                       "`[path]`": "`[paths]`", "`[evidence.resolver]`": "`[evidence.resolvers]`", "`[gate]`": None, "`[empty]`": None, "`[gates]`": None})
            said3 = text_of(Config(r3), ["doctor"])
            expect("the doctor's text names each and counts them",
                   "the flow reads no `[role.prover]`, so it binds nothing here; the nearest the flow reads is `[roles.prover]`" in said3
                   and "8 name(s) in flow.toml the flow does not read, noted" in said3)
            (r3 / "flow.toml").write_text(toml3 + '\n["role.prover"]\nx = 1\n[role."my prover"]\nx = 1\n[tasks]\n[findings]\n[probes]\n[rules]\n[Roles]\n'
                                          '[evidence."my table"]\n[mine]\nx = 1\n[mine.sub]\n', encoding="utf-8")
            expect("planted: a quoted name is named as TOML writes it; a word of the project's own gets no near table, an older model's table is never one",
                   {n["key"]: n["near"] for n in answer(Config(r3), ["doctor"])[1]["unknown"]} == {
                       '`["role.prover"]`': None, '`[role."my prover"]`': "`[roles]`", "`[tasks]`": None, "`[findings]`": None, "`[probes]`": None,
                       "`[rules]`": None, "`[Roles]`": "`[roles]`", '`[evidence."my table"]`': None, "`[mine]`": None})
            (r3 / "flow.toml").write_text('gates = ["a", "b"]\n' + toml3 + '\n[evidence.resolvers]\nformal = []\n', encoding="utf-8")
            expect("the resolvers' own table is no note, and a list of words above the first table is a key, not a table",
                   [n["key"] for n in answer(Config(r3), ["doctor"])[1]["unknown"]] == ["`gates` above the first table"])
            (r3 / "flow.toml").write_text(toml3 + '\n[role.prover]\nx = 1\n', encoding="utf-8")
            rc, pl = answer(Config(r3), ["doctor", "--fix"])
            expect("`flow doctor --fix` notes it too, and fails nothing", rc == 0 and [n["key"] for n in pl["unknown"]] == ["`[role.prover]`"])
            (r3 / "flow.toml").write_text(toml3, encoding="utf-8")
            expect("init writes no manifest binding, and the resolvers commented",
                   not re.search(r"manifest", toml3) and "# [evidence.resolvers]\n# formal = " in toml3)
            # a flow.toml of the models before the resolver: the three manifest bindings are read, refused by nothing, and named for the hand
            (r3 / "flow.toml").write_text(toml3.replace("[evidence]\n", '[evidence]\nmanifest = ["decls.txt"]\nmanifest_roots = ["lean"]\nmanifest_extension = "lean"\n', 1), encoding="utf-8")
            rc, pl = answer(Config(r3), ["doctor"])
            named = [x for x in pl["problems"] if x["path"] == "flow.toml" and "[evidence] manifest" in x["msg"]]
            expect("the doctor names the three manifest bindings for the hand, each as one line to delete, and --fix writes none of them",
                   len(named) == 3 and all("goes:" in x["msg"] and "delete the line" in x["msg"] for x in named)
                   and not any("manifest" in x["msg"] for x in pl["mechanical"]))
            (r3 / "flow.toml").write_text(toml3, encoding="utf-8")

        # the doctor: the words of the model before 0.3, named with what each reads now
        with tempfile.TemporaryDirectory() as t2:
            r2 = Path(t2)
            do_init(r2, build_parser().parse_args(["init", "--log", "LOG.md"]))
            c2 = Config(r2)
            rc, pl = dispatched(c2, ["doctor"], today=today, as_json=True, quiet=True)
            expect("the doctor finds nothing in a tree init wrote", rc == 0 and not pl["problems"])
            (r2 / "res.md").write_text("Done.\n", encoding="utf-8")
            res2 = str(r2 / "res.md")
            for argv in (["idea", "i"], ["question", "Q", "--ref", "idea-0001"], ["consume", "idea-0001"],
                         ["task", "t", "--ref", "question-0001"], ["draw", "task-0001", "--owner", "agent"], ["make", "task-0001", "--resolution", res2],
                         ["task", "a chore", "--tag", "upkeep"], ["task", "a chore given up", "--tag", "upkeep"],
                         ["finding", "F", "--evidence", "reference:https://example.org/f", "--ref", "task-0001"]):
                dispatched(c2, argv, today=today, as_json=True, quiet=True)
            recs = load_all(c2)

            def old(id_, fn, v09=False):
                fm = dict(recs[id_].fm)
                fn(fm)
                for k in () if v09 else ("started", *(("owner", "drawn") if fm["type"] == "question" else ()), *(("rank",) if fm["type"] == "idea" else ())):
                    fm.pop(k, None)  # the fields v0.9.0 added: a record of the model before has none
                recs[id_].path.write_text(render(fm, recs[id_].body))
            old("question-0001", lambda fm: (fm.update(state="decomposed", kill="k", answered_by=[], direction="Bridge"), fm.pop("blocked_by")))
            old("task-0001", lambda fm: fm.update(abandoned={"date": today, "reason": "a wall"}, state="abandoned", drawn=today, owner="prover") or fm.pop("closed"))
            old("task-0002", lambda fm: fm.update(abandoned=None, state="ready", drawn=today, question="question-0001", kind="work") or fm.pop("closed"))
            old("task-0003", lambda fm: fm.update(abandoned={"date": today, "reason": "given up while ready"}, state="abandoned") or fm.pop("closed"))
            # a record of the first model, with no tags and no references, a kind to carry over and a listed owner on a done task;
            # a consumed idea still in a hand; a question answered by a list of one finding, and an open one naming one
            for argv in (["idea", "j"], ["task", "an old chore"], ["question", "Q2", "--ref", "idea-0002"], ["consume", "idea-0002"],
                         ["draw", "task-0004", "--owner", "agent"], ["make", "task-0004", "--resolution", res2],
                         ["finding", "G", "--evidence", "reference:https://example.org/g", "--ref", "task-0004", "--answers", "question-0002"],
                         ["idea", "k"], ["question", "Q3", "--ref", "idea-0003"]):
                dispatched(c2, argv, today=today, as_json=True, quiet=True)
            recs = load_all(c2)
            old("task-0004", lambda fm: (fm.update(kind="survey", owner="agent", drawn=today), fm.pop("tags"), fm.pop("references"), fm.pop("after")))
            old("idea-0002", lambda fm: fm.update(owner="agent", drawn=today))
            old("question-0002", lambda fm: fm.update(answered_by=[fm["answered_by"]]))
            old("question-0003", lambda fm: (fm.update(answered_by=["finding-0002"], blocked={"date": today, "on": "the release", "reason": "r"}), fm.pop("blocked_by")))
            old("idea-0001", lambda fm: fm.update(consumed_by="question-0001"))
            old("finding-0001", lambda fm: fm.update(status="refuted", paper="alpha",
                                                     evidence=["papers/alpha.md#Theorem 2.1", "probes/p.py", "Lib/Foo.lean#lemma_L",
                                                               "reference:papers/alpha.md#Section 2"]))  # an anchor held to the file's existence before v0.5.0
            (r2 / "papers").mkdir()
            (r2 / "papers" / "alpha.md").write_text("# Alpha\n\n**Theorem 2.1.** It holds.\n\n## Section 2\n", encoding="utf-8")
            toml0 = (r2 / "flow.toml").read_text(encoding="utf-8")
            (r2 / "flow.toml").write_text(toml0 + '\n[task]\ndefault_kind = "work"\ndecision_owners = ["owner"]\n[finding]\nstated = "proven"\n', encoding="utf-8")
            (r2 / "records" / "directions.md").write_text("# Directions\n\n## Inbox\n\n- an item\n\n## Directions\n\n- **Bridge** (2026-01-01) — the words.\n", encoding="utf-8")
            c2 = Config(r2)
            rc, pl = dispatched(c2, ["doctor"], today=today, as_json=True, quiet=True)
            said = [x["path"] + ": " + x["msg"] for x in pl["problems"]] + [x["path"] + ": " + x["was"] + " — " + x["now"] for x in pl["mechanical"]]
            want = ("decision_owners", "[task] default_kind — goes: a task's kind is a tag now", "[finding] — goes", "an `## Inbox` section",
                    "the directions file — directions are records now", '- **Bridge** — `flow direction "Bridge" --body FILE`',
                    "direction: Bridge — the id of the direction record",
                    "state: decomposed — state: open", "kill: k — goes: delete the field, its words appended to the body", "no blocked_by — blocked_by: null",
                    "state: abandoned — state: aborted", "abandoned — closed", f"drawn: {today} on a ready task",
                    "owner: prover on a task that is aborted — owner: null", "owner: agent on a task that is done — owner: null",
                    "kind: survey — goes: a kind is a tag now", "no tags — tags: []", "no references — references: []",
                    "on an idea that is consumed — owner: null and drawn: null", "answered_by as a list — answered_by: finding-0002",
                    "question: question-0001 — goes", "name question-0001 in references",
                    "kind: work — goes: a kind is a tag now", "status: refuted — goes: the forms of the evidence stand for it; delete the field, and add the tag `refuted`",
                    "paper: alpha — goes", "evidence papers/alpha.md#Theorem 2.1 — stated:papers/alpha.md#Theorem 2.1",
                    "evidence probes/p.py — statistical:probes/p.py", "evidence Lib/Foo.lean#lemma_L — formal:Lib/Foo.lean#lemma_L",
                    "evidence reference:papers/alpha.md#Section 2 — #Section 2 is no row", "the nearest heading's anchor is #section-2: a document's anchor under reference is checked",
                    "consumed_by: question-0001 — consumed_by as a list", "answered_by as a list — answered_by: null", "blocked — blocked_by: rename the field")
            expect("the doctor names each old word and field with what it reads now, and exits 1",
                   rc == 1 and all(any(w in x for x in said) for w in want))
            if rc != 1 or not all(any(w in x for x in said) for w in want):
                print("      ", "\n       ".join(said))
            ok = (pl["summary"].get("field") == 17 and pl["summary"].get("task-state") == 1 and pl["summary"].get("started") == 2 and pl["summary"].get("evidence") == 3 and pl["summary"].get("kind") == 2 and pl["summary"].get("archive") == 1
                  and pl["summary"].get("closed-owner") == 3 and pl["summary"].get("answered-by") == 2
                  and any("answered_by: finding-0002 on a question that is open" in x["msg"] for x in pl["problems"])
                  and not any("kill" in x["msg"] or "no blocked" in x["msg"] for x in pl["problems"]) and any("decision_owners" in x["msg"] for x in pl["problems"]))
            expect("the doctor summarizes the mechanical classes with a count each and keeps the judgment lines apart", ok)
            if not ok:
                print("      ", pl["summary"], "\n       ", "\n        ".join(x["msg"] for x in pl["problems"]))
            # the fix: the mechanical classes written in place, the judgment ones left to the hand, then a green check;
            # the hand's part first: the anchor of the old shape rewritten to the heading's
            recs = load_all(c2)
            old("finding-0001", lambda fm: fm["evidence"].__setitem__(3, "reference:papers/alpha.md#section-2"))
            (r2 / "probes").mkdir()
            (r2 / "probes" / "p.py").write_text("print('ok')\n", encoding="utf-8")
            rc, pl = dispatched(c2, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            fixed, left = pl["fixed"], [x["msg"] for x in pl["problems"]]
            expect("doctor --fix writes the mechanical classes, counts them by class, and leaves the judgment ones",
                   rc == 1 and fixed.get("body") == 1 and fixed.get("abandoned") == 3 and fixed.get("state-abandoned") == 2 and fixed.get("state-decomposed") == 1
                   and fixed.get("kind") == 2 and fixed.get("question") == 1 and fixed.get("status") == 1 and fixed.get("paper") == 1 and fixed.get("evidence") == 3
                   and fixed.get("answered-by") == 2 and fixed.get("consumed-by") == 1 and fixed.get("blocked-on") == 1 and fixed.get("blocked") == 1
                   and fixed.get("ready-hand") == 1 and fixed.get("closed-owner") == 3 and fixed.get("archive") == 1 and fixed.get("field") == 17
                   and fixed.get("task-state") == 1 and fixed.get("started") == 2
                   and any("decision_owners" in m for m in left) and any("- **Bridge**" in m for m in left) and any("direction: Bridge" in m for m in left)
                   and not any("kill" in m or "paper:" in m or "no blocked" in m for m in left))
            if rc != 1 or not left or fixed.get("archive") != 1:
                print("      ", fixed, "\n       ", "\n        ".join(left))
            recs = load_all(c2)
            expect("after the fix: the words renamed, the states read, the tag, the prefixes, the moves, the fields added",
                   recs["question-0001"]["state"] == "open" and f"{today} — criterion (moved from the field): k" in recs["question-0001"].body
                   and "kill" not in recs["question-0001"].fm
                   and recs["question-0001"]["answered_by"] is None and recs["question-0001"]["blocked_by"] is None and recs["question-0001"]["serves"] == []
                   and recs["task-0001"]["state"] == "aborted" and recs["task-0001"]["closed"] == {"date": today, "reason": "a wall"}
                   and recs["task-0001"]["owner"] is None and recs["task-0001"]["drawn"] is None and recs["task-0001"]["started"] == today and recs["task-0001"].path.parent.resolve() == c2.archive.resolve()
                   and recs["task-0002"]["tags"] == ["upkeep", "work"] and recs["task-0002"]["references"] == ["question-0001"] and "question" not in recs["task-0002"].fm
                   and recs["task-0002"]["drawn"] is None and recs["task-0002"]["closed"] is None and recs["task-0002"]["due"] is None
                   and recs["idea-0001"]["consumed_by"] == ["question-0001"]
                   and recs["task-0003"]["state"] == "removed" and recs["task-0003"].path.parent.resolve() == c2.archive.resolve()
                   and recs["task-0004"]["tags"] == ["survey"] and recs["task-0004"]["references"] == [] and recs["task-0004"]["after"] is None
                   and recs["task-0004"]["owner"] is None and recs["task-0004"]["drawn"] is None and recs["task-0004"]["started"] == today
                   and recs["idea-0002"]["owner"] is None and recs["idea-0002"]["drawn"] is None
                   and recs["question-0002"]["answered_by"] == "finding-0002" and recs["question-0003"]["answered_by"] == ["finding-0002"]
                   and recs["question-0003"]["blocked_by"]["on"] == ["the release"]
                   and recs["finding-0001"]["evidence"] == ["stated:papers/alpha.md#Theorem 2.1", "statistical:probes/p.py", "formal:Lib/Foo.lean#lemma_L",
                                                            "reference:papers/alpha.md#section-2"]
                   and recs["finding-0001"]["tags"] == ["refuted"] and not {"status", "paper"} & set(recs["finding-0001"].fm)
                   and list(recs["finding-0001"].fm) == [k for k in SCHEMA["finding"] if k not in OPTIONAL["finding"]])
            # the hand's part: the bindings and the file, the open question's answer cleared, and the direction minted; two of that name
            # leave the choice to the hand, one lets a second --fix name its id in serves
            (r2 / "flow.toml").write_text(toml0, encoding="utf-8")
            (r2 / "records" / "directions.md").unlink()
            c2 = Config(r2)
            recs = load_all(c2)
            old("question-0003", lambda fm: fm.update(answered_by=None), v09=True)
            dispatched(c2, ["direction", "Bridge"], today=today, as_json=True, quiet=True)
            dispatched(c2, ["direction", "Bridge"], today=today, as_json=True, quiet=True)
            stamp = c2.index.stat().st_mtime_ns
            rc, pl = dispatched(c2, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            expect("two open directions of the bullet's name leave the question's direction to the hand, and a fix that wrote nothing leaves the index alone",
                   rc == 1 and not pl["fixed"] and any("yours to pick" in x["msg"] for x in pl["problems"]) and c2.index.stat().st_mtime_ns == stamp)
            dispatched(c2, ["drop", "direction-0002", "--reason", "minted twice"], today=today, as_json=True, quiet=True)
            rc, pl = dispatched(c2, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            expect("a second --fix, one direction record of the name left open, names its id in serves and exits 0",
                   rc == 0 and pl["fixed"] == {"direction": 1} and not pl["problems"] and load_all(c2)["question-0001"]["serves"] == ["direction-0001"]
                   and "direction" not in load_all(c2)["question-0001"].fm)
            rc, pl = dispatched(c2, ["check"], today=today, as_json=True, quiet=True)
            expect("the migrated tree checks green", rc == 0 and not pl["problems"])
            for x in pl["problems"]:
                print("      ", x["code"], x["path"], x["msg"])
            rc, pl = dispatched(c2, ["doctor"], today=today, as_json=True, quiet=True)
            expect("the doctor finds nothing left", rc == 0 and not pl["problems"] and not pl["mechanical"])

        # a tree as the v0.7.0 script wrote it, every field this release removes in use: `flow doctor --fix` brings it to
        # this model, and the fixed tree passes `flow check`
        with tempfile.TemporaryDirectory() as t2:
            r2 = Path(t2)
            do_init(r2, build_parser().parse_args(["init", "--log", "LOG.md"]))
            c2 = Config(r2)
            day = "2026-10-01"
            base = lambda id_, type_, state, summary, **kv: {"id": id_, "type": type_, **({"state": state} if state else {}), "summary": summary, **kv}
            tail = {"origin": "current", "source": None, "created": day, "tags": []}
            v07 = {
                "directions/direction-0001-bridge.md": base("direction-0001", "direction", "open", "Bridge", derived_from=[], closed=None, **tail),
                "goals/goal-0001-reach-b.md": base("goal-0001", "goal", "open", "Reach B", criterion="B is proved. On paper first.",
                                                   horizon="this year", derived_from=["direction-0001"], closed=None, **tail),
                "ideas/idea-0001-an-idea.md": {"id": "idea-0001", "type": "idea", "state": "consumed", "summary": "an idea", "source": "a talk",
                                               "derived_from": [], "owner": None, "drawn": None, "consumed_by": ["question-0001"], "closed": None,
                                               "origin": "current", "created": day, "tags": []},
                "ideas/idea-0002-an-open-idea.md": {"id": "idea-0002", "type": "idea", "state": "open", "summary": "an open idea", "source": None,
                                                    "derived_from": [], "owner": None, "drawn": None, "consumed_by": [], "closed": None,
                                                    "origin": "current", "created": day, "tags": []},
                "questions/question-0001-does-a-imply-b.md": {
                    "id": "question-0001", "type": "question", "kind": "conjecture", "state": "open", "summary": "Does A imply B?",
                    "derived_from": ["idea-0001"], "parent": None, "size": "medium",
                    "criterion": "A finite counterexample answers it. A proof settles it too.", "checked": day, "parked": None,
                    "blocked": {"date": day, "on": ["task-0001", "the release of 2026-12-01"], "reason": "needs the lemma"},
                    "rank": 1, "why_now": "the talk is soon", "first_move": "read the lemma", "direction": "direction-0001", "serves": "goal-0001",
                    "answered_by": None, "closed": None, **tail},
                "questions/question-0002-a-sub-question.md": {
                    "id": "question-0002", "type": "question", "kind": "question", "state": "answered", "summary": "a sub-question",
                    "derived_from": ["question-0001"], "parent": "question-0001", "size": None, "criterion": "k", "checked": day, "parked": None,
                    "blocked": None, "rank": None, "why_now": None, "first_move": None, "direction": None, "serves": None,
                    "answered_by": "finding-0002", "closed": None, **tail},
                "tasks/task-0001-prove-the-lemma.md": {
                    "id": "task-0001", "type": "task", "state": "ready", "summary": "prove the lemma", "derived_from": ["question-0001", "idea-0002"],
                    "requires": ["finding-0001"], "size": "small", "owner": None, "drawn": None, "dod": "the lemma is proved", "due": None,
                    "after": "mint the next", "rank": 2, "why_now": "w", "first_move": "m", "rider": True, "parked": None, "blocked": None,
                    "closed": None, **{**tail, "tags": ["research"]}},
                "archive/task-0002-read-the-paper.md": {
                    "id": "task-0002", "type": "task", "state": "done", "summary": "read the paper", "derived_from": ["question-0001"],
                    "requires": [], "size": None, "owner": None, "drawn": day, "dod": None, "due": None, "after": None, "rank": None,
                    "why_now": None, "first_move": None, "rider": False, "parked": None, "blocked": None, "closed": None, **tail},
                "findings/finding-0001-the-paper-s-lemma.md": base("finding-0001", "finding", None, "the paper's lemma",
                                                                   evidence=["reference:https://example.org/a"], derived_from=["task-0002"], depends_on=[],
                                                                   question="idea-0002", **tail),
                "findings/finding-0002-it-follows.md": base("finding-0002", "finding", None, "it follows", evidence=["reference:https://example.org/b"],
                                                            derived_from=["question-0002"], depends_on=["finding-0001"], **tail),
            }
            for rel_path, fm in v07.items():
                (c2.research / rel_path).parent.mkdir(parents=True, exist_ok=True)
                body = "Its body.\n\n2026-10-02 — resolution:\n\nRead it.\n" if fm["type"] == "task" and fm["state"] == "done" else "Its body.\n"
                (c2.research / rel_path).write_text(render(fm, body), encoding="utf-8")
            rc, pl = dispatched(c2, ["check"], today=today, as_json=True, quiet=True)
            expect("a v0.7.0 tree fails V3 on each field this release removes, with what it reads now and `flow doctor`",
                   rc == 1 and any(x["code"] == "V3" and "unknown field derived_from, of an older model: it reads `references` now" in x["msg"] for x in pl["problems"])
                   and any(x["code"] == "V3" and "unknown field why_now" in x["msg"] and "words in the body" in x["msg"] for x in pl["problems"]))
            rc, pl = dispatched(c2, ["doctor"], today=today, as_json=True, quiet=True)
            said = [x["was"] + " — " + x["now"] for x in pl["mechanical"]]
            expect("the doctor lists the mirror of an open idea as one mechanical item, read from the references as the fix leaves them: "
                   "a card's derived_from and a finding's question among them, the ids in order",
                   "consumed_by lacks finding-0001, task-0001 — consumed_by: finding-0001, task-0001 appended (the records that name idea-0002 in references)" in said
                   and pl["summary"].get("consumed-mirror") == 1 and not any("idea-0001" in x and "consumed_by lacks" in x for x in said))
            expect("the doctor says a block's words holding a date are words, a date being an item written alone",
                   len(pl["remarks"]) == 1 and pl["remarks"][0]["path"].endswith("question-0001-does-a-imply-b.md")
                   and "the release of 2026-12-01 is words" in pl["remarks"][0]["text"] and "written alone" in pl["remarks"][0]["text"]
                   and not any("written alone" in x for x in said) and not pl["problems"])
            plain = text_of(c2, ["doctor"])
            expect("plain `flow doctor`, without --all, prints a line with the record's path and the remark, which is no thing for the hand",
                   "question-0001-does-a-imply-b.md: the release of 2026-12-01 is words" in plain and "written alone" in plain
                   and "flow doctor: 0 thing(s) for the hand and" in plain)
            expect("`flow doctor --all` prints the remark once", text_of(c2, ["doctor", "--all"]).count("written alone") == 1)
            with tempfile.TemporaryDirectory() as t2b:  # a copy, fixed with the text a person reads; the tree itself is fixed below with the JSON
                shutil.copytree(r2, Path(t2b) / "p", dirs_exist_ok=True)
                fixed_text = text_of(Config(Path(t2b) / "p"), ["doctor", "--fix"])
            expect("`flow doctor --fix` prints the remark too, naming the record it fixed",
                   "question-0001-does-a-imply-b.md: the release of 2026-12-01 is words" in fixed_text and "written alone" in fixed_text
                   and "flow doctor: 0 thing(s) for the hand" in fixed_text)
            said_n = re.search(r"^wrote (\d+) mechanical edit\(s\) in (\d+) record\(s\)$", fixed_text, re.M)
            expect("planted: `flow doctor --fix` prints one line of the edits written and the records changed, above the count by class",
                   said_n is not None and int(said_n.group(2)) >= 1 and re.search(r"^fixed \d+: ", fixed_text[said_n.end():], re.M) is not None)
            rc, pl = dispatched(c2, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            expect("planted: `flow doctor --fix --json` carries the same as `written`",
                   pl["written"] == {"edits": int(said_n.group(1)), "records": int(said_n.group(2)), "classes": pl["fixed"]})
            expect("`flow doctor --fix --json` carries the remark", len(pl["remarks"]) == 1 and "written alone" in pl["remarks"][0]["text"])
            expect("one `flow doctor --fix` writes the mirror, the class counted once", pl["fixed"].get("consumed-mirror") == 1)
            recs = load_all(c2)
            q1, t1_, g1 = recs["question-0001"], recs["task-0001"], recs["goal-0001"]
            expect("doctor --fix moves every v0.7.0 field: the links to references and serves, the block renamed, the words to the body "
                   "as dated lines, reflowed, the kinds and the rider to tags, a finding standing",
                   rc == 0 and q1["references"] == ["idea-0001"] and q1["serves"] == ["goal-0001", "direction-0001"]
                   and q1["blocked_by"] == {"date": day, "on": ["task-0001", "the release of 2026-12-01"], "reason": "needs the lemma"}
                   and q1["tags"] == ["conjecture"] and list(q1.fm) == list(SCHEMA["question"])
                   and f"{today} — criterion (moved from the field): A finite counterexample answers it.\nA proof settles it too.\n" in q1.body
                   and f"{today} — why_now (moved from the field): the talk is soon" in q1.body
                   and q1.body.index("criterion (moved") < q1.body.index("why_now (moved") < q1.body.index("first_move (moved")
                   and recs["question-0002"]["references"] == ["question-0001"] and recs["question-0002"]["serves"] == []
                   and t1_["references"] == ["question-0001", "idea-0002", "finding-0001"] and t1_["tags"] == ["research", "rider"]
                   and recs["finding-0001"]["references"] == ["task-0002", "idea-0002"] and recs["idea-0002"]["consumed_by"] == ["finding-0001", "task-0001"]
                   and recs["idea-0002"]["state"] == "open" and recs["idea-0001"]["consumed_by"] == ["question-0001"]
                   and f"{today} — dod (moved from the field): the lemma is proved" in t1_.body and t1_["after"] == "mint the next"
                   and recs["task-0002"]["tags"] == [] and recs["task-0002"]["references"] == ["question-0001"]
                   and recs["task-0002"]["closed"] == {"date": "2026-10-02"}
                   and recs["finding-0002"]["references"] == ["question-0002", "finding-0001"]
                   and recs["finding-0002"]["state"] == "standing" and recs["finding-0002"]["closed"] is None
                   and g1["references"] == ["direction-0001"] and f"{today} — criterion (moved from the field): B is proved.\nOn paper first." in g1.body
                   and f"{today} — horizon (moved from the field): this year" in g1.body and not set(MOVED_FIELDS) & {k for r in recs.values() for k in r.fm})
            rc, pl = dispatched(c2, ["check"], today=today, as_json=True, quiet=True)
            expect("the v0.7.0 tree passes `flow check` after `flow doctor --fix`", rc == 0 and not pl["problems"])
            for x in pl["problems"]:
                print("      ", x["code"], x["path"], x["msg"])
            rc, pl = dispatched(c2, ["doctor"], today=today, as_json=True, quiet=True)
            expect("and the doctor finds nothing left in it, and no remark: words holding a date are legitimate words once fixed",
                   rc == 0 and not pl["problems"] and not pl["mechanical"] and pl["remarks"] == [])
            # an entry whose record does not name the idea is for the hand, with the two ways out
            stray = load_all(c2)["idea-0001"]
            stray.fm["consumed_by"] = ["question-0001", "task-0002", "task-0099"]
            stray.path.write_text(render(stray.fm, stray.body), encoding="utf-8")
            rc, pl = dispatched(c2, ["doctor", "--fix"], today=today, as_json=True, quiet=True)
            msgs = [x["msg"] for x in pl["problems"]]
            expect("a consumed_by entry whose record does not name the idea is for the hand: remove it, or name the idea in that record; no record at all, remove it",
                   rc == 1 and not pl["fixed"] and len(msgs) == 2
                   and any("consumed_by: task-0002" in m and "task-0002 does not name idea-0001 in references: remove it from consumed_by, "
                           "or name the idea in that record with `flow ref task-0002 +idea-0001`" in m for m in msgs)
                   and any("consumed_by: task-0099" in m and "task-0099 is no record" in m for m in msgs))

        # the reflow offered for the project's other prose
        (root / "prose.md").write_text("---\ntitle: A. B on one line\n---\n\n# Prose\n\nOne. Two on a line.\n\n**Theorem 1.** It holds.\n\n"
                                       "A line ending in a hard break.  \nIts next line.\n\n**Do not merge this branch yet.** The tests fail.\n\n"
                                       "**Proposition 5.3 (see Smith 2001).** It holds.\n\n````text\n```\nOne. Two in code.\n````\n", encoding="utf-8")
        p = go(["reflow", "--check", str(root / "prose.md")], ok=False)
        expect("planted: reflow --check names each line not one sentence per line, a bold sentence among them; "
               "its front matter, a short bold label, one with a parenthetical, a hard break and a fence a shorter run does not close aside",
               [(x["path"], x["msg"]) for x in p["problems"]] == [("prose.md:7", "One. Two on a line."),
                                                                  ("prose.md:14", "**Do not merge this branch yet.** The tests fail.")])
        expect("planted: a line the reflow splits keeps its hard break on its last part",
               cfg.reflow("One. Two.  \nThree.\n- A. B.  \n  C.") == "One.\nTwo.  \nThree.\n- A.\n  B.  \n  C.")
        expect("the built-in reflow leaves the scholarly abbreviations unsplit: Prop., Thm., Cf., i.e., e.g.",
               _builtin_reflow("By Prop. 3.4 and Thm. 2 it holds.") == "By Prop. 3.4 and Thm. 2 it holds."
               and _builtin_reflow("Cf. Smith (1990), i.e. the lemma, e.g. here.") == "Cf. Smith (1990), i.e. the lemma, e.g. here."
               and _builtin_reflow("See Smith et al. 1990 for it.") == "See Smith et al. 1990 for it.")
        expect("the built-in reflow still splits after a journal's abbreviations unless the project lists them under [reflow] abbreviations (the way for others)",
               _builtin_reflow("See Amer. J. Math. 60 for it.").startswith("See Amer.\n")
               and _builtin_reflow("See Amer. J. Math. 60 for it.", ("Amer", "J", "Math")) == "See Amer. J. Math. 60 for it."
               and _builtin_reflow("Published in Phys. Rev. D in 2025.").startswith("Published in Phys.\n")
               and _builtin_reflow("Published in Phys. Rev. D in 2025.", ("Phys", "Rev")) == "Published in Phys. Rev. D in 2025."
               and _builtin_reflow("See Phys. Then it holds.", ("Phys",)) == "See Phys. Then it holds."
               and _builtin_reflow("Take the Rev. Then stop.", ("phys",)) == "Take the Rev.\nThen stop.")
        expect("a project's abbreviation is compared as spelled and as a whole word: phys. and Aphys. are split by Phys, kept at a line's start, before a quote and a bracket",
               _builtin_reflow("See phys. Then it holds.", ("Phys",)) == "See phys.\nThen it holds."
               and _builtin_reflow("See Aphys. Then it holds.", ("Phys",)) == "See Aphys.\nThen it holds."
               and _builtin_reflow("See Maths. Then it holds.", ("Math",)) == "See Maths.\nThen it holds."
               and _builtin_reflow("Phys. Rev. D holds.", ("Phys", "Rev")) == "Phys. Rev. D holds."
               and _builtin_reflow('See "Phys." Then (Rev.) Then it holds.', ("Phys", "Rev")) == 'See "Phys." Then (Rev.) Then it holds.'
               and _builtin_reflow("See Ph.D. Then X.", ("Ph.D",)) == "See Ph.D. Then X.")
        expect("the built-in reflow leaves a locator before a number unsplit: p., pp., vol., no., eq., ch., sec. and Sec., the seven lines of a report",
               all(_builtin_reflow(t) == t for t in (
                   "The bound is stated on p. 12 of the book.", "See pp. 3\u20134 for the proof.", "It appeared in vol. 54, no. 7 of the journal.",
                   "Compare eq. 3 with the display above.", "This is ch. 2 of the monograph.", "See sec. 4 and Sec. 5 there.", "Pp. 3 give it.")))
        expect("the built-in reflow splits after a locator word no number follows, and after a single capital P. before a number",
               _builtin_reflow("The answer is no. Then it holds.") == "The answer is no.\nThen it holds."
               and _builtin_reflow("See matrix P. 12 rows follow.") == "See matrix P.\n12 rows follow."
               and _builtin_reflow("See p. 12. Then it holds.") == "See p. 12.\nThen it holds.")
        with tempfile.TemporaryDirectory() as t2:
            r2 = Path(t2)
            do_init(r2, build_parser().parse_args(["init"]))
            init_toml = (r2 / "flow.toml").read_text(encoding="utf-8")
            expect("flow init writes [reflow] abbreviations as two commented lines after [paths] and before [prefixes], and a file with them uncommented parses",
                   '# [reflow]\n# abbreviations = ["Phys", "Rev"]   # words the built-in reflow never splits after' in init_toml
                   and init_toml.index("# [reflow]") < init_toml.index("[prefixes]") and "\n\n# [reflow]\n" in init_toml
                   and "\n\n[prefixes]" in init_toml
                   and tomllib.loads(init_toml.replace("# [reflow]\n# abbreviations", "[reflow]\nabbreviations"))["reflow"]["abbreviations"] == ["Phys", "Rev"])
            noted = lambda: {n["key"]: n["reads"] for n in doctor_notes(Config(r2))}
            expect("flow doctor notes nothing of a key init wrote commented, and the key an older flow.toml lacks, as it notes reflow_module, with what reads it",
                   "[reflow] abbreviations" not in noted())
            (r2 / "flow.toml").write_text(init_toml.replace("# [reflow]\n", "").replace('# abbreviations = ["Phys", "Rev"]', "# no list", 1), encoding="utf-8")
            expect("flow doctor notes the [reflow] abbreviations key an older flow.toml lacks, with what reads it",
                   noted().get("[reflow] abbreviations") == "every write and `flow reflow`: words the built-in reflow never splits after")
            (r2 / "flow.toml").write_text(init_toml.replace("# [reflow]\n# abbreviations", "[reflow]\nabbreviations"), encoding="utf-8")
            c2 = Config(r2)
            expect("a project's [reflow] abbreviations reach the built-in, and the coverage line says how many",
                   c2.abbreviations == ("Phys", "Rev") and c2.reflow("Published in Phys. Rev. D in 2025.") == "Published in Phys. Rev. D in 2025."
                   and c2.reflow_source == "built-in with 2 abbreviation(s) of the project's"
                   and "reflow via built-in with 2 abbreviation(s) of the project's" in text_of(c2, ["check"]))
            (r2 / "abbr.md").write_text("Published in Phys. Rev. D in 2025.\n", encoding="utf-8")
            rc, _ = dispatched(c2, ["idea", "A journal's name", "--source", "t", "--body", str(r2 / "abbr.md")], today=today, as_json=True, quiet=True)
            written = [f for f in (r2 / "records" / "ideas").glob("*.md")]
            expect("a record's body written with a journal's name listed stays one line, and flow reflow --check on such a file reports nothing",
                   rc == 0 and len(written) == 1 and "\nPublished in Phys. Rev. D in 2025.\n" in written[0].read_text(encoding="utf-8")
                   and dispatched(c2, ["reflow", "--check", str(r2 / "abbr.md")], today=today, as_json=True, quiet=True)[0] == 0)
            (r2 / "flow.toml").write_text(init_toml, encoding="utf-8")
            expect("with no list the same file is reported, and flow reflow --check in a directory with no flow.toml runs the built-in with no list",
                   dispatched(Config(r2), ["reflow", "--check", str(r2 / "abbr.md")], today=today, as_json=True, quiet=True)[0] == 1
                   and Config(r2).reflow_source == "built-in")
            had = sorted(str(f.relative_to(r2)) for f in r2.rglob("*") if f.is_file())
            for bad, said in (('["Phys. Rev"]', "holds 'Phys. Rev': an abbreviation is letters, with a full stop only inside it (`Phys`, `e.g`)"),
                              ('["Phys", ""]', "holds '': an abbreviation is letters"), ('["Phys.."]', "holds 'Phys..': an abbreviation is letters"),
                              ('[1]', "holds 1: an abbreviation is letters"), ('"Phys"', "[reflow] abbreviations is a list of words")):
                (r2 / "flow.toml").write_text(init_toml.replace("# [reflow]\n# abbreviations", "[reflow]\nabbreviations").replace('["Phys", "Rev"]', bad, 1), encoding="utf-8")
                try:
                    Config(r2)
                    refused_ = False
                except Refused as e:
                    refused_ = "flow.toml: [reflow] abbreviations" in str(e) and said in str(e)
                expect(f"[reflow] abbreviations = {bad} is refused when flow.toml is read, in the words of the binding", refused_)
            expect("a refused binding writes nothing", had == sorted(str(f.relative_to(r2)) for f in r2.rglob("*") if f.is_file()))
            (r2 / "flow.toml").write_text(init_toml.replace("# [reflow]\n# abbreviations", "[reflow]\nabbreviations").replace('["Phys", "Rev"]', '["Phys.", "e.g."]', 1)
                                          .replace('# reflow_module = "scripts/reflow.py"', 'reflow_module = "mod.py"'), encoding="utf-8")
            (r2 / "mod.py").write_text("def reflow_text(text):\n    return text.upper()\n", encoding="utf-8")
            c2 = Config(r2)
            expect("an entry's one trailing full stop is dropped, and a bound module that exists wins over the list and is passed nothing",
                   c2.abbreviations == ("Phys", "e.g") and c2.reflow("one. two") == "ONE. TWO" and c2.reflow_source == "mod.py")
        expect("the built-in reflow splits after a single capital, Theorem A. and the matrix A., and after Fig. 2. only at the 2",
               _builtin_reflow("Theorem A. Then it holds.") == "Theorem A.\nThen it holds."
               and _builtin_reflow("Take the matrix A. The rest follows.") == "Take the matrix A.\nThe rest follows."
               and _builtin_reflow("See Fig. 2. Then it holds.") == "See Fig. 2.\nThen it holds.")
        expect("planted: the built-in reflow leaves a sentence unsplit inside a span fenced by two backticks, and still leaves alone a line "
               "after a stray backtick and one after a span holding a backtick, which it never split; a span closed splits after it",
               _builtin_reflow("Read ``Run `make test`. Then `make lint` passes`` here.") == "Read ``Run `make test`. Then `make lint` passes`` here."
               and _builtin_reflow("A lone ` tick. Then another sentence.") == "A lone ` tick. Then another sentence."
               and _builtin_reflow("Use ``a`b`` here. Then more.") == "Use ``a`b`` here. Then more."
               and _builtin_reflow("Run `make test`. Then stop.") == "Run `make test`.\nThen stop.")
        (root / "docs").mkdir()
        (root / "docs" / "a.md").write_text("# A\n\nIt is fine.\n", encoding="utf-8")
        go(["reflow", "--check", str(root / "docs"), str(root / "LOG.md")])
        expect("reflow --check on a file that is not there could not run: exit 2",
               dispatched(cfg, ["reflow", "--check", str(root / "absent.md")], today=today, as_json=True, quiet=True)[0] == 2)
        draft = root / "draft.md"
        draft.write_text("A draft. Two sentences on a line.\n", encoding="utf-8")
        p = go(["reflow", "--as", str(root / "docs" / "a.md"), str(draft)], ok=False)
        expect("planted: reflow --as names a draft's line not one sentence per line", [x["code"] for x in p["problems"]] == ["REFLOW"])
        if mdl:
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            draft.write_text("A line.\n## A heading glued to it\n", encoding="utf-8")
            p = go(["reflow", "--as", str(root / "docs" / "a.md"), str(draft)], ok=False)
            expect("planted: reflow --as names the markdownlint violation the draft adds at DEST, at the draft's own line",
                   [(x["code"], x["path"]) for x in p["problems"]] == [("MARKDOWNLINT", f"{draft}:2")])
            (root / "docs" / "b.md").write_text("# B\n## Glued in DEST already\n\nIt is not fine.\n", encoding="utf-8")
            p = go(["reflow", "--as", str(root / "docs" / "b.md"), str(draft)], ok=False)
            expect("planted: reflow --as names only the violations the draft adds, never DEST's own of the same rule",
                   [(x["code"], x["path"]) for x in p["problems"]] == [("MARKDOWNLINT", f"{draft}:2")])
            (root / "docs" / "b.md").unlink()
            _MDLINT_STANDIN[0] = True
        else:
            print("  --  reflow --as's lint not tested: no markdownlint on PATH")
        draft.write_text("A clean draft.\n", encoding="utf-8")
        tr = go(["task", "a task to append to"])["created"][0]
        p = go(["reflow", "--as", tr, str(draft)])
        expect("reflow --as takes a record's id for DEST", p["coverage"].endswith(f"markdownlint as at {load_all(cfg)[tr].path}, the draft appended to it"))
        p = go(["reflow", "--as", str(cfg.research / "tasks" / f"{tr}-a-guess.md"), str(draft)], ok=False)
        expect("reflow --as refuses a missing DEST named for a record that is elsewhere, naming its path",
               f"{tr} is {rel(cfg, load_all(cfg)[tr].path)}" in p["problems"][0]["msg"])
        p = go(["reflow", "--as", str(cfg.research / "tasks" / "task-0099-not-yet.md"), str(draft)])
        expect("reflow --as on a record not minted yet lints the draft as a body under front matter, no MD041",
               not p["problems"] and not (cfg.research / "tasks" / "task-0099-not-yet.md").exists())
        go(["reflow", "--as", str(root / "docs" / "a.md"), str(draft)])
        expect("reflow --as writes nothing", (root / "docs" / "a.md").read_text(encoding="utf-8") == "# A\n\nIt is fine.\n"
               and sorted(p.name for p in (root / "docs").iterdir()) == ["a.md"])
        rc, out = dispatched(cfg, ["reflow", "--as", "/nonexistent/x.md", str(draft)], today=today, as_json=True, quiet=True)
        expect("reflow --as with a DEST outside the project refuses with a message, exit 2, and no traceback",
               rc == 2 and "outside the project" in out["problems"][0]["msg"])
        rc, out = dispatched(cfg, ["reflow", "--as", str(root.parent / "elsewhere.md"), str(draft)], today=today, as_json=True, quiet=True)
        expect("reflow --as with an existing-looking DEST that is another place refuses the same", rc == 2 and "outside the project" in out["problems"][0]["msg"])
        if mdl:
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            draft.write_text("Prose first, no heading.\n", encoding="utf-8")
            p = go(["reflow", "--as", str(root / "docs" / "not-a-record.md"), str(draft)])
            expect("reflow --as with a DEST that names no minted record lints the draft with MD041 off", not p["problems"])
            p = go(["reflow", "--as", str(root / "docs" / "a.md"), str(draft)])
            expect("reflow --as with a DEST that is a file lints as appended to it, as before", not p["problems"])
            draft.write_text("A clean draft.\n", encoding="utf-8")
            _MDLINT_STANDIN[0] = True
        else:
            print("  --  reflow --as's lint of a draft at a DEST that is no record not tested: no markdownlint on PATH")
        # the generated index is no prose under the one-sentence rule: left out of --check and --write, refused when named alone
        index_was = cfg.index.read_text(encoding="utf-8")
        cfg.index.write_text(index_was + "| a row | two sentences. A reason on one line. |\n", encoding="utf-8")
        p = go(["reflow", "--check", str(cfg.index.parent), str(root / "docs")])
        expect("reflow --check leaves the generated index out of a directory among the targets and says so in one line",
               not any(x["path"].startswith(rel(cfg, cfg.index)) for x in p["problems"]) and "generated index" in p["coverage"] and "left out" in p["coverage"])
        p = go(["reflow", "--check", str(cfg.index), str(root / "docs")])
        expect("reflow --check leaves the index out where it is named among others", "generated index" in p["coverage"] and not p["problems"])
        for argv in (["reflow", "--check", str(cfg.index)], ["reflow", "--write", str(cfg.index)]):
            rc, out = dispatched(cfg, argv, today=today, as_json=True, quiet=True)
            expect(f"reflow {argv[1]} with the index named alone is refused with that reason, exit 2",
                   rc == 2 and "generated index" in out["problems"][0]["msg"])
        cfg.index.write_text(index_was, encoding="utf-8")
        # --write: a file or a record rewritten one sentence per line, the front matter as it was, markdownlint after
        wf = root / "docs" / "w.md"
        wf.write_text("# W\n\nOne thing. Another thing.\n\n- A list. With two.\n", encoding="utf-8")
        p = go(["reflow", "--check", str(wf)], ok=False)
        expect("planted: reflow --check prints, under each line the reflow changes, the lines it would become",
               [(x["msg"], x["becomes"]) for x in p["problems"]] == [("One thing. Another thing.", ["One thing.", "Another thing."]),
                                                                      ("- A list. With two.", ["- A list.", "  With two."])]
               and "    becomes: Another thing." in text_of(cfg, ["reflow", "--check", str(wf)]))
        p = go(["reflow", "--write", str(wf)])
        expect("planted: reflow --write rewrites a file by its path one sentence per line, prints it, and the check then passes",
               p["written"] == ["docs/w.md"] and wf.read_text(encoding="utf-8") == "# W\n\nOne thing.\nAnother thing.\n\n- A list.\n  With two.\n"
               and go(["reflow", "--check", str(wf)])["problems"] == [])
        p = go(["reflow", "--write", str(wf)])
        expect("reflow --write on what is already one sentence per line writes nothing and says so", p["written"] == [] and p["unchanged"] == ["docs/w.md"])
        rec_path = load_all(cfg)[tr].path
        was_text = rec_path.read_text(encoding="utf-8")
        rec_path.write_text(was_text.rstrip("\n") + "\nA record's line. Two sentences on it.\n", encoding="utf-8")
        was_head = was_text[:was_text.index("\n---\n", 4) + 5]
        p = go(["reflow", "--write", tr, str(wf)])
        now = rec_path.read_text(encoding="utf-8")
        expect("planted: reflow --write takes a record's id, rewrites its body and leaves its front matter as it was",
               p["written"] == [rel(cfg, rec_path)] and now.startswith(was_head) and now.endswith("\nA record's line.\nTwo sentences on it.\n") and p["unchanged"] == ["docs/w.md"])
        wf.write_text("Two. Sentences.\n", encoding="utf-8")
        p = go(["reflow", "--write", str(wf), "task-9999"], ok=False)
        expect("reflow --write on a target that is neither a file nor a record could not run, and writes none of the others",
               "task-9999" in p["problems"][0]["msg"] and wf.read_text(encoding="utf-8") == "Two. Sentences.\n"
               and dispatched(cfg, ["reflow", "--write", str(wf), "task-9999"], today=today, as_json=True, quiet=True)[0] == 2)
        if mdl:
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            lf = root / "docs" / "l.md"
            lf.write_text("# L\n\nFine. It is.\n", encoding="utf-8")
            wf.write_text("# W\n\nOne. Two.\n", encoding="utf-8")
            had_reflow = cfg._reflow
            cfg._reflow = lambda t: _builtin_reflow(t).replace("Fine.", "Fine.\n## Glued")  # a project's reflow that breaks the lint
            try:
                rc, p = dispatched(cfg, ["reflow", "--write", str(lf), str(wf)], today=today, as_json=True, quiet=True)
            finally:
                cfg._reflow = had_reflow
            expect("planted: reflow --write puts back a file markdownlint refuses, names the lint's line and exits 1; the other target stays rewritten",
                   rc == 1 and lf.read_text(encoding="utf-8") == "# L\n\nFine. It is.\n" and [x["path"] for x in p["problems"]] == ["docs/l.md"]
                   and "MD022" in p["problems"][0]["msg"] and p["written"] == ["docs/w.md"]
                   and wf.read_text(encoding="utf-8") == "# W\n\nOne.\nTwo.\n")
            _MDLINT_STANDIN[0] = True
        else:
            print("  --  reflow --write's lint not tested: no markdownlint on PATH")


def section_09():
    # the title and the summary: the [card] bindings, a check that reads no limit, the doctor's rename and its two notes
    with tempfile.TemporaryDirectory() as t7:
        r7 = Path(t7)
        do_init(r7, build_parser().parse_args(["init", "--log", "LOG.md"]))
        toml7 = (r7 / "flow.toml").read_text(encoding="utf-8")
        c7 = Config(r7)
        expect("flow init writes [card] title_max = 100 and summary_max = 500, and Config reads them",
               "[card]\ntitle_max = 100" in toml7 and "\nsummary_max = 500" in toml7 and (c7.title_max, c7.summary_max) == (100, 500))
        expect("those numbers stand where the section or a key is unset",
               all((Config(r7).title_max, Config(r7).summary_max) == (100, 500) for _ in [(r7 / "flow.toml").write_text(
                   re.sub(r"\[card\].*?\n\n", "", toml7, flags=re.S), encoding="utf-8")]))
        (r7 / "flow.toml").write_text(toml7.replace("title_max = 100", "title_max = 12").replace("summary_max = 500", "summary_max = 40"), encoding="utf-8")
        c7 = Config(r7)
        say = lambda argv: dispatched(c7, argv, today=today, as_json=True, quiet=True)
        expect("[card] sets the limits the mints hold to, counted in characters",
               (c7.title_max, c7.summary_max) == (12, 40) and say(["idea", "a" * 13, "--summary", "ok"])[0] == 1
               and say(["idea", "ab", "--summary", "s" * 41])[0] == 1 and say(["idea", "é" * 12, "--summary", "é" * 40])[0] == 0)
        rc, pl = say(["idea", "a" * 13, "--summary", "ok"])
        expect("the refusal names the length and the limit [card] binds", "13 characters" in pl["problems"][0]["msg"] and "limit of 12" in pl["problems"][0]["msg"])
        for bad in ("0", "-3", '"100"', "true"):
            (r7 / "flow.toml").write_text(toml7.replace("title_max = 100", f"title_max = {bad}"), encoding="utf-8")
            try:
                Config(r7)
                refused_ = False
            except Refused as e:
                refused_ = "[card] title_max" in str(e)
            expect(f"[card] title_max = {bad} is refused when flow.toml is read", refused_)
        (r7 / "flow.toml").write_text(toml7.replace("title_max = 100", "title_max = 5"), encoding="utf-8")
        c7 = Config(r7)
        rc, pl = say(["check"])
        expect("the check reads neither limit on a record already written", rc == 0 and not pl["problems"])
        # a record of the model before this one: `summary` is its title, and it has no `title`
        (r7 / "flow.toml").write_text(toml7.replace("title_max = 100", "title_max = 200"), encoding="utf-8")
        c7 = Config(r7)
        old7 = {}
        for argv in (["idea", "w" * 130, "--summary", "x"], ["question", "A short question?", "--summary", "x"], ["goal", "A goal"],
                     ["finding", "A claim", "--evidence", "reference:https://example.org/f", "--summary", "What it states."],
                     ["task", "A task", "--summary", "What it does."]):
            old7[say(argv)[1]["created"][0]] = argv
        (r7 / "flow.toml").write_text(toml7, encoding="utf-8")
        c7 = Config(r7)
        for i, argv in old7.items():
            rec = load_all(c7)[i]
            rec.fm = {("summary" if k == "title" else k): v for k, v in rec.fm.items() if k != "summary"}
            rec.path.write_text(render(rec.fm, rec.body), encoding="utf-8")
        wide7 = next(i for i, argv in old7.items() if argv[0] == "idea")
        rc, pl = say(["check"])
        expect("a record with `summary` and no `title` fails V3 as a record lacking a field does, no refusal beside it",
               rc == 1 and any(x["code"] == "V3" and "missing field title" in x["msg"] for x in pl["problems"]))
        rc, pl = say(["table"])
        shown7 = [c for z in pl["zones"] for c in z["cards"]]
        said7 = text_of(c7, ["table"])
        expect("planted: flow table on a tree of the older model lays the table with no refusal, as flow find answers: a card with `summary` "
               "and no `title` shows no title, and its place, lines and standing are read",
               rc == 0 and pl["ok"] and any(c["id"] == wide7 for c in shown7) and all("title" not in c for c in shown7 if c["id"] in old7)
               and all(c["place"] == "common deck" and [x["label"] for x in c["lines"]] == ["fresh"] and c["standing"] == "ready"
                   for c in shown7 if c["id"] == wide7)
               and f"{wide7} — None (idea, ready)" in said7)
        rc, pl = say(["find"])
        expect("planted: flow find answers on the same tree, the records the table laid", rc == 0 and {r["id"] for r in pl["records"]} >= set(old7))
        rc, pl = say(["doctor"])
        expect("planted: the doctor names a record of the older model, `summary` renamed `title`, as one mechanical class",
               rc == 1 and pl["summary"] == {"title": 5} and all(x["class"] == "title" for x in pl["mechanical"]) and not pl["problems"])
        by_note = {n["note"]: n for n in pl["card_notes"]}
        expect("planted: the doctor's note on titles over the limit counts the live ones, a record of the older model read as it will be",
               by_note["title-over-limit"]["count"] == 1 and by_note["title-over-limit"]["records"][0]["length"] == 130
               and "[card] title_max" in by_note["title-over-limit"]["text"])
        expect("planted: the doctor's note on records with no summary counts the live ideas, questions, tasks and findings, a goal not among them",
               by_note["no-summary"]["count"] == 4 and not any(x["id"].startswith("goal-") for x in by_note["no-summary"]["records"]))
        out7 = io.StringIO()
        with contextlib.redirect_stdout(out7):
            rc_t, _ = dispatch(c7, ["doctor"], today=today, as_json=False, quiet=False)
        lines7 = out7.getvalue().splitlines()
        notes7 = [l for l in lines7 if l.startswith("note: ")]
        expect("the notes are one line each with a count, and `--all` lists the records under them",
               len(notes7) == 2 and notes7[0].startswith("note: 1 live record(s)") and notes7[1].startswith("note: 4 live idea(s)")
               and wide7 not in out7.getvalue().split("note: 1 live")[1].split("note: 4 live")[0])
        out7 = io.StringIO()
        with contextlib.redirect_stdout(out7):
            dispatch(c7, ["doctor", "--all"], today=today, as_json=False, quiet=False)
        expect("doctor --all lists the records of each note", f"  {wide7} — " in out7.getvalue() and "(130 characters)" in out7.getvalue()
               and "  question-0001 — A short question?" in out7.getvalue())
        rc, pl = say(["doctor", "--fix"])
        recs7 = load_all(c7)
        expect("planted: doctor --fix renames `summary` to `title` and adds `summary: null`, the fields in their order, then the check is green",
               pl["fixed"] == {"title": 5} and all("title" in recs7[i].fm and recs7[i]["summary"] is None for i in old7)
               and recs7[wide7]["title"] == "w" * 130 and list(recs7[wide7].fm)[3:5] == ["title", "summary"] and say(["check"])[0] == 0 and say(["doctor"])[0] == 0)
        expect("planted: doctor --fix names the edits and the records it wrote, one edit in each of five records",
               pl["written"] == {"edits": 5, "records": 5, "classes": {"title": 5}})
        rc, pl = say(["doctor"])
        by_note = {n["note"]: n for n in pl["card_notes"]}
        expect("the notes are the same after the fix, and never a failure", rc == 0 and by_note["title-over-limit"]["count"] == 1 and by_note["no-summary"]["count"] == 4)
        say(["set", "question-0001", "summary", "Asks whether A holds, to decide the branch."])
        rc, pl = say(["doctor"])
        expect("a summary written by hand leaves the note's count", rc == 0 and {n["note"]: n["count"] for n in pl["card_notes"]}["no-summary"] == 3)
        rc_rm, _ = say(["remove", wide7, "--reason", "planted: the idea is dropped"])
        rc, pl = say(["doctor"])
        by_note = {n["note"]: n for n in pl["card_notes"]}
        expect("a closed record drops out of both notes: the idea over the limit and with no summary, removed, leaves each count one fewer",
               rc_rm == 0 and rc == 0 and by_note["title-over-limit"]["count"] == 0 and by_note["no-summary"]["count"] == 2
               and all(x["id"] != wide7 for n in by_note.values() for x in n["records"]))


def section_10():
    # the value: [card] values, the three mints, set and its clear, find, the check and the doctor's fix
    with tempfile.TemporaryDirectory() as t8:
        r8 = Path(t8)
        do_init(r8, build_parser().parse_args(["init", "--log", "LOG.md"]))
        toml8 = (r8 / "flow.toml").read_text(encoding="utf-8")
        c8 = Config(r8)
        expect('flow init writes [card] values = ["low", "medium", "high"], and Config reads them in that order',
               'values = ["low", "medium", "high"]' in toml8.split("[card]")[1].split("[index]")[0] and c8.values == ("low", "medium", "high"))
        (r8 / "flow.toml").write_text(re.sub(r"(?m)^values = .*\n", "", toml8, count=1), encoding="utf-8")
        expect("those levels stand where [card] has no values", Config(r8).values == ("low", "medium", "high"))
        for bad in ("[]", '["a", "a"]', '["a", 1]', '["none", "a"]', '"high"', '[""]', '[" a"]'):
            (r8 / "flow.toml").write_text(toml8.replace('["low", "medium", "high"]', bad), encoding="utf-8")
            try:
                Config(r8)
                refused_ = False
            except Refused as e:
                refused_ = "[card] values" in str(e)
            expect(f"[card] values = {bad} is refused when flow.toml is read", refused_)
        (r8 / "flow.toml").write_text(toml8.replace('["low", "medium", "high"]', '["one", "two", "three", "four"]'), encoding="utf-8")
        c8 = Config(r8)
        say = lambda argv, day=today, c=None: dispatched(c or c8, argv, today=day, as_json=True, quiet=True)
        rc, pl = say(["idea", "a four-level idea", "--value", "four"])
        rc2, pl2 = say(["idea", "a three-level idea", "--value", "high"])
        expect("[card] values binds the levels: a list of another length is read, and a word of the default list outside it is refused with it",
               rc == 0 and load_all(c8)[pl["created"][0]]["value"] == "four" and rc2 == 1 and "one, two, three, four" in pl2["problems"][0]["msg"])
        load_all(c8)[pl["created"][0]].path.unlink()  # the tree goes on with the default levels
        (r8 / "flow.toml").write_text(toml8, encoding="utf-8")
        c8 = Config(r8)
        earlier = "2026-01-05"
        files8 = lambda: sorted(p.name for p in r8.rglob("*.md"))
        i1 = say(["idea", "An idea worth a lot", "--value", "high"])[1]["created"][0]
        q1 = say(["question", "Does it hold for the small case?", "--value", "medium", "--size", "small"], day=earlier)[1]["created"][0]
        t1 = say(["task", "Write the survey of the small case", "--value", "low", "--size", "large"])[1]["created"][0]
        i0, q0, t0 = (say([k, f"A {k} nobody has judged"])[1]["created"][0] for k in ("idea", "question", "task"))
        recs8 = load_all(c8)
        expect("a mint with --value writes it, and a mint without leaves it null, in an idea, a question and a task",
               [recs8[i]["value"] for i in (i1, q1, t1)] == ["high", "medium", "low"] and [recs8[i]["value"] for i in (i0, q0, t0)] == [None] * 3
               and all("value" in recs8[i].fm for i in (i0, q0, t0)))
        keys = lambda i: list(recs8[i].fm)
        expect("value is written after size on a question and a task, and after references on an idea",
               keys(q1)[keys(q1).index("size") + 1] == "value" and keys(t1)[keys(t1).index("size") + 1] == "value"
               and keys(i1)[keys(i1).index("references") + 1] == "value" and "\nvalue: high\n" in recs8[i1].path.read_text(encoding="utf-8"))
        others8 = [say(argv)[1]["created"][0] for argv in (["finding", "A claim", "--evidence", "reference:https://example.org/f"],
                                                          ["goal", "A goal"], ["direction", "A direction"])]
        recs8 = load_all(c8)
        expect("a finding minted with no value, a goal and a direction carry no `value` key", not any("value" in recs8[i].fm for i in others8))
        before8 = files8()
        for kind in ("idea", "question", "task"):
            rc, pl = say([kind, f"A {kind} of a huge value", "--value", "huge"])
            expect(f"a word outside the list is refused at a {kind}'s mint, naming the list, and no file is written",
                   rc == 1 and "low, medium, high" in pl["problems"][0]["msg"] and "huge" in pl["problems"][0]["msg"] and files8() == before8)
        rc, pl = say(["idea", "An idea valued none", "--value", "none"])
        expect("`none` is no level a mint takes: a card is minted not judged by leaving --value out", rc == 1 and files8() == before8)
        bodytext8 = lambda i: load_all(c8)[i].body
        rc, pl = say(["set", i0, "value", "medium", "--note", "the person calls it central"])
        recs8 = load_all(c8)
        expect("set value writes the level, its --note appended to the body under the date as `value set: WHY`",
               rc == 0 and recs8[i0]["value"] == "medium" and f"{today} \u2014 value set: the person calls it central" in recs8[i0].body)
        rc, pl = say(["set", i0, "value", "none"])
        expect("set value none clears it, the note absent where none is given", rc == 0 and load_all(c8)[i0]["value"] is None and bodytext8(i0).count("value set") == 1)
        expect("set value takes a question and a task as well",
               say(["set", q0, "value", "high"])[0] == 0 and say(["set", t0, "value", "low"])[0] == 0
               and (load_all(c8)[q0]["value"], load_all(c8)[t0]["value"]) == ("high", "low"))
        expect("set value leaves a question's `checked` as it is, as set size does",
               say(["set", q1, "value", "high"])[0] == 0 and say(["set", q1, "size", "large"])[0] == 0
               and load_all(c8)[q1]["checked"] == earlier and load_all(c8)[q1]["value"] == "high")
        tree8 = {p: p.read_bytes() for p in r8.rglob("*.md")}
        rc, pl = say(["set", i0, "value", "huge"])
        expect("set refuses a word outside the list, naming it, and leaves the tree as it was",
               rc == 1 and "low, medium, high or none" in pl["problems"][0]["msg"] and {p: p.read_bytes() for p in r8.rglob("*.md")} == tree8)
        f8 = next(i for i, r in load_all(c8).items() if r.type == "finding")
        rc, pl = say(["set", f8, "value", "high"])
        expect("set value takes a finding: a field it lacked is written in the kind's order, and `none` clears it", rc == 0 and load_all(c8)[f8]["value"] == "high"
               and list(load_all(c8)[f8].fm)[list(load_all(c8)[f8].fm).index("references") + 1] == "value"
               and say(["set", f8, "value", "none"])[0] == 0 and load_all(c8)[f8]["value"] is None)
        recs8 = load_all(c8)
        expect("a finding set to a value and then to `none` holds no `value` key, as one cleared of its exception holds no `exception`, and passes `flow check`",
               "value" not in recs8[f8].fm and "\nvalue:" not in recs8[f8].path.read_text(encoding="utf-8") and say(["check"])[0] == 0
               and say(["set", f8, "value", "none"])[0] == 0 and "value" not in load_all(c8)[f8].fm)
        say(["set", f8, "value", "low"])
        expect("a finding's `value` set again after its removal is written in the kind's order", list(load_all(c8)[f8].fm)[list(load_all(c8)[f8].fm).index("references") + 1] == "value")
        say(["set", f8, "value", "none"])
        tn8, qn8 = (say([k, f"A {k} set to a value and then to none", "--value", "low"])[1]["created"][0] for k in ("task", "question"))
        for i in (tn8, qn8):
            say(["set", i, "value", "none"])
        expect("planted: a task and a question set to `none` hold `value: null`, an idea never judged too, the key being a card's field",
               all("\nvalue: null\n" in load_all(c8)[i].path.read_text(encoding="utf-8") and "value" in load_all(c8)[i].fm for i in (tn8, qn8, i0)) and say(["check"])[0] == 0)
        for i in (tn8, qn8):
            load_all(c8)[i].path.unlink()  # the tree goes on as it was
        found = lambda argv: sorted(r["id"] for r in say(argv)[1]["records"])
        expect("find --value lists the records of that level, and `none` those not judged, a finding among them, a goal and a direction never",
               found(["find", "--value", "high"]) == sorted([i1, q0, q1]) and found(["find", "--value", "none"]) == sorted([i0, f8])
               and found(["find", "--value", "low", "--type", "task"]) == sorted([t1, t0]))
        qw = say(["question", "A question found wrong, never judged"])[1]["created"][0]
        rc, pl = say(["wrong", qw, "--reason", "it asks the wrong thing"])
        expect("find --value none lists a closed card too, and --state open with it only the live ones",
               rc == 0 and qw in found(["find", "--value", "none"]) and qw not in found(["find", "--value", "none", "--state", "open"])
               and found(["find", "--value", "none", "--state", "open"]) == [i0])
        load_all(c8)[qw].path.unlink()
        say(["index"])
        rc, pl = say(["find", "--value", "huge"])
        expect("find --value refuses a word outside the list, naming it and `none`", rc == 1 and "low, medium, high, nor `none`" in pl["problems"][0]["msg"])
        rc, pl = say(["check"])
        expect("the check passes on the cards as minted and set", rc == 0 and not pl["problems"])
        # planted: a hand-edited word outside the list, and the field on a kind that carries none
        bad8 = load_all(c8)[i1]
        bad8.fm["value"] = "huge"
        bad8.path.write_text(render(bad8.fm, bad8.body), encoding="utf-8")
        gl8 = next(r for r in load_all(c8).values() if r.type == "goal")
        gl8.fm["value"] = "high"
        gl8.path.write_text(render(gl8.fm, gl8.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: V3 fails a value outside the list, and a goal carrying a value is an unknown field",
               rc == 1 and any(x["code"] == "V3" and "value 'huge' not in" in x["msg"] and x["id"] == i1 for x in pl["problems"])
               and any(x["code"] == "V3" and "unknown field value" in x["msg"] for x in pl["problems"]))
        bad8.fm["value"] = "high"
        bad8.path.write_text(render(bad8.fm, bad8.body), encoding="utf-8")
        gl8.fm.pop("value")
        gl8.path.write_text(render(gl8.fm, gl8.body), encoding="utf-8")
        # planted: records of the model before this one, with no `value`
        for i in (i1, q1, t1, i0):
            rec = load_all(c8)[i]
            rec.fm.pop("value")
            rec.path.write_text(render(rec.fm, rec.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("a card lacking value fails V3 as a record lacking a field does", rc == 1 and sum("missing field value" in x["msg"] for x in pl["problems"]) == 4)
        rc, pl = say(["doctor"])
        expect("planted: the doctor names a card lacking value as the mechanical class of a field the record lacks, with no new line",
               rc == 1 and pl["summary"] == {"field": 4} and all(x["was"] == "no value" and x["now"].startswith("value: null") for x in pl["mechanical"])
               and [n["note"] for n in pl["card_notes"]] == ["title-over-limit", "no-summary"])
        rc, pl = say(["doctor", "--fix"])
        recs8 = load_all(c8)
        expect("planted: doctor --fix adds `value: null` in its place, the kind's order kept, and the check and the doctor are green",
               pl["fixed"] == {"field": 4} and all(recs8[i]["value"] is None and "value" in recs8[i].fm for i in (i1, q1, t1, i0))
               and list(recs8[q1].fm)[list(recs8[q1].fm).index("size") + 1] == "value" and say(["check"])[0] == 0 and say(["doctor"])[0] == 0)
        (r8 / "flow.toml").write_text(re.sub(r"(?m)^values = .*\n", "", toml8, count=1), encoding="utf-8")
        rc, pl = say(["doctor"], c=Config(r8))
        expect("the doctor notes a flow.toml with no [card] values, the key flow init writes now, without failing",
               rc == 0 and any(n["key"] == "[card] values" and "levels" in n["reads"] for n in pl["notes"]))


def section_11():
    # a finding's value: the mint, set, find, the order, the signals, the index's list, the badge's warning
    with tempfile.TemporaryDirectory() as t10:
        r10 = Path(t10)
        do_init(r10, build_parser().parse_args(["init", "--log", "LOG.md"]))
        tm10 = (r10 / "flow.toml").read_text(encoding="utf-8")
        (r10 / "flow.toml").write_text(tm10.replace('# globs = ["papers/*.md"]', 'globs = ["papers/*.md"]'), encoding="utf-8")
        (r10 / "papers").mkdir()
        (r10 / "papers" / "survey.md").write_text("# Survey\n\nEleven trees stand on each block.\n<!-- finding-0001 -->\n", encoding="utf-8")
        c10 = Config(r10)
        say = lambda argv, day=today, c=None: dispatched(c or c10, argv, today=day, as_json=True, quiet=True)
        ev10 = ["--evidence", "reference:https://example.org/f"]
        d1, d2, d3 = "2026-03-01", "2026-03-02", "2026-03-03"
        g10 = say(["goal", "Count the trees"])[1]["created"][0]
        dr10 = say(["direction", "Seasonal shade"])[1]["created"][0]
        q10 = say(["question", "How many trees stand on a block?", "--serves", g10, "--serves", dr10])[1]["created"][0]
        mint10 = lambda title, *more, day=today: say(["finding", title, *ev10, *more], day=day)[1]["created"][0]
        f1 = mint10("Eleven trees stand on a block", "--value", "high", "--answers", q10, day=d1)
        f2 = mint10("Shade peaks in July", "--value", "medium", day=d2)
        f3 = mint10("A row of crown widths", "--value", "medium", day=d3)
        f4 = mint10("A helper count", "--value", "low", day=d2)
        f5 = mint10("An unjudged early finding", day=d2)
        f6 = mint10("An unjudged late finding", day=d3)
        f7 = mint10("Another medium finding", "--value", "medium", day=d3)
        say(["idea", "Compare the shade with the canopy", "--ref", f2])
        recs10 = load_all(c10)
        expect("a finding minted with --value carries it after its references, and one without carries no key: a record without reads as before",
               [recs10[i]["value"] for i in (f1, f2, f4)] == ["high", "medium", "low"] and all("value" not in recs10[i].fm for i in (f5, f6))
               and list(recs10[f1].fm)[list(recs10[f1].fm).index("references") + 1] == "value" and say(["check"])[0] == 0 and say(["doctor"])[0] == 0)
        rc, pl = say(["finding", "A finding of a huge value", *ev10, "--value", "huge"])
        expect("a word outside the levels is refused at a finding's mint, naming them", rc == 1 and "low, medium, high" in pl["problems"][0]["msg"]
               and len([r for r in load_all(c10).values() if r.type == "finding"]) == 7)
        ids10 = lambda argv: [r["id"] for r in say(argv)[1]["records"]]
        order10 = [f1, f2, f7, f3, f4, f6, f5]
        expect("--by-value: the level highest first, then the records naming the finding, then newest first (a later id on one day), the unjudged last in the same order",
               ids10(["find", "--type", "finding", "--by-value"]) == order10)
        expect("find --value reads a finding: a level, and `none` the findings not judged; `--value none --state open` lists no finding",
               ids10(["find", "--value", "medium", "--type", "finding"]) == sorted([f2, f3, f7]) and sorted(ids10(["find", "--value", "none", "--type", "finding"])) == [f5, f6]
               and not any(i.startswith("finding") for i in ids10(["find", "--value", "none", "--state", "open"])))
        rc, pl = say(["find", "--type", "finding", "--signals"])
        sig = {r["id"]: r for r in pl["records"]}
        expect("--signals: the question a finding answers and what it serves, the document parts naming it, and the records naming it in references, under --json",
               rc == 0 and sig[f1]["answers"] == [{"id": q10, "title": "How many trees stand on a block?", "type": "question"}]
               and [x["id"] for x in sig[f1]["serves"]] == [g10, dr10] and [(x["path"], x["line"]) for x in sig[f1]["parts"]] == [("papers/survey.md", 3)]
               and sig[f1]["referrers"] == 0 and sig[f2]["referrers"] == 1 and sig[f2]["answers"] == [] and sig[f2]["serves"] == [] and sig[f2]["parts"] == [])
        txt10 = text_of(c10, ["find", "--type", "finding", "--signals", "--value", "high"])
        expect("the signals' text: four lines under each row, the questions and goals with their titles, `none` where there is nothing",
               txt10.splitlines()[1:5] == [f"  answers: {q10} \u2014 How many trees stand on a block?", f"  serves: {g10} \u2014 Count the trees; {dr10} \u2014 Seasonal shade",
                                           "  parts: papers/survey.md:3 \u2014 Eleven trees stand on each block.", "  referrers: 0"]
               and "answers: none\n  serves: none\n  parts: none\n  referrers: 1" in text_of(c10, ["find", "--id", f2, "--type", "finding", "--signals"]))
        expect("no value is calculated from the signals: a value printed beside them is the record's own, and --signals alone keeps the find's order",
               "value" not in "".join(txt10.splitlines()[1:5]) and all(k not in say(["find", "--type", "finding"])[1]["records"][0] for k in ("answers", "referrers")))
        for flag in ("--signals", "--by-value"):
            rc, pl = say(["find", flag])
            rc2, pl2 = say(["find", "--type", "idea", flag])
            expect(f"{flag} is refused where the records listed are not findings, naming the way", rc == 1 and rc2 == 1 and "flow find --type finding" in pl["problems"][0]["msg"])
        rc, pl = say(["set", f5, "value", "low", "--note", "a measurement, nothing rests on it"])
        recs10 = load_all(c10)
        expect("set value on a finding writes it in its place, with the note under the date as for a card",
               rc == 0 and recs10[f5]["value"] == "low" and f"{today} \u2014 value set: a measurement, nothing rests on it" in recs10[f5].body
               and list(recs10[f5].fm)[list(recs10[f5].fm).index("references") + 1] == "value" and say(["check"])[0] == 0)
        rows10 = r10 / "rows.jsonl"
        rows10.write_text(json.dumps({"id": f6, "field": "value", "value": "medium", "note": "read from the survey"}) + "\n"
                          + json.dumps({"id": f5, "field": "value", "value": "none"}) + "\n", encoding="utf-8")
        rc, pl = say(["set", "--from", str(rows10)])
        recs10 = load_all(c10)
        expect("set --from sets a finding's value as a card's, `none` clearing it", rc == 0 and pl["written"] == 2 and recs10[f6]["value"] == "medium" and recs10[f5]["value"] is None)
        expect("a `set --from` row of `none` on a finding removes the `value` key", "value" not in recs10[f5].fm and "\nvalue:" not in recs10[f5].path.read_text(encoding="utf-8")
               and say(["check"])[0] == 0)
        rc, pl = say(["find", "--type", "finding", "--value", "none"])
        expect("the finding whose value was cleared is listed as not judged", [r["id"] for r in pl["records"]] == [f5])
        say(["index"])
        index10 = c10.index.read_text(encoding="utf-8")
        listed = re.findall(r"- `(finding-\d+)`", index10.split("## Recent findings")[1].split("\n## ")[0])
        expect("the index lists the findings in the same order, a level beside each", listed == ids10(["find", "--type", "finding", "--by-value"])
               and f"- `{f1}` \u2014 Eleven trees stand on a block [reference, high]" in index10)
        pm10 = pages_manifest(c10)
        expect("the dashboard frames a finding by its value as a card, and lists the findings in that order on a route of their own: no filter of the other lists offers --by-value",
               "finding" in pm10["card"]["meters"][0]["kinds"] and pm10["card"]["meters"][0]["frame"] is True and not any("by-value" in r.get("flags", []) for r in pm10["routes"])
               and next(r for r in pm10["routes"] if r["path"] == "/flow/findings")["run"] == ["find", "--type", "finding", "--by-value"]
               and not any("type" in [p if isinstance(p, str) else p["name"] for p in r["params"]] for r in pm10["routes"] if r["path"] == "/flow/findings")
               and any(n["label"] == "Findings" and n["path"] == "/flow/findings" for n in pm10["nav"]))
        # planted: a word outside the levels on a finding, hand-edited
        bad10 = load_all(c10)[f1]
        bad10.fm["value"] = "huge"
        bad10.path.write_text(render(bad10.fm, bad10.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: V3 fails a finding's value outside the levels", rc == 1 and any(x["code"] == "V3" and "value 'huge' not in" in x["msg"] and x["id"] == f1 for x in pl["problems"]))
        bad10.fm["value"] = "high"
        bad10.path.write_text(render(bad10.fm, bad10.body), encoding="utf-8")
        # the badge: a warning that fails nothing, until a dated note of the body names the tag
        say(["tag", f1, "+badge-novel"])
        rc, pl = say(["check"])
        expect("planted: a finding with a `badge-` tag no dated note names is warned of, and nothing fails",
               rc == 0 and not pl["problems"] and any(w.startswith(f"{f1}: the tag badge-novel is a badge") for w in pl["warnings"]))
        f1rec = load_all(c10)[f1]
        f1rec.body = "A paragraph of the body that names badge-novel with no date.\n"
        f1rec.path.write_text(render(f1rec.fm, f1rec.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: the tag named in an undated paragraph is not a note: the warning stands", rc == 0 and any("badge-novel is a badge" in w for w in pl["warnings"]))
        f1rec.body = "2026-03-04 \u2014 badge-first: a note that names another badge, badge-novel-ish being no name of this one.\n"
        f1rec.path.write_text(render(f1rec.fm, f1rec.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: a dated note naming a different badge, or a longer word that starts with the tag, does not clear the warning",
               rc == 0 and any("badge-novel is a badge" in w for w in pl["warnings"]))
        note10 = r10 / "note.md"
        note10.write_text("badge-novel: the prior-art read of 2026-03 swept the survey's bibliography and found no earlier count.\n", encoding="utf-8")
        say(["note", f1, "--body", str(note10)])
        rc, pl = say(["check"])
        expect("a dated note that names the tag, written by `flow note`, clears the warning", rc == 0 and not any("badge" in w for w in pl["warnings"]))
        q10b = say(["question", "How tall is a tree?", "--summary", "The height of one."])[1]["created"][0]
        say(["answer", q10b, "--by", f1])
        rc, pl = say(["find", "--type", "finding", "--signals", "--id", f1])
        expect("--signals of a finding answering two questions lists both, in the order of their ids, and does not fail",
               rc == 0 and [x["id"] for x in pl["records"][0]["answers"]] == sorted([q10, q10b]))
        say(["tag", f2, "+badge-first"])
        say(["remove", f2, "--reason", "planted: the badge's finding is dropped"])
        rc, pl = say(["check"])
        expect("a removed finding is not warned of", rc == 0 and not any(w.startswith(f"{f2}:") for w in pl["warnings"]))


def section_12():
    # a finding's exception: items of a form outside [evidence] forms, on a person's direction
    with tempfile.TemporaryDirectory() as t11:
        r11 = Path(t11)
        do_init(r11, build_parser().parse_args(["init", "--log", "LOG.md"]))
        tm11 = (r11 / "flow.toml").read_text(encoding="utf-8")
        narrowed = tm11.replace('forms = ["formal", "statistical", "peer-reviewed", "stated", "reference"]', 'forms = ["statistical", "reference"]')
        assert narrowed != tm11
        (r11 / "flow.toml").write_text(narrowed + f'\n[evidence.resolvers]\nbenchmark = [{json.dumps(sys.executable)}, "bres.py"]\n', encoding="utf-8")
        (r11 / "bres.py").write_text('import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({"protocol": 1, "items": {t: {"ok": True} if t.startswith("run-") '
                                     'else {"ok": False, "why": "no such run"} for t in req["items"]}}))\n', encoding="utf-8")
        (r11 / "papers").mkdir()
        (r11 / "papers" / "note.md").write_text("# Note\n\n## Row counts\n\nSix rows.\n", encoding="utf-8")
        c11 = Config(r11)
        say = lambda argv, day=today: dispatched(c11, argv, today=day, as_json=True, quiet=True)
        ref11, stated11, bench11 = "reference:https://example.org/a", "stated:papers/note.md#row-counts", "benchmark:run-1"
        why = "On the person's direction of 2026-12-01: the project holds no accepted-form evidence of it yet; a proof would give it some."
        rc, pl = say(["finding", "Six rows", "--evidence", ref11, stated11])
        expect("an item of a form outside [evidence] forms is refused at the mint, the refusal naming the accepted forms and `--exception`",
               rc == 1 and "form 'stated' is not one [evidence] forms lists (statistical, reference)" in pl["problems"][0]["msg"] and "--exception NOTE" in pl["problems"][0]["msg"])
        for bad_note, word in (("", "never empty"), ("   ", "never empty"), ("one\ntwo", "one line")):
            rc, pl = say(["finding", "Six rows", "--evidence", stated11, "--exception", bad_note])
            expect(f"an exception note {bad_note!r} is refused", rc == 1 and word in pl["problems"][0]["msg"])
        rc, pl = say(["finding", "Six rows", "--evidence", "invented:x", "--exception", why])
        expect("a form the flow does not know is refused under an exception too, the forms it knows named",
               rc == 1 and "form 'invented' is not one the flow knows (formal, statistical, peer-reviewed, stated, reference, benchmark)" in pl["problems"][0]["msg"] and "[evidence.resolvers]" in pl["problems"][0]["msg"])
        rc, pl = say(["finding", "Six runs", "--evidence", "benchmark:nope", "--exception", why])
        expect("a form bound under [evidence.resolvers] is resolved as it is today under an exception: the resolver's refusal stands",
               rc == 1 and "no such run" in pl["problems"][0]["msg"])
        rc, pl = say(["finding", "Six rows", "--evidence", ref11, stated11, bench11, "--exception", why])
        e1 = pl["created"][0]
        rec11 = load_all(c11)[e1]
        keys11 = list(rec11.fm)
        expect("with --exception a finding takes items of any form the flow knows, each resolved as it is, and carries the note after its references",
               rc == 0 and rec11["exception"] == why and keys11[keys11.index("references") + 1] == "exception" and "value" not in rec11.fm)
        rc, pl = say(["finding", "Two rows", "--evidence", "stated:papers/note.md#nowhere", "--exception", why])
        expect("an item under an exception that does not resolve is refused as before", rc == 1 and "nowhere" in pl["problems"][0]["msg"])
        plain = say(["finding", "Plain", "--evidence", "reference:https://example.org/p"])[1]["created"][0]
        rc, pl = say(["check"])
        txt = text_of(c11, ["check"])
        expect("check passes the standing finding whose outside items an exception covers, and counts it in its green line",
               rc == 0 and not pl["problems"] and not pl["warnings"] and pl["coverage"]["exceptions"] == 1 and "evidence forms statistical, reference, 1 exception;" in txt)
        # planted: the exception gone from a finding that holds an item outside the forms
        rec11 = load_all(c11)[e1]
        saved11 = dict(rec11.fm)
        rec11.fm.pop("exception")
        rec11.path.write_text(render(rec11.fm, rec11.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: a finding with an item outside [evidence] forms and no exception fails V6, once for each such item",
               rc == 1 and len([x for x in pl["problems"] if x["code"] == "V6" and x["id"] == e1 and "carries no exception" in x["msg"]]) == 2
               and pl["coverage"]["exceptions"] == 0)
        rc, pl = say(["set", e1, "exception", why])
        expect("flow set sets the exception on a standing finding, in its place, and the check is green again",
               rc == 0 and load_all(c11)[e1]["exception"] == why and say(["check"])[0] == 0)
        again = "Reworded on the person's direction of 2026-12-02: the benchmark's run is the proof meanwhile."
        rc, pl = say(["set", e1, "exception", again])
        body11 = load_all(c11)[e1].body
        expect("flow set rewords it, the old words kept in a dated note", rc == 0 and load_all(c11)[e1]["exception"] == again and f"{today} — exception reworded; it read: " in body11 and why in body11)
        rc, pl = say(["set", e1, "exception", "none"])
        expect("set exception none is refused while an item is outside [evidence] forms, naming the item and the forms",
               rc == 1 and "stated:papers/note.md#row-counts" in pl["problems"][0]["msg"] and "statistical, reference" in pl["problems"][0]["msg"] and load_all(c11)[e1]["exception"] == again)
        rc, pl = say(["set", e1, "exception", ""])
        expect("set exception with no words is refused", rc == 1 and "never empty" in pl["problems"][0]["msg"])
        # show, find, the index and the dashboard's face carry the note
        expect("flow show prints the note", again in text_of(c11, ["show", e1]))
        found = text_of(c11, ["find", "--exception"])
        expect("find --exception lists the findings that carry one, each with its note, and no other",
               e1 in found and plain not in found and f"  exception: {again}" in found and "1 record(s)" in found)
        expect("the index's line of the finding carries the note", f"exception: {again}" in c11.index.read_text(encoding="utf-8"))
        card11 = [x for x in say(["find", "--exception"])[1]["records"]][0]
        expect("the dashboard's face of the finding says the exception on a line of its own", {"label": "exception", "text": again} in card11["lines"])
        # item 6: what leaves the finding with accepted forms alone takes the attribute with it
        rc, pl = say(["evidence", e1, "--retire", stated11, "--reason", "the document went"])
        expect("retiring an outside item leaves the exception, the other outside item still held",
               rc == 0 and load_all(c11)[e1]["exception"] == again and "exceptions_removed" not in pl)
        txt = text_of(c11, ["evidence", e1, "--replace", bench11, "reference:https://example.org/b"])
        recs11 = load_all(c11)
        expect("replacing the last outside item removes the exception, says so, and leaves a dated note of what it read",
               "exception" not in recs11[e1].fm and f"removed the exception of {e1}" in txt and f"  it read: {again}" in txt
               and f"{today} — exception removed, the items being of accepted forms alone; it read: " in recs11[e1].body and again in recs11[e1].body
               and say(["check"])[0] == 0)
        expect("the check's closing line counts no exception where there is none, and reads as it did",
               "evidence forms statistical, reference; resolver" in text_of(c11, ["check"]) and not any("exception" in ln for ln in text_of(c11, ["check"]).splitlines() if ln.startswith("flow check:")))
        # an outside item is refused without an exception, on `flow evidence` too, and taken with one
        rc, pl = say(["evidence", e1, stated11])
        expect("flow evidence refuses an outside item on a finding with no exception, naming `--exception`", rc == 1 and "--exception NOTE" in pl["problems"][0]["msg"])
        say(["set", e1, "exception", why])
        rc, pl = say(["check"])
        expect("an exception on a finding of accepted forms alone is warned of, and fails nothing",
               rc == 0 and any(w.startswith(f"{e1}: carries an exception, and its items are of [evidence] forms alone") for w in pl["warnings"]))
        rc, pl = say(["evidence", e1, stated11])
        expect("flow evidence adds an outside item to a finding that carries an exception, and the exception stays",
               rc == 0 and load_all(c11)[e1]["exception"] == why and say(["check"])[0] == 0)
        rc, pl = say(["evidence", e1, "--retire", stated11, "--reason", "gone"])
        expect("retiring the last outside item removes the exception", rc == 0 and pl["exceptions_removed"] == [{"id": e1, "exception": why}] and "exception" not in load_all(c11)[e1].fm)
        # the bulk forms: a row never carries an exception, the finding's own is read
        rows11 = r11 / "rows.jsonl"
        rows11.write_text(json.dumps({"id": e1, "evidence": [stated11]}) + "\n", encoding="utf-8")
        rc, pl = say(["evidence", "--from", str(rows11)])
        expect("evidence --from refuses an outside item on a finding with no exception, the refusal naming `--exception`",
               rc == 1 and pl["written"] == 0 and "--exception NOTE" in pl["refused"][0]["msg"])
        say(["set", e1, "exception", why])
        rc, pl = say(["evidence", "--from", str(rows11)])
        expect("evidence --from takes it where the finding carries an exception", rc == 0 and pl["written"] == 1 and load_all(c11)[e1]["exception"] == why)
        rows11.write_text(json.dumps({"id": e1, "old": stated11, "new": "reference:https://example.org/c"}) + "\n", encoding="utf-8")
        txt = text_of(c11, ["evidence", "--replace-from", str(rows11)])
        expect("evidence --replace-from that leaves accepted forms alone removes the exception and says so, the note kept",
               "exception" not in load_all(c11)[e1].fm and f"removed the exception of {e1}" in txt and f"exception removed, the items being of accepted forms alone; it read: " in load_all(c11)[e1].body)
        say(["set", e1, "exception", why])
        say(["evidence", e1, stated11])
        rows11.write_text(json.dumps({"id": e1, "old": stated11, "reason": "the document went"}) + "\n", encoding="utf-8")
        txt = text_of(c11, ["evidence", "--retire-from", str(rows11)])
        expect("evidence --retire-from that leaves accepted forms alone removes the exception and says so, the note kept",
               "exception" not in load_all(c11)[e1].fm and f"removed the exception of {e1}" in txt and f"  it read: {why}" in txt
               and f"exception removed, the items being of accepted forms alone; it read: " in load_all(c11)[e1].body
               and f"evidence `{stated11}` retired: the document went" in load_all(c11)[e1].body and say(["check"])[0] == 0)
        # set --from
        say(["set", e1, "exception", why])
        rows11.write_text(json.dumps({"id": plain, "field": "exception", "value": why}) + "\n" + json.dumps({"id": e1, "field": "exception", "value": "none"}) + "\n", encoding="utf-8")
        rc, pl = say(["set", "--from", str(rows11)])
        expect("set --from takes the field: it sets one, and `none` clears a finding of accepted forms alone", rc == 0 and pl["written"] == 2
               and load_all(c11)[plain]["exception"] == why and "exception" not in load_all(c11)[e1].fm)
        say(["set", plain, "exception", "none"])
        # a composite
        o1 = say(["finding", "Outside one", "--evidence", stated11, "--exception", why])[1]["created"][0]
        o2 = say(["finding", "Outside two", "--evidence", bench11, "--exception", why])[1]["created"][0]
        rc, pl = say(["finding", "Both", "--compose", o1, o2])
        expect("a composite whose parts' evidence holds an item outside [evidence] forms is refused without --exception, naming the part and the item",
               rc == 1 and o1 in pl["problems"][0]["msg"] and stated11 in pl["problems"][0]["msg"] and "--exception NOTE" in pl["problems"][0]["msg"])
        rc, pl = say(["finding", "Both", "--compose", o1, o2, "--exception", why])
        expect("--compose with --exception takes them", rc == 0 and load_all(c11)[pl["created"][0]]["evidence"] == [stated11, bench11])
        rc, pl = say(["finding", "Both and a plain one", "--compose", plain, o2, "--exception", why])
        expect("a composite of parts of accepted forms and one outside needs and takes the exception too", rc == 0)
        # planted: a note the check cannot read
        rec11 = load_all(c11)[o1]
        rec11.fm["exception"] = ""
        rec11.path.write_text(render(rec11.fm, rec11.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: an empty exception fails V3", rc == 1 and any(x["code"] == "V3" and x["id"] == o1 and "exception is a note" in x["msg"] for x in pl["problems"]))
        rec11.fm["exception"] = why
        rec11.path.write_text(render(rec11.fm, rec11.body), encoding="utf-8")
        rc, pl = say(["doctor"])
        expect("the doctor skips a finding's exception as it skips a value: a tree with and without it is clean", rc == 0 and say(["check"])[0] == 0)


def section_13():
    # a second reader's check kept on the finding: the record, the clearing, the view
    with tempfile.TemporaryDirectory() as t13:
        r13 = Path(t13)
        do_init(r13, build_parser().parse_args(["init", "--log", "LOG.md"]))
        tm13 = (r13 / "flow.toml").read_text(encoding="utf-8")
        wide = tm13.replace('forms = ["formal", "statistical", "peer-reviewed", "stated", "reference"]',
                            'forms = ["formal", "statistical", "peer-reviewed", "stated", "reference", "benchmark"]')
        assert wide != tm13
        (r13 / "flow.toml").write_text(wide + f'\n[evidence.resolvers]\nbenchmark = [{json.dumps(sys.executable)}, "bres.py"]\n', encoding="utf-8")
        (r13 / "bres.py").write_text('import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({"protocol": 1, "items": {t: {"ok": True} for t in req["items"]}}))\n',
                                     encoding="utf-8")
        (r13 / "papers").mkdir()
        (r13 / "papers" / "note.md").write_text("# Note\n\n## Row counts\n\nSix rows.\n\n## Other\n\nText.\n", encoding="utf-8")
        c13 = Config(r13)
        say = lambda argv, day=today, c=None: dispatched(c or c13, argv, today=day, as_json=True, quiet=True)
        read13 = lambda i: load_all(c13)[i]
        stated13, ref13, bench13 = "stated:papers/note.md#row-counts", "reference:https://example.org/a", "benchmark:run-1"
        k1 = say(["finding", "Six rows", "--summary", "Six rows.", "--evidence", stated13])[1]["created"][0]
        k2 = say(["finding", "A run", "--summary", "One run.", "--evidence", bench13, ref13])[1]["created"][0]
        k3 = say(["finding", "A link", "--summary", "A link.", "--evidence", ref13])[1]["created"][0]
        body13 = r13 / "read.md"
        body13.write_text("Opened the note whole.\n\nNot checked: the figure in the summary.\n", encoding="utf-8")
        expect("a finding minted carries no crosscheck, and the field is not in its keys", all("crosscheck" not in read13(i).fm for i in (k1, k2, k3)))
        expect("find --crosscheck none lists the standing findings with no record, and owed those of them with no machine-checked item",
               [r["id"] for r in say(["find", "--crosscheck", "none"])[1]["records"]] == [k1, k2, k3]
               and [r["id"] for r in say(["find", "--crosscheck", "owed"])[1]["records"]] == [k1, k3])
        k4 = say(["finding", "A proof", "--summary", "A proof.", "--evidence", "formal:Lib/Foo.lean#lemma_L"])[1]["created"][0]
        owed = lambda: [r["id"] for r in say(["find", "--crosscheck", "owed"])[1]["records"]]
        expect("a finding resting on `formal` is owed where no formal resolver is bound (no formal.toml at the root), the form being resolved by none",
               c13.resolvers["formal"][0] == [] and k4 in owed())
        c13.resolvers["formal"] = (["frm", "resolve", "--protocol"], "flow.toml's [evidence.resolvers]")
        expect("where the formal resolver is bound and not switched off, a finding resting on `formal` is machine-checked and not owed",
               k4 not in owed() and owed() == [k1, k3])
        c13.resolvers["formal"] = ([], "disabled in flow.toml's [evidence.resolvers]")
        expect("with `formal = []` it is owed again", k4 in owed())
        c13.resolvers["formal"] = ([], "no formal.toml at the root")
        rc, pl = say(["remove", k4, "--reason", "only here for the owed cases"])
        rc, pl = say(["crosscheck", k1, "--by", "a fresh reader"])
        expect("a crosscheck with no --body is refused, both being required", rc == 1 and "both required" in pl["problems"][0]["msg"] and "crosscheck" not in read13(k1).fm)
        rc, pl = say(["crosscheck", k1, "--body", str(body13)])
        expect("a crosscheck with no --by is refused", rc == 1 and "both required" in pl["problems"][0]["msg"])
        empty13 = r13 / "empty.md"
        empty13.write_text("\n", encoding="utf-8")
        rc, pl = say(["crosscheck", k1, "--by", "a fresh reader", "--body", str(empty13)])
        expect("an empty body is refused and nothing is written", rc == 1 and "empty" in pl["problems"][0]["msg"] and "crosscheck" not in read13(k1).fm)
        rc, pl = say(["crosscheck", k1, "--by", "two\nlines", "--body", str(body13)])
        expect("a --by of two lines is refused", rc == 1 and "one line" in pl["problems"][0]["msg"])
        rc, pl = say(["crosscheck", k1, "--by", "a fresh reader", "--body", str(body13)])
        r1 = read13(k1)
        expect("a crosscheck writes who and the day after the exception's place, and the file as a dated note",
               rc == 0 and r1["crosscheck"] == {"by": "a fresh reader", "date": today}
               and list(r1.fm)[list(r1.fm).index("references") + 1] == "crosscheck"
               and f"{today} \u2014 crosscheck by a fresh reader:\n\nOpened the note whole." in r1.body and "Not checked: the figure" in r1.body)
        expect("the check passes it, the doctor leaves it, and find --crosscheck none no longer lists it",
               say(["check"])[0] == 0 and say(["doctor"])[0] == 0 and [r["id"] for r in say(["find", "--crosscheck", "none"])[1]["records"]] == [k2, k3])
        expect("flow show prints the record", "crosscheck: read by a fresh reader, " + today in text_of(c13, ["show", k1]))
        rc, pl = say(["crosscheck", k1, "--by", "another reader", "--body", str(body13)])
        expect("a second read replaces the first and adds its note", rc == 0 and read13(k1)["crosscheck"]["by"] == "another reader" and read13(k1).body.count("crosscheck by") == 2)
        rc, pl = say(["crosscheck", "idea-0001", "--by", "x", "--body", str(body13)])
        expect("a crosscheck of no finding is refused", rc == 1)
        # --from: one object a line, all or none
        rows13 = r13 / "rows.jsonl"
        rows13.write_text(json.dumps({"id": k2, "by": "reader B", "body": "Opened the run.\n\nNot checked: the resolver."}) + "\n"
                          + json.dumps({"id": k3, "by": "reader B", "body": "Opened the link."}) + "\n", encoding="utf-8")
        rc, pl = say(["crosscheck", "--from", str(rows13)])
        expect("crosscheck --from writes every row, the body the note's text, each finding with its own note",
               rc == 0 and pl["changed"] == [k2, k3] and read13(k2)["crosscheck"]["by"] == "reader B" and "Not checked: the resolver." in read13(k2).body
               and "Opened the link." in read13(k3).body)
        for what, rows in (("a missing key", [{"id": k1, "by": "x"}]), ("an unknown key", [{"id": k1, "by": "x", "body": "b", "why": "y"}]),
                           ("a body that is no string", [{"id": k1, "by": "x", "body": 3}]), ("an empty body", [{"id": k1, "by": "x", "body": "  "}]),
                           ("an id twice", [{"id": k1, "by": "x", "body": "b"}, {"id": k1, "by": "y", "body": "b"}]),
                           ("an id that is no finding", [{"id": k1, "by": "x", "body": "b"}, {"id": "idea-0001", "by": "x", "body": "b"}])):
            before13 = read13(k1).body
            rows13.write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
            rc, pl = say(["crosscheck", "--from", str(rows13)])
            expect(f"planted: a rows file with {what} is refused whole, each bad row named, and nothing is written", rc == 1 and "row" in pl["problems"][0]["msg"] and read13(k1).body == before13)
        rows13.write_text("not json\n", encoding="utf-8")
        rc, pl = say(["crosscheck", "--from", str(rows13)])
        expect("a line that is no JSON is refused with its row number", rc == 1 and "row 1" in pl["problems"][0]["msg"])
        rc, pl = say(["crosscheck", "--from", str(rows13), k1])
        expect("--from takes no finding beside it", rc == 1 and "beside it" in pl["problems"][0]["msg"])
        # the clearing: title, summary, evidence; a path's move keeps it
        def reread(i):
            say(["crosscheck", i, "--by", "reader C", "--body", str(body13)])
            return read13(i)["crosscheck"]
        folded13 = f"Crosscheck of {today} by reader C cleared."
        for what, argv, said in (("a title set", ["set", k1, "title", "Seven rows"], folded13),
                                 ("a summary set", ["set", k1, "summary", "Seven rows, at most."], f"{today} \u2014 crosscheck of {today} by reader C cleared: the summary changed; it read: "),
                                 ("an item added", ["evidence", k1, ref13], f"crosscheck of {today} by reader C cleared: evidence added: `{ref13}`"),
                                 ("an item replaced", ["evidence", k1, "--replace", ref13, "reference:https://example.org/b"], folded13),
                                 ("an item retired", ["evidence", k1, "--retire", "reference:https://example.org/b", "--reason", "gone"], folded13)):
            reread(k1)
            rc, pl = say(argv)
            r1 = read13(k1)
            expect(f"{what} clears the crosscheck, reports it in the output and leaves a dated line saying what changed",
                   rc == 0 and "crosscheck" not in r1.fm and pl["crosschecks_cleared"] == [{"id": k1, "date": today}]
                   and said in r1.body.rsplit("\n\n", 1)[-1] and ("cleared:" not in r1.body.rsplit("\n\n", 1)[-1]) == (said == folded13))
        reread(k1)
        out13 = text_of(c13, ["set", k1, "summary", "Eight rows."])
        expect("the output says `crosscheck of DATE cleared`", f"crosscheck of {today} cleared: {k1}" in out13)
        reread(k1)
        rc, pl = say(["set", k1, "summary", "Eight rows."])
        expect("a set that changes nothing keeps the crosscheck", rc == 0 and read13(k1)["crosscheck"]["by"] == "reader C" and pl["crosschecks_cleared"] == [])
        rc, pl = say(["set", k1, "value", "high"])
        expect("a value set, a tag and a note keep it, none of them touching the claim",
               rc == 0 and say(["tag", k1, "+x"])[0] == 0 and say(["note", k1, "--body", str(body13)])[0] == 0 and "crosscheck" in read13(k1).fm)
        rows13.write_text(json.dumps({"id": k1, "field": "title", "value": "Nine rows"}) + "\n" + json.dumps({"id": k1, "field": "title", "value": "Ten rows"}) + "\n"
                          + json.dumps({"id": k2, "field": "value", "value": "low"}) + "\n", encoding="utf-8")
        reread(k2)
        rc, pl = say(["set", "--from", str(rows13)])
        expect("set --from clears it once for a record whose rows changed the title, and keeps it where a row changed nothing of the claim",
               rc == 0 and pl["crosschecks_cleared"] == [{"id": k1, "date": today}] and "crosscheck" not in read13(k1).fm and "crosscheck" in read13(k2).fm)
        reread(k2)
        reread(k3)
        rows13.write_text(json.dumps({"id": k2, "evidence": ["reference:https://example.org/c"]}) + "\n", encoding="utf-8")
        rc, pl = say(["evidence", "--from", str(rows13)])
        expect("evidence --from clears the crosscheck of the findings it adds to and no other",
               rc == 0 and pl["crosschecks_cleared"] == [{"id": k2, "date": today}] and "crosscheck" not in read13(k2).fm and "crosscheck" in read13(k3).fm)
        reread(k2)
        rows13.write_text(json.dumps({"id": k2, "old": "reference:https://example.org/c", "new": "reference:https://example.org/d"}) + "\n", encoding="utf-8")
        rc, pl = say(["evidence", "--replace-from", str(rows13)])
        expect("evidence --replace-from clears it", rc == 0 and pl["crosschecks_cleared"] == [{"id": k2, "date": today}] and "crosscheck" not in read13(k2).fm)
        say(["evidence", k2, "reference:https://example.org/g"])
        reread(k2)
        rows13.write_text(json.dumps({"id": k2, "old": "reference:https://example.org/g", "reason": "gone"}) + "\n", encoding="utf-8")
        rc, pl = say(["evidence", "--retire-from", str(rows13)])
        expect("evidence --retire-from clears it", rc == 0 and pl["crosschecks_cleared"] == [{"id": k2, "date": today}] and "crosscheck" not in read13(k2).fm)
        reread(k2)
        reread(k3)
        rc, pl = say(["evidence", "--move", "reference:https://example.org/d", "reference:https://example.org/e"])
        expect("a path's move keeps the crosscheck, and so does --move-from: the items are the same ones elsewhere",
               rc == 0 and pl["replaced"] == 1 and pl["crosschecks_cleared"] == [] and read13(k2)["crosscheck"]["by"] == "reader C" and "crosscheck of" not in read13(k2).body.split("example.org/e")[-1])
        rows13.write_text(json.dumps({"old": "reference:https://example.org/e", "new": "reference:https://example.org/f"}) + "\n", encoding="utf-8")
        rc, pl = say(["evidence", "--move-from", str(rows13)])
        expect("--move-from keeps it too", rc == 0 and pl["replaced"] == 1 and "crosscheck" in read13(k2).fm and say(["check"])[0] == 0)
        # planted: a record the check cannot read
        rec13 = read13(k3)
        rec13.fm["crosscheck"] = "reader C"
        rec13.path.write_text(render(rec13.fm, rec13.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: a crosscheck that is no who-and-day fails V3", rc == 1 and any(x["code"] == "V3" and x["id"] == k3 and "crosscheck is who read" in x["msg"] for x in pl["problems"]))
        rec13.fm["crosscheck"] = {"by": "reader C", "date": "2999-01-01"}
        rec13.path.write_text(render(rec13.fm, rec13.body), encoding="utf-8")
        rc, pl = say(["check"])
        expect("planted: a crosscheck dated in the future fails V20", rc == 1 and any(x["code"] == "V20" and x["id"] == k3 for x in pl["problems"]))
        rec13.fm.pop("crosscheck")
        rec13.path.write_text(render(rec13.fm, rec13.body), encoding="utf-8")
        expect("a finding with no crosscheck at all fails nothing", say(["check"])[0] == 0)
        # a removed finding is no one's to read
        say(["remove", k3, "--reason", "planted"])
        rc, pl = say(["crosscheck", k3, "--by", "x", "--body", str(body13)])
        expect("a removed finding takes no crosscheck and is not listed as owing one", rc == 1 and k3 not in [r["id"] for r in say(["find", "--crosscheck", "none"])[1]["records"]])
        # flow state's first line names the script's version, after the parameters
        c13.script_version = "v9.9.9"
        expect("flow state's first line ends with the script's version, the parameters before it as they were",
               state_lines(c13, recs=load_all(c13), today=today)[0][0].startswith("flow.toml: title \u2264 100 characters")
               and state_lines(c13, recs=load_all(c13), today=today)[0][0].endswith("(0 = no limit); flow script v9.9.9")
               and say(["state"])[1]["script_version"] == "v9.9.9")
        c13.script_version = None
        expect("with no version known the line is as it was", state_lines(c13, recs=load_all(c13), today=today)[0][0].endswith("(0 = no limit)"))


def section_14():
    # the card's face: `place` and `lines` from one function, `flow table`, and the manifest's `card`, `home` and routes
    with tempfile.TemporaryDirectory() as t9:
        r9 = Path(t9)
        do_init(r9, build_parser().parse_args(["init", "--log", "LOG.md"]))
        toml9 = (r9 / "flow.toml").read_text(encoding="utf-8")
        (r9 / "flow.toml").write_text(re.sub(r"(?m)^agent = \d+\nowner = \d+$", "mentor = 2\nagent = 4\nowner = 0", toml9, count=1), encoding="utf-8")  # three hands, the file's order
        c9 = Config(r9)
        d0, d3, d9 = "2026-11-13", "2026-11-10", "2026-11-04"
        (r9 / "res.md").write_text("Done.\n")
        say = lambda argv, day=d0, c=None: dispatched(c or c9, argv, today=day, as_json=True, quiet=True)
        made = lambda argv, day=d0: say(argv, day)[1]["created"][0]
        by9 = lambda i, day=d0: next(r for r in say(["find", "--id", i], day)[1]["records"])
        lines9 = lambda i, day=d0: {x["label"]: x["text"] for x in by9(i, day)["lines"]}
        g1 = made(["goal", "Know every street tree's health by spring"])
        d1 = made(["direction", "Sample by street segment"])
        g2 = made(["goal", "A goal nobody serves yet"])
        # ideas: fresh, and consumed, which produced a question and a task
        i_fresh = made(["idea", "Photos could date the leaf drop", "--value", "high", "--for", "agent"])
        i_made = made(["idea", "Street age may predict canopy loss"])
        i_gone = made(["idea", "Plant a species mix by postcode"])
        # questions: serving, blocked (a record, a date and words, the date past one), parked, held, answered
        q_serves = made(["question", "Does a photo agree with the crew's count?", "--serves", g1, "--serves", d1, "--size", "medium", "--value", "high", "--ref", i_made])
        t_for = made(["task", "Photograph the old trees of one street", "--ref", q_serves, "--size", "small", "--due", "2026-11-20", "--for", "owner"])
        q_block = made(["question", "How many trees are missing from the inventory?", "--serves", g1, "--for", "agent"])
        say(["block", q_block, "--on", t_for, "--on", "2026-12-01", "--on", "2026-11-10", "--on", "the parks office's permit", "--reason", "Needs the street photos and the permit."], d9)
        q_park = made(["question", "Is the old street list complete?", "--for", "owner"])
        say(["park", q_park, "--reason", "Waits on the new export.", "--revival", "The export lands."])
        q_held = made(["question", "Which species lose the most canopy?", "--for", "agent"])
        say(["draw", q_held, "--owner", "agent"], d3)
        q_plain = made(["question", "A question that serves nothing"])
        q_done = made(["question", "Does the photo method work on evergreens?", "--for", "owner"])
        (r9 / "papers").mkdir(exist_ok=True)
        (r9 / "papers" / "note.md").write_text("# Note\n\n## Note\n\nEvergreens keep their leaves.\n")
        f_ans = made(["finding", "The photo method fails on evergreens", "--evidence", "reference:https://example.org/evergreens", "--evidence", "stated:papers/note.md#note", "--ref", q_done, "--answers", q_done])
        made(["task", "A task with nothing to say"])
        t_held = made(["task", "Count the missing trees on one road", "--for", "agent"])
        say(["draw", t_held, "--owner", "agent"], d0)
        t_done = made(["task", "Export the inventory"])
        say(["draw", t_done, "--owner", "agent"])
        say(["make", t_done, "--resolution", str(r9 / "res.md")])
        t_abort = made(["task", "Fly the canopy with a drone", "--for", "agent"])
        say(["draw", t_abort, "--owner", "agent"])
        say(["abort", t_abort, "--reason", "Not allowed over the harbour."])
        made(["task", "A task for the next question", "--ref", i_made])
        say(["remove", i_gone, "--reason", "Unrelated."])
        i_made_q = made(["question", "Whether street age predicts loss", "--ref", i_made, "--serves", g1, "--for", "owner"])
        say(["consume", i_made])
        # place: where the card is, in words
        place9 = lambda i, day=d0: by9(i, day)["place"]
        expect("place: a held card is its holder and the days since drawn, `today` for none, `1 day` and `N days` otherwise",
               place9(q_held) == "agent, 3 days" and place9(t_held) == "agent, today" and place9(q_held, "2026-11-11") == "agent, 1 day")
        expect("place: a live card in no hand is its owner's deck or the common deck, a closed one its pile",
               place9(q_park) == "owner's deck" and place9(q_plain) == "common deck" and place9(i_fresh) == "agent's deck"
               and place9(t_done) == "discard pile" and place9(q_done) == "discard pile" and place9(t_abort) == "graveyard" and place9(i_gone) == "graveyard")
        expect("place: null for a finding, a goal and a direction, which are no cards", all(by9(i)["place"] is None for i in (f_ans, g1, d1)))
        # lines: each label where it holds something, in the brief's order, and absent where nothing
        w = lines9(q_block)
        expect("lines waits: each item of the block that holds today, a record by its title, a date and words as written, then the reason; a date reached is not named",
               list(w) == ["waits", "serves"] and w["waits"] == "Photograph the old trees of one street; 2026-12-01; the parks office's permit \u2014 Needs the street photos and the permit."
               and "2026-11-01" not in w["waits"])
        expect("lines parked: the reason", lines9(q_park) == {"parked": "Waits on the new export."})
        expect("lines due and for: a task's due date, and the questions it references by title",
               lines9(t_for) == {"due": "2026-11-20", "for": "Does a photo agree with the crew's count?"})
        t_back = made(["task", "Count the street's trees by hand", "--size", "small"])
        q_back = made(["question", "How many trees does the street hold?", "--ref", t_back])
        expect("planted: lines for reads a connection from the question's side: a question referencing a task that references nothing is the task's for line",
               by9(t_back)["references"] == [] and lines9(t_back) == {"for": "How many trees does the street hold?"} and by9(q_back)["references"] == [t_back])
        expect("lines serves: a question's goals and directions by title, in the order written; the labels stand in order",
               lines9(q_serves) == {"serves": "Know every street tree's health by spring; Sample by street segment"}
               and [x["label"] for x in by9(q_serves)["lines"]] == ["serves"])
        expect("lines answered by and answers: the finding's title on the question, the question's title on the finding, and the finding's evidence forms",
               lines9(q_done) == {"answered by": "The photo method fails on evergreens"}
               and lines9(f_ans) == {"answers": "Does the photo method work on evergreens?", "evidence": "reference, stated"})
        expect("lines fresh: an open idea that produced nothing; produced: the titles of what a consumed idea made",
               lines9(i_fresh) == {"fresh": "it has produced nothing yet"} and lines9(i_made) == {"produced": "Does a photo agree with the crew's count?; A task for the next question; Whether street age predicts loss"})
        expect("lines served by: the open questions a goal or a direction has, none where there are none",
               lines9(g1) == {"served by": "3 open questions"} and lines9(d1) == {"served by": "1 open question"} and lines9(g2) == {})
        expect("lines: a record with nothing to say has none, and a removed idea neither fresh nor produced",
               by9(q_plain)["lines"] == [] and by9(i_gone)["lines"] == [])
        expect("a ranked, held card carries both keys under `show` as under `find`",
               all("place" in x and "lines" in x for x in say(["show", t_for])[1]["records"]))
        # the table: three hands, the goals and the directions, decks, the common deck and two piles, in the order of the brief
        zs = say(["table"])[1]["zones"]
        expect("flow table: a hand for each owner but `agent` in the file's order and then `agent`'s, the goals and the directions of the board, the decks in the same order, the common deck, the discard pile, the graveyard",
               [(z["kind"], z["owner"], z["title"]) for z in zs] == [
                   ("hand", "mentor", "mentor's hand"), ("hand", "owner", "owner's hand"), ("hand", "agent", "agent's hand"),
                   ("board", None, "the goals"), ("board", None, "the directions"),
                   ("deck", "mentor", "mentor's deck"), ("deck", "owner", "owner's deck"), ("deck", "agent", "agent's deck"),
                   ("deck", None, "the common deck"), ("pile", None, "the discard pile"), ("pile", None, "the graveyard")]
               and all(list(z) == ["kind", "owner", "title", "count", "note", "room", "find", "cards"] for z in zs))
        zone = lambda title, top=None: next(z for z in say(["table"] + (["--top", str(top)] if top else []))[1]["zones"] if z["title"] == title)
        h_men, h_own, h_ag = zone("mentor's hand"), zone("owner's hand"), zone("agent's hand")
        expect("a hand with a limit says `N of L` and its room, an empty one too; a hand with no limit says `N held, no limit` and no room",
               (h_men["note"], h_men["room"], h_men["count"], h_men["cards"]) == ("0 of 2", 2, 0, [])
               and (h_ag["note"], h_ag["room"], h_ag["count"]) == ("2 of 4", 2, 2) and (h_own["note"], h_own["room"], h_own["count"]) == ("0 held, no limit", None, 0))
        for n in range(1, 5):
            made(["task", f"Common task {n}"], f"2026-11-0{n}")
        c_rank = made(["task", "A late ranked common task"])
        c_rank2 = made(["task", "An earlier ranked common task"])
        say(["rank", "--set", q_held, t_for, c_rank2, c_rank])
        # a hand: its cards by rank and then the unranked by drawn
        say(["draw", q_plain, "--owner", "owner"], d9)
        say(["draw", t_for, "--owner", "owner"], d3)
        h_ag, h_own = zone("agent's hand"), zone("owner's hand")
        expect("a hand lists all its cards, the ranked by rank and then the unranked by drawn, each as `flow find --json` gives it",
               [c["id"] for c in h_ag["cards"]] == [q_held, t_held] and [c["id"] for c in h_own["cards"]] == [t_for, q_plain]
               and h_own["note"] == "2 held, no limit" and h_own["cards"][0]["place"] == "owner, 3 days" and h_own["cards"][1]["place"] == "owner, 9 days"
               and h_own["cards"][0] == by9(t_for))
        # a deck: the ranked by rank, then the unranked oldest first, the top five, `N` in all, whatever the standing
        com = zone("the common deck")
        ids = [c["id"] for c in com["cards"]]
        expect("a deck shows its top five by default, the ranked first by rank, then the unranked oldest first, and counts every card of it",
               len(ids) == 5 and ids[:2] == [c_rank2, c_rank] and [by9(i)["rank"] for i in ids[:2]] == [3, 4] and com["count"] == len(say(["find", "--deck", "common"])[1]["records"]) and com["count"] > 5
               and [by9(i)["created"] for i in ids[2:]] == sorted(by9(i)["created"] for i in ids[2:]))
        expect("the common deck's note says what is on the ranked list before the standings, each count of a standing that holds a card",
               re.fullmatch(r"2 on the ranked list, \d+ ready", com["note"]) is not None)
        expect("--top N cuts a deck to N, the count staying whole; a hand and a pile are no deck's to cut",
               len(zone("the common deck", 2)["cards"]) == 2 and zone("the common deck", 2)["count"] == com["count"]
               and len(zone("the common deck", 50)["cards"]) == com["count"] and len(zone("owner's hand", 1)["cards"]) == 2
               and zone("the graveyard", 1)["cards"] == [])
        rc, pl = say(["table", "--top", "0"])
        expect("--top below 1 is refused", rc == 1 and "--top 0" in pl["problems"][0]["msg"])
        od = zone("owner's deck")
        expect("an owner's deck lists its cards in the same order, with the standings of all of them counted",
               od["count"] == 2 and re.fullmatch(r"1 ready, 1 parked", od["note"]) is not None and od["room"] is None)
        goals9, dirs9 = zone("the goals"), zone("the directions")
        expect("the board's zones hold every open goal and every open direction, the oldest first, each as `flow find --json` gives it, with no room; `--top` cuts neither",
               [c["id"] for c in goals9["cards"]] == [g1, g2] and [c["id"] for c in dirs9["cards"]] == [d1] and goals9["cards"][0] == by9(g1)
               and (goals9["count"], goals9["note"], goals9["room"], dirs9["count"], dirs9["note"], dirs9["room"]) == (2, "2 open", None, 1, "1 open", None)
               and {x["label"]: x["text"] for x in goals9["cards"][0]["lines"]} == {"served by": "3 open questions"}
               and len(zone("the goals", 1)["cards"]) == 2 and zone("the goals", 1)["count"] == 2)
        discard, grave = zone("the discard pile"), zone("the graveyard")
        expect("a pile holds no cards and says what it holds, by state",
               (discard["cards"], discard["count"], discard["note"]) == ([], 3, "1 done, 1 answered, 1 consumed")
               and (grave["cards"], grave["count"], grave["note"]) == ([], 2, "1 aborted, 1 removed"))
        # each zone's `find` selects exactly the zone's cards
        def via(find):
            argv = ["find"]
            for k, v in find.items():
                argv += ["--" + k] + ([] if v is True else [v])
            return sorted(r["id"] for r in say(argv)[1]["records"])
        zs = say(["table"])[1]["zones"]
        expect("each zone's `find` is flags `flow find` takes, and selects exactly the zone's `count` cards, the shown ones among them",
               all(len(via(z["find"])) == z["count"] and {c["id"] for c in z["cards"]} <= set(via(z["find"])) for z in zs)
               and [z["find"] for z in zs] == [{"held": True, "owner": "mentor"}, {"held": True, "owner": "owner"}, {"held": True, "owner": "agent"},
                                               {"type": "goal", "state": "open"}, {"type": "direction", "state": "open"},
                                               {"deck": "mentor"}, {"deck": "owner"}, {"deck": "agent"}, {"deck": "common"}, {"pile": "discard"}, {"pile": "graveyard"}])
        txt = text_of(c9, ["table", "--top", "2"])
        expect("flow table in text: a heading for each zone with its note, and a line for each card shown",
               txt.count(" \u2014 ") >= 11 + sum(len(z["cards"]) for z in say(["table", "--top", "2"])[1]["zones"])
               and "mentor's hand \u2014 0 of 2; room for 2" in txt and "the graveyard \u2014 1 aborted, 1 removed" in txt
               and f"the goals \u2014 2 open\n  {g1} \u2014 Know every street tree's health by spring (goal, open)\n  {g2} \u2014" in txt
               and f"the directions \u2014 1 open\n  {d1} \u2014 Sample by street segment (direction, open)\nmentor's deck" in txt
               and f"{c_rank2} \u2014 An earlier ranked common task (task, ready, rank 3)" in txt and "cards, the top 2 shown" in txt)
        # a board zone with none: still printed, its note saying none is set; a goal reached leaves the open ones
        with tempfile.TemporaryDirectory() as t9e:
            r9e = Path(t9e)
            do_init(r9e, build_parser().parse_args(["init", "--log", "LOG.md"]))
            ce = Config(r9e)
            zbe = [z for z in dispatched(ce, ["table"], today=d0, as_json=True, quiet=True)[1]["zones"] if z["kind"] == "board"]
            txte = text_of(ce, ["table"])
            expect("a board zone with no record is still there: `none set`, no cards, no room, its `find` selecting nothing; the text prints its heading as a hand's",
                   [(z["title"], z["count"], z["note"], z["room"], z["cards"]) for z in zbe] == [("the goals", 0, "none set", None, []), ("the directions", 0, "none set", None, [])]
                   and "the goals \u2014 none set\nthe directions \u2014 none set\nowner's deck" in txte
                   and dispatched(ce, ["find", "--type", "goal", "--state", "open"], today=d0, as_json=True, quiet=True)[1]["records"] == [])
        say(["reach", g2, "--reason", "done"])
        expect("a goal reached leaves the goals' zone, which counts the open ones",
               [c["id"] for c in zone("the goals")["cards"]] == [g1] and zone("the goals")["note"] == "1 open")
        # the manifest: card, home, the routes and the navigation
        pm = pages_manifest(c9)
        routes9 = {r["path"]: r for r in pm["routes"]}
        card9 = pm["card"]
        expect("the manifest's card: the paths into a record, the faces, the standing, the place and the lines, the link, and the meters built from the bindings",
               card9["id"] == "id" and card9["title"] == "title" and card9["summary"] == "summary" and card9["tags"] == "tags" and card9["rank"] == "rank"
               and card9["label"] == "type" and card9["faces"] == {t: t for t in TYPES} and card9["standing"] == ["standing", "state"]
               and card9["body"] == "body" and card9["place"] == "place" and card9["lines"] == "lines" and card9["link"] == "/flow/r/{id}"
               and card9["meters"] == [{"label": "value", "field": "value", "scale": ["low", "medium", "high"], "kinds": ["idea", "question", "task", "finding"], "frame": True},
                                       {"label": "effort", "field": "size", "scale": ["small", "medium", "large"], "kinds": ["question", "task"]}])
        (r9 / "flow.toml").write_text((r9 / "flow.toml").read_text(encoding="utf-8").replace('values = ["low", "medium", "high"]', 'values = ["a", "b", "c", "d"]')
                                      + "\n", encoding="utf-8")
        expect("the meters' scales follow the project's bindings: [card] values for the value, [question] sizes for the effort",
               pages_manifest(Config(r9))["card"]["meters"][0]["scale"] == ["a", "b", "c", "d"] and pages_manifest(Config(r9))["card"]["meters"][1]["scale"] == ["small", "medium", "large"])
        expect("the manifest's protocol is 1, its workspace Research, and it declares a face for each kind, the word, a sign and a colour of the dashboard's palette",
               pm["protocol"] == 1 and pm["workspace"] == "Research" and list(pm["faces"]) == list(TYPES)
               and all(set(f) == {"word", "sign", "colour"} and f["word"] == k.capitalize() for k, f in pm["faces"].items())
               and len({f["colour"] for f in pm["faces"].values()}) == 6 and len({f["sign"] for f in pm["faces"].values()}) == 6
               and {k: (f["sign"], f["colour"]) for k, f in pm["faces"].items()} == {"idea": ("bulb", "violet"), "question": ("query", "blue"), "task": ("check", "teal"),
                                                                                       "finding": ("gem", "brick"), "goal": ("flag", "ink"), "direction": ("compass", "bronze")}
               and all(card9["faces"][t] in pm["faces"] for t in TYPES))
        expect("the manifest's home is /flow, the table, and the index moves to /flow/index",
               pm["home"] == "/flow" and routes9["/flow"]["view"] == "table" and routes9["/flow"]["run"] == ["table"] and routes9["/flow"]["list"] == "/flow/list"
               and routes9["/flow/index"]["run"] == ["index", "--print"] and routes9["/flow/index"]["view"] == "markdown")
        lst9 = routes9["/flow/list"]
        choices = {p["name"]: p["choices"] for p in lst9["params"] if isinstance(p, dict)}
        expect("the list's params type, value, deck and pile are given as {name, choices}, the others stay words",
               list(choices) == ["type", "value", "deck", "pile"] and choices["type"] == list(TYPES) and choices["value"] == ["low", "medium", "high", "none"]
               and choices["deck"] == ["mentor", "owner", "agent", "common"] and choices["pile"] == ["discard", "graveyard"]
               and all(isinstance(p, str) for p in lst9["params"] if not isinstance(p, dict)) and "owner" in lst9["params"] and "held" in lst9["flags"])
        expect("the directions route lists the open directions as a find of them",
               routes9["/flow/directions"]["view"] == "list" and routes9["/flow/directions"]["run"] == ["find", "--type", "direction", "--state", "open"])
        expect("the navigation: Table, Ideas, Questions, Tasks, Findings, Goals, Directions, Index, Artifacts, Tags, Balance, Check",
               [n["label"] for n in pm["nav"]] == ["Table", "Ideas", "Questions", "Tasks", "Findings", "Goals", "Directions", "Index", "Artifacts", "Tags", "Balance", "Check"]
               and pm["nav"][0]["path"] == "/flow" and pm["nav"][7]["path"] == "/flow/index")
        expect("a record's page asks for the links as refs, each {id, title, type}, the type the kind of the record the id names",
               all(set(x) == {"id", "title", "type"} for x in say(["show", q_serves])[1]["links"]["serves"])
               and all(x["type"] in TYPES for x in say(["show", q_serves])[1]["links"]["serves"])
               and refs({}, ["task-0009"]) == [{"id": "task-0009", "title": None, "type": None}])


def section_15():
    # `flow set --from FILE`: many sets in one run, each row validated and applied as a single `flow set` is
    with tempfile.TemporaryDirectory() as t8:
        r8 = Path(t8)
        do_init(r8, build_parser().parse_args(["init", "--log", "LOG.md"]))
        c8 = Config(r8)
        say8 = lambda argv, **kw: dispatched(c8, argv, today=today, as_json=True, quiet=True, **kw)
        tree8 = lambda: {x: x.read_text(encoding="utf-8") for x in sorted((r8 / "records").rglob("*.md"))}
        ids8 = [say8(["idea", f"Street trees, block {n}", "--summary", f"Shade on block {n}."])[1]["created"][0] for n in range(1, 7)]
        i1, i2, i3, i4, i5, i6 = ids8
        say8(["set", i6, "summary", "none"])
        rows = r8 / "rows.jsonl"

        def batch(lines, **kw):
            rows.write_text("".join(json.dumps(x) + "\n" if not isinstance(x, str) else x + "\n" for x in lines), encoding="utf-8")
            return say8(["set", "--from", str(rows)], **kw)

        def row(id_, field, value, **more):
            return {"id": id_, "field": field, "value": value, **more}

        # a single set of the same, for the rows to be read against
        say8(["set", i5, "title", "Shade by species", "--note", "shorter"])
        single_body = load_all(c8)[i5].body
        counts = {"load": 0, "index": 0}
        real_load, real_index = load_all, render_index

        def counting_load(*a, **kw):
            counts["load"] += 1
            return real_load(*a, **kw)

        def counting_index(*a, **kw):
            counts["index"] += 1
            return real_index(*a, **kw)

        over = "t" * 101
        first = [row(i1, "title", "Shade by species", **{"note": "shorter"}), row(i1, "summary", "Which species shade block 1."),
                 row(i2, "value", "high"), row(i2, "summary", "Shade on block 2, by species."),
                 row(i3, "title", over), row(i3, "value", "low"),
                 row(i4, "title", "Shade, block 4"), row(i4, "summary", "s" * 501),
                 row(i6, "title", "Block 6 shade", to_summary=True),
                 row(i5, "title", "Shade by species", note="shorter")]
        index_before = (r8 / "records" / "INDEX.md").read_text(encoding="utf-8") if (r8 / "records" / "INDEX.md").is_file() else ""
        globals()["load_all"], globals()["render_index"] = counting_load, counting_index
        try:
            rc, p = batch(first)
        finally:
            globals()["load_all"], globals()["render_index"] = real_load, real_index
        recs8 = load_all(c8)
        expect("planted: a file of several records is applied row by row and exits 1 where a row was refused; the closing counts and the records changed",
               rc == 1 and p["written"] == 7 and p["unchanged"] == 1 and len(p["refused"]) == 2 and sorted(p["changed"]) == sorted([i1, i2, i3, i4, i6])
               and recs8[i1]["title"] == "Shade by species" and recs8[i1]["summary"] == "Which species shade block 1."
               and recs8[i2]["value"] == "high" and recs8[i2]["summary"] == "Shade on block 2, by species." and recs8[i4]["title"] == "Shade, block 4")
        expect("planted: an over-limit title among good rows is refused with the row's number, id, field and the single set's words, and the good rows around it are written",
               [(x["row"], x["id"], x["field"]) for x in p["refused"] if x["row"] == 5] == [(5, i3, "title")]
               and "101 characters" in [x for x in p["refused"] if x["row"] == 5][0]["msg"] and recs8[i3]["title"] == "Street trees, block 3"
               and recs8[i3]["value"] == "low")
        expect("planted: a title and a summary of one record with the summary refused leave the record half written, and `half` names it, "
               "as it names the record whose title was refused beside a value written",
               p["half"] == [i3, i4] and [x["row"] for x in p["refused"] if x["id"] == i4] == [8] and recs8[i4]["summary"] == "Shade on block 4.")
        expect("a row is validated and applied as a single `flow set` is: the title's note in its code span and `to_summary` alike, a value that stands unchanged and noteless",
               recs8[i1].body.replace("block 1", "block 5") == single_body and recs8[i6]["summary"] == "Street trees, block 6" and "title set" not in recs8[i6].body
               and recs8[i5].body == single_body and recs8[i5]["title"] == "Shade by species")
        expect("the tree is read once, the index rendered and written once, at the end",
               counts == {"load": 1, "index": 1} and (r8 / "records" / "INDEX.md").read_text(encoding="utf-8") != index_before
               and (r8 / "records" / "INDEX.md").read_text(encoding="utf-8") == real_index(c8, recs8))
        before = tree8()
        rc, p = batch(first)
        expect("planted: a second run of the same file writes nothing: every row that stood is unchanged and noteless, the two refused are refused again, no record and no index written",
               rc == 1 and p["written"] == 0 and p["unchanged"] == 8 and [x["row"] for x in p["refused"]] == [5, 8] and p["changed"] == []
               and p["half"] == [] and p["index"] is None and tree8() == before)
        expect("rows of one record are applied in the file's order, each read against what the rows before it wrote",
               batch([row(i1, "title", "First"), row(i1, "title", "Second"), row(i1, "title", "First")])[1]["written"] == 3
               and load_all(c8)[i1]["title"] == "First" and load_all(c8)[i1].body.count("title set; it read:") == 4)
        # a line that is not JSON, a row missing a key, naming an unknown id, a field that is none, a key it does not know: each a refused row, none stops the run
        lines = ["this is not JSON", "[1, 2]", json.dumps({"id": i2}), json.dumps(row(i2, "title", None)), json.dumps({**row(i2, "value", "low"), "colour": "red"}),
                 json.dumps(row(i2, "value", "low", to_summary="yes")), json.dumps(row("idea-0099", "title", "None such")), json.dumps(row(i2, "colour", "red")),
                 json.dumps(row(i2, "value", "enormous")), json.dumps(row(i2, "title", "none")), "", json.dumps(row(i2, "value", "low"))]
        rc, p = batch(lines)
        expect("planted: a line that is not JSON, a row missing a key or of the wrong type, or naming an unknown id or field is a refused row like any other, and the run goes on to the row after",
               rc == 1 and p["written"] == 1 and [x["row"] for x in p["refused"]] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
               and "not valid JSON" in p["refused"][0]["msg"] and p["refused"][0]["id"] is None and "JSON object" in p["refused"][1]["msg"]
               and p["refused"][2]["msg"].startswith('the row has no "field": a row is') and p["refused"][2]["id"] == i2
               and p["refused"][6]["msg"] == "idea-0099 does not exist" and p["refused"][6]["id"] == "idea-0099"
               and "set takes one of" in p["refused"][7]["msg"] and "value takes one of" in p["refused"][8]["msg"] and "a title is never empty" in p["refused"][9]["msg"]
               and load_all(c8)[i2]["value"] == "low")
        # standard input: `-`
        had_stdin = sys.stdin
        sys.stdin = io.StringIO(json.dumps(row(i2, "value", "medium")) + "\n")
        try:
            rc, p = say8(["set", "--from", "-"])
        finally:
            sys.stdin = had_stdin
        expect("`--from -` reads the rows from the standard input", rc == 0 and p["written"] == 1 and load_all(c8)[i2]["value"] == "medium")
        rc, p = say8(["set", "--from", str(r8 / "nowhere.jsonl")])
        expect("a rows file that is not there is refused whole", rc == 1 and "not found" in p["problems"][0]["msg"])
        for argv in (["set", i1, "title", "x", "--from", str(rows)], ["set", "--from", str(rows), "--note", "x"], ["set", i1], ["set"]):
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    dispatched(c8, argv, today=today, as_json=True, quiet=True)
                usage = False
            except SystemExit as e:
                usage = e.code == 2
            expect(f"`flow set` takes ID FIELD VALUE or --from FILE, not both and not neither ({' '.join(argv[:3])})", usage)
        i7 = say8(["idea", "Block seven", "--summary", "Shade on block 7."])[1]["created"][0]
        say8(["set", i7, "summary", "none"])
        rc, p = batch([row(i7, "title", "Block seven", to_summary=True)])
        expect("a title that stands, its row asking for the summary too, writes the summary where the record has none",
               rc == 0 and p["written"] == 1 and load_all(c8)[i7]["summary"] == "Block seven" and "title set" not in load_all(c8)[i7].body)
        before, calls, real_whole, real_replace = tree8(), [], write_whole, os.replace

        def failing_whole(path, text):
            calls.append(path)
            if len(calls) == 2:
                raise OSError("no space left")
            return real_whole(path, text)

        def failing_replace(src, dst):
            raise OSError("no rename")

        globals()["write_whole"] = failing_whole
        try:
            batch([row(i1, "value", "low"), row(i2, "value", "low")])
            broke = False
        except OSError:
            broke = True
        finally:
            globals()["write_whole"] = real_whole
        expect("planted: a write that fails halfway through the batch leaves every record as it was", broke and tree8() == before and not list((r8 / "records").rglob("*.tmp")))
        os.replace = failing_replace
        try:
            write_whole(r8 / "records" / "ideas" / "probe.md", "x")
            broke = False
        except OSError:
            broke = True
        finally:
            os.replace = real_replace
        expect("planted: a whole-file write that fails leaves no temporary file behind", broke and not list((r8 / "records").rglob("*.tmp")) and tree8() == before)
        if shutil.which("markdownlint"):
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            before = tree8()
            rc, p = batch([row(i1, "value", "high"), row(i2, "title", "Block 2 shade", note="see <b>this</b>"), row(i2, "value", "none"), row(i3, "value", "high")])
            now = tree8()
            changed_files = [x.name for x in now if now[x] != before[x]]
            expect("planted: a record whose lint fails is put back whole with all its rows refused with the lint's line, the other records written",
                   rc == 1 and p["written"] == 2 and [(x["row"], x["id"], x["field"]) for x in p["refused"]] == [(2, i2, "title"), (3, i2, "value")]
                   and all("MD033" in x["msg"] and f"{i2}-" in x["msg"] for x in p["refused"]) and p["half"] == []
                   and sorted(n for n in changed_files if n.startswith("idea-")) == sorted(x.name for x in now if x.name.startswith((i1, i3)))
                   and sorted(p["changed"]) == sorted([i1, i3])
                   and load_all(c8)[i2]["value"] == "medium" and load_all(c8)[i2]["title"] == "Street trees, block 2" and load_all(c8)[i1]["value"] == "high"
                   and not list((r8 / "records").rglob("*.tmp")))
            expect("a put-back record stays out of the index",
                   (r8 / "records" / "INDEX.md").read_text(encoding="utf-8") == real_index(c8, load_all(c8)) and "see <b>" not in tree8()[load_all(c8)[i2].path])
            _MDLINT_STANDIN[0] = True
        elif os.environ.get("CI"):
            expect("markdownlint is on PATH in CI, where the batch's lint is tested", False)
        else:
            print("  --  the batch's lint not tested: no markdownlint on PATH")


def section_16():
    # `flow evidence --replace-from`, `--move` and `--move-from`, and what the bulk forms ask and lint once
    with tempfile.TemporaryDirectory() as t10:
        r10 = Path(t10)
        do_init(r10, build_parser().parse_args(["init"]))
        (r10 / "resolver.py").write_text(SELFTEST_RESOLVER)
        declared = [("Lib.A.One", "one"), ("Lib.A.Sub.Two", "two"), ("Lib.AB", "ab"), ("Lib.C.One", "one"), ("Lib.D.Two", "two")] \
            + [(f"Lib.{d}.M", "p") for d in ("P", "Q", "H1", "H2", "H3", "R", "S", "T")]
        (r10 / "decls.txt").write_text("module Lib.A 1\nmodule Lib.C 1\n" + "".join(f"{m} {n}\n" for m, n in declared))
        (r10 / "lib.py").write_text("import json\nopen('lib.log', 'a').write('keys\\n')\n"
                                    "print(json.dumps({'cite_prefix': 'lib:', 'cards': {k: {} for k in ('k1', 'k2', 'k3', 'k4')}}))\n")
        for n in ("a", "b", "c", "d", "x/e", "y/e"):
            (r10 / n).parent.mkdir(exist_ok=True)
            (r10 / f"{n}.csv").write_text(f"{n}\n", encoding="utf-8")
        c10 = Config(r10)
        c10.resolvers["formal"] = ([sys.executable, "resolver.py"], "flow.toml's [evidence.resolvers]")
        c10.library_cmd = [sys.executable, "lib.py"]
        say10 = lambda argv: dispatched(c10, argv, today=today, as_json=True, quiet=True)
        formal = lambda m: f"formal:Lib/{m}"
        csv = lambda n: f"reference:{n}.csv"
        mk10 = lambda *items: say10(["finding", f"Held {items[0][-12:]}", "--summary", "S.", "--evidence", *items])[1]["created"][0]
        held = lambda i: load_all(c10)[i]["evidence"]
        noted = lambda i: [ln.partition(" — ")[2] for ln in load_all(c10)[i].body.splitlines() if " — evidence " in ln]
        tree10 = lambda: {x: x.read_text(encoding="utf-8") for x in sorted((r10 / "records").rglob("*.md"))}
        rows10 = r10 / "rows.jsonl"

        def asked10(argv, stdin=None):
            """The command's answer, the targets of each resolver run it made, and the library runs it made."""
            for name in ("resolver.log", "lib.log"):
                (r10 / name).unlink(missing_ok=True)
            had = sys.stdin
            sys.stdin = io.StringIO(stdin) if stdin is not None else had
            try:
                rc, p = say10(argv)
            finally:
                sys.stdin = had
            runs = [json.loads(ln) for ln in (r10 / "resolver.log").read_text().splitlines()] if (r10 / "resolver.log").is_file() else []
            keys = (r10 / "lib.log").read_text().count("keys") if (r10 / "lib.log").is_file() else 0
            return rc, p, runs, keys

        jsonl = lambda lines: "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines)

        def rowed(flag, lines):
            rows10.write_text(jsonl(lines), encoding="utf-8")
            return asked10(["evidence", flag, str(rows10)])

        def usage10(argv):
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    say10(argv)
                return False
            except SystemExit as e:
                return e.code == 2

        swap = lambda i, old, new: {"id": i, "old": old, "new": new}
        g1, g2, g3 = mk10(csv("a"), csv("b")), mk10(csv("a")), mk10(csv("a"))
        gone = mk10(csv("a"))
        say10(["remove", gone, "--reason", "planted"])
        task10 = say10(["task", "A chore", "--summary", "S."])[1]["created"][0]
        rc, p, runs, keys = rowed("--replace-from", [swap(g1, csv("a"), csv("c")), "", swap(g2, csv("a"), csv("b")), swap(g1, csv("c"), csv("d"))])
        say10(["evidence", g3, "--replace", csv("a"), csv("b")])
        expect("evidence --replace-from swaps each row's item over the items the earlier rows left, rebuilding the index once",
               rc == 0 and p["written"] == 3 and p["replaced"] == 3 and p["refused"] == [] and sorted(p["changed"]) == sorted([g1, g2])
               and held(g1) == [csv("d"), csv("b")] and held(g2) == [csv("b")]
               and (r10 / "records" / "INDEX.md").read_text(encoding="utf-8") == render_index(c10, load_all(c10)))
        expect("one dated note a finding a run names its swaps, and one swap reads as --replace's note does",
               noted(g1) == [f"evidence `{csv('a')}` replaced by `{csv('c')}`; `{csv('c')}` replaced by `{csv('d')}`"]
               and noted(g2) == noted(g3) == [f"evidence `{csv('a')}` replaced by `{csv('b')}`"] and f"{today} — evidence" in load_all(c10)[g1].body)
        before10 = tree10()
        rc, p, runs, keys = rowed("--replace-from", [
            "not json", "[1]", {"id": g1, "old": csv("b")}, {**swap(g1, csv("b"), csv("a")), "x": 1}, {"id": g1, "old": csv("b"), "new": 3},
            swap("finding-9999", csv("a"), csv("b")), swap(task10, csv("a"), csv("b")), swap(gone, csv("a"), csv("b")),
            swap(g1, csv("c"), csv("a")), swap(g1, csv("d"), csv("c")), swap(g1, csv("d"), csv("a")), swap(g1, csv("b"), "reference:nowhere.csv"),
            swap(g1, csv("b"), csv("c")), swap(g2, csv("b"), csv("b"))])
        bad10 = {x["row"]: x["msg"] for x in p["refused"]}
        expect("planted: every bad row of --replace-from is reported with its number, id and reason, and one writes nothing",
               rc == 1 and p["written"] == p["replaced"] == 0 and p["changed"] == [] and sorted(bad10) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14]
               and "not valid JSON" in bad10[1] and "JSON object" in bad10[2] and 'no "new"' in bad10[3] and "no key" in bad10[4]
               and '"new" is a string' in bad10[5] and "does not exist" in bad10[6] and "not a finding" in bad10[7] and "removed" in bad10[8]
               and "not among" in bad10[9] and "not among" in bad10[11] and "not in the tree" in bad10[12] and "there already" in bad10[13]
               and "there already" in bad10[14] and [x["id"] for x in p["refused"][:4]] == [None, None, g1, g1] and tree10() == before10)
        rows10.write_text(jsonl([swap(g2, csv("b"), csv("b"))]), encoding="utf-8")
        txt = text_of(c10, ["evidence", "--replace-from", str(rows10)])
        expect("a refused --replace-from says so in a line, then one line a bad row", "0 row(s) written, 1 refused, nothing written" in txt
               and f"  row 1, {g2}: evidence {csv('b')} is there already" in txt)
        rc, p, runs, keys = asked10(["evidence", "--replace-from", "-"], jsonl([swap(g2, csv("b"), csv("a"))]))
        expect("`--replace-from -` reads the rows from the standard input", rc == 0 and p["replaced"] == 1 and held(g2) == [csv("a")])
        index10 = r10 / "records" / "INDEX.md"
        index10.write_text("stale\n", encoding="utf-8")
        before10 = tree10()
        rc, p, runs, keys = rowed("--replace-from", ["", " "])
        expect("a --replace-from file with no row writes nothing, the index neither, and is no refusal",
               rc == 0 and p["written"] == 0 and p["changed"] == [] and p["refused"] == [] and tree10() == before10)
        rc, p, runs, keys = rowed("--from", ["", " "])
        expect("a --from file with no row rebuilds a stale index, as it did", rc == 0 and p["written"] == 0 and p["index"] == "records/INDEX.md"
               and index10.read_text(encoding="utf-8") == render_index(c10, load_all(c10)))

        # one resolver run, one `keys` run
        m1, m2 = mk10(csv("a")), mk10(csv("b"))
        rc, p, runs, keys = rowed("--from", [{"id": m1, "evidence": [formal("R/M.lean#p"), "peer-reviewed:k1"]},
                                             {"id": m2, "evidence": [formal("S/M.lean#p"), "peer-reviewed:k2"]}])
        expect("evidence --from asks the formal resolver once and the library's keys once for all its rows' items",
               rc == 0 and runs == [["Lib/R/M.lean#p", "Lib/S/M.lean#p"]] and keys == 1)
        rc, p, runs, keys = rowed("--replace-from", [swap(m1, formal("R/M.lean#p"), formal("T/M.lean#p")), swap(m2, formal("S/M.lean#p"), formal("R/M.lean#p")),
                                                     swap(m1, "peer-reviewed:k1", "peer-reviewed:k3"), swap(m2, "peer-reviewed:k2", "peer-reviewed:k4")])
        expect("evidence --replace-from asks the same once", rc == 0 and runs == [["Lib/T/M.lean#p", "Lib/R/M.lean#p"]] and keys == 1)

        # the moves
        f1 = mk10(formal("A/One.lean#one"), formal("A/Sub/Two.lean#two"), csv("a"))
        f2 = mk10(formal("A.lean"), formal("AB.lean#ab"))
        f3 = mk10(formal("P/M.lean#p"), formal("Q/M.lean#p"))
        f4 = mk10(formal("A/One.lean#one"))
        say10(["remove", f4, "--reason", "planted"])
        f5 = mk10("reference:x/e.csv", "reference:y/e.csv")
        mv = lambda *pairs: ["evidence"] + [x for old, new in pairs for x in ("--move", old, new)]
        before10 = tree10()
        planted = ((("Lib/A", formal("C")), "OLD is not form:path"), ((formal("A"), "formal:/"), "NEW is not form:path"),
                   ((formal("A"), "reference:Lib/C"), "of two forms"), ((formal("A#x"), formal("C")), "OLD holds `#`"),
                   ((formal("A"), formal("C#y")), "NEW holds `#`"), ((formal("A"), formal("A/")), "one path"),
                   ((formal("P"), formal("R")), None), ((formal("P/"), formal("S")), "given twice"))
        rc, p = say10(mv(*(pair for pair, _ in planted)))
        expect("planted: each bad pair of --move is refused with its words, a trailing `/` dropped first, and nothing is written",
               rc == 1 and p["replaced"] == 0 and len(p["refused"]) == 7 and tree10() == before10
               and all(why in x["msg"] and (x["old"], x["new"]) == pair and set(x) == {"old", "new", "msg"}
                       for x, (pair, why) in zip(p["refused"], [(pr, w) for pr, w in planted if w])))
        rc, p, runs, keys = rowed("--move-from", ["not json", "", {"old": formal("A")}, {"old": formal("A"), "new": formal("C"), "id": f1},
                                                  {"old": formal("A"), "new": 1}, {"old": formal("A"), "new": "reference:C"}, "oops"])
        bad10 = {x["row"]: x for x in p["refused"]}
        expect("planted: a bad row of --move-from is refused with its row number, in the file's order",
               rc == 1 and [x["row"] for x in p["refused"]] == [1, 3, 4, 5, 6, 7] and "not valid JSON" in bad10[1]["msg"] and bad10[1]["old"] is None
               and 'no "new"' in bad10[3]["msg"] and bad10[3]["old"] == formal("A") and "no key" in bad10[4]["msg"]
               and '"new" is a string' in bad10[5]["msg"] and "two forms" in bad10[6]["msg"] and tree10() == before10)
        rc, p = say10(mv((formal("A"), formal("Nowhere"))))
        expect("planted: a new item that does not resolve is refused with the finding's id and the two items, and nothing is written",
               rc == 1 and p["replaced"] == 0 and [(x["id"], x["old"], x["new"]) for x in p["refused"]]
               == [(f1, formal("A/One.lean#one"), formal("Nowhere/One.lean#one")), (f1, formal("A/Sub/Two.lean#two"), formal("Nowhere/Sub/Two.lean#two"))]
               and all("not in the manifest" in x["msg"] and "row" not in x for x in p["refused"]) and tree10() == before10)
        rc, p = say10(mv(("reference:x", "reference:y")))
        expect("planted: a finding that would hold an item twice is refused",
               rc == 1 and [(x["id"], x["new"]) for x in p["refused"]] == [(f5, "reference:y/e.csv")] and "twice" in p["refused"][0]["msg"] and tree10() == before10)
        rc, p = say10(mv((formal("Zed"), formal("Yed")), (formal("A/On"), formal("C"))))
        expect("planted: a run in which no pair matches an item is refused",
               rc == 1 and p["replaced"] == 0 and len(p["refused"]) == 2 == len(p["unmatched"]) and "no item of a finding" in p["refused"][0]["msg"]
               and tree10() == before10)
        txt = text_of(c10, mv((formal("Zed"), formal("Yed"))))
        expect("its text names each such pair once", "0 item(s) swapped, 1 refused, nothing written" in txt and txt.count(formal("Zed")) == 1)
        rc, p, runs, keys = rowed("--move-from", [""])
        expect("planted: a --move-from file with no row is refused", rc == 1 and "no row" in p["problems"][0]["msg"] and p["replaced"] == 0)
        rc, p, runs, keys = asked10(mv((formal("A/"), formal("C/")), (formal("A/Sub"), formal("D")), (formal("Zed"), formal("Yed"))))
        expect("--move swaps the items under OLD by whole components, so Lib/A moves neither Lib/AB.lean nor Lib/A.lean, the longest OLD winning; "
               "a removed finding's items swapped too, a pair that matches nothing listed, and the resolver asked once, about the standing ones",
               rc == 0 and p["replaced"] == 3 and p["changed"] == [f1, f4] and p["refused"] == [] and p["unchecked"] == 0
               and p["unmatched"] == [{"old": formal("Zed"), "new": formal("Yed")}]
               and held(f1) == [formal("C/One.lean#one"), formal("D/Two.lean#two"), csv("a")] and held(f2) == [formal("A.lean"), formal("AB.lean#ab")]
               and held(f4) == [formal("C/One.lean#one")] and runs == [["Lib/C/One.lean#one", "Lib/D/Two.lean#two"]])
        expect("a move writes one note a finding, naming its swaps",
               noted(f1) == [f"evidence `{formal('A/One.lean#one')}` replaced by `{formal('C/One.lean#one')}`; "
                             f"`{formal('A/Sub/Two.lean#two')}` replaced by `{formal('D/Two.lean#two')}`"])
        rows10.write_text(jsonl([{"old": formal("A.lean"), "new": formal("C.lean")}, {"old": formal("Zed"), "new": formal("Yed")}]), encoding="utf-8")
        txt = text_of(c10, ["evidence", "--move-from", str(rows10)]).splitlines()
        expect("--move-from moves a root file by a pair of its own, and its text is a summary and the pairs that matched nothing, no line a finding",
               held(f2) == [formal("C.lean"), formal("AB.lean#ab")]
               and txt == [f"flow evidence --move-from {rows10}: 1 item(s) swapped in 1 finding(s)", f"  matched nothing: {formal('Zed')} → {formal('Yed')}"])
        rc, p, runs, keys = asked10(["evidence", "--move-from", "-"], jsonl([{"old": formal("P"), "new": formal("Q")}, {"old": formal("Q"), "new": formal("P")}]))
        expect("two paths are swapped by one run, read from the standard input",
               rc == 0 and p["replaced"] == 2 and held(f3) == [formal("Q/M.lean#p"), formal("P/M.lean#p")] and len(runs) == 1)
        h1, h2 = mk10(formal("H1/M.lean#p")), mk10(formal("H2/M.lean#p"))
        rc, p = say10(mv((formal("H1"), formal("H2")), (formal("H2"), formal("H3"))))
        expect("the pairs apply at once and never chain", rc == 0 and held(h1) == [formal("H2/M.lean#p")] and held(h2) == [formal("H3/M.lean#p")])
        rc, p = say10(["check"])
        expect("flow check passes after the swaps", rc == 0 and p["problems"] == [])
        (r10 / "resolver.mode").write_text("exit1")
        txt = text_of(c10, mv((formal("H2"), formal("R")), (formal("H3"), formal("S"))))
        (r10 / "resolver.mode").unlink()
        expect("a move whose resolver does not answer is written, the unchecked items counted with the first reason",
               held(h1) == [formal("R/M.lean#p")] and "2 item(s) swapped in 2 finding(s)" in txt
               and "  2 new item(s) unchecked, the first: the resolver for formal did not answer: exit 1" in txt)

        for flag in (["--replace-from", str(rows10)], ["--retire-from", str(rows10)], ["--move", formal("A"), formal("C")], ["--move-from", str(rows10)]):
            others = [x for x in (["--replace-from", "r"], ["--retire-from", "r"], ["--move", "a", "b"], ["--move-from", "r"]) if x[0] != flag[0]] \
                + [["--from", "r"], ["--replace", "a", "b"], ["--retire", "a"], ["--reason", "x"]]
            expect(f"planted: {flag[0]} beside a finding, an item or another of evidence's flags is a usage error",
                   usage10(["evidence", f1, *flag]) and usage10(["evidence", f1, csv("a"), *flag]) and all(usage10(["evidence", *flag, *o]) for o in others))

        # the whole run undone: a write that fails, and a lint that does
        before10, calls, real_whole = tree10(), [], write_whole

        def failing10(path, text):
            calls.append(path)
            if len(calls) == 2:
                raise OSError("no space left")
            return real_whole(path, text)

        globals()["write_whole"] = failing10
        try:
            say10(mv((formal("R"), formal("H1")), (formal("S"), formal("H2"))))
            broke = False
        except OSError:
            broke = True
        finally:
            globals()["write_whole"] = real_whole
        expect("planted: a write that fails halfway through a move leaves every record as it was", broke and tree10() == before10)
        (r10 / "w").mkdir()
        (r10 / "v").mkdir()
        for n in ("1", "2", "3"):
            (r10 / "w" / f"{n}.csv").write_text(f"{n}\n", encoding="utf-8")
            (r10 / "v" / f"{n}.csv").write_text(f"{n}\n", encoding="utf-8")
        w = [mk10(f"reference:w/{n}.csv") for n in ("1", "2", "3")]
        w_move = mv(("reference:w", "reference:v"))

        def broken10(argv, refuses):
            """The command run with `write_whole` raising where `refuses(path, the paths written so far)`: whether it raised."""
            seen = []

            def write(path, text):
                seen.append(path)
                if refuses(path, seen):
                    raise OSError("read-only")
                return real_whole(path, text)

            globals()["write_whole"] = write
            try:
                say10(argv)
                return False
            except OSError:
                return True
            finally:
                globals()["write_whole"] = real_whole

        before10 = tree10()
        broke = broken10(w_move, lambda path, seen: w[1] + "-" in path.name and (seen.count(path) > 1 or any(w[2] + "-" in x.name for x in seen))
                         or w[2] + "-" in path.name)
        left = [x.name for x, text in tree10().items() if before10[x] != text]
        expect("planted: a record that cannot be put back stops no other from being restored",
               broke and len(left) == 1 and left[0].startswith(w[1] + "-"))
        for x, text in before10.items():
            real_whole(x, text)
        rows10.write_text(jsonl([swap(w[0], "reference:w/1.csv", csv("a")), swap(w[1], "reference:w/2.csv", formal("R/M.lean#p"))]), encoding="utf-8")
        broke = broken10(["evidence", "--replace-from", str(rows10)], lambda path, seen: path == c10.index)
        expect("planted: an index that cannot be written undoes the whole run", broke and tree10() == before10)

        # --retire-from, modelled on --replace-from and checked as the single --retire is
        retire = lambda i, old, why="the file is gone": {"id": i, "old": old, "reason": why}
        (r10 / "cc.md").write_text("Opened the files.\n", encoding="utf-8")
        rt1, rt2, rt3, rt4 = mk10(csv("a"), csv("b"), csv("c")), mk10(csv("a"), csv("b")), mk10(csv("c")), mk10(csv("a"), csv("b"))
        say10(["crosscheck", rt1, "--by", "a reader", "--body", str(r10 / "cc.md")])
        say10(["evidence", rt4, "--retire", csv("a"), "--reason", "the file is gone"])
        rc, p, runs, keys = rowed("--retire-from", [retire(rt1, csv("a")), "", retire(rt2, csv("a")), retire(rt1, csv("b"), "moved elsewhere")])
        expect("evidence --retire-from retires each row's item over the items the earlier rows left, rebuilding the index once",
               rc == 0 and p["written"] == 3 and p["retired"] == 3 and p["refused"] == [] and sorted(p["changed"]) == sorted([rt1, rt2])
               and held(rt1) == [csv("c")] and held(rt2) == [csv("b")] and held(rt3) == [csv("c")]
               and (r10 / "records" / "INDEX.md").read_text(encoding="utf-8") == render_index(c10, load_all(c10)))
        expect("one dated note a finding a run names its retired items with their reasons, and one retire reads as --retire's note does",
               noted(rt2) == noted(rt4) == [f"evidence `{csv('a')}` retired: the file is gone"]
               and noted(rt1)[0].startswith(f"evidence `{csv('a')}` retired: the file is gone; `{csv('b')}` retired: moved elsewhere"))
        expect("a retire clears the crosscheck as the single one does, printed under --json and said in the note",
               p["crosschecks_cleared"] == [{"id": rt1, "date": today}] and "crosscheck" not in load_all(c10)[rt1].fm and "Crosscheck of" in load_all(c10)[rt1].body
               and p["exceptions_removed"] == [])
        rb = mk10(csv("a"), csv("b"))
        before10 = tree10()
        rc, p, runs, keys = rowed("--retire-from", [
            "not json", "[1]", {"id": rb, "old": csv("a")}, {**retire(rb, csv("a")), "x": 1}, {"id": rb, "old": csv("a"), "reason": 3},
            retire("finding-9999", csv("a")), retire(task10, csv("a")), retire(gone, csv("a")), retire(rb, csv("z")), retire(rb, csv("a"), "  "),
            retire(rb, csv("a")), retire(rb, csv("a")), retire(rb, csv("b"))])
        bad10 = {x["row"]: x["msg"] for x in p["refused"]}
        expect("planted: every bad row of --retire-from is reported with its number, id and reason, and one writes nothing",
               rc == 1 and p["written"] == p["retired"] == 0 and p["changed"] == [] and sorted(bad10) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13]
               and "not valid JSON" in bad10[1] and "JSON object" in bad10[2] and 'no "reason"' in bad10[3] and "no key" in bad10[4]
               and '"reason" is a string' in bad10[5] and "does not exist" in bad10[6] and "not a finding" in bad10[7] and "removed" in bad10[8]
               and "not among" in bad10[9] and "needs a reason" in bad10[10] and "not among" in bad10[12] and "last item" in bad10[13]
               and [x["id"] for x in p["refused"][:4]] == [None, None, rb, rb] and tree10() == before10)
        rc, p, runs, keys = rowed("--retire-from", [retire(rt3, csv("c"))])
        expect("planted: a row that would leave a finding no evidence is refused, as the single retire is, and nothing is written",
               rc == 1 and "last item" in p["refused"][0]["msg"] and tree10() == before10
               and say10(["evidence", rt3, "--retire", csv("c"), "--reason", "gone"])[0] == 1)
        rg1, rg2 = mk10(csv("a"), csv("b")), mk10(csv("a"), csv("b"))
        before10 = tree10()
        rc, p, runs, keys = rowed("--retire-from", [retire(rg1, csv("a")), retire(rg2, csv("a")), retire(rg1, csv("a"), "twice")])
        expect("planted: a bad row after two good ones holds every file's bytes, the good rows included",
               rc == 1 and [x["row"] for x in p["refused"]] == [3] and p["written"] == 0 and tree10() == before10)
        rows10.write_text(jsonl([retire(rb, csv("z"))]), encoding="utf-8")
        txt = text_of(c10, ["evidence", "--retire-from", str(rows10)])
        expect("a refused --retire-from says so in a line, then one line a bad row", "0 row(s) written, 1 refused, nothing written" in txt
               and f"  row 1, {rb}: evidence {csv('z')} is not among" in txt)
        rc, p, runs, keys = asked10(["evidence", "--retire-from", "-"], jsonl([retire(rb, csv("a"))]))
        expect("`--retire-from -` reads the rows from the standard input", rc == 0 and p["retired"] == 1 and held(rb) == [csv("b")])
        before10 = tree10()
        rc, p, runs, keys = rowed("--retire-from", ["", " "])
        expect("a --retire-from file with no row writes nothing, the index neither, and is no refusal",
               rc == 0 and p["written"] == 0 and p["changed"] == [] and p["refused"] == [] and tree10() == before10)
        rt7, rt8 = mk10(csv("a"), csv("b")), mk10(csv("a"), csv("b"))
        rows10.write_text(jsonl([retire(rt7, csv("a")), retire(rt8, csv("a"))]), encoding="utf-8")
        before10 = tree10()
        broke = broken10(["evidence", "--retire-from", str(rows10)], lambda path, seen: len(seen) == 2 and path != c10.index)
        expect("planted: a write that fails halfway through a retire leaves every record as it was", broke and tree10() == before10)
        rt5, rt6 = mk10(formal("Q/M.lean#p"), csv("a")), mk10(formal("Q/M.lean#p"), csv("a"))
        rows10.write_text(jsonl([retire(rt5, formal("Q/M.lean#p")), retire(rt6, formal("Q/M.lean#p"))]), encoding="utf-8")
        before10 = tree10()
        broke = broken10(["evidence", "--retire-from", str(rows10)], lambda path, seen: path == c10.index)
        expect("planted: an index that cannot be written undoes the whole retire", broke and tree10() == before10)
        (r10 / "fakelint.py").write_text(
            "import sys\n"
            "mode, files = open('lint.mode').read(), sys.argv[1:]\n"
            "if mode == 'crash' and len(files) > 1:\n"
            "    sys.exit('the linter failed')\n"
            "bad = [f for f in files if ' replaced by ' in open(f, encoding='utf-8').read() or ' retired: ' in open(f, encoding='utf-8').read()]\n"
            "for f in bad:\n"
            "    print(f + '\\n  line 1: MD013')\n"
            "sys.exit(1 if bad else 0)\n", encoding="utf-8")
        real_cmd = mdlint_cmd
        globals()["mdlint_cmd"] = lambda cfg: [sys.executable, str(r10 / "fakelint.py")]
        rl = [mk10(csv("a"), csv("b")) for _ in range(3)]
        rl_rows = jsonl([retire(i, csv("a")) for i in rl])
        before10 = tree10()
        _MDLINT_STANDIN[0] = False  # a linter of the case's own runs, not the stand-in
        try:
            for mode, what in (("grouped", "names a file on a line of its own"), ("crash", "fails over many files and not over one")):
                (r10 / "lint.mode").write_text(mode)
                rc, p = say10(w_move)
                expect(f"planted: a bulk run under a linter that {what} is refused as a single write is, the files linted a run each",
                       rc == 1 and p["replaced"] == 0 and "MD013" in p["problems"][0]["msg"] and all(f"{i}-" in p["problems"][0]["msg"] for i in w)
                       and tree10() == before10)
                rows10.write_text(rl_rows, encoding="utf-8")
                rc, p = say10(["evidence", "--retire-from", str(rows10)])
                expect(f"planted: a bulk retire under a linter that {what} is refused as a single write is, and the whole run undone",
                       rc == 1 and p["retired"] == 0 and "MD013" in p["problems"][0]["msg"] and tree10() == before10)
        finally:
            globals()["mdlint_cmd"] = real_cmd
            _MDLINT_STANDIN[0] = True
        if shutil.which("markdownlint"):
            many10 = [mk10(csv("a"), csv("b"), csv("c"), csv("d")) for _ in range(100)]
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            runs10, real_one, real_many = [], mdlint, mdlint_many
            globals()["mdlint"] = lambda *a: (runs10.append("one"), real_one(*a))[1]
            globals()["mdlint_many"] = lambda *a, **k: (runs10.append(len(a[1])), real_many(*a, **k))[1]
            try:
                rc, p = say10(mv((formal("R"), formal("H1")), (formal("S"), formal("H2"))))
            finally:
                globals()["mdlint"], globals()["mdlint_many"] = real_one, real_many
            expect("a bulk run runs markdownlint once over all its files before and once after, never a run a file",
                   rc == 0 and len(p["changed"]) == 3 and runs10 == [3, 3])
            rows10.write_text(jsonl([retire(i, csv(n)) for i in many10 for n in "abc"]), encoding="utf-8")
            runs10.clear()
            globals()["mdlint"] = lambda *a: (runs10.append("one"), real_one(*a))[1]
            globals()["mdlint_many"] = lambda *a, **k: (runs10.append(len(a[1])), real_many(*a, **k))[1]
            try:
                rc, p = say10(["evidence", "--retire-from", str(rows10)])
            finally:
                globals()["mdlint"], globals()["mdlint_many"] = real_one, real_many
            expect("a retire of 300 items of 100 findings starts markdownlint twice, once over the 100 before and once after",
                   rc == 0 and p["retired"] == 300 and len(p["changed"]) == 100 and runs10 == [100, 100] and all(held(i) == [csv("d")] for i in many10))
            (r10 / "short.json").write_text('{"default": false, "MD013": {"line_length": 60, "strict": true}}', encoding="utf-8")
            c10.mdlint_config, before10 = "short.json", tree10()
            rc, p = say10(mv((formal("H1"), formal("R")), (formal("H2"), formal("S"))))
            c10.mdlint_config = None
            expect("planted: a move the lint fails is undone whole, the refusal naming the files",
                   rc == 1 and p["replaced"] == 0 and p["changed"] == [] and "MD013" in p["problems"][0]["msg"]
                   and all(f"{i}-" in p["problems"][0]["msg"] for i in (h1, h2)) and tree10() == before10)
            _MDLINT_STANDIN[0] = True
        elif os.environ.get("CI"):
            expect("markdownlint is on PATH in CI, where a bulk run's lint is tested", False)
        else:
            print("  --  a bulk run's lint not tested: no markdownlint on PATH")


def section_17():
    # the bounded views, several ids in one call, `flow evidence --from`, the parameters line, the notice at a finding's mint
    with tempfile.TemporaryDirectory() as t9, tempfile.TemporaryDirectory() as tmp9:
        r9 = Path(t9)
        do_init(r9, build_parser().parse_args(["init", "--log", "LOG.md"]))
        c9 = Config(r9)
        say9 = lambda argv, **kw: dispatched(c9, argv, today=today, as_json=True, quiet=True, **kw)
        mk9 = lambda argv: say9(argv)[1]["created"][0]
        for n in "abcd":
            (r9 / f"{n}.csv").write_text(f"{n}\n", encoding="utf-8")
        ref = lambda *items: [x for i in items for x in ("--evidence", f"reference:{i}.csv")]
        # a chain of findings, each referencing the one before it, the first the question's
        q9 = mk9(["question", "Is the chain long", "--summary", "A question."])
        chain = [mk9(["finding", "link 1", "--summary", "S.", *ref("a"), "--ref", q9])]
        for n in range(2, 6):
            chain.append(mk9(["finding", f"link {n}", "--summary", "S.", *ref("a"), "--ref", chain[-1]]))
        text9 = lambda argv: text_of(c9, argv).splitlines()
        edge_lines = lambda argv: [l for l in text9(argv) if "-->" in l]
        hub = chain[2]
        near = text9(["graph", "--from", hub])
        expect("graph --from ID is the records within two links, either direction, the edges among them, and says how many it left out",
               len([l for l in near if "-->" in l]) == 4 and near[-1] == f"1 more record(s) beyond depth 2: --depth 0 for all"
               and not any(q9 in l for l in near))
        expect("--depth N is N links, and --depth 0 the whole connected part with no line about a bound",
               len(edge_lines(["graph", "--from", hub, "--depth", "1"])) == 2
               and text9(["graph", "--from", hub, "--depth", "1"])[-1] == "3 more record(s) beyond depth 1: --depth 0 for all"
               and len(edge_lines(["graph", "--from", hub, "--depth", "0"])) == 5 and "beyond" not in "\n".join(text9(["graph", "--from", hub, "--depth", "0"]))
               and text9(["graph", "--from", hub, "--depth", "5"]) == text9(["graph", "--from", hub, "--depth", "0"]))
        expect("graph without --from is the whole graph as before", len(edge_lines(["graph"])) == 5 and "beyond" not in "\n".join(text9(["graph"])))
        dot = text9(["graph", "--from", hub, "--dot"])
        expect("under --dot the bound's line is a comment", dot[0] == "digraph flow {" and dot[-2] == "}" and dot[-1].startswith("// 1 more record(s) beyond depth 2:"))
        rc, p = say9(["graph", "--from", hub])
        expect("--json gives the count of records beyond the bound as a new key", p["beyond_depth"] == 1 and p["graph"].count("-->") == 4)
        rc, p = say9(["graph", "--depth", "1"])
        expect("--depth without --from is refused", rc == 1 and "--depth bounds --from" in p["problems"][0]["msg"])
        found9 = lambda argv: sorted(r["id"] for r in say9(["find"] + argv)[1]["records"])
        expect("find --refers is the records naming ID, --depth N those within N steps, --deep with no bound",
               found9(["--refers", chain[0]]) == [chain[1]] and found9(["--refers", chain[0], "--depth", "1"]) == [chain[1]]
               and found9(["--refers", chain[0], "--depth", "2"]) == sorted(chain[1:3])
               and found9(["--refers", chain[0], "--deep"]) == sorted(chain[1:]) and found9(["--refers", chain[0], "--depth", "9"]) == sorted(chain[1:]))
        for argv, why in ((["--refers", chain[0], "--deep", "--depth", "2"], "--deep with --depth"), (["--depth", "2"], "--depth without --refers"),
                          (["--refers", chain[0], "--depth", "0"], "--depth 0")):
            expect(f"planted: {why} is refused", say9(["find"] + argv)[0] == 1)

        # several ids in one call
        t9s = [mk9(["task", f"Chore {n}", "--summary", "S."]) for n in range(1, 7)]
        rc, p = say9(["draw", *t9s[:3], "--owner", "agent"])
        expect("flow draw takes several ids, each drawn in the order given and reported on its own", rc == 0 and p["changed"] == t9s[:3]
               and all(load_all(c9)[i]["drawn"] is not None for i in t9s[:3]))
        say9(["return", t9s[0], "--note", "put back"])
        say9(["return", t9s[1], "--note", "put back"])
        say9(["return", t9s[2], "--note", "put back"])
        say9(["draw", t9s[3], t9s[4], "--owner", "agent"])  # two in hand of four
        parked = mk9(["task", "Parked chore", "--summary", "S."])
        say9(["park", parked, "--reason", "waits", "--revival", "when asked"])
        before9 = {x: x.read_text(encoding="utf-8") for x in sorted((r9 / "records").rglob("*.md"))}
        rc, p = say9(["draw", t9s[0], parked, "--owner", "agent"])
        expect("planted: one card refused in a call writes none, and the refusal names its id",
               rc == 1 and parked in p["problems"][0]["msg"] and "nothing was written" in p["problems"][0]["msg"]
               and {x: x.read_text(encoding="utf-8") for x in sorted((r9 / "records").rglob("*.md"))} == before9)
        rc, p = say9(["draw", t9s[0], t9s[1], t9s[2], "--owner", "agent"])
        expect("planted: the hand's limit is counted across the call (two in hand of four, three more)",
               rc == 1 and t9s[2] in p["problems"][0]["msg"] and "hand is full (4 of 4)" in p["problems"][0]["msg"] and load_all(c9)[t9s[0]]["drawn"] is None)
        rc, p = say9(["draw", t9s[0], t9s[0], "--owner", "agent"])
        expect("planted: an id named twice is refused", rc == 1 and "twice" in p["problems"][0]["msg"])
        rc, p = say9(["draw", t9s[0], "--refill", "--owner", "agent"])
        expect("--refill still takes no id", rc == 1 and "not both" in p["problems"][0]["msg"])
        w1, w2 = mk9(["task", "Waits on A", "--summary", "S."]), mk9(["task", "Waits on B", "--summary", "S."])
        rc, p = say9(["block", w1, "--on", t9s[5], q9, "--reason", "both"])
        rc2, p2 = say9(["block", w2, "--on", t9s[5], "--on", q9, "--reason", "both"])
        expect("--on takes several values, and `--on A B` is one block, as `--on A --on B`",
               rc == rc2 == 0 and load_all(c9)[w1]["blocked_by"]["on"] == [t9s[5], q9] == load_all(c9)[w2]["blocked_by"]["on"])
        for argv, word in ((["draw", t9s[0], "--bogus", "--owner", "agent"], "usage: flow draw"), (["block", w1], "usage: flow block"),
                           (["evidence", "--bogus"], "usage: flow evidence"), (["log", "add"], "usage: flow log add")):
            err = io.StringIO()
            try:
                with contextlib.redirect_stderr(err):
                    dispatched(c9, argv, today=today, as_json=True, quiet=True)
                code = 0
            except SystemExit as e:
                code = e.code
            expect(f"an argument error in a subcommand prints that subcommand's usage line, exit 2 ({' '.join(argv[:2])})",
                   code == 2 and err.getvalue().startswith(word) and "{idea," not in err.getvalue())

        # `flow evidence --from FILE`
        ev9 = mk9(["finding", "Evidence one", "--summary", "S.", *ref("a")])
        ev8 = mk9(["finding", "Evidence two", "--summary", "S.", *ref("a")])
        rows9 = r9 / "ev.jsonl"
        evrows = lambda lines: rows9.write_text("".join((json.dumps(x) if not isinstance(x, str) else x) + "\n" for x in lines), encoding="utf-8")
        evrows([{"id": ev9, "evidence": ["reference:b.csv"]}, "", {"id": ev8, "evidence": ["reference:b.csv", "reference:c.csv"]},
                {"id": ev9, "evidence": ["reference:c.csv"]}])
        rc, p = say9(["evidence", "--from", str(rows9)])
        expect("evidence --from adds each row's items, a finding named twice taking both, and rebuilds the index once",
               rc == 0 and p["written"] == 3 and p["added"] == 4 and sorted(p["changed"]) == sorted([ev9, ev8]) and p["refused"] == []
               and load_all(c9)[ev9]["evidence"] == ["reference:a.csv", "reference:b.csv", "reference:c.csv"]
               and load_all(c9)[ev8]["evidence"] == ["reference:a.csv", "reference:b.csv", "reference:c.csv"]
               and (r9 / "records" / "INDEX.md").read_text(encoding="utf-8") == render_index(c9, load_all(c9)))
        before9 = {x: x.read_text(encoding="utf-8") for x in sorted((r9 / "records").rglob("*.md"))}
        gone = mk9(["finding", "Evidence three", "--summary", "S.", *ref("a")])
        say9(["remove", gone, "--reason", "planted"])
        before9 = {x: x.read_text(encoding="utf-8") for x in sorted((r9 / "records").rglob("*.md"))}
        evrows([{"id": ev9, "evidence": ["reference:d.csv"]}, {"id": ev9, "evidence": ["reference:b.csv"]}, "not json",
                {"id": "finding-9999", "evidence": ["reference:d.csv"]}, {"id": t9s[0], "evidence": ["reference:d.csv"]},
                {"id": gone, "evidence": ["reference:d.csv"]}, {"id": ev8, "evidence": ["reference:d.csv", "reference:d.csv"]},
                {"id": ev8, "evidence": ["reference:nowhere.csv"]}, {"id": ev8}, {"id": ev8, "evidence": []}, {"id": ev8, "evidence": ["reference:d.csv"], "x": 1}])
        rc, p = say9(["evidence", "--from", str(rows9)])
        bad9 = {x["row"]: x["msg"] for x in p["refused"]}
        expect("planted: every bad row is reported with its row number (its line in the file) and reason, and one bad row writes nothing",
               rc == 1 and p["written"] == 0 and sorted(bad9) == [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
               and "there already" in bad9[2] and "not valid JSON" in bad9[3] and "does not exist" in bad9[4] and "not a finding" in bad9[5]
               and "removed" in bad9[6] and "there already" in bad9[7] and "not in the tree" in bad9[8] and "no \"evidence\"" in bad9[9]
               and "one item or more" in bad9[10] and "no key" in bad9[11]
               and {x: x.read_text(encoding="utf-8") for x in sorted((r9 / "records").rglob("*.md"))} == before9)
        txt = text_of(c9, ["evidence", "--from", str(rows9)])
        expect("a refused run says so in a line, then one line a bad row", "11 refused, nothing written" not in txt and "0 row(s) written, 10 refused, nothing written" in txt
               and "  row 3: not valid JSON" in txt)
        had_stdin = sys.stdin
        sys.stdin = io.StringIO(json.dumps({"id": ev9, "evidence": ["reference:d.csv"]}) + "\n")
        try:
            rc, p = say9(["evidence", "--from", "-"])
        finally:
            sys.stdin = had_stdin
        expect("`--from -` reads the rows from the standard input", rc == 0 and p["written"] == 1 and "reference:d.csv" in load_all(c9)[ev9]["evidence"])
        for argv, why in ((["evidence", ev9, "reference:d.csv", "--from", str(rows9)], "a finding"), (["evidence", "--from", str(rows9), "--replace", "a", "b"], "--replace"),
                          (["evidence", "--from", str(rows9), "--retire", "a", "--reason", "x"], "--retire"), (["evidence"], "nothing")):
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    dispatched(c9, argv, today=today, as_json=True, quiet=True)
                usage = False
            except SystemExit as e:
                usage = e.code == 2
            expect(f"planted: `flow evidence --from` with {why}, or neither, is refused as a usage error", usage)
        rc, p = say9(["evidence", "--from", str(r9 / "nowhere.jsonl")])
        expect("a rows file that is not there is refused whole", rc == 1 and "not found" in p["problems"][0]["msg"])
        evrows([])
        rc, p = say9(["evidence", "--from", str(rows9)])
        expect("a rows file with no row writes nothing and is no refusal, as `set --from`'s", rc == 0 and p["written"] == 0 and p["changed"] == [] and p["refused"] == [])

        # the parameters line of `flow state`, and the cut text of a length refusal
        lines, _ = state_lines(c9, recs=load_all(c9), today=today)
        expect("flow state opens with the project's parameters, then the day of the newest Freeze paragraph (the log holds none here), then a blank line",
               lines[0] == "flow.toml: title ≤ 100 characters, summary ≤ 500; values low, medium, high; evidence forms formal, statistical, peer-reviewed, stated, "
                           "reference; hands agent 4, owner 0 (0 = no limit)" + (f"; flow script {c9.script_version}" if c9.script_version else "")
               and lines[1].endswith(": the log holds no Freeze paragraph") and lines[2] == "")
        rc, p = say9(["state"])
        expect("under --json the same as a key, the first page only", p["parameters"] == {"title_max": 100, "summary_max": 500, "values": ["low", "medium", "high"],
               "forms": list(SHIPPED_FORMS), "hand": {"agent": 4, "owner": 0}} and p["lines"][0].startswith("flow.toml: title")
               and say9(["state", "--from", "3"])[1]["parameters"] is None and not any(l.startswith("flow.toml:") for l in say9(["state", "--from", "3"])[1]["lines"]))
        rc, p = say9(["state", "--check"])
        expect("state --check prints no parameters line", "parameters" not in p and not any(str(l).startswith("flow.toml:") for l in p.get("hands", [])))
        c9.title_max, c9.summary_max = 12, 20
        rc, p = say9(["idea", "a title that is quite long", "--summary", "S."])
        rc2, p2 = say9(["idea", "short", "--summary", "a summary that is long enough"])
        expect("a length refusal ends with the text cut at the limit, on a line of its own",
               rc == 1 and p["problems"][0]["msg"].endswith("\nat the limit it reads: «a title that»") and "is 26 characters, over the limit of 12" in p["problems"][0]["msg"]
               and rc2 == 1 and p2["problems"][0]["msg"].endswith("\nat the limit it reads: «a summary that is lo»"))
        c9.title_max, c9.summary_max = TITLE_MAX, SUMMARY_MAX
        expect("the instructions flow init prints say that `flow state`'s first line gives the limits",
               "its first line gives the project's limits for\n  a title and a summary" in INSTRUCTIONS)

        # the notice at the mint of a finding
        t_q = mk9(["task", "A task bearing on a question", "--summary", "S.", "--ref", q9])
        q_parked = mk9(["question", "A parked question", "--summary", "S."])
        say9(["park", q_parked, "--reason", "waits", "--revival", "when asked"])
        say9(["ref", t_q, f"+{q_parked}"])
        q_done = mk9(["question", "A question to answer", "--summary", "S."])
        say9(["ref", t_q, f"+{q_done}"])
        rc, p = say9(["finding", "Found on the task", "--summary", "S.", *ref("a"), "--ref", t_q, "--answers", q_done])
        expect("a finding minted with --ref T, T referencing an open question the finding neither references nor answers, gets a note a question, "
               "the parked one among them, changing no record",
               rc == 0 and [(n["ref"], n["question"]) for n in p["notes"]] == [(t_q, q9), (t_q, q_parked)]
               and p["notes"][0]["title"] == "Is the chain long" and set(p["changed"]) == {q_done} and load_all(c9)[t_q]["references"] == [q9, q_parked, q_done])
        txt = text_of(c9, ["finding", "Found again", "--summary", "S.", *ref("a"), "--ref", t_q, "--ref", q9])
        last = txt.splitlines()[-1]
        minted9 = re.search(r"^created (\S+)", txt, re.M).group(1)
        expect("the note is the last line, naming the way to add the reference",
               last == f"note: {t_q} references {q_parked} (A parked question), which this finding does not: flow ref {minted9} +{q_parked} if it bears on it"
               and txt.count("note: ") == 1 and q9 not in last and q_done not in txt)
        rc, p = say9(["finding", "Found plainly", "--summary", "S.", *ref("a"), "--ref", ev9])
        expect("a finding with no such question has no note", p["notes"] == [])
        # no markdownlint configuration left in the temporary directory
        if shutil.which("markdownlint"):
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            was_tmp = tempfile.tempdir
            tempfile.tempdir = tmp9
            try:
                say9(["check"])
                say9(["idea", "A linted idea", "--summary", "S."])
                say9(["set", mk9(["idea", "Another idea", "--summary", "S."]), "value", "high"])
                run_ = subprocess.run([sys.executable, __file__, "--root", str(r9), "check"], capture_output=True, text=True, env={**os.environ, "TMPDIR": tmp9})
                try:
                    say9(["set", "--from", str(r9 / "nowhere.jsonl")])
                except Exception:
                    pass
            finally:
                tempfile.tempdir = was_tmp
            expect("flow check and every write leave no flow-markdownlint file in the temporary directory", not list(Path(tmp9).glob("flow-markdownlint-*")) and run_.returncode == 0)
            _MDLINT_STANDIN[0] = True
        elif os.environ.get("CI"):
            expect("markdownlint is on PATH in CI, where the temporary configuration is tested", False)
        else:
            print("  --  the temporary markdownlint configuration not tested: no markdownlint on PATH")


def section_18():
    # `flow about`, and `flow artifacts --uncited`
    with tempfile.TemporaryDirectory() as t10:
        r10 = Path(t10)
        do_init(r10, build_parser().parse_args(["init"]))
        c10 = Config(r10)
        say10 = lambda argv, day=None: dispatched(c10, argv, today=day or today, as_json=True, quiet=True)
        text10 = lambda argv, day=None: text_of(c10, argv, day=day).splitlines()
        mk10 = lambda argv, day=None: say10(argv, day)[1]["created"][0]
        res10 = r10 / "res.md"
        done10 = lambda t, words, day: (res10.write_text(words + "\n", encoding="utf-8"), say10(["make", t, "--resolution", str(res10)], day))
        (r10 / "d.csv").write_text("d\n", encoding="utf-8")
        g10 = mk10(["goal", "Know the streets"])
        d10 = mk10(["direction", "Count the trees"])
        q10 = mk10(["question", "How many trees", "--summary", "The count of trees on one street.", "--serves", g10, "--serves", d10])
        q20 = mk10(["question", "Another question of the goal", "--summary", "Elsewhere.", "--serves", g10])
        t_old, t_new = mk10(["task", "Count by hand", "--summary", "S.", "--ref", q10]), mk10(["task", "Count by drone", "--summary", "S.", "--ref", q10])
        done10(t_old, "Counted 40 trees. Then checked twice.", "2026-11-10")
        done10(t_new, "Counted 41 trees.", "2026-11-12")
        t_open = mk10(["task", "Count at night", "--summary", "S.", "--ref", q10])
        t_wait = mk10(["task", "Wait for the count", "--summary", "S."])
        say10(["block", t_wait, "--on", q10, "--reason", "needs it"])
        i_open = mk10(["idea", "Use a satellite", "--summary", "S.", "--ref", q10])
        t_gone = mk10(["task", "Never mind", "--summary", "S.", "--ref", q10])
        say10(["remove", t_gone, "--reason", "no"])
        f10 = mk10(["finding", "Forty-one trees", "--summary", "There are 41 trees.", "--evidence", "reference:d.csv", "--ref", t_new, "--answers", q10])
        f_far = mk10(["finding", "Night count agrees", "--summary", "S.", "--evidence", "reference:d.csv", "--ref", t_open])
        ab = lambda *argv, day=None: say10(["about", *argv], day)[1]
        p = ab(q10)
        expect("about lists what hangs from the subject, its findings, its done tasks newest first with the resolution's first sentence, its open cards",
               [x["id"] for x in p["hangs_from"]] == [q10, d10, g10] and [x["id"] for x in p["findings"]] == [f10, f_far]
               and [x["id"] for x in p["closed_tasks"]] == [t_new, t_old] and p["closed_tasks"][1]["resolution"] == "Counted 40 trees."
               and p["closed_tasks"][1]["closed"] == "2026-11-10" and [x["id"] for x in p["open_cards"]] == [i_open, t_open, t_wait]
               and p["findings"][0]["forms"] == ["reference"] and p["findings"][1]["distance"] == 2 and p["left_out"] == 0 and p["depth"] == 2 and p["about"] == [q10])
        expect("a goal that is reached is listed and not walked through, a removed record is left out, a link by `blocked_by` is walked",
               q20 not in [x["id"] for x in p["hangs_from"]] and t_gone not in json.dumps(p) and t_wait in [x["id"] for x in p["open_cards"]])
        expect("a given goal is walked", {q10, q20} <= {x["id"] for x in ab(g10)["hangs_from"]})
        expect("--depth 1 stops at one link, several ids are one subject",
               f_far not in [x["id"] for x in ab(q10, "--depth", "1")["findings"]] and f_far in [x["id"] for x in ab(t_open, f10)["findings"]]
               and ab(q10, "--depth", "1")["depth"] == 1)
        lines = text10(["about", q10])
        expect("the text opens with the subject, holds the sections in order and ends with the search it quotes",
               lines[0] == f"# About {q10} (How many trees)" and [l for l in lines if l.startswith("## ")] == ["## Hangs from", "## Findings", "## Closed tasks", "## Open cards"]
               and lines[lines.index("## Hangs from") + 1] == f"{q10} — answered (discard pile) — How many trees" and lines[lines.index("## Hangs from") + 2] == "  The count of trees on one street."
               and f"{f10} — Forty-one trees — forms: reference" in lines and lines[lines.index(f"{t_new} — closed 2026-11-12 — Count by drone") + 1] == "  Counted 41 trees."
               and f"{t_open} — open (ready) — Count at night" in lines and lines[-2] == f"10 record(s) within depth 2 of {q10}"
               and lines[-1] == f"searched: flow about {q10} --depth 2")
        small = ab(q10, "--budget", "300")
        small_text = text10(["about", q10, "--budget", "300"])
        expect("the budget cuts whole entries, counts the records left out and names the budget that holds all",
               small["left_out"] > 0 and small["hangs_from"] and re.search(r"; \d+ more beyond the budget: --budget \d+$", small_text[-2])
               and sum(len(x) + 1 for x in small_text) < 700)
        expect("a budget of one character still shows the first entry", len(ab(q10, "--budget", "1")["hangs_from"]) == 1)
        # the budget is spent nearest first: a record two links away is shown only once every record one link away is
        kinds10 = ("hangs_from", "findings", "closed_tasks", "open_cards")
        near10 = {x["id"] for k in kinds10 for x in p[k] if x["distance"] < 2}
        shown10 = [{x["id"] for k in kinds10 for x in ab(q10, "--budget", str(n))[k]} for n in range(1, 1200, 10)]
        expect("about with a tight budget keeps every record one link away before any two away: the finding two links away is cut while the open cards one link away stay",
               near10 in shown10 and f_far not in near10 and all(f_far not in ids or near10 <= ids for ids in shown10))
        for argv, why in (([q10, "nope-0001"], "an unknown id"), ([t_gone], "a removed record"), ([q10, "--depth", "0"], "--depth 0")):
            rc, p = say10(["about", *argv])
            expect(f"planted: {why} is refused", rc == 1 and ("nope-0001" in p["problems"][0]["msg"] if "nope-0001" in argv else True))
        # `artifacts --uncited`
        (r10 / "paper.md").write_text("---\ntitle: x\n---\n# The paper\n\n## Results\n\n**Theorem 1.** Every thing holds and this statement runs on for a long while, "
                                       "long enough that the line is cut where it reaches a hundred characters, which is this far.\n\nLemma 2. A lemma.\n\n"
                                       "### Theorem 3\n\n| ID | What |\n|----|------|\n| FV-1 | first |\n| FV-2 | second |\n\nSetext heading\n---------------\n\n"
                                       "```\nTheorem 9 in a fence\n```\n\n## Method\n\nNothing numbered.\n", encoding="utf-8")
        un = lambda *argv: say10(["artifacts", "--uncited", *argv])
        rc, p = un("paper.md")
        places = {(x["kind"], x["anchor"]): x["line"] for x in p["uncited"]}
        expect("artifacts --uncited lists every place no finding cites, in the file's order, a line number the file's own (front matter counted), the text cut at 100",
               rc == 0 and len(p["uncited"]) == 9
               and places[("heading", "the-paper")] == 4 and places[("statement", "Theorem 1")] == 8 and places[("statement", "Lemma 2")] == 10
               and places[("statement", "Theorem 3")] == 12 and places[("row", "FV-2")] == 17 and places[("heading", "setext-heading")] == 19 and places[("heading", "method")] == 26
               and ("statement", "Theorem 9") not in places and p["cited"] == 0 and p["unanchored"] == [] and p["path"] == "paper.md"
               and len(next(x for x in p["uncited"] if x["anchor"] == "Theorem 1")["text"]) == 100 and [x["line"] for x in p["uncited"]] == sorted(x["line"] for x in p["uncited"]))
        mk10(["finding", "Theorem one", "--summary", "S.", "--evidence", "stated:paper.md#Theorem 1"])
        mk10(["finding", "The first row", "--summary", "S.", "--evidence", "statistical:paper.md#FV-1"])
        mk10(["finding", "Setext section", "--summary", "S.", "--evidence", "reference:./paper.md#setext-heading"])
        mk10(["finding", "Whole file", "--summary", "S.", "--evidence", "reference:paper.md"])
        f_gone = mk10(["finding", "Lemma two", "--summary", "S.", "--evidence", "stated:paper.md#Lemma 2"])
        say10(["remove", f_gone, "--reason", "planted"])
        f_whole = mk10(["finding", "Whole file again", "--summary", "S.", "--evidence", "reference:paper.md", "--evidence", "stated:paper.md#FV-2"])
        rc, p = un("paper.md")
        places = {(x["kind"], x["anchor"]) for x in p["uncited"]}
        expect("a place is cited by a standing finding's evidence of a form the flow resolves, a heading also by a place of its section, a removed finding's evidence counts for none",
               rc == 0 and places == {("statement", "Lemma 2"), ("heading", "method")}
               and p["cited"] == 7 and len(p["unanchored"]) == 2 and f_whole in p["unanchored"])
        txt = text10(["artifacts", "--uncited", "paper.md"])
        expect("the text is a line a place and a closing line, exit 0", txt[0].startswith("paper.md:10: statement — Lemma 2. A lemma.") and txt[-1] == "2 place(s) of paper.md no finding cites; 7 cited; 2 finding(s) cite the file with no anchor")
        for argv, why in (([str(r10 / "nowhere.md")[len(str(r10)) + 1:]], "a path that is no file"), (["d.csv"], "a file that is not Markdown"), (["../paper.md"], "a path outside the tree")):
            rc, p = un(*argv)
            expect(f"planted: {why} is refused", rc == 1)


def section_19():
    # the documents compiled from findings: `[documents]`, the labels' reader, D1 to D5, `flow parts`
    with tempfile.TemporaryDirectory() as t11:
        r11 = Path(t11)
        do_init(r11, build_parser().parse_args(["init"]))
        init11 = (r11 / "flow.toml").read_text(encoding="utf-8")
        cfg11 = lambda: Config(r11)
        say11 = lambda argv: dispatched(cfg11(), argv, today=today, as_json=True, quiet=True)
        text11 = lambda argv: text_of(cfg11(), argv).splitlines()
        mk11 = lambda argv: say11(argv)[1]["created"][0]

        def bind11(body):
            """The project's flow.toml with the `[documents]` table holding `body` (init's own, every key commented, where None)."""
            text = init11 if body is None else re.sub(r"(?s)\[documents\]\n.*?\n\n\[index\]", lambda m: f"[documents]\n{body}\n\n[index]", init11)
            (r11 / "flow.toml").write_text(text, encoding="utf-8")

        documents = init11.split("[documents]\n", 1)[1].split("\n\n[index]", 1)[0].splitlines()
        expect("flow init writes [documents] with every key commented, the way a label reads, and Config reads it as off",
               len(documents) == 6 and all(l.startswith("#") for l in documents) and "<!-- finding-0012 -->" in documents[1]
               and documents[2].startswith('# globs = ["papers/*.md"]') and documents[3].startswith("# must = ['^\\*\\*(Theorem|Proposition|Lemma|Corollary) \\d+(\\.\\d+)*']")
               and documents[5].startswith("# strict = false") and (cfg11().doc_globs, cfg11().doc_must, cfg11().doc_strict) == ((), [], False))
        expect("flow doctor's notes name no key of [documents] where flow init wrote the table", not any(n["key"].startswith("[documents]") for n in doctor_notes(cfg11())))
        old11 = init11.split("\n[documents]\n", 1)[0] + "\n[index]" + init11.split("\n[index]", 1)[1]
        (r11 / "flow.toml").write_text(old11, encoding="utf-8")
        expect("flow doctor's notes name the three keys of a flow.toml written before [documents], with what reads them",
               {n["key"] for n in doctor_notes(cfg11())} == {"[documents] globs", "[documents] must", "[documents] strict"}
               and all("flow check" in n["reads"] for n in doctor_notes(cfg11())))
        bind11(None)
        rc, p = say11(["parts"])
        expect("with no globs flow parts prints one line and exits 0, flow check says nothing of documents and reads no file",
               rc == 0 and text11(["parts"]) == ["no documents bound: [documents] globs in flow.toml"] and p["documents"] == [] and p["parts"] == [] and p["missing"] == []
               and say11(["check"])[1]["coverage"]["documents"] is None and not any(l.startswith("documents:") for l in text11(["check"])))
        bind11("globs = []\nmust = ['^Theorem']")
        expect("globs empty is as unset: the feature is off", text11(["parts"]) == ["no documents bound: [documents] globs in flow.toml"] and read_documents(cfg11(), {}) == [])
        for body, why, word in (('globs = "papers/*.md"', "globs that is no list", "globs"), ("globs = [3]", "a glob that is no string", "globs"),
                                ('globs = ["/papers/*.md"]', "an absolute glob", "globs"), ('globs = ["../papers/*.md"]', "a glob climbing out of the tree", "globs"),
                                ('globs = [""]', "an empty glob", "globs"), ("must = '^Theorem'", "must that is no list", "must"), ("must = [3]", "a pattern that is no string", "must"),
                                ("must = ['^(Theorem']", "an invalid regular expression", "'^(Theorem'"), ('strict = "yes"', "strict that is no boolean", "strict"),
                                ("strict = 1", "strict that is a number", "strict"), ('globs = ["a.md"]\nlabels = true', "another key", "labels")):
            bind11(body)
            try:
                Config(r11)
                refused_ = ""
            except Refused as e:
                refused_ = str(e)
            expect(f"planted: [documents] with {why} is refused when flow.toml is read, naming it", "[documents]" in refused_ and word in refused_)
        (r11 / "flow.toml").write_text("documents = 3\n" + old11, encoding="utf-8")
        try:
            Config(r11)
            refused_ = ""
        except Refused as e:
            refused_ = str(e)
        expect("planted: [documents] that is no table is refused", "[documents]" in refused_)
        # the records the labels name
        bind11(None)
        EV11 = ["--evidence", "reference:https://example.org/x"]
        f1, f2, f_old = (mk11(["finding", t, "--summary", "A result.", *EV11]) for t in ("Result one", "Result two", "Result gone"))
        q_open, q_done = (mk11(["question", t, "--summary", "A question."]) for t in ("Open question", "Answered question"))
        f_ans = mk11(["finding", "The answer", "--summary", "It is so.", *EV11, "--answers", q_done])
        t11 = mk11(["task", "A task", "--summary", "A task."])
        say11(["remove", f_old, "--reason", "planted: false"])
        MUST11 = "'^\\*\\*(Theorem|Lemma) \\d+', '^Fact \\d+'"
        bind11(f'globs = ["papers/*.md", "notes/**/*.md"]\nmust = [{MUST11}]')
        (r11 / "papers").mkdir()
        (r11 / "notes" / "deep").mkdir(parents=True)
        doc = "\n".join([
            "---", "title: Paper", "<!-- finding-0001 -->", "---",                      # 1-4: front matter: no label
            f"<!-- {f1} -->",                                                          # 5: nothing above it (the front matter is no line above)
            "# Paper", "",
            "**Theorem 1.** One.", f"<!-- {f1} -->",                                    # the statement form, 8-9
            "**Lemma 2.** Two. " + f"<!-- {f2} -->",                                     # a statement closing its line
            "**Theorem 3.** Unlabelled.", "",                                           # held, no label
            "- an item stating one " + f"<!-- {f1} -->", "- an item that is not held",   # list items
            "| ID | Claim |", "|---|---|", f"| FV-1 | the claim | <!-- {f2} -->", "",      # a table row
            "Fact 4. A question's part.", f"<!-- {q_open} -->", "",                       # a held part naming a question
            "**Theorem 5.** Blank between.", "", f"<!-- {f1} -->", "",                   # misplaced: blank line above
            "A line, labelled.", f"<!-- {f1} -->", f"<!-- {f2} -->", "",                 # the second label is misplaced: another label above
            "**Theorem 6.** Two labels. " + f"<!-- {f1} --> <!-- {f2} -->", "",           # two labels on one part
            "**Theorem 7.** Gone. " + f"<!-- {f_old} -->", "**Theorem 8.** Never. <!-- finding-0099 -->",
            "**Theorem 9.** A task. " + f"<!-- {t11} -->",
            "- Closed. " + f"<!-- {q_done} -->", "",
            "```", "**Theorem 11.** In code. <!-- finding-0099 -->", "```", "",
            "Text <!-- a note --> and <!-- finding-0099 extra --> and <!-- Finding-0001 --> and <!-- finding-0001 --><!-- --> after.", "",
            f"A part <!-- {f1} --> not at the end, then words.", "",
            "<!-- " + f2 + " --><!-- " + f1 + " -->", "last line"])
        (r11 / "papers" / "p.md").write_text(doc + "\n", encoding="utf-8")
        at = lambda start: next(i for i, l in enumerate(doc.split("\n"), 1) if l.startswith(start))
        parts, missing, problems = read_document(cfg11(), load_all(cfg11()), "papers/p.md", doc + "\n", strict=True)
        got = {(p["line"], p["id"], p["must"]) for p in parts}
        expect("the reader finds a statement labelled by the line under it and by a closing label, a list item, a table row; the part is the labelled line",
               {(at("**Theorem 1."), f1, True), (at("**Lemma 2."), f2, True), (at("- an item stating"), f1, False), (at("| FV-1"), f2, False)} <= got
               and next(p for p in parts if p["line"] == at("**Theorem 1."))["text"] == "**Theorem 1.** One."
               and next(p for p in parts if p["line"] == at("| FV-1"))["text"] == "| FV-1 | the claim |"
               and next(p for p in parts if p["line"] == at("**Lemma 2."))["text"] == "**Lemma 2.** Two."
               and all(set(p) == {"path", "line", "id", "text", "must"} and p["path"] == "papers/p.md" for p in parts))
        expect("a label in the front matter, one in a code fence, a comment that is no id, an id with words, a capital or a mid-line label are no labels",
               at("**Theorem 11.") not in {p["line"] for p in parts} and not any(p["line"] in (3,) for p in parts)
               and not any(p["id"] == "finding-0099" and p["line"] == at("Text <!--") for p in parts) and at("A part <!--") not in {p["line"] for p in parts}
               and not [x for x in parts if x["line"] == at("Text <!--")])
        codes11 = lambda code: sorted(int(p["msg"].split(":")[0][5:]) for p in problems if p["code"] == code)  # the lines of a code's problems
        expect("D3: an alone label with nothing above it, with a blank line above it, under another alone label; two labels on one part",
               codes11("D3") == [5, at("**Theorem 5.") + 2, at("A line, labelled.") + 2, at("**Theorem 6.")])
        expect("D3 names the label's record and the document", all(p["id"] and p["path"] == "papers/p.md" for p in problems if p["code"] == "D3"))
        d3 = {p["msg"].split(":")[0]: p for p in problems if p["code"] == "D3"}
        expect("D3 gives each reading: nothing above, a blank line, another label, two labels on one part",
               "nothing above it" in d3["line 5"]["msg"] and "a blank line above it" in d3[f"line {at('**Theorem 5.') + 2}"]["msg"]
               and "another label alone" in d3[f"line {at('A line, labelled.') + 2}"]["msg"] and "two labels on one part" in d3[f"line {at('**Theorem 6.')}"]["msg"])
        expect("D1: a label naming no record, a removed record, a task", sorted((int(p["msg"].split(":")[0][5:]), p["id"]) for p in problems if p["code"] == "D1")
               == sorted([(at("**Theorem 7."), f_old), (at("**Theorem 8."), "finding-0099"), (at("**Theorem 9."), t11)]))
        expect("D2: a label naming a question that is not open; D4: a held part naming a question", [(p["id"]) for p in problems if p["code"] == "D2"] == [q_done]
               and [(p["id"]) for p in problems if p["code"] == "D4"] == [q_open])
        expect("D5 where strict: each held part with no label, naming its line", sorted(int(p["msg"].split(":")[0][5:]) for p in problems if p["code"] == "D5")
               == sorted(m["line"] for m in missing) and at("**Theorem 3.") in [m["line"] for m in missing] and at("**Theorem 5.") in [m["line"] for m in missing])
        expect("without strict the reader reports no D5, the missing parts as ever",
               not [p for p in read_document(cfg11(), load_all(cfg11()), "papers/p.md", doc + "\n", strict=False)[2] if p["code"] == "D5"]
               and len(read_document(cfg11(), load_all(cfg11()), "papers/p.md", doc + "\n", strict=False)[1]) == len(missing))
        expect("recs None asks no record: no D1, D2 or D4", {p["code"] for p in read_document(cfg11(), None, "papers/p.md", doc + "\n")[2]} == {"D3"})
        (r11 / "notes" / "deep" / "n.md").write_text(f"Fact 1. Elsewhere.\n<!-- {f1} -->\n\nFact 2. Bare.\n", encoding="utf-8")
        (r11 / "notes" / "skip.txt").write_text(f"Fact 1. Not read. <!-- finding-0099 -->\n", encoding="utf-8")
        rd = read_documents(cfg11(), load_all(cfg11()))
        expect("the globs name the files, from the root, ** reaching down, in path order, a file the globs do not name unread",
               [d["path"] for d in rd] == ["notes/deep/n.md", "papers/p.md"] and rd[0]["parts"][0]["line"] == 1 and [m["line"] for m in rd[0]["missing"]] == [4]
               and document_files(cfg11()) == ["notes/deep/n.md", "papers/p.md"])
        expect("several parts, in one document or in several, may name one record", sum(1 for d in rd for p in d["parts"] if p["id"] == f1) >= 5)
        # flow parts
        rc, p = say11(["parts"])
        expect("flow parts exits 1 for a D1 to D4 problem, and carries the keys documents, parts, missing, problems",
               rc == 1 and {"documents", "parts", "missing", "problems"} <= set(p) and {x["code"] for x in p["problems"]} == {"D1", "D2", "D3", "D4"})
        pd = {d["path"]: d for d in p["documents"]}
        expect("the documents' counts: held parts, those labelled, the other parts naming a record",
               pd["notes/deep/n.md"] == {"path": "notes/deep/n.md", "held": 2, "labelled": 1, "other": 0}
               and pd["papers/p.md"] == {"path": "papers/p.md", "held": 9, "labelled": 7, "other": 4})
        lines = text11(["parts"])
        n_lines = [l for l in lines if l.startswith("notes/deep/n.md:")]
        expect("the text: a line a labelled part, `PATH:LINE: ID (title) — the line`, then the held parts with no label, then the failures, the document lines, the totals, the last line",
               lines[0] == f"notes/deep/n.md:1: {f1} (Result one) — Fact 1. Elsewhere." and f"papers/p.md:{at('**Theorem 3.')}: no label — **Theorem 3.** Unlabelled." in lines
               and lines.index(f"papers/p.md:{at('**Theorem 3.')}: no label — **Theorem 3.** Unlabelled.") > lines.index(f"papers/p.md:{at('- an item stating')}: {f1} (Result one) — - an item stating one")
               and "notes/deep/n.md: 1 of 2 held part(s) labelled, 0 other part(s) naming a record" in lines
               and any(l.startswith("papers/p.md: D3 line 5:") for l in lines)
               and lines[-2].startswith("parts: ") and lines[-1] == "not checked: whether a part's text is its record's claim, and whether unlabelled text states a result")
        expect("a label naming no record is listed as such", any(l.endswith("Never.") and "finding-0099 (no such record)" in l for l in lines))
        tot = next(l for l in lines if l.startswith("parts: "))
        expect("the totals: findings standing, open questions, held parts with no label, failures", tot == f"parts: {sum(1 for x in p['parts'] if x['id'] in (f1, f2))} labelled naming a finding, "
               f"{sum(1 for x in p['parts'] if x['id'] == q_open)} naming an open question, {len(p['missing'])} held part(s) with no label, {len(p['problems'])} failure(s)")
        rc, p1 = say11(["parts", "notes/deep/n.md"])
        expect("flow parts PATH reads that document alone, and a path beside the globs is refused naming it",
               rc == 0 and [d["path"] for d in p1["documents"]] == ["notes/deep/n.md"] and say11(["parts", "README.md"])[0] == 1
               and "README.md" in say11(["parts", "README.md"])[1]["problems"][0]["msg"] and say11(["parts", "notes/skip.txt"])[0] == 1)
        expect("a path is read as the records read one: ./notes//deep/n.md is the same file", say11(["parts", "./notes//deep/n.md"])[0] == 0)
        rc, pm = say11(["parts", "--missing", "notes/deep/n.md"])
        expect("--missing prints the held parts with no label alone, and without strict exits 0 for them",
               rc == 0 and text11(["parts", "--missing", "notes/deep/n.md"]) == ["notes/deep/n.md:4: no label — Fact 2. Bare."])
        rc, _ = say11(["parts", "--strict", "notes/deep/n.md"])
        expect("--strict exits 1 where a held part has no label, whatever strict in flow.toml says", rc == 1 and say11(["parts", "notes/deep/n.md"])[0] == 0)
        expect("--missing with nothing missing says so", text11(["parts", "--missing", "notes/deep/n.md"]) != [] and
               (r11 / "notes" / "deep" / "n.md").write_text(f"Fact 1. Elsewhere.\n<!-- {f1} -->\n", encoding="utf-8") is not None
               and text11(["parts", "--missing", "notes/deep/n.md"]) == ["no held part without a label"])
        # flow check
        rc, pc = say11(["check"])
        found = {x["code"] for x in pc["problems"]}
        expect("flow check fails D1 to D4 with strict unset, each problem shaped {code, id, path, msg} and naming the document and the line",
               rc == 1 and found >= {"D1", "D2", "D3", "D4"} and "D5" not in found
               and all(set(x) == {"code", "id", "path", "msg"} and x["path"] == "papers/p.md" and x["msg"].startswith("line ") for x in pc["problems"] if x["code"].startswith("D")))
        expect("flow check says what it read of the documents", pc["coverage"]["documents"] == {"files": 2, "labelled": 11 + 1, "unlabelled": 2, "strict": False})
        bind11(f'globs = ["papers/*.md", "notes/**/*.md"]\nmust = [{MUST11}]\nstrict = true')
        rc, pc = say11(["check"])
        expect("with strict = true flow check fails each held part with no label as D5, and flow parts without --strict still exits for D1 to D4 alone",
               "D5" in {x["code"] for x in pc["problems"]} and sum(x["code"] == "D5" for x in pc["problems"]) == 2
               and "documents: 2 file(s) read" in "\n".join(text11(["check"])) and "a failure: [documents] strict is true" in "\n".join(text11(["check"])))
        (r11 / "papers" / "p.md").write_text("**Theorem 1.** Alone.\n", encoding="utf-8")
        rc_strict, pc = say11(["check"])
        rc_parts, pp = say11(["parts"])
        expect("with D1 to D4 clean and a held part bare: the check fails it only under strict, flow parts exits 0 without --strict and 1 with it",
               rc_strict == 1 and [x["code"] for x in pc["problems"]] == ["D5"] and rc_parts == 0 and pp["problems"] == [] and len(pp["missing"]) == 1
               and say11(["parts", "--strict"])[0] == 1)
        bind11(f'globs = ["papers/*.md"]\nmust = [{MUST11}]')
        (r11 / "papers" / "p.md").write_text(f"**Theorem 1.** Alone.\n<!-- {f1} -->\n**Theorem 2.** Two.\n<!-- {f2} -->\n", encoding="utf-8")
        rc, pc = say11(["check"])
        expect("a corpus clean of every code: the check is green, flow parts exits 0 with the counts", rc == 0 and pc["problems"] == [] and
               text11(["parts"])[-2] == "parts: 2 labelled naming a finding, 0 naming an open question, 0 held part(s) with no label, 0 failure(s)")
        # every D code the check can report is planted above
        planted11 = {x["code"] for x in pc["problems"]} | found | {"D5"}
        reportable11 = set(re.findall(r'bad\(n, "(D\d+)"', SOURCE))
        expect(f"every document code the check can report is planted ({', '.join(sorted(reportable11 - planted11)) or 'none missing'})", reportable11 <= planted11 and reportable11 == {"D1", "D2", "D3", "D4", "D5"})
        # where a record is stated: show, find --refers, artifacts, artifacts --uncited, the notice
        bind11(f'globs = ["papers/*.md"]\nmust = [{MUST11}]')
        for old in (r11 / "papers").glob("*.md"):
            old.unlink()
        pdoc = ["# Paper", "", "## Results", "**Theorem 1.** Alone.", f"<!-- {f1} -->", f"**Lemma 2.** Two. <!-- {f2} -->", "Fact 3. Not labelled.", "",
                "| ID | Claim |", "|---|---|", f"| FV-1 | a row | <!-- {f2} -->", "| FV-2 | another row |", "", "## Elsewhere", "Fact 4. Open one.", f"<!-- {q_open} -->"]
        (r11 / "papers" / "p.md").write_text("\n".join(pdoc) + "\n", encoding="utf-8")
        rc, p = say11(["show", f1])
        expect("flow show ID gives a block `stated in:` of the parts naming it, `PATH:LINE — the part's line`, and under --json the key stated_in",
               rc == 0 and p["stated_in"] == [{"path": "papers/p.md", "line": 4, "text": "**Theorem 1.** Alone."}]
               and text_of(cfg11(), ["show", f1]).splitlines()[-2:] == ["stated in:", "  papers/p.md:4 — **Theorem 1.** Alone."])
        rc, p = say11(["show", f2])
        expect("a record several parts name lists each, in the file's order, a closing label's line without the label",
               [(x["line"], x["text"]) for x in p["stated_in"]] == [(6, "**Lemma 2.** Two."), (11, "| FV-1 | a row |")])
        expect("a question a label names is shown with its parts too", [x["line"] for x in say11(["show", q_open])[1]["stated_in"]] == [15])
        rc, p = say11(["show", f_ans])
        expect("a record no label names has no block and the key an empty list", p["stated_in"] == [] and "stated in:" not in text_of(cfg11(), ["show", f_ans]))
        ids11 = lambda argv: sorted(r["id"] for r in say11(argv)[1]["records"])
        expect("find --refers PATH lists the records a label in PATH names, and with no globs naming PATH, none of them",
               ids11(["find", "--refers", "papers/p.md"]) == sorted([f1, f2, q_open]) and ids11(["find", "--refers", "./papers//p.md"]) == sorted([f1, f2, q_open])
               and ids11(["find", "--refers", "notes/deep/n.md"]) == [])
        by = {x["path"]: x for x in say11(["artifacts"])[1]["artifacts"]}
        expect("flow artifacts lists a scanned document with the records its labels name, via label, once a record",
               by["papers/p.md"]["records"] == sorted([{"id": i, "via": "label"} for i in (f1, f2, q_open)], key=lambda x: x["id"]) and by["papers/p.md"]["exists"]
               and "notes/deep/n.md" not in by)
        rc, p = say11(["artifacts", "--uncited", "papers/p.md"])
        expect("--uncited counts a labelled part's line, a statement, a row and a heading by its section, as cited; the places left are the unlabelled ones",
               rc == 0 and {(x["kind"], x["anchor"]) for x in p["uncited"]} == {("statement", "Fact 3"), ("row", "FV-2")} and p["cited"] == 7 and p["unanchored"] == [])
        keep11 = (r11 / "papers" / "p.md").read_text(encoding="utf-8")
        (r11 / "papers" / "p.md").write_text(f"Fact 1. Live. <!-- {f1} -->\nFact 2. Gone. <!-- {f_old} -->\nFact 3. Nowhere. <!-- finding-0099 -->\nFact 4. A task. <!-- {t11} -->\n"
                                             f"Fact 5. Closed. <!-- {q_done} -->\nFact 6. Open. <!-- {q_open} -->\n", encoding="utf-8")
        expect("--uncited counts a label as citing only where it names a live record: not a removed one, one that is none, a task, a question answered",
               {x["anchor"] for x in say11(["artifacts", "--uncited", "papers/p.md"])[1]["uncited"]} == {"Fact 2", "Fact 3", "Fact 4", "Fact 5"})
        (r11 / "papers" / "p.md").write_text(keep11, encoding="utf-8")
        (r11 / "papers" / "q.md").write_text("Fact 1. A statement, no label.\n", encoding="utf-8")
        bind11(f'globs = ["papers/p.md"]\nmust = [{MUST11}]')
        expect("--uncited reads no label of a document the globs do not name",
               [(x["kind"], x["anchor"]) for x in say11(["artifacts", "--uncited", "papers/q.md"])[1]["uncited"]] == [("statement", "Fact 1")])
        bind11(f'globs = ["papers/*.md"]\nmust = [{MUST11}]')
        rc, p = say11(["remove", f2, "--reason", "planted: false"])
        expect("the notice lists the parts naming a record whose state changed, beside its referrers, under --json a key parts",
               p["notices"] == [{"id": f2, "refers": [], "parts": [{"path": "papers/p.md", "line": 6}, {"path": "papers/p.md", "line": 11}]}])
        lines = text11(["remove", f1, "--reason", "planted: false"])
        i = next((n for n, l in enumerate(lines) if l.startswith(f"changed {f1} ")), None)
        expect("the text prints each part as `PATH:LINE (a document's part)` under the changed line, after the referrers",
               i is not None and lines[i + 1:i + 3] == ["  refers to it, may need a follow-up:", "    papers/p.md:4 (a document's part)"])
        # a project's own prefixes shape the labels
        bind11(f'globs = ["papers/*.md"]')
        (r11 / "flow.toml").write_text((r11 / "flow.toml").read_text(encoding="utf-8").replace('finding = "finding"', 'finding = "fnd"'), encoding="utf-8")
        (r11 / "papers" / "p.md").write_text("A one. <!-- finding-0001 --> \nB two. <!-- fnd-0001 -->\n", encoding="utf-8")
        rd = read_documents(cfg11(), None)
        expect("a label's id is shaped as the project's flow.toml shapes ids", [p["id"] for p in rd[0]["parts"]] == ["fnd-0001"])


def section_20():
    # a write of several records lints them in one run before and one after, whichever the transition; the stand-in starts no process
    with tempfile.TemporaryDirectory() as t12:
        r12 = Path(t12)
        do_init(r12, build_parser().parse_args(["init"]))
        c12 = Config(r12)
        for n in "ABC":
            dispatched(c12, ["idea", f"Idea {n}", "--source", "t"], today=today, as_json=True, quiet=True)
        calls12, real_one, real_many = [], mdlint, mdlint_many
        globals()["mdlint"] = lambda *a: (calls12.append("one"), real_one(*a))[1]
        globals()["mdlint_many"] = lambda *a, **k: (calls12.append(len(a[1])), real_many(*a, **k))[1]
        started12 = _MDLINT_STATS[0]
        try:
            rc, _ = dispatched(c12, ["rank", "--set", "idea-0003", "idea-0001", "idea-0002"], today=today, as_json=True, quiet=True)
            set_calls = list(calls12)
            calls12.clear()
            rc2, _ = dispatched(c12, ["ref", "idea-0003", "+idea-0001", "+idea-0002"], today=today, as_json=True, quiet=True)
        finally:
            globals()["mdlint"], globals()["mdlint_many"] = real_one, real_many
        expect("rank --set over three records writes no record, so it starts no linter: the ranked list is a file of its own",
               rc == 0 and set_calls == [])
        expect("ref adding two ideas writes the record and both ideas in one lint before and one after", rc2 == 0 and calls12 == [3, 3])
        expect("under the stand-in no process is started and no violation is reported", _MDLINT_STATS[0] == started12)
        # a violation moved from one record of a write to another is new to the second, as when each was written alone
        (r12 / "fakelint.py").write_text(
            "import sys\n"
            "bad = [f for f in sys.argv[1:] if '\\nconsumed_by:\\n- idea-0003\\n' in open(f, encoding='utf-8').read()]\n"
            "for f in bad:\n"
            "    print(f + ':13 MD013/line-length too long')\n"
            "sys.exit(1 if bad else 0)\n", encoding="utf-8")
        dispatched(c12, ["ref", "idea-0003", "-idea-0002"], today=today, as_json=True, quiet=True)  # the mark stands on idea-0001 alone
        real_cmd = mdlint_cmd
        globals()["mdlint_cmd"] = lambda cfg: [sys.executable, str(r12 / "fakelint.py")]
        _MDLINT_STANDIN[0] = False  # a linter of the case's own runs, not the stand-in
        try:
            tree12 = lambda: {x: x.read_text(encoding="utf-8") for x in sorted((r12 / "records").rglob("*.md"))}
            before12 = tree12()
            rc3, p3 = dispatched(c12, ["ref", "idea-0003", "-idea-0001", "+idea-0002"], today=today, as_json=True, quiet=True)
        finally:
            globals()["mdlint_cmd"] = real_cmd
            _MDLINT_STANDIN[0] = True
        expect("planted: a write that moves a violation from one record to another is refused, every record left as it was",
               rc3 == 1 and "idea-0002-" in p3["problems"][0]["msg"] and "MD013" in p3["problems"][0]["msg"] and tree12() == before12)


def section_21():
    # the ranked list is a file of its own: written by `flow rank` and the closings, read by every command, no record holding a place on it
    with tempfile.TemporaryDirectory() as tK:
        rK = Path(tK)
        do_init(rK, build_parser().parse_args(["init", "--log", "LOG.md"]))
        cK = Config(rK)
        runK = lambda argv: dispatched(cK, argv, today=today, as_json=True, quiet=True)
        newK = lambda argv: runK(argv)[1]["created"][0]
        listK = lambda: parse_ranks(cK.ranks.read_text(encoding="utf-8")).ids
        recsK = lambda: {r.id: r.path.read_text(encoding="utf-8") for r in load_all(cK).values()}
        toml = (rK / "flow.toml").read_text(encoding="utf-8")
        expect("flow init binds [paths] ranks with its comment and writes the file, an empty list being the first three lines alone",
               'ranks = "records/RANKS.md"' in toml and "# the ranked list, first to last, one card a line; written by `flow rank` and the closings" in toml
               and cK.ranks == rK / "records" / "RANKS.md"
               and cK.ranks.read_text(encoding="utf-8") == "# Ranks\n\nThe ranked list, first to last, one card a line, written by `flow rank` and by a card's closing.\n")
        ta, tb, tc, td = (newK(["task", t, "--summary", "s"]) for t in ("A", "B", "C", "D"))
        qa, qb = (newK(["question", t, "--summary", "s"]) for t in ("QA", "QB"))
        ia, ib = (newK(["idea", t, "--summary", "s"]) for t in ("IA", "IB"))
        runK(["rank", ta, "1"])
        runK(["rank", tb, "2"])
        runK(["rank", qa, "3"])
        expect("rank ID N writes the ranks file, one `- ID` a line in order, and no record: the cards hold no rank field",
               cK.ranks.read_text(encoding="utf-8") == ranks_text([ta, tb, qa]) and f"\n- {ta}\n- {tb}\n- {qa}\n" in cK.ranks.read_text(encoding="utf-8")
               and not any("rank" in r.fm for r in load_all(cK).values()) and [load_all(cK)[i]["rank"] for i in (ta, tb, qa, tc)] == [1, 2, 3, None])
        before = recsK()
        rc, p = runK(["rank", tc, "1", "--insert"])
        after = recsK()
        expect("rank --insert writes the ranks file once and no record: every other record's file is as it was, the cards below moved a place",
               rc == 0 and listK() == [tc, ta, tb, qa] and {i for i in before if before[i] != after[i]} == set()
               and p["changed"] == [] and p["ranked"] == [{"id": tc, "rank": 1}] and p["unranked"] == []
               and [(x["id"], x["from"], x["to"]) for x in p["reranked"]] == [(ta, 1, 2), (tb, 2, 3), (qa, 3, 4)])
        expect("the cards answer their place from the file: through show --json, find --ranked --json, the table and the index",
               runK(["show", ta])[1]["records"][0]["rank"] == 2
               and sorted((x["rank"], x["id"]) for x in runK(["find", "--ranked"])[1]["records"]) == [(1, tc), (2, ta), (3, tb), (4, qa)] and runK(["show", td])[1]["records"][0]["rank"] is None
               and f"1. `{tc}`" in cK.index.read_text(encoding="utf-8") and f"4. `{qa}`" in cK.index.read_text(encoding="utf-8")
               and "rank: 2\n" in text_of(cK, ["show", ta]) and "rank: null\n" in text_of(cK, ["show", td])
               and [c["rank"] for z in table_zones(cK, load_all(cK), today) if z["kind"] == "deck" for c in z["cards"] if c["id"] == ta] == [2])
        rc, p = runK(["rank", qb, "5"])
        expect("rank ID N on a question writes its checked date and the ranks file, and says the card placed",
               rc == 0 and p["changed"] == [qb] and p["ranked"] == [{"id": qb, "rank": 5}] and listK() == [tc, ta, tb, qa, qb]
               and "ranked " + qb + " (rank 5)" in text_of(cK, ["rank", qb, "5"]))
        txt = text_of(cK, ["rank", ia, "6"])
        expect("rank ID N on an idea prints `ranked ID (rank N) — Title` and no changed line, the idea being no record written",
               f"ranked {ia} (rank 6){dash_title(load_all(cK), ia)}\n" in txt and "changed" not in txt and listK()[-1] == ia)
        rc, p = runK(["rank", ia, "2"])
        expect("rank ID N refuses a place another card holds, naming --insert and --set, and a gap, as before; the file is as it was",
               rc == 1 and "is held by" in p["problems"][0]["msg"] and "--insert" in p["problems"][0]["msg"] and listK()[-1] == ia
               and runK(["rank", td, "9"])[0] == 1)
        txt = text_of(cK, ["rank", ia, "--clear"])
        rc, p = runK(["rank", ib, "--clear"])
        expect("rank ID --clear says `unranked ID (was N) — Title`, and a card with no place changes nothing",
               f"unranked {ia} (was 6){dash_title(load_all(cK), ia)}\n" in txt and listK() == [tc, ta, tb, qa, qb]
               and rc == 0 and p["unranked"] == [] and p["changed"] == [] and p["reranked"] == [])
        rc, p = runK(["rank", "--set", qb, tc, ta])
        expect("rank --set writes the whole order and says each card it placed and each it cleared, no record written, no question's checked date moved",
               rc == 0 and listK() == [qb, tc, ta] and p["changed"] == []
               and p["ranked"] == [{"id": qb, "rank": 1}, {"id": tc, "rank": 2}, {"id": ta, "rank": 3}]
               and p["unranked"] == [{"id": qa, "was": 4}, {"id": tb, "was": 3}])
        runK(["rank", "--set", ta, tb, tc, qa, qb, ia, ib])
        # each closing takes its card out of the file, the cards below it each moving up a place
        (rK / "res.md").write_text("Done.\n", encoding="utf-8")
        rc, p = runK(["make", ta, "--resolution", str(rK / "res.md")])
        expect("a task made leaves the list, the others moving up and said as re-ranked", rc == 0 and listK() == [tb, tc, qa, qb, ia, ib]
               and [(x["id"], x["from"], x["to"]) for x in p["reranked"]] == [(i, n + 1, n) for n, i in enumerate([tb, tc, qa, qb, ia, ib], 1)]
               and p["changed"] == [ta])
        runK(["draw", tb, "--owner", "agent"])
        rc, p = runK(["abort", tb, "--reason", "no longer needed"])
        expect("a task aborted leaves the list", rc == 0 and listK() == [tc, qa, qb, ia, ib])
        rc, p = runK(["remove", tc, "--reason", "minted twice"])
        expect("a task removed leaves the list", rc == 0 and listK() == [qa, qb, ia, ib])
        rc, p = runK(["wrong", qa, "--reason", "badly put"])
        expect("a question shown wrong leaves the list", rc == 0 and listK() == [qb, ia, ib])
        (rK / "ev.md").write_text("# Ev\n\nA fact.\n", encoding="utf-8")
        rc, p = runK(["finding", "A fact", "--summary", "s", "--evidence", "reference:ev.md", "--answers", qb])
        expect("a question answered by a finding leaves the list", rc == 0 and listK() == [ia, ib])
        runK(["task", "from IA", "--summary", "s", "--ref", ia])
        rc, p = runK(["consume", ia])
        expect("an idea consumed leaves the list", rc == 0 and listK() == [ib])
        rc, p = runK(["remove", ib, "--reason", "nothing in it"])
        expect("an idea removed leaves the list, which holds no item: the file is the title and its paragraph alone, and the check is green",
               rc == 0 and listK() == [] and cK.ranks.read_text(encoding="utf-8") == ranks_text([]) and runK(["check"])[0] == 0)
        cK.ranks.unlink()
        expect("a missing ranks file reads as an empty list: nothing ranked, the check green, and the first ranking writes the file",
               runK(["find", "--ranked"])[1]["records"] == [] and runK(["check"])[0] == 0 and runK(["rank", td, "1"])[0] == 0 and cK.ranks.is_file()
               and listK() == [td])
        # a line of the ranks file that is no item: every write of the file refuses and names it, and writes nothing
        treeK = lambda: {str(x.relative_to(rK)): x.read_bytes() for x in sorted(rK.rglob("*")) if x.is_file()}
        tk1 = runK(["task", "A task beside a stray line", "--summary", "s"])[1]["created"][0]
        cK.ranks.write_text(cK.ranks.read_text(encoding="utf-8") + "- not an item\nwords of the hand\n", encoding="utf-8")
        bad = parse_ranks(cK.ranks.read_text(encoding="utf-8")).bad
        said = [f"{rel(cK, cK.ranks)}:{n} is no item (`{t}`): make it `- ID` or delete it, then run the command again" for n, t in bad]
        was = treeK()
        expect("the ranks file holds two lines that are no item", len(bad) == 2 and listK() == [td])
        # a line anywhere but among the kit's own title and paragraph is no item, one directly under the paragraph (no blank line) included
        plain = ranks_text(["a-1", "b-2"])
        top, para, rest = plain.split("\n\n", 2)
        expect("the kit's own file reads clean, and a line is no item wherever it is written: under the paragraph with or without a blank line, before the title, "
               "in a title or paragraph that is not the kit's, between the items",
               parse_ranks(plain).bad == [] and parse_ranks(ranks_text([])).bad == [] and parse_ranks("").bad == []
               and parse_ranks(f"{top}\n\n{para}\nwords\n\n{rest}").bad == [(4, "words")] and parse_ranks(f"{top}\n\n{para}\n\nwords\n{rest}").bad == [(5, "words")]
               and parse_ranks(f"{top}\n\n{para}\nwords\n{rest}").ids == ["a-1", "b-2"] and parse_ranks(f"words\n{plain}").bad[0] == (1, "words")
               and [n for n, _ in parse_ranks(plain.replace("# Ranks", "# My ranks")).bad] == [1, 3] and [n for n, _ in parse_ranks(plain.replace("The ranked", "My ranked")).bad] == [3]
               and parse_ranks(plain.replace("- a-1\n", "- a-1\nwords\n")).bad == [(6, "words")] and parse_ranks(plain.replace("\n", "\r\n")).bad == [])
        for what, argv in (("a ranking by insert", ["rank", tk1, "1", "--insert"]), ("a ranking by place", ["rank", tk1, "2"]), ("rank --set", ["rank", "--set", tk1, td]),
                           ("a clearing", ["rank", td, "--clear"]), ("a closing of a ranked card", ["remove", td, "--reason", "no longer needed"])):
            rc, p = runK(argv)
            expect(f"planted: {what} while the ranks file holds a line that is no item is refused, each line named, and the tree is as it was",
                   rc == 1 and [x["msg"] for x in p["problems"]] == ["\n".join(said)] and was == treeK())
        rc, p = runK(["remove", tk1, "--reason", "a card that is not ranked"])
        expect("the closing of a card that is not on the list writes no ranks file, so the stray lines do not stop it", rc == 0)
        cK.ranks.write_text(ranks_text([td]), encoding="utf-8")
        tk2 = runK(["task", "A task beside no stray line", "--summary", "s"])[1]["created"][0]
        rc1, p1 = runK(["rank", tk2, "1", "--insert"])
        rc2, p2 = runK(["remove", td, "--reason", "no longer needed"])
        expect("after the lines are deleted a ranking and a closing both pass", rc1 == 0 and rc2 == 0 and listK() == [tk2])


def section_22():
    # the doctor moves the ranks of a tree that holds them in its records into the file
    with tempfile.TemporaryDirectory() as tD:
        rD = Path(tD)
        do_init(rD, build_parser().parse_args(["init"]))
        cD = Config(rD)
        runD = lambda argv: dispatched(cD, argv, today=today, as_json=True, quiet=True)
        newD = lambda argv: runD(argv)[1]["created"][0]
        d1, d2, d3, d4, d5, d6 = (newD(["task", t, "--summary", "s"]) for t in "ABCDEF")
        e1, e2 = newD(["question", "Q", "--summary", "s"]), newD(["idea", "I", "--summary", "s"])
        runD(["remove", d6, "--reason", "closed with a rank"])

        def hold(ranks):  # the records as v0.16 wrote them: each card with its `rank`, in its place; no ranks file
            for i, v in ranks.items():
                r = load_all(cD)[i]
                r.path.write_text(render({**{k: x for k, x in r.fm.items()}, "rank": v}, r.body), encoding="utf-8")
            cD.ranks.unlink(missing_ok=True)
        hold({d1: 4, d2: 4, d3: None, d4: 2, e1: 9, e2: "x", d6: 1, d5: None})
        rc, pl = runD(["check"])
        expect("a record that holds `rank` fails V3 as of an older model, naming the ranks file and `flow doctor`",
               rc == 1 and sum("unknown field rank, of an older model: it reads the ranks file now (`flow doctor`)" == x["msg"] for x in pl["problems"]) == 8)
        rc, pl = runD(["doctor"])
        rank_items = [x for x in pl["mechanical"] if x["class"] == "rank-file"]
        expect("the doctor names each record's `rank` as one item of the class rank-file, the ranks by their number and then by id, a rank that is no number last",
               len(rank_items) == 8 and pl["summary"].get("rank-file") == 8
               and {x["path"]: x["now"] for x in rank_items if "as its item" in x["now"]}
               == {rel(cD, load_all(cD)[i].path): f"moved into {rel(cD, cD.ranks)} as its item {n}, and the field deleted" for n, i in enumerate((d4, d1, d2, e1, e2), 1)})
        treeD = lambda: {str(x.relative_to(rD)): x.read_bytes() for x in sorted(rD.rglob("*")) if x.is_file()}
        cD.ranks.write_text(ranks_text([]) + "\nd4 first, then d1\n", encoding="utf-8")
        was = treeD()
        rc, pl = runD(["doctor", "--fix"])
        expect("planted: `doctor --fix` that would write the ranks file refuses, naming a line that is no item, and writes nothing, the records' fields included",
               rc == 1 and [x["msg"] for x in pl["problems"]] == [f"{rel(cD, cD.ranks)}:5 is no item (`d4 first, then d1`): make it `- ID` or delete it, then run the command again"]
               and was == treeD())
        cD.ranks.unlink()
        rc, pl = runD(["doctor", "--fix"])
        recs_ = load_all(cD)
        expect("doctor --fix writes the ranks file in that order, a closed card and an unranked one left out, deletes the field of all eight, and the check is clean",
               pl["fixed"].get("rank-file") == 8 and parse_ranks(cD.ranks.read_text(encoding="utf-8")).ids == [d4, d1, d2, e1, e2]
               and not any("rank" in r.fm for r in recs_.values()) and [recs_[i]["rank"] for i in (d4, d1, d2, e1, e2, d3, d6)] == [1, 2, 3, 4, 5, None, None]
               and runD(["check"])[0] == 0 and runD(["doctor"])[0] == 0)
        # a tree whose file and fields both hold ranks: the file wins and the fields only go
        hold({d1: 1, d2: 2})
        cD.ranks.write_text(ranks_text([d2, e1]), encoding="utf-8")
        rc, pl = runD(["doctor", "--fix"])
        expect("where the ranks file holds items already the file wins, and the fields are only deleted",
               pl["fixed"].get("rank-file") == 2 and parse_ranks(cD.ranks.read_text(encoding="utf-8")).ids == [d2, e1]
               and not any("rank" in r.fm for r in load_all(cD).values()) and runD(["check"])[0] == 0)


def section_23():
    # the reports of whatsnext and freeze against a base that holds the ranks in its records, and against one that holds the file
    if shutil.which("git"):
        with tempfile.TemporaryDirectory() as tG:
            rG = Path(tG)
            do_init(rG, build_parser().parse_args(["init", "--log", "LOG.md"]))
            cG = Config(rG)
            gitG = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false"]
            git_ = lambda *argv: subprocess.run(gitG + list(argv), cwd=rG, capture_output=True, text=True).stdout.strip()
            runG = lambda argv, day="2026-12-05": dispatched(cG, argv, today=day, as_json=True, quiet=True)
            ga, gb, gc = (runG(["task", t, "--summary", "s"])[1]["created"][0] for t in ("A", "B", "C"))
            runG(["rank", "--set", ga, gb, gc])
            cards = [r for r in load_all(cG).values() if r.type in CARDS]
            for r in cards:  # the commit of the older model: `rank` in each card, no ranks file
                r.path.write_text(render(with_rank(r), r.body), encoding="utf-8")
            cG.ranks.unlink()
            git_("init", "-q")
            git_("add", "-A")
            git_("commit", "-q", "--no-verify", "-m", "the ranks as fields")
            older = git_("rev-parse", "HEAD")
            cG.ranks.write_text(ranks_text([gb, ga, gc]), encoding="utf-8")
            for r in cards:
                r.path.write_text(render(r.fm, r.body), encoding="utf-8")
            runG(["index"])
            change = lambda rep: {x["id"]: x["change"] for x in rep["next"]}
            rc, wn = runG(["report", "whatsnext", "--since", older])
            expect("whatsnext's Next by rank compares with a base whose records hold the ranks: up from, down from, unchanged, the migration no change",
                   rc == 0 and change(wn) == {gb: "up from 2", ga: "down from 1", gc: "unchanged"} and [x["id"] for x in wn["next"]] == [gb, ga, gc])
            rc, fz = runG(["report", "freeze", "--since", older])
            expect("the freeze's table leaves out every card whose only change since such a base is the loss of its rank field",
                   rc == 0 and fz["cards"] == [])
            git_("add", "-A")
            git_("commit", "-q", "--no-verify", "-m", "the ranks in a file")
            runG(["rank", "--set", gc, gb, ga])
            rc, wn = runG(["report", "whatsnext"])
            expect("whatsnext's Next by rank compares with a base that holds the ranks file: the Change column reads each place at that commit",
                   rc == 0 and change(wn) == {gc: "up from 3", gb: "down from 1", ga: "down from 2"} and [x["id"] for x in wn["next"]] == [gc, gb, ga])
            # `flow touched` names the cards re-ranked only where they are twenty or fewer, and counts them where they are more
            git_("add", "-A")
            git_("commit", "-q", "--no-verify", "-m", "a new order")

            def migrated(n):
                """The tree raised to n cards, committed as the model before this one wrote it (`rank` in each card, no ranks file), then migrated by hand;
                returns the commit before the migration."""
                while len([r for r in load_all(cG).values() if r.type in CARDS]) < n:
                    runG(["task", "A filler task", "--summary", "s"])
                git_("add", "-A")
                git_("commit", "-q", "--no-verify", "-m", f"{n} cards")
                cards, order = [r for r in load_all(cG).values() if r.type in CARDS], parse_ranks(cG.ranks.read_text(encoding="utf-8")).ids
                for r in cards:
                    r.path.write_text(render(with_rank(r), r.body), encoding="utf-8")
                cG.ranks.unlink()
                git_("add", "-A")
                git_("commit", "-q", "--no-verify", "-m", f"{n} cards, the ranks as fields")
                before = git_("rev-parse", "HEAD")
                cG.ranks.write_text(ranks_text(order), encoding="utf-8")
                for r in cards:
                    r.path.write_text(render(r.fm, r.body), encoding="utf-8")
                runG(["index"])
                return before
            base = migrated(20)
            rc, pl = runG(["touched", "--since", base])
            expect("twenty cards re-ranked only are named, the ids on one line", rc == 0 and len(pl["reranked_only"]) == 20
                   and f"re-ranked only: {', '.join(pl['reranked_only'])}\n" in text_of(cG, ["touched", "--since", base], day="2026-12-05"))
            base = migrated(21)
            rc, pl = runG(["touched", "--since", base])
            said = text_of(cG, ["touched", "--since", base], day="2026-12-05")
            expect("twenty-one cards re-ranked only are counted, and `--json` keeps every id",
                   rc == 0 and len(pl["reranked_only"]) == 21 and "re-ranked only: 21 card(s), the ids under --json\n" in said and pl["reranked_only"][0] not in said)


def section_24():
    # the reports of whatsnext and freeze: the frame the script prints, a statuses computed against the base, a mark for the agent's lines
    with tempfile.TemporaryDirectory() as t13:
        r13 = Path(t13)
        do_init(r13, build_parser().parse_args(["init", "--log", "LOG.md"]))
        c13 = Config(r13)
        d_old, d_new = "2026-12-01", "2026-12-05"
        txt13 = lambda argv, day=d_new, c=None: text_of(c or c13, argv, day=day)
        js13 = lambda argv, day=d_new, c=None: dispatched(c or c13, argv, today=day, as_json=True, quiet=True)
        if not shutil.which("git"):
            if os.environ.get("CI"):
                expect("git is on PATH in CI, where the reports' comparison is tested", False)
            else:
                print("  --  the reports' comparison not tested: no git on PATH")
        else:
            (r13 / "LOG.md").write_text((r13 / "LOG.md").read_text(encoding="utf-8").replace(
                (r13 / "LOG.md").read_text(encoding="utf-8").split("\n")[2][3:13], d_old), encoding="utf-8")
            (r13 / "ev.md").write_text("# Ev\n\n| ID | Claim |\n|---|---|\n| EV-1 | the bound holds |\n| EV-2 | the bound is sharp |\n| EV-3 | the bound is tight |\n", encoding="utf-8")
            empty = txt13(["report", "whatsnext"], c=c13)
            expect("whatsnext's report in a project with no commit says which comparison it did not make, exits 0, and prints every section, an empty one as one short line",
                   "Not compared: git is absent, or" in empty and "- Inbox: empty" in empty and "- Due: none" in empty
                   and "- Ranked, and blocked or parked: none" in empty and "No ranked card stands outside a hand." in empty
                   and "**Owner's hand: 0 held**" in empty and "Owner's deck: empty" in empty and empty.rstrip().endswith("Work the hand."))
            gitc = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false"]
            git13 = lambda *argv: subprocess.run(gitc + list(argv), cwd=r13, capture_output=True, text=True).stdout.strip()
            git13("init", "-q")
            p13 = js13(["report", "freeze"])[1]
            expect("freeze's report with no committed log entry prints the present state and says why nothing was compared",
                   not p13["compared"] and "has never been committed" in p13["not_compared"] and p13["base"] is None)
            expect("whatsnext's report in a repository with no commit says so, as HEAD names none",
                   "no commit yet" in js13(["report", "whatsnext"])[1]["not_compared"])
            expect("a report that compared nothing prints `Not compared.` under the files' heading and holds no `Compared with` line, no base note",
                   "## Files changed outside the records\n\nNot compared.\n" in txt13(["report", "freeze"]) and p13["files"] == []
                   and "Compared with" not in txt13(["report", "whatsnext"]) and js13(["report", "whatsnext"])[1]["base_note"] is None
                   and js13(["report", "whatsnext"])[1]["uncommitted_entries"] == [])
            q1 = js13(["question", "Does every A have the property B?"], d_old)[1]["created"][0]
            t_ = {}
            for k, title in (("hold", "Write up the table of cases"), ("ret", "Send the note to the list"), ("pas", "Refresh the pins"),
                             ("fresh", "Read the three surveys on C"), ("done", "Draft the budget overrides rule"), ("blk", "Archive the old pilot notes"),
                             ("same", "Check the lockfile"), ("due", "Reply to the reviewer"), ("rm", "Retire the stale list")):
                t_[k] = js13(["task", title] + (["--due", "2026-12-07", "--for", "owner"] if k == "due" else []), d_old)[1]["created"][0]
            q2, q3 = (js13(["question", t], d_old)[1]["created"][0] for t in ("Is the bound sharp at rank two?", "Which solver is fastest?"))
            order = [q1, t_["hold"], t_["ret"], q2, t_["pas"], t_["fresh"], t_["done"], q3, t_["blk"], t_["same"], t_["due"]]
            js13(["rank", "--set"] + order, d_old)
            js13(["draw", t_["hold"], "--owner", "agent"], "2026-11-28")
            js13(["draw", q1, t_["ret"], t_["pas"], "--owner", "agent"], d_old)
            stood13 = [js13(["finding", f"Stood {n}", "--evidence", "stated:ev.md#EV-1"], d_old)[1]["created"][0] for n in range(12)]
            q4 = js13(["question", "Is the bound shown by a probe?"], d_old)[1]["created"][0]
            xs = {k: js13(["finding", f"Held {k}", "--evidence", "stated:ev.md#EV-1"] + (["--evidence", "stated:ev.md#EV-2"] if k == "ret" else []), d_old)[1]["created"][0]
                  for k in ("add", "ret", "note", "rm")}
            (r13 / "e1.md").write_text(f"## {d_old} — set up\n\n**State.** Set up; next is {q1}.\n\n- Named {q1}, {t_['hold']}.\n", encoding="utf-8")
            js13(["log", "add", str(r13 / "e1.md")], d_old)
            git13("add", "-A"); git13("commit", "-q", "-m", "set up")
            base13 = git13("rev-parse", "HEAD")
            # the session: an answer by a new finding, a task returned and one passed with notes, a task done, one parked and one blocked, new cards, rank moves
            fin = js13(["finding", "Every A has the property B", "--evidence", "stated:ev.md#EV-1", "--answers", q1])[1]["created"][0]
            (r13 / "n.md").write_text("Rewrote the table and found a gap in row three.\n", encoding="utf-8")
            js13(["note", t_["hold"], "--body", str(r13 / "n.md")])
            js13(["return", t_["ret"], "--note", "Nothing is under way on it. The table comes first."])
            js13(["pass", t_["pas"], "--to", "owner", "--note", "The send is the owner's. Nothing else remains."])
            js13(["draw", t_["fresh"], t_["done"], "--owner", "agent"])
            (r13 / "res.md").write_text("Written and checked.\n", encoding="utf-8")
            js13(["make", t_["done"], "--resolution", str(r13 / "res.md")])
            js13(["park", q2, "--reason", "set down until the table is done", "--revival", "when the table is complete"])
            js13(["block", t_["blk"], "--on", q3, "--reason", "the solver comes first"])
            fresh = js13(["task", "Check the pins"])[1]["created"][0]
            js13(["rank", t_["fresh"], "1", "--insert"])
            js13(["rank", fresh, "4", "--insert"])
            with (r13 / "INBOX.md").open("a", encoding="utf-8") as f:
                f.write("- Carry the pilot item to the kit session\n- Which solver next?\n")
            (r13 / "e2.md").write_text(f"## {d_new} — the table\n\n**State.** Rewritten; next is {t_['fresh']}.\n\n- Named {q1}.\n", encoding="utf-8")
            js13(["log", "add", str(r13 / "e2.md")])
            rc, fz = js13(["report", "freeze"])
            by = {x["id"]: x for x in fz["cards"]}
            expect("freeze's report compares the records with the commit of the log's newest committed entry and lists each word as was → now",
                   rc == 0 and fz["compared"] and fz["base"] == base13 and by[q1]["change"] == "held → answered"
                   and by[t_["done"]]["change"] == "ready → done" and by[t_["hold"]]["change"] == "held → held"
                   and by[t_["fresh"]]["change"] == "ready → held" and by[t_["ret"]]["change"] == "held → returned"
                   and by[t_["pas"]]["change"] == "held → passed" and by[q2]["change"] == "ready → parked"
                   and by[t_["blk"]]["change"] == "ready → blocked" and by[fin]["change"] == "new" and by[fresh]["change"] == "new, rank 4")
            unranked = js13(["task", "An unranked one"])[1]["created"][0]
            fz = js13(["report", "freeze"])[1]
            by = {x["id"]: x for x in fz["cards"]}
            groups = [x["group"] for x in fz["cards"]]
            expect("a new card unranked reads `new, unranked`, and the table lists closed cards first, then held, returned, new and the rest",
                   by[unranked]["change"] == "new, unranked" and groups == sorted(groups) and fz["cards"][0]["id"] == q1
                   and {x["id"] for x in fz["cards"] if x["group"] == 3} == {fin, fresh, unranked}
                   and not {t_["same"], t_["due"]} & set(by))
            expect("a card whose only change is its rank is left out of the freeze's table, and a title is the record's, whole",
                   t_["same"] not in by and by[q1]["title"] == "Does every A have the property B?")
            expect("the clause is the first sentence of the note the transition wrote, or the reason, or what it closed by, or `minted`; none invented",
                   by[t_["ret"]]["clause"] == "Nothing is under way on it" and by[t_["pas"]]["clause"] == "The send is the owner's"
                   and by[t_["hold"]]["clause"] == "Rewrote the table and found a gap in row three" and by[t_["done"]]["clause"] == "Written and checked"
                   and by[q1]["clause"] == f"answered by `{fin}`" and by[q2]["clause"] == "set down until the table is done"
                   and by[t_["blk"]]["clause"] == "the solver comes first" and by[fin]["clause"] == "minted" and by[t_["fresh"]]["clause"] == "drawn into the hand")
            ftxt = txt13(["report", "freeze"])
            expect("freeze's text opens with the agent's lead, lists the sections in order, the checklist as `flow state --check` lists it, and marks each line of the agent's",
                   ftxt.startswith("AGENT: ") and [l for l in ftxt.split("\n") if l.startswith("## ")] == [
                       "## Cards since the last freeze", "## Files changed outside the records", "## Needs you", "## Also done", "## Checklist",
                       "## Next session starts with"]
                   and all(f"- {s}: AGENT: " in ftxt for s in SESSION_STEPS) and f"| `{q1}` | Does every A have the property B? | held → answered |" in ftxt
                   and "(the inbox: 2 items)" in ftxt and js13(["report", "freeze"])[1]["checklist"] == list(SESSION_STEPS))
            fz = js13(["report", "freeze"])[1]
            fx = {x["path"]: x for x in fz["files"]}
            sect = ftxt.split("## Files changed outside the records\n\n")[1].split("\n\n")[0].split("\n")
            expect("freeze's report lists the files changed outside the records with their lines, a tracked file's from the diff and an untracked one's from its "
                   "count, sorted by path; the records, the index and the log are not listed; under --json a key `files`",
                   fx["INBOX.md"] == {"path": "INBOX.md", "added": 2, "removed": 0} and fx["n.md"] == {"path": "n.md", "added": 1, "removed": 0}
                   and fx["e2.md"]["added"] == 5 and [x["path"] for x in fz["files"]] == sorted(fx)
                   and "- `INBOX.md` (+2 −0)" in sect and "- `n.md` (+1 −0)" in sect
                   and not any(x["path"].startswith("records/") or x["path"] == "LOG.md" for x in fz["files"]) and not any("LOG.md" in l for l in sect))
            (r13 / "blob.bin").write_bytes(b"\0\1\2\3")
            fz = js13(["report", "freeze"])[1]
            expect("a binary file is listed as binary, `added` and `removed` null under --json",
                   "- `blob.bin` (binary)" in txt13(["report", "freeze"]) and {x["path"]: x for x in fz["files"]}["blob.bin"] == {"path": "blob.bin", "added": None, "removed": None})
            (r13 / "blob.bin").unlink()
            (r13 / "bulk").mkdir()
            for n in range(22):
                (r13 / "bulk" / f"f{n:02d}.txt").write_text("x\n", encoding="utf-8")
            bulk_n = len(js13(["report", "freeze"])[1]["files"])
            btxt = txt13(["report", "freeze"]).split("## Files changed outside the records\n\n")[1].split("\n\n")[0].split("\n")
            expect("more than twenty files print twenty and `and N more`, while --json holds every file",
                   len(btxt) == 21 and btxt[-1] == f"- and {bulk_n - 20} more: flow report freeze --all lists each" and bulk_n >= 22
                   and sum(1 for x in js13(["report", "freeze"])[1]["files"] if x["path"].startswith("bulk/")) == 22)
            for f in (r13 / "bulk").iterdir():
                f.unlink()
            (r13 / "bulk").rmdir()
            gone = js13(["task", "Duplicate of another"])[1]["created"][0]
            js13(["remove", gone, "--reason", "duplicate of another. Nothing was started."])
            js13(["remove", t_["rm"], "--reason", "the list is stale. Nothing was started."])
            odd = js13(["task", "Pipe | tick `x` star *y*"])[1]["created"][0]
            fz = js13(["report", "freeze"])[1]
            byg = {x["id"]: x for x in fz["cards"]}
            expect("a title holding a pipe, a backtick and a star stays whole in the table, the pipe escaped, the row as many cells as the head",
                   f"| `{odd}` | Pipe \\| tick `x` star *y* | new, unranked |" in txt13(["report", "freeze"]) and byg[odd]["title"] == "Pipe | tick `x` star *y*")
            expect("a card closed with a reason and no note (removed, aborted, wrong, impossible) has the reason's first sentence as its clause, not a place for the agent",
                   byg[t_["rm"]]["change"] == "ready → removed" and byg[t_["rm"]]["clause"] == "the list is stale")
            expect("a record new since the base has `minted` as its clause, a removal's reason notwithstanding",
                   byg[gone]["change"] == "new, removed" and byg[gone]["clause"] == "minted")
            fin2 = js13(["finding", "Every B has the property A", "--evidence", "stated:ev.md#EV-1"])[1]["created"][0]
            (r13 / "cc.md").write_text("Opened the table and read row one.\n", encoding="utf-8")
            js13(["crosscheck", fin2, "--by", "a fresh second reader (one cold read), corrected: two", "--body", str(r13 / "cc.md")])
            fz = js13(["report", "freeze"])[1]
            byf = {x["id"]: x for x in fz["cards"]}
            expect("planted: a finding minted and then read by `flow crosscheck` in the session reads `minted`, not the reader's words, in the table",
                   byf[fin2]["clause"] == "minted" and f"| `{fin2}` | Every B has the property A | new | minted |" in txt13(["report", "freeze"]))
            expect("the freeze's checklist ends with the line that lets the clean items share one line",
                   [l for l in txt13(["report", "freeze"]).split("\n") if "clean items" in l] == ["AGENT: the clean items may share one line"])
            for i in stood13[:8]:
                js13(["set", i, "value", "high", "--note", "judged"])
            fz = js13(["report", "freeze"])[1]
            ftxt = txt13(["report", "freeze"])
            expect("findings that stood at the base and changed, ten or fewer, are a row each, with finding_groups under --json",
                   all(f"| `{i}` | Stood {n} |" in ftxt for n, i in enumerate(stood13[:8])) and "findings |" not in ftxt and "freeze --all`" not in ftxt
                   and fz["finding_groups"] == [{"kind": "value changed", "count": 8, "ids": stood13[:8]}])
            for i in stood13[8:10]:
                js13(["set", i, "value", "high", "--note", "judged"])
            ftxt = txt13(["report", "freeze"])
            expect("exactly ten findings that stood at the base and changed are a row each, none grouped",
                   all(f"| `{i}` |" in ftxt for i in stood13[:10]) and "findings |" not in ftxt and "freeze --all`" not in ftxt)
            js13(["set", stood13[10], "value", "high", "--note", "judged"])
            ftxt = txt13(["report", "freeze"])
            expect("the eleventh is the first to group them, a row a kind and no row of a finding that stood",
                   "| 11 findings | value changed | standing → standing |  |" in ftxt and not any(f"| `{i}` |" in ftxt for i in stood13[:11]))
            for n, i in enumerate(stood13[8:11]):
                js13(["set", i, "value", "high", "--note", "judged"])
                js13(["set", i, "title", f"Stood again {n}", "--note", "reworded"])
            js13(["remove", stood13[11], "--reason", "no longer wanted"])
            fz = js13(["report", "freeze"])[1]
            ftxt = txt13(["report", "freeze"])
            expect("more than ten of them are one row a kind of change, the card's cell `N findings`, the clause empty, a line saying --all lists each",
                   "| 11 findings | value changed | standing → standing |  |" in ftxt and "| 3 findings | title or summary changed | standing → standing |  |" in ftxt
                   and "| 1 finding | removed | standing → removed |  |" in ftxt and "`flow report freeze --all` lists each." in ftxt
                   and not any(f"| `{i}` |" in ftxt for i in stood13) and f"| `{fin}` |" in ftxt and f"| `{fin2}` |" in ftxt)
            expect("under --json the rows are all there and finding_groups carries the kinds with counts and ids",
                   set(stood13) <= {x["id"] for x in fz["cards"]}
                   and {g["kind"]: (g["count"], g["ids"]) for g in fz["finding_groups"]} == {
                       "title or summary changed": (3, stood13[8:11]), "value changed": (11, stood13[:11]), "removed": (1, [stood13[11]])})
            allt = txt13(["report", "freeze", "--all"])
            expect("--all prints every finding's row and no grouped one",
                   all(f"| `{i}` |" in allt for i in stood13) and "findings |" not in allt and "finding |" not in allt and "lists each" not in allt)

            class Fields(dict):
                __getitem__ = dict.get
                body = ""
            base_f = Fields(evidence=["a"], exception=None, crosscheck=None, title="T", summary="S", value=None, state="standing")
            kind = lambda **kw: finding_changes(base_f, Fields({**base_f, **kw}))
            expect("each kind of change of a finding is computed from its fields at the base and now, one finding under each that applies, `other` for none named",
                   kind(evidence=["a", "b"]) == ["evidence added or swapped"] and kind(evidence=["b"]) == ["evidence added or swapped"]
                   and kind(evidence=[]) == ["evidence retired"] and kind(exception="x") == ["exception set"]
                   and finding_changes(Fields({**base_f, "evidence": ["a", "b"]}), Fields({**base_f, "evidence": ["a"]})) == ["evidence retired"]
                   and finding_changes(Fields({**base_f, "evidence": ["a", "b"]}), Fields({**base_f, "evidence": ["b", "c"]})) == ["evidence added or swapped"]
                   and finding_changes(Fields({**base_f, "evidence": ["a", "b"]}), Fields({**base_f, "evidence": ["b", "a"]})) == ["other"]
                   and finding_changes(Fields({**base_f, "exception": "x"}), base_f) == ["exception removed"] and kind(crosscheck={"by": "w"}) == ["crosscheck written"]
                   and finding_changes(Fields({**base_f, "crosscheck": {"by": "w"}}), base_f) == ["crosscheck cleared"]
                   and kind(summary="S2", value="high") == ["title or summary changed", "value changed"]
                   and kind(evidence=["b"], crosscheck={"by": "w"}, state="removed") == ["evidence added or swapped", "crosscheck written", "removed"]
                   and kind(tags=["x"]) == ["tags changed"] and kind() == ["other"] and finding_changes(base_f, None) == ["removed"])
            read_f = Fields({**base_f, "crosscheck": {"by": "w", "date": "d1"}})
            expect("a crosscheck whose reader or day differs from the base's is written again, an equal one with no note of its own not",
                   all(finding_changes(read_f, Fields({**read_f, "crosscheck": c})) == ["crosscheck written"] for c in ({"by": "x", "date": "d1"}, {"by": "w", "date": "d2"}))
                   and finding_changes(read_f, Fields(read_f)) == ["other"])

            # an impossible question and a removed finding read their own clause; a retire and an addition are named
            js13(["impossible", q4, "--by", fin])
            js13(["set", xs["note"], "value", "high", "--note", "judged"])
            js13(["remove", xs["note"], "--reason", "The probe was wrong. Second sentence."])
            js13(["remove", xs["rm"], "--reason", "The probe was wrong. Second sentence."])
            js13(["evidence", xs["add"], "stated:ev.md#EV-3"])
            js13(["evidence", xs["ret"], "--retire", "stated:ev.md#EV-2", "--reason", "The probe b repeats a. It adds nothing."])
            fz = js13(["report", "freeze"])[1]
            byx = {x["id"]: x["clause"] for x in fz["cards"]}
            expect("a question shown impossible by a finding reads `shown impossible by` the finding, and a removed finding the first sentence of its reason",
                   byx[q4] == f"shown impossible by `{fin}`" and byx[xs["rm"]] == "The probe was wrong")
            expect("planted: a finding that took a dated note and was then removed reads the reason, not the note",
                   byx[xs["note"]] == "The probe was wrong")
            expect("an item added to a finding that stood at the base is named in its clause, with no note written, and a retire reads its note",
                   byx[xs["add"]] == "evidence `stated:ev.md#EV-3` added"
                   and byx[xs["ret"]] == "evidence `stated:ev.md#EV-2` retired: The probe b repeats a")
            expect("the groups of the two evidence kinds come in the order the kinds are listed, the addition's first, each holding its finding",
                   [(g["kind"], g["ids"]) for g in fz["finding_groups"] if g["kind"].startswith("evidence")]
                   == [("evidence added or swapped", [xs["add"]]), ("evidence retired", [xs["ret"]])])
            js13(["evidence", xs["ret"], "stated:ev.md#EV-3"])
            fz = js13(["report", "freeze"])[1]
            byx = {x["id"]: x["clause"] for x in fz["cards"]}
            kinds13 = {g["kind"]: g["ids"] for g in fz["finding_groups"]}
            expect("after a retire and an addition in one session the clause holds the retire's note, then the addition, joined with `; `, and the finding is under the addition's kind alone",
                   byx[xs["ret"]] == "evidence `stated:ev.md#EV-2` retired: The probe b repeats a; evidence `stated:ev.md#EV-3` added"
                   and kinds13["evidence added or swapped"] == [xs["add"], xs["ret"]] and "evidence retired" not in kinds13 and "evidence changed" not in kinds13)
            xtxt = txt13(["report", "freeze", "--all"])
            expect("the text's row of a finding with an item added and no note reads the addition",
                   f"| `{xs['add']}` | Held add | standing → standing | evidence `stated:ev.md#EV-3` added |" in xtxt)
            js13(["evidence", xs["add"], "--retire", "stated:ev.md#EV-3", "--reason", "A swap undone."])
            js13(["evidence", xs["add"], "--replace", "stated:ev.md#EV-1", "stated:ev.md#EV-2"])
            fz = js13(["report", "freeze"])[1]
            byx = {x["id"]: x["clause"] for x in fz["cards"]}
            expect("an item swapped in by --replace is named by the replace's note, so the report adds no `added` clause for it",
                   "added" not in (byx[xs["add"]] or "") and "replaced by" in (byx[xs["add"]] or ""))

            expect("the freeze's text says which commit it compares with, so a run after the commit is not read as a freeze with no change",
                   f"Compared with `{base13[:7]}`, the commit of the log's entry of {d_old}, no freeze being marked yet." in ftxt)
            # whatsnext: HEAD is the base, so the session's changes are uncommitted
            rc, wn = js13(["report", "whatsnext"])
            hand = {c["id"]: c["status"] for h in wn["hands"] for c in h["cards"]}
            expect("whatsnext's report compares with HEAD: a card drawn since reads `drawn now`, one held at HEAD `held since DATE (N days)`, each with its rank",
                   rc == 0 and wn["base"] == git13("rev-parse", "HEAD") and hand[t_["fresh"]] == "drawn now, rank 1"
                   and hand[t_["hold"]] == "held since 2026-11-28 (7 days), rank 2")
            wtxt = txt13(["report", "whatsnext"])
            day13 = git13("log", "-n", "1", "--format=%cs")
            expect("whatsnext's report says what it compared with after the lead line; one entry of today that no commit has adds no sentence",
                   f"Compared with `{base13[:7]}`, `HEAD`, the commit of {day13}.\n" in wtxt and wtxt.index("AGENT: the lead line") < wtxt.index("Compared with")
                   and "no commit has" not in wtxt and wn["base_note"] is None and wn["uncommitted_entries"] == [{"date": d_new, "headline": "the table"}])
            wlater = txt13(["report", "whatsnext"], day="2026-12-06")
            expect("one entry no commit has, dated before today, adds the sentence naming it, its day, and what the statuses include; under --json base_note and uncommitted_entries",
                   f"The log holds 1 entry no commit has, of {d_new}: the statuses below include what their sessions changed.\n" in wlater
                   and js13(["report", "whatsnext"], "2026-12-06")[1]["base_note"] == f"The log holds 1 entry no commit has, of {d_new}: the statuses below include what their sessions changed."
                   and js13(["report", "whatsnext"], "2026-12-06")[1]["uncommitted_entries"] == [{"date": d_new, "headline": "the table"}])
            log13 = (r13 / "LOG.md").read_text(encoding="utf-8")
            (r13 / "e3.md").write_text(f"## {d_new} — a second session\n\n**State.** Again.\n", encoding="utf-8")
            js13(["log", "add", str(r13 / "e3.md")])
            expect("two entries of today no commit has add the sentence too, with the day once",
                   f"The log holds 2 entries no commit has, of {d_new}: the statuses below include what their sessions changed.\n" in txt13(["report", "whatsnext"]))
            (r13 / "LOG.md").write_text(log13, encoding="utf-8")
            (r13 / "e3.md").unlink()
            left = {x["id"]: x for x in wn["left_the_hand"]}
            expect("under the agent's hand a table lists the cards that left it, where each went and why (the note's first sentence): a closed card by its state, a returned and a passed card",
                   left[q1]["went"] == "answered" and left[t_["ret"]]["went"] == "returned" and left[t_["ret"]]["why"] == "Nothing is under way on it"
                   and left[t_["pas"]]["went"] == "passed to owner" and "Left the hand since the base:" in wtxt)
            allnext = {x["id"]: x["change"] for x in js13(["report", "whatsnext", "--top", "20"])[1]["next"]}
            expect("Next by rank compares each rank with its rank at the base: down from, up from, unchanged, new",
                   allnext[fresh] == "new" and allnext[t_["ret"]] == "unchanged" and allnext[q2] == "down from 4"
                   and allnext[q3] == "up from 8" and allnext[t_["same"]] == "up from 10")
            expect("a deck's card that arrived since the base reads `passed now`, and the owner's deck's status is completed by the agent, marked",
                   any(c["id"] == t_["pas"] and c["status"].startswith("passed now") for d in wn["decks"] for c in d["cards"])
                   and f"AGENT: complete each status above" in wtxt)
            two = js13(["report", "whatsnext", "--top", "2"])[1]
            expect("--top N lists N cards of `Next by rank` and counts the rest in one line",
                   len(two["next"]) == 2 and two["next_rest_count"] == len(allnext) - 2 and f"{len(allnext) - 2} more ranked cards" in txt13(["report", "whatsnext", "--top", "2"]))
            rc, bad = js13(["report", "whatsnext", "--top", "0"])
            expect("planted: --top 0 is refused", rc == 1 and "--top 0" in bad["problems"][0]["msg"])
            expect("Watching prints the ranked cards that are blocked or parked with why, and the due dates; the agent's two lines are marked",
                   f"`{q2}`, parked" in wtxt and f"`{t_['blk']}`, blocked on `{q3}`" in wtxt and f"`{t_['due']}` Reply to the reviewer, 2026-12-07 (in 2 days)" in wtxt
                   and wtxt.count("- AGENT: ") == 2)
            expect("Housekeeping prints the inbox's count and whether the log's top entry was added since the base, the checks left to the agent",
                   "- Inbox: 2 items" in wtxt and "- Log entry: added (top entry: " in wtxt and "- Checks: AGENT: " in wtxt)
            expect("every line the script leaves to the agent opens with or holds the one mark, and none holds prose in its place",
                   wtxt.startswith("AGENT: ") and "**Needs you:** AGENT: " in wtxt and wn["mark"] == "AGENT:" and "lead" in wn["agent"])
            # --since REV
            git13("add", "-A"); git13("commit", "-q", "-m", "the session")
            rc, same = js13(["report", "whatsnext"])
            expect("with the session committed, HEAD is the base and nothing since it is a draw, a pass or a new card",
                   rc == 0 and all("drawn now" not in c["status"] for h in same["hands"] for c in h["cards"]) and same["left_the_hand"] == [])
            expect("run after the session's commit, the freeze's report names the new base and says no card changed since it",
                   f"No card changed since `{git13('rev-parse', 'HEAD')[:7]}`." in txt13(["report", "freeze"]))
            rc, since = js13(["report", "whatsnext", "--since", base13])
            hs = {c["id"]: c["status"] for h in since["hands"] for c in h["cards"]}
            expect("--since REV compares with that commit, as the freeze's base does", rc == 0 and since["base"] == base13 and hs[t_["fresh"]] == "drawn now, rank 1"
                   and js13(["report", "freeze", "--since", base13])[1]["base"] == base13)
            expect("--since REV is named in the `Compared with` line in its own form",
                   f"Compared with `{base13[:7]}` (`--since {base13}`).\n" in txt13(["report", "whatsnext", "--since", base13]))
            expect("run after the session's commit, the freeze's report lists no file outside the records",
                   f"No file outside the records changed since `{git13('rev-parse', 'HEAD')[:7]}`." in txt13(["report", "freeze"])
                   and js13(["report", "freeze"])[1]["files"] == [])
            rc, nope = js13(["report", "freeze", "--since", "no-such-rev"])
            expect("planted: --since a commit that does not exist is refused", rc == 1 and "no such commit" in nope["problems"][0]["msg"])
            # the tree without git: the present state, and the comparison said not made, nothing refused
            with tempfile.TemporaryDirectory() as t14:
                r14 = Path(t14)
                shutil.copytree(r13, r14, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
                c14 = Config(r14)
                rc, ng = js13(["report", "freeze"], c=c14)
                rc2, ng2 = js13(["report", "whatsnext"], c=c14)
                expect("without git, both reports print the present state, name the comparison they did not make, and refuse nothing",
                       rc == 0 and rc2 == 0 and not ng["compared"] and not ng2["compared"] and "not in a work tree" in ng["not_compared"]
                       and "Not compared:" in txt13(["report", "whatsnext"], c=c14) and "Not compared:" in txt13(["report", "freeze"], c=c14)
                       and {c["id"] for c in ng["cards"]} == {t_["hold"], t_["fresh"]}
                       and any(c["status"].startswith("held since") for h in ng2["hands"] for c in h["cards"]))
            expect("a report writes nothing: the tree is as it was", git13("status", "--porcelain") == "")


def section_25():
    # the freeze's mark: the report's base is the previous freeze, read from the commits and not from the tree
    with tempfile.TemporaryDirectory() as t16:
        r16 = Path(t16)
        do_init(r16, build_parser().parse_args(["init", "--log", "LOG.md"]))
        c16 = Config(r16)
        d0, d1, d2, d3 = "2026-11-20", "2026-12-01", "2026-12-05", "2026-12-08"
        js16 = lambda argv, day=d2: dispatched(c16, argv, today=day, as_json=True, quiet=True)
        txt16 = lambda argv, day=d2: text_of(c16, argv, day=day)
        if not shutil.which("git"):
            if os.environ.get("CI"):
                expect("git is on PATH in CI, where the freeze's mark is tested", False)
            else:
                print("  --  the freeze's mark not tested: no git on PATH")
        else:
            gitc = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false"]
            git16 = lambda *argv: subprocess.run(gitc + list(argv), cwd=r16, capture_output=True, text=True).stdout.strip()
            commit16 = lambda msg: (git16("add", "-A"), git16("commit", "-q", "--no-verify", "-m", msg), git16("rev-parse", "HEAD"))[2]
            put16 = lambda day, head, state, *more: ((r16 / "e.md").write_text(f"## {day} — {head}\n\n**State.** {state}\n" + "".join(f"\n{m}\n" for m in more),
                                                     encoding="utf-8"), js16(["log", "add", str(r16 / "e.md")] + (["--freeze"] if head.endswith("(frozen)") else []), day))
            log16 = r16 / "LOG.md"
            git16("init", "-q")
            log16.write_text("# Log\n", encoding="utf-8")
            q = js16(["question", "Does every A have the property B?"], d0)[1]["created"][0]
            js16(["wrong", q, "--reason", "the question was ill posed. Nothing was read."], d0)
            t0 = js16(["task", "Write up the table of cases"], d0)[1]["created"][0]
            q2 = js16(["question", "Is B bounded?"], d0)[1]["created"][0]
            js16(["wrong", q2, "--reason", "the question was ill posed. Nothing was read."], d0)
            t0b = js16(["task", "Check the bound"], d0)[1]["created"][0]
            js16(["draw", t0b, "--owner", "agent"], d0)
            put16(d0, "set up", f"Set up; {q} and {t0} are named.")
            c0 = commit16("set up")
            # a log with no mark takes today's base, and says so
            t1 = js16(["task", "Check the lockfile"], d1)[1]["created"][0]
            rc, fz = js16(["report", "freeze"], d1)
            expect("a log with no Freeze paragraph takes today's base, the commit of its newest committed entry, and the report says so",
                   rc == 0 and fz["base"] == c0 and {x["id"] for x in fz["cards"]} == {t1}
                   and f"Compared with `{c0[:7]}`, the commit of the log's entry of {d0}, no freeze being marked yet." in txt16(["report", "freeze"], d1)
                   and "the log holds no Freeze paragraph" in txt16(["state"], d1))
            expect("the same report adds, after its `Compared with` line, one line on the base until a Freeze paragraph is committed, and `--json` carries it",
                   f"no freeze being marked yet.\n{UNMARKED_BASE_NOTE}\n" in txt16(["report", "freeze"], d1) and fz["base_note"] == UNMARKED_BASE_NOTE
                   and js16(["report", "freeze", "--since", c0], d1)[1]["base_note"] is None
                   and UNMARKED_BASE_NOTE not in txt16(["report", "freeze", "--since", c0], d1))
            # `flow log add --freeze` writes the paragraph, once
            put16(d1, "frozen (frozen)", f"Frozen; {t1} is named.")
            marked = log16.read_text(encoding="utf-8")
            expect("`flow log add --freeze` adds `**Freeze.** TODAY.` as the last paragraph of the entry, above the next entry",
                   f"named.\n\n**Freeze.** {d1}.\n\n## {d0} — set up" in marked and marked.count("**Freeze.**") == 1)
            put16(d1, "again (frozen)", "Frozen again.", f"**Freeze.** {d1}. The gates passed.")
            again = log16.read_text(encoding="utf-8")
            expect("`--freeze` adds no second paragraph where the entry holds one, and keeps what that paragraph says",
                   again.count("**Freeze.**") == 2 and f"**Freeze.** {d1}.\nThe gates passed." in again)
            log16.write_text(marked, encoding="utf-8")
            f1 = commit16("freeze one")
            # a question closed at the base, reopened and then removed in the session: the removal's reason is the clause
            js16(["reopen", q, "--reason", "the proof had a gap"])
            js16(["remove", q, "--reason", "duplicate of another. Nothing was started."])
            js16(["reopen", q2, "--reason", "the proof had a gap"])
            js16(["park", q2, "--reason", "waits for the reviewer. Nothing was read.", "--revival", "on the owner's word", "--tag", "revival-owner"])
            js16(["return", t0b, "--note", "back in the deck. Nothing was read."])
            js16(["draw", t0b, "--owner", "agent"])
            t2 = js16(["task", "Draft the budget overrides rule"])[1]["created"][0]
            put16(d2, "mid-session", f"Under way; {t2} is drafted.")
            m = commit16("mid-session")
            t3 = js16(["task", "Reply to the reviewer"])[1]["created"][0]
            rc, p = js16(["state", "--check"])
            expect("planted: a top entry dated today and holding no Freeze paragraph fails `flow state --check`, with the line to add",
                   rc == 1 and sum("holds no Freeze paragraph" in x["msg"] for x in p["problems"]) == 1
                   and f"`**Freeze.** {d2}.`" in p["problems"][0]["msg"] and "flow log add FILE --freeze" in p["problems"][0]["msg"])
            rc, fz = js16(["report", "freeze"])
            by = {x["id"]: x for x in fz["cards"]}
            expect("an entry committed mid-session without the paragraph leaves the report's base at the freeze before: the session's cards are all listed",
                   rc == 0 and fz["base"] == f1 != m and {t2, t3} <= set(by) and by[t2]["change"] == "new, unranked"
                   and f"Compared with `{f1[:7]}`, the freeze of {d1}." in txt16(["report", "freeze"])
                   and UNMARKED_BASE_NOTE not in txt16(["report", "freeze"]) and js16(["report", "freeze"])[1]["base_note"] is None)
            expect("a card reopened and then removed in one session reads the removal's reason, not the reopening's note",
                   by[q]["change"] == "wrong → removed" and by[q]["clause"] == "duplicate of another")
            expect("a card reopened and then parked reads the park's reason, a card returned and drawn again the draw",
                   by[q2]["clause"] == "waits for the reviewer" and by[t0b]["clause"] == "drawn into the hand")
            p = js16(["touched"])[1]
            expect("`flow touched` keeps its base, the commit of the newest committed entry, and lists what changed since it",
                   f"since {m[:12]}, the commit of the log's entry of {d2}" in p["base"] and [x["id"] for x in p["touched"]] == [t3])
            # the entry extended with the paragraph at the freeze: in the tree and in no commit, it is this freeze's own and no base
            log16.write_text(log16.read_text(encoding="utf-8").replace(f"\n\n## {d1} — frozen", f"\n\n**Freeze.** {d2}. {t3} is named.\n\n## {d1} — frozen", 1), encoding="utf-8")
            rc, p = js16(["state", "--check"])
            expect("the entry extended with the paragraph passes `flow state --check`", rc == 0 and not p["problems"])
            kept = log16.read_text(encoding="utf-8")
            log16.write_text(kept.replace(f"**Freeze.** {d2}. {t3} is named.", f"**Freeze.**\n{d2}. {t3} is named."), encoding="utf-8")
            rc, p = js16(["state", "--check"])
            expect("a Freeze paragraph whose label stands alone on its line and whose day opens the next passes `flow state --check`",
                   rc == 0 and not p["problems"])
            ls_split = ["## 2026-03-02 — x", "", "**State.** s.", "", "**Freeze.** ", "2026-03-02. Gates.", "", "**Freeze.**", "2026-03-03."]
            expect("freeze_day reads the split mark, trailing blanks allowed, as the first paragraph opening with the label and a day",
                   freeze_day(ls_split, 0, 6) == "2026-03-02" and freeze_day(ls_split, 0, len(ls_split)) == "2026-03-02"
                   and newest_freeze(["\n".join(ls_split)]) == ("2026-03-02", ls_split[0], 0))
            expect("a split mark needs a day on the next line, a paragraph of its own, and no code fence",
                   freeze_day(["## 2026-03-02 — x", "", "**Freeze.**", "", "2026-03-02."], 0, 5) is None
                   and freeze_day(["## 2026-03-02 — x", "", "**Freeze.**", "the day", "2026-03-02."], 0, 5) is None
                   and freeze_day(["## 2026-03-02 — x", "text", "**Freeze.**", "2026-03-02."], 0, 4) is None
                   and freeze_day(["## 2026-03-02 — x", "", "**Freeze.** now", "2026-03-02."], 0, 4) is None
                   and freeze_day(["## 2026-03-02 — x", "", "```", "**Freeze.**", "2026-03-02.", "```"], 0, 6) is None
                   and freeze_day(["## 2026-03-02 — x", "", "**Freeze.**", "2026-13-45."], 0, 4) is None)
            log16.write_text(kept, encoding="utf-8")
            put16(d1, "split (frozen)", "Frozen once more.", f"**Freeze.**\n{d1}. The gates passed.")
            expect("`--freeze` adds no second mark to a file holding the split one",
                   log16.read_text(encoding="utf-8").count("**Freeze.**") == marked.count("**Freeze.**") + 1)
            log16.write_text(kept, encoding="utf-8")
            expect("`flow state` prints the day of the newest Freeze paragraph on a line of its own after its first line",
                   txt16(["state"]).split("\n")[1] == f"LOG.md: the newest Freeze paragraph is of {d2}")
            fz = js16(["report", "freeze"])[1]
            expect("a Freeze paragraph in the tree and in no commit is not the base", fz["base"] == f1 and {t2, t3} <= {x["id"] for x in fz["cards"]})
            f2 = commit16("freeze two")
            fz = js16(["report", "freeze"])[1]
            expect("once committed, the paragraph's commit is the base, the report run after it lists no card and says which freeze",
                   fz["base"] == f2 and fz["cards"] == [] and f"Compared with `{f2[:7]}`, the freeze of {d2}." in txt16(["report", "freeze"]))
            # two freezes on one day, the same paragraph text in both entries: the newest one's commit is the base
            t5 = js16(["task", "Second pass"])[1]["created"][0]
            put16(d2, "again (frozen)", f"Frozen again; {t5} is named.")
            f2b = commit16("freeze two again")
            fz = js16(["report", "freeze"])[1]
            expect("the same paragraph text in two entries: the base is the commit of the newest entry's, not the first of that text",
                   fz["base"] == f2b != f2 and fz["cards"] == [])
            # the mark in an archive file: the entries archived, the newest committed Freeze paragraph read there, its first commit still the base
            put16(d3, "after", "A later entry.")
            commit16("a later entry")
            js16(["log", "archive", "--before", "2026-12-07"], d3)
            commit16("archive")
            expect("the archive files hold the entries moved, the log's own text none of the marks", "**Freeze.**" not in log16.read_text(encoding="utf-8")
                   and newest_freeze([log16.read_text(encoding="utf-8")]) is None and (r16 / "LOG-archive" / "2026-12.md").is_file())
            t4 = js16(["task", "Archive the old notes"], d3)[1]["created"][0]
            rc, fz = js16(["report", "freeze"], d3)
            expect("the mark is found in an archive file, and its first appearance, in the log before the move, is the base",
                   rc == 0 and fz["base"] == f2b and [x["id"] for x in fz["cards"]] == [t4]
                   and f"the freeze of {d2}." in txt16(["report", "freeze"], d3) and txt16(["state"], d3).split("\n")[1] == f"LOG.md: the newest Freeze paragraph is of {d2}")
            expect("`--since` stays a flag of the report", js16(["report", "freeze", "--since", c0], d3)[1]["base"] == c0)
            # the log renamed: the paragraph's first appearance is followed under the old name
            git16("mv", "LOG.md", "HIST.md")
            toml16 = r16 / "flow.toml"
            toml16.write_text(toml16.read_text(encoding="utf-8").replace('log = "LOG.md"', 'log = "HIST.md"'), encoding="utf-8")
            c16 = Config(r16)
            commit16("the log renamed")
            expect("a renamed log leaves the base at the commit where the paragraph first appeared, not the rename's",
                   js16(["report", "freeze"], d3)[1]["base"] == f2b)


def section_26():
    # a title in a report's table cell: a pipe escaped, the backslashes before it doubled, read back as a table reads it
    def split_row(row):  # as GitHub splits a row: a backslash escapes the next character, an unescaped pipe splits; the cells unescaped
        cells, cur, i = [], "", 1
        while i < len(row) - 1:
            if row[i] == "\\" and i + 1 < len(row) - 1 and row[i + 1] in "\\|":
                cur, i = cur + row[i + 1], i + 2
            elif row[i] == "|":
                cells, cur, i = cells + [cur.strip()], "", i + 1
            else:
                cur, i = cur + row[i], i + 1
        return cells + [cur.strip()]
    for title in ("a \\| b", "a \\\\| b", "a | b", "a \\ b", "a \\\\\\| b", "a\\", "a \\|", "|"):
        table = report_table(["Card", "Title", "Status"], [["`task-0001`", title, "drawn"]])
        expect(f"a title {title!r} gives a row with as many cells as the header, and the cell reads back as the title",
               [len(split_row(x)) for x in table] == [3, 3, 3] and split_row(table[2])[1] == title)
    expect("planted: the pipe escaped alone, a title holding a backslash and a pipe breaks the row",
           len(split_row("| " + " | ".join(["`t`", "a \\| b".replace("|", "\\|"), "x"]) + " |")) != 3)
    expect("a line break in a cell stays a space", report_cell("a\nb") == "a b")


def section_27():
    # two freezes of one day under one heading: each entry is told by its heading and its place among those of that heading
    with tempfile.TemporaryDirectory() as t16b:
        r16b = Path(t16b)
        do_init(r16b, build_parser().parse_args(["init", "--log", "LOG.md"]))
        c16b = Config(r16b)
        dd = "2026-12-05"
        js16b = lambda argv, day=dd: dispatched(c16b, argv, today=day, as_json=True, quiet=True)
        if shutil.which("git"):
            gitb = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false"]
            git16b = lambda *argv: subprocess.run(gitb + list(argv), cwd=r16b, capture_output=True, text=True).stdout.strip()
            commit16b = lambda msg: (git16b("add", "-A"), git16b("commit", "-q", "--no-verify", "-m", msg), git16b("rev-parse", "HEAD"))[2]
            freeze16b = lambda head, state: ((r16b / "e.md").write_text(f"## {dd} — {head}\n\n**State.** {state}\n", encoding="utf-8"),
                                            js16b(["log", "add", str(r16b / "e.md"), "--freeze"]))
            git16b("init", "-q")
            (r16b / "LOG.md").write_text("# Log\n", encoding="utf-8")
            freeze16b("frozen", "First freeze.")
            fa16 = commit16b("first freeze")
            ta16 = js16b(["task", "Between the freezes"])[1]["created"][0]
            freeze16b("frozen", "Second freeze.")
            fb16 = commit16b("second freeze")
            tb16 = js16b(["task", "After the second"])[1]["created"][0]
            two16 = (r16b / "LOG.md").read_text(encoding="utf-8")
            rc, fz = js16b(["report", "freeze"])
            expect("two entries of one day and one heading, each with its Freeze paragraph and committed one after the other: the base is the second's commit",
                   rc == 0 and two16.count("**Freeze.**") == 2 and fz["base"] == fb16 != fa16 and [x["id"] for x in fz["cards"]] == [tb16]
                   and newest_freeze([two16]) == (dd, f"## {dd} — frozen", 1))
            expect("`newest_freeze` counts the entries of the heading below the newest Freeze paragraph's, and `holds_mark` matches that count",
                   newest_freeze([two16.replace("**Freeze.**", "**Freeze**", 1)]) == (dd, f"## {dd} — frozen", 0)
                   and holds_mark(c16b, fb16, "LOG.md", f"## {dd} — frozen", 1, dd) and not holds_mark(c16b, fa16, "LOG.md", f"## {dd} — frozen", 1, dd)
                   and holds_mark(c16b, fa16, "LOG.md", f"## {dd} — frozen", 0, dd))
            (r16b / "e.md").write_text(f"## {dd} — frozen\n\n**State.** No freeze here.\n", encoding="utf-8")
            js16b(["log", "add", str(r16b / "e.md")])
            commit16b("an entry of the same heading with no Freeze paragraph")
            freeze16b("frozen", "Fourth entry, frozen.")
            fm16 = commit16b("freeze after an entry with none")
            expect("a Freeze paragraph with an entry of the same heading and none between it and the older freezes: the base is its own commit",
                   js16b(["report", "freeze"])[1]["base"] == fm16)
            freeze16b("frozen elsewhere", "Fourth freeze.")
            fc16 = commit16b("third freeze")
            expect("two freezes of one day under different headings: the base is the newest one's commit",
                   js16b(["report", "freeze"])[1]["base"] == fc16)


def section_28():
    # `flow forms`: the forms' numbers, the plan of a dropped form, `[evidence] offered`
    with tempfile.TemporaryDirectory() as t15, tempfile.TemporaryDirectory() as out15:
        r15 = Path(t15)
        do_init(r15, build_parser().parse_args(["init"]))
        toml15 = (r15 / "flow.toml").read_text(encoding="utf-8")
        accepted15 = 'forms = ["reference", "stated"]'
        (r15 / "flow.toml").write_text(re.sub(r'^forms = .*$', accepted15, toml15, count=1, flags=re.M), encoding="utf-8")
        (r15 / "papers").mkdir()
        (r15 / "papers" / "notes.md").write_text("# Notes\n\n## Method\n\nThe text.\n", encoding="utf-8")
        c15 = Config(r15)
        say15 = lambda argv, c=None: dispatched(c or c15, argv, today=today, as_json=True, quiet=True)
        text15 = lambda argv: text_of(c15, argv).splitlines()
        mk15 = lambda argv: say15(argv)[1]["created"][0]
        tree15 = lambda: {str(x.relative_to(r15)): x.read_bytes() for x in sorted(r15.rglob("*")) if x.is_file()}
        st15, ref15, rv15 = "stated:papers/notes.md#method", "reference:https://example.org/rate", "peer-reviewed:smith2020"
        goal15 = mk15(["goal", "Know the rate"])
        q15 = mk15(["question", "What is the rate?", "--summary", "The rate of the thing.", "--serves", goal15])
        fa = mk15(["finding", "Rate by two forms", "--evidence", st15, ref15])
        fb = mk15(["finding", "Rate by the notes alone", "--evidence", st15, "--answers", q15])
        fc = mk15(["finding", "Rate by a link", "--evidence", ref15])
        fd = mk15(["finding", "Rate by a paper", "--evidence", rv15, "--exception", "The person directed it on 2026-12-01: the paper is not yet in the library."])
        fe = mk15(["finding", "Rate by a paper and the notes", "--evidence", rv15, st15, "--exception", "The person directed it on 2026-12-01."])
        fg = mk15(["finding", "Rate found false", "--evidence", st15, ref15])
        say15(["remove", fg, "--reason", "found false"])  # a removed finding is counted nowhere
        expect("init writes `offered` beside `forms`, the forms it writes, and a project's flow.toml with it is read",
               re.search(r'^offered = \["formal", "statistical", "peer-reviewed", "stated", "reference"\]$', toml15, re.M) and c15.offered == tuple(SHIPPED_FORMS)
               and say15(["check"])[0] == 0)
        rc, pl = say15(["forms"])
        by15 = {x["form"]: x for x in pl["forms"]}
        expect("flow forms: a line a form, the forms the flow knows first, whether in forms and offered, the findings carrying it and what they would keep",
               rc == 0 and [x["form"] for x in pl["forms"]] == [*SHIPPED_FORMS]
               and by15["stated"] == {"form": "stated", "accepted": True, "offered": True, "findings": 3, "keep": 1, "none": 2}
               and by15["reference"] == {"form": "reference", "accepted": True, "offered": True, "findings": 2, "keep": 1, "none": 1}
               and by15["statistical"]["findings"] == 0 and not by15["statistical"]["accepted"] and len(text15(["forms"])) == len(SHIPPED_FORMS))
        expect("for a form outside forms the counts are of the findings carrying it under an exception: a finding with an accepted form beside keeps it",
               by15["peer-reviewed"] == {"form": "peer-reviewed", "accepted": False, "offered": True, "findings": 2, "keep": 1, "none": 1}
               and "peer-reviewed: not in forms, offered; 2 standing finding(s) carry it under an exception; 1 would keep an item of another accepted form, 1 would be left with none"
               in text15(["forms"]))
        before15 = tree15()
        rc, pl = say15(["forms", "--drop", "stated"])
        expect("--drop lists the findings that keep an item of an accepted form with the items that would go, and those left with none with the question and what it serves",
               rc == 0 and pl["drop"] == ["stated"] and [(x["id"], x["items"]) for x in pl["kept"]] == [(fa, [st15])]
               and [(x["id"], x["items"]) for x in pl["left"]] == [(fb, [st15]), (fe, [st15])]
               and pl["left"][0]["answers"] == [{"id": q15, "title": "What is the rate?", "type": "question"}] and pl["left"][0]["serves"] == [{"id": goal15, "title": "Know the rate", "type": "goal"}]
               and pl["left"][1]["answers"] == [] and pl["plan"] == [{"id": fa, "old": st15, "reason": "the form stated is no longer accepted"}])
        lines15 = text15(["forms", "--drop", "stated"])
        expect("the text of --drop: the two groups, the second with each finding's question and goal",
               f"  {fa} \u2014 Rate by two forms: {st15}" in lines15 and f"    answers: {q15} \u2014 What is the rate?" in lines15
               and f"    serves: {goal15} \u2014 Know the rate" in lines15 and f"    answers: none" in lines15
               and "dropping stated: 1 finding(s) keep an item of an accepted form, 2 finding(s) are left with none" in lines15)
        expect("--drop of two forms together: a finding keeps what neither form covers; the dropped forms are read as one set",
               [x["id"] for x in say15(["forms", "--drop", "stated", "--drop", "reference"])[1]["kept"]] == []
               and sorted(x["id"] for x in say15(["forms", "--drop", "stated", "--drop", "reference"])[1]["left"]) == sorted([fa, fb, fc, fe]))
        plan15 = Path(out15) / "plan.jsonl"
        rc, pl = say15(["forms", "--drop", "stated", "--plan", str(plan15)])
        expect("--plan FILE writes the first group's rows for --retire-from and no row for the second group",
               rc == 0 and [json.loads(l) for l in plan15.read_text(encoding="utf-8").splitlines()]
               == [{"id": fa, "old": st15, "reason": "the form stated is no longer accepted"}] and fb not in plan15.read_text(encoding="utf-8"))
        expect("--plan - prints the rows to the standard output and nothing else",
               [json.loads(l) for l in text15(["forms", "--drop", "stated", "--plan", "-"])] == [{"id": fa, "old": st15, "reason": "the form stated is no longer accepted"}])
        expect("flow forms writes no file of the tree, with --drop or without; the plan file is the only file a run writes",
               before15 == tree15())
        for argv, why in ((["forms", "--drop", "peer-reviewed"], "no form of [evidence] forms"), (["forms", "--drop", "nonesuch"], "no form of [evidence] forms"),
                          (["forms", "--plan", str(Path(out15) / "x.jsonl")], "--plan writes the rows of --drop")):
            rc, pl = say15(argv)
            expect(f"planted: `flow {' '.join(argv[:3])}` is refused, saying why", rc == 1 and why in pl["problems"][0]["msg"] and before15 == tree15())
        bad15 = (r15 / "flow.toml").read_text(encoding="utf-8")
        (r15 / "flow.toml").write_text(bad15.replace('offered = [', 'offered = ["invented", ', 1), encoding="utf-8")
        rc, pl = say15(["check"], c=Config(r15))
        expect("planted: `flow check` fails an `offered` entry that is no form the flow knows, naming it",
               rc == 1 and any("[evidence] offered names 'invented'" in x["msg"] for x in pl["problems"]))
        (r15 / "flow.toml").write_text(re.sub(r'^offered = .*\n', '', bad15, flags=re.M), encoding="utf-8")
        c15 = Config(r15)
        expect("the doctor notes the absence of `offered` as it notes any key the current init writes, and `check` fails nothing for it",
               any(n["key"] == "[evidence] offered" for n in doctor_notes(c15)) and say15(["check"], c=c15)[0] == 0)
        # `flow doctor --fix` writes `[evidence] offered`: absent, as init writes it; lacking a form of `forms`, that form; a commented key, nothing
        absent15 = (r15 / "flow.toml").read_text(encoding="utf-8")
        own15 = re.sub(r'^forms = \[(.*)\]$', r'forms = [\1, "measured"]', absent15.replace("\n".join(offered_lines()) + "\n", "", 1), count=1, flags=re.M)
        (r15 / "flow.toml").write_text(own15, encoding="utf-8")
        c15 = Config(r15)
        note15 = [n for n in doctor_notes(c15) if n["key"] == "[evidence] offered"]
        expect("the doctor notes an absent `offered` with every form the flow knows, `forms`' own among them, and the fix that writes it",
               len(note15) == 1 and "measured" in note15[0]["default"] and "--fix" in note15[0]["fix"])
        rc, dj = say15(["doctor", "--fix"], c=c15)
        wrote15 = (r15 / "flow.toml").read_text(encoding="utf-8")
        i15 = wrote15.index("\noffered = ") + 1
        expect("`doctor --fix` writes an absent `offered` after `forms`, with init's comment and every form known, and nothing else of the file changes",
               dj["offered"] == {"state": "absent", "forms": ["formal", "statistical", "peer-reviewed", "stated", "reference", "measured"], "why": None}
               and wrote15[:i15].endswith("\n".join(offered_lines()) + "\n") and wrote15.index("offered = ") > wrote15.index('"measured"]')
               and wrote15.replace("\n".join([*offered_lines(), wrote15[i15:].split("\n")[0]]) + "\n", "", 1) == own15
               and Config(r15).offered == ("formal", "statistical", "peer-reviewed", "stated", "reference", "measured"))
        expect("the comment init writes above `offered` says it accepts nothing and `forms` alone decides", any("accepts nothing" in l and "`forms` alone" in l for l in offered_lines()))
        rc, dj = say15(["doctor", "--fix"], c=Config(r15))
        expect("a second `doctor --fix` changes nothing", (r15 / "flow.toml").read_text(encoding="utf-8") == wrote15 and dj["offered"] is None)
        lacking15 = re.sub(r'^offered = .*$', 'offered = ["formal", "stated"]   # kept', wrote15, flags=re.M)
        (r15 / "flow.toml").write_text(lacking15, encoding="utf-8")
        c15 = Config(r15)
        expect("the doctor notes a form of `forms` the standing `offered` lacks, as it notes the absent key, naming it and no shipped form beside it",
               any(n["key"] == "[evidence] offered" and "lacks" in n["text"] and "measured" in n["text"] for n in doctor_notes(c15)))
        rc, dj = say15(["doctor", "--fix"], c=c15)
        expect("`doctor --fix` adds the forms of `forms` the key lacks, no other, the line's comment kept, then changes nothing",
               dj["offered"]["state"] == "lacks" and (r15 / "flow.toml").read_text(encoding="utf-8")
               == lacking15.replace('"formal", "stated"]   # kept', ", ".join(json.dumps(f) for f in ["formal", "stated", *[x for x in c15.forms if x not in ("formal", "stated")]]) + "]   # kept")
               and say15(["doctor", "--fix"], c=Config(r15))[1]["offered"] is None)
        declined15 = re.sub(r'^offered = .*\n', '', wrote15, flags=re.M).replace("forms = [", "# offered = [\"formal\"]\nforms = [", 1)
        (r15 / "flow.toml").write_text(declined15, encoding="utf-8")
        rc, dj = say15(["doctor", "--fix"], c=Config(r15))
        expect("planted: an `offered` commented out, a decline, is left as it is", dj["offered"] is None and (r15 / "flow.toml").read_text(encoding="utf-8") == declined15)
        # what the doctor cannot write it says, and leaves the file as it is; line ends and a stray comment
        multi15 = re.sub(r'^offered = .*$', 'offered = [\n  "formal",\n]', wrote15, flags=re.M)
        for what, txt in (("an `offered` over several lines", multi15), ("an `[evidence]` with no `forms` line", own15.replace("forms = [", "# forms = [", 1))):
            (r15 / "flow.toml").write_text(txt, encoding="utf-8")
            rc, dj = say15(["doctor", "--fix"], c=Config(r15))
            expect(f"`doctor --fix` leaves {what} as it is and says that it did not write it and what to do by hand",
                   (r15 / "flow.toml").read_text(encoding="utf-8") == txt and dj["offered"]["state"] == "hand" and dj["offered"]["why"]
                   and any("not written" in l and "by hand" in l for l in text_of(Config(r15), ["doctor", "--fix"]).splitlines()))
        k15 = next(iter(DOCTOR_CLASSES))
        expect("a doctor entry written beside the `offered` write says so, and not that it wrote nothing else",
               "wrote 1 mechanical edit in 1 record and `[evidence] offered` in flow.toml and nothing else." in doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, None, True)[2]
               and "in 1 record and nothing else." in doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, None)[2])
        first15 = doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, None)
        second15 = doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, [first15[2]])
        wrapped15 = doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, [first15[2].replace(" The log held", "\nThe log held")])
        own_state15 = ["**State.** Four ideas are minted."]
        carried15 = doctor_entry({k15: 1}, ["x"], {k15: ["x"]}, today, own_state15)
        expect("planted: a doctor entry over a State that is the doctor's own fallback does not carry it: the sentence is said once, no `carried forward unchanged`",
               second15[2] == first15[2] and second15[2].count(NO_STATE_SENTENCE) == 1 and not any("carried forward unchanged" in l for l in second15)
               and wrapped15[2] == first15[2] and not any("carried forward unchanged" in l for l in wrapped15))
        expect("a State paragraph of the session's own is carried forward as before, under the doctor's line with the closing sentence",
               carried15[2] == own_state15[0] and "carried forward unchanged" in carried15[4] and NO_STATE_SENTENCE not in "\n".join(carried15))
        crlf15 = own15.replace("\n", "\r\n")
        (r15 / "flow.toml").write_bytes(crlf15.encode())
        rc, dj = say15(["doctor", "--fix"], c=Config(r15))
        got15 = (r15 / "flow.toml").read_bytes().decode()
        expect("`doctor --fix` writes a file with CRLF line ends in CRLF, its other bytes kept", got15.count("\n") == got15.count("\r\n") and got15.replace("\r\n", "\n") == wrote15)
        (r15 / "flow.toml").write_text(own15.replace('"measured"]\n', '"measured"]\n' + "\n".join(offered_lines()) + "\n", 1), encoding="utf-8")
        rc, dj = say15(["doctor", "--fix"], c=Config(r15))
        expect("`doctor --fix` writes the key under a comment of its own left with no key, the comment once", (r15 / "flow.toml").read_text(encoding="utf-8") == wrote15)
        (r15 / "flow.toml").write_text(bad15, encoding="utf-8")
        c15 = Config(r15)
        # the plan applied: the finding left with none given other evidence, the rows applied, the form dropped, the check clean
        say15(["evidence", fb, ref15])
        say15(["evidence", fe, ref15])
        rc, pl = say15(["forms", "--drop", "stated", "--plan", str(plan15)])
        expect("a finding given other evidence moves to the first group, and the plan then holds a row for each finding carrying the form",
               [x["id"] for x in pl["left"]] == [] and sorted(x["id"] for x in pl["kept"]) == sorted([fa, fb, fe]) and len(plan15.read_text(encoding="utf-8").splitlines()) == 3)
        rc, pl = say15(["evidence", "--retire-from", str(plan15)])
        expect("the plan's rows are applied by --retire-from, one dated note a finding", rc == 0 and pl["retired"] == 3
               and all(f"`{st15}` retired: the form stated is no longer accepted" in load_all(c15)[i].body for i in (fa, fb, fe)))
        (r15 / "flow.toml").write_text(bad15.replace(accepted15, 'forms = ["reference"]'), encoding="utf-8")
        c15 = Config(r15)
        rc, pl = say15(["check"], c=c15)
        expect("with the form dropped from `forms`, `flow check` is clean", rc == 0 and pl["problems"] == [])
        rc, pl = say15(["forms", "--drop", "stated"], c=c15)
        expect("a form dropped from `forms` is dropped no more: only an accepted form is dropped", rc == 1 and "no form of [evidence] forms" in pl["problems"][0]["msg"])
        # `flow forms --offered FORM`: recorded in place by the doctor's writer, refused with nothing written
        flow15 = r15 / "flow.toml"
        put15 = lambda txt: (flow15.write_bytes(txt.encode()), Config(r15))[1]
        by_form = lambda pl: {x["form"]: x for x in pl["forms"]}
        form15 = "stated"
        base15 = re.sub(r'^offered = .*$', 'offered = ["formal"]   # kept', wrote15, flags=re.M)
        c15 = put15(base15)
        expect("the form the cases below add is one of `forms` and missing from `offered`", form15 in c15.forms and form15 not in c15.offered and "reference" in c15.forms)
        rc, pl = say15(["forms", "--offered", form15], c=c15)
        want15 = base15.replace('"formal"]   # kept', f'"formal", {json.dumps(form15)}]   # kept')
        expect("`flow forms --offered FORM` adds the form to the `offered` line in place, the comment after the list and every other byte kept, and prints the rows",
               rc == 0 and flow15.read_text(encoding="utf-8") == want15 and pl["offered_added"] == [form15] and by_form(pl)[form15]["offered"]
               and pl["lines"][0] == f"flow.toml: [evidence] offered now holds {form15}" and len(pl["lines"]) == 1 + len(pl["forms"]) and say15(["check"], c=Config(r15))[0] == 0
               and form15 in Config(r15).offered)
        expect("`--offered` writes no log entry and no record", not any(p.name.startswith("LOG") for p in r15.glob("*")) and list(load_all(Config(r15))) == list(load_all(c15)))
        put15(base15)
        rc, pl = say15(["forms", "--offered", form15, "--offered", "reference", "--offered", "formal"], c=Config(r15))
        expect("a mix of new forms and one present adds the new, one `--offered` each, and names the present in the line",
               rc == 0 and pl["offered_added"] == [form15, "reference"] and "offered now holds " + f"{form15}, reference; formal was there already" in pl["lines"][0]
               and flow15.read_text(encoding="utf-8") == base15.replace('"formal"]   # kept', f'"formal", {json.dumps(form15)}, "reference"]   # kept'))
        put15(base15.replace("\n", "\r\n"))
        rc, pl = say15(["forms", "--offered", form15], c=Config(r15))
        got15 = flow15.read_bytes().decode()
        expect("`--offered` writes a file with CRLF line ends in CRLF, the comment after the list kept",
               rc == 0 and got15.count("\n") == got15.count("\r\n") and got15.replace("\r\n", "\n") == want15)
        mixed15 = base15.replace("\n", "\r\n", 1)
        multi15b = re.sub(r'^offered = .*$', 'offered = [\n  "formal",\n]', base15, flags=re.M)
        noforms15 = base15.replace("forms = [", "# forms = [", 1).replace("# offered = [", "offered = [", 1)
        absent15 = re.sub(r'^offered = .*\n', '', base15, flags=re.M)
        nolines15 = re.sub(r'^forms = .*\n', '', absent15, flags=re.M)
        commented15 = re.sub(r'^offered = .*$', '# offered = ["formal"]', base15, flags=re.M)
        string15 = re.sub(r'^offered = .*$', 'offered = "formal"', base15, flags=re.M)
        for what, txt, argv, why in (
                ("a form the flow does not know", base15, ["--offered", "nonesuch"], "no form the flow knows"),
                ("a form that is in `offered` alone", base15, ["--offered", "formal"], "already in [evidence] offered"),
                ("an `offered` key that is absent", absent15, ["--offered", form15], "`flow doctor --fix` writes it"),
                ("an `offered` key commented out, a decline", commented15, ["--offered", form15], "a decline: nothing is recorded"),
                ("an `offered` over several lines", multi15b, ["--offered", form15], "not a one-line list"),
                ("an `offered` that is no list", string15, ["--offered", form15], "not a one-line list"),
                ("an `offered` absent in a file with no `forms` line", nolines15, ["--offered", form15], "the doctor cannot write it"),
                ("line ends that are mixed", mixed15, ["--offered", form15], "line ends are mixed"),
                ("`--offered` with `--drop`", base15, ["--offered", form15, "--drop", "reference"], "not with --drop or --plan"),
                ("`--offered` with `--plan`", base15, ["--offered", form15, "--plan", str(Path(out15) / "y.jsonl")], "not with --drop or --plan")):
            c15 = put15(txt)
            before_bytes = flow15.read_bytes()
            rc, pl = say15(["forms", *argv], c=c15)
            expect(f"planted: `flow forms --offered` with {what} is refused, exit 2, saying why, and writes nothing",
                   rc == 2 and why in pl["problems"][0]["msg"] and flow15.read_bytes() == before_bytes and "offered_added" not in pl and not (Path(out15) / "y.jsonl").exists())
        expect("the unknown form's refusal names the forms the flow knows", "formal, statistical, peer-reviewed, stated, reference" in say15(["forms", "--offered", "nonesuch"], c=put15(base15))[1]["problems"][0]["msg"])
        expect("the refusal for an absent key in a file with no `forms` line names what to write by hand", "write `offered = [...]` after `forms` by hand" in say15(["forms", "--offered", form15], c=put15(nolines15))[1]["problems"][0]["msg"])
        rc, pl = say15(["forms", "--offered", form15], c=put15(re.sub(r'^offered = .*$', 'offered = ["formal",]   # kept', base15, flags=re.M)))
        expect("a list with a trailing comma is extended into a list that still parses, the comma not doubled",
               rc == 0 and flow15.read_text(encoding="utf-8") == want15 and Config(r15).offered == ("formal", form15))
        rc, pl = say15(["forms", "--offered", form15], c=put15(re.sub(r'^offered = .*$', 'offered = []', base15, flags=re.M)))
        expect("an empty list is written as a list of the form alone", rc == 0 and Config(r15).offered == (form15,) and 'offered = ["stated"]' in flow15.read_text(encoding="utf-8"))
        rc, pl = say15(["forms", "--offered", "stated"], c=put15(base15))
        expect("`--offered stated`, where `stated` is a form of `forms` missing from `offered`, adds it: a form of `forms` is known",
               rc == 0 and "stated" in Config(r15).forms and pl["offered_added"] == ["stated"] and '"formal", "stated"]' in flow15.read_text(encoding="utf-8"))


def section_29():
    # `flow split`: the plan's rows, each refusal of the apply, and the apply for each kind, the check clean after each
    with tempfile.TemporaryDirectory() as t17, tempfile.TemporaryDirectory() as out17:
        r17 = Path(t17)
        do_init(r17, build_parser().parse_args(["init"]))
        (r17 / "flow.toml").write_text(re.sub(r'^forms = .*$', 'forms = ["reference", "stated"]', (r17 / "flow.toml").read_text(encoding="utf-8"), count=1, flags=re.M), encoding="utf-8")
        (r17 / "papers").mkdir()
        (r17 / "papers" / "notes.md").write_text("# Notes\n\n## Method\n\nThe text.\n", encoding="utf-8")
        (r17 / "body.md").write_text("What it asks.\n", encoding="utf-8")
        c17 = Config(r17)
        sd = "2026-09-25"
        js17 = lambda argv: dispatched(c17, argv, today=sd, as_json=True, quiet=True)
        mk17 = lambda argv: js17(argv)[1]["created"][0]
        tree17 = lambda: {str(x.relative_to(r17)): x.read_bytes() for x in sorted(r17.rglob("*")) if x.is_file()}
        ld = lambda: load_all(c17)
        clean17 = lambda: js17(["check"])[1]["problems"]
        body17 = str(r17 / "body.md")
        st17, rf17, pr17 = "stated:papers/notes.md#method", "reference:https://example.org/rate", "peer-reviewed:smith2020"

        def fill(to=None):
            """A plan row filled: the two parts written, every `to` the parts `to` names for the row's id, item or evidence, else `A`."""
            def row(r):
                if r.get("part") == "A":
                    r.update(title="The rate as a number", summary="The number the rate comes to.", body="Asks for the number.\n")
                elif r.get("part") == "B":
                    r.update(title="The rate and its cause", summary="Why the rate is what it is.", body="Asks for the cause.\n")
                elif "to" in r:
                    r["to"] = (to or {}).get(r.get("id") or r.get("item") or r.get("evidence"), ["A"])
                return r
            return row

        def plan17(ident, edit=None, name="plan.jsonl"):
            """The plan of `ident` as `--plan` writes it, each row passed through `edit` (which returns it, or None to drop it), written to a file."""
            path = Path(out17) / name
            js17(["split", ident, "--plan", str(path)])
            rows = [r for r in map(edit or fill(), (json.loads(l) for l in path.read_text(encoding="utf-8").splitlines())) if r is not None]
            path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            return path

        def refuse17(path, ident, why, what):
            """`flow split ID --from FILE` refused, saying `why`, the tree as it was."""
            was = tree17()
            rc, pl = js17(["split", ident, "--from", str(path)])
            expect(f"planted: {what} is refused, saying `{why[:70]}`, and the tree is as it was",
                   rc == 1 and why in "\n".join(x["msg"] for x in pl["problems"]) and was == tree17() and pl["created"] == [] and pl["changed"] == [])

        i0 = mk17(["idea", "A thought to split from"])
        g17 = mk17(["goal", "Know the rate"])
        q17 = mk17(["question", "What is the rate and why?", "--serves", g17, "--ref", i0, "--size", "large", "--body", body17, "--tag", "rates"])
        qx = mk17(["question", "Why is the rate so", "--body", body17])
        f1, f2, f3 = (mk17(["finding", f"Rate {n}", "--evidence", rf17, "--ref", q17]) for n in "123")
        t1, t2, tr = (mk17(["task", f"Measure {n}", "--ref", q17]) for n in "123")
        js17(["remove", tr, "--reason", "never needed"])  # a removed record names the card too
        qb = mk17(["question", "What follows from the rate", "--ref", q17])
        js17(["block", qb, "--on", q17, "--reason", "it needs the rate"])
        js17(["draw", q17, "--owner", "agent"])
        qa = mk17(["question", "Is the rate a ratio?"])
        fa = mk17(["finding", "The rate is a ratio, by two readings", "--evidence", rf17, st17, pr17, "--exception", "The person directed it on 2026-09-01.", "--answers", qa])
        expect("the scratch project of the split's cases is clean", clean17() == [])

        # the plan: a read that writes FILE alone
        was = tree17()
        rc, pl = js17(["split", q17, "--plan", "-"])
        plan = pl["plan"]
        part = lambda rows, key: [r for r in rows if key in r]
        expect("the plan of a question: the header, two part rows with the card's tags, value and size, a row for each link it holds and each that names it, every `to` empty",
               rc == 0 and plan[0] == {"split": q17, "kind": "question", "title": "What is the rate and why?"} and [r["part"] for r in part(plan, "part")] == ["A", "B"]
               and part(plan, "part")[0] == {"part": "A", "title": "", "summary": "", "body": "", "tags": ["rates"], "value": None, "size": "large"}
               and [(r["out"], r["id"]) for r in part(plan, "out")] == [("references", i0), ("serves", g17)] and part(plan, "out")[0]["title"] == "A thought to split from"
               and not part(plan, "evidence") and len(part(plan, "in")) == 8 and all(r["to"] == [] for r in plan[3:]) and was == tree17())
        expect("the plan lists each record that names the card by the field that names it, every state, a removed record too; `consumed_by` has no row",
               [(r["in"], r["id"], r["state"]) for r in part(plan, "in")]
               == [("references", f1, "standing"), ("references", f2, "standing"), ("references", f3, "standing"), ("references", qb, "open"), ("blocked_by", qb, "open"),
                   ("references", t1, "open"), ("references", t2, "open"), ("references", tr, "removed")]
               and not any(r.get("out") == "consumed_by" or r.get("in") == "consumed_by" for r in plan))
        rc, pf = js17(["split", fa, "--plan", "-"])
        expect("the plan of a finding: a row for each evidence item, the finding's value on the part rows and no `size`; an `answered_by` is a row of the finding it names",
               [r["evidence"] for r in part(pf["plan"], "evidence")] == [rf17, st17, pr17] and "size" not in pf["plan"][1] and pf["plan"][1]["value"] is None
               and [(r["in"], r["id"]) for r in part(pf["plan"], "in")] == [("answered_by", qa)])
        path = Path(out17) / "written.jsonl"
        said = text_of(c17, ["split", q17, "--plan", str(path)], sd)
        expect("--plan FILE writes the rows to FILE, one JSON object a line, and says how many; nothing of the tree changes",
               [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()] == plan and was == tree17() and f"{len(plan)} row(s) written to {path}" in said)
        expect("--plan - prints the rows to the standard output and nothing else", [json.loads(l) for l in text_of(c17, ["split", q17, "--plan", "-"], sd).splitlines()] == plan)
        for argv in (["split", q17], ["split", q17, "--plan", "-", "--from", "-"]):
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    js17(argv)
                usage = False
            except SystemExit as e:
                usage = e.code == 2
            expect(f"planted: `flow {' '.join(argv)}` is a usage error, exit 2: the plan written, or the plan applied, one of the two", usage)
        rc, pl = js17(["split", tr, "--plan", "-"])
        expect("planted: a removed record is not split, the plan refused with its state and what to do instead",
               rc == 1 and f"{tr} is removed: a closed card is not split, and what is left of it is a new card that references it" in pl["problems"][0]["msg"])
        rc, pl = js17(["split", f1, "--plan", "-"])
        expect("a finding that stands has a plan, one with no link naming it holding rows for its evidence and the links it holds alone",
               rc == 0 and [list(r)[0] for r in pl["plan"]] == ["split", "part", "part", "evidence", "out"])

        # every refusal of the apply: the tree as it was after each
        refuse17(plan17(q17), qx, f"the plan is for {q17}, not {qx}", "a plan for another card")
        for what, mut, why in (
                ("a plan of one part", lambda r: None if r.get("part") == "B" else r, "a split makes two parts or more"),
                ("two parts of one label", lambda r: {**r, "part": "A"} if r.get("part") == "B" else r, "part A is named twice"),
                ("a link sent to a label no part has", lambda r: {**r, "to": ["Z"]} if r.get("id") == f1 else r, "Z is no part of the plan"),
                ("a part with no title", lambda r: {**r, "title": ""} if r.get("part") == "A" else r, "a title is never empty"),
                ("a part with a title over the limit", lambda r: {**r, "title": "t" * 101} if r.get("part") == "A" else r, "the title is 101 characters, over the limit of 100"),
                ("a part with no summary", lambda r: {**r, "summary": ""} if r.get("part") == "B" else r, "a question needs a summary"),
                ("a part with a summary over the limit", lambda r: {**r, "summary": "s" * 501} if r.get("part") == "B" else r, "the summary is 501 characters, over the limit of 500"),
                ("a part row with a key it has no", lambda r: {**r, "bogus": 1} if r.get("part") == "A" else r, 'part A has no key "bogus"'),
                ("a row for a link the card no longer has", lambda r: {**r, "id": "finding-0099"} if r.get("id") == f1 else r, "names a link the card no longer has"),
                ("a plan missing the row of a link that names the card", lambda r: None if r.get("id") == f2 else r, f"the card has a link the plan does not hold (references of {f2})"),
                ("a plan missing the row of a link the card holds", lambda r: None if r.get("id") == g17 else r, f"the card has a link the plan does not hold (serves of {q17}"),
                ("an `in` row left empty", lambda r: {**r, "to": []} if r.get("id") in (f1, t2) and "in" in r else r, f"2 link(s) to {q17} are undecided (lines"),
                ("a part that exists and is not open", lambda r: {"part": "B", "id": tr} if r.get("part") == "B" else r,
                 f"part B names {tr}, which is removed and a task: a part that exists is an open card of the split card's kind"),
                ("a part that is of another kind", lambda r: {"part": "B", "id": f1} if r.get("part") == "B" else r, f"part B names {f1}, which is standing and a finding"),
                ("a part that does not exist", lambda r: {"part": "B", "id": "question-0099"} if r.get("part") == "B" else r, "part B names question-0099, which does not exist"),
                ("a part that is the card", lambda r: {"part": "B", "id": q17} if r.get("part") == "B" else r, "the card that is split")):
            refuse17(plan17(q17, lambda r, m=mut: m(fill()(r))), q17, why, what)
        refuse17(plan17(q17, lambda r: {"part": "A", "id": qx} if r.get("part") == "A" else {"part": "B", "id": qx} if r.get("part") == "B" else fill()(r)), q17,
                 f"part B names {qx}, which part A names too", "a card that exists named by two parts")
        for what, mut in (("a part row with a key it has no", lambda r: {**r, "bogus": 1} if r.get("part") == "A" else r),
                          ("two parts of one label", lambda r: {**r, "part": "A"} if r.get("part") == "B" else r)):
            rc, pl = js17(["split", q17, "--from", str(plan17(q17, lambda r, m=mut: m(fill()(r)), "one.jsonl"))])
            expect(f"planted: {what} is refused in one line, naming the row, with no refusal that follows from it (no `no part of the plan`, no `two parts or more`)",
                   rc == 1 and len(pl["problems"]) == 1 and pl["problems"][0]["msg"].startswith("line ") and "no part of the plan" not in pl["problems"][0]["msg"])
        for row_name, ident, route, pick, keys in (
                ("split", q17, None, lambda r: "split" in r, "split, kind, title"),
                ("out", q17, None, lambda r: r.get("out") == "serves", "out, id, title, to"),
                ("in", q17, None, lambda r: r.get("id") == f1 and "in" in r, "in, id, title, state, to"),
                ("evidence", fa, {pr17: ["B"]}, lambda r: r.get("evidence") == rf17, "evidence, to")):
            kp = plan17(ident, lambda r, f=fill(route), pick=pick: {**f(r), "bogus": 1} if pick(r) else f(r), f"key-{row_name}.jsonl")
            at = next(i for i, l in enumerate(kp.read_text(encoding="utf-8").splitlines(), 1) if '"bogus"' in l)
            was = tree17()
            rc, pl = js17(["split", ident, "--from", str(kp)])
            expect(f"planted: an unknown key in a `{row_name}` row is refused on its line, as the only refusal, the tree as it was",
                   rc == 1 and [x["msg"] for x in pl["problems"]] == [f'line {at}: the {row_name} row has no key "bogus"; its keys are {keys}'] and was == tree17())
        refuse17(plan17(fa, fill({rf17: ["A"], st17: ["A"], pr17: ["A"], qa: ["A"]}), "fa1.jsonl"), fa, "part B takes no evidence item: a finding rests on evidence", "a part of a finding that takes no item")
        refuse17(plan17(fa, fill({st17: []}), "fa2.jsonl"), fa, f"{st17} goes to no part: a composite's evidence is its parts' evidence", "an evidence item that goes to no part")
        refuse17(plan17(fa, lambda r: None if r.get("evidence") == rf17 else fill()(r), "fa3.jsonl"), fa, "the card has an evidence item the plan does not hold", "a plan missing an evidence item")
        refuse17(plan17(fa, lambda r: {**fill()(r), "evidence": "reference:https://example.org/other"} if r.get("evidence") == rf17 else fill()(r), "fa4.jsonl"), fa,
                 "names an evidence item the card no longer has", "an evidence row for an item the card does not hold")
        refuse17(plan17(fa, fill({qa: ["A", "B"]}), "fa5.jsonl"), fa, f"{qa} is answered by one finding: its row names one part, or \"whole\"", "an answered_by row that names two parts")
        refuse17(plan17(fa, fill({qa: ["whole", "A"]}), "fa6.jsonl"), fa, f"{qa} is answered by one finding", "an answered_by row that names a part and \"whole\"")
        stale = plan17(q17, name="stale.jsonl")  # a plan read before the card gained a link, and one read before a record dropped one
        js17(["ref", q17, f"+{qx}"])
        refuse17(stale, q17, f"the card has a link the plan does not hold (references of {q17}: {qx})", "a plan older than a link the card gained")
        js17(["ref", q17, f"-{qx}"])
        stale = plan17(q17, name="stale2.jsonl")
        js17(["ref", t1, f"-{q17}"])
        refuse17(stale, q17, "the plan is stale: line", "a plan whose row names a link that has gone")
        js17(["ref", t1, f"+{q17}"])
        was = tree17()
        rc, pl = js17(["split", q17, "--from", str(Path(out17) / "none.jsonl")])
        expect("planted: a plan file that is not there is refused, the tree as it was", rc == 1 and "plan file not found" in pl["problems"][0]["msg"] and was == tree17())
        expect("every refusal above left the check clean", clean17() == [])

        # a question split into two new parts and one that exists, every moved link in its place
        n0, ex = len(ld()), ld()[qx]
        route = {f1: ["A"], f2: ["B", "whole"], f3: ["A", "B"], t1: ["A"], t2: ["C"], tr: ["B"], qb: ["whole"], g17: ["A", "B"], i0: ["A"]}
        pa = plan17(q17, fill(route), "apply.jsonl")
        rows = [json.loads(l) for l in pa.read_text(encoding="utf-8").splitlines()]
        rows.insert(3, {"part": "C", "id": qx})
        pa.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        rc, pl = js17(["split", q17, "--from", str(pa)])
        recs = ld()
        a17, b17 = pl["created"]
        expect("the apply mints each new part as the card's kind in the order of the rows, with its title, summary, body, tags, value and size, `source: split from ID`, "
               "the card's deck, in no hand and not ranked",
               rc == 0 and len(recs) == n0 + 2 and recs[a17]["title"] == "The rate as a number" and recs[b17]["title"] == "The rate and its cause"
               and recs[a17]["summary"] == "The number the rate comes to." and recs[a17].body == "Asks for the number.\n" and recs[a17]["tags"] == ["rates"]
               and recs[a17]["size"] == "large" and recs[a17]["value"] is None and recs[a17]["source"] == f"split from {q17}" and recs[a17]["type"] == "question"
               and recs[a17]["owner"] == "agent" and recs[a17]["drawn"] is None and recs[a17]["rank"] is None and recs[a17]["checked"] == sd)
        expect("a part of any kind but a finding names the card in its references beside the references the plan gave it, and a part that exists gains the reference",
               recs[a17]["references"] == [q17, i0] and recs[b17]["references"] == [q17] and recs[qx]["references"] == [q17] and ex["references"] == [])
        expect("an `out` link goes to the parts its row names: a serves to both, and the idea a reference names lists the part in its consumed_by beside the card",
               recs[a17]["serves"] == [g17] and recs[b17]["serves"] == [g17] and recs[q17]["serves"] == [g17] and recs[i0]["consumed_by"] == [q17, a17])
        expect("an `in` row moves the link: the reference leaves the card for the parts its row names and stays where \"whole\" stands among them, a removed record's too",
               recs[f1]["references"] == [a17] and recs[f2]["references"] == [q17, b17] and recs[f3]["references"] == [a17, b17] and recs[t1]["references"] == [a17]
               and recs[t2]["references"] == [qx] and recs[tr]["references"] == [b17] and recs[qb]["references"] == [q17]
               and recs[qb]["blocked_by"]["on"] == [q17] and recs[qb]["blocked_by"]["reason"] == "it needs the rate")
        q = recs[q17]
        expect("the card is blocked on its parts in the order of the rows, today's date, the reason `split into its parts`, out of the hand and checked today, and said as returned",
               q["blocked_by"] == {"date": sd, "on": [a17, b17, qx], "reason": "split into its parts"} and q["drawn"] is None and q["owner"] == "agent" and q["checked"] == sd
               and q["state"] == "open" and card_standing(c17, recs, q, sd) == ["blocked"] and not held_by(recs, "agent") and pl["returned"] == [{"id": q17, "owner": "agent"}])
        want = [f"{sd} — split: into {a17} (The rate as a number), {b17} (The rate and its cause) and {qx} (Why is the rate so).",
                f"To {a17}: the references of {f1}, {f3}, {t1}; its references {i0}; its serves {g17}.",
                f"To {b17}: the references of {f2}, {f3}, {tr}; its serves {g17}.", f"To {qx}: the references of {t2}.",
                f"Kept on {q17}: the references of {f2}, {qb}; the blocked_by of {qb}."]
        expect("a dated note on the card says its parts, then a sentence for each that took links and one for those kept", [l for l in q.body.split("\n") if l in want] == want)
        expect("the JSON carries split, parts, moved, kept and changed, the card first, and no notice of referrers follows",
               pl["split"] == q17 and pl["parts"] == [a17, b17, qx] and pl["moved"] == 8 and pl["kept"] == 3 and pl["changed"][0] == q17
               and sorted(pl["changed"]) == sorted([q17, f1, f2, f3, t1, t2, tr, qx, i0]) and pl["notices"] == [])
        expect("the check is clean after a split, the index fresh", clean17() == [])
        rc, pl = js17(["split", q17, "--from", str(pa)])
        expect("planted: the plan applied a second time is refused as stale", rc == 1 and "the plan is stale" in pl["problems"][0]["msg"])

        # the text of an apply: the parts, the card changed, one line of counts, the index
        fq = mk17(["question", "Two questions in one", "--serves", g17])
        fp = plan17(fq, lambda r: fill({g17: ["B"]})(r), "text.jsonl")
        out = text_of(c17, ["split", fq, "--from", str(fp)], sd).splitlines()
        recs = ld()
        n1, n2 = [x for x in recs if x.startswith("question-") and recs[x]["source"] == f"split from {fq}"]
        expect("the text of an apply: `created` for each part, `changed` for the card, the one line of counts, then the index line",
               out[0] == f"created {n1} — The rate as a number  ({rel(c17, recs[n1].path)})" and out[1].startswith(f"created {n2} — ")
               and out[2].startswith(f"changed {fq} (open, blocked; ") and out[2].endswith(f" — Two questions in one")
               and out[3] == f"split {fq} into 2 part(s): 1 link(s) moved, 0 kept on it, 1 record(s) changed" and out[-1] == f"index refreshed: {rel(c17, c17.index)}" and len(out) == 5)

        # the parts closed, the card is ready, and a composite of the parts' answers settles it
        answers = [js17(["finding", f"The answer of {p}", "--evidence", rf17, "--answers", p])[1]["created"][0] for p in (a17, b17, qx)]
        recs = ld()
        expect("the parts closed, the card's block holds no more and it is ready again", card_standing(c17, recs, recs[q17], sd) == ["ready"])
        rc, pl = js17(["finding", "The rate and its cause, together", "--compose", *answers, "--answers", q17])
        recs = ld()
        expect("the card is answered by a finding that composes the parts' answers, and the check is clean",
               rc == 0 and recs[q17]["state"] == "answered" and recs[q17]["answered_by"] == pl["created"][0] and recs[pl["created"][0]]["references"] == answers and clean17() == [])

        # a finding split: the composite stands over its parts with its evidence, an item outside `forms` carries the exception, the answered_by moves
        pf = plan17(fa, fill({rf17: ["A"], st17: ["A", "B"], pr17: ["B"], qa: ["B"]}), "finding.jsonl")
        rc, pl = js17(["split", fa, "--from", str(pf)])
        recs = ld()
        pa_, pb_ = pl["created"]
        expect("a finding split: each part is a finding holding the items assigned in the card's order and no reference to the card; the card stands with the parts in its references",
               rc == 0 and recs[pa_]["type"] == "finding" and recs[pa_]["evidence"] == [rf17, st17] and recs[pb_]["evidence"] == [st17, pr17] and recs[pa_]["references"] == []
               and recs[fa]["references"] == [pa_, pb_] and recs[fa]["state"] == "standing" and recs[pa_]["state"] == "standing")
        expect("the composite's evidence equals the union of its parts', and is as it was",
               recs[fa]["evidence"] == [rf17, st17, pr17] and set(recs[pa_]["evidence"]) | set(recs[pb_]["evidence"]) == set(recs[fa]["evidence"]))
        expect("a part with an item outside `forms` carries the card's exception word for word, and a part without one carries none",
               recs[pb_]["exception"] == recs[fa]["exception"] == "The person directed it on 2026-09-01." and recs[pa_]["exception"] is None)
        expect("the question the finding answered is answered by the part its row names", recs[qa]["answered_by"] == pb_ and recs[qa]["state"] == "answered" and pl["moved"] == 1 and pl["kept"] == 0)
        expect("the check is clean after a finding is split", clean17() == [])

        # a finding split with a part that exists: the composite gains the items the part holds and it lacks, and an item outside `forms` needs its exception
        ru, rv, rw = "reference:https://example.org/three", "reference:https://example.org/four", "peer-reviewed:jones2021"
        rec17 = lambda ident: ld()[ident]
        fu = mk17(["finding", "Three readings of the rate", "--evidence", rf17, st17])
        js17(["crosscheck", fu, "--by", "a fresh reader", "--body", body17])
        fx = mk17(["finding", "A fourth reading of the rate", "--evidence", rv, ru])
        px = plan17(fu, lambda r: {**r, "to": ["A"]} if "evidence" in r else fill()(r), "union.jsonl")
        rows = [json.loads(l) for l in px.read_text(encoding="utf-8").splitlines()]
        rows = [r for r in rows if r.get("part") != "B"]
        rows.insert(2, {"part": "B", "id": fx})
        px.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        rc, pl = js17(["split", fu, "--from", str(px)])
        recs = ld()
        ua = pl["created"][0]
        expect("a split with a part that exists: the composite gains each item the part holds and it lacks, after its own, and the part keeps its own in its order",
               rc == 0 and recs[fu]["evidence"] == [rf17, st17, rv, ru] and recs[fx]["evidence"] == [rv, ru] and recs[ua]["evidence"] == [rf17, st17]
               and recs[fu]["references"] == [ua, fx])
        expect("the composite's evidence equals the union of its parts' evidence after a part that exists is gained from",
               set(recs[ua]["evidence"]) | set(recs[fx]["evidence"]) == set(recs[fu]["evidence"]))
        expect("the note on the composite says what it gained from the part, after the sentences that say what moved, and its second read is cleared with the evidence added",
               f"Gained from {fx}: `{rv}`, `{ru}`." in recs[fu].body and recs[fu]["crosscheck"] is None
               and f"cleared: evidence added: `{rv}`, `{ru}`" in recs[fu].body and fu in [i for i, _ in _CLEARED])
        expect("the check is clean after a finding is split with a part that exists", clean17() == [])
        # two parts that exist, the one minted first labelled B: the composite gains from them in label order, not in the order of their ids or of the rows
        r1, r2 = "reference:https://example.org/five", "reference:https://example.org/six"
        fk = mk17(["finding", "An eighth reading of the rate", "--evidence", rf17])
        p1, p2 = mk17(["finding", "A ninth reading of the rate", "--evidence", r1]), mk17(["finding", "A tenth reading of the rate", "--evidence", r2])
        pk = plan17(fk, lambda r: {**r, "to": ["A"]} if "evidence" in r else fill()(r), "labels.jsonl")
        rows = [json.loads(l) for l in pk.read_text(encoding="utf-8").splitlines() if json.loads(l).get("part") not in ("A", "B")]
        rows[1:1] = [{"part": "B", "id": p1}, {"part": "A", "id": p2}]
        pk.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        rc, pl = js17(["split", fk, "--from", str(pk)])
        recs = ld()
        expect("the composite gains from the parts that exist in label order, and its note names them in that order",
               rc == 0 and recs[fk]["evidence"] == [rf17, r2, r1] and f"Gained from {p2}: `{r2}`.\nGained from {p1}: `{r1}`." in recs[fk].body.replace(" Gained", "\nGained"))
        # an item outside `forms` that the composite would gain: refused, naming the part's row, where the composite has no exception
        fy = mk17(["finding", "A fifth reading of the rate", "--evidence", rf17])
        fz = mk17(["finding", "A sixth reading of the rate", "--evidence", rw, "--exception", "The person directed it on 2026-09-01."])
        pz = plan17(fy, lambda r: {**r, "to": ["A"]} if "evidence" in r else fill()(r), "outside.jsonl")
        rows = [json.loads(l) for l in pz.read_text(encoding="utf-8").splitlines() if json.loads(l).get("part") != "B"]
        rows.insert(2, {"part": "B", "id": fz})
        pz.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        refuse17(pz, fy, f"line 3: part B is {fz}, which holds `{rw}`, outside `forms`: the composite {fy} would gain it and holds no exception",
                 "a part that exists holding an item outside `forms` that a composite with no exception would gain")
        # where the composite has one, the item is gained and the exception stays as it is
        fe = mk17(["finding", "A seventh reading of the rate", "--evidence", rf17, pr17, "--exception", "The person directed it on 2026-09-02."])
        pe = plan17(fe, lambda r: {**r, "to": ["A"]} if "evidence" in r else fill()(r), "excepted.jsonl")
        rows = [json.loads(l) for l in pe.read_text(encoding="utf-8").splitlines() if json.loads(l).get("part") != "B"]
        rows.insert(2, {"part": "B", "id": fz})
        pe.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        rc, pl = js17(["split", fe, "--from", str(pe)])
        recs = ld()
        expect("where the composite holds an exception the items are gained and the exception stays as it is, the check clean",
               rc == 0 and recs[fe]["evidence"] == [rf17, pr17, rw] and recs[fe]["exception"] == "The person directed it on 2026-09-02." and clean17() == [])

        # a task split while blocked on a date: the date is kept and the parts are added, an item a row moved goes to its part
        tq = mk17(["question", "A question the task waits on"])
        td = mk17(["task", "Gather and report", "--ref", tq])
        js17(["block", td, "--on", "2026-10-30", tq, "--reason", "the venue and the question"])
        pt = plan17(td, fill({tq: ["B"], "2026-10-30": []}), "task.jsonl")
        rows = [json.loads(l) for l in pt.read_text(encoding="utf-8").splitlines()]
        expect("the plan of a blocked task has a row for each item of the block that holds, a date among them, and its part rows hold a `size`",
               [r["item"] for r in rows if r.get("out") == "blocked_by"] == ["2026-10-30", tq] and "size" in rows[1])
        rc, pl = js17(["split", td, "--from", str(pt)])
        recs = ld()
        ta, tb = pl["created"]
        expect("a task split while blocked: the date stays, the item a row moved goes to its part under the block's reason and today's date, the parts are added to the card's block "
               "after the earlier reason",
               rc == 0 and recs[td]["blocked_by"] == {"date": sd, "on": ["2026-10-30", ta, tb], "reason": "the venue and the question; split into its parts"}
               and recs[tb]["blocked_by"] == {"date": sd, "on": [tq], "reason": "the venue and the question"} and recs[ta]["blocked_by"] is None
               and recs[ta]["references"] == [td] and recs[tb]["references"] == [td, tq] and recs[td]["state"] == "open" and recs[ta]["type"] == "task")
        expect("the check is clean after a task is split", clean17() == [])

        # an idea split: the parts name it, so its consumed_by lists them; a card that named it names the part its row names
        i1 = mk17(["idea", "Two thoughts in one"])
        t3 = mk17(["task", "From the thoughts", "--ref", i1])
        rc, pl = js17(["split", i1, "--from", str(plan17(i1, fill({t3: ["B"]}), "idea.jsonl"))])
        recs = ld()
        ia, ib = pl["created"]
        expect("an idea split: its consumed_by holds the parts; the card it listed names the part its row names and the part lists it; the idea stays open",
               rc == 0 and recs[i1]["consumed_by"] == [ia, ib] and recs[i1]["state"] == "open" and recs[t3]["references"] == [ib] and recs[ib]["consumed_by"] == [t3]
               and recs[ia]["references"] == [i1] and recs[ia]["owner"] is None and recs[ia]["consumed_by"] == [])
        expect("the check is clean after an idea is split, and the idea is consumed by its own act", clean17() == [] and js17(["consume", i1])[0] == 0 and clean17() == [])

        # a direction split with a serves moved; a goal and a direction may have no summary
        d17 = mk17(["direction", "Rates and their causes", "--body", body17])
        qd = mk17(["question", "Which rate along it", "--serves", d17])
        rc, pd = js17(["split", d17, "--plan", "-"])
        expect("the plan of a direction has no `value` on its part rows, and a row for each question that serves it",
               rc == 0 and "value" not in pd["plan"][1] and "size" not in pd["plan"][1] and [(r["in"], r["id"]) for r in part(pd["plan"], "in")] == [("serves", qd)])
        dplan = plan17(d17, lambda r: (lambda d: {**d, "summary": ""} if "part" in d else d)(fill({qd: ["B"]})(r)), "direction.jsonl")
        rc, pl = js17(["split", d17, "--from", str(dplan)])
        recs = ld()
        da, db = pl["created"]
        expect("a direction split: a question that served it serves the part its row names, the parts name it, and the direction is written by its note alone",
               rc == 0 and recs[qd]["serves"] == [db] and recs[da]["references"] == [d17] and recs[da]["summary"] is None and recs[d17]["state"] == "open"
               and recs[d17]["references"] == [] and pl["changed"] == [d17, qd] and f"To {db}: the serves of {qd}." in recs[d17].body)
        expect("the check is clean after a direction is split", clean17() == [])

        # a markdownlint violation in a part's body reverts the whole split
        if shutil.which("markdownlint"):
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            tl = mk17(["task", "Two things in one"])
            was = tree17()
            rc, pl = js17(["split", tl, "--from", str(plan17(tl, lambda r: {**fill()(r), "body": "text\n- a\n- b\n"} if r.get("part") == "B" else fill()(r), "lint.jsonl"))])
            expect("planted: a part whose body adds a markdownlint violation reverts the whole split, the tree as it was",
                   rc == 1 and "markdownlint reports NEW violations" in pl["problems"][0]["msg"] and was == tree17())
            _MDLINT_STANDIN[0] = True
        elif os.environ.get("CI"):
            expect("markdownlint is on PATH in CI, where the split's lint is tested", False)
        else:
            print("  --  the split's lint not tested: no markdownlint on PATH")


def section_30():
    # the card's form: a body at the mint, `flow restate`, `flow show` within the budget
    with tempfile.TemporaryDirectory() as t18:
        r18 = Path(t18)
        do_init(r18, build_parser().parse_args(["init"]))
        toml18 = (r18 / "flow.toml").read_text(encoding="utf-8")
        c18 = Config(r18)
        d18 = "2026-09-25"
        raw18 = lambda argv, c=None, day=d18: dispatch(c or c18, argv, today=day, as_json=True, quiet=True)  # around `minted`: no body is added
        js18 = lambda argv, c=None, day=d18: dispatched(c or c18, argv, today=day, as_json=True, quiet=True)
        mk18 = lambda argv, c=None: js18(argv, c)[1]["created"][0]
        ld18 = lambda c=None: load_all(c or c18)
        put18 = lambda name, text: [(r18 / name).write_text(text, encoding="utf-8"), str(r18 / name)][1]
        msg18 = lambda pl: "\n".join(x["msg"] for x in pl["problems"])
        files18 = lambda: sorted(x.name for x in (r18 / "records").rglob("*.md"))
        expect("flow init writes [read] budget = 14000 with its comment, Config reads it, and it is 14000 where the section is absent",
               "\n[read]\nbudget = 14000      # the characters a read prints before it cuts: `flow state`, `flow show`, `flow about`, `flow find` in pages; `flow balance` lists a card whose "
               "statement is over it\n" in toml18 and c18.read_budget == 14000
               and Config(r18).read_budget == 14000 and all(Config(r18).read_budget == 14000 for _ in [(r18 / "flow.toml").write_text(
                   toml18.replace("[read]\nbudget = 14000", "# [read]\n# budget = 14000"), encoding="utf-8")]))
        (r18 / "flow.toml").write_text(toml18.replace("budget = 14000", "budget = 2000"), encoding="utf-8")
        c18 = Config(r18)
        expect("[read] budget sets the bound, and the three --budget flags default to it", c18.read_budget == 2000
               and all(build_parser().parse_args(argv).budget is None for argv in (["state"], ["about", "idea-0001"], ["show", "idea-0001"])))
        for bad in ("100", "1999", "-1", "true", '"2000"', "2000.5"):
            (r18 / "flow.toml").write_text(toml18.replace("budget = 14000", f"budget = {bad}"), encoding="utf-8")
            try:
                Config(r18)
                said18 = ""
            except Refused as e:
                said18 = str(e)
            expect(f"planted: [read] budget = {bad} is refused when flow.toml is read, saying so", "[read] budget" in said18 and "2000 or more" in said18)
        no_read18 = re.sub(r"\[read\]\nbudget = .*\n\n", "", toml18)
        (r18 / "flow.toml").write_text("read = 5\n" + no_read18, encoding="utf-8")
        try:
            Config(r18)
            said18 = ""
        except Refused as e:
            said18 = str(e)
        expect("planted: [read] that is no table is refused", "[read] is a table" in said18)
        (r18 / "flow.toml").write_text(no_read18, encoding="utf-8")
        expect("flow doctor notes the [read] budget key an older flow.toml lacks, with what reads it", any(
            n["key"] == "[read] budget" and n["reads"].startswith("`flow state`, `flow show` and `flow about`") for n in doctor_notes(Config(r18))))
        (r18 / "flow.toml").write_text(toml18.replace("budget = 14000", "budget = 2000"), encoding="utf-8")
        c18 = Config(r18)

        # a body at the mint: refused for an idea, a question and a task, with no body and with a blank one; a finding, a goal and a direction mint as they did
        blank18 = put18("blank.md", "  \n\n")
        stmt18 = put18("stmt.md", "What counts as an answer.\nThe second line.\n")
        was = files18()
        for kind in ("idea", "question", "task"):
            for what, extra in (("no body", []), ("a blank body", ["--body", blank18])):
                rc, pl = raw18([kind, "A card", "--summary", "What it is", *extra])
                expect(f"planted: {kind_word(kind)} minted with {what} is refused, in the words that say the body is written first",
                       rc == 1 and msg18(pl) == f"{kind_word(kind)} is minted with its body, --body FILE or --body - with the text piped in: the body is written first, "
                       "and the title and the summary are derived from it" and pl["created"] == [])
        expect("a refused mint of a card writes no file", files18() == was)
        rc, pl = raw18(["idea", "A card"])
        expect("planted: a mint with neither a body nor a summary is refused for the body first", rc == 1 and "is minted with its body" in msg18(pl))
        rc, pl = raw18(["question", "A card", "--body", stmt18])
        expect("planted: a question with a body and no summary is refused for the summary", rc == 1 and "needs a summary" in msg18(pl))
        was_stdin = sys.stdin
        try:
            sys.stdin = io.StringIO("A thought piped in.\n")
            rc, pl = raw18(["idea", "Piped", "--summary", "From the standard input", "--body", "-"])
            piped18 = pl["created"][0] if rc == 0 else None
            sys.stdin = io.StringIO("\n")
            rc2, pl2 = raw18(["idea", "Piped blank", "--summary", "From the standard input", "--body", "-"])
        finally:
            sys.stdin = was_stdin
        expect("--body - reads the body from the standard input, and a blank one is refused", piped18 is not None and ld18()[piped18].body == "A thought piped in.\n"
               and rc2 == 1 and "is minted with its body" in msg18(pl2))
        rc, pl = raw18(["idea", "Inline", "--summary", "Words", "--body", "words given inline"])
        expect("planted: inline words are still refused, as a text where a file is asked", rc == 1 and "reads as text" in msg18(pl))
        for argv in (["finding", "A finding", "--summary", "What it states", "--evidence", "reference:https://example.org/rate"], ["goal", "A goal"], ["direction", "A direction"]):
            rc, pl = raw18(argv)
            expect(f"a {argv[0]} is minted with no body, as it was", rc == 0 and ld18()[pl["created"][0]].body == "")
        # a part of a plan of `flow split` is held to the same, in the same words with its row's line
        qs18 = mk18(["question", "What to split", "--body", stmt18])
        put18("plan18.jsonl", "")
        raw18(["split", qs18, "--plan", str(r18 / "plan18.jsonl")])
        rows18 = [json.loads(l) for l in (r18 / "plan18.jsonl").read_text(encoding="utf-8").splitlines()]
        for row in rows18:
            if "part" in row:
                row.update(title=f"Part {row['part']}", summary="What the part asks", body="" if row["part"] == "B" else "It asks.\n")
            elif "to" in row:
                row["to"] = ["A"]
        put18("plan18.jsonl", "".join(json.dumps(x) + "\n" for x in rows18))
        was = files18()
        rc, pl = raw18(["split", qs18, "--from", str(r18 / "plan18.jsonl")])
        expect("planted: a part of a question with no body is refused, naming its line and the part, and nothing is written",
               rc == 1 and msg18(pl) == "line 3: part B: a question is minted with its body, --body FILE or --body - with the text piped in: the body is written first, "
               "and the title and the summary are derived from it" and files18() == was)

        # flow restate: the statement replaced, what it read kept in a dated note
        old18 = put18("old.md", "Old statement, line one.\nLine two.\n")
        qa = mk18(["question", "A question to restate", "--body", old18])
        for n, day in enumerate(("2026-09-26", "2026-09-27")):
            js18(["note", qa, "--body", put18(f"n{n}.md", f"Note {n}.\n")], day=day)
        new18 = put18("new.md", "The restated statement. It holds two sentences.\n")
        hist18 = ld18()[qa].body.split("\n\n", 1)[1]
        rc, pl = js18(["restate", qa, "--body", new18, "--note", "the design round chose B"], day="2026-10-01")
        q = ld18()[qa]
        expect("flow restate replaces the statement, reflowed, keeps the notes after it and appends a dated note holding the old statement, the note's words after a semicolon; "
               "a question's checked moves to the day",
               rc == 0 and pl["changed"] == [qa] and pl["created"] == []
               and q.body == "The restated statement.\nIt holds two sentences.\n\n" + hist18.rstrip("\n") + "\n\n2026-10-01 — restated; the design round chose B; it read:\n\n"
               "Old statement, line one.\nLine two.\n" and q["checked"] == "2026-10-01")
        qn = mk18(["question", "A question with no statement", "--body", put18("only.md", "2026-09-01 — a note written first.\n")])
        rc, pl = js18(["restate", qn, "--body", new18], day="2026-10-02")
        expect("a card with no statement is restated, the note saying so and holding no old text",
               rc == 0 and ld18()[qn].body == "The restated statement.\nIt holds two sentences.\n\n2026-09-01 — a note written first.\n\n2026-10-02 — restated; it had no statement\n")
        rc, pl = js18(["restate", qa, "--body", old18], day="2026-10-03")
        expect("a card restated again keeps the first restate's note and adds another, the day by day history in order",
               rc == 0 and ld18()[qa].body.count(" — restated; ") == 2 and ld18()[qa].body.rstrip("\n").endswith(
                   "2026-10-03 — restated; it read:\n\nThe restated statement.\nIt holds two sentences."))
        gi = mk18(["idea", "An idea to restate", "--body", old18])
        rc, pl = js18(["restate", gi, "--body", new18], day="2026-10-04")
        expect("an idea is restated, and a restate is no read: it has no checked date", rc == 0 and "checked" not in ld18()[gi].fm and ld18()[gi].body.startswith("The restated"))
        fi = mk18(["finding", "A finding to restate", "--summary", "What it states", "--evidence", "reference:https://example.org/rate", "--body", old18])
        js18(["crosscheck", fi, "--by", "a fresh reader", "--body", put18("cc.md", "Opened it.\n")])
        cc18 = ld18()[fi]["crosscheck"]
        rc, pl = js18(["restate", fi, "--body", new18], day="2026-10-05")
        expect("a standing finding is restated and its crosscheck stays, the claim being its title, its summary and its evidence",
               rc == 0 and ld18()[fi]["crosscheck"] == cc18 and ld18()[fi].body.startswith("The restated") and ld18()[fi]["state"] == "standing")
        gd = mk18(["goal", "A goal to restate", "--body", old18])
        rc, pl = js18(["restate", gd, "--body", new18], day="2026-10-06")
        expect("an open goal is restated", rc == 0 and ld18()[gd].body.startswith("The restated") and " — restated; it read:" in ld18()[gd].body)
        for what, argv, why in (
                ("an empty file", ["restate", qa, "--body", blank18], "is empty: a statement needs words"),
                ("a text with a line that opens as a dated note", ["restate", qa, "--body", put18("dated.md", "Fine.\n2026-10-07 — a note.\n")], "line 2 opens as a dated note: a statement holds none"),
                ("a text equal to the statement", ["restate", qa, "--body", old18], "nothing to change: the statement reads so already"),
                ("a note of nothing", ["restate", qa, "--body", new18, "--note", "  "], "--note is the reason in words, on one line"),
                ("a note of two lines", ["restate", qa, "--body", new18, "--note", "one\ntwo"], "--note is the reason in words, on one line"),
                ("a missing file", ["restate", qa, "--body", "missing.md"], "body file not found")):
            was = {x: x.read_text(encoding="utf-8") for x in (r18 / "records").rglob("*.md")}
            rc, pl = js18(argv)
            expect(f"planted: restate with {what} is refused, saying `{why[:60]}`, and no record is written",
                   rc == 1 and why in msg18(pl) and was == {x: x.read_text(encoding="utf-8") for x in (r18 / "records").rglob("*.md")})
        js18(["remove", gi, "--reason", "only for the refusal"])
        was = {x: x.read_text(encoding="utf-8") for x in (r18 / "records").rglob("*.md")}
        rc, pl = js18(["restate", gi, "--body", old18])
        expect("planted: a closed record is not restated, its statement being its history", rc == 1 and msg18(pl) == f"{gi} is removed: a closed record's statement is its history"
               and was == {x: x.read_text(encoding="utf-8") for x in (r18 / "records").rglob("*.md")})
        rc, pl = js18(["restate", "idea-0099", "--body", old18])
        expect("planted: restate of a record that does not exist is refused", rc == 1 and "does not exist" in msg18(pl))
        expect("the check is clean after the restates", js18(["check"], day="2026-10-10")[1]["problems"] == [])
        # a dated note is told by the day, a dash and a space: a line that opens with a day and words is the statement's own, here and in every reader of the notes
        qd18 = mk18(["question", "A question whose statement opens a line with a day", "--body", put18("dline.md", "The deadline is set.\n2026-03-02 is the deadline for it.\n")])
        rc, pl = js18(["restate", qd18, "--body", put18("dline2.md", "Moved.\n2026-04-01 is the new deadline.\n")], day="2026-10-11")
        body18 = ld18()[qd18].body
        expect("a line that opens with a day and no dash is part of a statement: restate takes it, the note holds the old statement whole, and no reader tells a note there",
               rc == 0 and statement_of(body18)[0] == "Moved.\n2026-04-01 is the new deadline." and len(dated_notes(body18)) == 1
               and "\n2026-03-02 is the deadline for it." in dated_notes(body18)[0] and "2026-04-01 is the new deadline." in text_of(c18, ["show", qd18], day=d18))
        # a card that exists with no body at all is no failure of the check, no thing for the doctor, and takes a restate
        bare18 = mk18(["idea", "An idea written before the body was required", "--body", stmt18])
        r18b = ld18()[bare18]
        r18b.path.write_text(render(r18b.fm, ""), encoding="utf-8")
        rc, pl = js18(["check"], day="2026-10-12")
        rc2, pl2 = js18(["doctor"], day="2026-10-12")
        expect("a card with no body is not failed by the check, and the doctor names nothing of it", rc == 0 and pl["problems"] == [] and not any(bare18 in json.dumps(x) for x in (pl2.get("mechanical"), pl2.get("problems"))))
        rc, pl = js18(["restate", bare18, "--body", new18], day="2026-10-12")
        expect("a card with no body is restated, the note saying it had no statement", rc == 0 and ld18()[bare18].body == "The restated statement.\nIt holds two sentences.\n\n2026-10-12 — restated; it had no statement\n")

        # a restatement files the old statement's headings as bold lines, so that the new statement may keep them
        expect("a heading is filed as a bold line, a full stop added where no punctuation ends it, its own asterisks dropped and those of a code span kept",
               filed("## Context\n### Why now?\n# The `a*b` case, *again*\n## Closed ##\n## C#\n##")
               == "**Context.**\n**Why now?**\n**The `a*b` case, again.**\n**Closed.**\n**C#.**\n")
        expect("a card whose bold is in underscores files its headings so too, a heading's own underscores of bold dropped and those inside a word kept",
               strong_mark("A `**` mark, then __bold__ and **more**.") == "__" and strong_mark("A snake__case word.") == "**"
               and filed("## A __bold__ snake__case", "__") == "__A bold snake__case.__")
        kept18 = "```\n## in a fence\n```\n\n~~~~\n```\n## in a longer fence\n~~~~\n\n##no heading\n\n    ## indented code"
        expect("a `##` line inside a code fence or an indented block stays as it is, and so does a line that is no heading", filed(kept18) == kept18)
        if shutil.which("markdownlint"):
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            headed = lambda n, line: put18(f"headed{n}.md", f"## Context\n\n{line}\n\n## Why now?\n\n```text\n## in a fence\n```\n")
            qhd = mk18(["question", "A question with headings", "--body", headed(0, "First.")])
            rc1 = js18(["restate", qhd, "--body", headed(1, "Second.")], day="2026-10-13")[0]
            rc2 = js18(["restate", qhd, "--body", headed(2, "Third.")], day="2026-10-14")[0]
            body18 = ld18()[qhd].body
            expect("a card is restated twice under one set of headings, which markdownlint takes: the filed text holds them as bold lines and keeps the fence's `##`",
                   rc1 == 0 and rc2 == 0 and body18.count("\n**Context.**\n") == 2 and body18.count("\n**Why now?**\n") == 2
                   and body18.count("\n## in a fence\n") == 3 and body18.count("\n## Context\n") + body18.startswith("## Context\n") == 1)
            rc, pl = js18(["restate", qhd, "--body", put18("twice.md", "## Aim\n\nOne.\n\n## Aim\n\nTwo.\n")], day="2026-10-15")
            expect("planted: two equal headings in one new statement are refused with the MD024 line", rc == 1 and MDLINT_FIXES["MD024"] in msg18(pl))
            qu = mk18(["question", "A question in underscores", "--body", put18("under.md", "## Context\n\nA __bold__ word.\n")])
            rc = js18(["restate", qu, "--body", put18("under2.md", "## Context\n\nThe __next__ one.\n")], day="2026-10-15")[0]
            expect("a card whose bold is in underscores is restated, which markdownlint takes", rc == 0 and "\n__Context.__\n" in ld18()[qu].body)
            qold = mk18(["question", "A question restated before", "--body", put18("plain.md", "Plain.\n")])
            rold = ld18()[qold]
            rold.path.write_text(render(rold.fm, "## Now\n\nThe statement.\n\n2026-10-01 — restated; it read:\n\n## Context\n\nAn older one.\n"), encoding="utf-8")
            rc, pl = js18(["restate", qold, "--body", put18("again.md", "## Now\n\nThe next one.\n")], day="2026-10-16")
            rc2, pl2 = js18(["restate", qold, "--body", put18("clash.md", "## Context\n\nA third one.\n")], day="2026-10-17")
            expect("a card restated before headings were filed as bold lines keeps its old note's heading: its own statement's may be kept, the old one is refused with the MD024 line",
                   rc == 0 and "\n## Context\n" in ld18()[qold].body and rc2 == 1 and MDLINT_FIXES["MD024"] in msg18(pl2))
            _MDLINT_STANDIN[0] = True
        elif os.environ.get("CI"):
            expect("markdownlint is on PATH in CI, where the restatement's lint is tested", False)
        else:
            print("  --  the restatement's lint not tested: no markdownlint on PATH")

        # `flow show` takes several ids, each printed within its own budget
        long18 = put18("long.md", "".join(f"Line {k:02d}, set out at some length to take room.\n" for k in range(60)))
        sa, sb = mk18(["question", "The first long one", "--body", long18]), mk18(["question", "The second long one", "--body", long18])
        one, two = text_of(c18, ["show", sa]), text_of(c18, ["show", sb])
        expect("flow show of two ids prints each in turn within its own budget, a rule of 72 equals signs between blank lines, an id given twice printed once",
               "[the statement goes on, " in one and "[the statement goes on, " in two and text_of(c18, ["show", sa, sb, sa]) == one + "\n" + "=" * 72 + "\n\n" + two)
        rc, pl = js18(["show", sa, "idea-0099"])
        expect("planted: an unknown id among several prints nothing and exits 1", rc == 1 and "idea-0099 does not exist" in msg18(pl) and text_of(c18, ["show", sa, "idea-0099"]) == "")
        own = ("body", "links", "backlinks", "stated_in")
        single, pair = js18(["show", sa, sa])[1], js18(["show", sa, sb])[1]
        expect("under --json one id answers as it did, several give each record under `records` with its own body, links, back-references and parts",
               all(k in single for k in own) and not any(k in single["records"][0] for k in own) and not any(k in pair for k in own)
               and [x["id"] for x in pair["records"]] == [sa, sb] and all(set(own) <= set(x) for x in pair["records"]) and pair["records"][0]["body"] == single["body"])

        # `flow note` says where a note written since the statement is past what `flow show` prints
        note18 = lambda name, words: put18(name, "word " * words + "\n")
        qp = mk18(["question", "A card that grows", "--body", put18("grows.md", "Where it stands.\n")])
        line18 = (f"  1 dated note(s) written since its statement are not in what `flow show {qp}` prints: "
                  f"where the statement no longer says where it stands, `flow restate {qp} --body FILE`")
        long_history = lambda: [x["id"] for x in js18(["balance", "--top", "999"])[1]["long_history"]]
        first = text_of(c18, ["note", qp, "--body", note18("g1.md", 150)])
        second = text_of(c18, ["note", qp, "--body", note18("g2.md", 250)])
        expect("flow note prints a line when a note written since the statement is past what `flow show` prints, and none before",
               "written since" not in first and line18 in second.splitlines() and second.splitlines().index(line18) == 1 and qp in long_history())
        js18(["restate", qp, "--body", put18("grown.md", "Where it stands now.\n")])
        gone = qp not in long_history()
        rc, pl = js18(["note", qp, "--body", note18("g3.md", 10)])
        expect("a restated card leaves `Long history`, and a further note prints nothing, the older cut notes being behind the statement",
               gone and rc == 0 and pl["notes_past"] == 0 and qp not in long_history())
        rc, pl = js18(["note", qp, "--body", note18("g4.md", 370)])
        expect("notes since the restatement that are cut are counted again, under --json too", rc == 0 and pl["notes_past"] == 2 and qp in long_history())
        js18(["remove", qp, "--reason", "only for the line"])
        expect("a closed card's note names no `flow restate`, which would refuse it", "written since" not in text_of(c18, ["note", qp, "--body", note18("g5.md", 370)]))

        # flow show within the budget: the statement, the history as far as it fits, the links whole
        days18 = [f"2026-06-{n:02d}" for n in range(1, 31)]
        body30 = "What counts as an answer.\nThe second line.\n\n" + "\n\n".join(
            f"{d} — note:\n\nNote #{n:02d} " + "word " * 40 for n, d in enumerate(days18, 1))
        q30 = mk18(["question", "A question that gathered notes", "--body", put18("q30.md", body30 + "\n"), "--ref", qa])
        js18(["note", q30, "--body", put18("last.md", "Note #31 the newest.\n")], day="2026-07-01")
        days18.append("2026-07-01")
        whole18 = text_of(c18, ["show", q30, "--all"], day=d18)
        cut18 = text_of(c18, ["show", q30], day=d18)
        shown18 = re.findall(r"^\d{4}-\d{2}-\d{2} — note:", cut18, re.M)
        gone = re.search(r"^\[(\d+) earlier note\(s\), (\d{4}-\d{2}-\d{2}) to (\d{4}-\d{2}-\d{2}), not shown: flow show " + q30 + r" --all\]$", cut18, re.M)
        expect("flow show of a card whose notes pass the budget prints the statement, one line for the earlier notes with their count and days, the newest notes and the links",
               len(whole18) > 2000 and len(cut18) <= 2000 and gone is not None and int(gone.group(1)) + len(shown18) == 31 and 0 < len(shown18) < 31
               and gone.group(2) == "2026-06-01" and gone.group(3) == days18[int(gone.group(1)) - 1] and "Note #31 the newest." in cut18 and "#01 " not in cut18
               and "\nWhat counts as an answer.\nThe second line.\n" in cut18 and cut18.startswith(f"records/questions/{q30}-") and "standing: ready (in the common deck)" in cut18
               and f"  references: {qa} — A question to restate" in cut18 and cut18.index("What counts") < cut18.index(gone.group(0)) < cut18.index("Note #31") < cut18.index("links:"))
        expect("flow show --all prints the whole file, every note and no bracketed line, and --budget takes another bound",
               all(f"Note #{n:02d} " in whole18 for n in range(1, 31)) and "earlier note(s)" not in whole18 and whole18.index("Note #01") < whole18.index("Note #31")
               and len(text_of(c18, ["show", q30, "--budget", "6000"], day=d18)) > len(cut18) and text_of(c18, ["show", q30, "--budget", "100000"], day=d18) == whole18)
        tiny18 = text_of(c18, ["show", q30, "--budget", "50"], day=d18)
        expect("under a budget the parts always printed fill alone, the statement is cut to its first line, no note is printed and the links stay: the one print that stands over the budget",
               "Note #31 the newest." not in tiny18 and "[31 dated note(s), 2026-06-01 to 2026-07-01, not shown: flow show " + q30 + " --all]" in tiny18 and "links:" in tiny18
               and "\nWhat counts as an answer.\n" in tiny18 and "The second line." not in tiny18 and "[the statement goes on, " in tiny18 and len(tiny18) > 50)
        rc, pl = js18(["show", q30])
        expect("flow show --json is whole whatever the budget: the body with every note", rc == 0 and pl["body"] == ld18()[q30].body and pl["body"].count(" — note:") == 31
               and pl["links"]["references"][0]["id"] == qa)
        for argv, why in ((["show", q30, "--all", "--budget", "500"], "--all prints the whole file: it takes no --budget"), (["show", q30, "--budget", "0"], "--budget 0: the characters printed, 1 or more")):
            rc, pl = js18(argv)
            expect(f"planted: flow {' '.join(argv[2:])} is refused", rc == 1 and why in msg18(pl))
        small18 = text_of(c18, ["show", qn], day=d18)
        expect("a card whose whole print fits the budget is printed as it is, with no bracketed line", "[" not in small18.split("---\n", 2)[2] and small18 == text_of(c18, ["show", qn, "--all"], day=d18))
        # a statement over the budget is cut at a line's end
        long18 = "".join(f"Line {n:02d} of a statement that is set out at some length.\n" for n in range(1, 61))
        qs = mk18(["question", "A question with a long statement", "--body", put18("long.md", long18 + "".join(f"\n2026-06-0{n} — note:\n\n{w} note, " + "set out at some length, " * 8 + "to take room.\n" for n, w in ((1, "First"), (2, "Second"), (3, "Third"))))])
        cut = text_of(c18, ["show", qs], day=d18)
        more = re.search(r"^\[the statement goes on, (\d+) more character\(s\): flow show " + qs + r" --all\]$", cut, re.M)
        lines18 = long18.rstrip("\n").split("\n")
        k = sum(1 for l in cut.split("\n") if l.startswith("Line ") and " of a statement" in l)
        expect("a statement that alone is over the budget is cut at a line's end, the characters left counted, and the notes the room left does not hold are counted",
               more is not None and 0 < k < 60 and int(more.group(1)) == len(long18.rstrip("\n")) - len("\n".join(lines18[:k]))
               and f"Line {k:02d} of" in cut and f"Line {k + 1:02d} of" not in cut and "Third note," not in cut and "First note," not in cut
               and "[3 dated note(s), 2026-06-01 to 2026-06-03, not shown: flow show " + qs + " --all]" in cut and len(cut) <= 2000
               and cut.index(more.group(0)) < cut.index("3 dated note(s)") and "Line 60 of" in text_of(c18, ["show", qs, "--all"], day=d18))
        # back-references: whole where twenty or fewer, one line a field beyond
        for count, name in ((20, "twenty"), (21, "twenty-one")):
            hub = mk18(["question", f"A question named by {name}", "--body", stmt18])
            for n in range(count):
                mk18(["idea", f"Referrer {n:02d} of the card, whose title runs on to fill the line at some length", "--ref", hub])
            cut = text_of(c18, ["show", hub, "--budget", "2000"], day=d18)
            whole = text_of(c18, ["show", hub, "--all"], day=d18)
            if count == 20:
                expect("a card with twenty referrers over the budget lists them all, one a line",
                       len(whole) > 2000 and cut.count("\n  references ← ") == 20 and "record(s): flow find --refers" not in cut)
            else:
                expect("a card with twenty-one referrers over the budget has one line a field in place of the list, `flow find --refers` named; --all lists them",
                       len(whole) > 2000 and f"\n  references ← 21 record(s): flow find --refers {hub}\n" in cut + "\n" and "Referrer 00" not in cut
                       and whole.count("Referrer ") == 21 and "record(s): flow find --refers" not in whole)


def section_31():
    # a search that ranks, the tags and `flow balance`
    with tempfile.TemporaryDirectory() as t21:
        r21 = Path(t21)
        do_init(r21, build_parser().parse_args(["init", "--log", "WORKLOG.md"]))
        (r21 / "flow.toml").write_text((r21 / "flow.toml").read_text(encoding="utf-8").replace("budget = 14000", "budget = 2000"), encoding="utf-8")
        c21 = Config(r21)
        d21 = "2026-09-25"
        js21 = lambda argv, day=d21: dispatched(c21, argv, today=day, as_json=True, quiet=True)
        tx21 = lambda argv, day=d21: text_of(c21, argv, day=day).splitlines()
        mk21 = lambda argv, day=d21: js21(argv, day)[1]["created"][0]
        ld21 = lambda: load_all(c21)
        put21 = lambda name, text: [(r21 / name).write_text(text, encoding="utf-8"), str(r21 / name)][1]
        tree21 = lambda: {str(x.relative_to(r21)): x.read_bytes() for x in sorted(r21.rglob("*")) if x.is_file()}
        ids21 = lambda argv: [x["id"] for x in js21(argv)[1]["records"]]
        # the words `cache` and `slow`: in the title, in the summary, in the body, and one of them alone
        q_t = mk21(["question", "Why is the cache slow", "--summary", "Lookups wait.", "--body", put21("b1.md", "It waits on the disk.\n")], "2026-09-01")
        t_s = mk21(["task", "Profile the lookups", "--summary", "Find why the cache is slow on a cold start.", "--body", put21("b2.md", "Run it.\n")], "2026-09-02")
        i_b = mk21(["idea", "Warm the lookups", "--summary", "Read ahead.", "--body", put21("b3.md", "Reading ahead.\nThe Cache stays warm,\nso nothing is SLOW.\n")], "2026-09-03")
        f_p = mk21(["finding", "Cache misses", "--summary", "A miss costs a read.", "--evidence", "reference:INBOX.md", "--tag", "perf"], "2026-09-04")
        q_c = mk21(["question", "A slow cache once", "--summary", "Settled.", "--body", put21("b4.md", "Old.\n")], "2026-09-05")
        f_c = mk21(["finding", "The cache is slow on cold start", "--summary", "Measured.", "--evidence", "reference:INBOX.md", "--answers", q_c], "2026-09-06")
        q_x = mk21(["question", "Unrelated", "--summary", "Nothing.", "--body", put21("b5.md", "Nothing here.\n")], "2026-09-07")
        gone21 = mk21(["task", "Slow cache removed", "--summary", "Gone.", "--body", put21("b6.md", "x\n")], "2026-09-08")
        js21(["remove", gone21, "--reason", "planted"], "2026-09-08")
        before21 = tree21()
        rc, pl = js21(["find", "--words", "CACHE slow"])
        rows21 = [(x["id"], x["match"]) for x in pl["records"]]
        expect("find --words ranks by class and, in a class, the live records before the closed: the title (the answered question after the live two, the newer finding first), the summary, the body, one word alone; a removed record is hidden",
               rc == 0 and [i for i, _ in rows21] == [f_c, q_t, q_c, t_s, i_b, f_p]
               and [m["in"] for _, m in rows21] == ["title", "title", "title", "summary", "body", "some"]
               and [m["words"] for _, m in rows21] == [2, 2, 2, 2, 2, 1] and gone21 not in json.dumps(pl["records"]))
        txt21 = tx21(["find", "--words", "CACHE slow"])
        line21 = ld21()[i_b].path.read_text(encoding="utf-8").split("\n").index("The Cache stays warm,") + 1
        expect("a row ends with its class, a body row has a second line, the file's path, the line's number and the first line of the body that holds a word, and the closing line counts the classes",
               txt21[0] == f"{f_c} | standing, reference | The cache is slow on cold start — in: title".replace("standing, reference", "reference")
               and f"{q_c} | answered (discard pile) | A slow cache once — in: title" in txt21 and f"{t_s} | open (ready) | Profile the lookups — in: summary" in txt21
               and txt21[txt21.index(f"{i_b} | open (ready) | Warm the lookups — in: body") + 1] == f"  {rel(c21, ld21()[i_b].path)}:{line21}: The Cache stays warm,"
               and f"{f_p} | reference | Cache misses — in: 1 of 2 words" in txt21
               and txt21[-1] == "6 record(s) hold the words: 3 in the title, 1 in the summary, 1 in the body, 1 hold some")
        txt21 = tx21(["find", "--words", "cache slow", "--top", "2"])
        expect("--top N prints the first N rows and the closing line says how many were shown and the flag that shows all; where no row is left out the clause is not there, and twenty rows is the default",
               len([l for l in txt21 if " — in: " in l]) == 2 and txt21[-1] == "6 record(s) hold the words: 3 in the title, 1 in the summary, 1 in the body, 1 hold some; the first 2 shown: --top 6"
               and "shown" not in tx21(["find", "--words", "cache slow", "--top", "6"])[-1] and FIND_TOP == 20)
        expect("--words goes with the other filters: --type, --tag, --state, and --grep stays a regular expression over the file",
               ids21(["find", "--words", "cache slow", "--type", "finding"]) == [f_c, f_p] and ids21(["find", "--words", "cache", "--tag", "perf"]) == [f_p]
               and ids21(["find", "--words", "cache", "--state", "answered"]) == [q_c] and ids21(["find", "--words", "cache slow", "--grep", "(?m)^type: finding"]) == [f_c, f_p])
        rc, pl = js21(["find", "--words", "cache slow", "--top", "1"])
        expect("under --json each record carries match, in, words and line (null but for a body row), and found counts the classes and the rows left out",
               pl["records"][0]["match"] == {"in": "title", "words": 2, "line": None}
               and pl["found"] == {"records": 6, "title": 3, "summary": 1, "body": 1, "some": 1, "left_out": 5}
               and js21(["find", "--words", "warm"])[1]["records"][0]["match"] == {"in": "title", "words": 1, "line": None}
               and js21(["find", "--words", "warm ahead"])[1]["records"][0]["match"] == {"in": "summary", "words": 2, "line": None}
               and js21(["find", "--words", "stays slow"])[1]["records"][0]["match"] == {"in": "body", "words": 2, "line": line21})
        expect("a search that holds no record says so in its closing line", tx21(["find", "--words", "zzzz"]) == ["0 record(s) hold the words: 0 in the title, 0 in the summary, 0 in the body, 0 hold some"]
               and js21(["find", "--words", "zzzz"])[1]["records"] == [])
        t_k = mk21(["task", "Slow disk", "--summary", "Waits.", "--body", put21("b7.md", "x\n")], "2026-09-03")
        got21 = ids21(["find", "--words", "cache slow disk"])
        expect("in a class the words the title holds come before the newest: of two records that hold some of the words, the older one with two in its title is first",
               [x for x in got21 if x in (t_k, f_p)] == [t_k, f_p] and js21(["find", "--words", "cache slow disk"])[1]["records"][got21.index(t_k)]["match"]["in"] == "some")
        for argv, why in ((["find", "--words", "  "], "--words takes one word or more"), (["find", "--top", "3"], "--top bounds --words"),
                          (["find", "--words", "cache", "--top", "0"], "--top 0"), (["find", "--type", "finding", "--by-value", "--words", "cache"], "--by-value orders")):
            rc, pl = js21(argv)
            expect(f"planted: {' '.join(argv[1:])} is refused, saying `{why}`", rc == 1 and why in pl["problems"][0]["msg"])
        # the tags
        untagged21 = sum(1 for r in ld21().values() if r["state"] != "removed" and not r["tags"])
        expect("tags --counts prints a line a tag, the most held first, then the tags, those held by one record and the records untagged; --json keeps the records of each tag",
               tx21(["tags", "--counts"]) == ["perf (1)", f"1 tag(s), 1 held by one record; {untagged21} record(s) untagged"]
               and js21(["tags"])[1]["tags"] == {"perf": [f_p]})
        rc, pl = js21(["question", "Tagged twice", "--summary", "S.", "--tag", "perf", "--tag", "fresh", "--tag", "fresh2"])
        out21 = tx21(["question", "Tagged again", "--summary", "S.", "--tag", "fresh", "--tag", "fresh3"])
        expect("a mint with --tag prints, after its lines, a line for each tag no other record held, and none for one another record holds; under --json new_tags names them",
               rc == 0 and pl["new_tags"] == ["fresh", "fresh2"]
               and out21[-1] == "tag fresh3 is new: no other record holds it (`flow tags --counts` lists the tags in use)"
               and not any(l.startswith("tag perf") or l.startswith("tag fresh is") for l in out21) and out21[-2].startswith("index refreshed"))
        tags21 = tx21(["tags", "--counts"])
        expect("tags --counts puts the tag held by most first, the tags held by one record after it by name", tags21[:2] == ["fresh (2)", "perf (2)"] and tags21[-1].startswith("4 tag(s), 2 held by one record; "))
        rc, pl = js21(["tag", q_x, "+rare", "+perf"])
        rc2, pl2 = js21(["tag", q_x, "-rare", "+fresh"])
        expect("flow tag +T says a new tag in the same line and new_tags; a tag another record holds, a tag taken off and a tag the record held already are none",
               pl["new_tags"] == ["rare"] and pl2["new_tags"] == [] and tx21(["tag", q_x, "+rare2"])[-1].startswith("tag rare2 is new: no other record holds it")
               and js21(["idea", "Plain", "--summary", "S."])[1]["new_tags"] == [])
        # a part of a split that carries a tag no record held: said once, not for a tag two parts carry or another record holds
        sp21 = mk21(["question", "Two questions in one", "--summary", "S.", "--body", put21("sp.md", "What counts: two things.\n")])
        plan21 = put21("plan.jsonl", "\n".join(json.dumps(x) for x in (
            {"split": sp21, "kind": "question", "title": "Two questions in one"},
            {"part": "A", "title": "Part A of the two", "summary": "The first.", "body": "What counts: the first.", "tags": ["splitnew", "shared-by-parts", "perf"], "value": None, "size": None},
            {"part": "B", "title": "Part B of the two", "summary": "The second.", "body": "What counts: the second.", "tags": ["shared-by-parts"], "value": None, "size": None})) + "\n")
        out21 = tx21(["split", sp21, "--from", plan21])
        expect("a split whose part carries a tag no record held says it is new, once; a tag two parts carry and a tag another record holds are not new",
               out21[-1] == "tag splitnew is new: no other record holds it (`flow tags --counts` lists the tags in use)" and sum(l.startswith("tag ") for l in out21) == 1)
        # flow balance
        js21(["remove", q_x, "--reason", "done with it"])
        (r21 / "CLAUDE.md").write_text("Instructions.\n" * 10, encoding="utf-8")
        (r21 / "AGENTS.md").write_text("More.\n", encoding="utf-8")
        (r21 / "WORKLOG.md").write_text("# Log\n\n## 2026-09-25 — the top\n\nTop entry here.\n\n## 2026-09-20 — the first\n\nOld entry.\n", encoding="utf-8")
        g21 = mk21(["goal", "Know the cache", "--body", put21("g.md", "The goal.\n")])
        dn21 = mk21(["direction", "Smaller cards", "--body", put21("d.md", "The direction.\n")])
        big = "The statement of a question that runs long. " * 60
        qb21 = mk21(["question", "A statement over the budget", "--summary", "Long.", "--body", put21("big.md", big + "\n"), "--serves", g21])
        qh21 = mk21(["question", "A history grown long", "--summary", "Notes.", "--body", put21("h.md", "Short statement.\n"), "--serves", g21], "2026-09-10")
        for n in range(1, 5):
            js21(["note", qh21, "--body", put21("n.md", f"Note {n}. " + "word " * 100 + "\n")], f"2026-09-{10 + n}")
        for n in range(3):
            js21(["draw", qh21, "--owner", "agent"], f"2026-09-{20 + n}")
            js21(["return", qh21, "--note", "no further"], f"2026-09-{20 + n}")
        qn21 = mk21(["question", "The question named by many", "--summary", "Many.", "--body", put21("m.md", "Named.\n")])
        for n in range(SHOW_REFERRERS):
            mk21(["task", f"A task {n}", "--summary", "S.", "--ref", qn21])
        mk21(["finding", "A finding of it", "--summary", "S.", "--evidence", "reference:INBOX.md", "--ref", qn21])
        far21 = mk21(["finding", "A finding alone", "--summary", "S.", "--evidence", "reference:INBOX.md"])
        mk21(["finding", "A finding of the long history", "--summary", "S.", "--evidence", "reference:INBOX.md", "--ref", qh21])
        before21 = tree21()
        txt21 = tx21(["balance"], "2026-09-30")
        after21 = tree21()
        recs21 = ld21()
        stmt21 = lambda i: len(statement_of(recs21[i].body)[0])
        hist21 = len("\n".join(recs21[qh21].body.split("\n")[statement_of(recs21[qh21].body)[1]:]).strip())
        under21 = lambda h: txt21[txt21.index(f"## {h}") + 1]
        expect("flow balance prints its headings in order, each with a line of the brief's shape: a statement over the budget, a long history, the card returned most, the record named most",
               txt21[:3] == ["# Balance", "", "read budget: 2000 characters"]
               and [l for l in txt21 if l.startswith("## ")] == ["## Statement over the budget", "## Long history", "## Returned most", "## Named most", "## Goals and directions", "## Loose", "## Findings", "## Rested on most", "## Cards", "## Tags", "## Read whole"]
               and under21("Statement over the budget") == f"{qb21} — statement {stmt21(qb21)} characters — A statement over the budget" and stmt21(qb21) > 2000
               and under21("Long history") == f"{qh21} — statement {stmt21(qh21)} characters, history {hist21} characters in 7 dated note(s), the newest of 2026-09-22 — A history grown long"
               and under21("Returned most") == f"{qh21} — returned 3 time(s), started 2026-09-20, 7 dated note(s) — A history grown long"
               and under21("Named most") == f"{qn21} — named by {SHOW_REFERRERS + 1} record(s): {SHOW_REFERRERS} task(s), 1 finding(s) — The question named by many")
        expect("goals and directions: each open one, goals first, with the questions that serve it and those open and the standing findings within two links of them; a direction no question serves says so",
               under21("Goals and directions") == f"{g21} — 2 question(s) serve it, 2 open; 1 finding(s) within two links — Know the cache"
               and txt21[txt21.index("## Goals and directions") + 2] == f"{dn21} — no question serves it — Smaller cards")
        pl = js21(["balance"], "2026-09-30")[1]
        open_loose21 = sorted(r.id for r in recs21.values() if r.type == "question" and r["state"] == "open" and not r["serves"])
        expect("loose: the open questions that serve nothing, the standing findings more than two links from every question, the records that name none and are named by none, counted in the text and by id under --json",
               pl["loose_questions"] == open_loose21 and qn21 in open_loose21 and qb21 not in open_loose21 and pl["far_findings"] == sorted([f_p, far21])
               and far21 in pl["unlinked"] and f_p in pl["unlinked"] and g21 not in pl["unlinked"] and qn21 not in pl["unlinked"]
               and txt21[txt21.index("## Loose") + 1:txt21.index("## Loose") + 4] == [f"{len(pl['loose_questions'])} open question(s) serve no goal and no direction",
                                                                                      f"{len(pl['far_findings'])} standing finding(s) lie more than two links from every question",
                                                                                      f"{len(pl['unlinked'])} record(s) name no record and are named by none"])
        expect("tags and what is read whole: the tags and those held by one record, the index, the log's top entry and the instruction files the root holds, with the loaded ones said so",
               under21("Tags") == f"{len(js21(['tags'])[1]['tags'])} tag(s), 3 held by one record: flow tags --counts"
               and txt21[txt21.index("## Read whole") + 1:txt21.index("## Read whole") + 5] == [
                   f"records/INDEX.md — {len(c21.index.read_text(encoding='utf-8'))} characters", f"the log's top entry — {len('## 2026-09-25 — the top' + chr(10) * 2 + 'Top entry here.')} characters",
                   "CLAUDE.md — 140 characters, loaded by every session before its first command", "AGENTS.md — 6 characters, loaded by every session before its first command"]
               and txt21[-2:] == ["", "These are signals and no rules: nothing here is refused or failed."])
        expect("flow balance is a read: no file of the tree changes, and a heading of five lines or fewer has no `and N more` line", before21 == after21 and not any(l.startswith("and ") for l in txt21))
        rc, pl = js21(["balance", "--top", "1"], "2026-09-30")
        expect("under --json the answer holds the budget, the list of each heading, the goals, loose_questions, far_findings and unlinked, the tags, read_whole and the text the dashboard shows",
               rc == 0 and {"budget", "statement_over", "long_history", "returned_most", "named_most", "goals", "loose_questions", "far_findings", "unlinked", "tags", "read_whole", "text"} <= set(pl)
               and pl["statement_over"][0]["id"] == qb21 and pl["returned_most"][0]["returned"] == 3 and pl["named_most"][0]["by_kind"] == {"task": SHOW_REFERRERS, "finding": 1}
               and pl["tags"]["count"] == len(js21(["tags"])[1]["tags"]) and [x["path"] for x in pl["read_whole"]][:2] == ["records/INDEX.md", "the log's top entry"]
               and "## Statement over the budget\n- " in pl["text"])
        extra21 = mk21(["question", "A second statement over the budget", "--summary", "Long.", "--body", put21("big2.md", big + "More.\n"), "--serves", g21])
        lines = tx21(["balance", "--top", "1"], "2026-09-30")
        at = lines.index("## Statement over the budget")
        expect("--top N bounds the lines of a heading and a line `and N more: --top M` names the number that shows all of them",
               lines[at + 1:at + 4] == [f"{extra21} — statement {len(statement_of(ld21()[extra21].body)[0])} characters — A second statement over the budget", "and 1 more: --top 2", ""]
               and "and " not in "".join(l[:4] for l in tx21(["balance", "--top", "2"], "2026-09-30")[at + 1:at + 3]) and js21(["balance", "--top", "0"])[0] == 1)
        # a project with no log, no instructions file, no tags and no records
        with tempfile.TemporaryDirectory() as t22:
            r22 = Path(t22)
            (r22 / "flow.toml").write_text("", encoding="utf-8")
            c22 = Config(r22)
            lines = text_of(c22, ["balance"]).splitlines()
            expect("flow balance in a project with no records, no log, no tags and no instructions file prints each heading as none or its zero line and writes nothing",
                   [l for l in lines if l.startswith("## ")] == ["## Statement over the budget", "## Long history", "## Returned most", "## Named most", "## Goals and directions", "## Loose", "## Findings", "## Rested on most", "## Cards", "## Tags", "## Read whole"]
                   and lines.count("none") == 10 and "0 open question(s) serve no goal and no direction" in lines and "0 record(s) name no record and are named by none" in lines
                   and sorted(x.name for x in r22.rglob("*")) == ["flow.toml"]
                   and dispatched(c22, ["find", "--words", "x"], today=d21, as_json=True, quiet=True)[0] == 0
                   and dispatched(c22, ["tags", "--counts"], today=d21, as_json=True, quiet=True)[1]["lines"] == ["0 tag(s), 0 held by one record; 0 record(s) untagged"])
        pg21 = next((x for x in pages_manifest(c21)["routes"] if x["path"] == "/flow/balance"), None)
        expect("flow pages gives the dashboard a page for the balance, the markdown view of what `balance` answers in `text`, and the navigation names it",
               pg21 == {"path": "/flow/balance", "view": "markdown", "run": ["balance"], "field": "text", "title": "Balance"} and {"label": "Balance", "path": "/flow/balance"} in pages_manifest(c21)["nav"])


def section_32():
    # `flow show` within the budget, and `flow balance` by the same measure
    with tempfile.TemporaryDirectory() as t23:
        r23 = Path(t23)
        do_init(r23, build_parser().parse_args(["init", "--log", "WORKLOG.md"]))
        (r23 / "flow.toml").write_text((r23 / "flow.toml").read_text(encoding="utf-8").replace("budget = 14000", "budget = 2000"), encoding="utf-8")
        c23 = Config(r23)
        d23 = "2026-09-25"
        js23 = lambda argv, day=d23: dispatched(c23, argv, today=day, as_json=True, quiet=True)
        mk23 = lambda argv, day=d23: js23(argv, day)[1]["created"][0]
        put23 = lambda name, text: [(r23 / name).write_text(text, encoding="utf-8"), str(r23 / name)][1]
        shown23 = lambda i, *more: text_of(c23, ["show", i, *more], day=d23)
        parts23 = lambda i: show_parts(c23, load_all(c23), load_all(c23)[i], d23)
        stmt = lambda n, w: "".join(f"Line {k:02d} of {w}, set out at some length to take room.\n" for k in range(1, n + 1))
        # a statement that fits alone, one note, and links that push the whole over
        refs23 = [mk23(["idea", f"A linked idea {k:02d}, whose title runs on to fill the line at some length for the card to name", "--body", put23(f"i{k}.md", "An idea.\n")])
                  for k in range(3)]
        shape = mk23(["question", "A statement that fits alone", "--body", put23("shape.md", stmt(18, "a statement") + "\n2026-09-01 — note:\n\nThe one note, " + "set out at some length, " * 8 + "to take room.\n"),
                      *[x for i in refs23 for x in ("--ref", i)]])
        p = parts23(shape)
        out = shown23(shape)
        expect("a card whose statement fits alone and not with the links is printed within the budget: the statement cut, the links whole, the one note counted and not printed",
               len(p["statement"]) <= 2000 < show_sizes(p)[1] and show_sizes(p)[0] <= 2000 and len(out) <= 2000 and "[the statement goes on, " in out
               and out.count("\n  references: idea-") == 3 and "links:" in out and "The one note," not in out
               and "[1 dated note(s), 2026-09-01 to 2026-09-01, not shown: flow show " + shape + " --all]" in out and "Line 01 of a statement" in out and "Line 18 of a statement" not in out
               and "Line 18 of a statement" in shown23(shape, "--all") and "The one note," in shown23(shape, "--all"))
        # a newest note that does not fit after the statement is counted and printed no more than the older ones are
        big = mk23(["question", "A card whose newest note is large", "--body", put23("big.md", stmt(3, "a short statement") + "\n2026-09-01 — note:\n\nThe older note.\n"
                                                                              + "\n2026-09-02 — note:\n\nThe newest note, " + "set out at some length, " * 120 + "to take room.\n")])
        out = shown23(big)
        expect("a large newest note that does not fit after the statement is counted and not printed, the older note with it, the statement whole",
               len(out) <= 2000 and "Line 03 of a short statement" in out and "The newest note," not in out and "The older note." not in out
               and "[2 dated note(s), 2026-09-01 to 2026-09-02, not shown: flow show " + big + " --all]" in out and "[the statement goes on" not in out)
        # a card that fits whole is whole
        small = mk23(["question", "A small card", "--body", put23("small.md", stmt(2, "a small card") + "\n2026-09-01 — note:\n\nA short note.\n")])
        expect("a card whose whole print fits the budget is printed whole, with no bracketed line", shown23(small) == shown23(small, "--all") and "[" not in shown23(small).split("---\n", 2)[2]
               and "A short note." in shown23(small))
        # many short notes: as many as the room holds, newest first, the others counted
        many = mk23(["question", "A card with many notes", "--body", put23("many.md", stmt(2, "a short statement") + "".join(f"\n2026-08-{k:02d} — note:\n\nNote #{k:02d} " + "word " * 20 + "\n" for k in range(1, 21)))])
        out = shown23(many)
        gone = re.search(r"^\[(\d+) earlier note\(s\), 2026-08-01 to 2026-08-(\d+), not shown: flow show " + many + r" --all\]$", out, re.M)
        n_shown = len(re.findall(r"^2026-08-\d+ — note:", out, re.M))
        expect("a card with many notes prints the newest that fit, the earlier ones counted with their days",
               len(out) <= 2000 and gone is not None and int(gone.group(1)) + n_shown == 20 and 0 < n_shown < 20 and "Note #20 " in out and f"Note #{20 - n_shown + 1:02d} " in out
               and f"Note #{20 - n_shown:02d} " not in out and int(gone.group(2)) == 20 - n_shown)
        # a statement over the budget alone
        over = mk23(["question", "A statement over the budget", "--body", put23("over.md", stmt(40, "a long statement"))])
        expect("a statement over the budget alone is cut within it", len(shown23(over)) <= 2000 and "[the statement goes on, " in shown23(over))
        # the balance reads the same measure
        rc, pl = js23(["balance", "--top", "20"])
        ids_over, ids_history = [x["id"] for x in pl["statement_over"]], [x["id"] for x in pl["long_history"]]
        expect("flow balance lists under `Statement over the budget` the cards whose statement with the parts `flow show` always prints is over it, the card whose statement fits alone among them, "
               "and under `Long history` the cards `flow show` cuts the notes of alone",
               rc == 0 and shape in ids_over and over in ids_over and big in ids_history and many in ids_history
               and not {shape, over} & set(ids_history) and not {big, many} & set(ids_over) and small not in ids_over + ids_history
               and [x["statement"] for x in pl["statement_over"] if x["id"] == shape] == [len(p["statement"])])
        lines23 = text_of(c23, ["balance"], day=d23).splitlines()
        expect("the balance's lines keep their forms: the statement's own length under the first heading, the history's under the second",
               f"{shape} — statement {len(p['statement'])} characters — A statement that fits alone" in lines23
               and any(l.startswith(f"{many} — statement ") and ", history " in l and " in 20 dated note(s), the newest of 2026-08-20 — " in l for l in lines23))
        # a budget no print can keep: the parts always printed, with the first line of the statement, stand over it
        out = text_of(c23, ["show", shape, "--budget", "300"], day=d23)
        expect("where the parts always printed are over the budget alone the statement is cut to its first line and the print stands over, the one case",
               len(out) > 300 and "Line 01 of a statement" in out and "Line 02 of a statement" not in out and "links:" in out
               and "[1 dated note(s), 2026-09-01 to 2026-09-01, not shown: flow show " + shape + " --all]" in out)


def section_33():
    # `flow batch FILE`: many transitions in one run, all or none, the linter and the index once
    with tempfile.TemporaryDirectory() as tmp:
        root, twin = Path(tmp) / "batch", Path(tmp) / "singly"
        for r in (root, twin):
            r.mkdir()
            do_init(r, build_parser().parse_args(["init"]))
        cfg, one = Config(root), Config(twin)
        rows = Path(tmp) / "rows.jsonl"
        tree = lambda r=root: {x.relative_to(r).as_posix(): x.read_bytes() for x in sorted(r.rglob("*")) if x.is_file()}

        def batch(lines, argv=("batch",), **kw):
            rows.write_text("".join(x + "\n" if isinstance(x, str) else json.dumps(x) + "\n" for x in lines), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc, p = dispatch(cfg, [*argv, str(rows)], today=today, as_json=kw.get("as_json", False), quiet=False)
            return rc, p, out.getvalue() + err.getvalue()

        run = [{"do": "idea", "as": "i", "title": "@dataclass", "summary": "@home", "body": "@words"},
               {"do": "question", "as": "q", "title": "Is it so", "summary": "A question.", "body": "A proof answers it.", "ref": ["@i"], "size": "small"},
               {"do": "task", "as": "t", "title": "Prove it", "summary": "A task.", "body": "Done when proved.", "ref": "@q"},
               {"do": "block", "id": "@q", "on": ["@t"], "reason": "the proof comes first"},
               {"do": "rank", "id": "@t", "n": 1},
               {"do": "draw", "ids": ["@t"], "owner": "agent"},
               {"do": "tag", "id": "@t", "changes": ["+trial", "+batch"]},
               {"do": "note", "id": "@t", "body": "Begun.\n\nWith a second paragraph, a line\u2028separator in it."},
               {"do": "make", "task": "@t", "resolution": "Proved."},
               {"do": "note", "id": "@t", "body": "Noted in the archive."},
               {"do": "set", "id": "@q", "field": "value", "value": "high"}]
        counts, real_index = [], render_index
        globals()["render_index"] = lambda *a, **kw: (counts.append(1), real_index(*a, **kw))[1]
        try:
            rc, p, said = batch(run)
        finally:
            globals()["render_index"] = real_index
        expect("flow batch: a run that mints, links, blocks, ranks, draws, tags, notes, makes, notes the archived card and sets is written, the index rendered once",
               rc == 0 and len(counts) == 1 and p["created"] == ["idea-0001", "question-0001", "task-0001"] and p["changed"] == []
               and [r["row"] for r in p["rows"]] == list(range(1, 12)) and "11 row(s) written; 3 record(s) created" in said and "row 9:   refers to it" in said)
        expect("text that begins with @ stays as written in a title, a summary and a body",
               load_all(cfg)["idea-0001"]["title"] == "@dataclass" and load_all(cfg)["idea-0001"]["summary"] == "@home" and load_all(cfg)["idea-0001"].body.strip() == "@words")
        # the same writes as commands, one by one, on a second tree
        made = {}
        text = Path(tmp) / "text.md"
        for row in run:
            argv = [row["do"]]
            for key, v in row.items():
                if key in ("do", "as"):
                    continue
                v = [re.sub(r"^([+-]?)@([a-z]+)$", lambda m: m.group(1) + made[m.group(2)] if m.group(2) in made else m.group(0), str(x))
                     for x in (v if isinstance(v, list) else [v])]
                if key in ("title", "id", "task", "field", "ids", "changes", "n") or key == "value" and row["do"] == "set":
                    argv += v
                elif key in ("body", "resolution"):
                    text.write_text(row[key], encoding="utf-8")
                    argv += [f"--{key}", str(text)]
                else:
                    argv += [x for i in v for x in (f"--{key}", i)]
            res = dispatch(one, argv, today=today, as_json=True, quiet=True)[1]
            if row.get("as"):
                made[row["as"]] = res["created"][0]
        expect("the tree a batch writes is byte for byte the tree its rows write as commands", tree() == tree(twin))

        before = tree()
        refusals = [{"do": "finding", "as": "f", "title": "No evidence", "summary": "It has none.", "body": "Words."},
                    {"do": "note", "id": "@f", "body": "x"},
                    {"do": "note", "id": "idea-0001", "body": "a good row"},
                    {"do": "nott", "id": "idea-0001"},
                    {"do": "note", "ident": "idea-0001", "body": "x"},
                    {"do": "note", "id": "@nobody", "body": "x"},
                    {"do": "make", "task": "task-0001"},
                    {"do": "remove", "id": "task-0099", "reason": "none"},
                    {"do": "task", "title": "x" * 200, "summary": "s", "body": "b"}]
        rc, p, said = batch(refusals)
        why = {r["row"]: r["msg"] for r in p["refused"]}
        expect("planted: nine rows of which eight are refused, each for its own reason, leave the tree as it was",
               rc == 1 and tree() == before and sorted(why) == [1, 2, 4, 5, 6, 7, 8, 9] and "--evidence" in why[1] and why[2].startswith("not tried: @f")
               and "no command a batch runs" in why[4] and '"ident"' in why[5] and "no row above made" in why[6] and "--resolution" in why[7]
               and "does not exist" in why[8] and "over the limit" in why[9] and "8 of 9 row(s) refused, nothing written" in said
               and p["rows"] == [] and p["created"] == [] and p["problems"][0]["msg"].startswith("row 1: "))
        shapes = [({"do": "note", "id": "idea-0001", "body": None}, '"body" is a string'),
                  ({"do": "note", "id": "idea-0001", "body": {"a": 1}}, '"body" is a string'),
                  ('{"do": "note", "id": "idea-0001", "body": "a", "body": "b"}', 'gives "body" twice'),
                  ('{"do": "note", ', "not valid JSON"),
                  ('["note"]', 'whose "do" names the command'),
                  ({"do": "note", "id": ["idea-0001", "question-0001"], "body": "x"}, "takes one value, not a list"),
                  ({"do": "set", "id": "question-0001", "value": "low"}, 'needs "field" where "value" is given'),
                  ({"do": "set", "id": "question-0001", "from": "rows.jsonl"}, 'no "from" here'),
                  ({"do": "set", "id": "question-0001", "field": "value"}, "ID FIELD VALUE"),
                  ({"do": "evidence", "move": ["formal:A", "formal:B"]}, 'no "move" here'),
                  ({"do": "evidence", "replace-from": "rows.jsonl"}, 'no "replace-from" here'),
                  ({"do": "evidence"}, "FINDING ITEM"),
                  ({"do": "split", "id": "question-0001"}, "no command a batch runs"),
                  ({"do": "show", "ids": ["question-0001"]}, "no command a batch runs"),
                  ({"do": "batch", "file": "rows.jsonl"}, "no command a batch runs"),
                  ({"do": "draw", "ids": ["idea-0001"], "refill": False}, "is a flag"),
                  ({"do": "note", "id": "idea-0001", "body": "x", "as": "n"}, "makes nothing"),
                  ({"do": "idea", "as": "F 1", "title": "T", "summary": "s", "body": "b"}, '"as" is a name'),
                  ({"do": "idea", "as": "twice", "title": "T", "summary": "s", "body": "b"}, None),
                  ({"do": "idea", "as": "twice", "title": "U", "summary": "s", "body": "b"}, "is the name row 19 gave already"),
                  ({"do": "ref", "id": "question-0001", "changes": ["+@later"]}, "no row above made"),
                  ({"do": "idea", "as": "later", "title": "V", "summary": "s", "body": "b"}, None)]
        rc, p, _ = batch([x for x, _ in shapes])
        why = {r["row"]: r["msg"] for r in p["refused"]}
        missed = [(n, w) for n, (_, w) in enumerate(shapes, 1) if (w is None) != (n not in why) or w is not None and w not in why.get(n, "")]
        expect(f"planted: a row of a wrong shape is refused for it{f', not {missed}' if missed else ''}", rc == 1 and not missed and tree() == before)
        nothing = []
        for lines, word in (([], "holds no row"), (["", "   "], "holds no row")):
            rc, p, said = batch(lines)
            nothing.append(rc == 1 and word in said)
        rows.unlink()
        rc, p = dispatch(cfg, ["batch", str(rows)], today=today, as_json=True, quiet=True)
        expect("planted: a batch whose file is empty, holds blank lines alone or does not exist is refused, nothing written",
               all(nothing) and rc == 1 and "rows file not found" in p["problems"][0]["msg"] and tree() == before)
        real_stdin, sys.stdin = sys.stdin, io.StringIO('{"do": "tag", "id": "idea-0001", "changes": "+piped"}\n')
        try:
            rc, p = dispatch(cfg, ["batch", "-"], today=today, as_json=True, quiet=True)
        finally:
            sys.stdin = real_stdin
        expect("`flow batch -` reads its rows from the standard input, a string where an argument takes several", rc == 0 and p["changed"] == ["idea-0001"])

        # an error that is no refusal inside a row, with a record moved to the archive above it
        before = tree()
        real_tag = TRANSITIONS["tag"]

        def broken(*a):
            raise KeyboardInterrupt
        TRANSITIONS["tag"] = broken
        try:
            batch([{"do": "task", "as": "t", "title": "Another", "summary": "s", "body": "b"}, {"do": "make", "task": "@t", "resolution": "Done."},
                   {"do": "rank", "id": "idea-0001", "n": 1}, {"do": "tag", "id": "@t", "changes": "+x"}])
            raised = False
        except KeyboardInterrupt:
            raised = True
        finally:
            TRANSITIONS["tag"] = real_tag
        expect("planted: an interrupt inside a row leaves the tree as it was, and no batch open behind it", raised and tree() == before and _BATCH[0] is None and not _JOURNAL)

        # SIGTERM, what an agent's tool sends at a time limit, and a second signal while the undo runs
        handlers = [signal.getsignal(n) for n in (signal.SIGINT, signal.SIGTERM)]
        real_tag, real_rollback = TRANSITIONS["tag"], rollback

        def killed(*a):
            signal.raise_signal(signal.SIGTERM)
            return real_tag(*a)

        def again():
            signal.raise_signal(signal.SIGTERM)
            signal.raise_signal(signal.SIGINT)
            real_rollback()
        TRANSITIONS["tag"], globals()["rollback"] = killed, again
        try:
            batch([{"do": "idea", "title": "Before the kill", "summary": "s", "body": "b"}, {"do": "tag", "id": "idea-0001", "changes": "+x"}])
            raised = False
        except KeyboardInterrupt:
            raised = True
        finally:
            TRANSITIONS["tag"], globals()["rollback"] = real_tag, real_rollback
        expect("planted: SIGTERM inside a row, and more signals during the undo, leave the tree as it was and the handlers as they stood",
               raised and tree() == before and [signal.getsignal(n) for n in (signal.SIGINT, signal.SIGTERM)] == handlers)

        # a refused run gives each file its own bytes and mode back, and removes a directory it made
        noted = next(cfg.research.rglob("idea-0001*.md"))
        held_text = noted.read_bytes()
        noted.write_bytes(held_text.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        noted.chmod(0o600)
        shutil.rmtree(cfg.research / "goals")
        as_stood = tree(), noted.stat().st_mode
        rc, p, _ = batch([{"do": "note", "id": "idea-0001", "body": "x"}, {"do": "goal", "title": "G", "body": "b"}, {"do": "note", "id": "idea-0099", "body": "x"}])
        expect("planted: a refused run leaves a record's line ends and mode as they were, and no directory it made",
               rc == 1 and [r["row"] for r in p["refused"]] == [3] and (tree(), noted.stat().st_mode) == as_stood and not (cfg.research / "goals").exists())
        noted.chmod(0o644)
        noted.write_bytes(held_text)

        real_lint, before = batch_lint, tree()
        globals()["batch_lint"] = lambda c, wrote: [([rows_[0]], "the linter's own refusal") for rows_ in list(wrote.values())[:1]]
        try:
            rc, p, _ = batch([{"do": "note", "id": "idea-0001", "body": "a"}, {"do": "note", "id": "idea-0099", "body": "x"}])
        finally:
            globals()["batch_lint"] = real_lint
        expect("planted: what the linter reports of the other rows is named in the same run as a refused row",
               rc == 1 and [r["row"] for r in p["refused"]] == [1, 2] and tree() == before)
        rc, p, _ = batch([{"do": "note", "id": "idea-0001", "body": "a\ud800"}, {"do": "note", "id": "idea-0001", "body": "a\0"}])
        expect("planted: a NUL and half a surrogate pair refuse their rows", [("surrogate" in r["msg"]) for r in p["refused"]] == [True, True] and tree() == before)
        rc, p, _ = batch([{"do": "tag", "id": "idea-0001", "changes": "+@home"}])
        expect("planted: a tag's changes take no `@NAME`: the row is the command's to judge", "no row above made" not in str(p["refused"]))
        rc, p, _ = batch([{"do": "finding", "as": "f", "title": "Read by another", "summary": "s", "evidence": "reference:https://example.org/x"},
                          {"do": "crosscheck", "finding": "@f", "by": "@f", "body": "Opened the page."}])
        expect("a crosscheck's `by` is a reader, kept as written", rc == 0 and "@f" in str(load_all(cfg)[p["created"][0]].fm))

        # the lock: held over every row, and waited for
        if os.name != "nt":
            import fcntl
            held, real_note = [], TRANSITIONS["note"]

            def watching(*a):
                fd = os.open(cfg.research, os.O_RDONLY)
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    held.append(False)
                except BlockingIOError:
                    held.append(True)
                finally:
                    os.close(fd)
                return real_note(*a)
            TRANSITIONS["note"] = watching
            try:
                batch([{"do": "note", "id": "idea-0001", "body": "a"}, {"do": "note", "id": "question-0001", "body": "b"}])
            finally:
                TRANSITIONS["note"] = real_note
            rows.write_text('{"do": "note", "id": "idea-0001", "body": "after the wait"}\n', encoding="utf-8")
            with project_lock(cfg, cfg.research, "flow"):
                waiting = subprocess.Popen([sys.executable, __file__, "--root", str(root), "batch", str(rows)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                line = waiting.stderr.readline()
                unwritten = "after the wait" not in load_all(cfg)["idea-0001"].body
            waiting.communicate(timeout=60)
            expect("a batch holds the writers' lock over every row, and waits for a writer that holds it",
                   held == [True, True] and "waiting for it to finish" in line and unwritten and waiting.returncode == 0
                   and "after the wait" in load_all(cfg)["idea-0001"].body)
            for words in (["doctor", "--fix"], ["forms", "--offered", "stated"]):
                with project_lock(cfg, cfg.research, "flow"):
                    waiting = subprocess.Popen([sys.executable, __file__, "--root", str(root), *words], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    line = waiting.stderr.readline()
                waiting.communicate(timeout=60)
                expect(f"flow {' '.join(words)} waits for a writer that holds the lock", "waiting for it to finish" in line)

        if shutil.which("markdownlint"):
            _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
            try:
                before = tree()
                rc, p, said = batch([{"do": "note", "id": "idea-0001", "body": "fine"}, {"do": "note", "id": "idea-0001", "body": "see <b>this</b>"}])
                expect("planted: a violation in a file two rows wrote is reported once, with both rows, the run refused and the tree as it was",
                       rc == 1 and tree() == before and len(p["refused"]) == 1 and "which rows 1, 2 wrote" in p["refused"][0]["msg"] and "MD033" in p["refused"][0]["msg"])
                rc, p, said = batch([{"do": "task", "as": "t", "title": "Lint it", "summary": "s", "body": "b"}, {"do": "make", "task": "@t", "resolution": "Done."},
                                     {"do": "note", "id": "@t", "body": "see <b>this</b>"}])
                archived = next(r.id for r in load_all(cfg).values() if r.type == "task")
                rc2, p2, _ = batch([{"do": "note", "id": archived, "body": "see <b>this</b>"}])
                expect("planted: a violation a later row writes into a record moved to the archive is reported, a record of the run and one that stood before",
                       rc == 1 and "which rows 1, 2, 3 wrote" in p["refused"][0]["msg"] and rc2 == 1 and "MD033" in p2["refused"][0]["msg"] and tree() == before)
            finally:
                _MDLINT_STANDIN[0] = True
        elif os.environ.get("CI"):
            expect("markdownlint is on PATH in CI, where the batch's lint is tested", False)
        else:
            print("  --  the batch's lint not tested: no markdownlint on PATH")

        before = tree()
        toml = root / "flow.toml"
        toml.write_text(re.sub(r'(?m)^release = .*$', 'release = "v999.0.0"', toml.read_text(encoding="utf-8")), encoding="utf-8")
        cfg, before = Config(root), tree()
        rc, p, said = batch([{"do": "note", "id": "idea-0001", "body": "a"}, {"do": "note", "id": "idea-0001", "body": "b"}])
        if kit_ahead(cfg):  # a script that knows no version of its own cannot tell
            expect("planted: a batch on a project a newer release was brought to is refused once, nothing written",
                   rc == 1 and said.count("the project was brought to") == 1 and tree() == before)


def latex_selftest():
    """A LaTeX document beside a Markdown one that says the same: evidence by label, and records named by a comment."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        do_init(root, build_parser().parse_args(["init"]))
        cfg = lambda: Config(root)
        say = lambda argv: dispatched(cfg(), argv, today=today, as_json=True, quiet=True)
        (root / "papers").mkdir()
        md, tex = root / "papers" / "p.md", root / "papers" / "p.tex"
        md.write_text("# Zero\n\n**Theorem 1.** Zero.\n", encoding="utf-8")
        tex.write_bytes(b"\\begin{theorem}\\label{thm:zero} Zero. % \\label{thm:commented}\r\n\\label[lemma]{two words\r\n  here}\r\n\\end{theorem}\r\n"
                        b"\\begin{verbatim}\r\n\\label{thm:verbatim}\r\n\\end{verbatim}\r\ncaf\xe9 100\\% \\label{thm:percent}\r\n")
        rc, out = say(["finding", "Zero", "--summary", "s", "--evidence", "stated:papers/p.tex#thm:zero", "stated:papers/p.md#Theorem 1"])
        f1 = out["created"][0]
        cache = {}
        why = lambda anchor: _resolve_document(cfg(), f"papers/p.tex#{anchor}", cache)
        expect("evidence in a LaTeX document resolves by its label, one with a space over two lines and one after \\% among them",
               rc == 0 and all(why(a) is None for a in ("thm:zero", "two words here", "thm:percent")))
        expect("planted: a commented label and one in a verbatim block are none, and a wrong one is refused naming the nearest",
               why("thm:commented") and why("thm:verbatim") and why("thm:zer") == "papers/p.tex has no \\label{thm:zer}; the nearest is thm:zero")
        expect("planted: a number is refused for a LaTeX document, cite its label",
               all("cite its label" in str(why(a)) for a in ("Theorem 1", "§2")))
        toml = (root / "flow.toml").read_text(encoding="utf-8")
        (root / "flow.toml").write_text(toml.replace("[documents]\n", "[documents]\nglobs = ['papers/*.md', 'papers/*.tex']\n"
                                                     "must = ['^\\*\\*Theorem', '^\\\\begin\\{theorem\\}']\n", 1), encoding="utf-8")
        md.write_text(f"**Theorem 1.** Zero. <!-- {f1} -->\n\n**Theorem 2.** Two.\n<!-- {f1} -->\n\n**Theorem 3.** Bare.\n", encoding="utf-8")
        tex.write_text(f"\\begin{{theorem}} Zero. % {f1}\n\\end{{theorem}}\n\n\\begin{{theorem}} Two. % a note\n%% {f1}\n\\end{{theorem}}\n\n"
                       f"\\begin{{theorem}} Bare.\n\\end{{theorem}}\n% \\begin{{theorem}} % {f1}\n\\iffalse\nx % finding-0099\n\\fi\n", encoding="utf-8")
        parts = say(["parts"])[1]
        got = lambda path: ([(x["line"], x["id"]) for x in parts["parts"] if x["path"] == path], [x["line"] for x in parts["missing"] if x["path"] == path])
        expect("a label is a comment of its own, closing a line or alone under it, and the two formats answer alike; a comment's text is no part's",
               got("papers/p.md") == ([(1, f1), (3, f1)], [6]) and got("papers/p.tex") == ([(1, f1), (4, f1)], [8]) and parts["problems"] == []
               and [x["text"] for x in parts["parts"] if x["path"] == "papers/p.tex"][1] == "\\begin{theorem} Two.")
        tex.write_text(f"a & b \\\\% {f1}\n\nc & d \\\\ % {f1}\n\n50\\% {f1}\n", encoding="utf-8")
        expect("a label closes a table's row, after its \\\\, and an escaped percent sign opens none", [x["line"] for x in say(["parts"])[1]["parts"] if x["path"] == "papers/p.tex"] == [1, 3])
        tex.write_text("\\begin{theorem} Zero. % finding-0099\n\n% " + f1 + "\n", encoding="utf-8")
        expect("planted: a LaTeX label naming no record is D1, one under a blank line D3", sorted(x["code"] for x in say(["check"])[1]["problems"] if x["code"][0] == "D") == ["D1", "D3"])


def section_34():
    # the record of runs: the writer's line at a mint, `flow run`, V26 and `state --check`, against a spool written by hand
    with tempfile.TemporaryDirectory() as tmp:
        root, state = Path(tmp) / "project", Path(tmp) / "state"
        root.mkdir()
        state.mkdir()
        do_init(root, build_parser().parse_args(["init"]))
        held = {k: os.environ.get(k) for k in ("RESEARCH_KIT_STATE", "CLAUDE_CODE_SESSION_ID")}
        os.environ["RESEARCH_KIT_STATE"] = str(state)
        os.environ["CLAUDE_CODE_SESSION_ID"] = session = "sess:one/two-0000"
        try:
            run_cases(root, state, session, Path(tmp))
            across_cases(Path(tmp))
            cost_cases(Path(tmp))
        finally:
            for k, v in held.items():
                os.environ.pop(k, None) if v is None else os.environ.update({k: v})


def cost_cases(tmp):
    """The harness's own agents left out of the pending runs, and `run list --sum` over the record and the spools."""
    today = "2026-09-25"
    root, state = tmp / "costs", tmp / "costs-state"
    root.mkdir()
    state.mkdir()
    do_init(root, build_parser().parse_args(["init"]))
    os.environ["RESEARCH_KIT_STATE"], os.environ["CLAUDE_CODE_SESSION_ID"] = str(state), "s-one"
    cfg, here = Config(root), os.path.realpath(root)
    (root / "papers").mkdir()
    (root / "papers" / "a.md").write_text("# A\n\n**Theorem 1.** Something.\n", encoding="utf-8")
    runs = cfg.runs / "2026-09.jsonl"

    def say(argv, ok=True):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc, p = dispatch(cfg, minted(argv), today=today, as_json=False, quiet=False)
        if (rc == 0) != ok:
            expect(" ".join(argv[:4]) + (" runs" if ok else " refused"), False)
            print("      ", (out.getvalue() + err.getvalue()).strip()[-400:])
        return out.getvalue() + err.getvalue(), p

    def stop(agent, cost=None, at="10:00", sid="s-one", model="m-a", kind="general-purpose", **more):
        tokens = dict(zip(("input", "cache_write", "cache_read", "output"), cost)) if cost else None
        return {"event": "stop", "time": f"2026-09-25T{at}:00Z", "session": sid, "root": here, "agent": agent, "agent_type": kind, "model": model, "effort": "low",
                "harness": "claude-code", "harness_version": "2.1.358", "tokens": tokens, "duration_ms": 60000 if cost else None, "transcript": True, **more}

    def spool(sid, *lines):
        (state / f"{sid}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")

    sent = lambda agent: {"event": "dispatch", "time": "2026-09-25T09:00:00Z", "session": "s-one", "root": here, "agent": agent, "subagent_type": None}
    spool("s-one", stop("a1"), stop("a2", kind=None), stop("a3", transcript=False), sent("a4"), stop("a4", kind=None, transcript=False),
          {"event": "self", "session": "s-one", "root": here, "agent": None, "agent_type": "lead"}, stop("a5", kind="lead", transcript=False))
    expect("planted: a stop nobody dispatched, of no type, or of the session's own type with no transcript kept, is the harness's own and not pending",
           [x["agent"] for x in say(["run", "pending"])[1]["pending"]] == ["a1", "a3", "a4"])
    expect("--rest records none of the harness's own", [x["agent"] for x in say(["run", "add", "--rest", "--role", "other"])[1]["runs"]] == ["a1", "a3", "a4"])
    expect("the harness's own agent is recorded where it is named", [x["agent"] for x in say(["run", "add", "a2", "--role", "other"])[1]["runs"]] == ["a2"])
    said, p = say(["run", "list", "--sum"])
    expect("--sum over runs of no stated tokens sums nothing and says how many", said == "4 run(s) state no tokens and are not in the sum\n" and p["total"] is None and p["sums"] == [])
    runs.unlink()

    spool("s-one", stop("b1", (1, 20, 300, 4000), at="08:00"), stop("b2", (2, 0, 0, 5), at="09:30", model="m-b"),
          {"event": "self", "time": "2026-09-25T09:31:00Z", "session": "s-one", "root": here, "agent": "b1", "model": "m-a", "effort": "low"})
    spool("s-two", stop("c1", (10, 0, 0, 10), at="09:45", sid="s-two"))
    say(["finding", "One", "--evidence", "stated:papers/a.md#Theorem 1"])
    say(["finding", "Two", "--evidence", "stated:papers/a.md#Theorem 1"])
    say(["run", "add", "b1", "--role", "prover"])
    say(["run", "add", "--role", "other"])
    held = json.loads(runs.read_text(encoding="utf-8").splitlines()[2])
    expect("run add writes the tokens, the duration and the end the stop line states",
           (held["tokens"], held["duration_ms"], held["ended"]) == ({"input": 1, "cache_write": 20, "cache_read": 300, "output": 4000}, 60000, "2026-09-25T08:00:00Z"))
    of = lambda p: [(x["role"], x["model"], x["runs"], x["input"], x["output"]) for x in p["sums"]]
    said, p = say(["run", "list", "--sum"])
    expect("--sum counts a subagent once however many findings it minted, the session's own line not at all, and the pending runs of every session of the project",
           of(p) == [("pending", "m-a", 1, 10, 10), ("pending", "m-b", 1, 2, 5), ("prover", "m-a", 1, 1, 4000)] and p["unstated"] == 0
           and p["total"] | {"runs": 3, "input": 13, "cache_write": 20, "cache_read": 300, "output": 4015, "duration_ms": 180000} == p["total"])
    expect("--sum prints a row for each role and model and the total",
           [x.split() for x in said.splitlines()][1:] == [["pending", "m-a", "1", "10", "0", "0", "10", "1"], ["pending", "m-b", "1", "2", "0", "0", "5", "1"],
                                                          ["prover", "m-a", "1", "1", "20", "300", "4,000", "1"], ["total", "3", "13", "20", "300", "4,015", "3"]])
    expect("--sum --since a time takes the runs that ended at it or after it", of(say(["run", "list", "--sum", "--since", "2026-09-25T09:30Z"])[1])
           == [("pending", "m-a", 1, 10, 10), ("pending", "m-b", 1, 2, 5)] and of(say(["run", "list", "--sum", "--since", "2026-09-25T09:30:01Z"])[1]) == [("pending", "m-a", 1, 10, 10)])
    expect("--sum takes --role and --session", of(say(["run", "list", "--sum", "--role", "prover"])[1]) == [("prover", "m-a", 1, 1, 4000)]
           and of(say(["run", "list", "--sum", "--session", "s-two"])[1]) == [("pending", "m-a", 1, 10, 10)])
    spool("s-one", stop("b1", (1, 20, 300, 4000), at="08:00"), stop("b1", (3, 20, 300, 6000), at="09:50"))
    expect("an agent continued after its line was written is summed at what its spool states now, and by its new end",
           of(say(["run", "list", "--sum", "--role", "prover", "--since", "2026-09-25T09:00Z"])[1]) == [("prover", "m-a", 1, 3, 6000)])
    spool("s-one", stop("b1", (1, 0, 0, 1)), {**stop("far", (9, 9, 9, 9)), "root": here + "-other"}, {k: v for k, v in stop("bare", (5, 0, 0, 5)).items() if k != "root"},
          {"event": "self", "session": "s-one", "root": here, "agent": "w1", "model": "m-w", "effort": "low"})
    expect("planted: an agent of another project in this session's spool is not summed, named or not, and one whose line names none is",
           all(of(say(["run", "list", "--sum", *x])[1])[0] == ("pending", "m-a", n, i, i) for x, n, i in (([], 2, 15), (["--session", "s-one"], 1, 5))))
    say(["run", "add", "b1", "--role", "prover"])
    say(["finding", "Three", "--evidence", "stated:papers/a.md#Theorem 1"])
    say(["run", "add", "w1", "--role", "other"])
    say(["finding", "Four", "--evidence", "stated:papers/a.md#Theorem 1"])
    spool("s-one", stop("w1", (7, 0, 0, 7), model="m-w"))
    expect("a subagent with writer lines on both sides of its own is summed once, under its own role and the model its stop states", of(say(["run", "list", "--sum", "--session", "s-one"])[1])[0] == ("other", "m-w", 1, 7, 7))
    noon = "2026-09-24T23:30:00Z"
    local = dt.datetime.fromisoformat(noon).astimezone().date()
    spool("s-two", {**stop("night", (2, 0, 0, 2), sid="s-two"), "time": noon})
    by_day = lambda day: [x["runs"] for x in say(["run", "list", "--sum", "--session", "s-two", "--since", day.isoformat()])[1]["sums"]]
    was = (by_day(local), by_day(local + dt.timedelta(days=1)))
    say(["run", "add", "night", "--role", "other", "--session", "s-two"])
    expect("--sum holds a day against the local day a run ended, before it is recorded and after", was == (by_day(local), by_day(local + dt.timedelta(days=1))) == ([1], []))
    (state / "s-one.jsonl").unlink()
    expect("with the spool gone the recorded cost is summed", of(say(["run", "list", "--sum", "--role", "prover"])[1]) == [("prover", "m-a", 1, 1, 1)])
    old = {k: v for k, v in held.items() if k != "ended"} | {"agent": "old", "tokens": 1200}
    with open(runs, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(old) + "\n")
    say(["index"])
    expect("a line from before the end was kept passes the check, and its one number, a last request's size, is no cost",
           not [x for x in say(["check"])[1]["problems"] if x["code"] == "V26"] and say(["run", "list", "--sum", "--role", "prover"])[1]["unstated"] == 1)


def across_cases(tmp):
    """A run dispatched in one session and landed in another: `run pending --all` and `run add` over the spools of one project."""
    today = "2026-09-25"
    root, state, elsewhere = tmp / "across", tmp / "across-state", tmp / "another-project"
    for d in (root, state, elsewhere):
        d.mkdir()
    do_init(root, build_parser().parse_args(["init"]))
    os.environ["RESEARCH_KIT_STATE"] = str(state)
    cfg = Config(root)
    (root / "papers").mkdir()
    (root / "papers" / "a.md").write_text("# A\n\n**Theorem 1.** Something.\n", encoding="utf-8")
    runs = cfg.runs / "2026-09.jsonl"
    record = lambda: [json.loads(x) for x in runs.read_text(encoding="utf-8").splitlines()] if runs.is_file() else []
    here = os.path.realpath(root)
    named = root
    if os.name == "posix":  # a root written as a linked path is compared by real path
        named = tmp / "across-link"
        named.symlink_to(root)

    def say(argv, ok=True, session="s-bbbb"):
        os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        if session:
            os.environ["CLAUDE_CODE_SESSION_ID"] = session
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc, p = dispatch(cfg, minted(argv), today=today, as_json=False, quiet=False)
        if (rc == 0) != ok:
            expect(" ".join(argv[:4]) + (" runs" if ok else " refused"), False)
            print("      ", (out.getvalue() + err.getvalue()).strip()[-400:])
        return out.getvalue() + err.getvalue(), p

    def line(event, sid, agent, root_=here, model="m-sub", effort="low", at="10:00", **more):
        x = {"event": event, "time": f"2026-09-25T{at}:00Z", "session": sid, "root": root_, "agent": agent, "model": model, "effort": effort,
             "harness": "claude-code", "harness_version": "2.1.358", **({"agent_type": "general-purpose"} if event == "stop" else {}), **more}
        return x if root_ else {k: v for k, v in x.items() if k != "root"}

    def sent(sid, agent, root_=here):
        return {"event": "dispatch", "time": "2026-09-25T09:59:00Z", "session": sid, "root": root_, "agent": agent, "subagent_type": "prover",
                "dispatcher": {"agent": None, "model": "m-root", "effort": "high"}, "description": "Prove it", "named": {"model": "sonnet", "effort": "low"},
                "resolved_model": "m-resolved", "duration_ms": 3400}

    def spool(sid, *lines):
        (state / f"{sid}.jsonl").write_text("{torn\n" + "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines), encoding="utf-8")

    a1, a2, a3, b1 = "aaa111111111", "aaa222222222", "ccc333333333", "bbb111111111"
    far, far2, old = "fff111111111", "aaa999999999", "ddd111111111"
    task = say(["task", "Prove it"])[1]["created"][0]
    spool("s-aaaa", sent("s-aaaa", a1, str(named)), line("stop", "s-aaaa", a1, str(named), agent_type="prover"), line("stop", "s-aaaa", a2, str(named), at="10:05"),
          sent("s-aaaa", a3, str(named)))
    spool("s-far", sent("s-far", far, os.path.realpath(elsewhere)), line("stop", "s-far", far, os.path.realpath(elsewhere)),
          line("stop", "s-far", far2, os.path.realpath(elsewhere)))
    spool("s-old", line("stop", "s-old", old, None))
    spool("s-torn", "{", "[1]", '{"event": "stop", "root": 3}')
    spool("s-bbbb", line("self", "s-bbbb", None), line("stop", "s-bbbb", b1, at="11:00"))
    (state / "gone.jsonl").mkdir()  # listed and not readable, as a file removed between the listing and the read

    said, p = say(["run", "pending"])
    expect("run pending lists this session's runs alone, each row with its session",
           [(x["agent"], x["session"]) for x in p["pending"]] == [(b1, "s-bbbb")] and "recorded" not in p["pending"][0] and "session s-" not in said)
    said, p = say(["run", "pending", "--all"])
    expect("run pending --all adds the project's other sessions, a linked root among them, this session once and no other project's",
           [(x["agent"], x["session"], x["recorded"]) for x in p["pending"]] == [(b1, "s-bbbb", False), (a1, "s-aaaa", False), (a2, "s-aaaa", False)]
           and f"{a1}  prover  ran m-sub at low  named sonnet, low  \"Prove it\"  session s-aaaa" in said and "far" not in said + json.dumps(p) and old not in said)
    expect("--all with --session is refused", "takes no --session" in say(["run", "pending", "--all", "--session", "s-aaaa"], ok=False)[0])
    expect("a spool that names no root is found by --session", [x["agent"] for x in say(["run", "pending", "--session", "s-old"])[1]["pending"]] == [old])
    for given in (far, "fff", old):
        said = say(["run", "add", given, "--role", "other"], ok=False)[0]
        expect(f"planted: another project's agent and one of a spool with no root are not found ({given[:3]})",
               "none of the project's other sessions" in said and "s-far" not in said and far2 not in said and (given == far or far not in said) and not record())
    said = say(["run", "add", "aaa", "--role", "other"], ok=False)[0]
    expect("planted: a prefix of several agents of other sessions is refused, each with its session, another project's not named",
           all(f"{x} (session s-aaaa)" in said for x in (a1, a2)) and far2 not in said and "s-far" not in said and not record())

    say(["run", "add", "aaa1", "--role", "prover", "--for", task])
    expect("run add finds the agent in another session's spool, and its line carries that session and that spool's statement",
           record()[-1] == {"date": today, "session": "s-aaaa", "agent": a1, "role": "prover", "harness": "claude-code", "harness_version": "2.1.358",
                            "model": "m-sub", "effort": "low", "source": "harness", "named": {"model": "sonnet", "effort": "low"},
                            "dispatcher": {"agent": None, "model": "m-root", "effort": "high"}, "tokens": None, "duration_ms": 3400, "ended": "2026-09-25T10:00:00Z",
                            "for": [task], "produced": [], "outcome": None, "verdicts": []})
    say(["run", "add", a3, "--role", "prover", "--for", task])
    expect("a prover still out is recorded from its dispatch", (record()[-1]["session"], record()[-1]["model"], record()[-1]["effort"]) == ("s-aaaa", "m-resolved", None))
    spool("s-ccc", line("self", "s-ccc", None))
    say(["run", "add", "--role", "other", "--outcome", "done"], session="s-ccc")
    say(["run", "add", "--elsewhere", "--role", "prover", "--for", task])
    say(["run", "add", a2, "--role", "other"])
    said, p = say(["run", "pending", "--all"])
    expect("--all lists after the pending runs the recorded ones with no outcome, of a role that lists outcomes alone and of a line that can be replaced",
           [(x["agent"], x["recorded"]) for x in p["pending"]] == [(b1, False), (a1, True), (a3, True)]
           and f"{a1}  recorded prover for {task}, no outcome  ran m-sub at low  session s-aaaa" in said
           and (p["pending"][1]["role"], p["pending"][1]["for"], p["pending"][1]["session"]) == ("prover", [task], "s-aaaa"))
    expect("with no session id the recorded run is still listed", [x["agent"] for x in say(["run", "pending", "--all"], session=None)[1]["pending"]] == [b1, a1, a3])

    was = record()[-1]
    first = next(x for x in record() if x["agent"] == a1)
    (state / "s-aaaa.jsonl").unlink()
    refused = say(["run", "add", a1, "--role", "prover", "--outcome", "landed", "--model", "m-other"], ok=False)[0]
    expect("--model is refused where the earlier line holds the harness's statement", "it stated m-sub at low" in refused and record()[-1] == was)
    say(["run", "add", a1, "--role", "prover", "--for", task, "--outcome", "landed"], session=None)
    kept = ("session", "agent", "model", "effort", "source", "harness", "harness_version", "named", "dispatcher", "tokens", "duration_ms", "ended")
    expect("with the spool gone, and no session id, the recorded line is found and what it held of the run is carried whole",
           all(record()[-1][k] == first[k] for k in kept) and record()[-1]["outcome"] == "landed")
    expect("the line with an outcome replaces the earlier one, which --all then lists no more",
           [x["agent"] for x in say(["run", "pending", "--all"])[1]["pending"]] == [b1, a3])
    say(["run", "add", "--elsewhere", "--role", "other"])
    expect("a line with a null session is never matched by agent", "is no agent of the session's spool" in say(["run", "add", "null", "--role", "other"], ok=False, session=None)[0])
    for sid in ("s-ddd", "s-eee"):
        spool(sid, line("stop", sid, "eee555555555"))
    said = say(["run", "add", "eee555555555", "--role", "other"], ok=False)[0]
    expect("planted: one id in two sessions is refused, both named", "(session s-ddd)" in said and "(session s-eee)" in said)
    say(["run", "add", "eee555555555", "--role", "other", "--session", "s-ddd"])
    expect("--session ID names one of them", record()[-1]["session"] == "s-ddd")
    expect("--rest stays this session's alone", [x["agent"] for x in say(["run", "add", "--rest", "--role", "other"])[1]["runs"]] == [b1])

    # one session working in two projects, and a subagent in a git worktree of this one
    there, tree = os.path.realpath(elsewhere), str(tmp / "across-worktree")
    ours, theirs, wt = "ab1111111111", "ab2222222222", "ab3333333333"
    spool("s-mix", sent("s-mix", ours), line("stop", "s-mix", ours), sent("s-mix", theirs, there), line("stop", "s-mix", theirs, there),
          line("self", "s-mix", theirs), sent("s-mix", wt), line("stop", "s-mix", wt, tree))
    said, p = say(["run", "pending", "--all"])
    expect("of a session that works in two projects, --all lists the agents of this one alone, a worktree's by its dispatch",
           [x["agent"] for x in p["pending"] if x["session"] == "s-mix"] == [ours, wt] and theirs not in said + json.dumps(p))
    for given in (theirs, "ab2"):
        said = say(["run", "add", given, "--role", "other"], ok=False)[0]
        expect(f"planted: the other project's agent of such a session is not matched ({len(given)})",
               "none of the project's other sessions" in said and (given == theirs or theirs not in said))
    said = say(["run", "add", "ab", "--role", "other"], ok=False)[0]
    expect("planted: nor named among the agents a prefix fits", ours in said and wt in said and theirs not in said)
    say(["run", "add", wt, "--role", "other"])
    expect("a subagent whose stop names a worktree is matched", (record()[-1]["agent"], record()[-1]["session"]) == (wt, "s-mix"))

    # this session's agent that only `self` lines name: a second add writes what the spool states, as before
    selfish = "5e1f11111111"
    spool("s-bbbb", line("self", "s-bbbb", selfish))
    say(["run", "add", selfish, "--role", "other", "--model", "m-said"])
    say(["run", "add", selfish, "--role", "other"])
    expect("within one session a spool that names the agent decides its line, not the earlier one",
           (record()[-1]["agent"], record()[-1]["model"], record()[-1]["source"]) == (selfish, None, "none"))

    # the record alone, its spool gone: the line carried from, and the session `--session` names
    worded = "c0de11111111"
    spool("s-gone", line("stop", "s-gone", worded, model=None, effort=None))
    say(["run", "add", worded, "--role", "other", "--model", "m-first"])
    (state / "s-gone.jsonl").unlink()
    say(["run", "add", worded, "--role", "other", "--model", "m-second"])
    expect("--model is taken where the earlier line's words are the session's, not the harness's",
           (record()[-1]["model"], record()[-1]["source"], record()[-1]["session"]) == ("m-second", "session", "s-gone"))
    with runs.open("a", encoding="utf-8") as f:
        f.write(json.dumps({**record()[-1], "role": "writer", "model": "m-writer"}) + "\n")
    say(["run", "add", worded, "--role", "other"])
    expect("the line carried from is the run's own, not a writer's written after it", record()[-1]["model"] == "m-second")
    before = record()
    said = say(["run", "add", worded, "--role", "other", "--session", "s-ddd"], ok=False)[0]
    expect("planted: --session ID looks in that session's lines of the record alone", "no agent of the session's spool" in said and record() == before)


def run_cases(root, state, session, tmp):
    today = "2026-09-25"
    cfg = Config(root)
    (root / "papers").mkdir()
    (root / "papers" / "a.md").write_text("# A\n\n**Theorem 1.** Something.\n", encoding="utf-8")
    runs = cfg.runs / "2026-09.jsonl"
    spool = state / "sess_one_two-0000.jsonl"
    record = lambda: [json.loads(x) for x in runs.read_text(encoding="utf-8").splitlines()] if runs.is_file() else []

    def say(argv, ok=True, c=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc, p = dispatch(c or cfg, minted(argv), today=today, as_json=False, quiet=False)
        if (rc == 0) != ok:
            expect(" ".join(argv[:4]) + (" runs" if ok else " refused"), False)
            print("      ", (out.getvalue() + err.getvalue()).strip()[-400:])
        return out.getvalue() + err.getvalue(), p

    def stated(event, agent=None, model="m-root", effort="high", at="10:00", **more):
        return {"event": event, "time": f"2026-09-25T{at}:00Z", "session": session, "agent": agent, "model": model, "effort": effort,
                "harness": "claude-code", "harness_version": "2.1.358", **more}

    def sent(agent, model, effort, description="Prove the lemma"):
        return {"event": "dispatch", "time": "2026-09-25T10:01:00Z", "session": session, "agent": agent, "subagent_type": "prover",
                "dispatcher": {"agent": None, "model": "m-root", "effort": "high"}, "description": description,
                "named": {"model": model, "effort": effort}, "resolved_model": "m-sub", "duration_ms": 3400, "background": False}

    write = lambda *lines: spool.write_text("".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines), encoding="utf-8")

    expect("flow init binds the record of runs under the records directory, and no run directory stands before a line is written",
           cfg.runs == root / "records" / "runs" and not cfg.runs.exists())
    mint = ["finding", "The first", "--evidence", "stated:papers/a.md#Theorem 1"]
    said, p = say(mint)
    first = p["created"][0]
    expect("a mint with no spool writes the writer's line with nulls and `source` none, the session kept",
           record() == [{"date": today, "session": session, "agent": None, "role": "writer", "harness": None, "harness_version": None,
                         "model": None, "effort": None, "source": "none", "named": None, "dispatcher": None, "tokens": None,
                         "duration_ms": None, "ended": None, "for": [], "produced": [first], "outcome": None, "verdicts": []}]
           and tuple(record()[0]) == RUN_KEYS and "run recorded: writer session\n" in said)
    write("{torn", {"event": "unknown"}, stated("self", model="m-old", effort="low", at="09:00"), stated("self", model="m-root", effort="high"))
    said, p = say(["finding", "The second", "--evidence", "stated:papers/a.md#Theorem 1"])
    second = p["created"][0]
    expect("a mint with a spool writes the writer's line with the newest self line's model and effort, a torn line skipped",
           record()[-1] | {"harness_version": "2.1.358", "model": "m-root", "effort": "high", "source": "harness", "produced": [second]} == record()[-1]
           and "run recorded: writer session m-root at high" in said and said.index("created ") < said.index("run recorded") and p["runs"] == record()[-1:])
    was = runs.read_bytes()
    say(["finding", "Refused", "--evidence", "stated:papers/gone.md#Theorem 1"], ok=False)
    say(["finding", "Refused", "--evidence", "stated:papers/a.md#Theorem 1", "--answers", "question-0099"], ok=False)
    rows = tmp / "rows.jsonl"
    row = lambda title, **more: {"do": "finding", "title": title, "summary": "s", "evidence": "stated:papers/a.md#Theorem 1", **more}
    batch = lambda *lines: (rows.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8"), say(["batch", str(rows)], ok=len(lines) < 3))[1]
    batch(row("Batch one"), row("Batch two"), {"do": "make", "task": "task-0099", "resolution": "no"})
    expect("a refused mint writes no line, and a batch of two findings with a third row refused writes none", runs.read_bytes() == was)
    month = runs.read_bytes()
    runs.unlink()
    cfg.runs.rmdir()
    batch(row("Batch one"), row("Batch two"), {"do": "make", "task": "task-0099", "resolution": "no"})
    expect("a refused batch removes the file and the directory it made", not cfg.runs.exists())
    cfg.runs.mkdir()
    runs.write_bytes(month)
    said, p = batch(row("Batch one", **{"as": "f"}), {"do": "note", "id": "@f", "body": "Noted."})
    third = p["created"][0]
    expect("a finding of a batch known as @NAME has its real id in `produced`, and its line is among the row's",
           record()[-1]["produced"] == [third] and "row 1: run recorded: writer" in said)
    # an undo takes out its own bytes and no other's
    runs.write_bytes(b'{"torn')
    _JOURNAL.clear()
    append_runs(cfg, today, [{"own": 1}])
    with open(runs, "ab") as fh:
        fh.write(b'{"other": 2}\n')
    rollback()
    expect("an append goes on a line of its own after a torn one, and its undo keeps what was appended after it",
           runs.read_bytes() == b'{"torn{"other": 2}\n')
    runs.unlink()
    cfg.runs.rmdir()
    _JOURNAL.clear()
    append_runs(cfg, today, [{"own": 1}])
    with open(runs, "ab") as fh:
        fh.write(b'{"other": 2}\n')
    rollback()
    expect("a file the command made stays where another line came into it", runs.read_bytes() == b'{"other": 2}\n')
    runs.write_bytes(month)

    # pending and add
    task = say(["task", "Prove it"])[1]["created"][0]
    a1, a2, a3 = "abc111111111", "abc222222222", "def333333333"
    write(stated("self"), stated("stop", a1, "m-sub", "low", agent_type="prover"), sent(a1, "sonnet", "low", 'Prove "it"\nnow'),
          stated("stop", a2, "m-sub", "medium", agent_type="reader"), sent(a2, None, None),
          {"event": "stop", "time": "2026-09-25T10:02:00Z", "session": session, "agent": a3, "agent_type": "Explore", "model": None,
           "effort": None, "harness": None, "harness_version": None},
          stated("self", a1, "m-sub", "low", agent_type="prover"), stated("self", model="m-new", effort="high", at="11:30"),
          stated("self", model="m-new", effort="high", at="11:40"))
    said, p = say(["run", "pending"])
    expect("run pending lists the stopped agents, oldest first, with what each ran on and what its dispatch named",
           [x["agent"] for x in p["pending"]] == [a1, a2, a3]
           and f'{a1}  prover  ran m-sub at low  named sonnet, low  "Prove \\"it\\"\\nnow"' in said
           and f"{a2}  reader  ran m-sub at medium  nothing named" in said and f"{a3}  Explore  ran no model stated  no dispatch seen\n" in said)
    was = runs.read_bytes()

    def refused(argv, why, name):
        said = say(["run", "add", *argv], ok=False)[0]
        expect(f"planted: {name}", why in said and runs.read_bytes() == was)
        if why not in said:
            print("      ", said.strip())

    refused(["def", "--role", "judge"], "no role of the kit's", "a role neither the kit's nor bound is refused")
    refused(["zzz", "--role", "other"], "no agent of the session's spool, which holds", "an agent the spool does not hold is refused, the agents listed")
    refused(["abc", "--role", "other"], f"several agents: {a1} (session {session}), {a2} (session {session})", "a prefix of two agents is refused, the candidates listed")
    refused(["def", "abc", "--role", "other"], "several agents", "several agents with one bad write nothing")
    refused(["def", "--role", "other", "--for", "task-0099"], "--for task-0099: no record", "an id of --for that is no record")
    refused(["def", "--role", "other", "--produced", "nope"], "--produced nope: no record", "an id of --produced that is no record")
    refused(["def", "--role", "second-reader", "--verdict", "finding-0099:supported"], "no record has that id", "an id of --verdict that is no record")
    refused(["def", "--role", "second-reader", "--verdict", f"{task}:supported"], "a verdict is on a finding", "a verdict on a task")
    refused(["def", "--role", "prover", "--outcome", "matched"], "carries one of landed", "an outcome outside the role's")
    refused(["def", "--role", "writer", "--outcome", "landed"], "carries none", "an outcome for the writer")
    refused(["def", "--role", "other", "--outcome", "Two Words"], "one lowercase word", "an outcome of `other` that is no word")
    refused(["def", "--role", "other", "--outcome", "done\n"], "one lowercase word", "an outcome of `other` that ends in a line break")
    refused(["def", "--role", "second-reader", "--verdict", f"{first}:fine"], "is no verdict", "a verdict's word outside the four")
    refused(["def", "--role", "second-reader", "--verdict", f"{first}:supported:kept"], "not ID:WORD", "a verdict of another shape")
    refused(["def", "--role", "second-reader", "--verdict", f"{first}:supported", f"{first}:overstated"], "twice", "a finding with two verdicts")
    refused(["def", "--role", "prover", "--verdict", f"{first}:supported"], "takes none", "--verdict with a role that carries an outcome")
    refused(["def", "--role", "second-reader", "--outcome", "matched"], "carries no outcome", "--outcome with a second reader")
    refused(["def", "--role", "second-reader"], "takes `--verdict", "a second reader's line with no verdict")
    refused(["abc1", "--role", "other", "--model", "m"], "it stated m-sub at low", "--model is refused where the harness stated one")
    refused(["def", "abc1", "--role", "other", "--effort", "max"], "it stated m-sub at low", "--effort for two agents, one stated, writes none")
    refused(["abc1", "--role", "other", "--harness", "codex"], "it stated claude-code", "--harness is refused where the harness stated one")
    refused(["abc1", "--role", "other", "--rest"], "not both", "AGENT with --rest")

    said, p = say(["run", "add", "abc1", "--role", "prover", "--for", task, "--produced", first, "--outcome", "walled"])
    expect("run add by a prefix writes the facts of the stop line and the dispatch line",
           record()[-1] == {"date": today, "session": session, "agent": a1, "role": "prover", "harness": "claude-code", "harness_version": "2.1.358",
                            "model": "m-sub", "effort": "low", "source": "harness", "named": {"model": "sonnet", "effort": "low"},
                            "dispatcher": {"agent": None, "model": "m-root", "effort": "high"}, "tokens": None, "duration_ms": 3400, "ended": "2026-09-25T10:00:00Z",
                            "for": [task], "produced": [first], "outcome": "walled", "verdicts": []}
           and f"run recorded: prover abc11111 m-sub at low (named sonnet, low) for {task}: walled\n" == said)
    expect("run pending no longer lists what the record holds", [x["agent"] for x in say(["run", "pending"])[1]["pending"]] == [a2, a3])
    say(["run", "add", a3, "--role", "other", "--model", "m-x", "--effort", "max", "--harness", "codex"])
    expect("--model is taken where the harness stated none, and the line's source is then session",
           record()[-1] | {"model": "m-x", "effort": "max", "source": "session", "harness": "codex", "named": None, "dispatcher": None} == record()[-1])
    say(["run", "add", a2, "--role", "second-reader", "--verdict", f"{first}:supported", f"{second}:overstated:changed"])
    say(["run", "add", a1, "--role", "prover", "--for", task, "--outcome", "landed"])
    say(["run", "add", "--role", "cold-reader", "--outcome", "matched"])
    expect("with no AGENT the line is the session's own, by its newest self line with no agent",
           record()[-1] | {"agent": None, "model": "m-new", "effort": "high", "source": "harness", "named": None} == record()[-1])
    said, p = say(["run", "list", "--session", session])
    got = [(x["role"], x["outcome"]) for x in p["runs"] if x["agent"] == a1]
    expect("a second line for one run replaces the first in the list, and the session's own lines each stand",
           got == [("prover", "landed")] and sum(x["agent"] is None for x in p["runs"]) == 3
           and "abc22222  m-sub at medium  nothing named  1 supported, 1 overstated (1 changed)" in said)
    ends = [(x["agent"], x["role"]) for x in p["runs"] if x["agent"] in (a1, a2)]
    expect("a replaced line stands where its newest was written", ends == [(a2, "second-reader"), (a1, "prover")])
    was = runs.read_bytes()
    with open(runs, "ab") as fh:
        fh.write((json.dumps({**next(x for x in record() if x["agent"] == a1), "session": "another"}) + "\n").encode())
    expect("the same agent's id in two sessions is two runs",
           [x["session"] for x in say(["run", "list"])[1]["runs"] if x["agent"] == a1] == [session, "another"])
    runs.write_bytes(was)
    counts = say(["run", "list", "--count"])[1]["counts"]
    of = lambda role, word: [(x["count"], x["changed"]) for x in counts if x["role"] == role and x["outcome"] == word]
    expect("--count reads the newest line of a run, a second reader's once a verdict, `changed` apart",
           of("prover", "landed") == [(1, 0)] and not of("prover", "walled") and of("second-reader", "overstated") == [(1, 1)]
           and of("second-reader", "supported") == [(1, 0)] and of("writer", "-") != [])
    expect("run list takes --role and --since", len(say(["run", "list", "--role", "prover"])[1]["runs"]) == 1
           and say(["run", "list", "--since", "2026-09-26"])[0] == "no run is recorded\n"
           and "is no day" in say(["run", "list", "--since", "soon"], ok=False)[0])
    refused_time = [say(["run", "list", "--since", x], ok=False)[0] for x in ("2026-09-25T25:00Z", "2026-09-25T10:00", "2026-09-31T10:00Z")]
    expect("planted: --since takes no time out of range, with no Z or of no day", all("no UTC time" in x for x in refused_time))
    line = say(["run", "line"])[0]
    expect("run line gives the session's own models in order, a change a clause, a repeat and a subagent's none",
           line == f"Session sess:one: m-root at high, then m-new at high from 11:30Z (claude-code 2.1.358); 3 subagent runs recorded, 0 pending; "
                   f"research {cfg.script_version}.\n")
    expect("--rest with nothing pending writes nothing", say(["run", "add", "--rest", "--role", "other"])[0] == "no run is pending\n")

    # a subagent that mints, a run outside the session, a subagent that has not stopped
    kept, m1 = (runs.read_bytes(), spool.read_bytes()), "eee666666666"
    with open(spool, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(stated("self", m1, "m-sub", "low")) + "\n")
    minted_two = [say(["finding", t, "--evidence", "stated:papers/a.md#Theorem 1"])[1]["created"][0] for t in ("Its first", "Its second")]
    say(["run", "add", m1, "--role", "prover", "--outcome", "landed"])
    mine = [(x["role"], x["produced"]) for x in say(["run", "list"])[1]["runs"] if x["agent"] == m1]
    expect("a subagent's writer lines each stand, a finding each, and its line under another role beside them",
           mine == [("writer", minted_two[:1]), ("writer", minted_two[1:]), ("prover", [])])
    expect("run line counts a subagent once however many lines it has", "; 4 subagent runs recorded, 0 pending;" in say(["run", "line"])[0])
    said, p = say(["run", "add", "--elsewhere", "--role", "prover", "--for", task, "--outcome", "landed", "--model", "m-far", "--effort", "max"])
    expect("--elsewhere records a run outside the session, by the command's own words and none of the spool's",
           p["runs"][0] | {"session": None, "agent": None, "model": "m-far", "effort": "max", "source": "session", "harness": None} == p["runs"][0])
    expect("--elsewhere with no --model states nothing",
           [(x["model"], x["source"]) for x in say(["run", "add", "--elsewhere", "--role", "prover"])[1]["runs"]] == [(None, "none")])
    was = runs.read_bytes()
    for more in ([a1], ["--rest"], ["--session", "x"]):
        refused(["--elsewhere", "--role", "prover", *more], "--elsewhere is for a run outside", f"--elsewhere with {more[0]}")
    with open(spool, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(sent("hhh777777777", "sonnet", "low")) + "\n")
    expect("a subagent with no `stop` line is recorded with the model its dispatch resolved and no effort",
           [(x["model"], x["effort"], x["source"]) for x in say(["run", "add", "hhh", "--role", "prover", "--outcome", "withdrawn"])[1]["runs"]] == [("m-sub", None, "harness")])
    runs.write_bytes(kept[0])
    spool.write_bytes(kept[1])

    # with no spool, and no session id
    other = ["--session", "another"]
    expect("with no spool, pending and line say what is not stated",
           say(["run", "pending", *other])[0].startswith("the harness stated nothing for this session")
           and say(["run", "line", *other])[0] == f"Session unknown: the harness stated no model and no effort; research {cfg.script_version}.\n")
    expect("--rest with no spool is refused", "there is none" in say(["run", "add", "--rest", "--role", "other", *other], ok=False)[0])

    # the check
    problems = lambda: [x for x in say(["check"])[1]["problems"] if x["code"] == "V26"]
    say(["index"])
    expect("flow check passes the lines run add wrote", not problems())
    was = runs.read_bytes()
    good = record()[1]
    second_read = next(x for x in record() if x["role"] == "second-reader")
    planted = [("[1]", "is no JSON object"), ("nonsense", "is no JSON object"), ({k: v for k, v in good.items() if k != "for"}, "lacks the key `for`"),
               ({**good, "extra": 1}, "unknown key `extra`"), ({**good, "date": "2026-09-31"}, "is no day"),
               ({**good, "date": "2026-09-26"}, "in the future"), ({**good, "date": "2026-08-01"}, "another month"), ({**good, "date": "2025-09-25"}, "another month"),
               ({**good, "role": "judge"}, "no role of the kit's"), ({**good, "for": ["task-0099"]}, "no record carries the id 'task-0099'"),
               ({**good, "produced": ["finding-0099"]}, "no record carries"),
               ({**second_read, "verdicts": [{"id": "finding-0099", "verdict": "supported", "changed": False}]}, "no record carries"),
               ({**good, "outcome": "landed"}, "no outcome of the role writer"),
               ({**second_read, "verdicts": [{"id": first, "verdict": "fine", "changed": False}]}, "is no verdict"),
               ({**second_read, "verdicts": []}, "holds no verdict"), ({**good, "source": "guess"}, "`source` 'guess'"),
               ({**good, "source": "none", "model": "m"}, "states a model or an effort"), ({**good, "for": "x"}, "under `for`"),
               ({**good, "tokens": {"input": 1, "output": 2}}, "under `tokens`"),
               ({**good, "tokens": {"input": 1, "cache_write": 2, "cache_read": 3, "output": "4"}}, "under `tokens`"), ({**good, "ended": "10:00"}, "under `ended`"),
               ({**good, "ended": "2026-13-99T99:99:99Z"}, "under `ended`")]
    with open(runs, "ab") as fh:
        fh.write("".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x, _ in planted).encode())
    n = was.count(b"\n")
    found = [x for x in say(["check"], ok=False)[1]["problems"] if x["code"] == "V26"]
    expect("planted: V26 fails each line of the record that is wrong, one problem a line, by file and line",
           len(found) == len(planted) and all(why in x["msg"] and x["path"] == f"records/runs/2026-09.jsonl:{n + i + 1}"
                                              for i, ((_, why), x) in enumerate(zip(planted, found))))
    if len(found) != len(planted):
        print("      ", [x["msg"] for x in found])
    expect("run list leaves out the lines that do not read and says how many", "do not read and are left out" in say(["run", "list"])[0])
    runs.write_bytes(was)
    say(["remove", second, "--reason", "found false"])
    expect("a removed record is a record still", not [x for x in say(["check"])[1]["problems"] if x["code"] == "V26"])

    # the freeze's check, the views of the files
    pending = f"1 subagent(s) of this session have no line in the record of runs: `flow run pending` lists them"
    with open(spool, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(stated("stop", "fff444444444", agent_type="x")) + "\n")
    checked = lambda: dispatch(cfg, ["state", "--check"], today=today, as_json=True, quiet=True)[1]
    fails = lambda: [x["msg"] for x in checked()["problems"] if "record of runs" in x["msg"]]
    expect("state --check fails with one pending run", len(fails()) == 1 and fails()[0].startswith(pending))
    say(["run", "add", "--rest", "--role", "other"])
    expect("state --check passes it after run add --rest --role other", fails() == [] and "the record of runs" in checked()["checked"])
    del os.environ["CLAUDE_CODE_SESSION_ID"]
    spool.write_text(json.dumps(stated("stop", "ggg555555555", agent_type="x")) + "\n", encoding="utf-8")
    expect("with no session id state --check decides nothing of the record", fails() == [] and "the record of runs" not in checked()["checked"])
    say(["finding", "Unnamed", "--evidence", "stated:papers/a.md#Theorem 1"])
    expect("a mint with no session id has a null session and `source` none", record()[-1]["session"] is None and record()[-1]["source"] == "none")
    expect("a line of no role of the kit's is taken where a config binds it",
           (cfg.roles.__setitem__("judge", ("yes",)), say(["run", "add", "--role", "judge", "--outcome", "yes"]))[1][0].startswith("run recorded: judge"))
    del cfg.roles["judge"]
    os.environ["CLAUDE_CODE_SESSION_ID"] = session
    expect("flow artifacts names no file of the record", not any("runs/" in x for x in say(["artifacts"])[1]["lines"]))

    # the bindings
    toml = (root / "flow.toml").read_text(encoding="utf-8")
    line = next(x for x in toml.splitlines() if x.startswith("runs = "))
    (root / "afile").write_text("x", encoding="utf-8")
    for bad in ('"/abs/runs"', '"../runs"', '"records/../../runs"', '"afile"', '"afile/runs"', '"."', '""', "3"):
        (root / "flow.toml").write_text(toml.replace(line, f"runs = {bad}"), encoding="utf-8")
        try:
            Config(root)
            why = ""
        except Refused as e:
            why = str(e)
        expect(f"planted: [paths] runs = {bad} is refused at the load", "[paths] runs" in why)
    (root / "flow.toml").write_text(toml, encoding="utf-8")
    expect("--print-instructions says where the record is, where it is bound", "The record of runs is `records/runs/`, one line a run" in init_instructions(root))
    (root / "flow.toml").write_text(toml.replace(line + "\n", ""), encoding="utf-8")
    bare = Config(root)
    before = {p: p.read_bytes() for p in cfg.runs.iterdir()}
    said = say(["finding", "Unbound", "--evidence", "stated:papers/a.md#Theorem 1"], c=bare)[0]
    expect("unbound, a mint writes no line, and run add refuses with the line to add",
           "run recorded" not in said and {p: p.read_bytes() for p in cfg.runs.iterdir()} == before
           and 'add `runs = "records/runs"` under `[paths]`' in say(["run", "add", "--role", "other"], ok=False, c=bare)[0])
    expect("unbound, pending, list and line say so in one line and exit 0",
           all(say(["run", w], c=bare)[0].startswith("no record of runs is bound") and say(["run", w], c=bare)[0].count("\n") == 1
               for w in ("pending", "list", "line")))
    expect("unbound, the instructions name no record and the doctor notes the key",
           "record of runs" not in init_instructions(root) and any(x["key"] == "[paths] runs" for x in doctor_notes(bare)))
    (root / "flow.toml").write_text(toml.replace(line, 'runs = "elsewhere/runs"'), encoding="utf-8")
    apart = Config(root)
    say(["finding", "Apart", "--evidence", "stated:papers/a.md#Theorem 1"], c=apart)
    expect("a record bound outside the records directory is written there", (root / "elsewhere" / "runs" / "2026-09.jsonl").is_file())
    if shutil.which("git"):
        gitc = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
        g = lambda *argv: subprocess.run(gitc + list(argv), cwd=root, capture_output=True, text=True)
        g("init", "-q")
        g("add", "flow.toml")
        g("commit", "-q", "-m", "bindings")
        base = g("rev-parse", "HEAD").stdout.strip()
        outside = [x["path"] for x in files_outside(apart, base)]
        expect("the freeze report's files outside the records hold no month's file of the record",
               "papers/a.md" in outside and not any(p.endswith(".jsonl") for p in outside))
        with open(root / "elsewhere" / "runs" / "2026-09.jsonl", "a", encoding="utf-8") as fh:
            fh.write("broken\n")
        g("add", "-A")
        g("commit", "-q", "-m", "all")
        with open(root / "elsewhere" / "runs" / "2026-09.jsonl", "a", encoding="utf-8") as fh:
            fh.write("unstaged\n")
        staged = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--today", today, "check", "--staged"], cwd=root, capture_output=True, text=True)
        expect("check --staged reads the record from the index, an unstaged line left unread",
               staged.stdout.count("V26") == 1 and "elsewhere/runs/2026-09.jsonl:" in staged.stdout)
        g("checkout", "-q", "--", ".")
        g("rm", "-r", "-q", "--cached", "elsewhere")
        (root / ".gitignore").write_text("elsewhere/\n", encoding="utf-8")
        g("add", ".gitignore")
        staged = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--today", today, "check", "--staged"], cwd=root, capture_output=True, text=True)
        expect("check --staged runs where git ignores the record's directory, which it reads from the working tree",
               staged.returncode != 2 and "is not a directory of the project" not in staged.stderr and "elsewhere/runs/2026-09.jsonl:" in staged.stdout)
    else:
        print("  --  the record of runs under git not tested: git is not on PATH")


def section_35():
    # roles and tiers: `flow role`, the bindings at the load, a role of the project's own in the record of runs
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "project"
        root.mkdir()
        do_init(root, build_parser().parse_args(["init"]))
        held = os.environ.pop("CLAUDECODE", None)
        try:
            role_cases(root)
        finally:
            os.environ.pop("CLAUDECODE", None)
            if held is not None:
                os.environ["CLAUDECODE"] = held


def role_cases(root):
    today = "2026-09-25"
    toml = root / "flow.toml"
    written = toml.read_text(encoding="utf-8")

    def say(argv, ok=True, as_json=False):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc, p = dispatch(Config(root), argv, today=today, as_json=as_json, quiet=False)
        if (rc == 0) != ok or (not ok and rc != 1):
            expect(" ".join(argv[:4]) + (" runs" if ok else " refused"), False)
            print("      ", (out.getvalue() + err.getvalue()).strip()[-400:])
        return out.getvalue() + err.getvalue(), p

    block = written[written.index("# [roles.prover]"):written.index("[question]")]
    bare = "\n".join(x[2:] for x in block.strip().split("\n"))
    expect("the commented block of the init template parses as TOML once uncommented",
           tomllib.loads(bare) == {"roles": {"prover": {"tier": "default", "effort": "medium", "outcomes": ["landed", "walled", "refuted", "withdrawn"]}},
                                   "tiers": {"claude-code": {"strong": "opus", "default": "sonnet", "light": "haiku"}}})
    noted = lambda: [n for n in doctor_notes(Config(root)) if n["key"].startswith(("[roles", "[tiers"))]
    commented = noted()
    toml.write_text(written.replace(block, ""), encoding="utf-8")
    expect("the doctor notes neither table, for a project with them commented or lacking them", commented == [] == noted())
    toml.write_text(written, encoding="utf-8")
    said = say(["role"])[0]
    expect("unbound, `flow role` gives a line for each of the kit's five",
           said == "".join(f"{r}: not bound under [roles]: the dispatch names no model and no effort\n" for r in RUN_ROLES))

    bound = written + """
[roles.prover]
tier = "default"
effort = "medium"

[roles.cold-reader]
tier = "light"

[roles.second-reader]
effort = "high"

[roles.writer]
tier = "strong"
effort = "max"

[roles.referee]
outcomes = ["passed", "sent-back", "passed"]

[roles.scout]
tier = "light"
effort = "low"

[roles.mute]
outcomes = []

[tiers.claude-code]
default = "sonnet"
light = "haiku"

[tiers.codex]
strong = "s-model"
"""
    toml.write_text(bound, encoding="utf-8")
    none = "the dispatch names no model and no effort"
    said = say(["role", "prover"])[0]
    expect("with no harness, the tier stands in the model's place", said == "prover: tier default, effort medium (`--harness NAME` maps the tier to a model)\n")
    expect("--harness names the harness", say(["role", "prover", "--harness", "claude-code"])[0] == "prover: model sonnet, effort medium (tier default, claude-code)\n")
    os.environ["CLAUDECODE"] = "0"
    expect("CLAUDECODE other than 1 names no harness", "`--harness NAME`" in say(["role", "prover"])[0])
    os.environ["CLAUDECODE"] = "1"
    expect("bound and mapped, under CLAUDECODE", say(["role", "prover"])[0] == "prover: model sonnet, effort medium (tier default, claude-code)\n")
    expect("bound, no model for the harness",
           say(["role", "prover", "--harness", "codex"])[0] == "prover: no model (tier default has none under [tiers.codex]), effort medium\n"
           and say(["role", "writer"])[0] == "writer: no model (tier strong has none under [tiers.claude-code]), effort max\n")
    expect("not bound, the kit's and the project's own",
           say(["role", "other"])[0] == f"other: not bound under [roles]: {none}\n"
           and say(["role", "referee"])[0] == f"referee: no tier and no effort under [roles]: {none}\n")
    expect("a tier and no effort, an effort and no tier",
           say(["role", "cold-reader"])[0] == "cold-reader: model haiku, no effort (tier light, claude-code)\n"
           and say(["role", "second-reader"])[0] == "second-reader: no model (no tier bound), effort high\n")
    said = say(["role"])[0]
    expect("with no NAME a line a role, the kit's five first",
           [x.split(":")[0] for x in said.splitlines()] == [*RUN_ROLES, "referee", "scout", "mute"])
    p = say(["role", "prover"], as_json=True)[1]
    expect("--json gives the role's row through the envelope",
           p["ok"] and p["command"] == "role" and {k: p[k] for k in ("role", "bound", "tier", "model", "effort", "harness", "outcomes")}
           == {"role": "prover", "bound": True, "tier": "default", "model": "sonnet", "effort": "medium", "harness": "claude-code",
               "outcomes": ["landed", "walled", "refuted", "withdrawn"]})
    rows = say(["role"], as_json=True)[1]["roles"]
    by = {x["role"]: x for x in rows}
    expect("--json with no NAME gives the rows as `roles`; `other` takes any word, an empty list none, and a list's repeat once",
           len(rows) == 8 and by["other"]["outcomes"] is None and by["scout"]["outcomes"] is None and by["mute"]["outcomes"] == []
           and by["referee"]["outcomes"] == ["passed", "sent-back"] and not by["referee"]["bound"] and by["other"]["model"] is None)
    expect("an unknown NAME exits 1", "no role of the kit's" in say(["role", "judge"], ok=False)[0])
    expect("a harness of another shape is refused", "a harness's name is" in say(["role", "--harness", "Claude Code"], ok=False)[0])
    before = sorted((p, p.stat().st_mtime_ns) for p in root.rglob("*"))
    say(["role"])
    expect("flow role writes nothing", sorted((p, p.stat().st_mtime_ns) for p in root.rglob("*")) == before)

    # a role of the project's own, and a kit's role with a list of its own, in the record
    add = lambda role, *more, **kw: say(["run", "add", "--elsewhere", "--role", role, *more], **kw)
    add("referee", "--outcome", "sent-back")
    add("scout", "--outcome", "found")
    expect("run add takes a role of the project's own and holds its outcomes",
           "carries one of passed, sent-back" in add("referee", "--outcome", "landed", ok=False)[0]
           and "carries none" in add("mute", "--outcome", "done", ok=False)[0]
           and "one lowercase word" in add("scout", "--outcome", "Two words", ok=False)[0])
    expect("flow check passes their lines", not [x for x in say(["check"], as_json=True)[1]["problems"] if x["code"] == "V26"])
    counts = say(["run", "list", "--count"], as_json=True)[1]["counts"]
    expect("run list --count counts them", [(x["role"], x["outcome"], x["count"]) for x in counts] == [("referee", "sent-back", 1), ("scout", "found", 1)])
    toml.write_text(bound + '\n[roles.prover-two]\n[roles.other]\noutcomes = ["kept"]\n', encoding="utf-8")
    expect("`outcomes` on a kit's role replaces the kit's list", "carries one of kept" in add("other", "--outcome", "found", ok=False)[0])
    toml.write_text(written, encoding="utf-8")
    bad = [x["msg"] for x in say(["check"], ok=False, as_json=True)[1]["problems"] if x["code"] == "V26"]
    expect("planted: V26 fails the lines of a role no longer bound, naming the table to bind",
           len(bad) == 2 and all("none bound under [roles]: bind `[roles." in m for m in bad))
    toml.write_text(bound + "\n[roles.other]\n", encoding="utf-8")
    add("other", "--outcome", "found")
    toml.write_text(bound + "\n[roles.other]\noutcomes = []\n", encoding="utf-8")
    bad = [x["msg"] for x in say(["check"], ok=False, as_json=True)[1]["problems"] if x["code"] == "V26"]
    expect("planted: V26 on a line a project's list no longer holds names the list",
           len(bad) == 1 and "`[roles.other] outcomes` of flow.toml lists none" in bad[0])

    # the shapes refused at the load
    tiers = '[tiers.claude-code]\ndefault = "sonnet"\n'
    for text, why in (
            ('roles = "prover"\n', "[roles] is a table of tables"),
            ('[roles]\nprover = "medium"\n', "[roles] prover is a table of its own"),
            ('[roles]\ntier = "default"\n', "[roles] tier stands under no role"),
            ('[tiers]\ndefault = "sonnet"\n', "[tiers] default = 'sonnet' stands under no harness"),
            ('[roles.Prover]\n', "'Prover' is no role's name"),
            ('[roles.prover]\nmodel = "sonnet"\n', "[roles.prover] model is no key"),
            ('[roles.prover]\ntier = "Big One"\n', "is no tier's name"),
            ('[roles.prover]\ntier = "strong"\n' + tiers, "tier 'strong' is bound by no [tiers.HARNESS]"),
            ('[roles.prover]\ntier = "default"\n', "bound by no [tiers.HARNESS]"),
            ('[roles.prover]\neffort = ""\n', "effort '' is not a word"),
            ('[roles.prover]\neffort = 3\n', "effort 3 is not a word"),
            ('[roles.prover]\noutcomes = "landed"\n', "is not a list of outcomes"),
            ('[roles.prover]\noutcomes = ["Landed"]\n', "is not a list of outcomes"),
            ('[roles.second-reader]\noutcomes = ["matched"]\n', "a second-reader carries no outcome"),
            ('[roles.second-reader]\noutcomes = []\n', "a second-reader carries no outcome"),
            ('tiers = "sonnet"\n', "[tiers] is a table of tables"),
            ('[tiers]\nclaude-code = ["sonnet"]\n', "[tiers] claude-code is a table of its own"),
            ('[tiers."Claude Code"]\n', "is no harness's name"),
            ('[tiers.claude-code]\n"Big One" = "m"\n', "is no tier's name"),
            ('[tiers.claude-code]\ndefault = ""\n', "is not a model's name"),
            ('[tiers.claude-code]\ndefault = ["sonnet"]\n', "is not a model's name")):
        head = text if text.startswith(("roles", "tiers")) else ""  # a bare key stands before the first table
        toml.write_text(head + written + ("" if head else "\n" + text), encoding="utf-8")
        try:
            Config(root)
            got = ""
        except Refused as e:
            got = str(e)
        expect(f"planted: {text.strip().splitlines()[-1]} is refused at the load", why in got)
    toml.write_text(written + "\n" + tiers, encoding="utf-8")
    expect("[tiers] with no [roles] is taken", Config(root).tiers == {"claude-code": {"default": "sonnet"}})
    # the doctor's template reader sees a hyphened table: a tier's line under it is no key of the table above
    cut = written[written.index("[read]"):written.index("# Roles:")]
    toml.write_text(written.replace(cut, '[read]\n[tiers.claude-code]\nbudget = "m"\n\n'), encoding="utf-8")
    expect("the doctor reads [tiers.claude-code] as its own table", any(n["key"] == "[read] budget" for n in doctor_notes(Config(root))))
    toml.write_text(written, encoding="utf-8")


def section_36():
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
        do_init(root, argparse.Namespace(force=False, records="records", log="LOG.md", owner=None))
        run = lambda *argv: dispatch(Config(root), minted(list(argv)), today=today, as_json=True, quiet=True)

        def file(name, text):
            (outside / name).write_text(text, encoding="utf-8")
            return str(outside / name)
        for argv in (("question", "Which", "--size", "small"), ("task", "First"), ("task", "Second"), ("idea", "Third"),
                     ("rank", "question-0001", "1"), ("rank", "task-0001", "2")):
            assert run(*argv)[0] == 0, (argv, run(*argv)[1]["problems"])
        (root / "D.md").write_text("# D\n\n## Theorem 1\n\nWords.\n", encoding="utf-8")
        log = root / "LOG.md"
        log.write_text("# Log\n\n## 2026-10-01 — set up\n\n**State.** New.\n\n## 2026-09-01 — older\n\n**State.** Old.\n", encoding="utf-8")
        next(root.rglob("task-0001*.md")).chmod(0o600)
        (root / "records" / "goals" / ".gitkeep").unlink()
        (root / "records" / "goals").rmdir()  # a mint makes it, and a stopped one takes it away again
        entry = file("entry.md", "## 2026-10-13 — here\n\n**State.** Now.\n")
        rows = file("rows.jsonl", '{"id": "task-0001", "field": "title", "value": "One"}\n{"id": "task-0002", "field": "title", "value": "Two"}\n')
        done = file("done.md", "Done.\n")
        batch = file("batch.jsonl", '{"do": "goal", "title": "G", "body": "b"}\n{"do": "make", "task": "task-0001", "resolution": "Done."}\n')
        shutil.copytree(root, pristine, symlinks=True)
        commands = [("a finding's mint", ("finding", "F", "--evidence", "stated:D.md#theorem-1", "--answers", "question-0001")),
                    ("a goal's mint into a directory it makes", ("goal", "G", "--body", done)),
                    ("`log add`", ("log", "add", entry)), ("`log archive`", ("log", "archive", "--before", "2026-09-15")),
                    ("`set --from`", ("set", "--from", rows)), ("`make`, which moves a task to the archive", ("make", "task-0001", "--resolution", done)),
                    ("`flow batch`", ("batch", batch))]
        for name, argv in commands:
            assert run(*argv)[0] == 0, (argv, run(*argv)[1]["problems"])
            restore(root, pristine)
            stopped, bad = stopped_at(root, pristine, lambda: run(*argv))
            expect(f"planted: {name} stopped at any of its writes is undone whole, or done with its index{f', not at {bad}' if bad else ''}", stopped > 1 and not bad)

        # an older model's tree, for the doctor
        card = next(root.rglob("idea-0001*.md"))
        card.write_text(card.read_text(encoding="utf-8").replace("\nstate: open", "\nstate: open\nrank: 3"), encoding="utf-8")
        card.chmod(0o755)
        (root / "records" / "INBOX.md").unlink(missing_ok=True)
        Config(root).inbox.unlink(missing_ok=True)
        toml = root / "flow.toml"
        toml.write_text(re.sub(r"(?m)^offered = .*\n", "", toml.read_text(encoding="utf-8")), encoding="utf-8")
        toml.chmod(0o600)
        shutil.rmtree(pristine)
        shutil.copytree(root, pristine, symlinks=True)
        stopped, bad = stopped_at(root, pristine, lambda: run("doctor", "--fix"))
        expect(f"planted: `doctor --fix` stopped at any of its writes is undone whole, flow.toml and the log included{f', not at {bad}' if bad else ''}",
               stopped > 3 and not bad)

        # the mode a write keeps, and the default one a new file gets
        probe = outside / "probe"
        kept = []
        for mode in (0o600, 0o755):
            probe.write_text("a", encoding="utf-8")
            probe.chmod(mode)
            mode = probe.stat().st_mode
            write_whole(probe, "b")
            kept.append(probe.stat().st_mode == mode)
        probe.unlink()
        probe.write_text("a", encoding="utf-8")
        default = probe.stat().st_mode
        probe.unlink()
        write_whole(probe, "b")
        expect("a file written over keeps its mode, and a new one gets the default", all(kept) and probe.stat().st_mode == default)

        before = snapshot(root)
        real_note, real_rollback, inbox = TRANSITIONS["note"], rollback, Config(root).log
        note = ("note", "task-0002", "--body", done)

        def refusing(*x):
            real_note(*x)
            raise Refused("planted")

        def cut_short():
            signal.raise_signal(signal.SIGTERM)
            real_rollback()

        def edited(*x):
            real_note(*x)
            inbox.write_text("the person's own words\n", encoding="utf-8")
            signal.raise_signal(signal.SIGINT)
        TRANSITIONS["note"], globals()["rollback"] = refusing, cut_short
        try:
            run(*note)
            raised = False
        except KeyboardInterrupt:
            raised = True
        finally:
            TRANSITIONS["note"], globals()["rollback"] = real_note, real_rollback
        expect("planted: a signal during the rollback of a refusal leaves no half undone tree", raised and snapshot(root) == before)
        had = inbox.read_bytes()
        TRANSITIONS["note"] = edited
        try:
            run(*note)
            raised = False
        except KeyboardInterrupt:
            raised = True
        finally:
            TRANSITIONS["note"] = real_note
        expect("a file the person edits and the command never wrote is left as they wrote it",
               raised and inbox.read_text(encoding="utf-8") == "the person's own words\n" and {**snapshot(root), "LOG.md": before["LOG.md"]} == before)
        inbox.write_bytes(had)

        worker = []
        thread = __import__("threading").Thread(target=lambda: worker.append(run(*note)[0]))
        thread.start()
        thread.join()
        was = signal.signal(signal.SIGINT, signal.SIG_IGN)

        def ignored(*x):
            result = real_note(*x)
            signal.raise_signal(signal.SIGINT)
            return result
        TRANSITIONS["note"] = ignored
        try:
            worker.append(run(*note)[0])
        finally:
            TRANSITIONS["note"] = real_note
            signal.signal(signal.SIGINT, was)
        expect("a command off the main thread runs, and one with SIGINT ignored goes on at it", worker == [0, 0])

        before = snapshot(root)
        single = child(root, after_write("write_whole"), *note)
        many = child(root, after_write("write_whole"), "batch", batch)
        read = child(root, "def stop(*a, **k):\n    signal.raise_signal(signal.SIGINT)\nkit.load_all = stop", "tags")
        stood = snapshot(root) == before
        late = child(root, after_write("commit"), *note)
        expect("a stopped command exits 130 with one line, a batch the same, a read with `interrupted` alone; one whose write stands is done",
               single == many == (130, "flow: interrupted, nothing was written\n") and read == (130, "flow: interrupted\n") and stood
               and late == (0, "") and snapshot(root) != before)

        before, ran = snapshot(root), {k: None for k in RUN_KEYS}
        try:
            with writing():
                for n in (1, 2):
                    append_runs(Config(root), today, [{**ran, "agent": f"made-up-{n}"}])
                signal.raise_signal(signal.SIGTERM)
        except KeyboardInterrupt:
            pass
        _JOURNAL.clear()
        expect("a stopped command takes out every line it appended to the record of runs, and the file it made", snapshot(root) == before)
        if os.name != "nt":
            card = next(root.rglob("task-0002*.md"))  # a run that prints more than any buffer of the standard output holds, so it blocks in the command
            many_rows = [{"id": "task-0002", "field": "title", "value": "Stalled"}] + [{"id": f"task-{n}", "field": "x" * 1000, "value": "x"} for n in range(7000, 7300)]
            held = blocked(root, "set", "--from", file("many.jsonl", "".join(json.dumps(x) + "\n" for x in many_rows)))
            expect("a command blocked on a pipe nobody reads still ends at SIGTERM, its write and its index standing",
                   held == (130, "flow: interrupted\n") and "Stalled" in card.read_text(encoding="utf-8") and run("index", "--check")[0] == 0)
            expect("a read blocked on a pipe nobody reads ends at SIGTERM too",
                   blocked(root, "tags") == (130, "flow: interrupted\n"))


def section_37():
    # the reflow of a bound document and of an italic label; `flow block --add`; the fix line of a bare address
    keeps = lambda t: _builtin_reflow(t) == t
    expect("planted: a run-in head in italics is kept with its sentence, as `*Proof.*` and with a parenthetical before or after its words",
           keeps("*Proof.* Let n be given.") and keeps("*(i) The bound.* For each n it holds.") and keeps("*(i) The sharp upper bound.* For each n.")
           and keeps("*Lemma 2 (Jen 1990).* It holds.") and keeps("***Proof.*** Let n be given.") and keeps("- *Proof.* Let n be given.")
           and keeps("1. *Step one.* Let n be given.") and keeps("* *Proof.* Let n be given.") and keeps("_Proof._ Let n be given."))
    expect("an italic label is cut from nothing after it: the sentences behind it are split from one another as before",
           _builtin_reflow("*Proof.* Let n be given. Then stop.") == "*Proof.* Let n be given.\nThen stop.")
    expect("an italic sentence inside a line, one of five words, and an italic opening a later sentence of a line are split",
           _builtin_reflow("It is so. *Not here.* Then it ends.") == "It is so.\n*Not here.*\nThen it ends."
           and _builtin_reflow("*It does not hold here.* Then stop.") == "*It does not hold here.*\nThen stop."
           and _builtin_reflow("*(i) The very sharp upper bound.* For each n.") == "*(i) The very sharp upper bound.*\nFor each n."
           and _builtin_reflow("* Proof. Let n be given.") == "* Proof.\n  Let n be given.")
    expect("an italic that closes after a line's second sentence is no label", _builtin_reflow("*One. Two.* Then.") == "*One.\nTwo.*\nThen.")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        cfg = Config(root)
        today = "2026-11-13"

        def go(argv, ok=True, day=today, c=None):
            rc, payload = dispatched(c or cfg, argv, today=day, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        where = lambda p: [x["path"] for x in p["problems"] if x["code"] == "REFLOW"]
        (root / "papers").mkdir()
        binding = root / "library.toml"
        binding.write_text('[entries]\ndocuments = ["papers/*.md"]\nheading = "Sources"\n', encoding="utf-8")
        entry = "Smith, A. (1990). A title. A journal 5, 1-9."
        item = "- Jones, B. (2001). Another title. A press. Read in parts."
        paper = root / "papers" / "alpha.md"
        text = (f"---\ntitle: A\n---\n\n# A\n\nOne. Two.\n\n## Sources\n\n{entry}\n\n### Books\n\n{item}\n\n```text\n## Not so. No.\n```\n\n"
                f"## Notes\n\nThree. Four.\n\n## Sources\n\n{entry}\n\n---\n\nFive. Six.\n")
        paper.write_text(text, encoding="utf-8")
        prose = ["papers/alpha.md:7", "papers/alpha.md:23", "papers/alpha.md:31"]
        p = go(["reflow", "--check", str(paper)], ok=False)
        expect("planted: reflow --check leaves the entries under a bound document's heading, up to the next heading of the first two levels "
               "or a rule, and names the prose at its own line past the front matter", where(p) == prose)
        other = root / "other.md"
        other.write_text(f"## Sources\n\n{entry}\n", encoding="utf-8")
        expect("a document no binding names is split as before", where(go(["reflow", "--check", str(other)], ok=False)) == ["other.md:3"])
        for bound_as, words in (('documents = "papers/*.md"', "a string for a list"), ('documents = ["**/alpha.md"]', "a pattern over directories")):
            binding.write_text(f'[entries]\n{bound_as}\nheading = "Sources"\n', encoding="utf-8")
            expect(f"the documents bound as {words} are read so", where(go(["reflow", "--check", str(paper)], ok=False)) == prose)
        binding.write_text('[entries]\ndocuments = ["papers/*.md"]\n', encoding="utf-8")
        expect("a heading bound under another name is the one the entries stand under: `References` where none is bound",
               where(go(["reflow", "--check", str(paper)], ok=False)) == ["papers/alpha.md:7", "papers/alpha.md:11", "papers/alpha.md:15",
                                                                          "papers/alpha.md:23", "papers/alpha.md:27", "papers/alpha.md:31"])
        for broken in ("[entries\n", "entries = 3\n", "[entries]\ndocuments = 3\n", '[entries]\ndocuments = [3, "", "/x"]\nheading = 4\n',
                       '[entries]\ndocuments = [3, "", "/x"]\n'):
            binding.write_text(broken, encoding="utf-8")
            p = go(["reflow", "--check", str(paper)], ok=False)
            expect("a library.toml the library cannot read binds nothing here and is not the flow's to report: " + broken.split("\n")[-2],
                   len(where(p)) == 6 and len(p["problems"]) == 6)
        binding.unlink()
        expect("with no library.toml the entries are split as before", len(where(go(["reflow", "--check", str(paper)], ok=False))) == 6)
        binding.write_text('[entries]\ndocuments = ["papers/*.md"]\nheading = "Sources"\n', encoding="utf-8")

        draft = root / "draft.md"
        draft.write_text(entry + "\n", encoding="utf-8")
        paper.write_text(f"# A\n\nOne.\n\n## Sources\n\n{item}\n", encoding="utf-8")
        expect("reflow --as reads the draft as appended to DEST: an entry for a DEST that ends in its references is left",
               where(go(["reflow", "--as", str(paper), str(draft)])) == [])
        draft.write_text(f"Two. Three.\n\n## Sources\n\n{entry}\n", encoding="utf-8")
        new = root / "papers" / "new.md"
        p = go(["reflow", "--as", str(new), str(draft)], ok=False)
        expect("a draft's own heading counts, for a bound DEST not written yet too, and its prose above is split",
               [x.endswith("draft.md:1") for x in where(p)] == [True] and not new.exists())
        binding.write_text('[entries]\ndocuments = ["**/new.md"]\nheading = "Sources"\n', encoding="utf-8")
        p = go(["reflow", "--as", str(new), str(draft)], ok=False)
        expect("a DEST not written yet is bound by a pattern over directories too", [x.endswith("draft.md:1") for x in where(p)] == [True])
        binding.write_text('[entries]\ndocuments = ["papers/*.md"]\nheading = "Sources"\n', encoding="utf-8")
        p = go(["reflow", "--as", str(root / "new.md"), str(draft)], ok=False)
        expect("the same draft for a DEST no binding names has its entry split", len(where(p)) == 2)

        paper.write_text(text, encoding="utf-8")
        go(["reflow", "--write", str(paper)])
        expect("planted: reflow --write splits the prose of a bound document and leaves its entries, its blank lines and its last newline",
               paper.read_text(encoding="utf-8") == text.replace("One. Two.", "One.\nTwo.").replace("Three. Four.", "Three.\nFour.")
               .replace("Five. Six.", "Five.\nSix."))
        paper.write_text(text.replace("\n", "\r\n"), encoding="utf-8", newline="")
        expect("a document with CRLF line ends has the same lines left", where(go(["reflow", "--check", str(paper)], ok=False)) == prose)

        # a fence in which the heading stands, closed past the entries' lines: no run is cut inside it
        fenced = f"````md\n## Sources\n{entry}\n## End\nSeven. Eight.\n````\n\nNine. Ten.\n"
        paper.write_text(fenced, encoding="utf-8")
        go(["reflow", "--write", str(paper)])
        expect("a code fence that holds the entries' heading is left whole, and the prose after it split",
               paper.read_text(encoding="utf-8") == fenced.replace("Nine. Ten.", "Nine.\nTen."))

        # a project's own module, which strips what it is given
        (root / "split.py").write_text("def reflow_text(t):\n    return t.replace('. ', '.\\n').strip()\n", encoding="utf-8")
        toml = root / "flow.toml"
        had = toml.read_text(encoding="utf-8")
        toml.write_text(had.replace("[paths]", '[paths]\nreflow_module = "split.py"'), encoding="utf-8")
        own = f"# A\n\nOne. Two.\n\n\n## Sources\n\n{entry}\n\n## Notes\n\nThree. Four.\n\n## Sources\n\n{entry}\n"
        paper.write_text(own, encoding="utf-8")
        go(["reflow", "--write", str(paper)], c=Config(root))
        expect("with a project's own reflow module the entries are left too, and no blank line nor the last newline is lost",
               paper.read_text(encoding="utf-8") == own.replace("One. Two.", "One.\nTwo.").replace("Three. Four.", "Three.\nFour."))
        own = f"# A\n\n## Sources\n\n{entry}\n\n## Notes\n\nThree. Four.\n"
        paper.write_text(own, encoding="utf-8")
        go(["reflow", "--write", str(paper)], c=Config(root))
        expect("such a module loses no last newline of the prose after the entries",
               paper.read_text(encoding="utf-8") == own.replace("Three. Four.", "Three.\nFour."))
        toml.write_text(had, encoding="utf-8")
        # the library alone, with no flow.toml: its bindings are found above the folder the command runs in
        with tempfile.TemporaryDirectory() as alone:
            (Path(alone) / "library.toml").write_text('[entries]\ndocuments = ["papers/*.md"]\n', encoding="utf-8")
            (Path(alone) / "papers").mkdir()
            (Path(alone) / "papers" / "a.md").write_text(f"# A\n\nOne. Two.\n\n## References\n\n{entry}\n", encoding="utf-8")
            r = subprocess.run([sys.executable, __file__, "reflow", "--check", "a.md"], capture_output=True, text=True, cwd=Path(alone) / "papers")
            expect("with no flow.toml the entries of the library.toml above are left too", "a.md:3" in r.stdout and "a.md:7" not in r.stdout)
        binding.unlink()

        # `flow block --add`
        card = lambda i: load_all(cfg)[i]
        mint = lambda argv: go(argv, day="2026-11-01")["created"][0]
        said = lambda p: (p["problems"] or [{"msg": ""}])[0]["msg"]
        t1, t2, t3, q = mint(["task", "first"]), mint(["task", "second"]), mint(["task", "the one waiting"]), mint(["question", "a question waiting"])
        p = go(["block", t3, "--add", "--on", "the release", "--reason", "r"], ok=False)
        expect("planted: --add on a card that is not blocked is refused, the command that blocks it printed",
               "is not blocked" in said(p) and f'`flow block {t3} --on X --reason "REASON"`' in said(p))
        go(["block", t3, "--on", t1, "--on", "2026-11-05", "--on", "the vendor", "--reason", "needs three"], day="2026-11-01")
        p = go(["block", t3, "--on", "the release", "--reason", "r"], ok=False)
        expect("planted: without --add a block that holds is not replaced, and the refusal prints the command that adds",
               f'`flow block {t3} --add --on X --reason "REASON"`' in said(p) and card(t3)["blocked_by"]["on"] == [t1, "2026-11-05", "the vendor"])
        p = go(["block", t3, "--add", "--on", "the vendor", "--on", "the release", "--reason", "r"], ok=False)
        expect("an item the card waits on already is refused, nothing written", "waits on the vendor already" in said(p)
               and card(t3)["blocked_by"]["reason"] == "needs three")
        go(["block", t3, "--add", "--on", t2, "--reason", "needs the second too"])
        r = card(t3)
        expect("--add joins the items to those that hold, drops the one whose day has come, keeps the date and replaces the reason",
               r["blocked_by"] == {"date": "2026-11-01", "on": [t1, "the vendor", t2], "reason": "needs the second too"})
        expect("one dated note keeps what the block read",
               r.body.rstrip().endswith(f"{today} — block restated; the reason read: needs three; the items read: {t1}, 2026-11-05, the vendor")
               and r.body.count("block restated") == 1)
        go(["block", q, "--on", "the release", "--reason", "r"], day="2026-11-01")
        go(["block", q, "--add", "--on", t1, "--reason", "s"])
        expect("--add on a question sets its checked to the day", card(q)["checked"] == today and card(q)["blocked_by"]["on"] == ["the release", t1])
        (root / "rows.jsonl").write_text(json.dumps({"do": "block", "id": t3, "add": True, "on": ["the grant"], "reason": "and the grant"}) + "\n", encoding="utf-8")
        go(["batch", str(root / "rows.jsonl")])
        expect("a batch row takes add", card(t3)["blocked_by"]["on"] == [t1, "the vendor", t2, "the grant"] and card(t3)["blocked_by"]["date"] == "2026-11-01")

        # the fix line of MD034, under a stand-in that reports it, the real linter's report being its own
        def bare_address(c, paths):
            found = {p: len(re.findall(r"(?<![<`])https://", p.read_text(encoding="utf-8"))) for p in paths}
            return {p: (Counter({"MD034": n} if n else {}), f"{p}:1 MD034/no-bare-urls" if n else "") for p, n in found.items()}

        real = globals()["lint_files"]
        globals()["lint_files"] = bare_address
        try:
            (root / "address.md").write_text("See https://example.org for it.\n", encoding="utf-8")
            p = go(["note", t1, "--body", str(root / "address.md")], ok=False)
        finally:
            globals()["lint_files"] = real
        expect("planted: a refusal for a bare address carries its fix line",
               "MD034: a bare address in prose: write `<https://example.org>` (a URL with its scheme) or `<name@example.org>`, or put it between "
               "backticks." in said(p))


def section_38():
    # a project's records as filled (`flow balance`, `flow find --unnamed`), a batch's removals, the removal of a closed question, and `stated` alone
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        toml = (root / "flow.toml").read_text(encoding="utf-8")
        (root / "flow.toml").write_text(toml.replace('# globs = ["papers/*.md"]', 'globs = ["papers/*.md"]'), encoding="utf-8")
        (root / "doc").mkdir()
        (root / "doc" / "one.md").write_text("# One\n\n## A\n\nText.\n", encoding="utf-8")
        (root / "doc" / "two.md").write_text("# Two\n\n## A\n\nText.\n\n## B\n\nText.\n", encoding="utf-8")
        (root / "doc" / "bench.md").write_text("# Bench\n", encoding="utf-8")
        (root / "papers").mkdir()
        (root / "papers" / "alpha.md").write_text("# Alpha\n", encoding="utf-8")
        cfg = Config(root)
        day = "2027-01-10"

        def go(argv, ok=True, on=day, c=None):
            rc, payload = dispatched(c or cfg, argv, today=on, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        new = lambda argv, on=day: go(argv, on=on)["created"][0]
        card = lambda i: load_all(cfg)[i]
        said = lambda p: [x["msg"] for x in p["problems"]]
        txt = lambda argv, on=day: text_of(cfg, argv, day=on).splitlines()
        under = lambda h, lines: lines[lines.index(f"## {h}") + 1:lines.index("", lines.index(f"## {h}"))]

        # the headings of a project with records of no finding and no card
        new(["goal", "Know it"])
        lines = txt(["balance"])
        expect("flow balance prints `none` under Findings, Rested on most and Cards in a project with no finding and no open card",
               under("Findings", lines) == ["none"] and under("Rested on most", lines) == ["none"] and under("Cards", lines) == ["none"])
        i1 = new(["idea", "First idea"])
        lines = txt(["balance"])
        expect("the ideas' line with one idea names the oldest and no middle",
               under("Cards", lines) == ["1 open card(s): 0 task(s), 0 question(s), 1 idea(s); 0 of the tasks are connected to no question",
                                         "0 card(s) on the ranked list",
                                         f"1 open idea(s) were never drawn: the oldest {i1} of {day}"])
        go(["draw", i1, "--owner", "agent"])
        expect("with no idea that was never drawn the ideas' line is not printed", len(under("Cards", txt(["balance"]))) == 2)
        i2 = new(["idea", "Second idea"], "2027-01-01")
        i3 = new(["idea", "Third idea"], "2027-01-03")
        expect("the ideas' line names the oldest and the day half of them are older than",
               under("Cards", txt(["balance"]))[-1] == f"2 open idea(s) were never drawn: the oldest {i2} of 2027-01-01, half of them older than 2027-01-03")

        # the findings
        qa = new(["question", "Is the bound held?"])
        f1 = new(["finding", "The bound is held", "--evidence", "stated:doc/one.md#a", "--answers", qa])
        f2 = new(["finding", "One file two rest on", "--evidence", "stated:doc/two.md#a"])
        f3 = new(["finding", "The other on it", "--evidence", "reference:doc/two.md", "stated"])
        f4 = new(["finding", "Told with no reference", "--evidence", "stated"])
        f5 = new(["finding", "Named by a removed record", "--evidence", "reference:doc/bench.md"])
        f6 = new(["finding", "Named by a part", "--evidence", "stated"])
        f7 = new(["finding", "Names the removed one", "--evidence", "stated", "--ref", f5])
        go(["remove", f7, "--reason", "planted"])
        (root / "papers" / "alpha.md").write_text(f"# Alpha\n\nA part. <!-- {f6} -->\n", encoding="utf-8")
        lines = txt(["balance"])
        expect("flow balance says how the findings are filled: the standing ones, those that answer and those nothing names, the day of most, those on `stated` alone "
               "with those of no reference, and the answered questions on such a finding",
               under("Findings", lines) == ["6 standing finding(s): 1 answer a question, 4 are named by no record and no part of a document: flow find --type finding --unnamed",
                                            f"the day most of them were minted: {day}, 6 finding(s)",
                                            "4 rest on `stated` alone, 2 of them with no reference: flow find --form stated --only",
                                            f"1 answered question(s) rest on such a finding: {qa}"])
        expect("Rested on most lists a file two standing findings rest on, with the forms of their items, and no file one rests on",
               under("Rested on most", lines) == ["doc/two.md — 2 standing finding(s) rest on it (reference, stated)"])
        p = go(["balance"])
        expect("under --json flow balance holds the keys findings, rested_most and cards",
               p["findings"] == {"standing": 6, "answering": 1, "unnamed": [f2, f3, f4, f5], "top_day": {"day": day, "minted": 6},
                                 "stated_alone": [f1, f2, f4, f6], "stated_unreferenced": [f4, f6], "answered_on_stated_alone": [qa]}
               and p["rested_most"] == [{"path": "doc/two.md", "findings": 2, "forms": ["reference", "stated"]}]
               and p["cards"] == {"open": {"idea": 3}, "tasks_alone": [], "ranked": 0, "ranked_standing": {}, "block_cleared": [], "ideas_never_drawn": [i2, i3]})
        found = [x["id"] for x in go(["find", "--type", "finding", "--unnamed"])["records"]]
        expect("find --unnamed lists the findings no record that is not removed names and no part of a document labels, as many as the balance counts: one a removed "
               "record alone names is listed, the removed one and the labelled one are not", found == [f2, f3, f4, f5])
        expect("find --unnamed joins the other filters",
               [x["id"] for x in go(["find", "--unnamed", "--type", "finding", "--form", "reference"])["records"]] == [f3, f5])
        go(["evidence", f1, "reference:doc/bench.md"])
        lines = txt(["balance"])
        expect("an answered question leaves its line once its finding gains an item of another form",
               len(under("Findings", lines)) == 3 and under("Findings", lines)[2] == "3 rest on `stated` alone, 2 of them with no reference: flow find --form stated --only")
        expect("--top bounds Rested on most, and a line says how many more",
               under("Rested on most", txt(["balance", "--top", "1"])) == ["doc/bench.md — 2 standing finding(s) rest on it (reference)", "and 1 more: --top 2"]
               and go(["balance", "--top", "1"])["more"]["rested_most"] == 1)

        # the cards: a block that no longer holds
        t1 = new(["task", "Blocked on a day passed"])
        t2 = new(["task", "Blocked on a day to come", "--ref", qa])
        go(["block", t1, "--on", "2027-01-05", "--reason", "r"], on="2027-01-02")
        go(["block", t2, "--on", "2027-02-05", "--reason", "r"], on="2027-01-02")
        cards = lambda on: [x for x in under("Cards", txt(["balance"], on)) if "carry a block" in x]
        expect("a card whose block holds a date not reached is not on the block's line", cards("2027-01-04") == [])
        expect("a card none of whose block's items holds is on the block's line",
               cards("2027-01-10") == [f"1 card(s) carry a block none of whose items holds, its reason to be read: {t1}"])
        go(["draw", t1, "--owner", "agent"], on="2027-01-10")
        expect("a card leaves the block's line once it is drawn", cards("2027-01-10") == [])
        go(["unblock", t2], on="2027-01-10")
        expect("a card leaves the block's line once it is unblocked", cards("2027-03-10") == [])

        # the cards: the tasks connected to no question, and the ranked list
        gone_q = new(["question", "One to go"])
        t3 = new(["task", "On a question that goes", "--ref", gone_q])
        before = go(["balance"])["cards"]["tasks_alone"]
        go(["remove", gone_q, "--reason", "Wrongly created: x"])
        expect("a task whose one question is removed is connected to no question", t3 not in before and t3 in go(["balance"])["cards"]["tasks_alone"])
        tq = new(["task", "Named by its question"])
        asking = new(["question", "Which task?", "--ref", tq])
        expect("a task its question references is connected", tq not in go(["balance"])["cards"]["tasks_alone"] and asking in load_all(cfg))
        fed = new(["idea", "Fed a card"])
        from_idea = new(["task", "Made from it", "--ref", fed])
        expect("the idea's consumed_by, the mirror of the card's reference, does not make the card named",
               from_idea in card(fed)["consumed_by"] and from_idea in [x["id"] for x in go(["find", "--unnamed", "--type", "task"])["records"]])
        go(["remove", from_idea, "--reason", "planted"])
        go(["remove", fed, "--reason", "planted"])
        ranked = lambda: next(x for x in under("Cards", txt(["balance"])) if "ranked list" in x)
        go(["park", tq, "--reason", "r", "--revival", "v"])
        go(["rank", tq, "1"])
        expect("no command is printed for a ranked list with no ready card", ranked() == "1 card(s) on the ranked list: 1 parked")
        go(["rank", t3, "2"])
        expect("the ranked list's line counts by standing, and its command lists the ready ones",
               ranked() == "2 card(s) on the ranked list: 1 parked, 1 ready: flow find --ranked --ready"
               and [x["id"] for x in go(["find", "--ranked", "--ready"])["records"]] == [t3])

        # removal of a closed question
        def closed_question(state, tagged=False):
            q = new(["question", f"A question to be {state}, tagged {tagged}"])
            f = new(["finding", f"Settles the {state} one, tagged {tagged}", "--evidence", "stated"])
            if state == "wrong":
                go(["wrong", q, "--reason", "The premise is false."])
            else:
                go(["answer", q, "--by", f] if state == "answered" else ["impossible", q, "--by", f])
            if tagged:
                go(["tag", q, "+do-not-reopen"])
            return q, f

        for state, was in (("answered", "it was answered by {f}"), ("impossible", "it was impossible by {f}"),
                           ("wrong", "it was wrong ({day}: The premise is false.)")):
            for tagged in (False, True):
                q, f = closed_question(state, tagged)
                out = txt(["remove", q, "--reason", "Wrongly created: a decision."])
                r = card(q)
                expect(f"remove takes a question that is {state}{', tagged do-not-reopen,' if tagged else ''} in one command: a dated note keeps what it was, its answer is cleared, the closing is the removal's",
                       out[0].startswith(f"changed {q} (removed") and r["state"] == "removed" and r["answered_by"] is None
                       and r["closed"] == {"date": day, "reason": "Wrongly created: a decision."}
                       and f"{day} — removed: Wrongly created: a decision.; {was.format(f=f, day=day)}\n" in r.body and card(f)["state"] == "standing")
                expect(f"flow check is clean after the removal of a question that was {state}", not go(["check"])["problems"])
                out = txt(["remove", f, "--reason", "Wrongly created: a copy."])
                expect(f"the finding of a removed {state} question is removed with no V25 left",
                       not any("fails `flow check`" in x for x in out) and not go(["check"])["problems"])
                expect(f"planted: a question removed already is refused ({state}, tagged {tagged})",
                       said(go(["remove", q, "--reason", "again"], ok=False)) == [f"{q} is removed already"])
        open_q = new(["question", "An open one"])
        go(["remove", open_q, "--reason", "Dropped: no."])
        expect("the removal of an open question writes no note", "removed:" not in card(open_q).body)
        expect("planted: remove names the kinds it takes",
               said(go(["remove", new(["goal", "Another goal"]), "--reason", "x"], ok=False))[0].endswith(
                   "is a goal: remove takes an open idea, a question not removed already, an open task never started or a standing finding"))
        qr, fr = closed_question("answered")
        go(["remove", qr, "--reason", "Wrongly created: x"])
        go(["reopen", qr, "--reason", "it was one after all"])
        r = card(qr)
        expect("a question answered and then removed is reopened: open, no answer and no closing, both notes kept, the finding untouched",
               r["state"] == "open" and r["answered_by"] is None and r["closed"] is None and card(fr)["state"] == "standing"
               and f"{day} — removed: Wrongly created: x; it was answered by {fr}\n" in r.body
               and f"{day} — reopened: it was one after all; it was removed ({day}: Wrongly created: x)\n" in r.body and not go(["check"])["problems"])
        qs, fs = closed_question("answered")
        out = txt(["remove", fs, "--reason", "Wrongly created: x"])
        way = (f'reopen the question (`flow reopen {qs} --reason "REASON"`), answer it again with a finding that stands, or, where it never was a question, '
               f'remove it with that reason (`flow remove {qs} --reason "REASON"`)')
        expect("remove prints the question it leaves answered by the removed finding, and the ways out, the removal one command",
               f"{qs} was answered by {fs} and now fails `flow check`: {way}{dash_title(load_all(cfg), qs)}" in out)
        expect("the check's V25 message names the same ways",
               said(go(["check"], ok=False)) == [f"answered by {fs}, a finding that was removed: {way}"])
        go(["remove", qs, "--reason", "Wrongly created: x"])
        expect("one command removes the question and the check is clean", not go(["check"])["problems"])
        commands = next(a for a in build_parser()._actions if isinstance(a, argparse._SubParsersAction))
        helped = " ".join(commands.choices["remove"].format_help().split())
        expect("remove's help says what a removal is and what its reason is",
               next(x.help for x in commands._choices_actions if x.dest == "remove")
               == "an open idea, a question open or closed, an open task never started or a standing finding removed, its card kept: most often one that was wrongly created"
               and "why the card should not stand, kept with the day: `Wrongly created: …`, `Dropped: …`, `Shown not to hold: …`" in helped)

        # a batch's removals
        rows = root / "rows.jsonl"
        def batch(*lines, ok=True):
            rows.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
            buf, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                rc, payload = dispatch(cfg, ["batch", str(rows)], today=day, as_json=False, quiet=False)
            expect("batch" + (" refused" if not ok else ""), (rc == 0) == ok)
            return buf.getvalue().splitlines(), payload
        qo = new(["question", "Names two findings, open"])
        g1 = new(["finding", "First to go", "--evidence", "stated"])
        g2 = new(["finding", "Second to go", "--evidence", "stated"])
        tc = new(["task", "A closed task naming one", "--ref", g1])
        go(["draw", tc, "--owner", "agent"])
        (root / "made.md").write_text("Done.\n", encoding="utf-8")
        go(["make", tc, "--resolution", str(root / "made.md")])
        go(["ref", qo, "+" + g1, "+" + g2])
        (root / "papers" / "alpha.md").write_text(f"# Alpha\n\nA part. <!-- {f6} -->\n\nAnother. <!-- {g1} -->\n", encoding="utf-8")
        out, p = batch({"do": "remove", "id": g1, "reason": "Wrongly created: x"}, {"do": "remove", "id": g2, "reason": "Wrongly created: y"})
        named = [x for x in out if x.startswith("names a record this run removed: ")]
        expect("batch names what names a record the run removed, one line for two removals naming one open question, none for a closed task, and the part of a document labelled with it, before its closing line",
               named == [f"names a record this run removed: {qo} (open) — Names two findings, open — {g1}, {g2}",
                         f"names a record this run removed: papers/alpha.md:5 (a document's part) — {g1}"]
               and out[out.index(named[-1]) + 1].startswith("flow batch "))
        rc, p = dispatch(cfg, ["batch", str(rows)], today=day, as_json=True, quiet=True)
        expect("planted: a refused batch prints no naming_removed and no parts_naming_removed",
               rc != 0 and "naming_removed" not in p and "parts_naming_removed" not in p)
        (root / "papers" / "alpha.md").write_text("# Alpha\n", encoding="utf-8")
        out, p = batch({"do": "note", "id": qo, "body": "Read."})
        expect("a batch that removes nothing prints no such line, and both keys are empty",
               not any(x.startswith("names a record") for x in out))
        out, p = batch({"do": "tag", "id": g1, "changes": ["+seen"]})
        expect("a record an earlier run removed is on no line, though a row of this run changes it and an open question names it",
               card(g1)["state"] == "removed" and not any(x.startswith("names a record") for x in out))
        g3 = new(["finding", "Third to go", "--evidence", "stated"])
        go(["ref", qo, "-" + g1, "-" + g2, "+" + g3])
        rows.write_text(json.dumps({"do": "remove", "id": g3, "reason": "Wrongly created: z"}) + "\n", encoding="utf-8")
        rc, p = dispatch(cfg, ["batch", str(rows)], today=day, as_json=True, quiet=True)
        expect("the keys naming_removed and parts_naming_removed hold what the lines say",
               rc == 0 and p["naming_removed"] == [{"id": qo, "state": "open", "title": "Names two findings, open", "names": [g3]}] and p["parts_naming_removed"] == [])
        qm, fm = closed_question("answered")
        out, p = batch({"do": "remove", "id": fm, "reason": "Wrongly created: x"}, {"do": "remove", "id": qm, "reason": "Wrongly created: x"})
        expect("a batch that removes the finding before its question writes both, and no row says the question fails the check, which is clean",
               card(qm)["state"] == "removed" and card(fm)["state"] == "removed" and not any("fails `flow check`" in x for x in out) and not go(["check"])["problems"])
        qk, fk = closed_question("answered")
        out, p = batch({"do": "remove", "id": fk, "reason": "Wrongly created: x"})
        expect("a batch that leaves the question answered by the removed finding says so on the removal's row",
               any(x.startswith(f"row 1: {qk} was answered by {fk} and now fails `flow check`: ") for x in out))
        go(["remove", qk, "--reason", "Wrongly created: x"])

        # a record and a document the check names, beside the commands that only list
        latin = root / "papers" / "beta.md"
        latin.write_bytes(b"caf\xe9\n")
        g4 = new(["finding", "Goes beside an unreadable document", "--evidence", "stated"])
        (root / "papers" / "alpha.md").write_text(f"# Alpha\n\nA part. <!-- {g4} -->\n", encoding="utf-8")
        out, p = batch({"do": "remove", "id": g4, "reason": "Wrongly created: x"})
        expect("a batch that removes a record is written beside a document that cannot be read, and names the parts of the others",
               card(g4)["state"] == "removed" and f"names a record this run removed: papers/alpha.md:3 (a document's part) — {g4}" in out)
        latin.unlink()
        (root / "papers" / "alpha.md").write_text("# Alpha\n", encoding="utf-8")
        qh = card(new(["question", "Answered by hand"]))
        qh.path.write_text(qh.path.read_text(encoding="utf-8").replace("answered_by: null", f"answered_by:\n- {g3}").replace("state: open", "state: answered"),
                           encoding="utf-8")
        expect("flow balance is printed where a record holds a list for its answered_by", "## Findings" in txt(["balance"]))

    # the bare `stated`
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
        (root / "doc").mkdir()
        (root / "doc" / "one.md").write_text("# One\n\n## A\n\nText.\n", encoding="utf-8")
        cfg = Config(root)
        day = "2027-01-02"

        def go(argv, ok=True):
            rc, payload = dispatched(cfg, argv, today=day, as_json=True, quiet=True)
            expect(" ".join(argv[:2]) + (" refused" if not ok else ""), (rc == 0) == ok)
            if (rc == 0) != ok:
                for pr in payload["problems"]:
                    print("      ", pr["code"], pr.get("path") or pr.get("id"), pr["msg"])
            return payload

        new = lambda argv: go(argv)["created"][0]
        card = lambda i: load_all(cfg)[i]
        said = lambda p: [x["msg"] for x in p["problems"]]
        items = lambda i: card(i)["evidence"]
        q = new(["question", "Told?"])
        old = new(["finding", "An older record", "--evidence", "stated:doc/one.md#a"])
        closing = lambda: next(x for x in text_of(cfg, ["check"], day=day).splitlines() if x.startswith("flow check: "))
        expect("the check's closing line says nothing of bare items where there are none", "with no reference" not in closing())
        f = new(["finding", "The client said the page is in Times", "--evidence", "stated", "--answers", q])
        expect("the bare `stated` is an evidence item a finding is minted with", items(f) == ["stated"] and card(q)["answered_by"] == f)
        expect("the check's closing line counts one bare item, and coverage.stated_bare under --json",
               ", 1 stated item with no reference;" in closing() and go(["check"])["coverage"]["stated_bare"] == 1)
        form = ", ".join(cfg.forms)
        for item in ("stated:", "Stated", "reference"):
            expect(f"planted: `{item}` is no item, and the refusal says so",
                   said(go(["finding", "x", "--evidence", item], ok=False))[0].endswith(
                       f"no form: an item is form:target, or `stated` alone, the form one of {form} (`flow doctor` names the prefix an older item takes)"))
        expect("planted: a finding with no evidence is still refused",
               said(go(["finding", "x"], ok=False)) == ["a finding takes --evidence FORM:TARGET, one item or more (`stated` alone where there is no reference), "
                                                       "or --compose ID ID…, the findings it is made of"])
        go(["evidence", f, "stated"], ok=False)  # no item twice
        go(["evidence", f, "stated:doc/one.md#a"])
        go(["evidence", f, "--retire", "stated", "--reason", "sourced"])
        expect("evidence adds beside the bare item and retires it", items(f) == ["stated:doc/one.md#a"])
        go(["evidence", f, "--replace", "stated:doc/one.md#a", "stated"])
        expect("evidence --replace takes an item to the bare word", items(f) == ["stated"])
        go(["evidence", f, "--replace", "stated", "reference:doc/one.md"])
        expect("evidence --replace takes the bare word to an item", items(f) == ["reference:doc/one.md"])
        (root / "r.jsonl").write_text(json.dumps({"id": f, "evidence": ["stated"]}) + "\n", encoding="utf-8")
        go(["evidence", "--from", str(root / "r.jsonl")])
        (root / "r.jsonl").write_text(json.dumps({"id": f, "old": "stated", "new": "stated:doc/one.md#a"}) + "\n", encoding="utf-8")
        go(["evidence", "--replace-from", str(root / "r.jsonl")])
        (root / "r.jsonl").write_text(json.dumps({"id": f, "old": "stated:doc/one.md#a", "new": "stated"}) + "\n", encoding="utf-8")
        go(["evidence", "--replace-from", str(root / "r.jsonl")])
        expect("evidence --from and --replace-from take the bare word", items(f) == ["reference:doc/one.md", "stated"])
        (root / "r.jsonl").write_text(json.dumps({"id": f, "old": "stated", "reason": "sourced"}) + "\n", encoding="utf-8")
        go(["evidence", "--retire-from", str(root / "r.jsonl")])
        expect("evidence --retire-from takes the bare word", items(f) == ["reference:doc/one.md"])
        go(["evidence", f, "--replace", "reference:doc/one.md", "stated"])
        g = new(["finding", "Made of both", "--compose", f, old])
        expect("--compose carries the bare item", items(g) == ["stated", "stated:doc/one.md#a"])
        go(["evidence", "--move", "stated:doc/one.md", "stated:doc/one.md"], ok=False)
        (root / "doc" / "one.md").rename(root / "doc" / "uno.md")
        go(["evidence", "--move", "stated:doc/one.md", "stated:doc/uno.md"])
        expect("evidence --move leaves the bare item alone", items(g) == ["stated", "stated:doc/uno.md#a"] and items(f) == ["stated"])
        (root / "doc" / "uno.md").rename(root / "doc" / "one.md")
        go(["evidence", "--move", "stated:doc/uno.md", "stated:doc/one.md"])
        expect("find --form stated lists a finding on the bare item",
               f in [x["id"] for x in go(["find", "--form", "stated", "--only"])["records"]])
        h = new(["finding", "Two bare and sourced", "--evidence", "stated"])
        expect("the check's closing line counts the bare items", ", 3 stated items with no reference;" in closing())
        idx = cfg.index.read_text(encoding="utf-8")
        shown = text_of(cfg, ["show", f], day=day)
        about = text_of(cfg, ["about", f], day=day)
        expect("the index, show and about take a finding on the bare item", f"`{f}`" in idx and "stated" in shown and f in about)
        expect("artifacts, find --refers and Rested on most name no path for the bare item",
               not any(x["path"] == "stated" for x in go(["artifacts"])["artifacts"]) and not go(["find", "--refers", "stated"])["records"]
               and go(["balance"])["rested_most"] == [{"path": "doc/one.md", "findings": 2, "forms": ["stated"]}])
        both = new(["finding", "Bare beside a target", "--evidence", "stated", "stated:doc/one.md#a"])
        found = go(["balance"])["findings"]
        expect("a finding on `stated` alone has no reference only where every item is the bare word",
               both in found["stated_alone"] and both not in found["stated_unreferenced"] and h in found["stated_unreferenced"])
        plan = root / "plan.jsonl"
        go(["forms", "--drop", "stated", "--plan", str(plan)])
        expect("forms --drop stated --plan runs over the bare item", plan.is_file())
        (root / "rows.jsonl").write_text(json.dumps({"do": "finding", "title": "By a row", "summary": "S.", "evidence": ["stated"]}) + "\n", encoding="utf-8")
        p = go(["batch", str(root / "rows.jsonl")])
        expect("a batch row takes the bare item", items(p["created"][0]) == ["stated"])
        go(["split", f, "--plan", str(root / "split.jsonl")])
        expect("a split's plan holds the bare item", '"stated"' in (root / "split.jsonl").read_text(encoding="utf-8"))
        go(["report", "freeze"])
        was = card(old).path.read_bytes()
        go(["check"])
        go(["doctor", "--fix"])
        new(["finding", "Another mint", "--evidence", "stated"])
        expect("an older record is byte for byte as it was after flow check, flow doctor --fix and another mint", card(old).path.read_bytes() == was)
        (root / "flow.toml").write_text(re.sub(r'(?m)^forms = .*$', 'forms = ["reference"]', (root / "flow.toml").read_text(encoding="utf-8"), count=1), encoding="utf-8")
        cfg = Config(root)
        expect("planted: a project whose forms lack stated refuses the bare item",
               any("outside [evidence] forms" in m or "form 'stated'" in m for m in said(go(["finding", "x", "--evidence", "stated"], ok=False))))
        e = new(["finding", "Let in", "--evidence", "stated", "--exception", "The person said so."])
        expect("and takes it with --exception", items(e) == ["stated"])

        text = " ".join(init_instructions(root).split())
        expect("the paragraphs for a project's instructions say the records hold no decision, after the item on the records' directory",
               "`flow.toml` binds the names. - The records hold the research and the work around it, and no decision: a finding is a result that says under "
               "which conditions or parameters something is or was true, or gave which numbers, so that the findings taken out of this project still stand. "
               "A decision of the person's is no record, since it may change and a finding does not: a standing rule is written in this file, a decision with "
               "its reasons in the place this project keeps them (named here: its decision records, a document of its own, or this file), and only a decision "
               "on where the research goes becomes a goal or a direction, on the person's word. - A record's state changes" in text)
        expect("the comment init writes over [evidence] says stated may stand alone",
               "# The forms a finding's evidence takes, each item `form:target`, the finding's trust the forms it carries; `stated`\n# may also stand alone, and it holds no ruling."
               in (root / "flow.toml").read_text(encoding="utf-8"))


def section_39():
    # `flow reflow --under`, the bindings held to their types, and `flow log add`'s note on a session line
    with tempfile.TemporaryDirectory() as tmp:
        for name, cases in (("under", under_cases), ("types", type_cases), ("note", note_cases)):
            root = Path(tmp) / name
            root.mkdir()
            cases(root)


def under_cases(root):
    today = "2026-09-25"
    do_init(root, build_parser().parse_args(["init"]))
    (root / "library.toml").write_text('[entries]\ndocuments = ["doc/*.md"]\n', encoding="utf-8")
    (root / "doc").mkdir()
    paper, draft = root / "doc" / "paper.md", root / "refs.md"
    body = "# Paper\n\n## Body\n\nOne sentence.\n\n## References\n\nOld, A. 2001. An old paper. J. Old 1, 2.\n\n## Appendix\n\nMore.\n"
    entries = "Ada, A. 2020. A title of a paper. Journal of Things 3, 1-9.\n\nBell, B. 2021. Another title. Annals of Stuff 4, 10-19.\n"

    def reflow(*more, dest=paper):
        rc, p = dispatch(Config(root), ["reflow", "--as", str(dest), str(draft), *more], today=today, as_json=True, quiet=True)
        return rc, p

    said = lambda rc_p: rc_p[1]["problems"][0]["msg"]
    paper.write_text(body, encoding="utf-8")
    draft.write_text(entries, encoding="utf-8")
    expect("planted: where something follows the references, reflow --as splits a draft's reference entries",
           [x["code"] for x in reflow()[1]["problems"]] == ["REFLOW", "REFLOW"])
    rc, p = reflow("--under", "References")
    expect("reflow --under keeps a draft's reference entries whole at the end of the section, and says where the draft stands",
           rc == 0 and not p["problems"] and "; markdownlint " in p["coverage"]
           and (p["coverage"].endswith(f"markdownlint as at {paper}, the draft at the end of its section 'References'")
                or p["coverage"].endswith("markdownlint ABSENT, so the draft is not linted")))
    expect("reflow --under writes nothing", paper.read_text(encoding="utf-8") == body and sorted(x.name for x in paper.parent.iterdir()) == ["paper.md"])
    rc_p = reflow("--under", "## References")
    expect("planted: --under with the `#` marks is refused, exit 2",
           rc_p[0] == 2 and said(rc_p) == "--under takes the heading's words without its `#` marks, not '## References'")
    rc_p = reflow("--under", "X")
    expect("planted: --under a heading DEST has not is refused, exit 2", rc_p[0] == 2 and said(rc_p) == f"{paper} has no heading 'X'")
    rc_p = reflow("--under", "references")
    expect("planted: --under matches the heading's words exactly", rc_p[0] == 2 and said(rc_p) == f"{paper} has no heading 'references'")
    paper.write_text("# P\n\n## Notes\n\nA.\n\n## Else\n\n## Notes\n\nB.\n", encoding="utf-8")
    rc_p = reflow("--under", "Notes")
    expect("planted: --under a heading that occurs twice is refused with its lines, exit 2",
           rc_p[0] == 2 and said(rc_p) == f"{paper} has the heading 'Notes' 2 times, at lines 3, 9: --under takes a heading that stands once")
    for argv in (["reflow", "--check", str(paper), "--under", "Notes"], ["reflow", "--write", str(paper), "--under", "Notes"]):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            try:
                rc = dispatch(Config(root), argv, today=today, as_json=False, quiet=True)[0]
            except SystemExit as e:
                rc = e.code
        expect(f"planted: --under with {argv[1]} is a usage error, exit 2", rc == 2 and "flow reflow: error: --under HEADING goes with --as DEST DRAFT" in err.getvalue())
    fenced = "# Paper\n\n```text\n## References\n```\n"
    paper.write_text(fenced, encoding="utf-8")
    rc_p = reflow("--under", "References")
    expect("planted: a heading inside a code fence is no heading", rc_p[0] == 2 and said(rc_p) == f"{paper} has no heading 'References'")
    paper.write_text(fenced + "\n## References\n\nOld, A. 2001. An old paper. J. Old 1, 2.\n\n## Appendix\n\nMore.\n", encoding="utf-8")
    expect("a heading inside a code fence is not counted beside the real one", reflow("--under", "References")[0] == 0)
    commented = "# Paper\n\n<!--\n## References\n-->\n\n`<!--` opens a comment.\n\n## References <!-- the list -->\n\nOld, A. 2001.\n\n## Appendix\n"
    paper.write_text(commented, encoding="utf-8")
    expect("planted: a heading inside an HTML comment is none, and a `<!--` in a code span opens none",
           under_heading(paper, "paper", "References") == (commented.split("\n\n## Appendix")[0], "## Appendix", 13))
    paper.write_text("# Paper\n\n<!--\n## Hidden\n-->\n", encoding="utf-8")
    rc_p = reflow("--under", "Hidden")
    expect("planted: --under a heading that is commented out alone is refused", rc_p[0] == 2 and said(rc_p) == f"{paper} has no heading 'Hidden'")
    paper.write_text("Paper\n=====\n\nReferences\n----------\n\nOld, A. 2001.\n\nAppendix\n--------\n\nMore.\n", encoding="utf-8")
    expect("--under takes a setext heading, and the next one ends its section",
           reflow("--under", "References")[1]["coverage"].count("at the end of its section 'References'") == bool(shutil.which("markdownlint"))
           and under_heading(paper, "paper", "References") == ("Paper\n=====\n\nReferences\n----------\n\nOld, A. 2001.", "Appendix\n--------\n\nMore.", 9))
    if not shutil.which("markdownlint"):
        print("  --  reflow --under's lint not tested: no markdownlint on PATH")
        return
    _MDLINT_STANDIN[0] = False  # the cases that test linting run the real linter
    try:
        paper.write_text("# P\n\n## References\n\nAn entry.\n\n## Appendix\n### Glued in DEST already\n\nMore.\n", encoding="utf-8")
        draft.write_text("A clean draft.\n", encoding="utf-8")
        rc, p = reflow("--under", "References")
        expect("planted: reflow --under reports none of DEST's own violations below the draft as new", rc == 0 and not p["problems"])
        draft.write_text("A line.\n### A heading glued to it\n", encoding="utf-8")
        p = reflow("--under", "References")[1]
        expect("planted: reflow --under names a violation of the draft at the draft's own line",
               [x["path"] for x in p["problems"] if x["code"] == "MARKDOWNLINT"] == [f"{draft}:2"])
        draft.write_text("Text.\n\n## Appendix\n\nText.\n", encoding="utf-8")
        p = reflow("--under", "References")[1]
        expect("planted: a violation the draft causes below itself is named at DEST's own line",
               [(x["path"], x["msg"].split("/")[0]) for x in p["problems"]] == [(f"{paper}:7", "MD024")])
    finally:
        _MDLINT_STANDIN[0] = True


def type_cases(root):
    do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
    written = (root / "flow.toml").read_text(encoding="utf-8")
    (root / "docs").mkdir()

    def refusal(text):
        (root / "flow.toml").write_text(text, encoding="utf-8")
        try:
            Config(root)
        except Refused as e:
            return str(e)
        return None

    expect("a flow.toml as flow init writes it loads", refusal(written) is None)
    for table in ("paths", "prefixes", "hand", "question", "evidence", "library", "index"):
        got = refusal(f"{table} = 1\n")
        expect(f"planted: a scalar where [{table}] belongs is refused",
               got == f"flow.toml: `{table}` is 1, where a table belongs: write `[{table}]` and its keys under it")
    wrong = [("paths", k, "1", "a string") for k in ("records", "index", "archive", "directions", "inbox", "ranks", "log", "log_archive",
                                                     "reflow_module", "markdownlint_config")]
    wrong += [("prefixes", k, "1", "a string") for k in TYPES]
    wrong += [("prefixes", "id_width", v, "a whole number") for v in ("4.5", "true", '"x"')]
    wrong += [("hand", "agent", v, "a whole number") for v in ('""', "false", "true", "4.5", "inf", "[]", '"x"')]
    wrong += [("question", "sizes", v, "a string or a list of strings") for v in ("1", "[1]")]
    wrong += [("evidence", k, "1", "a string") for k in ("probes", "row_id")]
    wrong += [("evidence", k, v, "a string or a list of strings") for k in ("forms", "offered", "statement_words") for v in ("1", "[1]")]
    wrong += [("library", "command", v, "a string or a list of strings") for v in ("1", "[1]")]
    wrong += [("index", k, v, "a whole number") for k in ("recent_findings", "oldest_ideas") for v in ('"x"', "4.5", "true")]
    wrong += [("paths", k, "false", "a string") for k in ("log", "log_archive", "reflow_module", "markdownlint_config")]
    for table, key, value, belongs in wrong:
        got = refusal(f"[{table}]\n{key} = {value}\n")
        shown = json.dumps(tomllib.loads(f"k = {value}")["k"])
        expect(f"planted: [{table}] {key} = {value} is refused",
               got == f"flow.toml: `[{table}] {key}` is {shown}, where {belongs} belongs")
    expect("planted: a NUL in a path is refused, the runs directory's too",
           refusal('[paths]\nrecords = "a\\u0000b"\n') == 'flow.toml: `[paths] records` is "a\\u0000b", where a path with no NUL character belongs'
           and refusal('[paths]\nruns = "a\\u0000b"\n') == 'flow.toml: `[paths] runs` is "a\\u0000b", where a path with no NUL character belongs')
    expect("a key of the project's own under [paths] is not read", refusal('[paths]\nnotes = "a\\u0000b"\nmore = 1\n') is None)
    expect("planted: a log that is a directory is refused",
           refusal('[paths]\nlog = "."\n') == """flow.toml: `[paths] log` is ".", where a file's path, not a directory's, belongs"""
           and refusal('[paths]\nlog = "docs"\n') == """flow.toml: `[paths] log` is "docs", where a file's path, not a directory's, belongs""")
    expect("a whole number written as a string loads as the number it is, and an empty log binds none",
           refusal('[prefixes]\nid_width = "5"\n[hand]\nagent = " 4 "\nowner = "1_0"\n[index]\nrecent_findings = "3"\n[paths]\nlog = ""\n') is None
           and Config(root).id_width == 5)
    expect("a whole number written 4.0 loads, and one string for [question] sizes is one size",
           refusal('[prefixes]\nid_width = 4.0\n[hand]\nagent = 4.0\n[index]\nrecent_findings = 3.0\n[question]\nsizes = "large"\n') is None
           and (Config(root).id_width, Config(root).sizes) == (4, ("large",)))
    own = (("[paths]\nruns = 1\n", "is not a directory of the project"), ("card = 1\n", "[card] is a table of"), ("read = 1\n", "[read] is a table of"),
           ("documents = 1\n", "[documents] is a table of"), ('[index]\ndue_within = "x"\n', "is not a number of days"),
           ("[kit]\nrelease = 1\n", "is no release tag"), ("reflow = 1\n", "[reflow] is a table"), ("roles = 1\n", "[roles] is a table of tables"),
           ("tiers = 1\n", "[tiers] is a table of tables"), ("[evidence]\nresolvers = 1\n", "[evidence.resolvers] is a table of"),
           ('[hand]\ncommon = "x"\n', "common deck"))
    for text, words in own:
        got = refusal(text)
        expect(f"a key with a refusal of its own keeps it: {text.strip()!r}", got is not None and words in got and "belongs" not in got)
    for table in ("task", "finding"):
        (root / "flow.toml").write_text(f"{table} = 1\n{written}", encoding="utf-8")
        for argv in (["doctor"], ["doctor", "--fix"]):
            rc, p = dispatch(Config(root), argv, today=today, as_json=True, quiet=True)
            expect(f"planted: {' '.join(argv)} refuses a scalar where an older model's [{table}] belongs, exit 2",
                   rc == 2 and p["problems"][0]["msg"] == f"flow.toml: `{table}` is 1, where a table belongs: `[{table}]` is an older model's, so delete the line")
        expect(f"flow check reads no [{table}]", dispatch(Config(root), ["check"], today=today, as_json=True, quiet=True)[0] == 0)
    (root / "flow.toml").write_text(written + "\n[finding]\nstatuses = 1\n", encoding="utf-8")
    rc, p = dispatch(Config(root), ["doctor"], today=today, as_json=True, quiet=True)
    expect("planted: doctor refuses an older model's statuses that is no list, exit 2",
           rc == 2 and p["problems"][0]["msg"] == "flow.toml: `[finding] statuses` is 1, where a list of strings belongs")
    (root / "flow.toml").unlink()
    try:
        do_init(root, build_parser().parse_args(["init", "--log", "docs"]))
        got = None
    except Refused as e:
        got = str(e)
    expect("planted: flow init refuses a log that is a directory, writing no flow.toml",
           got == """flow.toml: `[paths] log` is "docs", where a file's path, not a directory's, belongs""" and not (root / "flow.toml").exists())


def note_cases(root):
    today = "2026-09-25"
    do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
    (root / "LOG.md").write_text("# Log\n", encoding="utf-8")
    entry = root / "entry.md"
    session = "abcd1234-0000"
    held = {k: os.environ.get(k) for k in ("RESEARCH_KIT_STATE", "CLAUDE_CODE_SESSION_ID")}
    os.environ["RESEARCH_KIT_STATE"] = str(root / "state")
    os.environ["CLAUDE_CODE_SESSION_ID"] = session
    try:
        (root / "state").mkdir()
        spool = root / "state" / f"{session}.jsonl"
        said_by = lambda model, at: json.dumps({"event": "self", "time": f"2026-09-25T{at}:00Z", "session": session, "agent": None,
                                                "model": model, "effort": "high", "harness": "claude-code", "harness_version": "2.1.358"})
        spool.write_text(said_by("m-one", "09:00") + "\n", encoding="utf-8")
        cfg = Config(root)
        old = session_line(cfg, session, read_spool(session))

        def add(*lines, flags=(), ok=True, day=today):
            entry.write_text(f"## {day} — work\n\n**State.** Nothing in flight.\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                rc = dispatch(cfg, ["log", "add", str(entry), *flags], today=today, as_json=False, quiet=False)[0]
            if (rc == 0) != ok:
                expect("log add in the note's cases " + ("runs" if ok else "is refused"), False)
            return [x for x in err.getvalue().splitlines() if x.startswith("flow: note")]

        expect("log add says nothing of the line flow run line prints now", add(old) == [])
        spool.write_text(said_by("m-one", "09:00") + "\n" + said_by("m-two", "14:55") + "\n", encoding="utf-8")
        now = session_line(cfg, session, read_spool(session))
        note = [f"flow: note — the entry's session line is not what `flow run line` prints now, which is: {now}"]
        expect("planted: log add notes a session line from before the model changed, and writes the entry",
               now != old and add(old) == note and old in (root / "LOG.md").read_text(encoding="utf-8"))
        expect("and notes it in an entry that closes with --freeze", add(old, flags=("--freeze",)) == note)
        expect("planted: one stale line beside the current one is noted", add(now, "", old) == note)
        expect("planted: a line whose count of runs or whose version moved is noted", add(now.replace("0 pending", "1 pending")) == note)
        expect("no note for the current line", add(now) == [])
        expect("no note for the current line with a sentence after it on the same line", add(now + " Then more.") == [])
        expect("no note for a line of another session", add(old.replace("abcd1234", "0badf00d")) == [])
        expect("no note for a sentence that only names the session", add("Session abcd1234 did the port.") == [])
        expect("no note for a line inside a code fence", add("```text", old, "```", "", now) == [])
        expect("no note for a line in a list item", add("- " + old) == [])
        expect("no note for a line inside an HTML comment", add("<!--", old, "-->", "", now) == [])
        expect("no note for a refused entry", add(old, ok=False, day="2026-09-26") == [])
        os.environ["CLAUDE_CODE_SESSION_ID"] = "feed0000-0000"
        expect("no note for a session with no spool", add(old, "", "Session feed0000: x.") == [])
        os.environ.pop("CLAUDE_CODE_SESSION_ID")
        expect("no note where the session is unknown", add(old) == [])
        os.environ["CLAUDE_CODE_SESSION_ID"] = session
        cfg.runs = None
        expect("no note where no record of runs is kept", add(old) == [])
    finally:
        for k, v in held.items():
            os.environ.pop(k, None) if v is None else os.environ.update({k: v})


def section_40():
    # `flow find` in pages, by evidence file and with summaries; `flow run list --reads`
    with tempfile.TemporaryDirectory() as tmp:
        for name, cases in (("pages", pages_cases), ("groups", groups_cases), ("reads", reads_cases)):
            root = Path(tmp) / name
            root.mkdir()
            do_init(root, build_parser().parse_args(["init"]))
            cases(root)


def pages_cases(root):
    today = "2026-09-25"
    cfg = Config(root)
    (root / "doc").mkdir()
    for name in ("a", "b", "c", "d"):
        (root / "doc" / f"{name}.md").write_text(f"# {name}\n\n## One\n\nText.\n", encoding="utf-8")
    js = lambda argv: dispatched(cfg, argv, today=today, as_json=True, quiet=True)
    tx = lambda argv: text_of(cfg, argv, day=today).splitlines()
    mk = lambda title, *items: js(["finding", title, "--summary", f"Summary of {title}.", "--evidence", *items])[1]["created"][0]
    probe = mk("Probe", "reference:doc/a.md#one", "reference:doc/b.md")
    again = mk("Again", "reference:doc/a.md")
    tie = mk("Tie", "reference:doc/d.md", "reference:doc/c.md#one")
    told = mk("Told", "stated")
    ids = lambda argv: [x["id"] for x in js(argv)[1]["records"]]
    row = lambda i, title, tail="": f"{i} | {'stated' if title == 'Told' else 'reference'} | {title}{tail}"  # the forms, a finding's standing
    base = ["find", "--type", "finding"]
    plain = tx(base)
    expect("with none of the four flags the rows and the closing line are as they were",
           plain == [row(probe, "Probe"), row(again, "Again"), row(tie, "Tie"), row(told, "Told"), "4 record(s)"]
           and all("group" not in x for x in js(base)[1]["records"]) and not {"from", "next", "total"} & set(js(base)[1]))
    grouped = tx([*base, "--by-evidence"])
    expect("--by-evidence: a heading a file, the largest group first then by name, `#` parts cut, each finding once under the largest of its "
           "groups, by name where they are equal, `(also: …)` naming the rest, and the bare item a group of its own",
           grouped == ["doc/a.md — 2 finding(s)", row(probe, "Probe", " (also: doc/b.md)"), row(again, "Again"),
                       "doc/c.md — 1 finding(s)", row(tie, "Tie", " (also: doc/d.md)"),
                       "stated, with no reference — 1 finding(s)", row(told, "Told"), "4 record(s)"])
    got = js([*base, "--by-evidence"])[1]
    expect("--by-evidence under --json: the records in the order printed, each with `group` and `summary`, and no paging key",
           [(x["id"], x["group"], x["summary"]) for x in got["records"]][:2] == [(probe, "doc/a.md", "Summary of Probe."), (again, "doc/a.md", "Summary of Again.")]
           and got["records"][-1]["group"] == "stated, with no reference" and "total" not in got)
    expect("--summaries: the summary under each row, indented by two spaces",
           tx([*base, "--summaries"])[:4] == [row(probe, "Probe"), "  Summary of Probe.", row(again, "Again"), "  Summary of Again."])
    goal = js(["goal", "A goal"])[1]["created"][0]
    bare = tx(["find", "--id", goal, "--summaries"])
    expect("--summaries: a record with none prints no line, and `summary` is null under --json",
           len(bare) == 2 and bare[1] == "1 record(s)" and js(["find", "--id", goal, "--summaries"])[1]["records"][0]["summary"] is None)
    expect("--budget under a row's length prints one row", tx([*base, "--budget", "1"]) == [row(probe, "Probe"), "rows 1 to 1 of 4; the next page: --from 2"])
    two = len(row(probe, "Probe")) + len(row(again, "Again")) + 2
    expect("a page ends before the row that would pass the budget",
           tx([*base, "--budget", str(two)])[-1] == "rows 1 to 2 of 4; the next page: --from 3"
           and tx([*base, "--budget", str(two - 1)])[-1] == "rows 1 to 1 of 4; the next page: --from 2")
    expect("the last page says no next one", tx([*base, "--from", "3"]) == [row(tie, "Tie"), row(told, "Told"), "rows 3 to 4 of 4"])
    expect("a page that starts inside a group opens with its heading",
           tx([*base, "--by-evidence", "--from", "2", "--budget", "1"]) == ["doc/a.md — 2 finding(s)", row(again, "Again"), "rows 2 to 2 of 4; the next page: --from 3"])
    first, last = js([*base, "--budget", "1"])[1], js([*base, "--from", "4"])[1]
    expect("under --json a page carries `from`, `next`, null on the last, and `total`, its records alone, each with `summary`",
           (first["from"], first["next"], first["total"]) == (1, 2, 4) and (last["from"], last["next"], last["total"]) == (4, None, 4)
           and [x["id"] for x in last["records"]] == [told] and last["records"][0]["summary"] == "Summary of Told.")
    expect("a search that finds none in pages says so", tx([*base, "--grep", "zzzz", "--budget", "9"]) == ["0 record(s)"]
           and js([*base, "--grep", "zzzz", "--from", "1"])[1]["next"] is None)
    words = tx([*base, "--words", "summary", "--from", "2", "--budget", "1"])
    expect("--words in pages: its counts, then the page's line", words[-2].startswith("4 record(s) hold the words") and words[-1] == "rows 2 to 2 of 4; the next page: --from 3")
    refused = lambda argv: (lambda rc, p: p["problems"][0]["msg"] if rc else None)(*js(argv))
    for argv, why in (([*base, "--from", "5"], "--from 5: past the last of 4 row(s)"), ([*base, "--from", "0"], "--from 0"),
                      ([*base, "--budget", "0"], "--budget 0"), (["find", "--by-evidence"], "--by-evidence is read of the findings"),
                      ([*base, "--by-evidence", "--by-value"], "--by-value by their value"), ([*base, "--by-evidence", "--words", "x"], "--words by how")):
        expect(f"planted: {' '.join(argv)} is refused", why in str(refused(argv)))
    for n in range(12):
        js(["finding", f"Long {n}", "--summary", "A long summary. " * 20, "--evidence", "stated"])
    total = 16
    expect("--budget not given is `[read] budget`, 14000 where unset", tx([*base, "--from", "1"])[-1] == f"rows 1 to {total} of {total}")
    toml = root / "flow.toml"
    toml.write_text(re.sub(r"(?m)^budget = 14000", "budget = 2000", toml.read_text(encoding="utf-8")), encoding="utf-8")
    cfg = Config(root)
    paged = tx([*base, "--summaries", "--from", "1"])
    expect("--budget not given follows `[read] budget`", cfg.read_budget == 2000 and "the next page" in paged[-1]
           and paged == tx([*base, "--summaries", "--budget", "2000"]) and paged != tx([*base, "--summaries", "--budget", "14000"]))
    expect("and without a paging flag nothing is cut", len(ids(base)) == total and tx(base)[-1] == f"{total} record(s)")


def groups_cases(root):
    cfg = Config(root)
    (root / "doc").mkdir()
    for name in ("a", "b", "z"):
        (root / "doc" / f"{name}.md").write_text(f"# {name}\n\n## One\n\nText.\n", encoding="utf-8")
    js = lambda argv: dispatched(cfg, argv, today="2026-09-25", as_json=True, quiet=True)
    mk = lambda title, *items: js(["finding", title, "--summary", "S.", "--evidence", *items])[1]["created"][0]
    two = mk("Two", "reference:doc/b.md", "reference:doc/z.md")
    z1, z2 = mk("Z1", "reference:doc/z.md"), mk("Z2", "reference:doc/z.md#one")
    low = mk("Low", "reference:doc/a.md")
    p1, p2 = mk("P1", "peer-reviewed:smith2020#a"), mk("P2", "peer-reviewed:smith2020#b")
    got = text_of(cfg, ["find", "--type", "finding", "--by-evidence"], day="2026-09-25").splitlines()
    expect("--by-evidence: the largest group before a name that sorts first, a finding under its file most findings name and not the first by "
           "name, a library key cut at its `#`, and one heading a group",
           [x if not x.startswith("finding-") else x.split(" | ")[0] for x in got]
           == ["doc/z.md — 3 finding(s)", two, z1, z2, "smith2020 — 2 finding(s)", p1, p2, "doc/a.md — 1 finding(s)", low, "6 record(s)"]
           and got[1].endswith(" (also: doc/b.md)"))
    words = text_of(cfg, ["find", "--words", "z1 z2 low", "--top", "2", "--from", "2"], day="2026-09-25").splitlines()
    expect("--words in pages counts the rows of --top, and says what --top left out",
           words[-2:] == ["3 record(s) hold the words: 0 in the title, 0 in the summary, 0 in the body, 3 hold some; the first 2 shown: --top 3",
                          "rows 2 to 2 of 2"])


def reads_cases(root):
    cfg = Config(root)
    (root / "doc.md").write_text("# D\n", encoding="utf-8")
    go = lambda argv, day: dispatched(cfg, argv, today=day, as_json=True, quiet=True)
    tx = lambda argv: text_of(cfg, argv, day="2026-09-25").splitlines()
    mk = lambda title: go(["finding", title, "--summary", "S.", "--evidence", "reference:doc.md"], "2026-09-01")[1]["created"][0]
    old, unflagged = mk("Old"), mk("Unflagged")
    for path in cfg.runs.iterdir():
        path.unlink()  # these two were minted before the record was kept: no writer line
    new = mk("New")
    closing = lambda n, once, more: f"{n} finding(s) read, {once} flagged once, {more} flagged twice or more"
    expect("no read: the closing line alone", tx(["run", "list", "--reads"]) == [closing(0, 0, 0)])
    read = lambda day, model, effort, *v: go(["run", "add", "--role", "second-reader", "--model", model, "--effort", effort, "--verdict", *v], day)
    read("2026-09-02", "sonnet", "medium", f"{old}:overstated:changed", f"{new}:overstated", f"{unflagged}:supported")
    read("2026-09-03", "opus", "high", f"{new}:not-supported")
    read("2026-09-04", "haiku", "low", f"{new}:supported", f"{unflagged}:could-not-check")
    go(["run", "add", "--role", "writer", "--for", new, "--model", "opus", "--effort", "high"], "2026-09-03")
    go(["run", "add", "--role", "writer", "--for", old], "2026-09-05")
    got = tx(["run", "list", "--reads"])
    expect("--reads: a line a finding, the most flagged first, its reads in the record's order with their model and effort, the mint's writer and "
           "the later lines; could-not-check is no flag",
           got == [f"{new}: 3 read(s), 2 flagged: overstated (sonnet at medium), not-supported (opus at high), supported (haiku at low); written by an unstated model, 1 rewriting(s)",
                   f"{old}: 1 read(s), 1 flagged: overstated (sonnet at medium); 1 rewriting(s)",
                   f"{unflagged}: 2 read(s), 0 flagged: supported (sonnet at medium), could-not-check (haiku at low); no writer line",
                   closing(3, 1, 1)])
    p = go(["run", "list", "--reads"], "2026-09-25")[1]
    one = p["reads"][0]
    expect("--reads under --json: the key `reads`, each read and each writer's line with its keys",
           set(one) == {"id", "flagged", "reads", "writers"} and (one["id"], one["flagged"]) == (new, 2) and "runs" not in p
           and set(one["reads"][0]) == {"date", "verdict", "changed", "model", "effort", "session", "agent"}
           and set(one["writers"][0]) == {"date", "model", "effort", "session", "agent"} and one["writers"][1]["agent"] is None
           and p["reads"][1]["reads"][0]["changed"] is True)
    go(["run", "add", "--role", "writer", "--produced", old, "--model", "sonnet", "--effort", "low"], "2026-09-05")
    expect("--reads: a writer's line that produced the finding is its mint's, wherever it stands",
           tx(["run", "list", "--reads"])[1].endswith("; written by sonnet at low, 1 rewriting(s)"))
    expect("--since narrows the reads and the writers' lines",
           tx(["run", "list", "--reads", "--since", "2026-09-04"])
           == [f"{unflagged}: 1 read(s), 0 flagged: could-not-check (haiku at low); no writer line since 2026-09-04",
               f"{new}: 1 read(s), 0 flagged: supported (haiku at low); no writer line since 2026-09-04", closing(2, 0, 0)])
    later = tx(["run", "list", "--reads", "--since", "2026-09-02"])
    expect("--since: a finding with an earlier writer's line is not said to have none, and the rewritings are those since that day",
           later[0].endswith("supported (haiku at low); 1 rewriting(s) since 2026-09-02")
           and later[1].endswith("; written by sonnet at low, 1 rewriting(s) since 2026-09-02"))
    read("2026-09-06", "opus", "low", f"{new}:supported", "--session", "other-session")
    expect("--session: what is said of the writer's lines names the session they were narrowed to",
           tx(["run", "list", "--reads", "--session", "other-session"])[0]
           == f"{new}: 1 read(s), 0 flagged: supported (opus at low); no writer line of session other-session")
    for flag in ("--sum", "--count"):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            try:
                rc = dispatch(cfg, ["run", "list", "--reads", flag], today="2026-09-25", as_json=False, quiet=True)[0]
            except SystemExit as e:
                rc = e.code
        expect(f"planted: --reads with {flag} is refused", rc == 2 and "not allowed with argument" in err.getvalue())
    expect("planted: --reads takes no --role", go(["run", "list", "--reads", "--role", "writer"], "2026-09-25")[0] == 1)
    cfg.runs = None
    expect("--reads where no record of runs is kept: one line, exit 0",
           tx(["run", "list", "--reads"]) == [unbound_runs(cfg)] and go(["run", "list", "--reads"], "2026-09-25")[0] == 0)


def section_41():
    # the flow's small faults: the freeze report's rows, a batch's shared lines, a move in a removed finding, a text where a
    # file is asked, the roles in `run add --help`, `block --replace`, `set --from`'s row, a restated card's show
    with tempfile.TemporaryDirectory() as tmp:
        for name, cases in (("faults", fault_cases), ("report", report_row_cases), ("second-read", second_read_cases)):
            root = Path(tmp) / name
            root.mkdir()
            do_init(root, build_parser().parse_args(["init", "--log", "LOG.md"]))
            cases(root)


def refusal_of(cfg, argv):
    """The words of the refusal of a command, "" where it was not refused."""
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        _, p = dispatched(cfg, argv, today="2026-09-25", as_json=True, quiet=True)
    return "" if p["ok"] else p["problems"][0]["msg"] if p.get("problems") else p["refused"][0]["msg"]


def fault_cases(root):
    cfg = Config(root)
    (root / "doc").mkdir()
    (root / "doc" / "old.md").write_text("# Old\n\n## One\n\nText.\n", encoding="utf-8")
    (root / "doc" / "new.md").write_text("# Old\n\n## One\n\nText.\n", encoding="utf-8")
    js = lambda argv: dispatched(cfg, argv, today="2026-09-25", as_json=True, quiet=True)[1]
    tx = lambda argv: text_of(cfg, argv, day="2026-09-25")
    mk = lambda title: js(["finding", title, "--summary", "S.", "--evidence", "reference:doc/old.md#one"])["created"][0]
    standing_, removed = mk("Standing"), mk("Removed")
    js(["set", removed, "exception", "the owner, 2026-09-25: accepted as it is"])
    task = js(["task", "A card", "--summary", "S."])["created"][0]
    other = js(["task", "Another", "--summary", "S."])["created"][0]
    third = js(["task", "A third", "--summary", "S."])["created"][0]

    # a batch's lines
    rows = root / "batch.jsonl"
    rows.write_text("".join(json.dumps(x) + "\n" for x in (
        {"do": "set", "id": standing_, "field": "title", "value": "Renamed"}, {"do": "tag", "id": task, "changes": ["+a"]},
        {"do": "set", "id": standing_, "field": "summary", "value": "Said again."})), encoding="utf-8")
    got = tx(["batch", str(rows)]).splitlines()
    expect("a line several rows of a batch print in the same words is printed once, under their numbers",
           [l.split(":")[0] for l in got if f"changed {standing_} " in l] == ["rows 1, 3"] and sum(l.startswith("row 2: ") for l in got) >= 1)
    expect("a line with its indented lines is one block: blocks whose indented lines differ are each printed",
           shared_lines([{"row": 1, "lines": ["changed a", "  refers", "    x"]}, {"row": 2, "lines": ["changed a", "  refers", "    y"]},
                         {"row": 3, "lines": ["changed a", "  refers", "    x"]}])
           == [(("changed a", "  refers", "    x"), [1, 3]), (("changed a", "  refers", "    y"), [2])])

    # a move in a removed finding
    js(["remove", removed, "--reason", "a copy"])
    out = tx(["evidence", "--move", "reference:doc/old.md", "reference:doc/new.md"]).splitlines()
    recs = load_all(cfg)
    expect("--move swaps the item in a removed finding too, and the closing line counts it",
           out[0].startswith("flow evidence --move: 2 item(s) swapped in 2 finding(s), 1 of them removed")
           and recs[removed]["evidence"] == ["reference:doc/new.md#one"] == recs[standing_]["evidence"])
    expect("a removed finding keeps its exception, where a standing one loses it to items of accepted forms alone",
           recs[removed]["exception"] is not None)
    (root / "doc" / "new.md").unlink()
    rows.write_text('{"old": "reference:doc/new.md", "new": "reference:doc/gone.md"}\n', encoding="utf-8")
    p = js(["evidence", "--move-from", str(rows)])
    expect("planted: a standing finding's new item must resolve, and nothing is written",
           not p["ok"] and [x["id"] for x in p["refused"]] == [standing_] and load_all(cfg)[removed]["evidence"] == ["reference:doc/new.md#one"])
    js(["remove", standing_, "--reason", "gone"])
    p = js(["evidence", "--move-from", str(rows)])
    expect("a removed finding's new item is not resolved: its evidence is history",
           p["ok"] and load_all(cfg)[removed]["evidence"] == ["reference:doc/gone.md#one"])
    (root / "doc" / "old.md").write_text("# Old\n", encoding="utf-8")

    # a text where a file is asked
    text = "The probe runs on the other machine now, and its output is the same as before."
    for argv, flag, batch in ((["make", task, "--resolution", text], "--resolution", True), (["note", task, "--body", text], "--body", True),
                              (["note", task, "--body", "two\nlines"], "--body", True), (["batch", text], "FILE", False),
                              (["set", "--from", text], "--from", False), (["evidence", "--from", text], "--from", False),
                              (["evidence", "--replace-from", text], "--replace-from", False), (["evidence", "--retire-from", text], "--retire-from", False),
                              (["evidence", "--move-from", text], "--move-from", False), (["crosscheck", "--from", text], "--from", False),
                              (["log", "add", text], "FILE", False), (["reflow", "--as", "LOG.md", text], "DRAFT", False),
                              (["note", task, "--body", "word " * 200], "--body", True)):
        why = refusal_of(cfg, argv)
        given = argv[-1]
        expect(f"a text where {argv[0]} {flag} asks a file: the refusal, and the value not printed whole ({len(given)} characters)",
               why.startswith(f"{flag} takes a file's path, and what was given reads as text ({len(given)} characters, opening \"") and given not in why
               and why.endswith("write it to a file" + (", or use a row of flow batch, which takes the text" if batch else "")))
    expect("the opening quoted is the first characters on one line",
           'opening "The probe runs on the other ma…")' in refusal_of(cfg, ["note", task, "--body", text.replace("on the", "on\nthe")]))
    (root / "a body.md").write_text("Words.\n", encoding="utf-8")
    expect("a file whose name holds a space is a file",
           refusal_of(cfg, ["note", task, "--body", str(root / "a body.md")]) == "")
    expect("a value with no space that names no file is the refusal of a file not found, as before",
           refusal_of(cfg, ["note", task, "--body", "missing.md"]) == "body file not found: missing.md")

    # a row of set --from
    rows.write_text(json.dumps({"id": task, "title": "t"}) + "\n", encoding="utf-8")
    expect("set --from's refusal says the row's form",
           js(["set", "--from", str(rows)])["refused"][0]["msg"] == 'the row has no "field": a row is {"id", "field", "value"}, a field a row')

    # block --replace
    block = lambda *more: ["block", third, *more]
    expect("--replace on a card not blocked is a plain block, with no note",
           js(block("--replace", "--on", task, "--reason", "one"))["ok"] and "block " not in load_all(cfg)[third].body)
    why = refusal_of(cfg, block("--on", other, "--reason", "two"))
    expect("the refusal of a block on a blocked card names --replace", f'`flow block {third} --replace --on X --reason "REASON"`' in why)
    expect("planted: --replace with --add is refused", refusal_of(cfg, block("--add", "--replace", "--on", other, "--reason", "two")) == "block takes --add or --replace, not both")
    expect("planted: --replace that changes nothing is refused", "nothing to change" in refusal_of(cfg, block("--replace", "--on", task, "--reason", "one")))
    js(["block", third, "--add", "--on", other, "--reason", "one"])
    expect("planted: the same items in another order are no change",
           "nothing to change" in refusal_of(cfg, block("--replace", "--on", other, task, "--reason", "one")))
    js(["unblock", third, "--on", other])
    js(["park", third, "--reason", "set down", "--revival", "a day"])
    p = dispatched(cfg, block("--replace", "--on", other, "--reason", "two"), today="2026-09-27", as_json=True, quiet=True)[1]
    r = load_all(cfg)[third]
    expect("--replace: the items and the reason replaced, the block's date and the park kept, a dated note saying what it read",
           p["ok"] and r["blocked_by"] == {"date": "2026-09-25", "on": [other], "reason": "two"} and r["parked"]["reason"] == "set down"
           and f"2026-09-27 — block replaced; the reason read: one; the items read: {task}" in r.body)

    # a restated card
    first = "A card, as it was first said: a long sentence of it."
    (root / "s.md").write_text(first + "\n", encoding="utf-8")
    js(["restate", other, "--body", str(root / "s.md")])
    (root / "s.md").write_text("Shorter.\n", encoding="utf-8")
    js(["restate", other, "--body", str(root / "s.md"), "--note", "cut"])
    said = f"restated; cut; it read: (the earlier statement, {len(first)} characters: flow show {other} --all)"
    shown, whole = tx(["show", other]), tx(["show", other, "--all"])
    expect("flow show says an earlier statement by its length, and --all prints it", said in shown and first not in shown and first in whole)
    expect("flow show --json holds it whole", first in js(["show", other])["body"])
    js(["note", other, "--body", mint_body])
    expect("the note after a shortened one stays set apart by a blank line", said + "\n\n2026-09-25 — note:" in tx(["show", other]))
    cfg.read_budget = 300
    cut = tx(["show", other, "--budget", "5000"])
    expect("flow show under --budget says it by its length too", said in cut and first not in cut)
    # the roles in `run add --help`
    (root / "flow.toml").write_text((root / "flow.toml").read_text(encoding="utf-8") + '\n[roles.auditor]\noutcomes = ["clean"]\n', encoding="utf-8")
    help_ = subprocess.run([sys.executable, str(Path(__file__).with_name("flow.py")), "--root", str(root), "run", "add", "--help"],
                           capture_output=True, text=True, encoding="utf-8").stdout
    table = (Path(__file__).parent.parent / "references" / "runs.md").read_text(encoding="utf-8")
    cells = {c[1]: c[2:4] for c in ([x.strip().replace("`", "") for x in l.split("|")] for l in table.split("\n") if l.startswith("| `"))
             if c[1] in RUN_ROLES}
    expect("run add --help ends with the roles, the kit's as runs.md's table says them and the project's own",
           set(cells) == set(RUN_ROLES) and help_.rstrip("\n").endswith(
               "\n".join(f"  {n}: {cells[n][0]}; outcomes: {cells[n][1]}" for n in RUN_ROLES) + "\n  auditor: a role of [roles], the project's own; outcomes: clean"))
    toml = (root / "flow.toml").read_text(encoding="utf-8")
    (root / "flow.toml").write_text(toml.replace('["clean"]', '"clean"'), encoding="utf-8")
    broken = subprocess.run([sys.executable, str(Path(__file__).with_name("flow.py")), "--root", str(root), "run", "add", "--help"],
                            capture_output=True, text=True, encoding="utf-8")
    expect("where flow.toml does not read, the help lists the kit's roles and fails nothing",
           broken.returncode == 0 and "\n  other: " in broken.stdout and "auditor" not in broken.stdout)
    (root / "flow.toml").write_text(toml, encoding="utf-8")
    expect("the refusal of a name that is no role says how one is bound", "`[roles.NAME]` in flow.toml" in refusal_of(cfg, ["role", "judge"]))


def second_read_cases(root):
    if not shutil.which("git"):
        print("  --  the freeze report's second read not tested: git is not on PATH")
        return
    cfg = Config(root)
    (root / "doc.md").write_text("# D\n", encoding="utf-8")
    js = lambda argv, day="2026-09-01": dispatched(cfg, argv, today=day, as_json=True, quiet=True)[1]
    g = lambda *argv: subprocess.run(["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false",
                                      "-c", "core.hooksPath=/dev/null", *argv], cwd=root, capture_output=True, text=True)
    report = lambda *more: text_of(cfg, ["report", "freeze", *more], day="2026-09-02").splitlines()
    data = lambda: js(["report", "freeze"], "2026-09-02")
    item = lambda lines: [l for l in lines if l.startswith("- the second read")]
    mint = lambda n, ev="reference:doc.md": js(["finding", f"Finding {n}", "--summary", "S.", "--evidence", ev])["created"][0]
    (root / "note.md").write_text("Opened the page.\n", encoding="utf-8")
    read = lambda f, by, day="2026-09-01": js(["crosscheck", f, "--by", by, "--body", str(root / "note.md")], day)
    reworded = lambda f: js(["set", f, "summary", "Said in other words."], "2026-09-02")
    a, b, d, e, noted = (mint(n) for n in ("a", "b", "d", "e", "noted"))
    machine = mint("machine", "stated")
    by_hand = mint("by hand")
    read(d, "one reader")
    read(e, "one reader")
    (root / "LOG.md").write_text("## 2026-09-01 — seeded\n\n**State.** Seeded.\n", encoding="utf-8")
    expect("with no base the second read is the agent's, and `unread` null",
           item(report()) == ["- the second read: AGENT: the answer"] and data()["unread"] is None)
    g("init", "-q")
    g("add", "-A")
    g("commit", "-q", "-m", "base")
    lines = report()
    expect("where no finding lacks a read the item says so with no mark, after the session's four, and `unread` is empty",
           item(lines) == ["- the second read: no finding new or reworded since the base lacks one"] and data()["unread"] == []
           and lines.index(item(lines)[0]) == lines.index(f"- {SESSION_STEPS[-1]}: AGENT: the answer") + 1 and data()["checklist"] == list(SESSION_STEPS))
    for f in (a, b, machine, noted):
        reworded(f)
    path = next(root.rglob(f"{by_hand}*.md"))
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\nA line written by hand.\n", encoding="utf-8")
    (root / "note.md").write_text("A remark of the person's.\n", encoding="utf-8")
    js(["note", noted, "--body", str(root / "note.md")], "2026-09-02")
    (root / "note.md").write_text("Read again.\n", encoding="utf-8")
    read(b, "another reader", "2026-09-02")
    read(d, "another reader")
    (root / "note.md").write_text("Read once more.\n", encoding="utf-8")
    read(e, "one reader")
    cfg.resolvers["stated"] = (["x"], "the case's own")  # a form a command resolves: machine-checked
    fresh = mint("fresh")
    cells = {l.split("|")[1].strip(" `"): l.split("|")[4].strip() for l in report() if l.startswith("| `finding")}
    got = data()
    want = sorted([a, noted, fresh])
    expect("the item names the new and reworded findings with no read, a machine-checked one and one read after its words left out",
           item(report()) == [f"- the second read: 3 finding(s) new or reworded since the base carry no read, {', '.join(want)}: "
                              "AGENT: read in this freeze, or why each was not"] and got["unread"] == want)
    expect("a single row of a reworded summary reads its kind of change, and a row with a note's clause keeps it",
           cells[a] == "title or summary changed" and cells[noted] == "A remark of the person's")
    expect("a single row whose change no named kind covers leaves its clause the agent's",
           cells[by_hand] == "AGENT: what happened" and {"kind": "other", "count": 1, "ids": [by_hand]} in got["finding_groups"])
    kinds = {x["kind"]: x["ids"] for x in got["finding_groups"]}
    expect("a finding read again, by another reader or by the same on the same day, is `crosscheck written` and no `a note added`",
           kinds["crosscheck written"] == sorted([b, d, e]) and not {b, d, e} & set(kinds.get("a note added", [])))
    del cfg.resolvers["stated"]
    expect("a finding of no machine-checked form is counted", data()["unread"] == sorted([a, noted, fresh, machine]))
    more = [mint(f"more {n}") for n in range(8)]
    ids = sorted([a, noted, fresh, machine, *more])
    expect("more than ten ids are cut, with a count and the flag that lists each",
           item(report()) == [f"- the second read: 12 finding(s) new or reworded since the base carry no read, {', '.join(ids[:10])} and 2 more (`flow report freeze --all` lists each): "
                              "AGENT: read in this freeze, or why each was not"])
    expect("--all prints every id, and `unread` holds all of them",
           item(report("--all")) == [f"- the second read: 12 finding(s) new or reworded since the base carry no read, {', '.join(ids)}: "
                                     "AGENT: read in this freeze, or why each was not"] and data()["unread"] == ids)


def report_row_cases(root):
    if not shutil.which("git"):
        print("  --  the freeze report's rows not tested: git is not on PATH")
        return
    cfg = Config(root)
    (root / "doc.md").write_text("# D\n", encoding="utf-8")
    js = lambda argv, day="2026-09-01": dispatched(cfg, argv, today=day, as_json=True, quiet=True)[1]
    g = lambda *argv: subprocess.run(["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false",
                                      "-c", "core.hooksPath=/dev/null", *argv], cwd=root, capture_output=True, text=True)
    tasks = [js(["task", f"Task {n}", "--summary", "S."])["created"][0] for n in range(12)]
    findings = [js(["finding", f"Finding {n}", "--summary", "S.", "--evidence", "reference:doc.md"])["created"][0] for n in range(12)]
    for t in tasks:
        js(["draw", t, "--owner", "agent"])
        dispatched(cfg, ["make", t, "--resolution", mint_body], today="2026-09-01", as_json=True, quiet=True)
    (root / "LOG.md").write_text("## 2026-09-01 — seeded\n\n**State.** Seeded.\n", encoding="utf-8")
    g("init", "-q")
    g("add", "-A")
    g("commit", "-q", "-m", "base")
    (root / "note.md").write_text("Checked again. More words.\n", encoding="utf-8")
    js(["note", tasks[0], "--body", str(root / "note.md")], "2026-09-02")
    js(["tag", tasks[1], "+x"], "2026-09-02")
    js(["ref", tasks[2], "+" + findings[0]], "2026-09-02")
    js(["tag", findings[0], "+x"], "2026-09-02")
    js(["ref", findings[1], "+" + tasks[0]], "2026-09-02")
    js(["note", findings[2], "--body", str(root / "note.md")], "2026-09-02")
    js(["remove", findings[3], "--reason", "a copy"], "2026-09-02")
    js(["set", findings[4], "title", "Renamed"], "2026-09-02")  # its note is the change's own
    (root / "note.md").write_text("Read once more. Nothing new.\n", encoding="utf-8")
    js(["note", tasks[0], "--body", str(root / "note.md")], "2026-09-02")
    (root / "note.md").unlink()
    for n in range(23):
        (root / f"f{n:02}.txt").write_text("x\n", encoding="utf-8")
    report = lambda *more: text_of(cfg, ["report", "freeze", *more], day="2026-09-02").splitlines()
    few = report()
    cells = {l.split("|")[1].strip(): [x.strip() for x in l.split("|")[3:5]] for l in few if l.startswith("| `task")}
    expect("a card closed at the base and closed now says the newest note it gained, else what of its links changed",
           cells == {f"`{tasks[0]}`": ["done → done", "Read once more"], f"`{tasks[1]}`": ["done → done", "tags changed"],
                     f"`{tasks[2]}`": ["done → done", "references changed"]})
    p = js(["report", "freeze"], "2026-09-02")
    kinds = {x["kind"]: x["ids"] for x in p["finding_groups"]}
    expect("a finding's kinds name references, tags and a note; a change's own note is no `a note added`, and `other` is left for the rest",
           kinds.get("tags changed") == [findings[0]] and kinds.get("references changed") == [findings[1]]
           and kinds.get("a note added") == [findings[2]] and kinds.get("title or summary changed") == [findings[4]] and "other" not in kinds)
    expect("the files' list is cut with the flag that lists each", "- and 3 more: flow report freeze --all lists each" in few)
    every = report("--all")
    expect("--all lists every file", sum(l.startswith("- `f") for l in every) == 23 and not any("more: flow report" in l for l in every))
    for t in tasks[3:10]:
        js(["note", t, "--body", mint_body], "2026-09-03")
    ten = report()
    expect("ten such cards have a row each", sum(l.startswith("| `task") for l in ten) == 10 and not any("closed card" in l for l in ten))
    for t in [*tasks[:3], tasks[10]]:
        js(["note", t, "--body", mint_body], "2026-09-03")
    js(["tag", tasks[11], "+y"], "2026-09-03")
    for f in findings[5:]:
        js(["tag", f, "+x"], "2026-09-03")
    js(["tag", findings[2], "+x"], "2026-09-03")
    many = report()
    expect("more than ten such cards are one row a kind, and no row of their own",
           "| 11 closed cards | a note added | unchanged |  |" in many and "| 2 closed cards | tags changed | unchanged |  |" in many
           and "| 1 closed card | references changed | unchanged |  |" in many and not any(l.startswith("| `task") for l in many))
    expect("the row of removed findings reads standing → removed", "| 1 finding | removed | standing → removed |  |" in many)
    expect("--all lists each closed card", sum(l.startswith("| `task") for l in report("--all")) == 12)


SECTIONS = [section_01, section_02, section_03, section_04, section_05, section_06, section_07, section_08, section_09, section_10, section_11, section_12, section_13, section_14, section_15, section_16, section_17, section_18, section_19, section_20, section_21, section_22, section_23, section_24, section_25, section_26, section_27, section_28, section_29, section_30, section_31, section_32, section_33, section_34, section_35, section_36, section_37, section_38, section_39, section_40, section_41, lambda: staged_selftest(expect), latex_selftest]


# the seconds of the sections that take two or more, as measured on 2026-12-23; they only deal the sections out evenly
SECONDS = {section_01: 18, SECTIONS[-1]: 11, section_08: 8, section_30: 6, section_16: 4, section_24: 3, section_03: 3, section_36: 3, section_07: 2}


def shares(n):
    """The sections dealt into `n` shares, the longest first and each to the share that has the least so far."""
    out = [[0, []] for _ in range(n)]
    for section in sorted(SECTIONS, key=lambda s: -SECONDS.get(s, 0.4)):
        least = min(out, key=lambda x: x[0])
        least[0] += SECONDS.get(section, 0.4)
        least[1].append(section)
    return [x[1] for x in out]


def selftest_run():
    """Every section, or, after `--selftest K/N`, the Kth of N shares of them, so that N processes run them all at once."""
    global mint_body
    word = "".join(sys.argv[sys.argv.index("--selftest") + 1:][:1]) if "--selftest" in sys.argv else ""
    k, n = 1, 1
    if "/" in word:  # a word with a slash asks for a share: one that is none is refused, never read as the whole run
        share = re.fullmatch(r"([1-9])/([1-9])", word)
        if not share or int(share[1]) > int(share[2]):
            print(f"--selftest {word}: not a share K/N with 1 <= K <= N <= 9", file=sys.stderr)
            return 2
        k, n = int(share[1]), int(share[2])
    shows = show_text
    ran = []  # the sections this run really ran, by number: the kit's tests add up the shares' lines
    held = {k: os.environ.pop(k, None) for k in ("RESEARCH_KIT_STATE", "CLAUDE_CODE_SESSION_ID")}
    spools = tempfile.TemporaryDirectory()  # no case reads or writes the person's spool, or records a run under the session it runs in
    os.environ["RESEARCH_KIT_STATE"] = spools.name
    _MDLINT_STANDIN[0] = True  # the linter's stand-in, but in the cases that test linting (they say so, and are skipped where markdownlint is not on PATH)
    globals()["show_text"] = recording_show
    try:
        with tempfile.TemporaryDirectory() as bodies:  # the file a case's mint takes as its body where the case gives none, outside every tree
            mint_body = str(Path(bodies) / "mint-body.md")
            Path(mint_body).write_text("A body, written first.\n", encoding="utf-8")
            for section in shares(n)[k - 1]:
                section()
                ran.append(SECTIONS.index(section) + 1)
    finally:
        _MDLINT_STANDIN[0] = False
        globals()["show_text"] = shows
        spools.cleanup()
        os.environ.pop("RESEARCH_KIT_STATE", None)
        os.environ.update({k: v for k, v in held.items() if v is not None})
    if k == 1:  # once over the shares
        held = {m: sorted(SECTIONS.index(s) for share in shares(m) for s in share) for m in (1, 2, 3, 4)}
        named = {v for name, v in globals().items() if re.fullmatch(r"section_\d+", name)}
        expect("the shares of 1, 2, 3 and 4 hold every section once, and every section is listed",
               named <= set(SECTIONS) and all(len(shares(m)) == m and held[m] == list(range(len(SECTIONS))) for m in held))
    over_prints = [x for x in shown_prints if x[1] > x[2]]
    # that the prints were recorded at all: every share of four or fewer holds a section that prints
    recorded = len(shown_prints) > 20 and bool(over_prints) if n == 1 else bool(shown_prints) or n > 4
    expect("every `flow show` print of the selftest's trees is within its budget but for the floor case, where the parts always printed with the statement's first line are over it",
           all(x[3] for x in over_prints) and recorded)
    print(f"flow selftest: ran sections {' '.join(map(str, sorted(ran)))} of {len(SECTIONS)}")
    print(f"flow selftest: markdownlint started {_MDLINT_STATS[0]} time(s), {_MDLINT_STATS[1]:.1f} s spent in it")
    print(f"flow selftest: {'OK' if not failures else str(len(failures)) + ' FAILED: ' + '; '.join(failures)}")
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
        gitc = ["git", "-c", "user.name=flow", "-c", "user.email=flow@selftest", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
        g = lambda *argv: subprocess.run(gitc + list(argv), cwd=repo, capture_output=True, text=True)
        body = Path(tmp).resolve() / "mint-body.md"  # a mint of a card is refused without one, and it is no file of the repository
        body.write_text("A body, written first.\n", encoding="utf-8")
        f = lambda *argv: subprocess.run([sys.executable, __file__, *argv, *(["--body", str(body)] if argv[0] in CARDS else [])], cwd=repo, capture_output=True, text=True, env=dict(os.environ, TMPDIR=str(scratch)))
        g("init", "-q")
        f("init")
        for title in ("first", "second"):
            f("task", title, "--summary", f"the {title} task")
        f("rank", "task-0001", "1")
        f("rank", "task-0002", "2")
        (repo / ".gitignore").write_text("build/\n", encoding="utf-8")
        g("add", "-A")
        g("commit", "-q", "-m", "the records")
        ok("--staged passes a clean tree as the check does, its output the check's own and no path of the checkout in it",
               f("check", "--staged").stdout == f("check").stdout and f("check", "--staged").returncode == 0 and str(scratch) not in f("check", "--staged").stdout)
        # (a) a card minted and ranked first: the ranks file and the index change, unstaged, the new card untracked, no tracked record touched
        f("task", "third", "--summary", "the third task")
        f("rank", "task-0003", "1", "--insert")
        stat = g("status", "--short").stdout
        ok("an untracked card ranked first changes the ranks file and the index, unstaged, and no tracked record",
               "?? records/tasks/task-0003-third.md" in stat and " M records/RANKS.md" in stat and " M records/INDEX.md" in stat
               and "task-0001-first.md" not in stat and "task-0002-second.md" not in stat, stat)
        g("stash", "push", "-q")  # what the hook runner does: the unstaged changes of tracked files set aside, the untracked left
        plain, staged = f("check"), f("check", "--staged")
        g("stash", "pop", "-q")
        ok("planted: the tree a hook runner leaves, an untracked card beside the old ranks file and index, fails the plain check",
               plain.returncode == 1 and "V11" in plain.stdout, plain.stdout)
        ok("the index passes `check --staged` there: the untracked card is no part of the commit, 2 records",
               staged.returncode == 0 and "flow check: 2 records" in staged.stdout and "0 problem(s)" in staged.stdout, staged.stdout + staged.stderr)
        g("add", "-A")
        g("commit", "-q", "-m", "the third")
        # (b) a closed task's file moved to the archive, unstaged: the old path deleted, the new one untracked
        f("draw", "task-0001", "--owner", "agent")
        g("add", "-A")
        g("commit", "-q", "-m", "drawn")
        (repo / "resolution.md").write_text("Done: the first task is made.\n", encoding="utf-8")
        made = f("make", "task-0001", "--resolution", "resolution.md")
        stat = g("status", "--short").stdout
        ok("a closed task's move to the archive is, in the tree, a deletion and an untracked file",
               made.returncode == 0 and " D records/tasks/task-0001-first.md" in stat and "?? records/archive/task-0001-first.md" in stat, made.stdout + made.stderr + stat)
        g("stash", "push", "-q")
        plain, staged = f("check"), f("check", "--staged")
        g("stash", "pop", "-q")
        ok("planted: the archived file and the restored one in the tree a hook runner leaves are one id twice, a failed plain check",
               plain.returncode == 1 and "duplicate id task-0001" in plain.stdout + plain.stderr, plain.stdout)
        ok("the index passes `check --staged` there, and nothing of the checkout is left in the output",
               staged.returncode == 0 and "0 problem(s)" in staged.stdout and str(repo) not in staged.stderr, staged.stdout + staged.stderr)
        g("add", "-A")
        g("commit", "-q", "-m", "made")
        # (c) a staged record that breaks a rule fails, whatever the working tree holds
        ranks_file = repo / "records" / "RANKS.md"
        good = ranks_file.read_text(encoding="utf-8")
        ranks_file.write_text(good + "- task-0002\n", encoding="utf-8")
        g("add", "records/RANKS.md")
        ranks_file.write_text(good, encoding="utf-8")
        plain, staged = f("check"), f("check", "--staged")
        ok("the working tree is sound while the staged ranks file is not: the plain check passes, `check --staged` fails on what is staged, with the paths the project's",
               plain.returncode == 0 and staged.returncode == 1 and "V14" in staged.stdout and "the ranks file names task-0002 twice" in staged.stdout
               and str(scratch) not in staged.stdout, plain.stdout + staged.stdout)
        ok("a failure says to reproduce it with `flow check --staged`, the plain check reading another tree",
               "to reproduce: `flow check --staged` at the project root" in staged.stdout, staged.stdout)
        g("reset", "-q")
        # (c2) an unstaged change of the ranks file: the working tree names a card that is no record, the index holds the sound list
        ranks_file.write_text(good + "- task-9999\n", encoding="utf-8")
        plain, staged = f("check"), f("check", "--staged")
        ok("an unstaged change of the ranks file fails the plain check and not `check --staged`, which reads the ranks file from the index",
               plain.returncode == 1 and "the ranks file names task-9999, which is no record" in plain.stdout
               and staged.returncode == 0 and "0 problem(s)" in staged.stdout, plain.stdout + staged.stdout)
        ranks_file.write_text(good, encoding="utf-8")
        # (d) a path git ignores is read from the working tree, a tracked path from the index only, an untracked one not at all
        (repo / "build").mkdir()
        (repo / "build" / "out.csv").write_text("a,b\n", encoding="utf-8")
        (repo / "kept.csv").write_text("a,b\n", encoding="utf-8")
        g("add", "kept.csv")
        for target in ("build/out.csv", "kept.csv"):
            made = f("finding", f"finds {target}", "--summary", "a finding", "--evidence", f"reference:{target}")
            ok(f"a finding names {target} as evidence", made.returncode == 0, made.stdout + made.stderr)
        g("add", "-A")
        g("commit", "-q", "-m", "the findings")
        (repo / "loose.csv").write_text("a,b\n", encoding="utf-8")
        loose = f("finding", "finds loose", "--summary", "a finding", "--evidence", "reference:loose.csv")
        g("add", "records")
        ok("a finding names an untracked path, which is there to the plain check", loose.returncode == 0 and f("check").returncode == 0, loose.stdout + loose.stderr)
        staged = f("check", "--staged")
        ok("planted: an evidence line naming an untracked, unignored path is not found by `check --staged`",
               staged.returncode == 1 and "loose.csv is not in the tree" in staged.stdout, staged.stdout + staged.stderr)
        g("reset", "-q")
        (repo / "kept.csv").unlink()
        staged = f("check", "--staged")
        ok("a tracked path is read from the index only: kept.csv gone from the tree, still staged, is found; the ignored build/out.csv is found in the tree",
               staged.returncode == 0 and "0 problem(s)" in staged.stdout, staged.stdout + staged.stderr)
        (repo / "build" / "out.csv").unlink()
        staged = f("check", "--staged")
        ok("planted: an ignored file gone from the working tree is not found",
               staged.returncode == 1 and "build/out.csv is not in the tree" in staged.stdout, staged.stdout + staged.stderr)
        (repo / "build" / "out.csv").write_text("a,b\n", encoding="utf-8")
        ok("`check --staged` leaves the ignored file where it was, and no checkout behind",
           (repo / "build" / "out.csv").read_text(encoding="utf-8") == "a,b\n" and not list(scratch.glob("staged-*")), [p.name for p in scratch.glob("staged-*")])
        # (e) a path marked with `git add -N` is in the index and in no commit: left out, and named on the standard error
        (repo / "kept.csv").write_text("a,b\n", encoding="utf-8")  # (d) deleted it, and a finding names it
        g("add", "-A")
        g("commit", "-q", "-m", "the loose end")
        counted = f("check").stdout.splitlines()[-1]
        f("task", "marked", "--summary", "the marked task")
        card = next((repo / "records" / "tasks").glob("*-marked.md"))
        name = card.relative_to(repo).as_posix()
        g("add", "-N", name)
        said = f"not checked: 1 path(s) marked with `git add -N`, which no commit holds until they are added: {name}\n"
        staged = f("check", "--staged")
        ok("`check --staged` leaves out a card marked with `git add -N`, counts the committed ones alone and names it on the standard error, exit 0",
           staged.returncode == 0 and staged.stdout.splitlines()[-1] == counted and staged.stderr == said, staged.stdout + staged.stderr)
        staged = f("check", "--staged", "--json")
        ok("under --json the answer is one object, the line on the standard error", staged.returncode == 0 and json.loads(staged.stdout)["ok"] and staged.stderr == said,
           staged.stdout + staged.stderr)
        card.unlink()
        staged = f("check", "--staged")
        ok("a marked card that was then deleted from the working tree is left out and named too",
           staged.returncode == 0 and staged.stdout.splitlines()[-1] == counted and staged.stderr == said, staged.stdout + staged.stderr)
        g("reset", "-q")
        empty = repo / "records" / "tasks" / "task-0099-empty.md"
        empty.write_text("", encoding="utf-8")
        g("add", "records/tasks/task-0099-empty.md")
        staged = f("check", "--staged")
        ok("planted: a file staged empty is read and fails", staged.returncode == 1 and "task-0099-empty.md" in staged.stdout and "not checked" not in staged.stderr,
           staged.stdout + staged.stderr)
        g("rm", "-q", "--cached", "records/tasks/task-0099-empty.md")
        empty.unlink()
        (repo / "link").symlink_to("kept.csv")
        g("add", "-N", "link")
        staged = f("check", "--staged")
        ok("a marked symlink, which the checkout cannot make, is left out and named too",
           staged.returncode == 0 and staged.stderr.endswith("until they are added: link\n"), staged.stdout + staged.stderr)
        g("reset", "-q")
        (repo / "link").unlink()
        # (f) the project in a folder of the repository: a marked path is named from the project's root, one outside it not at all
        outer = Path(tmp).resolve() / "outer"
        (outer / "project").mkdir(parents=True)
        og = lambda *argv: subprocess.run(gitc + list(argv), cwd=outer, capture_output=True, text=True)
        of = lambda *argv: subprocess.run([sys.executable, __file__, *argv], cwd=outer / "project", capture_output=True, text=True, env=dict(os.environ, TMPDIR=str(scratch)))
        og("init", "-q")
        of("init")
        og("add", "-A")
        og("commit", "-q", "-m", "a project")
        (outer / "beside.txt").write_text("words\n", encoding="utf-8")
        og("add", "-N", "beside.txt")
        staged = of("check", "--staged")
        ok("a marked path outside the project's root is not named", staged.returncode == 0 and staged.stderr == "", staged.stdout + staged.stderr)
        for n in range(4):
            (outer / "project" / f"m{n}.txt").write_text("words\n", encoding="utf-8")
            og("add", "-N", f"project/m{n}.txt")
        staged = of("check", "--staged")
        ok("marked paths are named from the project's root, three at most and the rest counted",
           staged.returncode == 0 and staged.stderr == "not checked: 4 path(s) marked with `git add -N`, which no commit holds until they are added: m0.txt, m1.txt, m2.txt and 1 more\n",
           staged.stdout + staged.stderr)
        with tempfile.TemporaryDirectory() as bare:
            r = subprocess.run([sys.executable, __file__, "--root", bare, "check", "--staged"], capture_output=True, text=True)
            ok("outside a git repository `--staged` is refused, said clearly, exit 2", r.returncode == 2, r.stdout + r.stderr)
            (Path(bare) / "flow.toml").write_text("", encoding="utf-8")
            r = subprocess.run([sys.executable, __file__, "--root", bare, "check", "--staged"], capture_output=True, text=True)
            ok("where git knows no repository the refusal names it", r.returncode == 2 and "in no git repository" in r.stderr, r.stdout + r.stderr)
