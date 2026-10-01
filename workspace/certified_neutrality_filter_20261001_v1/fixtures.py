"""Outcome-independent prospective synthetic vector generator."""
import random
import numpy as np
LENGTHS=(1,2,3,4,7,8,15,16,31,32,105,257,960,1024,2999,3000)
FAMILIES=('arbitrary','cancellation','nonnegative','subnormal','boundary')
SEED=202610010601
def generate():
    rng=random.Random(SEED)
    def finite():
        b=rng.getrandbits(32)
        return b^(1<<23) if (b&0x7f800000)==0x7f800000 else b
    for family in FAMILIES:
        for n in LENGTHS:
            for rep in range(8):
                if family=='arbitrary':bs=[finite() for _ in range(n)]
                elif family=='nonnegative':bs=[finite()&0x7fffffff for _ in range(n)]
                elif family=='subnormal':bs=[rng.randrange(1<<23)|(rng.randrange(2)<<31) for _ in range(n)]
                elif family=='cancellation':
                    bs=[]
                    for _ in range(n//2):b=finite();bs.extend((b,b^0x80000000))
                    if n&1:bs.append(0)
                    rng.shuffle(bs)
                else:
                    if n==1:bs=[0x3f800000]
                    elif n==2:bs=[0x3f800000,0xbf800000]
                    else:
                        e=rng.randrange(-100,101);big=np.float32(2.**e);small=np.float32(2.**(e-24));neg=-np.nextafter(big,np.float32(0),dtype=np.float32)
                        bs=list(map(int,np.asarray([big,small,neg],dtype=np.float32).view(np.uint32)))
                        if n>=4:bs.append((0,1,0x80000001)[rep%3])
                        bs += [0]*(n-len(bs));rng.shuffle(bs)
                q=np.asarray(bs,dtype=np.uint32).view(np.float32)
                yield dict(id=f'{family}-n{n}-r{rep}',family=family,n=n,rep=rep),q
