"""One read-only VM identity/binary/resource check, no execution or retries."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

HERE=Path(__file__).resolve().parent
HOST='ubuntu@13.48.56.68'
KEY=Path(r'C:\Users\eyupa\Desktop\crbrs.pem')
REMOTE=r'''
import hashlib,json,os,pathlib,platform,shutil,subprocess
h=pathlib.Path('/home/ubuntu')
if os.getuid()!=1000 or pathlib.Path.home()!=h or platform.node()!='ip-172-31-47-234':
    raise RuntimeError('Unexpected host identity')
expected={
'stock':('/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b/src/lmp_serial','b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b'),
'exporter':('/home/ubuntu/waferqeq-tools/lammps-export-c4fe/src/lmp_serial','3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e')}
binaries={}
for name,(path,wanted) in expected.items():
    p=pathlib.Path(path); item={'path':path,'expected_sha256':wanted,'present':p.is_file(),'symlink':p.is_symlink()}
    if item['present'] and not item['symlink']:
        st=p.stat()
        with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        item.update(size=st.st_size,uid=st.st_uid,mode=oct(st.st_mode&0o777),sha256=digest,match=digest==wanted)
    binaries[name]=item
matches=[]
for line in subprocess.check_output(['ps','-eo','pid,comm,args'],text=True).splitlines()[1:]:
    cols=line.strip().split(None,2)
    if len(cols)>1 and cols[1] in ('lmp','lmp_serial','lmp_mpi','cslc','cs_python','simfab','apptainer','cmake','cc1plus','make','ninja'):
        matches.append(line.strip())
result={'hostname':platform.node(),'uid':os.getuid(),'cpu_count':os.cpu_count(),
'free_bytes':shutil.disk_usage(h).free,'memory':pathlib.Path('/proc/meminfo').read_text().splitlines()[:3],
'matching_processes':matches,'binaries':binaries,
'fresh_namespace_absent':not (h/'qeq-temporal-source-20260911-v1').exists(),
'remote_writes':0,'scientific_program_invocations':0}
result['trees'] = {}
for name, tree in [('stock', h/'waferqeq-tools/lammps-c4fe7a5b'), ('exporter', h/'waferqeq-tools/lammps-export-c4fe')]:
    git = subprocess.run(['git','-C',str(tree),'rev-parse','HEAD'],capture_output=True,text=True,timeout=5)
    paths = ['src/REAXFF/fix_qeq_reaxff.cpp','src/REAXFF/fix_qeq_reaxff.h','src/MAKE/Makefile.serial','src/REAXFF/fix_qeq_reaxff_export.cpp','src/REAXFF/fix_qeq_reaxff_export.h']
    identities = {}
    for rel in paths:
        p=tree/rel
        if p.is_file():
            raw=p.read_bytes()
            identities[rel]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
            if rel.endswith('fix_qeq_reaxff.h'): identities[rel]['text']=raw.decode()
    result['trees'][name]={'head':git.stdout.strip(),'git_returncode':git.returncode,'files':identities}
result['build_tools']={x:shutil.which(x) for x in ('make','g++','git','cmake','gzip','tar')}
print(json.dumps(result,indent=2))
if not all(x.get('match') for x in binaries.values()): raise SystemExit(2)
'''

def save(path,value):
    with path.open('x',encoding='utf8') as f:json.dump(value,f,indent=2)

def main():
    if not KEY.is_file():raise FileNotFoundError('Expected SSH key absent')
    save(HERE/'vm-probe-intent.json',{'utc':datetime.now(timezone.utc).isoformat(),'host':HOST,
        'scope':'Read-only exact identity/binaries/resources','remote_script_sha256':hashlib.sha256(REMOTE.encode()).hexdigest(),
        'automatic_retry':False,'connection_attempts':1})
    cmd=['ssh','-i',str(KEY),'-o','BatchMode=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15',
         '-o','StrictHostKeyChecking=yes',HOST,'python3 -B -c '+shlex.quote(REMOTE)]
    try:
        p=subprocess.run(cmd,capture_output=True,timeout=35)
        result={'returncode':p.returncode,'stdout':p.stdout.decode('utf8',errors='replace'),'stderr':p.stderr.decode('utf8',errors='replace')}
    except subprocess.TimeoutExpired as exc:
        result={'returncode':None,'failure':'Connection/retrieval timeout; no retry',
            'stdout':(exc.stdout or b'').decode('utf8',errors='replace'),'stderr':(exc.stderr or b'').decode('utf8',errors='replace')}
    save(HERE/'vm-probe-capture.json',result)
    print(json.dumps(result,indent=2))
    return 0 if result['returncode']==0 else 2

if __name__=='__main__':raise SystemExit(main())
