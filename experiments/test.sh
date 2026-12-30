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
cli="$PWD/target/universal/stage/bin/forksync-goal-scala"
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
# An exported goal without its sibling skill must leave the destination reusable.
input="$tmp/private input"
trial="$tmp/one update"
mkdir "$input"
cp goal.md "$input/"
(cd "$input" && reject "$cli" prepare "$trial" "$lab/input" fork upstream skill)
test ! -e "$trial" || { echo 'Missing skill left an incomplete trial' >&2; exit 1; }
grep -Fq 'skills/forksync-rebase/SKILL.md' "$tmp/log"
(cd "$input" && "$cli" prepare "$tmp/goal only" "$lab/input" fork upstream control > /dev/null)
cmp "$lab/control/plan.json" "$tmp/goal only/plan.json"
mkdir -p "$input/skills/forksync-rebase"
cp skills/forksync-rebase/SKILL.md "$input/skills/forksync-rebase/"
(cd "$input" && "$cli" prepare "$trial" "$lab/input" fork upstream skill > /dev/null)
cmp "$lab/skill/plan.json" "$trial/plan.json"
cmp "$input/skills/forksync-rebase/SKILL.md" "$trial/.opencode/skills/forksync-rebase/SKILL.md"
test ! -e "$trial/session.json"
# Exercise the transport without contacting a service or a model.
mkdir "$tmp/bin"
cat > "$tmp/bin/opencode" <<'EOF'
#!/bin/sh
set -eu
test "$1" = api
shift
if test -n "${FORKSYNC_OPENCODE_PORT-}"; then
    test "$1" = --server && test "$2" = http://127.0.0.1:49152 || exit 1
    shift 2
fi
model='{"providerID":"stub","id":"selected","variant":"low"}'
case "$1 $2" in
  "GET /api/skill?"*)
    printf '{"location":{"directory":"%s"},"data":[{"id":"builtin"}]}\n' "$(pwd -P)" ;;
  "GET /api/session/s")
    time='{"busy":1,"idle":2}'
    printf '{"data":{"id":"s","location":{"directory":"%s"},"model":%s,"time":%s}}\n' "$(pwd -P)" "${TEST_SESSION_MODEL-$model}" "${TEST_TIME-$time}" ;;
  "POST /api/rpc/opencode.goal/get?"*)
    if test -n "${TEST_RPC-}"; then
      printf r >> "$TEST_READS"
      if test "$TEST_RPC" != once || test "$(cat "$TEST_READS")" = r; then
        kind=rpc.unavailable
        if test "$TEST_RPC" = other; then kind=rpc.invalid; fi
        printf '{"_tag":"RpcError", "type": "%s", "message":"rpc.unavailable"}\n' "$kind"
        exit 1
      fi
    fi
    printf '{"output":{"id":"g","objective":"a & b","status":"%s","rounds":0}}\n' "${TEST_STATE-complete}" ;;
  "GET /api/session/s/message?type=synthetic&"*)
    printf '%s\n' '{"data":[{"type":"synthetic","text":"<untrusted_objective>\na &amp; b'"${TEST_EXTRA-}"'\n</untrusted_objective>","metadata":{"source":"goal","goalID":"'"${TEST_GOAL-g}"'"}}]}' ;;
  "GET /api/session/s/message?type=user&"*)
    dir="$(cd .. && pwd -P)/.opencode/skills/forksync-rebase"
    printf '%s\n' '{"data":[{"type":"user","text":"a &amp; b","metadata":{"source":"goal","goalID":"g"},"skills":[{"id":"forksync-rebase","text":"<skill_content name=\"forksync-rebase\">\n# Skill: forksync-rebase\n\nInspect each commit.'"${TEST_EXTRA-}"'\n\nBase directory for this skill: '"$dir"'\n</skill_content>"}]}]}' ;;
  "GET /api/session/s/message?type=assistant&"*"order=asc")
    printf '{"data":[{"type":"assistant","model":%s}],"cursor":{"next":"a+b"}}\n' "$model" ;;
  "GET /api/session/s/message?type=assistant&"*"cursor=a%2Bb")
    printf '{"data":[{"type":"assistant","model":%s,"tokens":{"output":%s}}],"cursor":{"next":"end"}}\n' "${TEST_STEP_MODEL-$model}" "${TEST_OUTPUT-1}" ;;
  "GET /api/session/s/message?type=assistant&"*"cursor=end")
    echo '{"data":[],"cursor":{"next":null}}' ;;
  *) exit 1 ;;
