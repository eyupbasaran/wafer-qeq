"""Fresh mechanical integration copy and explicitly delimited audit interventions."""
import difflib
import hashlib
import json
from pathlib import Path
import re
import shutil

ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'conp_lammps_native_20261002_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace_once(s,old,new):
    assert s.count(old)==1,old[:100]
    return s.replace(old,new,1)
def main():
    assert not (ROOT/'integrated').exists()
    baseline=json.loads((OLD/'preserved-builds/repaired-expression-v1/source-manifest.json').read_text())
    for rec in baseline['files']:assert sha(OLD/'integrated'/rec['file'])==rec['sha256']
    shutil.copytree(OLD/'integrated',ROOT/'integrated')
    for name in ['CMakeLists.txt','zig-cxx.cmd','zig-cc.cmd','zig-ar.cmd','zig-ranlib.cmd','blas-import.lib','blas.def','static_case_v2.in','guard.py']:
        shutil.copy2(OLD/name,ROOT/name)
    dll=next(OLD.glob('libscipy_openblas-*.dll'));shutil.copy2(dll,ROOT/dll.name)
    guard=(ROOT/'guard.py').read_text()
    guard=replace_once(guard,"2026-10-02T03:00:00+00:00","2026-10-02T04:00:00+00:00")
    guard=replace_once(guard,'def run(name,args,seconds,cwd=ROOT):','def run(name,args,seconds,cwd=ROOT,extra_env=None):')
    anchor="    job=K.CreateJobObjectW(None,None);assert job,C.get_last_error()"
    guard=replace_once(guard,anchor,"    if extra_env:\n        assert set(extra_env)<= {'CONP_AUDIT_SCALE_LOG2','CONP_AUDIT_RAW_RMS'}\n        env.update(extra_env)\n"+anchor)
    (ROOT/'guard.py').write_text(guard,encoding='utf-8')
    src=ROOT/'integrated/src/fix_conp_ME.cpp';before=src.read_text();after=before
    sig='void FixConpGA::update_charge_pcg()';start=after.index(sig);end=start+re.search(r'^}[^\n]*\n',after[start:],re.M).end()
    f=after[start:end]
    f=replace_once(f,'  FUNC_MACRO(0)\n','''  FUNC_MACRO(0)
  static unsigned audit_call_counter = 0;
  const unsigned audit_call = ++audit_call_counter;
  const char* audit_raw_env = getenv("CONP_AUDIT_RAW_RMS");
  const bool audit_raw = audit_raw_env && strcmp(audit_raw_env,"1")==0;
  int audit_h_products=0;
''')
    f=replace_once(f,'  neighbor->ago      = 0; // Set to re-check the atom charge quantity', '''  if(me==0) {
    printf("AUDIT_BEGIN %u %d %d\\n",audit_call,localGA_num,int(audit_raw));
    for(int ai=0;ai<localGA_num;++ai) printf("AUDIT_INITIAL %u %d %a %a\\n",audit_call,localGA_tag[ai],q_store_arr[GA_seq_arr[ai]],res_localGA[ai]);
  }
  neighbor->ago      = 0; // Set to re-check the atom charge quantity''')
    f=replace_once(f,'    electro->compute_GAtoGA();','    ++audit_h_products;\n    electro->compute_GAtoGA();')
    f=replace_once(f,'''    if (tol_style == TOL::RES) {
      if (fabs(next_resnorm_total) < totalGA_num * tolerance) {''','''    double audit_rr_local=0, audit_rr=0;
    for(int ai=0;ai<localGA_num;++ai) audit_rr_local+=res_localGA[ai]*res_localGA[ai];
    MPI_Allreduce(&audit_rr_local,&audit_rr,1,MPI_DOUBLE,MPI_SUM,world);
    if(me==0) {
      printf("AUDIT_ITER %u %d %a %a %a\\n",audit_call,iter,next_resnorm_total,audit_rr,totalGA_num*tolerance);
      for(int ai=0;ai<localGA_num;++ai) printf("AUDIT_STATE %u %d %d %a %a\\n",audit_call,iter,localGA_tag[ai],q_store_arr[GA_seq_arr[ai]],res_localGA[ai]);
    }
    if (tol_style == TOL::RES) {
      if (fabs(audit_raw ? audit_rr : next_resnorm_total) < totalGA_num * tolerance) {''')
    f=replace_once(f,'  reset_nonzero();','''  reset_nonzero();
  if(me==0) {
    printf("AUDIT_END %u %d %d %a\\n",audit_call,curriter,audit_h_products,Uchem);
    for(int ai=0;ai<localGA_num;++ai) printf("AUDIT_FINAL %u %d %a\\n",audit_call,localGA_tag[ai],q[GA_seq_arr[ai]]);
    fflush(stdout);
  }''')
    after=after[:start]+f+after[end:]
    sig='void FixConpGA::pcg_Matrix_Residual(';start=after.index(sig);end=start+re.search(r'^}[^\n]*\n',after[start:],re.M).end()
    f=after[start:end]
    f=replace_once(f,'  if (me == work_me && DEBUG_LOG_LEVEL > 1) {','''  const char* scale_env=getenv("CONP_AUDIT_SCALE_LOG2");
  const int scale_log2=scale_env ? atoi(scale_env) : 0;
  if(scale_log2 != -16 && scale_log2 != -8 && scale_log2 != 0 && scale_log2 != 8 && scale_log2 != 16)
    error->all(FLERR,"Unregistered audit preconditioner scale");
  for(int ai=0;ai<localGA_num;++ai) z[ai]=ldexp(z[ai],scale_log2);
  if (me == work_me && DEBUG_LOG_LEVEL > 1) {''')
    after=after[:start]+f+after[end:]
    sig='void FixConpGA::pre_reverse(int eflag, int vflag)';start=after.index(sig);end=start+re.search(r'^}[^\n]*\n',after[start:],re.M).end()
    f=after[start:end]
    anchor='''      for (i = 0; i < localGA_num; ++i) {
        iseq     = GA_seq_arr[i];
        ecoul    = cl_atom[iseq] + kspace_eatom[iseq];'''
    f=replace_once(f,anchor,'''      if(me==0) {
        printf("AUDIT_CHECK %lld %d %a\\n",(long long)update->ntimestep,localGA_num,check_tol);
        for(int ai=0;ai<localGA_num;++ai) {
          int as=GA_seq_arr[ai];
          printf("AUDIT_POT %d %a %a %a\\n",localGA_tag[ai],q[as],cl_atom[as]+kspace_eatom[as],localGA_Vext[ai]);
        }
        fflush(stdout);
      }
'''+anchor)
    after=after[:start]+f+after[end:]
    src.write_text(after,encoding='utf-8')
    (ROOT/'instrumentation.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='qualified-repaired/fix_conp_ME.cpp',tofile='instrumented/fix_conp_ME.cpp')),encoding='utf-8')
    manifest={'base_source_sha256':hashlib.sha256(before.encode()).hexdigest(),'instrumented_source_sha256':sha(src),'protocol_sha256':sha(ROOT/'protocol.json'),'static_input_sha256':sha(ROOT/'static_case_v2.in'),
              'base_build_manifest_sha256':sha(OLD/'preserved-builds/repaired-expression-v1/source-manifest.json'),
              'changes':'Exactly the three delimited functions in instrumentation.patch. PCG qtmp expression repair already present in the qualified base. No stopping threshold weakened.',
              'source_files':[{ 'file':p.relative_to(ROOT/'integrated').as_posix(),'sha256':sha(p)} for p in sorted((ROOT/'integrated').rglob('*')) if p.is_file()]}
    (ROOT/'SOURCE_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in manifest.items() if k!='source_files'}))
if __name__=='__main__':main()
