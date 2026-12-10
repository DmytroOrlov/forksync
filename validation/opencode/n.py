#!/usr/bin/env python3
"""OpenCode native macOS validation recipe (qualification candidate).

    python3 n.py                       # full reviewed non-GUI profile of HEAD
    python3 n.py bun run test ...      # exact native argv, current cwd

Full mode tests a disposable checkout of committed HEAD; no source edits,
no fixture rewrites, no retries, no invented suite aliases. Addressed commands
use the actual current checkout and existing dependencies. Their native output
and exit are preserved; the caller's native session retains the output.

Environment: isolated HOME/XDG/TMPDIR, real modern Bash, pinned reviewed Bun,
real Node, public dependency/browser cache only. Optional NODE_BIN can name an
explicit Node executable; version changes are recorded, not assumed qualified.
This is execution hygiene, not a security sandbox or acceptance verdict.
Reviewed U0/F0-era native entrypoints only. Drift stops full mode for review.
Raw evidence: ~/git/forksync/evidence/opencode-baseline-20261209/ (if present).
"""
import hashlib
import json
import os
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

PATH = '/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin'

PLAN = [{'id': 'packages-ai', 'cwd': 'packages/ai', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-app-unit', 'cwd': 'packages/app', 'argv': ['bun', 'run', 'test:unit'], 'kind': 'bun'},
 {'id': 'packages-app-browser', 'cwd': 'packages/app', 'argv': ['bun', 'run', 'test:browser'], 'kind': 'bun'},
 {'id': 'packages-cli', 'cwd': 'packages/cli', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-client', 'cwd': 'packages/client', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-codemode', 'cwd': 'packages/codemode', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-core', 'cwd': 'packages/core', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-data-app', 'cwd': 'packages/data/app', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-data-core', 'cwd': 'packages/data/core', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-data-server', 'cwd': 'packages/data/server', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-desktop', 'cwd': 'packages/desktop', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-gui-plugins-non-electron',
  'cwd': 'packages/gui-plugins',
  'argv': ['bun', 'test'],
  'kind': 'bun',
  'excluded': ['src/browser/disk/handle-path.test.ts',
               'src/browser/electron-address.test.ts',
               'src/browser/electron-app-badge.test.ts',
               'src/browser/electron-crash.test.ts',
               'src/browser/electron-dialogs.test.ts',
               'src/browser/electron-history.test.ts',
               'src/browser/electron-icon.test.ts',
               'src/browser/electron-import-choice.test.ts',
               'src/browser/electron-links.test.ts',
               'src/browser/electron-media.test.ts',
               'src/browser/electron-open.test.ts',
               'src/browser/electron-page.test.ts',
               'src/browser/electron-restore.test.ts',
               'src/browser/electron-sign-in-copy.test.ts',
               'src/browser/electron-tunnel.test.ts',
               'src/browser/electron-webauthn.test.ts',
               'src/browser/electron-workers.test.ts',
               'src/browser/profile/electron-import.test.ts',
               'src/browser/profile/electron-link.test.ts']},
 {'id': 'packages-http-recorder',
  'cwd': 'packages/http-recorder',
  'argv': ['bun', 'run', 'test'],
  'kind': 'bun'},
 {'id': 'packages-httpapi-codegen',
  'cwd': 'packages/httpapi-codegen',
  'argv': ['bun', 'run', 'test'],
  'kind': 'bun'},
 {'id': 'packages-latex', 'cwd': 'packages/latex', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-locale', 'cwd': 'packages/locale', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-merman', 'cwd': 'packages/merman', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-nav-menus', 'cwd': 'packages/nav-menus', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-patchmark', 'cwd': 'packages/patchmark', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-plugin', 'cwd': 'packages/plugin', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-plugin-browser',
  'cwd': 'packages/plugin-browser',
  'argv': ['bun', 'run', 'test'],
  'kind': 'bun'},
 {'id': 'packages-protocol', 'cwd': 'packages/protocol', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-schema', 'cwd': 'packages/schema', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-script', 'cwd': 'packages/script', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-sdk', 'cwd': 'packages/sdk', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-server', 'cwd': 'packages/server', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-session-ui', 'cwd': 'packages/session-ui', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-simulation', 'cwd': 'packages/simulation', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-theme', 'cwd': 'packages/theme', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-tui', 'cwd': 'packages/tui', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-ui', 'cwd': 'packages/ui', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'packages-util', 'cwd': 'packages/util', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'services-legacy', 'cwd': 'services/legacy', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'services-site', 'cwd': 'services/site', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'services-update', 'cwd': 'services/update', 'argv': ['bun', 'run', 'test'], 'kind': 'bun'},
 {'id': 'cli-rs-plugin-compat',
  'cwd': 'packages/cli-rs',
  'argv': ['bun', 'test', './crates/plugin/src/pipe/compat.test.ts'],
  'kind': 'bun'},
 {'id': 'cli-rs-machines-deep',
  'cwd': 'packages/cli-rs',
  'argv': ['bun', 'run', 'parity:machines:deep'],
  'kind': 'bun'},
 {'id': 'app-stability-unit',
  'cwd': 'packages/app',
  'argv': ['bun', 'test', './e2e/stability/oracle.test.ts', './e2e/stability/fixture.test.ts'],
  'kind': 'bun'},
 {'id': 'test-lint-rules', 'cwd': '.', 'argv': ['bun', 'run', 'test:lint-rules'], 'kind': 'rule-tests'},
 {'id': 'test-effect-simplification-rules',
  'cwd': '.',
  'argv': ['bun', 'run', 'test:effect-simplification-rules'],
  'kind': 'rule-tests'},
 {'id': 'client-generated',
  'cwd': 'packages/client',
  'argv': ['bun', 'run', 'check:generated'],
  'kind': 'generated'},
 {'id': 'protocol-generated',
  'cwd': 'packages/protocol',
  'argv': ['bun', 'run', 'check:generated'],
  'kind': 'generated'},
 {'id': 'app-components',
  'cwd': 'packages/app',
  'argv': ['bun', 'run', 'test:components', '--workers=2', '--retries=0', '--reporter=line,json'],
  'kind': 'playwright'},
 {'id': 'session-ui-components',
  'cwd': 'packages/session-ui',
  'argv': ['bun', 'run', 'test:components', '--workers=2', '--retries=0', '--reporter=line,json'],
  'kind': 'playwright'},
 {'id': 'app-e2e',
  'cwd': 'packages/app',
  'argv': ['bun', 'run', 'test:e2e:built', '--workers=2', '--retries=0', '--reporter=line,json'],
  'kind': 'playwright'},
 {'id': 'app-service-worker',
  'cwd': 'packages/app',
  'argv': ['bun', 'run', 'test:service-worker', '--workers=2', '--retries=0', '--reporter=line,json'],
  'kind': 'playwright'},
 {'id': 'app-stability',
  'cwd': 'packages/app',
  'argv': ['bun',
           'run',
           'playwright',
           'test',
           '--config',
           'e2e/stability/playwright.config.ts',
           '--workers=1',
           '--retries=0',
           '--reporter=line,json'],
  'kind': 'playwright'}]

EXCLUSIONS = [{'lane': 'gui-plugins real Electron',
  'reason': '19 listed files invoke runElectronFixture; headless flags are Linux-only. On macOS even hidden '
            'BrowserWindows may activate Electron.',
  'status': 'NOT_RUN_GUI'},
 {'lane': 'sdks/vscode test', 'reason': 'vscode-test launches VS Code', 'status': 'NOT_RUN_GUI'},
 {'lane': 'cli-rs Rust / process-daemon Rust',
  'reason': 'cargo and rustc absent from supplied tool inventory; no toolchain installation authorized',
  'status': 'NOT_RUN_TOOLCHAIN'},
 {'lane': 'cli-rs/parity/app/scenarios.test.tsx',
  'reason': 'records and rewrites parity cell/JSON fixtures; not an ordinary verification suite',
  'status': 'NOT_RUN_RECORDING'},
 {'lane': 'other parity runners and live/performance scripts',
  'reason': 'artifact comparison / recording / live / benchmark operations, not package-native test suites; '
            'not part of this source baseline',
  'status': 'NOT_RUN_SEPARATE_LANE'},
 {'lane': 'compiled Bun/Node SEA, actual packaged Desktop F04, platform-specific release lanes',
  'reason': 'artifact qualification separate from this source/headless test run',
  'status': 'NOT_RUN_RELEASE'},
 {'lane': 'full typecheck/lint/build/pack',
  'reason': 'this invocation measures tests, lint-rule tests and generated checks; not full release or '
            'static qualification',
  'status': 'NOT_RUN_SEPARATE_LANE'}]

REVIEWED = {'packages/ai/package.json': ['2b550451eeb238280b1f1960ff472464441e9ac0',
                              '63af196542ae6521b852d2b08954d305c3500ed5'],
 'packages/app/package.json': ['09918700d27455d1581ddf393edc39bbe05a8d26'],
 'packages/cli/package.json': ['50bc21c6346c6ba7ae15d7a3889f32a0d868957e'],
 'packages/client/package.json': ['8fe891f56532e77873eea942f5a6a22cd7bf19cb'],
 'packages/codemode/package.json': ['f4f4b5ab23f11ad8875b638b115d4821c285ffd1'],
 'packages/core/package.json': ['1ce8130ac8f49dbe34e45a8d23526b833b69fbfe'],
 'packages/data/app/package.json': ['a45841f846d5be9824eaecc3fb2ede8504457214'],
 'packages/data/core/package.json': ['46af512d30d8618a04672f65c6309a66733f3aaa'],
 'packages/data/server/package.json': ['46f44933194d4da2e24e07dfa173a717a8c23f43'],
 'packages/desktop/package.json': ['b8f99cd77134ec8303e4308269eb7fae80f429e5'],
 'packages/gui-plugins/package.json': ['16dd10641571da385d8352041f76282588176cd0'],
 'packages/http-recorder/package.json': ['4cec2fea9f948adfe7f0d49c102f00736853f615'],
 'packages/httpapi-codegen/package.json': ['39a61247a497f7f965dee34ee7a97220d480b355'],
 'packages/latex/package.json': ['930298858008938b1d5c796b1f923298d3b9efcb'],
 'packages/locale/package.json': ['60ca3541b67d4606b82d293689e0c0d5618053d6'],
 'packages/merman/package.json': ['598d27e6b45f954cf94d40c00013257018d0e2bb'],
 'packages/nav-menus/package.json': ['b47d2137a522f2ec31683b264e8125ffc678dbe3'],
 'packages/patchmark/package.json': ['5bfd4dc7ff748f7e20f08a48842306aa3721d546'],
 'packages/plugin/package.json': ['98dc5db26cab18ac72f694a2778369e7522bc6e9'],
 'packages/plugin-browser/package.json': ['7a9bea94b2aaf9d25b7da5eecbb018f51ae0e55b'],
 'packages/protocol/package.json': ['8b0e50233ba5da76f88c0a82acc1366ee7b41a14'],
 'packages/schema/package.json': ['6e3db2733383e678a96bbce74425f5924c0aa0b8'],
 'packages/script/package.json': ['3c89243fa663abc9fd56b8a05c8fda3aa27a0951'],
 'packages/sdk/package.json': ['d4185900e06c5d6a106605086b6bc0a8d1f59852'],
 'packages/server/package.json': ['fecbec8b63f219690f8172b6de1e67fb1610fcce'],
 'packages/session-ui/package.json': ['88f847b813e7f22fa51f369039bbae738c386172',
                                      'cda9ce396947837c7cf3b6422807ad55b34894e5'],
 'packages/simulation/package.json': ['1745cf430051cecf4c5365438093a5aa155ab645'],
 'packages/theme/package.json': ['75236fa6387ae3e79c7968ae9b2aa9880ab61294'],
 'packages/tui/package.json': ['1b3f028adf661e2a884f7a5ae172ff7fc4a72088'],
 'packages/ui/package.json': ['24abade5e90e83df45caae043a40e58d19bb90e1'],
 'packages/util/package.json': ['38c82b41569c8855f7aab8067ddc43630b907441'],
 'services/legacy/package.json': ['640699dfdd940cc163138555514c84b1b815c1fa'],
 'services/site/package.json': ['d06b404c751095ddd0f0d81e77d5c57928a8e1c5'],
 'services/update/package.json': ['6fb6fb7a9a7d1b97aabccc030d1b4aba3101e24d'],
 'packages/cli-rs/package.json': ['d656db0dbddbe6ec44d00f5d39ae46b57819bf5e'],
 'package.json': ['1b779841fca99a1e9904ee2a74ea3579bfbe14b0'],
 'packages/app/playwright.config.ts': ['ab5c6df90d76c53176f32041480a0179b8b3f969'],
 'packages/app/playwright.components.config.ts': ['3d1be4d94ad1e5b892dc34c252c1b4954220e505'],
 'packages/app/e2e/stability/playwright.config.ts': ['b1edf43cff46b62aa00f61de116ac8e2f16b2ff6'],
 'packages/app/e2e/service-worker/playwright.config.ts': ['29e5148c673f9f12d36ff75015d243fb71ddb387'],
 'packages/app/e2e/utils/serve.ts': ['f1629485841597bfcc8e4e84782e8d2c830ab1ee'],
 'packages/session-ui/playwright.components.config.ts': ['cb4ab2a570102b7ee0b8710392a16139c79acdc5'],
 'packages/stories/playwright/config.ts': ['74026b0ff050fae0e9b4241b0a12f355f3c665de']}

GUI_INVENTORY_SHA256 = 'ed7773647b05a0c59731b4bffe25c894ae5166249e8bf11914d6410f51ae4dfa'

TEST_MANIFESTS = ['package.json',
 'packages/ai/package.json',
 'packages/app/package.json',
 'packages/cli-rs/package.json',
 'packages/cli/package.json',
 'packages/client/package.json',
 'packages/codemode/package.json',
 'packages/core/package.json',
 'packages/data/app/package.json',
 'packages/data/core/package.json',
 'packages/data/server/package.json',
 'packages/desktop/package.json',
 'packages/gui-plugins/package.json',
 'packages/http-recorder/package.json',
 'packages/httpapi-codegen/package.json',
 'packages/latex/package.json',
 'packages/locale/package.json',
 'packages/merman/package.json',
 'packages/nav-menus/package.json',
 'packages/patchmark/package.json',
 'packages/plugin-browser/package.json',
 'packages/plugin/package.json',
 'packages/protocol/package.json',
 'packages/schema/package.json',
 'packages/script/package.json',
 'packages/sdk/package.json',
 'packages/server/package.json',
 'packages/session-ui/package.json',
 'packages/simulation/package.json',
 'packages/theme/package.json',
 'packages/tui/package.json',
 'packages/ui/package.json',
 'packages/util/package.json',
 'sdks/vscode/package.json',
 'services/legacy/package.json',
 'services/site/package.json',
 'services/update/package.json']

def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def note(message):
    print(message, file=sys.stderr, flush=True)


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(cwd, *args):
    return subprocess.check_output(["/usr/bin/git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", "-C", str(cwd), *args],
        env={"PATH": PATH, "HOME": "/dev/null", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_OPTIONAL_LOCKS": "0"}, stderr=subprocess.PIPE)


def identity(cwd):
    return {"head": git(cwd,"rev-parse","HEAD").decode().strip(), "tree": git(cwd,"rev-parse","HEAD^{tree}").decode().strip()}


def clean_tracked(cwd):
    return not git(cwd, "status", "--porcelain", "--untracked-files=no").strip()


def env_for(home, private_bin):
    home.mkdir(parents=True, exist_ok=True)
    env = {"PATH": str(private_bin)+os.pathsep+PATH, "HOME": str(home), "LANG": "en_US.UTF-8", "TERM": "dumb", "NO_COLOR": "1",
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_TERMINAL_PROMPT": "0", "GIT_AUTHOR_NAME": "Validation fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
           "GIT_COMMITTER_NAME": "Validation fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid", "BUN_CONFIG_NO_TELEMETRY": "1", "DO_NOT_TRACK": "1", "HUSKY": "0"}
    for key, name in [("TMPDIR","tmp"),("XDG_CONFIG_HOME","config"),("XDG_DATA_HOME","data"),("XDG_CACHE_HOME","cache"),("XDG_STATE_HOME","state")]:
        path=home/name; path.mkdir(exist_ok=True); env[key]=str(path)
    return env


def prepare_tools(work):
    private_bin=work/"bin"; private_bin.mkdir()
    env=env_for(work/"setup", private_bin)
    tools={}
    for name, candidates in {
        "bash": ["/opt/homebrew/opt/bash/bin/bash", "/usr/local/opt/bash/bin/bash", shutil.which("bash",path=PATH)],
        "bun": [shutil.which("bun",path=PATH)],
        "node": [os.environ["NODE_BIN"]] if os.environ.get("NODE_BIN") else [shutil.which("node",path=PATH)],
    }.items():
        selected=None
        for path in candidates:
            if not path or not Path(path).is_file(): continue
            exe=Path(path).resolve(); p=subprocess.run([str(exe),"--version"],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=30)
            version=p.stdout.strip()
            if p.returncode: continue
            if name=="bash" and not re.search(r"GNU bash, version ([5-9]|[1-9][0-9])\.", version): continue
            if name=="bun" and version!="1.4.4": continue
            if name=="node" and version not in ("v26.12.0","v26.4.0"): continue
            selected={"path":str(exe),"version":version.splitlines()[0],"sha256":sha(exe)}
            (private_bin/name).symlink_to(exe); break
        require(selected, f"Missing reviewed {name} runtime (Bash >=5, Bun 1.4.4, Node 26.12.0 or explicitly configured 26.4.0)")
        tools[name]=selected
    return private_bin, tools


def cache_env(env, install=False):
    home=Path.home()
    cache=home/".bun/install/cache"
    if install and cache.is_dir(): env["BUN_INSTALL_CACHE_DIR"]=str(cache)
    browsers=home/"Library/Caches/ForkSync/opencode/playwright"
    browsers.mkdir(parents=True,exist_ok=True)
    env["PLAYWRIGHT_BROWSERS_PATH"]=str(browsers)
    env["PLAYWRIGHT_HTML_OPEN"]="never"
    return env


def stop(p):
    # Only the subprocess's own group. Cleanup errors do not erase actual exit.
    errors=[]
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try: os.killpg(p.pid,sig)
        except ProcessLookupError: break
        except OSError as exc: errors.append(str(exc)); break
        if p.poll() is None:
            try: p.wait(timeout=5)
            except subprocess.TimeoutExpired: pass
    if p.poll() is None:
        try: p.kill(); p.wait(timeout=5)
        except (OSError,subprocess.TimeoutExpired) as exc: errors.append(str(exc))
    return errors


def bun_counts(text):
    result={}
    for key in ("pass","fail","skip","todo"):
        matches=re.findall(r"^\s*(\d+)\s+"+key+r"\b",text,re.M)
        if matches: result[key]=int(matches[-1])
    return result


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0)); return sock.getsockname()[1]


def browser_env(env):
    env.update(CI="1", PLAYWRIGHT_WORKERS="2", PLAYWRIGHT_PORT=str(free_port()), PLAYWRIGHT_STORIES_PORT=str(free_port()))
    return env


def review_plan(repo):
    for path, allowed in REVIEWED.items():
        actual=git(repo,"rev-parse",f"HEAD:{path}").decode().strip()
        require(actual in allowed, "Reviewed entrypoint changed: "+path)
    current={p.removeprefix("packages/gui-plugins/") for p in git(repo,"ls-files","packages/gui-plugins").decode().splitlines() if p.endswith(".test.ts")}
    require(hashlib.sha256(("\n".join(sorted(current))+"\n").encode()).hexdigest()==GUI_INVENTORY_SHA256, "GUI test inventory changed; review window-launch exclusions")
    # Detect new package-native test scripts, not merely changes to old manifests.
    manifests=[p for p in git(repo,"ls-files").decode().splitlines() if p.endswith("/package.json") or p=="package.json"]
    for rel in manifests:
        if rel in TEST_MANIFESTS: continue
        data=json.loads((repo/rel).read_text())
        if any(k=="test" or k.startswith("test:") for k in data.get("scripts",{})):
            raise RuntimeError("New test-bearing manifest requires profile review: "+rel)
    return sorted(current)


def full(original, work, private_bin, tools):
    out=work/"evidence"; out.mkdir(); (out/"logs").mkdir(); (out/"reports").mkdir()
    records=[]; pending=[lane["id"] for lane in PLAN]
    receipt={"status":"HOLD", "qualification":"NOT_ESTABLISHED", "tools":tools,"platform":platform.platform(),"recipe_sha256":sha(Path(__file__)),"exclusions":EXCLUSIONS,"pending":pending}
    def run(label, argv, cwd, env, kind="setup"):
        rec={"id":label,"argv":argv,"cwd":str(cwd),"environment":env,"kind":kind}; records.append(rec)
        log=out/"logs"/(label+".log"); start=time.monotonic(); note("["+label+"] starting")
        with log.open("wb") as file:
            try:
                p=subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=file,stderr=subprocess.STDOUT,start_new_session=True)
                try: rec["exit"]=p.wait(timeout=3600)
                except subprocess.TimeoutExpired: rec["timeout"]=True
                finally: rec["cleanup_errors"]=stop(p); rec.setdefault("exit",p.returncode)
            except OSError as exc:
                rec.update(exit=None,error=str(exc))
        rec["seconds"]=round(time.monotonic()-start,3); rec["sha256"]=sha(log); rec["log"]=str(log.relative_to(out)); rec["source"]=receipt.get("source")
        rec["ok"]=rec["exit"]==0 and not rec.get("timeout") and not rec.get("cleanup_errors") and not rec.get("error")
        if kind=="bun":
            rec["counts"]=bun_counts(log.read_text(errors="replace")); rec["ok"]=rec["ok"] and rec["counts"].get("pass",0)>0 and rec["counts"].get("fail",0)==0
        if kind=="playwright":
            report=Path(env["PLAYWRIGHT_JSON_OUTPUT_FILE"])
            if report.is_file():
                try: rec["stats"]=json.loads(report.read_text())["stats"]
                except (ValueError,KeyError): pass
            stats=rec.get("stats",{});rec["ok"]=rec["ok"] and stats.get("expected",0)>0 and stats.get("unexpected",1)==0 and stats.get("flaky",1)==0
        dump(out/"commands.json",records);note(f"[{label}] exit={rec['exit']} ok={rec['ok']}")
        return rec
    try:
        source=identity(original); receipt["source"]=source
        require(clean_tracked(original),"Full mode requires a committed clean tracked candidate; use native passthrough for work in progress")
        repo=work/"repo";repo.mkdir();env=cache_env(env_for(work/"full-setup",private_bin), install=True)
        for label,argv in [("git-init",["git","init","-q"]),("git-fetch",["git","-c","protocol.file.allow=always","fetch","--depth=1","--no-tags",str(original),source["head"]]),("git-checkout",["git","-c","core.hooksPath=/dev/null","checkout","--detach","-q",source["head"]])]:
            require(run(label,argv,repo,env)["ok"],label+" failed")
        require(identity(repo)==source and clean_tracked(repo),"Disposable checkout identity mismatch")
        gui_files=review_plan(repo);receipt["lock_sha256"]=sha(repo/"bun.lock")
        # Reuse an existing reviewed pinned Node binary if the original checkout has one.
        pin=Path("packages/cli/.cache/node/node-v26.4.0-darwin-arm64/bin/node")
        if (original/pin).is_file():
            version=subprocess.check_output([str(original/pin),"--version"],env=env,text=True).strip()
            require(version=="v26.4.0","Invalid native TLS pinned Node cache")
            (repo/pin).parent.mkdir(parents=True,exist_ok=True);(repo/pin).symlink_to((original/pin).resolve());receipt["pinned_node_sha256"]=sha(original/pin)
        require(run("locked-install",["bun","install","--frozen-lockfile"],repo,env)["ok"],"Locked install failed")
        require(clean_tracked(repo),"Install changed tracked source")
        browser_ready=None
        for i,lane in enumerate(PLAN):
            label=lane["id"]; kind=lane["kind"]; cwd=repo/lane["cwd"]
            e=env_for(work/f"lane-{i:02}",private_bin);argv=list(lane["argv"])
            if label=="packages-gui-plugins-non-electron": argv += ["./"+p for p in gui_files if p not in lane["excluded"]]
            if kind=="playwright":
                e=browser_env(cache_env(e));e["PLAYWRIGHT_JSON_OUTPUT_FILE"]=str(out/"reports"/(label+".json"))
                if browser_ready is None:
                    browser_ready=run("playwright-install-chromium",["bun","run","playwright","install","chromium"],repo/"packages/app",e)["ok"]
                if not browser_ready: continue
            if label=="app-stability":
                # Original stability config has a nested-cwd webServer error.
                # Build and serve the same native fixture in its actual owner cwd.
                port=free_port();url=f"http://127.0.0.1:{port}"
                e.update(PLAYWRIGHT_BUILD="1",PLAYWRIGHT_WORKERS="1",PLAYWRIGHT_PORT=str(port),PLAYWRIGHT_BASE_URL=url,PLAYWRIGHT_SERVER_HOST="127.0.0.1",PLAYWRIGHT_SERVER_PORT=str(port),VITE_OPENCODE_TEST_FIXTURES="1",VITE_OPENCODE_SERVER_HOST="127.0.0.1",VITE_OPENCODE_SERVER_PORT=str(port))
                if not run("stability-build",["bun","run","build"],cwd,e)["ok"]: continue
                server_log=out/"logs/stability-server.log";server_argv=["bun","e2e/utils/serve.ts","--host","127.0.0.1","--port",str(port)]
                with server_log.open("wb") as f:
                    server=subprocess.Popen(server_argv,cwd=cwd,env=e,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True)
                    try:
                        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));deadline=time.monotonic()+30
                        while True:
                            require(server.poll() is None and time.monotonic()<deadline,"Owned stability server failed readiness")
                            try:
                                with opener.open(url,timeout=1) as response: actual=response.read()
                                require(actual==(cwd/"dist/index.html").read_bytes(),"Unexpected server response")
                                break
                            except OSError: time.sleep(.1)
                        rec=run(label,argv,cwd,e,kind);require(server.poll() is None,"Owned stability server died")
                    finally:
                        cleanup=stop(server)
                        receipt["stability_server"]={"argv":server_argv,"cwd":str(cwd),"exit_after_stop":server.returncode,"cleanup_errors":cleanup,"sha256":sha(server_log)}
                        require(not cleanup,"Stability server cleanup uncertain")
            else: rec=run(label,argv,cwd,e,kind)
            pending.remove(label)
            require(identity(repo)==source and clean_tracked(repo),"Native command changed tracked source: "+label)
        require(identity(original)==source and clean_tracked(original),"Original candidate changed during full validation")
        receipt["status"]="NATIVE_PROFILE_RESULTS_COLLECTED";receipt["all_selected_commands_green"]=not pending and all(x["ok"] for x in records)
    except (Exception,KeyboardInterrupt) as exc:
        receipt["error"]=str(exc);note("HOLD: "+str(exc))
    finally:
        receipt["pending"]=pending;receipt["exit"]=0 if receipt.get("all_selected_commands_green") else 1
        dump(out/"receipt.json",receipt);dump(out/"commands.json",records)
        fd,name=tempfile.mkstemp(prefix="opencode-native-profile-",suffix=".zip",dir="/tmp");os.close(fd)
        with zipfile.ZipFile(name,"w",zipfile.ZIP_DEFLATED) as archive:
            for path in out.rglob("*"):
                if path.is_file():archive.write(path,path.relative_to(out))
        # Keep the native results locally without touching tracked documentation.
        evidence=Path.home()/"git/forksync/evidence/opencode-baseline-20261209"
        if evidence.is_dir():
            try: shutil.copy2(name,evidence/Path(name).name)
            except OSError as exc: note("Evidence copy failed: "+str(exc))
        print(name,flush=True)
    return receipt["exit"]


def main():
    require(sys.platform=="darwin","This recipe is for native macOS")
    cwd=Path.cwd().resolve()
    with tempfile.TemporaryDirectory(prefix="oc-native-",dir="/tmp") as temp:
        work=Path(temp);private_bin,tools=prepare_tools(work)
        if sys.argv[1:]:
            env=cache_env(env_for(work/"native",private_bin))
            env.update(PLAYWRIGHT_PORT=str(free_port()), PLAYWRIGHT_STORIES_PORT=str(free_port()), PLAYWRIGHT_WORKERS="2", PLAYWRIGHT_BUILD="1")
            # Exact argv and cwd; no shell reparsing or hidden test rewriting.
            note("Native environment: "+json.dumps({name:info["version"] for name,info in tools.items()}))
            result=subprocess.run(sys.argv[1:],cwd=cwd,env=env)
            return result.returncode if result.returncode>=0 else 128-result.returncode
        root=Path(git(cwd,"rev-parse","--show-toplevel").decode().strip())
        return full(root,work,private_bin,tools)


if __name__=="__main__":
    try: sys.exit(main())
    except (OSError,RuntimeError,subprocess.SubprocessError) as exc:
        note("HOLD: "+str(exc));sys.exit(1)
