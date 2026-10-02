#include "ReferenceConstantPotential.h"
#include "openmm/VerletIntegrator.h"
#include <cmath>
#include <cstring>
#include <iomanip>
#include <memory>
#include <stdexcept>
static int attemptedSteps=0;
namespace OpenMM {
class StaticOnlyVerletIntegrator:public VerletIntegrator {
public:
    explicit StaticOnlyVerletIntegrator(double dt):VerletIntegrator(dt){}
    void step(int) override {attemptedSteps++;throw std::runtime_error("MD prohibited");}
};
struct StaticResidualReadback {
    static void evaluate(ReferenceConstantPotential& evaluator,int total,int electrodes,
        const std::vector<Vec3>& positions,std::vector<double>& charges,
        const std::vector<std::set<int>>& exclusions,const std::vector<int>& sysToElec,
        const std::vector<int>& elecToSys,const std::vector<std::array<double,3>>& parameters,
        std::vector<double>& gradient,ReferencePME& pme) {
        evaluator.getDerivatives(total,electrodes,positions,charges,exclusions,sysToElec,elecToSys,parameters,gradient,pme);
    }
};
}
#define VerletIntegrator StaticOnlyVerletIntegrator
#define main preserved_upstream_main_not_called
#include "TestReferenceConstantPotentialForce.cpp"
#undef main
#undef VerletIntegrator
using namespace OpenMM;

struct Fixture {
    System system;ConstantPotentialForce* force;std::vector<Vec3> positions;
    StaticOnlyVerletIntegrator integrator;std::unique_ptr<Context> context;
    std::vector<std::set<int>> exclusions;std::vector<int> sysToElec,elecToSys;
    std::vector<std::array<double,3>> parameters;NeighborList neighbors;
    Vec3 box[3],field;int grid[3];double alpha;bool tf;std::set<int> ids[2];
    Fixture(bool tf,const std::string& method,double increment):integrator(.001),tf(tf) {
        makeTestReferenceSystem(true,system,force,positions);
        if(system.getNumParticles()!=966)throw std::runtime_error("Unexpected fixture size");
        force->setEwaldErrorTolerance(5e-5);force->setCGErrorTolerance(1e-4);
        force->setConstantPotentialMethod(method=="matrix"?ConstantPotentialForce::Matrix:ConstantPotentialForce::CG);
        force->setUsePreconditioner(method=="pcg");force->setUseChargeConstraint(true);
        force->setChargeConstraintTarget(0);force->setCutoffDistance(1);
        if(!tf)force->setExternalField(Vec3(100,50,25));
        for(int plane=0;plane<2;plane++) {
            double p,w,t;force->getElectrodeParameters(plane,ids[plane],p,w,t);
            force->setElectrodeParameters(plane,ids[plane],plane?200+increment:100-increment,
                plane?.1:.05,tf?(plane?.225:.50625):0.);
        }
        context.reset(new Context(system,integrator,platform));context->setPositions(positions);
        force->getPMEParametersInContext(*context,alpha,grid[0],grid[1],grid[2]);
        system.getDefaultPeriodicBoxVectors(box[0],box[1],box[2]);force->getExternalField(field);
        exclusions.resize(966);sysToElec.resize(966,-1);
        for(int i=0;i<force->getNumExceptions();i++) {
            int a,b;double product;force->getExceptionParameters(i,a,b,product);
            exclusions[a].insert(b);exclusions[b].insert(a);
        }
        for(int plane=0;plane<2;plane++)for(int id:ids[plane]) {
            sysToElec[id]=elecToSys.size();elecToSys.push_back(id);
            parameters.push_back({plane?200+increment:100-increment,plane?.1:.05,tf?(plane?.225:.50625):0.});
        }
        if(elecToSys.size()!=300)throw std::runtime_error("Unexpected electrode count");
        computeNeighborListVoxelHash(neighbors,966,positions,exclusions,box,true,1.,0.);
    }
    void change(double increment) {
        for(int plane=0;plane<2;plane++) {
            const double target=plane?200+increment:100-increment;
            force->setElectrodeParameters(plane,ids[plane],target,plane?.1:.05,tf?(plane?.225:.50625):0.);
            for(int id:ids[plane])parameters[sysToElec[id]][0]=target;
        }
        force->updateParametersInContext(*context);
    }
    std::vector<double> gradient(const std::vector<double>& q) {
        std::vector<double> copy=q,gradient(300);
        ReferenceConstantPotential evaluator(1.,&neighbors,box,force->getExceptionsUsePeriodicBoundaryConditions(),alpha,grid,1e-4,true,0.,field);
        ReferencePME pme(alpha,966,grid,5,1);
        StaticResidualReadback::evaluate(evaluator,966,300,positions,copy,exclusions,sysToElec,elecToSys,parameters,gradient,pme);
        if(std::memcmp(copy.data(),q.data(),q.size()*sizeof(double)))throw std::runtime_error("Readback mutated input charges");
        return gradient;
    }
};

