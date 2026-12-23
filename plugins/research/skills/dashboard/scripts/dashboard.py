#!/usr/bin/env python3
"""dashboard — one read-only dashboard over every component installed beside it and bound in the project.

  python3 dashboard.py [--root DIR] [--host 127.0.0.1] [--port 8765] [--component CMD...]... [--list]
  python3 dashboard.py --root DIR [--workspace NAME] --json pages | page PATH     (the project's own pages, as a component)

The agent starts it: the person asks, the agent runs this script by the skill's path and gives the address;
no other start is offered.

The dashboard is a renderer and nothing else.  A component is any command that answers
`<command> --json pages` with a page manifest — its mount prefix, its navigation entries, the
patterns that turn an id in any text into a link, and its routes, each naming the subcommand
to run for a path and the view its answer is rendered with — and answers every other page
as `<command> --json <subcommand> ...` as the manifest said.  The browser therefore never
reads a record, a card or a file itself: every page is the component's own answer, so the
command line and the dashboard cannot disagree.

Components are mounted in this order, the first of a name and then the first of a mount winning:

  1. the kit's own: the skill directories beside this one, then the sibling plugins of a checkout and of a
     Claude Code marketplace cache (each at its newest version) — each skill with a
     `component.toml` naming its `command` (relative to that skill directory) and the
     project's `bindings` file — mounted when the bindings file exists at the project root;
     then the commands `flow` and `library` on PATH, when their bindings file exists;
  2. `--component CMD...` on the command line, then `dashboard.toml` at the project root, its `[[component]]` tables
     with a `command` list: one that names a component of the kit's replaces it, where that one stands;
  3. the `[[page]]` tables of `dashboard.toml`, which this script answers as a component of its own
     (`--json pages`, `--json page PATH`), one a workspace: a page is `title`, `path`, `view` and one of `run`
     (a command list run at the project root, no shell, its standard output the JSON answer) and `file`
     (a JSON file under the root), the other keys being its view's own; the command is the project's, run at
     each request and expected to write nothing.

So `/` opens the kit's workspace, `Research`, wherever the flow or the library is mounted.  The components' page is at
`/components`, a path no component's mount may take, and the header links to it only while a component reports a
problem: a manifest's `problems`, a manifest of a newer protocol, or a component that did not answer its manifest;
opening the components' page asks again each component that did not answer, and mounts one that now answers.

Views: `markdown` (a field rendered as Markdown), `lines` (a list of lines), `list` (the records of an
answer, laid as cards where the manifest has `card` and as a table of rows where it has none; the query
string is mapped to the command's flags, a `params` entry with `choices` is a select, and the answer's
`next` pages it), `table` (the zones of an answer: hands, the board's goals and directions, decks and piles of cards), `record` (one
answer's card, fields, body and sections), `tables` (several answers, one table each) and `check`
(problems, warnings, coverage).  The manifest's `card` key says how a record is laid on a card's face,
its `faces` declare the word, the sign and the colour of each kind (names from the palette this file owns), its `workspace`
groups its pages under one name in the header, its `protocol` is the number of the protocol it speaks, and its `home` is
the page its workspace's link goes to.  A view of another name is laid as `lines`.  Standard library only, no script in a page and nothing fetched
from another host; Markdown bodies use the `markdown` package when it is installed and fall back to
paragraphs otherwise.  Binds to localhost by default and writes nothing.  `--selftest` mounts stub
components and renders every view.
"""

import argparse
import html
import ipaddress
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import traceback
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode, urlparse

try:
    import markdown as _markdown
except ImportError:  # pragma: no cover
    _markdown = None

KNOWN = {"flow": "flow.toml", "library": "library.toml"}  # the commands found on PATH, and their bindings
TIMEOUT = 60
PROTOCOL = 1  # the manifest protocol this dashboard speaks
VIEWS = ("markdown", "lines", "list", "table", "record", "tables", "check")  # a route's view of any other name is laid as `lines`
COMPONENTS = "/components"  # the components' page: a path no component's mount takes, the link to it in the header shown while one reports a problem
_REQ = threading.local()  # the request being answered, for the header to mark its entry


class Refused(Exception):
    pass


def read_toml(path):
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise Refused(f"{path} does not parse: {e}")


# --- components --------------------------------------------------------------

class Component:
    def __init__(self, name, command, root):
        self.name, self.command, self.root = name, list(command), root
        self.manifest = None
        self.why = None  # why the last `load` refused, None while the component is mounted or not yet asked
        self.protocol, self.space, self.faces = PROTOCOL, name, {}

    def ask(self, *args):
        """One question, answered as JSON; a command that does not answer is an error dict."""
        what = f"{' '.join(self.command)} {' '.join(args)}"
        try:
            r = subprocess.run(self.command + ["--json"] + list(args), capture_output=True, text=True,
                               cwd=self.root, timeout=TIMEOUT)
        except (OSError, subprocess.TimeoutExpired) as e:
            return {"ok": False, "problems": [{"msg": f"{what}: {e}"}]}
        try:
            ans = json.loads(r.stdout)  # parsed first: a component may answer an object and exit non-zero, as `flow check` does
        except ValueError:
            ans = None
        if isinstance(ans, dict):
            return ans
        if r.returncode == 0:
            why = "printed no JSON object"
        else:
            lines = r.stderr.strip().splitlines()
            why = f"exited {r.returncode}" + (f": {lines[-1].strip()}" if lines else "")
        return {"ok": False, "problems": [{"msg": f"{what}: {why}"}]}

    def load(self):
        """Ask for the manifest and read it; a refusal is kept in `why` and raised."""
        try:
            self._load()
        except Refused as e:
            self.why = str(e)
            raise
        self.why = None
        return self

    def _load(self):
        ans = self.ask("pages")
        m = ans.get("pages")
        if not isinstance(m, dict) or not m.get("mount") or not isinstance(m.get("routes"), list):
            raise Refused(f"{self.name}: `pages` did not answer a manifest: {problem_of(ans)}")
        self.manifest = m
        self.protocol = protocol_of(m)
        self.space = space_of(self)
        self.faces = {}
        mount = m["mount"].rstrip("/") or "/"
        if mount == COMPONENTS or mount.startswith(COMPONENTS + "/"):
            raise Refused(f"{self.name}: its mount {mount} is the components' page's, which no component takes")
        self.mount = mount
        self.routes = []
        for rt in m["routes"]:
            rx = "^" + re.sub(r"\\\{(\w+)\\\}", lambda g: f"(?P<{g.group(1)}>[^/]+)", re.escape(rt["path"])) + "$"
            self.routes.append((re.compile(rx), rt))
        self.routes.sort(key=lambda x: "{" in x[1]["path"])  # fixed paths before templated ones
        self.links = [(re.compile(l["pattern"]), l["path"]) for l in m.get("links") or []]

    def route(self, path):
        for rx, rt in self.routes:
            m = rx.match(path)  # matched on the raw path, so an encoded `/` adds no segment
            if m:
                params = {k: unquote(v) for k, v in m.groupdict().items()}
                if any(v.startswith("-") for v in params.values()):  # an id or a key, never a flag
                    return None, None
                return rt, params
        return None, None


def protocol_of(m):
    """The manifest's protocol number; a manifest without one, or with one that is no whole number from 1, is read as 1."""
    p = m.get("protocol", 1)
    return p if isinstance(p, int) and not isinstance(p, bool) and p >= 1 else 1


def space_of(c):
    """A component's workspace: the manifest's `workspace`, else its title, else its name: a workspace of its own."""
    m = getattr(c, "manifest", None) or {}
    for w in (m.get("workspace"), m.get("title"), getattr(c, "name", None)):
        if isinstance(w, str) and w.strip():
            return w.strip()
    return "Components"


def home_of(c):
    """The component's home page where its manifest names one: a path with one `/` first and no backslash (`/\\x` reads as `//x`)."""
    home = c.manifest.get("home")
    return home if isinstance(home, str) and re.fullmatch(r"/(?![/\\])[^\\]*", home) else None


def problem_of(ans):
    return "; ".join(str(p.get("msg")) for p in ans.get("problems") or []) or "the component did not answer"


def find_root(start):
    p = Path(start).resolve()
    for cand in (p, *p.parents):
        if any((cand / f).is_file() for f in ("dashboard.toml", *KNOWN.values())):
            return cand
    raise Refused(f"no dashboard.toml, flow.toml or library.toml found above {start}")


def _version_key(name):
    return tuple(int(x) if x.isdigit() else -1 for x in re.split(r"[.\-+]", name))


def sibling_components(skills):
    """The `component.toml` files a dashboard at `skills/dashboard` can see, in order: the skill
    directories beside it (one plugin, or every skill flat in an agent's directory); the sibling
    plugins of a checkout (`plugins/<plugin>/skills/<skill>`); the sibling plugins of a Claude
    Code marketplace cache (`<marketplace>/<plugin>/<version>/skills/<skill>`), each plugin at its
    newest version."""
    out = list(sorted(skills.glob("*/component.toml")))
    plugin = skills.parent
    try:
        out += sorted(p for p in plugin.parent.glob("*/skills/*/component.toml") if p.parents[2] != plugin)
    except OSError:
        pass
    # The marketplace walk runs only where the layout is one: the plugin directory is a version
    # (`<marketplace>/<plugin>/<version>/skills`).  A flat `.agents/skills` or a checkout's
    # `plugins/<plugin>/skills` is not, and walking two levels up from it would read the
    # project's parent or the filesystem root.
    if not re.fullmatch(r"v?\d+(?:\.\d+)*(?:[.\-+][\w.]+)?", plugin.name):
        return out
    market = plugin.parent.parent
    try:
        for other in sorted(d for d in market.glob("*") if d.is_dir() and d != plugin.parent):
            versions = sorted((v for v in other.glob("*") if v.is_dir() and (v / "skills").is_dir()), key=lambda v: _version_key(v.name))
            if versions:
                out += sorted(versions[-1].glob("skills/*/component.toml"))
    except OSError:
        pass
    return out


# --- a project's pages -------------------------------------------------------

PAGE_TIMEOUT = 30  # seconds a page's command may run
PAGE_SPACE = "Project"  # the workspace of a page that names none
PAGE_OWN = ("title", "path", "view", "run", "file", "workspace")  # the keys of a `[[page]]` that are not the route's own
PAGE_PATH = re.compile(r"[A-Za-z0-9-]+(?:/[A-Za-z0-9-]+)*")


