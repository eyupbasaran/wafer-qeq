"""Bounded local-only cost arithmetic from exact accepted pair/receipt/raw joins."""
import hashlib
import io
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
WINDOW=HERE.parent.parent
MOD=1<<48
LIMIT=1<<40
PAIR_PINS={'new':'c53d7928e659153613aaab822867ed9f63910c5d1a5194b41eee884de9f4cd01',
           'old':'531d9aa838cc55084d6e49231c6e4aa9d3e67106cd6f5176925eb5fa4b09025f'}
INIT_SHA='a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'
sources={}

def need(ok,message):
    if not bool(ok):raise ValueError(message)

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path,pin=None):
    path=Path(path)
    need(path.is_file() and not path.is_symlink(),'Regular evidence '+str(path))
    before=path.stat();raw=path.read_bytes();after=path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Stable evidence')
    actual=identity(raw)
    if isinstance(pin,str):need(actual['sha256']==pin,'Explicit SHA '+str(path))
    elif pin is not None:need(actual==pin,'Exact byte identity '+str(path))
    sources[str(path.resolve())]=actual
    return raw

def arrays(raw):
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        need(len(z.files)==len(set(z.files)),'No duplicate array name')
        return {k:z[k].copy() for k in z.files}

def ticks(words,extent):
    need(words.shape==(25,40,3*extent) and words.dtype==np.dtype('<u2'),'Exact clock ABI')
    a=words.reshape(1000,extent,3).astype('u8')
    return a[:,:,0]+(a[:,:,1]<<16)+(a[:,:,2]<<32)

def delta(end,begin):return (end+MOD-begin)%MOD

def summary(v):
    need(v.shape==(1000,),'All owners')
    return dict(minimum=int(v.min()),median=float(np.median(v)),maximum=int(v.max()),
                root999=int(v[999]),owners_at_maximum=np.flatnonzero(v==v.max()).tolist())

