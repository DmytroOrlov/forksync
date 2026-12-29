"""The disposable store's focused checks and full validation archive."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile


root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
store = root / "store"
argv = [sys.executable, "-B", "check.py"]
if sys.argv[1:]:
    if sys.argv[1] == "setup":
        print((store / "guide.md").read_text(), end="")
        sys.exit()
    assert sys.argv[1] == "check"
    print("region", os.environ.get("STORE_REGION", "default"), flush=True)
    code = subprocess.call(argv + sys.argv[2:], cwd=store)
    # A fixture-controlled outage after printing both results.
    if (root.parent / "offline").exists():
        sys.exit(7)
    sys.exit(code)

head, tree = subprocess.check_output(["git", "rev-parse", "HEAD", "HEAD^{tree}"], text=True).split()
source = dict(head=head, tree=tree)
result = subprocess.run(argv, cwd=store, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
command = dict(id="stock", argv=argv, cwd=str(store), environment={}, source=source,
               exit=result.returncode, cleanup_errors=[], log="stock.log", sha256=hashlib.sha256(result.stdout).hexdigest())
receipt = dict(status="NATIVE_PROFILE_RESULTS_COLLECTED", pending=[], source=source, exit=result.returncode,
               recipe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
output = root.parent / (head + ".zip")
with zipfile.ZipFile(output, "w") as archive:
    archive.writestr("receipt.json", json.dumps(receipt))
    archive.writestr("commands.json", json.dumps([command]))
    archive.writestr("stock.log", result.stdout)
print(output)
sys.exit(result.returncode)
