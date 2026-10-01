"""One bounded public-source capture and local contract consistency check."""
from pathlib import Path
import hashlib,json,time,urllib.request
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
COMMIT='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf'
START=time.monotonic()
assert time.time()+1020 < 1790845200, 'Full capture/check/publication/closure bound must fit'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def guard():assert time.monotonic()-START<95,'Capture wall bound'
def anchors(text,needle):
    rows=[i for i,line in enumerate(text.splitlines(),1) if needle in line]
    assert rows,needle
    return rows
def function(text,signature):
    start=text.index(signature);opening=text.index('{',start);depth=1;i=opening+1
    while depth:
        depth+=(text[i]=='{')-(text[i]=='}');i+=1
    return dict(first_line=text.count('\n',0,start)+1,last_line=text.count('\n',0,i)+1,text=text[start:i])
def main():
    out=HERE/'upstream';out.mkdir();remote={}
    for name,path in [('fix_qeq_reaxff.cpp','src/REAXFF/fix_qeq_reaxff.cpp'),('LICENSE','LICENSE')]:
        guard();url='https://raw.githubusercontent.com/lammps/lammps/'+COMMIT+'/'+path
        with urllib.request.urlopen(url,timeout=30) as response:
            assert response.geturl()==url
            raw=response.read(2*1024*1024+1)
        assert 0<len(raw)<=2*1024*1024
        with (out/name).open('xb') as f:f.write(raw)
        remote[name]=dict(url=url,bytes=len(raw),sha256=sha(raw));guard()
    text=(out/'fix_qeq_reaxff.cpp').read_text()
    cg=function(text,'int FixQEqReaxFF::CG(double *b, double *x)')
    calc=function(text,'void FixQEqReaxFF::calculate_Q()')
    init=function(text,'void FixQEqReaxFF::init()')
    checks={
      'double_cg_arguments':'double *b, double *x' in cg['text'],
      'preconditioned_residual_stop':'sqrt(sig_new) / b_norm > tolerance' in cg['text'],
      'double_charge_pointer':'double *q = atom->q;' in calc['text'],
      'two_rhs_sums':'s_sum = parallel_vector_acc(s, nn);' in calc['text'] and 't_sum = parallel_vector_acc(t, nn);' in calc['text'],
      'ratio_and_charge_assembly':'u = s_sum / t_sum;' in calc['text'] and 'q[i] = s[i] - u * t[i];' in calc['text'],
      'initial_net_charge_warning':'fabs(qsum) > QSUMSMALL' in init['text'] and 'error->warning' in init['text'],
      'upstream_warning_constant':'static constexpr double QSUMSMALL = 0.00001;' in text,
      'no_project_fp32_scaled_gate_in_reviewed_functions':all('2**-24' not in f['text'] and 'float32' not in f['text'] for f in (cg,calc,init))}
    local_paths=['waferqeq-lammps-export/README.md','waferqeq-lammps-export/src/REAXFF/fix_qeq_reaxff_export.cpp','library_controls_20261001_v1/engines.py','matched_projected_controls_20261001_v1/engines.py','lattice_solver_integration_20261001_v1/engines.py','lattice_solver_integration_20261001_v1/PROTOCOL.md','lattice_solver_integration_20261001_v1/SUMMARY.json','lattice_solver_integration_20261001_v1/METHOD_COSTS.json','lattice_exact_filter_20261001_v1/candidate.py','lattice_exact_filter_20261001_v1/CORRECTNESS.md']
    local={p:dict(bytes=(ROOT/p).stat().st_size,sha256=sha((ROOT/p).read_bytes())) for p in local_paths}
    engine=(ROOT/local_paths[2]).read_text();gate=(ROOT/local_paths[4]).read_text()
    checks['custom_library_tolerance']=engine.count('rtol=1e-10')==2
    checks['custom_certificate_only_after_residual_pass']="self.policy=='certified' and c['eta']<=float(np.float32(5e-7))" in gate
    checks['custom_neutrality_threshold']='xi<=np.float32(2**-24)' in gate
    checks['qualified_filter_import']="ROOT/'lattice_exact_filter_20261001_v1/candidate.py'" in gate
    rows=json.loads((ROOT/local_paths[7]).read_bytes())['rows']
    assert len(rows)==25 and len({(r['case'],r['arm']) for r in rows})==25
    methods=[]
    for r in rows:
        assert r['legacy']['frames']==r['certified']['frames']
        assert r['ratio']==r['certified']['wall_ns']/r['legacy']['wall_ns']
        methods.append(dict(case=r['case'],method=r['arm'],frames=r['legacy']['frames'],legacy_ns=r['legacy']['wall_ns'],certified_ns=r['certified']['wall_ns'],ratio=r['ratio'],H_saved=r['legacy']['H']-r['certified']['H'],corrections_saved=r['legacy']['corrections']-r['certified']['corrections']))
    checks['complete_five_case_five_method_table']=sum(x['frames'] for x in methods)==420
    checks['same_observed_H_savings']=sum(x['H_saved'] for x in methods)==21
    assert all(checks.values()),checks
    for f in (cg,calc,init):f.pop('text')
    save(HERE/'SOURCE_CHECK.json',dict(status='PASS_SCOPED_SOURCE_AND_COST_CONSISTENCY',upstream_commit=COMMIT,upstream=remote,local=local,upstream_functions=dict(CG=cg,calculate_Q=calc,init=init),checks=checks,method_rows=methods,science_launched=False,new_H=0,VM_actions=0,posthoc=True,utc=datetime.now(timezone.utc).isoformat(),limitations=['Lexical source checks and full saved-table arithmetic only; not a formal proof or an upstream runtime test.','No certified strongest-method or replicated full-latency advantage is inferred from these single paired observations.']))
    print(json.dumps(dict(status='PASS_SCOPED_SOURCE_AND_COST_CONSISTENCY',checks=len(checks),methods=len(methods),H_saved=sum(x['H_saved'] for x in methods),functions=dict(CG=cg,calculate_Q=calc,init=init))))
if __name__=='__main__':main()
