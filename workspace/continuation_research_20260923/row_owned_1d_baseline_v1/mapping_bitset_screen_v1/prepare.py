"""Freeze exact source/test/input identities; never constructs a production mapping."""
import argparse,json
from pathlib import Path
import screen as s
HERE=Path(__file__).resolve().parent

def prepare(output):
    output=Path(output).resolve();s.need(output.parent==HERE and not output.exists(),'Exclusive prospective plan')
    names=list(s.SOURCES)+['tests-v2/result.json','tests-v2/stdout.txt','tests-v2/stderr.txt']
    source={n:s.ident(s.read(HERE/n)) for n in names}
    result=json.loads(s.read(HERE/'tests-v2/result.json'))
    s.need(result['passed'] is True and result['returncode']==0 and result['known_terminated'] is True and result['failure'] is None,'Passed bounded tiny tests')
    tested=json.loads(s.read(HERE/'tests-v2/stdout.txt').decode().splitlines()[0])['tested_source_sha256']
    s.need(tested=={n:source[n]['sha256'] for n in s.SOURCES},'Exact tested implementation identities')
    inputs={}
    for name,(p,sha) in s.PINS.items():
        identity=s.ident(s.read(p));s.need(identity['sha256']==sha,'Pinned source/input '+name)
        inputs[name]=dict(path=str(p),identity=identity)
    plan=dict(schema='fixed-current3000-mapping-bitset-screen-v1',names=list(s.NAMES),sources_and_tests=source,inputs=inputs,versions=s.versions(),
        geometry=[40,25],owned_rows=3,wall_seconds=120,attempts=1,callback_orders=['send-first','receive-first'],rhs=[1,2],
        thresholds=dict(minimum_link_word_reduction_both_widths=.25,additional_code_reserve=4096,static_gate=48128),
        compiled_fit_claim=False,native_admission_automatic=False,new_solver_trajectories=0)
    s.save(output,plan);print(json.dumps(dict(status='PASS_PROSPECTIVE_PLAN_ONLY',plan=s.ident(s.read(output)))));return plan

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);prepare(p.parse_args().output)
