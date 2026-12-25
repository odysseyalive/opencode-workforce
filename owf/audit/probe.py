#!/usr/bin/env python3
"""probe - run one drafted handbook in a fresh subagent and report whether it could act.

Item 10.9. `owf hire --probe <role>` takes the agent file `owf hire` wrote, runs one real
ask through `opencode run --standalone --agent <role> --archived --format json` in a staged
copy of the project, and answers one question: did the session do the work, or did it stop
and ask? `--in-place` runs in the project itself.

The probe runs with a copy of the global config that holds `opencode.json` and `cli.json`
and nothing else. The workforce plugin would otherwise docket the probe turn in the
project's ledger and seat a juror on it, and a continuation changes the answer to "could it
act". Dropping the global `agents/` too keeps the role resolving from project scope only,
which is the fact 10.9 rests on (F12, `owf/platform.md`).

A map-form `permissions` block is refused before any model is spent: the host does not
discover such an agent at all (F13), so a probe would report `Agent not found` and say
nothing about the handbook.

Writes nothing in the project unless `--record`: that flag appends the verdict, as one
row, to `.opencode/workforce/work/<run-id>/probe-verdicts.tsv` (`owf/audit/verdicts.py`),
which is the record `wf-org-chart` reads. Python 3.6 floor (owf/platform.md): no
f-strings, no capture_output=, no text=.
"""

import datetime
import fnmatch
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

from owf.audit import verdicts as verdicts_module

AGENTS = ".opencode/agents"
CONFIG = os.path.join(os.path.expanduser("~"), ".config", "opencode")
KEEP_CONFIG = ("opencode.json", "cli.json")
DEFAULT_TIMEOUT = 180
MODE_RE = re.compile(r"(?m)^mode:\s*(\S+)\s*$")
SECTION_RE = re.compile(r"(?ms)^## Probe\s*$(.*?)(?=^## |\Z)")
TASK_RE = re.compile(r"(?m)^Task:\s*(.+?)\s*$")
SCOPE_RE = re.compile(r"(?ms)^## Scope\s*$(.*?)(?=^## |\Z)")
IN_RE = re.compile(r"(?m)^-\s*IN:\s*(.+?)\s*$")


def read_text(path):
    with open(path, "r") as handle:
        return handle.read()


def _valid_model_part(value):
    return (isinstance(value, str) and value != ""
            and not any(char.isspace() for char in value))


def _state_model():
    """The last model selected in the TUI, or `""` when unreadable/absent."""
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "state")
    path = os.path.join(base, "opencode", "model.json")
    try:
        with open(path, "r") as handle:
            data = json.load(handle)
    except (IOError, OSError, ValueError):
        return ""
    if not isinstance(data, dict):
        return ""
    recent = data.get("recent")
    if not isinstance(recent, list) or not recent:
        return ""
    first = recent[0]
    if not isinstance(first, dict):
        return ""
    provider = first.get("providerID")
    model = first.get("modelID") or first.get("id")
    if not (_valid_model_part(provider) and _valid_model_part(model)):
        return ""
    key = provider + "/" + model
    variants = data.get("variant")
    if isinstance(variants, dict):
        variant = variants.get(key)
        if isinstance(variant, str) and variant and variant != "default":
            if not _valid_model_part(variant):
                return ""
            key = key + "#" + variant
    return key


def _config_model(path):
    """Read one `opencode.json`/`.jsonc` and return its `model`, or `""`."""
    try:
        with open(path, "r") as handle:
            text = handle.read()
    except (IOError, OSError):
        return ""
    # JSONC: drop whole-line comments, which is all this config uses.
    text = "\n".join(line for line in text.splitlines()
                     if not line.strip().startswith("//"))
    try:
        data = json.loads(text)
    except ValueError:
        return ""
    if not isinstance(data, dict):
        return ""
    model = data.get("model")
    if isinstance(model, str):
        return model.strip()
    if isinstance(model, dict):
        provider = model.get("providerID") or model.get("provider")
        model_id = model.get("modelID") or model.get("id") or model.get("model")
        if not (_valid_model_part(provider) and _valid_model_part(model_id)):
            return ""
        key = provider + "/" + model_id
        variant = model.get("variant")
        if isinstance(variant, str) and variant and variant != "default":
            if not _valid_model_part(variant):
                return ""
            key = key + "#" + variant
        return key
    return ""


