"""One read-only SSH inventory for the authorized water source qualification."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
HOST = 'ubuntu@13.48.56.68'
KEY = Path(r'C:\Users\eyupa\Desktop\crbrs.pem')
REMOTE = r'''
import json,os,pathlib,platform,shutil,subprocess
h=pathlib.Path('/home/ubuntu')
if os.getuid()!=1000 or pathlib.Path.home()!=h or platform.node()!='ip-172-31-47-234':
    raise RuntimeError('Unexpected host identity; no work authorized on this identity')
roots=[]
for base in [h,h/'software']:
    if base.is_dir():
        for p in sorted(base.iterdir()):
            if any(s in p.name.lower() for s in ['lammps','waferqeq-lammps','qeq-export']):
                roots.append({'path':str(p),'directory':p.is_dir(),'symlink':p.is_symlink()})
matches=[]
for line in subprocess.check_output(['ps','-eo','pid,comm,args'],text=True).splitlines()[1:]:
    cols=line.strip().split(None,2)
    if len(cols)>1 and cols[1] in ['lmp','lmp_serial','lmp_mpi','cslc','cs_python','simfab','apptainer','cmake','cc1plus','make','ninja']:
        matches.append(line.strip())
print(json.dumps({'hostname':platform.node(),'uid':os.getuid(),'cpu_count':os.cpu_count(),
 'free_bytes':shutil.disk_usage(h).free,'memory':pathlib.Path('/proc/meminfo').read_text().splitlines()[:3],
 'candidate_roots':roots,'matching_processes':matches,
 'tools':{k:shutil.which(k) for k in ['python3','cmake','ninja','g++','mpirun','git','lmp','lmp_serial']},
 'fresh_namespace_absent':not (h/'qeq-water3000-source-20260909-v1').exists()},indent=2))
'''

def main():
    if not KEY.is_file():
        raise FileNotFoundError('Expected SSH key is absent')
    with (HERE/'vm-probe-intent.json').open('x',encoding='utf8') as f:
        json.dump({'utc':datetime.now(timezone.utc).isoformat(),'host':HOST,'scope':'read-only identity/resource/LAMMPS inventory','automatic_retry':False},f,indent=2)
    cmd=['ssh','-i',str(KEY),'-o','BatchMode=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15',
         '-o','StrictHostKeyChecking=yes',HOST,'python3 -B -c '+__import__('shlex').quote(REMOTE)]
    try:
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=35)
        result={'host':HOST,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
    except subprocess.TimeoutExpired as exc:
        result={'host':HOST,'returncode':None,'failure':'local process deadline exceeded',
                'stdout':str(exc.stdout or ''),'stderr':str(exc.stderr or '')}
    with (HERE/'vm-probe-capture.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['returncode']==0 else 1

if __name__=='__main__':
    raise SystemExit(main())
