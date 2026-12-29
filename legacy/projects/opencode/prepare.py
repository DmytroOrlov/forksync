"""Prepare a fresh offline OpenCode clone for review. Never invoke ForkSync or a provider."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import time

HERE = Path(__file__).resolve().parent
PATH = "/opt/homebrew/bin:/bin:/usr/bin:/usr/sbin:/sbin"
OBSERVERS = ("packages/core/script/check-registry.ts", "packages/cli/test/fixture/tls-ca-mode/check-native-admission.sh")
WASM = "wasm32-unknown-unknown"
# F0 docs/fork/validation.md. These objects are outside the five-commit ancestry.
ARCHIVE = "d5a5880a76126c140a9ece1b9f8f295eb45b842b"
TREES = {"native-admission": "b72f362af33807d071d1eee10b0b28a2188c8928",
         "served-web": "040c1e4f9fd177fa284a4286322ef1a6a078d3a6"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checks(missing=OBSERVERS):
    # Supply source, not a way to invoke it. Adoption is a reviewed candidate
    # change. No runtime edits, conflict resolutions or series assignments.
    lines = [
        "# OpenCode macOS validation additions", "",
        "Review these project checks against the frozen guide and the actual candidate. Keep every applicable",
        "original check, exclusion boundary and assertion. Inspect changed package scripts independently.",
        "The sources below are supplemental. They are absent from the original baseline. Use normal candidate",
        "edits to integrate them, adapting existing files instead of adding over them. Keep observers outside",
        "Desktop. Verify the actual logs and positive controls, including that negative assertions still observe",
        "a running path. A missing observation cannot establish success. Only the controller runs the full profile.",
        "Check project limits on clean merges as well as conflicts. Preflight runs zero tests.",
        "Retain the five-parent comparison in the pre-push check. The Web entry and build changed. Require",
        "the browser and telemetry checks from the guide. The approved archive trees supply its broader",
        "admission, picker, telemetry and reconnect observations in the disposable profile checkout only.",
        "Missing Web tools or observations block readiness. Native UI exceptions do not apply to Web.",
        "Keep native and Wasm Ghostty archives separate in the prepared Cargo cache. No shared target tree.", "",
        "*** Begin Patch",
    ]
    for path in missing:
        lines.append("*** Add File: " + path)
        lines.extend("+" + line for line in (HERE / Path(path).name).read_text().splitlines())
    recipe = (HERE / "recipe.patch").read_text().replace("{{ARCHIVE}}", repr(ARCHIVE)).replace("{{TREES}}", repr(TREES))
    lines.extend(recipe.splitlines())
    return "\n".join([*lines, "*** End Patch", ""])


def copy_public_bun(lock, source, dest):
    # Bun stores prereleases under a hashed suffix. Copy matching version
    # directories, including patch variants, never the user's whole Bun home.
    def key(name):
        return re.sub(r"(@\d+[.]\d+[.]\d+)-.*", r"\1", name.split("@@@")[0])

    names = {key(v) for v in re.findall(r'^    "[^"]+": \["([^"]+)",', lock, re.M) if "workspace:" not in v}
    count = 0
    for group in [source, *(p for p in source.glob("@*") if p.is_dir() and not p.is_symlink())]:
        entries = [p for p in group.iterdir() if "@@@" in p.name and not p.is_symlink() and p.is_dir()
                   and key(p.relative_to(source).as_posix()) in names]
        if entries:
            base = dest / group.relative_to(source)
            base.mkdir(parents=True, exist_ok=True)
            subprocess.run(["cp", "-cR", *entries, base], check=True, timeout=180)
            count += len(entries)
    print("Bun public package directories", count, flush=True)


def prepare_web(repo, home, cargo, tools, env, commit):
    """Stage public Web prerequisites without downloading tools or starting a browser."""
    missing = []
    for name in ("pwsh", "wasm-bindgen", "tesseract"):
        key = name.upper().replace("-", "_") + "_BIN"
        exe = os.environ.get(key) or shutil.which(name, path=PATH)
        if exe:
            tools[key] = str(Path(exe).resolve(strict=True))
        else:
            missing.append(name)
    desktop = repo / "packages/desktop"
    libs = subprocess.check_output([tools["RUSTC_BIN"], "--print", "target-libdir", "--target", WASM],
                                   env=env, text=True, timeout=15).strip()
    if not any(Path(libs).glob("libstd-*.rlib")):
        missing.append("Rust std for " + WASM)
    version = re.search(r'name = "wasm-bindgen"\nversion = "(.*?)"', (desktop / "Cargo.lock").read_text())[1]
    if "WASM_BINDGEN_BIN" in tools:
        actual = subprocess.check_output([tools["WASM_BINDGEN_BIN"], "--version"], env=env, text=True, timeout=15)
        if actual.strip() != "wasm-bindgen " + version:
            missing.append("wasm-bindgen " + version)
    if "TESSERACT_BIN" in tools:
        langs = subprocess.check_output([tools["TESSERACT_BIN"], "--list-langs"], env=env, text=True, timeout=15)
        if "eng" not in langs.splitlines():
            missing.append("English Tesseract data")
    cache = Path.home() / ".cache/seer/ghostty-vt" / f"ghostty-{commit[:12]}-{WASM}-releasesmall"
    guest = Path(os.environ.get("WASM_GHOSTTY_VT_LIB", cache / "libghostty-vt.a"))
    if guest.is_file():
        if guest.samefile(cargo / "libghostty-vt.a") or sha(guest.read_bytes()) == sha((cargo / "libghostty-vt.a").read_bytes()):
            raise ValueError("A native Ghostty archive cannot be used for Wasm")
        (cargo / "wasm").mkdir()
        shutil.copyfile(guest, cargo / "wasm/libghostty-vt.a")
        print("Wasm Ghostty", guest, sha(guest.read_bytes()))
    else:
        missing.append(str(guest))
    browsers = json.loads((repo / "services/site/node_modules/playwright-core/browsers.json").read_bytes())
    revision, = [b["revision"] for b in browsers["browsers"] if b["name"] == "chromium-headless-shell"]
    path = "Library/Caches/ForkSync/opencode/playwright"
    shell = Path(os.environ.get("PLAYWRIGHT_CACHE_DIR", Path.home() / path)) / ("chromium_headless_shell-" + revision)
    if (shell / "INSTALLATION_COMPLETE").is_file() and any(shell.rglob("chrome-headless-shell")):
        (home / path).mkdir(parents=True)
        subprocess.run(["cp", "-cR", shell, home / path], check=True, timeout=60)
    else:
        missing.append(str(shell))
    print("Web needs wasm-bindgen", version, "and Chromium headless shell", revision)
    return missing


def prepare(source, target, root):
    start = time.monotonic()
    if not re.fullmatch("[0-9a-f]{40}", target) or not re.fullmatch("[a-zA-Z0-9_./+-]+", str(root)):
        raise ValueError("Use a full endpoint commit and a simple absolute path for the new directory")
    if root.is_relative_to(source):
        raise ValueError("Prepare outside the source repository")
    if not os.environ.get("CARGO_PUBLIC_CACHE"):
        raise ValueError("Set CARGO_PUBLIC_CACHE to the prepared public Cargo cache")
    bun = Path(os.environ.get("BUN_PUBLIC_CACHE", Path.home() / ".bun/install/cache")).resolve(strict=True)
    public = Path(os.environ["CARGO_PUBLIC_CACHE"]).resolve(strict=True)
    db = Path(os.environ.get("CARGO_PUBLIC_GIT_DB", public / "git/db")).resolve(strict=True)
    root.mkdir(mode=0o700)
    repo, home = root / "repo", root / "home"
    home.mkdir(mode=0o700)
    env = dict(PATH=PATH, HOME=str(home), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="file",
               BUN_CONFIG_NO_TELEMETRY="1", HUSKY="0")

    def git(*args):
        return subprocess.check_output(["git", *args], env=env, cwd=repo, timeout=120).decode().strip()

    subprocess.run(["git", "clone", "-q", "--no-checkout", "--no-hardlinks", "--single-branch", "--no-tags",
                    source, repo], env=env, check=True, timeout=180)
    git("remote", "remove", "origin")
    fork = git("rev-parse", "HEAD")
    base = git("merge-base", "--all", fork, target)
    series = git("rev-list", "--reverse", base + ".." + fork).splitlines()
    print("Base", base, "fork", fork, "endpoint", target, "upstream commits", git("rev-list", "--count", base + ".." + target))
    print("References", *series, sep="\n", flush=True)

    # Read the starting fork's literal declarations without executing its
    # Python. Keep every original lane mandatory in the normal receipt.
    recipe = ast.parse(git("show", fork + ":script/n.py"))
    frozen = {target.id: ast.literal_eval(stmt.value) for stmt in recipe.body if isinstance(stmt, ast.Assign)
              for target in stmt.targets if isinstance(target, ast.Name) and target.id in {"PLAN", "REQUIRED_NODE_VERSION"}}
    grant = json.loads((HERE / "procedure.json").read_bytes())
    required = {lane for step in (grant, *grant["additional"]) for lane in step["lanes"]}
    grant["lanes"].extend(lane["id"] for lane in frozen["PLAN"] if lane["id"] not in required)
    node = frozen["REQUIRED_NODE_VERSION"]
    arch = "arm64" if platform.machine() == "arm64" else "x64"
    cached = Path.home() / "Library/Caches/ForkSync/opencode" / f"node-{node}-darwin-{arch}/bin/node"
    tools = {}
    for name in ("BASH", "BUN", "NODE", "RUSTFMT", "CARGO", "RUSTC"):
        var = name + "_BIN"
        default = cached if name == "NODE" and cached.is_file() else shutil.which(name.lower(), path=PATH)
        path = os.environ.get(var) or default
        if not path:
            raise ValueError("Select " + var)
        tools[var] = str(Path(path).resolve(strict=True))

    # Provision exactly the merged lock/workspaces. No temporary commit or
    # branch. ForkSync alone creates the actual draft after approval.
    merge = subprocess.run(["git", "merge-tree", "--write-tree", "--messages", "-z", "--merge-base=" + base, target, fork],
                           env=env, cwd=repo, stdout=subprocess.PIPE, timeout=100)
    if merge.returncode not in (0, 1):
        merge.check_returncode()
    preview = merge.stdout.split(b"\0", 1)[0].decode()
    git("read-tree", preview)
    git("checkout-index", "--all")
    # Native Add may replace an existing file. Never suggest Add for an
    # observer already present in the merged checkout.
    missing = [p for p in OBSERVERS if not os.path.lexists(repo / p)]
    changed = []
    for path, digest in grant["inputs"].items():
        file = repo / path
        observed = sha(file.read_bytes()) if file.is_file() and not file.is_symlink() else "missing or not a regular file"
        if observed != digest:
            changed.append(f"{path}\n  approved {digest}\n  observed {observed}")
    if changed:
        raise ValueError(f"Review generator changes in {repo} at tree {preview}. No settings written.\n" + "\n".join(changed))
    guide = git("show", fork + ":docs/fork/validation.md")
    focused = json.loads(guide.split("```json\n", 1)[1].split("```", 1)[0])
    for role, observer_tree in TREES.items():
        try:
            spec = ARCHIVE + ":script/observations/" + role
            if ARCHIVE not in guide or observer_tree not in guide or git("rev-parse", spec) != observer_tree:
                raise ValueError(f"Check the approved {role} archive against the project's guide")
            for entry in git("ls-tree", observer_tree).splitlines():
                git("cat-file", "-e", entry.split()[2])
        except subprocess.CalledProcessError:
            raise ValueError(f"ARCHIVE MISSING for {role} at {ARCHIVE}. No fetch. No settings written.") from None
        print("Original observer tree", role, observer_tree)
    bun_version = json.loads((repo / "package.json").read_bytes())["packageManager"].removeprefix("bun@")
    for tool, version in (("NODE_BIN", node), ("BUN_BIN", bun_version)):
        if subprocess.check_output([tools[tool], "--version"], env=env, text=True, timeout=15).strip() != version:
            raise ValueError(f"Select {tool} for {version}")
    lock = (repo / "bun.lock").read_bytes()
    print("Install source tree", preview, "bun.lock", sha(lock), flush=True)
    copy_public_bun(lock.decode(), bun, home / ".bun/install/cache")
    subprocess.run([tools["BUN_BIN"], "install", "--frozen-lockfile", "--offline", "--ignore-scripts"],
                   env=env, cwd=repo, timeout=180, check=True)
    subprocess.run([tools["BUN_BIN"], "pm", "untrusted"], env=env, cwd=repo, timeout=45, check=True)

    cargo = home / "Library/Caches/ForkSync/opencode/cargo" / sha(os.fsencode(repo))[:24]
    cargo.mkdir(mode=0o700, parents=True)
    for name, origin in [("registry/index", public / "registry/index"), ("registry/cache", public / "registry/cache"),
                         ("git/db", db)]:
        path = cargo / name
        path.parent.mkdir(exist_ok=True)
        subprocess.run(["cp", "-cR", origin, path], check=True, timeout=120)
    host = re.search(r"^host: (.+)$", subprocess.check_output([tools["RUSTC_BIN"], "-vV"], text=True,
                     env=env, timeout=15), re.M)[1]
    build = (repo / "packages/desktop/crates/terminal/build_support.rs").read_text()
    commit = re.search(r'GHOSTTY_COMMIT: &str = "([0-9a-f]+)"', build)[1]
    cache = Path.home() / ".cache/seer/ghostty-vt" / f"ghostty-{commit[:12]}-{host}-releasefast"
    lib = Path(os.environ.get("GHOSTTY_VT_LIB", cache / "libghostty-vt.a"))
    shutil.copyfile(lib, cargo / "libghostty-vt.a")
    print("Native Ghostty", lib, sha(lib.read_bytes()), flush=True)

    def metadata(directory, target_platform, *flags):
        data = subprocess.check_output([tools["CARGO_BIN"], "metadata", "--frozen", *flags, "--filter-platform",
                                        target_platform, "--format-version", "1"],
                                       env=dict(env, CARGO_HOME=str(cargo), RUSTC=tools["RUSTC_BIN"]),
                                       cwd=directory, timeout=150)
        packages = json.loads(data)["packages"]
        print(directory.name, target_platform, len(packages), "packages", flush=True)
        return packages

    desktop = repo / "packages/desktop"
    metadata(repo / "packages/ai-rs", host, "--all-features")
    metadata(desktop, host)
    web = metadata(desktop, WASM)
    # web.ps1 -Dev also builds independent guests with their own locks.
    for name in ("mermaid", "spell"):
        crate, = [Path(p["manifest_path"]).parent for p in web if p["name"] == "rune-" + name]
        if not (crate / "assets" / (name + ".wasm")).is_file():
            metadata(crate.parents[1] / "tools" / (name + "-wasm"), WASM)
    metadata(desktop / "tools/terminal-wasm", WASM)
    web_gaps = prepare_web(repo, home, cargo, tools, env, commit)

    # Only ignored working dependencies survive. Refuse to hand out settings
    # after any tracked or untracked source change.
    if git("diff", "--name-only") or git("write-tree") != preview:
        raise RuntimeError("Dependency setup changed the preview")
    git("restore", "--staged", "--worktree", "--source=HEAD", "--", ".")
    if git("status", "--porcelain") or git("rev-parse", "HEAD") != fork:
        raise RuntimeError("Expected the clean original fork")
    settings = dict(PATH=PATH, HOME=str(home), FORKSYNC_TOOL_PATHS=json.dumps(tools),
                    FORKSYNC_FOCUSED_COMMANDS="[]", FORKSYNC_RECIPE_CHECKS=json.dumps(focused),
                    FORKSYNC_PROCEDURE=json.dumps(grant), FORKSYNC_MAX_MODEL_TURNS="16",
                    FORKSYNC_MAX_VALIDATION_RUNS="1", FORKSYNC_ACTIVE_SECONDS="14400")
    if missing:
        settings["FORKSYNC_PROJECT_CHECKS"] = checks(missing)
        print("Public checks SHA-256", sha(settings["FORKSYNC_PROJECT_CHECKS"].encode()))
    # No authentication, model, provider or submission here.
    exports = "".join(f"export {k}={shlex.quote(v)}\n" for k, v in settings.items())
    if web_gaps:
        print("Offline rehearsal only. Missing Web prerequisites:", *web_gaps, sep="\n  ")
    output = root / ("rehearsal.sh" if web_gaps else "settings.sh")
    output.write_text(exports)
    print(f"Prepared {repo} in {time.monotonic()-start:.2f}s. Review {output} before use.", flush=True)
    return settings


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target")
    parser.add_argument("new_directory", type=Path)
    a = parser.parse_args()
    try:
        prepare(a.source.resolve(strict=True), a.target, a.new_directory.resolve())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Preparation stopped. {error}\n")
