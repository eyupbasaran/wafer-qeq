"""Compile the resident two-update pilot once; inspect all stored compute ELFs.

This runner never imports an SDK runtime, materializes runtime auxiliaries,
invokes a scientific entrypoint, retries, or deletes evidence. Static layout
PASS is not numerical correctness, stack safety, or a runtime-fit certificate.
"""
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import signal
import time

import process_support as support
from elf_gate import inspect_build as inspect_memory
from elf_initializers import inspect_build as inspect_initializers, verify_manifest, INPUT_SHA

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND = '/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=1380,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)
BOUNDS = dict(compile_seconds=1200, runner_seconds=1380, outer_seconds=1440, transport_seconds=1800)
STATIC_LIMIT = 48128
INITIALIZER_SHA = 'fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
HELPER_PINS = {
    'process_support.py': 'f94f8faf1f12eed38b87b6f596a7e760d8e20007ae61084feabb8efed5d03fc2',
    'elf_gate.py': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21',
    'elf_initializers.py': '6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4',
}
ABI = {
    'pilot_input_bits': ('u32', 6), 'pilot_status': ('u32', 16),
    'pilot_vectors': ('u32', 12), 'pilot_sums': ('u32', 24),
    'pilot_scalars': ('u32', 46), 'pilot_h_trace': ('u32', 210), 'pilot_time': ('u16', 171),
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def interrupt(signum, frame):
    raise RuntimeError('Resident pilot compile-only bounded interrupt ' + str(signum))


def check_source_relationships(package, generation, initializer, source_manifest):
    """Tie new kernel/layout identities to generation; retain original data pins."""
    need(generation['schema'] == 'resident-two-update-source-input-v1'
         and generation['status'] == 'PASS_HOST_SOURCE_AND_INPUT_PREPARATION_NOT_COMPILED',
         'Exact source-generation schema/status')
    need((generation['n'], generation['nnz'], generation['width'], generation['height'])
         == (3000, 1259670, 40, 25), 'Source-generation geometry')
    need(generation['capacities'] == dict(max_local_nnz=1380, max_local_nnz_cols=75, max_local_nnz_rows=120),
         'Source-generation capacities')
    need(all(generation[k] == 0 for k in ('compiler_invocations', 'H_products', 'solver_runs', 'network_connections')),
         'Host-only source/input generation')
    need(set(generation['abi']) == set(ABI)
         and all((generation['abi'][n]['type'], generation['abi'][n]['words_per_pe']) == spec
                 for n, spec in ABI.items()), 'Final fixed pilot ABI declaration')
    sources = {n[7:]: entry for n, entry in generation['files'].items() if n.startswith('source/')}
    packaged = {n[7:]: entry for n, entry in package['files'].items() if n.startswith('source/')}
    baseline = initializer['sources']
    need(len(sources) == 1009 and set(sources) == set(baseline) and sources == packaged,
         'Exact generated/package source inventory and hashes')
    changes = {'kernel.csl', 'layout.csl', 'source-manifest.json'}
    need(all(sources[name] == entry for name, entry in baseline.items() if name not in changes),
         'All 1000 matrix initializers and six supporting CSL files remain unchanged')
    need({n for n in sources if n.startswith('matrix/')} == {f'matrix/pe_{i:04d}.csl' for i in range(1000)},
         'Exact 1000 per-PE matrix files')
    need(all(sources[name] != baseline[name] for name in changes),
         'New pilot kernel/layout/manifest must not masquerade as qualified original source')
    need(sources['kernel.csl']['sha256'] == package['source_kernel_sha256']
         and sources['layout.csl']['sha256'] == package['source_layout_sha256'],
         'Explicit new kernel/layout pins')
    need(source_manifest['schema'] == 'resident-two-update-source-v1'
         and source_manifest['status'] == 'GENERATED_UNCOMPILED'
         and source_manifest['outputs'] == {n: e for n, e in sources.items() if n != 'source-manifest.json'},
         'New source manifest inventories the actual generated CSL files')
    need(source_manifest['kernel_transformation']['generated_kernel_sha256'] == package['source_kernel_sha256']
         and source_manifest['kernel_transformation']['baseline_kernel_sha256'] == baseline['kernel.csl']['sha256'],
         'Kernel transformation binds old and new identities separately')
    need(generation['source_baseline_initializer_manifest']['sha256'] == INITIALIZER_SHA
         and source_manifest['qualified_initializer_manifest']['sha256'] == INITIALIZER_SHA,
         'Both generated manifests bind the preserved initializer proof')
    return dict(source_files_checked=1009, matrix_initializers_unchanged=1000,
                supporting_csl_files_unchanged=6, modified_csl_files=['kernel.csl', 'layout.csl'],
                kernel_sha256=package['source_kernel_sha256'], layout_sha256=package['source_layout_sha256'])


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0,
                  runtime_sessions_requested=0, scientific_entrypoints=0,
                  full_solver_executed=False, automatic_retry=False, cleanup=False,
                  static_limit_bytes=STATIC_LIMIT)
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        need(os.getuid() == 1000, 'Ubuntu UID')
        need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             == 'i-05427334d0e0bf830', 'Exact already-authorized VM')
        m = json.loads((ROOT / 'package-manifest.json').read_text())
        need(m['remote_namespace'] == str(ROOT) and m['bounds'] == BOUNDS
             and m['compile_seconds'] == 1200 and m['runtime_sessions'] == 0
             and m['compile_invocations'] == 1 and m['scientific_entrypoints'] == 0
             and m['params'] == PARAMS and m['static_limit_bytes'] == STATIC_LIMIT
             and m['representation'] == 'symmetric-seed0-permutation' and m['permutation_seed'] == 0,
             'Namespace, fixed parameters, static reserve and compile-only bounds')
        need(time.time() + BOUNDS['runner_seconds'] < m['deadline_epoch'], 'Deadline margin')
        actual = set()
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(), 'No package links')
            if p.is_file():
                actual.add(p.relative_to(ROOT).as_posix())
        need(actual == set(m['files']) | {'package-manifest.json'}, 'Closed compile package')
        need(not any((ROOT / n).exists() for n in ('build', 'logs', 'tmp', 'operation.json')),
             'Fresh compile namespace; no overwrite or cleanup')
        for name, expected in m['files'].items():
            rel = PurePosixPath(name)
            need(not rel.is_absolute() and '..' not in rel.parts and '\\' not in name, 'Safe package path')
            p = ROOT / name
            need(p.stat().st_size == expected['bytes'] and support.sha(p) == expected['sha256'], 'Package ' + name)
        for name, digest in HELPER_PINS.items():
            need(support.sha(ROOT / name) == digest, 'Unchanged reviewed helper: ' + name)
        need(m['initializer_manifest_sha256'] == support.sha(ROOT / 'initializer-manifest.json') == INITIALIZER_SHA,
             'Exact seed0 initializer proof')
        initializer = json.loads((ROOT / 'initializer-manifest.json').read_text())
        verify_manifest(initializer)
        need(m['input_arrays_sha256'] == INPUT_SHA == initializer['input_archive']['sha256'],
             'Exact matrix input archive identity; distinct from the chi/B runtime payload')
        generation_path = ROOT / 'source-generation-manifest.json'
        need(support.sha(generation_path) == m['source_generation_manifest_sha256'], 'Pinned source-generation manifest')
        generation = json.loads(generation_path.read_text())
        source_manifest = json.loads((ROOT / 'source/source-manifest.json').read_text())
        checked = check_source_relationships(m, generation, initializer, source_manifest)
        support.write('source-preflight.json', dict(status='PASS_FROZEN_RESIDENT_SOURCE_RELATIONSHIPS', **checked))
        memory = {line.split(':')[0]: int(line.split()[1]) * 1024
                  for line in Path('/proc/meminfo').read_text().splitlines()
                  if line.startswith(('MemAvailable:', 'MemTotal:'))}
        disk = shutil.disk_usage(ROOT).free
        support.write('resources.json', dict(memory=memory, disk_free_bytes=disk))
        need(memory['MemAvailable'] >= 4 * 1024**3 and disk >= 3 * 1024**3,
             'Compilation resource headroom; no cleanup')
        need(support.sha(IMAGE) == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a', 'SDK image')
        need(support.sha(SDK / 'cs_python') == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6', 'SDK helper')
        (ROOT / 'logs').mkdir()
        (ROOT / 'tmp').mkdir()
        os.environ.update(TMPDIR=str(ROOT / 'tmp'), APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
                          SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}', PYTHONDONTWRITEBYTECODE='1',
                          OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                          PATH=str(SDK) + os.pathsep + os.environ['PATH'])
        args = [SDK / 'cs_python', '-B', FRONTEND, '--arch=wse3', './layout.csl',
                '--params=' + ','.join(f'{k}:{v}' for k, v in PARAMS.items()),
                '--fabric-dims=47,27', '--fabric-offsets=4,1', '-o', ROOT / 'build',
                '--memcpy', '--channels', '1', '--width-west-buf=0', '--width-east-buf=0']
        result.update(status='FAIL_COMPILE', compile_invocations=1)
        if not support.command('compile', args, 1200, ROOT / 'source', dict(deadline_epoch=m['deadline_epoch'])):
            return 2
        result['status'] = 'FAIL_STORED_MEMORY_INVENTORY'
        memory = inspect_memory(ROOT / 'build', PARAMS, fabric_width=47, offset_x=4, offset_y=1)
        support.write('memory.json', memory)
        need(memory['stored_compute_images'] == 1000, 'All 1000 distinct compute images')
        result['status'] = 'FAIL_EXACT_INITIALIZERS'
        initializers = inspect_initializers(ROOT / 'build', initializer)
        support.write('initialized-memory.json', initializers)
        need(initializers['compute_images'] == 1000 and initializers['logical_elements_checked'] == 3108000
             and initializers['matrix_bytes_checked'] == 8976000, 'Complete exact matrix initializer coverage')
        result['status'] = 'FAIL_ENGINEERING_STATIC_RESERVE'
        need(memory['max_low_memory_end'] <= STATIC_LIMIT, 'At least 1024B measured static SRAM remainder on every stored image')
        result.update(status='PASS_STATIC_PILOT_LAYOUT', **checked,
                      input_arrays_sha256=INPUT_SHA, permutation_seed=0,
                      representation='symmetric-seed0-permutation',
                      stored_compute_images=memory['stored_compute_images'],
                      max_low_memory_end=memory['max_low_memory_end'],
                      minimum_static_remainder_bytes=49152 - memory['max_low_memory_end'],
                      operator_baseline_max_low_memory_end=43616,
                      static_memory_end_change_bytes=memory['max_low_memory_end'] - 43616,
                      initializer_status=initializers['status'],
                      numerical_correctness_proven=False, full_solver_fit_proven=False,
                      runtime_memory_fit_proven=False, dynamic_stack_safety_proven=False,
                      pilot_export_inventory_independently_verified=False,
                      static_reserve_scope='1024B prospective engineering reserve, not a compiler stack bound',
                      runtime_placement_verified=False)
        return 0
    except BaseException as e:
        result['error'] = repr(e)
        return 2
    finally:
        signal.alarm(0)
        support.write('operation.json', result)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())
