# ForkSync native probe

Run `./check-macos.sh` from the repository root with sbt and GraalVM's
`native-image` on PATH. It builds `target/native/forksync-probe` and runs
`self-check --json`. To repeat the check without rebuilding, run
`./target/native/forksync-probe self-check --json`.

This is a one-shot Cats Effect application. distage wires the command, Git
reader and SQLite reader for one invocation. It starts no services.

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
