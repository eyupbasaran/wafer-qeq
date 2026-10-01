"""Summarize an observed post-cutoff census and completed preservation only."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, time, tomllib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
def rd(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert time.time() >= 1790845200
p=rd(HERE/'PRESERVATION.json')
assert p['status']=='PASS_FINAL_BYTE_CUSTODY'
capture=rd(HERE/'preservation-capture-v1/result.json')
assert capture['passed'] and capture['known_terminated']
census=ROOT/'research_noon_20261001_v1/vm-census-closure-v12'
r=rd(census/'result.json'); s=rd(census/'summary.json')
assert r['utc_epoch'] >= 1790845200
assert s['status']=='PASS_IDLE_EXCEPT_OWN_READONLY_OBSERVER'
assert s['received_jobs']==135 and not s['shutdown_armed'] and s['remote_writes']==0
assert r['boot_id']=='f8e6ec29-0289-483e-b26e-de0fb325fd54'
assert r['guard_sha256']=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
automation=Path('C:/Users/eyupa/.codex/automations/qeq-bounded-experiment-continuation/automation.toml')
a=tomllib.loads(automation.read_text(encoding='utf8'))
assert a['status']=='PAUSED'
result=dict(status='WINDOW_CLOSED_NO_NEW_SCIENCE',deadline_utc='2026-10-01T09:00:00Z',
    recorded_utc=datetime.now(timezone.utc).isoformat(),
    census_utc=datetime.fromtimestamp(r['utc_epoch'],timezone.utc).isoformat(),
    vm_state='running; idle except own read-only observer',
    recognized_scientific_processes=r['scientific_processes'],received_jobs=135,
    boot_id=r['boot_id'],shutdown_armed=False,vm_stopped=False,
    remote_writes=0,remaining_disk_bytes=r['disk_free'],disk_floor_bytes=8*1024**3,
    disk_floor_passed=r['disk_free']>=8*1024**3,
    old_heartbeat_status=a['status'],old_heartbeat_sha256=sha(automation),
    preservation_sha256=sha(HERE/'PRESERVATION.json'),
    census_result_sha256=sha(census/'result.json'),
    second_runtime_audit_started=False,new_solves=0,new_H=0,
    publication_ready=False,new_window_authorized=False,
    scientific_claims_unchanged=True,
    limitation='Point-in-time comm-name census, not an arbitrary-process semantic proof',
    next_authority_needed='A new bounded research window and a safe storage plan for prospective source work')
with (HERE/'CLOSURE.json').open('x',encoding='utf8') as f: json.dump(result,f,indent=2)
print(json.dumps(result,indent=2))
