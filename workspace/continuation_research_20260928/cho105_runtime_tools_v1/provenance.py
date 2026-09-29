"""Standard-library, closed actual-compile/admission joins. No numerical oracle."""
import hashlib
import json
import re
from pathlib import Path,PurePosixPath

CANDIDATE_SHA='d095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e'
INPUT_SHA='534657e20365a02057b3b3a18b849e06a46bde8afee3d77df2d98e1e7255f453'
MATRIX_SHA='b5e81a785530760bdb346fcf9e062633a77f239e423069b57a617ea2758b3e10'
FATAL_SUPPORT_SHA='b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'
STATIC_SHA='d7f78f96fa876fbe8efadd9791a45e56570170a8ca2a6652035409d8c3029fad'
SOURCE_REVIEW_SHA='5b004a9be2ff3d5e3a7331ce2a8d169e789815caacff41d7fe0195308b587e3e'
PARAMS=dict(nrows=105,ncols=105,pcols=5,prows=7,max_local_nnz=294,max_local_nnz_cols=21,
            max_local_nnz_rows=15,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=15)
HARNESS_FREEZE_SHA='c0a9f5d59a3564a903958cb14f124996bd9e15b3cb518804f5fb14dd4a8a1040'
HARNESS_PINS={
 'driver.py':dict(bytes=7949,sha256='13fe4300474f6f780d5bf65ffecebc9d8873a9309426ef36c8c72eaec0e9417b'),
 'contract.py':dict(bytes=11556,sha256='bc8ec32d4b6f4d1c9bf4b00ca8a4dbad6942b7dc16601d5a04b04ddd08d7d05b')}

def need(ok,message):
    if not ok:raise ValueError(message)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def safe(name):
    p=PurePosixPath(name)
    need(name and name!='.' and not p.is_absolute() and '..' not in p.parts and
         '\\' not in name and ':' not in name and p.as_posix()==name,'Canonical package path')

def check_admission(a):
    fixed=dict(schema='cho105-sdk-resident-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',
       arm='sdk',abi=29,source_manifest_sha256=CANDIDATE_SHA,input_archive_sha256=INPUT_SHA,matrix_archive_sha256=MATRIX_SHA,
       stored_compute_images=35,initialized_matrix_objects=315,all_initializers_verified=True,all_transpose_plans_verified=True,
       transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',
       full_runtime_matrix_persistence_verified=False,compile_ack_verified=True)
    for key,expected in fixed.items():need(key in a and type(a[key]) is type(expected) and a[key]==expected,'Exact admission '+key)
    for key in ('max_low_memory_end','max_low_load_end'):need(type(a[key]) is int and 0<a[key]<=48128,'Actual positive reserved memory')
    hashes=('compile_receipt_sha256','compile_ack_sha256','static_audit_sha256','source_review_sha256')
    for key in hashes:need(isinstance(a[key],str) and re.fullmatch('[0-9a-f]{64}',a[key]),'Proof digest '+key)
    need(a['static_audit_sha256']==STATIC_SHA and a['source_review_sha256']==SOURCE_REVIEW_SHA,'Actual independently returned all35/source proofs')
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
    need(manifest['arm']=='sdk' and manifest['params']==PARAMS,'CHO105 SDK geometry')
    need(isinstance(HARNESS_FREEZE_SHA,str) and len(HARNESS_FREEZE_SHA)==64 and set(HARNESS_PINS)=={'driver.py','contract.py'},'Portable freeze must be reviewed first')
    raw=data('harness-freeze.json');need(ident(raw)['sha256']==HARNESS_FREEZE_SHA and json.loads(raw)['portable']==HARNESS_PINS,'Exact reviewed harness')
    for name,pin in HARNESS_PINS.items():need(ident(data(name))==pin,'Frozen portable source '+name)
    a=check_admission(doc('admission.json'))
    need(a['schema']=='cho105-sdk-resident-compile-admission-v1' and a['status']=='PASS_ACTUAL_COMPILE_ADMISSION' and
         a['arm']=='sdk' and a['abi']==29,'Actual ABI29 admission')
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
    need(candidate['schema']=='cho105-sdk-resident-cold-qeq-source-v1' and candidate['abi']==29 and
         candidate['compiler_params']==PARAMS and candidate['initial_q']=='zero' and candidate['reference_q_input'] is False and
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
    need(static['status']==manifest['initializer_replay_status']=='PASS_LOCAL_CHO105_ALL35_INITIALIZED_ELF_STATIC_AUDIT' and
         static['abi']==29 and static['stored_compute_images']==35 and static['initialized_matrix_objects']==315 and
         static['source_manifest_sha256']==CANDIDATE_SHA and static['source_review_sha256']==a['source_review_sha256'] and
         static['build_inventory']==a['build_inventory'] and static['source_inventory']==a['source_inventory'] and
         static['all_initializers_verified'] is True and static['all_transpose_plans_verified'] is True and
         static['max_low_memory_end']==a['max_low_memory_end'] and static['max_low_load_end']==a['max_low_load_end'],'Exact all35 initializer proof')
    need(source['status']=='PASS_INDEPENDENT_ABI29_SOURCE_COMPILE_ONLY_REVIEW' and
         source['candidate_manifest_sha256']==CANDIDATE_SHA and source['owners']==35 and source['matrix_arrays_checked']==315,'Exact source/transpose proof')
    need(ident(data('process_support.py'))['sha256']==FATAL_SUPPORT_SHA,'Unchanged process supervisor')
    fixed={'admission.json','candidate-manifest.json','elf_gate.py','process_support.py','driver.py','contract.py','harness-freeze.json',
       'fixture/manifest.json','fixture/inputs.npz','fixture/matrix-arrays.npz','remote_runtime.py','provenance.py',
       'provenance/evidence-index.json','provenance/compile-receipt.json','provenance/compile-ack.json'}|set(aliases)
    need(set(manifest['files'])==fixed|set(builds)|{v['packaged_path'] for v in index.values()},'Closed CHO105 runtime package')
    return dict(arm='sdk',abi=29,compile_receipt_sha256=a['compile_receipt_sha256'],static_audit_sha256=a['static_audit_sha256'],
                build_files=len(builds),native_correctness_proven=False,performance_claimed=False)
