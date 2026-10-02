"""Independent rational + integer round-to-nearest oracle for native state transitions.

No import from prepare.py or the previous diagnostic. Floating-point conversion
is used only for human-readable approximate output, never for expected words.
"""
import copy
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
T_WORD="3d2c25c268497682"  # literal binary64 5e-14, checked against fixture below
EPS_WORD="3cb0000000000000"

def rational(w):
    u=int(w,16); sign=-1 if u>>63 else 1
    e=(u>>52)&2047; m=u&((1<<52)-1)
    if e==2047: raise ValueError("nonfinite")
    if e==0: n=m; p=-1074
    else: n=(1<<52)+m; p=e-1075
    return F(sign*n*(1<<p),1) if p>=0 else F(sign*n,1<<(-p))

def rounded(x):
    if not x: return "0000000000000000"
    negative=x<0; x=abs(x); n=x.numerator; d=x.denominator
    e=n.bit_length()-d.bit_length()
    if e>=0:
        if n<d*(1<<e): e-=1
    elif n*(1<<(-e))<d: e-=1
    shift=1074 if e < -1022 else 52-e
    a,b=(n<<shift,d) if shift>=0 else (n,d<<(-shift))
    q,r=divmod(a,b)
    if 2*r>b or (2*r==b and q&1): q+=1
    if e < -1022:
        raw=q  # includes the carry to minimum normal
    else:
        if q==(1<<53): q>>=1; e+=1
        if e>1023: raise ValueError("overflow")
        raw=((e+1023)<<52)+(q-(1<<52))
    return f"{raw | (int(negative)<<63):016x}"

def mul(a,b): return rounded(rational(a)*rational(b))
def sub(a,b): return rounded(rational(a)-rational(b))
def add(a,b): return rounded(rational(a)+rational(b))
def exact(words): return sum((rational(w) for w in words),F(0))
def record(x): return {"numerator":str(x.numerator),"denominator":str(x.denominator),"approx":float(x)}

def fixtures():
    parts=iter((ROOT/"fixtures.txt").read_text().split()); ncases=int(next(parts)); result={}
    for _ in range(ncases):
        name=next(parts); n=int(next(parts)); m=int(next(parts)); b0=int(next(parts)); post=int(next(parts)); arg=next(parts)
        q=[next(parts) for _ in range(n)]; ids=[]; weights=[]
        for _ in range(m): ids.append(int(next(parts))); weights.append(next(parts))
        result[name]={"q":q,"indices":ids,"weights":weights,"arg":arg,"b0":bool(b0),"post":bool(post)}
    assert next(parts,None) is None
    assert result["threshold_equal"]["arg"]==T_WORD
    return result

