"""Lossless complete integration archive and portable custody/census checker."""
import hashlib,json,zipfile,time,sys
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'certified_gate_integration_20261001_v1'
ARCHIVE=HERE/'QEq_CERTIFIED_GATE_INTEGRATION_20261001_CAS.zip'
def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=h)
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,sort_keys=True,allow_nan=False)
def check(path):
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('MANIFEST.json'));files=m['files'];blobs={v['sha256']:v['bytes'] for v in files.values()}
        assert len(z.namelist())==len(set(z.namelist())) and set(z.namelist())=={'MANIFEST.json'}|{'blobs/'+h for h in blobs}
        for h,size in blobs.items():
            d=hashlib.sha256();count=0
            with z.open('blobs/'+h) as f:
                for b in iter(lambda:f.read(1024**2),b''):d.update(b);count+=len(b)
            assert d.hexdigest()==h and count==size
        root='workspace/'+STUDY.name+'/'
        def rd(n):return json.loads(z.read('blobs/'+files[root+n]['sha256']))
        freeze=rd('FREEZE.json')
        for group in ('files','references','parent_evidence'):
            for rel,h in freeze[group].items():assert files[m['frozen_paths'][rel]]['sha256']==h
        assert rd('campaign-driver-v1/result.json')['status']==rd('audit-driver-v1/result.json')['status']=='COMPLETE'
        quality={};seen={};cases=('water','cho','AuO','FeOH3','ZnOH2');policies=('legacy','certified')
        for policy in policies:
            for case in cases:
                for part in (range(2) if case=='water' else range(1)):
                    a=rd(f'audit-{policy}-{case}-p{part}-v1/result.json');assert a['status']=='PASS_ALL_SELECTED_ENDPOINTS' and not a['failed_endpoints']
                    cap=rd(f'audit-capture-{policy}-{case}-p{part}/result.json');assert cap['passed'] and cap['known_terminated']
                    for e in a['endpoints']:
                        key=(policy,case,e['arm'],e['step']);assert key not in quality and e['joint_pass'];quality[key]=e
                cap=rd(f'capture-{policy}-{case}-r0/result.json');assert cap['passed'] and cap['known_terminated']
                prefix=policy+'/evidence-v1/';term=rd(prefix+f'{case}-r0/terminal.json');assert term['status']=='COMPLETE' and term['record_count']==(100 if case=='water' else 80)
                assert term['freeze_sha256']==files[root+'FREEZE.json']['sha256']
                for entry in term['frames']:
                    name=prefix+entry['result_path'];assert files[root+name]['sha256']==entry['result_sha256'];r=rd(name);key=(policy,case,r['arm'],r['step'])
                    assert key not in seen and r['status']=='ONLINE_CANDIDATE_RETURNED' and r['reference_reads']==0
                    assert files[root+prefix+r['trace_path']]['sha256']==r['trace_sha256']
                    if r['factor_path']:assert files[root+prefix+r['factor_path']]['sha256']==r['factor_sha256']
                    assert r['total_H']==r['stop']['H64']+r['counts']['H32_checkpoint']
                    seen[key]=r
        summary=rd('SUMMARY.json');assert summary['status']=='PASS_ALL840_FIXED_START_INTEGRATION' and len(seen)==len(quality)==840 and set(seen)==set(quality)
        assert summary['independently_accepted']==summary['exact_neutrality_final_checks']==840
        assert summary['legacy_exact_arrays']==4536 and summary['paired_shared_exact_arrays']==4116 and not summary['shared_trace_divergences']
        assert len(summary['changed_endpoints'])==20 and summary['certificate_branches']=={'fast_accept':420}
        for item in summary['paired_records']:
            for policy in policies:
                r=seen[(policy,item['case'],item['arm'],item['step'])]
                assert r['total_H']==item[policy+'_H'] and r['neutrality_corrections']==item[policy+'_corrections'] and r['updates']==item[policy+'_updates']
        assert len(summary['paired_records'])==420
        assert sum(r['neutrality_corrections'] for k,r in seen.items() if k[0]=='legacy')==20
        assert sum(r['neutrality_corrections'] for k,r in seen.items() if k[0]=='certified')==0
    return dict(status='PASS_CAS_ALL840_FIXED_START_INTEGRATION',logical_files=len(files),unique_blobs=len(blobs),accepted_endpoints=840,paired_endpoints=420,avoided_corrections=20,avoided_H=20,byte_lossless=True,scope='All blobs, frozen dependencies and complete record/audit census; no fresh interval/recurrence replay')
def main():
    start=time.monotonic();paths={};frozen_paths={}
    def add(p):
        assert p.is_file() and not p.is_symlink() and p.suffix not in ('.pem','.pyc','.dpapi')
        try:name='workspace/'+p.relative_to(ROOT).as_posix()
        except ValueError:name='runtime-sources/'+ident(p)['sha256']+'/'+p.name
        assert name not in paths or paths[name]==p;paths[name]=p;return name
    for p in STUDY.rglob('*'):
        if p.is_file():add(p)
    f=json.loads((STUDY/'FREEZE.json').read_bytes())
    for group in ('files','references','parent_evidence'):
        for rel,h in f[group].items():
            p=ROOT/rel;assert ident(p)['sha256']==h;frozen_paths[rel]=add(p)
    for n in ('PROTOCOL.md','CORRECTNESS.md','RESULT.md','README.md','SUMMARY.json','QUALIFICATION.json'):
        add(ROOT/'certified_neutrality_filter_20261001_v1'/n)
    observer=ROOT/'research_noon_20261001_v1';add(observer/'observe_certified_v8.py')
    for p in (observer/'vm-census-certified-v8').rglob('*'):
        if p.is_file():add(p)
    for p in HERE.glob('*'):
        if p.suffix in ('.py','.md','.json'):add(p)
    pins={n:ident(p) for n,p in paths.items()};unique={}
    for n,p in paths.items():unique.setdefault(pins[n]['sha256'],p)
    save(HERE/'MANIFEST.json',dict(schema='qeq-lossless-content-addressed-archive-v1',files=pins,frozen_paths=frozen_paths,member_rule='All original logical paths map to blobs/<sha256>; identical bytes stored once.',scope='Entire integration study, all frozen solver sources/inputs/references,420 complete parent records/traces, qualified predicate proof and fresh read-only VM census.',dependencies=['research-certified-neutrality-filter-2026-10-01','research-controller-release-qualification-2026-10-01'],utc=datetime.now(timezone.utc).isoformat()))
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
        for h,p in unique.items():
            assert time.monotonic()-start<150,'Archive bound';z.write(p,'blobs/'+h,compress_type=zipfile.ZIP_STORED if p.suffix=='.npz' else zipfile.ZIP_DEFLATED)
    assert ARCHIVE.stat().st_size<2_000_000_000
    save(HERE/'ARCHIVE_VERIFICATION.json',check(ARCHIVE))
    save(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(ARCHIVE),identity=ident(ARCHIVE),manifest_identity=ident(HERE/'MANIFEST.json'),logical_bytes=sum(x['bytes'] for x in pins.values()),unique_bytes=sum(ident(p)['bytes'] for p in unique.values())))
    print(json.dumps(check(ARCHIVE)),flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:assert len(sys.argv)==3 and sys.argv[1]=='check';print(json.dumps(check(Path(sys.argv[2]))))
    else:main()
