"""Known pre-endpoint audit-code correction; no candidate solve is repeated."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=(HERE/'run_completed_audits_v2.py').read_text()
for old,new in [('completed-audit-driver-v2','completed-audit-driver-v3'),('audit_completed_v2.py','audit_completed_v3.py'),('audit-capture-{case}-p{part}-v2','audit-capture-{case}-p{part}-v3')]:
    assert source.count(old)>=1;source=source.replace(old,new)
exec(compile(source,'completed-audit-driver-v3','exec'))
