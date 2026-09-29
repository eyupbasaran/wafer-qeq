"""Only bounded synthetic state/history tests with a preserved receipt."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import argparse,hashlib,io,json,time,unittest
from pathlib import Path
START=time.perf_counter();CPU=time.process_time()
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromNames(['test_source_history','test_audit_source'])
r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
wall=time.perf_counter()-START;cpu=time.process_time()-CPU
result=dict(status='PASS' if r.wasSuccessful() and max(wall,cpu)<10 else 'FAIL',tests=r.testsRun,
 failures=len(r.failures),errors=len(r.errors),wall_seconds=wall,process_cpu_seconds=cpu,
 actual_source_reads=0,source_runs=0,candidate_solves=0,reference_solves=0,
 source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')})
with (a.output/'test.log').open('x') as f:f.write(stream.getvalue())
with (a.output/'result.json').open('x') as f:json.dump(result,f,indent=2)
print(json.dumps(result));raise SystemExit(0 if result['status']=='PASS' else 2)
