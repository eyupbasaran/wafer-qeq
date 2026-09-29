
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
    sel=None; buffers={'stdout':bytearray(),'stderr':bytearray()}
    fault=None; killed=[]
    try:
        sel=selectors.DefaultSelector()
        for name,pipe in [('stdout',proc.stdout),('stderr',proc.stderr)]:
            os.set_blocking(pipe.fileno(),False); sel.register(pipe,selectors.EVENT_READ,name)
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
        if proc.poll() is None and not fault:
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
        if sel is not None: sel.close()
        proc.stdout.close(); proc.stderr.close()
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

PROBE="\nimport base64,hashlib,json,os,pathlib,selectors,signal,subprocess,time\nP=pathlib.Path\ndef need(ok,message):\n    if not ok: raise RuntimeError(message)\ndef sha(path):\n    h=hashlib.sha256()\n    with P(path).open('rb') as f:\n        for block in iter(lambda:f.read(4*1024*1024),b''): h.update(block)\n    return h.hexdigest()\ndef members(pgid):\n    live=[]\n    for p in P('/proc').glob('[0-9]*/stat'):\n        try:\n            raw=p.read_text(); fields=raw[raw.rfind(')')+2:].split()\n            if int(fields[2])==pgid and fields[0]!='Z': live.append(int(p.parent.name))\n        except (FileNotFoundError,ProcessLookupError): pass\n    return live\ndef bounded(args,seconds,cap,**kwargs):\n    tick=time.monotonic(); deadline=tick+seconds\n    proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,\n                          start_new_session=True,**kwargs)\n    sel=None; buffers={'stdout':bytearray(),'stderr':bytearray()}\n    fault=None; killed=[]\n    try:\n        sel=selectors.DefaultSelector()\n        for name,pipe in [('stdout',proc.stdout),('stderr',proc.stderr)]:\n            os.set_blocking(pipe.fileno(),False); sel.register(pipe,selectors.EVENT_READ,name)\n        while sel.get_map():\n            if time.monotonic()>=deadline:\n                fault='deadline'; break\n            for key,_ in sel.select(min(0.1,max(0,deadline-time.monotonic()))):\n                chunk=os.read(key.fileobj.fileno(),min(16384,cap+1))\n                if not chunk: sel.unregister(key.fileobj); continue\n                remaining=cap-sum(len(b) for b in buffers.values())\n                buffers[key.data].extend(chunk[:remaining])\n                if len(chunk)>remaining: fault='output_limit'; break\n            if fault: break\n        if proc.poll() is None and not fault:\n            try: proc.wait(timeout=max(0.01,deadline-time.monotonic()))\n            except subprocess.TimeoutExpired: fault=fault or 'deadline'\n    except BaseException as exc: fault=repr(exc)\n    finally:\n        if proc.poll() is None or members(proc.pid):\n            for sig in (signal.SIGTERM,signal.SIGKILL):\n                try: os.killpg(proc.pid,sig); killed.append(int(sig))\n                except ProcessLookupError: pass\n                until=time.monotonic()+2\n                while time.monotonic()<until:\n                    proc.poll()\n                    if not members(proc.pid): break\n                    time.sleep(0.05)\n                if not members(proc.pid): break\n        try: proc.wait(timeout=1)\n        except subprocess.TimeoutExpired: fault=fault or 'reap_timeout'\n        if sel is not None: sel.close()\n        proc.stdout.close(); proc.stderr.close()\n    live=members(proc.pid)\n    out=dict(args=args,returncode=proc.returncode,fault=fault,signals=killed,\n             known_terminated=proc.returncode is not None and not live,\n             live_group=live,wall_seconds=time.monotonic()-tick)\n    for name,buf in buffers.items():\n        out[name+'_base64']=base64.b64encode(buf).decode()\n        out[name+'_sha256']=hashlib.sha256(buf).hexdigest()\n        out[name+'_bytes']=len(buf)\n    out['passed']=out['returncode']==0 and out['known_terminated'] and not fault and not killed\n    return out\n\nimport resource\nresource.setrlimit(resource.RLIMIT_CORE,(0,0))\nresource.setrlimit(resource.RLIMIT_FSIZE,(4*1024*1024,4*1024*1024))\nobj=P('/home/ubuntu/qeq-resident-pcg-outline-reduce-20260914-compile-v1/objects/pilot/bdadb15733c04af1ab5a41c526d5018ab9f28be6a5b35d1cb61423f07234acc9.o')\nneed(sha(obj)=='bdadb15733c04af1ab5a41c526d5018ab9f28be6a5b35d1cb61423f07234acc9','Exact input object')\ntool=P('/cb/toolchains/llvm/cerebras/202602052146-6014-df837627/bin/elf2jsondebug')\nneed(tool.is_file() and not tool.is_symlink() and sha(tool)=='9d29fe4fcfc7761ed7f0a56d7ed75374f3f4e0cfe7bbc597f4625d8ecadf10ac','Pinned target JSON decoder')\nout=P.cwd()/'owner519.debug.json'\nneed(not out.exists() and not out.is_symlink(),'New metadata output')\nr=bounded([str(tool),'-o='+str(out),str(obj)],20,256*1024)\nresult=dict(status='FAIL_TARGET_DEBUG_DECODE',command=r,object=str(obj),object_sha256=sha(obj),\n            tool_sha256=sha(tool),compile_operations=0,runtime_sessions=0,source_bytes_attributed=False)\nif out.exists():\n    need(not out.is_symlink() and out.is_file() and out.stat().st_size<=4*1024*1024,'Bounded JSON output')\n    raw=out.read_bytes()\n    result.update(output_bytes=len(raw),output_sha256=hashlib.sha256(raw).hexdigest(),output_base64=base64.b64encode(raw).decode())\n    try:\n        data=json.loads(raw)\n        result['json_type']=type(data).__name__\n        if isinstance(data,dict): result['json_keys']=list(data)\n        if r['passed']: result['status']='PASS_TARGET_DEBUG_JSON_CAPTURE'\n    except Exception as exc: result['parse_error']=repr(exc)\nneed(sha(obj)=='bdadb15733c04af1ab5a41c526d5018ab9f28be6a5b35d1cb61423f07234acc9','Input object unchanged')\nprint(json.dumps(result))\nraise SystemExit(0 if result['status']=='PASS_TARGET_DEBUG_JSON_CAPTURE' else 2)\n"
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
root=P('/home/ubuntu/qeq-resident-pcg-20260914-target-debug-json-v1')
need(not root.exists() and not root.is_symlink(),'Fresh diagnostic namespace')
root.mkdir(mode=0o700); (root/'tmp').mkdir(mode=0o700)
env=dict(os.environ,TMPDIR=str(root/'tmp'),APPTAINER_BINDPATH=f'{root}:{root},{old}:{old}:ro',
         SINGULARITY_BINDPATH=f'{root}:{root},{old}:{old}:ro',PYTHONDONTWRITEBYTECODE='1')
r=bounded([str(sdk/'cs_python'),'-B','-c',PROBE],60,8*1024*1024,cwd=root,env=env)
verify_preserved(); after=guard_state(); census()
need(before==after,'Guard unchanged')
print(json.dumps(dict(kind='TARGET_DEBUG_JSON_ONLY',command=r,
      namespace=str(root),preserved_files_checked=selected,guard_unchanged=True,
      compile_operations=0,runtime_sessions=0,object_inputs=1)))
raise SystemExit(0 if r['passed'] else 2)
