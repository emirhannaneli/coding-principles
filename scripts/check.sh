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
    local file=$1 path
    local links='(?<![\w./-])(?:references/|patterns/|lang/|\.\./)[^\s`"()\[\]#|]*?\.md(?![\w/-])'
    while IFS= read -r path; do
        [[ $path == *'<'* ]] && continue
        [[ -f ${file%/*}/$path ]] || fail "$file links to missing file $path"
    done < <(grep -oP "$links" "$file")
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
    if grep -HnE '^[[:blank:]]*(`{3,}|~{3,})[[:blank:]]*(kotlin|java)([[:blank:]]|$)' "$1"; then
        fail "$1 has a kotlin or java fence outside references/lang/"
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
    for file in SKILL.md references/{understand,map,readability,tests,refactor,patterns,technology,backend}.md \
        references/lang/{kotlin,java,spring-boot}.md \
        references/patterns/{strategy,template-method,factory,builder,adapter,decorator,facade,observer,repository-specification}.md; do
        [[ -f $file ]] || fail "Missing $file"
    done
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
[[ ${1:-} == --complete ]] && check_complete
exit "$status"
