"""Read-only SDK compile/admission/fixture joins; no numerical oracle package."""
import hashlib
import json
from pathlib import Path, PurePosixPath

FIXTURE_SHA='91aebf9ea9e1af965279525bbfef04e0351d4ba6ac6ee3cb2ecca3b075b001c5'
INPUT_SHA='b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880'
MATRIX_SHA='9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'
CANDIDATE_SHA='b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86'
FATAL_SUPPORT_SHA='b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'
PARAMS=dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,
            max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,
            local_out_vec_sz=3,y_pad_start_row_idx=120)
HARNESS_FREEZE_SHA='a97465b4e12ccb625a27f323e5091b9fd71b3fe95a536e75b8555b8120d85020'
HARNESS_PINS={
    'driver.py':dict(bytes=7374,sha256='0d9b5d416a28b92a98ecae08ff7505f1d85adb9e07b8df4271bca3c0293ecc38'),
    'contract.py':dict(bytes=16223,sha256='d17494b9377700e97b0abe19e887e5d13518fd7cc3d031a7614deb13f3005fd7')}
AUDIT_SOURCE_SHA='e38cac74fe40a17059cd66ad31f5a375015962823245d1ccb131e051fc1dc0de'
ASSEMBLER_SOURCE_SHA='7ec2efd4cf9bdc484576bc79aa3b97b39206926e07f065b195bbbdcec3a1681d'

def need(ok,message):
    if not ok:raise ValueError(message)

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def safe(name):
    p=PurePosixPath(name)
    need(name and name!='.' and not p.is_absolute() and '..' not in p.parts and
         '\\' not in name and ':' not in name and p.as_posix()==name,'Canonical path')

