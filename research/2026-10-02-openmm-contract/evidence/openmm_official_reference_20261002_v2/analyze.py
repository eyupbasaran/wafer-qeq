"""Registered Reference-only analysis; no OpenMM import or native execution."""
import datetime as dt
import hashlib
import itertools
import json
import math
from pathlib import Path
import time
import numpy as np

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / 'openmm_official_platforms_20261002_v1'
NATIVE = ROOT.parent / 'openmm_planar_scaling_20261002_v1'
E = 1.602176634e-19
NA = 6.02214076e23
VOLT = E*NA/1000
COULOMB = 1/(4*math.pi*(1e-6*8.8541878128e-12/(E*E*NA)))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def curvature(a, gap, w1, w2, bounds):
    """Uniform neutral mode, diagonal-average minus cross-plane operator."""
    alpha = 6.0
    cut = 0.4
    e11, e22, e12 = 1/(math.sqrt(2)*w1), 1/(math.sqrt(2)*w2), 1/math.sqrt(w1*w1+w2*w2)
    real = 0.5*math.sqrt(2/math.pi)*(1/w1+1/w2)-2*alpha/math.sqrt(math.pi)
    span = math.ceil(cut/a)+1
    for nx, ny, nz in itertools.product(range(-span,span+1), range(-span,span+1), range(-1,2)):
        r = math.sqrt((nx*a)**2+(ny*a)**2+(nz*4)**2)
        if 0 < r < cut:
            real += (math.erfc(alpha*r)-0.5*(math.erfc(e11*r)+math.erfc(e22*r)))/r
        r = math.sqrt((nx*a)**2+(ny*a)**2+(nz*4+gap)**2)
        if r < cut:
            real -= (math.erfc(alpha*r)-math.erfc(e12*r))/r
    ns = np.array([n for n in itertools.product(*[range(-b,b+1) for b in bounds]) if n != (0,0,0)], dtype=float)
    k = 2*math.pi*ns/np.array([a,a,4])
    k2 = np.sum(k*k,axis=1)
    reciprocal = 4*math.pi/(a*a*4)*float(np.sum(np.exp(-k2/(4*alpha*alpha))/k2*2*np.sin(k[:,2]*gap/2)**2))
    return COULOMB*(real+reciprocal)


def scaled_difference(a, b):
    a, b = np.asarray(a,dtype=float), np.asarray(b,dtype=float)
    assert a.shape == b.shape
    return float(np.max(abs(a-b)))/max(1.0,float(np.max(abs(b))))


