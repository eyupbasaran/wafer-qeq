"""One SSH; bounded SDK ELF utility inventory and help. No object execution."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'memory_probe_v1'))
from compiler_help_once import SSH

SUPPORT = r'''
import base64,hashlib,json,os,pathlib,selectors,signal,subprocess,time
P=pathlib.Path
def need(ok,message):
    if not ok: raise RuntimeError(message)
def sha(path):
    h=hashlib.sha256()
    with P(path).open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''): h.update(block)
    return h.hexdigest()
def members(pgid):
    live=[]
    for p in P('/proc').glob('[0-9]*/stat'):
        try:
            raw=p.read_text(); fields=raw[raw.rfind(')')+2:].split()
            if int(fields[2])==pgid and fields[0]!='Z': live.append(int(p.parent.name))
        except (FileNotFoundError,ProcessLookupError): pass
    return live
def bounded(args,seconds,cap,**kwargs):
    tick=time.monotonic(); deadline=tick+seconds
    proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          start_new_session=True,**kwargs)
    sel=selectors.DefaultSelector(); buffers={'stdout':bytearray(),'stderr':bytearray()}
    for name,pipe in [('stdout',proc.stdout),('stderr',proc.stderr)]:
        os.set_blocking(pipe.fileno(),False); sel.register(pipe,selectors.EVENT_READ,name)
    fault=None; killed=[]
    try:
        while sel.get_map():
            if time.monotonic()>=deadline:
                fault='deadline'; break
            for key,_ in sel.select(min(0.1,max(0,deadline-time.monotonic()))):
                chunk=os.read(key.fileobj.fileno(),min(16384,cap+1))
                if not chunk: sel.unregister(key.fileobj); continue
                remaining=cap-sum(len(b) for b in buffers.values())
                buffers[key.data].extend(chunk[:remaining])
                if len(chunk)>remaining: fault='output_limit'; break
            if fault: break
        if proc.poll() is None:
            try: proc.wait(timeout=max(0.01,deadline-time.monotonic()))
            except subprocess.TimeoutExpired: fault=fault or 'deadline'
    except BaseException as exc: fault=repr(exc)
    finally:
        if proc.poll() is None or members(proc.pid):
            for sig in (signal.SIGTERM,signal.SIGKILL):
                try: os.killpg(proc.pid,sig); killed.append(int(sig))
                except ProcessLookupError: pass
                until=time.monotonic()+2
                while time.monotonic()<until:
                    proc.poll()
                    if not members(proc.pid): break
                    time.sleep(0.05)
                if not members(proc.pid): break
        try: proc.wait(timeout=1)
        except subprocess.TimeoutExpired: fault=fault or 'reap_timeout'
        sel.close(); proc.stdout.close(); proc.stderr.close()
    live=members(proc.pid)
    out=dict(args=args,returncode=proc.returncode,fault=fault,signals=killed,
             known_terminated=proc.returncode is not None and not live,
             live_group=live,wall_seconds=time.monotonic()-tick)
    for name,buf in buffers.items():
        out[name+'_base64']=base64.b64encode(buf).decode()
        out[name+'_sha256']=hashlib.sha256(buf).hexdigest()
        out[name+'_bytes']=len(buf)
    out['passed']=out['returncode']==0 and out['known_terminated'] and not fault and not killed
    return out
'''

PROBE = SUPPORT + r'''
root=P('/cb/toolchains/llvm/cerebras/202602052146-6014-df837627/bin')
inventory=[]; records=[]
for name in ('llvm-readelf','llvm-objdump','llvm-dwarfdump'):
    p=root/name; item=dict(path=str(p),exists=p.exists(),symlink=p.is_symlink())
    if p.exists():
        resolved=p.resolve(strict=True)
        need(resolved.parent==root,'Utility resolves within pinned toolchain bin')
        need(resolved.is_file() and os.access(resolved,os.X_OK),'Executable utility')
        item.update(resolved=str(resolved),bytes=resolved.stat().st_size,sha256=sha(resolved))
        for option in ('--version','--help'):
            r=bounded([str(p),option],8,128*1024,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
            records.append(r)
            if not r['passed']:
                print(json.dumps(dict(status='FAIL_UTILITY_HELP',inventory=inventory+[item],records=records)))
                raise SystemExit(2)
    inventory.append(item)
print(json.dumps(dict(status='PASS_UTILITY_DISCOVERY',inventory=inventory,records=records,
                     object_inputs=0,compile_operations=0,runtime_sessions=0)))
'''

REMOTE = SUPPORT + '\nPROBE=' + repr(PROBE) + r'''
need(os.getuid()==1000,'Ubuntu UID')
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact VM')
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
need(sha(guard)=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83','Guard identity')
def guard_state():
    return json.loads(subprocess.check_output(['sudo','-n','/usr/bin/python3',str(guard),'status'],timeout=15))['state']
before=guard_state()
pending={n:v for n,v in before['jobs'].items() if v['phase']!='received'}
need(set(pending)=={'resident-outline-reduce-compile-v1-20260914'} and
     pending['resident-outline-reduce-compile-v1-20260914']['phase']=='awaiting_results','Preserved guard holds shutdown')
old=P('/home/ubuntu/qeq-resident-pcg-outline-reduce-20260914-compile-v1')
receipt=old/'retrieval-manifest.json'
need(sha(receipt)=='175664a38273d0be8f6220c2a569232379a23231b22afc61a9cdd93e51c074c4','Prior receipt')
manifest=json.loads(receipt.read_text())['files']
selected=[n for n in manifest if n.startswith('objects/pilot/') or n.endswith('kernel.csl') or
          n in ('logs/pilot.status.json','generation-manifest.json','package.tar')]
need(len([n for n in selected if n.startswith('objects/pilot/') and n.endswith('.o')])==4,'Four preserved objects')
def verify_preserved():
    need(sha(receipt)=='175664a38273d0be8f6220c2a569232379a23231b22afc61a9cdd93e51c074c4','Receipt unchanged')
    for n in selected:
        p=old/n
        need(not p.is_symlink() and p.is_file() and p.stat().st_size==manifest[n]['bytes'] and
             sha(p)==manifest[n]['sha256'],'Preserved evidence: '+n)
verify_preserved()
def census():
    busy=[]
    for comm in P('/proc').glob('[0-9]*/comm'):
        try:
            name=comm.read_text().strip().lower(); st=comm.with_name('stat').read_text()
            state=st[st.rfind(')')+2:].split()[0]
        except FileNotFoundError: continue
        if state!='Z' and any(v in name for v in ('cslc','ld.lld','simfab','simulator','apptainer','singularity')): busy.append(name)
    need(not busy,'No concurrent compiler/container/simulator: '+repr(busy))
census()
sdk=P('/home/ubuntu/software/cerebras/sdk/cs_sdk')
need(sha(sdk/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif')=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a','Pinned SDK image')
need(sha(sdk/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6','Pinned helper')
root=P('/home/ubuntu/qeq-resident-pcg-20260914-sdk-elf-tools-v1')
need(not root.exists() and not root.is_symlink(),'Fresh diagnostic namespace')
root.mkdir(mode=0o700); (root/'tmp').mkdir(mode=0o700)
env=dict(os.environ,TMPDIR=str(root/'tmp'),APPTAINER_BINDPATH=f'{root}:{root}',
         SINGULARITY_BINDPATH=f'{root}:{root}',PYTHONDONTWRITEBYTECODE='1')
r=bounded([str(sdk/'cs_python'),'-B','-c',PROBE],90,2*1024*1024,cwd=root,env=env)
verify_preserved(); after=guard_state(); census()
need(before==after,'Guard unchanged')
print(json.dumps(dict(kind='SDK_ELF_TOOLS_HELP_ONLY',command=r,
      namespace=str(root),preserved_files_checked=selected,guard_unchanged=True,
      compile_operations=0,runtime_sessions=0,object_inputs=0)))
raise SystemExit(0 if r['passed'] else 2)
'''

def decode(record, label):
    raw=base64.b64decode(record[label+'_base64'],validate=True)
    if hashlib.sha256(raw).hexdigest()!=record[label+'_sha256']:
        raise ValueError('Capture hash mismatch')
    return raw

def main():
    for name,source in [('support',SUPPORT),('probe',PROBE),('remote',REMOTE)]: compile(source,name,'exec')
    out=HERE/'sdk-tools-v1'; out.mkdir(exist_ok=False)
    for name,source in [('remote-query.py',REMOTE),('container-query.py',PROBE)]:
        with (out/name).open('x',encoding='utf8') as f: f.write(source)
    with (out/'intent.json').open('x') as f:
        json.dump(dict(ssh_processes=1,container_helpers=1,max_utility_help_commands=6,
            compile_operations=0,runtime_sessions=0,object_inputs=0,retry=False,shutdown=False),f,indent=2)
    result=dict(status='FAIL_SDK_TOOL_DISCOVERY',ssh_processes=1,retry=False)
    tick=time.monotonic()
    try:
        with (out/'ssh.stdout').open('xb') as stdout,(out/'ssh.stderr').open('xb') as stderr:
            r=subprocess.run(SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=240)
        result['ssh_returncode']=r.returncode
        capture=json.loads((out/'ssh.stdout').read_text()); result['capture']=capture
        for label in ('stdout','stderr'):
            with (out/('container.'+label)).open('xb') as f: f.write(decode(capture['command'],label))
        data=json.loads(decode(capture['command'],'stdout')); result['inventory']=data['inventory']
        result['utility_commands']=len(data['records'])
        for i,record in enumerate(data['records']):
            for label in ('stdout','stderr'):
                with (out/(str(i)+'-'+Path(record['args'][0]).name+record['args'][1]+'.'+label)).open('xb') as f:
                    f.write(decode(record,label))
        if r.returncode!=0 or not capture['command']['passed'] or data['status']!='PASS_UTILITY_DISCOVERY':
            raise RuntimeError('Tool discovery failed; no retry')
        result['status']='PASS_SDK_TOOL_DISCOVERY'
    except BaseException as exc: result['error']=repr(exc)
    result['transport_wall_seconds']=time.monotonic()-tick
    with (out/'result.json').open('x') as f: json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='capture'},indent=2))
    return 0 if result['status']=='PASS_SDK_TOOL_DISCOVERY' else 2

if __name__=='__main__': raise SystemExit(main())
