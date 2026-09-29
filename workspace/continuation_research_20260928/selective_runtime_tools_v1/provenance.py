"""Standard-library ABI30 actual custody joins, mechanically derived from ABI29.
Parent SHA00778d1d57e73d99b751d170ab64b7670f1a747859c3cbba78717acb91c441e8.
No numerical auditor, reference bytes, SDK or solver are loaded.
"""
import hashlib
import json
import re
from pathlib import Path,PurePosixPath

CANDIDATE_SHAS={0:'41a74ad6e31f2936263ad69838aec0be3c266dbb1afa3f095031bc374c3d1f33',
 1:'fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18'}
INPUT_SHA='534657e20365a02057b3b3a18b849e06a46bde8afee3d77df2d98e1e7255f453'
MATRIX_SHA='b5e81a785530760bdb346fcf9e062633a77f239e423069b57a617ea2758b3e10'
FATAL_SUPPORT_SHA='b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'
SOURCE_REVIEW_SHA='a71babaf38811cea398f2726d0ad8771fb08b507fa7d22f1ee8018a3bfb2d64e'
PARAMS=dict(nrows=105,ncols=105,pcols=5,prows=7,max_local_nnz=294,max_local_nnz_cols=21,
            max_local_nnz_rows=15,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=15)
HARNESS_FREEZE_SHA='4b6552bc7a4501d2978c91c5c9adfe3c3623466f491d4039a347b0b8c57a3e07'
HARNESS_PINS={
 'driver.py':dict(bytes=8285,sha256='453ed959d48eec08f48c9d234c39bb11c80e01a701cb9272da1121f9a6988c53'),
 'contract.py':dict(bytes=12347,sha256='19819a1031d56eb82a52b17a4d9433b746607a4cb4466533f8ca2aa07910f58f')}

def need(ok,message):
    if not ok:raise ValueError(message)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def safe(name):
    p=PurePosixPath(name)
    need(name and name!='.' and not p.is_absolute() and '..' not in p.parts and
         '\\' not in name and ':' not in name and p.as_posix()==name,'Canonical package path')

def check_admission(a,expected_policy,binding):
    expected_policy=policy(expected_policy);CANDIDATE_SHA=CANDIDATE_SHAS[expected_policy]
    arm=binding['policies'][str(expected_policy)]
    fixed=dict(schema='cho105-sdk-selective-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',
       arm='sdk',abi=30,accumulation_policy=expected_policy,source_manifest_sha256=CANDIDATE_SHA,input_archive_sha256=INPUT_SHA,matrix_archive_sha256=MATRIX_SHA,
       stored_compute_images=35,initialized_matrix_objects=315,all_initializers_verified=True,all_transpose_plans_verified=True,
       transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',
       full_runtime_matrix_persistence_verified=False,compile_ack_verified=True)
    for key,expected in fixed.items():need(key in a and type(a[key]) is type(expected) and a[key]==expected,'Exact admission '+key)
    for key in ('max_low_memory_end','max_low_load_end'):need(type(a[key]) is int and 0<a[key]<=48128,'Actual positive reserved memory')
    hashes=('compile_receipt_sha256','compile_ack_sha256','static_audit_sha256','source_review_sha256')
    for key in hashes:need(isinstance(a[key],str) and re.fullmatch('[0-9a-f]{64}',a[key]),'Proof digest '+key)
    need(a['compiler_params']==params(expected_policy) and all(type(x) is int for x in a['compiler_params'].values()),'Exact typed compiler policy')
    need(all(a[k]==arm[k] for k in hashes) and a['source_review_sha256']==SOURCE_REVIEW_SHA,'Root-bound actual all35/source/receipt/ACK proofs')
    for key in ('build_inventory','source_inventory','evidence_files'):
        need(isinstance(a[key],dict) and a[key],'Closed nonempty inventory '+key)
        for path,pin in a[key].items():
            safe(path);need(isinstance(pin,dict) and set(pin)=={'bytes','sha256'} and type(pin['bytes']) is int and pin['bytes']>0 and
                            isinstance(pin['sha256'],str) and re.fullmatch('[0-9a-f]{64}',pin['sha256']),'Exact evidence identity')
    need(len(a['source_inventory'])==44 and {'matrix/pe_%04d.csl'%o for o in range(35)}<=set(a['source_inventory']),'All35 source owners')
    need(sum(path.endswith('.elf') and PurePosixPath(path).parent.as_posix()=='bin' for path in a['build_inventory'])==35,'All35 compute images; auxiliary images retained separately')
    evidence_hashes={pin['sha256'] for pin in a['evidence_files'].values()}
    need(all(a[key] in evidence_hashes for key in hashes),'Actual receipt/ACK/static/source proofs included')
    return a

