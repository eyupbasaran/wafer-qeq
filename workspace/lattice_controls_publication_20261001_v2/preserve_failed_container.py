"""Preserve exact failed container identity and verify its full manifest bytes."""
import hashlib,json,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'lattice_controls_publication_20261001_v1'
archive=OLD/'QEq_LATTICE_QUALIFIED_COMPLETE_CONTROLS_20261001.zip'
with archive.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
with zipfile.ZipFile(archive) as z:
    m=json.loads(z.read('MANIFEST.json'));assert len(z.namelist())==len(m['files'])+1
    for name,pin in m['files'].items():
        with z.open(name) as f:
            digest=hashlib.sha256();size=0
            for block in iter(lambda:f.read(1024**2),b''):digest.update(block);size+=len(block)
        assert dict(bytes=size,sha256=digest.hexdigest())==pin
    readme=z.read('workspace/lattice_endpoint_controls_20261001_v1/README.md')
with (HERE/'PREVIOUS_README.md').open('xb') as f:f.write(readme)
with (HERE/'PACKAGING_REPAIR.json').open('x') as f:json.dump(dict(
    failure='Original verifier assumed zero-based water frame identifiers; frozen input index starts at997. All bytes verified, then wrong census assertion failed.',
    known_terminated=True,old_archive=dict(path=str(archive),bytes=archive.stat().st_size,sha256=h,all_members_hash_verified=True),
    old_archive_retained_locally=True,old_container_not_duplicated_in_new_release=True,
    new_scope='Complete science and old preparation sources/captures retained; only redundant failed transport container omitted from the new archive, with its identity preserved here',
    correction='Use actual archived frozen input-index frame IDs; preserve endpoint count, unique full key set, all independent gates and every cost check',
    science_repeated=False,numerical_changes=False,original_manifest_sha256=hashlib.sha256((OLD/'MANIFEST.json').read_bytes()).hexdigest()),f,indent=2)
print('PRESERVED_FAILED_CONTAINER_AND_VERIFIED_ALL_BYTES',len(m['files']),h)
