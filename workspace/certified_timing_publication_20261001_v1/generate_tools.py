"""Adapt existing exact private-publication and preservation checks."""
from package import HERE,ROOT,save,ident
old=ROOT/'certified_integration_publication_20261001_v1'
mapping={'research/certified-gate-integration-v1':'research/certified-gate-timing-v1','research-certified-gate-integration-2026-10-01':'research-certified-gate-timing-2026-10-01','7a19ccf0196e2da99514ef4b7ce65c71d737ed1b':'f364c091d3ce56f72ffdb49041df8b8845bd8af6','PASS_CAS_ALL840_FIXED_START_INTEGRATION':'PASS_CAS2520_TIMING_AND_PRESERVED_SOURCE_FAILURE','Qualify certified gate integration on840 accepted endpoints':'Preserve three-repeat certified gate measurements and source resource failure','Certified gate integration:840 accepted endpoints and20 avoided H checks':'Certified gate measurements:2520 endpoints and complete source resource failure','Verify certified integration Release and evidence receipt':'Verify repeated gate Release and complete source-failure receipts','observe_certified_v8.py':'observe_prospective_v10.py','vm-census-certified-v8':'vm-census-prospective-v10'}
rows={}
for name in ('publish.py','sync_followup.py','restore.py'):
    src=old/name;s=src.read_text()
    for a,b in mapping.items():s=s.replace(a,b)
    with (HERE/name).open('x',encoding='utf8') as f:f.write(s)
    rows[name]=dict(parent_identity=ident(src),new_identity=ident(HERE/name))
save(HERE/'TOOL_LINEAGE.json',dict(replacements=mapping,files=rows,remote_mutations=0))
