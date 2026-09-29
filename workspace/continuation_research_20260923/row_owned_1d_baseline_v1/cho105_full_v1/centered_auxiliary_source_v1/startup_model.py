"""Only the existing startup projection/cache; no H product or solver trajectory."""
import hashlib
import importlib.util
from pathlib import Path
import numpy as np

SUM_PATH=Path(__file__).resolve().parent.parent/'source_tools/native_sum.py'
SUM_SHA='c045bd0d482ff8957d796502733ae3265bac0fdcf4bf77d616d8858d453eeae0'


def load_sum():
    if hashlib.sha256(SUM_PATH.read_bytes()).hexdigest()!=SUM_SHA:
        raise ValueError('Pinned 7x5/L3 reduction association')
    spec=importlib.util.spec_from_file_location('centered_startup_sum',SUM_PATH)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m


def neg(values):
    a=np.asarray(values,dtype='f4')
    return np.bitwise_xor(a.view('u4'),np.uint32(0x80000000)).view('f4')


def startup(chi):
    m=load_sum();chi=m.regular(chi)
    if chi.shape!=(105,):raise ValueError('Fixed complete CHO105 input')
    original=chi.copy()
    total=m.sum_rows(chi)
    mean=m.regular(np.divide(total,np.float32(105),dtype='f4'))[()]
    g=m.regular(np.subtract(chi,mean,dtype='f4'))
    cache=g.copy()  # phase 0, before second projection, no alias with aux_g
    second_total=m.sum_rows(g)
    second_mean=m.regular(np.divide(second_total,np.float32(105),dtype='f4'))[()]
    g=m.regular(np.subtract(g,second_mean,dtype='f4'))
    return dict(original=original,center_sum=total,center=mean,centered_chi=cache,
                den_rhs=neg(g),rhs_s=neg(cache),rhs_t=np.full(105,-1,dtype='f4'),
                second_total=second_total,second_mean=second_mean)


def fresh_rhs(cache,lane,h_value):
    m=load_sum();cache=m.regular(cache);h_value=m.regular(h_value)
    if lane not in (0,1) or cache.shape!=(105,) or h_value.shape!=(105,):
        raise ValueError('Valid fixed lane/refinement shape')
    rhs=neg(cache) if lane==0 else np.full(105,-1,dtype='f4')
    return m.regular(np.subtract(rhs,h_value,dtype='f4'))
