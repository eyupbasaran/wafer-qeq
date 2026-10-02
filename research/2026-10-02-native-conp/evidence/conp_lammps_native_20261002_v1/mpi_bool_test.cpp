#include "integrated/src/STUBS/mpi.h"
#include <cstdio>
int main() {
  int size=0;
  if (MPI_Type_size(MPI_C_BOOL,&size) || size!=sizeof(bool)) return 1;
  bool a[4]={true,false,true,false},b[4]={false,true,false,true};
  if (MPI_Allreduce(a,b,4,MPI_C_BOOL,MPI_LOR,MPI_COMM_WORLD)) return 2;
  for(int i=0;i<4;++i) if(a[i]!=b[i]) return 3;
  if(MPI_Allreduce(MPI_IN_PLACE,b,4,MPI_C_BOOL,MPI_LOR,MPI_COMM_WORLD)) return 4;
  for(int i=0;i<4;++i) if(a[i]!=b[i]) return 5;
  puts("PASS: single-rank MPI_C_BOOL size, copy and in-place no-op");
}
