"""Root-reviewed prelaunch binding for the sole ordinary control; no outcome input."""
import hashlib,importlib.util,json
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def main():
    assert not (H/'runtime-v1').exists(),'No ordinary runtime outcome yet'
    a=load(H/'audit-v1/audit_terminal.py','ordinary_binding_auditor')
    p=load(H/'runtime-tools-v1/provenance.py','ordinary_binding_provenance')
    admission_raw=(H/'admission-v1/admission.json').read_bytes();admission=json.loads(admission_raw)
    assert ident(admission_raw)['sha256']=='baae3ef515cde52a979b2b51d80928c91f605927360371a0eed53c1b00beec38'
    portable=json.loads((H/'portable-tests-v2/result.json').read_bytes());audit=json.loads((H/'audit-tests-v2/result.json').read_bytes())
    assert portable['status']=='PASS_ABI32_PORTABLE_SYNTHETIC_TESTS' and portable['tests_run']==15 and portable['failures']==portable['errors']==0
    assert audit['status']=='PASS_ABI32_PROSPECTIVE_AUDITOR_SYNTHETIC_TESTS' and audit['count']==32 and audit['inherited_groups']==21
    assert ident((H/'test_portable.py').read_bytes())==portable['test_source'] and ident((H/'test_auditor.py').read_bytes())==audit['test_source']
    assert ident((H/'audit-v1/audit_terminal.py').read_bytes())==audit['audit_source']
    arm={k:admission[k] for k in ('accumulation_policy','source_manifest_sha256','static_audit_sha256','source_review_sha256','compile_receipt_sha256','compile_ack_sha256')}
    arm.update(admission_sha256=ident(admission_raw)['sha256'],source_pins=a.SOURCE_PINS.copy())
    b=dict(schema='cho105-ordinary-prospective-auditor-binding-v1',status='PASS_ROOT_REVIEWED_PRELAUNCH_BINDING',
        audit_source=ident((H/'audit-v1/audit_terminal.py').read_bytes()),parent_audit_sha256=a.PARENT_SHA,
        portable_contract=a.CONTRACT_IDENTITY,local_reference_sha256=a.REFERENCE_SHA,runtime_outcomes_observed=False,policies={'2':arm})
    out=H/'binding-v1';out.mkdir();save(out/'binding.json',b)
    raw=(out/'binding.json').read_bytes();sha=ident(raw)['sha256'];a.load_binding(out/'binding.json',sha,2);p.check_binding(raw,sha)
    p.check_admission(admission,2,b)
    p.check_source_static_proofs(admission,json.loads((H/'static-audit-v1/result.json').read_bytes()),json.loads((H/'source-review-v1/result.json').read_bytes()),2)
    receipt=dict(status='PASS_ROOT_REVIEWED_PREOUTCOME_BINDING',created_utc=datetime.now(timezone.utc).isoformat(),binding=ident(raw),
        fixed_deadline_utc='2026-09-30T05:00:00Z',runtime_seconds=3600,custody_seconds=4800,post_custody_audit_publication_seconds=1800,
        new_ordinary_runtime_outcomes_observed=False,old_accurate_selective_outcomes_known=True,source_review_same_author=True,
        qualified_portable_tests=15,qualified_auditor_test_groups=32,inherited_synthetic_groups=21,
        files={n:ident((H/n).read_bytes()) for n in ('PROTOCOL.md','compile_once.py','assemble_admission.py','audit_static.py',
        'audit-v1/audit_terminal.py','runtime-tools-v1/adapter.py','runtime-tools-v1/provenance.py','runtime-tools-v1/remote_runtime.py',
        'portable-v1/driver.py','portable-v1/contract.py','portable-v1/FREEZE.json','portable-tests-v2/result.json','audit-tests-v2/result.json')},
        simulator_admission_pending_runtime_tools_negative_tests=True,numerical_acceptance=False,performance_claimed=False)
    save(out/'review.json',receipt);print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
