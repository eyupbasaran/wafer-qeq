"""Version existing evidence packaging and exact private-publication helpers."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
OLD=ROOT/'certified_timing_publication_20261001_v1'
mapping={
 'certified_gate_timing_20261001_v1':'certified_own_history_20261001_v1',
 'QEq_CERTIFIED_GATE_TIMING_AND_SOURCE_FAILURE_20261001_CAS.zip':'QEq_CERTIFIED_OWN_HISTORY_20261001_CAS.zip',
 'PASS_CAS2520_TIMING_AND_PRESERVED_SOURCE_FAILURE':'PASS_CAS840_OWN_HISTORY_AND_PRESERVED_SOURCE_FAILURE',
 'PASS_ALL2520_REPEATED_FIXED_START_ENDPOINTS':'PASS_ALL840_OWN_HISTORY_ENDPOINTS',
 'research/certified-gate-timing-v1':'research/certified-own-history-v1',
 'research-certified-gate-timing-2026-10-01':'research-certified-own-history-2026-10-01',
 'f364c091d3ce56f72ffdb49041df8b8845bd8af6':'521541599cd1e1c91ab6f1d840e2f679ff38a882',
 'Preserve three-repeat certified gate measurements and source resource failure':'Qualify certified own-history propagation on all840 accepted endpoints',
 'Certified gate measurements:2520 endpoints and complete source resource failure':'Certified own-history propagation:840 accepted endpoints',
 'Verify repeated gate Release and complete source-failure receipts':'Verify own-history Release and preserved evidence receipts',
}
rows={}
for name in ('package.py','publish.py','restore.py','sync_followup.py'):
    src=OLD/name;s=src.read_text()
    for a,b in mapping.items():s=s.replace(a,b)
    if name=='package.py':
        s=s.replace('range(3)','range(1)').replace('2520','840').replace('1260','420')
        s=s.replace('Lossless full timing evidence and complete failed prospective source archive.','Lossless full own-history evidence and complete failed prospective source archive.')
        s=s.replace('Entire repeated timing study','Entire own-history propagation study')
        s=s.replace("dependencies=['research-certified-gate-integration-2026-10-01','research-certified-neutrality-filter-2026-10-01']","dependencies=['research-certified-gate-timing-2026-10-01','research-certified-gate-integration-2026-10-01','research-certified-neutrality-filter-2026-10-01']")
        anchor="    observer=ROOT/'research_noon_20261001_v1'"
        assert s.count(anchor)==1
        s=s.replace(anchor,"    for n in ('SUMMARY.json','METHOD_COSTS.json','RESULT.md','PROTOCOL.md'):\n        add(ROOT/'certified_gate_timing_20261001_v1'/n)\n"+anchor)
    with (HERE/name).open('x',encoding='utf8') as f:f.write(s)
    rows[name]={'parent_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'sha256':hashlib.sha256((HERE/name).read_bytes()).hexdigest()}
with (HERE/'TOOL_LINEAGE.json').open('x') as f:json.dump({'files':rows,'replacements':mapping,'remote_mutations':0},f,indent=2)
print('GENERATED_PUBLICATION_HELPERS')
