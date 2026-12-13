#!/usr/bin/env python3
"""setup — the probe behind the `research-init` skill: what the project and the machine have, and what
the kit's setup needs that is missing.

  setup probe [--root DIR] [--json]   the report the skill's procedure reads
  setup --selftest

The probe writes nothing and installs nothing; it reports, the agent proposes, the person
decides.  It asks GitHub for the kit's latest release, which the pins are held to, and compares
the pins among themselves where it cannot (offline, or RESEARCH_KIT_OFFLINE set).  Standard
library only.

The report's project items include the tracked files that name a path to one of the kit's scripts, a text search that
proposes nothing, and its upgrade steps include the evidence forms the person was never offered (`[evidence] offered`
in flow.toml); the pins step ends in a restart only where a step before it moves a plugin or the marketplace.
"""
import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_MD = HERE.parent / "SKILL.md"
FLOW = HERE.parent.parent / "flow" / "scripts" / "flow.py"  # the flow skill's script, beside this skill in the plugin
REQUIRED, RECOMMENDED, OPTIONAL = "required", "recommended", "optional"
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".lake", "build", "dist"}
INSTRUCTION_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "AGENTS.md", ".github/copilot-instructions.md", "GEMINI.md")
LOG_NAMES = ("WORKLOG.md", "LOG.md", "worklog.md", "log.md")
# the files the flow's lint reads from a project's root (the list of flow.py, which tests/run.py holds identical), and the one the
# setup proposes where the root holds none: the flow's own rules (`MDLINT_DEFAULT` in flow.py, which tests/run.py holds this equal to),
# so a bare `markdownlint` and an editor agree with the flow's lint
_MDLINT_ROOT_CONFIGS = (".markdownlint.jsonc", ".markdownlint.json", ".markdownlint.yaml", ".markdownlint.yml",
                        ".markdownlint-cli2.jsonc", ".markdownlint-cli2.yaml", ".markdownlint-cli2.cjs", ".markdownlint-cli2.mjs")
MARKDOWNLINT_PROPOSED = ".markdownlint.jsonc"
MARKDOWNLINT_TEXT = r"""// The flow's own markdownlint rules: one sentence to a line, so no line length, and a record's `title:` front matter serves as its heading.
{
  "MD013": false,
  "MD041": { "front_matter_title": "^\\s*title\\s*:" },
  "MD001": { "front_matter_title": "" },
  "MD025": { "front_matter_title": "" }
}
"""


def kit_version():
    """The version in this skill's SKILL.md frontmatter (the plugin's; the release tag is `v` + it)."""
    return skill_version(SKILL_MD)


def layout(here=HERE):
    """How these skills are laid out: a plugin in a git clone of the kit (under the repository's own
    marketplace: a checkout, or a clone an agent loads in place), a plugin (skills/<name> under a plugin with
    its manifest), a flat agent directory (.agents/skills, .claude/skills), or a copy."""
    skills = here.parent.parent
    plugin = skills.parent
    repo = plugin.parent.parent
    if (plugin / ".claude-plugin" / "plugin.json").is_file():
        if (repo / ".git").exists() and (repo / ".claude-plugin" / "marketplace.json").is_file():
            return "clone", str(repo)
        return "plugin", str(plugin)
    if skills.name == "skills":
        return "skills directory", str(skills)
    return "copy", str(here.parent)


def fts5():
    try:
        con = sqlite3.connect(":memory:")
        con.execute("create virtual table t using fts5(x)")
        return True
    except sqlite3.Error:
        return False


def module(name):
    try:
        __import__(name)
        return True
    except ImportError:
        return False


def python_version_line():
    return subprocess.run([sys.executable, "--version"], capture_output=True, text=True).stdout.strip() or sys.version.split()[0]


def environment():
    """The machine: the interpreter and the tools on PATH, and the hook runner found."""
    items = []
    v = sys.version_info
    items.append({"item": "python", "need": REQUIRED, "ok": v >= (3, 11),
                  "detail": f"{sys.executable} is {v.major}.{v.minor}.{v.micro}" + ("" if v >= (3, 11) else "; 3.11 or later is needed")})
    items.append({"item": "git", "need": REQUIRED, "ok": shutil.which("git") is not None, "detail": shutil.which("git") or "not on PATH"})
    hook_runner = next((t for t in ("prek", "pre-commit") if shutil.which(t)), None)
    items.append({"item": "pre-commit runner", "need": REQUIRED, "ok": hook_runner is not None,
                  "detail": shutil.which(hook_runner) if hook_runner else "neither prek nor pre-commit is on PATH; the checks run as hooks through one of them"})
    items.append({"item": "markdownlint", "need": RECOMMENDED, "ok": shutil.which("markdownlint") is not None,
                  "detail": shutil.which("markdownlint") or "not on PATH; a record write that adds a violation is reverted only where it is"})
    items.append({"item": "markdown package", "need": OPTIONAL, "ok": module("markdown"),
                  "detail": "importable" if module("markdown") else "not importable by this interpreter; the dashboard shows bodies as paragraphs without it"})
    items.append({"item": "pdftotext", "need": OPTIONAL, "ok": shutil.which("pdftotext") is not None,
                  "detail": shutil.which("pdftotext") or "not on PATH; needed only for the text of a kept PDF"})
    items.append({"item": "sqlite fts5", "need": OPTIONAL, "ok": fts5(), "detail": "stemmed search" if fts5() else "whole-word search only; this is the interpreter's SQLite build, not installable apart"})
    return items, hook_runner


def walk(root):
    """os.walk over the project's own tree: no tool or hidden directory, and no nested repository — a git
    submodule or a vendored clone, whose `.git` marks it — since its files are another project's."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")
                             and not (Path(dirpath) / d / ".git").exists())
        yield dirpath, dirnames, filenames


def md_files(root):
    for dirpath, dirnames, filenames in walk(root):
        for f in sorted(filenames):
            if f.endswith(".md"):
                yield Path(dirpath) / f


MAKE_ASSIGN = re.compile(r"(?:(?:export|override)[ \t]+)*([A-Za-z_][A-Za-z0-9_.-]*)[ \t]*(::?|\?|\+)?=[ \t]*(.*)$")
MAKE_REF = re.compile(r"\$\$|\$[@<^*?]|\$\(([A-Za-z_][A-Za-z0-9_.-]*)\)|\$\{([A-Za-z_][A-Za-z0-9_.-]*)\}")


def make_variables(make):
    """A Makefile's simple variables, name -> value: an assignment at the margin, `=`, `:=`, `::=`, `?=` (the first one read
    wins) and `+=` (appended after a space), after `export` or `override` where they stand; a line continued by a backslash is joined
    and a comment after the value is dropped."""
    out = {}
    for line in re.sub(r"[ \t]*\\\n[ \t]*", " ", make).split("\n"):
        m = None if line.startswith("\t") else MAKE_ASSIGN.match(line)
        if not m:
            continue
        name, op, value = m.group(1), m.group(2), re.split(r"(?<!\\)#", m.group(3))[0].strip()
        if op == "?":
            out.setdefault(name, value)
        elif op == "+":
            out[name] = f"{out[name]} {value}".strip() if name in out else value
        else:
            out[name] = value
    return out


def expand_make(line, variables):
    """`line` with each reference `$(NAME)` or `${NAME}` to a variable the Makefile assigns replaced by its value, the values
    expanded in turn up to five levels; `$$` and an automatic variable (`$@`, `$<`, `$^`, `$*`, `$?`) are no reference, and a
    name the file does not assign is left as written."""
    for _ in range(5):
        new = MAKE_REF.sub(lambda m: variables.get(m.group(1) or m.group(2), m.group(0)) if m.group(1) or m.group(2) else m.group(0), line)
        if new == line:
            break
        line = new
    return line


def rules(make):
    """A Makefile's rules, target -> (prerequisites, recipe lines): a rule may name several targets and carry
    an inline recipe after `;`; a recipe line is tab-indented, a commented one is dropped, and a conditional
    at the margin does not end the recipe; an assignment is no rule, and the simple variables are expanded in the rest."""
    out, cur = {}, []
    variables = make_variables(make)
    for line in re.sub(r"[ \t]*\\\n[ \t]*", " ", make).split("\n"):
        if line.startswith("\t"):
            if not line.strip().startswith("#"):
                cur.append(expand_make(line.strip(), variables))
        elif re.match(r"(?:ifn?eq|ifn?def|else|endif)\b", line):
            continue
        elif MAKE_ASSIGN.match(line):
            cur = []
        elif line.strip() and not line.startswith("#"):
            m = re.match(r"([^:=#\t][^:=#]*?)\s*::?(?!=)\s*([^;#]*)(?:;(.*))?$", expand_make(line, variables))
            cur = []
            if m:
                cur = [m.group(3).strip()] if m.group(3) and m.group(3).strip() else []
                for t in m.group(1).split():
                    out[t] = (m.group(2).split(), cur)
    return out


def runs_hooks(make, target="check"):
    """Whether a Makefile's target runs the hooks, in its recipe or in a prerequisite's, one level down."""
    rs = rules(make)
    hooks = lambda t: any(re.search(r"\b(?:prek|pre-commit) run\b", l) for l in rs.get(t, ([], []))[1])
    return target in rs and (hooks(target) or any(hooks(t) for t in rs[target][0]))


def unexpanded_reference(make, target="check"):
    """The first reference, as written, that a recipe line of the target or of a prerequisite still holds after the variables are
    expanded (`$(NAME)` of a name the file does not assign), or None."""
    rs = rules(make)
    for t in [target, *rs.get(target, ([], []))[0]]:
        for line in rs.get(t, ([], []))[1]:
            for m in MAKE_REF.finditer(line):
                if m.group(1) or m.group(2):
                    return m.group(0)
    return None


HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
# the heading of the section holding the records rules: the data and how the project works with it; a trailing
# parenthesis such as "(author, 2026-09-14)" is allowed.  `Research records` is what earlier setups wrote.
SECTION = "Records and method"
LEGACY_SECTION = "Research records"


def headings(text):
    """A Markdown file's ATX headings outside its code fences, as (line index, level, text)."""
    out, fence = [], None
    for i, l in enumerate(text.split("\n")):
        m = re.match(r"^ {0,3}(`{3,}|~{3,})", l)
        if m:
            if fence is None:
                fence = m.group(1)
            elif m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        h = HEADING.match(l) if fence is None else None
        if h:
            out.append((i, len(h.group(1)), h.group(2).strip()))
    return out


