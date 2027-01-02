#!/usr/bin/env python3
"""formal — the prover side's CLI: the bindings, the manifest grammar, the handoff check,
the handback diff and the read-back packet.

A project that pairs its documents with a machine-checked library binds the prover side in
`formal.toml` at its root: the workspace directory and the prover session's standing
instructions, the declaration manifests the build regenerates (one text file per package in
the row grammar below), the library roots with the package directory each sits in, the
documents whose cited declaration names and anchors are read, what ships and the register it
must not carry, and the words a handoff must not carry.

    formal [--root DIR] <command>          the project root, found above the cwd by formal.toml otherwise
    formal probe [--json]                  what the prover side's setup has and lacks; writes nothing
    formal init [--workspace DIR] [--force]
                                           write formal.toml with every binding explained
    formal check [--json]                  the manifests parse and are the tree's, the bindings resolve; --json: ok, problems, warnings, coverage
    formal modules [MODULE] [--grep WORDS] [--json]
                                           each module of the manifests with its package and declaration counts; MODULE: its declarations
    formal decl NAME [--json]              a declaration: kind, axiom, named conditions, instance classes, what it uses and what uses it
    formal closure TARGET... [--from FILE] [--list] [--outside] [--json]
                                           what the targets rest on by statement, value and proof, module by module, and how much lies outside
    formal unused [--list] [--json]        the declarations no other names, counted a module; where to look, not what to delete
    formal pages                           the page manifest the research dashboard mounts the component by (JSON)
    formal rows [--json]                   every row of the manifests with its kind and fields; the one read of them outside the plugin
    formal resolve [--public] [--json] TARGET...
                                           each target (Path.lean#name, Path.lean, or a name) is a declaration or module of the manifests;
                                           --json: each target with every declaration its name could mean
    formal resolve --protocol              the research flow's call: a JSON request on the standard input, a JSON answer on the standard output
    formal handoffcheck DRAFT              the decidable invariants of a handoff prompt
    formal handback [--base REV] [--handoff DRAFT]
                                           what a landing changed, read from the tree
    formal readback NAME... [-o FILE] [--depth N]
                                           a landed statement for a cold reader, stripped
    formal cite                            every declaration name the documents cite resolves
    formal anchors                         every `[Key] §N` of the Lean files resolves in its document
    formal register                        what ships carries none of the bound pattern classes and
                                           names only the files its file classes allow
    formal hypotheses [--base REV | --baseline FILE [--update]]
                                           no shipped public theorem gains a named condition
    formal witnesses [--base REV]          theorems owing a joint-satisfiability witness; a report

The manifest's row grammar, which `DeclManifest.lean` beside this script writes for a Lean
package and any prover's declaration list may follow:

    module <module> <count>                a module and how many declarations it counts
    <module> <name>                        a public declaration
    private <module> <name>                a private one (counted, not citable from outside)
    field <module> <name>                  a structure projection (citable, not counted)
    hypothesis <module> <theorem> <cond>   a public theorem's named condition
    instance <module> <theorem> <class>    a class one of its instance binders carries
    uses <module> <decl> <const>           a project declaration the decl's elaborated statement refers to
                                           (a definition's value too); what `readback` follows
    axiom <module> <name>                  a counted declaration that is an axiom in the compiled
                                           environment, beside its own row; what `handback` marks
    proof <module> <decl> <const>          a project declaration the decl's proof names, and no `uses` row of
                                           it does; what `closure` and `unused` walk beside `uses`

Exit codes: 0 clean; 1 problems found (each printed with its place); 2 could not run — a
distinct code, so an exit-code reader never mistakes "did not run" for "clean".
"""

import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import traceback
import urllib.error
import urllib.request
from collections import Counter, OrderedDict, defaultdict, namedtuple
from pathlib import Path


class Refused(Exception):
    """A request the tool declines, with the reason."""


# --- bindings ---------------------------------------------------------------------------

INIT_TOML = """# formal.toml — the prover side's bindings for THIS project.  Every path is relative to this
# file's directory.  The `formal` plugin's skills read it; the project's own instructions
# name the documents' gates and the rest.

[workspace]
dir = "{ws}"                 # the prover workspace: the Lake package (or packages) the prover session works in
instructions = "{instructions}"   # the prover session's standing rules, read first by the agent whatever its runtime; a template is the handoff skill's references/workspace-instructions.md
# The package directories (relative to the workspace) from the lowest, the workspace's own last: no
# module of a package imports a module of a package after it.  Empty: the direction is not checked.
package_order = {order}
# true: `formal check` also asks that each root's `<Root>.lean` imports every module under `<Root>/` itself.  A module no
# root reaches is missing from the manifest and fails the check either way.
umbrellas = {umbrellas}

[manifest]
# The declaration manifests, one per package, in the row grammar `formal --help` prints; this
# is the one place they are bound.  The research flow resolves declaration evidence by asking
# `formal resolve --protocol`, never by reading them.  Regenerated by the prover session after
# the last declaration change, with the commands below run in the workspace.
files = {files}
generate = {generate}

[packages]
# library root = the directory it sits in (the package's, or its `srcDir`), relative to the workspace:
# `<Root>.lean` and `<Root>/` are there.  One line per root.
{packages}

[documents]
# The documents whose cited declaration names (backticked) are read at a landing and by
# `formal cite`, as globs from the project root.
scan = ["papers/*.md"]     # Markdown, and LaTeX where the glob ends `.tex`
# What `formal cite` accepts beside the manifests: names of an upstream library shaped like a
# declaration, the documents' notation shaped like a name, declarations retired on purpose (which
# must be absent from the manifests), named targets not yet in the tree, and namespaces or module
# names shared with an upstream library (a qualified name under one is not checked).
upstream = []
notation = []
retired = []
open_targets = []
ambiguous_namespaces = []
# A regular expression for a link to the API docs, its first group the module's path with `/`
# for `.` (as '/docs/([\\w/]+)\\.html', a literal string); empty: links are not read.
docs_url = ""

[anchors]
# `formal anchors`: a citation key = the document it names, as `Key = "papers/x.md"`; a
# `[Key] §N`, `[Key] Theorem N.M` or `[Key] Appendix A` in the files below must resolve there.
scan = ["{ws}/**/*.lean"]
# Key = "papers/x.md"

[register]
# `formal register`: what ships (tracked files under these paths, minus `exclude`) carries none
# of the pattern classes below, matched after the `sanctioned` expressions are cut from a line,
# and names no file its file classes do not allow.
ship = ["{ws}"]
exclude = ["{instructions}"]
sanctioned = []
# One table per class; `case = "sensitive"` for a tag, `scope` narrowing it to a subtree (a
# package that names nothing above it), `strip = false` to match before the sanctioned cut.
# [[register.class]]
# name = "internal vocabulary"
# patterns = ['\\bworklog\\b', '\\bhandoff\\b']   # literal strings: a backslash is the regex's
# A file class: every `X.lean` its `scope` names is a module (a tracked `.lean` file) of its
# `packages`, directories as in package_order (omitted: each file's own package and those before
# it), or a file of another project an `allow` expression matches as the mention is written
# ('^Average\\.lean$' allows a bare `Average.lean`, not `ALT/Ergodic/Average.lean`).
# [[register.files]]
# name = "the lower package names only its own files"
# scope = ["{ws}/lower/**/*.lean"]
# packages = ["lower"]
# allow = ['^Mathlib/', '^Average\\.lean$']

[handoff]
# The project's own directories (its documents, its scripts) a handoff may name.  The prover session runs from the
# workspace, so a path into one arrives `../`-prefixed where the workspace is a directory of the project.
root_dirs = ["papers", "docs"]
# Phrases a handoff never carries (material the prover session must not learn of).
banned = []
# What names a record as a source, so the prompt must carry the docstring-register warning, since
# a docstring renders into the public artifact: the records' path prefixes, the id prefixes, the
# file names of the log and the registry, and regular expressions for reference keys; `init` takes
# them from flow.toml's [paths] and [prefixes] and library.toml's cite prefix where those exist, and
# leaves them empty where the project has neither (the formal plugin works without the research setup).
records = {records}
id_prefixes = {id_prefixes}
meta_names = {meta_names}
key_patterns = {key_patterns}
"""
INIT_DEFAULTS = {"umbrellas": "false", "files": '["scripts/decls.txt"]', "packages": '# Lib = "."', "order": "[]",
                 "generate": '"lake env lean --run DeclManifest.lean --roots <Root> --out ../scripts/decls.txt"',
                 "records": "[]", "id_prefixes": "[]", "meta_names": "[]", "key_patterns": "[]"}


class Config:
    """The bindings of `formal.toml`; with `allow_missing`, defaults where the file is absent
    (the handoff check runs on a draft alone)."""

    def __init__(self, root, allow_missing=False, path=None):
        self.root = Path(root)
        path = Path(path) if path else self.root / "formal.toml"
        if path.is_file():
            raw = tomllib.loads(path.read_text(encoding="utf-8"))
            self.bound = True
        elif allow_missing:
            raw, self.bound = {}, False
        else:
            raise Refused(f"no formal.toml at {self.root} (`formal init` writes one)")
        ws = raw.get("workspace", {})
        self.workspace_name = ws.get("dir", "formal")
        self.workspace = self.root / self.workspace_name
        self.instructions = self.root / ws.get("instructions", f"{self.workspace_name}/AGENTS.md")
        self.package_order = [Path(os.path.normpath(self.workspace / d)) for d in as_list(ws.get("package_order", []))]
        self.umbrellas = ws.get("umbrellas", True)
        if not isinstance(self.umbrellas, bool):
            raise Refused(f"formal.toml's [workspace] umbrellas is {self.umbrellas!r}, not true or false")
        mf = raw.get("manifest", {})
        self.manifests = [self.root / f for f in as_list(mf.get("files", ["scripts/decls.txt"]))]
        self.generate = "; ".join(as_list(mf.get("generate", "")))
        self.packages = {r: Path(os.path.normpath(self.workspace / d)) for r, d in raw.get("packages", {}).items()}
        docs = raw.get("documents", {})
        self.scan = as_list(docs.get("scan", ["papers/*.md"]))
        self.upstream = set(as_list(docs.get("upstream", [])))
        self.notation = set(as_list(docs.get("notation", [])))
        self.retired = set(as_list(docs.get("retired", [])))
        self.open_targets = set(as_list(docs.get("open_targets", [])))
        self.ambiguous = set(as_list(docs.get("ambiguous_namespaces", [])))
        self.docs_url = docs.get("docs_url", "")
        an = raw.get("anchors", {})
        self.anchor_scan = as_list(an.get("scan", [f"{self.workspace_name}/**/*.lean"]))
        self.anchor_keys = {k: self.root / v for k, v in an.items() if k != "scan" and isinstance(v, str)}
        reg = raw.get("register", {})
        self.ship = as_list(reg.get("ship", [self.workspace_name]))
        self.ship_exclude = as_list(reg.get("exclude", [ws.get("instructions", f"{self.workspace_name}/AGENTS.md")]))
        self.sanctioned = as_list(reg.get("sanctioned", []))
        self.register_classes = list(reg.get("class", []))
        # the package directories a file class may name: the package order's and the roots' own
        self.package_dirs = list(dict.fromkeys([*self.package_order, *self.packages.values()]))
        files = reg.get("files", [])
        self.register_files = [self.files_class(c) for c in ([files] if isinstance(files, dict) else files)]
        h = raw.get("handoff", {})
        self.root_dirs = tuple(as_list(h.get("root_dirs", ["papers", "docs"])))
        self.banned = tuple(as_list(h.get("banned", [])))
        self.records = tuple(as_list(h.get("records", ["records"])))
        self.id_prefixes = tuple(as_list(h.get("id_prefixes", ["idea", "question", "task", "finding"])))
        self.meta_names = tuple(as_list(h.get("meta_names", [])))
        self.key_patterns = tuple(as_list(h.get("key_patterns", [])))

    def files_class(self, c):
        """A `[[register.files]]` table: its name, its scope, its package directories (None: each file's own
        package and those before it in the package order) and its allowlist, refused where it cannot be read."""
        name = c.get("name", "unnamed files class") if isinstance(c, dict) else repr(c)
        where = f"formal.toml's [[register.files]] `{name}`"
        if not isinstance(c, dict):
            raise Refused(f"{where} is not a table")
        if unknown := sorted(set(c) - {"name", "scope", "packages", "allow"}):
            raise Refused(f"{where} binds {', '.join(unknown)}, which it does not read (name, scope, packages, allow)")
        packages = None
        if "packages" in c:
            if not as_list(c["packages"]):
                raise Refused(f"{where} binds packages = [], which names no package; omit it for each file's own package and those before it")
            packages = []
            for d in as_list(c["packages"]):
                p = Path(os.path.normpath(self.workspace / d))
                if p not in self.package_dirs:
                    raise Refused(f"{where} names the package `{d}`, which is no package directory (an entry of [workspace] "
                                  "package_order or a directory of [packages], relative to the workspace)")
                packages.append(p)
        elif not self.package_order:
            raise Refused(f"{where} binds no packages, and [workspace] package_order is empty, so it has none to default to")
        try:
            allow = [re.compile(a) for a in as_list(c.get("allow", []))]
        except re.error as e:
            raise Refused(f"{where} has an allow expression that is no regular expression ({e})") from None
        return {"name": name, "scope": as_list(c.get("scope", [])), "packages": packages, "allow": allow}


def as_list(v):
    """A list binding; one string written where a list is meant is that one item, not its characters."""
    return [v] if isinstance(v, str) else list(v)


def find_root(start=None):
    p = Path(start or Path.cwd()).resolve()
    for cand in (p, *p.parents):
        if (cand / "formal.toml").is_file():
            return cand
    return p


# --- the manifest grammar -----------------------------------------------------------------

KINDS = ("module", "private", "field", "hypothesis", "instance", "uses", "axiom", "proof", "decl")
Row = namedtuple("Row", "kind module name extra lineno raw")
# a field of a row: a run of non-space characters, a «…» part kept whole with any spaces inside it
FIELD = re.compile(r"(?:«[^»]*»|[^\s«])+")


class ManifestError(Exception):
    """An unparseable row, with its file and line."""


def rows_from_text(text, name="manifest"):
    """A `Row` per meaningful line; blank lines and `#` comments skipped; anything else raises."""
    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        p = FIELD.findall(s)
        if not p or s.count("«") != s.count("»"):
            raise ManifestError(f"{name}:{lineno} has an unclosed «…» name: {raw!r}")
        if p[0] == "module" and len(p) == 3 and re.fullmatch(r"[0-9]+", p[2]):
            yield Row("module", p[1], None, int(p[2]), lineno, raw)
        elif p[0] == "private" and len(p) == 3:
            yield Row("private", p[1], p[2], None, lineno, raw)
        elif p[0] == "field" and len(p) == 3:
            yield Row("field", p[1], p[2], None, lineno, raw)
        elif p[0] == "hypothesis" and len(p) == 4:
            yield Row("hypothesis", p[1], p[2], p[3], lineno, raw)
        elif p[0] == "instance" and len(p) == 4:
            yield Row("instance", p[1], p[2], p[3], lineno, raw)
        elif p[0] == "uses" and len(p) == 4:
            yield Row("uses", p[1], p[2], p[3], lineno, raw)
        elif p[0] == "axiom" and len(p) == 3:
            yield Row("axiom", p[1], p[2], None, lineno, raw)
        elif p[0] == "proof" and len(p) == 4:
            yield Row("proof", p[1], p[2], p[3], lineno, raw)
        elif len(p) == 2 and p[0] not in KINDS:
            yield Row("decl", p[0], p[1], None, lineno, raw)
        else:
            raise ManifestError(f"{name}:{lineno} matches no known row kind ({', '.join(KINDS)}): {raw!r}")


def manifest_text(cfg, m):
    """A manifest's text, refused where the file is missing."""
    if not m.is_file():
        raise ManifestError(f"missing {m} — regenerate it in the workspace: {cfg.generate or 'the project binds the command in formal.toml'}")
    return m.read_text(encoding="utf-8")


def rows(cfg, path=None):
    """Every row of the bound manifests (or of one file)."""
    for m in [Path(path)] if path else cfg.manifests:
        yield from rows_from_text(manifest_text(cfg, m), m.name)


def rows_at(cfg, rev):
    """The rows of the bound manifests at a git revision; a file absent there is skipped."""
    out = []
    for m in cfg.manifests:
        rel = m.relative_to(cfg.root).as_posix()
        # `./` reads the path from the project root, which need not be the repository's top level
        r = subprocess.run(["git", "show", f"{rev}:./{rel}"], cwd=cfg.root, capture_output=True, encoding="utf-8")
        if r.returncode == 0:
            out.extend(rows_from_text(r.stdout, f"{m.name}@{rev}"))
    return out


def undeclared_axiom_section(cfg, rev=None):
    """The manifests with no `axiom` section line, which an older generator wrote and which therefore carry none, as
    the names `formal.toml` binds: of the tree, or, with `rev`, of that git revision (a file absent there skipped)."""
    out = []
    for m in cfg.manifests:
        if rev is None:
            text = m.read_text(encoding="utf-8") if m.is_file() else None
        else:
            r = subprocess.run(["git", "show", f"{rev}:./{m.relative_to(cfg.root).as_posix()}"], cwd=cfg.root,
                               capture_output=True, encoding="utf-8")
            text = r.stdout if r.returncode == 0 else None
        if text is not None and AXIOM_ROWS.search(text) is None:
            out.append(m.name)
    return out


def module_path(cfg, module):
    """`Root.X.Y` at `<package dir>/Root/X/Y.lean`; the root itself at `<package dir>/Root.lean`."""
    d = cfg.packages.get(module.split(".")[0], cfg.workspace)
    return d / (module.replace(".", "/") + ".lean")


def name_parts(name):
    """The parts of a declaration's name; a dot inside «…» is the part's own."""
    return re.findall(r"(?:«[^»]*»|[^.«])+", name) if "«" in name else name.split(".")


def by_ending(names):
    """{each ending of a name on a part's boundary, the whole name among them: the names that end so}: a document's tokens are
    looked up in it, where `matches_in` holds one token against every name."""
    out = defaultdict(set)
    for n in names:
        parts = name_parts(n)
        for k in range(len(parts)):
            out[".".join(parts[k:])].add(n)
    return out


def matches_in(tok, pool):
    """Every manifest name in `pool` a bare citation `tok` could denote."""
    return {n for n in pool if n == tok or n.endswith("." + tok) or n.split(".")[-1] == tok}


def module_qualified(tok, by_module):
    """The declarations a module-qualified `Module.base` names: those with the base `base` in a module of `by_module`
    ({module: names}) that `Module` is a suffix of on a component boundary, so `Code.BitGates.f` reaches `f` of
    `Root.Code.BitGates` too.  The one rule `formal cite`, `formal resolve` and the read-back share."""
    if "." not in tok:
        return set()
    *mod, base = name_parts(tok)
    mod = ".".join(mod)
    return {n for m, names in by_module.items() if m == mod or m.endswith("." + mod) for n in names if n == base or n.endswith("." + base)}


def private_only(tok, pool, private):
    """True when every name `tok` could denote is private — a citation with no public reading."""
    hits = matches_in(tok, pool)
    return bool(hits) and hits <= private


# --- the manifests asked: `formal rows` and `formal resolve` ---------------------------------

# The version of the protocol `formal resolve --protocol` speaks with the research flow; tests/run.py holds it equal
# to the flow's own `RESOLVER_PROTOCOL`.
RESOLVER_PROTOCOL = 1
# the fields a row carries beside its kind, file, line and module, under the names the grammar in `--help` gives them
ROW_FIELDS = {"module": ("count",), "decl": ("name",), "private": ("name",), "field": ("name",),
              "hypothesis": ("theorem", "condition"), "instance": ("theorem", "class"), "uses": ("decl", "const"), "axiom": ("name",),
              "proof": ("decl", "const")}
ROWS_SCHEMA = 1
RESOLVE_SCHEMA = 1
NAME_RX = r"(?:«[^»]*»|[^\s«»#/])+"
TARGET_DECL = re.compile(r"^([A-Za-z0-9_/]+\.lean)#(%s)$" % NAME_RX)
TARGET_MODULE = re.compile(r"^([A-Za-z0-9_/]+)\.lean$")
TARGET_NAME = re.compile(r"^%s$" % NAME_RX)


def row_file(cfg, m):
    """A manifest's path as the rows name it: from the project root."""
    return Path(os.path.relpath(m, cfg.root)).as_posix()


def rows_json(cfg):
    """Every row of the bound manifests in their order, as the dictionaries `formal rows --json` prints:
    `kind`, `file`, `line` and `module`, then the kind's own fields.  A missing manifest or a row matching no
    kind raises `ManifestError` with its file and line."""
    out = []
    for m in cfg.manifests:
        for r in rows_from_text(manifest_text(cfg, m), row_file(cfg, m)):
            vals = (r.extra,) if r.kind == "module" else (r.name,) if r.kind in ("decl", "private", "field", "axiom") else (r.name, r.extra)
            out.append({"kind": r.kind, "file": row_file(cfg, m), "line": r.lineno, "module": r.module,
                        **dict(zip(ROW_FIELDS[r.kind], vals))})
    return out


