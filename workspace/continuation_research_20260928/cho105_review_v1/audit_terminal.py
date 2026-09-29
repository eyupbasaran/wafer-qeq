"""LOCAL ONLY: prospective ABI29 CHO105 raw-wire and terminal numerical audit.

Never import an SDK, execute a solver, or put this/reference code in a payload.
Gamma117 is a fixed observed acceptance inequality, not a Neumaier theorem.
Native/source/ELF/receipt/ACK/process custody must still be joined externally.
"""
import argparse
from fractions import Fraction
import importlib.util
import json
import math
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONTRACT = ROOT/'continuation_research_20260928/cho105_portable_v1/contract.py'
CONTRACT_SHA = 'bc8ec32d4b6f4d1c9bf4b00ca8a4dbad6942b7dc16601d5a04b04ddd08d7d05b'
REDUCE = ROOT/'continuation_research_20260923/resident_compensated_probe_v1/driver_tools/native_reduce_model.py'
REDUCE_SHA = '79fbc41a05d262822b69cc5fb6309cd86fd8954b265474c2b2504f6993b38bde'
REFERENCE = HERE/'reference-LOCAL-ONLY-v1/reference.npz'
REFERENCE_SHA = 'bd07f9f3f64cce6c76dbcd5aba246459cadb31dabb027225f936486245d98c3a'
STATIC_SHA = 'd7f78f96fa876fbe8efadd9791a45e56570170a8ca2a6652035409d8c3029fad'
SOURCE_REVIEW_SHA = '5b004a9be2ff3d5e3a7331ce2a8d169e789815caacff41d7fe0195308b587e3e'
SOURCE_PINS = {
    'kernel.csl': '90feba1e9b63547f9ee04001c3c90aa28307f6b751c3f1e0dc56c54b84f88b15',
    'hypersparse_spmv/pe.csl': '9a08f5252f9cf450e89219a54f12a4e511c09f873e3cd633fb422741161d1bfa',
    'third_party/cerebras_allreduce/pe.csl': '9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3',
    'third_party/cerebras_allreduce/layout.csl': 'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'}
N, OWNERS = 105, 35
F = np.float32
POISON = np.uint32(0xdeadbeef)


