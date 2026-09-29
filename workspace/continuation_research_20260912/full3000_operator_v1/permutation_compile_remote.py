"""Compile the frozen-input operator once and inspect every stored initializer.

No simulator invocation. The caller holds a durable VM job until retrieval.
"""
import json
import os
from pathlib import Path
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


def need(ok, message):
    if not ok:
        raise ValueError(message)


def interrupt(signum, frame):
    raise RuntimeError('Permutation compilation bounded interrupt ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0,
                  runtime_sessions_requested=0, scientific_entrypoints=0,
                  full_solver_executed=False, automatic_retry=False, cleanup=False)
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(1380)
    try:
        need(os.getuid() == 1000, 'Ubuntu UID')
        need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
             == 'i-05427334d0e0bf830', 'Exact VM')
        m = json.loads((ROOT / 'package-manifest.json').read_text())
        need(m['remote_namespace'] == str(ROOT) and m['compile_seconds'] == 1200
             and m['runtime_sessions'] == 0 and m['compile_invocations'] == 1
             and m['scientific_entrypoints'] == 0 and m['params'] == PARAMS
             and m['representation'] == 'symmetric-seed0-permutation' and m['permutation_seed'] == 0,
             'Namespace, exact candidate parameters and compile-only bounds')
        need(time.time() + 1380 < m['deadline_epoch'], 'Deadline margin')
        actual = set()
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(), 'No package links')
            if p.is_file():
                actual.add(p.relative_to(ROOT).as_posix())
        need(actual == set(m['files']) | {'package-manifest.json'}, 'Closed package')
        for name, e in m['files'].items():
            p = ROOT / name
            need(p.stat().st_size == e['bytes'] and support.sha(p) == e['sha256'], 'Package ' + name)
        initializer = json.loads((ROOT / 'initializer-manifest.json').read_text())
        verify_manifest(initializer)
        semantic_path = ROOT / 'provenance/candidate-semantic-gate.json'
        semantic = json.loads(semantic_path.read_text())
        need(m['input_arrays_sha256'] == INPUT_SHA != m['original_input_arrays_sha256']
             and m['input_archive'] == initializer['input_archive'] == semantic['input_archive']
             and support.sha(ROOT / 'initializer-manifest.json') == m['initializer_manifest_sha256']
             and support.sha(ROOT / 'permutation.npz') == m['permutation_archive_sha256']
             and support.sha(semantic_path) == m['semantic_gate_sha256']
             and semantic['status'] == 'PASS_INDEPENDENT_PERMUTATION_COMPILE_INPUT_GATE',
             'Exact candidate source, coefficient and permutation identities')
        need(semantic['source_files'] == initializer['sources']
             and all(m['files'].get('source/' + n) == entry for n, entry in initializer['sources'].items()),
             'Prospectively checked source tree remains byte-exact')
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
        if not support.command('compile', args, 1200, ROOT / 'source',
                               dict(deadline_epoch=m['deadline_epoch'])):
            return 2
        result['status'] = 'FAIL_STORED_MEMORY_INVENTORY'
        memory = inspect_memory(ROOT / 'build', PARAMS, fabric_width=47, offset_x=4, offset_y=1)
        support.write('memory.json', memory)
        need(memory['stored_compute_images'] == 1000, 'All 1000 distinct compute images')
        result['status'] = 'FAIL_EXACT_INITIALIZERS'
        initializers = inspect_initializers(ROOT / 'build', initializer)
        support.write('initialized-memory.json', initializers)
        result.update(status='PASS_COMPILED_PERMUTED_OPERATOR',
                      input_arrays_sha256=INPUT_SHA, permutation_seed=0,
                      representation='symmetric-seed0-permutation',
                      stored_compute_images=memory['stored_compute_images'],
                      max_low_memory_end=memory['max_low_memory_end'],
                      previous_max_low_memory_end=48320,
                      static_memory_end_change_bytes=memory['max_low_memory_end'] - 48320,
                      initializer_status=initializers['status'],
                      numerical_correctness_proven=False, full_solver_fit_proven=False,
                      dynamic_matrix_update_performance_claim=False)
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

