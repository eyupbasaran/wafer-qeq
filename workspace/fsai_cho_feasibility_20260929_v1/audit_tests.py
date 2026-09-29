"""Synthetic-only independent auditor/reference tests; no real inputs or qref.

Root runs this under the external owned-process supervisor. No candidate module
is imported and no real-data solver or reference generator entrypoint is called.
"""
import json
from pathlib import Path
import sys
import tempfile
import numpy as np
from scipy import sparse
import audit
import reference


def reject(call, label):
    try:
        call()
    except (AssertionError, ValueError):
        return
    raise AssertionError('Tampering not rejected: '+label)


def startup_trace(n=3):
    chi = np.resize(np.asarray([1., -2., 1.], dtype=np.float32), n)
    q = -chi; h = sparse.eye(n, format='csr', dtype=np.float32)
    rhs = np.negative(audit.p2(chi), dtype=np.float32)
    trace = dict(initial_q_input=q[None,:], q_initial=q, initial_projected_rhs=rhs[None,:],
        denominator=np.asarray(audit.norm32(rhs)), d=np.asarray(np.float32(n)), final_q=q,
        checkpoint_q_before=q[None,:], checkpoint_q_after=q[None,:], checkpoint_Hq32=q[None,:],
        checkpoint_g32=np.zeros((1,n),dtype=np.float32), checkpoint_r_fresh32=np.negative(np.zeros((1,n),dtype=np.float32),dtype=np.float32),
        checkpoint_eta32=np.asarray([0],dtype=np.float32), checkpoint_charge_sum32=np.asarray([0],dtype=np.float32),
        checkpoint_charge_l1_32=np.asarray([np.abs(q).sum(dtype=np.float32)],dtype=np.float32),
        checkpoint_xi32=np.asarray([0],dtype=np.float32))
    row = dict(steps=[],preconditioners=[],updates=0,total_H=1,stop=dict(status='ONLINE_CANDIDATE_RETURNED'),
        checkpoints=[dict(step=0,reasons=['INITIAL_PAID_CHECKPOINT'],eta_online=0.,xi_online=0.,restart=False,online_candidate=True)],
        counts=dict(H32_checkpoint=1,coefficient_multiplications_checkpoint=n,global_scalar_reductions_fp32=11,
                    kahan_products_checkpoint=1,initial_paid_checkpoints=1))
    return row, trace, h, dict(chi=chi, B=np.ones(n,dtype=np.float32))


