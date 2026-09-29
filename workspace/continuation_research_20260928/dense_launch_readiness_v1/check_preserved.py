"""Read-only integrity/accounting; no SDK, solver, subprocess or candidate generation."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
I = ROOT / 'continuation_research_20260926/resident_integration_v1'
STATIC = ROOT / 'continuation_research_20260926/resident_compile_static_audit_v1/result-v1/result.json'
PINS = {
    STATIC: '11e8fe754d99d9d643c7102e18a528019f226e9dcc01a626db76a43cb4cb8d86',
    I/'candidate-v2/dense/manifest.json': '885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609',
    I/'portable-v1/driver.py': 'a9815d1d09a761d5224d9b60f1e805085d20b55cb757d43cf61f11de9e61c67a',
    I/'portable-v1/contract.py': 'f5aba2116596a62ee894c361046ca4ecfd91ea0dbac358a503d1d99c85ce38b6',
    I/'portable-v1/fixture/manifest.json': '412e64fd6b71437bb7fbcd1205b88e5b648881b427cc0bf5e7ebb59c952f430d',
    I/'portable-v1/fixture/inputs.npz': 'd292c85633b69cad6bde9135f4ad0cd8f391fe95896adba9fc10b16fca11d38a',
    I/'portable-v1/fixture/initialization.npz': 'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b',
    I/'endpoint_audit.py': '4c4f9973723de37364b630cfbc4f2277c0ee2ee5d549ecae75bdc93d702c9e13',
    I/'raw_audit.py': '254f3eb2bb497b8d3ef2c907241f32e8e7af6471ee575e2f55d2b762d6234e76',
}


def need(ok, label):
    if not ok:
        raise ValueError(label)


def raw(path):
    need(path.is_file() and not path.is_symlink(), 'Regular evidence file')
    before = path.stat()
    value = path.read_bytes()
    after = path.stat()
    need((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'Stable evidence file')
    return value


def identity(value):
    return dict(bytes=len(value), sha256=hashlib.sha256(value).hexdigest())


def inventory(folder):
    out = {}
    need(folder.is_dir() and not folder.is_symlink(), 'Regular evidence directory')
    for path in sorted(folder.rglob('*')):
        need(not path.is_symlink(), 'No links in inventory')
        if path.is_file():
            out[path.relative_to(folder).as_posix()] = identity(raw(path))
    return out


def main():
    ids = {}
    for path, pin in PINS.items():
        ids[path.relative_to(ROOT).as_posix()] = identity(raw(path))
        need(ids[path.relative_to(ROOT).as_posix()]['sha256'] == pin, 'Exact preserved pin '+str(path))
    s = json.loads(raw(STATIC))
    manifest = json.loads(raw(I/'candidate-v2/dense/manifest.json'))
    need(s['status'] == 'PASS_RESIDENT_COMPILE_STATIC_CSR_AND_MEMORY_ONLY', 'Stored static proof')
    need(s['source_inventory'] == manifest['sources'], 'Source proof joins candidate inventory')
    retrieved = I/'dense_compile_v1/retrieval-v1/retrieved'
    checks = {}
    for label, folder, expected in (
        ('candidate_source', I/'candidate-v2/dense/source', s['source_inventory']),
        ('returned_source', retrieved/'source', s['source_inventory']),
        ('returned_build', retrieved/'build', s['build_inventory']),
    ):
        actual = inventory(folder)
        need(actual == expected, 'Closed exact '+label)
        checks[label] = dict(files=len(actual), bytes=sum(r['bytes'] for r in actual.values()))
    for name, expected in s['evidence_files'].items():
        need(identity(raw(STATIC.parent/name)) == expected, 'Preserved static companion '+name)
    ack_path = I/'dense_compile_v1/acknowledgement-v1/result.json'
    ack = json.loads(raw(ack_path))
    need(ack['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' and
         ack['receipt_sha256'] == s['compile_receipt_sha256'] and ack['all_jobs_received'] is True,
         'Preserved acknowledgement result joins static compile receipt')
    tests = {}
    for name in ('tests-v2', 'input-tests-v1', 'endpoint-tests-v2', 'runtime-tests-v1'):
        path=I/name/'result.json'; t=json.loads(raw(path))
        need(t['passed'] is True and t['returncode'] == 0 and t['known_terminated'] is True,
             'Preserved bounded test pass '+name)
        tests[name] = dict(result=identity(raw(path)), wall_seconds=t['wall_seconds'], rerun=False)
    kernel=raw(I/'candidate-v2/dense/source/kernel.csl').decode()
    for token in ('pilot_status[23] = 27', 'PILOT_MAX_UPDATES: u32 = 200',
                  'PILOT_MAX_H: u32 = 400', 'pilot_q[j] = 0.0;', 'qfp_root(1, 27)',
                  'qfp_root(2,', 'qfp_root(3,', 'qfp_root(9,'):
        need(token in kernel, 'Source invariant '+token)
    measured_root = ROOT/'continuation_research_20260926/dense_natural_runtime_v1/retrieval-v1/retrieved'
    run=json.loads(raw(measured_root/'logs/runtime.status.json'))
    capture=json.loads(raw(measured_root/'output/capture.json'))
    need(run['status']=='PASS_COMMAND' and run['known_terminated'] is True, 'Measured two-H completion')
    wait=[r for r in capture['operations'] if r.get('key')=='final_input_bits']
    need(len(wait)==1 and wait[0]['complete'] is True, 'Measured post-start wait')
    wait_seconds=wait[0]['host_seconds']
    scenarios=[]
    for label,k,c in [('illustrative_not_native_prediction',52,5),
                       ('iteration_cap_periodic_only',200,13),('maximum_H_cap',200,200)]:
        h=k+c
        scenarios.append(dict(label=label,K=k,C=c,H=h,SUMs=11*k+9*c+5,
            operator_only_cycle_scaled_hours=(89050+h*394442)/877803*wait_seconds/3600,
            pure_prediction_not_bound=True, resident_SUM_cost_included=False,
            retrieval_audit_cost_included=False))
    print(json.dumps(dict(status='PASS_PRESERVED_INTEGRITY_ONLY_NOT_LAUNCH_ADMISSION',
        identities=ids, inventories=checks, stored_static_endpoint=s['static_memory_end'],
        remaining_static_headroom=48128-s['static_memory_end'],
        actual_compile_receipt_sha256=s['compile_receipt_sha256'],
        preserved_ack_result=identity(raw(ack_path)), original_test_evidence=tests,
        source_has_readonly_QFP_progress=True,
        measured_two_H_wall_seconds=run['wall_seconds'], measured_poststart_wait_seconds=wait_seconds,
        planning_scenarios=scenarios, solver_rerun=False, compiler_invocations=0,
        SDK_loaded=False, network=False, fresh_admission_created=False),indent=2,allow_nan=False))


if __name__=='__main__':
    main()
