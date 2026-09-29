"""Fresh compiler identity after the preserved pre-dispatch v1 failure."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PARENT=ROOT/'vector_fill_compile_v1/derive.py'
PARENT_SHA='1a7de7e8b47c7c9a1509f5840372907d32eb4868395541e9527a4119e41b5579'
raw=PARENT.read_bytes()
if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned preserved vector-fill generator')
spec=importlib.util.spec_from_file_location('vector_fill_v2_preserved',PARENT)
p=importlib.util.module_from_spec(spec);sys.modules[spec.name]=p;spec.loader.exec_module(p)
b=p.b;need=p.need;ident=p.ident
b.HERE=HERE
b.SCHEMA='vector-fill-profile-compile-v2'
b.JOB='qeq-vector-fill-profile-compile-v2-20260923'
b.NAMESPACE='/home/ubuntu/qeq-vector-fill-profile-20260923-compile-v2'
b.PRIOR=ROOT/'cho105_full_v1/paired_operator_v1/runtime_control_v4'
b.PRIOR_JOB='qeq-cho105-paired-operator-runtime-v4-20260923'
b.PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-runtime-v4'
JOB=b.JOB;NAMESPACE=b.NAMESPACE;STATUS=b.STATUS
PRIOR_JOB=b.PRIOR_JOB;PRIOR_NAMESPACE=b.PRIOR_NAMESPACE
DIAGNOSTIC=ROOT/'vector_fill_compile_v1/dispatch-diagnostic-v1/result.json'
DIAGNOSTIC_SHA='296bf9ed22bb124cf14b0e4f151568b194e177b8516f78558001865a415348e6'

def failure_closure():
    v=json.loads(b.pin(DIAGNOSTIC,DIAGNOSTIC_SHA));o=v['observation']
    need(v['status']=='PASS_IDLE_UNARMED_NO_FAILED_NAMESPACE' and v['returncode']==0
        and v['ssh_known_terminated'] is True and v['remote_writes']==0,'Exact read-only failure closure')
    need(o['namespace_exists'] is False and o['namespace_symlink'] is False
        and o['failed_job_present'] is False and o['all_jobs_received'] is True
        and o['shutdown_requested'] is False and o['deadline_uptime'] is None
        and o['live_compute']==[],'No failed namespace, job, armed shutdown or live compute')
    return dict(path=str(DIAGNOSTIC),identity=ident(DIAGNOSTIC.read_bytes()))

def predecessor(receipt):
    failure_closure()
    return p.predecessor(receipt)
b.predecessor=predecessor
source_contract=p.source_contract
bootstrap_source=p.bootstrap_source

def outputs():
    made=p.outputs();u=b.utility()
    s=u.once(made['control.py'].decode(),"paired_operator_v1/runtime_control_v3'","paired_operator_v1/runtime_control_v4'")
    made['control.py']=s.encode()
    # All generated entry points resolve THIS directory's single derive.py.
    need('import collector,derive' in made['lifecycle.py'].decode(),'Actual lifecycle imports the local canonical adapter')
    for n in ('control.py','lifecycle.py'):
        need('derive_v2' not in made[n].decode(),'No split adapter import identity')
    for n,v in made.items():compile(v,n,'exec')
    return made
b.outputs=outputs

def qualification_paths():
    paths=p.qualification_paths()
    paths.update({'derive.py':HERE/'derive.py','test_derive.py':HERE/'test_derive.py',
        'tests-v1/result.json':HERE/'tests-v1/result.json','READINESS.md':HERE/'READINESS.md',
        'preserved-vector-v1-deriver':PARENT,'preserved-vector-v1-tests':PARENT.parent/'test_derive.py',
        'preserved-dispatch-failure':PARENT.parent/'attempt-v1/launch-result.json',
        'read-only-dispatch-closure':DIAGNOSTIC})
    return paths
b.qualification_paths=qualification_paths

def generate(receipt):
    failure_closure()
    return b.generate(receipt)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--prior-receipt',required=True)
    generate(parser.parse_args().prior_receipt)
