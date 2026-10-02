import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

R=Path(__file__).resolve().parent
assert (dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')-dt.datetime.now(dt.timezone.utc)).total_seconds()>1800
results=[]
for label,path in [('old',R.parent/'conp_setup_force_repair_20261002_v1/guard.py'),('v2',R/'guard_v2.py')]:
    s=importlib.util.spec_from_file_location('guard_'+label,path);g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
    g.ROOT=R;g.END=dt.datetime.fromisoformat('2026-10-02T08:30:00+00:00')
    name='known-byte-'+label
    g.run(name,[sys.executable,'-B',R/'logger.py',R/(name+'-expected.json')],60,cwd=R)
    expected=json.loads((R/(name+'-expected.json')).read_text());actual=(R/(name+'.stdout')).read_bytes()
    rows=[json.loads(line) for line in actual.splitlines()]
    result={'guard':label,'expected':expected,'actual_bytes':len(actual),'actual_sha256':hashlib.sha256(actual).hexdigest(),
            'passed':len(actual)==expected['bytes'] and hashlib.sha256(actual).hexdigest()==expected['sha256'] and len(rows)==20 and all(len(row['values'])==240000 and all(value==row['index'] for value in row['values']) for row in rows)}
    results.append(result);print(json.dumps(result),flush=True)
with (R/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'rows':results,
    'limits':'Bounded known-byte stream test, not proof that prior scientific files are uncorrupted. A passing old guard would not explain the observed truncated vector.'},f,indent=2)
assert results[1]['passed']
