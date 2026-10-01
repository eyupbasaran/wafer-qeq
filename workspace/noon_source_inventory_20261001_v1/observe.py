"""Read-only pinned LAMMPS source inventory, no simulation or source modification."""
import hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent

def main():
    p=ROOT/'continuation_research_20260928/dense_runtime_tools_v1/adapter.py'
    raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
    spec=importlib.util.spec_from_file_location('source_inventory_adapter',p)
    m=importlib.util.module_from_spec(spec);exec(compile(raw,str(p),'exec'),m.__dict__)
    remote=m.pinned(ROOT/'continuation_research_20260928/vm-observation-start-v1/remote-source.py','b141ba146f04d3ab49af77a16418072c481d56aa9cd06a698aed6a44de2d40be').decode()
    prefix="import signal\nsignal.alarm(50)\nfrom pathlib import Path\nassert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=='f8e6ec29-0289-483e-b26e-de0fb325fd54'\n"
    suffix="""
assert g['dry_run'] is True and g['busy']==['process:'+str(os.getpid())+':python3']
assert processes==[] and g['state']['requested'] is False and g['state']['deadline_uptime'] is None
assert all(x['phase']=='received' for x in g['state']['jobs'].values())
root=P('/home/ubuntu/waferqeq-tools/lammps-export-c4fe')
binary=root/'src/lmp_serial'
assert root.is_dir() and not root.is_symlink() and binary.is_file() and not binary.is_symlink()
binary_sha=hashlib.sha256(binary.read_bytes()).hexdigest()
assert binary_sha=='3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e'
r=subprocess.run(['git','-C',str(root),'rev-parse','HEAD'],capture_output=True,text=True,timeout=10)
assert r.returncode==0 and r.stdout.strip()=='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf'
examples=root/'examples/reaxff'
items=[]
for d in sorted(examples.iterdir()):
    assert len(items)<100
    if not d.is_dir() or d.is_symlink():continue
    files=[dict(name=f.name,bytes=f.stat().st_size) for f in sorted(d.iterdir()) if f.is_file() and not f.is_symlink()]
    assert len(files)<100
    items.append(dict(name=d.name,files=files))
print(json.dumps(dict(status='READ_ONLY_SOURCE_INVENTORY',observer_pid=os.getpid(),root=str(root),binary_sha256=binary_sha,
    lammps_head=r.stdout.strip(),examples=items,utc_epoch=time.time(),science_launched=False,remote_writes=0)))
"""
    c=m.low_control();capture,stdout=c.run_once(HERE,'inventory-v1',c.ssh('13.49.240.46'),prefix+remote+suffix,55)
    lines=stdout.decode().splitlines();assert len(lines)==2
    observation,inventory=map(json.loads,lines)
    c.save(capture/'vm-observation.json',observation);c.save(capture/'inventory.json',inventory)
    print(json.dumps(dict(status=inventory['status'],examples=[x['name'] for x in inventory['examples']],binary_verified=True,science_launched=False)))
if __name__=='__main__':main()
