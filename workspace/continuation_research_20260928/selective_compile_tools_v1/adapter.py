"""Two predeclared CHO105 accumulation policies; one compile per namespace.

Compiler-only transport. Root owns all actual prepare/dispatch/custody actions.
Both policy manifests must be frozen before either native outcome is viewed.
"""
import hashlib
from pathlib import Path

_BASE = Path(__file__).resolve().parents[2]/'continuation_research_20260926/sdk_bridge_compile_tools_v2/adapter.py'
_PIN = 'b241e5207e80e50e709ed4984d058c7a4916c2cb862bcef03d0dfa2d9d7c04d1'
# Filled only from the independently reviewed paired derivation before prepare.
CANDIDATE_PINS = {
    0:'41a74ad6e31f2936263ad69838aec0be3c266dbb1afa3f095031bc374c3d1f33',
    1:'fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18',
}
POLICY_NAMES = {0: 'allcomp', 1: 'selective'}
SOURCE_SCHEMA = 'cho105-sdk-resident-accumulation-policy-source-v1'
WHOLE_RESERVATION_SECONDS = 2400


def adapted_source():
    raw = _BASE.read_bytes()
    if _BASE.is_symlink() or hashlib.sha256(raw).hexdigest() != _PIN:
        raise ValueError('Preserved compile adapter changed')
    code = raw.decode().split("\nif __name__=='__main__':", 1)[0]
    edits = [
        ("POLICY='prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1'",
         "POLICY='cho105-sdk-resident-accumulation-policy-compile-only-v1'"),
        ("c=load('sdk_bridge_base_control',BASE/'control.py')",
         "c=load('selective_compile_control_0928',HERE/'control.py')"),
        ("controller=c.ident(c.regular(BASE/'control.py'))",
         "controller=c.ident(c.regular(HERE/'control.py'))"),
        ("fixture_input_sha256=INPUT_SHA,execution_policy=POLICY,fault_model=FAULT,",
         "runtime_inputs_packaged=False,accumulation_policy=ACTIVE_POLICY,execution_policy=POLICY,fault_model=FAULT,"),
        ("m['fixture_input_sha256']==INPUT_SHA",
         "m['runtime_inputs_packaged'] is False and type(m['accumulation_policy']) is int and m['accumulation_policy']==ACTIVE_POLICY and all(type(v) is int for v in m['params'].values()) and m['candidate_manifest_sha256']==CANDIDATE_PINS[ACTIVE_POLICY]"),
        ("namespace='/home/ubuntu/qeq-sdkbridge3000-20260926-compile-'+version",
         "namespace='/home/ubuntu/qeq-cho105policy-'+POLICY_NAMES[ACTIVE_POLICY]+'-20260928-compile-'+version"),
        ("job='qeq-sdkbridge3000-compile-'+version+'-20260926'",
         "job='qeq-cho105policy-'+POLICY_NAMES[ACTIVE_POLICY]+'-compile-'+version+'-20260928'"),
        ("c.need(re.fullmatch('/home/ubuntu/qeq-sdkbridge3000-20260926-compile-v[1-9][0-9]*',m['namespace']),",
         "c.need(m['namespace']=='/home/ubuntu/qeq-cho105policy-'+POLICY_NAMES[ACTIVE_POLICY]+'-20260928-compile-v1',"),
        ("c.need(re.fullmatch(r'v[1-9][0-9]*',version),'Fresh named version')",
         "c.need(version=='v1','One fresh namespace per frozen policy')"),
        ("schema='operator3000-compile-v1'", "schema='cho105-policy-compile-v1'"),
        ("boot=c.regular(BASE/'bootstrap.py').decode()", "boot=bounded_bootstrap(c)"),
    ]
    for old, new in edits:
        if code.count(old) != 1:
            raise ValueError('Unique policy compile adaptation: '+old)
        code = code.replace(old, new, 1)
    return code


exec(compile(adapted_source(), str(_BASE)+'::cho105-policy', 'exec'), globals())
ACTIVE_POLICY = None


def configure(policy):
    global ACTIVE_POLICY, PARAMS
    if type(policy) is not int or policy not in (0, 1):
        raise ValueError('Explicit typed expected policy')
    if set(CANDIDATE_PINS) != {0, 1} or not all(re.fullmatch('[0-9a-f]{64}', v) for v in CANDIDATE_PINS.values()):
        raise ValueError('Both paired manifests must be frozen before preparation')
    ACTIVE_POLICY = policy
    PARAMS = dict(nrows=105,ncols=105,pcols=5,prows=7,max_local_nnz=294,
                  max_local_nnz_cols=21,max_local_nnz_rows=15,local_vec_sz=3,
                  local_out_vec_sz=3,y_pad_start_row_idx=15,accumulation_policy=policy)


