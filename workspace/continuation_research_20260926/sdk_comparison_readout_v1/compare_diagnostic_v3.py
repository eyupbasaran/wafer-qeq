"""Local v3 adapter: replace only the authenticated native-audit producer.

The preserved descriptive v2 reader retains every release, ACK, numerical,
quality-classification, raw-clock and scope gate. No native work is dispatched.
"""
import argparse
import hashlib
from pathlib import Path
import types

HERE=Path(__file__).resolve().parent
V2_PATH=HERE/'compare_diagnostic_v2.py'
V2_SHA='27be4f9db37475963caf3228f801d5e4ca13202e326b367f7139b2f3f5585307'
OLD_NATIVE_PATH='sdk_bridge_native_audit_v1/audit_native.py'
OLD_NATIVE_SHA='59f0cebdadb34c83098e1f07a32a043683ec2089304403f92788f621a0f6d838'
NATIVE_PATH='sdk_bridge_native_audit_v1/audit_native_v2.py'
NATIVE_SHA='ddb1ff522ca711f5b6e58cf7127d27350c8c3be949365cd9863914359a3c7391'


def need(ok,message):
    if not bool(ok):raise ValueError(message)


def adapted_source(raw):
    need(hashlib.sha256(raw).hexdigest()==V2_SHA,'Exact preserved descriptive v2 reader')
    before=("fixed['"+OLD_NATIVE_PATH+"']").encode()
    after=("fixed['"+NATIVE_PATH+"']").encode()
    need(raw.count(before)==1 and raw.count(after)==0,'Unique native producer lookup adaptation')
    return raw.replace(before,after)


def load_v2():
    need(V2_PATH.is_file() and not V2_PATH.is_symlink(),'Regular preserved comparison reader')
    before=V2_PATH.stat();need(before.st_size<=64*1024**2,'Bounded reader source')
    raw=V2_PATH.read_bytes();after=V2_PATH.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Stable preserved reader')
    module=types.ModuleType('preserved_sdk_descriptive_v2_for_v3')
    module.__file__=str(Path(__file__).resolve())
    exec(compile(adapted_source(raw),str(V2_PATH),'exec'),module.__dict__)
    pins=dict(module.c.PINS)
    need(pins.pop(OLD_NATIVE_PATH)==OLD_NATIVE_SHA and NATIVE_PATH not in pins,'Exact original native producer pin')
    pins[NATIVE_PATH]=NATIVE_SHA
    module.c.PINS=pins
    # Read-only producer authentication now and again in the inherited run.
    module.c.read(module.c.W/NATIVE_PATH,NATIVE_SHA,{})
    return module


base=load_v2()
c=base.c
PASS=base.PASS
classify=base.classify
validate_quality=base.validate_quality
descriptive_comparisons=base.descriptive_comparisons
run=base.run


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('sdk-release','sdk-release-sha256','sdk-runtime-root','sdk-quality','sdk-quality-sha256','output'):
        parser.add_argument('--'+name,required=True)
    run(parser.parse_args())
