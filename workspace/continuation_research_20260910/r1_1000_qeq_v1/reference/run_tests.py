"""One exclusive tiny-test receipt, retaining failures and process costs."""
import os,time
WALL=time.monotonic();CPU=time.process_time()
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import sys
sys.dont_write_bytecode=True
import hashlib,json,unittest
from pathlib import Path
import test_generator

out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
with (out/'tests.log').open('x',encoding='utf-8') as stream:
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_generator))
record={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'actual_source_evaluations':0,
        'wall_seconds':time.monotonic()-WALL,'cpu_seconds':time.process_time()-CPU,
        'sources':{name:hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                   for name in ('generate_reference.py','test_generator.py','run_tests.py')}}
with (out/'receipt.json').open('x',encoding='utf-8') as stream:json.dump(record,stream,indent=2)
print(json.dumps(record));raise SystemExit(0 if result.wasSuccessful() else 2)
