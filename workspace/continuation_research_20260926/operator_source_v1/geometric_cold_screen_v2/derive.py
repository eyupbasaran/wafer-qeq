"""Mechanical fresh two-case derivation from preserved unexecuted v1 drafts."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'geometric_cold_screen_v1'

def replace(text,old,new,count=1):
    if text.count(old)!=count:raise ValueError('Exact derivation token: '+old)
    return text.replace(old,new)

def source(name):
    text=(PARENT/name).read_text(encoding='utf8')
    if name=='screen.py':
        edits=[
            ('FILES=(\'screen.py\',\'audit.py\',\'test_screen.py\',\'PROTOCOL.md\')',
             "FILES=('screen.py','audit.py','test_screen.py','PROTOCOL.md','derive.py')\nCASES={'all-neumaier':'all-neumaier','selective':'ordinary-Hp-Neumaier-Hq'}"),
            ("not(HERE/'case-v1').exists()","not any((HERE/c).exists() for c in CASES)"),
            ("case_id='geometric-selective-cold',","cases=CASES,"),
            ("scientific_attempts=1,automatic_retry=False","scientific_attempts_total=2,scientific_attempts_per_case=1,automatic_retry=False"),
            ("policy='ordinary-Hp-Neumaier-Hq',reduction=","reduction="),
            ("p['scientific_attempts']==1\n         and p['policy']=='ordinary-Hp-Neumaier-Hq'", "p['scientific_attempts_total']==2 and p['scientific_attempts_per_case']==1\n         and p['cases']==CASES"),
            ('def make_ops(base,apply,reduce,guard):','def make_ops(base,apply,reduce,guard,policy):\n    need(policy in CASES.values(),\'Fixed prospective arithmetic policy\')'),
            ("arm='naive' if purpose=='krylov' else 'neumaier'", "arm='naive' if policy=='ordinary-Hp-Neumaier-Hq' and purpose=='krylov' else 'neumaier'"),
            ('def run(pin):','def run(pin,case_id):\n    need(case_id in CASES,\'Explicit prospective case\')'),
            ("output=HERE/'case-v1';output.mkdir()","output=HERE/case_id;output.mkdir()"),
            ("result=dict(status='FAIL_HOST_SCREEN',scientific_attempts=0", "result=dict(status='FAIL_HOST_SCREEN',case_id=case_id,policy=CASES[case_id],scientific_attempts=0"),
            ('make_ops(core.Ops,model.modeled_spmv,red.native_reduce,guard)', 'make_ops(core.Ops,model.modeled_spmv,red.native_reduce,guard,CASES[case_id])'),
            ("ap.add_argument('--plan-sha256');args=ap.parse_args()", "ap.add_argument('--plan-sha256');ap.add_argument('--case-id',choices=tuple(CASES));args=ap.parse_args()"),
            ('run(args.plan_sha256)','run(args.plan_sha256,args.case_id)'),
        ]
    elif name=='audit.py':
        edits=[
            ("expected.append(('krylov','naive'))", "expected.append(('krylov','neumaier' if result['policy']=='all-neumaier' else 'naive'))"),
            ('def audit(pin):','def audit(pin,case_id):\n    s.need(case_id in s.CASES,\'Explicit frozen audit case\')'),
            ("out=HERE/'case-v1'", 'out=HERE/case_id'),
            ("HERE/'run-capture-v1/result.json'", "HERE/(case_id+'-capture-v1')/'result.json'",2),
            ("info=ledger(result)", "s.need(result['case_id']==case_id and result['policy']==s.CASES[case_id],'Exact case arithmetic label')\n    info=ledger(result)"),
            ("info=ledger(result)", "command=capture['command']\n    s.need(capture['processes']==1 and capture['limit_seconds']==120 and capture['failure'] is None\n           and len(command)==7 and command[1]=='-B' and Path(command[2]).resolve()==(HERE/'screen.py').resolve()\n           and command[3:]==['--plan-sha256',pin,'--case-id',case_id],'Exact single bounded candidate command')\n    info=ledger(result)"),
            ("plan=s.identity(HERE/'plan.json'),candidate_result=", "case_id=case_id,policy=result['policy'],plan=s.identity(HERE/'plan.json'),candidate_result="),
            ("HERE/'audit-v1.json'", "HERE/(case_id+'-audit-v1.json')"),
            ("ap.add_argument('--plan-sha256',required=True);args=ap.parse_args()", "ap.add_argument('--plan-sha256',required=True);ap.add_argument('--case-id',choices=tuple(s.CASES),required=True);args=ap.parse_args()"),
            ('audit(args.plan_sha256)','audit(args.plan_sha256,args.case_id)'),
        ]
    else:
        edits=[
            ("s.make_ops(Base,None,red,lambda:None)()", "s.make_ops(Base,None,red,lambda:None,'ordinary-Hp-Neumaier-Hq')()"),
            ("result=dict(status='ONLINE_CANDIDATE_RETURNED',steps=", "result=dict(status='ONLINE_CANDIDATE_RETURNED',policy='ordinary-Hp-Neumaier-Hq',steps="),
        ]
    for item in edits:text=replace(text,*item)
    text=text.replace('geometric3000-cold-native-reduction-host-screen-v1','geometric3000-cold-native-reduction-host-screen-v2')
    return text

if __name__=='__main__':
    for name in ('screen.py','audit.py','test_screen.py'):
        with (HERE/name).open('x',encoding='utf8',newline='\n') as f:f.write(source(name))