def load_pages(root):
    """(pages, problems) from the `[[page]]` tables of `dashboard.toml`: each valid page a dict with its workspace set, each bad
    entry named once in the problems, the others kept.  Of two pages on one path the first is kept."""
    dt = root / "dashboard.toml"
    entries = read_toml(dt).get("page", []) if dt.is_file() else []
    if not isinstance(entries, list):
        return [], ["dashboard.toml: `page` is not a list of [[page]] tables"]
    pages, problems, paths = [], [], {}
    for i, e in enumerate(entries, 1):
        if not isinstance(e, dict):
            problems.append(f"dashboard.toml: page {i} is not a table")
            continue
        who = f"dashboard.toml: page {i}" + (f" ({e['path']})" if isinstance(e.get("path"), str) else "")
        bad = []
        for k in ("title", "path", "view"):
            if not isinstance(e.get(k), str) or not e[k].strip():
                bad.append(f"no `{k}`")
        if not bad:
            if e["view"] not in VIEWS:
                bad.append(f"view `{e['view']}` is none of {', '.join(VIEWS)}")
            if not PAGE_PATH.fullmatch(e["path"]):
                bad.append(f"path `{e['path']}` is not one or more segments of letters, digits and hyphens")
            elif e["path"] in paths:
                bad.append(f"path `{e['path']}` is page {paths[e['path']]}'s too")
        if ("run" in e) == ("file" in e):
            bad.append("it needs one of `run` and `file`, and not both")
        elif "run" in e and not (isinstance(e["run"], list) and e["run"] and all(isinstance(x, str) and x for x in e["run"])):
            bad.append("`run` is not a command list of strings")
        elif "file" in e and not (isinstance(e["file"], str) and e["file"].strip()):
            bad.append("`file` is not a path")
        if "workspace" in e and not (isinstance(e["workspace"], str) and e["workspace"].strip()):
            bad.append("`workspace` is not a name")
        if not bad and e["view"] == "tables":
            ts = e.get("tables")
            if not (isinstance(ts, list) and ts and all(isinstance(t, dict) and (t.get("title") or t.get("field")) for t in ts)):
                bad.append("view `tables` needs `tables`, each with a `title` or a `field`")
        if bad:
            problems.append(f"{who}: {'; '.join(bad)}; the page is not served")
            continue
        paths[e["path"]] = i
        pages.append(dict(e, workspace=e["workspace"].strip() if "workspace" in e else PAGE_SPACE))
    return pages, problems


def page_spaces(pages, problems):
    """The workspaces the pages are mounted in, as {name: mount}: one component each, `/pages` for the default workspace and
    `/pages-<name>` for another.  A project whose entries are all bad still gets the default one, to carry the problems."""
    names = list(dict.fromkeys(p["workspace"] for p in pages)) or ([PAGE_SPACE] if problems else [])
    out = {n: "/pages" for n in names if n == PAGE_SPACE}
    for n in names:
        if n not in out:
            slug = base = re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-") or "workspace"
            k = 2
            while f"/pages-{slug}" in out.values():
                slug, k = f"{base}-{k}", k + 1
            out[n] = f"/pages-{slug}"
    return {n: out[n] for n in names}


def pages_manifest(root, space):
    pages, problems = load_pages(root)
    spaces = page_spaces(pages, problems)
    if space not in spaces:
        raise Refused(f"no page of the workspace {space!r} in dashboard.toml")
    mount = spaces[space]
    mine = [p for p in pages if p["workspace"] == space]
    routes = []
    for p in mine:
        rt = {k: v for k, v in p.items() if k not in PAGE_OWN}
        if p["view"] == "tables":  # every table is a question to the page's own command
            rt["tables"] = [dict(t, run=["page", p["path"]]) for t in p["tables"]]
        routes.append(dict(rt, path=f"{mount}/{p['path']}", view=p["view"], run=["page", p["path"]], title=p["title"]))
    m = {"component": mount[1:], "protocol": PROTOCOL, "title": space, "workspace": space, "mount": mount,
         "nav": [{"label": p["title"], "path": f"{mount}/{p['path']}"} for p in mine], "routes": routes}
    if mine:
        m["home"] = f"{mount}/{mine[0]['path']}"
    if space == next(iter(spaces)) and problems:  # the first component of the pages answers for the bad entries
        m["problems"] = problems
    return m


