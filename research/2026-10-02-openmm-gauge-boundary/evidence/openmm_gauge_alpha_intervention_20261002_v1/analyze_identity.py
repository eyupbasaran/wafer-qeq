"""Exact represented-word identity for the observed projection contamination."""
import datetime as dt
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
R=Path(__file__).resolve().parent;OLD=R.parent/'openmm_cg_gauge_replay_20261002_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    result=json.loads((R/'RESULTS.json').read_text());rows=[]
    for row in result['cases']:
        path=OLD/(row['fixture']+'-00-initial.stdout')
        value=json.loads(path.read_text());g=value['gradient'];N=len(g)
        receipt=json.loads((OLD/(row['fixture']+'-00-initial.json')).read_text())
        assert sha(path)==receipt['stdout']['sha256'] and N==32768
        total=0.
        for v in g:total+=v
        c=F(total/N);exact=list(map(F,g));mu=sum(exact,F(0))/N;delta=c-mu
        variance=sum(((v-mu)**2 for v in exact),F(0))/N
        original=row['exact_full_numerator'];represented=F(int(original['numerator']),int(original['denominator']))
        prediction=N*(variance-mu*delta)
        assert prediction==represented,'Identity requires exact projected subtraction; do not hide a remainder'
        assert row['exact_projection_rounding_remainder']['numerator']=='0'
        rows.append({'fixture':row['fixture'],'exact_identity_verified':True,
            'gradient_mean':float(mu),'rounded_projection_offset':float(c),'offset_error':float(delta),
            'true_projected_gradient_rms_squared':float(variance),
            'signed_common_mode_amplification_mu_delta_over_variance':float(mu*delta/variance),
            'mean_error_sign_flip_threshold_abs':float(variance/abs(mu)),
            'predicted_exact_numerator':float(prediction),'observed_source_order_numerator':row['source_order_full_numerator'],
            'predicted_negative_step':prediction<0,'source_negative_step':row['original_alpha']<0,
            'prior_official_replay_qualified':row['original_replay_qualified'],
            'identity_exact_numerator':str(prediction.numerator),'identity_exact_denominator':str(prediction.denominator),
            'gradient_sha256':sha(path)})
    assert all(r['predicted_negative_step']==r['source_negative_step'] for r in rows)
    output={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'rows':rows,'all_exact_identities_verified':True,
        'formula':'For p_i=-(g_i-c) without subtraction rounding, mu=mean_exact(g), delta=c-mu and R^2=mean_exact((g-mu)^2): -p^T g = N*(R^2-mu*delta).',
        'limits':'Algebra on preserved diagnostic words; not new mathematics, a general forward error bound, official in-process trace, native repair qualification or new science endpoint. The failed positive-gauge replay comparison remains failed.',
        'analysis_sha256':sha(Path(__file__)),'source_results_sha256':sha(R/'RESULTS.json')}
    with (R/'ALPHA_IDENTITY.json').open('x',encoding='utf-8') as f:json.dump(output,f,indent=2)
    print(json.dumps(output),flush=True)
if __name__=='__main__':main()
