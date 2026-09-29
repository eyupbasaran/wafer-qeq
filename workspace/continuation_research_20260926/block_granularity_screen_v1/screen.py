"""Host-only structural screen of six fixed halo transfer granularities.

No solver, performance prediction, CSL change, compiler, SDK or network use.
"""
import os
for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import time
import numpy as np

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
FIXTURE = WINDOW / 'operator_harness_v1/fixture-v1/initialization.npz'
PREPARE = WINDOW / 'operator_harness_v1/prepare.py'
FIXTURE_SHA = 'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'
PREPARE_SHA = '146d3bb658d719b1bf91d220d9c4a609e4458c591dff990dfdef71e60772c17f'
GRANULARITIES = (1, 3, 6, 12, 30, 120)


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def save(path, obj):
    with Path(path).open('x', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, indent=2, sort_keys=True, allow_nan=False)
        f.write('\n')


def expand_blocks(a, width):
    need(a.dtype == np.dtype(bool) and a.shape[-1] % width == 0, 'Aligned blocks')
    return np.repeat(a.reshape(*a.shape[:-1], -1, width).any(axis=-1), width, axis=-1)


def pack(a):
    padded = np.pad(a.astype('u1'), ((0, 0), (0, 0), (0, 8)))
    return np.packbits(padded, axis=-1, bitorder='little').view('<u4').copy()


def reconstruct_far(local):
    """Independent cumulative-demand construction, no schedule/action import."""
    far = np.zeros((1000, 26, 120), dtype=bool)
    for x in range(40):
        owners = np.arange(x, 1000, 40)
        for sy in range(25):
            block = local[owners, sy]
            prefix = np.logical_or.accumulate(block, axis=0)
            suffix = np.logical_or.accumulate(block[::-1], axis=0)[::-1]
            for y, owner in enumerate(owners):
                if sy <= y and y < 24:
                    far[owner, sy] = suffix[y + 1]
                elif sy > y and y > 0:
                    far[owner, sy] = prefix[y - 1]
                if sy == y and y > 0:
                    far[owner, 25] = prefix[y - 1]
    return far


def check_edges(local, far):
    checked = 0
    for owner in range(1000):
        y, x = divmod(owner, 40)
        for sy in range(25):
            if sy == y:
                continue
            upstream = owner - 40 if sy < y else owner + 40
            index = 25 if sy == y + 1 else sy
            # The upstream source's initial north packet uses slot 25.
            expected = local[owner, sy] | far[owner, sy]
            need(np.array_equal(far[upstream, index], expected), 'Reciprocal ordered edge demand')
            checked += 1
    return checked


def self_test():
    a = np.zeros((2, 12), dtype=bool)
    a[0, 2] = True
    a[1, 9] = True
    need(np.array_equal(expand_blocks(a, 1), a), 'Unit identity')
    b = expand_blocks(a, 3)
    need(np.array_equal(np.flatnonzero(b[0]), [0, 1, 2]), 'First owner block')
    need(np.array_equal(np.flatnonzero(b[1]), [9, 10, 11]), 'Last owner block')
    need(np.all(b | ~a), 'Demand superset')
    need(np.array_equal(expand_blocks(b, 3), b), 'Idempotent coarsening')
    need(np.array_equal(expand_blocks(a | a[::-1], 3), b | b[::-1]), 'Union commutation')
    return 6


