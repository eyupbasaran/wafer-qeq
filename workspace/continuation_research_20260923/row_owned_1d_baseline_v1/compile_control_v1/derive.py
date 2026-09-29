"""Pinned local derivation of one compile-only controller and CSR ELF gate."""
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/compile_control_v1'
ELF=ROOT/'continuation_research_20260912/full3000_operator_v1/permutation-compile-v1/retrieved/elf_initializers.py'
PINS={'control.py':'268e0e61fcaf693817233cec2784da8b5ce922fade219c0c15b7a8c08a3f106c',
      'remote.py':'97a0087657ce3e4f1da74fb23423a5bfd29cad3a22180837fc330361142ebe60',
      'elf_initializers.py':'6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4'}
CANDIDATE='3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98'
INITIALIZER='da63064fa76b12dffc4ba43d860da480e9c508ee84fb8b783850fde1d3802aab'
ARRAYS='5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a'


def need(ok,label):
    if not ok:raise ValueError(label)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(s,a,b):
    need(s.count(a)==1,'Unique transformation anchor: '+a[:90]);return s.replace(a,b,1)
def function(s,name,next_name,new):
    a=s.index('def '+name+'(');b=s.index('def '+next_name+'(',a)
    return s[:a]+new.strip()+'\n\n'+s[b:]


CONTRACT='''
def verify_sources_contract(candidate,initializer):
    need(candidate['schema']=='row-owned1d-replicated-vector-source-v1'
         and candidate['status']=='PASS_LOCAL_SOURCE_GENERATION_ONLY','Frozen source-only candidate')
    need(candidate['geometry']==dict(width=40,height=25,n=3000,owners=1000,rows_per_owner=3)
         and candidate['parameters']==dict(pcols=40,prows=25,nrows=3000,ncols=3000,max_row_group_nnz=1310),
         'Fixed complete-row geometry and capacity')
    need(candidate['source_file_count']==len(candidate['sources'])==1004,'Complete authored source inventory')
    need(set(candidate['sources'])=={'layout.csl','kernel.csl','third_party/cerebras_allreduce/pe.csl',
         'third_party/cerebras_allreduce/layout.csl'}|{'matrix/pe_%04d.csl'%i for i in range(1000)},
         'Closed 1000-owner CSR source set')
    need(candidate['initializer_manifest']['sha256']==INITIALIZER_SHA
         and candidate['matrix_array_archive']['sha256']=='5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a',
         'Exact authored CSR initializer and array artifacts')
    for name,value in [('ordinary_mode',0),('epoch',1),('external_starts_max',1),('matrix_h2d_operations',0)]:
        need(type(candidate[name]) is int and candidate[name]==value,'Fixed one-call source scope '+name)
    for name in ('fit_proven','native_execution','numerical_product_qualified','performance_claimed','novel_algorithm_claimed'):
        need(candidate[name] is False,'No unearned source claim '+name)
    need(initializer['source_matrix_sha256']==candidate['source_matrix_sha256']
         =='762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
         and initializer['permutation_sha256']==candidate['permutation_sha256']
         =='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182','Exact H32 and seed0 permutation')
'''

PACKAGE='''
def package_paths():
    directory=CANDIDATE/'candidate-v1'
    raw=t.regular_bytes(directory/'manifest.json');need(t.sha(raw)==CANDIDATE_SHA,'Frozen complete-row candidate')
    cm=json.loads(raw)
    raw=t.regular_bytes(directory/'initializer-manifest.json');need(t.sha(raw)==INITIALIZER_SHA,'Frozen CSR initializers')
    im=json.loads(raw);verify_sources_contract(cm,im)
    gate=load(HERE/'elf_initializers.py','local_csr_initializer_gate');gate.verify_manifest(im)
    actual={p.relative_to(directory/'source').as_posix() for p in (directory/'source').rglob('*') if p.is_file()}
    need(actual==set(cm['sources']),'Closed candidate source tree')
    paths={}
    for name,pin in cm['sources'].items():
        t.safe_name(name);path=directory/'source'/name
        need(t.item(t.regular_bytes(path))==pin,'Exact source '+name);paths['source/'+name]=path
    paths.update({'candidate-manifest.json':directory/'manifest.json',
        'initializer-manifest.json':directory/'initializer-manifest.json',
        'permutation.npz':ORIGINAL/'permutation.npz','remote.py':HERE/'remote.py',
        'process_support.py':SUPPORT_ROOT/'attempt-v1/retrieved/process_support.py',
        'elf_gate.py':SUPPORT_ROOT/'attempt-v1/retrieved/elf_gate.py','elf_initializers.py':HERE/'elf_initializers.py'})
    for name,pin in {'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d',
                    'elf_gate.py':'49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21',
                    'elf_initializers.py':INITIALIZER_HELPER_SHA}.items():
        need(t.sha(t.regular_bytes(paths[name]))==pin,'Pinned helper '+name)
    need(t.sha(t.regular_bytes(paths['permutation.npz']))=='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182','Pinned permutation')
    return paths
'''

