"""Audit recovered compile/static sections and explicitly failed runtime; no SDK."""
import importlib.util
import json
from pathlib import Path
import struct
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EVIDENCE = ROOT / 'binary-recovery-v1/records'
OUT = HERE / 'compile-recovery-audit-v4'
PACKAGE_SHA = '74b952be7216fd15ba1fc38268120850bd7d401db88985bdeae58cc3de625f70'
COMMON_SHA = 'fa654bc1341e8a982d07e3b39d39534d41be34c6b089c4237b6398e1728e7d37'


def require(value, message):
    if not value:
        raise ValueError(message)


def load_common():
    import hashlib
    path = HERE / 'audit_actual.py'
    require(hashlib.sha256(path.read_bytes()).hexdigest() == COMMON_SHA, 'Preserved helper pin')
    spec = importlib.util.spec_from_file_location('recovery_custody_helpers', path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    return helper


def elf_record(path, relative, helper):
    require(path.stat().st_size < 4 * 1024 * 1024, 'ELF size limit')
    raw = path.read_bytes()
    require(len(raw) >= 64 and raw[:6] == b'\x7fELF\x02\x01', 'ELF64 little endian')
    phoff, shoff = struct.unpack_from('<QQ', raw, 32)
    ehsize, phsize, phcount, shsize, shcount, string_index = struct.unpack_from('<HHHHHH', raw, 52)
    require(ehsize == 64 and phsize == 56 and phcount > 0 and phoff + phsize * phcount <= len(raw), 'Program header bounds')
    require(shsize == 64 and 0 < string_index < shcount and shoff + shsize * shcount <= len(raw), 'Section header bounds')
    sections = [struct.unpack_from('<IIQQQQIIQQ', raw, shoff + i * shsize) for i in range(shcount)]
    string_section = sections[string_index]
    require(string_section[4] + string_section[5] <= len(raw), 'ELF string table bounds')
    strings = raw[string_section[4]:string_section[4] + string_section[5]]
    allocated, high = [], []
    for name_index, kind, flags, address, offset, size, _, _, _, _ in sections:
        require(name_index < len(strings) and b'\0' in strings[name_index:], 'Section name bounds')
        name = strings[name_index:].split(b'\0', 1)[0].decode()
        if kind != 8:
            require(offset + size <= len(raw), 'Section file extent')
        if flags & 2 and size:
            item = {'name': name, 'address': address, 'bytes': size}
            if address < 49152:
                require(address + size <= 49152, 'Allocated low section exceeds 48KiB')
                allocated.append(item)
            else:
                high.append(item)
    ordered = sorted(allocated, key=lambda x: x['address'])
    require(all(a['address'] + a['bytes'] <= b['address'] for a, b in zip(ordered, ordered[1:])), 'Allocated low sections overlap')
    groups = {}
    high_loads = []
    for i in range(phcount):
        kind, flags, offset, vaddr, paddr, filesz, memsz, align = struct.unpack_from('<IIQQQQQQ', raw, phoff + i * phsize)
        require(offset + filesz <= len(raw), 'Program file extent')
        if kind == 1:
            if vaddr < 49152:
                require(filesz <= memsz, 'Low load file/memory extent')
                require(vaddr + memsz <= 49152, 'Low load exceeds 48KiB')
                groups.setdefault(paddr, []).append((vaddr, memsz, offset, filesz, flags))
            else:
                high_loads.append({'address': vaddr, 'memory_bytes': memsz, 'file_bytes': filesz})
    compatible_overlaps = 0
    for loads in groups.values():
        for i, a in enumerate(loads):
            for b in loads[i + 1:]:
                lo, hi = max(a[0], b[0]), min(a[0] + a[1], b[0] + b[1])
                if lo < hi:
                    # A whole-image R/W/X load and a contained executable-text
                    # load can overlap legitimately. Verify identical initialized
                    # bytes, rather than rejecting this standard SDK ELF form.
                    def initialized(segment):
                        payload = raw[segment[2]:segment[2] + segment[3]] + bytes(segment[1] - segment[3])
                        return payload[lo - segment[0]:hi - segment[0]]
                    require(initialized(a) == initialized(b), 'Conflicting overlapping low load initialization')
                    compatible_overlaps += 1
    category = 'generated_configuration_or_initialization' if '/generated/' in relative else 'compute' if relative.startswith('build/bin/') else 'memcpy_or_io_program'
    if category == 'compute':
        require(any(x['name'] == '.text' for x in allocated), 'Program image lacks low text section')
    elif category == 'generated_configuration_or_initialization':
        require(not allocated, 'Unexpected generated allocated sections; review separately')
    else:
        require(bool(allocated), 'IO/support image lacks allocated low sections')
    return {'file': relative, 'category': category, 'sha256': helper.digest(path), 'sections': allocated,
            'excluded_high_allocated_sections': high, 'program_header_count': phcount,
            'low_memory_end': max((x['address'] + x['bytes'] for x in allocated), default=None),
            'maximum_low_load_end': max((x[0] + x[1] for loads in groups.values() for x in loads), default=None),
            'byte_compatible_low_load_overlap_pairs': compatible_overlaps,
            'distinct_low_load_destination_tokens': len(groups), 'high_load_segment_count': len(high_loads),
            'high_load_file_size_exceeds_memory_count': sum(x['file_bytes'] > x['memory_bytes'] for x in high_loads),
            'high_load_virtual_addresses': sorted({x['address'] for x in high_loads})}


def main():
    helper = load_common()
    OUT.mkdir()
    package_identity = helper.identity(ROOT / 'package-v1/package.tar.gz')
    require(package_identity == {'bytes': 8673479, 'sha256': PACKAGE_SHA}, 'Reviewed package identity')
    pm = helper.small_json(ROOT / 'package-v1/manifest.json')
    require(pm == helper.small_json(EVIDENCE / 'package_manifest.json'), 'Package manifest identity')
    helper.verify_archive(ROOT / 'package-v1/package.tar.gz', pm['files'],
                          {'package_manifest.json': helper.identity(EVIDENCE / 'package_manifest.json')})
    for name, value in pm['files'].items():
        require(helper.identity(EVIDENCE / name) == value, 'Packaged source changed: ' + name)
    for name, pin in helper.PINNED_FILES.items():
        require(pm['files'][name]['sha256'] == pin, 'Frozen source pin: ' + name)
    original = helper.small_json(EVIDENCE / 'retrieval_manifest.json')
    require(helper.digest(EVIDENCE / 'retrieval_manifest.json') == '53fd53f0e031a5c913a495166031b90d430dcc749ffce4a0c38370fdce499e10', 'Original retrieval pin')
    require(helper.digest(EVIDENCE / 'preserved_inventory.json') == 'a9ec952296442932f897acba81aa2ae5d66609b4160a84e84e86299bca6a974a', 'Original inventory pin')
    original_bytes, original_omitted = helper.verify_preserved_inventory(helper.small_json(EVIDENCE / 'preserved_inventory.json'), original)
    recovery = helper.small_json(EVIDENCE / 'recovery_manifest.json')
    require(recovery['status'] == 'PASS_READ_ONLY_RECOVERY' and recovery['remote_writes'] is False and recovery['signals_sent'] is False, 'Read-only recovery result')
    require(set(recovery['omitted_manifest_members']) == {'wio_flows_tmpdir.BStGdj/wio_flows.json'}, 'Recovery omission scope')
    records = {name: helper.file_entry(item) for name, item in recovery['files'].items()}
    require(set(records) == (set(original) - set(recovery['omitted_manifest_members'])) | {'retrieval_manifest.json'}, 'Recovery exact subset')
    for name, item in records.items():
        if name != 'retrieval_manifest.json':
            require(item == original[name], 'Recovered identity differs from original manifest')
        require(helper.identity(helper.local_path(EVIDENCE, name)) == item, 'Recovered bytes/hash: ' + name)
        record = recovery['files'][name]
        require(record['stat_before'] == record['stat_after'], 'Remote file stat changed')
    expected_all = dict(records, **{'recovery_manifest.json': helper.identity(EVIDENCE / 'recovery_manifest.json')})
    require({p.relative_to(EVIDENCE).as_posix() for p in EVIDENCE.rglob('*') if p.is_file()} == set(expected_all), 'Unexpected local recovered member')
    with tarfile.open(ROOT / 'binary-recovery-v1/returned.tar', 'r:') as archive:
        seen = set()
        for member in archive:
            helper.relative_name(member.name)
            require(member.isfile() and member.name not in seen and member.name in expected_all, 'Recovery archive type/name')
            seen.add(member.name)
            with archive.extractfile(member) as stream:
                require(helper.streamed_identity(stream) == expected_all[member.name], 'Recovery archive hash')
        require(seen == set(expected_all), 'Recovery archive complete')
    operation = helper.small_json(EVIDENCE / 'operation.json')
    require(operation == {'status': 'FAIL_RUNTIME', 'compile_invocations': 1, 'runtime_sessions_requested': 1}, 'Observed failed-runtime operation')
    compile_status = helper.small_json(EVIDENCE / 'logs/compile.status.json')
    runtime_status = helper.small_json(EVIDENCE / 'logs/runtime.status.json')
    params = {'width': '40', 'height': '25', 'K_MAX': '1324', 'H_MAX': '1101', 'SEND_GROUP_MAX': '454', 'SEND_ENTRY_MAX': '586', 'RECV_GROUP_MAX': '454'}
    require(helper.small_json(EVIDENCE / 'build/out.json')['params'] == params, 'Complete build parameter echo')
    expected_compile = [helper.SDK + '/cs_python', '-B', helper.FRONTEND, '--arch=wse3', './layout_halo.csl',
                        '--params=' + ','.join(k + ':' + v for k, v in params.items()), '--fabric-dims=47,27', '--fabric-offsets=4,1',
                        '-o', helper.REMOTE + '/build', '--memcpy', '--channels', '1']
    require(compile_status['args'] == expected_compile and compile_status['returncode'] == 0 and compile_status['timeout'] is False, 'Compile args and success')
    require(runtime_status['returncode'] == -9 and runtime_status['timeout'] is True and runtime_status['trace_limit_exceeded'] is False, 'Observed runtime timeout')
    for status in [compile_status, runtime_status]:
        require(all(status[x] is None for x in ['monitor_error', 'termination_error', 'trace_inventory_error']), 'Monitor/termination diagnostics')
    require(not any(x.startswith('runtime-output/') for x in original), 'Unexpected original runtime output')
    stages = []
    for line in (EVIDENCE / 'logs/runtime.stderr').read_text().splitlines():
        if line.startswith('{'):
            record = json.loads(line)
            if 'host_stage' in record:
                stages.append((record['host_stage'], record.get('field')))
    expected_stages = [(x, None) for x in ['constructor_begin', 'constructor_end', 'load_begin', 'load_end', 'run_begin', 'run_end']]
    expected_stages += [(stage, field) for field in helper.H2D_ORDER for stage in ['h2d_begin', 'h2d_end']]
    expected_stages += [('entrypoint_begin', None), ('entrypoint_end', None), ('d2h_begin', 'staged_bits')]
    require(stages == expected_stages, 'Exact partial-stage receipt prefix')
    trace = helper.small_json(EVIDENCE / 'trace-state.json')
    require(trace == {'directory_exists': False, 'files': [], 'total_bytes': 0}, 'Zero trace state')
    memory = helper.small_json(EVIDENCE / 'memory.json')
    require(memory['status'] == 'PASS_1000_ELF_STATIC_SECTIONS' and len(memory['records']) == 1000, 'Recorded compute static gate')
    stored = sorted((EVIDENCE / 'build').rglob('*.elf'))
    require(len(stored) == 1017, 'All stored images')
    images = [elf_record(p, p.relative_to(EVIDENCE).as_posix(), helper) for p in stored]
    by_name = {x['file']: x for x in images}
    compute = [x for x in images if x['category'] == 'compute']
    io = [x for x in images if x['category'] == 'memcpy_or_io_program']
    generated = [x for x in images if x['category'] == 'generated_configuration_or_initialization']
    require((len(compute), len(io), len(generated)) == (1000, 14, 3), 'Stored image category counts')
    for recorded in memory['records']:
        actual = by_name[recorded['file']]
        require(all(recorded[k] == actual[k] for k in ['sha256', 'sections', 'low_memory_end']), 'Independent memory record mismatch')
    result = {'status': 'PASS_INDEPENDENT_COMPILE_AND_STATIC_EVIDENCE_AUDIT',
              'scientific_operation_status': 'FAIL_RUNTIME', 'numerical_validation': 'UNAVAILABLE_NO_CAPTURED_DEVICE_OUTPUT',
              'package_identity': package_identity, 'package_source_files': len(pm['files']),
              'recovered_files_verified': len(expected_all), 'original_inventory_bytes_before_manifest': original_bytes,
              'original_return_policy_excluded_metadata_only': original_omitted,
              'recovery_omissions_metadata_only': recovery['omitted_manifest_members'],
              'recovery_archive_identity': helper.identity(ROOT / 'binary-recovery-v1/returned.tar'),
              'compile_status': compile_status, 'runtime_status': runtime_status,
              'host_stage_receipts': len(stages), 'last_observed_host_stage': stages[-1],
              'trace_state': trace, 'compute_images': len(compute), 'io_program_images': len(io), 'generated_images': len(generated),
              'compute_static_end_min': min(x['low_memory_end'] for x in compute),
              'compute_static_end_max': max(x['low_memory_end'] for x in compute),
              'compute_min_static_end_headroom_bytes': 49152 - max(x['low_memory_end'] for x in compute),
              'io_static_end_max': max(x['low_memory_end'] for x in io),
              'images': images,
              'caveats': ['Static section endpoints do not certify stack depth, dynamic liveness, or full PCG residency.',
                          'Three generated images have no SHF_ALLOC sections. default.elf has a full 48KiB initialization PT_LOAD segment; this is not a 48KiB resident application allocation.',
                          'High address configuration loads are recorded separately; their resource semantics were not newly certified.',
                          'MEMCPY_XY_ROUTES.elf has one high-address configuration segment with file size 6 and memory size 2; the generic low-SRAM segment rule is not applied to this architecture-specific routing encoding.',
                          'Original tmp and the explicit ephemeral recovery omission are outside verified recovered bytes.',
                          'The runtime timed out at the first D2H. There is no completed full-water SpMV result, performance comparison, or runtime cause diagnosis.'],
              'audit_script_sha256': helper.digest(Path(__file__))}
    with (OUT / 'result.json').open('x') as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps({k: result[k] for k in ['status', 'scientific_operation_status', 'compute_images', 'io_program_images', 'generated_images', 'compute_static_end_min', 'compute_static_end_max', 'io_static_end_max']}))


if __name__ == '__main__':
    main()
