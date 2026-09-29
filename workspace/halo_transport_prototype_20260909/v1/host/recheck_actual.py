"""Independent check of retrieved tiny simulator outputs; no SDK or driver import."""
from pathlib import Path
import hashlib
import json
import tarfile
import numpy as np
from test_device_fixture_abi import independent_expected

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
RETRIEVED=ROOT/'device-evidence-v1'
PACKAGE=ROOT/'package-v1'
FIXTURE_SHA='39eea19f09521fd0a6125caac5ffbe560b88a5ac7eb51a7efc4b5e2b2e58e1a2'
PACKAGE_SHA='7394f3de507cb2fcd5bc151808f66d6c3629b47ec8aeb79411978898cc7dc369'


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def require(ok,message):
    if not ok:raise ValueError(message)


def main():
    output=HERE/'actual-recheck-v1';output.mkdir(exist_ok=False)
    result={'schema':'independent-actual-tiny-simulator-recheck-v1','status':'FAIL',
            'script_sha256':sha(Path(__file__)),'checks':{}}
    tracked={}
    try:
        retrieval_path=RETRIEVED/'retrieval_manifest.json'
        retrieval=json.loads(retrieval_path.read_bytes())
        tracked['retrieval_manifest']=retrieval_path
        for name,identity in retrieval.items():
            path=RETRIEVED/name
            require(path.is_file() and path.stat().st_size==identity['bytes'],'retrieval byte count: '+name)
            require(sha(path)==identity['sha256'],'retrieval hash: '+name)
            tracked['retrieved/'+name]=path
        package_path=PACKAGE/'package.tar.gz';tracked['package']=package_path
        require(sha(package_path)==PACKAGE_SHA,'frozen package digest')
        identity=json.loads((PACKAGE/'identity.json').read_bytes())
        require(identity=={'bytes':package_path.stat().st_size,'sha256':PACKAGE_SHA},'package identity ledger')
        package_manifest=json.loads((RETRIEVED/'package_manifest.json').read_bytes())
        with tarfile.open(package_path,'r:gz') as archive:
            require(set(archive.getnames())==set(package_manifest['files'])|{'package_manifest.json'},'package inventory')
            require(json.load(archive.extractfile('package_manifest.json'))==package_manifest,'manifest bound to frozen package')
            for name,identity in package_manifest['files'].items():
                wire=archive.extractfile(name).read()
                require(len(wire)==identity['bytes'] and hashlib.sha256(wire).hexdigest()==identity['sha256'],'packaged source identity: '+name)
                require((RETRIEVED/name).read_bytes()==wire,'retrieved packaged file differs: '+name)
        fixture_path=RETRIEVED/'toy-fixture.json'
        require(sha(fixture_path)==FIXTURE_SHA,'fixture digest')
        fixture=json.loads(fixture_path.read_bytes())
        baseline=HERE/'evidence-v1/toy-fixture.json';tracked['host_fixture']=baseline
        require(sha(baseline)==FIXTURE_SHA,'independent host fixture digest')
        result['input_hashes_before']={name:sha(path) for name,path in tracked.items()}
        result['checks']['retrieval_manifest_files']=len(retrieval)
        result['checks']['exact_packaged_sources']=len(package_manifest['files'])
        operation=json.loads((RETRIEVED/'operation.json').read_bytes())
        require(operation=={'status':'PASS_TINY_SIMULATOR_HALO','compile_invocations':1,'runtime_sessions_requested':1},'operation outcome')
        for phase in ('compile','runtime'):
            record=json.loads((RETRIEVED/f'logs/{phase}.status.json').read_bytes())
            require(record['returncode']==0 and record['timeout'] is False,phase+' exit status')
        reported=json.loads((RETRIEVED/'runtime-output/result.json').read_bytes())
        require(reported['status']=='PASS_TINY_SIMULATOR_HALO' and len(reported['checks'])==32 and all(reported['checks'].values()),'reported32 checks')
        with np.load(RETRIEVED/'runtime-output/raw.npz',allow_pickle=False) as z:
            raw={name:z[name] for name in z.files}
        dense,global_bits,halos,staged=independent_expected(fixture)
        expected={'halo_bits_history':staged.reshape(4,72),
            'seen_history':np.asarray([[(1<<(len(h)+3))-1]*3 for h in halos],dtype=np.uint32),
            'error_history':np.zeros((4,24),dtype=np.uint32),
            'config_result':np.tile(np.asarray([4,0,0],dtype=np.float32),(4,1)),
            'barrier_history':np.tile(np.asarray([[4,4*s,0] for s in range(1,13)],dtype=np.float32).ravel(),(4,1))}
        statuses=[]
        for owner in range(4):
            sends=[len([g for g in halos[dest] if g//3==owner]) for dest in range(4)]
            receives=[sum(g//3==source for g in halos[owner]) for source in range(4)]
            statuses.append([1,3,4,3*sum(v>0 for v in sends),3*sum(v>0 for v in receives),3*sum(sends),3*sum(receives),0])
        expected['status']=np.asarray(statuses,dtype=np.uint32)
        tx=np.full((4,3,4,9),0xdeadbeef,dtype=np.uint32);rx=np.full_like(tx,0xdeadbeef)
        packet_count=0;entry_count=0
        # Reconstruct source-to-destination batches from the separate dense graph,
        # not from the driver's expected_histories or fixture packet trace list.
        for epoch in range(3):
            for source in range(4):
                for destination in range(4):
                    remote=[g for g in halos[destination] if g//3==source]
                    if not remote:continue
                    packet=[]
                    for g in remote:
                        slot=3+halos[destination].index(g)
                        packet.extend([((epoch+1)<<16)|slot,*global_bits[epoch,g].tolist()])
                    tx[source,epoch,destination,:len(packet)]=packet
                    rx[destination,epoch,source,:len(packet)]=packet
                    packet_count+=1;entry_count+=len(remote)
        expected['tx_history']=tx.reshape(4,108);expected['rx_history']=rx.reshape(4,108)
        require(set(raw)==set(expected),'exact returned array inventory')
        array_checks={}
        for name,want in expected.items():
            got=raw[name]
            require(got.shape==want.shape and got.dtype==want.dtype,'raw shape/dtype: '+name)
            mismatch=int(np.count_nonzero(got.view(np.uint32)!=want.view(np.uint32)))
            require(mismatch==0,'bit mismatch: '+name)
            array_checks[name]={'shape':list(got.shape),'dtype':str(got.dtype),'u32_words_checked':got.size,'mismatches':mismatch}
        result['array_checks']=array_checks
        reported_spmv={(r['owner'],r['epoch'],r['rhs']):r['result_bits'] for r in reported['host_post_readback_spmv']}
        require(len(reported_spmv)==24,'reported host arithmetic inventory')
        arithmetic_checks=0
        for owner in range(4):
            columns=list(range(owner*3,owner*3+3))+halos[owner]
            returned=raw['halo_bits_history'][owner].reshape(3,12,2)
            for epoch in range(3):
                for rhs,label in enumerate(('s','t')):
                    gathered=np.zeros(12,dtype=np.float32)
                    gathered[columns]=returned[epoch,:len(columns),rhs].view(np.float32)
                    got=[]
                    for row in range(3*owner,3*owner+3):
                        acc=np.float32(0)
                        for column in range(12):
                            if dense[row,column]!=0:acc=np.float32(acc+np.float32(dense[row,column]*gathered[column]))
                        got.append(acc)
                    bits=np.asarray(got,dtype=np.float32).view(np.uint32)
                    require(np.array_equal(bits,reported_spmv[(owner,epoch+1,label)]),'independent host arithmetic result')
                    arithmetic_checks+=len(bits)
        result.update(status='PASS_INDEPENDENT_ACTUAL_SIMULATOR_READBACK',
            returned_arrays_checked=8,returned_u32_words_checked=sum(v.size for v in raw.values()),
            owners=4,epochs=3,collective_rounds=13,per_owner_collective_results_checked=52,
            packet_groups_checked=packet_count,paired_entries_checked=entry_count,
            halo_payload_fp32_words_checked=2*entry_count,host_spmv_scalar_results_checked=arithmetic_checks,
            scope='Actual tiny staged simulator communication; full FP32 bit transport and reduction coexistence. No device SpMV/PCG, scalable protocol, timing or physical-hardware claim.')
    except Exception as error:
        result['error']=f'{type(error).__name__}: {error}'
    after={name:sha(path) for name,path in tracked.items()}
    result['input_hashes_after']=after
    result['input_hashes_unchanged']=after==result.get('input_hashes_before')
    if not result['input_hashes_unchanged']:result['status']='FAIL'
    with (output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result.get(k) for k in ('status','returned_arrays_checked','returned_u32_words_checked',
        'packet_groups_checked','paired_entries_checked','host_spmv_scalar_results_checked','input_hashes_unchanged','error')},indent=2))
    return 0 if result['status'].startswith('PASS') else 1


if __name__=='__main__':raise SystemExit(main())
