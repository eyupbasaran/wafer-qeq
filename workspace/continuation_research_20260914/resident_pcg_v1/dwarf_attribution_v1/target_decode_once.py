"""Offline elf2jsondebug on one preserved object; no compilation or execution."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import time
import sdk_tools_once as base
from cs_readelf_help_once import SUPPORT,replace_once

HERE=Path(__file__).resolve().parent
PROBE=SUPPORT+r'''
import resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_FSIZE,(4*1024*1024,4*1024*1024))
obj=P('/home/ubuntu/qeq-resident-pcg-outline-reduce-20260914-compile-v1/objects/pilot/bdadb15733c04af1ab5a41c526d5018ab9f28be6a5b35d1cb61423f07234acc9.o')
need(sha(obj)=='bdadb15733c04af1ab5a41c526d5018ab9f28be6a5b35d1cb61423f07234acc9','Exact input object')
tool=P('/cb/toolchains/llvm/cerebras/202602052146-6014-df837627/bin/elf2jsondebug')
need(tool.is_file() and not tool.is_symlink() and sha(tool)=='9d29fe4fcfc7761ed7f0a56d7ed75374f3f4e0cfe7bbc597f4625d8ecadf10ac','Pinned target JSON decoder')
out=P.cwd()/'owner519.debug.json'
need(not out.exists() and not out.is_symlink(),'New metadata output')
r=bounded([str(tool),'-o='+str(out),str(obj)],20,256*1024)
result=dict(status='FAIL_TARGET_DEBUG_DECODE',command=r,object=str(obj),object_sha256=sha(obj),
            tool_sha256=sha(tool),compile_operations=0,runtime_sessions=0,source_bytes_attributed=False)
if out.exists():
    need(not out.is_symlink() and out.is_file() and out.stat().st_size<=4*1024*1024,'Bounded JSON output')
    raw=out.read_bytes()
    result.update(output_bytes=len(raw),output_sha256=hashlib.sha256(raw).hexdigest(),output_base64=base64.b64encode(raw).decode())
    try:
        data=json.loads(raw)
        result['json_type']=type(data).__name__
        if isinstance(data,dict): result['json_keys']=list(data)
        if r['passed']: result['status']='PASS_TARGET_DEBUG_JSON_CAPTURE'
    except Exception as exc: result['parse_error']=repr(exc)
need(sha(obj)=='bdadb15733c04af1ab5a41c526d5018ab9f28be6a5b35d1cb61423f07234acc9','Input object unchanged')
print(json.dumps(result))
raise SystemExit(0 if result['status']=='PASS_TARGET_DEBUG_JSON_CAPTURE' else 2)
'''
REMOTE=replace_once(base.REMOTE,base.SUPPORT,SUPPORT)
REMOTE=replace_once(REMOTE,'\nPROBE='+repr(base.PROBE),'\nPROBE='+repr(PROBE))
REMOTE=replace_once(REMOTE,'qeq-resident-pcg-20260914-sdk-elf-tools-v1','qeq-resident-pcg-20260914-target-debug-json-v1')
REMOTE=REMOTE.replace("f'{root}:{root}'","f'{root}:{root},{old}:{old}:ro'")
REMOTE=replace_once(REMOTE,'PROBE],90,2*1024*1024','PROBE],60,8*1024*1024')
REMOTE=replace_once(REMOTE,"kind='SDK_ELF_TOOLS_HELP_ONLY'","kind='TARGET_DEBUG_JSON_ONLY'")
REMOTE=replace_once(REMOTE,'runtime_sessions=0,object_inputs=0)))','runtime_sessions=0,object_inputs=1)))')

def main():
    for name,source in [('probe',PROBE),('remote',REMOTE)]: compile(source,name,'exec')
    out=HERE/'target-debug-json-v1'; out.mkdir(exist_ok=False)
    with (out/'remote-query.py').open('x',encoding='utf8') as f: f.write(REMOTE)
    with (out/'intent.json').open('x') as f:
        json.dump(dict(ssh_processes=1,container_helpers=1,target_decoder_invocations=1,compile_operations=0,
                       runtime_sessions=0,retry=False,shutdown=False,preserved_bind='read-only',max_output_file_bytes=4194304),f,indent=2)
    tick=time.monotonic(); result=dict(status='FAIL_TARGET_DEBUG_CAPTURE',ssh_processes=1,retry=False)
    try:
        with (out/'ssh.stdout').open('xb') as stdout,(out/'ssh.stderr').open('xb') as stderr:
            r=subprocess.run(base.SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=210)
        result['ssh_returncode']=r.returncode
        capture=json.loads((out/'ssh.stdout').read_text()); result['capture']=capture
        for label in ('stdout','stderr'):
            with (out/('container.'+label)).open('xb') as f: f.write(base.decode(capture['command'],label))
        data=json.loads(base.decode(capture['command'],'stdout'))
        for label in ('stdout','stderr'):
            with (out/('elf2jsondebug.'+label)).open('xb') as f: f.write(base.decode(data['command'],label))
        if 'output_base64' in data:
            raw=base64.b64decode(data.pop('output_base64'),validate=True)
            if hashlib.sha256(raw).hexdigest()!=data['output_sha256']: raise RuntimeError('Output hash mismatch')
            with (out/'owner519.debug.json').open('xb') as f: f.write(raw)
        with (out/'decode-result.json').open('x') as f: json.dump(data,f,indent=2)
        result['decode_status']=data['status']
        result['output_bytes']=data.get('output_bytes'); result['json_keys']=data.get('json_keys')
        if r.returncode or not capture['command']['passed'] or data['status']!='PASS_TARGET_DEBUG_JSON_CAPTURE':
            raise RuntimeError('Target decoder failed; no retry')
        result['status']='PASS_TARGET_DEBUG_CAPTURE'
    except BaseException as exc: result['error']=repr(exc)
    result['transport_wall_seconds']=time.monotonic()-tick
    with (out/'result.json').open('x') as f: json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='capture'},indent=2))
    return 0 if result['status']=='PASS_TARGET_DEBUG_CAPTURE' else 2

if __name__=='__main__': raise SystemExit(main())
