"""Independent read-only partition evidence audit; no PyMETIS or solver calls."""
import argparse,hashlib,importlib.util,json,math
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
REMOTE='/home/ubuntu/qeq-standard-partition-screen-20260910-v2'
PACKAGE={'bytes':2776296,'sha256':'2c68e9bf8bd1a81d4b2c0704f874a887187e3d9db65519cebf372c03cc75d3da'}
PINS={'graph-manifest.json':'0d40a809293d9a0a862dfd3bcbedaf6eed6ae76eeeb7c7090efc1bff0836e2e0',
      'graph.npz':'926e168e53080e1e448683dedae9365efeb239952ac65848c4b0b1cceca3fefa',
      'partition_case.py':'d8f46429a4ae953eaf6885e64000783cc45d57f672f6d5255f9fce3e7826bf15',
      'partition_common.py':'8c958b0f5a54ed712da3893ee9a95a6f288183a3139e9403d07af5cf1ea771ea',
      'remote_runner.py':'384f8ac850c8db35d520ea0ca938de6550ca8bd9652190f83cbb8b6eaf4e4b8a',
      'software-manifest.json':'38afeaed41a7885a78075773c289543fc7c39b5348290afab0f16464cbbba983',
      'pymetis-2025.2.2-cp311-cp311-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl':'8b283cfc1e45bd5ec237d0db9bce72f05ed54556ef3a7b13f7f642287d22cb48'}
CASES=[dict(case_id=f'{f}_seed{s}',family=f,seed=s,objective='VOL' if f=='unweighted_vol' else 'CUT',weighted=f=='strength_cut') for f in ('unweighted_cut','unweighted_vol','strength_cut') for s in (0,1)]
OPTIONS=dict(ncuts=1,niter=10,ufactor=1,numbering=0,contig=0,minconn=0)
OPTION_INDEX=dict(PTYPE=0,OBJTYPE=1,CTYPE=2,IPTYPE=3,RTYPE=4,DBGLVL=5,NITER=6,NCUTS=7,SEED=8,NO2HOP=9,MINCONN=10,CONTIG=11,COMPRESS=12,CCORDER=13,PFACTOR=14,NSEPS=15,UFACTOR=16,NUMBERING=17,HELP=18,TPWGTS=19,NCOMMON=20,NOOUTPUT=21,BALANCE=22,GTYPE=23,UBVEC=24)
PUBLIC=['nparts','adjacency','xadj','adjncy','vweights','eweights','tpwgts','recursive','contiguous','options','warn_on_copies']

def require(ok,msg):
    if not bool(ok):raise ValueError(msg)

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def array_sha(a):return hashlib.sha256(np.ascontiguousarray(a).view('u1')).hexdigest()

