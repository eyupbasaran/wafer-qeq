// Fresh Reference contexts only. No integrator steps, minimization or plugins.
#include "openmm/System.h"
#include "openmm/Context.h"
#include "openmm/Platform.h"
#include "openmm/ConstantPotentialForce.h"
#include "openmm/HarmonicBondForce.h"
#include "openmm/HarmonicAngleForce.h"
#include "openmm/VerletIntegrator.h"
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using namespace OpenMM;

static void array(const std::vector<double>& v) {
    std::cout << '[';
    for (size_t i=0;i<v.size();i++) {if(i) std::cout << ','; std::cout << v[i];}
    std::cout << ']';
}
static void vectors(const std::vector<Vec3>& v) {
    std::cout << '[';
    for (size_t i=0;i<v.size();i++) {if(i) std::cout << ','; std::cout << '[' << v[i][0] << ',' << v[i][1] << ',' << v[i][2] << ']';}
    std::cout << ']';
}
int main(int argc,char** argv) {
    try {
        if(argc!=2) throw std::runtime_error("Expected one frozen cohort file");
        std::ifstream input(argv[1]);
        if(!input) throw std::runtime_error("Cannot read frozen cohort");
        std::string name,family,method;
        double d,u;int charged,gauge,polarity;
        std::cout << std::setprecision(17);
        while(input >> name >> family >> method >> d >> u >> charged >> gauge >> polarity) {
            System system;
            auto* f=new ConstantPotentialForce();
            std::vector<Vec3> positions;
            system.setDefaultPeriodicBoxVectors(Vec3(4,0,0),Vec3(0,4,0),Vec3(0,0,family=="pair"?4:6));
            if(family=="pair") {
                for(int i=0;i<2;i++) {system.addParticle(0);f->addParticle(0);f->addElectrode(std::set<int>{i},i?u:-u,.1,0);}
                positions={Vec3(1,2,2),Vec3(1+d,2,2)};
            }
            else if(family=="control") {
                const double VOLT=1.602176634e-19*6.02214076e23/1000;
                for(double z: {1.,5.}) for(double x: {.5,1.5,2.5,3.5}) for(double y: {.5,1.5,2.5,3.5}) positions.push_back(Vec3(x,y,z));
                positions.push_back(Vec3(1.8,1.7,3));positions.push_back(Vec3(1.907,1.703,3));positions.push_back(Vec3(1.777,1.793,3));
                for(int i=0;i<35;i++) {
                    system.addParticle(i<32?0:(i==32?15.9994:1.008));
                    f->addParticle(i<32?0:polarity*(i==32?(-.834+(charged?.5:0)):.417));
                }
                for(int start: {0,16}) {
                    std::set<int> ids;for(int i=start;i<start+16;i++)ids.insert(i);
                    f->addElectrode(ids,polarity*(gauge+(start==0?-1:1))*VOLT,start==0?.04:.08,0);
                }
                f->addException(32,33,0);f->addException(32,34,0);f->addException(33,34,0);
                auto* bonds=new HarmonicBondForce();
                bonds->addBond(32,33,.09572,2*450*4.184*100);bonds->addBond(32,34,.09572,2*450*4.184*100);
                bonds->setUsesPeriodicBoundaryConditions(true);bonds->setForceGroup(1);system.addForce(bonds);
                auto* angles=new HarmonicAngleForce();
                angles->addAngle(33,32,34,104.52*std::acos(-1.0)/180,2*55*4.184);
                angles->setUsesPeriodicBoundaryConditions(true);angles->setForceGroup(1);system.addForce(angles);
            }
            else throw std::runtime_error("Invalid fixture family");
            f->setUseChargeConstraint(true);f->setChargeConstraintTarget(0);
            f->setConstantPotentialMethod(method=="matrix"?ConstantPotentialForce::Matrix:ConstantPotentialForce::CG);
            f->setUsePreconditioner(method=="pcg");f->setCGErrorTolerance(1e-6);
            f->setCutoffDistance(1.5);f->setPMEParameters(3,96,96,family=="pair"?96:144);
            f->setForceGroup(0);system.addForce(f);
            VerletIntegrator integrator(.001);
            Context context(system,integrator,Platform::getPlatformByName("Reference"));
            context.setPositions(positions);
            State state=context.getState(State::Energy|State::Forces);
            std::vector<double> charges;f->getCharges(context,charges);
            if(context.getStepCount()!=0)throw std::runtime_error("Nonzero integration step");
            std::cout << "{\"name\":\"" << name << "\",\"family\":\"" << family << "\",\"method\":\"" << method
                      << "\",\"version\":\"" << Platform::getOpenMMVersion() << "\",\"platform\":\"" << context.getPlatform().getName()
                      << "\",\"step_count\":0,\"charges_e\":";
            array(charges);std::cout << ",\"grand_energy_kj_mol\":" << state.getPotentialEnergy() << ",\"forces_kj_mol_nm\":";
            vectors(state.getForces());std::cout << "}" << std::endl;
        }
        if(!input.eof())throw std::runtime_error("Incomplete cohort parse");
    }
    catch(const std::exception& e) {std::cerr << e.what() << std::endl;return 1;}
}
