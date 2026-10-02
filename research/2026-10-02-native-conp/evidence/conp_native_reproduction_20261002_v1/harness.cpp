#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

using std::fabs;
#define FUNC_MACRO(x) ((void)0)

struct Atom { double* q; int ntypes; };
class FixConpGA {
 public:
  Atom* atom;
  std::vector<int> localGA_seq;
  int localGA_num = 0, Ele_num = 2, me = 0;
  double *AAA_sum1D, *B0_prev, *Ele_qsum, *Ele_vect, *localGA_Vext;
  double Uchem = 1.5, Uchem_sum = 0, Uchem_sqr = 0, UQ_corr = 0;
  double inv_AAA_sumsum = 0.25, Ushift = 0.625;
  bool neutrality_state = true;
  int reset_nonzero();
  double POST2ND_localGA_neutrality(double, double*);
};

// Generated mechanically from the pinned upstream file, without body edits.
#include "extracted_functions.inc"

double from_word(const std::string& s) {
  const std::uint64_t u = std::stoull(s, nullptr, 16);
  double x;
  std::memcpy(&x, &u, sizeof x);
  if (!std::isfinite(x)) throw std::runtime_error("non-finite fixture");
  return x;
}
void word(double x) {
  std::uint64_t u;
  std::memcpy(&u, &x, sizeof u);
  std::cout << '"' << std::hex << std::setw(16) << std::setfill('0') << u
            << std::dec << '"';
}
void words(const std::vector<double>& v) {
  std::cout << '[';
  for (std::size_t i=0; i<v.size(); ++i) { if(i) std::cout << ','; word(v[i]); }
  std::cout << ']';
}
void state(const FixConpGA& f, const std::vector<double>& q,
           const std::vector<double>& b, const std::vector<double>& v,
           const std::vector<double>& eq) {
  std::cout << "{\"q\":"; words(q);
  std::cout << ",\"b0\":"; words(b);
  std::cout << ",\"vext\":"; words(v);
  std::cout << ",\"ele_qsum\":"; words(eq);
  std::cout << ",\"uchem\":"; word(f.Uchem);
  std::cout << ",\"uchem_sum\":"; word(f.Uchem_sum);
  std::cout << ",\"uchem_sqr\":"; word(f.Uchem_sqr);
  std::cout << ",\"uq_corr\":"; word(f.UQ_corr);
  std::cout << ",\"ushift\":"; word(f.Ushift);
  std::cout << ",\"neutrality_state\":" << (f.neutrality_state ? "true" : "false") << '}';
}

int main(int argc, char** argv) {
  if (argc != 2 || !std::numeric_limits<double>::is_iec559 || sizeof(double)!=8)
    return 2;
  std::ifstream in(argv[1]);
  int cases = 0;
  if (!(in >> cases) || cases < 1 || cases > 32) return 3;
  std::cout << "{\"binary64\":true,\"runs\":[";
  bool first = true;
  for (int c=0; c<cases; ++c) {
    std::string name, arg_word;
    int n, m, have_b0, post_enabled;
    if (!(in >> name >> n >> m >> have_b0 >> post_enabled >> arg_word) ||
        n<1 || n>20000 || m<1 || m>n) return 4;
    const double branch_arg = from_word(arg_word);
    std::vector<double> input(n), weights(m);
    std::vector<int> ids(m);
    for (auto& q : input) { std::string s; in >> s; q=from_word(s); }
    for (int i=0;i<m;++i) { std::string s; in >> ids[i] >> s; weights[i]=from_word(s);
      if (ids[i]<0 || ids[i]>=n) return 5; }
    if(!in) return 6;
    for (int policy=0;policy<3;++policy) {
      std::vector<double> q=input, b(have_b0 ? m : 0, 2.0), v(m, 3.0);
      std::vector<double> eq(2, 0.0), ew(2, 0.5);
      for (int i=0;i<m;++i) eq[i%2] += q[ids[i]];
      Atom a{q.data(), 6};
      FixConpGA f;
      f.atom=&a; f.localGA_seq=ids; f.localGA_num=m;
      f.AAA_sum1D=weights.data(); f.B0_prev=have_b0 ? b.data() : nullptr;
      f.Ele_qsum=eq.data(); f.Ele_vect=ew.data(); f.localGA_Vext=v.data();
      if(!first) std::cout << ','; first=false;
      std::cout << "{\"case\":\"" << name << "\",\"policy\":" << policy
                << ",\"post_enabled\":" << (post_enabled ? "true" : "false")
                << ",\"branch_arg\":"; word(branch_arg);
      std::cout << ",\"indices\":[";
      for(int i=0;i<m;++i) { if(i) std::cout<<','; std::cout<<ids[i]; }
      std::cout << "],\"weights\":"; words(weights);
      std::cout << ",\"ele_weights\":"; words(ew);
      std::cout << ",\"inverse_capacitance\":"; word(f.inv_AAA_sumsum);
      std::cout << ",\"before\":"; state(f,q,b,v,eq);
      double ret = 0.0;
      if(post_enabled) ret=f.POST2ND_localGA_neutrality(branch_arg,q.data());
      std::cout << ",\"returned_shift\":"; word(ret);
      std::cout << ",\"after_correction\":"; state(f,q,b,v,eq);
      if(policy==0) f.reset_nonzero();
      if(policy==2) for(int i : ids) if(q[i]==0.0) q[i]+=std::numeric_limits<double>::epsilon();
      std::cout << ",\"after_reset\":"; state(f,q,b,v,eq);
      std::cout << '}';
    }
  }
  std::cout << "]}\n";
  return std::cout ? 0 : 7;
}
