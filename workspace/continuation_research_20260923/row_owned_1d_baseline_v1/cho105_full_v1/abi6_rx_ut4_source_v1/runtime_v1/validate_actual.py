"""Deferred real-new-compile smoke test; environment/SDK stand-in only."""
import argparse,json,sys,types
from unittest import mock
import prepare_outer as p
HARNESS_SHA='5eae12f40d67d91eb6d904164e653e18dbbe3e78559f90d443afd0ece7f0f80d'
def validate(receipt,fixture):
 staging=p.HERE.parent/'runtime_control_v1_local_staging_v1'
 p.need(not staging.exists() and not p.OUT.exists(),'Fresh same-depth staging before operational preparation')
 with mock.patch.object(p,'OUT',staging),mock.patch('subprocess.Popen',side_effect=AssertionError('No process')),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
  prepared=p.prepare(receipt,1200,fixture)
  with (staging/'DO_NOT_LAUNCH.txt').open('x') as f:f.write('Local real-artifact staging; never launch. No SDK execution.\n')
  old=list(sys.path);sys.path.insert(0,str(staging))
  try:
   launch=p.load(staging/'launch_once.py','uninstrumented_actual_launch');ack=p.load(staging/'acknowledge_once.py','uninstrumented_actual_ack')
   p.need(launch.WORKSPACE==p.ROOT and launch.TRANSPORT==ack.TRANSPORT,'Same-depth launch/ACK imports')
   launch.prior();files,proof=launch.payload()
   p.need(launch.remote.validate_provenance(files)==proof,'Actual full compiled package')
   compile(launch.bootstrap(),'uninstrumented-detached-bootstrap','exec')
  finally:sys.path[:]=old
 parent=p.HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v3/real_remote_main.py'
 raw=parent.read_bytes();p.need(p.identity(raw)['sha256']==HARNESS_SHA,'Qualified real-ELF environment harness')
 text=raw.decode()
 text=p.replace(text,'H_applications_max=825','H_applications_max=400')
 text=p.replace(text,'d2h_calls=32','d2h_calls=27')
 helper=types.ModuleType('uninstrumented_real_ELF_harness');helper.__file__=str(parent)
 exec(compile(text,str(parent)+':ABI6-400H-27reads','exec'),helper.__dict__)
 rc,op,calls,modules=helper.exercise(files['remote_once.py'],files,p.HERE/'actual-real-artifact-main-v1',p.SCHEMA)
 p.need(rc==0 and op['status']==p.RUNTIME_STATUS and len(calls)==1,'Real new ELF/CSR pre/post surround one SDK stand-in')
 p.need(modules==['screen_elf_gate','screen_elf_initializers'],'Real packaged ELF/initializer modules')
 p.need(not p.OUT.exists() and not (staging/'runtime-v1').exists(),'No operational controls or SDK attempt')
 report=dict(status='PASS_ACTUAL_UNINSTRUMENTED_ABI6_PREPARATION_STAGING_ONLY',compile_receipt_sha256=receipt,
  fixture_manifest_sha256=fixture,preparation_sha256=p.identity((staging/'preparation.json').read_bytes())['sha256'],
  network_connections=0,SDK_invocations=0,standin_H_applications_max=400,standin_D2H_calls=27,
  actual_ELF_and_CSR_checks_before_and_after=True,numerical_capture_produced=False)
 p.write(staging/'local-validation.json',report);print(json.dumps(report,indent=2));return report
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--compile-receipt-sha256',required=True);a.add_argument('--fixture-manifest-sha256',required=True)
 v=a.parse_args();validate(v.compile_receipt_sha256,v.fixture_manifest_sha256)