def validate(root,manifest):
    root=Path(root)
    def data(name):
        safe(name);path=root/name;need(path.is_file() and not path.is_symlink(),'Regular packaged proof')
        raw=path.read_bytes();need(ident(raw)==manifest['files'][name],'Pinned packaged proof '+name);return raw
    def doc(name):return json.loads(data(name))
    expected_policy=policy(manifest['accumulation_policy']);CANDIDATE_SHA=CANDIDATE_SHAS[expected_policy]
    binding=check_binding(data('prelaunch-binding.json'),manifest['binding_sha256'])
    need(manifest['arm']=='sdk' and manifest['params']==params(expected_policy),'CHO105 SDK geometry and policy')
    need(ident(data('admission.json'))['sha256']==binding['policies'][str(expected_policy)]['admission_sha256'],'Root-bound selected actual admission')
    need(isinstance(HARNESS_FREEZE_SHA,str) and len(HARNESS_FREEZE_SHA)==64 and set(HARNESS_PINS)=={'driver.py','contract.py'},'Portable freeze must be reviewed first')
    raw=data('harness-freeze.json');need(ident(raw)['sha256']==HARNESS_FREEZE_SHA and json.loads(raw)['portable']==HARNESS_PINS,'Exact reviewed harness')
    for name,pin in HARNESS_PINS.items():need(ident(data(name))==pin,'Frozen portable source '+name)
    a=check_admission(doc('admission.json'),expected_policy,binding)
    need(a['schema']=='cho105-sdk-selective-compile-admission-v1' and a['status']=='PASS_ACTUAL_COMPILE_ADMISSION' and
         a['arm']=='sdk' and a['abi']==30,'Actual ABI30 admission')
    need(a['stored_compute_images']==35 and a['initialized_matrix_objects']==315 and
         a['all_initializers_verified'] is True and a['all_transpose_plans_verified'] is True and
         a['compile_ack_verified'] is True and a['max_low_memory_end']<=48128 and a['max_low_load_end']<=48128,'All35 initialized and reserved images')
    need(a['transpose_plan_proof_scope']=='authenticated-source-replay-not-direct-ELF-plan-proof' and
         a['full_runtime_matrix_persistence_verified'] is False,'Source-plan proof scope only')
    need(a['source_manifest_sha256']==CANDIDATE_SHA and a['input_archive_sha256']==INPUT_SHA and
         a['matrix_archive_sha256']==MATRIX_SHA,'Exact cold method identity')
    for name,pin in [('candidate-manifest.json',CANDIDATE_SHA),('fixture/manifest.json',CANDIDATE_SHA),
                     ('fixture/inputs.npz',INPUT_SHA),('fixture/matrix-arrays.npz',MATRIX_SHA)]:
        need(ident(data(name))['sha256']==pin,'Frozen method-only fixture '+name)
    receipt_raw=data('provenance/compile-receipt.json');receipt=json.loads(receipt_raw)
    need(ident(receipt_raw)['sha256']==a['compile_receipt_sha256']==manifest['compile_receipt_sha256'] and
         receipt['job']==a['compile_job']==manifest['compile_job'] and receipt['returncode']==0,'Actual successful compile receipt')
    ack_raw=data('provenance/compile-ack.json');ack=json.loads(ack_raw)
    need(ident(ack_raw)['sha256']==a['compile_ack_sha256'] and ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and
         ack['job']==receipt['job'] and ack['receipt_sha256']==a['compile_receipt_sha256'] and
         ack['all_jobs_received'] is True and ack['shutdown_requested'] is False and ack['deadline_uptime'] is None,'Actual received unarmed compile ACK')
    aliases={'provenance/compile-operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
       'provenance/compile-memory.json':'memory.json','provenance/compile-load-headroom.json':'load-headroom.json',
       'provenance/compiled-inventory.json':'compiled-inventory.json','candidate-manifest.json':'candidate-manifest.json','elf_gate.py':'elf_gate.py'}
    for name,old in aliases.items():need(ident(data(name))==receipt['files'][old],'Actual compile artifact '+old)
    op=doc('provenance/compile-operation.json');status=doc('provenance/compile-status.json')
    need(op['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY' and op['compile_invocations']==1 and
         op['runtime_sessions_requested']==0 and op['static_memory_end']<=48128 and op['max_low_load_end']<=48128,'Compile-only success')
    need(status['status']=='PASS_COMMAND' and status['returncode']==0 and status['known_terminated'] is True and
         status['termination'] is None and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',
          'hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit')),'Clean compiler process custody')
    candidate=doc('candidate-manifest.json')
    need(candidate['schema']=='cho105-sdk-resident-accumulation-policy-source-v1' and candidate['abi']==30 and
         type(candidate['policy_id']) is int and candidate['policy_id']==expected_policy and candidate['compiler_params']==params(expected_policy) and candidate['initial_q']=='zero' and candidate['reference_q_input'] is False and
         candidate['max_updates']==200 and candidate['max_h']==400,'Exact cold bounded compiled source')
    need({'source/'+n:v for n,v in candidate['sources'].items()}=={n:v for n,v in receipt['files'].items() if n.startswith('source/')},'All compiled source identities')
    builds={n:v for n,v in receipt['files'].items() if n.startswith('build/')}
    need(builds=={n:v for n,v in manifest['files'].items() if n.startswith('build/')} and
         {n[6:]:v for n,v in builds.items()}==a['build_inventory'] and
         doc('provenance/compiled-inventory.json')==builds and candidate['sources']==a['source_inventory'],'Exact admitted build/source inventories')
    memory=doc('provenance/compile-memory.json');loads=doc('provenance/compile-load-headroom.json')
    need(memory['stored_compute_images']==35 and memory['max_low_memory_end']==a['max_low_memory_end'] and
         loads['max_low_load_end']==a['max_low_load_end'] and loads['reserve_bytes']==1024,'Actual all-owner headroom')
    index=doc('provenance/evidence-index.json');need(set(index)==set(a['evidence_files']),'Closed independent admission evidence')
    for original,row in index.items():
        lower=original.lower()
        need(not any(word in lower for word in ('reference','oracle','host-matrix')) and not lower.endswith('.npz'),
             'No reference archive/preparation code or numeric evidence payload')
        need(row['identity']==a['evidence_files'][original] and ident(data(row['packaged_path']))==row['identity'],'Exact nonnumeric admission evidence')
    def proof(digest):
        matches=[v for v in index.values() if v['identity']['sha256']==digest]
        need(len(matches)==1,'One exact independent proof');return doc(matches[0]['packaged_path'])
    static=proof(a['static_audit_sha256']);source=proof(a['source_review_sha256'])
    check_independent_proofs(a,static,source,expected_policy)
    need(manifest['initializer_replay_status']==static['status'],'Exact compiled initializer status')
    need(ident(data('process_support.py'))['sha256']==FATAL_SUPPORT_SHA,'Unchanged process supervisor')
    fixed={'prelaunch-binding.json','admission.json','candidate-manifest.json','elf_gate.py','process_support.py','driver.py','contract.py','harness-freeze.json',
       'fixture/manifest.json','fixture/inputs.npz','fixture/matrix-arrays.npz','remote_runtime.py','provenance.py',
       'provenance/evidence-index.json','provenance/compile-receipt.json','provenance/compile-ack.json'}|set(aliases)
    need(set(manifest['files'])==fixed|set(builds)|{v['packaged_path'] for v in index.values()},'Closed CHO105 runtime package')
    return dict(arm='sdk',abi=30,accumulation_policy=expected_policy,compile_receipt_sha256=a['compile_receipt_sha256'],static_audit_sha256=a['static_audit_sha256'],
                build_files=len(builds),native_correctness_proven=False,performance_claimed=False)