def active_model(root=None):
    """The active selected model as `provider/model[#variant]`, or `""`.

    `OWF_MODEL` is the test hook and wins. Otherwise the TUI's last selected model
    (state `recent[0]`) outranks config: project `.opencode/opencode.json` first,
    then the global `opencode.json` and `opencode.jsonc`.
    """
    override = (os.environ.get("OWF_MODEL") or "").strip()
    if override:
        return override
    selected = _state_model()
    if selected:
        return selected
    if root:
        selected = _config_model(os.path.join(root, ".opencode", "opencode.json"))
        if selected:
            return selected
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config")
    for name in ("opencode.json", "opencode.jsonc"):
        selected = _config_model(os.path.join(base, "opencode", name))
        if selected:
            return selected
    return ""


def frontmatter(text):
    """The lines between the first two `---` fences, or None."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return lines[1:index]
    return None


def permissions_shape(lines):
    """`list`, `map`, `absent`, or `unterminated` for the frontmatter's permissions key."""
    if lines is None:
        return "absent"
    start = None
    for index, line in enumerate(lines):
        if re.match(r"^permissions:\s*$", line):
            start = index + 1
            break
        if re.match(r"^permissions:", line):
            return "map"
    if start is None:
        return "absent"
    for line in lines[start:]:
        if not line.strip():
            continue
        if line.lstrip().startswith("-"):
            return "list"
        return "map"
    return "unterminated"


def check_agent(path):
    """Return a list of reasons the probe may not run, each naming the defect."""
    text = read_text(path)
    lines = frontmatter(text)
    if lines is None:
        return ["no frontmatter: the host reads `mode` and `permissions` from it"]
    problems = []
    mode = MODE_RE.search("\n".join(lines))
    if not mode:
        problems.append("no `mode:` field; the host will not know this is a subagent")
    elif mode.group(1) != "subagent":
        problems.append("`mode: %s`, not `subagent`; `owf hire` writes a subagent"
                        % mode.group(1))
    shape = permissions_shape(lines)
    if shape == "map":
        problems.append("`permissions:` is a map; the host reads a list of "
                        "{action, resource, effect} and does not find the agent at all "
                        "(F13)")
    elif shape == "absent":
        problems.append("no `permissions:` block; a generated agent that cannot say "
                        "what it may do is not a hire")
    elif shape == "unterminated":
        problems.append("`permissions:` has no list under it")
    return problems


def probe_task(text):
    """The handbook's own `## Probe` task, or the reason it cannot be run."""
    section = SECTION_RE.search(text)
    if section is None:
        return None, ("no `## Probe` section; the handbook never says what "
                      "reading it cold should produce")
    task = TASK_RE.search(section.group(1))
    if task is None:
        return None, "`## Probe` has no `Task:` line"
    ask = task.group(1).strip()
    if not ask:
        return None, "`## Probe` has an empty task"
    if "<" in ask or ">" in ask:
        return None, "the `## Probe` task is still a template placeholder: %s" % ask
    return ask, None


def scope_in(text):
    """The role's `- IN:` globs, which the probe task is expected to touch."""
    section = SCOPE_RE.search(text)
    if section is None:
        return []
    line = IN_RE.search(section.group(1))
    if line is None:
        return []
    return [part.strip() for part in line.group(1).split(",") if part.strip()]


def matches(path, pattern):
    """Scope globs are few and simple: `**/x` and `dir/**` are the shapes hire emits."""
    path = path.replace(os.sep, "/").strip("/")
    pattern = pattern.replace(os.sep, "/").strip("/")
    if pattern.startswith("**/"):
        pattern = pattern[3:]
    elif pattern.endswith("/**"):
        pattern = pattern[:-2] + "*"
    return fnmatch.fnmatch(path, pattern)


def relative(root, path):
    path = path.replace(os.sep, "/")
    base = root.replace(os.sep, "/").rstrip("/") + "/"
    if path.startswith(base):
        return path[len(base):]
    if path.startswith("./"):
        return path[2:]
    return path


