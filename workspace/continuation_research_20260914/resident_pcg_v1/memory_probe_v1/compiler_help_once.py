"""One bounded installed-compiler --help query; no compilation or runtime."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
SSH = ['C:/Windows/System32/OpenSSH/ssh.exe', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem',
       '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'HostKeyAlias=13.48.56.68',
       '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=10',
       '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=2',
       'ubuntu@13.60.206.150', '/usr/bin/python3 -B -']
REMOTE = r'''
import base64,hashlib,json,os,pathlib,subprocess,time
P=pathlib.Path
def need(ok,message):
    if not ok: raise RuntimeError(message)
def sha(path):
    h=hashlib.sha256()
    with P(path).open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()
need(os.getuid()==1000,'Ubuntu UID')
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact authorized VM')
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
need(sha(guard)=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83','Guard identity')
state=json.loads(subprocess.check_output(['sudo','-n','/usr/bin/python3',str(guard),'status'],timeout=20))
pending={n:v for n,v in state['state']['jobs'].items() if v['phase']!='received'}
need(set(pending)=={'resident-pcg-compile-v1-20260914'} and
     pending['resident-pcg-compile-v1-20260914']['phase']=='awaiting_results','Prior guard continues holding shutdown')
need(sha('/home/ubuntu/qeq-resident-pcg-20260914-compile-v1/retrieval-manifest.json')==
     '04fa585a1638d9bf9fa0306f785e5f293ff98449cac003b1447c999981e06bd1','Preserved prior receipt')
busy=[]
for comm in P('/proc').glob('[0-9]*/comm'):
    try:
        name=comm.read_text().strip().lower()
        st=comm.with_name('stat').read_text(); procstate=st[st.rfind(')')+2:].split()[0]
    except FileNotFoundError:continue
    if procstate!='Z' and any(v in name for v in ('cslc','ld.lld','simfab','simulator','apptainer','singularity')):busy.append(name)
need(not busy,'No concurrent compiler/linker/container/simulator')
sdk=P('/home/ubuntu/software/cerebras/sdk/cs_sdk')
image=sdk/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
need(sha(image)=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a','Pinned SDK image')
need(sha(sdk/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6','Pinned SDK helper')
root=P('/home/ubuntu/qeq-resident-pcg-20260914-compiler-help-v1')
need(not root.exists() and not root.is_symlink(),'Fresh help-only namespace')
root.mkdir(mode=0o700); (root/'tmp').mkdir(mode=0o700)
env=dict(os.environ,TMPDIR=str(root/'tmp'),APPTAINER_BINDPATH=f'{root}:{root}',
         SINGULARITY_BINDPATH=f'{root}:{root}',PYTHONDONTWRITEBYTECODE='1')
frontend='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
cmd=['/usr/bin/timeout','--kill-after=5s','90s',str(sdk/'cs_python'),'-B',frontend,'--help']
tick=time.monotonic()
r=subprocess.run(cmd,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=110)
need(len(r.stdout)+len(r.stderr)<=1024*1024,'Bounded help output')
print(json.dumps(dict(kind='INSTALLED_COMPILER_HELP_ONLY',returncode=r.returncode,
      wall_seconds=time.monotonic()-tick,compile_operations=0,runtime_sessions=0,
      guard_changed=False,old_evidence_changed=False,namespace=str(root),
      stdout_base64=base64.b64encode(r.stdout).decode(),stderr_base64=base64.b64encode(r.stderr).decode(),
      stdout_sha256=hashlib.sha256(r.stdout).hexdigest(),stderr_sha256=hashlib.sha256(r.stderr).hexdigest())))
'''

def main():
    compile(REMOTE, 'installed-compiler-help', 'exec')
    out = HERE / 'compiler-help-v1'
    out.mkdir(exist_ok=False)
    with (out/'remote-query.py').open('x',encoding='utf8') as f:f.write(REMOTE)
    with (out/'intent.json').open('x') as f:
        json.dump(dict(ssh_processes=1,compiler_help_invocations=1,compile_operations=0,
                       runtime_sessions=0,automatic_retry=False,guard_changes=False),f,indent=2)
    tick=time.monotonic(); result=dict(status='FAIL_HELP_CAPTURE',ssh_processes=1,automatic_retry=False)
    try:
        with (out/'ssh.stdout').open('xb') as stdout,(out/'ssh.stderr').open('xb') as stderr:
            r=subprocess.run(SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=180)
        result['ssh_returncode']=r.returncode
        if r.returncode!=0:raise RuntimeError('SSH diagnostic failed; no retry')
        captured=json.loads((out/'ssh.stdout').read_text())
        for label in ('stdout','stderr'):
            raw=base64.b64decode(captured.pop(label+'_base64'),validate=True)
            if hashlib.sha256(raw).hexdigest()!=captured[label+'_sha256']:raise ValueError('Help hash mismatch')
            with (out/('compiler-help.'+label)).open('xb') as f:f.write(raw)
        result.update(captured)
        if captured['returncode']!=0:raise RuntimeError('Compiler help failed; no retry')
        result['status']='PASS_INSTALLED_HELP_CAPTURE_ONLY'
    except BaseException as exc:result['error']=repr(exc)
    result['transport_wall_seconds']=time.monotonic()-tick
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_INSTALLED_HELP_CAPTURE_ONLY' else 2

if __name__=='__main__':raise SystemExit(main())
