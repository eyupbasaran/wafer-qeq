"""Authenticate finished all-owner compilation before any runtime preparation."""
import json
import runtime_builder as b


def main():
    root = b.BASE/'full-compile-v1'
    names = ['pipeline-result.json', 'static-audit-v1.json', 'compile-v1/retrieval.json',
             'compile-v1/guard_ack.json', 'compile-v1/retrieved/retrieval-manifest.json', 'inspect_elf.py']
    raw = {n: (root/n).read_bytes() for n in names}
    record = {n: json.loads(v) for n, v in raw.items() if n.endswith('.json')}
    pipeline, audit = record['pipeline-result.json'], record['static-audit-v1.json']
    receipt = record['compile-v1/retrieved/retrieval-manifest.json']
    receipt_sha = b.ident(raw['compile-v1/retrieved/retrieval-manifest.json'])['sha256']
    inspector_sha = b.ident(raw['inspect_elf.py'])['sha256']
    b.need(pipeline['status']=='PASS_FULL_CHECKPOINT_PROBE_STATIC_MEMORY_ONLY'
           and pipeline['results_acknowledged'] is True, 'Finished full static/custody gate')
    custody = record['compile-v1/retrieval.json']
    b.need(custody['status']=='PASS_COMPLETE_RETRIEVAL' and custody['receipt_sha256']==receipt_sha,
           'Exact compile retrieval')
    b.need(receipt['job']==b.PRIOR_JOB and receipt['namespace']==b.PRIOR_NAMESPACE
           and receipt['candidate_manifest_sha256']==b.CANDIDATE_SHA, 'Trace full compile identity')
    b.need(audit['status']==pipeline['status'] and audit['all_required_reserve_pass'] is True
           and audit['compiled_file_custody_rechecked'] is True
           and audit['compile_receipt_sha256']==receipt_sha
           and audit['candidate_manifest']['sha256']==b.CANDIDATE_SHA
           and audit['producer']['sha256']==inspector_sha, 'Exact trace static audit')
    ack = record['compile-v1/guard_ack.json']
    b.need(ack['returncode']==0 and json.loads(ack['stdout'])['status']=='PASS_RESULTS_RECEIVED_SHUTDOWN_DISARMED',
           'Compile results acknowledged')
    b.need(b.ident((b.BASE/'candidate-full-v1/manifest.json').read_bytes())['sha256']==b.CANDIDATE_SHA,
           'Frozen trace candidate')
    tests=json.loads((b.BASE/'runtime-control-tests-v1/result.json').read_text())
    b.need(tests['passed'] is True, 'Trace runtime controls tested')
    source_tests=json.loads((b.BASE/'tests-v2/result.json').read_text())
    b.need(source_tests['passed'] is True, 'Trace source relation tested')
    provenance=dict(compile_files={n:b.ident(v) for n,v in raw.items()},
        compile_receipt_sha256=receipt_sha, inspector_sha256=inspector_sha,
        runtime_seconds=3600,H_applications_max=3,native_execution=False,complete_solver=False,
        trace_parser=b.ident((b.BASE/'trace_evidence.py').read_bytes()))
    files=b.prepare(receipt_sha,b.ident(raw['static-audit-v1.json'])['sha256'],inspector_sha,provenance)
    print(json.dumps(dict(status='PASS_LOCAL_TRACE_RUNTIME_PREPARATION_ONLY',files=list(files),
                         network_connections=0,runtime_sessions=0),indent=2))


if __name__=='__main__': main()
