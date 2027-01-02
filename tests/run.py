#!/usr/bin/env python3
"""The kit's tests: each script's selftest, the duplicated helpers held identical, the manifests
held in step, every skill's frontmatter in the standard's form and every CLI subcommand named in
its skill, Getting started's shell blocks run in order, the documentation is true of the tools and its links resolve, and the plugin
validator where the Claude CLI is on PATH.  Exit 0 when everything passes.  `--no-selftests` leaves the selftests out
(`tools/release.py` runs the rest; the tag's workflow runs everything)."""

import ast
import datetime
import json
import re
import shutil
import struct
import subprocess
import os
import sys
import tempfile
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
PLUGINS = {n: ROOT / "plugins" / n for n in ("research", "formal")}
SKILLS = PLUGINS["research"] / "skills"
SKILL_DIRS = [d for pl in PLUGINS.values() if (pl / "skills").is_dir() for d in sorted(p for p in (pl / "skills").iterdir() if p.is_dir())]
SCRIPTS = {"flow": SKILLS / "flow/scripts/flow.py", "library": SKILLS / "library/scripts/library.py",
           "dashboard": SKILLS / "dashboard/scripts/dashboard.py", "formal": PLUGINS["formal"] / "skills/land/scripts/formal.py",
           "setup": SKILLS / "init/scripts/setup.py"}
SHARED = ("_SENT", "BUILTIN_ABBREVIATIONS", "BUILTIN_LOCATORS", "FENCE_RUN", "fence_after", "in_code_span", "_builtin_reflow", "reflow_abbreviations", "project_lock", "unknown_command", "staged_tree", "check_staged",
          "BATCH_NAME", "_BATCH", "batch_signals", "batch_rows", "batch_name", "batch_args", "tex_bare",
          "_HOLD", "_SAID", "NOTHING", "hold_file", "make_dirs", "prune_dirs", "replace_file", "put_back", "write_whole", "printed_after", "say_interrupted")  # the helpers duplicated into each single-file script
# the pins' helpers and the LaTeX documents' globs, duplicated into the two setup probes (research's setup.py, formal's `formal probe`)
PINS = ("KIT_REPO", "KIT_LATEST", "KIT_FOLLOW", "skill_version", "hooks_pin", "install_record", "kit_installed", "kit_tag", "kit_changelog",
        "kit_latest", "kit_dirty", "kit_main_tree", "kit_pins", "KIT_ENTRY", "hook_repos", "local_kit_hooks", "hooks_kind", "latex_globs")
# the probes ask GitHub for the kit's latest release; nothing these tests run asks the network
os.environ["RESEARCH_KIT_OFFLINE"] = "1"
STATE = tempfile.TemporaryDirectory()  # for every process the tests start, so that none reads or writes the person's own spool; removed at exit
os.environ["RESEARCH_KIT_STATE"] = STATE.name
failures = []
FLOW_SHARES = 3  # the flow's selftest is the longest: its sections run in so many processes
SELFTEST_LIMIT = 600  # seconds, for each script's selftest
SITE_HOST = "research-kit.livid.work"
SITE_LIMIT = 25 * 1024 * 1024  # bytes, for each file of site/
# the names the website keeps for itself at the root of site/, in either case
SITE_TAKEN = re.compile(r"(index|404|og)\..*|(docs|changelog|plugins)(\..*)?|robots\.txt|llms.*\.txt|sitemap.*|favicon\.svg|logo\.svg|_.*", re.I)


def check(name, cond, detail=""):
    print(f"  {'ok ' if cond else 'BAD'} {name}" + (f": {detail}" if detail and not cond else ""))
    if not cond:
        failures.append(name)


def label(d):
    """A skill's directory as `plugin/skill`."""
    return f"{d.parent.parent.name}/{d.name}"


def source_of(path, names):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = {}
    for node in tree.body:
        key = node.name if isinstance(node, (ast.FunctionDef, ast.ClassDef)) else \
            node.targets[0].id if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) else None
        if key in names:
            out[key] = ast.get_source_segment(path.read_text(encoding="utf-8"), node)
    return out


def first_titles():
    """Each tracked Markdown page but the changelog with its first level-1 heading, outside front matter and code fences; a walk where git cannot list them."""
    try:
        pages = subprocess.run(["git", "ls-files", "-z", "*.md"], capture_output=True, text=True, cwd=ROOT, check=True).stdout.split("\0")
    except (OSError, subprocess.CalledProcessError):
        pages = []
    if not any(pages):  # a source archive: no git, or no repository around the files
        walked = (p.relative_to(ROOT) for p in ROOT.rglob("*.md"))
        pages = [p.as_posix() for p in walked if not any(part.startswith(("_", ".")) and part != ".github" for part in p.parts)]
    for page in sorted(filter(None, pages)):
        if page == "CHANGELOG.md" or not (ROOT / page).is_file():
            continue
        text = re.sub(r"\A---\n.*?\n---\n", "", (ROOT / page).read_text(encoding="utf-8"), flags=re.S)
        fence = ""
        for line in text.splitlines():
            mark = re.match(r" {0,3}(`{3,}|~{3,})", line)
            if fence:
                if mark and mark.group(1).startswith(fence) and not line[mark.end():].strip():
                    fence = ""
            elif mark:
                fence = mark.group(1)
            elif line.startswith("# "):
                yield page, line[2:].strip()
                break


def site_own(url, image=False):
    """Whether a page of site/ may load what is at this address: a relative one, or one of the site's own host; an image from the two other hosts the site allows too."""
    at = urlsplit(url.strip())
    host = at.netloc.lower()
    return (at.scheme, host) == ("", "") or at.scheme in ("", "https") and (host == SITE_HOST or image and (host.endswith(".livid.work") or host == "raw.githubusercontent.com"))


