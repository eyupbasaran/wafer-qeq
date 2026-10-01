"""Mechanical namespacing of preserved publication and restoration tools."""
from package import HERE,ROOT,save,ident
old=ROOT/'reduction_decisions_publication_20261001_v1'
mapping={
    'research/neutrality-reduction-decisions-v1':'research/certified-neutrality-filter-v1',
    'research-neutrality-reduction-decisions-2026-10-01':'research-certified-neutrality-filter-2026-10-01',
    '4eb11718bd85711265bbcec42c2ab0bd7420f295':'6469c9efa0758790ed01805cf2cad79e9eb142e2',
    'PASS_CAS_ALL420_REDUCTION_DECISIONS':'PASS_CAS_ALL1060_CERTIFIED_DECISIONS',
    'Audit420 unchanged vectors and2520 neutrality decisions':'Qualify certified neutrality filter on1060 audited vectors',
    'Neutrality reductions:420 unchanged vectors and2520 audited decisions':'Certified neutrality filter:1060 independently audited vectors',
    'Verify unchanged-vector reduction Release and source receipt':'Verify certified-filter Release and source receipt'}
records={}
for name in ('publish.py','sync_followup.py','restore.py'):
    src=old/name;text=src.read_text()
    for a,b in mapping.items():text=text.replace(a,b)
    with (HERE/name).open('x',encoding='utf8') as f:f.write(text)
    records[name]=dict(parent_identity=ident(src),new_identity=ident(HERE/name))
save(HERE/'TOOL_LINEAGE.json',dict(replacements=mapping,files=records,remote_mutations=0))
