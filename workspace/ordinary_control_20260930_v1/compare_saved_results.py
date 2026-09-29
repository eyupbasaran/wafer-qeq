"""Descriptive, saved-result comparison only; no numerical solve, SDK or network."""
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,b):
    with p.open('xb') as f:f.write(b)
def main():
    out=H/'comparison-v1';assert not out.exists()
    joined=json.loads((H/'terminal-join-v1/result.json').read_bytes())
    assert joined['status']=='PASS_ACCEPTED_ORDINARY_COLD_SOLVE_WITH_CUSTODY'
    paths={
      'ordinary_abi32':H/'terminal-audit-v1/result.json',
      'selective_abi30_first':R/'continuation_research_20260928/selective_audit_v1/actual-selective-v1.json',
      'selective_abi30_repeat':R/'continuation_research_20260928/selective_audit_v1/replicate-selective-v1.json',
      'accurate_abi30_first':R/'continuation_research_20260928/selective_audit_v1/actual-allcomp-v2.json',
      'accurate_abi30_repeat':R/'continuation_research_20260928/selective_audit_v1/replicate-allcomp-v1.json',
      'accurate_abi29':R/'continuation_research_20260928/cho105_review_v1/actual-terminal-v1.json',
    }
    values={k:json.loads(p.read_bytes()) for k,p in paths.items()}
    rows={}
    for k,v in values.items():
        assert v['status'].startswith('PASS_LOCAL_CHO105_') and v['online_and_independent_endpoint_pass'] is True
        assert v['endpoint_acceptance_evaluated'] is True and v['endpoint']['endpoint_joint_pass'] is True
        assert v['thresholds']==values['ordinary_abi32']['thresholds']
        assert v['local_reference_sha256']==values['ordinary_abi32']['local_reference_sha256']
        assert v['terminal']['clocks']['root_scope']==values['ordinary_abi32']['terminal']['clocks']['root_scope']
        assert v['endpoint']['normalization_Pchi_norm']==values['ordinary_abi32']['endpoint']['normalization_Pchi_norm']
        t=v['terminal']
        rows[k]=dict(source=paths[k].relative_to(R).as_posix(),identity=ident(paths[k].read_bytes()),
            cycles=t['clocks']['root_time']['cycles'],updates=t['updates'],H_products=t['H_products'],
            checkpoints=t['checkpoints'],restarts=t['restarts'],SUMs=t['pilot_SUMs'],endpoint=v['endpoint'],accepted=True)
    for p in ('selective','accurate'):
        for key in ('cycles','updates','H_products','checkpoints','restarts','SUMs','endpoint'):
            assert rows[p+'_abi30_first'][key]==rows[p+'_abi30_repeat'][key]
    o=rows['ordinary_abi32']['cycles'];s=rows['selective_abi30_first']['cycles']
    a=rows['accurate_abi30_first']['cycles'];b=rows['accurate_abi29']['cycles']
    result=dict(status='PASS_SAVED_ACCEPTED_RESULT_COMPARISON',created_utc=datetime.now(timezone.utc).isoformat(),rows=rows,
        selective_vs_ordinary=dict(baseline_cycles=o,candidate_cycles=s,cycles_saved=o-s,
            cycle_saving_percent=100*(o-s)/o,speedup=o/s,passes_10_percent_promotion_gate=(o-s)/o>=.1),
        selective_vs_accurate_abi30=dict(cycles_saved=a-s,cycle_saving_percent=100*(a-s)/a),
        selective_vs_best_preserved_accurate=dict(cycles_saved=b-s,cycle_saving_percent=100*(b-s)/b),
        ordinary_vs_best_preserved_accurate=dict(cycles_saved=b-o,cycle_saving_percent=100*(b-o)/b),
        same_development_frame=True,new_contemporaneous_matched_repetitions=False,
        ordinary_repetitions=1,selective_repetitions=2,accurate_abi30_repetitions=2,accurate_abi29_repetitions=1,
        ordinary_ABI32_extension_not_identical_ABI30_binary=True,
        preserves_selector_and_correction_storage=True,fastest_possible_ordinary_proven=False,
        formal_equivalence_test=False,causal_cycle_decomposition=False,confidence_interval=False,
        full_size_speedup=False,publication_claim=False,
        interpretation='Ordinary meets the same endpoint contract; the observed 30-cycle selective advantage is not a meaningful demonstrated performance benefit. Earlier accurate-only savings do not establish an advantage over ordinary FP32.',
        original_numerical_audits_and_outer_reviews_not_rerun=True,
        producer=ident(Path(__file__).read_bytes()))
    out.mkdir()
    for k,p in paths.items():save(out/(k+'.json'),p.read_bytes())
    review=R/'continuation_research_20260928/selective_accumulation_review_v1/POLICY1_REPLICATION_CUSTODY_AND_FINAL_COMPARISON_V1.md'
    save(out/review.name,review.read_bytes())
    save(out/'result.json',(json.dumps(result,indent=2,allow_nan=False)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
if __name__=='__main__':main()
