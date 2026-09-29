"""Bounded simulator-only diagnostic sequence in a fresh workspace."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
EXP = ROOT / 'repo/experiments/006_cho105_sparse_wse'


def command(label, argv, cwd):
    log = ROOT / 'logs' / (label + '.log')
    print(json.dumps({'event':'start','label':label,'command':argv}), flush=True)
    start = time.monotonic()
    with log.open('xb') as f:
        p = subprocess.run(argv, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, timeout=900)
    record = {'label': label, 'exit_code': p.returncode, 'wall_seconds': time.monotonic()-start,
              'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest()}
    print(json.dumps(record), flush=True)
    with (ROOT/'logs'/(label+'.json')).open('x') as f:
        json.dump(record, f, indent=2)
    if p.returncode:
        print(log.read_text(errors='replace')[-6000:], flush=True)
        raise SystemExit(p.returncode)


def main():
    (ROOT/'logs').mkdir()
    (ROOT/'tmp').mkdir()
    (ROOT/'builds').mkdir()
    (ROOT/'captures').mkdir()
    os.environ['TMPDIR'] = str(ROOT/'tmp')
    os.environ['APPTAINER_BINDPATH'] = f'{ROOT}:{ROOT}'
    os.environ['SINGULARITY_BINDPATH'] = f'{ROOT}:{ROOT}'
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['OPENBLAS_NUM_THREADS'] = '1'
    os.environ['OMP_NUM_THREADS'] = '1'
    os.environ['PATH'] = str(SDK) + ':' + os.environ['PATH']
    command('sdk-probe', [str(SDK/'cs_python'), '-c',
       'import json,sys,numpy,scipy; from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime; print(json.dumps({"python":sys.version,"numpy":numpy.__version__,"scipy":scipy.__version__}))'], ROOT)
    command('host-oracle', [str(SDK/'cs_python'), str(EXP/'run_m3_pcg_full_solve.py'),
       '--host-only', '--output', str(ROOT/'host-oracle.json')], ROOT)
    for mode in ('original', 'off', 'on'):
        layout = 'layout_m3_pcg_full_solve.csl' if mode == 'original' else 'layout_m3_pcg_full_solve_profile.csl'
        params = 'width:15,height:7,N:105,MAX_DEGREE:66,REDUCE_COLOR_ID:8,REPLACE_INTERVAL:8,MAX_GATHER_RECORDS:128'
        if mode != 'original':
            params += f',ENABLE_PROFILE:{int(mode=="on")},MAX_PROFILE_EVENTS:1024'
        argv = [str(SDK/'cslc'), './'+layout, '--arch=wse3', '--fabric-dims=22,9',
                '--fabric-offsets=4,1', '--params='+params, '--memcpy','--channels=1',
                '--width-west-buf=0','--width-east-buf=0', '-o', str(ROOT/'builds'/mode), '--out-routes']
        command('compile-'+mode, argv, EXP)
    for i, mode in enumerate(('original','off','on','on','off','original')):
        command(f'capture-{i}-{mode}', [str(SDK/'cs_python'),str(ROOT/'run_profile.py'),
                '--compiled',str(ROOT/'builds'/mode), '--output',str(ROOT/'captures'/f'{i}-{mode}'),
                '--profile',mode],ROOT)
    print(json.dumps({'status':'all-captures-complete','root':str(ROOT)}),flush=True)


if __name__ == '__main__':
    main()
