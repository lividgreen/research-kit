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
.void{width:240px;max-width:100%;height:336px;display:flex;align-items:center;justify-content:center;padding:16px;border:2px dashed var(--line);border-radius:10px;font-size:13px;text-align:center;color:var(--mut)}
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
    carried = [spec.get(k) for k in ("id", "title", "summary", "tags", "rank", "label", "place", "lines")] + [spath] + [m["field"] for m, _, _ in meters]
    return {"carried": carried, "id": dig(rec, spec["id"]) if spec.get("id") else None, "title": dig(rec, spec["title"]) if spec.get("title") else None,
            "has_summary": bool(spec.get("summary")), "summary": dig(rec, spec["summary"]) if spec.get("summary") else None,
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
    summary = (f'<span class="sum">{esc(c["summary"])}</span>' if c["summary"] else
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
        """The table: each zone of the answer, its heading and its cards (a hand's with a dashed place for each free one,
        a board zone's, the goals or the directions, face up with no place and no stack, the two in a row of their own
        after the hands, a deck's behind a stack of backs carrying its count), the piles in one row at the end."""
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

        piles = []
        for z in [z for z in dig(ans, rt.get("field", "zones")) or [] if isinstance(z, dict)]:
            kind, count = z.get("kind"), z.get("count") or 0
            if kind == "pile":
                piles.append(z)
            elif kind == "deck":
                flush()
                if not count:
                    body = heading(z, "no cards")
                else:
                    h = href(z)
                    more = f'<a href="{esc(h)}">The whole deck</a>' if h else ""
                    pack = f'<div class="pack">{stack(count)}<span class="note">{esc(z.get("note"))}</span>{more}</div>'
                    body = f'{heading(z)}<div class="row">{pack}{cards(z)}</div>'
                out.append(f'<section class="zone sep">{body}</section>')
            elif kind == "board":
                body = heading(z, z.get("note") or "no cards") + (f'<div class="cards">{cards(z)}</div>' if z.get("cards") else "")
                board.append(f'<section class="zone">{body}</section>')
            else:
                if board:
                    flush()
                room = z.get("room") if isinstance(z.get("room"), int) and not isinstance(z.get("room"), bool) else 0
                row = cards(z) + '<div class="void">room for one more</div>' * max(0, room)
                body = heading(z, z.get("note")) + (f'<div class="cards">{row}</div>' if row else '<p class="mut">no cards</p>')
                hands.append(f'<section class="zone">{body}</section>')
        flush()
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



def selftest():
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
        names = [esc(n) for n in ("Ann's hand", "Bot's hand", "The goals", "The directions", "Ann's deck", "Bot's deck", "The common deck", "Piles")]
        expect("table view: the zones in the answer's order, each heading in the serif face with its first letter raised",
               code == 200 and all(n in h for n in names) and [h.index(n) for n in names] == sorted(h.index(n) for n in names)
               and h.count("<h2>") == 8 and '<h1 class="vh">Table</h1>' in h)
        expect("table view: a hand's cards, then a dashed empty place for each free one, and its note beside the heading",
               h.count('class="void"') == 1 and h.index('class="void"') > h.index("item-003") and '<span class="note">2 of 3</span>' in h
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
        expect("table view: a deck is a stack of backs carrying the count, the note under it and The whole deck, then its cards face up",
               h.count('class="stack"') == 2 and "<b>7</b><span>cards</span>" in h and '<span class="note">3 ready</span>' in h
               and 'href="/stub/list?deck=common">The whole deck</a>' in h and h.index('class="stack"') < h.index("item-005"))
        expect("table view: an empty deck is its heading and `no cards`, with no stack", names[4] + "</h2><span class=\"note\">no cards</span>" in h)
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
               and sheet[".cd .plate"].get("background") == "var(--plate)" and sheet[".void"].get("width") == "240px" and sheet[".void"].get("height") == "336px")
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
