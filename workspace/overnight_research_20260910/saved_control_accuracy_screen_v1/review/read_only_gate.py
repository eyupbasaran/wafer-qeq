"""Independent custody-only gate; no memberships loaded, preparation or solve."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PARTITION=ROOT.parent/'standard_partition_screen_v2'


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)


def main():
    out=HERE/'independent-read-only-v1';out.mkdir()
    custody_path=ROOT/'parent-custody-v1/custody.json'
    custody=json.loads(custody_path.read_bytes())
    require(custody['schema']=='saved-control-partial-partition-custody-v1' and custody['standard_partition_comparison_complete'] is False,'Partial-only custody')
    require(custody['parent_seal_source_sha256']==digest(ROOT/'seal_parent_custody.py'),'Parent seal source identity')
    for rel,spec in custody['files'].items():
        path=PARTITION/rel
        require(path.resolve().is_relative_to(PARTITION.resolve()) and path.is_file() and not path.is_symlink(),'Custody path')
        require(path.stat().st_size==spec['bytes'] and digest(path)==spec['sha256'],'Custody file '+rel)
    for name in ('solver_core.py','placement.py'):
        require((ROOT/name).read_bytes()==(ROOT.parent/'standard_partition_solver_v1'/name).read_bytes(),'Unchanged reviewed '+name)
    sys.path.insert(0,str(ROOT))
    spec=importlib.util.spec_from_file_location('saved_scope_read_only_inputs',ROOT/'inputs.py')
    inp=importlib.util.module_from_spec(spec);spec.loader.exec_module(inp)
    # Only the tiny JSON ledger is evaluated. Do not call any source/graph loader.
    operation=json.loads((PARTITION/'device-evidence-v1/operation.json').read_bytes())
    audit=json.loads((PARTITION/'review/actual-partial-audit-v1/result.json').read_bytes())
    cases,spent=inp.partial_ledger(operation,audit)
    require(len(cases)==6 and spent==126.38024930197571,'Original adverse ledger and spent time')
    require(all(c['eligible_for_saved_control_screen'] is False and c['solver_status']=='NO_METIS_GROUP_SOLVE' for c in cases),'No METIS solve eligibility')
    require(inp.SAVED_CASE_IDS==('jacobi','identity_r3','atom_morton_r3','strength_greedy_r3'),'Exact four saved cases')
    prior=json.loads((ROOT/'tests-scope-v1/result.json').read_bytes())
    require(prior['status']=='PASS' and prior['tests']==14 and prior['actual_source_preparations']==prior['actual_source_trajectories']==prior['actual_metis_calls']==0,'Existing fake test scope')
    for name,pin in prior['source_hashes'].items():require(digest(ROOT/name)==pin,'Tested final source '+name)
    result={'status':'PASS_INDEPENDENT_SAVED_CONTROL_SOURCE_CUSTODY_GATE','custody_sha256':digest(custody_path),
            'authenticated_files':len(custody['files']),'partition_case_wall_seconds':spent,
            'shared_remaining_seconds':900-spent,'maximum_new_timeout_allowance_seconds':480,
            'partition_cases':cases,'saved_case_ids':list(inp.SAVED_CASE_IDS),
            'standard_partition_comparison_complete':False,
            'source_hashes':{name:digest(ROOT/name) for name in ('inputs.py','screen.py','solver_core.py','placement.py','seal_parent_custody.py')},
            'scope':'Read-only source review, parent custody hashes and six-case JSON ledger; no NPZ memberships loaded, source preparation, METIS, solver or child process.'}
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='partition_cases'},indent=2))


if __name__=='__main__':main()
