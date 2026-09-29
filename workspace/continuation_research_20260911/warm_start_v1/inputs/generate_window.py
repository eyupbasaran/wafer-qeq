"""One sequential, bounded twenty-frame represented-H32 reference preparation."""
import time
START = time.perf_counter()
import os
import sys
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS',
            'NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[key] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
sys.dont_write_bytecode = True
import argparse
import ctypes
import hashlib
import json
import math
from pathlib import Path
import platform
import stat
import traceback
import numpy as np
import scipy
from scipy import sparse
import reference_math as ref
from reference_math import require as need

HERE = Path(__file__).resolve().parent
SOURCE_ROOT = HERE.parents[1]/'temporal_source_v1/validation_v2/evidence-v1'
SOURCE_RESULT_SHA = 'ba2530d8436dcaa8667af3264bca8ec47c49b00c3f10a17dd311c84a9a24fc32'
SOURCE_OUTER_SHA = '302b6124090ef9b5d8b829932bf24781a7a452a29d8084d182b2b9250e8c90f5'
MATH_SHA = 'cac960f74267af6a81978f2af3b9f12a2ca9fe16ffe4593236e2eecb80a131a9'
STEPS = tuple(range(997,1017))
SOURCE_FILES = ('source_hessian_csr.npz','source_vectors.npz')
SOLVER_FILES = ('h32_csr.npz','solver-inputs.npz')
COUNT_KEYS = ('factorizations_started','factorizations_completed','solve_calls_started',
              'solve_calls_completed','scalar_rhs_solutions_completed','validation_scalar_H_applications')
RSS_CAP = 2*1024**3
OUTPUT_CAP = 1024**3


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def valid_sha(value):
    return isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value)


def identity(path):
    path=regular(path)
    return dict(bytes=path.stat().st_size,sha256=sha(path))


def save(path,record):
    with Path(path).open('x',encoding='utf8',newline='\n') as stream:
        json.dump(record,stream,indent=2,allow_nan=False);stream.write('\n')


def write_npz(path,arrays):
    with Path(path).open('xb') as stream:np.savez_compressed(stream,**arrays)


def regular(path):
    p = Path(path)
    need(not p.is_symlink() and stat.S_ISREG(p.lstat().st_mode), 'regular non-symlink input')
    return p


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


def authenticate_window(root, result_pin=SOURCE_RESULT_SHA, outer_pin=SOURCE_OUTER_SHA):
    root=Path(root)
    need(valid_sha(result_pin) and sha(regular(root/'result.json'))==result_pin,'qualified whole-window identity')
    outer_path=root.parent/'launch-v1/result.json'
    need(valid_sha(outer_pin) and sha(regular(outer_path))==outer_pin,'qualified outer receipt identity')
    result=json.loads((root/'result.json').read_bytes());outer=json.loads(outer_path.read_bytes())
    need(result['status']=='PASS_TWENTY_TEMPORAL_SOURCE_FRAMES','complete temporal qualification required')
    need(not (root/'final_resource_failure.json').exists(),'no qualification final resource failure')
    need(outer['passed'] is True and outer['known_terminated'] is True and outer['processes']==1 and
         outer['returncode']==0 and outer['failure'] is None and
         0<=outer['cpu_seconds']<=600 and 0<=outer['wall_seconds']<=600,'source qualification completed within outer bound')
    need(result['confirmed_completed_validator_H_applications']==100 and
         result['potential_unconfirmed_H_applications']==0 and
         result['reference_solves']==0 and result['source_or_candidate_runs']==0,'qualified source-only coverage')
    need([x['timestep'] for x in result['frames']]==list(STEPS),'exact ordered twenty-frame source inventory')
    for frame in result['frames']:
        need(frame['status']=='PASS_SOURCE_FRAME' and frame['failed_gates']==[] and
             valid_sha(frame['validation_sha256']),'every source frame passed')
    return result


def authenticate_frame(root,summary):
    step=summary['timestep'];folder=Path(root)/f'frame-{step}'
    report=regular(folder/'validation.json')
    need(sha(report)==summary['validation_sha256'],'frame validation identity')
    record=json.loads(report.read_bytes())
    need(record['status']=='PASS_SOURCE_FRAME' and record['failed_gates']==[] and
         record['timestep']==step and int(record['source_metadata']['timestep'])==step,
         'source frame timestep/verdict')
    need(bool(record['gates']) and all(type(v) is bool and v for v in record['gates'].values()),
         'all frame source gates are true booleans')
    need(set(record['outputs'])==set(SOURCE_FILES),'exact qualified source-array inventory')
    paths={}
    for name in SOURCE_FILES:
        spec=record['outputs'][name]
        need(set(spec)=={'bytes','sha256'} and type(spec['bytes']) is int and spec['bytes']>0 and
             valid_sha(spec['sha256']),'valid source-array identity')
        paths[name]=regular(folder/name)
        need(identity(paths[name])==spec,'source array identity '+name)
    return record,paths


