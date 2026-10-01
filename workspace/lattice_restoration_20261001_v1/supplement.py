"""Recover one proven missing development fixture from a prior verified Release."""
from pathlib import Path
import hashlib,json,time,zipfile
HERE=Path(__file__).resolve().parent;WORK=HERE.parent
NAME='workspace/neutrality_reduction_decisions_20261001_v1/QUALIFICATION.json'
PIN='e7deae520d7b85a51ab6051af0a3ebfa58f5ff8b5c3edb0af3082bf18133d630'
ARCHIVE=WORK/'reduction_decisions_publication_20261001_v1/QEq_UNCHANGED_VECTOR_DECISIONS_20261001_CAS.zip'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    assert time.time()+180*3+600<1790845200
    failure=json.loads((HERE/'qualification-capture-v1/result.json').read_bytes())
    assert failure['known_terminated'] and failure['returncode']==1 and not failure['passed']
    assert 'FileNotFoundError' in (HERE/'qualification-capture-v1/stderr.txt').read_text()
    assert sha(ARCHIVE)=='365e427e34343a93b08f23695fa58e684f7a6e44ca99697b6d156b88604ef9a8'
    with zipfile.ZipFile(ARCHIVE) as z:
        m=json.loads(z.read('MANIFEST.json'));pin=m['files'][NAME]
        assert pin==dict(bytes=26819,sha256=PIN)
        raw=z.read('blobs/'+PIN);assert len(raw)==26819 and hashlib.sha256(raw).hexdigest()==PIN
    snapshot=HERE/'restored';dest=snapshot/NAME
    assert dest.resolve().is_relative_to(snapshot.resolve()) and not dest.exists()
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as f:f.write(raw)
    package=HERE/'supplement'/NAME;package.parent.mkdir(parents=True,exist_ok=True)
    with package.open('xb') as f:f.write(raw)
    assert sha(dest)==sha(package)==PIN
    result=dict(status='EXACT_PRIOR_RELEASE_FIXTURE_ADDED',name=NAME,bytes=26819,sha256=PIN,source_archive_sha256='365e427e34343a93b08f23695fa58e684f7a6e44ca99697b6d156b88604ef9a8',source_release='https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-neutrality-reduction-decisions-2026-10-01',original_archive_modified=False,original_materialized_files_modified=False,additional_files=1,reason='Missing development qualification dependency, discovered by complete restoration',retry_scope='Known-terminal qualification only, fresh capture-v2; no science repeated')
    with (HERE/'SUPPLEMENT.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result))
if __name__=='__main__':main()
