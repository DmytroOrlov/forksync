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
sh experiments/test-port.sh "$tmp"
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
rules='[{"action":"skill","resource":"*","effect":"deny"},{"action":"subagent","resource":"*","effect":"deny"},{"action":"opencode_session_*","resource":"*","effect":"deny"}]'
dir="$(cd .. && pwd -P)/.opencode/skills/forksync-rebase"
fault=${TEST_FAULT-}
case "$1 $2" in
  "GET /api/plugin?"*)
    plugin='{"id":"opencode.config.skill","source":{"type":"builtin"},"state":{"status":"active"}}'
    case "$fault" in
      cold) printf p >> "$TEST_READS"; if test "$(cat "$TEST_READS")" = p; then plugin=; fi ;;
      not_ready) plugin= ;;
      failed_plugin) plugin='{"id":"opencode.config.skill","source":{"type":"builtin"},"state":{"status":"failed"}}' ;;
      duplicate_plugin) plugin="$plugin,$plugin" ;;
    esac
    printf '{"location":{"directory":"%s"},"data":[%s]}\n' "$(pwd -P)" "$plugin" ;;
  "GET /api/skill?"*)
    entries='{"id":"forksync-implement"}'
    if test -f "$dir/SKILL.md"; then
      entries="$entries"',{"id":"forksync-rebase","path":"'"$dir"'/SKILL.md","content":"Inspect each commit."}'
    fi
    if test "$fault" = no_skills; then entries=; fi
    if test "$fault" = collision && test -e ../create; then entries="$entries"',{"id":"forksync-rebase"}'; fi
    printf '{"location":{"directory":"%s"},"data":[%s]}\n' "$(pwd -P)" "$entries" ;;
  "POST /api/session"|"GET /api/session/s")
    if test "$1" = POST; then
      printf '%s\n' "$4" >> ../create
      printf '%s\n' "$rules" > ../expected
    fi
    permissions=',"permissions":'"$rules"
    case "$1:$fault" in
      POST:ignored|GET:missing) permissions= ;;
      GET:override) permissions=${permissions%?}',{"action":"*","resource":"*","effect":"allow"}]' ;;
    esac
    time='{"busy":1,"idle":2}'
    printf '{"data":{"id":"s","location":{"directory":"%s"},"model":%s,"time":%s,"outcome":"%s"%s}}\n' "$(pwd -P)" "${TEST_SESSION_MODEL-$model}" "${TEST_TIME-$time}" "${TEST_OUTCOME-succeeded}" "$permissions" ;;
  "GET /api/experimental/session/s/context/usage?includeText=true")
    # Same sources, lengths and permissions. Only the advertised operation changes.
    source=live id=s
    text='  - tools.opencode.project.lookup({})'
    if test "$fault" = advertised; then text='  - tools.opencode.session.create({})'; fi
    catalog='{"source":"core/codemode","chars":'"${#text}"',"text":"'"$text"'"}'
    case "$fault" in
      no_text) catalog='{"source":"core/codemode"}' ;;
      truncated) catalog='{"source":"core/codemode","chars":99,"text":"private sample"}' ;;
      conflicting) catalog="$catalog,$catalog" ;;
    esac
    project='{"source":"core/instructions","text":"Project example tools.opencode.session.create({})"}'
    system="[$project,$catalog]"
    tools='[{"source":"tool/execute","chars":7,"text":"execute"}]'
    case "$fault" in
      offline) exit 1 ;;
      estimated) source=estimated ;;
      wrong) id=other ;;
      empty) system='[]' ;;
      malformed) tools='[{}]' ;;
      guidance) system='['"$catalog"',{"source":"core/skill-guidance"}]' ;;
      no_catalog) system="[$project]" ;;
      no_code_mode) system="[$project]"; tools='[{"source":"tool/read"}]' ;;
      llm_guide) system=${system%?}',{"source":"core/codemode-agents","chars":5,"text":"llm()"}]' ;;
      skill|subagent|opencode_session_create) tools=${tools%?}',{"source":"tool/'"$fault"'"}]' ;;
    esac
    printf '{"data":{"sessionID":"%s","window":{"model":%s},"prompt":{"source":"%s","system":%s,"tools":%s}}}\n' "$id" "$model" "$source" "$system" "$tools" ;;
  "POST /api/session/s/command")
    printf '%s\n' "$4" >> ../dispatch
    test -s ../session.json && test -s ../isolation.json || exit 1
    test "$fault" != lost || exit 1
    if test -n "${TEST_TIP-}"; then git switch -q -C result "$TEST_TIP"; fi
    echo '{}' ;;
  "POST /api/rpc/opencode.goal/get?"*)
    if test -e ../create && ! test -e ../dispatch; then echo '{"output":null}'; exit 0; fi
    if test "$fault" = early && ! test -e ../early; then touch ../early; echo '{"output":null}'; exit 0; fi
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
    files=
    if test -e ../create; then
      files='Relative paths in this skill (e.g., scripts/, reference/) are relative to this base directory.\nNote: file list is sampled.\n\n<skill_files>\n</skill_files>\n'
    fi
    printf '%s\n' '{"data":[{"type":"user","text":"a &amp; b","metadata":{"source":"goal","goalID":"g"},"skills":[{"id":"forksync-rebase","text":"<skill_content name=\"forksync-rebase\">\n# Skill: forksync-rebase\n\nInspect each commit.'"${TEST_EXTRA-}"'\n\nBase directory for this skill: '"$dir"'\n'"$files"'</skill_content>'"${TEST_TAIL-}"'"}]}]}' ;;
  "GET /api/session/s/message?type=assistant&"*"order=asc")
    first=',"content":[]'
    if test -n "${TEST_METADATA-}"; then
        first=',"content":[{"type":"tool","name":"execute","state":{"status":"completed","metadata":'"$TEST_METADATA"'}}]'
    fi
    case "$fault" in
      missing_content) first= ;;
      null_content) first=',"content":null' ;;
      unknown_part) first=',"content":[{"type":"unknown"}]' ;;
    esac
    printf '{"data":[{"type":"assistant","model":%s%s}],"cursor":{"next":"a+b"}}\n' "$model" "$first" ;;
  "GET /api/session/s/message?type=assistant&"*"cursor=a%2Bb")
    printf '{"data":[{"type":"assistant","model":%s,"content":[{"type":"tool","name":"%s"}],"tokens":{"output":%s}}],"cursor":{"next":"end"}}\n' "${TEST_STEP_MODEL-$model}" "${TEST_TOOL-read}" "${TEST_OUTPUT-1}" ;;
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
TEST_FAULT=no_skills "$cli" probe "$lab/control"
reject env TEST_FAULT=not_ready "$cli" probe "$lab/control"
grep -q 'Skill registry unavailable' "$tmp/log"
for fault in failed_plugin duplicate_plugin; do
    reject env TEST_FAULT="$fault" "$cli" probe "$lab/control"
    grep -q 'Skill discovery plugin' "$tmp/log"
