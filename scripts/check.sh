#!/usr/bin/env bash
cd -- "$(dirname -- "$0")/../skills/coding-principles" || exit 1
export LC_ALL=C.UTF-8
shopt -s globstar nullglob dotglob
status=0

fail() {
    printf 'FAIL: %s\n' "$1"
    status=1
}

check_turkish_characters() {
    if grep -rnP --exclude=.gitkeep '[çğıöşüÇĞİÖŞÜ]' .; then
        fail "Turkish characters found"
    fi
}

check_turkish_words() {
    if grep -rniP --exclude=.gitkeep "(?<![\w'’])(ve|bir|ile|bu|gibi|olarak|veya|ama|sonra|dosya|harita|yoksa|varsa|icin|degil)(?![\w'’])" .; then
        fail "Turkish words found"
    fi
}

# Local only: names from the repo the skill was trialled on must not leak into it.
check_trial_names() {
    local list=../../trials/forbidden-names.txt
    [[ -f $list ]] || return 0
    if grep -rnE --exclude=.gitkeep -f "$list" .; then
        fail "Trial-repo names found"
    fi
}

check_links() {
    python3 - "$1" <<'PY' || status=1
import re
import sys
from pathlib import Path

source = sys.argv[1]
directory = Path(source).parent
missing = set()
plain = r'(?<![\w./-])(?:references/|patterns/|lang/|\.\./)[^\s`"()\[\]#|]*?\.md(?![\w/-])'
link = (
    r'\[[^\[\]]*\]\(\s*'
    r'(?:<(?P<angle>[^>\n]*)>|(?P<target>(?:[^\s()]|\([^()\s]*\))*))'
    r'(?:\s+"[^"]*")?\s*\)'
)
targets = re.compile(link + '|(?P<plain>' + plain + ')')
scheme = re.compile(r'[A-Za-z][A-Za-z0-9+.-]*:')


def check_prose(lines):
    prose = re.sub(r'(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)', ' ', ''.join(lines), flags=re.S)
    for match in targets.finditer(prose):
        path = match['plain']
        if path is not None:
            if '<' in path or (directory / path).is_file():
                continue
        else:
            path = (match['angle'] or match['target'] or '').partition('#')[0]
            if not path or scheme.match(path) or (directory / path).exists():
                continue
        if directory / path not in missing:
            print(f'FAIL: {source} links to missing file {path}')
            missing.add(directory / path)

lines = []
fence = ''
with open(source, encoding='utf-8', errors='surrogateescape') as stream:
    for line in stream:
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ''
        elif marker and (marker[1].startswith('~') or '`' not in marker[2]):
            check_prose(lines)
            lines.clear()
            fence = marker[1]
        elif not line.strip():
            check_prose(lines)
            lines.clear()
        else:
            lines.append(line)
check_prose(lines)
sys.exit(bool(missing))
PY
}

check_headings() {
    local file headings
    for file in references/patterns/*.md; do
        headings=$(grep -E '^##([[:blank:]]|$)' "$file")
        [[ $headings == $'## Signal\n## When not\n## Cost\n## Example' ]] ||
            fail "$file headings must be Signal, When not, Cost, Example in order"
    done
}

check_fences() {
    [[ $1 == ./references/lang/* ]] && return
    if grep -HnE '^[[:blank:]]*(`{3,}|~{3,})[[:blank:]]*(kotlin|java|go|rust|python|ts|typescript)([[:blank:]]|$)' "$1"; then
        fail "$1 has a kotlin, java, go, rust, python or typescript fence outside references/lang/"
    fi
}

check_skill() {
    local end header description words
    end=$(awk 'NR == 1 && $0 != "---" {exit} NR > 1 && /^---$/ {print NR; exit}' SKILL.md)
    if [[ -z $end ]]; then
        fail "SKILL.md needs delimited frontmatter"
        return
    fi
    header=$(head -n "$((end - 1))" SKILL.md)
    grep -qxF 'name: coding-principles' <<< "$header" || fail "SKILL.md needs name: coding-principles"
    description=$(awk '
        /^description:[[:blank:]]/ {sub(/^description:[[:blank:]]*/, ""); value=$0; reading=1; next}
        reading && /^[[:blank:]]/ {sub(/^[[:blank:]]+/, ""); value=value " " $0; next}
        {reading=0}
        END {sub(/^[>|][-+]?[ ]/, "", value); print value}
    ' <<< "$header")
    if [[ $description == \"*\" || $description == \'*\' ]]; then
        description=${description:1:-1}
    fi
    [[ $description == 'Use when'* && ${#description} -le 1024 ]] ||
        fail "SKILL.md description must start with Use when and be at most 1024 characters"
    words=$(tail -n "+$((end + 1))" SKILL.md | wc -w)
    printf 'SKILL.md body: %d words\n' "$words"
    (( words < 900 )) || fail "SKILL.md body must be under 900 words"
}

check_complete() {
    local file
    for file in SKILL.md references/{understand,map,readability,comments,tests,refactor,patterns,technology,backend}.md \
        references/lang/{kotlin,java,spring-boot,go,go-http,rust,rust-web,python,python-web,typescript,typescript-web}.md \
        references/patterns/{strategy,template-method,factory,builder,adapter,decorator,facade,observer,repository-specification}.md \
        scripts/map-diagram.py; do
        [[ -f $file ]] || fail "Missing $file"
    done
}

# The companion skill must stay a well-formed, language-clean entry point that points at files that exist.
check_companion() {
    local file=../architecture-map/SKILL.md
    [[ -f $file ]] || { fail "Missing $file"; return; }
    head -1 "$file" | grep -qx -- '---' || fail "$file has no frontmatter"
    grep -qx 'name: architecture-map' "$file" || fail "$file name must be architecture-map"
    grep -q '^description: Use when' "$file" || fail "$file description must start with Use when"
    if grep -nP '[çğıöşüÇĞİÖŞÜ]|(?<![\w\x27])(ve|bir|ile|bu|gibi|olarak|veya|ama|sonra|dosya|harita|yoksa|varsa|icin|degil)(?![\w\x27])' "$file"; then
        fail "$file has Turkish text"
    fi
    [[ -f references/map.md && -f scripts/map-diagram.py ]] || fail "$file relies on references/map.md and scripts/map-diagram.py"
}

check_turkish_characters
check_turkish_words
check_trial_names
for file in ./**/*; do
    [[ -f $file && ${file##*/} != .gitkeep ]] || continue
    check_links "$file"
    check_fences "$file"
done
check_headings
[[ -f SKILL.md ]] && check_skill
[[ ${1:-} == --complete ]] && { check_complete; check_companion; }
exit "$status"
