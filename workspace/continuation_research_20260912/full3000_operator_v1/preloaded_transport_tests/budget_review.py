"""Read-only estimates from existing host logs and frozen input counts.

This does not execute the SDK, a numerical operator, a compiler, or SSH.
The extrapolations are planning scenarios, not runtime or performance results.
"""
import datetime
import hashlib
import json
from pathlib import Path
import statistics
import numpy as np

BASE = Path(__file__).resolve().parents[1]
WORKSPACE = BASE.parents[1]
SMALL = WORKSPACE / 'continuation_research_20260911/native_kahan_hq_v2'


def identity(path):
    raw = path.read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def stamp(value):
    return datetime.datetime.fromisoformat(value['utc'])


def events(path):
    values = []
    for line in path.read_text().splitlines():
        if line.startswith('{'):
            value = json.loads(line)
            if 'utc' in value:
                values.append(value)
    return values


def counts(path):
    with np.load(path, allow_pickle=False) as archive:
        array = archive['input_local_nnz'].astype('i8')[..., 0]
        return dict(shape=list(array.shape), total=int(array.sum()),
                    minimum_per_pe=int(array.min()), maximum_per_pe=int(array.max()),
                    row_band_products=array.sum(axis=1).tolist(),
                    maximum_row_band_products=int(array.sum(axis=1).max()))


def main():
    path = SMALL / 'device-evidence-v1/logs/runtime.stderr'
    e = events(path)
    durations = []
    for i, value in enumerate(e):
        if value.get('host_stage') == 'entrypoint_begin':
            stop = next(x for x in e[i+1:] if x.get('host_stage') == 'd2h_end')
            assert stop['field'] == 'run_config'
            durations.append((stamp(stop) - stamp(value)).total_seconds())
    assert len(durations) == 6
    small_array = SMALL / 'host/evidence-v1/arrays.npz'
    large_array = BASE / 'input-v1/arrays.npz'
    assert identity(small_array)['sha256'] == '437c7a61f8e975e0d5d4b37f73ac4b47177e73fb2c9ca5751f0460e482e6a4ff'
    assert identity(large_array)['sha256'] == '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
    old, new = counts(small_array), counts(large_array)
    ratio = new['total'] / old['total']
    band_ratio = new['maximum_row_band_products'] / old['maximum_row_band_products']
    median = statistics.median(durations)
    io_path = BASE / 'io-diagnostic-v1/retrieved/logs/runtime.stderr'
    ioe = events(io_path)
    first = next(x for x in ioe if x.get('stage') == 'h2d_begin' and x.get('label') == 'matrix-prefix16')
    last = next(x for x in ioe if x.get('stage') == 'd2h_end' and x.get('label') == 'matrix-prefix16')
    io_seconds = (stamp(last) - stamp(first)).total_seconds()
    linear_io = io_seconds * 1366000 / 32000
    report = dict(scope='Planning scenarios from existing observations; no new scientific execution',
          input_counts=dict(native192=old, full3000=new),
          observed_native192_launch_to_first_readback_seconds=durations,
          observed_native192_median_seconds=median,
          aggregate_product_ratio=ratio, longest_serial_row_band_product_ratio=band_ratio,
          observed_32000_word_io_seconds=io_seconds,
          scenarios=dict(linear_io_only_seconds=linear_io,
                         two_kahan_calls_if_constant_aggregate_products_per_wall_second=2 * median * ratio,
                         io_plus_two_kahan_constant_aggregate_work_seconds=linear_io + 2 * median * ratio,
                         two_kahan_calls_if_only_critical_row_band_scales=2 * median * band_ratio),
          recommended_prospective_runtime_bound_seconds=21600,
          rationale='Six hours gives margin above the roughly four-hour aggregate-work scenario; it is not a completion guarantee.',
          limitations=['Launch-to-first-readback includes queued compute, wrappers, and a small D2H; it is not pure kernel wall time.',
                       'Simulator wall time does not scale reliably with either hardware cycle count or total products.',
                       'The full build has more PEs, more sparse work, larger packets, and longer serial carry paths.',
                       'Ordinary calls, setup/teardown, per-command overhead, and altered simulator scheduling remain unmodeled.'],
          sources={str(p):identity(p) for p in (path, io_path, small_array, large_array)})
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
