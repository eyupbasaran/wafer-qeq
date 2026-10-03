"""Repair observer-owned scratch storage, without changing OpenMM binaries."""
import hashlib
import json
from pathlib import Path
import subprocess
import openmm as mm

P=Path;root=P('/run/qeq-openmm-20261003-v2');build=root/'cpu-build-v2'
text=P('official_observer.cpp').read_text()
old='''        auto oldThreadForce=kernel.data.threadForce;
        auto restoreScratch=[&]() {
            evaluator->chargeDerivatives=oldGradient;
            kernel.data.threadForce=oldThreadForce;
        };'''
new='''        // AlignedArray owns a raw allocation and has no deep-copy constructor.
        // Copy scalar values into independent standard vectors instead.
        std::vector<std::vector<float>> oldThreadForce(kernel.data.threadForce.size());
        for(size_t t=0;t<oldThreadForce.size();t++) {
            auto& source=kernel.data.threadForce[t];
            oldThreadForce[t].resize(source.size());
            for(int j=0;j<source.size();j++)oldThreadForce[t][j]=source[j];
        }
        auto restoreScratch=[&]() {
            evaluator->chargeDerivatives=oldGradient;
            for(size_t t=0;t<oldThreadForce.size();t++)
                for(size_t j=0;j<oldThreadForce[t].size();j++)kernel.data.threadForce[t][j]=oldThreadForce[t][j];
        };'''
assert text.count(old)==1;text=text.replace(old,new)
P('official-observer-v2.cpp').write_text(text)
site=P(mm.__file__).parent.parent;inc=site/'OpenMM.libs/include';lib=site/'OpenMM.libs/lib';plugins=lib/'plugins'
cmd=['g++','-shared','-fPIC','-O2','-pthread','-msse4.1','-std=c++17','-I'+str(inc),'-I'+str(inc/'openmm/reference'),
     '-I'+str(build/'source/platforms/cpu/include'),'-I'+str(build/'source/libraries/jama/include'),
     'official-observer-v2.cpp','-L'+str(plugins),'-lOpenMMCPU','-L'+str(lib),'-lOpenMM','-ldl',
     '-Wl,-rpath,'+str(plugins),'-Wl,-rpath,'+str(lib),'-o','official-observer.so']
r=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
assert r.returncode==0,r.stderr
with P('build.json').open('x') as f:json.dump({'command':cmd,'official_cpu_sha256':hashlib.sha256((plugins/'libOpenMMCPU.so').read_bytes()).hexdigest(),
    'observer_sha256':hashlib.sha256(P('official-observer.so').read_bytes()).hexdigest(),
    'repair':'Replace shallow copies of owning AlignedArray objects with deep scalar-value snapshots. Original failed observer and failed science capture preserved.'},f,indent=2)
print(P('build.json').read_text(),flush=True)
