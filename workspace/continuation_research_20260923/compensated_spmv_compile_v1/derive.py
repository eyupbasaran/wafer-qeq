"""Generate one compile-only control from the pinned, acknowledged microprobe control."""
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'compensated_arithmetic_probe_v1/control.py'
BASE_SHA = '8e4b7e27c6545214331d32e64779b9b9bca570836774a84cde2f4d78b548f4f8'

def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unique adapter anchor: ' + old[:80])
    return text.replace(old, new, 1)

def derive(raw):
    if hashlib.sha256(raw).hexdigest() != BASE_SHA:
        raise ValueError('Pinned predecessor control')
    s = raw.decode()
    s = replace(s, 'Small guarded compile/runtime operation.', 'Guarded compensated full-operator compile-only operation.')
    s = replace(s, "PRIOR=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/runtime_control_v1'",
        "PRIOR=ROOT/'continuation_research_20260923/compensated_arithmetic_probe_v1'\n"
        "ACK_TEMPLATE=ROOT/'continuation_research_20260923/parallel_checkpoint_screen_v1/runtime_control_v1/acknowledge_once.py'\n"
        "CANDIDATE=ROOT/'continuation_research_20260923/compensated_spmv_candidate_v1'\n"
        "ORIGINAL=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1'\n"
        "CANDIDATE_SHA='e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7'\n"
        "INITIALIZER_SHA='fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'")
    s = replace(s, "PRIOR_RECEIPT='75993cbda59cefdc70069118f7308cf69ce5f9faca3560ba4952029a375b592e'",
        "PRIOR_RECEIPT='0e32735a268a978c033f57b3b94f1e021f72eb329a93e0bdd289b5edfcd208b1'")
    s = replace(s, "PRIOR_JOB='qeq-parallel-checkpoint55-runtime-v1-20260923'", "PRIOR_JOB='qeq-compensated-arithmetic-probe-v1-20260923'")
    s = replace(s, "PRIOR_NAMESPACE='/home/ubuntu/qeq-parallel-checkpoint55-20260923-runtime-v1'", "PRIOR_NAMESPACE='/home/ubuntu/qeq-compensated-arithmetic-probe-20260923-v1'")
    a = s.index('CUSTODY_SOURCE='); b = s.index('\nexec(CUSTODY_SOURCE)', a)
    custody = '''
def validate_custody(operation, lookup):
    count=operation['compile_invocations']; sessions=operation['runtime_sessions_requested']
    need(type(count) is int and count in (0,1) and type(sessions) is int and sessions==0, 'Compile-only bounded counts')
    stages={'FAIL_PREFLIGHT':0,'FAIL_COMPILE':1,'FAIL_MEMORY':1,'FAIL_INITIALIZERS':1,
            'FAIL_POSTCOMPILE':1,'PASS_COMPILED_COMPENSATED_ORDINARY_OPERATOR':1}
    need(operation['status'] in stages and stages[operation['status']]==count, 'Exact compile stage')
    if count:
        status=lookup('logs/compile.status.json')
        need(status['known_terminated'] is True and type(status['returncode']) is int, 'Compiler custody')
        if operation['status']!='FAIL_COMPILE':
            need(status['status']=='PASS_COMMAND' and status['returncode']==0
                 and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',
                     'hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'))
                 and status['termination'] is None, 'Later stage requires successful clean compiler')
'''
    s = s[:a] + 'CUSTODY_SOURCE=' + repr(custody) + s[b:]
    s = s.replace('PASS_MICROTEST_READBACK_ONLY', 'PASS_COMPILED_COMPENSATED_ORDINARY_OPERATOR')
    s = s.replace("PRIOR/'runtime-v1/", "PRIOR/'attempt-v1/")
    s = s.replace('Acknowledged previous q55 operation', 'Acknowledged previous arithmetic microprobe')
    s = replace(s, 'time.time()+480<deadline_epoch', 'time.time()+1500<deadline_epoch')
    s = replace(s, 'Microprobe deadline margin', 'Compile-only deadline margin')
    s = replace(s, "code=changed(code,'child.wait(timeout=1440)','child.wait(timeout=450)')", "need(r.BOUNDS['outer_seconds']==1440,'Pinned bootstrap wait')")
    a = s.index('def prepare():'); b = s.index('\ndef launch():', a)
    prep = '''def package_paths():
    manifest_raw=t.regular_bytes(CANDIDATE/'candidate-v1/manifest.json')
    need(t.sha(manifest_raw)==CANDIDATE_SHA,'Exact reviewed compensated candidate')
    cm=json.loads(manifest_raw)
    initializer_raw=t.regular_bytes(ORIGINAL/'initializer-manifest.json')
    need(t.sha(initializer_raw)==INITIALIZER_SHA,'Preserved original initializer manifest')
    im=json.loads(initializer_raw)
    need(cm['original_sources']==im['sources'],'Candidate binds original source inventory')
    need(len(cm['sources'])==1009 and set(cm['sources'])==set(im['sources']),'Complete candidate source inventory')
    changed_names={n for n in cm['sources'] if cm['sources'][n]!=im['sources'][n]}
    need(changed_names=={'hypersparse_spmv/pe.csl','kernel.csl'},'Only two reviewed source changes')
    actual={p.relative_to(CANDIDATE/'candidate-v1/source').as_posix() for p in (CANDIDATE/'candidate-v1/source').rglob('*') if p.is_file()}
    need(actual==set(cm['sources']),'Closed candidate source tree')
    paths={}
    for name,pin in cm['sources'].items():
        t.safe_name(name);path=CANDIDATE/'candidate-v1/source'/name
        need(t.item(t.regular_bytes(path))==pin,'Exact candidate source: '+name)
        paths['source/'+name]=path
    paths.update({'candidate-manifest.json':CANDIDATE/'candidate-v1/manifest.json',
        'initializer-manifest.json':ORIGINAL/'initializer-manifest.json',
        'changes.diff':CANDIDATE/'candidate-v1/changes.diff',
        'permutation.npz':ORIGINAL/'permutation.npz',
        'remote.py':HERE/'remote.py',
        'process_support.py':PRIOR/'attempt-v1/retrieved/process_support.py',
        'elf_gate.py':PRIOR/'attempt-v1/retrieved/elf_gate.py',
        'elf_initializers.py':ROOT/'continuation_research_20260912/full3000_operator_v1/permutation-compile-v1/retrieved/elf_initializers.py'})
    for name,pin in {'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d',
                     'elf_gate.py':'49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21',
                     'elf_initializers.py':'6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4'}.items():
        need(t.sha(t.regular_bytes(paths[name]))==pin,'Pinned unchanged helper: '+name)
    need(t.sha(t.regular_bytes(paths['permutation.npz']))=='0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182','Pinned permutation')
    return paths

def qualification_paths():
    return {name:HERE/name for name in ('derive.py','test_control.py','tests-v3/result.json')} | {
        'candidate-test-capture':CANDIDATE/'tests-v1/result.json',
        'candidate-derivation-capture':CANDIDATE/'derivation-v1/result.json',
        'directional-model':CANDIDATE/'directional_model/result-v1/result.json',
        'native-microprobe-audit':PRIOR/'numerical-audit-v1.json'}

def prepare():
    prior();paths=package_paths();files={n:t.regular_bytes(p) for n,p in paths.items()}
    qualification={n:t.item(t.regular_bytes(p)) for n,p in qualification_paths().items()}
    for name in ('tests-v3/result.json','candidate-test-capture','candidate-derivation-capture'):
        v=json.loads(t.regular_bytes(qualification_paths()[name]));need(v['returncode']==0,'Local qualification succeeded: '+name)
    need(json.loads(t.regular_bytes(qualification_paths()['directional-model']))['all_12_cases_pass_screen'] is True,'Directional host model passes')
    need(json.loads(t.regular_bytes(qualification_paths()['native-microprobe-audit']))['status']=='PASS_EXACT_CAPTURED_ARITHMETIC_WORDS_ONLY','Native microprobe audit passes')
    pins=dict(files={n:t.item(v) for n,v in files.items()},local_qualification=qualification,
        control=t.item(t.regular_bytes(Path(__file__))),candidate_manifest_sha256=CANDIDATE_SHA)
    need(sum(map(len,files.values()))<=64*1024**2,'Bounded source-only compile package')
    bootstrap();t.save(HERE/'preparation.json',pins)
    print(json.dumps(dict(status='PASS_LOCAL_PREPARATION_ONLY',files=len(files),bytes=sum(map(len,files.values())),network_connections=0)))

def payload():
    pins=json.loads(t.regular_bytes(HERE/'preparation.json'));prior()
    need(pins['control']==t.item(t.regular_bytes(Path(__file__))),'Frozen control')
    files={name:t.regular_bytes(path) for name,path in package_paths().items()}
    need({name:t.item(v) for name,v in files.items()}==pins['files'],'Exact package bytes')
    for name,path in qualification_paths().items():need(t.item(t.regular_bytes(path))==pins['local_qualification'][name],'Frozen local qualification: '+name)
    return files,{}
'''
    s = s[:a] + prep + s[b:]
    s = replace(s, "schema='compensated-arithmetic-probe-v1'", "schema='compensated-spmv-compile-v1'")
    s = replace(s, "compile_invocations=1,runtime_sessions=1,automatic_retry=False,driver_cli=contract['driver_cli'],\n        driver_contract=contract['driver_contract'],files={n:t.item(v) for n,v in files.items()})",
        "compile_invocations=1,runtime_sessions=0,automatic_retry=False,\n        candidate_manifest_sha256=CANDIDATE_SHA,initializer_manifest_sha256=INITIALIZER_SHA,\n        files={n:t.item(v) for n,v in files.items()})")
    s = replace(s, "old=load(PRIOR/'acknowledge_once.py','micro_previous_ack').REMOTE", "need(t.sha(t.regular_bytes(ACK_TEMPLATE))=='dcd40cb321072f99c216788dccbdcaae073cb153f55ff42f706beda44f36adcc','Pinned acknowledgement template')\n    old=load(ACK_TEMPLATE,'compile_previous_ack').REMOTE")
    s = replace(s, "old=old.replace(PRIOR_JOB,r.JOB).replace(PRIOR_NAMESPACE,r.NAMESPACE)",
        "old=old.replace('qeq-parallel-checkpoint55-runtime-v1-20260923',r.JOB).replace('/home/ubuntu/qeq-parallel-checkpoint55-20260923-runtime-v1',r.NAMESPACE)")
    compile(s, 'derived-compile-control', 'exec')
    return s.encode()

if __name__ == '__main__':
    output = derive(BASE.read_bytes())
    with (HERE/'control.py').open('xb') as f:
        f.write(output)
    print('PASS_LOCAL_CONTROL_DERIVATION', hashlib.sha256(output).hexdigest())
