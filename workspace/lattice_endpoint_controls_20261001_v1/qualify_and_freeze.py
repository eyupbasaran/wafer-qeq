"""Reconcile exact code reuse with all420-qualified precursor before new science."""
from common import *
QUAL=ROOT/'lattice_endpoint_qualification_20261001_v1';OLD=ROOT/'neutralized_controls_20261001_v1'
s=read(QUAL/'SUMMARY.json');need(s['status']=='PASS_ALL_420_ENDPOINTS' and s['independently_accepted']==420 and not s['failed_endpoints'],'All420 qualified')
need(read(QUAL/'campaign-driver-v1/result.json')['status']==read(QUAL/'audit-driver-v1/result.json')['status']=='COMPLETE','Precursor science and audit terminal')
fq=read(QUAL/'FREEZE.json')
for path,pin in fq['files'].items():need(sha(ROOT/path)==pin,'Frozen qualifying code unchanged')
checks={}
for name in ('common.py','io_contract.py','engines.py','candidate.py','repair_audit.py','campaign.py','audit.py','run_audits.py'):
    expected=(QUAL/name).read_bytes()
    if name=='common.py':expected=expected.replace(b'REPEATS=1',b'REPEATS=5')
    need((HERE/name).read_bytes()==expected,'Identical qualified numerical and auditing source '+name);checks[name]=sha(HERE/name)
for name in ('run_campaign.py','reconcile.py'):
    need((HERE/name).read_bytes()==(OLD/name).read_bytes(),'Original balanced driver and reconciliation '+name)
    checks[name]=sha(HERE/name)
for p in HERE.glob('*.py'):compile(p.read_bytes(),str(p),'exec')
need(REPEATS==5 and len(CASES)==len(ARMS)==5,'Exact balanced scope')
need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>7200 and datetime.now(timezone.utc)<datetime(2026,10,1,6,tzinfo=timezone.utc),'Full bounds fit')
save(HERE/'QUALIFICATION.json',dict(status='PASS_EXACT_REUSE_OF_ALL420_QUALIFIED_ENGINE',parent_summary_sha256=sha(QUAL/'SUMMARY.json'),parent_freeze_sha256=sha(QUAL/'FREEZE.json'),
    byte_identical_files_except_repeat_count=checks,new_candidate_solves=0,unchanged_numerical_policy=True,performance_validated=False))
files=dict(fq['files']);references=dict(fq['references'])
for path,pin in references.items():need(sha(ROOT/path)==pin,'Frozen separate reference')
for p in [*HERE.glob('*.py'),HERE/'PROTOCOL.json',HERE/'QUALIFICATION.json',QUAL/'SUMMARY.json',QUAL/'FREEZE.json',QUAL/'campaign-driver-v1/result.json',QUAL/'audit-driver-v1/result.json']:
    files[p.relative_to(ROOT).as_posix()]=sha(p)
save(HERE/'FREEZE.json',dict(schema='qualified-lattice-balanced-cost-v1',utc=datetime.now(timezone.utc).isoformat(),files=files,references=references,
    parent_freeze_sha256=sha(QUAL/'FREEZE.json'),reference_access_policy='Separate reference checks only after all timing shards terminate',exposure='All cases already used for complete correctness qualification; fixed-input repetitions, not holdout'))
print('FROZEN_BALANCED_COMPARISON',sha(HERE/'FREEZE.json'),len(files),len(references))
