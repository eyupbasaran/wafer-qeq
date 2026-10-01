"""Verify all original bytes plus the declared fixture supplement and rechecks."""
from pathlib import Path
import hashlib,json,time
HERE=Path(__file__).resolve().parent;DEST=HERE/'restored';ROOT=DEST/'workspace';START=time.monotonic()
assert time.time()+180+180+600<1790845200
def rd(p):return json.loads(p.read_bytes())
def digest(p):
    assert time.monotonic()-START<165
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def clean(v):return {k:value for k,value in v.items() if k!='wall_seconds'}
def main():
    failed=rd(HERE/'qualification-capture-v1/result.json');assert failed['known_terminated'] and not failed['passed'] and failed['returncode']==1
    for mode in ('restore','custody','reconcile','component','qualification'):
        version=2 if mode=='qualification' else 1
        c=rd(HERE/f'{mode}-capture-v{version}/result.json');assert c['passed'] and c['known_terminated'] and c['returncode']==0
    original=rd(ROOT/'lattice_solver_integration_20261001_v1/SUMMARY.json');replay=rd(HERE/'REPLAY_SUMMARY.json');assert clean(original)==clean(replay)
    assert replay['independently_accepted']==replay['exact_neutrality_final_checks']==840
    assert replay['legacy_exact_arrays']==replay['interval_equivalent_arrays']==4536
    vectors=0
    for part in range(4):
        a=rd(ROOT/f'lattice_exact_filter_20261001_v1/audit-p{part}-v1/result.json');b=rd(HERE/f'component-p{part}/result.json')
        assert a['status']==b['status']=='PASS_ALL_SELECTED_VECTORS' and clean(a)==clean(b);vectors+=len(b['vectors'])
    assert vectors==1828
    a=rd(ROOT/'lattice_exact_filter_20261001_v1/QUALIFICATION.json');b=rd(HERE/'REPLAY_QUALIFICATION.json');assert clean(a)==clean(b)
    assert b['invalid_refusals']==7 and b['corruption_refusals']==5
    accesses={}
    for mode in ('reconcile','component','qualification'):
        a=rd(HERE/('ACCESS_'+mode+'.json'));assert a['status']=='PASS_RESTORED_ONLY_ACCESS' and a['original_workspace_reads']==a['new_solves']==a['new_H']==0
        accesses[mode]=dict(paths=len(a['restored_paths_read']),wall_seconds=a['wall_seconds'])
    m=rd(DEST/'MANIFEST.json');s=rd(HERE/'SUPPLEMENT.json');actual={p.relative_to(DEST).as_posix() for p in DEST.rglob('*') if p.is_file()}
    assert actual==set(m['files'])|{'MANIFEST.json',s['name']}
    for name,pin in m['files'].items():
        p=DEST/name;assert p.stat().st_size==pin['bytes'] and digest(p)==pin['sha256']
    assert digest(DEST/'MANIFEST.json')=='a942a48779db5eaa022a93304eb102945e05b3efbdbcaacc48a0fdc107eac181'
    assert digest(DEST/s['name'])==s['sha256'] and (DEST/s['name']).stat().st_size==s['bytes']
    result=dict(status='PASS_RESTORATION_WITH_EXPLICIT_QUALIFICATION_SUPPLEMENT',original_restored_files=len(m['files']),original_restored_bytes=sum(p['bytes'] for p in m['files'].values()),additional_fixture_files=1,additional_fixture_bytes=s['bytes'],reconciled_solver_endpoints=840,recomputed_exact_final_neutrality=840,recompared_legacy_arrays=4536,recompared_certified_arrays=4536,rechecked_component_vectors=vectors,synthetic_fixtures=len(b['fixtures']),transition_probes=len(b['transition_probes']),invalid_refusals=b['invalid_refusals'],corruption_refusals=b['corruption_refusals'],all_nonwall_results_identical=True,all_original_snapshot_files_unchanged=True,accesses=accesses,preserved_failed_qualification=1,new_solves=0,new_H=0,external_replication=False,fresh_runtime_installation=False,full_solver_recurrence_replayed=False,scope='Same-host restored scientific-data rechecks; one declared missing fixture supplement from prior verified Release; all original evidence unchanged',wall_seconds=time.monotonic()-START)
    with (HERE/'RESULT_V2.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
