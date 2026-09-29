"""Only replace Hproduct: both Hp and Hq use the pinned full-row Neumaier model."""
import numpy as np

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def make_ops(base,model_apply,arm,guard):
    need(arm=='neumaier','One fixed all-product arithmetic policy')
    class FullP2Ops(base):
        def Hproduct(self,v,purpose):
            need(purpose in ('krylov','checkpoint'),'Exact H purpose');guard()
            need(v.dtype==np.float32 and v.shape==(self.H.shape[0],),'Complete FP32 input')
            self.count['H32_'+purpose]+=1
            self.count['coefficient_multiplications_'+purpose]+=int(self.H.nnz)
            self.count['fullrow_model_calls_requested']+=1
            self.count['fullrow_model_calls_requested_'+purpose]+=1
            if not hasattr(self,'fullrow_model_calls'):self.fullrow_model_calls=[]
            record=dict(index=len(self.fullrow_model_calls)+1,purpose=purpose,arm=arm,
                accumulation_order='increasing_column',owner_merge=False,completed=False)
            self.fullrow_model_calls.append(record)
            answer,counts=model_apply(self.H,v,arm)
            need(answer.dtype==np.float32 and answer.shape==v.shape,'Complete FP32 H product')
            need(counts.dtype==np.int32 and counts.shape==v.shape and np.array_equal(counts,np.diff(self.H.indptr)),
                'Every row coefficient exactly once')
            terms=int(counts.sum());need(terms==self.H.nnz,'Complete coefficient census')
            record.update(completed=True,coefficient_terms=terms,rows_completed=int(v.size))
            self.count['fullrow_model_calls_completed']+=1
            self.count['fullrow_model_calls_completed_'+purpose]+=1
            self.count['fullrow_neumaier_products_'+purpose]+=1
            self.count['fullrow_neumaier_terms_'+purpose]+=terms
            self.count['fullrow_rows_completed_'+purpose]+=int(v.size)
            guard();return answer
    return FullP2Ops