int main(int argc,char** argv) {
    try {
        if(argc!=6)throw std::runtime_error("name fixture method mode scale required");
        const std::string name=argv[1],fixture=argv[2],method=argv[3],mode=argv[4];int scale=std::stoi(argv[5]);
        if((fixture!="external-field"&&fixture!="thomas-fermi")||(method!="matrix"&&method!="cg"&&method!="pcg")||
           (mode!="warm"&&mode!="cold"&&mode!="qualification")||(scale!=2&&scale!=8))throw std::runtime_error("Unregistered configuration");
        initializeTests(argc,argv);platformInitialize();const bool tf=fixture=="thomas-fermi";
        const int indices[]={-2,-1,0,1,2,1,0,-1,-2};std::unique_ptr<Fixture> f;
        std::cout<<std::setprecision(17);
        for(int point=0;point<(mode=="qualification"?1:9);point++) {
            const int index=mode=="qualification"?0:indices[point];const double increment=index*scale*1e-4;
            if(!f||mode=="cold"){f.reset();f.reset(new Fixture(tf,method,increment));}else f->change(increment);
            std::vector<double> charges;f->force->getCharges(*f->context,charges);
            if(charges.size()!=966||attemptedSteps||f->context->getStepCount()!=0)throw std::runtime_error("Bad static endpoint");
            for(int i=0;i<966;i++) {
                if(!std::isfinite(charges[i]))throw std::runtime_error("Nonfinite charge");
                if(f->sysToElec[i]<0){double fixed;f->force->getParticleParameters(i,fixed);if(charges[i]!=fixed)throw std::runtime_error("Fixed charge changed");}
            }
            double maxGoldenDifference=0;
            if(mode=="qualification") {
                std::vector<double> refCharges(300);
                if(tf) {
#include "conp_ref_charges_tf.dat"
                } else {
#include "conp_ref_charges.dat"
                }
                for(int i=0;i<300;i++){ASSERT_EQUAL_TOL(refCharges[i],charges[i],TOL);maxGoldenDifference=std::max(maxGoldenDifference,std::abs(refCharges[i]-charges[i]));}
            }
            std::vector<double> gradient=f->gradient(charges);double mean=0;
            for(double value:gradient){if(!std::isfinite(value))throw std::runtime_error("Nonfinite gradient");mean+=value;}mean/=300;
            double error=0;for(double value:gradient)error+=(value-mean)*(value-mean);
            std::cout<<"{\"name\":\""<<name<<"\",\"fixture\":\""<<fixture<<"\",\"method\":\""<<method<<"\",\"mode\":\""<<mode
                <<"\",\"point\":"<<point<<",\"index\":"<<index<<",\"scale\":"<<scale<<",\"target_low\":"<<100-increment
                <<",\"target_high\":"<<200+increment<<",\"native_rms\":"<<std::sqrt(error/300)<<",\"step_count\":0,\"step_attempts\":0"
                <<",\"readback_preserved_charge_words\":true,\"fixed_charges_unchanged\":true,\"upstream_golden_max_abs_difference\":"<<maxGoldenDifference
                <<",\"alpha\":"<<f->alpha<<",\"mesh\":["<<f->grid[0]<<','<<f->grid[1]<<','<<f->grid[2]<<"],\"electrode_ids\":[";
            for(int i=0;i<300;i++){if(i)std::cout<<',';std::cout<<f->elecToSys[i];}
            std::cout<<"],\"targets\":[";for(int i=0;i<300;i++){if(i)std::cout<<',';std::cout<<f->parameters[i][0];}
            std::cout<<"],\"charges_e\":[";for(int i=0;i<966;i++){if(i)std::cout<<',';std::cout<<charges[i];}
            std::cout<<"],\"gradient\":[";for(int i=0;i<300;i++){if(i)std::cout<<',';std::cout<<gradient[i];}
            std::cout<<"]}"<<std::endl;
        }
    }catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 1;}
}
