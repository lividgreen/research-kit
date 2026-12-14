#!/usr/bin/env python3
"""The research plugin's Claude Code hook: a session's first flow or library command is refused once where that tool's skill (`flow`, `library`) is not loaded.

`hooks.json` runs this script on three events, told apart by the `hook_event_name` of the JSON on the standard input:

  PostToolUse (matcher Skill) and UserPromptExpansion
      The `flow` or the `library` skill was loaded, by the model's Skill call (`tool_input.skill`) or by a typed
      `/research:flow` or `/research:library` (`command_name`): a marker file of that tool is written under
      ${CLAUDE_PLUGIN_DATA}, named from the tool, the session's id and, in a subagent, the agent's id as well.
  PreToolUse (matcher Bash)
      A command that runs the flow script, in a project whose `flow.toml` stands at or above the working directory, or the
      library script, in one whose `library.toml` does: with that tool's marker, nothing; with no marker and no earlier refusal
      for that tool, the call is denied once with the way out and the refusal is recorded; after that, nothing.  So one refusal
      per tool and session at most, and a command taken for a flow or library command by mistake locks nobody out.  The two
      tools' markers and refusals are apart: one tool's load or refusal says nothing of the other's, and a line that runs
      both is refused for the first of them, in the line's order, that is unloaded and not refused yet.  A command that only
      asks for help (`-h` or `--help` among its arguments) is no command of the tool here: it passes with no marker and spends no
      refusal, and nor are the reads an upgrade runs, told by the subcommand (the first argument that is no option and no value
      of `--root` or `--today`): `check` and `init --print-instructions` of either tool and, of the flow, `doctor` without
      `--fix`; every other command, the other reads included, is refused as before.

Anything unexpected (no data directory, input that is no JSON, an error) passes silently with exit 0, and a pass prints
nothing.  Claude Code only: the other agents run no hook of this plugin.  Standard library only, one file.
"""

import json
import os
import re
import shlex
import sys
import time
from pathlib import Path

TOOLS = ("flow", "library")  # in the order the skill's markers and the tests list them; each has its skill `NAME` or `research:NAME`, script `NAME.py`, console script `NAME` and bindings file `NAME.toml`
KEEP_SECONDS = 3 * 24 * 3600  # a marker older than this is removed when a new one is written
REASON = "nothing of this command ran, the other commands chained with the {tool} command among them: load the `{tool}` skill (research:{tool}), then run it again"
READS = {"flow": ("check", "doctor", "init"), "library": ("check", "init")}  # the subcommands that may pass unloaded, `doctor` only without `--fix` and `init` only with `--print-instructions`
OPERATORS = set("();<>|&")
PREFIXES = {"command", "time", "exec", "nohup", "env", "sudo", "nice", "timeout"}  # words a command may start with before the interpreter
HEREDOC = re.compile(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*)\n.*?\n[ \t]*\3[ \t]*(?=\n|$)", re.S)


def ident(value):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(value))[:120]


def marker(kind, tool, data):
    """The path of the session's marker of a kind (`loaded`, `refused`) for a tool: the agent's own where the input names one."""
    name = f"{kind}-{tool}--{ident(data['session_id'])}" + (f"--{ident(data['agent_id'])}" if data.get("agent_id") else "")
    return Path(os.environ["CLAUDE_PLUGIN_DATA"]) / name


def skill_tool(name):
    """The tool whose skill a name is (`flow`, `research:flow`, a leading `/` allowed), or None."""
    if not isinstance(name, str):
        return None
    name = name.strip().lstrip("/")
    return next((t for t in TOOLS if name in (t, f"research:{t}")), None)


def asks_help(args):
    """Whether the arguments of a command of either tool ask for its help (`-h` or `--help` among them): the script prints it and writes nothing."""
    return any(a in ("-h", "--help") for a in args)


def passes_unloaded(tool, args):
    """Whether the arguments of a command of a tool are a help request or one of the reads an upgrade runs, which write nothing:
    `check`, `init --print-instructions` and, of the flow, `doctor` without `--fix` (nor any abbreviation of it); the subcommand
    is the first argument that is no option and no value of `--root` or `--today` (`--root=X` is one word)."""
    if asks_help(args):
        return True
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in ("--root", "--today") else 1
    if i >= len(args):
        return False
    sub, rest = args[i], args[i + 1:]
    if sub not in READS[tool]:
        return False
    return sub == "check" or (sub == "doctor" and not any(a.startswith("--f") for a in rest)) or (sub == "init" and "--print-instructions" in rest)


