"""One prospective bounded host schedule construction. No solver, SDK or network."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile
sys.dont_write_bytecode=True
import numpy as np
from scipy import sparse
from schedule import Schedule, Simulation, need, dependency_dag

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=BASE.parents[1]
CPU=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
PINS={
 'h32':(CPU/'inputs/h32_csr.npz','762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
 'permutation':(CPU/'inputs/permutation.npz','0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'),
 'baseline_candidate':(BASE/'vector_fill_source_v1/candidate-v1/manifest.json','c5111de19694d375f8fe5c079a6e7875f0bdbac0e29ed627f7fb82a9066e81fd'),
 'full_memory':(BASE/'strict_full_progress_compile_v1/attempt-v1/retrieved/memory.json','a7f6a25db604729360f67913ff2de8ca4ef73c582b918363f80b8a6a7016041d'),
 'full_compile_receipt':(BASE/'strict_full_progress_compile_v1/attempt-v1/retrieved/retrieval-manifest.json','0c12b5d27e3cac11a166db585fd9a83b3ce1dcd3460c7047ef21c7eda5bc5208'),
 'route_kernel':(BASE/'exact_gather_operator_v1/candidate-v1/source/kernel.csl','81d164775a1293a672397ace31c13d08c3f1ed3672a2a9fd1d5220e5f6f3e76e'),
}


def sha(b):return hashlib.sha256(b).hexdigest()


def read(path):
    path=Path(path); need(path.is_file() and not path.is_symlink(),'Regular input')
    a=path.stat(); need(a.st_size<=64*1024*1024,'Bounded input')
    b=path.read_bytes(); z=path.stat()
    need((a.st_size,a.st_mtime_ns)==(z.st_size,z.st_mtime_ns) and len(b)==a.st_size,'Stable input')
    return b


def write_json(path,obj):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:
        json.dump(obj,f,sort_keys=True,indent=2,allow_nan=False); f.write('\n')


def load():
    raw={}; identities={}
    for name,(path,digest) in PINS.items():
        b=read(path); need(sha(b)==digest,'Pinned '+name); raw[name]=b
        identities[name]={'path':str(path),'bytes':len(b),'sha256':digest}
    receipt=json.loads(raw['full_compile_receipt'])
    need(receipt['files']['memory.json']=={'bytes':len(raw['full_memory']),'sha256':sha(raw['full_memory'])},
         'Full memory bytes joined to exact compiled retrieval receipt')
    h=sparse.load_npz(io.BytesIO(raw['h32']))
    need(h.shape==(3000,3000) and h.nnz==1259670 and h.dtype==np.dtype('f4') and
         h.format=='csr' and h.has_canonical_format and h.has_sorted_indices and np.isfinite(h.data).all(),'Current canonical H32')
    with np.load(io.BytesIO(raw['permutation']),allow_pickle=False) as z:
        need(set(z.files)=={'new_to_old','old_to_new'},'Closed permutation')
        p=z['new_to_old'].copy(); inv=z['old_to_new'].copy()
    need(p.dtype==np.dtype('i8') and p.shape==(3000,) and inv.dtype==p.dtype and inv.shape==p.shape and
         np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inv[p],np.arange(3000)), 'Exact permutation/inverse')
    h=h[p,:][:,p].tocsr(); h.sort_indices()
    candidate=json.loads(raw['baseline_candidate'])
    need(candidate['source_matrix_sha256']==PINS['h32'][1] and candidate['permutation_sha256']==PINS['permutation'][1], 'Current vector-fill matrix binding')
    init_path=BASE/'vector_fill_source_v1/candidate-v1/initializer-manifest.json'
    init_raw=read(init_path); expected=candidate['initializer_manifest']
    need(sha(init_raw)==expected['sha256'],'Pinned current initializer manifest')
    init=json.loads(init_raw); need(init['nnz']==h.nnz and init['tile_count']==1000,'Initializer dimensions')
    capacity=1310
    for owner,tile in enumerate(init['tiles']):
        need(tile['owner']==owner,'Ordered initializer owners')
        begin,end=h.indptr[owner*3],h.indptr[owner*3+3]
        values=np.zeros(capacity,dtype='<f4'); cols=np.zeros(capacity,dtype='<u2')
        values[:end-begin]=h.data[begin:end]; cols[:end-begin]=h.indices[begin:end]
        ptr=(h.indptr[owner*3:owner*3+4]-begin).astype('<u4')
        for name,array in (('csr_values',values),('csr_columns',cols),('csr_rowptr',ptr)):
            need(sha(array.tobytes())==tile['arrays'][name]['sha256'],'All current coefficient/index/rowptr bits '+str(owner)+' '+name)
    demand=np.zeros((1000,3000),dtype=bool)
    for owner in range(1000):
        begin,end=h.indptr[owner*3],h.indptr[owner*3+3]
        demand[owner,h.indices[begin:end]]=True
    identities['initializer_manifest']={'path':str(init_path),'bytes':len(init_raw),'sha256':sha(init_raw)}
    return demand,json.loads(raw['full_memory']),identities


def memory_join(census,memory):
    records=[r for r in memory['images'] if Path(r['file']).parent.as_posix()=='bin']
    need(len(records)==1000 and memory['stored_compute_images']==1000,'Current full solver compute images')
    ranges={}; proxy=[]
    by_owner={}
    for record in records:
        parts=Path(record['file']).stem.split('_'); x,y=map(int,parts[-2:]); owner=y*40+x
        sec={r['name']:r['bytes'] for r in record['allocated_low_sections']}
        end=max(r['address']+r['bytes'] for r in record['allocated_low_sections'])
        by_owner[owner]=(sec,end)
    for item in census['per_pe']:
        sec,end=by_owner[item['owner']]
        # Bookkeeping proxy ONLY: remove known12KB global_q, retain all other baseline allocations.
        proposed=end-12000+item['proposed_exchange_bytes']
        proxy.append(proposed)
        item['known_fullsolver_text_bytes']=sec.get('.text',0)
        item['known_fullsolver_task_table_bytes']=sec.get('.task_table',0)
        item['known_fullsolver_low_end']=end
        item['baseline_minus_global_q_plus_proposed_exchange_proxy']=proposed
        item['headroom_before_unknown_code_delta_proxy']=48128-proposed
    for name in ('.text','.data.lo','.data','.bss','.task_table'):
        a=[s.get(name,0) for s,_ in by_owner.values()]; ranges[name]={'min':min(a),'max':max(a)}
    return dict(current_fullsolver_sections=ranges,proxy_min=min(proxy),proxy_max=max(proxy),
        proxy_exceeding_48128=sum(v>48128 for v in proxy),
        proxy_is_fit_proof=False,
        caveat='Keeps baseline code/control/CSR, replaces only12KB global_q with proposed exchange storage; unknown code, alignment, stack, descriptor delta and RHS2 solver state are NOT qualified. Existing exchange state may be double-counted. No memory credit for removing code.')


def save_schedule(path,s):
    arrays={}; cols=[]; colptr=[0]; actions=[]; actionptr=[0]
    for owner in range(s.o):
        cols.extend(s.cols[owner]); colptr.append(len(cols))
        for sy in range(s.h):
            if sy!=owner//s.w:actions.extend(s.actions[owner,sy])
            actionptr.append(len(actions))
    arrays['compact_global_columns']=np.asarray(cols,dtype='u2')
    arrays['compact_offsets']=np.asarray(colptr,dtype='u4')
    arrays['receive_actions']=np.asarray(actions,dtype='u2')
    arrays['receive_action_offsets_by_owner_source_row']=np.asarray(actionptr,dtype='u4')
    # Input graph retained so every implicit packet/action can be independently regenerated.
    arrays['demand_bits_little']=np.packbits(s.demand,axis=1,bitorder='little')
    with Path(path).open('xb') as f:np.savez_compressed(f,**arrays)
    return {'bytes':path.stat().st_size,'sha256':sha(read(path)),
            'array_raw_hashes':{k:sha(v.tobytes()) for k,v in arrays.items()}}


def run(output):
    output=Path(output).resolve(); need(output.parent==HERE and not output.exists(),'Exclusive local output')
    output.mkdir()
    try:
        frozen_paths={n:HERE/n for n in ('PLAN.md','schedule.py','run.py','test_schedule.py')}
        for n in ('result.json','stdout.txt','stderr.txt'):frozen_paths['tests-v2/'+n]=HERE/'tests-v2'/n
        frozen={n:{'bytes':len(b),'sha256':sha(b)} for n,p in frozen_paths.items() for b in (read(p),)}
        tested=json.loads(read(HERE/'tests-v2/result.json'))
        need(tested['passed'] is True and tested['returncode']==0 and tested['known_terminated'] is True and tested['failure'] is None,'Qualified bounded tiny tests')
        test_sources=json.loads(read(HERE/'tests-v2/stdout.txt').decode().splitlines()[0])['tested_source_sha256']
        need(test_sources=={n:frozen[n]['sha256'] for n in ('schedule.py','test_schedule.py')},'Tests executed these exact source bytes')
        intent=dict(schema='current3000-halo-host-construction-intent-v1',sources_and_tests=frozen,
            input_pins={n:{'path':str(p),'sha256':digest} for n,(p,digest) in PINS.items()},
            geometry=[40,25],owned_rows=3,callback_orders=['send-first','receive-first'],rhs=[1,2],
            new_solver_trajectories=0,compiled_fit_claim_allowed=False,performance_claim_allowed=False)
        write_json(output/'intent.json',intent)
        demand,memory,identities=load(); s=Schedule(demand,40,25)
        dag=dependency_dag(s)
        censuses=[]; model=[]
        for rhs in (1,2):
            c=s.census(rhs); c['memory_join']=memory_join(c,memory); censuses.append(c)
            source=np.arange(s.n*rhs,dtype='u4').reshape(s.n,rhs)+np.uint32(0x3f000000)
            source[0]=0x80000000; source[-1]=0
            for order in (False,True):
                model.append(Simulation(s,rhs).run(source,1,order))
        schedule_identity=save_schedule(output/'schedule.npz',s)
        result=dict(status='PASS_HOST_PRUNED_GATHER_SCHEDULE_AND_CENSUS_ONLY',matrix='frame997-H32-with-qualified-permutation',
            identity_ownership_in='represented/permuted coordinates',geometry=[40,25],local_rows=3,
            source_identities=identities,coefficient_index_initializer_bits_checked=1259670,
            schedule=schedule_identity,censuses=censuses,model=model,dependency_dag=dag,
            proposed_resources={'parity_colors':[0,1,2,3,4,5,6,8],'rx_queues':[2,4,5,6],
             'tx_queues':[2,3,4,5],'local_tasks':[14,15,16],'send_dsr':2,'receive_dsr':3,'send_ut':2},
            unresolved=['actual new compiler code/descriptor/task/stack/alignment footprint',
              'native finite-queue and callback/lowering liveness','full solver RHS2 state/code',
              'native re-entry and malformed packet behavior','packing/validation cycle cost'],
            prospective_intent_sha256=sha(read(output/'intent.json')),
            source_hashes={n:frozen[n]['sha256'] for n in ('PLAN.md','schedule.py','run.py','test_schedule.py')},
            native_execution=False,compiled_fit_proven=False,performance_claimed=False)
        for n,p in frozen_paths.items():
            b=read(p);need({'bytes':len(b),'sha256':sha(b)}==frozen[n],'Source/test unchanged since prospective intent: '+n)
        for n,(p,digest) in PINS.items():need(sha(read(p))==digest,'Pinned input unchanged at end: '+n)
        write_json(output/'result.json',result)
        print(json.dumps({k:result[k] for k in ('status','schedule','native_execution','compiled_fit_proven','performance_claimed')}))
    except BaseException as e:
        write_json(output/'failure.json',{'status':'FAIL_HOST_FEASIBILITY','error':type(e).__name__+': '+str(e)})
        raise


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