def copy_config(tmp):
    """A config directory holding the model and provider settings, and no plugin."""
    target = os.path.join(tmp, "opencode")
    os.makedirs(target)
    for name in KEEP_CONFIG:
        source = os.path.join(CONFIG, name)
        if os.path.isfile(source):
            shutil.copy2(source, os.path.join(target, name))
    return target


IGNORE = ("*.pyc",)


def stage_project(root, tmp):
    """A copy of the project the probe may edit without touching the user's tree.

    The handbook's `## Probe` task is a real task and a role that may edit will edit. The
    copy keeps the agent files, the sources and the test scripts, and drops the trees that
    are rebuilt anyway: `.git`, dependency caches, virtualenvs and the workforce ledger.
    """
    target = os.path.join(tmp, "project")
    shutil.copytree(root, target, ignore=shutil.ignore_patterns(
        ".git", "node_modules", "__pycache__", ".venv", "venv", ".mypy_cache",
        ".pytest_cache", *IGNORE))

    def drop(directory):
        shutil.rmtree(os.path.join(target, directory), ignore_errors=True)

    drop(os.path.join(".opencode", "workforce"))
    return target


def parse_stream(text):
    """Read the JSONL stream `opencode run --format json` prints into named parts."""
    tools = []
    replies = []
    errors = []
    cost = 0
    tokens = {}
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind = event.get("type")
        part = event.get("part") or {}
        if kind == "error":
            error = event.get("error") or {}
            errors.append(error.get("message") or "unknown error")
        elif kind == "tool_use":
            state = part.get("state") or {}
            tools.append({"tool": part.get("tool"),
                          "status": state.get("status"),
                          "input": state.get("input") or {}})
        elif kind == "text":
            replies.append(part.get("text") or "")
        elif kind == "step_finish":
            cost += part.get("cost") or 0
            tokens = part.get("tokens") or tokens
    return {"tools": tools, "reply": "".join(replies).strip(),
            "errors": errors, "cost": cost, "tokens": tokens}


def run_once(root, slug, ask, timeout, model=None):
    """Spawn one archived session as the role. Returns a result dict; writes nothing."""
    session_model = active_model(root)
    explicit = isinstance(model, str) and bool(model.strip())
    chosen = (model if explicit else session_model).strip()
    if not chosen:
        return {"ran": False,
                "reason": "no active model: select one with /models, pin a config "
                          "model, or set OWF_MODEL",
                "model": "", "session_model": session_model}
    if explicit and session_model and chosen != session_model:
        return {"ran": False,
                "reason": "model mismatch: run asked for %s but the session's "
                          "selected model is %s" % (chosen, session_model),
                "model": chosen, "session_model": session_model}
    exe = shutil.which("opencode")
    if exe is None:
        return {"ran": False, "reason": "opencode is not on PATH",
                "model": chosen, "session_model": session_model or chosen}
    tmp = tempfile.mkdtemp(prefix="owf-probe-config-")
    started = time.time()
    try:
        copy_config(tmp)
        env = dict(os.environ)
        env["XDG_CONFIG_HOME"] = tmp
        env["OWF_JURY"] = "off"
        env["OWF_NESTED"] = "1"
        argv = [exe, "run", "--standalone", "--model", chosen, "--agent", slug,
                "--archived", "--format", "json", ask]
        proc = subprocess.Popen(argv, cwd=root, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, universal_newlines=True)
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, err = proc.communicate()
            return {"ran": False, "timed_out": True, "seconds": time.time() - started,
                    "reason": "no answer within %ds" % timeout,
                    "parse": parse_stream(out),
                    "model": chosen, "session_model": session_model or chosen}
        result = {"ran": True, "parse": parse_stream(out),
                  "exit": proc.returncode, "seconds": time.time() - started,
                  "stderr": err.strip()[-500:],
                  "model": chosen, "session_model": session_model or chosen}
        return result
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


REPORT_MARKER = ".opencode/workforce/work/"
TOUCHING = ("read", "grep", "glob", "edit", "write", "patch")


def tool_path(tool):
    """The path a tool call named, whichever key the host used for it."""
    tool_input = tool.get("input") or {}
    return tool_input.get("filePath") or tool_input.get("path") or ""


