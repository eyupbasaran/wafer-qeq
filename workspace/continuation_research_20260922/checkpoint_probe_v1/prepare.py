"""Create a separate three-H diagnostic; never edit or execute production."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SCA = Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1')
PARENT = SCA / 'candidate-full-v3'
PARENT_SHA = '2046e76b1c0b7fdce30f572685f7a5382641d76a11fff00311b24feea5742736'
FRAGMENT_SHA = '37b4fcd752d146409967e3a5839fdd40f9a5a2ac37887abf7e4d3c082af07b6c'
SCHEMA = 'qeq-checkpoint-restart-probe-source-v1'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def encoded(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def once(raw, old, new):
    need(raw.count(old) == 1, 'Unique edit anchor: ' + old[:100].decode())
    return raw.replace(old, new, 1)


def fragment(raw):
    need(ident(raw)['sha256'] == FRAGMENT_SHA, 'Exact production V3 fragment')
    edits = [
        (b'// Cold projected Jacobi-PCG baseline, ABI version 1. DRAFT until compiled/audited.',
         b'// Separate three-H checkpoint/restart diagnostic, ABI version 2. Not a full solve.'),
        (b'const PILOT_MAX_H: u32 = 401;', b'const PILOT_MAX_H: u32 = 3;'),
        (b'// reason: 1 online candidate; 2 cap; 3 error; 4 zero-RHS checkpoint failure.',
         b'// reason: 1 probe not exercised (checkpoint accepted); 2 cap; 3 error; 4 zero-RHS failure; 5 probe complete.'),
        (b'var pilot_vectors = @zeros([4]u32); // final q[2], current residual r[2]',
         b'var pilot_vectors = @zeros([8]u32); // checkpoint q[2], fresh r[2], restarted p[2], next Hp[2]'),
        (b'// den,d,rho,recursive_eta,checkpoint_eta,qsum,qL1,xi,pHp,pPHp,alpha,beta',
         b'// Terminal probe: den,d,rho,Hq_mean1,checkpoint_eta,qsum,qL1,xi,Hq_mean2,prec_c,p_mean1,p_mean2'),
        (b'    const mean: f32 = pilot_div(total, 3000.0);\n',
         b'    const mean: f32 = pilot_div(total, 3000.0);\n'
         b'    if (pilot_phase == 22) { pilot_scalars[3] = @bitcast(u32, mean); }\n'
         b'    if (pilot_phase == 23) { pilot_scalars[8] = @bitcast(u32, mean); }\n'
         b'    if (pilot_phase == 6) { pilot_scalars[10] = @bitcast(u32, mean); }\n'
         b'    if (pilot_phase == 7) { pilot_scalars[11] = @bitcast(u32, mean); }\n'),
        (b'        pilot_vectors[2 + j] = @bitcast(u32, pilot_r[j]);\n',
         b'        pilot_vectors[2 + j] = @bitcast(u32, pilot_r[j]);\n'
         b'        pilot_vectors[4 + j] = @bitcast(u32, pilot_p[j]);\n'
         b'        pilot_vectors[6 + j] = @bitcast(u32, pilot_v[j]);\n'),
        (b'        pilot_reduce(8, pilot_dot(&pilot_p, &pilot_v));\n',
         b'        if (epoch == 3) { pilot_finish(5); return; }\n'
         b'        pilot_reduce(8, pilot_dot(&pilot_p, &pilot_v));\n'),
        (b'total < 1.0 or total > 4.0;', b'total < 1.0 or total > 5.0;'),
        (b'        const c: f32 = pilot_div(total, pilot_live[1]);\n',
         b'        const c: f32 = pilot_div(total, pilot_live[1]);\n'
         b'        pilot_scalars[9] = @bitcast(u32, c);\n'),
        (b'if (pilot_status[5] % 16 == 0) { trigger |= 1; }',
         b'if (pilot_status[5] == 1) { trigger |= 16; }'),
        (b'    for (@range(u16, 4)) |j| { pilot_vectors[j] = PILOT_POISON; pilot_live[j] = 0.0; }',
         b'    for (@range(u16, 8)) |j| { pilot_vectors[j] = PILOT_POISON; }\n'
         b'    for (@range(u16, 4)) |j| { pilot_live[j] = 0.0; }'),
        (b'pilot_status[23] = 1;', b'pilot_status[23] = 2;'),
    ]
    ending = b'\r\n' if b'\r\n' in raw else b'\n'
    need(b'\r' not in raw.replace(b'\r\n', b''), 'Supported original line endings')
    edits = [(old.replace(b'\n', ending), new.replace(b'\n', ending)) for old, new in edits]
    result = raw
    for old, new in edits:
        result = once(result, old, new)
    # An invertible, complete edit list prevents silent arithmetic alterations.
    inverse = result
    for old, new in reversed(edits):
        inverse = once(inverse, new, old)
    need(inverse == raw, 'Exact reversible edit relation')
    return result, [dict(old=o.decode(), new=n.decode()) for o, n in edits]


def helper():
    path = SCA / 'build_candidate.py'
    need(ident(path.read_bytes())['sha256'] ==
         '820e31a019943b25dfeca3d23a709a2729ff67f0a12b8e051a2383a9b4623d74',
         'Pinned production generator')
    # This source is read-only and defines a local generator, not an entrypoint.
    spec = importlib.util.spec_from_file_location('production_source_generator', path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(path.read_bytes(), str(path), 'exec'), module.__dict__)
    return module


def prepare(selected=False):
    out = HERE / ('candidate-selected-v1' if selected else 'candidate-full-v1')
    need(not out.exists(), 'No-clobber fresh candidate')
    h = helper()
    before = h.tree(PARENT)
    need(ident(before['manifest.json'])['sha256'] == PARENT_SHA, 'Exact full production parent')
    pm = json.loads(before['manifest.json'])
    need({k: ident(v) for k, v in before.items() if k != 'manifest.json'} == pm['files'],
         'Authenticate every parent byte')
    transformed, edits = fragment(before['solver_math.csl'])
    files = {k: v for k, v in before.items() if k not in ('manifest.json', 'source/source-manifest.json')}
    files['source/kernel.csl'] = once(files['source/kernel.csl'], before['solver_math.csl'], transformed)
    files['source/kernel.csl'] = once(files['source/kernel.csl'], b'run_config[0] > 401 or', b'run_config[0] > 3 or')
    files['solver_math.csl'] = transformed
    abi = h.source_abi(transformed)
    if selected:
        files['source/layout.csl'] = h.selected_layout(files['source/layout.csl'])
        files['source/stub.csl'] = h.make_stub(files['source/layout.csl'], files['source/kernel.csl'])
    changed = sorted(k for k in files if files[k] != before.get(k))
    need(set(changed) == ({'source/kernel.csl', 'solver_math.csl', 'source/layout.csl', 'source/stub.csl'}
                         if selected else {'source/kernel.csl', 'solver_math.csl'}), 'Closed scientific change set')
    # Keep native H0/H1, arithmetic, route/allreduce, all 1500 matrices and input exact.
    sources = {k[7:]: ident(v) for k, v in files.items() if k.startswith('source/')}
    files['source/source-manifest.json'] = encoded(dict(schema=SCHEMA, status='GENERATED_UNCOMPILED',
        production_parent_sha256=PARENT_SHA, solver_math=ident(transformed), outputs=sources,
        selected_owners=h.SELECTED if selected else None, stub_grid_must_never_run=selected, abi=abi))
    manifest = {k: pm[k] for k in ('geometry', 'capacities', 'params', 'nnz', 'source_matrix_sha256',
                    'permutation_sha256', 'tiles', 'matrix_symbol_order', 'matrix_archive')}
    manifest.update(schema=SCHEMA, status='GENERATED_UNCOMPILED', abi=abi,
        parent_manifest_sha256=PARENT_SHA, parent_path=str(PARENT), parent_files={k:ident(v) for k,v in before.items()},
        producer=ident(Path(__file__).read_bytes()), solver_math=ident(transformed), edits=edits,
        selected_owners=h.SELECTED if selected else None, real_owner_count=8 if selected else 1500,
        stub_count=1492 if selected else 0, stub_grid_must_never_run=selected,
        static_limit_bytes=48128, reserve_bytes=1024, max_h_epochs=3, operator_modes=[0,1],
        source_only_candidate=True, compiler_invocations=0, runtime_sessions=0,
        full_solver_qualified=False, numerical_qualification=False, performance_claimed=False,
        checkpoint_policy='force update1; retain real acceptance/restart decision',
        complete_reason=5, not_exercised_reason=1, probe_abi=2,
        native_and_matrix_unchanged=True, input_unchanged=True,
        sources={k[7:]:ident(v) for k,v in files.items() if k.startswith('source/')},
        files={k:ident(v) for k,v in files.items()})
    files['manifest.json'] = encoded(manifest)
    out.mkdir()
    for name, raw in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
    need(h.tree(out) == files and h.tree(PARENT) == before, 'Generated bytes and untouched production')
    return dict(status='PASS_SOURCE_DERIVATION_ONLY', candidate=str(out),
                manifest=ident(files['manifest.json']), selected=selected, abi=abi['exports'])


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--selected', action='store_true')
    args=p.parse_args()
    print(json.dumps(prepare(args.selected), indent=2))
