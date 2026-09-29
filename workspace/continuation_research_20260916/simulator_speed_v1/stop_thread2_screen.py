"""Operator stop of this owned slow host-tuning trial; no retry or cleanup.

The full-capture trial has not reached the baseline's first D2H completion
after the baseline36.6 minutes. Preserve it as manually stopped/unqualified.
This does not prove deadlock or establish its hypothetical completion time.
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('stop_host_ssh',HERE/'inspect_host.py')
host=importlib.util.module_from_spec(s);s.loader.exec_module(host)
REMOTE=r'''
import hashlib,json,os,pathlib,signal,subprocess
P=pathlib.Path
assert os.getuid()==1000
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
root=P('/home/ubuntu/qeq-resident-pcg-clockfix50x30-threads2-20260916-runtime-v1')
assert root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000
def checked(path):
    assert path.is_file() and not path.is_symlink() and path.stat().st_uid==1000
    return path.read_bytes()
assert hashlib.sha256(checked(root/'simulator_driver.py')).hexdigest()=='a366b0216bfb2ccca52c778d4af1751d3ddad60508f1864b363a203567fae84d'
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
assert not guard.is_symlink() and hashlib.sha256(guard.read_bytes()).hexdigest()=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
state=json.loads(subprocess.check_output(['sudo','-n','/usr/bin/python3',str(guard),'status'],timeout=15))
job='resident-clockfix50x30-threads2-runtime-v1-20260916'
pending={k:v for k,v in state['state']['jobs'].items() if v['phase']!='received'}
assert set(pending)=={job}
status=root/'logs/runtime.status.json'
if status.exists():
    value=json.loads(checked(status));assert value['known_terminated'] is True
    print(json.dumps(dict(status='ALREADY_TERMINATED_NO_SIGNAL',signal_count=0,runtime_status=value)))
else:
    assert pending[job]['phase']=='active'
    owner=json.loads(checked(root/'logs/runtime.owner.json'))
    pid=owner['pid'];assert isinstance(pid,int) and pid==owner['pgid'] and pid>1
    raw=P('/proc',str(pid),'stat').read_text();fields=raw[raw.rfind(')')+2:].split()
    assert fields[0]!='Z' and int(fields[2])==pid and int(fields[19])==owner['start_ticks']
    assert os.getpgid(0)!=pid
    cmd=P('/proc',str(pid),'cmdline').read_bytes().split(bytes([0]))
    assert str(root/'simulator_driver.py').encode() in cmd and str(root/'build').encode() in cmd
    assert P('/proc',str(pid),'cwd').resolve()==root
    os.killpg(pid,signal.SIGTERM)
    print(json.dumps(dict(status='ONE_TERM_SENT_TO_EXACT_OWNED_RUNTIME_GROUP',signal_count=1,
        pid=pid,pgid=pid,start_ticks=owner['start_ticks'],job=job,retry=False,
        remote_source_or_evidence_mutations=0,guard_mutations=0,
        termination_not_yet_verified=True,
        reason='Operator stops slow configuration screen; preserve failed/incomplete evidence; no deadlock claim')))
'''

def main():
    compile(REMOTE,'bounded-owned-stop','exec')
    out=HERE/'thread2-operator-stop-v1';out.mkdir(exist_ok=False)
    with (out/'intent.json').open('x') as f:json.dump(dict(command=host.SSH,script=REMOTE,
        scope='Stop this owned experiment only; no cleanup, restart or retry'),f,indent=2)
    result=dict(status='FAIL_OPERATOR_STOP',retry=False,ssh_processes=1)
    try:
        with (out/'stdout.json').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            p=subprocess.run(host.SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=30)
        result['returncode']=p.returncode
        assert p.returncode==0
        result.update(json.loads((out/'stdout.json').read_text()))
    except BaseException as exc:result['error']=repr(exc)
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 2 if result['status']=='FAIL_OPERATOR_STOP' else 0

if __name__=='__main__':raise SystemExit(main())