def run(output):
    started = time.monotonic()
    output = Path(output).resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh direct output')
    raw = FIXTURE.read_bytes()
    source = PREPARE.read_bytes()
    need(digest(raw) == FIXTURE_SHA and digest(source) == PREPARE_SHA, 'Frozen inputs')
    output.mkdir()
    save(output / 'intent.json', dict(granularities=list(GRANULARITIES),
        fixture_sha256=FIXTURE_SHA, helper_sha256=PREPARE_SHA,
        screen_sha256=digest(Path(__file__).read_bytes()), wall_seconds=120,
        scope='Structural host-only; no timing, solver, native or fit claim'))
    try:
        tests = self_test()
        spec = importlib.util.spec_from_file_location('frozen_prepare', PREPARE)
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        with np.load(io.BytesIO(raw), allow_pickle=False) as z:
            data = {k: z[k].copy() for k in z.files}
        original = helper.decoded_masks(data['local_masks'])
        original_far = helper.decoded_masks(data['farther_masks'])
        original_capacity = int(np.diff(data['owner_descriptor_base']).max())
        cases = []
        for granularity in GRANULARITIES:
            need(time.monotonic() - started < 110, 'Cooperative deadline')
            local = expand_blocks(original, granularity)
            far = expand_blocks(original_far, granularity)
            need(np.array_equal(far, reconstruct_far(local)), 'Coarsening equals fresh demand schedule')
            edges = check_edges(local, far)
            local_words, far_words = pack(local), pack(far)
            prefix = np.concatenate((np.zeros((1000, 1), dtype='u4'),
                np.cumsum(local.sum(axis=2), axis=1, dtype='u4')), axis=1)
            descriptors, copy_words = [], []
            for owner in range(1000):
                groups = helper.group_maps(local_words[owner], far_words[owner], prefix[owner], owner)
                programs = [helper.encode_group(pairs) for pairs in groups]
                descriptors.append(sum(map(len, programs)))
                copy_words.append(sum(map(len, groups)))
                # Every actual matrix reference remains present and ordered.
                nnz = int(data['csr_rowptr'][owner, -1])
                cols = data['csr_columns_global'][owner, :nnz]
                gids = np.flatnonzero(local[owner].reshape(-1))
                positions = np.searchsorted(gids, cols)
                need(np.all(positions < len(gids)) and np.array_equal(gids[positions], cols), 'Every CSR column preserved')
                if granularity == 1:
                    lo, hi = data['owner_descriptor_base'][owner:owner + 2]
                    actual = np.asarray([r for p in programs for r in p], dtype='<u2').reshape(-1, 3)
                    need(np.array_equal(actual, data['descriptors'][int(lo):int(hi)]), 'All retained unit descriptors reproduced')
            outgoing = far.sum(axis=2)
            slots = prefix[:, -1].astype('i8')
            capacity = max(descriptors)
            declared = 4 * slots + 4 * ((slots + 31) // 32) + 6 * capacity
            old_slots = data['compact_slots'].astype('i8')
            old_declared = 4 * old_slots + 4 * ((old_slots + 31) // 32) + 6 * original_capacity
            payload = 117000 + int(outgoing.sum())
            headers = int(np.count_nonzero(outgoing))
            if granularity == 1:
                need(np.array_equal(local_words, data['local_masks']) and np.array_equal(far_words, data['farther_masks']), 'Original masks')
                need(np.array_equal(outgoing, data['outgoing_counts']) and np.array_equal(prefix, data['local_rank_prefix']), 'Original counts/ranks')
                need(capacity == 203 and slots.max() == 681 and slots.sum() == 523380, 'Retained denominator')
            cases.append(dict(granularity_words=granularity,
                payload_link_words=payload, header_link_words=headers, total_link_words=payload + headers,
                exact_dense_payload_words=3000 * 999, reciprocal_edges_checked=edges,
                compact_slots_min=int(slots.min()), compact_slots_max=int(slots.max()),
                compact_slots_total=int(slots.sum()), descriptor_capacity=capacity,
                descriptors_total=sum(descriptors), local_copy_words_total=sum(copy_words),
                declared_variable_arrays_delta_min_bytes=int((declared - old_declared).min()),
                declared_variable_arrays_delta_max_bytes=int((declared - old_declared).max()),
                all_csr_columns_preserved=1259670, native_cycles_predicted=False,
                compiled_fit=False, dynamic_checks_removed=False))
        need(digest(FIXTURE.read_bytes()) == FIXTURE_SHA and digest(PREPARE.read_bytes()) == PREPARE_SHA, 'Inputs unchanged')
        result = dict(status='PASS_HOST_STRUCTURAL_SCREEN_ONLY', cases=cases,
            tests_passed=tests, elapsed_seconds=time.monotonic() - started,
            caveat='Descriptor counts and traffic are structural work, not measured cycles. Per-word validation remains.')
        save(output / 'result.json', result)
        print(json.dumps(result, indent=2))
    except Exception as exc:
        save(output / 'failure.json', dict(status='FAIL', error=repr(exc)))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)
