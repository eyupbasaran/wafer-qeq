"""Run each registered original-build arm once, preserving failures."""
import sys
from unittest.mock import patch
import run_static
from guard import ROOT

def main():
    qual=ROOT/'qualification_v2_audit.json'
    import json
    assert json.loads(qual.read_text())['results'][0]['accepted']
    failures=[]
    for case in ['zero-solute','balanced-solute','positive-solute']:
        for arm,solver,stop in [('original-relb','pcg','rel_B'),('original-res','pcg','res'),('inverse','inv','res')]:
            name=case+'-'+arm+'-v1'
            args=['run_static.py','--name',name,'--binary',str(ROOT/'preserved-builds/original-v2-manifest-corrected/lmp.exe'),
                  '--solver',solver,'--stopping',stop,'--case',case,'--input','static_case_v2.in']
            try:
                with patch.object(sys,'argv',args):run_static.main()
            except RuntimeError as e:
                # Only known completed scientific failures may let the next registered arm proceed.
                rp=ROOT/(name+'.json');assert rp.exists()
                rec=json.loads(rp.read_text())
                if 'guard_failure' in rec or 'cleanup_incomplete' in rec:raise
                failures.append({'name':name,'returncode':rec['returncode']})
    print(json.dumps({'completed_registered_arms':9,'nonzero_exit_runs':failures}))
if __name__=='__main__':main()