def check_run(run,fix):
    before=run["before"]; after=run["after_correction"]; final=run["after_reset"]
    assert before["q"]==fix["q"]
    assert run["indices"]==fix["indices"] and run["weights"]==fix["weights"]
    assert run["branch_arg"]==fix["arg"] and run["post_enabled"]==fix["post"]
    assert bool(before["b0"])==fix["b0"]
    expected=copy.deepcopy(before); ret="0000000000000000"; executed=False
    if run["post_enabled"]:
        arg=run["branch_arg"]
        if abs(rational(arg)) >= rational(T_WORD):
            executed=True
            shift=mul(arg,run["inverse_capacitance"]); expected["ushift"]=shift; ret=shift
            for j,i in enumerate(run["indices"]):
                expected["q"][i]=sub(before["q"][i],mul(run["weights"][j],arg))
                if before["b0"]: expected["b0"][j]=sub(before["b0"][j],shift)
                expected["vext"][j]=sub(before["vext"][j],shift)
            expected["uchem"]=sub(before["uchem"],shift)
            for j in range(2): expected["ele_qsum"][j]=sub(before["ele_qsum"][j],mul(arg,run["ele_weights"][j]))
            expected["neutrality_state"]=False
        expected["uchem_sum"]=add(before["uchem_sum"],expected["uchem"])
        expected["uchem_sqr"]=add(before["uchem_sqr"],mul(expected["uchem"],expected["uchem"]))
        expected["uq_corr"]=add(before["uq_corr"],mul(expected["uchem"],expected["ele_qsum"][0]))
    assert after==expected, (run["case"],run["policy"],"correction state mismatch")
    assert run["returned_shift"]==ret
    for i in run["indices"]:
        if run["policy"]==0 or (run["policy"]==2 and not rational(expected["q"][i])):
            expected["q"][i]=add(expected["q"][i],EPS_WORD)
    assert final==expected, (run["case"],run["policy"],"reset state mismatch")
    s0=exact(before["q"]); sc=exact(after["q"]); sf=exact(final["q"])
    delta=sf-sc
    return {"case":run["case"],"policy":run["policy"],"post_enabled":run["post_enabled"],"correction_executed":executed,
            "electrodes":len(run["indices"]),"exact_before":record(s0),"exact_after_correction":record(sc),"exact_final":record(sf),
            "exact_reset_delta":record(delta),"delta_equals_n_epsilon":delta==len(run["indices"])*rational(EPS_WORD),
            "corrected_state_strict_threshold_pass":abs(sc)<rational(T_WORD),
            "final_state_strict_threshold_pass":abs(sf)<rational(T_WORD),
            "changed_by_reset":sum(a!=b for a,b in zip(after["q"],final["q"])),
            "reset_updates_noncharge_state":any(after[k]!=final[k] for k in after if k!="q")}

def main():
    # Known exact encodings, plus halfway-even and carry boundaries.
    checks=[("0000000000000001",F(1,1<<1074)),("3ff0000000000000",F(1)),("bff0000000000000",F(-1)),(EPS_WORD,F(1,1<<52)),
            ("0010000000000000",F(1,1<<1022)),("3ff0000000000000",F(1)+F(1,1<<53)),("3ff0000000000002",F(1)+F(3,1<<53))]
    for word,val in checks: assert rounded(val)==word
    for word in ["0000000000000001","000fffffffffffff","0010000000000000",EPS_WORD,T_WORD,"7fefffffffffffff","bff0000000000000"]:
        assert rounded(rational(word))==word
    fix=fixtures()
    data=[]
    for level in ["0","2"]: data.append(json.loads((ROOT/("native-o"+level+".stdout")).read_bytes()))
    assert data[0]==data[1], "Optimization levels differ"
    assert len(data[0]["runs"])==len(fix)*3
    assert {(r["case"],r["policy"]) for r in data[0]["runs"]}=={(c,p) for c in fix for p in range(3)}
    rows=[check_run(r,fix[r["case"]]) for r in data[0]["runs"]]
    altered=copy.deepcopy(data[0]["runs"][0]); altered["after_reset"]["q"][0]="3ff0000000000000"
    try: check_run(altered,fix[altered["case"]])
    except AssertionError: mutation_rejected=True
    else: raise AssertionError("Oracle did not reject deliberately mutated output")
    report={"status":"PASS_EXTRACTED_NATIVE_TRANSITIONS", "created_utc":datetime.now(timezone.utc).isoformat(),
            "native_optimization_levels_bitwise_identical":True,"independent_rounding_oracle":True,"deliberate_output_mutation_rejected":mutation_rejected,
            "distinct_fixtures":len(fix),"control_transitions_per_build":len(rows),"rows":rows,
            "scope":"Exact extracted function bodies compiled with strict binary64 semantics; not native full solver, MPI or MD. Example correction weights and capacitance are artificial; no physical consequence established.",
            "input_sha256":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ["fixtures.txt","harness.cpp","extracted_functions.inc","native-o0.stdout","native-o2.stdout"]}}
    with (ROOT/"RESULTS.json").open("x",encoding="utf-8") as f: json.dump(report,f,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k not in ("rows","input_sha256")}))
    for r in rows:
        if r["policy"]==0: print(json.dumps({k:r[k] for k in ["case","correction_executed","electrodes","exact_reset_delta","final_state_strict_threshold_pass","delta_equals_n_epsilon"]}))

if __name__=="__main__": main()
