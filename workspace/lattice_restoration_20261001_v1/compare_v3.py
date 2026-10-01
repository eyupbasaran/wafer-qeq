"""Preserve v2 failure; distinguish rerun timing metadata from numerical fields."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
old=json.loads((HERE/'restored/workspace/lattice_exact_filter_20261001_v1/QUALIFICATION.json').read_bytes())
new=json.loads((HERE/'REPLAY_QUALIFICATION.json').read_bytes())
differences=[]
def diff(a,b,path=()):
    assert type(a)==type(b),path
    if isinstance(a,dict):
        assert set(a)==set(b),path
        for k in a:diff(a[k],b[k],path+(k,))
    elif isinstance(a,list):
        assert len(a)==len(b),path
        for i,(x,y) in enumerate(zip(a,b)):diff(x,y,path+(i,))
    elif a!=b:differences.append(dict(path=list(path),old=a,new=b))
diff(old,new)
for d in differences:
    p=d['path']
    valid=p==['wall_seconds'] or (len(p)==5 and p[0] in ('fixtures','transition_probes') and isinstance(p[1],int) and p[2:4]==['result','interval_result'] and p[4] in ('filter_wall_ns','fallback_wall_ns'))
    assert valid and isinstance(d['old'],(int,float)) and isinstance(d['new'],(int,float)) and d['old']>=0 and d['new']>=0,d
assert differences
with (HERE/'QUALIFICATION_DIFF_CLASSIFICATION.json').open('x',encoding='utf8') as f:
    json.dump(dict(status='ONLY_REEXECUTED_DEVELOPMENT_TIMING_DIFFERS',differences=differences,numerical_differences=0,failed_comparison_preserved='compare-capture-v2',science_repeated=False),f,indent=2)
def clean_qualification(v):
    if isinstance(v,dict):return {k:clean_qualification(x) for k,x in v.items() if k not in ('wall_seconds','filter_wall_ns','fallback_wall_ns')}
    if isinstance(v,list):return [clean_qualification(x) for x in v]
    return v
p=HERE/'compare_v2.py';source=p.read_text()
anchor="a=rd(ROOT/'lattice_exact_filter_20261001_v1/QUALIFICATION.json');b=rd(HERE/'REPLAY_QUALIFICATION.json');assert clean(a)==clean(b)"
assert source.count(anchor)==1
source=source.replace(anchor,anchor.replace('assert clean(a)==clean(b)','assert clean_qualification(a)==clean_qualification(b)'))
assert source.count("HERE/'RESULT_V2.json'")==1
source=source.replace("HERE/'RESULT_V2.json'","HERE/'RESULT_V3.json'")
source=source.replace('all_nonwall_results_identical=True','all_numerical_and_nontiming_results_identical=True,qualification_timing_only_differences=len(differences),preserved_failed_comparison=1')
exec(compile(source,str(p),'exec'))
