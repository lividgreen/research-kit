#!/usr/bin/env python3
"""The research plugin's Claude Code hook for the record of runs: what the harness states of a session's model, effort and subagents is written into the session's spool, where the flow reads it.

`hooks.json` runs this script on three events, told apart by the `hook_event_name` of the JSON on the standard input, in a project whose
`flow.toml`, at or above the input's `cwd`, binds `[paths] runs`.  Each writes at most one JSON line, its keys in this order, `root` the real path of the directory whose `flow.toml` it found, which is how
another session of the project knows the line's agent as the project's:

  SubagentStop
      A subagent ended: `event` `stop`, `time`, `session`, `root`, `agent`, `agent_type`, `model`, `effort` (the subagent's own), `harness`,
      `harness_version`, `tokens` and `duration_ms` (what the run has cost so far, `spent`), `transcript` (whether the transcript the
      input names is a file).  The harness ends agents of its own the same way, a prompt suggestion's for one, with no transcript kept and the session's own type or none.
  PostToolUse (matcher Agent|Task)
      A subagent was dispatched: `event` `dispatch`, `time`, `session`, `root`, `agent` (the response's `agentId`; without one, no line),
      `dispatcher` (`agent`, `model`, `effort` of who dispatched), `subagent_type`, `description`, `named` (the `model` and `effort`
      the dispatch named), `resolved_model`, `duration_ms`, `background`.  The response's `totalTokens` is left out: it is the size of
      the run's last request and no sum.
  PreToolUse (matcher Bash, where the input names `flow`)
      A flow command may be about to run: `event` `self` with the keys of `stop`, `agent` null in the session itself, written only
      where `root`, `agent`, `model` or `effort` differs from the spool's last `self` line, so that the newest one is the statement for the
      context whose command runs.

`time` is UTC to the second; a field the input lacks is null.  The line goes to `STATE/SESSION.jsonl`, SESSION being the session's id with
every character outside `A-Za-z0-9_.-` made `_` and cut at 120, and STATE the directory `RESEARCH_KIT_STATE` names, else
`$XDG_STATE_HOME/research-kit/runs`, else `~/.local/state/research-kit/runs`; the directory and its files are the user's alone.  When a line
is written, a `*.jsonl` file of STATE older than thirty days is removed.  Of a dispatch the description is kept, nothing of a prompt or an answer.

Anything unexpected (no `tomllib`, a `flow.toml` that does not read, no `session_id`, input that is no JSON, an error) passes silently with exit 0,
and nothing is ever printed or denied.  Claude Code only: the other agents run no hook of this plugin.  Standard library only, one file.
"""

import json
import os
import re
import sys
import time

KEEP_SECONDS = 30 * 24 * 3600  # a spool file older than this is removed when a line is written
DISPATCH_TOOLS = ("Agent", "Task")
# the four counts of a run's `tokens`, each with its key in the `usage` of a transcript's line
TOKENS = {"input": "input_tokens", "cache_write": "cache_creation_input_tokens", "cache_read": "cache_read_input_tokens", "output": "output_tokens"}


def ident(value):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(value))[:120]


def text(value):
    """A non-empty string as it is, anything else as None."""
    return value if isinstance(value, str) and value else None


def number(value):
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def table(value):
    return value if isinstance(value, dict) else {}


def records_runs(cwd):
    """The real path of the directory of the `flow.toml` at or above the working directory, the nearest one, where it binds
    `[paths] runs`; else None."""
    d = os.path.realpath(cwd)
    while not os.path.isfile(os.path.join(d, "flow.toml")):
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent
    import tomllib
    with open(os.path.join(d, "flow.toml"), "rb") as f:
        return d if text(table(tomllib.load(f).get("paths")).get("runs")) is not None else None


def state_dir():
    named = os.environ.get("RESEARCH_KIT_STATE")
    if named:
        return named
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return os.path.join(base, "research-kit", "runs")


def harness_version():
    m = re.fullmatch(r"claude-code_([0-9]+)-([0-9]+)-([0-9]+)_.*", os.environ.get("AI_AGENT", ""))
    return ".".join(m.groups()) if m else None


def stated(data):
    """Who the input speaks of and what it ran at: the subagent's id (None in the session itself), its model and its effort."""
    return {"agent": text(data.get("agent_id")), "model": text(data.get("model")), "effort": text(table(data.get("effort")).get("level"))}


