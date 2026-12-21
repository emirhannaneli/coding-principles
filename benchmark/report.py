"""Summarize benchmark transcripts without running agents or reading prompt text into CSV."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys

COLUMNS = (
    "scenario rep phase agent agent_version model skill_commit status exit_code "
    "duration_ms turns input_tokens output_tokens cache_read_tokens cache_write_tokens "
    "changed_files test_result malformed_lines stderr_bytes transcript effort skill_loaded "
    "skill_discovered references_read repeated_reads"
).split()


METADATA = set(COLUMNS) - {
    "scenario", "rep", "phase", "status", "exit_code", "malformed_lines", "stderr_bytes", "transcript",
    "skill_loaded", "skill_discovered", "references_read", "repeated_reads",
}


def changed_files(run):
    """Count paths in the saved worktree, excluding setup done by run.sh."""
    if not (run / ".git").is_dir():
        return None

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=run, stderr=subprocess.PIPE)

    try:
        history = git("rev-list", "--first-parent", "--reverse", "HEAD").splitlines()
        # S10 commits a rounding change after the initial fixture commit.
        base = history[1 if run.name.startswith("S10-") else 0].decode()
        paths = set(git("diff", "--no-renames", "--name-only", "-z", base).split(b"\0"))
        paths.update(git("ls-files", "--others", "--exclude-standard", "-z").split(b"\0"))
        paths.discard(b"")
        return count_paths(run, base, paths)
    except (OSError, subprocess.CalledProcessError, IndexError):
        return None


def count_paths(run, base, paths):
    prop = b"gradle.properties"
    if prop in paths and (run / "gradle.properties").is_file():
        original = subprocess.run(["git", "show", base + ":gradle.properties"], cwd=run,
                                  capture_output=True).stdout
        if (run / "gradle.properties").read_bytes() == original + b"\norg.gradle.daemon=false\n":
            paths.remove(prop)
    return sum(not p.startswith((b".claude/skills/coding-principles/",
                                 b".agents/skills/coding-principles/")) for p in paths)


BUILD_COMMAND = re.compile(r"gradlew|\bgradle\b|\bmvn\b|\bnpm (?:run )?(?:test|build)\b|\bpytest\b|\bgo (?:test|build)\b|\bcargo (?:test|build)\b")


def agy_result(result, data):
    # A result is cumulative. Step updates and previous results must not be added.
    usage = result.get("usage")
    usage = usage if isinstance(usage, dict) else {}
    seconds = result.get("duration_seconds")
    data.update(agent="agy", turns=result.get("num_turns"),
                duration_ms=round(seconds * 1000) if type(seconds) in (int, float) else None,
                input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
                cache_read_tokens=usage.get("cache_read_tokens"),
                cache_write_tokens=usage.get("cache_write_tokens"))
    # A successful process can still stop at an approval boundary.
    if result.get("status") == "SUCCESS" and result.get("denied_actions") and not str(
            result.get("response") or "").strip():
        return "needs_review"
    return {"SUCCESS": "ok", "ERROR": "failed", "TIMEOUT": "timeout"}.get(result.get("status"))


SKILL_PATH = re.compile(r"(?:^|/)skills/coding-principles(?:/(.*))?$")
SIMPLE_COMMAND = re.compile(r"(ls|cat)[ \t]+(?!-)([\w./+-]+)")


def read_metrics(calls, failed):
    discovered = loaded = False
    references = set()
    seen = set()
    repeats = 0
    for tool_id, name, inputs in calls:
        if name == "Skill" and inputs.get("skill") == "coding-principles":
            discovered = True
            loaded |= tool_id not in failed
            continue

        listing = False
        offset = limit = None
        if name == "Read":
            path = inputs.get("file_path")
            offset, limit = inputs.get("offset"), inputs.get("limit")
            if any(v is not None and type(v) is not int for v in (offset, limit)):
                continue
        elif name == "Bash":
            command = inputs.get("command")
            match = SIMPLE_COMMAND.fullmatch(command.strip()) if isinstance(command, str) else None
            if not match:
                continue
            listing = match[1] == "ls"
            path = match[2]
        else:
            continue
        if not isinstance(path, str) or not path:
            continue
        path = Path(path)
        if ".." in path.parts:
            continue
        target = SKILL_PATH.search(str(path))
        if target:
            discovered = True
        if listing or tool_id in failed:
            continue
        if target:
            relative = target[1] or ""
            if relative == "SKILL.md":
                loaded = True
            elif relative.startswith("references/") and relative.endswith(".md"):
                references.add(relative)
        key = (path, offset, limit)
        if key in seen:
            repeats += 1
        seen.add(key)
    return dict(skill_discovered=discovered, skill_loaded=loaded,
                references_read=len(references), repeated_reads=repeats)


def metrics(path):
    data = {"malformed_lines": 0}
    turns = 0
    totals = {}
    terminal = None
    builds = []
    assistant_seen = False
    calls = []
    failed = set()
    if not path.exists():
        return data, terminal
    with path.open(errors="replace") as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except ValueError:
                event = None
            if not isinstance(event, dict):
                data["malformed_lines"] += 1
                continue
            kind = event.get("type")
            message = event.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            if isinstance(content, list):
                assistant_seen |= kind == "assistant"
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    if kind == "user" and block.get("type") == "tool_result" and block.get("is_error"):
                        if isinstance(block.get("tool_use_id"), str):
                            failed.add(block["tool_use_id"])
                    inputs = block.get("input")
                    if kind != "assistant" or block.get("type") != "tool_use" or not isinstance(inputs, dict):
                        continue
                    tool_id = block.get("id")
                    if tool_id is not None and not isinstance(tool_id, str):
                        continue
                    if block.get("name") in ("Skill", "Read", "Bash"):
                        calls.append((tool_id, block["name"], inputs))
                    command = inputs.get("command")
                    if isinstance(command, str) and BUILD_COMMAND.search(command):
                        builds.append(tool_id)
            if event.get("event") == "init" and isinstance(event.get("init"), dict):
                data.update(agent="agy", model=event["init"].get("model"))
            elif event.get("event") == "result" and isinstance(event.get("result"), dict):
                terminal = agy_result(event["result"], data)
            elif kind == "system" and event.get("subtype") == "init":
                data.update(agent="claude", model=event.get("model"),
                            agent_version=event.get("claude_code_version"))
            elif kind == "result" and "subtype" in event:
                usage = event.get("usage")
                usage = usage if isinstance(usage, dict) else {}
                data.update(agent="claude", turns=event.get("num_turns"),
                            duration_ms=event.get("duration_ms"),
                            input_tokens=usage.get("input_tokens"),
                            output_tokens=usage.get("output_tokens"),
                            cache_read_tokens=usage.get("cache_read_input_tokens"),
                            cache_write_tokens=usage.get("cache_creation_input_tokens"))
                terminal = "failed" if event.get("is_error") or event["subtype"] != "success" else "ok"
                # If the last build or test command was denied, nothing proves the final state.
                denied = {d.get("tool_use_id") for d in event.get("permission_denials") or []
                          if isinstance(d, dict) and isinstance(d.get("tool_use_id"), str)}
                failed.update(denied)
                if terminal == "ok" and builds and builds[-1] in denied:
                    terminal = "needs_review"
            elif kind in ("thread.started", "turn.started", "turn.completed", "turn.failed"):
                data["agent"] = "codex"
                if kind == "turn.started":
                    terminal = None
                elif kind == "turn.failed":
                    terminal = "failed"
                elif kind == "turn.completed":
                    turns += 1
                    usage = event.get("usage")
                    usage = usage if isinstance(usage, dict) else {}
                    for field in ("input_tokens", "output_tokens", "cached_input_tokens"):
                        value = usage.get(field)
                        previous = totals.get(field, 0)
                        totals[field] = (previous + value if previous is not None
                                         and type(value) is int else None)
                    data.update(turns=turns, input_tokens=totals["input_tokens"],
                                output_tokens=totals["output_tokens"],
                                cache_read_tokens=totals["cached_input_tokens"])
                    terminal = "ok"
    if data.get("agent") == "claude" and assistant_seen:
        data.update(read_metrics(calls, failed))
    return data, terminal


def summarize(work, path):
    relative = path.relative_to(work / "results")
    phase = path.parent.name
    scenario, _, rep = path.stem.partition("-")
    data, terminal = metrics(path)
    if len(relative.parts) >= 3:
        data.setdefault("agent", relative.parts[-3])
    err = Path(str(path) + ".err")
    if err.exists():
        data["stderr_bytes"] = err.stat().st_size
    code = None
    exit_file = Path(str(path) + ".exit")
    if exit_file.exists():
        raw = exit_file.read_text(errors="replace").strip().removeprefix("exit=")
        if raw.isascii() and raw.isdecimal() and len(raw) <= 3:
            code = int(raw)

    data.update(scenario=scenario, rep=rep, phase=phase, exit_code=code,
                transcript=str(relative), changed_files=changed_files(work / relative.with_suffix("")))
    meta = Path(str(path) + ".meta.json")
    if meta.exists():
        values = json.loads(meta.read_text())
        if not isinstance(values, dict) or not set(values) <= METADATA:
            raise ValueError(f"Invalid metadata fields in {meta}")
        data.update(values)

    if not any(Path(str(path) + suffix).exists() for suffix in ("", ".exit", ".err")):
        status = "missing"
    elif code == 124 or terminal == "timeout":
        status = "timeout"
    elif code or terminal == "failed":
        status = "failed"
    elif code is None or not path.exists():
        status = "incomplete"
    elif terminal == "needs_review":
        status = "needs_review"
    elif terminal is None:
        status = "unverified"
    else:
        status = "ok"
    return dict(data, status=status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, nargs="?", default=os.getenv("BENCH_WORK", "bench-work"))
    parser.add_argument("--rep", help="Only include this exact repetition label")
    parser.add_argument("--agents", nargs="+", choices=["claude", "codex", "agy"])
    parser.add_argument("--scenarios", nargs="+", help="Expected scenarios for both phases")
    parser.add_argument("--phases", nargs="+", choices=["baseline", "skill", "auto", "plain"],
                        default=["baseline", "skill"], help="Expected phases (default: baseline skill)")
    parser.add_argument("--check", action="store_true", help="Fail on non-ok or malformed runs")
    args = parser.parse_args()
    work = args.work
    root = work / "results"
    if args.agents or args.scenarios:
        if not (args.agents and args.scenarios and args.rep):
            parser.error("Expected runs require --agents, --scenarios and --rep together")
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._-]*", args.rep) or ".." in args.rep:
            parser.error("Invalid repetition label")
        if not all(re.fullmatch(r"[A-Za-z0-9_]+", sc) for sc in args.scenarios):
            parser.error("Invalid scenario label")
        if not root.is_dir():
            parser.error(f"Missing results directory: {root}")
        paths = {
            root / agent / phase / f"{sc}-{args.rep}.jsonl"
            for agent in args.agents for phase in args.phases for sc in args.scenarios
        }
    else:
        paths = set(root.rglob("*.jsonl"))
        paths.update(p.with_suffix("") for p in root.rglob("*.jsonl.exit"))
        paths.update(p.with_suffix("") for p in root.rglob("*.jsonl.err"))
        if args.rep:
            paths = {p for p in paths if p.stem.partition("-")[2] == args.rep}
    if not paths:
        parser.error(f"No benchmark transcripts or exit records under {root}")
    writer = csv.DictWriter(sys.stdout, fieldnames=COLUMNS)
    writer.writeheader()
    issues = 0
    for path in sorted(paths):
        row = summarize(work, path)
        writer.writerow(row)
        if row["status"] != "ok" or row["malformed_lines"]:
            issues += 1
    if args.check and issues:
        print(f"{issues} of {len(paths)} runs need review", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
