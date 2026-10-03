"""Derive comparison numbers only from preserved endpoint artifacts."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('output');args=p.parse_args()
stages=['water-causal-k8-v1','hessian-k8-v1','reliable-k8-v1','projected-k8-v1','rescaled-k8-v1','official-water-k8-v1']
summaries=[]
for stage in stages:
    folder=HERE/(stage+'-capture')/'files'
    source=folder/'summary.json'
    if not source.exists():continue
    data=json.loads(source.read_text())
    if stage.startswith('official-'):data=[{'variant':'official-cpu','records':data,'trace':[]}]
    for variant in data:
        records=variant['records'];name=variant['variant'];qfolder=folder if name=='official-cpu' else folder/name
        traces=variant.get('trace',variant.get('native_trace',[]))
        endpoints=[]
        for record in records:
            if not record.get('returned',True):
                endpoints.append(record);continue
            point=record['point'];qfile=qfolder/f'point-{point}.npz'
            with np.load(qfile) as raw:q=raw['q']
            copies=record['k']**2
            electrodes=np.concatenate([q[966*i:966*i+300] for i in range(copies)])
            total=math.fsum(electrodes);norm1=math.fsum(abs(x) for x in electrodes)
            event=next((event for event in traces if event.get('native_trace') and event.get('gradient_file')==f'native-gradient-{point:03d}.f32'),{})
            tau=event.get('tau',float(np.float32(1e-4)))
            nr=record['native_rms'];endpoint=dict(record)
            endpoint.update({'native_accepted':math.isfinite(nr) and nr<=tau,'native_tau_f32':tau,
                             'electrode_charge_sum_e':total,'scaled_neutrality':abs(total)/max(1.,norm1),
                             'iterations':event.get('iteration',None),'exit_reason':event.get('reason'),
                             'charge_npz_sha256':hashlib.sha256(qfile.read_bytes()).hexdigest()})
            endpoints.append(endpoint)
        derivative={}
        if len(records)==4 and all(r.get('returned',True) for r in records):
            left=[r['q_left_per_cell'] for r in records];ref=[r['oracle_q_left_per_cell'] for r in records]
            response=(left[1]-left[2])/.016;oracle=(ref[1]-ref[2])/.016
            derivative={'charge_derivative_e_per_kj_mol_e_halfpotential_per_cell':response,
                        'oracle_derivative_same_units':oracle,'relative_error':abs((response-oracle)/oracle),
                        'return_point_charge_drift_e_per_cell':left[-1]-left[0],
                        'potential_half_excursion_V':.008/96.48533212331002,
                        'scope':'Frozen-configuration electrostatic response, not electrolyte-averaged differential capacitance.'}
        summaries.append({'stage':stage,'variant':name,'summary_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'all_recorded_endpoints_native_accepted':len(endpoints)==len(records) and all(r.get('native_accepted',False) for r in endpoints),
            'endpoints':endpoints,'static_response':derivative})
output={'comparisons':summaries,'limitations':['Not all timings use the same bracket; only timed_case entries have isolated solve_seconds.',
    'Native acceptance is for the CPU arithmetic, not the Reference operator.',
    'Fixed geometry replicas are not statistically independent samples.',
    'Diagnostic repaired plugins are not production-qualified.',
    'Iteration indices are zero-based; updates equal index+1 for recursive/true-residual exits.']}
target=HERE/args.output
with target.open('x') as f:json.dump(output,f,indent=2)
for s in summaries:
    print(json.dumps({'stage':s['stage'],'variant':s['variant'],'native_pass':s['all_recorded_endpoints_native_accepted'],
        'iterations':[r.get('iterations') for r in s['endpoints']],
        'max_native_rms_over_tau':max((r.get('native_rms_over_tau',0) for r in s['endpoints']),default=None),
        'sum_solve_seconds':sum(r.get('solve_seconds',0) for r in s['endpoints']),
        'max_scaled_neutrality':max((r.get('scaled_neutrality',0) for r in s['endpoints']),default=None),
        'response':s['static_response']}))
