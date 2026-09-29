"""Record exact final local source identities after bounded tests; no operations."""
import difflib,json
from pathlib import Path
import derive as d
import outer_derive as o
HERE=Path(__file__).resolve().parent
def main():
    result={};diff=''
    for abi in (5,6):
        expected=d.outputs(abi)|o.outputs(abi);result[abi]={}
        for name,raw in expected.items():
            d.need((HERE/f'abi{abi}'/name).read_bytes()==raw,'Exact generated final source')
            result[abi][name]=d.identity(raw)
            parent=(d.PARENT/name).read_bytes() if(d.PARENT/name).exists() else b''
            diff+=''.join(difflib.unified_diff(parent.decode().splitlines(True),raw.decode().splitlines(True),fromfile='qualified-parent/'+name,tofile=f'CHO105-ABI{abi}/'+name))
    tests={}
    for name in ('abi5-tests-v2','abi6-tests-v2','outer-tests-v1'):
        raw=(HERE/name/'result.json').read_bytes();r=json.loads(raw)
        d.need(r['passed'] is True and r['known_terminated'] is True and r['returncode']==0 and r['failure'] is None,'Passed bounded tests')
        tests[name]=d.identity(raw)
    with(HERE/'final-sources-v1.json').open('x') as f:json.dump(dict(status='PASS_LOCAL_SOURCE_AND_SYNTHETIC_TESTS_ONLY',sources=result,tests=tests,
        inputs=d.CANDIDATES,runtime_sessions=0,network_connections=0,operational_controls_generated=False),f,indent=2)
    with(HERE/'final-changes-v1.diff').open('x') as f:f.write(diff)
    print(json.dumps(dict(status='PASS_LOCAL_SOURCE_AND_SYNTHETIC_TESTS_ONLY',record=d.identity((HERE/'final-sources-v1.json').read_bytes()),tests=tests)))
if __name__=='__main__':main()
