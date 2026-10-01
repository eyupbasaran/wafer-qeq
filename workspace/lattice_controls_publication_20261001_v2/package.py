"""Complete qualification/comparison archive with portable census and cost audit."""
import hashlib,json,zipfile,statistics,math,sys
from decimal import Decimal
from pathlib import Path,PureWindowsPath
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'lattice_endpoint_controls_20261001_v1'
QUAL=ROOT/'lattice_endpoint_qualification_20261001_v1'
ARCHIVE=HERE/'QEq_LATTICE_QUALIFIED_COMPLETE_CONTROLS_20261001.zip'
CASES=('water','cho','AuO','FeOH3','ZnOH2')
ARMS=('projected-jacobi','constrained-jacobi','constrained-fsai','minres-kkt','direct-cholesky')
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
    receipts=[]
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();assert len(names)==len(set(names));m=json.loads(z.read('MANIFEST.json'))
        assert set(names)==set(m['files'])|{'MANIFEST.json'}
        for name,pin in m['files'].items():
            h=hashlib.sha256();size=0
            with z.open(name) as f:
                for block in iter(lambda:f.read(1024**2),b''):h.update(block);size+=len(block)
            assert dict(bytes=size,sha256=h.hexdigest())==pin,name
        for study,repeats,expected in ((QUAL,1,420),(STUDY,5,2100)):
            root='workspace/'+study.name+'/'
            def read(n):return json.loads(z.read(root+n))
            frozen=read('FREEZE.json')
            for key in ('files','references'):
                for path,pin in frozen[key].items():assert m['files'][frozen_name(path)]['sha256']==pin
            summary=read('SUMMARY.json');driver=read('campaign-driver-v1/result.json')
            assert summary['status']=='PASS_ALL_'+str(expected)+'_ENDPOINTS' and summary['independently_accepted']==expected and not summary['failed_endpoints']
            assert driver['status']=='COMPLETE' and len(driver['shards'])==5*repeats and all(x['known_terminated'] and x['passed'] for x in driver['shards'])
            assert read('audit-driver-v1/result.json')['status']=='COMPLETE'
            records=[];audit_keys=[];corrections=0;terminal_records={}
            for case in CASES:
                for rep in range(repeats):
                    term=read(f'evidence-v1/{case}-r{rep}/terminal.json');assert term['status']=='COMPLETE'
                    assert term['freeze_sha256']==m['files'][root+'FREEZE.json']['sha256']
                    for e in term['frames']:
                        n=root+'evidence-v1/'+e['result_path'];assert m['files'][n]['sha256']==e['result_sha256'];terminal_records[n]=True
                for part in range(2 if case=='water' else 1):
                    a=read(f'audit-{case}-p{part}-v1/result.json')
                    assert a['status']=='PASS_ALL_SELECTED_ENDPOINTS' and not a['failed_endpoints'] and a['full_case_custody_history_cost_verified']
                    for e in a['endpoints']:
                        assert e['joint_pass'] and e['eta']<=1e-6 and e['max_charge_error']<=1e-6 and e['scaled_neutrality']<=2**-24
                        audit_keys.append((e['case'],e['repeat'],e['arm'],e['step']))
            for n in names:
                if not(n.startswith(root+'evidence-v1/') and '/frame-' in n and n.endswith('/result.json')):continue
                assert n in terminal_records;r=json.loads(z.read(n));records.append(r)
                assert r['status']=='ONLINE_CANDIDATE_RETURNED' and r['reference_reads']==0
                costs=r['components_seconds'];assert len(costs)==12 and all(math.isfinite(x) and x>=0 for x in costs.values())
                assert abs(sum(Decimal(str(v)) for v in costs.values())-Decimal(str(r['method_seconds'])))<Decimal('1e-12')
                assert m['files'][root+'evidence-v1/'+r['trace_path']]['sha256']==r['trace_sha256']
                if r['factor_path']:assert m['files'][root+'evidence-v1/'+r['factor_path']]['sha256']==r['factor_sha256']
                c=r['neutrality_corrections'];assert c in (0,1) and len(r['neutrality_repair'])==c
                corrections+=c;assert len(r['checkpoints'])==r['counts']['H32_checkpoint']
                assert r['total_H']==r['stop']['H64']+r['counts']['H32_checkpoint']<=400
                if c:
                    old=r['checkpoints'][-2];new=r['checkpoints'][-1];assert not old['accepted'] and old['eta']<=5.000000058430487e-7 and old['xi']>2**-24
                    assert new['accepted'] and new['label'].endswith('_lattice')
                    p=r['neutrality_repair'][0]
                    for k,value in p['counts'].items():assert r['counts']['lattice_'+k]==value
            steps={c:[f['step'] for f in json.loads(z.read('workspace/matched_projected_controls_20261001_v1/inputs-v1/'+c+'/INDEX.json'))['frames']] for c in CASES}
            assert all(len(steps[c])==len(set(steps[c]))==(20 if c=='water' else 16) for c in CASES)
            expected_keys={(c,r,a,step) for c in CASES for r in range(repeats) for a in ARMS for step in steps[c]}
            keys=[(r['case'],r['repeat'],r['arm'],r['step']) for r in records]
            assert len(keys)==len(audit_keys)==expected and set(keys)==set(audit_keys)==expected_keys
            for case in summary['cases']:
                rows=[r for r in records if r['case']==case['case']];assert len(rows)==case['endpoint_count'] and all(case['accepted'].values())
                for arm,totals in case['totals'].items():
                    actual=[sum(r['method_seconds'] for r in sorted(rows,key=lambda x:x['step']) if r['repeat']==rep and r['arm']==arm) for rep in range(repeats)]
                    assert actual==totals and statistics.median(actual)==case['medians'][arm]
                    for component,values in case['components'][arm].items():
                        actual=[sum(r['components_seconds'][component] for r in sorted(rows,key=lambda x:x['step']) if r['repeat']==rep and r['arm']==arm) for rep in range(repeats)]
                        assert values==actual
                assert len(case['comparisons'])==(20 if repeats==5 else 0)
                for x in case['comparisons']:
                    a=case['totals'][x['candidate']];b=case['totals'][x['baseline']]
                    saving=100*(1-statistics.median(a)/statistics.median(b))
                    assert x['median_saving_percent']==saving and x['eligible']
                    assert x['registered_gate']==(saving>=10 and all(p<q for p,q in zip(a,b)) and max(a)<min(b))
            receipts.append(dict(study=study.name,endpoints=expected,independently_accepted=expected,corrections=corrections))
    return dict(status='PASS_ALL_MEMBERS_AND_2520_ACCEPTED_RECORDS',files=len(m['files']),uncompressed_bytes=sum(v['bytes'] for v in m['files'].values()),studies=receipts,numerical_replay=False)
