"""Prepare the fixed evolved geometry for cold matched QEq run-0 captures.

Pure standard library. No source executable, matrix construction, or solver.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
SOURCE = WORKSPACE/'research_question_20260909/workload_pilot/acquisition_candidates/water3000-c4fe7a5b'
MD = WORKSPACE/'continuation_research_20260910/heldout_r1_1000_v1'
AUDIT = MD/'review/actual-source-v1/result.json'
DUMP = MD/'retrieved/run/state.dump'
HELPER = MD/'review/source_state.py'
AUDIT_SHA = 'afd22c70b8a6eb2763cb8eb1ebec9b5f53fbc67be4016cc8a401b38df2c9f508'
DUMP_SHA = '7c32bd4f090331bb281486832eedf075a0755d9acb214ffe08f17e7db2897699'
HELPER_SHA = '5266121918ab704097c930042f6ee538c626e914c5dd55853dba731562f0ad89'
ORIGINAL = {
    'in.water.qeq':'65f498f8c5f0490bd8f71c221c4a133460da93329f454afef5606ce92673fc87',
    'data.water':'6838a18d795410012ddc4810c4efdf615154de9eff75d807ed481f4a697f7f3f',
    'qeq_ff.water':'526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1',
    'LICENSE':'be38e38d9482c2beae35408e413045b4363e0e067b0d9f31549047948637a7ed',
}
FILES = {'original.in.water.qeq','original.data.water','qeq_ff.water','LICENSE',
         'data.water','stock.in','exporter.in','snapshot-provenance.json'}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def authenticated(path, wanted):
    need(path.is_file() and not path.is_symlink(), 'Regular input required: '+str(path))
    data = path.read_bytes()
    need(sha(data) == wanted, 'Input hash mismatch: '+str(path))
    return data


def json_bytes(value):
    return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()


def parser():
    authenticated(HELPER, HELPER_SHA)
    name = '_r1_1000_authenticated_state_helper'
    spec = importlib.util.spec_from_file_location(name, HELPER)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def wrap_coordinate(value, lo, hi):
    need(all(math.isfinite(v) for v in (value,lo,hi)) and hi>lo, 'Finite positive periodic cell')
    length = hi-lo
    image = math.floor((value-lo)/length)
    wrapped = value-image*length
    # Correct floating endpoint rounding while keeping a canonical half-open cell.
    if wrapped >= hi:
        wrapped -= length; image += 1
    if wrapped < lo:
        wrapped += length; image -= 1
    need(lo <= wrapped < hi, 'Canonical wrapped coordinate')
    error = abs(math.remainder(wrapped-value,length))
    need(error <= 2e-12, 'Periodic equivalence tolerance')
    return wrapped, image, error


def data_from_state(original, state, original_bounds, original_atoms, n=3000):
    need(state.timestep==1000, 'Use only the fixed step1000 snapshot')
    need(state.bounds==original_bounds, 'Snapshot cell differs from original')
    need(len(state.atoms)==n and set(state.atoms)==set(original_atoms), 'Snapshot atom identity/count')
    lines=original.decode().replace('\r\n','\n').splitlines()
    headers=[i for i,line in enumerate(lines) if line.strip()=='Atoms # charge']
    need(len(headers)==1, 'Single original charge-style Atoms header')
    header='\n'.join(lines[:headers[0]+1])+'\n\n'
    need(sum(line.split()==['Masses'] for line in lines[:headers[0]])==1,'Original masses retained')
    body=[]; shifted_atoms=0; shifted_coordinates=0; max_image=0; max_error=0.; max_roundtrip=0.
    charge_sum=[]
    for tag in sorted(state.atoms):
        row=state.atoms[tag]
        need(len(row)==8 and row[0]==original_atoms[tag][0], 'Snapshot type/field identity')
        need(all(math.isfinite(v) for v in row[1:]), 'Finite snapshot fields')
        xyz=[]; changed=False
        for axis,(lo,hi) in enumerate(original_bounds):
            value,image,error=wrap_coordinate(row[axis+1],lo,hi)
            xyz.append(value); changed=changed or image!=0
            shifted_coordinates+=int(image!=0); max_image=max(max_image,abs(image))
            max_error=max(max_error,error)
        shifted_atoms+=int(changed)
        charge=row[4]; charge_sum.append(charge)
        numeric=[charge,*xyz]
        encoded=[format(v,'.17g') for v in numeric]
        max_roundtrip=max(max_roundtrip,max(abs(float(s)-v) for s,v in zip(encoded,numeric)))
        body.append(f'{tag} {row[0]} '+ ' '.join(encoded)+' 0 0 0')
    need(max_roundtrip==0., 'Seventeen-digit float roundtrip')
    generated=(header+'\n'.join(body)+'\n').encode()
    facts=dict(atom_count=n,source_timestep=1000,source_time_ps=0.5,
        bounds=state.bounds,header_and_masses='Original text retained, derived line endings normalized to LF',
        header_sha256=sha(header.encode()),coordinate_convention='x - floor((x-lo)/L)*L, endpoint correction into [lo,hi)',
        image_flags=[0,0,0],shifted_atoms=shifted_atoms,shifted_coordinates=shifted_coordinates,
        maximum_absolute_image_shift=max_image,periodic_equivalence_max_absolute_error=max_error,
        periodic_equivalence_tolerance=2e-12,serialization_roundtrip_max_absolute_error=max_roundtrip,
        initial_data_charge_source='Native MD charges at step1000, not fresh-fix QEq results',
        initial_data_charge_sum=math.fsum(charge_sum),velocities_in_data_file=False,
        dynamic_restart_claim=False)
    return generated,facts


def derive_inputs(original):
    text=original.decode().replace('\r\n','\n')
    need(text.count('run 20')==1 and text.count('qeq/reaxff ')==1,'Original input structure')
    dump=('dump capture all custom 1 state.dump id type x y z q\n'
          'dump_modify capture sort id format line "%d %d %.17g %.17g %.17g %.17g"\n\nrun 0')
    stock=text.replace('run 20',dump)
    exporter=stock.replace('qeq/reaxff ','qeq/reaxff/export ')
    need(exporter.replace('qeq/reaxff/export ','qeq/reaxff ')==stock,'Only exporter fix differs')
    return stock.encode(),exporter.encode()


def prepare(output):
    started=time.perf_counter(); cpu=time.process_time()
    def budget():
        need(time.perf_counter()-started<8 and time.process_time()-cpu<8,'Local preparation budget')
    audit=json.loads(authenticated(AUDIT,AUDIT_SHA))
    need(audit.get('status')=='PASS_STOCK_MD_R1_1000_BASIC_VIABILITY' and audit.get('custody_passed') is True,
         'Accepted source audit required')
    dump=authenticated(DUMP,DUMP_SHA)
    raw={name:authenticated(SOURCE/name,wanted) for name,wanted in ORIGINAL.items()}
    helper=parser(); budget()
    states=helper.parse_states(dump.decode(),n=3000,steps=(0,1000))
    bounds,atoms=helper.parse_data(raw['data.water'].decode(),n=3000)
    need(all(abs(hi-lo-31.0430456)<=2e-12 for lo,hi in bounds),'Pinned periodic cell')
    need({typ:sum(row[0]==typ for row in atoms.values()) for typ in (1,2)}=={1:1000,2:2000},'Pinned composition')
    data,facts=data_from_state(raw['data.water'],states[1],bounds,atoms)
    stock,exporter=derive_inputs(raw['in.water.qeq']); budget()
    regenerated_bounds,regenerated_atoms=helper.parse_data(data.decode(),n=3000)
    need(regenerated_bounds==bounds and set(regenerated_atoms)==set(atoms),'Reparse generated data')
    prepared={
        'original.in.water.qeq':raw['in.water.qeq'],'original.data.water':raw['data.water'],
        'qeq_ff.water':raw['qeq_ff.water'],'LICENSE':raw['LICENSE'],
        'data.water':data,'stock.in':stock,'exporter.in':exporter}
    provenance=dict(schema='qeq-r1-1000-input-provenance-v1',utc=datetime.now(timezone.utc).isoformat(),
        sample='R1_1000',source_timestep=1000,source_time_ps=0.5,source_seed=4928459,
        replay_timestep=0,geometry=facts,
        source_pins=dict(accepted_audit_sha256=AUDIT_SHA,state_dump_sha256=DUMP_SHA,
            source_state_helper_sha256=HELPER_SHA,original_inputs_sha256=ORIGINAL,
            builder_sha256=sha(Path(__file__).read_bytes()),plan_sha256=sha((HERE.parent/'PLAN.md').read_bytes())),
        source_paths=dict(accepted_audit=AUDIT.relative_to(WORKSPACE).as_posix(),
            state_dump=DUMP.relative_to(WORKSPACE).as_posix(),helper=HELPER.relative_to(WORKSPACE).as_posix()),
        prepared_identities={name:dict(size=len(value),sha256=sha(value)) for name,value in prepared.items()},
        shared_input_changes=['Derived LF line endings; original bytes retained',
            'Replace run20 by sorted17-digit six-field capture and run0 only',
            'Replace data geometry/charges with canonical periodic step1000 state; image flags zero'],
        retained_settings=['Original velocity-create seed4928459','Original NVT/timestep/forcefield/QEq tolerance and400cap'],
        arm_difference='Pinned executable and qeq/reaxff versus qeq/reaxff/export fix style only',
        fresh_fix_history=dict(new_process_and_new_fix_required=True,
            expected_s0_t0='all zero, to be checked in actual exporter evidence',
            native_md_auxiliary_history_transferred=False),
        limitations=['Cold fixed-geometry qualification, no MD integration',
            'Original MD velocities are not replayed; retained velocity-create command regenerates velocities',
            'No fresh QEq result, operator, SPD, chemical accuracy, or candidate convergence is established'])
    prepared['snapshot-provenance.json']=json_bytes(provenance)
    need(set(prepared)==FILES,'Exact eight-file payload')
    manifest=dict(schema='qeq-r1-1000-prepared-manifest-v1',source_pins=provenance['source_pins'],
        files={name:dict(size=len(value),sha256=sha(value)) for name,value in prepared.items()})
    budget(); output.mkdir()
    for name,value in prepared.items():
        with (output/name).open('xb') as f:f.write(value)
    with (output/'manifest.json').open('xb') as f:f.write(json_bytes(manifest))
    budget()
    result=dict(status='PASS_PREPARED_INPUTS',files=8,output=output.as_posix(),
        manifest_sha256=sha((output/'manifest.json').read_bytes()),
        provenance_sha256=sha(prepared['snapshot-provenance.json']),data_sha256=sha(data),
        preparation_active_wall_seconds=time.perf_counter()-started,preparation_cpu_seconds=time.process_time()-cpu,
        scientific_processes=0,operator_evaluations=0,geometry=facts)
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',default=str(HERE/'prepared'));args=ap.parse_args()
    result=prepare(Path(args.output))
    with (HERE/'preparation-result.json').open('xb') as f:f.write(json_bytes(result))
    print(json.dumps(result,indent=2))
