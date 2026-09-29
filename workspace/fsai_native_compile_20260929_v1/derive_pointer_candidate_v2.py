"""Preserve failed v1; prepare an UNCOMPILED two-call pointer correction."""
from datetime import datetime,timezone
import hashlib,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b)
def main():
    assert datetime.now(timezone.utc)<datetime.fromisoformat('2026-09-29T21:42:57+00:00')
    old=H/'candidate-v1';new=H/'candidate-v2';assert not new.exists()
    manifest_raw=(old/'manifest.json').read_bytes();m=json.loads(manifest_raw)
    assert json.loads((H/'compile-v1/retrieval-v1/result.json').read_bytes())['operation']['status']=='FAIL_COMPILE'
    files={}
    for rel,pin in m['sources'].items():
        b=(old/'source'/rel).read_bytes();assert ident(b)==pin,rel;files[rel]=b
    kernel=files['kernel.csl'].decode()
    changes=[('&fsai_tx, 5, .{ .activate = MP_COMPLETE }','export_fsai_tx, 5, .{ .activate = MP_COMPLETE }'),
             ('mp.recv_message(&fsai_rx,','mp.recv_message(export_fsai_rx,')]
    for a,b in changes:assert kernel.count(a)==1;kernel=kernel.replace(a,b)
    for n in ('tx','rx'):assert f'var export_fsai_{n}: [*]u32 = &fsai_{n};' in kernel
    files['kernel.csl']=kernel.encode()
    for rel,b in files.items():write(new/'source'/rel,b)
    for name in ('ABI.json','FACTOR_PAYLOAD.json'):write(new/name,(old/name).read_bytes())
    m.update(sources={n:ident(b) for n,b in sorted(files.items())},
        created_utc=datetime.now(timezone.utc).isoformat(),revision='v2-pointer-correction-UNCOMPILED',
        failed_v1_manifest_sha256=ident(manifest_raw)['sha256'],
        revision_generator_sha256=ident(Path(__file__).read_bytes())['sha256'],
        no_compiler_run=True,no_runtime_session=True,no_numerical_run=True,
        scope='Two generic MP call arguments now use existing explicitly typed export pointers; no compile claim')
    write(new/'manifest.json',(json.dumps(m,indent=2)+'\n').encode())
    record=dict(status='UNCOMPILED_POINTER_CANDIDATE_PREPARED',changed_source_files=['kernel.csl'],
        replacements=[dict(before=a,after=b) for a,b in changes],new_data_declarations=0,
        old_candidate_unchanged=True,compile_invocations=0,runtime_sessions=0,
        candidate_manifest_sha256=ident((new/'manifest.json').read_bytes())['sha256'])
    write(new/'CORRECTION.json',(json.dumps(record,indent=2)+'\n').encode())
    print(json.dumps(record))
if __name__=='__main__':main()
