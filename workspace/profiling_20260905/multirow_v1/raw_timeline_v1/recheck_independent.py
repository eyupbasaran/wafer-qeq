"""Independent raw-timeline arithmetic recheck; stdlib and NumPy only.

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


PACKAGE_PIN = '4354f9209c34cb56958abee5ccea7bb3376fe96b4ea59e9a3ff5c2fecc268f1f'
ARCHIVE_PIN = '345ec2389b702b0d1a3ce3ef3c6c4e8e7130c8d9c81391573fd065bf40fe234e'
MODULUS = 2 ** 48
RUNS = ('0-r1-off', '1-r3-off', '2-r3-on', '3-r1-on',
        '4-r1-on', '5-r3-on', '6-r3-off', '7-r1-off')
PARENTS = {'r1': [832521, 832521], 'r3': [988488, 988488]}
TIMES = {'time_words', 'time_ref', 'gather_time_words', 'gather_trace_words'}
SCIENCE = {'x', 'residual', 'z', 'p', 'ap', 'fresh_residual', 'q', 'row_ids',
           'diagnostics', 'metrics', 'stats', 'status_words', 'path_audit', 'active_trace',
           'gathered_p', 'p_trace', 'ap_trace', 'diag', 'row_length', 'columns', 'values', 'rhs'}
CATEGORIES = ('setup', 'initial_x', 'p_update', 'refresh_x', 'direction', 'final_x')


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
    """Independent successful-path construction; no generator/schema import."""
    markers = [('whole_start', 0, 'setup'), ('initial_x', 0, 'initial_x')]
    for update in range(1, 47):
        markers += [('p_update', update, 'p_update')]
        if update % 8 == 0 or update in (45, 46):
            markers += [('refresh_x', update, 'refresh_x')]
        if update != 46:
            markers += [('rho_direction', update, 'direction')]
    markers += [('final_x', 46, 'final_x'), ('whole_end', 46, None)]
    check(len(markers) == 102, 'Internal point census differs')
    check([sum(point[2] == category for point in markers) for category in CATEGORIES]
          == [1, 1, 46, 7, 45, 1], 'Internal interval census differs')
    return markers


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
    check(type(enabled) is bool, 'Enabled flag must be boolean')
    check(set(profile) == {'phase_trace_words', 'timeline_meta'}, 'Profile ABI differs')
    npe = 105 // rows
    trace = shape(profile, 'phase_trace_words', 'uint16', (npe, 102, 3))
    meta = shape(profile, 'timeline_meta', 'uint32', (npe, 4))
    check(np.all(meta == ([1, 1, 102, 0] if enabled else [1, 0, 0, 0])), 'Profile metadata differs')
    timing, references, origin = clocks(raw, rows)
    output = {'rows_per_pe': rows, 'enabled': enabled, 'timing': timing,
              'gather_totals': [sum(row) for row in timing['gather_durations']]}
    if not enabled:
        check(not np.any(trace), 'OFF profile trace is not zero')
        output.update(points=None, durations=None, totals=None, fractions=None,
                      categories=None, p_update_minus_p_gather=None)
        return output
    same_bits(trace[:, 0], raw['time_words'][:, :3], 'timeline whole-start endpoint')
    same_bits(trace[:, 101], raw['time_words'][:, 3:], 'timeline whole-end endpoint')
    labels = census()
    p_indices = [index for index, row in enumerate(labels) if row[0] == 'p_update']
    points, durations, totals, fractions, remainder = [], [], [], [], []
    for rank in range(npe):
        stamps = [delta(record, references[rank]) - origin for record in trace[rank]]
        intervals = [stamps[index + 1] - stamps[index] for index in range(101)]
        check(all(value > 0 for value in intervals), 'Timeline is not strictly increasing')
        check(stamps[0] == timing['whole_start'][rank] and stamps[-1] == timing['whole_end'][rank],
              'Timeline endpoint normalization differs')
        check(sum(intervals) == timing['local_whole'][rank], '101 intervals do not partition local whole')
        for event, index in enumerate(p_indices):
            check(stamps[index] <= timing['gather_start'][rank][event]
                  < timing['gather_end'][rank][event] <= stamps[index + 1],
                  'P-gather interval is not nested in its P-update macro')
        sums = dict.fromkeys(CATEGORIES, 0)
        for (_, _, category), duration in zip(labels[:-1], intervals):
            sums[category] += duration
        check(sum(sums.values()) == timing['local_whole'][rank], 'Category partition differs')
        other = sums['p_update'] - output['gather_totals'][rank]
        check(other >= 0, 'P-update minus nested P-gather is negative')
        points.append(stamps)
        durations.append(intervals)
        totals.append(sums)
        fractions.append({key: float(Fraction(100 * value, timing['local_whole'][rank]))
                          for key, value in sums.items()})
        remainder.append(other)
    categories = {}
    for category in CATEGORIES:
        values = [row[category] for row in totals]
        ratios = [Fraction(100 * value, duration) for value, duration in zip(values, timing['local_whole'])]
        categories[category] = {'cycles': statistics_record(values),
            'fractions': statistics_record([float(ratio) for ratio in ratios]),
            'mean_local_percent': float(sum(ratios) / npe),
            'percent_of_summed_pe_duration': float(Fraction(100 * sum(values), sum(timing['local_whole'])))}
    latest = timing['whole_end'].index(timing['whole_cycles'])
    output.update(points=points, durations=durations, totals=totals, fractions=fractions,
                  categories=categories, p_update_minus_p_gather=remainder,
                  latest_rank=latest,
                  latest_ties=[i for i, end in enumerate(timing['whole_end']) if end == timing['whole_cycles']])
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
    equal_numbers(profile_report, {'schema': 'qeq-multirow-raw-timeline-validation-v1', 'status': 'validated',
        'enabled': enabled, 'whole_cycles': t['whole_cycles'], 'marker_count': 102 if enabled else 0,
        'interval_count': 101 if enabled else 0,
        'layout': {'nrows': 105, 'rows_per_pe': rows, 'width': width, 'height': height, 'npe': width * height},
        'timing': {'whole_start_common_origin_cycles': t['whole_start'],
                   'whole_end_common_origin_cycles': t['whole_end'],
                   'gather_start_common_origin_cycles': t['gather_start'],
                   'gather_end_common_origin_cycles': t['gather_end']}}, 'primary profile')
    check(len(profile_report['per_pe']) == width * height, 'Primary per-PE census differs')
    for rank, row in enumerate(profile_report['per_pe']):
        expected = {'rank': rank, 'x': rank % width, 'y': rank // width,
            'whole_local_cycles': t['local_whole'][rank], 'start_skew_cycles': t['whole_start'][rank],
            'completion_lag_cycles': t['whole_cycles'] - t['whole_end'][rank],
            'p_gather_sum_cycles': recheck['gather_totals'][rank]}
        if enabled:
            expected.update(category_cycles=recheck['totals'][rank],
                            category_percent_of_local_whole=recheck['fractions'][rank])
        equal_numbers(row, expected, 'primary PE ' + str(rank))
    if not enabled:
        equal_numbers(profile_report, {'marker_sequence': None, 'timeline': None, 'category_counts': None,
            'categories': None, 'latest_finishing_pe': None,
            'p_gathers_nested_in_p_update_intervals': None}, 'OFF interpretation')
        return
    markers = [{'index': i, 'marker': name, 'iteration': iteration, 'interval_category': category}
               for i, (name, iteration, category) in enumerate(census())]
    equal_numbers(profile_report, {'marker_sequence': markers,
        'timeline': {'points_common_origin_cycles': recheck['points'], 'duration_cycles': recheck['durations']},
        'category_counts': dict(zip(CATEGORIES, [1, 1, 46, 7, 45, 1])),
        'p_gathers_nested_in_p_update_intervals': True}, 'ON timeline')
    check([row['name'] for row in profile_report['categories']] == list(CATEGORIES), 'Primary category order differs')
    latest = recheck['latest_rank']
    for category in profile_report['categories']:
        name, values = category['name'], recheck['categories'][category['name']]
        equal_numbers(category, {'intervals_per_pe': sum(row[2] == name for row in census()),
            'summed_cycles_per_pe': values['cycles'], 'percent_of_local_whole_distribution': values['fractions'],
            'mean_local_percent': values['mean_local_percent'],
            'percent_of_summed_pe_duration': values['percent_of_summed_pe_duration'],
            'latest_finishing_pe_cycles': recheck['totals'][latest][name],
            'latest_finishing_pe_local_percent': recheck['fractions'][latest][name]}, 'category ' + name)
    equal_numbers(profile_report['latest_finishing_pe'],
                  {**profile_report['per_pe'][latest], 'ties': recheck['latest_ties']}, 'latest PE')


def comparison(cycles):
    gates, overhead = {}, {}
    for geometry in ('r1', 'r3'):
        original = PARENTS[geometry][0]
        off, on = cycles[geometry + '-off'], cycles[geometry + '-on']
        overhead[geometry] = {}
        for name, candidate, baseline in (('off_vs_original', off, original), ('on_vs_off', on, off),
                                          ('on_vs_original', on, original)):
            overhead[geometry][name] = {'baseline_cycles': baseline, 'candidate_cycles': candidate,
                'delta_cycles': candidate - baseline, 'percent': float(Fraction(100 * (candidate - baseline), baseline))}
        gates[geometry + '_off_vs_original_within_1_percent'] = abs(Fraction(off, original) - 1) <= Fraction(1, 100)
        gates[geometry + '_on_vs_off_within_5_percent'] = abs(Fraction(on, off) - 1) <= Fraction(5, 100)
    off_ratio = Fraction(cycles['r3-off'], cycles['r1-off'])
    on_ratio = Fraction(cycles['r3-on'], cycles['r1-on'])
    shift = 100 * abs(on_ratio - off_ratio)
    gates['cross_geometry_slowdown_shift_within_2_percentage_points'] = shift <= 2
    return {'overhead': overhead, 'attribution_gates': gates, 'all_attribution_gates_pass': all(gates.values()),
        'assessment': 'share-with-caveats' if all(gates.values()) else 'diagnostic-limited',
        'cross_geometry': {'off_r3_extra_cycles_percent_vs_r1': float(100 * (off_ratio - 1)),
            'on_r3_extra_cycles_percent_vs_r1': float(100 * (on_ratio - 1)),
            'absolute_slowdown_shift_percentage_points': float(shift),
            'absolute_shift_exact_numerator': 100 * abs(cycles['r3-on'] * cycles['r1-off']
                                                       - cycles['r3-off'] * cycles['r1-on']),
            'absolute_shift_exact_denominator': cycles['r1-on'] * cycles['r1-off']}}


def recheck(package, evidence, analysis_path):
    check(digest(package / 'package_manifest.json') == PACKAGE_PIN, 'Frozen package manifest pin differs')
    package_archive = package.with_suffix('.tar.gz')
    check(digest(package_archive) == ARCHIVE_PIN, 'Frozen package archive pin differs')
    manifest, package_entries = inventory_tree(package, 'package_manifest.json')
    archive_matches(package_archive, package_entries)
    check(manifest['schema'] == 'qeq-multirow-raw-timeline-package-v1' and manifest['runs'] == list(RUNS),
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
    check(primary['schema'] == 'qeq-multirow-raw-timeline-local-revalidation-v1'
          and primary['status'] == 'eight-captures-validated', 'Primary analysis is not a complete success')
    equal_numbers(primary['package'], {'package_manifest_sha256': PACKAGE_PIN}, 'primary package')
    equal_numbers(primary['retrieval'], {'archive_sha256': retrieval_archive,
        'retrieval_manifest_sha256': digest(evidence / 'retrieval_manifest.json'),
        'files_verified': len(evidence_entries) - 1}, 'primary retrieval')
    check(primary['parent_cycles'] == PARENTS and set(primary['runs']) == set(RUNS), 'Primary baseline/run set differs')
    completed = document(evidence / 'completed.json')
    check(completed['status'] == 'four-builds-eight-timeline-captures-complete'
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
        check(record['status'] == 'validated' and record['schema'] == 'qeq-multirow-raw-timeline-capture-v1'
              and record['arm'] == arm == ledger['arm'] and record['profile'] == mode
              and record['stage'] == 'solve' and record['solve_path'] == 'control'
              and record['physical_endpoint'] is None and record['automatic_retry'] is False
              and record['package_manifest_sha256'] == PACKAGE_PIN, 'Capture identity/scope differs: ' + name)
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
        reports[name], raws[name], modes[name] = report, raw, prof['timeline_meta']
        file_hashes[name] = {'raw_sha256': record['raw_sha256'], 'profile_sha256': record['profile_sha256'],
                             'result_sha256': result_hash}
    cycles, repeats = {}, {}
    for arm in ('r1-off', 'r3-off', 'r3-on', 'r1-on'):
        first, second = [name for name in RUNS if name.endswith('-' + arm)]
        science_parity(raws[first], raws[second])
        same_bits(modes[first], modes[second], 'repeated timeline metadata')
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
    return {'schema': 'qeq-multirow-raw-timeline-independent-recheck-v1', 'status': 'passed',
        'checker_sha256': digest(Path(__file__)), 'analysis_sha256': primary_hash,
        'primary_analysis_sha256': primary_hash,
        'package_manifest_sha256': PACKAGE_PIN, 'package_archive_sha256': ARCHIVE_PIN,
        'retrieval_manifest_sha256': digest(evidence / 'retrieval_manifest.json'),
        'retrieval_archive_sha256': retrieval_archive, 'parent_captures': parent_records,
        'capture_hashes': file_hashes, 'all_22_science_fields_bitwise_equal_to_same_geometry_parent': True,
        'normalized_repeats': repeats, 'whole_cycles': {name: reports[name]['timing']['whole_cycles'] for name in RUNS},
        'comparison': independent_comparison,
        'on_phase_totals': {name: {'category_counts': dict(zip(CATEGORIES, [1, 1, 46, 7, 45, 1])),
            'per_pe_categories': report['totals'], 'category_summary': report['categories'],
            'per_pe_p_gather_cycles': report['gather_totals'],
            'per_pe_p_update_minus_p_gather_cycles': report['p_update_minus_p_gather'],
            'latest_rank': report['latest_rank'], 'latest_ties': report['latest_ties']}
            for name, report in reports.items() if report['enabled']},
        'checks': {'package_and_retrieval_trees_and_archives_verified_before_arrays': True,
                   '102_points_101_intervals_and_endpoint_bits': True, '46_nested_p_gathers': True,
                   'reported_numbers_recomputed_from_raw_arrays': True, 'independent_chemistry_rerun': False,
                   'independent_elf_or_resource_validation': False, 'sdk_or_solver_imported': False},
        'caveats': ['Scientific correctness and ELF/resource qualification are supplied by the separate primary validation.',
            'Bitwise same-geometry parent parity is independently rechecked here; it does not add a chemistry oracle.',
            'Local categories partition instrumented time. Cross-PE maxima are not additive or a causal critical path.',
            'P-update minus P-gather includes preparation, arithmetic, scalar collectives, checks and waiting.',
            'Two repeats test determinism; no performance distribution or pure-network time is inferred.']}


def self_test():
    """Small synthetic fixtures entirely in memory; they are not device evidence."""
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
        prof = {'phase_trace_words': np.zeros((npe, 102, 3), np.uint16),
                'timeline_meta': np.tile(np.array([1, int(enabled), 102 if enabled else 0, 0], np.uint32), (npe, 1))}
        p_indices = [i for i, marker in enumerate(census()) if marker[0] == 'p_update']
        for rank in range(npe):
            start = origin + 100 + rank % width
            points = [start + 20 * i for i in range(102)]
            raw['time_ref'][rank] = words(origin + width + height - 2 - rank % width - rank // width)
            raw['time_words'][rank] = words(points[0]) + words(points[-1])
            for event, index in enumerate(p_indices):
                raw['gather_trace_words'][rank, event] = words(points[index] + 2) + words(points[index + 1] - 2)
            raw['gather_time_words'][rank] = raw['gather_trace_words'][rank, 45]
            if enabled:
                prof['phase_trace_words'][rank] = np.array([words(point) for point in points], np.uint16)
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
            check(expected['timing']['whole_cycles'] == 2020 + ((15 if rows == 1 else 7) - 1), 'Self-test whole')
            if enabled:
                check(expected['totals'][0] == dict(zip(CATEGORIES, (20, 20, 920, 140, 900, 20))), 'Self-test totals')
                check(expected['p_update_minus_p_gather'][0] == 184, 'Self-test nested subtraction')
                for mutation in ('endpoint', 'wrong_macro'):
                    bad_raw, bad_prof = fixture(rows, enabled, 1000)
                    if mutation == 'endpoint':
                        bad_prof['phase_trace_words'][0, 0, 0] += 1
                    else:
                        direction = u48(bad_prof['phase_trace_words'][0, 3])
                        bad_raw['gather_trace_words'][0, 0] = words(direction + 1) + words(direction + 2)
                    try:
                        calculate(bad_raw, bad_prof, rows, enabled)
                    except ValueError:
                        tests += 1
                    else:
                        raise ValueError('Self-test mutation accepted: ' + mutation)
            for mutation in ('meta', 'trace', 'gather', 'alias'):
                bad_raw, bad_prof = fixture(rows, enabled, 1000)
                if mutation == 'meta':
                    bad_prof['timeline_meta'][0, 3] = 1
                elif mutation == 'trace':
                    bad_prof['phase_trace_words'][0, 4] = bad_prof['phase_trace_words'][0, 3]
                    if not enabled:
                        bad_prof['phase_trace_words'][0, 4, 0] = 1
                elif mutation == 'gather':
                    bad_raw['gather_trace_words'][0, 1] = bad_raw['gather_trace_words'][0, 0]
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
                check((abs(Fraction(candidate, 10000) - 1) <= Fraction(limit, 100)) is (not outside),
                      'Self-test percent boundary')
                tests += 1
    for candidate, expected in ((12200, True), (12201, False), (11800, True), (11799, False)):
        check((100 * abs(Fraction(candidate, 10000) - Fraction(12000, 10000)) <= 2) is expected,
              'Self-test 2 pp boundary')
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
