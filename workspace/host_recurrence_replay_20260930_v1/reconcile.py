"""Standard-library coverage/custody reconciliation, not arithmetic replay."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PIN='3b0cbc94166d593d38297dce05ad46e741e998080ca6e4cf3973cfa7f392942d'

def need(v,label):
    if not v:raise ValueError(label)
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(path):return json.loads(path.read_bytes())

def main():
    output=Path(sys.argv[1]);output.mkdir(exist_ok=False)
    path=HERE/'replay-v1/result.json';need(digest(path)==PIN,'pinned arithmetic result')
    result=read(path);capture=read(HERE/'replay-capture-v1/result.json')
    need(result['status']=='PASS_COMPLETE_SAVED_HOST_RECURRENCE' and result['error'] is None,'arithmetic audit PASS')
    need(capture['passed'] and capture['known_terminated'] and capture['returncode']==0 and not capture['failure'],'known terminal child')
    need(capture['wall_seconds']<=900 and capture['cpu_seconds']<=900,'caps')
    need(result['arithmetic_trajectories_recomputed']==216 and result['repetition_trajectories_array_matched']==432,'coverage headline')
    for name,pin in read(HERE/'FREEZE.json')['sources'].items():need(digest(HERE/name)==pin,'frozen source '+name)
    for name,pin in result['sources'].items():need(digest(ROOT/name)==pin,'source unchanged '+name)
    arms={'jacobi-cold','jacobi-cubic','fixed-cold','fixed-cubic','fresh-cold','fresh-cubic'}
    rows={(r['case'],r['frame'],r['arm']):r for r in result['records']}
    expected={(case,frame,arm) for case,seq in [('cho',range(16)),('water',range(997,1017))] for frame in seq for arm in arms}
    need(len(rows)==len(result['records'])==216 and set(rows)==expected,'no missing, duplicate or selected trajectory')
    summaries={};metadata_count=0
    for case,study,first,end,inputs in [
        ('water','fsai_reuse_decision_20260929_v1',997,1017,'continuation_research_20260911/warm_start_v1/inputs/evidence-v1'),
        ('cho','fsai_cho_feasibility_20260929_v1',0,16,'fsai_cho_feasibility_20260929_v1/inputs')]:
        sums={k:0 for k in ('trajectories','H','updates','checkpoints','factor_products','restarts','beta_transitions')}
        for frame in range(first,end):
            manifest=ROOT/inputs/f'frame-{frame}/solver-only/manifest.json';mpin=digest(manifest)
            for arm in sorted(arms):
                row=rows[case,frame,arm]
                for repeat in range(3):
                    rp=ROOT/study/f'evidence-v1/r{repeat}/{arm}/frame-{frame}/result.json';record=read(rp)
                    need(record['input_manifest_sha256']==mpin,'record to actual frame manifest')
                    need(record['history_steps']==(list(range(max(first,frame-4),frame)) if arm.endswith('cubic') else []),'chronological history metadata')
                    for key,val in [('H',record['total_H']),('updates',record['updates']),('checkpoints',len(record['checkpoints'])),
                                    ('factor_products',record['counts'].get('factor_products',0)),('restarts',record['counts'].get('restarts',0)),
                                    ('beta_transitions',sum(s['transition']=='BETA' for s in record['steps']))]:
                        need(row.get(key,0)==val,'independent saved count reconciliation '+key)
                    need(digest(rp)==result['sources'][rp.relative_to(ROOT).as_posix()],'original result identity')
                    metadata_count+=1
                for k in sums:sums[k]+=row.get(k,0)
        summaries[case]=sums
    out=dict(status='PASS_COMPLETE_COVERAGE_AND_CUSTODY_RECONCILIATION',utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        source_result_sha256=PIN,source_files_checked=len(result['sources']),trajectory_metadata_checked=metadata_count,
        summaries=summaries,scope='Standard-library population, counts, source hashes and frame/history metadata. Not a second numerical implementation or new reference audit.',
        native_replay=False,external_replication=False,publication_ready=False)
    with (output/'result.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out,indent=2))

if __name__=='__main__':main()
