"""Deferred full actual preparation smoke check. Root invokes only after compile+ACK."""
import argparse,json,sys
from unittest import mock
import prepare_outer as p
def validate(receipt,fixture):
    staging=p.HERE.parent/'runtime_control_v1_local_staging_v1'
    p.need(not staging.exists() and not p.OUT.exists(),'Fresh local staging and unprepared operational control')
    with mock.patch.object(p,'OUT',staging),mock.patch('subprocess.Popen',side_effect=AssertionError('No process in local staging')),mock.patch('subprocess.run',side_effect=AssertionError('No process in local staging')):
        result=p.prepare(receipt,1200,fixture)
        with (staging/'DO_NOT_LAUNCH.txt').open('x') as f:f.write('Complete local actual-evidence preparation only; never launch.\n')
        old=list(sys.path);sys.path.insert(0,str(staging))
        try:
            launch=p.load(staging/'launch_once.py','centered_actual_staging_launch');ack=p.load(staging/'acknowledge_once.py','centered_actual_staging_ack')
            p.need(launch.WORKSPACE==p.ROOT and launch.TRANSPORT==ack.TRANSPORT,'Actual same-depth import paths')
            launch.prior();files,proof=launch.payload();p.need(launch.remote.validate_provenance(files)==proof,'Actual complete centered package')
            compile(launch.bootstrap(),'centered-detached-bootstrap','exec')
        finally:sys.path[:]=old
    parent=p.HERE.parents[1]/'paired_auxiliary_source_v1/runtime_v3'
    frozen=(parent/'FINAL_SOURCE_FREEZE.json').read_bytes();p.need(p.identity(frozen)['sha256']=='1e32d109a12cb74a96c29d660268782f20b14d71158f0c53da58a57be7fba883','Qualified real-ELF test harness')
    helper=p.load(parent/'real_remote_main.py','centered_actual_real_ELF_harness',json.loads(frozen)['final_files']['real_remote_main.py']['sha256'])
    rc,operation,calls,modules=helper.exercise(files['remote_once.py'],files,p.HERE/'actual-real-artifact-main-v1',p.SCHEMA)
    p.need(rc==0 and operation['status']==p.RUNTIME_STATUS and len(calls)==1,'Real pre/post ELF and CSR checks surround one SDK stand-in')
    p.need(modules==['screen_elf_gate','screen_elf_initializers'],'Real packaged audit modules loaded')
    p.need(not p.OUT.exists() and not (staging/'runtime-v1').exists(),'No operational controls or SDK attempt')
    report=dict(status='PASS_ACTUAL_CENTERED_FPOPS_OUTLINE_PREPARATION_STAGING_ONLY',compile_receipt_sha256=receipt,fixture_manifest_sha256=fixture,
        preparation_sha256=p.identity((staging/'preparation.json').read_bytes())['sha256'],network_connections=0,SDK_invocations=0,staging_never_launch=True)
    p.write(staging/'local-validation.json',report);print(json.dumps(report,indent=2));return report
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--compile-receipt-sha256',required=True);a.add_argument('--fixture-manifest-sha256',required=True);v=a.parse_args();validate(v.compile_receipt_sha256,v.fixture_manifest_sha256)
