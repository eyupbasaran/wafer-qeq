"""Salt substitution with explicit index mapping; no solver changes."""
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def pure_water_namespace():
    """Reuse the frozen full-force-field construction at its unreplicated size."""
    parent = Path('full_supercell_md.py').read_text()
    assert hashlib.sha256(parent.encode()).hexdigest() == 'b1f0165f7b098cf19de17f3609801ec1401d30aabea4bdd9746d3d1154330214'
    prefix = parent.split('for name,obj in ',1)[0]
    changes = {
        "Path('full_supercell_md_protocol_v1.json')":"Path('saline_protocol_v1.json')",
        'variant = sys.argv[1]':"variant = 'all-zero'",
        "ROOT/'cpu-zero-work-build-v1/build.json'":"ROOT/'cpu-production-md-build-v1/build.json'",
        "frame = Path('independent-frame-1000.npz')":"frame = ROOT/'independent-cell-frames-v1/independent-frame-1000.npz'",
        'integrator = mm.LangevinMiddleIntegrator(300,1,.001)':'''for cell in range(64):
    for index in list(range(100))+list(range(200,300)):
        system.setParticleMass(966*cell+index,195.08)
integrator = mm.LangevinMiddleIntegrator(300,1,.001)''',
        "spec['integrator']['seed']":"spec['md']['seeds'][0]",
    }
    for old,new in changes.items():
        assert prefix.count(old) == 1,(old,prefix.count(old))
        prefix = prefix.replace(old,new)
    counts = {'range(4)':4,'(16,1)':1,'Water(8)':1,'== 64':1,'%8':2,'range(64)':2}
    scaling = {'range(4)':'range(1)','(16,1)':'(1,1)','Water(8)':'Water(2)',
               '== 64':'== 4','%8':'%2','range(64)':'range(4)'}
    for old,new in scaling.items():
        assert prefix.count(old) == counts[old],(old,prefix.count(old))
        prefix = prefix.replace(old,new)
    prefix = prefix.split('start = time.monotonic()',1)[0]
    ns = {'__name__':'registered-saline-preparation-model'}
    exec(compile(prefix,'registered-saline-base-model','exec'),ns)
    assert ns['w'].n == 3864 and ns['system'].getNumParticles() == 3864
    return ns


