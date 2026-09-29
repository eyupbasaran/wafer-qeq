"""Materialize local source-only compact runtime tools; never prepare or launch an operation."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'exact_gather_runtime_tools_v1'
PINS={
 'contract.py':'1978177835b3e6c5b39a8758ce5ca7edaf892c927bcfcb2ae6aa1c0e03373ef5',
 'driver.py':'baaa24cfd2fc44e2ead34d9a0edf6f122ac100ddf36e1f22c0a8742eaed041be',
 'check_session.py':'29ccc500046ee7c4c4b1667013f54adacffca7d1a32b99300dcf8ebd73e7d83e',
 'compile_admission.py':'e5a39eb6b85ecc3b6ce7750cfafe3c3d63a3dbeb587f12740ca0785b217321a5',
 'audit.py':'e4f2509e74fac51955a05945b1a0783fc56c1bf127e687dbcf227d884867f574',
 'test_driver.py':'a6751d189217efcf266ccf5f68133433f02ab0a03126fe530efa0b5b458c5ec9',
}
OLD_SHA='efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580'
NEW_SHA='cbc3c64b1a156761974d2a7e106a47296753a2a11e21b404c085317fb84b0208'

def parent(name):
    raw=(PARENT/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[name]:raise ValueError('Pinned parent '+name)
    return raw

def replace(text,old,new):
    if text.count(old)!=1:raise ValueError('One exact source anchor: '+old)
    return text.replace(old,new)

def outputs():
    out={}
    for name in PINS:
        raw=parent(name)
        if name=='audit.py':out[name]=raw;continue
        t=raw.decode().replace('\r\n','\n')
        if name=='contract.py':
            t=replace(t,OLD_SHA,NEW_SHA)
            t=replace(t,'SAMPLES=((0,0),(39,0),(0,24),(39,24),(19,12),(20,12),(9,6),(30,18))','SAMPLES=((39,24),)')
            t=replace(t,'Closed 26-read capture inventory','Closed 19-read capture inventory')
        elif name=='driver.py':
            for a,b in [('accuracy-only 1D session','compact one-replica accuracy-only 1D session'),
                ('row-owned1d-exact-gather-operator-source-v1','row-owned1d-exact-gather-chunked-product-operator-source-v1'),
                ('PASS_COMPILED_ROW_OWNED1D_EXACT_GATHER_OPERATOR','PASS_COMPILED_ROW_OWNED1D_CHUNKED_PRODUCT_OPERATOR'),
                ('len(records)==26','len(records)==19'),('planned_d2h_wire_bytes=636000','planned_d2h_wire_bytes=552000')]:t=replace(t,a,b)
        elif name=='check_session.py':
            for a,b in [('all 26 raw readbacks','all 19 raw readbacks'),('planned_d2h_wire_bytes=636000','planned_d2h_wire_bytes=552000'),
                ('d2h_calls=26','d2h_calls=19'),("['d2h']*19","['d2h']*12"),
                ("len(records)==26,'26 raw records exactly'","len(records)==19,'19 raw records exactly'"),
                ('raw_wire_records=26','raw_wire_records=19')]:t=replace(t,a,b)
        elif name=='compile_admission.py':
            for a,b in [("'exact_gather_compile_v1'","'chunked_product_recovery_compile_v1'"),(OLD_SHA,NEW_SHA),
                ('qeq-row-owned1d-exact-gather-compile-v1-20260923','qeq-row-owned1d-chunked-product-recovery-compile-v1-20260923'),
                ('/home/ubuntu/qeq-row-owned1d-exact-gather-20260923-compile-v1','/home/ubuntu/qeq-row-owned1d-chunked-product-recovery-20260923-compile-v1'),
                ('PASS_COMPILED_ROW_OWNED1D_EXACT_GATHER_OPERATOR','PASS_COMPILED_ROW_OWNED1D_CHUNKED_PRODUCT_OPERATOR'),
                ('Explicit actual completed exact-gather receipt required','Explicit actual completed chunked-product receipt required')]:t=replace(t,a,b)
        elif name=='test_driver.py':
            for a,b in [('len(c.PLAN),26','len(c.PLAN),19'),('),636000', '),552000'),
                ('len(set(c.SAMPLES)),8','len(set(c.SAMPLES)),1'),('final_global_q_19_12','final_global_q_39_24'),
                ("proof['raw_wire_records'],26","proof['raw_wire_records'],19")]:t=replace(t,a,b)
        out[name]=t.encode()
    return out

def materialize():
    out=outputs()
    for name in (*out,'changes.diff','derivation.json'):
        if (HERE/name).exists():raise ValueError('No clobber: '+name)
    diff=''.join(''.join(difflib.unified_diff(parent(n).decode().splitlines(True),b.decode().splitlines(True),
        fromfile='parent/'+n,tofile='compact/'+n)) for n,b in out.items())
    for name,raw in out.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    with (HERE/'changes.diff').open('x',encoding='utf8',newline='\n') as f:f.write(diff)
    manifest=dict(status='SOURCE_PREVIEW_ONLY',candidate_manifest_sha256=NEW_SHA,
        parent_sources=PINS,files={n:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()) for n,b in out.items()},
        operational_controls_generated=False,compile_receipt=None,runtime_bound_selected=None,
        new_scientific_runs=0,remote_connections=0)
    with (HERE/'derivation.json').open('x',encoding='utf8') as f:json.dump(manifest,f,indent=2)
    print(json.dumps(manifest,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--materialize-source-only',action='store_true',required=True)
    p.parse_args();materialize()
