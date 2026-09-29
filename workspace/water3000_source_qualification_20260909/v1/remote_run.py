"""Fresh-namespace matched run-0 source capture. Reads one JSON payload on stdin."""
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path('/home/ubuntu/qeq-water3000-source-20260909-v1')
BINARIES = {
    'stock': ('/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b/src/lmp_serial',
              'b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b'),
    'exporter': ('/home/ubuntu/waferqeq-tools/lammps-export-c4fe/src/lmp_serial',
                 '3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e'),
}

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def save_json(p, value):
    with p.open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2)
        f.write('\n')

def limits():
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_AS, (6*1024**3, 6*1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024**3, 1024**3))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

def main():
    if os.getuid()!=1000 or Path.home()!=Path('/home/ubuntu') or platform.node()!='ip-172-31-47-234':
        raise RuntimeError('Unexpected host identity')
    os.umask(0o077)
    payload=json.load(sys.stdin)
    expected={'in.water.qeq','data.water','qeq_ff.water','LICENSE','stock.in','exporter.in'}
    if set(payload['files'])!=expected:
        raise RuntimeError('Unexpected payload file set')
    files={k:base64.b64decode(v['base64'],validate=True) for k,v in payload['files'].items()}
    for name,data in files.items():
        if hashlib.sha256(data).hexdigest()!=payload['files'][name]['sha256']:
            raise RuntimeError('Input checksum mismatch: '+name)
    for arm,(name,sha) in BINARIES.items():
        p=Path(name)
        if p.is_symlink() or not p.is_file() or digest(p)!=sha:
            raise RuntimeError('Binary identity mismatch: '+arm)
    # The parent exists; this atomic mkdir fails if any prior namespace is present.
    ROOT.mkdir(mode=0o700)
    inputs=ROOT/'inputs'; inputs.mkdir(mode=0o700)
    for name,data in files.items():
        with (inputs/name).open('xb') as f: f.write(data)
    save_json(ROOT/'protocol.json', payload['protocol'])
    result={'utc_started':datetime.now(timezone.utc).isoformat(),'host':platform.node(),
            'scope':'single timestep-0 stock/exporter source qualification; no MD integration',
            'namespace':str(ROOT),'binary_identities':BINARIES,'runs':{}}
    for arm,(binary,sha) in BINARIES.items():
        work=ROOT/arm; work.mkdir(mode=0o700)
        for name in ('data.water','qeq_ff.water'):
            with (work/name).open('xb') as f: f.write(files[name])
        with (work/'in.run0').open('xb') as f: f.write(files[arm+'.in'])
        env={'PATH':'/usr/bin:/bin','HOME':'/home/ubuntu','LANG':'C','LC_ALL':'C','OMP_NUM_THREADS':'1'}
        if arm=='exporter':
            export=work/'raw'; export.mkdir(mode=0o700)
            env['WAFERQEQ_EXPORT_DIR']=str(export)
        cmd=[binary,'-in','in.run0','-log','log.lammps']
        record={'command':cmd,'environment':env,'timeout_seconds':210,
                'cpu_seconds_limit':180,'address_space_limit_bytes':6*1024**3,
                'utc_started':datetime.now(timezone.utc).isoformat()}
        save_json(work/'intent.json',record)
        print('Running '+arm+' timestep-0 source capture',file=sys.stderr,flush=True)
        with (work/'stdout.txt').open('xb') as stdout, (work/'stderr.txt').open('xb') as stderr:
            try:
                p=subprocess.run(cmd,cwd=work,env=env,stdout=stdout,stderr=stderr,
                                 timeout=210,preexec_fn=limits)
                record['returncode']=p.returncode
            except subprocess.TimeoutExpired:
                record['returncode']=None
                record['failure']='bounded run deadline exceeded; no retry'
        record['utc_finished']=datetime.now(timezone.utc).isoformat()
        save_json(work/'result.json',record)
        result['runs'][arm]=record
        if record['returncode']!=0:
            result['failure']=arm+' source process failed; subsequent arm not launched'
            break
    result['utc_finished']=datetime.now(timezone.utc).isoformat()
    result['processes_passed']=len(result['runs'])==2 and all(v['returncode']==0 for v in result['runs'].values())
    save_json(ROOT/'run-result.json',result)
    manifest={}
    for p in sorted(ROOT.rglob('*')):
        if p.is_symlink(): raise RuntimeError('Unexpected evidence symlink')
        if p.is_file():
            manifest[str(p.relative_to(ROOT))]={'size':p.stat().st_size,'sha256':digest(p)}
    save_json(ROOT/'evidence-manifest.json',manifest)
    print(json.dumps({'result':result,'evidence_manifest':manifest,
                      'manifest_sha256':digest(ROOT/'evidence-manifest.json')},indent=2),flush=True)
    return 0 if result['processes_passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())
