"""Saved-only temporal history/observable audit; sparse edges are not parsed."""
import os
for _key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[_key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import time
import traceback
import numpy as np
from source_history import (COMMIT, STEPS, need, parse_atom_prefix, parse_history,
                            validate_frame, compare_observables, compare_thermo, same)

STOCK_SHA='b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b'
SCOPE=dict(history_and_atom_prefix_only=True,offdiagonal_inventory_checked=False,
           matrix_values_checked=False,source_true_residual_checked=False,
           global_spd_certified=False,reference_solves=0,candidate_solves=0,
           source_runs=0,equilibrium_claim=False)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def save(path,value):
    with Path(path).open('x',encoding='utf-8') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


class Guard:
    def __init__(self,limit=120):
        self.wall=time.perf_counter();self.cpu=time.process_time();self.limit=limit
    def times(self):
        return dict(wall_seconds=time.perf_counter()-self.wall,process_cpu_seconds=time.process_time()-self.cpu)
    def check(self):
        need(max(self.times().values())<self.limit,'saved-audit CPU/active wall limit')


def load_inventory(root,path,pin,guard):
    need(re.fullmatch('[0-9a-f]{64}',pin) is not None,'inventory SHA format')
    need(path.resolve()==(root/'manifest.json').resolve(),'remote inventory location')
    raw=path.read_bytes();need(hashlib.sha256(raw).hexdigest()==pin,'caller inventory identity')
    pairs=json.loads(raw,object_pairs_hook=lambda pairs:pairs)
    need(isinstance(pairs,list),'inventory object');result={};folded=set()
    for name,meta_pairs in pairs:
        p=PurePosixPath(name)
        need(isinstance(name,str) and p.as_posix()==name and not p.is_absolute() and
             bool(p.parts) and all(v not in ('.','..') and ':' not in v and '\\' not in v for v in p.parts),
             'safe inventory relative path')
        need(name!='manifest.json' and name.casefold() not in folded,'unique non-self inventory member')
        folded.add(name.casefold())
        need(isinstance(meta_pairs,list) and len(meta_pairs)==2,'inventory metadata object')
        meta=dict(meta_pairs)
        need(set(meta)=={'size','sha256'} and type(meta['size']) is int and meta['size']>=0 and
             isinstance(meta['sha256'],str) and re.fullmatch('[0-9a-f]{64}',meta['sha256']) is not None,
             'inventory exact size/SHA schema')
        target=root.joinpath(*p.parts)
        need(target.resolve().is_relative_to(root.resolve()) and target.is_file() and not target.is_symlink(),
             'inventory regular in-root file')
        need(target.stat().st_size==meta['size'] and sha(target)==meta['sha256'],'inventory file identity '+name)
        result[name]=meta;guard.check()
    need(bool(result),'nonempty inventory')
    return result


def execution_gate(record):
    need(record['status']=='PASS_SOURCE_EXECUTION_AND_MATCHED_STATES','successful matched source execution')
    need(record['source_commit']==COMMIT and record['stock_sha256']==STOCK_SHA,'source execution identity')
    need(record['source_steps']==1016 and record['window']==list(STEPS) and
         record['source_processes_started']==2 and record['old_paths_modified'] is False,'source execution scope')
    stages=record['stages']
    need([s['name'] for s in stages]==['source-archive','enable-reaxff','build-serial','stock','exporter'],
         'exact source execution stage ledger')
    for stage in stages:
        need(stage['known_terminated'] is True and type(stage['returncode']) is int and
             stage['returncode']==0 and stage['failure'] is None,'normal terminated source stage')
        for field,limit in (('cpu_seconds','cpu_limit'),('wall_seconds','wall_limit')):
            value=stage[field];bound=stage[limit]
            need(isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and
                 0<=value<=bound,'source stage resource ledger')
    return dict(status=record['status'],stages=len(stages),source_processes_started=2,source_steps=1016)


def required_files():
    paths={'result.json','protocol.json','inputs/PLAN.md','stock/state.dump','exporter/state.dump'}
    for arm in ('stock','exporter'):
        paths|={arm+'/log.lammps',arm+'/in.window','inputs/'+arm+'.in',
                'logs/'+arm+'.stdout','logs/'+arm+'.stderr'}
    for step in STEPS:
        paths|={f'exporter/waferqeq_1_{step}.{suffix}' for suffix in ('wqeq','history')}
    return paths


def audit_content(root,old_dump,inventory,progress,guard):
    need(required_files()<=set(inventory),'complete required content inventory')
    for suffix in ('wqeq','history'):
        expected={f'waferqeq_1_{k}.{suffix}' for k in STEPS}
        need({p.name for p in (root/'exporter').glob('*.'+suffix)}==expected,'exact '+suffix+' window')
    progress['execution']=execution_gate(json.loads((root/'result.json').read_text()))
    protocol=json.loads((root/'protocol.json').read_text())
    need(protocol['frames']==list(STEPS),'protocol frozen frames')
    for arm in ('stock','exporter'):
        need((root/arm/'in.window').read_bytes()==(root/'inputs'/(arm+'.in')).read_bytes(),'used source input identity')
    stock=(root/'stock/state.dump').read_bytes();exported=(root/'exporter/state.dump').read_bytes()
    need(stock==exported,'stock/exporter observable dump byte identity')
    states,progress['observables']=compare_observables(stock.decode('utf-8'),exported.decode('utf-8'),old_dump.read_text())
    first=states[0]
    need(first.bounds==((0.,31.0430456),)*3,'fixed water cell')
    need(list(first.atoms)==list(range(1,3001)) and Counter(row[0] for row in first.atoms.values())=={1:1000,2:2000},
         'fixed water atom IDs/types/composition')
    get=lambda path:(root/path).read_text(encoding='utf-8')
    progress['thermo']=compare_thermo(get('stock/log.lammps'),get('logs/stock.stdout'),get('logs/stock.stderr'),
                                    get('exporter/log.lammps'),get('logs/exporter.stdout'),get('logs/exporter.stderr'))
    previous=None;parameters=None;progress['frames']=[]
    for step in STEPS:
        with (root/'exporter'/f'waferqeq_1_{step}.wqeq').open(encoding='utf-8') as stream:
            prefix=parse_atom_prefix(stream)
        with (root/'exporter'/f'waferqeq_1_{step}.history').open(encoding='utf-8') as stream:
            history=parse_history(stream)
        need(len(prefix.ids)==3000,'fixed source atom count')
        if parameters is None:parameters=prefix.values[:,:3].copy()
        else:same(prefix.values[:,:3],parameters,'unchanged per-atom source chi/eta/gamma')
        progress['frames'].append(validate_frame(prefix,history,states[step],previous))
        previous=history;guard.check()
    progress['history_links_checked']=len(STEPS)-1
    progress['pre_window_history_note']='Step 997 prehistory is observed from the live fix; its prior four solves are not independently present in this capture.'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('root','inventory','old-dump','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('inventory-sha256','old-dump-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();guard=Guard();args.output.mkdir()
    record=dict(status='STARTED',scope=SCOPE,bindings=dict(inventory_sha256=args.inventory_sha256,
          old_dump_sha256=args.old_dump_sha256,root=str(args.root.resolve()),old_dump=str(args.old_dump.resolve())),
          scripts={p.name:sha(p) for p in (Path(__file__),Path(__file__).with_name('source_history.py'),
                                         Path(__file__).with_name('source_state.py'))})
    save(args.output/'intent.json',record)
    try:
        inventory=load_inventory(args.root,args.inventory,args.inventory_sha256,guard)
        need(sha(args.old_dump)==args.old_dump_sha256,'caller old observable checkpoint identity')
        audit_content(args.root,args.old_dump,inventory,record,guard)
        need(load_inventory(args.root,args.inventory,args.inventory_sha256,guard)==inventory,'inventory postcheck')
        need(sha(args.old_dump)==args.old_dump_sha256,'old observable checkpoint postcheck')
        record.update(status='PASS_TEMPORAL_HISTORY_AND_OBSERVABLE_PREFIX',
            authenticated_files=len(inventory),authenticated_bytes=sum(v['size'] for v in inventory.values()),
            history_frames=len(STEPS),history_transitions=len(STEPS)-1)
        guard.check()
    except BaseException as exc:
        record.update(status='FAIL_PRESERVED',failure=repr(exc),traceback=traceback.format_exc())
    record['resources']=guard.times();save(args.output/'result.json',record)
    print(json.dumps(dict(status=record['status'],resources=record['resources'],failure=record.get('failure'))))
    return 0 if record['status']=='PASS_TEMPORAL_HISTORY_AND_OBSERVABLE_PREFIX' else 2


if __name__=='__main__':raise SystemExit(main())
