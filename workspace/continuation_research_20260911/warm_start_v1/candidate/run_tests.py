"""Bounded synthetic tests, explicit receipt, no actual source loads."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import argparse,hashlib,io,json,time,unittest
from contextlib import redirect_stdout
from pathlib import Path
wall=time.perf_counter();cpu=time.process_time()
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
text=io.StringIO()
with redirect_stdout(text):
    result=unittest.TextTestRunner(stream=text,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_candidate'))
record=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
    wall_seconds=time.perf_counter()-wall,process_cpu_seconds=time.process_time()-cpu,actual_source_reads=0,source_solves=0,
    source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in Path(__file__).parent.glob('*.py')})
if max(record['wall_seconds'],record['process_cpu_seconds'])>=10:record['status']='FAIL_BUDGET'
with (a.output/'test.log').open('x') as f:f.write(text.getvalue())
with (a.output/'result.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps(record));raise SystemExit(0 if record['status']=='PASS' else 2)
