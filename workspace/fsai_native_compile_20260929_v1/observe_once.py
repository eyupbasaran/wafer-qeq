"""One explicit read-only pinned VM census; no startup, shutdown or science."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
ADAPTER=ROOT/'continuation_research_20260928/dense_runtime_tools_v1/adapter.py'
SOURCE=ROOT/'continuation_research_20260928/vm-observation-start-v1/remote-source.py'

def main():
    name=sys.argv[1]
    assert name in ('preflight-v1','prelaunch-v1','closure-v1')
    raw=ADAPTER.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
    spec=importlib.util.spec_from_file_location('e3b_readonly_adapter',ADAPTER)
    adapter=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(ADAPTER),'exec'),adapter.__dict__)
    remote=adapter.pinned(SOURCE,'b141ba146f04d3ab49af77a16418072c481d56aa9cd06a698aed6a44de2d40be').replace(b'\r\n',b'\n')
    assert hashlib.sha256(remote).hexdigest()=='eb0e8b3a68de1d0a4f2ab62c044ca57413f7bf0c20701a23849f7967ec428ae7'
    code='import signal\nsignal.alarm(55)\n'+remote.decode()
    control=adapter.low_control()
    capture, stdout=control.run_once(HERE,name,control.ssh('13.49.240.46'),code,60)
    value=json.loads(stdout); control.save(capture/'result.json',value)
    state=value['guard']['state']
    assert value['instance_id']=='i-05427334d0e0bf830'
    assert value['boot_id']=='f8e6ec29-0289-483e-b26e-de0fb325fd54'
    assert value['scientific_processes']==[]
    assert all(j['phase']=='received' for j in state['jobs'].values())
    assert not state['requested'] and state['deadline_uptime'] is None
    assert state['phase']!='poweroff_requested'
    assert value['cs_python_sha256']=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
    summary=dict(status='PASS_PINNED_IDLE_UNARMED_VM',observed_epoch=value['utc_epoch'],
        checked_utc=datetime.now(timezone.utc).isoformat(),instance_id=value['instance_id'],
        boot_id=value['boot_id'],received_jobs=len(state['jobs']),shutdown_requested=False,
        scientific_processes=[],remote_writes=0,science_launched=False,
        process_scope='Preserved /proc comm-name census, not arbitrary-process semantic proof')
    control.save(capture/'summary.json',summary)
    print(json.dumps(summary))

if __name__=='__main__':main()
