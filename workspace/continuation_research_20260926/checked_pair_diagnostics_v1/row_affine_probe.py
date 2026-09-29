"""Check the exploratory exact row-cost pattern against both raw epochs."""
import hashlib
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
path = HERE/'result-v1/owner-data.npz'
raw = path.read_bytes()
assert hashlib.sha256(raw).hexdigest() == '4710e379dbbc901223cc7ba724d486fa15305bd32d890d1686ec8de2ce0db4a9'
with np.load(path, allow_pickle=False) as archive:
    values = {key: archive[key].copy() for key in archive.files}
n = values['csr_terms']
fits = {}
for arm, slope in [('dense', 154), ('sparse', 171)]:
    for epoch in (1, 2):
        y = values[f'{arm}__H{epoch}_rows']
        residual = y - (slope*n + 337)
        assert y.dtype == np.int64 and y.shape == n.shape == (1000,)
        assert np.all(residual == 0)
        fits[f'{arm}_H{epoch}'] = dict(owners=1000, cycles_per_term=slope,
                                      fixed_cycles=337, maximum_absolute_residual=int(np.abs(residual).max()))
for epoch in (1, 2):
    assert np.array_equal(values[f'sparse__H{epoch}_rows']-values[f'dense__H{epoch}_rows'], 17*n)
result = dict(status='PASS_EXACT_EMPIRICAL_ROW_COST_IDENTITY', fits=fits,
              sparse_extra_cycles_per_term=17,
              same_owner_two_H_row_penalty_root999=int(34*n[999]),
              scope='Post-hoc identity on this already observed checked pair; not a universal machine model.',
              cause_proven=False, new_candidate_speedup_proven=False,
              input_sha256=hashlib.sha256(raw).hexdigest(),
              source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
with (HERE/'row-affine-result-v1.json').open('x', encoding='utf8') as stream:
    json.dump(result, stream, indent=2)
print(json.dumps(result, indent=2))
