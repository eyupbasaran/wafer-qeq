"""Lossless all-file archive and portable fixed-control census verification."""
import hashlib,json,zipfile,time,sys
from pathlib import Path,PureWindowsPath
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'neutralization_simple_controls_20261001_v1'
ARCHIVE=HERE/'QEq_FIXED_NEUTRALITY_CONTROLS_20261001_CAS.zip'
def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=h)
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,sort_keys=True,allow_nan=False)
def source_name(n):
    if Path(n).is_absolute() or PureWindowsPath(n).is_absolute():
        assert '/site-packages/scipy/' in n
        return 'runtime-sources/scipy/'+n.split('/site-packages/scipy/')[1]
    return 'workspace/'+n
def check(path):
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('MANIFEST.json'));files=m['files'];blobs={x['sha256']:x['bytes'] for x in files.values()}
        assert len(z.namelist())==len(set(z.namelist())) and set(z.namelist())=={'MANIFEST.json'}|{'blobs/'+h for h in blobs}
        for h,size in blobs.items():
            d=hashlib.sha256();count=0
            with z.open('blobs/'+h) as f:
                for b in iter(lambda:f.read(1024**2),b''):d.update(b);count+=len(b)
            assert d.hexdigest()==h and count==size
        root='workspace/'+STUDY.name+'/'
        def rd(name):return json.loads(z.read('blobs/'+files[root+name]['sha256']))
        freeze=rd('FREEZE.json')
        for scope in ('files','references'):
            for name,h in freeze[scope].items():assert files[source_name(name)]['sha256']==h
        assert rd('science-driver-v1/result.json')['status']==rd('audit-driver-v1/result.json')['status']=='COMPLETE'
        summary=rd('SUMMARY.json');assert summary['status']=='COMPLETE_FIXED_CONTROL_CLASSIFICATION'
        rules=['prefix','mean64','first','last','maxabs'];counts={k:dict(endpoints=0,online=0,joint=0,eligible=0,eligible_joint=0) for k in rules}
        seen=set();hcount=0;independent_baselines=0;exact_accepted=0
        shards=[('water',p) for p in range(4)]+[(c,0) for c in ('cho','AuO','FeOH3','ZnOH2')]
        for case,part in shards:
            a=rd(f'audit-{case}-p{part}-v1/result.json');assert a['status']=='PASS_RECONSTRUCTION_AND_CLASSIFICATION';audit={(r['arm'],r['step']):r for r in a['endpoints']}
            t=rd(f'evidence-{case}-p{part}-v1/terminal.json');assert t['status']=='COMPLETE';assert len(audit)==len(t['records'])==(25 if case=='water' else 80)
            for cap in (f'capture-{case}-p{part}-v1/result.json',f'audit-capture-{case}-p{part}-v1/result.json'):
                r=rd(cap);assert r['passed'] and r['known_terminated']
            for e in t['records']:
                assert files[root+e['path']]['sha256']==e['sha256'];r=rd(e['path']);key=(case,r['arm'],r['step']);assert key not in seen;seen.add(key)
                assert files[root+e['path'].rsplit('/',1)[0]+'/arrays.npz']['sha256']==r['arrays_sha256']
                assert files['workspace/'+r['parent_record']]['sha256']==r['parent_record_sha256']
                ar=audit[(r['arm'],r['step'])];independent_baselines+=ar['baseline_quality']['joint_pass'];hcount+=r['H_products']
                assert [x['rule'] for x in r['rules']]==[x['rule'] for x in ar['rules']]==rules
                for w,v in zip(r['rules'],ar['rules']):
                    assert w['status']==v['status'] and w['eligible']==ar['eligible']==r['eligible']
                    assert v['online_accepted']==bool(w['gate'] and w['gate']['accepted'])
                    assert v['joint_pass']==bool(v['online_accepted'] and v['quality'] and v['quality']['joint_pass'])
                    if v['joint_pass']:assert v['exact']['exact_neutrality_pass'];exact_accepted+=1
                    c=counts[w['rule']];c['endpoints']+=1;c['online']+=v['online_accepted'];c['joint']+=v['joint_pass'];c['eligible']+=ar['eligible'];c['eligible_joint']+=ar['eligible'] and v['joint_pass']
        assert len(seen)==420 and counts==summary['totals'] and hcount==summary['H_products']==520
        assert independent_baselines==420 and exact_accepted==2025
    return dict(status='PASS_CAS_ALL420_FIXED_CONTROL_CLASSIFICATIONS',logical_files=len(files),unique_blobs=len(blobs),endpoints=420,rule_endpoints=2100,
        H_products=hcount,independent_baselines_pass=independent_baselines,byte_lossless=True,full_library_recurrence_replayed=False,new_H_products_independently_bitwise_recomputed=False)
def main():
    start=time.monotonic();paths={}
    def add(p):
        assert p.is_file() and not p.is_symlink() and p.suffix not in ('.pem','.pyc','.dpapi')
        paths['workspace/'+p.relative_to(ROOT).as_posix()]=p
    for p in STUDY.rglob('*'):
        if p.is_file():add(p)
    f=json.loads((STUDY/'FREEZE.json').read_bytes())
    for scope in ('files','references'):
        for name,h in f[scope].items():
            p=ROOT/name;assert ident(p)['sha256']==h
            if p.is_relative_to(ROOT):add(p)
            else:paths[source_name(name)]=p
    old=ROOT/'controller_lifecycle_publication_20261001_v1'
    for n in ('restore.py','qualify_restore.py','RESTORE_QUALIFICATION.json'):add(old/n)
    for d in ('restore-check-capture-v1','restore-qualification-v1'):
        for p in (old/d).rglob('*'):
            if p.is_file():add(p)
    context=ROOT/'controller_lifecycle_intervention_20261001_v1'
    for n in ('RELATED_WORK_SCREEN.md','RELATED_WORK_SOURCES.json','CLOCK_QUALIFICATION.json','NEXT_GATE.md'):add(context/n)
    for p in HERE.glob('*'):
        if p.suffix in ('.py','.md','.json'):add(p)
    pins={n:ident(p) for n,p in paths.items()};unique={}
    for n,p in paths.items():unique.setdefault(pins[n]['sha256'],p)
    save(HERE/'MANIFEST.json',dict(schema='qeq-lossless-content-addressed-archive-v1',files=pins,
        member_rule='Each original path maps to blobs/<sha256>; repeated bytes are stored once, no paths or numerical precision discarded.',
        scope='All fixed-control records and preparation attempts, all420 matching parent raw traces/records, frozen solver sources/inputs and separate references; no historical factor evidence not used in this checkpoint diagnostic.',
        dependencies=['research-controller-release-qualification-2026-10-01'],utc=datetime.now(timezone.utc).isoformat()))
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
        for h,p in unique.items():
            assert time.monotonic()-start<150,'Archive creation bound'
            z.write(p,'blobs/'+h,compress_type=zipfile.ZIP_STORED if p.suffix in ('.npz','.wqeq') else zipfile.ZIP_DEFLATED)
    assert ARCHIVE.stat().st_size<2_000_000_000
    result=check(ARCHIVE);save(HERE/'ARCHIVE_VERIFICATION.json',result)
    save(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(ARCHIVE),identity=ident(ARCHIVE),manifest_identity=ident(HERE/'MANIFEST.json'),logical_bytes=sum(x['bytes'] for x in pins.values()),unique_bytes=sum(ident(p)['bytes'] for p in unique.values())))
    print(json.dumps(result),flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:assert len(sys.argv)==3 and sys.argv[1]=='check';print(json.dumps(check(Path(sys.argv[2]))))
    else:main()
