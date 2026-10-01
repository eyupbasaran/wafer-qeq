"""Mechanically namespace already reviewed private publication/receipt tools."""
from package import HERE,ROOT,save,ident
old=ROOT/'controller_lifecycle_publication_20261001_v1'
mapping={
    'research/controller-lifecycle-intervention-v1':'research/fixed-neutrality-simple-controls-v1',
    'research-controller-lifecycle-intervention-2026-10-01':'research-fixed-neutrality-simple-controls-2026-10-01',
    '44dc99ab85454aef78e82821a6739acafa08d0ee':'f6c7790c07de57992abc63d818bde1c62d48c5b1',
    'PASS_CAS_ALL_FILES_AND3600_RECORDS':'PASS_CAS_ALL420_FIXED_CONTROL_CLASSIFICATIONS',
    'Audit3600 matched endpoints for common controller lifecycle intervention':'Audit420 saved endpoints against five fixed neutrality correction rules',
    'Matched controller lifecycle intervention:3600 audited endpoints':'Fixed neutrality controls:420 endpoints and2100 audited classifications',
    'Verify matched lifecycle intervention Release and source receipt':'Verify fixed-neutrality control Release and source receipt',
    "'generate_sync.py'":"'generate_tools.py'"}
records={}
for name in ('publish.py','sync_followup.py','restore.py'):
    src=old/name;text=src.read_text()
    for a,b in mapping.items():text=text.replace(a,b)
    with (HERE/name).open('x',encoding='utf8') as f:f.write(text)
    records[name]=dict(parent_identity=ident(src),new_identity=ident(HERE/name))
save(HERE/'TOOL_LINEAGE.json',dict(replacements=mapping,files=records,remote_mutations=0))
