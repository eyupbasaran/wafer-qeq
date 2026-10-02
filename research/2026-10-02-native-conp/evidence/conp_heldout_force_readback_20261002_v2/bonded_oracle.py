"""Independent harmonic bond/angle force evaluation from data topology."""
import math
from pathlib import Path

def section(lines,name):
    start=lines.index(name)+2;out=[]
    for line in lines[start:]:
        if not line.strip():break
        out.append(list(map(int,line.split())))
    return out
def forces(data,input_path,rows,boundary):
    lines=Path(data).read_text().splitlines();bounds=[]
    for axis in 'xyz':
        s=next(x.split() for x in lines if x.endswith(axis+'lo '+axis+'hi'));bounds.append(float(s[1])-float(s[0]))
    bonds=section(lines,'Bonds');angles=section(lines,'Angles')
    params=[x.split() for x in Path(input_path).read_text().splitlines()]
    bc={int(x[1]):tuple(map(float,x[2:])) for x in params if x and x[0]=='bond_coeff'}
    ac={int(x[1]):tuple(map(float,x[2:])) for x in params if x and x[0]=='angle_coeff'}
    result={i:[0.0,0.0,0.0] for i in rows}
    def delta(i,j):
        out=[a-b for a,b in zip(rows[i]['xyz'],rows[j]['xyz'])]
        for n,L in enumerate(bounds):
            if boundary.split()[n]=='p':
                if out[n]>.5*L:out[n]-=L
                elif out[n]<-.5*L:out[n]+=L
        return out
    for _,typ,i,j in bonds:
        K,r0=bc[typ];d=delta(i,j);r=math.sqrt(sum(x*x for x in d));assert r>0
        f=-2.0*(K*(r-r0))/r
        for n in range(3):result[i][n]+=d[n]*f;result[j][n]-=d[n]*f
    for _,typ,i,j,k in angles:
        K,degree=ac[typ];theta0=degree/180.0*math.pi
        a=delta(i,j);b=delta(k,j);aa=sum(x*x for x in a);bb=sum(x*x for x in b)
        ra,rb=math.sqrt(aa),math.sqrt(bb);c=max(-1.,min(1.,sum(x*y for x,y in zip(a,b))/(ra*rb)))
        s=1.0/max(.001,math.sqrt(1.-c*c));v=-2.0*(K*(math.acos(c)-theta0))*s
        a11=v*c/aa;a12=-v/(ra*rb);a22=v*c/bb
        for n in range(3):
            f1=a11*a[n]+a12*b[n];f3=a22*b[n]+a12*a[n]
            result[i][n]+=f1;result[j][n]-=f1+f3;result[k][n]+=f3
    return result,{'bonds':len(bonds),'angles':len(angles)}
