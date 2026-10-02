"""Static native Reference build, no install and no experimental execution."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bounded_guard',ROOT.parent/'conp_setup_force_repair_20261002_v1/guard.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.TC=ROOT/'compiler-cache';G.END=dt.datetime.fromisoformat('2026-10-02T07:30:00+00:00')
OLD=ROOT.parent/'conp_lammps_native_20261002_v1'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    variant=sys.argv[1];assert variant in ['original','repaired']
    source=ROOT/('source-pristine' if variant=='original' else 'source-repaired')
    if variant=='original':
        manifest=json.loads((ROOT/'PREPARATION.json').read_text())
        for row in manifest['files']:assert sha(source/row['path'])==row['sha256']
    else:
        assert (ROOT/'ORIGINAL_QUALIFICATION.json').is_file()
        assert json.loads((ROOT/'ORIGINAL_QUALIFICATION.json').read_text())['qualified']
    cm=OLD/'cmake-tool/cmake/data/bin/cmake.exe';nj=OLD/'ninja-tool/ninja/data/bin/ninja.exe'
    args=[cm,'-S',source,'-B',ROOT/('build-'+variant),'-G','Ninja',
          '-DCMAKE_MAKE_PROGRAM='+str(nj),'-DCMAKE_CXX_COMPILER='+str(ROOT/'zig-cxx.cmd'),
          '-DCMAKE_C_COMPILER='+str(ROOT/'zig-cc.cmd'),'-DCMAKE_AR='+str(ROOT/'zig-ar.cmd'),'-DCMAKE_RANLIB='+str(ROOT/'zig-ranlib.cmd'),
          '-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_FLAGS_RELEASE=-O2 -DNDEBUG -fno-fast-math -ffp-contract=off',
          '-DCMAKE_C_FLAGS_RELEASE=-O2 -DNDEBUG -fno-fast-math -ffp-contract=off',
          '-DOPENMM_BUILD_STATIC_LIB=ON','-DOPENMM_BUILD_SHARED_LIB=OFF','-DBUILD_TESTING=OFF',
          '-DOPENMM_BUILD_C_AND_FORTRAN_WRAPPERS=OFF','-DOPENMM_BUILD_PYTHON_WRAPPERS=OFF',
          '-DOPENMM_BUILD_CPU_LIB=OFF','-DOPENMM_BUILD_CUDA_LIB=OFF','-DOPENMM_BUILD_OPENCL_LIB=OFF',
          '-DOPENMM_BUILD_HIP_LIB=OFF','-DOPENMM_BUILD_COMMON=OFF','-DOPENMM_BUILD_AMOEBA_PLUGIN=OFF',
          '-DOPENMM_BUILD_RPMD_PLUGIN=OFF','-DOPENMM_BUILD_DRUDE_PLUGIN=OFF','-DOPENMM_BUILD_PME_PLUGIN=OFF',
          '-DOPENMM_BUILD_EXAMPLES=OFF','-DPYTHON_EXECUTABLE='+sys.executable,
          '-DCMAKE_INSTALL_PREFIX='+str(ROOT/'unused-install-prefix')]
    G.run('configure-'+variant,args,180,cwd=ROOT)
    G.run('build-'+variant,[cm,'--build',ROOT/('build-'+variant),'--target','OpenMM_static','--parallel','2'],1500,cwd=ROOT)

if __name__=='__main__':main()
