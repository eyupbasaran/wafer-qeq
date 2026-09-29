"""Known residual-update arithmetic and prospective SUM-phase accounting."""
import hashlib, importlib.util
from pathlib import Path
import numpy as np
PARENT=Path(__file__).resolve().parent.parent/'full_p2_arithmetic_ablation_v1/adapter.py'

def make_ops(base,model_apply,arm,guard):
    # This source is bound in the plan; its unchanged Hproduct owns term censuses.
    spec=importlib.util.spec_from_file_location('preserved_fullrow_H_adapter',PARENT)
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    Arithmetic=parent.make_ops(base,model_apply,arm,guard)
    class ResidualUpdateOps(Arithmetic):
        def phase(self,purposes,values):
            if not hasattr(self,'reduction_phases'):self.reduction_phases=[]
            self.reduction_phases.append(dict(index=len(self.reduction_phases)+1,
                width=len(purposes),purposes=list(purposes),values=[float(v) for v in values]))
            self.count['prospective_SUM_phases']+=1
            self.count['prospective_SUM_phases_width_'+str(len(purposes))]+=1

        def sum32(self,v,purpose):
            answer=super().sum32(v,purpose)
            self.phase([purpose],[answer]);return answer

        def precondition_recenter(self,r,d):
            self.count['base_inverse_actions']+=1
            self.count['base_inverse_vector32_multiplications']+=1
            y=self.mul(self.B,r,'base_inverse')
            c=self.div(self.sum32(y,'constraint'),d,'constraint')
            # Preserve the original y - B*c association; do not silently use B*(r-c).
            z=self.sub(y,self.mul(self.w,c,'constraint'),'constraint')
            centered=self.sub(r,c,'residual_recenter')
            rz=self.mul(r,z,'dot_products');rr_terms=self.mul(centered,centered,'dot_products')
            self.count['dot32_rho']+=1;self.count['dot32_recentered_norm']+=1
            # CPU executes two sums. The phase ledger records a legal future two-lane SUM.
            rho=base.sum32(self,rz,'rho');rr=base.sum32(self,rr_terms,'recentered_norm')
            self.phase(['rho','recentered_norm'],[rho,rr])
            self.count['constrained_inverse_actions']+=1
            self.count['residual_recenter_actions']+=1
            return y,z,rho,centered,rr,c
    return ResidualUpdateOps
