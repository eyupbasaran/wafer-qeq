"""Lossless content-addressed archive: every pathname retained, repeated bytes once."""
import hashlib,json,zipfile,sys,time
from pathlib import Path,PureWindowsPath
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'controller_lifecycle_intervention_20261001_v1'
PARENT=ROOT/'controller_release_qualification_20261001_v1'
ARCHIVE=HERE/'QEq_LIFECYCLE_INTERVENTION_20261001_CAS.zip'
def ident(p):
    with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=d)
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,sort_keys=True,allow_nan=False)
def source_name(path):
    if Path(path).is_absolute() or PureWindowsPath(path).is_absolute():
        assert '/site-packages/scipy/' in path
        return 'runtime-sources/scipy/'+path.split('/site-packages/scipy/')[1]
    return 'workspace/'+path
def check(path):
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('MANIFEST.json'));names=z.namelist();assert len(names)==len(set(names))
        blobs={v['sha256']:v['bytes'] for v in m['files'].values()}
        assert set(names)=={'MANIFEST.json'}|{'blobs/'+h for h in blobs}
        for h,size in blobs.items():
            d=hashlib.sha256();n=0
            with z.open('blobs/'+h) as f:
                for b in iter(lambda:f.read(1024**2),b''):d.update(b);n+=len(b)
            assert d.hexdigest()==h and n==size
        def data(name):return z.read('blobs/'+m['files'][name]['sha256'])
        root='workspace/'+STUDY.name+'/'
        def read(name):return json.loads(data(root+name))
        freeze=read('FREEZE.json')
        for key in ('files','references'):
            for n,h in freeze[key].items():assert m['files'][source_name(n)]['sha256']==h
        assert read('SUMMARY.json')['status']=='PASS_ALL3600_ENDPOINTS_AND_LIFECYCLE_AUDITS'
        assert read('campaign-driver-v1/result.json')['status']==read('audit-driver-v1/result.json')['status']=='COMPLETE'
        assert read('LEDGER_CHECK.json')['status']=='PASS_ALL3600_INTEGER_COST_AND_LIFETIME_LEDGERS'
        records={};audit_keys=set();total=0
        for policy in ('legacy','release'):
            comparison=read(policy+'/PARENT_COMPARISON.json');assert comparison['status']=='PASS_1800_EXACT_NUMERICAL_TRACES'
            compared={}
            for case in ('water','AuO'):
                for rep in range(10):
                    t=read(f'{policy}/evidence-v1/{case}-r{rep}/terminal.json');assert t['status']=='COMPLETE'
                    sw=sc=0
                    for e in t['frames']:
                        n=root+policy+'/evidence-v1/'+e['result_path'];assert m['files'][n]['sha256']==e['result_sha256'];r=json.loads(data(n))
                        key=(policy,case,rep,r['arm'],r['step']);assert key not in records;records[key]=n;compared[n[10:]]=m['files'][n]['sha256']
                        assert r['status']=='ONLINE_CANDIDATE_RETURNED' and r['reference_reads']==0
                        if policy=='release':assert not any(r['lifetime_after_release'].values())
                        assert len(r['components_wall_ns'])==len(r['components_cpu_ns'])==13
                        sw+=sum(r['components_wall_ns'].values());sc+=sum(r['components_cpu_ns'].values())
                        for key,pin in (('trace_path','trace_sha256'),('factor_path','factor_sha256')):
                            if r[key]:assert m['files'][root+policy+'/evidence-v1/'+r[key]]['sha256']==r[pin]
                        total+=1
                    assert sw==t['phase_wall_ns'] and sc==t['phase_cpu_ns']
                    assert t['complete_paid_wall_ns']==sw+t['terminal_cleanup_wall_ns']
                    assert t['complete_paid_cpu_ns']==sc+t['terminal_cleanup_cpu_ns']
                    assert t['shard_wall_ns']==t['complete_paid_wall_ns']+t['evidence_wall_ns']+t['orchestration_wall_ns']
                for part in range(2 if case=='water' else 1):
                    a=read(f'{policy}/audit-{case}-p{part}-v1/result.json');assert a['status']=='PASS_ALL_SELECTED_ENDPOINTS' and not a['failed_endpoints']
                    for e in a['endpoints']:
                        k=(policy,case,e['repeat'],e['arm'],e['step']);assert k not in audit_keys;audit_keys.add(k)
                        assert e['joint_pass'] and e['eta']<=1e-6 and e['max_charge_error']<=1e-6 and e['scaled_neutrality']<=2**-24
            assert compared==comparison['records_sha256']
        assert total==len(records)==len(audit_keys)==3600 and set(records)==audit_keys
    return dict(status='PASS_CAS_ALL_FILES_AND3600_RECORDS',logical_files=len(m['files']),unique_blobs=len(blobs),endpoints=total,
        byte_lossless=True,raw_numerical_replay=False,full_library_recurrence_replayed=False)
