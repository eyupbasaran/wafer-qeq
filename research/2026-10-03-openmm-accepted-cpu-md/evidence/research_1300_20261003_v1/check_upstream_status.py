"""Bounded public primary-source novelty check; no GitHub mutations or auth."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
destination = HERE/'upstream-status-v1'
destination.mkdir(exist_ok=False)
base = 'https://api.github.com/'
requests = [
    ('cpu-history', base+'repos/openmm/openmm/commits?'+urllib.parse.urlencode({'path':'platforms/cpu/src/CpuConstantPotentialForce.cpp','per_page':5})),
    ('potential-issues', base+'search/issues?'+urllib.parse.urlencode({'q':'repo:openmm/openmm "constant potential"','per_page':50,'sort':'updated'})),
    ('symbol-issues', base+'search/issues?'+urllib.parse.urlencode({'q':'repo:openmm/openmm ConstantPotential','per_page':50,'sort':'updated'})),
]
records = []
for name, url in requests:
    request = urllib.request.Request(url, headers={'User-Agent':'qeq-research-readonly','Accept':'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read(2*1024**2+1)
            assert len(raw) <= 2*1024**2
        value = json.loads(raw)
        with (destination/(name+'.json')).open('xb') as f:
            f.write(raw)
        record = {'name':name, 'url':url, 'sha256':hashlib.sha256(raw).hexdigest(),
                  'utc':dt.datetime.now(dt.timezone.utc).isoformat()}
        if name == 'cpu-history':
            record['commits'] = [{'sha':v['sha'],'date':v['commit']['committer']['date'],
                                  'message':v['commit']['message'],'url':v['html_url']} for v in value]
        else:
            record['total_count'] = value['total_count']
            record['incomplete_results'] = value.get('incomplete_results')
            record['items'] = [{'number':v['number'],'title':v['title'],'state':v['state'],
                               'url':v['html_url'],'updated_at':v['updated_at']} for v in value['items']]
        records.append(record)
    except Exception as error:
        records.append({'name':name,'url':url,'error':str(error),'no_retry':True})
with (destination/'index.json').open('x') as f:
    json.dump(records, f, indent=2)
print(json.dumps(records, indent=2))