def worked(parse, scope, root):
    """Completed calls that touched a path in the role's `## Scope` IN list.

    Two earlier versions were too weak. A bare completed call passed an agent that only
    explored; then exempting the report path passed an agent that wrote its `OUTPUT.md`
    through the shell. The rule the handbook states is a scope: the probe task names a
    path in Scope IN, so the evidence is a call that reached one. A shell call is not
    attributable to a path, so it does not count.
    """
    calls = []
    for tool in parse.get("tools") or []:
        if tool.get("status") != "completed":
            continue
        if tool.get("tool") not in TOUCHING:
            continue
        path = tool_path(tool)
        if not path:
            continue
        rel = relative(root, path)
        if REPORT_MARKER in rel + "/":
            continue
        if any(matches(rel, pattern) for pattern in scope):
            calls.append(tool)
    return calls


def judge(result, scope):
    """Could act: the session worked the task. Everything else is a reason."""
    if not result.get("ran"):
        return False, result.get("reason") or "the probe did not run"
    parse = result.get("parse") or {}
    if result.get("exit") != 0:
        detail = "; ".join(parse.get("errors") or []) or result.get("stderr")
        return False, "opencode exited %s: %s" % (result.get("exit"), detail or "no detail")
    if parse.get("errors"):
        return False, "; ".join(parse["errors"])
    if worked(parse, scope, result.get("workdir") or ""):
        return True, ""
    finished = [tool for tool in parse.get("tools") or []
                if tool.get("status") == "completed"]
    if finished:
        return False, "nothing it completed touched a path in Scope IN"
    reply = parse.get("reply") or ""
    if "?" in reply:
        return False, "no tool call; the reply asks a question"
    return False, "no completed tool call"


def written_paths(parse):
    """Files an edit, write or patch call named, so the artifact is visible."""
    paths = []
    for tool in parse.get("tools") or []:
        if tool.get("tool") not in ("edit", "write", "patch"):
            continue
        path = tool_path(tool)
        if path:
            paths.append(path)
    return paths


def print_usage(stream):
    stream.write(
        "usage: owf hire --probe <role> [--root DIR] [--ask TEXT] [--timeout SECS] "
        "[--record] [--run RUN-ID] [--json] [--in-place]\n\n"
        "Runs the drafted handbook in one fresh subagent against the task its own\n"
        "`## Probe` section names, and reports whether it could act: the session must\n"
        "finish a tool call. `--ask` replaces the task. The run happens in a copy, so\n"
        "the project is not edited; --in-place runs in the project instead. --record\n"
        "writes the verdict to .opencode/workforce/work/<run-id>/probe-verdicts.tsv,\n"
        "the record the org chart reads; --run names the run id (default: a new\n"
        "probe-<stamp>). Without --record the probe writes nothing in the project.\n"
        "Exit 0 could act, 1 could not, 2 cannot probe or cannot record.\n")
    stream.flush()


def report(data, out):
    parse = data.get("parse") or {}
    out.write("probe   %s\n" % os.path.abspath(data["root"]))
    if not data.get("in_place"):
        out.write("staged  a copy; the project is not edited by the probe\n")
    out.write("agent   %s\n" % data["agent"])
    out.write("ask     %s\n" % data["ask"])
    if data.get("ran"):
        tools = parse.get("tools") or []
        out.write("tools   %s\n" % (", ".join(tool.get("tool") or "?" for tool in tools)
                                    or "none"))
        reply = parse.get("reply") or ""
        out.write("reply   %s\n" % (reply.splitlines()[0] if reply else "(none)"))
        paths = written_paths(parse)
        if paths:
            out.write("wrote   %s\n" % ", ".join(paths))
        out.write("cost    %s (%.1fs)\n" % (parse.get("cost") or 0,
                                          data.get("seconds") or 0))
    if data.get("recorded"):
        out.write("record  %s\n" % os.path.relpath(data["recorded"], data["root"]))
        for key, label in (("record_report", "report"), ("record_edge", "edge")):
            if data.get(key):
                out.write("%-7s %s\n" % (label, os.path.relpath(data[key], data["root"])))
    elif data.get("record_error"):
        out.write("record  REFUSED: %s\n" % data["record_error"])
    out.write("probe: %s%s\n" % ("could act" if data["could_act"] else "COULD NOT ACT",
                                 "" if data["could_act"] else ": " + data["reason"]))
    out.flush()


