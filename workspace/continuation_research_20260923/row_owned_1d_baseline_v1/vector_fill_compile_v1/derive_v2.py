"""Additive queue rebind, preserving unprepared compile-v1 output identity."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE/'derive.py'
PARENT_SHA='1a7de7e8b47c7c9a1509f5840372907d32eb4868395541e9527a4119e41b5579'
raw=PARENT.read_bytes()
if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned unchanged vector-fill-v1 adapter')
spec=importlib.util.spec_from_file_location('vector_fill_compile_v1_preserved',PARENT)
p=importlib.util.module_from_spec(spec);sys.modules[spec.name]=p;spec.loader.exec_module(p)
b=p.b;need=p.need;ident=p.ident
b.PRIOR=b.ROOT/'cho105_full_v1/paired_operator_v1/runtime_control_v4'
b.PRIOR_JOB='qeq-cho105-paired-operator-runtime-v4-20260923'
b.PRIOR_NAMESPACE='/home/ubuntu/qeq-cho105-paired-operator-20260923-runtime-v4'
PRIOR_JOB=b.PRIOR_JOB;PRIOR_NAMESPACE=b.PRIOR_NAMESPACE
JOB=b.JOB;NAMESPACE=b.NAMESPACE;STATUS=b.STATUS
predecessor=p.predecessor;source_contract=p.source_contract;bootstrap_source=p.bootstrap_source

def outputs():
    made=p.outputs();u=b.utility();s=made['control.py'].decode()
    need(s.count('    import derive\n')==3,'Three control adapter imports')
    s=s.replace('    import derive\n','    import derive_v2 as derive\n')
    s=u.once(s,"paired_operator_v1/runtime_control_v3'","paired_operator_v1/runtime_control_v4'")
    s=u.once(s,"('tests-v1/result.json','candidate-source-tests'","('tests-v2/result.json','candidate-source-tests'")
    made['control.py']=s.encode()
    for n,v in made.items():compile(v,n,'exec')
    return made
b.outputs=outputs

def qualification_paths():
    paths=p.qualification_paths();paths['derive.py']=HERE/'derive_v2.py'
    paths['preserved-vector-v1-deriver']=PARENT;paths['preserved-vector-v1-tests']=HERE/'test_derive.py'
    paths['test_derive.py']=HERE/'test_derive_v2.py'
    paths.pop('tests-v1/result.json');paths['tests-v2/result.json']=HERE/'tests-v2/result.json'
    return paths
b.qualification_paths=qualification_paths
# The preserved vector wrapper delegates generation to the pinned original profile.
text=b.utility().function(p.PARENT.read_bytes().decode(),'generate')
need(text.count("'tests-v1/result.json'")==1,'One preserved generation admission')
exec(text.replace("'tests-v1/result.json'","'tests-v2/result.json'"),b.__dict__)
def generate(receipt):return b.generate(receipt)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--prior-receipt',required=True);generate(parser.parse_args().prior_receipt)