def css_faults(css):
    """The style sheets, fonts and images a style sheet loads from a host the site does not allow."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    url, sheet, face = r"""url\(\s*["']?([^"')\s]+)""", r"""@import\s+(?:url\(\s*)?["']?([^"')\s;]+)""", r"@font-face\s*\{[^}]*\}"
    loads = re.findall(sheet, css, re.I) + [u for f in re.findall(face, css, re.I) for u in re.findall(url, f, re.I)]
    images = re.findall(url, re.sub(rf"{sheet}|{face}|@namespace[^;]*;", "", css, flags=re.I), re.I)
    return [f"a style or font from another host, {u[:80]}" for u in loads if not site_own(u)] + [f"an image from another host, {u[:80]}" for u in images if not site_own(u, image=True)]


class SitePage(HTMLParser):
    """What the site's response headers block in an HTML file of site/, in `faults`.  What a script does when it runs is not read."""

    def __init__(self, text):
        super().__init__()
        self.faults, self.style = [], False
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        rel = set(a.get("rel", "").lower().split()) if tag == "link" else set()
        self.style = tag == "style"
        self.faults += [f"an event handler attribute, {k}" for k in a if k.startswith("on")]
        self.faults += [f"a javascript: address in {k}" for k, v in a.items() if v.strip().lower().startswith("javascript:")]
        self.faults += css_faults(a.get("style", ""))
        if tag == "script" and "src" not in a and a.get("type", "").strip().lower() not in ("application/json", "application/ld+json"):  # these two are data, never run
            self.faults.append("an inline script")
        if tag in ("object", "embed") or tag in ("iframe", "frame") and "src" in a:  # the site's own pages refuse to be framed, and every other host is blocked
            self.faults.append(f"an {tag}, which loads from no host")
        if tag == "form" and "action" in a or "formaction" in a:
            self.faults.append("a form with an address, which cannot be submitted")
        # an attribute a tag loads from, and whether what it loads is an image
        image = bool(rel & {"icon", "apple-touch-icon", "mask-icon"}) or a.get("as", "").lower() == "image"
        loads = [(a[k], False) for k in ("src",) if k in a and tag in ("script", "audio", "video", "source", "track")]
        loads += [(a[k], True) for k in ("src",) if k in a and tag in ("img", "input")]
        loads += [(a[k], True) for k in ("href", "xlink:href") if k in a and tag in ("image", "feimage")]
        loads += [(a["poster"], True)] if tag == "video" and "poster" in a else []
        loads += [(one.split()[0], True) for one in a.get("srcset", "").split(",") if one.strip()]
        loads += [(a["href"], image)] if "href" in a and (tag == "base" or image or rel & {"stylesheet", "preload", "modulepreload"}) else []
        self.faults += [f"{'an image' if img else 'a ' + tag} from another host, {u[:80]}" for u, img in loads if not site_own(u, img)]

    def handle_endtag(self, tag):
        self.style = False

    def handle_data(self, data):
        if self.style:
            self.faults += css_faults(data)


def site_faults(site):
    """Each file of site/ that stops a release on the website's side, or that the site's response headers would break, as `path: why`."""
    if site.is_symlink() or not site.is_dir():
        return [f"{site.name}: not a directory"]
    faults = []
    for p in sorted(site.rglob("*")):
        parts, why = p.relative_to(site).parts, []
        if p.is_symlink():
            why.append("a symbolic link")
        elif p.is_dir():
            continue
        elif not p.is_file():
            why.append("not a regular file")
        elif p.stat().st_size > SITE_LIMIT:
            why.append("over 25 MiB")
        elif p.suffix.lower() in (".html", ".htm"):
            why += SitePage(p.read_text(encoding="utf-8", errors="replace")).faults
        elif p.suffix.lower() == ".css":
            why += css_faults(p.read_text(encoding="utf-8", errors="replace"))
        if SITE_TAKEN.fullmatch(parts[0]):
            why.append(f"{parts[0]} at the root is a name the website keeps")
        if any(part.startswith(".") for part in parts[parts[0] == ".well-known":]):
            why.append("a hidden file")
        faults += [f"{'/'.join(parts)}: {w}" for w in why]
    return faults


def selftest(path, *share):
    """One script's selftest, as (whether it passed, the last line it wrote, of each stream where it failed, what it wrote to standard output).  A run over the limit is stopped and fails;
    the child is unbuffered (`-u`), so that what it had written by then is still there to read."""
    text = lambda out: out.decode(errors="replace") if isinstance(out, bytes) else out or ""  # bytes where a run timed out
    # each stream's last line: the summary that names the failed cases is on the one, a crash or a case's own refusal on the other
    last = lambda out, err: " | ".join(lines[-1] for lines in (text(out).strip().splitlines(), text(err).strip().splitlines()) if lines)
    try:
        r = subprocess.run([sys.executable, "-u", str(path), "--selftest", *share], capture_output=True, text=True, timeout=SELFTEST_LIMIT)
    except subprocess.TimeoutExpired as e:
        return False, f"stopped at the limit of {SELFTEST_LIMIT} s; last line: {last(e.stdout, e.stderr)}", text(e.stdout)
    return r.returncode == 0, last(r.stdout, "" if r.returncode == 0 else r.stderr), r.stdout


def main():
    # at once, and beside the checks below, each a process with a temporary tree of its own: the longest sets the time
    jobs = [("flow", f"{k}/{FLOW_SHARES}") for k in range(1, FLOW_SHARES + 1)] + [(name,) for name in SCRIPTS if name != "flow"]
    pool = ThreadPoolExecutor(max_workers=min(len(jobs), os.cpu_count() or 1))
    selftests = {} if "--no-selftests" in sys.argv else {job: pool.submit(selftest, SCRIPTS[job[0]], *job[1:]) for job in jobs}
    print("duplicated helpers")
    a, b = source_of(SCRIPTS["flow"], SHARED), source_of(SCRIPTS["library"], SHARED)
    for n in SHARED:
        check(f"{n} identical in flow.py and library.py", n in a and n in b and a[n] == b[n])
    c = source_of(SCRIPTS["formal"], ("unknown_command", "tex_bare"))
    for n in ("unknown_command", "tex_bare"):
        check(f"{n} identical in formal.py", c.get(n) == a.get(n))
    loaders = {n: source_of(p, ("selftest",)).get("selftest") for n, p in SCRIPTS.items()}
    check("the loader of the selftest identical in the five scripts, each selftest beside its script",
          None not in loaders.values() and len(set(loaders.values())) == 1 and all(p.with_name(p.stem + "_selftest.py").is_file() for p in SCRIPTS.values()))
    s, f = source_of(SCRIPTS["setup"], PINS), source_of(SCRIPTS["formal"], PINS)
    for n in PINS:
        check(f"{n} identical in setup.py and formal.py", n in s and n in f and s[n] == f[n])

    # the markdownlint file the setup proposes holds the rules the flow's own lint runs with, so a bare `markdownlint` and an editor agree with it
    ns = {}
    exec(source_of(SCRIPTS["flow"], ("MDLINT_DEFAULT",)).get("MDLINT_DEFAULT", ""), ns)
    with tempfile.TemporaryDirectory() as tmp:
        probe = subprocess.run([sys.executable, str(SCRIPTS["setup"]), "probe", "--root", tmp, "--json"], capture_output=True, text=True)
        files = [p["file"] for p in json.loads(probe.stdout).get("proposals", []) if p["item"] == "markdownlint config"] if probe.returncode == 0 else []
        jsonc = files[0]["text"] if files else ""
        rules = json.loads("".join(l for l in jsonc.splitlines(True) if not l.lstrip().startswith("//"))) if files else None
        check("the setup proposes .markdownlint.jsonc with one comment line, its rules equal to MDLINT_DEFAULT of flow.py",
              bool(files) and files[0]["path"] == ".markdownlint.jsonc" and jsonc.startswith("//") and jsonc.count("\n//") == 0
              and rules == json.loads(ns["MDLINT_DEFAULT"]), probe.stdout[-300:] + probe.stderr)

    ma, mb = source_of(SCRIPTS["flow"], ("_MDLINT_ROOT_CONFIGS",)), source_of(SCRIPTS["setup"], ("_MDLINT_ROOT_CONFIGS",))
    check("_MDLINT_ROOT_CONFIGS identical in flow.py and setup.py", "_MDLINT_ROOT_CONFIGS" in ma and ma == mb)
    ia, ib = source_of(SCRIPTS["flow"], ("INSTRUCTION_FILES",)), source_of(SCRIPTS["setup"], ("INSTRUCTION_FILES",))
    check("INSTRUCTION_FILES identical in flow.py and setup.py", "INSTRUCTION_FILES" in ia and ia == ib)

    print("the flow and the formal plugin's resolver, the two sides of one protocol")
    versions = {n: re.search(r"^RESOLVER_PROTOCOL = (\d+)$", SCRIPTS[n].read_text(encoding="utf-8"), re.M) for n in ("flow", "formal")}
    check("RESOLVER_PROTOCOL is one number, equal in flow.py and formal.py", all(versions.values()) and versions["flow"].group(1) == versions["formal"].group(1))
    with tempfile.TemporaryDirectory() as tmp:
        proj = Path(tmp)
        flow = lambda *argv, cwd=proj: subprocess.run([sys.executable, str(SCRIPTS["flow"]), *argv], capture_output=True, text=True, cwd=cwd)
        check("flow init writes a project's flow.toml with no manifest binding", flow("init").returncode == 0
              and not re.search(r"^#? ?manifest", (proj / "flow.toml").read_text(encoding="utf-8"), re.M))
        (proj / "lean" / "Lib").mkdir(parents=True)
        (proj / "lean" / "Lib" / "A.lean").write_text("theorem thm : True := trivial\n", encoding="utf-8")
        (proj / "scripts").mkdir()
        (proj / "scripts" / "decls.txt").write_text("module Lib.A 1\nLib.A thm\n", encoding="utf-8")
        check("with no formal.toml at the root a formal item is minted unchecked, and the coverage says why",
              flow("finding", "unbound", "--evidence", "formal:Lib/A.lean#thm", "--summary", "s").returncode == 0
              and "resolver formal unchecked (no formal.toml at the root)" in flow("check").stdout)
        (proj / "formal.toml").write_text('[workspace]\ndir = "lean"\n[manifest]\nfiles = ["scripts/decls.txt"]\n[packages]\nLib = "."\n', encoding="utf-8")
        r = flow("finding", "A holds", "--evidence", "formal:Lib/A.lean#thm", "formal:Lib/A.lean", "--summary", "s")
        check("flow finding resolves a formal item of the manifest through the formal script, with no manifest key in flow.toml", r.returncode == 0, r.stdout + r.stderr)
        r = flow("finding", "B holds", "--evidence", "formal:Lib/A.lean#nope", "--summary", "s")
        check("a name the manifest lacks is refused with the resolver's why", r.returncode == 1 and "`nope` is not in the manifest" in r.stderr, r.stdout + r.stderr)
        r = flow("finding", "C holds", "--evidence", "formal:Lib/Z.lean#thm", "--summary", "s")
        check("a path that is no file of the package is refused with the resolver's why", r.returncode == 1 and "Lib/Z.lean is not a file under lean/" in r.stderr, r.stdout + r.stderr)
        r = flow("check")
        check("flow check is green with the item resolved, and says the formal plugin beside the research plugin answered",
              r.returncode == 0 and "resolver formal via the formal plugin beside the research plugin" in r.stdout, r.stdout + r.stderr)
        stub = proj / "stub.py"
        toml = (proj / "flow.toml").read_text(encoding="utf-8")
        for name, body, want in (("an answer in protocol 2", 'print(\'{"protocol": 2, "items": {}}\')', ("unchecked", 0)),
                                 ("an exit 1", "sys.exit(1)", ("did not answer", 1))):
            stub.write_text("import sys\nsys.stdin.read()\n" + body + "\n", encoding="utf-8")
            (proj / "flow.toml").write_text(toml + f'\n[evidence.resolvers]\nformal = [{json.dumps(sys.executable)}, "stub.py"]\n', encoding="utf-8")
            r = flow("check")
            if want[0] == "unchecked":
                ok = r.returncode == 0 and "unchecked: the resolver for formal answered in protocol 2" in r.stdout and "0 problem(s)" in r.stdout
            else:
                ok = r.returncode == 1 and "V6 the resolver for formal did not answer: exit 1" in r.stdout and r.stdout.count("V6") == 1
            check(f"a resolver bound in [evidence.resolvers] that gives {name} leaves the items {'unchecked' if want[1] == 0 else 'with one V6 problem, no record named'}", ok, r.stdout + r.stderr)
        (proj / "flow.toml").write_text(toml, encoding="utf-8")

    print("the research plugin's hook, which refuses a session's first flow or library command once where that tool's skill is not loaded")
    hook_json = json.loads((PLUGINS["research"] / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
    hook_script = PLUGINS["research"] / "hooks/skill_hook.py"
    run_script = PLUGINS["research"] / "hooks/run_hook.py"
    wired = {(event, m.get("matcher")): [h["command"] for h in m["hooks"]] for event, ms in hook_json.items() for m in ms}
    by = lambda script: '${CLAUDE_PLUGIN_ROOT}/hooks/' + script
    check("hooks.json runs the skill hook on PostToolUse (Skill), UserPromptExpansion and PreToolUse (Bash), and the run hook on SubagentStop, PostToolUse (Agent|Task) "
          "and second on PreToolUse (Bash), each by ${CLAUDE_PLUGIN_ROOT} and a file that exists",
          set(wired) == {("PostToolUse", "Skill"), ("PostToolUse", "Agent|Task"), ("UserPromptExpansion", None), ("PreToolUse", "Bash"), ("SubagentStop", None)}
          and len(wired) == sum(len(ms) for ms in hook_json.values())
          and all(h["type"] == "command" for ms in hook_json.values() for m in ms for h in m["hooks"])
          and {k: [("skill_hook.py" if by("skill_hook.py") in c else "run_hook.py" if by("run_hook.py") in c else c) for c in v] for k, v in wired.items()}
          == {("PostToolUse", "Skill"): ["skill_hook.py"], ("UserPromptExpansion", None): ["skill_hook.py"], ("PreToolUse", "Bash"): ["skill_hook.py", "run_hook.py"],
              ("PostToolUse", "Agent|Task"): ["run_hook.py"], ("SubagentStop", None): ["run_hook.py"]}
          and hook_script.is_file() and run_script.is_file() and "*flow*|*library*" in wired["PreToolUse", "Bash"][0] and "in *flow*) " in wired["PreToolUse", "Bash"][1])
    with tempfile.TemporaryDirectory() as tmp:
        data_dir, proj, bare, sub = Path(tmp) / "data", Path(tmp) / "proj", Path(tmp) / "bare", Path(tmp) / "proj" / "deep" / "er"
        sub.mkdir(parents=True)
        bare.mkdir()
        (proj / "flow.toml").write_text("", encoding="utf-8")
        (proj / "library.toml").write_text("", encoding="utf-8")

        def hook(event, env=True, raw=None, **fields):
            payload = {"hook_event_name": event, "cwd": str(proj), **fields} if raw is None else raw
            r = subprocess.run([sys.executable, str(hook_script)], input=payload if raw is not None else json.dumps(payload), capture_output=True, text=True,
                               env={**os.environ, **({"CLAUDE_PLUGIN_DATA": str(data_dir)} if env else {})}, timeout=30)
            return r.returncode, r.stdout

        def bash(session, command, **kw):
            return hook("PreToolUse", session_id=session, tool_name="Bash", tool_input={"command": command}, **kw)

        def denied(out, tool="flow"):
            try:
                o = json.loads(out)["hookSpecificOutput"]
            except (ValueError, KeyError):
                return False
            return o == {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                         "permissionDecisionReason": f"nothing of this command ran, the other commands chained with the {tool} command among them: load the `{tool}` skill (research:{tool}), then run it again"}
        flow_cmd = 'python3 "${CLAUDE_PLUGIN_ROOT}/skills/flow/scripts/flow.py" state'
        check("a flow command with the skill not loaded is denied, once, with the way out",
              denied(bash("s1", flow_cmd)[1]) and bash("s1", flow_cmd) == (0, "") and bash("s1", "flow state") == (0, ""))
        check("another session is refused once on its own", denied(bash("s2", "flow state")[1]) and bash("s2", "flow state") == (0, ""))
        hook("PostToolUse", session_id="s3", tool_name="Skill", tool_input={"skill": "research:flow"})
        check("the Skill call that loads `research:flow` lets the session's flow commands pass, silently", bash("s3", flow_cmd) == (0, ""))
        hook("PostToolUse", session_id="s4", tool_name="Skill", tool_input={"skill": "flow"})
        check("a bare `flow` loads it as well", bash("s4", flow_cmd) == (0, ""))
        hook("PostToolUse", session_id="s5", tool_name="Skill", tool_input={"skill": "research:whatsnext"})
        hook("PostToolUse", session_id="s5", tool_name="Read", tool_input={"skill": "research:flow"})
        check("another skill, or another tool naming it, loads nothing", denied(bash("s5", flow_cmd)[1]))
        hook("UserPromptExpansion", session_id="s6", command_name="research:flow")
        check("a typed /research:flow loads it", bash("s6", "flow state") == (0, ""))
        hook("UserPromptExpansion", session_id="s7", command_name="research:whatsnext")
        check("a typed /research:whatsnext does not", denied(bash("s7", "flow state")[1]))
        not_flow = ["git status", "git commit -m 'run `flow check`; python3 flow.py'", "cat plugins/research/skills/flow/scripts/flow.py", "ls flow",
                    "echo flow check", "grep -n flow flow.toml", "python3 other.py flow.py", "cat <<'EOF'\nflow check\nEOF", "",
                    'git commit -m "Fix the hook\n\nflow check\npython3 flow.py state"', "echo done # flow check", "python3 -m py_compile flow.py"]
        check("a command that is not a flow command passes, and spends no refusal",
              all(bash("s8", c) == (0, "") for c in not_flow) and denied(bash("s8", "flow state")[1]))
        forms = [flow_cmd, "python3 ${CLAUDE_PLUGIN_ROOT}/skills/flow/scripts/flow.py show task-0001", "python3.12 -u .agents/skills/flow/scripts/flow.py show task-0001",
                 "cd sub && FOO=1 python3 /a/b/flow.py make task-0001 --resolution r.md", "flow touched --since HEAD", "git add -A; flow state | head",
                 "uv run python3 plugins/research/skills/flow/scripts/flow.py state", "echo go\npython3 flow.py state",
                 'git commit -m "two\nlines" && flow state', "bash -c 'python3 flow.py state'", "timeout 30 python3 flow.py state", "./flow.py state", "uv run flow.py state"]
        check("each form the skill and the package give for a flow command is one", all(denied(bash(f"form{i}", c)[1]) for i, c in enumerate(forms)))
        helps = ["python3 PATH/flow.py evidence --help", "flow -h", "python3 flow.py --help", "flow.py show -h", "bash -c 'flow check --help'"]
        check("a flow command that only asks for help passes with the skill not loaded, and spends no refusal",
              all(bash("s8h", c) == (0, "") for c in helps) and denied(bash("s8h", "flow state")[1]))
        reads = ["flow check", "python3 PATH/flow.py check --staged", "flow doctor", "flow doctor --all", "flow init --print-instructions", "flow --root X check",
                 "python3 PATH/flow.py --json doctor", "flow --root=X doctor", "flow --today 2026-12-13 --root X check", "bash -c 'flow check'",
                 "cd sub && flow check && flow doctor"]
        check("flow check, flow doctor without --fix and flow init --print-instructions pass with the skill not loaded, spend no refusal and leave no marker",
              all(bash("s8r", c) == (0, "") for c in reads) and not (data_dir / "refused-flow--s8r").exists() and denied(bash("s8r", "flow state")[1]) and (data_dir / "refused-flow--s8r").is_file())
        writes = ["flow doctor --fix", "flow init", "flow state", "flow --root X doctor --fix", "python3 PATH/flow.py doctor --fix --all", "flow doctor --fi", "flow init --records r",
                  "flow init --print", "flow --root X state", "flow --root=X init", "flow --today doctor", "flow --root", "flow check && flow doctor --fix", "flow check; flow log add e.md",
                  "flow doctor && flow state", "bash -c 'flow doctor --fix'", "flow touched", "flow report whatsnext", "flow show task-0001", "flow --json state --check"]
        check("every other command, the other reads included, is refused: flow doctor --fix (whatever its spelling), flow init, flow state and the rest",
              all(denied(bash(f"w{i}", c)[1]) for i, c in enumerate(writes)))
        check("a command that is no help request is still refused", all(denied(bash(f"nh{i}", c)[1]) for i, c in enumerate(
              ["python3 PATH/flow.py evidence finding-0001 --note help", "flow --helpful", "flow check; flow state -h2",
               "flow --help && flow set task-0001 --state done", "bash -c 'flow -h; flow state'", "flow state --help-me"])))
        check("a help word that is a flag's value is the script's own help request, argparse printing help for it, so it passes",
              all(bash("s8q", c) == (0, "") for c in ['flow note task-0001 --body "-h"', 'flow evidence finding-0001 --retire a --reason "--help"']))
        check("with no flow.toml from the working directory up, a flow command passes, and spends no refusal",
              bash("s9", "flow state", cwd=str(bare)) == (0, "") and denied(bash("s9", "flow state")[1]))
        check("a flow.toml above the working directory counts", denied(bash("s10", "flow state", cwd=str(sub))[1]))
        hook("PostToolUse", session_id="s11", tool_name="Skill", tool_input={"skill": "research:flow"})
        check("a subagent is keyed apart: the session's load does not cover it, it is refused once, and its own load covers it",
              denied(bash("s11", "flow state", agent_id="a1")[1]) and bash("s11", "flow state", agent_id="a1") == (0, "") and bash("s11", "flow state") == (0, "")
              and denied(bash("s11", "flow state", agent_id="a2")[1])
              and hook("PostToolUse", session_id="s11", agent_id="a3", tool_name="Skill", tool_input={"skill": "research:flow"}) == (0, "")
              and bash("s11", "flow state", agent_id="a3") == (0, ""))
        check("malformed input, a missing data directory or session id, and other events pass with exit 0 and no output",
              all(hook("PreToolUse", raw=raw) == (0, "") for raw in ("", "not json", "[]", "null", '{"hook_event_name": "PreToolUse"}', '{"tool_input": 3}'))
              and bash("s12", "flow state", env=False) == (0, "")
              and hook("PreToolUse", tool_name="Bash", tool_input={"command": "flow state"}) == (0, "")
              and hook("PreToolUse", session_id="s12", tool_name="Bash", tool_input="flow state") == (0, "")
              and hook("PreToolUse", session_id="s12", tool_name="Bash", tool_input={"command": ["flow", "check"]}) == (0, "")
              and hook("PreToolUse", session_id="s12", tool_name="Read", tool_input={"command": "flow state"}) == (0, "")
              and hook("SessionStart", session_id="s12") == (0, ""))
        lib_cmd = 'python3 "${CLAUDE_PLUGIN_ROOT}/skills/library/scripts/library.py" register "A title" --kind paper'
        check("a library command with the skill not loaded is denied, once, with the way out, in the library's own words",
              denied(bash("l1", lib_cmd)[1], "library") and bash("l1", lib_cmd) == (0, "") and bash("l1", "library show key") == (0, ""))
        hook("PostToolUse", session_id="l2", tool_name="Skill", tool_input={"skill": "research:library"})
        hook("PostToolUse", session_id="l3", tool_name="Skill", tool_input={"skill": "library"})
        hook("UserPromptExpansion", session_id="l4", command_name="/research:library")
        check("the Skill call that loads `research:library` or `library`, and a typed /research:library, let the session's library commands pass, silently",
              all(bash(s_, lib_cmd) == (0, "") and bash(s_, "library show key") == (0, "") for s_ in ("l2", "l3", "l4")) and (data_dir / "loaded-library--l2").is_file())
        hook("UserPromptExpansion", session_id="l5", command_name="research:whatsnext")
        hook("PostToolUse", session_id="l5", tool_name="Read", tool_input={"skill": "research:library"})
        check("another skill, or another tool naming the library skill, loads nothing", denied(bash("l5", "library show key")[1], "library"))
        lib_forms = [lib_cmd, "python3 ${CLAUDE_PLUGIN_ROOT}/skills/library/scripts/library.py find x", "python3.12 -u .agents/skills/library/scripts/library.py show key",
                     "cd sub && FOO=1 python3 /a/b/library.py register T --kind paper", "library show key", "git add -A; library find x | head", "./library.py find x",
                     "uv run python3 plugins/research/skills/library/scripts/library.py find x", "uv run library.py find x", "timeout 30 python3 library.py find x",
                     "bash -c 'library find x'", "echo go\npython3 library.py find x"]
        check("each form the skill and the package give for a library command is one", all(denied(bash(f"lform{i}", c)[1], "library") for i, c in enumerate(lib_forms)))
        lib_free = ["library check", "python3 PATH/library.py check --staged", "library init --print-instructions", "library --root X check", "library --json check",
                    "library --today 2026-12-14 --root=X check", "bash -c 'library check'", "cd sub && library check && library init --print-instructions",
                    "python3 PATH/library.py find --help", "library -h", "library.py register --help", "bash -c 'library show --help'"]
        check("library check, library init --print-instructions and a help request pass with the skill not loaded, spend no refusal and leave no marker",
              all(bash("l6", c) == (0, "") for c in lib_free) and not (data_dir / "refused-library--l6").exists()
              and denied(bash("l6", "library find x")[1], "library") and (data_dir / "refused-library--l6").is_file())
        lib_writes = ["library init", "library init --dir refs", "library doctor", "library check && library find x", "library --root X find x", "library --root", "library init --print",
                      "bash -c 'library init'", "library check; library show key", "library show key --help-me", "library find"]
        check("every other library command is refused, `init` without `--print-instructions` included, and `doctor`, which only the flow has, is not a pass",
              all(denied(bash(f"lw{i}", c)[1], "library") for i, c in enumerate(lib_writes)))
        check("the flow's `doctor` pass is the flow's alone: `library doctor` is refused where `flow doctor` passes",
              bash("l7", "flow doctor") == (0, "") and denied(bash("l7", "library doctor")[1], "library"))
        check("with no library.toml from the working directory up, a library command passes, and spends no refusal",
              bash("l8", "library find x", cwd=str(bare)) == (0, "") and denied(bash("l8", "library find x")[1], "library"))
        (proj.parent / "flowonly").mkdir()
        (proj.parent / "flowonly" / "flow.toml").write_text("", encoding="utf-8")
        check("a project with a flow.toml and no library.toml asks for the flow skill only",
              bash("l9", "library find x", cwd=str(proj.parent / "flowonly")) == (0, "") and denied(bash("l9", "flow state", cwd=str(proj.parent / "flowonly"))[1]))
        check("a library.toml above the working directory counts", denied(bash("l10", "library find x", cwd=str(sub))[1], "library"))
        hook("PostToolUse", session_id="x1", tool_name="Skill", tool_input={"skill": "research:flow"})
        check("a flow load does not cover a library command, which is refused once",
              denied(bash("x1", "library find x")[1], "library") and bash("x1", "library find x") == (0, "") and bash("x1", "flow state") == (0, ""))
        hook("PostToolUse", session_id="x3", tool_name="Skill", tool_input={"skill": "research:library"})
        check("a library load does not cover a flow command, which is refused once",
              denied(bash("x3", "flow state")[1]) and bash("x3", "flow state") == (0, "") and bash("x3", "library find x") == (0, ""))
        check("a refusal of the library spends none of the flow's, and the reverse",
              denied(bash("x4", "library find x")[1], "library") and denied(bash("x4", "flow state")[1]) and bash("x4", "flow state") == (0, "")
              and denied(bash("x4b", "flow state")[1]) and denied(bash("x4b", "library find x")[1], "library"))
        both = "flow state && library find x"
        check("a line that runs both is refused for the first of them in the line's order that is unloaded and not refused yet, once, and the other is asked at its next command",
              denied(bash("x5", both)[1]) and denied(bash("x5", both)[1], "library") and bash("x5", both) == (0, "")
              and denied(bash("x6", "library find x; flow state")[1], "library") and denied(bash("x6", "library find x; flow state")[1])
              and bash("x6", "library find x; flow state") == (0, ""))
        hook("PostToolUse", session_id="x7", tool_name="Skill", tool_input={"skill": "research:flow"})
        hook("PostToolUse", session_id="x8", tool_name="Skill", tool_input={"skill": "research:library"})
        hook("PostToolUse", session_id="x9", tool_name="Skill", tool_input={"skill": "flow"})
        hook("PostToolUse", session_id="x9", tool_name="Skill", tool_input={"skill": "library"})
        check("a line that runs both is refused for the tool whose skill is not loaded, and passes where both are",
              denied(bash("x7", both)[1], "library") and denied(bash("x8", both)[1]) and bash("x9", both) == (0, ""))
        hook("PostToolUse", session_id="s14", tool_name="Skill", tool_input={"skill": "research:library"})
        check("a subagent is keyed apart for the library as for the flow: the session's load does not cover it, it is refused once, and its own load covers it",
              denied(bash("s14", "library find x", agent_id="a1")[1], "library") and bash("s14", "library find x", agent_id="a1") == (0, "") and bash("s14", "library find x") == (0, "")
              and denied(bash("s14", "library find x", agent_id="a2")[1], "library")
              and hook("PostToolUse", session_id="s14", agent_id="a3", tool_name="Skill", tool_input={"skill": "research:library"}) == (0, "")
              and bash("s14", "library find x", agent_id="a3") == (0, ""))
        check("a command that only names the library script, in a commit message, a here-document or a path, is no library command",
              all(bash("l11", c) == (0, "") for c in ["git commit -m 'run `library check`; python3 library.py find'", "cat plugins/research/skills/library/scripts/library.py", "echo library find",
                                                      "python3 other.py library.py", "ls library", "cat <<'EOF'\nlibrary find x\nEOF"]) and denied(bash("l11", "library find x")[1], "library"))
        pre_cmd = hook_json["PreToolUse"][0]["hooks"][0]["command"]

        def filtered(session, command):
            """The PreToolUse command of hooks.json itself, as Claude Code runs it, over a Bash call's input."""
            payload = {"hook_event_name": "PreToolUse", "cwd": str(proj), "session_id": session, "tool_name": "Bash", "tool_input": {"command": command}}
            r = subprocess.run(["bash", "-c", pre_cmd], input=json.dumps(payload), capture_output=True, text=True, timeout=30,
                               env={**os.environ, "CLAUDE_PLUGIN_DATA": str(data_dir), "CLAUDE_PLUGIN_ROOT": str(PLUGINS["research"])})
            return r.stdout
        check("the PreToolUse command of hooks.json sends a flow command and a library command to the script, and a command naming neither passes unread",
              denied(filtered("f1", "flow state")) and denied(filtered("f2", "library find x"), "library") and filtered("f3", "ls") == "" and filtered("f3", "flow state") != "")
        old = data_dir / "loaded-flow--ancient"
        old.write_text("", encoding="utf-8")
        os.utime(old, (time.time() - 5 * 86400, time.time() - 5 * 86400))
        hook("UserPromptExpansion", session_id="s13", command_name="research:flow")
        check("a marker older than a few days is removed when a new one is written, a recent one is kept",
              not old.exists() and (data_dir / "loaded-flow--s13").is_file() and (data_dir / "loaded-flow--s3").is_file())

    print("the research plugin's other hook, which writes what the harness states of a session and its subagents into the session's spool")
    with tempfile.TemporaryDirectory() as tmp:
        state, proj, bare, deep = Path(tmp) / "state" / "runs", Path(tmp) / "proj", Path(tmp) / "bare", Path(tmp) / "proj" / "deep" / "er"
        deep.mkdir(parents=True)
        bare.mkdir()
        real = os.path.realpath(proj)
        (proj / "flow.toml").write_text('[paths]\nruns = "docs/runs"\n', encoding="utf-8")
        session, agent = "00000000-0000-4000-8000-000000000001", "a0000000000000001"
        clean = {k: v for k, v in os.environ.items() if k not in ("RESEARCH_KIT_STATE", "XDG_STATE_HOME", "AI_AGENT")}
        base_env = {**clean, "RESEARCH_KIT_STATE": str(state), "AI_AGENT": "claude-code_2-1-358_harness", "CLAUDE_PLUGIN_ROOT": str(PLUGINS["research"])}

        def run(payload, env=base_env, raw=None, command=None):
            argv = ["bash", "-c", command] if command else [sys.executable, str(run_script)]
            r = subprocess.run(argv, input=raw if raw is not None else json.dumps(payload), capture_output=True, text=True, env=env, timeout=30)
            return r.returncode, r.stdout + r.stderr

        def spool(name=session, folder=state):
            f = folder / f"{name}.jsonl"
            return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.startswith("{") and x.endswith("}")] if f.is_file() else []

        def context(event, model="claude-sonnet-5-6", effort="medium", sid=session, cwd=proj, **more):
            """The harness's input as it gives it on PreToolUse, PostToolUse and SubagentStop, the prompt and the answers cut."""
            return {"session_id": sid, "transcript_path": "/x/session.jsonl", "cwd": str(cwd), "prompt_id": "p", "permission_mode": "default",
                    "effort": {"level": effort}, "model": model, "context_window": {"context_window_size": 1000000}, "hook_event_name": event, **more}

        sub = {"agent_id": agent, "agent_type": "general-purpose"}
        stop = context("SubagentStop", effort="low", **sub, stop_hook_active=False, agent_transcript_path="/x/agent.jsonl",
                       last_assistant_message="cut", background_tasks=[], session_crons=[])
        asked = {"description": "Print effort env var", "prompt": "cut", "subagent_type": "general-purpose", "model": "sonnet", "effort": "low", "run_in_background": False}
        foreground = context("PostToolUse", tool_name="Agent", tool_input=asked, tool_use_id="toolu_1", duration_ms=2320, tool_response={
            "status": "completed", "prompt": "cut", "agentId": agent, "agentType": "general-purpose", "content": [{"type": "text", "text": "cut"}],
            "resolvedModel": "claude-sonnet-5-6", "totalDurationMs": 2310, "totalTokens": 29608, "totalToolUseCount": 1})
        background = context("PostToolUse", tool_name="Agent", tool_input={**asked, "effort": "high", "run_in_background": True}, tool_use_id="toolu_2", duration_ms=4,
                             tool_response={"isAsync": True, "status": "async_launched", "agentId": "a0000000000000002", "description": "Print effort env var",
                                            "resolvedModel": "claude-sonnet-5-6", "prompt": "cut", "outputFile": "/x/out", "canReadOutputFile": True})

        def bash(command="flow state", **kw):
            return context("PreToolUse", tool_name="Bash", tool_input={"command": command}, tool_use_id="toolu_3", **kw)

        def timed(line):
            return bool(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", line.pop("time", "")))

        quiet = [run(stop) == (0, "")]
        line = (spool() or [{}])[-1]
        check("SubagentStop writes the subagent's line, its keys in order, with the subagent's model and effort and the harness's version",
              quiet == [True] and list(line) == ["event", "time", "session", "root", "agent", "agent_type", "model", "effort", "harness", "harness_version", "tokens", "duration_ms", "transcript"] and timed(line)
              and line == {"event": "stop", "session": session, "root": real, "agent": agent, "agent_type": "general-purpose", "model": "claude-sonnet-5-6", "effort": "low",
                           "harness": "claude-code", "harness_version": "2.1.358", "tokens": None, "duration_ms": None, "transcript": False}, str(line))

        def block(kind, at, content, ident=None, usage=None):
            message = {"role": kind, "content": content, **({"id": ident, "usage": usage} if kind == "assistant" else {})}
            return json.dumps({"type": kind, "timestamp": f"2026-01-01T10:{at}Z", "message": message})
        usage = lambda *n: dict(zip(("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"), n), service_tier="standard")
        first, result = usage(2, 100, 1000, 50), [{"type": "tool_result", "content": "x"}]
        transcript = Path(tmp) / "agent.jsonl"
        lines = [block("user", "00:00.000", "the prompt"), block("assistant", "00:10.000", [{"type": "thinking"}], "m1", first),
                 block("assistant", "00:11.000", [{"type": "tool_use"}], "m1", first), json.dumps({"type": "attachment", "timestamp": "2026-01-01T10:59:00.000Z"}), "{torn",
                 block("user", "00:20.500", result), block("assistant", "00:30.500", [{"type": "text"}], "m2", usage(3, 0, 1100, 70))]
        costs = []
        for more in ([], [block("user", "30:30.500", "go on"), block("assistant", "30:40.500", [{"type": "text"}], "m3", usage(4, 7, 1200, 30))]):
            lines += more
            transcript.write_text("\n".join(lines) + "\n", encoding="utf-8")
            costs.append((run({**stop, "session_id": "cost", "agent_transcript_path": str(transcript)}), [spool("cost")[-1][k] for k in ("tokens", "duration_ms", "transcript")]))
        check("a stop sums the usage of every request in the subagent's transcript, a message of two lines once, and its time without the wait before it was continued",
              costs == [((0, ""), [{"input": 5, "cache_write": 100, "cache_read": 2100, "output": 120}, 30500, True]),
                        ((0, ""), [{"input": 9, "cache_write": 107, "cache_read": 3300, "output": 150}, 40500, True])], str(costs))
        transcript.write_text("\n".join([block("assistant", "00:00.000", [{"type": "tool_use"}], "m0", usage(9, 9, 9, 9)), *lines]) + "\n", encoding="utf-8")
        run({**stop, "session_id": "fork", "agent_transcript_path": str(transcript)})
        check("a fork's transcript, which opens with its dispatcher's request, is summed without it",
              [spool("fork")[-1][k] for k in ("tokens", "duration_ms")] == costs[1][1][:2], str(spool("fork")))
        transcript.write_text('[1]\n{"type": "assistant", "message": 3, "timestamp": "soon"}\n', encoding="utf-8")
        check("a transcript that states nothing gives nulls, and the line is written",
              run({**stop, "session_id": "cost", "agent_transcript_path": str(transcript)}) == (0, "") and len(spool("cost")) == 3
              and [spool("cost")[-1][k] for k in ("tokens", "duration_ms", "transcript")] == [None, None, True])
        check("an agent of the harness's own, its type empty and no transcript kept, is written with no type and `transcript` false",
              run({**stop, "session_id": "own", "agent_type": ""}) == (0, "") and [(x["agent_type"], x["transcript"]) for x in spool("own")] == [(None, False)])
        check("the spool's directory and file are the user's alone", os.name != "posix" or ((state.stat().st_mode & 0o777, (state / f"{session}.jsonl").stat().st_mode & 0o777) == (0o700, 0o600)))
        quiet = run(foreground) == (0, "")
        line = spool()[-1]
        keys = ["event", "time", "session", "root", "agent", "dispatcher", "subagent_type", "description", "named", "resolved_model", "duration_ms", "background"]
        check("PostToolUse of a foreground dispatch writes what it named, what the dispatcher ran at, the resolved model and the duration, and neither the last request's size nor the prompt",
              quiet and list(line) == keys and timed(line) and "cut" not in json.dumps(line)
              and line == {"event": "dispatch", "session": session, "root": real, "agent": agent, "dispatcher": {"agent": None, "model": "claude-sonnet-5-6", "effort": "medium"},
                           "subagent_type": "general-purpose", "description": "Print effort env var", "named": {"model": "sonnet", "effort": "low"},
                           "resolved_model": "claude-sonnet-5-6", "duration_ms": 2310, "background": False}, str(line))
        quiet = run({**background, "tool_name": "Task", **sub}) == (0, "")
        line = spool()[-1]
        check("a background dispatch, under the tool's other name and from a subagent, has no duration and says who dispatched",
              quiet and list(line) == keys and (line["agent"], line["duration_ms"], line["background"]) == ("a0000000000000002", None, True)
              and line["dispatcher"] == {"agent": agent, "model": "claude-sonnet-5-6", "effort": "medium"} and line["named"] == {"model": "sonnet", "effort": "high"}, str(line))
        count = len(spool())
        check("a dispatch whose response holds no agent's id, another tool and another event write nothing",
              all(run(p) == (0, "") for p in ({**foreground, "tool_response": {"status": "completed"}}, {**foreground, "tool_response": "failed"},
                                              {**foreground, "tool_name": "Read"}, {**bash(), "tool_name": "Read"}, context("SessionStart")))
              and len(spool()) == count)

        def selves():
            return [(x["agent"], x["model"], x["effort"]) for x in spool() if x["event"] == "self"]
        root = (None, "claude-sonnet-5-6", "medium")
        quiet = [run(bash()), run(bash())]
        line = spool()[-1]
        check("PreToolUse of a Bash command writes the context's `self` line, once",
              quiet == [(0, "")] * 2 and selves() == [root] and list(line) == ["event", "time", "session", "root", "agent", "agent_type", "model", "effort", "harness", "harness_version"]
              and line["agent_type"] is None and timed(line), str(line))
        for p in (bash(effort="low", **sub), bash(effort="low", **sub), bash(), bash(model="claude-opus-5-6"), stop, bash(model="claude-opus-5-6"), bash(model="claude-opus-5-6", effort="high")):
            run(p)
        check("it is written again where the agent, the model or the effort differs from the last `self` line, an earlier one that agreed notwithstanding",
              selves() == [root, (agent, "claude-sonnet-5-6", "low"), root, (None, "claude-opus-5-6", "medium"), (None, "claude-opus-5-6", "high")], str(selves()))
        with open(state / f"{session}.jsonl", "a", encoding="utf-8") as f:
            f.write('[1]\n{"event": "self", "agent": nu\n')
        count = len(selves())
        check("a line of the spool that does not read is skipped",
              run(bash(model="claude-opus-5-6", effort="high")) == (0, "") and len(selves()) == count and run(bash()) == (0, "") and selves()[-1] == root)
        lacking = bash(sid="lacking")
        del lacking["model"], lacking["effort"]
        check("a field the input lacks is null and the line is written, and an AI_AGENT of another shape gives a null version",
              run(lacking, env={**base_env, "AI_AGENT": "other"}) == (0, "")
              and [(x["model"], x["effort"], x["harness_version"]) for x in spool("lacking")] == [(None, None, None)])
        check("the session's id is made safe as a file name, the line holding it as given",
              run(bash(sid="../a b")) == (0, "") and [x["session"] for x in spool(".._a_b")] == ["../a b"])

        before = sorted(p.name for p in state.iterdir())
        (bare / "flow.toml").write_text("[paths]\n", encoding="utf-8")
        unbound = []
        for toml in ('[paths]\nranks = "r"\n', '[paths]\nruns = ""\n', "[paths]\nruns = 3\n", "paths = 1\n", '[paths\nruns = "r"\n', ""):
            (bare / "flow.toml").write_text(toml, encoding="utf-8")
            unbound += [run(p) == (0, "") for p in (bash(sid="unbound", cwd=bare), {**stop, "session_id": "unbound", "cwd": str(bare)},
                                                    {**foreground, "session_id": "unbound", "cwd": str(bare)})]
        check("an unbound project, a flow.toml that does not read and no flow.toml at all write nothing and print nothing",
              all(unbound) and run(bash(sid="unbound", cwd=tmp)) == (0, "") and sorted(p.name for p in state.iterdir()) == before)
        check("a flow.toml above the working directory counts, and its directory is the line's `root`",
              run(bash(sid="deep", cwd=deep)) == (0, "") and [x["root"] for x in spool("deep")] == [real])
        if os.name == "posix":
            link = Path(tmp) / "link"
            link.symlink_to(proj)
            other = Path(tmp) / "other"
            other.mkdir()
            (other / "flow.toml").write_text('[paths]\nruns = "r"\n', encoding="utf-8")
            for where in (link, link, other):
                run(bash(sid="moved", cwd=where))
            check("`root` is the real path of a linked directory, and a `self` line is written again where the root alone differs",
                  [x["root"] for x in spool("moved")] == [real, os.path.realpath(other)], str(spool("moved")))
        before = sorted(p.name for p in state.iterdir())
        check("input that is no JSON, or lacks the session or the working directory, exits 0 with no output and writes nothing",
              all(run(None, raw=raw) == (0, "") for raw in ("", "not json", "[]", "null", '{"hook_event_name": "SubagentStop"}', '{"tool_input": 3}'))
              and run({**bash(), "session_id": None}) == (0, "") and run({**bash(sid="no-cwd"), "cwd": 3}) == (0, "")
              and sorted(p.name for p in state.iterdir()) == before)

        worded = json.dumps({**foreground, "session_id": "locale", "tool_input": {**asked, "description": "\u0141 \u2014 \u00e9"}}, ensure_ascii=False)
        r = subprocess.run([sys.executable, str(run_script)], input=worded.encode("utf-8"), capture_output=True, env={**base_env, "PYTHONIOENCODING": "cp1252"}, timeout=30)
        check("the input is read as UTF-8 where the locale reads text otherwise, a description outside it kept",
              (r.returncode, r.stdout + r.stderr) == (0, b"") and [x["description"] for x in spool("locale")] == ["\u0141 \u2014 \u00e9"])

        second = wired["PreToolUse", "Bash"][1]
        check("the PreToolUse command of hooks.json sends a command that names flow to the script, and another passes unread",
              run(bash("ls", sid="shell"), command=second) == (0, "") and spool("shell") == []
              and run(bash("flow state", sid="shell"), command=second) == (0, "") and len(spool("shell")) == 1)

        old, recent, other = state / "old.jsonl", state / "recent.jsonl", state / "old.txt"
        for f, days in ((old, 31), (recent, 29), (other, 31), (state / "deep.jsonl", 31)):
            f.touch()
            os.utime(f, (time.time() - days * 86400,) * 2)
        run(bash(sid="deep", effort="low"))
        check("when a line is written, a spool file older than thirty days is removed, never the one written, a recent one or a file of another kind",
              not old.exists() and recent.is_file() and other.is_file() and len(spool("deep")) == 2)

        xdg, home = Path(tmp) / "xdg", Path(tmp) / "home"
        check("without RESEARCH_KIT_STATE the spool is under $XDG_STATE_HOME/research-kit/runs, else ~/.local/state/research-kit/runs",
              run(bash(), env={**clean, "XDG_STATE_HOME": str(xdg)}) == (0, "") and len(spool(folder=xdg / "research-kit" / "runs")) == 1
              and run(bash(), env={**clean, "HOME": str(home), "USERPROFILE": str(home)}) == (0, "")
              and len(spool(folder=home / ".local" / "state" / "research-kit" / "runs")) == 1)

    print("manifests")
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    codex = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
    cursor = json.loads((ROOT / ".cursor-plugin/marketplace.json").read_text())
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    check("both marketplaces list the two plugins by name, each at its own directory",
          [e["name"] for e in market["plugins"]] == list(PLUGINS) == [e["name"] for e in codex["plugins"]]
          and all(e["source"] == f"./plugins/{e['name']}" for e in market["plugins"])
          and all(e["source"]["path"] == f"./plugins/{e['name']}" for e in codex["plugins"]))
    check("the marketplace entries carry no version (Claude Code would read plugin.json's over it without a word)",
          all("version" not in e for e in market["plugins"]) and "version" not in market.get("metadata", {}))
    check("Cursor's marketplace is Claude Code's: the same name, plugins, sources and descriptions, and no version",
          {k: cursor.get(k) for k in ("name", "owner")} == {k: market.get(k) for k in ("name", "owner")}
          and [(e["name"], e["source"], e["description"]) for e in cursor["plugins"]]
          == [(e["name"], e["source"], e["description"]) for e in market["plugins"]]
          and all("version" not in e for e in cursor["plugins"]) and "version" not in cursor.get("metadata", {}))
    manifests = {}
    for name, pl in PLUGINS.items():
        claude = json.loads((pl / ".claude-plugin/plugin.json").read_text())
        agent = json.loads((pl / "plugin.json").read_text())
        manifests[name] = (claude, agent)
        entry = next(e for e in market["plugins"] if e["name"] == name)
        check(f"{name}: name and description agree across its two manifests and its marketplace entry",
              claude.get("name") == agent.get("name") == name and claude.get("description") == agent.get("description") == entry.get("description"))
        check(f"{name}: version agrees across plugin.json and the Claude manifest", claude.get("version") == agent.get("version") and bool(claude.get("version")))
        check(f"{name}: the marketplace tags are among the keywords, and the keywords agree",
              set(entry.get("tags", [])) <= set(claude.get("keywords", [])) and claude.get("keywords") == agent.get("keywords"))
        check(f"{name}: the Agent Plugins manifest names its schema and no unknown field",
              agent.get("$schema") == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
              and set(agent) <= {"$schema", "name", "version", "description", "author", "homepage", "repository", "license", "keywords", "extensions"})
        check(f"{name}: the Codex extension carries an interface", "interface" in agent.get("extensions", {}).get("com.openai", {}))
        check(f"{name}: licensed Apache-2.0 in both manifests", claude.get("license") == agent.get("license") == "Apache-2.0")
    rk, fm = manifests["research"][0], manifests["formal"][0]
    check("pyproject names the package after the repository", project.get("name") == "research-kit")
    check("pyproject's version is the two plugins'", project.get("version") == rk.get("version") == fm.get("version"))
    check("pyproject's description names each console script it carries",
          all(f"{n} (" in project.get("description", "") for n in project["scripts"]))
    check("pyproject's keywords hold both plugins'", set(project.get("keywords", [])) >= set(rk.get("keywords", [])) | set(fm.get("keywords", [])))
    hooks = (ROOT / ".pre-commit-hooks.yaml").read_text()
    check("the pre-commit hooks call the console scripts pyproject declares",
          all(f"entry: {n} check" in hooks for n in ("flow", "library", "formal")) and set(project["scripts"]) == {"flow", "library", "dashboard", "formal"})
    entries = dict(re.findall(r"^- id: (\S+)\n(?:  .*\n)*?  entry: (.*)$", hooks, re.M))
    check("flow-check and library-check read the git index (`--staged`), the four formal hooks the working tree",
          entries.get("flow-check") == "flow check --staged" and entries.get("library-check") == "library check --staged"
          and {k: v for k, v in entries.items() if k.startswith("formal-")} == {"formal-check": "formal check", "formal-cite": "formal cite",
                                                                              "formal-anchors": "formal anchors", "formal-register": "formal register"})
    forced = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["hatch"]["build"]["targets"]["wheel"]["force-include"]
    check("every console script's file is carried into the package (the setup probe is the skill's alone)",
          {ROOT / k for k in forced} == {SCRIPTS[n] for n in project["scripts"]})

    print("changelog")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    heads = re.findall(r"^## (.*)$", changelog, re.M)
    bodies = re.split(r"^## .*$", changelog, flags=re.M)[1:]
    released = [(re.fullmatch(r"v(\d+)\.(\d+)\.(\d+) — (\d{4}-\d{2}-\d{2})", h), b) for h, b in zip(heads, bodies) if h != "Unreleased"]
    check("every changelog heading is `## Unreleased` or `## vX.Y.Z — YYYY-MM-DD` (release.yml finds a release's notes by it)",
          all(m for m, _ in released), str([h for h in heads if h != "Unreleased" and not re.fullmatch(r"v\d+\.\d+\.\d+ — \d{4}-\d{2}-\d{2}", h)]))
    check("`## Unreleased` is at most one heading, above every release", "Unreleased" not in heads[1:])
    if all(m for m, _ in released):
        versions = [tuple(map(int, m.groups()[:3])) for m, _ in released]
        dates = [m.group(4) for m, _ in released]

        def is_date(s):
            try:
                return bool(datetime.date.fromisoformat(s))
            except ValueError:
                return False
        check("the releases run newest first, each with a real date and notes",
              versions == sorted(set(versions), reverse=True) and dates == sorted(dates, reverse=True)
              and all(map(is_date, dates)) and all(b.strip() for _, b in released))
        check("the last release in the changelog is the version the version fields carry (bumped at the release, by tools/release.py)",
              not released or ".".join(released[0][0].groups()[:3]) == project.get("version"))

    print("skills")
    for d in SKILL_DIRS:
        text = (d / "SKILL.md").read_text(encoding="utf-8") if (d / "SKILL.md").is_file() else ""
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        fm = {}
        if m:
            for line in m.group(1).split("\n"):
                km = re.match(r"^([a-z-]+):\s*(.*)$", line)
                if km:
                    fm[km.group(1)] = km.group(2)
        check(f"{label(d)}: SKILL.md with name and description in the frontmatter", fm.get("name") == d.name and len(fm.get("description", "")) > 40)
        check(f"{label(d)}: licensed Apache-2.0 in the frontmatter", fm.get("license") == "Apache-2.0")
        check(f"{label(d)}: no unquoted colon-space inside a frontmatter value (the skills CLI reads it as a nested mapping)",
              all(": " not in v or v.startswith(("\"", "'")) for v in fm.values()), str([k for k, v in fm.items() if ": " in v and not v.startswith(("\"", "'"))]))
        check(f"{label(d)}: only the standard's frontmatter keys",
              set(fm) <= {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}, str(set(fm)))
        for script in re.findall(r"`scripts/([\w.-]+\.py)`", text):
            # a skill may name another skill's script ("`scripts/flow.py` of the `flow` skill")
            check(f"{label(d)}: names scripts/{script}, which exists in this or a sibling skill",
                  (d / "scripts" / script).is_file() or any((s_ / "scripts" / script).is_file() for s_ in SKILL_DIRS))
        for ref in sorted(set(re.findall(r"`references/([\w.-]+\.md)`", text))):
            # a skill may name another skill's reference ("`references/x.md` of the `handoff` skill")
            check(f"{label(d)}: names references/{ref}, which exists in this or a sibling skill",
                  (d / "references" / ref).is_file() or any((s_ / "references" / ref).is_file() for s_ in SKILL_DIRS))
        ct = d / "component.toml"
        if ct.is_file():
            c = tomllib.loads(ct.read_text())
            check(f"{label(d)}: component.toml names a script that exists and a bindings file",
                  (d / c["command"][-1]).is_file() and bool(c.get("bindings")))
    check("no bin/ directory (claude.ai and Cowork refuse a plugin that has one)", not (ROOT / "bin").exists())
    check("the formal plugin has its agent", (PLUGINS["formal"] / "agents/prover.md").is_file() and "name: prover" in (PLUGINS["formal"] / "agents/prover.md").read_text())
    # agents/ is the portable copy, on the session's own model (agents are outside the Agent Plugins 1.0 format);
    # Claude Code's manifest names its own copy (model: sonnet)
    portable, claude = ((PLUGINS["formal"] / d / "prover.md").read_text().splitlines() for d in ("agents", "claude-agents"))
    check("the prover's Claude Code copy is the portable one but for its model line",
          [ln for ln in portable if not ln.startswith("model:")] == [ln for ln in claude if not ln.startswith("model:")]
          and "model: inherit" in portable and "model: sonnet" in claude
          and json.loads((PLUGINS["formal"] / ".claude-plugin/plugin.json").read_text()).get("agents") == ["./claude-agents/prover.md"])
    # an Agent Plugins client reads agents only from its own extension directory of the plugin
    for copy in ("com.github.copilot/agents/prover.agent.md", "dev.openhands/agents/prover.md"):
        check(f"the prover's copy in {copy} is the portable one",
              (PLUGINS["formal"] / copy).is_file() and (PLUGINS["formal"] / copy).read_text().splitlines() == portable)
    # Antigravity reads it through the plugin's agents.json, and gives an agent no tools it does not list
    agy = (PLUGINS["formal"] / "com.google.antigravity/agents/prover.md").read_text().splitlines()
    agy_tools = ["view_file", "write_to_file", "replace_file_content", "grep_search", "find_by_name", "list_dir", "run_command"]
    check("the prover's Antigravity copy is the portable one with its tool list, and agents.json points at it",
          [ln for ln in agy if ln != "tools:" and ln.strip() not in {f"- {t}" for t in agy_tools}] == portable
          and [ln.strip()[2:] for ln in agy if ln.startswith("  - ")] == agy_tools
          and json.loads((PLUGINS["formal"] / "agents.json").read_text()) == {"entries": [{"path": "com.google.antigravity/agents"}]})
    check("the licence is Apache-2.0 in LICENSE, NOTICE, pyproject and CITATION.cff",
          (ROOT / "LICENSE").read_text().lstrip().startswith("Apache License") and "Apache" in (ROOT / "NOTICE").read_text()
          and project.get("license") == "Apache-2.0" and "license: Apache-2.0" in (ROOT / "CITATION.cff").read_text())
    # two plugins hold a skill of one name, so a skill is told by its plugin
    requires = {label(d): re.search(r"^  requires: (.+)$", (d / "SKILL.md").read_text(encoding="utf-8"), re.M) for d in SKILL_DIRS}
    names = {d.name for d in SKILL_DIRS}
    check("every skill's requires names a skill of the repository", all(m.group(1).strip() in names for m in requires.values() if m))
    check("CITATION.cff and the tests workflow exist",
          (ROOT / "CITATION.cff").read_text().startswith("cff-version:") and (ROOT / ".github/workflows/tests.yml").is_file())

    print("subcommands named in the skills")
    FS = PLUGINS["formal"] / "skills"
    def skill_parts(*dirs):
        # a skill's text is its SKILL.md files followed by every references/*.md beside them, sorted
        return [*(d / "SKILL.md" for d in dirs), *(r for d in dirs for r in sorted((d / "references").glob("*.md")))]
    skill_dirs = {"flow": [SKILLS / "flow"], "library": [SKILLS / "library"],
                  "formal": [FS / "handoff", FS / "land", FS / "init", FS / "migrate"], "setup": [SKILLS / "init", SKILLS / "migrate"]}
    skill_text = {name: "".join(p.read_text() for p in skill_parts(*dirs)) for name, dirs in skill_dirs.items()}
    flow_parts = skill_parts(*skill_dirs["flow"])
    asked = ThreadPoolExecutor(max_workers=os.cpu_count() or 1)
    help_of = lambda name, *sub: subprocess.run([sys.executable, str(SCRIPTS[name]), *sub, "--help"], capture_output=True, text=True, cwd=tempfile.gettempdir())
    for name in ("flow", "library", "formal", "setup"):
        r = help_of(name)
        m = re.search(r"\{([a-z,-]+)\}", r.stdout)
        check(f"{name} --help runs with no bindings file and lists its subcommands", r.returncode == 0 and bool(m))
        subs = m.group(1).split(",") if m else []
        for sub, h in zip(subs, asked.map(lambda sub: help_of(name, sub), subs)):
            check(f"{name} {sub} is named in the skill", re.search(r"`(?:%s|scripts/%s\.py)(?: --json)? %s\b" % (name, name, re.escape(sub)), skill_text[name]) is not None)
            flags = sorted(set(re.findall(r"(--[a-z][a-z-]*)", h.stdout)) - {"--help"})
            missing = [f for f in flags if f"`{f}" not in skill_text[name] and f"{f} " not in skill_text[name] and f"{f}`" not in skill_text[name]]
            check(f"{name} {sub} --help runs outside a project and every flag it lists is named in the skill", h.returncode == 0 and not missing, ", ".join(missing))
    refused = lambda r, word: r.returncode == 2 and r.stderr == f"--selftest {word}: not a share K/N with 1 <= K <= N <= 9\n" and not r.stdout
    shared = lambda script, word: subprocess.run([sys.executable, str(script), "--selftest", word], capture_output=True, text=True, timeout=SELFTEST_LIMIT)
    words = ("4/3", "0/3", "10/12", "abc/3", "1/")
    for word, r in zip(words, asked.map(lambda w: shared(SCRIPTS["flow"], w), words)):
        check(f"flow --selftest {word} is refused with a line and no traceback, exit 2", refused(r, word), (r.stdout + r.stderr).strip()[-300:])
    with tempfile.TemporaryDirectory() as tmp:  # a link of another name, in another folder: the refusal is the selftest file's, so it was found
        link = Path(tmp) / "linked"
        link.symlink_to(SCRIPTS["flow"])
        r = shared(link, "4/3")
        check("a script run through a symlink finds the selftest beside the file the link leads to", refused(r, "4/3"), (r.stdout + r.stderr).strip()[-300:])
    with tempfile.TemporaryDirectory() as tmp:  # as in the package the hooks install: the script and no selftest
        ran = lambda run: subprocess.run([sys.executable, str(run[0]), run[1]], capture_output=True, text=True, cwd=tmp)
        for name, path in SCRIPTS.items():
            alone = Path(tmp) / name / path.name
            alone.parent.mkdir()
            shutil.copy(path, alone)
            r, h, was = asked.map(ran, ((alone, "--selftest"), (alone, "--help"), (path, "--help")))
            check(f"{name} copied alone answers --selftest with a line and exit 2, and --help as before",
                  r.returncode == 2 and r.stderr == f"the selftest is not beside this script: {path.stem}_selftest.py\n" and not r.stdout
                  and h.returncode == 0 and h.stdout == was.stdout, (r.stdout + r.stderr + h.stderr).strip()[-300:])
    print("a skill's body and its references")
    for d in SKILL_DIRS:
        if (d / "references").is_dir():
            body = (d / "SKILL.md").read_text(encoding="utf-8")
            refs = sorted((d / "references").glob("*.md"))
            # a skill whose steps moved into a reference file names the other files there
            body += "".join(p.read_text(encoding="utf-8") for p in refs if f"references/{p.name}" in body)
            check(f"every file under {label(d)}/references/ is named in SKILL.md, or in a reference file it names",
                  bool(refs) and all(f"references/{p.name}" in body for p in refs),
                  ", ".join(p.name for p in refs if f"references/{p.name}" not in body))
    flow_headings = {m for p in flow_parts for m in re.findall(r"^#+ (.+?)\s*$", p.read_text(), re.M)}
    named = {(label(d), n) for d in SKILL_DIRS
             for n in re.findall(r"`?\bflow`? skill's (?:part )?\"([^\"]+)\"", (d / "SKILL.md").read_text(encoding="utf-8"))}
    check("every part of the flow skill that a skill names is a heading of SKILL.md or of a reference",
          bool(named) and all(n in flow_headings for _, n in named), ", ".join(f"{d}: {n}" for d, n in sorted(named) if n not in flow_headings))
    print("skill versions")
    for d in SKILL_DIRS:
        fm = (d / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
        plugin_version = json.loads((d.parent.parent / ".claude-plugin/plugin.json").read_text())["version"]
        m = re.search(r'^\s+version: "([^"]+)"', fm, re.M)
        check(f"{label(d)}: metadata.version is the plugin's", bool(m) and m.group(1) == plugin_version)

    print("the shell blocks of docs/research/getting-started.md")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    blocks = [("getting-started", b) for b in re.findall(r"```sh\n(.*?)```", (ROOT / "docs/research/getting-started.md").read_text(encoding="utf-8"), re.S)]
    check("docs/research/getting-started.md has its shell blocks", bool(blocks))
    with tempfile.TemporaryDirectory() as tmp:
        bindir = Path(tmp) / "bin"
        bindir.mkdir()
        for name, path in SCRIPTS.items():
            shim = bindir / name
            shim.write_text(f"#!/bin/sh\nexec '{sys.executable}' '{path}' \"$@\"\n")
            shim.chmod(0o755)
        env = dict(os.environ, PATH=f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}")
        for n, (where, block) in enumerate(blocks, 1):
            # the blocks go on from one another in one directory
            proj = Path(tmp) / where
            proj.mkdir(exist_ok=True)
            r = subprocess.run(["bash", "-e"], input=block, capture_output=True, text=True, cwd=proj, env=env, timeout=120)
            check(f"{where} block {n} runs after the ones before it", r.returncode == 0, (r.stdout + r.stderr).strip()[-300:])

    print("the project card www.livid.work copies at each release")
    card = (ROOT / "docs/project-card.md").read_text(encoding="utf-8")
    head = re.match(r"---\n(.*?)\n---\n(.*)", card, re.S)
    keys = dict(re.findall(r"^(\w+):[ \t]*(.*)$", head.group(1), re.M)) if head else {}
    summary = keys.get("summary", "").strip()
    check("docs/project-card.md opens with a front matter block", bool(head))
    check("the card's title is one line of 120 characters at most", 0 < len(keys.get("title", "").strip()) <= 120)
    check("the card's summary is one plain paragraph of 500 characters at most, quoted where it holds a colon and a space",
          0 < len(summary.strip("\"'")) <= 500 and (": " not in summary or summary[:1] in "\"'"))
    check("the card's summary is 160 characters at most, what a search result shows of it",
          len(summary.strip("\"'")) <= 160, f"docs/project-card.md is {len(summary.strip(chr(34) + chr(39)))}")
    check("the card's tags are a list and its status is active, shipped or archived",
          re.fullmatch(r"\[[^\]]*\]", keys.get("tags", "[]").strip()) is not None and keys.get("status", "active").strip() in ("active", "shipped", "archived"))
    body = head.group(2) if head else ""
    first = re.search(r"^(#+) ", body, re.M)
    check("the card's body has no level-1 heading and starts at level 2",
          not re.search(r"^# ", body, re.M) and (first is None or first.group(1) == "##"))
    check("no link destination of the card holds a parenthesis", not re.search(r"\]\([^)\s]*\([^)]*\)", body))

    print("the page titles a search result shows")
    long_titles = [f"{page} is {len(title)}" for page, title in first_titles() if len(title) > 60]
    check("the first level-1 heading of every tracked Markdown page but the changelog is 60 characters at most", not long_titles, ", ".join(long_titles))

    print("the logo www.livid.work reads from the release tag (docs/assets/logo/)")
    logo_dir = ROOT / "docs/assets/logo"
    check("logo.svg is there: it alone turns the site's logo on", (logo_dir / "logo.svg").is_file())
    for f in sorted(p for p in logo_dir.iterdir() if p.is_file()):
        check(f"{f.name} is under 2 MB (the site ignores a larger file)", f.stat().st_size <= 2 * 1024 * 1024)
    for f in sorted(logo_dir.glob("*.svg")):
        svg = f.read_text(encoding="utf-8")
        check(f"{f.name} is an SVG with a viewBox and nothing active in it (no script, foreignObject, on*= handler or javascript:)",
              re.search(r"<svg\b[^>]*\bviewBox=", svg) is not None
              and not re.search(r"<script|<foreignObject|\bon\w+\s*=|javascript:", svg, re.I))
    if (logo_dir / "og.png").is_file():
        png = (logo_dir / "og.png").read_bytes()
        check("og.png is a 1200x630 PNG", png[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", png[16:24]) == (1200, 630))
    check("no .gitattributes line leaves the logo out of the tag's tarball",
          not (ROOT / ".gitattributes").is_file() or "export-ignore" not in (ROOT / ".gitattributes").read_text(encoding="utf-8"))
    shown = re.findall(r'\bsrc(?:set)?="([^"]+)"', readme)
    check("the README shows docs/assets/logo/logo.svg", "docs/assets/logo/logo.svg" in shown)
    gone = [f for f in shown if not (ROOT / f).is_file()]
    check("every picture the README shows is a file of the repository", not gone, ", ".join(gone))

    print("the pages the website serves as they are (site/, optional)")
    # what is taken, and beside it one planted file at a time, each breaking one rule: a text, a size in bytes, or None for a symbolic link
    taken = {"demo/index.html": '<base href="/demo/"><style>@font-face { src: url("a.woff2") } p { color: red }</style><link rel="stylesheet" href="a.css">'
                                '<link rel="canonical" href="https://example.org/"><script src="a.js"></script><script type="application/ld+json">{}</script>'
                                f'<script src="https://{SITE_HOST}/demo/b.js"></script><a href="https://example.org/">out</a>'
                                '<img src="a.png" srcset="a.png 1x, https://raw.githubusercontent.com/a/b/c/a.png 2x"><img src="https://www.livid.work/a.png">'
                                '<video src="a.mp4" poster="a.png"></video><p style="background: url(a.png)">x</p><form><button>Send</button></form>',
             "demo/a.css": '@import "b.css"; /* url(https://example.org/a.png) */ p { background: url(https://www.livid.work/a.png) }', "demo/docs/_a.txt": "", "demo/robots.txt": "", "indexes.html": "", "docs-demo/a.txt": "", ".well-known/a.txt": ""}
    planted = [*((name, "") for name in ("index.html", "404.html", "docs/a.html", "docs.html", "changelog/a.txt", "changelog.txt", "plugins/a.txt", "plugins.json", "robots.txt",
                                         "llms.txt", "llms-full.txt", "sitemap.xml", "sitemap-0.xml", "favicon.svg", "logo.svg", "og.png", "_headers", "_a/b.txt",
                                         ".a", "demo/.a", ".a/b.txt", ".well-known/.a")),
               ("demo/link", None), ("demo/large.bin", SITE_LIMIT + 1),
               *(("demo/b.html", text) for text in ("<script>a()</script>", '<script type="module">a()</script>', '<p onclick="a()">x</p>', '<a href="javascript:a()">x</a>',
                                                    '<script src="https://example.org/a.js"></script>', '<script src="//example.org/a.js"></script>',
                                                    '<link rel="stylesheet" href="https://example.org/a.css">', '<base href="https://example.org/">',
                                                    '<style>@import url("https://example.org/a.css");</style>',
                                                    '<img src="https://example.org/a.png">', '<img src="data:image/png;base64,AAAA">', '<img src="a.png" srcset="https://example.org/a.png 2x">',
                                                    '<link rel="icon" href="https://example.org/a.png">', '<p style="background: url(https://example.org/a.png)">x</p>',
                                                    '<svg><image href="https://example.org/a.png"/></svg>', '<video poster="https://example.org/a.png"></video>',
                                                    '<video src="https://example.org/a.mp4"></video>', '<audio><source src="https://example.org/a.mp3"></audio>',
                                                    '<iframe src="https://example.org/"></iframe>', '<iframe src="/demo/"></iframe>', '<object data="a.pdf"></object>', '<embed src="a.pdf">',
                                                    '<form action="/demo/"></form>', '<button formaction="https://example.org/">x</button>')),
               ("demo/b.css", "@font-face { font-family: a; src: url(https://example.org/a.woff2) }"), ("demo/b.css", "p { background: url(data:image/png;base64,AAAA) }")]
    missed = []
    for name, what in [(None, None), *planted]:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            for path, text in {**taken, **({name: what} if name else {})}.items():
                (site / path).parent.mkdir(parents=True, exist_ok=True)
                if text is None:
                    (site / path).symlink_to("index.html")
                elif isinstance(text, int):
                    with open(site / path, "wb") as f:
                        f.truncate(text)
                else:
                    (site / path).write_text(text, encoding="utf-8")
            found = site_faults(site)
            if name is None:
                check("the check of site/ takes files that follow the rules", not found, "; ".join(found))
            elif len(found) != 1 or not found[0].startswith(f"{name}: "):
                missed.append(f"{name} ({what!r}): {found}")
    check(f"the check of site/ refuses each of {len(planted)} planted files, for one reason each", not missed, "; ".join(missed))
    if os.path.lexists(ROOT / "site"):
        found = site_faults(ROOT / "site")
        check("every file of site/ follows the rules in docs/development.md, The website", not found, "; ".join(found))
    else:
        print("  -- no site/ in the repository; only the planted files were read")

    print("the documentation is true of the tools")
    with tempfile.TemporaryDirectory() as tmp:
        proj = Path(tmp) / "init"
        proj.mkdir()
        subprocess.run([sys.executable, str(SCRIPTS["flow"]), "init", "--log", "WORKLOG.md"], capture_output=True, text=True, cwd=proj, check=True)
        subprocess.run([sys.executable, str(SCRIPTS["library"]), "init", "--kept", "--scan", "records", "--scan", "WORKLOG.md"], capture_output=True, text=True, cwd=proj, check=True)
        subprocess.run([sys.executable, str(SCRIPTS["formal"]), "init", "--workspace", "lean"], capture_output=True, text=True, cwd=proj, check=True)
        pages = {"docs/research/flow.md": ("flow.toml",), "docs/research/library.md": ("library.toml",), "docs/formal/init.md": ("formal.toml",)}
        for page, names in pages.items():
            shown = re.findall(r"```toml\n(.*?)```", (ROOT / page).read_text(encoding="utf-8"), re.S)
            for i, name in enumerate(names):
                # the release `flow init` writes into [kit] is shown as vX.Y.Z: no page names a version
                written = re.sub(r'(?m)^release = "v\d+\.\d+\.\d+"$', 'release = "vX.Y.Z"', (proj / name).read_text(encoding="utf-8"))
                check(f"{page} shows {name} as init writes it", len(shown) == len(names) and shown[i] == written)
        lite = Path(tmp) / "lite"
        lite.mkdir()
        TASK_BODY = "The lemma is proved in full, and the proof is read through once.\n"
        TASK_SUMMARY = "Prove the lemma that carries the step from A to B, so that the question can be answered by a proof."
        # an idea, a question and a task are minted with their body; the first task's is the text the page's block pipes in
        for argv, body in ((["init", "--log", "WORKLOG.md"], None), (["idea", "A might imply B", "--source", "a talk", "--summary", "s"], "A hunch.\n"),
                           (["question", "Does A imply B?", "--ref", "idea-0001", "--summary", "s"], "A finite counterexample answers it, or a proof.\n"),
                           (["task", "prove the lemma", "--ref", "question-0001", "--tag", "research", "--summary", TASK_SUMMARY], TASK_BODY),
                           (["task", "design the route", "--ref", "question-0001", "--tag", "research", "--summary", "s"], "A route is chosen.\n")):
            subprocess.run([sys.executable, str(SCRIPTS["flow"]), *argv, *(["--body", "-"] if body else [])], capture_output=True, text=True, cwd=lite, check=True, input=body)
        started = (ROOT / "docs/research/getting-started.md").read_text(encoding="utf-8")
        record = re.findall(r"```markdown\n(.*?)```", started, re.S)[0]
        task = next((lite / "records/tasks").glob("task-0001-*.md"))
        today = __import__("datetime").date.today().isoformat()
        check("docs/research/getting-started.md shows the task record as the tool writes it",
              task.name == "task-0001-prove-the-lemma.md" and task.read_text(encoding="utf-8").replace(today, "2026-10-23") == record)
        task.write_text(task.read_text(encoding="utf-8").replace("owner: null\ndrawn: null", f"owner: agent\ndrawn: '{today}'"), encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPTS["flow"]), "check"], capture_output=True, text=True, cwd=lite)
        failed = re.findall(r"```text\n(.*?)```", started.split("### What a failed check looks like", 1)[1], re.S)[0]
        check("docs/research/getting-started.md shows the failed check as the tool reports it",
              r.returncode == 1 and r.stdout.splitlines()[:2] == failed.splitlines()[:2])
    records = (ROOT / "docs/research/flow-cards.md").read_text(encoding="utf-8")
    schema = ast.literal_eval(re.search(r"^SCHEMA = (\{.*?^\})", SCRIPTS["flow"].read_text(encoding="utf-8"), re.S | re.M).group(1))
    for kind, heading in (("idea", "### An idea"), ("question", "### A question"), ("task", "### A task"), ("finding", "### A finding"),
                          ("goal", "### A goal"), ("direction", "### A direction")):
        listed = tuple(re.findall(r"`([a-z_]+)`", records.split(heading + "\n", 1)[1].strip().splitlines()[0]))
        check(f"docs/research/flow-cards.md lists a {kind}'s fields as the flow writes them", listed == tuple(schema[kind]), str(listed))
    cards = (ROOT / "docs/research/library-cards.md").read_text(encoding="utf-8")
    lib_src = SCRIPTS["library"].read_text(encoding="utf-8")
    fields = ast.literal_eval(re.search(r"^FIELDS = (\(.*?\))", lib_src, re.S | re.M).group(1)) + ast.literal_eval(re.search(r"^OPTIONAL = (\(.*?\))", lib_src, re.M).group(1))
    listed = tuple(re.findall(r"`([a-z_]+)`", cards.split("## The fields\n", 1)[1].strip().splitlines()[0]))
    check("docs/research/library-cards.md lists a card's fields as the library writes them", listed == fields, str(listed))
    for name, page in (("flow", "docs/research/flow.md"), ("library", "docs/research/library.md")):
        script = SCRIPTS[name].read_text(encoding="utf-8")
        codes = set(re.findall(r'"code": "([VLD]\d+)"', script)) | set(re.findall(r'bad\((?:n, )?"([VLD]\d+)"', script))
        named = set(re.findall(r"^\| ([VLD]\d+) \|", (ROOT / page).read_text(encoding="utf-8"), re.M))
        check(f"{page} names every code {name} check can report", codes <= named, str(sorted(codes - named)))

    print("the documentation's links")
    for doc in [ROOT / "README.md", ROOT / "CONTRIBUTING.md", ROOT / "SECURITY.md", *sorted((ROOT / "docs").rglob("*.md")), *sorted(ROOT.glob("plugins/*/README.md"))]:
        text = doc.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"^(https?:|mailto:|#)", target):
                continue
            path, _, anchor = target.partition("#")
            resolved = (doc.parent / path).resolve()
            ok = resolved.exists()
            if ok and anchor and resolved.suffix == ".md":
                slugs = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", resolved.read_text(encoding="utf-8"), re.M)}
                ok = anchor in slugs
            check(f"{doc.relative_to(ROOT)} -> {target} resolves", ok)
    check("the README names no version where the tag is the pin", not re.search(r"@v\d|rev: v\d", readme + (ROOT / "docs/install.md").read_text()))

    print("the repository paths the documentation's prose names")
    for doc in [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md")), *sorted(ROOT.glob("plugins/*/README.md"))]:
        text = doc.read_text(encoding="utf-8")
        spans = re.findall(r"`([^`\n]+)`", text)  # a path inside any code span, `python3 plugins/…` included
        for token in sorted({m for s in spans for m in re.findall(r"(?<![\w/.-])((?:plugins|docs|tests|packaging|\.github)/[^\s`]+)", s)}):
            if re.search(r"[<>*{}]", token):
                continue
            check(f"{doc.relative_to(ROOT)} names `{token}`, which exists", (ROOT / token.rstrip(".,;:")).exists())

    print("markdownlint")
    if shutil.which("markdownlint"):
        files = [str(p.relative_to(ROOT)) for p in [ROOT / "README.md", ROOT / "CHANGELOG.md", ROOT / "CONTRIBUTING.md", ROOT / "SECURITY.md", *(ROOT / "docs").rglob("*.md"), *ROOT.glob("plugins/**/*.md")]]
        r = subprocess.run(["markdownlint", "-c", ".markdownlint.jsonc", *files], capture_output=True, text=True, cwd=ROOT)
        check("markdownlint passes on the repository's Markdown with .markdownlint.jsonc", r.returncode == 0, (r.stdout + r.stderr).strip()[-300:])
    else:
        print("  -- markdownlint not on PATH; the Markdown lint did not run")

    print("plugin validator")
    if shutil.which("claude"):
        for target in [ROOT, *PLUGINS.values()]:
            r = subprocess.run(["claude", "plugin", "validate", "--strict", str(target)], capture_output=True, text=True, timeout=120)
            check(f"claude plugin validate --strict {target.relative_to(ROOT) if target != ROOT else 'the marketplace root'}", r.returncode == 0, (r.stdout + r.stderr).strip()[-400:])
    else:
        print("  -- claude not on PATH; the plugin validator did not run")
    print("selftests" if selftests else "selftests skipped (--no-selftests)")
    for (name, *share), ran in selftests.items():
        passed, line, _ = ran.result()
        check(" ".join([name, "--selftest", *share]), passed, line)
    if selftests:  # each share says which sections it ran: together they are all of them, each once
        said = [m for job, ran in selftests.items() if job[0] == "flow" for m in re.findall(r"^flow selftest: ran sections ([\d ]+) of (\d+)$", ran.result()[2], re.M)]
        numbers = sorted(int(n) for sections, _ in said for n in sections.split())
        check("the shares of flow's selftest ran every section once between them",
              len(said) == FLOW_SHARES and numbers == list(range(1, int(said[0][1]) + 1)), str(numbers))
    print(f"tests: {'OK' if not failures else str(len(failures)) + ' FAILED: ' + '; '.join(failures)}")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
