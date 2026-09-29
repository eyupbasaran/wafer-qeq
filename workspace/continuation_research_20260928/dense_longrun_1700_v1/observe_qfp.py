"""Root-owned single bounded read-only QFP observation of the existing launch."""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ADAPTER = ROOT.parent / 'dense_runtime_tools_v1/adapter.py'
ADAPTER_SHA = '0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
OBSERVER = ROOT / 'qfp_observation_v1/observer.py'
OBSERVER_SHA = '677e402eb335eb7e0375f7487d5cef4b708859a0bef52551cac0025a32ff5db0'
WINDOW_SHA = 'd9211b39cbfdc06748b92c3fad43e3f991d6527a94cbcbc90081e1c105ced486'
FIRST_PROGRESS_SHA = 'a54b2ac0e8cf22d403215e537b748a5bf44ca1e623cb8593b67a220de9e1d42c'
OUTPUT = ROOT / 'qeq-denseabi27-20260928-longrun-v1'


def main():
    raw = ADAPTER.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ADAPTER_SHA:
        raise ValueError('Unchanged reviewed adapter required')
    spec = importlib.util.spec_from_file_location('qfp_root_adapter', ADAPTER)
    adapter = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(ADAPTER), 'exec'), adapter.__dict__)
    raw = adapter.pinned(OBSERVER, OBSERVER_SHA)
    spec = importlib.util.spec_from_file_location('qfp_root_observer', OBSERVER)
    observer = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(OBSERVER), 'exec'), observer.__dict__)
    prepared = adapter.prepared(OUTPUT, WINDOW_SHA)
    manifest = prepared['manifest']
    manifest_raw = json.dumps(manifest, indent=2, allow_nan=False).encode()
    first = json.loads(adapter.pinned(OUTPUT / 'progress-v1/result.json', FIRST_PROGRESS_SHA))
    adapter.need(first['job'] == manifest['job'] and first['namespace'] == manifest['namespace'],
                 'Exact preserved first launched-owner observation')
    owners = {name: first['records'][name] for name in observer.OWNER_PATHS}
    source = observer.render(job=manifest['job'], namespace=manifest['namespace'],
        boot_id=manifest['boot_id'], manifest_sha256=adapter.ident(manifest_raw)['sha256'], owners=owners)
    c = adapter.low_control()
    capture, stdout = c.run_once(OUTPUT, c.next_capture(OUTPUT, 'qfp-v'),
                                prepared['command'], source, 60)
    adapter.need(len(stdout) <= 1048576, 'Bounded returned observation')
    result = json.loads(stdout)
    adapter.need(result['status'] == 'PASS_READ_ONLY_QFP_SNAPSHOT' and
                 result['job'] == manifest['job'] and result['namespace'] == manifest['namespace'] and
                 result['boot_id'] == manifest['boot_id'] and
                 result['manifest_sha256'] == adapter.ident(manifest_raw)['sha256'], 'Exact QFP observation join')
    c.save(capture / 'result.json', result)
    print(json.dumps(dict(capture=str(capture), snapshot_ended_epoch=result['snapshot_ended_epoch'],
        owners_after=result['owners_after'],
        logs={name: dict(present=value['present'], observed_bytes=value.get('observed_bytes'),
                        uncaptured_middle_bytes=value.get('uncaptured_middle_bytes'),
                        qfp=value['qfp'], excerpt=value.get('excerpt'))
              for name,value in result['logs'].items()},
        remote_writes=0, scientific_success_claimed=False,
        per_H_wall_timestamps_proven=False), indent=2))


if __name__ == '__main__':
    main()
