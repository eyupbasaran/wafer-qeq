"""External CPU-gradient endpoint reader, outside continuous MD timing."""
import ctypes as ct
import hashlib
import math
from pathlib import Path

import numpy as np
from openmm import unit


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


class NativeEndpoint:
    def __init__(self,plugin_directory):
        self.cpu = (Path(plugin_directory)/'libOpenMMCPU.so').resolve()
        ct.CDLL(str(self.cpu),mode=ct.RTLD_GLOBAL)
        path = Path('/run/qeq-openmm-20261003-v2/plugin-neutral-observer-build-v1/plugin-neutral-observer.so')
        assert hashlib.sha256(path.read_bytes()).hexdigest() == '25f57af2df0cd676bc1cd36bfcacea340c223aca3c258cd3de3f03b8e83816ee'
        self.observer = ct.CDLL(str(path))
        paths = sorted(set(line.split()[-1] for line in Path('/proc/self/maps').read_text().splitlines() if 'libOpenMMCPU.so' in line))
        assert paths == [str(self.cpu)],paths
        self.paths = paths
        self.dp,self.ip = ct.POINTER(ct.c_double),ct.POINTER(ct.c_int)
        self.observer.official_cpu_gradient.argtypes = [ct.c_void_p,ct.c_int,ct.c_int,self.dp,self.dp,self.ip,ct.c_char_p,ct.c_char_p]
        self.observer.official_cpu_gradient.restype = ct.c_int

    @staticmethod
    def charges(context,force):
        return np.ascontiguousarray(force.getCharges(context).value_in_unit(unit.elementary_charge),dtype=np.float64)

    def read(self,context,force,electrode,initial_positions,filename):
        q = self.charges(context,force)
        native = np.empty(len(electrode),dtype=np.float64)
        indices = np.empty(len(electrode),dtype=np.int32)
        error,owner = ct.create_string_buffer(1024),ct.create_string_buffer(1024)
        rc = self.observer.official_cpu_gradient(ct.c_void_p(int(context.this)),len(q),len(electrode),
            q.ctypes.data_as(self.dp),native.ctypes.data_as(self.dp),indices.ctypes.data_as(self.ip),error,owner)
        assert rc==0,error.value
        assert Path(owner.value.decode()).resolve()==self.cpu
        assert self.charges(context,force).tobytes()==q.tobytes()
        assert np.array_equal(np.sort(indices),np.sort(electrode))
        state = context.getState(getPositions=True,getVelocities=True,getForces=True,getEnergy=True)
        p = np.ascontiguousarray(state.getPositions(asNumpy=True).value_in_unit(unit.nanometer),dtype=np.float64)
        v = np.ascontiguousarray(state.getVelocities(asNumpy=True).value_in_unit(unit.nanometer/unit.picosecond),dtype=np.float64)
        f = np.ascontiguousarray(state.getForces(asNumpy=True).value_in_unit(unit.kilojoule_per_mole/unit.nanometer),dtype=np.float64)
        potential = state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole)
        kinetic = state.getKineticEnergy().value_in_unit(unit.kilojoule_per_mole)
        for array in [p,v,f,q,native]:
            assert np.isfinite(array).all()
        assert math.isfinite(potential) and math.isfinite(kinetic)
        assert self.charges(context,force).tobytes()==q.tobytes()
        mean = math.fsum(native)/len(native)
        rms = math.sqrt(math.fsum((x-mean)**2 for x in native)/len(native))
        total,norm = math.fsum(q[electrode]),math.fsum(abs(x) for x in q[electrode])
        row = {'step':context.getStepCount(),'native_rms':rms,'native_pass':rms<=float(np.float32(1e-4)),
            'charge_sum_e':total,'scaled_neutrality':abs(total)/max(1.,norm),
            'positions_sha256':digest(p),'velocities_sha256':digest(v),'q_sha256':digest(q),
            'native_gradient_sha256':digest(native),'forces_sha256':digest(f),
            'potential_kj_mol':potential,'kinetic_kj_mol':kinetic,
            'max_electrode_displacement_nm':float(np.max(np.linalg.norm((p-initial_positions)[electrode],axis=1))),
            'charge_words_preserved':True,'derivative_symbol_owner':owner.value.decode()}
        np.savez_compressed(filename,electrode_q=q[indices],native_gradient=native,system_indices=indices)
        return row,p,v
