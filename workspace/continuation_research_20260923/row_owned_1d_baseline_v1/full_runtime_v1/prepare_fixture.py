"""Fresh local input-only fixture from pinned cold chi/B and matrix prefixes."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import numpy as np
import contract as c

HERE=Path(__file__).resolve().parent
AUDITOR=HERE.parent/'full_audit_v1/audit.py'


def load_auditor():
    raw=c.read(AUDITOR,100000);c.need(c.identity(raw)['sha256']==c.AUDITOR_SHA,'Frozen endpoint auditor')
    spec=importlib.util.spec_from_file_location('full_runtime_endpoint_auditor',AUDITOR)
    m=importlib.util.module_from_spec(spec);exec(compile(raw,str(AUDITOR),'exec'),m.__dict__);return m


def prepare(output):
    output=Path(output);c.need(not output.exists(),'Fresh fixture directory')
    a=load_auditor();problem=a.load_problem()
    inputs=np.concatenate((problem['chi32_permuted'].reshape(25,40,3),problem['B32_permuted'].reshape(25,40,3)),axis=2).view('u4')
    arrays=dict(pilot_input_bits=inputs)
    for n in c.PREFIX:arrays[n]=problem['prefix'][n].reshape(25,40,c.TERMINAL[n][0])
    c.fixture_arrays(arrays);output.mkdir()
    with (output/'driver-inputs.npz').open('xb') as f:np.savez_compressed(f,**arrays)
    result=dict(schema='row-owned1d-full-P2-input-only-v1',candidate_manifest_sha256=c.CANDIDATE_SHA,
        coordinate_order='permuted-owner-major',expected_outputs_in_archive=False,solver_trajectory_in_archive=False,
        archive=c.identity((output/'driver-inputs.npz').read_bytes()),
        array_sha256={n:c.identity(v.tobytes())['sha256'] for n,v in arrays.items()},
        immutable_source_identities={n:problem['source_identities'][n] for n in ('h32','chi','permutation')},
        matrix_archive=problem['matrix_archive'],reference_material_packaged=False,
        source_execution=False,native_execution=False)
    with (output/'manifest.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path)
    print(json.dumps(prepare(p.parse_args().output),indent=2))
