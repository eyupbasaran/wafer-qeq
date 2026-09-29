"""Exclusive synthetic-only audit test receipt; one numerical thread."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import argparse,hashlib,io,json,time,unittest
from pathlib import Path
START=time.perf_counter();CPU=time.process_time()
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(exist_ok=False);log=io.StringIO()
result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_review'))
wall=time.perf_counter()-START;cpu=time.process_time()-CPU
record=dict(status='PASS' if result.wasSuccessful() and max(wall,cpu)<=10 else 'FAIL',
 tests=result.testsRun,errors=len(result.errors),failures=len(result.failures),wall_seconds=wall,process_cpu_seconds=cpu,
 actual_dataset_runs=0,actual_saved_trace_reads=0,reference_solves=0,
 scope='Tiny synthetic operators and fake custody only; candidate core is invoked on synthetic inputs only',
 source_sha256={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in Path(__file__).parent.glob('*.py')})
with (a.output/'test.log').open('x') as f:f.write(log.getvalue())
with (a.output/'result.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps(record));raise SystemExit(0 if record['status']=='PASS' else 2)
