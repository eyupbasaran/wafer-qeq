"""Lossless full own-history evidence and complete failed prospective source archive."""
import hashlib,json,zipfile,time,sys
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;STUDY=ROOT/'certified_own_history_20261001_v1'
ARCHIVE=HERE/'QEq_CERTIFIED_OWN_HISTORY_20261001_CAS.zip'
def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=h)
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,sort_keys=True,allow_nan=False)
def check(path):
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('MANIFEST.json'));files=m['files'];blobs={p['sha256']:p['bytes'] for p in files.values()}
        assert len(z.namelist())==len(set(z.namelist())) and set(z.namelist())=={'MANIFEST.json'}|{'blobs/'+h for h in blobs}
        for h,size in blobs.items():
            d=hashlib.sha256();count=0
            with z.open('blobs/'+h) as f:
                for b in iter(lambda:f.read(1024**2),b''):d.update(b);count+=len(b)
            assert d.hexdigest()==h and count==size
        prefix='workspace/'+STUDY.name+'/'
        def rd(n,root=prefix):return json.loads(z.read('blobs/'+files[root+n]['sha256']))
        freeze=rd('FREEZE.json')
        for group in ('files','references','parent_evidence'):
            for rel,h in freeze[group].items():assert files[m['frozen_paths'][rel]]['sha256']==h
        assert rd('campaign-driver-v1/result.json')['status']==rd('audit-driver-v1/result.json')['status']=='COMPLETE'
        quality={};seen={}
        for policy in ('legacy','certified'):
            for case in ('water','cho','AuO','FeOH3','ZnOH2'):
                for part in (range(2) if case=='water' else range(1)):
                    a=rd(f'audit-{policy}-{case}-p{part}-v1/result.json');assert a['status']=='PASS_ALL_SELECTED_ENDPOINTS' and not a['failed_endpoints']
                    cap=rd(f'audit-capture-{policy}-{case}-p{part}/result.json');assert cap['passed'] and cap['known_terminated']
                    for e in a['endpoints']:
                        key=(policy,case,e['repeat'],e['arm'],e['step']);assert key not in quality and e['joint_pass'];quality[key]=e
                for rep in range(1):
                    cap=rd(f'capture-{policy}-{case}-r{rep}/result.json');assert cap['passed'] and cap['known_terminated']
                    p=policy+'/evidence-v1/';t=rd(p+f'{case}-r{rep}/terminal.json');assert t['status']=='COMPLETE' and t['record_count']==(100 if case=='water' else 80)
                    assert t['freeze_sha256']==files[prefix+'FREEZE.json']['sha256']
                    for entry in t['frames']:
                        name=p+entry['result_path'];assert files[prefix+name]['sha256']==entry['result_sha256'];r=rd(name)
                        key=(policy,case,rep,r['arm'],r['step']);assert key not in seen and r['status']=='ONLINE_CANDIDATE_RETURNED' and r['reference_reads']==0
                        assert files[prefix+p+r['trace_path']]['sha256']==r['trace_sha256']
                        if r['factor_path']:assert files[prefix+p+r['factor_path']]['sha256']==r['factor_sha256']
                        assert r['total_H']==r['stop']['H64']+r['counts']['H32_checkpoint'];seen[key]=r
        s=rd('SUMMARY.json');assert s['status']=='PASS_ALL840_OWN_HISTORY_ENDPOINTS' and len(seen)==len(quality)==840 and set(seen)==set(quality)
        assert s['independently_accepted']==s['exact_neutrality_final_checks']==840 and len(s['paired_records'])==420
        for pair in s['paired_records']:
            for policy in ('legacy','certified'):
                r=seen[policy,pair['case'],pair['repeat'],pair['arm'],pair['step']]
                assert r['total_H']==pair[policy+'_H'] and r['neutrality_corrections']==pair[policy+'_corrections'] and r['updates']==pair[policy+'_updates']
        prop=rd('PROPAGATION.json')
        assert prop['status']=='PASS_COMPLETE_DESCRIPTIVE_PROPAGATION_COMPARISON' and len(prop['rows'])==420 and len(prop['groups'])==25 and prop['new_solves']==0
        for rel,h in prop['sources'].items():assert files['workspace/'+rel]['sha256']==h
        pseen=set()
        for row in prop['rows']:
            key=(row['case'],row['arm'],row['step']);assert key not in pseen;pseen.add(key)
            for policy,col in (('legacy','legacy'),('certified','own_certified')):
                r=seen[policy,row['case'],0,row['arm'],row['step']]
                for field,rfield in (('H','total_H'),('updates','updates'),('corrections','neutrality_corrections')):assert row[col+'_'+field]==r[rfield]
        failure=rd('SOURCE_FAILURE_AUDIT.json','workspace/prospective_neutrality_20261001_v1/')
        assert failure['status']=='PASS_PRESERVED_TERMINAL_RESOURCE_FAILURE' and failure['new_candidate_endpoints']==0 and failure['dispatched_source_children']==2
        root='workspace/prospective_chemistry_sources_20261001_v1/runs-v1/AuO/retrieval-v1/retrieved/'
        receipt=rd('retrieval-manifest.json',root)
        assert files[root+'retrieval-manifest.json']['sha256']==failure['receipt_sha256']
        for n,pin in receipt['files'].items():assert files[root+n]==pin
    return dict(status='PASS_CAS840_OWN_HISTORY_AND_PRESERVED_SOURCE_FAILURE',logical_files=len(files),unique_blobs=len(blobs),accepted_endpoints=840,paired_endpoints=420,failed_source_children=2,new_seed_candidate_endpoints=0,byte_lossless=True,scope='All blobs, frozen inputs and full audit/record census plus failed-source custody; no fresh arithmetic or recurrence replay')
