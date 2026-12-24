# ForkSync native probe

Run `./check-macos.sh` from the repository root with sbt and GraalVM's
`native-image` on PATH. It builds `target/native/forksync-probe` and runs
`self-check --json`. To repeat the check without rebuilding, run
`./target/native/forksync-probe self-check --json`.

This is a one-shot ZIO application. The command and adapters follow the
[bifunctor-tagless example](https://github.com/7mind/distage-example/tree/9ffb0066281c9b9233bb38966c5880c52e4dccf1/bifunctor-tagless).
`ForkSync[F[+_, +_]]` uses Izumi BIO to keep errors and results separate.
The distage module is generic in `F`. `Main` selects `zio.IO`, encodes the
results with zio-json and exits. It starts no services.

The [status command](../src/main/scala/forksync/probe/ForkSync.scala) returns
`F[GitError | SnapshotError, Status]`. A missing journal succeeds with
`batch = None`. A WAL file produces `SnapshotError.Sidecar("state.db-wal")`.
Only `self-check` adds `CheckError` to the union.

The check reads Git HEAD and writes a pending prompt to a temporary SQLite
database. It closes the writer before reopening the snapshot through the
status reader. It then uses `/usr/bin/script` to run a fixed shell in a PTY,
waits for readiness and sends Ctrl+C through the terminal. The shell's SIGINT
handler must acknowledge the signal and exit with code 42. The CLI verifies
the shell has exited, removes the temporary files and returns 0 on success.
The JSON reports `"runtime":"native"` for the GraalVM binary.

The check never opens the checkout's journal or runs OpenCode. It tests
interrupt delivery inside the PTY. It does not test interrupting the parent CLI.

To inspect an offline checkout, run
`./target/native/forksync-probe directed status --json`. This reports HEAD
and a read-only subset of the latest batch. Neither command can apply updates.
