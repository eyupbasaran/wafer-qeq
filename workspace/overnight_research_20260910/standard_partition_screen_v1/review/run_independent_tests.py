"""Preserve local mocked-test evidence in a fresh numbered directory."""
import argparse
import datetime
import hashlib
import io
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
parser = argparse.ArgumentParser()
parser.add_argument("--output-name", required=True)
args = parser.parse_args()
assert args.output_name in ("independent-tests-v1", "independent-tests-v2", "independent-tests-v3", "independent-tests-v4")
output = HERE/args.output_name
output.mkdir()
buffer = io.StringIO()
suite = unittest.defaultTestLoader.discover(str(HERE), pattern="test_orchestration_independent.py")
result = unittest.TextTestRunner(stream=buffer, verbosity=2).run(suite)
with (output/"tests.txt").open("x") as handle:
    handle.write(buffer.getvalue())
record = {"status": "PASS" if result.wasSuccessful() else "FAIL", "tests": result.testsRun,
          "failures": len(result.failures), "errors": len(result.errors),
          "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "source_sha256": {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in (
              "remote_runner.py", "launch_partition.py", "prepare_dependency.py", "partition_common.py", "partition_case.py")},
          "scope": "Mocked local orchestration, dependency extraction and static call-scope tests; no SSH, SDK, compiler or partition call."}
with (output/"result.json").open("x") as handle:
    json.dump(record, handle, indent=2)
print(json.dumps(record, indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
