"""Include all declared accepted-time blocks; distinguish method histories."""
import hashlib
import json
from pathlib import Path
import statistics

HERE=Path(__file__).resolve().parent
spec=json.loads((HERE/'practical_comparison_protocol_v1.json').read_text())
blocks=[]
for block in range(3):
    records={}
    for config in [c['name'] for c in spec['controls']]:
        path=HERE/f'practical-comparison-b{block}-{config}-v1-capture/files/summary.json'
        assert path.is_file(),'Incomplete registered comparison: '+str(path)
        record=json.loads(path.read_text())
        assert record['all_returned_and_accepted'] and record['block']==block
        assert [r['frame'] for r in record['rows']]==spec['frames']
        records[config]=record
    original=records['official-cg-2p5e-5']
    control=records['homogeneous']
    optimized=records['zero-work']
    assert [[r['input_sha256'] for r in x['rows']] for x in records.values()].count([r['input_sha256'] for r in original['rows']])==3
    same={key:all(a[key]==b[key] for a,b in zip(control['rows'],optimized['rows'])) for key in ['q_sha256','native_gradient_sha256']}
    blocks.append({'block':block,'order':spec['order'][block],
       'accepted_frames_by_method':{name:len(record['rows']) for name,record in records.items()},
       'solve_seconds':{name:record['sum_solve_seconds'] for name,record in records.items()},
       'solve_plus_acceptance_seconds':{name:record['sum_solve_plus_acceptance_seconds'] for name,record in records.items()},
       'speedup_vs_accurate_homogeneous':control['sum_solve_plus_acceptance_seconds']/optimized['sum_solve_plus_acceptance_seconds'],
       'speedup_vs_tuned_official_cg':original['sum_solve_plus_acceptance_seconds']/optimized['sum_solve_plus_acceptance_seconds'],
       'homogeneous_and_optimized_words_equal':same,
       'max_native_rms_by_method':{name:max(r['native_rms'] for r in record['rows']) for name,record in records.items()},
       'summary_sha256':{name:hashlib.sha256((HERE/f'practical-comparison-b{block}-{name}-v1-capture/files/summary.json').read_bytes()).hexdigest() for name in records}})
out={'protocol':'practical_comparison_protocol_v1.json','all_nine_sequences_accepted':True,
     'blocks':blocks,'all_homogeneous_optimized_q_gradient_hashes_equal':all(all(b['homogeneous_and_optimized_words_equal'].values()) for b in blocks),
     'scope':spec['screen_scope'],'timing_boundary':spec['timing'],
     'official_q_equality_claim':False,'official_native_gate':'Every retained official endpoint passes the same outer1e-4 native gate; official and repaired charge histories need not coincide.'}
for key in ['speedup_vs_accurate_homogeneous','speedup_vs_tuned_official_cg']:
    values=[b[key] for b in blocks]
    out[key+'_range']=[min(values),max(values)]
    out[key+'_median']=statistics.median(values)
with (HERE/'practical_comparison_v1.json').open('x') as f:
    json.dump(out,f,indent=2)
print(json.dumps(out,indent=2))
