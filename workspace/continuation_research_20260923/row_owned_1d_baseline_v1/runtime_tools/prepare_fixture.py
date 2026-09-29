"""Derive only expected CSR prefixes from frozen resident initializer arrays."""
import argparse
import json
from pathlib import Path
import numpy as np
import contract as c

def prepare(candidate,output):
    candidate=Path(candidate);output=Path(output)
    m=c.read(candidate/'manifest.json',200000)
    c.need(c.identity(m)['sha256']==c.CANDIDATE_SHA,'Frozen unchanged candidate')
    raw=c.read(candidate/'matrix-arrays.npz',7000000)
    c.need(c.identity(raw)['sha256']==c.MATRIX_ARCHIVE_SHA,'Frozen complete-row matrix archive')
    a=c.arrays(raw,('csr_values','csr_columns','csr_rowptr'),9000000)
    c.need(a['csr_values'].dtype==np.dtype('f4') and a['csr_values'].shape==(1000,1310),'FP32 resident values')
    c.need(a['csr_columns'].dtype==np.dtype('u2') and a['csr_columns'].shape==(1000,1310),'Resident column ABI')
    c.need(a['csr_rowptr'].dtype==np.dtype('u4') and a['csr_rowptr'].shape==(1000,4),'Resident row pointer ABI')
    prefix=dict(csr_values=a['csr_values'][:,:16].copy().view('u4').reshape(25,40,16),
                csr_columns=a['csr_columns'][:,:16].copy().reshape(25,40,16),
                csr_rowptr=a['csr_rowptr'].copy().reshape(25,40,4))
    output.mkdir(parents=True,exist_ok=False)
    path=output/'matrix-prefixes.npz'
    with path.open('xb') as f:np.savez_compressed(f,**prefix)
    ident=c.identity(path.read_bytes());c.load_prefixes(path,ident['sha256'])
    result=dict(schema='row-owned1d-q55-prefix-fixture-v1',status='PASS_INITIALIZER_PREFIX_FIXTURE_ONLY',
        candidate_manifest_sha256=c.CANDIDATE_SHA,source_matrix_archive_sha256=c.MATRIX_ARCHIVE_SHA,
        prefix_archive=dict(path=path.name,**ident),input_q55_sha256=c.Q55_SHA,
        gather_samples=[list(v) for v in c.SAMPLES],numerical_expected_outputs_included=False)
    with (output/'manifest.json').open('x') as f:json.dump(result,f,indent=2)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--candidate',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(prepare(a.candidate,a.output),indent=2))
