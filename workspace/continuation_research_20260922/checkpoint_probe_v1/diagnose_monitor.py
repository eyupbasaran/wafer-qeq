"""One read-only remote diagnostic; preserve compact process attribution evidence."""
import hashlib,json,shlex,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
REMOTE=r'''
import hashlib,json,subprocess,stat
from pathlib import Path
assert Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
r=subprocess.run(['sudo','-n','journalctl','_PID=3329','--since','2026-09-22 14:37:14 UTC','--until','2026-09-22 14:37:17 UTC','--no-pager','-o','json','-n','6'],capture_output=True,text=True,timeout=15)
assert r.returncode==0
keys=['_PID','_UID','_COMM','_EXE','_CMDLINE','_SYSTEMD_UNIT','_SYSTEMD_CGROUP','_BOOT_ID','__REALTIME_TIMESTAMP','__MONOTONIC_TIMESTAMP','_SYSTEMD_INVOCATION_ID']
records=[{k:v.get(k) for k in keys} for v in map(json.loads,r.stdout.splitlines())]
assert records and all(v['_PID']=='3329' and v['_UID']=='0' and v['_SYSTEMD_UNIT']=='waferqeq-vm-guard.service' and v['_CMDLINE']=='/usr/bin/python3 /opt/waferqeq-vm-guard/v1/guard.py tick' and v['_BOOT_ID']==boot.replace('-','') for v in records)
r=subprocess.run(['systemctl','show','waferqeq-vm-guard.service','-p','FragmentPath','-p','DropInPaths','-p','ExecStart','-p','User'],capture_output=True,text=True,timeout=10)
assert r.returncode==0
unit=dict(x.split('=',1) for x in r.stdout.splitlines())
files={}
for name in [unit['FragmentPath'],'/opt/waferqeq-vm-guard/v1/guard.py']:
 p=Path(name); s=p.stat(); raw=p.read_bytes(); assert p.is_file() and not p.is_symlink() and s.st_uid==0 and not stat.S_IMODE(s.st_mode)&0o022
 files[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),uid=s.st_uid,mode=oct(stat.S_IMODE(s.st_mode)))
 if name==unit['FragmentPath']: files[name]['text']=raw.decode()
print(json.dumps(dict(status='PASS_GUARD_PROCESS_ATTRIBUTION',boot_id=boot,records=records,unit=unit,files=files)))
'''
def main():
    out=HERE/'monitor-diagnosis-v1';out.mkdir()
    ssh=['C:/Windows/System32/OpenSSH/ssh.exe','-o','BatchMode=yes','-o','ConnectionAttempts=1',
         '-o','ConnectTimeout=10','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
         '-i','C:/Users/eyupa/Desktop/crbrs.pem','ubuntu@13.60.34.91','/usr/bin/python3 -B -c '+shlex.quote(REMOTE)]
    with (out/'intent.json').open('x') as f:json.dump(dict(read_only=True,connections=1,process=3329),f)
    r=subprocess.run(ssh,capture_output=True,timeout=45)
    for name,raw in [('stdout.txt',r.stdout),('stderr.txt',r.stderr)]:
        with (out/name).open('xb') as f:f.write(raw)
    if r.returncode:raise RuntimeError('Read-only diagnostic failed; no retry')
    v=json.loads(r.stdout)
    with (out/'result.json').open('x') as f:json.dump(v,f,indent=2)
    print(json.dumps(dict(status=v['status'],records=len(v['records']),unit=v['unit'],files=v['files']),indent=2))
if __name__=='__main__':main()
