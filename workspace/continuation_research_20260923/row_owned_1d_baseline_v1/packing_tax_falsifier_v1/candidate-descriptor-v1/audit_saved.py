"""Local-only complete packet/compact audit; no native launches or H products."""
import argparse,io,json
from pathlib import Path
import numpy as np
import contract as c
ORACLE_SHA='42e92450b263754f5010344b24cf79e827e6312b91c8226efc693a469294f5cf'

def durations(wire):
    c.need(wire.shape==(30,) and wire.dtype==np.dtype('<u4'),'Raw MEMCPY16 clocks')
    low=wire.astype('u8')&65535;v=low.reshape(10,3)
    ticks=v[:,0]+(v[:,1]<<16)+(v[:,2]<<32)
    pairs=[int((int(ticks[2*j+1])-int(ticks[2*j]))%2**48) for j in range(5)]
    c.need(all(x<2**40 for x in pairs),'Finite unwrapped local intervals')
    return pairs

def planned_operations(items):
    ops=[]
    def transfer(op,names):
        ops.extend(dict(op=op,name=n,words=int(np.prod(c.SHAPES[n]))) for n in names)
    for item in items:
        transfer('h2d',tuple(item['upload'])+('run_config',));transfer('d2h',c.PRE)
        for step in range(25):
            if step:transfer('h2d',('rx_bits','run_config'))
            entry='begin_case' if step==0 else 'step_band'
            for op in ('launch_started','launch_completed'):ops.append(dict(op=op,entry=entry,case=item['case']['case_id'],step=step))
            transfer('d2h',c.BEGIN if step==0 else c.STEP)
        transfer('d2h',c.END)
    return ops

def audit(folder,fixture,result_sha,fixture_sha,oracle_path):
    folder=Path(folder);fixture=Path(fixture);pins={}
    def get(p):
        raw=c.read(p);pins[str(Path(p).resolve())]=c.ident(raw);return raw
    raw=get(folder/'result.json');c.need(c.ident(raw)['sha256']==result_sha,'Explicit actual result pin')
    result=json.loads(raw);session=json.loads(get(folder/'session.json'))
    c.need(result['status']==c.STATUS and result['primary_error'] is None and result['stop_error'] is None and result['sdk_stop_returned'] is True,'Successful closed SDK session')
    c.need((result['completed_cases'],result['completed_calls'])==(14,350),'Complete fixed denominator')
    c.need(result['fixture_sha256']==fixture_sha and result['abi']==2 and result['input_sha256']==c.INPUT_SHA,'Result input provenance')
    c.need(session['primary_error'] is None and session['stop_error'] is None and (session['completed_cases'],session['completed_calls'])==(14,350),'Session outcome joins')
    meta,items=c.load_fixture(fixture,fixture_sha)
    for name in ('manifest.json','descriptors.npz','scalar/manifest.json','scalar/inputs.npz'):get(fixture/name)
    c.need(result['descriptor_archive_sha256']==meta['descriptor_archive']['sha256'],'Result descriptor archive')
    oracle_raw=get(oracle_path);c.need(c.ident(oracle_raw)['sha256']==ORACLE_SHA and c.ident(oracle_raw)==meta['host_only_oracle'],'Exact local-only oracle')
    with np.load(io.BytesIO(oracle_raw),allow_pickle=False) as z:oracle={k:z[k].copy() for k in z.files}
    c.need(session['operations']==planned_operations(items),'Exact closed transfer/launch order')
    records={r['file']:r for r in session['records']};c.need(len(records)==len(session['records'])==378,'Every capture exactly once')
    expected_files={'result.json','session.json'}|set(records)
    c.need({p.name for p in folder.iterdir() if p.is_file()}==expected_files,'Closed runtime file inventory')
    def capture(name,names):
        r=records[name];b=get(folder/name);c.need(r['complete'] is True and c.ident(b)=={k:r[k] for k in ('bytes','sha256')},'Complete exact raw archive')
        with np.load(io.BytesIO(b),allow_pickle=False) as z:a={k:z[k].copy() for k in z.files}
        c.need(set(a)==set(names),'Closed capture ABI')
        for n in names:c.need(a[n].shape==c.SHAPES[n] and a[n].dtype==np.dtype('<u4'),'Exact wire ABI')
        return a
    reports=[]
    for item in items:
        case=item['case'];key=case['case_id'];y=case['owner']//40
        pre=capture(key+'-before.npz',c.PRE)
        for n,v in {**item['upload'],'run_config':c.config(case)}.items():c.need(c.wire_same(n,pre[n],v),'Initial input echo')
        all_clocks=[];packet_words=0
        for step in range(25):
            a=capture(key+f'-step{step:02}.npz',c.BEGIN if step==0 else c.STEP);c.validate_capture(item,step,a)
            targets=(('tx0',y),('tx1',25)) if step==0 else (('tx0',int(item['inputs']['source_order'][step-1])),)
            for n,index in targets:
                expected=oracle[key+'__forward_bits'][index];c.need(c.same(a[n],expected),'Every initial/forwarded packet word')
                packet_words+=len(expected)
            d=durations(a['time_words']);used=5 if step==0 else 3
            c.need(all(x>0 for x in d[:used]) and all(x==0 for x in d[used:]),'Only used clock pairs advance')
            all_clocks.append(d)
        end=capture(key+'-after.npz',c.END)
        for n,v in item['upload'].items():c.need(c.wire_same(n,end[n],v),'Full metadata/row persistence')
        expected=oracle[key+'__compact_bits'];full=np.full((c.CAP,2),c.POISON,dtype='<u4');full[:len(expected)]=expected
        c.need(c.same(end['compact_bits'],full.reshape(-1)),'All compact active/inactive/tail words')
        valid=np.zeros(40,dtype='<u4');expvalid=oracle[key+'__valid_bits'];valid[:len(expvalid)]=expvalid
        c.need(c.same(end['valid_bits'],valid),'Every compact validity bit')
        processing=sum(all_clocks[0][2:])+sum(t[2] for t in all_clocks[1:])
        reports.append(dict(**case,local_processing_cycles=processing,metadata_and_entry_validation_cycles=sum(t[0] for t in all_clocks),
                            reset_cycles=sum(t[1] for t in all_clocks),all_segment_cycles=all_clocks,
                            exact_forward_words_audited=packet_words,exact_compact_words_audited=2552))
    for path,pin in pins.items():c.need(c.ident(c.read(path))==pin,'Inputs unchanged after audit')
    return dict(status='PASS_ALL_ABI2_DESCRIPTOR_PACKING_RAW_WORDS_AND_LOCAL_CLOCKS',cases=reports,input_files=pins,
                complete_case_denominator=14,entries_audited=350,NoC_measured=False,whole_halo_speedup=False,
                formal_integrated_lower_bound=False,production_memory_fit=False,native_custody_join_required=True,
                timer_overhead_included=True,scientific_products=0)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--result-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--fixture-manifest-sha256',required=True);p.add_argument('--oracle-local-only',type=Path,required=True)
    a=p.parse_args();r=audit(a.capture,a.fixture,a.result_sha256,a.fixture_manifest_sha256,a.oracle_local_only);c.save(a.output,r);print(json.dumps(dict(status=r['status'],cases=len(r['cases']))))
