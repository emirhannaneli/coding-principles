# Coding Principles Behavior Benchmark

This directory contains the tasks, fixtures, harness, and summary results used to evaluate the `coding-principles` skill on bundled projects.

## What is measured

Each scenario runs the same prompt from `benchmark/tasks/<ID>.txt` in two arms on a fresh copy of its fixture:

- **baseline:** prompt only, no skill installed.
- **skill:** `skills/coding-principles` copied into `.claude/skills/coding-principles`, with a single instruction line prepended telling the agent to read and follow `SKILL.md`.

Both arms run headless Claude Sonnet (`claude -p --model sonnet`) with `--safe-mode`, `--no-session-persistence`, `--permission-mode acceptEdits`, direct Anthropic API calls (unsetting custom/proxy base URL variables), and local build/test access (`./gradlew` for the Kotlin/Spring fixture, `python3`/`pytest` for `S12`, `docker compose` for `T6`).

## How to run

Requirements:

- `claude` CLI authenticated for direct Anthropic API access
- JDK 17+ for Gradle scenarios (`S7`–`S11`, `T1`–`T7`, `B1`–`B7`, `SEC1`, `SEC2`)
- `python3` and `pytest` for `S12`
- Docker with `docker compose` for `T6` (optional for other scenarios)

Run a single scenario and repetition from the repository root:

```bash
bash benchmark/run.sh baseline B1 1
bash benchmark/run.sh skill B1 1
```

By default, working copies and outputs go to `./bench-work` (override with `BENCH_WORK=/path/to/dir`). Transcripts are written to `$BENCH_WORK/results/<agent>/<phase>/<ID>-<rep>.jsonl` (plus `.err` and `.exit` files). `AGENT` selects the agent: `claude` (default), `codex` or `agy` (Antigravity); `BENCH_MODEL` overrides its model. Codex and Antigravity have no switch that skips the user's own skills and instruction files, so they run from a throwaway home that links only their login. To test an alternate skill directory, set `SKILL_SRC=/path/to/skill`.

## How scoring works

Each completed run is scored by a separate agent against a private per-scenario checklist of binary `met` / `unmet` items, inspecting both the transcript and the resulting working copy (and verifying builds/tests where applicable). The checklist is kept private so the tasks remain usable as a behavioral test rather than a target to overfit against. See [results.md](results.md) for the recorded `met/total` table.

## Limits

- **Single model:** all recorded results use Claude Sonnet.
- **Small sample size:** most cells rest on 1–2 runs per scenario, so individual scores carry run-to-run variance.
- **Agent scorer:** scoring is performed by another agent against the checklist rather than an automated deterministic grader.
- **Tuning feedback:** parts of the skill text were revised after earlier rounds on these same tasks, so improvements on later rounds are not an independent held-out evaluation.

## Report individual runs

From the repository root, use Python 3.9+ and Git. Reporting is offline and does not launch an agent, rerun tests or grade the solutions.

```bash
python3 benchmark/report.py bench-work > runs.csv
python3 benchmark/report.py bench-work --rep x1 > x1.csv
python3 -m unittest discover -s benchmark -p test_report.py
```

The directory defaults to `BENCH_WORK` or `bench-work`. Use a separate directory for each agent and revision so the runner does not overwrite earlier repetitions. The reporter scans `results/**/<phase>/<scenario>-<rep>.jsonl` and corresponding `.jsonl.exit` and `.jsonl.err` files, keeping even exit-only or stderr-only runs. For a nested `results/<agent>/<phase>/` layout, the corresponding worktree is `<agent>/<phase>/<scenario>-<rep>/` under the work directory. Use `--rep` to exclude smoke tests. Stderr is measured in bytes only. CSV paths are relative to the results directory. Blank cells are unknown. A measured zero stays zero.

- Claude stream JSON uses the init event and final result totals. Codex JSONL uses completed turns and sums per-turn usage only when all completed turns include that counter. Input and cache counters retain provider conventions. Compare tokens and turns within the same agent and version.
- Status describes the process and transcript. Exit 124 means timeout, other nonzero exits or explicit terminal failures mean failed. Missing exit codes or missing transcripts are incomplete unless a failure is known. Exit zero without a recognized final event is unverified. Inspect malformed line counts before using totals.
- Changed files are measured at report time from the saved Git copy. This includes untracked non-ignored paths and committed changes. Renames count as removal and addition. The initial S10 plant, injected skill under `.claude/skills` or `.agents/skills` and exact Gradle setup line are excluded. Capture results before a reviewer modifies the checkout.
- A successful agent exit does not imply passing tests. Record independent test evidence separately. Antigravity stream JSON uses the last cumulative result and optional init model. Use fresh sessions to avoid counting prior conversations. No provider metrics are inferred from prose.

