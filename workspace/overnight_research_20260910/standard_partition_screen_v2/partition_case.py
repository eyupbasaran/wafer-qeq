"""One fixed CPU METIS case, or the three fixed tiny qualification calls.

The parent runner owns hard process/resource deadlines and the shared900s ledger.
No installer, network, compiler, SDK or numerical solver is used here.
"""
from pathlib import Path
import argparse,importlib,inspect,json,platform,sys,time,traceback,warnings
from importlib import metadata
import numpy as np
from partition_common import (CASES,OPTIONS,sha,array_sha,require,write_json,write_npz,
    load_graph,validate_graph,partition_metrics,expected_objective,int_scalar,tiny_graph)

SOFTWARE_SHA='38afeaed41a7885a78075773c289543fc7c39b5348290afab0f16464cbbba983'
WHEEL_SHA='8b283cfc1e45bd5ec237d0db9bce72f05ed54556ef3a7b13f7f642287d22cb48'
GRAPH_MANIFEST_SHA='0d40a809293d9a0a862dfd3bcbedaf6eed6ae76eeeb7c7090efc1bff0836e2e0'
GRAPH_SHA='926e168e53080e1e448683dedae9365efeb239952ac65848c4b0b1cceca3fefa'
PUBLIC_PARAMETERS=('nparts','adjacency','xadj','adjncy','vweights','eweights','tpwgts',
                   'recursive','contiguous','options','warn_on_copies')
UPSTREAM='https://raw.githubusercontent.com/inducer/pymetis/v2025.2.2/'

def qualify_api(pm):
    require(pm.version=='2025.2.2' and tuple(pm.version_tuple)==(2025,2,2),'Pinned PyMETIS version')
    require(tuple(inspect.signature(pm.part_graph).parameters)==PUBLIC_PARAMETERS,'Exact tagged part_graph API')
    require(callable(pm.CSRAdjacency) and callable(pm.zero_copy_dtype),'CSR/native dtype API')
    dtype=np.dtype(pm.zero_copy_dtype())
    require(dtype in (np.dtype('i4'),np.dtype('i8')) and dtype.isnative,'Native signed METIS integer width')
    default=pm.Options();raw=raw_options(default)
    try:default._get(40)
    except ValueError:pass
    except RuntimeError as exc:
        # The pinned wrapper.cpp Options.get throws an invalid_argument pointer.
        # pybind11 reports that exact out-of-range probe as an unknown exception.
        # Accept only this class/message here; all other calls remain strict.
        if type(exc) is not RuntimeError or str(exc)!='Caught an unknown exception!':raise
    else:raise ValueError('Pinned METIS option array length')
    require(raw==[-1]*40,'Pinned default option sentinel contract')
    return dict(version=pm.version,signature_parameters=list(PUBLIC_PARAMETERS),idx_dtype=dtype.str,
                idx_bits=dtype.itemsize*8,default_raw_options=raw,raw_default_meaning='-1 means METIS selects a default; it is not an effective numeric parameter')

def raw_options(options):
    # Tagged metis.h fixes METIS_NOPTIONS=40. Do not depend on the wrapper's
    # zero-argument _len method binding; _get bounds are checked in qualification.
    return [int_scalar(options._get(i),'Option value') for i in range(40)]

def verify_software(path):
    require(sha(path)==SOFTWARE_SHA,'Pinned software manifest')
    contract=json.loads(Path(path).read_bytes());root=(Path(path).parent/'deps').resolve()
    require(contract['status']=='PASS_WHEEL_RECORD_AND_IDENTITY' and contract['version']=='2025.2.2' and contract['wheel']['sha256']==WHEEL_SHA,'Software contract')
    require(list(sys.version_info[:2])==contract['expected_runtime']['python_major_minor'],'Python ABI')
    require(platform.machine()==contract['expected_runtime']['machine'],'Machine ABI')
    libc,version=platform.libc_ver()
    require(libc=='glibc' and tuple(map(int,version.split('.')[:2]))>=tuple(contract['expected_runtime']['minimum_glibc']),'glibc ABI')
    require(sys.dont_write_bytecode,'No bytecode writes in preserved dependency tree')
    require(root.is_dir(),'Isolated dependency root')
    for rel,spec in contract['files'].items():
        file=root/rel
        require(not file.is_symlink() and file.resolve().is_relative_to(root) and file.is_file(),'Dependency path '+rel)
        require(file.stat().st_size==spec['bytes'] and sha(file)==spec['sha256'],'Dependency bytes '+rel)
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    require(actual==set(contract['files']),'Exact isolated dependency inventory')
    require('pymetis' not in sys.modules,'No preimported PyMETIS')
    sys.path.insert(0,str(root))
    pm=importlib.import_module('pymetis');internal=importlib.import_module('pymetis._internal')
    for module in (pm,internal):
        path=Path(module.__file__).resolve()
        require(path.is_relative_to(root),'Imported package outside isolated root')
        require(sha(path)==contract['files'][path.relative_to(root).as_posix()]['sha256'],'Imported file identity')
    require(metadata.version('pymetis')=='2025.2.2','Distribution version')
    typing=importlib.import_module('typing_extensions');typing_version=metadata.version('typing_extensions')
    require(tuple(map(int,typing_version.split('.')[:2]))>=(4,5),'Required typing_extensions version')
    env=dict(python=sys.version,machine=platform.machine(),libc=[libc,version],numpy_version=np.__version__,
             software_manifest_sha256=SOFTWARE_SHA,wheel_sha256=WHEEL_SHA,isolated_root=str(root),
             package_path=str(Path(pm.__file__).resolve()),extension_path=str(Path(internal.__file__).resolve()),
             typing_extensions=dict(version=typing_version,path=str(Path(typing.__file__).resolve()),sha256=sha(typing.__file__)),
             api=qualify_api(pm))
    return pm,env

