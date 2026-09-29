"""Read-only actual-water audit; no SDK import, source rebuild, or remote call.

Invoke only after a completed retrieval exists. All file/archive hashes stream
in bounded chunks, including excluded-file metadata and unexpected large files.
The expected package digest must come from the separately reviewed launch pin.
"""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import re
import struct
import tarfile
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORKSPACE = ROOT.parents[1]
CHUNK = 4 * 1024 * 1024
MANIFEST_SHA = '21e83d5dc6ca68521aa9a426ab374d3a2a24cdca48aba37a109c16a1e0132a2c'
BUNDLE_SHA = '33b104fa435d8c75d1be2eefd0adda7bb722a86aab8e8a5d5139fa990c5c39a9'
SOURCE_SHA = '7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
EXPECTED_SHA = '34af872bcb5afbd8ab34c17aae3e88f7dade025691b08495843f335902cba288'
REFERENCE_SCRIPT_SHA = 'c3ac806bff6cd6e9da8719cec84a5ddc6f042b5423ccff71f2b6ac64c2d144b5'
# The reference computation is authenticated separately by the fixed saved
# expected archive and by its audit record's complete source/bundle identities.
PINNED_FILES = {
    'fixture.json': MANIFEST_SHA,
    'arrays.npz': BUNDLE_SHA,
    'simulator_driver.py': '0cb9b8ccdfc5ed0240a2c34416461d96e934a99d8dfaefa009d58d9f418996a3',
    'remote_runner.py': '39fc613004163a6c69c14b67d5074c357d1ed12959c744bc2dfc6f5463f06482',
    'device/pe_halo.csl': 'fe6d77d21cf323e40aeb0c7df0c8c0bbffa02cf0cf91dc47cf57d86e3d9682a2',
    'device/layout_halo.csl': '4e9ce9ed67eb103fad7013ea09a14eb0d8de80ac117eb770b1c2635f0890d930',
}
FIELDS = ('local_history', 'remote_history', 'combined_history', 'csr_order_history')
H2D_ORDER = ('config', 'epoch', 'owned_bits', 'csr_rowptr', 'csr_value_bits',
             'csr_slot_packed', 'send_peer_packed', 'send_group_ptr', 'send_entry',
             'send_phase_ptr', 'recv_group_owner_packed', 'recv_group_start_packed',
             'recv_phase_batches')
D2H = {'staged_bits': (2208, 'u4'), 'halo_seen': (35, 'u4'),
       'recv_group_seen': (15, 'u4'), 'phase_counters': (80, 'u4'),
       'status': (8, 'u4'), 'error_history': (8, 'u4'), 'spmv_counts': (3, 'u4'),
       **{name: (6, 'f4') for name in FIELDS},
       'config_result': (3, 'f4'), 'final_collective': (3, 'f4')}
REMOTE = '/home/ubuntu/qeq-halo-water-spmv-20260910-v1'
SDK = '/home/ubuntu/software/cerebras/sdk/cs_sdk'
FRONTEND = '/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def streamed_identity(handle):
    h = hashlib.sha256()
    total = 0
    for block in iter(lambda: handle.read(CHUNK), b''):
        h.update(block)
        total += len(block)
    return dict(bytes=total, sha256=h.hexdigest())


def identity(path):
    with Path(path).open('rb') as handle:
        return streamed_identity(handle)


def digest(path):
    return identity(path)['sha256']


def small_json(path):
    require(Path(path).stat().st_size <= 16 * 1024 * 1024, 'Unexpected large JSON')
    with Path(path).open('r', encoding='utf8') as handle:
        return json.load(handle)


def relative_name(name):
    require(isinstance(name, str) and '\\' not in name, 'Non-POSIX path')
    p = PurePosixPath(name)
    require(not p.is_absolute() and '..' not in p.parts and str(p) == name
            and name not in ('', '.'), 'Unsafe/noncanonical path:' + name)
    return p


def local_path(root, name):
    p = root / relative_name(name)
    require(p.resolve().is_relative_to(root.resolve()) and not p.is_symlink(),
            'Path escaped evidence root:' + name)
    require(p.is_file(), 'Required returned file missing:' + name)
    return p


