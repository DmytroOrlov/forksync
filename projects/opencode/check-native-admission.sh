#!/usr/bin/env bash
unset TELEGRAM TELEGRAM_CHAT_ID
set -euo pipefail

# Run in packages/desktop in the clean full-profile checkout. No shared
# target tree. Link immediately after building this exact feature set.
cargo build --locked --offline -j 2 -p opencode-kit -p opencode-servers -p rune-core
paths=()
for dir in target/debug/build/*/*/out; do
  if [[ -d "$dir" ]]; then paths+=("-Ldependency=$dir"); fi
done
rustc --edition 2024 "${paths[@]}" ../cli/test/fixture/tls-ca-mode/native-admission.rs \
  -L dependency=target/debug/deps --extern opencode_kit=target/debug/libopencode_kit.rlib \
  --extern opencode_servers=target/debug/libopencode_servers.rlib --extern rune=target/debug/librune_core.rlib \
  -o target/debug/native-admission
exec target/debug/native-admission