def main():
    started = time.monotonic()
    protocol = json.loads((ROOT/'protocol.json').read_text())
    complete = json.loads((ROOT/'COHORT_COMPLETE.json').read_text())
    assert complete['count'] == 54 and len(set(complete['jobs'])) == 54
    expected_hashes = {'protocol':ROOT/'protocol.json', 'worker_wrapper':ROOT/'worker.py',
                       'worker_body':PARENT/'worker.py', 'run':ROOT/'run.py',
                       'parent_protocol':PARENT/'protocol.json', 'parent_terminal':PARENT/'TERMINAL_SCOPE.json'}
    for key, path in expected_hashes.items():
        assert sha(path) == complete['hashes'][key], key
    raw = {}
    identities = []
    for name in complete['jobs']:
        receipt_path = ROOT/(name+'.json')
        receipt = json.loads(receipt_path.read_text())
        assert receipt['returncode'] == 0
        for suffix in ['stdout','stderr']:
            path = ROOT/(name+'.'+suffix)
            assert path.stat().st_size == receipt[suffix]['bytes']
            assert sha(path) == receipt[suffix]['sha256']
        path = ROOT/'runs'/name/'endpoint.json'
        r = json.loads(path.read_text())
        assert r['name'] == name and r['version'] == '8.6.1' and r['platform'] == 'Reference'
        assert r['hashes']['protocol'] == complete['hashes']['protocol']
        assert r['hashes']['worker'] == complete['hashes']['worker_body']
        assert r['status'] in ['returned_endpoint','native_rejected_no_endpoint']
        if r['status'] == 'returned_endpoint':
            assert r['step_count'] == 0 and len(r['charges_e']) == r['N'] == 2*r['n']**2
            assert np.isfinite(r['charges_e']).all() and np.isfinite(r['forces_kj_mol_nm']).all()
            assert math.isfinite(r['grand_energy_kj_mol'])
            assert r['actual_pme'] == [6.0,4*r['n'],4*r['n'],128]
        raw[name] = r
        identities.append({'name':name,'endpoint_sha256':sha(path),'receipt_sha256':sha(receipt_path)})
    curvatures = {}
    for g in protocol['grid']['geometries']:
        for factor in protocol['grid']['second_plane_width_factor']:
            key = f"{g['id']}-f{factor}".replace('.','p')
            c1 = curvature(g['a'],g['gap'],g['width'],g['width']*factor,(6,6,48))
            c2 = curvature(g['a'],g['gap'],g['width'],g['width']*factor,(8,8,64))
            base = raw[key+'-n4-u1p25-matrix-Reference']
            assert base['status'] == 'returned_endpoint'
            qref = float(np.mean(base['charges_e'][16:]))
            lam = base['u_kj_mol_e']/qref
            conv = abs(c2-c1)/abs(c2)
            disagreement = abs(lam-c2)/abs(c2)
            curvatures[key] = {'direct_lower':c1,'direct_upper':c2,'relative_convergence':conv,
                               'matrix_curvature':lam,'matrix_direct_relative_disagreement':disagreement,
                               'qualified':conv <= 1e-10 and disagreement <= 1e-4}
    rows = []
    matches = []
    tol = protocol['grid']['tol_kj_mol_e']
    for name, r in raw.items():
        key = '-'.join(name.split('-')[:2])
        row = {k:r[k] for k in ['name','status','method','n','N','second_width_factor','u_kj_mol_e']}
        if r['status'] != 'returned_endpoint':
            row['exception'] = r['exception']
            rows.append(row)
            continue
        q = np.asarray(r['charges_e'])
        plane = r['n']**2
        negative, positive = float(np.mean(q[:plane])), float(np.mean(q[plane:]))
        uniformity = max(float(np.max(abs(q[:plane]-negative))),float(np.max(abs(q[plane:]-positive))))
        uniformity_limit = 1e-14+1e-8*max(abs(negative),abs(positive))
        c = curvatures[key]
        qualified = c['qualified'] and uniformity <= uniformity_limit
        zero = bool(np.all(q == 0))
        rms = r['u_kj_mol_e'] if zero else abs(c['matrix_curvature']*(positive-negative)/2-r['u_kj_mol_e'])
        direct_rms = r['u_kj_mol_e'] if zero else abs(c['direct_upper']*(positive-negative)/2-r['u_kj_mol_e'])
        row.update(zero_charge_endpoint=zero, exact_zero_contract_violation=r['method'] != 'matrix' and zero and r['u_kj_mol_e'] > tol,
                   oracle_qualified=qualified, qualified_nonzero_violation=r['method'] != 'matrix' and not zero and qualified and rms > 1.01*tol,
                   matrix_uniform_mode_rms=rms, direct_uniform_mode_rms=direct_rms, rms_over_tolerance=rms/tol,
                   uniformity_max_e=uniformity, uniformity_limit_e=uniformity_limit,
                   mean_negative_e=negative,mean_positive_e=positive,total_charge_e=float(np.sum(q)),
                   half_potential_volts=r['u_kj_mol_e']/VOLT,grand_energy_kj_mol=r['grand_energy_kj_mol'],
                   max_force_kj_mol_nm=float(np.max(abs(np.asarray(r['forces_kj_mol_nm'])))))
        if r['second_width_factor'] == 1:
            parts = name.split('-')
            oldname = '-'.join([parts[0],parts[3],parts[2],parts[4],'original'])
            oldpath = NATIVE/(oldname+'.stdout')
            old = json.loads(oldpath.read_text())
            differences = {k:scaled_difference(r[k],old[k]) for k in ['charges_e','forces_kj_mol_nm','grand_energy_kj_mol']}
            matched = differences['charges_e'] <= 1e-7 and differences['forces_kj_mol_nm'] <= 1e-6 and differences['grand_energy_kj_mol'] <= 1e-6 and zero == bool(np.all(np.asarray(old['charges_e']) == 0))
            matches.append({'name':name,'native_name':oldname,'native_sha256':sha(oldpath),'scaled_differences':differences,'qualified':matched})
        rows.append(row)
    summary = {}
    for factor in protocol['grid']['second_plane_width_factor']:
        subset = [r for r in rows if r['second_width_factor'] == factor]
        summary[str(factor)] = {method:{
            'count':sum(r['method'] == method for r in subset),
            'rejected_no_endpoint':sum(r['method'] == method and r['status'] != 'returned_endpoint' for r in subset),
            'exact_zero_violations':sum(r['method'] == method and r.get('exact_zero_contract_violation',False) for r in subset),
            'qualified_nonzero_violations':sum(r['method'] == method and r.get('qualified_nonzero_violation',False) for r in subset),
            'oracle_qualification_failures':sum(r['method'] == method and r['status'] == 'returned_endpoint' and not r['oracle_qualified'] for r in subset)
        } for method in ['matrix','cg','pcg']}
    result = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'summary':summary,'curvatures':curvatures,'rows':rows,
              'homogeneous_native_matches':matches,'all_homogeneous_native_matches_qualified':len(matches) == 27 and all(r['qualified'] for r in matches),
              'native_receipts':identities,'hashes':{p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'COHORT_COMPLETE.json',Path(__file__)]},
              'limits':'Official Reference execution only. CPU was blocked by Windows Application Control before any CPU Context; no policy change or bypass. Exact zero witnesses do not depend on the oracle. Nonzero residuals are inferred for qualified uniform-plane modes, not rigorous interval full residuals. This is near-threshold microvolt ideal static electrostatics, not MD or production chemistry.'}
    assert time.monotonic()-started < 900
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(summary),flush=True)
    print('All homogeneous source-build matches qualified:',result['all_homogeneous_native_matches_qualified'],flush=True)
    for r in rows:
        if r.get('exact_zero_contract_violation') or r.get('qualified_nonzero_violation'):
            print(json.dumps(r),flush=True)


if __name__ == '__main__':
    main()
