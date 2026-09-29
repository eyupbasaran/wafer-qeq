"""Fourteen frozen arithmetic probes only. No iterative solver or native emulation."""
import time
START_WALL = time.perf_counter()
import os
for _name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_name] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import traceback
import numpy as np
from scipy import sparse
from model import RaggedRows, BlockedRows, online32, project2, norm32, require, same_bits

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
RESIDENT = PARENT/'resident_fp32_stopping_v1'
STEPS = [16, 32, 48, 52, 55, 57, 58]
CUTOFF = datetime(2026, 9, 10, 4, 30, tzinfo=timezone.utc)
CAP = 30.0
RESIDENT_WALL = 230.1512983
RESIDENT_CPU = 229.890625
PINS = {
 'execution_contract': (HERE/'EXECUTION_CONTRACT.md', 'b8118dbb0031a4e777b5565a55c6320ba522bdf0f85b44588ddd4815e8f9a6cb'),
 'plan': (PARENT/'native_checkpoint_association_plan_v1/PLAN.md', 'c35c2638f57e855ffc8ca05ca87f6dccf65ac43b58e10d5d85a5853723705455'),
 'matrix': (RESIDENT/'preparation-v1/solver-only/h32_csr.npz', '824d251cf7d32de89a8e72a0c28b7335859d893336abb515f121e569cca1bce7'),
 'bundle': (RESIDENT/'preparation-v1/solver-only/manifest.json', '8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3'),
 'inputs': (RESIDENT/'preparation-v1/solver-only/solver-inputs.npz', '6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'),
 'batch': (RESIDENT/'batch-v1/batch.json', 'b644e1de8ca857af2448fb0e2fa18bcf0727cbfed0b0269fa688542a8a15dbcf'),
 'case': (RESIDENT/'batch-v1/jacobi_pairwise_checkpoint/result.json', '783afe251722212530d55ce58adc3511e6a53f7de020b9cf1f9c8df8d5168439'),
 'vectors': (RESIDENT/'batch-v1/jacobi_pairwise_checkpoint/vectors.npz', 'b936d8a23ebce9ed1a5bdd3d458a49c7fc38c3379706ed69e741f1b085578b62'),
 'prior_audit': (RESIDENT/'review/actual-audit-v1/result.json', 'c1d3484010d25e7fccba2630f8765ef13edd7bd561f1e235e925aca7c54094fe'),
 'reference': (PARENT/'fp32_projected_stability_v1/preparation-v1/arrays.npz', 'fedcad89360869545834ecddb446490e1d069d6984b32f96868bbaa918b56c36'),
 'reference_gate': (PARENT/'fp32_projected_stability_v1/preparation-v1/result.json', '97ef3d3e3b2031d24da677e7a76dd144f0f84a9c6c7a67b23726b108f901c9c1'),
}


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for part in iter(lambda: f.read(1 << 20), b''):
            h.update(part)
    return h.hexdigest()


def write_json(path, value):
    with open(path, 'x', encoding='utf-8') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')


def write_npz(path, **arrays):
    with open(path, 'xb') as f:
        np.savez(f, **arrays)


def rss_bytes():
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
                (k, ctypes.c_size_t) for k in ('PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage',
                'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage',
                'PagefileUsage', 'PeakPagefileUsage')]
        c = Counters()
        c.cb = ctypes.sizeof(c)
        fn = ctypes.windll.psapi.GetProcessMemoryInfo
        fn.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        require(fn(wintypes.HANDLE(-1), ctypes.byref(c), c.cb) != 0, 'RSS inspection')
        return int(c.WorkingSetSize)
    import resource
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024


