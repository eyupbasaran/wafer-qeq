"""V2 local audit: full dynamic results; fixed static prefixes do not prove tails."""
import argparse
import json
from pathlib import Path
import numpy as np
import contract as c

def expected_status(init,arm):
    out=np.zeros((1000,40),dtype='<u4')
    for owner in range(1000):
        s=out[owner]
        s[[0,1,3,4,6,7,8,9,10,11,14,15,16,17,38,39]]=[1,1,5,2,1,2,2,6,2*int(init['csr_rowptr'][owner,3]),2,6,26,39,24,1,6]
        if arm=='sparse':
            x=owner%40
            htx=(x+1 if x<39 else 0)+(40-x if x>0 else 0)
            tx=init['outgoing_counts'][owner].astype('i8');rx=init['incoming_counts'][owner].astype('i8')
            vtx=int(np.count_nonzero(tx));vrx=int(np.count_nonzero(rx))
            s[18]=s[19]=htx+vtx;s[20]=s[21]=39+vrx
            s[22]=3*htx+int(tx.sum())+vtx;s[23]=117+int(rx.sum())+vrx
            s[24]=126-int(s[18]);s[25]=126-int(s[20]);s[26]=vtx;s[27]=vrx;s[28]=init['compact_slots'][owner]
    if arm=='sparse':
        c.need(int(out[:,22].sum())==int(out[:,23].sum())==1165210,'Exact prospective one-H global link-word census')
    return out.reshape(25,40,40)

def terminal(capture,inputs,init,arm,oracle):
    protocol=c.check_capture(capture,inputs,init,arm)
    want=expected_status(init,arm)
    c.need(np.array_equal(capture['final_status'],want),'All40000 terminal status words exactly expected')
    c.need(np.all(capture['final_lifecycle']==[1,2,2,0]),'One start, two retired epochs, no errors')
    for key,values in (('precheck_result',[1000,1000,0,0]),('ready_result',[1000,2000,0,0]),('done_result',[1000,2000,0,0])):
        words=np.asarray(values,dtype='<f4').view('<u4')
        c.need(np.all(capture['final_'+key]==words),'All-owner exact final agreement '+key)
    c.need(oracle['output_bits'].shape==(25,40,6) and oracle['output_bits'].dtype==np.dtype('<u4'),'Local oracle ABI')
    c.need(np.array_equal(capture['final_output_bits'],oracle['output_bits']),'All6000 output words equal independent Neumaier oracle')
    root=capture['final_root_time'];others=root.copy();others[24,39]=0
    c.need(not np.any(others),'Common root bracket only written at actual root')
    t=capture['final_time_words'].reshape(25,40,10,3).astype('u8')
    timestamps=t[:,:,:,0]+(t[:,:,:,1]<<np.uint64(16))+(t[:,:,:,2]<<np.uint64(32))
    delta=(timestamps[:,:,1:]-timestamps[:,:,:-1])&np.uint64((1<<48)-1)
    c.need(np.all(delta>0) and np.all(delta<(1<<40)),'Ordered all1000 local timestamp stages with plausible bounded intervals')
    r=root[24,39].reshape(2,3).astype('u8');r=r[:,0]+(r[:,1]<<np.uint64(16))+(r[:,2]<<np.uint64(32))
    duration=int((int(r[1])-int(r[0]))%2**48)
    c.need(0<duration<2**40,'Positive bounded synchronized common bracket')
    return dict(**protocol,all40000_terminal_status_words_exact=True,all6000_output_words_exact=True,
        root_common_bracket_cycles=duration,all1000_local_clocks_ordered=True,
        primary_scope='Initial BOOT root-before-broadcast to final DONE root-before-broadcast; setup and two H included; initial BOOT reduction and final broadcast tail excluded',
        no_cross_PE_absolute_timestamp_subtraction=True,new_solver_runs=0,hardware_execution=False)

