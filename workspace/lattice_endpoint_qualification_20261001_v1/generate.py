"""Fresh correctness-only coverage, not a repeated timing campaign."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OLD=ROOT/'neutralized_controls_20261001_v1'
def emit(name,changes):
    s=(OLD/name).read_text()
    for before,after,count in changes:
        assert s.count(before)==count,(name,before,s.count(before),count);s=s.replace(before,after)
    compile(s,name,'exec')
    with (HERE/name).open('x',newline='\n') as f:f.write(s)
with (HERE/'candidate.py').open('x') as f:f.write((ROOT/'neutrality_lattice_prefix_20261001_v1/candidate.py').read_text())
emit('common.py',[('REPEATS=5','REPEATS=1',1)])
emit('io_contract.py',[])
emit('qualify.py',[])
emit('campaign.py',[('neutrality_corrections=control.correction_attempts,','neutrality_corrections=control.correction_attempts,neutrality_repair=control.repair_records,',1)])
emit('run_campaign.py',[('Twenty-five serial bounded shards','Five serial correctness-coverage shards',1),('7200','3600',3),('shards=25','shards=5',1),('planned_endpoints=2100','planned_endpoints=420',1),('len(results)==25','len(results)==5',2)])
emit('run_audits.py',[])
emit('audit.py',[
    ('import io_contract as io','import io_contract as io\nfrom repair_audit import replay',1),
    ("[base_label+'_neutrality_'+str(i) for i in range(1,len(labels)-1)]","[base_label+'_lattice']*(len(labels)-2)",1),
    ('1<=len(labels)<=4','1<=len(labels)<=3',1),
    ("exact(cq[j],a.p2(source),'Projection comes from returned iterate');checkpoints+=1", """if j<2:exact(cq[j],a.p2(source),'Projection comes from returned iterate')
                    else:
                        need(len(r['neutrality_repair'])==1,'One common correction search')
                        repaired=replay(cq[j-1],r['neutrality_repair'][0],guard)
                        need(repaired is not None,'Independent prefix proposal exists')
                        exact(cq[j],repaired,'Exact independently reconstructed prefix')
                        for key,value in r['neutrality_repair'][0]['counts'].items():need(r['counts']['lattice_'+key]==value,'Every lattice operation paid')
                    checkpoints+=1
                need(len(r['neutrality_repair'])==max(0,len(labels)-2),'No hidden successful-run correction searches')""",1)])
emit('reconcile.py',[('2100','420',6),
    ('for candidate in ARMS:','for candidate in (): # Qualification only: no performance decision',1),
    ("native_speedup=False,publication_ready=False,","native_speedup=False,publication_ready=False,performance_study=False,only_correctness_qualification=True,",1)])
p=json.loads((OLD/'PROTOCOL.json').read_bytes())
p.update(schema='prospective-lattice-endpoint-correctness-coverage-v1',repeats=1,planned_endpoints=420,
    question='Can the common monotone representable correction qualify all420 endpoints across the complete five-case, five-control scope?',
    endpoint_policy='Only at a residual-passing but neutrality-failing library/direct return, scan each coordinate at most once in index order; keep only one-ULP steps strictly reducing accurate total charge. First prefix passing accurate and original FP32 neutrality gets exactly one full original Kahan-H gate. No further P2(q) after the prefix. Residual/gradient P2 and every threshold unchanged. No candidate or failed full gate is a final failure, not a retry.',
    order='One serial repetition of every prescribed case and all five arms. This is correctness qualification, not balanced timing.',
    decision='All420 endpoints must pass unchanged online and independent gates. One-repeat measured costs are retained for accounting, with no performance gate or speed claim. Full balanced performance experiment requires a separate freeze after qualification.',
    exposed_data='Water/CHO fully exposed; AuO projected-Jacobi frames0..13 and both saved lattice probes exposed. Other AuO arms, frames14..15 and all FeOH3/ZnOH2 candidate results not yet observed. Not a wholly unseen validation set.',
    hypothesis_origin='Single-coordinate correction failed exposed frame13; monotone distributed one-step prefix passed all four exposed neutrality rejections with independent full-H replay. This does not establish whole-solver effectiveness.',
    paid_extra_work='All prefix copies, nextafter operations, accurate/FP32 reductions and full H checks occur within solve; every search count and kept index retained. No reference read by candidate.',
    old_failure='All previous matched and bounded-repeat studies remain unchanged partial failures',
    not_claimed=['new theory','timing superiority from one repetition','unseen development data','full solver replay','native qualification','publication readiness'])
p['limits'].update(shards=5,full_campaign_and_closure_reserve_seconds=3600)
with (HERE/'PROTOCOL.json').open('x') as f:json.dump(p,f,indent=2)
print('CREATED_CORRECTNESS_COVERAGE_ONLY')
