"""Prescribe source bytes and common recipes before any new chemistry run."""
import hashlib,json,math,re,collections
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    with p.open('x') as f:json.dump(v,f,indent=2)
receipt=json.loads((HERE/'SOURCE_RECEIPT.json').read_bytes());protocol=json.loads((HERE/'PROTOCOL.json').read_bytes())
need_seconds=protocol['limits']['all_case_and_closure_admission_seconds']
deadline=datetime(2026,10,1,9,tzinfo=timezone.utc);assert (deadline-datetime.now(timezone.utc)).total_seconds()>need_seconds
prescribed=[('AuO',960,['O','Au'],'ffield.reax.AuO'),('FeOH3',105,['H','O','Fe'],'ffield.reax.Fe_O_C_H'),('ZnOH2',105,['H','O','Zn'],'ffield.reax.ZnOH')]
records=[]
for case,n,elements,ff in prescribed:
    root=HERE/'original-source'/case
    for p in root.iterdir():assert sha(p)==receipt['files'][case+'/'+p.name]['sha256']
    text=(root/('data.'+case)).read_text();assert re.search(r'^\s*'+str(n)+r' atoms\s*$',text,re.M)
    assert re.search(r'^\s*'+str(len(elements))+r' atom types\s*$',text,re.M)
    atoms=[s.split('#')[0].split() for s in text.split('\nAtoms\n',1)[1].splitlines() if s.split('#')[0].strip()]
    assert len(atoms)==n and all(len(x)==6 for x in atoms)
    assert sorted(int(x[0]) for x in atoms)==list(range(1,n+1))
    assert all(1<=int(x[1])<=len(elements) and all(math.isfinite(float(v)) for v in x[2:]) for x in atoms)
    assert all(float(x[2])==0 for x in atoms),'Prescribed neutral initial data'
    lengths=[]
    for axis in 'xyz':
        m=re.search(r'^\s*(\S+)\s+(\S+)\s+'+axis+r'lo\s+'+axis+r'hi\s*$',text,re.M);assert m
        lengths.append(float(m[2])-float(m[1]))
    assert min(lengths)>20
    params=[s.split() for s in (root/'param.qeq').read_text().splitlines() if s.strip()]
    assert len(params)==len(elements) and sorted(int(x[0]) for x in params)==list(range(1,len(elements)+1))
    assert all(len(x)==4 and all(math.isfinite(float(v)) for v in x[1:]) and float(x[2])>0 and float(x[3])>0 for x in params)
    counts=dict(collections.Counter(elements[int(x[1])-1] for x in atoms))
    recipe=f'''# Prescribed new chemistry source qualification; not a performance run.
units real
atom_style charge
boundary p p p
read_data ${{source_dir}}/data.{case}
pair_style reaxff ${{source_dir}}/lmp_control
pair_coeff * * ${{source_dir}}/{ff} {' '.join(elements)}
neighbor 2 bin
neigh_modify every 1 delay 0 check yes
velocity all create 500.0 20261002 mom yes rot yes dist gaussian
fix integrator all nve
fix thermostat all temp/berendsen 500.0 500.0 100.0
fix qeq_pre all qeq/reaxff 1 0.0 10.0 1e-12 ${{source_dir}}/param.qeq maxiter 1000
timestep 0.25
thermo 25
thermo_style custom step atoms temp pe etotal press f_qeq_pre
run 100
unfix qeq_pre
reset_timestep 0
fix qeq all QEQ_STYLE 1 0.0 10.0 1e-12 ${{source_dir}}/param.qeq maxiter 1000
thermo 1
thermo_style custom step atoms temp pe etotal press f_qeq
dump capture all custom 1 state.dump id type x y z q
dump_modify capture sort id format line "%d %d %.17g %.17g %.17g %.17g"
run 15
'''
    out=HERE/'prepared'/case;out.mkdir(parents=True)
    for arm,style in [('stock','qeq/reaxff'),('exporter','qeq/reaxff/export')]:
        with (out/(arm+'.in')).open('x',newline='\n') as f:f.write(recipe.replace('QEQ_STYLE',style))
    records.append(dict(case=case,n=n,element_counts=counts,type_to_element=elements,box_lengths=lengths,neutral_initial=True,
        forcefield=ff,recipes={arm:sha(out/(arm+'.in')) for arm in ('stock','exporter')}))
freeze={p.relative_to(HERE).as_posix():sha(p) for p in [*HERE.glob('*.py'),HERE/'PROTOCOL.json',HERE/'SOURCE_RECEIPT.json',HERE/'QUALIFICATION.json',*sorted((HERE/'original-source').rglob('*')),*sorted((HERE/'prepared').rglob('*'))] if p.is_file()}
dependencies={n:sha(HERE.parent/'waferqeq-lammps-export/tools'/n) for n in ['validate_export.py','validate_trajectory.py']}
save(HERE/'PREPARATION.json',dict(status='PASS_SOURCE_METADATA_AND_PRESCRIBED_RECIPES_ONLY',cases=records,files=freeze,validator_dependencies=dependencies,utc=datetime.now(timezone.utc).isoformat(),source_runs=0))
print('PREPARED',[(r['case'],r['element_counts']) for r in records])
