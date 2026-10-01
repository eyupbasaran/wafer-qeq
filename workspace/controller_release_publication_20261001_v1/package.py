"""Complete lifecycle qualification archive, with portable record/ledger checks."""
import hashlib,json,zipfile,sys
from pathlib import Path,PureWindowsPath
from decimal import Decimal
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'controller_release_qualification_20261001_v1'
ARCHIVE=HERE/'QEq_CONTROLLER_RELEASE_QUALIFICATION_20261001.zip'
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
        names=z.namelist();m=json.loads(z.read('MANIFEST.json'));assert len(names)==len(set(names))
        assert set(names)==set(m['files'])|{'MANIFEST.json'}
        for name,pin in m['files'].items():
            d=hashlib.sha256();size=0
            with z.open(name) as f:
                for b in iter(lambda:f.read(1024**2),b''):d.update(b);size+=len(b)
            assert dict(bytes=size,sha256=d.hexdigest())==pin,name
        root='workspace/'+STUDY.name+'/'
        def read(n):return json.loads(z.read(root+n))
        freeze=read('FREEZE.json')
        for key in ('files','references'):
            for n,pin in freeze[key].items():assert m['files'][source_name(n)]['sha256']==pin
        assert read('SUMMARY.json')['status']=='PASS_ALL_420_ENDPOINTS'
        assert read('audit-driver-v1/result.json')['status']==read('campaign-driver-v1/result.json')['status']=='COMPLETE'
        assert all(x['known_terminated'] and x['passed'] for x in read('campaign-driver-v1/result.json')['shards'])
        comparison=read('PARENT_COMPARISON.json');assert comparison['status']=='PASS_ALL420_EXACT_NUMERICAL_TRACES_AND_RELEASE'
        keys=[];audit_keys=[];release=Decimal(0);actual_records={}
        for case in ('water','cho','AuO','FeOH3','ZnOH2'):
            term=read('evidence-v1/'+case+'-r0/terminal.json');assert term['status']=='COMPLETE'
            for e in term['frames']:
                n=root+'evidence-v1/'+e['result_path'];assert m['files'][n]['sha256']==e['result_sha256']
                r=json.loads(z.read(n));assert r['status']=='ONLINE_CANDIDATE_RETURNED' and r['reference_reads']==0
                assert r['lifetime_after_release']==dict(controller=False,H64=False,fp32_operator=False)
                costs=r['components_seconds'];assert len(costs)==13 and all(x>=0 for x in costs.values())
                assert abs(sum(Decimal(str(x)) for x in costs.values())-Decimal(str(r['method_seconds'])))<Decimal('1e-12')
                release+=Decimal(str(costs['controller_release']))
                assert m['files'][root+'evidence-v1/'+r['trace_path']]['sha256']==r['trace_sha256']
                keys.append((case,r['arm'],r['step']));actual_records[n[10:]]=m['files'][n]['sha256']
            for part in range(2 if case=='water' else 1):
                a=read(f'audit-{case}-p{part}-v1/result.json');assert a['status']=='PASS_ALL_SELECTED_ENDPOINTS' and not a['failed_endpoints']
                for e in a['endpoints']:
                    assert e['joint_pass'] and e['eta']<=1e-6 and e['max_charge_error']<=1e-6 and e['scaled_neutrality']<=2**-24
                    audit_keys.append((case,e['arm'],e['step']))
        expected={(c,a,f['step']) for c in ('water','cho','AuO','FeOH3','ZnOH2') for a in ('projected-jacobi','constrained-jacobi','constrained-fsai','minres-kkt','direct-cholesky')
            for f in json.loads(z.read('workspace/matched_projected_controls_20261001_v1/inputs-v1/'+c+'/INDEX.json'))['frames']}
        assert len(keys)==len(set(keys))==len(audit_keys)==420 and set(keys)==set(audit_keys)==expected
        assert actual_records==comparison['records_sha256'] and abs(release-Decimal(str(comparison['release_seconds'])))<Decimal('1e-12')
        assert json.loads(z.read('workspace/lattice_cost_diagnostic_20261001_v1/CHECK.json'))['status']=='PASS_INDEPENDENT_RAW_DECIMAL_RECONCILIATION'
        assert json.loads(z.read('workspace/controller_lifetime_probe_20261001_v1/RESULT.json'))['status']=='PASS_SYNTHETIC_LIFETIME_MECHANISM'
    return dict(status='PASS_ALL_MEMBERS_AND_420_RELEASE_QUALIFIED_RECORDS',files=len(m['files']),records=420,
        raw_numerical_replay=False,full_cost_ledger_reconciled=True,owned_objects_released_records=420)
def run():
    files={}
    def add(p):
        assert p.is_file() and not p.is_symlink() and p.suffix not in ('.pem','.pyc','.dpapi')
        files['workspace/'+p.relative_to(ROOT).as_posix()]=p
    for d in (STUDY,ROOT/'lattice_cost_diagnostic_20261001_v1',ROOT/'controller_lifetime_probe_20261001_v1',ROOT/'lattice_endpoint_qualification_20261001_v1'):
        for p in d.rglob('*'):
            if p.is_file():add(p)
    for key in ('files','references'):
        for rel,pin in json.loads((STUDY/'FREEZE.json').read_bytes())[key].items():
            p=ROOT/rel;assert ident(p)['sha256']==pin
            if p.is_relative_to(ROOT):add(p)
            else:files[source_name(rel)]=p
    for p in HERE.glob('*'):
        if p.suffix in ('.py','.md','.json'):add(p)
    save(HERE/'MANIFEST.json',dict(files={n:ident(p) for n,p in files.items()},utc=datetime.now(timezone.utc).isoformat(),
        scope='All new lifecycle-qualification, diagnosis and synthetic-probe files; original420 qualification; every frozen source/input/reference',
        dependencies=['research-lattice-qualified-controls-2026-10-01'],
        dependency_scope='The previous2100 raw records and archive manifest are reused by the retrospective diagnostic; restore that Release to rerun its analysis. They are not new observations here.'))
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
