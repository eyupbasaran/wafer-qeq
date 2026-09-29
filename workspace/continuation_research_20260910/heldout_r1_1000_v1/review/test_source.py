"""Synthetic complete saved-directory fixtures; no actual source/evidence reads."""
import argparse
import base64
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import audit_source as a
import source_state as s


def js(obj):return (json.dumps(obj,indent=2,allow_nan=False)+'\n').encode()
def entry(data):return dict(size=len(data),sha256=a.sha(data),base64=base64.b64encode(data).decode())
def put(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(data)


def states():
    data='toy\n3 atoms\n2 atom types\n0 30 xlo xhi\n0 30 ylo yhi\n0 30 zlo zhi\n\nAtoms # charge\n\n3 2 0 3 4 5 -1 0 0\n1 1 0 1 2 3 0 0 0\n2 2 0 2 3 4 1 0 0\n'
    def dump(final):
        frames=[]
        for step in (0,final):
            rows=['ITEM: TIMESTEP',str(step),'ITEM: NUMBER OF ATOMS','3','ITEM: BOX BOUNDS pp pp pp',
                  '0 30','0 30','0 30','ITEM: ATOMS '+' '.join(s.FIELDS)]
            for tag,typ in ((1,1),(2,2),(3,2)):
                x=tag+30 if step==0 else tag+31
                rows.append(f'{tag} {typ} {x} {tag+1} {tag+2} {0.1*tag} 0.01 -0.02 0.03')
            frames.extend(rows)
        return '\n'.join(frames)+'\n'
    rows=['WARNING: Changed valency_val to valency_boc for X (src/REAXFF/reaxff_ffield.cpp:315)',
          ' '.join(s.THERMO)]
    for step in range(0,1001,100):rows.append(f'{step} 3 {300+step} {-100+step} 2 {step-98} 780 1 27000')
    rows.append('Loop time of 0.125 on 1 procs for 1000 steps with 3 atoms')
    log='\n'.join(rows)+'\n'
    return data,dump(1000),log,log,'',dump(100)


def state_eval(*values):return s.evaluate_texts(*values,n=3,composition={1:1,2:2})


def full_fixture(root,change=None):
    data,dump,log,stdout,stderr,pilot_dump=states()
    source={'in.water.qeq':b'thermo 10\nthermo_style    custom step temp press density vol\nrun 20\n',
            'data.water':data.encode(),'qeq_ff.water':b'fake forcefield','LICENSE':b'fake license'}
    source_pins={k:a.sha(v) for k,v in source.items()}
    source['in.pilot']=a.derived_input(source['in.water.qeq'])
    for name,value in {'remote_pilot.py':b'fake frozen remote','launch_pilot.py':b'fake frozen launcher',
                       'SAMPLING_PROTOCOL.md':b'fake frozen sampling','PLAN.md':b'fake frozen plan'}.items():
        put(root/name,value)
    protocol=dict(sampling_protocol_sha256=a.sha((root/'SAMPLING_PROTOCOL.md').read_bytes()),
        stage_plan_sha256=a.sha((root/'PLAN.md').read_bytes()),
        lammps_commit='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf',
        scope='R1_1000 stock-only fixed evolved snapshot; no fresh-fix matrix qualification yet',
        seed=4928459,steps=1000,timestep_fs=0.5,dump_steps=[0,1000],thermo_steps=list(range(0,1001,100)),
        binary_path=a.BINARY,binary_sha256=a.BINARY_SHA,
        shared_changes=['LF in derived input only; original bytes preserved',
            'thermo fields/17-digit formatting and two sorted state captures',
            'thermo cadence10 replaced by100; run20 replaced by1000; chemical/integrator settings unchanged'],
        restrictions=['one stock serial child','no exporter','no compiler or simulator','no retry',
                      'no prior evidence changes or cleanup'],limits=a.LIMITS)
    payload=js(dict(protocol=protocol,files={k:entry(v) for k,v in source.items()}))
    seal=dict(payload_sha256=a.sha(payload),remote_script_sha256=a.sha((root/'remote_pilot.py').read_bytes()),
        launcher_sha256=a.sha((root/'launch_pilot.py').read_bytes()),
        sampling_protocol_sha256=protocol['sampling_protocol_sha256'],stage_plan_sha256=protocol['stage_plan_sha256'])
    for name,value in dict(source,**{'protocol.json':js(protocol),'payload.json':payload,'seal.json':js(seal)}).items():
        put(root/'prepared'/name,value)
    local_intent=dict(utc='2026-09-10T10:00:00Z',host='ubuntu@13.48.56.68',namespace=a.WORK,
                     one_ssh_process=True,retry=False,transport_seconds=720,seal=seal)
    intent=dict(scope=a.SCOPE,namespace=a.WORK,hostname='ip-172-31-47-234',uid=1000,limits=a.LIMITS,
        binary_path=a.BINARY,binary_sha256=a.BINARY_SHA,payload_sha256=a.sha(payload),
        command=[a.BINARY,'-in','in.pilot','-log','log.lammps'],environment=a.ENV,
        input_identities={k:dict(size=len(v),sha256=a.sha(v)) for k,v in source.items()},
        utc_started='2026-09-10T10:00:00+00:00')
    record=dict(intent,source_process_count=1,known_terminated=True,returncode=0,guard_failure=None,
        cleanup_errors=[],process_passed=True,cpu_user_seconds=.2,cpu_system_seconds=.1,
        elapsed_seconds=.5,peak_output_bytes=10000,min_free_bytes=1024**3)
    capture=dict(ssh_process_count=1,known_terminated=True,failure=None,stream_errors=[],
        transport_limit_seconds=720,active_wait_seconds=712,cleanup_reserve_seconds=8,elapsed_seconds=1.,
        remote_termination_not_inferred_from_transport_failure=True,process_passed=True,returncode=0)
    files=dict(source,**{'protocol.json':js(protocol),'intent.json':js(intent),'result.json':js(record),
        'stdout.txt':stdout.encode(),'stderr.txt':stderr.encode(),'log.lammps':log.encode(),'state.dump':dump.encode()})
    if change:change(local_intent,record,capture,files)
    files['result.json']=js(record)
    manifest={k:dict(size=len(v),sha256=a.sha(v)) for k,v in files.items()}
    files['evidence-manifest.json']=js(manifest)
    envelope=dict(schema='qeq-stock-md-r1-1000-v1',result=record,manifest=manifest,
        manifest_sha256=a.sha(files['evidence-manifest.json']),files={k:entry(v) for k,v in files.items()})
    capture.update(retrieved_files=len(files),retrieved_bytes=sum(map(len,files.values())))
    put(root/'pilot-launch-intent.json',js(local_intent))
    put(root/'pilot-transport-capture/stdout.wire.json',js(envelope))
    put(root/'pilot-transport-capture/stderr.raw',b'')
    put(root/'pilot-transport-capture/capture.json',js(capture))
    for name,value in files.items():put(root/'retrieved/run'/name,value)
    pilot=root.parent/'heldout_source_v1'
    prior_manifest=js({'state.dump':dict(size=len(pilot_dump.encode()),sha256=a.sha(pilot_dump.encode()))})
    prior_audit=js(dict(status='PASS_STOCK_MD_PILOT_BASIC_VIABILITY',manifest_sha256=a.sha(prior_manifest)))
    put(pilot/'review/actual-pilot-v3/result.json',prior_audit)
    put(pilot/'retrieved/pilot-r1-100/evidence-manifest.json',prior_manifest)
    put(pilot/'retrieved/pilot-r1-100/state.dump',pilot_dump.encode())
    return a.sha(js(seal)),dict(SOURCE_PINS=source_pins,PILOT_AUDIT_SHA=a.sha(prior_audit),
        PILOT_MANIFEST_SHA=a.sha(prior_manifest),PILOT_DUMP_SHA=a.sha(pilot_dump.encode()))


class Tests(unittest.TestCase):
    def test_complete_state_and_exact_initial(self):
        data,dump,log,stdout,stderr,old=states()
        got=state_eval(data,dump,log,stdout,stderr)
        self.assertEqual((got['frames'],got['thermo_records'],got['completed_steps']),(2,11,1000))
        self.assertEqual(got['trends']['TotEng']['delta'],1000)
        self.assertEqual(s.compare_initial_state(dump,old,n=3)['compared_atoms'],3)
        self.assertFalse(got['equilibrium_claim'])

    def test_state_mutations_and_no_energy_pressure_gate(self):
        original=states()[:5]
        changes=[(1,original[1].replace('TIMESTEP\n1000','TIMESTEP\n100')),
            (1,original[1]+original[1]),(1,original[1].replace('0.01 -0.02 0.03','nan -0.02 0.03',1)),
            (1,original[1].replace('2 2 32','2 1 32',1)),(1,original[1].replace('1 1 31','1 1 31.01',1)),
            (2,original[2].replace('500 3 800','500 2 800')),
            (2,original[2].replace('0 3 300 -100 2','0 3 0 -100 2')),
            (2,original[2].replace('0 3 300 -100 2','0 3 300 -100 0')),
            (2,original[2].replace('Loop time','1100 3 1400 1000 2 1002 780 1 27000\nLoop time')),
            (2,original[2].replace('for 1000 steps','for 100 steps')),
            (2,'WARNING: Fix qeq/reaxff CG convergence failed\n'+original[2]),(4,'unknown stderr')]
        for index,text in changes:
            values=list(original);values[index]=text
            with self.subTest(index=index),self.assertRaises(ValueError):state_eval(*values)
        values=list(original);values[2]=values[2].replace(' 780 ',' -1000 ');values[3]=values[2]
        self.assertEqual(state_eval(*values)['trends']['Press']['last'],-1000)

    def test_exact_all_initial_fields(self):
        _,dump,_,_,_,old=states()
        for before,after in [('1 1 31','1 2 31'),('1 1 31','1 1 61'),(' 0.1 0.01',' 0.2 0.01'),
                             ('0.01 -0.02 0.03','0.02 -0.02 0.03'),('0 30\n','0 31\n')]:
            with self.subTest(before=before),self.assertRaises(ValueError):
                s.compare_initial_state(dump.replace(before,after,1),old,n=3)

    def run_fixture(self,change=None):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)/'heldout_r1_1000_v1'
            seal,pins=full_fixture(root,change)
            with ExitStack() as stack:
                for name,value in pins.items():stack.enter_context(patch.object(a,name,value))
                stack.enter_context(patch.object(a,'evaluate_texts',state_eval))
                stack.enter_context(patch.object(a,'compare_initial_state',lambda cur,old:s.compare_initial_state(cur,old,n=3)))
                return a.audit(root,seal)

    def test_complete_directory_wire_and_prefix_pipeline(self):
        result=self.run_fixture()
        self.assertEqual(result['status'],'PASS_STOCK_MD_R1_1000_BASIC_VIABILITY')
        self.assertEqual(result['retrieved_files'],13)
        self.assertEqual(result['initial_pilot_prefix']['compared_atoms'],3)

    def test_pipeline_receipt_and_serialization_rejection(self):
        changes=[lambda l,r,c,f:l.update(namespace=a.WORK.replace('/','\\')),
            lambda l,r,c,f:l.update(namespace=a.WORK+'/../run'),
            lambda l,r,c,f:r.update(source_process_count=2),
            lambda l,r,c,f:r.update(cpu_user_seconds=601),
            lambda l,r,c,f:r.update(elapsed_seconds=661),
            lambda l,r,c,f:c.update(active_wait_seconds=720),
            lambda l,r,c,f:f.update({'protocol.json':f['protocol.json'].replace(b'\n',b'\r\n')}),
            lambda l,r,c,f:f.update({'state.dump':f['state.dump'].replace(b' 0.1 0.01',b' 0.2 0.01',1)})]
        for change in changes:
            with self.subTest(change=change),self.assertRaises(ValueError):self.run_fixture(change)


def main():
    start=time.perf_counter()
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    output=ap.parse_args().output;output.mkdir()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),actual_source_reads=0,
        actual_source_runs=0,actual_saved_audits=0,synthetic_atoms=3,synthetic_evidence_files_per_pipeline=13,
        active_wall_seconds=time.perf_counter()-start,process_cpu_seconds_before_terminal_write=time.process_time())
    with (output/'result.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    print(json.dumps(receipt));return 0 if result.wasSuccessful() else 2


if __name__=='__main__':raise SystemExit(main())
