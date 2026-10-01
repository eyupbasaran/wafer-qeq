"""Scope-only completed-case audit adaptation after a known terminal failure."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'matched_projected_controls_20261001_v1'
for name in ('audit_completed_v2.py','run_completed_audits_v2.py','reconcile_completed_v2.py'):
    text=(OLD/name).read_text()
    if name=='reconcile_completed_v2.py':
        for old,new in [('audit-capture-{case}-p{part}-v3','audit-capture-{case}-p{part}-v2'),('audit-{case}-p{part}-v3','audit-{case}-p{part}-v2'),('partial_AuO_records=7','partial_AuO_records=14'),('unrecorded_planned_endpoints=1193','unrecorded_planned_endpoints=1186')]:
            assert text.count(old)==1,old;text=text.replace(old,new)
    compile(text,name,'exec')
    with (HERE/name).open('x',newline='\n') as f:f.write(text)
print('PREPARED_SCOPE_ONLY_AUDITS')
