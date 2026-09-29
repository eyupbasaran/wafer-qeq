"""One bounded native Kahan-Hq operator compile and conditional runtime.

No retry, cleanup, solver or scientific arithmetic is implemented in this
transport module. One native operator driver may run after the frozen gates. Sources, fixture, deadline and exact protocol result are
prospectively authenticated by the package manifest.
"""
import hashlib
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import shutil
import signal
import socket
import stat
import subprocess
import time
import zipfile

from elf_gate import inspect_build, recheck

ROOT = Path(__file__).resolve().parent
REMOTE = '/home/ubuntu/qeq-kahan-hq-20260911-v2'
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
IMAGE_SHA256 = '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
HELPER_SHA256 = '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
FRONTEND = '/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
PARAMS = dict(nrows=192, ncols=192, pcols=8, prows=8, max_local_nnz=200,
              max_local_nnz_cols=24, max_local_nnz_rows=24, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=24)
GEOMETRY = dict(nrows=192, ncols=192, width=8, height=8, local_vec_sz=3,
                local_out_vec_sz=3, y_pad_start_row_idx=24)
CAPACITIES = dict(max_local_nnz=200, max_local_nnz_cols=24, max_local_nnz_rows=24)
RESULT_CONTRACT = dict(status='PASS_NATIVE_KAHAN_HQ_PROTOCOL_SIX_CALLS',
                       entrypoint_calls=6, call_sequence=['s','t','q','s','t','q'], runtime_sessions=1)
LAYOUT_DIR = 'source/benchmarks/spmv-hypersparse/src'
FIXTURE_FILES = ('host/evidence-v1/manifest.json', 'host/evidence-v1/arrays.npz')
SOURCE_ARRAYS_SHA256 = '9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18'
FIXTURE_ARRAYS_SHA256 = '437c7a61f8e975e0d5d4b37f73ac4b47177e73fb2c9ca5751f0460e482e6a4ff'
FIXTURE_MANIFEST_SHA256 = '986a11f4943a023ad6eab6951b898bf2689b62d4e3cb5eac0d2024b4fe352ae4'
INPUT_ARRAY_NAMES = ('input_mat_vals_buf', 'input_mat_rows_buf', 'input_mat_col_loc_buf',
                     'input_mat_col_len_buf', 'input_mat_col_idx_buf', 'input_y_rows_init_buf',
                     'input_local_nnz', 'input_local_nnz_cols', 'input_local_nnz_rows', 'global_rhs_bits')
BOUNDS = dict(compile_seconds=180, runtime_seconds=480, runner_seconds=780,
              transport_seconds=1020, evidence_seconds=90, reap_seconds=5,
              term_seconds=10, kill_seconds=10)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write(name, value, root=None):
    with ((ROOT if root is None else Path(root)) / name).open('x', encoding='utf8') as handle:
        json.dump(value, handle, indent=2, allow_nan=False)


def canonical_name(name):
    require(isinstance(name, str) and name and name != '.', 'Nonempty archive name')
    p = PurePosixPath(name)
    require(not p.is_absolute() and '..' not in p.parts and '\\' not in name
            and ':' not in name and p.as_posix() == name, 'Canonical relative path: ' + name)
    return p


def validate_gate(gate):
    require(gate['remote_namespace'] == REMOTE, 'Exact fresh namespace')
    require(gate['bounds'] == BOUNDS, 'Exact reviewed bounds')
    require(gate['params'] == PARAMS, 'Exact retained native192 parameter context')
    require(gate['result_contract'] == RESULT_CONTRACT, 'Exact reviewed protocol contract')
    require(gate['trace_limit_bytes'] == 16 * 1024 * 1024, 'Exact trace cutoff')
    require(gate['minimum_disk_free_bytes'] == 1024**3, 'Exact disk floor')
    require(gate['minimum_available_memory_bytes'] == 2 * 1024**3, 'Exact RAM floor')
    require(isinstance(gate['deadline_epoch'], (float, int))
            and not isinstance(gate['deadline_epoch'], bool), 'Numeric current deadline')
    require(math.isfinite(gate['deadline_epoch']), 'Finite current deadline')
    require(gate['primitive_only'] is True and gate['retry'] is False, 'Primitive-only single operation')


