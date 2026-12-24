# ForkSync native probe

Run `./check-macos.sh` from the repository root with sbt and GraalVM's `native-image` on PATH. The script builds `target/native/forksync-probe` and runs `directed status --json` on success.

The probe reports HEAD and a subset of the latest batch from an offline Git checkout. It cannot authorize or perform updates.
