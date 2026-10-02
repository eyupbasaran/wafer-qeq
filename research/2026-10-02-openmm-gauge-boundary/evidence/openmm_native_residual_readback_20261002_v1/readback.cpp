#include "ReferenceConstantPotential.h"
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace OpenMM {
struct StaticResidualReadback {
    static void evaluate(ReferenceConstantPotential& evaluator, int count,
            const std::vector<Vec3>& positions, std::vector<double>& charges,
            const std::vector<std::set<int>>& exclusions, const std::vector<int>& mapping,
            const std::vector<std::array<double,3>>& parameters,
            std::vector<double>& gradient, ReferencePME& pme) {
        evaluator.getDerivatives(count,count,positions,charges,exclusions,mapping,mapping,parameters,gradient,pme);
    }
};
}
using namespace OpenMM;

template<class T> static T read(std::ifstream& stream) {
    T value;stream.read(reinterpret_cast<char*>(&value),sizeof(value));
    if(!stream)throw std::runtime_error("Truncated input");return value;
}

int main(int argc,char** argv) {
    try {
        static_assert(sizeof(double)==8,"Requires IEEE binary64");
        if(argc!=2)throw std::runtime_error("One preserved binary input required");
        const uint32_t endian=1;if(*reinterpret_cast<const unsigned char*>(&endian)!=1)throw std::runtime_error("Little endian required");
        std::ifstream stream(argv[1],std::ios::binary);char magic[8];stream.read(magic,8);
        const char expected[8]={'C','P','R','B','V','1',0,0};
        if(!stream||std::memcmp(magic,expected,8))throw std::runtime_error("Bad input magic");
        int n=read<uint32_t>(stream),points=read<uint32_t>(stream);double factor=read<double>(stream);
        if((n!=4&&n!=32&&n!=64&&n!=128)||points<1||points>9||(factor!=1.&&factor!=1.01))throw std::runtime_error("Unregistered input geometry");
        int count=2*n*n;std::vector<Vec3> positions;std::vector<std::set<int>> exclusions(count);
        std::vector<int> mapping(count);std::iota(mapping.begin(),mapping.end(),0);
        std::vector<std::array<double,3>> parameters(count);std::vector<double> gradient(count);
        for(int plane=0;plane<2;plane++)for(int i=0;i<n;i++)for(int j=0;j<n;j++)
            positions.push_back(Vec3((i+.5)*.288,(j+.5)*.288,2+(plane-.5)*.288));
        Vec3 box[3]={Vec3(n*.288,0,0),Vec3(0,n*.288,0),Vec3(0,0,4)};
        int mesh[3]={4*n,4*n,128};NeighborList neighbors;
        computeNeighborListVoxelHash(neighbors,count,positions,exclusions,box,true,.4,0.0);
        std::cout<<std::setprecision(17);
        for(int p=0;p<points;p++) {
            uint32_t point=read<uint32_t>(stream);double low=read<double>(stream),high=read<double>(stream);
            std::vector<double> charges(count);
            stream.read(reinterpret_cast<char*>(charges.data()),count*sizeof(double));
            if(!stream)throw std::runtime_error("Truncated charges");
            const std::vector<double> original=charges;
            if(!std::isfinite(low)||!std::isfinite(high))throw std::runtime_error("Nonfinite target");
            for(int i=0;i<count;i++) {
                if(!std::isfinite(charges[i]))throw std::runtime_error("Nonfinite input charge");
                parameters[i]={i<count/2?low:high,.08*(i<count/2?1.:factor),0.};
            }
            ReferenceConstantPotential evaluator(.4,&neighbors,box,false,6,mesh,1e-4,true,0,Vec3());
            ReferencePME pme(6,count,mesh,5,1);
            StaticResidualReadback::evaluate(evaluator,count,positions,charges,exclusions,mapping,parameters,gradient,pme);
            if(std::memcmp(charges.data(),original.data(),count*sizeof(double)))throw std::runtime_error("Readback changed charge words");
            double mean=0;for(double value:gradient){if(!std::isfinite(value))throw std::runtime_error("Nonfinite native derivative");mean+=value;}mean/=count;
            double norm=0;for(double value:gradient)norm+=(value-mean)*(value-mean);
            std::cout<<"{\"point\":"<<point<<",\"n\":"<<n<<",\"factor\":"<<factor
                <<",\"low\":"<<low<<",\"high\":"<<high<<",\"charges_bitwise_unchanged\":true,\"solver_calls\":0,\"integration_steps\":0"
                <<",\"source_order_projected_rms\":"<<std::sqrt(norm/count)<<",\"gradient\":[";
            for(int i=0;i<count;i++){if(i)std::cout<<',';std::cout<<gradient[i];}
            std::cout<<"]}"<<std::endl;
        }
        if(stream.peek()!=std::char_traits<char>::eof())throw std::runtime_error("Trailing unparsed bytes");
    } catch(const std::exception& e) {std::cerr<<e.what()<<std::endl;return 1;}
}