def solver_manifest(step,h32,folder):
    need(set(p.name for p in folder.iterdir())==set(SOLVER_FILES),'solver-only pre-manifest closure')
    return dict(schema='temporal-fp32-solver-only-v1',case_id=f'R1_{step}',
        files={name:sha(regular(folder/name)) for name in SOLVER_FILES},n=h32.shape[0],nnz=int(h32.nnz),
        vector_names=['chi','B','w'],vector_dtype='float32')


def process_frame(root,summary,output,guard,prior_types=None):
    step=summary['timestep'];output.mkdir();(output/'solver-only').mkdir();(output/'reference').mkdir()
    arrays,counts={},{}
    result=dict(schema='temporal-represented-h32-reference-v1',case_id=f'R1_{step}',timestep=step,
        status='FAIL_REPRESENTED_H32_REFERENCE',source_validation_sha256=summary['validation_sha256'],
        source_validation_path=str((Path(root)/f'frame-{step}/validation.json').resolve()),
        thresholds=dict(aux_relative_l2=ref.AUX_RTOL,projected_eta=ref.ETA_LIMIT,
            neutrality_abs=ref.NEUTRAL_LIMIT,cross_q_scaled=ref.CROSS_Q_SCALE,saved_kkt_full_relative_l2=ref.AUX_RTOL))
    types=None
    try:
        guard.check(force=True)
        source,paths=authenticate_frame(root,summary)
        result.update(source_outputs=source['outputs'],source_metadata=source['source_metadata'])
        h64=sparse.load_npz(paths['source_hessian_csr.npz'])
        need(int(h64.nnz)==summary['source_nnz'],'exact source nnz')
        with np.load(paths['source_vectors.npz'],allow_pickle=False) as z:
            raw=z['raw_atom_values'].copy();ids=z['atom_ids'].copy();types=z['atom_types'].copy()
        need(ids.dtype==np.int64 and np.array_equal(ids,np.arange(1,3001,dtype=np.int64)),
             'fixed sorted identity rows1..3000')
        need(types.dtype==np.int64 and types.shape==(3000,) and
             np.count_nonzero(types==1)==1000 and np.count_nonzero(types==2)==2000,'fixed water composition')
        need(prior_types is None or np.array_equal(types,prior_types),'unchanged atom types across window')
        h32,inputs,quantization=ref.represented_inputs(h64,raw)
        result.update(quantization=quantization,geometry=dict(n=h32.shape[0],nnz=int(h32.nnz),
            maximum_row_nnz=int(np.max(np.diff(h32.indptr)))))
        with (output/'solver-only/h32_csr.npz').open('xb') as stream:sparse.save_npz(stream,h32)
        write_npz(output/'solver-only/solver-inputs.npz',inputs)
        del h64,raw,ids
        guard.check(force=True)
        arrays,metrics,gates=ref.compute_reference(h32,inputs['chi'],state=arrays,counts=counts,guard=guard.check)
        result.update(metrics=metrics,gates=gates,failed_gates=[k for k,v in gates.items() if not v])
        write_npz(output/'reference/reference-vectors.npz',arrays)
        need(all(gates.values()),'represented-H32 reference gate failed')
        need(counts==dict(factorizations_started=2,factorizations_completed=2,solve_calls_started=2,
            solve_calls_completed=2,scalar_rhs_solutions_completed=3,validation_scalar_H_applications=4),
            'fixed per-frame factorization/solve/validation count')
        authenticate_frame(root,summary)
        save(output/'solver-only/manifest.json',solver_manifest(step,h32,output/'solver-only'))
        guard.check(force=True)
        result['status']='PASS_REPRESENTED_H32_REFERENCE'
    except BaseException as exc:
        result.update(exception=dict(type=type(exc).__name__,message=str(exc)),traceback=traceback.format_exc())
        if arrays and not (output/'reference/reference-vectors.npz').exists():
            write_npz(output/'reference/partial-reference-vectors.npz',arrays)
    result['counts']=counts
    result['outputs']={p.relative_to(output).as_posix():identity(p)
        for name in ('solver-only','reference') for p in (output/name).iterdir() if p.is_file()}
    result['resources_at_completion']=guard.times()
    save(output/'result.json',result)
    return result,types


