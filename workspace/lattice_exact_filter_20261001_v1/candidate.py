"""Conservative exponent-span proof, otherwise the unchanged interval filter."""
from common import OLD,load,np
old=load('lattice_preserved_interval',OLD/'candidate.py')
def evaluate(q):
    if not old.domain(q):return dict(status='REFUSED',reason='domain',accepted=False,branch='refused'),{}
    bits=q.view(np.uint32);fields=(bits>>23)&np.uint32(255)
    if np.any(fields==255):return dict(status='REFUSED',reason='nonfinite',accepted=False,branch='refused'),{}
    nz=(bits&np.uint32(0x7fffffff))!=0
    if not np.any(nz):return dict(status='FINITE',accepted=True,branch='zero'),{}
    selected=fields[nz];emin=int(selected.min());emax=int(selected.max());shift=max(emin-1,0)
    ceil_log2=(len(q)-1).bit_length();width=23+emax-shift+ceil_log2
    guard=dict(n=len(q),minimum_field=emin,maximum_field=emax,quantum_exponent=shift-149,ceil_log2_n=ceil_log2,integer_width_bound=width)
    if width<=53:
        x=q.astype(np.float64);s=np.sum(x,dtype=np.float64);l=np.sum(np.abs(x),dtype=np.float64);threshold=np.ldexp(l,-24)
        accepted=bool(abs(s)<=threshold)
        return dict(status='FINITE',accepted=accepted,branch='exact_fp64_accept' if accepted else 'exact_fp64_reject',guard=guard),dict(totals=np.asarray([s,l,threshold],dtype=np.float64))
    r,t=old.evaluate(q)
    return dict(status=r['status'],accepted=r['accepted'],branch='preserved_interval',guard=guard,interval_result=r),t
