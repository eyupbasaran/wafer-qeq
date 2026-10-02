"""Registered single-expression repair arm, same fixed cases and limits."""
import json
import sys
from unittest.mock import patch
from guard import ROOT
import run_static
def main():
    failures=[]
    for case in ['zero-solute','balanced-solute','positive-solute']:
        name=case+'-repaired-relb-v1'
        args=['run_static.py','--name',name,'--binary',str(ROOT/'preserved-builds/repaired-expression-v1/lmp.exe'),
              '--solver','pcg','--stopping','rel_B','--case',case,'--input','static_case_v2.in']
        try:
            with patch.object(sys,'argv',args):run_static.main()
        except RuntimeError:
            rec=json.loads((ROOT/(name+'.json')).read_text())
            if 'guard_failure' in rec or 'cleanup_incomplete' in rec:raise
            failures.append({'name':name,'returncode':rec['returncode']})
    print(json.dumps({'completed_registered_arms':3,'nonzero_exit_runs':failures}))
if __name__=='__main__':main()
