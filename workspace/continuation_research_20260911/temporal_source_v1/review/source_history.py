"""Temporal QEq history/atom-prefix checks, without reading sparse edges.

This stage is not matrix/source-residual qualification. No solve or source run.
"""
from dataclasses import dataclass
import math
from pathlib import Path
import re
import numpy as np
from source_state import need, parse_states, FIELDS, THERMO, LOOP, warning_check

COMMIT='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf'
STEPS=tuple(range(997,1017))
OBSERVATIONS=(0,)+STEPS
ATOM_HEADER='atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge'
HISTORY_HEADER='atoms tag '+' '.join(f'{p}{j}' for p in ('s_pre','t_pre','s_post','t_post') for j in range(4))
FIXED_META={'lammps_commit':COMMIT,'qeq_length_unit':'angstrom',
 'qeq_energy_unit':'electron_volt','qeq_charge_unit':'elementary_charge',
 'cell_representation':'lammps_restricted_triclinic','external_field':'0',
 'dual_enabled':'0','matrix_free':'0','triclinic_general':'0'}
VARIABLE_META={'timestep','fix_id','box_origin','cell_a','cell_b','cell_c','periodic','triclinic',
 'cutoff_lower','cutoff_upper','solver_tolerance','max_iterations','history_depth','matvecs_s','matvecs_t',
 'n_atoms','n_offdiag_entries'}


class Reader:
    def __init__(self,stream):self.stream=stream;self.line=0
    def take(self,expected=None):
        self.line+=1;line=self.stream.readline()
        need(line!='','truncated history/system atom prefix')
        line=line.rstrip('\r\n');need(bool(line.strip()),'blank record')
        if expected is not None:need(line==expected,'exact header: '+expected)
        return line
    def end(self):need(self.stream.read(1)=='','unexpected trailing history content')


def integer(text,minimum=0):
    need(isinstance(text,str) and re.fullmatch(r'[0-9]+',text) is not None,'unsigned integer token')
    value=int(text);need(minimum<=value<=2**63-1,'integer range');return value


def numbers(tokens,count):
    need(len(tokens)==count,'numeric record width')
    a=np.array([float(v) for v in tokens],dtype=np.float64)
    need(np.isfinite(a).all(),'finite numeric fields');return a


def same(a,b,label):
    a,b=np.asarray(a),np.asarray(b)
    need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),label+' exact bits')


@dataclass
class AtomPrefix:
    metadata:dict
    ids:np.ndarray
    types:np.ndarray
    values:np.ndarray
    cell:np.ndarray
    origin:np.ndarray


@dataclass
class History:
    timestep:int
    fix_id:str
    ids:np.ndarray
    s_pre:np.ndarray
    t_pre:np.ndarray
    s_post:np.ndarray
    t_post:np.ndarray


def parse_atom_prefix(stream):
    r=Reader(stream);r.take('WAFERQEQ_QEQ_SYSTEM 1');meta={}
    while True:
        line=r.take()
        if line==ATOM_HEADER:break
        fields=line.split(maxsplit=1)
        need(len(fields)==2 and fields[0] not in meta,'unique metadata key')
        meta[fields[0]]=fields[1]
    need(set(meta)==set(FIXED_META)|VARIABLE_META,'complete exact atom-prefix metadata')
    for key,value in FIXED_META.items():need(meta[key]==value,'fixed metadata '+key)
    n=integer(meta['n_atoms'],1);need(n<=100000,'atom count bound')
    integer(meta['n_offdiag_entries']);integer(meta['timestep'])
    ids=np.empty(n,dtype=np.int64);types=np.empty(n,dtype=np.int64);v=np.empty((n,13),dtype=np.float64)
    previous=0
    for i in range(n):
        row=r.take().split();need(len(row)==15,'system atom width')
        tag=integer(row[0],1);need(tag>previous,'sorted unique system atom IDs');previous=tag
        ids[i]=tag;types[i]=integer(row[1],1);v[i]=numbers(row[2:],13)
    r.take('offdiag tag_i tag_j dx dy dz value')
    # Intentionally do not assert EOF or parse the off-diagonal section here.
    cell=np.stack([numbers(meta[k].split(),3) for k in ('cell_a','cell_b','cell_c')])
    origin=numbers(meta['box_origin'].split(),3)
    return AtomPrefix(meta,ids,types,v,cell,origin)


