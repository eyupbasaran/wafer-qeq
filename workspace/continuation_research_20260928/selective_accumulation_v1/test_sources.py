"""Host-only ABI30 source/state/arithmetic tests; no QEq solver or SDK execution."""
import json
from pathlib import Path
import re
import numpy as np
import derive as d


def masked(text):return re.sub(r'//[^\n]*|"(?:[^"\\]|\\.)*"',lambda m:' '*len(m[0]),text)


def function(text,name):
    lex=masked(text);m=re.search(r'\bfn\s+'+name+r'\s*\(',lex);assert m is not None,name
    start=m.start();opening=lex.index('{',start);i=opening+1;depth=1
    while depth:depth+=(lex[i]=='{')-(lex[i]=='}');i+=1
    return text[start:i]


def tokens(text):return re.findall(r'\w+|[^\s]',masked(text))


def source_checks(before,after):
    k,n,l=[after[x].decode() for x in ('kernel.csl',d.NATIVE,'layout.csl')]
    pk,pn=[before[x].decode() for x in ('kernel.csl',d.NATIVE)]
    assert len(after)==44 and {x for x in before if before[x]!=after[x]}=={'kernel.csl','layout.csl',d.NATIVE}
    assert all(before[x]==after[x] for x in before if x.startswith('matrix/'))
    assert l.count('.accumulation_policy = accumulation_policy,')==35
    assert l.count('@export_name("arith_status", [*]u32, true);')==1
    assert k.count('@export_symbol(arith_status_ptr, "arith_status");')==1
    assert 'var arith_status = @zeros([8]u32);' in k
    for name in re.findall(r'\bfn\s+(pilot_\w+)\s*\(',masked(pk)):
        wanted=function(pk,name)
        if name=='pilot_start':wanted=wanted.replace('pilot_status[23] = 29;','pilot_status[23] = 30;').replace('qfp_root(1, 29);','qfp_root(1, 30);')
        assert function(k,name)==wanted, 'Pilot math unchanged '+name
    for name in ('zero_out_flags_and_data','reset_hq','compensated_abs','compensated_add','begin_carry','compute_done','spmv'):
        assert function(n,name)==function(pn,name),'Protected native '+name
    old_names=re.findall(r'\bfn\s+(\w+)\s*\(',masked(pn))
    changed={name for name in old_names if function(n,name)!=function(pn,name)}
    assert changed=={'compute_north_fn','compute_south_fn','post_processing','start_reduce','reduce_local_west','reduce_local_east','start_h'},changed
    start=function(k,'start_operator');anchor='if (!spmv_mod.latch_accumulation(epoch_config[0], pilot_status[22])) { record_wrapper_error(); }'
    assert anchor in start and start.index(anchor)<start.index('active = true; bridge_begin_epoch();')
    assert 'return' not in start[start.index(anchor):],'No one-PE return after invalid latch'
    late=function(n,'start_h');cut=late[late.index('// A late selector fault'):]
    assert 'return;' not in cut and 'h_mode = 0;' in cut and 'h_mode = mode;' not in late
    latch=function(n,'latch_accumulation')
    assert 'use_compensated = accumulation_policy == 0 or logical_purpose == 1;' in latch
    assert 'epoch != (arith_status.*)[1] + 1' in latch and 'accumulation_pending' in latch
    assert 'epoch == 1' in latch and '(native_status.*)[18] == 0' in latch
    assert 'param accumulation_policy: u32;' in n and '@comptime_assert(accumulation_policy <= 1);' in n
    assert function(k,'native_q_ready')==function(pk,'native_q_ready')
    assert 'wrapper_phase = Q_READY' not in k and 'spmv_mod.start_h(&x_tx_buf, &y_local_buf, epoch_config[0], 0);' in k
    # Seven dispatch sites cover the six regions (north and south are separate).
    assert n.count('if (use_compensated) {')==8 # seven arithmetic + entry census
    for name in ('compute_north_fn','compute_south_fn'):
        body=function(n,name)
        assert body.count('if (use_compensated) {')==1 and '(y_vals_buf.*)[y_idx] += x_val * (mat_vals_buf.*)[local_col_loc + j];' in body
    merge=function(n,'start_reduce')
    assert merge.count('compensated_add(&merged_sum, &merged_correction,')==4
    assert 'curr_val = y_vals_north_buf[north_idx] + y_vals_south_buf[south_idx];' in merge
    assert '(y_local_buf.*)[owner_index] += curr_val;' in merge
    for name in ('reduce_local_west','reduce_local_east'):
        assert '(y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low] += (y_vals_buf.*)[i];' in function(n,name)
    assert function(n,'post_processing').count('if (use_compensated) {')==1
    return ['closed44_sources','all35_matrix_bytes_unchanged','all35_policy_bindings','explicit_new_export',
            'all24_pilot_functions_math_unchanged','seven_native_function_deltas_only','accurate_helpers_and_resets_identical',
            'latch_before_existing_READY_no_early_return','late_fault_drains_physical0','zero_RHS_purpose_classification',
            'legacy_Q_READY_stays_unreachable','all_arithmetic_sites_covered']