def bounded_bootstrap(c):
    raw = c.regular(BASE/'bootstrap.py')
    c.need(c.ident(raw)['sha256']==PINS['bootstrap.py'], 'Exact inherited bootstrap')
    code = raw.decode()
    code = replace_once(code,
        "time.time()+1680<manifest['deadline_epoch'],'Compilation and publication fit deadline'",
        "time.time()+2400<manifest['deadline_epoch'],'Whole compile/retrieval/ACK reservation fits deadline'")
    code = replace_once(code, 'signal.setitimer(signal.ITIMER_REAL,remaining)',
                        'signal.setitimer(signal.ITIMER_REAL,min(120,remaining))')
    compile(code, 'policy-bounded-publication-bootstrap', 'exec')
    return code


def remote_source(c):
    c.need(ACTIVE_POLICY in (0,1), 'Configured policy before compiler rendering')
    code = c.regular(BASE/'remote_compile.py').decode()
    edits = [
        ("m['schema']=='operator3000-compile-v1'", "m['schema']=='cho105-policy-compile-v1'"),
        ("m['params']==dict(pcols=40,prows=25)", "m['params']=="+repr(PARAMS)),
        ("candidate['params']==m['params'] and candidate['arm']==m['arm']",
         "candidate['compiler_params']==m['params'] and candidate['schema']=='"+SOURCE_SCHEMA+"' and candidate['abi']==30 and candidate['policy_id']==m['accumulation_policy']=="+str(ACTIVE_POLICY)+" and m['arm']=='sdk'"),
        ("'--params=pcols:40,prows:25'", "'--params='+','.join(str(k)+':'+str(v) for k,v in m['params'].items())"),
        ("'--fabric-dims=47,27'", "'--fabric-dims=12,9'"),
        ('fabric_width=47,offset_x=4,offset_y=1', 'fabric_width=12,offset_x=4,offset_y=1'),
        ("1<=memory['stored_compute_images']<=1000", "memory['stored_compute_images']==35"),
    ]
    for old,new in edits: code=replace_once(code,old,new)
    compile(code, 'policy-compile-only-supervisor', 'exec')
    return code.encode()


def validate_candidate(c, candidate):
    c.need(ACTIVE_POLICY in (0,1), 'Configured policy before source admission')
    raw = c.regular(candidate/'manifest.json'); cm=json.loads(raw)
    c.need(c.ident(raw)['sha256']==CANDIDATE_PINS[ACTIVE_POLICY], 'Exact reviewed paired manifest')
    c.need(cm['schema']==SOURCE_SCHEMA and cm['abi']==30 and type(cm['policy_id']) is int and
           cm['policy_id']==ACTIVE_POLICY and cm['compiler_params']==PARAMS and
           all(type(v) is int for v in cm['compiler_params'].values()),
           'Exact policy ABI and compile parameters')
    c.need(cm['policy_name']=={0:'all-compensated',1:'ordinary-Hp-accurate-Hq'}[ACTIVE_POLICY], 'Policy name')
    c.need(cm['compiled_fit'] is False and cm['runtime_qualified'] is False and
           cm['publication_claim'] is False and cm['initial_q']=='zero' and
           cm['reference_q_input'] is False and cm['inactive_atom_padding']==0 and
           cm['max_updates']==200 and cm['max_h']==400 and cm['checkpoint_period']==16 and
           cm['online_tolerance']==5e-7 and cm['neutrality_tolerance']==2.0**-24,
           'Unchanged cold method and numerical requirements')
    c.need(cm['artifacts']['inputs.npz']['sha256']=='534657e20365a02057b3b3a18b849e06a46bde8afee3d77df2d98e1e7255f453' and
           cm['artifacts']['matrix-arrays.npz']['sha256']=='b5e81a785530760bdb346fcf9e062633a77f239e423069b57a617ea2758b3e10',
           'Same immutable method inputs and operator; not packaged')
    names=set(cm['sources'])
    c.need(len(names)==44 and {'kernel.csl','layout.csl','hypersparse_spmv/pe.csl'}<=names and
           {'matrix/pe_%04d.csl'%o for o in range(35)}<=names, 'All35 closed matrix owners')
    actual={p.relative_to(candidate/'source').as_posix() for p in (candidate/'source').rglob('*') if p.is_file()}
    c.need(actual==names,'Closed source inventory')
    files={'candidate-manifest.json':raw,'remote_compile.py':remote_source(c)}
    for name,pin in cm['sources'].items():
        c.safe(name);data=c.regular(candidate/'source'/name)
        c.need(c.ident(data)==pin,'Exact paired source '+name);files['source/'+name]=data
    return cm,raw,files


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','launch','progress','collect','acknowledge','verify-ack'])
    p.add_argument('--candidate',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--accumulation-policy',type=int,choices=(0,1),required=True)
    args=p.parse_args();configure(args.accumulation_policy);c,a=dependencies()
    if args.action=='prepare': result=prepare(c,args.candidate,args.output,'v1')
    else:
        prepared(c,args.output)
        if args.action=='launch':
            c.need(time.time()+WHOLE_RESERVATION_SECONDS<c.DEADLINE,'Whole policy compile/retrieval/ACK reservation fits')
            result=c.launch(args.output)
        elif args.action in ('progress','collect'): result=c.collect(args.output,args.action=='progress')
        else: result=acknowledge(c,a,args.output,args.action=='verify-ack')
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('FAIL_CLOSED: '+repr(exc),file=sys.stderr);sys.exit(2)
