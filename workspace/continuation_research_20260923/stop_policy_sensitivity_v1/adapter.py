"""Override checkpoint Hproduct only; retain ordinary CSR Krylov products and recurrence."""
import numpy as np
ARMS=('naive','neumaier')
INTERLEAVES=('east_then_west','west_then_east')

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def make_ops(base,model_apply,arm,interleave,guard):
    need(arm in ARMS and interleave in INTERLEAVES,'Frozen four-case arithmetic policy')
    class OwnerFirstOps(base):
        def Hproduct(self,v,purpose):
            need(purpose in ('krylov','checkpoint'),'Exact H purpose');guard()
            if purpose=='krylov':
                answer=base.Hproduct(self,v,purpose);guard();return answer
            need(v.dtype==np.float32 and v.shape==(self.H.shape[0],),'Complete FP32 checkpoint input')
            self.count['H32_checkpoint']+=1
            self.count['coefficient_multiplications_checkpoint']+=int(self.H.nnz)
            self.count['owner_first_model_calls_requested']+=1
            if not hasattr(self,'owner_first_model_calls'):self.owner_first_model_calls=[]
            record=dict(index=len(self.owner_first_model_calls)+1,purpose='checkpoint',arm=arm,
                own='north',owner_interleave=interleave,completed=False)
            self.owner_first_model_calls.append(record)
            answer,counts,state=model_apply(self.H,v,arm,interleave)
            need(answer.dtype==np.float32 and answer.shape==v.shape,'Complete FP32 checkpoint output')
            need(set(counts)=={'north','south'},'Complete directional term accounting')
            terms={name:int(value.sum()) for name,value in counts.items()}
            need(all(value>=0 for value in terms.values()) and sum(terms.values())==self.H.nnz,'Every coefficient assigned exactly once')
            consumed=state['owner_partials_consumed']
            expected=np.count_nonzero(counts['north']+counts['south'],axis=1)
            need(consumed.shape==v.shape and consumed.dtype==np.int32 and np.array_equal(consumed,expected),'Present owner partials counted exactly')
            record.update(completed=True,coefficient_terms=terms,owner_partials_consumed=int(consumed.sum()))
            self.count['owner_first_model_calls_completed']+=1
            self.count['owner_first_'+arm+'_products_checkpoint']+=1
            self.count['owner_first_'+arm+'_terms_checkpoint']+=int(self.H.nnz)
            self.count['owner_first_present_partials_checkpoint']+=int(consumed.sum())
            guard();return answer
    return OwnerFirstOps
