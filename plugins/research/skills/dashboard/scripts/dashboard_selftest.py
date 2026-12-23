# The selftest of dashboard.py, run by `dashboard.py --selftest` in that script's own names, which is why it imports nothing.

STUB = r'''
import json, sys
args = [a for a in sys.argv[1:] if a != "--json"]
cmd = args[0] if args else ""
SCALE = ["low", "medium", "high"]
SIZES = ["small", "medium", "large"]


def card(i, type_, state, title, summary=None, standing=None, value=None, size=None, rank=None, tags=(), place=None, lines=()):
    return {"id": "item-%03d" % i, "type": type_, "state": state, "standing": standing, "title": title, "summary": summary,
            "tags": list(tags), "rank": rank, "value": value, "size": size, "place": place,
            "lines": [{"label": a, "text": b} for a, b in lines]}


CARDS = [
    card(1, "idea", "open", "A <b> & the first", "if a < b & c > d", "held", "high", None, 1, ("t1", "t2"), "ann, 3 days",
         (("serves", "Goal one"), ("due", "2026-01-01"), ("third", "never shown"))),
    card(2, "question", "done", "second", None, None, "medium", "large", None, (), "discard pile"),
    card(3, "task", "open", "third", "a parked one", "parked", "low", "small", 4, (), "ann's deck", (("parked", "until the calibration"),)),
    card(4, "task", "open", "fourth", "a blocked one", "blocked", None, "medium", None, (), "common deck", (("waits", "item-003"),)),
    card(5, "finding", "standing", "fifth", "a finding", None),
    card(6, "goal", "open", "sixth", "a goal"),
    card(7, "direction", "open", "seventh", "a direction"),
    card(8, "paper", "open", "eighth", "a work", None, None, None, None, ("w",)),
    card(9, "gizmo", "open", "ninth", "a kind nobody knows", "odd"),
]
FACES = {"idea": "idea", "question": "question", "task": "task", "finding": "finding", "goal": "goal", "direction": "direction",
         "paper": "work"}
DECL = {"idea": {"word": "Idea", "sign": "bulb", "colour": "violet"}, "question": {"word": "Question", "sign": "query", "colour": "blue"},
        "task": {"word": "Task", "sign": "check", "colour": "teal"}, "finding": {"word": "Finding", "sign": "gem", "colour": "brick"},
        "goal": {"word": "Goal", "sign": "flag", "colour": "ink"}, "direction": {"word": "Direction", "sign": "compass", "colour": "bronze"},
        "work": {"word": "Work", "sign": "book", "colour": "slate"}}
if cmd == "pages":
    out = {"ok": True, "pages": {"component": "stub", "protocol": 1, "workspace": "Research", "faces": DECL, "title": "Stub", "mount": "/stub", "home": "/stub/table",
        "nav": [{"label": "Table", "path": "/stub/table"}, {"label": "Open", "path": "/stub/list?state=open"}, {"label": "Stub", "path": "/stub"},
                {"label": "Check", "path": "/stub/check"}],
        "card": {"id": "id", "title": "title", "summary": "summary", "tags": "tags", "rank": "rank", "label": "type", "faces": FACES,
                 "standing": ["standing", "state"], "place": "place", "lines": "lines", "link": "/stub/r/{id}",
                 "meters": [{"label": "value", "field": "value", "scale": SCALE, "kinds": ["idea", "question", "task"], "frame": True},
                            {"label": "effort", "field": "size", "scale": SIZES, "kinds": ["question", "task"]}]},
        "links": [{"pattern": r"\bitem-\d{3}\b", "path": "/stub/r/{0}"}, {"pattern": r"lib:([a-z0-9]+)(?:#([a-z0-9]+))?", "path": "/lib/{1}#{2}"}],
        "routes": [
            {"path": "/stub", "view": "markdown", "run": ["index"], "field": "text", "title": "Stub"},
            {"path": "/stub/table", "view": "table", "run": ["table"], "field": "zones", "params": ["top"], "list": "/stub/list", "title": "Table"},
            {"path": "/stub/list", "view": "list", "run": ["find"], "params": [{"name": "state", "choices": ["open", "done"]}, "tag"], "flags": ["ranked", "held"],
             "words": "q", "columns": ["id", "state", "title"], "link": {"column": "id", "path": "/stub/r/{id}"}, "title": "Items"},
            {"path": "/stub/r/{id}", "view": "record", "run": ["show", "{id}"], "title": "{id}", "fields": "records.0", "body": "body",
             "hide": ["id", "secret.path"], "hrefs": {"doi": "https://doi.org/{}", "url": "{}"},
             "sections": [{"field": "links", "title": "Links", "as": "refs"}, {"field": "backlinks", "title": "Back", "as": "refs"},
                          {"field": "sites", "title": "Sites", "as": "sites"}]},
            {"path": "/stub/h/{id}", "view": "record", "run": ["show", "{id}"], "title": "{id}", "fields": "records.0", "heading": "label", "hide": ["label"]},
            {"path": "/stub/lines", "view": "lines", "run": ["state"], "field": "lines", "title": "Lines"},
            {"path": "/stub/odd", "view": "gizmo", "run": ["state"], "field": "lines", "title": "Odd"},
            {"path": "/stub/tables", "view": "tables", "title": "Tables", "tables": [{"title": "T", "run": ["cands"], "field": "rows", "columns": ["a", "b"]}]},
            {"path": "/stub/check", "view": "check", "run": ["check"], "title": "Check"}]}}
elif cmd == "index":
    out = {"ok": True, "text": "# Index\n\nSee item-001 and lib:jen1990#lemma here.\n"}
elif cmd == "find":
    recs = list(CARDS)
    if "--state" in args:
        recs = [r for r in recs if r["state"] == args[args.index("--state") + 1]]
    if "--ranked" in args:
        recs = recs[:1]
    if "words" in args:
        recs = []
    out = {"ok": True, "records": recs, "total": len(CARDS), "next": 5 if len(recs) == len(CARDS) else None}
elif cmd == "table":
    out = {"ok": True, "zones": [
        {"kind": "hand", "owner": "ann", "title": "ann's hand", "count": 2, "note": "2 of 3", "room": 1, "find": {"held": True, "owner": "ann"},
         "cards": [CARDS[0], CARDS[2]]},
        {"kind": "hand", "owner": "bot", "title": "bot's hand", "count": 1, "note": "1 held, no limit", "room": None, "find": {"held": True, "owner": "bot"},
         "cards": [CARDS[3]]},
        {"kind": "board", "owner": None, "title": "the goals", "count": 1, "note": "1 open", "room": None, "find": {"type": "goal", "state": "open"},
         "cards": [CARDS[5]]},
        {"kind": "board", "owner": None, "title": "the directions", "count": 0, "note": "none set", "room": None, "find": {"type": "direction", "state": "open"},
         "cards": []},
        {"kind": "deck", "owner": "ann", "title": "ann's deck", "count": 0, "note": "", "room": None, "find": {"deck": "ann"}, "cards": []},
        {"kind": "deck", "owner": "bot", "title": "bot's deck", "count": 2, "note": "2 ready", "room": None, "find": {"held": True, "owner": "bot"},
         "cards": [CARDS[7]]},
        {"kind": "deck", "owner": None, "title": "the common deck", "count": 7, "note": "3 ready", "room": None, "find": {"deck": "common"},
         "cards": [CARDS[4], CARDS[8]]},
        {"kind": "pile", "owner": None, "title": "the discard pile", "count": 3, "note": "2 done, 1 answered", "room": None, "find": {"pile": "discard"}, "cards": []},
        {"kind": "pile", "owner": None, "title": "the graveyard", "count": 1, "note": "1 aborted", "room": None, "find": {"pile": "graveyard"}, "cards": []}]}
elif cmd == "show":
    hit = [c for c in CARDS if c["id"] == args[1]]
    if not hit:
        out = {"ok": False, "problems": [{"msg": args[1] + " does not exist"}]}
    else:
        rec = dict(hit[0], label="Label of one", doi="10.1/x", url=" JavaScript:alert(1)", secret={"path": "hidden", "n": 3})
        out = {"ok": True, "records": [rec],
               "body": "A body naming item-002, [a script](java\tscript:alert(2)) and [a page](https://example.org/).\n",
               "links": {"serves": [{"id": "goal-0001", "title": "Goal & more", "type": "goal"}],
                         "answers": [{"id": "task-0004", "title": "no type"}, {"id": "idea-0002", "title": "a type nobody declared", "type": "gizmo"}]},
               "backlinks": {"references": [{"id": "item-002", "title": "second <i>", "type": "task"}]},
               "sites": [{"path": "a.md", "line": 3, "text": "cites item-001"}]}
elif cmd == "state":
    out = {"ok": True, "lines": ["a.md:1: one", "a.md:2: item-002 here", "a.md:3: note-009 too"]}
elif cmd == "cands":
    out = {"ok": True, "rows": [{"a": 1, "b": "x"}]}
elif cmd == "check":
    out = {"ok": False, "problems": [{"code": "V1", "id": "item-002", "msg": "bad"}], "warnings": ["w1"], "coverage": {"records": 2, "kinds": ["a", "b"]}}
else:
    out = {"ok": False, "problems": [{"msg": "no such command"}]}
print(json.dumps(out))
'''


# the same component with no `card` and no `home`, mounted elsewhere: it renders rows, and `/` stays as it was
PLAIN = (STUB.replace('"/stub', '"/plain').replace('"links": [', '"links": [{"pattern": r"\\bnote-\\d{3}\\b", "path": "/plain/n/{0}"}, ').replace('"card":', '"nocard":').replace('"home":', '"nohome":').replace('"workspace": "Research", ', "")
         .replace('"faces": DECL, ', ""))


# a manifest of a protocol newer than this dashboard's, with a route of a view it does not know
FUTURE = PLAIN.replace('"/plain', '"/future').replace('"protocol": 1', '"protocol": 2')