def do_rows(cfg, as_json=False):
    """The rows of the manifests: the JSON document (`schema`, `rows`) or each manifest's count per kind.  Exit 0;
    1 where a row matches no kind, with its file and line and no JSON; 2 where a manifest is missing."""
    gone = missing_manifest(cfg)
    if gone:
        print(f"COULD NOT CHECK: {gone}")
        return 2
    try:
        listed = rows_json(cfg)
    except ManifestError as e:
        print(f"formal rows: {e}")
        return 1
    if as_json:
        print(json.dumps({"schema": ROWS_SCHEMA, "rows": listed}, ensure_ascii=False, indent=1))
        return 0
    for m in cfg.manifests:
        counts = defaultdict(int)
        for r in listed:
            if r["file"] == row_file(cfg, m):
                counts[r["kind"]] += 1
        print(f"{row_file(cfg, m)}: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "no rows"))
    print(f"formal rows: {len(listed)} row(s) in {len(cfg.manifests)} manifest(s)")
    return 0


def name_index(all_rows):
    """The names a target can denote, as (the modules a `module` row names, the declarations each dotted suffix of a
    name reaches, the names that are public, the names that are private, the names of each module), the reaches and
    the two kinds in each module and overall (under the key None).  A `decl` or `field` row is public, a `private`
    row private; a `hypothesis`, `instance`, `uses`, `axiom` or `proof` row is no declaration."""
    modules, reach, public, private = set(), defaultdict(lambda: defaultdict(set)), defaultdict(set), defaultdict(set)
    by_module = defaultdict(set)
    for r in all_rows:
        if r.kind == "module":
            modules.add(r.module)
        elif r.kind in ("decl", "field", "private"):
            parts = r.name.split(".")
            by_module[r.module].add(r.name)
            for scope in (r.module, None):
                (private if r.kind == "private" else public)[scope].add(r.name)
                for k in range(len(parts)):  # every dotted suffix of a name resolves
                    reach[scope][".".join(parts[k:])].add(r.name)
    return modules, reach, public, private, by_module


def target_name(target, bare=True):
    """The name a target carries: the part after `#` of `Path.lean#name`, a name alone where `bare`; None for a module or
    for what is no target."""
    d = TARGET_DECL.match(target)
    if d:
        return d.group(2)
    return target if bare and not TARGET_MODULE.match(target) and TARGET_NAME.match(target) else None


def target_readings(index, target, bare=True):
    """Every declaration a target's name could mean, public and private, in no module's scope: the names it is a suffix of
    on a component boundary and the module-qualified ones (`module_qualified`); empty for a module."""
    modules, reach, pub, priv, by_module = index
    name = target_name(target, bare)
    return sorted(reach[None].get(name, set()) | module_qualified(name, by_module)) if name else []


def resolve_target(cfg, index, target, public=False, bare=True):
    """None where `target` resolves, else why not.  `Path.lean#name` is a name of the module the path names, `Path.lean`
    that module, and (where `bare`) a name alone any declaration of the manifests; the module is the path without
    `.lean`, `/` read as `.`, and its file must be there (`module_path`).  A name resolves where it is a declaration's
    name or ends in `.` and it, among the module's rows where a `module` row names the module, or is `Module.base`
    (`module_qualified`); `public` also fails one whose every reading is a private declaration."""
    modules, reach, pub, priv, by_module = index
    d, mod = TARGET_DECL.match(target), TARGET_MODULE.match(target)
    if d or mod:
        path = target.split("#", 1)[0]
        module = path[:-len(".lean")].replace("/", ".")
        if not module_path(cfg, module).is_file():
            base = cfg.packages.get(module.split(".")[0], cfg.workspace)
            under = Path(os.path.relpath(base, cfg.root)).as_posix() + "/"
            why = f"{path} is not a file under {under}"
            ws = Path(os.path.relpath(cfg.workspace, cfg.root)).as_posix() + "/"
            if ws != "./" and path.startswith(ws):  # written from the project's root: the path is relative to the workspace
                rest = path[len(ws):]
                if rest.endswith(".lean") and module_path(cfg, rest[:-len(".lean")].replace("/", ".")).is_file():
                    return f"{why}: a path is relative to the workspace {ws}, did you mean {rest + target[len(path):]}?"
            return why
        if mod:  # a whole module as evidence: it must be a manifest module
            return None if module in modules else f"module {module} is not in the manifest"
        name, scope = d.group(2), module if module in modules else None
    elif bare and TARGET_NAME.match(target):
        name, module, scope, path = target, None, None, None
    else:
        return "formal takes a declaration (Path.lean#name)" + (", a whole module (Path.lean) or a name" if bare else " or a whole module (Path.lean)")
    anywhere = reach[None].get(name, set()) | module_qualified(name, by_module)
    if not anywhere:
        return f"`{name}` is not in the manifest"
    in_scope = anywhere if scope is None else reach[scope].get(name, set()) | module_qualified(name, {scope: by_module[scope]})
    if not in_scope:
        return f"`{name}` is not declared in {module}, the module of {path}"
    if public and all(h in priv[scope] and h not in pub[scope] for h in in_scope):
        return f"`{name}` resolves only to a private declaration"
    return None


def missing_manifest(cfg):
    """The words for the first bound manifest that is not a file; None where they all are."""
    for m in cfg.manifests:
        if not m.is_file():
            try:
                manifest_text(cfg, m)
            except ManifestError as e:
                return str(e)
    return None


def do_resolve(root, a):
    """`formal resolve TARGET…` for the hand, `formal resolve --protocol` for the research flow.  The hand: a line for
    each target that does not resolve, then the count; exit 0 where all resolve, 1 where one does not, 2 where it
    could not run; `--json` prints one JSON document in the lines' place, an object for each target with every
    reading of its name and `ok`, and the same exit code.  The flow: one JSON request on the standard input, one JSON
    answer on the standard output, exit 0 whenever it answered, 2 where it could not run (the reason on the standard
    error)."""
    protocol = a.protocol
    err = (lambda m: print(m, file=sys.stderr)) if protocol else print
    try:
        cfg = Config(root)
        if protocol:
            if a.targets or a.public or a.json:
                raise Refused("--protocol takes its request on the standard input, and no target, --public or --json")
            try:
                req = json.loads(sys.stdin.read())
                targets = [str(t) for t in req["items"]]
            except (ValueError, KeyError, TypeError) as e:
                raise Refused(f"the request is no JSON object with an `items` list ({e})")
            form = req.get("form", "formal")
        else:
            targets = [t.strip() for t in sys.stdin.read().splitlines() if t.strip()] if a.targets == ["-"] else list(a.targets)
            if not targets:
                raise Refused("resolve takes a target or more, or `-` for a list on the standard input")
        if protocol and req.get("protocol") != RESOLVER_PROTOCOL:  # a request in a protocol this resolver does not speak: its own, and no item
            print(json.dumps({"protocol": RESOLVER_PROTOCOL, "items": {}}))
            return 0
        if protocol and form != "formal":
            print(json.dumps({"protocol": RESOLVER_PROTOCOL,
                              "items": {t: {"unchecked": f"formal resolves formal evidence, not {form}"} for t in targets}}))
            return 0
        if protocol:
            gone = missing_manifest(cfg)
            if gone:
                print(json.dumps({"protocol": RESOLVER_PROTOCOL, "items": {t: {"unchecked": gone} for t in targets}}))
                return 0
        index = name_index(rows(cfg))
    except (Refused, ManifestError, tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        err(f"COULD NOT CHECK: {e}")
        return 2
    if protocol:
        items = {}
        for t in targets:
            why = resolve_target(cfg, index, t, bare=False)
            items[t] = {"ok": True} if why is None else {"ok": False, "why": why}
        print(json.dumps({"protocol": RESOLVER_PROTOCOL, "items": items}, ensure_ascii=False))
        return 0
    answers = [(t, resolve_target(cfg, index, t, a.public)) for t in targets]
    failed = [(t, why) for t, why in answers if why]
    if a.json:
        listed = [{"target": t, "readings": target_readings(index, t), "ok": why is None, **({"why": why} if why else {})} for t, why in answers]
        print(json.dumps({"schema": RESOLVE_SCHEMA, "targets": listed, "ok": not failed}, ensure_ascii=False, indent=1))
        return 1 if failed else 0
    for t, why in failed:
        print(f"{t}: {why}")
    print(f"formal resolve: {len(failed)} of {len(targets)} target(s) do not resolve" if failed else f"formal resolve: {len(targets)} target(s) resolve")
    return 1 if failed else 0


# --- the manifests as pages: `formal pages`, `modules`, `decl` --------------------------------

PAGES_PROTOCOL = 1
KIND_WORDS = {"decl": "public", "private": "private", "field": "field"}
# `formal:PATH#NAME` in a page's text, as a `formal` evidence item is written: a link to the declaration
EVIDENCE_LINK = r"\bformal:([A-Za-z0-9_/]+\.lean)#((?:«[^»]*»|[\w'!?]|\.(?=[\w'!?«]))+)"


def pages_manifest():
    """The manifest the dashboard mounts the formal component by (the research plugin's `dashboard` protocol): the four
    routes, each a read of the manifests that writes nothing."""
    return {
        "component": "formal", "protocol": PAGES_PROTOCOL, "title": "Formal", "workspace": "Formal", "mount": "/formal", "home": "/formal",
        "nav": [{"label": "Modules", "path": "/formal"}, {"label": "Check", "path": "/formal/check"}],
        "links": [{"pattern": EVIDENCE_LINK, "path": "/formal/d/{2}"}],
        "routes": [
            {"path": "/formal", "view": "list", "run": ["modules"], "params": ["grep"],
             "columns": ["module", "package", "declarations", "public", "private", "axioms"],
             "link": {"column": "module", "path": "/formal/m/{module}"}, "title": "Modules",
             "note": "The manifests as the build wrote them; grep narrows by a word of a module's name."},
            {"path": "/formal/check", "view": "check", "run": ["check"], "title": "Check"},
            {"path": "/formal/m/{module}", "view": "list", "run": ["modules", "{module}"], "columns": ["name", "kind", "axiom"],
             "link": {"column": "name", "path": "/formal/d/{name}"}, "title": "{module}"},
            {"path": "/formal/d/{name}", "view": "record", "run": ["decl", "{name}"], "title": "{name}", "heading": "name",
             "fields": "records.0", "hide": ["name"],
             "sections": [{"field": "candidates", "title": "Readings", "as": "refs"},
                          {"field": "uses", "title": "Uses", "as": "refs"},
                          {"field": "used_by", "title": "Used by", "as": "refs"},
                          {"field": "proof_uses", "title": "Proof uses", "as": "refs"},
                          {"field": "proof_used_by", "title": "Used in proofs by", "as": "refs"}]},
        ],
    }


def declaration_records(cfg, rs=None):
    """Every declaration of the manifests in their order, as the dictionaries the pages read: `name`, `module`, `file` (the
    module's source file from the project root), `kind` (public, private or field), `axiom`, and the `conditions` and
    `instances` its `hypothesis` and `instance` rows name."""
    rs = list(rows(cfg)) if rs is None else rs
    axioms = {(r.module, r.name) for r in rs if r.kind == "axiom"}
    conds, insts = defaultdict(list), defaultdict(list)
    for r in rs:
        if r.kind in ("hypothesis", "instance"):
            into = conds if r.kind == "hypothesis" else insts
            if r.extra not in into[(r.module, r.name)]:
                into[(r.module, r.name)].append(r.extra)
    return [{"name": r.name, "module": r.module, "file": Path(os.path.relpath(module_path(cfg, r.module), cfg.root)).as_posix(),
             "kind": KIND_WORDS[r.kind], "axiom": (r.module, r.name) in axioms,
             "conditions": conds[(r.module, r.name)], "instances": insts[(r.module, r.name)]}
            for r in rs if r.kind in KIND_WORDS]


def module_records(cfg, grep=None):
    """A record for each module of the manifests, in their order: `module`, `package` (its root), the `declarations` its row
    counts, and how many rows are `public`, `private` and `axioms` there; `grep` keeps the modules whose name holds each of
    its words, in any case."""
    rs = list(rows(cfg))
    out = {}
    for r in rs:
        if r.kind == "module":
            out.setdefault(r.module, {"module": r.module, "package": r.module.split(".")[0], "declarations": 0, "public": 0, "private": 0, "axioms": 0})
            out[r.module]["declarations"] += r.extra
    for r in rs:
        key = {"decl": "public", "private": "private", "axiom": "axioms"}.get(r.kind)
        if key:
            out.setdefault(r.module, {"module": r.module, "package": r.module.split(".")[0], "declarations": 0, "public": 0, "private": 0, "axioms": 0})
            out[r.module][key] += 1
    words = (grep or "").lower().split()
    return [m for m in out.values() if all(w in m["module"].lower() for w in words)]


def declaration_item(decl):
    """A `refs` item for a declaration: its `formal:` evidence form (`formal resolve`'s target: the module's path, `/` for `.`)
    as the id, so the dashboard links it and a finding's evidence item is the same string, its name as the title."""
    return {"id": f"formal:{decl['module'].replace('.', '/')}.lean#{decl['name']}", "title": decl["name"], "type": "declaration"}


def decl_answer(cfg, name):
    """What `formal decl NAME` answers: the declaration `name` is (the one or more declarations of that full name, else every
    declaration the name could mean as `formal resolve` reads it), as `records` with `uses` and `used_by` from the `uses` rows and
    `proof_uses` and `proof_used_by` from the `proof` rows, `proofs_read` false where a manifest has none of the latter.
    A name more than one declaration carries answers as `formal resolve --json` does, its `target` and the `readings` (every
    declaration the name could mean, sorted), and `candidates`, a `refs` item for each the page links; a name none carries
    answers `ok` false."""
    rs = list(rows(cfg))
    decls = declaration_records(cfg, rs)
    hits = [d for d in decls if d["name"] == name]
    if not hits:
        want = set(target_readings(name_index(rs), name))
        hits = [d for d in decls if d["name"] in want]
    if at := TARGET_DECL.match(name):  # `Path.lean#name` keeps to that module: the way to one of two `private` twins
        module = at.group(1)[:-len(".lean")].replace("/", ".")
        hits = [d for d in hits if d["module"] == module] or hits
    if not hits:
        return {"ok": False, "problems": [{"msg": f"declaration `{name}` not found: it is not in the manifest"}]}
    first = {}
    for d in decls:
        first.setdefault(d["name"], d)
    if len(hits) > 1:
        readings = target_readings(name_index(rs), name)
        names = set(readings) | {d["name"] for d in hits}
        return {"ok": True, "ambiguous": True, "target": name, "readings": sorted(names), "records": [{"name": name}],
                "candidates": [declaration_item(d) for d in decls if d["name"] in names], "uses": [], "used_by": [], "proof_uses": [], "proof_used_by": []}
    d = hits[0]
    uses, used_by, proof_uses, proof_used_by = [], [], [], []
    names, me = Names(rs), (d["module"], d["name"])
    records = {}
    for x in decls:
        records.setdefault((x["module"], x["name"]), x)
    for r in rs:
        if r.kind not in ("uses", "proof"):
            continue
        to, by = (uses, used_by) if r.kind == "uses" else (proof_uses, proof_used_by)
        src = names.meant(r.module, r.name)
        if me in src or (r.module, r.name) == me:
            hit = [records[n] for n in names.meant(r.module, r.extra)] or ([first[r.extra]] if r.extra in first else [])
            to += [declaration_item(x) for x in hit] or [{"id": r.extra, "title": "not a declaration of the manifests", "type": "declaration"}]
        if r.extra == d["name"] and me in (names.meant(r.module, r.extra) or [me]):
            by += [declaration_item(records[n]) for n in src]
    if not (read := not proofless(cfg)):  # some manifest has rows and another none: half an answer is not shown as one
        proof_uses, proof_used_by = [], []
    dedupe = lambda items: list({i["id"]: i for i in items}.values())
    return {"ok": True, "ambiguous": False, "records": [d], "uses": dedupe(uses), "used_by": dedupe(used_by),
            "proof_uses": dedupe(proof_uses), "proof_used_by": dedupe(proof_used_by), "proofs_read": read}


def pages_failure(as_json, msg, code):
    """A refusal of the pages' commands: the reason as a problem under `--json`, else a line; the exit code given."""
    print(json.dumps({"ok": False, "problems": [{"msg": msg}]}, ensure_ascii=False) if as_json else msg)
    return code


def do_modules(cfg, module, grep, as_json):
    """`formal modules [--grep WORDS]`: the module records; `formal modules MODULE`: its declarations.  Exit 0; 1 for a module
    the manifests lack or a row matching no kind; 2 where a manifest is missing."""
    gone = missing_manifest(cfg)
    if gone:
        return pages_failure(as_json, f"COULD NOT CHECK: {gone}", 2)
    try:
        if module:
            decls = [d for d in declaration_records(cfg) if d["module"] == module]
            known = any(m["module"] == module for m in module_records(cfg))
            if not known:
                return pages_failure(as_json, f"module {module} not found: it is not in the manifest", 1)
            recs = [{"name": d["name"], "kind": d["kind"], "axiom": d["axiom"], "module": d["module"], "file": d["file"]} for d in decls]
        else:
            recs = module_records(cfg, grep)
    except ManifestError as e:
        return pages_failure(as_json, f"formal modules: {e}", 1)
    if as_json:
        print(json.dumps({"ok": True, "records": recs, "total": len(recs)}, ensure_ascii=False, indent=1))
        return 0
    if module:
        for d in recs:
            print(f"{d['kind']:<8} {d['name']}" + ("  (axiom)" if d["axiom"] else ""))
        print(f"formal modules: {len(recs)} declaration(s) in {module}")
    else:
        for m in recs:
            print(f"{m['module']}  package {m['package']}: {m['declarations']} declaration(s), {m['public']} public, "
                  f"{m['private']} private, {m['axioms']} axiom(s)")
        print(f"formal modules: {len(recs)} module(s)" + (f" matching {grep!r}" if grep else ""))
    return 0


def do_decl(cfg, name, as_json):
    """`formal decl NAME`: the declaration, its named conditions and instance classes, what it uses and what uses it.  Exit 0;
    1 for a name no declaration carries or a row matching no kind; 2 where a manifest is missing."""
    gone = missing_manifest(cfg)
    if gone:
        return pages_failure(as_json, f"COULD NOT CHECK: {gone}", 2)
    try:
        ans = decl_answer(cfg, name)
    except ManifestError as e:
        return pages_failure(as_json, f"formal decl: {e}", 1)
    if as_json:
        print(json.dumps(ans, ensure_ascii=False, indent=1))
        return 0 if ans["ok"] else 1
    if not ans["ok"]:
        print(f"formal decl: {ans['problems'][0]['msg']}")
        return 1
    if ans["ambiguous"]:
        print(f"{name} is carried by {len(ans['candidates'])} declarations:")
        for i in ans["candidates"]:
            print(f"  {i['title']}  ({i['id']})")
        return 0
    d = ans["records"][0]
    print(f"{d['name']}\n  module {d['module']}\n  file {d['file']}\n  kind {d['kind']}\n  axiom {'yes' if d['axiom'] else 'no'}")
    print(f"  named conditions: {', '.join(d['conditions']) or 'none'}\n  instance classes: {', '.join(d['instances']) or 'none'}")
    for key, label in (("uses", "uses"), ("used_by", "used by"), ("proof_uses", "proof uses"), ("proof_used_by", "used in proofs by")):
        if key.startswith("proof") and not ans["proofs_read"]:
            print("  proof uses: not read, the manifest predates the proof rows")
            break
        print(f"  {label}: {', '.join(i['title'] if i['id'].startswith('formal:') else i['id'] for i in ans[key]) or 'none'}")
    return 0


# --- the graph of statements, values and proofs ------------------------------------------------


def proofless(cfg):
    """The bound manifests a generator older than the proof rows wrote, from the root."""
    return [row_file(cfg, m) for m in cfg.manifests if m.is_file() and PROOF_ROWS.search(manifest_text(cfg, m)) is None]


class Names:
    """The counted declarations as (module, name), and which of them a row's name means: Lean holds one public constant to a
    name, and a `private` one is its own module's, so two modules may each carry one of the same name."""

    def __init__(self, rs):
        self.nodes, self.public, self.every = {}, defaultdict(list), defaultdict(list)
        for r in rs:
            if r.kind in ("decl", "private") and (node := (r.module, r.name)) not in self.nodes:
                self.nodes[node] = None
                self.every[r.name].append(node)
                if r.kind == "decl":
                    self.public[r.name].append(node)

    def meant(self, module, name):
        """The declarations `name` means in a row of `module`: the module's own, else the public one, else every one."""
        if (module, name) in self.nodes:
            return [(module, name)]
        return self.public.get(name) or self.every.get(name, [])


ROWS_SAID = re.compile(r"^# (uses|proof) rows: (\d+)\s*$", re.M)


def graph_rows(cfg):
    """The rows of the manifests, their `Names`, and the edges {declaration: the ones its statement, its value or its proof
    refers to}.  Raises `ManifestError` where a manifest has no proof rows, or fewer or more rows than its header says."""
    if old := proofless(cfg):
        raise ManifestError(f"{', '.join(old)} {'has' if len(old) == 1 else 'have'} no `proof` section — the generator that wrote it predates it: copy the "
                            "land skill's `scripts/DeclManifest.lean` over the workspace's and run the bound generate command")
    rs = []
    for m in cfg.manifests:
        text = manifest_text(cfg, m)
        mine = list(rows_from_text(text, m.name))
        have = Counter(r.kind for r in mine)
        for kind, said in ROWS_SAID.findall(text):
            if have[kind] != int(said):
                raise ManifestError(f"{row_file(cfg, m)} says `# {kind} rows: {said}` and has {have[kind]} — cut short or edited by hand: run the bound generate command")
        rs += mine
    names, edges = Names(rs), defaultdict(set)
    for r in rs:
        if r.kind in ("uses", "proof"):
            for node in names.meant(r.module, r.name):
                edges[node].update(names.meant(r.module, r.extra))
    return rs, names, edges


def by_module(nodes):
    out = {}
    for m, n in sorted(nodes):
        out.setdefault(m, []).append(n)
    return out


def closure_start(cfg, index, names, target):
    """The declarations a target of `formal closure` starts from, as (declarations, a note or None, why it does not resolve or
    None).  A module is `Path.lean` or its name; a name that a declaration carries in full is that declaration, before a module
    of the same name; a shorter one is every declaration it can mean, in the named module under `Path.lean#name`; a field is
    its structure."""
    modules, reach, pub, priv, per_module = index
    of_module = lambda m: [node for node in names.nodes if node[0] == m]
    path, decl = TARGET_MODULE.match(target), TARGET_DECL.match(target)
    scope = None
    if decl or path:
        module = (decl.group(1)[:-len(".lean")] if decl else path.group(1)).replace("/", ".")
        if why := resolve_target(cfg, index, target):
            return [], None, why
        if path:
            return of_module(module), None, None
        name, scope = decl.group(2), module if module in modules else None
    else:
        name = target
        if name not in reach[None].get(name, ()):  # no declaration carries it in full
            if name in modules:
                return of_module(name), None, None
            if why := resolve_target(cfg, index, target):
                return [], None, why
    found = reach[scope].get(name, set()) | module_qualified(name, per_module if scope is None else {scope: per_module[scope]})
    found = [name] if name in found else sorted(found)
    start, note = [], None
    for n in found:
        here = [node for node in names.every.get(n, []) if scope in (None, node[0])]
        if not here:  # a structure's field, which the rows count with its structure
            struct = ".".join(name_parts(n)[:-1])
            here = [node for node in names.every.get(struct, []) if scope in (None, node[0])]
            if here:
                note = f"{n} is a field: read as its structure {struct}"
        start += here
    start = list(dict.fromkeys(start))
    if len(start) > 1:
        note = f"{target} is read as {len(start)} declarations: " + ", ".join(f"{n} ({m})" for m, n in start)
    return start, note, None if start else f"`{name}` is no counted declaration of the manifests"


def do_closure(cfg, targets, source, listed, outside, as_json):
    """`formal closure TARGET…`: everything the targets rest on, by statement, value and proof, and how much of the library lies
    outside it.  Exit 0; 1 for a target that does not resolve; 2 where it could not run: no target, a `--from` file that cannot
    be read, a manifest missing or with no proof rows."""
    targets = list(targets)
    if source:
        try:
            targets += [t.strip() for t in Path(source).read_text(encoding="utf-8").splitlines() if t.strip()]
        except (OSError, UnicodeDecodeError) as e:
            return pages_failure(as_json, f"COULD NOT CHECK: --from {source}: {e}", 2)
    if not targets:
        return pages_failure(as_json, "COULD NOT CHECK: closure takes a target or more, or --from FILE", 2)
    try:
        if gone := missing_manifest(cfg):
            raise ManifestError(gone)
        rs, names, edges = graph_rows(cfg)
    except ManifestError as e:
        return pages_failure(as_json, f"COULD NOT CHECK: {e}", 2)
    index, start, notes, failed = name_index(rs), [], [], []
    for t in targets:
        found, note, why = closure_start(cfg, index, names, t)
        start += found
        notes += [note] if note else []
        failed += [f"{t}: {why}"] if why else []
    if failed:
        if as_json:
            print(json.dumps({"ok": False, "problems": [{"msg": f} for f in failed]}, ensure_ascii=False))
        else:
            print("\n".join(f"formal closure: {f}" for f in failed))
        return 1
    seen, todo = set(), list(start)
    while todo:
        node = todo.pop()
        if node not in seen:
            seen.add(node)
            todo += edges.get(node, ())
    inside, out = by_module(seen), by_module(n for n in names.nodes if n not in seen)
    total, size = len(names.nodes), Counter(m for m, _ in names.nodes)
    if as_json:
        print(json.dumps({"ok": True, "targets": targets, "notes": notes, "declarations": len(seen), "of": total, "inside": inside, "outside": out},
                         ensure_ascii=False, indent=1))
        return 0
    for note in notes:
        print(note)
    print(f"closure of {len(targets)} target(s): {len(seen)} declaration(s) in {len(inside)} module(s), by statement, value and proof")
    for m, found in inside.items():
        print(f"  {m} — {len(found)} of its {size[m]}")
        for n in found if listed else ():
            print(f"    {n}")
    print(f"outside it: {total - len(seen)} declaration(s) of {total}")
    for m, found in out.items() if outside else ():
        for n in found:
            print(f"  {m} {n}")
    return 0


def do_unused(cfg, listed, as_json):
    """`formal unused`: the declarations no other declaration's statement, value or proof names.  Exit 0; 2 as `formal closure`."""
    try:
        if gone := missing_manifest(cfg):
            raise ManifestError(gone)
        rs, names, edges = graph_rows(cfg)
    except ManifestError as e:
        return pages_failure(as_json, f"COULD NOT CHECK: {e}", 2)
    named = {x for node, xs in edges.items() for x in xs if x != node}
    free = by_module(n for n in names.nodes if n not in named)
    count, total = sum(map(len, free.values())), len(names.nodes)
    if as_json:
        print(json.dumps({"ok": True, "declarations": total, "count": count, "unused": free}, ensure_ascii=False, indent=1))
        return 0
    size = Counter(m for m, _ in names.nodes)
    for m, found in free.items():
        print(f"{m} — {len(found)} of its {size[m]}")
        for n in found if listed else ():
            print(f"  {n}")
    print(f"{count} declaration(s) are named by no other, of {total}" + ("" if listed or not count else "; `--list` names them"))
    print("A declaration reads as unused here where it is named only by a document, by a finding's evidence, by a tactic or an attribute at elaboration, "
          "or from outside the roots, and where a proof closed by unfolding left no name of it.")
    print("This is where to look, not what to delete.")
    return 0


# --- the handoff check --------------------------------------------------------------------

OPEN_TAG = re.compile(r"<prompt\b[^>]*>")
OPEN_TAG_VALID = re.compile(r"<prompt session=(fresh|continue)>")
CLOSE_TAG = "</prompt>"
REGISTER_WARNING = re.compile(
    r"docstring[^.\n]*\b(meta-doc|record|log|internal register)\b|\b(meta-doc|internal register)[^.\n]*docstring",
    re.IGNORECASE)
REGISTER_PASTE = ("The records named above are sources to READ, not citations: a docstring renders verbatim into "
                  "the public artifact, so it cites the document's section and row ids — never a record or the log.")
BUNDLE_WORDS_WARNING = re.compile(
    r"docstrings?[^.\n]*\b(?:name|mention|carry)\b[^.\n]*\b(?:no|never)\b[^.\n]*\b(?:piece|bundle|landing|session)",
    re.IGNORECASE)
BUNDLE_WORDS_PASTE = ("The docstrings name no piece of any handoff, no bundle, no landing, no session and no record: a "
                      "public docstring describes the mathematics, so the hypotheses are hypotheses and the assembly is "
                      "a conditional theorem, never \"the sink\", \"the predecessors\" or \"a later session\".")
MULTI_BUNDLE = re.compile(r"Bundle shape:\s*(?:\*\*)?\s*(?:sink-first|sequential)", re.IGNORECASE)
REFUTE_LINE = re.compile(r"^\s*(?:\*\*)?Refute first:", re.M)
REFUTE_PASTE = ("Refute first: <the smallest parameters at which the commissioned statement is computed> — or "
                "`Refute first: not applicable — <review/refactor/bump>`")
PIECE = re.compile(r"\b(?:Piece|Target)\s+(\d+)\b")
BUNDLE_LINE = re.compile(r"^\s*(?:\*\*)?Bundle shape:", re.M)
BUNDLE_PASTE = ("Bundle shape: sink-first — sink <name>, predecessors <names> (or `Bundle shape: single piece`, "
                "or `Bundle shape: sequential — <why not sink-first>`)")
COMMISSION_LINE = re.compile(r"^\s*(?:\*\*)?Commissioned:(?:\*\*)?(.*?)(?:\n\s*\n|\Z)", re.M | re.S)
COMMISSION_NONE = re.compile(r"^\s*none\b", re.IGNORECASE)
# a backticked token: a «…» part whole, with any spaces inside it; a « that nothing closes is a character like another
TOKEN_BT = re.compile(r"`((?:«[^»`]*»|[^`\s«]|«(?![^»`]*»))+)`")
COMMISSION_PASTE = ("Commissioned: `<every declaration the prompt commissions, witnesses included>` — or "
                    "`Commissioned: none — <review/refactor/bump>`")


def commissioned_names(text):
    """The names a prompt's `Commissioned:` line lists; [] for `none`; None with no line."""
    m = COMMISSION_LINE.search(text)
    if not m:
        return None
    rest = m.group(1).strip()
    if COMMISSION_NONE.match(rest):
        return []
    return list(dict.fromkeys(TOKEN_BT.findall(rest)))


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def record_pattern(cfg):
    """What names a record as a source: a path under a records prefix, a record id, the log's or the
    registry's file name, or a reference key of the project's own form."""
    alts = [re.escape(p.rstrip("/")) + r"/[A-Za-z0-9_./-]*(?<![.-])" for p in cfg.records if p.strip("/")]
    if cfg.id_prefixes:
        alts.append(r"(?:" + "|".join(re.escape(p) for p in cfg.id_prefixes) + r")-\d{4,}(?!\w)")
    alts += [re.escape(n) + r"(?!\w)" for n in cfg.meta_names]
    alts += [f"(?:{k})" for k in cfg.key_patterns]
    return re.compile(r"(?<![\w.-])(" + "|".join(alts) + ")") if alts else re.compile(r"(?!)")


def check_handoff(text, cfg):
    """(problems, session) for one draft; raises ValueError with no prompt block at all."""
    opens = list(OPEN_TAG.finditer(text))
    if not opens:
        raise ValueError("no <prompt ...> block found in the input")
    problems = []
    if len(opens) > 1:
        problems.append("multiple opening tags (lines " + ", ".join(str(line_of(text, m.start())) for m in opens)
                        + "); a handoff is one block")
    tag = opens[0]
    m_valid = OPEN_TAG_VALID.fullmatch(tag.group(0))
    session = m_valid.group(1) if m_valid else None
    if not m_valid:
        problems.append(f"line {line_of(text, tag.start())}: opening tag is `{tag.group(0)}` — must be exactly "
                        "<prompt session=fresh> or <prompt session=continue> (the attribute is mandatory)")
    closes = [m.start() for m in re.finditer(re.escape(CLOSE_TAG), text)]
    if len(closes) > 1:
        problems.append("multiple closing tags (lines " + ", ".join(str(line_of(text, c)) for c in closes)
                        + "); a handoff is one block")
    close = closes[-1] if closes else -1
    if close < 0:
        problems.append("no closing </prompt> tag — the closing tag marks where the prompt ends")
        body = text[tag.end():]
    elif close < tag.end():
        problems.append("closing </prompt> appears before the opening tag")
        body = text[tag.end():]
    else:
        body = text[tag.end():close]
        if text[close + len(CLOSE_TAG):].strip():
            problems.append(f"line {line_of(text, close)}: content after </prompt> — the prompt is the turn's "
                            "FINAL output; nothing follows the closing tag")
    if session == "continue" and not re.search(r"session=continue\s*—", body):
        problems.append('session=continue but the body never states its reason clause ("session=continue — <why>", '
                        "one clause right after the title)")
    off = tag.end()
    for needle in cfg.banned:
        rx = r"\s+".join(map(re.escape, needle.split())) or re.escape(needle)
        rx = (r"(?<!\w)" if re.match(r"\w", needle.strip()) else "") + rx + (r"(?!\w)" if re.search(r"\w$", needle.strip()) else "")
        for m in re.finditer(rx, body, re.IGNORECASE):
            problems.append(f"line {line_of(text, off + m.start())}: mentions `{needle}` — a handoff never carries it "
                            "(formal.toml [handoff] banned)")
    meta = record_pattern(cfg)
    named = {m.group(1) for m in meta.finditer(body)}
    if named and not REGISTER_WARNING.search(body):
        first = next(meta.finditer(body))
        problems.append(f"line {line_of(text, off + first.start())}: names {', '.join(sorted(named))} as a source but "
                        "carries no docstring-register warning — a session cites what it was pointed at. Paste one "
                        f"sentence:\n          {REGISTER_PASTE}")
    # a path's FIRST segment only, `./` allowed: an absolute path, `~/…`, a URL and a path under another
    # directory are not under the project root by these names, and `../papers/` is the right form
    first = r"(?<![\w./~:\\-])(?:\./)?"
    if cfg.root_dirs and cfg.workspace_name.strip("./"):  # a workspace that is the root names them as they are
        root_rel = re.compile(first + r"(" + "|".join(re.escape(d) for d in cfg.root_dirs) + r")/")
        for m in root_rel.finditer(body):
            problems.append(f"line {line_of(text, off + m.start())}: root-relative path `{m.group(0)}…` — paths are "
                            f"relative to {cfg.workspace_name}/, write `../{m.group(1)}/…`")
    instr = cfg.instructions.name
    ws_prefixed = re.compile(first + re.escape(cfg.workspace_name.rstrip("/")) + r"/(?!" + re.escape(instr) + r")")
    for m in (ws_prefixed.finditer(body) if cfg.workspace_name.strip("./") else ()):
        problems.append(f"line {line_of(text, off + m.start())}: `{cfg.workspace_name}/`-prefixed path — the receiving "
                        f"session runs from {cfg.workspace_name}/; drop the prefix (only the closing \"per "
                        f"{cfg.workspace_name}/{instr}\" is exempt)")
    if not REFUTE_LINE.search(body):
        problems.append("no `Refute first:` line — the prover session's opening move is a computed refutation attempt at "
                        f"the smallest parameters, and the prompt names them. Paste one line:\n          {REFUTE_PASTE}")
    names = commissioned_names(body)
    if names is None:
        problems.append("no `Commissioned:` line — the landing looks every commissioned declaration up in the manifests "
                        f"(`formal handback --handoff DRAFT`), so the prompt lists them. Paste one line:\n          {COMMISSION_PASTE}")
    elif not names and not COMMISSION_NONE.match(COMMISSION_LINE.search(body).group(1).strip()):
        problems.append("the `Commissioned:` line names no backticked declaration and does not say `none — <why>`. "
                        f"Paste one line:\n          {COMMISSION_PASTE}")
    pieces = set(PIECE.findall(body))
    if len(pieces) >= 2 and not BUNDLE_LINE.search(body):
        problems.append(f"names {len(pieces)} pieces/targets but no `Bundle shape:` line — a multi-piece bundle lands "
                        f"its sink first with the predecessors as hypotheses, or says why not. Paste one line:\n          {BUNDLE_PASTE}")
    if (len(pieces) >= 2 or MULTI_BUNDLE.search(body)) and not BUNDLE_WORDS_WARNING.search(body):
        problems.append("a multi-piece bundle with no sentence keeping its own words out of the docstrings — a session "
                        f"writes what the prompt calls things. Paste one sentence:\n          {BUNDLE_WORDS_PASTE}")
    return problems, session


# --- the handback diff --------------------------------------------------------------------

WITNESS_SUFFIX = "_nonvacuous"
MIN_CONDITIONS = 2
BOUNDARY = re.compile(r"^\s*\*\*Boundar")
STATEMENT = re.compile(r"^\*\*(Proposition|Theorem|Lemma|Corollary|Definition|Remark) ([\d.]+[a-z]?)")
BOUNDARY_REACH = 40
# One part of a Lean name, as Lean reads it: a letter or `_`, then letters, digits, subscripts, `'`, `!` and `?`; or any text of one line in «…».
NAME_PART = r"(?:«[^»\n]*»|[^\W\d][\w'!?]*)"
SIGNATURE = re.compile(rf"\b(?:theorem|lemma|def|abbrev|structure|class|inductive|instance)\s+({NAME_PART}(?:\.{NAME_PART})*)")
WITNESS = re.compile(r"`([^`\s]+_nonvacuous)`")


def views(rs):
    public, private, fields, mods = set(), set(), set(), {}
    for r in rs:
        if r.kind == "decl":
            public.add(r.name)
        elif r.kind == "private":
            private.add(r.name)
        elif r.kind == "field":
            fields.add(r.name)
        elif r.kind == "module":
            mods[r.module] = r.extra
    return public, private - public, fields, mods


def module_of(rs):
    return {r.name: r.module for r in rs if r.kind in ("decl", "private", "field")}


def owed(rs, base_rows=None, min_conditions=MIN_CONDITIONS):
    """(owed, witnessed): theorems with `min_conditions`+ named conditions, split by whether a
    `<theorem>_nonvacuous` exists; with `base_rows`, only theorems absent from the base."""
    conds, names = defaultdict(list), set()
    for r in rs:
        if r.kind == "hypothesis":
            conds[r.name].append(r.extra)
        elif r.kind in ("decl", "private"):
            names.add(r.name)
    base = {r.name for r in base_rows if r.kind in ("decl", "private")} if base_rows else set()
    owed_list, witnessed = [], []
    for thm, cs in sorted(conds.items()):
        if len(cs) < min_conditions or (base_rows is not None and thm in base):
            continue
        (witnessed if thm + WITNESS_SUFFIX in names else owed_list).append((thm, cs))
    return owed_list, witnessed


def commission(text):
    names = commissioned_names(text)
    if names is not None:
        return names, "its Commissioned line"
    found = SIGNATURE.findall(text) + WITNESS.findall(text)
    return list(dict.fromkeys(found)), "declaration keywords and witnesses (no Commissioned line)"


def sort_commission(names, base_names, head_names):
    landed, existing, absent = [], [], []
    for n in names:
        if matches_in(n, head_names - base_names):
            landed.append(n)
        elif matches_in(n, head_names):
            existing.append(n)
        else:
            absent.append(n)
    return landed, existing, absent


def instantiations(new_names, base_public):
    """A new name `P_x` under an existing public `P` of the same namespace, longest prefix first."""
    generics = sorted(base_public, key=len, reverse=True)
    inst = defaultdict(list)
    for n in new_names:
        base = n.split(".")[-1]
        for g in generics:
            gb = g.split(".")[-1]
            if base.startswith(gb + "_") and n.rsplit(".", 1)[0] == g.rsplit(".", 1)[0]:
                inst[g].append(n)
                break
    return inst


STALE_TOLERANCE = 2.0  # seconds


def module_of_file(cfg, f, known):
    """The module a `.lean` path relative to the root holds: under a bound package's root, or, where no
    package binds it, under the workspace as `module_path` reads it, if the manifest knows the module."""
    if not f.endswith(".lean"):
        return None
    for root, pdir in cfg.packages.items():
        p_rel = pdir.relative_to(cfg.root).as_posix()
        prefix = "" if p_rel in ("", ".") else p_rel.rstrip("/") + "/"
        if f.startswith(prefix + root + "/") or f == prefix + root + ".lean":
            return f[len(prefix):-5].replace("/", ".")
    ws_rel = cfg.workspace.relative_to(cfg.root).as_posix()
    ws_prefix = "" if ws_rel in ("", ".") else ws_rel.rstrip("/") + "/"
    if f.startswith(ws_prefix) and (mod := f[len(ws_prefix):-5].replace("/", ".")) in known:
        return mod
    return None


def declares_nothing(text):
    """True for Lean text with no declaration line outside its comments, an anonymous instance counted —
    an umbrella of imports and guards, whose edits never change a manifest's rows."""
    return not any(DECL_ANY.match(ln) for ln in strip_comments(text).splitlines())


def stale_manifests(cfg, edited, known):
    """(manifest, newest edited file) for each manifest older than an edited module of its own package:
    a manifest owns the roots its module rows name, and a root no manifest names yet falls to the
    manifests of its package directory, else to every manifest.  A module already in the manifest whose
    file declares nothing (imports and guards) is left out."""
    owns = {}
    for m in cfg.manifests:
        try:
            owns[m] = {r.module.split(".")[0] for r in rows_from_text(m.read_text(encoding="utf-8"), m.name) if r.kind == "module"}
        except (OSError, ManifestError):
            owns[m] = set()
    newest = {}
    for f in edited:
        mod = module_of_file(cfg, f, known)
        # an umbrella of imports and guards, before the edit and after it: deleting a module's last
        # declaration leaves a file that declares nothing, and that edit changes the manifest
        if mod in known and declares_nothing((cfg.root / f).read_text(encoding="utf-8", errors="replace")):
            was = git(cfg, "show", f"HEAD:./{f}")
            if was.returncode == 0 and declares_nothing(was.stdout):
                continue
        root = mod.split(".")[0]
        owners = [m for m in cfg.manifests if root in owns[m]]
        if not owners and root in cfg.packages:
            owners = [m for m in cfg.manifests if any(cfg.packages.get(r) == cfg.packages[root] for r in owns[m])]
        t = (cfg.root / f).stat().st_mtime
        for m in owners or cfg.manifests:
            if m not in newest or t > newest[m][1]:
                newest[m] = (f, t)
    # a tolerance: git writes a stash or a checkout in path order, so the manifest may be a moment older
    return [(m, f) for m, (f, t) in newest.items() if m.is_file() and m.stat().st_mtime + STALE_TOLERANCE < t]


def git(cfg, *args):
    return subprocess.run(["git", *args], cwd=cfg.root, capture_output=True, encoding="utf-8", errors="replace")


def do_handback(cfg, base, handoff):
    handoff_text = None
    if handoff:
        try:
            handoff_text = Path(handoff).read_text(encoding="utf-8")
        except OSError as e:
            print(f"COULD NOT CHECK: unreadable handoff draft ({e})")
            return 2
    g = git(cfg, "rev-parse", "--verify", "--quiet", base)
    if g.returncode != 0:
        why = (g.stderr.strip().splitlines() or ["not a git repository, or no such revision"])[0]
        print(f"COULD NOT CHECK: {base} is not a revision of a git repository at {cfg.root} ({why})")
        return 2
    try:
        base_rows = rows_at(cfg, base)
        if not base_rows:
            print(f"COULD NOT CHECK: no manifest at {base}")
            return 2
        head_rows = list(rows(cfg))
    except ManifestError as e:
        print(f"COULD NOT CHECK: {e}")
        return 2
    ws_rel = cfg.workspace.relative_to(cfg.root).as_posix()
    known = {r.module for r in base_rows + head_rows if r.kind == "module"}
    untracked = [f for f in git(cfg, "ls-files", "--others", "--exclude-standard", "-z", "--", ws_rel).stdout.split("\0")
                 if f.endswith(".lean")]
    # the modules the manifest counts, edited since HEAD: a lakefile or a scratch file is not one
    edited = [f for f in git(cfg, "diff", "--name-only", "--relative", "-z", "HEAD", "--", ws_rel).stdout.split("\0") + untracked
              if (cfg.root / f).is_file() and module_of_file(cfg, f, known)]
    stale = stale_manifests(cfg, edited, known)
    if stale:
        print("COULD NOT CHECK: " + "; ".join(f"{m.relative_to(cfg.root).as_posix()} is older than {f}" for m, f in stale)
              + ", edited since HEAD — the manifest was not regenerated after the last change to its package, so it is "
              f"not the tree. Regenerate it ({cfg.generate or 'the command formal.toml binds in [manifest] generate'}) and run again.")
        return 2
    b_pub, b_priv, b_fld, b_mod = views(base_rows)
    h_pub, h_priv, h_fld, h_mod = views(head_rows)
    b_all, h_all = b_pub | b_priv, h_pub | h_priv
    h_module_of, b_module_of = module_of(head_rows), module_of(base_rows)
    new_pub, new_priv = sorted(h_pub - b_all), sorted(h_priv - b_all)
    removed = sorted(b_all - h_all)
    to_private, to_public = sorted(b_pub & h_priv), sorted(b_priv & h_pub)
    fld_add, fld_rm = sorted(h_fld - b_fld), sorted(b_fld - h_fld)
    mod_delta = {m: (b_mod.get(m), h_mod.get(m)) for m in set(b_mod) | set(h_mod) if b_mod.get(m) != h_mod.get(m)}
    inst = instantiations(new_pub, b_pub)
    helpers = sorted(n for ns in instantiations(new_priv, b_pub).values() for n in ns)  # counted, not listed
    # an axiom is new where it is among the new declarations or, the base manifest having the section, where the
    # base listed none of that name: against a base of an older generator every axiom it had would read new
    b_axioms = {r.name for r in base_rows if r.kind == "axiom"}
    base_old = bool(undeclared_axiom_section(cfg, base))
    new_axioms = sorted(n for n in {r.name for r in head_rows if r.kind == "axiom"}
                        if n not in b_axioms and (n not in b_all or not base_old))
    old_head = undeclared_axiom_section(cfg)
    print(f"handback: manifest {base} -> working tree ({len(b_all)} -> {len(h_all)} declarations, "
          f"{len(b_mod)} -> {len(h_mod)} modules)")

    def block(title, names):
        print(f"\n{title} ({len(names)}):")
        for n in names:
            print(f"  {n}  [{h_module_of.get(n) or b_module_of.get(n)}]" + ("  <- AXIOM" if n in new_axioms else ""))

    block("NEW PUBLIC", new_pub)
    block("NEW PRIVATE", new_priv)
    if new_axioms:
        print(f"\nNEW AXIOMS ({len(new_axioms)}) — a declared `axiom` raises no build warning and this command reads no proof; "
              "each is a new assumption, named in the log entry and held against the commission:")
        for n in new_axioms:
            print(f"  {n}  [{h_module_of.get(n) or b_module_of.get(n)}]")
    if old_head:
        print(f"\nAXIOMS not read: {', '.join(old_head)} has no `axiom` section line — the generator that wrote it predates it, "
              "so it carries no axiom row and a new `axiom` is not marked here: copy the land skill's scripts/DeclManifest.lean "
              f"over the workspace's and regenerate: {cfg.generate or 'the command formal.toml binds in [manifest] generate'}")
    if base_old and not old_head:
        print("\nAXIOMS in the base not read: the base manifest has no `axiom` section line, so an axiom among the new "
              "declarations is marked and one a declaration already in the base turned into is not; compare against a "
              "base regenerated with the current DeclManifest.lean for that")
    block("REMOVED", removed)
    if to_private or to_public:
        block("VISIBILITY public -> private", to_private)
        block("VISIBILITY private -> public", to_public)
    if fld_add or fld_rm:
        block("FIELDS added", fld_add)
        block("FIELDS removed", fld_rm)
    if inst or helpers:
        print(f"\nINSTANTIATIONS of an existing generic ({sum(len(v) for v in inst.values()) or '0 public'}) — a document boundary "
              "that says 'at X alone' is what these falsify:")
        for g, ns in sorted(inst.items()):
            print(f"  {g}")
            for n in ns:
                print(f"    <- {n}")
        if helpers:
            print(f"  and {len(helpers)} private name(s) of that shape, more likely helpers: {', '.join(helpers[:3])}"
                  + (", …" if len(helpers) > 3 else ""))
    if mod_delta:
        print(f"\nMODULE COUNTS changed ({len(mod_delta)}):")
        for m, (a, b) in sorted(mod_delta.items()):
            print(f"  {m}: {a} -> {b}")
    owed_new, witnessed_new = owed(head_rows, base_rows)
    print(f"\nJOINT-SATISFIABILITY WITNESSES: {len(owed_new)} new theorem(s) with {MIN_CONDITIONS}+ named conditions "
          f"and no `{WITNESS_SUFFIX}` sibling (owed, or the row says why not); {len(witnessed_new)} witnessed. Named "
          "conditions only — count the binders yourself for the rest.")
    for thm, cs in owed_new:
        print(f"  {thm}  ({', '.join(c.split('.')[-1] for c in cs)})")
    d = git(cfg, "diff", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", "-U0", base, "--", ws_rel)
    plus = minus = 0
    cur = ""
    for line in d.stdout.splitlines():
        if line.startswith("diff --git a/"):  # the file's header, a deleted file's included (its `+++` is /dev/null)
            cur = line.rsplit(" b/", 1)[-1]
        elif cur.endswith(".lean"):
            if line.startswith("+#guard_msgs"):
                plus += 1
            elif line.startswith("-#guard_msgs"):
                minus += 1
    for f in untracked:
        plus += sum(1 for ln in (cfg.root / f).read_text(encoding="utf-8", errors="replace").splitlines() if ln.startswith("#guard_msgs"))
    if untracked:
        print("\nUNTRACKED Lean file(s) — counted in the guard delta below, invisible to every `git diff` above, and "
              "unseen by the commit hooks until staged:")
        for f in untracked:
            print(f"  {f}")
    # the live total, counted as the delta is: the `#guard_msgs` lines of the workspace's Lean files after the
    # change, tracked and untracked, what git ignores left out
    live = git(cfg, "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", ws_rel).stdout.split("\0")
    total = sum(1 for f in dict.fromkeys(live) if f.endswith(".lean") and (cfg.root / f).is_file()
                for ln in (cfg.root / f).read_text(encoding="utf-8", errors="replace").splitlines() if ln.startswith("#guard_msgs"))
    print(f"\nGUARDS: +{plus} -{minus} since {base}; live total {total}. Where the project states a guard total, write "
          "that TOTAL, never 'N new guards'; the project's figure check lists the sites.")
    touched = {h_module_of.get(n) or b_module_of.get(n)
               for n in new_pub + new_priv + removed + to_private + to_public + fld_add + fld_rm}
    changed = git(cfg, "diff", "--name-only", "--relative", "-z", base, "--", ws_rel).stdout.split("\0") + untracked
    touched |= {module_of_file(cfg, f, known) for f in changed}
    touched.discard(None)
    citable = h_pub | h_fld
    lost = set(to_private) | set(removed) | set(fld_rm)
    touched_names = {n for n in h_all | b_all | h_fld | b_fld if (h_module_of.get(n) or b_module_of.get(n)) in touched}
    print(f"\nTOUCHED MODULES ({len(touched)}): {', '.join(sorted(touched)) or '-'}")
    sites, private_hits, moved, loose, words = [], [], [], defaultdict(list), defaultdict(list)
    all_modules = set(h_mod) | set(b_mod)
    reads, named = cite_reader(cfg, h_all | h_fld | b_all | b_fld, all_modules, h_all | h_fld), file_reader(cfg, all_modules)
    was_public, touched_endings = b_pub | b_fld, by_ending(touched_names)
    for path in expand_globs(cfg, cfg.scan):
        rel = path.relative_to(cfg.root)
        lines = document_lines(path, lean=True)
        named_whole = {(n, name) for n, name, _ in tex_names(path.read_text(encoding="utf-8", errors="replace"))} if path.suffix == ".tex" else set()
        for lineno, line in enumerate(lines, 1):
            cited = False
            for m in TOKEN_BT.finditer(line):
                tok = m.group(1)
                hits = touched_endings.get(tok, set())
                read = bool(hits) and (reads(tok) or (lineno, tok) in named_whole)
                if not hits or not read and not hits & (citable | was_public):  # a private name's last word: no document could cite it
                    continue
                # a word `formal cite` takes for no citation is a site only where its line names its module's file
                site = read or bool({h_module_of.get(n) or b_module_of.get(n) for n in hits}
                                    & {m for fm in CITE_FILE.finditer(line) for m in named(fm.group(1))})
                aside = False  # whether this place goes into NOT READ AS CITATIONS
                # judged over the touched readings alone, so an unrelated public name elsewhere sharing the
                # last component does not cover a cited declaration that went private or was removed
                gone = not (hits & (h_all | h_fld))
                if private_only(tok, h_all, h_priv) or (hits & lost and not hits & citable):
                    if gone and tok in cfg.upstream:  # left the manifests and is on `formal cite`'s allowlist: moved upstream
                        moved.append((str(rel), lineno, tok))
                        site = True  # the project lists it: a site with its boundary paragraph, whatever its shape
                    elif not read and not hits & lost:  # no citation, and nothing of it was lost here: a new private name beside a public field
                        pass
                    elif not read and not {h_module_of.get(n) or b_module_of.get(n) for n in hits & lost} & {m for fm in CITE_FILE.finditer(line) for m in named(fm.group(1))}:
                        loose[tok].append((str(rel), lineno, sorted(hits & lost)))
                        aside = True
                    else:
                        private_hits.append((str(rel), lineno, tok + (" (REMOVED)" if gone else "")))
                if site:
                    cited = True
                    cls = "row" if line.lstrip().startswith("|") else "BOUNDARY" if BOUNDARY.match(line) else "prose"
                    sites.append((str(rel), lineno, tok, cls))
                elif not aside:
                    words[tok].append((str(rel), lineno))
            st = STATEMENT.match(line)
            if cited and st:
                for k in range(lineno, min(lineno + BOUNDARY_REACH, len(lines))):
                    if BOUNDARY.match(lines[k]):
                        sites.append((str(rel), k + 1, f"boundary of {st.group(1)} {st.group(2)}", "BOUNDARY"))
                        break
                    if STATEMENT.match(lines[k]) and k > lineno:
                        break
    print(f"\nDOCUMENT SITES citing a touched module ({len(sites)}) — re-read each against the landed declaration's "
          "binders, the boundary paragraphs first:")
    by = defaultdict(list)
    for rel, ln, tok, cls in sites:
        by[(rel, cls)].append((ln, tok))
    for (rel, cls), items in sorted(by.items(), key=lambda kv: (kv[0][0], kv[0][1] != "BOUNDARY")):
        toks = ", ".join(f"{t}@{ln}" for ln, t in items[:12]) + (" …" if len(items) > 12 else "")
        print(f"  {rel} [{cls}] {len(items)}: {toks}")
    if words:
        print(f"\nWORDS THAT END A TOUCHED NAME ({len(words)}) — in backticks, read as no citation by formal cite; "
              "worth a look where the document means the declaration:")
        for tok, at in sorted(words.items()):
            print(f"  `{tok}` at {len(at)} place(s), the first {at[0][0]}:{at[0][1]}")
    if handoff_text is not None:
        names, source = commission(handoff_text)
        landed, existing, absent = sort_commission(names, b_pub | b_fld, citable)
        private = [n for n in absent if matches_in(n, h_priv)]
        absent = [n for n in absent if n not in private]
        print(f"\nCOMMISSION against the manifest ({len(names)} name(s), read from {source}):")
        print(f"  landed ({len(landed)}): {', '.join(landed) or '-'}")
        print(f"  PRIVATE ({len(private)}) — in the tree but not citable; a row never names one: {', '.join(private) or '-'}")
        print(f"  at {base} already ({len(existing)}): {', '.join(existing) or '-'}")
        print(f"  ABSENT ({len(absent)}) — name each in the log entry under what did not land as commissioned, "
              f"whatever the report says: {', '.join(absent) or '-'}")
    else:
        print("\nCOMMISSION not compared: pass --handoff <the emitted prompt's draft>.")
    if moved:
        print(f"\nMOVED UPSTREAM ({len(moved)}) — removed from the manifests and listed in [documents] upstream, "
              "so not a failure:")
        for rel, ln, tok in moved:
            print(f"  {rel}:{ln}: `{tok}`")
    if loose:
        print(f"\nNOT READ AS CITATIONS ({len(loose)}) — words in backticks that end the name of a declaration this landing removed or made private, "
              "and that `formal cite` takes for no citation; not a failure, and worth a look where the document means the declaration:")
        for tok, at in sorted(loose.items()):
            print(f"  `{tok}` at {len(at)} place(s), the first {at[0][0]}:{at[0][1]} — {', '.join(at[0][2][:3])}")
    if private_hits:
        print("\nFAIL: a document cites a name that is now private only, or removed:")
        for rel, ln, tok in private_hits:
            print(f"  {rel}:{ln}: `{tok}`")
        return 1
    print("\nhandback: report complete (no document cites a now-private or removed name)")
    return 0


# --- the read-back packet -----------------------------------------------------------------

DECL_KINDS = ("theorem", "lemma", "def", "abbrev", "structure", "class", "inductive", "instance", "opaque", "axiom")
DEF_LIKE = {"def", "abbrev", "structure", "class", "inductive", "opaque", "instance"}
MODIFIERS = r"(?:(?:public|private|protected|noncomputable|nonrec|unsafe|partial|scoped|local)\s+)*"
DECL_LINE = re.compile(r"^(?:@\[[^\]]*\]\s+)?" + MODIFIERS + r"(" + "|".join(DECL_KINDS) + r")\s+(?:\{[^}]*\}\s+)?([^\s:(\[{]+)")
DECL_ANY = re.compile(r"^(?:@\[[^\]]*\]\s+)?" + MODIFIERS + r"(?:" + "|".join(DECL_KINDS) + r")\b")  # an anonymous instance too
SCOPE_LINE = re.compile(
    r"^(?:namespace|section|end\b|noncomputable section|variable|open\b|universe|"
    r"(?:local |scoped )?(?:notation|infix|infixl|infixr|prefix|postfix|macro|macro_rules|syntax)|attribute \[local)")
MODIFIER_ABOVE = re.compile(r"^(?:@\[.*\]\s*$|(?:omit|include|set_option|open)\b.*\bin\s*$)")
OPEN_BRACKETS, CLOSE_BRACKETS = "([{⟨⦃", ")]}⟩⦄"
# a manifest the generator wrote with its `uses` section: a row of it, or the header line that says it was written
USES_ROWS = re.compile(r"^(?:uses\s|#\s*uses rows:)", re.M)
# likewise a manifest the generator wrote with its `proof` section, and one with its `axiom` section
PROOF_ROWS = re.compile(r"^(?:proof\s|#\s*proof rows:)", re.M)
AXIOM_ROWS = re.compile(r"^(?:axiom\s|#\s*axiom rows:)", re.M)
NAMESPACE_LINE = re.compile(r"^namespace\s+(\S+)")
SECTION_LINE = re.compile(r"^(?:@\[[^\]]*\]\s*)?(?:(?:public|private|noncomputable)\s+)*section\b")
END_LINE = re.compile(r"^end\b")
WHERE_LINE = re.compile(r"^where\b")
IDENT_AFTER = r"(?![\w'.!?\u2080-\u209f])"  # no identifier character follows


LITERAL = re.compile(r'"(?:\\.|[^"\\])*"|«[^»\n]*»|(?<![\w.\'])\'(?:\\[^\']+|[^\\\'\n])\'')
SPAN_START = re.compile(r"[-/\"«']")


def comment_spans(text):
    """The (start, end) of each comment, as Lean reads them: a block comment nests, a line comment runs to
    its line's end, and a `--` or `/-` inside a string, a character literal or a «quoted» name is the literal's."""
    i, n = 0, len(text)
    while i < n:
        if text.startswith("/-", i):
            start, depth, i = i, 1, i + 2
            while i < n and depth:
                if text.startswith("/-", i):
                    depth, i = depth + 1, i + 2
                elif text.startswith("-/", i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
            yield start, i
        elif text.startswith("--", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            yield i, j
            i = j
        else:
            m = LITERAL.match(text, i)
            if m:
                i = m.end()
            else:  # on to the next character a comment or a literal can open with
                nxt = SPAN_START.search(text, i + 1)
                i = nxt.start() if nxt else n


def strip_comments(text):
    """The text without its comments, and without the blanks before a line comment."""
    out, pos = [], 0
    for start, end in comment_spans(text):
        piece = text[pos:start]
        out.append(piece.rstrip(" \t") if text.startswith("--", start) else piece)
        pos = end
    return "".join(out) + text[pos:]


class Reader:
    """The read-back builder over one project's bindings and manifests."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.names, self.instances, self.uses = {}, {}, {}
        old = [m.name for m in cfg.manifests if USES_ROWS.search(manifest_text(cfg, m)) is None]
        if old:
            raise ManifestError(
                f"{', '.join(old)} has no `uses` section — the generator that wrote it predates it, and a read-back packet "
                f"follows those rows: copy the land skill's scripts/DeclManifest.lean over the workspace's and regenerate: "
                f"{cfg.generate or 'the command formal.toml binds in [manifest] generate'}")
        for r in rows(cfg):
            if r.kind in ("decl", "private"):
                self.names[r.name] = r.module
            elif r.kind == "instance":
                self.instances.setdefault(r.name, set()).add(r.extra)
            elif r.kind == "uses":  # the project declarations a statement refers to, as Lean elaborated it
                self.uses.setdefault(r.name, {})[r.extra] = None
        self.instances = {n: sorted(cs) for n, cs in self.instances.items()}
        self.uses = {n: list(cs) for n, cs in self.uses.items()}
        self._files, self._comments = {}, {}

    def resolve(self, tok, prefer_module=None):
        hits = {n for n in self.names if n == tok or n.endswith("." + tok) or n.split(".")[-1] == tok}
        if prefer_module:
            same = {n for n in hits if self.names[n] == prefer_module}
            if same:
                return same
        return hits

    def resolve_target(self, tok):
        """A named declaration: exact, module-qualified (`module_qualified`), or a bare name resolving in ONE module;
        a bare name in several modules is refused as ambiguous."""
        if tok in self.names:
            return {tok}, None
        if "." in tok:
            by_module = defaultdict(set)
            for n, m in self.names.items():
                by_module[m].add(n)
            hits = module_qualified(tok, by_module)
            if hits:
                return hits, None
        hits = self.resolve(tok)
        if len({self.names[n] for n in hits}) > 1:
            return set(), (f"{tok} (ambiguous across modules: " + ", ".join(sorted(hits))
                           + " — name it by module, as `Module.name`, or by its qualified name)")
        return hits, None

    def file_lines(self, path):
        if path not in self._files:
            self._files[path] = path.read_text(encoding="utf-8").split("\n")
        return self._files[path]

    def comment_lines(self, path):
        if path not in self._comments:
            text = "\n".join(self.file_lines(path))
            bad = set()
            for start, end in comment_spans(text):
                if text.startswith("/-", start):
                    bad.update(range(text.count("\n", 0, start), text.count("\n", 0, end) + 1))
            self._comments[path] = bad
        return self._comments[path]

    @staticmethod
    def find_decl(lines, qname, in_comment=frozenset()):
        stack, by_last = [], []
        base = qname.split(".")[-1]
        for i, ln in enumerate(lines):
            if i in in_comment:
                continue
            if m := NAMESPACE_LINE.match(ln):
                stack.append(m.group(1).split("."))
                continue
            if SECTION_LINE.match(ln) or ln.startswith("mutual"):
                stack.append([])
                continue
            if END_LINE.match(ln):
                if stack:
                    stack.pop()
                continue
            m = DECL_LINE.match(ln)
            if not m:
                continue
            declared = m.group(2)
            full = (declared[len("_root_."):] if declared.startswith("_root_.")
                    else ".".join([c for part in stack for c in part] + [declared]))
            if full == qname:
                return i, m.group(1)
            if declared.split(".")[-1] == base:
                by_last.append((i, m.group(1)))
        # no exact match: the last component stands for it only when one declaration of the file has it,
        # never the first of several, which would put another statement under the target's name
        return by_last[0] if len(by_last) == 1 else (None, None)

    @staticmethod
    def cut_at_top_level_assign(text):
        # the proof starts at the first depth-0 `:=` that no `let`, `letI`, `have` or `haveI` of the statement, at depth 0, still
        # waits for.  The keyword list is a heuristic: no manifest row says where a statement ends.
        def ident(ch):
            return ch.isalnum() or ch in "_'.!?" or "\u2080" <= ch <= "\u209f"

        depth, pending, i = 0, 0, 0
        while i < len(text) - 1:
            c = text[i]
            if c in '"«' and (lit := LITERAL.match(text, i)):  # a string or a quoted name is no keyword and no bracket
                i = lit.end()
                continue
            if c in OPEN_BRACKETS:
                depth += 1
            elif c in CLOSE_BRACKETS:
                depth = max(0, depth - 1)
            elif depth == 0 and text[i] == ":" and text[i + 1] == "=":
                if not pending:
                    return text[:i].rstrip()
                pending -= 1
            elif depth == 0 and c in "lh" and (i == 0 or not ident(text[i - 1])):
                for kw in ("letI", "haveI", "let", "have"):
                    j = i + len(kw)
                    if text.startswith(kw, i) and (j >= len(text) or not ident(text[j])):
                        pending += 1
                        i = j - 1
                        break
            i += 1
        return text

    @staticmethod
    def cut_at_match_arms(text):
        lines = text.split("\n")
        for i, ln in enumerate(lines[1:], start=1):
            if ln.lstrip().startswith("| "):
                return "\n".join(lines[:i]).rstrip()
        return text

    def source_block(self, lines, i, kind):
        start = i
        while start > 0:
            above = lines[start - 1].strip()
            if above.endswith("-/"):
                k = start - 1
                while k > 0 and not lines[k].lstrip().startswith(("/--", "/-!", "/-")):
                    k -= 1
                if MODIFIER_ABOVE.match(lines[k - 1].strip()) if k > 0 else False:
                    start = k
                    continue
                break
            if MODIFIER_ABOVE.match(above):
                start -= 1
                continue
            break
        j = i + 1
        while True:
            while j < len(lines) and (lines[j].strip() == "" or lines[j][0] in " \t"):
                j += 1
            if j < len(lines) and WHERE_LINE.match(lines[j]):  # Lean's usual `where`, at column 0, belongs to the declaration
                j += 1
                continue
            break
        body = lines[start:j]
        while body and body[-1].strip() == "":
            body.pop()
        text = strip_comments("\n".join(body))
        if kind in ("theorem", "lemma"):
            text = self.cut_at_match_arms(self.cut_at_top_level_assign(text))
            text += "\n  -- (proof omitted: the statement is what is read back)"
        return text, start

    def helper_parent(self, lines, path, qname):
        """The declaration `P` whose block declares `qname` = `P.h` as a `where` helper or a `let rec`, or None.
        The match is on the source's text, a heuristic: no manifest row says where a helper is declared.  A theorem's
        block is cut at its proof, so a helper of a proof is never found here."""
        parent, _, h = qname.rpartition(".")
        if not parent or not h or self.names.get(parent) != self.names.get(qname):
            return None
        j, kind = self.find_decl(lines, parent, self.comment_lines(path))
        if j is None:
            return None
        text, _ = self.source_block(lines, j, kind)
        name = re.escape(h) + IDENT_AFTER
        where = re.search(r"\bwhere\b", text)
        if where and re.search(r"^[ \t]*(?:where\b[ \t]*)?" + name, text[where.end():], re.M):
            return parent
        if re.search(r"\blet\s+rec\s+" + name, text):
            return parent
        return None

    @staticmethod
    def scope_lines(lines, upto, in_comment=frozenset()):
        out, k = [], 0
        while k < upto:
            ln = lines[k]
            if k not in in_comment and SCOPE_LINE.match(ln) and not re.search(r"\bin\s*$", ln):
                block = [ln]
                k2 = k + 1
                while k2 < upto and lines[k2].strip() and lines[k2][0] in " \t" and k2 not in in_comment:
                    block.append(lines[k2])
                    k2 += 1
                out.append((k + 1, strip_comments("\n".join(block))))
                k = k2
            else:
                k += 1
        return out

    def build(self, targets, depth):
        """The packet's parts: the sections, what could not be resolved, the names the depth bound cut, the theorems a
        statement names, and the declarations used that have no source line of their own.  What a block refers to is
        read from the manifests' `uses` rows, to the depth; the source is read only to show each block."""
        sections, missing, cut, theorems_named, unshown = OrderedDict(), [], OrderedDict(), OrderedDict(), OrderedDict()
        inside = OrderedDict()  # a `where` or `let rec` helper -> the declaration whose block declares it
        queue = [(t, 0, None) for t in targets]

        def follow(qname, d):
            for n2 in self.uses.get(qname, ()):
                if n2 == qname or n2 in sections:
                    continue
                if n2 not in self.names:
                    if not any(m.startswith(n2 + " ") for m in missing):
                        missing.append(f"{n2} (used by `{qname}`, and in no manifest — regenerate the manifest of its package)")
                elif d + 1 > depth:
                    if not declared_in_shown(n2, d + 1):
                        cut.setdefault(n2, qname)
                else:
                    queue.append((n2, d + 1, qname))

        def declared_in_shown(n2, d2):
            """A helper of a declaration already shown is shown with it, whatever the depth bound says."""
            parent = n2.rpartition(".")[0]
            if n2 in inside or parent not in sections:
                return n2 in inside
            path = module_path(self.cfg, self.names[n2])
            if not path.is_file() or self.find_decl(self.file_lines(path), n2, self.comment_lines(path))[0] is not None:
                return False
            if self.helper_parent(self.file_lines(path), path, n2) != parent:
                return False
            inside[n2] = parent
            follow(n2, d2)
            return True

        while queue:
            tok, d, user = queue.pop(0)
            if d == 0:
                hits, why = self.resolve_target(tok)
            else:
                hits, why = ({tok} if tok in self.names else set()), None
            if not hits:
                missing.append(why or tok)
                continue
            for qname in sorted(hits):
                if qname in sections or qname in inside:
                    continue
                module = self.names[qname]
                path = module_path(self.cfg, module)
                if not path.is_file():
                    missing.append(f"{qname} (no file for {module})")
                    continue
                lines = self.file_lines(path)
                i, kind = self.find_decl(lines, qname, self.comment_lines(path))
                if i is None:
                    parent = self.helper_parent(lines, path, qname)
                    if parent:  # a `where` helper or a `let rec`: shown with the declaration it is declared in
                        inside[qname] = parent
                        if parent not in sections and not any(t == parent and td <= d for t, td, _ in queue):
                            queue.append((parent, d, qname))
                        follow(qname, d)
                    elif d > 0:  # an instance Lean named, a derived one: used, and no line of the source is its own
                        unshown.setdefault(qname, f"{path.relative_to(self.cfg.root)}")
                    else:
                        missing.append(f"{qname} (declaration line not found in {path.name})")
                    continue
                if d > 0 and kind not in DEF_LIKE:
                    theorems_named[qname] = f"{path.relative_to(self.cfg.root)}:{i + 1}"
                    continue
                text, start = self.source_block(lines, i, kind)
                scope = self.scope_lines(lines, start, self.comment_lines(path))
                sections[qname] = {"module": module, "file": str(path.relative_to(self.cfg.root)), "line": start + 1,
                                   "kind": kind, "text": text, "depth": d, "scope": scope,
                                   "instances": self.instances.get(qname, []) if d == 0 else [], "inside": []}
                follow(qname, d)
        more = True
        while more:  # a helper cut where its parent was not yet shown, the parent shown later: shown with it all the same
            more = False
            for n in list(cut):
                if declared_in_shown(n, depth + 1):
                    cut.pop(n, None)
                    more = True
        for n, parent in inside.items():
            cut.pop(n, None)
            unshown.pop(n, None)
            if parent in sections:
                sections[parent]["inside"].append(n)
            else:  # its parent was never shown: the name goes where an unlocated one goes
                unshown.setdefault(n, f"{module_path(self.cfg, self.names[n]).relative_to(self.cfg.root)}")
        for n in list(cut):
            if n in sections:
                del cut[n]
        for n in list(unshown):
            if n in sections:
                del unshown[n]
        return sections, missing, cut, theorems_named, unshown


HEADER = """# Read-back packet

You are reading Lean 4 declarations COLD. Read this packet and nothing else: do not open the
project's documents, its records, or any `.lean` file. For EACH declaration under
"Declarations to read back", write out in plain prose what it literally asserts:

* every binder and its role — universally quantified, existentially quantified, a hypothesis
  (name it and say what it requires), or an instance/typeclass argument — including the
  section `variable`s in scope (read the `namespace`/`section`/`end` lines to see nesting);
* the conclusion, exactly as strong as written (an `∃` is an `∃`; `≤` is not `<`; a
  constant given by `∃` is not computed);
* what is NOT claimed by the statement as written.

Where a name has no definition in this packet, write "as defined elsewhere" and read it by
its use only. Do not guess what a document might say; write what the Lean says.

## Limits of this packet (read before trusting it)

Which declarations a block refers to is read from the compiled project, not from the text: the
manifests' `uses` rows list, for each declaration, the project declarations its elaborated statement
refers to (a definition's value too), with a structure projection `x.f`, an inherited field, dot
notation, an instance and a notation all resolved by Lean to the declaration they stand for, and an
upstream name never listed. What is SHOWN is source text: scope lines are shown in FILE ORDER (every `variable`,
`open`, notation and `namespace`/`section`/`end` line preceding the declaration), each line of
a file once: a later block prints only the ones after those already shown, up to its own
declaration. The reader decides which `variable`s are in scope from the nesting and the line
numbers, a line after a declaration's own being out of its scope. Docstrings and
comments are stripped on purpose. Theorem proofs are cut at `:=`, and a theorem's proof refers to
nothing here: only its statement does. Definitions are included to depth {depth}; names cut by that
bound and theorems named by a statement are listed, not shown, and so is a declaration used that has
no line of the source of its own (an instance Lean named, a derived one). The declarations to read
back themselves are named by module or qualified name when the bare name lives in more than one
module. Upstream names (the prover's libraries) are never shown. Where a
declaration's instance-implicit binders are listed by class (from the manifest, not derived
here), that is a restatement of what the `[…]` binders already show — not a tier, and not a
claim about which binders are mathematics versus encoding.
"""


def render(sections, missing, cut, theorems_named, unshown, depth):
    out = [HEADER.format(depth=depth)]
    roots = [n for n, s in sections.items() if s["depth"] == 0]
    deps = [n for n, s in sections.items() if s["depth"] > 0]
    scoped = {}  # file -> the last scope line shown from it

    def emit_scope(s):
        last = scoped.get(s["file"])
        lines = [(ln, txt) for ln, txt in s["scope"] if last is None or ln > last]
        if not lines:
            return
        scoped[s["file"]] = lines[-1][0]
        out.append(f"Scope lines preceding it in `{s['file']}`, " + ("in file order" if last is None else f"after line {last}, where the ones shown above stop") + ":\n\n```lean")
        for ln, txt in lines:
            out.append(f"-- line {ln}\n{txt}")
        out.append("```\n")

    def emit_inside(s):
        if s["inside"]:
            out.append("Declared inside it: " + ", ".join(f"`{h}`" for h in sorted(s["inside"])) + "\n")

    out.append("## Declarations to read back\n")
    for n in roots:
        s = sections[n]
        out.append(f"### `{n}` — {s['file']}:{s['line']} ({s['kind']})\n")
        emit_inside(s)
        emit_scope(s)
        if s["instances"]:
            out.append("Instance binders, from the manifest (classes present; not a tier — see the packet's own "
                       "instructions above): " + ", ".join(f"`{c}`" for c in s["instances"]) + "\n")
        out.append(f"```lean\n{s['text']}\n```\n")
    out.append("## Project-local definitions the statements name\n")
    if not deps:
        out.append("(none resolved)\n")
    for n in deps:
        s = sections[n]
        out.append(f"### `{n}` — {s['file']}:{s['line']} ({s['kind']}, depth {s['depth']})\n")
        emit_inside(s)
        emit_scope(s)
        out.append(f"```lean\n{s['text']}\n```\n")
    if cut:
        out.append("## Named but not shown (beyond the depth bound)\n")
        out.append(", ".join(f"`{n}`" for n in cut) + "\n")
    if unshown:
        out.append("## Used, with no source line of their own (listed, not shown)\n")
        out.append("Declarations a statement refers to, in the manifests, that no line of their file declares by name — an "
                   "instance Lean named, a derived one. Read these by their use.\n")
        out.append("\n".join(f"* `{n}` — {where}" for n, where in unshown.items()) + "\n")
    if theorems_named:
        out.append("## Theorems a statement names (listed, not shown)\n")
        out.append("\n".join(f"* `{n}` — {where}" for n, where in theorems_named.items()) + "\n")
    if missing:
        out.append("## Could not resolve\n")
        out.append("\n".join(f"* {m}" for m in missing) + "\n")
    return "\n".join(out)


def do_readback(cfg, names, out, depth):
    try:
        reader = Reader(cfg)
    except ManifestError as e:
        print(f"COULD NOT CHECK: {e}")
        return 2
    sections, missing, cut, thms, unshown = reader.build(names, depth)
    text = render(sections, missing, cut, thms, unshown, depth)
    if out:
        Path(out).write_text(text, encoding="utf-8")
        print(f"readback: packet written to {out} — {len([s for s in sections.values() if s['depth'] == 0])} "
              f"declaration(s), {len([s for s in sections.values() if s['depth'] > 0])} definition(s), {len(cut)} cut "
              f"by depth, {len(missing)} unresolved")
    else:
        print(text)
    return 1 if missing else 0


# --- the documents' citations ---------------------------------------------------------------

CITE_IDENT = re.compile(r"^[A-Za-z][A-Za-z0-9_']*$")
CITE_PART = re.compile(rf"^{NAME_PART}$")
CITE_QUALIFIED = re.compile(rf"^({NAME_PART})\.((?:«[^»]*»|[\w.'!?])+)$")
CITE_FILE = re.compile(r"`((?:[\w.-]+/)*[\w.-]+)\.lean`")
HYPOTHESIS_NAME = re.compile(r"^h(?:[A-Z]|[a-z]{1,4}$)")


def cite_candidate(tok, endings):
    """A bare token shaped like a declaration name: four characters or more with an underscore or a case hump, and not a
    hypothesis binder's `h`-name.  One with a letter or a sign that is not ASCII's, `!`, `?` or «…» is a name only where one
    ends in it (`endings`, of `by_ending`), a document's own notation having that shape too (`η_chance`, `n_t!`)."""
    shaped = len(tok) >= 4 and not HYPOTHESIS_NAME.match(tok) and ("_" in tok or re.search(r"[a-z][A-Z]", tok) is not None)
    return shaped and bool(CITE_IDENT.match(tok) or CITE_PART.match(tok) and tok in endings)


def project_files(cfg):
    """The names of the files the project holds: git's list, the untracked ones git does not ignore among them, or the tree's where
    git answers nothing, a build's and a dependency's directories left out.  A workspace that is a repository of its own, a
    submodule or a clone, is asked too, since the project's list names none of its files."""
    ask = ["ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    r = git(cfg, *ask) if shutil.which("git") else None
    if r is None or r.returncode != 0:
        return {f.name for f in expand_globs(cfg, ["**/*"])}
    listed = r.stdout
    if cfg.workspace != cfg.root and (cfg.workspace / ".git").exists():
        # without the variables a hook runs under, which would name the outer repository
        env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
        listed += subprocess.run(["git", *ask], cwd=cfg.workspace, env=env, capture_output=True, encoding="utf-8", errors="replace").stdout
    return {f.rsplit("/", 1)[-1] for f in listed.split("\0") if f}


def cite_reader(cfg, names, modules, held):
    """`reads(tok)`: whether `formal cite` takes the backticked `tok` for a citation of the project's library, over the declarations and
    fields `names` and the modules: not a file name, not a name an allowlist of [documents] takes, a dotted name by its first component,
    a bare one by its shape (`cite_candidate`).  It does not look for a file of the project: the handback asks it only of a token a
    declaration ends in, at the base or now."""
    endings, held_endings, module_endings = by_ending(names), by_ending(held), by_ending(modules)
    segments = {c for n in names for c in name_parts(n)[:-1]} - cfg.ambiguous
    bases, module_bases = {name_parts(n)[-1] for n in names}, {m.split(".")[-1] for m in modules}
    allowed = set(cfg.retired) | set(cfg.open_targets) | set(cfg.notation) | set(cfg.upstream)
    bare_refs = module_bases | ({name_parts(n)[0] for n in held if len(name_parts(n)) > 1} - cfg.ambiguous)  # a module's or a namespace's own word

    def reads(tok):
        if tok.endswith(".lean"):
            return False
        qm = CITE_QUALIFIED.match(tok)
        if not qm:
            # `formal cite` resolves a module or a namespace before it asks an allowlist
            return cite_candidate(tok, endings) and (tok not in allowed or tok in bare_refs or tok in held_endings)
        first = qm.group(1)
        if tok in allowed and tok not in held:
            return False
        return ((first in segments or first in module_bases) and first not in cfg.ambiguous or first in bases
                or tok in module_endings)  # a module path written from below the root
    return reads


def tex_bare(text, verb=False, comments=False):
    """A LaTeX text without what LaTeX reads as no command, every line kept at its number: comments, the bodies of verbatim, lstlisting,
    minted and comment environments and of `\\iffalse`, what follows `\\end{document}`, and the code of `\\verb` and `\\lstinline`.
    `verb` keeps that inline code, `comments` the comments."""
    def drop(m):
        for opening, body in (("env", "body"), ("off", "hidden"), ("end", "tail")):
            if m[opening]:
                return m[opening] + "\n" * m[body].count("\n")
        if m["inline"]:
            return m[0] if verb else m["inline"] + m["mark"]
        return m[0] if comments or not m[0].startswith("%") else ""
    return re.sub(r"(?P<env>\\begin\{(?P<name>verbatim\*?|Verbatim|lstlisting|minted|comment)\})(?P<body>[\s\S]*?)(?=\\end\{(?P=name)\}|\Z)"
                  r"|(?P<off>\\iffalse(?![a-zA-Z]))(?P<hidden>[\s\S]*?)(?=\\fi(?![a-zA-Z])|\Z)"
                  r"|(?P<end>\\end\{document\})(?P<tail>[\s\S]*)"
                  r"|(?P<inline>\\(?:verb\*?|lstinline(?:\[[^\]\n]*\])?|mintinline(?:\[[^\]\n]*\])?\{[^{}\n]*\})(?P<mark>[^\sa-zA-Z{*\[]))[^\n]*?(?P=mark)"
                  r"|\\(?:url|href|path|nolinkurl)\{[^{}\n]*\}|\\[\s\S]|%[^\n]*", drop, text)


TEX_LEAN = re.compile(r"\\lean\s*\{([^{}]*)\}")
TEX_ENV = re.compile(r"\\(begin|end)\{([^}]*)\}")
TEX_CODE = re.compile(r"\\(?:verb\*?|lstinline(?:\[[^\]]*\])?|mintinline(?:\[[^\]]*\])?\{[^}]*\})([^\s\w{*\[])(.*?)\1|\\(?:texttt|lstinline(?:\[[^\]]*\])?|mintinline(?:\[[^\]]*\])?\{[^}]*\})\{((?:[^{}]|\{[^{}]*\})*)\}")


TEX_BREAK = re.compile(r"\\allowbreak(?![a-zA-Z])\s*(?:\{\})?|\\-")  # a place a name may break at, which prints nothing


def tex_names(text):
    """The declarations a LaTeX document names by leanblueprint's `\\lean{A, B}`, each (line, name, how): `ok` where the innermost
    environment it stands in is marked `\\leanok`, `upstream` where `\\mathlibok`, else `planned`, a statement not formalized yet.  A
    name holding a `#`, a macro's parameter, is none."""
    text, out, stack, spans = tex_bare(text), [], [], []
    for m in TEX_ENV.finditer(text):
        if m.group(1) == "begin":
            stack.append((m.group(2), m.end()))
        else:  # an environment opened and never closed, as in a macro's definition, holds no other open
            for i in range(len(stack) - 1, -1, -1):
                if stack[i][0] == m.group(2):
                    spans.append((stack[i][1], m.start(), m.group(2)))
                    del stack[i:]
                    break
    for m in TEX_LEAN.finditer(text):
        around = min((x for x in spans if x[0] <= m.start() < x[1] and x[2] != "document"), key=lambda x: x[1] - x[0], default=None)
        body, at = "", around[0] if around else 0
        for start, end, name in sorted(spans) if around else ():  # a proof's marks are its own, as are those of a statement inside this one
            if at <= start and end <= around[1] and (start, end) != around[:2] and (name == "proof" or TEX_LEAN.search(text, start, end)):
                body, at = body + text[at:start], end
        body += text[at:around[1]] if around else ""
        how = "upstream" if "\\mathlibok" in body else "ok" if "\\leanok" in body else "planned"
        for part in re.finditer(r"[^,\s]+", m.group(1)):
            if "#" in part.group(0):
                continue
            out.append((text.count("\n", 0, m.start(1) + part.start()) + 1, part.group(0).replace("\\_", "_"), how))
    return out


def document_lines(path, lean=False):
    """A document's lines as the citation readers take them: a Markdown one's as they stand, a LaTeX one's (`.tex`) as `tex_bare`
    leaves them, with its code (`\\texttt`, `\\verb`, `\\lstinline`, `\\mintinline`) between backticks and no other backtick, a quotation
    mark there; `lean`, the names of its `\\lean{…}` too."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix != ".tex":
        return text.splitlines()
    code = lambda m: "`" + re.sub(r"\\([_#$%&{}])", r"\1", TEX_BREAK.sub("", m.group(2) if m.group(1) else m.group(3))) + "`"
    bare = TEX_LEAN.sub(lambda m: "\n" * m.group(0).count("\n"), tex_bare(text, verb=True).replace("`", "'"))
    lines = [TEX_CODE.sub(code, line) for line in bare.split("\n")]
    for n, name, _ in tex_names(text) if lean else ():
        lines[n - 1] += f" `{name}`"
    return lines


def file_reader(cfg, modules):
    """`named(path)`: the modules a cited file, its path without `.lean`, could be: `A/B`, `Root/A/B`, or the module's own path from the
    project root, `ws/Root/A/B`.  The one rule `formal cite` and the handback share."""
    from_root = {}
    for m in modules:
        try:
            from_root[m] = module_path(cfg, m).relative_to(cfg.root).with_suffix("").as_posix()
        except ValueError:  # a package outside the project root
            pass

    def named(path):
        dotted = path.replace("/", ".")
        return {m for m in modules if m == dotted or m.endswith("." + dotted)} or {m for m in modules if from_root.get(m) == path}
    return named


def expand_globs(cfg, globs):
    """The files the globs name under the root, a build's or a dependency's directories left out."""
    out = set()
    for g in globs:
        parts = Path(g).parts
        k = next((i for i, part in enumerate(parts) if any(c in part for c in "*?")), len(parts))
        start, rx = cfg.root.joinpath(*parts[:k]), path_rx(g)
        if k == len(parts):
            out.update([start] if start.is_file() else [])
            continue
        # walked, not globbed: a `**` would otherwise descend into the dependencies a build keeps
        for dirpath, dirnames, filenames in os.walk(start):
            dirnames[:] = [d for d in dirnames if d not in PROBE_SKIP and not d.startswith(".")]
            for f in filenames:
                p = Path(dirpath) / f
                if rx.match(p.relative_to(cfg.root).as_posix()):
                    out.add(p)
    return sorted(out)


def do_cite(cfg, as_json=False):
    """The citations of the documents against the manifests; `as_json` prints one JSON document in the text's place (what
    resolved and to which declarations, what the allowlists took, the dotted tokens left unread because their namespace is in
    `[documents] ambiguous_namespaces`, the tokens read as files of the project, the drift, `ok`), with the text mode's exit code."""
    try:
        all_rows = list(rows(cfg))
    except ManifestError as e:
        if as_json:
            print(json.dumps({"resolved": [], "allowed": {}, "unread": [], "files": [], "drift": [{"where": "manifests", "msg": f"COULD NOT CHECK: {e}"}], "ok": False}, indent=2))
        else:
            print(f"COULD NOT CHECK: {e}")
        return 2
    mod_pool, decls, fields, public, private = defaultdict(set), set(), set(), set(), set()
    for r in all_rows:
        if r.kind == "module":
            mod_pool[r.module]
        elif r.kind in ("decl", "private", "field"):
            mod_pool[r.module].add(r.name)
            (fields if r.kind == "field" else decls).add(r.name)
            if r.kind == "decl":
                public.add(r.name)
            elif r.kind == "private":
                private.add(r.name)
    private -= public  # a name public somewhere has a public reading
    modules = set(mod_pool)
    namespaces = {name_parts(n)[0] for n in decls if len(name_parts(n)) > 1} - cfg.ambiguous
    all_segments = {c for n in decls for c in name_parts(n)[:-1]}  # a namespace segment at any depth of a name
    segments = all_segments - cfg.ambiguous
    bases = {name_parts(n)[-1] for n in decls | fields}
    endings, module_endings = by_ending(decls | fields), by_ending(modules)
    ending = lambda tok, pool: endings.get(tok, set()) & pool  # `matches_in`, looked up
    module_bases = {m.split(".")[-1] for m in modules}
    named = file_reader(cfg, modules)
    docs_rx = re.compile(cfg.docs_url) if cfg.docs_url else None
    ok, seen, drift, resolved, unread = defaultdict(int), defaultdict(set), [], [], []
    held, named_files = None, set()  # the project's file names, listed at the first dotted token that names no declaration

    def names_file(tok):  # `Host.md` beside a namespace `Host` is the file, where the project holds one of that name
        nonlocal held
        held = project_files(cfg) if held is None else held
        if tok in held:
            named_files.add(tok)
        return tok in held

    for name in sorted(cfg.retired):
        if matches_in(name, decls):
            drift.append(("formal.toml", f"`{name}` is bound as retired but is in the manifests — drop it from [documents] retired"))
    files = expand_globs(cfg, cfg.scan)
    if not files:
        msg = f"no document matches [documents] scan ({', '.join(cfg.scan)}), so the inventory the bindings name has rotted"
        if as_json:
            print(json.dumps({"resolved": [], "allowed": {}, "unread": [], "files": [], "drift": [{"where": "formal.toml", "msg": msg}], "ok": False}, indent=2))
        else:
            print(f"formal cite: FAIL — {msg}")
        return 1
    allowed = {t: k for k, ts in (("retired", cfg.retired), ("open target", cfg.open_targets), ("notation", cfg.notation),
                                  ("upstream", cfg.upstream)) for t in ts}

    def got(kind, tok, names):  # a citation that resolved, for `--json`: the document and line being read, the kind, the names
        resolved.append({"doc": rel, "line": lineno, "token": tok, "kind": kind, "declarations": sorted(names)})

    def visible_hits(tok, hits, where):
        if hits <= private:
            drift.append((where, f"`{tok}` resolves only to a private declaration, which a document cannot cite; cite a public one, or make it public"))

    for f in files:
        rel = f.relative_to(cfg.root).as_posix()
        for lineno, tok, how in tex_names(f.read_text(encoding="utf-8", errors="replace")) if f.suffix == ".tex" else ():
            where = f"{rel}:{lineno}"
            if tok in decls or tok in fields:
                ok["blueprint"] += 1
                got("blueprint", tok, [tok])
                visible_hits(tok, {tok} & decls, where)
            elif tok in allowed:
                seen[allowed[tok]].add(tok)
            elif how != "ok":
                seen["planned" if how == "planned" else "upstream"].add(tok)
            else:
                drift.append((where, f"`\\lean{{{tok}}}` is marked \\leanok and no declaration of the manifests has that name "
                                     "(a statement of Mathlib is marked \\mathlibok, or goes in [documents] upstream)"))
        for lineno, line in enumerate(document_lines(f), 1):
            where = f"{rel}:{lineno}"
            pool = set()
            for fm in CITE_FILE.finditer(line):
                hit = named(fm.group(1))
                if hit:
                    ok["file"] += 1
                    got("file", fm.group(0), hit)
                    for m in hit:
                        pool |= mod_pool[m]
                else:
                    drift.append((where, f"cited file {fm.group(1)}.lean is not a module of the tree"))
            for dm in docs_rx.finditer(line) if docs_rx else ():
                m = dm.group(1).replace("/", ".")
                if m in modules:
                    ok["docs-link"] += 1
                    got("docs-link", dm.group(0), [m])
                    pool |= mod_pool[m]
                else:
                    drift.append((where, f"an API-docs link names {m}, which is not a module of the tree — the link is dead"))
            for t in TOKEN_BT.finditer(line):
                tok = t.group(1)
                if tok.endswith(".lean"):
                    continue
                qm = CITE_QUALIFIED.match(tok)
                if qm and tok in allowed and tok not in decls | fields:
                    seen[allowed[tok]].add(tok)
                    continue
                # a dotted token scoped by a namespace segment of any depth, by a module's last component (`Module.name`), or a
                # module path written from below the root; a first component that is none of these is an upstream name, unread
                mods = module_endings.get(tok, set()) if qm else set()
                first = qm.group(1) if qm else None
                if qm and ((first in segments or first in module_bases) and first not in cfg.ambiguous or mods):
                    if tok in decls:
                        ok["qualified"] += 1
                        got("qualified", tok, [tok])
                        visible_hits(tok, ending(tok, decls), where)
                    elif tok in fields:
                        ok["field"] += 1
                        got("field", tok, [tok])
                    elif tok in modules:
                        ok["module-ref"] += 1
                        got("module-ref", tok, [tok])
                    elif mods:
                        ok["module-ref"] += 1
                        got("module-ref", tok, mods)
                    elif hits := endings.get(tok, set()) | module_qualified(tok, {m: mod_pool[m] for m in module_endings.get(".".join(name_parts(tok)[:-1]), ())}):
                        kind = "module-qualified" if tok not in endings else "decl-scoped" if first in bases else "namespaced"
                        ok[kind] += 1
                        got(kind, tok, hits)
                        visible_hits(tok, hits, where)
                    elif not names_file(tok):
                        drift.append((where, f"`{tok}` is scoped under `{first}`, a namespace or module of the manifests, but no declaration's name ends in it "
                                             "and no module of that name has such a declaration (an upstream name goes in [documents] upstream)"))
                    continue
                if qm and qm.group(1) in bases and tok not in cfg.upstream:
                    if tok in endings:
                        ok["decl-scoped"] += 1
                        got("decl-scoped", tok, endings[tok])
                        visible_hits(tok, endings[tok], where)
                    elif not names_file(tok):
                        drift.append((where, f"`{tok}` is scoped under `{qm.group(1)}`, a declaration of the manifests, but no name ends in it "
                                             "(an upstream name goes in [documents] upstream)"))
                    continue
                if qm and first in cfg.ambiguous and (first in all_segments or first in module_bases):
                    # scoped by a namespace or a module name the library shares with upstream: not read, and listed for `--json`
                    unread.append({"doc": rel, "line": lineno, "token": tok, "namespace": first})
                    continue
                if not cite_candidate(tok, endings):
                    continue
                if pool and (hit := ending(tok, pool)):
                    ok["module-scoped"] += 1
                    got("module-scoped", tok, hit)
                    visible_hits(tok, hit, where)
                elif hit := ending(tok, decls):
                    ok["global"] += 1
                    got("global", tok, hit)
                    visible_hits(tok, hit, where)
                elif hit := ending(tok, fields):
                    ok["field"] += 1
                    got("field", tok, hit)
                elif tok in module_bases or tok in namespaces:
                    ok["module-ref"] += 1
                    got("module-ref", tok, {m for m in modules if m.split(".")[-1] == tok or (tok in namespaces and m.split(".")[0] == tok)})
                elif tok in cfg.upstream:
                    seen["upstream"].add(tok)
                elif tok in cfg.notation:
                    seen["notation"].add(tok)
                elif tok in cfg.open_targets:
                    seen["open target"].add(tok)
                elif tok in cfg.retired:
                    seen["retired"].add(tok)
                else:
                    drift.append((where, f"`{tok}` is shaped like a declaration but resolves nowhere (the manifests, the modules, the allowlists of [documents])"))
    if as_json:
        print(json.dumps({"resolved": resolved, "allowed": {k: sorted(v) for k, v in sorted(seen.items())},
                          "unread": unread, "files": sorted(named_files), "drift": [{"where": w, "msg": m} for w, m in drift], "ok": not drift}, indent=2))
        return 1 if drift else 0
    print(f"formal cite: {len(files)} document(s) from {', '.join(cfg.scan)}; manifests: {len(decls)} declarations, {len(fields)} fields, "
          f"{len(modules)} modules, {len(private)} private only, namespaces {len(namespaces)}"
          + (f" (shared with upstream, not checked: {', '.join(sorted(cfg.ambiguous))})" if cfg.ambiguous else ""))
    kinds = ("module-scoped", "global", "qualified", "decl-scoped", "namespaced", "module-qualified", "field", "module-ref", "file", "docs-link") + (("blueprint",) if any(f.suffix == ".tex" for f in files) else ())
    print(f"resolved ({sum(ok.values())}): " + ", ".join(f"{k} {ok[k]}" for k in kinds))
    planned = seen.pop("planned", set())
    for k, toks in sorted(seen.items()):
        print(f"allowlisted, {k} ({len(toks)}): {', '.join(sorted(toks))}")
    if planned:
        print(f"planned, named by \\lean in no environment marked \\leanok ({len(planned)}): {', '.join(sorted(planned))}")
    if named_files:
        print(f"files of the project, not read as names ({len(named_files)}): {', '.join(sorted(named_files))}")
    if drift:
        print(f"\nDRIFT ({len(drift)}):")
        for where, msg in drift:
            print(f"  {where}: {msg}")
    print(f"\nformal cite: {'FAIL' if drift else 'OK'} — {sum(ok.values())} resolved, {sum(len(v) for v in seen.values())} allowlisted, "
          f"{len(drift)} drift" + (f", {len(planned)} planned" if planned else "") + "; a name is read as cited whatever the sentence says of it, so a document never names one to say it is absent")
    return 1 if drift else 0


# --- the documents' anchors ------------------------------------------------------------------

ANCHOR_KINDS = ["Theorem", "Proposition", "Lemma", "Definition", "Remark", "Corollary", "Fact", "Conjecture",
                "Example", "Claim", "Question", "Open problem"]
ANCHOR_ABBREV = {"Prop": "Proposition", "Cor": "Corollary", "Thm": "Theorem", "Def": "Definition", "Lem": "Lemma", "Rem": "Remark"}


def anchor_targets(path):
    """(numbered headings, appendix letters, {number: kinds}) of a document: its numbered headings
    (`## 3.`, `# 3 Title`, `## §3`), its appendix headings and its bold numbered statements."""
    headings, appendices, statements = set(), set(), defaultdict(set)
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if hm := re.match(r"^#{1,6}\s+§?(\d+(?:\.\d+)*)(?:[.\s]|$)", line):
            headings.add(hm.group(1))
        if am := re.match(r"^#{1,6}\s+Appendix(?:\s+([A-Z])\b)?", line):
            appendices.add(am.group(1) or "")
        if sm := re.match(r"^\*\*\*?(%s)\s+(\d+(?:\.\d+)+)\b" % "|".join(ANCHOR_KINDS), line):
            statements[sm.group(2)].add(sm.group(1))
    return headings, appendices, statements


def do_anchors(cfg):
    if not cfg.anchor_keys:
        print("COULD NOT CHECK: no citation key is bound in formal.toml's [anchors] (`Key = \"papers/x.md\"`)")
        return 2
    absent = [f"{k} = {p.relative_to(cfg.root).as_posix()}" for k, p in cfg.anchor_keys.items() if not p.is_file()]
    if absent:
        print(f"COULD NOT CHECK: [anchors] binds a document that does not exist: {', '.join(absent)}")
        return 2
    docs = {k: anchor_targets(p) for k, p in cfg.anchor_keys.items()}
    key = "|".join(re.escape(k) for k in sorted(docs, key=len, reverse=True))
    kind = "|".join(ANCHOR_KINDS + list(ANCHOR_ABBREV))
    # whitespace-tolerant throughout: a citation wraps across a docstring's lines
    section = re.compile(r"\[(%s)\]\s+(§\d[\d.]*(?:\s*[,–—-]\s*§\d[\d.]*)*)" % key)
    statement = re.compile(r"\[(%s)\]\s+(%s)\s+(\d+(?:\.\d+)+)" % (key, kind))
    riding = re.compile(r"\[(%s)\]\s+§(\d[\d.]*?)\.?,?\s+(%s)s?\s+(\d+(?:\.\d+)+)(?:\s+(?:and|to)\s+(\d+(?:\.\d+)+))?" % (key, kind))
    appendix = re.compile(r"\[(%s)\]\s+Appendix(?:\s+([A-Z])\b)?" % key)
    anykey = re.compile(r"\[(%s)\]" % key)
    ok, drift, bare, unbound = defaultdict(int), [], 0, 0
    files = expand_globs(cfg, cfg.anchor_scan)
    if not files:
        print(f"formal anchors: FAIL — no file matches [anchors] scan ({', '.join(cfg.anchor_scan)}), so the inventory the bindings name has rotted")
        return 1
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        rel = f.relative_to(cfg.root).as_posix()

        def at(pos):
            return f"{rel}:{text.count(chr(10), 0, pos) + 1}"

        def doc(k):
            return cfg.anchor_keys[k].relative_to(cfg.root).as_posix()

        claimed = set()
        for k in docs:  # a LaTeX document writes no number in its source
            if cfg.anchor_keys[k].suffix == ".tex":
                for m in re.finditer(r"\[%s\]\s+(§\d[\d.]*|(?:%s)s?\s+\d[\d.]*|Appendix(?:\s+[A-Z]\b)?)" % (re.escape(k), kind), text):
                    claimed.add(m.start())
                    drift.append(f"{at(m.start())}: [{k}] {' '.join(m.group(1).split()).rstrip('.')} — {doc(k)} is LaTeX, whose numbers "
                                 "are the typesetter's: cite its label, which is not checked")
        latex = set(claimed)
        for m in section.finditer(text):
            if m.start() in latex:
                continue
            claimed.add(m.start())
            for num in re.findall(r"§(\d[\d.]*)", m.group(2)):
                num = num.rstrip(".")
                if num in docs[m.group(1)][0]:
                    ok["section"] += 1
                else:
                    drift.append(f"{at(m.start())}: [{m.group(1)}] §{num} — no such numbered heading in {doc(m.group(1))}")
        for m in statement.finditer(text):
            if m.start() in latex:
                continue
            claimed.add(m.start())
            k, kd, num = m.group(1), ANCHOR_ABBREV.get(m.group(2), m.group(2)), m.group(3)
            have = docs[k][2].get(num, set())
            if kd in have:
                ok["statement"] += 1
            else:
                drift.append(f"{at(m.start())}: [{k}] {kd} {num} — " + (f"{doc(k)} numbers it {'/'.join(sorted(have))}" if have
                                                                       else f"no such numbered statement in {doc(k)}"))
        for m in riding.finditer(text):
            if m.start() in latex:
                continue
            k, kd = m.group(1), ANCHOR_ABBREV.get(m.group(3), m.group(3))
            for num in filter(None, (m.group(4), m.group(5))):
                if kd not in docs[k][2].get(num, set()):
                    drift.append(f"{at(m.start())}: [{k}] §{m.group(2)} {kd} {num} — no such numbered {kd} in {doc(k)}")
                elif num.split(".")[0] != m.group(2).split(".")[0]:
                    drift.append(f"{at(m.start())}: [{k}] §{m.group(2)} {kd} {num} — the statement is not in §{m.group(2)}")
                else:
                    ok["statement"] += 1
        for m in appendix.finditer(text):
            if m.start() in latex:
                continue
            claimed.add(m.start())
            apps = docs[m.group(1)][1]
            if (m.group(2) in apps) if m.group(2) else bool(apps):
                ok["appendix"] += 1
            else:
                drift.append(f"{at(m.start())}: [{m.group(1)}] Appendix {m.group(2) or ''} — no such appendix heading in {doc(m.group(1))}")
        bare += sum(1 for m in anykey.finditer(text) if m.start() not in claimed)
        unbound += sum(1 for ln in text.splitlines() if "§" in ln and not anykey.search(ln))
    print(f"formal anchors: {len(files)} file(s) from {', '.join(cfg.anchor_scan)}; keys {', '.join(sorted(docs))}; resolved "
          f"{ok['section']} section, {ok['statement']} statement, {ok['appendix']} appendix anchors")
    print(f"  not checked: {bare} bare [Key] citation(s) with no anchor; {unbound} line(s) with a § and no key")
    if drift:
        print(f"DRIFT ({len(drift)}):")
        for d in drift:
            print(f"  {d}")
    print(f"formal anchors: {'FAIL' if drift else 'OK'} — an anchor that resolves may still name another section than the one meant; "
          "a renumbering onto a live heading is caught by reading")
    return 1 if drift else 0


# --- the register of what ships --------------------------------------------------------------

def path_rx(pattern):
    """A path pattern as a regular expression: `**/` any directories, `*` and `?` within one; a pattern
    with no wildcard also names everything under it."""
    pattern = re.sub(r"^(?:\./)+", "", pattern)
    if pattern in ("", "."):
        return re.compile(r".*\Z")
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    if not any(c in pattern for c in "*?"):
        out = re.escape(pattern.rstrip("/")) + "(?:/.*)?"
    return re.compile(out + r"\Z")


# a file name with the declaration extension, path-qualified or bare: `Foo.lean`, `ALT/Foo.lean`
FILE_MENTION = re.compile(r"(?:[\w.-]+/)*\w[\w.-]*\.lean(?!\w)")


def outside_modules(d, rel):
    """The `.lean` files of a package directory outside the project root (a library required by path), each under
    `rel`, its path from the root with the `../` dropped as a mention's is: those its repository tracks, or where
    it is in none, those on disk, a build's directories left out either way."""
    g = subprocess.run(["git", "-C", str(d), "ls-files", "-z", "--", "."], capture_output=True, encoding="utf-8", errors="replace")
    files = (g.stdout.split("\0") if g.returncode == 0 else
             [f.relative_to(d).as_posix() for f in d.rglob("*.lean") if f.is_file()] if d.is_dir() else [])
    under = re.sub(r"^(?:\.\./)+", "", rel)
    return {f"{under}/{f}" if under not in ("", "..") else f for f in files if f.endswith(".lean") and ".lake" not in f.split("/")}


def package_modules(cfg):
    """{package directory: its modules}: the tracked `.lean` files under the package directories, each under
    the deepest one holding it, a build's directories left out; a directory outside the project root listed on
    its own (`outside_modules`); None where git cannot list the project's."""
    rel = {d: Path(os.path.relpath(d, cfg.root)).as_posix() for d in cfg.package_dirs}
    inside = {d: r for d, r in rel.items() if r != ".." and not r.startswith("../")}
    out = {d: set() if d in inside else outside_modules(d, r) for d, r in rel.items()}
    if not inside:
        return out
    g = git(cfg, "ls-files", "-z", "--", *inside.values())
    if g.returncode != 0:
        return None
    prefix = {d: "" if r == "." else r + "/" for d, r in inside.items()}
    for f in g.stdout.split("\0"):
        if not f.endswith(".lean") or ".lake" in f.split("/"):
            continue
        holders = [d for d in inside if f.startswith(prefix[d])]
        if holders:
            out[max(holders, key=lambda d: len(prefix[d]))].add(f)
    return out


def path_suffixes(files):
    """Every trailing run of path components of the files: `a/B/C.lean` gives `C.lean`, `B/C.lean`, `a/B/C.lean`."""
    out = set()
    for f in files:
        parts = f.split("/")
        out.update("/".join(parts[k:]) for k in range(len(parts)))
    return out


def files_class_hits(cfg, c, files, texts, modules):
    """(hits, problems) of a file class over the files it reads: each file name a line mentions that is no
    module of the class's packages, as a trailing run of a module's path, and that no allow expression
    matches as written: `^Average\\.lean$` allows a bare `Average.lean` and not `ALT/Ergodic/Average.lean`."""
    hits, problems, known = [], [], {}
    order = [(i, Path(os.path.relpath(d, cfg.root)).as_posix()) for i, d in enumerate(cfg.package_order)]
    for f in files:
        if c["packages"] is not None:
            pkgs = tuple(c["packages"])
        else:  # the file's own package and every package before it in the order
            own = [(len(r), i) for i, r in order if r == "." or f.startswith(r + "/")]
            if not own:
                problems.append(f"the class `{c['name']}` binds no packages, and its scope reaches {f}, which is under no "
                                "package directory of [workspace] package_order — bind `packages`")
                continue
            pkgs = tuple(cfg.package_order[:max(own)[1] + 1])
        if pkgs not in known:
            known[pkgs] = path_suffixes(m for d in pkgs for m in modules[d])
        if ".lean" not in texts[f]:
            continue
        for lineno, line in enumerate(texts[f].splitlines(), 1):
            for name in dict.fromkeys(FILE_MENTION.findall(line)):
                if (re.sub(r"^(?:\.\.?/)+", "", name) in known[pkgs]
                        or any(a.search(name) for a in c["allow"])):
                    continue
                hits.append(f"  {f}:{lineno}: [{c['name']}] `{name}` in: {line.strip()[:160]}")
    for d in c["packages"] or ():
        if not modules[d]:
            problems.append(f"the class `{c['name']}` names the package `{Path(os.path.relpath(d, cfg.workspace)).as_posix()}`, "
                            "which holds no tracked .lean file — the inventory it names has rotted")
    return hits, problems


def do_register(cfg):
    if not cfg.register_classes and not cfg.register_files:
        print("COULD NOT CHECK: no class is bound in formal.toml ([[register.class]] with a name and patterns, or [[register.files]])")
        return 2
    g = git(cfg, "ls-files", "-z", "--", *cfg.ship)
    if g.returncode != 0:
        print(f"COULD NOT CHECK: git ls-files failed at {cfg.root} ({(g.stderr.strip().splitlines() or ['not a git repository'])[0]})")
        return 2
    excluded = [path_rx(p) for p in cfg.ship_exclude]
    scope = [f for f in g.stdout.split("\0") if f and not any(rx.match(f) for rx in excluded) and (cfg.root / f).is_file()]
    if not scope:
        print(f"formal register: FAIL — the scope is empty: no tracked file under {', '.join(cfg.ship)} outside the excluded "
              "ones, so the inventory the bindings name has rotted")
        return 1
    sanctioned = [re.compile(s) for s in cfg.sanctioned]
    texts = {}
    for f in scope:
        data = (cfg.root / f).read_bytes()
        if b"\0" not in data:
            texts[f] = data.decode("utf-8", errors="replace")
    hits, rot, counts = [], [], []
    for c in cfg.register_classes:
        name = c.get("name", "unnamed class")
        flags = re.M | (0 if c.get("case", "insensitive") == "sensitive" else re.IGNORECASE)
        rx = re.compile("|".join(f"(?:{p})" for p in as_list(c.get("patterns", []))) or r"(?!)", flags)
        narrow = [path_rx(p) for p in as_list(c.get("scope", []))]
        files = [f for f in texts if not narrow or any(n.match(f) for n in narrow)]
        counts.append(f"{name} {len(files)}")
        if not files:
            rot.append(name)
            continue
        for f in files:
            # a line is a candidate only where it matches before the cut, so a file with no match is skipped whole
            if not rx.search(texts[f]):
                continue
            for lineno, line in enumerate(texts[f].splitlines(), 1):
                if not rx.search(line):
                    continue
                cut = line
                if c.get("strip", True):
                    for s in sanctioned:
                        cut = s.sub("", cut)
                if m := rx.search(cut):
                    hits.append(f"  {f}:{lineno}: [{name}] `{m.group(0)}` in: {line.strip()[:160]}")
    problems, modules = [], {}
    if cfg.register_files:
        modules = package_modules(cfg)
        if modules is None:
            print(f"COULD NOT CHECK: git ls-files failed at {cfg.root} under the workspace {cfg.workspace_name}")
            return 2
    for c in cfg.register_files:
        # no sanctioned cut: the cut is the vocabulary's, and a file name is allowed by the class's own expressions
        narrow = [path_rx(p) for p in c["scope"]]
        files = [f for f in texts if not narrow or any(n.match(f) for n in narrow)]
        counts.append(f"{c['name']} {len(files)}")
        if not files:
            rot.append(c["name"])
            continue
        h, p = files_class_hits(cfg, c, files, texts, modules)
        hits += h
        problems += p
    for name in rot:
        print(f"formal register: the class `{name}` reaches no shipped file — its scope has rotted")
    for p in problems:
        print(f"formal register: {p}")
    if hits:
        print(f"register leaks ({len(hits)}):")
        print("\n".join(hits))
    held = ("; modules per package: " + ", ".join(f"{Path(os.path.relpath(d, cfg.workspace)).as_posix()} {len(ms)}"
                                                  for d, ms in modules.items()) if modules else "")
    bad = hits or rot or problems
    print(f"formal register: {'FAIL' if bad else 'OK'} — {len(scope)} shipped file(s) ({len(texts)} text) under {', '.join(cfg.ship)}; "
          f"files per class: {', '.join(counts)}{held}; {len(hits)} hit(s)")
    return 1 if bad else 0


# --- the named conditions --------------------------------------------------------------------

HYPOTHESES_COVERAGE = ("named conditions only: a theorem with no row is not a theorem that assumes nothing, and a "
                       "modelling choice stays prose")


def conditions_of(rs):
    conds, module = defaultdict(set), {}
    for r in rs:
        if r.kind == "hypothesis":
            conds[r.name].add(r.extra)
            module[r.name] = r.module
    return conds, module


def read_baseline(path):
    conds = defaultdict(set)
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        p = s.split()
        if len(p) != 3:
            raise ManifestError(f"{path.name}:{lineno}: expected `<module> <theorem> <condition>`, got {s!r}")
        conds[p[1]]  # `-`: shipped with no named condition
        if p[2] != "-":
            conds[p[1]].add(p[2])
    return conds


def write_baseline(path, conds, module):
    """Every public declaration, one line per named condition, `-` for one with none: a declaration the
    file lists has shipped, and gaining a condition is a growth whether it had one or not."""
    lines = ["# The named conditions each public declaration carries (`-`: none): one listed here may not gain one.",
             "# `formal hypotheses --baseline FILE --update` locks a discharge in and never a growth.",
             "# " + HYPOTHESES_COVERAGE[0].upper() + HYPOTHESES_COVERAGE[1:] + "."]
    lines += [f"{module.get(t, '-')} {t} {c}" for t in sorted(conds) for c in (sorted(conds[t]) or ["-"])]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def do_hypotheses(cfg, base, baseline, update):
    if update and not baseline:
        print("formal hypotheses: --update needs --baseline FILE, the file it pins")
        return 2
    try:
        head = list(rows(cfg))
        conds, module = conditions_of(head)
        public = {r.name: r.module for r in head if r.kind == "decl"}
        # what a baseline pins: every public declaration, a condition-free one with none
        full = {t: conds.get(t, set()) for t in public}
        if not conds:
            print("formal hypotheses: INERT — the manifests carry no `hypothesis` row, so there is nothing to compare; "
                  "this is not a pass (the generator writes the rows: DeclManifest.lean)")
            return 0
        if baseline:
            path = Path(baseline)
            if not path.is_file():
                if update:
                    write_baseline(path, full, public)
                    print(f"formal hypotheses: baseline pinned at {baseline} — {len(conds)} theorem(s) with a named condition; {HYPOTHESES_COVERAGE}")
                    return 0
                print(f"formal hypotheses: INERT — no baseline at {baseline}; pin one with --update. {len(conds)} theorem(s) carry a named condition")
                return 0
            was, shipped, against = read_baseline(path), None, baseline
        else:
            if git(cfg, "rev-parse", "--verify", "--quiet", base).returncode != 0:
                print(f"COULD NOT CHECK: {base} is not a revision of a git repository at {cfg.root}")
                return 2
            base_rows = rows_at(cfg, base)
            if not base_rows:
                print(f"COULD NOT CHECK: no manifest at {base}")
                return 2
            was, _ = conditions_of(base_rows)
            shipped, against = {r.name for r in base_rows if r.kind == "decl"}, base
    except ManifestError as e:
        print(f"COULD NOT CHECK: {e}")
        return 2
    present = {r.name for r in head if r.kind == "decl"}
    # a theorem shipped at the base is one public there; against a baseline, one the baseline lists
    old = (lambda t: t in shipped) if shipped is not None else (lambda t: t in was)
    grew = [(t, c) for t in sorted(conds) if old(t) for c in sorted(conds[t] - was.get(t, set()))]
    new = [(t, conds[t]) for t in sorted(conds) if not old(t)]
    better = [(t, c) for t in sorted(was) if t in present for c in sorted(was[t] - conds.get(t, set()))]
    gone = sorted(t for t in was if t not in present)
    for t, c in grew:
        print(f"GREW     {t} gained the named condition `{c}`")
    for t, cs in new:
        print(f"new      {t} — not shipped at {against}; carries {', '.join(f'`{c}`' for c in sorted(cs))}")
    for t, c in better:
        print(f"better   {t} no longer carries `{c}`")
    for t in gone:
        print(f"gone     {t} is no longer a public theorem")
    if update:
        write_baseline(Path(baseline), {t: (cs & was[t]) if t in was else cs for t, cs in full.items()}, public)
        if grew:
            print(f"formal hypotheses: {len(grew)} growth(s) of a shipped theorem NOT pinned — a theorem gaining a condition is a "
                  "decision, stated in its statement and its rows; the discharges and the new theorems were pinned")
            return 1
        print(f"formal hypotheses: baseline re-pinned — {len(conds)} theorem(s); {HYPOTHESES_COVERAGE}")
        return 0
    print(f"formal hypotheses: {'FAIL' if grew else 'OK'} against {against} — {len(grew)} growth(s) of a shipped theorem, "
          f"{len(new)} new theorem(s), {len(better)} discharge(s), {len(gone)} gone; {HYPOTHESES_COVERAGE}")
    return 1 if grew else 0


def do_witnesses(cfg, base):
    try:
        head = list(rows(cfg))
        base_rows = None
        if base:
            if git(cfg, "rev-parse", "--verify", "--quiet", base).returncode != 0:
                print(f"COULD NOT CHECK: {base} is not a revision of a git repository at {cfg.root}")
                return 2
            base_rows = rows_at(cfg, base)
            if not base_rows:
                print(f"COULD NOT CHECK: no manifest at {base}")
                return 2
    except ManifestError as e:
        print(f"COULD NOT CHECK: {e}")
        return 2
    owed_list, witnessed = owed(head, base_rows)
    _, module = conditions_of(head)
    print(f"formal witnesses: {'theorems new since ' + base if base else 'the whole tree'} — {len(owed_list)} public theorem(s) with "
          f"{MIN_CONDITIONS}+ named conditions and no `<theorem>{WITNESS_SUFFIX}`; {len(witnessed)} with one")
    by = defaultdict(list)
    for thm, cs in owed_list:
        by[module.get(thm, "-")].append((thm, cs))
    for mod, items in sorted(by.items()):
        print(f"\n  [{mod}]")
        for thm, cs in items:
            print(f"    {thm}  ({len(cs)}: {', '.join(c.split('.')[-1] for c in cs)})")
    print(f"\nformal witnesses: a report, not a gate — named conditions only, so a theorem absent here is neither witnessed nor "
          "free of assumptions, and a witness is found by its name alone")
    return 0


# --- check and init -------------------------------------------------------------------------

def do_check(cfg, as_json=False):
    """The check's lines and exit code, 1 where a problem was found; `as_json` prints one JSON document in their place:
    `ok`, the `problems` (each a `msg`), `warnings` (the check has none) and `coverage`, what the closing line counts."""
    problems = []
    if not cfg.workspace.is_dir():
        problems.append(f"workspace {cfg.workspace_name}/ is not a directory")
    if not cfg.instructions.is_file():
        problems.append(f"the prover session's instructions {cfg.instructions} do not exist")
    for root, d in cfg.packages.items():
        if not (d / f"{root}.lean").is_file() and not (d / root).is_dir():
            problems.append(f"package root {root}: neither {root}.lean nor {root}/ under {d}")
    counts = defaultdict(int)
    read = {}  # {manifest: (its text, its rows)}, each read once for the counts, the structure and the own roots
    try:
        for m in cfg.manifests:
            text = manifest_text(cfg, m)
            read[m] = (text, list(rows_from_text(text, m.name)))
            for r in read[m][1]:
                counts[r.kind] += 1
    except ManifestError as e:
        problems.append(str(e))
        read = None
    if read is not None and cfg.packages:
        problems += structure_problems(cfg, read)
    kinds = ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "no rows"
    manifests = ", ".join(str(m.relative_to(cfg.root)) for m in cfg.manifests)
    packages = ", ".join(cfg.packages) or "NONE BOUND"
    tree = "read for its modules and imports" + ("" if cfg.packages else " (no [packages] bound: not read)") + ", never built"
    if as_json:
        print(json.dumps({"ok": not problems, "problems": [{"msg": p} for p in problems], "warnings": [],
                          "coverage": {"manifests": [str(m.relative_to(cfg.root)) for m in cfg.manifests], "rows": dict(sorted(counts.items())),
                                      "packages": list(cfg.packages), "documents": list(cfg.scan), "tree": tree}},
                         ensure_ascii=False, indent=1))
        return 1 if problems else 0
    for p in problems:
        print(f"formal check: {p}")
    print(f"formal check: {len(problems)} problem(s); manifests {manifests} ({kinds}); packages {packages}; documents {', '.join(cfg.scan)}; "
          f"the tree is {tree}")
    return 1 if problems else 0


IMPORT_ANY = re.compile(r"^(?:(?:public|private|meta)\s+)*import\s+(?:all\s+)?(\S+)", re.M)


def lean_files(d):
    """The `.lean` files under a directory, a build's or a dependency's directories left out."""
    for dirpath, dirnames, filenames in os.walk(d):
        dirnames[:] = sorted(x for x in dirnames if x not in PROBE_SKIP and not x.startswith("."))
        for f in sorted(filenames):
            if f.endswith(".lean"):
                yield Path(dirpath) / f


def tree_modules(cfg):
    """{module: file} for every module under a bound root: `<Root>.lean` and the files under `<Root>/`,
    a file git ignores left out."""
    g = git(cfg, "ls-files", "--others", "--ignored", "--exclude-standard", "-z")
    ignored = {cfg.root / f for f in g.stdout.split("\0") if f} if g.returncode == 0 else set()
    out = {}
    for root, d in cfg.packages.items():
        if (d / f"{root}.lean").is_file():
            out[root] = d / f"{root}.lean"
        if (d / root).is_dir():
            for f in lean_files(d / root):
                if f not in ignored:
                    out[".".join(f.relative_to(d).with_suffix("").parts)] = f
    return out


def imports_of(path):
    return IMPORT_ANY.findall(strip_comments(path.read_text(encoding="utf-8", errors="replace")))


OWN_LINE = re.compile(r"^# own roots:(.*)$", re.M)


def own_problems(cfg, tree, regen, read, imports=None):
    """Each manifest's roots taken as own, its `# own roots:` line, against [packages]: a root [packages] does
    not bind read as the project's own, and a bound root the package's modules import, directly or through
    another, left out; a manifest without the line is an older generator's.  `read` is {manifest: (its text, its
    rows)} as the check read them; `imports`, {module: its imports} for the modules read so far, is filled as
    modules are read and shared with the other structure checks."""
    problems, bound, older = [], set(cfg.packages), []
    imports = {} if imports is None else imports
    for m, (text, mrows) in read.items():
        roots = {r.module.split(".")[0] for r in mrows if r.kind == "module"}
        rel = Path(os.path.relpath(m, cfg.root)).as_posix()
        hit = OWN_LINE.search(text)
        if not hit:
            older.append(rel)
            continue
        own = set(hit.group(1).replace(",", " ").split())
        if foreign := sorted(own - bound):
            problems.append(f"{rel} reads the Prop-valued definitions under {', '.join(foreign)} as named conditions, a root "
                            f"[packages] does not bind (a library required by path from outside the project?): bind it in "
                            f"[packages] if it is the project's, or pass the generate command an --own without it")
        seen, todo, reached = set(), [mod for mod in tree if mod.split(".")[0] in roots], set()
        while todo:
            mod = todo.pop()
            if mod in seen:
                continue
            seen.add(mod)
            if mod not in imports:
                imports[mod] = imports_of(tree[mod])
            for imp in imports[mod]:
                reached.add(imp.split(".")[0])
                if imp in tree:
                    todo.append(imp)
        if left := sorted((reached & bound) - roots - own):
            problems.append(f"{rel} leaves {', '.join(left)} out of the roots its named conditions are read under, though its "
                            f"package imports {'them' if len(left) > 1 else 'it'}: a condition defined there is not counted "
                            f"(a package required by git sits under .lake/packages/, which the default leaves out; an explicit "
                            f"--own misses it): add it to the generate command's --own")
    if older:
        problems.insert(0, f"{', '.join(older)} {'does' if len(older) == 1 else 'do'} not say which roots {'its' if len(older) == 1 else 'their'} "
                           f"named conditions were read under (the `# own roots:` line the generator writes since v0.5.0): copy "
                           f"the land skill's scripts/DeclManifest.lean over the workspace's and regenerate: {regen}")
    return problems


def package_dir(cfg, d):
    """The directory of the package a root's directory lies in: the nearest one at or above it that has a lakefile or that
    [workspace] package_order names, since a library under `srcDir` sits below its package; the directory itself where none does."""
    named = {pd.resolve() for pd in cfg.package_order}
    return next((p for p in (d.resolve(), *d.resolve().parents) if p in named or has_lakefile(p)), d.resolve())


def structure_problems(cfg, read):
    """The manifests' modules against the tree, each root's umbrella, the roots each manifest read as own, and the
    import direction between packages; `read` is {manifest: (its text, its rows)}."""
    problems, imports = [], {}  # each module's imports read once, for the own-roots walk and the package order
    tree = tree_modules(cfg)
    listed = {r.module for _, mrows in read.values() for r in mrows if r.kind == "module"}
    bound = set(cfg.packages)
    missing = sorted(set(tree) - listed)
    extra = sorted(m for m in listed if m.split(".")[0] in bound and m not in tree)
    unbound = sorted({m.split(".")[0] for m in listed} - bound)
    regen = cfg.generate or "the command formal.toml binds in [manifest] generate"
    if missing or extra:
        problems.append(f"the manifests' modules are not the tree's (missing: {', '.join(missing) or '-'}; extra: "
                        f"{', '.join(extra) or '-'}) — regenerate them in the workspace: {regen}"
                        + ("; one that stays missing is imported by no root of [packages]" if missing else ""))
    if unbound:
        problems.append(f"the manifests count modules under roots [packages] does not bind: {', '.join(unbound)}")
    problems += own_problems(cfg, tree, regen, read, imports)
    if cfg.umbrellas:
        for root, d in cfg.packages.items():
            umbrella = d / f"{root}.lean"
            if not umbrella.is_file() or not (d / root).is_dir():
                continue
            own = {m for m in tree if m.startswith(root + ".")}
            # a module a lakefile declares as a library root of its own stands outside the umbrella
            libs = {r for r in lake_lib_modules(package_dir(cfg, d)) if r != root}
            imported = {m for m in imports_of(umbrella) if m.startswith(root + ".")}
            rel = umbrella.relative_to(cfg.root).as_posix()
            for m in sorted(own - imported - libs):
                problems.append(f"umbrella {rel} does not import {m}, a module under {root}/")
            for m in sorted(imported - own):
                problems.append(f"umbrella {rel} imports {m}, which is not in the tree")
    if cfg.package_order:
        rank = {}
        for root, d in cfg.packages.items():
            held = package_dir(cfg, d)
            for i, pd in enumerate(cfg.package_order):
                if held == pd.resolve():
                    rank[root] = i
        for pd in cfg.package_order:
            if not pd.is_dir():
                problems.append(f"[workspace] package_order names {Path(os.path.relpath(pd, cfg.root)).as_posix()}, not a directory")
        order = " -> ".join(Path(os.path.relpath(pd, cfg.workspace)).as_posix() for pd in cfg.package_order)
        for mod, f in sorted(tree.items()):
            low = rank.get(mod.split(".")[0])
            if low is None:
                continue
            if mod not in imports:
                imports[mod] = imports_of(f)
            for imp in imports[mod]:
                high = rank.get(imp.split(".")[0])
                if high is not None and high > low:
                    problems.append(f"{f.relative_to(cfg.root).as_posix()} imports {imp}, against the package order {order}")
    return problems


def toml_of(path):
    """A bindings file of the kit read as data; {} where it is absent or does not parse."""
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return {}


def toml_strings(items, literal=False):
    """A TOML array of strings; `literal` writes regular expressions as literal strings where they can be."""
    return "[" + ", ".join(f"'{x}'" if literal and "'" not in x and "\n" not in x else json.dumps(x) for x in items) + "]"


def handoff_bindings(root):
    """[handoff]'s record bindings as the flow's and the library's bindings name them: the records' and the
    log archive's directories, the id prefixes, the log's file name, the library's citation key; the
    key that neither file binds is left empty, the formal plugin working without the research setup.  ({key: TOML text}, the files read)."""
    fill, read = {}, []
    flow = toml_of(root / "flow.toml")
    if flow:
        read.append("flow.toml")
        paths = flow.get("paths", {})
        recs = [paths[k] for k in ("records", "archive", "log_archive") if isinstance(paths.get(k), str) and paths[k].strip("/")]
        recs = [r for i, r in enumerate(recs) if not any(r == q or r.startswith(q.rstrip("/") + "/") for q in recs[:i])]
        if recs:
            fill["records"] = toml_strings(recs)
        pre = flow.get("prefixes", {})
        ids = [pre.get(k, k) for k in ("idea", "question", "task", "finding")]
        if all(isinstance(x, str) and x for x in ids):
            fill["id_prefixes"] = toml_strings(ids)
        if isinstance(paths.get("log"), str) and paths["log"].strip():
            fill["meta_names"] = toml_strings([Path(paths["log"]).name])
    lib = toml_of(root / "library.toml")
    if lib:
        read.append("library.toml")
        prefix = lib.get("cite", {}).get("prefix", "lib:")
        if isinstance(prefix, str) and prefix:
            fill["key_patterns"] = toml_strings([re.escape(prefix) + "[a-z0-9][a-z0-9-]*"], literal=True)
    return fill, read


def do_init(root, workspace, force=False):
    toml = root / "formal.toml"
    if toml.is_file() and not force:
        raise Refused(f"{toml} exists (use --force to overwrite)")
    fill = dict(INIT_DEFAULTS)
    notes = []
    ws = (root / workspace).resolve()
    whole = ws == Path(root).resolve()  # the project is the workspace: its AGENTS.md is every session's, and not the prover's rules
    instructions, found = init_instructions_file(root, workspace)
    if found:
        notes.append(f"[workspace] instructions is the {found} the workspace has")
    if whole:
        workspace = "."
        notes.append(f"[workspace] instructions is {instructions}, a file of its own: the workspace is the project's root, whose AGENTS.md or CLAUDE.md every session reads")
    w = next((w for w in probe(root)["workspaces"] if (root / w["dir"]).resolve() == ws), None) if has_lakefile(ws) else None
    if w and any(p["roots"] for p in w["packages"]):
        files, cmds = manifest_commands(Path(root).resolve(), ws, w["packages"])
        fill["files"] = json.dumps(files)
        fill["generate"] = json.dumps(cmds[0]) if len(cmds) == 1 else "[\n" + "".join(f"  {json.dumps(c)},\n" for c in cmds) + "]"
        made = [p["dir"] for p in w["packages"] if p["roots"]]
        for f in files:  # the generator writes into a directory that stands
            (Path(root) / f).parent.mkdir(parents=True, exist_ok=True)
        if len(made) > 1:
            order, left = [], list(w["packages"])  # over all: a requirement may pass through a package with no library
            while left:  # a package another requires comes before it; a cycle, which Lake refuses, is left unordered
                ready = sorted([p for p in left if all(r in order for r in p["requires"])] or left, key=lambda p: p["dir"] == ".")
                order += [ready[0]["dir"]]
                left.remove(ready[0])
            fill["order"] = json.dumps([d for d in order if d in made])
        bound = {}  # a root two packages declare is one key: the first binds it, and the other is said
        for p in w["packages"]:
            for r in p["roots"]:
                if bound.setdefault(r, p["root_dirs"][r]) != p["root_dirs"][r]:
                    notes.append(f"[packages] binds the root {r} at {bound[r]}/; a second package declares it, at {p['root_dirs'][r]}/")
        fill["packages"] = "\n".join(f"{r if re.fullmatch(r'[A-Za-z0-9_-]+', r) else json.dumps(r)} = {json.dumps(d)}" for r, d in bound.items())
    handoff, read = handoff_bindings(root)
    fill.update(handoff)
    if handoff:
        notes.append(f"[handoff] {', '.join(sorted(handoff))} from {' and '.join(read)}")
    text = INIT_TOML.format(ws=workspace, instructions=instructions, **fill)
    if whole:  # paths of the root, and formal.toml, which holds the register's own patterns, is no file that ships
        text = text.replace('"./', '"').replace(f'exclude = ["{instructions}"]', f'exclude = ["{instructions}", "formal.toml"]')
        notes.append("[register] exclude names formal.toml too, whose patterns would match their own text")
    toml.write_text(text, encoding="utf-8")
    print("wrote formal.toml" + (f", [packages] and [manifest] filled from the lakefiles of {sum(bool(p['roots']) for p in w['packages'])} package(s)"
                                 if w and any(p["roots"] for p in w["packages"]) else ""))
    for n in notes:
        print(f"  {n}")
    print()
    print(init_instructions(workspace, instructions), end="")


def init_instructions_file(root, workspace):
    """The file `formal init` binds as the prover session's standing rules, from the root, and the one of the workspace's own it is, or
    None: AGENTS.md, else CLAUDE.md, of a workspace that is a directory of the project; PROVER.md where it is the root itself."""
    ws = (Path(root) / workspace).resolve()
    if ws == Path(root).resolve():
        return "PROVER.md", None
    found = [f for f in ("AGENTS.md", "CLAUDE.md") if (ws / f).is_file()]
    return f"{workspace}/{found[0] if found else 'AGENTS.md'}", found[0] if found else None


def init_instructions(workspace, instructions):
    """The paragraphs `formal init` prints for the project's instructions file."""
    return ("What the project's instructions (CLAUDE.md, AGENTS.md) should now carry, in their words:\n\n"
            "- `formal …` here is the land skill's script; a session loads the `land` skill before its first formal command,\n"
            "  and the skill gives the script's path, which changes with each release, so no file of the project names it\n"
            "  and the project keeps no wrapper or make target over it.\n"
            f"- The prover workspace is {'the project root' if workspace in ('.', './') else f'`{workspace}/`'}; its standing rules are `{instructions}`, which the\n"
            "  prover session reads first and which the project's root session never overrides but by naming a file.\n"
            "- Lean work ships as a checked handoff prompt (`formal handoffcheck`), and a handback is landed by\n"
            "  reading the tree, never the report (`formal handback`, `formal readback`), before any document moves.\n"
            "- The declaration manifests `formal.toml` names are regenerated by the prover session after the last\n"
            "  declaration change; the documents' cited declaration names are checked against them.\n"
            "The `formal` plugin is installed for the project's agent as well; its `formal:prover` agent is the prover session.\n")


def print_instructions(root, workspace):
    """The paragraphs for the bindings as they stand: the workspace and its instructions file read from formal.toml where
    one stands and reads, else the workspace given (or the default) and the instructions file init would name.  It
    writes nothing and refuses nothing."""
    ws = toml_of(Path(root) / "formal.toml").get("workspace", {})
    ws = ws if isinstance(ws, dict) else {}
    workspace = str(ws.get("dir") or workspace)
    return init_instructions(workspace, str(ws.get("instructions") or init_instructions_file(root, workspace)[0]))


# --- selftest -------------------------------------------------------------------------------


def selftest():
    """The selftest, a file beside this one, run in this script's own names: no other command compiles it."""
    script = Path(__file__).resolve()  # the file a symlink leads to, whatever the link is named
    path = script.with_name(script.stem + "_selftest.py")
    if not path.is_file():
        print(f"the selftest is not beside this script: {path.name}", file=sys.stderr)
        return 2
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), globals())
    return selftest_run()


# --- probe ----------------------------------------------------------------------------------

PROBE_SKIP = {".git", ".lake", "node_modules", ".venv", "build", "dist"}
LEAN_TARGET = re.compile(r"^[ \t]*(@\[[^\]]*\][ \t\n]*)?(lean_lib|lean_exe|package|require|target|script|extern_lib|input_file|input_dir)\b[ \t\n]*"
                         r"(?:«([^»]+)»|([^\W\d][\w'.]*))?", re.M)


def lake_libs(ws):
    """The package's name and the libraries its lakefile declares, each {"name", "roots", "src", "built"}: its root modules, the
    directory under the package they sit in (`srcDir`, the package's and the library's) and whether a bare `lake build` builds
    it, being a default target.  A `lakefile.lean` is read from its text, no expression in it evaluated."""
    toml, lean = ws / "lakefile.toml", ws / "lakefile.lean"
    join = lambda *ds: Path(os.path.normpath("/".join(d for d in ds if d) or ".")).as_posix()
    if toml.is_file():
        try:
            raw = tomllib.loads(toml.read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, UnicodeDecodeError):
            return None, []
        # a target may name its package (`pkg/Lib`, `@pkg/Lib`) and a facet (`Lib:shared`)
        default = {str(t).rsplit("/", 1)[-1].split(":")[0].lstrip("@") for t in raw.get("defaultTargets", [])}
        return raw.get("name"), [{"name": str(lib["name"]), "roots": [str(r) for r in lib.get("roots") or [lib["name"]]],
                                  "src": join(raw.get("srcDir"), lib.get("srcDir")), "built": lib["name"] in default}
                                 for lib in raw.get("lean_lib", []) if lib.get("name")]
    if not lean.is_file():
        return None, []
    text = strip_comments(lean.read_text(encoding="utf-8", errors="replace"))
    found = list(LEAN_TARGET.finditer(text))
    name, src, libs = None, None, []
    for m, nxt in zip(found, found[1:] + [None]):
        body = text[m.end():nxt.start() if nxt else len(text)]
        d = re.search(r'\bsrcDir\s*:=\s*"([^"]+)"', body)
        if m.group(2) == "package":
            name, src = m.group(3) or m.group(4), d.group(1) if d else None
        elif m.group(2) == "lean_lib" and (m.group(3) or m.group(4)):
            r = re.search(r"\broots\s*:=\s*#\[([^\]]*)\]", body)
            listed = [x.replace("«", "").replace("»", "") for x in re.findall(r"`+((?:«[^»]*»|[\w'.])+)", r.group(1))] if r else []
            libs.append({"name": m.group(3) or m.group(4), "roots": listed or [m.group(3) or m.group(4)],
                         "src": d.group(1) if d else None, "built": "default_target" in (m.group(1) or "")})
    for lib in libs:
        lib["src"] = join(src, lib["src"])
    return name, libs


def lake_roots(ws):
    """The package's name, the library roots a manifest is made of as {root: the directory its files sit in, under the package},
    the names of their libraries, and the libraries left out, each with why.  Where a bare `lake build` builds some libraries,
    one it does not build (a test, a tool) is left out; and the generator imports a root module, so one with no such file is."""
    name, libs = lake_libs(ws)
    some, taken, names, left = any(lib["built"] for lib in libs), [], [], []
    for lib in libs:
        mods = [r for r in lib["roots"] if (ws / lib["src"] / f"{r.split('.')[0]}.lean").is_file()]
        why = None
        if some and not lib["built"]:
            why = "no default target of the lakefile"
        elif not mods and has_lean(ws / lib["src"]):
            main = Path(os.path.normpath(f"{lib['src']}/{lib['roots'][0].split('.')[0]}.lean")).as_posix()
            why = f"no root module {main}; a file {main} importing its modules would give it one"
        if why:
            left.append({"library": lib["name"], "why": why, "roots": lib["roots"]})
        else:
            names.append(lib["name"])
            taken += [(r, lib["src"]) for r in mods or lib["roots"]]
    roots = {}
    for r, src in sorted(taken, key=lambda t: "." in t[0]):  # a library rooted at `Lib` binds it before one at `Lib.Tests`
        roots.setdefault(r.split(".")[0], src)
    return name, roots, names, left


def has_lean(d):
    """Whether a directory holds a `.lean` file of a library: a workspace with none yet is set up by what its lakefile declares."""
    return any(True for f in lean_files(d) if f.name != "lakefile.lean" and f.name != "DeclManifest.lean")


def lake_lib_modules(ws):
    """The root modules a lakefile.toml's `[[lean_lib]]` tables declare, whole (`Lib.Tests`, not `Lib`)."""
    toml = ws / "lakefile.toml"
    try:
        raw = tomllib.loads(toml.read_text(encoding="utf-8")) if toml.is_file() else {}
    except (tomllib.TOMLDecodeError, UnicodeDecodeError):
        return []
    return [str(r) for lib in raw.get("lean_lib", []) if lib.get("name") for r in (lib.get("roots") or [lib["name"]])]


def build_command(packages, commands):
    """The build that makes every root module the generate commands import, by the libraries' names: a bare `lake build` builds the
    default targets of the workspace's own package alone.  A library left out that a bound command's `--roots` names is built too."""
    named = {r.split(".")[0] for c in commands for v in re.findall(r"--roots[ =]+(\S+)", c) for r in v.split(",")}
    libs = [(p, n) for p in packages for n in p["libraries"] + [x["library"] for x in p["left_out"] if named & {r.split(".")[0] for r in x["roots"]}]]
    return " ".join(["lake build", *dict.fromkeys(f"{p['package']}/{n}" if p["dir"] != "." and p["package"] else n for p, n in libs)])


def lake_requires(ws):
    """The directories a workspace's lakefile requires by path."""
    toml, lean = ws / "lakefile.toml", ws / "lakefile.lean"
    if toml.is_file():
        try:
            raw = tomllib.loads(toml.read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, UnicodeDecodeError):
            return []
        return [(ws / req["path"]).resolve() for req in raw.get("require", []) if isinstance(req.get("path"), str)]
    if lean.is_file():
        text = strip_comments(lean.read_text(encoding="utf-8", errors="replace"))
        parts = re.findall(r'^\s*require\s+[^\n]*?\s+from\s+("[^"]*"(?:\s*/\s*"[^"]*")*)', text, re.M)  # `".." / "lib"` too
        return [ws.joinpath(*re.findall(r'"([^"]*)"', p)).resolve() for p in parts]
    return []


def lake_locked(ws):
    """The directories Lake itself last recorded as required by path, in the workspace's lake-manifest.json: every package of the
    workspace, one whose path a lakefile computes among them; [] where the file is not there or is not read."""
    try:
        raw = json.loads((ws / "lake-manifest.json").read_text(encoding="utf-8"))
        return [(ws / p["dir"]).resolve() for p in raw["packages"] if p.get("type") == "path" and isinstance(p.get("dir"), str)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def has_lakefile(d):
    return (d / "lakefile.toml").is_file() or (d / "lakefile.lean").is_file()


def bound_generate(root):
    """The commands the project's formal.toml binds in [manifest] generate, as bound; [] where it binds none."""
    gen = toml_of(Path(root) / "formal.toml").get("manifest", {}).get("generate", [])
    return [c for c in as_list(gen) if isinstance(c, str) and c.strip()] if isinstance(gen, (str, list)) else []


def manifest_commands(root, ws, packages):
    """(out files from the root, generate commands run in the workspace): one per package, with no `--own`,
    the generator's default reading a condition defined in another package of the workspace as a named one
    and writing the roots it took, which `formal check` holds against [packages]."""
    files, cmds = [], []
    packages = [p for p in packages if p["roots"]] or packages[:1]
    for p in packages:
        rel = "scripts/" + ("decls.txt" if len(packages) == 1 else f"{p['package'] or Path(p['dir']).name}-decls.txt")
        out = Path(os.path.relpath(root / rel, ws)).as_posix()
        files.append(rel)
        cmds.append(f"lake env lean --run DeclManifest.lean --roots {','.join(p['roots']) or '<Root>'} --out {out}")
    return files, cmds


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


def probe(root):
    """What the project and the machine have for the prover side, and what the setup needs that is
    missing.  Writes nothing; the `init` and `migrate` skills read it."""
    env = []
    for tool, need in (("git", "required"), ("lake", "required"), ("lean", "required"), ("elan", "recommended")):
        where = shutil.which(tool)
        env.append({"item": tool, "need": need, "ok": where is not None,
                    "detail": where or ("not on PATH" + ("; the manifest generator runs through it" if tool == "lake" else "; elan installs lean and lake per the workspace's lean-toolchain" if tool == "elan" else ""))})
    root = Path(root).resolve()
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        dirnames[:] = sorted(d for d in dirnames if d not in PROBE_SKIP and not d.startswith("."))
        if len(rel.parts) >= 2:
            dirnames[:] = []
        if "lakefile.toml" in filenames or "lakefile.lean" in filenames:
            found.append(Path(dirpath))
    # a package another requires by path, wherever it lies under the root, is found through the requirement
    queue = list(found)
    while queue:
        for d in lake_requires(queue.pop()):
            if d not in found and d.is_relative_to(root) and has_lakefile(d):
                found.append(d)
                queue.append(d)
    # a lakefile under another's directory, or required by path by it, is a package of that workspace
    # (a package that requires the one it lies in, as a docs build does, is inside it and never the reverse)
    inner = {b for a in found for b in found if b != a and (b.is_relative_to(a) or b in lake_requires(a) and not a.is_relative_to(b))}
    workspaces = []
    for ws in sorted(set(found) - inner):
        rel = ws.relative_to(root)
        members, queue = [ws], [ws]
        while queue:
            a = queue.pop(0)
            for b in sorted(found):
                if b not in members and b != a and (b.is_relative_to(a) or b in lake_requires(a)):
                    members.append(b)
                    queue.append(b)
        queue = [ws, *lake_locked(ws)]
        required = set(queue)  # Lake, run in the workspace, builds these packages and no other
        while queue:
            new = [b for b in lake_requires(queue.pop()) if b not in required]
            required.update(new)
            queue += new
        packages = []
        for d in members:
            name, roots, libs, left = lake_roots(d)
            if d not in required:
                why = "no path the workspace is read to require leads to its package, and Lake builds no other from there"
                left += [{"library": n, "why": why, "roots": []} for n in libs]  # no roots: no build names it
                roots, libs = {}, []
            at = Path(os.path.relpath(d, ws)).as_posix()
            packages.append({"dir": at, "package": name, "roots": list(roots), "libraries": libs,
                             "root_dirs": {r: Path(os.path.normpath(f"{at}/{src}")).as_posix() for r, src in roots.items()},
                             "left_out": left,
                             "requires": [Path(os.path.relpath(r, ws)).as_posix() for r in lake_requires(d) if r in members]})
        tc = (ws / "lean-toolchain").read_text(encoding="utf-8", errors="replace").strip() if (ws / "lean-toolchain").is_file() else None
        instr = [f for f in ("CLAUDE.md", "AGENTS.md") if (ws / f).is_file()]
        gen, skill_gen = ws / "DeclManifest.lean", Path(__file__).resolve().parent / "DeclManifest.lean"
        # the generator's copy in the workspace against the skill's: a release that changes the generator is the one
        # upgrade step no check saw until this one
        stale = gen.is_file() and skill_gen.is_file() and gen.read_bytes() != skill_gen.read_bytes()
        workspaces.append({"dir": rel.as_posix() if rel.parts else ".", "package": packages[0]["package"], "roots": packages[0]["roots"],
                           "packages": packages, "toolchain": tc,
                           "manifest_lock": (ws / "lake-manifest.json").is_file(), "generator": gen.is_file(), "generator_stale": stale,
                           "instructions": instr})
    proj = []
    has_formal = (root / "formal.toml").is_file()
    proj.append({"item": "formal.toml", "need": "present" if has_formal else "absent", "ok": True,
                 "detail": "the prover side is bound; `formal init` would refuse without --force" if has_formal else "not written yet; `formal init --workspace DIR` writes it"})
    if not (root / "flow.toml").is_file():
        proj.append({"item": "flow.toml", "need": "absent", "ok": True,
                     "detail": "no flow.toml at the root: the research setup is not there, and the prover side works on its own; "
                               "`formal init` leaves the records bindings empty"})
    mcp = root / ".mcp.json"
    lsp = False
    if mcp.is_file():
        try:
            servers = json.loads(mcp.read_text(encoding="utf-8")).get("mcpServers", {})
            lsp = any("lean" in json.dumps(s).lower() for s in servers.values())
        except (ValueError, AttributeError):
            lsp = False
    proj.append({"item": "prover language server (.mcp.json)", "need": "recommended", "ok": lsp,
                 "detail": "a server naming lean is registered" if lsp else ("no .mcp.json at the root" if not mcp.is_file() else "no server naming lean in .mcp.json") + "; the prover agent uses whatever prover tools are registered"})
    pc = root / ".pre-commit-config.yaml"
    # the kit's hook by its id, or a local hook whose entry runs `formal check`; a comment is no hook
    pc_lines = [re.sub(r"(?:^|\s)#.*$", "", l) for l in pc.read_text(encoding="utf-8", errors="replace").split("\n")] if pc.is_file() else []
    by_id = any(re.match(r"\s*(?:-\s+)?id:\s*['\"]?formal-check\b", l) for l in pc_lines)
    by_entry = any(re.search(r"\bformal(?:\.py)?\s+check\b", m.group(1)) for m in (re.match(r"\s*(?:-\s+)?entry:\s*(.*)", l) for l in pc_lines) if m)
    hook = by_id or by_entry
    proj.append({"item": "formal-check hook", "need": "required", "ok": hook,
                 "detail": "named in .pre-commit-config.yaml" if by_id else "a local hook's entry runs `formal check`" if hook else ("not in .pre-commit-config.yaml" if pc.is_file() else "no .pre-commit-config.yaml") + "; `formal check` runs before a commit"})
    detail = "papers/ exists, the default `[documents] scan`" if (root / "papers").is_dir() else "no papers/ directory; `[documents] scan` names the documents' globs"
    latex = latex_globs(root)
    if latex:
        detail += (f"; LaTeX documents at {', '.join(latex)} (a .tex file with \\documentclass, or blueprint/src), one answer for this scan "
                   "and for flow.toml's `[documents] globs` and library.toml's `[entries] documents`")
    proj.append({"item": "documents", "need": "present" if latex or (root / "papers").is_dir() else "absent", "ok": True, "detail": detail})
    # the hooks' rev, the marketplace's ref and the installed research-kit plugins, against this plugin's version
    version = skill_version(Path(__file__).resolve().parent.parent / "SKILL.md")
    pins = kit_pins(root, version)
    proj.append(pins)
    proposals = []
    if not pins["ok"]:  # the two plugins are kept at one version by the pins, whatever the research setup's marker says
        proposals.append({"item": "pins", "need": "recommended", "commands": ([pins["releases"]] if pins["releases"] else []) + pins["commands"]})
    if not shutil.which("lake") or not shutil.which("lean"):
        proposals.append({"item": "lean and lake", "need": "required", "commands": ["elan, from https://github.com/leanprover/elan, then `elan toolchain install $(cat lean-toolchain)` in the workspace"]})
    if not lsp:
        ws0 = workspaces[0]["dir"] if workspaces else "<workspace>"
        where = "  (an absolute path where the agent runs from elsewhere)"
        if shutil.which("uv"):  # uvx comes with uv
            cmds = ['.mcp.json at the project root: {"mcpServers": {"lean-lsp": {"type": "stdio", "command": "uvx", "args": ["lean-lsp-mcp", "--lean-project-path", "' + ws0 + '"]}}}' + where]
        else:  # no tool the machine lacks is named
            cmds = ["pip install lean-lsp-mcp",
                    '.mcp.json at the project root: {"mcpServers": {"lean-lsp": {"type": "stdio", "command": "lean-lsp-mcp", "args": ["--lean-project-path", "' + ws0 + '"]}}}' + where]
        proposals.append({"item": "prover language server", "need": "recommended", "commands": cmds})
    for w in workspaces:
        if not w["generator"]:
            cmds = bound_generate(root) or manifest_commands(root, root / w["dir"], w["packages"])[1]
            proposals.append({"item": f"manifest of {w['dir']}", "need": "required",
                              "commands": [f"copy DeclManifest.lean from the land skill into {w['dir']}/ (once, in the workspace, "
                                           "never in a package inside it), then in the workspace:"] + [build_command(w["packages"], cmds)] + cmds})
        elif w["generator_stale"]:
            cmds = bound_generate(root) or manifest_commands(root, root / w["dir"], w["packages"])[1]
            proposals.append({"item": f"generator of {w['dir']}", "need": "required",
                              "commands": [f"copy the land skill's scripts/DeclManifest.lean over {w['dir']}/DeclManifest.lean, which differs from it "
                                           "(a release changed the generator, unless the difference is the project's own edit, kept on purpose), "
                                           "then in the workspace:"] + [build_command(w["packages"], cmds)] + cmds})
    return {"root": str(root), "environment": env, "workspaces": workspaces, "project": proj, "proposals": proposals,
            "migrate": migrate_pointer(root, pins, workspaces)}


def migrate_pointer(root, pins, workspaces):
    """The line on the move to a release, which the skills act on instead of naming items of their own: where there is no
    formal.toml, that `/formal:init` sets the prover side up; where the pins differ or a generator is stale, what
    `/formal:migrate` takes; else None."""
    if not (Path(root) / "formal.toml").is_file():
        return "no formal.toml, so the prover side is not set up and there is nothing to move: `/formal:init` sets it up"
    what = ([] if pins["ok"] else ["pins"]) + [f"generator of {w['dir']}" for w in workspaces if w["generator_stale"]]
    return f"run `/formal:migrate`, which takes what a move to the release asks: {', '.join(what)}" if what else None


def status(it):
    """The status column: MISSING for a needed item the machine or the project lacks (PENDING, the upgrade section's word, for
    `pins at one tag`, which is not ok only where the pins differ), `--` for one that is
    absent and not needed yet, ok otherwise — the research plugin's probe reads the same."""
    return ("PENDING" if it["item"] == "pins at one tag" else "MISSING") if not it["ok"] else "--     " if it["need"] == "absent" else "ok     "


def render_probe(rep):
    lines = [f"formal probe at {rep['root']}", "", "environment"]
    for it in rep["environment"]:
        lines.append(f"  {status(it)}  {it['item']} [{it['need']}]: {it['detail']}")
    lines += ["", "workspaces (a directory with a lakefile, to two levels under the root; one under it or required by path is a package of it)"]
    if not rep["workspaces"]:
        lines.append("  none; the formal plugin needs a Lean workspace")
    for w in rep["workspaces"]:
        gen_word = "STALE, differs from the land skill's copy" if w.get("generator_stale") else "present" if w["generator"] else "absent"
        none = "NONE TAKEN" if w["packages"][0]["left_out"] else "NONE DECLARED"
        lines.append(f"  {w['dir']}: package {w['package'] or 'UNNAMED'}; roots {', '.join(w['roots']) or none}; toolchain {w['toolchain'] or 'NO lean-toolchain'}; "
                     f"lake-manifest.json {'present' if w['manifest_lock'] else 'absent'}; DeclManifest.lean {gen_word}; "
                     f"instructions {', '.join(w['instructions']) or 'none (CLAUDE.md or AGENTS.md in the workspace)'}")
        for i, p in enumerate(w["packages"]):
            if i:
                lines.append(f"    package {p['package'] or 'UNNAMED'} at {p['dir']}/: " + (f"roots {', '.join(p['roots'])}" if p["roots"] else f"no library{' taken' if p['left_out'] else ''}, so no manifest")
                             + "; Lake runs from the workspace, never from this directory")
            elif not p["roots"] and any(q["roots"] for q in w["packages"]):
                lines.append(f"    the workspace's own package: no library{' taken' if p['left_out'] else ''}, so no manifest")
            for x in p["left_out"]:
                lines.append(f"    library {x['library']} left out: {x['why']}")
    lines += ["", "project"]
    for it in rep["project"]:
        lines.append(f"  {status(it)}  {it['item']} [{it['need']}]: {it['detail']}")
    lines += ["", "proposals (nothing is installed or written by this probe)"]
    if not rep["proposals"]:
        lines.append("  nothing is missing")
    for p in rep["proposals"]:
        lines.append(f"  {p['item']} [{p['need']}]:")
        for c in p["commands"]:
            lines.append(f"    {c}")
    if rep.get("migrate"):
        lines += ["", rep["migrate"]]
    missing = [it["item"] for it in rep["environment"] + rep["project"] if not it["ok"] and it["need"] == "required"]
    lines += ["", f"formal probe: {len(rep['workspaces'])} workspace(s); " + (f"{len(missing)} required item(s) missing: {', '.join(missing)}" if missing else "every required item is present")
              + f"; {len(rep['proposals'])} proposal(s); the probe read the root, PATH"
              + (" and GitHub's latest release" if any(it.get("latest") for it in rep["project"]) else "") + " and wrote nothing"]
    return "\n".join(lines)


# --- main -----------------------------------------------------------------------------------

# The words a session reaches for that are no command here, each with the way it goes (`unknown_command`).
USUAL_WORDS = {
    **dict.fromkeys(("handoff", "brief"), "`handoffcheck [DRAFT]` checks a handoff brief"),
    **dict.fromkeys(("land", "landing"), "`handback` reads what the prover's branch changed, `readback NAME…` the declarations"),
    **dict.fromkeys(("setup", "status", "doctor"), "`probe` reports the project against the prover side's setup"),
}


def unknown_command(parser, word, usual):
    """The refusal for a subcommand that does not exist, or None where `word` is one (or a flag): the way the
    usual word for it goes, and the nearest names, in place of argparse's list of every choice."""
    names = [n for act in parser._actions if isinstance(act, argparse._SubParsersAction) for n in act.choices]
    if not word or word.startswith("-") or word in names:
        return None
    near = difflib.get_close_matches(word, names, n=3, cutoff=0.6)
    return (f"no command {word!r}" + (f": {usual[word]}" if word in usual else "")
            + (f"; the nearest: {', '.join(near)}" if near else "") + f"; `{parser.prog} --help` lists every command")


def main(argv=None):
    """The command line; a crash exits 2, could not run, never 1, which says problems were found."""
    try:
        return _main(argv)
    except Exception:
        traceback.print_exc()
        print("formal: could not run (the error above)", file=sys.stderr)
        return 2


def _main(argv=None):
    ap = argparse.ArgumentParser(prog="formal", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", help="the project root (default: found above the cwd by formal.toml)")
    ap.add_argument("--selftest", action="store_true")
    # the dashboard puts `--json` before the subcommand, as the research plugin's commands take it
    ap.add_argument("--json", action="store_true", dest="json_first", help="the answer of `pages`, `modules`, `decl`, `check`, `closure` and `unused` as one JSON document, as the dashboard asks")
    sp = ap.add_subparsers(dest="cmd")
    # `--root` stands after the subcommand as well as before it, as `flow` and `library` take it
    rooted = argparse.ArgumentParser(add_help=False)
    rooted.add_argument("--root", default=argparse.SUPPRESS, help="the project root (default: found above the cwd by formal.toml)")

    def sub(name, **kw):
        return sp.add_parser(name, parents=[rooted], **kw)

    p = sub("init"); p.add_argument("--workspace", default="formal"); p.add_argument("--force", action="store_true")
    p.add_argument("--print-instructions", action="store_true", dest="print_instructions",
                   help="print the paragraphs for the instructions file, for the bindings as they stand, and write nothing")
    p = sub("check"); p.add_argument("--json", action="store_true", help="one JSON document: ok, the problems, the warnings and the coverage; the exit code is the same")
    p = sub("pages", help="the manifest the dashboard mounts the formal component by (JSON); writes nothing")
    p = sub("modules", help="each module of the manifests with its package, declarations, and public, private and axiom counts; with MODULE, its declarations")
    p.add_argument("module", nargs="?", help="a module: list its declarations")
    p.add_argument("--grep", help="only the modules whose name holds each word, in any case")
    p.add_argument("--json", action="store_true", help="one JSON document: ok and the records")
    p = sub("decl", help="a declaration: module, file, kind, axiom, named conditions, instance classes, what it uses and what uses it")
    p.add_argument("name", help="a declaration's name; one that several declarations carry lists each")
    p.add_argument("--json", action="store_true", help="one JSON document: ok, the records, and the refs sections `uses` and `used_by`")
    p = sub("closure", help="everything the targets rest on, by statement, value and proof, and how much lies outside it")
    p.add_argument("targets", nargs="*", metavar="TARGET", help="a declaration's name, a module, or Path.lean#name, as `formal resolve` reads one")
    p.add_argument("--from", dest="from_file", metavar="FILE", help="more targets, one a line"); p.add_argument("--list", action="store_true", help="name each declaration inside")
    p.add_argument("--outside", action="store_true", help="name each declaration outside"); p.add_argument("--json", action="store_true")
    p = sub("unused", help="the declarations no other declaration names in its statement, its value or its proof"); p.add_argument("--list", action="store_true", help="name each")
    p.add_argument("--json", action="store_true")
    p = sub("rows", help="every row of the manifests with its kind and fields; the one read of them outside the plugin")
    p.add_argument("--json", action="store_true", help="one JSON document: the schema number and every row in the manifests' order")
    p = sub("resolve", help="each target is a declaration or a module of the manifests; exit 1 where one is not")
    p.add_argument("targets", nargs="*", help="Path.lean#name, Path.lean (a module), or a name with no path; `-` reads them from the standard input, one a line")
    p.add_argument("--public", action="store_true", help="also fail a target whose every reading is a private declaration")
    p.add_argument("--json", action="store_true", help="one JSON document: for each target its readings (every declaration its name could mean, public and private, in no module's scope), ok and why")
    p.add_argument("--protocol", action="store_true", help="the research flow's call: a JSON request on the standard input, a JSON answer on the standard output")
    p = sub("handoffcheck"); p.add_argument("draft", nargs="?")
    p = sub("handback"); p.add_argument("--base", default="HEAD"); p.add_argument("--handoff")
    p = sub("readback"); p.add_argument("names", nargs="+"); p.add_argument("-o", "--out"); p.add_argument("--depth", type=int, default=2)
    p = sub("probe", help="report the project and the machine against the prover side's setup; writes nothing"); p.add_argument("--json", action="store_true")
    p = sub("cite", help="every declaration name the documents cite resolves in the manifests"); p.add_argument("--json", action="store_true", help="one JSON document: what resolved and to which declarations, the allowlisted, the drift, ok")
    sub("anchors", help="every [Key] §N, [Key] Theorem N.M and [Key] Appendix X resolves in its document")
    sub("register", help="what ships carries none of the bound pattern classes and names only the files its file classes allow")
    p = sub("hypotheses", help="no public theorem shipped at the base gains a named condition"); p.add_argument("--base", default="HEAD")
    p.add_argument("--baseline", help="a pinned baseline file instead of the base revision"); p.add_argument("--update", action="store_true")
    p = sub("witnesses", help="theorems with two or more named conditions and no _nonvacuous witness; a report"); p.add_argument("--base")
    args = sys.argv[1:] if argv is None else argv
    words = [x for i, x in enumerate(args) if not x.startswith("-") and (i == 0 or args[i - 1] != "--root")]
    msg = unknown_command(ap, words[0], USUAL_WORDS) if words and "--selftest" not in args else None
    if msg:  # a guessed verb: its way and the nearest names, not the whole list
        print(f"formal: {msg}", file=sys.stderr)
        return 2
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.cmd:
        ap.print_help()
        return 0
    if a.cmd == "pages":
        print(json.dumps({"ok": True, "pages": pages_manifest()}, ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "probe":
        root = Path(a.root).resolve() if a.root else find_root()
        rep_ = probe(root)
        print(json.dumps(rep_, indent=1) if a.json else render_probe(rep_))
        return 0
    root = Path(a.root).resolve() if a.root else find_root()
    try:
        if a.cmd == "init" and a.print_instructions:  # the paragraphs to compare an instructions file with
            print(print_instructions(root, a.workspace), end="")
            return 0
        if a.cmd == "init":
            do_init(root, a.workspace, a.force)
            return 0
        if a.cmd == "handoffcheck":
            cfg = Config(root, allow_missing=True)
            text = Path(a.draft).read_text(encoding="utf-8") if a.draft else sys.stdin.read()
            try:
                problems, _ = check_handoff(text, cfg)
            except ValueError as e:
                print(f"COULD NOT CHECK: {e}")
                return 2
            if problems:
                for pr in problems:
                    print(f"HANDOFF {pr}")
                print(f"\n{len(problems)} violation(s). Fix and re-run before emitting.")
                return 1
            print("handoffcheck: structurally clean (content fidelity is still yours to re-read)"
                  + ("" if cfg.bound else "; no formal.toml found, the default bindings were used"))
            return 0
        if a.cmd == "resolve":
            return do_resolve(root, a)
        as_json = a.json_first or getattr(a, "json", False)
        try:
            cfg = Config(root)
        except (Refused, tomllib.TOMLDecodeError, UnicodeDecodeError) as e:  # no bindings to run on: could not run, not a problem found
            if a.cmd in ("check", "modules", "decl", "closure", "unused"):
                return pages_failure(as_json, f"COULD NOT CHECK: {e}", 2)
            print(f"COULD NOT CHECK: {e}")
            return 2
        if a.cmd == "check":
            return do_check(cfg, as_json)
        if a.cmd == "modules":
            return do_modules(cfg, a.module, a.grep, as_json)
        if a.cmd == "decl":
            return do_decl(cfg, a.name, as_json)
        if a.cmd == "rows":
            return do_rows(cfg, a.json)
        if a.cmd == "closure":
            return do_closure(cfg, a.targets, a.from_file, a.list, a.outside, as_json)
        if a.cmd == "unused":
            return do_unused(cfg, a.list, as_json)
        if a.cmd == "handback":
            return do_handback(cfg, a.base, a.handoff)
        if a.cmd == "readback":
            return do_readback(cfg, a.names, a.out, a.depth)
        if a.cmd == "cite":
            return do_cite(cfg, a.json)
        if a.cmd == "anchors":
            return do_anchors(cfg)
        if a.cmd == "register":
            return do_register(cfg)
        if a.cmd == "hypotheses":
            return do_hypotheses(cfg, a.base, a.baseline, a.update)
        if a.cmd == "witnesses":
            return do_witnesses(cfg, a.base)
    except Refused as e:
        print(f"formal: refused — {e}")
        return 1
    except OSError as e:
        print(f"COULD NOT CHECK: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