def load_pinned(path, name, sha):
    import hashlib
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError('Regular pinned helper')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError('Pinned helper bytes ' + name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


c = load_pinned(CONTRACT, 'cho105_portable_contract_local', CONTRACT_SHA)
red = load_pinned(REDUCE, 'cho105_exact_collective_local', REDUCE_SHA)
# Private explicit geometry adaptation; never call the helper's 1000-value
# NumPy adapter or its legacy top-layout authenticator.
red.WIDTH, red.HEIGHT = 5, 7
need = c.need


def regular(values):
    a = np.asarray(values)
    need(a.dtype == np.dtype('<f4'), 'Explicit binary32 arithmetic')
    c.regular(a.copy().view('<u4'))
    return a


def add(a, b): return regular(np.add(a, b, dtype=F))
def sub(a, b): return regular(np.subtract(a, b, dtype=F))
def mul(a, b): return regular(np.multiply(a, b, dtype=F))
def neg(a): return regular(np.negative(a, dtype=F))


def same(a, b, label):
    a, b = np.asarray(a), np.asarray(b)
    need(a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes(), label)


def canonical(words):
    a = words.copy()
    a[(a & np.uint32(0x7fffffff)) == 0] = 0
    return a


def total(values):
    values = regular(values)
    need(values.shape == (N,), 'Exactly105 ordered collective inputs')
    words = values.copy().view('<u4').reshape(OWNERS, 3)
    local = [red.add_words(red.add_words(int(a), int(b)), int(d)) for a,b,d in words]
    out = red.native_reduce_words(local)
    return np.asarray([out], dtype='<u4').view('<f4')[0]


def norm(values): return math.sqrt(math.fsum(float(x)*float(x) for x in values))
def project(values):
    a = np.asarray(values, dtype='<f8')
    return a - math.fsum(map(float, a))/N


def exact_hq(H, q):
    return np.asarray([math.fsum(float(H[i,j])*float(q[j]) for j in range(N)) for i in range(N)], dtype='<f8')


def quality(H, chi, q, reference):
    hq = exact_hq(H, q)
    den = norm(project(chi)); need(den > 0, 'Fixed CHO105 nonzero projected chi')
    eta = norm(project(hq + chi.astype('<f8')))/den
    qsum = math.fsum(map(float, q)); l1 = math.fsum(abs(float(x)) for x in q)
    xi = abs(qsum)/l1 if l1 else 0.0
    err = float(np.max(np.abs(q.astype('<f8') - reference)))
    return dict(true_projected_relative_residual=eta, charge_max_abs_error=err,
                scaled_neutrality=xi, charge_sum=qsum, normalization_Pchi_norm=den,
                endpoint_joint_pass=bool(eta <= 1e-6 and err <= 1e-6 and xi <= 2**-24))


def load_problem(inputs, matrix, manifest):
    raw = c.read(REFERENCE)
    need(c.identity(raw)['sha256'] == REFERENCE_SHA, 'Exact independent LOCAL ONLY reference')
    p = c.arrays(raw)
    need(set(p) == {'H32','chi32','B32','pilot_input_bits','q_reference','multiplier'}, 'Closed local reference')
    for name, shape, dtype in [('H32',(N,N),'<f4'),('chi32',(N,),'<f4'),('B32',(N,),'<f4'),
                               ('pilot_input_bits',(7,5,6),'<u4'),('q_reference',(N,),'<f8'),('multiplier',(1,),'<f8')]:
        need(p[name].shape == shape and p[name].dtype == np.dtype(dtype), 'Reference ABI '+name)
        need(np.isfinite(p[name]).all(), 'Finite reference '+name)
    need(np.array_equal(p['H32'], p['H32'].T), 'Symmetric represented matrix')
    same(inputs['pilot_input_bits'], p['pilot_input_bits'], 'Independent cold chi/B identity')
    same(p['B32'], np.divide(F(1), p['H32'].diagonal(), dtype=F), 'Exact reciprocal diagonal')
    for name, pin in SOURCE_PINS.items():
        need(manifest['sources'][name]['sha256'] == pin, 'Reviewed source pin '+name)
    # Independent round-trip of full nine-family runtime fixture, without
    # importing its generator or trusting a host-matrix copy.
    reconstructed = np.zeros((N,N), dtype='<f4'); seen = np.zeros((N,N), dtype=bool)
    for y in range(7):
        for x in range(5):
            a = {n:v[y,x] for n,v in matrix.items()}
            nnz,nc,nr = [int(a[n][0]) for n in ('local_nnz','local_nnz_cols','local_nnz_rows')]
            need(0 < nnz <= 294 and 0 < nc <= 21 and 0 < nr <= 15, 'CSC active extents')
            cursor = 0
            for k in range(nc):
                col,loc,length = [int(a[n][k]) for n in ('mat_col_idx_buf','mat_col_loc_buf','mat_col_len_buf')]
                need(0 <= col < 21 and loc == cursor and 0 < length <= nr and loc+length <= nnz, 'CSC bounded column')
                for at in range(loc,loc+length):
                    compressed = int(a['mat_rows_buf'][at]); need(compressed < nr, 'CSC compressed row')
                    row = int(a['y_rows_init_buf'][compressed]); need(row < 15, 'CSC physical row')
                    i,j = 15*y+row,21*x+col
                    need(not seen[i,j] and a['mat_vals_buf'][at] != 0, 'Unique represented nonzero')
                    seen[i,j] = True; reconstructed[i,j] = a['mat_vals_buf'][at]
                cursor += length
            need(cursor == nnz, 'All active CSC entries consumed')
    need(int(seen.sum()) == 4239, 'All4239 original nonzeros')
    same(reconstructed, p['H32'], 'Full native fixture reconstructs independent original operator')
    check = quality(p['H32'], p['chi32'], p['q_reference'], p['q_reference'])
    kkt = exact_hq(p['H32'],p['q_reference']) + p['chi32'].astype('<f8') + p['multiplier'][0]
    need(check['true_projected_relative_residual'] <= 1e-11 and check['scaled_neutrality'] <= 1e-11 and
         float(np.max(np.abs(kkt))) <= 1e-10, 'Independent reference still satisfies KKT and neutrality')
    return p


def fraction_word(word):
    word = int(word); exponent = (word >> 23) & 255; mantissa = word & 0x7fffff
    need(exponent != 255 and (exponent != 0 or mantissa == 0), 'Exact normal-or-zero decoding')
    if exponent == 0: return Fraction(0)
    mantissa |= 1 << 23
    if word >> 31: mantissa = -mantissa
    power = exponent - 150
    return Fraction(mantissa << power) if power >= 0 else Fraction(mantissa, 1 << -power)


def product_audit(H, operand_words, output_words, label):
    need(H.dtype == np.dtype('<f4') and H.shape == (N,N), 'Exact represented product operator')
    for a in (operand_words,output_words):
        need(a.dtype == np.dtype('<u4') and a.shape == (N,), 'Complete product vector ABI'); c.regular(a)
    operands = [fraction_word(w) for w in operand_words]
    hw = H.view('<u4'); gamma = Fraction(117,(1<<24)-117)
    worst_ratio, worst_error = Fraction(0), Fraction(0); failures = []
    for i in range(N):
        products = [fraction_word(hw[i,j])*operands[j] for j in np.flatnonzero(H[i])]
        exact = sum(products, Fraction(0)); absolute = sum(map(abs,products), Fraction(0))
        error = abs(fraction_word(output_words[i]) - exact); bound = gamma*absolute
        if error > bound: failures.append(i)
        worst_error = max(worst_error,error)
        if bound: worst_ratio = max(worst_ratio,error/bound)
    return dict(label=label,entries=N,all_entries_accepted=not failures,failed_rows=failures,
                max_absolute_error=float(worst_error),max_error_over_bound=float(worst_ratio),
                rule='exact |FP32 output - exact dot| <= 117/(2^24-117) * exact absolute-product sum',
                empirical_observed_inequality=True,universal_Neumaier_theorem_claimed=False,
                bitwise_Neumaier_equivalence_claimed=False)


def clock48(words):
    need(words.shape == (3,) and np.all(words <= 65535), 'Three raw16 timestamp words')
    return sum(int(words[j]) << (16*j) for j in range(3))


def delta(a,b,label):
    value = (b-a) % (1<<48)
    need(0 < value < (1<<40), 'Positive bounded modular clock '+label)
    return value


def clock_audit(v):
    times = {}
    for name in ('root_time','pilot_time','time_words'):
        a=v[name]; need(not np.any(a[:-1]), 'Root-only '+name)
        start,end=clock48(a[-1,:3]),clock48(a[-1,3:])
        times[name]=dict(start=start,end=end,cycles=delta(start,end,name))
    rt,pt,ht=(times[n] for n in ('root_time','pilot_time','time_words'))
    sequence=[rt['start'],pt['start'],ht['start'],ht['end'],rt['end'],pt['end']]
    for a,b in zip(sequence,sequence[1:]): delta(a,b,'root causal boundary order')
    need(sum(delta(a,b,'root order') for a,b in zip(sequence,sequence[1:])) == delta(sequence[0],sequence[-1],'root total'),
         'One consistent bounded root clock sequence')
    spans=[]
    for a in v['bridge_time_words']:
        need(not np.any(a[21:]), 'Unused bridge clock slots7..9 remain zero')
        ts=[clock48(a[3*k:3*k+3]) for k in range(7)]
        ds=[delta(a,b,'owner bridge causal order') for a,b in zip(ts,ts[1:])]
        need(sum(ds)==delta(ts[0],ts[-1],'owner bridge total'),'Consistent local bridge clock sequence')
        spans.append(ds)
    return dict(**times,all35_bridge_clock_orders_verified=True,local_bridge_spans=spans,
                cross_PE_timestamp_comparison_used=False,performance_claimed=False,
                root_scope='BOOT before broadcast through terminal consensus before broadcast; includes cold setup and all solver work',
                pilot_scope='post-setup method start through terminal callback after broadcast',
                final_H_scope='last READY before broadcast through last DONE before broadcast')


def terminal_ledger(capture):
    v={name:capture['final_'+name].reshape(OWNERS,extent).copy() for name,(extent,kind) in c.DYNAMIC.items()}
    s=v['pilot_status']; root=s[-1]
    for i,w in {0:1,1:0,2:101,13:1,23:29}.items(): need(np.all(s[:,i]==w),'Terminal pilot fixed field '+str(i))
    reason=int(root[6]); need(reason in (1,2,3,4) and np.all(s[:,6]==reason),'Terminal reason consensus')
    for index,bound in ((3,400),(4,400),(5,200),(8,8192),(9,200),(18,8192)):
        need(np.all(s[:,index]<=bound),'Bounded method counter '+str(index))
    need(np.all(s[:,4]<=s[:,3]) and np.all(s[:,18]<=s[:,8]),'Completions bounded by starts')
    if reason in (3,4):
        return v,dict(status='AUDITED_REPORTED_NONACCEPTANCE',reason=reason,clean_checkpoint=False,
                      partial_status_min=s.min(axis=0).tolist(),partial_status_max=s.max(axis=0).tolist(),
                      source_error_is_not_sdk_failure=True)
    need(np.all(s==root),'All35 clean terminal counter consensus')
    K,C,H,S,D,Q=map(int,root[[5,9,3,8,19,20]])
    fixed={4:H,7:0,14:1,15:0,17:K,18:S,21:0,22:1}
    for i,w in fixed.items(): need(int(root[i])==w,'Clean pilot field '+str(i))
    need(1<=K<=200 and (K+15)//16<=C<=K,'Complete nonzero cold solve bounds')
    need(H==K+C and int(root[11])==K and int(root[12])==C and int(root[10])==C-1,'Exact H/checkpoint/restart ledger')
    need(S==11*K+9*C+5 and Q==1+K+C and 9*K+4*C+2<=D<=9*K+5*C+2,'Exact SUM/sqrt and bounded division ledger')
    trigger=int(root[16]);need(0<trigger<8 and bool(trigger&1)==(K%16==0) and bool(trigger&4)==(K==200),'Checkpoint trigger periodic/cap bits')
    if K!=200: need(bool(trigger&3),'Actual periodic or recursive checkpoint trigger')
    if reason==2: need(K==200,'Cap only at200 updates')
    expected_common={
        'bridge_lifecycle':[1,H,H,0], 'run_config':[H,0], 'epoch_config':[H,0],
        'cumulative_errors':[0], 'body_status':[1,1,1,0],
        'q_ready_result':[0,0,0], 'q_ready_time_words':[0,0,0], 'q_ready_clock_status':[0]}
    for name,expected in expected_common.items(): need(np.all(v[name]==np.asarray(expected,dtype='<u4')),'All35 '+name)
    ns=np.zeros(24,dtype='<u4');ns[[0,1,2,7,8,18,22]]=[H,1,1,1,1,1,8]
    need(np.all(v['native_status']==ns),'Final parallel-Neumaier native status')
    need(np.all(v['q_column_bits']==POISON),'Mode0 leaves retained carry column poisoned')
    for name,expected in [('precheck_result',[35,35,0]),('ready_result',[35,35*H,0]),
                          ('done_result',[35,35*H,0]),('transpose_init_result',[35,35*H,0]),
                          ('transpose_phase_results',[16,16,0,16,16,0,0,0,0])]:
        need(np.all(v[name]==np.asarray(expected,dtype='<f4').view('<u4')),'Exact source collective '+name)
    for owner in range(OWNERS):
        y,x=divmod(owner,5); src=7*x+y; diagonal=int(src==owner); isroot=int(owner==34)
        bs=[1,0,0,0,H,H,1,H,H,H,3*H,H,isroot,isroot,29,H,0,0,2+6*H,0,3*H,1,H,1]
        ws=[1,H,2,0,isroot,isroot,1,1,1,0,H,H]
        ts=[H,0,1,3,1-diagonal,1-diagonal,diagonal,1-diagonal,3,2*(1-diagonal),0,1]
        for name,expected in [('bridge_status',bs),('wrapper_status',ws),('transpose_status',ts)]:
            same(v[name][owner],np.asarray(expected,dtype='<u4'),'Exact owner'+str(owner)+' '+name)
    return v,dict(status='PASS_COMPLETED_TERMINAL_LEDGER',reason=reason,clean_checkpoint=True,
                  updates=K,checkpoints=C,H_products=H,restarts=C-1,pilot_SUMs=S,
                  divisions=D,square_roots=Q,division_count_bounded_not_exact=True,
                  all35_bridge_native_transpose_ledgers_verified=True,clocks=clock_audit(v))


def operand_binding(v,H):
    vectors=v['pilot_vectors']; snapshots=v['pilot_snapshots']
    c.regular(vectors);c.regular(snapshots)
    q=canonical(vectors[:,:3]);last=snapshots[:,6:9]
    same(v['row_input_bits'],q,'Final Hq operand is canonical terminal post-P2 q')
    same(v['output_bits'],last,'Raw last Hq aliases output bits')
    same(v['y_local_buf'],last,'Raw last Hq aliases native y_local')
    for owner in range(OWNERS):
        y,x=divmod(owner,5);src=7*x+y
        same(v['x_tx_buf'][owner],q[src],'Actual final input transpose owner'+str(owner))
        expected=np.full(4,POISON,dtype='<u4') if src==owner else np.asarray([(H<<16)|(3<<10)|src,*q[src]],dtype='<u4')
        same(v['transpose_received'][owner],expected,'Final received tag/payload owner'+str(owner))
    return dict(last_Hq_operand='final row_input_bits, canonical terminal post-P2 q',
                pre_P2_snapshot_used_as_Hq_operand=False,first_Hp_operand='saved actual first p, snapshots9:12',
                all35_final_transpose_payloads_bound=True)


def conditional_replay(v,p):
    need(np.all(v['pilot_scalars']==v['pilot_scalars'][-1]),'Terminal scalar consensus')
    s=regular(v['pilot_scalars'][-1].copy().view('<f4'))
    a=v['pilot_vectors'].copy().view('<f4')
    q,r,lastp,g=[regular(a[:,k:k+3].reshape(N).copy()) for k in (0,3,6,9)]
    raw=regular(v['pilot_snapshots'][:,6:9].copy().view('<f4').reshape(N))
    need(s[0]>0 and s[1]>0 and s[2]>0 and s[4]>=0 and s[6]>=0 and s[7]>=0,'Nonzero fixed-system scalar domains')
    diagnostics=[]
    def quotient(value,num,den,label):
        diagnostics.append(dict(operation=label,observed_quotient=float(value),numerator=float(num),denominator=float(den),
                                equation_absolute_error=abs(float(value)*float(den)-float(num))))
    gradient=add(raw,p['chi32'])
    for index in (3,8):
        quotient(s[index],total(gradient),F(N),'Final gradient projection')
        gradient=sub(gradient,s[index])
    same(g,gradient,'Conditional projected-gradient bit replay')
    same(r,neg(gradient),'Conditional fresh residual bit replay')
    for observed,expected,label in [(s[1],total(p['B32']),'Jacobi denominator'),
                                     (s[5],total(q),'Charge sum'),(s[6],total(np.abs(q)),'Charge L1')]:
        same(np.asarray(observed),np.asarray(expected),'Exact35-PE source association '+label)
    if s[6]!=0: quotient(s[7],abs(s[5]),s[6],'Scaled neutrality')
    else: need(s[5]==s[7]==0 and not np.any(q),'Exact zero-charge branch')
    r2=total(mul(r,r))
    online=bool(s[4]<=F(5e-7) and s[7]<=F(2**-24))
    return q,dict(status='PASS_CONDITIONAL_FINAL_GRADIENT_REPLAY',online_gate=online,
                  online_relative_residual=float(s[4]),online_scaled_neutrality=float(s[7]),
                  exact_source_collective_geometry=[5,7],gradient_and_residual_bits_replayed=True,
                  conditioned_on_actual_Hq_and_captured_division_words=True,division_equation_diagnostics=diagnostics,
                  norm_squared=float(r2),eta_squared_equation_absolute_error=abs(float(s[4])**2*float(s[0])**2-float(r2)),
                  division_accuracy_certified=False,sqrt_accuracy_certified=False,compiled_reassociation_certified=False,
                  charge_projection_bits_replayed=False,initial_update_replayed=False,full_trajectory_replayed=False)


def numerical(capture,p):
    v,ledger=terminal_ledger(capture)
    base=dict(terminal=ledger,full_solver_qualified=False,native_execution_proven=False,physical_hardware_execution=False,
              performance_claimed=False,whole_trajectory_replayed=False,publication_claim=False,
              source_ELF_receipt_ACK_fatal_process_join_required=True)
    if not ledger['clean_checkpoint']:
        return dict(base,status='AUDITED_REPORTED_NONACCEPTANCE',online_and_independent_endpoint_pass=False,
                    endpoint_acceptance_evaluated=False)
    binding=operand_binding(v,ledger['H_products'])
    q,replay=conditional_replay(v,p)
    need(replay['online_gate']==(ledger['reason']==1),'Terminal reason matches unchanged online gate')
    snaps=v['pilot_snapshots']
    first=product_audit(p['H32'],canonical(snaps[:,9:12].reshape(N)),snaps[:,:3].reshape(N),'First Hp')
    last=product_audit(p['H32'],v['row_input_bits'].reshape(N),snaps[:,6:9].reshape(N),'Last Hq')
    endpoint=quality(p['H32'],p['chi32'],q,p['q_reference'])
    accepted=bool(ledger['reason']==1 and endpoint['endpoint_joint_pass'] and first['all_entries_accepted'] and last['all_entries_accepted'])
    status='PASS_LOCAL_CHO105_COLD_ENDPOINT_PENDING_OUTER_CUSTODY' if accepted else (
        'AUDITED_ITERATION_CAP_OUTCOME' if ledger['reason']==2 else 'FAIL_INDEPENDENT_NUMERICAL_GATES')
    return dict(base,status=status,online_and_independent_endpoint_pass=accepted,endpoint_acceptance_evaluated=True,
                first_Hp=first,last_Hq=last,operand_binding=binding,conditional_replay=replay,endpoint=endpoint,
                represented_FP32_operator_in_original_atom_order=True,supplied_checkpoint_used=False,
                thresholds=dict(online_residual=5e-7,offline_residual=1e-6,charge_max_abs=1e-6,scaled_neutrality=2**-24),
                intermediate_H_products_individually_audited=False,cap_is_not_sdk_failure=ledger['reason']==2)


def check_operations(meta):
    rows=c.plan();expected=[('constructor',{}),('load',{}),('run',{})]
    expected += [('d2h',r) for r in rows if r['key'].startswith('initial_')]
    expected += [('h2d',dict(symbol='pilot_input_bits',extent=6,kind='u4',x=0,y=0,width=5,height=7))]
    expected += [('d2h',r) for r in rows if r['key'].startswith('prepared_')]
    expected += [('launch',dict(symbol='start'))]
    expected += [('d2h',r) for r in rows if r['key'].startswith('final_')]
    expected += [('stop',{})]
    ops=meta['operations'];need(len(ops)==len(expected),'Closed one-cold-session operation census')
    for actual,(name,details) in zip(ops,expected):
        need(actual['operation']==name and actual['complete'] is True and 'error' not in actual,'Completed ordered '+name)
        need(set(actual)=={'operation','complete','host_seconds'}|set(details),'Closed operation fields')
        need(all(actual[k]==v for k,v in details.items()),'Exact transfer/launch dimensions')
        need(type(actual['host_seconds']) in (int,float) and math.isfinite(actual['host_seconds']) and actual['host_seconds']>=0,'Finite operation duration')
    events=meta['events'];need(len(events)==2*len(ops),'Both host events per operation')
    previous=-1.0
    for i,op in enumerate(ops):
        for j,stage in enumerate(('begin','end')):
            e=events[2*i+j]
            need(set(e)=={'stage','operation','key','symbol','utc','host_elapsed_seconds'},'Closed host event')
            need(e['stage']==stage and e['operation']==op['operation'] and e['key']==op.get('key') and e['symbol']==op.get('symbol'),'Event-operation binding')
            need(isinstance(e['utc'],str) and e['utc'],'Custody timestamp present')
            t=e['host_elapsed_seconds'];need(type(t) in (int,float) and math.isfinite(t) and t>=previous,'Monotone host event chronology');previous=t


def read_capture(folder,admission):
    folder=Path(folder);result_raw=c.read(folder/'result.json');meta_raw=c.read(folder/'capture.json')
    result,meta=c.closed_json(result_raw),c.closed_json(meta_raw)
    c.verify_session(result)
    need(set(meta)=={'result','records','operations','events','read_plan','wire_order'},'Closed capture metadata')
    need(meta['result']==result and result['provenance']==admission,'Exact actual-admission session binding')
    need(meta['wire_order']=='COL_MAJOR; reshape(height,width,extent) order F; preserve every raw u32 wire for u16 reads','Exact raw wire contract')
    rows=c.plan();need(meta['read_plan']==rows and len(meta['records'])==len(rows),'Closed83 read plan')
    need(result['capture']['path']=='capture.npz','Canonical aggregate path')
    raw=c.read(folder/'capture.npz');need(c.identity(raw)=={k:result['capture'][k] for k in ('bytes','sha256')},'Aggregate bytes bound')
    capture=c.arrays(raw)
    need(set(capture)=={r['key'] for r in rows},'Closed aggregate83 arrays')
    rawdir=folder/'raw';need(rawdir.is_dir() and not rawdir.is_symlink(),'Regular raw directory')
    paths=list(rawdir.iterdir())
    need(all(p.is_file() and not p.is_symlink() for p in paths) and {p.name for p in paths}=={r['key']+'.npz' for r in rows},'Closed83 raw files')
    for row,record in zip(rows,meta['records']):
        need(set(record)==set(row)|{'path','complete','bytes','sha256'},'Closed raw record')
        need(all(record[k]==v for k,v in row.items()) and record['complete'] is True and record['path']=='raw/'+row['key']+'.npz','Canonical complete raw record')
        raw=c.read(folder/record['path']);need(c.identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Raw wire file identity')
        pair=c.arrays(raw);need(set(pair)=={'wire_u32','values'},'Closed raw pair')
        decoded=c.decode(pair['wire_u32'],row)
        same(decoded,pair['values'],'Every raw wire decoded exactly');same(decoded,capture[row['key']],'Every raw wire joins aggregate')
    check_operations(meta)
    need(c.read(folder/'result.json')==result_raw and c.read(folder/'capture.json')==meta_raw,'Stable session metadata')
    return capture,dict(session_result=c.identity(result_raw),session_metadata=c.identity(meta_raw),raw_files_verified=83,
                        every_raw_wire_joined=True,one_cold_session_operation_census_verified=True)


def audit(folder,fixture,admission_path,admission_sha):
    raw=c.read(admission_path);need(c.identity(raw)['sha256']==admission_sha,'Explicit frozen actual admission SHA')
    admission=c.check_admission(c.closed_json(raw))
    need(admission['static_audit_sha256']==STATIC_SHA and admission['source_review_sha256']==SOURCE_REVIEW_SHA,'Exact independent all35 ELF/source reviews')
    inputs,matrix,manifest=c.load_inputs(fixture)
    need(admission['source_inventory']==manifest['sources'],'Actual admission source inventory equals frozen candidate')
    p=load_problem(inputs,matrix,manifest)
    capture,provenance=read_capture(folder,admission)
    protocol=c.check_capture(capture,inputs,matrix)
    result=numerical(capture,p)
    need(c.read(admission_path)==raw,'Stable actual admission bytes')
    return dict(result,**provenance,full_runtime_matrix_persistence_verified=protocol['full_runtime_matrix_persistence_verified'],
                admission=c.identity(raw),source_manifest_sha256=c.SOURCE_SHA,local_reference_sha256=REFERENCE_SHA,
                exact_reduce_helper_sha256=REDUCE_SHA,portable_contract_sha256=CONTRACT_SHA,
                audit_source=c.identity(c.read(__file__)))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','fixture','admission','output'): parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--admission-sha256',required=True);a=parser.parse_args()
    need(not a.output.exists(),'Fresh no-clobber numerical audit output')
    try: result=audit(a.capture,a.fixture,a.admission,a.admission_sha256)
    except Exception as exc:
        result=dict(status='FAIL_LOCAL_CHO105_AUDIT',error=repr(exc),native_execution_proven=False,
                    online_and_independent_endpoint_pass=False,performance_claimed=False)
    with a.output.open('x',encoding='utf8') as out: json.dump(result,out,indent=2,allow_nan=False)
    print(json.dumps(result,allow_nan=False))
    return 0 if result['status'].startswith(('PASS_','AUDITED_')) else 2


if __name__=='__main__': raise SystemExit(main())
