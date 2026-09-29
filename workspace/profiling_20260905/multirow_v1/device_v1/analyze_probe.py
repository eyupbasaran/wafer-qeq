"""Recheck retrieved probe evidence locally; no SDK or remote activity."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

import reference as ref

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'zero_fill_v1'))
from inspect_builds import sections


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    evidence, package = HERE / 'evidence-v1', HERE / 'package-v1'
    manifest = json.loads((evidence / 'retrieval_manifest.json').read_text())
    for entry in manifest['files']:
        p = evidence / entry['path']
        assert p.stat().st_size == entry['bytes'] and sha(p) == entry['sha256']
    assert sha(evidence / 'package_manifest.json') == sha(package / 'package_manifest.json')
    assert json.loads((evidence / 'completed.json').read_text())['status'] == 'two-geometries-probe-qualified'
    assert not (evidence / 'failure.json').exists()
    packaged = json.loads((package / 'package_manifest.json').read_text())
    for entry in packaged['files']:
        p = package / entry['path']
        assert p.stat().st_size == entry['bytes'] and sha(p) == entry['sha256']
    for name in ('reference.py', 'run_probe.py', 'run_campaign.py', 'OFFLINE_QUALIFICATION.json'):
        assert sha(HERE / name) == sha(package / name) == sha(evidence / name)
    frozen = ref.load_frozen_inputs(package)
    output = HERE / 'analysis-v1'
    output.mkdir(exist_ok=False)
    arms, raw = {}, {}
    for layout in (ref.ONE_ROW, ref.THREE_ROWS):
        arm = f'r{layout.rows_per_pe}'
        folder = evidence / 'captures' / arm
        result = json.loads((folder / 'result.json').read_text())
        assert result['status'] == 'validated' and result['layout'] == asdict(layout)
        assert result['raw_sha256'] == sha(folder / 'raw.npz')
        assert result['input_echo_sha256'] == sha(folder / 'input_echo.npz')
        with np.load(folder / 'raw.npz', allow_pickle=False) as f:
            capture = {key: f[key].copy() for key in f.files}
        with np.load(folder / 'input_echo.npz', allow_pickle=False) as f:
            echo = {key: f[key].copy() for key in f.files}
        ref.validate_input_echo(echo, frozen, layout)
        ref._bits(echo['p'], ref.probe_vectors(), 'prelaunch p')
        checks = ref.validate_probe(capture, frozen, layout)
        before = json.loads((evidence / 'builds' / (arm + '-qualification.json')).read_text())
        after = json.loads((evidence / 'builds' / (arm + '-postload.json')).read_text())
        for name, item in after['postload_inventory'].items():
            p = evidence / 'builds' / arm / name
            assert p.stat().st_size == item['bytes'] and sha(p) == item['sha256']
        assert all(after['postload_inventory'].get(name) == item for name, item in before['preload_inventory'].items())
        observed_added = {name: item for name, item in after['postload_inventory'].items()
                          if name not in before['preload_inventory']}
        assert observed_added == after['added_runtime_files']
        assert set(observed_added) <= {'generated/MEMCPY_XY_ROUTES.elf', 'generated/coord.elf', 'generated/default.elf'}
        paths = sorted((evidence / 'builds' / arm / 'bin').glob('*.elf'))
        assert len(paths) == layout.npe
        observed_memory = [{'file': p.name, 'sections': sections(p),
             'low_memory_high_water_bytes': max(s['address'] + s['bytes'] for s in sections(p))} for p in paths]
        assert observed_memory == before['per_pe_memory']
        ordered = ref.ordered_spmv(frozen.inputs, capture['p'])
        arms[arm] = {'layout': asdict(layout), 'validation': checks,
            'Ap_bitwise_ordered_host_equal': capture['ap'].tobytes() == ordered.tobytes(),
            'raw_sha256': sha(folder / 'raw.npz'), 'input_echo_sha256': sha(folder / 'input_echo.npz'),
            'max_low_memory_high_water_bytes': before['max_low_memory_high_water_bytes'],
            'runtime_added_files': observed_added}
        raw[arm] = capture
    same = {name: raw['r1'][name].tobytes() == raw['r3'][name].tobytes()
            for name in ('diag', 'row_length', 'columns', 'values', 'rhs', 'x', 'p', 'ap', 'row_ids')}
    result = {'status': 'both-device-probes-revalidated-locally', 'arms': arms,
        'canonical_cross_geometry_bitwise_equal': same,
        'evidence_archive_sha256': sha(HERE / 'evidence-v1.tar.gz'),
        'retrieved_files_verified': len(manifest['files']),
        'full_solver_executed': False, 'physical_hardware_executed': False,
        'performance_claim': None,
        'limits': ['One finite-vector diagnostic per geometry.',
                   'No inactive-mask, one-update, full-solver or timing qualification.',
                   'ELF inventory is allocated low-address storage, not a stack bound.',
                   'Natural R3 host full solve fails unchanged scaled KKT gate.']}
    with (output / 'analysis.json').open('x') as f:
        json.dump(result, f, indent=2, sort_keys=True)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
