"""Complete byte/census verification of the independently audited component."""
import json,statistics
from collections import Counter,defaultdict
def check_component(z,files):
    root='workspace/lattice_exact_filter_20261001_v1/'
    def rd(n):return json.loads(z.read('blobs/'+files[root+n]['sha256']))
    for n in ('FREEZE.json','CODE_FREEZE.json'):
        for rel,h in rd(n)['files'].items():assert files['workspace/'+rel]['sha256']==h
    assert rd('science-driver-v1/result.json')['status']==rd('audit-driver-v1/result.json')['status']=='COMPLETE'
    expected={r['id']:r for r in rd('INPUTS.json')['entries']};seen=set();branches=defaultdict(Counter);accepted=Counter();unique=defaultdict(set)
    for part in range(4):
        t=rd(f'evidence-p{part}-v1/terminal.json');a=rd(f'audit-p{part}-v1/result.json')
        assert t['status']=='COMPLETE' and a['status']=='PASS_ALL_SELECTED_VECTORS' and len(t['records'])==len(a['vectors'])==457
        for rel,h in a['sources'].items():assert files['workspace/'+rel]['sha256']==h
        for cap in ('capture','audit-capture'):
            c=rd(f'{cap}-p{part}-v1/result.json');assert c['passed'] and c['known_terminated']
        for item,ar in zip(t['records'],a['vectors']):
            assert files[root+item['path']]['sha256']==item['sha256'];r=rd(item['path']);e=r['input'];key=e['id']
            assert key not in seen and e==expected[key] and key==ar['id'];seen.add(key)
            assert files[root+item['path'].rsplit('/',1)[0]+'/arrays.npz']['sha256']==r['arrays_sha256']
            assert r['result']['accepted']==ar['accepted']==ar['audit']['accepted'] and r['result']['branch']==ar['branch'] and e['q_sha256']==ar['q_sha256']
            branches[e['population']][ar['branch']]+=1;accepted[e['population']]+=ar['accepted'];unique[e['population']].add(e['q_sha256'])
    assert seen==set(expected) and len(seen)==1828
    s=rd('SUMMARY.json');assert s['status']=='PASS_ALL1828_LATTICE_FILTER_DECISIONS' and s['zero_exact_mismatches']
    assert s['branches']=={k:dict(v) for k,v in branches.items()} and s['accepted']==dict(accepted) and s['unique_vectors']=={k:len(v) for k,v in unique.items()}
    assert branches['exposed-real']=={'exact_fp64_accept':420}
    b=rd('BENCHMARK.json');assert b['status']=='PASS_FIVE_PAIRED_COMPONENT_REPETITIONS' and len(b['pairs'])==80 and b['function_calls']==18280
    assert files[root+'BENCHMARK.json']['sha256']==s['benchmark_sha256']
    for cap in ('benchmark','reconcile'):
        c=rd(f'{cap}-capture-v1/result.json');assert c['passed'] and c['known_terminated']
    groups=defaultdict(list)
    for p in b['pairs']:
        assert sum(p['results']['interval']['branches'].values())==sum(p['results']['lattice']['branches'].values())==p['vectors']
        groups[p['population'],p['group']].append(p)
    for g in s['component_groups']:
        ps=groups[g['population'],g['group']];assert len(ps)==5 and {p['repeat'] for p in ps}==set(range(5))
        rs=[p['results']['lattice']['wall_ns']/p['results']['interval']['wall_ns'] for p in ps]
        assert g['median_component_ratio']==statistics.median(rs) and g['minimum_ratio']==min(rs) and g['maximum_ratio']==max(rs)
    assert len(groups)==len(s['component_groups'])==16
    return dict(vectors=1828,component_pairs=80,byte_census_only=True)
