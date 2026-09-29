"""Saved-only independent clock-word replay; imports no driver, oracle or prior audit."""
import argparse,hashlib,io,json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent;PACK=HERE.parent;BASE=PACK.parent
FINAL_PINS={
 'scalar':'2666390be80587f2a9317eb4c0aafc36c6c26b62b3d967e7e2ccb70f0670bea8',
 'dsd':'fa79610888877c1b1200fb73e84c1dfab0e19a1a8c0388bcbafb002ebddda7f0'}
COMPARE_SHA='ef9dcaad949c14141673268de844447bfa42e57a316951168a9eb438b59f6ea0'
FIXTURE_SHA='254e0af3a7f6b9b2594fa76acf08972d5fef9d82cf734a786e06b0fede6b9040'
FINAL_NAMES={'scalar':'packing-tax-final-audit-v2','dsd':'packing-tax-dsd-final-audit-v1'}
CONTROL_NAMES={'scalar':'packing_tax_runtime_control_v2','dsd':'packing_tax_dsd_runtime_control_v1'}
FINAL_STATUSES={'scalar':'PASS_NATIVE_ISOLATED_PACKING_MICROKERNEL','dsd':'PASS_NATIVE_ISOLATED_DESCRIPTOR_PACKING_MICROKERNEL'}
CASE_FIELDS=('case_id','mapping','owner','rhs','epoch','selection_rules')
MOD=1<<48

def need(value,message):
 if not bool(value):raise ValueError(message)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def decode(wire,step):
 need(type(step) is int and 0<=step<25,'Fixed entry index')
 need(wire.dtype==np.dtype('<u4') and wire.shape==(30,),'Raw thirty-word MEMCPY16 ABI')
 # SDK upper halves are padding, not clock bits. Decode independently with Python ints.
 low=[int(x)&0xffff for x in wire]
 ticks=[low[k]+65536*low[k+1]+4294967296*low[k+2] for k in range(0,30,3)]
 count=5 if step==0 else 3
 need(all(x==0 for x in ticks[2*count:]),'Unused timestamp triples are zero')
 deltas=[(ticks[j+1]-ticks[j])%MOD for j in range(2*count-1)]
 need(all(x<(1<<40) for x in deltas),'No ambiguous reversed/large adjacent interval')
 pairs=deltas[::2];gaps=deltas[1::2]
 need(all(x>0 for x in pairs),'Positive used measured intervals')
 span=(ticks[2*count-1]-ticks[0])%MOD
 need(span<(1<<40) and span==sum(pairs)+sum(gaps),'Exact first-to-last span decomposition')
 return dict(pairs=pairs+[0]*(5-count),between_pair_gaps=gaps,
  first_to_last_stamp_cycles=span,excluded_between_pair_cycles=sum(gaps))

def aggregate(entries):
 need(len(entries)==25,'Every entry in a case')
 a=[r['pairs'] for r in entries]
 result=dict(processing=sum(a[0][2:])+sum(r[2] for r in a[1:]),
  metadata_and_entry_validation=sum(r[0] for r in a),reset=sum(r[1] for r in a),
  begin_metadata=a[0][0],later_entry_validation=sum(r[0] for r in a[1:]))
 result['sum_of_measured_segments']=result['processing']+result['metadata_and_entry_validation']+result['reset']
 return result

