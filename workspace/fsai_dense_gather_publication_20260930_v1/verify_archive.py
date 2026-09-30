"""Portable stdlib archive/cost checker. No extraction, science or network."""
import argparse
from collections import defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import zipfile

def need(ok,label):
    if not ok:raise ValueError(label)
def main(archive,receipt):
    with zipfile.ZipFile(archive) as z:
        manifest=json.loads(z.read('FULL_CONTENT_MANIFEST.json'));files=manifest['files']
        need(len(z.namelist())==len(set(z.namelist())),'No duplicate ZIP names')
        need(set(z.namelist())==set(files)|{'FULL_CONTENT_MANIFEST.json'},'Complete closed inventory')
        for name,pin in files.items():
            need(not name.startswith(('/', '\\')) and '..' not in Path(name).parts,'Safe member name')
            data=z.read(name)
            need(len(data)==pin['bytes'] and hashlib.sha256(data).hexdigest()==pin['sha256'],'Member '+name)
        base='external/fsai_dense_gather_20260930_v2/'
        terminal=json.loads(z.read(base+'evidence-v1/candidates-terminal.json'))
        audit=json.loads(z.read(base+'audit-v2/result.json'));totals=defaultdict(lambda:Decimal(0));keys=set()
        for row in terminal['frames']:
            r=json.loads(z.read(base+'evidence-v1/'+row['result_path']))
            key=(r['case'],r['repeat'],r['arm'],r['step']);need(key not in keys,'Unique cost row');keys.add(key)
            totals[key[:3]]+=sum(Decimal(str(v)) for v in r['components_seconds'].values())
        need(len(keys)==324 and terminal['record_count']==324,'324 records')
        gates=[]
        for c in audit['comparisons']:
            candidate=[totals[c['case'],r,c['candidate_arm']] for r in range(3)]
            baseline=[totals[c['case'],r,c['baseline_arm']] for r in range(3)]
            saving=100*(1-sorted(candidate)[1]/sorted(baseline)[1])
            truth=all(x<y for x,y in zip(candidate,baseline)) and max(candidate)<min(baseline) and saving>=10
            need(truth==c['robust_gate'],'Preserved performance gate')
            need(abs(saving-Decimal(str(c['reduction_of_medians_percent'])))<Decimal('1e-8'),'Preserved percentage')
            gates.append(dict(case=c['case'],baseline=c['baseline_arm'],gate=truth,saving_percent=str(saving)))
    with archive.open('rb') as f:pin=hashlib.file_digest(f,'sha256').hexdigest()
    result=dict(status='PASS_COMPLETE_ARCHIVE_AND_324_RECORD_COST_GATES',archive_sha256=pin,
        archive_bytes=archive.stat().st_size,files=len(files),comparisons=gates,numerical_replay=False,extracted_files=0)
    with receipt.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True)
    a=p.parse_args();main(a.archive,a.receipt)
