"""Additive final v3 source snapshot after actual-artifact integration."""
import difflib,json
import derive as d
def freeze():
    made=d.outputs()
    for n,b in made.items():d.need((d.HERE/n).read_bytes()==b,'Final exact source '+n)
    d.need(made['driver.py']==d.original('driver.py'),'Entire driver unchanged')
    capture=(d.HERE/'tests-v2/result.json').read_bytes();test=json.loads(capture)
    d.need(test['passed'] and test['known_terminated'] and test['returncode']==0 and test['failure'] is None,'Actual real-artifact tests')
    success=json.loads((d.HERE/'real-artifact-main-v2/operation.json').read_bytes());negative=json.loads((d.HERE/'old-args-negative-v1/operation.json').read_bytes())
    d.need(success['status']=='PASS_CHO105_PAIRED_AUXILIARY_TERMINAL_READBACK_ONLY' and success['runtime_sessions_requested']==1,'SDK stand-in reached with pre/post real ELF checks')
    d.need(negative['status']=='FAIL_PREFLIGHT' and negative['runtime_sessions_requested']==0 and 'Exact parameter key set' in negative['error'],'Negative old-argument control reproduced')
    delta=''.join(''.join(difflib.unified_diff(d.original(n).decode().splitlines(True),b.decode().splitlines(True),fromfile='preserved-runtime_v2/'+n,tofile='final-runtime_v3/'+n)) for n,b in made.items() if n.endswith('.py') and b!=d.original(n))
    files={n:d.identity(b) for n,b in made.items()}
    for n in ('derive.py','test_actual.py','real_remote_main.py','PROTOCOL.md','freeze_final.py'):files[n]=d.identity((d.HERE/n).read_bytes())
    r=dict(status='PASS_FINAL_V3_SOURCE_FREEZE_NO_SDK_EXECUTION',parent_v2_freeze_sha256=d.FREEZE_SHA,final_files=files,
        supersedes_initial_source_snapshot_only=['derivation.json','changes.diff'],final_diff=d.identity(delta.encode()),tests=d.identity(capture),
        driver_byte_identical=True,real_ELF_inspect_and_recheck_used=True,real_initializer_pre_and_post_checks_used=True,
        mocked_scope='Linux environment/ownership, resources, SDK image/helper identity, SDK command with authenticated preserved generated ELF fixtures; no numerical output',
        SDK_invocations=0,network_connections=0,success_is_synthetic_not_native=True)
    for name,b in [('final-v3.diff',delta.encode()),('FINAL_SOURCE_FREEZE.json',(json.dumps(r,indent=2,sort_keys=True)+'\n').encode())]:
        with (d.HERE/name).open('xb') as f:f.write(b)
    print(json.dumps(dict(status=r['status'],freeze=d.identity((d.HERE/'FINAL_SOURCE_FREEZE.json').read_bytes()),diff=r['final_diff']),indent=2))
if __name__=='__main__':freeze()
