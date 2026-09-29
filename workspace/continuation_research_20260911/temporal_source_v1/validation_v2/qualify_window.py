"""One bounded saved-only complete temporal source qualification; no solves."""
import time
START = time.perf_counter()
import argparse
import ctypes
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import traceback
import numpy as np
from scipy import sparse
import kernel
import sparse_validation as sv
from source_state import parse_states
from source_history import STEPS, OBSERVATIONS, parse_history
from audit_source import load_inventory

HERE = Path(__file__).resolve().parent
SOURCE_PINS = {
    'kernel.py': '7471c5cf4053cffca7601ed0b1070cbb2d98a120cfafb512cf26773aebe521cb',
    'sparse_validation.py': 'd058f9d17c8dff3a0838a5812747526aa53830ab4d9559b6b112498a9e30fe73',
    'source_history.py': 'ec30f220d31e8fe06e4ff9ad70b333c9a66265aff6893aa2a07021066edbd913',
    'source_state.py': 'e3491053d28afa1432dbc9a7c260102795e9b4772e7111e90e116b788e198de6',
    'audit_source.py': '4275e7d6bcb2205eabebd0fb3810c399086b9e22721bab6c41433e179dee9324',
}
FF_SHA = '526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1'
RSS_CAP = 2 * 1024**3
OUTPUT_CAP = 1024**3


def need(value, message):
    if not bool(value):
        raise ValueError(message)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def regular(path):
    p = Path(path)
    need(not p.is_symlink() and stat.S_ISREG(p.lstat().st_mode), 'regular non-symlink input')
    return p