# Metadata-only equivalent of the frozen local auditor's prospective binding
# gate. A SHA of a local reference is metadata; reference bytes never enter this
# module or payload. The expected SHA is supplied by root, not by returned data.
AUDIT_ID=dict(bytes=11904,sha256='4fff548212b79382462cc7a75387a66d780d8b2c83c2a22ce94e479eed5c2145')
PARENT_AUDIT_SHA='7bd81f89090f872c3c6404840460fb200c520713b18eda0f7ce7bcace57d462c'
REFERENCE_SHA='bd07f9f3f64cce6c76dbcd5aba246459cadb31dabb027225f936486245d98c3a'
SOURCE_PINS={
 'kernel.csl':'7f8ba52706b16634df6ffb1e86b8ad35df7bbf5212ad69696443b99f85caa730',
 'hypersparse_spmv/pe.csl':'b3b7118dc0ea2881b327cff3c500dc634a2886a562af37c19ff56e0fa67a8471',
 'third_party/cerebras_allreduce/pe.csl':'9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3',
 'third_party/cerebras_allreduce/layout.csl':'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'}

def policy(value):
    need(type(value) is int and value in (0,1),'Explicit integer accumulation policy');return value

def params(value):return dict(PARAMS,accumulation_policy=policy(value))
def hashword(value):return isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) is not None

