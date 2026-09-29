"""One independently reconstructed R1_1000 operator; no solve, MD or network."""
import time
START=time.perf_counter()
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import stat
import sys
import numpy as np
import scipy
from scipy.sparse import save_npz
from kernel import forcefield_parameters,reconstruct,require

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SOURCE=ROOT/'continuation_research_20260910/heldout_r1_1000_v1'
SNAPSHOT_SHA='7c32bd4f090331bb281486832eedf075a0755d9acb214ffe08f17e7db2897699'
AUDIT_SHA='afd22c70b8a6eb2763cb8eb1ebec9b5f53fbc67be4016cc8a401b38df2c9f508'
FORCEFIELD_SHA='526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1'
PARSER_SHA='5266121918ab704097c930042f6ee538c626e914c5dd55853dba731562f0ad89'
PROVENANCE_SHA='5da5e6a5d18f6ce9c423428a94655b0ec39cdb6ae293df8ddf3aa2c7b690d4c8'
PRIMARY={
 'research_question_20260909/workload_pilot/water3000_reconstruction_v1/fix_qeq_reaxff.cpp':
 '4b73d235c90459b562a5844f6a03313c4a63619a0e496a6e3dda7d1b822edf03',
 'research_question_20260909/workload_pilot/water3000_reconstruction_v1/reaxff_ffield.cpp':
 '70d4d801046eddcf8b20f24e51cc91804b130a6cd89ebec9744ea5589a3ed7a5',
 'wafer-qeq/src/waferqeq/reaxff_qeq.py':
 '1324bc2a1fc298b029e2e207bf89b10e320cb1f0e11acaf9a644c04961e90ba4'}
OUTPUT_CAP=128*1024**2


def sha(data):return hashlib.sha256(data).hexdigest()
def read(path,digest=None,cap=16*1024**2):
    st=path.lstat();require(stat.S_ISREG(st.st_mode) and not path.is_symlink(),'regular input '+str(path))
    require(st.st_size<=cap,'bounded input '+str(path));data=path.read_bytes()
    require(len(data)==st.st_size and (digest is None or sha(data)==digest),'input identity '+str(path))
    return data


def unique_json(data):
    def pairs(items):
        result={}
        for key,value in items:
            require(key not in result,'duplicate JSON key');result[key]=value
        return result
    def reject(value):raise ValueError('nonfinite JSON '+value)
    return json.loads(data,object_pairs_hook=pairs,parse_constant=reject)


def save_json(path,value):
    with path.open('x',encoding='utf8',newline='\n') as f:
        json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def authenticated_snapshot(input_provenance,provenance_sha):
    audit=unique_json(read(SOURCE/'review/actual-source-v1/result.json',AUDIT_SHA))
    require(audit['status']=='PASS_STOCK_MD_R1_1000_BASIC_VIABILITY' and
            audit['state']['completed_steps']==1000,'accepted R1_1000 source state')
    manifest_data=read(SOURCE/'retrieved/run/evidence-manifest.json',audit['manifest_sha256'])
    manifest=unique_json(manifest_data)
    dump=read(SOURCE/'retrieved/run/state.dump',SNAPSHOT_SHA)
    require(manifest['state.dump']==dict(size=len(dump),sha256=SNAPSHOT_SHA),'snapshot manifest custody')
    ff=read(SOURCE/'retrieved/run/qeq_ff.water',FORCEFIELD_SHA)
    require(manifest['qeq_ff.water']==dict(size=len(ff),sha256=FORCEFIELD_SHA),'forcefield manifest custody')
    # This independently reconstructed operator derives from the original
    # accepted dump, not from the data builder's output or exported edge list.
    provenance=unique_json(read(input_provenance,provenance_sha))
    require(provenance['schema']=='qeq-r1-1000-input-provenance-v1' and
            provenance['sample']=='R1_1000' and provenance['source_timestep']==1000 and
            provenance['replay_timestep']==0 and
            provenance['source_pins']['accepted_audit_sha256']==AUDIT_SHA and
            provenance['source_pins']['state_dump_sha256']==SNAPSHOT_SHA and
            provenance['source_pins']['source_state_helper_sha256']==PARSER_SHA and
            provenance['source_pins']['original_inputs_sha256']['qeq_ff.water']==FORCEFIELD_SHA,
            'snapshot preparation provenance')
    parser=SOURCE/'review/source_state.py';read(parser,PARSER_SHA)
    spec=importlib.util.spec_from_file_location('_accepted_r1_source_parser',parser)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    state=module.parse_states(dump.decode('utf8'),n=3000,steps=(0,1000))[1]
    return state,forcefield_parameters(ff.decode('utf8')),provenance,audit['manifest_sha256']


