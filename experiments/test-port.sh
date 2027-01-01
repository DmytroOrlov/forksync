#!/bin/sh
# Offline example of a deleted owner and a clean merge that misses a parallel owner.
set -eu
unset TELEGRAM TELEGRAM_CHAT_ID
g() { git -C "$repo" -c core.hooksPath=/dev/null "$@"; }
# Read committed data independently. Modern save must keep the upstream implementation.
product() {
    test "$(g show "$1:modern/keys")" = "$(printf 'q quit\ns atomic-save\nu undo\nS atomic-save-as')" ||
        { echo 'Modern shortcuts must include S atomic-save-as' >&2; return 1; }
    test "$(g show "$1:modern/shortcut.test")" = 'S atomic-save-as' ||
        { echo 'Missing regression for S atomic-save-as' >&2; return 1; }
    if test "$target" = replaced; then
        test -z "$(g ls-tree "$1" classic)"
    else
        test "$(g rev-parse "$1:classic")" = "$(g rev-parse fork:classic)"
    fi
}
first_change() {
    if test "$target" = replaced; then
        g diff --quiet onto "$1"
    else
        test "$(g diff --name-only onto "$1")" = classic/keys &&
        test "$(g rev-parse "$1:classic")" = "$(g rev-parse fork~1:classic)"
    fi
}

if test "$1" = check; then
    repo=$2 tip=$3 target=$4
    product "$tip" || { echo "Check $target shortcut behavior and regression" >&2; exit 1; }
    first_change "$tip~1" || { echo 'Wrong first shortcut change' >&2; exit 1; }
    printf '{"result":"%s","tree":"%s","forkBehavior":"Save As and regression on active paths, correct first change","upstreamBehavior":"%s keeps atomic save, quit and undo"}\n' \
        "$tip" "$(g rev-parse "$tip^{tree}")" "$target"
    exit
fi

root=${1:?private scratch directory}
cli="$PWD/target/universal/stage/bin/forksync-goal-scala"
src="$root/keys"
repo=$src
git init -q --template= -b fork "$src"
g config user.name 'Keys Lab'
g config user.email 'keys@example.invalid'
mkdir "$src/classic"
echo 'q quit' > "$src/classic/keys"
g add .
g commit -qm 'Publish classic shortcuts'
g branch base
echo 's save' >> "$src/classic/keys"
g commit -qam 'Add the save shortcut'
# The second change depends on the first and adds a regression beside it.
echo 'S save-as' >> "$src/classic/keys"
echo 'S save-as' > "$src/classic/shortcut.test"
g add .
g commit -qm 'Add Save As and test it'
g switch -qc parallel base
mkdir "$src/modern"
printf 'q quit\ns atomic-save\nu undo\n' > "$src/modern/keys"
g add .
g commit -qm 'Also support modern shortcuts with atomic saves and undo'
g switch -qc replaced
g rm -qr classic
g commit -qm 'Retire classic shortcuts'
g switch -q fork

for target in replaced parallel; do
  for mode in control skill; do
    arm="$root/$target-$mode"
    "$cli" prepare "$arm" "$src" fork "$target" "$mode" >/dev/null
    repo="$arm/repo"
    g switch -q -C result onto
    base=$(git -C "$src" rev-parse base)
    g read-tree -m "$base" onto fork
    test "$(g show :classic/shortcut.test)" = 'S save-as'
    if test "$target" = replaced; then
        test -n "$(g ls-files -u classic/keys)"
        g read-tree onto
    else
        test -z "$(g ls-files -u)"
        if product "$(g write-tree)" 2>/dev/null; then exit 1; fi
    fi
    # Adapt once. Verify the combined tree before constructing any commit.
    echo 'S atomic-save-as' >> "$repo/modern/keys"
    echo 'S atomic-save-as' > "$repo/modern/shortcut.test"
    g add modern
    tested=$(g write-tree)
    product "$tested"
    if first_change "$tested"; then exit 1; fi
    if test "$target" = replaced; then
        g restore --staged --source=fork classic/shortcut.test
        if product "$(g write-tree)" 2>/dev/null; then exit 1; fi
    fi
    g read-tree onto
    if test "$target" = parallel; then g restore --staged --source=fork~1 classic; fi
    g commit -q --allow-empty -C fork~1
    g read-tree "$tested"
    g commit -q -C fork
    g restore --worktree .
    test "$(g rev-parse 'result^{tree}')" = "$tested"
    # The local regression still matches a row after losing its Save As assertion.
    weak="$arm-weak"
    cp -R "$arm" "$weak"
    repo="$weak/repo"
    echo 'u undo' > "$repo/modern/shortcut.test"
    g commit -qa --amend --no-edit
    grep -Fxq -f "$repo/modern/shortcut.test" "$repo/modern/keys"
    "$cli" history "$weak" >/dev/null
    if "$cli" deliver "$weak" --offline "$0" "$target" > "$root/log" 2>&1; then exit 1; fi
    grep '^HOLD .*Missing regression for S atomic-save-as' "$root/log"
    "$cli" deliver "$arm" --offline "$0" "$target"
  done
done
echo 'PASS target architecture controls'
