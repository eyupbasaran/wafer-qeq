#include "openmm/System.h"
#include "openmm/Context.h"
#include "openmm/Platform.h"
#include "openmm/ConstantPotentialForce.h"
#include "openmm/VerletIntegrator.h"
#include <iomanip>
#include <iostream>
#include <memory>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using namespace OpenMM;

struct Fixture {
    System system;
    ConstantPotentialForce* force;
    VerletIntegrator integrator;
    std::vector<Vec3> positions;
    std::set<int> ids[2];
    std::unique_ptr<Context> context;
    Fixture(int n, double u, bool preconditioner): integrator(.001) {
        const double a=.288,gap=.288,w=.08;
        system.setDefaultPeriodicBoxVectors(Vec3(n*a,0,0),Vec3(0,n*a,0),Vec3(0,0,4));
        force = new ConstantPotentialForce();
        for(int plane=0;plane<2;plane++) {
            for(int i=0;i<n;i++) for(int j=0;j<n;j++) {
                int id=system.addParticle(0);ids[plane].insert(id);force->addParticle(0);
                positions.push_back(Vec3((i+.5)*a,(j+.5)*a,2+(plane==0?-.5:.5)*gap));
            }
            force->addElectrode(ids[plane],plane==0?-u:u,w,0);
        }
        force->setUseChargeConstraint(true);force->setChargeConstraintTarget(0);
        force->setConstantPotentialMethod(ConstantPotentialForce::CG);
        force->setUsePreconditioner(preconditioner);force->setCGErrorTolerance(1e-4);
        force->setCutoffDistance(.4);force->setPMEParameters(6,4*n,4*n,128);
        system.addForce(force);
        context.reset(new Context(system,integrator,Platform::getPlatformByName("Reference")));
        context->setPositions(positions);
    }
    void change(double u) {
        for(int plane=0;plane<2;plane++) force->setElectrodeParameters(plane,ids[plane],plane==0?-u:u,.08,0);
        force->updateParametersInContext(*context);
    }
};

int main(int argc,char** argv) {
    try {
        if(argc!=6) throw std::runtime_error("name n increment_over_tol cg_or_pcg warm_or_cold");
        std::string name=argv[1],method=argv[4],mode=argv[5];
        int n=std::stoi(argv[2]),scale=std::stoi(argv[3]);
        if((n!=32&&n!=64&&n!=128)||(scale!=2&&scale!=8)||(method!="cg"&&method!="pcg")||(mode!="warm"&&mode!="cold")) throw std::runtime_error("Outside admitted grid");
        const double bias=96.48533212331002,delta=scale*1e-4;
        const int indices[]={-2,-1,0,1,2,1,0,-1,-2};
        std::unique_ptr<Fixture> f;
        std::cout<<std::setprecision(17);
        for(int point=0;point<9;point++) {
            double u=bias+indices[point]*delta;
            if(point==0||mode=="cold") {f.reset();f.reset(new Fixture(n,u,method=="pcg"));}
            else f->change(u);
            std::vector<double> q;f->force->getCharges(*f->context,q);
            if(f->context->getStepCount()!=0)throw std::runtime_error("Unexpected integration");
            std::cout<<"{\"name\":\""<<name<<"\",\"point\":"<<point<<",\"index\":"<<indices[point]
                     <<",\"n\":"<<n<<",\"N\":"<<2*n*n<<",\"method\":\""<<method<<"\",\"mode\":\""<<mode
                     <<"\",\"increment_over_tol\":"<<scale<<",\"half_potential_kj_mol_e\":"<<u
                     <<",\"step_count\":0,\"version\":\""<<Platform::getOpenMMVersion()<<"\",\"platform\":\"Reference\",\"charges_e\":[";
            for(int i=0;i<q.size();i++){if(i)std::cout<<',';std::cout<<q[i];}
            std::cout<<"]}"<<std::endl;
        }
    } catch(const std::exception& e) {std::cerr<<e.what()<<std::endl;return 1;}
}