def heading_is(words, name):
    """Whether a heading's text is `name`, a trailing parenthesis allowed."""
    return re.fullmatch(re.escape(name) + r"(?:\s*\(.*\))?", words.strip()) is not None


def instructions_parts(root, files):
    """Where the instructions files hold the records rules and the reviews part, read from their headings, exactly:
    a dict of lists of places.  `sections` are headings whose text is `Records and method` (a trailing parenthesis
    allowed), at any level; `legacy` those whose text is `Research records`, what earlier setups wrote; `reviews` the
    `Reviews` headings standing in the part of one of them (to the next heading of its level or above), with the
    heading above; `stray` the `Reviews` headings standing in none.  A project keeping the rules under another heading
    is read by the agent, not here."""
    out = {"sections": [], "legacy": [], "reviews": [], "stray": []}
    for f in files:
        try:
            text = (Path(root) / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines, hs = text.split("\n"), headings(text)
        spans = [(i, next((j for j, l2, _ in hs[k + 1:] if l2 <= lvl), len(lines)), lvl, words) for k, (i, lvl, words) in enumerate(hs)]
        place = lambda i, lvl, words: {"file": f, "line": i + 1, "heading": f"{'#' * lvl} {words}"}
        named = [s for s in spans if heading_is(s[3], SECTION)]
        legacy = [s for s in spans if heading_is(s[3], LEGACY_SECTION)]
        out["sections"] += [place(i, lvl, words) for i, _, lvl, words in named]
        out["legacy"] += [place(i, lvl, words) for i, _, lvl, words in legacy]
        for i, _, lvl, words in (s for s in spans if heading_is(s[3], "Reviews")):
            above = next((f"{'#' * l2} {w2}" for i2, e2, l2, w2 in reversed(spans) if i2 < i < e2 and l2 < lvl), None)
            inside = any(a < i < b for a, b, *_ in named + legacy)
            out["reviews" if inside else "stray"].append({**place(i, lvl, words), "under": above})
    return out


def reference_dirs(root):
    """The directories holding documents with a References section, each with its files' names."""
    refs = {}
    for f in md_files(root):
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if re.search(r"^## References\s*$", text, re.M):
            refs.setdefault(f.parent.relative_to(root).as_posix(), []).append(f.name)
    return refs


# the forms the flow ships (`SHIPPED_FORMS` of flow.py, which a selftest holds this equal to)
SHIPPED_FORMS = ("formal", "statistical", "peer-reviewed", "stated", "reference")
STMT_WORDS = ("Theorem", "Proposition", "Lemma", "Corollary", "Definition", "Remark", "Fact", "Conjecture", "Example")  # the flow's default `[evidence] statement_words`; a selftest holds them equal


def flow_toml(root):
    """The project's flow.toml as a dict; empty where it is absent or unreadable."""
    try:
        return tomllib.loads((root / "flow.toml").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return {}


def statement_files(root, bound):
    """The Markdown files of the tree holding a numbered statement, a line opening with one of `[evidence] statement_words` (the
    flow's own when unbound) and a number, after optional `#` or `**` marks, outside code fences: the documents that may be compiled
    from findings.  The records directory is not one."""
    ev = bound.get("evidence", {}).get("statement_words")
    words = [w for w in ev if isinstance(w, str) and w] if isinstance(ev, list) else list(STMT_WORDS)
    if not words:
        return []
    rec = bound.get("paths", {}).get("records", "records") if isinstance(bound.get("paths"), dict) else "records"
    stmt = re.compile(r"^ {0,3}(?:#{1,6}[ \t]+)?(?:\*\*)?(?:%s) ?\d+(?:\.\d+)*\b" % "|".join(map(re.escape, words)))
    out = []
    for f in md_files(root):
        rel = f.relative_to(root).as_posix()
        if isinstance(rec, str) and (rel == rec or rel.startswith(rec.rstrip("/") + "/")):
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        fence = False
        for line in text.split("\n"):
            if re.match(r"^ {0,3}(```|~~~)", line):
                fence = not fence
            elif not fence and stmt.match(line):
                out.append(rel)
                break
    return out


def documents_item(root):
    """The project item `documents compiled from findings`: information only, never a required item.  `[documents] globs`
    bound, it says what they name; unbound, where the tree holds Markdown files with numbered statements, it says `[documents]` is
    unset and the setup's question (step 2) asks whether they are compiled from the project's findings."""
    bound = flow_toml(root)
    docs = bound.get("documents")
    globs = [g for g in docs.get("globs", []) if isinstance(g, str)] if isinstance(docs, dict) and isinstance(docs.get("globs"), list) else []
    if globs:
        return {"item": "documents compiled from findings", "need": "present", "ok": True,
                "detail": f"[documents] globs binds {', '.join(globs)}; `flow parts` lists the parts a label names"}
    files = statement_files(root, bound)
    if files:
        shown = ", ".join(files[:5]) + (f" and {len(files) - 5} more" if len(files) > 5 else "")
        return {"item": "documents compiled from findings", "need": "found", "ok": True,
                "detail": f"[documents] is unset in flow.toml and {len(files)} Markdown file(s) hold numbered statements ({shown}); information only: "
                          "the setup asks whether they are compiled from the project's findings, and on yes writes `[documents] globs` and `must`"}
    return {"item": "documents compiled from findings", "need": "none", "ok": True,
            "detail": "none: no Markdown file with a numbered statement, and [documents] is unset; set when a project compiles documents from its findings"}


def instructions_items(root, found, refs):
    """The two project items read from what the instructions file holds, not from its existence alone."""
    parts = instructions_parts(root, found)
    sections, legacy, reviews, stray = parts["sections"], parts["legacy"], parts["reviews"], parts["stray"]
    place = lambda x: f"`{x['heading']}` in {x['file']}:{x['line']}"
    if sections:
        sec = "; ".join(place(s) for s in sections)
        if legacy:
            sec += f"; and the earlier `{LEGACY_SECTION}` at {', '.join(place(x) for x in legacy)}, which holds the records rules twice"
    elif legacy:
        sec = (f"{'; '.join(place(x) for x in legacy)}, the name earlier setups wrote; the section is `## {SECTION}`, "
               "and the setup's step 5 renames it on the person's word")
    elif found:
        sec = (f"no `## {SECTION}` heading in {', '.join(found)}; a project keeping the records rules under a heading of its own "
               "has the agent find it by reading the file, and the setup's step 5 proposes once, on the person's word, to rename or move it into place; "
               "otherwise step 5 writes the section")
    else:
        sec = "no instructions file; the setup's step 5 writes the section into a new one"
    why = ("; it matters here, the project having documents with a References section, which the review skills hold to what the part says"
           if refs else "; it is formed once the project has documents with a References section")
    if reviews:
        rev = "; ".join(place(r) + (f", under `{r['under']}`" if r["under"] else "") for r in reviews)
    else:
        rev = (f"no `Reviews` heading inside the records section of {', '.join(found)}" if found else "no instructions file") + why
        if stray:
            rev += f"; one stands outside it, {'; '.join(place(r) for r in stray)}, which the setup's step 5 moves inside on the person's word"
    return parts, [{"item": "instructions section", "need": "present" if sections or legacy else "absent", "ok": True, "detail": sec},
                   {"item": "reviews part", "need": "present" if reviews else "absent", "ok": True, "detail": rev}]


WRAPPER_PATH = re.compile(r"skills/(?:flow|library|dashboard|land)/scripts/(?:flow|library|dashboard|formal)\.py")


def wrapper_lines(root, files):
    """The lines of the instructions files and of the root Makefile's recipes that run the kit's scripts through something
    other than the skill's own path, as (file, line number, text): a line holding a match of KIT_ENTRY (the pins' helper) that is
    neither the script by a path under `skills/<skill>/scripts/` outside a plugin cache (`.agents/skills/…`, `.claude/skills/…`,
    `${CLAUDE_PLUGIN_ROOT}/skills/…`) nor, in an instructions file, the notation `flow check` itself, a bare command at the
    start of a code span.  An instructions file is read by its code spans and fenced lines, a Makefile by its recipe lines."""
    out = []
    def wraps(cmd, notation):
        m = KIT_ENTRY.search(cmd)
        if not m or WRAPPER_PATH.search(cmd) and "plugins/cache" not in cmd:
            return False
        bare = not cmd[:m.start()].strip("$ ") and not re.match(r"\w+\.py", cmd[m.start():])  # `flow check` itself
        return not (notation and bare)
    for name in files:
        try:
            lines = (Path(root) / name).read_text(encoding="utf-8", errors="replace").split("\n")
        except OSError:
            continue
        fence = False
        for n, line in enumerate(lines, 1):
            if re.match(r"^ {0,3}(```|~~~)", line):
                fence = not fence
                continue
            if any(wraps(c, True) for c in ([line] if fence else re.findall(r"`([^`]+)`", line))):
                out.append((name, n, line.strip()))
    try:
        make = (Path(root) / "Makefile").read_text(encoding="utf-8", errors="replace").split("\n")
    except OSError:
        make = []
    for n, line in enumerate(make, 1):
        if line.startswith("\t") and not line.strip().startswith("#") and wraps(line.strip().lstrip("@-+ "), False):
            out.append(("Makefile", n, line.strip()))
    return out


def wrappers_item(root, files):
    """The project item `wrappers over the kit's scripts`: information, never a required item.  Where the instructions
    files or the root Makefile run the kit's scripts through something other than the skill's own path, it lists each file and
    line; the instructions' own sentence says what stands instead."""
    found = wrapper_lines(root, files)
    if not found:
        return {"item": "wrappers over the kit's scripts", "need": "none", "ok": True,
                "detail": f"none: no line of {', '.join(list(files) + ['Makefile'])} runs the kit's scripts through something other than the skill's own path"}
    shown = ", ".join(f"{f}:{n}" for f, n, _ in found[:8]) + (f" and {len(found) - 8} more" if len(found) > 8 else "")
    return {"item": "wrappers over the kit's scripts", "need": "found", "ok": True,
            "detail": f"{len(found)} line(s) run the kit's scripts through something other than the skill's own path: {shown}; information only: "
                      "a session loads the skill and runs its script by the path the skill gives, which changes with each release, "
                      "so no file of the project names it and the project keeps no wrapper or make target over it"}


KIT_SCRIPT_PATH = re.compile(r"scripts/(?:flow|library|dashboard|formal|setup)\.py")
TRACKED_SUFFIXES = (".sh", ".bash", ".py", ".mk")
TRACKED_NAMES = ("Makefile", "makefile", "GNUmakefile")


def tracked_hits(root):
    """Where the tracked files of the project name a path to one of the kit's scripts, as ([(path, line number)], None), or
    (None, why) where git could not be asked.  The files are those `git ls-files` gives whose name ends in `.sh`, `.bash`, `.py` or
    `.mk` or is a Makefile's, and those with no extension whose first line is a `#!` line; a hit is a line holding `scripts/` and
    the name of a script of the kit.  A text search: a path built from parts is not seen."""
    try:
        r = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, "git could not be run" if isinstance(e, OSError) else "git did not answer in time"
    if r.returncode != 0:
        return None, "the root is no git work tree"
    hits = []
    for raw in r.stdout.split(b"\0"):
        if not raw:
            continue
        name = os.fsdecode(raw)
        path = Path(root) / name
        base = path.name
        try:
            if not path.is_file():
                continue
            if not (base.endswith(TRACKED_SUFFIXES) or base in TRACKED_NAMES):
                if os.path.splitext(base)[1]:
                    continue
                with path.open("rb") as fh:
                    if fh.read(2) != b"#!":
                        continue
            data = path.read_bytes()
        except OSError:
            continue
        for n, line in enumerate(data.decode("utf-8", errors="replace").split("\n"), 1):
            if KIT_SCRIPT_PATH.search(line):
                hits.append((name, n))
    return hits, None


def tracked_item(root):
    """The project item `tracked files naming the kit's scripts`: information, never a required item; it proposes nothing."""
    hits, why = tracked_hits(root)
    name = "tracked files naming the kit's scripts"
    if hits is None:
        return {"item": name, "need": "none", "ok": True, "detail": f"not looked: {why}, so the tracked files are unknown"}
    if not hits:
        return {"item": name, "need": "none", "ok": True,
                "detail": "none: no line of a tracked shell, make, Python or `#!` file names `scripts/` and a script of the kit"}
    return {"item": name, "need": "found", "ok": True,
            "detail": f"{len(hits)} line(s) of tracked files name a path to a script of the kit: {', '.join(f'{f}:{n}' for f, n in hits)}; information only, "
                      "a text search that sees no path built from parts: a session runs a script by the path its skill gives, which changes with each release, "
                      "so a project file that names one is read by the agent and left to the person"}


def project(root):
    """The project: its repository, its bindings files, its instructions, its documents, a prover."""
    items = []
    git_root = None
    for cand in (root, *root.parents):
        if (cand / ".git").exists():
            git_root = cand
            break
    items.append({"item": "git repository", "need": REQUIRED, "ok": git_root is not None,
                  "detail": f"root {git_root}" + ("" if git_root == root else f"; the project root {root} is inside it") if git_root else "none above the root; the records are tracked and the checks are commit hooks"})
    if git_root is not None:  # the freeze's commit is pushed to a remote, or it has no copy beyond this clone
        try:
            r = subprocess.run(["git", "remote"], cwd=root, capture_output=True, text=True, timeout=30)
            remotes = r.stdout.split() if r.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            remotes = None
        if remotes is not None:
            items.append({"item": "git remote", "need": RECOMMENDED, "ok": bool(remotes),
                          "detail": ", ".join(remotes) if remotes else "none: a freeze's push has nowhere to go, and this clone is the only copy"})
    for name, tool in (("flow.toml", "flow"), ("library.toml", "library"), ("formal.toml", "formal")):
        present = (root / name).is_file()
        items.append({"item": name, "need": "present" if present else "absent", "ok": True,
                      "detail": f"{tool} is set up; `{tool} init` would refuse without --force" if present else f"not written yet; `{tool} init` writes it"})
    found = [f for f in INSTRUCTION_FILES if (root / f).is_file()]
    items.append({"item": "instructions file", "need": "present" if found else "absent", "ok": True,
                  "detail": ", ".join(found) if found else "none of " + ", ".join(INSTRUCTION_FILES) + "; the paragraphs `init` prints go into a new one"})
    refs = reference_dirs(root)
    parts, part_items = instructions_items(root, found, refs)
    items += part_items
    logs = [f for f in LOG_NAMES if (root / f).is_file()]
    items.append({"item": "log", "need": "present" if logs else "absent", "ok": True,
                  "detail": f"{logs[0]} exists and would be bound as the log" if logs else "none of " + ", ".join(LOG_NAMES[:2]) + "; `flow init --log WORKLOG.md` starts one"})
    globs = [f"{d}/*.md" if d != "." else "*.md" for d in sorted(refs)]
    items.append({"item": "documents with a References section", "need": "found" if refs else "none", "ok": True,
                  "detail": "; ".join(f"{g} ({len(refs[d])} file(s))" for g, d in zip(globs, sorted(refs))) if refs else "none; `library init --documents` binds them when they exist"})
    items.append(documents_item(root))
    lake = []
    for dirpath, dirnames, filenames in walk(root):
        if Path(dirpath).relative_to(root).parts.__len__() > 2:
            dirnames[:] = []
        if "lakefile.toml" in filenames or "lakefile.lean" in filenames:
            lake.append(Path(dirpath).relative_to(root).as_posix())
    items.append({"item": "Lean workspace", "need": "found" if lake else "none", "ok": True,
                  "detail": ", ".join(lake) + "; the formal plugin's init sets the prover side up" if lake else "no lakefile under the root; the formal plugin is needed only where the project accepts formal evidence"})
    pc = root / ".pre-commit-config.yaml"
    if pc.is_file():
        try:
            text = pc.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        # read by its lines, comments dropped: a repo naming the kit (or a checkout's path whose hooks are the kit's),
        # or local hooks running the kit's scripts, which carry no rev and which the pins step proposes to replace
        kind = hooks_kind(text)
        items.append({"item": ".pre-commit-config.yaml", "need": "present", "ok": True,
                      "detail": "names research-kit already" if kind == "kit" else
                      "its hooks are local (`repo: local`) and run the kit's scripts, so they carry no `rev`; the upgrade's pins step proposes replacing them with the kit's hooks pinned by `rev`" if kind == "local" else
                      "exists without the kit's hooks; the block is added to it"})
    else:
        items.append({"item": ".pre-commit-config.yaml", "need": "absent", "ok": True, "detail": "not written yet; the init writes it with the kit's hooks"})
    try:  # the file flow.toml binds (`[paths] markdownlint_config`) is read first: the flow's lint reads it, wherever it lies
        bound = tomllib.loads((root / "flow.toml").read_text(encoding="utf-8")).get("paths", {}).get("markdownlint_config")
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError, AttributeError):
        bound = None
    bound = bound if isinstance(bound, str) and bound and (root / bound).is_file() else None
    mdl = [bound] if bound else [f for f in _MDLINT_ROOT_CONFIGS if (root / f).is_file()]
    items.append({"item": "markdownlint config", "need": "present" if mdl else "absent", "ok": True,
                  "detail": f"{mdl[0]}, which the flow's lint reads in place of its built-in rules{', bound in flow.toml' if bound else ''}; the setup leaves it as it is" if mdl else
                  f"none of {', '.join(_MDLINT_ROOT_CONFIGS)}; a bare `markdownlint` or an editor reports line length on the one-sentence lines, "
                  f"so the setup proposes {MARKDOWNLINT_PROPOSED} holding the flow's own rules"})
    mk = root / "Makefile"
    try:
        make = mk.read_text(encoding="utf-8", errors="replace") if mk.is_file() else None
    except OSError:
        make = None
    runs = make is not None and runs_hooks(make)
    could = "a `check` target can run the checks through the hooks (`prek run --all-files` or `pre-commit run --all-files`)"
    unseen = make is not None and not runs and unexpanded_reference(make)
    items.append({"item": "Makefile", "need": "present" if make is not None else "absent", "ok": True,
                  "detail": "its `check` target runs the hooks" if runs else
                  f"its `check` target holds a variable the probe does not expand (`{unseen}`), so it could not tell whether the target runs the hooks; {could}" if unseen else
                  f"found no `check` target running the hooks; {could}" if make is not None else f"none; {could}"})
    items.append(wrappers_item(root, found))
    items.append(tracked_item(root))
    items.append(kit_pins(root, kit_version()))
    return items, {"globs": globs, "logs": logs, "instructions": found, "lake": lake, "git_root": str(git_root) if git_root else None,
                   "instructions_parts": parts}


def file_proposals(proj):
    """What the setup proposes to write where the project lacks it, from the project's items: for now the markdownlint
    configuration, with the file's text; written on the person's word, as every proposal."""
    out = []
    for it in proj:
        if it["item"] == "markdownlint config" and it["need"] == "absent":
            out.append({"item": it["item"], "need": "proposed", "commands": [f"write {MARKDOWNLINT_PROPOSED} at the root:"] + ["  " + l for l in MARKDOWNLINT_TEXT.splitlines()],
                        "file": {"path": MARKDOWNLINT_PROPOSED, "text": MARKDOWNLINT_TEXT}})
    return out


def text_command_proposal(root):
    """A proposal where the project's library.toml binds a text command carrying `-layout`, which renders two columns
    side by side: the flag is to go.  The file is not rewritten by the probe or by a check; this lists it."""
    try:
        cmd = tomllib.loads((root / "library.toml").read_text(encoding="utf-8")).get("copy", {}).get("text_command", ())
    except (OSError, ValueError):
        return []
    parts = cmd.split() if isinstance(cmd, str) else cmd if isinstance(cmd, list) else []
    if "-layout" not in parts:
        return []
    return [{"item": "library.toml text_command", "need": "proposed",
             "commands": ["drop `-layout` from `[copy] text_command` (the kit's default is now `pdftotext {file} -`), run `library check`,",
                          "and re-quote an extract that anchored only in the layout rendering"]}]


LINES = {
    "pre-commit runner": "prek (https://prek.j178.dev/) or pre-commit (https://pre-commit.com/), either one, installed as its page says for this system",
    "markdownlint": "markdownlint-cli (https://github.com/igorshubovych/markdownlint-cli), which needs Node, installed as its page says",
    "pdftotext": "pdftotext, a part of Poppler (https://poppler.freedesktop.org/), from this system's packages",
    "python": "Python 3.11 or later (https://www.python.org/downloads/)",
    "git": "git (https://git-scm.com/downloads)",
}


def proposals(env, hook_runner):
    """What to install for each missing item: one line naming the tool by its own page, under `commands`; the person picks the way."""
    out = []
    for it in env:
        if it["ok"]:
            continue
        if it["item"] == "markdown package":
            line = f"the Python package `markdown` (https://pypi.org/project/Markdown/), for the interpreter the kit runs under, {sys.executable}"
        elif it["item"] in LINES:
            line = LINES[it["item"]]
        else:
            continue
        out.append({"item": it["item"], "need": it["need"], "commands": [line]})
    return out


# --- the pins: duplicated byte-identical in research's setup.py and formal's formal.py (tests/run.py holds
# them so) -------------------------------------------------------------------------------------------------

KIT_REPO = "lividgreen/research-kit"
KIT_LATEST = "https://api.github.com/repos/lividgreen/research-kit/releases/latest"
KIT_FOLLOW = "latest"  # the branch the release workflow moves to each release tag, which a marketplace follows


def skill_version(skill_md):
    """The `metadata.version` of a SKILL.md's frontmatter: its plugin's version, whose release tag is `v` + it."""
    try:
        fm = Path(skill_md).read_text(encoding="utf-8").split("---")[1]
    except (OSError, IndexError):
        return None
    m = re.search(r'^\s+version: "([^"]+)"', fm, re.M)
    return m.group(1) if m else None


def hooks_pin(text):
    """The kit's entry of a .pre-commit-config.yaml: its repo and its rev, read from the list item that names
    research-kit wherever its keys stand and with comments allowed; a rev frozen to a commit by
    `autoupdate --freeze` is read as the tag its `# frozen:` comment names.  (None, None) where none names it."""
    lines = text.split("\n")
    indent = lambda l: len(l) - len(l.lstrip())
    for i, l in enumerate(lines):
        m = re.match(r"\s*(?:-\s+)?repo:\s*['\"]?([^\s'\"#]+)", l)
        if not m or "research-kit" not in m.group(1):
            continue
        s = i  # the item's dash: on this line, or the nearest above it less indented than the key
        while s > 0 and not (re.match(r"\s*-\s", lines[s]) and (s == i or indent(lines[s]) < indent(l))):
            s -= 1
        d, e = indent(lines[s]), s + 1
        while e < len(lines) and not (lines[e].strip() and not lines[e].lstrip().startswith("#") and indent(lines[e]) <= d):
            e += 1
        for item in lines[s:e]:
            r = re.match(r"\s*(?:-\s+)?rev:\s*['\"]?([^\s'\"#]+)['\"]?\s*(?:#\s*frozen:\s*(\S+))?", item)
            if r:
                return m.group(1), r.group(2) or r.group(1)
        return m.group(1), None
    return None, None


KIT_ENTRY = re.compile(r"\b(?:flow|library|dashboard|formal)\.py\b|\b(?:flow|library|formal)\s+(?:check|cite|anchors|register|index|doctor)\b")


def hook_repos(text):
    """The `repo:` items of a .pre-commit-config.yaml, read from its lines with the comments dropped: a list of
    (the repo's name, the item's lines), each item bounded as hooks_pin bounds it."""
    lines = [re.sub(r"(?:^|\s)#.*$", "", l).rstrip() for l in text.split("\n")]
    indent = lambda l: len(l) - len(l.lstrip())
    out = []
    for i, l in enumerate(lines):
        m = re.match(r"\s*(?:-\s+)?repo:\s*['\"]?([^\s'\"]+)", l)
        if not m:
            continue
        s = i
        while s > 0 and not (re.match(r"\s*-\s", lines[s]) and (s == i or indent(lines[s]) < indent(l))):
            s -= 1
        d, e = indent(lines[s]), s + 1
        while e < len(lines) and not (lines[e].strip() and indent(lines[e]) <= d):
            e += 1
        out.append((m.group(1), lines[s:e]))
    return out


def local_kit_hooks(text):
    """The hooks of the `repo: local` items of a .pre-commit-config.yaml whose `entry` runs the kit's scripts (`flow.py`,
    `library.py`, `dashboard.py` or `formal.py`, or `flow`, `library` or `formal` with a subcommand), each by its `id`
    or, where it has none, its entry, in the file's order."""
    out = []
    indent = lambda l: len(l) - len(l.lstrip())
    for repo, item in hook_repos(text):
        if repo != "local":
            continue
        after = next((n + 1 for n, l in enumerate(item) if re.match(r"\s*hooks:\s*$", l)), len(item))
        firsts = [n for n in range(after, len(item)) if re.match(r"\s*-\s", item[n])]
        starts = [n for n in firsts if indent(item[n]) == indent(item[firsts[0]])] + [len(item)] if firsts else []
        for a, b in zip(starts, starts[1:]):
            entry = next((m.group(1).strip() for m in (re.match(r"\s*(?:-\s+)?entry:\s*(.*)", x) for x in item[a:b]) if m), "")
            if KIT_ENTRY.search(entry):
                out.append(next((m.group(1) for m in (re.match(r"\s*(?:-\s+)?id:\s*['\"]?([^\s'\"]+)", x) for x in item[a:b]) if m), entry))
    return out


def hooks_kind(text):
    """How a .pre-commit-config.yaml's hooks reach the kit, read from its lines with the comments dropped: "kit"
    where a hook repo names research-kit, or any other repo but `local` carries the kit's hook ids (a checkout's
    path); "local" where a `repo: local` hook's `entry` runs the kit's scripts (`local_kit_hooks`), so the installed
    plugin's version runs and no hook carries a `rev`; None where neither."""
    for repo, item in hook_repos(text):
        if repo != "local" and ("research-kit" in repo or any(re.match(r"\s*(?:-\s+)?id:\s*['\"]?(?:flow|library|formal)-(?:check|cite|anchors|register)\b", x) for x in item)):
            return "kit"
    return "local" if local_kit_hooks(text) else None


def install_record():
    """Claude Code's install record, `~/.claude/plugins/installed_plugins.json`; `CLAUDE_CONFIG_DIR` moves `~/.claude`."""
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "plugins" / "installed_plugins.json"


def kit_installed(root, record, main=None):
    """The plugins of the research-kit marketplace Claude Code installed for the project, name -> entry (its
    `version`, `scope` and `installPath`), from the install record (`plugins` -> name -> entries): the entry of
    scope local, else project, whose `projectPath` is the root or, where the root is in a linked work tree, `main`,
    its counterpart in the main work tree (the root's own entry first), else the user one.  None where the record
    is absent or unreadable."""
    try:
        raw = json.loads(Path(record).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    plugins = raw.get("plugins") if isinstance(raw, dict) else None
    if not isinstance(plugins, dict):
        return None
    roots, out = [Path(root).resolve()] + ([Path(main).resolve()] if main else []), {}
    for name, entries in sorted(plugins.items()):
        if not name.endswith("@research-kit"):
            continue
        entries = [e for e in (entries if isinstance(entries, list) else [entries]) if isinstance(e, dict)]
        for scope in ("local", "project", "user"):
            hit = [e for e in entries if e.get("scope") == scope
                   and (scope == "user" or bool(e.get("projectPath")) and Path(str(e["projectPath"])).resolve() in roots)]
            hit.sort(key=lambda e: scope != "user" and roots.index(Path(str(e["projectPath"])).resolve()))
            if hit:
                out[name] = hit[0]
                break
    return out


def kit_tag(tag):
    """A release tag as a tuple to order by (`v0.4.3` -> (0, 4, 3)); None for anything else, a commit or a branch."""
    m = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", str(tag or ""))
    return tuple(int(g) for g in m.groups()) if m else None


def kit_changelog(tag):
    """The kit's changelog at a release tag, where the Upgrading paragraphs of that release stand as released; at
    `main`, which carries the Unreleased section, only where `tag` is no release tag."""
    return f"https://raw.githubusercontent.com/lividgreen/research-kit/{tag if kit_tag(tag) else 'main'}/CHANGELOG.md"


def kit_latest():
    """The tag of the kit's latest release, asked of GitHub's API (`tag_name`, 5 s, and once more at 10 s after a
    timeout): (tag, None), or (None, why) where it could not be read — offline, a refusal, an answer naming no release
    tag, or `RESEARCH_KIT_OFFLINE` set, which skips the request (the kit's tests set it)."""
    if os.environ.get("RESEARCH_KIT_OFFLINE", "") not in ("", "0"):
        return None, "RESEARCH_KIT_OFFLINE is set"
    req = urllib.request.Request(KIT_LATEST, headers={"Accept": "application/vnd.github+json", "User-Agent": "research-kit-probe"})
    for timeout in (5, 10):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                tag = json.loads(r.read().decode("utf-8")).get("tag_name")
            break
        except Exception as e:  # no network, a timeout, an HTTP refusal (a rate limit), an answer that is no JSON object
            why = e.reason if type(e) is urllib.error.URLError else e
            if isinstance(why, TimeoutError) and timeout == 5:  # a slow answer is asked once more, with longer to come
                continue
            return None, str(why) or type(e).__name__
    return (tag, None) if kit_tag(tag) else (None, f"the latest release names no release tag ({tag!r})")


def kit_dirty(root):
    """The pin files, `.claude/settings.json` and `.pre-commit-config.yaml`, that differ from the commit, by `git status
    --porcelain`: (paths, None), the paths from the root; or (None, why) where git is not on PATH, and (None, None)
    where the root is in no work tree, which holds no commit to differ from."""
    if not shutil.which("git"):
        return None, "git is not on PATH"
    files = (".claude/settings.json", ".pre-commit-config.yaml")
    try:
        prefix = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-prefix"], capture_output=True, text=True, timeout=30)
        st = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--", *files], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, str(e)
    if prefix.returncode or st.returncode:
        return None, None
    pre = prefix.stdout.strip()
    paths = [l[3:].split(" -> ")[-1].strip('"') for l in st.stdout.splitlines() if len(l) > 3]
    return sorted({q[len(pre):] if q.startswith(pre) else q for q in paths}), None


def kit_main_tree(root):
    """The root's counterpart in the main work tree where the root is in a linked work tree of a git repository, the
    path of the main work tree (the first `worktree` line of `git worktree list --porcelain`) joined with the root's
    path under its own top level, read from git alone; None where git is not on PATH, the root is in no work tree or
    in the main one, the main one is a bare repository's, or git fails or does not answer in 30 s."""
    if not shutil.which("git"):
        return None
    try:
        top = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=30)
        trees = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    first = trees.stdout.split("\n\n")[0].splitlines()
    if top.returncode or trees.returncode or not top.stdout.strip() or not first or not first[0].startswith("worktree ") or "bare" in first[1:]:
        return None
    main, top = Path(first[0][len("worktree "):]).resolve(), Path(top.stdout.strip()).resolve()
    try:
        under = Path(root).resolve().relative_to(top)
    except ValueError:
        return None
    return None if main == top else main / under


RESTART = "restart the session, then read the pins again"


def kit_pins(root, version, record=None, latest=None, dirty=None, main_tree=None):
    """The places a project pins the kit — the hooks' `rev`, the Claude Code marketplace's `ref` in the project's
    settings, the version of each plugin of the marketplace Claude Code installed for the project (`record`, the
    install record, defaults to Claude Code's) — beside the version of the plugin this script runs from (None for
    a script outside the kit), held to the kit's latest release (`latest`, a callable answering (tag, why),
    defaults to `kit_latest`), or, where that could not be read, to the newest of them: whether every pin is at
    that tag and, where one is not, the steps that move every pin to it and the releases whose upgrading
    paragraphs lie between.  A marketplace at `ref` KIT_FOLLOW follows the releases and is no pin to compare; one
    at a tag, or at no ref (the default branch), is off, its step the move to KIT_FOLLOW.  A pin file with uncommitted
    changes is named (`dirty`, a callable answering as `kit_dirty`, defaults to it), since a clone reads its committed
    pin.  A root in a linked work tree reads the install of its counterpart in the main work tree as its own (`main_tree`,
    a callable answering as `kit_main_tree`, defaults to it), the entry's clause saying so.  It writes nothing."""
    root = Path(root).resolve()
    record = Path(record) if record else install_record()
    newest, unread = (latest or kit_latest)()
    said, tags = [f"the latest release is {newest}" if newest else
                  f"the latest release could not be read ({unread}), so the pins are compared among themselves"], {}
    try:
        pc = (root / ".pre-commit-config.yaml").read_text(encoding="utf-8", errors="replace")
    except OSError:
        pc = ""
    repo, rev = hooks_pin(pc)
    if repo and not re.match(r"(?:https?|ssh|git)://|[\w.-]+@", repo):
        said.append(f"the hooks run from the local repository {repo}, whose rev is not compared")
    elif rev:
        said.append(f"the hooks pin rev {rev}")
        tags["the hooks' rev"] = rev
    if not repo:
        said.append("no hook pins the kit by `rev`" + ("; the hooks are local (`repo: local`) and run the kit's scripts, which no `rev` pins"
                                                      if hooks_kind(pc) == "local" else ""))
    try:
        st = json.loads((root / ".claude" / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = None
    st = st if isinstance(st, dict) else {}
    markets = st.get("extraKnownMarketplaces") if isinstance(st.get("extraKnownMarketplaces"), dict) else {}
    src = markets["research-kit"].get("source") if isinstance(markets.get("research-kit"), dict) else None
    unpinned = stuck = following = False
    if isinstance(src, dict):
        ref = src.get("ref") or (str(src.get("url") or "").partition("#")[2] or None)
        if src.get("source") in ("directory", "file"):
            said.append(f"the marketplace in .claude/settings.json is a local {src['source']}, which no ref pins")
        elif ref == KIT_FOLLOW:
            said.append(f"the marketplace in .claude/settings.json follows ref {KIT_FOLLOW}, which each release moves to its tag")
            following = True
        elif ref:
            said.append(f"the marketplace in .claude/settings.json pins ref {ref}, which stops there where `{KIT_FOLLOW}` follows each release")
            tags["the marketplace's ref"] = str(ref)
            stuck = True
        else:
            said.append(f"the marketplace in .claude/settings.json pins no ref and follows the default branch, unreleased commits included, where `{KIT_FOLLOW}` follows the releases")
            unpinned = True
    if not repo and not isinstance(src, dict):
        said.append("nothing in the project pins the kit yet")
    changed, why = (dirty or kit_dirty)(root)
    said += [f"{f} differs from the commit (modified or untracked): a clone reads its committed pin" for f in changed or ()]
    if why:
        said.append(f"whether the pin files differ from the commit is unread ({why})")
    enabled = st.get("enabledPlugins") if isinstance(st.get("enabledPlugins"), dict) else {}
    main = (main_tree or kit_main_tree)(root)
    inst, me, runs_installed = kit_installed(root, record, main), Path(__file__).resolve(), False
    if inst is None:
        said.append(f"Claude Code's install record {record} is absent or unreadable, so no installed plugin is compared (another agent, or no install)")
    else:
        for name, e in inst.items():
            mine = bool(e.get("installPath")) and me.is_relative_to(Path(str(e["installPath"])).resolve())
            runs_installed = runs_installed or mine
            via = main and e.get("scope") != "user" and Path(str(e.get("projectPath"))).resolve() != root
            said.append(f"{name} is installed at v{e.get('version')} ({e.get('scope')} scope"
                        + (f", read for the main work tree {main}, of which this root is a linked one" if via else "") + ")"
                        + (", which this runs from" if mine else ""))
            tags[name] = f"v{e.get('version')}"
        if not inst:
            said.append(f"no plugin of research-kit is installed for this project in {record}")
    missing = sorted(n for n, on in enabled.items() if on is True and n.endswith("@research-kit") and inst is not None and n not in inst)
    said += [f"{n} is enabled in .claude/settings.json and not installed for this project" for n in missing]
    if version and not runs_installed:
        said.insert(1, f"the plugin this runs from is v{version}")
        tags["the plugin this runs from"] = f"v{version}"
    ordered = all(kit_tag(t) for t in tags.values())
    target = newest or ((max(tags.values(), key=kit_tag) if ordered else tags.get("the hooks' rev") or next(iter(tags.values()))) if tags else None)
    T = target or "<tag>"
    local = [] if repo else local_kit_hooks(pc)
    off = [w for w, t in tags.items() if t != T] + (["the marketplace's ref"] if unpinned or stuck and tags["the marketplace's ref"] == T else []) \
        + [f"{n} (not installed)" for n in missing] + (["the hooks' `rev` (unset: the hooks are local)"] if local else [])
    steps, releases = [], None
    if off:
        if unpinned or stuck:
            steps.append(f"edit the `ref` of `extraKnownMarketplaces.research-kit` to {KIT_FOLLOW} in .claude/settings.json, "
                         "and in ~/.claude/settings.json where the user's settings declare the marketplace too")
        lag = [n for n in (inst or {}) if tags.get(n) != T]
        if steps or (lag or missing) and not following:
            steps.append(f"claude plugin marketplace add '{KIT_REPO}#{KIT_FOLLOW}' --scope project")
        elif lag or missing:
            steps.append("claude plugin marketplace update research-kit")
        steps += [f"claude plugin update {n} --scope {inst[n].get('scope') or 'project'}" for n in lag]
        steps += [f"claude plugin install {n} --scope project" for n in missing]
        moves = bool(steps)  # a plugin or the marketplace moves: the session is to restart
        if tags.get("the hooks' rev", T) != T:
            steps.append(f"set the hooks' `rev` to {T} in .pre-commit-config.yaml (`prek autoupdate` or `pre-commit autoupdate` does it)")
        if local:
            steps.append(f"replace the local hooks {', '.join(f'`{h}`' for h in local)} in .pre-commit-config.yaml with the kit's, pinned by `rev`: "
                         f"`repo: https://github.com/{KIT_REPO}`, `rev: {T}`, the kit's hooks (`flow-check`, `library-check`, `formal-check`, "
                         "`formal-cite`, `formal-anchors`, `formal-register`, as the project has them)")
        if tags.get("the plugin this runs from", T) != T:
            steps.append(f"move the plugin this runs from to {T}: its agent's marketplace pin, or by hand for a clone or a copy")
            moves = True
        steps.append(RESTART if moves else "read the pins again")
        oldest = min((t for t in tags.values() if kit_tag(t)), key=kit_tag, default=None)
        if oldest and kit_tag(T) and kit_tag(oldest) < kit_tag(T):
            releases = f"read the Upgrading paragraph of each release after {oldest} up to {T}, in {kit_changelog(T)}"
    named = off[0] if len(off) == 1 else ", ".join(off[:-1]) + " and " + off[-1] if off else ""
    which = ", the latest release" if newest else ", the newest of them" if ordered and len(tags) > 1 else ""
    detail = "; ".join(said) + (f" — {named} {'differ' if len(off) > 1 else 'differs'} from {T}{which}: move every pin to it" if off else "")
    return {"item": "pins at one tag", "need": "recommended", "ok": not off, "detail": detail, "target": target,
            "latest": newest, "latest_unread": unread, "commands": steps, "releases": releases}


def kit_setup(root, version):
    """The release the project's setup was last brought to, `[kit] release` in its flow.toml, against the release
    `version` (the plugin this runs from, the installed one): an upgrade step, `ok` where they are one; `pending` where
    the marker is behind, its commands the releases whose upgrading paragraphs to read and the setup's verify step (step 7),
    which writes the marker once the steps before it are taken, or where it is ahead, the project brought further on another machine, its commands the
    moves of this plugin; `none` where flow.toml or its line is absent (written before v0.7.0), the pins' oldest tag
    standing in; `not run` where this script's release is unknown.  `release` is the marker read, or None."""
    step = lambda state, detail, commands=(), release=None: {"item": "setup", "state": state, "detail": detail, "commands": list(commands), "release": release}
    try:
        kit = tomllib.loads((Path(root) / "flow.toml").read_text(encoding="utf-8")).get("kit", {})
    except OSError:
        return step("none", "no flow.toml, so no `[kit] release`; the research plugin's `flow init` writes it")
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        return step("not run", f"flow.toml does not parse ({e}), so `[kit] release` is unread")
    marker = kit.get("release") if isinstance(kit, dict) else None
    me = f"v{version}" if version else None
    if marker is None:
        return step("none", "flow.toml has no `[kit] release` (written before v0.7.0), so the releases to read are counted from the oldest pin; "
                    "`flow doctor` names the line, and the setup's verify step writes it")
    if not kit_tag(marker):
        return step("pending", f"`[kit] release` reads {marker!r}, which is no release tag",
                    [f"write `[kit] release = \"{me or 'vX.Y.Z'}\"` in flow.toml once the setup's steps up to it are taken"])
    if not me:
        return step("not run", f"the setup was last brought to {marker}; this script's release is unknown, so it is not compared", release=marker)
    if kit_tag(marker) == kit_tag(me):
        return step("ok", f"the setup was last brought to {marker}, the installed release", release=marker)
    if kit_tag(marker) < kit_tag(me):
        return step("pending", f"the setup was last brought to {marker}; the installed release is {me}",
                    [f"read the Upgrading paragraph of each release after {marker} up to {me}, in {kit_changelog(me)}",
                     f"step 7 of the setup, the verify step, writes `[kit] release = \"{me}\"` once the steps before it are taken"], marker)
    return step("pending", f"the project was brought to {marker} on another machine or checkout, and this plugin is {me}, behind it: "
                "the flow's scripts refuse to write until it moves",
                ["claude plugin marketplace update research-kit", "claude plugin update research@research-kit --scope project",
                 "restart the session", "for remote hooks, `prek autoupdate` (or `pre-commit autoupdate`)"], marker)


def flow_answer(flow, root, *argv):
    """The flow script's `--json` answer to a command that writes nothing, or (None, why) where it gave none:
    a refusal (a flow.toml it cannot read), a crash, no answer in time."""
    try:
        r = subprocess.run([sys.executable, str(flow), "--json", "--root", str(root), *argv], capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, str(e)
    try:
        out = json.loads(r.stdout)
    except ValueError:  # a crash: the exception's line, above the script's own "could not run"
        said = [l for l in (r.stderr or r.stdout).strip().splitlines() if l.strip() and "could not run" not in l]
        return None, said[-1].strip() if said else f"exit {r.returncode}"
    refused = [str(p.get("msg")) for p in out.get("problems") or [] if p.get("code") == "REFUSED"]
    return (None, "; ".join(refused)) if refused else (out, None)


def instructions_step(found, refs, parts, set_up):
    """The upgrade step for the instructions file: pending while the section of the records rules is not under its
    name (`Records and method`; earlier setups wrote `Research records`, and a project may keep it under a heading of
    its own, which the setup's step 5 moves into place on the person's word) in a project already set up, and while the
    reviews part is absent from it or stands outside it where documents exist."""
    sections, legacy, reviews, stray = parts["sections"], parts["legacy"], parts["reviews"], parts["stray"]
    asks, cmds = [], []
    if legacy:
        asks.append(f"the section is still named `{LEGACY_SECTION}`, which is `{SECTION}` now")
        cmds.append(f"step 5 of the setup: rename `## {LEGACY_SECTION}` to `## {SECTION}`")
    elif not sections and set_up:
        asks.append(f"no `## {SECTION}` heading in {', '.join(found)}" if found else "no instructions file")
        cmds.append(f"step 5 of the setup: find the section holding the records rules by reading the file and rename or move it to `## {SECTION}`, or write it")
    if refs and not reviews:
        asks.append("the project has documents with a References section and " +
                    (f"no `### Reviews` part inside the section of {', '.join(found)}" if found else "no instructions file"))
        cmds.append("step 5 of the setup: the `### Reviews` part formed with the person" +
                    (f", or the one standing at {stray[0]['file']}:{stray[0]['line']} moved inside the section" if stray else ""))
    if asks:
        return {"item": "instructions", "state": "pending", "detail": "; ".join(asks), "commands": cmds}
    if reviews:
        return {"item": "instructions", "state": "ok", "detail": f"the reviews part stands in {reviews[0]['file']}:{reviews[0]['line']}", "commands": []}
    return {"item": "instructions", "state": "none", "detail": "no document with a References section, so no reviews part is asked yet", "commands": []}


def known_forms(ev):
    """(the forms the flow knows, the project's `forms`) read from an `[evidence]` table as `known_forms` of flow.py reads them: the
    five shipped, each key of `[evidence.resolvers]`, each of `[evidence] forms`."""
    res = ev.get("resolvers") if isinstance(ev.get("resolvers"), dict) else {}
    forms = ev.get("forms", SHIPPED_FORMS)
    forms = [forms] if isinstance(forms, str) else [f for f in forms if isinstance(f, str)] if isinstance(forms, list) else list(SHIPPED_FORMS)
    return list(dict.fromkeys([*SHIPPED_FORMS, *(f for f in res if isinstance(f, str)), *forms])), forms


def offered_by_hand(root):
    """Why `flow doctor --fix` cannot write `[evidence] offered` in the project's flow.toml, or None where it can: the conditions of
    `offered_plan` in flow.py, read from the file's text the same way: line ends that are mixed, the key over several lines or no list,
    no `[evidence]` table, no `forms` line in it to write the key after."""
    try:
        raw = (Path(root) / "flow.toml").read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    mixed = "\r\n" in raw and raw.count("\n") != raw.count("\r\n")
    text = raw if mixed else raw.replace("\r\n", "\n")
    ls = text.split("\n")
    start = next((n for n, l in enumerate(ls) if re.match(r"^\[evidence\]\s*(#.*)?$", l)), None)
    if start is None:
        return "flow.toml has no `[evidence]` table"
    end = next((n for n in range(start + 1, len(ls)) if re.match(r"^\[", ls[n])), len(ls))
    key = next((n for n in range(start + 1, end) if re.match(r"^#?\s*offered\s*=", ls[n])), None)
    if mixed:
        return "the file's line ends are mixed"
    if key is not None:
        if not re.match(r"^(offered\s*=\s*\[)(.*?)(\][ \t]*(?:#.*)?)$", ls[key]) or ls[key].startswith("#"):
            return "`offered` is written over several lines or is no list"
        return None
    fk = next((n for n in range(start + 1, end) if re.match(r"^forms\s*=", ls[n])), None)
    if fk is None:
        return "no `forms` line stands in `[evidence]` to write it after"
    last = fk
    while last < end:
        try:
            tomllib.loads("\n".join(ls[fk:last + 1]))
            return None
        except tomllib.TOMLDecodeError:
            last += 1
    return "the `forms` line cannot be placed"


def forms_step(root):
    """The upgrade step for the evidence forms: pending where a form the flow knows, the shipped ones, each bound under
    `[evidence.resolvers]` and each of `[evidence] forms` (as `known_forms` of flow.py has them), is not in `[evidence] offered` of flow.toml, the forms put to the person, or where the key is absent
    (a project set up before it was written).  The line names the missing forms in two groups, those in `forms`, which the person
    accepted and `flow doctor --fix` adds, and those in neither list, which are put to the person and recorded by `flow forms --offered`
    (by hand where the doctor cannot write the key).  `none` where there is no flow.toml, a first setup, which puts every form."""
    step = lambda state, detail, commands=(): {"item": "forms", "state": state, "detail": detail, "commands": list(commands)}
    try:
        flow_toml = (Path(root) / "flow.toml").read_text(encoding="utf-8")
        ev = tomllib.loads(flow_toml).get("evidence", {})
    except OSError:
        return step("none", "no flow.toml, a first setup: every form is put to the person, and `[evidence] offered` is written with them")
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        return step("not run", f"flow.toml does not parse ({e}), so `[evidence] offered` is unread")
    ev = ev if isinstance(ev, dict) else {}
    known, forms = known_forms(ev)
    offered = ev.get("offered")
    by_hand = offered_by_hand(root)  # where the doctor cannot write the key, the commands say what to add and name no doctor
    if not isinstance(offered, list):
        if re.search(r"^\s*#\s*offered\s*=", flow_toml, re.M):
            return step("ok", "`[evidence] offered` is commented out in flow.toml, a decline the doctor leaves: nothing is written")
        if "offered" in ev:  # a key that is no list: the doctor leaves it, and a second `offered` would not parse
            return step("pending", f"`[evidence] offered` in flow.toml is no list: it is to be a list of every form known now ({', '.join(known)}), and nothing is asked",
                        [f"replace the `offered` line of flow.toml by hand with `offered = [{', '.join(json.dumps(f) for f in known)}]` ({by_hand}), and ask nothing"])
        return step("pending", "flow.toml has no `[evidence] offered`, a project set up before it was written: the person was asked at v0.14.0, so it is written with "
                    f"every form known now ({', '.join(known)}) and nothing is asked",
                    [f"add `offered = [{', '.join(json.dumps(f) for f in known)}]` {'under `[evidence]`' if 'no `[evidence]`' not in by_hand else 'in a new `[evidence]` table'} of flow.toml "
                     f"by hand ({by_hand}), and ask nothing"] if by_hand else
                    ["run `flow doctor --fix`, which writes `[evidence] offered` with every form the flow knows "
                     f"({', '.join(known)}), and ask nothing"])
    accepted = [f for f in known if f in forms and f not in offered]
    never = [f for f in known if f not in forms and f not in offered]
    if not accepted and not never:
        return step("ok", f"every form the flow knows ({', '.join(known)}) is in `[evidence] offered`")
    plural = lambda fs, one, many: one if len(fs) == 1 else many
    detail = [f"{', '.join(accepted)} {plural(accepted, 'is', 'are')} in `[evidence] forms` and not in `[evidence] offered`, so the person accepted "
              f"{plural(accepted, 'it', 'them')}" if accepted else "",
              f"{', '.join(never)} {plural(never, 'is', 'are')} known to the flow, in neither list, so the person was never offered "
              f"{plural(never, 'it', 'them')}" if never else ""]
    commands = []
    if accepted:
        commands.append(f"add {', '.join(accepted)} to the `offered` line of flow.toml by hand ({by_hand}), and ask nothing" if by_hand else
                        f"run `flow doctor --fix`, which adds {', '.join(accepted)} to `[evidence] offered`, and ask nothing")
    if never:
        ask = f"put {', '.join(never)} alone to the person, in one question"
        commands.append(f"{ask}, and add {plural(never, 'it', 'them')} to the `offered` line of flow.toml by hand ({by_hand}) whatever the answer" if by_hand else
                        f"{ask}, then run `flow forms {' '.join('--offered ' + f for f in never)}` whatever the answer")
    return step("pending", "; ".join(d for d in detail if d), commands)


def beyond(installed, target):
    """Where `[kit] release` is read, the pins' reading of the upgrading paragraphs: those of each release after the
    installed one up to the pins' target, the setup step naming the ones from the marker up to the installed; none
    where the target is not past the installed release."""
    if kit_tag(installed) and kit_tag(target) and kit_tag(target) > kit_tag(installed):
        return [f"read the Upgrading paragraph of each release after {installed} up to {target}, in {kit_changelog(target)}"]
    return []


def upgrade(root, pins, flow=FLOW, facts=None):
    """The upgrade steps the probe can see, each with its command, in the order an upgrade takes them: the pins
    off one tag; the release the setup was last brought to (`[kit] release`), with the releases after it whose
    upgrading paragraphs to read, or, where flow.toml has no such line, the pins' releases between; the records and
    bindings an older model wrote, which the flow skill's `flow doctor` beside this skill names; a stale index, which
    `flow index --check` names; the evidence forms the person was never offered (`[evidence] offered`); the instructions file's section and
    reviews part, where it lacks its name or the part and documents exist.  The two
    flow commands write nothing; a step is `pending`, `ok`, `none` (nothing to bring) or `not run` (it could not be
    checked)."""
    latest = ", the latest release" if pins["latest"] else ""
    unread = "" if pins["latest"] else "; the latest release could not be read, so this is the newest the pins name"
    setup = kit_setup(root, kit_version())
    releases = [pins["releases"]] if pins["releases"] else []
    if setup["release"] is not None:  # the marker read: the setup step names the releases up to the installed one, this those beyond it
        releases = beyond(f"v{kit_version()}" if kit_version() else None, pins["target"])
    steps = [{"item": "pins", "state": "ok" if pins["ok"] else "pending",
              "detail": f"at one tag, {pins['target']}{latest or unread}" if pins["ok"] and pins["target"] else "nothing pins the kit yet" if pins["ok"] else
              f"every pin moves to {pins['target'] or '<tag>'}{latest}, in the order of the steps below",
              "commands": releases + pins["commands"]},
             {k: v for k, v in setup.items() if k != "release"}]
    if facts is None:
        found = [f for f in INSTRUCTION_FILES if (root / f).is_file()]
        facts = {"instructions": found, "globs": sorted(reference_dirs(root)), "instructions_parts": instructions_parts(root, found)}
    last = instructions_step(facts["instructions"], facts["globs"], facts["instructions_parts"], (root / "flow.toml").is_file())
    forms = forms_step(root)
    if not (root / "flow.toml").is_file():
        return steps + [{"item": "records", "state": "none", "detail": "no flow.toml; `flow init` writes the current model", "commands": []}, forms, last]
    if not Path(flow).is_file():
        why = f"the flow skill's script is not beside this skill ({flow}), so the records' model could not be checked"
        return steps + [{"item": "records", "state": "not run", "detail": why, "commands": ["flow doctor", "flow index --check"]}, forms, last]
    doc, why = flow_answer(flow, root, "doctor")
    mech = []
    if doc is None:
        steps.append({"item": "records", "state": "not run", "detail": f"`flow doctor` gave no answer: {why}", "commands": ["flow doctor"]})
    else:
        mech, hand, notes = doc.get("mechanical") or [], doc.get("problems") or [], doc.get("notes") or []
        by = ", ".join(f"{n} {c}" for c, n in sorted((doc.get("summary") or {}).items(), key=lambda x: (-x[1], x[0])))
        noted = f", and {len(notes)} optional key(s) the current init writes, noted" if notes else ""
        steps.append({"item": "records", "state": "pending" if mech or hand else "ok",
                      "detail": (f"`flow doctor` names {len(mech)} mechanical edit(s)" + (f" ({by})" if by else "") + f" and {len(hand)} thing(s) for the hand"
                                 if mech or hand else "`flow doctor` finds nothing an older model wrote") + noted,
                      "commands": ([f"flow doctor --fix   # writes the {len(mech)} mechanical edit(s) in place and refreshes the index"] if mech else [])
                      + ([f"flow doctor   # lists the {len(hand)} thing(s) for the hand, each settled from its line"] if hand else [])})
    idx, why = flow_answer(flow, root, "index", "--check")
    if idx is None:
        steps.append({"item": "index", "state": "not run", "detail": f"`flow index --check` gave no answer: {why}", "commands": ["flow index --check"]})
    else:
        stale = bool(idx.get("stale"))
        steps.append({"item": "index", "state": "pending" if stale else "ok",
                      "detail": "stale: it is not what this release renders" + ("; `flow doctor --fix` refreshes it" if mech else "") if stale else "fresh",
                      "commands": ["flow index"] if stale else []})
    return steps + [forms, last]


FORMAL_LINE = ("formal.toml stands here, so the formal plugin is set up: run `formal probe`, "
               "and /formal:formal-init only where that probe proposes something")


def formal_pointer(root):
    """The one line the upgrade section ends with where `formal.toml` stands at the root, else None: this setup
    reads none of the formal plugin's files, and its own skill names the Lean step."""
    return FORMAL_LINE if (root / "formal.toml").is_file() else None


def probe(root, flow=FLOW):
    env, hook_runner = environment()
    proj, facts = project(root)
    version = kit_version()
    kind, where = layout()
    pins = next(it for it in proj if it["item"] == "pins at one tag")
    return {"root": str(root), "environment": env, "project": proj, "facts": facts,
            "kit": {"version": version, "tag": f"v{version}" if version else None, "layout": kind, "path": where},
            "proposals": proposals(env, hook_runner) + file_proposals(proj) + text_command_proposal(root),
            "upgrade": {"flow": str(flow), "steps": upgrade(root, pins, flow, facts), "formal": formal_pointer(root)}}


def mark(it):
    """The status column: MISSING for a needed item the machine or the project lacks (PENDING, the upgrade section's word, for
    `pins at one tag`, which is not ok only where the pins differ), `--` for one that is
    not there and is not needed (an init writes it, or the project has none), ok otherwise."""
    return ("PENDING" if it["item"] == "pins at one tag" else "MISSING") if not it["ok"] else "--     " if it["need"] in ("absent", "none") else "ok     "


UPGRADE_MARK = {"pending": "PENDING", "ok": "ok     ", "none": "--     ", "not run": "NOT RUN"}


def render(rep):
    lines = [f"setup probe at {rep['root']}", "", "environment (required, recommended, optional)"]
    for it in rep["environment"]:
        lines.append(f"  {mark(it)}  {it['item']} [{it['need']}]: {it['detail']}")
    lines += ["", "project"]
    for it in rep["project"]:
        lines.append(f"  {mark(it)}  {it['item']} [{it['need']}]: {it['detail']}")
    k = rep["kit"]
    where = f"laid out as a plugin in a git clone of the kit at {k['path']}" if k["layout"] == "clone" else f"laid out as a {k['layout']} at {k['path']}"
    lines += ["", f"kit: version {k['version'] or 'UNKNOWN'} (release tag {k['tag'] or '<tag>'}), {where}"]
    lines += ["", "proposals (nothing is installed by this probe)"]
    if not rep["proposals"]:
        lines.append("  nothing is missing")
    for p in rep["proposals"]:
        lines.append(f"  {p['item']} [{p['need']}]:")
        for c in p["commands"]:
            lines.append(f"    {c}")
    up = rep["upgrade"]
    lines += ["", f"upgrade (the steps a move to another release still asks, in their order; `flow` is {up['flow']}, "
              "whose `doctor` and `index --check` the probe ran, which write nothing)"]
    for s in up["steps"]:
        lines.append(f"  {UPGRADE_MARK[s['state']]}  {s['item']}: {s['detail']}")
        for c in s["commands"]:
            lines.append(f"    {c}")
    if up.get("formal"):
        lines.append(f"  {up['formal']}")
    missing_req = [it["item"] for it in rep["environment"] + rep["project"] if not it["ok"] and it["need"] == REQUIRED]
    pending = [s["item"] for s in up["steps"] if s["state"] == "pending"]
    lines += ["", "setup probe: " + (f"{len(missing_req)} required item(s) missing: {', '.join(missing_req)}" if missing_req else "every required item is present")
              + f"; {len(rep['proposals'])} proposal(s); " + (f"{len(pending)} upgrade step(s) pending: {', '.join(pending)}" if pending else "no upgrade step pending")
              + "; the probe read the root, PATH" + (" and GitHub's latest release" if any(it.get("latest") for it in rep["project"]) else "") + " and wrote nothing"]
    return "\n".join(lines)


def kit_settings(p, ref, enabled=("research@research-kit",)):
    """A project's .claude/settings.json with the kit's marketplace at `ref` and the plugins enabled."""
    (p / ".claude").mkdir(parents=True, exist_ok=True)
    (p / ".claude" / "settings.json").write_text(json.dumps({
        "extraKnownMarketplaces": {"research-kit": {"source": {"source": "github", "repo": KIT_REPO, "ref": ref}}},
        "enabledPlugins": {n: True for n in enabled}}), encoding="utf-8")


def kit_hooks(p, rev):
    (p / ".pre-commit-config.yaml").write_text(f"repos:\n- repo: https://github.com/lividgreen/research-kit\n  rev: {rev}\n  hooks:\n  - id: flow-check\n", encoding="utf-8")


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
           and "the hooks' rev and the marketplace's ref differ" in r["detail"] and f"after v0.0.1 up to v{v}" in str(r["releases"]), str(r["commands"]))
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
    if not FLOW.is_file():
        print(f"  --  the upgrade's flow steps not tested: no flow skill beside this one ({FLOW})")
        return
    flow = lambda *a: subprocess.run([sys.executable, str(FLOW), *a], capture_output=True, text=True, cwd=u)
    flow("init", "--log", "WORKLOG.md")
    (tmp / "chore.md").write_text("Do the chore, and say it is done.\n", encoding="utf-8")  # a task is minted with its body; the file is outside the tree it mints into
    flow("task", "a chore", "--summary", "A chore of the project's own.", "--body", str(tmp / "chore.md"), "--tag", "upkeep")
    s = steps()
    expect("a tree the flow wrote has no upgrade step pending", s["records"]["state"] == "ok" and s["index"]["state"] == "ok", str(s))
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
           "`formal probe`" in FORMAL_LINE and "only where that probe proposes something" in FORMAL_LINE and FORMAL_LINE.count("/formal:formal-init") == 1)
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
           and r["commands"][1].startswith("put reference alone to the person, in one question") and "/research:research-init" not in " ".join(r["commands"]), str(r))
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
    expect("a marker behind names the paragraphs to read after it, then the setup whose verify step moves it",
           s["state"] == "pending" and s["commands"][0] == f"read the Upgrading paragraph of each release after v0.0.1 up to v{v}, in {kit_changelog(f'v{v}')}"
           and s["commands"][1] == f"step 7 of the setup, the verify step, writes `[kit] release = \"v{v}\"` once the steps before it are taken", str(s))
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
           and any("prek autoupdate" in c for c in s["commands"]), str(s))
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


