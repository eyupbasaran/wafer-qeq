"""Deterministic local-only adapters of the reviewed compensated compile controls."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'compensated_spmv_compile_v1'
PINS={'control.py':'6a0f01a2d66e97e9e845db24eeb55ca74ba383fea687db24cb028dba20537e23',
      'remote.py':'ced7103420ec09384673e58a23da3781f43e7a45af2043c9d98af64f750ce3ff'}
COMP='e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7'
ORDINARY='14756e8237099890ecd78241b5acf25587ad8c1799c75640751f6b9245f51b3b'

def need(ok,label):
    if not ok:raise ValueError(label)

def once(text,old,new):
    need(text.count(old)==1,'Unique adapter anchor: '+old[:100])
    return text.replace(old,new,1)

def function(text,name,next_name,replacement):
    start=text.index('def '+name+'(');end=text.index('def '+next_name+'(',start)
    return text[:start]+replacement.strip()+'\n\n'+text[end:]

PAIR='''
def verify_pair(candidate,reference,initializer):
    need(candidate['original_sources']==reference['original_sources']==initializer['sources'],
         'Both candidates bind unchanged original source inventory')
    need(candidate['matched_compensated_manifest_sha256']==COMPENSATED_SHA
         and candidate['matched_compensated_sources']==reference['sources'],
         'Baseline binds the exact compensated source reference')
    names=set(candidate['sources'])
    need(len(names)==1009 and names==set(reference['sources'])==set(initializer['sources']),
         'Complete matched source inventories')
    need({n for n in names if candidate['sources'][n]!=reference['sources'][n]}
         =={'hypersparse_spmv/pe.csl'},'Only PE arithmetic differs from compensated candidate')
    need({n for n in names if candidate['sources'][n]!=initializer['sources'][n]}
         =={'hypersparse_spmv/pe.csl','kernel.csl'},'Only PE and common kernel differ from original')
    need(candidate['sources']['kernel.csl']==reference['sources']['kernel.csl'],
         'Common admission guard and kernel byte-identical')
'''

PRIOR='''
def prior(receipt):
    need(isinstance(receipt,str) and len(receipt)==64
         and all(c in '0123456789abcdef' for c in receipt),'Explicit actual predecessor SHA-256 required')
    paths={'result':PRIOR/'runtime-v1/result.json','ack':PRIOR/'acknowledgement-v1/result.json',
           'intent':PRIOR/'runtime-v1/intent.json',
           'receipt':PRIOR/'runtime-v1/retrieved/retrieval-manifest.json'}
    raw={n:t.regular_bytes(p) for n,p in paths.items()}
    records={n:json.loads(v) for n,v in raw.items()}
    result,ack,intent,record=(records[n] for n in ('result','ack','intent','receipt'))
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and type(result['operation_returncode']) is int
         and result['operation_returncode']==0 and result['receipt_sha256']==receipt,
         'Successful complete predecessor runtime retrieval')
    need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job']==PRIOR_JOB
         and ack['receipt_sha256']==receipt and ack['remote_completion_confirmed'] is True
         and ack['all_jobs_received'] is True and ack['shutdown_timer_cancelled'] is True
         and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None,
         'Actual predecessor receipt acknowledged with shutdown disabled')
    need(t.sha(raw['receipt'])==receipt and record['job']==PRIOR_JOB
         and intent['manifest']['remote_namespace']==PRIOR_NAMESPACE,
         'Exact preserved predecessor receipt and namespace')
    # Fresh original runtime verifier, not this module's compile-only adapted verifier.
    rt=load(TRANSPORT,'matched_predecessor_runtime_transport')
    proof=rt.verify_return(PRIOR/'runtime-v1/retrieved',intent['manifest'],PRIOR_JOB,
        dict(job=PRIOR_JOB,returncode=0,guard_phase='awaiting_results',shutdown_armed=False))
    op=proof['operation']
    need(proof['receipt_sha256']==receipt and op['status']=='PASS_PARALLEL_CHECKPOINT_READBACK_ONLY'
         and type(op['compile_invocations']) is int and op['compile_invocations']==0
         and type(op['runtime_sessions_requested']) is int and op['runtime_sessions_requested']==1,
         'Completed single runtime predecessor; numerical outcome is separately audited')
    need(ack['acknowledged_operation_status']==op['status']
         and ack['acknowledged_operation_returncode']==0,'Acknowledged predecessor outcome unchanged')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,
                files={n:t.item(v) for n,v in raw.items()})
'''

QUALIFICATION='''
def qualification_paths():
    return {name:HERE/name for name in ('derive.py','test_control.py','tests-v1/result.json')} | {
        'candidate-transform-tests':CANDIDATE/'tests-transform-v1/result.json',
        'candidate-generated-tests':CANDIDATE/'tests-generated-v1/result.json',
        'candidate-derivation-capture':CANDIDATE/'derivation-v1/result.json'}

def prepare(receipt):
    predecessor=prior(receipt);paths=package_paths();files={n:t.regular_bytes(p) for n,p in paths.items()}
    qualification={n:t.item(t.regular_bytes(p)) for n,p in qualification_paths().items()}
    for name in ('tests-v1/result.json','candidate-transform-tests','candidate-generated-tests',
                 'candidate-derivation-capture'):
        v=json.loads(t.regular_bytes(qualification_paths()[name]))
        need(type(v['returncode']) is int and v['returncode']==0 and v['known_terminated'] is True
             and v['passed'] is True and v['failure'] is None,'Local qualification succeeded: '+name)
    # Ordinary numerical rejection is a valid control result, not a preparation failure.
    pins=dict(files={n:t.item(v) for n,v in files.items()},local_qualification=qualification,
        control=t.item(t.regular_bytes(Path(__file__))),candidate_manifest_sha256=CANDIDATE_SHA,
        compensated_manifest_sha256=COMPENSATED_SHA,predecessor=predecessor)
    need(sum(map(len,files.values()))<=64*1024**2,'Bounded source-only compile package')
    bootstrap();t.save(HERE/'preparation.json',pins)
    print(json.dumps(dict(status='PASS_LOCAL_PREPARATION_ONLY',files=len(files),
        bytes=sum(map(len,files.values())),network_connections=0)))

def payload():
    pins=json.loads(t.regular_bytes(HERE/'preparation.json'))
    predecessor=prior(pins['predecessor']['receipt_sha256'])
    need(predecessor==pins['predecessor'],'Frozen predecessor receipt, ACK and custody files')
    need(pins['control']==t.item(t.regular_bytes(Path(__file__))),'Frozen control')
    files={name:t.regular_bytes(path) for name,path in package_paths().items()}
    need({name:t.item(v) for name,v in files.items()}==pins['files'],'Exact package bytes')
    for name,path in qualification_paths().items():
        need(t.item(t.regular_bytes(path))==pins['local_qualification'][name],'Frozen local qualification: '+name)
    return files,predecessor
'''

def derive(name,raw):
    need(hashlib.sha256(raw).hexdigest()==PINS[name],'Authenticated parent '+name)
    text=raw.decode()
    text=text.replace('PASS_COMPILED_COMPENSATED_ORDINARY_OPERATOR','PASS_COMPILED_MATCHED_ORDINARY_OPERATOR')
    text=text.replace("CANDIDATE_SHA='"+COMP+"'","CANDIDATE_SHA='"+ORDINARY+"'\nCOMPENSATED_SHA='"+COMP+"'")
    text=text.replace('compensated-spmv-compile-v1','matched-ordinary-spmv-compile-v1')
    text=text.replace('qeq-compensated-spmv-20260923-compile-v1','qeq-matched-ordinary-spmv-20260923-compile-v1')
    if name=='remote.py':
        text=once(text,'"""One bounded full 40x25 compensated ordinary-operator compile; no runtime."""',
            '"""One bounded full 40x25 matched ordinary control compile; no runtime."""')
        text=once(text,'def verify_sources(root,manifest):',PAIR.strip()+'\n\ndef verify_sources(root,manifest):')
        text=once(text,"    initializer=json.loads((root/'initializer-manifest.json').read_text())",
            "    initializer=json.loads((root/'initializer-manifest.json').read_text())\n"
            "    need(identity(root/'compensated-reference-manifest.json')['sha256']==COMPENSATED_SHA\n"
            "         ==manifest['compensated_manifest_sha256'],'Exact compensated reference manifest')\n"
            "    reference=json.loads((root/'compensated-reference-manifest.json').read_text())\n"
            "    verify_pair(candidate,reference,initializer)\n"
            "    need(identity(root/'changes.diff')==candidate['diff']\n"
            "         and identity(root/'matched-changes.diff')==candidate['matched_compensated_diff'],'Exact reviewed source diffs')")
        text=text.replace('Exact compensated source manifest','Exact matched ordinary source manifest')
    else:
        text=once(text,'"""Guarded compensated full-operator compile-only operation. No retries, cleanup or shutdown."""',
            '"""Guarded matched ordinary compile control. No retries, runtime, cleanup or shutdown."""')
        text=once(text,"PRIOR=ROOT/'continuation_research_20260923/compensated_arithmetic_probe_v1'",
            "PRIOR=ROOT/'continuation_research_20260923/compensated_checkpoint_screen_v1/runtime_control_v1'\n"
            "SUPPORT_ROOT=ROOT/'continuation_research_20260923/compensated_arithmetic_probe_v1'\n"
            "COMPENSATED=ROOT/'continuation_research_20260923/compensated_spmv_candidate_v1'")
        text=once(text,"CANDIDATE=ROOT/'continuation_research_20260923/compensated_spmv_candidate_v1'",
            "CANDIDATE=ROOT/'continuation_research_20260923/matched_ordinary_candidate_v1'")
        text=once(text,"PRIOR_RECEIPT='0e32735a268a978c033f57b3b94f1e021f72eb329a93e0bdd289b5edfcd208b1'\n",'')
        text=once(text,"PRIOR_JOB='qeq-compensated-arithmetic-probe-v1-20260923'",
            "PRIOR_JOB='qeq-compensated-checkpoint55-runtime-v1-20260923'")
        text=once(text,"PRIOR_NAMESPACE='/home/ubuntu/qeq-compensated-arithmetic-probe-20260923-v1'",
            "PRIOR_NAMESPACE='/home/ubuntu/qeq-compensated-checkpoint55-20260923-runtime-v1'")
        text=function(text,'prior','bootstrap',PRIOR)
        text=once(text,'def package_paths():',PAIR.strip()+'\n\ndef package_paths():')
        text=once(text,"    im=json.loads(initializer_raw)",
            "    im=json.loads(initializer_raw)\n"
            "    reference_raw=t.regular_bytes(COMPENSATED/'candidate-v1/manifest.json')\n"
            "    need(t.sha(reference_raw)==COMPENSATED_SHA,'Exact compensated reference manifest')\n"
            "    verify_pair(cm,json.loads(reference_raw),im)")
        text=once(text,"        'changes.diff':CANDIDATE/'candidate-v1/changes.diff',",
            "        'changes.diff':CANDIDATE/'candidate-v1/changes.diff',\n"
            "        'matched-changes.diff':CANDIDATE/'candidate-v1/matched-changes.diff',\n"
            "        'compensated-reference-manifest.json':COMPENSATED/'candidate-v1/manifest.json',")
        text=text.replace("'process_support.py':PRIOR/","'process_support.py':SUPPORT_ROOT/")
        text=text.replace("'elf_gate.py':PRIOR/","'elf_gate.py':SUPPORT_ROOT/")
        text=once(text,"    return paths\n\ndef qualification_paths():",
            "    need(t.item(t.regular_bytes(paths['changes.diff']))==cm['diff']\n"
            "         and t.item(t.regular_bytes(paths['matched-changes.diff']))==cm['matched_compensated_diff'],\n"
            "         'Exact reviewed source diffs')\n"
            "    return paths\n\ndef qualification_paths():")
        text=function(text,'qualification_paths','launch',QUALIFICATION)
        text=once(text,'candidate_manifest_sha256=CANDIDATE_SHA,initializer_manifest_sha256=INITIALIZER_SHA,',
            'candidate_manifest_sha256=CANDIDATE_SHA,initializer_manifest_sha256=INITIALIZER_SHA,\n'
            '        compensated_manifest_sha256=COMPENSATED_SHA,predecessor=contract,')
        text=once(text,"'prior_receipt='+repr(PRIOR_RECEIPT)","'prior_receipt='+repr(contract['receipt_sha256'])")
        text=once(text,"    p.add_argument('--receipt');a=p.parse_args()",
            "    p.add_argument('--receipt');p.add_argument('--prior-receipt');a=p.parse_args()")
        text=once(text,"if a.mode=='prepare':prepare()","if a.mode=='prepare':prepare(a.prior_receipt)")
        text=text.replace('Exact reviewed compensated candidate','Exact reviewed matched ordinary candidate')
    compile(text,name,'exec')
    return text.encode()

def main():
    outputs={name:derive(name,(BASE/name).read_bytes()) for name in PINS}
    need(not any((HERE/n).exists() for n in (*outputs,'derivation.json')),'Fresh additive outputs')
    for name,raw in outputs.items():
        with (HERE/name).open('xb') as stream:stream.write(raw)
    result=dict(status='PASS_LOCAL_COMPILE_ADAPTER_DERIVATION_ONLY',network_connections=0,
        compile_invocations=0,runtime_invocations=0,parent_sha256=PINS,
        outputs={n:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for n,v in outputs.items()},
        requires_explicit_actual_predecessor_receipt_and_ack=True)
    with (HERE/'derivation.json').open('x') as stream:json.dump(result,stream,indent=2)
    print(json.dumps(result))

if __name__=='__main__':main()
