"""Fresh correctness-only fork; numerical engines remain byte-identical."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
OLD=ROOT/'lattice_endpoint_qualification_20261001_v1'
def emit(name,changes=()):
    raw=(OLD/name).read_text()
    for before,after,count in changes:
        assert raw.count(before)==count,(name,before,raw.count(before));raw=raw.replace(before,after)
    compile(raw,name,'exec')
    with (HERE/name).open('x',newline='\n') as f:f.write(raw)
for name in ('engines.py','repair_audit.py'):
    with (HERE/name).open('xb') as f:f.write((OLD/name).read_bytes())
with (HERE/'candidate.py').open('xb') as f:f.write((ROOT/'neutrality_lattice_prefix_20261001_v1/candidate.py').read_bytes())
emit('common.py',[("('inverse_conversion','constraint_setup')","('inverse_conversion','constraint_setup','controller_release')",1)])
for name in ('io_contract.py','qualify.py','run_campaign.py','run_audits.py','reconcile.py'):emit(name)
emit('campaign.py',[
    ('import argparse,time,shutil,traceback,sys','import argparse,time,shutil,traceback,sys,weakref',1),
    ("                save(path/'result.json',record);rows.append(dict(result_path=(path/'result.json').relative_to(OUT).as_posix(),result_sha256=sha(path/'result.json')))",
     """                # The numerical result and raw trace are already captured. This
                # common release boundary does not touch any recurrence or gate.
                lifetime_refs={key:weakref.ref(value) for key,value in dict(controller=control,H64=control.H,fp32_operator=op).items()}
                t=time.perf_counter();control.A=None;control.M=None
                del arrays,H,chi,op,control,q
                costs['controller_release']=time.perf_counter()-t
                record['method_seconds']=sum(costs.values())
                record['lifetime_after_release']={key:ref() is not None for key,ref in lifetime_refs.items()}
                need(not any(record['lifetime_after_release'].values()),'All owned controller objects released at the paid boundary')
                save(path/'result.json',record);rows.append(dict(result_path=(path/'result.json').relative_to(OUT).as_posix(),result_sha256=sha(path/'result.json')))""",1),
    ('                del arrays,H,chi,op,control,q\n            print','            print',1)])
emit('audit.py',[("costs=r['components_seconds'];need(set(costs)==set(COMPONENTS),'Every disjoint paid component')",
    "costs=r['components_seconds'];need(set(costs)==set(COMPONENTS),'Every disjoint paid component')\n            need(r['lifetime_after_release']==dict(controller=False,H64=False,fp32_operator=False),'Recorded owned-object release')",1)])
emit('qualify_pipeline.py')
emit('freeze.py',[
    ("schema='monotone-lattice-correctness-coverage-v1'","schema='paid-controller-release-correctness-coverage-v1'",1),
    ("exposure='Water/CHO and fourteen AuO projected-Jacobi returns plus saved-prefix development exposed; no holdout claim'",
     "exposure='All84 source frames and420 original endpoints exposed; exact lifecycle qualification, no holdout or performance claim'",1)])
p=json.loads((OLD/'PROTOCOL.json').read_bytes())
p.update(schema='prospective-paid-controller-release-qualification-v1',question='Does explicit common controller callback-edge release preserve all420 accepted endpoints and raw traces while releasing every owned controller, H64 and FP32 operator at its paid boundary?',
    endpoint_policy='Byte-identical lattice numerical engines and candidate. After numerical result and trace capture, clear A/M callback edges and delete owned frame objects; charge this actual work in a thirteenth controller_release component. Record weak-reference liveness for all420 returns.',
    decision='All420 endpoints independently accepted; all raw trace arrays and numerical record fields identical to parent; all three weak references dead at each boundary. This one-repeat phase has no performance gate. Failure stops and is preserved.',
    exposed_data='All84 inputs and420 parent outputs already exposed; not a new physical or chemical holdout.',
    hypothesis_origin='Five unchanged synthetic constructors retained controller/H64/operator until cyclic collection; A/M edge removal eliminated retention in all five cases. Historical timing causality remains unproved.',
    paid_extra_work='All actual edge removal and owned-object deletion is timed in controller_release. Diagnostic weak-reference creation/liveness assertions and serialization remain orchestration/evidence, equally applied to all five controls. The original12 components remain present and are not subtracted.',
    order='One serial repetition of all five cases and all five original controls; correctness/lifetime qualification only.',
    not_claimed=['GC explains prior timing differences','host speedup','new numerical method','native qualification','unseen data','publication readiness'])
with (HERE/'PROTOCOL.json').open('x') as f:json.dump(p,f,indent=2)
print('GENERATED_LIFECYCLE_QUALIFICATION_NO_NUMERICAL_CHANGE')