def page_answer(root, path, timeout=None):
    """One page's answer: the JSON object its command prints at the project root, or its file's; any failure is `ok: false`."""
    timeout = timeout or PAGE_TIMEOUT

    def bad(msg):
        return {"ok": False, "problems": [{"msg": msg}]}

    pages, _ = load_pages(root)
    page = next((p for p in pages if p["path"] == path), None)
    if page is None:
        return bad(f"page {path} does not exist")
    if "run" in page:
        cmd = " ".join(page["run"])
        try:  # a session of its own, so that the limit stops the command's children too
            proc = subprocess.Popen(page["run"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=root, start_new_session=True)
        except OSError as e:
            return bad(f"`{cmd}` did not start: {e}")
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                proc.kill()
            proc.communicate()
            return bad(f"`{cmd}` ran past {timeout:g} seconds")
        r = types.SimpleNamespace(returncode=proc.returncode, stdout=out, stderr=err)
        if r.returncode != 0:
            tail = (r.stderr.strip().splitlines() or [""])[-1]
            return bad(f"`{cmd}` exited {r.returncode}" + (f": {tail}" if tail else ""))
        text, what = r.stdout, f"`{cmd}`"
    else:
        f = (root / page["file"]).resolve()
        if not f.is_relative_to(root.resolve()):
            return bad(f"file {page['file']} is outside the project root")
        try:
            text = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            return bad(f"file {page['file']} cannot be read: {getattr(e, 'strerror', None) or e}")
        what = f"file {page['file']}"
    try:
        ans = json.loads(text)
    except ValueError:
        ans = None
    if not isinstance(ans, dict):
        return bad(f"{what} holds no JSON object")
    ans.setdefault("ok", True)
    return ans


def discover(root, extra=(), skills=None):
    """The components in the order they are mounted: the kit's own (the skills beside this one, a sibling plugin's, then `flow` and
    `library` on PATH), then the by-hand `--component`s and the `[[component]]` tables of `dashboard.toml`, then the pages' components.
    A project's component that names one the kit has stands in that one's place, so the kit's workspace stays first."""
    comps, seen = [], set()

    def add(name, command):
        if name in seen:
            return
        seen.add(name)
        comps.append(Component(name, command, root))

    skills = skills or Path(__file__).resolve().parent.parent.parent
    for ct in sibling_components(skills):
        c = read_toml(ct)
        cmd, bindings = c.get("command"), c.get("bindings")
        if not isinstance(cmd, list) or not cmd or not bindings or not (root / bindings).is_file():
            continue
        cmd = [str(ct.parent / x) if (ct.parent / x).is_file() else sys.executable if x == "python3" else str(x) for x in cmd]
        add(c.get("name") or ct.parent.name, cmd)
    for name, bindings in KNOWN.items():
        if (root / bindings).is_file() and shutil.which(name):
            add(name, [shutil.which(name)])
    kit, mine = set(seen), set()

    def own(name, command):
        if name in mine:
            return
        mine.add(name)
        if name in kit:  # the kit's component of this name is replaced where it stands
            comps[next(i for i, c in enumerate(comps) if c.name == name)] = Component(name, command, root)
        else:
            add(name, command)

    for i, cmd in enumerate(extra):
        own(f"component-{i + 1}", cmd)
    dt = root / "dashboard.toml"
    if dt.is_file():
        for i, c in enumerate(read_toml(dt).get("component", [])):
            cmd = c.get("command")
            if not isinstance(cmd, list) or not cmd:
                raise Refused(f"dashboard.toml: component {i + 1} has no command list")
            cmd = [str(root / x) if (root / x).is_file() else str(x) for x in cmd]
            own(c.get("name") or Path(cmd[-1]).stem, cmd)
    if dt.is_file():  # last: the project's pages, one component a workspace
        pages, problems = load_pages(root)
        for space, mount in page_spaces(pages, problems).items():  # the pages are a component of this script's own, one a workspace
            add(mount[1:], [sys.executable, str(Path(__file__).resolve()), "--root", str(root), "--workspace", space])
    return comps


def load_all(comps):
    """(mounted, unanswered): each component loaded, the first of each mount kept, and the reason of each one that
    did not answer a manifest, or answered one the dashboard cannot mount, which is held for the components' page."""
    loaded, unanswered = [], []
    for c in comps:
        try:
            loaded.append(c.load())
        except Refused as e:
            unanswered.append(str(e))
    return first_per_mount(loaded), unanswered


def first_per_mount(comps):
    """The loaded components, the first of each mount kept: a command mounted by hand under its own
    name may answer the mount of a component found after it, and two never share one."""
    seen = set()
    return [c for c in comps if not (c.mount in seen or seen.add(c.mount))]


class Live:
    """The site the server answers with.  Each component is kept, in its start-up order; opening the components' page asks
    again each one that did not answer, and the site is then rebuilt under a lock: a request takes the site once, so the
    server's threads see one site, never a half-built one."""

    def __init__(self, comps):
        self.order = list(comps)
        self.lock = threading.Lock()
        self.site = self.built()

    def built(self):
        """The site of the components that answer, the first of each mount kept, and the reasons of the rest."""
        return Site(first_per_mount([c for c in self.order if c.manifest and c.why is None]), [c.why for c in self.order if c.why])

    def ask_again(self):
        with self.lock:
            pending = [c for c in self.order if c.why]
            for c in pending:
                try:
                    c.load()
                except Refused:
                    pass  # `why` holds the new reason
            if pending:
                self.site = self.built()

    def respond(self, path):
        if urlparse(path).path.rstrip("/") == COMPONENTS:  # no other request asks a component again
            self.ask_again()
        return respond(self.site, path)

    def error(self, title, msg, code):
        return self.site.error(title, msg, code)


# --- rendering -----------------------------------------------------------------

def esc(x):
    return html.escape("" if x is None else str(x))


class Renderer:
    def __init__(self, comps):
        self.links = [(rx, path) for c in comps for rx, path in c.links]

    def _href(self, path, m):
        groups = [m.group(0)] + [g if g is not None else "" for g in m.groups()]
        href = path
        for i, g in enumerate(groups):
            href = href.replace("{%d}" % i, quote(g, safe=""))
        return re.sub(r"#$", "", href)

    def _link(self, path, m):
        return f'<a class="id" href="{esc(self._href(path, m))}">{esc(m.group(0))}</a>'

    def href(self, text):
        """Where an id leads, by the first link pattern that matches the whole of it; None where none does."""
        for rx, path in self.links:
            m = rx.fullmatch(text)
            if m:
                return self._href(path, m)
        return None

    def autolink(self, h):
        """Link every component's ids in the text nodes of an HTML fragment, never inside a tag or an <a>."""
        out, in_a = [], 0
        for part in re.split(r"(<[^>]+>)", h):
            if part.startswith("<"):
                if re.match(r"<a[\s>]", part):
                    in_a += 1
                elif part.startswith("</a"):
                    in_a = max(0, in_a - 1)
                out.append(part)
            elif in_a:
                out.append(part)
            else:
                for rx, path in self.links:
                    # a link made by an earlier pattern is left alone
                    part = "".join(x if x.startswith("<") else rx.sub(lambda m: self._link(path, m), x)
                                   for x in re.split(r"(<a [^>]*>[^<]*</a>)", part))
                out.append(part)
        h = "".join(out)
        return re.sub(r"<code>(<a class=\"id\"[^>]*>[^<]*</a>)</code>", r"\1", h)

    def inline(self, text):
        h = esc(text)
        h = re.sub(r"`([^`]+)`", r"<code>\1</code>", h)
        h = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", h)
        h = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", h)
        h = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", h)
        return self.autolink(h)

    def block(self, text):
        text = re.sub(r"(?<=\S)\n(?=\*\*[^*\s])", "\n\n", text or "")  # a bold label opens a paragraph
        if _markdown:
            # a record's body is prose: a `<` in it is a character, never a tag the browser runs, and in a
            # code span it is shown as written
            md = _markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"])
            try:
                md.preprocessors.deregister("html_block")
                md.inlinePatterns.deregister("html")
                h = md.convert(text)
            except (KeyError, ValueError, AttributeError):  # a Markdown without these names: escape before
                h = _markdown.markdown(text.replace("<", "&lt;"), extensions=["tables", "fenced_code", "sane_lists"])
            h = re.sub(r'<a href="([^"]*)"', lambda m: m.group(0) if safe_url(html.unescape(m.group(1))) else "<a", h)
        else:
            h = "".join(f"<p>{esc(p)}</p>" for p in re.split(r"\n\s*\n", text) if p.strip())
        return self.autolink(h)


CSS = """
:root{color-scheme:light dark;--bg:#e4e8df;--fg:#1d1c1a;--mut:#4f4d47;--line:rgba(0,0,0,.3);--bar:rgba(255,255,255,.5);--acc:#1c4a9a;
--code:rgba(255,255,255,.55);--ok:#1a5231;--bad:#8a1c12;
--paper:#f8f5ee;--wait:#e0ddd3;--ink:#1d1c1a;--lab:#5a564d;--hair:#cfcabd;--plink:#1c4a9a;--pcode:#ebe7dc;
--serif:Georgia,'Iowan Old Style','Times New Roman',serif;--mono:ui-monospace,'SF Mono',Menlo,Consolas,monospace;
--shadow:0 1px 2px rgba(0,0,0,.28),0 6px 14px rgba(0,0,0,.2)}
@media (prefers-color-scheme:dark){:root{--bg:#22332d;--fg:#eef1ea;--mut:#bcc6bd;--line:rgba(255,255,255,.3);--bar:rgba(0,0,0,.22);
--acc:#9fc2ff;--code:rgba(0,0,0,.28);--ok:#8fd9a8;--bad:#ffa59b}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:var(--acc)}a:focus-visible{outline:2px solid currentColor;outline-offset:2px}
header{background:var(--bar);border-bottom:1px solid var(--line)}
header .in{max-width:1500px;margin:0 auto;padding:14px 32px;display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 22px}
header a{color:var(--fg)}header a[aria-current="page"]{font-weight:700}
header .ws{display:flex;flex-wrap:wrap;gap:4px 14px}
header .ws a{color:var(--mut)}header .ws a[aria-current]{color:var(--fg)}
header .brand{font:700 18px var(--serif);text-decoration:none}
header .sep{color:var(--mut)}
main{max-width:1500px;margin:0 auto;padding:28px 32px 48px}
h1{font:700 24px/1.25 var(--serif);margin:0 0 12px}
h2{font:700 20px/1.25 var(--serif);margin:1.6em 0 .5em}
h3{font-size:1em;margin:1.2em 0 .4em;color:var(--mut)}
a.id{font-family:var(--mono);font-size:.9em;white-space:nowrap;text-decoration:none}
a.id:hover{text-decoration:underline}
code{font-family:var(--mono);font-size:.88em;background:var(--code);padding:1px 4px;border-radius:4px}
pre{background:var(--code);padding:10px;border-radius:6px;overflow-x:auto;white-space:pre-wrap}pre code{padding:0}
.mut{color:var(--mut)}.small{font-size:.87em}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.meta{color:var(--mut);font-size:13px;margin:0 0 14px}
table{border-collapse:collapse;width:100%}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:.82em;text-transform:uppercase;letter-spacing:.04em;color:var(--mut);font-weight:600}
table.kv th{width:10em;text-transform:none;letter-spacing:0;font-size:.9em}
.table-wrap{overflow-x:auto}
.ok{color:var(--ok)}.bad{color:var(--bad)}
ul.recs{list-style:none;padding:0;margin:0}ul.recs li{padding:6px 0;border-top:1px solid var(--hair)}ul.recs li:first-child{border-top:0}
input,select,button{font:inherit;font-size:14px;min-height:44px;padding:0 10px;border:1px solid #8fa0b3;border-radius:6px;background:var(--paper);color:var(--ink)}
input::placeholder{color:var(--lab)}
button{padding:0 18px;font-weight:700;cursor:pointer}
.filters{display:flex;flex-wrap:wrap;align-items:flex-end;gap:10px 14px;margin:0 0 14px;padding:12px 14px;border:1px solid var(--line);border-radius:10px;background:var(--bar)}
.filters label{display:flex;flex-direction:column;gap:3px;font-size:12px;color:var(--mut)}
.filters label.flag{flex-direction:row;align-items:center;gap:6px;min-height:44px;font-size:14px;color:var(--fg)}
.filters input[type=checkbox]{min-height:0;width:18px;height:18px}
.filters input[type=text]{width:min(220px,100%)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:16px}
.panel{background:var(--paper);color:var(--ink);border-radius:10px;padding:12px 18px;box-shadow:var(--shadow)}
.panel a{color:var(--plink)}.panel code{background:var(--pcode)}.panel h2{margin-top:.2em;font-size:17px}
.panel th{color:var(--lab)}.panel th,.panel td{border-bottom-color:var(--hair)}
.panel pre{background:var(--pcode)}
.body{padding:4px 0;font-size:15px;line-height:1.55}.panel .body{padding:4px 6px}.body p{margin:.6em 0}.body h2{margin-top:1.2em}
.badge{display:inline-block;padding:1px 7px;border-radius:99px;background:#e2dfd5;color:#44423d;font-size:.8em;font-weight:700;white-space:nowrap;vertical-align:1px}
.s-ready{background:#d6ecdd;color:#1a5231}.s-held{background:#d7e3f6;color:#1f4179}
.s-parked{background:#f4e3b5;color:#5f4200}.s-blocked{background:#f4d5ce;color:#7f2015}
.cards{display:flex;flex-wrap:wrap;gap:16px}
.cd{--p:var(--paper);--band:#5b6068;--plate:transparent;--frame:linear-gradient(#b5b1a6,#b5b1a6);--w:1px;--lines:0 0 0 0 transparent;--glow:0 0 0 0 transparent;
width:240px;max-width:100%;min-height:336px;display:flex;flex-direction:column;overflow:hidden;border-radius:10px;
border:var(--w) solid transparent;background:linear-gradient(var(--p),var(--p)) padding-box,var(--frame) border-box;
box-shadow:var(--lines),var(--glow),var(--shadow);color:var(--ink);text-decoration:none;font-size:11.5px;line-height:1.35}
.cd.wt{--p:var(--wait)}
.cd.f1{--frame:linear-gradient(#8e8a7f,#8e8a7f)}
.cd.fs{--w:4px;--frame:linear-gradient(135deg,#7b848e 0%,#f2f5f7 22%,#9aa3ad 45%,#e6eaee 68%,#6f7882 100%);
--lines:inset 0 0 0 1px #5b636c,0 0 0 1px #5b636c;--glow:0 0 12px rgba(226,232,238,.45);
--plate:linear-gradient(115deg,#d9dee3 0%,#f7f8fa 40%,#cfd5db 75%,#eceff2 100%)}
.cd.fg{--w:6px;--frame:linear-gradient(135deg,#8a6410 0%,#f6dc86 22%,#b98a1c 45%,#fbeeb4 68%,#8a6410 100%);
--lines:inset 0 0 0 1px #6e4f08,0 0 0 1px #6e4f08;--glow:0 0 16px rgba(244,205,96,.6);
--plate:linear-gradient(115deg,#f1d687 0%,#fff6d8 38%,#efd07a 72%,#fbeebb 100%)}
.cd .band{display:flex;align-items:center;gap:6px;padding:5px 8px;background:var(--band);color:#fff;min-height:30px}
.cd .pip{min-width:20px;height:20px;padding:0 5px;border-radius:10px;background:#fff;color:#1d1c1a;font-size:12px;font-weight:700;line-height:20px;text-align:center}
.cd .cid{margin-left:auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font:11px var(--mono)}
.cd svg{flex:none}
.cd .plate{display:block;padding:9px 11px 8px;background:var(--plate)}
.cd .ttl{display:block;font:700 14.5px/1.25 var(--serif);overflow-wrap:anywhere}
.cd .tl{display:flex;align-items:center;gap:6px;padding:4px 11px;border-top:1px solid var(--hair);border-bottom:1px solid var(--hair);font-size:11px;color:#4a473f}
.cd .tl b{font-weight:700;white-space:nowrap}.cd .tl i{font-style:normal;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cd .box{flex:1 1 auto;min-height:0;display:flex;flex-direction:column;gap:6px;padding:8px 11px 7px}
.cd .sum{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:6;line-clamp:6;overflow:hidden;font-size:12px;line-height:1.4;color:#2b2925;overflow-wrap:anywhere}
.cd .nos{font-size:12px;font-style:italic;color:var(--lab)}
.cd .lns{margin-top:auto;display:flex;flex-direction:column;gap:3px}
.cd .ln{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cd .ln b{font-size:9.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--lab)}
.cd .ms{display:flex;align-items:center;gap:10px;padding:5px 11px 0;font-size:9.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--lab)}
.cd .m{display:flex;align-items:center;gap:5px}.cd .m+.m{margin-left:auto}
.cd .foot{display:flex;align-items:center;gap:6px;padding:6px 9px 7px;font-size:10.5px}
.cd .foot .badge{font-size:10.5px;vertical-align:baseline}
.cd .pl{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#4a473f}
.zone{display:flex;flex-direction:column;gap:14px;margin:0}
.zone.sep{padding-top:24px;border-top:1px solid var(--line);margin-top:36px}
.hands{display:flex;flex-wrap:wrap;align-items:flex-start;gap:36px 40px}
.hands+.hands{margin-top:36px}
.zh{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px}.zh h2{margin:0}
.zh .note{font-size:13px;color:var(--mut)}
.void{flex:1 0 88px;max-width:240px;min-height:64px;display:flex;align-items:center;justify-content:center;padding:8px;border:2px dashed var(--line);border-radius:10px;font-size:13px;text-align:center;color:var(--mut)}
.bare{flex-direction:row;flex-wrap:wrap;gap:8px 32px}
.row{display:flex;flex-wrap:wrap;align-items:flex-start;gap:16px}
.pack{width:150px;display:flex;flex-direction:column;gap:10px}
.pack .note{font-size:12px;color:var(--mut)}.pack a{color:var(--fg);font-size:13px}
.stack{position:relative;width:132px;height:180px}
.back{position:absolute;left:0;top:0;width:120px;height:168px;border-radius:9px;background:#243242;border:1px solid #8fa0b3}
.back.b3{left:12px;top:12px;background:#1a2430}.back.b2{left:6px;top:6px;background:#1f2b39}
.back.b1{display:flex;flex-direction:column;align-items:center;justify-content:center;box-shadow:inset 0 0 0 5px #243242,inset 0 0 0 6px #8fa0b3;color:#fff}
.back b{font:700 34px/1.1 var(--serif)}.back span{font-size:12px}
.piles{display:flex;flex-wrap:wrap;align-items:flex-start;gap:16px 40px}
.pile{display:flex;align-items:center;gap:14px;color:var(--fg);text-decoration:none}
.pile .pb{width:70px;height:98px;display:flex;align-items:center;justify-content:center;flex:none;border-radius:7px;background:#243242;border:1px solid #8fa0b3;box-shadow:4px 4px 0 #1a2430;color:#fff;font:700 24px var(--serif)}
.pile .pt{display:flex;flex-direction:column}.pile b{text-decoration:underline}.pile span.n{font-size:12px;color:var(--mut)}
.rec{display:flex;flex-wrap:wrap;align-items:flex-start;gap:32px 40px}
.rec .face{width:384px;flex:none}.rec .big{zoom:1.6}
.rec .main{flex:999 1 560px;min-width:0;display:flex;flex-direction:column;gap:24px}
.rec .main h2,.sec h2{margin:0;font-size:17px}
.sec{display:flex;flex-direction:column;gap:10px;margin:0}
.article{padding:20px 24px}.article h1{margin:0 0 12px;font-size:22px}
.article p{margin:0 0 10px;font-size:15px;line-height:1.55}.article .body{padding:0}
.dl{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px 16px;margin:14px 0 0;padding-top:14px;border-top:1px solid var(--hair);font-size:12.5px}
.dl dt{font-size:10px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;color:var(--lab)}.dl dd{margin:0;overflow-wrap:anywhere}
.minis{display:flex;flex-wrap:wrap;gap:12px}
.mini{width:250px;max-width:100%;min-height:76px;display:flex;flex-direction:column;overflow:hidden;border-radius:8px;border:1px solid #b5b1a6;background:var(--paper);color:var(--ink);text-decoration:none}
.mini .mb{display:flex;align-items:baseline;gap:8px;padding:3px 9px;background:var(--band,#5b6068);color:#fff;font-size:11px}
.mini .mb i{font:normal 11px var(--mono)}.mini .mb em{margin-left:auto;font-style:normal}
.mini .mt{padding:7px 9px 8px;font:700 13px/1.25 var(--serif);overflow-wrap:anywhere}
@media (max-width:640px){header .in{gap:6px 14px;padding:12px 16px}main{padding:20px 16px 40px}.article{padding:16px}}
@media (max-width:480px){.rec .face{width:312px}.rec .big{zoom:1.3}}
@media (max-width:360px){.rec .face{width:264px}.rec .big{zoom:1.1}}
"""


def param_name(p):
    """A query parameter of a `list` route: a word, or `{"name", "choices"}` for one with a fixed set of values."""
    return p["name"] if isinstance(p, dict) else p


def badge(v):
    """One badge per value: a finding's forms come as `formal, stated`, each its own word and colour."""
    if v in (None, ""):
        return ""
    return " ".join(f'<span class="badge s-{esc(w.lower())}">{esc(w)}</span>' for w in str(v).split(", "))


def dig(obj, path):
    """`records.0.read.grade` into an answer; None where the path leads nowhere."""
    cur = obj
    for part in str(path).split("."):
        if isinstance(cur, list) and part.isdigit():
            cur = cur[int(part)] if int(part) < len(cur) else None
        elif isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
    return cur


_SCHEME = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*):")