def parse_history(stream):
    r=Reader(stream);r.take('WAFERQEQ_QEQ_HISTORY 1')
    r.take('lammps_commit '+COMMIT)
    row=r.take().split();need(len(row)==2 and row[0]=='timestep','history timestep key');step=integer(row[1])
    row=r.take().split();need(len(row)==2 and row[0]=='fix_id','history fix key');fix=row[1]
    r.take('capture_window 997 1016');r.take('history_depth 4')
    row=r.take().split();need(len(row)==2 and row[0]=='n_atoms','history atom key');n=integer(row[1],1)
    need(n<=100000,'history atom bound');r.take(HISTORY_HEADER)
    ids=np.empty(n,dtype=np.int64);v=np.empty((n,16),dtype=np.float64);previous=0
    for i in range(n):
        row=r.take().split();need(len(row)==17,'history record width')
        tag=integer(row[0],1);need(tag>previous,'sorted unique history IDs');previous=tag
        ids[i]=tag;v[i]=numbers(row[1:],16)
    r.take('end');r.end()
    return History(step,fix,ids,v[:,:4],v[:,4:8],v[:,8:12],v[:,12:16])


def validate_frame(prefix,history,state,previous_history=None):
    p,h=prefix,history;n=len(p.ids);m=p.metadata;v=p.values
    step=integer(m['timestep']);need(step==h.timestep==state.timestep and step in STEPS,'frame timestep alignment')
    need(m['fix_id']==h.fix_id=='1','same source fix')
    same(p.ids,h.ids,'history/system ID alignment')
    need(list(state.atoms)==p.ids.tolist(),'dump/system ID alignment')
    need(np.array_equal(p.types,np.array([x[0] for x in state.atoms.values()],dtype=np.int64)),'dump/system types')
    need(m['history_depth']=='4' and m['max_iterations']=='400' and float(m['solver_tolerance'])==1e-6,'source history/solver settings')
    need(m['periodic']=='1 1 1' and m['triclinic']=='0' and float(m['cutoff_lower'])==0. and float(m['cutoff_upper'])==10.,'source geometry/cutoffs')
    lengths=np.array([hi-lo for lo,hi in state.bounds]);origin=np.array([lo for lo,hi in state.bounds])
    need(np.max(np.abs(p.cell-np.diag(lengths)))<=2e-12 and np.max(np.abs(p.origin-origin))<=2e-12,'cell/dump alignment')
    state_values=np.array(list(state.atoms.values()),dtype=np.float64)
    delta=v[:,3:6]-state_values[:,1:4];delta-=np.rint(delta/lengths)*lengths
    geometry_error=float(np.max(np.abs(delta)))
    need(geometry_error<=2e-12,'system/dump positions modulo cell')
    same(v[:,12],state_values[:,4],'system/dump charge')
    need(np.array_equal(v[:,6],-v[:,0]) and np.all(v[:,7]==-1.),'raw source RHS signs')
    need(np.all(v[:,1:3]>0),'positive source hardness/shielding')
    # Fixed source expressions. A prospective roundoff envelope avoids assuming
    # a compiler contraction rule; exact equality is reported separately.
    s=4*(h.s_pre[:,0]+h.s_pre[:,2])-(6*h.s_pre[:,1]+h.s_pre[:,3])
    t=h.t_pre[:,2]+3*(h.t_pre[:,0]-h.t_pre[:,1])
    scales=(4*(np.abs(h.s_pre[:,0])+np.abs(h.s_pre[:,2]))+6*np.abs(h.s_pre[:,1])+np.abs(h.s_pre[:,3]),
            np.abs(h.t_pre[:,2])+3*(np.abs(h.t_pre[:,0])+np.abs(h.t_pre[:,1])))
    metrics={}
    for name,expected,actual,scale in (('s',s,v[:,8],scales[0]),('t',t,v[:,9],scales[1])):
        error=np.abs(expected-actual);bound=32*np.finfo(np.float64).eps*np.maximum(scale,np.finfo(np.float64).tiny)
        need(np.all(error<=bound),'predictor '+name+' from genuine prehistory')
        metrics[name]=dict(max_absolute_error=float(error.max()),maximum_roundoff_envelope=float(bound.max()),
                           exact_bit_matches=int(np.count_nonzero(expected.view(np.uint64)==actual.copy().view(np.uint64))),atoms=n)
    same(h.s_post[:,0],v[:,10],'source final s history insertion')
    same(h.t_post[:,0],v[:,11],'source final t history insertion')
    same(h.s_post[:,1:],h.s_pre[:,:3],'source s history shift')
    same(h.t_post[:,1:],h.t_pre[:,:3],'source t history shift')
    if previous_history is not None:
        need(previous_history.timestep+1==step,'consecutive history timestep')
        same(previous_history.ids,h.ids,'consecutive history IDs')
        same(previous_history.s_post,h.s_pre,'consecutive s history')
        same(previous_history.t_post,h.t_pre,'consecutive t history')
    counts={k:integer(m['matvecs_'+k],1) for k in ('s','t')}
    need(all(value<400 for value in counts.values()),'source convergence count below cap')
    tsum=math.fsum(v[:,11]);need(abs(tsum)>np.finfo(float).eps*max(1.,math.fsum(abs(x) for x in v[:,11])),'nondegenerate raw t charge denominator')
    u=math.fsum(v[:,10])/tsum;q=v[:,10]-u*v[:,11]
    error=float(np.max(np.abs(q-v[:,12])));limit=5e-12*max(1.,float(np.max(np.abs(v[:,12]))))
    need(error<=limit,'source charge reconstruction with independent fsum')
    charge_sum=abs(math.fsum(v[:,12]));need(charge_sum<=1e-10,'source absolute neutral charge')
    return dict(timestep=step,atoms=n,predictors=metrics,consecutive_link_checked=previous_history is not None,
                source_matvec_counts_including_initial_residual=counts,source_u_independent_fsum=u,
                q_algebra_max_absolute_error=error,q_algebra_limit=limit,charge_sum_abs=charge_sum,
                periodic_geometry_max_absolute_error=geometry_error,
                offdiagonal_inventory_checked=False,source_true_residual_checked=False)


