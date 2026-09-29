"""Post-freeze watchdog-path join only. Original science and audit stay immutable."""
import argparse,json
from pathlib import Path
import adapter,prepare
HERE=prepare.HERE;need=prepare.need;identity=prepare.identity
PLAN_SHA='c29032fa2e6d844c064a3ba28b505d846d639ca5dd2cddac83affb79cc33de8c'
AUDIT_INPUTS_SHA='2aab00115708fb5c4def74250d2a35b7ae6a9c7dea169b99bd4f78d32cc10eac'
AUDITOR_SHA='706ec4c555f9e37eede8b456fbf37d2338fa62055f502e3eb92d0fe2e3c91e90'
CAPTURES={
 'frame-1-residual_update-warm':'baadf4fa9839584c939fe4fb295eb7d1d0c9efa4f39316e4e787066168232830',
 'frame-1-reliable_auxiliary-warm':'2d9ee5c09a2f1a2e928cc591a1f86350019665754ad4b1af49f7896a5c9a711a',
}
def validate_capture(c,case):
 need(case in CAPTURES,'Fixed warm case');need(c['known_terminated'] is True and c['processes']==1 and c['limit_seconds']==120 and c['failure'] is None and type(c['returncode']) is int and c['returncode']==0 and c['passed'] is True,'Exact closed successful case watchdog')
 cmd=c['command'];need(len(cmd)==7 and cmd[1]=='-B' and Path(cmd[2]).resolve()==(HERE/'run_case.py').resolve() and cmd[3:]==['--plan-sha256',PLAN_SHA,'--case-id',case],'Exact original command and case');return c
def bindings():
 prepare.verify(PLAN_SHA);need(identity(HERE/'audit-inputs.json')['sha256']==AUDIT_INPUTS_SHA and identity(HERE/'audit_saved.py')['sha256']==AUDITOR_SHA,'Exact original contracts and independent auditor')
 out={}
 for case,sha in CAPTURES.items():
  expected=HERE/('capture-'+case+'-v1')/'result.json';actual=HERE/(case+'-capture-v1')/'result.json'
  need(not expected.exists(),'No ambiguous alternate watchdog');need(identity(actual)['sha256']==sha,'Exact actual preserved watchdog');validate_capture(prepare.read(actual),case)
  out[str(expected.resolve())]=dict(path=str(actual.resolve()),**identity(actual))
 return out
def redirect(path,mapping):
 p=Path(path);rec=mapping.get(str(p.resolve()));return prepare.checked(rec) if rec is not None else p
def build():
 mapping=bindings();m=adapter.load(HERE/'audit_saved.py',AUDITOR_SHA,'warm_original_frozen_saved_audit')
 def mapped_read(path):return prepare.read(redirect(path,mapping))
 def mapped_identity(path):return identity(redirect(path,mapping))
 original_prior=m.prior
 def prior():
  old,a=original_prior();a.read=mapped_read;a.identity=mapped_identity;return old,a
 m.prior=prior;original_projected=m.projected_helper
 def projected():
  q=original_projected();q.read=mapped_read;q.identity=mapped_identity;return q
 m.projected_helper=projected
 return m,mapping
def audit():
 m,mapping=build();r=m.audit_all(PLAN_SHA,AUDIT_INPUTS_SHA);need(bindings()==mapping,'All actual watchdogs remain identical')
 r['postfreeze_watchdog_path_join']=dict(adapter=identity(__file__),original_auditor=identity(HERE/'audit_saved.py'),exact_expected_to_actual=mapping,
  scope='Two exact watchdog paths only; original numerical and custody checks execute unchanged.',original_failed_audit_preserved=True,scientific_case_reruns=0)
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();need(not a.output.exists(),'Exclusive additive audit result');r=audit()
 with a.output.open('x') as f:json.dump(r,f,indent=2,allow_nan=False)
 print(json.dumps(r,indent=2));raise SystemExit(0 if r['status']=='PASS_TWO_OWNED_WARM_OUTCOMES_AUDITED' else 2)
