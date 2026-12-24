# ForkSync native probe for Apple Silicon

From the repository root, run `./native-probe/check-macos.sh` in a native arm64 terminal. The test needs Xcode Command Line Tools, Git, Python 3.9+ with sqlite3 for the reference reader, and network access to GitHub Releases and Maven Central. Use `xcode-select --install` if the command line tools are missing.

The script verifies the release archives against pinned SHA-256 digests, caches them in `~/Library/Caches/forksync-native` (or under `XDG_CACHE_HOME`), and removes the temporary toolchain after each invocation. No global installation, Docker, credentials, OpenCode or existing maintenance checkout is required. sbt and Coursier also use their usual dependency caches.

## What a pass establishes

1. sbt 2.1.4 runs the distage test with substitute implementations and stages a JVM launcher. The production graph uses distage-core 1.2.25, Cats Effect 3.7.1, a Git subprocess and sqlite-jdbc 3.55.0.0.
2. The harness creates a temporary repository with a space in its name and a journal using this checkout's Python schema. It compares HEAD, the newest batch ID, status, next operation and pending effect with Python's DirectedStore. It checks a missing journal, a pending prompt, an accepted batch after restart, a WAL sidecar and a broken database. It checks Git file contents for unexpected writes.
3. sbt-native-packager 1.13.0 builds Scala 3.9.0 LTS locally with GraalVM Community 25.6.5.1 for JDK 25. The development build uses `-Ob` to shorten compilation.
4. The script checks the Mach-O arm64 executable and direct library dependencies. It copies only the executable to an empty directory, verifies the Native Image runtime property and repeats the checks without JAVA_HOME. SQLite JDBC extracts its embedded platform library at runtime. The process still needs system Git and a writable temporary directory.
5. The log shows median wall time over five fresh process launches per implementation, including Git and SQLite. These are smoke measurements on the fixture.

## Results and limitations

Only the final `PASS: ForkSync probe on macOS arm64` means the entire run passed. The script exits on failure. Look in the printed `reports/run.*/check.log` and, after linking, `libraries.txt`. Review local paths in the log before sharing it.

The binary stays at `native-probe/target/native/forksync-probe`. Its only operations are `--runtime` and `directed status --json` in the current Git working directory. Use disposable offline snapshots only. The SQLite reader assumes an immutable, self-contained file. This projection omits authority validation, ownership, disk checks, recovery and promotion. It cannot replace Python ForkSync or authorize an update. This experiment makes no claims about PTYs, signals, OpenCode or concurrent writers.
