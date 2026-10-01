"""Fetch only prescribed source bytes from the pinned VM; no remote writes/science."""
import base64,hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
def main():
    p=ROOT/'continuation_research_20260928/dense_runtime_tools_v1/adapter.py';raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
    spec=importlib.util.spec_from_file_location('new_chemistry_readonly_adapter',p)
    m=importlib.util.module_from_spec(spec);exec(compile(raw,str(p),'exec'),m.__dict__)
    remote=m.pinned(ROOT/'continuation_research_20260928/vm-observation-start-v1/remote-source.py','b141ba146f04d3ab49af77a16418072c481d56aa9cd06a698aed6a44de2d40be').decode()
    prefix="import signal\nsignal.alarm(50)\nfrom pathlib import Path\nassert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=='f8e6ec29-0289-483e-b26e-de0fb325fd54'\n"
    suffix=r'''
import base64
assert g['dry_run'] is True and g['busy']==['process:'+str(os.getpid())+':python3']
assert processes==[] and g['state']['requested'] is False and g['state']['deadline_uptime'] is None
assert all(x['phase']=='received' for x in g['state']['jobs'].values())
for entry in P('/proc').glob('[0-9]*/comm'):
    try:
        comm=entry.read_text().strip().lower();s=entry.with_name('stat').read_text().split(') ',1)[1].split()
        assert s[0]=='Z' or not comm.startswith(('lmp','mpirun','mpiexec')),'Existing source computation'
    except FileNotFoundError:pass
root=P('/home/ubuntu/waferqeq-tools/lammps-export-c4fe')
r=subprocess.run(['git','-C',str(root),'rev-parse','HEAD'],capture_output=True,text=True,timeout=10)
assert r.returncode==0 and r.stdout.strip()=='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf'
binaries={}
for name,path,pin in [('exporter',root/'src/lmp_serial','3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e'),
  ('stock',P('/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b/src/lmp_serial'),'b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b')]:
    assert path.is_file() and not path.is_symlink()
    with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
    assert actual==pin;binaries[name]=dict(path=str(path),sha256=pin)
files={}
for case,forcefield in [('AuO','ffield.reax.AuO'),('FeOH3','ffield.reax.Fe_O_C_H'),('ZnOH2','ffield.reax.ZnOH')]:
    for name in ('README','in.'+case,'data.'+case,'lmp_control','param.qeq',forcefield):
        path=root/'examples/reaxff'/case/name
        assert path.is_file() and not path.is_symlink() and path.stat().st_size<65536
        raw=path.read_bytes();files[case+'/'+name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
for name in ('LICENSE','COPYING'):
    path=root/name
    if path.is_file() and not path.is_symlink():
        assert path.stat().st_size<65536;raw=path.read_bytes();files['upstream-'+name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
assert sum(f['bytes'] for f in files.values())<262144
print(json.dumps(dict(status='READ_ONLY_PRESCRIBED_SOURCE_BYTES',files=files,binaries=binaries,source_head=r.stdout.strip(),
    utc_epoch=time.time(),remote_writes=0,science_launched=False)))
'''
    code=prefix+remote+suffix;compile(code,'source-fetch-remote','exec')
    c=m.low_control();capture,stdout=c.run_once(HERE,'fetch-v1',c.ssh('13.49.240.46'),code,55)
    lines=stdout.decode().splitlines();assert len(lines)==2
    observation,data=map(json.loads,lines);c.save(capture/'vm-observation.json',observation)
    files=data.pop('files');inputs=HERE/'original-source';inputs.mkdir()
    pins={}
    for name,item in files.items():
        assert '..' not in Path(name).parts and not Path(name).is_absolute()
        raw=base64.b64decode(item['base64'],validate=True)
        assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
        path=inputs/name;path.parent.mkdir(exist_ok=True)
        with path.open('xb') as f:f.write(raw)
        pins[name]={k:v for k,v in item.items() if k!='base64'}
    c.save(HERE/'SOURCE_RECEIPT.json',dict(**data,files=pins,observation_sha256=hashlib.sha256((capture/'vm-observation.json').read_bytes()).hexdigest()))
    print(json.dumps(dict(status=data['status'],files=len(pins),bytes=sum(x['bytes'] for x in pins.values()),binaries=data['binaries'],remote_science=False)))
if __name__=='__main__':main()
