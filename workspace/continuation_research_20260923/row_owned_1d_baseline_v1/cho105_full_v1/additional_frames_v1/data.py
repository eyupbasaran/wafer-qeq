"""Exact complete CHO105 frames1,7,15; no reference/charge reads or solves."""
import ast,hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'fixture_tools/data.py'
PARENT_SHA='3b658c16d2d29345c22a5a30c3ce2aa781915cb84efbb1bae1815318158fbcf7'
FRAMES=(1,7,15)
def need(v,label):
    if not bool(v):raise ValueError(label)
def identity(path):
    p=Path(path);need(p.is_file() and not p.is_symlink(),'Regular preserved file');b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(path,sha,name):
    need(identity(path)['sha256']==sha,'Pinned source '+str(path));s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def loader():
    parent=load(PARENT,PARENT_SHA,'complete_cho_input_parent');raw=PARENT.read_text()
    node=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='load_frame');s=ast.get_source_segment(raw,node)
    pairs=[('def load_frame():','def load_frame(frame):'),("z['frame_index'][0] == z['source_timestep'][0] == 0 and z['total_charge'][0] == 0.0","z['frame_index'][frame] == z['source_timestep'][frame] == frame and z['total_charge'][frame] == 0.0"),
        ("z['hessian'][0]","z['hessian'][frame]"),("z['electronegativity'][0]","z['electronegativity'][frame]"),("z['source_chi'][0]","z['source_chi'][frame]"),
        ("z['edge_offsets'][:2]","z['edge_offsets'][frame:frame+2]"),("z['source_eta'][0]","z['source_eta'][frame]"),
        ("need(h32.nnz == 4239 and int(grouped.max()) == CAPACITY and int(lengths.max()) == 66, 'Fixed complete-frame CSR census')","need(h32.nnz>0 and grouped.shape==(35,) and int(grouped.max())<=315 and int(lengths.max())<=105, 'Complete frame-specific CSR census')"),
        ("frame=0,atom_count=N,frame_source=m['source']['input']['frames'][0]","frame=frame,atom_count=N,frame_source=m['source']['input']['frames'][frame]"),
        ('capacity=CAPACITY','capacity=int(grouped.max())')]
    for a,b in pairs:
        need(s.count(a)==(2 if a=='capacity=CAPACITY' else 1),'Exact frame-selector anchor '+a);s=s.replace(a,b)
    scope=dict(parent.__dict__);exec(compile(s,str(PARENT)+':complete-frame-selector','exec'),scope);return scope['load_frame'],s,parent
def frame(index):
    need(type(index) is int and index in FRAMES,'Fixed frames1,7,15 only');fn,_,_=loader();return fn(index)
