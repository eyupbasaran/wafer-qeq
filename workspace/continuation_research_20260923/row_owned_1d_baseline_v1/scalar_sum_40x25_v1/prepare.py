"""Exclusive local source/host-fixture freeze. Never invokes SDK or compiler."""
import argparse
import io
import json
from pathlib import Path
import contract as c
import numpy as np

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'strict_full_progress_source_v1/candidate-v1'
PARENT_SHA='2ede9d492115489fcdb305f2d231a308eccaf02d67f3a30dae22aa93824a7681'
PINS={'third_party/cerebras_allreduce/pe.csl':'9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3',
      'third_party/cerebras_allreduce/layout.csl':'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'}
ORACLE=HERE.parents[1]/'resident_compensated_probe_v1/driver_tools/native_reduce_model.py'


def packet():
    c.need(c.identity((PARENT/'manifest.json').read_bytes())['sha256']==PARENT_SHA,'Exact current full-solver source context')
    sources={name:(HERE/name).read_bytes() for name in ('kernel.csl','layout.csl')}
    for name,pin in PINS.items():
        raw=(PARENT/'source'/name).read_bytes();c.need(c.identity(raw)['sha256']==pin,'Unchanged SDK collective '+name);sources[name]=raw
    raw=ORACLE.read_bytes();c.need(c.identity(raw)['sha256']==c.ORACLE_SHA,'Pinned exact binary32 oracle')
    fixture=io.BytesIO();np.savez_compressed(fixture,input_bits=c.fixture())
    files={'source/'+name:raw for name,raw in sources.items()}
    files.update({'native_reduce_model.py':raw,'inputs.npz':fixture.getvalue()})
    for name in ('driver.py','contract.py'):files[name]=(HERE/name).read_bytes()
    manifest=dict(schema='scalar-sum-40x25-source-v1',status='PASS_LOCAL_SOURCE_ONLY',parameters=dict(pcols=40,prows=25),
        sources={name:c.identity(raw) for name,raw in sources.items()},source_parent_manifest_sha256=PARENT_SHA,
        sequence=c.SEQUENCE,library_pins=PINS,oracle_sha256=c.ORACLE_SHA,
        host_files={name:c.identity(raw) for name,raw in files.items() if not name.startswith('source/')},
        generator=c.identity(Path(__file__).read_bytes()),tests=c.identity((HERE/'test_control.py').read_bytes()),
        compiler_invocations=0,runtime_sessions=0,native_fit_proven=False,QEq_speedup_claimed=False,
        body_collectives=12,total_collectives=37,warmup_count=3,timed_count=9,
        root=[39,24],physical_hardware=False,readback_calls=13,body_timer='root pre-call to root local callback; not all-PE completion barrier',
        wrapper_timer='root before READY broadcast to before DONE broadcast; no subtraction')
    files['manifest.json']=(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode()
    return files


def main():
    p=argparse.ArgumentParser();p.add_argument('--freeze',required=True,action='store_true');p.parse_args()
    result=json.loads((HERE/'tests-v2/result.json').read_text())
    c.need(result['passed'] is True and result['known_terminated'] is True and result['returncode']==0 and result['failure'] is None,'Bounded tests passed')
    out=HERE/'candidate-v1';c.need(not out.exists(),'No clobber source freeze');files=packet();out.mkdir()
    for name,raw in files.items():
        path=out/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream:stream.write(raw)
    c.need(all((out/n).read_bytes()==v for n,v in files.items()),'Saved candidate identities')
    print(json.dumps(dict(status='PASS_SOURCE_FREEZE_ONLY',manifest=c.identity(files['manifest.json']),files=len(files))))


if __name__=='__main__':main()
