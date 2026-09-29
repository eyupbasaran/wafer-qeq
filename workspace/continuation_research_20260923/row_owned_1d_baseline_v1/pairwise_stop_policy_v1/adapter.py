"""Override only Hproduct; record explicit fixed arithmetic and structural tree work."""
import numpy as np
POLICY={'krylov':'naive','checkpoint':'pairwise'}


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def make_ops(base,model_apply,arm,guard):
    need(arm=='naive_hp_pairwise_hq','Single prospective arithmetic policy')
    class PairwiseCheckpointOps(base):
        def Hproduct(self,v,purpose):
            need(purpose in POLICY,'Exact H purpose');guard()
            need(v.dtype==np.float32 and v.shape==(self.H.shape[0],),'Complete FP32 input')
            selected=POLICY[purpose]
            self.count['H32_'+purpose]+=1
            self.count['coefficient_multiplications_'+purpose]+=int(self.H.nnz)
            self.count['fullrow_model_calls_requested']+=1
            self.count['fullrow_model_calls_requested_'+purpose]+=1
            if not hasattr(self,'fullrow_model_calls'):self.fullrow_model_calls=[]
            record=dict(index=len(self.fullrow_model_calls)+1,purpose=purpose,arm=selected,
                accumulation_order='increasing_column' if purpose=='krylov' else 'adjacent_pairtree_zero_padded',
                owner_merge=False,completed=False)
            self.fullrow_model_calls.append(record)
            answer,counts=model_apply(self.H,v,selected)
            need(answer.dtype==np.float32 and answer.shape==v.shape,'Complete FP32 product')
            need(counts.dtype==np.int32 and counts.shape==v.shape and np.array_equal(counts,np.diff(self.H.indptr)),
                'Every coefficient appears once in its row')
            terms=int(counts.sum());need(terms==self.H.nnz,'Complete coefficient census')
            if purpose=='checkpoint':
                leaves=sum(1 if int(n)<2 else 1<<(int(n)-1).bit_length() for n in counts)
                additions=leaves-int(v.size)
                record.update(padded_leaves=leaves,padding_zeros=leaves-terms,tree_additions=additions)
                self.count['fullrow_pairwise_padded_leaves_checkpoint']+=leaves
                self.count['fullrow_pairwise_padding_zeros_checkpoint']+=leaves-terms
                self.count['fullrow_pairwise_tree_additions_checkpoint']+=additions
            record.update(completed=True,coefficient_terms=terms,rows_completed=int(v.size))
            self.count['fullrow_model_calls_completed']+=1
            self.count['fullrow_model_calls_completed_'+purpose]+=1
            self.count['fullrow_'+selected+'_products_'+purpose]+=1
            self.count['fullrow_'+selected+'_terms_'+purpose]+=terms
            self.count['fullrow_rows_completed_'+purpose]+=int(v.size)
            guard();return answer
    return PairwiseCheckpointOps