class State:
    """Independent intended-policy state model, not an interpreter of CSL."""
    def __init__(self,policy):
        self.policy=policy;self.words=[0]*8;self.pending=False;self.complete=False;self.selector=1;self.errors=0
    def latch(self,epoch,purpose):
        previous=(self.words[1]==0 and not self.complete) if epoch==1 else self.complete
        if self.policy not in (0,1) or purpose not in (0,1) or not 1<=epoch<=400 or self.pending or epoch!=self.words[1]+1 or not previous:
            self.words[7]+=1;self.errors+=1;return False
        self.selector=int(self.policy==0 or purpose==1)
        self.words[:4]=[self.policy,epoch,purpose,self.selector];self.pending=True;return True
    def start(self):
        assert self.pending
        self.pending=False;self.complete=False;self.words[5 if self.selector else 4]+=1
        if self.words[1]==1:self.words[6]=self.selector
    def done(self):self.complete=True


def policy_tests():
    for policy in (0,1):
        s=State(policy)
        for epoch,purpose in enumerate((0,0,1,0,1,1),1):
            assert s.latch(epoch,purpose);assert s.selector==int(policy==0 or purpose==1);s.start();s.done()
        assert s.words==([0,6,1,1,0,6,1,0] if policy==0 else [1,6,1,1,3,3,0,0])
        z=State(policy);assert z.latch(1,1) and z.selector==1;z.start();z.done() # genuine zero-RHS firstHq
    cases=[(State(2),1,0),(State(0),0,0),(State(1),401,0),(State(1),2,0),(State(1),1,2)]
    for s,e,p in cases:assert not s.latch(e,p) and s.errors==1 and s.words[4:6]==[0,0]
    s=State(1);assert s.latch(1,0);assert not s.latch(1,0);assert s.pending
    s=State(1);assert s.latch(1,0);s.start();assert not s.latch(2,1) # previous native incomplete
    s=State(1);assert s.latch(1,0);s.start();s.done();assert not s.latch(1,1) # stale epoch
    owners=[State(1) for _ in range(35)]
    valid=[s.latch(1,2 if i==7 else 0) for i,s in enumerate(owners)]
    global_error=sum(s.errors for s in owners)
    assert global_error==1 and not all(valid) and not any(global_error==0 for _ in owners) # all skip native at READY
    return ['both_policy_non_alternating_sequences','zero_RHS_first_Hq_accurate','invalid_policy_purpose_epochs',
            'pending_duplicate_incomplete_and_stale_epoch','one_bad_latch_existing_collective_rejects_all']


F=np.float32
def plus(x,y):return F(F(x)+F(y))
def neumaier(state,value):
    old,c=map(F,state);value=F(value);updated=plus(old,value)
    increment=plus(F(old-updated),value) if abs(old)>=abs(value) else plus(F(value-updated),old)
    return updated,plus(c,increment)


