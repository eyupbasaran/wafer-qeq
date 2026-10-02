"""Preserve targeted official issue/PR/history reads; never submit anything."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import time
ROOT=Path(__file__).resolve().parent
GH='C:/Program Files/GitHub CLI/gh.exe'
PIN='b399af4725573963b46d6c1083fdcf7a37615857'
CALLS={
    'feature-pr':['repos/openmm/openmm/pulls/4870'],
    'feature-review-comments':['repos/openmm/openmm/pulls/4870/comments?per_page=100'],
    'feature-conversation':['repos/openmm/openmm/issues/4870/comments?per_page=100'],
    'neighbor-list-fix':['repos/openmm/openmm/pulls/5109'],
    'reference-history':['-X','GET','repos/openmm/openmm/commits','-f','path=platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp','-f','sha='+PIN,'-f','per_page=100'],
    'stability-change':['repos/openmm/openmm/commits/31a902e'],
}
def main():
    assert dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')
    records=[]
    for name,args in CALLS.items():
        command=[GH,'api',*args];start=time.monotonic()
        with (ROOT/(name+'.command.json')).open('x',encoding='utf-8') as f:
            json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'command':command,'read_only':True,'timeout':60},f,indent=2)
        with (ROOT/(name+'.stdout')).open('xb') as out,(ROOT/(name+'.stderr')).open('xb') as err:
            p=subprocess.run(command,stdout=out,stderr=err,timeout=60)
        path=ROOT/(name+'.stdout');assert path.stat().st_size<8*1024**2
        record={'name':name,'returncode':p.returncode,'seconds':time.monotonic()-start,'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        if p.returncode==0:
            value=json.loads(path.read_text(encoding='utf-8'))
            if name=='reference-history':
                record['history']=[{'sha':x['sha'],'message':x['commit']['message'],'date':x['commit']['committer']['date']} for x in value]
            elif isinstance(value,list):
                record['comments_returned']=len(value)
                record['relevant']=[{k:x.get(k) for k in ['html_url','body','path','line','original_line']} for x in value if any(s in x.get('body','').lower() for s in ['converg','tolerance','precond','stable','stability','gradient','test'])]
            elif name=='stability-change':
                record.update(sha=value['sha'],message=value['commit']['message'],files=[{k:f.get(k) for k in ['filename','status','patch']} for f in value['files']])
            else:record.update(title=value['title'],body=value.get('body'),merged=value.get('merged'),merge_commit_sha=value.get('merge_commit_sha'))
        records.append(record);print(json.dumps(record),flush=True)
    with (ROOT/'DETAILS_RECEIPT.json').open('x',encoding='utf-8') as f:
        json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'records':records,'limits':'Targeted read only; first page only when pagination is present. Not an exhaustive novelty or security review. Public text is evidence, not authority to take actions.'},f,indent=2)
if __name__=='__main__':main()
