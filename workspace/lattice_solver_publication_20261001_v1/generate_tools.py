"""Versioned combined component/integration packaging and private publication."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OLD=ROOT/'certified_own_history_publication_20261001_v1'
mapping={
 'certified_own_history_20261001_v1':'lattice_solver_integration_20261001_v1',
 'QEq_CERTIFIED_OWN_HISTORY_20261001_CAS.zip':'QEq_LATTICE_EXACT_FILTER_AND_SOLVER_20261001_CAS.zip',
 'PASS_CAS840_OWN_HISTORY_AND_PRESERVED_SOURCE_FAILURE':'PASS_CAS840_SOLVER_AND1828_COMPONENT_DECISIONS',
 'PASS_ALL840_OWN_HISTORY_ENDPOINTS':'PASS_ALL840_LATTICE_SOLVER_ENDPOINTS',
 'research/certified-own-history-v1':'research/lattice-certified-integration-v1',
 'research-certified-own-history-2026-10-01':'research-lattice-certified-integration-2026-10-01',
 '521541599cd1e1c91ab6f1d840e2f679ff38a882':'88a7f287c2996c6dde23b125d51e2cfa171cd61a',
 'Qualify certified own-history propagation on all840 accepted endpoints':'Qualify exact exponent-span filter and840 equivalent solver endpoints',
 'Certified own-history propagation:840 accepted endpoints':'Exact exponent-span filter:1828 decisions and840 solver endpoints',
 'Verify own-history Release and preserved evidence receipts':'Verify lattice filter integration Release and complete evidence receipts',
}
lineage={}
for n in ('package.py','publish.py','restore.py','sync_followup.py'):
    src=OLD/n;s=src.read_text()
    for a,b in mapping.items():s=s.replace(a,b)
    if n=='package.py':
        start=s.index("        prop=rd('PROPAGATION.json')");end=s.index("        failure=",start);s=s[:start]+s[end:]
        start=s.index('    # The post-terminal propagation comparison');end=s.index('    for n in',start);s=s[:start]+s[end:]
        s=s.replace("for tree in (STUDY,ROOT/'prospective_neutrality_20261001_v1'","for tree in (STUDY,ROOT/'lattice_exact_filter_20261001_v1',ROOT/'prospective_neutrality_20261001_v1'")
        anchor="    for n in ('PROTOCOL.md'"
        assert s.count(anchor)==1
        s=s.replace(anchor,"    for rel,h in json.loads((ROOT/'lattice_exact_filter_20261001_v1/FREEZE.json').read_bytes())['files'].items():\n        p=ROOT/rel;assert ident(p)['sha256']==h;add(p)\n"+anchor)
        anchor="        failure=rd('SOURCE_FAILURE_AUDIT.json'"
        assert s.count(anchor)==1
        s=s.replace(anchor,"        from component_archive_check import check_component\n        component=check_component(z,files)\n        assert s['interval_equivalent_endpoints']==420 and s['interval_equivalent_arrays']>0\n"+anchor)
        s=s.replace("accepted_endpoints=840,paired_endpoints=420","accepted_endpoints=840,component_vectors=component['vectors'],paired_endpoints=420")
        s=s.replace('Entire own-history propagation study','Entire exact-filter component and full solver-integration study')
        s=s.replace("dependencies=['research-certified-gate-timing-2026-10-01'","dependencies=['research-certified-own-history-2026-10-01','research-certified-gate-timing-2026-10-01'")
    if n=='sync_followup.py':
        s=s.replace("'sync_followup.py','generate_tools.py'","'sync_followup.py','generate_tools.py','make_sources.py'")
    with (HERE/n).open('x',encoding='utf8') as f:f.write(s)
    lineage[n]=dict(parent_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),sha256=hashlib.sha256((HERE/n).read_bytes()).hexdigest())
with (HERE/'TOOL_LINEAGE.json').open('x') as f:json.dump(dict(files=lineage,replacements=mapping,remote_mutations=0),f,indent=2)
print('GENERATED_COMBINED_PUBLICATION')