def selftest():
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
        here = kit / "plugins" / "research" / "skills" / "research-init" / "scripts"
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
        mkfile = lambda text: (bare / "Makefile").write_text(text, encoding="utf-8")
        hooked = lambda: next(it for it in project(bare)[0] if it["item"] == "Makefile")["detail"] == "its `check` target runs the hooks"
        for text in ("lint check:\n\tprek run --all-files\n", "check: hooks\nhooks:\n\tpre-commit run --all-files\n",
                     "check: ; prek run --all-files\n", "check:\nifeq ($(CI),1)\n\tprek run --all-files\nendif\n"):
            mkfile(text)
            expect(f"a check target running the hooks is read: {text.splitlines()[0]!r}", hooked())
        mkfile("check:\n\t# prek run --all-files\n\techo nothing\n")
        expect("a commented recipe line does not run the hooks", not hooked())
        mkfile("all:\n\techo\n")
        expect("a Makefile with no check target is told so, with the target proposed",
               "found no `check` target" in next(it for it in project(bare)[0] if it["item"] == "Makefile")["detail"])
        mkfile("check: lint\n\t@echo checking\n\tprek run --all-files\n")
        expect("a Makefile whose check target runs the hooks is read as one",
               next(it for it in project(bare)[0] if it["item"] == "Makefile")["detail"] == "its `check` target runs the hooks")
        for text in ("HOOK = prek run --all-files\n\n.PHONY: check\ncheck:\n\t@$(HOOK) flow-check\n",
                     "HOOK = prek run --all-files\ncheck:\n\t${HOOK}\n",
                     "A := prek\nB ::= $(A) run\nHOOK = $(B) --all-files\ncheck:\n\t$(HOOK)\n",
                     "RUN = prek\nRUN += run\nRUN += --all-files\ncheck:\n\t$(RUN)\n",
                     "HOOK = pre-commit run --all-files\nHOOK ?= echo nothing\ncheck:\n\t$(HOOK)\n",
                     "HOOK ?= prek run --all-files\nHOOK ?= echo nothing\ncheck: lint\nlint:\n\t$(HOOK)\n"):
            mkfile(text)
            expect(f"a check target running the hooks through a variable is read as running them: {text.splitlines()[0]!r}", hooked())
        for text in ("export HOOK = prek run --all-files\ncheck:\n\t$(HOOK)\n", "override HOOK := pre-commit run --all-files\ncheck:\n\t$(HOOK)\n",
                     "HOOK = prek \\\n  run --all-files\ncheck:\n\t$(HOOK)\n", "check:\n\tprek \\\n\trun --all-files\n"):
            mkfile(text)
            expect(f"an assignment after `export` or `override`, and a line continued by a backslash, are read: {text.splitlines()[0]!r}", hooked())
        mkfile("HOOK = echo nothing\nHOOK ?= prek run --all-files\ncheck:\n\t$(HOOK)\n")
        expect("a ?= after an assignment does not replace it", not hooked())
        mkfile("check:\n\t$(UNKNOWN) flow-check\n")
        d = next(it for it in project(bare)[0] if it["item"] == "Makefile")["detail"]
        expect("a recipe holding a variable the file does not assign is read the third way, naming it",
               d.startswith("its `check` target holds a variable the probe does not expand (`$(UNKNOWN)`), so it could not tell whether the target runs the hooks; a `check` target can run")
               and not hooked(), d)
        mkfile("A = $(A) x\ncheck:\n\t$(A) flow-check\n")
        expect("a variable that refers to itself is expanded five levels and no more, and read the third way", "does not expand (`$(A)`)" in
               next(it for it in project(bare)[0] if it["item"] == "Makefile")["detail"] and not hooked())
        mkfile("check:\n\techo $@ $$HOME\n")
        d = next(it for it in project(bare)[0] if it["item"] == "Makefile")["detail"]
        expect("an automatic variable and `$$` are no reference: a recipe with them and no hooks is read as before",
               d.startswith("found no `check` target running the hooks;"), d)
        mkfile("HOOK = prek run --all-files\ncheck: $(STEP)\nSTEP = lint\nlint:\n\t@$(HOOK)\n")
        expect("a prerequisite named by a variable, whose recipe runs the hooks through one, is read as running them", hooked())
        for f in (bare / "Makefile", bare / ".pre-commit-config.yaml", bare / ".claude" / "settings.json"):
            f.unlink()
        r = subprocess.run([sys.executable, __file__, "probe", "--root", str(bare), "--json"], capture_output=True, text=True)
        expect("probe --json is one JSON document", r.returncode == 0 and json.loads(r.stdout)["root"] == str(bare))
        expect("probe --json carries the upgrade steps", r.returncode == 0
               and [s["item"] for s in json.loads(r.stdout)["upgrade"]["steps"]] == ["pins", "setup", "records", "forms", "instructions"])
        expect("probe --json carries upgrade.formal as null where no formal.toml stands", json.loads(r.stdout)["upgrade"]["formal"] is None
               and "formal.toml stands" not in render(probe(bare)))
        (bare / "formal.toml").write_text("[workspace]\ndir = \"lean\"\n", encoding="utf-8")
        r = subprocess.run([sys.executable, __file__, "probe", "--root", str(bare), "--json"], capture_output=True, text=True)
        expect("probe --json carries the line as upgrade.formal where formal.toml stands, after the steps and no step of its own",
               r.returncode == 0 and json.loads(r.stdout)["upgrade"]["formal"] == FORMAL_LINE
               and [s["item"] for s in json.loads(r.stdout)["upgrade"]["steps"]] == ["pins", "setup", "records", "forms", "instructions"])
        text = render(probe(bare))
        expect("the report ends its upgrade section with the one line, which is no pending step",
               text.count("/formal:formal-init") == 1 and f"\n  {FORMAL_LINE}\n\nsetup probe: " in text and "no upgrade step pending" in text.splitlines()[-1], text[-600:])
        (bare / "formal.toml").unlink()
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


def main(argv=None):
    ap = argparse.ArgumentParser(prog="setup", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sp = ap.add_subparsers(dest="cmd")
    p = sp.add_parser("probe", help="report the project and the machine against the kit's setup")
    p.add_argument("--root", help="the project root (default: the current directory)")
    p.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.cmd != "probe":
        ap.print_help()
        return 0
    root = Path(a.root).resolve() if a.root else Path(os.getcwd()).resolve()
    if not root.is_dir():
        print(f"setup: {root} is not a directory", file=sys.stderr)
        return 2
    rep = probe(root)
    sys.stdout.reconfigure(errors="backslashreplace")  # a file name that is not UTF-8 is shown, not a crash
    print(json.dumps(rep, indent=1) if a.json else render(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
