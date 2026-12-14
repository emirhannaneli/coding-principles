#!/usr/bin/env bash
# Self-test for scripts/check.sh: mutate a copy of the skill and expect the right FAIL line.
repo=$(cd -- "$(dirname -- "$0")/.." && pwd)
work=$(mktemp -d) || { echo "mktemp failed" >&2; exit 1; }
[[ -n $work && -d $work ]] || { echo "mktemp failed" >&2; exit 1; }
trap 'rm -rf -- "$work"' EXIT
bad=0

fresh() {
    rm -rf "$work/scripts" "$work/skills"
    cp -r "$repo/scripts" "$repo/skills" "$work/"
    skill=$work/skills/coding-principles
}

# expect <name> <expected FAIL lines, or empty for a clean pass> [check.sh args]
# Passes only if the exit code matches and the FAIL lines are exactly the expected ones.
expect() {
    local name=$1 want=$2 out code fails
    shift 2
    out=$(bash "$work/scripts/check.sh" "$@" 2>&1)
    code=$?
    fails=$(grep '^FAIL: ' <<< "$out")
    if [[ -z $want && $code -eq 0 && -z $fails ]] ||
        [[ -n $want && $code -eq 1 && $fails == "$want" ]]; then
        printf 'ok   %s\n' "$name"
    else
        printf 'BAD  %s (exit %d, FAIL lines: %s)\n' "$name" "$code" "${fails:-none}"
        bad=$((bad + 1))
    fi
}

fresh
expect "untouched copy passes" "" --complete

fresh
printf 'ç\n' >> "$skill/references/map.md"
expect "Turkish character fails" "FAIL: Turkish characters found" --complete

fresh
sed -i '/^## Cost$/d' "$skill/references/patterns/strategy.md"
expect "pattern without Cost heading fails" "FAIL: references/patterns/strategy.md headings must be Signal, When not, Cost, Example in order" --complete

fresh
printf '\nSee [x](references/nope.md)\n' >> "$skill/SKILL.md"
expect "link to missing file fails" "FAIL: ./SKILL.md links to missing file references/nope.md" --complete

fresh
# shellcheck disable=SC2016  # literal Markdown fence, no expansion wanted
printf '\n```kotlin\nval x = 1\n```\n' >> "$skill/references/readability.md"
expect "kotlin fence outside lang fails" "FAIL: ./references/readability.md has a kotlin or java fence outside references/lang/" --complete

fresh
sed -i 's/^description: Use when/description: Helps when/' "$skill/SKILL.md"
expect "description not starting with Use when fails" "FAIL: SKILL.md description must start with Use when and be at most 1024 characters" --complete

fresh
rm "$skill/references/lang/java.md"
link='FAIL: ./SKILL.md links to missing file references/lang/java.md'
expect "deleted java.md fails under --complete" "$link"$'\n'"$link"$'\nFAIL: Missing references/lang/java.md' --complete

if (( bad )); then
    printf '%d case(s) wrong\n' "$bad"
    exit 1
fi
printf 'all cases ok\n'
