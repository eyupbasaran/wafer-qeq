"""Once-only additive stronger-control screen, not a retry of any prior arm."""
from pathlib import Path

source = (Path(__file__).resolve().parent/'run_tight_control.py').read_text()
changes = {
    "'tight_control_protocol_v1.json'":"'tight_control_protocol_v2.json'",
    "'tight_control_admission_v1.json'":"'tight_control_admission_v2.json'",
    "+'-v1'":"+'-v2'",
    "str(HERE/'tight_control.py'),":"str(HERE/'tight_control_v2.py'),'--file',str(HERE/'tight_control.py'),",
}
for old,new in changes.items():
    assert source.count(old)>=1,(old,source.count(old))
    source = source.replace(old,new)
exec(compile(source,'registered-additive-control-runner-v2','exec'))
