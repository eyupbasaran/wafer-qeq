"""Override checkpoint Hproduct only; ordinary CSR Krylov and recurrence stay unchanged."""
import numpy as np
ARMS=('naive','neumaier')

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def make_ops(base,model_apply,arm,guard):
    need(arm in ARMS,'Frozen two-case checkpoint policy')
    class FullRowOps(base):
        def Hproduct(self,v,purpose):
            need(purpose in ('krylov','checkpoint'),'Exact H purpose');guard()
            if purpose=='krylov':
                answer=base.Hproduct(self,v,purpose);guard();return answer
            need(v.dtype==np.float32 and v.shape==(self.H.shape[0],),'Complete FP32 checkpoint input')
            self.count['H32_checkpoint']+=1
            self.count['coefficient_multiplications_checkpoint']+=int(self.H.nnz)
            self.count['fullrow_model_calls_requested']+=1
            if not hasattr(self,'fullrow_model_calls'):self.fullrow_model_calls=[]
            record=dict(index=len(self.fullrow_model_calls)+1,purpose='checkpoint',arm=arm,
                accumulation_order='increasing_column',owner_merge=False,completed=False)
            self.fullrow_model_calls.append(record)
            answer,counts=model_apply(self.H,v,arm)
            need(answer.dtype==np.float32 and answer.shape==v.shape,'Complete FP32 checkpoint output')
            need(counts.dtype==np.int32 and counts.shape==v.shape and np.array_equal(counts,np.diff(self.H.indptr)),
                'Exact per-row coefficient census')
            terms=int(counts.sum());need(terms==self.H.nnz,'All coefficients counted exactly once')
            record.update(completed=True,coefficient_terms=terms,rows_completed=int(v.size))
            self.count['fullrow_model_calls_completed']+=1
            self.count['fullrow_'+arm+'_products_checkpoint']+=1
            self.count['fullrow_'+arm+'_terms_checkpoint']+=terms
            self.count['fullrow_rows_completed_checkpoint']+=int(v.size)
            guard();return answer
    return FullRowOps
