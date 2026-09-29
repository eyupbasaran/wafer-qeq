"""Authenticate a downloaded official wheel without importing or installing it."""
import base64,csv,hashlib,io,json,stat,zipfile
from pathlib import Path,PurePosixPath

HERE=Path(__file__).resolve().parent
NAME='pymetis-2025.2.2-cp311-cp311-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl'
SHA='8b283cfc1e45bd5ec237d0db9bce72f05ed54556ef3a7b13f7f642287d22cb48'
URL='https://files.pythonhosted.org/packages/46/02/8f8d7c8f730487e974c8d7c473f6a315feb3b09c9ba55dacd77e2b037fc3/'+NAME

def digest(b):return hashlib.sha256(b).hexdigest()

def main():
    path=HERE/'dependencies-v1'/NAME;raw=path.read_bytes()
    assert len(raw)==275404 and digest(raw)==SHA
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist();names=[i.filename for i in entries]
        assert len(names)==len(set(names))
        for i in entries:
            p=PurePosixPath(i.filename)
            assert not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename
            assert not stat.S_ISLNK(i.external_attr>>16)
        files={i.filename:z.read(i) for i in entries if not i.is_dir()}
    record='pymetis-2025.2.2.dist-info/RECORD'
    rows=list(csv.reader(io.StringIO(files[record].decode())))
    assert len(rows)==len(files) and {r[0] for r in rows}==set(files)
    for name,checksum,size in rows:
        if name==record:
            assert checksum==size=='';continue
        assert checksum.startswith('sha256=')
        assert base64.urlsafe_b64encode(hashlib.sha256(files[name]).digest()).decode().rstrip('=')==checksum[7:]
        assert len(files[name])==int(size)
    metadata=files['pymetis-2025.2.2.dist-info/METADATA'].decode()
    wheel=files['pymetis-2025.2.2.dist-info/WHEEL'].decode()
    assert 'Name: pymetis\n' in metadata and 'Version: 2025.2.2\n' in metadata
    assert 'Tag: cp311-cp311-manylinux_2_24_x86_64' in wheel
    assert 'Tag: cp311-cp311-manylinux_2_28_x86_64' in wheel
    requires=[s[15:] for s in metadata.splitlines() if s.startswith('Requires-Dist: ')]
    result=dict(status='PASS_WHEEL_RECORD_AND_IDENTITY',distribution='pymetis',version='2025.2.2',
                wheel=dict(filename=NAME,bytes=len(raw),sha256=SHA,url=URL),
                source_page='https://pypi.org/project/pymetis/2025.2.2/',
                expected_runtime=dict(python_major_minor=[3,11],machine='x86_64',minimum_glibc=[2,28]),
                requires_dist=requires,wheel_metadata=wheel,
                files={name:dict(bytes=len(b),sha256=digest(b)) for name,b in sorted(files.items())},
                scope='Archive and RECORD authentication only; no local import, installation, ABI qualification or METIS execution')
    out=HERE/'dependencies-v1/software-manifest.json'
    with out.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
