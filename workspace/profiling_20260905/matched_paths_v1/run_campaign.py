"""Four matched-path simulator captures of one already-qualified binary image."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
RUNS=('0-control','1-exact','2-exact','3-control')


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def write_json(p,data):
    with p.open('x') as f:json.dump(data,f,indent=2,sort_keys=True)


def tree_sha(root):
    assert not any(p.is_symlink() for p in root.rglob('*'))
    files=sorted((p for p in root.rglob('*') if p.is_file()),key=lambda p:p.relative_to(root).as_posix())
    assert files
    return hashlib.sha256(''.join(f'{sha(p)}  ./{p.relative_to(root).as_posix()}\n' for p in files).encode()).hexdigest()


def main():
    manifest=json.loads((ROOT/'package_manifest.json').read_text())
    assert manifest['schema']=='qeq-matched-path-package-v1' and manifest['capture_order']==list(RUNS)
    for entry in manifest['files']:
        p=ROOT/entry['path']
        assert p.is_file() and not p.is_symlink()
        assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256'],entry['path']
    expected=manifest['compiled_build']['compiled_tree_sha256']
    assert tree_sha(ROOT/'build')==expected
    assert sha(SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif')==manifest['sdk_image_sha256']
    for name in ('logs','captures','tmp'):(ROOT/name).mkdir(exist_ok=False)
    os.environ.update({'TMPDIR':str(ROOT/'tmp'),'APPTAINER_BINDPATH':f'{ROOT}:{ROOT}',
        'SINGULARITY_BINDPATH':f'{ROOT}:{ROOT}','PYTHONDONTWRITEBYTECODE':'1',
        'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','PATH':str(SDK)+':'+os.environ['PATH']})
    write_json(ROOT/'preflight.json',{'status':'passed','package_manifest_sha256':sha(ROOT/'package_manifest.json'),
        'compiled_tree_sha256':expected,'sdk_image_sha256':manifest['sdk_image_sha256'],
        'files_verified':len(manifest['files']),'compilation_invoked':False,'physical_endpoint':None})
    print(json.dumps({'status':'package-build-sdk-verified','runs':list(RUNS)}),flush=True)
    for run in RUNS:
        mode=run.split('-',1)[1]
        assert tree_sha(ROOT/'build')==expected
        out=ROOT/'captures'/run
        assert not out.exists()
        argv=[str(SDK/'cs_python'),str(ROOT/'run_matched_paths.py'),'--compiled',str(ROOT/'build'),
              '--output',str(out),'--profile','original','--solve-path',mode]
        record={'run':run,'command':argv,'automatic_retry':False}
        print(json.dumps({'event':'start',**record}),flush=True)
        started=time.monotonic()
        try:
            with (ROOT/'logs'/f'{run}.log').open('xb') as f:
                proc=subprocess.run(argv,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,timeout=900)
            record['exit_code']=proc.returncode
            if proc.returncode:raise RuntimeError(f'{run} exited {proc.returncode}')
            result=json.loads((out/'result.json').read_text())
            assert result['status']=='validated' and result['solve_path']==mode
            assert sha(out/'raw.npz')==result['raw_sha256']
            assert tree_sha(ROOT/'build')==expected==result['compiled_tree_sha256']
            record['cycles']=result['validation']['full_solve_cycles']
        except Exception as error:
            record['error']=repr(error)
            raise
        finally:
            record['wall_seconds']=time.monotonic()-started
            record['log_sha256']=sha(ROOT/'logs'/f'{run}.log')
            write_json(ROOT/'logs'/f'{run}.json',record)
            print(json.dumps(record),flush=True)
    write_json(ROOT/'completed.json',{'status':'four-matched-path-captures-complete','runs':list(RUNS)})


if __name__=='__main__':
    try:main()
    except Exception as error:
        write_json(ROOT/'failure.json',{'status':'stopped','error':repr(error),'automatic_retry':False})
        raise
