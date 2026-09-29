"""Package immutable control inputs with two minimal buffer-fill candidates."""
import hashlib
import json
from pathlib import Path
import shutil
import tarfile

HERE=Path(__file__).resolve().parent
FROZEN=HERE.parent/'package-v1'
EXPREL=Path('repo/experiments/006_cho105_sparse_wse')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=='__main__':
    old=json.loads((FROZEN/'package_manifest.json').read_text())
    for entry in old['files']:
        p=FROZEN/entry['path']
        assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256']
    generated=HERE/'generated-v1'
    changes=json.loads((generated/'manifest.json').read_text())
    assert changes['frozen_package_manifest_sha256']==sha(FROZEN/'package_manifest.json')
    for name,identity in changes['generated_files'].items():
        p=generated/name
        assert p.stat().st_size==identity['bytes'] and sha(p)==identity['sha256']
    root=HERE/'package-v1';root.mkdir(exist_ok=False)
    for entry in old['files']:
        p=root/entry['path'];p.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(FROZEN/entry['path'],p)
    shutil.copytree(generated,root/'zero_fill_changes')
    for p in generated.glob('*.csl'):shutil.copyfile(p,root/EXPREL/p.name)
    shutil.copyfile(HERE/'run_zero_fill.py',root/'run_zero_fill.py')
    arms={}
    for arm in ('baseline','vector210','allbuffers'):
        suffix='' if arm=='baseline' else '_'+arm
        layout=EXPREL/f'layout_m3_pcg_full_solve{suffix}.csl'
        pe=EXPREL/f'pe_m3_pcg_full_solve{suffix}.csl'
        arms[arm]={'layout':layout.as_posix(),'pe':pe.as_posix(),
                   'layout_sha256':sha(root/layout),'pe_sha256':sha(root/pe),
                   'changed_buffers':[] if arm=='baseline' else ['global_vector']+(['collective'] if arm=='allbuffers' else [])}
    metadata={'schema':'qeq-zero-fill-package-v1', 'endpoint':'ubuntu@13.62.104.221',
              'sdk_image_sha256':old['sdk_image_sha256'],
              'frozen_control_package_manifest_sha256':sha(FROZEN/'package_manifest.json'),
              'purpose':'Controlled synchronous local buffer-fill ablation; unchanged scientific arithmetic and validation.',
              'experimental_arms':arms,
              'capture_order':['0-baseline','1-vector210','2-allbuffers','3-allbuffers','4-vector210','5-baseline'],
              'files':[{'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
                       for p in sorted(root.rglob('*')) if p.is_file()]}
    with (root/'package_manifest.json').open('x') as f:json.dump(metadata,f,indent=2,sort_keys=True)
    archive=HERE/'package-v1.tar.gz'
    with archive.open('xb') as f:
        with tarfile.open(fileobj=f,mode='w:gz') as tar:
            for p in sorted(root.rglob('*')):
                if p.is_file():tar.add(p,arcname=p.relative_to(root).as_posix(),recursive=False)
    print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'sha256':sha(archive),
                      'package_manifest_sha256':sha(root/'package_manifest.json'),'files':len(metadata['files'])}))
