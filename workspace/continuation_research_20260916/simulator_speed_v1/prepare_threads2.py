"""Derive a fresh runtime-only comparison; change only simulator thread count.

Compiled code, matrix, input, seven-symbol capture and mathematical gates stay
unchanged. Existing source and experiment paths are never overwritten.
"""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'clock_fix_v1/runtime_launch_v1'
OLD='resident-clockfix50x30-runtime-v1-20260916'
NEW='resident-clockfix50x30-threads2-runtime-v1-20260916'
OLD_NAMESPACE='/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-runtime-v1'
NEW_NAMESPACE='/home/ubuntu/qeq-resident-pcg-clockfix50x30-threads2-20260916-runtime-v1'

def sha(raw):return hashlib.sha256(raw).hexdigest()

def pinned(path,expected):
    raw=path.read_bytes()
    if sha(raw)!=expected:raise ValueError('Changed parent: '+str(path))
    return raw.decode('utf8')

def once(text,before,after):
    if text.count(before)!=1:raise ValueError('Nonunique derivation anchor: '+before)
    return text.replace(before,after,1)

def outputs():
    original=HERE.parent/'grid_pilot_v1/pilot_driver.py'
    driver=pinned(original,'b8cc378b402cfcc641d4a8ad9746828df495cc1bf76ef8f550ab952ac01bf1ef')
    driver=once(driver,'SdkRuntime(str(build), suppress_simfab_trace=True)',
        'SdkRuntime(str(build), suppress_simfab_trace=True, simfab_numthreads=2)')
    driver_sha=sha(driver.encode())
    remote=pinned(PARENT/'remote_once.py','0c5e9828dcb9646a5f0ac42b7b92badb97d7e5fe47e931888ca4fde419326730')
    remote=once(remote,OLD_NAMESPACE,NEW_NAMESPACE)
    remote=once(remote,OLD,NEW)
    remote=once(remote,"'resident-clockfix50x30-runtime-v1'","'resident-clockfix50x30-threads2-runtime-v1'")
    remote=once(remote,'b8cc378b402cfcc641d4a8ad9746828df495cc1bf76ef8f550ab952ac01bf1ef',driver_sha)
    launch=pinned(PARENT/'launch_once.py','ea33c0d862ff3623d0c60f8482327c02767b75ce486991d9ba7e4b6d42bd5967')
    launch=once(launch,"COMPILE=HERE.parent/'compile_transport_v1'",
        "COMPILE=HERE.parents[1]/'clock_fix_v1/compile_transport_v1'")
    launch=once(launch,"DRIVER_RELATIVE='grid_pilot_v1/pilot_driver.py'",
        "DRIVER_RELATIVE='simulator_speed_v1/pilot_driver_t2.py'")
    launch=once(launch,"CANDIDATE=HERE.parent/'candidate-full-v1'",
        "CANDIDATE=HERE.parents[1]/'clock_fix_v1/candidate-full-v1'")
    launch=once(launch,"schema='resident-clockfix50x30-runtime-v1'",
        "schema='resident-clockfix50x30-threads2-runtime-v1'")
    ack=pinned(PARENT/'acknowledge_once.py','90ec886c174bfef5b309cac30c421b445ae74c39a125ece0cb9585e819f84836')
    if ack.count(OLD)!=2:raise ValueError('Exact acknowledgement job anchors')
    ack=ack.replace(OLD,NEW)
    ack=once(ack,OLD_NAMESPACE,NEW_NAMESPACE)
    tests=(PARENT/'test_launch_once.py').read_text()
    driver_tests=(HERE.parent/'grid_pilot_v1/test_pilot_driver.py').read_text()
    driver_tests=once(driver_tests,"HERE / 'pilot_driver.py'","HERE / 'pilot_driver_t2.py'")
    driver_tests=once(driver_tests,"HERE / 'full-candidate-50x30-v1/input/arrays.npz'",
        "HERE.parent / 'clock_fix_v1/candidate-full-v1/input/arrays.npz'")
    driver_tests=once(driver_tests,"{'suppress_simfab_trace': True}",
        "{'suppress_simfab_trace': True, 'simfab_numthreads': 2}")
    result={'pilot_driver_t2.py':driver,'test_pilot_driver_t2.py':driver_tests,
        'runtime_t2_v1/remote_once.py':remote,'runtime_t2_v1/launch_once.py':launch,
        'runtime_t2_v1/acknowledge_once.py':ack,'runtime_t2_v1/test_launch_once.py':tests}
    for name,source in result.items():compile(source,name,'exec')
    return {name:source.encode('utf8') for name,source in result.items()}

def main():
    files=outputs()
    if any((HERE/name).exists() for name in files) or (HERE/'derivation.json').exists():
        raise ValueError('Fresh derivation only')
    for name,raw in files.items():
        path=HERE/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
    result=dict(status='PASS_THREAD_ONLY_RUNTIME_DERIVATION',simulator_threads=2,
        prior_simulator_threads=5,compiled_code_changed=False,input_changed=False,
        full_readback_unchanged=True,compiler_invocations=0,network_connections=0,
        files={name:dict(bytes=len(raw),sha256=sha(raw)) for name,raw in files.items()})
    with (HERE/'derivation.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
