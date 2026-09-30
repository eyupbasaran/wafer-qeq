"""Bounded local sensitivity diagnostic. Synthetic vectors are not solver runs."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import time
import numpy as np
import scipy
import scipy.linalg as la
import scipy.sparse as sp

ANCHOR = '31fb21bea5489b609adc752c12565c4140e9937823e11fe35a36a7b1217a922a'
READER = 'b8aebb27dd1a7df35ee95ae368da0531746f5b6b455d96a9ffa6be73fe34bdc5'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    with path.open('x', encoding='utf8') as f:
        json.dump(data, f, indent=2, sort_keys=True, allow_nan=False)
        f.write('\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bundle', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    a.output.mkdir()
    start = time.perf_counter()
    assert digest(a.bundle/'MANIFEST.json') == ANCHOR
    assert digest(a.bundle/'verify.py') == READER
    spec = importlib.util.spec_from_file_location('frozen_reader', a.bundle/'verify.py')
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    verified = reader.verify(a.bundle, ANCHOR)
    write_json(a.output/'frozen-reader-check.json', verified)
    manifest = json.loads((a.bundle/'MANIFEST.json').read_text())
    raws = {p:(a.bundle/p).read_bytes() for p in manifest['files']}
    report = dict(start_utc=datetime.now(timezone.utc).isoformat(),
                  protocol_sha256=digest(Path(__file__).with_name('PROTOCOL.md')),
                  script_sha256=digest(Path(__file__)), source_manifest_sha256=ANCHOR,
                  environment=dict(python=platform.python_version(), numpy=np.__version__,
                                   scipy=scipy.__version__), problems={},
                  certified_bound=False, new_solver_run=False, novelty_claim=False,
                  native_cycle_claim=False, holdout=False)
    for name, paths in manifest['problems'].items():
        p = reader.load_problem(name, paths, raws)
        n = p['n']
        H = sp.csr_matrix((p['data'],p['cols'],p['ptr']),shape=(n,n)).toarray().astype('f8')
        assert np.array_equal(H, H.T)
        chi = p['chi'].astype('f8'); qref = p['reference']
        K = np.empty((n+1,n+1),dtype='f8')
        K[:n,:n]=H; K[n,:n]=1; K[:n,n]=1; K[n,n]=0
        inv_start=time.perf_counter()
        R=la.solve(K,np.eye(n+1),assume_a='sym',check_finite=True)
        inverse_seconds=time.perf_counter()-inv_start
        defect=K@R-np.eye(n+1)
        inverse_defect=float(np.linalg.norm(defect,ord=np.inf))
        assert inverse_defect < 1e-8
        L=R[:n,:n]; z=R[:n,n]
        row_norm=np.sqrt(np.sum(L*L,axis=1))
        k=int(np.argmax(row_norm)); C=float(row_norm[k]); zmax=float(np.max(np.abs(z)))
        normalizer=reader.norm(reader.project(chi))
        v=reader.project(L[k].copy()); v/=reader.norm(v)
        apply_start=time.perf_counter(); direction=L@v
        apply_seconds=time.perf_counter()-apply_start
        ref_residual=reader.project(reader.h_product(p,qref)+chi)
        ref_sum=float(np.sum(qref))
        rows=[]; arrays={'C_rows':row_norm,'z':z,'stress_residual_direction':v,
                         'stress_charge_direction':direction, 'q_reference':qref}

        def measure(label,q,kind):
            metrics=reader.endpoint(p,q)
            residual=reader.project(reader.h_product(p,q)+chi)
            s=metrics['charge_sum']
            bound=C*reader.norm(residual)+zmax*abs(s)
            ref_allowance=C*reader.norm(ref_residual)+zmax*abs(ref_sum)
            reconstruction=L@(residual-ref_residual)+z*(s-ref_sum)
            identity_error=float(np.max(np.abs((q-qref)-reconstruction)))
            assert identity_error < 1e-10
            charge=metrics['charge_max_abs_error']
            assert charge <= bound+ref_allowance+1e-10
            residual_pass=metrics['true_projected_relative_residual']<=1e-6
            neutral_pass=metrics['scaled_neutrality']<=2**-24
            row=dict(id=label,kind=kind,endpoint=metrics,
                     residual_gate_pass=residual_pass,neutrality_gate_pass=neutral_pass,
                     charge_gate_pass=charge<=1e-6,
                     online_residual_gate_pass=metrics['true_projected_relative_residual']<=5e-7,
                     residual_neutrality_counterexample=bool(residual_pass and neutral_pass and charge>1e-6),
                     estimated_charge_bound=bound,reference_bound_allowance=ref_allowance,
                     bound_to_observed_error=bound/charge if charge else None,
                     inverse_identity_error_max=identity_error)
            arrays[label]=q
            rows.append(row)

        for case in manifest['cases']:
            if case['problem'] != name: continue
            pair=reader.archive(raws[case['raw']['pilot_vectors']])
            words=pair['wire_u32'].reshape(case['height'],case['width'],12,order='F')
            assert np.array_equal(words,pair['values'])
            q=words.reshape(-1,12)[:,:3].copy().view('<f4').reshape(n)[p['inverse']].astype('f8')
            measure(case['id'],q,'actual_native_endpoint')
            assert rows[-1]['endpoint']['endpoint_joint_pass']
        for target in (9e-7,4.5e-7):
            q=qref+direction*(normalizer*target)
            for precision,vector in [('fp64',q),('fp32',q.astype('f4').astype('f8'))]:
                label='synthetic_'+str(target)+'_'+precision
                measure(label,vector,'constructed_not_solver_iterate')
                rows[-1]['target_relative_residual']=target
                rows[-1]['precision']=precision
        with (a.output/(name+'-vectors.npz')).open('xb') as f: np.savez_compressed(f,**arrays)
        report['problems'][name]=dict(n=n,C_2_to_inf=C,z_max_abs=zmax,
            max_sensitivity_row_original_index=k,inverse_residual_inf=inverse_defect,
            inverse_symmetry_max=float(np.max(np.abs(R-R.T))),
            L_ones_max=float(np.max(np.abs(L@np.ones(n)))),
            normalization_Pchi_norm=normalizer,
            neutral_eta_sufficient_for_charge_gate_estimate=1e-6/(C*normalizer),
            inverse_build_seconds_not_solver_speed=inverse_seconds,
            one_inverse_vector_apply_seconds_not_solver_speed=apply_seconds,
            approximate_inverse_bytes=R.nbytes,
            named_dense_arrays_bytes=sum(x.nbytes for x in (H,K,R,defect)),
            reference_check=p['reference_check'],rows=rows,
            vector_file_sha256=digest(a.output/(name+'-vectors.npz')))
        write_json(a.output/(name+'-result.json'),report['problems'][name])
        print(name, 'C',C,'counterexamples',sum(r['residual_neutrality_counterexample'] for r in rows),flush=True)
        del H,K,R,defect,L
    report['wall_seconds_not_performance']=time.perf_counter()-start
    report['status']='COMPLETE_LOCAL_DIAGNOSTIC_NOT_CERTIFIED'
    write_json(a.output/'result.json',report)
    print(json.dumps({k:{'C':v['C_2_to_inf'],'eta_charge_estimate':v['neutral_eta_sufficient_for_charge_gate_estimate']} for k,v in report['problems'].items()}))


if __name__=='__main__':main()
