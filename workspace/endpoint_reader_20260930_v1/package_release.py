"""Package the tested endpoint subset and verify each archived byte locally."""
import hashlib
import json
from pathlib import Path
import zipfile

HERE=Path(__file__).resolve().parent
BUNDLE=HERE/'bundle-v3'
PIN='31fb21bea5489b609adc752c12565c4140e9937823e11fe35a36a7b1217a922a'


def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def main():
    out=HERE/'release-v1';out.mkdir()
    manifest=(BUNDLE/'MANIFEST.json').read_bytes()
    if ident(manifest)['sha256']!=PIN:raise ValueError('Frozen bundle manifest')
    m=json.loads(manifest)
    members={}
    for path,i in m['files'].items():
        raw=(BUNDLE/path).read_bytes()
        if ident(raw)!={k:i[k] for k in ('bytes','sha256')}:raise ValueError('Exact bundle member')
        members[path]=raw
    members['MANIFEST.json']=manifest
    for stage in ('verify','tests'):
        source=HERE/(stage+'-capture-v3')
        result=json.loads((source/'result.json').read_bytes())
        if not result['passed'] or not result['known_terminated']:raise ValueError('Passed bounded validation')
        for filename in ('result.json','stdout.txt','stderr.txt'):
            members['release/'+stage+'-'+filename]=(source/filename).read_bytes()
    verified=(HERE/'verify-result-v3.json').read_bytes()
    if json.loads(verified)['status']!='PASS_COMPACT_RAW_ENDPOINT_RECOMPUTATION':raise ValueError('Reader passed')
    members['release/verified-result.json']=verified
    release=dict(schema='qeq-compact-review-release-v1',manifest_sha256=PIN,
                 selected_runs=7,selected_raw_transfers=35,tests_passed=24,
                 full_archive=False,full_native_custody_reaudited=False,publication_claim=False,
                 command='python -B verify.py --manifest-sha256 '+PIN+' --output my-result.json',
                 tested_python='3.11.7',tested_numpy='2.4.4',private_only=True)
    members['release/RELEASE.json']=json.dumps(release,indent=2,sort_keys=True).encode()+b'\n'
    archive=out/'QEQ_REVIEW_COMPACT_20260930_v1.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path,raw in sorted(members.items()):z.writestr('qeq-compact/'+path,raw)
    extracted=out/'extracted-check';extracted.mkdir()
    with zipfile.ZipFile(archive) as z:
        if len(z.namelist())!=len(members) or z.testzip() is not None:raise ValueError('ZIP integrity')
        for path,raw in sorted(members.items()):
            returned=z.read('qeq-compact/'+path)
            if returned!=raw:raise ValueError('ZIP exact byte round trip')
            dest=extracted/'qeq-compact'/path
            if not dest.resolve().is_relative_to(extracted.resolve()):raise ValueError('Confined extraction')
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write(returned)
    receipt=dict(release,archive=archive.name,archive_identity=ident(archive.read_bytes()),
                 members=len(members),uncompressed_bytes=sum(map(len,members.values())),
                 every_archive_member_byte_verified=True,extracted_reader_execution_pending=True)
    with (out/'ARCHIVE_RECEIPT.json').open('x') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt,indent=2))


if __name__=='__main__':main()