def common_helpers():
    p=ROOT.parent/'water_spmv_v1/review/audit_actual.py'
    require(sha(p)=='fa654bc1341e8a982d07e3b39d39534d41be34c6b089c4237b6398e1728e7d37','Read-only custody helper')
    s=importlib.util.spec_from_file_location('partition_custody',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def tiny_graph():
    edges=[(0,1),(1,2),(0,2),(3,4),(4,5),(3,5),(0,3),(1,3)]
    pairs=sorted((i,j,7 if i//3==j//3 else 1) for a,b in edges for i,j in ((a,b),(b,a)))
    row=np.array([x[0] for x in pairs],dtype='<i8')
    return dict(xadj=np.r_[np.int64(0),np.cumsum(np.bincount(row,minlength=6),dtype='<i8')],
                adjncy=np.array([x[1] for x in pairs],dtype='<i8'),eweights_strength=np.array([x[2] for x in pairs],dtype='<i8'),
                vweights=np.ones(6,dtype='<i8'),vsize=np.ones(6,dtype='<i8'),tpwgts=np.full(2,.5,dtype='<f8'))

def metrics(g,labels,k):
    n=len(g['xadj'])-1
    require(labels.shape==(n,) and labels.dtype.kind in 'iu','Original integer label ABI')
    require(np.all((labels>=0)&(labels<k)),'Original label range')
    counts=np.bincount(labels.astype('i8'),minlength=k)
    rows=np.repeat(np.arange(n,dtype='i8'),np.diff(g['xadj']));columns=g['adjncy']
    crossing=labels[rows]!=labels[columns]
    source=rows[crossing];dest=columns[crossing]
    cut=int(np.count_nonzero(crossing));weighted=int(g['eweights_strength'][crossing].sum(dtype='i8'))
    require(cut%2==0 and weighted%2==0,'Undirected cut parity')
    # Each key represents one vertex value copied to one foreign owner.
    outgoing=np.unique(source*k+labels[dest]);incoming=np.unique(labels[source]*n+dest)
    require(len(outgoing)==len(incoming),'Independent outgoing/inbound volume conservation')
    inbound_counts=np.bincount(incoming//n,minlength=k)
    return dict(status='CARDINALITY_ELIGIBLE' if np.all(counts==3) else 'CARDINALITY_INELIGIBLE',
                cardinalities=counts.tolist(),minimum_cardinality=int(counts.min()),maximum_cardinality=int(counts.max()),
                unweighted_cut=cut//2,strength_weighted_cut=weighted//2,unit_volume=len(outgoing),
                aggregate_unique_halo=len(incoming),maximum_partition_halo=int(inbound_counts.max()))

def check_options(record,case):
    expected=dict(OPTIONS,seed=case['seed'],objtype=1 if case['objective']=='VOL' else 0)
    require(record['requested']==expected,'Exact requested option set')
    raw=[-1]*40
    for key,value in expected.items():raw[OPTION_INDEX[key.upper()]]=value
    require(record['raw_options']==raw,'Exact raw options and untouched default sentinels')
    require(record['raw_named_options']=={name:raw[i] for name,i in OPTION_INDEX.items()},'Named/raw option reconciliation')
    effective=dict(OPTIONS,seed=case['seed'],objtype=case['objective'],optype='KMETIS',iptype='METISRB',rtype='GREEDY',ctype='SHEM',no2hop=0,dbglvl=0,ncon=1,tpwgts='equal real_t(1/nparts)',vsize='all ones from null vsize',ubfactor_expression='real_t(1+ufactor/1000)+real_t(0.0000499)')
    require(record['effective_kway_controls']==effective,'Tagged k-way interpretation')
    require(record['effective_source']=='https://raw.githubusercontent.com/inducer/pymetis/v2025.2.2/src/metis/libmetis/options.c' and record['unit_vsize_source']=='https://raw.githubusercontent.com/inducer/pymetis/v2025.2.2/src/metis/libmetis/graph.c','Primary-source interpretation pointers')
    return raw

def check_case(path,g,case,k,limit,common):
    intent=common.small_json(path/'intent.json');result=common.small_json(path/'result.json')
    require(intent['case']==result['case']==case and intent['nparts']==k and intent['rows_per_part']==3,'Fixed case identity')
    require(intent['source_case_budget_seconds']==limit,'Fixed case duration contract')
    require(intent['graph_array_sha256']=={key:array_sha(a) for key,a in g.items()},'Exact graph arrays at invocation')
    require(intent['script_sha256']==PINS['partition_case.py'] and intent['common_sha256']==PINS['partition_common.py'],'Executed script identities')
    options=check_options(intent['options'],case)
    require(result['metis_calls']==1 and result['input_arrays_unchanged'] is True and result['native_arrays_unchanged'] is True and result['options_after']==options,'Single call and mutation receipts')
    require(result['warnings']==[] and 'error' not in result and 'mutation_error' not in result,'No API/case failure')
    require(0<=result['metis_seconds']<=limit and result['operation_seconds']>=result['metis_seconds'],'Native/internal duration relationship')
    entry=result['original_labels'];require(entry['file']=='original_labels.npz','Preserved original label filename')
    require(common.identity(path/entry['file'])=={x:entry[x] for x in ('bytes','sha256')},'Original label custody')
    with np.load(path/entry['file'],allow_pickle=False) as z:
        require(z.files==['labels'],'Original label array inventory');labels=z['labels'].copy()
    require(entry['shape']==list(labels.shape) and entry['dtype']==labels.dtype.str,'Original labels ABI receipt')
    independent=metrics(g,labels,k)
    objective=independent['unit_volume'] if case['objective']=='VOL' else independent['strength_weighted_cut' if case['weighted'] else 'unweighted_cut']
    require(result['metrics']==independent,'Independent all objective/cardinality metrics')
    require(type(result['returned_objective']) is int and result['returned_objective']==objective==result['recomputed_objective'] and result['objective_match'] is True,'Returned/recomputed objective')
    status='PASS_PARTITION_CASE' if independent['status']=='CARDINALITY_ELIGIBLE' else 'CARDINALITY_INELIGIBLE'
    require(result['status']==status,'Preserved eligibility, no repair')
    require({p.name for p in path.iterdir() if p.is_file()}=={'intent.json','result.json','original_labels.npz'},'Exact per-call file inventory')
    return dict(case_id=case['case_id'],status=status,labels_sha256=entry['sha256'],metrics=independent,
                returned_objective=objective,metis_seconds=result['metis_seconds'],operation_seconds=result['operation_seconds']),result

def check_environment(env,software):
    require(env['python'].startswith('3.11.') and env['machine']=='x86_64','Observed interpreter/machine')
    require(env['libc'][0]=='glibc' and tuple(map(int,env['libc'][1].split('.')[:2]))>=(2,28),'Observed libc ABI')
    require(env['software_manifest_sha256']==PINS['software-manifest.json'] and env['wheel_sha256']==software['wheel']['sha256'],'Observed software pins')
    require(env['isolated_root']==REMOTE+'/deps' and env['package_path']==REMOTE+'/deps/pymetis/__init__.py','Isolated imported Python origin')
    extension=env['extension_path'];require(extension.startswith(REMOTE+'/deps/'),'Isolated extension origin')
    require(extension[len(REMOTE+'/deps/'):] in software['files'],'Authenticated extension member')
    api=env['api']
    require(api['version']=='2025.2.2' and api['signature_parameters']==PUBLIC and api['default_raw_options']==[-1]*40,'Observed native API/default contract')
    require((api['idx_dtype'],api['idx_bits']) in (('<i4',32),('<i8',64)),'Native integer ABI')
    require(tuple(map(int,env['typing_extensions']['version'].split('.')[:2]))>=(4,5) and len(env['typing_extensions']['sha256'])==64,'Observed external typing helper metadata')

def check_process(p,args,limit):
    require(p['status']=='PASS_PROCESS' and p['args']==[str(x) for x in args] and p['limit_seconds']==limit and p['returncode']==0,'Exact process invocation and clean exit')
    require(not any(p[k] for k in ('timeout','memory_limit','output_limit','monitor_error','termination_error','owned_descendants_after_exit')),'No watchdog/monitor/descendant failure')
    require(math.isfinite(p['wall_seconds']) and 0<=p['wall_seconds']<=limit+45,'Bounded full process wall time')
    require(0<=p['peak_sampled_rss_bytes']<=2*1024**3 and 0<=p['peak_sampled_namespace_bytes']<=2*1024**3,'Sampled resource envelope')

def failure_receipts(operation,tiny,process,bootstrap):
    require(operation==dict(status='FAIL_TINY_QUALIFICATION',source_cases_started=0,
            source_case_wall_seconds=0.0,source_case_budget_seconds=900,local_solver_budget_remaining_seconds=900,cases=[]),'Exact stopped source-case ledger')
    require(set(tiny)=={'status','source_metis_calls','error','traceback'} and tiny['status']=='FAIL_PARTITION_PREFLIGHT' and tiny['source_metis_calls']==0,'Captured V2 preflight error schema')
    require(isinstance(tiny['error'],str) and tiny['error'] and isinstance(tiny['traceback'],str) and tiny['traceback'].startswith('Traceback (most recent call last):') and 'partition_case.py' in tiny['traceback'],'Preserved V2 error and traceback')
    require(process['status']=='FAIL_PROCESS' and process['returncode']==2 and process['limit_seconds']==30,'Normal failed tiny process')
    require(not any(process[k] for k in ('timeout','memory_limit','output_limit','monitor_error','termination_error','owned_descendants_after_exit')),'No infrastructure/cleanup error')
    require(bootstrap==dict(outer_timeout=False,forced_kill=False,returncode=0),'Clean runner termination')
    require(0<=process['wall_seconds']<30,'Bounded failed preflight duration')

def check_timeout(process,args):
    require(process['status']=='FAIL_PROCESS' and process['timeout'] is True and process['returncode']==143,'Captured cleanly terminated timeout')
    require(process['args']==[str(x) for x in args] and process['limit_seconds']==120,'Exact timeout invocation/bound')
    require(not any(process[k] for k in ('memory_limit','output_limit','monitor_error','termination_error','owned_descendants_after_exit')),'No non-timeout resource/cleanup failures')
    require(math.isfinite(process['wall_seconds']) and 120<=process['wall_seconds']<=165,'Bounded timeout reap window')
    require(0<=process['peak_sampled_rss_bytes']<=2*1024**3 and 0<=process['peak_sampled_namespace_bytes']<=2*1024**3,'Timeout sampled resource envelope')

def audit(evidence):
    c=common_helpers();require(c.identity(ROOT/'package-v1/package.tar.gz')==PACKAGE,'Package pin')
    require(sha(ROOT/'launch_partition.py')=='665e29b2a6e5f71d4ab98271f2f527bc194e752cceb7ea7bfb47be37fc473028','Launcher pin')
    pm=c.small_json(ROOT/'package-v1/manifest.json');files=pm['files']
    require(set(files)==set(PINS) and pm==c.small_json(evidence/'package_manifest.json'),'Complete packaged source inventory')
    c.verify_archive(ROOT/'package-v1/package.tar.gz',files,{'package_manifest.json':c.identity(evidence/'package_manifest.json')})
    for name,pin in PINS.items():require(files[name]['sha256']==pin and c.identity(evidence/name)==files[name],'Packaged source '+name)
    retrieval=c.small_json(evidence/'retrieval_manifest.json')
    for name,spec in retrieval.items():require(c.identity(c.local_path(evidence,name))==spec,'Retrieved identity '+name)
    require({p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}==set(retrieval)|{'retrieval_manifest.json'},'Exact returned inventory')
    c.verify_archive(ROOT/'launch-v1/returned.tar.gz',retrieval,{'retrieval_manifest.json':c.identity(evidence/'retrieval_manifest.json')})
    returned,omitted=c.verify_preserved_inventory(c.small_json(evidence/'preserved_inventory.json'),retrieval)
    require(c.small_json(ROOT/'launch-v1/status.json')['returncode']==0 and c.small_json(ROOT/'launch-v1/status.json')['timeout'] is False,'Retrieval completion')
    bootstrap=c.small_json(evidence/'bootstrap-runner-status.json')
    require(bootstrap==dict(outer_timeout=False,forced_kill=False,returncode=0),'Clean outer runner lifecycle')
    operation=c.small_json(evidence/'operation.json')
    report=dict(status='PASS_INDEPENDENT_PARTITION_FAILED_OPERATION_CUSTODY',operation=operation,package=PACKAGE,
                retrieved_files=len(retrieval),bounded_returned_bytes=returned,omitted_metadata_only=omitted,source_partitions_pass=False)
    require(operation['status']=='FAIL_SOURCE_CASE' and operation['source_cases_started']==3 and len(operation['cases'])==3,'Exact partial source operation')
    prior=ROOT.parent/'standard_partition_screen_v1/review/graph-source-audit-v1/result.json'
    require(sha(prior)=='0f248a50f704dd7a599217a9e197dcf034c0471232b09038ce00dd28d1bf772d','Independent H-to-graph audit pin')
    prior=c.small_json(prior)
    require(prior['status']=='PASS_INDEPENDENT_GRAPH_SOURCE_AUDIT' and prior['graph_sha256']==PINS['graph.npz'],'Independent graph/reference custody')
    manifest=c.small_json(evidence/'graph-manifest.json');require(manifest['cases']==CASES and manifest['options']==OPTIONS,'Frozen six-case ledger')
    with np.load(evidence/'graph.npz',allow_pickle=False) as z:g={k:z[k].copy() for k in z.files}
    software=c.small_json(evidence/'software-manifest.json')
    dependency=c.small_json(evidence/'dependency-inventory.json')
    require(dependency['files']==software['files'] and dependency['wheel']==software['wheel'],'Extracted dependency inventory')
    for name,spec in software['files'].items():require(c.identity(evidence/'deps'/name)==spec,'Extracted dependency identity')
    require({p.relative_to(evidence/'deps').as_posix() for p in (evidence/'deps').rglob('*') if p.is_file()}==set(software['files']),'No modified/additional dependency bytes')
    resource=c.small_json(evidence/'resource-preflight.json')
    require(resource['memory_bytes']['MemAvailable']>=2*1024**3 and resource['disk_free_bytes']>=2*1024**3,'Launch headroom')
    base=[c.SDK+'/cs_python','-B',REMOTE+'/partition_case.py','--software-manifest',REMOTE+'/software-manifest.json']
    tiny_process=c.small_json(evidence/'logs/tiny-qualification.status.json')
    check_process(tiny_process,base+['--tiny-qualification','--output',REMOTE+'/tiny-output'],30)
    tiny=c.small_json(evidence/'tiny-output/result.json');tiny_g=tiny_graph();tiny_results=[]
    require(tiny['status']=='PASS_TINY_QUALIFICATION' and tiny['tiny_metis_calls']==3 and tiny['source_metis_calls']==0 and len(tiny['cases'])==3,'Three fixed tiny calls only')
    env=c.small_json(evidence/'tiny-output/software-qualification.json');check_environment(env,software)
    require(tiny['api']==env['api'],'Tiny API receipt')
    for i,case in enumerate((CASES[0],CASES[2],CASES[4])):
        r,raw=check_case(evidence/'tiny-output'/case['case_id'],tiny_g,case,2,30,c)
        require(raw==tiny['cases'][i] and r['status']=='PASS_PARTITION_CASE','Tiny case receipt');tiny_results.append(r)
    require(operation['source_case_budget_seconds']==900,'Fixed shared source budget')
    cases=[];elapsed=0.0
    for i,case in enumerate(CASES[:2]):
        name=case['case_id'];path=evidence/'case-output'/name
        env_case=c.small_json(path/'software-qualification.json');check_environment(env_case,software)
        require(env_case==env,'One fixed observed software environment')
        process=c.small_json(evidence/f'logs/{name}.status.json')
        args=base+['--manifest',REMOTE+'/graph-manifest.json','--graph',REMOTE+'/graph.npz','--case-id',name,'--output',REMOTE+'/case-output/'+name]
        check_process(process,args,120)
        require(elapsed+120<=900,'Shared budget pre-case gate');elapsed+=process['wall_seconds']
        r,raw=check_case(path/'case',g,case,1000,120,c)
        top=c.small_json(path/'result.json')
        expected=dict(raw,source_metis_calls=1,case_directory='case',graph_manifest_sha256=PINS['graph-manifest.json'],graph_sha256=PINS['graph.npz'],
                      shared_budget=dict(source_case_operation_seconds=raw['operation_seconds'],combined_limit_seconds=900,enforcement='Parent ledger adds all partition and later local solver case durations; this process grants no separate900s budget'))
        expected['original_labels']=dict(expected['original_labels'],file='case/original_labels.npz')
        require(top==expected,'Top-level case receipt and shared-budget scope')
        require(operation['cases'][i]==dict(case_id=name,process=process,status=r['status']),'Ordered parent case receipt')
        require(process['wall_seconds']>=r['operation_seconds'],'Full subprocess duration includes native-call accounting')
        r['process_wall_seconds']=process['wall_seconds'];cases.append(r)
    timeout_case=CASES[2];name=timeout_case['case_id'];path=evidence/'case-output'/name
    env_timeout=c.small_json(path/'software-qualification.json');check_environment(env_timeout,software)
    require(env_timeout==env,'Timeout case authenticated API/environment before intent')
    process=c.small_json(evidence/f'logs/{name}.status.json')
    args=base+['--manifest',REMOTE+'/graph-manifest.json','--graph',REMOTE+'/graph.npz','--case-id',name,'--output',REMOTE+'/case-output/'+name]
    check_timeout(process,args)
    require(operation['cases'][2]==dict(case_id=name,process=process),'Ordered timeout receipt without invented result status')
    intent=c.small_json(path/'case/intent.json')
    require(intent['case']==timeout_case and intent['nparts']==1000 and intent['rows_per_part']==3 and intent['source_case_budget_seconds']==120,'Timeout intent contract')
    check_options(intent['options'],timeout_case)
    require(intent['script_sha256']==PINS['partition_case.py'] and intent['common_sha256']==PINS['partition_common.py'],'Timeout source identity')
    require(intent['graph_array_sha256']=={key:array_sha(a) for key,a in g.items()},'Timeout exact graph input intent')
    require({p.relative_to(path).as_posix() for p in path.rglob('*') if p.is_file()}=={'software-qualification.json','case/intent.json'},'Timeout no returned labels/result')
    require({p.name for p in (evidence/'case-output').iterdir()}=={case['case_id'] for case in CASES[:3]},'Only three source case directories')
    expected_logs={name+'.'+suffix for name in ['tiny-qualification']+[case['case_id'] for case in CASES[:3]] for suffix in ('stdout','stderr','status.json')}
    require({p.name for p in (evidence/'logs').iterdir()}==expected_logs,'No process log for unrun cases')
    elapsed+=process['wall_seconds']
    require(operation['source_case_wall_seconds']==elapsed and operation['local_solver_budget_remaining_seconds']==max(0,900-elapsed),'One partial shared900-second ledger')
    with np.load(evidence/'case-output/unweighted_cut_seed0/case/original_labels.npz',allow_pickle=False) as z:l0=z['labels'].copy()
    with np.load(evidence/'case-output/unweighted_cut_seed1/case/original_labels.npz',allow_pickle=False) as z:l1=z['labels'].copy()
    histogram={str(v):int(n) for v,n in zip(*np.unique(np.bincount(l0,minlength=1000),return_counts=True))}
    require(histogram=={'0':65,'3':740,'4':195},'Actual CUT cardinality histogram')
    require(np.array_equal(l0,l1),'Observed two CUT label arrays identical')
    report.update(status='PASS_INDEPENDENT_PARTIAL_PARTITION_OPERATION_AUDIT',source_partitions_pass=False,
                  tiny=tiny_results,completed_cases=cases,source_processes_started=3,completed_source_metis_calls=2,
                  timeout_case=dict(case=timeout_case,process=process,returned_labels=False,returned_objective=None,
                     native_call_completion=None,scope='Intent precedes the one native call; no captured native return or labels. Exact interrupt location is not observed.'),
                  tiny_metis_calls=3,eligible_completed_cases=sum(x['status']=='PASS_PARTITION_CASE' for x in cases),
                  cut_cardinality_histogram=histogram,cut_label_bitwise_equal=True,
                  source_case_wall_seconds=elapsed,remaining_local_solver_seconds=900-elapsed,environment=env,
                  unrun_case_ids=[case['case_id'] for case in CASES[3:]],
                  caveats=['CUT labels are valid graph partitions but fail the exact-three-members-per-part solver eligibility rule; no repair was authorized.',
                           'VOL seed0 did not return within the fixed120-second subprocess allowance; this does not establish general METIS or VOL failure.',
                           'The remaining three cases were not started after timeout. They are missing evidence, not negative outcomes.',
                           'Only two source objectives and original label sets completed. No numerical convergence/device comparison was performed.',
                           'Counts use the exact frozen integer graph. Mesh latency, physical chemistry and general workload conclusions are unresolved.',
                           'External typing hash and excluded hashes are remote metadata; tmp is outside the preserved inventory.',
                           'Sampled memory/output are not hard quotas. Full child wall times, including timeout, charge the common budget.'])
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture-complete',required=True,action='store_true');p.parse_args()
    evidence=ROOT/'device-evidence-v1';require((evidence/'retrieval_manifest.json').exists(),'Parent-confirmed complete capture required')
    out=HERE/'actual-partial-audit-v1';out.mkdir(exist_ok=False);result={'status':'FAIL_INDEPENDENT_PARTITION_AUDIT'}
    try:result.update(audit(evidence))
    except Exception as exc:result['error']=repr(exc)
    result['audit_sha256']=sha(Path(__file__))
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return 0 if result['status'].startswith('PASS') else 2

if __name__=='__main__':raise SystemExit(main())