def closed_json(raw):
    def pairs(items):
        result={}
        for k,v in items:need(k not in result,'Duplicate binding key');result[k]=v
        return result
    def nonfinite(value):raise ValueError('Nonfinite JSON '+value)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=nonfinite)

def check_binding(raw,expected_sha):
    need(hashword(expected_sha) and len(raw)<=4*1024**2 and ident(raw)['sha256']==expected_sha,'Exact root-authenticated prelaunch binding')
    b=closed_json(raw)
    need(set(b)=={'schema','status','audit_source','parent_audit_sha256','portable_contract','local_reference_sha256','runtime_outcomes_observed','policies'},'Closed binding')
    need(b['schema']=='cho105-selective-prospective-auditor-binding-v1' and b['status']=='PASS_ROOT_REVIEWED_PRELAUNCH_BINDING' and b['runtime_outcomes_observed'] is False,'Prospective reviewed binding')
    need(b['audit_source']==AUDIT_ID and b['parent_audit_sha256']==PARENT_AUDIT_SHA and
         b['portable_contract']==HARNESS_PINS['contract.py'] and b['local_reference_sha256']==REFERENCE_SHA,'Frozen auditor metadata')
    need(set(b['policies'])=={'0','1'},'Both policies bound before any runtime')
    keys={'accumulation_policy','source_manifest_sha256','admission_sha256','static_audit_sha256','source_review_sha256','compile_receipt_sha256','compile_ack_sha256','source_pins'}
    for name,arm in b['policies'].items():
        need(set(arm)==keys and policy(arm['accumulation_policy'])==int(name),'Closed policy binding')
        need(all(hashword(arm[k]) for k in keys-{'accumulation_policy','source_pins'}),'Exact digest words')
        need(arm['source_manifest_sha256']==CANDIDATE_SHAS[int(name)] and arm['source_pins']==SOURCE_PINS and
             arm['source_review_sha256']==SOURCE_REVIEW_SHA,'Exact common reviewed policy sources')
    return b

def check_independent_proofs(a,static,source,expected_policy):
    expected_policy=policy(expected_policy)
    need(static['schema']=='cho105-selective-static-audit-v1' and
         static['status']=='PASS_LOCAL_CHO105_POLICY_ALL35_INITIALIZED_ELF_STATIC_AUDIT' and
         type(static['abi']) is int and static['abi']==30 and policy(static['accumulation_policy'])==expected_policy and
         static['compiler_params']==params(expected_policy),'Exact independent ABI30 policy proof')
    need(static['stored_compute_images']==35 and static['initialized_matrix_objects']==315 and
         static['source_manifest_sha256']==CANDIDATE_SHAS[expected_policy] and static['source_review_sha256']==a['source_review_sha256'] and
         static['build_inventory']==a['build_inventory'] and static['source_inventory']==a['source_inventory'] and
         static['all_initializers_verified'] is True and static['all_transpose_plans_verified'] is True and
         static['max_low_memory_end']==a['max_low_memory_end'] and static['max_low_load_end']==a['max_low_load_end'],'Exact all35 initialized images')
    need(static['arith_status_objects']==35 and static['arith_status_bytes_per_image']==32 and
         static['all_arith_status_initializers_zero'] is True,'All35 fresh arithmetic census objects')
    need(source['schema']=='cho105-selective-source-review-v1' and source['status']=='PASS_INDEPENDENT_SOURCE_ONLY' and
         type(source['abi']) is int and source['abi']==30 and source['owners']==35 and source['rows']==105 and source['source_files']==44 and
         source['common_source_inventory']==a['source_inventory'] and
         source['source_manifest_sha256_by_policy']=={str(k):v for k,v in CANDIDATE_SHAS.items()} and
         source['compiler_params_by_policy']=={str(k):params(k) for k in (0,1)} and
         source['input_archive_sha256']==INPUT_SHA and source['matrix_archive_sha256']==MATRIX_SHA and
         source['source_only'] is True and all(v is True for v in source['checks'].values()),'Exact common source/transpose proof')
    return True

