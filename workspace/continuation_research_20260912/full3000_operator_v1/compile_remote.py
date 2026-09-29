"""One compiler invocation only, in an authenticated fresh namespace."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time
import process_support as support
from elf_gate import inspect_build

ROOT = Path(__file__).resolve().parent
SDK = Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE = SDK / 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
FRONTEND = '/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc'
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=2165,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)


def interrupt(signum, frame):
    raise RuntimeError('Bounded runner interrupted: ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0, runtime_sessions=0,
                  cleanup=False, automatic_retry=False)
    try:
        if os.getuid() != 1000:
            raise ValueError('Ordinary ubuntu UID required')
        if Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() != 'i-05427334d0e0bf830':
            raise ValueError('Wrong instance')
        manifest = json.loads((ROOT / 'package-manifest.json').read_text())
        if ROOT.as_posix() != manifest['remote_namespace']:
            raise ValueError('Fresh namespace mismatch')
        for name, item in manifest['files'].items():
            p = ROOT / name
            if p.is_symlink() or p.stat().st_size != item['bytes'] or support.sha(p) != item['sha256']:
                raise ValueError('Package identity: ' + name)
        mem = {line.split(':')[0]: int(line.split()[1]) * 1024
               for line in Path('/proc/meminfo').read_text().splitlines()
               if line.startswith(('MemAvailable:', 'MemTotal:'))}
        disk = shutil.disk_usage(ROOT).free
        support.write('resources.json', dict(memory=mem, disk_free_bytes=disk))
        if mem['MemAvailable'] < 2 * 1024**3 or disk < 2 * 1024**3:
            raise ValueError('Insufficient resource headroom; no cleanup')
        sdk = dict(image_sha256=support.sha(IMAGE), helper_sha256=support.sha(SDK / 'cs_python'))
        support.write('sdk.json', sdk)
        if sdk != dict(image_sha256='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a',
                       helper_sha256='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'):
            raise ValueError('SDK identity mismatch')
        (ROOT / 'logs').mkdir()
        (ROOT / 'tmp').mkdir()
        os.environ.update(TMPDIR=str(ROOT / 'tmp'), APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
                          SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}', PYTHONDONTWRITEBYTECODE='1',
                          OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                          PATH=str(SDK) + os.pathsep + os.environ['PATH'])
        args = [SDK / 'cs_python', '-B', FRONTEND, '--arch=wse3', './layout.csl',
                '--params=' + ','.join(f'{k}:{v}' for k, v in PARAMS.items()),
                '--fabric-dims=47,27', '--fabric-offsets=4,1', '-o', ROOT / 'build',
                '--memcpy', '--channels', '1', '--width-west-buf=0', '--width-east-buf=0']
        signal.signal(signal.SIGALRM, interrupt)
        limit = manifest['compile_limit_seconds']
        if limit != 1200:
            raise ValueError('Reviewed compile-v2 bound')
        signal.alarm(limit + 180)
        result.update(status='FAIL_COMPILE', compile_invocations=1)
        if not support.command('compile', args, limit, ROOT / 'source',
                               dict(deadline_epoch=manifest['deadline_epoch'])):
            return 2
        result['status'] = 'FAIL_STORED_MEMORY_INVENTORY'
        memory = inspect_build(ROOT / 'build', PARAMS, fabric_width=47, offset_x=4, offset_y=1)
        support.write('memory.json', memory)
        result.update(status='PASS_COMPILED_SHARED_OPERATOR_STATIC_INVENTORY',
                      stored_compute_images=memory['stored_compute_images'],
                      max_low_memory_end=memory['max_low_memory_end'],
                      full_solver_fit_proven=False, numerical_correctness_proven=False)
        return 0
    except BaseException as exc:
        result['error'] = repr(exc)
        return 2
    finally:
        signal.alarm(0)
        support.write('operation.json', result)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())
