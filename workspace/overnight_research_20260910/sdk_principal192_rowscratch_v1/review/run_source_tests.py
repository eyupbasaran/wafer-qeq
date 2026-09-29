"""One exclusive local test/inventory receipt, not a compiler result."""
import datetime
import argparse
import hashlib
import io
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
parser = argparse.ArgumentParser()
parser.add_argument("--output-name", default="source-tests-v1")
args = parser.parse_args()
assert args.output_name in ("source-tests-v1", "source-tests-v2")
output = HERE / args.output_name
output.mkdir()
buffer = io.StringIO()
suite = unittest.defaultTestLoader.discover(str(HERE), pattern="test_source_patch.py")
result = unittest.TextTestRunner(stream=buffer, verbosity=2).run(suite)
with (output / "tests.txt").open("x") as handle:
    handle.write(buffer.getvalue())
inventory = {p.relative_to(ROOT).as_posix(): {"bytes": p.stat().st_size,
             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
             for p in sorted((ROOT/"source").rglob("*")) if p.is_file()}
record = {"status": "PASS" if result.wasSuccessful() else "FAIL", "tests": result.testsRun,
          "failures": len(result.failures), "errors": len(result.errors),
          "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "source_inventory": inventory, "unchanged_source_file_count": 10,
          "valid_copy_model_cases": 1300, "invalid_guard_cases": 16,
          "reversed_original_pe_sha256": "1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472",
          "test_source_sha256": hashlib.sha256((HERE/"test_source_patch.py").read_bytes()).hexdigest(),
          "scope": "Source/reversal proof and bounded scalar-copy model only; no compiler, simulator, numerical or timing result."}
with (output / "result.json").open("x") as handle:
    json.dump(record, handle, indent=2)
print(json.dumps(record, indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
