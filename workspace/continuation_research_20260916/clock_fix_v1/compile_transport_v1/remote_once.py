"""One clock-only full-grid compile; no runtime or implied timing qualification."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import time

ROOT = Path(__file__).resolve().parent
NAMESPACE = '/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-compile-v1'
BOUNDS = dict(compile_seconds=1800, runner_seconds=1980, outer_seconds=2040, transport_seconds=2220)
PARAMS = dict(nrows=3000, ncols=3000, pcols=50, prows=30, max_local_nnz=953,
              max_local_nnz_cols=60, max_local_nnz_rows=100, local_vec_sz=2,
              local_out_vec_sz=2, y_pad_start_row_idx=100)
CANDIDATE_MANIFEST_SHA = '18d432338266dfc4c3f3370770f1230b0858eea548442a53abf6b7c19dcb1ab9'
PARENT_MANIFEST_SHA = '5eccb2cdba845511c10c6f45e2a5b757ab4fb622a7dc4bf6777d94a659e83b0e'
PRIOR_RECEIPT_SHA = '9916f0e98d29055631d7a188908c9f45ff493b27f2d5e8bcab3bd3d3df4d6c1f'
CONTRACT_SHA = 'ee8addd04777831d849c00767592e03aa136f3b29b6b46ed66b42bfe46805cc8'
PREPARE_SHA = 'ab527fa51cd6f288e740c8bc0f49ec801d31926ef2b578924620cf24cead7e46'
SOURCE_SCHEMA = 'qeq-resident-grid-source-v1'
SOURCE_STATUS = 'PASS_SOURCE_PREPARATION_ONLY'
SUPPORT_SHA = 'f94f8faf1f12eed38b87b6f596a7e760d8e20007ae61084feabb8efed5d03fc2'
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND = '/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def item(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def validate_candidate(files, generation_raw):
    """Hash-pinned reviewed generation plus complete outer/inner inventories."""
    need(len(CANDIDATE_MANIFEST_SHA) == 64 and item(generation_raw)['sha256'] == CANDIDATE_MANIFEST_SHA,
         'Exact independently reviewed new-geometry candidate manifest')
    g = json.loads(generation_raw)
    need(g['schema'] == SOURCE_SCHEMA and g['status'] == SOURCE_STATUS, 'New grid source schema/status')
    need({n: item(raw) for n, raw in files.items()} == g['files'], 'Closed outer candidate inventory')
    geometry = g['geometry']
    need(g['params'] == PARAMS and geometry['width'] == 50 and geometry['height'] == 30
         and geometry['owners'] == 1500 and geometry['local_size'] == 2 and geometry['n'] == 3000,
         'Exact reviewed 50x30 L2 geometry and capacities')
    need(g['selected_owners'] is None and g['real_owner_count'] == 1500 and g['stub_count'] == 0
         and g['stub_grid_must_never_run'] is False, 'All 1500 real owners and no stubs')
    source = {n[7:]: item(raw) for n, raw in files.items() if n.startswith('source/')}
    need(source == g['sources'] and 'layout.csl' in source and 'stub.csl' not in source,
         'Exact full source inventory without stub implementation')
    need({name for name in source if name.startswith('matrix/')} ==
         {f'matrix/pe_{owner:04d}.csl' for owner in range(1500)}, 'Exact 1500 matrix source modules')
    authored = json.loads(files['source/source-manifest.json'])
    need(authored['schema'] == 'qeq-resident-grid-csl-v1' and authored['status'] == 'GENERATED_UNCOMPILED'
         and authored['geometry'] == geometry and authored['selected_owners'] is None
         and authored['stub_grid_must_never_run'] is False
         and authored['outputs'] == {n: pin for n, pin in source.items() if n != 'source-manifest.json'},
         'Inner source manifest binds every actual source file')
    layout = files['source/layout.csl']
    need(layout.count(b'@set_tile_code(') == 1500 and layout.count(b'"kernel.csl"') == 1500
         and layout.count(b'"stub.csl"') == 0, 'All-real full layout source counts')
    need(g['compiler_invocations'] == g['runtime_sessions'] == g['H_products'] == g['solver_runs'] == 0,
         'Candidate preparation remained local and compiler-free')
    return g


def validate_clock_lineage(files, generation_raw, parent_raw, parent_kernel, parent_inner, producers, contract):
    """Exact full-parent kernel deletion, with independently pinned helper code."""
    need(item(producers['contract.py'])['sha256'] == CONTRACT_SHA
         and item(producers['prepare.py'])['sha256'] == PREPARE_SHA, 'Pinned clock-fix helpers')
    contract.validate(files, generation_raw, parent_raw, parent_kernel, parent_inner, producers,
                      CANDIDATE_MANIFEST_SHA)
    return json.loads(generation_raw)['clock_fix']


def interrupt(signum, frame):
    raise RuntimeError('Bounded full-grid compiler operation interrupted ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0, compile_labels=[],
                  runtime_sessions_requested=0, scientific_entrypoints=0, automatic_retry=False, cleanup=False,
                  full_grid_real_owner_count=1500, stub_count=0, linked_fit_proven=False, full_grid_fit_proven=False,
                  numerical_correctness_proven=False, compiled_abi_proven=False)
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        need(os.getuid() == 1000 and Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             == 'i-05427334d0e0bf830', 'Pinned VM and ubuntu UID')
        m = json.loads((ROOT / 'package-manifest.json').read_text())
        need(str(ROOT) == NAMESPACE == m['remote_namespace'] and m['schema'] == 'resident-clockfix50x30-fullgrid-compile-v1'
             and m['bounds'] == BOUNDS and m['params'] == PARAMS and m['compile_invocations_max'] == 1
             and m['runtime_sessions'] == m['scientific_entrypoints'] == 0,
             'Exact fresh full-grid compile-only scope')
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
        producers = {'contract.py': (ROOT / 'clock_contract.py').read_bytes(),
                     'prepare.py': (ROOT / 'provenance/clock/prepare.py').read_bytes()}
        need(item(producers['contract.py'])['sha256'] == CONTRACT_SHA, 'Contract identity before import')
        import clock_contract
        lineage = validate_clock_lineage(files, generation_raw,
            (ROOT / 'provenance/full-parent-manifest.json').read_bytes(),
            (ROOT / 'provenance/full-parent-kernel.csl').read_bytes(),
            (ROOT / 'provenance/full-parent-source-manifest.json').read_bytes(), producers, clock_contract)
        need(m['clock_source_lineage'] == lineage and m['prior_receipt_sha256'] == PRIOR_RECEIPT_SHA,
             'Exact clock-only candidate and acknowledged runtime predecessor')
        need(item((ROOT / 'provenance/time-internal.csl').read_bytes())['sha256'] == clock_contract.SDK_TIME_SHA,
             'Authenticated installed clock-reset semantics')
        need(set(generation['helper_sources']) == {'generate.py', 'geometry.py', 'csl_transform.py'},
             'Exact source generation helper set')
        for name, pin in generation['helper_sources'].items():
            need(m['files']['provenance/generator/' + name] == pin, 'Pinned actual generator helper ' + name)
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
        result['compile_passed'] = support.command('compile', args, 1800, ROOT / 'source',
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

