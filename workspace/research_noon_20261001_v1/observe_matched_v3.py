"""One pinned read-only VM observation after the matched local campaign."""
import hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
p=ROOT/'continuation_research_20260928/dense_runtime_tools_v1/adapter.py'
raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
s=importlib.util.spec_from_file_location('matched_observer_adapter',p);m=importlib.util.module_from_spec(s);exec(compile(raw,str(p),'exec'),m.__dict__)
source=m.pinned(ROOT/'continuation_research_20260928/vm-observation-start-v1/remote-source.py','b141ba146f04d3ab49af77a16418072c481d56aa9cd06a698aed6a44de2d40be').decode()
anchor="'cs_python'))";assert source.count(anchor)==1
source=source.replace(anchor,"'cs_python','lmp_','mpirun','mpiexec'))")
anchor='print(json.dumps(dict(instance_id=instance,boot_id=';assert source.count(anchor)==1
source=source.replace(anchor,'print(json.dumps(dict(observer_pid=os.getpid(),instance_id=instance,boot_id=')
prefix="import signal\nsignal.alarm(55)\nfrom pathlib import Path\nassert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=='f8e6ec29-0289-483e-b26e-de0fb325fd54'\n"
c=m.low_control();capture,stdout=c.run_once(HERE,'vm-census-matched-v3',c.ssh('13.49.240.46'),prefix+source,60)
v=json.loads(stdout);c.save(capture/'result.json',v)
g=v['guard'];state=g['state'];expected=['process:'+str(v['observer_pid'])+':python3']
assert g['dry_run'] is True and g['busy']==expected and v['scientific_processes']==[]
assert state['requested'] is False and state['deadline_uptime'] is None and state['phase']=='idle'
assert len(state['jobs'])==134 and all(x['phase']=='received' for x in state['jobs'].values())
assert v['cs_python_sha256']=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
result=dict(status='PASS_IDLE_EXCEPT_OWN_READONLY_OBSERVER',utc_epoch=v['utc_epoch'],boot_id=v['boot_id'],received_jobs=134,remote_writes=0,shutdown_armed=False,science_launched=False,observer_pid=v['observer_pid'],limitation='Comm-name census, not arbitrary-process semantic proof')
c.save(capture/'summary.json',result);print(json.dumps(result))
