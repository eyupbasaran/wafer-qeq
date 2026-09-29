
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
