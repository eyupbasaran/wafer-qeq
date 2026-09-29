"""Prepare a separate one-thread full-capture trial, capped at30 minutes.

This is a distinct host-thread setting, not a retry of the two-thread run.
Its host-time screen is prospective: timeout never becomes a numerical pass.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent

def one(text,before,after):
    if text.count(before)!=1:raise ValueError('Exact thread1 anchor '+before)
    return text.replace(before,after,1)

def main():
    spec=importlib.util.spec_from_file_location('thread2_derivation',HERE/'prepare_threads2.py')
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    files={k:v.decode() for k,v in parent.outputs().items()}
    old_driver=files['pilot_driver_t2.py']
    driver=one(old_driver,'simfab_numthreads=2','simfab_numthreads=1')
    old_sha=hashlib.sha256(old_driver.encode()).hexdigest();new_sha=hashlib.sha256(driver.encode()).hexdigest()
    remote=files['runtime_t2_v1/remote_once.py']
    for a,b in [('threads2','threads1'),(old_sha,new_sha)]:remote=remote.replace(a,b)
    for a,b in [('runtime_seconds=5400','runtime_seconds=1800'),('runner_seconds=5580','runner_seconds=1980'),
                ('outer_seconds=5640','outer_seconds=2040'),('transport_seconds=5880','transport_seconds=2280')]:
        remote=one(remote,a,b)
    launch=files['runtime_t2_v1/launch_once.py'].replace('threads2','threads1')
    for a,b in [('pilot_driver_t2.py','pilot_driver_t1.py'),('time.time()+6600','time.time()+3000'),
                ('time.time()+5700','time.time()+2100'),('child.wait(timeout=5640)','child.wait(timeout=2040)')]:
        launch=one(launch,a,b)
    tests=files['runtime_t2_v1/test_launch_once.py']
    for a,b in [('runtime_seconds=5400','runtime_seconds=1800'),('runner_seconds=5580','runner_seconds=1980'),
                ('outer_seconds=5640','outer_seconds=2040'),('transport_seconds=5880','transport_seconds=2280'),
                ('time.time()+6600','time.time()+3000'),('child.wait(timeout=5640)','child.wait(timeout=2040)')]:
        tests=one(tests,a,b)
    driver_tests=files['test_pilot_driver_t2.py'].replace('pilot_driver_t2.py','pilot_driver_t1.py')
    driver_tests=one(driver_tests,"'simfab_numthreads': 2","'simfab_numthreads': 1")
    result_files={'pilot_driver_t1.py':driver,'test_pilot_driver_t1.py':driver_tests,
        'runtime_t1_v1/launch_once.py':launch,'runtime_t1_v1/remote_once.py':remote,
        'runtime_t1_v1/test_launch_once.py':tests,
        'runtime_t1_v1/acknowledge_once.py':files['runtime_t2_v1/acknowledge_once.py'].replace('threads2','threads1')}
    for name,source in result_files.items():
        if (HERE/name).exists():raise ValueError('Fresh thread1 source only')
        compile(source,name,'exec')
    for name,source in result_files.items():
        p=HERE/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('x',encoding='utf8',newline='\n') as f:f.write(source)
    record=dict(status='PASS_THREAD1_SOURCE_PREPARED_NOT_LAUNCHED',runtime_limit_seconds=1800,
        compiler_invocations=0,network_connections=0,full_readback_unchanged=True,
        timeout_is_not_numerical_acceptance=True,
        files={n:hashlib.sha256(s.encode()).hexdigest() for n,s in result_files.items()})
    with (HERE/'thread1-derivation.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))

if __name__=='__main__':main()
