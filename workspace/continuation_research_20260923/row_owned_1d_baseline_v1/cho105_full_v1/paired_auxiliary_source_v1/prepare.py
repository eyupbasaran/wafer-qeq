"""Freeze reviewed ABI8 complete source locally; no compiler, SDK or solver."""
import argparse
import json
import re
from pathlib import Path
import derive_clock_v2 as d

HERE = Path(__file__).resolve().parent
REVIEW_SHA = '3fe6ba4904d5e28870b959d5aac7143d56865feefec2c62362d83b4223b1e671'
REPLAY_SHA = '32bc140d43bf3cf3d75f0dd7a9bfddbfb68ee0b50d748da653a8fd6a34680270'
CAPTURES = {
    'tests-v1': ('eec5b4d465a052b749e824f9e90e4ca164d7887268f64942976f412b7d9dfc5a', 7),
    'source-clock-tests-v2': ('0bc7aea337ba76c89b414063ee6ac31f93b056e4da1dbace09838ebcaa16e5ae', 8),
    'audit-tests-v2': ('4038909386c21c1383c2f61b4cfed662729143cffc690667e10ae8aada2fa879', 6),
    'saved-replay-capture-v1': ('30af733bda9b5a56129faaf69bf7f729bb127e72885358cd67ae14c473a17bf8', None),
}
SOURCE_PINS = {
    'audit_terminal.py': '8e722af88e99d3076e1cd9864fd68f495b5eb5536d2683e9dea2e3e1c65a2df9',
    'test_audit_terminal.py': 'a09249778038d19fb7853f7cb5a706eef7c552a4e615a9bc5eca6f583d2c499c',
    'test_source_mirror.py': 'c3f49477cfa8e3066eca90bf89b373b115f53d152fd5d20aebf14fdada0f4c5d',
    'test_source_clock_v2.py': '77b1c83aebb4a9997c8044fa38df5e100970477e7cfe1525cf81052b9965f04a',
    'mirror.py': '62db0f24408b53bc36475620262917881efed47dc6cec65446679c8077ca2720',
    'replay_saved.py': '65f951d3eafbe90ee65026f85dfb1ee365bf7b0e5f62a6417764b6362a98ad80',
}
CARRIED = ('initializer-manifest.json', 'matrix-arrays.npz', 'h32_csr.npz', 'permutation.npz')
AUX_ABI = {n: {'dtype': kind, 'extent': size} for n, kind, size in (
    ('aux_input_bits', 'u4', 6), ('aux_status', 'u4', 32), ('aux_vectors', 'u4', 54),
    ('aux_scalars', 'u4', 24), ('aux_phase_counts', 'u4', 48), ('aux_time', 'u2', 6))}


def pinned(path, sha):
    raw = path.read_bytes()
    if d.parent.identity(raw)['sha256'] != sha:
        raise ValueError('Exact local evidence: ' + str(path))
    return raw


def require_capture(name, sha, count):
    raw = pinned(HERE / name / 'result.json', sha)
    result = json.loads(raw)
    if not (result['passed'] is True and result['known_terminated'] is True and result['returncode'] == 0
            and result['failure'] is None and result['processes'] == 1 and result['limit_seconds'] <= 120):
        raise ValueError('Completed bounded offline qualification: ' + name)
    records = {name + '/result.json': d.parent.identity(raw)}
    for filename in ('intent.json', 'stdout.txt', 'stderr.txt'):
        data = (HERE / name / filename).read_bytes()
        if len(data) > 4*1024**2:
            raise ValueError('Bounded local test capture')
        records[name + '/' + filename] = d.parent.identity(data)
        if filename == 'stderr.txt' and count is not None:
            if not re.search(rb'Ran ' + str(count).encode() + rb' tests? in ', data) or not data.rstrip().endswith(b'OK'):
                raise ValueError('Expected passing test count: ' + name)
    return records


def check_exports(sources, abi):
    layout = sources['layout.csl'].decode()
    kernel = sources['kernel.csl'].decode()
    found = re.findall(r'@export_name\("([^"]+)", \[\*\](f32|u32|u16), true\);', layout)
    dtype = {'f32': 'f4', 'u32': 'u4', 'u16': 'u2'}
    if len(found) != len(abi) or {n: dtype[t] for n, t in found} != {n: v['dtype'] for n, v in abi.items()}:
        raise ValueError('Exact ABI8 layout arrays')
    if re.findall(r'@export_name\("([^"]+)", fn\(\)void\);', layout) != ['start']:
        raise ValueError('One external full-solver start only')
    names = re.findall(r'@export_symbol\([^,]+, "([^"]+)"\);', kernel)
    if len(names) != len(abi) or set(names) != set(abi):
        raise ValueError('Exact ABI8 kernel array exports')
    if re.findall(r'@export_symbol\((\w+)\);', kernel) != ['start']:
        raise ValueError('One external kernel entrypoint')
    for name, spec in AUX_ABI.items():
        kind = 'u16' if spec['dtype'] == 'u2' else 'u32'
        if f'var {name} = @zeros([{spec["extent"]}]{kind});' not in kernel:
            raise ValueError('Exact auxiliary array extent')
    if kernel.count('timestamp.enable_tsc();') != 1 or 'timestamp.enable_tsc(); aux_clock_at(0);' not in kernel:
        raise ValueError('One cold-start clock enable')


