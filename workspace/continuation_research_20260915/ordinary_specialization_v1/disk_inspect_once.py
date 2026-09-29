"""One read-only SSH inspection after user-reported EBS growth."""
import importlib.util
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('disk_launch',HERE/'launch_once.py')
launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)
REMOTE=r'''
import json,os,pathlib,subprocess,shutil
P=pathlib.Path
assert os.getuid()==1000
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
commands=[['findmnt','-J','-T','/home/ubuntu','-o','SOURCE,TARGET,FSTYPE,OPTIONS'],
          ['lsblk','-J','-b','-o','NAME,PATH,SIZE,TYPE,FSTYPE,MOUNTPOINTS,PKNAME,SERIAL'],
          ['df','-B1','-T','/home/ubuntu'],
          ['sudo','-n','/usr/bin/python3','/opt/waferqeq-vm-guard/v1/guard.py','--dry-run','status']]
results=[]
for command in commands:
    p=subprocess.run(command,capture_output=True,text=True,timeout=20)
    results.append(dict(command=command,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr))
    assert p.returncode==0,results
print(json.dumps(dict(status='PASS_READ_ONLY_DISK_INSPECTION',results=results,
    disk_free_bytes=shutil.disk_usage('/home/ubuntu').free)))
'''
if __name__=='__main__':
    out=HERE/'disk-inspection-v1';out.mkdir(exist_ok=False)
    (out/'remote.py').write_text(REMOTE)
    (out/'intent.json').write_text(json.dumps(dict(ssh_processes=1,retry=False,remote_writes=False,command=launch.SSH)))
    try:
        p=subprocess.run(launch.SSH,input=REMOTE,text=True,capture_output=True,timeout=100)
        (out/'stdout.txt').write_text(p.stdout);(out/'stderr.txt').write_text(p.stderr)
        result=dict(returncode=p.returncode,ssh_processes=1,retry=False)
        if p.returncode==0:result.update(json.loads(p.stdout))
    except Exception as exc:result=dict(status='FAIL_INSPECTION_NO_RETRY',error=repr(exc))
    (out/'result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
