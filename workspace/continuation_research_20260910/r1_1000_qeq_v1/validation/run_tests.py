"""One tiny regression call; exclusive retained receipt, including failures."""
import os
import time
WALL = time.monotonic()
CPU = time.process_time()
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
import sys
sys.dont_write_bytecode = True
import hashlib
import json
from pathlib import Path
import unittest
import test_sparse_validation

directory = Path(sys.argv[1])
directory.mkdir(exist_ok=False)
suite = unittest.defaultTestLoader.loadTestsFromModule(test_sparse_validation)
with (directory/'tests.log').open('x',encoding='utf-8') as stream:
    result = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
record = {'status':'PASS' if result.wasSuccessful() else 'FAIL','tests':result.testsRun,
          'failures':len(result.failures),'errors':len(result.errors),
          'active_wall_seconds':time.monotonic()-WALL,'process_cpu_seconds':time.process_time()-CPU,
          'source_sha256':hashlib.sha256((Path(__file__).parent/'sparse_validation.py').read_bytes()).hexdigest(),
          'test_sha256':hashlib.sha256((Path(__file__).parent/'test_sparse_validation.py').read_bytes()).hexdigest(),
          'actual_source_evaluations':0}
with (directory/'receipt.json').open('x',encoding='utf-8') as stream:
    json.dump(record,stream,indent=2)
print(json.dumps(record))
raise SystemExit(0 if result.wasSuccessful() else 2)
