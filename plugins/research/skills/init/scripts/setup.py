#!/usr/bin/env python3
"""setup — the probe behind the `init` and `migrate` skills: what the project and the machine have, and what
the kit's setup needs that is missing.

  setup probe [--root DIR] [--json]   the report the skills' procedures read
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


def latex_reference_dirs(root):
    """The directories of the LaTeX documents that write a bibliography, their References section."""
    out = set()
    for glob in latex_globs(root):
        for f in root.glob(glob):
            try:
                text = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if re.search(r"^[^%\n]*\\(?:bibliography\s*\{|printbibliography(?![a-zA-Z])|begin\{thebibliography\})", text, re.M):
                out.add(f.parent.relative_to(root).as_posix())
    return sorted(out)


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


def latex_globs(root):
    """The globs of the LaTeX documents the tree holds: the folder of each `.tex` file that has a \\documentclass of its own (a
    `standalone` figure's is none), with its sub-folders where they hold `.tex` files, and `blueprint/src` wherever one stands; [] where
    there is none.  No tool or hidden directory is read, and no nested repository."""
    root, held, mains = Path(root), set(), set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in ("node_modules", "venv", "__pycache__", "build", "dist")
                             and not d.startswith(".") and not (Path(dirpath) / d / ".git").exists())
        rel = Path(dirpath).relative_to(root)
        for name in (f for f in filenames if f.endswith(".tex")):
            held.add(rel)
            blue = next((i for i in range(len(rel.parts) - 1) if rel.parts[i:i + 2] == ("blueprint", "src")), None)
            if blue is not None:
                mains.add(Path(*rel.parts[:blue + 2]))
                continue
            try:
                text = (Path(dirpath) / name).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if re.search(r"^[^%\n]*\\documentclass\s*(?:\[[^\]]*\])?\s*\{(?!standalone\})", text, re.M):
                mains.add(rel)
    globs = []
    for d in sorted(mains):
        if d == Path():  # the root's own files, and each folder below it that is no document's
            globs.append("*.tex")
            globs += sorted({f"{x.parts[0]}/**/*.tex" for x in held - {d} if not any(x.is_relative_to(m) for m in mains - {d})})
        elif not any(m != d and m != Path() and d.is_relative_to(m) for m in mains):
            globs.append(f"{d.as_posix()}/{'**/' if any(x != d and x.is_relative_to(d) for x in held) else ''}*.tex")
    return list(dict.fromkeys(globs))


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
    parts, part_items = instructions_items(root, found, cited := sorted({*refs, *latex_reference_dirs(root)}))
    items += part_items
    logs = [f for f in LOG_NAMES if (root / f).is_file()]
    items.append({"item": "log", "need": "present" if logs else "absent", "ok": True,
                  "detail": f"{logs[0]} exists and would be bound as the log" if logs else "none of " + ", ".join(LOG_NAMES[:2]) + "; `flow init --log WORKLOG.md` starts one"})
    globs = [f"{d}/*.md" if d != "." else "*.md" for d in sorted(refs)]
    items.append({"item": "documents with a References section", "need": "found" if refs else "none", "ok": True,
                  "detail": "; ".join(f"{g} ({len(refs[d])} file(s))" for g, d in zip(globs, sorted(refs))) if refs else "none; `library init --documents` binds them when they exist"})
    latex = latex_globs(root)
    if latex:
        items.append({"item": "LaTeX documents", "need": "found", "ok": True,
                      "detail": f"{', '.join(latex)} (a .tex file with \\documentclass, or blueprint/src); which of them are the project's documents is "
                                "one question where none of the three binds them yet, and its answer fills `[entries] documents` of library.toml, `[documents] globs` of flow.toml and "
                                "`[documents] scan` of formal.toml"})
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
    items.append(wrappers_item(root, found))
    items.append(tracked_item(root))
    items.append(kit_pins(root, kit_version()))
    return items, {"globs": globs, "cited": cited, "latex": latex, "logs": logs, "instructions": found, "lake": lake, "git_root": str(git_root) if git_root else None,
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
            steps.append(f"set the hooks' `rev` to {T} in .pre-commit-config.yaml, on the kit's entry by hand (`prek autoupdate` or `pre-commit autoupdate` moves every repository's `rev` in the file, the others' too)")
        if local:
            # `library-citecheck` is no part of the block: it is named where a local hook runs the command, which is else lost
            cited = any(repo == "local" and any(re.search(r"entry:.*\bcitecheck\b", x) for x in item) for repo, item in hook_repos(pc))
            optional = ", and `library-citecheck` in place of the one that runs `library citecheck`" if cited else ""
            steps.append(f"replace the local hooks {', '.join(f'`{h}`' for h in local)} in .pre-commit-config.yaml with the kit's, pinned by `rev`: "
                         f"`repo: https://github.com/{KIT_REPO}`, `rev: {T}`, the kit's hooks (`flow-check`, `library-check`, `formal-check`, "
                         f"`formal-cite`, `formal-anchors`, `formal-register`, as the project has them){optional}")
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
    the marker is behind, its commands the releases whose upgrading paragraphs to read and the verify step of `/research:migrate` (step 7),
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
                    "`flow doctor` names the line, and the verify step of `/research:migrate` writes it")
    if not kit_tag(marker):
        return step("pending", f"`[kit] release` reads {marker!r}, which is no release tag",
                    [f"write `[kit] release = \"{me or 'vX.Y.Z'}\"` in flow.toml once the steps up to it are taken"])
    if not me:
        return step("not run", f"the setup was last brought to {marker}; this script's release is unknown, so it is not compared", release=marker)
    if kit_tag(marker) == kit_tag(me):
        return step("ok", f"the setup was last brought to {marker}, the installed release", release=marker)
    if kit_tag(marker) < kit_tag(me):
        return step("pending", f"the setup was last brought to {marker}; the installed release is {me}",
                    [f"read the Upgrading paragraph of each release after {marker} up to {me}, in {kit_changelog(me)}",
                     f"step 7 of `/research:migrate`, the verify step, writes `[kit] release = \"{me}\"` once the steps before it are taken"], marker)
    return step("pending", f"the project was brought to {marker} on another machine or checkout, and this plugin is {me}, behind it: "
                "the flow's scripts refuse to write until it moves",
                ["claude plugin marketplace update research-kit", "claude plugin update research@research-kit --scope project",
                 "restart the session", "for remote hooks, the kit's `rev` set by hand (`prek autoupdate` or `pre-commit autoupdate` moves every repository's `rev` in the file)"], marker)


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
        facts = {"instructions": found, "cited": sorted({*reference_dirs(root), *latex_reference_dirs(root)}), "instructions_parts": instructions_parts(root, found)}
    last = instructions_step(facts["instructions"], facts["cited"], facts["instructions_parts"], (root / "flow.toml").is_file())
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
        if unknown := doc.get("unknown"):
            noted += f", and notes that the flow reads no {', '.join(n['key'] for n in unknown)} of flow.toml"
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
               "and `/formal:migrate` only where that probe proposes something")


MIGRATE_NEVER = "no flow.toml, so the project is not set up and there is nothing to move: `/research:init` sets it up"


def migrate_pointer(root, steps):
    """The line on the move to a release, which the skills act on instead of naming steps of their own: `MIGRATE_NEVER` where there
    is no flow.toml, the pending steps with `/research:migrate` where one beyond `instructions`, which the setup takes itself, is
    pending, else None."""
    if not (root / "flow.toml").is_file():
        return MIGRATE_NEVER
    pending = [s["item"] for s in steps if s["state"] == "pending"]
    if not set(pending) - {"instructions"}:
        return None
    return f"run `/research:migrate`, which takes what a move to the release asks: {', '.join(pending)}"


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
    steps = upgrade(root, pins, flow, facts)
    return {"root": str(root), "environment": env, "project": proj, "facts": facts,
            "kit": {"version": version, "tag": f"v{version}" if version else None, "layout": kind, "path": where},
            "proposals": proposals(env, hook_runner) + file_proposals(proj) + text_command_proposal(root),
            "upgrade": {"flow": str(flow), "steps": steps, "migrate": migrate_pointer(root, steps), "formal": formal_pointer(root)}}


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
    for line in (up.get("migrate"), up.get("formal")):
        if line:
            lines.append(f"  {line}")
    missing_req = [it["item"] for it in rep["environment"] + rep["project"] if not it["ok"] and it["need"] == REQUIRED]
    pending = [s["item"] for s in up["steps"] if s["state"] == "pending"]
    lines += ["", "setup probe: " + (f"{len(missing_req)} required item(s) missing: {', '.join(missing_req)}" if missing_req else "every required item is present")
              + f"; {len(rep['proposals'])} proposal(s); " + (f"{len(pending)} upgrade step(s) pending: {', '.join(pending)}" if pending else "no upgrade step pending")
              + "; the probe read the root, PATH" + (" and GitHub's latest release" if any(it.get("latest") for it in rep["project"]) else "") + " and wrote nothing"]
    return "\n".join(lines)


def selftest():
    """The selftest, a file beside this one, run in this script's own names: no other command compiles it."""
    script = Path(__file__).resolve()  # the file a symlink leads to, whatever the link is named
    path = script.with_name(script.stem + "_selftest.py")
    if not path.is_file():
        print(f"the selftest is not beside this script: {path.name}", file=sys.stderr)
        return 2
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), globals())
    return selftest_run()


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
