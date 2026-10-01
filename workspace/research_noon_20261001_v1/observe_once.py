"""Fresh read-only census using the just-confirmed pinned AWS instance address."""
import hashlib
import importlib.util
import json
from pathlib import Path
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ADAPTER = ROOT / 'continuation_research_20260928/dense_runtime_tools_v1/adapter.py'
SOURCE = ROOT / 'continuation_research_20260928/vm-observation-start-v1/remote-source.py'

def main():
    status = json.loads((HERE/'vm-status-v1/stdout.txt').read_text())
    assert status['instance_id'] == 'i-05427334d0e0bf830'
    assert status['region'] == 'eu-north-1' and status['state'] == 'running'
    raw = ADAPTER.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == '0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
    spec = importlib.util.spec_from_file_location('noon_readonly_adapter', ADAPTER)
    adapter = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(ADAPTER), 'exec'), adapter.__dict__)
    remote = adapter.pinned(SOURCE, 'b141ba146f04d3ab49af77a16418072c481d56aa9cd06a698aed6a44de2d40be').replace(b'\r\n', b'\n')
    assert hashlib.sha256(remote).hexdigest() == 'eb0e8b3a68de1d0a4f2ab62c044ca57413f7bf0c20701a23849f7967ec428ae7'
    c = adapter.low_control()
    capture, stdout = c.run_once(HERE, 'vm-census-v1', c.ssh(status['public_ip']),
                                'import signal\nsignal.alarm(55)\n'+remote.decode(), 60)
    value = json.loads(stdout)
    c.save(capture/'result.json', value)
    state = value['guard']['state']
    assert value['instance_id'] == status['instance_id']
    assert value['scientific_processes'] == []
    assert value['guard']['dry_run'] is True and value['guard']['busy'] == []
    assert all(j['phase'] == 'received' for j in state['jobs'].values())
    assert not state['requested'] and state['deadline_uptime'] is None
    assert state['phase'] != 'poweroff_requested'
    assert value['cs_python_sha256'] == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
    summary = dict(status='PASS_PINNED_IDLE_UNARMED_VM',
                   checked_utc=datetime.now(timezone.utc).isoformat(),
                   observed_epoch=value['utc_epoch'], boot_id=value['boot_id'],
                   instance_id=value['instance_id'], received_jobs=len(state['jobs']),
                   science_launched=False, remote_writes=0,
                   process_scope='Pinned /proc comm-name census, not arbitrary-process semantic proof')
    c.save(capture/'summary.json', summary)
    print(json.dumps(summary))

if __name__ == '__main__':
    main()
