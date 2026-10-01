"""Namespace existing reviewed private publisher and safe restorer mechanically."""
from package import HERE,ROOT,save,ident
old=ROOT/'neutrality_controls_publication_20261001_v1'
mapping={
    'research/fixed-neutrality-simple-controls-v1':'research/neutrality-reduction-decisions-v1',
    'research-fixed-neutrality-simple-controls-2026-10-01':'research-neutrality-reduction-decisions-2026-10-01',
    'f6c7790c07de57992abc63d818bde1c62d48c5b1':'4eb11718bd85711265bbcec42c2ab0bd7420f295',
    'PASS_CAS_ALL420_FIXED_CONTROL_CLASSIFICATIONS':'PASS_CAS_ALL420_REDUCTION_DECISIONS',
    'Audit420 saved endpoints against five fixed neutrality correction rules':'Audit420 unchanged vectors and2520 neutrality decisions',
    'Fixed neutrality controls:420 endpoints and2100 audited classifications':'Neutrality reductions:420 unchanged vectors and2520 audited decisions',
    'Verify fixed-neutrality control Release and source receipt':'Verify unchanged-vector reduction Release and source receipt',
    'observe_lifecycle_v6.py':'observe_decisions_v7.py',
    'vm-census-lifecycle-v6':'vm-census-decisions-v7'}
records={}
for name in ('publish.py','sync_followup.py','restore.py'):
    src=old/name;text=src.read_text()
    for a,b in mapping.items():text=text.replace(a,b)
    with (HERE/name).open('x',encoding='utf8') as f:f.write(text)
    records[name]=dict(parent_identity=ident(src),new_identity=ident(HERE/name))
save(HERE/'TOOL_LINEAGE.json',dict(replacements=mapping,files=records,remote_mutations=0))