def safe_url(url):
    """Whether the page may carry `url` as a link: http, https, mailto or a relative path.  Any other scheme
    (`javascript:` above all) is shown as text, since a script on the dashboard's origin reads every page of it."""
    m = _SCHEME.match(re.sub(r"[\x00-\x20]", "", str(url)))  # a browser drops these before it reads the scheme
    return not m or m.group(1).lower() in ("http", "https", "mailto")


def fmt(R, v, href=None):
    if v is None or v == [] or v == {} or v == "":
        return ""
    if href:
        url = href.replace("{}", str(v))
        return f'<a href="{esc(url)}" rel="noreferrer">{esc(v)}</a>' if safe_url(url) else esc(v)
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, dict):
        return "<br>".join(f"<b>{esc(k)}</b>: {fmt(R, x)}" for k, x in v.items() if x not in (None, "", []))
    if isinstance(v, list):
        return "<br>".join(fmt(R, x) for x in v)
    return R.inline(v)


STATE_COLS = ("state", "standing", "status", "forms", "grade", "read.grade")


# --- the card's face -----------------------------------------------------------

_SVG = ('<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#ffffff" stroke-width="1.5" '
        'stroke-linecap="round" stroke-linejoin="round">%s</svg>')
# The palette the dashboard owns: the names a component's `faces` may use.  A colour is a band colour (white text on
# each at 4.5:1 or better), a sign an inline stroke SVG, never an emoji.  The dashboard holds no kind: which kind
# takes which colour and sign is the component's declaration.
PALETTE = {"violet": "#6a4c9c", "blue": "#2a5599", "teal": "#1d6b5c", "brick": "#9a3a2e", "ink": "#1f2a36", "bronze": "#8a5a1c",
           "slate": "#4a5560", "indigo": "#1616c5", "green": "#0e810e", "magenta": "#c5167f", "orchid": "#b416c5", "wine": "#6b2447"}
SIGNS = {
    "bulb": _SVG % '<path d="M8 1.5a4.5 4.5 0 0 0-2.5 8.2V11h5V9.7A4.5 4.5 0 0 0 8 1.5z"/><path d="M6 12.8h4M6.8 14.5h2.4"/>',
    "query": _SVG % '<circle cx="8" cy="8" r="6.3"/><path d="M6.2 6.3a1.9 1.9 0 1 1 2.8 1.7c-.6.3-1 .8-1 1.4M8 11.6v.1"/>',
    "check": _SVG % '<rect x="2.5" y="2.5" width="11" height="11" rx="2"/><path d="M5.2 8.3l2 2 3.6-4.3"/>',
    "gem": _SVG % '<path d="M8 1.8l5.4 6.2L8 14.2 2.6 8z"/><path d="M5.6 8L8 10.6 10.4 8"/>',
    "flag": _SVG % '<path d="M4 14.5V2M4 2.5h7.5l-1.8 3 1.8 3H4"/>',
    "compass": _SVG % '<circle cx="8" cy="8" r="6.3"/><path d="M10.6 5.4L9 9 5.4 10.6 7 7z"/>',
    "book": _SVG % '<path d="M3 2.5h8.5A1.5 1.5 0 0 1 13 4v9.5H4.5A1.5 1.5 0 0 1 3 12z"/><path d="M3 12a1.5 1.5 0 0 1 1.5-1.5H13"/>',
    "star": _SVG % '<path d="M8 1.8l1.9 4 4.3.5-3.2 3 .9 4.3L8 11.4l-3.9 2.2.9-4.3-3.2-3 4.3-.5z"/>',
    "bolt": _SVG % '<path d="M9 1.5L3.5 9H8l-1 5.5L12.5 7H8z"/>',
    "eye": _SVG % '<path d="M1.5 8S4 3.5 8 3.5 14.5 8 14.5 8 12 12.5 8 12.5 1.5 8 1.5 8z"/><circle cx="8" cy="8" r="2"/>',
    "bubble": _SVG % '<path d="M2.5 3h11v7.5h-6L4.5 13.5v-3h-2z"/>',
    "flask": _SVG % '<path d="M6.3 1.8h3.4M7 1.8v4.5L3 13.2h10L9 6.3V1.8"/>',
}
WAITING = ("parked", "blocked")  # the standings whose card lies on greyer paper
GEM = {"f0": "#8b877c", "f1": "#6f6b61", "fs": "#5f6973", "fg": "#a37410"}
DIAMOND = '<path d="M%d 1l5 5-5 5-5-5z" fill="%s" stroke="%s" stroke-width="1.3"/>'
BAR = '<rect x="%d" y="1" width="6" height="10" rx="1.5" fill="%s" stroke="%s" stroke-width="1.3"/>'