REMOTE_SOURCES='''
def verify_sources(root,manifest):
    need(identity(root/'candidate-manifest.json')['sha256']==CANDIDATE_SHA==manifest['candidate_manifest_sha256'],
         'Exact complete-row source manifest')
    need(identity(root/'initializer-manifest.json')['sha256']==INITIALIZER_SHA==manifest['initializer_manifest_sha256'],
         'Exact CSR initializer manifest')
    candidate=json.loads((root/'candidate-manifest.json').read_text())
    initializer=json.loads((root/'initializer-manifest.json').read_text())
    verify_sources_contract(candidate,initializer)
    for name,pin in candidate['sources'].items():
        need(identity(root/'source'/name)==pin and manifest['files']['source/'+name]==pin,'Authenticated source '+name)
    return initializer
'''

PRIOR='''
def prior(receipt):
    need(isinstance(receipt,str) and len(receipt)==64 and all(c in '0123456789abcdef' for c in receipt),
         'Explicit actual predecessor SHA-256 required')
    paths={'result':PRIOR/'runtime-v1/result.json','ack':PRIOR/'acknowledgement-v1/result.json',
           'intent':PRIOR/'runtime-v1/intent.json','receipt':PRIOR/'runtime-v1/retrieved/retrieval-manifest.json'}
    raw={n:t.regular_bytes(p) for n,p in paths.items()};records={n:json.loads(v) for n,v in raw.items()}
    result,ack,intent,record=(records[n] for n in ('result','ack','intent','receipt'))
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and type(result['operation_returncode']) is int
         and result['operation_returncode'] in (0,2) and result['receipt_sha256']==receipt,'Complete actual predecessor retrieval')
    rc=result['operation_returncode']
    need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job']==PRIOR_JOB
         and ack['receipt_sha256']==receipt and ack['remote_completion_confirmed'] is True
         and ack['all_jobs_received'] is True and ack['shutdown_timer_cancelled'] is True
         and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None,'Exact ACK; shutdown disabled')
    need(t.sha(raw['receipt'])==receipt and record['job']==PRIOR_JOB
         and intent['manifest']['remote_namespace']==PRIOR_NAMESPACE,'Exact preserved predecessor receipt/namespace')
    rt=load(TRANSPORT,'csr_predecessor_runtime_transport')
    proof=rt.verify_return(PRIOR/'runtime-v1/retrieved',intent['manifest'],PRIOR_JOB,
        dict(job=PRIOR_JOB,returncode=rc,guard_phase='awaiting_results',shutdown_armed=False))
    op=proof['operation']
    stages={'FAIL_PREFLIGHT':0,'FAIL_RUNTIME':1,'FAIL_POSTRUNTIME_CUSTODY':1,
            'PASS_RESIDENT_COMPENSATED_PROBE_READBACK_ONLY':1}
    need(op['status'] in stages and type(op['compile_invocations']) is int and op['compile_invocations']==0
         and type(op['runtime_sessions_requested']) is int and op['runtime_sessions_requested']==stages[op['status']],
         'Exact resident predecessor stage and invocation counts')
    passed=op['status']=='PASS_RESIDENT_COMPENSATED_PROBE_READBACK_ONLY'
    need(rc==(0 if passed else 2) and proof['receipt_sha256']==receipt,'Recorded predecessor outcome')
    need(op['automatic_retry'] is False and op['cleanup'] is False,'No predecessor retry or cleanup')
    status_path=PRIOR/'runtime-v1/retrieved/logs/runtime.status.json'
    if stages[op['status']]:
        log=json.loads(t.regular_bytes(status_path))
        need(log['known_terminated'] is True and type(log['returncode']) is int
             and log['status'] in ('PASS_COMMAND','FAIL_COMMAND'),'Resolved actual runtime process custody')
        if op['status']!='FAIL_RUNTIME':
            need(log['status']=='PASS_COMMAND' and log['returncode']==0 and log['termination'] is None
                 and not any(log[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',
                    'hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit')),
                 'Post-runtime stage requires a clean command')
        if log['termination'] is not None:
            need(log['termination']['known_terminated'] is True,'Termination outcome is resolved')
    else:need(not status_path.exists(),'No unrecorded predecessor runtime')
    need(ack['acknowledged_operation_status']==op['status'] and ack['acknowledged_operation_returncode']==rc,
         'Acknowledged predecessor outcome unchanged')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,
                operation_status=op['status'],operation_returncode=rc,runtime_sessions_requested=op['runtime_sessions_requested'],
                files={n:t.item(v) for n,v in raw.items()})
'''