def verify_package(root):
    root = Path(root)
    manifest = json.loads((root / 'package_manifest.json').read_text(encoding='utf8'))
    require(manifest['primitive_only'] is True, 'No solver in package scope')
    for name, entry in manifest['files'].items():
        canonical_name(name)
        p = root / name
        require(not p.is_symlink() and stat.S_ISREG(p.lstat().st_mode), 'Regular package file: ' + name)
        require(p.stat().st_size == entry['bytes'] and sha(p) == entry['sha256'], 'Package identity: ' + name)
    gate = json.loads((root / 'gate.json').read_text(encoding='utf8'))
    validate_gate(gate)
    require(manifest['deadline_epoch'] == gate['deadline_epoch'], 'Single frozen deadline')
    return manifest, gate


def process_start_ticks(pid):
    text = (Path('/proc') / str(pid) / 'stat').read_text()
    return int(text[text.rfind(')') + 2:].split()[19])


def group_state(pgid):
    live = []
    rss = 0
    for entry in Path('/proc').iterdir():
        if not entry.name.isdecimal():
            continue
        try:
            text = (entry / 'stat').read_text()
            fields = text[text.rfind(')') + 2:].split()
            if int(fields[2]) == pgid:
                rss += max(int(fields[21]), 0) * os.sysconf('SC_PAGE_SIZE')
                if fields[0] != 'Z':
                    live.append(int(entry.name))
        except (FileNotFoundError, ProcessLookupError):
            pass
    return rss, live


def terminate_group(pgid, process=None):
    """Bounded TERM/KILL plus census; never use an unbounded wait/reap."""
    result = dict(pgid=pgid, known_terminated=False, errors=[], signals=[])
    for sig, seconds in ((signal.SIGTERM, 10), (signal.SIGKILL, 10)):
        try:
            os.killpg(pgid, sig)
            result['signals'].append(int(sig))
        except ProcessLookupError:
            pass
        except BaseException as exc:
            result['errors'].append('signal: ' + repr(exc))
        until = time.monotonic() + seconds
        while True:
            try:
                leader_done = process is None or process.poll() is not None
                _, live = group_state(pgid)
                if leader_done and not live:
                    result['known_terminated'] = True
                    return result
            except BaseException as exc:
                result['errors'].append('census: ' + repr(exc))
                break
            remaining = until - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.1, remaining))
    if process is not None:
        try:
            process.wait(timeout=1)
        except BaseException as exc:
            result['errors'].append('bounded_reap: ' + repr(exc))
    return result


def trace_inventory(root):
    root = Path(root)
    paths = sorted(root.rglob('*'))
    entries = []
    for p in paths:
        rel = p.relative_to(root)
        if any('simfab_traces' in part for part in rel.parts) and p.is_file():
            require(not p.is_symlink(), 'No trace symlink')
            entries.append(dict(path=rel.as_posix(), bytes=p.stat().st_size))
    return dict(files=entries, total_bytes=sum(e['bytes'] for e in entries))


def command(label, args, limit, cwd, gate):
    started = time.monotonic()
    record = dict(status='NOT_STARTED', args=[str(a) for a in args], returncode=None,
                  timeout=False, trace_limit_exceeded=False, simlog_limit_exceeded=False,
                  monitor_error=None, termination=None, spawn_error=None,
                  descendants_after_leader_exit=[], known_terminated=False)
    p = None
    try:
        require(time.time() + limit + 45 < gate['deadline_epoch'], 'Command deadline margin')
        with (ROOT / 'logs' / (label + '.stdout')).open('xb') as out, (ROOT / 'logs' / (label + '.stderr')).open('xb') as err:
            p = subprocess.Popen(record['args'], cwd=cwd, env=os.environ.copy(), stdout=out,
                                 stderr=err, start_new_session=True)
            record['status'] = 'STARTED'
            write('logs/' + label + '.owner.json', dict(pid=p.pid, pgid=p.pid,
                  start_ticks=process_start_ticks(p.pid), role=label))
            deadline = time.monotonic() + limit
            while True:
                if label == 'runtime':
                    traces = trace_inventory(ROOT)
                    record['trace_limit_exceeded'] = traces['total_bytes'] > gate['trace_limit_bytes']
                    simlog = ROOT / 'sim.log'
                    record['simlog_limit_exceeded'] = simlog.exists() and simlog.stat().st_size > 1024 * 1024
                if record['trace_limit_exceeded'] or record['simlog_limit_exceeded']:
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    record['timeout'] = True
                    break
                try:
                    p.wait(timeout=min(1, remaining))
                    break
                except subprocess.TimeoutExpired:
                    pass
    except BaseException as exc:
        record['spawn_error' if p is None else 'monitor_error'] = repr(exc)
    finally:
        if p is not None:
            try:
                leader = p.poll()
                _, live = group_state(p.pid)
                if leader is not None and live:
                    record['descendants_after_leader_exit'] = live
                if leader is None or live or record['monitor_error'] is not None:
                    record['termination'] = terminate_group(p.pid, p)
                _, remaining = group_state(p.pid)
                record['returncode'] = p.poll()
                record['known_terminated'] = record['returncode'] is not None and not remaining
            except BaseException as exc:
                record['monitor_error'] = repr(exc)
                record['termination'] = terminate_group(p.pid, p)
                record['returncode'] = p.poll()
                record['known_terminated'] = record['termination']['known_terminated']
        record['wall_seconds'] = time.monotonic() - started
        record['scope'] = 'Orchestration duration, not device performance; sampled trace cutoff may overshoot during shutdown'
        passed = (record['returncode'] == 0 and record['known_terminated']
                  and not any(record[k] for k in ('timeout', 'trace_limit_exceeded',
                         'simlog_limit_exceeded', 'monitor_error', 'spawn_error', 'descendants_after_leader_exit'))
                  and record['termination'] is None)
        record['status'] = 'PASS_COMMAND' if passed else 'FAIL_COMMAND'
        write('logs/' + label + '.status.json', record)
    return passed


