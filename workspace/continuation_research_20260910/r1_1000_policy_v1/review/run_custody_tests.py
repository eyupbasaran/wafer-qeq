"""One bounded tiny fake-test invocation; preserve exclusive receipt."""
import os,time
WALL=time.perf_counter();CPU=time.process_time()
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import hashlib,json,unittest
import test_custody
out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
with (out/'tests.log').open('x',encoding='utf-8') as stream:
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_custody))
record={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests':result.testsRun,'failures':len(result.failures),
        'errors':len(result.errors),'wall_seconds':time.perf_counter()-WALL,'cpu_seconds':time.process_time()-CPU,
        'actual_source_runs':0,'actual_trace_audits':0,'reference_solves':0,
        'sources':{n:hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest()
                   for n in ('custody.py','test_custody.py','run_custody_tests.py')}}
with (out/'receipt.json').open('x',encoding='utf-8') as stream:json.dump(record,stream,indent=2)
print(json.dumps(record));raise SystemExit(0 if result.wasSuccessful() else 2)
