"""Ten-word host streaming-tree model; no native or full-solver prediction."""
import hashlib
import importlib.util
from pathlib import Path
import numpy as np

PARENT=Path(__file__).resolve().parent.parent/'pairwise_exact_full_source_v1/model.py'
PARENT_SHA='5d9d7621258a0f8a9607c9087a3b3f12519eabbd059d01301f39eeea6bdebd9d'
raw=PARENT.read_bytes()
if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned prior512-word model')
spec=importlib.util.spec_from_file_location('preserved_pairtree512_model',PARENT)
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
need,regular,product,add,F=old.need,old.regular,old.product,old.add,np.float32


def row(a,b,stack=None):
    a=np.asarray(a);b=np.asarray(b)
    need(a.dtype==b.dtype==np.dtype('f4') and a.ndim==1 and a.shape==b.shape,'Exact FP32 row input')
    regular(a);regular(b);terms=len(a);need(terms<=512,'At most512 terms')
    if stack is None:stack=np.empty(10,dtype=F)
    need(stack.dtype==np.dtype('f4') and stack.shape==(10,),'Reusable10FP32 stack')
    stack[:]=F(0)
    leaves=1;root=0
    while leaves<terms:leaves*=2;root+=1
    adds=0;highest=0
    for j in range(leaves):
        carry=product(a[j],b[j]) if j<terms else F(0)
        occupied=j;level=0
        while occupied&1:
            need(level<9,'At most nine pending subtree merges')
            carry=add(stack[level],carry)
            occupied//=2;level+=1;adds+=1
        need(level<10,'Bounded root stack slot')
        stack[level]=carry;highest=max(highest,level)
    return stack[root],dict(terms=terms,leaves=leaves,padding=leaves-terms,additions=adds,
        highest_stack_index=highest,stack_f32_elements=10)
