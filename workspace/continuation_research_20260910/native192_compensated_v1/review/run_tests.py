"""One local synthetic test invocation with an exclusive resource receipt."""
import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import argparse
import hashlib
import io
import json
from pathlib import Path
import time
import unittest

START_WALL = time.perf_counter()
START_CPU = time.process_time()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=False, exist_ok=False)
    log = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromNames(["test_neumaier_oracle", "test_replay_native", "test_audit_saved"])
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    wall, cpu = time.perf_counter() - START_WALL, time.process_time() - START_CPU
    receipt = {"status": "PASS" if result.wasSuccessful() and max(wall, cpu) <= 10 else "FAIL",
               "tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
               "wall_seconds": wall, "process_cpu_seconds": cpu, "limit_seconds": 10,
               "scope": "synthetic arithmetic only; no source datasets or candidate solves",
               "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in Path(__file__).parent.glob("*.py")},
               "single_thread_environment": {k: os.environ[k] for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")}}
    with (args.output / "test.log").open("x", encoding="utf-8") as f:
        f.write(log.getvalue())
    with (args.output / "result.json").open("x", encoding="utf-8") as f:
        json.dump(receipt, f, indent=2)
        f.write("\n")
    print(json.dumps(receipt))
    return 0 if receipt["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
