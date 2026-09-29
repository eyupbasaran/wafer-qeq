"""Make a fresh narrow source package; existing evidence is never changed."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
REPO = WORK / 'wafer-qeq'
EXPREL = Path('experiments/006_cho105_sparse_wse')


def main(version):
    root = HERE / ('package-'+version)
    root.mkdir(exist_ok=False)
    target = root/'repo'/EXPREL
    target.mkdir(parents=True)
    # The original files are immutable inputs to this separate diagnostic package.
    for p in (REPO/EXPREL).iterdir():
        if p.is_file() and p.suffix in ('.py','.csl','.json','.md','.sh'):
            shutil.copyfile(p,target/p.name)
    shutil.copytree(REPO/EXPREL/'third_party',target/'third_party',ignore=shutil.ignore_patterns('__pycache__'))
    for name in ('waferqeq','waferqeq_artifacts','waferqeq_interchange'):
        source = REPO/'src'/name
        if source.is_dir():
            shutil.copytree(source,root/'repo/src'/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copytree(REPO/'data/generated/lammps-reaxff-cho105-exact-v1',root/'repo/data/generated/lammps-reaxff-cho105-exact-v1')
    generated = root/'generated'
    subprocess.run([sys.executable,str(HERE/'build_instrumented_source.py'),'--output-root',str(generated)],check=True)
    for p in generated.iterdir():
        if p.suffix == '.csl':
            shutil.copyfile(p,target/p.name)
    for name in ('run_profile.py','run_campaign.py'):
        shutil.copyfile(HERE/name,root/name)
    # Match the host and image verified in the read-only VM inventory.
    metadata = {'schema':'qeq-profile-package-v1','version':version,'endpoint':'ubuntu@13.62.104.221',
        'sdk_image_sha256':'4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a',
        'purpose':'diagnostic phase profiling; no scientific algorithm intervention',
        'files':[{'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(root.rglob('*')) if p.is_file()]}
    with (root/'package_manifest.json').open('x',encoding='utf-8') as f:
        json.dump(metadata,f,indent=2,sort_keys=True)
    archive = HERE/('package-'+version+'.tar.gz')
    with archive.open('xb') as out:
        with tarfile.open(fileobj=out,mode='w:gz') as tar:
            for p in sorted(root.rglob('*')):
                if p.is_file():
                    tar.add(p,arcname=p.relative_to(root).as_posix(),recursive=False)
    print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'files':len(metadata['files'])}))


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--version',required=True)
    args=parser.parse_args()
    if not args.version.isalnum():
        raise SystemExit('version must be alphanumeric')
    main(args.version)
