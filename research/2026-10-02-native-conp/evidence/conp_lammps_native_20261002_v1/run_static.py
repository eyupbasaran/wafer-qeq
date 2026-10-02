"""Exclusive bounded native run; no implicit retry or hidden mutation of inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from guard import ROOT,run,now

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--name',required=True)
    ap.add_argument('--binary',required=True)
    ap.add_argument('--solver',choices=['inv','pcg'],required=True)
    ap.add_argument('--stopping',choices=['res','rel_B'],required=True)
    ap.add_argument('--case',choices=['zero-solute','balanced-solute','positive-solute'],required=True)
    ap.add_argument('--input',choices=['static_case.in','static_case_v2.in'],default='static_case.in')
    a=ap.parse_args()
    assert all(c.isalnum() or c in '-_' for c in a.name)
    protocol=ROOT/'static_cohort_protocol.json'
    p=json.loads(protocol.read_text())
    runs=ROOT/'static-runs';runs.mkdir(exist_ok=True)
    assert len(list(runs.iterdir()))<p['limits']['native_solve_attempts_including_qualification_max']
    dest=runs/a.name;dest.mkdir()
    src=ROOT/a.input;shutil.copy2(src,dest/'input.in')
    binary=Path(a.binary).resolve();assert binary.is_file()
    charges=next(x['solution_charges'] for x in p['cases'] if x['name']==a.case)
    meta=dict(created_utc=now().isoformat(),arguments=vars(a),binary=str(binary),binary_sha256=sha(binary),input_sha256=sha(src),protocol_sha256=sha(protocol),solution_charges=charges)
    (dest/'identity.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    args=[binary,'-in','input.in','-log','native.log','-var','solver',a.solver,'-var','stopping',a.stopping,'-var','qs1',str(charges[0]),'-var','qs2',str(charges[1])]
    run(a.name,args,120,cwd=dest)
if __name__=='__main__':main()
