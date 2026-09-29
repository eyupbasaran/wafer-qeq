"""Saved-only matched packing comparison; no simulator, network or solver calls."""
import argparse
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PACK=HERE.parent
BASE=PACK.parent
SCALAR_FINAL='2666390be80587f2a9317eb4c0aafc36c6c26b62b3d967e7e2ccb70f0670bea8'
SCALAR_FIXTURE='254e0af3a7f6b9b2594fa76acf08972d5fef9d82cf734a786e06b0fede6b9040'
DSD_FIXTURE='3241d346724e4ec5093660d53e3ff3289f193c0211a4ad2d115ab6f4287a4ef7'
SCALAR_LOCAL='PASS_ALL_PACKING_TAX_RAW_WORDS_AND_LOCAL_CLOCKS'
DSD_LOCAL='PASS_ALL_ABI2_DESCRIPTOR_PACKING_RAW_WORDS_AND_LOCAL_CLOCKS'
FIELDS=('case_id','mapping','owner','rhs','epoch','selection_rules')

def need(v,label):
    if not v:raise ValueError(label)

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def cost(row):
    clocks=row['all_segment_cycles']
    need(len(clocks)==25 and all(len(x)==5 for x in clocks),'All25 entry clock arrays')
    for step,values in enumerate(clocks):
        n=5 if step==0 else 3
        need(all(type(x) is int and 0<x<2**40 for x in values[:n]) and all(type(x) is int and x==0 for x in values[n:]),'Positive used and zero unused intervals')
    processing=sum(clocks[0][2:])+sum(x[2] for x in clocks[1:])
    metadata=sum(x[0] for x in clocks)
    reset=sum(x[1] for x in clocks)
    for key,value in [('local_processing_cycles',processing),('metadata_and_entry_validation_cycles',metadata),('reset_cycles',reset)]:
        need(row[key]==value,'Recomputed cost '+key)
    return dict(processing=processing,metadata_and_entry_validation=metadata,reset=reset,
        sum_of_measured_segments=processing+metadata+reset,
        begin_metadata=clocks[0][0],later_entry_validation=sum(x[0] for x in clocks[1:]))

def compare(scalar,dsd,cases):
    for report,status in [(scalar,SCALAR_LOCAL),(dsd,DSD_LOCAL)]:
        need(report['status']==status and report['complete_case_denominator']==14 and report['entries_audited']==350,'Complete admitted14/350 report')
        need(report['scientific_products']==0 and report['NoC_measured'] is False,'Packing-only scope')
        need(len(report['cases'])==14,'No subset comparison')
    need(len(cases)==14 and len({x['case_id'] for x in cases})==14,'Fixed unique14 cases')
    rows=[]
    for expected,left,right in zip(cases,scalar['cases'],dsd['cases']):
        for key in FIELDS:need(left[key]==right[key]==expected[key],'Matched order/input '+key)
        a,b=cost(left),cost(right)
        need(left['exact_forward_words_audited']==right['exact_forward_words_audited'] and
             left['exact_compact_words_audited']==right['exact_compact_words_audited']==2552,'Same complete output workload')
        rows.append(dict(**{k:expected[k] for k in FIELDS},scalar=a,dsd=b,
            processing_ratio_scalar_over_dsd=a['processing']/b['processing'],
            measured_segment_ratio_scalar_over_dsd=a['sum_of_measured_segments']/b['sum_of_measured_segments'],
            dsd_processing_fewer_cycles=b['processing']<a['processing'],
            dsd_all_measured_segments_fewer_cycles=b['sum_of_measured_segments']<a['sum_of_measured_segments']))
    return dict(status='PASS_MATCHED14_PACKING_SEGMENT_COMPARISON_ONLY',cases=rows,
        processing_wins=sum(x['dsd_processing_fewer_cycles'] for x in rows),
        measured_segment_wins=sum(x['dsd_all_measured_segments_fewer_cycles'] for x in rows),
        complete_case_denominator=14,whole_entry_elapsed_measured=False,host_transfers_included=False,
        NoC_measured=False,whole_halo_speedup=False,full_solver_speedup=False,
        production_memory_fit=False,statistical_performance_claim=False,
        setup_amortization_measured=False,dense_comparator_used=False,
        interpretation='Two instrumented implementations with retained checks; DSD adds descriptor validation in metadata. Ratios are descriptive local segment ratios, not integrated speedups.')

