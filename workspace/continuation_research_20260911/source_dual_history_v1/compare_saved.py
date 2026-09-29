"""JSON-only readout of audited endpoints. No matrices, scientific solves or timings."""
import argparse
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
LINEAR=HERE.parent/'linear_q_v1/review'
LINEAR_SHA='66703a41eca92d5ff1c284a3b8dbe8b525f61089e9d87f6ebca11ff8305864c0'
LINEAR_OUTER_SHA='48767b813726ddc3e868e0d8f8d808cfb2082083c0a8b37a64a44f9522d4ce7c'

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def need(ok,label):
    if not ok:raise ValueError(label)

def save(p,value):
    with p.open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--audit-sha256',required=True);ap.add_argument('--outer-sha256',required=True)
    ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir(exist_ok=False)
    paths={HERE/'review/evidence-v1/result.json':a.audit_sha256,HERE/'review/launch-v1/result.json':a.outer_sha256,
        LINEAR/'evidence-v1/result.json':LINEAR_SHA,LINEAR/'launch-v1/result.json':LINEAR_OUTER_SHA}
    for p,pin in paths.items():need(sha(p)==pin,'Pinned audit input')
    dual=json.loads((HERE/'review/evidence-v1/result.json').read_bytes());linear=json.loads((LINEAR/'evidence-v1/result.json').read_bytes())
    for p in (HERE/'review/launch-v1/result.json',LINEAR/'launch-v1/result.json'):
        o=json.loads(p.read_bytes());need(o['passed'] and o['known_terminated'] and o['returncode']==0 and o['processes']==1 and o['failure'] is None,'Successful bounded audit')
    need(dual['audit_correctness_pass'] and dual['status']=='PASS_INDEPENDENT_SOURCE_DUAL_HISTORY_AUDIT','Complete source screen audit')
    need(linear['scientific_gate_pass'] and linear['status']=='PASS_INDEPENDENT_LINEAR_Q_SAVED_AUDIT','Qualified linear control')
    need([f['step'] for f in dual['frames']]==[f['step'] for f in linear['frames']]==list(range(997,1017)),'Same complete window')
    rows=[]
    for d,l in zip(dual['frames'],linear['frames']):
        q=d['metrics']['checked'];ql=l['trace']['endpoint_quality'];step=d['step']
        dc=sum(t['updates']+1 for t in d['trace'].values())+1
        lc=l['trace']['counts']['H32_krylov']+l['trace']['counts']['H32_checkpoint']
        rows.append(dict(step=step,source_H=dc,linear_H=lc,source_eta=q['projected_eta'],linear_eta=ql['eta_true'],
            source_charge_error=q['charge_max_abs_error'],linear_charge_error=ql['max_charge_error'],
            source_offline_pass=q['joint_pass'],source_online_pass=d['online_pass'],linear_pass=l['independent_endpoint_pass'],
            source_xi=q['scaled_neutrality'],linear_xi=ql['xi_true'],
            source_old_neutrality_pass=q['old_absolute_neutrality_pass'],linear_old_neutrality_pass=ql['old_absolute_neutrality_pass'],
            auxiliary_component_eta=d['metrics']['residual_decomposition']['auxiliary_component_eta'],
            rounding_component_eta=d['metrics']['residual_decomposition']['rounding_component_eta'],
            decomposition_closure=d['metrics']['residual_decomposition']['fp64_closure_relative_to_rhs']))
    groups={}
    for name,selected in [('all',rows),('bootstrap',rows[:4]),('evaluation',rows[4:])]:
        sh=sum(r['source_H'] for r in selected);lh=sum(r['linear_H'] for r in selected)
        need(sh==dual['groups'][name]['total_candidate_H'],'Independent source H recount')
        c=linear['groups'][name]['all_attempted_counts'];need(lh==c['H32_krylov']+c['H32_checkpoint'],'Independent linear H recount')
        groups[name]=dict(frames=len(selected),source_H=sh,linear_H=lh,
            source_joint_passes=sum(r['source_offline_pass'] and r['source_online_pass'] for r in selected),
            linear_joint_passes=sum(r['linear_pass'] for r in selected),
            source_eta_range=[min(r['source_eta'] for r in selected),max(r['source_eta'] for r in selected)],
            linear_eta_range=[min(r['linear_eta'] for r in selected),max(r['linear_eta'] for r in selected)],
            source_max_charge_error=max(r['source_charge_error'] for r in selected),
            linear_max_charge_error=max(r['linear_charge_error'] for r in selected),
            source_max_xi=max(r['source_xi'] for r in selected),linear_max_xi=max(r['linear_xi'] for r in selected),
            source_old_neutrality_passes=sum(r['source_old_neutrality_pass'] for r in selected),
            linear_old_neutrality_passes=sum(r['linear_old_neutrality_pass'] for r in selected),
            max_decomposition_closure=max(r['decomposition_closure'] for r in selected),
            auxiliary_component_range=[min(r['auxiliary_component_eta'] for r in selected),max(r['auxiliary_component_eta'] for r in selected)],
            rounding_component_range=[min(r['rounding_component_eta'] for r in selected),max(r['rounding_component_eta'] for r in selected)])
    save(a.output/'comparison.json',dict(status='PASS_AUDITED_JSON_COMPARISON',rows=rows,groups=groups,
        same_quality_speedup_claim=False,native_timing_claim=False,inputs={p.as_posix():pin for p,pin in paths.items()}))
    chartrows=[]
    for r in rows[4:]:
        for label,key in [('Standart s/t (FP32)','source_eta'),('Doğrusal q + düzeltme','linear_eta')]:
            chartrows.append(dict(step=r['step'],method=label,residual_ratio=r[key]/1e-6))
        chartrows.append(dict(step=r['step'],method='Kabul sınırı',residual_ratio=1.0))
    source=dict(label='Water3000 R1: denetlenmiş son yükler',files=[dict(label='source_dual_history_v1/review/evidence-v1/result.json'),
        dict(label='linear_q_v1/review/evidence-v1/result.json')],filters=['MD adımları: 1001–1016','Sistem: water3000 R1'],
        caveats=['Grafik ortak 1e-6 son yük residual sınırını gösterir; çevrimiçi kabul eşiği ayrıca 5e-7 olarak sabittir.',
        'FP32 s/t modeli kaynak formüllerini kullanır; double duyarlıklı LAMMPS çalışmasının birebir yeniden üretimi değildir.',
        'Bu grafik doğruluğu gösterir. Cihaz süresi, kuvvet doğruluğu veya bağlı MD kararlılığı ölçülmedi.'])
    save(a.output/'chart-input.json',dict(schemaVersion=1,id='source-dual-charge-accuracy',queryId='audited-charge-accuracy',
        title='Son yük residualı / kabul sınırı',height=300,
        chart=dict(type='line',x='step',y='residual_ratio',series='method',xLabel='MD adımı',yLabel='Residual / 1e-6',startAtZero=True),
        rows=chartrows,source=source,theme='codex-classic'))
    save(a.output/'chart-sources.json',dict(schemaVersion=1,items=[dict(id='source-dual-accuracy',title='Aynı son yük doğruluğu sınırında karşılaştırma',
        queries=[dict(id='audited-charge-accuracy',source=source,rows=chartrows,
            columns=[dict(field='step',label='MD adımı'),dict(field='method',label='Yöntem'),dict(field='residual_ratio',label='Residual / kabul sınırı')],
            reportingPeriod='Kayıtlı MD adımları 1001–1016',
            methods=[dict(language='calculation',code='residual_ratio = independently_audited_projected_eta / 1e-6')])])]))
    for p,pin in paths.items():need(sha(p)==pin,'Immutable audit input after comparison')
    print(json.dumps(groups,indent=2,allow_nan=False))

if __name__=='__main__':main()
