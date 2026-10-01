"""Resolve observer-self activity without ignoring any unrelated guard PID."""
import hashlib
import importlib.util
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent

def main():
    p=ROOT/'continuation_research_20260928/dense_runtime_tools_v1/adapter.py'
    raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
    spec=importlib.util.spec_from_file_location('observer_v2_adapter',p)
    m=importlib.util.module_from_spec(spec);exec(compile(raw,str(p),'exec'),m.__dict__)
    old=json.loads((HERE/'vm-census-v1/result.json').read_bytes())
    source=m.pinned(ROOT/'continuation_research_20260928/vm-observation-start-v1/remote-source.py','b141ba146f04d3ab49af77a16418072c481d56aa9cd06a698aed6a44de2d40be').decode()
    anchor="print(json.dumps(dict(instance_id=instance,boot_id="
    assert source.count(anchor)==1
    source=source.replace(anchor,"print(json.dumps(dict(observer_pid=os.getpid(),prior_busy_pid_exists=P('/proc/98033').exists(),instance_id=instance,boot_id=")
    prefix="import signal\nsignal.alarm(55)\nfrom pathlib import Path\nassert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=="+repr(old['boot_id'])+'\n'
    c=m.low_control();capture,stdout=c.run_once(HERE,'vm-census-v2',c.ssh('13.49.240.46'),prefix+source,60)
    v=json.loads(stdout);c.save(capture/'result.json',v)
    s=v['guard']['state'];expected=['process:'+str(v['observer_pid'])+':python3']
    assert v['guard']['dry_run'] is True and v['guard']['busy']==expected
    assert v['scientific_processes']==[] and not v['prior_busy_pid_exists']
    assert s['requested'] is False and s['deadline_uptime'] is None and s['phase']=='idle'
    assert len(s['jobs'])==131 and all(x['phase']=='received' for x in s['jobs'].values())
    assert v['cs_python_sha256']=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
    result=dict(status='PASS_IDLE_EXCEPT_OWN_READONLY_OBSERVER',boot_id=v['boot_id'],
                utc_epoch=v['utc_epoch'],received_jobs=131,remote_writes=0,
                shutdown_armed=False,observer_pid=v['observer_pid'],guard_busy=expected,
                prior_observer_pid_gone=True,science_launched=False,
                limitation='Comm-name census; not arbitrary-process semantic proof')
    c.save(capture/'summary.json',result);print(json.dumps(result))

if __name__=='__main__':main()
