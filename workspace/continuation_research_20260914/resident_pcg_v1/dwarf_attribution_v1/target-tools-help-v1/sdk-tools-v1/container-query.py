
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

root=P('/cb/toolchains/llvm/cerebras/202602052146-6014-df837627/bin')
inventory=[]; records=[]
for name in ('elf2jsondebug','elf2lst'):
    p=root/name; item=dict(path=str(p),exists=p.exists(),symlink=p.is_symlink())
    if p.exists():
        resolved=p.resolve(strict=True)
        need(resolved.parent==root,'Utility resolves within pinned toolchain bin')
        need(resolved.is_file() and os.access(resolved,os.X_OK),'Executable utility')
        item.update(resolved=str(resolved),bytes=resolved.stat().st_size,sha256=sha(resolved))
        for option in ('--help',):
            r=bounded([str(p),option],8,128*1024,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
            records.append(r)
            if not r['passed']:
                print(json.dumps(dict(status='FAIL_UTILITY_HELP',inventory=inventory+[item],records=records)))
                raise SystemExit(2)
    inventory.append(item)
print(json.dumps(dict(status='PASS_UTILITY_DISCOVERY',inventory=inventory,records=records,
                     object_inputs=0,compile_operations=0,runtime_sessions=0)))