def file_entry(item):
    require(type(item['bytes']) is int and item['bytes'] >= 0, 'Invalid file byte count')
    require(re.fullmatch('[0-9a-f]{64}', item['sha256']) is not None, 'Invalid file hash')
    return dict(bytes=item['bytes'], sha256=item['sha256'])


def verify_archive(path, records, extra):
    """Authenticate archive contents without extracting or loading whole members."""
    with tarfile.open(path, 'r:gz') as archive:
        seen = set()
        for member in archive:
            relative_name(member.name)
            require(member.isfile() and member.name not in seen, 'Archive type/duplicate')
            seen.add(member.name)
            require(member.name in records or member.name in extra, 'Unexpected archive member')
            expected = records.get(member.name, extra.get(member.name))
            require(member.size == expected['bytes'], 'Archive member size:' + member.name)
            with archive.extractfile(member) as handle:
                require(streamed_identity(handle) == expected, 'Archive member hash:' + member.name)
        require(seen == set(records) | set(extra), 'Incomplete archive')


def verify_preserved_inventory(inventory, retrieval):
    """Reproduce the launcher's bounded return policy, without claiming remote reads.

    tmp paths are excluded by the launcher before inventory creation. Excluded
    entries carry remote-reported hashes; this audit cannot verify their bytes.
    """
    require(inventory['no_cleanup'] is True, 'Unexpected cleanup policy')
    returned = set()
    excluded = []
    total = 0
    for name, item in sorted(inventory['files'].items()):
        p = relative_name(name)
        require('tmp' not in p.parts, 'tmp path unexpectedly included in inventory')
        file_entry(item)
        reason = ('trace_preserved_remote' if 'simfab_traces' in p.parts else
                  'file_size_limit' if item['bytes'] > 32 * 1024 * 1024 else
                  'total_size_limit' if total + item['bytes'] > 256 * 1024 * 1024 else None)
        require(type(item['returned']) is bool and item['returned'] == (reason is None)
                and item['exclusion_reason'] == reason, 'Return policy mismatch:' + name)
        if reason is None:
            returned.add(name)
            total += item['bytes']
            require(retrieval[name] == file_entry(item), 'Returned inventory mismatch:' + name)
        else:
            excluded.append(dict(file=name, **item))
            require(name not in retrieval, 'Excluded file unexpectedly returned:' + name)
    require(inventory['returned_bytes'] == total <= 256 * 1024 * 1024,
            'Returned-byte inventory mismatch')
    require(set(retrieval) == returned | {'preserved_inventory.json'},
            'Returned symbol set does not match preserved inventory')
    return total, excluded


def elf_sections(path):
    require(path.stat().st_size < 4 * 1024 * 1024, 'Unexpected large ELF')
    data = path.read_bytes()
    require(len(data) >= 64 and data[:6] == b'\x7fELF\x02\x01', 'ELF64 little-endian format')
    at = struct.unpack_from('<Q', data, 40)[0]
    stride, count, strings_index = struct.unpack_from('<HHH', data, 58)
    require(stride == 64 and 0 < strings_index < count and at + count * stride <= len(data),
            'ELF section table bounds')
    rows = [struct.unpack_from('<IIQQQQIIQQ', data, at + i * stride) for i in range(count)]
    sr = rows[strings_index]
    require(sr[4] + sr[5] <= len(data), 'ELF string table bounds')
    strings = data[sr[4]:sr[4] + sr[5]]
    sections = []
    for row in rows:
        if row[2] & 2 and row[3] < 49152 and row[5] > 0:
            require(row[0] < len(strings) and b'\0' in strings[row[0]:], 'Section name bounds')
            name = strings[row[0]:].split(b'\0', 1)[0].decode()
            require(row[3] + row[5] <= 49152, 'Low-address section exceeds48KiB')
            sections.append(dict(name=name, address=row[3], bytes=row[5]))
    require(any(x['name'] == '.text' for x in sections), 'Missing low-address text section')
    ordered = sorted(sections, key=lambda item: item['address'])
    for a, b in zip(ordered, ordered[1:]):
        require(a['address'] + a['bytes'] <= b['address'], 'Overlapping low-address sections')
    return sections


