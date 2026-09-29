"""Read-only saved-output audit of the sole E3e compile; no remote actions."""
from datetime import datetime, timezone
import hashlib, json, subprocess, sys, time
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parent
T = H / 'compile-v1/retrieval-v1/retrieved'

def ident(p):
    b = p.read_bytes()
    return dict(bytes=len(b), sha256=hashlib.sha256(b).hexdigest())

def read(p):
    return json.loads(p.read_bytes())

def save(p, obj):
    with p.open('x', encoding='utf8') as f:
        json.dump(obj, f, indent=2)
        f.write('\n')

def main():
    out = H / 'terminal-audit-v1'
    out.mkdir()
    start = time.monotonic()
    digest = 'a3961d81442d67a9a60ef15d97e15dff54e3bc062bb6b98c422389c5a2c476e2'
    assert ident(T/'retrieval-manifest.json')['sha256'] == digest
    receipt = read(T/'retrieval-manifest.json')
    assert {p.relative_to(T).as_posix() for p in T.rglob('*') if p.is_file()} == set(receipt['files']) | {'retrieval-manifest.json'}
    for rel, pin in receipt['files'].items():
        assert ident(T/rel) == pin, rel
    op = read(T/'operation.json')
    proc = read(T/'logs/compile.status.json')
    assert op['status'] == 'FAIL_COMPILE' and op['compile_invocations'] == 1 and op['runtime_sessions_requested'] == 0
    assert proc['returncode'] == 1 and proc['known_terminated'] and not proc['descendants_after_leader_exit']
    for key in ('timeout', 'trace_limit_exceeded', 'simlog_limit_exceeded', 'hostlog_limit_exceeded', 'monitor_error', 'spawn_error', 'termination', 'simulator_fatal'):
        assert not proc[key], key
    for ext in ('*.elf', '*.o', '*.map'):
        assert not list(T.rglob(ext)), ext
    ack = read(H/'compile-v1/acknowledgement-v1/result.json')
    assert ack['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256'] == digest
    assert ack['all_jobs_received'] and not ack['shutdown_requested'] and ack['deadline_uptime'] is None
    closure = read(H/'closure-v1/summary.json')
    assert closure['status'] == 'PASS_PINNED_IDLE_UNARMED_VM' and closure['received_jobs'] == 128
    assert closure['boot_id'] == 'f8e6ec29-0289-483e-b26e-de0fb325fd54'
    assert closure['instance_id'] == 'i-05427334d0e0bf830'
    assert closure['scientific_processes'] == [] and not closure['shutdown_requested']
    c = R/'fsai_compact_control_design_20260929_v1/candidate-v1'
    assert ident(c/'manifest.json')['sha256'] == '0cf7dacdef2e7db3cac7db07711a40ba8bd2af08b2765ca5478ca36de8ea578b'
    sources = read(c/'manifest.json')['sources']
    for rel, pin in sources.items():
        assert ident(c/'source'/rel) == ident(T/'source'/rel) == pin, rel
    ancestor_pins = {
        'fsai_native_compile_20260929_v1': '64f84015f963f33c2bf1a7905eb193fcea57102d451cba4ca110a8ba8cbe7f5e',
        'fsai_native_compile_20260929_v2': '6135aca1c3b5897ca621eb243e2cdef68d8130c8b610734db695c88034c1592b',
        'fsai_compact_control_design_20260929_v1': '671726d0007ab7aa445f7b626274302830ec13b8228887d71e227dbb30cae550',
    }
    ancestors = {}
    for ns, pin in ancestor_pins.items():
        m = R/ns/'SHA256_MANIFEST.json'
        assert ident(m)['sha256'] == pin
        files = read(m)['files']
        for rel, fp in files.items():
            assert ident(R/ns/rel) == fp, (ns, rel)
        ancestors[ns] = dict(manifest_sha256=pin, preserved_files=len(files))
    command = [sys.executable, '-B', str(H/'test_adapter.py')]
    save(out/'tests.intent.json', dict(command=command, timeout_seconds=60, remote_actions=0))
    with (out/'tests.stdout').open('xb') as stdout, (out/'tests.stderr').open('xb') as stderr:
        tested = subprocess.run(command, stdout=stdout, stderr=stderr, timeout=60, cwd=R)
    save(out/'tests.result.json', dict(returncode=tested.returncode, stdout=ident(out/'tests.stdout'), stderr=ident(out/'tests.stderr')))
    assert tested.returncode == 0
    assert 'Ran 9 tests' in (out/'tests.stderr').read_text()
    errors = (T/'logs/compile.stderr').read_text()
    assert 'ran out of PE memory' in errors
    result = dict(status='PASS_CUSTODY_AUDIT_OF_COMPACT_LINK_MEMORY_FAILURE',
        audited_utc=datetime.now(timezone.utc).isoformat(), compiler_invocations=1, simulator_sessions=0,
        compiler_wall_seconds=proc['wall_seconds'], receipt_sha256=digest, receipt_files=len(receipt['files']),
        candidate_source_files_verified=len(sources), adapter_tests_passed=9, ancestors=ancestors,
        retrieved_and_acknowledged=True, complete_fit_gate='FAIL_LINK_MEMORY',
        retained_current_ELF_images=0, retained_current_object_or_map_files=0,
        exact_overflow_bytes=None, failed_owner_attribution=None,
        diagnostic_occurrences={s:errors.count(s) for s in ('data (section .bss)', 'task table', 'data (section .data.hi)')},
        stdout=ident(T/'logs/compile.stdout'), final_VM_observation=closure,
        limitations=[
            'Same-author saved-output audit; not an external independent validation.',
            'Verbose section and symbol tables are interleaved by two compiler workers; no per-owner sizes are certified.',
            'Diagnostic occurrence counts are not distinct PE counts.',
            'No linked ELF/object/map survives; exact overflow and allocation attribution remain unavailable.',
            'No native factor arithmetic, FSAI-PCG or accepted-solution speedup was qualified.',
            'Historical ABI30 memory accounting does not substitute for a linked ABI31 image.',
        ], analysis_seconds=time.monotonic()-start)
    save(out/'result.json', result)
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
