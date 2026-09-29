"""Independent matched R1/R3 raw-SpMV arithmetic recheck; stdlib and NumPy only.

No campaign driver, primary analyzer, SDK or chemistry solver is imported.
This checks artifact hashes, bitwise parent parity and raw timing arithmetic;
it does not independently repeat chemistry or ELF/resource qualification.
Output is one exclusive JSON file, outside preserved package/evidence trees.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import statistics
import tarfile

import numpy as np


PACKAGE_PIN = '25a6f1243c8ebb24f7117e800635fc749b9f88e53c5a77f63fd5d5504d02b271'
ARCHIVE_PIN = '6fcd8720a23dd1bf7c725404abc08b527bf6327323854ba621031f1e2ae4d445'
MODULUS = 2 ** 48
RUNS = ('0-r1-off', '1-r3-off', '2-r3-on', '3-r1-on',
        '4-r1-on', '5-r3-on', '6-r3-off', '7-r1-off')
PARENTS = {'r1': [832521, 832521], 'r3': [988488, 988488]}
TIMES = {'time_words', 'time_ref', 'gather_time_words', 'gather_trace_words'}
SCIENCE = {'x', 'residual', 'z', 'p', 'ap', 'fresh_residual', 'q', 'row_ids',
           'diagnostics', 'metrics', 'stats', 'status_words', 'path_audit', 'active_trace',
           'gathered_p', 'p_trace', 'ap_trace', 'diag', 'row_length', 'columns', 'values', 'rhs'}
CALL_KINDS = ('initial', 'p', 'refresh', 'final')
PARENT_RAW_PINS = {
    'r1': '842993c726094a128ce164f3e6d08ecf154ab88af06a3a7a0aa80894c879d47c',
    'r3': '602c1b75d0e6c7258c32284c42407232c7d1f1ca5f8b36eead370ec515eec30b',
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    hasher = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''):
            hasher.update(data)
    return hasher.hexdigest()


def document(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            check(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique)


def relative(name):
    check(isinstance(name, str) and bool(name), 'Empty or non-string member path')
    path = PurePosixPath(name)
    check(not path.is_absolute() and path.as_posix() == name
          and '..' not in path.parts and '\\' not in name and ':' not in name,
          'Unsafe member path: ' + name)
    return path


def inventory_tree(root, manifest_name):
    """Authenticate all regular files against one manifest, without extraction."""
    check(root.is_dir() and not root.is_symlink(), 'Unsafe input root')
    manifest_path = root / manifest_name
    check(manifest_path.is_file() and not manifest_path.is_symlink(), 'Missing/linked manifest')
    record, entries = document(manifest_path), {}
    for item in record['files']:
        name = item['path']
        path = relative(name)
        check(name not in entries and name != manifest_name, 'Duplicate/self manifest entry')
        file = root.joinpath(*path.parts)
        check(not any(root.joinpath(*path.parts[:i]).is_symlink() for i in range(1, len(path.parts) + 1)),
              'Linked manifest member: ' + name)
        check(file.is_file() and type(item['bytes']) is int and file.stat().st_size == item['bytes'],
              'Size/type mismatch: ' + name)
        check(digest(file) == item['sha256'], 'Hash mismatch: ' + name)
        entries[name] = {'bytes': item['bytes'], 'sha256': item['sha256']}
    observed = set()
    for path in root.rglob('*'):
        check(not path.is_symlink(), 'Symlink in preserved tree')
        if path.is_file():
            observed.add(path.relative_to(root).as_posix())
        else:
            check(path.is_dir(), 'Nonregular preserved-tree member')
    check(observed == set(entries) | {manifest_name}, 'Manifest/disk file set differs')
    entries[manifest_name] = {'bytes': manifest_path.stat().st_size, 'sha256': digest(manifest_path)}
    return record, entries


def archive_matches(archive, entries):
    check(archive.is_file() and not archive.is_symlink(), 'Missing/linked archive')
    seen = set()
    with tarfile.open(archive, 'r:gz') as tar:
        for member in tar:
            relative(member.name)
            check(member.isfile() and member.name in entries and member.name not in seen,
                  'Unexpected, duplicate or nonregular archive member')
            expected = entries[member.name]
            check(member.size == expected['bytes'], 'Archive member size differs')
            stream = tar.extractfile(member)
            hasher, size = hashlib.sha256(), 0
            for data in iter(lambda: stream.read(1024 * 1024), b''):
                size += len(data)
                hasher.update(data)
            check(size == expected['bytes'] and hasher.hexdigest() == expected['sha256'],
                  'Archive member bytes differ: ' + member.name)
            seen.add(member.name)
    check(seen == set(entries), 'Archive members incomplete')
    return digest(archive)


def array_file(path):
    with np.load(path, allow_pickle=False) as archive:
        check(len(archive.files) == len(set(archive.files)), 'Duplicate NPZ field')
        return {name: archive[name].copy() for name in archive.files}


def same_bits(first, second, label):
    check(first.dtype == second.dtype and first.shape == second.shape
          and first.tobytes(order='C') == second.tobytes(order='C'), 'Bitwise mismatch: ' + label)


def science_parity(raw, parent):
    check(set(raw) == TIMES | SCIENCE and set(parent) == TIMES | SCIENCE, 'Core ABI must contain 26 fields')
    check(len(SCIENCE) == 22, 'Internal science census changed')
    for name in sorted(SCIENCE):
        same_bits(raw[name], parent[name], name)


def shape(raw, name, dtype, expected):
    value = raw[name]
    check(isinstance(value, np.ndarray) and value.dtype == np.dtype(dtype) and value.shape == expected,
          'Wrong dtype/shape: ' + name)
    return value


def u48(words):
    return sum(int(word) * 65536 ** index for index, word in enumerate(words))


def delta(words, reference):
    result = (u48(words) - reference) % MODULUS
    check(result < MODULUS // 2, 'Timestamp outside the corrected-reference half-wrap window')
    return result


def census():
    """Independent successful-call construction; no generator/schema import."""
    calls = [('initial', 0)]
    for update in range(1, 47):
        calls.append(('p', update))
        if update % 8 == 0 or update in (45, 46):
            calls.append(('refresh', update))
    calls.append(('final', 46))
    check(len(calls) == 55 and [sum(kind == k for kind, _ in calls) for k in CALL_KINDS]
          == [1, 46, 7, 1], 'Internal SpMV call census differs')
    return calls


def clocks(raw, rows):
    check(type(rows) is int and rows in (1, 3), 'Only R1/R3 are supported')
    width, height = (15, 7) if rows == 1 else (7, 5)
    npe = width * height
    whole = shape(raw, 'time_words', 'uint16', (npe, 6))
    refs = shape(raw, 'time_ref', 'uint16', (npe, 3))
    gather = shape(raw, 'gather_trace_words', 'uint16', (npe, 128, 6))
    alias = shape(raw, 'gather_time_words', 'uint16', (npe, 6))
    stats = shape(raw, 'stats', 'uint32', (npe, 8))
    audit = shape(raw, 'path_audit', 'uint32', (npe, 5))
    check(np.all(stats == [46, 45, 46, 0, 0, 0, 6, 7]), 'Frozen 46-update stats differ')
    check(np.all(audit == [0, 46, 46, 0, 0]), 'P-gather audit census differs')
    check(not np.any(gather[:, 46:]), 'Unused P-gather slots are not zero')
    same_bits(alias, gather[:, 45], 'last P-gather alias')
    references, starts, ends, gs, ge = [], [], [], [], []
    for rank in range(npe):
        x, y = rank % width, rank // width
        ref = (u48(refs[rank]) - ((width - 1 - x) + (height - 1 - y))) % MODULUS
        start, end = delta(whole[rank, :3], ref), delta(whole[rank, 3:], ref)
        check(0 < end - start < 2 ** 31, 'Nonpositive or oversized local whole interval')
        lefts = [delta(event[:3], ref) for event in gather[rank, :46]]
        rights = [delta(event[3:], ref) for event in gather[rank, :46]]
        check(all(start <= left < right <= end for left, right in zip(lefts, rights)),
              'P-gather interval outside whole solve or nonpositive')
        check(all(rights[i] <= lefts[i + 1] for i in range(45)), 'P-gather order differs')
        references.append(ref)
        starts.append(start)
        ends.append(end)
        gs.append(lefts)
        ge.append(rights)
    origin = min(starts)
    envelope = max(ends) - origin
    check(0 < envelope < 2 ** 31, 'Whole envelope outside supported window')
    normalized = {'whole_cycles': envelope,
        'whole_start': [start - origin for start in starts],
        'whole_end': [end - origin for end in ends],
        'local_whole': [end - start for start, end in zip(starts, ends)],
        'gather_start': [[left - origin for left in pe] for pe in gs],
        'gather_end': [[right - origin for right in pe] for pe in ge],
        'gather_durations': [[right - left for left, right in zip(a, b)] for a, b in zip(gs, ge)],
        'gather_event_envelopes': [max(pe[event] for pe in ge) - min(pe[event] for pe in gs)
                                   for event in range(46)]}
    return normalized, references, origin


def statistics_record(values):
    return {'min': min(values), 'max': max(values), 'sum': sum(values), 'count': len(values),
            'median': float(statistics.median(values)), 'mean': sum(values) / len(values)}


def calculate(raw, profile, rows, enabled):
    check(type(rows) is int and rows in (1, 3), 'Only R1/R3 are supported')
    check(type(enabled) is bool, 'Enabled flag must be boolean')
    check(set(profile) == {'spmv_trace_words', 'spmv_profile_meta'}, 'Profile ABI differs')
    width, height = (15, 7) if rows == 1 else (7, 5)
    npe = width * height
    trace = shape(profile, 'spmv_trace_words', 'uint16', (npe, 55, 6))
    meta = shape(profile, 'spmv_profile_meta', 'uint32', (npe, 4))
    check(np.all(meta == ([1, 1, 55, 0] if enabled else [1, 0, 0, 0])), 'Profile metadata differs')
    timing, references, origin = clocks(raw, rows)
    pe = [{'rank': rank, 'x': rank % width, 'y': rank // width,
           'whole_local_cycles': timing['local_whole'][rank],
           'start_skew_cycles': timing['whole_start'][rank],
           'completion_lag_cycles': timing['whole_cycles'] - timing['whole_end'][rank]}
          for rank in range(npe)]
    output = {'rows_per_pe': rows, 'enabled': enabled, 'timing': timing, 'per_pe': pe,
              'gather_totals': [sum(row) for row in timing['gather_durations']]}
    if not enabled:
        check(not np.any(trace), 'OFF profile trace is not zero')
        output.update(call_sequence=None, intervals=None, spmv_summary=None, by_call_kind=None,
                      latest_rank=None, latest_ties=None)
        return output
    calls = census()
    starts, ends, all_durations = [], [], []
    for rank in range(npe):
        begin, finish = timing['whole_start'][rank], timing['whole_end'][rank]
        previous, p_ends = begin, {}
        lefts, rights, durations = [], [], []
        for index, (kind, update) in enumerate(calls):
            left = delta(trace[rank, index, :3], references[rank]) - origin
            right = delta(trace[rank, index, 3:], references[rank]) - origin
            check(previous <= left < right <= finish,
                  'SpMV interval nonpositive, unordered or outside the whole solve')
            # Direct interval disjointness is checked in addition to call-order boundaries.
            check(all(right <= gs or left >= ge for gs, ge in
                      zip(timing['gather_start'][rank], timing['gather_end'][rank])),
                  'SpMV interval overlaps an existing P gather')
            if kind == 'initial':
                check(right <= timing['gather_start'][rank][0], 'Initial SpMV crosses the first P gather')
            elif kind == 'p':
                check(left >= timing['gather_end'][rank][update - 1],
                      'P SpMV precedes its matching P gather')
                if update < 46:
                    check(right <= timing['gather_start'][rank][update],
                          'P SpMV crosses the next P gather')
                p_ends[update] = right
            elif kind == 'refresh':
                check(left >= p_ends[update], 'Refresh precedes its P SpMV')
                if update < 46:
                    check(right <= timing['gather_start'][rank][update],
                          'Refresh crosses the next P gather')
            else:
                check(left >= timing['gather_end'][rank][45] and left >= p_ends[46],
                      'Final SpMV precedes the final P gather or P SpMV')
            lefts.append(left)
            rights.append(right)
            durations.append(right - left)
            previous = right
        total, local = sum(durations), timing['local_whole'][rank]
        check(0 < total < local and total + output['gather_totals'][rank] <= local,
              'SpMV/P-gather accounting exceeds PE-local whole duration')
        other = local - total
        check(total + other == local, 'SpMV/remainder additive identity differs')
        pe[rank].update(spmv_sum_cycles=total, spmv_mean_per_call_cycles=total / 55,
                        spmv_min_call_cycles=min(durations), spmv_max_call_cycles=max(durations),
                        spmv_percent_of_local_whole=float(Fraction(100 * total, local)),
                        all_other_local_cycles=other)
        starts.append(lefts)
        ends.append(rights)
        all_durations.append(durations)
    totals = [row['spmv_sum_cycles'] for row in pe]
    percentages = [row['spmv_percent_of_local_whole'] for row in pe]
    by_kind = []
    for kind in CALL_KINDS:
        indices = [i for i, call in enumerate(calls) if call[0] == kind]
        values = [sum(row[i] for i in indices) for row in all_durations]
        by_kind.append({'kind': kind, 'calls_per_pe': len(indices),
                        'summed_cycles_per_pe': statistics_record(values)})
    check(sum(row['summed_cycles_per_pe']['sum'] for row in by_kind) == sum(totals),
          'Call-kind totals do not equal all SpMV PE-cycles')
    latest = timing['whole_end'].index(timing['whole_cycles'])
    check(pe[latest]['whole_local_cycles'] + pe[latest]['start_skew_cycles'] == timing['whole_cycles'],
          'Latest finish and start skew do not reconstruct whole envelope')
    output.update(
        call_sequence=[{'index': i, 'kind': kind, 'p_update': update}
                       for i, (kind, update) in enumerate(calls)],
        intervals={'start_common_origin_cycles': starts, 'end_common_origin_cycles': ends,
                   'duration_cycles': all_durations},
        spmv_summary={'summed_cycles_per_pe': statistics_record(totals),
                      'mean_call_cycles_per_pe': statistics_record([value / 55 for value in totals]),
                      'percent_of_local_whole_distribution': statistics_record(percentages),
                      'mean_local_percent': float(sum(Fraction(100 * total, local)
                          for total, local in zip(totals, timing['local_whole'])) / npe),
                      'percent_of_summed_pe_duration': float(Fraction(100 * sum(totals), sum(timing['local_whole']))),
                      'all_other_local_cycles_per_pe': statistics_record([row['all_other_local_cycles'] for row in pe])},
        by_call_kind=by_kind, latest_rank=latest,
        latest_ties=[rank for rank, end in enumerate(timing['whole_end']) if end == timing['whole_cycles']])
    return output


def equal_numbers(observed, expected, label):
    """Exact integer equality; only presentation floats permit rounding tolerance."""
    if isinstance(expected, dict):
        check(isinstance(observed, dict), label + ': expected mapping')
        for key, value in expected.items():
            check(key in observed, label + ': missing ' + key)
            equal_numbers(observed[key], value, label + '/' + key)
    elif isinstance(expected, list):
        check(isinstance(observed, list) and len(observed) == len(expected), label + ': list shape differs')
        for index, value in enumerate(expected):
            equal_numbers(observed[index], value, label + '/' + str(index))
    elif type(expected) is float:
        check(type(observed) in (float, int) and math.isfinite(observed)
              and math.isclose(observed, expected, rel_tol=1e-12, abs_tol=1e-10), label + ': float differs')
    else:
        check(type(observed) is type(expected) and observed == expected, label + ': exact value differs')


def compare_primary(recheck, timing_report, profile_report):
    t = recheck['timing']
    equal_numbers(timing_report, {'status': 'validated', 'whole_cycles': t['whole_cycles'], 'gather_count': 46,
        'gather_event_envelope_cycles': t['gather_event_envelopes'],
        'gather_envelope_sum_cycles': sum(t['gather_event_envelopes']),
        'whole_start_common_origin_cycles': t['whole_start'], 'whole_end_common_origin_cycles': t['whole_end'],
        'per_pe_gather_duration_cycles': t['gather_durations'], 'hardware_claim': False}, 'primary timing')
    enabled, rows = recheck['enabled'], recheck['rows_per_pe']
    width, height = (15, 7) if rows == 1 else (7, 5)
    equal_numbers(profile_report, {'schema': 'qeq-multirow-spmv-raw-profile-validation-v2', 'status': 'validated',
        'enabled': enabled, 'whole_cycles': t['whole_cycles'], 'call_count': 55 if enabled else 0,
        'layout': {'nrows': 105, 'rows_per_pe': rows, 'width': width, 'height': height, 'npe': width * height},
        'timing': {'whole_start_common_origin_cycles': t['whole_start'],
                   'whole_end_common_origin_cycles': t['whole_end'],
                   'gather_start_common_origin_cycles': t['gather_start'],
                   'gather_end_common_origin_cycles': t['gather_end']},
        'per_pe': recheck['per_pe'], 'call_sequence': recheck['call_sequence'],
        'spmv_intervals': recheck['intervals'], 'spmv_summary': recheck['spmv_summary'],
        'by_call_kind': recheck['by_call_kind']}, 'primary profile')
    latest = recheck['latest_rank']
    expected = None if not enabled else {**recheck['per_pe'][latest], 'ties': recheck['latest_ties']}
    equal_numbers(profile_report['latest_finishing_pe'], expected, 'latest-finishing PE')


def within_percent(candidate, baseline, limit):
    check(all(type(value) is int for value in (candidate, baseline, limit))
          and candidate > 0 and baseline > 0 and limit >= 0, 'Invalid percentage operands')
    return abs(candidate - baseline) * 100 <= limit * baseline


def within_shift(off1, off3, on1, on3):
    check(all(type(value) is int and value > 0 for value in (off1, off3, on1, on3)),
          'Invalid cross-geometry timing operands')
    return 100 * abs(on3 * off1 - off3 * on1) <= 2 * on1 * off1


def comparison(cycles):
    check(set(cycles) == {'r1-off', 'r3-off', 'r1-on', 'r3-on'}
          and all(type(value) is int and value > 0 for value in cycles.values()), 'Invalid cycle comparison')
    gates, overhead = {}, {}
    for geometry in ('r1', 'r3'):
        original = PARENTS[geometry][0]
        off, on = cycles[geometry + '-off'], cycles[geometry + '-on']
        overhead[geometry] = {}
        for name, candidate, baseline in (('off_vs_original', off, original), ('on_vs_off', on, off),
                                          ('on_vs_original', on, original)):
            overhead[geometry][name] = {'baseline_cycles': baseline, 'candidate_cycles': candidate,
                'delta_cycles': candidate - baseline, 'percent': float(Fraction(100 * (candidate - baseline), baseline))}
        gates[geometry + '_off_vs_original_within_1_percent'] = within_percent(off, original, 1)
        gates[geometry + '_on_vs_off_within_5_percent'] = within_percent(on, off, 5)
    off_ratio = Fraction(cycles['r3-off'], cycles['r1-off'])
    on_ratio = Fraction(cycles['r3-on'], cycles['r1-on'])
    shift = 100 * abs(on_ratio - off_ratio)
    gates['cross_geometry_slowdown_shift_within_2_percentage_points'] = within_shift(cycles['r1-off'], cycles['r3-off'], cycles['r1-on'], cycles['r3-on'])
    return {'overhead': overhead, 'attribution_gates': gates, 'all_attribution_gates_pass': all(gates.values()),
        'assessment': 'share-with-caveats' if all(gates.values()) else 'diagnostic-limited',
        'cross_geometry': {'off_r3_extra_cycles_percent_vs_r1': float(100 * (off_ratio - 1)),
            'on_r3_extra_cycles_percent_vs_r1': float(100 * (on_ratio - 1)),
            'absolute_slowdown_shift_percentage_points': float(shift),
            'absolute_shift_exact_numerator': 100 * abs(cycles['r3-on'] * cycles['r1-off']
                                                       - cycles['r3-off'] * cycles['r1-on']),
            'absolute_shift_exact_denominator': cycles['r1-on'] * cycles['r1-off']}}


def recheck(package, evidence, analysis_path):
    check(all(isinstance(pin, str) and len(pin) == 64
              and all(char in '0123456789abcdef' for char in pin) and pin != '0' * 64
              for pin in (PACKAGE_PIN, ARCHIVE_PIN)), 'Frozen package pins are not assigned; full mode is blocked')
    check(digest(package / 'package_manifest.json') == PACKAGE_PIN, 'Frozen package manifest pin differs')
    package_archive = package.with_suffix('.tar.gz')
    check(digest(package_archive) == ARCHIVE_PIN, 'Frozen package archive pin differs')
    manifest, package_entries = inventory_tree(package, 'package_manifest.json')
    archive_matches(package_archive, package_entries)
    check(manifest['schema'] == 'qeq-multirow-spmv-profile-package-v1' and manifest['runs'] == list(RUNS),
          'Frozen package schema/run schedule differs')
    retrieved, evidence_entries = inventory_tree(evidence, 'retrieval_manifest.json')
    retrieval_archive = archive_matches(evidence.with_suffix('.tar.gz'), evidence_entries)
    check(retrieved['root'] == manifest['remote_root'], 'Retrieval remote namespace differs')
    check(digest(evidence / 'package_manifest.json') == PACKAGE_PIN, 'Retrieved package manifest differs')
    for name, expected in package_entries.items():
        if not name.startswith(('parent_qualification/', 'parent_evidence/', 'parent_analysis/')):
            check(evidence_entries.get(name) == expected, 'Retrieved frozen source differs: ' + name)
    for forbidden in ('failure.json',):
        check(not (evidence / forbidden).exists(), 'Campaign failure is present')
    primary_hash = digest(analysis_path)
    primary = document(analysis_path)
    check(primary['schema'] == 'qeq-multirow-raw-spmv-local-revalidation-v2'
          and primary['status'] == 'eight-captures-validated', 'Primary analysis is not a complete success')
    equal_numbers(primary['package'], {'package_manifest_sha256': PACKAGE_PIN}, 'primary package')
    equal_numbers(primary['retrieval'], {'archive_sha256': retrieval_archive,
        'retrieval_manifest_sha256': digest(evidence / 'retrieval_manifest.json'),
        'files_verified': len(evidence_entries) - 1}, 'primary retrieval')
    check(primary['parent_cycles'] == PARENTS and set(primary['runs']) == set(RUNS), 'Primary baseline/run set differs')
    completed = document(evidence / 'completed.json')
    check(completed['status'] == 'four-builds-eight-spmv-profile-captures-complete'
          and completed['physical_endpoint'] is None and completed['automatic_retry'] is False,
          'Completion status or scope differs')
    check([row['name'] for row in completed['runs']] == list(RUNS), 'Completion schedule differs')

    # No NPZ arrays are read before the complete package/retrieval checks above.
    parents, parent_records = {}, {}
    for geometry, names in (('r1', ('0-r1', '3-r1')), ('r3', ('1-r3', '2-r3'))):
        rows = int(geometry[1:])
        totals = []
        for name in names:
            folder = package / 'parent_evidence/captures/full' / name
            check(digest(folder / 'raw.npz') == PARENT_RAW_PINS[geometry], 'Canonical parent raw pin differs')
            record, raw = document(folder / 'result.json'), array_file(folder / 'raw.npz')
            check(record['raw_sha256'] == digest(folder / 'raw.npz'), 'Parent raw/result hash binding differs')
            timing, _, _ = clocks(raw, rows)
            check(timing['whole_cycles'] == record['timing_validation']['whole_cycles'], 'Parent whole cycles differ')
            totals.append(timing['whole_cycles'])
            if geometry in parents:
                science_parity(raw, parents[geometry])
            else:
                parents[geometry] = raw
            parent_records[name] = {'raw_sha256': digest(folder / 'raw.npz'), 'whole_cycles': timing['whole_cycles']}
        check(totals == PARENTS[geometry], 'Historical cycle anchors differ')
    reports, raws, modes, file_hashes = {}, {}, {}, {}
    for ledger in completed['runs']:
        name = ledger['name']
        _, geometry, mode = name.split('-')
        arm, rows = geometry + '-' + mode, int(geometry[1:])
        folder = evidence / 'captures' / name
        record = document(folder / 'result.json')
        check(record['status'] == 'validated' and record['schema'] == 'qeq-multirow-spmv-profile-capture-v1'
              and record['arm'] == arm == ledger['arm'] and record['profile'] == mode
              and record['stage'] == 'solve' and record['solve_path'] == 'control'
              and record['physical_endpoint'] is None and record['automatic_retry'] is False
              and record['package_manifest_sha256'] == PACKAGE_PIN
              and record['layout'] == {'nrows': 105, 'rows_per_pe': rows,
                  'width': 15 if rows == 1 else 7, 'height': 7 if rows == 1 else 5}
              and record['solver_settings'] == {'max_iterations': 128, 'rtol': 5e-6, 'atol': 1e-7,
                  'total_charge': 0.0, 'diagnostic_one_update': False, 'entrypoint': 'solve_control'},
              'Capture identity/scope differs: ' + name)
        for key, filename in (('raw_sha256', 'raw.npz'), ('profile_sha256', 'profile.npz'),
                               ('input_echo_sha256', 'input_echo.npz'), ('postload_sha256', 'postload.json')):
            actual = digest(folder / filename)
            check(record[key] == actual, 'Capture file binding differs: ' + name + '/' + filename)
            if key in ledger:
                check(ledger[key] == actual, 'Completion file binding differs')
        result_hash = digest(folder / 'result.json')
        check(ledger['result_sha256'] == result_hash, 'Completion result hash differs')
        equal_numbers(primary['runs'][name], {'result_sha256': result_hash, 'raw_sha256': record['raw_sha256'],
                                             'profile_sha256': record['profile_sha256']}, 'primary capture hashes')
        raw, prof = array_file(folder / 'raw.npz'), array_file(folder / 'profile.npz')
        science_parity(raw, parents[geometry])
        report = calculate(raw, prof, rows, mode == 'on')
        compare_primary(report, record['timing_validation'], record['profile_validation'])
        compare_primary(report, primary['runs'][name]['timing'], primary['runs'][name]['profile'])
        reports[name], raws[name], modes[name] = report, raw, prof['spmv_profile_meta']
        file_hashes[name] = {'raw_sha256': record['raw_sha256'], 'profile_sha256': record['profile_sha256'],
                             'result_sha256': result_hash}
    cycles, repeats = {}, {}
    for arm in ('r1-off', 'r3-off', 'r3-on', 'r1-on'):
        first, second = [name for name in RUNS if name.endswith('-' + arm)]
        science_parity(raws[first], raws[second])
        same_bits(modes[first], modes[second], 'repeated SpMV metadata')
        check(reports[first] == reports[second], 'Normalized raw timing/profile repeat differs: ' + arm)
        cycles[arm] = reports[first]['timing']['whole_cycles']
        repeats[arm] = [first, second]
    independent_comparison = comparison(cycles)
    equal_numbers(primary['comparison'], independent_comparison, 'primary comparison')
    check(primary['assessment'] == independent_comparison['assessment'], 'Primary assessment differs')
    # Inputs are immutable during this local audit; recheck manifests and report
    # at the end so concurrent edits do not silently change what was compared.
    check(digest(package / 'package_manifest.json') == PACKAGE_PIN
          and digest(analysis_path) == primary_hash, 'Input identity changed during audit')
    return {'schema': 'qeq-multirow-raw-spmv-independent-recheck-v2', 'status': 'passed',
        'checker_sha256': digest(Path(__file__)), 'analysis_sha256': primary_hash,
        'primary_analysis_sha256': primary_hash,
        'package_manifest_sha256': PACKAGE_PIN, 'package_archive_sha256': ARCHIVE_PIN,
        'retrieval_manifest_sha256': digest(evidence / 'retrieval_manifest.json'),
        'retrieval_archive_sha256': retrieval_archive, 'parent_captures': parent_records,
        'capture_hashes': file_hashes, 'all_22_science_fields_bitwise_equal_to_same_geometry_parent': True,
        'normalized_repeats': repeats, 'whole_cycles': {name: reports[name]['timing']['whole_cycles'] for name in RUNS},
        'comparison': independent_comparison,
        'on_spmv_profiles': {name: {'spmv_summary': report['spmv_summary'],
            'by_call_kind': report['by_call_kind'], 'per_pe': report['per_pe'],
            'per_pe_p_gather_cycles': report['gather_totals'],
            'latest_rank': report['latest_rank'], 'latest_ties': report['latest_ties']}
            for name, report in reports.items() if report['enabled']},
        'checks': {'package_and_retrieval_trees_and_archives_verified_before_arrays': True,
                   '55_positive_ordered_whole_contained_spmv_intervals': True,
                   '46_p_gathers_ordered_and_spmv_call_boundaries_checked': True,
                   'spmv_and_p_gather_intervals_disjoint': True,
                   'spmv_and_other_local_time_additive': True, 'by_call_kind_totals_reconcile': True,
                   'reported_numbers_recomputed_from_raw_arrays': True, 'independent_chemistry_rerun': False,
                   'independent_elf_or_resource_validation': False, 'sdk_or_solver_imported': False},
        'caveats': ['Scientific correctness and ELF/resource qualification are supplied by the separate primary validation.',
            'Bitwise same-geometry parent parity is independently rechecked here; it does not add a chemistry oracle.',
            'SpMV means the instrumented local loop, excluding vector communication. Other time is mixed work/waiting.',
            'PE-local shares and summed PE-cycles are not whole-envelope fractions or a causal critical path.',
            'Exact raw integer checks are separate from rounding tolerance for derived presentation floats.',
            'Two repeats test determinism; no performance distribution or pure-network time is inferred.']}



def self_test():
    """Synthetic fixtures entirely in memory; no files or device evidence."""
    def words(value):
        return [value % 65536, (value // 65536) % 65536, (value // 65536 ** 2) % 65536]
    def fixture(rows, enabled, origin):
        width, height = (15, 7) if rows == 1 else (7, 5)
        npe = width * height
        raw = {'time_words': np.zeros((npe, 6), np.uint16), 'time_ref': np.zeros((npe, 3), np.uint16),
               'gather_trace_words': np.zeros((npe, 128, 6), np.uint16),
               'gather_time_words': np.zeros((npe, 6), np.uint16),
               'stats': np.tile(np.array([46, 45, 46, 0, 0, 0, 6, 7], np.uint32), (npe, 1)),
               'path_audit': np.tile(np.array([0, 46, 46, 0, 0], np.uint32), (npe, 1))}
        prof = {'spmv_trace_words': np.zeros((npe, 55, 6), np.uint16),
                'spmv_profile_meta': np.tile(np.array([1, int(enabled), 55 if enabled else 0, 0], np.uint32), (npe, 1))}
        for rank in range(npe):
            start = origin + 100 + rank % width
            raw['time_ref'][rank] = words(origin + width + height - 2 - rank % width - rank // width)
            raw['time_words'][rank] = words(start) + words(start + 2000)
            cursor = start + 5
            for index, (kind, update) in enumerate(census()):
                if kind == 'p':
                    raw['gather_trace_words'][rank, update - 1] = words(cursor) + words(cursor + 5)
                    cursor += 6
                if enabled:
                    prof['spmv_trace_words'][rank, index] = words(cursor) + words(cursor + 4)
                cursor += 9
            raw['gather_time_words'][rank] = raw['gather_trace_words'][rank, 45]
        return raw, prof
    tests = 0
    for rows in (1, 3):
        for enabled in (False, True):
            raw, prof = fixture(rows, enabled, 1000)
            expected = calculate(raw, prof, rows, enabled)
            for origin in ((1 << 32) - 120, MODULUS - 120, 999999):
                wrapped_raw, wrapped_prof = fixture(rows, enabled, origin)
                check(calculate(wrapped_raw, wrapped_prof, rows, enabled) == expected, 'Self-test wrap normalization')
                tests += 1
            check(expected['timing']['whole_cycles'] == 2000 + ((15 if rows == 1 else 7) - 1), 'Self-test whole')
            if enabled:
                check(expected['spmv_summary']['summed_cycles_per_pe']['mean'] == 220
                      and expected['spmv_summary']['mean_local_percent'] == 11.0
                      and expected['spmv_summary']['percent_of_summed_pe_duration'] == 11.0,
                      'Self-test SpMV fractions must use local durations')
                check([row['summed_cycles_per_pe']['mean'] for row in expected['by_call_kind']]
                      == [4.0, 184.0, 28.0, 4.0], 'Self-test call-kind sums')
                mutations = ('nonpositive', 'outside', 'p_before_gather', 'initial_crosses', 'wrong_shape', 'wrong_dtype')
                for mutation in mutations:
                    bad_raw, bad_prof = fixture(rows, True, 1000)
                    if mutation == 'nonpositive':
                        bad_prof['spmv_trace_words'][0, 1, 3:] = bad_prof['spmv_trace_words'][0, 1, :3]
                    elif mutation == 'outside':
                        bad_prof['spmv_trace_words'][0, -1, 3:] = words(u48(bad_raw['time_words'][0, 3:]) + 1)
                    elif mutation == 'p_before_gather':
                        left = u48(bad_raw['gather_trace_words'][0, 0, :3]) - 4
                        bad_prof['spmv_trace_words'][0, 1] = words(left) + words(left + 2)
                    elif mutation == 'initial_crosses':
                        bad_prof['spmv_trace_words'][0, 0, 3:] = words(u48(bad_raw['gather_trace_words'][0, 0, :3]) + 1)
                    elif mutation == 'wrong_shape':
                        bad_prof['spmv_trace_words'] = bad_prof['spmv_trace_words'][:, :54]
                    else:
                        bad_prof['spmv_trace_words'] = bad_prof['spmv_trace_words'].astype(np.uint32)
                    try:
                        calculate(bad_raw, bad_prof, rows, True)
                    except ValueError:
                        tests += 1
                    else:
                        raise ValueError('Self-test mutation accepted: ' + mutation)
            for mutation in ('meta', 'trace', 'gather', 'alias', 'stats'):
                bad_raw, bad_prof = fixture(rows, enabled, 1000)
                if mutation == 'meta':
                    bad_prof['spmv_profile_meta'][0, 3] = 1
                elif mutation == 'trace':
                    bad_prof['spmv_trace_words'][0, 4] = bad_prof['spmv_trace_words'][0, 3]
                    if not enabled:
                        bad_prof['spmv_trace_words'][0, 4, 0] = 1
                elif mutation == 'gather':
                    bad_raw['gather_trace_words'][0, 1] = bad_raw['gather_trace_words'][0, 0]
                elif mutation == 'stats':
                    bad_raw['stats'][0, 0] = 45
                else:
                    bad_raw['gather_time_words'][0, 0] += 1
                try:
                    calculate(bad_raw, bad_prof, rows, enabled)
                except ValueError:
                    tests += 1
                else:
                    raise ValueError('Self-test mutation accepted: ' + mutation)
    for limit in (1, 5):
        for sign in (-1, 1):
            for outside in (False, True):
                candidate = 10000 + sign * (limit * 100 + int(outside))
                check(within_percent(candidate, 10000, limit) is (not outside), 'Self-test percent boundary')
                tests += 1
    for candidate, expected in ((12200, True), (12201, False), (11800, True), (11799, False)):
        check(within_shift(10000, 12000, 10000, candidate) is expected, 'Self-test 2 pp boundary')
        tests += 1
    return {'status': 'passed', 'checks': tests, 'scope': 'in-memory synthetic arithmetic only'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('package', 'evidence', 'analysis', 'output'):
        parser.add_argument('--' + name, type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        check(all(getattr(args, name) is None for name in ('package', 'evidence', 'analysis', 'output')),
              '--self-test must be used alone')
        print(json.dumps(self_test(), sort_keys=True))
        return
    check(all(getattr(args, name) is not None for name in ('package', 'evidence', 'analysis', 'output')),
          '--package, --evidence, --analysis and --output are required')
    package, evidence = args.package.resolve(strict=True), args.evidence.resolve(strict=True)
    analysis_path = args.analysis.resolve(strict=True)
    if analysis_path.is_dir():
        analysis_path = analysis_path / 'analysis.json'
    output = args.output.resolve()
    check(not output.exists(), 'No overwrite of existing output')
    check(output.parent.is_dir(), 'Output parent must already exist')
    check(package not in output.parents and evidence not in output.parents
          and output not in (package, evidence, analysis_path, Path(__file__).resolve()),
          'Output must be outside preserved input trees and files')
    report = recheck(package, evidence, analysis_path)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'status': report['status'], 'output': str(output), 'sha256': digest(output),
                      'whole_cycles': report['whole_cycles'], 'assessment': report['comparison']['assessment']}))


if __name__ == '__main__':
    main()
