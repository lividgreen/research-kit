# The selftest of setup.py, run by `setup.py --selftest` in that script's own names, which is why it imports nothing.

def kit_settings(p, ref, enabled=("research@research-kit",)):
    """A project's .claude/settings.json with the kit's marketplace at `ref` and the plugins enabled."""
    (p / ".claude").mkdir(parents=True, exist_ok=True)
    (p / ".claude" / "settings.json").write_text(json.dumps({
        "extraKnownMarketplaces": {"research-kit": {"source": {"source": "github", "repo": KIT_REPO, "ref": ref}}},
        "enabledPlugins": {n: True for n in enabled}}), encoding="utf-8")


def kit_hooks(p, rev):
    (p / ".pre-commit-config.yaml").write_text(f"repos:\n- repo: https://github.com/lividgreen/research-kit\n  rev: {rev}\n  hooks:\n  - id: flow-check\n", encoding="utf-8")


def latex_scenarios(tmp, expect):
    """Where the LaTeX documents are: what both probes name."""
    p = tmp / "latex"
    for d in ("blueprint/src/chapter", "papers/sec", "figs", ".hidden", "plain", "clone/.git"):
        (p / d).mkdir(parents=True)
    for name, text in (("blueprint/src/chapter/a.tex", "x"), ("papers/main.tex", "% c\n\\documentclass[11pt]{article}\n"), ("papers/sec/s.tex", "x"),
                       ("figs/f.tex", "\\documentclass{standalone}\n"), (".hidden/h.tex", "\\documentclass{article}\n"), ("clone/c.tex", "\\documentclass{article}\n"),
                       ("plain/n.tex", "% \\documentclass{article}\n")):
        (p / name).write_text(text, encoding="utf-8")
    expect("the LaTeX documents are the folders of a .tex with a \\documentclass and blueprint/src, a figure's, a comment's, a hidden "
           "folder's and a nested repository's being none", latex_globs(p) == ["blueprint/src/**/*.tex", "papers/**/*.tex"], str(latex_globs(p)))
    items = {it["item"]: it for it in probe(p)["project"]}
    expect("the probe names them", "blueprint/src/**/*.tex, papers/**/*.tex" in items.get("LaTeX documents", {}).get("detail", ""))
    (p / "root.tex").write_text("\\documentclass{book}\n", encoding="utf-8")
    expect("a main file at the root takes the root's files and each folder that is no document's own",
           latex_globs(p) == ["*.tex", "figs/**/*.tex", "plain/**/*.tex", "blueprint/src/**/*.tex", "papers/**/*.tex"], str(latex_globs(p)))
    pending = lambda: "`### Reviews`" in str([s for s in probe(p)["upgrade"]["steps"] if s["item"] == "instructions"])
    before = pending()
    (p / "papers" / "sec" / "s.tex").write_text("\\printbibliography\n", encoding="utf-8")
    expect("a LaTeX document that writes a bibliography asks for the reviews part, as a References section does", not before and pending(),
           str(probe(p)["upgrade"]))
    (tmp / "no-latex").mkdir()
    expect("a tree with none has no item", not any(it["item"] == "LaTeX documents" for it in probe(tmp / "no-latex")["project"]))


def installed_scenarios(tmp, v, expect):
    """The pins against an install record: which entry is the project's, and the steps and releases each case names."""
    p = tmp / "pinned"
    p.mkdir()
    kit_hooks(p, f"v{v}")
    kit_settings(p, KIT_FOLLOW)
    rec = tmp / "installed_plugins.json"
    entry = lambda scope, version, project=p: {"scope": scope, **({"projectPath": str(project)} if scope != "user" else {}),
                                               "installPath": str(tmp / "cache" / version), "version": version}

    def against(plugins):
        rec.write_text(json.dumps({"version": 2, "plugins": plugins}), encoding="utf-8")
        return kit_pins(p, v, rec)
    r = against({"research@research-kit": [entry("project", "0.0.1", tmp / "elsewhere"), entry("user", "0.0.2"), entry("project", v)],
                 "other@elsewhere": [entry("project", "9.9.9")]})
    expect("the project's own entry is read over a user one and another project's, and another marketplace's plugin is not",
           r["ok"] and f"research@research-kit is installed at v{v} (project scope)" in r["detail"] and "other@elsewhere" not in r["detail"], r["detail"])
    r = against({"research@research-kit": [entry("project", v), entry("local", "0.0.1")]})
    expect("a local entry for the project stands over its project one", not r["ok"] and "(local scope)" in r["detail"]
           and "claude plugin update research@research-kit --scope local" in r["commands"], r["detail"])
    r = against({"research@research-kit": [entry("user", v)]})
    expect("a user entry stands where the project has none", r["ok"] and "(user scope)" in r["detail"], r["detail"])
    kit_settings(p, KIT_FOLLOW, ("research@research-kit", "formal@research-kit"))
    r = against({"research@research-kit": [entry("project", v)], "formal@research-kit": [entry("project", "0.0.1")]})
    expect("an installed plugin behind the pins is named, with the update that moves it and the releases between to read",
           not r["ok"] and "formal@research-kit differs from" in r["detail"]
           and r["commands"][:2] == ["claude plugin marketplace update research-kit", "claude plugin update formal@research-kit --scope project"]
           and "update research@" not in " ".join(r["commands"]) and f"after v0.0.1 up to v{v}" in str(r["releases"]) and kit_changelog(f"v{v}") in str(r["releases"]),
           f"{r['detail']} {r['commands']} {r['releases']}")
    r = against({"research@research-kit": [entry("project", v)]})
    expect("a plugin the settings enable and the record lacks is named with its install",
           not r["ok"] and "formal@research-kit (not installed)" in r["detail"] and "claude plugin install formal@research-kit --scope project" in r["commands"])
    kit_settings(p, "v0.0.1")
    kit_hooks(p, "v0.0.1")
    r = against({"research@research-kit": [entry("project", v)]})
    expect("pins behind the installed plugin move to its tag: the ref edited to follow the releases, the marketplace added at it, the hooks' rev set, the restart",
           not r["ok"] and r["target"] == f"v{v}" and [c.split(" ")[0] for c in r["commands"]] == ["edit", "claude", "set", "restart"]
           and f"to {KIT_FOLLOW} in .claude/settings.json" in r["commands"][0] and r["commands"][1] == f"claude plugin marketplace add '{KIT_REPO}#{KIT_FOLLOW}' --scope project"
           and "the hooks' rev and the marketplace's ref differ" in r["detail"] and f"after v0.0.1 up to v{v}" in str(r["releases"])
           and r["commands"][2] == f"set the hooks' `rev` to v{v} in .pre-commit-config.yaml, on the kit's entry by hand "
           "(`prek autoupdate` or `pre-commit autoupdate` moves every repository's `rev` in the file, the others' too)", str(r["commands"]))
    kit_settings(p, "v99.0.0")
    kit_hooks(p, "v99.0.0")
    r = against({"research@research-kit": [entry("project", v)]})
    expect("pins ahead of the installed plugin move the plugin, and the plugin this runs from is named; the hooks stay",
           not r["ok"] and r["target"] == "v99.0.0" and "claude plugin update research@research-kit --scope project" in r["commands"]
           and any(c.startswith("move the plugin this runs from to v99.0.0") for c in r["commands"]) and not any(c.startswith("set the hooks") for c in r["commands"]),
           str(r["commands"]))
    kit_settings(p, "main")
    kit_hooks(p, "0123abcd")
    r = against({"research@research-kit": [entry("project", v)]})
    expect("a rev that is no release tag is the target as it stands, and no releases are named",
           not r["ok"] and r["target"] == "0123abcd" and r["releases"] is None and "the newest" not in r["detail"])
    rec.write_text("{", encoding="utf-8")
    expect("an unreadable install record is said so and compares no plugin", "absent or unreadable" in kit_pins(p, v, rec)["detail"])


