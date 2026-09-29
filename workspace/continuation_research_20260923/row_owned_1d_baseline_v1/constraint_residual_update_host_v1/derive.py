"""Exact bounded source transform of the preserved cold-start P2 core."""
import hashlib
from pathlib import Path
PARENT=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1/code/core.py')
PARENT_SHA='b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f'

def source():
    raw=PARENT.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned original core')
    text=raw.decode()
    changes=[
      ('y, z, rho = op.precondition(residual, d)', 'y, z, rho, centered, rr, c = op.precondition_recenter(residual, d)'),
      ("('prec_rho', rho)]:", "('prec_rho', rho), ('prec_centered', centered), ('prec_rr', rr), ('prec_c', c)]:"),
      ("require_numeric(np.isfinite(z).all() and np.isfinite(rho) and rho > 0, 'Nonpositive/nonfinite r^T C r')\n        return z, rho",
       "require_numeric(np.isfinite(z).all() and np.isfinite(centered).all() and np.isfinite(rho) and rho >= 0 and np.isfinite(rr) and rr >= 0, 'Invalid constrained residual update')\n        return z, rho, centered, rr"),
      ("z, rho = prec(r, 'INITIAL', 0)", "z, rho, r, _ = prec(r, 'INITIAL', 0)\n    require_numeric(rho > 0, 'Positive initial rho')"),
      ("        p = op.project(p, 'search', 2)\n", ''),
      ("v = op.project(hp, 'operator')", 'v = hp'),
      ("pv = op.dot(p, v, 'pPHp')", 'pv = php'),
      ("r = op.project(op.sub(r, op.mul(alpha, v, 'r_update'), 'r_update'), 'residual', 2)",
       "r = op.sub(r, op.mul(alpha, v, 'r_update'), 'r_update')"),
      ("eta = op.div(op.norm(r, 'recursive_norm'), den, 'recursive_ratio')",
       "z_next, newrho, r, rr = prec(r, 'POST_UPDATE', step)\n        save(state, 'step_r_recentered', r)\n        op.count['sqrt32_recursive_norm'] += 1\n        eta = op.div(np.sqrt(rr, dtype=np.float32), den, 'recursive_ratio')"),
      ("z, rho = prec(r, 'RESTART', step)",
       "z, rho, r, _ = prec(r, 'RESTART', step)\n            require_numeric(rho > 0, 'Positive restart rho')"),
      ("z, newrho = prec(r, 'RECURRENCE', step)",
       "z = z_next\n            require_numeric(newrho > 0, 'Positive continuation rho')"),
    ]
    for old,new in changes:
        if text.count(old)!=1:raise ValueError('Exact source anchor: '+old)
        text=text.replace(old,new)
    compile(text,'constraint_residual_update_core.py','exec')
    return text.encode()

def checkpoint_fragment(text):
    return text[text.index('    def checkpoint('):text.index('    if den == 0:')]
