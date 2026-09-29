"""Read-only independent audit of retrieved no-trace control; never launches SDK."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import struct
import tarfile
import traceback
import numpy as np

HERE = Path(__file__).resolve().parent.parent
OLD = HERE.parent / 'generic_spmv_v1/device-evidence-v1'
NEW = HERE / 'device-evidence-v1'
OUT = HERE / 'review/actual-audit-v1'
PACKAGE = {'bytes': 1886092, 'sha256': '03b6644c4fdf63173d925cbf15ee23ec6e8bb569357e205986e0a472b65efa3c'}

def identity(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))

def require(condition, message):
    if not condition:
        raise ValueError(message)

def archive(path):
    with tarfile.open(path, 'r:gz') as handle:
        result = {}
        for member in handle:
            p = PurePosixPath(member.name)
            require(member.isfile() and not p.is_absolute() and '..' not in p.parts and member.name not in result,
                    'Unsafe or duplicate archive member')
            result[member.name] = handle.extractfile(member).read()
        return result

def main():
    OUT.mkdir()
    result = {'status': 'FAIL', 'scope': 'Independent local audit of preserved retrieved evidence; no SSH, SDK, compiler or simulator call.'}
    try:
        require(identity((HERE / 'package-v1/package.tar.gz').read_bytes()) == PACKAGE, 'Package identity')
        require(read_json(HERE / 'package-v1/identity.json') == PACKAGE, 'Package identity receipt')
        packaged = archive(HERE / 'package-v1/package.tar.gz')
        manifest = read_json(HERE / 'package-v1/manifest.json')
        require(json.loads(packaged['package_manifest.json']) == manifest, 'Embedded package manifest')
        require(set(packaged) == set(manifest['files']) | {'package_manifest.json'}, 'Package file set')
        for name, receipt in manifest['files'].items():
            require(identity(packaged[name]) == receipt, 'Package payload: ' + name)
            require((NEW / name).read_bytes() == packaged[name], 'Retrieved original payload: ' + name)
        result['package'] = dict(PACKAGE, payload_files=len(manifest['files']))

        retrieved = archive(HERE / 'launch-v1/returned.tar.gz')
        retrieval_manifest = read_json(NEW / 'retrieval_manifest.json')
        require(json.loads(retrieved['retrieval_manifest.json']) == retrieval_manifest, 'Retrieval manifest bytes')
        require(set(retrieved) == set(retrieval_manifest) | {'retrieval_manifest.json'}, 'Retrieval member set')
        require({p.relative_to(NEW).as_posix() for p in NEW.rglob('*') if p.is_file()} == set(retrieved), 'Extracted member set')
        for name, data in retrieved.items():
            require((NEW / name).read_bytes() == data, 'Extracted archive bytes: ' + name)
            if name != 'retrieval_manifest.json':
                require(identity(data) == retrieval_manifest[name], 'Retrieval digest: ' + name)
        inventory = read_json(NEW / 'preserved_inventory.json')
        require(inventory['no_cleanup'] is True, 'Inventory preservation flag')
        returned = {n for n, row in inventory['files'].items() if row['returned']}
        require(returned | {'preserved_inventory.json'} == set(retrieval_manifest), 'Inventory returned set')
        for name, row in inventory['files'].items():
            require('simfab_traces' not in PurePosixPath(name).parts, 'Trace inventory entry')
            require(row['returned'] is True and row['exclusion_reason'] is None, 'Unexpected payload exclusion')
            require(identity(retrieved[name]) == {k: row[k] for k in ('bytes', 'sha256')}, 'Inventory digest: ' + name)
        require(inventory['returned_bytes'] == sum(row['bytes'] for row in inventory['files'].values()), 'Inventory returned total')
        require(inventory['returned_bytes'] <= 256 * 1024**2, 'Selected payload budget')
        result['retrieval'] = dict(files=len(retrieved), inventoried_files=len(inventory['files']), excluded_files=0,
                                   returned_payload_bytes=inventory['returned_bytes'],
                                   caveat='Inventory excludes tmp; generated inventory/retrieval metadata is additional to selected payload budget.')

        old_manifest = read_json(OLD / 'retrieval_manifest.json')
        old_names = {p.relative_to(OLD).as_posix() for folder in ('build', 'device') for p in (OLD / folder).rglob('*') if p.is_file()}
        new_names = {p.relative_to(NEW).as_posix() for folder in ('build', 'device') for p in (NEW / folder).rglob('*') if p.is_file()}
        require(new_names == old_names, 'Baseline build/device file set')
        for name in old_names:
            require(identity((OLD / name).read_bytes()) == old_manifest[name], 'Preserved baseline identity: ' + name)
            require((NEW / name).read_bytes() == (OLD / name).read_bytes(), 'Baseline byte mismatch: ' + name)
        require((NEW / 'fixture.json').read_bytes() == (OLD / 'fixture.json').read_bytes(), 'Baseline fixture equality')
        result['unchanged_baseline_files'] = len(old_names)

        before = (OLD / 'simulator_driver.py').read_text(encoding='utf-8')
        after = (NEW / 'simulator_driver.py').read_text(encoding='utf-8')
        require(after == before.replace('runner=SdkRuntime(str(build))', 'runner=SdkRuntime(str(build),suppress_simfab_trace=True)'), 'Exact one-keyword driver difference')
        for path in ('simulator_driver.py', 'remote_runner.py'):
            require((HERE / path).read_bytes() == (NEW / path).read_bytes(), 'Reviewed local source equality: ' + path)
        old_validate = next(n for n in ast.parse(before).body if isinstance(n, ast.FunctionDef) and n.name == 'validate')
        new_validate = next(n for n in ast.parse(after).body if isinstance(n, ast.FunctionDef) and n.name == 'validate')
        require(ast.dump(old_validate) == ast.dump(new_validate), 'Validator AST equality')
        spec = importlib.util.spec_from_file_location('audited_driver', NEW / 'simulator_driver.py')
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        fixture = read_json(NEW / 'fixture.json')
        require(identity((NEW / 'fixture.json').read_bytes())['sha256'] == driver.FIXTURE_SHA, 'Frozen fixture hash')
        with np.load(OLD / 'runtime-output/raw.npz', allow_pickle=False) as handle:
            baseline = {n: handle[n] for n in handle.files}
        with np.load(NEW / 'runtime-output/raw.npz', allow_pickle=False) as handle:
            actual = {n: handle[n] for n in handle.files}
        require(set(actual) == set(baseline) and len(actual) == 13, 'Thirteen output arrays')
        diffs = {}
        for name in sorted(actual):
            a, b = actual[name], baseline[name]
            require(a.shape == b.shape and a.dtype == b.dtype and a.dtype.itemsize == 4, 'Raw type/shape: ' + name)
            diffs[name] = dict(shape=list(a.shape), dtype=str(a.dtype), words=int(a.size),
                               differing_words=int(np.count_nonzero(a.view(np.uint32) != b.view(np.uint32))))
        require(all(x['differing_words'] == 0 for x in diffs.values()), 'Actual bit differences')
        validation = driver.validate(fixture, actual)
        require(validation == read_json(NEW / 'runtime-output/result.json'), 'Recomputed validator result equality')
        require(validation['status'] == 'PASS_GENERIC_PAIRED_SPMV', 'Same bound validator PASS')
        result['raw_comparison'] = diffs
        result['total_raw_words'] = sum(x['words'] for x in diffs.values())
        result['total_bit_differing_words'] = 0
        result['validation'] = validation

        operation = read_json(NEW / 'operation.json')
        require(operation == dict(status='PASS_NOTRACE_GENERIC_PAIRED_SPMV', compile_invocations=0, runtime_sessions_requested=1), 'Operation exact status')
        require(read_json(HERE / 'launch-v1/status.json') == {'returncode': 0}, 'Transport returncode')
        intent = read_json(HERE / 'launch-v1/intent.json')
        require(intent['package_identity'] == PACKAGE and intent['retry'] is False, 'Launch intent')
        require('ConnectionAttempts=1' in intent['command'], 'One connection attempt')
        runtime = read_json(NEW / 'logs/runtime.status.json')
        require(runtime['returncode'] == 0 and runtime['timeout'] is False and runtime['trace_limit_exceeded'] is False, 'Runtime completion')
        require(all(runtime[k] is None for k in ('monitor_error', 'termination_error', 'trace_inventory_error')), 'Runtime monitoring errors')
        require(not any('compile' in n for n in retrieved if n.startswith('logs/')), 'Unexpected compile log')
        trace = read_json(NEW / 'trace-state.json')
        require(trace == {'directory_exists': False, 'files': [], 'total_bytes': 0}, 'Exact empty trace state')
        result['operation'] = operation
        result['trace_state'] = trace

        memory = read_json(NEW / 'memory.json')
        require(memory['status'] == 'PASS_64_ELF_STATIC_SECTIONS' and len(memory['records']) == 64, 'ELF inventory')
        for record in memory['records']:
            data = (NEW / record['file']).read_bytes()
            require(identity(data)['sha256'] == record['sha256'], 'ELF SHA')
            require(data[:6] == b'\x7fELF\x02\x01', 'ELF format')
            header = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
            offset, size, count, names = header[5], header[10], header[11], header[12]
            require(size == 64 and 0 < names < count and offset + size * count <= len(data), 'ELF headers')
            rows = [struct.unpack_from('<IIQQQQIIQQ', data, offset + size * i) for i in range(count)]
            row = rows[names]
            strings = data[row[4]:row[4] + row[5]]
            sections = [dict(name=strings[r[0]:].split(b'\0', 1)[0].decode(), address=r[3], bytes=r[5])
                        for r in rows if r[2] & 2 and r[3] < 49152 and r[5] > 0]
            require(sections == record['sections'], 'Independent ELF section parse')
            ordered = sorted(sections, key=lambda r: r['address'])
            require(all(a['address'] + a['bytes'] <= b['address'] for a, b in zip(ordered, ordered[1:])), 'ELF overlap')
            end = max(r['address'] + r['bytes'] for r in sections)
            require(end == record['low_memory_end'] and end <= 49152, 'Static memory bound')
        ends = [r['low_memory_end'] for r in memory['records']]
        result['static_memory'] = dict(elfs=64, min_end_bytes=min(ends), max_end_bytes=max(ends),
                                      caveat='Static low-address sections only, no stack or larger-case fit guarantee.')
        result['status'] = 'PASS_INDEPENDENT_ACTUAL_NOTRACE_AUDIT'
    except BaseException as exc:
        result['error'] = repr(exc)
        result['traceback'] = traceback.format_exc()
    with (OUT / 'result.json').open('x', encoding='utf-8') as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['status'].startswith('PASS_') else 2

if __name__ == '__main__':
    raise SystemExit(main())
