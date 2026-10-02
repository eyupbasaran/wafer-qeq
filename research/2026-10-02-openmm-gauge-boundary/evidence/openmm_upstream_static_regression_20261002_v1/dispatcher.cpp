// The upstream test source, data and assertions are not edited.
// This dispatcher excludes dynamic tests and fails closed on any step request.
#include "openmm/VerletIntegrator.h"
#include <functional>
#include <iostream>
#include <stdexcept>
#include <string>
static int attemptedSteps=0;
namespace OpenMM {
class StaticOnlyVerletIntegrator : public VerletIntegrator {
public:
    explicit StaticOnlyVerletIntegrator(double dt):VerletIntegrator(dt) {}
    void step(int) override {
        attemptedSteps++;
        throw std::runtime_error("Integration prohibited in static regression");
    }
};
}
#define VerletIntegrator StaticOnlyVerletIntegrator
#define main preserved_upstream_main_not_called
#include "TestReferenceConstantPotentialForce.cpp"
#undef main
#undef VerletIntegrator

static int passed=0;
static void check(const std::string& name, const std::function<void()>& f) {
    std::cout<<"BEGIN "<<name<<std::endl;
    f();
    if(attemptedSteps)throw std::runtime_error("Step attempt detected");
    passed++;
    std::cout<<"PASS "<<name<<std::endl;
}

int main(int argc,char** argv) {
    try {
        if(argc!=2)throw std::runtime_error("A frozen group is required");
        const std::string group=argv[1];
        if(group!="common"&&group!="matrix"&&group!="cg"&&group!="pcg")throw std::runtime_error("Unknown group");
        initializeTests(argc,argv);platformInitialize();
        if(group=="common") {
            check("coulomb_nonperiodic",[]{testCoulomb(false);});
            check("coulomb_periodic",[]{testCoulomb(true);});
            check("coulomb_overlap",[]{testCoulombOverlap();});
            check("coulomb_nonneutral",[]{testCoulombNonNeutral();});
            check("coulomb_gaussian",[]{testCoulombGaussian();});
            check("electrodes_disjoint",[]{testElectrodesDisjoint();});
            check("no_electrode_exceptions",[]{testNoElectrodeExceptions();});
            check("matrix_no_mass",[]{testElectrodeMatrixNoMass();});
            check("parallel_plate_double_cell",[]{testParallelPlateCapacitorDoubleCell();});
            check("parallel_plate_finite_field",[]{testParallelPlateCapacitorFiniteField();});
        } else {
            const auto method=group=="matrix"?ConstantPotentialForce::Matrix:ConstantPotentialForce::CG;
            const bool pre=group=="pcg";
            check("small_systems",[&]{testSmallSystems(method,pre);});
            check("no_constraint_without_electrode",[&]{testNoConstraintWithoutElectrode(method,pre);});
            check("constrain_charge",[&]{testConstrainCharge(method,pre);});
            check("update",[&]{testUpdate(method,pre);});
            check("reference_charges_field",[&]{testReferenceCharges(false,method,pre);});
            check("reference_charges_thomas_fermi",[&]{testReferenceCharges(true,method,pre);});
            check("gradient_finite_difference",[&]{testGradientFiniteDifference(method,pre);});
            check("large_neighbor_list",[&]{testLargeNeighborList(method,pre);});
        }
        if(attemptedSteps)throw std::runtime_error("Unexpected integration");
        std::cout<<"COMPLETE "<<group<<" passed="<<passed<<" attempted_steps="<<attemptedSteps<<std::endl;
        return 0;
    } catch(const std::exception& e) {
        std::cerr<<"FAILED after_passed="<<passed<<" attempted_steps="<<attemptedSteps<<" exception="<<e.what()<<std::endl;
        return 1;
    }
}