def latest_scenarios(tmp, v, expect):
    """The pins held to the latest release, the request answered by stand-ins: never the network."""
    p = tmp / "latest"
    p.mkdir()
    kit_hooks(p, f"v{v}")
    kit_settings(p, KIT_FOLLOW)
    rec = tmp / "latest_plugins.json"
    rec.write_text(json.dumps({"version": 2, "plugins": {"research@research-kit": [
        {"scope": "project", "projectPath": str(p), "installPath": str(tmp / "cache" / v), "version": v}]}}), encoding="utf-8")
    r = kit_pins(p, v, rec, latest=lambda: ("v99.0.0", None))
    expect("a latest release newer than every pin moves every pin to it, with the releases between to read",
           not r["ok"] and r["target"] == "v99.0.0" and r["latest"] == "v99.0.0" and r["detail"].startswith("the latest release is v99.0.0;")
           and "from v99.0.0, the latest release: move every pin to it" in r["detail"]
           and [c.split(" ")[0] for c in r["commands"]] == ["claude", "claude", "set", "move", "restart"]
           and r["commands"][0] == "claude plugin marketplace update research-kit" and f"follows ref {KIT_FOLLOW}" in r["detail"]
           and f"after v{v} up to v99.0.0" in str(r["releases"]), f"{r['detail']} {r['commands']} {r['releases']}")
    s = {x["item"]: x for x in upgrade(p, r)}
    expect("the upgrade's pins step names the latest release", s["pins"]["state"] == "pending" and "moves to v99.0.0, the latest release" in s["pins"]["detail"])
    r = kit_pins(p, v, rec, latest=lambda: (f"v{v}", None))
    expect("pins agreeing at the latest release are ok", r["ok"] and r["target"] == f"v{v}" and r["detail"].startswith(f"the latest release is v{v};"), r["detail"])
    expect("the upgrade's pins step says the pins are at the latest release", upgrade(p, r)[0]["detail"] == f"at one tag, v{v}, the latest release")
    kit_settings(p, f"v{v}")
    r = kit_pins(p, v, rec, latest=lambda: (f"v{v}", None))
    expect(f"a marketplace pinned to a tag, the latest one included, is off, its step the move to {KIT_FOLLOW}",
           not r["ok"] and "the marketplace's ref differs" in r["detail"] and "which stops there" in r["detail"]
           and [c.split(" ")[0] for c in r["commands"]] == ["edit", "claude", "restart"]
           and r["commands"][1] == f"claude plugin marketplace add '{KIT_REPO}#{KIT_FOLLOW}' --scope project", f"{r['detail']} {r['commands']}")
    kit_settings(p, KIT_FOLLOW)
    kit_hooks(p, "v0.0.1")
    r = kit_pins(p, v, rec, latest=lambda: (None, "no network"))
    expect("where the latest release could not be read the pins are compared among themselves, against the newest of them, and it is said so",
           not r["ok"] and r["target"] == f"v{v}" and r["latest"] is None and r["latest_unread"] == "no network"
           and r["detail"].startswith("the latest release could not be read (no network), so the pins are compared among themselves;")
           and f"the hooks' rev differs from v{v}, the newest of them" in r["detail"], r["detail"])
    kit_hooks(p, f"v{v}")
    expect("pins at one tag where the latest release could not be read say so in the upgrade step",
           "could not be read" in upgrade(p, kit_pins(p, v, rec, latest=lambda: (None, "no network")))[0]["detail"])
    expect("the pins at one tag print PENDING where they differ, every other item MISSING where not ok and ok where it is",
           mark({"item": "pins at one tag", "ok": False, "need": "recommended"}) == "PENDING"
           and mark({"item": "pins at one tag", "ok": True, "need": "recommended"}) == "ok     "
           and mark({"item": "claude", "ok": False, "need": "needed"}) == "MISSING")
    # kit_latest itself, its request answered by stand-ins for urlopen
    saved_env, saved_open = os.environ.pop("RESEARCH_KIT_OFFLINE", None), urllib.request.urlopen
    asked = []

    class Answer:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return self.body

    def answering(body=None, error=None):
        def fake(req, timeout=None):
            asked.append((req.full_url, req.get_header("User-agent"), timeout))
            if error:
                raise error
            return Answer(body)
        return fake
    try:
        urllib.request.urlopen = answering(b'{"tag_name": "v1.2.3", "name": "v1.2.3"}')
        expect("the latest release is read from GitHub's API, its tag_name, with a generic User-Agent and a short timeout",
               kit_latest() == ("v1.2.3", None) and asked == [(KIT_LATEST, "research-kit-probe", 5)], str(asked))
        slow = []

        def timing_out(times, body=b'{"tag_name": "v1.2.4"}'):
            def fake(req, timeout=None):
                slow.append(timeout)
                if len(slow) <= times:
                    raise TimeoutError("The read operation timed out")
                return Answer(body)
            return fake
        urllib.request.urlopen = timing_out(1)
        expect("a timeout is asked once more, at ten seconds, and the second answer read", kit_latest() == ("v1.2.4", None) and slow == [5, 10], str(slow))
        slow.clear()
        urllib.request.urlopen = timing_out(2)
        expect("two timeouts give up with the reason, after one retry", kit_latest() == (None, "The read operation timed out") and slow == [5, 10], str(slow))
        slow.clear()
        urllib.request.urlopen = lambda req, timeout=None: (slow.append(timeout), (_ for _ in ()).throw(urllib.error.URLError(TimeoutError("timed out"))))[1]
        expect("a timeout wrapped as a URLError is retried too", kit_latest() == (None, "timed out") and slow == [5, 10], str(slow))
        asked.clear()
        urllib.request.urlopen = answering(error=urllib.error.URLError("[Errno -3] Temporary failure in name resolution"))
        expect("no network is said by its reason, and not asked again", kit_latest() == (None, "[Errno -3] Temporary failure in name resolution") and len(asked) == 1)
        urllib.request.urlopen = answering(error=urllib.error.HTTPError(KIT_LATEST, 403, "rate limit exceeded", {}, None))
        expect("an HTTP refusal is said with its code", kit_latest()[1] == "HTTP Error 403: rate limit exceeded")
        urllib.request.urlopen = answering(b'{"message": "Not Found"}')
        expect("an answer naming no release tag is no latest release", kit_latest() == (None, "the latest release names no release tag (None)"))
        urllib.request.urlopen = answering(b"<html>")
        expect("an answer that is no JSON is no latest release", kit_latest()[0] is None)
        os.environ["RESEARCH_KIT_OFFLINE"] = "1"
        asked.clear()
        expect("RESEARCH_KIT_OFFLINE skips the request", kit_latest() == (None, "RESEARCH_KIT_OFFLINE is set") and asked == [])
    finally:
        urllib.request.urlopen = saved_open
        os.environ["RESEARCH_KIT_OFFLINE"] = saved_env or "1"


def upgrade_scenarios(tmp, v, expect):
    """The upgrade section over a tree the sibling flow script wrote: nothing pending, then an older model's field and
    binding, a stale index, an unreadable flow.toml, a flow script that is not there; the probe writes nothing."""
    u = tmp / "upgrade"
    u.mkdir()
    steps = lambda flow=FLOW: {s["item"]: s for s in upgrade(u, kit_pins(u, v), flow)}
    expect("with no flow.toml there are no records to migrate", steps()["records"]["state"] == "none")
    pins = lambda: kit_pins(u, v, tmp / "none.json")  # no install record of this machine's
    line = lambda: migrate_pointer(u, upgrade(u, pins()))
    expect("a project never set up: the line sends to `/research:init` and proposes no migration",
           line() == MIGRATE_NEVER and "`/research:init`" in MIGRATE_NEVER and "/research:migrate" not in MIGRATE_NEVER, str(line()))
    if not FLOW.is_file():
        print(f"  --  the upgrade's flow steps not tested: no flow skill beside this one ({FLOW})")
        return
    flow = lambda *a: subprocess.run([sys.executable, str(FLOW), *a], capture_output=True, text=True, cwd=u)
    flow("init", "--log", "WORKLOG.md")
    (tmp / "chore.md").write_text("Do the chore, and say it is done.\n", encoding="utf-8")  # a task is minted with its body; the file is outside the tree it mints into
    flow("task", "a chore", "--summary", "A chore of the project's own.", "--body", str(tmp / "chore.md"), "--tag", "upkeep")
    s = steps()
    expect("a tree the flow wrote has no upgrade step pending", s["records"]["state"] == "ok" and s["index"]["state"] == "ok", str(s))
    bound = (u / "flow.toml").read_text(encoding="utf-8")
    expect("`instructions` pending alone, which the setup takes, draws no line on a migration",
           steps()["instructions"]["state"] == "pending" and line() is None, str(line()))
    (u / "CLAUDE.md").write_text("## Records and method\n", encoding="utf-8")
    expect("set up and current: no line", line() is None, str(line()))
    behind = re.sub(r'(?m)^release = "v[^"]*"$', 'release = "v0.0.1"', bound)
    (u / "flow.toml").write_text(behind, encoding="utf-8")
    expect("set up and behind: the line names `/research:migrate` and the pending step", behind != bound
           and line() == "run `/research:migrate`, which takes what a move to the release asks: setup", str(line()))
    (u / "CLAUDE.md").unlink()
    expect("behind with `instructions` pending too, the line names both",
           str(line()).endswith("asks: setup, instructions"), str(line()))
    (u / "flow.toml").write_text(bound, encoding="utf-8")
    (u / "flow.toml").write_text(bound + '\n[role.prover]\ntier = "x"\n', encoding="utf-8")
    s = steps()
    expect("a table the flow does not read is named in the records step, which stays ok",
           s["records"]["state"] == "ok" and "notes that the flow reads no `[role.prover]` of flow.toml" in s["records"]["detail"], str(s["records"]))
    (u / "flow.toml").write_text(bound, encoding="utf-8")
    task = next((u / "records").rglob("task-0001-*.md"))
    task.write_text("".join(l for l in task.read_text(encoding="utf-8").splitlines(True) if not l.startswith("after:")), encoding="utf-8")
    with open(u / "flow.toml", "a", encoding="utf-8") as f:
        f.write('\n[task]\ndefault_kind = "work"\n')
    snapshot = lambda: {q: q.read_bytes() for q in sorted(u.rglob("*")) if q.is_file()}
    before = snapshot()
    rep = probe(u)
    s = {x["item"]: x for x in rep["upgrade"]["steps"]}
    expect("an older model's field and binding are counted, with `flow doctor --fix` and `flow doctor`",
           s["records"]["state"] == "pending" and "1 mechanical edit(s) (1 field) and 1 thing(s) for the hand" in s["records"]["detail"]
           and s["records"]["commands"][0].startswith("flow doctor --fix ") and s["records"]["commands"][1].startswith("flow doctor  "), str(s["records"]))
    expect("the probe ran the flow's doctor and index check and wrote nothing", snapshot() == before)
    expect("the report shows the upgrade section and counts what is pending",
           "\nupgrade (" in render(rep) and "PENDING  records:" in render(rep) and "upgrade step(s) pending: records" in render(rep).splitlines()[-1])
    (u / "records" / "INDEX.md").unlink()
    s = steps()
    expect("a stale index is named with `flow index`, and the doctor's fix as what refreshes it",
           s["index"]["state"] == "pending" and s["index"]["commands"] == ["flow index"] and "doctor --fix" in s["index"]["detail"])
    s = steps(tmp / "nowhere" / "flow.py")
    expect("where the flow skill's script is not beside this one, the records' step says it could not be checked",
           s["records"]["state"] == "not run" and "could not be checked" in s["records"]["detail"] and "index" not in s)
    (u / "flow.toml").write_text("[paths\n", encoding="utf-8")
    s = steps()
    expect("a flow.toml the flow cannot read leaves the steps not run, with the flow's words",
           s["records"]["state"] == "not run" and "gave no answer: " in s["records"]["detail"] and "could not run" not in s["records"]["detail"]
           and "NOT RUN" in render(probe(u)), s["records"]["detail"])