def verify_fixture_manifest(fixture):
    require(fixture['schema'] == 'native192-canonical-kahan-input-v1', 'Exact input-only fixture schema')
    require(fixture['status'] == 'PASS_PINNED_INPUT_REPACK', 'Qualified input-only repack')
    require(fixture['source_arrays_sha256'] == SOURCE_ARRAYS_SHA256, 'Pinned original source arrays')
    require(fixture['geometry'] == GEOMETRY, 'Exact resident geometry')
    require(fixture['capacities'] == CAPACITIES, 'Exact resident capacities')
    require(type(fixture['included_array_names']) is list and
            sorted(fixture['included_array_names']) == sorted(INPUT_ARRAY_NAMES), 'Exact ten input-array names')
    require(type(FIXTURE_ARRAYS_SHA256) is str and len(FIXTURE_ARRAYS_SHA256) == 64
            and fixture['arrays_sha256'] == FIXTURE_ARRAYS_SHA256, 'Pinned input-only derivative arrays')


def verify_input_archive(raw):
    require(hashlib.sha256(raw).hexdigest() == FIXTURE_ARRAYS_SHA256, 'Pinned input-only derivative bytes')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        require(sorted(e.filename for e in entries) == sorted(name + '.npy' for name in INPUT_ARRAY_NAMES),
                'Only the ten authorized inputs, without expected/reference arrays')
        require(all(not e.is_dir() and e.file_size <= 1024 * 1024 for e in entries), 'Bounded input archive members')


def verify_fixture(manifest, fixture):
    verify_fixture_manifest(fixture)
    raw = (ROOT / 'host/evidence-v1/arrays.npz').read_bytes()
    verify_input_archive(raw)
    require(hashlib.sha256(raw).hexdigest() == manifest['files']['host/evidence-v1/arrays.npz']['sha256'],
            'Packaged input-only derivative identity')
    require(sha(ROOT / 'host/evidence-v1/manifest.json')
            == manifest['files']['host/evidence-v1/manifest.json']['sha256']
            == FIXTURE_MANIFEST_SHA256, 'Pinned input-only fixture manifest identity')


def verify_driver_result(output):
    for key, value in RESULT_CONTRACT.items():
        require(key in output and type(output[key]) is type(value) and output[key] == value,
                'Exact typed six-call driver result: ' + key)


