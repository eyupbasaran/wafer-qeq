"""Independent finite phase-path accounting, not a solver or native emulator."""
def path(updates,checkpoints,zero=False):
    if zero:
        if updates!=0 or checkpoints!=[0]:raise ValueError('Exact zero path')
        phases=[100,0,1,2,3,27,20,21,31,22,23,24,25,26,28]
        return dict(phases=phases,H=1,preconditioners=0,divisions_min=6,divisions_max=6,sqrts=2)
    if not 1<=updates<=200 or sorted(set(checkpoints))!=checkpoints or not checkpoints or checkpoints[-1]!=updates:
        raise ValueError('Closed completed checkpoint sequence')
    if any(k not in checkpoints for k in range(16,updates+1,16)):raise ValueError('Periodic checkpoints retained')
    phases=[100,0,1,2,3,4,5,13];prec=1;h=0;divisions=3;sqrts=1
    # Initial P2:2 divisions; initial preconditioning:1 division.
    restart=True
    for step in range(1,updates+1):
        if not restart:divisions+=1 # beta
        phases.extend([30,8]);h+=1;divisions+=1 # alpha
        phases.extend([4,5,13]);prec+=1;divisions+=2;sqrts+=1 # constraint + recursive eta
        if step in checkpoints:
            phases.extend([20,21,31,22,23,24,25,26,28]);h+=1;divisions+=5;sqrts+=1
            if step<updates:phases.extend([4,5,13]);prec+=1;divisions+=1
            restart=True
        else:restart=False
    return dict(phases=phases,H=h,preconditioners=prec,divisions_min=divisions,
        divisions_max=divisions+len(checkpoints),sqrts=sqrts)
