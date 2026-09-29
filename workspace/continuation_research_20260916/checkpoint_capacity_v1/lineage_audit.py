"""Independent on-disk lineage check; no generator import, compiler or runtime."""
import argparse
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'grid_pilot_v1/full-candidate-50x30-v1'
CANDIDATE = HERE / 'candidate-selected-v1'
PARENT_SHA = '5eccb2cdba845511c10c6f45e2a5b757ab4fb622a7dc4bf6777d94a659e83b0e'
CANDIDATE_SHA = 'abba635d40f2e4f07462fa9d77cf79570b071cbdbcf300933f5937f587fda6ac'
SELECTED = {0, 49, 51, 621, 775, 1249, 1450, 1499}
CHANGED = {'source/kernel.csl', 'source/hypersparse_spmv/pe.csl',
           'source/layout.csl', 'source/source-manifest.json'}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def identity(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def load_tree(root, expected_manifest_sha):
    raw = (root / 'manifest.json').read_bytes()
    need(identity(raw)['sha256'] == expected_manifest_sha, 'Reviewed manifest pin')
    manifest = json.loads(raw)
    actual = set()
    for path in root.rglob('*'):
        need(not path.is_symlink() and path.resolve().is_relative_to(root.resolve()),
             'No linked or escaping path')
        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
    need(actual == set(manifest['files']) | {'manifest.json'}, 'Closed disk inventory')
    records = {}
    for name, expected in manifest['files'].items():
        need(not Path(name).is_absolute() and '..' not in Path(name).parts and '\\' not in name,
             'Safe relative file name')
        data = (root / name).read_bytes()
        need(identity(data) == expected, 'Actual bytes match manifest: ' + name)
        records[name] = data
    need({k[7:]: identity(v) for k, v in records.items() if k.startswith('source/')} ==
         manifest['sources'], 'Inner source inventory matches disk')
    return manifest, records


def reverse_declared(data, changes):
    for change in reversed(changes):
        old, new = change['old'].encode(), change['new'].encode()
        need(data.count(new) == 1, 'Exactly one reviewed changed region')
        data = data.replace(new, old, 1)
    return data


def audit():
    parent, before = load_tree(PARENT, PARENT_SHA)
    child, after = load_tree(CANDIDATE, CANDIDATE_SHA)
    need(set(after) - set(before) == {'source/stub.csl'} and not (set(before) - set(after)),
         'One added compile-only stub and no deleted file')
    need({name for name in before if before[name] != after[name]} == CHANGED,
         'Only four reviewed source files changed')
    need(child['selected_owners'] == sorted(SELECTED) and child['stub_count'] == 1492,
         'Eight selected owners, 1492 non-runnable stubs')
    need(child['stub_grid_must_never_run'] is True and child['capacity_only'] is True,
         'Capacity-only scope')
    for key in ('geometry', 'capacities', 'params', 'nnz', 'source_matrix_sha256',
                'permutation_sha256', 'original_coordinate_check', 'packing_roundtrip',
                'input_archive', 'matrix_archive', 'matrix_symbol_order', 'tiles'):
        need(child[key] == parent[key], 'Frozen matrix/layout metadata: ' + key)
    matrix_names = {'source/matrix/pe_%04d.csl' % i for i in range(1500)}
    need({name for name in after if name.startswith('source/matrix/')} == matrix_names,
         'Every original matrix owner module')
    need(all(after[name] == before[name] for name in matrix_names), 'All matrix bytes unchanged')
    change = child['csl_transformation']
    need(len(change['kernel']) == 6 and len(change['native']) == 3, 'Reviewed edit counts')
    need(reverse_declared(after['source/kernel.csl'], change['kernel']) == before['source/kernel.csl'],
         'Kernel reversible to exact frozen parent')
    need(reverse_declared(after['source/hypersparse_spmv/pe.csl'], change['native']) ==
         before['source/hypersparse_spmv/pe.csl'], 'Native reversible to exact frozen parent')
    layout = after['source/layout.csl']
    assignment = re.compile(rb'@set_tile_code\(pcol_id, prow_id, "(kernel|stub)\.csl", params\);')
    calls = list(assignment.finditer(layout))
    need(len(calls) == 1500 and {i for i, call in enumerate(calls) if call[1] == b'kernel'} == SELECTED,
         'Exact selected assignment sequence')
    need(layout.count(b'"stub.csl"') == 1492, 'Only expected stub literals')
    restored = layout.replace(b'"stub.csl"', b'"kernel.csl"')
    export = b'    @export_name("hq_probe", fn()void);\n'
    need(restored.count(export) == 1, 'One new entry export')
    need(restored.replace(export, b'', 1) == before['source/layout.csl'],
         'Every parameter, coordinate and matrix assignment otherwise unchanged')
    kernel = after['source/kernel.csl']
    begin = b'// RESIDENT-PCG-MATH-FRAGMENT-BEGIN\n'
    end = b'// RESIDENT-PCG-MATH-FRAGMENT-END\n'
    need(kernel.count(begin) == kernel.count(end) == 1, 'One complete pilot fragment')
    fragment = kernel.split(begin)[1].split(end)[0]
    need(fragment == before['pilot_math.csl'] == after['pilot_math.csl'],
         'Complete numerical pilot and observation fragment unchanged')
    inner = json.loads(after['source/source-manifest.json'])
    need(inner['outputs'] == {k[7:]: identity(v) for k, v in after.items()
         if k.startswith('source/') and k != 'source/source-manifest.json'},
         'Inner output identities match all source bytes')
    return dict(status='PASS_SOURCE_LINEAGE_ONLY', parent_manifest_sha256=PARENT_SHA,
        candidate_manifest_sha256=CANDIDATE_SHA, files_verified=len(after),
        unchanged_matrix_modules=1500, changed_files=sorted(CHANGED),
        added_files=['source/stub.csl'], selected_owners=sorted(SELECTED),
        ordinary_math_fragment_identical=True, all_parameter_blocks_preserved=True,
        source_reversal_to_parent_verified=True, compiler_invocations=0,
        runtime_sessions=0, full_solver_implemented=False,
        linked_fit_or_reachability_proven=False, scientific_result=False,
        warning='Never execute the partial stub grid; fit and behavior remain unqualified.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh local exclusive output')
    result = audit()
    output.mkdir(exist_ok=False)
    with (output / 'result.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
