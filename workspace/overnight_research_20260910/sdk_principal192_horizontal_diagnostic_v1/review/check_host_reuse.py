"""Local identity proof for unchanged one-product host protocol/watchdogs."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parents[1]
OLD=HERE.parent/'sdk_principal192_diagnostic_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for name in ('simulator_driver.py','elf_gate.py','host/evidence-v1/arrays.npz','host/evidence-v1/manifest.json'):
    assert (HERE/name).read_bytes()==(OLD/name).read_bytes(),name
prior=(OLD/'remote_runner.py').read_text()
expected=prior.replace("ROOT.name=='qeq-sdk-principal192-diagnostic-20260910-v1'","ROOT.name=='qeq-sdk-principal192-horizontal-20260910-v1'")
assert (HERE/'remote_runner.py').read_text()==expected
prior=(OLD/'launch_tiny.py').read_text()
expected=prior.replace("REMOTE='/home/ubuntu/qeq-sdk-principal192-diagnostic-20260910-v1'","REMOTE='/home/ubuntu/qeq-sdk-principal192-horizontal-20260910-v1'")
expected=expected.replace('SDK-derived native hypersparseSpMV phase diagnostic, exact192-row principalH32 and first s product; bounded observer only; no repeated-call qualification, fullwater, fullsolve, redistribution, performance timing or stock-equivalence claim',
 'SDK-derived native hypersparseSpMV horizontal packet-state diagnostic, sameexact192-row principalH32 and first s product; bounded observer only; no algorithmfix, repeated-call qualification, fullwater, fullsolve, redistribution, performance timing or stock-equivalence claim')
expected=expected.replace('Authenticated package received; beginning fresh192-row phase diagnostic.','Authenticated package received; beginning horizontal packet-state diagnostic.')
assert (HERE/'launch_tiny.py').read_text()==expected
prior_test=OLD/'review/operation-tests-20260909T234457133132Z/result.json'
r=json.loads(prior_test.read_text());assert r['status']=='PASS_INDEPENDENT_DIAGNOSTIC_OPERATION_TESTS' and r['tests_run']==44
out=HERE/'review/host-reuse-v1';out.mkdir()
result=dict(status='PASS_EXACT_HOST_PROTOCOL_AND_WATCHDOG_REUSE',prior_44_test_result_sha256=sha(prior_test),
 files={n:sha(HERE/n) for n in ('simulator_driver.py','elf_gate.py','remote_runner.py','launch_tiny.py')},
 scope='Only remote namespace, scope description and progress message changed; no SDK, process, or network calls.')
with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
print(json.dumps(result))
