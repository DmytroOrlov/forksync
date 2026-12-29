#!/bin/sh
# Exercise the shipped CLI and real Git without contacting OpenCode.
set -eu
unset TELEGRAM TELEGRAM_CHAT_ID
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_COUNT=0
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
[ -d "${TMPDIR:-/tmp}" ] || export TMPDIR=$PWD
tmp=$(mktemp -d "${TMPDIR:-/tmp}/forksync-cli.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
cli=./target/universal/stage/bin/forksync-goal-scala
sh experiments/test-fixture.sh
lab="$tmp/arm pair"
sh experiments/pair.sh "$lab" >/dev/null
test ! -e "$lab/control/.opencode"
cmp skills/forksync-rebase/SKILL.md "$lab/skill/.opencode/skills/forksync-rebase/SKILL.md"
test -z "$(git -C "$lab/input" status --porcelain)"
test "$(git -C "$lab/input" symbolic-ref --short HEAD)" = fork
test -z "$(git -C "$lab/skill/repo" remote)"
reject() {
    if "$@" > "$tmp/log" 2>&1; then echo "Unexpected success: $*" >&2; exit 1; fi
}
reject "$cli" prepare "$lab/skill" "$lab/input" fork upstream skill
reject "$cli" prepare "$lab/input/nested" "$lab/input" fork upstream skill
reject "$cli" history "$lab/skill"
printf '{}' > "$lab/control/session.json"
reject "$cli" start "$lab/control" offline/missing
grep -q 'already recorded' "$tmp/log"
# Known solutions in this offline test only. The experiment sees neither this file nor the judge.
replay() {
    repo="$1/repo"
    git -C "$repo" switch -q -C result onto
    for row in 'member 2000' 'student 1000'; do
        case $row in member*) old=fork~1 ;; *) old=fork ;; esac
        if [ "$2" = next ]; then row=$(echo "$row" | sed 's/ / USD /'); fi
        { echo "$row"; git -C "$repo" show HEAD:prices; } > "$repo/prices"
        git -C "$repo" commit -qa -C "$old"
    done
    "$cli" history "$1"
}
replay "$lab/skill" upstream
sh experiments/fixture.sh check "$lab/skill/repo" result upstream
git -C "$lab/skill/repo" fetch -q --no-tags "$lab/input" refs/heads/next:refs/heads/next
"$cli" prepare "$lab/repeat" "$lab/skill/repo" result next skill > /dev/null
replay "$lab/repeat" next
sh experiments/fixture.sh check "$lab/repeat/repo" result next "$lab/skill/repo"
touch "$repo/uncommitted"
reject "$cli" history "$lab/repeat"
rm "$repo/uncommitted"
git -C "$repo" commit -q --amend -m 'Wrong message'
reject "$cli" history "$lab/repeat"
echo 'PASS staged CLI controls'
