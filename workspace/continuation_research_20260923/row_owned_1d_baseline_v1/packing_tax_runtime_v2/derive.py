"""Deterministic additive v2 source only; never prepares or launches a runtime."""
import ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;PARENT=HERE.parent/'packing_tax_runtime_v1'
PINS={'prepare.py':'55e24853e6e8e250a82b33f36d02769afb76af3b3ce8062c6cebea6c5ee30b27',
 'finalize.py':'f919086473e78f2557c52607cc9443beee241902f6dc0fef140b066309fba8d1'}
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('Exact source anchor '+repr(a))
    return s.replace(a,b,1)
PRIOR='''def prior():
    preparation=json.loads(t.regular_bytes(HERE/'preparation.json'))
    for name,pin in preparation['outputs'].items():
        t.need(t.item(t.regular_bytes(HERE/name))==pin,'Frozen runtime helper: '+name)
    for name,source in preparation['local_qualification'].items():
        t.need(t.item(t.regular_bytes(Path(source['path'])))==source['identity'],'Frozen qualification: '+name)
    source=preparation['local_qualification']['timeout-predecessor']['path']
    proof=module(Path(source),'packing_v2_closed_predecessor').verify()
    t.need(proof==dict(job=remote.PRIOR_JOB,namespace=PRIOR_NAMESPACE,receipt_sha256=PRIOR_RECEIPT_SHA),'Exact prior timeout receipt')
    return proof
'''
HOOK='''    import predecessor
    launch=made['launch_once.py'].decode()
    launch=b.assignment(launch,'PRIOR_NAMESPACE',predecessor.NAMESPACE)
    launch=b.assignment(launch,'PRIOR_RECEIPT_SHA',predecessor.RECEIPT)
    launch=b.once(launch,b.function(launch,'prior'),PRIOR_FUNCTION.strip())
    made['launch_once.py']=launch.encode()
    remote=made['remote_once.py'].decode()
    remote=b.assignment(remote,'PRIOR_JOB',predecessor.JOB)
    made['remote_once.py']=remote.encode()
'''
def generated():
    old={}
    for name,sha in PINS.items():
        raw=(PARENT/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError('Pinned parent '+name)
        old[name]=raw.decode()
    s=old['prepare.py']
    for a,b in [('packing_tax_runtime_control_v1','packing_tax_runtime_control_v2'),
      ('qeq-packing-tax1pe-runtime-v1-20260923','qeq-packing-tax1pe-runtime-v2-20260923'),
      ('/home/ubuntu/qeq-packing-tax1pe-20260923-runtime-v1','/home/ubuntu/qeq-packing-tax1pe-20260923-runtime-v2'),
      ("SCHEMA='packing-tax1pe-runtime-v1'","SCHEMA='packing-tax1pe-runtime-v2'"),
      ('runtime_seconds=600,runner_seconds=780,outer_seconds=840,transport_seconds=1080','runtime_seconds=1800,runner_seconds=1980,outer_seconds=2040,transport_seconds=2280')]:s=once(s,a,b)
    # Parent scalar runtime already has the approved 1800/1980/2040 limits.
    lines=s.splitlines(True)
    removed=[x for x in lines if x.startswith('    fn=b.once(fn,')]
    if len(removed)!=4:raise ValueError('Exactly four 600-second downsizing edits')
    s=''.join(x for x in lines if not x.startswith('    fn=b.once(fn,'))
    s=once(s,'    for name,raw in made.items():compile(raw,name,\'exec\')',HOOK+"    for name,raw in made.items():compile(raw,name,'exec')")
    s=once(s,"def qualification_paths():",'PRIOR_FUNCTION='+repr(PRIOR)+'\n\ndef qualification_paths():')
    a="('prepare.py','finalize.py','test_control.py','test_integration.py','PROTOCOL.md','tests-v2/result.json','integration-tests-v2/result.json')"
    b="('prepare.py','finalize.py','derive.py','test_control.py','PROTOCOL.md','tests-v1/result.json')"
    s=once(s,a,b)
    s=once(s,"    pin(AUDITOR,AUDITOR_SHA)","    paths['timeout-predecessor']=HERE/'predecessor.py'\n    paths['v1-integration-source']=BASE/'packing_tax_runtime_v1/test_integration.py'\n    pin(AUDITOR,AUDITOR_SHA)")
    s=once(s,"admission=compile_gate(receipt);host()","admission=compile_gate(receipt);host()\n    import predecessor\n    predecessor.verify()")
    s=once(s,"('tests-v2/result.json','integration-tests-v2/result.json','candidate-native-tests')","('tests-v1/result.json','candidate-native-tests')")
    s=once(s,'runtime_sessions=0,automatic_retry=False,word_audit_pending=True,NoC_measured=False)',
      "runtime_sessions=0,automatic_retry=False,word_audit_pending=True,NoC_measured=False,\n        manual_fresh_operation_after_timeout=True,prior_timeout_receipt=predecessor.RECEIPT)")
    f=once(old['finalize.py'],"'Fixed600-second SDK operation'","'Fixed1800-second SDK operation'")
    f=once(f,"'packing-tax-final-audit-v1'","'packing-tax-final-audit-v2'")
    out={'prepare.py':s.encode(),'finalize.py':f.encode()}
    for n,raw in out.items():compile(raw,n,'exec')
    return old,out
def main():
    old,out=generated()
    for name in out:
        if (HERE/name).exists():raise ValueError('No overwrite '+name)
    for n,raw in out.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(old[n].splitlines(True),raw.decode().splitlines(True),fromfile='v1/'+n,tofile='v2/'+n)) for n,raw in out.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    print(json.dumps({'status':'PASS_SOURCE_DERIVATION_ONLY','files':{n:hashlib.sha256(raw).hexdigest() for n,raw in out.items()},'network_connections':0,'SDK_sessions':0},indent=2))
if __name__=='__main__':main()
