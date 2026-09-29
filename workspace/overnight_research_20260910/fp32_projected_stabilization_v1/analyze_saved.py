"""Read-only saved-endpoint/count analysis. No iterative solve is called."""
from pathlib import Path
import argparse
import csv
import json
import math
import numpy as np
import stabilize as s

p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args()
out=args.output_dir;out.mkdir(exist_ok=False)
loader,_=s.helpers();H,z,prep=loader.load_inputs();A=H.astype(float);chi=z['chi32'].astype(float)
den=float(np.linalg.norm(chi-math.fsum(chi)/len(chi)))
ep=s.HERE/'evidence-v1';batch=json.loads((ep/'batch.json').read_bytes())
s.require(batch['status']=='FIXED_12_CASE_BATCH_COMPLETE' and len(batch['cases'])==12,'Complete fixed batch')
s.require(batch['source_sha256']==s.sha(s.HERE/'stabilize.py') and batch['plan_sha256']==s.PLAN_SHA,'Source/plan frozen')
preserved={ep/'batch.json':s.sha(ep/'batch.json')};rows=[];audits=[];H_audit=0
for item in batch['cases']:
    rp=ep/item['name']/'result.json';s.require(s.sha(rp)==item['result_sha256'],'Case hash')
    rec=json.loads(rp.read_bytes());vp=rp.parent/'vectors.npz';s.require(s.sha(vp)==rec['vectors_sha256'],'Trace hash')
    s.require(rec['source_sha256']==batch['source_sha256'] and rec['plan_sha256']==s.PLAN_SHA,'Case frozen contract')
    with np.load(vp,allow_pickle=False) as f:a={k:f[k] for k in f.files}
    k=rec['updates'];C=len(rec['checkpoints']);R=sum(c['restart'] for c in rec['checkpoints']);count=rec['counts']
    s.require(len(rec['steps'])==len(a['step_Hp'])==k,'Attempted/completed inventory')
    s.require(len(a['prec_z'])==count['base_inverse_actions']==count['constrained_inverse_actions']==k,'Inverse count')
    s.require(count['H32_krylov']==k and count['H64_certificate']==C,'Krylov/certificate count')
    s.require(count.get('H32_replacement',0)==(R if rec['policy']=='R32' else 0),'Replacement H count')
    s.require(count.get('restarts',0)==count.get('residual_replacements',0)==R,'Restart count')
    s.require(count['projection32_search']==count['projection32_residual']==2*k,'Maintenance projections')
    s.require(count['projection32_operator']==k and count['projection32_charge_checkpoint']==2*C,'Other projections')
    s.require(count.get('projection32_replacement',0)==2*R,'Replacement projection count')
    s.require(count['global_scalar_reductions_fp32']==10*k+4+2*C+2*R,'Literal modular FP32 reduction formula')
    s.require(count['global_scalar_reductions_fp64']==2+8*C,'Setup/certificate/r,p neutrality reductions')
    s.require(count['global_scalar_reductions_fp32']==sum(v for key,v in count.items() if key.startswith('sum32_')),'FP32 primitive sum ledger')
    s.require(count['global_scalar_reductions_fp64']==sum(v for key,v in count.items() if key.startswith(('sum64_','norm64_'))),'FP64 primitive sum ledger')
    s.require(count['audit_reference_max_reductions']==2*C and count['audit_reference_rms_reductions']==C,'Reference diagnostics reductions')
    checkpoint_checks=[]
    for j,cp in enumerate(rec['checkpoints']):
        qb=a['checkpoint_q_before'][j];qa=a['checkpoint_q_after'][j];raw=A@qa.astype(float)+chi;H_audit+=1
        g=raw-math.fsum(raw)/len(raw);eta=float(np.linalg.norm(g)/den)
        qs=abs(math.fsum(qa.astype(float)));l1=math.fsum(np.abs(qa.astype(float)));xi=qs/l1 if l1 else 0.
        s.require(np.array_equal(raw,a['checkpoint_raw64'][j]) and np.array_equal(g,a['checkpoint_g64'][j]),'Canonical checkpoint vectors')
        s.require(eta==cp['true_eta'] and qs==cp['charge_sum_abs'] and xi==cp['charge_sum_scaled_l1'],'Canonical checkpoint metrics')
        s.require(cp['joint_pass']==(eta<=rec['eta_target'] and xi<=s.U32),'Common joint gate')
        before_raw=A@qb.astype(float)+chi;H_audit+=1
        before_g=before_raw-math.fsum(before_raw)/len(before_raw)
        gap=float(np.linalg.norm(a['checkpoint_r_before'][j].astype(float)+before_g)/den)
        checkpoint_checks.append({'step':cp['step'],'preprojection_recursive_true_gap':gap,
                                  'preprojection_true_eta':float(np.linalg.norm(before_g)/den),
                                  'postprojection_true_eta':eta,'projection_changed_q_bits':not np.array_equal(qb.view(np.uint32),qa.view(np.uint32))})
    s.require(np.array_equal(a['last_q'],a['checkpoint_q_after'][-1]),'Actual returned q')
    e=rec['endpoint'];s.require(all(e[key]==rec['checkpoints'][-1][key] for key in e),'Endpoint is terminal checkpoint')
    row={'name':item['name'],'preconditioner':rec['preconditioner'],'policy':rec['policy'],'target':rec['eta_target'],
         'status':rec['status'],'updates':k,'H32_krylov':k,'H32_refresh':count.get('H32_replacement',0),'H64_certificate':C,
         'restarts':R,'fp32_scalar_reductions':count['global_scalar_reductions_fp32'],
         'fp64_certificate_setup_and_neutrality_reductions':count['global_scalar_reductions_fp64'],
         'reference_diagnostic_reductions':3*C,'true_eta':e['true_eta'],'charge_sum_abs':e['charge_sum_abs'],
         'charge_sum_scaled_l1':e['charge_sum_scaled_l1'],'charge_error_max_abs':e['charge_error_max_abs'],
         'charge_error_rms':e['charge_error_rms'],'all_checkpoint_neutrality_pass':all(c['neutrality_pass'] for c in rec['checkpoints']),
         'max_checkpoint_charge_sum_abs':max(c['charge_sum_abs'] for c in rec['checkpoints']),
         'terminal_recursive_eta':rec['checkpoints'][-1]['recursive_eta'],
         'case_result_sha256':s.sha(rp),'vectors_sha256':s.sha(vp)}
    rows.append(row);audits.append({'name':item['name'],'checkpoint_rechecks':checkpoint_checks})
    preserved[rp]=s.sha(rp);preserved[vp]=s.sha(vp)
loader.finish_identity(prep)
for file,digest in preserved.items():s.require(s.sha(file)==digest,'Preserved source case changed')
rec={'status':'PASS_LOCAL_SAVED_ENDPOINT_AND_COUNT_RECHECK','source_sha256':batch['source_sha256'],
     'plan_sha256':s.PLAN_SHA,'batch_sha256':s.sha(ep/'batch.json'),'analysis_script_sha256':s.sha(Path(__file__)),
     'status_counts':{v:sum(r['status']==v for r in rows) for v in sorted(set(r['status'] for r in rows))},
     'cases':rows,'checkpoint_audits':audits,'analysis_H64_products':H_audit,'iterative_solvers_executed':0,
     'scope':'Host numerical diagnostic; FP64 certification is an actual extra operation, no device performance claim.'}
s.write_json(out/'result.json',rec)
with (out/'summary.csv').open('x',newline='',encoding='utf8') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
print(json.dumps({'status':rec['status'],'counts':rec['status_counts'],'H64_audit':H_audit,'cases':rows},indent=2))
