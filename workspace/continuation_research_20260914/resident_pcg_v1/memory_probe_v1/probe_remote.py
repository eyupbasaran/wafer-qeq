"""Bounded paired diagnostic compilation with read-only live ET_REL snapshots.

NEVER RUN THE STUB GRID. These artifacts do not qualify full-grid fit, runtime
placement, numerical correctness, or final compiler-object identity.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import stat
import struct
import threading
import time

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND = '/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=1380,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)
BOUNDS = dict(compile_seconds=240, runner_seconds=660, outer_seconds=720, transport_seconds=900)
COLLECTOR = dict(poll_seconds=0.02, max_files=64, max_file_bytes=8*1024**2, max_total_bytes=64*1024**2)
SELECTED = [0, 41, 519, 999]
INITIALIZER_SHA = 'fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
HELPER_PINS = {
    'process_support.py': 'f94f8faf1f12eed38b87b6f596a7e760d8e20007ae61084feabb8efed5d03fc2',
    'elf_initializers.py': '6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4',
    'elf_gate.py': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    with Path(path).open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def cstring(table, offset):
    need(0 <= offset < len(table), 'String offset')
    end = table.find(b'\0', offset)
    need(end >= 0, 'Terminated string')
    return table[offset:end].decode('utf8')


def parse_elf(data, expected_type=None):
    """Closed ELF64 LE tables; no file offsets are dereferenced before bounds."""
    need(len(data) >= 64 and data[:7] == b'\x7fELF\x02\x01\x01', 'ELF64 little endian version 1')
    h = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
    etype, machine, version, entry, poff, soff, flags, ehsize, psize, pcount, ssize, scount, names = h
    need(expected_type is None or etype == expected_type, 'Expected ELF type')
    need(version == 1 and ehsize == 64 and ssize == 64, 'ELF header shape')
    need(0 < scount <= 8192 and 64 <= soff and soff + 64*scount <= len(data), 'Complete section table')
    need(pcount == 0 or (psize == 56 and 64 <= poff and poff + 56*pcount <= len(data)), 'Program table bounds')
    if etype == 1:
        need(pcount == 0, 'ET_REL has no program headers')
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, soff+64*i) for i in range(scount)]
    for s in sections:
        need(s[8] == 0 or s[8] & (s[8]-1) == 0, 'Section alignment')
        if s[1] != 8:
            need(s[4] <= len(data) and s[5] <= len(data)-s[4], 'Complete file-backed section')
    need(0 < names < scount and sections[names][1] == 3, 'Section-name table')
    ns = sections[names]
    name_bytes = data[ns[4]:ns[4]+ns[5]]
    for s in sections:
        cstring(name_bytes, s[0])
    for i in range(pcount):
        p = struct.unpack_from('<IIQQQQQQ', data, poff+56*i)
        need(p[2] <= len(data) and p[5] <= len(data)-p[2], 'Program data bounds')
    symbols = []
    for s in sections:
        if s[1] in (4, 9):
            size = 24 if s[1] == 4 else 16
            need(s[9] == size and s[5] % size == 0 and 0 < s[6] < scount
                 and sections[s[6]][1] in (2, 11) and 0 < s[7] < scount, 'Relocation table bounds/links')
        if s[1] not in (2, 11):
            continue
        need(s[9] == 24 and s[5] % 24 == 0 and 0 < s[6] < scount
             and sections[s[6]][1] == 3, 'Symbol table shape/link')
        st = sections[s[6]]
        strings = data[st[4]:st[4]+st[5]]
        for off in range(s[4], s[4]+s[5], 24):
            ni, info, other, si, address, size = struct.unpack_from('<IBBHQQ', data, off)
            need(si < scount or si >= 0xff00, 'Symbol section index')
            symbols.append(dict(name=cstring(strings, ni), type=info & 15,
                                section=si, address=address, bytes=size))
    return dict(type=etype, machine=machine, sections=sections, symbols=symbols,
                allocated_section_bytes=sum(s[5] for s in sections if s[2] & 2),
                executable_section_bytes=sum(s[5] for s in sections if s[2] & 4))


def file_identity(s):
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


class ObjectCollector:
    """Read compiler-owned .o files; write exclusive hash-addressed copies only."""
    def __init__(self, watch, output, limits=None, selector=None):
        self.watch = Path(watch).resolve(strict=True)
        self.output = Path(output)
        self.output.mkdir(parents=True, exist_ok=False)
        self.limits = dict(COLLECTOR if limits is None else limits)
        self.selector = selector
        self.selection_counts = {}
        self.stop_event = threading.Event()
        self.thread = None
        self.records = []
        self.hashes = set()
        self.total_bytes = 0
        self.write_attempts = 0
        self.reserved_bytes = 0
        self.rejected = {}
        self.errors = []
        self.capacity_exhausted = False
        self.scan_limit_hit = False

    def reject(self, reason):
        if reason not in self.rejected and len(self.rejected) >= 64:
            reason = 'other_rejections_after_64_distinct_reasons'
        self.rejected[reason] = self.rejected.get(reason, 0) + 1

    def snapshot(self, path):
        if self.capacity_exhausted:
            return
        path = Path(path)
        try:
            relative = path.relative_to(self.watch)
            need(path.suffix == '.o' and '..' not in relative.parts, 'Candidate suffix/path')
            current = self.watch
            for part in relative.parts[:-1]:
                current = current / part
                need(stat.S_ISDIR(current.lstat().st_mode) and not current.is_symlink(), 'No symlink parent')
            before = path.lstat()
            need(stat.S_ISREG(before.st_mode) and not path.is_symlink(), 'Regular non-symlink object')
            need(64 <= before.st_size <= self.limits['max_file_bytes'], 'Object byte bound')
            fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0))
            with os.fdopen(fd, 'rb') as f:
                need(file_identity(os.fstat(f.fileno())) == file_identity(before), 'Same opened file')
                first = f.read(self.limits['max_file_bytes']+1)
                middle = os.fstat(f.fileno())
                f.seek(0)
                second = f.read(self.limits['max_file_bytes']+1)
                after = os.fstat(f.fileno())
            need(file_identity(before) == file_identity(middle) == file_identity(after)
                 == file_identity(path.lstat()), 'Stable metadata across two reads')
            need(path.resolve(strict=True).is_relative_to(self.watch), 'Object remains in watch namespace')
            need(len(first) == before.st_size and digest(first) == digest(second), 'Stable complete bytes')
            parsed = parse_elf(first, expected_type=1)
            selection = dict(status='UNFILTERED_TEST_COLLECTOR',selected=True)
            if self.selector is not None:
                selection = self.selector(first,parsed)
                key = selection['status']
                self.selection_counts[key] = self.selection_counts.get(key,0)+1
                if not selection['selected']:
                    return
            sha = digest(first)
            if sha in self.hashes:
                return
            if self.write_attempts >= self.limits['max_files'] or self.reserved_bytes+len(first) > self.limits['max_total_bytes']:
                self.capacity_exhausted = True
                return
            target = self.output / (sha + '.o')
            self.write_attempts += 1
            self.reserved_bytes += len(first)
            try:
                with target.open('xb') as f:
                    f.write(first)
                need(digest(target.read_bytes()) == sha, 'Saved snapshot rehash')
            except BaseException as exc:
                self.errors.append('Snapshot preservation failure: '+repr(exc))
                self.capacity_exhausted = True
                return
            self.hashes.add(sha)
            self.total_bytes += len(first)
            self.records.append(dict(source_path=relative.as_posix(), captured_file=target.name,
                bytes=len(first), sha256=sha, source_size=before.st_size,
                source_mtime_ns=before.st_mtime_ns, source_ctime_ns=before.st_ctime_ns,
                source_device=before.st_dev, source_inode=before.st_ino,
                captured_at_epoch=time.time(), two_read_hash_agreement=True,
                metadata_stable=True, complete_elf64_le_et_rel=True,
                selection=selection,
                section_count=len(parsed['sections']), symbol_count=len(parsed['symbols']),
                allocated_section_bytes=parsed['allocated_section_bytes'],
                executable_section_bytes=parsed['executable_section_bytes']))
        except (FileNotFoundError, PermissionError, ValueError, OSError, UnicodeError, struct.error) as exc:
            self.reject(type(exc).__name__ + ': ' + str(exc)[:150])

    def scan(self):
        entries = 0
        for directory, dirs, files in os.walk(self.watch, followlinks=False):
            dirs[:] = [d for d in dirs if not (Path(directory)/d).is_symlink()]
            for name in files:
                entries += 1
                if entries > 8192:
                    self.scan_limit_hit = True
                    return
                if name.endswith('.o'):
                    self.snapshot(Path(directory)/name)
                if self.stop_event.is_set() or self.capacity_exhausted:
                    return

    def run(self):
        try:
            while not self.stop_event.is_set():
                self.scan()
                self.stop_event.wait(self.limits['poll_seconds'])
        except BaseException as exc:
            self.errors.append(repr(exc))

    def start(self):
        need(self.thread is None, 'Collector starts once')
        self.thread = threading.Thread(target=self.run, name='object-snapshot', daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=5)
        joined = self.thread is None or not self.thread.is_alive()
        summary = dict(status='STOPPED' if joined else 'FAILED_TO_JOIN', limits=self.limits,
            files=list(self.records), unique_files=len(self.records), total_bytes=self.total_bytes,
            write_attempts=self.write_attempts, reserved_bytes=self.reserved_bytes,
            selection_counts=dict(self.selection_counts), selected_payload_filter_enabled=self.selector is not None,
            rejected=dict(self.rejected), errors=list(self.errors), capacity_exhausted=self.capacity_exhausted,
            scan_limit_hit=self.scan_limit_hit, thread_joined=joined,
            compiler_files_modified=False, final_compiler_object_identity_proven=False,
            limitation='Polling may miss short-lived objects; complete stable bytes are snapshots, not compiler finality.')
        write_json(self.output/'capture-manifest.json', summary)
        return summary


def selected_elf_gate(build, initializer, helper):
    by_payload = helper.verify_manifest(initializer)
    images, stubs, seen = [], [], set()
    paths = sorted((Path(build)/'bin').glob('*.elf'))
    need(paths and len(paths) <= 1000, 'Bounded nonempty compute image inventory')
    for path in paths:
        need(not path.is_symlink() and path.is_file(), 'Regular stored image')
        raw = path.read_bytes()
        parsed = parse_elf(raw, expected_type=2)
        matrices = {helper.canonical_matrix_symbol(s['name']):s for s in parsed['symbols']
                    if helper.canonical_matrix_symbol(s['name']) is not None}
        complete = set(matrices) == set(helper.MATRIX) and all(
            matrices[n]['bytes'] == count*(4 if dtype == 'f4' else 2)
            for n,(count,dtype) in helper.MATRIX.items())
        if complete:
            actual = helper.initialized_objects(raw)
            tile = by_payload.get(actual['payload_sha256'])
            need(tile is not None and tile['owner'] in SELECTED and tile['owner'] not in seen,
                 'Exactly selected distinct full matrix payload')
            for name,obj in actual['objects'].items():
                need(obj['sha256'] == tile['arrays'][name]['sha256'] and obj['bytes'] == tile['arrays'][name]['bytes'],
                     'Exact selected native array payload')
            seen.add(tile['owner'])
            images.append(dict(file=path.name, owner=tile['owner'], sha256=digest(raw),
                               payload_sha256=actual['payload_sha256'], objects=actual['objects']))
        else:
            stub_symbols = [s for s in parsed['symbols'] if re.search(r'(?:^|\$\$)stub_value_[0-9]+$', s['name'])]
            need(stub_symbols and all(s['type'] == 1 and s['bytes'] in (2,4) for s in stub_symbols),
                 'Explicit one-word stub backings required for nonmatrix image')
            need(all(s['bytes'] == (4 if helper.MATRIX[n][1] == 'f4' else 2) for n,s in matrices.items()),
                 'No partial or unexpected large matrix payload in stub')
            stubs.append(dict(file=path.name, sha256=digest(raw), stub_value_symbols=len(stub_symbols)))
    need(seen == set(SELECTED), 'All four selected full matrix payloads found')
    return dict(status='PASS_FOUR_SELECTED_MATRIX_PAYLOADS_ONLY', selected_owners=sorted(seen),
                images=images, stub_images=stubs, stored_images=len(paths), full_grid_fit_proven=False,
                runtime_placement_verified=False, ownership_attribution='Exact nine-array payload digest')


def classify_object(raw, parsed, by_payload, helper):
    """Exact section-relative native matrix data; relocations/finality unclaimed."""
    values = {}
    stub = any(re.search(r'(?:^|\$\$)stub_value_[0-9]+$',s['name']) for s in parsed['symbols'])
    malformed = False
    for symbol in parsed['symbols']:
        name = helper.canonical_matrix_symbol(symbol['name'])
        if name is None:
            continue
        if name in values:
            malformed = True
            continue
        values[name] = None
        si, off, size = symbol['section'], symbol['address'], symbol['bytes']
        count, dtype = helper.MATRIX[name]
        expected = count*(4 if dtype == 'f4' else 2)
        if symbol['type'] != 1 or not 0 < si < len(parsed['sections']) or size != expected:
            malformed = True
            continue
        sec = parsed['sections'][si]
        if sec[1] != 1 or sec[2] & 3 != 3 or off+size > sec[5]:
            malformed = True
            continue
        values[name] = raw[sec[4]+off:sec[4]+off+size]
    if stub:
        return dict(status='SKIP_EXPLICIT_STUB',selected=False)
    if malformed:
        return dict(status='SKIP_MALFORMED_MATRIX_SYMBOLS',selected=False)
    if set(values) != set(helper.MATRIX):
        return dict(status='SKIP_NO_COMPLETE_MATRIX',selected=False)
    payload = digest(b''.join(values[n] for n in helper.MATRIX))
    tile = by_payload.get(payload)
    if tile is None:
        return dict(status='SKIP_UNKNOWN_MATRIX_PAYLOAD',selected=False,payload_sha256=payload)
    if tile['owner'] not in SELECTED:
        return dict(status='SKIP_UNSELECTED_MATRIX_OWNER',selected=False,owner=tile['owner'])
    need(all(digest(values[n]) == tile['arrays'][n]['sha256'] for n in helper.MATRIX), 'Each object native array exact')
    return dict(status='MATCH_SELECTED_EXACT_NINE_ARRAY_PAYLOAD',selected=True,owner=tile['owner'],payload_sha256=payload)


def object_coverage(output, capture, initializer, helper):
    by_payload = helper.verify_manifest(initializer)
    owners, classified, unclassified = set(), [], []
    for record in capture['files']:
        raw = (Path(output)/record['captured_file']).read_bytes()
        need(len(raw) == record['bytes'] and digest(raw) == record['sha256'], 'Preserved object snapshot unchanged')
        actual = classify_object(raw,parse_elf(raw,expected_type=1),by_payload,helper)
        if actual['selected']:
            owners.add(actual['owner'])
            classified.append(dict(file=record['captured_file'],owner=actual['owner'],payload_sha256=actual['payload_sha256']))
        else:
            unclassified.append(dict(file=record['captured_file'],classification=actual))
    return dict(selected_owners_observed=sorted(owners), missing_selected_owners=sorted(set(SELECTED)-owners),
                complete_selected_payload_coverage=owners == set(SELECTED), classified=classified,
                unclassified_files=unclassified, final_object_identity_proven=False)


def verify_source(package, case, spec, support):
    rel = spec['selection_manifest']
    need(rel == case+'/selection.json', 'Canonical selection manifest path')
    need(support.sha(ROOT/rel) == spec['selection_sha256'], 'Pinned selection manifest')
    selection = json.loads((ROOT/rel).read_text())
    s = selection['selection']
    need(selection['status'] == 'PASS_LOCAL_SELECTED_TILE_SOURCE_TRANSFORMATION'
         and s['selected_owners'] == SELECTED and s['original_assignments'] == s['retained_assignments'] == 1000
         and s['removed_assignments'] == 0 and s['full_kernel_assignments'] == 4 and s['stub_assignments'] == 996
         and s['selected_owner_blocks_identical'] and s['global_context_identical']
         and s['unselected_parameter_blocks_identical_after_kernel_literal_restore'], 'Exact selected-layout transformation')
    packaged = {n[len(case+'/source/'):]:v for n,v in package['files'].items() if n.startswith(case+'/source/')}
    need(selection['output_files'] == packaged, 'Closed selected source inventory')
    need(selection['changed_files'] == ['layout.csl'] and selection['added_files'] == ['stub.csl'], 'Selection edit scope')
    need(all(not (ROOT/case/'source'/n).stat().st_mode & 0o222 for n in packaged), 'Read-only package source files')
    return selection


def baseline_footprint_gate(build, selected, expected, memory_helper):
    need(set(expected) == {str(i) for i in SELECTED}, 'Four pinned baseline footprints')
    records = []
    for image in selected['images']:
        owner = str(image['owner'])
        pin = expected[owner]
        path = Path(build)/'bin'/image['file']
        memory = memory_helper.inspect_elf(path.read_bytes(), image['file'])
        current = dict(matrix_payload_sha256=image['payload_sha256'],static_end=memory['low_memory_end'],
                       sections=memory['allocated_low_sections'])
        need(current == pin, 'Selected baseline static footprint unchanged: owner '+owner)
        records.append(dict(owner=int(owner),**current))
    return dict(status='PASS_FOUR_BASELINE_ALLOCATED_FOOTPRINTS_UNCHANGED',images=records,
                compiled_code_bytes_identity_proven=False, full_grid_fit_proven=False)


def interrupt(signum, frame):
    raise RuntimeError('Bounded paired memory-probe interrupt '+str(signum))


def main():
    import process_support as support
    import elf_initializers as helper
    import elf_gate as memory_helper
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0, compile_labels=[], cases={},
                  runtime_sessions_requested=0, scientific_entrypoints=0, automatic_retry=False,
                  full_grid_fit_proven=False, numerical_correctness_proven=False, cleanup=False,
                  stub_grid_never_run=True)
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        need(os.getuid() == 1000, 'Ubuntu UID')
        need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == 'i-05427334d0e0bf830', 'Authorized VM')
        m = json.loads((ROOT/'package-manifest.json').read_text())
        need(m['schema'] == 'resident-pcg-paired-memory-probe-v1' and m['remote_namespace'] == str(ROOT)
             and m['bounds'] == BOUNDS and m['collector'] == COLLECTOR and m['params'] == PARAMS
             and m['selected_owners'] == SELECTED and m['compile_invocations_max'] == 2
             and m['runtime_sessions'] == 0 and m['scientific_entrypoints'] == 0
             and m['representation'] == 'symmetric-seed0-permutation', 'Bounded fixed paired probe')
        need(time.time()+BOUNDS['runner_seconds'] < m['deadline_epoch'], 'Runner deadline margin')
        actual = set()
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(), 'No package links')
            if p.is_file(): actual.add(p.relative_to(ROOT).as_posix())
        need(actual == set(m['files']) | {'package-manifest.json'}, 'Closed package inventory')
        for name, pin in m['files'].items():
            rel = PurePosixPath(name)
            need(not rel.is_absolute() and '..' not in rel.parts and '\\' not in name, 'Safe package path')
            need((ROOT/name).stat().st_size == pin['bytes'] and support.sha(ROOT/name) == pin['sha256'], 'Pinned package '+name)
        for name, sha in HELPER_PINS.items(): need(support.sha(ROOT/name) == sha, 'Unchanged helper '+name)
        need(m['initializer_manifest_sha256'] == support.sha(ROOT/'initializer-manifest.json') == INITIALIZER_SHA, 'Initializer pin')
        initializer = json.loads((ROOT/'initializer-manifest.json').read_text())
        by_payload = helper.verify_manifest(initializer)
        need(set(m['baseline_footprints']) == {str(i) for i in SELECTED}, 'Baseline footprint manifest owners')
        need(set(m['cases']) == {'baseline','pilot'}, 'Exactly paired cases')
        for case in ('baseline','pilot'): verify_source(m, case, m['cases'][case], support)
        need(support.sha(IMAGE) == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a', 'SDK image pin')
        need(support.sha(SDK/'cs_python') == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6', 'SDK helper pin')
        memory = {line.split(':')[0]:int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()
                  if line.startswith(('MemAvailable:','MemTotal:'))}
        resources = dict(memory=memory, disk_free_bytes=shutil.disk_usage(ROOT).free)
        support.write('resources.json', resources)
        need(memory['MemAvailable'] >= 4*1024**3 and resources['disk_free_bytes'] >= 3*1024**3, 'Resource headroom')
        for name in ('logs','tmp','objects'): (ROOT/name).mkdir(exist_ok=False)
        os.environ.update(APPTAINER_BINDPATH=f'{ROOT}:{ROOT}', SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',
                          PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                          PATH=str(SDK)+os.pathsep+os.environ['PATH'])
        for case in ('baseline','pilot'):
            tmp = ROOT/'tmp'/case
            tmp.mkdir(exist_ok=False)
            os.environ['TMPDIR'] = str(tmp)
            collector = ObjectCollector(tmp,ROOT/'objects'/case,
                selector=lambda raw,parsed:classify_object(raw,parsed,by_payload,helper))
            state = dict(compile_requested=True, compile_passed=False, returncode=None, known_terminated=False)
            result['cases'][case] = state
            result['compile_labels'].append(case)
            result['compile_invocations'] += 1
            result['status'] = 'FAIL_'+case.upper()+'_COMPILE_DIAGNOSTIC'
            args = [SDK/'cs_python','-B',FRONTEND,'--arch=wse3','./layout.csl',
                    '--params='+','.join(f'{k}:{v}' for k,v in PARAMS.items()),
                    '--fabric-dims=47,27','--fabric-offsets=4,1','-o',ROOT/case/'build',
                    '--memcpy','--channels','1','--width-west-buf=0','--width-east-buf=0',
                    '--verbose','--max-parallelism=2']
            collector.start()
            try:
                state['compile_passed'] = support.command(case,args,240,ROOT/case/'source',dict(deadline_epoch=m['deadline_epoch']))
            finally:
                state['collector'] = collector.stop()
            status = json.loads((ROOT/'logs'/(case+'.status.json')).read_text())
            state.update(returncode=status['returncode'],known_terminated=status['known_terminated'])
            need(state['collector']['thread_joined'] and state['known_terminated'], 'Compiler/collector known stopped')
            state['object_coverage'] = object_coverage(ROOT/'objects'/case,state['collector'],initializer,helper)
            support.write(case+'/object-coverage.json',state['object_coverage'])
            if state['compile_passed']:
                memory_helper.check_params(json.loads((ROOT/case/'build/out.json').read_text())['params'],PARAMS)
                state['selected_matrix_gate'] = selected_elf_gate(ROOT/case/'build',initializer,helper)
                support.write(case+'/selected-matrix.json',state['selected_matrix_gate'])
                if case == 'baseline':
                    state['baseline_footprint_gate'] = baseline_footprint_gate(ROOT/case/'build',
                        state['selected_matrix_gate'],m['baseline_footprints'],memory_helper)
                    support.write(case+'/baseline-footprints.json',state['baseline_footprint_gate'])
            elif case == 'baseline':
                return 2
            # Recheck every packaged byte before allowing the second compiler.
            for name,pin in m['files'].items():
                need(support.sha(ROOT/name) == pin['sha256'], 'Packaged source/helper bytes unchanged '+name)
        complete = all(c['object_coverage']['complete_selected_payload_coverage']
                       and not c['collector']['errors'] and not c['collector']['capacity_exhausted']
                       and not c['collector']['scan_limit_hit'] for c in result['cases'].values())
        result.update(status='PASS_PAIRED_OBJECT_SNAPSHOTS_ONLY' if complete else 'PARTIAL_PAIRED_DIAGNOSTIC_CAPTURE',
                      selected_object_payload_coverage_complete=complete,
                      compiler_object_finality_proven=False,
                      pilot_compile_passed=result['cases']['pilot']['compile_passed'])
        return 0
    except BaseException as exc:
        result['error'] = repr(exc)
        return 2
    finally:
        signal.alarm(0)
        support.write('operation.json',result)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM,interrupt)
    raise SystemExit(main())
