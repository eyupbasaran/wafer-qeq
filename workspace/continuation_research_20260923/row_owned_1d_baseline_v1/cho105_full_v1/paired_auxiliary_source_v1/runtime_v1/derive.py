"""Narrow source-only reuse of qualified CHO full-solver driver/raw capture."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'runtime_tools/abi6'
PINS={'driver.py':'7074c69873b049f56addad3773b5b5efd762a1c78ac40afb9ff2ed97eaf75248',
      'check_session.py':'bd74cf9272997ef7411dc231f85c99545fc19144bb002ac4e115e0e534d3f717'}
def need(v,s):
    if not v:raise ValueError(s)
def once(s,a,b):need(s.count(a)==1,'Exact driver anchor '+a[:70]);return s.replace(a,b,1)
def original(n):
    raw=(OLD/n).read_bytes();need(hashlib.sha256(raw).hexdigest()==PINS[n],'Pinned original '+n);return raw
def outputs():
    made={}
    for n in PINS:
        s=original(n).decode().replace('ABI6','ABI8').replace('pilot_input_bits','aux_input_bits').replace('pilot_abi=6','pilot_abi=8')
        if n=='driver.py':
            s=once(s,"COMPILE_STATUS='PASS_COMPILED_CHO105_ABI8_FULL_SOLVER'","COMPILE_STATUS='PASS_COMPILED_CHO105_PAIRED_AUXILIARY'")
            a="candidate['schema']=='cho105-full-frame0-ABI8-source-v1' and candidate['parameters']==c.PARAMS\n        and candidate['abi_version']==6 and candidate['epoch_range']==[1,400]\n        and candidate['external_starts_max']==1 and candidate['period']==16"
            b="candidate['schema']=='cho105-cold-paired-auxiliary-source-v2' and candidate['params']==c.PARAMS\n        and candidate['abi_version']==8 and candidate['entrypoints']==['start']\n        and candidate['max_H_traversals']==825 and candidate['max_updates_per_RHS']==400\n        and candidate['max_correction_rounds']==8 and candidate['max_guarded_SUM_calls']==4096\n        and candidate['final_online_eta']==5e-7 and candidate['final_neutrality']==2**-24"
            s=once(s,a,b)
            s=once(s,'One cold ABI8 solve;','One cold uncentered paired auxiliary ABI8 solve;')
            s=s.replace('Frozen full P2 source candidate','Frozen paired auxiliary source candidate').replace('Full P2 cold-source ABI','Paired auxiliary cold-source ABI')
            s=once(s,"timing_scope='pilot root before startup reductions to terminal consensus callback; transfer/load excluded'", "timing_scope='aux root before startup collective to terminal consensus callback; local initialization and transfers/load excluded'")
        else:
            s=once(s,'Closed 27-record','Closed 32-record')
            s=once(s,'d2h_calls=27','d2h_calls=len(c.PLAN)')
            s=once(s,"len(records)==27,'27 raw records exactly'","len(records)==len(c.PLAN),'32 raw records exactly'")
        compile(s,n,'exec');made[n]=s.encode()
    return made
def generate():
    out=outputs();need(not any((HERE/n).exists() for n in (*out,'changes.diff')),'Exclusive source generation')
    for n,b in out.items():
        with (HERE/n).open('xb') as f:f.write(b)
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),b.decode().splitlines(True),fromfile='ABI6/'+n,tofile='ABI8/'+n)) for n,b in out.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    print(json.dumps({n:hashlib.sha256(b).hexdigest() for n,b in out.items()},indent=2))
if __name__=='__main__':generate()
