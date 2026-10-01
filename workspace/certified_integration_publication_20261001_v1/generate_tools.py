"""Fresh publication namespace; no changed historical references."""
from package import HERE,ROOT,save,ident
old=ROOT/'certified_filter_publication_20261001_v1'
mapping={
    'research/certified-neutrality-filter-v1':'research/certified-gate-integration-v1',
    'research-certified-neutrality-filter-2026-10-01':'research-certified-gate-integration-2026-10-01',
    '6469c9efa0758790ed01805cf2cad79e9eb142e2':'7a19ccf0196e2da99514ef4b7ce65c71d737ed1b',
    'PASS_CAS_ALL1060_CERTIFIED_DECISIONS':'PASS_CAS_ALL840_FIXED_START_INTEGRATION',
    'Qualify certified neutrality filter on1060 audited vectors':'Qualify certified gate integration on840 accepted endpoints',
    'Certified neutrality filter:1060 independently audited vectors':'Certified gate integration:840 accepted endpoints and20 avoided H checks',
    'Verify certified-filter Release and source receipt':'Verify certified integration Release and evidence receipt',
    'observe_decisions_v7.py':'observe_certified_v8.py',
    'vm-census-decisions-v7':'vm-census-certified-v8'}
records={}
for name in ('publish.py','sync_followup.py','restore.py'):
    src=old/name;text=src.read_text()
    for a,b in mapping.items():text=text.replace(a,b)
    with (HERE/name).open('x',encoding='utf8') as f:f.write(text)
    records[name]=dict(parent_identity=ident(src),new_identity=ident(HERE/name))
save(HERE/'TOOL_LINEAGE.json',dict(replacements=mapping,files=records,remote_mutations=0))
