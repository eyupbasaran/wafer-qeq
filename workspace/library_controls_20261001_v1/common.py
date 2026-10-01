"""Fresh host-only strong-control diagnostic; frozen prior evidence is read-only."""
import hashlib, importlib.util, json, sys
from pathlib import Path
from datetime import datetime, timezone
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=HERE/'evidence-v1'
DEADLINE=datetime(2026,10,1,9,tzinfo=timezone.utc)
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
base=load('library_controls_base',ROOT/'fsai_dense_gather_20260930_v1/common.py')
need,sha,read,save,case_info,old_candidate=base.need,base.sha,base.read,base.save,base.case_info,base.old_candidate
COMPONENTS=tuple(base.COMPONENTS)+('solver_prepare',)
ARMS=('jacobi-pcg','fsai-pcg','minres-kkt','projected-cg','direct-cholesky')
REPEATS=5
def verify():
    f=read(HERE/'FREEZE.json')
    for path,pin in f['files'].items():need(sha(ROOT/path)==pin,'Pinned source/input '+path)
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Closure margin')
    return f