def main():
    checks=[]
    audit.selftests(); checks.append('preserved independent arithmetic/action/checkpoint tests')
    row,tr,h,v = startup_trace(105)
    audit.need(audit.verify_trace(row,tr,h,v,np.arange(105),None,True)['online_candidate'], 'Real dimension synthetic startup')
    checks.append('105-row synthetic generic dimensions without real dataset')
    row,tr,h,v = startup_trace()
    g=sparse.csr_matrix(np.asarray([[1,0,0],[-2,1,0],[0,0,1]],dtype=np.float32));gt=g.T.tocsr();gt.sort_indices()
    factor_input=np.ones((1,3),dtype=np.float32)
    middle=audit.row_products(g,factor_input);output=audit.row_products(gt,middle)
    audit.need(np.any(output<0) and np.sum(output,dtype=np.float32)>0,'Valid negative w component synthetic')
    tr.update(factor_input=factor_input,factor_middle=middle,factor_output=output,
              factor_purpose=np.asarray(['SETUP_W']),actual_w=output[0].copy(),d=np.asarray(output.sum(dtype=np.float32)))
    row['counts'].update(factor_products=2,factor_setup_products=2,
                         factor_coefficient_multiplications=g.nnz+gt.nnz,factor_scalar_additions=g.nnz+gt.nnz)
    audit.verify_trace(row,tr,h,v,np.arange(3),(g,gt),True)
    tr['factor_middle'][0,0]+=np.float32(.25)
    reject(lambda:audit.verify_trace(row,tr,h,v,np.arange(3),(g,gt),True),'factor intermediate corruption')
    checks.append('negative actual w allowed; corrupt saved G intermediate rejected')
    q,m,quality=reference.make_reference(h,v['chi'])
    audit.need(np.max(np.abs(q+v['chi']))<1e-12 and quality['eta']<=1e-11,'Independent synthetic represented KKT')
    checks.append('synthetic KKT and original-equation fsum reference gates')
    terminal=dict(planned=288,reference_reads=0,frames=[],uncompleted=[dict(repeat=r,arm=a,step=s)
                  for r in range(3) for a in reference.ARMS for s in reference.STEPS],record_count=0,
                  status='PARTIAL_OR_FAILED',wall_seconds=0.)
    reference.validate_terminal(terminal)
    terminal['uncompleted'].pop()
    reject(lambda:reference.validate_terminal(terminal),'missing intended endpoint')
    checks.append('complete intended coverage required before references')
    reject(lambda:reference.source_check(dict(sequence_sha256='unused',files={'x/reference-v1/reference.npz':'unused'})),
           'reference data in candidate freeze')
    checks.append('candidate freeze rejects reference array dependencies')
    with tempfile.TemporaryDirectory(prefix='e2-auditor-synthetic-') as temp:
        base=Path(temp);folder=base/'frame-0'/'solver-only';folder.mkdir(parents=True)
        hh=sparse.eye(105,format='csr',dtype=np.float32)
        sparse.save_npz(folder/'h32_csr.npz',hh)
        vv=dict(chi=np.resize(np.asarray([1,-2,1],dtype=np.float32),105),B=np.ones(105,dtype=np.float32),w=np.ones(105,dtype=np.float32))
        with (folder/'solver-inputs.npz').open('wb') as f:np.savez_compressed(f,**vv)
        manifest=dict(case_id='CHO105_0',n=105,nnz=105,files={n:reference.sha(folder/n) for n in ('h32_csr.npz','solver-inputs.npz')})
        with (folder/'manifest.json').open('w') as f:json.dump(manifest,f)
        old=reference.INPUTS;reference.INPUTS=base
        try:
            reference.load_system(0,reference.sha(folder/'manifest.json'))
            with (folder/'solver-inputs.npz').open('wb') as f:np.savez_compressed(f,**vv,q_reference=np.zeros(105))
            manifest['files']['solver-inputs.npz']=reference.sha(folder/'solver-inputs.npz')
            with (folder/'manifest.json').open('w') as f:json.dump(manifest,f)
            reject(lambda:reference.load_system(0,reference.sha(folder/'manifest.json')),'forbidden truth in solver-only bundle')
        finally:reference.INPUTS=old
        capture=base/'capture';capture.mkdir()
        (capture/'stdout.txt').write_bytes(b'synthetic only\n');(capture/'stderr.txt').write_bytes(b'')
        intent=dict(command=[sys.executable,'-B',str(Path(__file__).resolve()),'--test','synthetic'],
            script_sha256=reference.sha(Path(__file__)),cwd=str(reference.ROOT.resolve()),limit_seconds=10,
            started_utc='2026-09-29T19:39:54+00:00',known_terminated=False,no_retry=True,
            scope='single non-spawning child, no shell')
        process=dict(pid=12345,started_utc='2026-09-29T19:39:55+00:00')
        result=dict(pid=12345,known_terminated=True,returncode=0,failure=None,timed_out=False,wall_seconds=2,
            finished_utc='2026-09-29T19:39:56+00:00',stdout_sha256=reference.sha(capture/'stdout.txt'),
            stderr_sha256=reference.sha(capture/'stderr.txt'))
        for name,value in [('intent.json',intent),('process.json',process),('result.json',result)]:
            with (capture/name).open('w') as f:json.dump(value,f)
        for module in (reference,audit):
            module.capture_binding(capture/'result.json','audit_tests.py',{'--test':'synthetic'},10,clean=True)
            reject(lambda:module.capture_binding(capture/'result.json','audit_tests.py',{'--test':'wrong'},10,clean=True),
                   'wrong actual launch argument')
        result['pid']=54321
        with (capture/'result.json').open('w') as f:json.dump(result,f)
        reject(lambda:reference.capture_binding(capture/'result.json','audit_tests.py',{'--test':'synthetic'},10,clean=True),
               'unrelated terminated process receipt')
    checks.append('closed synthetic solver-only schema rejects reference contamination')
    checks.append('capture binds exact argv and owned process; mismatches rejected')
    print(json.dumps(dict(status='PASS_E2_INDEPENDENT_AUDITOR_SYNTHETIC_TESTS',groups=checks,
         real_input_reads=False,old_reference_reads=False,real_solver_executed=False)))


if __name__=='__main__':
    main()
