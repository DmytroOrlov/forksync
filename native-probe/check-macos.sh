#!/bin/bash
set -euo pipefail
unset TELEGRAM TELEGRAM_CHAT_ID
umask 077
cd "$(dirname "$0")"
root=$PWD
mkdir -p reports
report=$(mktemp -d "$root/reports/run.XXXXXXXX")
log="$report/check.log"
echo "Log: $log"

fail() { echo "ERROR: $*" >&2; exit 1; }

# GitHub release assets. Recheck the archive on every use, including cache hits.
download() {
    local url=$1 digest=$2 dest="$cache/${1##*/}" part="$tmp/download"
    if [[ ! -f "$dest" ]] || [[ "$(shasum -a 256 "$dest" | awk '{print $1}')" != "$digest" ]]; then
        echo "Downloading ${url##*/}"
        curl --fail --location --proto '=https' --proto-redir '=https' --retry 3 --silent --show-error \
             --output "$part" "$url"
        [[ "$(shasum -a 256 "$part" | awk '{print $1}')" == "$digest" ]] || fail "SHA-256 mismatch for $url"
        mv -f "$part" "$dest"
    fi
    echo "Verified ${url##*/}"
    tar -xzf "$dest" -C "$tmp"
}

main() {
    echo "== Host =="
    uname -sm
    [[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || fail "Use a native Apple Silicon terminal on macOS (no Rosetta)."
    xcrun --find clang || fail "Install Xcode Command Line Tools with xcode-select --install."
    git --version
    git rev-parse --verify HEAD
    python3 --version
    python3 -I -c 'import sqlite3, sys; sys.exit(sys.version_info < (3, 9))' || fail "Python 3.9+ with sqlite3 is needed for the reference check."
    cache="${XDG_CACHE_HOME:-$HOME/Library/Caches}/forksync-native"
    mkdir -p "$cache"
    tmp=$(mktemp -d "$cache/build.XXXXXXXX")
    trap 'rm -rf -- "$tmp"' EXIT
    unset JAVA_TOOL_OPTIONS JDK_JAVA_OPTIONS _JAVA_OPTIONS CLASSPATH GRAALVM_HOME
    echo "== Download and verify toolchains =="
    download https://github.com/graalvm/graalvm-ce-builds/releases/download/graal-25.6.5.1/graalvm-community-jdk-25i6-25.0.5.1_macos-aarch64_bin.tar.gz \
             19ef5175f18fe2a957a5ec4cc3dd263a164e88ae621cf80ee1c715ede72469f0
    download https://github.com/sbt/sbt/releases/download/v2.1.4/sbt-2.1.4.tgz \
             1b767fcb1627d05eb1ede04f2287b182ba053d17f1b4f768e14c8cc0e2d85405
    homes=("$tmp"/*/Contents/Home)
    jars=("$tmp"/*/bin/sbt-launch.jar)
    [[ -x "${homes[0]}/bin/native-image" && -f "${jars[0]}" ]] || fail "Unexpected toolchain layout"
    export JAVA_HOME="${homes[0]}"
    export PATH="$JAVA_HOME/bin:$PATH"
    java -version
    native-image --version
    sbt=(java -Xmx2g -Dsbt.supershell=false -Dsbt.log.noformat=true -Dsbt.server.autostart=false
         -Dsbt.global.base="$cache/sbt-global" -jar "${jars[0]}")
    echo "== JVM, ScalaTest and distage =="
    "${sbt[@]}" 'show sbtVersion' 'show scalaVersion' test stage
    python3 -I -B check.py
    echo "== Build local GraalVM image =="
    image="$root/target/native/forksync-probe"
    rm -f "$image"
    "${sbt[@]}" 'GraalVMNativeImage/packageBin'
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
    python3 -I -B check.py --native
    echo "PASS: ForkSync probe on macOS arm64"
    echo "Binary: $image"
}

# Keep the original exit status of the build or test that failed.
exec > >(tee "$log") 2>&1
main