def run(args):
    require(0<args.allowance<=120,'reconstruction allowance')
    require(all(os.environ.get(name)=='1' for name in
        ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS')),'single-thread environment')
    require(args.input_provenance_sha256==PROVENANCE_SHA,'fixed input provenance SHA256')
    def guard():
        require(time.perf_counter()-START<=args.allowance and time.process_time()<=args.allowance,
                'reconstruction CPU/active-wall budget exceeded')
    guard()
    for name,digest in PRIMARY.items():read(ROOT/name,digest)
    state,parameters,input_provenance,source_manifest_sha=authenticated_snapshot(
        args.input_provenance,args.input_provenance_sha256)
    ids=np.array(sorted(state.atoms),dtype=np.int64)
    types=np.array([state.atoms[int(tag)][0] for tag in ids],dtype=np.int64)
    require(len(ids)==3000 and dict(zip(*np.unique(types,return_counts=True)))=={1:1000,2:2000},
            'fixed water population')
    positions=np.array([state.atoms[int(tag)][1:4] for tag in ids],dtype=np.float64)
    charges=np.array([state.atoms[int(tag)][4] for tag in ids],dtype=np.float64)
    bounds=np.asarray(state.bounds,dtype=np.float64);origin=bounds[:,0];lengths=bounds[:,1]-origin
    require(np.all(np.abs(lengths-31.0430456)<=2e-12),'pinned orthorhombic cell')
    mapping={1:'O',2:'H'}
    vectors={field:np.array([parameters[mapping[int(t)]][field] for t in types],dtype=np.float64)
             for field in ('chi','eta_effective','gamma')}
    guard();args.output.mkdir(parents=False,exist_ok=False);args.output_created=True
    save_json(args.output/'intent.json',dict(case_id='R1_1000',source_timestep=1000,
        source_audit_sha256=AUDIT_SHA,snapshot_sha256=SNAPSHOT_SHA,
        input_provenance_sha256=args.input_provenance_sha256,allowance_seconds=args.allowance,
        script_sha256=sha(read(Path(__file__))),kernel_sha256=sha(read(HERE/'kernel.py')),
        source_processes=0,reference_solves=0,candidate_solves=0))
    matrix,pairs,wrapped,geometry=reconstruct(positions,origin,lengths,
        vectors['eta_effective'],vectors['gamma'],guard=guard)
    pairs['atom_id_pairs']=ids[pairs['edge_rows']]
    with (args.output/'candidate_hessian_csr.npz').open('xb') as f:save_npz(f,matrix,compressed=True)
    guard()
    with (args.output/'candidate_vectors.npz').open('xb') as f:
        np.savez(f,atom_ids=ids,atom_types=types,positions=wrapped,original_positions=positions,
            cell=np.diag(lengths),origin=origin,chi=vectors['chi'],diagonal=vectors['eta_effective'],
            gamma=vectors['gamma'],b_s=-vectors['chi'],b_t=np.ones(3000,dtype=np.float64),
            source_b_t=-np.ones(3000,dtype=np.float64),total_charge=np.array(0.,dtype=np.float64),
            md_charges=charges)
    guard()
    with (args.output/'raw_pair_inventory.npz').open('xb') as f:np.savez(f,**pairs)
    guard()
    outputs={name:dict(bytes=(args.output/name).stat().st_size,sha256=sha(read(args.output/name,cap=OUTPUT_CAP)))
             for name in ('candidate_hessian_csr.npz','candidate_vectors.npz','raw_pair_inventory.npz')}
    require(sum(v['bytes'] for v in outputs.values())<=OUTPUT_CAP,'bounded reconstructed output')
    record=dict(schema='independent-qeq-periodic-reconstruction-v1',status='PASS_INDEPENDENT_RECONSTRUCTION',
        case_id='R1_1000',provenance=dict(snapshot_sha256=SNAPSHOT_SHA,audit_sha256=AUDIT_SHA,
            forcefield_sha256=FORCEFIELD_SHA,input_provenance_sha256=args.input_provenance_sha256,
            accepted_manifest_sha256=source_manifest_sha,parser_sha256=PARSER_SHA,primary_source_pins=PRIMARY,
            script_sha256=sha(read(Path(__file__))),kernel_sha256=sha(read(HERE/'kernel.py'))),
        outputs=outputs,parameters_by_symbol=parameters,type_mapping=mapping,geometry=geometry,
        matrix=dict(shape=[3000,3000],nnz=matrix.nnz,density=matrix.nnz/3000**2,
            csr_bytes=matrix.data.nbytes+matrix.indices.nbytes+matrix.indptr.nbytes,
            maximum_row_nnz=int(np.diff(matrix.indptr).max()),symmetry_by_construction=True,
            diagonal_unchanged=True),
        pair_inventory=dict(canonical_rows='zero-based low-ID row to high-ID row',
            displacement_orientation='higher-ID image minus lower-ID coordinate',
            complete_all_unordered_pairs_examined=geometry['pairs_examined'],
            raw_pairs_including_zero=geometry['raw_pairs'],closed_cutoff=True,
            zero_elimination='only after symmetric CSR assembly',expected_value_absolute_tolerance=2e-12,
            boundary_policy='No fuzzy inclusion. Exact exported pair inventory must match; any boundary disagreement fails.'),
        vector_convention=dict(b_s='-chi',b_t='normalized +1',source_b_t='raw -1',
                               md_charges='prior stock MD state, not fresh-fix solution'),
        resources=dict(active_wall_seconds=time.perf_counter()-START,process_cpu_seconds=time.process_time(),
            allowance_seconds=args.allowance,python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__),
        scope=dict(source_operator_comparison_passed=False,positive_definiteness_certificate=False,
            reference_solve=False,candidate_solve=False,compiled_or_device_run=False,
            chemistry_accuracy_or_equilibrium_qualification=False))
    guard();save_json(args.output/'reconstruction_manifest.json',record)
    return record


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input-provenance',type=Path,required=True)
    ap.add_argument('--input-provenance-sha256',required=True);ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--allowance',type=float,default=120.)
    args=ap.parse_args()
    args.output_created=False
    try:result=run(args)
    except Exception as exc:
        if args.output_created and not (args.output/'failure.json').exists():
            save_json(args.output/'failure.json',dict(status='FAIL_RECONSTRUCTION',error=repr(exc),
                active_wall_seconds=time.perf_counter()-START,process_cpu_seconds=time.process_time()))
        raise
    print(json.dumps({key:result[key] for key in ('status','case_id','matrix','geometry','resources')}))


if __name__=='__main__':main()
