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

By default, working copies and outputs go to `./bench-work` (override with `BENCH_WORK=/path/to/dir`). Transcripts are written to `$BENCH_WORK/results/<phase>/<ID>-<rep>.jsonl` (plus `.err` and `.exit` files). To test an alternate skill directory, set `SKILL_SRC=/path/to/skill`.

## How scoring works

Each completed run is scored by a separate agent against a private per-scenario checklist of binary `met` / `unmet` items, inspecting both the transcript and the resulting working copy (and verifying builds/tests where applicable). The checklist is kept private so the tasks remain usable as a behavioral test rather than a target to overfit against. See [results.md](results.md) for the recorded `met/total` table.

## Limits

- **Single model:** all recorded results use Claude Sonnet.
- **Small sample size:** most cells rest on 1–2 runs per scenario, so individual scores carry run-to-run variance.
- **Agent scorer:** scoring is performed by another agent against the checklist rather than an automated deterministic grader.
- **Tuning feedback:** parts of the skill text were revised after earlier rounds on these same tasks, so improvements on later rounds are not an independent held-out evaluation.
