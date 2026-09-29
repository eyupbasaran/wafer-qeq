"""Independent R1_1000 stock-MD state checks; no source process or solver."""
from dataclasses import dataclass
import math
import re

THERMO=('Step','Atoms','Temp','PotEng','KinEng','TotEng','Press','Density','Volume')
FIELDS=('id','type','x','y','z','q','vx','vy','vz')
X_WARNING=re.compile(r'^WARNING: Changed valency_val to valency_boc for X(?: \([^\r\n]*:\d+\))?$')
LOOP=re.compile(r'^Loop time of (\S+) on (\d+) procs for (\d+) steps with (\d+) atoms\s*$')


def need(value,why):
    if not bool(value):raise ValueError(why)


def integer(s,why,positive=False):
    need(re.fullmatch(r'[+-]?\d+',s) is not None,why+' integer')
    v=int(s);need(not positive or v>0,why+' positive');return v


def finite(s,why):
    v=float(s);need(math.isfinite(v),why+' finite');return v


@dataclass
class State:
    timestep:int
    bounds:tuple
    atoms:dict  # tag -> (type, x,y,z,q,vx,vy,vz)


def parse_states(text,n=3000,steps=(0,1000)):
    lines=text.splitlines();p=0;states=[]
    def take(expected=None):
        nonlocal p
        need(p<len(lines),'truncated state dump');line=lines[p];p+=1
        if expected is not None:need(line==expected,'state header '+expected)
        return line
    for expected_step in steps:
        take('ITEM: TIMESTEP');step=integer(take(),'timestep');need(step==expected_step,'fixed state timestep')
        take('ITEM: NUMBER OF ATOMS');need(integer(take(),'atoms',True)==n,'state atom count')
        take('ITEM: BOX BOUNDS pp pp pp');bounds=[]
        for axis in range(3):
            cells=take().split();need(len(cells)==2,'orthorhombic bounds')
            pair=tuple(finite(v,'bound') for v in cells);need(pair[1]>pair[0],'positive cell');bounds.append(pair)
        take('ITEM: ATOMS '+' '.join(FIELDS));atoms={};last=0
        for _ in range(n):
            row=take().split();need(len(row)==9,'state row columns')
            tag=integer(row[0],'tag',True);typ=integer(row[1],'type',True)
            need(tag>last,'state sorted unique tags');last=tag
            atoms[tag]=(typ,*(finite(v,'state') for v in row[2:]))
        states.append(State(step,tuple(bounds),atoms))
    need(p==len(lines),'unexpected extra state frame/content')
    return states


def parse_data(text,n=3000):
    lines=text.splitlines();counts=[];bounds={};header=None
    for p,line in enumerate(lines):
        row=line.split('#',1)[0].split()
        if len(row)==2 and row[1]=='atoms':counts.append(integer(row[0],'data atoms',True))
        if len(row)==4 and tuple(row[2:]) in [('xlo','xhi'),('ylo','yhi'),('zlo','zhi')]:
            key=row[2][0];need(key not in bounds,'duplicate data bound')
            bounds[key]=(finite(row[0],'data bound'),finite(row[1],'data bound'))
        if row==['Atoms']:
            need(header is None,'duplicate Atoms section');header=p
    need(counts==[n] and set(bounds)==set('xyz') and header is not None,'data header identity')
    atoms={}
    for line in lines[header+1:]:
        row=line.split('#',1)[0].split()
        if not row:continue
        if len(atoms)==n:break
        need(len(row) in (6,9),'charge-style data atom columns')
        tag=integer(row[0],'data tag',True);typ=integer(row[1],'data type',True)
        need(tag not in atoms,'duplicate data tag')
        finite(row[2],'input charge')
        xyz=tuple(finite(v,'data position') for v in row[3:6])
        for flag in row[6:]:integer(flag,'periodic image flag')
        atoms[tag]=(typ,*xyz)
    need(len(atoms)==n,'complete data atoms')
    return tuple(bounds[k] for k in 'xyz'),atoms


def warning_check(text):
    allowed=[]
    for line in text.splitlines():
        stripped=line.strip()
        if 'WARNING:' in stripped:
            need(X_WARNING.fullmatch(stripped) is not None,'unexpected warning: '+stripped);allowed.append(stripped)
        need(not re.search(r'\bERROR(?: on proc \d+)?:',stripped),'source error: '+stripped)
    return allowed


