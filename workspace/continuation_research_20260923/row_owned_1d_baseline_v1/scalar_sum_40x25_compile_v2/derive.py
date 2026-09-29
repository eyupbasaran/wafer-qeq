"""Additive host-only image-sharing correction to the unlaunched scalar controls."""
import difflib,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'scalar_sum_40x25_compile_v1/derive.py'
PARENT_SHA='0441fa4ef05a80b30c8d1dff1dbd2fd5e9f37b3263c50e17ec6bf333b0e0102e'
raw=PARENT.read_bytes()
if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned unlaunched parent derivative')
spec=importlib.util.spec_from_file_location('sum_v1_source_parent',PARENT);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
base.HERE=HERE
base.CANDIDATE_SHA='5b26e9ede402833e7be498579cb81a3d38cca5afe7f293da0f47d6dbfdabed59'
base.JOB='qeq-scalar-sum40x25-compile-v2-20260923'
base.NAMESPACE='/home/ubuntu/qeq-scalar-sum40x25-20260923-compile-v2'
base.PACKAGE=base.PACKAGE.replace("directory=CANDIDATE/'candidate-v1'","directory=CANDIDATE/'candidate-v2'")
CANDIDATE=base.CANDIDATE;CANDIDATE_SHA=base.CANDIDATE_SHA
JOB=base.JOB;NAMESPACE=base.NAMESPACE;STATUS=base.STATUS
PRIOR_JOB=base.PRIOR_JOB;PRIOR_NAMESPACE=base.PRIOR_NAMESPACE
predecessor=base.predecessor;bootstrap_source=base.bootstrap_source
need=base.need;ident=base.ident

def outputs():
    made=base.outputs()
    for name in ('control.py','remote.py','lifecycle.py'):
        s=made[name].decode().replace('scalar-sum40x25-compile-v1','scalar-sum40x25-compile-v2')
        if name=='control.py':s=base.once(s,"('tests-v1/result.json','candidate-source-tests')","('tests-v1/result.json','candidate-source-tests','candidate-image-sharing-tests')")
        if name=='remote.py':
            s=base.once(s,"memory['stored_compute_images']==1000 and memory['max_low_memory_end']<=48128", "1<=memory['stored_compute_images']<=1000 and memory['max_low_memory_end']<=48128")
            s=s.replace('One thousand compute images and 1024-byte static-memory reserve','Every stored compute image, exact40x25 params,1024-byte reserve; logical coverage pending runtime')
        made[name]=s.encode();compile(made[name],name,'exec')
    return made

def qualification_paths():
    return {n:HERE/n for n in ('derive.py','test_derive.py','tests-v1/result.json','READINESS.md','lifecycle.py','collector.py')}|{
        'parent-deriver':PARENT,'candidate-source-tests':CANDIDATE/'tests-v2/result.json',
        'candidate-image-sharing-tests':CANDIDATE/'image-sharing-tests-v1/result.json',
        'candidate-image-sharing-generator':CANDIDATE/'image_sharing.py','candidate-image-sharing-test-source':CANDIDATE/'test_image_sharing.py',
        'candidate-manifest':CANDIDATE/'candidate-v2/manifest.json','qualified-detach-adapter':base.ADAPTER,
        'qualified-detach-parent':HERE.parent/'disconnect_safe_launch_v1/derive.py',
        'real-disconnect-test':HERE.parent/'disconnect_qualification_2200_v1/capture-v1/result.json'}

def generate():
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'changes.diff','derivation.json')),'Fresh corrected controls')
    need(ident((CANDIDATE/'candidate-v2/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Exact host-only successor')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff((PARENT.parent/n).read_text().splitlines(True),raw.decode().splitlines(True),fromfile='unlaunched-v1/'+n,tofile='v2/'+n)) for n,raw in made.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_SOURCE_ONLY',parent=ident(PARENT.read_bytes()),
        candidate_manifest_sha256=CANDIDATE_SHA,outputs={n:ident(v) for n,v in made.items()},logical_PE_coverage_proven=False,compiler_calls=0,network_connections=0),f,indent=2)
if __name__=='__main__':generate()