def verify_outputs(root,summaries,guard):
    for summary in summaries:
        folder=root/f"frame-{summary['step']}";report=regular(folder/'result.json')
        need(sha(report)==summary['result_sha256'],'reference report postcheck')
        result=json.loads(report.read_bytes())
        need(result['status']=='PASS_REPRESENTED_H32_REFERENCE','reference output verdict')
        need(set(result['outputs'])=={'solver-only/h32_csr.npz','solver-only/solver-inputs.npz',
            'solver-only/manifest.json','reference/reference-vectors.npz'},'closed successful output inventory')
        for name,spec in result['outputs'].items():need(identity(folder/name)==spec,'reference output identity '+name)
        need(set(p.name for p in (folder/'solver-only').iterdir())==set(SOLVER_FILES)|{'manifest.json'},
             'closed final solver-only directory')
        need(sha(folder/'solver-only/manifest.json')==summary['manifest_sha256'],'sequence manifest identity')
        guard.check(force=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('plan','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--plan-sha256',required=True)
    parser.add_argument('--allowance',type=float,required=True)
    args=parser.parse_args();args.output.mkdir();guard=Guard(args.output,args.allowance)
    record=dict(schema='temporal-represented-reference-window-v1',status='FAIL_REFERENCE_WINDOW',frames=[],
        source_result_sha256=SOURCE_RESULT_SHA,source_outer_sha256=SOURCE_OUTER_SHA,
        source_root=str(SOURCE_ROOT.resolve()),plan_sha256=args.plan_sha256,
        scripts={'generate_window.py':sha(__file__),'reference_math.py':MATH_SHA},
        runtime=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,
            executable=sys.executable,platform=platform.platform()),counts={k:0 for k in COUNT_KEYS},
        child_processes_launched=0,candidate_solves=0,H64_charge_reference_computed=False,
        limitations=['References apply to stored H32/chi32 interpreted as FP64, not the source H64 system.',
                    'Cross-checked sparse LU equations are not an SPD proof or a forward-error bound.',
                    'No chemistry/equilibrium, candidate convergence, warm-start benefit or device claim.'])
    save(args.output/'intent.json',record)
    try:
        need(valid_sha(args.plan_sha256) and sha(regular(args.plan))==args.plan_sha256,'approved preparation plan')
        need(sha(regular(HERE/'reference_math.py'))==MATH_SHA,'unchanged reference arithmetic')
        window=authenticate_window(SOURCE_ROOT);prior_types=None
        for summary in window['frames']:
            step=summary['timestep'];result,types=process_frame(SOURCE_ROOT,summary,args.output/f'frame-{step}',guard,prior_types)
            for key in COUNT_KEYS:record['counts'][key]+=result['counts'].get(key,0)
            brief=dict(step=step,status=result['status'],result_sha256=sha(args.output/f'frame-{step}/result.json'))
            if result['status']=='PASS_REPRESENTED_H32_REFERENCE':
                brief['manifest_sha256']=sha(args.output/f'frame-{step}/solver-only/manifest.json')
            record['frames'].append(brief)
            need(result['status']=='PASS_REPRESENTED_H32_REFERENCE','failed frame; no later frame or retry')
            prior_types=types;del result,types
        need(record['counts']==dict(factorizations_started=40,factorizations_completed=40,solve_calls_started=40,
            solve_calls_completed=40,scalar_rhs_solutions_completed=60,validation_scalar_H_applications=80),
            'complete twenty-frame reference work')
        verify_outputs(args.output,record['frames'],guard)
        for summary in window['frames']:authenticate_frame(SOURCE_ROOT,summary);guard.check()
        need(authenticate_window(SOURCE_ROOT)==window and sha(args.plan)==args.plan_sha256 and
            sha(__file__)==record['scripts']['generate_window.py'] and sha(HERE/'reference_math.py')==MATH_SHA,
            'source/plan/code final identities')
        save(args.output/'solver-sequence.json',dict(schema='temporal-previous-charge-inputs-v1',
            frames=[dict(step=x['step'],manifest_sha256=x['manifest_sha256']) for x in record['frames']]))
        record['solver_sequence_sha256']=sha(args.output/'solver-sequence.json')
        guard.check(force=True);record['status']='PASS_TWENTY_REPRESENTED_REFERENCES'
    except BaseException as exc:
        record.update(exception=dict(type=type(exc).__name__,message=str(exc)),traceback=traceback.format_exc())
    record['resources']=guard.times();save(args.output/'result.json',record)
    try:guard.check(force=True)
    except BaseException as exc:
        save(args.output/'final_resource_failure.json',dict(failure=repr(exc),resources=guard.times()))
        print(json.dumps(dict(status='FAIL_FINAL_RESOURCE_GATE',failure=repr(exc))));return 2
    print(json.dumps({k:record.get(k) for k in ('status','counts','resources','exception')}))
    return 0 if record['status']=='PASS_TWENTY_REPRESENTED_REFERENCES' else 2


if __name__=='__main__':raise SystemExit(main())
