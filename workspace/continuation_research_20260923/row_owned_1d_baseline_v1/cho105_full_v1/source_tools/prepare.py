"""Freeze two reviewed complete-CHO source candidates; no native operations."""
import copy,io,json
from pathlib import Path
import numpy as np
from scipy import sparse
import derive as d
HERE=d.HERE
FIXTURE=HERE.parent/'fixture_tools/fixture-v1'
FIXTURE_SHA='2fb1f5ae1f3a5c3dc8a5207fd68a9241c018129c0842cabadfc0ec8e34b11f1d'
REVIEW_SHA='d3ca4cffb5f737138f18a17ad5be40ffa276eb17456a51b95a922afd142152ad'
DATA_SHA='3b658c16d2d29345c22a5a30c3ce2aa781915cb84efbb1bae1815318158fbcf7'
need=d.need
identity=d.identity

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<16*1024**2,'Bounded regular source')
    return path.read_bytes()
def encoded(value):return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def packets():
    need(identity(read(HERE.parent/'fixture_tools/data.py'))['sha256']==DATA_SHA,'Pinned reviewed input loader')
    review_raw=read(HERE/'review-v1/manifest.json');need(identity(review_raw)['sha256']==REVIEW_SHA,'Exact reviewed CHO preview')
    review=json.loads(review_raw);arms,arrays,provenance=d.packet()
    fixture_raw=read(FIXTURE/'result.json');need(identity(fixture_raw)['sha256']==FIXTURE_SHA,'Actual CHO preparation result')
    fixture=json.loads(fixture_raw);need(fixture['status']=='PASS_COMPLETE_CHO105_SOURCE_AND_REPRESENTED_REFERENCES','Completed source and represented references')
    inputs={n:read(FIXTURE/'solver-only'/n) for n in ('h32_csr.npz','permutation.npz')}
    for name,raw in inputs.items():need(identity(raw)==fixture['outputs']['solver-only/'+name],'Exact frozen solver-only '+name)
    packer=d.module(d.PACKER,'cho_freeze_packer',d.PACKER_SHA)
    packer.same_matrix(packer.decode(arrays,105),sparse.load_npz(io.BytesIO(inputs['h32_csr.npz'])))
    with np.load(io.BytesIO(inputs['permutation.npz']),allow_pickle=False) as p:
        need(set(p.files)=={'new_to_old','old_to_new'} and all(np.array_equal(p[n],np.arange(105)) for n in p.files),'Exact identity coordinates')
    memory=io.BytesIO();np.savez_compressed(memory,**arrays);archive=memory.getvalue()
    tiles=[]
    for owner in range(35):
        spec={}
        for symbol,a in arrays.items():
            value=a[owner]
            spec[symbol]=dict(extent=len(value),dtype=value.dtype.str[1:],**identity(value.tobytes()),all_zero=not bool(np.any(value.view('u1'))))
        tiles.append(dict(owner=owner,x=owner%7,y=owner//7,module=f'matrix/pe_{owner:04d}.csl',rows=[3*owner,3*owner+1,3*owner+2],
            nnz=int(arrays['csr_rowptr'][owner,-1]),payload_sha256=identity(b''.join(a[owner].tobytes() for a in arrays.values()))['sha256'],arrays=spec))
    need(len({t['payload_sha256'] for t in tiles})==35,'Every full row-group payload independently attributable')
    matrix_id=identity(inputs['h32_csr.npz']);perm_id=identity(inputs['permutation.npz'])
    source_inputs=dict(matrix=dict(path=str(FIXTURE/'solver-only/h32_csr.npz'),**matrix_id),permutation=dict(path=str(FIXTURE/'solver-only/permutation.npz'),**perm_id))
    initializer=dict(schema='row-owned-csr-initializers-v1',status='PASS_SOURCE_INITIALIZERS_ONLY',n=105,nnz=4239,width=7,height=5,tile_count=35,
        matrix_symbol_order=list(arrays),tiles=tiles,logical_elements_checked=13860,matrix_bytes_checked=41720,
        source_matrix_sha256=matrix_id['sha256'],permutation_sha256=perm_id['sha256'],source_inputs=source_inputs,
        array_archive=identity(archive),all_active_bits_and_original_coordinates_exact=True,all_inactive_padding_bits_zero=True,ELF_initializer_verification_complete=False)
    initraw=encoded(initializer);results={}
    for abi,arm in arms.items():
        source=arm['sources'];need({n:identity(raw) for n,raw in source.items()}==review['variants'][str(abi)]['sources'],'Exact reviewed arm sources')
        parent,_=d.parent(abi);exports=copy.deepcopy(parent['abi'])
        for name,extent in [('csr_values',196),('csr_columns',196),('global_q',105)]:
            exports[name]['extent']=extent;exports[name]['bytes']=extent*np.dtype(exports[name]['dtype']).itemsize
        policykeys=('initial_projection_passes','checkpoint_projection_passes','search_projection_passes','residual_projection_passes',
            'maximum_H_calls','maximum_completed_updates','period','online_relative_residual','offline_relative_residual','offline_charge_max','neutrality',
            'physical_transport_mode','logical_Hp_mode','logical_Hq_mode','external_starts_max','epoch_range','snapshot_semantics','terminal_reasons',
            'terminal_vector_semantics','pilot_abi','simulator_progress','full_solver_timing_scope','timing_scope','zero_rhs_checkpoint_H_calls')
        record={k:copy.deepcopy(parent[k]) for k in policykeys}
        for key in ('Hp_projection_passes','recurrence','preconditioner','pilot_SUM_ledger','preconditioner_actions_ledger','division_ledger_min','division_ledger_max','sqrt_ledger','scalar_reduction_packing','pilot_collective_lanes'):
            if key in parent:record[key]=parent[key]
        math=source['kernel.csl'].split(b'// RESIDENT-PCG-MATH-FRAGMENT-BEGIN\n',1)[1].split(b'// RESIDENT-PCG-MATH-FRAGMENT-END',1)[0]
        files={'source/'+n:raw for n,raw in source.items()}|dict(inputs)|{'matrix-arrays.npz':archive,'initializer-manifest.json':initraw,'solver_math.csl':math,
            'changes.diff':read(HERE/f'review-v1/abi{abi}/changes.diff')}
        record.update(schema=f'cho105-full-frame0-ABI{abi}-source-v1',status='PASS_LOCAL_SOURCE_GENERATION_ONLY',abi_version=abi,
            geometry=dict(width=7,height=5,n=105,owners=35,rows_per_owner=3),parameters=dict(pcols=7,prows=5,nrows=105,ncols=105,max_row_group_nnz=196),
            sources={n:identity(raw) for n,raw in source.items()},source_file_count=39,abi=exports,exported_array_bytes=sum(v['bytes'] for v in exports.values()),
            sdk_source_pins=parent['sdk_source_pins'],source_parent_manifest_sha256=d.PARENTS[abi][1],source_review_manifest=identity(review_raw),
            source_inputs=source_inputs,source_matrix_sha256=matrix_id['sha256'],permutation_sha256=perm_id['sha256'],
            initializer_manifest=identity(initraw),matrix_array_archive=identity(archive),solver_math=identity(math),
            fixture_preparation=identity(fixture_raw),input_provenance=provenance,coordinate_order='identity',frame=0,complete_system=True,
            source_generator=identity(read(Path(__file__))),source_deriver=identity(read(HERE/'derive.py')),input_loader=identity(read(HERE.parent/'fixture_tools/data.py')),
            source_tests=identity(read(HERE/'tests-v2/result.json')),prepare_tests=identity(read(HERE/'prepare-tests-v2/result.json')),
            arithmetic='Strict full rows: forward naive Hp; scalar Neumaier Hq; separately-rounded FP32 products',
            gather='Exact-copy full replication with6horizontal and4vertical stages',ordinary_mode=0,matrix_h2d_operations=0,
            all_per_H_validation_retained=True,automatic_retry=False,native_execution=False,fit_proven=False,full_solver_qualified=False,
            native_fullsolve_accepted=False,numerical_product_qualified=False,performance_claimed=False,novel_algorithm_claimed=False,
            complete_replica_native_proof=False,compiled_transport_qualified=False,compiled_memory_requires_independent_measurement=True,
            instrumentation_timing_overhead_unmeasured=True,simulator_marker_log_alone_is_not_numerical_acceptance=True)
        files['manifest.json']=encoded(record);results[abi]=(record,files)
    need(results[5][1]['matrix-arrays.npz']==results[6][1]['matrix-arrays.npz'],'Identical matrix archive')
    return results

def prepare():
    need(all(not(HERE/f'candidate-abi{abi}-v1').exists() for abi in (5,6)),'Both candidate namespaces fresh')
    for name in ('tests-v2','prepare-tests-v2'):
        t=json.loads(read(HERE/name/'result.json'));need(t['passed'] is True and t['known_terminated'] is True and t['returncode']==0 and t['failure'] is None,'All bounded tests passed')
    result={}
    for abi,(record,files) in packets().items():
        out=HERE/f'candidate-abi{abi}-v1';out.mkdir()
        for name,raw in files.items():
            path=out/name;path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(raw)
        need({p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}==set(files),'Closed candidate file inventory')
        need(all(read(out/n)==v for n,v in files.items()),'Every frozen candidate byte')
        result[abi]=dict(manifest=identity(files['manifest.json']),kernel=record['sources']['kernel.csl'],matrix_archive=record['matrix_array_archive'])
    print(json.dumps(dict(status='PASS_COMPLETE_CHO105_ABI5_ABI6_SOURCE_FREEZE',variants=result,compiler_invocations=0,runtime_sessions=0),indent=2))
if __name__=='__main__':prepare()
