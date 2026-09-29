"""Fresh bounded ABI29 CHO105 compile-only adapter. Root dispatches manually.

No runtime fixture, solution, SDK runtime, simulator or scientific call is
packaged. Process ownership, collection and ACK reuse authenticated helpers.
"""
import hashlib
from pathlib import Path

_BASE = Path(__file__).resolve().parents[2] / 'continuation_research_20260926/sdk_bridge_compile_tools_v2/adapter.py'
_PIN = 'b241e5207e80e50e709ed4984d058c7a4916c2cb862bcef03d0dfa2d9d7c04d1'
CANDIDATE_SHA = 'd095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e'


def adapted_source():
    raw = _BASE.read_bytes()
    if _BASE.is_symlink() or hashlib.sha256(raw).hexdigest() != _PIN:
        raise ValueError('Preserved SDK compile adapter changed')
    code = raw.decode()
    edits = [
        ("PARAMS=dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,\n            max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,\n            local_out_vec_sz=3,y_pad_start_row_idx=120)",
         "PARAMS=dict(nrows=105,ncols=105,pcols=5,prows=7,max_local_nnz=294,\n            max_local_nnz_cols=21,max_local_nnz_rows=15,local_vec_sz=3,\n            local_out_vec_sz=3,y_pad_start_row_idx=15)"),
        ("POLICY='prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1'", "POLICY='cho105-sdk-resident-cold-qeq-compile-only-v1'"),
        ("c=load('sdk_bridge_base_control',BASE/'control.py')", "c=load('cho105_base_control_0928',HERE/'control.py')"),
        ("controller=c.ident(c.regular(BASE/'control.py'))", "controller=c.ident(c.regular(HERE/'control.py'))"),
        ("candidate['params']==dict(pcols=40,prows=25) and candidate['compiler_params']==m['params'] and candidate['arm']==m['arm']=='sdk'",
         "candidate['compiler_params']==m['params'] and candidate['schema']=='cho105-sdk-resident-cold-qeq-source-v1' and candidate['abi']==29 and m['arm']=='sdk'"),
        ("fixture_input_sha256=INPUT_SHA,execution_policy=POLICY,fault_model=FAULT,", "runtime_inputs_packaged=False,execution_policy=POLICY,fault_model=FAULT,"),
        ("m['fixture_input_sha256']==INPUT_SHA", "m['runtime_inputs_packaged'] is False"),
        ("namespace='/home/ubuntu/qeq-sdkbridge3000-20260926-compile-'+version", "namespace='/home/ubuntu/qeq-cho105resident-20260928-compile-'+version"),
        ("job='qeq-sdkbridge3000-compile-'+version+'-20260926'", "job='qeq-cho105resident-compile-'+version+'-20260928'"),
        ("'/home/ubuntu/qeq-sdkbridge3000-20260926-compile-v[1-9][0-9]*'", "'/home/ubuntu/qeq-cho105resident-20260928-compile-v[1-9][0-9]*'"),
        ("schema='operator3000-compile-v1'", "schema='cho105-resident-compile-v1'"),
        ("time.time()+1680+4020<c.DEADLINE,'Entire compile, prospective runtime and publication window fits'",
         "time.time()+1680<c.DEADLINE,'Entire bounded compile and evidence publication fit window'"),
    ]
    for old, new in edits:
        if code.count(old) != 1:
            raise ValueError('Unique CHO105 adaptation required: ' + old)
        code = code.replace(old, new, 1)
    return code.split("\nif __name__=='__main__':", 1)[0]


exec(compile(adapted_source(), str(_BASE) + '::cho105-0928', 'exec'), globals())
_sdk_remote_source = remote_source


def remote_source(c):
    code = _sdk_remote_source(c).decode()
    for old, new in [
        ("m['schema']=='operator3000-compile-v1'", "m['schema']=='cho105-resident-compile-v1'"),
        ("'--fabric-dims=47,27'", "'--fabric-dims=12,9'"),
        ('fabric_width=47,offset_x=4,offset_y=1', 'fabric_width=12,offset_x=4,offset_y=1'),
        ("1<=memory['stored_compute_images']<=1000", "memory['stored_compute_images']==35"),
        ("'Bounded full geometry'", "'Bounded exact CHO105 geometry'"),
    ]:
        code = replace_once(code, old, new)
    compile(code, 'cho105-bounded-remote-compile', 'exec')
    return code.encode()


def validate_candidate(c, candidate):
    raw = c.regular(candidate / 'manifest.json')
    c.need(c.ident(raw)['sha256'] == CANDIDATE_SHA, 'Exact reviewed ABI29 CHO105 candidate')
    cm = json.loads(raw)
    c.need(cm['schema'] == 'cho105-sdk-resident-cold-qeq-source-v1' and
           cm['abi'] == 29 and cm['compiler_params'] == PARAMS,
           'Exact105 rows and5x7 full cold solver geometry')
    c.need(cm['compiled_fit'] is False and cm['runtime_qualified'] is False and
           cm['publication_claim'] is False and cm['initial_q'] == 'zero' and
           cm['reference_q_input'] is False and cm['inactive_atom_padding'] == 0 and
           cm['max_updates'] == 200 and cm['max_h'] == 400 and cm['checkpoint_period'] == 16 and
           cm['online_tolerance'] == 5e-7 and cm['neutrality_tolerance'] == 2.0**-24,
           'Unchanged cold-source numerical contract')
    names = set(cm['sources'])
    c.need(len(names) == 44 and {'kernel.csl','layout.csl','hypersparse_spmv/pe.csl'} <= names and
           {'matrix/pe_%04d.csl' % o for o in range(35)} <= names, 'All35 owners and closed44-file source inventory')
    actual = {p.relative_to(candidate/'source').as_posix() for p in (candidate/'source').rglob('*') if p.is_file()}
    c.need(actual == names, 'No unmanifested CHO105 source')
    files = {'candidate-manifest.json': raw, 'remote_compile.py': remote_source(c)}
    for name, pin in cm['sources'].items():
        c.safe(name)
        data = c.regular(candidate/'source'/name)
        c.need(c.ident(data) == pin, 'Exact CHO105 source ' + name)
        files['source/' + name] = data
    return cm, raw, files


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('FAIL_CLOSED: ' + repr(exc), file=sys.stderr)
        sys.exit(2)
