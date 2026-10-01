"""Add one hash-verified fixture to a matching restored archive, never overwrite."""
from pathlib import Path
import argparse,hashlib,json
HERE=Path(__file__).resolve().parent
MANIFEST_SHA='a942a48779db5eaa022a93304eb102945e05b3efbdbcaacc48a0fdc107eac181'
FILE_SHA='e7deae520d7b85a51ab6051af0a3ebfa58f5ff8b5c3edb0af3082bf18133d630'
NAME='workspace/neutrality_reduction_decisions_20261001_v1/QUALIFICATION.json'
def apply(root):
    root=Path(root).resolve();manifest=root/'MANIFEST.json'
    assert manifest.is_file() and not manifest.is_symlink()
    raw=manifest.read_bytes();assert hashlib.sha256(raw).hexdigest()==MANIFEST_SHA
    assert NAME not in json.loads(raw)['files']
    source=HERE/'supplement'/NAME;raw=source.read_bytes()
    assert len(raw)==26819 and hashlib.sha256(raw).hexdigest()==FILE_SHA
    target=root/NAME;assert target.resolve().is_relative_to(root) and not target.exists()
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:f.write(raw)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==FILE_SHA
    return dict(added=NAME,bytes=len(raw),sha256=FILE_SHA,original_archive_changed=False,
                scope='One supplemental fixture only; run separate full custody/numerical checks')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('restored_root',type=Path);a=p.parse_args()
    print(json.dumps(apply(a.restored_root),indent=2))
