"""Complete lossless archive and standalone custody/branch census checker."""
import hashlib,json,zipfile,time,sys
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'certified_neutrality_filter_20261001_v1'
ARCHIVE=HERE/'QEq_CERTIFIED_NEUTRALITY_FILTER_20261001_CAS.zip'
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
        for rel,h in rd('FREEZE.json')['files'].items():assert files['workspace/'+rel]['sha256']==h
        for rel,h in rd('CODE_FREEZE.json')['files'].items():assert files['workspace/'+rel]['sha256']==h
        assert rd('science-driver-v1/result.json')['status']==rd('audit-driver-v1/result.json')['status']=='COMPLETE'
        expected={r['id']:r for r in rd('INPUTS.json')['entries']};seen=set();rows=[]
        shards=[('water',i) for i in range(4)]+[(c,0) for c in ('cho','AuO','FeOH3','ZnOH2')]+[('synthetic',i) for i in range(8)]
        for case,part in shards:
            sp=f'evidence-{case}-p{part}-v1/terminal.json';s=rd(sp);a=rd(f'audit-{case}-p{part}-v1/result.json')
            assert s['status']=='COMPLETE' and a['status']=='PASS_RATIONAL_INTERVAL_REPLAY' and a['science_sha256']==files[root+sp]['sha256']
            assert len(s['records'])==len(a['records'])==(25 if case=='water' else 80)
            for cap in ('capture','audit-capture'):
                r=rd(f'{cap}-{case}-p{part}-v1/result.json');assert r['passed'] and r['known_terminated']
            for item,ar in zip(s['records'],a['records']):
                assert files[root+item['path']]['sha256']==item['sha256'];r=rd(item['path']);e=r['input'];key=e['id']
                assert key not in seen and e==expected[key] and key==ar['id'];seen.add(key)
                assert r['arrays_sha256']==files[root+item['path'].rsplit('/',1)[0]+'/arrays.npz']['sha256']
                assert e['q_sha256']==ar['q_sha256'] and r['result']['accepted']==ar['accepted']==ar['audit']['accepted']
                assert r['result']['branch']==ar['branch'];rows.append(ar)
        assert seen==set(expected) and len(seen)==1060
        summary=rd('SUMMARY.json');assert summary['status']=='COMPLETE_CERTIFIED_FILTER_QUALIFICATION'
        from fractions import Fraction
        def counts(rs):
            ans={k:0 for k in ('endpoints','exact_positive','exact_negative','fast_accept','fast_reject','exact_fallback','zero','false_accept','false_reject','enclosure_checks')}
            for r in rs:
                a=r['audit'];s=Fraction(a['sum_rational']);l=Fraction(a['l1_rational']);truth=abs(s)*2**24<=l
                assert a['valid'] and truth==a['accepted'] and Fraction(a['margin_rational'])==l-abs(s)*2**24
                ans['endpoints']+=1;ans['exact_positive' if truth else 'exact_negative']+=1;ans[r['branch']]+=1;ans['enclosure_checks']+=a.get('enclosure_checks',0)
                ans['false_accept']+=r['accepted'] and not truth;ans['false_reject']+=not r['accepted'] and truth
            ans['unique_vectors']=len({r['q_sha256'] for r in rs});ans['fallback_rate']=ans['exact_fallback']/len(rs);return ans
        real=counts([r for r in rows if r['case']!='synthetic']);syn=counts([r for r in rows if r['case']=='synthetic'])
        assert real==summary['real'] and syn==summary['synthetic']
        assert real['fast_accept']==420 and syn['exact_fallback']==112 and syn['fast_reject']==392
        assert real['false_accept']==real['false_reject']==syn['false_accept']==syn['false_reject']==0
        assert real['enclosure_checks']+syn['enclosure_checks']==3847304
    return dict(status='PASS_CAS_ALL1060_CERTIFIED_DECISIONS',logical_files=len(files),unique_blobs=len(blobs),real_vectors=420,synthetic_vectors=640,enclosure_checks=3847304,byte_lossless=True,
        scope='All hashes, frozen inputs, complete audited record joins and exact decision census; not a fresh interval arithmetic replay or solver benchmark')
def main():
    start=time.monotonic();paths={}
    def add(p):
        assert p.is_file() and not p.is_symlink() and p.suffix not in ('.pem','.pyc','.dpapi')
        paths['workspace/'+p.relative_to(ROOT).as_posix()]=p
    for p in STUDY.rglob('*'):
        if p.is_file():add(p)
    for rel,h in json.loads((STUDY/'FREEZE.json').read_bytes())['files'].items():
        p=ROOT/rel;assert ident(p)['sha256']==h;add(p)
    old=ROOT/'neutrality_reduction_decisions_20261001_v1'
    for n in ('QUALIFICATION.json','RESULT.md','RELATED_WORK.md','RELATED_WORK_SOURCES.json','NEXT_GATE.md'):add(old/n)
    for p in HERE.glob('*'):
        if p.suffix in ('.py','.md','.json'):add(p)
    pins={n:ident(p) for n,p in paths.items()};unique={}
    for n,p in paths.items():unique.setdefault(pins[n]['sha256'],p)
    save(HERE/'MANIFEST.json',dict(schema='qeq-lossless-content-addressed-archive-v1',files=pins,member_rule='All original paths map to blobs/<sha256>; identical bytes stored once.',
        scope='Every new source, fixture, complete interval trace, record, audit, capture and proof;420 complete parent trace/records. Previous matrix/reference history remains in named dependency Releases.',
        dependencies=['research-neutrality-reduction-decisions-2026-10-01','research-controller-release-qualification-2026-10-01'],utc=datetime.now(timezone.utc).isoformat()))
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
        for h,p in unique.items():
            assert time.monotonic()-start<150,'Archive bound'
            z.write(p,'blobs/'+h,compress_type=zipfile.ZIP_STORED if p.suffix=='.npz' else zipfile.ZIP_DEFLATED)
    assert ARCHIVE.stat().st_size<2_000_000_000
    result=check(ARCHIVE);save(HERE/'ARCHIVE_VERIFICATION.json',result)
    save(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(ARCHIVE),identity=ident(ARCHIVE),manifest_identity=ident(HERE/'MANIFEST.json'),logical_bytes=sum(x['bytes'] for x in pins.values()),unique_bytes=sum(ident(p)['bytes'] for p in unique.values())))
    print(json.dumps(result),flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:assert len(sys.argv)==3 and sys.argv[1]=='check';print(json.dumps(check(Path(sys.argv[2]))))
    else:main()