def parse_thermo(text,n=3000):
    warnings=warning_check(text);lines=text.splitlines()
    heads=[i for i,line in enumerate(lines) if tuple(line.split())==THERMO]
    need(len(heads)==1,'exactly one thermodynamic block')
    rows=[];p=heads[0]+1
    for expected in range(0,1001,100):
        need(p<len(lines),'truncated thermo');fields=lines[p].split();p+=1
        need(len(fields)==len(THERMO),'thermo field count')
        step=integer(fields[0],'thermo step');atoms=integer(fields[1],'thermo atoms',True)
        need(step==expected and atoms==n,'expected thermo steps/atoms')
        row=dict(zip(THERMO,(step,atoms,*(finite(v,'thermo') for v in fields[2:]))))
        need(row['Temp']>0 and row['KinEng']>0,'positive temperature and kinetic energy')
        need(row['Density']>0 and row['Volume']>0,'positive density and volume')
        rows.append(row)
    while p<len(lines) and not lines[p].strip():p+=1
    need(p<len(lines) and LOOP.fullmatch(lines[p].strip()) is not None,'thermo block ends at completed Loop line')
    loops=[m for line in lines if (m:=LOOP.fullmatch(line.strip())) is not None]
    need(len(loops)==1,'exactly one completed LAMMPS run')
    elapsed=finite(loops[0][1],'LAMMPS loop elapsed')
    need(elapsed>=0 and tuple(int(loops[0][i]) for i in (2,3,4))==(1,1000,n),'serial1000-step completion')
    return rows,warnings,elapsed


def evaluate_texts(data_text,dump_text,log_text,stdout_text,stderr_text,n=3000,composition=None):
    composition={1:1000,2:2000} if composition is None else composition
    need(not stderr_text.strip(),'unexpected stderr requires review')
    bounds,initial=parse_data(data_text,n);states=parse_states(dump_text,n)
    thermo,warnings,loop_elapsed=parse_thermo(log_text,n)
    screen_thermo,screen_warnings,screen_elapsed=parse_thermo(stdout_text,n)
    need(thermo==screen_thermo and loop_elapsed==screen_elapsed,'stdout/log thermo agreement')
    need(warnings==screen_warnings,'stdout/log warning agreement')
    observed={typ:sum(row[0]==typ for row in initial.values()) for typ in set(row[0] for row in initial.values())}
    need(observed==composition,'fixed water type composition')
    lengths=tuple(hi-lo for lo,hi in bounds)
    need(all(v>20 for v in lengths),'fixed unique-image water box')
    if n==3000:
        need(all(abs(v-31.0430456)<=2e-12 for v in lengths),'pinned water box size')
    max_position_error=0.
    for state in states:
        need(state.bounds==bounds,'unchanged input and snapshot box')
        need(set(state.atoms)==set(initial),'unchanged atom identities')
        for tag,row in state.atoms.items():need(row[0]==initial[tag][0],'unchanged atom types')
    for tag,row in states[0].atoms.items():
        for axis,L in enumerate(lengths):
            delta=row[axis+1]-initial[tag][axis+1];delta-=round(delta/L)*L
            max_position_error=max(max_position_error,abs(delta))
    need(max_position_error<=2e-12,'initial geometry agrees modulo periodic cell')
    volume=math.prod(lengths)
    need(all(abs(row['Volume']-volume)<=2e-12*max(1.,volume) for row in thermo),'thermo volume agrees with fixed box')
    trends={key:dict(first=thermo[0][key],last=thermo[-1][key],minimum=min(r[key] for r in thermo),
                    maximum=max(r[key] for r in thermo),delta=thermo[-1][key]-thermo[0][key]) for key in THERMO[2:]}
    state_metrics=[]
    for state in states:
        q=[r[4] for r in state.atoms.values()]
        state_metrics.append(dict(timestep=state.timestep,atom_count=len(state.atoms),charge_sum=math.fsum(q),
                                  charge_min=min(q),charge_max=max(q),maximum_absolute_velocity=max(abs(v) for r in state.atoms.values() for v in r[5:8])))
    return dict(status='PASS_STOCK_MD_STATE_CONTENT',frames=2,thermo_records=11,completed_steps=1000,composition=observed,
        bounds=bounds,initial_periodic_position_max_abs=max_position_error,allowed_warnings=warnings,
        thermo=thermo,trends=trends,state_metrics=state_metrics,lammps_loop_elapsed_seconds=loop_elapsed,
        energy_sum_identity_max_abs=max(abs(r['TotEng']-r['PotEng']-r['KinEng']) for r in thermo),
        equilibrium_claim=False,energy_conservation_gate=False,source_QEq_operator_qualification=False)


def compare_initial_state(current_dump,pilot_dump,n=3000):
    current=parse_states(current_dump,n=n,steps=(0,1000))[0]
    pilot=parse_states(pilot_dump,n=n,steps=(0,100))[0]
    need(current.timestep==pilot.timestep==0,'initial step identity')
    need(current.bounds==pilot.bounds,'exact pilot initial cell')
    need(current.atoms==pilot.atoms,'exact pilot initial atom state')
    return dict(status='PASS_EXACT_INITIAL_STATE',compared_atoms=n,
                fields=list(FIELDS),comparison='exact parsed numerical values; all fields and cell',
                periodic_aliases_accepted=False)


