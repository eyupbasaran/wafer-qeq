"""Local descriptive PE-level diagnosis of the accepted checked pair only."""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
AUDIT_SHA = 'f8060dc377df874392a925b5e81c5197db1b240e293930e0da7e9b7c0ff92cf6'
CLOCK_SHA = '0dd6a44b71847399918825c7533ca05be32788e49744151e258e51c620fc735b'
INITIALIZER_SHA = 'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'
PAIR_SHA = '531d9aa838cc55084d6e49231c6e4aa9d3e67106cd6f5176925eb5fa4b09025f'


def need(value, message):
    if not value:
        raise ValueError(message)


def identity(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular evidence ' + str(path))
    raw = path.read_bytes()
    return dict(path=str(path.resolve()), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def load(path, name, sha):
    need(identity(path)['sha256'] == sha, 'Pinned helper ' + name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def summary(values):
    values = np.asarray(values, dtype=np.float64)
    need(values.shape == (1000,) and np.isfinite(values).all(), 'All 1000 finite observations')
    return dict(minimum=float(values.min()), p10=float(np.percentile(values, 10)),
                median=float(np.median(values)), p90=float(np.percentile(values, 90)),
                maximum=float(values.max()), root999=float(values[999]),
                owners_at_maximum=np.flatnonzero(values == values.max()).tolist())


def association(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    need(x.shape == y.shape == (1000,) and np.isfinite(x).all() and np.isfinite(y).all(), 'Full-owner association')
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        return dict(pearson=None, spearman=None, reason='Constant field')
    return dict(pearson=float(np.corrcoef(x, y)[0, 1]), spearman=float(spearmanr(x, y).statistic))


def run(output):
    output = Path(output).resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh confined diagnostic output')
    output.mkdir()
    sys.path.insert(0, str(WINDOW / 'operator_harness_v2'))
    audit = load(WINDOW / 'audit_matched_pair_v1.py', 'diagnostic_outer_pair_audit', AUDIT_SHA)
    clock = load(WINDOW / 'independent_review_v1/cost_summary.py', 'diagnostic_clock', CLOCK_SHA)
    old = WINDOW / 'matched-native-pair-v1.json'
    need(identity(old)['sha256'] == PAIR_SHA, 'Exact previously accepted old pair')
    # Actual closed inventory, numerical, SDK terminal and actual ACK checks.
    with contextlib.redirect_stdout(io.StringIO()) as transcript:
        audit.main(output / 'replayed-pair.json')
    replay = json.loads((output / 'replayed-pair.json').read_text())
    need(replay['status'] == 'PASS_MATCHED_NATIVE_SIMULATOR_TWO_H_PAIR', 'Complete native pair replay')
    original = json.loads(old.read_text())
    need(replay == original, 'Replayed pair is exactly the original accepted result')
    source = WINDOW / 'operator_harness_v1/fixture-v1/initialization.npz'
    need(identity(source)['sha256'] == INITIALIZER_SHA, 'Exact original all-owner fixture')
    with np.load(source, allow_pickle=False) as archive:
        arrays = {key: archive[key].copy() for key in archive.files}
    terms = arrays['csr_rowptr'][:, 3].astype(np.int64)
    need(terms.shape == (1000,) and terms.sum() == 1259670, 'Term-count owner join')
    features = {
        'csr_terms': terms,
        'compact_words': arrays['compact_slots'].astype(np.int64),
        'descriptor_count': np.diff(arrays['owner_descriptor_base']).astype(np.int64),
        'planned_incoming_words': arrays['incoming_counts'].sum(axis=1, dtype=np.int64),
        'planned_outgoing_words': arrays['outgoing_counts'].sum(axis=1, dtype=np.int64),
        'mesh_x': np.arange(1000) % 40,
        'mesh_y': np.arange(1000) // 40,
    }
    need(features['descriptor_count'].sum() == 139830, 'Descriptor denominator')
    need(features['compact_words'].sum() == 523380, 'Compact denominator')
    features['mesh_distance_to_root'] = 39 - features['mesh_x'] + 24 - features['mesh_y']
    phases, captures, root = {}, {}, {}
    adjacent = dict(setup=(0, 3), H1_distribution=(3, 4), H1_rows=(4, 5),
                    H1_completion=(5, 6), H2_distribution=(6, 7), H2_rows=(7, 8), H2_completion=(8, 9))
    for arm in ('dense', 'sparse'):
        path = WINDOW / (arm + '_natural_runtime_v1/retrieval-v1/retrieved/output/capture.npz')
        captures[arm] = identity(path)
        with np.load(path, allow_pickle=False) as archive:
            ticks = clock.decode(archive['final_time_words'])
            root[arm] = clock.common_root_span(archive['final_root_time'])['cycles']
        phases[arm] = {name: clock.duration(ticks, *span).astype(np.int64) for name, span in adjacent.items()}
        total = clock.duration(ticks, 0, 9).astype(np.int64)
        need(np.array_equal(sum(phases[arm].values()), total), 'Local telescoping ' + arm)
        phases[arm]['local_complete'] = total
        phases[arm]['mean_rows'] = (phases[arm]['H1_rows'] + phases[arm]['H2_rows']) / 2
        phases[arm]['mean_distribution'] = (phases[arm]['H1_distribution'] + phases[arm]['H2_distribution']) / 2
        phases[arm]['row_cycles_per_term'] = phases[arm]['mean_rows'] / terms
    need(root == dict(dense=877803, sparse=2084214), 'Reproduced common-root headline')
    paired = {}
    for name in ('mean_rows', 'mean_distribution', 'local_complete', 'setup'):
        a, b = phases['dense'][name], phases['sparse'][name]
        paired[name] = dict(sparse_minus_dense=summary(b-a), sparse_over_dense=summary(b/a),
                            owners_sparse_slower=int(np.count_nonzero(b>a)),
                            owners_equal=int(np.count_nonzero(b==a)))
    correlations = {arm: {metric: {name: association(value, phases[arm][metric])
                    for name, value in features.items()}
                    for metric in ('setup', 'mean_rows', 'mean_distribution', 'row_cycles_per_term')}
                    for arm in ('dense', 'sparse')}
    decomposition = {name: dict(dense=int(phases['dense'][name][999]),
                      sparse=int(phases['sparse'][name][999]),
                      delta=int(phases['sparse'][name][999]-phases['dense'][name][999]))
                     for name in adjacent}
    delta_total = sum(item['delta'] for item in decomposition.values())
    need(delta_total == int(phases['sparse']['local_complete'][999] - phases['dense']['local_complete'][999]),
         'Same-root local phase delta reconciliation')
    result = dict(status='PASS_DESCRIPTIVE_CHECKED_PAIR_OWNER_DIAGNOSTIC',
        observed_units=1000, observations_per_arm=1, independent_repeated_trials=0,
        root_common_cycles=root, root_local_phase_decomposition=decomposition,
        root_local_total_delta=delta_total, features={name: summary(value) for name, value in features.items()},
        phases={arm: {name: summary(value) for name, value in fields.items()} for arm, fields in phases.items()},
        matched_owner_differences=paired, descriptive_correlations=correlations,
        limitations=['No cross-PE absolute timestamps were subtracted.',
          'PEs communicate; correlation observations are not IID and no p-values are supplied.',
          'Distribution includes checks, reset, packing and synchronization, not network alone.',
          'Per-PE phase maxima cannot be summed into an observed total.',
          'Two changing inputs are not performance repetitions.',
          'No causal attribution, new-policy result, production-baseline or publication claim.'],
        sources=dict(original_pair=identity(old), replayed_pair=identity(output/'replayed-pair.json'),
                     initializer=identity(source), captures=captures,
                     audit=identity(WINDOW/'audit_matched_pair_v1.py'),
                     clock=identity(WINDOW/'independent_review_v1/cost_summary.py')),
        source=identity(__file__))
    with (output/'result.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    np.savez_compressed(output/'owner-data.npz', **features,
        **{arm+'__'+name: value for arm, fields in phases.items() for name, value in fields.items()})
    with (output/'replayed-audit.stdout.txt').open('x', encoding='utf8') as stream:
        stream.write(transcript.getvalue())
    print(json.dumps(dict(status=result['status'], root_common_cycles=root,
        row_penalty_owners=paired['mean_rows']['owners_sparse_slower'],
        median_row_ratio=paired['mean_rows']['sparse_over_dense']['median'],
        root_local_phase_decomposition=decomposition), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)