def main():
    start=time.monotonic();paths={};frozen_paths={}
    def add(p):
        assert p.is_file() and not p.is_symlink() and p.suffix not in ('.pem','.pyc','.dpapi')
        try:name='workspace/'+p.relative_to(ROOT).as_posix()
        except ValueError:name='runtime-sources/'+ident(p)['sha256']+'/'+p.name
        assert name not in paths or paths[name]==p;paths[name]=p;return name
    for tree in (STUDY,ROOT/'prospective_neutrality_20261001_v1',ROOT/'prospective_chemistry_sources_20261001_v1'):
        for p in tree.rglob('*'):
            if p.is_file():add(p)
    f=json.loads((STUDY/'FREEZE.json').read_bytes())
    for group in ('files','references','parent_evidence'):
        for rel,h in f[group].items():
            p=ROOT/rel;assert ident(p)['sha256']==h;frozen_paths[rel]=add(p)
    # The post-terminal propagation comparison also reads the full prior
    # fixed-start traces. Include every source, not just its derived table.
    propagation=json.loads((STUDY/'PROPAGATION.json').read_bytes())
    assert propagation['status']=='PASS_COMPLETE_DESCRIPTIVE_PROPAGATION_COMPARISON'
    for rel,h in propagation['sources'].items():
        p=ROOT/rel;assert ident(p)['sha256']==h;add(p)
    for n in ('PROTOCOL.md','CORRECTNESS.md','RESULT.md','README.md','SUMMARY.json','QUALIFICATION.json'):add(ROOT/'certified_neutrality_filter_20261001_v1'/n)
    for n in ('SUMMARY.json','METHOD_COSTS.json','RESULT.md','PROTOCOL.md'):
        add(ROOT/'certified_gate_timing_20261001_v1'/n)
    observer=ROOT/'research_noon_20261001_v1'
    for v in (9,10):
        add(observer/f'observe_prospective_v{v}.py')
        for p in (observer/f'vm-census-prospective-v{v}').rglob('*'):
            if p.is_file():add(p)
    for p in HERE.glob('*'):
        if p.suffix in ('.py','.md','.json'):add(p)
    pins={n:ident(p) for n,p in paths.items()};unique={}
    for n,p in paths.items():unique.setdefault(pins[n]['sha256'],p)
    save(HERE/'MANIFEST.json',dict(schema='qeq-lossless-content-addressed-archive-v1',files=pins,frozen_paths=frozen_paths,member_rule='Original logical paths map to blobs/<sha256>; identical bytes stored once',scope='Entire own-history propagation study, full failed prospective source and preparation, all frozen dependencies/inputs/references,420 complete historical record/trace pairs and both VM observations',dependencies=['research-certified-gate-timing-2026-10-01','research-certified-gate-integration-2026-10-01','research-certified-neutrality-filter-2026-10-01'],utc=datetime.now(timezone.utc).isoformat()))
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
        for h,p in unique.items():
            assert time.monotonic()-start<150,'Archive bound';z.write(p,'blobs/'+h,compress_type=zipfile.ZIP_STORED if p.suffix=='.npz' else zipfile.ZIP_DEFLATED)
    assert ARCHIVE.stat().st_size<2_000_000_000
    result=check(ARCHIVE);save(HERE/'ARCHIVE_VERIFICATION.json',result)
    save(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(ARCHIVE),identity=ident(ARCHIVE),manifest_identity=ident(HERE/'MANIFEST.json'),logical_bytes=sum(x['bytes'] for x in pins.values()),unique_bytes=sum(ident(p)['bytes'] for p in unique.values())))
    print(json.dumps(result),flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:assert len(sys.argv)==3 and sys.argv[1]=='check';print(json.dumps(check(Path(sys.argv[2]))))
    else:main()
