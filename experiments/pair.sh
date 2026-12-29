#!/bin/sh
# Prepare only. No provider, session or model call.
set -eu
unset TELEGRAM TELEGRAM_CHAT_ID
[ "$#" = 1 ] || { echo 'usage: sh experiments/pair.sh NEW_DIR' >&2; exit 2; }
cli=./target/universal/stage/bin/forksync-goal-scala
test -x "$cli" || { echo 'Run sbt stage from the project root first' >&2; exit 1; }
mkdir "$1"
root=$(cd "$1" && pwd -P)
sh experiments/fixture.sh create "$root/input"
for mode in control skill; do
    "$cli" prepare "$root/$mode" "$root/input" fork upstream "$mode" > "$root/$mode.txt"
done
sed '1d' "$root/control.txt" > "$root/goal.txt"
sed '1d' "$root/skill.txt" | cmp "$root/goal.txt" -
printf 'Prepared %s/control and %s/skill\n' "$root" "$root"
cat "$root/skill.txt"