def options_for(pm,case):
    require(case in CASES,'Prespecified case only')
    obj=pm.ObjType.VOL if case['objective']=='VOL' else pm.ObjType.CUT
    requested=dict(OPTIONS,seed=case['seed'],objtype=int(obj))
    opts=pm.Options(**requested)
    for name,value in requested.items():require(int(getattr(opts,name))==value,'Option pass-through '+name)
    raw=raw_options(opts)
    names={name:int(getattr(opts,name.lower())) for name in dir(pm.OptionKey) if name.isupper()}
    # Values actually consumed by tagged SetupCtrl(KMETIS), distinguished from raw sentinels.
    effective=dict(OPTIONS,seed=case['seed'],objtype=case['objective'],optype='KMETIS',
                   iptype='METISRB',rtype='GREEDY',ctype='SHEM',no2hop=0,dbglvl=0,ncon=1,
                   tpwgts='equal real_t(1/nparts)',vsize='all ones from null vsize',
                   ubfactor_expression='real_t(1+ufactor/1000)+real_t(0.0000499)')
    return opts,dict(requested=requested,raw_options=raw,raw_named_options=names,effective_kway_controls=effective,
                     effective_source=UPSTREAM+'src/metis/libmetis/options.c',
                     unit_vsize_source=UPSTREAM+'src/metis/libmetis/graph.c')

def native_arrays(pm,g):
    dtype=np.dtype(pm.zero_copy_dtype());require(dtype in (np.dtype('i4'),np.dtype('i8')),'Native dtype')
    limit=np.iinfo(dtype);converted={}
    for key in ('xadj','adjncy','vweights','eweights_strength'):
        a=g[key]
        require(int(a.min())>=limit.min and int(a.max())<=limit.max,'Index conversion range '+key)
        converted[key]=np.ascontiguousarray(a,dtype=dtype).copy()
        require(np.array_equal(converted[key],a),'Lossless conversion '+key)
    return converted