def check_stage_receipts(path):
    expected = [(name, None) for name in ('constructor_begin', 'constructor_end',
                'load_begin', 'load_end', 'run_begin', 'run_end')]
    expected.extend((stage, name) for name in H2D_ORDER for stage in ('h2d_begin', 'h2d_end'))
    expected.extend((name, None) for name in ('entrypoint_begin', 'entrypoint_end'))
    expected.extend((stage, name) for name in D2H for stage in ('d2h_begin', 'd2h_end'))
    expected.extend((name, None) for name in ('stop_begin', 'stop_end'))
    found = []
    with path.open('r', encoding='utf8') as handle:
        for line in handle:
            require(len(line) <= 1024 * 1024, 'Unexpected long stderr line')
            if not line.lstrip().startswith('{'):
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(record, dict) and 'host_stage' in record:
                require(record.get('scope') == 'orchestration progress only', 'Stage scope')
                found.append((record['host_stage'], record.get('field')))
    require(found == expected, 'Host-stage receipts are incomplete, duplicated or out of order')
    return len(found)


def audit(evidence, expected_package_sha):
    require(re.fullmatch('[0-9a-f]{64}', expected_package_sha) is not None, 'Explicit package SHA required')
    package = ROOT / 'package-v1/package.tar.gz'
    package_identity = small_json(ROOT / 'package-v1/identity.json')
    require(package_identity['sha256'] == expected_package_sha and identity(package) == package_identity,
            'Package identity differs from explicit reviewed pin')
    package_manifest = small_json(ROOT / 'package-v1/manifest.json')
    source_records = package_manifest['files']
    for name, item in source_records.items():
        require(identity(local_path(evidence, name)) == file_entry(item), 'Returned package source:' + name)
    require(small_json(evidence / 'package_manifest.json') == package_manifest,
            'Remote/local package manifest mismatch')
    verify_archive(package, source_records,
                   {'package_manifest.json': identity(evidence / 'package_manifest.json')})
    for name, expected in PINNED_FILES.items():
        require(source_records[name]['sha256'] == expected, 'Reviewed source pin:' + name)

    retrieval = small_json(evidence / 'retrieval_manifest.json')
    for name, item in retrieval.items():
        require(identity(local_path(evidence, name)) == file_entry(item), 'Retrieved file mismatch:' + name)
    actual_files = {p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}
    require(actual_files == set(retrieval) | {'retrieval_manifest.json'}, 'Unexpected/missing local evidence files')
    verify_archive(ROOT / 'launch-v1/returned.tar.gz', retrieval,
                   {'retrieval_manifest.json': identity(evidence / 'retrieval_manifest.json')})
    inventory = small_json(evidence / 'preserved_inventory.json')
    bounded_bytes, excluded = verify_preserved_inventory(inventory, retrieval)
    require(not any('simfab_traces' in relative_name(n).parts for n in inventory['files']),
            'Trace streams existed according to preserved inventory')

    oracle_path = HERE / 'bundle-evidence-v1/independent_expected.npz'
    oracle_audit = small_json(HERE / 'bundle-evidence-v1/result.json')
    require(oracle_audit['status'] == 'PASS_INDEPENDENT_FULL_WATER_BUNDLE'
            and oracle_audit['source_sha256'] == SOURCE_SHA
            and oracle_audit['manifest_sha256'] == MANIFEST_SHA
            and oracle_audit['bundle_sha256'] == BUNDLE_SHA
            and oracle_audit['independent_expected_sha256'] == EXPECTED_SHA
            and digest(oracle_path) == EXPECTED_SHA, 'Independent oracle custody')
    require(digest(HERE / 'audit_bundle.py') == oracle_audit['review_script_sha256'] == REFERENCE_SCRIPT_SHA,
            'Independent source audit script changed')
    source = WORKSPACE / 'water3000_source_qualification_20260909/v1/validation-v1/source_hessian_csr.npz'
    require(digest(source) == SOURCE_SHA, 'Frozen source matrix changed')
    with np.load(oracle_path, allow_pickle=False) as expected, \
         np.load(evidence / 'runtime-output/raw.npz', allow_pickle=False) as actual, \
         np.load(evidence / 'arrays.npz', allow_pickle=False) as bundle:
        require(set(expected.files) == set(actual.files) == set(D2H), 'Actual/oracle output symbols')
        fields = []
        numeric = []
        for name, (extent, kind) in D2H.items():
            a = actual[name]
            target = expected[name]
            require(a.shape == target.shape == (1000, extent)
                    and a.dtype == np.dtype(kind) and target.dtype == np.dtype('u4'),
                    'Actual/independent expected dtype/shape:' + name)
            mismatches = int(np.count_nonzero(a.view(np.uint32) != target))
            require(mismatches == 0, 'Independent actual-bit mismatch:' + name)
            fields.append(dict(field=name, shape=list(a.shape), words=int(a.size), mismatches=0))
            if name in FIELDS:
                ref = bundle['reference64_' + name]
                bound = bundle['bound64_' + name]
                require(ref.shape == bound.shape == (1000, 6) and ref.dtype == bound.dtype == np.dtype('f8')
                        and np.isfinite(ref).all() and np.isfinite(bound).all() and (bound >= 0).all(),
                        'Authenticated FP64 reference schema:' + name)
                error = np.abs(a.astype(np.float64) - ref)
                violations = int(np.count_nonzero(~np.isfinite(a) | (error > bound)))
                require(violations == 0, 'Actual FP64 bound violation:' + name)
                numeric.append(dict(field=name, scalars=int(a.size), bound_violations=0))
        differences = int(np.count_nonzero(actual['combined_history'].view(np.uint32)
                                           != actual['csr_order_history'].view(np.uint32)))
    require(sum(x['words'] for x in fields) == 2387000 and sum(x['scalars'] for x in numeric) == 24000,
            'Actual output word/scalar count')
    require(differences == oracle_audit['split_vs_ordered_differences'] == 4801,
            'Expected arithmetic-order difference count')

    operation = small_json(evidence / 'operation.json')
    require(operation == dict(status='PASS_WATER_PAIRED_SPMV', compile_invocations=1,
                              runtime_sessions_requested=1), 'Operation status/counts')
    expected_args = {
        'compile': [SDK + '/cs_python', '-B', FRONTEND, '--arch=wse3', './layout_halo.csl',
                    '--params=width:40,height:25,K_MAX:1324,H_MAX:1101,SEND_GROUP_MAX:454,SEND_ENTRY_MAX:586,RECV_GROUP_MAX:454',
                    '--fabric-dims=47,27', '--fabric-offsets=4,1', '-o', REMOTE + '/build',
                    '--memcpy', '--channels', '1'],
        'runtime': [SDK + '/cs_python', '-B', REMOTE + '/simulator_driver.py', '--build', REMOTE + '/build',
                    '--fixture', REMOTE + '/fixture.json', '--arrays', REMOTE + '/arrays.npz',
                    '--output', REMOTE + '/runtime-output'],
    }
    statuses = {}
    for label in ('compile', 'runtime'):
        item = small_json(evidence / ('logs/' + label + '.status.json'))
        require(item['args'] == expected_args[label] and item['returncode'] == 0
                and item['timeout'] is False and item['trace_limit_exceeded'] is False,
                'Process status/arguments:' + label)
        for key in ('monitor_error', 'termination_error', 'trace_inventory_error'):
            require(item[key] is None, 'Process monitor/termination error:' + label)
        statuses[label] = {k: item[k] for k in ('returncode', 'timeout', 'trace_limit_exceeded')}
    require(small_json(ROOT / 'launch-v1/status.json')['returncode'] == 0, 'Transport status')
    trace = small_json(evidence / 'trace-state.json')
    require(type(trace['directory_exists']) is bool and trace['files'] == [] and trace['total_bytes'] == 0,
            'Trace suppression result')
    resource = small_json(evidence / 'resource-preflight.json')
    require(resource['minimum_available_memory_bytes'] == 2 * 1024**3
            and resource['minimum_disk_free_bytes'] == 1024**3
            and resource['memory_bytes']['MemAvailable'] >= 2 * 1024**3
            and resource['disk_free_bytes'] >= 1024**3,
            'Same-operation launch-resource preflight')
    result = small_json(evidence / 'runtime-output/result.json')
    require(result['status'] == 'PASS_WATER_PAIRED_SPMV' and result['output_words'] == 2387000
            and all(value is True for value in result['checks'].values()), 'Runner-reported result')
    stage_receipts = check_stage_receipts(evidence / 'logs/runtime.stderr')

    memory = small_json(evidence / 'memory.json')
    require(memory['status'] == 'PASS_1000_ELF_STATIC_SECTIONS'
            and len(memory['records']) == 1000, 'Memory gate count/status')
    elf_files = {p.relative_to(evidence).as_posix() for p in (evidence / 'build/bin').glob('*.elf')}
    require(len(elf_files) == 1000 and elf_files == {x['file'] for x in memory['records']},
            'Missing/duplicate ELF records')
    ends = []
    for item in memory['records']:
        path = local_path(evidence, item['file'])
        require(digest(path) == item['sha256'], 'ELF record digest')
        sections = elf_sections(path)
        end = max(x['address'] + x['bytes'] for x in sections)
        require(sections == item['sections'] and end == item['low_memory_end'], 'ELF section record mismatch')
        ends.append(end)
    return dict(status='PASS_INDEPENDENT_ACTUAL_WATER_RECHECK', package_sha256=expected_package_sha,
                package_source_files_verified=len(source_records), retrieval_files_verified=len(retrieval),
                retrieval_total_bytes=sum(x['bytes'] for x in retrieval.values()),
                bounded_returned_bytes_before_inventory=bounded_bytes,
                excluded_remote_files=excluded,
                exclusion_caveat='Excluded hashes are remote-reported metadata only; tmp is outside inventory.',
                hash_chunk_bytes=CHUNK, independent_expected_sha256=EXPECTED_SHA,
                raw_sha256=digest(evidence / 'runtime-output/raw.npz'),
                retrieval_archive_sha256=digest(ROOT / 'launch-v1/returned.tar.gz'),
                fields=fields, numerical=numeric, arrays=13, output_words=2387000,
                output_bytes=9548000, numerical_scalars=24000,
                split_vs_ordered_word_differences=differences, process_statuses=statuses,
                host_stage_receipts=stage_receipts,
                operation=operation, trace_state=trace, resource_preflight=resource,
                elf_count=len(ends), min_static_end=min(ends), max_static_end=max(ends),
                smallest_static_end_headroom_bytes=49152-max(ends), driver_validate_called=False,
                caveats=['Static low-address ELF sections do not certify stack or full PCG residency.',
                         'One starting-frame FP32 matrix and diagnostic vectors do not validate charges, trajectories or chemistry generality.',
                         'This correctness operation does not measure device performance or establish novelty.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, default=ROOT / 'device-evidence-v1')
    parser.add_argument('--expected-package-sha', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    # Do not create a misleading failed-run record before remote evidence exists.
    require((args.evidence / 'retrieval_manifest.json').is_file(), 'Actual evidence is not available')
    require(args.output.resolve().is_relative_to(HERE.resolve()), 'Output must remain in review namespace')
    args.output.mkdir(parents=True, exist_ok=False)
    record = dict(status='FAIL_INDEPENDENT_ACTUAL_WATER_RECHECK',
                  scope='Offline read-only actual-evidence audit; no SDK, SSH or reference rebuild.')
    try:
        record.update(audit(args.evidence, args.expected_package_sha))
    except Exception as error:
        record['error'] = repr(error)
    record['review_script_sha256'] = digest(Path(__file__))
    with (args.output / 'result.json').open('x', encoding='utf8') as handle:
        json.dump(record, handle, indent=2, allow_nan=False)
    print(json.dumps(record, indent=2))
    return 0 if record['status'].startswith('PASS') else 1


if __name__ == '__main__':
    raise SystemExit(main())
