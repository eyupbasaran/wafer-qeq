import hashlib
import json
from pathlib import Path
import subprocess
import openmm as mm

P=Path;root=P('/run/qeq-openmm-20261003-v2');build=root/'cpu-build-v2'
site=P(mm.__file__).parent.parent;inc=site/'OpenMM.libs/include';lib=site/'OpenMM.libs/lib';plugins=lib/'plugins'
official=plugins/'libOpenMMCPU.so'
r=subprocess.run(['nm','-D','--defined-only',str(official)],capture_output=True,text=True,timeout=15)
assert r.returncode==0
symbols=[s for s in r.stdout.splitlines() if 'CpuConstantPotentialForce' in s or 'CpuCalcConstantPotentialForceKernel' in s]
assert any('14getDerivativesERNS_10ThreadPoolERNS_6KernelE' in s for s in symbols)
cmd=['g++','-shared','-fPIC','-O2','-pthread','-msse4.1','-std=c++17','-I'+str(inc),'-I'+str(inc/'openmm/reference'),
     '-I'+str(build/'source/platforms/cpu/include'),'-I'+str(build/'source/libraries/jama/include'),
     'official_observer.cpp','-L'+str(plugins),'-lOpenMMCPU','-L'+str(lib),'-lOpenMM','-ldl',
     '-Wl,-rpath,'+str(plugins),'-Wl,-rpath,'+str(lib),'-o','official-observer.so']
r=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
record={'command':cmd,'returncode':r.returncode,'stderr':r.stderr,'official_cpu_sha256':hashlib.sha256(official.read_bytes()).hexdigest(),
        'exported_symbols':symbols,'scope':'Compile only an observer. No OpenMM implementation source is compiled or modified; link against installed official wheel CPU/core libraries.'}
with P('build.json').open('x') as f:json.dump(record,f,indent=2)
assert r.returncode==0,r.stderr
record['observer_sha256']=hashlib.sha256(P('official-observer.so').read_bytes()).hexdigest()
print(json.dumps(record),flush=True)
