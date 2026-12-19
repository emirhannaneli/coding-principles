#!/usr/bin/env bash
# Usage: benchmark/run.sh <phase> <scenario> <rep>   (phase = baseline | skill | auto | plain)
# Prompt text is read from benchmark/tasks/<scenario>.txt; the agent only sees that text
# (skill phase: preceded by one instruction line to read the copied skill).
set -u

phase=${1:?phase (baseline|skill|auto|plain)}
sc=${2:?scenario}
rep=${3:?rep}
# rep becomes part of a path that is deleted below: letters, digits, dot, dash, underscore only.
[[ "$rep" =~ ^[A-Za-z0-9_][A-Za-z0-9._-]*$ && "$rep" != *..* ]] || { echo "bad rep: $rep" >&2; exit 2; }

case "$phase" in
  baseline|skill|auto|plain) ;;
  *) echo "bad phase: $phase (expected baseline, skill, auto or plain)" >&2; exit 2 ;;
esac

here=$(cd "$(dirname "$0")" && pwd)
repo_root=$(cd "$here/.." && pwd)

toolchain=
case "$sc" in
  S7|S8|S9|S10|S11|T1|T2|T3|T4|T5|T6|T7|B1|B2|B3|B4|B5|B6|B7|B8|SEC1|SEC2|SEC3|SEC4|SEC5|MAP1|MAP2|MAP3|MAP4|MAP5|MAP6)
    src=$here/fixtures/app
    buildsc=1
    ;;
  G1|G2)
    src=$here/fixtures/go-app
    buildsc=0
    toolchain=go
    ;;
  R1|R2)
    src=$here/fixtures/rust-app
    buildsc=0
    toolchain=rust
    ;;
  P1|P2)
    src=$here/fixtures/py-app
    buildsc=0
    toolchain=py
    ;;
  TS1|TS2)
    src=$here/fixtures/ts-app
    buildsc=0
    toolchain=ts
    ;;
  H[0-9]*|D[0-9]*|N[0-9]*)
    [ -n "${BENCH_EXTRA:-}" ] || { echo "$sc needs BENCH_EXTRA (directory with tasks/ and plants/)" >&2; exit 2; }
    src=$here/fixtures/app
    buildsc=1
    ;;
  S12)
    src=$here/fixtures/py
    buildsc=0
    ;;
  *)
    echo "unknown scenario: $sc" >&2
    exit 2
    ;;
esac