def substitute_salt(ns):
    mm,np,unit = ns['mm'],ns['np'],ns['unit']
    old,pos,w = ns['system'],ns['positions'],ns['w']
    spec = ns['spec']
    path = Path('spce.xml')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == spec['parameter_file_sha256']
    xml = ET.fromstring(path.read_bytes())
    types = {e.attrib['name']:e.attrib for e in xml.find('AtomTypes')}
    ljpars = {e.attrib['type']:e.attrib for e in xml.find('NonbondedForce') if e.tag=='Atom'}
    pars = {}
    for name,charge in [('Na+',1.),('Cl-',-1.)]:
        key = 'spce_standard-'+name
        pars[name] = {'mass':float(types[key]['mass']),'charge':charge,
                      'sigma':float(ljpars[key]['sigma']),'epsilon':float(ljpars[key]['epsilon'])}
    oxygen = np.array([966*c+300+3*j for c in range(4) for j in range(222)],dtype=int)
    def distance(a,b):
        d = np.asarray(a)-np.asarray(b)
        d -= w.box*np.rint(d/w.box)
        return np.sqrt(np.sum(d*d,axis=-1))
    selected = []
    for a in np.random.default_rng(20261041).permutation(oxygen):
        if float(distance(pos[a],pos[w.elec]).min()) < .35:
            continue
        if selected and float(distance(pos[a],pos[selected]).min()) < .65:
            continue
        selected.append(int(a))
        if len(selected) == 32:
            break
    assert len(selected) == 32,'Registered ion placement has insufficient eligible sites'
    ion = {a:('Na+' if j%2==0 else 'Cl-') for j,a in enumerate(selected)}
    remove = {a+h for a in selected for h in (1,2)}
    keep = [i for i in range(len(pos)) if i not in remove]
    index = {old_i:new_i for new_i,old_i in enumerate(keep)}
    assert len(keep)==3800 and len(remove)==64
    system = mm.System()
    system.setDefaultPeriodicBoxVectors(*old.getDefaultPeriodicBoxVectors())
    for i in keep:
        system.addParticle(pars[ion[i]]['mass'] if i in ion else old.getParticleMass(i))
    for c in range(old.getNumConstraints()):
        a,b,d = old.getConstraintParameters(c)
        if a in index and b in index:
            system.addConstraint(index[a],index[b],d)
    assert system.getNumConstraints()==856*3
    assert old.getNumForces()==3
    cpf = None
    for original in old.getForces():
        if isinstance(original,mm.ConstantPotentialForce):
            f = mm.ConstantPotentialForce()
            for i in keep:
                f.addParticle(pars[ion[i]]['charge'] if i in ion else original.getParticleParameters(i))
            for j in range(original.getNumExceptions()):
                a,b,q = original.getExceptionParameters(j)
                if a in index and b in index:
                    f.addException(index[a],index[b],q)
            for j in range(original.getNumElectrodes()):
                group,potential,width,tf = original.getElectrodeParameters(j)
                f.addElectrode({index[a] for a in group},potential,width,tf)
            f.setCutoffDistance(original.getCutoffDistance())
            f.setEwaldErrorTolerance(original.getEwaldErrorTolerance())
            f.setPMEParameters(*original.getPMEParameters())
            f.setCGErrorTolerance(original.getCGErrorTolerance())
            f.setUsePreconditioner(original.getUsePreconditioner())
            f.setUseChargeConstraint(original.getUseChargeConstraint())
            f.setChargeConstraintTarget(original.getChargeConstraintTarget())
            f.setExternalField(original.getExternalField())
            f.setConstantPotentialMethod(original.getConstantPotentialMethod())
            f.setExceptionsUsePeriodicBoundaryConditions(original.getExceptionsUsePeriodicBoundaryConditions())
            cpf = f
        elif isinstance(original,mm.HarmonicBondForce):
            f = mm.HarmonicBondForce()
            f.setUsesPeriodicBoundaryConditions(original.usesPeriodicBoundaryConditions())
            for j in range(original.getNumBonds()):
                a,b,length,k = original.getBondParameters(j)
                assert a in index and b in index
                f.addBond(index[a],index[b],length,k)
        elif isinstance(original,mm.NonbondedForce):
            f = mm.NonbondedForce()
            f.setNonbondedMethod(original.getNonbondedMethod())
            f.setCutoffDistance(original.getCutoffDistance())
            f.setUseDispersionCorrection(original.getUseDispersionCorrection())
            f.setUseSwitchingFunction(original.getUseSwitchingFunction())
            f.setSwitchingDistance(original.getSwitchingDistance())
            f.setReactionFieldDielectric(original.getReactionFieldDielectric())
            for i in keep:
                if i in ion:
                    p = pars[ion[i]]
                    f.addParticle(0,p['sigma'],p['epsilon'])
                else:
                    f.addParticle(*original.getParticleParameters(i))
            for j in range(original.getNumExceptions()):
                a,b,q,sigma,epsilon = original.getExceptionParameters(j)
                if a in index and b in index:
                    f.addException(index[a],index[b],q,sigma,epsilon)
        else:
            raise AssertionError(type(original))
        f.setForceGroup(original.getForceGroup())
        system.addForce(f)
    assert cpf is not None and cpf.getNumParticles()==3800
    electrode = np.array([index[int(a)] for a in w.elec],dtype=np.int32)
    record = {'parameter_file_sha256':spec['parameter_file_sha256'],'ion_parameters':pars,
              'selection_seed':20261041,'selected_original_oxygen_indices':selected,
              'ion_assignments':[{ 'original_oxygen_index':a,'new_index':index[a],'species':ion[a]} for a in selected],
              'retained_original_indices':keep,'removed_hydrogens':sorted(remove),
              'counts':{'particles':3800,'electrodes':1200,'mobile_electrodes':800,'fixed_anchors':400,'water':856,'Na+':16,'Cl-':16}}
    return system,cpf,np.ascontiguousarray(pos[keep]),electrode,record
