"""Complete only unstarted repeats after an audited SDK materialization check."""
import hashlib
import json
import os
from pathlib import Path
import sys

CONTROL=Path(__file__).resolve().parent
ROOT=CONTROL.parent
sys.path.insert(0,str(ROOT))
import run_zero_fill as base


def verify_reconciliation(reconciliation):
    assert reconciliation['schema']=='qeq-zero-fill-materialization-reconciliation-v1'
    assert reconciliation['status']=='passed'
    assert base.sha(ROOT/'package_manifest.json')==reconciliation['package_manifest_sha256']
    assert base.sha(ROOT/'experiment_builds.json')==reconciliation['experiment_builds_sha256']
    builds=json.loads((ROOT/'experiment_builds.json').read_text())
    expected_added={
        'generated/MEMCPY_XY_ROUTES.elf':(824,'8024512e9f6709a390df9cbf18c02f42128da3adad44dcbd67e8f45219d8d807'),
        'generated/coord.elf':(2328,'10b2713fd85969a73da3eabd69e5e282fefc95db4f595fb79d04545370a36731'),
        'generated/default.elf':(52720,'dd18cded9615fd59cf2ae0907b7b1a24f95fb68b2acd626fe52ca46eca77e079'),
    }
    assert set(reconciliation['arms'])=={'baseline','vector210','allbuffers'}
    for i,arm in enumerate(('baseline','vector210','allbuffers')):
        review=reconciliation['arms'][arm]
        added={x['path']:(x['bytes'],x['sha256']) for x in review['added_files']}
        assert len(review['added_files'])==3 and added==expected_added
        build=ROOT/'builds'/arm
        files=sorted((p for p in build.rglob('*') if p.is_file()),key=lambda p:p.relative_to(build).as_posix())
        assert not any(p.is_symlink() for p in build.rglob('*'))
        assert len(files)==review['postload_file_count']==126
        entries=[]
        for p in files:
            rel=p.relative_to(build).as_posix()
            digest=base.sha(p)
            if rel in added:
                assert (p.stat().st_size,digest)==added[rel]
            else:
                entries.append(f'{digest}  ./{rel}\n')
        assert len(entries)==review['preload_file_count']==123
        reconstructed=hashlib.sha256(''.join(entries).encode()).hexdigest()
        assert reconstructed==review['preload_tree_sha256']==builds['arms'][arm]['compiled_tree_sha256']
        assert base.tree_sha(build)==review['postload_tree_sha256']
        folder=ROOT/'captures'/f'{i}-{arm}'
        assert base.sha(folder/'result.json')==review['first_capture_result_sha256']
        assert base.sha(folder/'raw.npz')==review['first_capture_raw_sha256']
        record=json.loads((folder/'result.json').read_text())
        assert record['status']=='validated' and record['raw_sha256']==review['first_capture_raw_sha256']
        assert record['compiled_tree_sha256']==review['postload_tree_sha256']


def main():
    reconciliation=json.loads((CONTROL/'materialization_reconciliation.json').read_text())
    # The reviewed reconciliation is packaged by the launcher; its schema and
    # arm identities are checked below before any additional capture starts.
    manifest=json.loads((ROOT/'package_manifest.json').read_text())
    for entry in manifest['files']:
        p=ROOT/entry['path']
        assert p.stat().st_size==entry['bytes'] and base.sha(p)==entry['sha256']
    verify_reconciliation(reconciliation)
    for i,arm in ((3,'allbuffers'),(4,'vector210'),(5,'baseline')):
        assert not (ROOT/'captures'/f'{i}-{arm}').exists()
        assert not (ROOT/'logs'/f'capture-{i}-{arm}.log').exists()
        assert not (ROOT/'logs'/f'capture-{i}-{arm}.json').exists()
    os.environ.update({'TMPDIR':str(ROOT/'tmp'),'APPTAINER_BINDPATH':f'{ROOT}:{ROOT}',
                       'SINGULARITY_BINDPATH':f'{ROOT}:{ROOT}','PYTHONDONTWRITEBYTECODE':'1',
                       'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1',
                       'PATH':str(base.SDK)+':'+os.environ['PATH']})
    print(json.dumps({'status':'preserved-first-three-and-post-materialization-builds-verified'}),flush=True)
    for i,arm in ((3,'allbuffers'),(4,'vector210'),(5,'baseline')):
        first_index={'baseline':0,'vector210':1,'allbuffers':2}[arm]
        first=json.loads((ROOT/'captures'/f'{first_index}-{arm}'/'result.json').read_text())
        assert base.tree_sha(ROOT/'builds'/arm)==first['compiled_tree_sha256']
        base.command(f'capture-{i}-{arm}',[str(base.SDK/'cs_python'),str(ROOT/'run_profile.py'),
                     '--compiled',str(ROOT/'builds'/arm),'--output',str(ROOT/'captures'/f'{i}-{arm}'),
                     '--profile','original'],ROOT)
    record={'status':'six-buffer-fill-captures-complete','original_controller_failure_preserved':True,
            'remaining_captures':['3-allbuffers','4-vector210','5-baseline']}
    base.write_json(CONTROL/'completed.json',record)
    base.write_json(ROOT/'completed.json',record)


if __name__=='__main__':
    try:main()
    except Exception as error:
        base.write_json(CONTROL/'failure.json',{'status':'stopped','error':repr(error),'automatic_retry':False})
        raise
