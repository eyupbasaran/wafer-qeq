"""One fresh compile-only transport for a resident pilot; never runs on import."""
from __future__ import annotations
import argparse
import base64
import json
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
BASE = WORKSPACE / 'continuation_research_20260912/full3000_operator_v1'
sys.path.insert(0, str(BASE))
import runtime_once as t
import static_init_once as verifier

PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25,
              max_local_nnz=1380, max_local_nnz_cols=75, max_local_nnz_rows=120,
              local_vec_sz=3, local_out_vec_sz=3, y_pad_start_row_idx=120)
SSH = ['C:/Windows/System32/OpenSSH/ssh.exe', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem',
       '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'HostKeyAlias=13.48.56.68',
       '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=10',
       '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=2',
       'ubuntu@13.60.206.150', '/usr/bin/python3 -B -']

def once(text, old, new):
    t.need(text.count(old) == 1, 'One reviewed bootstrap anchor: ' + old)
    return text.replace(old, new, 1)

def bootstrap():
    code = once(t.BOOTSTRAP, "str(root/'runtime_remote.py')", "str(root/'compile_remote.py')")
    code = once(code, "need(operation['compile_invocations']==0,'Runtime-only scope')",
                "need(operation['compile_invocations'] in (0,1),'At most one compiler')\n"
                "need(operation['runtime_sessions_requested']==0 and operation['scientific_entrypoints']==0,'Compile-only scope')\n"
                "if operation['compile_invocations']:\n"
                "    need(json.loads((root/'logs/compile.status.json').read_text())['known_terminated'] is True,'Compiler custody')")
    compile(code, 'resident-compile-bootstrap', 'exec')
    return code

def freeze(candidate: Path, attempt: Path):
    t.need(re.fullmatch(r'compile-v[1-9][0-9]*', attempt.name), 'Fresh compile-vN required')
    t.need(not attempt.exists(), 'No attempt overwrite')
    generated_raw = t.regular_bytes(candidate / 'manifest.json')
    generated = json.loads(generated_raw)
    t.need(generated['status'] == 'PASS_HOST_SOURCE_AND_INPUT_PREPARATION_NOT_COMPILED', 'Source preparation gate')
    actual = {}
    for p in candidate.rglob('*'):
        t.need(not p.is_symlink(), 'No candidate links')
        if p.is_file():
            actual[p.relative_to(candidate).as_posix()] = t.regular_bytes(p)
    t.need(set(actual) == set(generated['files']) | {'manifest.json'}, 'Closed generated candidate')
    for name, spec in generated['files'].items():
        t.need(t.item(actual[name]) == spec, 'Frozen candidate ' + name)
    files = {n: raw for n, raw in actual.items() if n != 'manifest.json'}
    files['source-generation-manifest.json'] = generated_raw
    files['initializer-manifest.json'] = actual['provenance/initializer-manifest.json']
    files['compile_remote.py'] = t.regular_bytes(HERE / 'compile_remote.py')
    files['elf_initializers.py'] = t.regular_bytes(BASE / 'permutation_storage_v1/elf_initializers.py')
    receipt_raw = t.regular_bytes(t.COMPILED / 'retrieval-manifest.json')
    t.need(t.sha(receipt_raw) == t.COMPILE_RECEIPT, 'Pinned original compile receipt')
    proof = json.loads(receipt_raw)
    for name in ('process_support.py', 'elf_gate.py'):
        raw = t.regular_bytes(t.COMPILED / name)
        t.need(t.item(raw) == proof['files'][name], 'Pinned support ' + name)
        files[name] = raw
    t.need(t.sha(files['elf_initializers.py']) ==
           t.sha(t.regular_bytes(BASE / 'permutation-compile-v1/retrieved/elf_initializers.py')),
           'Initializer inspector matches qualified seed0 compile')
    for name, raw in files.items():
        if name.endswith('.py'):
            compile(raw, name, 'exec')
    manifest = dict(remote_namespace='/home/ubuntu/qeq-resident-pcg-20260914-' + attempt.name,
                    deadline_epoch=time.time() + 2400, compile_seconds=1200,
                    bounds=dict(compile_seconds=1200, runner_seconds=1380, outer_seconds=1440, transport_seconds=1800),
                    compile_invocations=1, runtime_sessions=0, scientific_entrypoints=0,
                    representation='symmetric-seed0-permutation', permutation_seed=0,
                    params=PARAMS, static_limit_bytes=48128,
                    source_kernel_sha256=t.sha(files['source/kernel.csl']),
                    source_layout_sha256=t.sha(files['source/layout.csl']),
                    input_arrays_sha256='9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1',
                    source_generation_manifest_sha256=t.sha(generated_raw),
                    initializer_manifest_sha256=t.sha(files['initializer-manifest.json']),
                    files={n: t.item(raw) for n, raw in files.items()})
    files['package-manifest.json'] = json.dumps(manifest, indent=2).encode()
    raw = t.pack(files)
    attempt.mkdir(exist_ok=False)
    with (attempt / 'package.tar.gz').open('xb') as f: f.write(raw)
    t.save(attempt / 'intent.json', dict(action='resident_two_update_compile_only', manifest=manifest,
           candidate=str(candidate.resolve()), package_sha256=t.sha(raw),
           ssh_processes_requested=1, automatic_retry=False, runtime_sessions=0,
           compiler_invocations=1, guard_acknowledgement=False, arm_shutdown=False))
    return raw, manifest

