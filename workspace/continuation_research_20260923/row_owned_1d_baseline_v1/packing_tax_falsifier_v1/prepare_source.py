"""Exclusive reviewed source freeze only, no compiler or SDK."""
import argparse,json,shutil
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'native_preview'))
import contract as c

def prepare(output,reviewed_kernel_sha):
    output=Path(output).resolve();c.need(output.parent==HERE and not output.exists(),'Exclusive source candidate')
    raw=c.read(HERE/'native_preview/kernel.csl');c.need(c.ident(raw)['sha256']==reviewed_kernel_sha,'Explicit reviewed kernel')
    tests=json.loads(c.read(HERE/'native-tests-v2/result.json'))
    c.need(tests.get('passed') is True and tests.get('known_terminated') is True,'Bounded native-source/mock tests')
    m,items=c.load_fixture(HERE/'fixture-v1');c.need(len(items)==14,'Exact frozen input contract')
    source_files={n:c.ident(c.read(HERE/'native_preview'/n)) for n in ('kernel.csl','layout.csl')}
    host_files={n:c.ident(c.read(HERE/'native_preview'/n)) for n in ('contract.py','driver.py')}
    qnames=('PLAN.md','NATIVE_CONTRACT.md','DENSE_BASELINE.json','traces.py','test_traces.py','prepare_source.py',
            'tests-v1/result.json','prepare-capture-v1/result.json','native_preview/audit_saved.py','native_preview/test_native.py','native-tests-v2/result.json')
    qualification={n:c.ident(c.read(HERE/n)) for n in qnames}
    output.mkdir();(output/'source').mkdir()
    for n in source_files:shutil.copyfile(HERE/'native_preview'/n,output/'source'/n)
    for n in host_files:shutil.copyfile(HERE/'native_preview'/n,output/n)
    result=dict(schema='packing-tax-microkernel-source-v1',status='PASS_FROZEN_SOURCE_ONLY',abi_version=1,
      params=dict(cases=14,capacity=1276),geometry=dict(width=1,height=1),source_files={(Path('source')/n).as_posix():pin for n,pin in source_files.items()},
      host_files=host_files,qualification=qualification,fixture=dict(manifest_sha256=c.FIXTURE_SHA,input_archive_sha256=c.INPUT_SHA),
      exports=c.SHAPES,entrypoints=['begin_case','step_band'],SDK_calls=350,SDK_sessions=1,
      oracle_remote=False,native_execution=False,compile_qualified=False,full_solver_fit=False,
      maximum_RHS=2,storage_stride=2,readiness_deadline_utc='2026-09-23T16:29:00Z')
    for n,pin in source_files.items():c.need(c.ident(c.read(output/'source'/n))==pin,'Copied source')
    for n,pin in host_files.items():c.need(c.ident(c.read(output/n))==pin,'Copied host')
    for n,pin in qualification.items():c.need(c.ident(c.read(HERE/n))==pin,'Stable qualification')
    c.save(output/'manifest.json',result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--reviewed-kernel-sha256',required=True)
    a=p.parse_args();r=prepare(a.output,a.reviewed_kernel_sha256);print(json.dumps(dict(status=r['status'])))
