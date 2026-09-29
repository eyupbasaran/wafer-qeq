"""Bounded Stage-C worker: one WSE3 simulator-target compile, one runtime."""
from __future__ import annotations
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
from common import PARAMS, SDK_IMAGE_SHA, inventory, require, sha, verify_package, write_json
from memory_inspection import sections

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'


def command(label, argv, cwd, timeout):
    record = {'label':label,'argv':argv,'timeout_seconds':timeout,'automatic_retry':False}
    log = ROOT/'logs'/(label+'.log')
    start = time.monotonic()
    try:
        with log.open('xb') as stream:
            proc = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=stream,
                                    stderr=subprocess.STDOUT, start_new_session=True)
            record['pid'] = proc.pid
            try:
                record['exit_code'] = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                record['timeout'] = True
                try: os.killpg(proc.pid, signal.SIGTERM)
                except ProcessLookupError: pass
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    proc.poll()
                    try: os.killpg(proc.pid, 0)
                    except ProcessLookupError: break
                    time.sleep(0.2)
                try: os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                proc.wait(timeout=15)
                raise
        require(record['exit_code'] == 0, f'{label} failed with exit {record["exit_code"]}')
    except BaseException as error:
        record['error'] = repr(error); raise
    finally:
        record['wall_seconds_custody_only'] = time.monotonic()-start
        record['log_sha256'] = sha(log) if log.is_file() else None
        write_json(ROOT/'logs'/(label+'.json'), record)
        print(json.dumps(record), flush=True)


def main():
    manifest_sha = sha(ROOT/'package_manifest.json')
    manifest = verify_package(ROOT, manifest_sha)
    require(sha(IMAGE) == SDK_IMAGE_SHA, 'SDK container differs')
    for name, expected in manifest['sdk_launchers'].items():
        require(sha(SDK/name) == expected, 'SDK launcher differs')
    for name in ('logs','tmp'): (ROOT/name).mkdir(exist_ok=False)
    os.environ.update({'TMPDIR':str(ROOT/'tmp'),'APPTAINER_BINDPATH':f'{ROOT}:{ROOT}',
        'SINGULARITY_BINDPATH':f'{ROOT}:{ROOT}','PYTHONDONTWRITEBYTECODE':'1',
        'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','PATH':str(SDK)+':'+os.environ['PATH']})
    write_json(ROOT/'preflight.json', {'status':'package-sdk-verified','package_manifest_sha256':manifest_sha,
        'scheduled_builds':1,'scheduled_scalar_calls':8,'physical_endpoint':None})
    source = ROOT/'source/benchmarks/spmv-hypersparse/src'
    build = ROOT/'build'
    require(not build.exists(), 'Build namespace exists')
    argv = [str(SDK/'cslc'),'./layout.csl','--arch=wse3','--fabric-dims=22,9','--fabric-offsets=4,1',
            '--params='+','.join(f'{key}:{value}' for key,value in PARAMS.items()),
            '--memcpy','--channels=1','--width-west-buf=0','--width-east-buf=0',
            '-o',str(build),'--out-routes']
    command('compile-candidate',argv,source,900)
    verify_package(ROOT, manifest_sha)
    params = {key:int(value) for key,value in json.loads((build/'out.json').read_text())['params'].items()}
    require(params == PARAMS,'Compiler parameter echo differs')
    images = sorted((build/'bin').glob('out_*.elf'))
    require({p.name for p in images} == {f'out_{x}_{y}.elf' for x in range(15) for y in range(7)},
            'Compute ELF coordinate set differs')
    memory = []
    for path in images:
        records = sections(path)
        require(records,'Empty allocated-section report')
        spans = sorted((r['address'],r['address']+r['bytes']) for r in records if r['bytes'])
        require(all(a[1] <= b[0] for a,b in zip(spans,spans[1:])),'Allocated sections overlap')
        memory.append({'name':path.name,'sections':records,'high_water_bytes':max(b for a,b in spans)})
    qualification = {'status':'compiled-allocated-sections-qualified','params':params,
        'preload_inventory':inventory(build),'per_pe_memory':memory,
        'max_low_address_section_end':max(r['high_water_bytes'] for r in memory),
        'package_manifest_sha256':manifest_sha,
        'caveat':'Allocated ELF sections and non-overlap only; not a proven dynamic stack bound.'}
    write_json(ROOT/'build-qualification.json',qualification)
    command('native-correctness',[str(SDK/'cs_python'),str(ROOT/'runtime_cli.py'),
            '--root',str(ROOT),'--manifest-sha256',manifest_sha],ROOT,600)
    result = json.loads((ROOT/'capture/result.json').read_text())
    require(result['status'] == 'eight-native-spmv-calls-numerically-validated','Runtime not accepted')
    verify_package(ROOT,manifest_sha)
    write_json(ROOT/'completed.json',{'status':'one-build-eight-call-correctness-complete',
        'result_sha256':sha(ROOT/'capture/result.json'),'package_manifest_sha256':manifest_sha,
        'performance_result':None,'physical_endpoint':None,'automatic_retry':False})


if __name__ == '__main__':
    try: main()
    except BaseException as error:
        write_json(ROOT/'failure.json',{'status':'stopped','error':repr(error),'automatic_retry':False})
        raise
