#include <cmath>
#include <cstdio>
extern "C" {
void scipy_dgetrf_(const int*,const int*,double*,const int*,int*,int*);
void scipy_dgetri_(const int*,double*,const int*,const int*,double*,const int*,int*);
void scipy_dgemv_(char*,int*,int*,double*,double*,int*,double*,int*,double*,double*,int*);
void scipy_dgesv_(const int*,const int*,double*,const int*,int*,double*,const int*,int*);
}
int main() {
    int n=2,one=1,info=99,ipiv[2]={0,0},nw=128;
    double A[4]={4,1,1,3},B[4]={4,1,1,3},work[128],rhs[2]={6,7};
    scipy_dgetrf_(&n,&n,A,&n,ipiv,&info);if(info) return 2;
    scipy_dgetri_(&n,A,&n,ipiv,work,&nw,&info);if(info) return 3;
    double expected[4]={3.0/11,-1.0/11,-1.0/11,4.0/11};
    for(int i=0;i<4;++i) if(!std::isfinite(A[i])||std::fabs(A[i]-expected[i])>1e-14) return 4;
    scipy_dgesv_(&n,&one,B,&n,ipiv,rhs,&n,&info);if(info) return 5;
    if(std::fabs(rhs[0]-1)>1e-14||std::fabs(rhs[1]-2)>1e-14) return 6;
    char trans='N';double mat[4]={4,1,1,3},x[2]={1,2},y[2]={0,0},alpha=1,beta=0;
    scipy_dgemv_(&trans,&n,&n,&alpha,mat,&n,x,&one,&beta,y,&one);
    if(y[0]!=6||y[1]!=7) return 7;
    std::puts("PASS: dgetrf/dgetri inverse, dgesv solve, dgemv product; fixed 32-bit integer ABI");
    return 0;
}
