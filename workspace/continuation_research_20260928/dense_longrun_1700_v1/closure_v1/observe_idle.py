"""One root-owned read-only deadline observation; no scientific execution."""
import hashlib
import importlib.util
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parent
LONGRUN = ROOT.parent
ADAPTER = LONGRUN.parent / 'dense_runtime_tools_v1/adapter.py'
SOURCE = LONGRUN.parent / 'vm-observation-start-v1/remote-source.py'


def main():
    assert time.time() >= 1790690400, 'Closure only after the deadline'
    raw = ADAPTER.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == '0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
    spec = importlib.util.spec_from_file_location('deadline_readonly_adapter', ADAPTER)
    adapter = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(ADAPTER), 'exec'), adapter.__dict__)
    stored = adapter.pinned(SOURCE, 'b141ba146f04d3ab49af77a16418072c481d56aa9cd06a698aed6a44de2d40be')
    remote = stored.replace(b'\r\n', b'\n')
    assert hashlib.sha256(remote).hexdigest() == 'eb0e8b3a68de1d0a4f2ab62c044ca57413f7bf0c20701a23849f7967ec428ae7'
    c = adapter.low_control()
    capture, stdout = c.run_once(ROOT, 'remote-idle-v1', c.ssh('13.49.240.46'), remote.decode(), 60)
    value = json.loads(stdout)
    c.save(capture / 'result.json', value)
    state = value['guard']['state']
    assert value['instance_id'] == 'i-05427334d0e0bf830'
    assert value['boot_id'] == 'f8e6ec29-0289-483e-b26e-de0fb325fd54'
    assert value['utc_epoch'] >= 1790690400
    assert value['scientific_processes'] == []
    assert all(j['phase'] == 'received' for j in state['jobs'].values())
    assert not state['requested'] and state['deadline_uptime'] is None
    assert state['phase'] != 'poweroff_requested'
    assert value['cs_python_sha256'] == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
    job = state['jobs']['qeq-denseabi27-20260928-longrun-v1']
    assert job['phase'] == 'received' and job['exit_code'] == 0
    assert job['boot_id'] == value['boot_id']
    assert job['receipt_sha256'] == '43116ec3763dd873d7936612f9e26c0985befdfe1136a49c79d1121c2ae12459'
    summary = dict(status='PASS_DEADLINE_READ_ONLY_IDLE_VM', observed_epoch=value['utc_epoch'],
        instance_id=value['instance_id'], boot_id=value['boot_id'],
        scientific_processes=[], process_census_scope='Frozen /proc comm-name simulator/compiler/container census; not arbitrary process semantics',
        received_jobs=len(state['jobs']), shutdown_requested=False, shutdown_deadline=None,
        remote_writes=0, scientific_launches=0, job=job)
    c.save(ROOT / 'idle-summary.json', summary)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
