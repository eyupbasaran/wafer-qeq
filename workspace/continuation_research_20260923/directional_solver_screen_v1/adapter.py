"""Only Hproduct changes; all recurrence, scalar and vector primitives are inherited."""
import numpy as np

MODES=('checkpoint_only','all_products')
ASSOCIATIONS=(('north','ascending'),('south','descending'))

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def make_ops(base,model_apply,mode,own,owner,guard):
    need(mode in MODES and (own,owner) in ASSOCIATIONS,'Frozen product policy and grouping')
    class DirectionalOps(base):
        def Hproduct(self,v,purpose):
            need(purpose in ('krylov','checkpoint'),'Recorded H purpose')
            guard()
            if mode=='checkpoint_only' and purpose=='krylov':
                # The preserved ordinary SciPy CSR product and its counters.
                answer=base.Hproduct(self,v,purpose)
                guard()
                return answer
            need(v.dtype==np.dtype('f4') and v.shape==(self.H.shape[0],),'FP32 complete model input')
            self.count['H32_'+purpose]+=1
            self.count['coefficient_multiplications_'+purpose]+=int(self.H.nnz)
            self.count['directional_model_calls_requested']+=1
            self.count['directional_model_calls_requested_'+purpose]+=1
            if not hasattr(self,'directional_model_calls'):self.directional_model_calls=[]
            record=dict(index=len(self.directional_model_calls)+1,purpose=purpose,own=own,owner=owner,completed=False)
            self.directional_model_calls.append(record)
            answer,counts,_=model_apply(self.H,v,own,owner)
            need(answer.dtype==np.dtype('f4') and answer.shape==v.shape,'FP32 complete model output')
            need(set(counts)=={'north','south'},'Complete directional accounting')
            terms={name:int(value.sum()) for name,value in counts.items()}
            need(all(value>=0 for value in terms.values()) and sum(terms.values())==self.H.nnz,
                 'Every coefficient belongs to one direction')
            record.update(completed=True,coefficient_terms=terms)
            self.count['directional_model_calls_completed']+=1
            self.count['directional_model_calls_completed_'+purpose]+=1
            self.count['directional_neumaier_products_'+purpose]+=1
            self.count['directional_neumaier_terms_'+purpose]+=int(self.H.nnz)
            guard()
            return answer
    return DirectionalOps
