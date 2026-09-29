"""One read-only observation of bounded driver logs for a frozen runtime job."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('runtime_stage_adapter',HERE/'runtime_control_tools_v2/adapter.py')
a=importlib.util.module_from_spec(spec);sys.modules[spec.name]=a;spec.loader.exec_module(a)

REMOTE=r'''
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
'''

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    v=a.prepared(args.output);m=v['manifest']
    code='namespace='+repr(m['namespace'])+'\nboot='+repr(m['boot_id'])+'\njob='+repr(m['job'])+'\n'+REMOTE
    name=a.c.next_capture(args.output,'stage-v')
    capture,raw=a.c.run_once(args.output,name,v['command'],code,60)
    value=json.loads(raw);a.c.save(capture/'result.json',value)
    print(json.dumps(value,indent=2))

if __name__=='__main__':main()
