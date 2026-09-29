"""Require the actual completed local ELF integration before fresh controls only."""
import json
import prepare_outer as p
RECEIPT='138d60653f92a098bc189bb8b6c29040dc4618edbe2a37fdfcf4239258f25be7'
FIXTURE='974053afadb4009a235f629c9e476df9e6078970bfeb1a66f0e08314ec7ddb4b'
PINS={
 'SOURCE_FREEZE.json':'c7ca8db201c630a70fecf5a80a63313c10a2aa32bc1ce424934d1712d2ffdca3',
 'actual-integration-capture-v1/result.json':'f251299914f0405242cca3ec617c67a57f70e32376472b13e8e0da5ce6448d63',
 '../runtime_control_v1_local_staging_v1/local-validation.json':'1f54ea0f22fcc99dced3d2ae0d3398c0deb70d53ba5093146c11f94273ffb15e',
 'actual-real-artifact-main-v1/operation.json':'c9c50da1a7c91ab689292197869b9150c740c139992a9ddf153f9b640ed80299'}
def prepare():
 for n,sha in PINS.items():p.need(p.identity((p.HERE/n).read_bytes())['sha256']==sha,'Actual qualification pin '+n)
 frozen=p.read(p.HERE/'SOURCE_FREEZE.json')
 for n,pin in frozen['final_files'].items():p.need(p.identity((p.HERE/n).read_bytes())==pin,'Frozen reviewed runtime '+n)
 test=p.read(p.HERE/'actual-integration-capture-v1/result.json')
 p.need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Real-artifact preflight tests passed')
 record=p.read(p.HERE/'../runtime_control_v1_local_staging_v1/local-validation.json')
 p.need(record['compile_receipt_sha256']==RECEIPT and record['fixture_manifest_sha256']==FIXTURE
  and record['actual_ELF_and_CSR_checks_before_and_after'] is True and record['SDK_invocations']==0,'Real-artifact test binds exact new compile/input')
 original=p.qualification_paths
 def qualified():
  paths=original();paths['final-qualified-preparer']=p.HERE/'prepare_qualified.py'
  paths.update({'actual-integration-'+n:p.HERE/n for n in PINS});return paths
 p.qualification_paths=qualified
 return p.prepare(RECEIPT,1200,FIXTURE)
if __name__=='__main__':print(json.dumps(prepare(),indent=2))
