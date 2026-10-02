"""Initial isolated build attempt. No atom changes or science run inside this file."""
from guard import ROOT,TC,run

ZIG=TC/'zig-x86_64-windows-0.16.0/zig.exe'
CM=ROOT/'cmake-tool/cmake/data/bin/cmake.exe'
NJ=ROOT/'ninja-tool/ninja/data/bin/ninja.exe'

def main():
    run('import-blas-v1',[ZIG,'dlltool','-d',ROOT/'blas.def','-l',ROOT/'blas-import.lib','-m','i386:x86-64'],30)
    run('compile-lapack-test-v1',[ZIG,'c++','-std=c++17','-O2','-fno-fast-math','-ffp-contract=off',ROOT/'lapack_test.cpp',ROOT/'blas-import.lib','-o',ROOT/'lapack-test.exe'],180)
    run('lapack-known-answer-v1',[ROOT/'lapack-test.exe'],30)
    args=[CM,'-S',ROOT,'-B',ROOT/'build-original-v1','-G','Ninja',
          '-DCMAKE_MAKE_PROGRAM='+str(NJ),'-DCMAKE_CXX_COMPILER='+str(ROOT/'zig-cxx.cmd'),
          '-DCMAKE_AR='+str(ROOT/'zig-ar.cmd'),'-DCMAKE_RANLIB='+str(ROOT/'zig-ranlib.cmd'),
          '-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_FLAGS_RELEASE=-O2 -DNDEBUG -fno-fast-math -ffp-contract=off -Wno-nullability-completeness',
          '-DBUILD_MPI=OFF','-DBUILD_OMP=OFF','-DBUILD_SHARED_LIBS=OFF','-DBUILD_TESTING=OFF',
          '-DPKG_KSPACE=ON','-DPKG_MOLECULE=ON','-DFFT=KISS','-DFFT_SINGLE=OFF',
          '-DWITH_GZIP=OFF','-DWITH_PNG=OFF','-DWITH_JPEG=OFF','-DWITH_FFMPEG=OFF']
    run('configure-original-v1',args,180)
    run('build-original-v1',[CM,'--build',ROOT/'build-original-v1','--parallel','2'],3600)

if __name__=='__main__':main()
