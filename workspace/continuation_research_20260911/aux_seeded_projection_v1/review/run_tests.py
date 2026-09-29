"""Exclusive synthetic receipt; never loads a scientific bundle."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import time
W=time.perf_counter();C=time.process_time()
import argparse
import hashlib
import io
import json
from pathlib import Path
import unittest
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir(exist_ok=False)
out=io.StringIO();result=unittest.TextTestRunner(stream=out,verbosity=2).run(unittest.defaultTestLoader.discover(str(Path(__file__).parent),'test_audit.py'))
receipt=dict(passed=result.wasSuccessful(),tests=result.testsRun,wall_seconds=time.perf_counter()-W,cpu_seconds=time.process_time()-C,
    output=out.getvalue(),files={n:hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest() for n in ('audit.py','AUDIT_PLAN.md','test_audit.py','run_tests.py')})
with (args.output/'result.json').open('x',encoding='utf8') as f:json.dump(receipt,f,indent=2)
print(json.dumps(receipt));raise SystemExit(0 if result.wasSuccessful() else 2)
