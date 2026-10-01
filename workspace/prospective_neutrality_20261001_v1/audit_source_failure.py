"""Independently reconcile terminal source failure and complete local custody."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;SRC=ROOT/'prospective_chemistry_sources_20261001_v1'
def read(p):return json.loads(p.read_bytes())
def ident(p):return {'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
run=SRC/'runs-v1/AuO';retrieved=run/'retrieval-v1/retrieved';receipt=read(retrieved/'retrieval-manifest.json')
assert {p.relative_to(retrieved).as_posix() for p in retrieved.rglob('*') if p.is_file()}==set(receipt['files'])|{'retrieval-manifest.json'}
for name,pin in receipt['files'].items():assert ident(retrieved/name)==pin
op=read(retrieved/'operation.json');ack=read(run/'acknowledgement-v1/result.json')
assert op['status']=='FAILED_OR_PARTIAL' and op['source_calls_requested']==2 and op['all_groups_terminal']
assert [r['arm'] for r in op['runs']]==['stock','exporter-a']
assert all(r['known_terminated'] for r in op['runs']) and op['runs'][0]['returncode']==0
assert op['runs'][1]['failure']=="ValueError('Disk floor while source runs')" and op['runs'][1]['returncode']==-15
assert ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED_UNARMED' and not ack['shutdown_requested']
assert ack['receipt_sha256']==ident(retrieved/'retrieval-manifest.json')['sha256']
assert not (SRC/'runs-v1/FeOH3').exists() and not (SRC/'runs-v1/ZnOH2').exists()
assert not (HERE/'campaign-driver-v1').exists() and not (HERE/'FREEZE.json').exists()
observer=ROOT/'research_noon_20261001_v1/vm-census-prospective-v10'
v=read(observer/'result.json');summary=read(observer/'summary.json')
assert summary['received_jobs']==135 and not summary['shutdown_armed'] and not v['scientific_processes']
assert v['disk_free']<8*1024**3
out=dict(status='PASS_PRESERVED_TERMINAL_RESOURCE_FAILURE',failure_kind='RESOURCE_FLOOR_NOT_NUMERICAL_REJECTION',dispatched_source_children=2,stock_completed=True,exporter_a_terminated=True,exporter_b_not_launched=True,remaining_cases_not_launched=['FeOH3','ZnOH2'],new_candidate_endpoints=0,all_files_verified=len(receipt['files']),receipt_sha256=ack['receipt_sha256'],postfailure_disk_free_bytes=v['disk_free'],required_disk_floor_bytes=8*1024**3,guard_unarmed=True,received_jobs=135,old_data_deleted=False,retry=False,source_driver_status=read(HERE/'source-driver-v1/result.json')['status'],synthetic_qualification=read(HERE/'QUALIFICATION.json')['status'])
with (HERE/'SOURCE_FAILURE_AUDIT.json').open('x') as f:json.dump(out,f,indent=2)
print(json.dumps(out,indent=2))