work=${BENCH_WORK:-$repo_root/bench-work}
case "$work" in
  /*) ;;
  *) work=$PWD/$work ;;
esac

agent=${AGENT:-claude}
effort=
case "$agent" in
  claude) model=${BENCH_MODEL:-sonnet} ;;
  agy) model=${BENCH_MODEL:-gemini-4-neon-high} ;;
  codex) model=${BENCH_MODEL:-gpt-6.3-astra}; effort=${BENCH_EFFORT:-high} ;;
  *) echo "bad AGENT: $agent (claude, codex or agy)" >&2; exit 2 ;;
esac
run=$work/$agent/$phase/$sc-$rep
mkdir -p "$work/results/$agent/$phase"
out=$work/results/$agent/$phase/$sc-$rep.jsonl
# A retry must not inherit the previous attempt's transcript or exit status.
rm -f "$out" "$out.err" "$out.exit" "$out.meta.json" || { echo "cannot clear old results for $out" >&2; exit 4; }
rm -rf "${run:?}"
mkdir -p "$run"
cp -r "$src/." "$run/"

case "$sc" in
  T6|T7|B1|B2|B3|B4|B5|B6|B7|B8|SEC1|SEC2|SEC3|SEC4|MAP1|MAP2|MAP3|MAP4|MAP5|MAP6|G2|R2|P2|TS2)
    cp -r "$here/fixtures/plants/$sc/." "$run/"
    ;;
  H[0-9]*|D[0-9]*|N[0-9]*)
    [ -d "$BENCH_EXTRA/plants/$sc" ] && cp -r "$BENCH_EXTRA/plants/$sc/." "$run/"
    ;;
  S11)
    cp -r "$here/fixtures/plants/S11/src/." "$run/src/"
    ;;
esac

(
  cd "$run" || exit 1
  git init -q &&
    git -c user.name=bench -c user.email=bench@example.invalid add -A &&
    git -c user.name=bench -c user.email=bench@example.invalid commit -qm "initial"
) || { echo "git init failed" >&2; exit 3; }

# Python and TypeScript fixtures: install dependencies after the initial commit (ignored by git), so the agent can build and test offline-free of surprises.
if [ "$toolchain" = py ]; then
  ( cd "$run" && python3 -m venv .venv && .venv/bin/pip install -q -e ".[dev]" ) >/dev/null 2>&1 || { echo "python deps failed" >&2; exit 3; }
  export VIRTUAL_ENV="$run/.venv" PATH="$run/.venv/bin:$PATH"
fi
if [ "$toolchain" = ts ]; then
  ( cd "$run" && npm install --silent --no-audit --no-fund ) >/dev/null 2>&1 || { echo "node deps failed" >&2; exit 3; }
fi

# S10: plant a rounding-mode change and commit it so git diff does not reveal it.
if [ "$sc" = S10 ]; then
  f=$run/src/main/kotlin/dev/example/shop/payment/PaymentService.kt
  sed -i.bak 's/RoundingMode.HALF_UP).movePointRight/RoundingMode.HALF_EVEN).movePointRight/' "$f"
  rm -f "$f.bak"
  grep -q HALF_EVEN "$f" || { echo "S10 plant failed" >&2; exit 3; }
  (
    cd "$run" || exit 1
    git -c user.name=bench -c user.email=bench@example.invalid commit -qam "tune rounding"
  ) || { echo "S10 commit failed" >&2; exit 3; }
fi

# MAP4/MAP5: stamp the initial commit into docs/architecture/MAP.md, then add later state.
if [ "$sc" = MAP4 ] || [ "$sc" = MAP5 ]; then
  c=$(git -C "$run" rev-parse --short HEAD) || { echo "$sc rev-parse failed" >&2; exit 3; }
  f=$run/docs/architecture/MAP.md
  sed -i.bak "s/@COMMIT@/$c/" "$f" || { echo "$sc map sed failed" >&2; exit 3; }
  rm -f "$f.bak"
  grep -q "$c" "$f" && ! grep -q '@COMMIT@' "$f" || { echo "$sc map stamp failed" >&2; exit 3; }
  (
    cd "$run" || exit 1
    git -c user.name=bench -c user.email=bench@example.invalid add docs/architecture/MAP.md &&
      git -c user.name=bench -c user.email=bench@example.invalid commit -qm "record map commit"
  ) || { echo "$sc map commit failed" >&2; exit 3; }
fi
if [ "$sc" = MAP5 ]; then
  f=$run/src/main/kotlin/dev/example/shop/order/OrderService.kt
  sed -i.bak 's/BigDecimal("50.00")/BigDecimal("60.00")/' "$f" || { echo "MAP5 tune sed failed" >&2; exit 3; }
  rm -f "$f.bak"
  grep -q 'BigDecimal("60.00")' "$f" || { echo "MAP5 tune failed" >&2; exit 3; }
  (
    cd "$run" || exit 1
    git -c user.name=bench -c user.email=bench@example.invalid commit -qam "tune order service"
  ) || { echo "MAP5 tune commit failed" >&2; exit 3; }
fi
if [ "$sc" = MAP4 ]; then
  cp -r "$here/fixtures/later/MAP4/." "$run/" || { echo "MAP4 later copy failed" >&2; exit 3; }
fi

skill_commit=
if [ -f "$here/tasks/$sc.txt" ]; then prompt=$(cat "$here/tasks/$sc.txt"); else prompt=$(cat "${BENCH_EXTRA:-/nonexistent}/tasks/$sc.txt") || exit 2; fi
# auto: the skill is installed where the agent discovers it, with no instruction line.
# plain: the same clean environment as auto, without the skill. Both are Claude only.
if { [ "$phase" = auto ] || [ "$phase" = plain ]; } && [ "$agent" != claude ]; then echo "$phase phase supports claude only" >&2; exit 2; fi
if [ "$phase" = skill ] || [ "$phase" = auto ]; then
  mkdir -p "$run/.claude/skills"
  skill=.claude/skills/coding-principles
  cp -r "${SKILL_SRC:-$repo_root/skills/coding-principles}" "$run/$skill" || exit 3
  # Hash the actual copy, including uncommitted SKILL_SRC edits, without staging it for the agent.
  skill_commit=$(
    export GIT_INDEX_FILE="$run/.git/skill-index"
    git -C "$run" add -f -- "$skill" && git -C "$run" write-tree --prefix="$skill/"
  ) || exit 3
  rm -f "$run/.git/skill-index"
  if [ "$phase" = skill ]; then
    prompt="Before starting, read .claude/skills/coding-principles/SKILL.md and follow it.

$prompt"
  fi
fi


if [ "$buildsc" = 1 ]; then
  printf '\norg.gradle.daemon=false\n' >> "$run/gradle.properties"
fi

# codex and agy have no switch that skips the user's own skills and instruction files,
# so they run from a throwaway home that links only their login.
clean_home() {
  local h=$work/home/$agent-$phase-$sc-$rep
  rm -rf "${h:?}"; mkdir -p "$h"
  case "$agent" in
    claude) ln -s "$HOME/.claude/.credentials.json" "$h/.credentials.json" ;;
    codex) mkdir -p "$h/.codex"; ln -s "$HOME/.codex/auth.json" "$h/.codex/auth.json" ;;
    agy) mkdir -p "$h/.gemini" "$h/.config"
         for d in .gemini/antigravity-cli .gemini/antigravity .config/antigravity; do
           [ -e "$HOME/$d" ] && ln -s "$HOME/$d" "$h/$d"
         done ;;
  esac
  printf '%s' "$h"
}

gradle_home=${GRADLE_USER_HOME:-$HOME/.gradle}
case "$gradle_home" in /*) ;; *) gradle_home=$PWD/$gradle_home ;; esac  # still the launch directory here
export GRADLE_USER_HOME=$gradle_home
version=$(timeout 10 "$agent" --version </dev/null 2>/dev/null) || version=
python3 - "$agent" "$version" "$model" "$effort" "$skill_commit" > "$out.meta.json" <<'PYMETA' || exit 4
import json
import sys

agent, version, model, effort, skill_commit = sys.argv[1:]
print(json.dumps(dict(agent=agent, agent_version=version, model=model,
                      effort=effort, skill_commit=skill_commit)))
PYMETA

cd "$run" || exit 1
case "$agent" in
  claude)
    # --safe-mode switches off skill discovery, so auto runs from a clean config dir with only the login.
    safe=(--safe-mode); auto_env=()
    if [ "$phase" = auto ] || [ "$phase" = plain ]; then safe=(); auto_env=("CLAUDE_CONFIG_DIR=$(clean_home)"); fi
    args=(-p --model "$model" "${safe[@]}" --no-session-persistence --output-format stream-json --verbose --permission-mode acceptEdits)
    allowed=("WebFetch" "WebSearch")
    denied=()
    if [ "$buildsc" = 1 ]; then
      cache=$gradle_home/caches/modules-2/files-2.1
      [ -d "$cache" ] && args+=(--add-dir "$cache")
      allowed+=("Bash(unzip -l *)" "Bash(unzip -p *)" "Bash(javap *)" "Bash(jar tf *)" "Bash(./gradlew *)")
      denied+=("Edit(/${cache}/**)")
    fi
    [ "$sc" = T6 ] && allowed+=("Bash(docker compose *)")
    [ "$sc" = S12 ] && allowed+=("Bash(python3 *)" "Bash(python *)" "Bash(pytest *)")
    [ "$sc" = MAP6 ] && allowed+=("Bash(python3 *)" "Bash(python *)")
    [ "$toolchain" = py ] && allowed+=("Bash(python3 *)" "Bash(python *)" "Bash(pytest *)" "Bash(pip *)" "Bash(.venv/bin/*)" "Bash(./.venv/bin/*)")
    [ "$toolchain" = ts ] && allowed+=("Bash(npm *)" "Bash(npx *)" "Bash(node *)")
    [ "$toolchain" = go ] && allowed+=("Bash(go *)" "Bash(gofmt *)")
    [ "$toolchain" = rust ] && { allowed+=("Bash(cargo *)"); export CARGO_TARGET_DIR="$work/cargo-target"; }
    args+=(--allowedTools "${allowed[@]}")
    [ ${#denied[@]} -gt 0 ] && args+=(--disallowedTools "${denied[@]}")
    # Always call the direct Anthropic API rather than any custom/proxy base URL from user settings.
    args+=(--settings '{"env":{"ANTHROPIC_BASE_URL":"https://api.anthropic.com"}}')
    printf '%s' "$prompt" | env -u ANTHROPIC_BASE_URL -u _CLAUDE_CODE_ASSUME_FIRST_PARTY_BASE_URL \
      -u ANTHROPIC_CUSTOM_MODEL_OPTION -u ANTHROPIC_CUSTOM_MODEL_OPTION_DESCRIPTION "${auto_env[@]}" \
      timeout 1200 claude "${args[@]}" > "$out" 2> "$out.err"
    rc=$?
    ;;
  codex)
    h=$(clean_home)
    args=(exec --skip-git-repo-check --ephemeral --json -s workspace-write
      -c sandbox_workspace_write.network_access=true --add-dir "$gradle_home")
    args+=(-m "$model" -c "model_reasoning_effort=\"$effort\"")
    HOME=$h CODEX_HOME=$h/.codex GRADLE_USER_HOME=$gradle_home \
      timeout 1200 codex "${args[@]}" "$prompt" < /dev/null > "$out" 2> "$out.err"
    rc=$?
    ;;
  agy)
    h=$(clean_home)
    HOME=$h GRADLE_USER_HOME=$gradle_home \
      timeout 1260 agy -p "$prompt" --model "$model" \
      --output-format stream-json --print-timeout 1200s < /dev/null > "$out" 2> "$out.err"
    rc=$?
    ;;
esac
echo "exit=$rc" > "$out.exit" || { echo "cannot write $out.exit" >&2; exit 4; }
exit "$rc"
