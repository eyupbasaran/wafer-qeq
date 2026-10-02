"""Bounded public read-only review; no issue, PR, comment or other mutation."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parent
GH='C:/Program Files/GitHub CLI/gh.exe'
QUERIES={
    'constantpotential':'repo:openmm/openmm ConstantPotential',
    'constant-potential':'repo:openmm/openmm "constant potential"',
    'preconditioner':'repo:openmm/openmm preconditioner convergence',
}

def main():
    started=time.monotonic()
    assert dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')
    rows=[]
    for name,query in QUERIES.items():
        command=[GH,'api','-X','GET','search/issues','-f','q='+query,'-f','per_page=100']
        with (ROOT/(name+'.command.json')).open('x',encoding='utf-8') as f:
            json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'command':command,'timeout':60},f,indent=2)
        with (ROOT/(name+'.stdout')).open('xb') as out,(ROOT/(name+'.stderr')).open('xb') as err:
            p=subprocess.run(command,stdout=out,stderr=err,timeout=60)
        record={'query':query,'returncode':p.returncode,'sha256':hashlib.sha256((ROOT/(name+'.stdout')).read_bytes()).hexdigest()}
        if p.returncode==0:
            result=json.loads((ROOT/(name+'.stdout')).read_text(encoding='utf-8'))
            record.update(total=result['total_count'],incomplete=result['incomplete_results'],
                          items=[{'number':x['number'],'url':x['html_url'],'title':x['title'],'state':x['state'],'pull_request':'pull_request' in x,'created_at':x['created_at'],'updated_at':x['updated_at']} for x in result['items']])
        rows.append(record)
        print(json.dumps(record),flush=True)
        assert time.monotonic()-started<200
    with (ROOT/'SEARCH_RECEIPT.json').open('x',encoding='utf-8') as f:
        json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'rows':rows,
                   'limits':'Title/body issue and PR search only, first 100 matches per query; discussions and all comments are not exhaustively searched. A missing match cannot prove novelty or absence of a known defect. No upstream mutation.'},f,indent=2)

if __name__=='__main__':main()