def collect():
    review = HERE / 'review-v2'
    meta = json.loads(pinned(review / 'manifest.json', REVIEW_SHA))
    if meta['abi_version'] != 8 or meta['entrypoints'] != ['start'] or meta['native_execution'] is not False:
        raise ValueError('Reviewed source-only ABI8')
    for name, record in meta['generator_inputs'].items():
        if d.parent.identity((HERE / name).read_bytes()) != record:
            raise ValueError('Immutable reviewed generator input: ' + name)
    qualifications = {}
    for name, (sha, count) in CAPTURES.items():
        qualifications.update(require_capture(name, sha, count))
    for name, sha in SOURCE_PINS.items():
        qualifications[name] = d.parent.identity(pinned(HERE / name, sha))
    replay_raw = pinned(HERE / 'saved-replay-v1.json', REPLAY_SHA)
    replay = json.loads(replay_raw)
    if (replay['status'] != 'PASS_SAVED_PRODUCTS_CONTROL_FLOW_AND_ARITHMETIC_REPLAY'
            or replay['stored_H_outputs_consumed'] != 113 or replay['exact_FP32_words_compared'] != 59978
            or any(replay[n] != 0 for n in ('new_H_products_computed', 'new_matrix_solves', 'new_scientific_trajectories'))
            or replay['native_execution_proven'] is not False):
        raise ValueError('Existing saved-product replay scope')
    qualifications['saved-replay-v1.json'] = d.parent.identity(replay_raw)
    for name, sha in replay['source_hashes'].items():
        pinned(HERE / name, sha)
    old, sources = d.derive()
    if {n: d.parent.identity(b) for n, b in sources.items()} != meta['sources']:
        raise ValueError('Exact reviewed complete source inventory')
    if len(sources) != 39 or {n for n in old if old[n] != sources[n]} != {'kernel.csl', 'layout.csl'}:
        raise ValueError('Only reviewed two source changes')
    for name in meta['changed_sources']:
        if sources[name] != (review / name).read_bytes():
            raise ValueError('Reviewed source bytes')
    parent_raw = pinned(d.parent.PARENT / 'manifest.json', d.parent.PARENT_SHA)
    parent_meta = json.loads(parent_raw)
    carried = {n: (d.parent.PARENT / n).read_bytes() for n in CARRIED}
    if {n: d.parent.identity(b) for n, b in carried.items()} != parent_meta['carried_parent_files']:
        raise ValueError('Exact original complete CHO matrix artifacts')
    abi = dict(parent_meta['abi'], **AUX_ABI)
    if len(abi) != 22:
        raise ValueError('Full ABI8 export count')
    check_exports(sources, abi)
    result = dict(meta, schema='cho105-cold-paired-auxiliary-source-v1',
        status='PASS_LOCAL_SOURCE_GENERATION_ONLY', abi=abi, abi_version=8,
        internal_component_abi_version=7, entrypoints=['start'], params={'pcols': 7, 'prows': 5},
        geometry=[7, 5], owners=35, n=105, capacity=196, source_file_count=39,
        preview_manifest_sha256=REVIEW_SHA, preview_contains_only_changed_sources=False,
        carried_parent_files={n: d.parent.identity(b) for n, b in carried.items()},
        original_initializer_source_hashes_not_reinterpreted=True,
        original_atom_order=True, local_qualification_files=qualifications,
        freezer_source=d.parent.identity((HERE / 'prepare.py').read_bytes()),
        compiled_memory_fit_proven=False, native_qualified=False, full_solver_qualified=False,
        whole_native_trajectory_replayed=False, division_sqrt_accuracy_certified=False,
        complete_source_only=True, runtime_admission_requires_paired_component_qualification=True,
        full_solver_fit_cannot_be_inferred_from_component=True,
        source_phase_formulas={'solver_ADD': '4+2G+2W+F+8C', 'H_traversals': 'W+F+C',
                               'all_collectives': 'solver_ADD+3*H_traversals+1'},
        no_new_reference_or_trajectory_in_package=True)
    return sources, carried, result, (review / 'changes.diff').read_bytes()


def prepare(output):
    sources, carried, result, diff = collect()
    output.mkdir()
    (output / 'source').mkdir()
    for name, raw in sources.items():
        path = output / 'source' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    for name, raw in carried.items():
        (output / name).write_bytes(raw)
    (output / 'changes.diff').write_bytes(diff)
    (output / 'manifest.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': result['status'], 'manifest': d.parent.identity((output / 'manifest.json').read_bytes())}))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True, type=Path)
    prepare(p.parse_args().output)