class Guard:
    def __init__(self, prior_wall, prior_cpu, output, *, wall=time.perf_counter, cpu=time.process_time,
                 now=lambda: datetime.now(timezone.utc), memory=rss_bytes, origin=START_WALL):
        require(all(type(v) in (int, float) and math.isfinite(v) and 0 <= v < CAP
                    for v in (prior_wall, prior_cpu)), 'Finite nonnegative prior aggregate below cap')
        self.prior_wall, self.prior_cpu = float(prior_wall), float(prior_cpu)
        self.output, self.wall, self.cpu, self.now, self.memory, self.origin = Path(output), wall, cpu, now, memory, origin
        self.initial_rss = memory()
        self.peak_rss = self.initial_rss
        self.calls = 0
        self.check()

    def receipt(self):
        active = max(0.0, self.wall()-self.origin)
        cpu = self.cpu()  # All process CPU including imports; no import-time reset.
        return dict(prior_wall_seconds=self.prior_wall, prior_cpu_seconds=self.prior_cpu,
                    new_active_wall_seconds=active, new_process_cpu_seconds=cpu,
                    aggregate_wall_seconds=self.prior_wall+active, aggregate_cpu_seconds=self.prior_cpu+cpu,
                    resident_remaining_wall_seconds=RESIDENT_WALL-self.prior_wall-active,
                    resident_remaining_cpu_seconds=RESIDENT_CPU-self.prior_cpu-cpu,
                    cap_seconds=CAP, sampled_peak_rss_bytes=self.peak_rss,
                    sampled_additional_rss_bytes=max(0, self.peak_rss-self.initial_rss), checks=self.calls,
                    cutoff_utc=CUTOFF.isoformat())

    def check(self):
        self.calls += 1
        r = self.receipt()
        if self.now() >= CUTOFF:
            raise TimeoutError('04:30 UTC cutoff reached')
        if (r['aggregate_wall_seconds'] >= CAP or r['aggregate_cpu_seconds'] >= CAP or
            r['resident_remaining_wall_seconds'] <= 0 or r['resident_remaining_cpu_seconds'] <= 0):
            raise TimeoutError('Frozen aggregate CPU/wall budget exhausted')
        self.peak_rss = max(self.peak_rss, self.memory())
        if self.peak_rss >= 2 << 30:
            raise MemoryError('Sampled RSS hard ceiling')
        if self.output.exists() and sum(p.stat().st_size for p in self.output.rglob('*') if p.is_file()) >= 2 << 30:
            raise MemoryError('Output byte ceiling')


def authenticate(guard):
    result = {}
    for name, (path, expected) in PINS.items():
        guard.check()
        actual = sha(path)
        require(actual == expected, 'Source hash mismatch: '+name)
        result[name] = dict(path=str(path), sha256=actual, bytes=path.stat().st_size)
    return result


