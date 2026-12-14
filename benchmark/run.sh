#!/usr/bin/env bash
# Usage: benchmark/run.sh <phase> <scenario> <rep>   (phase = baseline | skill)
# Prompt text is read from benchmark/tasks/<scenario>.txt; the agent only sees that text
# (skill phase: preceded by one instruction line to read the copied skill).
set -u

phase=${1:?phase (baseline|skill)}
sc=${2:?scenario}
rep=${3:?rep}
# rep becomes part of a path that is deleted below: letters, digits, dot, dash, underscore only.
[[ "$rep" =~ ^[A-Za-z0-9_][A-Za-z0-9._-]*$ && "$rep" != *..* ]] || { echo "bad rep: $rep" >&2; exit 2; }

case "$phase" in
  baseline|skill) ;;
  *) echo "bad phase: $phase (expected baseline or skill)" >&2; exit 2 ;;
esac

here=$(cd "$(dirname "$0")" && pwd)
repo_root=$(cd "$here/.." && pwd)

case "$sc" in
  S7|S8|S9|S10|S11|T1|T2|T3|T4|T5|T6|T7|B1|B2|B3|B4|B5|B6|B7|SEC1|SEC2)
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

run=$work/$phase/$sc-$rep
rm -rf "${run:?}"
mkdir -p "$run"
cp -r "$src/." "$run/"

case "$sc" in
  T6|T7|B1|B2|B3|B4|B5|B6|B7|SEC1|SEC2)
    cp -r "$here/fixtures/plants/$sc/." "$run/"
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

prompt=$(cat "$here/tasks/$sc.txt")
if [ "$phase" = skill ]; then
  mkdir -p "$run/.claude/skills"
  cp -r "${SKILL_SRC:-$repo_root/skills/coding-principles}" "$run/.claude/skills/coding-principles"
  prompt="Before starting, read .claude/skills/coding-principles/SKILL.md and follow it.

$prompt"
fi

mkdir -p "$work/results/$phase"
out=$work/results/$phase/$sc-$rep.jsonl

args=(-p --model sonnet --safe-mode --no-session-persistence --output-format stream-json --verbose --permission-mode acceptEdits)
allowed=("WebFetch" "WebSearch")
denied=()

if [ "$buildsc" = 1 ]; then
  cache=$HOME/.gradle/caches/modules-2/files-2.1
  if [ -d "$cache" ]; then
    args+=(--add-dir "$cache")
  fi
  allowed+=("Bash(unzip -l *)" "Bash(unzip -p *)" "Bash(javap *)" "Bash(jar tf *)")
  allowed+=("Bash(./gradlew *)")
  printf '\norg.gradle.daemon=false\n' >> "$run/gradle.properties"
  denied+=("Edit(/${cache}/**)")
fi

if [ "$sc" = T6 ]; then
  allowed+=("Bash(docker compose *)")
fi
if [ "$sc" = S12 ]; then
  allowed+=("Bash(python3 *)" "Bash(python *)" "Bash(pytest *)")
fi

[ ${#allowed[@]} -gt 0 ] && args+=(--allowedTools "${allowed[@]}")
[ ${#denied[@]} -gt 0 ] && args+=(--disallowedTools "${denied[@]}")

# Always call the direct Anthropic API rather than any custom/proxy base URL from user settings.
direct=(env -u ANTHROPIC_BASE_URL -u _CLAUDE_CODE_ASSUME_FIRST_PARTY_BASE_URL -u ANTHROPIC_CUSTOM_MODEL_OPTION -u ANTHROPIC_CUSTOM_MODEL_OPTION_DESCRIPTION)
args+=(--settings '{"env":{"ANTHROPIC_BASE_URL":"https://api.anthropic.com"}}')

cd "$run" || exit 1
printf '%s' "$prompt" | "${direct[@]}" timeout 1200 claude "${args[@]}" > "$out" 2> "$out.err"
rc=$?
echo "exit=$rc" > "$out.exit" || { echo "cannot write $out.exit" >&2; exit 4; }
exit "$rc"
