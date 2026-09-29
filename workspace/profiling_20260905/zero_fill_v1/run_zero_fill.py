"""Isolated simulator-only buffer-fill ablation, with no automatic retry."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent
PREVIOUS=Path('/home/ubuntu/qeq-profile-20260905-v1')
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
ARM_ORDER=('baseline','vector210','allbuffers','allbuffers','vector210','baseline')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path,data):
    with path.open('x') as f:json.dump(data,f,indent=2)


def tree_sha(root):
    files=sorted((p for p in root.rglob('*') if p.is_file() and not p.is_symlink()),
                 key=lambda p:p.relative_to(root).as_posix())
    assert files
    return hashlib.sha256(''.join(f'{sha(p)}  ./{p.relative_to(root).as_posix()}\n' for p in files).encode()).hexdigest()


def command(label,argv,cwd):
    log=ROOT/'logs'/f'{label}.log'
    print(json.dumps({'event':'start','label':label,'command':argv}),flush=True)
    start=time.monotonic()
    record={'label':label,'command':argv}
    try:
        with log.open('xb') as f:
            result=subprocess.run(argv,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,timeout=900)
        record['exit_code']=result.returncode
    except Exception as error:
        record['error']=repr(error)
        raise
    finally:
        record['wall_seconds']=time.monotonic()-start
        if log.is_file():record['log_sha256']=sha(log)
        write_json(ROOT/'logs'/f'{label}.json',record)
        print(json.dumps(record),flush=True)
    if result.returncode:raise RuntimeError(f'{label} exited {result.returncode}')


def main():
    manifest=json.loads((ROOT/'package_manifest.json').read_text())
    assert manifest['schema']=='qeq-zero-fill-package-v1'
    for entry in manifest['files']:
        p=ROOT/entry['path']
        assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256']
    sif=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
    assert sha(sif)==manifest['sdk_image_sha256']
    for name in ('logs','tmp','builds','captures'):(ROOT/name).mkdir()
    os.environ.update({'TMPDIR':str(ROOT/'tmp'), 'APPTAINER_BINDPATH':f'{ROOT}:{ROOT}',
                       'SINGULARITY_BINDPATH':f'{ROOT}:{ROOT}', 'PYTHONDONTWRITEBYTECODE':'1',
                       'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1',
                       'PATH':str(SDK)+':'+os.environ['PATH']})
    deadline=time.monotonic()+2700
    print(json.dumps({'status':'waiting-for-existing-profile-repeats'}),flush=True)
    while not (PREVIOUS/'repeat-control-v1/completed.json').is_file():
        if time.monotonic()>deadline:raise TimeoutError('Existing profiling repeats did not complete; no compile/capture started')
        time.sleep(20)
    previous=[]
    for run in ('0-original','1-off','2-on','3-on','4-off','5-original'):
        folder=PREVIOUS/'captures'/run
        record=json.loads((folder/'result.json').read_text())
        assert record['status']=='validated' and sha(folder/'raw.npz')==record['raw_sha256']
        previous.append({'run':run,'result_sha256':sha(folder/'result.json'),'raw_sha256':record['raw_sha256']})
    write_json(ROOT/'prior_profile_completion.json',{'previous_root':str(PREVIOUS),'captures':previous})
    builds={'schema':'qeq-zero-fill-builds-v1','package_manifest_sha256':sha(ROOT/'package_manifest.json'),'arms':{}}
    for arm in ('baseline','vector210','allbuffers'):
        definition=manifest['experimental_arms'][arm]
        layout=ROOT/definition['layout']
        assert sha(layout)==definition['layout_sha256'] and sha(ROOT/definition['pe'])==definition['pe_sha256']
        params='width:15,height:7,N:105,MAX_DEGREE:66,REDUCE_COLOR_ID:8,REPLACE_INTERVAL:8,MAX_GATHER_RECORDS:128'
        argv=[str(SDK/'cslc'),'./'+layout.name,'--arch=wse3','--fabric-dims=22,9',
              '--fabric-offsets=4,1','--params='+params,'--memcpy','--channels=1',
              '--width-west-buf=0','--width-east-buf=0','-o',str(ROOT/'builds'/arm),'--out-routes']
        command('compile-'+arm,argv,layout.parent)
        builds['arms'][arm]={'compiled_tree_sha256':tree_sha(ROOT/'builds'/arm),
                             'build_relpath':'builds/'+arm, 'layout_sha256':definition['layout_sha256'],
                             'pe_sha256':definition['pe_sha256'],
                             'parameters':json.loads((ROOT/'builds'/arm/'out.json').read_text())['params']}
    write_json(ROOT/'experiment_builds.json',builds)
    for i,arm in enumerate(ARM_ORDER):
        assert tree_sha(ROOT/'builds'/arm)==builds['arms'][arm]['compiled_tree_sha256']
        command(f'capture-{i}-{arm}',[str(SDK/'cs_python'),str(ROOT/'run_profile.py'),
                '--compiled',str(ROOT/'builds'/arm),'--output',str(ROOT/'captures'/f'{i}-{arm}'),
                '--profile','original'],ROOT)
    write_json(ROOT/'completed.json',{'status':'six-buffer-fill-captures-complete','runs':list(ARM_ORDER)})


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        write_json(ROOT/'failure.json',{'status':'stopped','error':repr(error),'automatic_retry':False})
        raise
