"""Independent local audit of the eight matched cumulative-profiler captures.

Only Python standard-library code and NumPy are imported. No SDK, solver,
packaged driver, numerical oracle, or primary profiling analyzer is imported.
The input package and evidence directories are explicit CLI arguments. Both
sibling .tar.gz archives are read without extraction and reconciled bytewise.
The output is one fresh JSON file; inputs and previous analyses are untouched.

This checks unchanged scientific arrays against authenticated parent captures.
It does not rerun the chemistry or PCG oracle; that remains a separate check in
the main analyzer. Its phase sums describe instrumented local elapsed time,
including scheduling/waiting, and cannot establish a causal critical path.
"""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import statistics
import sys
import tarfile

sys.dont_write_bytecode = True
import numpy as np

RUNS = ('0-r1-off', '1-r3-off', '2-r3-on', '3-r1-on',
        '4-r1-on', '5-r3-on', '6-r3-off', '7-r1-off')
ARMS = ('r1-off', 'r3-off', 'r3-on', 'r1-on')
GEOMETRIES = {1: (15, 7), 3: (7, 5)}
STATS = [46, 45, 46, 0, 0, 0, 6, 7]
CATEGORY_COUNTS = [294, 1, 46, 46, 9, 9, 55, 193, 1, 46, 45, 45, 7, 1, 2, 0]
SCALAR_COUNTS = [0, 0, 1, 0, 1, 0, 46, 46, 0, 7, 45, 45, 0, 1, 1, 0]
SEQUENCE_HASHES = [54586, 38616]
TIME_KEYS = {'time_words', 'time_ref', 'gather_time_words', 'gather_trace_words'}
SCIENCE_KEYS = {'x', 'residual', 'z', 'p', 'ap', 'fresh_residual', 'q', 'row_ids',
                'diagnostics', 'metrics', 'stats', 'status_words', 'path_audit',
                'active_trace', 'gathered_p', 'p_trace', 'ap_trace',
                'diag', 'row_length', 'columns', 'values', 'rhs'}
PROFILE_KEYS = {'profile_cycles', 'profile_counts', 'profile_scalar_phase_cycles',
                'profile_scalar_phase_counts', 'profile_meta', 'profile_bounds'}
INPUT_KEYS = {'diag', 'row_length', 'columns', 'values', 'rhs', 'initial_x'}
SUPPORT_FILES = {'generated/MEMCPY_XY_ROUTES.elf', 'generated/coord.elf', 'generated/default.elf'}
PARENT_MANIFEST = '56837b5f8b3174d67d8810793a19ed2b79a7126c746eedd5ed43748ed52dc9ad'
PARENT_RAW = {1: '842993c726094a128ce164f3e6d08ecf154ab88af06a3a7a0aa80894c879d47c',
              3: '602c1b75d0e6c7258c32284c42407232c7d1f1ca5f8b36eead370ec515eec30b'}
PARENT_RESULT = {1: 'd514ccac0eea6e4b788f8987297a64b4f21e803d40e8ea6a0142e61f8525a25d',
                 3: 'cfe339bba328d8220e9e65ce0fc9f0612c424418ad98e49a82018a1fa519507f'}
PARENT_CYCLES = {1: 832521, 3: 988488}
SETTINGS = {'entrypoint': 'solve_control', 'max_iterations': 128, 'rtol': 5e-6,
            'atol': 1e-7, 'total_charge': 0.0, 'diagnostic_one_update': False}
MOD48, HALF48 = 2 ** 48, 2 ** 47


