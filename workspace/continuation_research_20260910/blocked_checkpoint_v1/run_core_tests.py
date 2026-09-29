import time
START = time.perf_counter()
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
import argparse
import hashlib
import json
from pathlib import Path
import unittest

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    import test_core
    with (a.output/'unittest.txt').open('x', encoding='utf-8') as f:
        result = unittest.TextTestRunner(stream=f, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_core))
    root = Path(__file__).resolve().parent
    receipt = dict(status='PASS_TINY_CORE' if result.wasSuccessful() else 'FAIL_TINY_CORE',
        tests=result.testsRun, failures=len(result.failures), errors=len(result.errors),
        active_wall_seconds=time.perf_counter()-START, process_cpu_seconds=time.process_time(),
        source_hashes={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in ('core.py','blocked_model.py','test_core.py','run_core_tests.py')},
        scope='Synthetic diagonal/source-code equality only; no actual source data or trajectory')
    with (a.output/'receipt.json').open('x', encoding='utf-8') as f:
        json.dump(receipt, f, indent=2)
    return 0 if result.wasSuccessful() else 2

if __name__ == '__main__':
    raise SystemExit(main())
