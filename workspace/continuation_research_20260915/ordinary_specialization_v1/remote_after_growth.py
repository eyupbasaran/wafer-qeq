"""One bounded selected-PE compile diagnostic; the stub grid must never run."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import time

ROOT = Path(__file__).resolve().parent
BOUNDS = dict(compile_seconds=240, runner_seconds=420, outer_seconds=480, transport_seconds=660)
SOURCE_RECEIPT = '0bf05dc5b13b72827cdbf921483dc2e6a112324137982ef818d97d2e2a91644d'
PRIOR_RECEIPT = '8cddf6254a6f3e7d986abefe6df936bb48cc1d1cb59914d1cdaf17aa31b50ef6'
LIB_SHA = 'd9c1fc1f029a57c832d3ca422275c4c53bdad9fc37fe271bc2889f81a9a75484'
PARENT_KERNEL = 'b15469775a2416d2b61ebaaf1c26607dd7d8cfd2af7556e4c218981a968d62fa'
PARENT_NATIVE = 'cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b'
PARENT_INVENTORY = 'df18604ff2c353aafb9ef44ee666f08b1f5cd7f84c07eb59f0aadf380834c778'
ORIGINAL_PAIRED_RECEIPT = '9ff9a02d7007c90b7c6e46eb6741e85f6fd480ee1e61461531f9a496a5f4d05c'
INSPECT_SOURCE_MANIFEST = '8c578ac956b6be72d1088f5026a3c5330d3b70495ecdd2ecbe234a8336203948'
NATIVE = 'hypersparse_spmv/pe.csl'
CHANGED = [NATIVE, 'kernel.csl']
KERNEL_BEFORE = b'        spmv_mod.begin_carry();\n'
KERNEL_AFTER = b'        record_wrapper_error();\n        finish_body();\n'
NATIVE_EDITS = [
    (b'var h_mode: u32 = 0;', b'const h_mode: u32 = 0;'),
    (b'    if (mode > 1 or epoch == 0 or epoch > 65535 or\n',
     b'    if (mode != 0 or epoch == 0 or epoch > 65535 or\n'),
    (b'    h_mode = mode;\n    (native_status.*)[2] = 1;\n',
     b'    (native_status.*)[2] = 1;\n')]


def need(ok, message):
    if not ok:
        raise ValueError(message)


def item(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def replace_once(raw, before, after):
    need(raw.count(before) == 1, 'Exactly one reviewed source anchor: ' + repr(before))
    return raw.replace(before, after, 1)


def validate_source(m, root):
    """Four exact reversals in two files; no generalized native-source exemption."""
    parent = json.loads((root / 'parent-source-inventory.json').read_text())
    generated = json.loads((root / 'generation-manifest.json').read_text())
    need(item(json.dumps(parent, sort_keys=True, separators=(',', ':')).encode())['sha256'] == PARENT_INVENTORY,
         'Exact complete inspect-parent inventory, including every native support and matrix module')
    need(generated['schema'] == 'resident-pcg-ordinary-only-specialization-source-v1'
         and generated['status'] == 'PASS_SOURCE_ONLY_ORDINARY_SPECIALIZATION_NOT_COMPILED',
         'Source-only ordinary specialization contract')
    names = ('exact_four_anchor_specialization', 'reverse_restores_inspect_parent', 'only_kernel_and_native_changed',
             'all_1000_matrix_modules_unchanged', 'other_1008_source_files_unchanged', 'layout_and_stubs_unchanged',
             'fragment_unchanged', 'actual_source_abi_unchanged', 'ordinary_arithmetic_unchanged',
             'reset_poison_and_exports_preserved')
    need(all(generated['assertions'].get(n) is True for n in names), 'Explicit specialization preservation assertions')
    source = {n[len('pilot/source/'):]: v for n, v in m['files'].items() if n.startswith('pilot/source/')}
    need(source == generated['source_files'] and set(source) == set(parent)
         and generated['parent_source_files'] == parent and len(source) == 1010,
         'Closed candidate and inspect-parent inventories')
    need(generated['lineage']['inspect_compile_receipt']['sha256'] == SOURCE_RECEIPT
         and generated['lineage']['paired_receipt']['sha256'] == ORIGINAL_PAIRED_RECEIPT
         and generated['lineage']['inspect_source_manifest']['sha256'] == INSPECT_SOURCE_MANIFEST,
         'Exact measured inspect parent and original matrix lineage')
    need(generated['changed_files'] == CHANGED and generated['supported_modes'] == [0]
         and generated['mode1_supported'] is False
         and generated['unsupported_q_ready'] == 'record_wrapper_error_then_common_done',
         'Explicit two-file private mode-0 capability narrowing')
    need(generated['selected_owners'] == [0, 41, 519, 999] and generated['width'] == 40
         and generated['height'] == 25 and generated['assignments'] == 1000
         and generated['stub_assignments'] == 996 and generated['stub_grid_must_never_run'] is True,
         'Fixed non-executable selected grid')
    observed_changes = []
    for name, pin in source.items():
        raw = (root / 'pilot/source' / name).read_bytes()
        need(item(raw) == pin, 'Source hash ' + name)
        if pin != parent[name]:
            observed_changes.append(name)
        if name == 'kernel.csl':
            need(generated['output_kernel'] == pin and generated['parent_kernel'] == parent[name],
                 'Exact generated kernel identities')
            need(raw.count(b'noinline fn ') == 1
                 and raw.count(b'noinline fn pilot_inspect(value: f32) f32 {') == 1,
                 'Retain only inspect noinline, no accumulated add/mul/sum/dot flags')
            restored = replace_once(raw, KERNEL_AFTER, KERNEL_BEFORE)
            need(item(restored) == parent[name] and item(restored)['sha256'] == PARENT_KERNEL,
                 'Exact inspect kernel after sole Q_READY carry-root reversal')
        elif name == NATIVE:
            need(generated['output_native'] == pin and generated['parent_native'] == parent[name],
                 'Exact generated private native identities')
            restored = raw
            for before, after in reversed(NATIVE_EDITS):
                restored = replace_once(restored, after, before)
            need(item(restored) == parent[name] and item(restored)['sha256'] == PARENT_NATIVE,
                 'Exact native source after three reviewed mode-specialization reversals')
        else:
            need(pin == parent[name], 'All other 1008 source files unchanged: ' + name)
    need(sorted(observed_changes) == CHANGED, 'Exactly the two reviewed files changed')
    need(generated['compiler_invocations'] == generated['runtime_sessions'] == generated['network_connections'] == 0,
         'Generation remained local')
    return generated

def interrupt(signum, frame):
    raise RuntimeError('Bounded ordinary outline diagnostic interrupted ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0, compile_labels=[],
                  runtime_sessions_requested=0, scientific_entrypoints=0, automatic_retry=False,
                  cleanup=False, stub_grid_never_run=True, full_grid_fit_proven=False,
                  numerical_correctness_proven=False)
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        need(os.getuid() == 1000, 'Ubuntu UID')
        need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == 'i-05427334d0e0bf830',
             'Authorized VM')
        m = json.loads((ROOT / 'package-manifest.json').read_text())
        need(m['schema'] == 'resident-pcg-ordinary-specialized-compile-v1' and m['remote_namespace'] == str(ROOT)
             and str(ROOT) == '/home/ubuntu/qeq-resident-pcg-ordinary-specialized-20260915-compile-v2'
             and m['bounds'] == BOUNDS and m['compile_invocations_max'] == 1
             and m['runtime_sessions'] == m['scientific_entrypoints'] == 0
             and m['prior_receipt_sha256'] == PRIOR_RECEIPT
             and m['source_lineage_receipt_sha256'] == SOURCE_RECEIPT,
             'Fixed compile-only scope and separate lineage/custody')
        need(time.time() + BOUNDS['runner_seconds'] < m['deadline_epoch'], 'Runner deadline margin')
        actual = set()
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(), 'No package links')
            if p.is_file():
                actual.add(p.relative_to(ROOT).as_posix())
        need(actual == set(m['files']) | {'package-manifest.json'}, 'Closed package inventory')
        for name, pin in m['files'].items():
            path = ROOT / name
            need(item(path.read_bytes()) == pin and not path.stat().st_mode & 0o222,
                 'Exact read-only packaged file ' + name)
        need(item((ROOT / 'paired_probe.py').read_bytes())['sha256'] == LIB_SHA, 'Unchanged qualified capture library')
        import paired_probe as lib
        for name, sha in lib.HELPER_PINS.items():
            need(item((ROOT / name).read_bytes())['sha256'] == sha, 'Pinned helper ' + name)
        import process_support as support
        import elf_initializers as initial
        import elf_gate as gate
        need(m['params'] == lib.PARAMS and m['selected_owners'] == lib.SELECTED
             and m['collector'] == lib.COLLECTOR, 'Unchanged grid/capacities/capture bounds')
        need(item((ROOT / 'initializer-manifest.json').read_bytes())['sha256'] == lib.INITIALIZER_SHA,
             'Frozen matrix manifest')
        validate_source(m, ROOT)
        initializer = json.loads((ROOT / 'initializer-manifest.json').read_text())
        by_payload = initial.verify_manifest(initializer)
        need(support.sha(lib.IMAGE) == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a', 'SDK image')
        need(support.sha(lib.SDK / 'cs_python') == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6',
             'SDK helper')
        available = next(int(x.split()[1]) * 1024 for x in Path('/proc/meminfo').read_text().splitlines()
                         if x.startswith('MemAvailable:'))
        resources = dict(available_memory_bytes=available, disk_free_bytes=shutil.disk_usage(ROOT).free)
        support.write('resources.json', resources)
        need(available >= 4 * 1024**3 and resources['disk_free_bytes'] >= 3 * 1024**3, 'Resource headroom')
        for name in ('logs', 'tmp', 'objects'):
            (ROOT / name).mkdir(exist_ok=False)
        os.environ.update(APPTAINER_BINDPATH=f'{ROOT}:{ROOT}', SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',
                          TMPDIR=str(ROOT / 'tmp'), PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1',
                          OMP_NUM_THREADS='1', PATH=str(lib.SDK) + os.pathsep + os.environ['PATH'])
        collector = lib.ObjectCollector(ROOT / 'tmp', ROOT / 'objects/pilot',
                                       selector=lambda raw, parsed: lib.classify_object(raw, parsed, by_payload, initial))
        args = [lib.SDK / 'cs_python', '-B', lib.FRONTEND, '--arch=wse3', './layout.csl',
                '--params=' + ','.join(f'{k}:{v}' for k, v in lib.PARAMS.items()),
                '--fabric-dims=47,27', '--fabric-offsets=4,1', '-o', ROOT / 'pilot/build',
                '--memcpy', '--channels', '1', '--width-west-buf=0', '--width-east-buf=0',
                '--verbose', '--max-parallelism=2']
        result.update(status='FAIL_COMPILE_DIAGNOSTIC', compile_invocations=1, compile_labels=['pilot'])
        collector.start()
        try:
            result['compile_passed'] = support.command('pilot', args, 240, ROOT / 'pilot/source',
                                                       dict(deadline_epoch=m['deadline_epoch']))
        finally:
            result['collector'] = collector.stop()
        status = json.loads((ROOT / 'logs/pilot.status.json').read_text())
        result.update(compile_returncode=status['returncode'], known_terminated=status['known_terminated'])
        need(result['known_terminated'] and result['collector']['thread_joined'], 'Known compiler/collector termination')
        result['object_coverage'] = lib.object_coverage(ROOT / 'objects/pilot', result['collector'], initializer, initial)
        support.write('pilot/object-coverage.json', result['object_coverage'])
        if result['compile_passed']:
            gate.check_params(json.loads((ROOT / 'pilot/build/out.json').read_text())['params'], lib.PARAMS)
            selected = lib.selected_elf_gate(ROOT / 'pilot/build', initializer, initial)
            support.write('pilot/selected-matrix.json', selected)
            result['selected_matrix_gate'] = selected
        for name, pin in m['files'].items():
            need(item((ROOT / name).read_bytes()) == pin, 'All package bytes preserved ' + name)
        complete = (result['object_coverage']['complete_selected_payload_coverage']
                    and not result['collector']['errors'] and not result['collector']['capacity_exhausted']
                    and not result['collector']['scan_limit_hit'])
        result['status'] = 'PASS_OUTLINE_OBJECT_CAPTURE_ONLY' if complete else 'PARTIAL_OUTLINE_DIAGNOSTIC_CAPTURE'
        result['compiler_object_finality_proven'] = False
        return 0
    except BaseException as exc:
        result['error'] = repr(exc)
        return 2
    finally:
        signal.alarm(0)
        with (ROOT / 'operation.json').open('x') as f:
            json.dump(result, f, indent=2, allow_nan=False)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())
