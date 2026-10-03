"""Preserve official Linux wheels and their PyPI digests; no installation."""
import hashlib
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent


def main():
    out = ROOT / 'linux-wheels-v1'
    out.mkdir(exist_ok=False)
    manifest = []
    for name, version in [('OpenMM', '8.6.1'), ('numpy', '2.3.3')]:
        url = f'https://pypi.org/pypi/{name}/{version}/json'
        raw = urllib.request.urlopen(url, timeout=30).read(4*1024*1024)
        with (out/(name+'-metadata.json')).open('xb') as f:
            f.write(raw)
        metadata = json.loads(raw)
        files = [x for x in metadata['urls'] if x['filename'].endswith('.whl') and
                 'cp312-cp312' in x['filename'] and 'manylinux' in x['filename'] and 'x86_64' in x['filename']]
        assert len(files) == 1, [x['filename'] for x in files]
        item = files[0]
        assert item['url'].startswith('https://files.pythonhosted.org/') and item['size'] < 150*1024*1024
        path = out/item['filename']
        with urllib.request.urlopen(item['url'], timeout=60) as response, path.open('xb') as f:
            while True:
                chunk = response.read(1024*1024)
                if not chunk:
                    break
                f.write(chunk)
                assert f.tell() <= item['size']
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == item['digests']['sha256'] and path.stat().st_size == item['size']
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            uncompressed = sum(x.file_size for x in entries)
            assert uncompressed < 512*1024*1024
            special = [x.filename for x in entries if '.data/' in x.filename or x.filename.endswith('libOpenMM.so') or 'Cpu' in x.filename or x.filename.endswith('METADATA')]
        manifest.append({'package': name, 'version': version, 'filename': item['filename'], 'url': item['url'],
                         'bytes': item['size'], 'sha256': digest, 'uncompressed_bytes': uncompressed,
                         'special_paths': special})
    with (out/'MANIFEST.json').open('x', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2)
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
