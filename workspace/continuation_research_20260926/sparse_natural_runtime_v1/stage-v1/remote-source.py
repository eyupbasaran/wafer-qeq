namespace='/home/ubuntu/qeq-operator3000-20260926-sparse-runtime-v2'
boot='f8e6ec29-0289-483e-b26e-de0fb325fd54'
job='qeq-operator3000-sparse-runtime-v2-20260926'

import json,os
from pathlib import Path
root=Path(namespace)
assert os.getuid()==1000
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot
assert root.parent==Path('/home/ubuntu') and root.is_dir() and not root.is_symlink()
assert root.stat().st_uid==1000
out={}
for name in ('logs/runtime.stdout','logs/runtime.stderr'):
    path=root/name
    if not path.exists():out[name]={'present':False};continue
    assert path.is_file() and not path.is_symlink()
    with path.open('rb') as f:
        size=os.fstat(f.fileno()).st_size
        f.seek(max(0,size-32768));tail=f.read(32768)
    out[name]={'present':True,'observed_bytes':size,'tail':tail.decode('utf8',errors='replace')}
print(json.dumps({'job':job,'boot_id':boot,'remote_writes':0,'partial_operational_observation_only':True,'logs':out}))