def cap(s):
    return s[:1].upper() + s[1:]


def fill_path(path, rec):
    """A route's path with each `{field}` filled from the record's own scalar fields."""
    for k, x in rec.items():
        if isinstance(x, (str, int)) and not isinstance(x, bool):
            path = path.replace("{%s}" % k, quote(str(x), safe=""))
    return path


def level_of(scale, v):
    """1-based place of `v` in a scale given in rising order, 0 where it is not judged or not a level of it."""
    return scale.index(v) + 1 if isinstance(scale, list) and isinstance(v, str) and v in scale else 0


def frame_of(i, n):
    """The frame of level `i` of `n`: none judged, the first level plain, the last gold, those between silver."""
    return "f0" if i <= 0 else "fg" if i >= n else "f1" if i == 1 else "fs"


def filled(i, n, of=3):
    """How many of `of` gems or bars level `i` of `n` fills: one for the first, all for the last, in proportion between."""
    return 0 if i <= 0 else of if i >= n else 1 if i == 1 else max(1, min(of - 1, int(of * i / n + 0.5)))


def meter_html(m, i, n, cls):
    word = str(m["scale"][i - 1]) if i else "not judged"
    k = filled(i, n)
    if m.get("frame"):
        gem = GEM[cls]
        s = "".join(DIAMOND % (6 + 12 * j, gem if j < k else "none", gem) for j in range(3))
        svg = f'<svg role="img" aria-label="{esc(m["label"])}: {esc(word)}" width="36" height="12" viewBox="0 0 36 12">{s}</svg>'
    else:
        bar = "#1d1c1a" if i else GEM["f0"]
        s = "".join(BAR % (1 + 10 * j, bar if j < k else "none", bar) for j in range(3))
        svg = f'<svg role="img" aria-label="{esc(m["label"])}: {esc(word)}" width="28" height="12" viewBox="0 0 28 12">{s}</svg>'
    return f'<span class="m" title="{esc(m["label"])}: {esc(word)}">{esc(m["label"])} {svg}</span>'


def excerpt(md, limit=600):
    """The first lines of a Markdown body as plain text, for a face whose record has no summary: headings, rules, tables, fenced
    code, comments and link definitions are passed over, and the marks of what stays are dropped.  The caller escapes it."""
    span = r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)"  # a code span, its backticks paired as Markdown pairs them
    kept, size, fence, quoted, comment, table, prose = [], 0, "", False, False, False, False
    for ln in str(md).splitlines():
        s = ln.strip()
        q = re.match(r"(?:>\s*)*", s)[0]
        s = s[len(q):]
        if fence and not (quoted and not q):  # a fence opened in a quotation ends with it
            if s.startswith(fence) and set(s) == {fence[0]}:
                fence = ""
            continue
        fence = ""
        if comment:
            _, end, s = s.partition("-->")
            if not end:
                continue
            comment = False
        if "<!--" in s:
            out, i = [], 0
            for m in re.finditer(span + r"|<!--", s):
                if m[1] or m.start() < i:  # a comment quoted in backticks stays
                    continue
                out.append(s[i:m.start()])
                end = s.find("-->", m.end())
                comment, i = end < 0, len(s) if end < 0 else end + 3
                if comment:
                    break
            s = "".join(out) + s[i:]
        s = s.strip()
        under, prose = prose, False  # whether the line over this one is text that was kept
        if under and re.fullmatch(r"=+|-+", s):  # a setext heading: the line over its underline is its text
            size -= len(kept.pop())
            continue
        if "|" in s and re.fullmatch(r"[|: -]*-[|: -]*", s):  # a table with no leading bar: its head is the line over this one
            table = True
            if under:
                size -= len(kept.pop())
            continue
        table = table and "|" in s
        if table or not s or re.match(r"""#{1,6}(\s|$)|\||(?P<rule>[-*_])(\s*(?P=rule)){2,}$|\[\^[^\]]+\]:|\[[^\]]+\]:\s*\S+(\s+["'(].*)?$""", s):
            continue
        s = re.sub(r"^(?:(?:[-*+]|\d{1,2}[.)])(?:\s+|$)(?:\[[ xX]\]\s+)?)+", "", s)
        mark = re.match(r"(`{3,})(?=[^`]*$)|(~{3,})", s)  # backticks after backticks are a code span, not a fence
        if mark:
            fence, quoted = mark[0], bool(q)
            continue
        if s:
            prose = True
            kept.append(s[:4 * limit])  # one very long line is cut too
            size += len(kept[-1])
            if size >= limit:
                break
    code = []

    def keep(m):  # what stands between backticks is printed as it is
        code.append(m[2].strip())
        return f"\0{len(code) - 1}\0"

    text = re.sub(span, keep, " ".join(kept).replace("\0", ""))
    text = re.sub(r"\[\^[^\]\s]+\]", "", text)  # a footnote's mark
    for _ in range(2):  # twice: an image that is a link's text
        text = re.sub(r"!?\[((?:[^\[\]]|\[[^\[\]]*\])*)\](?:\((?:[^()]|\([^()]*\))*\)|\[[^\]]*\])", r"\1", text)
    text = re.sub(r"<((?:https?|mailto):[^>\s]+)>", r"\1", text)
    # a tag as Markdown reads one, so that `a<b and c>d` stays
    text = re.sub(r"""(?<!\\)(?:<[A-Za-z][\w:-]*(?:\s+[A-Za-z_:][\w.:-]*(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'=<>`]+))?)*\s*/?>|</[A-Za-z][\w:-]*\s*>|<![A-Za-z][^<>]*>)""", "", text)
    text = re.sub(r"(\*\*|__|~~)(?=\S)(.+?)(?<=\S)\1", r"\2", text)
    text = re.sub(r"(?<![\w\\*])\*(?=\S)(.+?)(?<=[^\s\\])\*(?![\w*])|(?<![\w\\])_(?=\S)(.+?)(?<=[^\s\\])_(?!\w)", lambda m: m[1] or m[2], text)
    text = html.unescape(re.sub(r"\\([\\`*_{}\[\]()#+\-.!<>|~])", r"\1", text))
    text = re.sub(r"\0(\d+)\0", lambda m: code[int(m[1])], text)
    return " ".join(text.split())[:limit]  # cut last, as text: no entity or mark is cut in two


def face_parts(spec, rec, faces=None):
    """What a record prints on a face, by the manifest's `card` paths: a dict, the same for a card and for the record's page.
    `faces` is the component's declared faces, as `declare_faces` resolves them."""
    lab = dig(rec, spec["label"]) if spec.get("label") else None
    lab = None if lab in (None, "") else str(lab)
    key = spec.get("face") if spec.get("face") else (spec.get("faces") or {}).get(lab)
    face = (faces or {}).get(key) if isinstance(key, str) else None
    standing, spath = None, None
    paths = spec.get("standing") or []
    for p in [paths] if isinstance(paths, str) else paths:
        v = dig(rec, p)
        if v not in (None, "", []):
            standing, spath = str(v), p
            break
    lines = [ln for ln in (dig(rec, spec["lines"]) if spec.get("lines") else None) or []
             if isinstance(ln, dict) and ln.get("text") not in (None, "")]
    tags = dig(rec, spec["tags"]) if spec.get("tags") else None
    rank = dig(rec, spec["rank"]) if spec.get("rank") else None
    meters, frame = [], "f0"
    for m in spec.get("meters") or []:
        if not isinstance(m, dict) or not m.get("field") or not isinstance(m.get("scale"), list):
            continue
        if m.get("kinds") is not None and lab not in m["kinds"]:
            continue
        i, n = level_of(m["scale"], dig(rec, m["field"])), len(m["scale"])
        if m.get("frame"):
            frame = frame_of(i, n)
        meters.append((m, i, n))
    summary = dig(rec, spec["summary"]) if spec.get("summary") else None
    opening = dig(rec, spec["body"]) if spec.get("summary") and spec.get("body") and not summary else None
    carried = [spec.get(k) for k in ("id", "title", "summary", "body", "tags", "rank", "label", "place", "lines")] + [spath] + [m["field"] for m, _, _ in meters]
    return {"carried": carried, "id": dig(rec, spec["id"]) if spec.get("id") else None, "title": dig(rec, spec["title"]) if spec.get("title") else None,
            "has_summary": bool(spec.get("summary")), "summary": summary, "excerpt": excerpt(opening) if opening else "",
            "tags": " · ".join(map(str, tags)) if isinstance(tags, list) else (tags or ""),
            "rank": None if rank in (None, "") else rank, "label": lab, "face": face, "standing": standing,
            "place": dig(rec, spec["place"]) if spec.get("place") else None, "lines": lines, "meters": meters, "frame": frame,
            "word": cap(lab) if lab else face["word"] if face else ""}


def card_html(spec, rec, faces=None):
    """One card, 240 px wide: the band, the title, the type line, the text box, the parameters and the foot, the whole one link."""
    c = face_parts(spec, rec, faces)
    face = c["face"]
    waiting = any(w in WAITING for w in (c["standing"] or "").split(", "))
    cls = " ".join(["cd", face["cls"] if face else "k-x", c["frame"]] + (["wt"] if waiting else []))
    pip = f'<span class="pip" title="its place on the ranked list">{esc(c["rank"])}</span>' if c["rank"] is not None else ""
    band = f'<span class="band">{pip}{face["sign"] if face else ""}<span class="cid" title="{esc(c["id"])}">{esc(c["id"])}</span></span>'
    plate = f'<span class="plate"><span class="ttl">{esc(c["title"])}</span></span>'
    typeline = f'<span class="tl"><b>{esc(c["word"])}</b><i>{esc(c["tags"])}</i></span>'
    words = c["summary"] or c["excerpt"]
    summary = (f'<span class="sum">{esc(words)}</span>' if words else
               '<span class="nos">no summary yet</span>' if c["has_summary"] else "")
    lns = "".join(f'<span class="ln"><b>{esc(ln.get("label"))}</b> {esc(ln.get("text"))}</span>' for ln in c["lines"][:2])
    box = f'<span class="box">{summary}<span class="lns">{lns}</span></span>'
    ms = "".join(meter_html(m, i, n, c["frame"] if m.get("frame") else "f0") for m, i, n in c["meters"])
    meters = f'<span class="ms">{ms}</span>' if ms else ""
    standing = badge(c["standing"]) if c["standing"] else ""
    foot = f'<span class="foot">{standing}<span class="pl">{esc(c["place"])}</span></span>'
    inner = band + plate + typeline + box + meters + foot
    href = fill_path(spec["link"], rec) if spec.get("link") else ""
    if href and safe_url(href):
        return f'<a class="{cls}" href="{esc(href)}">{inner}</a>'
    return f'<div class="{cls}">{inner}</div>'


