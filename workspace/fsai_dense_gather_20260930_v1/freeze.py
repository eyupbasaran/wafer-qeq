"""Create, never overwrite, qualification and campaign source/input custody."""
import argparse
from datetime import datetime,timezone
from common import HERE,ROOT,WATER,CHO,need,read,save,sha,case_info

def main(mode):
    files={}
    for base in (WATER,CHO):
        old=read(base/'FREEZE.json')
        for rel,pin in old['files'].items():
            need(sha(ROOT/rel)==pin,'Preserved identity '+rel);files[rel]=pin
        files[(base/'FREEZE.json').relative_to(ROOT).as_posix()]=sha(base/'FREEZE.json')
    for case in ('water','cho'):
        info=case_info(case)
        for step in info['steps']:
            p=info['base']/'evidence-v1/r0/fresh-cubic'/f'frame-{step}/factor.npz'
            files[p.relative_to(ROOT).as_posix()]=sha(p)
    for p in sorted(HERE.iterdir()):
        if p.is_file() and (p.suffix=='.py' or p.name=='PROTOCOL.md'):
            files[p.relative_to(ROOT).as_posix()]=sha(p)
    if mode=='campaign':
        need(read(HERE/'qualification-v1/result.json')['status']=='PASS_ALL_36_FACTORS_AND_6_SYNTHETIC_TESTS','Qualification')
        for name in ('FREEZE.json','qualification-v1/result.json','qualification-capture-v1/result.json'):
            p=HERE/name;files[p.relative_to(ROOT).as_posix()]=sha(p)
    target=HERE/('FREEZE.json' if mode=='qualification' else 'CAMPAIGN_FREEZE.json')
    save(target,dict(files=files,mode=mode,utc=datetime.now(timezone.utc).isoformat(),reference_arrays_included=False))
    print(target.name,len(files),sha(target))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['qualification','campaign']);main(p.parse_args().mode)