# The card of each of the seven kinds as the dashboard laid it before the faces moved into the manifests, held byte for byte:
# the record of `kit_rec` and the kit's card and faces below must render to these.  Held here, a change to a face cannot go unseen.
KIT_HTML = {
    "idea": (
        '<a class="cd k-idea fg" href="/flow/r/idea-0001">'
        '<span class="band">'
        '<span class="pip" title="its place on the ranked list">2</span>'
        '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M8 1.5a4.5 4.5 0 0 0-2.5 8.2V11h5V9.7A4.5 4.5 0 0 0 8 1.5z"/>'
        '<path d="M6 12.8h4M6.8 14.5h2.4"/>'
        '</svg>'
        '<span class="cid" title="idea-0001">idea-0001</span>'
        '</span>'
        '<span class="plate">'
        '<span class="ttl">A idea &lt;x&gt;</span>'
        '</span>'
        '<span class="tl">'
        '<b>Idea</b>'
        '<i>a · b</i>'
        '</span>'
        '<span class="box">'
        '<span class="sum">summary of idea</span>'
        '<span class="lns">'
        '<span class="ln">'
        '<b>serves</b> g</span>'
        '<span class="ln">'
        '<b>due</b> d</span>'
        '</span>'
        '</span>'
        '<span class="ms">'
        '<span class="m" title="value: high">value <svg role="img" aria-label="value: high" width="36" height="12" viewBox="0 0 36 12">'
        '<path d="M6 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '<path d="M18 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '<path d="M30 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '</svg>'
        '</span>'
        '</span>'
        '<span class="foot">'
        '<span class="badge s-held">held</span>'
        '<span class="pl">ann&#x27;s hand</span>'
        '</span>'
        '</a>'
    ),
    "question": (
        '<a class="cd k-question fg" href="/flow/r/question-0001">'
        '<span class="band">'
        '<span class="pip" title="its place on the ranked list">2</span>'
        '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="8" cy="8" r="6.3"/>'
        '<path d="M6.2 6.3a1.9 1.9 0 1 1 2.8 1.7c-.6.3-1 .8-1 1.4M8 11.6v.1"/>'
        '</svg>'
        '<span class="cid" title="question-0001">question-0001</span>'
        '</span>'
        '<span class="plate">'
        '<span class="ttl">A question &lt;x&gt;</span>'
        '</span>'
        '<span class="tl">'
        '<b>Question</b>'
        '<i>a · b</i>'
        '</span>'
        '<span class="box">'
        '<span class="sum">summary of question</span>'
        '<span class="lns">'
        '<span class="ln">'
        '<b>serves</b> g</span>'
        '<span class="ln">'
        '<b>due</b> d</span>'
        '</span>'
        '</span>'
        '<span class="ms">'
        '<span class="m" title="value: high">value <svg role="img" aria-label="value: high" width="36" height="12" viewBox="0 0 36 12">'
        '<path d="M6 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '<path d="M18 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '<path d="M30 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '</svg>'
        '</span>'
        '<span class="m" title="effort: medium">effort <svg role="img" aria-label="effort: medium" width="28" height="12" viewBox="0 0 28 12">'
        '<rect x="1" y="1" width="6" height="10" rx="1.5" fill="#1d1c1a" stroke="#1d1c1a" stroke-width="1.3"/>'
        '<rect x="11" y="1" width="6" height="10" rx="1.5" fill="#1d1c1a" stroke="#1d1c1a" stroke-width="1.3"/>'
        '<rect x="21" y="1" width="6" height="10" rx="1.5" fill="none" stroke="#1d1c1a" stroke-width="1.3"/>'
        '</svg>'
        '</span>'
        '</span>'
        '<span class="foot">'
        '<span class="badge s-held">held</span>'
        '<span class="pl">ann&#x27;s hand</span>'
        '</span>'
        '</a>'
    ),
    "task": (
        '<a class="cd k-task fg" href="/flow/r/task-0001">'
        '<span class="band">'
        '<span class="pip" title="its place on the ranked list">2</span>'
        '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="2.5" y="2.5" width="11" height="11" rx="2"/>'
        '<path d="M5.2 8.3l2 2 3.6-4.3"/>'
        '</svg>'
        '<span class="cid" title="task-0001">task-0001</span>'
        '</span>'
        '<span class="plate">'
        '<span class="ttl">A task &lt;x&gt;</span>'
        '</span>'
        '<span class="tl">'
        '<b>Task</b>'
        '<i>a · b</i>'
        '</span>'
        '<span class="box">'
        '<span class="sum">summary of task</span>'
        '<span class="lns">'
        '<span class="ln">'
        '<b>serves</b> g</span>'
        '<span class="ln">'
        '<b>due</b> d</span>'
        '</span>'
        '</span>'
        '<span class="ms">'
        '<span class="m" title="value: high">value <svg role="img" aria-label="value: high" width="36" height="12" viewBox="0 0 36 12">'
        '<path d="M6 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '<path d="M18 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '<path d="M30 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '</svg>'
        '</span>'
        '<span class="m" title="effort: medium">effort <svg role="img" aria-label="effort: medium" width="28" height="12" viewBox="0 0 28 12">'
        '<rect x="1" y="1" width="6" height="10" rx="1.5" fill="#1d1c1a" stroke="#1d1c1a" stroke-width="1.3"/>'
        '<rect x="11" y="1" width="6" height="10" rx="1.5" fill="#1d1c1a" stroke="#1d1c1a" stroke-width="1.3"/>'
        '<rect x="21" y="1" width="6" height="10" rx="1.5" fill="none" stroke="#1d1c1a" stroke-width="1.3"/>'
        '</svg>'
        '</span>'
        '</span>'
        '<span class="foot">'
        '<span class="badge s-held">held</span>'
        '<span class="pl">ann&#x27;s hand</span>'
        '</span>'
        '</a>'
    ),
    "finding": (
        '<a class="cd k-finding fg" href="/flow/r/finding-0001">'
        '<span class="band">'
        '<span class="pip" title="its place on the ranked list">2</span>'
        '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M8 1.8l5.4 6.2L8 14.2 2.6 8z"/>'
        '<path d="M5.6 8L8 10.6 10.4 8"/>'
        '</svg>'
        '<span class="cid" title="finding-0001">finding-0001</span>'
        '</span>'
        '<span class="plate">'
        '<span class="ttl">A finding &lt;x&gt;</span>'
        '</span>'
        '<span class="tl">'
        '<b>Finding</b>'
        '<i>a · b</i>'
        '</span>'
        '<span class="box">'
        '<span class="sum">summary of finding</span>'
        '<span class="lns">'
        '<span class="ln">'
        '<b>serves</b> g</span>'
        '<span class="ln">'
        '<b>due</b> d</span>'
        '</span>'
        '</span>'
        '<span class="ms">'
        '<span class="m" title="value: high">value <svg role="img" aria-label="value: high" width="36" height="12" viewBox="0 0 36 12">'
        '<path d="M6 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '<path d="M18 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '<path d="M30 1l5 5-5 5-5-5z" fill="#a37410" stroke="#a37410" stroke-width="1.3"/>'
        '</svg>'
        '</span>'
        '</span>'
        '<span class="foot">'
        '<span class="badge s-held">held</span>'
        '<span class="pl">ann&#x27;s hand</span>'
        '</span>'
        '</a>'
    ),
    "goal": (
        '<a class="cd k-goal f0" href="/flow/r/goal-0001">'
        '<span class="band">'
        '<span class="pip" title="its place on the ranked list">2</span>'
        '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 14.5V2M4 2.5h7.5l-1.8 3 1.8 3H4"/>'
        '</svg>'
        '<span class="cid" title="goal-0001">goal-0001</span>'
        '</span>'
        '<span class="plate">'
        '<span class="ttl">A goal &lt;x&gt;</span>'
        '</span>'
        '<span class="tl">'
        '<b>Goal</b>'
        '<i>a · b</i>'
        '</span>'
        '<span class="box">'
        '<span class="sum">summary of goal</span>'
        '<span class="lns">'
        '<span class="ln">'
        '<b>serves</b> g</span>'
        '<span class="ln">'
        '<b>due</b> d</span>'
        '</span>'
        '</span>'
        '<span class="foot">'
        '<span class="badge s-held">held</span>'
        '<span class="pl">ann&#x27;s hand</span>'
        '</span>'
        '</a>'
    ),
    "direction": (
        '<a class="cd k-direction f0" href="/flow/r/direction-0001">'
        '<span class="band">'
        '<span class="pip" title="its place on the ranked list">2</span>'
        '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="8" cy="8" r="6.3"/>'
        '<path d="M10.6 5.4L9 9 5.4 10.6 7 7z"/>'
        '</svg>'
        '<span class="cid" title="direction-0001">direction-0001</span>'
        '</span>'
        '<span class="plate">'
        '<span class="ttl">A direction &lt;x&gt;</span>'
        '</span>'
        '<span class="tl">'
        '<b>Direction</b>'
        '<i>a · b</i>'
        '</span>'
        '<span class="box">'
        '<span class="sum">summary of direction</span>'
        '<span class="lns">'
        '<span class="ln">'
        '<b>serves</b> g</span>'
        '<span class="ln">'
        '<b>due</b> d</span>'
        '</span>'
        '</span>'
        '<span class="foot">'
        '<span class="badge s-held">held</span>'
        '<span class="pl">ann&#x27;s hand</span>'
        '</span>'
        '</a>'
    ),
    "work": (
        '<a class="cd k-work f0" href="/library/acme2021">'
        '<span class="band">'
        '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 2.5h8.5A1.5 1.5 0 0 1 13 4v9.5H4.5A1.5 1.5 0 0 1 3 12z"/>'
        '<path d="M3 12a1.5 1.5 0 0 1 1.5-1.5H13"/>'
        '</svg>'
        '<span class="cid" title="acme2021">acme2021</span>'
        '</span>'
        '<span class="plate">'
        '<span class="ttl">A work</span>'
        '</span>'
        '<span class="tl">'
        '<b>Article</b>'
        '<i>x</i>'
        '</span>'
        '<span class="box">'
        '<span class="lns">'
        '<span class="ln">'
        '<b>by</b> Acme, 2021</span>'
        '</span>'
        '</span>'
        '<span class="foot">'
        '<span class="badge s-parts">parts</span>'
        '<span class="pl">'
        '</span>'
        '</span>'
        '</a>'
    ),
}


# the card spec of the flow's and of the library's manifests, and the faces they declare
KIT_FLOW = {"id": "id", "title": "title", "summary": "summary", "tags": "tags", "rank": "rank", "label": "type",
            "faces": {t: t for t in ("idea", "question", "task", "finding", "goal", "direction")}, "standing": ["standing", "state"], "place": "place",
            "lines": "lines", "link": "/flow/r/{id}",
            "meters": [{"label": "value", "field": "value", "scale": ["low", "medium", "high"], "kinds": ["idea", "question", "task", "finding"], "frame": True},
                       {"label": "effort", "field": "size", "scale": ["small", "medium", "large"], "kinds": ["question", "task"]}]}


KIT_LIBRARY = {"id": "key", "title": "title", "tags": "tags", "label": "kind", "face": "work", "standing": ["read.grade"], "lines": "lines", "link": "/library/{key}"}


KIT_DECL = {"idea": {"word": "Idea", "sign": "bulb", "colour": "violet"}, "question": {"word": "Question", "sign": "query", "colour": "blue"},
            "task": {"word": "Task", "sign": "check", "colour": "teal"}, "finding": {"word": "Finding", "sign": "gem", "colour": "brick"},
            "goal": {"word": "Goal", "sign": "flag", "colour": "ink"}, "direction": {"word": "Direction", "sign": "compass", "colour": "bronze"},
            "work": {"word": "Work", "sign": "book", "colour": "slate"}}


def css_rules(css, media=""):
    """The stylesheet as [(media, selector, {property: value})] in its order, a block under `@media` read with its condition."""
    out, pos = [], 0
    while True:
        m = re.compile(r"\s*([^{}]+)\{").match(css, pos)
        if not m:
            return out
        depth, j = 1, m.end()
        while depth and j < len(css):
            depth += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        body, sel, pos = css[m.end():j - 1], m.group(1).strip(), j
        if sel.startswith("@media"):
            out += css_rules(body, sel)
        else:
            decls = [d.split(":", 1) for d in body.split(";") if ":" in d]
            out.append((media, sel, {k.strip(): v.strip() for k, v in decls}))


def css_of(rules, selector, media=""):
    """What the stylesheet says of one selector (under one `@media` condition), the later rule winning."""
    out = {}
    for md, sel, d in rules:
        if md == media and sel == selector:
            out.update(d)
    return out


def style_of(rules, card):
    """What the stylesheet gives a rendered card: the `.cd` rule and each `.cd.x.y` rule whose classes the card has."""
    have = set(re.match(r'<(?:a|div) class="([^"]*)"', card).group(1).split())
    out = {}
    for md, sel, d in rules:
        m = re.fullmatch(r"\.cd((?:\.[\w-]+)*)", sel)
        if not md and m and set(m.group(1).split(".")[1:]) <= have:
            out.update(d)
    return out


