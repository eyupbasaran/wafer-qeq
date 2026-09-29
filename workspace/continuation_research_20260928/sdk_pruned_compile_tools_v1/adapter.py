"""One bounded compile-only fit test of the reviewed single-block ABI28 prune.

Mechanically adapted from sdk_resident_compile_tools_v1/adapter.py, SHA-256
52908f6ab1d8501510c20b145ae196a943332352102e084ff47b57a4da858fe4.
No host fixture, runtime entrypoint or new numerical operation is packaged.
"""
import hashlib
from pathlib import Path

_BASE = Path(__file__).resolve().parents[2] / 'continuation_research_20260926/sdk_bridge_compile_tools_v2/adapter.py'
_PIN = 'b241e5207e80e50e709ed4984d058c7a4916c2cb862bcef03d0dfa2d9d7c04d1'
CANDIDATE_SHA = '316811350f0bdc109ab1a5a5a204e633ff8810e80ffd20d00453cbd30990f566'


def adapted_source():
    raw = _BASE.read_bytes()
    if _BASE.is_symlink() or hashlib.sha256(raw).hexdigest() != _PIN:
        raise ValueError('Preserved SDK compile adapter changed')
    code = raw.decode()
    edits = [
        ("POLICY='prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1'", "POLICY='sdk-resident-cold-qeq-compile-only-v1'"),
        ("c=load('sdk_bridge_base_control',BASE/'control.py')", "c=load('sdk_resident_pruned_base_control_0928',HERE/'control.py')"),
        ("controller=c.ident(c.regular(BASE/'control.py'))", "controller=c.ident(c.regular(HERE/'control.py'))"),
        ("candidate['params']==dict(pcols=40,prows=25) and candidate['compiler_params']==m['params']", "candidate['compiler_params']==m['params']"),
        ("fixture_input_sha256=INPUT_SHA,execution_policy=POLICY,fault_model=FAULT,", "runtime_inputs_packaged=False,execution_policy=POLICY,fault_model=FAULT,"),
        ("m['fixture_input_sha256']==INPUT_SHA", "m['runtime_inputs_packaged'] is False and m['candidate_manifest_sha256']==CANDIDATE_SHA"),
        ("namespace='/home/ubuntu/qeq-sdkbridge3000-20260926-compile-'+version", "namespace='/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-'+version"),
        ("job='qeq-sdkbridge3000-compile-'+version+'-20260926'", "job='qeq-sdkresident3000-pruned-compile-'+version+'-20260928'"),
        ("'/home/ubuntu/qeq-sdkbridge3000-20260926-compile-v[1-9][0-9]*'", "'/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-v[1-9][0-9]*'"),
        ("time.time()+1680+4020<c.DEADLINE,'Entire compile, prospective runtime and publication window fits'",
         "time.time()+1680<c.DEADLINE,'Entire compile-only operation fits renewed deadline'"),
    ]
    for old, new in edits:
        if code.count(old) != 1:
            raise ValueError('Unique compile adaptation required: ' + old)
        code = code.replace(old, new, 1)
    return code.split("\nif __name__=='__main__':", 1)[0]


exec(compile(adapted_source(), str(_BASE) + '::resident-pruned-0928', 'exec'), globals())


def validate_candidate(c, candidate):
    raw = c.regular(candidate / 'manifest.json')
    c.need(c.ident(raw)['sha256'] == CANDIDATE_SHA, 'Exact independently reviewed pruned ABI28 candidate')
    cm = json.loads(raw)
    c.need(cm['schema'] == 'sdk-resident-cold-qeq-dead-qready-compile-only-source-v1' and
           cm['arm'] == 'sdk' and cm['abi'] == 28 and cm['compiler_params'] == PARAMS,
           'Full3000 SDK resident compile-only scope')
    c.need(cm['compiled_fit'] is False and cm['runtime_qualified'] is False and
           cm['publication_claim'] is False and cm['initial_q'] == 'zero',
           'Source-only cold candidate, no prior execution claim')
    c.need(cm['source_edit'] == dict(only_file='kernel.csl',
           operation='delete unreachable Q_READY branch in barrier_done', deleted_bytes=434,
           other_source_files_identical=1008, ABI_changed=False, input_or_operator_changed=False,
           correctness_or_measurement_contract_changed=False) and
           cm['pruning_parent_manifest']['sha256'] == '6bc46cbec27541c57c5d9f1e0293b33065a55c26caa2a7ac5b0901db30c9bc74',
           'Exact reviewed one-block pruning scope')
    names = set(cm['sources'])
    c.need(len(names) == 1009 and {'kernel.csl','layout.csl','hypersparse_spmv/pe.csl'} <= names and
           {'matrix/pe_%04d.csl' % o for o in range(1000)} <= names, 'All-owner closed source inventory')
    actual = {p.relative_to(candidate/'source').as_posix() for p in (candidate/'source').rglob('*') if p.is_file()}
    c.need(actual == names, 'No unmanifested source')
    files = {'candidate-manifest.json': raw, 'remote_compile.py': remote_source(c)}
    for name, pin in cm['sources'].items():
        c.safe(name)
        data = c.regular(candidate/'source'/name)
        c.need(c.ident(data) == pin, 'Exact resident source ' + name)
        files['source/' + name] = data
    return cm, raw, files


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('FAIL_CLOSED: ' + repr(exc), file=sys.stderr)
        sys.exit(2)
