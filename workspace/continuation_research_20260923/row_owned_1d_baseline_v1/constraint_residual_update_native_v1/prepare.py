"""Freeze reviewed ABI6 kernel with all1003 remaining parent sources preserved."""
import copy,json
from pathlib import Path
import derive
HERE=Path(__file__).resolve().parent
REVIEW_SHA='f8b4a6b238e56310ee69f3d53e8fb6df3596ad0f36718e420dda4011455ff375'
KERNEL_SHA='6d8036508c5001f593a7fe152d197cd304feade245b415334fa52510da32bfbf'
SCHEMA='row-owned1d-constraint-residual-update-ABI6-source-v1'
BEGIN=b'// RESIDENT-PCG-MATH-FRAGMENT-BEGIN\n'
END=b'// RESIDENT-PCG-MATH-FRAGMENT-END'
need=derive.need
identity=derive.identity
def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<16*1024**2,'Bounded regular source');return path.read_bytes()
def packet():
    raw=read(derive.PARENT/'manifest.json');need(identity(raw)['sha256']==derive.PARENT_MANIFEST,'Frozen strict parent')
    parent=json.loads(raw);root=derive.PARENT/'source';paths=list(root.rglob('*'))
    need(not any(p.is_symlink() for p in paths) and {p.relative_to(root).as_posix() for p in paths if p.is_file()}==set(parent['sources']),'Closed parent source tree')
    source={n:read(root/n) for n in parent['sources']}
    need(len(source)==1004 and all(identity(v)==parent['sources'][n] for n,v in source.items()),'All1004 parent source identities')
    reviewed=read(HERE/'review-v1/manifest.json');need(identity(reviewed)['sha256']==REVIEW_SHA,'Reviewed ABI6 preview')
    kernel=read(HERE/'review-v1/source/kernel.csl');need(identity(kernel)['sha256']==KERNEL_SHA and kernel==derive.source(),'Exact reviewed ABI6 kernel')
    source['kernel.csl']=kernel
    need(sum(identity(v)==parent['sources'][n] for n,v in source.items())==1003,'Exactly1003 unchanged files')
    extras={n:read(derive.PARENT/n) for n in ('initializer-manifest.json','matrix-arrays.npz','solver_math.csl')}
    for n,key in [('initializer-manifest.json','initializer_manifest'),('matrix-arrays.npz','matrix_array_archive'),('solver_math.csl','solver_math')]:need(identity(extras[n])==parent[key],'Exact parent artifact '+n)
    need(kernel.count(BEGIN)==kernel.count(END)==1,'One solver math fragment')
    extras['solver_math.csl']=kernel.split(BEGIN,1)[1].split(END,1)[0]
    record=copy.deepcopy(parent)
    for key in ('generator','source_test','pre_generation_tests','scientific_source_recovers_exact_parent_after_removing_markers','source_math_byte_identical_except_one_truthful_comment'):
        record.pop(key,None)
    record.update(schema=SCHEMA,status='PASS_LOCAL_SOURCE_GENERATION_ONLY',abi_version=6,
        source_parent_manifest_sha256=derive.PARENT_MANIFEST,source_parent_sources=parent['sources'],
        sources={n:identity(v) for n,v in source.items()},source_file_count=1004,
        changed_source_files=['kernel.csl'],unchanged_source_file_count=1003,
        solver_math=identity(extras['solver_math.csl']),source_review_manifest=identity(reviewed),
        generator=identity(read(Path(__file__))),source_deriver=identity(read(HERE/'derive.py')),
        source_test_capture=identity(read(HERE/'tests-v1/result.json')),
        search_projection_passes=0,residual_projection_passes=0,Hp_projection_passes=0,
        initial_projection_passes=2,checkpoint_projection_passes=2,
        recurrence='Constraint-preconditioned CG with original-r rho and multiplier residual recentering',
        preconditioner='y=B*r; c=SUM(y)/SUM(B); z=y-B*c; rho=SUM(original_r*z); r=original_r-c; rr=SUM(r*r)',
        scalar_reduction_packing=False,pilot_collective_lanes=3,
        pilot_SUM_ledger='5*K+12*C+5',preconditioner_actions_ledger='K+C',
        division_ledger_min='4*K+5*C+2',division_ledger_max='4*K+6*C+2',sqrt_ledger='1+K+C',
        declared_additional_recurrence_array_bytes=0,
        native_execution=False,full_solver_qualified=False,native_fullsolve_accepted=False,fit_proven=False,
        numerical_product_qualified=False,performance_claimed=False,novel_algorithm_claimed=False)
    record['simulator_progress']['abi_version']=6
    record['simulator_progress']['events']['4']='update_completed_before_post_update_preconditioner'
    files={'source/'+n:v for n,v in source.items()}|extras|{'changes.diff':read(HERE/'review-v1/changes.diff'),'parent-manifest.json':raw}
    files['manifest.json']=(json.dumps(record,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    return record,files
def prepare():
    out=HERE/'candidate-v1';need(not out.exists(),'Exclusive full ABI6 candidate')
    for path in ('tests-v1/result.json','prepare-tests-v1/result.json'):
        r=json.loads(read(HERE/path));need(r['passed'] is True and r['returncode']==0 and r['known_terminated'] is True and r['failure'] is None,'Bounded local tests passed')
    record,files=packet();out.mkdir()
    for name,raw in files.items():
        path=out/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
    need({p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}==set(files),'Closed saved candidate')
    need(all(read(out/n)==v for n,v in files.items()),'Every saved candidate identity')
    print(json.dumps(dict(status='PASS_FROZEN_ABI6_SOURCE_ONLY',manifest=identity(files['manifest.json']),
        source_files=1004,unchanged=1003,kernel=record['sources']['kernel.csl'],compiler_invocations=0,runtime_sessions=0),indent=2))
if __name__=='__main__':prepare()
