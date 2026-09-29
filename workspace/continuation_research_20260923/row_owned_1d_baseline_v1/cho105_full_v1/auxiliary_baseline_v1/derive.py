"""Explicit matched-arithmetic auxiliary kernel derivative; generation never solves."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PARENT=ROOT/'continuation_research_20260911/reliable_auxiliary_v1/kernel.py'
PARENT_SHA='1be1488d1fed68389222d90d21b119cafb7c074d7bf88d0ea2fb55337c099aba'

def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(s,a,b):need(s.count(a)==1,'Exact source anchor '+a[:80]);return s.replace(a,b,1)

def source(optimized=True):
    need(type(optimized) is bool,'Explicit faithful or optimized derivative')
    raw=PARENT.read_bytes();need(identity(raw)['sha256']==PARENT_SHA,'Pinned reliable auxiliary policy')
    s=raw.decode()
    s=once(s,'return np.sum(np.ascontiguousarray(terms), dtype=F)','return _matched_sum(np.ascontiguousarray(terms))')
    s=once(s,'out = H @ v',"out = _matched_product(H,v,'naive',role)")
    s=once(s,"        aux['kahan_residual_add_sub_operations'] += 4 * int(H.nnz)\n", "        aux['neumaier_fresh_residual_products'] += 1\n")
    s=once(s,"ss = np.sum(np.ascontiguousarray(result['s']),dtype=F)","ss = _matched_sum(np.ascontiguousarray(result['s']))")
    s=once(s,"ts = np.sum(np.ascontiguousarray(result['t']),dtype=F)","ts = _matched_sum(np.ascontiguousarray(result['t']))")
    if optimized:
        s=once(s,"            hx = csr(x, 'initial_H_products')\n            aux['source_initial_H_products' if role == 'initial' else 'correction_initial_H_products'] += 1",
            "            if np.all(x.view(np.uint32)==0):\n                hx = np.zeros(n,dtype=F)\n                aux['elided_positive_zero_initial_H_products'] += 1\n            else:\n                hx = csr(x, 'initial_H_products')\n            aux['source_initializations' if role == 'initial' else 'correction_initializations'] += 1")
        s=once(s,"                beta = div(newrho,rho); d = add(z,mul(beta,d)); rho = newrho\n                eta = div(sqrt(rho),bnorm)",
            "                eta = div(sqrt(newrho),bnorm)\n                terminal_inner = bool(eta <= SOURCE_TOL) if role == 'initial' else bool(newrho <= rho_target)\n                terminal_inner = terminal_inner or local_updates+1 >= budget\n                if terminal_inner:\n                    beta = F(0)  # unused trace sentinel; d stays at its last used value\n                    aux['elided_terminal_direction_updates'] += 1\n                else:\n                    beta = div(newrho,rho); d = add(z,mul(beta,d))\n                rho = newrho")
    s=s.replace('Every invoked PCG, including zero-start correction, pays an initial CSR H.',
        'Known positive-zero initial H is elided in the optimized derivative; all elisions are counted.' if optimized else 'Every invoked PCG, including zero-start correction, pays an initial CSR H.')
    s=s.replace('Its source-formula bnorm/eta and terminal Jacobi/beta/d work remain computed and\ncounted even when correction stopping uses rho rather than eta.',
        'The source bnorm/eta and terminal Jacobi remain paid. Optimized terminal beta/d is skipped only when unused; its saved beta is an explicit zero sentinel.' if optimized else 'Its source-formula bnorm/eta and terminal Jacobi/beta/d work remain computed and\ncounted even when correction stopping uses rho rather than eta.')
    compile(s,'matched_auxiliary_kernel','exec');return s.encode()

def generate():
    out=HERE/'candidate-v1';need(not out.exists(),'Exclusive new source candidate')
    raw=source(True);control=source(False);out.mkdir()
    for name,data in [('kernel.py',raw),('faithful-control.py',control)]:
        with(out/name).open('xb') as f:f.write(data)
    diff=''.join(difflib.unified_diff(control.decode().splitlines(True),raw.decode().splitlines(True),fromfile='matched-faithful',tofile='matched-optimized'))
    with(out/'elisions.diff').open('x') as f:f.write(diff)
    record=dict(schema='cho105-reliable-auxiliary-matched-host-source-v1',status='PASS_LOCAL_SOURCE_ONLY',
        parent=dict(path=str(PARENT),sha256=PARENT_SHA),source=identity(raw),faithful_control=identity(control),
        generator=identity(Path(__file__).read_bytes()),policy=dict(maximum_updates_per_rhs=400,maximum_refinement_rounds=8,
        initial_inner_tolerance=1e-6,rho_correction_fraction=0.01,online_charge_tolerance=5e-7,neutrality=2**-24),
        permitted_elisions=['positive-zero initial H','unused terminal beta/d'],
        native_execution=False,solver_case_executed=False,policy_tuned=False,performance_claimed=False)
    with(out/'manifest.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))
if __name__=='__main__':generate()
