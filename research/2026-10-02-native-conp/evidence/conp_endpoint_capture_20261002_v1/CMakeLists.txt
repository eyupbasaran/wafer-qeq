cmake_minimum_required(VERSION 3.15)
project(ConpNativeReproduction LANGUAGES CXX)
add_subdirectory(integrated/cmake lammps)
# Symbol namespace adaptation for the preserved SciPy OpenBLAS DLL only.
target_compile_definitions(lammps PRIVATE
  dgetrf_=scipy_dgetrf_ dgetri_=scipy_dgetri_ dsysv_=scipy_dsysv_
  dgemv_=scipy_dgemv_ dgesv_=scipy_dgesv_ dgels_=scipy_dgels_ dgelsd_=scipy_dgelsd_
  FFT_DOUBLE CONP_NO_DEBUG)
target_link_libraries(lammps PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/blas-import.lib")