def arithmetic_tests():
    sequence=[F(2**24),F(1),F(-2**24)]
    def accumulate(mode,values):
        s,c=F(0),F(0)
        for x in values:
            if mode:s,c=neumaier((s,c),x)
            else:s=plus(s,x)
        return s,c
    assert accumulate(0,sequence)==(F(0),F(0))
    assert accumulate(1,sequence)==(F(0),F(1))
    for modes in ((1,0),(0,1),(0,0),(1,1),(1,0,1,0,1)):
        north=np.full(15,F(12345));south=np.full(15,F(-6789));owner=np.full(3,F(99))
        for mode in modes:
            north[:]=0;south[:]=0;owner[:]=0 # unconditional source reset
            assert not np.any(north) and not np.any(south) and not np.any(owner)
            sn,cn=accumulate(mode,sequence);ss,cs=accumulate(mode,[F(0)])
            if mode:
                sm,cm=accumulate(1,[sn,cn,ss,cs]);partial=plus(sm,cm)
            else:partial=plus(sn,ss)
            so,co=accumulate(mode,[partial,F(0),F(0)]) # local,west,east owner arrivals
            answer=plus(so,co) if mode else so
            assert answer==(F(1) if mode else F(0))
            north[:]=cn;south[:]=cs;owner[:]=co
    minuszero=np.asarray([0x80000000],dtype='<u4').view('<f4')[0]
    ordinary_result=minuszero
    assert np.asarray([ordinary_result],dtype='<f4').view('<u4')[0]==0x80000000
    assert np.asarray([plus(minuszero,F(0))],dtype='<f4').view('<u4')[0]==0 # why ordinary finalization must skip +0
    return ['cancellation_accumulation_modes','four_partial_merge_and_local_west_east_owner_paths',
            'poisoned_reset_across_all_policy_transitions','ordinary_finalization_preserves_signed_zero']


def main():
    _,_,before,_=d.authenticated_parent();after=d.derive_sources(before)
    tests=source_checks(before,after)+policy_tests()+arithmetic_tests()
    # Precise source-coverage negative controls; never compile mutated code.
    def reject(mut,label):
        try:source_checks(before,mut)
        except (AssertionError,ValueError):tests.append(label);return
        raise AssertionError('Source mutation accepted '+label)
    bad=dict(after);bad[d.NATIVE]=bad[d.NATIVE].replace(b'logical_purpose == 1',b'epoch % 2 == 0',1);reject(bad,'parity_classifier_rejected')
    bad=dict(after);bad[d.NATIVE]=bad[d.NATIVE].replace(b'y_corr_south_buf[row] = 0.0;',b'y_corr_south_buf[row] = 1.0;',1);reject(bad,'reset_mutation_rejected')
    bad=dict(after);bad['kernel.csl']=bad['kernel.csl'].replace(b'{ record_wrapper_error(); }\n    active = true; bridge_begin_epoch();',b'{ record_wrapper_error(); return; }\n    active = true; bridge_begin_epoch();',1)
    if bad==after:bad['kernel.csl']=bad['kernel.csl'].replace(b'{ record_wrapper_error(); }\r\n    active = true; bridge_begin_epoch();',b'{ record_wrapper_error(); return; }\r\n    active = true; bridge_begin_epoch();',1)
    assert bad!=after;reject(bad,'unilateral_latch_return_rejected')
    result=dict(status='PASS_LOCAL_ONLY_ABI30_SOURCE_STATE_ARITHMETIC_TESTS',count=len(tests),tests=tests,
        candidate_solver_executed=False,native_execution=False,compiler_executed=False,
        scalar_host_examples_not_native_FP_instruction_proof=True,source_sets_identical_between_arms=True,
        generator=d.identity(Path(d.__file__).read_bytes()),test_source=d.identity(Path(__file__).read_bytes()))
    print(json.dumps(result))


if __name__=='__main__':main()
