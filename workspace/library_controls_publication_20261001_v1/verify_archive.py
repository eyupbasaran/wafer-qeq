"""Portable all-member custody and 900 paid cost-ledger audit, not recurrence replay."""
import hashlib,json,statistics,sys,zipfile
from pathlib import PurePosixPath,Path
from decimal import Decimal
def check(path):
    prefix='workspace/library_controls_20261001_v1/'
    with zipfile.ZipFile(path) as z:
        manifest=json.loads(z.read('MANIFEST.json'));names=z.namelist()
        assert len(names)==len(set(names)) and set(names)==set(manifest['files'])|{'MANIFEST.json'}
        for name,pin in manifest['files'].items():
            assert not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts
            raw=z.read(name);assert len(raw)==pin['bytes'] and hashlib.sha256(raw).hexdigest()==pin['sha256']
        seen=set();totals={};accepted=0;rejected=0
        for case in ('water','cho'):
            version='v2' if case=='water' else 'v1'
            audit=json.loads(z.read(prefix+'audit-'+case+'-'+version+'/result.json'))
            flags={(e['case'],e['arm'],e['repeat'],e['step']):e['joint_pass'] for e in audit['endpoints']}
            assert len(flags)==audit['count']==(500 if case=='water' else 400)
            accepted+=sum(flags.values());rejected+=sum(not v for v in flags.values())
            assert audit['status']==('PASS_ALL_ENDPOINTS' if all(flags.values()) else 'FAIL_INDEPENDENT_ACCEPTANCE')
            assert audit['all_pcg_traces_bitwise_equal_to_preserved_r0']
            for rep in range(5):
                terminal=json.loads(z.read(prefix+f'evidence-v1/{case}-r{rep}/terminal.json'));assert terminal['status']=='COMPLETE'
                for entry in terminal['frames']:
                    raw=z.read(prefix+'evidence-v1/'+entry['result_path']);assert hashlib.sha256(raw).hexdigest()==entry['result_sha256']
                    r=json.loads(raw);key=(r['case'],r['arm'],r['repeat']);full=key+(r['step'],)
                    assert full not in seen and full in flags;seen.add(full)
                    trace=z.read(prefix+'evidence-v1/'+r['trace_path']);assert hashlib.sha256(trace).hexdigest()==r['trace_sha256']
                    values=[Decimal(str(v)) for v in r['components_seconds'].values()]
                    assert len(values)==11 and all(v>=0 for v in values)
                    assert abs(sum(values)-Decimal(str(r['method_seconds'])))<Decimal('1e-12')
                    totals[key]=totals.get(key,Decimal(0))+sum(values)
            for c in audit['comparisons']:
                a=[totals[case,c['candidate'],r] for r in range(5)];b=[totals[case,c['baseline'],r] for r in range(5)]
                saving=Decimal(100)*(1-statistics.median(a)/statistics.median(b))
                assert abs(saving-Decimal(str(c['reduction_of_medians_percent'])))<Decimal('1e-8')
                assert c['robust_gate']==(all(x<y for x,y in zip(a,b)) and max(a)<min(b) and saving>=10)
                assert c['eligible_accepted_solution_comparison']==all(v for k,v in flags.items() if k[1] in (c['candidate'],c['baseline']))
        assert len(seen)==accepted+rejected==900
    with Path(path).open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(status='PASS_ALL_MEMBERS_AND_900_COST_RECORDS',members=len(manifest['files']),records=len(seen),
        independently_accepted=accepted,independently_rejected=rejected,archive_sha256=sha,numerical_replay=False)
if __name__=='__main__':print(json.dumps(check(sys.argv[1]),indent=2))
