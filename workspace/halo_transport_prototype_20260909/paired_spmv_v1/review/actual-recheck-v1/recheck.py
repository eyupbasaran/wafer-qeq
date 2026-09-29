"""Read-only independent numerical/custody check of actual simulator readback."""
from pathlib import Path
import hashlib
import importlib.util
import json
import tarfile
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EVIDENCE=ROOT/'device-evidence-v1'
REVIEW=ROOT/'review/test_actual_spmv_outputs.py'
spec=importlib.util.spec_from_file_location('independent_actual_reference',REVIEW)
reference=importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)

record={'status':'FAIL','scope':'Independent CPU recheck of retrieved actual simulator raw outputs. No SSH, compilation or simulator invocation.'}
try:
    identity=json.loads((ROOT/'package-v1/identity.json').read_bytes())
    package=ROOT/'package-v1/package.tar.gz'
    package_sha=digest(package)
    require(package_sha.startswith('9cc6'),'Expected operation package prefix')
    require(package_sha==identity['sha256'],'Package SHA mismatch')
    require(package.stat().st_size==identity['bytes'],'Package size mismatch')
    manifest=json.loads((ROOT/'package-v1/manifest.json').read_bytes())['files']
    with tarfile.open(package,'r:gz') as archive:
        members={member.name:member for member in archive.getmembers()}
        for name,item in manifest.items():
            wire=archive.extractfile(members[name]).read()
            require(len(wire)==item['bytes'] and hashlib.sha256(wire).hexdigest()==item['sha256'],'Packaged file mismatch: '+name)
            require((EVIDENCE/name).stat().st_size==item['bytes'] and digest(EVIDENCE/name)==item['sha256'],'Retrieved source mismatch: '+name)
    retrieval=json.loads((EVIDENCE/'retrieval_manifest.json').read_bytes())
    for name,item in retrieval.items():
        path=EVIDENCE/name
        require(path.stat().st_size==item['bytes'] and digest(path)==item['sha256'],'Retrieval mismatch: '+name)
    fixture_path=EVIDENCE/'toy-fixture.json'
    require(digest(fixture_path)=='88955cfd9a9ef0f88491ccddddf06daa555c70706b42c908121b8d08348129db','Fixture identity')
    fixture=json.loads(fixture_path.read_bytes())
    expected=reference.independent_outputs(fixture)
    # Recomputes all FP64 references and upward error bounds from independently
    # defined exact graph products; no driver.validate or fixture generator call.
    test=reference.ActualOutputTests('test_all_fp64_references_and_bounds_against_exact_graph_products')
    test.fixture=fixture
    test.test_all_fp64_references_and_bounds_against_exact_graph_products()
    with np.load(EVIDENCE/'runtime-output/raw.npz',allow_pickle=False) as loaded:
        raw={name:loaded[name].copy() for name in loaded.files}
    require(set(raw)==set(expected),'Raw output fieldset')
    fields=[]
    for name,array in raw.items():
        target=expected[name]
        require(array.shape==target.shape and array.dtype==target.dtype,'Raw shape/dtype: '+name)
        mismatches=int(np.count_nonzero(array.view(np.uint32)!=target.view(np.uint32)))
        require(mismatches==0,'Independent exact mismatch: '+name)
        fields.append({'field':name,'shape':list(array.shape),'u32_words':array.size,'bit_mismatches':mismatches})
    numerical=[]
    for name in reference.FIELDS:
        actual=raw[name].astype(np.float64)
        fp64=np.asarray(fixture['spmv_reference']['fp64_reference'][name],dtype=np.float64)
        bound=np.asarray(fixture['spmv_reference']['absolute_error_bound'][name],dtype=np.float64)
        error=np.abs(actual-fp64)
        violations=int(np.count_nonzero(~np.isfinite(actual)|(error>bound)))
        require(violations==0,'Independent bound violation: '+name)
        numerical.append({'field':name,'scalar_results':actual.size,'bound_violations':violations})
    differing=np.argwhere(raw['combined_history'].view(np.uint32)!=raw['csr_order_history'].view(np.uint32))
    require(len(differing)==1,'Unexpected split/order difference count')
    require(len(raw)==13 and sum(a.size for a in raw.values())==1772,'Raw field/word count')
    record.update(status='PASS_INDEPENDENT_ACTUAL_RAW_RECHECK',package_sha256=package_sha,
                  package_files_verified=len(manifest),retrieval_files_verified=len(retrieval),
                  fixture_sha256=digest(fixture_path),raw_sha256=digest(EVIDENCE/'runtime-output/raw.npz'),
                  independent_reference_sha256=digest(REVIEW),review_script_sha256=digest(Path(__file__)),
                  fields=fields,numerical=numerical,numerical_scalars=288,
                  arrays=13,total_u32_words=1772,total_bytes=7088,
                  split_vs_csr_order_differences=differing.tolist(),counts=raw['spmv_counts'].tolist(),
                  driver_validate_called=False)
except Exception as error:
    record['error']=repr(error)
with (HERE/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2,allow_nan=False)
print(json.dumps(record,indent=2))
raise SystemExit(0 if record['status'].startswith('PASS') else 1)
