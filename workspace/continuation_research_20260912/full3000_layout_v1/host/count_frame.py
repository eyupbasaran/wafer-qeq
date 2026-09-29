"""One pinned frame-997 structural census; no matrix-vector products."""
import argparse
from pathlib import Path
import sys
import time
import numpy as np
from layout_model import ownership, validate_csr, count_blocks, summarize

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'continuation_research_20260911/warm_start_v1/review'))
from audit_common import Custody, Guard, archive, need, save, identity

H_SHA='762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
MANIFEST_SHA='8a329fb656488e60bde7434143c3ab0021e81db9f12610b58467d303e21dee65'
COMMON_SHA='8b0751b39a652e901756b281177ef2adc9e0dbbf7661ab46f528c47670488b48'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--matrix',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    args.output.mkdir()
    origin=time.perf_counter(); guard=Guard(args.output,origin,170); custody=Custody()
    custody.bind(ROOT/'continuation_research_20260911/warm_start_v1/review/audit_common.py',COMMON_SHA)
    for path in [Path(__file__),Path(__file__).with_name('layout_model.py'),Path(__file__).with_name('test_layout.py')]:
        custody.bind(path)
    spec=custody.bind(args.matrix,H_SHA); need(spec['bytes']==5605107,'exact archive bytes')
    manifest=custody.read(args.matrix.parent/'manifest.json',MANIFEST_SHA)
    need(manifest['n']==3000 and manifest['nnz']==1259670 and manifest['case_id']=='R1_997','exact case')
    a=archive(args.matrix,{'data','indices','indptr','shape','format'})
    need(a['shape'].tolist()==[3000,3000] and a['format'].item()==b'csr','shape and format')
    validate_csr(a['data'],a['indices'],a['indptr'],3000); guard()
    need(len(a['data'])==1259670,'source nnz')
    counts=count_blocks(a['indices'],a['indptr'],3000,40,25); guard()
    caps,memory=summarize(counts,3000,40,25)
    with (args.output/'counts.npz').open('xb') as f:np.savez_compressed(f,**counts)
    schedule=ownership(40,25); save(args.output/'ownership.json',schedule)
    occupancy={name:dict(min=int(values.min()),max=int(values.max()),
                          attaining_max_yx=np.argwhere(values==values.max()).tolist())
               for name,values in [('entries',counts['block_nnz']),
                                   ('nonempty_rows',(counts['row_nnz']>0).sum(axis=2)),
                                   ('nonempty_cols',(counts['col_nnz']>0).sum(axis=2))]}
    guard(); custody.postcheck(guard)
    result=dict(schema='full3000-layout-v1',status='STRUCTURAL_PASS_UNCOMPILED',
                n=3000,width=40,height=25,rows_per_block=120,cols_per_block=75,nnz=1259670,
                global_capacities=caps,memory=memory,occupancy=occupancy,
                maximum_global_row_entries=int(np.diff(a['indptr']).max()),
                empty_blocks=int((counts['block_nnz']==0).sum()),
                inputs=custody.files,
                outputs={name:identity(args.output/name) for name in ['counts.npz','ownership.json']},
                resources=guard.report(),
                qualifications=['Structural counts and coordinate schedule only; no compiled fit or device liveness.',
                    'Uniform global capacities charged to every PE; hypothetical specialization is separate.',
                    'Stock memory excludes new solver/Kahan arrays, code, descriptors, stack and library overhead.',
                    'No H product, solve, numerical outcome or scientific timing measured.'])
    save(args.output/'result.json',result)
    print('STRUCTURAL_PASS_UNCOMPILED',caps,memory,schedule['schedule_metrics'])


if __name__=='__main__':main()