def compare_observables(stock_text,export_text,old_text,n=3000):
    stock=parse_states(stock_text,n,OBSERVATIONS);exported=parse_states(export_text,n,OBSERVATIONS)
    old=parse_states(old_text,n,(0,1000))
    need(stock_text==export_text,'matched stock/exporter dump text identity')
    need(stock==exported,'matched stock/exporter parsed identity')
    by_step={state.timestep:state for state in stock}
    for earlier in old:need(by_step[earlier.timestep]==earlier,'old0/1000 exact observable agreement')
    initial=by_step[0]
    for state in stock:
        need(state.bounds==initial.bounds,'unchanged observable cell')
        need(list(state.atoms)==list(initial.atoms),'unchanged observable atom IDs')
        need(all(row[0]==initial.atoms[tag][0] for tag,row in state.atoms.items()),'unchanged observable atom types')
    return by_step,dict(status='PASS_MATCHED_OBSERVABLE_WINDOW',frames=len(stock),atoms_per_frame=n,
       fields=list(FIELDS),old_checkpoint_steps=[0,1000],unobserved_prefix_identity_claim=False,
       thermostat_state_identity_claim=False,equilibrium_claim=False)


def parse_temporal_thermo(text,n=3000):
    warnings=warning_check(text);lines=text.splitlines()
    heads=[i for i,line in enumerate(lines) if tuple(line.split())==THERMO]
    need(len(heads)==1,'one continuous-run thermo block')
    p=heads[0]+1;rows=[]
    for expected in (*range(0,1001,100),1016):
        need(p<len(lines),'truncated thermo block');fields=lines[p].split();p+=1
        need(len(fields)==len(THERMO),'temporal thermo width')
        step,atoms=integer(fields[0]),integer(fields[1],1)
        need(step==expected and atoms==n,'fixed temporal thermo sequence')
        values=numbers(fields[2:],len(THERMO)-2)
        row=dict(zip(THERMO,(step,atoms,*map(float,values))))
        need(row['Temp']>0 and row['KinEng']>0 and row['Density']>0 and row['Volume']>0,'positive thermo quantities')
        rows.append(row)
    while p<len(lines) and not lines[p].strip():p+=1
    need(p<len(lines) and LOOP.fullmatch(lines[p].strip()) is not None,'thermo block continuous completion')
    loops=[m for line in lines if (m:=LOOP.fullmatch(line.strip())) is not None]
    need(len(loops)==1 and tuple(int(loops[0][i]) for i in (2,3,4))==(1,1016,n),'one serial1016-step run')
    elapsed=float(loops[0][1]);need(math.isfinite(elapsed) and elapsed>=0,'finite loop elapsed')
    return dict(rows=rows,warnings=warnings,elapsed=elapsed)


def compare_thermo(stock_log,stock_stdout,stock_stderr,export_log,export_stdout,export_stderr,n=3000):
    need(not stock_stderr.strip() and not export_stderr.strip(),'unexpected source stderr')
    a=parse_temporal_thermo(stock_log,n);b=parse_temporal_thermo(stock_stdout,n)
    c=parse_temporal_thermo(export_log,n);d=parse_temporal_thermo(export_stdout,n)
    need(a==b and c==d,'each source log/stdout agrees')
    need(a['rows']==c['rows'],'matched stock/exporter thermodynamic observations')
    need(a['warnings']==c['warnings'],'matched accepted warning messages')
    return dict(thermo_records=len(a['rows']),completed_steps=1016,rows=a['rows'],allowed_warnings=a['warnings'],
                stock_loop_seconds=a['elapsed'],exporter_loop_seconds=c['elapsed'],
                energy_conservation_gate=False,equilibrium_claim=False)
