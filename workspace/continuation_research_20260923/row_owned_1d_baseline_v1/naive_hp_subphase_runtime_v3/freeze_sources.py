"""Exclusive local source freeze; no operational controls or actual receipt."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
def identity(p):
    raw=p.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def main():
    target=HERE/'SOURCE_FREEZE.json'
    if target.exists():raise ValueError('Exclusive source freeze')
    files={}
    for dirname in ('naive_hp_subphase_compile_v3','naive_hp_subphase_runtime_v3'):
        for p in (BASE/dirname).rglob('*'):
            if p.is_symlink():raise ValueError('No links')
            rel=p.relative_to(BASE)
            if p.is_file() and 'freeze-capture-v1' not in rel.parts:files[rel.as_posix()]=identity(p)
    deps=['cho105_full_v1/runtime_tools/mock_remote_preflight.py',
        'naive_hp_subphase_runtime_v2/test_runtime.py','naive_hp_subphase_runtime_v2/test_outer.py',
        'naive_hp_subphase_runtime_v2/test_integration.py','naive_hp_subphase_runtime_v2/integration-tests-v2/result.json',
        'naive_hp_subphase_compile_v1/derive.py']
    files.update({n:identity(BASE/n) for n in deps})
    for name in ('naive_hp_subphase_compile_v3/tests-v2/result.json','naive_hp_subphase_runtime_v3/tests-v1/result.json',
        'naive_hp_subphase_runtime_v3/outer-tests-v1/result.json','naive_hp_subphase_runtime_v3/integration-tests-v1/result.json'):
        v=json.loads((BASE/name).read_bytes())
        if not (v['passed'] is True and v['known_terminated'] is True and v['returncode']==0 and v['failure'] is None):raise ValueError('Passing source tests')
    if (BASE/'naive_hp_subphase_compile_v3/control.py').exists() or (BASE/'naive_hp_subphase_runtime_control_v3').exists():raise ValueError('No operational controls at source freeze')
    result=dict(status='PASS_FROZEN_LOCAL_ADAPTER_SOURCES_ONLY',files=files,
        actual_predecessor_receipt_bound=False,operational_controls_generated=False,network_connections=0,
        future_predecessor='qeq-cho105-abi6-full-runtime-v3-20260923')
    with target.open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(dict(path=str(target),identity=identity(target),files=len(files))))
if __name__=='__main__':main()