def request_termination(signum, frame):
    raise RuntimeError('Outer watchdog requested bounded operation termination: ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0,
                  runtime_sessions_requested=0, primitive_only=True,
                  independent_saved_replay_required=True, retry=False)
    try:
        require(ROOT.as_posix() == REMOTE and os.getuid() == 1000, 'Exact root and UID')
        require(socket.gethostname() == 'ip-172-31-47-234', 'Exact VM identity')
        manifest, gate = verify_package(ROOT)
        require(time.time() + BOUNDS['runner_seconds'] < gate['deadline_epoch'], 'Current remote deadline')
        signal.signal(signal.SIGALRM, request_termination)
        signal.alarm(BOUNDS['runner_seconds'] - 25)
        fixture = json.loads((ROOT / 'host/evidence-v1/manifest.json').read_text(encoding='utf8'))
        verify_fixture(manifest, fixture)
        memory = {line.split(':', 1)[0]: int(line.split()[1]) * 1024
                  for line in Path('/proc/meminfo').read_text().splitlines()
                  if line.startswith(('MemTotal:', 'MemAvailable:'))}
        resources = dict(memory_bytes=memory, disk_free_bytes=shutil.disk_usage(ROOT).free,
                         minimum_available_memory_bytes=2 * 1024**3, minimum_disk_free_bytes=1024**3,
                         scope='Fresh launch headroom; not peak-usage proof')
        write('resource-preflight.json', resources)
        require(memory['MemAvailable'] >= 2 * 1024**3, 'Insufficient available VM RAM')
        require(resources['disk_free_bytes'] >= 1024**3, 'Insufficient disk; no cleanup authorized')
        for path in (IMAGE, SDK / 'cs_python'):
            require(stat.S_ISREG(path.lstat().st_mode), 'Regular pinned SDK file')
        sdk_receipt = dict(image_sha256=sha(IMAGE), helper_sha256=sha(SDK / 'cs_python'),
                           image_path=str(IMAGE), helper_path=str(SDK / 'cs_python'), frontend=FRONTEND)
        write('sdk-receipt.json', sdk_receipt)
        require(sdk_receipt['image_sha256'] == IMAGE_SHA256, 'Full pinned SDK image SHA256')
        require(sdk_receipt['helper_sha256'] == HELPER_SHA256, 'Pinned SDK helper SHA256')
        for name in ('build', 'runtime-output', 'logs', 'tmp'):
            require(not (ROOT / name).exists(), 'Fresh output path: ' + name)
        (ROOT / 'logs').mkdir()
        (ROOT / 'tmp').mkdir()
        os.environ.update(TMPDIR=str(ROOT / 'tmp'), APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
                          SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}', PYTHONDONTWRITEBYTECODE='1',
                          OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                          PATH=str(SDK) + os.pathsep + os.environ['PATH'])
        compile_args = [SDK / 'cs_python', '-B', FRONTEND, '--arch=wse3', './layout.csl',
                        '--params=' + ','.join(f'{k}:{v}' for k, v in PARAMS.items()),
                        '--fabric-dims=15,10', '--fabric-offsets=4,1', '-o', ROOT / 'build',
                        '--memcpy', '--channels', '1', '--width-west-buf=0', '--width-east-buf=0']
        result.update(status='FAIL_COMPILE', compile_invocations=1)
        if not command('compile', compile_args, BOUNDS['compile_seconds'],
                       ROOT / LAYOUT_DIR, gate):
            return 2
        result['status'] = 'FAIL_STATIC_MEMORY_GATE'
        memory_result = inspect_build(ROOT / 'build', PARAMS, fabric_width=15, offset_x=4, offset_y=1)
        write('memory.json', memory_result)
        result.update(status='FAIL_RUNTIME', runtime_sessions_requested=1)
        runtime_args = [SDK / 'cs_python', '-B', ROOT / 'simulator_driver.py', '--name', ROOT / 'build',
                        '--fixture', ROOT / 'host/evidence-v1', '--output', ROOT / 'runtime-output']
        if not command('runtime', runtime_args, BOUNDS['runtime_seconds'], ROOT, gate):
            return 2
        result['status'] = 'FAIL_TRACE_SUPPRESSION'
        traces = trace_inventory(ROOT)
        write('trace-state.json', traces)
        require(not traces['files'], 'No simulator trace streams permitted')
        result['status'] = 'FAIL_POSTRUNTIME_ELF_INVENTORY'
        write('postruntime-memory.json', recheck(ROOT / 'build', memory_result, PARAMS))
        result['status'] = 'FAIL_DRIVER_RESULT'
        output = json.loads((ROOT / 'runtime-output/result.json').read_text(encoding='utf8'))
        verify_driver_result(output)
        result['driver_result_contract'] = {key: output[key] for key in RESULT_CONTRACT}
        result['status'] = RESULT_CONTRACT['status']
        return 0
    except BaseException as exc:
        result['error'] = repr(exc)
        return 2
    finally:
        signal.alarm(0)
        if result['runtime_sessions_requested'] and not (ROOT / 'trace-state.json').exists():
            try:
                write('trace-state.json', trace_inventory(ROOT))
            except BaseException as exc:
                result['trace_inventory_error'] = repr(exc)
        write('operation.json', result)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, request_termination)
    raise SystemExit(main())
