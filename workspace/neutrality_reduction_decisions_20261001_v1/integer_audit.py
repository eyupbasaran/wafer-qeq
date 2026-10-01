"""Independent integer emulation of binary32, no production reducer imports."""
import struct
from fractions import Fraction
INF=0x7f800000; SIGN=0x80000000
def unit(b):
    e=(b>>23)&255;m=b&0x7fffff
    if e==255:raise FloatingPointError('nonfinite')
    u=m if e==0 else ((1<<23)|m)<<(e-1)
    return -u if b&SIGN else u
def nearest(n,d):
    a,r=divmod(n,d)
    return a+int(2*r>d or (2*r==d and a&1))
def encode(u,negative_zero=False):
    s=SIGN if u<0 or (u==0 and negative_zero) else 0;a=abs(u)
    if a<(1<<23):return s|a
    shift=max(0,a.bit_length()-24);m=nearest(a,1<<shift)
    if m==1<<24:m>>=1;shift+=1
    e=shift+1
    if e>=255:raise FloatingPointError('overflow')
    return s|(e<<23)|(m-(1<<23))
def add(a,b):return encode(unit(a)+unit(b),a==SIGN and b==SIGN)
def sub(a,b):return add(a,b^SIGN)
def ratio(n,d):
    if d==0:
        if n:raise FloatingPointError('zero denominator')
        return 0
    assert n>=0 and d>0
    if n==0:return 0
    k=n.bit_length()-d.bit_length()
    if (n<d<<k) if k>=0 else (n<<(-k)<d):k-=1
    shift=max(0,k+126);scale=149-shift
    m=nearest(n<<scale,d) if scale>=0 else nearest(n,d<<(-scale))
    return encode(m<<shift)
def reduce(bs,policy):
    if policy=='pairwise32':
        a=list(bs)+[0]*((1<<(len(bs)-1).bit_length())-len(bs))
        while len(a)>1:a=[add(a[i],a[i+1]) for i in range(0,len(a),2)]
        return a[0]
    s=c=0
    for x in bs:
        if policy=='serial32':s=add(s,x)
        else:y=sub(x,c);t=add(s,y);c=sub(sub(t,s),y);s=t
    return s
def oracle(bs):
    xs=[unit(b) for b in bs];s=sum(xs);l=sum(map(abs,xs))
    return dict(accepted=abs(s)*2**24<=l,sum_units=str(s),l1_units=str(l),margin_units=str(l-abs(s)*2**24))
def check(bs,policy,result):
    finite=all((b&INF)!=INF for b in bs)
    if not finite:
        assert result==dict(status='INVALID',accepted=False,reason='nonfinite_input');return
    truth=oracle(bs);s=int(truth['sum_units']);l=int(truth['l1_units'])
    if policy=='rational':
        expected=dict(status='FINITE',accepted=truth['accepted'],sum_rational=str(Fraction(s,1<<149)),l1_rational=str(Fraction(l,1<<149)))
    elif policy=='fsum64':
        sf=float(Fraction(s,1<<149));lf=float(Fraction(l,1<<149))
        rf=float(Fraction.from_float(abs(sf))/Fraction.from_float(lf)) if lf else 0.
        expected=dict(status='FINITE',accepted=rf<=2**-24,sum_hex=sf.hex(),l1_hex=lf.hex(),ratio_hex=rf.hex())
    elif policy=='numpy32':
        # Reduction order opaque. Validate finite state/ratio, not the sum itself.
        if result['status']=='INVALID':assert not result['accepted'];return
        sb=result['sum_bits'];lb=result['l1_bits'];rb=ratio(abs(unit(sb)),unit(lb))
        expected=dict(status='FINITE',accepted=rb<=0x33800000,sum_bits=sb,l1_bits=lb,ratio_bits=rb)
    else:
        try:
            sb=reduce(bs,policy);lb=reduce([b&~SIGN for b in bs],policy);rb=ratio(abs(unit(sb)),unit(lb))
            expected=dict(status='FINITE',accepted=rb<=0x33800000,sum_bits=sb,l1_bits=lb,ratio_bits=rb)
        except FloatingPointError:expected=dict(status='INVALID',accepted=False,reason='nonfinite_intermediate')
    assert result==expected,(policy,result,expected)
