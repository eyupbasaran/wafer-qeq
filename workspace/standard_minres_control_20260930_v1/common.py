import hashlib, importlib.util, json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=Path('D:/CodexResearch/wafer-qeq/fsai_dense_gather_20260930_v2/standard_minres_control_v1')
PRIOR=OUT.parent/'evidence-v1'
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
base=load('dense_common',ROOT/'fsai_dense_gather_20260930_v1/common.py')
need,sha,read,save,case_info,old_candidate,COMPONENTS=base.need,base.sha,base.read,base.save,base.case_info,base.old_candidate,base.COMPONENTS
ARMS=('dense-fixed-cubic','minres-kkt-cubic')
def verify():
    f=read(HERE/'FREEZE.json')
    for p,h in f['files'].items():need(sha(Path(p))==h,'Source identity '+p)
    return f