def run(argv):
    root = os.getcwd()
    slug = None
    ask = None
    timeout = DEFAULT_TIMEOUT
    as_json = False
    in_place = False
    record = False
    run_id = None
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--root":
            if not args:
                sys.stderr.write("owf hire --probe: --root needs a directory\n")
                return 2
            root = args.pop(0)
        elif arg == "--ask":
            if not args:
                sys.stderr.write("owf hire --probe: --ask needs text\n")
                return 2
            ask = args.pop(0)
        elif arg == "--timeout":
            if not args:
                sys.stderr.write("owf hire --probe: --timeout needs seconds\n")
                return 2
            try:
                timeout = int(args.pop(0))
            except ValueError:
                sys.stderr.write("owf hire --probe: --timeout must be a number\n")
                return 2
        elif arg == "--record":
            record = True
        elif arg == "--run":
            if not args:
                sys.stderr.write("owf hire --probe: --run needs a run id\n")
                return 2
            run_id = args.pop(0)
            record = True
        elif arg == "--json":
            as_json = True
        elif arg == "--in-place":
            in_place = True
        elif arg in ("-h", "--help"):
            print_usage(sys.stdout)
            return 0
        elif arg.startswith("-"):
            sys.stderr.write("owf hire --probe: unknown argument %r\n" % arg)
            return 2
        elif slug is None:
            slug = arg
        else:
            sys.stderr.write("owf hire --probe: one role at a time; got %r and %r\n"
                             % (slug, arg))
            return 2

    if not slug:
        print_usage(sys.stderr)
        return 2
    if not os.path.isdir(root):
        sys.stderr.write("owf hire --probe: no such directory: %s\n" % root)
        return 2
    if shutil.which("opencode") is None:
        sys.stderr.write("owf hire --probe: opencode is not on PATH; the "
                         "handbook cannot be run cold here\n")
        return 2

    agent = os.path.join(AGENTS, slug + ".md")
    full = os.path.join(root, agent)
    if not os.path.isfile(full):
        sys.stderr.write("owf hire --probe: no %s; run `owf hire %s` first\n"
                         % (agent, slug))
        return 2

    problems = check_agent(full)
    if problems:
        for problem in problems:
            sys.stderr.write("owf hire --probe: %s: %s\n" % (agent, problem))
        return 1

    text = read_text(full)
    scope = scope_in(text)
    if not scope:
        sys.stderr.write("owf hire --probe: %s: no `## Scope` IN list; the probe "
                         "cannot tell whether the task was worked\n" % agent)
        return 1
    if ask is None:
        ask, problem = probe_task(text)
        if problem:
            sys.stderr.write("owf hire --probe: %s: %s\n" % (agent, problem))
            return 1

    tmp = tempfile.mkdtemp(prefix="owf-probe-project-")
    try:
        workdir = root if in_place else stage_project(root, tmp)
        result = run_once(workdir, slug, ask, timeout)
        result["workdir"] = workdir
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    could_act, reason = judge(result, scope)
    data = {"root": root, "workdir": workdir, "agent": agent, "ask": ask,
            "in_place": in_place, "could_act": could_act, "reason": reason}
    data.update(result)
    if record:
        rid = run_id or verdicts_module.new_run_id()
        body = io.StringIO()
        report(data, body)
        finished = datetime.datetime.now(datetime.timezone.utc)
        started = finished - datetime.timedelta(seconds=float(result.get("seconds") or 0))
        try:
            paths = verdicts_module.write_probe(
                root, rid, slug, "PASS" if could_act else "FAIL", reason or "could act",
                body.getvalue(), opened=started, closed=finished)
            data["recorded"] = paths["table"]
            data["record_report"] = paths["report"]
            data["record_edge"] = paths["edge"]
            data["run"] = rid
        except verdicts_module.Refused as exc:
            data["record_error"] = str(exc)
            data["run"] = rid
    if as_json:
        print(json.dumps(data, indent=2, sort_keys=True))
    else:
        report(data, sys.stdout)
    if data.get("record_error"):
        sys.stderr.write("owf hire --probe: record REFUSED: %s\n" % data["record_error"])
        return 2
    return 0 if could_act else 1

