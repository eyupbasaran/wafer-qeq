"""Balanced cost comparison with the exact all420-qualified numerical engine."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;QUAL=ROOT/'lattice_endpoint_qualification_20261001_v1';OLD=ROOT/'neutralized_controls_20261001_v1'
for name in ('common.py','io_contract.py','engines.py','candidate.py','repair_audit.py','campaign.py','audit.py','run_audits.py'):
    raw=(QUAL/name).read_bytes()
    if name=='common.py':
        assert raw.count(b'REPEATS=1')==1;raw=raw.replace(b'REPEATS=1',b'REPEATS=5')
    with (HERE/name).open('xb') as f:f.write(raw)
for name in ('run_campaign.py','reconcile.py'):
    with (HERE/name).open('xb') as f:f.write((OLD/name).read_bytes())
p=json.loads((QUAL/'PROTOCOL.json').read_bytes())
p.update(schema='prospective-qualified-lattice-balanced-cost-v1',repeats=5,planned_endpoints=2100,
    question='With the exact five-case-qualified common endpoint policy, what are total paid sequence costs against every strong control?',
    order='Five serial balanced cyclic rotations per case, fresh bounded process per case/repeat, same five arms and all84 frames.',
    decision='Every frame independently accepted, median sequence saving >=10%, every paired repeat faster, and nonoverlapping observed ranges. Descriptive consistency only, not inferential significance. Report all methods and all cases, including failed comparisons. No general speedup or novelty claim.',
    exposed_data='All five cases and controls are exposed by the preceding complete420-endpoint qualification. This is a controlled repetition study on fixed inputs, not new physical samples or held-out data.',
    qualification_source='lattice_endpoint_qualification_20261001_v1 complete420 online and independently accepted endpoints, exact rational prefix reconstruction, unchanged original gates, full paid ledgers; no full H or library recurrence replay',
    not_claimed=['new theory','unseen cases','independent physical repetitions','full solver recurrence replay','native qualification','publication readiness'])
p['limits'].update(shards=25,full_campaign_and_closure_reserve_seconds=7200)
with (HERE/'PROTOCOL.json').open('x') as f:json.dump(p,f,indent=2)
print('CREATED_EXACT_QUALIFIED_ENGINE_BALANCED_COMPARISON')