def save(path, value):
    with Path(path).open('x', encoding='utf8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def output_bytes(path):
    total = 0
    for item in Path(path).rglob('*'):
        st = item.lstat()
        need(not item.is_symlink(), 'output symlink')
        if stat.S_ISREG(st.st_mode):
            total += st.st_size
        else:
            need(stat.S_ISDIR(st.st_mode), 'output special file')
    return total


def rss_bytes():
    from ctypes import wintypes
    class PMC(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
            (key, ctypes.c_size_t) for key in ('PeakWorkingSetSize', 'WorkingSetSize',
             'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
             'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.GetCurrentProcess.restype = wintypes.HANDLE
    p = ctypes.WinDLL('psapi', use_last_error=True)
    p.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    p.GetProcessMemoryInfo.restype = wintypes.BOOL
    result = PMC()
    result.cb = ctypes.sizeof(result)
    if not p.GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(result), result.cb):
        raise OSError(ctypes.get_last_error())
    return int(result.WorkingSetSize)


class Guard:
    def __init__(self, output, allowance, *, wall=time.perf_counter, cpu=time.process_time,
                 rss=rss_bytes, size=output_bytes, origin=START):
        need(math.isfinite(allowance) and 0 < allowance <= 540, 'at most 540 second allowance')
        self.output, self.limit = output, allowance
        self.wall, self.cpu, self.rss, self.size, self.origin = wall, cpu, rss, size, origin
        self.last_sample = -math.inf
        self.peak_rss = self.peak_output = 0
    def check(self, force=False):
        now = self.wall()
        if now - self.origin >= self.limit or self.cpu() >= self.limit:
            raise TimeoutError('inclusive local CPU/active-wall allowance')
        if force or now - self.last_sample >= 1:
            self.peak_rss = max(self.peak_rss, self.rss())
            self.peak_output = max(self.peak_output, self.size(self.output))
            self.last_sample = now
            if self.peak_rss > RSS_CAP or self.peak_output > OUTPUT_CAP:
                raise TimeoutError('sampled RSS/output cap')
    def times(self):
        return dict(active_wall_seconds=self.wall()-self.origin, process_cpu_seconds=self.cpu(),
                    allowance_seconds=self.limit, peak_sampled_rss_bytes=self.peak_rss,
                    peak_sampled_output_bytes=self.peak_output, hard_parent_watchdog_required=True)


def source_pins():
    for name, expected in SOURCE_PINS.items():
        need(sha(regular(HERE/name)) == expected, 'frozen helper '+name)
    return {**SOURCE_PINS, 'qualify_window.py': sha(Path(__file__))}


def bind_lineage(path, wanted, root):
    need(re.fullmatch('[0-9a-f]{64}', wanted) is not None, 'explicit lineage SHA')
    need(sha(regular(path)) == wanted, 'passed lineage result identity')
    r = json.loads(Path(path).read_bytes())
    need(r['status'] == 'PASS_TEMPORAL_HISTORY_AND_OBSERVABLE_PREFIX', 'lineage gate must pass first')
    need(r['history_frames'] == 20 and r['history_transitions'] == 19,
         'complete source history scope')
    need([f['timestep'] for f in r['frames']] == list(STEPS), 'fixed lineage frame inventory')
    need(Path(r['bindings']['root']).resolve() == Path(root).resolve(), 'same lineage capture root')
    for name in ('audit_source.py', 'source_history.py', 'source_state.py'):
        need(r['scripts'][name] == SOURCE_PINS[name], 'authenticated lineage parser '+name)
    need(r['scope']['offdiagonal_inventory_checked'] is False and
         r['scope']['source_true_residual_checked'] is False, 'expected prior prefix-only scope')
    return r


def dump_from_state(state):
    ids = np.asarray(list(state.atoms), dtype=np.int64)
    rows = np.asarray(list(state.atoms.values()), dtype=np.float64)
    origin = np.asarray([lo for lo, hi in state.bounds], dtype=np.float64)
    lengths = np.asarray([hi-lo for lo, hi in state.bounds], dtype=np.float64)
    return sv.Dump(state.timestep, ids, rows[:, 0].astype(np.int64), rows[:, 1:5].copy(),
                   origin, np.diag(lengths))


def reconstruct_state(state, parameters, guard):
    dump = dump_from_state(state)
    need(np.all((dump.types == 1) | (dump.types == 2)), 'water type-to-element map')
    symbols = ['O' if t == 1 else 'H' for t in dump.types]
    chi = np.asarray([parameters[s]['chi'] for s in symbols], dtype=np.float64)
    eta = np.asarray([parameters[s]['eta_effective'] for s in symbols], dtype=np.float64)
    gamma = np.asarray([parameters[s]['gamma'] for s in symbols], dtype=np.float64)
    matrix, pairs, positions, metrics = kernel.reconstruct(
        dump.values[:, :3], dump.origin, np.diag(dump.cell), eta, gamma, guard=guard, cutoff=10.)
    pairs['atom_id_pairs'] = dump.ids[pairs['edge_rows']]
    cv = dict(atom_ids=dump.ids, atom_types=dump.types, positions=positions,
        original_positions=dump.values[:, :3].copy(), md_charges=dump.values[:, 3].copy(),
        cell=dump.cell, origin=dump.origin, chi=chi, diagonal=eta, gamma=gamma,
        b_s=-chi, b_t=np.ones(len(chi)), source_b_t=-np.ones(len(chi)), total_charge=np.asarray(0.))
    sv.validate_reconstruction_arrays(matrix, cv, pairs)
    return matrix, cv, pairs, metrics


def write_frame_outputs(output, frame, matrix, history):
    with (output/'source_hessian_csr.npz').open('xb') as stream:
        sparse.save_npz(stream, matrix)
    with (output/'source_vectors.npz').open('xb') as stream:
        np.savez_compressed(stream, atom_ids=frame.ids, atom_types=frame.types,
            raw_atom_values=frame.values, cell=frame.cell, box_origin=frame.origin, periodic=frame.periodic,
            t_wafer_start=-frame.values[:, 9], t_wafer_final=-frame.values[:, 11],
            s_history_before=history.s_pre, t_history_before=history.t_pre,
            s_history_after=history.s_post, t_history_after=history.t_post)
    return {p.name: dict(bytes=p.stat().st_size, sha256=sha(p)) for p in output.iterdir() if p.is_file()}


def verify_saved_outputs(output, summaries, guard):
    for summary in summaries:
        folder = output/f"frame-{summary['timestep']}"
        report = regular(folder/'validation.json')
        need(sha(report) == summary['validation_sha256'], 'frame report postcheck')
        data = json.loads(report.read_bytes())
        need(data['status'] == 'PASS_SOURCE_FRAME', 'saved frame verdict')
        expected = {'source_hessian_csr.npz', 'source_vectors.npz'}
        need(set(data['outputs']) == expected and
             {p.name for p in folder.iterdir()} == expected | {'validation.json'},
             'exact saved frame output inventory')
        for name, meta in data['outputs'].items():
            path = regular(folder/name)
            need(path.stat().st_size == meta['bytes'] and sha(path) == meta['sha256'],
                 'saved source array postcheck '+name)
            guard.check()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'lineage', 'plan', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    for name in ('lineage-sha256', 'plan-sha256'):
        parser.add_argument('--'+name, required=True)
    parser.add_argument('--allowance', type=float, required=True)
    args = parser.parse_args()
    args.output.mkdir()
    guard = Guard(args.output, args.allowance)
    record = dict(status='STARTED', frames=[], source_or_candidate_runs=0, reference_solves=0,
        confirmed_completed_validator_H_applications=0, potential_unconfirmed_H_applications=0,
        scope='Saved sparse operator/auxiliary-residual qualification only; no global SPD or chemistry claim.')
    try:
        for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
            need(os.environ.get(name) == '1', 'single numerical thread '+name)
        need(re.fullmatch('[0-9a-f]{64}', args.plan_sha256) is not None and
             sha(regular(args.plan)) == args.plan_sha256, 'approved qualification plan')
        pins = source_pins()
        lineage = bind_lineage(args.lineage, args.lineage_sha256, args.root)
        inventory_pin = lineage['bindings']['inventory_sha256']
        record['bindings'] = dict(lineage_sha256=args.lineage_sha256, plan_sha256=args.plan_sha256,
            inventory_sha256=inventory_pin, root=str(args.root.resolve()), scripts=pins)
        save(args.output/'intent.json', record)
        inventory = load_inventory(args.root, args.root/'manifest.json', inventory_pin, guard)
        ff = args.root/'inputs/qeq_ff.water'
        need('inputs/qeq_ff.water' in inventory and sha(regular(ff)) == FF_SHA, 'pinned independent force field')
        parameters = kernel.forcefield_parameters(ff.read_text())
        stock_path, export_path = args.root/'stock/state.dump', args.root/'exporter/state.dump'
        need('stock/state.dump' in inventory and 'exporter/state.dump' in inventory,
             'matched state inventory')
        identical = sv.same_bytes(stock_path, export_path)
        need(identical, 'matched state bytes')
        stock = {s.timestep:s for s in parse_states(stock_path.read_text(), 3000, OBSERVATIONS)}
        exported = {s.timestep:s for s in parse_states(export_path.read_text(), 3000, OBSERVATIONS)}
        previous = None
        for step in STEPS:
            guard.check(force=True)
            path = args.root/'exporter'/f'waferqeq_1_{step}.wqeq'
            history_path = path.with_suffix('.history')
            need(path.relative_to(args.root).as_posix() in inventory and
                 history_path.relative_to(args.root).as_posix() in inventory, 'complete fixed frame pair')
            frame_output = args.output/f'frame-{step}'
            frame_output.mkdir()
            frame = sv.parse_export(path)
            with history_path.open(encoding='ascii') as stream:
                history = parse_history(stream)
            guard.check()
            candidate, cv, pairs, reconstruction = reconstruct_state(stock[step], parameters, guard.check)
            matrix = sv.assemble_csr(frame)
            record['potential_unconfirmed_H_applications'] = 5
            evaluation = sv.evaluate(frame, matrix, dump_from_state(stock[step]), dump_from_state(exported[step]),
                candidate, cv, pairs, byte_identical=identical, history=history, state=stock[step],
                expected_step=step, previous_history=previous)
            completed = evaluation.get('completed_validator_H_applications', 0)
            record['confirmed_completed_validator_H_applications'] += completed
            record['potential_unconfirmed_H_applications'] = 0
            evaluation['gates']['fixed_original_cell_origin'] = (
                sv.maximum(frame.cell-np.eye(3)*31.0430456) <= sv.GEOMETRY_ATOL and
                sv.maximum(frame.origin) <= sv.GEOMETRY_ATOL)
            evaluation['failed_gates'] = [k for k,v in evaluation['gates'].items() if not v]
            evaluation['status'] = 'PASS_SOURCE_FRAME' if not evaluation['failed_gates'] else 'FAIL'
            evaluation.update(timestep=step, source_metadata=frame.metadata,
                independent_reconstruction=reconstruction,
                inputs={p.name:inventory[p.relative_to(args.root).as_posix()] for p in (path, history_path)})
            if evaluation['status'] == 'PASS_SOURCE_FRAME':
                evaluation['outputs'] = write_frame_outputs(frame_output, frame, matrix, history)
            save(frame_output/'validation.json', evaluation)
            record['frames'].append(dict(timestep=step, status=evaluation['status'],
                validation_sha256=sha(frame_output/'validation.json'),
                source_nnz=int(matrix.nnz), raw_pairs=len(frame.edge_values),
                failed_gates=evaluation['failed_gates']))
            guard.check(force=True)
            need(evaluation['status'] == 'PASS_SOURCE_FRAME', 'source frame failed; preserve and stop')
            previous = history
            del frame, matrix, candidate, cv, pairs, evaluation
        need(len(record['frames']) == 20 and record['confirmed_completed_validator_H_applications'] == 100,
             'complete twenty-frame numerical coverage')
        verify_saved_outputs(args.output, record['frames'], guard)
        need(load_inventory(args.root, args.root/'manifest.json', inventory_pin, guard) == inventory,
             'complete source inventory postcheck')
        need(sha(args.lineage) == args.lineage_sha256 and sha(args.plan) == args.plan_sha256 and
             source_pins() == pins, 'lineage/plan/code postcheck')
        guard.check(force=True)
        record['status'] = 'PASS_TWENTY_TEMPORAL_SOURCE_FRAMES'
    except BaseException as exc:
        record.update(status='FAIL_PRESERVED', failure=repr(exc), traceback=traceback.format_exc())
    record['resources'] = guard.times()
    save(args.output/'result.json', record)
    try:
        guard.check(force=True)
    except BaseException as exc:
        save(args.output/'final_resource_failure.json', dict(failure=repr(exc), resources=guard.times()))
        print(json.dumps(dict(status='FAIL_FINAL_RESOURCE_GATE', failure=repr(exc))))
        return 2
    print(json.dumps(dict(status=record['status'], completed_frames=len(record['frames']),
                         resources=record['resources'], failure=record.get('failure'))))
    return 0 if record['status'] == 'PASS_TWENTY_TEMPORAL_SOURCE_FRAMES' else 2


if __name__ == '__main__':
    raise SystemExit(main())
