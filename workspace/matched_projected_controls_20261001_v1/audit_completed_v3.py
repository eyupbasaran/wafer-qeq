"""Preserve the first audit failure; handle omitted zero Counter keys exactly."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=(HERE/'audit_completed_v2.py').read_text()
old='for old,new in changes:'
new="changes.append((\"r['counts']['H32_krylov']==0\",\"r['counts'].get('H32_krylov',0)==0\"))\n"+old
assert source.count(old)==1;source=source.replace(old,new)
old="out=HERE/f'audit-{case}-p{part}-v2'";new="out=HERE/f'audit-{case}-p{part}-v3'"
assert source.count(old)==1;source=source.replace(old,new)
exec(compile(source,'completed-case-audit-sparse-counter-v3','exec'))
