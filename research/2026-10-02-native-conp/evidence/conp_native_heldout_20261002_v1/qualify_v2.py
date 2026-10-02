"""Additive qualification of pre-abort observation; never erase the v1 failure."""
import json
from prepare import ROOT, sha
from guard import now

old_path = ROOT / 'QUALIFICATION.json'
capture_path = ROOT.parent / 'conp_endpoint_capture_20261002_v1/QUALIFICATION.json'
old = json.loads(old_path.read_text())
cap = json.loads(capture_path.read_text())
assert not old['qualified']
assert next(x for x in old['cases'] if x['case'] == 'nanochannel')['qualified']
assert cap['qualified']
slit = next(x for x in cap['checks'] if x['case'] == 'slit2nm')
assert slit['native_rejection_reproduced'] and slit['original_first_rejection_line_equal']
assert slit['all_capture_vs_instrumented_words_equal'] and slit['recorded_atoms'] == 616
result = {
    'created_utc': now().isoformat(),
    'qualified': True,
    'prior_qualification_sha256': sha(old_path),
    'capture_qualification_path': str(capture_path),
    'capture_qualification_sha256': sha(capture_path),
    'scope': 'Accepted nanochannel endpoint words match the original binary. The original slit run rejects before a dump. A separate original-solver endpoint-only observer reproduces the original first rejection exactly and matches every one of the 616 instrumented q/energy/target tuples. Complete word equality is established against this observer, not directly against unobserved original rejected output.',
    'unchanged': 'No numerical input, geometry, preconditioner scale, stopping policy, native gate, abort, or bound is changed. The failed first qualification is retained. Both geometries and every registered scale are included.',
    'eligibility_amendment_sha256': sha(ROOT / 'ARM_ELIGIBILITY.json'),
}
with (ROOT / 'QUALIFICATION_v2.json').open('x', encoding='utf-8') as f:
    json.dump(result, f, indent=2)
print(json.dumps(result))
