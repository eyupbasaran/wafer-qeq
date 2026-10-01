"""Independent integer ledgers, schedule, GC event and liveness reconstruction."""
import time,math
from collections import Counter
from common import *
def main():
    start=time.perf_counter();driver=read(HERE/'campaign-driver-v1/result.json');need(driver['status']=='COMPLETE','All science terminal')
    # Reconstruct without importing campaign or telemetry.
    expected=[]
    for r in range(10):
        order=list(ARMS[r%5:]+ARMS[:r%5]);order=order if r<5 else order[::-1]
        for ci,c in enumerate(('water','AuO')):
            for p in (('legacy','release') if (r+ci)%2==0 else ('release','legacy')):expected.append((c,r,p,order))
    need([(r['case'],r['repeat'],r['policy'],r['order']) for r in driver['shards']]==expected,'Independent complete schedule')
    summaries=[];sources={};total=0
    for case,rep,policy,order in expected:
        need(time.perf_counter()-start<150,'Ledger bound')
        out=HERE/policy/'evidence-v1';shard=out/f'{case}-r{rep}';t=read(shard/'terminal.json');intent=read(shard/'intent.json');tel=read(shard/'telemetry.json')
        need(sha(shard/'telemetry.json')==t['telemetry_sha256'],'Telemetry hash')
        need(t['status']=='COMPLETE' and t['freeze_sha256']==sha(HERE/'FREEZE.json'),'Frozen complete shard')
        need(intent['order']==order and intent['policy']==policy and intent['repeat']==rep and intent['gc_enabled'] and intent['initial_collection_before_measurement'],'Intent scope')
        record_rows=[];sw=sc=ew=ec=0
        for entry in t['frames']:
            rp=out/entry['result_path'];need(sha(rp)==entry['result_sha256'],'Record hash');r=read(rp);record_rows.append(r);sources[rp.relative_to(ROOT).as_posix()]=sha(rp)
            need(r['policy']==policy and r['case']==case and r['repeat']==rep,'Record shard identity')
            for key in ('components_wall_ns','components_cpu_ns'):
                need(set(r[key])==set(COMPONENTS) and all(type(v) is int and v>=0 for v in r[key].values()),'Complete integer component ledger')
            w=sum(r['components_wall_ns'].values());c=sum(r['components_cpu_ns'].values())
            need(r['method_seconds']==w/1e9 and r['method_cpu_seconds']==c/1e9,'Exact integer-to-seconds conversion')
            for k,v in r['components_wall_ns'].items():need(r['components_seconds'][k]==v/1e9,'Component conversion')
            live=r['lifetime_after_release'];need(set(live)=={'controller','H64','fp32_operator'} and all(type(v) is bool for v in live.values()),'Liveness schema')
            if policy=='release':need(not any(live.values()),'Release lifetime claim')
            sw+=w;sc+=c;ew+=round(r['evidence_seconds']*1e9);ec+=round(r['evidence_cpu_seconds']*1e9)
        index=read(INPUT_ROOT/f'inputs-v1/{case}/INDEX.json');steps=[f['step'] for f in index['frames']]
        need([(r['arm'],r['step']) for r in record_rows]==[(a,s) for a in order for s in steps],'Arm order and chronological census')
        need(t['record_count']==len(record_rows) and [sw,sc,ew,ec]==[t['phase_wall_ns'],t['phase_cpu_ns'],t['evidence_wall_ns'],t['evidence_cpu_ns']],'Aggregate integer ledger')
        need(t['complete_paid_wall_ns']==sw+t['terminal_cleanup_wall_ns'] and t['complete_paid_cpu_ns']==sc+t['terminal_cleanup_cpu_ns'],'Cleanup paid once')
        need(t['shard_wall_ns']==t['complete_paid_wall_ns']+ew+t['orchestration_wall_ns'],'Disjoint full wall accounting')
        need(t['shard_cpu_ns']==t['complete_paid_cpu_ns']+ec+t['orchestration_cpu_ns'],'Disjoint full CPU accounting')
        need(t['orchestration_wall_ns']>=0 and t['orchestration_cpu_ns']>=0,'Nonnegative unassigned bracket')
        need([(x['arm'],x['step']) for x in tel['terminal_alive']]==[(a,s) for a in order for s in steps] and not any(any(x['alive'].values()) for x in tel['terminal_alive']),'Terminal lifetime cleanup')
        need([x['arm'] for x in tel['arm_boundaries']]==order,'All method boundary snapshots')
        for pos,x in enumerate(tel['arm_boundaries']):
            need([(y['owner'],y['step']) for y in x['objects']]==[(a,s) for a in order[:pos+1] for s in steps],'No omitted liveness boundary subject')
            if policy=='release':need(not any(any(y['alive'].values()) for y in x['objects']),'Release boundary objects all dead')
        events=tel['gc_events'];prior=0;gc_by_scope=Counter();gc_by_arm=Counter()
        for e in events:
            need(e['generation'] in (0,1,2) and e['scope'] in (*COMPONENTS,'evidence','orchestration','terminal_cleanup') and e['stop_scope']==e['scope'],'GC scope and generation')
            need(e['wall_start_ns']>=prior and e['wall_stop_ns']>=e['wall_start_ns'] and e['cpu_stop_ns']>=e['cpu_start_ns'],'Chronological complete GC pairs')
            need(e['wall_ns']==e['wall_stop_ns']-e['wall_start_ns'] and e['cpu_ns']==e['cpu_stop_ns']-e['cpu_start_ns'],'Exact nested GC duration')
            prior=e['wall_stop_ns'];gc_by_scope[e['scope']]+=e['wall_ns'];gc_by_arm[str(e['arm'])]+=e['wall_ns']
        need(any(e['scope']=='terminal_cleanup' and e['generation']==2 for e in events),'Paid terminal full collection observed')
        method={a:dict(wall_ns=sum(sum(r['components_wall_ns'].values()) for r in record_rows if r['arm']==a),cpu_ns=sum(sum(r['components_cpu_ns'].values()) for r in record_rows if r['arm']==a),position=order.index(a)) for a in ARMS}
        summaries.append(dict(case=case,repeat=rep,policy=policy,whole_paid_wall_ns=t['complete_paid_wall_ns'],whole_paid_cpu_ns=t['complete_paid_cpu_ns'],shard_wall_ns=t['shard_wall_ns'],shard_cpu_ns=t['shard_cpu_ns'],cleanup_wall_ns=t['terminal_cleanup_wall_ns'],evidence_wall_ns=ew,orchestration_wall_ns=t['orchestration_wall_ns'],gc_event_count=len(events),gc_wall_by_scope_ns=dict(gc_by_scope),gc_wall_by_arm_ns=dict(gc_by_arm),retained_returns=sum(any(r['lifetime_after_release'].values()) for r in record_rows),returns=len(record_rows),peak_sampled_rss_bytes=t['peak_sampled_rss_bytes'],method_diagnostics=method))
        sources[(shard/'terminal.json').relative_to(ROOT).as_posix()]=sha(shard/'terminal.json');sources[(shard/'telemetry.json').relative_to(ROOT).as_posix()]=sha(shard/'telemetry.json');total+=len(record_rows)
    need(total==3600,'Full ledger coverage')
    save(HERE/'LEDGER_CHECK.json',dict(status='PASS_ALL3600_INTEGER_COST_AND_LIFETIME_LEDGERS',endpoints=total,shards=summaries,sources=sources,wall_seconds=time.perf_counter()-start,nested_gc_added_again=False))
    print('LEDGERS_PASS',total)
if __name__=='__main__':main()
