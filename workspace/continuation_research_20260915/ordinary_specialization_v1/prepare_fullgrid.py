"""Fresh full-grid ordinary source + byte-frozen chi/B inputs; no execution."""
import argparse
import io
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import generation as g

FULL_PARENT = g.RESIDENT/'candidate-v1'
FULL_PARENT_SHA = 'a07e9309fa664cc6a7206a4d20db0b1fb0d1d817b910e9171d54a03f1e142f9c'
GENERATOR_SHA = '278706e6d18999241ff8c7516b83bc26bf9a7c611291297a090c75e9335a3e2b'
INPUT_SHA = 'f6d63373e7b241afbedd86d0280a36d39798b89ec034110c718308350891c398'
FULL_LAYOUT_SHA = 'e7bae82284fa016fefd1fbef4feb645ecdd316b4f13a04646a6d5077ff83db12'
SELECTOR_SHA = '3525b4794f1d80591e206d2e0287b4959b0d7842bc9788cb072328372071ac4a'
MODIFIED_CSL = ['kernel.csl', 'layout.csl', g.NATIVE]


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()


def plan():
    g.pinned(Path(g.__file__), GENERATOR_SHA)
    selected = g.validate_candidate(g.HERE/'candidate-v1')
    selected_raw = (g.HERE/'candidate-v1/manifest.json').read_bytes()
    old = g.parent_module()
    helpers = old.helpers()
    ps = helpers['prepare_source']
    original_raw = g.pinned(FULL_PARENT/'manifest.json', FULL_PARENT_SHA)
    original = json.loads(original_raw)
    # Authenticate actual original full-grid products, not a selected layout.
    full = g.source_tree(FULL_PARENT/'source')
    expected_full = {n[7:]: pin for n, pin in original['files'].items() if n.startswith('source/')}
    g.need(len(full) == 1009 and {n: g.identity(v) for n, v in full.items()} == expected_full,
           'Pinned closed original 1009-file full-grid source')
    base, initializer = ps.validated_baseline(ps.BASE/'source', ps.BASE/'initializer-manifest.json')
    g.need(full['layout.csl'] == ps.transform_layout(base['layout.csl']) and
           g.identity(full['layout.csl'])['sha256'] == FULL_LAYOUT_SHA, 'Exact genuine full pilot layout')
    selector = old.module('ordinary_fullgrid_layout_parser',
        old.PAIRED/'provenance/selection.py', SELECTOR_SHA)
    layout_proof = selector.parse_layout(full['layout.csl'], 1000, ('kernel.csl',))
    g.need(sorted(b['owner'] for b in layout_proof['blocks']) == list(range(1000)), 'All 1000 full owner kernels')
    g.need('stub.csl' not in full and b'"stub.csl"' not in full['layout.csl'], 'No selected stubs promoted')
    new = {n: v for n, v in full.items() if n != 'source-manifest.json'}
    for name in ('kernel.csl', g.NATIVE):
        raw = (g.HERE/'candidate-v1/source'/name).read_bytes()
        g.need(g.identity(raw) == selected['source_files'][name], 'Exact selected specialization bytes: '+name)
        new[name] = raw
    fragment = g.pinned(g.HERE/'candidate-v1/pilot_math.csl', g.FRAGMENT_SHA)
    g.need(new['kernel.csl'].count(fragment.rstrip()) == 1, 'Unchanged inspect fragment embedded once')
    g.reverse_kernel(new['kernel.csl'])
    g.reverse_native(new[g.NATIVE])
    g.need(all(new[n] == base[n] for n in new if n not in ('kernel.csl', 'layout.csl', g.NATIVE)),
           'Exact matrix and other supporting sources')
    abi = helpers['capture_audit'].audit_source_abi(new['kernel.csl'].decode(), new[g.NATIVE].decode())
    ps.validate_fragment_abi(fragment)
    # Copy the historical archive exactly, then independently validate its chi/B
    # contents using the unchanged frozen-input/permutation packing implementation.
    input_raw = g.pinned(FULL_PARENT/'input/arrays.npz', INPUT_SHA)
    g.need(g.identity(input_raw) == original['input_archive'] == original['files']['input/arrays.npz'],
           'Exact original 1426-byte packed input archive')
    packed, input_proof = ps.load_packed(ps.FROZEN/'solver-inputs.npz', ps.BASE/'permutation.npz')
    g.need(input_proof == original['input_proof'], 'Unchanged frozen chi/B input proof')
    with ps.np.load(io.BytesIO(input_raw), allow_pickle=False) as archive:
        g.need(archive.files == ['pilot_input_bits'], 'Input archive contains only chi/B input')
        values = archive['pilot_input_bits']
        g.need(values.shape == (25, 40, 6) and values.dtype == ps.np.dtype('<u4') and
               ps.np.array_equal(values, packed), 'Exact frozen row-owned chi/B bit words')
    source_manifest = dict(schema='resident-two-update-source-v1', status='GENERATED_UNCOMPILED',
        qualified_initializer_manifest=g.identity(initializer),
        outputs={n: g.identity(v) for n, v in sorted(new.items())},
        matrix_initializer_files_preserved=1000, supporting_source_files_preserved=5,
        modified_csl_files=MODIFIED_CSL, abi=ps.ABI,
        supported_modes=[0], mode1_supported=False, source_native_sha256=g.identity(new[g.NATIVE])['sha256'],
        ordinary_specialization=dict(schema=selected['schema'], selected_source_manifest=g.identity(selected_raw),
            native_lineage_exception=g.NATIVE, exact_four_anchor_reversal=True,
            parent_kernel_sha256=g.KERNEL_PARENT_SHA, parent_native_sha256=g.NATIVE_PARENT_SHA,
            all_invalid_state_behaviors_equivalent=False))
    new['source-manifest.json'] = json_bytes(source_manifest)
    g.need(len(new) == 1009, 'Closed genuine full-grid source count')
    preflight = dict(status='PASS_FROZEN_ORDINARY_SPECIALIZATION_SOURCE_RELATIONSHIPS',
        source_files_checked=1009, matrix_initializers_unchanged=1000,
        supporting_csl_files_unchanged=5, modified_csl_files=MODIFIED_CSL,
        kernel_sha256=g.identity(new['kernel.csl'])['sha256'],
        layout_sha256=g.identity(new['layout.csl'])['sha256'],
        native_sha256=g.identity(new[g.NATIVE])['sha256'], native_parent_sha256=g.NATIVE_PARENT_SHA,
        full_kernel_owners=list(range(1000)), stub_assignments=0, actual_source_abi=abi,
        input_archive=g.identity(input_raw), supported_modes=[0], mode1_supported=False,
        compiler_invocations=0, runtime_sessions=0, network_connections=0,
        static_layout_proven=False, numerical_correctness_proven=False)
    writes = {'source/'+n: v for n, v in new.items()}
    writes.update({
        'input/arrays.npz': input_raw,
        'source-preflight.json': json_bytes(preflight),
        'provenance/baseline-source-manifest.json': base['source-manifest.json'],
        'provenance/initializer-manifest.json': initializer,
        'provenance/pilot-math.csl': fragment,
        'provenance/original-resident-manifest.json': original_raw,
        'provenance/selected-specialization-manifest.json': selected_raw,
        'provenance/inspect-source-manifest.json': g.pinned(g.PARENT/'manifest.json', g.PARENT_MANIFEST_SHA),
        'provenance/make_kernel.py': Path(helpers['make_kernel'].__file__).read_bytes(),
        'provenance/prepare_source.py': Path(ps.__file__).read_bytes(),
        'provenance/ordinary-generation.py': g.pinned(Path(g.__file__), GENERATOR_SHA),
        'provenance/prepare_fullgrid.py': Path(__file__).read_bytes(),
    })
    manifest = dict(schema='resident-two-update-source-input-v1',
        status='PASS_HOST_SOURCE_AND_INPUT_PREPARATION_NOT_COMPILED',
        n=3000, nnz=1259670, width=40, height=25, capacities=original['capacities'],
        source_baseline_initializer_manifest=g.identity(initializer),
        source_checks=dict(files_authenticated=1009, matrix_initializers_preserved=1000,
            nonmatrix_csl_preserved=5, modified_csl=MODIFIED_CSL),
        abi=ps.ABI, input_proof=input_proof, input_archive=g.identity(input_raw),
        input_payload=original['input_payload'], supported_modes=[0], mode1_supported=False,
        source_kernel_sha256=g.identity(new['kernel.csl'])['sha256'],
        source_layout_sha256=FULL_LAYOUT_SHA, source_native_sha256=g.identity(new[g.NATIVE])['sha256'],
        original_full_source_manifest=g.identity(original_raw),
        selected_specialization_manifest=g.identity(selected_raw), native_lineage_exception=g.NATIVE,
        layout_kind='genuine_1000_owner_full_grid', full_kernel_count=1000, stub_assignments=0,
        all_invalid_state_behaviors_equivalent=False,
        files={n: g.identity(v) for n, v in sorted(writes.items())},
        compiler_invocations=0, H_products=0, solver_runs=0, network_connections=0,
        compiled_fit_proven=False, full_grid_static_layout_proven=False,
        numerical_correctness_proven=False, runtime_authorized=False,
        limits='Source/input preparation only; source capability restricted to resident ordinary mode0. Linked fit, stack, compiled ABI and runtime remain unqualified.')
    return manifest, writes


def validate(output):
    output = Path(output)
    manifest, writes = plan()
    actual = g.source_tree(output)
    expected = dict(writes, **{'manifest.json': json_bytes(manifest)})
    g.need(actual == expected, 'Closed exact full-grid source/input/provenance inventory')
    return manifest


def prepare(output):
    output = Path(output)
    g.need(not output.exists() and not output.is_symlink(), 'Fresh full-grid output required; never overwrite')
    manifest, writes = plan()
    writes['manifest.json'] = json_bytes(manifest)
    output.mkdir(parents=True, exist_ok=False)
    for name, raw in writes.items():
        target = output/name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(raw)
    g.need(validate(output) == manifest, 'Fresh full-grid output re-read verified')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=g.HERE/'fullgrid-source-v1')
    parser.add_argument('--validate-only', type=Path)
    args = parser.parse_args()
    result = validate(args.validate_only) if args.validate_only else prepare(args.output)
    print(json.dumps({k: result[k] for k in ('status', 'source_kernel_sha256', 'source_layout_sha256',
        'source_native_sha256', 'input_archive', 'full_kernel_count', 'stub_assignments', 'supported_modes')}, indent=2))
