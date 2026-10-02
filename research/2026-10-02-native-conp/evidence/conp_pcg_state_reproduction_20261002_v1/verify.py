"""Independent exact endpoint audit, not a replay of the PCG recurrence."""
import collections
import datetime as dt
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def decode(s):
    u=int(s,16); sign=-1 if u>>63 else 1; exponent=(u>>52)&2047; fraction=u&((1<<52)-1)
    if exponent==2047: return None
    mantissa=fraction+(1<<52) if exponent else fraction
    shift=exponent-1075 if exponent else -1074
    return sign*F(mantissa)*(F(2)**shift)

def fixtures():
    tokens=iter((ROOT/'fixtures.txt').read_text().split());ncase=int(next(tokens));cases={}
    for _ in range(ncase):
        name=next(tokens);n=int(next(tokens));tol=decode(next(tokens))
        def vec(count):return [decode(next(tokens)) for _ in range(count)]
        flat=vec(n*n);A=[flat[i*n:(i+1)*n] for i in range(n)]
        q0,external,rhs,target=[vec(n) for _ in range(4)]
        assert all(A[i][j]==A[j][i] for i in range(n) for j in range(n))
        assert all(A[i][i]>sum(abs(A[i][j]) for j in range(n) if i!=j) for i in range(n))
        assert all(sum(A[i][j]*target[j] for j in range(n))+external[i]==rhs[i] for i in range(n))
        cases[name]=dict(n=n,A=A,q0=q0,external=external,rhs=rhs,target=target,tol=tol)
    assert next(tokens,None) is None
    return cases

def audit(c,row):
    n=c['n'];q=[decode(x) for x in row['q']];finite=all(x is not None for x in q)
    assert len(q)==n and finite==row['finite']
    assert row['matvecs']==min(row['iter'],99)
    result=dict(case=row['case'],style=row['style'],iterations=row['iter'],matvecs=row['matvecs'],finite=finite)
    if finite:
        residual=[c['rhs'][i]-c['external'][i]-sum(c['A'][i][j]*q[j] for j in range(n)) for i in range(n)]
        rsq=sum(x*x for x in residual)/n
        qerr=max(abs(q[i]-c['target'][i]) for i in range(n))
        result.update(residual_rms=math.sqrt(float(rsq)),residual_rms_squared_exact=[str(rsq.numerator),str(rsq.denominator)],
                      max_charge_error=float(qerr),residual_meets_same_user_tolerance=rsq<c['tol']**2,
                      exact_final_charge_sum=float(sum(q)))
    else:
        result.update(residual_rms=None,max_charge_error=None,residual_meets_same_user_tolerance=False)
    return result

def main():
    assert decode('3ff0000000000000')==1
    assert decode('0000000000000001')==F(2)**-1074
    assert decode('fff0000000000000') is None
    manifest=json.loads((ROOT/'manifest.json').read_text())
    assert hashlib.sha256((ROOT/'fixtures.txt').read_bytes()).hexdigest()==manifest['fixtures_sha256']
    cases=fixtures();results={};raw={};summaries={}
    execution=json.loads((ROOT/'execution.json').read_text())
    assert len(execution['runs'])==12 and all(r['returncode']==0 for r in execution['runs'])
    for name in ['original-o0','original-o2','original-zero','original-pattern','repaired-o0','repaired-o2']:
        path=ROOT/('run-'+name+'.stdout');data=path.read_bytes()
        record=next(r for r in execution['runs'] if r['name']=='run-'+name)
        assert hashlib.sha256(data).hexdigest()==record['stdout']['sha256']
        rows=[json.loads(s) for s in data.splitlines()]
        assert len(rows)==len(cases)*2
        assert len({(r['case'],r['style']) for r in rows})==len(rows)
        raw[name]=rows
        results[name]=[audit(cases[r['case']],r) for r in rows]
        summaries[name]={}
        for style in ['REL_B','RES']:
            selected=[r for r in results[name] if r['style']==style]
            summaries[name][style]={'n':len(selected),'nonfinite':sum(not r['finite'] for r in selected),
                'hit_iteration_limit':sum(r['iterations']==100 for r in selected),
                'finite_above_residual_tolerance':sum(r['finite'] and not r['residual_meets_same_user_tolerance'] for r in selected),
                'matvecs':sum(r['matvecs'] for r in selected)}
    same_repair=raw['repaired-o0']==raw['repaired-o2']
    all_res_equal=all([r for r in raw[name] if r['style']=='RES']==[r for r in raw['repaired-o2'] if r['style']=='RES'] for name in raw)
    assert same_repair and all_res_equal
    assert all(r['finite'] and r['residual_meets_same_user_tolerance'] for r in results['repaired-o2'] if r['style']=='RES')
    warnings=(ROOT/'compile-original-o2.stderr').read_text()
    assert "variable 'qtmp' is uninitialized" in warnings
    assert "variable 'qtmp' is uninitialized" not in (ROOT/'compile-repaired-o2.stderr').read_text()
    # Adversarial audit check: a fabricated endpoint at q*=1 everywhere must fail.
    altered=dict(raw['repaired-o2'][1]);altered['q']=['3ff0000000000000']*cases[altered['case']]['n'];altered['finite']=True
    assert not audit(cases[altered['case']],altered)['residual_meets_same_user_tolerance']
    result={'status':'PASS_INDEPENDENT_EXACT_ENDPOINT_AUDIT','created_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
            'cases':len(cases),'source_uninitialized_warning_confirmed':True,'repaired_o0_o2_identical':same_repair,
            'RES_all_builds_identical':all_res_equal,'adversarial_endpoint_rejected':True,'summaries':summaries,'rows':results,
            'limits':['Synthetic operator and state, not physical endpoint','Uninitialized outputs have undefined semantics; no finite word is treated as a numerical reference',
                      'REL_B is documented as energy-change stopping, so true-residual discrepancy alone is not proof it violated a promised residual gate',
                      'RES is the upstream control and already fixes these fixtures without a new exact predicate']}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f: json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))

if __name__=='__main__':main()
