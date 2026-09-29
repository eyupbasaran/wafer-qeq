"""Exclusive local source-test capture; no actual or remote operations."""
import datetime
import hashlib
import io
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
output = HERE / "source-tests-v1"
output.mkdir()
buffer = io.StringIO()
suite = unittest.defaultTestLoader.discover(str(HERE), pattern="test_source_contract.py")
result = unittest.TextTestRunner(stream=buffer, verbosity=2).run(suite)
with (output / "tests.txt").open("x") as handle:
    handle.write(buffer.getvalue())
record = {"status": "PASS" if result.wasSuccessful() else "FAIL", "tests": result.testsRun,
          "failures": len(result.failures), "errors": len(result.errors),
          "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "files": {str(p.relative_to(ROOT)).replace("\\", "/"): {
              "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
              for p in sorted((ROOT / "device").glob("*.csl"))},
          "test_source_sha256": hashlib.sha256((HERE / "test_source_contract.py").read_bytes()).hexdigest(),
          "scope": "Static source/diff and independent scratch-data tests only; no device semantics tested."}
with (output / "result.json").open("x") as handle:
    json.dump(record, handle, indent=2)
print(json.dumps(record, indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
