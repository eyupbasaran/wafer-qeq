"""Build only, no experimental run until source/qualification checks pass."""
from guard import ROOT,run
OLD=ROOT.parent/'conp_lammps_native_20261002_v1'
def main():
    cm=OLD/'cmake-tool/cmake/data/bin/cmake.exe';nj=OLD/'ninja-tool/ninja/data/bin/ninja.exe'
    args=[cm,'-S',ROOT,'-B',ROOT/'build-v1','-G','Ninja','-DCMAKE_MAKE_PROGRAM='+str(nj),
          '-DCMAKE_CXX_COMPILER='+str(ROOT/'zig-cxx.cmd'),'-DCMAKE_AR='+str(ROOT/'zig-ar.cmd'),'-DCMAKE_RANLIB='+str(ROOT/'zig-ranlib.cmd'),
          '-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_FLAGS_RELEASE=-O2 -DNDEBUG -fno-fast-math -ffp-contract=off -Wno-nullability-completeness',
          '-DBUILD_MPI=OFF','-DBUILD_OMP=OFF','-DBUILD_SHARED_LIBS=OFF','-DBUILD_TESTING=OFF',
          '-DPKG_KSPACE=ON','-DPKG_MOLECULE=ON','-DFFT=KISS','-DFFT_SINGLE=OFF',
          '-DWITH_GZIP=OFF','-DWITH_PNG=OFF','-DWITH_JPEG=OFF','-DWITH_FFMPEG=OFF']
    run('configure-v1',args,180)
    run('build-v1',[cm,'--build',ROOT/'build-v1','--parallel','2'],1500)
if __name__=='__main__':main()
