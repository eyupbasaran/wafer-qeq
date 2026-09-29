"""One read-only guard diagnosis after ack failed before any state transition."""
import importlib.util
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('guard_diag_ssh',HERE/'inspect_host.py')
host=importlib.util.module_from_spec(s);s.loader.exec_module(host)
REMOTE=r'''
import hashlib,json,os,pathlib,subprocess
P=pathlib.Path
assert os.getuid()==1000
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
assert not guard.is_symlink() and hashlib.sha256(guard.read_bytes()).hexdigest()=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
state=json.loads(subprocess.check_output(['sudo','-n','/usr/bin/python3',str(guard),'status'],timeout=20))
print(json.dumps(dict(status='PASS_READ_ONLY_GUARD_DIAGNOSIS',guard=state,remote_writes=0,workloads_started=0),indent=2))
'''

def main():
    out=HERE/'thread1-ack-guard-diagnosis-v1';out.mkdir(exist_ok=False)
    compile(REMOTE,'read-only-guard-diagnosis','exec')
    with (out/'intent.json').open('x') as f:json.dump(dict(command=host.SSH,remote_script=REMOTE,remote_writes=0,retries=0),f,indent=2)
    result=dict(status='FAIL_READ_ONLY_DIAGNOSIS',retry=False)
    try:
        with (out/'stdout.json').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            p=subprocess.run(host.SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=30)
        result['returncode']=p.returncode
        assert p.returncode==0
        result.update(json.loads((out/'stdout.json').read_text()))
    except BaseException as exc:result['error']=repr(exc)
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_READ_ONLY_GUARD_DIAGNOSIS' else 2

if __name__=='__main__':raise SystemExit(main())
