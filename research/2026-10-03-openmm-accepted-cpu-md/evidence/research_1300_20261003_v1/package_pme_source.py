"""Bundle only the pinned PME build sources; preserve existing checkout."""
import hashlib
import json
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'openmm_reference_repair_20261002_v1/source-pristine'
paths = sorted((SOURCE/'plugins/cpupme/src').glob('*'))
paths += [SOURCE/'plugins/cpupme/include/internal/windowsExportPme.h',
          SOURCE/'libraries/pocketfft/include/pocketfft_hdronly.h']
assert all(p.is_file() for p in paths)
manifest = {p.relative_to(SOURCE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
target = HERE/'pme-source-v1.zip'
with zipfile.ZipFile(target, 'x', zipfile.ZIP_DEFLATED) as z:
    for p in paths:
        z.write(p, p.relative_to(SOURCE).as_posix())
    z.writestr('MANIFEST.json', json.dumps(manifest, indent=2))
with (HERE/'pme-source-v1.json').open('x') as f:
    json.dump({'sha256':hashlib.sha256(target.read_bytes()).hexdigest(), 'bytes':target.stat().st_size,
               'source_commit':'b399af4725573963b46d6c1083fdcf7a37615857','files':manifest}, f, indent=2)
print(json.dumps({'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}))
