"""Local-only terminal custody/source audit. Never contacts VM or runs compiler."""
from datetime import datetime,timezone
import hashlib,json,subprocess,sys
from pathlib import Path,PurePosixPath
H=Path(__file__).resolve().parent;R=H.parent;OUT=H/'terminal-audit-v1'
def ident(p):
    b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2);f.write('\n')
def main():
    OUT.mkdir();t=H/'compile-v1/retrieval-v1/retrieved'
    receipt=json.loads((t/'retrieval-manifest.json').read_bytes())
    assert ident(t/'retrieval-manifest.json')['sha256']=='aeaae540cd148612e3bb6bb1a14340c5389bd366c726c131fb8cceedccab98c5'
    names={p.relative_to(t).as_posix() for p in t.rglob('*') if p.is_file()}
    assert names==set(receipt['files'])|{'retrieval-manifest.json'}
    for rel,pin in receipt['files'].items():
        p=PurePosixPath(rel);assert not p.is_absolute() and '..' not in p.parts
        assert ident(t/rel)==pin,rel
    operation=json.loads((t/'operation.json').read_bytes());status=json.loads((t/'logs/compile.status.json').read_bytes())
    assert operation['status']=='FAIL_COMPILE' and operation['compile_invocations']==1 and operation['runtime_sessions_requested']==0
    assert status['returncode']==1 and status['known_terminated'] and not status['timeout'] and not status['descendants_after_leader_exit']
    assert status['termination'] is None and status['monitor_error'] is None
    assert not list(t.rglob('*.elf'))
    assert not any('simfab_traces' in str(p) for p in t.rglob('*'))
    ack=json.loads((H/'compile-v1/acknowledgement-v1/result.json').read_bytes())
    assert ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==ident(t/'retrieval-manifest.json')['sha256']
    closure=json.loads((H/'closure-v1/summary.json').read_bytes())
    assert closure['status']=='PASS_PINNED_IDLE_UNARMED_VM' and closure['received_jobs']==126
    design=R/'fsai_native_transport_design_20260929_v1'
    assert ident(design/'SHA256_MANIFEST.json')['sha256']=='55361acedbea20e734b6eb3ae28d297b3785ce78de135ba6c55af2c26a16552a'
    old=json.loads((design/'SHA256_MANIFEST.json').read_bytes())
    for rel,pin in old['files'].items():assert ident(design/rel)==pin,rel
    e2=R/'fsai_cho_feasibility_20260929_v1/FREEZE.json'
    assert ident(e2)['sha256']=='0baa24a2ea8dbc7716a62c53fe2aa1a11732c683188598ff7c161a595eb8f9ce'
    frozen=json.loads(e2.read_bytes())
    for rel,pin in frozen['files'].items():assert ident(R/rel)['sha256']==pin,rel
    tests=[]
    for script in ('test_source.py','test_pointer_candidate_v2.py'):
        with (OUT/(script+'.stdout')).open('xb') as out,(OUT/(script+'.stderr')).open('xb') as err:
            p=subprocess.run([sys.executable,'-B',str(H/script)],stdout=out,stderr=err,timeout=30)
        assert p.returncode==0
        tests.append(dict(script=script,returncode=0,script_sha256=ident(H/script)['sha256']))
    v1=json.loads((H/'candidate-v1/manifest.json').read_bytes());v2=json.loads((H/'candidate-v2/manifest.json').read_bytes())
    for v,m in (('v1',v1),('v2',v2)):
        for rel,pin in m['sources'].items():assert ident(H/('candidate-'+v)/'source'/rel)==pin
    result=dict(status='PASS_LOCAL_TERMINAL_CUSTODY_AUDIT_OF_FAILED_COMPILE',created_utc=datetime.now(timezone.utc).isoformat(),
        scientific_gate='FAIL_COMPILE',compile_invocations=1,runtime_sessions=0,compiler_exit_code=1,
        orchestration_seconds=status['wall_seconds'],receipt_files=len(receipt['files']),
        receipt_sha256=ident(t/'retrieval-manifest.json')['sha256'],retrieval_complete=True,receipt_acknowledged=True,
        ELF_images=0,static_memory_gate='NOT_REACHED',native_correctness_gate='NOT_RUN',native_speedup=False,
        original_E3a_files_checked=len(old['files']),original_E2_freeze_entries_checked=len(frozen['files']),
        historical_evidence_unchanged=True,tests=tests,source_test_counts=dict(v1=6,v2=8),
        corrected_v2_compiled=False,corrected_v2_manifest_sha256=ident(H/'candidate-v2/manifest.json')['sha256'],
        final_VM_observation=closure,
        limitations=['Same-author local audit, not external independent validation.',
          'Static tests did not catch the v1 CSL generic pointer incompatibility; no CSL type checker ran locally.',
          'The v2 two-call correction is source-reviewed only; later compiler failures remain possible.',
          'No ELF, stack/SDK resource fit, device placement, transport liveness, numerical action or performance proof.'])
    save(OUT/'result.json',result);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
