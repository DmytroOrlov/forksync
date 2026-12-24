#!/bin/bash
set -euo pipefail
unset TELEGRAM TELEGRAM_CHAT_ID
umask 077
cd "$(dirname "$0")/.."
root=$PWD
mkdir -p native-probe/reports
report=$(mktemp -d "$root/native-probe/reports/run.XXXXXXXX")
log="$report/check.log"
echo "Log: $log"

fail() { echo "ERROR: $*" >&2; exit 1; }

main() {
    echo "== Host =="
    uname -sm
    [[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || fail "Use a native Apple Silicon terminal on macOS (no Rosetta)."
    xcrun --find clang || fail "Install Xcode Command Line Tools with xcode-select --install."
    git --version
    git rev-parse --verify HEAD
    python3 --version
    python3 -I -c 'import sqlite3, sys; sys.exit(sys.version_info < (3, 9))' || fail "Python 3.9+ with sqlite3 is needed for the reference check."
    command -v sbt >/dev/null || fail "sbt is missing from PATH"
    JAVA_HOME=$(java -XshowSettings:properties -version 2>&1 | sed -n 's/^ *java.home = //p')
    [[ -x "$JAVA_HOME/bin/native-image" ]] || fail "The active Java installation has no native-image: $JAVA_HOME"
    export JAVA_HOME
    export PATH="$JAVA_HOME/bin:$PATH"
    java -version
    native-image --version
    echo "== JVM, ScalaTest and distage =="
    sbt -batch 'show sbtVersion' 'show scalaVersion' test stage
    python3 -I -B native-probe/check.py
    echo "== Build local GraalVM image =="
    image="$root/target/native/forksync-probe"
    rm -f "$image"
    sbt -batch 'GraalVMNativeImage/packageBin'
    [[ -x "$image" ]] || fail "No executable at $image"
    file "$image"
    file "$image" | grep -q 'Mach-O 64-bit executable arm64' || fail "Expected Mach-O arm64"
    otool -L "$image" > "$report/libraries.txt"
    cat "$report/libraries.txt"
    if grep -Eq 'lib(jvm|jli)\.dylib' "$report/libraries.txt"; then
        fail "Image links to a JVM library"
    fi
    shasum -a 256 "$image"
    echo "== Python / JVM / Native Image =="
    python3 -I -B native-probe/check.py --native
    echo "PASS: ForkSync probe on macOS arm64"
    echo "Binary: $image"
}

# Keep the original exit status of the build or test that failed.
exec > >(tee "$log") 2>&1
main
