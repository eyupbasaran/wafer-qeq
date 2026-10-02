#include "openmm/System.h"
#include "openmm/Context.h"
#include "openmm/Platform.h"
#include "openmm/ConstantPotentialForce.h"
#include "openmm/VerletIntegrator.h"
#include <cmath>
#include <iomanip>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using namespace OpenMM;
int main(int argc,char** argv) {
    try {
        if(argc!=8)throw std::runtime_error("name n a gap width u method");
        std::string name=argv[1],method=argv[7];int n=std::stoi(argv[2]);
        double a=std::stod(argv[3]),gap=std::stod(argv[4]),width=std::stod(argv[5]),u=std::stod(argv[6]);
        if(n<4 || n>64 || (method!="matrix"&&method!="cg"&&method!="pcg"))throw std::runtime_error("Invalid admitted case");
        System system;system.setDefaultPeriodicBoxVectors(Vec3(n*a,0,0),Vec3(0,n*a,0),Vec3(0,0,4));
        auto* f=new ConstantPotentialForce();std::vector<Vec3> positions;
        for(int plane=0;plane<2;plane++) {
            std::set<int> ids;
            for(int i=0;i<n;i++)for(int j=0;j<n;j++) {
                int id=system.addParticle(0);ids.insert(id);f->addParticle(0);
                positions.push_back(Vec3((i+.5)*a,(j+.5)*a,2+(plane==0?-.5:.5)*gap));
            }
            f->addElectrode(ids,plane==0?-u:u,width,0);
        }
        f->setUseChargeConstraint(true);f->setChargeConstraintTarget(0);
        f->setConstantPotentialMethod(method=="matrix"?ConstantPotentialForce::Matrix:ConstantPotentialForce::CG);
        f->setUsePreconditioner(method=="pcg");f->setCGErrorTolerance(1e-4);
        f->setCutoffDistance(.4);f->setPMEParameters(6,4*n,4*n,128);system.addForce(f);
        VerletIntegrator integrator(.001);Context context(system,integrator,Platform::getPlatformByName("Reference"));
        context.setPositions(positions);State state=context.getState(State::Energy|State::Forces);
        std::vector<double> q;f->getCharges(context,q);
        if(context.getStepCount()!=0)throw std::runtime_error("Unexpected integration");
        std::cout<<std::setprecision(17)<<"{\"name\":\""<<name<<"\",\"n\":"<<n<<",\"N\":"<<2*n*n<<",\"a_nm\":"<<a<<",\"gap_nm\":"<<gap
                 <<",\"width_nm\":"<<width<<",\"u_kj_mol_e\":"<<u<<",\"method\":\""<<method<<"\",\"step_count\":0,\"version\":\""<<Platform::getOpenMMVersion()
                 <<"\",\"platform\":\""<<context.getPlatform().getName()<<"\",\"grand_energy_kj_mol\":"<<state.getPotentialEnergy()<<",\"charges_e\":[";
        for(int i=0;i<q.size();i++) {if(i)std::cout<<',';std::cout<<q[i];}
        std::cout<<"],\"forces_kj_mol_nm\":[";auto forces=state.getForces();
        for(int i=0;i<forces.size();i++) {if(i)std::cout<<',';std::cout<<'['<<forces[i][0]<<','<<forces[i][1]<<','<<forces[i][2]<<']';}
        std::cout<<"]}"<<std::endl;
    }catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 1;}
}
