"""Preserve failed v1; qualify unchanged rules against FP64-aware audit."""
from common import *
old=(HERE/'qualify.py').read_text()
new=old.replace('from check_proposals import','from check_proposals_v2 import').replace("'QUALIFICATION.json'","'QUALIFICATION_V2.json'")
need(old!=new and not (HERE/'qualify_v2.py').exists(),'Fresh mechanical qualification namespace')
with (HERE/'qualify_v2.py').open('x',encoding='utf8') as f:f.write(new)
save(HERE/'PREPARATION_REPAIR.json',dict(status='KNOWN_TERMINATED_SYNTHETIC_AUDIT_FAILURE_V1',
    explanation='Old rational prefix replay assumed fsum decision totals remain exact. Extreme FP32 dynamic range disproves that assumption: a subnormal adjustment can improve the exact rational sum but disappear in its binary64 rounding. New independent replay explicitly rounds each decision total and L1 to binary64; proposal algorithm and all real-case gates are unchanged.',
    source_sha256={p.name:sha(p) for p in (HERE/'check_proposals.py',HERE/'check_proposals_v2.py',HERE/'qualify.py',HERE/'qualify_v2.py',HERE/'proposals.py')},
    failed_capture=read(HERE/'qualification-capture-v1/result.json'),real_case_proposals=0,
    qualification_scope='Adversarial finite FP32 vectors, including overflow; not evidence of a failure on the prior accepted QEq vectors. Exact rational neutrality is audited separately from rounded proposal decisions.'))
