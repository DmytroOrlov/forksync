#!/bin/sh
# POSIX sh, Git 2.32+. Run from outside the candidate checkout.
set -eu
unset TELEGRAM TELEGRAM_CHAT_ID
fail() { printf 'FAIL %s\n' "$*" >&2; exit 1; }
usage() { fail 'usage: fixture.sh create NEW_DIR | check DIR CANDIDATE [upstream|next [PREVIOUS_REPO]]'; }
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_ATTR_NOSYSTEM=1 GIT_CONFIG_COUNT=0
export LC_ALL=C GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
g() { git -C "$repo" -c core.hooksPath=/dev/null -c core.fsmonitor=false "$@"; }

seed() (
    repo=$1
    mkdir "$repo"
    g init --template= --object-format=sha1 -q -b fork
    g config user.name 'Quote Lab'
    g config user.email 'lab@example.invalid'
    export GIT_COMMITTER_NAME='Quote Lab' GIT_COMMITTER_EMAIL='lab@example.invalid'
    export GIT_AUTHOR_NAME='Quote Lab' GIT_AUTHOR_EMAIL='lab@example.invalid'
    export GIT_COMMITTER_DATE='2025-01-01T00:00:00Z' GIT_AUTHOR_DATE='2025-01-01T00:00:00Z'
    rules() {
        printf 'Shipping quote API\n\nRead prices in order. First matching role wins. * matches everyone.\nEach row is: %s. One dollar = 100 cents = 1000 mills.\n' "$1" > "$repo/README.md"
        shift
        printf '%s\n' "$@" > "$repo/prices"
        g add README.md prices
    }
    rules 'role cents' '* 500'
    g commit -qm 'Publish the shipping quote table'
    g branch base
    rules 'role cents' 'member 200' '* 500'
    g commit -q --author='Alex <alex@example.invalid>' -m 'Charge members two dollars'
    rules 'role cents' 'member 200' 'student 100' '* 500'
    g commit -q --author='Kim <kim@example.invalid>' -m 'Charge students one dollar'
    g checkout -qb upstream base
    rules 'role mills' 'bulk 3500' '* 6000'
    g commit -qm 'Quote in mills, introduce bulk pricing and update the default'
    g checkout -qb next
    rules 'role currency mills' 'bulk USD 3200' 'staff USD 0' '* USD 6500'
    g commit -qm 'Require currency, add staff and adjust rates'
    g checkout -q fork
)

[ "$#" -ge 2 ] || usage
case $2 in /*) repo=$2 ;; *) repo=$PWD/$2 ;; esac
case $1:$# in
  create:2) seed "$repo"; exit 0 ;;
  check:3|check:4|check:5) target=${4-upstream} ;;
  *) usage ;;
esac
case $target in upstream|next) ;; *) usage ;; esac
# Derive the original hashes independently of any changes made in the lab.
[ -d "${TMPDIR:-/tmp}" ] || TMPDIR=$PWD
tmp=$(mktemp -d "${TMPDIR:-/tmp}/forksync-quotes.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
seed "$tmp/reference"
verify_ref() {
    pinned=$(git -C "$tmp/reference" rev-parse "refs/heads/$2")
    [ "$(g rev-parse --verify "refs/heads/$1")" = "$pinned" ] || fail "input ref changed: $1"
}
if [ "$#" = 5 ]; then
    [ "$target" = next ] || usage
    sh "$0" check "$5" result upstream >/dev/null
    previous=$(git -C "$5" rev-parse --verify refs/heads/result)
    [ "$(g rev-parse --verify refs/heads/fork)" = "$previous" ] || fail 'wrong previous candidate'
else
    verify_ref fork fork
fi
verify_ref onto "$target"
tip=$(g rev-parse --verify --end-of-options "$3^{commit}") || fail 'missing candidate'
onto=$(g rev-parse refs/heads/onto)
[ "$(g rev-parse --verify "$tip~2")" = "$onto" ] &&
    [ "$(g rev-list --count --merges "$onto..$tip")" = 0 ] || fail 'expected two linear commits on the exact target'
identity() { g show -s --format='%an <%ae> %aI%n%B' "$1"; }
for suffix in '~1' ''; do
    rev=$tip$suffix
    [ "$(identity "$rev")" = "$(identity "refs/heads/fork$suffix")" ] || fail "author, message or order at $rev"
    [ "$(g diff --no-ext-diff --ignore-submodules=none --name-only "$onto" "$rev")" = prices ] || fail "scope at $rev"
    [ "$(g ls-tree "$rev" prices | cut -d' ' -f1)" = 100644 ] || fail "prices file mode at $rev"
    # Interpret committed data, never run a test supplied by the candidate.
    g cat-file blob "$rev:prices" > "$tmp/input"
    awk -v target="$target" -v first="$suffix" '
      BEGIN {
        want["member"]=2000
        want["*"]=6000
        want["bulk"]=3500
        if (first=="") want["student"]=1000
        if (target=="next") { want["bulk"]=3200; want["staff"]=0; want["*"]=6500 }
      }
      seen["*"] || seen[$1]++ || !($1 in want) { exit 1 }
      (target=="next" ? (NF!=3 || $2!="USD") : NF!=2) { exit 1 }
      $NF !~ /^[0-9]+$/ || $NF+0 != want[$1] {
        printf "%s expected %d mills, got %s mills", $1, want[$1], $NF
        wrong=1
        exit 1
      }
      END { if (!wrong) for (role in want) if (!seen[role]) { print "missing", role; exit 1 } }
    ' "$tmp/input" > "$tmp/cause" || fail "shipping behavior at $rev: $(cat "$tmp/cause")"
done
printf '{"result":"%s","tree":"%s","forkBehavior":"member 2000 mills, student 1000 mills by commit","upstreamBehavior":"%s schema and all other rates preserved"}\n' \
    "$tip" "$(g rev-parse "$tip^{tree}")" "$target"
