"""No simulation: locate runtime library owners and loader dependencies."""
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path
import subprocess

root = Path('/run/qeq-openmm-20261003-v2')
plugins = root/'cpu-production-md-build-v1/plugins/baseline'
os.environ['OPENMM_PLUGIN_DIR'] = str(plugins)
os.environ['OPENMM_CPU_THREADS'] = '1'
import openmm as mm

cpu = ct.CDLL(str(plugins/'libOpenMMCPU.so'),mode=ct.RTLD_GLOBAL)
before = [s for s in Path('/proc/self/maps').read_text().splitlines() if 'OpenMMCPU' in s]
observer_path = root/'official-observer-build-v2/official-observer.so'
observer = ct.CDLL(str(observer_path))
after = [s for s in Path('/proc/self/maps').read_text().splitlines() if 'OpenMMCPU' in s]
dynamic = subprocess.run(['readelf','-d',str(observer_path)],capture_output=True,text=True,timeout=10)
record = {'simulation_launched':False,'before_observer_cpu_maps':before,'after_observer_cpu_maps':after,
          'observer_dynamic_dependencies':dynamic.stdout,'readelf_returncode':dynamic.returncode,
          'platforms':[mm.Platform.getPlatform(i).getName() for i in range(mm.Platform.getNumPlatforms())]}
with Path('inspection.json').open('x') as f:
    json.dump(record,f,indent=2)
print(json.dumps(record),flush=True)