def forms_scenarios(tmp, v, expect):
    """The restart the pins step asks only where a plugin or the marketplace moves, the evidence forms the person was never
    offered, and the tracked files that name a path to one of the kit's scripts."""
    # end to end: hooks behind alone, then a plugin behind too
    q = tmp / "restart"
    q.mkdir()
    kit_hooks(q, "v0.0.1")
    pins = kit_pins(q, v, tmp / "none.json", latest=lambda: (f"v{v}", None), dirty=lambda root: ([], None))
    pin = next(x for x in upgrade(q, pins, tmp / "nowhere.py") if x["item"] == "pins")
    expect("a project whose hooks alone are behind is told to set the rev and read the pins again, with no restart",
           pin["state"] == "pending" and pin["commands"][-1] == "read the pins again" and not any("restart" in c for c in pin["commands"]), str(pin["commands"]))
    kit_settings(q, "v0.0.1")
    pins = kit_pins(q, v, tmp / "none.json", latest=lambda: (f"v{v}", None), dirty=lambda root: ([], None))
    pin = next(x for x in upgrade(q, pins, tmp / "nowhere.py") if x["item"] == "pins")
    expect("a marketplace at a tag as well asks the restart",
           pin["commands"][-1] == RESTART and any(c.startswith("edit the `ref`") for c in pin["commands"]), str(pin["commands"]))
    kit_settings(q, KIT_FOLLOW)
    kit_hooks(q, f"v{v}")
    pins = kit_pins(q, "0.0.1", tmp / "none.json", latest=lambda: (f"v{v}", None), dirty=lambda root: ([], None))
    expect("the plugin this runs from behind asks the restart", pins["commands"][-1] == RESTART and any(c.startswith("move the plugin") for c in pins["commands"]), str(pins["commands"]))
    (q / ".pre-commit-config.yaml").write_text("repos:\n- repo: local\n  hooks:\n  - id: flow-check\n    name: flow-check\n    entry: python3 plugins/research/skills/flow/scripts/flow.py check\n    language: system\n", encoding="utf-8")
    pins = kit_pins(q, v, tmp / "none.json", latest=lambda: (f"v{v}", None), dirty=lambda root: ([], None))
    expect("local hooks alone to replace end `read the pins again` with no restart",
           any(c.startswith("replace the local hooks") for c in pins["commands"]) and pins["commands"][-1] == "read the pins again" and not any("restart" in c for c in pins["commands"]), str(pins["commands"]))
    rec = tmp / "restart_installed.json"
    rec.write_text(json.dumps({"version": 2, "plugins": {"research@research-kit": [{"scope": "project", "projectPath": str(q), "installPath": str(tmp / "cache"), "version": "0.0.1"}]}}), encoding="utf-8")
    pins = kit_pins(q, v, rec, latest=lambda: (f"v{v}", None), dirty=lambda root: ([], None))
    expect("an installed plugin behind asks the restart", any(c.startswith("claude plugin update") for c in pins["commands"]) and pins["commands"][-1] == RESTART, str(pins["commands"]))
    # the formal plugin's line
    expect("the line on the formal plugin says to run `formal probe`, and the formal setup only where that probe proposes something",
           "`formal probe`" in FORMAL_LINE and "only where that probe proposes something" in FORMAL_LINE and FORMAL_LINE.count("/formal:migrate") == 1)
    # the forms the flow ships are the setup's list
    kept = re.search(r"^SHIPPED_FORMS = \((.*?)\)", FLOW.read_text(encoding="utf-8"), re.M) if FLOW.is_file() else None
    expect("the shipped forms are the flow's own", kept is not None and tuple(re.findall(r'"([^"]+)"', kept.group(1))) == SHIPPED_FORMS)
    # the evidence forms offered
    f = tmp / "forms"
    f.mkdir()
    step = lambda: forms_step(f)
    expect("no flow.toml is a first setup: no step to take, every form to be put", step()["state"] == "none" and "first setup" in step()["detail"])
    toml = lambda text: (f / "flow.toml").write_text(text, encoding="utf-8")
    toml('[paths]\nrecords = "records"\n[evidence]\nforms = ["stated"]\n')
    r = step()
    expect("a flow.toml with no `offered` is pending, the key to be written with every form known now and nothing asked",
           r["state"] == "pending" and "has no `[evidence] offered`" in r["detail"] and "and nothing is asked" in r["detail"]
           and r["commands"] == ['run `flow doctor --fix`, which writes `[evidence] offered` with every form the flow knows (formal, statistical, peer-reviewed, stated, reference), and ask nothing'], str(r))
    every = '"formal", "statistical", "peer-reviewed", "stated", "reference"'
    for what, text, why in (("no `[evidence]` table", '[paths]\nrecords = "records"\n', "flow.toml has no `[evidence]` table"),
                            ("an `[evidence]` with no `forms` line", '[evidence]\n# forms = ["stated"]\n', "no `forms` line stands in `[evidence]`"),
                            ("mixed line ends", '[evidence]\r\nforms = ["stated"]\n', "the file's line ends are mixed")):
        f.joinpath("flow.toml").write_bytes(text.encode())
        r = step()
        expect(f"where `offered` is absent and the doctor cannot write it ({what}), the command says what to add by hand and names no doctor",
               r["state"] == "pending" and len(r["commands"]) == 1 and r["commands"][0].startswith(f"add `offered = [{every}]`")
               and why in r["commands"][0] and "doctor" not in r["commands"][0], str(r))
    toml('[evidence]\nforms = ["stated", "measured"]\noffered = [\n  "formal",\n]\n')
    r = step()
    expect("where `offered` stands over several lines the missing form of `forms` is to be added by hand, and no doctor is named",
           r["state"] == "pending" and r["commands"][0] == "add stated, measured to the `offered` line of flow.toml by hand (`offered` is written over several lines or is no list), and ask nothing"
           and offered_by_hand(f) is not None, str(r))
    toml('[evidence]\nforms = ["stated"]\noffered = "formal"\n')
    r = step()
    expect("an `offered` that is no list is to be replaced by hand, not added a second time, and no doctor is named",
           r["state"] == "pending" and len(r["commands"]) == 1 and r["commands"][0].startswith(f"replace the `offered` line of flow.toml by hand with `offered = [{every}]`")
           and "doctor" not in r["commands"][0], str(r))
    toml('[evidence]\nforms = ["stated", "measured"]\noffered = ["formal"]  # kept\n')
    expect("a one-line `offered` and a `forms` line are what the doctor writes: no hand", offered_by_hand(f) is None and "flow doctor --fix" in step()["commands"][0])
    toml('[evidence]\nforms = ["stated"]\noffered = ["formal", "statistical", "peer-reviewed", "stated"]\n')
    r = step()
    expect("a shipped form in neither list is named alone, to be put to the person in one question and added whatever the answer",
           r["state"] == "pending" and r["detail"].startswith("reference is known to the flow, in neither list")
           and len(r["commands"]) == 1 and r["commands"][0] == "put reference alone to the person, in one question, then run `flow forms --offered reference` whatever the answer"
           and "by hand" not in r["commands"][0], str(r))
    toml('[evidence]\noffered = ["formal", "statistical", "peer-reviewed", "stated", "reference"]\nforms = ["stated"]\n')
    expect("every shipped form offered is ok, whatever `forms` holds", step()["state"] == "ok" and step()["commands"] == [])
    toml('[evidence]\noffered = ["formal", "statistical", "peer-reviewed", "stated", "reference"]\n[evidence.resolvers]\nspectra = ["spectra", "resolve"]\nnotes = []\n')
    r = step()
    expect("a form bound under `[evidence.resolvers]`, a disabled binding too, is a form the flow knows and is pending where not offered",
           r["state"] == "pending" and r["detail"].startswith("spectra, notes are known to the flow") and "put spectra, notes alone" in r["commands"][0]
           and "then run `flow forms --offered spectra --offered notes` whatever the answer" in r["commands"][0], str(r))
    toml('[evidence]\nforms = ["stated"]\noffered = ["formal", "statistical", "peer-reviewed", "stated"]   # kept\n')
    r = step()
    ran = subprocess.run([sys.executable, str(FLOW), "forms", "--offered", "reference"], cwd=f, capture_output=True, text=True) if FLOW.is_file() else None
    expect("the probe's `forms` step is ok after the command it names has run, the file's comment kept",
           r["state"] == "pending" and "then run `flow forms --offered reference`" in r["commands"][0] and ran is not None and ran.returncode == 0
           and step()["state"] == "ok" and (f / "flow.toml").read_text(encoding="utf-8").endswith('"stated", "reference"]   # kept\n'),
           str(r) + (ran.stdout[:200] + ran.stderr[:200] if ran else ""))
    toml('[evidence]\nforms = ["stated"]\noffered = [\n  "formal",\n]\n')
    r = step()
    expect("where the doctor cannot write `offered` (over several lines), a form in neither list stays put to the person and added by hand, no command of the flow named",
           r["state"] == "pending" and r["commands"][-1] == "put statistical, peer-reviewed, reference alone to the person, in one question, and add them to the `offered` line of flow.toml by hand "
           "(`offered` is written over several lines or is no list) whatever the answer" and "--offered" not in r["commands"][-1], str(r))
    toml('[evidence]\nforms = ["stated", "measured"]\noffered = ["formal", "statistical", "peer-reviewed", "stated"]\n')
    r = step()
    expect("a form of `forms` that is not offered is named apart from the shipped form in neither list: the first for the doctor, the second for the person",
           r["state"] == "pending" and r["detail"] == "measured is in `[evidence] forms` and not in `[evidence] offered`, so the person accepted it; "
           "reference is known to the flow, in neither list, so the person was never offered it"
           and r["commands"][0] == "run `flow doctor --fix`, which adds measured to `[evidence] offered`, and ask nothing"
           and r["commands"][1].startswith("put reference alone to the person, in one question") and "/research:" not in " ".join(r["commands"]), str(r))
    toml('[evidence]\nforms = ["stated", "measured"]\noffered = ["formal", "statistical", "peer-reviewed", "stated", "reference"]\n')
    r = step()
    expect("a form of `forms` alone missing leaves one command, the doctor's", r["state"] == "pending" and len(r["commands"]) == 1 and r["commands"][0].startswith("run `flow doctor --fix`"), str(r))
    toml('[evidence]\nforms = ["stated"]\n# offered = ["stated"]\n')
    expect("a key commented out is a decline: ok, nothing to write", step()["state"] == "ok" and "a decline" in step()["detail"])
    # the probe and the flow know the same forms: the flow's `forms` listing and the probe's, read from one flow.toml each
    for text in ('[evidence]\nforms = ["stated", "measured"]\n', '[evidence]\n[evidence.resolvers]\nspectra = ["spectra", "resolve"]\nformal = []\n',
                 '[evidence]\nforms = ["stated", "spectra"]\n[evidence.resolvers]\nspectra = ["spectra", "resolve"]\n', '[paths]\nrecords = "records"\n'):
        toml(text)
        got = subprocess.run([sys.executable, str(FLOW), "forms", "--json"], cwd=f, capture_output=True, text=True)
        try:
            flows = [x["form"] for x in json.loads(got.stdout)["forms"]]
        except (ValueError, KeyError):
            flows = None
        expect("the forms the probe knows are the ones the flow's `forms` lists, one flow.toml read by both",
               flows is not None and sorted(known_forms(tomllib.loads(text).get("evidence", {}))[0]) == sorted(flows), f"{text!r}: {got.stdout[:200]} {got.stderr[:200]}")
    toml('[evidence]\noffered = ["formal", "statistical", "peer-reviewed", "stated", "reference", "spectra", "notes"]\n[evidence.resolvers]\nspectra = ["spectra", "resolve"]\nnotes = []\n')
    expect("a bound form that is offered is ok", step()["state"] == "ok")
    toml('[evidence]\noffered = "formal"\n')
    expect("an `offered` that is no list is pending, said to be no list", step()["state"] == "pending" and "is no list" in step()["detail"])
    toml("[evidence\n")
    expect("a flow.toml that does not parse leaves the step not run", step()["state"] == "not run")
    toml('[evidence]\noffered = ["formal"]\n')
    before = {q: q.read_bytes() for q in sorted(f.rglob("*")) if q.is_file()}
    rep = probe(f)
    expect("the probe lists the step among the upgrade steps, before the instructions, and wrote nothing",
           [x["item"] for x in rep["upgrade"]["steps"]][-2:] == ["forms", "instructions"] and "PENDING  forms:" in render(rep)
           and {q: q.read_bytes() for q in sorted(f.rglob("*")) if q.is_file()} == before)
    # the tracked files
    t = tmp / "tracked"
    t.mkdir()
    (t / "bin").mkdir()
    files = {"run.sh": "#!/bin/sh\npython3 .claude/skills/flow/scripts/flow.py check\n", "bin/tool": "#!/usr/bin/env python3\nimport subprocess\n\nsubprocess.run(['python3', 'plugins/research/skills/library/scripts/library.py'])\n",
             "Makefile": "check:\n\tpython3 $(SK)/dashboard/scripts/dashboard.py serve\n", "tools.mk": "x:\n\tpython3 formal/scripts/formal.py probe\n",
             "notes.txt": "#!/bin/sh\nscripts/flow.py\n", "plain": "scripts/flow.py\n", "ok.py": "path = 'scripts/' + name\n", "own.py": "# scripts/setup.py\n",
             "other.sh": "python3 scripts/convert.py\n", "make.bash": "scripts/library.py\n"}
    for n, text in files.items():
        (t / n).write_text(text, encoding="utf-8")
    (t / "untracked.sh").write_text("scripts/flow.py\n", encoding="utf-8")
    run = lambda *a: subprocess.run(["git", *a], cwd=t, capture_output=True, text=True)
    hits, why = tracked_hits(t)
    expect("outside a git work tree the item says it did not look, and fails nothing",
           hits is None and "git work tree" in why and tracked_item(t)["ok"] and tracked_item(t)["detail"].startswith("not looked:") and tracked_item(t)["need"] == "none")
    run("init", "-q")
    run("add", ".")
    run("rm", "-q", "--cached", "untracked.sh")
    hits, why = tracked_hits(t)
    expect("the tracked files whose name or first line makes them a script or a makefile are searched, a hit a line holding `scripts/` and a script of the kit",
           why is None and sorted(hits) == [("Makefile", 2), ("bin/tool", 4), ("make.bash", 1), ("own.py", 1), ("run.sh", 2), ("tools.mk", 2)], str(hits))
    item = tracked_item(t)
    expect("the item lists each hit by path and line, proposes nothing, fails nothing, and says what a text search cannot see",
           item["need"] == "found" and item["ok"] and "6 line(s)" in item["detail"] and "run.sh:2" in item["detail"] and "bin/tool:4" in item["detail"]
           and "path built from parts" in item["detail"] and "untracked.sh" not in item["detail"] and "notes.txt" not in item["detail"]
           and not [x for x in proposals_of(t) if x["item"] == item["item"]], item["detail"])
    for n in ("run.sh", "bin/tool", "Makefile", "tools.mk", "make.bash", "own.py"):
        (t / n).write_text("echo clean\n", encoding="utf-8")
    expect("a tree with no such line reads none", tracked_item(t)["need"] == "none" and tracked_item(t)["detail"].startswith("none:"))
    was = os.environ.get("PATH")
    os.environ["PATH"] = str(tmp / "no-git-here")
    try:
        hits, why = tracked_hits(t)
    finally:
        os.environ["PATH"] = was
    expect("where git is not on PATH the item says it did not look", hits is None and "git could not be run" in why)


