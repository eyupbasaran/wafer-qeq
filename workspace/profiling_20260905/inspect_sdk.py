"""Read selected SDK launchers and identify existing input files; no writes."""
import hashlib
import json
from pathlib import Path

sdk = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
for name in ('cs_python', 'cslc'):
    p = sdk / name
    print(json.dumps({'launcher': str(p), 'source': p.read_text()}))
dataset = Path('/home/ubuntu/wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1')
print(json.dumps({'dataset': str(dataset), 'exists': dataset.is_dir(), 'files': [{'name': str(p.relative_to(dataset)), 'size': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(dataset.rglob('*')) if p.is_file()]}))
image = next(sdk.glob('*.sif'))
h = hashlib.sha256()
with image.open('rb') as f:
    for b in iter(lambda: f.read(8 * 1024 * 1024), b''):
        h.update(b)
print(json.dumps({'sdk_image': str(image), 'size': image.stat().st_size, 'sha256': h.hexdigest()}))
