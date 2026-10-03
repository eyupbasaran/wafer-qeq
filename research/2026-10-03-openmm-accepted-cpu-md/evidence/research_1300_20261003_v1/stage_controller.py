"""Remote bounded supervisor. PAYLOAD is supplied by the local transfer builder."""
import base64
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
import zipfile

P = Path
ROOT = P('/run/qeq-openmm-20261003-v2')
GUARD = P('/opt/waferqeq-vm-guard/v1/guard.py')
JOB = 'openmm-linux-20261003-v1'
assert re.fullmatch('[a-z0-9][a-z0-9-]{0,63}', PAYLOAD['stage'])
bound = PAYLOAD['seconds']
assert 1 <= bound <= 480
assert time.time()+bound+180 < dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc).timestamp()
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == 'i-05427334d0e0bf830'
assert P('/proc/sys/kernel/random/boot_id').read_text().strip() == 'f8e6ec29-0289-483e-b26e-de0fb325fd54'
assert hashlib.sha256(GUARD.read_bytes()).hexdigest() == 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
r = subprocess.run(['sudo','-n','python3',str(GUARD),'--dry-run','status'], capture_output=True,text=True,timeout=15)
assert r.returncode == 0
guard = json.loads(r.stdout)
assert not guard['state']['requested']
assert guard['state']['jobs'][JOB]['phase'] == 'active'
assert all(v['phase']=='received' or k==JOB for k,v in guard['state']['jobs'].items())
assert all(x == f'process:{os.getpid()}:python3' for x in guard['busy']), guard['busy']
stage = ROOT/PAYLOAD['stage']
stage.mkdir(mode=0o700, exist_ok=False)
archive = base64.b64decode(PAYLOAD['archive'])
assert hashlib.sha256(archive).hexdigest() == PAYLOAD['archive_sha256']
with zipfile.ZipFile(io.BytesIO(archive)) as z:
    assert sum(i.file_size for i in z.infolist()) < 20*1024**2
    assert all(not P(n).is_absolute() and '..' not in P(n).parts for n in z.namelist())
    z.extractall(stage)
site = ROOT/'site'
env = dict(os.environ, PYTHONPATH=str(site), PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(stage),
           OPENMM_PLUGIN_DIR=str(site/'OpenMM.libs/lib/plugins'), OPENMM_CPU_THREADS='4',
           OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='4')
start = time.monotonic()
peak_rss = 0
reason = 'completed'
with (stage/'stdout.txt').open('xb') as out, (stage/'stderr.txt').open('xb') as err:
    child = subprocess.Popen(['python3','-B',PAYLOAD['worker'], *PAYLOAD.get('args',[])], cwd=stage,
                             env=env, stdout=out,stderr=err,start_new_session=True)
    ticks = P(f'/proc/{child.pid}/stat').read_text().split(') ',1)[1].split()[19]
    with (stage/'identity.json').open('x') as f:
        json.dump({'pid':child.pid,'start_ticks':ticks,'boot_id':guard['state']['boot_id'],
                   'bound_seconds':bound,'supervisor_pid':os.getpid()}, f)
    try:
        while child.poll() is None:
            rss = 0
            for p in P('/proc').glob('[0-9]*/stat'):
                try:
                    s = p.read_text().split(') ',1)[1].split()
                    if int(s[2]) == child.pid:
                        rss += int(s[21])*os.sysconf('SC_PAGE_SIZE')
                except FileNotFoundError:
                    pass
            peak_rss = max(peak_rss,rss)
            mem = dict(line.split(':',1) for line in P('/proc/meminfo').read_text().splitlines())
            if time.monotonic()-start > bound:
                reason = 'wall_bound'
            elif rss > 4*1024**3:
                reason = 'rss_bound'
            elif int(mem['MemAvailable'].split()[0])*1024 < 4*1024**3:
                reason = 'memory_reserve'
            elif sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file()) > 512*1024**2:
                reason = 'ram_storage_bound'
            if reason != 'completed':
                os.killpg(child.pid,signal.SIGTERM)
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid,signal.SIGKILL)
                break
            time.sleep(.5)
        child.wait(timeout=10)
    finally:
        if child.poll() is None:
            os.killpg(child.pid,signal.SIGKILL)
            child.wait(timeout=10)
result = {'stage':PAYLOAD['stage'],'returncode':child.returncode,'reason':reason,
          'wall_seconds':time.monotonic()-start,'peak_process_group_rss_bytes':peak_rss,
          'artifacts':{},'stdout_tail':(stage/'stdout.txt').read_text(errors='replace')[-5000:],
          'stderr_tail':(stage/'stderr.txt').read_text(errors='replace')[-4000:]}
all_paths = [p for p in stage.rglob('*') if p.is_file()]
omitted = [p for p in all_paths if p.suffix in PAYLOAD.get('skip_suffix',[])]
result['not_returned_intermediates'] = {str(p.relative_to(stage)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in omitted}
paths = [p for p in all_paths if p not in omitted]
assert sum(p.stat().st_size for p in paths) < 20*1024**2, 'Explicit retrieval needed, no automatic rerun'
for p in sorted(paths):
    raw = p.read_bytes()
    result['artifacts'][str(p.relative_to(stage))] = {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                                                     'base64':base64.b64encode(raw).decode()}
print(json.dumps(result))
