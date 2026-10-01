"""Post-terminal all-method paid-cost table, not a winner-selection rule."""
from common import *
def main():
    need(read(HERE/'SUMMARY.json')['status']=='PASS_ALL840_LATTICE_SOLVER_ENDPOINTS','Complete accepted study')
    rows=[];pins={}
    for case in CASES:
        for arm in ARMS:
            values={}
            for policy in POLICIES:
                root=HERE/policy/'evidence-v1';term=read(root/f'{case}-r0/terminal.json');selected=[]
                for e in term['frames']:
                    p=root/e['result_path'];r=read(p)
                    if r['arm']!=arm:continue
                    need(sha(p)==e['result_sha256'],'Result custody');pins[p.relative_to(ROOT).as_posix()]=e['result_sha256'];selected.append(r)
                values[policy]=dict(frames=len(selected),wall_ns=sum(sum(r['components_wall_ns'].values()) for r in selected),cpu_ns=sum(sum(r['components_cpu_ns'].values()) for r in selected),H=sum(r['total_H'] for r in selected),updates=sum(r['updates'] for r in selected),corrections=sum(r['neutrality_corrections'] for r in selected))
            need(values['legacy']['frames']==values['certified']['frames']==(20 if case=='water' else16),'Complete method sequence')
            rows.append(dict(case=case,arm=arm,**values,ratio=values['certified']['wall_ns']/values['legacy']['wall_ns']))
    need(len(rows)==25,'All case/method pairs')
    save(HERE/'METHOD_COSTS.json',dict(status='COMPLETE_ALL25_METHOD_COST_PAIRS',rows=rows,sources=pins,posthoc=True,new_solves=0,scope='Paid method components including setup/factor/certificate production and controller release; excludes evidence/orchestration/terminal cleanup/interpreter startup. One pair per case; no replicated best-method superiority.'))
    print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
