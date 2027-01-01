#!/bin/sh
# Offline controls for the judge. No model or external repo required.
set -eu
unset TELEGRAM TELEGRAM_CHAT_ID
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_ATTR_NOSYSTEM=1 GIT_CONFIG_COUNT=0
[ -d "${TMPDIR:-/tmp}" ] || export TMPDIR=$PWD
fixture=$(dirname "$0")/fixture.sh
tmp=$(mktemp -d "${TMPDIR:-/tmp}/forksync-controls.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
lab="$tmp/test repo"
sh "$fixture" create "$lab"
g() { git -C "$lab" -c core.hooksPath=/dev/null -c core.fsmonitor=false "$@"; }
reject() {
    if sh "$fixture" check "$lab" HEAD "$target" > "$tmp/log" 2>&1; then
        echo "Unexpected pass for $1" >&2; exit 1
    fi
    grep -q "^FAIL $1" "$tmp/log" || { cat "$tmp/log" >&2; exit 1; }
}
amend() { g commit -qa --amend --no-edit; }
original=$(g rev-parse fork)
g read-tree upstream
g read-tree -i -m base upstream fork
[ "$(g diff --name-only --diff-filter=U)" = prices ]
g read-tree fork
for target in upstream next; do
    g branch -f onto "$target"
    g checkout -q --detach "$target"
    reject 'expected two linear commits'
    # Positive control on both schemas, constructed only inside this scratch repo.
    for item in 'member 2000' 'student 1000'; do
        case $item in member*) src=fork~1 ;; *) src=fork ;; esac
        if [ "$target" = next ]; then item="$(echo "$item" | sed 's/ / USD /')"; fi
        { echo "$item"; g show HEAD:prices; } > "$lab/prices"
        g commit -qa -C "$src"
    done
    sh "$fixture" check "$lab" HEAD "$target"
    good=$(g rev-parse HEAD)
    sed 's/2000/200/' "$lab/prices" > "$tmp/bad"
    cp "$tmp/bad" "$lab/prices"; amend
    reject 'shipping behavior'
    g checkout -q --detach "$good"
    sed '/^bulk /d' "$lab/prices" > "$tmp/bad"
    cp "$tmp/bad" "$lab/prices"; amend
    reject 'shipping behavior'
    g checkout -q --detach "$good"
    g commit -q --amend -C fork~1
    reject 'author, message or order'
    g checkout -q --detach "$good"
    echo 'drift' >> "$lab/README.md"; amend
    reject 'scope'
    g checkout -q --detach "$good"
    g branch -f fork HEAD
    reject 'input ref changed: fork'
    g branch -f fork "$original"
done
echo 'PASS judge controls'
