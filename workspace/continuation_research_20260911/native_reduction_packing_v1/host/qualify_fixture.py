"""Independent integer-sum qualification of the frozen tiny input fixture."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'review'))
from binary32 import fold_seeded, literal
from reduction_oracle import native_sum_bits

def main():
    meta=json.loads((ROOT/'host/evidence-v1/manifest.json').read_bytes())
    raw=(ROOT/'host/evidence-v1/arrays.npz').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=meta['arrays_sha256']:raise ValueError('Fixture identity')
    with np.load(ROOT/'host/evidence-v1/arrays.npz',allow_pickle=False) as z:a={n:z[n].copy() for n in z.files}
    local=np.zeros((8,8,3),dtype='u4')
    for y in range(8):
        for x in range(8):
            ids=range(24*y+3*x,24*y+3*x+3)
            q=[int(a['source_charge_bits'][i]) for i in ids]
            residual=[literal(((i%17)-8)*2**-12) for i in ids]
            if residual!=[int(a['synthetic_residual_bits'][i]) for i in ids]:raise ValueError('Residual literal')
            # Squares are small integer * power-of-two, exactly representable.
            squares=[literal(((i%17)-8)**2*2**-24) for i in ids]
            local[y,x]=[fold_seeded([0]+squares),fold_seeded([0]+q),fold_seeded([0]+[v&0x7fffffff for v in q])]
    if not np.array_equal(local,a['input_checkpoint_like']):raise ValueError('Independent local contribution construction')
    results={}
    for case in ('checkpoint_like','association_probe','zero'):
        got=native_sum_bits(a['input_'+case])
        if not np.array_equal(got['result_bits'],a['expected_'+case]):raise ValueError('Exact association '+case)
        results[case]=got['result_bits'].tolist()
    result=dict(status='PASS_INDEPENDENT_FROZEN_REDUCTION_FIXTURE',expected_words=results,
        local_PE_contribution_checks=192,global_lane_checks=9,device_runs=0,
        manifest_sha256=hashlib.sha256((ROOT/'host/evidence-v1/manifest.json').read_bytes()).hexdigest(),
        qualifier_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with (ROOT/'host/qualification-v1.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
