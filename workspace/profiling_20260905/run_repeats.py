"""Finish only the three unstarted planned repeats; preserve the first captures."""
import hashlib
import json
import os
from pathlib import Path
import sys

CONTROL=Path(__file__).resolve().parent
ROOT=CONTROL.parent
sys.path.insert(0,str(ROOT))
import run_campaign as base


def tree_sha256(root):
    lines=bytearray()
    files=sorted((p for p in root.rglob('*') if p.is_file() and not p.is_symlink()),
                 key=lambda p:p.relative_to(root).as_posix())
    assert files
    for path in files:
        relative=path.relative_to(root).as_posix()
        lines.extend(f'{hashlib.sha256(path.read_bytes()).hexdigest()}  ./{relative}\n'.encode('utf-8'))
    return hashlib.sha256(lines).hexdigest()


def main():
    manifest=json.loads((ROOT/'package_manifest.json').read_text())
    for entry in manifest['files']:
        data=(ROOT/entry['path']).read_bytes()
        assert len(data)==entry['bytes'] and hashlib.sha256(data).hexdigest()==entry['sha256']
    for run in ('0-original','1-off','2-on'):
        record=json.loads((ROOT/'captures'/run/'result.json').read_text())
        assert record['status']=='validated'
        assert hashlib.sha256((ROOT/'captures'/run/'raw.npz').read_bytes()).hexdigest()==record['raw_sha256']
        assert tree_sha256(ROOT/'builds'/run.split('-',1)[1])==record['compiled_tree_sha256']
    for i,mode in ((3,'on'),(4,'off'),(5,'original')):
        assert not (ROOT/'captures'/f'{i}-{mode}').exists()
        assert not (ROOT/'logs'/f'capture-{i}-{mode}.log').exists()
        assert not (ROOT/'logs'/f'capture-{i}-{mode}.json').exists()
    os.environ['TMPDIR']=str(ROOT/'tmp')
    os.environ['APPTAINER_BINDPATH']=f'{ROOT}:{ROOT}'
    os.environ['SINGULARITY_BINDPATH']=f'{ROOT}:{ROOT}'
    os.environ['PYTHONDONTWRITEBYTECODE']='1'
    os.environ['OPENBLAS_NUM_THREADS']='1'
    os.environ['OMP_NUM_THREADS']='1'
    os.environ['PATH']=str(base.SDK)+':'+os.environ['PATH']
    print(json.dumps({'status':'preserved-package-and-first-three-captures-verified'}),flush=True)
    # run_profile also hashes each build after its repeated capture. The full
    # analyzer requires every repeated build hash to match its first run.
    for i,mode in ((3,'on'),(4,'off'),(5,'original')):
        base.command(f'capture-{i}-{mode}',[str(base.SDK/'cs_python'),str(ROOT/'run_profile.py'),
                     '--compiled',str(ROOT/'builds'/mode),'--output',str(ROOT/'captures'/f'{i}-{mode}'),
                     '--profile',mode],ROOT)
    with (CONTROL/'completed.json').open('x') as f:
        json.dump({'status':'three-planned-repeats-complete','runs':['3-on','4-off','5-original']},f,indent=2)
    print(json.dumps({'status':'three-planned-repeats-complete'}),flush=True)


if __name__=='__main__':
    main()
