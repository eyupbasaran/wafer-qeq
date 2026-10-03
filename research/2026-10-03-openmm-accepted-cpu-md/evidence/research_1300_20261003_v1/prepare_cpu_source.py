"""Package the preserved upstream CPU plugin sources without editing originals."""
import hashlib
import json
from pathlib import Path
import zipfile

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine'
paths=sorted((SOURCE/'platforms/cpu/src').glob('*.cpp'))+sorted((SOURCE/'platforms/cpu/include').glob('*.h'))
paths += [SOURCE/'libraries/jama/include'/n for n in ['jama_cholesky.h','tnt_array2d.h','tnt_array1d.h','tnt_i_refvec.h']]
manifest={}
with zipfile.ZipFile(HERE/'cpu-source-v1.zip','x',zipfile.ZIP_DEFLATED) as z:
    for p in paths:
        raw=p.read_bytes();name=str(p.relative_to(SOURCE)).replace('\\','/')
        z.writestr(name,raw);manifest[name]=hashlib.sha256(raw).hexdigest()
    z.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
print(json.dumps({'source_files':len(manifest),'sha256':hashlib.sha256((HERE/'cpu-source-v1.zip').read_bytes()).hexdigest()}))
