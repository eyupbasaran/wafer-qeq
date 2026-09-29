"""Read-only identity check for the two previously preserved source binaries."""
from datetime import datetime, timezone
import hashlib
import json
import shlex
import subprocess
from probe_vm import HERE, HOST, KEY

REMOTE = r'''
import hashlib,json,os,pathlib,platform,subprocess
if os.getuid()!=1000 or pathlib.Path.home()!=pathlib.Path('/home/ubuntu') or platform.node()!='ip-172-31-47-234':
    raise RuntimeError('Unexpected host identity')
roots={'stock':'/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b',
       'exporter':'/home/ubuntu/waferqeq-tools/lammps-export-c4fe'}
def info(p):
    if not p.exists(): return {'path':str(p),'present':False}
    if p.is_symlink() or not p.is_file(): raise RuntimeError('Unexpected file kind '+str(p))
    s=p.stat()
    with p.open('rb') as f: h=hashlib.file_digest(f,'sha256').hexdigest()
    return {'path':str(p),'present':True,'size':s.st_size,'sha256':h,'mode':oct(s.st_mode&0o777),'uid':s.st_uid}
out={}
for arm,root in roots.items():
    p=pathlib.Path(root)
    if p.is_symlink() or not p.is_dir(): raise RuntimeError('Unexpected build root '+root)
    env=dict(os.environ,GIT_OPTIONAL_LOCKS='0')
    head=subprocess.check_output(['git','-C',root,'rev-parse','HEAD'],env=env,text=True).strip()
    files=[info(p/k) for k in ['src/lmp_serial','src/REAXFF/fix_qeq_reaxff.cpp','src/fix_qeq_reaxff.cpp',
       'src/REAXFF/fix_qeq_reaxff_export.cpp','src/REAXFF/fix_qeq_reaxff_export.h',
       'src/fix_qeq_reaxff_export.cpp','src/fix_qeq_reaxff_export.h']]
    out[arm]={'root':root,'head':head,'files':files}
print(json.dumps(out,indent=2))
'''

def main():
    with (HERE/'build-inventory-intent.json').open('x',encoding='utf8') as f:
        json.dump({'utc':datetime.now(timezone.utc).isoformat(),'host':HOST,'scope':'read-only exact build/source identities','remote_code_sha256':hashlib.sha256(REMOTE.encode()).hexdigest()},f,indent=2)
    cmd=['ssh','-i',str(KEY),'-o','BatchMode=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15',
         '-o','StrictHostKeyChecking=yes',HOST,'python3 -B -c '+shlex.quote(REMOTE)]
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=40)
    result={'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
    with (HERE/'build-inventory-capture.json').open('x',encoding='utf8') as f: json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return p.returncode

if __name__=='__main__': raise SystemExit(main())