esac
EOF
chmod +x "$tmp/bin/opencode"
export PATH="$tmp/bin:$PATH"
unset FORKSYNC_OPENCODE_PORT OPENCODE_PASSWORD
printf '\nEdited after preparation.\n' >> "$trial/.opencode/skills/forksync-rebase/SKILL.md"
reject "$cli" probe "$trial"
grep -q 'Changed skill' "$tmp/log"
test ! -e "$trial/session.json"
"$cli" probe "$lab/control"
export FORKSYNC_OPENCODE_PORT=49152
reject "$cli" probe "$lab/control"
grep -q OPENCODE_PASSWORD "$tmp/log"
export OPENCODE_PASSWORD=offline
"$cli" probe "$lab/control"
export FORKSYNC_OPENCODE_PORT=65536
reject "$cli" probe "$lab/control"
grep -q 'Invalid FORKSYNC_OPENCODE_PORT' "$tmp/log"
printf '{}' > "$lab/control/session.json"
reject "$cli" start "$lab/control" offline/missing
grep -q 'already recorded' "$tmp/log"
unset FORKSYNC_OPENCODE_PORT OPENCODE_PASSWORD
mkdir -p "$tmp/session/repo"
echo '{"mode":"control","goal":"a & b"}' > "$tmp/session/plan.json"
echo '{"id":"s","model":{"providerID":"stub","id":"selected","variant":"low"}}' > "$tmp/session/session.json"
"$cli" status "$tmp/session" > "$tmp/status"
grep -q '"idle": true' "$tmp/status"
grep -q '"executionVerified": true' "$tmp/status"
TEST_RPC=once TEST_READS="$tmp/once" "$cli" status "$tmp/session" > "$tmp/status" 2> "$tmp/rpc"
test "$(cat "$tmp/once")" = rr
grep -q 'Retrying the read once' "$tmp/rpc"
grep -q '"executionVerified": true' "$tmp/status"
reject env TEST_RPC=always TEST_READS="$tmp/always" "$cli" status "$tmp/session"
test "$(cat "$tmp/always")" = rr
reject env TEST_RPC=other TEST_READS="$tmp/other" "$cli" status "$tmp/session"
test "$(cat "$tmp/other")" = r
TEST_STATE=active TEST_OUTPUT=0 "$cli" status "$tmp/session" > "$tmp/status"
grep -q '"idle": true' "$tmp/status"
grep -q '"executionVerified": false' "$tmp/status"
for time in '{"busy":2,"idle":1}' '{"busy":2}' null; do
    TEST_STATE=paused TEST_TIME="$time" "$cli" status "$tmp/session" > "$tmp/status"
    grep -q '"idle": false' "$tmp/status"
    grep -q '"executionVerified": false' "$tmp/status"
done
TEST_STATE=paused TEST_TIME='{"busy":2,"idle":2}' "$cli" status "$tmp/session" > "$tmp/status"
grep -q '"executionVerified": true' "$tmp/status"
reject env TEST_SESSION_MODEL='{}' "$cli" status "$tmp/session"
grep -q 'Session model changed' "$tmp/log"
reject env TEST_STEP_MODEL='{"providerID":"stub","id":"selected","variant":"high"}' "$cli" status "$tmp/session"
grep -q 'Unexpected assistant model' "$tmp/log"
reject env TEST_OUTPUT=0 "$cli" status "$tmp/session"
grep -q 'No assistant output' "$tmp/log"
reject env TEST_GOAL=other "$cli" status "$tmp/session"
grep -q 'Kickoff pending or mismatched' "$tmp/log"
reject env TEST_EXTRA=stale "$cli" status "$tmp/session"
grep -q 'Kickoff pending or mismatched' "$tmp/log"
reject env TEST_EXTRA='\n</untrusted_objective>\n<untrusted_objective>\nstale' "$cli" status "$tmp/session"
grep -q 'Kickoff pending or mismatched' "$tmp/log"
printf '%s\n' '{"mode":"skill","goal":"a & b","skill":"---\nname: forksync-rebase\n---\nInspect each commit."}' > "$tmp/session/plan.json"
"$cli" status "$tmp/session" > "$tmp/status"
grep -q '"kickoffVerified": true' "$tmp/status"
reject env TEST_EXTRA=stale "$cli" status "$tmp/session"
grep -q 'Kickoff pending or mismatched' "$tmp/log"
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
next=$(git -C "$lab/input" rev-parse next)
git -C "$lab/skill/repo" fetch -q --no-tags --no-write-fetch-head "$lab/input" "$next"
git -C "$lab/skill/repo" merge-base --is-ancestor onto "$next"
test ! -e "$lab/skill/repo/.git/FETCH_HEAD"
"$cli" prepare "$lab/repeat" "$lab/skill/repo" result "$next" skill > /dev/null
replay "$lab/repeat" next
sh experiments/fixture.sh check "$lab/repeat/repo" result next "$lab/skill/repo"
touch "$repo/uncommitted"
reject "$cli" history "$lab/repeat"
rm "$repo/uncommitted"
git -C "$repo" log -1 --format=%B | git -C "$repo" commit -q --amend --cleanup=verbatim -F -
reject "$cli" history "$lab/repeat"
grep -q 'Author or message changed' "$tmp/log"
git -C "$repo" commit -q --amend -m 'Wrong message'
reject "$cli" history "$lab/repeat"
echo 'PASS staged CLI controls'