def declare_faces(manifest, styled):
    """The faces a manifest declares, `{key: {"word", "sign", "cls"}}`: the sign as its SVG and the class its band colour is styled
    under.  `styled` (class -> colour name) is shared by every component, so a key two components give different colours is
    styled twice, the later under a class of its own.  A face whose sign or colour is no name of the palette, or whose key is
    not a lowercase word, is not declared, and a card that names it is laid neutral; a face with no word takes its key's."""
    out = {}
    decl = manifest.get("faces")
    for key, f in (decl.items() if isinstance(decl, dict) else ()):
        if not (isinstance(key, str) and re.fullmatch(r"[a-z][a-z0-9_-]*", key) and isinstance(f, dict)):
            continue
        sign, colour = f.get("sign"), f.get("colour")
        if not (isinstance(sign, str) and sign in SIGNS and isinstance(colour, str) and colour in PALETTE):
            continue
        cls, n = "k-" + key, 1
        while styled.get(cls, colour) != colour:
            n += 1
            cls = f"k-{key}-{n}"
        styled[cls] = colour
        word = f.get("word")
        out[key] = {"word": word if isinstance(word, str) and word.strip() else cap(key), "sign": SIGNS[sign], "cls": cls}
    return out


class Site:
    def __init__(self, comps, unanswered=()):
        self.comps = comps
        self.unanswered = list(unanswered)  # the reasons of the components that did not answer a manifest
        self.R = Renderer(comps)
        self.entries = [(ci, n["label"], n["path"]) for ci, c in enumerate(comps) for n in c.manifest.get("nav") or []]
        self.styled = {}
        for c in comps:
            c.faces = declare_faces(c.manifest, self.styled)
        self.spaces = list(dict.fromkeys(c.space for c in comps))  # the workspaces, in the order their first component was mounted

    def face_css(self):
        """The band colour of each declared face, on its card and on its small card."""
        return "".join(f".cd.{cls}{{--band:{PALETTE[col]}}}.mini.{cls} .mb{{--band:{PALETTE[col]}}}\n" for cls, col in self.styled.items())

    def target(self, space):
        """Where a workspace's link goes: the home of its first component that names one, else its first component's mount."""
        group = [c for c in self.comps if c.space == space]
        return next((home_of(c) for c in group if home_of(c)), group[0].mount)

    def current(self):
        """The workspace of the page being read: that of the component whose mount holds the path, else the first."""
        where = getattr(_REQ, "where", None)
        path = where[0] if where else ""
        comp = max((c for c in self.comps if path == c.mount or path.startswith(c.mount + "/")), key=lambda c: len(c.mount), default=None)
        return comp.space if comp else self.spaces[0] if self.spaces else None

    def nav_html(self):
        """The header's workspaces as plain links, the current one marked, then the current workspace's entries alone, each
        component's group after a separator; the entry of the page being read is marked."""
        where = getattr(_REQ, "where", None)
        here = self.current()
        mark = ' aria-current="true"'
        spaces = "".join(f'<a href="{esc(self.target(w))}"{mark if w == here else ""}>{esc(w)}</a>' for w in self.spaces)
        entries = [(ci, label, path) for ci, label, path in self.entries if self.comps[ci].space == here]
        best, most = None, -1
        for idx, (_, _, path) in enumerate(entries):
            u = urlparse(path)
            q = parse_qs(u.query)
            if where and u.path == where[0] and all(where[1].get(k) == v for k, v in q.items()) and len(q) > most:
                best, most = idx, len(q)
        out, last = [], None
        for idx, (ci, label, path) in enumerate(entries):
            if last is not None and ci != last:
                out.append('<span class="sep">|</span>')
            last = ci
            cur = ' aria-current="page"' if idx == best else ""
            out.append(f'<a href="{esc(path)}"{cur}>{esc(label)}</a>')
        link = f'<span class="sep">|</span><a href="{COMPONENTS}">Problems</a>' if self.reports_problem() else ""
        return (f'<span class="ws">{spaces}</span><span class="sep">|</span>' if spaces else "") + "".join(out) + link

    def reports_problem(self):
        """Whether a component reports a problem: a manifest's `problems`, a manifest of a newer protocol, one that did not answer."""
        return bool(self.unanswered) or any(c.manifest.get("problems") or c.protocol > PROTOCOL for c in self.comps)

    def page(self, title, body):
        return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} · dashboard</title>
