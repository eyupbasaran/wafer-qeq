"""Parent-reviewed partial retrieval seal. No solver, partitioner or network."""
from pathlib import Path
import hashlib,json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent/'standard_partition_screen_v2'
EXPECTED={
 'device-evidence-v1/operation.json':'5a2a53644c13a5665d00d2bd2c4b1779bceaebab492a12ab7a1fa69fe1f23055',
 'device-evidence-v1/retrieval_manifest.json':'0bcaf885ed485f905d1cafdb7036de66cd4621c3f3def65dfb71f0267d60c7d1',
 'review/actual-partial-audit-v1/result.json':'1eb5b6697b1668e90cd4124af70f3f0385950e2cff3142961532387bf15243f2',
 'review/audit_actual_partial.py':'8459cc23ba0ed6373d82ffca9301e66c7e0c0ccb0a0f78d078ee2aca09756f9f',
}

def info(path):
    raw=path.read_bytes()
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def main():
    for rel,digest in EXPECTED.items():
        assert info(ROOT/rel)['sha256']==digest,rel
    audit=json.loads((ROOT/'review/actual-partial-audit-v1/result.json').read_bytes())
    assert audit['status']=='PASS_INDEPENDENT_PARTIAL_PARTITION_OPERATION_AUDIT'
    assert audit['audit_sha256']==EXPECTED['review/audit_actual_partial.py']
    expected_package=dict(bytes=2776296,sha256='2c68e9bf8bd1a81d4b2c0704f874a887187e3d9db65519cebf372c03cc75d3da')
    assert audit['package']==expected_package==info(ROOT/'package-v1/package.tar.gz')
    launch=json.loads((ROOT/'launch-v1/status.json').read_bytes())
    assert launch['returncode']==0 and launch['timeout'] is False
    remote=json.loads((ROOT/'device-evidence-v1/bootstrap-runner-status.json').read_bytes())
    assert remote==dict(outer_timeout=False,forced_kill=False,returncode=0)
    manifest=json.loads((ROOT/'device-evidence-v1/retrieval_manifest.json').read_bytes())
    files={}
    for rel,spec in manifest.items():
        path=ROOT/'device-evidence-v1'/rel
        assert path.resolve().is_relative_to((ROOT/'device-evidence-v1').resolve())
        assert path.is_file() and not path.is_symlink() and info(path)==spec,rel
        files['device-evidence-v1/'+rel]=spec
    assert len(files)==58 and audit['retrieved_files']==58
    for rel in EXPECTED:files[rel]=info(ROOT/rel)
    for rel in ('package-v1/identity.json','launch-v1/status.json','launch-v1/intent.json'):
        files[rel]=info(ROOT/rel)
    record=dict(schema='saved-control-partial-partition-custody-v1',
        status='PASS_AUTHENTICATED_PARTIAL_RETRIEVAL',files=files,
        scope='Authenticates partial partition evidence and spent-time ledger only. No METIS membership is approved for any solve; exact-three gate remains unchanged.',
        standard_partition_comparison_complete=False,partition_package=expected_package,
        source_case_wall_seconds=126.38024930197571,
        shared_budget_remaining_seconds=773.6197506980243,
        parent_seal_source_sha256=info(Path(__file__))['sha256'])
    target=HERE/'parent-custody-v1';target.mkdir()
    path=target/'custody.json'
    with path.open('x',encoding='utf-8') as f:json.dump(record,f,indent=2,allow_nan=False)
    print(json.dumps(dict(path=str(path.resolve()),**info(path),files=len(files))))

if __name__=='__main__':main()
