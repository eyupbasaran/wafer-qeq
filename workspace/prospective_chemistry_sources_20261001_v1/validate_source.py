"""Retain original source gates; replace only cubic pure-Python numerical kernels.

Source and represented-H32 references are distinct. No candidate performance.
"""
import argparse,hashlib,importlib.util,json,math,sys,time
from pathlib import Path
import numpy as np
import scipy
import scipy.linalg as la
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;START=time.monotonic()
sys.path.insert(0,str(ROOT/'waferqeq-lammps-export/tools'))
import validate_export as ve
import validate_trajectory as vt
from control import frozen,adapter,verify_local
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2,allow_nan=False)
def guard():assert time.monotonic()-START<150,'Local validation phase bound'
def chol(H):
    guard();L=la.cholesky(np.asarray(H,dtype=np.float64),lower=True,check_finite=True)
    return L,float(np.min(np.diag(L))**2)
def mineig(H,L,**kwargs):
    guard();A=np.asarray(H,dtype=np.float64);w,v=la.eigh(A,subset_by_index=[0,0],check_finite=True)
    return float(w[0]),float(la.norm(A@v[:,0]-w[0]*v[:,0]))
def solve_q(H,chi):
    L=la.cho_factor(H,lower=True,check_finite=True);st=la.cho_solve(L,np.column_stack((-chi,-np.ones(len(chi)))),check_finite=True)
    q=st[:,0]-st[:,1]*(math.fsum(st[:,0])/math.fsum(st[:,1]))
    r=H@q+chi;res=float(la.norm(r-np.mean(r))/max(la.norm(chi-np.mean(chi)),1.0))
    assert res<1e-12 and abs(math.fsum(q))<1e-10
    return q,res
def main(case):
    prep=frozen();c=adapter();run=HERE/'runs-v1'/case;manifest=json.loads((run/'manifest.json').read_bytes())
    terminal=json.loads((run/'launch-v1/result.json').read_bytes());receipt,op=verify_local(run,manifest,terminal['receipt_sha256'],c)
    assert op['status']=='PASS_SOURCE_BYTE_REGRESSION_ONLY' and op['source_calls_requested']==3
    assert json.loads((run/'acknowledgement-v1/result.json').read_bytes())['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED_UNARMED'
    root=run/'retrieval-v1/retrieved';out=HERE/'validation-v1'/case;out.mkdir(parents=True)
    ve._check_positive_definite=lambda H:chol(H)
    vt._cholesky=chol;vt.estimate_minimum_eigenvalue=mineig
    result=vt.validate_trajectory(root/'exporter-a/raw',expected_start=0,expected_count=16,
        charge_tolerance=1e-10,kkt_tolerance=1e-8,predictor_absolute_tolerance=1e-13,predictor_relative_tolerance=1e-13)
    records=[];inputs=out/'inputs';inputs.mkdir()
    dump=(root/'stock/state.dump').read_text().split('ITEM: TIMESTEP\n')[1:];assert len(dump)==16
    for step in range(16):
        guard();path=root/'exporter-a/raw'/f'waferqeq_qeq_{step}.wqeq';exp=ve.parse_export(path)
        H64=np.asarray(ve.dense_matrix(exp),dtype=np.float64);chi64=np.asarray([a.chi for a in exp.atoms]);qsource=np.asarray([a.charge for a in exp.atoms])
        assert int(exp.metadata['timestep'])==step and float(exp.metadata['solver_tolerance'])==1e-12 and exp.metadata['max_iterations']=='1000'
        assert exp.metadata['periodic']=='1 1 1'
        block=dump[step].splitlines();assert int(block[0])==step and int(block[2])==len(exp.atoms)
        header=block.index('ITEM: ATOMS id type x y z q');rows=[line.split() for line in block[header+1:]]
        assert len(rows)==len(exp.atoms)
        for a,row in zip(exp.atoms,rows):
            assert [int(row[0]),int(row[1])]==[a.tag,a.atom_type]
            assert [float(v) for v in row[2:]]==[a.x,a.y,a.z,a.charge],'Whole stock position/type/charge readback'
        q64,r64=solve_q(H64,chi64);error=float(np.max(np.abs(q64-qsource)));assert error<1e-8
        H32=H64.astype(np.float32);chi32=chi64.astype(np.float32);q32ref,r32=solve_q(H32.astype(np.float64),chi32.astype(np.float64))
        name=f'frame-{step:04d}.npz';np.savez_compressed(inputs/name,H=H32,chi=chi32,q_reference=q32ref,
            q_source=qsource,q_source_reference=q64,chi_source64=chi64,ids=np.asarray([a.tag for a in exp.atoms],dtype=np.int64),
            types=np.asarray([a.atom_type for a in exp.atoms],dtype=np.int32),xyz=np.asarray([[a.x,a.y,a.z] for a in exp.atoms]))
        records.append(dict(step=step,n=len(exp.atoms),source_sha256=sha(path),input_sha256=sha(inputs/name),
            source_direct_charge_error=error,source_direct_relative_residual=r64,represented_H32_reference_relative_residual=r32,
            represented_H32_vs_source_max_charge_difference=float(np.max(np.abs(q32ref-qsource)))))
    save(out/'RESULT.json',dict(status='PASS_SOURCE_TRAJECTORY_AND_SEPARATE_H32_REFERENCE',case=case,frames=records,
        original_validator_metrics=result.as_dict(),numerical_kernel_substitution='SciPy Cholesky and exact symmetric smallest eigenpair; original source/parser/history/tolerance gates retained',
        numpy=np.__version__,scipy=scipy.__version__,receipt_sha256=terminal['receipt_sha256'],wall_seconds=time.monotonic()-START,
        validator_sources={n:sha(ROOT/'waferqeq-lammps-export/tools'/n) for n in ['validate_export.py','validate_trajectory.py']},
        candidate_runs=0,physical_chemistry_validated=False))
    print(json.dumps(dict(case=case,frames=len(records),status='PASS_SOURCE_TRAJECTORY_AND_SEPARATE_H32_REFERENCE',metrics=result.aggregate,wall_seconds=time.monotonic()-START)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=['AuO','FeOH3','ZnOH2']);main(p.parse_args().case)