def run_one(pm,g,case,nparts,out,max_seconds=120):
    out=Path(out);out.mkdir()
    initial={k:array_sha(v) for k,v in g.items()};validate_graph(g,nparts)
    opts,options_record=options_for(pm,case);native=native_arrays(pm,g)
    native_initial={k:array_sha(v) for k,v in native.items()}
    write_json(out/'intent.json',dict(case=case,nparts=nparts,rows_per_part=3,options=options_record,
               source_case_budget_seconds=max_seconds,graph_array_sha256=initial,
               script_sha256=sha(__file__),common_sha256=sha(Path(__file__).with_name('partition_common.py')),
               scope='One METIS call only; no retry, no cardinality repair, no QEq solver'))
    started=time.perf_counter();result=dict(status='FAIL_PARTITION_CASE',case=case,metis_calls=0)
    try:
        result['metis_calls']=1
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter('always')
            returned=pm.part_graph(nparts,adjacency=pm.CSRAdjacency(native['xadj'],native['adjncy']),
               vweights=native['vweights'],eweights=native['eweights_strength'] if case['weighted'] else None,
               tpwgts=None,recursive=False,options=opts,warn_on_copies=True)
        result['metis_seconds']=time.perf_counter()-started
        result['warnings']=[dict(category=w.category.__name__,message=str(w.message)) for w in captured]
        require(hasattr(returned,'edge_cuts') and hasattr(returned,'vertex_part'),'Pinned return API')
        labels=np.asarray(returned.vertex_part).copy()
        if labels.dtype.kind!='O':
            write_npz(out/'original_labels.npz',labels=labels)
            result['original_labels']=dict(file='original_labels.npz',sha256=sha(out/'original_labels.npz'),
                dtype=labels.dtype.str,shape=list(labels.shape),bytes=(out/'original_labels.npz').stat().st_size)
        else:
            write_json(out/'invalid_return.json',dict(labels_repr=repr(returned.vertex_part)))
            raise ValueError('Object labels outside pinned integer return contract')
        objective=int_scalar(returned.edge_cuts,'Returned objective');result['returned_objective']=objective
        # This raw field is called edge_cuts by PyMETIS even for a VOL objective.
        metrics=partition_metrics(g,labels,nparts);result['metrics']=metrics
        result['recomputed_objective']=expected_objective(metrics,case)
        result['objective_match']=objective==result['recomputed_objective']
        require(result['objective_match'],'METIS objective does not match independently counted objective')
        require(not result['warnings'],'Unexpected API conversion/deprecation warning')
        require(result['metis_seconds']<=max_seconds,'Completed after source-case wall bound')
        result['status']='PASS_PARTITION_CASE' if metrics['status']=='CARDINALITY_ELIGIBLE' else 'CARDINALITY_INELIGIBLE'
    except BaseException as exc:
        result['error']=repr(exc)
        result['traceback']=traceback.format_exc()
    finally:
        result['operation_seconds']=time.perf_counter()-started
        result['input_arrays_unchanged']=initial=={k:array_sha(v) for k,v in g.items()}
        result['native_arrays_unchanged']=native_initial=={k:array_sha(v) for k,v in native.items()}
        result['options_after']=raw_options(opts)
        if not result['input_arrays_unchanged'] or not result['native_arrays_unchanged'] or result['options_after']!=options_record['raw_options']:
            result['status']='FAIL_PARTITION_CASE';result['mutation_error']='Graph/native arrays or raw options changed'
        write_json(out/'result.json',result)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path);p.add_argument('--graph',type=Path)
    p.add_argument('--software-manifest',type=Path,required=True);p.add_argument('--case-id');p.add_argument('--tiny-qualification',action='store_true')
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir()
    result=dict(status='FAIL_PARTITION_PREFLIGHT',source_metis_calls=0)
    try:
        require((args.tiny_qualification and args.case_id is None and args.manifest is None and args.graph is None) or
                (not args.tiny_qualification and args.case_id is not None and args.manifest is not None and args.graph is not None),'Exactly one CLI operation')
        pm,environment=verify_software(args.software_manifest)
        write_json(args.output/'software-qualification.json',environment)
        if args.tiny_qualification:
            g=tiny_graph();results=[]
            for case in (CASES[0],CASES[2],CASES[4]):
                item=run_one(pm,g,case,2,args.output/case['case_id'],max_seconds=30);results.append(item)
                require(item['status']=='PASS_PARTITION_CASE','Tiny qualification call failed')
            result=dict(status='PASS_TINY_QUALIFICATION',tiny_metis_calls=3,source_metis_calls=0,cases=results,
                        graph_summary=validate_graph(g,2),api=environment['api'])
        else:
            selected=[case for case in CASES if case['case_id']==args.case_id]
            require(len(selected)==1,'Frozen source case id')
            require(sha(args.graph)==GRAPH_SHA,'Frozen source graph bundle')
            meta,g=load_graph(args.manifest,args.graph,manifest_sha=GRAPH_MANIFEST_SHA)
            input_files={str(path):sha(path) for path in (args.manifest,args.graph,args.software_manifest)}
            item=run_one(pm,g,selected[0],1000,args.output/'case')
            result=dict(item,source_metis_calls=item['metis_calls'],case_directory='case',
                        graph_manifest_sha256=sha(args.manifest),graph_sha256=sha(args.graph),
                        shared_budget=dict(source_case_operation_seconds=item['operation_seconds'],combined_limit_seconds=900,
                                           enforcement='Parent ledger adds all partition and later local solver case durations; this process grants no separate900s budget'))
            if 'original_labels' in result:result['original_labels']=dict(result['original_labels'],file='case/'+result['original_labels']['file'])
            require(input_files=={str(path):sha(path) for path in (args.manifest,args.graph,args.software_manifest)},'Input files changed')
    except BaseException as exc:
        result['status']='FAIL_PARTITION_PREFLIGHT' if result.get('source_metis_calls',0)==0 else 'FAIL_PARTITION_CASE'
        result['error']=repr(exc)
        result['traceback']=traceback.format_exc()
    write_json(args.output/'result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['status'] in ('PASS_TINY_QUALIFICATION','PASS_PARTITION_CASE','CARDINALITY_INELIGIBLE') else 2
if __name__=='__main__':raise SystemExit(main())