def validate(root,manifest):
    root=Path(root)
    def data(name):
        safe(name);path=root/name
        need(path.is_file() and not path.is_symlink(),'Regular provenance '+name)
        raw=path.read_bytes();need(ident(raw)==manifest['files'][name],'Exact provenance '+name)
        return raw
    def doc(name):return json.loads(data(name))
    need(manifest['arm']=='sdk' and manifest['params']==PARAMS,'Fixed SDK arm')
    need(isinstance(HARNESS_PINS,dict) and set(HARNESS_PINS)=={'driver.py','contract.py'},'SDK harness must be frozen first')
    freeze_raw=data('harness-freeze.json')
    need(ident(freeze_raw)['sha256']==HARNESS_FREEZE_SHA and json.loads(freeze_raw)['portable']==HARNESS_PINS,'Exact portable SDK freeze')
    for name,pin in HARNESS_PINS.items():need(ident(data(name))==pin,'Exact portable SDK harness '+name)
    a=doc('admission.json')
    need(a['schema']=='sdk-parallel-neumaier-two-h-compile-admission-v1' and a['status']=='PASS_ACTUAL_COMPILE_ADMISSION' and a['arm']=='sdk','Exact SDK admission')
    need(a['all_initializers_verified'] is True and a['compile_ack_verified'] is True and
         a['stored_compute_images']==1000 and a['initialized_matrix_objects']==9000 and
         a['max_low_memory_end']<=48128 and a['max_low_load_end']<=48128,'Full1000 matrix and headroom admission')
    need(a['all_transpose_plans_verified'] is True and
         a['transpose_plan_proof_scope']=='authenticated-source-replay-not-direct-ELF-plan-proof' and
         a['direct_compiled_transpose_initializer_proof'] is False and
         a['full_runtime_matrix_persistence_verified'] is False,'Explicit source-only transpose plan proof')
    need(a['fixture_manifest_sha256']==FIXTURE_SHA and a['matrix_archive_sha256']==MATRIX_SHA and
         a['input_archive_sha256']==INPUT_SHA,'Exact frozen fixture')
    for name,digest in [('fixture/manifest.json',FIXTURE_SHA),('fixture/inputs.npz',INPUT_SHA),('fixture/matrix.npz',MATRIX_SHA)]:
        need(ident(data(name))['sha256']==digest,'Frozen input '+name)
    receipt_raw=data('provenance/compile-receipt.json');receipt=json.loads(receipt_raw)
    need(ident(receipt_raw)['sha256']==a['compile_receipt_sha256']==manifest['compile_receipt_sha256'],'Actual compile receipt')
    need(receipt['job']==a['compile_job']==manifest['compile_job'] and receipt['returncode']==0,'Successful exact compile job')
    ack_raw=data('provenance/compile-ack.json');ack=json.loads(ack_raw)
    need(ident(ack_raw)['sha256']==a['compile_ack_sha256'] and ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and
         ack['job']==receipt['job'] and ack['receipt_sha256']==a['compile_receipt_sha256'] and
         ack['all_jobs_received'] is True and ack['shutdown_requested'] is False and ack['deadline_uptime'] is None,'Actual unarmed compile ACK')
    aliases={'provenance/compile-operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
        'provenance/compile-memory.json':'memory.json','provenance/compile-load-headroom.json':'load-headroom.json',
        'provenance/compiled-inventory.json':'compiled-inventory.json','candidate-manifest.json':'candidate-manifest.json','elf_gate.py':'elf_gate.py'}
    for name,old in aliases.items():need(ident(data(name))==receipt['files'][old],'Compile evidence alias '+old)
    op=doc('provenance/compile-operation.json');status=doc('provenance/compile-status.json')
    need(op['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY' and op['compile_invocations']==1 and
         op['runtime_sessions_requested']==0 and op['static_memory_end']<=48128 and op['max_low_load_end']<=48128,'Successful compile only')
    need(status['status']=='PASS_COMMAND' and status['returncode']==0 and status['known_terminated'] is True and
         status['termination'] is None and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',
            'hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit')),'Clean compile custody')
    candidate=doc('candidate-manifest.json')
    need(candidate['arm']=='sdk' and candidate['params']==dict(pcols=40,prows=25) and candidate['compiler_params']==PARAMS,'Exact SDK source geometry')
    need(ident(data('candidate-manifest.json'))['sha256']==a['source_manifest_sha256']==CANDIDATE_SHA,'Initializer/source identity')
    need({'source/'+n:v for n,v in candidate['sources'].items()}=={n:v for n,v in receipt['files'].items() if n.startswith('source/')},'Full compiled source inventory')
    builds={n:v for n,v in receipt['files'].items() if n.startswith('build/')}
    need(builds=={n:v for n,v in manifest['files'].items() if n.startswith('build/')},'Exact original compiled tree')
    need({n[6:]:v for n,v in builds.items()}==a['build_inventory'],'Admission compiled inventory')
    need(doc('provenance/compiled-inventory.json')==builds,'Compile inventory agrees')
    need(candidate['sources']==a['source_inventory'],'Admission source inventory')
    memory=doc('provenance/compile-memory.json');loads=doc('provenance/compile-load-headroom.json')
    need(memory['stored_compute_images']==1000 and memory['max_low_memory_end']==a['max_low_memory_end'] and
         loads['max_low_load_end']==a['max_low_load_end'] and loads['reserve_bytes']==1024,'Exact all-image reserve')
    index=doc('provenance/evidence-index.json')
    need(set(index)==set(a['evidence_files']),'All independent admission evidence preserved')
    for original,row in index.items():
        need(row['identity']==a['evidence_files'][original] and ident(data(row['packaged_path']))==row['identity'],'Admission evidence identity '+original)
        lower=original.lower()
        need('oracle' not in lower and not lower.endswith('.npz'),'No numeric oracle/archive evidence remotely')
    need(isinstance(ASSEMBLER_SOURCE_SHA,str) and a['assembler_source']['sha256']==ASSEMBLER_SOURCE_SHA and
         any(row['identity']==a['assembler_source'] for row in index.values()),'Authenticated admission assembler preserved')
    need(ident(data('process_support.py'))['sha256']==FATAL_SUPPORT_SHA,'Fatal-aware process supervisor')
    matches=[row for row in index.values() if row['identity']['sha256']==a['initializer_replay_result_sha256']]
    need(len(matches)==1,'One exact initializer replay')
    proof=doc(matches[0]['packaged_path'])
    need(isinstance(AUDIT_SOURCE_SHA,str) and proof['producer']['sha256']==AUDIT_SOURCE_SHA and
         any(row['identity']==proof['producer'] for row in index.values()),'Authenticated initializer auditor preserved')
    need(proof['status']==manifest['initializer_replay_status']=='PASS_SDK_BRIDGE_COMPILED_MATRIX_AND_SOURCE_PLAN_ONLY' and
         proof['historical_regression'] is False and proof['new_bridge_build_qualified'] is True and
         proof['compute_images']==1000 and proof['matrix_objects']==9000 and proof['source_plan_owners']==1000 and
         proof['direct_compiled_transpose_initializer_proof'] is False,'Complete matrix plus source-only plan replay')
    need(proof['candidate_manifest']==ident(data('candidate-manifest.json')) and proof['compile_receipt_sha256']==a['compile_receipt_sha256'],'Initializer proof exact source/receipt')
    fixed={'admission.json','candidate-manifest.json','elf_gate.py','process_support.py','driver.py','contract.py','harness-freeze.json',
        'fixture/manifest.json','fixture/inputs.npz','fixture/matrix.npz','remote_runtime.py','provenance.py','provenance/evidence-index.json',
        'provenance/compile-receipt.json','provenance/compile-ack.json'}|set(aliases)
    expected=fixed|set(builds)|{v['packaged_path'] for v in index.values()}
    need(set(manifest['files'])==expected,'Closed SDK runtime package allowlist')
    return dict(arm='sdk',compile_receipt_sha256=a['compile_receipt_sha256'],initializer_replay_result_sha256=a['initializer_replay_result_sha256'],
        build_files=len(builds),transpose_plan_proof_scope=a['transpose_plan_proof_scope'],native_correctness_proven=False,performance_claimed=False)
