"""Synthetic original-ID tie and coefficient transpose qualification."""
import time
from pathlib import Path
import numpy as np
from scipy import sparse
import candidate as c
from common import HERE,save,sha,need

def main():
    start=time.monotonic()
    def guard():need(time.monotonic()-start<20,'Synthetic builder bound')
    c.builder.guard=guard
    n=35;h=sparse.csr_matrix(np.ones((n,n),np.float64)+np.eye(n)*40)
    for ids in (np.arange(n),np.arange(n)[::-1]):
        graph=c.builder.mutual_pattern(h,ids,31)
        choices=[set(sorted([j for j in range(n) if j!=i],key=lambda j:ids[j])[:31]) for i in range(n)]
        expected=np.asarray([[int(j in choices[i] and i in choices[j]) for j in range(n)] for i in range(n)],np.int8)
        need(np.array_equal(graph.toarray(),expected),'Original-ID tie ordering before mutual pruning')
        _,_,G,_,_=c.builder.build_factor(h,graph)
        GT=G.T.tocsr();GT.sort_indices()
        need(np.array_equal(GT.toarray().view('u4'),G.toarray().T.copy().view('u4')),'Exact coefficient-bit transpose')
    save(HERE/'builder-tests-v1.json',dict(status='PASS_SYNTHETIC_BUILDER_TESTS',tests=['original_id_tie_identity_and_reverse','mutual_degree31','coefficient_bit_transpose'],real_inputs_read=False,sources={n:sha(HERE/n) for n in ('candidate.py','builder_tests.py','common.py')},builder_sha256=sha(c.OLD/'fsai_screen_v1/screen.py')))
    print('PASS_SYNTHETIC_BUILDER_TESTS')

if __name__=='__main__':main()
