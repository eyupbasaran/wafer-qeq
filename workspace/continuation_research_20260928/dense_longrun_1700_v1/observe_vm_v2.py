"""One root-owned read-only observation, preserving the pre-SSH v1 failure."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ADAPTER = ROOT.parent / 'dense_runtime_tools_v1/adapter.py'
ADAPTER_SHA = '0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
SOURCE = ROOT.parent / 'vm-observation-start-v1/remote-source.py'
STORED_SOURCE_SHA = 'b141ba146f04d3ab49af77a16418072c481d56aa9cd06a698aed6a44de2d40be'
LF_SOURCE_SHA = 'eb0e8b3a68de1d0a4f2ab62c044ca57413f7bf0c20701a23849f7967ec428ae7'


def main():
    raw = ADAPTER.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ADAPTER_SHA:
        raise ValueError('Unchanged reviewed outer adapter required')
    spec = importlib.util.spec_from_file_location('longrun_observation_adapter_v2', ADAPTER)
    adapter = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(ADAPTER), 'exec'), adapter.__dict__)
    stored = adapter.pinned(SOURCE, STORED_SOURCE_SHA)
    remote = stored.replace(b'\r\n', b'\n')
    assert hashlib.sha256(remote).hexdigest() == LF_SOURCE_SHA
    c = adapter.low_control()
    capture, stdout = c.run_once(ROOT, 'vm-observation-v1', c.ssh('13.49.240.46'),
                                remote.decode(), 60)
    value = json.loads(stdout)
    c.save(capture / 'result.json', value)
    state = value['guard']['state']
    assert value['instance_id'] == 'i-05427334d0e0bf830'
    assert value['boot_id'] == 'f8e6ec29-0289-483e-b26e-de0fb325fd54'
    assert value['scientific_processes'] == []
    assert all(j['phase'] == 'received' for j in state['jobs'].values())
    assert not state['requested'] and state['deadline_uptime'] is None
    assert state['phase'] != 'poweroff_requested'
    assert value['cs_python_sha256'] == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
    print(json.dumps(dict(status='PASS_READ_ONLY_IDLE_VM_OBSERVATION',
        instance_id=value['instance_id'], boot_id=value['boot_id'],
        observed_epoch=value['utc_epoch'], cpu_count=value['cpu_count'],
        load_average=value['load_average'], disk_free=value['disk_free'],
        received_jobs=len(state['jobs']), scientific_processes=[],
        shutdown_requested=state['requested'], shutdown_deadline=state['deadline_uptime'],
        remote_writes=0, scientific_launches=0), indent=2))


if __name__ == '__main__':
    main()
