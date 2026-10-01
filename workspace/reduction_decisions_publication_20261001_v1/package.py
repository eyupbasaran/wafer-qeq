"""Lossless complete evidence archive with portable custody/census checker."""
import hashlib,json,zipfile,time,sys
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'neutrality_reduction_decisions_20261001_v1'
ARCHIVE=HERE/'QEq_UNCHANGED_VECTOR_DECISIONS_20261001_CAS.zip'
def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=h)
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,sort_keys=True,allow_nan=False)
def check(path):
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('MANIFEST.json'));files=m['files'];blobs={v['sha256']:v['bytes'] for v in files.values()}
        assert len(z.namelist())==len(set(z.namelist())) and set(z.namelist())=={'MANIFEST.json'}|{'blobs/'+h for h in blobs}
        for h,n in blobs.items():
            d=hashlib.sha256();size=0
            with z.open('blobs/'+h) as f:
                for b in iter(lambda:f.read(1024**2),b''):d.update(b);size+=len(b)
            assert d.hexdigest()==h and size==n
        root='workspace/'+STUDY.name+'/'
        def rd(n):return json.loads(z.read('blobs/'+files[root+n]['sha256']))
        frozen=rd('FREEZE.json')
        for rel,h in frozen['files'].items():assert files['workspace/'+rel]['sha256']==h
        assert rd('science-driver-v1/result.json')['status']==rd('audit-driver-v1/result.json')['status']=='COMPLETE'
        policies=('numpy32','serial32','kahan32','pairwise32','fsum64','rational')
        counts={p:{k:0 for k in ('TP','TN','FP','FN','invalid')} for p in policies};seen=set();unique=set()
        pins={(x['case'],x['arm'],x['step']):x for x in frozen['endpoints']}
        for case,part in [('water',i) for i in range(4)]+[(c,0) for c in ('cho','AuO','FeOH3','ZnOH2')]:
            science=f'evidence-{case}-p{part}-v1/terminal.json';r=rd(science);a=rd(f'audit-{case}-p{part}-v1/result.json')
            assert r['status']=='COMPLETE' and a['status']=='PASS_INTEGER_REDUCTION_REPLAY'
            assert a['science_sha256']==files[root+science]['sha256']
            assert len(r['records'])==len(a['records'])==(25 if case=='water' else 80)
            for prefix in ('capture','audit-capture'):
                cap=rd(f'{prefix}-{case}-p{part}-v1/result.json');assert cap['passed'] and cap['known_terminated']
            for v,w in zip(r['records'],a['records']):
                key=(v['case'],v['arm'],v['step']);assert key not in seen and key==(w['case'],w['arm'],w['step']);seen.add(key)
                assert v['q_sha256']==w['q_sha256']==pins[key]['q_sha256'];unique.add(v['q_sha256'])
                s=int(w['truth']['sum_units']);l=int(w['truth']['l1_units']);truth=abs(s)*2**24<=l
                assert truth==w['truth']['accepted'] and l-abs(s)*2**24==int(w['truth']['margin_units'])
                assert tuple(v['policies'])==policies
                for p in policies:
                    x=v['policies'][p];label=('TP' if x['accepted'] else 'FN') if truth else ('FP' if x['accepted'] else 'TN')
                    assert w['classifications'][p]==dict(label=label,invalid=x['status']=='INVALID')
                    counts[p][label]+=1;counts[p]['invalid']+=x['status']=='INVALID'
        assert len(seen)==420 and seen==set(pins)
        summary=rd('SUMMARY.json');assert summary['status']=='COMPLETE_UNCHANGED_VECTOR_DECISIONS' and summary['unique_vectors']==len(unique)==171
        for p,c in counts.items():
            expected=dict(c,endpoints=420,exact_positive=c['TP']+c['FN'],exact_negative=c['TN']+c['FP'])
            expected['false_accept_rate']=c['FP']/expected['exact_negative'] if expected['exact_negative'] else None
            expected['false_reject_rate']=c['FN']/expected['exact_positive'] if expected['exact_positive'] else None
            assert summary['totals'][p]==expected
        assert [counts[p]['FN'] for p in policies]==[20,51,0,0,0,0]
        assert summary['new_H_products']==summary['new_charge_vectors']==0
    return dict(status='PASS_CAS_ALL420_REDUCTION_DECISIONS',logical_files=len(files),unique_blobs=len(blobs),endpoints=420,policy_endpoints=2520,unique_vectors=171,byte_lossless=True,
        scope='All file hashes, freeze, census and decision joins; not a new arithmetic replay, solver run or NumPy internal-tree reconstruction')
def main():
    start=time.monotonic();paths={}
    def add(p):
        assert p.is_file() and not p.is_symlink() and p.suffix not in ('.pem','.pyc','.dpapi')
        paths['workspace/'+p.relative_to(ROOT).as_posix()]=p
    for p in STUDY.rglob('*'):
        if p.is_file():add(p)
    for name,h in json.loads((STUDY/'FREEZE.json').read_bytes())['files'].items():
        p=ROOT/name;assert ident(p)['sha256']==h;add(p)
    prior=ROOT/'neutralization_simple_controls_20261001_v1'
    for n in ('RESULT.md','SUMMARY.json','POSTHOC_DIAGNOSIS.json'):add(prior/n)
    for p in prior.glob('audit-*-v1/result.json'):add(p)
    observer=ROOT/'research_noon_20261001_v1'
    for n in ('observe_decisions_v7.py','observe_matched_v3.py','WINDOW.json'):add(observer/n)
    for p in (observer/'vm-census-decisions-v7').rglob('*'):
        if p.is_file():add(p)
    for p in HERE.glob('*'):
        if p.suffix in ('.py','.md','.json'):add(p)
    pins={n:ident(p) for n,p in paths.items()};unique={}
    for n,p in paths.items():unique.setdefault(pins[n]['sha256'],p)
    save(HERE/'MANIFEST.json',dict(schema='qeq-lossless-content-addressed-archive-v1',files=pins,
        member_rule='Original paths map to blobs/<sha256>; identical bytes stored once without loss.',
        scope='All new sources, captures, outcomes and audits; complete420 preserved parent records and raw traces; prior quality audit reports. No matrix or reference required by this diagnostic.',
        dependencies=['research-fixed-neutrality-simple-controls-2026-10-01','research-controller-release-qualification-2026-10-01'],utc=datetime.now(timezone.utc).isoformat()))
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
        for h,p in unique.items():
            assert time.monotonic()-start<150,'Bounded archive creation'
            z.write(p,'blobs/'+h,compress_type=zipfile.ZIP_STORED if p.suffix=='.npz' else zipfile.ZIP_DEFLATED)
    assert ARCHIVE.stat().st_size<2_000_000_000
    result=check(ARCHIVE);save(HERE/'ARCHIVE_VERIFICATION.json',result)
    save(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(ARCHIVE),identity=ident(ARCHIVE),manifest_identity=ident(HERE/'MANIFEST.json'),logical_bytes=sum(x['bytes'] for x in pins.values()),unique_bytes=sum(ident(p)['bytes'] for p in unique.values())))
    print(json.dumps(result),flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:assert len(sys.argv)==3 and sys.argv[1]=='check';print(json.dumps(check(Path(sys.argv[2]))))
    else:main()