def verify(output):
 output=Path(output);need(not output.exists(),'Exclusive new audit output');pins={}
 def get(path,expected=None):
  path=Path(path).resolve();need(path.is_file() and not path.is_symlink() and path.stat().st_size<=64*1024**2,'Bounded regular input')
  a=path.stat();raw=path.read_bytes();b=path.stat();need((a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns),'Stable input read')
  actual=ident(raw);need(expected is None or actual==expected or actual['sha256']==expected,'Exact input identity '+str(path))
  if str(path) in pins:need(pins[str(path)]==actual,'Repeated input unchanged')
  pins[str(path)]=actual;return raw
 def read(path,expected=None):return json.loads(get(path,expected))
 fixture=read(PACK/'fixture-v1/manifest.json',FIXTURE_SHA);cases=fixture['cases']
 need(len(cases)==14 and len({c['case_id'] for c in cases})==14,'Fixed unique fourteen cases')
 compared=read(PACK/'scalar_dsd_comparison_v1/result-v1.json',COMPARE_SHA)
 need(compared['status']=='PASS_MATCHED14_PACKING_SEGMENT_COMPARISON_ONLY' and len(compared['cases'])==14,'Complete matched comparison')
 arms={}
 for arm in ('scalar','dsd'):
  final=read(BASE/FINAL_NAMES[arm]/'result.json',FINAL_PINS[arm]);control=BASE/CONTROL_NAMES[arm]
  need(final['status']==FINAL_STATUSES[arm] and final['native_execution_proven'] is True and final['all_results_acknowledged'] is True and final['hardware_execution'] is False,'Canonical simulator qualification')
  returned=(control/'runtime-v1/retrieved').resolve();receipt=read(returned/'retrieval-manifest.json',final['runtime_receipt_sha256'])
  ack=read(control/'acknowledgement-v1/result.json')
  need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==final['runtime_receipt_sha256']
   and ack['job']==receipt['job'] and ack['all_jobs_received'] is True and ack['remote_completion_confirmed'] is True
   and ack['acknowledged_operation_returncode']==0 and ack['shutdown_timer_cancelled'] is True
   and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None,'Exact successful unarmed ACK')
  local=final['local'];need(local['entries_audited']==350 and local['complete_case_denominator']==14 and len(local['cases'])==14,'Full raw audit denominator')
  for filename,pin in local['input_files'].items():
   path=Path(filename).resolve();get(path,pin)
   if path.is_relative_to(returned):need(receipt['files'][path.relative_to(returned).as_posix()]==pin,'Every read returned input joins receipt')
  folder=returned/'output';session=read(folder/'session.json',receipt['files']['output/session.json'])
  need(session['completed_calls']==350 and session['completed_cases']==14 and session['primary_error'] is None and session['stop_error'] is None,'Closed complete session')
  records={r['file']:r for r in session['records']};need(len(records)==len(session['records'])==378,'Unique closed raw capture census')
  rows=[]
  for index,case in enumerate(cases):
   saved=local['cases'][index];expected=compared['cases'][index]
   for key in CASE_FIELDS:need(saved[key]==expected[key]==case[key],'Same fixed case/order '+key)
   entries=[]
   for step in range(25):
    name=case['case_id']+f'-step{step:02}.npz';record=records[name];need(record['complete'] is True,'Complete step capture')
    identity={k:record[k] for k in ('bytes','sha256')};need(identity==receipt['files']['output/'+name],'Clock archive/receipt binding')
    raw=get(folder/name,identity)
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:wire=z['time_words'].copy()
    decoded=decode(wire,step);need(decoded['pairs']==saved['all_segment_cycles'][step],'Independent raw decode equals published pair cycles')
    entries.append(decoded)
   totals=aggregate(entries);need(totals==expected[arm],'All six matched cost fields rederive from raw wire')
   for key,field in (('processing','local_processing_cycles'),('metadata_and_entry_validation','metadata_and_entry_validation_cycles'),('reset','reset_cycles')):
    need(totals[key]==saved[field],'Published raw-audit total '+key)
   span=sum(e['first_to_last_stamp_cycles'] for e in entries);gap=sum(e['excluded_between_pair_cycles'] for e in entries)
   need(span==totals['sum_of_measured_segments']+gap,'Complete per-case span accounting')
   rows.append(dict(**{k:case[k] for k in CASE_FIELDS},totals=totals,entries=entries,
    sum_first_to_last_entry_spans=span,sum_excluded_between_pair_gaps=gap))
  arms[arm]=dict(runtime_receipt_sha256=final['runtime_receipt_sha256'],cases=rows)
 wins=totalwins=0
 for i,row in enumerate(compared['cases']):
  a,b=(arms[arm]['cases'][i]['totals'] for arm in ('scalar','dsd'))
  wp=b['processing']<a['processing'];wt=b['sum_of_measured_segments']<a['sum_of_measured_segments'];wins+=wp;totalwins+=wt
  need(type(row['dsd_processing_fewer_cycles']) is bool and row['dsd_processing_fewer_cycles']==wp
   and type(row['dsd_all_measured_segments_fewer_cycles']) is bool and row['dsd_all_measured_segments_fewer_cycles']==wt,'Actual per-case comparison classifications')
  need(row['processing_ratio_scalar_over_dsd']==a['processing']/b['processing']
   and row['measured_segment_ratio_scalar_over_dsd']==a['sum_of_measured_segments']/b['sum_of_measured_segments'],'Actual ratio arithmetic')
 need((wins,totalwins)==(compared['processing_wins'],compared['measured_segment_wins']),'Complete win counts')
 for filename,pin in pins.items():need(ident(Path(filename).read_bytes())==pin,'All inputs unchanged after verification')
 result=dict(status='PASS_INDEPENDENT_700_RAW_CLOCK_ENTRY_REPLAY',implementations=2,cases_per_implementation=14,entries_per_implementation=350,
  raw_u32_clock_words_decoded=21000,processing_wins=wins,measured_segment_wins=totalwins,arms=arms,input_files=pins,
  clock_decode_independent_of_prior_auditors=True,prior_word_and_native_custody_qualification_reused=True,
  full_payload_word_audit_repeated=False,whole_entry_elapsed_measured=False,host_transfers_included=False,
  pre_first_and_post_last_stamp_work_included=False,between_entries_elapsed_measured=False,
  NoC_measured=False,production_cost_claim=False,scientific_runs=0,network_connections=0)
 with output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
 return result

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);args=parser.parse_args()
 result=verify(args.output);print(json.dumps({k:result[k] for k in ('status','processing_wins','measured_segment_wins')}))