ELF_MANIFEST='''
def verify_manifest(manifest):
    need(manifest['schema']=='row-owned-csr-initializers-v1' and manifest['status']=='PASS_SOURCE_INITIALIZERS_ONLY',
         'Exact generated CSR initializer schema')
    need((manifest['width'],manifest['height'],manifest['n'],manifest['nnz'])==(40,25,3000,1259670),'Exact matrix geometry')
    need(manifest['source_matrix_sha256']=='762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
         and manifest['permutation_sha256']=='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182',
         'Exact represented matrix and permutation')
    need(manifest['array_archive']==dict(bytes=6065348,sha256=INPUT_SHA),'Exact CSR archive identity')
    need(manifest['matrix_symbol_order']==list(MATRIX) and manifest['logical_elements_checked']==2624000
         and manifest['matrix_bytes_checked']==7876000,'Closed array order and complete initialized counts')
    need(manifest['all_active_bits_and_original_coordinates_exact'] is True
         and manifest['all_inactive_padding_bits_zero'] is True
         and manifest['ELF_initializer_verification_complete'] is False,'Source-only initializer assertions')
    tiles=manifest['tiles'];need(len(tiles)==manifest['tile_count']==1000,'All authored tiles')
    by_payload={}
    for owner,tile in enumerate(tiles):
        y,x=divmod(owner,40)
        need((tile['owner'],tile['x'],tile['y'])==(owner,x,y) and tile['rows']==[3*owner,3*owner+1,3*owner+2],
             'Complete-row logical ownership')
        need(tile['module']=='matrix/pe_%04d.csl'%owner and set(tile['arrays'])==set(MATRIX),'Closed per-owner module and arrays')
        need(type(tile['nnz']) is int and 0<tile['nnz']<=1310,'Exact bounded row-group occupancy')
        for name,(extent,kind) in MATRIX.items():
            spec=tile['arrays'][name]
            need(spec['extent']==extent and spec['dtype']==kind and spec['bytes']==extent*(4 if kind in ('f4','u4') else 2),
                 'Expected resident CSR object ABI')
            need(spec['all_zero'] is False and re.fullmatch('[0-9a-f]{64}',spec['sha256']) is not None,
                 'Nonzero frozen initialized arrays with exact digests')
        payload=tile['payload_sha256']
        need(re.fullmatch('[0-9a-f]{64}',payload) is not None and payload not in by_payload,'Unique complete CSR payload')
        by_payload[payload]=tile
    need(sum(t['nnz'] for t in tiles)==1259670,'All active coefficient count')
    return by_payload
'''