def run():
    start=time.monotonic();files={}
    def add(p):
        assert p.is_file() and not p.is_symlink() and p.suffix not in ('.pem','.pyc','.dpapi')
        files['workspace/'+p.relative_to(ROOT).as_posix()]=p
    for p in STUDY.rglob('*'):
        if p.is_file():add(p)
    for d in (PARENT/'synthetic-fixture-v1',PARENT/'evidence-v1/water-r0',PARENT/'evidence-v1/AuO-r0'):
        for p in d.rglob('*'):
            if p.is_file():add(p)
    for key in ('files','references'):
        for rel,h in json.loads((STUDY/'FREEZE.json').read_bytes())[key].items():
            p=ROOT/rel;assert ident(p)['sha256']==h
            if p.is_relative_to(ROOT):add(p)
            else:files[source_name(rel)]=p
    add(PARENT/'PROTOCOL_METADATA_ADDENDUM.json')
    observation=ROOT/'research_noon_20261001_v1'
    for name in ('observe_lifecycle_v6.py','observe_matched_v3.py'):add(observation/name)
    for p in (observation/'vm-census-lifecycle-v6').rglob('*'):
        if p.is_file():add(p)
    for p in HERE.glob('*'):
        if p.suffix in ('.py','.md','.json'):add(p)
    for d in ('restore-qualification-v1','restore-check-capture-v1','analysis-capture-v1'):
        for p in (HERE/d).rglob('*'):
            if p.is_file():add(p)
    pins={n:ident(p) for n,p in files.items()};blob_paths={}
    for n,p in files.items():blob_paths.setdefault(pins[n]['sha256'],p)
    save(HERE/'MANIFEST.json',dict(schema='qeq-lossless-content-addressed-archive-v1',files=pins,
        member_rule='For each logical pathname, read blobs/<sha256>. Identical bytes are stored once; all names and byte sizes remain in this manifest.',
        scope='All intervention sources, raw returns, telemetry, audit results and both preparation attempts; all frozen source/input/reference files; matched parent water/AuO raw records and synthetic fixture.',
        dependencies=['research-controller-release-qualification-2026-10-01'],
        dependency_scope='Prior full420 parent release and earlier diagnostic context remain immutable in the preceding release. Matched180 parent endpoints needed here are included losslessly.',
        utc=datetime.now(timezone.utc).isoformat()))
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
        for h,p in blob_paths.items():
            assert time.monotonic()-start<150,'Archive creation internal bound'
            z.write(p,'blobs/'+h,compress_type=zipfile.ZIP_STORED if p.suffix in ('.npz','.wqeq') else zipfile.ZIP_DEFLATED)
    assert ARCHIVE.stat().st_size<2_000_000_000,'Single Release asset bound'
    result=check(ARCHIVE);save(HERE/'ARCHIVE_VERIFICATION.json',result)
    save(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(ARCHIVE),identity=ident(ARCHIVE),manifest_identity=ident(HERE/'MANIFEST.json'),logical_bytes=sum(x['bytes'] for x in pins.values()),unique_bytes=sum(ident(p)['bytes'] for p in blob_paths.values())))
    print(json.dumps(result))
if __name__=='__main__':
    if len(sys.argv)>1:
        assert len(sys.argv)==3 and sys.argv[1]=='check';print(json.dumps(check(Path(sys.argv[2]))))
    else:run()