def evaluate(output, prior_wall, prior_cpu):
    output = Path(output)
    guard = Guard(prior_wall, prior_cpu, output)
    output.mkdir(parents=True, exist_ok=False)
    counts, records = Counter(), []
    try:
        sources = authenticate(guard)
        write_json(output/'intent.json', dict(status='ENTERED_ONCE', sources=sources, steps=STEPS,
            production_H_evaluations=14, independent_audit_H_equivalents=14,
            source_files={n: sha(HERE/n) for n in ('model.py', 'evaluate.py')}, budget=guard.receipt()))
        prior = json.loads(PINS['case'][0].read_text(encoding='utf-8'))
        audit = json.loads(PINS['prior_audit'][0].read_text(encoding='utf-8'))
        batch = json.loads(PINS['batch'][0].read_text(encoding='utf-8'))
        require(prior['status'] == 'ONLINE_CANDIDATE_RETURNED' and prior['case_id'] == 'jacobi_pairwise_checkpoint', 'Prior case status')
        require([c['step'] for c in prior['checkpoints']] == STEPS, 'Exactly seven fixed checkpoints')
        require(batch['status'] == 'COMPLETE_TWO_RESIDENT_STOPPING_CONTROLS', 'Prior completed batch')
        require(audit['status'] == 'PASS_INDEPENDENT_RESIDENT_FP32_SAVED_AUDIT', 'Prior independent audit')
        old_quality = next(c for c in audit['cases'] if c['case_id'] == 'jacobi_pairwise_checkpoint')
        require(old_quality['first_online_step'] == 58 and old_quality['status'] == 'PASS_INDEPENDENT_COMPLETE_TRACE', 'Audited source return')
        H = sparse.load_npz(PINS['matrix'][0])
        require(H.shape == (3000, 3000) and H.nnz == 1259866, 'Frozen H32 shape and structure')
        with np.load(PINS['inputs'][0], allow_pickle=False) as z:
            chi = z['chi'].copy()
        keys = ('Hq32', 'g32', 'r_fresh32', 'eta32', 'charge_sum32', 'charge_l1_32', 'xi32')
        with np.load(PINS['vectors'][0], allow_pickle=False) as z:
            qs = z['checkpoint_q_after'].copy()
            saved = {key: z['checkpoint_'+key].copy() for key in keys}
            den = z['denominator'].copy()
            require(same_bits(z['last_q'], qs[-1]), 'Saved postprojection final q identity')
        require(qs.dtype == chi.dtype == np.float32 and qs.shape == (7, 3000) and chi.shape == (3000,), 'Source vectors')
        require(np.isfinite(qs).all() and np.isfinite(chi).all(), 'Finite source vectors')
        for key, value in saved.items():
            shape = (7, 3000) if key in ('Hq32', 'g32', 'r_fresh32') else (7,)
            require(value.dtype == np.float32 and value.shape == shape and np.isfinite(value).all(), 'Saved shape/type: '+key)
        expected_den = np.asarray(norm32(np.negative(project2(chi), dtype=np.float32)))
        require(same_bits(expected_den, den), 'Exact preserved denominator')
        guard.check()
        full = RaggedRows(H)
        blocked = BlockedRows(H, guard=guard.check)
        local_tree_bytes = np.asarray([b.widths.reshape(25, 120).sum(axis=1)*4 for b in blocked.blocks]).T
        inventory = dict(full=full.stats, blocked=blocked.stats, local_tree_storage_per_pe_bytes=local_tree_bytes.tolist(),
            local_tree_storage_max_bytes=int(local_tree_bytes.max()), local_tree_storage_median_bytes=float(np.median(local_tree_bytes)),
            one_local_row_scratch_max_bytes=4*blocked.stats['maximum_local_tree_width'], resident_75_x_values_bytes=300,
            final_three_rows_40_partials_bytes=480, padded_three_rows_64_partials_bytes=768,
            storage_claim='Array components only. Ordered local access differs from current three-value trains; no complete compiled fit proof.')
        write_json(output/'inventory.json', inventory)
        for i, step in enumerate(STEPS):
            guard.check()
            q = qs[i]
            counts['production_full_H_attempts'] += 1
            fh = full.apply(q)
            counts['production_full_H_completed'] += 1
            counts['full_active_products_completed'] += H.nnz
            counts['full_tree_additions_completed'] += full.stats['tree_additions']
            fa, fm = online32(fh, chi, q, den)
            for key in keys:
                require(same_bits(fa[key], np.asarray(saved[key][i])), 'Full-row evidence mismatch: '+str(step)+'/'+key)
            require(fm['candidate'] == prior['checkpoints'][i]['online_candidate'], 'Prior online decision mismatch')
            guard.check()
            counts['production_blocked_H_attempts'] += 1
            bh, partials = blocked.apply(q, counts=counts, guard=guard.check)
            counts['production_blocked_H_completed'] += 1
            ba, bm = online32(bh, chi, q, den)
            counts['online_policy_evaluations'] += 2
            record = dict(step=step, full=fm, blocked=bm, decision_changed=fm['candidate'] != bm['candidate'],
                Hq_difference_max=float(np.max(np.abs(fh.astype('f8')-bh.astype('f8')))),
                Hq_difference_l2=float(np.linalg.norm(fh.astype('f8')-bh.astype('f8'))),
                residual_difference_l2=float(np.linalg.norm(fa['r_fresh32'].astype('f8')-ba['r_fresh32'].astype('f8'))))
            path = output/f'checkpoint-{step:03d}.npz'
            guard.check()
            write_npz(path, q_after=q, block_partials=partials,
                **{'full_'+k:v for k,v in fa.items()}, **{'blocked_'+k:v for k,v in ba.items()})
            record.update(arrays_file=path.name, arrays_sha256=sha(path), counts_after=dict(counts))
            records.append(record)
            write_json(output/f'checkpoint-{step:03d}.json', record)
        require(counts['production_full_H_completed'] == counts['production_blocked_H_completed'] == 7, 'Exactly14 production evaluations')
        # No producer H64 evaluation or reference values loaded into arithmetic;
        # reference files are hashed for custody only. The independent auditor
        # has a prospectively separate ledger: seven blocked and seven canonical products.
        sources_after = authenticate(guard)
        require(sources_after == sources, 'Before/after source custody')
        passed = records[-1]['blocked']['candidate']
        status = 'PASS_BLOCKED_ASSOCIATION_FEASIBILITY' if passed else 'BLOCKED_ASSOCIATION_GATE_NOT_MET'
        result = dict(status=status, scope='Fixed saved-state host association probes; no native emulator, solver continuation or device inference.',
            sources=sources, steps=STEPS, records=records,
            previous_audited_quality_scalars=old_quality['checkpoint_quality'], counts=dict(counts),
            practical_gate_pass=passed, full_row_all_saved_bits_match=True, all_blocked_values_finite=True,
            budget=guard.receipt(), independent_audit_status='PENDING_SEPARATE_REVIEW',
            caveats=['True quality is a property of unchanged q, not changed by the association.',
                'Passing the last saved q does not prove a future blocked solver converges in58 updates.',
                'Old absolute neutrality1e-10 remains separate from the scaled gate.',
                'The deterministic two-level model is not the native arrival-order implementation.'])
        guard.check()
        write_json(output/'result.json', result)
        guard.check()
        write_json(output/'final-receipt.json', dict(status='EVALUATION_RETURN_READY',
            result_sha256=sha(output/'result.json'), budget=guard.receipt()))
        return result
    except BaseException as exc:
        write_json(output/'failure.json', dict(status='STOPPED_IMPLEMENTATION_CUSTODY_OR_RESOURCE_FAILURE',
            exception_type=type(exc).__name__, exception=repr(exc), traceback=traceback.format_exc(),
            records=records, counts=dict(counts), budget=guard.receipt()))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--prior-wall', type=float, required=True)
    parser.add_argument('--prior-cpu', type=float, required=True)
    args = parser.parse_args()
    evaluate(args.output, args.prior_wall, args.prior_cpu)
