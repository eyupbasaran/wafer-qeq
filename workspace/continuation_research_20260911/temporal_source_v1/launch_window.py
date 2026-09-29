"""Prepare, freeze, and launch one bounded SSH source-window operation."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import shlex
import shutil
import subprocess
import tarfile
import threading
import time
import zlib

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/'research_question_20260909/workload_pilot/acquisition_candidates/water3000-c4fe7a5b'
HOST='ubuntu@13.48.56.68'
KEY=Path('C:/Users/eyupa/Desktop/crbrs.pem')
MiB=1024**2
WIRE_CAP=1600*MiB
TOTAL_CAP=1300*MiB
STDERR_CAP=4*MiB
REMOTE_LIMIT=2100
TRANSPORT_LIMIT=2400

def need(ok,message):
    if not ok:raise ValueError(message)

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def save(path,value):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:
        json.dump(value,f,indent=2,allow_nan=False);f.write('\n')

def load_remote():
    # Remote module imports POSIX resource, unavailable on Windows; only pure
    # input derivation/constants are imported through an AST-limited namespace.
    import ast
    source=(HERE/'remote_window.py').read_text()
    tree=ast.parse(source)
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('need','derive')]
    ns={};exec(compile(ast.Module(body=nodes,type_ignores=[]),'<input-derivation>','exec'),ns)
    expected=next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='EXPECTED' for t in n.targets))
    return ns['derive'],ast.literal_eval(expected)

def make_payload():
    derive,expected=load_remote()
    files={name:(SOURCE/name).read_bytes() for name in expected}
    for name,data in files.items():need(hashlib.sha256(data).hexdigest()==expected[name],'Original pin '+name)
    files['stock.in']=derive(files['in.water.qeq'])
    files['exporter.in']=derive(files['in.water.qeq'],True)
    for name in ('fix_qeq_reaxff_export.cpp','fix_qeq_reaxff_export.h'):files[name]=(HERE/'overlay'/name).read_bytes()
    files['PLAN.md']=(HERE/'PLAN.md').read_bytes()
    return dict(files={name:dict(base64=base64.b64encode(data).decode(),size=len(data),sha256=hashlib.sha256(data).hexdigest()) for name,data in files.items()},
        protocol=dict(frames=list(range(997,1017)),dump_steps=[0,*range(997,1017)],steps=1016,
            seed=4928459,dt_fs=.5,source_qeq_tolerance=1e-6,source_qeq_maxiter=400,
            purpose='Genuine consecutive-frame source qualification only; no candidate sequence or references',
            initialized_at_timestep=0,continuous_run=True,old_results_modified=False,
            plan_sha256=hashlib.sha256(files['PLAN.md']).hexdigest()))

def seal():
    payload=make_payload();directory=HERE/'prepared';directory.mkdir()
    for name,meta in payload['files'].items():
        with (directory/name).open('xb') as f:f.write(base64.b64decode(meta['base64']))
    save(directory/'payload.json',payload)
    source={name:sha(HERE/name) for name in ('remote_window.py','launch_window.py','PLAN.md','overlay/fix_qeq_reaxff_export.cpp','overlay/fix_qeq_reaxff_export.h')}
    source['prepared/payload.json']=sha(directory/'payload.json')
    save(directory/'seal.json',source)
    return source

def verify():
    source=json.loads((HERE/'prepared/seal.json').read_text())
    need(all(sha(HERE/name)==wanted for name,wanted in source.items()),'Frozen launch sources changed')
    raw=(HERE/'prepared/payload.json').read_bytes()
    need(json.loads(raw)==make_payload(),'Frozen payload differs')
    return raw,source

def ssh_command():
    compressed=base64.b64encode(zlib.compress((HERE/'remote_window.py').read_bytes(),9)).decode()
    code='import base64,zlib;exec(compile(zlib.decompress(base64.b64decode('+repr(compressed)+')),\"remote_window.py\",\"exec\"))'
    return ['ssh','-i',str(KEY),'-o','BatchMode=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15',
        '-o','StrictHostKeyChecking=yes','-o','ServerAliveInterval=30','-o','ServerAliveCountMax=3',HOST,'python3 -B -c '+shlex.quote(code)]

def capture(command,wire,directory):
    result=dict(ssh_processes=0,known_terminated=False,returncode=None,failure=None,
        remote_termination_not_inferred_from_transport_failure=True)
    fail=threading.Event();errors=[];threads=[];handles=[];child=None;start=time.monotonic()
    def reader(src,dst,cap):
        total=0
        try:
            while True:
                chunk=src.read(65536)
                if not chunk:break
                need(total+len(chunk)<=cap,'Transport stream cap')
                dst.write(chunk);dst.flush();total+=len(chunk)
        except BaseException as exc:errors.append(repr(exc));fail.set()
    def writer():
        try:child.stdin.write(wire);child.stdin.close()
        except BaseException as exc:errors.append(repr(exc));fail.set()
    try:
        handles=[(directory/'stdout.tar.gz').open('xb'),(directory/'stderr.txt').open('xb')]
        child=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        result['ssh_processes']=1
        threads=[threading.Thread(target=reader,args=(child.stdout,handles[0],WIRE_CAP),daemon=True),
                 threading.Thread(target=reader,args=(child.stderr,handles[1],STDERR_CAP),daemon=True),
                 threading.Thread(target=writer,daemon=True)]
        for t in threads:t.start()
        while child.poll() is None:
            need(not fail.is_set(),'Stream failure')
            need(time.monotonic()-start<TRANSPORT_LIMIT-10,'Transport deadline; no retry')
            try:child.wait(timeout=.25)
            except subprocess.TimeoutExpired:pass
        result['returncode']=child.returncode;result['known_terminated']=True
    except BaseException as exc:result['failure']=repr(exc)
    finally:
        if child is not None:
            if child.poll() is None:
                try:child.kill();child.wait(timeout=5)
                except BaseException as exc:errors.append('Bounded SSH termination: '+repr(exc))
            result['known_terminated']=child.poll() is not None;result['returncode']=child.poll()
        for t in threads:t.join(timeout=1)
        if any(t.is_alive() for t in threads):errors.append('Stream worker remains; capture incomplete')
        else:
            for f in handles:f.close()
        result.update(stream_errors=errors,wall_seconds=time.monotonic()-start)
    return result

def unpack(archive,dest):
    dest.mkdir();seen={};total=0
    with tarfile.open(archive,'r:gz') as tar:
        for item in tar:
            p=PurePosixPath(item.name)
            need(item.isfile() and not p.is_absolute() and '..' not in p.parts and '\\' not in item.name and ':' not in item.name,'Safe regular evidence member')
            need(item.name not in seen and len(seen)<150 and 0<=item.size<=96*MiB,'Evidence member limits')
            total+=item.size;need(total<=TOTAL_CAP,'Uncompressed evidence cap')
            target=dest.joinpath(*p.parts);target.parent.mkdir(exist_ok=True,parents=True)
            with tar.extractfile(item) as source,target.open('xb') as output:shutil.copyfileobj(source,output)
            seen[item.name]=dict(size=item.size,sha256=sha(target))
    manifest=json.loads((dest/'manifest.json').read_text())
    need(set(seen)==set(manifest)|{'manifest.json'},'Exact returned manifest closure')
    need(all(seen[name]==value for name,value in manifest.items()),'Returned evidence hashes')
    return dict(files=len(seen),bytes=total,manifest_sha256=sha(dest/'manifest.json'))

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','launch'));a=p.parse_args()
    if a.mode=='prepare':print(json.dumps(seal(),indent=2));return 0
    wire,frozen=verify();need(KEY.is_file(),'SSH key exists')
    need(shutil.disk_usage(HERE).free>=WIRE_CAP+TOTAL_CAP+512*MiB,'Local retrieval headroom')
    directory=HERE/'launch-v1';directory.mkdir()
    save(directory/'intent.json',dict(host=HOST,utc=datetime.now(timezone.utc).isoformat(),frozen=frozen,
        one_execution_connection=True,retry=False,transport_limit=TRANSPORT_LIMIT))
    result=capture(ssh_command(),wire,directory)
    try:
        need(result['known_terminated'] and not result['stream_errors'],'Complete capture')
        result['retrieved']=unpack(directory/'stdout.tar.gz',HERE/'retrieved')
        remote=json.loads((HERE/'retrieved/result.json').read_text())
        result['remote_status']=remote['status']
    except BaseException as exc:result['retrieval_failure']=repr(exc)
    result['passed']=bool(result['returncode']==0 and not result['failure'] and not result.get('retrieval_failure') and result.get('remote_status')=='PASS_SOURCE_EXECUTION_AND_MATCHED_STATES')
    save(directory/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['passed'] else 2

if __name__=='__main__':raise SystemExit(main())
