"""Closed partial-study archive; stdlib integrity, census and ledger verifier."""
import hashlib,json,zipfile,statistics,sys
from decimal import Decimal
from pathlib import Path,PureWindowsPath
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'neutralized_controls_20261001_v1'
ARCHIVE=HERE/'QEq_BOUNDED_NEUTRALIZATION_PARTIAL_20261001.zip'
def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=h)
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,sort_keys=True,allow_nan=False)
def frozen_name(path):
    if Path(path).is_absolute() or PureWindowsPath(path).is_absolute():
        assert '/site-packages/scipy/' in path
        return 'runtime-sources/scipy/'+path.split('/site-packages/scipy/')[1]
    return 'workspace/'+path
def check(archive):
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();assert len(names)==len(set(names))
        m=json.loads(z.read('MANIFEST.json'));assert set(names)==set(m['files'])|{'MANIFEST.json'}
        for n,pin in m['files'].items():
            h=hashlib.sha256();size=0
            with z.open(n) as f:
                for block in iter(lambda:f.read(1024**2),b''):h.update(block);size+=len(block)
            assert dict(bytes=size,sha256=h.hexdigest())==pin,n
        root='workspace/'+STUDY.name+'/'
        def read(n):return json.loads(z.read(root+n))
        frozen=read('FREEZE.json')
        for key in ('files','references'):
            for path,pin in frozen[key].items():assert m['files'][frozen_name(path)]['sha256']==pin
        s=read('COMPLETED_CASE_SUMMARY.json');d=read('campaign-driver-v1/result.json')
        assert s['status']=='PASS_ALL_900_COMPLETED_CASE_ENDPOINTS' and s['independently_accepted']==900
        assert d['status']=='FAILED_OR_PARTIAL' and len(d['shards'])==11 and all(x['known_terminated'] for x in d['shards'])
        records=[];statuses={}
        for n in names:
            if n.startswith(root+'evidence-v1/') and '/frame-' in n and n.endswith('/result.json'):
                r=json.loads(z.read(n));records.append(r);statuses[r['status']]=statuses.get(r['status'],0)+1
                assert abs(sum(Decimal(str(v)) for v in r['components_seconds'].values())-Decimal(str(r['method_seconds'])))<Decimal('1e-12')
                assert len(r['components_seconds'])==12 and r['reference_reads']==0
                assert m['files'][root+'evidence-v1/'+r['trace_path']]['sha256']==r['trace_sha256']
        assert len(records)==914 and statuses=={'ONLINE_CANDIDATE_RETURNED':913,'ONLINE_REJECTED':1}
        for c in s['cases']:
            rows=[r for r in records if r['case']==c['case']];assert len(rows)==c['endpoint_count']
            for arm,totals in c['totals'].items():
                raw=[sum(r['method_seconds'] for r in sorted(rows,key=lambda x:x['step']) if r['repeat']==rep and r['arm']==arm) for rep in range(5)]
                assert raw==totals and statistics.median(raw)==c['medians'][arm]
            for x in c['comparisons']:
                a=c['totals'][x['candidate']];b=c['totals'][x['baseline']]
                saving=100*(1-statistics.median(a)/statistics.median(b))
                assert saving==x['median_saving_percent']
                assert x['registered_gate']==(saving>=10 and all(p<q for p,q in zip(a,b)) and max(a)<min(b))
        rejected=[r for r in records if r['status']=='ONLINE_REJECTED'][0]
        assert (rejected['case'],rejected['repeat'],rejected['arm'],rejected['step'])==('AuO',0,'projected-jacobi',13)
        p=read('saved-comparison-v1/RESULT.json')
        assert p['source_trace_sha256']==rejected['trace_sha256'] and p['P2_fixed_point'] and p['same_parent_trace_count']==900
        assert read('audit-capture-water-p0-v2/result.json')['passed'] is True
        assert sum(r['neutrality_corrections'] for r in records)==5
    return dict(status='PASS_ALL_MEMBERS_AND_914_PARTIAL_RECORDS',files=len(m['files']),uncompressed_bytes=sum(v['bytes'] for v in m['files'].values()),recorded_endpoints=914,completed_case_accepted=900,online_rejected=1,not_run=1186,numerical_replay=False)
def run():
    assert json.loads((STUDY/'completed-reconcile-capture-v2/result.json').read_bytes())['passed']
    files={}
    def add(p):
        assert p.is_file() and not p.is_symlink() and p.suffix not in ('.pem','.dpapi','.pyc')
        files['workspace/'+p.relative_to(ROOT).as_posix()]=p
    for p in sorted(STUDY.rglob('*')):
        if p.is_file():add(p)
    frozen=json.loads((STUDY/'FREEZE.json').read_bytes())
    for key in ('files','references'):
        for path,pin in frozen[key].items():
            p=ROOT/path;assert ident(p)['sha256']==pin
            if p.is_relative_to(ROOT):add(p)
            else:files[frozen_name(path)]=p
    for p in HERE.glob('*.py'):add(p)
    save(HERE/'MANIFEST.json',dict(files={n:ident(p) for n,p in files.items()},utc=datetime.now(timezone.utc).isoformat(),scope='Every matched-study file including failed and unused captures, all prepared inputs, separate references, frozen workspace dependencies and post-hoc diagnoses',dependencies=['research-matched-projected-controls-2026-10-01','research-new-chemistry-sources-2026-10-01'],numerical_replay=False))
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,p in files.items():z.write(p,n)
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
    result=check(ARCHIVE);save(HERE/'ARCHIVE_VERIFICATION.json',result)
    save(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(ARCHIVE),identity=ident(ARCHIVE),manifest_identity=ident(HERE/'MANIFEST.json')))
    print(json.dumps(result))
if __name__=='__main__':
    if len(sys.argv)>1:
        assert len(sys.argv)==3 and sys.argv[1]=='check';print(json.dumps(check(Path(sys.argv[2]))))
    else:run()
