"""Bounded official-wheel setup on existing executable tmpfs, not root disk."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time
import urllib.request
import zipfile

P = Path
ROOT = P('/run/qeq-openmm-20261003-v2')
GUARD = P('/opt/waferqeq-vm-guard/v1/guard.py')
JOB = 'openmm-linux-20261003-v1'
signal.alarm(240)
assert time.time() + 600 < dt.datetime(2026, 10, 3, 10, tzinfo=dt.timezone.utc).timestamp()
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == 'i-05427334d0e0bf830'
assert P('/proc/sys/kernel/random/boot_id').read_text().strip() == 'f8e6ec29-0289-483e-b26e-de0fb325fd54'
assert hashlib.sha256(GUARD.read_bytes()).hexdigest() == 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
assert os.getuid() == 1000

def guard(*args):
    r = subprocess.run(['sudo', '-n', 'python3', str(GUARD), *args], capture_output=True, text=True, timeout=15)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)

s = guard('--dry-run', 'status')
assert not s['state']['requested']
assert s['state']['jobs'][JOB]['phase'] == 'active'
assert all(j['phase'] == 'received' or k == JOB for k,j in s['state']['jobs'].items())
assert all(x == f'process:{os.getpid()}:python3' for x in s['busy']), s['busy']
assert not P('/dev/shm/qeq-openmm-20261003-v1').exists()
assert shutil.disk_usage('/run').free > 2*1024**3
mem = dict(line.split(':', 1) for line in P('/proc/meminfo').read_text().splitlines())
assert int(mem['MemAvailable'].split()[0])*1024 > 10*1024**3
assert not ROOT.exists()
subprocess.run(['sudo','-n','mkdir','-m','700',str(ROOT)],check=True,timeout=10)
subprocess.run(['sudo','-n','chown','1000:1000',str(ROOT)],check=True,timeout=10)
site = ROOT/'site'
site.mkdir()
packages = [
    ('openmm.whl', 'https://files.pythonhosted.org/packages/01/09/23fa5df6c710336300d3b69b2b409099612a100f97faed2c13df9adb73a2/openmm-8.6.1-cp312-cp312-manylinux_2_34_x86_64.whl', 14413848, 'c198fa3a0cb236ab2e8c6405b59ee8acc4ffb6b1a54d001e29c4afb8419e959b'),
    ('numpy.whl', 'https://files.pythonhosted.org/packages/51/64/7de3c91e821a2debf77c92962ea3fe6ac2bc45d0778c1cbe15d4fce2fd94/numpy-2.3.3-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl', 16641643, 'd9192da52b9745f7f0766531dcfa978b7763916f158bb63bdb8a1eca0068ab20'),
]
downloads = []
for name, url, size, expected in packages:
    dst = ROOT/name
    with urllib.request.urlopen(url, timeout=45) as inp, dst.open('xb') as out:
        while block := inp.read(1024*1024):
            out.write(block)
            assert out.tell() <= size
    assert dst.stat().st_size == size
    actual = hashlib.sha256(dst.read_bytes()).hexdigest()
    assert actual == expected
    with zipfile.ZipFile(dst) as z:
        assert sum(x.file_size for x in z.infolist()) < 100*1024**2
        assert all(not P(x.filename).is_absolute() and '..' not in P(x.filename).parts for x in z.infolist())
        z.extractall(site)
    downloads.append({'url': url, 'bytes': size, 'sha256': actual})
env = dict(os.environ, PYTHONPATH=str(site), PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(ROOT),
           OPENMM_PLUGIN_DIR=str(site/'OpenMM.libs/lib/plugins'), OPENMM_CPU_THREADS='4',
           OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='4')
code = "import openmm as m,numpy as n,json; print(json.dumps({'openmm':m.__version__,'numpy':n.__version__,'platforms':[m.Platform.getPlatform(i).getName() for i in range(m.Platform.getNumPlatforms())],'plugin_failures':list(m.Platform.getPluginLoadFailures())}))"
r = subprocess.run(['python3', '-B', '-c', code], env=env, capture_output=True, text=True, timeout=45)
assert r.returncode == 0, r.stderr
runtime = json.loads(r.stdout)
assert runtime['openmm'] == '8.6.1' and 'CPU' in runtime['platforms']
result = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'root': str(ROOT), 'job': JOB,
          'downloads': downloads, 'runtime': runtime, 'ephemeral': True, 'root_disk_science_bytes': 0,
          'ram_storage_cap_bytes': 512*1024**2, 'science_rss_cap_bytes': 4*1024**3,
          'scope': 'Official Linux wheels extracted unchanged. No Context or molecular dynamics yet.',
          'tmpfs_bytes': sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file()),
          'guard': guard('--dry-run', 'status')}
with (ROOT/'setup.json').open('x') as f:
    json.dump(result, f, indent=2)
print(json.dumps(result))
