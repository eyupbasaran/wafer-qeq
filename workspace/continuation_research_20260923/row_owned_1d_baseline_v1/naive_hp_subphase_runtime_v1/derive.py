"""Source-only inner runtime derivative; no fixture, controller or native invocation."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'exact_gather_runtime_tools_v1'
SOURCE=HERE.parent/'naive_hp_subphase_source_v1'
CANDIDATE_SHA='f8b1676b7cdabbecae0936ae4f26786a7f35a429f7df3cc4c7518197182caa76'
SCHEMA='row-owned1d-naive-hp-subphase-operator-source-v1'
STATUS='PASS_COMPILED_NAIVE_HP_SUBPHASE_OPERATOR'
PINS={'contract.py':'1978177835b3e6c5b39a8758ce5ca7edaf892c927bcfcb2ae6aa1c0e03373ef5',
      'driver.py':'baaa24cfd2fc44e2ead34d9a0edf6f122ac100ddf36e1f22c0a8742eaed041be',
      'check_session.py':'29ccc500046ee7c4c4b1667013f54adacffca7d1a32b99300dcf8ebd73e7d83e',
      'audit.py':'e4f2509e74fac51955a05945b1a0783fc56c1bf127e687dbcf227d884867f574'}

def need(v,s):
    if not bool(v):raise ValueError(s)

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def once(s,a,b):need(s.count(a)==1,'Unique runtime anchor '+a[:80]);return s.replace(a,b,1)

def original(n):
    raw=(BASE/n).read_bytes();need(ident(raw)['sha256']==PINS[n],'Pinned runtime parent '+n);return raw

AUDIT_EXTRA='''

def forward_naive(h,q):
    """Independent CSR row traversal: separately rounded products, forward additions."""
    need(h.dtype==np.dtype('f4') and h.has_sorted_indices and h.has_canonical_format,'Canonical FP32 CSR')
    need(q.shape==(h.shape[1],) and q.dtype==np.dtype('f4'),'Exact FP32 input')
    lengths=np.diff(h.indptr);acc=np.zeros(h.shape[0],dtype='f4')
    for slot in range(int(lengths.max(initial=0))):
        rows=np.flatnonzero(lengths>slot);idx=h.indptr[rows]+slot
        product=np.multiply(h.data[idx],q[h.indices[idx]],dtype=np.float32)
        acc[rows]=np.add(acc[rows],product,dtype=np.float32)
    return acc


def audit_profile_product(output_bits,q_bits,fixture_dir):
    m=helper();expected=load_fixture(fixture_dir,m);q=bits(q_bits,'Input')
    need(np.array_equal(q,expected),'Fixed q55 input, not first solver Hp')
    problem=m.load_problem();h=problem['h'][problem['p'],:][:,problem['p']].tocsr();h.sort_indices()
    canonical=q.copy();canonical[(canonical&np.uint32(0x7fffffff))==0]=0
    expected_out=forward_naive(h,canonical.view('f4')).view('u4')
    observed=bits(output_bits,'Output',output=True)
    equal=np.array_equal(observed,expected_out)
    numeric=audit_arrays(problem,observed,q,m)
    # Product-budget rejection is retained descriptively, not hidden by timing success.
    return dict(status='PASS_NAIVE_PROFILE_PRODUCT_BITS' if equal else 'FAIL_NAIVE_PROFILE_PRODUCT_BITS',
        all_3000_words_bitwise_equal=bool(equal),expected_words_sha256=digest(expected_out.tobytes()),
        output_words_sha256=digest(observed.tobytes()),independent_numerical_screen=numeric,
        numerical_screen_pass=bool(numeric['all_cases_pass_screen']),accepted_solver_endpoint=False,
        observed_first_native_Hp_replayed=False,old_neumaier_output_hash_used=False,
        external_receipt_ack_and_raw_protocol_required=True,source_identities=problem['source_identities'])
'''

def outputs():
    made={}
    for name in PINS:
        s=original(name).decode()
        if name=='contract.py':
            s=s.replace('efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580',CANDIDATE_SHA)
            s=once(s,"    for x,y in SAMPLES:add('final','global_q',N,'u4',x,y,1,1)","    add('final','profile_words',25,'u2')\n    for x,y in SAMPLES:add('final','global_q',N,'u4',x,y,1,1)")
            s=s.replace('Closed 26-read capture inventory','Closed 27-read capture inventory')
            s=once(s,"    regular(c['final_output_bits']);", "    import timestamps\n    timestamps.intervals(c['final_profile_words'])\n    regular(c['final_output_bits']);")
        elif name=='driver.py':
            s=s.replace('row-owned1d-exact-gather-operator-source-v1',SCHEMA).replace('PASS_COMPILED_ROW_OWNED1D_EXACT_GATHER_OPERATOR',STATUS)
            s=s.replace('len(records)==26','len(records)==27').replace('planned_d2h_wire_bytes=636000','planned_d2h_wire_bytes=736000')
            s=s.replace('PASS_1D_READBACK_ONLY','PASS_NAIVE_HP_PROFILE_READBACK_ONLY')
        elif name=='check_session.py':
            s=s.replace('all 26 raw','all 27 raw').replace('PASS_1D_READBACK_ONLY','PASS_NAIVE_HP_PROFILE_READBACK_ONLY')
            s=s.replace('planned_d2h_wire_bytes=636000','planned_d2h_wire_bytes=736000')
            s=s.replace('d2h_calls=26','d2h_calls=27').replace("['d2h']*19","['d2h']*20")
            s=s.replace("len(records)==26,'26 raw records exactly'","len(records)==27,'27 raw records exactly'")
            s=s.replace('raw_wire_records=26','raw_wire_records=27')
        else:s+=AUDIT_EXTRA
        compile(s,name,'exec');made[name]=s.encode()
    decoder=(SOURCE/'timestamps.py').read_bytes()
    cm=json.loads((SOURCE/'candidate-v1/manifest.json').read_bytes())
    need(ident((SOURCE/'candidate-v1/manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Exact profiling candidate')
    need(ident(decoder)==cm['decoder'],'Frozen low16 local decoder')
    made['timestamps.py']=decoder
    return made

def generate():
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'changes.diff','derivation.json')),'Exclusive source derivative')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),made[n].decode().splitlines(True),fromfile='qualified-parent/'+n,tofile='profile/'+n)) for n in PINS)
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_INNER_RUNTIME_SOURCE_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        outputs={n:ident(raw) for n,raw in made.items()},compile_success_status=STATUS,d2h_calls=27,d2h_wire_bytes=736000,
        controls_prepared=False,fixture_prepared=False,compiler_invocations=0,runtime_sessions=0,network_connections=0),f,indent=2)

if __name__=='__main__':generate()
