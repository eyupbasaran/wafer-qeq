"""Locate the exact saved-byte discrepancy; no solver and no modification of logs."""
import datetime as dt
import hashlib
import json
from pathlib import Path
R=Path(__file__).resolve().parent
name='official-unequal-neg-gauge-cg-warm'
a=(R/(name+'.stdout')).read_bytes();b=(R/(name+'-readback-recovery-v1.stdout')).read_bytes()
i=0
while i<min(len(a),len(b)) and a[i]==b[i]:i+=1
j=0
while j<min(len(a)-i,len(b)-i) and a[-1-j]==b[-1-j]:j+=1
old_middle=a[i:len(a)-j];new_middle=b[i:len(b)-j]
result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'old_bytes':len(a),'new_bytes':len(b),
    'old_sha256':hashlib.sha256(a).hexdigest(),'new_sha256':hashlib.sha256(b).hexdigest(),
    'identical_prefix_bytes':i,'identical_suffix_bytes':j,'old_middle_bytes':len(old_middle),
    'new_middle_bytes':len(new_middle),'new_middle_sha256':hashlib.sha256(new_middle).hexdigest(),
    'exact_single_deletion_relationship':len(old_middle)==0 and b[:i]+b[len(b)-j:]==a,
    'interpretation':'This compares complete repeat readback logs only. A single missing block establishes their byte relationship, not the operating-system or writer cause. The original incomplete record remains invalid and preserved.'}
with (R/'READBACK_BYTE_DISCREPANCY.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
print(json.dumps(result))
