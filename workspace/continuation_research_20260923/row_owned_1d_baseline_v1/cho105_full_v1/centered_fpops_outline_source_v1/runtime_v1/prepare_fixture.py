"""Input-only chi/B plus full CSR fixture. No reference loader or solver import."""
import argparse,importlib.util,json
from pathlib import Path
import numpy as np
import contract as c
HERE=Path(__file__).resolve().parent
CANDIDATE=HERE.parent/'candidate-v1'
SOLVER_INPUTS=HERE.parents[1]/'fixture_tools/fixture-v1/solver-only/solver-inputs.npz'
def load_auditor():
    path=HERE.parents[1]/'paired_auxiliary_source_v1/audit_terminal.py';raw=c.read(path,100000);c.need(c.identity(raw)['sha256']==c.AUDITOR_SHA,'Pinned unchanged terminal audit')
    spec=importlib.util.spec_from_file_location('ABI8_terminal_auditor',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def source_arrays():
    raw=c.read(CANDIDATE/'manifest.json',512*1024);c.need(c.identity(raw)['sha256']==c.CANDIDATE_SHA,'Frozen full source candidate')
    manifest=c.closed_json(raw);mr=c.read(CANDIDATE/'matrix-arrays.npz',400000);ir=c.read(SOLVER_INPUTS,400000)
    c.need(c.identity(mr)==manifest['carried_parent_files']['matrix-arrays.npz'] and c.identity(mr)['sha256']==c.MATRIX_SHA,'Exact carried matrix')
    c.need(c.identity(ir)['sha256']==c.INPUT_SHA,'Original chi/B input archive')
    mat=c.arrays(mr,c.PREFIX);inp=c.arrays(ir,('chi','B','w'))
    for n in inp:c.need(inp[n].shape==(105,) and inp[n].dtype==np.dtype('f4'),'Original input shape/dtype')
    out={'aux_input_bits':np.concatenate((inp['chi'].reshape(5,7,3),inp['B'].reshape(5,7,3)),axis=2).view('u4')}
    for n in c.PREFIX:
        x=mat[n];out[n]=(x.view('u4') if n=='csr_values' else x).reshape(5,7,c.TERMINAL[n][0])
    c.fixture_arrays(out);return out,dict(candidate=c.identity(raw),matrix=c.identity(mr),original_inputs=c.identity(ir))
def prepare(output):
    output=Path(output);c.need(not output.exists(),'Exclusive fixture');a,source=source_arrays();output.mkdir()
    with (output/'driver-inputs.npz').open('xb') as f:np.savez_compressed(f,**a)
    result=dict(schema='cho105-centered-fpops-outline-ABI8-input-only-v1',candidate_manifest_sha256=c.CANDIDATE_SHA,
        coordinate_order='identity-owner-major',expected_outputs_in_archive=False,solver_trajectory_in_archive=False,
        archive=c.identity((output/'driver-inputs.npz').read_bytes()),array_sha256={n:c.identity(v.tobytes())['sha256'] for n,v in a.items()},
        source_identities=source,reference_material_packaged=False,source_execution=False,native_execution=False)
    with (output/'manifest.json').open('x') as f:json.dump(result,f,indent=2)
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(json.dumps(prepare(p.parse_args().output),indent=2))