def run():
    assert json.loads((STUDY/'SUMMARY.json').read_bytes())['status']=='PASS_ALL_2100_ENDPOINTS'
    files={}
    def add(p):
        assert p.is_file() and not p.is_symlink() and p.suffix not in ('.pem','.dpapi','.pyc')
        files['workspace/'+p.relative_to(ROOT).as_posix()]=p
    for study in (QUAL,STUDY,ROOT/'neutrality_lattice_probe_20261001_v1',ROOT/'neutrality_lattice_prefix_20261001_v1'):
        for p in sorted(study.rglob('*')):
            if p.is_file():add(p)
        frozen=json.loads((study/'FREEZE.json').read_bytes())
        for key in ('files','references'):
            for path,pin in frozen.get(key,{}).items():
                p=ROOT/path;assert ident(p)['sha256']==pin
                if p.is_relative_to(ROOT):add(p)
                else:files[frozen_name(path)]=p
    previous=ROOT/'lattice_controls_publication_20261001_v1'
    for p in previous.rglob('*'):
        if p.is_file() and p.suffix in ('.py','.json','.txt'):add(p)
    for p in HERE.glob('*'):
        if p.is_file() and p.suffix in ('.py','.json','.md'):add(p)
    save(HERE/'MANIFEST.json',dict(files={n:ident(p) for n,p in files.items()},utc=datetime.now(timezone.utc).isoformat(),
        scope='Every correctness-qualification and balanced-comparison file, both preceding saved-vector probes, preparation and qualification failures, all frozen sources, inputs and separate references',
        dependencies=['research-bounded-neutralization-controls-2026-10-01','research-matched-projected-controls-2026-10-01','research-new-chemistry-sources-2026-10-01'],numerical_replay=False))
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