def run(dsd_final_path,dsd_sha,dsd_control,output):
    output=Path(output);need(not output.exists(),'Fresh comparison output');pins={}
    def get(path,sha=None):
        path=Path(path).resolve();need(path.is_file() and not path.is_symlink() and path.stat().st_size<=64*1024**2,'Bounded regular input')
        raw=path.read_bytes();pin=identity(raw);need(sha is None or pin['sha256']==sha,'Explicit input SHA');pins[str(path)]=pin;return raw
    def read(path,sha=None):return json.loads(get(path,sha))
    sm=read(PACK/'fixture-v1/manifest.json',SCALAR_FIXTURE)
    dm=read(PACK/'descriptor_dsd_preview_v1/host_adapter_v1/inputs-v1/manifest.json',DSD_FIXTURE)
    need(sm['cases']==dm['cases'] and dm['scalar_fixture_sha256']==SCALAR_FIXTURE,'Prospectively identical14 cases')
    need(dm['scalar_input_sha256']==sm['input_archive']['sha256'] and dm['host_only_oracle']==sm['host_only_oracle'],'Same input words and complete output oracle')
    need(identity(get(PACK/'fixture-v1/inputs.npz'))==sm['input_archive'],'Preserved scalar input words')
    need(dm['descriptor_capacity']==834 and dm['added_PE_payload_bytes']==5112,'Single fixed uniform descriptor capacity')
    scalar_path=BASE/'packing-tax-final-audit-v2/result.json'
    finals=[(read(scalar_path,SCALAR_FINAL),BASE/'packing_tax_runtime_control_v2'),(read(dsd_final_path,dsd_sha),Path(dsd_control))]
    statuses=('PASS_NATIVE_ISOLATED_PACKING_MICROKERNEL','PASS_NATIVE_ISOLATED_DESCRIPTOR_PACKING_MICROKERNEL')
    for (final,control),status in zip(finals,statuses):
        need(final['status']==status,'Exact successful final classification')
        need(final['native_execution_proven'] is True and final['all_results_acknowledged'] is True and final['hardware_execution'] is False,'Closed native simulator qualification')
        receipt=read(control/'runtime-v1/retrieved/retrieval-manifest.json',final['runtime_receipt_sha256'])
        ack=read(control/'acknowledgement-v1/result.json')
        need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==final['runtime_receipt_sha256'] and ack['all_jobs_received'] is True and ack['remote_completion_confirmed'] is True,'Exact successful ACK')
        need(ack['acknowledged_operation_returncode']==0 and ack['final_shutdown_requested'] is False,'Successful preserved operation')
        local=final['local']
        for name,pin in local['input_files'].items():need(identity(get(name))==pin,'All raw-audit inputs preserved')
        # Both canonical finalizers already replay full custody and raw words.
        # This leaf additionally binds every returned file it reads to the receipt.
        root=(control/'runtime-v1/retrieved').resolve()
        for name,pin in local['input_files'].items():
            path=Path(name).resolve()
            if path.is_relative_to(root):need(receipt['files'][path.relative_to(root).as_posix()]==pin,'Raw input/receipt join')
    result=compare(finals[0][0]['local'],finals[1][0]['local'],sm['cases'])
    result.update(scalar_final_sha256=SCALAR_FINAL,dsd_final_sha256=dsd_sha,
        added_declared_descriptor_payload_bytes=5112,input_files=pins,native_custody_joined=True)
    for name,pin in pins.items():need(identity(Path(name).read_bytes())==pin,'Inputs unchanged after comparison')
    with output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--dsd-final',required=True,type=Path);p.add_argument('--dsd-final-sha256',required=True)
    p.add_argument('--dsd-runtime-control',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();r=run(a.dsd_final,a.dsd_final_sha256,a.dsd_runtime_control,a.output);print(json.dumps({k:r[k] for k in ('status','processing_wins','measured_segment_wins')}))