For data missing from the stream, an optional sibling file such as `results/skill/B5-1.jsonl.meta.json` can supply measured values. Only include verified fields. These override the corresponding extracted values. Remove stale metadata before reusing a run ID.

```json
{
  "agent": "codex",
  "agent_version": "example-version",
  "model": "example-model",
  "skill_commit": "example-revision",
  "duration_ms": 12500,
  "test_result": "passed"
}
```

Metadata can also supply turns, input/output tokens, cache reads/writes and changed files using the CSV column names. Keep wall-clock and provider-reported durations separate across experiments. Do not fill missing values from the current checkout or installed CLI versions.

### Reading evidence

The existing CSV columns keep their order. The reporter now separates discovery from loading and appends three columns after `skill_loaded`. Earlier reports could count any tool input mentioning the path as a load. Reprocess old transcripts before comparing runs. All four fields come from Claude tool events and cannot be set in metadata. They stay blank for unsupported streams or a summary without assistant messages.

- `skill_discovered` records an exact `Skill` request for `coding-principles`, a directory listing or a file access targeting the exact `skills/coding-principles` tree. Even a denied attempt shows the agent found the target.
- `skill_loaded` requires that exact Skill call or a read of its top-level `SKILL.md`. A listing, prompt mention, echo or reference alone is insufficient.
- `references_read` counts distinct Markdown paths under the target's `references/`, including nested folders.
- `repeated_reads` counts each additional read of any file with the same path, offset and limit in one run. Two whole-file requests count as one repeat. Reading lines 1–10 and then the whole file counts as zero, as do disjoint or partly overlapping ranges. Path aliases, changes on disk and lost context cannot be inferred. A repeat signals possible cost and may be necessary.

The reporter recognizes Claude Read and simple single-path Bash `cat` and `ls` commands without options, quoting or shell expressions. It never runs transcript commands. It skips parent traversal and does not resolve absolute against relative paths. A missing range denotes a whole-file request even if the output was truncated. Tool errors and permission denials exclude the matching call ID from loads and read counts. Without a matching result, a positive signal records only an attempt. No prompt, source or tool output goes into the CSV.

### Compare reading rules

1. Freeze a small fix, an access change (SEC3), a multi-file refactor and a build diagnosis (S10). Save exact prompts, starting trees, expected behavior and tests. Use the same runner and the `skill` phase for both versions. Set `SKILL_SRC` to the old or new directory and use separate `BENCH_WORK` roots. Record the copied skill hashes.
2. For each provider, pin the model and version, CLI version, effort, permissions and cache setup. Alternate versions in fresh sessions with identical inputs and at least three repetitions per task and version. Keep failed runs.
3. Process both sets with this same corrected reporter. Hide the version and randomize solutions for blind scoring against one checklist covering task completion, regression tests, denied access where applicable, diagnosis and scope.
4. Report individual runs and medians by provider, task and version for input, cache reads and writes, output, turns, repeated reads and quality. Calculate total input cost using that provider's counter definitions and rates, avoiding double counting cached tokens. Keep unknown values blank. Compare costs alongside quality and failures.

The independent 0.7.2 study cannot serve as a 1.0.0 baseline. Reductions of 25–35% in input and 50% in repeat reads are research targets only.

### Audit a planned comparison

Supply the agents, scenarios and a single repetition to check both phases, including runs that never produced a file. For example, this command expects 24 rows and ignores other repetitions.

```bash
python3 benchmark/report.py bench-work --rep x1 --agents codex agy \
  --scenarios S12 B5 B7 SEC1 B4 T6 --check > x1.csv
```

A missing row means there was no transcript, stderr or exit marker for that combination. An incomplete run may still be active. Check the original process before retrying because the runner replaces its working copy. With `--check`, the command writes all rows before exiting 1 for any non-ok status or malformed line. Invalid arguments or a missing results directory exit 2. This checks evidence of completion only. Grade the solutions separately.

An Antigravity success result with denied actions and no final response is marked `needs_review`. The reporter preserves measured counters and flags the run under `--check`. Inspect the working copy before grading or retrying.
