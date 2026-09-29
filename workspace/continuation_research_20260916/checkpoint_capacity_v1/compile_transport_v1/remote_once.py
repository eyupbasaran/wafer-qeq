"""One 240-second selected Hq capacity compile; no runtime or implied fit."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import time

ROOT = Path(__file__).resolve().parent
NAMESPACE = '/home/ubuntu/qeq-resident-hq-capacity-selected-20260916-compile-v1'
BOUNDS = dict(compile_seconds=240, runner_seconds=540, outer_seconds=600, transport_seconds=780)
PARAMS = dict(nrows=3000, ncols=3000, pcols=50, prows=30, max_local_nnz=953,
              max_local_nnz_cols=60, max_local_nnz_rows=100, local_vec_sz=2,
              local_out_vec_sz=2, y_pad_start_row_idx=100)
CANDIDATE_MANIFEST_SHA = 'abba635d40f2e4f07462fa9d77cf79570b071cbdbcf300933f5937f587fda6ac'
SOURCE_SCHEMA = 'qeq-resident-checkpoint-capacity-source-v1'
SOURCE_STATUS = 'PASS_SOURCE_PREPARATION_ONLY_CAPACITY_PROBE'
SELECTED_OWNERS = [0, 49, 51, 621, 775, 1249, 1450, 1499]
STATIC_LIMIT_BYTES = 48128
PARENT_MANIFEST_SHA = '5eccb2cdba845511c10c6f45e2a5b757ab4fb622a7dc4bf6777d94a659e83b0e'
LINEAGE_SHA = '9a572c0884ecf0241756a269d40457e6c13b0cde36b76c3429ceb20e4e672bd4'
SELECTOR_SHA = '3525b4794f1d80591e206d2e0287b4959b0d7842bc9788cb072328372071ac4a'
GENERATOR_SHA = '1ff890d1426ae0cbbeb547b1bf05e3b5faa1397d251a1a6dd9133082ece95f1c'
SUPPORT_SHA = 'f94f8faf1f12eed38b87b6f596a7e760d8e20007ae61084feabb8efed5d03fc2'
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND = '/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def item(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def validate_lineage(raw):
    need(item(raw)['sha256'] == LINEAGE_SHA, 'Pinned independent local source-lineage audit')
    audit = json.loads(raw)
    need(audit['status'] == 'PASS_SOURCE_LINEAGE_ONLY'
         and audit['candidate_manifest_sha256'] == CANDIDATE_MANIFEST_SHA
         and audit['parent_manifest_sha256'] == PARENT_MANIFEST_SHA
         and audit['files_verified'] == 1514 and audit['unchanged_matrix_modules'] == 1500
         and audit['selected_owners'] == SELECTED_OWNERS
         and audit['ordinary_math_fragment_identical'] is True
         and audit['all_parameter_blocks_preserved'] is True
         and audit['source_reversal_to_parent_verified'] is True
         and audit['compiler_invocations'] == audit['runtime_sessions'] == 0
         and audit['linked_fit_or_reachability_proven'] is False and audit['scientific_result'] is False,
         'Independent audit remains a source-only capacity prerequisite')


def validate_candidate(files, generation_raw):
    """Hash-pinned reviewed generation plus complete outer/inner inventories."""
    need(len(CANDIDATE_MANIFEST_SHA) == 64 and item(generation_raw)['sha256'] == CANDIDATE_MANIFEST_SHA,
         'Exact independently reviewed Hq capacity candidate manifest')
    g = json.loads(generation_raw)
    need(g['schema'] == SOURCE_SCHEMA and g['status'] == SOURCE_STATUS, 'Capacity source schema/status')
    need({n: item(raw) for n, raw in files.items()} == g['files'], 'Closed outer candidate inventory')
    geometry = g['geometry']
    need(g['params'] == PARAMS and geometry['width'] == 50 and geometry['height'] == 30
         and geometry['owners'] == 1500 and geometry['local_size'] == 2 and geometry['n'] == 3000,
         'Exact reviewed 50x30 L2 geometry and capacities')
    selected = g['selected_owners']
    need(selected == SELECTED_OWNERS and all(type(owner) is int for owner in selected),
         'Exact eight selected capacity owners')
    need(g['real_owner_count'] == len(selected) and g['stub_count'] == 1500 - len(selected)
         and g['stub_grid_must_never_run'] is True,
         'Compile-only selected stub grid')
    need(g['capacity_only'] is True and g['probe_entry'] == 'hq_probe'
         and g['supported_operator_modes'] == [0, 1] and g['ordinary_pilot_mode'] == 0
         and g['probe_mode'] == g['probe_epoch'] == 1
         and g['static_limit_bytes'] == STATIC_LIMIT_BYTES, 'Capacity-only source and unchanged endpoint policy')
    need(all(g[name] is False for name in ('full_grid_fit_proven', 'selected_linked_fit_proven',
         'complete_checkpoint_implemented', 'numerical_qualification', 'performance_claimed')),
         'No prior fit, complete-checkpoint, numerical or performance claim')
    need(g['parent_manifest_sha256'] == PARENT_MANIFEST_SHA
         and g['pinned_selector_sha256'] == SELECTOR_SHA
         and g['generator'] == dict(bytes=16562, sha256=GENERATOR_SHA), 'Exact source lineage helpers')
    source = {n[7:]: item(raw) for n, raw in files.items() if n.startswith('source/')}
    need(source == g['sources'] and 'layout.csl' in source and 'stub.csl' in source,
         'Exact source inventory with explicit stub implementation')
    need(len(source) == 1510 and len(files) == 1514
         and {n for n in files if not n.startswith('source/')} ==
         {'input/arrays.npz', 'input/matrix.npz', 'schedule.json', 'pilot_math.csl'},
         'Exact candidate source/input scope')
    need({name for name in source if name.startswith('matrix/')} ==
         {f'matrix/pe_{owner:04d}.csl' for owner in range(1500)}, 'Exact 1500 matrix source modules')
    authored = json.loads(files['source/source-manifest.json'])
    need(authored['schema'] == 'qeq-resident-checkpoint-capacity-csl-v1'
         and authored['status'] == 'GENERATED_UNCOMPILED_CAPACITY_ONLY'
         and authored['geometry'] == geometry and authored['selected_owners'] == selected
         and authored['stub_grid_must_never_run'] is True
         and authored['parent_manifest_sha256'] == PARENT_MANIFEST_SHA
         and authored['outputs'] == {n: pin for n, pin in source.items() if n != 'source-manifest.json'},
         'Inner source manifest binds every actual source file')
    parent = g['parent_source_files']
    changed = {'kernel.csl', 'hypersparse_spmv/pe.csl', 'layout.csl', 'source-manifest.json'}
    need(len(parent) == 1509 and set(source) - set(parent) == {'stub.csl'}
         and set(parent) - set(source) == set()
         and {n for n in parent if parent[n] != source[n]} == changed,
         'Only the reviewed capacity transform differs from the full parent source')
    need(all(source[f'matrix/pe_{owner:04d}.csl'] == parent[f'matrix/pe_{owner:04d}.csl']
             for owner in range(1500)), 'All 1500 matrix source modules unchanged')
    need(item(files['pilot_math.csl'])['sha256'] == g['fragment_sha256'] ==
         '45310bc0fbe79cffb91b7e39b8a8b7718ecce8c8bfc89538e66dfd2520786a89',
         'Ordinary math fragment unchanged')
    layout = files['source/layout.csl']
    need(layout.count(b'@set_tile_code(') == 1500 and layout.count(b'"kernel.csl"') == len(selected)
         and layout.count(b'"stub.csl"') == 1500 - len(selected), 'Selected layout source counts')
    need(layout.count(b'@export_name("hq_probe", fn()void);') == 1
         and files['source/kernel.csl'].count(b'@export_symbol(hq_probe);') == 1
         and files['source/stub.csl'].count(b'@export_symbol(hq_probe);') == 1,
         'Declared capacity RPC exports only; no runtime binding or ELF function-symbol claim')
    need(g['compiler_invocations'] == g['runtime_sessions'] == g['H_products'] == g['solver_runs'] == 0,
         'Candidate preparation remained local and compiler-free')
    return g


def interrupt(signum, frame):
    raise RuntimeError('Bounded selected-grid compiler operation interrupted ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0, compile_labels=[],
                  runtime_sessions_requested=0, scientific_entrypoints=0, automatic_retry=False, cleanup=False,
                  selected_stub_grid_never_run=True, linked_fit_proven=False, full_grid_fit_proven=False,
                  numerical_correctness_proven=False, compiled_abi_proven=False,
                  capacity_only=True, static_limit_bytes=STATIC_LIMIT_BYTES, runtime_binding_proven=False)
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        need(os.getuid() == 1000 and Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             == 'i-05427334d0e0bf830', 'Pinned VM and ubuntu UID')
        m = json.loads((ROOT / 'package-manifest.json').read_text())
        need(str(ROOT) == NAMESPACE == m['remote_namespace'] and m['schema'] == 'resident-hq-capacity-selected-compile-v1'
             and m['bounds'] == BOUNDS and m['params'] == PARAMS and m['compile_invocations_max'] == 1
             and m['runtime_sessions'] == m['scientific_entrypoints'] == 0
             and m['capacity_only'] is True and m['stub_grid_must_never_run'] is True
             and m['static_limit_bytes'] == STATIC_LIMIT_BYTES and m['source_lineage_sha256'] == LINEAGE_SHA,
             'Exact fresh selected-grid compile-only scope')
        need(time.time() + BOUNDS['runner_seconds'] < m['deadline_epoch'], 'Runner deadline margin')
        actual = set()
        for path in ROOT.rglob('*'):
            need(not path.is_symlink(), 'No package symlinks')
            if path.is_file():
                actual.add(path.relative_to(ROOT).as_posix())
        need(actual == set(m['files']) | {'package-manifest.json'}, 'Closed compile package')
        for name, pin in m['files'].items():
            path = ROOT / name
            need(item(path.read_bytes()) == pin and not path.stat().st_mode & 0o222,
                 'Exact read-only packaged file ' + name)
        need(item((ROOT / 'process_support.py').read_bytes())['sha256'] == SUPPORT_SHA, 'Unchanged bounded process helper')
        import process_support as support
        generation_raw = (ROOT / 'candidate-manifest.json').read_bytes()
        candidate_manifest = json.loads(generation_raw)
        need(set(candidate_manifest['files']).issubset(m['files']), 'Every candidate path is packaged')
        files = {name: (ROOT / name).read_bytes() for name in candidate_manifest['files']}
        generation = validate_candidate(files, generation_raw)
        need(m['files']['provenance/generator/generation.py'] == generation['generator']
             and m['files']['provenance/generator/selection.py']['sha256'] == SELECTOR_SHA,
             'Pinned capacity generator and owner selector provenance; not executed remotely')
        validate_lineage((ROOT / 'provenance/source-lineage.json').read_bytes())
        need(m['candidate_manifest_sha256'] == CANDIDATE_MANIFEST_SHA
             and m['selected_owners'] == generation['selected_owners'], 'Exact package-to-candidate binding')
        available = next(int(line.split()[1]) * 1024 for line in Path('/proc/meminfo').read_text().splitlines()
                         if line.startswith('MemAvailable:'))
        resources = dict(available_memory_bytes=available, disk_free_bytes=shutil.disk_usage(ROOT).free)
        support.write('resources.json', resources)
        need(available >= 4 * 1024**3 and resources['disk_free_bytes'] >= 3 * 1024**3,
             'Unchanged conservative resource headroom')
        need(support.sha(IMAGE) == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a', 'Pinned SDK image')
        need(support.sha(SDK / 'cs_python') == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6',
             'Pinned SDK helper')
        (ROOT / 'logs').mkdir(exist_ok=False)
        (ROOT / 'tmp').mkdir(exist_ok=False)
        os.environ.update(TMPDIR=str(ROOT / 'tmp'), APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
                          SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}', PYTHONDONTWRITEBYTECODE='1',
                          OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                          PATH=str(SDK) + os.pathsep + os.environ['PATH'])
        args = [SDK / 'cs_python', '-B', FRONTEND, '--arch=wse3', './layout.csl',
                '--params=' + ','.join(f'{key}:{value}' for key, value in PARAMS.items()),
                '--fabric-dims=57,32', '--fabric-offsets=4,1', '-o', ROOT / 'build',
                '--memcpy', '--channels', '1', '--width-west-buf=0', '--width-east-buf=0',
                '--verbose', '--max-parallelism=2']
        result.update(status='FAIL_COMPILE', compile_invocations=1, compile_labels=['compile'])
        result['compile_passed'] = support.command('compile', args, 240, ROOT / 'source',
                                                    dict(deadline_epoch=m['deadline_epoch']))
        status = json.loads((ROOT / 'logs/compile.status.json').read_text())
        result.update(known_terminated=status['known_terminated'], compiler_returncode=status['returncode'])
        need(status['known_terminated'] is True, 'Compiler process custody unresolved')
        for name, pin in m['files'].items():
            need(item((ROOT / name).read_bytes()) == pin, 'All packaged bytes preserved ' + name)
        result['status'] = 'PASS_COMPILER_EXIT_ONLY_UNQUALIFIED' if result['compile_passed'] else 'FAIL_COMPILE'
        return 0 if result['compile_passed'] else 2
    except BaseException as exc:
        result['error'] = repr(exc)
        return 2
    finally:
        signal.alarm(0)
        with (ROOT / 'operation.json').open('x') as stream:
            json.dump(result, stream, indent=2, allow_nan=False)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())
