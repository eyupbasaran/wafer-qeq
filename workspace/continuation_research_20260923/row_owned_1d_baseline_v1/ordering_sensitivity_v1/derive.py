"""Narrow six-case coordinate-order derivative; no arithmetic-policy change."""
import hashlib
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'arithmetic_generality_design_v1'
PINS={'run_case.py':'3df4381b7f1392d1d08afdedba5ea4d6bf1097c7815b210f170dd26daa805f56',
    'adapter.py':'430f6a61aa925ca9d8aa63680e2af3e353c8df3d20610a00fe6c361e64a9f48f',
    'run_batch.py':'b15e6ec5d1af21d62ecb8fb8c79bcabd8ac1207882043761fbd7f686e9286d6a'}


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def once(text,old,new,count=1):
    need(text.count(old)==count,'Exact ordering adapter anchor '+old[:80])
    return text.replace(old,new)


def source(name):
    raw=(PARENT/name).read_bytes();need(hashlib.sha256(raw).hexdigest()==PINS[name],'Pinned unchanged parent '+name)
    if name=='adapter.py':return raw
    text=raw.decode()
    if name=='run_case.py':
        for old,new,count in [
            ('One frozen cold full-row P2 arithmetic-cohort CPU case','One frozen cold full-row P2 reordered-same-problem CPU case',1),
            ("plan['frames'][str(case['frame'])]","plan['orderings'][case['ordering_label']]",2),
            ('All twelve prospective arithmetic cases','All six prospective ordering cases',1),
            ("plan['schema']=='temporal-fullrow-P2-arithmetic-online1e6-v1' and plan['frames_order']==[998,1004,1010,1016]",
             "plan['schema']=='frame998-ordering-sensitivity-P2-v1' and plan['ordering_order']==['identity','seed1'] and plan['frame']==998",1),
            ("plan['scientific_attempts_total']==12","plan['scientific_attempts_total']==6",1),
            ('FAIL_P2_ARITHMETIC_COHORT_CASE','FAIL_ORDERING_SENSITIVITY_CASE',2),
            ("case=case,frame=case['frame'],inputs=inputs,zero_start=True,",
             "case=case,frame=case['frame'],ordering_label=case['ordering_label'],inputs=inputs,zero_start=True,",1),
        ]:text=once(text,old,new,count)
    elif name=='run_batch.py':
        for old,new,count in [('twelve-case','six-case',2),('TWELVE','SIX',2),('1440','720',3),
            ('1320','600',1),('max_scientific_attempts=12','max_scientific_attempts=6',1),
            ("len(result['cases'])==12","len(result['cases'])==6",1)]:text=once(text,old,new,count)
    else:raise ValueError('Closed derived source set')
    compile(text,str(HERE/name),'exec');return text.encode()


def generate():
    values={name:source(name) for name in PINS}
    need(not any((HERE/name).exists() for name in values),'Fresh mechanical source derivation only')
    for name,raw in values.items():
        with (HERE/name).open('xb') as stream:stream.write(raw)
    print('PASS_SOURCE_ONLY_ORDERING_RUNNER; scientific cases=0')


if __name__=='__main__':generate()