<style>{CSS}{self.face_css()}</style></head><body><header><nav class="in" aria-label="Dashboard"><a class="brand" href="/">Dashboard</a>{self.nav_html()}
</nav></header><main>{body}</main></body></html>"""

    def home(self):
        cards = []
        for c in self.comps:
            m = c.manifest
            items = "".join(f'<li><a href="{esc(n["path"])}">{esc(n["label"])}</a></li>' for n in m.get("nav") or [])
            newer = (f'<p class="mut small">its manifest speaks protocol {esc(c.protocol)}, newer than this dashboard\'s {PROTOCOL}: '
                     f'its pages are laid as far as this dashboard knows them</p>') if c.protocol > PROTOCOL else ""
            bad = "".join(f'<p class="bad small">{esc(x)}</p>' for x in m.get("problems") or [])
            cards.append(f'<section class="panel"><h2><a href="{esc(c.mount)}">{esc(m.get("title") or c.name)}</a></h2>'
                         f'<p class="mut small"><code>{esc(" ".join(Path(x).name if i == 0 else x for i, x in enumerate(c.command)))}</code>'
                         f' in the workspace {esc(c.space)}</p>{newer}{bad}<ul class="recs">{items}</ul></section>')
        for why in self.unanswered:
            cards.append(f'<section class="panel"><h2>Not mounted</h2><p class="bad small">{esc(why)}</p>'
                         f'<p class="mut small">A component that did not answer its manifest is asked again each time this page is opened.</p></section>')
        return self.page("Dashboard", f'<h1>Dashboard</h1><p class="meta">{len(self.comps)} component(s) mounted; '
                         f'every page is the component\'s own answer, through its command with <code>--json</code>.</p>'
                         f'<div class="grid">{"".join(cards)}</div>')

    def error(self, title, msg, code=500):
        return code, self.page(title, f"<h1>{esc(title)}</h1><pre>{esc(msg)}</pre>")

    # --- views ---------------------------------------------------------------

    def render(self, comp, rt, params, qs):
        args = [p.format(**params) if "{" in p else p for p in rt.get("run") or []]
        query = {k: v[0] for k, v in qs.items() if v and v[0] != ""}
        if rt.get("words") and query.get(rt["words"]):
            args += [w for w in query[rt["words"]].split() if not w.startswith("-")]  # a flag is not a word
        title = (rt.get("title") or comp.name).format(**params)
        for p in map(param_name, rt.get("params") or []):
            if query.get(p):
                if query[p].startswith("-"):  # a value, never a flag: `--root=…` would point the command elsewhere
                    return self.error(title, f"the filter {p} takes a value, and {query[p]!r} reads as a flag", 400)
                args += ["--" + p, query[p]]
        for f in rt.get("flags") or []:
            if query.get(f):
                args.append("--" + f)
        view = rt.get("view", "markdown")
        if view not in VIEWS:  # a view of a newer protocol, or of none: the answer's lines
            view = "lines"
        if view == "tables":
            return self.view_tables(comp, rt, title)
        ans = comp.ask(*args)
        if view == "check":
            return self.view_check(ans, title)
        if not ans.get("ok", True):
            why = problem_of(ans)
            return self.error(title, why, 404 if re.search(r"does not exist|no card|not found", why, re.I) else 500)
        if view == "record":
            return 200, self.view_record(comp, rt, ans, title)
        if view == "list":
            return 200, self.view_list(comp, rt, ans, title, query)
        if view == "table":
            return 200, self.view_table(comp, rt, ans, title)
        if view == "lines":
            lines = dig(ans, rt.get("field", "lines")) or []
            return 200, self.page(title, f"<h1>{esc(title)}</h1><pre>{self.R.autolink(esc(chr(10).join(map(str, lines))))}</pre>")
        text = dig(ans, rt.get("field", "text")) or ""
        return 200, self.page(title, f'<div class="body">{self.R.block(str(text))}</div>')

    def fields(self, rec, skip, hrefs):
        """The (name, html) pairs of a record's fields that hold something, `a.b` skipping a key inside a map."""
        out = []
        for k, v in rec.items():
            if k in skip:
                continue
            if isinstance(v, dict):
                v = {sk: sv for sk, sv in v.items() if f"{k}.{sk}" not in skip}
            h = badge(v) if k in STATE_COLS and isinstance(v, str) else fmt(self.R, v, hrefs.get(k))
            if h:
                out.append((k, h))
        return out

    def mini(self, comp, item, via):
        """A link of a `refs` section as a small card: the band with the id and the link's field, the title under it."""
        by = (comp.manifest.get("card") or {}).get("faces") or {}  # the face `card.faces` gives the item's `type`; none, a neutral band
        key = by.get(item.get("type")) if isinstance(item.get("type"), str) else None
        face = comp.faces.get(key) if isinstance(key, str) else None
        cls = "mini" + (f" {face['cls']}" if face else "")
        href = self.R.href(str(item.get("id")))
        inner = (f'<span class="mb"><i>{esc(item.get("id"))}</i><em>{esc(via.replace("_", " "))}</em></span>'
                 f'<span class="mt">{esc(item.get("title"))}</span>')
        return f'<a class="{cls}" href="{esc(href)}">{inner}</a>' if href else f'<div class="{cls}">{inner}</div>'

    def section(self, comp, ans, sec):
        data = dig(ans, sec["field"])
        if not data:
            return ""
        R = self.R
        kind = sec.get("as", "lines")
        head = f'<h2>{esc(sec.get("title") or sec["field"])}</h2>'
        if kind == "refs" and isinstance(data, (dict, list)):
            groups = data.items() if isinstance(data, dict) else [("", data)]
            minis = "".join(self.mini(comp, x, f) for f, xs in groups for x in xs if isinstance(x, dict))
            return f'<section class="sec">{head}<div class="minis">{minis}</div></section>'
        if kind == "sites":
            items = "".join(f"<li><code>{esc(x.get('path'))}:{esc(x.get('line'))}</code> <span class='small'>{R.inline((x.get('text') or '')[:260])}</span></li>"
                            for x in data)
        else:
            items = "".join(f"<li>{R.inline(x) if isinstance(x, str) else fmt(R, x)}</li>" for x in data)
        return f'<section class="sec">{head}<div class="panel"><ul class="recs">{items}</ul></div></section>'

    def view_record(self, comp, rt, ans, title):
        R = self.R
        spec = comp.manifest.get("card")
        rec = dig(ans, rt.get("fields", "records.0")) or {}
        hide = set(rt.get("hide") or [])
        hrefs = rt.get("hrefs") or {}
        secs = "".join(self.section(comp, ans, sec) for sec in rt.get("sections") or [])
        body_md = dig(ans, rt["body"]) if rt.get("body") else None
        body = f'<div class="body">{R.block(str(body_md))}</div>' if body_md and str(body_md).strip() else ""
        crumb = f'<p class="meta">{esc(comp.manifest.get("title") or comp.name)} / <code>{esc(title)}</code></p>'
        heading = rec.get(rt["heading"]) if rt.get("heading") else None
        if spec:
            c = face_parts(spec, rec, comp.faces)
            skip = hide | {p for p in (c["carried"]) if p}
            heading = heading or c["title"] or title
            summary = f"<p>{R.inline(c['summary'])}</p>" if c["summary"] else ""
            dl = "".join(f"<div><dt>{esc(k.replace('_', ' '))}</dt><dd>{h}</dd></div>" for k, h in self.fields(rec, skip, hrefs))
            dl = f'<dl class="dl">{dl}</dl>' if dl else ""
            article = f'<article class="panel article"><h1>{R.inline(heading)}</h1>{summary}{body}{dl}</article>'
            return self.page(title, f'{crumb}<div class="rec"><div class="face"><div class="big">{card_html(spec, rec, comp.faces)}</div></div>'
                                    f'<div class="main">{article}{secs}</div></div>')
        named = rec.get("title") if not heading else None  # a record's `title` heads its page where the route names no heading field
        rows = "".join(f"<tr><th>{esc(k.replace('_', ' '))}</th><td>{h}</td></tr>"
                       for k, h in self.fields(rec, hide | ({"title"} if named else set()), hrefs))
        state = rec.get("state") or rec.get("status") or rec.get("forms")
        if named:
            head = f"<h1>{esc(title)} {badge(state)}<br>{R.inline(named)}</h1>"
        else:
            head = f"<h1>{R.inline(heading) if heading else esc(title)}</h1>"
        return self.page(title, f'{crumb}{head}<div class="grid"><section class="panel"><table class="kv">{rows}</table></section>{secs}</div>'
                         + (f'<h2>Body</h2><div class="panel">{body}</div>' if body else ""))

    def view_list(self, comp, rt, ans, title, query):
        R = self.R
        spec = comp.manifest.get("card")
        recs = ans.get("records") or []
        path = rt["path"]
        inputs = ""
        if rt.get("words"):
            inputs += f'<label>Words<input type="text" name="{esc(rt["words"])}" value="{esc(query.get(rt["words"], ""))}"></label>'
        for p in rt.get("params") or []:
            name = param_name(p)
            if name == "from":
                continue
            cur = query.get(name, "")
            if isinstance(p, dict) and isinstance(p.get("choices"), list):
                choices = [str(x) for x in p["choices"]]
                opts = '<option value="">any</option>' + "".join(
                    f'<option value="{esc(x)}"{" selected" if x == cur else ""}>{esc(x)}</option>'
                    for x in choices + ([cur] if cur and cur not in choices else []))
                inputs += f'<label>{esc(cap(name.replace("_", " ")))}<select name="{esc(name)}">{opts}</select></label>'
            else:
                inputs += f'<label>{esc(cap(name.replace("_", " ")))}<input type="text" name="{esc(name)}" value="{esc(cur)}"></label>'
        for f in rt.get("flags") or []:
            inputs += f'<label class="flag"><input type="checkbox" name="{esc(f)}" value="1"{" checked" if query.get(f) else ""}> {esc(f)}</label>'
        form = f'<form class="filters" action="{esc(path)}">{inputs}<button>Filter</button></form>' if inputs else ""
        total = ans.get("total", len(recs))
        unit = "card" if spec else "row"
        meta = [f"{len(recs)} of {total}" if total != len(recs) else f"{len(recs)} {unit}(s)"]
        if ans.get("rankers"):
            meta.append("ranked by " + "; ".join(ans["rankers"]))
        if rt.get("note"):
            meta.append(esc(rt["note"]))
        if ans.get("next") is not None:
            q = dict(query, **{"from": str(ans["next"])})
            meta.append(f'<a href="{esc(path + "?" + urlencode(q))}">next</a>')
        if query.get("from"):
            q = dict(query)
            q.pop("from")
            meta.append(f'<a href="{esc(path + ("?" + urlencode(q) if q else ""))}">first page</a>')
        head = f"<h1>{esc(title)}</h1>{form}<p class='meta'>{' · '.join(meta)}</p>"
        if spec:  # the component lays its records on a face
            return self.page(title, head + (f'<div class="cards">{"".join(card_html(spec, r, comp.faces) for r in recs)}</div>' if recs else "<p class='mut'>none</p>"))
        cols = rt.get("columns") or (sorted(recs[0].keys()) if recs else [])
        link = rt.get("link") or {}
        th = "".join(f"<th>{esc(c.split('.')[-1])}</th>" for c in cols)
        rows = []
        for r in recs:
            cells = []
            for c in cols:
                v = dig(r, c)
                if link and c == link["column"] and v is not None:
                    cells.append(f'<td><a class="id" href="{esc(fill_path(link["path"], r))}">{esc(v)}</a></td>')
                elif c in STATE_COLS and isinstance(v, str):
                    cells.append(f"<td>{badge(v)}</td>")
                else:
                    cells.append(f"<td>{fmt(R, v)}</td>")
            rows.append("<tr>" + "".join(cells) + "</tr>")
        return self.page(title, head + f"<div class='table-wrap'><table><tr>{th}</tr>{''.join(rows)}</table></div>")

    def view_table(self, comp, rt, ans, title):
        """The table: each zone of the answer, its heading and its cards (a hand's with one dashed place for its free ones,
        a board zone's, the goals or the directions, face up with no place and no stack, the two in a row of their own
        after the hands, a deck's behind a stack of backs carrying its count), the decks with no cards on one line after
        the others, the piles in one row at the end."""
        spec = comp.manifest.get("card") or {"id": "id", "title": "title"}
        lst = rt.get("list")

        def href(z):
            q = urlencode({k: "1" if v is True else v for k, v in (z.get("find") or {}).items() if v is not False and v is not None})
            return lst + ("?" + q if q else "") if lst else None

        def cards(z):
            return "".join(card_html(spec, r, comp.faces) for r in z.get("cards") or [] if isinstance(r, dict))

        def heading(z, note=""):
            word = f'<span class="note">{esc(note)}</span>' if note else ""
            return f'<div class="zh"><h2>{esc(cap(str(z.get("title") or "")))}</h2>{word}</div>'

        def stack(count):
            layers = "".join(f'<span class="back b{k}"></span>' for k in range(min(3, count), 1, -1))
            unit = "card" if count == 1 else "cards"
            return f'<span class="stack">{layers}<span class="back b1"><b>{esc(count)}</b><span>{unit}</span></span></span>'

        out, hands, board = [f'<h1 class="vh">{esc(title)}</h1>'], [], []

        def flush():
            for row, rows in (('hands', hands), ('hands board', board)):
                if rows:
                    out.append(f'<div class="{row}">' + "".join(rows) + "</div>")
                    rows.clear()

        piles, bare = [], []
        for z in [z for z in dig(ans, rt.get("field", "zones")) or [] if isinstance(z, dict)]:
            kind, count = z.get("kind"), z.get("count") or 0
            if kind == "pile":
                piles.append(z)
            elif kind == "deck":
                flush()
                if not count:
                    bare.append(heading(z, "no cards"))
                    continue
                h = href(z)
                more = f'<a href="{esc(h)}">The whole deck</a>' if h else ""
                pack = f'<div class="pack">{stack(count)}<span class="note">{esc(z.get("note"))}</span>{more}</div>'
                out.append(f'<section class="zone sep">{heading(z)}<div class="row">{pack}{cards(z)}</div></section>')
            elif kind == "board":
                body = heading(z, z.get("note") or "no cards") + (f'<div class="cards">{cards(z)}</div>' if z.get("cards") else "")
                board.append(f'<section class="zone">{body}</section>')
            else:
                if board:
                    flush()
                room = z.get("room") if isinstance(z.get("room"), int) and not isinstance(z.get("room"), bool) else 0
                row = cards(z) + (f'<div class="void">room for {room} more</div>' if room > 0 else "")  # one narrow place, whatever the room: a hand is its cards
                body = heading(z, z.get("note")) + (f'<div class="cards">{row}</div>' if row else '<p class="mut">no cards</p>')
                hands.append(f'<section class="zone">{body}</section>')
        flush()
        if bare:
            out.append(f'<section class="zone sep bare">{"".join(bare)}</section>')
        if piles:
            items = ""
            for z in piles:
                h = href(z)
                inner = (f'<span class="pb">{esc(z.get("count") or 0)}</span><span class="pt"><b>{esc(cap(str(z.get("title") or "")))}</b>'
                         f'<span class="n">{esc(z.get("note"))}</span></span>')
                items += f'<a class="pile" href="{esc(h)}">{inner}</a>' if h else f'<div class="pile">{inner}</div>'
            out.append(f'<section class="zone sep"><h2>Piles</h2><div class="piles">{items}</div></section>')
        return self.page(title, "".join(out))

    def view_tables(self, comp, rt, title):
        R = self.R
        parts = [f"<h1>{esc(title)}</h1>"]
        if rt.get("note"):
            parts.append(f"<p class='mut small'>{esc(rt['note'])}</p>")
        for t in rt.get("tables") or []:
            ans = comp.ask(*t["run"])
            rows = dig(ans, t.get("field", "records")) or []
            parts.append(f"<h2>{esc(t.get('title') or t['field'])}</h2>")
            if not ans.get("ok", True) and not rows:
                parts.append(f"<p class='bad'>{esc(problem_of(ans))}</p>")
                continue
            if not rows:
                parts.append("<p class='mut'>none</p>")
                continue
            cols = t.get("columns") or sorted(rows[0].keys())
            parts.append("<div class='table-wrap'><table><tr>" + "".join(f"<th>{esc(c)}</th>" for c in cols) + "</tr>"
                         + "".join("<tr>" + "".join(f"<td>{fmt(R, dig(r, c))}</td>" for c in cols) + "</tr>" for r in rows) + "</table></div>")
        return 200, self.page(title, "".join(parts))

    def view_check(self, ans, title):
        R = self.R
        problems = ans.get("problems") or []
        warnings = ans.get("warnings") or []
        cov = ans.get("coverage") or {}
        verdict = '<span class="ok">✓ clean</span>' if not problems else f'<span class="bad">✗ {len(problems)} problem(s)</span>'

        def table(items):
            if not items:
                return "<p class='ok'>none</p>"
            items = [x if isinstance(x, dict) else {"msg": x} for x in items]
            cols = [c for c in ("code", "id", "key", "path", "msg") if any(c in x for x in items)]
            return ("<div class='table-wrap'><table><tr>" + "".join(f"<th>{esc(c)}</th>" for c in cols) + "</tr>"
                    + "".join("<tr>" + "".join(f"<td>{R.inline(x.get(c)) if x.get(c) is not None else ''}</td>" for c in cols) + "</tr>" for x in items)
                    + "</table></div>")
        covs = "".join(f"<tr><th>{esc(k)}</th><td>{fmt(R, v) if v not in (None, '') else '<span class=mut>—</span>'}</td></tr>" for k, v in cov.items())
        body = (f"<h1>{esc(title)}</h1><p>{verdict}</p><h2>Problems ({len(problems)})</h2>{table(problems)}"
                + (f"<h2>Warnings ({len(warnings)})</h2>{table(warnings)}" if warnings else "")
                + f"<h2>Coverage</h2><table class='kv'>{covs}</table>")
        return 200, self.page(title, body)