def proposals_of(root):
    return probe(root)["proposals"]


def marker_scenarios(tmp, v, expect):
    """The pins read from files with uncommitted changes, the release the setup last brought the project to, and the
    instructions file read for its section and its reviews part."""
    p = tmp / "marker"
    p.mkdir()
    kit_hooks(p, f"v{v}")
    kit_settings(p, KIT_FOLLOW)
    clean = lambda root: ([], None)
    r = kit_pins(p, v, tmp / "none.json", dirty=lambda root: ([".claude/settings.json", ".pre-commit-config.yaml"], None))
    expect("a pin file with uncommitted changes is named, since a clone reads its committed pin",
           ".claude/settings.json differs from the commit (modified or untracked): a clone reads its committed pin" in r["detail"]
           and ".pre-commit-config.yaml differs from the commit" in r["detail"])
    expect("where git is not on PATH the uncommitted changes are said unread",
           "is unread (git is not on PATH)" in kit_pins(p, v, tmp / "none.json", dirty=lambda root: (None, "git is not on PATH"))["detail"])
    expect("committed pin files, or a root in no work tree, say nothing of it",
           "uncommitted" not in kit_pins(p, v, tmp / "none.json", dirty=clean)["detail"]
           and "uncommitted" not in kit_pins(p, v, tmp / "none.json", dirty=lambda root: (None, None))["detail"])
    if shutil.which("git"):
        g = tmp / "dirty"
        g.mkdir()
        run = lambda *a: subprocess.run(["git", "-C", str(g), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, text=True)
        run("init", "-q")
        kit_hooks(g, "v0.0.1")
        run("add", "-A")
        run("commit", "-q", "-m", "hooks")
        expect("kit_dirty reads a committed pin file as clean", kit_dirty(g) == ([], None))
        kit_hooks(g, "v0.0.2")
        kit_settings(g, KIT_FOLLOW)
        (g / "sub").mkdir()
        kit_hooks(g / "sub", "v0.0.1")
        expect("kit_dirty names a modified and an untracked pin file by its path from the project root, a subdirectory's its own",
               kit_dirty(g) == ([".claude/settings.json", ".pre-commit-config.yaml"], None) and kit_dirty(g / "sub") == ([".pre-commit-config.yaml"], None),
               str(kit_dirty(g / "sub")))
        run("add", "-A")
        run("commit", "-q", "-m", "pins")
        w = tmp / "linked"
        run("worktree", "add", "--detach", "-q", str(w))
        expect("kit_main_tree answers None in the main work tree and in no work tree, and the main tree's counterpart from a linked one, a subdirectory keeping its prefix",
               kit_main_tree(g) is None and kit_main_tree(g / "sub") is None and kit_main_tree(tmp / "marker") is None
               and kit_main_tree(w) == g.resolve() and kit_main_tree(w / "sub") == g.resolve() / "sub", f"{kit_main_tree(w)} {kit_main_tree(w / 'sub')}")
        rec = tmp / "linked.json"
        for scope in ("project", "local"):
            rec.write_text(json.dumps({"version": 2, "plugins": {"research@research-kit": [
                {"scope": scope, "projectPath": str(q), "installPath": str(tmp / "cache"), "version": v} for q in (g, g / "sub")]}}), encoding="utf-8")
            expect(f"a linked work tree reads the main work tree's {scope} entry as its own, the entry's clause saying so, from its root and from a subdirectory of it",
                   all(f"research@research-kit is installed at v{v} ({scope} scope, read for the main work tree {g.resolve() / sub}, of which this root is a linked one)"
                       in kit_pins(w / sub, v, rec)["detail"] for sub in ("", "sub")), kit_pins(w / "sub", v, rec)["detail"])
        expect("the main work tree reads the entry as its own, with no clause of the kind",
               f"research@research-kit is installed at v{v} (local scope)" in kit_pins(g, v, rec)["detail"] and "linked" not in kit_pins(g, v, rec)["detail"])
        rec.write_text(json.dumps({"version": 2, "plugins": {"research@research-kit": [
            {"scope": "project", "projectPath": str(g), "installPath": str(tmp / "cache"), "version": "0.0.1"},
            {"scope": "project", "projectPath": str(w), "installPath": str(tmp / "cache"), "version": v}]}}), encoding="utf-8")
        expect("a linked work tree's own entry is read before the main work tree's",
               f"installed at v{v} (project scope)" in kit_pins(w, v, rec)["detail"] and "linked" not in kit_pins(w, v, rec)["detail"])
    rec = tmp / "standin.json"
    rec.write_text(json.dumps({"version": 2, "plugins": {"research@research-kit": [
        {"scope": "project", "projectPath": "/main/tree", "installPath": str(tmp / "cache"), "version": v}]}}), encoding="utf-8")
    expect("a stand-in for kit_main_tree is read where git is not on PATH, and with none a root has its own entry alone",
           f"(project scope, read for the main work tree {Path('/main/tree')}, of which this root is a linked one)" in kit_pins(p, v, rec, main_tree=lambda root: Path("/main/tree"))["detail"]
           and "no plugin of research-kit is installed" in kit_pins(p, v, rec, main_tree=lambda root: None)["detail"])
    expect("kit_changelog names the changelog at a release tag, and at main only for what is no release tag",
           kit_changelog("v0.9.1") == "https://raw.githubusercontent.com/lividgreen/research-kit/v0.9.1/CHANGELOG.md"
           and kit_changelog("<tag>") == kit_changelog(None) == "https://raw.githubusercontent.com/lividgreen/research-kit/main/CHANGELOG.md")
    # the release the setup last brought the project to
    toml = lambda text: (p / "flow.toml").write_text(text, encoding="utf-8")
    expect("no flow.toml is no marker", kit_setup(p, v)["state"] == "none")
    toml("[paths]\nrecords = \"records\"\n")
    expect("a flow.toml without [kit] release stands the pins' reading in, and says the doctor names the line",
           kit_setup(p, v)["state"] == "none" and "written before v0.7.0" in kit_setup(p, v)["detail"] and kit_setup(p, v)["release"] is None)
    toml(f'[kit]\nrelease = "v{v}"\n')
    expect("a marker at the installed release is ok", kit_setup(p, v)["state"] == "ok" and kit_setup(p, v)["release"] == f"v{v}")
    toml('[kit]\nrelease = "v0.0.1"\n')
    s = kit_setup(p, v)
    expect("a marker behind names the paragraphs to read after it, then the migration whose verify step moves it",
           s["state"] == "pending" and s["commands"][0] == f"read the Upgrading paragraph of each release after v0.0.1 up to v{v}, in {kit_changelog(f'v{v}')}"
           and s["commands"][1] == f"step 7 of `/research:migrate`, the verify step, writes `[kit] release = \"v{v}\"` once the steps before it are taken", str(s))
    kit_hooks(p, "v0.0.1")
    pins = kit_pins(p, v, tmp / "none.json", latest=lambda: (f"v{v}", None), dirty=clean)
    steps = {x["item"]: x for x in upgrade(p, pins, tmp / "nowhere.py")}
    expect("with a marker read, the pins' oldest-tag reading of the paragraphs gives way to the setup step's",
           pins["releases"] and pins["releases"] not in steps["pins"]["commands"] and not any(c.startswith("read the Upgrading") for c in steps["pins"]["commands"])
           and steps["setup"]["state"] == "pending", str(steps["pins"]))
    pins = kit_pins(p, v, tmp / "none.json", latest=lambda: ("v99.0.0", None), dirty=clean)
    steps = {x["item"]: x for x in upgrade(p, pins, tmp / "nowhere.py")}
    expect("with a marker read and a latest release past the installed one, the pins step names the paragraphs after the installed release",
           steps["pins"]["commands"][0] == f"read the Upgrading paragraph of each release after v{v} up to v99.0.0, in {kit_changelog('v99.0.0')}"
           and steps["setup"]["commands"][0].startswith("read the Upgrading paragraph of each release after v0.0.1 up to"), str(steps["pins"]["commands"]))
    kit_hooks(p, f"v{v}")
    expect("the report counts the setup step among the pending ones",
           "setup" in render({"root": str(p), "environment": [], "project": [], "kit": {"version": v, "tag": f"v{v}", "layout": "copy", "path": "x"},
                              "proposals": [], "upgrade": {"flow": "x", "steps": list(steps.values())}}).splitlines()[-1])
    toml('[kit]\nrelease = "v99.0.0"\n')
    s = kit_setup(p, v)
    expect("a marker ahead of this plugin says the project was brought further elsewhere, with the moves of the plugin",
           s["state"] == "pending" and "another machine" in s["detail"] and "claude plugin update research@research-kit --scope project" in s["commands"]
           and any("the kit's `rev` set by hand (`prek autoupdate` or `pre-commit autoupdate` moves every repository's `rev` in the file)" in c for c in s["commands"]), str(s))
    toml('[kit]\nrelease = "0.7"\n')
    expect("a marker that is no release tag is pending, its line to write", kit_setup(p, v)["state"] == "pending" and "no release tag" in kit_setup(p, v)["detail"])
    expect("an unknown release of this script compares nothing", kit_setup(p, None)["state"] in ("not run", "pending"))
    # the instructions file read for what it holds
    (p / "papers").mkdir()
    (p / "papers" / "a.md").write_text("# A\n\n## References\n\n- X.\n", encoding="utf-8")
    md = p / "CLAUDE.md"

    def read(text, set_up=True):
        md.write_text(text, encoding="utf-8")
        parts, items = instructions_items(p, ["CLAUDE.md"], reference_dirs(p))
        by = {x["item"]: x for x in items}
        return by["instructions section"], by["reviews part"], instructions_step(["CLAUDE.md"], reference_dirs(p), parts, set_up)
    sec, rev, step = read("# P\n\n## Records and method\n\n- `flow state` prints the bundle.\n")
    expect("a section and no `### Reviews`: the section found, the part absent with why it matters, the upgrade step pending",
           sec["need"] == "present" and "`## Records and method` in CLAUDE.md:3" in sec["detail"] and rev["need"] == "absent"
           and "documents with a References section" in rev["detail"] and step["state"] == "pending" and "step 5" in step["commands"][0]
           and sec["ok"] and rev["ok"], f"{sec} {rev} {step}")
    sec, rev, step = read("# P\n\n## Records and method\n\n- `flow state`.\n\n### Reviews\n\n- the corpus.\n")
    expect("a section with its reviews part: both present, the part's place and the heading above it said, no step pending",
           sec["need"] == "present" and rev["need"] == "present" and "`### Reviews` in CLAUDE.md:7, under `## Records and method`" in rev["detail"]
           and step["state"] == "ok", rev["detail"])
    sec, rev, step = read("# P\n\n### Records and method (author, 2026-09-14)\n\n- x.\n\n#### Reviews\n\n- the corpus.\n")
    expect("a trailing parenthesis is allowed, at any level",
           sec["need"] == "present" and rev["need"] == "present" and step["state"] == "ok", f"{sec} {rev}")
    sec, rev, step = read("# P\n\n## Research records\n\n- `flow state`.\n\n### Reviews\n\n- the corpus.\n")
    expect("the earlier name is found exactly and named as a step to rename, its reviews part still found inside it",
           sec["need"] == "present" and "`## Research records`" in sec["detail"] and "step 5 renames" in sec["detail"] and rev["need"] == "present"
           and step["state"] == "pending" and "rename `## Research records` to `## Records and method`" in step["commands"][0], f"{sec} {step}")
    sec, rev, step = read("# P\n\n## Structure\n\n### Records and method\n\n- `flow state`.\n\n### Reviews\n\n- the corpus.\n")
    expect("a Reviews heading beside the section, not inside it, is not the part: named as standing outside, to move in",
           sec["need"] == "present" and rev["need"] == "absent" and "one stands outside it" in rev["detail"] and "CLAUDE.md:9" in rev["detail"]
           and step["state"] == "pending" and "moved inside the section" in step["commands"][-1], f"{rev} {step}")
    sec, rev, step = read("# P\n\nNothing of the kit.\n\n```md\n## Records and method\n### Reviews\n```\n")
    expect("neither, a heading in a code fence not read", sec["need"] == "absent" and rev["need"] == "absent" and step["state"] == "pending")
    sec, rev, step = read("# P\n\n## How we work\n\nIntro.\n\n### Records\n\n- `flow state` first, `flow check` before a commit, `whatsnext` and `freeze`.\n\n"
                          "#### Reviews\n\n- the corpus.\n\n## Other\n\nx\n")
    expect("a section under the project's own heading is not guessed from its words: absent, the agent's to find at step 5, the step asked of a project set up",
           sec["need"] == "absent" and "heading of its own" in sec["detail"] and "reading the file" in sec["detail"] and rev["need"] == "absent"
           and step["state"] == "pending" and "rename or move it to `## Records and method`" in step["commands"][0], f"{sec['detail']} | {step}")
    _, _, step = read("# P\n\nx\n", set_up=False)
    expect("a project not yet set up is asked the reviews part only, its section being written by the setup",
           step["state"] == "pending" and "Reviews" in step["detail"] and "no `## Records and method`" not in step["detail"])
    (p / "papers" / "a.md").unlink()
    _, rev, step = read("# P\n\n## Records and method\n\nx\n")
    expect("with no documents, an absent part is asked of no step", step["state"] == "none" and "once the project has documents" in rev["detail"])
    _, rev, step = read("# P\n", set_up=False)
    expect("with no documents and no setup, nothing is asked", step["state"] == "none")


def selftest_run():
    bad = []

    def expect(name, cond, detail=""):
        print(f"  {'ok ' if cond else 'BAD'} {name}" + (f" — {detail}" if detail and not cond else ""))
        if not cond:
            bad.append(name)

    saved = {k: os.environ.get(k) for k in ("CLAUDE_CONFIG_DIR", "RESEARCH_KIT_OFFLINE")}
    with tempfile.TemporaryDirectory() as tmp:
        # Claude Code's install record is read under CLAUDE_CONFIG_DIR: the machine's own is never read here;
        # and the latest release is never asked of the network, here or in a script this runs
        os.environ["CLAUDE_CONFIG_DIR"] = str(Path(tmp) / "claude")
        os.environ["RESEARCH_KIT_OFFLINE"] = "1"
        root = Path(tmp) / "proj"
        (root / "papers").mkdir(parents=True)
        (root / "notes").mkdir()
        (root / "formal").mkdir()
        (root / ".git").mkdir()
        (root / "node_modules" / "x").mkdir(parents=True)
        (root / "papers" / "a.md").write_text("# A\n\n## References\n\n- X (2000).\n", encoding="utf-8")
        (root / "papers" / "b.md").write_text("# B\n\nno references\n", encoding="utf-8")
        (root / "notes" / "n.md").write_text("## References\n", encoding="utf-8")
        (root / "node_modules" / "x" / "r.md").write_text("## References\n", encoding="utf-8")
        (root / "formal" / "lakefile.toml").write_text('name = "x"\n', encoding="utf-8")
        (root / "vendor" / "sub" / "docs").mkdir(parents=True)  # a submodule: its .git is a file naming the module's repository
        (root / "vendor" / "sub" / ".git").write_text("gitdir: ../../.git/modules/vendor/sub\n", encoding="utf-8")
        (root / "vendor" / "sub" / "docs" / "d.md").write_text("# D\n\n## References\n\nY, Z. (2001). A title.\n", encoding="utf-8")
        (root / "vendor" / "sub" / "lakefile.lean").write_text("import Lake\n", encoding="utf-8")
        (root / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
        (root / ".pre-commit-config.yaml").write_text("repos: []\n", encoding="utf-8")
        rep = probe(root)
        by = {it["item"]: it for it in rep["project"]}
        expect("a git repository is found at the root", by["git repository"]["ok"] and rep["facts"]["git_root"] == str(root))
        if shutil.which("git"):  # the item `git remote`: only where git answers, recommended, ok with a remote and not without one
            expect("a root whose .git git cannot read gets no `git remote` item", "git remote" not in by)
            gr = Path(tmp) / "gitproj"
            gr.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=gr, capture_output=True)
            ir = {it["item"]: it for it in probe(gr)["project"]}["git remote"]
            expect("a repository with no remote: the item `git remote` is recommended, not ok, and says the push has nowhere to go",
                   ir["need"] == RECOMMENDED and not ir["ok"] and ir["detail"].startswith("none: a freeze's push has nowhere to go"), ir)
            subprocess.run(["git", "remote", "add", "origin", "https://example.org/x.git"], cwd=gr, capture_output=True)
            ir = {it["item"]: it for it in probe(gr)["project"]}["git remote"]
            expect("with a remote the item is ok and names it", ir["need"] == RECOMMENDED and ir["ok"] and ir["detail"] == "origin", ir)
        expect("the documents with a References section are reported as globs, node_modules and a submodule skipped",
               rep["facts"]["globs"] == ["notes/*.md", "papers/*.md"] and "papers/*.md (1 file(s))" in by["documents with a References section"]["detail"])
        expect("the Lean workspace is found, and none inside a submodule", rep["facts"]["lake"] == ["formal"] and "formal plugin" in by["Lean workspace"]["detail"])
        expect("the instructions file is found", rep["facts"]["instructions"] == ["CLAUDE.md"] and by["instructions file"]["ok"])
        expect("no log is found and the init's start is proposed", rep["facts"]["logs"] == [] and "flow init --log" in by["log"]["detail"])
        log_line = next(l for l in render(rep).splitlines() if " log [" in l)
        summary = render(rep).splitlines()[-1]
        expect("a log not yet written is absent, marked neither ok nor missing, and not counted among the missing items",
               by["log"]["need"] == "absent" and log_line.lstrip().startswith("--") and " log" not in summary.split(";")[0])
        expect("a pre-commit config without the kit is reported as such", "without the kit's hooks" in by[".pre-commit-config.yaml"]["detail"])
        pcdetail = lambda text: ((root / ".pre-commit-config.yaml").write_text(text, encoding="utf-8"),
                                 next(it for it in project(root)[0] if it["item"] == ".pre-commit-config.yaml")["detail"])[1]
        expect("a pre-commit config that only mentions research-kit in a comment is not the kit's",
               "without the kit's hooks" in pcdetail("# the hooks of research-kit go below\nrepos:\n- repo: https://example.org/x  # not research-kit\n  rev: v1\n  hooks:\n  - id: x\n"))
        local = "repos:\n- repo: local\n  hooks:\n  - id: flow-check\n    name: flow check\n    language: system\n    entry: scripts/kit.py flow check\n    pass_filenames: false\n"
        expect("local hooks running the kit's scripts through a runner are reported as local, with no rev, and the pinned hooks proposed",
               "hooks are local" in pcdetail(local) and "no `rev`" in pcdetail(local) and "proposes replacing them with the kit's hooks pinned by `rev`" in pcdetail(local)
               and "hooks are local" in pcdetail(local.replace("scripts/kit.py flow check", "python3 tools/run.py library.py check")))
        expect("local hooks that run something else are not the kit's", "without the kit's hooks" in pcdetail(local.replace("scripts/kit.py flow check", "make lint")))
        wd = Path(tmp) / "wrappers"
        wd.mkdir()

        def wr(files, make=None):
            for n in list(wd.iterdir()):
                n.unlink()
            for n, text in {**files, **({"Makefile": make} if make is not None else {})}.items():
                (wd / n).write_text(text, encoding="utf-8")
            return wrappers_item(wd, sorted(files))
        none = wr({"CLAUDE.md": "# P\n\n- `flow check` runs before a commit; `flow state` first; `library check`.\n- `flow …` here is the flow skill's script.\n"})
        expect("an instructions file that writes the kit's commands as notation has no wrapper over them, and the item is information that says none",
               none["need"] == "none" and none["ok"] and "none:" in none["detail"], none["detail"])
        ws = wr({"CLAUDE.md": "# P\n\nRun `scripts/kit.py flow check` or `python3 tools/flow.py doctor` before a commit.\n\n```sh\npython3 .agents/skills/flow/scripts/flow.py check\nscripts/kit.py library check\n```\n",
                 "AGENTS.md": "Run `python3 ~/.claude/plugins/cache/research-kit/research/0.12.1/skills/flow/scripts/flow.py check`.\n"},
                "check:\n\tpython3 .agents/skills/flow/scripts/flow.py check\n\t@./bin/flow check\n# \tbin/flow doctor\nlint:\n\tmake -C lean\n")
        expect("a command through a runner, a project's own script, a plugin-cache path (in an instructions file or a fenced block) and a Makefile recipe not by the skill's path are listed by file and line, as information",
               ws["need"] == "found" and ws["ok"] and "4 line(s)" in ws["detail"]
               and all(w in ws["detail"] for w in ("CLAUDE.md:3", "CLAUDE.md:7", "AGENTS.md:1", "Makefile:3"))
               and "CLAUDE.md:6" not in ws["detail"] and "Makefile:2" not in ws["detail"] and "Makefile:4" not in ws["detail"]
               and "no wrapper or make target over it" in ws["detail"], ws["detail"])
        ok = wr({"AGENTS.md": "Run `python3 .claude/skills/flow/scripts/flow.py check` or `python3 ${CLAUDE_PLUGIN_ROOT}/skills/flow/scripts/flow.py check`.\n"},
                "check:\n\tpython3 .agents/skills/library/scripts/library.py check\n")
        expect("the skill's own path forms (the project's skills directories, the plugin root variable) are no wrapper, in an instructions file and in a Makefile",
               ok["need"] == "none", ok["detail"])
        expect("a remote repo naming the kit, and a checkout's path with the kit's hook ids, are named as before",
               pcdetail("repos:\n- repo: https://github.com/lividgreen/research-kit\n  rev: v1\n") == "names research-kit already"
               and pcdetail("repos:\n- repo: ../kit\n  rev: 0123abcd\n  hooks:\n  - id: library-check\n") == "names research-kit already")
        (root / ".pre-commit-config.yaml").write_text("repos: []\n", encoding="utf-8")
        expect("the bindings files are reported absent", all(by[n]["need"] == "absent" for n in ("flow.toml", "library.toml", "formal.toml")))
        (root / "flow.toml").write_text("", encoding="utf-8")
        (root / "WORKLOG.md").write_text("# Worklog\n", encoding="utf-8")
        rep2 = probe(root)
        by2 = {it["item"]: it for it in rep2["project"]}
        expect("an existing flow.toml and log are reported present", by2["flow.toml"]["need"] == "present" and rep2["facts"]["logs"] == ["WORKLOG.md"])
        mdl_item = lambda r: next(it for it in project(r)[0] if it["item"] == "markdownlint config")
        mdl_prop = lambda r: [p for p in probe(r)["proposals"] if p["item"] == "markdownlint config"]
        expect("a root holding no markdownlint configuration reports the item absent, proposes .markdownlint.jsonc with the file's text, and counts it",
               mdl_item(root)["need"] == "absent" and mdl_item(root)["ok"] and mdl_prop(root)[0]["file"] == {"path": ".markdownlint.jsonc", "text": MARKDOWNLINT_TEXT}
               and "write .markdownlint.jsonc at the root:" in render(probe(root)) and "markdownlint config [proposed]:" in render(probe(root)))
        for name in _MDLINT_ROOT_CONFIGS:
            (root / name).write_text("{}\n", encoding="utf-8")
            expect(f"a root holding {name} reports the item present with its name, and proposes nothing",
                   mdl_item(root)["need"] == "present" and name in mdl_item(root)["detail"] and not mdl_prop(root))
            (root / name).unlink()
        (root / "lint").mkdir()
        (root / "lint" / "mdl.json").write_text("{}\n", encoding="utf-8")
        (root / "flow.toml").write_text('[paths]\nmarkdownlint_config = "lint/mdl.json"\n', encoding="utf-8")
        expect("a file flow.toml binds as [paths] markdownlint_config is reported present, read first, and proposes nothing",
               mdl_item(root)["need"] == "present" and mdl_item(root)["detail"].startswith("lint/mdl.json, ") and "bound in flow.toml" in mdl_item(root)["detail"]
               and not mdl_prop(root))
        (root / ".markdownlint.json").write_text("{}\n", encoding="utf-8")
        expect("the bound file is named before a root file of the plain names", mdl_item(root)["detail"].startswith("lint/mdl.json, "))
        (root / ".markdownlint.json").unlink()
        (root / "lint" / "mdl.json").unlink()
        expect("a bound file that is not there is no file: the item reads as the root's files say, absent here", mdl_item(root)["need"] == "absent" and mdl_prop(root))
        (root / "flow.toml").write_text("", encoding="utf-8")
        expect("the proposed file is JSON with comment lines, and holds the flow's rules", MARKDOWNLINT_TEXT.startswith("//")
               and json.loads("".join(l for l in MARKDOWNLINT_TEXT.splitlines(True) if not l.startswith("//")))["MD013"] is False)
        lt = lambda body: (root / "library.toml").write_text(body, encoding="utf-8")
        lt('[copy]\ntext_command = ["pdftotext", "-layout", "{file}", "-"]\n')
        tp = [p for p in probe(root)["proposals"] if p["item"] == "library.toml text_command"]
        expect("a library.toml binding a text command with -layout is listed among the proposals, the file left as it was",
               len(tp) == 1 and "drop `-layout`" in tp[0]["commands"][0] and "-layout" in (root / "library.toml").read_text(encoding="utf-8")
               and "library.toml text_command [proposed]:" in render(probe(root)))
        for body in ('[copy]\ntext_command = ["pdftotext", "{file}", "-"]\n', "", "not toml ["):
            lt(body)
            expect("planted: a text command without -layout, no [copy] and an unreadable file propose nothing", text_command_proposal(root) == [])
        lt('[copy]\ntext_command = "pdftotext -layout {file} -"\n')
        expect("a text command bound as one string is read too", len(text_command_proposal(root)) == 1)
        (root / "library.toml").unlink()
        # the documents compiled from findings: information only, never a required item
        docs_item = lambda r: next(it for it in project(r)[0] if it["item"] == "documents compiled from findings")
        expect("a project with no numbered statement reports the documents item as none, ok", docs_item(root)["need"] == "none" and docs_item(root)["ok"])
        (root / "notes" / "n.md").write_text("# Notes\n\n**Theorem 1.** A claim.\n", encoding="utf-8")
        (root / "records").mkdir()
        (root / "records" / "r.md").write_text("Lemma 2. In a record.\n", encoding="utf-8")
        (root / "notes" / "code.md").write_text("```\nTheorem 3. in a fence\n```\n", encoding="utf-8")
        item = docs_item(root)
        expect("a tree holding Markdown files with numbered statements reports [documents] unset as information: found, never required, the files named, no fence and no record read",
               item["need"] == "found" and item["ok"] and "[documents] is unset" in item["detail"] and "notes/n.md" in item["detail"] and "code.md" not in item["detail"]
               and "r.md" not in item["detail"] and "1 Markdown file(s)" in item["detail"] and mark(item).strip() == "ok")
        rep3 = probe(root)
        expect("the probe counts it neither as a missing required item nor as a proposal",
               "documents compiled from findings" not in [p["item"] for p in rep3["proposals"]] and "documents compiled from findings" not in render(rep3).splitlines()[-1]
               and "documents compiled from findings [found]: [documents] is unset" in render(rep3))
        (root / "flow.toml").write_text('[evidence]\nstatement_words = ["Claim"]\n', encoding="utf-8")
        expect("[evidence] statement_words binds the words read: Theorem no longer, Claim is", docs_item(root)["need"] == "none")
        (root / "notes" / "n.md").write_text("Claim 4.2. A claim.\n", encoding="utf-8")
        expect("a numbered statement of a bound word is found", docs_item(root)["need"] == "found")
        (root / "flow.toml").write_text('[documents]\nglobs = ["notes/*.md"]\n', encoding="utf-8")
        expect("[documents] globs bound: the item says what they name and is present", docs_item(root)["need"] == "present" and "notes/*.md" in docs_item(root)["detail"])
        (root / "flow.toml").write_text("", encoding="utf-8")
        for f in ("notes/n.md", "notes/code.md", "records/r.md"):
            (root / f).unlink()
        (root / "records").rmdir()
        if FLOW.is_file():
            kept = re.search(r"^STMT_WORDS = \((.*?)\)", FLOW.read_text(encoding="utf-8"), re.M)
            expect("the statement words are the flow's own default", kept is not None and tuple(re.findall(r'"([^"]+)"', kept.group(1))) == STMT_WORDS)
        bare = Path(tmp) / "bare"
        bare.mkdir()
        rep3 = probe(bare)
        by3 = {it["item"]: it for it in rep3["project"]}
        expect("a directory outside any repository fails the repository item", not by3["git repository"]["ok"])
        expect("where no Lean workspace is found, its detail says the formal plugin is needed only for formal evidence",
               by3["Lean workspace"]["need"] == "none" and "only where the project accepts formal evidence" in by3["Lean workspace"]["detail"]
               and "not needed" not in by3["Lean workspace"]["detail"])
        text = render(rep3)
        expect("the report ends with its coverage line", text.splitlines()[-1].startswith("setup probe: ") and "wrote nothing" in text)
        expect("the environment names the required items", {it["item"] for it in rep3["environment"] if it["need"] == REQUIRED} == {"python", "git", "pre-commit runner"})
        expect("this skill's version is read and the tag derived", rep3["kit"]["version"] is not None and rep3["kit"]["tag"] == "v" + rep3["kit"]["version"])
        fake_env = [{"item": "pre-commit runner", "need": REQUIRED, "ok": False, "detail": ""}, {"item": "markdownlint", "need": RECOMMENDED, "ok": False, "detail": ""}]
        md = [{"item": "markdown package", "need": OPTIONAL, "ok": False, "detail": ""}]
        rest = [{"item": i, "need": RECOMMENDED, "ok": False, "detail": ""} for i in ("pdftotext", "python", "git")]
        props = proposals(fake_env + md + rest + [{"item": "sqlite fts5", "need": OPTIONAL, "ok": False, "detail": ""}, {"item": "git", "need": REQUIRED, "ok": True, "detail": ""}], None)
        lines = [p["commands"] for p in props]
        expect("a proposal per missing item, one line each naming the tool's own page, and no installer's command",
               [p["item"] for p in props] == ["pre-commit runner", "markdownlint", "markdown package", "pdftotext", "python", "git"] and all(len(c) == 1 for c in lines)
               and all("https://" in c[0] for c in lines) and f"the interpreter the kit runs under, {sys.executable}" in lines[2][0]
               and lines[0][0].startswith("prek (https://prek.j178.dev/) or pre-commit (https://pre-commit.com/)") and lines[5][0] == "git (https://git-scm.com/downloads)"
               and not any(re.search(r"\b(uv|pipx|npm|brew|apt-get)\b|pip install", c[0].replace(sys.executable, "")) for c in lines))
        expect("the environment holds no item `installers`", "installers" not in {it["item"] for it in rep3["environment"]} and len(environment()) == 2)
        kit = Path(tmp) / "kit"
        here = kit / "plugins" / "research" / "skills" / "init" / "scripts"
        here.mkdir(parents=True)
        (kit / "plugins" / "research" / ".claude-plugin").mkdir()
        (kit / "plugins" / "research" / ".claude-plugin" / "plugin.json").write_text("{}", encoding="utf-8")
        expect("a plugin outside a checkout is laid out as a plugin", layout(here) == ("plugin", str(kit / "plugins" / "research")))
        (kit / ".claude-plugin").mkdir()
        (kit / ".claude-plugin" / "marketplace.json").write_text("{}", encoding="utf-8")
        (kit / ".git").mkdir()
        expect("a plugin in a git clone of the kit is said to be in one, and the report says so",
               layout(here) == ("clone", str(kit)) and "in a git clone of the kit at" in render(dict(rep3, kit=dict(rep3["kit"], layout="clone", path=str(kit)))))
        v = kit_version()
        pins = kit_pins
        expect("with nothing pinned the pins agree", pins(bare, v)["ok"] and "nothing in the project pins" in pins(bare, v)["detail"])
        expect("with no install record the plugins are not compared, and the report says so",
               "install record" in pins(bare, v)["detail"] and "is absent" in pins(bare, v)["detail"])
        (bare / ".pre-commit-config.yaml").write_text(f"repos:\n- repo: https://github.com/lividgreen/research-kit\n  rev: v{v}\n  hooks:\n  - id: flow-check\n", encoding="utf-8")
        (bare / ".claude").mkdir()
        settings = lambda src: (bare / ".claude" / "settings.json").write_text(json.dumps({"extraKnownMarketplaces": {"research-kit": {"source": src}}}), encoding="utf-8")
        settings({"source": "github", "repo": "lividgreen/research-kit", "ref": KIT_FOLLOW})
        expect(f"the hooks' rev and the plugin's version at one tag agree, the marketplace following {KIT_FOLLOW}",
               pins(bare, v)["ok"] and f"follows ref {KIT_FOLLOW}" in pins(bare, v)["detail"], pins(bare, v)["detail"])
        settings({"source": "github", "repo": "lividgreen/research-kit"})
        expect("a marketplace with no ref follows the default branch, and the pins do not agree",
               not pins(bare, v)["ok"] and "follows the default branch" in pins(bare, v)["detail"])
        settings({"source": "github", "repo": "lividgreen/research-kit", "ref": KIT_FOLLOW})
        (bare / ".pre-commit-config.yaml").write_text("repos:\n- repo: https://github.com/lividgreen/research-kit\n  rev: v0.0.1\n", encoding="utf-8")
        expect("a hooks' rev at another tag is named", not pins(bare, v)["ok"] and "the hooks' rev differ" in pins(bare, v)["detail"])
        pin = lambda text: hooks_pin(text)
        expect("the hooks' pin is read with a comment after the repo, a comment line before the rev, the rev first, a frozen rev",
               pin("repos:\n- repo: https://github.com/lividgreen/research-kit  # the kit\n  # pinned\n  rev: v0.0.1\n")[1] == "v0.0.1"
               and pin("repos:\n  - rev: 'v0.0.2'\n    repo: https://github.com/lividgreen/research-kit\n    hooks:\n      - id: flow-check\n")[1] == "v0.0.2"
               and pin("repos:\n- repo: https://github.com/lividgreen/research-kit\n  rev: 0123abcd  # frozen: v0.0.3\n")[1] == "v0.0.3"
               and pin("repos:\n- repo: https://github.com/lividgreen/research-kit\n  hooks:\n  - id: flow-check\n- repo: x\n  rev: v9\n") == ("https://github.com/lividgreen/research-kit", None))
        (bare / ".pre-commit-config.yaml").write_text("repos:\n- repo: ../research-kit\n  rev: 0123abcd\n", encoding="utf-8")
        expect("hooks from a local checkout are named and their rev not compared", pins(bare, v)["ok"] and "local repository ../research-kit" in pins(bare, v)["detail"])
        (bare / ".pre-commit-config.yaml").write_text("repos:\n- repo: local\n  hooks:\n  - id: flow-check\n    language: system\n    entry: scripts/kit.py flow check\n", encoding="utf-8")
        lp = pins(bare, v)
        expect("local hooks running the kit's scripts are said to carry no rev, and `repo: local` is no local repository",
               "no hook pins the kit by `rev`; the hooks are local (`repo: local`) and run the kit's scripts, which no `rev` pins" in lp["detail"]
               and "local repository" not in lp["detail"] and "the hooks pin rev" not in lp["detail"], lp["detail"])
        expect("local hooks are an upgrade step and no failure: the pins are off, and the one step to replace them names the entries and the tag, with no clause for writing them local",
               not lp["ok"] and len([c for c in lp["commands"] if c.startswith("replace the local hooks `flow-check` in .pre-commit-config.yaml with the kit's, pinned by `rev`")]) == 1
               and f"`rev: v{v}`" in " ".join(lp["commands"]) and "which follow the plugins" not in " ".join(lp["commands"]) and "installed plugin's scripts" not in " ".join(lp["commands"]), str(lp["commands"]))
        (bare / ".pre-commit-config.yaml").write_text("repos:\n- repo: local\n  hooks:\n  - id: lint\n    entry: make lint\n  - id: kit-flow\n    entry: python3 tools/run.py flow.py check\n  - id: kit-lib\n    entry: scripts/kit.py library check --staged\n", encoding="utf-8")
        expect("each local hook that runs the kit's scripts is named by its id, one that runs something else is not",
               local_kit_hooks((bare / ".pre-commit-config.yaml").read_text(encoding="utf-8")) == ["kit-flow", "kit-lib"]
               and "`kit-flow`, `kit-lib`" in " ".join(pins(bare, v)["commands"]) and "`lint`" not in " ".join(pins(bare, v)["commands"]))
        (bare / ".pre-commit-config.yaml").write_text(f"repos:\n- repo: https://github.com/lividgreen/research-kit\n  rev: v{v}\n- repo: local\n  hooks:\n  - id: x\n    entry: scripts/kit.py flow check\n", encoding="utf-8")
        plain_steps = [c for c in lp["commands"] if c.startswith("replace the local hooks")]
        kept = (bare / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        (bare / ".pre-commit-config.yaml").write_text(
            "repos:\n  - repo: local\n    hooks:\n      - id: cites\n        entry: python3 kit/library.py citecheck\n        language: system\n", encoding="utf-8")
        cites = [c for c in pins(bare, v)["commands"] if c.startswith("replace the local hooks `cites`")]
        expect("a local hook that runs citecheck is replaced with `library-citecheck` named, which is else no part of the proposal",
               len(cites) == 1 and "`library-citecheck`" in cites[0] and not any("citecheck" in c for c in plain_steps), str(cites))
        (bare / ".pre-commit-config.yaml").write_text(kept, encoding="utf-8")
        expect("the kit's hooks pinned by rev beside a local hook leave no step to replace local hooks", pins(bare, v)["ok"] and not any("local hooks" in c for c in pins(bare, v)["commands"]))
        (bare / ".pre-commit-config.yaml").write_text("# research-kit\nrepos: []\n", encoding="utf-8")
        expect("a config naming the kit only in a comment pins nothing, and claims no local hooks",
               "no hook pins the kit by `rev`" in pins(bare, v)["detail"] and "hooks are local" not in pins(bare, v)["detail"])
        (bare / ".pre-commit-config.yaml").write_text(f"repos:\n- repo: https://github.com/lividgreen/research-kit\n  rev: v{v}\n", encoding="utf-8")
        expect("a hooks' rev is stated and no rev-less claim made", f"the hooks pin rev v{v}" in pins(bare, v)["detail"] and "no hook pins" not in pins(bare, v)["detail"])
        settings({"source": "directory", "path": "/somewhere/research-kit"})
        (bare / ".pre-commit-config.yaml").write_text(f"repos:\n- repo: https://github.com/lividgreen/research-kit\n  rev: v{v}\n", encoding="utf-8")
        expect("a directory marketplace is named as one, not as following the default branch", pins(bare, v)["ok"] and "local directory" in pins(bare, v)["detail"])
        settings({"source": "git", "url": "https://github.com/lividgreen/research-kit.git#v0.0.1"})
        expect("a git url's #ref is read, and one pin off is said in the singular",
               not pins(bare, v)["ok"] and "the marketplace's ref differs from" in pins(bare, v)["detail"])
        (bare / "Makefile").write_text("check: ## run the checks\n\t$(HOOK) flow-check\n", encoding="utf-8")
        expect("the probe has no item of its own for a Makefile, whatever its check target holds: the wrappers' and the tracked files' items read it, none judges it",
               not any(it["item"] == "Makefile" for it in project(bare)[0]) and any(it["item"] == "wrappers over the kit's scripts" for it in project(bare)[0]))
        (bare / "Makefile").unlink()
        for f in (bare / ".pre-commit-config.yaml", bare / ".claude" / "settings.json"):
            f.unlink()
        r = subprocess.run([sys.executable, __file__, "probe", "--root", str(bare), "--json"], capture_output=True, text=True)
        expect("probe --json is one JSON document", r.returncode == 0 and json.loads(r.stdout)["root"] == str(bare))
        expect("probe --json carries the upgrade steps", r.returncode == 0
               and [s["item"] for s in json.loads(r.stdout)["upgrade"]["steps"]] == ["pins", "setup", "records", "forms", "instructions"])
        expect("probe --json carries upgrade.migrate, and the report prints its line",
               json.loads(r.stdout)["upgrade"]["migrate"] == MIGRATE_NEVER and f"\n  {MIGRATE_NEVER}\n\nsetup probe: " in render(probe(bare)))
        expect("probe --json carries upgrade.formal as null where no formal.toml stands", json.loads(r.stdout)["upgrade"]["formal"] is None
               and "formal.toml stands" not in render(probe(bare)))
        (bare / "formal.toml").write_text("[workspace]\ndir = \"lean\"\n", encoding="utf-8")
        r = subprocess.run([sys.executable, __file__, "probe", "--root", str(bare), "--json"], capture_output=True, text=True)
        expect("probe --json carries the line as upgrade.formal where formal.toml stands, after the steps and no step of its own",
               r.returncode == 0 and json.loads(r.stdout)["upgrade"]["formal"] == FORMAL_LINE
               and [s["item"] for s in json.loads(r.stdout)["upgrade"]["steps"]] == ["pins", "setup", "records", "forms", "instructions"])
        text = render(probe(bare))
        expect("the report ends its upgrade section with the one line, which is no pending step",
               text.count("/formal:migrate") == 1 and f"\n  {FORMAL_LINE}\n\nsetup probe: " in text and "no upgrade step pending" in text.splitlines()[-1], text[-600:])
        (bare / "formal.toml").unlink()
        latex_scenarios(Path(tmp), expect)
        installed_scenarios(Path(tmp), v, expect)
        upgrade_scenarios(Path(tmp), v, expect)
        latest_scenarios(Path(tmp), v, expect)
        marker_scenarios(Path(tmp), v, expect)
        forms_scenarios(Path(tmp), v, expect)
    for k, was in saved.items():
        if was is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = was
    print(f"setup selftest: {'OK' if not bad else str(len(bad)) + ' FAILED: ' + '; '.join(bad)}")
    return 1 if bad else 0
