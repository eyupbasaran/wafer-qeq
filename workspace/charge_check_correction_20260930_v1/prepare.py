"""Prepare strictly whitelisted checker inputs without reference charge arrays."""
import hashlib
import json
from pathlib import Path
import numpy as np
import scipy.sparse as sp

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
BUNDLE=ROOT/'endpoint_reader_20260930_v1/bundle-v3'
PRIOR=ROOT/'residual_charge_diagnostic_20260930_v1'
FACTORS={
 'cho105':('fsai_cho_feasibility_20260929_v1/evidence-v1/r0/fixed-cold/frame-0','701ada4f4c3cf123571f13a696011c707656cef849e2a960f420eeb7e907db6a','fsai_cho_feasibility_20260929_v1/inputs/frame-0/solver-only'),
 'water3000':('fsai_reuse_decision_20260929_v1/evidence-v1/r0/fixed-cold/frame-997','2f8bde9a76803e2c47100f17abe11df9e08dcee6f4555a8462c11619007505b3','continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only')}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}


def main():
    out=HERE/'inputs-v1';out.mkdir()
    assert sha(BUNDLE/'MANIFEST.json')=='31fb21bea5489b609adc752c12565c4140e9937823e11fe35a36a7b1217a922a'
    assert sha(PRIOR/'SHA256_MANIFEST.json')=='c5a2a2a9bd811e9dd3de734dd6dc356239b6ed769ecfe38b249ca06bcd6e6c48'
    m=json.loads((BUNDLE/'MANIFEST.json').read_text());pm=json.loads((PRIOR/'SHA256_MANIFEST.json').read_text())
    for root,files in ((BUNDLE,m['files']),(PRIOR,pm['files'])):
        for path,pin in files.items():
            f=root/path;assert sha(f)==pin['sha256'] and f.stat().st_size==pin['bytes']
    previous=json.loads((PRIOR/'diagnostic-v1/result.json').read_text())
    meta=dict(schema='reference-free-correction-inputs-v1',problems={},
              protocol_sha256=sha(HERE/'PROTOCOL.md'),source_manifest_sha256=sha(BUNDLE/'MANIFEST.json'),
              prior_manifest_sha256=sha(PRIOR/'SHA256_MANIFEST.json'),reference_arrays_in_inputs=False)
    for name,(factorbase,factorpin,matrixbase) in FACTORS.items():
        factorbase=ROOT/factorbase;matrixbase=ROOT/matrixbase
        assert sha(factorbase/'factor.npz')==factorpin
        old=json.loads((factorbase/'result.json').read_text())
        assert old['factor_sha256']==factorpin and sha(matrixbase/'manifest.json')==old['input_manifest_sha256']
        im=json.loads((matrixbase/'manifest.json').read_text())
        for p,pin in im['files'].items():assert sha(matrixbase/p)==pin
        hz=load(matrixbase/'h32_csr.npz');v=load(matrixbase/'solver-inputs.npz')
        H=sp.csr_matrix((hz['data'],hz['indices'],hz['indptr']),shape=tuple(hz['shape']))
        n=H.shape[0]; f=load(factorbase/'factor.npz')
        assert np.array_equal(f['inverse'][f['permutation']],np.arange(n))
        if name=='cho105':
            endpointsource=load(BUNDLE/m['problems'][name]['reference'])
            assert np.array_equal(H.toarray(),endpointsource['H32'])
            assert np.array_equal(v['chi'],endpointsource['chi32'])
            assert np.array_equal(v['B'],endpointsource['B32'])
        else:
            assert sha(matrixbase/'h32_csr.npz')==sha(BUNDLE/m['problems'][name]['matrix'])
            assert sha(matrixbase/'solver-inputs.npz')==sha(BUNDLE/m['problems'][name]['inputs'])
        saved=load(PRIOR/'diagnostic-v1'/(name+'-vectors.npz'))
        rows=previous['problems'][name]['rows']
        ids=[r['id'] for r in rows];q=np.stack([saved[k] for k in ids])
        arrays=dict(H_data=H.data,H_indices=H.indices,H_indptr=H.indptr,chi=v['chi'],B=v['B'],
                    G_data=f['G_data'],G_indices=f['G_indices'],G_indptr=f['G_indptr'],
                    permutation=f['permutation'],inverse=f['inverse'],q=q)
        path=out/(name+'.npz')
        with path.open('xb') as stream:np.savez_compressed(stream,**arrays)
        meta['problems'][name]=dict(n=n,file=path.name,sha256=sha(path),ids=ids,
            C=previous['problems'][name]['C_2_to_inf'],zmax=previous['problems'][name]['z_max_abs'],
            constants_certified=False,source_factor_sha256=factorpin,
            source_result_sha256=sha(factorbase/'result.json'),source_matrix_manifest_sha256=sha(matrixbase/'manifest.json'),
            historical_factor_setup_seconds={k:old['components_seconds'][k] for k in ('factor_conversion','pattern','factor_build')},
            historical_dense_inverse_setup_seconds=previous['problems'][name]['inverse_build_seconds_not_solver_speed'],
            arrays=sorted(arrays))
    with (out/'manifest.json').open('x') as stream:json.dump(meta,stream,indent=2,sort_keys=True)
    print(json.dumps({'status':'PREPARED_NO_REFERENCE_ARRAYS','manifest_sha256':sha(out/'manifest.json'),'problems':list(meta['problems'])}))


if __name__=='__main__':main()