def spent(path):
    """What a subagent's transcript says its run has cost, as (`tokens`, `duration_ms`), each None where it says nothing.  `tokens` sums
    the usage of every request, one a message id, since a message of several blocks is a line each with the same usage.  A fork's
    transcript opens with the request that dispatched it, which is its dispatcher's: nothing before the first user line is counted.
    `duration_ms` runs from the first line to the last, less each wait before a message that continued the agent."""
    from datetime import datetime
    usage, asked, first, last, waited = {}, False, None, None, 0.0
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            try:
                x = json.loads(raw)
            except (ValueError, RecursionError):
                continue
            if not isinstance(x, dict) or x.get("type") not in ("user", "assistant"):
                continue
            asked = asked or x["type"] == "user"
            if not asked:
                continue
            message = table(x.get("message"))
            if x["type"] == "assistant" and isinstance(message.get("usage"), dict):
                usage[text(message.get("id")) or len(usage)] = message["usage"]
            try:
                at = datetime.fromisoformat(x["timestamp"]).timestamp()
            except (KeyError, TypeError, ValueError):
                continue
            content = message.get("content")
            answers = isinstance(content, list) and any(table(b).get("type") == "tool_result" for b in content)
            if last is not None and x["type"] == "user" and not answers:
                waited += max(at - last, 0)
            first, last = at if first is None else first, at if last is None else max(last, at)
    tokens = {k: sum(number(u.get(key)) or 0 for u in usage.values()) for k, key in TOKENS.items()} if usage else None
    return tokens, None if first is None else max(round((last - first - waited) * 1000), 0)


def stop_line(head, data):
    """The line of a `stop`; a transcript that cannot be read leaves the cost null and the line written."""
    path, tokens, duration = text(data.get("agent_transcript_path")), None, None
    kept = bool(path) and os.path.isfile(path)
    if kept:
        try:
            tokens, duration = spent(path)
        except Exception:
            pass
    return {**context_line("stop", head, data), "tokens": tokens, "duration_ms": duration, "transcript": kept}


def context_line(event, head, data):
    """What the line of a `stop` and that of a `self` event both hold."""
    who = stated(data)
    return {"event": event, **head, "agent": who["agent"], "agent_type": text(data.get("agent_type")), "model": who["model"], "effort": who["effort"],
            "harness": "claude-code", "harness_version": harness_version()}


def dispatch_line(head, data):
    """The line of a dispatch, or None where the response holds no `agentId`."""
    asked, got = table(data.get("tool_input")), table(data.get("tool_response"))
    if not text(got.get("agentId")):
        return None
    status = got.get("status")
    if got.get("isAsync") is True or status == "async_launched":
        background = True
    elif status == "completed":
        background = False
    else:
        background = asked.get("run_in_background") if isinstance(asked.get("run_in_background"), bool) else None
    return {"event": "dispatch", **head, "agent": got["agentId"], "dispatcher": stated(data), "subagent_type": text(asked.get("subagent_type")),
            "description": text(asked.get("description")), "named": {"model": text(asked.get("model")), "effort": text(asked.get("effort"))},
            "resolved_model": text(got.get("resolvedModel")), "duration_ms": number(got.get("totalDurationMs")),
            "background": background}


def repeats(path, line):
    """Whether the spool's last `self` line states the same root, agent, model and effort; a line that does not read is skipped."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().split("\n")
    except FileNotFoundError:
        return False
    for raw in reversed(lines):
        try:
            old = json.loads(raw)
        except (ValueError, RecursionError):
            continue
        if isinstance(old, dict) and old.get("event") == "self":
            return all(old.get(k) == line[k] for k in ("root", "agent", "model", "effort"))
    return False


def append(path, line):
    """The line added to the spool by one write, and the spool files past their age removed."""
    folder = os.path.dirname(path)
    if not os.path.isdir(folder):
        os.makedirs(folder, mode=0o700, exist_ok=True)
        os.chmod(folder, 0o700)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(fd, (json.dumps(line) + "\n").encode("ascii"))
    finally:
        os.close(fd)
    now = time.time()
    with os.scandir(folder) as entries:
        for old in entries:
            try:
                if old.name.endswith(".jsonl") and old.name != os.path.basename(path) and old.is_file(follow_symlinks=False) and now - old.stat().st_mtime > KEEP_SECONDS:
                    os.unlink(old.path)
            except OSError:
                pass


def handle(data):
    """The input's line written to the session's spool, where there is one to write."""
    event, tool = data.get("hook_event_name"), data.get("tool_name")
    if not (event == "SubagentStop" or (event == "PostToolUse" and tool in DISPATCH_TOOLS) or (event == "PreToolUse" and tool == "Bash")):
        return
    session = text(data.get("session_id"))
    root = records_runs(data["cwd"]) if session and text(data.get("cwd")) else None
    if not root:
        return
    head = {"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "session": session, "root": root}
    path = os.path.join(state_dir(), ident(session) + ".jsonl")
    if event == "PostToolUse":
        line = dispatch_line(head, data)
    elif event == "SubagentStop":
        line = stop_line(head, data)
    else:
        line = context_line("self", head, data)
        if repeats(path, line):
            return
    if line:
        append(path, line)


def main():
    try:
        data = json.load(sys.stdin.buffer)  # the harness writes UTF-8 whatever the machine's locale reads text as
        if isinstance(data, dict):
            handle(data)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
