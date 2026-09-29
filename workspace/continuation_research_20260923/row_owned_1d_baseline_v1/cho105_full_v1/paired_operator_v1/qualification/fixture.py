"""Prespecified input-only ABI7 fixture. Preparation is explicit and exclusive."""
import argparse,io,json
from pathlib import Path
import numpy as np
import contract as c
HERE=Path(__file__).resolve().parent
CANDIDATE=HERE.parent/'candidate-v1'
ARRAY_SHA='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'
def inputs():
    q=np.empty((8,5,7,6),dtype='u4');cfg=np.empty((8,5,7,3),dtype='u4');s=np.empty((8,5,7,2),dtype='u4')
    j=np.arange(105,dtype=np.int32)
    for i in range(8):
        mask=(3,2,1,3)[i%4];variant=0 if i%4 in (0,3) else i%4
        left=(((j*7+variant*3)%31)-15).astype('f4')/np.float32(16)
        right=(((j*11+variant*5)%29)-14).astype('f4')/np.float32(8)
        left[0]=np.float32(-0.0);right[104]=np.float32(-0.0)
        q[i]=np.concatenate((left.reshape(5,7,3).view('u4'),right.reshape(5,7,3).view('u4')),axis=2)
        for lane in range(2):
            if not mask&(1<<lane):q[i,:,:,3*lane:3*lane+3]=0x7fc0c0de
        cfg[i]=[i+1,i//4,mask]
        v=np.zeros((5,7,2),dtype='f4')
        # Source row order starts x6, then x0 and x1: the middle small term is lost.
        v[4,6,:]=[2**25,-2**25];v[4,0,:]=[1,-1];v[4,1,:]=[-2**25,2**25]
        v[0,0,:]=[np.float32(i+1)/8,np.float32(-(i+1))/16]
        if i%4==3:
            # A separate fixed mask3 input distinguishes column reduction order.
            v[:]=0;v[4,6,:]=[2**25,-2**25];v[0,6,:]=[1,-1];v[1,6,:]=[-2**25,2**25]
        if mask==1:v[:,:,1]=0
        if mask==2:v[:,:,0]=0
        s[i]=v.view('u4')
    return dict(input_bits=q,run_config=cfg,sum_input_bits=s)
def prospective():
    raw=c.read(CANDIDATE/'manifest.json',100000);c.need(c.identity(raw)['sha256']==c.CANDIDATE_SHA,'Frozen paired candidate')
    raw=c.read(CANDIDATE/'matrix-arrays.npz',100000);c.need(c.identity(raw)['sha256']==ARRAY_SHA,'Frozen complete CSR arrays')
    a=c.arrays(raw,c.CSR)
    for n in c.CSR:a[n]=a[n].reshape(5,7,c.ABI[n][0]).copy()
    a['csr_values']=a['csr_values'].view('u4');a.update(inputs());c.fixture_arrays(a)
    return a
def prepare(output):
    output=Path(output);a=prospective();output.mkdir(parents=False,exist_ok=False)
    with (output/'driver-inputs.npz').open('xb') as f:np.savez_compressed(f,**a)
    meta=dict(schema='cho105-paired-input-only-v1',candidate_manifest_sha256=c.CANDIDATE_SHA,H_calls=8,SUM_calls=8,
        expected_outputs_included=False,source_association_oracle_remote=False,
        archive=c.identity((output/'driver-inputs.npz').read_bytes()),array_sha256={n:c.identity(v.tobytes())['sha256'] for n,v in a.items()})
    with (output/'manifest.json').open('x') as f:json.dump(meta,f,indent=2,sort_keys=True)
    return meta
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();print(json.dumps(prepare(args.output)))
