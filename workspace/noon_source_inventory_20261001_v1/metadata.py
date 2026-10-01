"""Bounded read-only source metadata; never starts LAMMPS or mutates the VM."""
import hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
def main():
    p=ROOT/'continuation_research_20260928/dense_runtime_tools_v1/adapter.py'
    raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
    spec=importlib.util.spec_from_file_location('source_metadata_adapter',p)
    m=importlib.util.module_from_spec(spec);exec(compile(raw,str(p),'exec'),m.__dict__)
    remote=m.pinned(ROOT/'continuation_research_20260928/vm-observation-start-v1/remote-source.py','b141ba146f04d3ab49af77a16418072c481d56aa9cd06a698aed6a44de2d40be').decode()
    prefix="import signal\nsignal.alarm(50)\nfrom pathlib import Path\nassert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=='f8e6ec29-0289-483e-b26e-de0fb325fd54'\n"
    suffix="""
assert g['dry_run'] is True and g['busy']==['process:'+str(os.getpid())+':python3']
assert processes==[] and g['state']['requested'] is False and g['state']['deadline_uptime'] is None
assert all(x['phase']=='received' for x in g['state']['jobs'].values())
root=P('/home/ubuntu/waferqeq-tools/lammps-export-c4fe')
r=subprocess.run(['git','-C',str(root),'rev-parse','HEAD'],capture_output=True,text=True,timeout=10)
assert r.returncode==0 and r.stdout.strip()=='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf'
items=[]
for case in ('AuO','FeOH3','ZnOH2'):
    d=root/'examples/reaxff'/case
    assert d.is_dir() and not d.is_symlink()
    records=[]
    for name in ('README','in.'+case,'data.'+case,'lmp_control','param.qeq'):
        f=d/name;assert f.is_file() and not f.is_symlink() and f.stat().st_size<65536
        raw=f.read_bytes();lines=raw.decode().splitlines()
        records.append(dict(name=name,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),
            text='\n'.join(lines[:45]) if name.startswith('data.') else raw.decode(),partial=name.startswith('data.')))
    items.append(dict(case=case,files=records))
print(json.dumps(dict(status='READ_ONLY_SOURCE_METADATA',utc_epoch=time.time(),source_head=r.stdout.strip(),
    cases=items,science_launched=False,remote_writes=0)))
"""
    c=m.low_control();capture,stdout=c.run_once(HERE,'metadata-v1',c.ssh('13.49.240.46'),prefix+remote+suffix,55)
    lines=stdout.decode().splitlines();assert len(lines)==2
    observation,metadata=map(json.loads,lines)
    c.save(capture/'vm-observation.json',observation);c.save(capture/'metadata.json',metadata)
    print(json.dumps(metadata))
if __name__=='__main__':main()