def read_arm(pair,folder,arm,terms,rowptr):
    root=folder/'retrieval-v1/retrieved'
    custody=pair['custody'][arm]
    receipt=json.loads(read(root/'retrieval-manifest.json',custody['receipt']))
    need(receipt['returncode']==0 and receipt['job']==custody['job'],'Successful exact receipt')
    need(pair['actual_receipts_and_ACKs_joined'] is True,'Actual ACK admitted by accepted pair')
    if 'actual_ACK_joined' in custody:need(custody['actual_ACK_joined'] is True,'New arm ACK admitted')
    read(folder/'acknowledgement-v1/result.json',custody['acknowledgement'])
    def bound(name):return read(root/name,receipt['files'][name])
    metadata=json.loads(bound('output/capture.json'))
    captured=arrays(bound('output/capture.npz'))
    session=json.loads(bound('output/result.json'))
    need(metadata['result']==session,'Metadata session join')
    pipeline=pair['local_pipeline'][arm]
    need(identity(read(root/'output/capture.json'))==pipeline['session_metadata'],'Accepted metadata identity')
    need(identity(read(root/'output/result.json'))==pipeline['session_result'],'Accepted session identity')
    records={r['key']:r for r in metadata['records']}
    def raw_values(key):
        record=records[key]
        need(record['key']==key and record['path']=='raw/'+key+'.npz' and record['complete'] is True,'Exact record')
        raw=bound('output/'+record['path'])
        need(identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Record byte join')
        values=arrays(raw);wire=values['wire_u32']
        need(wire.dtype==np.dtype('<u4') and wire.shape==(1000*record['extent'],),'Raw wire ABI')
        decoded=wire.reshape(25,40,record['extent'],order='F').copy()
        if record['kind']=='u2':decoded=(decoded&65535).astype('<u2')
        need(np.array_equal(values['values'],decoded) and np.array_equal(captured[key],decoded),'Independent raw decode joins aggregate')
        return decoded
    local=ticks(raw_values('final_time_words'),10)
    rootstamps=ticks(raw_values('final_root_time'),2)
    need(np.all(rootstamps[:999]==0),'Only root has common stamps')
    rawrows=raw_values('final_csr_rowptr').reshape(1000,4)
    need(np.array_equal(rawrows,rowptr),'Exact original CSR rows bind owner term counts')
    tags=raw_values('final_owner_tag').reshape(1000)
    need(np.array_equal(tags,np.arange(1000)),'Exact owner identity')
    adjacent=delta(local[:,1:],local[:,:-1])
    need(np.all(adjacent>0) and np.all(adjacent<LIMIT),'All local clocks ordered')
    need(np.array_equal(adjacent.sum(axis=1),delta(local[:,-1],local[:,0])),'All owner telescoping')
    sequence=np.asarray([int(rootstamps[999,0]),*map(int,local[999,:9]),int(rootstamps[999,1]),int(local[999,9])],dtype='u8')
    gaps=delta(sequence[1:],sequence[:-1])
    need(np.all(gaps>0) and np.all(gaps<LIMIT),'Same-root common/local interleaving')
    common=int(delta(rootstamps[999,1],rootstamps[999,0]))
    need(common==pipeline['root_common_bracket_cycles'],'Raw common headline equals accepted pair')
    phase_idx={'setup_to_first_H':(0,3),'H1_distribution':(3,4),'H1_rows':(4,5),
               'H1_completion':(5,6),'H2_distribution':(6,7),'H2_rows':(7,8),'H2_completion':(8,9),
               'post_setup_consensus_local':(2,9),'two_H_local':(3,9),'complete_local':(0,9)}
    phases={k:delta(local[:,j],local[:,i]).astype('i8') for k,(i,j) in phase_idx.items()}
    common_parts={k:int(phases[k][999]) for k in ('H1_distribution','H1_rows','H1_completion','H2_distribution','H2_rows')}
    common_parts={'BOOT_to_first_H':int(delta(local[999,3],rootstamps[999,0])),**common_parts,
                  'H2_rows_done_to_root_DONE':int(delta(rootstamps[999,1],local[999,8]))}
    need(sum(common_parts.values())==common,'Exact common-root decomposition')
    slope=154 if arm=='dense' else 171
    residuals={}
    for epoch in (1,2):
        residual=phases[f'H{epoch}_rows']-(slope*terms+337)
        need(np.all(residual==0),'Exact observed row affine identity '+arm)
        residuals['H'+str(epoch)]=int(np.abs(residual).max())
    return dict(common_root_cycles=common,common_root_decomposition=common_parts,
                post_setup_consensus_to_root_DONE=int(delta(rootstamps[999,1],local[999,2])),
                first_H_entry_to_root_DONE=int(delta(rootstamps[999,1],local[999,3])),
                BOOT_broadcast_to_local_setup_start=int(delta(local[999,0],rootstamps[999,0])),
                final_root_DONE_to_local_completion=int(delta(local[999,9],rootstamps[999,1])),
                phases={k:summary(v) for k,v in phases.items()},
                observed_row_model=dict(cycles_per_term=slope,intercept=337,max_absolute_residual=residuals,
                                        observations=2000,universal_machine_model=False)),phases,local,rootstamps

def main():
    output=HERE/'new-pair-cost-evidence-v1'
    need(not output.exists(),'Fresh evidence namespace')
    data=arrays(read(WINDOW/'operator_harness_v1/fixture-v1/initialization.npz',INIT_SHA))
    terms=data['csr_rowptr'][:,3].astype('i8')
    need(terms.shape==(1000,) and int(terms.sum())==1259670,'Frozen term counts')
    result={};owner_data={'csr_terms':terms}
    for generation in ('new','old'):
        path=HERE/'matched-native-pair-v1.json' if generation=='new' else WINDOW/'matched-native-pair-v1.json'
        pair=json.loads(read(path,PAIR_PINS[generation]))
        need(pair['native_simulator_execution_proven'] is True and pair['actual_receipts_and_ACKs_joined'] is True,'Accepted actual pair')
        need(pair['observations_per_arm']==1 and not pair['publication_claim'],'Original limited scope')
        result[generation]={}
        for arm in ('dense','sparse'):
            folder=HERE.parent/(arm+'_runtime_v1') if generation=='new' else WINDOW/(arm+'_natural_runtime_v1')
            metrics,phases,local,root=read_arm(pair,folder,arm,terms,data['csr_rowptr'])
            result[generation][arm]=metrics
            owner_data.update({generation+'__'+arm+'__'+k:v for k,v in phases.items()})
            owner_data[generation+'__'+arm+'__ticks']=local
            owner_data[generation+'__'+arm+'__root_ticks']=root
        d,s=result[generation]['dense'],result[generation]['sparse']
        diff={key:s['common_root_decomposition'][key]-value for key,value in d['common_root_decomposition'].items()}
        need(sum(diff.values())==s['common_root_cycles']-d['common_root_cycles'],'Exact root gap decomposition')
        result[generation]['comparison']=dict(sparse_minus_dense=s['common_root_cycles']-d['common_root_cycles'],
            sparse_slower_percent=100*(s['common_root_cycles']/d['common_root_cycles']-1),common_root_phase_deltas=diff)
    result['new_vs_old_changed_policy_only']={}
    for arm in ('dense','sparse'):
        a,b=result['old'][arm],result['new'][arm]
        result['new_vs_old_changed_policy_only'][arm]=dict(old_cycles=a['common_root_cycles'],new_cycles=b['common_root_cycles'],
            reduction_percent=100*(1-b['common_root_cycles']/a['common_root_cycles']),
            phase_delta_new_minus_old={key:b['common_root_decomposition'][key]-v for key,v in a['common_root_decomposition'].items()})
    read(__file__)
    result.update(status='PASS_INDEPENDENT_RECEIPT_BOUND_NEW_PAIR_COST_REVIEW',owners=1000,observations_per_arm=1,
        row_observations_all_pairs=8000,source_identities=sources,
        limitations=['Accounting decomposition is not causal attribution.','No cross-PE absolute timestamp subtraction.',
          'Changed-policy comparison is not identical-fault-model speedup.','Distribution includes checks, reset and synchronization.',
          'Completion overhead includes waits for other PEs and agreements, not communication alone.',
          'No repeated trials, reuse break-even, full-solver, hardware, SDK-baseline or publication claim.'])
    output.mkdir()
    with (output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    with (output/'owner-data.npz').open('xb') as f:np.savez_compressed(f,**owner_data)
    print(json.dumps(dict(status=result['status'],new=result['new'],changed_policy=result['new_vs_old_changed_policy_only']),indent=2))

if __name__=='__main__':main()
