"""Stdlib-only independent Decimal reconciliation, no solver/auditor imports."""
from collections import defaultdict
from datetime import datetime,timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
EXT=Path('D:/CodexResearch/wafer-qeq/fsai_dense_gather_20260930_v2')
COMPONENTS=('input_load','permutation','jacobi_inverse_setup','factor_conversion','pattern','factor_build','operator_setup','history_predict','solve','history_commit')

def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(v,s):
    if not v:raise ValueError(s)
def main():
    t=read(EXT/'evidence-v1/candidates-terminal.json');a=read(EXT/'audit-v2/result.json')
    sums=defaultdict(lambda:Decimal(0));parts=defaultdict(lambda:Decimal(0));seen=set();sources={}
    for item in t['frames']:
        path=EXT/'evidence-v1'/item['result_path'];need(sha(path)==item['result_sha256'],'raw hash')
        sources[item['result_path']]=sha(path);r=read(path)
        key=(r['case'],r['repeat'],r['arm'],r['step']);need(key not in seen,'no duplicate');seen.add(key)
        need(set(r['components_seconds'])==set(COMPONENTS),'all components')
        for k,v in r['components_seconds'].items():
            d=Decimal(str(v));need(d.is_finite() and d>=0,'nonnegative finite')
            sums[key[:3]]+=d;parts[(*key[:3],k)]+=d
        need(abs(sum(Decimal(str(v)) for v in r['components_seconds'].values())-Decimal(str(r['method_seconds'])))<Decimal('1e-12'),'method sum')
    expected={(c,r,arm,s) for c,steps in [('water',range(997,1017)),('cho',range(16))] for r in range(3)
              for arm in ('jacobi-cubic','original-fixed-cubic','dense-fixed-cubic') for s in steps}
    need(seen==expected and len(seen)==324,'complete324')
    checks=[]
    for x in a['comparisons']:
        c=x['case'];baseline=x['baseline_arm'];candidate=x['candidate_arm']
        b=[sums[c,r,baseline] for r in range(3)];d=[sums[c,r,candidate] for r in range(3)]
        median=lambda z:sorted(z)[1]
        pct=100*(1-median(d)/median(b));paired=[100*(1-v/w) for v,w in zip(d,b)]
        truth=all(v<w for v,w in zip(d,b)) and max(d)<min(b) and pct>=10
        need(truth==x['robust_gate'],'unchanged robust gate')
        for z,f in zip(d,x['candidate']):need(abs(z-Decimal(str(f)))<Decimal('1e-12'),'candidate total')
        for z,f in zip(b,x['baseline']):need(abs(z-Decimal(str(f)))<Decimal('1e-12'),'baseline total')
        need(abs(pct-Decimal(str(x['reduction_of_medians_percent'])))<Decimal('1e-8'),'ratio of medians')
        for z,f in zip(paired,x['paired_savings_percent']):need(abs(z-Decimal(str(f)))<Decimal('1e-8'),'paired ratio')
        checks.append(dict(case=c,baseline=baseline,gate=truth,reduction_of_medians_percent=str(pct)))
    for case in a['components']:
        for arm,rows in a['components'][case].items():
            for r,row in enumerate(rows):
                for k,v in row.items():need(abs(parts[case,r,arm,k]-Decimal(str(v)))<Decimal('1e-12'),'component total')
    out=ROOT/'fsai_dense_gather_publication_20260930_v1/LEDGER_RECHECK.json'
    with out.open('x',encoding='utf-8') as f:json.dump(dict(status='PASS_INDEPENDENT_DECIMAL_324_RECORDS_4_COMPARISONS',
        audit_sha256=sha(EXT/'audit-v2/result.json'),terminal_sha256=sha(EXT/'evidence-v1/candidates-terminal.json'),
        source_result_files=sources,comparisons=checks,utc=datetime.now(timezone.utc).isoformat()),f,indent=2)
    print('PASS_INDEPENDENT_DECIMAL_324_RECORDS_4_COMPARISONS',checks)

if __name__=='__main__':main()
