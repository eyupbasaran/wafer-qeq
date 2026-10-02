import datetime as dt
import hashlib
import json
from pathlib import Path
R=Path(__file__).resolve().parent
receipt=json.loads((R/'qualification-external-field-original-matrix.json').read_text())
assert '4551' in receipt['guard_failure'] and 'returncode' not in receipt
assert receipt['stdout']['bytes']==receipt['stderr']['bytes']==0
assert not (R/'QUALIFICATION.json').exists() and not (R/'COHORT_COMPLETE.json').exists()
with (R/'TERMINAL_SCOPE.json').open('x',encoding='utf-8') as f:json.dump({
    'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'application_control_blocked_before_first_native_process',
    'successful_compilations':2,'native_processes_started':0,'qualification_solves_completed':0,
    'planned_response_endpoints':288,'completed_response_endpoints':0,'integration_steps':0,
    'policy_error':4551,'blocked_executable_sha256':hashlib.sha256((R/'water-original.exe').read_bytes()).hexdigest(),
    'receipt_sha256':hashlib.sha256((R/'qualification-external-field-original-matrix.json').read_bytes()).hexdigest(),
    'action':'No retry, renaming, unblocking, policy change, rebuild to evade this rejection, or substitution that routes around the blocked executable. Preserve all prepared sources, binaries and failure records.',
    'claim':'No water-response result. The previously completed, distinct upstream static-regression study remains separately documented; it is not this response test.'},f,indent=2)
