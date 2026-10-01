from collections import Counter,defaultdict
import statistics
from common import *
def main():
    f=verify();rows=[];audit_pins={};branches=defaultdict(Counter);accepted=Counter()
    for mode in ('science','audit'):need(read(HERE/f'{mode}-driver-v1/result.json')['status']=='COMPLETE','All children terminal')
    for part in SHARDS:
        p=HERE/f'audit-p{part}-v1/result.json';a=read(p);need(a['status']=='PASS_ALL_SELECTED_VECTORS','All independent decisions');audit_pins[p.relative_to(ROOT).as_posix()]=sha(p);rows+=a['vectors']
        for prefix in ('capture','audit-capture'):
            c=read(HERE/f'{prefix}-p{part}-v1/result.json');need(c['passed'] and c['known_terminated'],'All bounded terminal receipts')
        for rel,h in a['sources'].items():need(sha(ROOT/rel)==h,'Audited evidence unchanged')
    entries=read(HERE/'INPUTS.json')['entries'];need(len(rows)==len(entries)==1828 and {r['id'] for r in rows}=={r['id'] for r in entries},'Complete unique1828 census')
    for r in rows:branches[r['population']][r['branch']]+=1;accepted[r['population']]+=r['accepted']
    b=read(HERE/'BENCHMARK.json');need(b['status']=='PASS_FIVE_PAIRED_COMPONENT_REPETITIONS' and len(b['pairs'])==80,'Five full16-group repetitions');groups=defaultdict(list)
    for r in b['pairs']:groups[r['population'],r['group']].append(r)
    summaries=[]
    for key,values in groups.items():
        need(len(values)==5 and {x['repeat'] for x in values}==set(range(5)),'All prescribed repetitions')
        ratios=[r['results']['lattice']['wall_ns']/r['results']['interval']['wall_ns'] for r in values]
        summaries.append(dict(population=key[0],group=key[1],vectors=values[0]['vectors'],median_component_ratio=statistics.median(ratios),minimum_ratio=min(ratios),maximum_ratio=max(ratios),every_pair_faster=all(x<1 for x in ratios),every_pair_slower=all(x>1 for x in ratios)))
    save(HERE/'SUMMARY.json',dict(status='PASS_ALL1828_LATTICE_FILTER_DECISIONS',vectors=len(rows),branches={k:dict(v) for k,v in branches.items()},accepted=dict(accepted),unique_vectors={p:len({r['q_sha256'] for r in rows if r['population']==p}) for p in branches},audits=audit_pins,component_groups=summaries,benchmark_sha256=sha(HERE/'BENCHMARK.json'),freeze_sha256=sha(HERE/'FREEZE.json'),zero_exact_mismatches=True,independent_checker='frexp plus Fraction exact sums; original independent interval-node checker on every fallback',new_solves=0,new_H=0,native=False))
    print('PASS_ALL1828_LATTICE_FILTER_DECISIONS');print(json.dumps(dict(branches={k:dict(v) for k,v in branches.items()},groups=summaries),indent=2))
if __name__=='__main__':main()
