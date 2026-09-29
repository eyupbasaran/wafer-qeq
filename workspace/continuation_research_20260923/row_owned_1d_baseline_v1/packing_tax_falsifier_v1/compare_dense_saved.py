"""Saved-only same-owner RHS1 packing/dense triage, never a speedup proof."""
import argparse,hashlib,io,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
PIN='7162af3ef86380c56a4c85ac72dcf4f623d7df0b12ddc38b71d0401129ce9506'
FIXTURE='254e0af3a7f6b9b2594fa76acf08972d5fef9d82cf734a786e06b0fede6b9040'
AUDITOR='d0b5f59eb68df429a5ed8e9ee15c4e857f53cd23c152b7254e2f079e8f47b5a8'

def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def read(p):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=64*1024**2,'Bounded regular evidence')
    a=p.stat();b=p.read_bytes();z=p.stat();need((a.st_size,a.st_mtime_ns)==(z.st_size,z.st_mtime_ns),'Stable read');return b
def decision(ratio):
    if ratio>=1:return 'STOP_SPEED_FIRST_SCALAR_PATH_TODAY'
    if ratio>=.5:return 'DEFER_FULL_PORT_TODAY'
    return 'LOW_PACKING_COST_ONLY_NETWORK_AND_FIT_UNRESOLVED'

def compare(report,cases,dense):
    need(report['status']=='PASS_ALL_PACKING_TAX_RAW_WORDS_AND_LOCAL_CLOCKS' and report['complete_case_denominator']==14 and report['entries_audited']==350,'Complete raw packing audit')
    need(len(cases)==len(report['cases'])==14,'Fixed14-case denominator')
    need(dense.shape==(25,40,7) and dense.dtype.kind in 'ui','Exact dense local-duration geometry')
    out=[]
    for expected,row in zip(cases,report['cases']):
        for k in ('case_id','mapping','owner','rhs','epoch'):need(row[k]==expected[k],'Exact frozen case/order '+k)
        clocks=row['all_segment_cycles'];need(len(clocks)==25 and all(len(x)==5 for x in clocks),'Every sequential local segment')
        for step,values in enumerate(clocks):
            used=5 if step==0 else 3
            need(all(type(x) is int and 0<x<2**40 for x in values[:used]) and all(x==0 for x in values[used:]),'Used positive/unused zero clock pairs')
        packing=sum(clocks[0][2:])+sum(x[2] for x in clocks[1:])
        need(packing==row['local_processing_cycles'],'Independently re-sum processing only')
        need(sum(x[0] for x in clocks)==row['metadata_and_entry_validation_cycles'] and sum(x[1] for x in clocks)==row['reset_cycles'],'Separately retained validation/reset')
        result={k:row[k] for k in ('case_id','mapping','owner','rhs','epoch')};result['instrumented_local_packing_cycles']=packing
        result['metadata_and_entry_validation_cycles']=row['metadata_and_entry_validation_cycles'];result['reset_cycles']=row['reset_cycles']
        if row['rhs']==1:
            y,x=divmod(row['owner'],40);reference=int(dense[y,x,3]);need(reference>0,'Positive same-owner dense interval')
            result.update(dense_same_owner_cycles=reference,local_packing_to_dense_interval_ratio=packing/reference,
                          engineering_decision=decision(packing/reference))
        else:result.update(dense_same_owner_cycles=None,local_packing_to_dense_interval_ratio=None,engineering_decision='RHS2_DESCRIPTIVE_NO_MATCHED_DENSE_BASELINE')
        out.append(result)
    mappings={name:decision(max(r['local_packing_to_dense_interval_ratio'] for r in out if r['mapping']==name and r['rhs']==1)) for name in ('geometric_rcb','current_random')}
    return dict(status='PASS_SAVED_LOCAL_PACKING_DENSE_TRIAGE_ONLY',cases=out,per_mapping_engineering_decision=mappings,
       complete_case_denominator=14,whole_halo_speedup=False,formal_lower_bound=False,production_memory_fit=False,
       physical_hardware=False,native_custody_joined=False,native_custody_required_before_native_claim=True,
       excluded_costs=['network','horizontal copies','callbacks/guards','matrix arithmetic','solver'],
       timing='Same-owner RHS1 diagnostic denominator; local sequential packing segments only; no statistical performance inference')

def run(packing_audit,packing_sha,output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Exclusive comparison output');pins={}
    def get(path,sha=None):
        raw=read(path);pin=identity(raw);need(sha is None or pin['sha256']==sha,'Explicit evidence pin')
        pins[str(Path(path).resolve())]=pin;return raw
    baseline=json.loads(get(HERE/'DENSE_BASELINE.json',PIN));meta=json.loads(get(HERE/'fixture-v1/manifest.json',FIXTURE))
    get(HERE/'native_preview/audit_saved.py',AUDITOR)
    records={k:get(HERE/e['path'],e['sha256']) for k,e in baseline.items() if isinstance(e,dict) and 'path' in e and 'sha256' in e}
    final=json.loads(records['final_audit']);need(final['status']=='PASS_NATIVE_VECTOR_FILL_PROFILE_DIAGNOSTIC' and final['native_execution_proven'] is True and final['all_results_acknowledged'] is True,'Accepted closed dense diagnostic')
    profile=json.loads(records['profile']);need(profile['archive']==identity(records['durations']),'Dense profile/archive join')
    with np.load(io.BytesIO(records['durations']),allow_pickle=False) as z:dense=z['local_durations'].copy()
    raw=get(packing_audit,packing_sha);report=json.loads(raw)
    for path,pin in report['input_files'].items():need(identity(get(path))==pin,'Every preserved packing raw input')
    need(report['input_files'].get(str((HERE/'fixture-v1/manifest.json').resolve()))==identity(read(HERE/'fixture-v1/manifest.json')),'Packing audit/fixture join')
    result=compare(report,meta['cases'],dense);result['input_files']=pins;result['packing_audit_sha256']=packing_sha
    for path,pin in pins.items():need(identity(read(path))==pin,'Evidence unchanged after comparison')
    with output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--packing-audit',type=Path,required=True);p.add_argument('--packing-audit-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=run(a.packing_audit,a.packing_audit_sha256,a.output);print(json.dumps(dict(status=r['status'])))