def derive(name,raw):
    need(sha(raw)==PINS[name],'Pinned tested parent '+name)
    s=raw.decode()
    if name=='elf_initializers.py':
        a=s.index('MATRIX =');b=s.index('\n\n\ndef need',a)
        s=s[:a]+"MATRIX = {'csr_values':(1310,'f4'),'csr_columns':(1310,'u2'),'csr_rowptr':(4,'u4')}\nINPUT_SHA = "+repr(ARRAYS)+s[b:]
        s=s.replace("4 if kind == 'f4' else 2","4 if kind in ('f4','u4') else 2")
        s=s.replace('nine-array','three-array').replace('nine matrix','three CSR').replace('seed0-permuted matrix','seed0-permuted complete-row CSR')
        s=function(s,'verify_manifest','inspect_build',ELF_MANIFEST)
        s=s.replace('3108000','2624000').replace('8976000','7876000')
        s=s.replace('PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS','PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS')
    else:
        s=s.replace('resident-compensated-probe-compile-v1','row-owned1d-spmv-compile-v1')
        s=s.replace('qeq-resident-compensated-probe-20260923-compile-v1','qeq-row-owned1d-spmv-20260923-compile-v1')
        s=s.replace('PASS_COMPILED_RESIDENT_COMPENSATED_PROBE','PASS_COMPILED_ROW_OWNED1D_OPERATOR')
        s=once(s,"CANDIDATE_SHA='2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0'",'CANDIDATE_SHA='+repr(CANDIDATE))
        s=once(s,"INITIALIZER_SHA='fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'",'INITIALIZER_SHA='+repr(INITIALIZER))
        s=once(s,"COMPENSATED_SHA='8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a'\n",'')
        s=function(s,'verify_pair','package_paths' if name=='control.py' else 'verify_sources',CONTRACT)
        if name=='control.py':
            s=once(s,'Guarded resident ABI4 diagnostic source compile control.','Guarded complete-row 1D source compile control.')
            s=once(s,"PRIOR=ROOT/'continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/runtime_control_v1'",
                "PRIOR=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/runtime_control_v1'")
            s=once(s,"COMPENSATED=ROOT/'continuation_research_20260923/compensated_repeat_v1/source_tools'\n",'')
            s=once(s,"CANDIDATE=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/source_tools'",
                "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/source_tools'")
            s=s.replace('qeq-matched-ordinary-checkpoint55-runtime-v1-20260923','qeq-resident-compensated-probe-runtime-v1-20260923')
            s=s.replace('/home/ubuntu/qeq-matched-ordinary-checkpoint55-20260923-runtime-v1','/home/ubuntu/qeq-resident-compensated-probe-20260923-runtime-v1')
            s=function(s,'prior','bootstrap',PRIOR)
            s=function(s,'package_paths','qualification_paths',PACKAGE)
            s=function(s,'qualification_paths','prepare',"""
def qualification_paths():
    return {name:HERE/name for name in ('derive.py','test_control.py','test_initializers.py','tests-v1/result.json')} | {
        'candidate-source-tests':CANDIDATE/'tests-v1/result.json',
        'candidate-derivation-capture':CANDIDATE/'preparation-v1/result.json'}
""")
            s=once(s,"('tests-v1/result.json','candidate-source-tests','candidate-derivation-capture','candidate-snapshot-tests','candidate-snapshot-capture')",
                "('tests-v1/result.json','candidate-source-tests','candidate-derivation-capture')")
            s=once(s,'    # A matched ordinary numerical rejection remains a valid acknowledged predecessor; this operation only compiles.',
                '    # A preserved, terminated and acknowledged predecessor failure is valid; no scientific PASS is assumed.')
            s=once(s,'        compensated_manifest_sha256=COMPENSATED_SHA,predecessor=predecessor)',
                '        initializer_manifest_sha256=INITIALIZER_SHA,predecessor=predecessor)')
            s=once(s,'        compensated_manifest_sha256=COMPENSATED_SHA,predecessor=contract,','        predecessor=contract,')
            gate_sha=sha(derive('elf_initializers.py',ELF.read_bytes()))
            s=once(s,'TRANSPORT_SHA=',"INITIALIZER_HELPER_SHA="+repr(gate_sha)+"\nTRANSPORT_SHA=")
        else:
            s=once(s,'One bounded full 40x25 resident ABI4 diagnostic compile; no runtime.',
                'One bounded 40x25 complete-row 1D compile; no runtime.')
            a=s.index('PARAMS=dict(');b=s.index('\nBOUNDS=',a)
            s=s[:a]+'PARAMS=dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_row_group_nnz=1310)'+s[b:]
            s=function(s,'verify_sources','main',REMOTE_SOURCES)
            s=once(s,"input_arrays_sha256='9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'",'input_arrays_sha256='+repr(ARRAYS))
    compile(s,name,'exec');return s.encode()


def main():
    original={n:(ELF if n=='elf_initializers.py' else BASE/n).read_bytes() for n in PINS}
    outputs={n:derive(n,raw) for n,raw in original.items()}
    need(not any((HERE/n).exists() for n in (*outputs,'changes.diff','derivation.json')),'Fresh additive controls')
    diff=''.join(''.join(difflib.unified_diff(original[n].decode().splitlines(True),outputs[n].decode().splitlines(True),
        fromfile='pinned-parent/'+n,tofile='row-owned1d-compile/'+n)) for n in PINS).encode()
    for n,raw in {**outputs,'changes.diff':diff}.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    record=dict(status='PASS_LOCAL_ROW_OWNED1D_COMPILE_ADAPTER_ONLY',candidate_manifest_sha256=CANDIDATE,
        parent_sha256=PINS,outputs={n:dict(bytes=len(v),sha256=sha(v)) for n,v in outputs.items()},
        diff_sha256=sha(diff),network_connections=0,compile_invocations=0,runtime_invocations=0,
        requires_actual_resident_runtime_receipt_and_exact_ACK=True,predecessor_scientific_success_required=False)
    with (HERE/'derivation.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))


if __name__=='__main__':main()
