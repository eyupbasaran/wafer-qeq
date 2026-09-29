"""Fixed three-input host arithmetic screen for the frozen full-row baseline."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PARENT=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/compensation_local_v1/model.py'
PARENT_SHA='a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'
CANDIDATE=HERE.parent/'source_tools/candidate-v1'
CANDIDATE_SHA='3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98'

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def parent():
    raw=PARENT.read_bytes();need(ident(raw)['sha256']==PARENT_SHA,'Frozen separately rounded FP32 primitives')
    s=importlib.util.spec_from_file_location('fullrow_primitives',PARENT)
    p=importlib.util.module_from_spec(s);exec(compile(raw,str(PARENT),'exec'),p.__dict__);return p
def fullrow(p,h,q):
    partials,counts=p.local_partials(h,q,'neumaier',False,width=1,band=h.shape[1])
    need(partials.shape==(h.shape[0],1) and counts.shape==partials.shape,'One complete row partial')
    return partials[:,0].copy(),counts[:,0].copy()
def main():
    start=time.monotonic();p=parent();screen=p.load_screen()
    import numpy as np
    output=HERE/'result-v1';need(not output.exists(),'One exclusive arithmetic screen')
    test=json.loads((HERE/'tests-v1/result.json').read_bytes())
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Synthetic tests passed')
    raw=(CANDIDATE/'manifest.json').read_bytes();need(ident(raw)['sha256']==CANDIDATE_SHA,'Frozen full-row source candidate')
    candidate=json.loads(raw)
    for name,pin in candidate['sources'].items():need(ident((CANDIDATE/'source'/name).read_bytes())==pin,'Frozen generated source '+name)
    dependencies={n:ident((HERE/n).read_bytes()) for n in ('run.py','test_run.py','PROTOCOL.md','tests-v1/result.json')}
    problem=screen.load_problem(check_coefficients=True)
    h=problem['h'][problem['p'],:][:,problem['p']].tocsr();h.sort_indices()
    need(h.shape==(3000,3000) and h.nnz==1259670,'Same represented full problem')
    need(list(screen.STEPS)==[48,54,55],'Exactly three prespecified saved inputs')
    output.mkdir()
    screen.write_json(output/'intent.json',dict(source_hashes=dependencies,candidate_manifest_sha256=CANDIDATE_SHA,
        parent_sha256=PARENT_SHA,numerical_auditor_sha256=p.SCREEN_SHA,source_identities=problem['source_identities'],
        checkpoint_updates=list(screen.STEPS),scientific_products=3,automatic_retry=False,
        native_execution=False,cooperative_seconds=105,outer_seconds=120))
    products=[];counts=None
    for i in range(3):
        value,census=fullrow(p,h,problem['q'][i]);products.append(value)
        need(np.array_equal(census,np.diff(h.indptr)),'Every row coefficient exactly once')
        if counts is None:counts=census
        need(np.array_equal(counts,census),'Input-independent row counts')
        need(time.monotonic()-start<105,'Fixed cooperative time cap')
    product=np.asarray(products,dtype='f4')
    audit=screen.audit_arrays(problem,np.asarray(screen.STEPS,dtype='<i4'),product)
    for name,pin in dependencies.items():need(ident((HERE/name).read_bytes())==pin,'Local screen sources unchanged')
    screen.write_archive(output/'products.npz',dict(checkpoint_updates=np.asarray(screen.STEPS,dtype='<i4'),hq_permuted=product))
    result=dict(status='PASS_FULLROW_HOST_ACCURACY_SCREEN_ONLY' if audit['all_cases_pass_screen'] else 'COMPLETE_FULLROW_HOST_SCREEN_NOT_ACCEPTED',
        all_three_pass_screen=audit['all_cases_pass_screen'],audit=audit,thresholds=screen.thresholds(),
        products_identity=ident((output/'products.npz').read_bytes()),source_hashes=dependencies,candidate_manifest_sha256=CANDIDATE_SHA,
        parent_sha256=PARENT_SHA,numerical_auditor_sha256=p.SCREEN_SHA,source_identities=problem['source_identities'],
        row_counts=dict(total=int(counts.sum()),minimum=int(counts.min()),maximum=int(counts.max())),
        native_execution=False,communication_verified=False,compiled_fit_proven=False,performance_claimed=False,full_solver_qualified=False,
        elapsed_seconds_operational=time.monotonic()-start)
    screen.write_json(output/'result.json',result)
    print(json.dumps(dict(status=result['status'],cases=audit['cases']),indent=2))

if __name__=='__main__':main()
