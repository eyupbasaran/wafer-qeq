"""Bind completed full-grid compile evidence, then prepare one runtime locally."""
import json
from pathlib import Path
import runtime_builder as b


def main():
    compile_root=b.BASE/'full-compile-v2'
    names=['pipeline-result.json','static-audit-v1.json','compile-v1/retrieval.json',
           'compile-v1/guard_ack.json','compile-v1/retrieved/retrieval-manifest.json']
    raw={n:(compile_root/n).read_bytes() for n in names}
    records={n:json.loads(v) for n,v in raw.items()}
    pipeline=records['pipeline-result.json']
    b.need(pipeline['status']=='PASS_FULL_CHECKPOINT_PROBE_STATIC_MEMORY_ONLY'
           and pipeline['results_acknowledged'] is True, 'Completed full compile/static/custody gate')
    custody=records['compile-v1/retrieval.json']
    receipt=records['compile-v1/retrieved/retrieval-manifest.json']
    receipt_sha=b.ident(raw['compile-v1/retrieved/retrieval-manifest.json'])['sha256']
    b.need(custody['status']=='PASS_COMPLETE_RETRIEVAL' and custody['receipt_sha256']==receipt_sha,
           'Complete exact compile retrieval')
    b.need(receipt['job']==b.PRIOR_JOB and receipt['namespace']==b.PRIOR_NAMESPACE
           and receipt['candidate_manifest_sha256']==b.CANDIDATE_SHA, 'Expected full compile job')
    audit=records['static-audit-v1.json']
    b.need(audit['status']==pipeline['status'] and audit['all_required_reserve_pass'] is True
           and audit['compiled_file_custody_rechecked'] is True and audit['compile_receipt_sha256']==receipt_sha
           and audit['candidate_manifest']['sha256']==b.CANDIDATE_SHA
           and audit['producer']['sha256']==b.INSPECTOR_SHA, 'Pinned static gate')
    ack=records['compile-v1/guard_ack.json']
    b.need(ack['returncode']==0 and json.loads(ack['stdout'])['status']=='PASS_RESULTS_RECEIVED_SHUTDOWN_DISARMED',
           'Compile receipt acknowledged')
    b.need(b.ident((b.BASE/'probe_driver.py').read_bytes())['sha256']==b.DRIVER_SHA, 'Reviewed driver identity')
    tests=json.loads((b.BASE/'runtime-control-tests-v2/result.json').read_text())
    b.need(tests['passed'] is True, 'Offline runtime controls passed')
    b.need(json.loads((b.BASE/'driver-tests-v1/result.json').read_text())['passed'] is True,
           'Five-read driver tests passed')
    provenance=dict(compile_files={n:b.ident(v) for n,v in raw.items()},
        compile_receipt_sha256=receipt_sha, runtime_seconds=7200, H_applications_max=3,
        native_execution=False, complete_solver=False)
    files=b.prepare(receipt_sha,b.ident(raw['static-audit-v1.json'])['sha256'],provenance)
    print(json.dumps(dict(status='PASS_LOCAL_PREPARATION_ONLY',files=list(files),
                         compile_receipt_sha256=receipt_sha,network_connections=0,runtime_sessions=0),indent=2))


if __name__=='__main__': main()