def respond(site, path):
    """(status, html) for a request path with its query: what the server sends, usable without one."""
    u = urlparse(path)
    _REQ.where = (u.path, parse_qs(u.query))
    if u.path.rstrip("/") == COMPONENTS:  # the components' page at its own path
        return 200, site.home()
    if u.path == "/":  # the first workspace opens: the home of its first component that names one, else its first component's mount
        first = space_of(site.comps[0])
        group = [c for c in site.comps if space_of(c) == first]
        for c in group:
            if home_of(c):
                return 302, home_of(c)
        if len(group) == 1 and not (group[0].manifest.get("problems") and not group[0].manifest.get("routes")):  # not a lone one with no page, whose problems the components' page names
            return 302, group[0].mount
        return 200, site.home()
    comp = max((c for c in site.comps if u.path == c.mount or u.path.startswith(c.mount + "/")),
               key=lambda c: len(c.mount), default=None)
    if comp is None:
        return 404, site.page("Not found", "<h1>Not found</h1>")
    rt, params = comp.route(u.path)
    if rt is None:
        return 404, site.page("Not found", f"<h1>No page at <code>{esc(u.path)}</code></h1>")
    return site.render(comp, rt, params, parse_qs(u.query))


# --- server --------------------------------------------------------------------

def make_handler(live, host="127.0.0.1", allow_hosts=()):
    loopback = host in ("127.0.0.1", "localhost", "::1")
    allowed = {host.lower(), "localhost", "127.0.0.1", "[::1]", "::1"} | {h.lower() for h in allow_hosts}
    if not loopback:  # reached from another device: by this machine's names, or by any address
        allowed |= {socket.gethostname().lower(), socket.gethostname().lower() + ".local", socket.getfqdn().lower()}

    def host_ok(name):
        if name in allowed:
            return True
        try:  # a rebinding page reaches the server under a name it controls, never under an address
            ipaddress.ip_address(name.strip("[]"))
            return not loopback
        except ValueError:
            return False

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            # bound to the loopback, the server answers only a request addressed to it: a page from
            # elsewhere that resolves its name to this address is not answered
            name = (self.headers.get("Host") or "").rsplit(":", 1)[0] if not (self.headers.get("Host") or "").startswith("[") \
                else (self.headers.get("Host") or "").split("]")[0] + "]"
            fetch_site, mode = self.headers.get("Sec-Fetch-Site"), self.headers.get("Sec-Fetch-Mode")
            origin = self.headers.get("Origin")
            if not host_ok(name.lower()):
                code, text = live.error("Forbidden", "the request names another host", 403)
            elif (fetch_site in ("cross-site", "same-site") and mode != "navigate") or \
                    (origin and urlparse(origin).netloc.lower() != (self.headers.get("Host") or "").lower()):
                # another site's page may link here, but never load a page of it in the background
                code, text = live.error("Forbidden", "a page of another site asked for this one", 403)
            else:
                code, text = live.respond(self.path)
            location = text if code == 302 else None
            data = ("" if location else text).encode("utf-8")
            self.send_response(code)
            if location:
                self.send_header("Location", location)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, fmt, *args):
            pass

    return H


# --- selftest ------------------------------------------------------------------


def selftest():
    """The selftest, a file beside this one, run in this script's own names: no other command compiles it."""
    script = Path(__file__).resolve()  # the file a symlink leads to, whatever the link is named
    path = script.with_name(script.stem + "_selftest.py")
    if not path.is_file():
        print(f"the selftest is not beside this script: {path.name}", file=sys.stderr)
        return 2
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), globals())
    return selftest_run()


def main():
    """The command line; a crash exits 2, could not run, never 1, which says problems were found."""
    try:
        return _main()
    except Exception:
        traceback.print_exc()
        print("dashboard: could not run (the error above)", file=sys.stderr)
        return 2


def pages_main(a):
    """`--json pages` and `--json page PATH`: the project's `[[page]]` tables answered as a component of this script's own."""
    try:
        root = Path(a.root).resolve() if a.root else find_root(os.getcwd())
        if a.words[:1] == ["pages"] and len(a.words) == 1:
            out = {"ok": True, "pages": pages_manifest(root, a.workspace)}
        elif a.words[:1] == ["page"] and len(a.words) == 2:
            out = page_answer(root, a.words[1])
        else:
            out = {"ok": False, "problems": [{"msg": "--json takes `pages` or `page PATH`"}]}
    except Refused as e:
        out = {"ok": False, "problems": [{"msg": str(e)}]}
    print(json.dumps(out))
    return 0 if out.get("ok") else 1


def _main():
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser(prog="dashboard", description=__doc__.splitlines()[0],
                                 epilog="The person asks the agent, which runs this script by the skill's path and gives the address; no other start is offered.")
    ap.add_argument("--root", help="the project root (default: found above the cwd by its bindings files)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--allow-host", action="append", default=[], metavar="NAME",
                    help="another name the server answers to, as a proxy or a tunnel calls it (repeatable)")
    ap.add_argument("--component", action="append", nargs="+", metavar="CMD", help="mount a command by hand, after the kit's own components (repeatable)")
    ap.add_argument("--list", action="store_true",
                    help="print what would be mounted, each component's workspace with it, every page of dashboard.toml with its command or file, and exit")
    ap.add_argument("--json", action="store_true", help="answer as the component `pages` of the project's `[[page]]` tables: `--json pages` its manifest, `--json page PATH` one page")
    ap.add_argument("--workspace", default=PAGE_SPACE, help="with --json, the workspace whose pages are answered (default: %(default)s)")
    ap.add_argument("words", nargs="*", help=argparse.SUPPRESS)
    a, extra = ap.parse_known_args()
    if a.json:  # the project's pages, asked as a component: `pages`, or `page PATH` (a route's query flags are ignored)
        return pages_main(a)
    if extra:
        ap.error("unrecognized arguments: " + " ".join(extra))
    try:
        root = Path(a.root).resolve() if a.root else find_root(os.getcwd())
        comps = discover(root, a.component or ())
        if not comps:
            raise Refused(f"nothing to mount at {root}: no dashboard.toml, no component beside this skill with its bindings file, no flow or library on PATH")
        found = comps
        comps, unanswered = load_all(found)
        if not comps:
            raise Refused("; ".join(unanswered))
    except Refused as e:
        print(f"dashboard: {e}", file=sys.stderr)
        return 2
    for why in unanswered:
        print(f"dashboard: not mounted, {why}")
    for c in comps:
        print(f"dashboard: {c.name} at {c.mount}  ({' '.join(c.command)})  workspace {c.space}")
        for x in c.manifest.get("problems") or []:
            print(f"dashboard: {c.name}: {x}")
    if a.list:
        pages, problems = load_pages(root)
        mounts = page_spaces(pages, problems)
        for p in pages:
            what = "run " + " ".join(p["run"]) if "run" in p else "file " + p["file"]
            print(f"dashboard: page {p['title']} at {mounts[p['workspace']]}/{p['path']}  {p['view']}  workspace {p['workspace']}  {what}")
        return 0
    live = Live(found)
    host = a.host.strip("[]")  # `[::1]` and `::1` alike, so the loopback's Host check holds for both
    server = ThreadingHTTPServer
    if ":" in host:
        class server(ThreadingHTTPServer):
            address_family = socket.AF_INET6
    try:
        srv = server((host, a.port), make_handler(live, host, a.allow_host))
    except OSError as e:  # the port taken, the address not this machine's
        print(f"dashboard: cannot serve on {a.host} port {a.port}: {e}", file=sys.stderr)
        return 2
    print(f"dashboard: {root} at http://{f'[{host}]' if ':' in host else host}:{a.port}/  (Ctrl-C stops)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