def contrast(a, b):
    def lum(h):
        c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def selftest_run():
    failures = []

    def expect(name, cond):
        print(f"  {'ok ' if cond else 'BAD'} {name}")
        if not cond:
            failures.append(name)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "plugin"  # one level down: a dashboard reads the plugins beside its own, and beside `tmp` stand other runs' trees
        skills = root / "skills"
        (skills / "stub").mkdir(parents=True)
        (skills / "stub" / "stub.py").write_text(STUB)
        (skills / "stub" / "component.toml").write_text('command = ["python3", "stub.py"]\nbindings = "stub.toml"\n')
        (skills / "unbound").mkdir()
        (skills / "unbound" / "component.toml").write_text('command = ["python3", "x.py"]\nbindings = "nowhere.toml"\n')
        comps = discover(root, skills=skills)
        expect("a sibling component with no bindings file is not mounted", [c.name for c in comps] == [])
        (root / "stub.toml").write_text("")
        comps = discover(root, skills=skills)
        expect("a sibling component is mounted when its bindings file exists, with this interpreter",
               [c.name for c in comps] == ["stub"] and comps[0].command[0] == sys.executable and comps[0].command[1].endswith("stub.py"))
        (root / "dashboard.toml").write_text('[[component]]\nname = "stub"\ncommand = ["python3", "skills/stub/stub.py"]\n')
        comps = discover(root, skills=skills)
        expect("dashboard.toml wins over the sibling of the same name", len(comps) == 1 and comps[0].command[1].endswith("skills/stub/stub.py"))
        (skills / "zeta").mkdir()
        (skills / "zeta" / "zeta.py").write_text(STUB)
        (skills / "zeta" / "component.toml").write_text('command = ["python3", "zeta.py"]\nbindings = "stub.toml"\n')
        (root / "dashboard.toml").write_text('[[component]]\nname = "mine"\ncommand = ["python3", "skills/stub/stub.py"]\n'
                                             '[[component]]\nname = "zeta"\ncommand = ["python3", "skills/stub/stub.py"]\n'
                                             '[[page]]\ntitle = "T"\npath = "t"\nview = "markdown"\nfile = "t.json"\n')
        comps = discover(root, skills=skills)
        expect("the kit's components are mounted before the `[[component]]` tables and the pages last, and a table naming a component of the kit stands in its place",
               [c.name for c in comps] == ["stub", "zeta", "mine", "pages"] and comps[1].command[1].endswith("skills/stub/stub.py") and comps[0].command[1].endswith("skills/stub/stub.py")
               and [c.name for c in discover(root, [["python3", "x.py"]], skills=skills)] == ["stub", "zeta", "component-1", "mine", "pages"])
        expect("`/` opens the kit's workspace, and the header lists it first, though a `[[component]]` is mounted beside it",
               Site([c.load() for c in comps[:1] + comps[2:3]]).spaces[0] == "Research" and Site(first_per_mount([c.load() for c in comps])).spaces == ["Research", "Project"]
               and respond(Site([c.load() for c in comps[:1]]), "/") == (302, "/stub/table"))
        shutil.rmtree(skills / "zeta")
        (root / "dashboard.toml").unlink()
        market = root / "cache" / "market"
        for plugin, versions in (("dash", ("0.1.0",)), ("other", ("0.9.0", "0.10.0"))):
            for v in versions:
                sk = market / plugin / v / "skills" / (plugin if plugin != "dash" else "dashboard")
                sk.mkdir(parents=True)
                if plugin != "dash":
                    (sk / "stub.py").write_text(STUB.replace("stub", "other-" + v))
                    (sk / "component.toml").write_text('command = ["python3", "stub.py"]\nbindings = "stub.toml"\n')
        comps = discover(root, skills=market / "dash" / "0.1.0" / "skills")
        expect("a sibling plugin of the marketplace cache is mounted at its newest version",
               [c.name for c in comps] == ["other"] and "/0.10.0/" in comps[0].command[1])
        checkout = root / "plugins"
        for plugin in ("dash", "lib"):
            sk = checkout / plugin / "skills" / plugin
            sk.mkdir(parents=True)
            if plugin == "lib":
                (sk / "stub.py").write_text(STUB)
                (sk / "component.toml").write_text('command = ["python3", "stub.py"]\nbindings = "stub.toml"\n')
        comps = discover(root, skills=checkout / "dash" / "skills")
        expect("a sibling plugin of a checkout is mounted", [c.name for c in comps] == ["lib"])
        decoy = root / "flat" / "decoy" / "1.0.0" / "skills" / "decoy"
        decoy.mkdir(parents=True)
        (decoy / "stub.py").write_text(STUB.replace("stub", "decoy"))
        (decoy / "component.toml").write_text('command = ["python3", "stub.py"]\nbindings = "stub.toml"\n')
        (root / "flat" / "proj" / "skills" / "dashboard").mkdir(parents=True)
        comps = discover(root / "flat" / "proj", skills=root / "flat" / "proj" / "skills")
        expect("a flat skills directory walks no marketplace: nothing two levels up is mounted", [c.name for c in comps] == [])
        (root / "dashboard.toml").write_text('[[component]]\nname = "stub"\ncommand = ["python3", "skills/stub/stub.py"]\n')
        comps = discover(root, skills=skills)
        for c in comps:
            c.load()
        site = Site(comps)
        pages = []

        def get(path, s=None):
            code, h = respond(s or site, path)
            pages.append(h)
            return code, h

        def chunk(h, ident):
            """The one card of a page that carries `ident`."""
            return next((x for x in re.split(r'(?=<(?:a|div) class="cd )', h) if f'>{ident}</span>' in x), "")

        # --- the home and the table
        code, h = respond(site, "/")
        expect("`/` goes to the home page the manifest names", code == 302 and h == "/stub/table")
        (skills / "plain").mkdir()
        (skills / "plain" / "plain.py").write_text(PLAIN)
        (skills / "plain" / "component.toml").write_text('command = ["python3", "plain.py"]\nbindings = "stub.toml"\n')
        (skills / "plain2").mkdir()
        (skills / "plain2" / "plain2.py").write_text(PLAIN.replace("/plain", "/plain2"))
        (skills / "plain2" / "component.toml").write_text('command = ["python3", "plain2.py"]\nbindings = "stub.toml"\n')
        for name, text in (("future", FUTURE), ("homed", PLAIN.replace('"nohome":', '"home":').replace('"/plain', '"/homed'))):
            (skills / name).mkdir()
            (skills / name / f"{name}.py").write_text(text)
            (skills / name / "component.toml").write_text(f'command = ["python3", "{name}.py"]\nbindings = "stub.toml"\n')
        by = {c.name: c for c in discover(root, skills=skills)}
        plain, plain2, future, homed = by["plain"].load(), by["plain2"].load(), by["future"].load(), by["homed"].load()
        expect("`/` opens the first workspace, at the home of its first component that names one: the stub's, though a component with none is mounted before it in another workspace",
               respond(Site([comps[0], plain]), "/") == (302, "/stub/table") and respond(Site([plain, comps[0]]), "/") == (302, "/plain"))
        expect("`/` goes, in a workspace of several components, to the home of the first that names one, and the components' page where none does",
               respond(Site([plain, homed]), "/") == (302, "/homed/table") and respond(Site([plain, plain2]), "/")[0] == 200)
        def lone(home):
            return respond(types.SimpleNamespace(comps=[types.SimpleNamespace(manifest={"home": home}, mount="/lone")], home=lambda: ""), "/")
        expect("`/` goes only to a home that begins with one slash and holds no backslash: `//x`, `/\\x` and `x` are refused, the component's mount instead",
               lone("/lone/table") == (302, "/lone/table") and lone("/") == (302, "/")
               and all(lone(bad) == (302, "/lone") for bad in ("//evil.example", "/\\evil.example", "/a\\b", "evil.example", "https://evil.example/", "", 7)))
        expect("with no home named, `/` stays as it was: a lone component's mount, a home page for several",
               respond(Site([plain]), "/") == (302, "/plain") and respond(Site([plain, plain2]), "/")[1].count('<section class="panel">') == 2)
        # --- the components' page and the header's link to it
        def bare(c, **over):
            c = Component(c.name, c.command, root).load()
            c.manifest = {**c.manifest, **over}
            return c
        respond(Site([comps[0], plain]), "/stub/table")
        quiet = Site([comps[0], plain])
        expect("with no problem the header is byte for byte what it was, and carries no link to the components' page",
               quiet.page("T", "x").split("<main>")[0].endswith('<body><header><nav class="in" aria-label="Dashboard"><a class="brand" href="/">Dashboard</a><span class="ws"><a href="/stub/table" aria-current="true">Research</a><a href="/plain">Stub</a></span><span class="sep">|</span><a href="/stub/table" aria-current="page">Table</a><a href="/stub/list?state=open">Open</a><a href="/stub">Stub</a><a href="/stub/check">Check</a>\n</nav></header>') and COMPONENTS not in quiet.page("T", "x") and not quiet.reports_problem())
        respond(quiet, "/plain")
        expect("the navigation of another page is as it was too", quiet.nav_html() == '<span class="ws"><a href="/stub/table">Research</a><a href="/plain" aria-current="true">Stub</a></span><span class="sep">|</span><a href="/plain/table">Table</a><a href="/plain/list?state=open">Open</a><a href="/plain" aria-current="page">Stub</a><a href="/plain/check">Check</a>')
        link = '<span class="sep">|</span><a href="/components">Problems</a>'
        sick = {"a manifest's `problems`": Site([comps[0], bare(plain, problems=["a planted problem"])]),
                "a manifest of a newer protocol": Site([comps[0], future]),
                "a component that did not answer its manifest": Site([comps[0], plain], ["bad: `pages` did not answer a manifest: nope"])}
        for what, st in sick.items():
            respond(st, "/stub/table")
            expect(f"the header's link to the components' page follows the navigation where there is {what}", st.reports_problem() and st.nav_html().endswith("</a>" + link)
                   and st.nav_html().count(link) == 1 and st.nav_html().index("Check") < st.nav_html().index("Problems"))
        code, h = respond(sick["a component that did not answer its manifest"], "/components")
        expect("the components' page is at its own path, with the component that did not answer and its reason",
               code == 200 and h.count('<section class="panel">') == 3 and "<h2>Not mounted</h2>" in h and "did not answer a manifest: nope" in h
               and respond(quiet, "/components")[0] == 200 and respond(quiet, "/components/")[0] == 200 and respond(quiet, "/components/x")[0] == 404)
        for bad in ("/components", "/components/x"):
            hold = Component("taker", [sys.executable, "-c", "pass"], root)
            hold.ask = lambda *a, bad=bad: {"ok": True, "pages": {"mount": bad, "routes": []}}
            try:
                hold.load()
                refused = ""
            except Refused as e:
                refused = str(e)
            expect(f"a component asking for {bad} is itself the problem: it is not mounted and the reason says whose the path is", "the components' page's" in refused)
        mounted, lost = load_all([Component("silent", [sys.executable, "-c", "print(1)"], root), Component("fine", plain.command, root)])
        expect("a component that does not answer is held, the others mounted, and the dashboard's page names it",
               [c.name for c in mounted] == ["fine"] and len(lost) == 1 and "`pages` did not answer a manifest" in lost[0]
               and "silent" in respond(Site(mounted, lost), "/components")[1])
        # --- a component that did not answer is asked again when the components' page is opened
        import urllib.request
        late_dir = root / "late"
        late_dir.mkdir()
        (late_dir / "late.py").write_text(PLAIN.replace('"/plain', '"/late').replace('"mount":', '"workspace": "Late space", "mount":'))
        (late_dir / "dup.py").write_text(PLAIN.replace('"/plain', '"/late'))
        (late_dir / "wrap.py").write_text("import os, subprocess, sys\nhere = os.path.dirname(os.path.abspath(__file__))\n"
                                          "if not os.path.exists(os.path.join(here, 'up')):\n    sys.stderr.write(open(os.path.join(here, 'why')).read())\n    sys.exit(3)\n"
                                          "sys.exit(subprocess.call([sys.executable, os.path.join(here, 'late.py')] + sys.argv[1:]))\n")
        (late_dir / "why").write_text("the first reason\n")
        late = Component("late", [sys.executable, str(late_dir / "wrap.py")], root)
        dup = Component("dup", [sys.executable, str(late_dir / "dup.py")], root)  # answers the mount the late one will answer, and is mounted at start-up
        stays = Component("stays", [sys.executable, "-c", "import sys; sys.stderr.write(open(sys.argv[1]).read()); sys.exit(3)", str(late_dir / "why")], root)
        order = [comps[0], late, dup, stays]
        asked = []
        def counting(c, orig):
            def ask(*a):
                if a[:1] == ("pages",):
                    asked.append(c.name)
                return orig(*a)
            return ask
        for c in order:
            c.ask = counting(c, c.ask)
        mounted0, lost0 = load_all(order)
        asked.clear()
        live = Live(order)
        code, h = live.respond("/components")
        expect("a component that did not answer at start-up is listed under Not mounted with its reason, asked again each time the page is opened, and the mounted ones are not asked",
               [c.name for c in mounted0] == ["stub", "dup"] and len(lost0) == 2 and code == 200 and h.count("<h2>Not mounted</h2>") == 2 and "exited 3: the first reason" in h
               and "asked again each time this page is opened" in h and asked == ["late", "stays"] and [c.name for c in live.site.comps] == ["stub", "dup"])
        (late_dir / "why").write_text("the second reason\n")
        code, h = live.respond("/components/")
        expect("a component that keeps failing shows its latest reason, not the first", "exited 3: the second reason" in h and "the first reason" not in h
               and h.count("<h2>Not mounted</h2>") == 2 and asked == ["late", "stays"] * 2)
        (late_dir / "up").write_text("")
        before, count = live.site, len(asked)
        for path in ("/stub/table", "/dup", "/", "/components/x", "/nowhere"):
            live.respond(path)
        expect("no other request asks a component again: a component that answers now stays unmounted until the page is opened",
               live.site is before and len(asked) == count and [c.name for c in live.site.comps] == ["stub", "dup"] and live.site.spaces == ["Research", "Stub"])
        code, h = live.respond("/components")
        expect("the page mounts a component that answers now, the first of a mount kept in start-up order, and one that still fails keeps its reason",
               code == 200 and [c.name for c in live.site.comps] == ["stub", "late"] and h.count("<h2>Not mounted</h2>") == 1 and "exited 3: the second reason" in h
               and asked[count:] == ["late", "stays"] and live.site.spaces == ["Research", "Late space"])
        code, h = live.respond("/late/table")
        expect("a component mounted so has its workspace in the header and its mount served, and the link to the components' page stays while another is not mounted",
               code == 200 and 'href="/late/table"' in h and ">Late space</a>" in h and live.site.reports_problem() and COMPONENTS in h)
        stays.command = [sys.executable, str(late_dir / "late.py")]
        stays.name, stays.root = "stays", root
        code, h = live.respond("/components")
        expect("a last component that answers leaves nothing under Not mounted and the header no link to the components' page",
               live.site.unanswered == [] and not live.site.reports_problem() and "<h2>Not mounted</h2>" not in h and COMPONENTS not in live.site.page("T", "x"))
        # the server's threads: a real server answers the page from several threads at once, each request seeing one site
        (late_dir / "up").unlink()
        c2, d2 = Component("late", [sys.executable, str(late_dir / "wrap.py")], root), Component("dup", [sys.executable, str(late_dir / "dup.py")], root)
        load_all([comps[0], c2, d2])
        asks2 = []
        slow_ask = c2.ask
        def slow_pages(*a):  # slow enough that all four requests meet the one that asks, so only a lock lets it be asked once
            if a[:1] == ("pages",):
                asks2.append(a[:1])
                time.sleep(0.5)
            return slow_ask(*a)
        c2.ask = slow_pages
        live2 = Live([comps[0], c2, d2])
        srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(live2))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            def fetch(path):
                with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_address[1]}{path}", timeout=60) as r:
                    return r.status, r.read().decode()
            (late_dir / "up").write_text("")
            got = []
            ts = [threading.Thread(target=lambda: got.append(fetch("/components")[1])) for _ in range(4)]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
            expect("over a real server, four pages opened at once each show the late component mounted and nothing under Not mounted, and its mount answers",
                   len(got) == 4 and all('href="/late"' in h and "<h2>Not mounted</h2>" not in h for h in got) and [c.name for c in live2.site.comps] == ["stub", "late"]
                   and fetch("/late/table")[0] == 200)
            expect("the four pages opened at once ask the late component once, the others waiting for the lock", asks2 == [("pages",)])
        finally:
            srv.shutdown()
            srv.server_close()
        def said(code):
            return Component("c", [sys.executable, "-c", code], root).ask("pages")
        broke = said("import sys; sys.stderr.write('noise\\nit broke\\n'); sys.exit(3)")["problems"][0]["msg"]
        bare_exit = said("import sys; sys.exit(3)")["problems"][0]["msg"]
        silent_ok = said("print('no json here')")["problems"][0]["msg"]
        answered = said("import sys; print('{\"ok\": false, \"n\": 1}'); sys.exit(1)")
        expect("a component that exits non-zero is named by its exit code and the last line of its standard error, and one that prints no object by that",
               broke.endswith(" pages: exited 3: it broke") and bare_exit.endswith(" pages: exited 3") and silent_ok.endswith(" pages: printed no JSON object")
               and "Expecting" not in broke + bare_exit + silent_ok)
        expect("a command that prints a JSON object and exits 1 is taken as its answer", answered == {"ok": False, "n": 1})
        code, h = get("/stub/table")
        names = [esc(n) for n in ("Ann's hand", "Bot's hand", "The goals", "The directions", "Bot's deck", "The common deck", "Ann's deck", "Piles")]
        expect("table view: the zones in the answer's order, an empty deck after the others, each heading in the serif face with its first letter raised",
               code == 200 and all(n in h for n in names) and [h.index(n) for n in names] == sorted(h.index(n) for n in names)
               and h.count("<h2>") == 8 and '<h1 class="vh">Table</h1>' in h)
        expect("table view: a hand's cards, then one dashed place that says its room, and its note beside the heading",
               h.count('class="void"') == 1 and '<div class="void">room for 1 more</div>' in h and h.index('class="void"') > h.index("item-003") and '<span class="note">2 of 3</span>' in h
               and names[0] in h[h.index('<div class="hands">'):h.index(names[4])] and names[1] in h[h.index('<div class="hands">'):h.index(names[4])])
        hrow = h[h.index('<div class="hands">'):h.index('<div class="hands board">')]
        brow = h[h.index('<div class="hands board">'):h.index('<section class="zone sep">')]
        goals = h[h.index(names[2]):h.index(names[3])]
        expect("table view: the board's zones are a row of their own after the hands' and before the decks, the two sharing it, each a row of cards on their own faces with no dashed place and no stack, its note beside the heading",
               hrow.count("<section") == 2 and brow.count("<section") == 2 and brow.count("</section>") == 2 and h.count('<div class="hands">') == 1 and h.count('<div class="hands board">') == 1
               and names[2] in brow and names[3] in brow and names[0] not in brow and '<span class="note">1 open</span>' in goals
               and goals.count('<a class="cd ') == 1 and 'class="cd k-goal ' in goals and "item-006" in goals and 'class="void"' not in goals and 'class="stack"' not in goals
               and h.index(names[1]) < h.index('<div class="hands board">') < h.index(names[2]) < h.index(names[3]) < h.index(names[4]))
        expect("table view: an empty board zone is its heading with its note and no cards, no stack and no dashed place",
               names[3] + '</h2><span class="note">none set</span></div></section>' in h and 'class="void"' not in h[h.index(names[3]):h.index(names[4])])
        _site = Site([])
        _zones = [{"kind": "hand", "title": "a hand", "count": 1, "note": "1 held", "room": 1, "find": {}, "cards": [{"id": "item-001", "type": "idea", "state": "open", "title": "one"}]},
                  {"kind": "shelf", "title": "a shelf", "count": 1, "note": "1 shelved", "room": 1, "find": {}, "cards": [{"id": "item-002", "type": "goal", "state": "open", "title": "two"}]}]
        shelf = _site.view_table(types.SimpleNamespace(manifest={"card": {"id": "id", "title": "title", "label": "type", "faces": KIT_FLOW["faces"]}}, faces={}), {"field": "zones"}, {"zones": _zones}, "T")
        expect("table view: a zone of a kind the dashboard does not know is laid as a hand is, its free places included, in the hands' row",
               shelf.count('<div class="hands">') == 1 and 'hands board' not in shelf and shelf.count('class="void"') == 2 and "A shelf" in shelf and '<span class="note">1 shelved</span>' in shelf)
        _face = types.SimpleNamespace(manifest={"card": {"id": "id", "title": "title"}}, faces={})
        _lay = lambda zones: _site.view_table(_face, {"field": "zones"}, {"zones": zones}, "T")
        _hand = lambda room, n: {"kind": "hand", "title": "a hand", "count": n, "note": "n", "room": room, "find": {}, "cards": [{"id": f"item-00{i}", "title": "t"} for i in range(n)]}
        many, empty, full = _lay([_hand(4, 1)]), _lay([_hand(4, 0)]), _lay([_hand(0, 2)])
        expect("table view: a hand's room is one place however large, the only thing in an empty hand, and none in a full one",
               many.count('class="void"') == 1 and "room for 4 more" in many and empty.count('class="void"') == 1
               and '<div class="cards"><div class="void">room for 4 more</div></div>' in empty and "no cards" not in empty and 'class="void"' not in full)
        _deck = lambda name, n: {"kind": "deck", "title": name, "count": n, "note": "", "room": None, "find": {}, "cards": []}
        bare = _lay([_deck("a deck", 0), _deck("b deck", 3), _deck("c deck", 0), {"kind": "pile", "title": "p", "count": 0, "note": ""}])
        line = bare.partition('<section class="zone sep bare">')[2].partition("</section>")[0]
        expect("table view: the decks with no cards share one line, after the decks that hold some and before the piles",
               bare.count("zone sep bare") == 1 and line.count('<span class="note">no cards</span>') == 2 and "A deck" in line and "C deck" in line and "B deck" not in line
               and bare.index("B deck") < bare.index("zone sep bare") < bare.index("Piles")
               and "zone sep bare" not in _lay([_deck("b deck", 3)]))
        expect("table view: a deck is a stack of backs carrying the count, the note under it and The whole deck, then its cards face up",
               h.count('class="stack"') == 2 and "<b>7</b><span>cards</span>" in h and '<span class="note">3 ready</span>' in h
               and 'href="/stub/list?deck=common">The whole deck</a>' in h and h.index('class="stack"') < h.index("item-005"))
        expect("table view: an empty deck is its heading and `no cards`, with no stack", names[6] + "</h2><span class=\"note\">no cards</span>" in h)
        expect("table view: a zone's link is the route's list path with the zone's find as its query, a flag as `1`",
               'href="/stub/list?held=1&amp;owner=bot">The whole deck</a>' in h)
        expect("table view: the piles are one row under a heading Piles, each a small stack with its count and its note and a link to its list",
               h.count('class="pile"') == 2 and 'href="/stub/list?pile=discard"' in h and '<span class="pb">3</span>' in h
               and "2 done, 1 answered" in h and h.index("Piles") > h.index("The common deck") and h.count('class="piles"') == 1)
        # --- the card's face

        def empties(c):
            """The gems and bars of a card drawn as outlines only, the sign of its band not among them."""
            return len(re.findall(r'fill="none" stroke="#(?!ffffff)', c))
        code, h = get("/stub/list")
        expect("list view: cards are laid where the manifest has `card`, each the whole card one link to its record",
               code == 200 and h.count('<a class="cd ') == 9 and 'href="/stub/r/item-001"' in h and "<table" not in h)
        expect("list view: paging is as it was, a next link from the answer's next", "from=5" in h and "9 card(s)" in h)
        expect("the face: one for each of the seven kinds, each with its sign, and a neutral grey one with no sign for a kind the dashboard does not know",
               all(f"k-{k}" in h for k in KIT_DECL) and h.count('<svg aria-hidden="true" width="16"') == 8 and h.count("k-x ") == 1
               and "k-x" in chunk(h, "item-009") and "<svg aria-hidden" not in chunk(h, "item-009"))
        expect("the face: the kind's word in bold with the tags after it, the rank in a white pip where there is one",
               "<b>Idea</b><i>t1 · t2</i>" in chunk(h, "item-001") and '<span class="pip" title="its place on the ranked list">1</span>' in chunk(h, "item-001")
               and "pip" not in chunk(h, "item-002") and "<b>Gizmo</b>" in chunk(h, "item-009"))
        expect("the face: the frame follows the value, none judged flat, the lowest plain, a middle silver, the highest gold",
               'class="cd k-idea fg"' in chunk(h, "item-001") and 'class="cd k-question fs"' in chunk(h, "item-002")
               and 'class="cd k-task f1 wt"' in chunk(h, "item-003") and 'class="cd k-task f0 wt"' in chunk(h, "item-004")
               and 'class="cd k-finding f0"' in chunk(h, "item-005"))
        expect("the face: value as three gems and effort as three bars filled to their levels, the ones not judged empty outlines, an idea showing value alone",
               'aria-label="value: high"' in chunk(h, "item-001") and "effort" not in chunk(h, "item-001") and empties(chunk(h, "item-001")) == 0
               and 'aria-label="effort: large"' in chunk(h, "item-002") and empties(chunk(h, "item-002")) == 1
               and empties(chunk(h, "item-003")) == 4 and empties(chunk(h, "item-004")) == 3 + 1
               and 'aria-label="value: not judged"' in chunk(h, "item-004") and "aria-label" not in chunk(h, "item-005"))
        expect("the face: a parked or a blocked card lies on greyer paper, a held one does not, and the standing is a badge",
               'wt"' in chunk(h, "item-003") and 'wt"' in chunk(h, "item-004") and 'wt"' not in chunk(h, "item-001")
               and '<span class="badge s-held">held</span>' in chunk(h, "item-001") and '<span class="badge s-done">done</span>' in chunk(h, "item-002")
               and "--wait:#e0ddd3" in CSS and ".cd.wt{--p:var(--wait)}" in CSS and "opacity" not in CSS)
        expect("the face: `no summary yet` where the card has a summary path and the record's is empty, the summary otherwise",
               "no summary yet" in chunk(h, "item-002") and "no summary yet" not in chunk(h, "item-001") and "a parked one" in chunk(h, "item-003"))
        _spec = {"id": "id", "title": "title", "summary": "summary", "body": "body"}
        _opening = lambda body, summary=None: card_html(_spec, {"id": "k", "title": "t", "summary": summary, "body": body})
        marked = _opening("## Why\n\nThe **person** said _lean_, see [the page](https://e.org/a_(b)) and `List<T>_x` for snake_case_name, 2 * 3 * 4.\n<!-- unclosed\n")
        expect("the face: a record with no summary shows the first lines of its body as text, its Markdown marks dropped and its heading and comment passed over",
               '<span class="sum">The person said lean, see the page and List&lt;T&gt;_x for snake_case_name, 2 * 3 * 4.</span>' in marked and "no summary yet" not in marked)
        messy = _opening("Title\n=====\n\n> - [ ] quoted <b>bold</b> &amp; <div class=\"x\">\n\n```\ncode here\n```\n| a | b |\n\n[r]: https://e.org\nlast <i\n<!-- gone -->\n~~~\nopen fence")
        expect("the face: a body's HTML, fences, tables and link definitions never reach the card, and what is left open is escaped",
               '<span class="sum">quoted bold &amp; last &lt;i</span>' in messy)
        expect("the face: a body with no text, none at all, or only headings, keeps `no summary yet`; a summary stands before the body",
               all("no summary yet" in _opening(b) for b in (None, "", " \n", "# One\n\n## Two\n<!-- c -->\n"))
               and '<span class="sum">s</span>' in _opening("b", "s"))
        expect("the face: a rule after a blank line drops no paragraph, and a comment's opening quoted in backticks hides nothing",
               '<span class="sum">First. Mark it &lt;!-- so, then go on.</span>' in _opening("First.\n\n---\n\nMark it `<!--` so, then go on."))
        expect("the face: a long body is cut to its first lines", len(_opening("\n".join(["word " * 20] * 200))) < 1200)
        expect("the face: an excerpt is cut to 600 characters as text, so no entity is cut in two",
               excerpt("word " * 119 + "a &amp; b " * 100) == ("word " * 119 + "a & b " * 100)[:600] and excerpt("x" * 5000) == "x" * 600)
        expect("the face: backticks that open a code span at a line's start open no fence, and a comment's opening inside a fence hides nothing after it",
               excerpt("```x``` is the call.\nAnd more.") == "x is the call. And more."
               and excerpt("Before.\n\n```html\n<!-- c\n```\n\nAfter.") == "Before. After."
               and excerpt("A <!-- one\ntwo --> b `<!--` c <!-- d --> e.") == "A b <!-- c e.")
        expect("the face: a line under a heading or a fence is no underline of the paragraph before them",
               excerpt("Keep.\n\n```\nc\n```\n---\n## H\n- - -\n") == "Keep.")
        expect("the face: comparisons are no tags, so `a<b` and a later `>` lose nothing, and a tag with `>` in an attribute goes whole",
               excerpt("If $a<b$ and $c>d$, x<y, then z>0. <div title='a>b'>hi</div>") == "If $a<b$ and $c>d$, x<y, then z>0. hi")
        expect("the face: a quoted heading, a table with no leading bar, a footnote and a linked image leave only their words",
               excerpt("> # Head\n> said[^1] [![badge](u)](v).\n\n[^1]: note\n\na | b\n--|--\n1 | 2\n\n> ```\n> code\nafter") == "said badge. after")
        expect("the face: no `no summary yet` where the component's card has no summary path",
               "no summary yet" not in card_html({"id": "id", "title": "title"}, {"id": "k", "title": "t"}))
        expect("the face: the first two lines at the box's foot and no third; the place after the badge",
               "<b>serves</b> Goal one" in chunk(h, "item-001") and "<b>due</b> 2026-01-01" in chunk(h, "item-001")
               and "never shown" not in chunk(h, "item-001") and '<span class="pl">ann, 3 days</span>' in chunk(h, "item-001"))
        expect("the face: a title and a summary with `<` and `&` are escaped, in the card as on the record's page",
               "A &lt;b&gt; &amp; the first" in chunk(h, "item-001") and "if a &lt; b &amp; c &gt; d" in chunk(h, "item-001") and "A <b>" not in h)
        expect("the face: a card's text holds no link of its own, since the whole card is one", chunk(h, "item-004").count("<a ") == 1)
        expect("the face: the title is whole and the summary folds to six lines in the stylesheet, nothing unfolds or moves",
               "-webkit-line-clamp:6" in CSS and "overflow-wrap:anywhere" in CSS and "animation" not in CSS and "transition" not in CSS and "hover" not in CSS.replace("a.id:hover", ""))
        c5 = {"id": "id", "title": "title", "label": "type", "face": "task", "meters": [{"label": "value", "field": "v", "scale": list("abcde"), "frame": True}]}
        sets = [(card_html(c5, {"id": "x", "title": "t", "type": "k", "v": w}), w) for w in ("a", "b", "c", "d", "e", None)]
        expect("the value's look for a scale of another length: the first level plain, the last gold, those between silver, the gems in proportion",
               [re.search(r'class="cd [\w-]+ (f\w)', s).group(1) for s, _ in sets] == ["f1", "fs", "fs", "fs", "fg", "f0"]
               and [empties(s) for s, _ in sets] == [2, 2, 1, 1, 0, 3]
               and [frame_of(i, 2) for i in (0, 1, 2)] == ["f0", "f1", "fg"] and [filled(i, 2) for i in (0, 1, 2)] == [0, 1, 3])
        cm = {"id": "id", "title": "title", "label": "type", "faces": {"a": "mystery", "b": "work"}}
        kit_faces = declare_faces({"faces": KIT_DECL}, {})
        expect("the face: a face the dashboard does not know is neutral, `face` gives one face to every record, no label gives no word",
               "k-x" in card_html(cm, {"id": "1", "title": "t", "type": "a"}, kit_faces) and "k-work" in card_html(dict(cm, face="work"), {"id": "1", "title": "t", "type": "a"}, kit_faces)
               and "<b>Work</b>" in card_html({"id": "id", "title": "title", "face": "work"}, {"id": "1", "title": "t"}, kit_faces))
        # --- the protocol, the faces a component declares, the workspaces
        def kit_rec(t, **k):
            return dict({"id": f"{t}-0001", "type": t, "state": "open", "standing": "held", "title": f"A {t} <x>", "summary": f"summary of {t}", "tags": ["a", "b"],
                         "rank": 2, "value": "high", "size": "medium", "place": "ann's hand",
                         "lines": [{"label": "serves", "text": "g"}, {"label": "due", "text": "d"}]}, **k)
        work = {"key": "acme2021", "title": "A work", "tags": ["x"], "kind": "article", "read": {"grade": "parts"}, "lines": [{"label": "by", "text": "Acme, 2021"}]}
        kit_html = {t: card_html(KIT_FLOW, kit_rec(t), kit_faces) for t in ("idea", "question", "task", "finding", "goal", "direction")}
        kit_html["work"] = card_html(KIT_LIBRARY, work, kit_faces)
        expect("the faces moved into the manifests: the card of each of the seven kinds renders byte for byte as the dashboard laid it before",
               kit_html == KIT_HTML and len(KIT_HTML) == 7)
        expect("the faces held by the dashboard are none: a manifest that declares no face lays every card neutral, grey, with no sign",
               all("k-x " in card_html(KIT_FLOW, kit_rec(t)) and "<svg aria-hidden" not in card_html(KIT_FLOW, kit_rec(t)) for t in ("idea", "goal"))
               and "<b>Idea</b>" in card_html(KIT_FLOW, kit_rec("idea")))
        expect("the palette: twelve colours, each white on it at 4.5:1 or better and told apart from the others, and twelve signs, each stroke-drawn",
               len(PALETTE) == 12 and len(SIGNS) == 12 and all(contrast(c, "#ffffff") >= 4.5 for c in PALETTE.values()) and len(set(PALETTE.values())) == 12
               and all(v.startswith("<svg aria-hidden=") and 'stroke="#ffffff"' in v and "fill=\"none\"" in v for v in SIGNS.values()) and len(set(SIGNS.values())) == 12
               and all(sum(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) for i in (1, 3, 5)) >= 60 for a in PALETTE.values() for b in PALETTE.values() if a != b))
        odd = declare_faces({"faces": {"a": {"word": "A", "sign": "nonesuch", "colour": "violet"}, "b": {"word": "B", "sign": "bulb", "colour": "chartreuse"},
                                       "c": {"sign": "star", "colour": "green"}, "d": "bulb", "Bad Key": {"sign": "bulb", "colour": "violet"}}}, {})
        spec_odd = {"id": "id", "title": "title", "label": "type", "faces": {"x": "a", "y": "b", "z": "c", "w": "nowhere"}}
        odd_html = {k: card_html(spec_odd, {"id": "1", "title": "t", "type": k}, odd) for k in "xyzw"}
        expect("a face, a sign or a colour the dashboard does not know is the neutral grey face with no sign, a face with no word of its own taking its key's",
               list(odd) == ["c"] and all("k-x " in odd_html[k] and "<svg" not in odd_html[k] for k in "xyw") and "k-c " in odd_html["z"] and "<svg" in odd_html["z"]
               and "<b>Z</b>" in odd_html["z"] and card_html({"id": "id", "title": "title", "face": "c"}, {"id": "1", "title": "t"}, odd).count("<b>C</b>") == 1)
        shared = {}
        one, two, three = (declare_faces({"faces": {"idea": {"word": "Idea", "sign": "bulb", "colour": c}}}, shared) for c in ("violet", "violet", "green"))
        expect("a key two components colour alike is styled once, and one they colour differently is styled again under a class of its own",
               one["idea"]["cls"] == two["idea"]["cls"] == "k-idea" and three["idea"]["cls"] == "k-idea-2" and shared == {"k-idea": "violet", "k-idea-2": "green"})
        expect("protocol: a manifest without a number, with one that is no whole number from 1, or with 1 is read as 1; a higher one is that number",
               [protocol_of(m) for m in ({}, {"protocol": 1}, {"protocol": "2"}, {"protocol": True}, {"protocol": 0}, {"protocol": 1.5}, {"protocol": 2})] == [1, 1, 1, 1, 1, 1, 2]
               and protocol_of({"protocol": True}) is not True and comps[0].protocol == 1 and future.protocol == 2)
        code, pg = get("/stub/odd")
        expect("a route whose view the dashboard does not know is rendered as `lines`", code == 200 and "<pre>" in pg and 'href="/stub/r/item-002"' in pg and "a.md:1: one" in pg)
        sitef = Site([comps[0], future])
        code, pg = respond(sitef, "/future/odd")
        code2, home = respond(Site([plain, future]), "/")
        expect("a manifest of a higher protocol is mounted, and the components' page says its number is newer than the dashboard's",
               code == 200 and "<pre>" in pg and code2 == 200 and "speaks protocol 2, newer than this dashboard's 1" in home
               and "newer than" not in respond(Site([plain, plain2]), "/")[1])
        # the workspaces: the stub is Research, the plain one has no key and is a workspace of its own under its title
        site2 = Site([comps[0], plain])
        expect("a manifest's `workspace` names it, and a component without the key is a workspace of its own under its title",
               (comps[0].space, plain.space, future.space) == ("Research", "Stub", "Stub") and plain2.space == plain.space
               and space_of(types.SimpleNamespace(manifest={}, name="tool")) == "tool" and space_of(types.SimpleNamespace(manifest={"workspace": " ", "title": "T"}, name="n")) == "T"
               and site2.spaces == ["Research", "Stub"] and Site([plain, plain2]).spaces == ["Stub"])
        code, pg = get("/stub/list?state=open", site2)
        hdr = pg[:pg.index("</header>")]
        expect("the switcher: the workspaces as plain links in the header, each to the home of its first component that names one, else to its first component's mount, the current one marked",
               '<span class="ws"><a href="/stub/table" aria-current="true">Research</a><a href="/plain">Stub</a></span>' in hdr and hdr.count('aria-current="true"') == 1)
        expect("the navigation shows the current workspace's entries alone, the entry of the page marked",
               'href="/stub/check"' in hdr and 'href="/plain/check"' not in hdr and 'aria-current="page">Open</a>' in hdr)
        code, pg = get("/plain/list?state=done", site2)
        hdr = pg[:pg.index("</header>")]
        expect("the other workspace's page marks its own link and shows its own entries alone",
               '<a href="/stub/table">Research</a><a href="/plain" aria-current="true">Stub</a>' in hdr and 'href="/plain/check"' in hdr and 'href="/stub/check"' not in hdr)
        code, pg = get("/plain/lines", site2)
        code, pgs = get("/stub/lines", site2)
        expect("a `links` pattern works across workspaces, whichever component holds it: a plain page's text links to the stub's record and the stub's to the plain one's",
               code == 200 and 'href="/stub/r/item-002"' in pg and 'href="/plain/n/note-009"' in pgs)
        code, pg = get("/nowhere", site2)
        expect("a page under no mount shows the first workspace and its entries", code == 404 and pg[:pg.index("</header>")].count('aria-current="true">Research') == 1)
        expect("the switcher is there with one workspace alone, marked, and the page holds one header", 'aria-current="true">Stub</a></span>' in get("/plain/list", Site([plain]))[1]
               and pg.count("<header>") == 1)
        expect("an extension changes nothing of a kit page's card: the card's HTML is the same with a second workspace mounted as with one",
               chunk(get("/stub/list", site2)[1], "item-001") == chunk(get("/stub/list")[1], "item-001") != "")
        lst = subprocess.run([sys.executable, __file__, "--list", "--root", str(root), "--component", sys.executable, str(skills / "stub" / "stub.py")], capture_output=True, text=True)
        expect("--list prints each component's workspace", lst.returncode == 0 and "workspace Research" in lst.stdout and "/stub" in lst.stdout)
        both = subprocess.run([sys.executable, __file__, "--list", "--root", str(root), "--component", sys.executable, os.devnull,
                               "--component", sys.executable, str(skills / "stub" / "stub.py")], capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as empty:  # a project with no component of the kit's, so nothing else answers
            none = subprocess.run([sys.executable, __file__, "--list", "--root", empty, "--component", sys.executable, os.devnull], capture_output=True, text=True)
        expect("a component that does not answer is named on standard output and the others are mounted; with none answering the dashboard refuses, exit 2",
               both.returncode == 0 and "not mounted, component-1" in both.stdout and "workspace Research" in both.stdout
               and none.returncode == 2 and "did not answer a manifest" in none.stderr and "workspace" not in none.stdout)
        expect("the look: the ground follows prefers-color-scheme, the paper is the same in both, and the frames' gradients are as given",
               "prefers-color-scheme:dark" in CSS and "--bg:#22332d" in CSS and "--bg:#e4e8df" in CSS and "--paper:#f8f5ee" in CSS
               and "linear-gradient(135deg,#7b848e 0%,#f2f5f7 22%,#9aa3ad 45%,#e6eaee 68%,#6f7882 100%)" in CSS
               and "linear-gradient(135deg,#8a6410 0%,#f6dc86 22%,#b98a1c 45%,#fbeeb4 68%,#8a6410 100%)" in CSS
               and "padding-box,var(--frame) border-box" in CSS and "border-radius:10px" in CSS and "max-width:1500px" in CSS and "#243242" in CSS)
        KIT_COLOURS = ("#6a4c9c", "#2a5599", "#1d6b5c", "#9a3a2e", "#1f2a36", "#8a5a1c", "#4a5560")
        ground = {"#eef1ea": "#22332d", "#bcc6bd": "#22332d", "#1d1c1a": "#e4e8df", "#4f4d47": "#e4e8df"}
        paper = [("#1d1c1a", "#f8f5ee"), ("#5a564d", "#f8f5ee"), ("#1d1c1a", "#e0ddd3"), ("#5a564d", "#e0ddd3"), ("#4a473f", "#e0ddd3"),
                 ("#1a5231", "#d6ecdd"), ("#1f4179", "#d7e3f6"), ("#5f4200", "#f4e3b5"), ("#7f2015", "#f4d5ce"), ("#44423d", "#e2dfd5"),
                 ("#ffffff", "#243242"), ("#1d1c1a", "#d9dee3"), ("#1d1c1a", "#cfd5db"), ("#1d1c1a", "#f1d687"), ("#1d1c1a", "#efd07a")]
        bands = [(k, "#ffffff") for k in (*PALETTE.values(), "#5b6068")]
        links = [("#9fc2ff", "#22332d"), ("#1c4a9a", "#e4e8df"), ("#1c4a9a", "#f8f5ee"), ("#8fd9a8", "#22332d"), ("#1a5231", "#e4e8df"),
                 ("#ffa59b", "#22332d"), ("#8a1c12", "#e4e8df")]
        everything = list(ground.items()) + paper + bands + links
        expect("the look: text is 4.5:1 or better on its ground in every pair of the palette, white on every band included, each colour in the stylesheet",
               all(contrast(a, b) >= 4.5 for a, b in everything) and all(x in CSS for pair in everything for x in pair if x != "#ffffff" and x not in PALETTE.values())
               and all(k in CSS + site.face_css() for k, _ in bands if k in KIT_COLOURS) and "#5b6068" in CSS)
        # --- the look, each value held where it is used: the rule the card or the page takes, not the string anywhere in the stylesheet
        rules = css_rules(CSS)
        lt, dark = css_of(rules, ":root"), css_of(rules, ":root", "@media (prefers-color-scheme:dark)")
        sheet = {k: css_of(rules, k) for k in (".cd", ".cd .band", ".cd .pip", ".cd .plate", ".cd .ttl", ".cd .tl", ".cd .sum", ".cd .nos", ".cd .ln b", ".cd .ms",
                                               ".cd .cid", ".back", ".back.b1", ".back b", ".pile .pb", ".mini", ".badge", "main", "header .in", "body", "a.id", "h1", "h2",
                                               ".s-ready", ".s-held", ".s-parked", ".s-blocked", ".void", ".stack", ".cd.wt")}
        expect("the look, the ground: dark `#22332d` with text `#eef1ea` and muted `#bcc6bd` under prefers-color-scheme, light `#e4e8df`, `#1d1c1a`, `#4f4d47` otherwise, the body on it",
               (dark.get("--bg"), dark.get("--fg"), dark.get("--mut")) == ("#22332d", "#eef1ea", "#bcc6bd")
               and (lt.get("--bg"), lt.get("--fg"), lt.get("--mut")) == ("#e4e8df", "#1d1c1a", "#4f4d47")
               and sheet["body"].get("background") == "var(--bg)" and sheet["body"].get("color") == "var(--fg)" and "system-ui" in sheet["body"].get("font", ""))
        expect("the look, the page: up to 1500px wide, the header's row and the main alike",
               sheet["main"].get("max-width") == "1500px" and sheet["header .in"].get("max-width") == "1500px")
        expect("the look, the header: the page alone is bold, the other workspaces muted and the current one in the text colour; a card's id carries itself as its title",
               css_of(rules, 'header a[aria-current="page"]').get("font-weight") == "700" and not css_of(rules, "header a[aria-current]")
               and css_of(rules, "header .ws a").get("color") == "var(--mut)" and css_of(rules, "header .ws a[aria-current]").get("color") == "var(--fg)"
               and '<span class="cid" title="item-001">item-001</span>' in chunk(h, "item-001")
               and card_html({"id": "id", "title": "title"}, {"id": 'formal:A&B#C"', "title": "t"}).count('title="formal:A&amp;B#C&quot;">formal:A&amp;B#C&quot;</span>') == 1)
        expect("the look, the paper: `#f8f5ee`, a waiting card's `#e0ddd3`, hairlines `#cfcabd`, text `#1d1c1a`, labels `#5a564d`, the same in both settings",
               (lt.get("--paper"), lt.get("--wait"), lt.get("--hair"), lt.get("--ink"), lt.get("--lab"))
               == ("#f8f5ee", "#e0ddd3", "#cfcabd", "#1d1c1a", "#5a564d") and not {"--paper", "--wait", "--hair", "--ink", "--lab"} & set(dark)
               and style_of(rules, chunk(h, "item-001")).get("--p") == "var(--paper)" and style_of(rules, chunk(h, "item-003")).get("--p") == "var(--wait)"
               and sheet[".cd"].get("color") == "var(--ink)" and sheet[".cd"].get("--p") == "var(--paper)"
               and sheet[".cd .tl"].get("border-top") == "1px solid var(--hair)" and sheet[".cd .tl"].get("border-bottom") == "1px solid var(--hair)"
               and all(sheet[k].get("color") == "var(--lab)" for k in (".cd .nos", ".cd .ln b", ".cd .ms"))
               and sheet[".mini"].get("background") == "var(--paper)" and sheet[".mini"].get("border") == "1px solid #b5b1a6")
        expect("the look, the type: the serif `Georgia, 'Iowan Old Style', 'Times New Roman', serif` for a card's title, the headings and the counts, the monospace for ids",
               lt.get("--serif") == "Georgia,'Iowan Old Style','Times New Roman',serif" and "var(--serif)" in sheet[".cd .ttl"].get("font", "")
               and "var(--serif)" in sheet["h1"].get("font", "") and "var(--serif)" in sheet["h2"].get("font", "") and "var(--serif)" in sheet[".back b"].get("font", "")
               and "var(--serif)" in sheet[".pile .pb"].get("font", "") and "monospace" in lt.get("--mono", "")
               and "var(--mono)" in sheet[".cd .cid"].get("font", "") and sheet["a.id"].get("font-family") == "var(--mono)"
               and '<span class="plate"><span class="ttl">' in chunk(h, "item-001") and 'class="cid"' in chunk(h, "item-001"))
        expect("the look, the card: 240px wide and at least 336px high, a transparent border of the frame's width over its gradient, the lines, the glow and the shadow, corners round",
               sheet[".cd"].get("width") == "240px" and sheet[".cd"].get("min-height") == "336px" and sheet[".cd"].get("border-radius") == "10px"
               and sheet[".cd"].get("border") == "var(--w) solid transparent"
               and sheet[".cd"].get("background") == "linear-gradient(var(--p),var(--p)) padding-box,var(--frame) border-box"
               and sheet[".cd"].get("box-shadow") == "var(--lines),var(--glow),var(--shadow)" and sheet[".cd"].get("overflow") == "hidden"
               and sheet[".cd .plate"].get("background") == "var(--plate)" and sheet[".void"].get("flex") == "1 0 88px" and sheet[".void"].get("max-width") == "240px"
               and sheet[".void"].get("min-height") == "64px" and "height" not in sheet[".void"])
        gold, silver = style_of(rules, chunk(h, "item-001")), style_of(rules, chunk(h, "item-002"))
        flat0, flat1 = style_of(rules, chunk(h, "item-005")), style_of(rules, chunk(h, "item-003"))
        expect("the look, a gold card (the highest level): a 6px frame of the gold gradient, its dark lines inside and outside it, the gold glow at 16px, the gold plate",
               gold.get("--w") == "6px"
               and gold.get("--frame") == "linear-gradient(135deg,#8a6410 0%,#f6dc86 22%,#b98a1c 45%,#fbeeb4 68%,#8a6410 100%)"
               and gold.get("--lines") == "inset 0 0 0 1px #6e4f08,0 0 0 1px #6e4f08" and gold.get("--glow") == "0 0 16px rgba(244,205,96,.6)"
               and gold.get("--plate") == "linear-gradient(115deg,#f1d687 0%,#fff6d8 38%,#efd07a 72%,#fbeebb 100%)")
        expect("the look, a silver card (a middle level): a 4px frame of the silver gradient, its lines, the silver glow at 12px, the silver plate",
               silver.get("--w") == "4px"
               and silver.get("--frame") == "linear-gradient(135deg,#7b848e 0%,#f2f5f7 22%,#9aa3ad 45%,#e6eaee 68%,#6f7882 100%)"
               and silver.get("--lines") == "inset 0 0 0 1px #5b636c,0 0 0 1px #5b636c" and silver.get("--glow") == "0 0 12px rgba(226,232,238,.45)"
               and silver.get("--plate") == "linear-gradient(115deg,#d9dee3 0%,#f7f8fa 40%,#cfd5db 75%,#eceff2 100%)")
        expect("the look, a card not judged and one of the lowest level: a 1px flat frame (`#b5b1a6`, `#8e8a7f`), no lines, no glow, no plate",
               all(x.get("--w") == "1px" and x.get("--lines") == "0 0 0 0 transparent" and x.get("--glow") == "0 0 0 0 transparent" and x.get("--plate") == "transparent"
                   for x in (flat0, flat1))
               and flat0.get("--frame") == "linear-gradient(#b5b1a6,#b5b1a6)" and flat1.get("--frame") == "linear-gradient(#8e8a7f,#8e8a7f)")
        gems = lambda c: re.findall(r'<path d="M\d+ 1l5 5-5 5-5-5z" fill="([^"]*)" stroke="([^"]*)"', c)
        expect("the look, the gems: gold `#a37410` all three, silver `#5f6973` two of three, the lowest `#6f6b61` one, a value not judged three grey outlines",
               gems(chunk(h, "item-001")) == [("#a37410", "#a37410")] * 3
               and gems(chunk(h, "item-002")) == [("#5f6973", "#5f6973")] * 2 + [("none", "#5f6973")]
               and gems(chunk(h, "item-003")) == [("#6f6b61", "#6f6b61")] + [("none", "#6f6b61")] * 2
               and gems(chunk(h, "item-004")) == [("none", "#8b877c")] * 3)
        expect("the look, the band: white on the kind's colour, the rank in a white pip with dark text, the id in monospace; the neutral band `#5b6068`",
               sheet[".cd .band"].get("color") == "#fff" and sheet[".cd .band"].get("background") == "var(--band)"
               and sheet[".cd .pip"].get("background") == "#fff" and sheet[".cd .pip"].get("color") == "#1d1c1a"
               and sheet[".cd"].get("--band") == "#5b6068" and style_of(rules, card_html({"id": "id", "title": "title"}, {"id": "k", "title": "t"})).get("--band") == "#5b6068"
               and '<span class="pip"' in chunk(h, "item-001"))
        kinds = {"idea": "#6a4c9c", "question": "#2a5599", "task": "#1d6b5c", "finding": "#9a3a2e", "goal": "#1f2a36", "direction": "#8a5a1c", "work": "#4a5560"}
        frules = css_rules(CSS + site.face_css())
        expect("the look, the seven faces as the kit declares them: each kind's band colour on its card and on its small card, from the palette",
               all(style_of(frules, card_html({"id": "id", "title": "title", "face": k}, {"id": "k", "title": "t"}, kit_faces)).get("--band") == v
                   and css_of(frules, f".mini.k-{k} .mb").get("--band") == v for k, v in kinds.items()) and list(kinds) == list(KIT_DECL)
               and [PALETTE[f["colour"]] for f in KIT_DECL.values()] == list(kinds.values()))
        expect("the look, the summary's fold: six lines, then an ellipsis, in the box; the title whole",
               sheet[".cd .sum"].get("display") == "-webkit-box" and sheet[".cd .sum"].get("-webkit-box-orient") == "vertical"
               and sheet[".cd .sum"].get("-webkit-line-clamp") == "6" and sheet[".cd .sum"].get("line-clamp") == "6" and sheet[".cd .sum"].get("overflow") == "hidden"
               and '<span class="sum">' in chunk(h, "item-001") and "line-clamp" not in sheet[".cd .ttl"] and "overflow" not in sheet[".cd .ttl"]
               and sheet[".cd .ttl"].get("overflow-wrap") == "anywhere")
        pairs = {"ready": ("#d6ecdd", "#1a5231"), "held": ("#d7e3f6", "#1f4179"), "parked": ("#f4e3b5", "#5f4200"), "blocked": ("#f4d5ce", "#7f2015"), "done": ("#e2dfd5", "#44423d")}
        got = {}
        for w in pairs:
            c = card_html({"id": "id", "title": "title", "standing": ["standing"]}, {"id": "k", "title": "t", "standing": w})
            d = dict(sheet[".badge"], **css_of(rules, f".s-{w}"))
            got[w] = (d.get("background"), d.get("color")) if f'<span class="badge s-{w}">{w}</span>' in c else None
        expect("the look, the five badge pairs: ready, held, parked, blocked, and any other word, each on its card", got == pairs)
        _, tbl = get("/stub/table")
        back = css_of(rules, ".back")
        expect("the look, a card's back: `#243242` with an inset keyline `#8fa0b3`, the count in the serif at its centre; the piles' small stack the same",
               'class="back b1"><b>7</b>' in tbl and back.get("background") == "#243242" and back.get("border") == "1px solid #8fa0b3"
               and "inset 0 0 0 5px #243242,inset 0 0 0 6px #8fa0b3" == sheet[".back.b1"].get("box-shadow") and sheet[".back.b1"].get("color") == "#fff"
               and sheet[".back.b1"].get("justify-content") == "center" and sheet[".back.b1"].get("align-items") == "center"
               and sheet[".pile .pb"].get("background") == "#243242" and sheet[".pile .pb"].get("border") == "1px solid #8fa0b3" and 'class="pb"' in tbl)
        # --- filters, record, the other views
        code, h = get("/stub/list?state=open&ranked=1&held=1")
        expect("list view: query mapped to flags, the card of the first record only, the filter form keeping what was asked",
               code == 200 and h.count('<a class="cd ') == 1 and "item-002" not in h and '<input type="checkbox" name="ranked" value="1" checked>' in h
               and '<input type="checkbox" name="held" value="1" checked>' in h)
        expect("list view: a `params` entry with `choices` is a select with any, the one asked for selected, the others a text input",
               '<select name="state"><option value="">any</option><option value="open" selected>open</option><option value="done">done</option></select>' in h
               and '<input type="text" name="tag" value="">' in h and '<input type="text" name="q" value="">' in h)
        code, h = get("/stub/list?state=--root%3D%2Ftmp")
        expect("a filter value that reads as a flag is refused, never passed", code == 400)
        code, h = get("/stub/list?q=words")
        expect("list view: words go to the command as positionals", code == 200 and "0 of 9" in h and "none" in h)
        code, h = get("/stub/r/item-001")
        expect("record view: the card at the left enlarged, beside it a paper panel with the title as its heading, the summary whole, the body and the fields",
               code == 200 and '<div class="big"><a class="cd k-idea fg"' in h and '<article class="panel article"><h1>A &lt;b&gt; &amp; the first</h1>' in h
               and "<p>if a &lt; b &amp; c &gt; d</p>" in h and 'href="/stub/r/item-002"' in h and h.index("<p>if a") < h.index("A body naming") < h.index('<dl class="dl">')
               and ".rec .big{zoom:1.6}" in CSS)
        dts = re.findall(r"<dt>([^<]*)</dt>", h)
        expect("record view: only the fields the face does not carry are under the body: not the title, the rank, the value, the place, the standing, the tags or a hidden one",
               dts == ["state", "label", "doi", "url", "secret"] and "</b>: hidden" not in h and "<b>n</b>: 3" in h and 'href="https://doi.org/10.1/x"' in h)
        expect("record view: a `refs` section is a row of small cards, each the band with the id and the link's field and the title under it, a link where the id leads somewhere",
               '<div class="mini k-goal"><span class="mb"><i>goal-0001</i><em>serves</em></span><span class="mt">Goal &amp; more</span></div>' in h
               and '<a class="mini k-task" href="/stub/r/item-002"><span class="mb"><i>item-002</i><em>references</em></span><span class="mt">second &lt;i&gt;</span></a>' in h)
        expect("record view: a `sites` section stays lines, and a javascript: address in a field or a body is text, never a link",
               "a.md:3" in h and "alert(1)" in h and not re.search(r'href="[^"]*script', h, re.I) and ('href="https://example.org/"' in h if _markdown else True))
        code, h = get("/stub/h/item-001")
        expect("record view: a heading field the route names heads the panel over the title, and `hide` still hides", "<h1>Label of one</h1>" in h and "<dt>label</dt>" not in h)
        code, h = get("/stub/r/item-999")
        expect("record view: a refused answer is a 404 with the component's words", code == 404 and "does not exist" in h)
        code, h = get("/stub")
        expect("markdown view: the text rendered, ids and cite keys linked by every pattern",
               code == 200 and 'href="/stub/r/item-001"' in h and 'href="/lib/jen1990#lemma"' in h and "<h1>Index</h1>" in h if _markdown else code == 200 and 'href="/stub/r/item-001"' in h)
        code, h = get("/stub/lines")
        expect("lines view: the lines in a pre, linked", code == 200 and "<pre>" in h and 'href="/stub/r/item-002"' in h)
        code, h = get("/stub/tables")
        expect("tables view: one table per run", code == 200 and "<th>a</th>" in h and "<td>x</td>" in h)
        code, h = get("/stub/check")
        expect("check view: the verdict, problems, warnings and coverage", code == 200 and "1 problem" in h and "V1" in h and "w1" in h and "kinds" in h)
        expect("the header marks the entry of the page being read", 'aria-current="page">Check</a>' in h and h.split("<body>", 1)[1].count('aria-current="page"') == 1
               and 'aria-current="page">Open</a>' in get("/stub/list?state=open")[1])
        code, h = respond(site, "/stub/nowhere")
        expect("an unrouted path under a mount is a 404", code == 404)
        code, h = respond(site, "/elsewhere")
        expect("a path under no mount is a 404", code == 404)
        # --- a component with no `card` renders as it did
        site3 = Site([plain])
        code, h = get("/plain/list?state=done", site3)
        expect("a component with no `card`: the list is the table of rows it had, the id column linked, a state badge",
               code == 200 and h.count("<tr>") == 2 and "<th>id</th>" in h and 'href="/plain/r/item-002"' in h and "s-done" in h and "class=\"cd" not in h)
        code, h = get("/plain/list", site3)
        expect("a component with no `card`: paging as it was, and its `choices` still a select", "from=5" in h and "9 row(s)" in h and '<select name="state">' in h)
        code, h = get("/plain/r/item-001", site3)
        expect("a component with no `card`: the record is a key-value table under the title and its state, the summary one more field of it, refs small cards",
               code == 200 and "<br>A &lt;b&gt; &amp; the first</h1>" in h and "<th>summary</th><td>if a &lt; b &amp; c &gt; d</td>" in h
               and "<th>title</th>" not in h and '<table class="kv">' in h and 'class="rec"' not in h and 'class="mini' in h and "</b>: hidden" not in h)
        code, h = get("/plain/table", site3)
        expect("a component with no `card` but a `table` route lays its zones on a neutral face from `id` and `title`", code == 200 and "k-x" in h and "The whole deck" in h)
        expect("no page holds a script, a stylesheet or an image fetched from another host",
               all(not re.search(r"<script|<link|<img|@import|url\(|src=|<iframe", p) for p in pages) and len(pages) > 15)
        comps2 = [Component("stub", comps[0].command, root).load(), Component("other", comps[0].command, root).load()]
        expect("two components answering one mount: the first is kept", [c.name for c in first_per_mount(comps2)] == ["stub"])
    # --- a project's pages: the `[[page]]` tables of dashboard.toml, answered by this script as a component of its own
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as away:
        proj = Path(tmp) / "proj"
        (proj / "tools").mkdir(parents=True)
        (proj / "build").mkdir()
        (Path(away) / "secret.json").write_text('{"ok": true, "text": "outside"}')
        (proj / "build" / "link.json").symlink_to(Path(away) / "secret.json")
        (proj / "build" / "doc.json").write_text(json.dumps({"text": "# Terms\n\nA **term** and item-9."}))
        (proj / "build" / "list.json").write_text(json.dumps({"records": [{"id": "r1", "n": 4, "x": {"y": "deep"}}, {"id": "r2", "n": 5, "x": {"y": "more"}}]}))
        (proj / "build" / "lines.json").write_text(json.dumps({"rows": ["first line", "second line"]}))
        (proj / "build" / "check.json").write_text(json.dumps({"ok": False, "problems": [{"msg": "a planted problem"}], "warnings": ["w"], "coverage": {"n": 1}}))
        (proj / "build" / "rec.json").write_text(json.dumps({"records": [{"id": "r1", "title": "R one", "secret": "hide me", "doi": "10.1/x"}], "body": "the body"}))
        (proj / "build" / "tab.json").write_text(json.dumps({"zones": [{"kind": "deck", "owner": None, "title": "a zone", "count": 1, "note": "n", "room": None, "find": {}, "cards": [{"id": "c1", "title": "a card"}]}]}))
        (proj / "build" / "tabs.json").write_text(json.dumps({"alpha": [{"k": 1, "v": "one"}], "beta": [{"k": 2, "v": "two"}]}))
        (proj / "tools" / "ok.py").write_text('import json, sys\nprint(json.dumps({"ok": True, "text": "from the command " + " ".join(sys.argv[1:])}))\n')
        (proj / "tools" / "cwd.py").write_text('import json, os\nprint(json.dumps({"text": os.path.basename(os.getcwd())}))\n')
        (proj / "tools" / "exit3.py").write_text('import sys\nprint("{}")\nsys.stderr.write("it broke\\n")\nsys.exit(3)\n')
        (proj / "tools" / "slow.py").write_text('import time\ntime.sleep(8)\nprint("{}")\n')
        (proj / "tools" / "text.py").write_text('print("not json at all")\n')
        (proj / "tools" / "arr.py").write_text('print("[1, 2]")\n')
        py = json.dumps(sys.executable)
        toml = f"""
[[page]]
title = "Command"
path = "command"
view = "markdown"
run = [{py}, "tools/ok.py", "--json"]

[[page]]
title = "Where"
path = "where"
view = "markdown"
run = [{py}, "tools/cwd.py"]

[[page]]
title = "Terms"
path = "terms"
view = "markdown"
file = "build/doc.json"
workspace = "Field Notes"

[[page]]
title = "Items"
path = "reports/items"
view = "list"
file = "build/list.json"
workspace = "Field Notes"
columns = ["id", "n", "x.y"]
link = {{column = "id", path = "/pages-field-notes/reports/{{id}}"}}
params = ["grep"]
note = "kept"

[[page]]
title = "Lines"
path = "lines"
view = "lines"
file = "build/lines.json"
field = "rows"

[[page]]
title = "Check"
path = "verdict"
view = "check"
file = "build/check.json"

[[page]]
title = "Record"
path = "record"
view = "record"
file = "build/rec.json"
hide = ["secret"]
hrefs = {{doi = "https://doi.org/{{}}"}}

[[page]]
title = "Table"
path = "table"
view = "table"
file = "build/tab.json"
list = "/pages/command"

[[page]]
title = "Tables"
path = "tables"
view = "tables"
file = "build/tabs.json"
note = "two tables"
tables = [{{title = "Alpha", field = "alpha", columns = ["k", "v"]}}, {{title = "Beta", field = "beta"}}]

[[page]]
title = "Exits"
path = "exits"
view = "markdown"
run = [{py}, "tools/exit3.py"]

[[page]]
title = "Slow"
path = "slow"
view = "markdown"
run = [{py}, "tools/slow.py"]

[[page]]
title = "Text"
path = "text"
view = "markdown"
run = [{py}, "tools/text.py"]

[[page]]
title = "Array"
path = "array"
view = "markdown"
run = [{py}, "tools/arr.py"]

[[page]]
title = "Absent"
path = "absent"
view = "markdown"
file = "build/none.json"

[[page]]
title = "Outside"
path = "outside"
view = "markdown"
file = {json.dumps(str(Path(away) / "secret.json"))}

[[page]]
title = "Linked out"
path = "linked"
view = "markdown"
file = "build/link.json"

[[page]]
title = "Parent"
path = "parent"
view = "markdown"
file = "../elsewhere.json"

[[page]]
path = "no-title"
view = "markdown"
file = "build/doc.json"

[[page]]
title = "Gizmo"
path = "gizmo"
view = "gizmo"
file = "build/doc.json"

[[page]]
title = "Twin"
path = "command"
view = "markdown"
file = "build/doc.json"

[[page]]
title = "Template"
path = "a/{{name}}"
view = "markdown"
file = "build/doc.json"

[[page]]
title = "Spaced"
path = "a b"
view = "markdown"
file = "build/doc.json"

[[page]]
title = "Both"
path = "both"
view = "markdown"
file = "build/doc.json"
run = [{py}, "tools/ok.py"]

[[page]]
title = "Neither"
path = "neither"
view = "markdown"

[[page]]
title = "Tables without tables"
path = "bare-tables"
view = "tables"
file = "build/doc.json"
"""
        (proj / "dashboard.toml").write_text(toml)
        pages, problems = load_pages(proj)
        expect("every good page is read, with the workspace `Project` where it names none, and each bad entry is named once",
               [p["path"] for p in pages] == ["command", "where", "terms", "reports/items", "lines", "verdict", "record", "table", "tables", "exits", "slow", "text", "array",
                                              "absent", "outside", "linked", "parent"]
               and [p["workspace"] for p in pages][:4] == ["Project", "Project", "Field Notes", "Field Notes"] and len(problems) == 8)
        want = {"page 18 (no-title)": "no `title`", "page 19 (gizmo)": "view `gizmo`", "page 20 (command)": "page 1's too", "page 21 (a/{name})": "not one or more segments",
                "page 22 (a b)": "not one or more segments", "page 23 (both)": "not both", "page 24 (neither)": "not both", "page 25 (bare-tables)": "needs `tables`"}
        expect("each bad entry is named with its place and its reason: a key missing, an unknown view, two pages on one path, a bad path (a `{name}` segment, a space), both and neither of run and file, a `tables` view with no tables",
               all(any(k in x and v in x for x in problems) for k, v in want.items()))
        spaces = page_spaces(pages, problems)
        expect("the pages are one component a workspace: `/pages` for `Project` and `/pages-<name>` for another, the workspaces in the order of their first page; bad entries only still give `Project`",
               spaces == {"Project": "/pages", "Field Notes": "/pages-field-notes"} and page_spaces([], ["x"]) == {"Project": "/pages"} and page_spaces([], []) == {}
               and page_spaces([{"workspace": "A b"}, {"workspace": "a-b"}], []) == {"A b": "/pages-a-b", "a-b": "/pages-a-b-2"})
        pcomps = [c.load() for c in discover(proj, skills=proj / "nowhere")]
        expect("dashboard.toml mounts the pages through the same component path as any other: `pages` at /pages and `pages-field-notes`, each in its own workspace",
               [(c.name, c.mount, c.space) for c in pcomps] == [("pages", "/pages", "Project"), ("pages-field-notes", "/pages-field-notes", "Field Notes")]
               and pcomps[0].command[1] == str(Path(__file__).resolve()) and pcomps[0].protocol == 1)
        m0, m1 = pcomps[0].manifest, pcomps[1].manifest
        expect("the manifest answers one route and one navigation entry a page, the home the first page, and the bad entries on the first component alone",
               m0["component"] == "pages" and m0["home"] == "/pages/command" and [n["path"] for n in m0["nav"]][:2] == ["/pages/command", "/pages/where"]
               and len(m0["nav"]) == len(m0["routes"]) == 15 and len(m1["routes"]) == 2 and m1["home"] == "/pages-field-notes/terms"
               and len(m0["problems"]) == 8 and "problems" not in m1 and m1["routes"][1]["path"] == "/pages-field-notes/reports/items")
        by_path = {r["path"]: r for r in m0["routes"] + m1["routes"]}
        expect("a page's other keys are the route's, passed through to its view: columns, link, params, note, field, hide, hrefs, list, tables; a table asks the page's own command",
               by_path["/pages-field-notes/reports/items"]["columns"] == ["id", "n", "x.y"] and by_path["/pages-field-notes/reports/items"]["params"] == ["grep"]
               and by_path["/pages-field-notes/reports/items"]["note"] == "kept" and by_path["/pages-field-notes/reports/items"]["link"]["column"] == "id"
               and by_path["/pages/lines"]["field"] == "rows" and by_path["/pages/record"]["hide"] == ["secret"] and by_path["/pages/record"]["hrefs"] == {"doi": "https://doi.org/{}"}
               and by_path["/pages/table"]["list"] == "/pages/command" and by_path["/pages/tables"]["note"] == "two tables"
               and by_path["/pages/tables"]["tables"][0] == {"title": "Alpha", "field": "alpha", "columns": ["k", "v"], "run": ["page", "tables"]}
               and by_path["/pages/command"]["run"] == ["page", "command"] and "file" not in by_path["/pages/lines"] and "workspace" not in by_path["/pages/lines"])
        psite = Site(pcomps)

        def pget(path):
            return respond(psite, path)

        code, h = pget("/pages/command")
        expect("a `run` page: the command's JSON answer, started at the project root without a shell",
               code == 200 and "from the command --json" in h and pget("/pages/where")[1].count(">proj<") == 1)
        code, h = pget("/pages-field-notes/terms")
        expect("a `file` page in another workspace: the file's JSON as the answer, its Markdown rendered; the header shows both workspaces and that one marked",
               code == 200 and ("<strong>term</strong>" if _markdown else "term") in h and '<a href="/pages/command">Project</a>' in h and h.count('aria-current="true"') == 1
               and 'aria-current="true">Field Notes</a>' in h and ">Command<" not in h[:h.index("</header>")] and ">Items<" in h[:h.index("</header>")])
        code, h = pget("/pages-field-notes/reports/items")
        expect("the `list` view takes `columns`, a dotted column and a `link`", code == 200 and "<th>y</th>" in h and "<td>deep</td>" in h and 'href="/pages-field-notes/reports/r1"' in h)
        code, h = pget("/pages/lines")
        expect("the `lines` view takes `field`", code == 200 and "first line" in h and "second line" in h)
        code, h = pget("/pages/verdict")
        expect("the `check` view reads problems, warnings and coverage", code == 200 and "a planted problem" in h and "1 problem" in h)
        code, h = pget("/pages/record")
        expect("the `record` view takes `hide` and `hrefs`", code == 200 and "R one" in h and "hide me" not in h and 'href="https://doi.org/10.1/x"' in h)
        code, h = pget("/pages/table")
        expect("the `table` view takes `list`: a zone and its card", code == 200 and "A zone" in h and "a card" in h and '<a href="/pages/command">The whole deck</a>' in h)
        code, h = pget("/pages/tables")
        expect("the `tables` view takes `tables`, each a table of the one answer, with `columns` and `note`",
               code == 200 and "<h2>Alpha</h2>" in h and "<h2>Beta</h2>" in h and "<th>k</th>" in h and ">two<" in h and "two tables" in h)
        for path, why in (("exits", "exited 3: it broke"), ("text", "holds no JSON object"), ("array", "holds no JSON object"), ("absent", "build/none.json cannot be read"),
                          ("outside", "is outside the project root"), ("linked", "is outside the project root"), ("parent", "is outside the project root")):
            code, h = pget("/pages/" + path)
            expect(f"a failing page ({path}) answers `ok: false` with the reason as the problem", code == 500 and why in h)
        t0 = time.monotonic()
        slow = page_answer(proj, "slow", timeout=0.5)
        expect("a command that runs past the limit is stopped and answers `ok: false` with the limit as the problem",
               slow["ok"] is False and "ran past 0.5 seconds" in slow["problems"][0]["msg"] and time.monotonic() - t0 < 5 and PAGE_TIMEOUT == 30)
        gone = page_answer(proj, "gizmo")
        expect("a page that was not served does not exist", gone["ok"] is False and "does not exist" in gone["problems"][0]["msg"] and pget("/pages/gizmo")[0] == 404)
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--root", str(proj), "--workspace", "Field Notes", "--json", "page", "terms", "--grep", "x"],
                           capture_output=True, text=True)
        r2 = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--root", str(proj), "--json", "pages"], capture_output=True, text=True)
        r3 = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--root", str(proj), "--workspace", "Nowhere", "--json", "pages"], capture_output=True, text=True)
        expect("`--json page PATH` and `--json pages` answer one JSON object each (a route's query flags ignored), and a workspace with no page is `ok: false`",
               json.loads(r.stdout)["text"].startswith("# Terms") and json.loads(r2.stdout)["pages"]["mount"] == "/pages" and r.returncode == 0
               and json.loads(r3.stdout)["ok"] is False and r3.returncode == 1)
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--root", str(proj), "--list"], capture_output=True, text=True)
        lines = r.stdout.splitlines()
        expect("`--list` prints each component with its workspace, names every bad entry, and shows every page with its command or file",
               r.returncode == 0 and any(x.startswith("dashboard: pages at /pages ") and x.endswith("workspace Project") for x in lines)
               and any("pages-field-notes at /pages-field-notes" in x and x.endswith("workspace Field Notes") for x in lines)
               and sum(x.startswith("dashboard: pages: dashboard.toml: page ") for x in lines) == 8
               and any("page 20 (command): path `command` is page 1's too" in x for x in lines)
               and any(x.startswith("dashboard: page Command at /pages/command  markdown  workspace Project  run ") and "tools/ok.py --json" in x for x in lines)
               and any(x.startswith("dashboard: page Terms at /pages-field-notes/terms  markdown  workspace Field Notes  file build/doc.json") for x in lines))
        h = psite.home()
        expect("the components' page names the bad entries under the first pages component", h.count("is page 1&#x27;s too") == 1 and "no `title`" in h and h.count('class="bad small"') == 8)
        # the pages come after every component of the kit's own: `/` opens the kit's workspace, not `Project`
        sk = Path(away) / "plugin" / "skills"
        (sk / "stub").mkdir(parents=True)
        (sk / "stub" / "stub.py").write_text(STUB)
        (sk / "stub" / "component.toml").write_text('command = ["python3", "stub.py"]\nbindings = "stub.toml"\n')
        (proj / "stub.toml").write_text("")
        order = [c.name for c in discover(proj, skills=sk)]
        expect("the pages are mounted after the kit's own components, so that `/` opens the kit's workspace where one is mounted",
               order[0] == "stub" and order[-2:] == ["pages", "pages-field-notes"] and Site([c.load() for c in discover(proj, skills=sk)]).spaces[0] != "Project")
        # a command is run at a request alone, never at the start or by `--list`, and its children go with it at the limit
        mark = proj / "marker"
        (proj / "tools" / "mark.py").write_text(f'open({str(mark)!r}, "a").write("x")\nprint("{{}}")\n')
        (proj / "tools" / "kid.py").write_text(f'import subprocess, time\nsubprocess.Popen(["sleep", "31.{os.getpid()}"])\nopen({str(proj / "kid.pid")!r}, "w").write("1")\ntime.sleep(30)\n')
        (proj / "dashboard.toml").write_text(f'[[page]]\ntitle = "M"\npath = "m"\nview = "markdown"\nrun = [{py}, "tools/mark.py"]\n'
                                             f'[[page]]\ntitle = "K"\npath = "k"\nview = "markdown"\nrun = [{py}, "tools/kid.py"]\n')
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--root", str(proj), "--list"], capture_output=True, text=True)
        [c.load() for c in discover(proj, skills=sk)]
        expect("a page's command is not run by `--list` or by the mounting, only by a request for the page", not mark.exists())
        page_answer(proj, "m")
        expect("a page's command is run at each request", mark.read_text() == "x" and (page_answer(proj, "m"), mark.read_text())[1] == "xx")
        t0 = time.monotonic()
        kid = page_answer(proj, "k", timeout=1)
        took = time.monotonic() - t0
        left = subprocess.run(["pgrep", "-x", "-f", f"sleep 31.{os.getpid()}"], capture_output=True, text=True).stdout.split() if shutil.which("pgrep") else []
        expect("a command stopped at the limit leaves no child of its own running, and does not wait for it", kid["ok"] is False and not left and took < 10)
        (proj / "dashboard.toml").write_text('[[page]]\ntitle = "Only bad"\npath = "x"\nview = "gizmo"\nrun = ["x"]\n')
        only = [c.load() for c in discover(proj, skills=proj / "nowhere")]
        expect("a project whose every entry is bad is mounted all the same, to name them, with no route", [c.mount for c in only] == ["/pages"] and only[0].manifest["routes"] == []
               and "home" not in only[0].manifest and len(only[0].manifest["problems"]) == 1)
        code, h = respond(Site(only), "/")
        expect("with only bad entries `/` opens the components' page, which names them", code == 200 and "view `gizmo`" in h and h.count('class="bad small"') == 1)
    # --- the formal plugin's component, mounted from its own `component.toml` where its directory stands beside this plugin's
    fdir = Path(__file__).resolve().parents[4] / "formal" / "skills" / "land"
    if not (fdir / "component.toml").is_file() or not (fdir / "scripts" / "formal.py").is_file():
        print("  skip the formal component: the formal plugin does not stand beside this one (a per-skill install)")
    else:
        with tempfile.TemporaryDirectory() as ftmp:
            fproj = Path(ftmp) / "proj"
            (fproj / "scripts").mkdir(parents=True)
            (fproj / "ws" / "Lib").mkdir(parents=True)
            (fproj / "formal.toml").write_text('[workspace]\ndir = "ws"\n\n[manifest]\nfiles = ["scripts/decls.txt"]\n\n[packages]\nLib = "."\n')
            (fproj / "scripts" / "decls.txt").write_text(
                "# own roots: Lib\nmodule Lib 0\nmodule Lib.A 3\nmodule Lib.B 1\nmodule Lib.C 1\n"
                "Lib.A Lib.A.KB\nLib.A Lib.A.kb_le\nLib.A Lib.A.«x.y»\nLib.B Lib.B.Cond\nLib.C Lib.C.KB\naxiom Lib.A Lib.A.KB\n"
                "hypothesis Lib.A Lib.A.kb_le Lib.B.Cond\ninstance Lib.A Lib.A.kb_le DecidableEq\n"
                "uses Lib.A Lib.A.kb_le Lib.A.KB\nuses Lib.A Lib.A.«x.y» Lib.A.kb_le\n")
            fcomps = discover(fproj)
            fsite = Site([c.load() for c in fcomps])
            expect("the formal component is mounted from its `component.toml` where `formal.toml` stands, named `formal` though its skill is `land`, at /formal, in the workspace Formal",
                   [(c.name, c.mount, c.manifest["component"], c.space) for c in fcomps] == [("formal", "/formal", "formal", "Formal")] and fsite.spaces == ["Formal"]
                   and [n["label"] for n in fcomps[0].manifest["nav"]] == ["Modules", "Check"])
            expect("`/` opens the formal workspace at its home", respond(fsite, "/") == (302, "/formal"))
            code, h = respond(fsite, "/formal")
            expect("the modules page: each module a link to its page, with its package and counts",
                   code == 200 and 'href="/formal/m/Lib.A"' in h and "<th>package</th>" in h and "<th>axioms</th>" in h and ">Lib.C<" in h)
            code, h = respond(fsite, "/formal?grep=c")
            expect("the modules page passes `grep` to the command: a word of the module's name narrows", code == 200 and ">Lib.C<" in h and ">Lib.A<" not in h)
            code, h = respond(fsite, "/formal/m/Lib.A")
            expect("a module's page: its declarations with kind and axiom, each a link to the declaration; the dots of the module's name carried",
                   code == 200 and 'href="/formal/d/Lib.A.kb_le"' in h and 'href="/formal/d/Lib.A.%C2%ABx.y%C2%BB"' in h and ">public<" in h and "<th>axiom</th>" in h)
            code, h = respond(fsite, "/formal/d/Lib.A.kb_le")
            expect("a declaration's page: its fields, the conditions and instance classes, and the `uses` section as small cards linked by the `formal:` form",
                   code == 200 and "Lib.B.Cond" in h and "DecidableEq" in h and "<h2>Uses</h2>" in h and 'href="/formal/d/Lib.A.KB"' in h
                   and "<h2>Used by</h2>" in h and 'href="/formal/d/Lib.A.%C2%ABx.y%C2%BB"' in h)
            code, h = respond(fsite, "/formal/d/Lib.A.%C2%ABx.y%C2%BB")
            expect("a name with dots inside « » and the name's own dots arrive whole, from the encoded path to the command", code == 200 and "Lib.A.«x.y»" in h and "Lib.A.kb_le" in h)
            code, h = respond(fsite, "/formal/d/KB")
            expect("a name several declarations carry lists each reading as a card", code == 200 and "<h2>Readings</h2>" in h and "Lib.A.KB" in h and "Lib.C.KB" in h)
            code, h = respond(fsite, "/formal/d/Lib.A.nope")
            expect("a name no declaration carries is a 404 with the command's words", code == 404 and "not found" in h)
            code, h = respond(fsite, "/formal/check")
            expect("the check page renders the verdict, the problems and the coverage", code == 200 and "<h2>Coverage</h2>" in h and "scripts/decls.txt" in h)
            code, h = respond(fsite, "/formal/m/Lib.Nope")
            expect("a module the manifests lack is a 404", code == 404)
    print(f"dashboard selftest: {'OK' if not failures else str(len(failures)) + ' FAILED: ' + '; '.join(failures)}")
    return 0 if not failures else 1