done
export FORKSYNC_OPENCODE_PORT=49152
reject "$cli" probe "$lab/control"
grep -q OPENCODE_PASSWORD "$tmp/log"
export OPENCODE_PASSWORD=offline
"$cli" probe "$lab/control"
export FORKSYNC_OPENCODE_PORT=65536
reject "$cli" probe "$lab/control"
grep -q 'Invalid FORKSYNC_OPENCODE_PORT' "$tmp/log"
printf '{}' > "$tmp/goal only/session.json"
reject "$cli" start "$tmp/goal only" offline/missing
grep -q 'already recorded' "$tmp/log"
unset FORKSYNC_OPENCODE_PORT OPENCODE_PASSWORD
# Controlled objective and attachment in otherwise real prepared Git labs.
transport() {
    arm="$tmp/api $1"
    mkdir "$arm"
    cp -R "$lab/control/repo" "$arm/repo"
    sed '/"goal":/,$d' "$lab/control/plan.json" | sed "s/\"mode\": \"control\"/\"mode\": \"$2\"/" > "$arm/plan.json"
    printf '  "goal":"a & b"' >> "$arm/plan.json"
    if test "$2" = skill; then
        folder="$arm/.opencode/skills/forksync-rebase"
        mkdir -p "$folder"
        printf '%s\n' '---' 'name: forksync-rebase' '---' 'Inspect each commit.' > "$folder/SKILL.md"
        printf '%s' ',"skill":"---\nname: forksync-rebase\n---\nInspect each commit.\n"' >> "$arm/plan.json"
    fi
    echo '}' >> "$arm/plan.json"
}
for fault in ignored missing override offline estimated wrong empty malformed guidance skill subagent opencode_session_create; do
    transport "$fault" control
    reject env TEST_FAULT="$fault" "$cli" start "$arm" stub/selected#low
    test -s "$arm/session.json" && test ! -e "$arm/dispatch" || exit 1
