"""Checked into the disposable price library. Run its Python assertions and archive the actual exit."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile


head, tree = subprocess.check_output(["git", "rev-parse", "HEAD", "HEAD^{tree}"], text=True).split()
source = dict(head=head, tree=tree)
argv = [sys.executable, "-B", "test_price.py"]
result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
log = result.stdout
command = dict(id="prices", argv=argv, cwd=os.getcwd(), environment={}, source=source,
               exit=result.returncode, cleanup_errors=[], log="prices.log", sha256=hashlib.sha256(log).hexdigest())
receipt = dict(status="NATIVE_PROFILE_RESULTS_COLLECTED", pending=[], source=source, exit=result.returncode,
               recipe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
output = Path(os.environ["REPORT_DIR"]) / (head + ".zip")
with zipfile.ZipFile(output, "w") as archive:
    archive.writestr("receipt.json", json.dumps(receipt))
    archive.writestr("commands.json", json.dumps([command]))
    archive.writestr("prices.log", log)
print(output)
sys.exit(result.returncode)