def segment_tools(segment):
    """The tools whose command one simple command of a shell line is, in order, none, one or (a `bash -c` over a line of both)
    two: `python3 PATH/flow.py …` (an env assignment, `uv run`, `timeout N` or an option before the interpreter allowed), the
    script run by its own name, `bash -c 'LINE'` over such a line, or the console script `flow …`, which the hooks' package
    installs; the same for `library`.  A help request and the reads that pass unloaded are no command here."""
    words = list(segment)
    while words and (re.fullmatch(r"\w+=.*", words[0]) or words[0] in PREFIXES):
        if words.pop(0) == "timeout":
            while words and words[0].startswith("-"):
                words.pop(0)
            words = words[1:]  # the duration
    if words[:2] == ["uv", "run"]:
        words = words[2:]
        while words and words[0].startswith("-"):
            words.pop(0)
    if not words:
        return []
    first = words[0].rsplit("/", 1)[-1]
    if first in ("sh", "bash", "zsh", "dash") and "-c" in words[1:-1]:
        return commands_run(words[words.index("-c") + 1])
    if re.fullmatch(r"python[\d.]*", first):
        rest = words[1:]
        while rest and rest[0].startswith("-"):
            rest.pop(0)
        script = rest[0].rsplit("/", 1)[-1] if rest else ""
        return [t for t in TOOLS if script == f"{t}.py" and not passes_unloaded(t, rest[1:])]
    return [t for t in TOOLS if (first == f"{t}.py" or (first == t and len(words) > 1)) and not passes_unloaded(t, words[1:])]


def logical_line(text):
    """The text with each newline outside quotes made a `;` and each comment dropped, so that a line of a quoted message
    (a commit message's) is no command of its own."""
    out, quote, i = [], None, 0
    while i < len(text):
        c = text[i]
        if quote is None:
            if c == "\\" and i + 1 < len(text):
                out.append(text[i:i + 2])
                i += 2
                continue
            if c in "'\"":
                quote = c
            elif c == "\n":
                c = ";"
            elif c == "#" and (i == 0 or text[i - 1] in " \t\n;&|("):
                while i < len(text) and text[i] != "\n":
                    i += 1
                continue
        elif c == quote:
            quote = None
        elif c == "\\" and quote == '"' and i + 1 < len(text):
            out.append(text[i:i + 2])
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def commands_run(command):
    """The tools whose command any simple command of a shell command line is, in the line's order, each once; a quoted word
    is one word, so a commit message that names `flow check`, on one line or several, is no flow command.  An unbalanced
    quote passes."""
    text = logical_line(HEREDOC.sub(r"\1", command.replace("\\\n", " ")))
    try:
        lex = shlex.shlex(text, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""
        words = list(lex)
    except ValueError:
        return []
    found, segment = [], []
    for w in words + [";"]:
        if w and set(w) <= OPERATORS:
            found += [t for t in segment_tools(segment) if t not in found]
            segment = []
        else:
            segment.append(w)
    return found


def project_has(tool, cwd):
    """Whether the tool's bindings file, `flow.toml` or `library.toml`, stands at or above the working directory."""
    p = Path(cwd).resolve()
    return any((d / f"{tool}.toml").is_file() for d in (p, *p.parents))


def write_marker(path, exclusive=False):
    """The marker written (False where `exclusive` and it was there), the old ones of the directory removed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for old in path.parent.iterdir():
        try:
            if old.name.startswith(("loaded-", "refused-")) and now - old.stat().st_mtime > KEEP_SECONDS:
                old.unlink()
        except OSError:
            pass
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | (os.O_EXCL if exclusive else 0))
    except FileExistsError:
        return False
    os.close(fd)
    return True


def handle(data):
    """The answer to print for this input, or None to pass."""
    event = data.get("hook_event_name")
    if not os.environ.get("CLAUDE_PLUGIN_DATA") or not data.get("session_id"):
        return None
    if event in ("PostToolUse", "UserPromptExpansion"):
        if event == "PostToolUse":
            tool = skill_tool((data.get("tool_input") or {}).get("skill")) if data.get("tool_name") == "Skill" else None
        else:
            tool = skill_tool(data.get("command_name"))
        if tool:
            write_marker(marker("loaded", tool, data))
        return None
    if event != "PreToolUse" or data.get("tool_name") != "Bash":
        return None
    command = (data.get("tool_input") or {}).get("command")
    if not isinstance(command, str) or not any(t in command for t in TOOLS):
        return None
    for tool in commands_run(command):
        if not project_has(tool, data.get("cwd") or os.getcwd()) or marker("loaded", tool, data).exists():
            continue
        if not write_marker(marker("refused", tool, data), exclusive=True):  # refused already: this one passes
            continue
        reason = REASON.format(tool=tool)
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}
    return None


def main():
    try:
        data = json.load(sys.stdin)
        answer = handle(data) if isinstance(data, dict) else None
    except Exception:
        return 0
    if answer:
        print(json.dumps(answer))
    return 0


if __name__ == "__main__":
    sys.exit(main())