def check(value, message):
    if not bool(value):
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def digest_json(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            check(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(Path(path).read_text(), object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON: ' + value)))


def safe_relative(name):
    check(isinstance(name, str) and bool(name), 'Empty/non-string relative path')
    path = PurePosixPath(name)
    check(not path.is_absolute() and '..' not in path.parts and '\\' not in name
          and ':' not in name and path.as_posix() == name and name != '.', 'Unsafe relative path: ' + name)
    return path


def safe_file(root, name):
    relative = safe_relative(name)
    file = root.joinpath(*relative.parts)
    check(not any(root.joinpath(*relative.parts[:i]).is_symlink()
                  for i in range(1, len(relative.parts) + 1)), 'Symlink in input path: ' + name)
    check(file.is_file(), 'Missing input file: ' + str(file))
    return file


def disk_inventory(root):
    check(root.is_dir() and not root.is_symlink(), 'Invalid inventory root')
    result = {}
    for file in sorted(root.rglob('*')):
        check(not file.is_symlink(), 'Symlink in inventory')
        if file.is_file():
            result[file.relative_to(root).as_posix()] = {'bytes': file.stat().st_size, 'sha256': sha(file)}
    return result


def manifest_inventory(root, filename, *, exact=True):
    document = read_json(safe_file(root, filename))
    entries = {}
    for item in document['files']:
        name = item['path']
        check(name not in entries and name != filename, 'Duplicate or self-referential manifest entry')
        file = safe_file(root, name)
        check(type(item['bytes']) is int and item['bytes'] >= 0
              and file.stat().st_size == item['bytes'] and sha(file) == item['sha256'],
              'Manifest content mismatch: ' + name)
        entries[name] = {'bytes': item['bytes'], 'sha256': item['sha256']}
    entries[filename] = {'bytes': (root / filename).stat().st_size, 'sha256': sha(root / filename)}
    if exact:
        actual = disk_inventory(root)
        check(actual == entries, 'Manifest file set differs from disk: ' + str(root))
    return document, entries


def verify_tar(root, files):
    archive = root.with_suffix('.tar.gz')
    check(archive.is_file() and not archive.is_symlink(), 'Missing sibling archive: ' + str(archive))
    seen = set()
    with tarfile.open(archive, 'r:gz') as stream:
        for member in stream:
            name = member.name
            safe_relative(name)
            check(member.isfile() and name not in seen and name in files,
                  'Unexpected, duplicate or nonregular tar member: ' + name)
            seen.add(name)
            check(member.size == files[name]['bytes'], 'Tar member size mismatch: ' + name)
            digest = hashlib.sha256()
            source = stream.extractfile(member)
            check(source is not None, 'Unreadable tar member')
            with source:
                for block in iter(lambda: source.read(1024 * 1024), b''):
                    digest.update(block)
            check(digest.hexdigest() == files[name]['sha256'], 'Tar member bytes differ: ' + name)
    check(seen == set(files), 'Archive file set differs from its extracted tree')
    return {'path': str(archive), 'sha256': sha(archive), 'files': len(seen)}


def npz(path):
    with np.load(path, allow_pickle=False) as file:
        check(len(file.files) == len(set(file.files)), 'Duplicate NPZ array names')
        return {key: file[key].copy() for key in file.files}


def bits(a, b, label):
    check(isinstance(a, np.ndarray) and isinstance(b, np.ndarray)
          and a.shape == b.shape and a.dtype == b.dtype
          and a.tobytes(order='C') == b.tobytes(order='C'), 'Bitwise mismatch: ' + label)


def shape(array, dtype, dimensions, label):
    check(isinstance(array, np.ndarray) and array.dtype == np.dtype(dtype)
          and array.shape == dimensions, 'Shape or dtype mismatch: ' + label)


def compare_science(a, b):
    check(set(a) == set(b) == SCIENCE_KEYS | TIME_KEYS and len(a) == 26, 'Core capture must have exactly 26 fields')
    for key in sorted(SCIENCE_KEYS):
        bits(a[key], b[key], key)
    return {'field_count': len(SCIENCE_KEYS), 'fields': sorted(SCIENCE_KEYS), 'bitwise_equal': True}


def check_echo(raw, echo, parent_echo):
    check(set(echo) == set(parent_echo) == INPUT_KEYS, 'Input echo field set differs')
    for key in sorted(INPUT_KEYS):
        bits(echo[key], parent_echo[key], 'input echo ' + key)
        if key != 'initial_x':
            bits(raw[key], echo[key], 'immutable postsolve input ' + key)


def word48(halfwords):
    # Python integers avoid unsigned NumPy subtraction/overflow and reduction
    # order effects. The raw ABI stores low, middle, high 16-bit words.
    return sum(int(value) * (65536 ** position) for position, value in enumerate(halfwords))


def relative48(halfwords, reference):
    value = (word48(halfwords) - reference) % MOD48
    check(value < HALF48, 'Timestamp precedes reference or exceeds half-wrap')
    return value


def clocks(raw, rows):
    """Independent scalar U48 decoding and one-common-origin normalization."""
    width, height = GEOMETRIES[rows]
    npe = width * height
    shape(raw['time_words'], 'uint16', (npe, 6), 'time_words')
    shape(raw['time_ref'], 'uint16', (npe, 3), 'time_ref')
    shape(raw['gather_time_words'], 'uint16', (npe, 6), 'gather_time_words')
    shape(raw['gather_trace_words'], 'uint16', (npe, 128, 6), 'gather_trace_words')
    shape(raw['stats'], 'uint32', (npe, 8), 'stats')
    shape(raw['path_audit'], 'uint32', (npe, 5), 'path_audit')
    check(all(list(map(int, row)) == STATS for row in raw['stats']), 'Frozen full-solve stats differ')
    check(all(list(map(int, row)) == [0, 46, 46, 0, 0] for row in raw['path_audit']), 'P-gather audit differs')
    check(not np.any(raw['gather_trace_words'][:, 46:]), 'Unused gather slots are nonzero')
    bits(raw['gather_time_words'], raw['gather_trace_words'][:, 45].copy(), 'final gather timestamp alias')
    start, finish, duration, gather_start, gather_end = [], [], [], [], []
    for rank in range(npe):
        x, y = rank % width, rank // width
        corrected = (word48(raw['time_ref'][rank]) - ((width - 1 - x) + (height - 1 - y))) % MOD48
        first = relative48(raw['time_words'][rank, :3], corrected)
        last = relative48(raw['time_words'][rank, 3:], corrected)
        check(0 < last - first < 2 ** 31, 'Whole local duration outside (0, 2^31)')
        gs, ge, previous = [], [], first
        for event in range(46):
            words = raw['gather_trace_words'][rank, event]
            left, right = relative48(words[:3], corrected), relative48(words[3:], corrected)
            check(previous <= left < right <= last, 'P-gather interval is unordered or outside whole solve')
            gs.append(left)
            ge.append(right)
            previous = right
        start.append(first)
        finish.append(last)
        duration.append(last - first)
        gather_start.append(gs)
        gather_end.append(ge)
    origin = min(start)
    normalized_start = [value - origin for value in start]
    normalized_finish = [value - origin for value in finish]
    normalized_gs = [[value - origin for value in row] for row in gather_start]
    normalized_ge = [[value - origin for value in row] for row in gather_end]
    gather_duration = [[right - left for left, right in zip(gs, ge)] for gs, ge in zip(gather_start, gather_end)]
    envelopes = [max(row[event] for row in gather_end) - min(row[event] for row in gather_start) for event in range(46)]
    whole = max(finish) - origin
    latest = [rank for rank, value in enumerate(normalized_finish) if value == whole]
    return {'whole_cycles': whole, 'physical_pes': npe, 'geometry': [width, height],
            'start_skew_cycles': normalized_start, 'end_from_earliest_start_cycles': normalized_finish,
            'local_duration_cycles': duration, 'latest_finishing_pes': latest,
            'gather_start_common_origin': normalized_gs, 'gather_end_common_origin': normalized_ge,
            'gather_duration_cycles': gather_duration, 'gather_total_per_pe': [sum(row) for row in gather_duration],
            'gather_event_envelopes': envelopes, 'gather_envelope_sum_cycles': sum(envelopes)}


def check_recorded_clocks(measured, recorded):
    for key, target in (('whole_cycles', 'whole_cycles'), ('physical_pes', 'physical_pes'),
                        ('geometry', 'geometry'), ('start_skew_cycles', 'whole_start_common_origin_cycles'),
                        ('end_from_earliest_start_cycles', 'whole_end_common_origin_cycles'),
                        ('gather_duration_cycles', 'per_pe_gather_duration_cycles'),
                        ('gather_event_envelopes', 'gather_event_envelope_cycles'),
                        ('gather_envelope_sum_cycles', 'gather_envelope_sum_cycles')):
        check(measured[key] == recorded[target], 'Recorded original timing differs: ' + target)
    check(recorded['status'] == 'validated' and recorded['gather_count'] == 46
          and recorded['hardware_claim'] is False, 'Recorded original timing scope differs')


def summarize(values):
    return {'min_cycles': min(values), 'median_cycles': float(statistics.median(values)),
            'max_cycles': max(values), 'mean_cycles': sum(values) / len(values), 'sum_pe_cycles': sum(values)}


def profile_counters(profile, raw, timing, enabled):
    """Validate counters using fixed counts and independently decoded clocks."""
    npe = timing['physical_pes']
    check(set(profile) == PROFILE_KEYS, 'Expected exactly six profile fields')
    for key in PROFILE_KEYS:
        shape(profile[key], 'uint16' if key == 'profile_bounds' else 'uint32',
              (npe, 6 if key == 'profile_bounds' else 8 if key == 'profile_meta' else 16), key)
    if not enabled:
        check(all(list(map(int, row)) == [1, 0, 0, 0, 0, 0, 0, 0] for row in profile['profile_meta']),
              'OFF metadata differs from reset contract')
        check(all(not np.any(value) for key, value in profile.items() if key != 'profile_meta'), 'Nonzero OFF profiling state')
        return {'enabled': False, 'disabled_state_verified': True, 'categories': None, 'scalar_phases': None}
    bits(profile['profile_bounds'], raw['time_words'], 'profiler start/end anchors')
    categories, phases = [], []
    for rank in range(npe):
        cycles = list(map(int, profile['profile_cycles'][rank]))
        scalar = list(map(int, profile['profile_scalar_phase_cycles'][rank]))
        expected_meta = [1, 1, 801, 0, 2, timing['local_duration_cycles'][rank], *SEQUENCE_HASHES]
        check(list(map(int, profile['profile_meta'][rank])) == expected_meta, 'ON metadata/count/error/lifecycle/hash differs')
        check(list(map(int, profile['profile_counts'][rank])) == CATEGORY_COUNTS, 'Category counts differ')
        check(list(map(int, profile['profile_scalar_phase_counts'][rank])) == SCALAR_COUNTS, 'Scalar phase counts differ')
        check(sum(cycles) == timing['local_duration_cycles'][rank], 'Category sum differs from local whole duration')
        check(sum(scalar) == cycles[7], 'Scalar phase subdivisions differ from scalar total')
        check(cycles[3] == timing['gather_total_per_pe'][rank], 'P-gather profile total differs from original trace')
        check(all((cycles[k] > 0) if CATEGORY_COUNTS[k] else cycles[k] == 0 for k in range(16)),
              'Executed/unused category has invalid duration')
        check(all((scalar[k] > 0) if SCALAR_COUNTS[k] else scalar[k] == 0 for k in range(16)),
              'Executed/unused scalar phase has invalid duration')
        categories.append(cycles)
        phases.append(scalar)
    denominator = sum(timing['local_duration_cycles'])
    scalar_denominator = sum(row[7] for row in categories)
    latest = timing['latest_finishing_pes'][0]
    category_summary, phase_summary = [], []
    for category in range(15):
        values = [row[category] for row in categories]
        category_summary.append({'category': category, 'calls_per_pe': CATEGORY_COUNTS[category], **summarize(values),
            'percent_of_summed_pe_duration': 100 * sum(values) / denominator,
            'mean_local_percent': sum(100 * value / local for value, local in zip(values, timing['local_duration_cycles'])) / npe,
            'latest_finishing_pe_cycles': values[latest],
            'latest_finishing_pe_local_percent': 100 * values[latest] / timing['local_duration_cycles'][latest]})
    for phase in range(16):
        if SCALAR_COUNTS[phase]:
            values = [row[phase] for row in phases]
            phase_summary.append({'phase': phase, 'calls_per_pe': SCALAR_COUNTS[phase], **summarize(values),
                'percent_of_summed_pe_duration': 100 * sum(values) / denominator,
                'percent_of_summed_scalar_pe_cycles': 100 * sum(values) / scalar_denominator,
                'latest_finishing_pe_cycles': values[latest]})
    check(sum(categories[latest]) + timing['start_skew_cycles'][latest] == timing['whole_cycles'],
          'Latest-ending PE plus start skew does not account for whole envelope')
    return {'enabled': True, 'marker_count': 801, 'interval_count': 800, 'sequence_hashes': SEQUENCE_HASHES,
            'per_pe_category_cycles': categories, 'per_pe_scalar_phase_cycles': phases,
            'categories': category_summary, 'scalar_phases': phase_summary,
            'latest_finishing_pe': latest, 'latest_finishing_ties': timing['latest_finishing_pes'],
            'sum_pe_cycles': denominator, 'p_gather_per_pe_totals_verified': True}


def close_number(a, b):
    if isinstance(a, float):
        return isinstance(b, (int, float)) and math.isfinite(b) and math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-10)
    return a == b


def check_recorded_profile(ours, timing, recorded):
    check(recorded['schema'] == 'qeq-multirow-cumulative-profile-validation-v1'
          and recorded['status'] == 'validated' and recorded['enabled'] is ours['enabled']
          and recorded['whole_cycles'] == timing['whole_cycles'], 'Recorded profile identity differs')
    check(len(recorded['per_pe']) == timing['physical_pes'], 'Recorded profiler PE count differs')
    for rank, row in enumerate(recorded['per_pe']):
        check(row['rank'] == rank and row['start_skew_cycles'] == timing['start_skew_cycles'][rank]
              and row['end_from_earliest_start_cycles'] == timing['end_from_earliest_start_cycles'][rank]
              and row['local_duration_cycles'] == timing['local_duration_cycles'][rank], 'Recorded per-PE clock differs')
        if ours['enabled']:
            check(row['category_cycles'] == ours['per_pe_category_cycles'][rank]
                  and row['scalar_phase_cycles'] == ours['per_pe_scalar_phase_cycles'][rank], 'Recorded per-PE counters differ')
    if not ours['enabled']:
        check(recorded['categories'] is None and recorded['scalar_phases'] is None
              and recorded['profile_contract'] is None and recorded['latest_finishing_pe'] is None,
              'OFF capture claims phase attribution')
        return
    for collection, id_key in (('categories', 'category'), ('scalar_phases', 'phase')):
        check(len(ours[collection]) == len(recorded[collection]), 'Recorded summary length differs')
        for local, remote in zip(ours[collection], recorded[collection]):
            check(local[id_key] == remote[id_key], 'Recorded profile summary order differs')
            for key, value in local.items():
                check(close_number(value, remote[key]), 'Recorded profile summary differs: ' + collection + '/' + key)
    check(recorded['latest_finishing_pe']['rank'] == ours['latest_finishing_pe']
          and recorded['latest_finishing_pe']['ties'] == ours['latest_finishing_ties'], 'Recorded latest PE differs')


def compare_costs(cycles, parents):
    check(set(cycles) == set(ARMS), 'Need all four arm cycle counts')
    check(all(type(value) is int and value > 0 for value in cycles.values()), 'Nonpositive/noninteger cycles')
    check(parents == PARENT_CYCLES, 'Original cycle anchors changed')
    overhead, gates = {}, {}
    for rows in (1, 3):
        original, off, on = parents[rows], cycles[f'r{rows}-off'], cycles[f'r{rows}-on']
        overhead[f'r{rows}'] = {}
        for label, value, denominator in (('off_vs_original', off, original), ('on_vs_off', on, off), ('on_vs_original', on, original)):
            delta = Fraction(value - denominator, denominator)
            overhead[f'r{rows}'][label] = {'baseline_cycles': denominator, 'candidate_cycles': value,
                'delta_cycles': value - denominator, 'percent': float(100 * delta)}
        gates[f'r{rows}_off_vs_original_within_1_percent'] = abs(Fraction(off - original, original)) <= Fraction(1, 100)
        gates[f'r{rows}_on_vs_off_within_5_percent'] = abs(Fraction(on - off, off)) <= Fraction(1, 20)
    off = Fraction(cycles['r3-off'] - cycles['r1-off'], cycles['r1-off'])
    on = Fraction(cycles['r3-on'] - cycles['r1-on'], cycles['r1-on'])
    shift = abs(on - off)
    gates['cross_geometry_slowdown_shift_within_2_percentage_points'] = shift <= Fraction(1, 50)
    return {'overhead': overhead, 'cross_geometry': {
        'off_r3_extra_cycles_percent_vs_r1': float(100 * off),
        'on_r3_extra_cycles_percent_vs_r1': float(100 * on),
        'absolute_slowdown_shift_percentage_points': float(100 * shift)},
        'attribution_gates': gates, 'all_attribution_gates_pass': all(gates.values()),
        'assessment': 'share-with-caveats' if all(gates.values()) else 'diagnostic-limited',
        'thresholds': {'off_original_abs_percent_max': 1, 'on_off_abs_percent_max': 5,
                       'slowdown_shift_abs_pp_max': 2},
        'threshold_math': 'Exact rational comparisons; no floating-point boundary decisions.'}


def contract_from_schema(schema):
    check(schema['schema'] == 'waferqeq-multirow-cumulative-profile-v1' and schema['version'] == 1, 'Wrong profiler schema')
    expected = schema['expected_successful_path']
    check(expected['category_counts'] == CATEGORY_COUNTS and expected['scalar_phase_counts'] == SCALAR_COUNTS
          and expected['stats'] == STATS and expected['sequence_hashes'] == SEQUENCE_HASHES,
          'Packaged fixed profiler contract differs')
    sequence = expected['marker_sequence']
    check(len(sequence) == 801 and sequence[-1] == [15, 14], 'Marker sequence length/terminal differs')
    categories = Counter(pair[0] for pair in sequence[:-1])
    scalars = Counter(pair[1] for pair in sequence[:-1] if pair[0] == 7)
    check([categories[k] for k in range(16)] == CATEGORY_COUNTS
          and [scalars[k] for k in range(16)] == SCALAR_COUNTS, 'Packaged marker sequence counts differ')
    hashes = []
    for multiplier in (251, 257):
        value = 0
        for category, phase in sequence:
            check(0 <= category <= 15 and 0 <= phase <= 15, 'Marker ID outside range')
            value = (multiplier * value + 16 * category + phase + 1) % 65536
        hashes.append(value)
    check(hashes == SEQUENCE_HASHES, 'Packaged marker fingerprints differ')
    return {'markers': 801, 'closed_intervals': sum(CATEGORY_COUNTS),
            'category_counts': CATEGORY_COUNTS, 'scalar_phase_counts': SCALAR_COUNTS,
            'sequence_hashes': hashes, 'fingerprints_are_cryptographic': False}


def verify_build(evidence, package, arm, package_sha):
    rows, mode = int(arm[1]), arm.split('-')[1]
    width, height = GEOMETRIES[rows]
    folder = evidence / 'builds' / arm
    qualification = read_json(evidence / 'builds' / (arm + '-qualification.json'))
    check(qualification['schema'] == 'qeq-multirow-profile-build-v1' and qualification['arm'] == arm
          and qualification['package_manifest_sha256'] == package_sha, 'Build qualification identity differs')
    expected_params = {'width': width, 'height': height, 'N': 105, 'ROWS_PER_PE': rows,
                       'MAX_DEGREE': 66, 'REDUCE_COLOR_ID': 8, 'REPLACE_INTERVAL': 8,
                       'MAX_GATHER_RECORDS': 128, 'ENABLE_PROFILE': int(mode == 'on')}
    params = read_json(folder / 'out.json')['params']
    check(set(params) == set(expected_params) and all(int(params[k]) == v for k, v in expected_params.items())
          and params == qualification['params'], 'Compiled parameters differ')
    check(qualification['source_sha256'] == {name: sha(package / 'generated' / name) for name in
          ('pe_multirow_profile.csl', 'layout_multirow_profile.csl', 'profile_schema.json')}, 'Compiled source identity differs')
    current, pre = disk_inventory(folder), qualification['preload_inventory']
    check(not SUPPORT_FILES.intersection(pre), 'Preload already has generated support files')
    check(all(current.get(key) == value for key, value in pre.items()), 'Compiled file changed or disappeared')
    additions = {key: value for key, value in current.items() if key not in pre}
    check(set(additions) == SUPPORT_FILES, 'Unexpected generated support files')
    for key, value in additions.items():
        original = package / 'parent_evidence/builds' / f'r{rows}' / key
        check(value == {'bytes': original.stat().st_size, 'sha256': sha(original)}, 'Generated support identity differs')
    post = {'status': 'all-preload-files-preserved', 'added_runtime_files': additions, 'postload_inventory': current}
    check(read_json(evidence / 'builds' / (arm + '-postload.json')) == post, 'Canonical postload record differs')
    return {'preload_sha256': digest_json(pre), 'postload_sha256': digest_json(current),
            'postload': post, 'params': params,
            'qualification_sha256': sha(evidence / 'builds' / (arm + '-qualification.json'))}


def audit(package, evidence):
    check(package != evidence, 'Package and evidence roots must differ')
    manifest, package_files = manifest_inventory(package, 'package_manifest.json')
    check(manifest['schema'] == 'qeq-multirow-profile-package-v1' and manifest['runs'] == list(RUNS)
          and manifest['build_arms'] == list(ARMS), 'Wrong matched profiler campaign')
    check(manifest['full_settings'] == {'rtol': 5e-6, 'atol': 1e-7, 'max_iterations': 128,
          'replace_interval': 8, 'total_charge': 0.0}, 'Full solve settings differ')
    check(manifest['interpretation_gates'] == {'off_original_abs_percent_max': 1.0,
          'on_off_abs_percent_max': 5.0, 'slowdown_shift_abs_pp_max': 2.0}, 'Predeclared thresholds differ')
    package_tar = verify_tar(package, package_files)
    retrieval, evidence_files = manifest_inventory(evidence, 'retrieval_manifest.json')
    evidence_tar = verify_tar(evidence, evidence_files)
    check(retrieval['root'] == manifest['remote_root'], 'Retrieval namespace differs')
    package_sha = sha(package / 'package_manifest.json')
    check(sha(evidence / 'package_manifest.json') == package_sha, 'Retrieved package manifest differs')
    check(read_json(evidence / 'launch.json')['archive_sha256'] == package_tar['sha256'], 'Launched archive identity differs')
    for item in manifest['files']:
        if not item['path'].startswith(('parent_qualification/', 'parent_evidence/', 'parent_analysis/')):
            check(evidence_files.get(item['path']) == {'bytes': item['bytes'], 'sha256': item['sha256']},
                  'Retrieved source differs from package: ' + item['path'])
    parent_package = package / 'parent_qualification'
    check(sha(parent_package / 'package_manifest.json') == PARENT_MANIFEST
          == manifest['parent_package_manifest_sha256'], 'Historical package identity differs')
    # Parent source and all parent evidence are already covered by the complete
    # new package inventory/tar; these manifests bind their original custody.
    manifest_inventory(parent_package, 'package_manifest.json')
    check(sha(package / 'parent_evidence/retrieval_manifest.json') == manifest['parent_retrieval_manifest_sha256'],
          'Historical retrieval identity differs')
    manifest_inventory(package / 'parent_evidence', 'retrieval_manifest.json')
    contract = contract_from_schema(read_json(package / 'generated/profile_schema.json'))
    completed = read_json(evidence / 'completed.json')
    check(completed['status'] == 'four-builds-eight-profile-captures-complete'
          and completed['physical_endpoint'] is None and completed['automatic_retry'] is False
          and [item['name'] for item in completed['runs']] == list(RUNS), 'Incomplete or wrong capture ledger')
    check(not (evidence / 'failure.json').exists(), 'Campaign contains a failure record')
    expected_logs = {'compile-' + arm for arm in ARMS} | {'capture-' + name for name in RUNS}
    check({path.stem for path in (evidence / 'logs').glob('*.json')} == expected_logs, 'Wrong command-record set')
    for label in expected_logs:
        record = read_json(evidence / 'logs' / (label + '.json'))
        check(record['label'] == label and record['exit_code'] == 0 and record['automatic_retry'] is False
              and 'error' not in record and record['log_sha256'] == sha(evidence / 'logs' / (label + '.log')),
              'Command failed or log binding differs: ' + label)
    anchors, echo_anchors, parent_records, parents = {}, {}, {}, {}
    for rows, names in ((1, ('0-r1', '3-r1')), (3, ('1-r3', '2-r3'))):
        normalized = []
        for name in names:
            folder = package / 'parent_evidence/captures/full' / name
            check(sha(folder / 'raw.npz') == PARENT_RAW[rows]
                  and sha(folder / 'result.json') == PARENT_RESULT[rows], 'Historical anchor hashes differ')
            result = read_json(folder / 'result.json')
            check(result['status'] == 'validated' and result['stage'] == 'solve'
                  and result['solver_settings'] == SETTINGS and result['physical_endpoint'] is None
                  and result['package_manifest_sha256'] == PARENT_MANIFEST, 'Historical result identity differs')
            raw, echo = npz(folder / 'raw.npz'), npz(folder / 'input_echo.npz')
            check(result['raw_sha256'] == PARENT_RAW[rows]
                  and result['input_echo_sha256'] == sha(folder / 'input_echo.npz'), 'Historical raw binding differs')
            compare_science(raw, anchors.get(rows, raw))
            check_echo(raw, echo, echo_anchors.get(rows, echo))
            timing = clocks(raw, rows)
            check_recorded_clocks(timing, result['timing_validation'])
            check(timing['whole_cycles'] == PARENT_CYCLES[rows], 'Historical whole cycles changed')
            normalized.append(timing)
            anchors[rows], echo_anchors[rows], parent_records[rows] = raw, echo, result
        check(normalized[0] == normalized[1], 'Historical normalized timing repeat differs')
        parents[rows] = normalized[0]['whole_cycles']
    builds = {arm: verify_build(evidence, package, arm, package_sha) for arm in ARMS}
    raw_by_name, profiler_by_name, measured, summaries, reports = {}, {}, {}, {}, {}
    for ledger in completed['runs']:
        name = ledger['name']
        _, geometry, mode = name.split('-')
        arm, rows = geometry + '-' + mode, int(geometry[1:])
        width, height = GEOMETRIES[rows]
        folder = evidence / 'captures' / name
        result = read_json(folder / 'result.json')
        check(result['schema'] == 'qeq-multirow-profile-capture-v1' and result['status'] == 'validated'
              and result['stage'] == 'solve' and result['solve_path'] == 'control' and result['profile'] == mode
              and result['arm'] == ledger['arm'] == arm and result['solver_settings'] == SETTINGS
              and result['layout'] == {'nrows': 105, 'rows_per_pe': rows, 'width': width, 'height': height}
              and result['physical_endpoint'] is None and result['automatic_retry'] is False
              and result['convergence_claim'] is True, 'Capture result identity differs: ' + name)
        check(result['package_manifest_sha256'] == package_sha
              and result['driver_sha256'] == sha(package / 'run_profile.py')
              and result['reference_solve_sha256'] == sha(parent_package / 'reference_solve.py')
              and result['profile_analysis_sha256'] == sha(package / 'profile_analysis.py')
              and result['input_hashes'] == parent_records[rows]['input_hashes'], 'Capture source/input identity differs')
        for key, filename in (('raw_sha256', 'raw.npz'), ('profile_sha256', 'profile.npz'),
                              ('input_echo_sha256', 'input_echo.npz'), ('postload_sha256', 'postload.json')):
            check(result[key] == sha(folder / filename), 'Capture artifact hash differs: ' + name + '/' + filename)
            if key in ledger:
                check(ledger[key] == result[key], 'Completion ledger hash differs')
        check(ledger['result_sha256'] == sha(folder / 'result.json'), 'Completion result hash differs')
        build = builds[arm]
        check(result['compiled_inventory_sha256'] == build['postload_sha256']
              and result['preload_inventory_sha256'] == build['preload_sha256']
              and result['compiled_params'] == build['params']
              and result['qualification']['qualification_sha256'] == build['qualification_sha256']
              and read_json(folder / 'postload.json') == build['postload'], 'Capture build identity differs')
        raw, echo, profile = npz(folder / 'raw.npz'), npz(folder / 'input_echo.npz'), npz(folder / 'profile.npz')
        parity = compare_science(raw, anchors[rows])
        check_echo(raw, echo, echo_anchors[rows])
        timing = clocks(raw, rows)
        check_recorded_clocks(timing, result['timing_validation'])
        summary = profile_counters(profile, raw, timing, mode == 'on')
        check_recorded_profile(summary, timing, result['profile_validation'])
        raw_by_name[name], profiler_by_name[name], measured[name], summaries[name] = raw, profile, timing, summary
        reports[name] = {'arm': arm, 'raw_sha256': result['raw_sha256'], 'profile_sha256': result['profile_sha256'],
            'result_sha256': sha(folder / 'result.json'), 'science_parity': parity,
            'whole_cycles': timing['whole_cycles'], 'normalized_timing_sha256': digest_json(timing),
            'timing': {key: value for key, value in timing.items() if key not in
                       ('gather_start_common_origin', 'gather_end_common_origin', 'gather_duration_cycles')},
            'profile': summary}
    repeats, arm_cycles = {}, {}
    for arm in ARMS:
        pair = [name for name in RUNS if name.endswith('-' + arm)]
        a, b = pair
        compare_science(raw_by_name[a], raw_by_name[b])
        check(measured[a] == measured[b], 'Normalized whole/gather repeat differs: ' + arm)
        check(summaries[a] == summaries[b], 'Normalized cumulative profile repeat differs: ' + arm)
        for key in PROFILE_KEYS - {'profile_bounds'}:
            bits(profiler_by_name[a][key], profiler_by_name[b][key], 'repeat ' + arm + '/' + key)
        arm_cycles[arm] = measured[a]['whole_cycles']
        repeats[arm] = {'captures': pair, 'cycles': [measured[name]['whole_cycles'] for name in pair],
                        'science_22_fields_equal': True, 'normalized_whole_and_gather_times_equal': True,
                        'cumulative_arrays_equal': True, 'compiled_tree_sha256': builds[arm]['postload_sha256']}
    comparison = compare_costs(arm_cycles, parents)
    return {'schema': 'qeq-multirow-profile-independent-recheck-v1', 'status': 'eight-captures-independently-rechecked',
        'assessment': comparison['assessment'], 'package_root': str(package), 'evidence_root': str(evidence),
        'source_sha256': sha(Path(__file__)), 'package_manifest_sha256': package_sha,
        'retrieval_manifest_sha256': sha(evidence / 'retrieval_manifest.json'),
        'package_archive': package_tar, 'evidence_archive': evidence_tar,
        'contract': contract, 'parent_cycles': {f'r{key}': value for key, value in parents.items()},
        'run_order': list(RUNS), 'all_eight_whole_cycles': [reports[name]['whole_cycles'] for name in RUNS],
        'runs': reports, 'repeatability': repeats, 'comparison': comparison,
        'independence': {'sdk_imported': False, 'solver_imported': False, 'primary_analyzer_imported': False,
                         'chemistry_oracle_rerun': False, 'compiled_elf_memory_reparsed': False,
                         'scientific_check': '22 fields bitwise equal to hash-pinned same-geometry parent and repeat; chemistry oracle is rerun by the separate main analyzer.'},
        'caveats': ['CHO105 frame zero, simulator only, two repeats per arm.',
                    'R1/R3 jointly changes PE count, row ownership, floating-point grouping and mesh topology.',
                    'Collective phase durations include scheduling and rank waiting; no pure network-latency claim.',
                    'Summed-PE fractions are not removable wall-clock ceilings; category maxima are not additive.',
                    'Latest-finishing PE accounting is descriptive, not a causal critical-path proof.',
                    'No overhead subtraction; failed interpretation gates restrict attribution without changing scientific thresholds.']}


def self_test():
    """In-memory checks only; no SDK, fixture files, or output artifacts."""
    checks = 0
    for rows in (1, 3):
        width, height = GEOMETRIES[rows]
        npe = width * height
        def encode(value):
            return [(value // (65536 ** k)) % 65536 for k in range(3)]
        raw = {'time_words': np.zeros((npe, 6), np.uint16), 'time_ref': np.zeros((npe, 3), np.uint16),
               'gather_trace_words': np.zeros((npe, 128, 6), np.uint16),
               'stats': np.tile(np.array(STATS, np.uint32), (npe, 1)),
               'path_audit': np.tile(np.array([0, 46, 46, 0, 0], np.uint32), (npe, 1))}
        profile = {'profile_cycles': np.tile(np.array(CATEGORY_COUNTS, np.uint32), (npe, 1)),
                   'profile_counts': np.tile(np.array(CATEGORY_COUNTS, np.uint32), (npe, 1)),
                   'profile_scalar_phase_cycles': np.tile(np.array(SCALAR_COUNTS, np.uint32), (npe, 1)),
                   'profile_scalar_phase_counts': np.tile(np.array(SCALAR_COUNTS, np.uint32), (npe, 1)),
                   'profile_meta': np.zeros((npe, 8), np.uint32)}
        for rank in range(npe):
            profile['profile_cycles'][rank, 6] += np.uint32(rank)
            duration, reference = 800 + rank, MOD48 - 500
            start = reference + 100 + rank
            raw['time_ref'][rank] = encode(reference + width + height - 2 - rank % width - rank // width)
            raw['time_words'][rank] = encode(start) + encode(start + duration)
            for event in range(46):
                raw['gather_trace_words'][rank, event] = encode(start + 5 + 10 * event) + encode(start + 6 + 10 * event)
            profile['profile_meta'][rank] = [1, 1, 801, 0, 2, duration, *SEQUENCE_HASHES]
        raw['gather_time_words'] = raw['gather_trace_words'][:, 45].copy()
        profile['profile_bounds'] = raw['time_words'].copy()
        timing = clocks(raw, rows)
        check(timing['whole_cycles'] == 800 + 2 * (npe - 1), 'Self-test U48 wrap envelope differs')
        profile_counters(profile, raw, timing, True)
        checks += 1
        off = {key: np.zeros_like(value) for key, value in profile.items()}
        off['profile_meta'][:, 0] = 1
        profile_counters(off, raw, timing, False)
        checks += 1
        for key, column in (('profile_meta', 3), ('profile_counts', 0), ('profile_cycles', 0),
                            ('profile_scalar_phase_cycles', 6), ('profile_scalar_phase_counts', 6),
                            ('profile_meta', 6), ('profile_bounds', 0)):
            bad = {name: value.copy() for name, value in profile.items()}
            bad[key][0, column] += 1
            try:
                profile_counters(bad, raw, timing, True)
            except ValueError:
                checks += 1
            else:
                raise ValueError('Self-test failed to reject ' + key)
        bad_off = {key: value.copy() for key, value in off.items()}
        bad_off['profile_cycles'][0, 0] = 1
        try:
            profile_counters(bad_off, raw, timing, False)
        except ValueError:
            checks += 1
        else:
            raise ValueError('Self-test failed to reject nonzero OFF state')
        shifted = {key: value.copy() for key, value in raw.items()}
        # A new untimed host gap shifts all solve/gather events relative to the
        # reference. One common-origin normalization must remove that gap.
        for key in ('time_words', 'gather_time_words', 'gather_trace_words'):
            view = shifted[key].reshape(npe, -1, 3)
            active = view.shape[1] if key != 'gather_trace_words' else 92
            for rank in range(npe):
                for event in range(active):
                    view[rank, event] = encode(word48(view[rank, event]) + 12345)
        check(clocks(shifted, rows) == timing, 'Self-test host-gap normalization differs')
        checks += 1
        bad_gather = {key: value.copy() for key, value in raw.items()}
        bad_gather['gather_trace_words'][0, 0, 3:] = encode(word48(bad_gather['gather_trace_words'][0, 0, 3:]) + 1)
        try:
            profile_counters(profile, bad_gather, clocks(bad_gather, rows), True)
        except ValueError:
            checks += 1
        else:
            raise ValueError('Self-test failed to reject a mismatched P-gather total')
    costs = compare_costs({'r1-off': 832521, 'r3-off': 988488, 'r1-on': 832521, 'r3-on': 988488}, PARENT_CYCLES)
    check(costs['all_attribution_gates_pass'], 'Zero overhead must pass gates')
    checks += 1
    for rows in (1, 3):
        original = PARENT_CYCLES[rows]
        for extra, expected in ((original // 100, True), (original // 100 + 1, False)):
            candidate = {'r1-off': 832521, 'r3-off': 988488, 'r1-on': 832521, 'r3-on': 988488}
            candidate[f'r{rows}-off'] += extra
            check(compare_costs(candidate, PARENT_CYCLES)['attribution_gates'][f'r{rows}_off_vs_original_within_1_percent'] is expected,
                  'Self-test OFF/original threshold boundary differs')
            checks += 1
    for on, expected in ((1050, True), (1051, False), (950, True), (949, False)):
        candidate = {'r1-off': 1000, 'r3-off': 1000, 'r1-on': on, 'r3-on': 1000}
        check(compare_costs(candidate, PARENT_CYCLES)['attribution_gates']['r1_on_vs_off_within_5_percent'] is expected,
              'Self-test absolute ON/OFF threshold boundary differs')
        checks += 1
    for on3, expected in ((1020, True), (1021, False), (980, True), (979, False)):
        candidate = {'r1-off': 1000, 'r3-off': 1000, 'r1-on': 1000, 'r3-on': on3}
        check(compare_costs(candidate, PARENT_CYCLES)['attribution_gates']['cross_geometry_slowdown_shift_within_2_percentage_points'] is expected,
              'Self-test absolute 2pp threshold boundary differs')
        checks += 1
    return {'status': 'passed', 'checks': checks, 'files_created': 0, 'external_modules_imported': ['numpy']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path)
    parser.add_argument('--evidence', type=Path)
    parser.add_argument('--output', type=Path, help='Fresh JSON file outside both input trees')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        check(not any((args.package, args.evidence, args.output)), 'Self-test does not take input/output paths')
        print(json.dumps(self_test(), sort_keys=True))
        return
    check(all((args.package, args.evidence, args.output)), 'Require --package, --evidence and --output')
    package, evidence = args.package.resolve(strict=True), args.evidence.resolve(strict=True)
    output = args.output.resolve()
    check(not output.exists() and not output.is_symlink(), 'Output already exists; no overwrite')
    check(package != output and evidence != output and package not in output.parents and evidence not in output.parents,
          'Output must be outside both input trees')
    check(output.parent.is_dir(), 'Output parent directory must already exist')
    report = audit(package, evidence)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'status': report['status'], 'assessment': report['assessment'],
                      'all_eight_whole_cycles': report['all_eight_whole_cycles'],
                      'comparison': report['comparison'], 'output': str(output), 'output_sha256': sha(output)}, indent=2))


if __name__ == '__main__':
    main()
