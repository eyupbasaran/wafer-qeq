import time
START = time.perf_counter()
import os
for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
import argparse
import hashlib
import json
from pathlib import Path
import unittest

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    import test_model
    with open(args.output/'unittest.txt', 'x', encoding='utf-8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_model))
    root = Path(__file__).resolve().parent
    receipt = dict(status='PASS_TINY_MODELS' if result.wasSuccessful() else 'FAIL_TINY_MODELS',
        tests=result.testsRun, errors=len(result.errors), failures=len(result.failures),
        active_wall_seconds=time.perf_counter()-START, process_cpu_seconds=time.process_time(),
        source_hashes={name:hashlib.sha256((root/name).read_bytes()).hexdigest()
            for name in ('model.py','evaluate.py','test_model.py','run_tiny_tests.py')},
        scope='Synthetic inputs only; no source data load or evaluation')
    with open(args.output/'receipt.json', 'x', encoding='utf-8') as f:
        json.dump(receipt, f, indent=2)
    return 0 if result.wasSuccessful() else 2

if __name__ == '__main__':
    raise SystemExit(main())
