"""Preserve one exclusive local synthetic-test result."""
import datetime
import hashlib
import io
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
output = HERE / "audit-tests-v1"
output.mkdir()
suite = unittest.defaultTestLoader.discover(str(HERE), pattern="test_audit_replay.py")
buffer = io.StringIO()
result = unittest.TextTestRunner(stream=buffer, verbosity=2).run(suite)
with (output / "tests.txt").open("x") as handle:
    handle.write(buffer.getvalue())
record = {"status": "PASS" if result.wasSuccessful() else "FAIL", "tests": result.testsRun,
          "failures": len(result.failures), "errors": len(result.errors),
          "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "source_sha256": {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                            for name in ("audit_replay.py", "test_audit_replay.py")},
          "scope": "Offline synthetic parsing, independent payload oracle and archive guard tests only."}
with (output / "result.json").open("x") as handle:
    json.dump(record, handle, indent=2)
print(json.dumps(record, indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
