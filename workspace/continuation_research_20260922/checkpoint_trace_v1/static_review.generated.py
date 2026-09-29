"""Receipt-bound selected-probe ELF audit, using the existing static checker."""
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
INSPECTOR=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_full_v2/inspect_elf.py')
INSPECTOR_SHA='355707309246a6e72a1dff2208f4d510b4496e445da3450a5069f693a48bb0aa'

def need(ok,label):
    if not ok:raise ValueError(label)
def ident(path):
    need(path.is_file() and not path.is_symlink(),'Regular retained file')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def main():
    out=HERE/'static-audit-v1.json'
    need(not out.exists(),'No-clobber static audit')
    retained=HERE/'compile-v1/retrieved'
    custody=json.loads((HERE/'compile-v1/retrieval.json').read_text())
    need(custody['status']=='PASS_COMPLETE_RETRIEVAL','Completed result retrieval')
    receipt=retained/'retrieval-manifest.json'
    need(ident(receipt)['sha256']==custody['receipt_sha256'],'Receipt binding')
    r=json.loads(receipt.read_text())
    files={p.relative_to(retained).as_posix():p for p in retained.rglob('*') if p.is_file()}
    need(set(files)==set(r['files'])|{'retrieval-manifest.json'},'Closed retained inventory')
    for name,pin in r['files'].items():need(ident(files[name])==pin,'Retained bytes: '+name)
    need(custody['operation']['known_terminated'] and custody['operation']['runtime_sessions']==0,
         'Terminated compiler-only operation')
    candidate=HERE/'candidate-selected-v1'
    need(ident(candidate/'manifest.json')['sha256']==r['candidate_manifest_sha256'],'Exact compiled candidate')
    raw=INSPECTOR.read_bytes();need(hashlib.sha256(raw).hexdigest()==INSPECTOR_SHA,'Pinned static inspector')
    old=b'scasia-resident-solver-source-v1';new=b'qeq-checkpoint-progress-trace-source-v1'
    need(raw.count(old)==1,'Only the admitted source-schema name changes')
    scope={'__name__':'probe_existing_elf_inspector','__file__':str(INSPECTOR)}
    exec(compile(raw.replace(old,new),str(INSPECTOR),'exec'),scope)
    try:
        result=scope['inspect'](candidate,retained/'build')
        result['status']=result['status'].replace('SOLVER_STATIC_MEMORY_ONLY','CHECKPOINT_TRACE_STATIC_MEMORY_ONLY')
    except Exception as exc:
        result=dict(status='FAIL_CHECKPOINT_TRACE_STATIC_AUDIT',error=repr(exc))
    result.update(receipt_sha256=custody['receipt_sha256'],compiled_file_custody_rechecked=True,
                  original_inspector_sha256=INSPECTOR_SHA,adapter=ident(Path(__file__)),
                  native_execution=False,full_solver_qualified=False)
    with out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    keys=('status','error','max_static_end','minimum_headroom','all_required_reserve_pass')
    print(json.dumps({k:result[k] for k in keys if k in result},indent=2))
    return 0 if result['status'].startswith('PASS_') else 2

if __name__=='__main__':raise SystemExit(main())
