"""Portable stdlib custody and Decimal timing audit; not numerical solver replay."""
import hashlib,json,sys,zipfile,statistics
from decimal import Decimal
from pathlib import Path
def check(path):
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read('MANIFEST.json'));names=z.namelist()
        assert len(names)==len(set(names)) and set(names)==set(m['files'])|{'MANIFEST.json'}
        for name,pin in m['files'].items():
            assert not name.startswith('/') and '..' not in Path(name).parts
            raw=z.read(name);assert len(raw)==pin['bytes'] and hashlib.sha256(raw).hexdigest()==pin['sha256']
        prefix='external/evidence-v1/';terminal=json.loads(z.read(prefix+'terminal.json'))
        audit=json.loads(z.read('external/audit-v1/result.json'));assert audit['status']=='PASS_ALL_216_ENDPOINTS'
        assert terminal['status']=='COMPLETE' and len(terminal['frames'])==216
        totals={};seen=set()
        for entry in terminal['frames']:
            raw=z.read(prefix+entry['result_path']);assert hashlib.sha256(raw).hexdigest()==entry['result_sha256']
            r=json.loads(raw);key=(r['case'],r['arm'],r['repeat']);full=key+(r['step'],);assert full not in seen;seen.add(full)
            values=[Decimal(str(x)) for x in r['components_seconds'].values()]
            assert len(values)==10 and all(x>=0 for x in values) and abs(sum(values)-Decimal(str(r['method_seconds'])))<Decimal('1e-12')
            totals[key]=totals.get(key,Decimal(0))+sum(values)
        for c in audit['comparisons']:
            a=[totals[c['case'],c['candidate'],r] for r in range(3)];b=[totals[c['case'],c['baseline'],r] for r in range(3)]
            saving=Decimal(100)*(1-statistics.median(a)/statistics.median(b))
            assert abs(saving-Decimal(str(c['reduction_of_medians_percent'])))<Decimal('1e-8')
            assert c['robust_gate']==(all(x<y for x,y in zip(a,b)) and max(a)<min(b) and saving>=10)
        with Path(path).open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
        return dict(status='PASS_ALL_MEMBERS_AND_216_COST_RECORDS',members=len(m['files']),records=216,archive_sha256=h,numerical_replay=False)
if __name__=='__main__':print(json.dumps(check(sys.argv[1]),indent=2))
