"""Preserve the old runner; derive an offset-independent log-size guard."""
import datetime as dt
import hashlib
import json
from pathlib import Path

R=Path(__file__).resolve().parent
source=R.parent/'conp_setup_force_repair_20261002_v1/guard.py'
before=source.read_text()
old="assert out.tell()+err.tell()<256*1024**2,'log cap'"
new="assert (ROOT/(name+'.stdout')).stat().st_size+(ROOT/(name+'.stderr')).stat().st_size<256*1024**2,'log cap'"
assert before.count(old)==1
after=before.replace(old,new)
with (R/'guard_v2.py').open('x',encoding='utf-8',newline='\n') as f:f.write(after)
with (R/'DERIVATION.json').open('x',encoding='utf-8') as f:json.dump({
    'utc':dt.datetime.now(dt.timezone.utc).isoformat(),
    'original_path':str(source),'original_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
    'derived_sha256':hashlib.sha256((R/'guard_v2.py').read_bytes()).hexdigest(),
    'only_change':'Use filesystem size metadata instead of tell() on inherited shared output handles.',
    'observed_issue':'One native readback JSON record has 31120 gradient entries instead of 32768; cause is not yet proved. All prior bytes and receipts are retained.',
    'scientific_gates_changed':False},f,indent=2)
