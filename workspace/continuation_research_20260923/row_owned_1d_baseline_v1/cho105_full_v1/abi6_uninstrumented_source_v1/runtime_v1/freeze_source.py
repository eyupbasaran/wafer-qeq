"""Freeze only locally tested deferred adapter sources; no fixture/controls/SDK."""
import difflib,json
import derive as d
def freeze():
 out=d.outputs()
 for n,b in out.items():d.need((d.HERE/n).read_bytes()==b,'Current exact derived bytes '+n)
 result=json.loads((d.HERE/'tests-v2/result.json').read_bytes())
 d.need(result['passed'] is True and result['known_terminated'] is True and result['returncode']==0 and result['failure'] is None,'Bounded source/mocked terminal tests')
 d.need(not (d.HERE/'fixture-v1').exists() and not (d.HERE.parent/'runtime_control_v1').exists(),'No actual fixture or operational controls generated')
 names=tuple(out)+('derive.py','test_derivation.py','test_all.py','validate_actual.py','PROTOCOL.md','freeze_source.py','tests-v2/result.json')
 value=dict(status='PASS_SOURCE_READY_ACTUAL_NEW_COMPILE_INTEGRATION_DEFERRED',
  candidate_manifest_sha256=d.CANDIDATE_SHA,accepted_parent_audit_sha256=d.ACCEPTED_SHA,
  final_files={n:d.identity((d.HERE/n).read_bytes()) for n in names},QFP_required=False,
  full_CSR_readback_required=True,actual_new_ELF_remote_main_smoke_test_pending=True,
  actual_runtime_controls_prepared=False,SDK_sessions=0,network_connections=0)
 with (d.HERE/'SOURCE_FREEZE.json').open('x') as f:json.dump(value,f,indent=2)
 diff=''
 for n,b in out.items():
  old={'prepare_outer.py':'prepare_outer_v3.py','finalize_outer.py':'finalize_outer_v3.py'}.get(n,n)
  diff+=''.join(difflib.unified_diff(d.original(old).decode().splitlines(True),b.decode().splitlines(True),fromfile='accepted-ABI6/'+old,tofile='uninstrumented/'+n))
 with (d.HERE/'final-changes.diff').open('x') as f:f.write(diff)
 print(json.dumps(dict(status=value['status'],source_freeze=d.identity((d.HERE/'SOURCE_FREEZE.json').read_bytes())),indent=2))
if __name__=='__main__':freeze()
