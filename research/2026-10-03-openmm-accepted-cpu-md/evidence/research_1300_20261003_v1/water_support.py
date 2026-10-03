import ctypes as ct
import hashlib
import math
import os
from pathlib import Path
import re
import numpy as np
import openmm as mm
from openmm import unit

P=Path
SO=P('/run/qeq-openmm-20261003-v2/water-response-v3/libreadback.so')
assert hashlib.sha256(SO.read_bytes()).hexdigest()=='6c1a0936f7d633fc0a780587c894504456a37424aed93ed86754875aebc0c2ad'
bridge=ct.CDLL(str(SO));dp=ct.POINTER(ct.c_double);ip=ct.POINTER(ct.c_int)
bridge.fixed_readback.argtypes=[ct.c_int,ct.c_int,dp,dp,ct.c_int,ip,ip,dp,dp,dp,ct.c_double,ip,dp,dp,dp,ct.c_char_p]
bridge.fixed_readback.restype=ct.c_int

class Water:
    def __init__(self,k):
        base=np.empty((966,3),dtype=np.float64)
        matches=re.findall(r'positions\[\s*(\d+)\]\s*=\s*Vec3\(([^)]+)\)',P('conp_positions.dat').read_text())
        assert len(matches)==966
        for i,nums in matches:base[int(i)]=[float(x) for x in nums.split(',')]
        self.k=k;self.copies=k*k;self.n=966*self.copies;self.ne=300*self.copies
        self.positions=np.concatenate([base+np.array([0,2*j,2*h]) for j in range(k) for h in range(k)])
        self.box=np.array([3.,2.*k,2.*k]);self.field=np.zeros(3)
        self.groups=[[966*c+i for c in range(self.copies) for i in range(300) if (base[i,0]<1.5)==left] for left in [True,False]]
        assert all(len(g)==150*self.copies for g in self.groups)
        self.elec=np.array(self.groups[0]+self.groups[1],dtype=np.int32)
        self.pairs=np.array([(966*c+300+3*w+a,966*c+300+3*w+b) for c in range(self.copies) for w in range(222) for a,b in [(0,1),(0,2),(1,2)]],dtype=np.int32)
        self.alpha=3.0348542587702925
        self.grid=np.array([44,30*k,30*k],dtype=np.int32)

    def context(self,platform,method,increment=0.,tau=1e-4):
        system=mm.System()
        system.setDefaultPeriodicBoxVectors(mm.Vec3(self.box[0],0,0),mm.Vec3(0,self.box[1],0),mm.Vec3(0,0,self.box[2]))
        force=mm.ConstantPotentialForce()
        for c in range(self.copies):
            for _ in range(300):system.addParticle(0);force.addParticle(0)
            for _ in range(222):
                for mass,q in [(15.99943,-.8476),(1.007947,.4238),(1.007947,.4238)]:system.addParticle(mass);force.addParticle(q)
        for a,b in self.pairs:force.addException(int(a),int(b),0)
        force.addElectrode(set(self.groups[0]),100-increment,.05,.50625)
        force.addElectrode(set(self.groups[1]),200+increment,.1,.225)
        force.setUseChargeConstraint(True);force.setChargeConstraintTarget(0)
        force.setCutoffDistance(1);force.setPMEParameters(self.alpha,*map(int,self.grid))
        force.setCGErrorTolerance(tau)
        force.setConstantPotentialMethod(mm.ConstantPotentialForce.Matrix if method=='matrix' else mm.ConstantPotentialForce.CG)
        force.setUsePreconditioner(method=='pcg')
        system.addForce(force)
        integrator=mm.VerletIntegrator(.001)
        props={'Threads':os.environ.get('QEQ_CPU_THREADS','4')} if platform=='CPU' else {}
        context=mm.Context(system,integrator,mm.Platform.getPlatformByName(platform),props)
        context.setPositions(self.positions)
        return system,force,integrator,context

    def change(self,force,context,increment):
        force.setElectrodeParameters(0,set(self.groups[0]),100-increment,.05,.50625)
        force.setElectrodeParameters(1,set(self.groups[1]),200+increment,.1,.225)
        force.updateParametersInContext(context)

    def readback(self,q,increment):
        params=np.array([[100-increment,.05,.50625]]*len(self.groups[0])+[[200+increment,.1,.225]]*len(self.groups[1]),dtype=np.float64)
        gradient=np.empty(self.ne);forces=np.empty((self.n,3));energy=ct.c_double();error=ct.create_string_buffer(1000)
        code=bridge.fixed_readback(self.n,self.ne,self.positions.ctypes.data_as(dp),q.ctypes.data_as(dp),len(self.pairs),self.pairs.ctypes.data_as(ip),
             self.elec.ctypes.data_as(ip),params.ctypes.data_as(dp),self.box.ctypes.data_as(dp),self.field.ctypes.data_as(dp),self.alpha,
             self.grid.ctypes.data_as(ip),gradient.ctypes.data_as(dp),forces.ctypes.data_as(dp),ct.byref(energy),error)
        assert code==0,error.value
        mean=math.fsum(gradient)/self.ne
        rms=math.sqrt(math.fsum((v-mean)**2 for v in gradient)/self.ne)
        return gradient,forces,energy.value,rms

    def charges(self,force,context):
        q=np.array(force.getCharges(context).value_in_unit(unit.elementary_charge),dtype=np.float64)
        assert len(q)==self.n and context.getStepCount()==0
        return q
