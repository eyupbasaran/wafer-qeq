"""New fixed-seed five-family regression plus exponent-guard transitions."""
import random
from common import OLD,load,np
SEED=202610010742
def generate():
    source=load('lattice_new_synthetic_generator',OLD/'fixtures.py');source.SEED=SEED
    for meta,q in source.generate():yield dict(meta,id='new-'+meta['id']),q
    rng=random.Random(SEED+1)
    for n in source.LENGTHS:
        for rep,offset in enumerate((-2,-1,0,1,2,3,5,9)):
            emax=160;span=29-(n-1).bit_length()+offset;emin=emax-span
            bs=[]
            for i in range(n):
                e=emax if i==0 else emin if i==1 else rng.randrange(emin,emax+1)
                bs.append((rng.randrange(2)<<31)|(e<<23)|rng.randrange(1<<23))
            q=np.asarray(bs,dtype=np.uint32).view(np.float32)
            yield dict(id=f'transition-n{n}-r{rep}',family='lattice-transition',n=n,rep=rep,offset=offset),q
