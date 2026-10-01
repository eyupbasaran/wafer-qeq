"""Mechanical, exact-anchor campaign generation from preserved source."""
from common import *
source=(ROOT/'equal_stop_controls_20261001_v1/campaign.py').read_text()
replacements=[
 ('from engines import Minres,Direct,pcg','from engines import Minres,Direct,ProjectedCG,PreparedPCG'),
 ('datetime(2026,10,1,8,10,','datetime(2026,10,1,8,0,'),
 ("history=[];steps=[];G=None;fp=None;fh=None", "history=[];steps=[];G=None;fp=None;fh=None;prepared=None"),
 ("else Direct(op,H,chi,guard) if arm=='direct-cholesky' else None", "else Direct(op,H,chi,guard) if arm=='direct-cholesky' else ProjectedCG(op,H,chi,guard) if arm=='projected-cg' else None"),
 ("costs['operator_setup']=time.perf_counter()-t", "costs['operator_setup']=time.perf_counter()-t\n                if arm.endswith('pcg') and prepared is None:\n                    t=time.perf_counter();prepared=PreparedPCG(active.ops);costs['solver_prepare']=time.perf_counter()-t"),
 ("pcg(op,q0,active.ops,guard=g,state=state)","prepared.solve(op,q0,guard=g,state=state)")]
for before,after in replacements:
    need(source.count(before)==1,'Unique campaign anchor '+before);source=source.replace(before,after)
need(source.count("len(case_info(case)['steps'])*4")==2,'Endpoint census anchors')
source=source.replace("len(case_info(case)['steps'])*4","len(case_info(case)['steps'])*len(ARMS)")
with (HERE/'campaign.py').open('x',encoding='utf-8',newline='\n') as f:f.write(source)
source=(ROOT/'equal_stop_controls_20261001_v1/run_campaign.py').read_text()
source=source.replace('Eight serial','Ten serial').replace('>3000','>3600').replace('shards=8','shards=10')
with (HERE/'run_campaign.py').open('x',encoding='utf-8',newline='\n') as f:f.write(source)
print('GENERATED',sha(HERE/'campaign.py'),sha(HERE/'run_campaign.py'))
