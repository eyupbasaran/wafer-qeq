"""Repair only the preserved post-processing syntax; never rerun science."""
from pathlib import Path
import hashlib,json
p=Path(__file__).with_name('method_cost_breakdown.py');s=p.read_text()
assert s.count("else16")==1
fixed=s.replace('else16','else 16')
compile(fixed,str(p),'exec')
with p.with_name('METHOD_COST_REPAIR.json').open('x') as f:
    json.dump(dict(original_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),transformation='Replace the single else16 token with else 16',original_preserved=True,failed_capture='method-cost-capture-v1',new_capture='method-cost-capture-v2',new_solves=0),f,indent=2)
exec(compile(fixed,str(p),'exec'))
