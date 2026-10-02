// Local synthetic state-machine reproduction. See protocol.json for exclusions.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

#define CONP_NO_DEBUG
#define FUNC_MACRO(x)
constexpr int MPI_DOUBLE=0, MPI_SUM=0, MPI_MAX=1, REV_COUL=0;
void MPI_Allreduce(const double* s,double* d,int n,int,int,int) { std::copy(s,s+n,d); }
void MPI_Reduce(const double* s,double* d,int n,int,int,int,int) { std::copy(s,s+n,d); }
void set_zeros(double* x,int a,int b) { std::fill(x+a,x+b,0.0); }
enum class TOL { NONE, REL_B, RES, PE, MAX_Q, STD_Q, STD_RQ, ABS_Q };
enum class STAT { E };
enum class SUM_OP { BOTH };
struct Atom { int nlocal=0,nghost=0,ntypes=2; int *type=nullptr,*tag=nullptr; double* q=nullptr; };
struct Neighbor { int ago=0; };
struct Electro {
    Atom* atom;
    std::vector<double> A,cl,ek;
    int matvecs=0;
    double* cl_atom() { return cl.data(); }
    double* ek_atom() { return ek.data(); }
    double calc_qsum() { double s=0; for(int i=0;i<atom->nlocal;++i) s+=atom->q[i]; return s; }
    void pair_GAtoGA() {}
    void compute_GAtoGA() {
        ++matvecs;
        for(int i=0;i<atom->nlocal;++i) {
            double s=0;
            for(int j=0;j<atom->nlocal;++j) s+=A[i*atom->nlocal+j]*atom->q[j];
            ek[i]=s;
            cl[i]=atom->q[i]*s;
        }
    }
    void calc_GA_potential(STAT,STAT,SUM_OP) {}
    void set_qsqsum(double,double) {}
    void qsum_qsq() {}
    void update_qstat() {}
};
class FixConpGA {
public:
    Atom* atom; Neighbor* neighbor; Electro* electro;
    int localGA_num=0,totalGA_num=0,usedGA_num=0,extGA_num=0,Ele_num=2;
    int me=0,work_me=-1,DEBUG_LOG_LEVEL=0,world=0,maxiter=100,curriter=0;
    bool neutrality_flag=false,neutrality_state=false,GA2GA_flag=true;
    bool postreat_flag=false,calc_EleQ_flag=false,newton_pair=false;
    TOL tol_style=TOL::REL_B;
    double tolerance=1e-6,pcg_shift=0;
    double update_P_time=0,update_K_time=0,update_Q_time=0,update_Q_totaltime=0;
    std::clock_t t_begin=0,t_end=0;
    std::vector<int> localGA_seq,localGA_firstneigh,localGA_firstneigh_localIndex;
    std::vector<int> localGA_numneigh_disp,localGA_numlocalneigh,localGA_numneigh;
    std::vector<double> q_store,p_localGA_vec,ap_localGA_vec,res_localGA_vec,z_localGA_vec,z_localGA_prv_vec,localGA_firstneigh_inva;
    int* localGA_eleIndex=nullptr;
    double *B0_prev=nullptr,*B0_next=nullptr,*localGA_Vext=nullptr,*Ele_qsum=nullptr;
    void fix_forward_comm(int) {}
    void fix_reverse_comm(int) {}
    void clear_atomvec(double* p,int n) {std::fill(p,p+n,0.0);}
    void POST2ND_charge(double,double*,double*) { throw std::logic_error("excluded post-treatment reached"); }
    int reset_nonzero();
    void update_charge_pcg();
    void pcg_Matrix_Residual(double,double* const,const double* const,const double* const,const int* const,const double* const);
};

#ifdef REPAIRED
#include "repaired.inc"
#else
#include "original.inc"
#endif

double decode(const std::string& s) { uint64_t u=std::stoull(s,nullptr,16); double x; std::memcpy(&x,&u,8); return x; }
std::string word(double x) { uint64_t u; std::memcpy(&u,&x,8); char s[17]; std::snprintf(s,sizeof s,"%016llx",static_cast<unsigned long long>(u)); return s; }
std::vector<double> readvec(std::istream& in,int n) {
    std::vector<double> v(n); std::string s;
    for(double& x:v) { if(!(in>>s)) throw std::runtime_error("truncated input"); x=decode(s); }
    return v;
}
void emit(const std::vector<double>& v) {
    std::cout<<'[';
    for(size_t i=0;i<v.size();++i) {if(i) std::cout<<','; std::cout<<'"'<<word(v[i])<<'"';}
    std::cout<<']';
}
int main(int argc,char** argv) {
    if(argc!=2) return 2;
    std::ifstream in(argv[1]); int count; if(!(in>>count)||count<1||count>100) return 3;
    for(int k=0;k<count;++k) {
        std::string name,t; int n; in>>name>>n>>t;
        if(n<1||n>64) return 4;
        auto A=readvec(in,n*n),initial=readvec(in,n),external=readvec(in,n),rhs=readvec(in,n),target=readvec(in,n);
        for(auto style:{TOL::REL_B,TOL::RES}) {
            std::vector<double> q=initial,prev(n,0),next(n,0),vext=rhs,eq(2,0);
            std::vector<int> ids(n),types(n,1),tags(n),groups(n);
            for(int i=0;i<n;++i) {ids[i]=i;tags[i]=i+1;groups[i]=i%2;}
            Atom atom{n,0,2,types.data(),tags.data(),q.data()}; Neighbor neighbor;
            Electro e{&atom,A,std::vector<double>(n),std::vector<double>(n)};
            for(int i=0;i<n;++i) {
                double s=0;for(int j=0;j<n;++j) s+=A[i*n+j]*q[j];
                prev[i]=s;e.ek[i]=s+external[i];
            }
            FixConpGA f; f.atom=&atom;f.neighbor=&neighbor;f.electro=&e;
            f.localGA_num=f.totalGA_num=f.usedGA_num=f.extGA_num=n;
            f.localGA_seq=ids;f.localGA_eleIndex=groups.data();
            f.B0_prev=prev.data();f.B0_next=next.data();f.localGA_Vext=vext.data();f.Ele_qsum=eq.data();
            f.tol_style=style;f.tolerance=decode(t);
            // Upstream parser squares RES tolerances; retain its user-facing semantics.
            if(style==TOL::RES) f.tolerance*=f.tolerance;
            for(auto* v:{&f.q_store,&f.p_localGA_vec,&f.ap_localGA_vec,&f.res_localGA_vec,&f.z_localGA_vec,&f.z_localGA_prv_vec}) v->resize(n,0);
            f.localGA_firstneigh_inva.assign(n+1,1.0);
            f.localGA_firstneigh={0};f.localGA_firstneigh_localIndex={0};
            f.localGA_numneigh_disp.assign(n,0);f.localGA_numlocalneigh.assign(n,0);f.localGA_numneigh.assign(n,0);
            f.update_charge_pcg();
            bool finite=std::all_of(q.begin(),q.end(),[](double x){return std::isfinite(x);});
            std::cout<<"{\"case\":\""<<name<<"\",\"style\":\""<<(style==TOL::REL_B?"REL_B":"RES")
              <<"\",\"iter\":"<<f.curriter<<",\"matvecs\":"<<e.matvecs<<",\"finite\":"<<(finite?"true":"false")<<",\"q\":";
            emit(q);std::cout<<",\"B0_prev\":";emit(prev);std::cout<<",\"Ele_qsum\":";emit(eq);
            std::cout<<"}\n";
        }
    }
    return 0;
}
