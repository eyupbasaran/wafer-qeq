"""Separate, help-only query of the documented Cerebras SDK ELF reader."""
import json
from pathlib import Path
import subprocess
import time
import sdk_tools_once as base

HERE=Path(__file__).resolve().parent
def replace_once(source,old,new):
    if source.count(old)!=1: raise ValueError('Exact inherited source anchor')
    return source.replace(old,new,1)

SUPPORT=replace_once(base.SUPPORT,
'''    sel=selectors.DefaultSelector(); buffers={'stdout':bytearray(),'stderr':bytearray()}
    for name,pipe in [('stdout',proc.stdout),('stderr',proc.stderr)]:
        os.set_blocking(pipe.fileno(),False); sel.register(pipe,selectors.EVENT_READ,name)
    fault=None; killed=[]
    try:
''',
'''    sel=None; buffers={'stdout':bytearray(),'stderr':bytearray()}
    fault=None; killed=[]
    try:
        sel=selectors.DefaultSelector()
        for name,pipe in [('stdout',proc.stdout),('stderr',proc.stderr)]:
            os.set_blocking(pipe.fileno(),False); sel.register(pipe,selectors.EVENT_READ,name)
''')
SUPPORT=replace_once(SUPPORT,'        if proc.poll() is None:\n', '        if proc.poll() is None and not fault:\n')
SUPPORT=replace_once(SUPPORT,'        sel.close(); proc.stdout.close(); proc.stderr.close()',
                     '        if sel is not None: sel.close()\n        proc.stdout.close(); proc.stderr.close()')
REMOTE=replace_once(base.REMOTE,base.SUPPORT,SUPPORT)
REMOTE=replace_once(REMOTE,'qeq-resident-pcg-20260914-sdk-elf-tools-v1','qeq-resident-pcg-20260914-cs-readelf-help-v1')
REMOTE=replace_once(REMOTE,"r=bounded([str(sdk/'cs_python'),'-B','-c',PROBE],90,2*1024*1024,cwd=root,env=env)",
'''helper=sdk/'cs_readelf'
need(helper.is_file() and not helper.is_symlink() and helper.stat().st_size<=8192,'Bounded documented SDK wrapper')
helper_raw=helper.read_bytes()
helper_info=dict(path=str(helper),sha256=sha(helper),bytes=len(helper_raw),text=helper_raw.decode())
r=bounded([str(helper),'--help'],30,128*1024,cwd=root,env=env)
need(sha(helper)==helper_info['sha256'],'Reader wrapper unchanged')''')
REMOTE=replace_once(REMOTE,"kind='SDK_ELF_TOOLS_HELP_ONLY',command=r,",
                     "kind='CS_READELF_HELP_ONLY',command=r,helper=helper_info,")

def main():
    compile(REMOTE,'cs-readelf-help','exec')
    out=HERE/'cs-readelf-help-v1'; out.mkdir(exist_ok=False)
    with (out/'remote-query.py').open('x',encoding='utf8') as f: f.write(REMOTE)
    with (out/'intent.json').open('x') as f:
        json.dump(dict(ssh_processes=1,cs_readelf_help_calls=1,compile_operations=0,
                       runtime_sessions=0,retry=False,shutdown=False),f,indent=2)
    tick=time.monotonic(); result=dict(status='FAIL_CS_READELF_HELP',ssh_processes=1,retry=False)
    try:
        with (out/'ssh.stdout').open('xb') as stdout,(out/'ssh.stderr').open('xb') as stderr:
            r=subprocess.run(base.SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=180)
        result['ssh_returncode']=r.returncode
        capture=json.loads((out/'ssh.stdout').read_text()); result['capture']=capture
        for label in ('stdout','stderr'):
            with (out/('cs-readelf.'+label)).open('xb') as f: f.write(base.decode(capture['command'],label))
        if r.returncode or not capture['command']['passed']: raise RuntimeError('Help query failed; no retry')
        result['status']='PASS_CS_READELF_HELP'
    except BaseException as exc: result['error']=repr(exc)
    result['transport_wall_seconds']=time.monotonic()-tick
    with (out/'result.json').open('x') as f: json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='capture'},indent=2))
    return 0 if result['status']=='PASS_CS_READELF_HELP' else 2

if __name__=='__main__': raise SystemExit(main())
