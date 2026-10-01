"""Adapt the exact own-history harness; change only certified predicate/checker."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OLD=ROOT/'certified_own_history_20261001_v1'
def put(n,s):
    with (HERE/n).open('x',encoding='utf8') as f:f.write(s)
def change(s,a,b):
    assert s.count(a)==1,(a[:90],s.count(a));return s.replace(a,b)
for n in ('telemetry.py','io_contract.py','repair_audit.py','campaign.py','common.py'):
    s=(OLD/n).read_text()
    if n=='common.py':s+="\n# Stable dependency names required by the frozen lattice predicate/checker.\nimport numpy as np\nOLD=ROOT/'certified_neutrality_filter_20261001_v1'\n"
    put(n,s)
for n in ('engines.py','audit.py','qualify.py'):
    s=(OLD/n).read_text().replace("ROOT/'certified_neutrality_filter_20261001_v1/candidate.py'","ROOT/'lattice_exact_filter_20261001_v1/candidate.py'").replace("ROOT/'certified_neutrality_filter_20261001_v1/checker.py'","ROOT/'lattice_exact_filter_20261001_v1/checker.py'")
    if n=='audit.py':s=change(s,'time.perf_counter()-start<150','time.perf_counter()-start<70')
    put(n,s)
s=(OLD/'driver.py').read_text();s=change(s,'(4440 if mode==\'science\' else 3540)',"(3360 if mode=='science' else 2460)")
s=s.replace("(90 if mode=='science' else 180)",'90').replace("('90' if mode=='science' else '180')","'90'");put('driver.py',s)
s=(OLD/'prepare.py').read_text();s=change(s,'total_seconds()>4440','total_seconds()>3360')
anchor="    need(len(parents)==845,'Five parent terminals and 420 record/trace pairs')"
addition="""
    qualified=ROOT/'lattice_exact_filter_20261001_v1'
    need(read(qualified/'SUMMARY.json')['status']=='PASS_ALL1828_LATTICE_FILTER_DECISIONS','Complete component qualification')
    for p in [*qualified.glob('*.py'),qualified/'PROTOCOL.md',qualified/'CORRECTNESS.md',qualified/'QUALIFICATION.json',qualified/'CODE_FREEZE.json',qualified/'FREEZE.json',qualified/'SUMMARY.json']:
        files[p.relative_to(ROOT).as_posix()]=sha(p)
    prior=ROOT/'certified_own_history_20261001_v1'
    need(read(prior/'SUMMARY.json')['status']=='PASS_ALL840_OWN_HISTORY_ENDPOINTS','Prior interval own-history qualified')
    for p in (prior/'FREEZE.json',prior/'SUMMARY.json'):parents[p.relative_to(ROOT).as_posix()]=sha(p)
    root=prior/'certified/evidence-v1'
    for case in CASES:
        p=root/f'{case}-r0/terminal.json';parents[p.relative_to(ROOT).as_posix()]=sha(p)
        for e in read(p)['frames']:
            rp=root/e['result_path'];need(sha(rp)==e['result_sha256'],'Prior interval record');r=read(rp);tr=root/r['trace_path'];need(sha(tr)==r['trace_sha256'],'Prior interval trace')
            for p in (rp,tr):parents[p.relative_to(ROOT).as_posix()]=sha(p)
"""
s=change(s,anchor,anchor+'\n'+addition);s=change(s,"schema='certified-own-history-integration-v1'","schema='lattice-exact-own-history-integration-v1'");put('prepare.py',s)
s=(OLD/'reconcile.py').read_text();s=s.replace('PASS_ALL840_OWN_HISTORY_ENDPOINTS','PASS_ALL840_LATTICE_SOLVER_ENDPOINTS')
anchor='    cases=[]'
addition="""
    prior=ROOT/'certified_own_history_20261001_v1/certified/evidence-v1';interval_arrays=0;interval_endpoints=0
    for case in CASES:
        for e in read(prior/f'{case}-r0/terminal.json')['frames']:
            rp=prior/e['result_path'];need(sha(rp)==e['result_sha256'],'Preserved interval record');old=read(rp)
            cur,path=rows['certified',case,0,old['arm'],old['step']]
            for name in count_fields:need(cur[name]==old[name],'Unchanged certified recurrence '+name)
            need([c['decision']['accepted'] for c in cur['neutrality_certificates']]==[c['decision']['accepted'] for c in old['neutrality_certificates']],'Same exact gate decisions')
            with np.load(path,allow_pickle=False) as a,np.load(prior/old['trace_path'],allow_pickle=False) as b:
                ak={n for n in a.files if not n.startswith('cert_')};bk={n for n in b.files if not n.startswith('cert_')};need(ak==bk,'Same complete noncertificate schema')
                for name in ak:need(same(a[name],b[name]),'Bitwise unchanged certified recurrence '+name);interval_arrays+=1
            interval_endpoints+=1
    need(interval_endpoints==420,'Every certified endpoint compared to original interval policy')
"""
s=change(s,anchor,addition+'\n'+anchor)
s=change(s,"independently_accepted=840,","independently_accepted=840,interval_equivalent_endpoints=interval_endpoints,interval_equivalent_arrays=interval_arrays,")
put('reconcile.py',s)
put('GENERATION.json',json.dumps(dict(parent=str(OLD),parent_sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OLD.glob('*.py')},changes=['Replace certified decision and independent checker with qualified exponent-span predicate','Identical legacy engines and own-history recurrence','Prospective 90-second science and audit supervisors;70-second internal bounds','All certified noncertificate arrays must match prior interval own-history outputs','Component dependencies and prior interval evidence frozen'],real_solves=0),indent=2));print('GENERATED_LATTICE_SOLVER')
