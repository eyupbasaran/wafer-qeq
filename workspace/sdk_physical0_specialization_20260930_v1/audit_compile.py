"""Local terminal source/custody audit. Does not launch, collect or ACK a job."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import compile_once
import derive

H=Path(__file__).resolve().parent


def need(ok, message):
    if not ok:raise ValueError(message)


def read(p):return json.loads(p.read_bytes())
def ident(p):return derive.ident(p.read_bytes())
def save(p,value):
    with p.open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def main():
    out=H/'terminal-audit-v1'
    out.mkdir()
    start=time.monotonic()
    result=dict(status='FAIL_LOCAL_AUDIT',compiler_invocations=None,runtime_sessions=0,
                numerical_acceptance_claimed=False,speedup_claimed=False,publication_claimed=False)
    try:
        adapter=compile_once.derive();control=adapter.load_control()
        preparation=control.prepared(adapter.OUT)
        target=adapter.OUT/'retrieval-v1/retrieved'
        collected=read(adapter.OUT/'retrieval-v1/result.json')
        receipt=read(target/'retrieval-manifest.json')
        need(collected['status']=='PASS_COMPLETE_RETRIEVAL','Complete collection')
        need(ident(target/'retrieval-manifest.json')['sha256']==collected['receipt_sha256'],'Exact receipt')
        actual={p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()}
        need(actual==set(receipt['files'])|{'retrieval-manifest.json'},'Closed returned inventory')
        for name,pin in receipt['files'].items():
            control.safe(name);p=target/name
            need(not p.is_symlink() and ident(p)==pin,'Every received byte '+name)
        manifest=preparation['manifest']
        need(read(target/'package-manifest.json')==manifest,'Exact original package')
        for name,pin in manifest['files'].items():
            need(ident(target/name)==pin,'Every original input '+name)
        candidate=read(target/'candidate-manifest.json')
        need(ident(target/'candidate-manifest.json')['sha256']==compile_once.CANDIDATE_SHA,'Frozen candidate')
        for name,pin in candidate['sources'].items():
            need(ident(target/'source'/name)==pin==ident(H/'candidate-v1/source'/name),'Source provenance '+name)
        operation=read(target/'operation.json');process=read(target/'logs/compile.status.json')
        need(operation==collected['operation'],'Exact operation result')
        need(operation['compile_invocations']==1 and operation['runtime_sessions_requested']==0,'One compile only')
        need(process['known_terminated'] is True,'Compiler known terminated')
        need(not operation['automatic_retry'] and not operation['solver_accepted'] and not operation['performance_claimed'],
             'No promoted scientific claims')
        owner=read(target/'.transport/bootstrap-owner.json')
        supervisor=read(target/'.transport/supervisor-owner.json')
        launch=read(adapter.OUT/'launch-v1/result.json')
        need(owner['pid']==owner['pgid']==owner['sid']==launch['pid'],'Exact detached bootstrap identity')
        need(supervisor['pid']==supervisor['pgid']==supervisor['sid']!=owner['pid'],'Separate owned supervisor')
        need(owner['start_ticks']>0 and supervisor['start_ticks']>0,'Preserved start ticks')
        ack=read(adapter.OUT/'acknowledgement-v1/result.json')
        need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==collected['receipt_sha256'],
             'Exact once receipt ACK')
        need(not ack['shutdown_requested'] and ack['all_jobs_received'],'Guard closed and unarmed')
        closure=read(H/'closure-v1/summary.json')
        need(closure['status']=='PASS_PINNED_IDLE_UNARMED_VM' and not closure['scientific_processes'], 'Terminal idle census')
        tests=[]
        for script in ('test_source.py','test_compile_adapter.py'):
            now=time.monotonic()
            run=subprocess.run([sys.executable,'-B',str(H/script)],capture_output=True,timeout=30)
            for suffix,raw in (('stdout',run.stdout),('stderr',run.stderr)):
                with (out/(script+'.'+suffix)).open('xb') as f:f.write(raw)
            tests.append(dict(script=script,identity=ident(H/script),returncode=run.returncode,seconds=time.monotonic()-now))
            need(run.returncode==0,'Local test recheck '+script)
        images=[n for n in actual if n.endswith('.elf')]
        errors=(target/'logs/compile.stderr').read_text()
        if operation['status']=='FAIL_COMPILE':
            need(process['returncode']!=0 and receipt['returncode']==2,'Documented terminal compile failure')
            # Any partial images remain evidence, never a complete-image fit.
            # A compiler failure need not imply that it wrote zero image files.
            classification='LINK_MEMORY_FAILURE' if 'ran out of PE memory' in errors else 'OTHER_COMPILE_FAILURE'
        else:
            need(operation['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY','Known positive resource-only status')
            need(process['returncode']==0 and receipt['returncode']==0 and images,'Successful compile evidence')
            classification='COMPILED_REQUIRES_SEPARATE_ALL_IMAGE_AND_NUMERICAL_REVIEW'
        result.update(status='PASS_CLOSED_COMPILE_ONLY_EVIDENCE',classification=classification,
            compiler_invocations=1,operation=operation,process=process,receipt_sha256=collected['receipt_sha256'],
            receipt_file_count=len(receipt['files']),source_file_count=len(candidate['sources']),
            candidate_manifest_sha256=compile_once.CANDIDATE_SHA,elf_file_count=len(images),
            compiler_diagnostics_sha256=ident(target/'logs/compile.stderr')['sha256'],
            bootstrap=owner,supervisor=supervisor,ack=ack,closure=closure,tests=tests,
            limitations=['Source semantics argument only; no machine equivalence proof',
                         'No simulator, endpoint or performance qualification',
                         'Root author review, not an independent external review',
                         'Temporary compiler files excluded from retrieval per pinned receipt'])
    except BaseException as exc:
        result['error']=repr(exc)
        raise
    finally:
        result['elapsed_seconds']=time.monotonic()-start
        result['observed_utc']=datetime.now(timezone.utc).isoformat()
        result['auditor']=ident(Path(__file__).resolve())
        save(out/'result.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
