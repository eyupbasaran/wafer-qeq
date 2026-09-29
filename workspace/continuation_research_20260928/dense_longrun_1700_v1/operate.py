"""Explicit root-only calls for the user-authorized long operation; no retries."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parents[1]
ADAPTER = ROOT.parent / 'dense_runtime_tools_v1/adapter.py'
ADAPTER_SHA = '0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
BUILDER = ROOT / 'preparation_tools/builder.py'
BUILDER_SHA = '13a93a3124e6df41e287f365e2044b54525228b28b5becb62f364f038e71bc44'
OBSERVATION_SHA = '206809af0b4d812bca329acc4f9f8788f221a403350aed1ffeeb7f389e078f50'
AUTHORITY = ROOT / 'root-authority-v1'
JOB = 'qeq-denseabi27-20260928-longrun-v1'
OUTPUT = ROOT / JOB
DEADLINE = 1790690400  # 2026-09-29 14:00 UTC, 17:00 Europe/Istanbul
RUNTIME = 61200  # 17 hours including driver setup/readback/stop, not completion promise


def adapter_module():
    raw = ADAPTER.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ADAPTER_SHA:
        raise ValueError('Exact reviewed outer adapter')
    spec = importlib.util.spec_from_file_location('root_dense_longrun_adapter', ADAPTER)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(ADAPTER), 'exec'), module.__dict__)
    return module


def builder_plan(adapter):
    raw = adapter.pinned(BUILDER, BUILDER_SHA)
    spec = importlib.util.spec_from_file_location('root_dense_longrun_builder', BUILDER)
    builder = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(BUILDER), 'exec'), builder.__dict__)
    admission = adapter.regular(WORKSPACE / builder.ADMISSION_PATH)
    return builder.build_plan(admission)


def bind(adapter):
    c = adapter.low_control()
    observation = json.loads(adapter.pinned(ROOT / 'vm-observation-v1/result.json', OBSERVATION_SHA))
    state = observation['guard']['state']
    adapter.need(observation['scientific_processes'] == [] and
                 all(j['phase'] == 'received' for j in state['jobs'].values()) and
                 not state['requested'] and state['deadline_uptime'] is None,
                 'Actual idle keep-on observation')
    adapter.need(0 <= time.time() - observation['utc_epoch'] < 3600,
                 'Recent observed boot; bootstrap will recheck before writes')
    plan = builder_plan(adapter)
    contract = adapter.module('abi27_contract')
    contract.trust_document(plan['trust_raw'], plan['trust_sha256'])
    window = dict(schema='dense-abi27-explicit-future-window-v1',
        status='EXPLICIT_USER_AUTHORIZATION_RECORDED',
        authorization_reference='User message on 2026-09-28 after 19:52 UTC explicitly extends to tomorrow 17:00 Europe/Istanbul, permits launch, and requires advance notice; see RESEARCH_WINDOW_1700.md and original conversation.',
        not_before_epoch=1790625540, deadline_epoch=DEADLINE, runtime_seconds=RUNTIME,
        instance_id=observation['instance_id'], boot_id=observation['boot_id'],
        ip='13.49.240.46', job=JOB, namespace='/home/ubuntu/' + JOB,
        guard_sha256=observation['guard_sha256'],
        admission_sha256='b03119a35a18662d3266cf237ad3048d60cbfb104b73fcbfa7eb1bc190bd0ef6',
        provenance_binding_sha256=plan['trust_sha256'], automatic_retry=False,
        shutdown_requested=False, physical_hardware_allowed=False)
    window_raw = json.dumps(window, indent=2, sort_keys=True, allow_nan=False).encode()
    window_sha = adapter.ident(window_raw)['sha256']
    _, bounds = adapter.module('window').validate(window_raw, window_sha, time.time(), True)
    AUTHORITY.mkdir(exist_ok=False)
    c.save_bytes(AUTHORITY / 'authorization.json', window_raw)
    c.save_bytes(AUTHORITY / 'provenance-binding.json', plan['trust_raw'])
    result = dict(status='PASS_ROOT_PROSPECTIVE_BINDING_ONLY',
        authorization=adapter.ident(window_raw), provenance=adapter.ident(plan['trust_raw']),
        observation_sha256=OBSERVATION_SHA, builder_sha256=BUILDER_SHA,
        adapter_sha256=ADAPTER_SHA, job=JOB, namespace=window['namespace'],
        runtime_seconds=RUNTIME, whole_operation_seconds=bounds['whole_operation_seconds'],
        deadline_epoch=DEADLINE, scientific_files=len(plan['scientific_pairs']),
        local_producers=len(plan['producer_pairs']),
        actual_payload_verified=False, scientific_launches=0, network_connections=0)
    c.save(AUTHORITY / 'root-bindings.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('bind', 'prepare', 'prepared', 'launch', 'progress', 'collect', 'verify-ack', 'ack'))
    parser.add_argument('--window-sha256')
    args = parser.parse_args()
    adapter = adapter_module()
    if args.action == 'bind':
        adapter.need(args.window_sha256 is None, 'New binding has no earlier window SHA')
        result = bind(adapter)
    else:
        adapter.need(args.window_sha256 is not None, 'Root supplies separately frozen window SHA')
        window_raw = adapter.regular(AUTHORITY / 'authorization.json')
        window, _ = adapter.module('window').validate(window_raw, args.window_sha256, time.time(),
            args.action in ('prepare', 'launch'))
        adapter.need(window['job'] == JOB and window['deadline_epoch'] == DEADLINE and
                     window['runtime_seconds'] == RUNTIME, 'This one fixed operation')
        if args.action == 'prepare':
            plan = builder_plan(adapter)
            trust_raw = adapter.regular(AUTHORITY / 'provenance-binding.json')
            adapter.need(trust_raw == plan['trust_raw'], 'Independently preserved exact trust bytes')
            result = adapter.prepare(workspace_root=WORKSPACE,
                scientific_pairs=plan['scientific_pairs'], producer_pairs=plan['producer_pairs'],
                window_raw=window_raw, window_sha256=args.window_sha256,
                trust_raw=trust_raw, trust_sha256=window['provenance_binding_sha256'], output=OUTPUT)
        elif args.action == 'prepared':
            value = adapter.prepared(OUTPUT, args.window_sha256)
            result = dict(status='PASS_ACTUAL_PREPARED_PACKAGE', package=value['package'],
                          bootstrap=value['bootstrap'], job=JOB, scientific_launches=0)
        elif args.action == 'launch':
            result = adapter.launch(OUTPUT, args.window_sha256)
        elif args.action in ('progress', 'collect'):
            result = adapter.collect(OUTPUT, args.window_sha256, progress=args.action == 'progress')
        else:
            result = adapter.acknowledge(OUTPUT, args.window_sha256, verify_only=args.action == 'verify-ack')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
