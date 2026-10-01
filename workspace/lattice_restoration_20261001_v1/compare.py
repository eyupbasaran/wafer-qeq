"""Reconcile all restored rechecks and verify snapshot immutability."""
from pathlib import Path
import hashlib,json,time
HERE=Path(__file__).resolve().parent;DEST=HERE/'restored';ROOT=DEST/'workspace'
START=time.monotonic()
assert time.time()+180+180+600<1790845200,'Comparison/publication/closure must fit'
def rd(p):return json.loads(p.read_bytes())
def digest(p):
    assert time.monotonic()-START<165
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def without_wall(v):return {k:value for k,value in v.items() if k!='wall_seconds'}
def main():
    for mode in ('restore','custody','reconcile','component','qualification'):
        c=rd(HERE/(mode+'-capture-v1/result.json'));assert c['passed'] and c['known_terminated'] and c['returncode']==0
    original=rd(ROOT/'lattice_solver_integration_20261001_v1/SUMMARY.json');replay=rd(HERE/'REPLAY_SUMMARY.json')
    assert without_wall(original)==without_wall(replay)
    assert replay['independently_accepted']==replay['exact_neutrality_final_checks']==840
    assert replay['legacy_exact_arrays']==replay['interval_equivalent_arrays']==4536
    component=0
    for part in range(4):
        a=rd(ROOT/f'lattice_exact_filter_20261001_v1/audit-p{part}-v1/result.json');b=rd(HERE/f'component-p{part}/result.json')
        assert a['status']==b['status']=='PASS_ALL_SELECTED_VECTORS' and without_wall(a)==without_wall(b)
        component+=len(b['vectors'])
    assert component==1828
    a=rd(ROOT/'lattice_exact_filter_20261001_v1/QUALIFICATION.json');b=rd(HERE/'REPLAY_QUALIFICATION.json')
    assert without_wall(a)==without_wall(b)
    assert b['invalid_refusals']==7 and b['corruption_refusals']==5
    accesses={}
    for mode in ('reconcile','component','qualification'):
        a=rd(HERE/('ACCESS_'+mode+'.json'));assert a['status']=='PASS_RESTORED_ONLY_ACCESS' and a['original_workspace_reads']==a['new_solves']==a['new_H']==0
        accesses[mode]=dict(paths=len(a['restored_paths_read']),wall_seconds=a['wall_seconds'])
    m=rd(DEST/'MANIFEST.json');actual={p.relative_to(DEST).as_posix() for p in DEST.rglob('*') if p.is_file()}
    assert actual==set(m['files'])|{'MANIFEST.json'}
    for name,pin in m['files'].items():
        p=DEST/name;assert p.stat().st_size==pin['bytes'] and digest(p)==pin['sha256']
    assert digest(DEST/'MANIFEST.json')=='a942a48779db5eaa022a93304eb102945e05b3efbdbcaacc48a0fdc107eac181'
    result=dict(status='PASS_COMPLETE_LOCAL_RESTORATION_AND_RECHECK',restored_files=len(m['files']),restored_bytes=sum(p['bytes'] for p in m['files'].values()),reconciled_solver_endpoints=840,recomputed_exact_final_neutrality=840,recompared_legacy_arrays=4536,recompared_certified_arrays=4536,rechecked_component_vectors=component,synthetic_fixtures=len(b['fixtures']),transition_probes=len(b['transition_probes']),invalid_refusals=b['invalid_refusals'],corruption_refusals=b['corruption_refusals'],all_nonwall_results_identical=True,restored_snapshot_unchanged=True,accesses=accesses,new_solves=0,new_H=0,external_replication=False,fresh_runtime_installation=False,full_solver_recurrence_replayed=False,scope='Complete local archive restoration; original solver reconciliation and all component arithmetic rechecks from restored scientific data, same installed runtime',wall_seconds=time.monotonic()-START)
    with (HERE/'RESULT.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
