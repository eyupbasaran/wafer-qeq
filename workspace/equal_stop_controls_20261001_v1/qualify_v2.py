"""Fix the test's artificial stop-boundary alignment; solver source unchanged.

The first test stopped the new recurrence before the probe at update24, while
the old recurrence had already emitted beta24 before its next guard call.
Compare beta transitions with the same update ID (<24); keep all 24 q/r/p/Hp
updates exact. The failed first qualification and its source are preserved.
"""
from pathlib import Path
p=Path(__file__).with_name('qualify.py')
source=p.read_text()
before="    need(a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes(),'Extra failed probe non-mutating '+name)"
after="""    if name=='ordinary_beta':
        a=a[np.asarray(states[0]['trace']['ordinary_beta_step'])<24]
        b=b[np.asarray(states[1]['trace']['ordinary_beta_step'])<24]
    need(a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes(),'Extra failed probe non-mutating '+name)"""
assert source.count(before)==1
exec(compile(source.replace(before,after),str(p)+'-test-boundary-v2','exec'))