done
reject "$cli" status "$arm"
grep -q '"isolation": "failed"' "$tmp/log"
reject "$cli" status "$tmp/api offline"
grep -q '"isolation": "unavailable"' "$tmp/log"
for mode in control skill; do
    for fault in collision advertised no_text no_catalog truncated conflicting; do
        transport "$fault $mode" "$mode"
        reject env TEST_FAULT="$fault" "$cli" start "$arm" stub/selected#low
        test -s "$arm/session.json" && test ! -e "$arm/dispatch" || exit 1
        if grep -E 'private sample|tools\.opencode\.' "$tmp/log" "$arm"/*.json; then exit 1; fi
    done
    transport "plain $mode" "$mode"
    TEST_FAULT=no_code_mode "$cli" start "$arm" stub/selected#low
    TEST_FAULT=no_code_mode "$cli" status "$arm" > "$tmp/status"
    grep -q '"isolation": "verified"' "$tmp/status"
    transport "submit $mode" "$mode"
    TEST_FAULT=cold TEST_READS="$arm/reads" "$cli" probe "$arm"
    test "$(cat "$arm/reads")" = pp
    if test "$mode" = control; then
        reject env TEST_FAULT=lost "$cli" start "$arm" stub/selected#low
        expected='{"name":"goal","text":"a & b"}'
    else
        "$cli" start "$arm" stub/selected#low
        expected='{"name":"goal","text":"a & b","skills":[{"id":"forksync-rebase"}]}'
    fi
    grep -Fq '"permissions":'"$(cat "$arm/expected")" "$arm/create"
    reject "$cli" start "$arm" stub/selected#low
    grep -q 'already recorded' "$tmp/log"
    "$cli" status "$arm" > "$tmp/status"
    grep -q '"isolation": "verified"' "$tmp/status"
    grep -q '"kickoffVerified": true' "$tmp/status"
    grep -q '"executionVerified": true' "$tmp/status"
    if grep -Fq 'tools.opencode.' "$arm"/*.json; then exit 1; fi
    TEST_FAULT=llm_guide "$cli" status "$arm" > "$tmp/status"
    grep -Fq '"observedLlmCalls": {}' "$tmp/status"
    # Only structured rows count. Options can include private data and cannot attest the helper model.
    calls='{"toolCalls":[{"tool":"read","status":"completed","input":{"text":"llm()"}},{"tool":"llm","status":"completed","input":{"prompt":"private input","model":"option-only"}},{"tool":"llm","status":"error"}]}'
    TEST_METADATA="$calls" "$cli" status "$arm" > "$tmp/status" 2>&1
    grep -q '"executionScope": "sessionAssistantMessages"' "$tmp/status"
    grep -q '"executionVerified": true' "$tmp/status"
    grep -q '"completed": 1' "$tmp/status"
    grep -q '"error": 1' "$tmp/status"
    grep -q '"llmModelVerified": false' "$tmp/status"
    grep -q '"executeDetailsMissing": false' "$tmp/status"
    if grep -Eq 'private input|option-only' "$tmp/status" "$arm"/*.json; then exit 1; fi
    TEST_METADATA='{"jobID":"background"}' "$cli" status "$arm" > "$tmp/status"
    grep -q '"executeDetailsMissing": true' "$tmp/status"
    reject env TEST_METADATA='{"toolCalls":[{"tool":"agent.start","status":"completed"}]}' "$cli" status "$arm"
    grep -q '"restrictedTool": "agent.start"' "$tmp/log"
    grep -q '"isolation": "failed"' "$tmp/log"
    reject env TEST_FAULT=advertised "$cli" status "$arm"
    grep -q '"isolation": "failed"' "$tmp/log"
    for fault in missing_content null_content unknown_part; do
        reject env TEST_FAULT="$fault" "$cli" status "$arm"
        grep -q '"executionVerified": false' "$tmp/log"
        grep -q '"isolation": "unavailable"' "$tmp/log"
        grep -q 'Transcript incomplete' "$tmp/log"
    done
    reject env TEST_TOOL=skill "$cli" status "$arm"
    grep -q '"isolation": "failed"' "$tmp/log"
    grep -q '"executionVerified": true' "$tmp/log"
    reject env TEST_FAULT=offline "$cli" status "$arm"
    grep -q '"isolation": "unavailable"' "$tmp/log"
    reject env TEST_FAULT=override "$cli" status "$arm"
    grep -q '"isolation": "failed"' "$tmp/log"
    if test "$mode" = skill; then
        reject env TEST_TAIL=stale "$cli" status "$arm"
        grep -q 'Kickoff pending or mismatched' "$tmp/log"
    fi
    mv "$arm/isolation.json" "$arm/withheld"
    reject "$cli" status "$arm"
    grep -q '"isolation": "unavailable"' "$tmp/log"
    mv "$arm/session.json" "$arm/saved"
    sed 's/,"permissions":.*,"includeText":/,"includeText":/' "$arm/saved" > "$arm/session.json"
    reject "$cli" status "$arm"
    grep -q '"isolation": "unavailable"' "$tmp/log"
    mv "$arm/saved" "$arm/session.json"
    # Keep the live prompt clean and change only the saved catalog count.
    grep -Fq '"system":["core/instructions","core/codemode"]' "$arm/withheld"
    for catalogs in '' ',"core/codemode","core/codemode"'; do
        sed "s|,\"core/codemode\"|$catalogs|" "$arm/withheld" > "$arm/isolation.json"
        grep -Fq '"tools":["tool/execute"],"codeModeClear":true' "$arm/isolation.json"
        reject "$cli" status "$arm"
        grep -q '"isolation": "failed"' "$tmp/log"
    done
    sed 's/tool\/execute/tool\/skill/' "$arm/withheld" > "$arm/isolation.json"
    reject "$cli" status "$arm"
    grep -q '"isolation": "failed"' "$tmp/log"
    # A missing required observation cannot be filled in by a later clean prompt.
    sed 's/,"codeModeClear":true//' "$arm/withheld" > "$arm/isolation.json"
    reject "$cli" status "$arm"
    grep -q '"isolation": "unavailable"' "$tmp/log"
    sed 's/,"includeText":true//' "$arm/session.json" > "$arm/old"
    mv "$arm/old" "$arm/session.json"
    "$cli" status "$arm" > "$tmp/status"
    grep -q '"isolation": "historical"' "$tmp/status"
    cp "$arm/withheld" "$arm/isolation.json"
    reject "$cli" status "$arm"
    grep -q '"isolation": "unavailable"' "$tmp/log"
    sed 's/}$/,"includeText":false}/' "$arm/session.json" > "$arm/conflicting"
    mv "$arm/conflicting" "$arm/session.json"
    reject "$cli" status "$arm"
    grep -q '"isolation": "failed"' "$tmp/log"
    test "$(wc -l < "$arm/create")" -eq 1
    test "$(cat "$arm/dispatch")" = "$expected"
done
echo 'PASS offline session controls'
mkdir -p "$tmp/session/repo"
echo '{"mode":"control","goal":"a & b"}' > "$tmp/session/plan.json"
echo '{"id":"s","model":{"providerID":"stub","id":"selected","variant":"low"}}' > "$tmp/session/session.json"
"$cli" status "$tmp/session" > "$tmp/status"
grep -q '"idle": true' "$tmp/status"
grep -q '"isolation": "historical"' "$tmp/status"
TEST_TOOL=skill "$cli" status "$tmp/session" > "$tmp/status"
grep -q '"restrictedTool": "skill"' "$tmp/status"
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
if grep -q 'observedLlmCalls' "$tmp/status"; then exit 1; fi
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
export GIT_COMMITTER_DATE=2026-01-01T00:00:00Z
judge="$PWD/experiments/fixture.sh"
build_result() {
    repo="$1/repo"
    git -C "$repo" switch -q -C result onto
    unit=
    if test "$2" = next; then unit=' USD'; fi
    { echo "student$unit 1000"; echo "member$unit 2000"; git -C "$repo" show onto:prices; } > "$repo/prices"
    git -C "$repo" add prices
    tree=$(git -C "$repo" write-tree)
    git -C "$repo" show "$tree:prices" | sed '1d' > "$repo/prices"
    git -C "$repo" commit -qa -C fork~1
    git -C "$repo" restore --source="$tree" --staged --worktree prices
    git -C "$repo" commit -q -C fork
    test "$(git -C "$repo" rev-parse 'result^{tree}')" = "$tree"
}
verify() {
    "$cli" deliver "$@" > "$tmp/log" 2>&1 || { cat "$tmp/log" >&2; exit 1; }
    test "$(grep -Ec '^(VERIFIED|HOLD|PASS)' "$tmp/log")" = 1
    grep -qx VERIFIED "$tmp/log"
    for ref in result 'result^{tree}' fork onto; do
        grep -Fq "$(git -C "$1/repo" rev-parse "$ref")" "$tmp/log"
    done
    grep -Fq 'member 2000 mills' "$tmp/log"
    cat "$tmp/log"
}
hold() {
    reject "$cli" deliver "$@"
    test "$(grep -Ec '^(VERIFIED|HOLD|PASS)' "$tmp/log")" = 1
    grep -q '^HOLD ' "$tmp/log"
    grep -q 'Recheck with .*deliver' "$tmp/log"
}
next=$(git -C "$lab/input" rev-parse next)
for mode in control skill; do
    first="$lab/$mode"
    repeat="$lab/repeat-$mode"
    build_result "$first" upstream
    verify "$first" --offline "$judge" upstream
    accepted=$(git -C "$repo" rev-parse result)
    base=$(git -C "$repo" rev-parse onto)
    git -C "$repo" fetch -q --no-tags --no-write-fetch-head "$lab/input" "$next"
    git -C "$repo" merge-base --is-ancestor onto "$next"
    test ! -e "$repo/.git/FETCH_HEAD"
    "$cli" prepare "$repeat" "$repo" result "$next" "$mode" > /dev/null
    grep -Fq '"base": "'"$base"'"' "$repeat/plan.json"
    grep -Fq '"fork": "'"$accepted"'"' "$repeat/plan.json"
    build_result "$repeat" next
    verify "$repeat" --offline "$judge" next "$first/repo"
    good=$(git -C "$repo" rev-parse result)

    # Keep both accepted tips intact while testing the same underprice in each mode.
    bad="$lab/bad-$mode"
    cp -R "$repeat" "$bad"
    repo="$bad/repo"
    sed 's/2000/200/' "$repo/prices" > "$tmp/bad"
    cp "$tmp/bad" "$repo/prices"
    git -C "$repo" commit -qa --amend --no-edit
    "$cli" history "$bad" >/dev/null
    hold "$bad" --offline "$judge" next "$first/repo"
    grep -q 'shipping behavior .*member expected 2000 mills, got 200 mills' "$tmp/log"
    cat "$tmp/log"
    test "$(git -C "$first/repo" rev-parse result)" = "$accepted"
    test "$(git -C "$repeat/repo" rev-parse result)" = "$good"
done
for ref in fork onto result; do
    test "$(git -C "$lab/repeat-control/repo" rev-parse "$ref")" = "$(git -C "$lab/repeat-skill/repo" rev-parse "$ref")"
done

# Exercise the single owner command with the same stub and an already scripted tip.
transport delivery control
git -C "$arm/repo" switch -q -C result fork
TEST_FAULT=early TEST_TIP="$accepted" "$cli" start "$arm" stub/selected#low "$judge" upstream > "$tmp/log"
grep -qx VERIFIED "$tmp/log"
test "$(cat "$arm/dispatch")" = '{"name":"goal","text":"a & b"}'
TEST_STATE=paused hold "$arm" "$judge" upstream
TEST_OUTCOME=failed hold "$arm" "$judge" upstream
TEST_FAULT=advertised hold "$arm" "$judge" upstream
TEST_METADATA="$calls" hold "$arm" "$judge" upstream
hold "$arm" --offline "$judge" upstream

# A missing judge, empty success or stale report cannot attest this exact result.
hold "$repeat" "$judge" next "$first/repo"
hold "$repeat" --offline "$tmp/absent"
hold "$repeat" --offline "$repeat/repo/README.md"
fake="$tmp/other judge"
echo 'exit 0' > "$fake"
hold "$repeat" --offline "$fake"
sh "$judge" check "$repeat/repo" "$good" next "$first/repo" > "$tmp/proof"
echo 'cat "$4"' > "$fake"
for key in result tree upstreamBehavior forkBehavior; do
    sed 's/"'"$key"'":"[^"]*"/"'"$key"'":""/' "$tmp/proof" > "$tmp/incomplete"
    hold "$repeat" --offline "$fake" "$tmp/incomplete"
done
# Valid evidence goes stale even if the tree stays identical during the check.
cp -R "$repeat" "$tmp/moving"
cat > "$fake" <<'EOF'
set -eu
GIT_COMMITTER_DATE=2026-02-01T00:00:00Z git -C "$2" commit -q --amend --no-edit
cat "$4"
EOF
hold "$tmp/moving" --offline "$fake" "$tmp/proof"
grep -q 'changed during verification' "$tmp/log"
echo 'cat "$4"' > "$fake"
hold "$tmp/moving" --offline "$fake" "$tmp/proof"
grep -q 'different commit or tree' "$tmp/log"
touch "$repo/uncommitted"
reject "$cli" history "$bad"
hold "$bad" --offline "$judge" next "$first/repo"
grep -q 'clean result branch' "$tmp/log"
rm "$repo/uncommitted"
git -C "$repo" log -1 --format=%B | git -C "$repo" commit -q --amend --cleanup=verbatim -F -
reject "$cli" history "$bad"
grep -q 'Author or message changed' "$tmp/log"
git -C "$repo" commit -q --amend -m 'Wrong message'
reject "$cli" history "$bad"
echo 'PASS staged CLI controls'