def audit(folder,fixture,arm,manifest_sha):
    folder=Path(folder);fixture=Path(fixture)
    c.need(manifest_sha==c.FIXTURE_SHA,'Fixed fixture admission')
    inp,init,m=c.load_inputs(fixture)
    raw=c.read(fixture/'oracle-LOCAL-ONLY.npz');c.need(c.identity(raw)==m['artifacts']['oracle-LOCAL-ONLY.npz'],'Frozen local oracle archive')
    oracle=c.arrays(raw)
    result_raw=c.read(folder/'result.json');result=c.closed_json(result_raw)
    meta_raw=c.read(folder/'capture.json');meta=c.closed_json(meta_raw)
    c.need(meta['result']==result and result['status']=='PASS_TWO_H_READBACK_V2_ONLY' and result['arm']==arm,'Complete v2 host session')
    c.need(result['readback_protocol']=='v2_fixed_static_prefixes_full_dynamic' and
        result['full_runtime_CSR_persistence_verified'] is False and result['full_runtime_metadata_persistence_verified'] is False and
        result['unread_static_tail_bytes_observed'] is False,'Explicit fixed static-prefix evidence limit')
    c.need(result['error'] is None and result['stop_error'] is None and result['sdk_stop_returned'] is True and result['readback_complete'] is True,'Clean native-readback host lifecycle')
    rows=c.plan(arm);expected_counts=dict(constructors=1,loads=1,runs=1,h2d=2,launches=1,d2h=len(rows),stops=1)
    c.need(result['counters']==expected_counts and meta['read_plan']==rows,'Fixed no-retry session/read plan')
    c.need(result['compiler_invocations']==result['expected_output_h2d']==result['matrix_h2d']==0 and result['automatic_retry'] is False,'No hidden compiler/expected-result upload')
    raw=c.read(folder/'capture.npz');pin={k:result['capture'][k] for k in ('bytes','sha256')};c.need(c.identity(raw)==pin,'Capture bytes')
    capture=c.arrays(raw);c.need(len(meta['records'])==len(rows),'Every raw transfer saved')
    files={p.relative_to(folder/'raw').as_posix() for p in (folder/'raw').iterdir() if p.is_file()}
    c.need(files=={r['key']+'.npz' for r in rows},'Closed raw directory')
    for row,record in zip(rows,meta['records']):
        for key,value in row.items():c.need(record[key]==value,'Raw record grammar '+key)
        c.need(record['complete'] is True and record['path']=='raw/'+row['key']+'.npz','Complete canonical raw record')
        raw=c.read(folder/record['path']);c.need(c.identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Raw identity')
        pair=c.arrays(raw);c.need(set(pair)=={'wire_u32','values'},'Closed raw archive')
        decoded=c.decode(pair['wire_u32'],row)
        c.need(np.array_equal(decoded,pair['values']) and np.array_equal(decoded,capture[row['key']]),'Every raw wire word joined to capture')
    ops=meta['operations'];c.need(all(v['complete'] is True for v in ops),'Every host operation returned')
    names=[v['operation'] for v in ops]
    expected=['constructor','load','run']+['d2h']*sum(r['key'].startswith('initial_') for r in rows)+['h2d']*2+['d2h']*2+['launch']+['d2h']*sum(r['key'].startswith('final_') for r in rows)+['stop']
    c.need(names==expected,'Exact operation sequence, one external entry, no host gaps between H')
    c.need([v['symbol'] for v in ops if v['operation']=='h2d']==['input_bits','run_config'],'Input-only H2D inventory')
    detail=terminal(capture,inp,init,arm,oracle)
    return dict(status='PASS_LOCAL_RAW_TWO_H_V2_AUDIT_PENDING_OUTER_CUSTODY',arm=arm,fixture_manifest_sha256=c.FIXTURE_SHA,
        session_result=c.identity(result_raw),session_metadata=c.identity(meta_raw),**detail,
        external_receipt_ack_fatal_and_source_ELF_binding_required=True,native_execution_proven=False,
        performance_claimed=False,source_identity=c.identity(c.read(__file__)))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True)
    p.add_argument('--arm',choices=('dense','sparse'),required=True);p.add_argument('--manifest-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();result=audit(a.capture,a.fixture,a.arm,a.manifest_sha256)
    with a.output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result))