def launch(candidate: Path, attempt: Path):
    raw, manifest = freeze(candidate, attempt)
    job = 'resident-pcg-' + attempt.name + '-20260914'
    code = '\n'.join(['namespace=' + repr(manifest['remote_namespace']), 'job=' + repr(job),
        'guard_sha=' + repr(t.GUARD_SHA), 'deadline_epoch=' + repr(manifest['deadline_epoch']),
        'package_sha=' + repr(t.sha(raw)), 'package64=' + repr(base64.b64encode(raw).decode()), bootstrap()])
    compile(code, 'resident-compile-launch', 'exec')
    with (attempt / 'bootstrap.py').open('x', encoding='utf8') as f: f.write(code)
    for name, path in [('launch-source.py', Path(__file__)), ('transport-source.py', Path(t.__file__)),
                       ('verification-source.py', Path(verifier.__file__))]:
        with (attempt / name).open('xb') as f: f.write(t.regular_bytes(path))
    start = time.monotonic()
    result = dict(status='FAIL_TRANSPORT', ssh_processes_requested=1, returncode=None,
                  automatic_retry=False, guard_acknowledgement=False, arm_shutdown=False)
    try:
        with (attempt / 'stdout.txt').open('xb') as out, (attempt / 'stderr.txt').open('xb') as err:
            child = subprocess.run(SSH, input=code.encode(), stdout=out, stderr=err, timeout=1800)
        result['returncode'] = child.returncode
        t.need(child.returncode == 0, 'SSH failed; no retry')
        lines = (attempt / 'stdout.txt').read_text().splitlines()
        evidence = [json.loads(s[9:]) for s in lines if s.startswith('EVIDENCE ')]
        complete = [json.loads(s[9:]) for s in lines if s.startswith('COMPLETE ')]
        registered = [s[11:] for s in lines if s.startswith('REGISTERED ')]
        t.need(len(evidence) == len(complete) == 1 and registered == [job], 'One complete registered evidence frame')
        e = evidence[0]
        returned = base64.b64decode(e['base64'], validate=True)
        t.need(t.item(returned) == dict(bytes=e['bytes'], sha256=e['sha256']), 'Return archive identity')
        with (attempt / 'evidence.tar.gz').open('xb') as f: f.write(returned)
        target = attempt / 'retrieved'
        t.unpack_evidence(returned, target)
        result.update(verifier.verify_return(target, manifest, job, complete[0]))
        t.need(result['operation']['runtime_sessions_requested'] == 0 and
               result['operation']['scientific_entrypoints'] == 0, 'No runtime or science')
        result['status'] = 'PASS_COMPLETE_RETRIEVAL'
    except BaseException as exc:
        result['error'] = repr(exc)
    result['wall_seconds'] = time.monotonic() - start
    t.save(attempt / 'result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_COMPLETE_RETRIEVAL' else 2

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate', type=Path, required=True)
    ap.add_argument('--attempt', required=True)
    a = ap.parse_args()
    if not re.fullmatch(r'compile-v[1-9][0-9]*', a.attempt): ap.error('Fresh compile-vN name required')
    raise SystemExit(launch(a.candidate, HERE / a.attempt))
