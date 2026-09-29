"""Synthetic saved-evidence tests only; no actual pair custody audit."""
import argparse
import base64
import copy
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
import audit_transport_v2 as a
import audit_transport as old


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data if isinstance(data,bytes) else a.canonical(data))


def rebuild_wire(base):
    root=base/'retrieved'
    files={p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file() and p.name!='evidence-manifest.json'}
    manifest={n:dict(size=len(v),sha256=a.sha(v)) for n,v in files.items()}
    write(root/'evidence-manifest.json',manifest)
    files['evidence-manifest.json']=(root/'evidence-manifest.json').read_bytes()
    envelope=dict(schema='qeq-r1-1000-source-pair-v1',result=json.loads(files['result.json']),
        manifest=manifest,manifest_sha256=a.sha(files['evidence-manifest.json']),
        files={n:dict(size=len(v),sha256=a.sha(v),base64=base64.b64encode(v).decode()) for n,v in files.items()})
    write(base/'transport-capture/stdout.wire.json',envelope)
    write(base/'transport-capture/stderr.raw',b'')
    capture=dict(returncode=0,failure=None,known_terminated=True,stream_errors=[],process_passed=True,
        ssh_process_count=1,transport_limit_seconds=240,active_wait_seconds=232,cleanup_reserve_seconds=8,
        elapsed_seconds=1.,retrieved_files=len(files),retrieved_bytes=sum(map(len,files.values())))
    write(base/'transport-capture/capture.json',capture)


def make_fixture(base):
    # Real frozen INPUT bytes, but every output/process record below is synthetic.
    for filename in ('remote_pair.py','launch_pair.py','PLAN.md'):
        write(base/filename,(a.BASE/filename).read_bytes())
    source=a.BASE/'input/prepared'
    write(base/'input/prepared/manifest.json',(source/'manifest.json').read_bytes())
    manifest=json.loads((source/'manifest.json').read_bytes())
    raw={n:(source/n).read_bytes() for n in a.INPUT_NAMES}
    for name,data in raw.items():
        write(base/'input/prepared'/name,data);write(base/'prepared'/name,data)
    protocol=dict(plan_sha256=a.sha((base/'PLAN.md').read_bytes()),input_manifest_sha256=a.INPUT_MANIFEST_SHA,
        input_identities={name:manifest['files'][name] for name in sorted(a.INPUT_NAMES)},source_case='R1_1000',geometry_timestep=1000,source_timestep=0,
        integrated_steps=0,binaries=a.BINARIES,native_tolerance=1e-6,max_iterations=400,fresh_fix=True,
        scope='matched stock/exporter run0 qualification of evolved geometry; no integration',limits=a.LIMITS)
    payload=dict(protocol=protocol,files={n:dict(size=len(v),sha256=a.sha(v),base64=base64.b64encode(v).decode()) for n,v in raw.items()})
    wire=json.dumps(payload,separators=(',',':')).encode();write(base/'prepared/payload.json',wire)
    write(base/'prepared/protocol.json',protocol)
    seal=dict(payload_sha256=a.sha(wire),remote_script_sha256=a.sha((base/'remote_pair.py').read_bytes()),
        launcher_sha256=a.sha((base/'launch_pair.py').read_bytes()),plan_sha256=protocol['plan_sha256'],
        input_manifest_sha256=a.INPUT_MANIFEST_SHA)
    write(base/'prepared/seal.json',seal)
    write(base/'launch-intent.json',dict(utc='2026-09-10T00:00:00+00:00',host='ubuntu@13.48.56.68',
        namespace=a.REMOTE,one_ssh_process=True,retry=False,transport_seconds=240,seal=seal))
    root=base/'retrieved'
    for n,v in raw.items():write(root/'inputs'/n,v)
    write(root/'protocol.json',protocol)
    parent=dict(scope='R1_1000 matched fresh-fix run0 stock/exporter pair; no MD integration',
        namespace=a.REMOTE,hostname='ip-172-31-47-234',uid=1000,utc_started='2026-09-10T00:00:00+00:00',
        limits=a.LIMITS,binaries=a.BINARIES,payload_sha256=seal['payload_sha256'],input_identities=manifest['files'],runs={})
    write(root/'intent.json',copy.deepcopy(parent))
    for index,arm in enumerate(('stock','exporter')):
        binary,wanted=a.BINARIES[arm];env=dict(a.ENV)
        if arm=='exporter':env['WAFERQEQ_EXPORT_DIR']=a.REMOTE+'/exporter/raw'
        child=dict(arm=arm,binary_path=binary,binary_sha256=wanted,
            command=[binary,'-in','in.run0','-log','log.lammps'],environment=env,namespace=a.REMOTE+'/'+arm,
            limits=a.LIMITS,utc_started=f'2026-09-10T00:00:0{index*2+1}+00:00')
        write(root/arm/'intent.json',copy.deepcopy(child))
        child.update(source_process_count=1,pid=101+index,returncode=0,known_terminated=True,process_passed=True,
            guard_failure=None,cleanup_errors=[],elapsed_seconds=.2,cpu_user_seconds=.1,cpu_system_seconds=.01,
            peak_output_bytes=2000000,min_free_bytes=2*1024**3,
            utc_finished=f'2026-09-10T00:00:0{index*2+2}+00:00')
        parent['runs'][arm]=child;write(root/arm/'result.json',child)
        for target,src in [('data.water','data.water'),('qeq_ff.water','qeq_ff.water'),('in.run0',arm+'.in')]:write(root/arm/target,raw[src])
        log=b'WARNING: Changed valency_val to valency_boc for X (../reaxff_ffield.cpp:302)\nLoop time of 1e-6 on 1 procs for 0 steps with 3000 atoms\n'
        write(root/arm/'stdout.txt',log);write(root/arm/'log.lammps',log);write(root/arm/'stderr.txt',b'')
        write(root/arm/'state.dump',b'synthetic matching dump, not a numerical fixture\n')
    parent.update(process_passed=True,utc_finished='2026-09-10T00:00:05+00:00')
    write(root/'result.json',parent)
    write(root/'exporter/raw/waferqeq_1_0.wqeq',b'synthetic raw, not a scientific frame\n')
    rebuild_wire(base)
    return a.sha((base/'prepared/seal.json').read_bytes())


class Tests(unittest.TestCase):
    def test_v1_rejects_actual_producer_order_v2_accepts(self):
        with tempfile.TemporaryDirectory(dir=a.HERE) as d:
            base=Path(d);seal=make_fixture(base)
            payload=json.loads((base/'prepared/payload.json').read_bytes())
            manifest=json.loads((base/'input/prepared/manifest.json').read_bytes())
            self.assertEqual(list(payload['protocol']['input_identities']),sorted(a.INPUT_NAMES))
            self.assertNotEqual(list(payload['protocol']['input_identities']),list(manifest['files']))
            self.assertEqual(payload['protocol']['input_identities'],manifest['files'])
            with self.assertRaisesRegex(ValueError,'prepared protocol exact LF serialization'):
                old.audit(base,seal)
            self.assertEqual(a.audit(base,seal)['status'],'PASS_R1_1000_SOURCE_PAIR_CUSTODY')

    def test_unsealed_field_order_change_still_fails(self):
        with tempfile.TemporaryDirectory(dir=a.HERE) as d:
            base=Path(d);seal=make_fixture(base)
            path=base/'prepared/protocol.json';value=json.loads(path.read_bytes())
            value['input_identities']=dict(reversed(list(value['input_identities'].items())))
            write(path,value)
            with self.assertRaisesRegex(ValueError,'prepared protocol exact LF serialization'):
                a.audit(base,seal)

    def test_complete_synthetic_custody(self):
        with tempfile.TemporaryDirectory(dir=a.HERE) as d:
            base=Path(d);seal=make_fixture(base);result=a.audit(base,seal)
            self.assertEqual(result['status'],'PASS_R1_1000_SOURCE_PAIR_CUSTODY')
            self.assertEqual(result['retrieved_files'],31)
            self.assertFalse(result['numerical_QEq_qualification'])

    def test_cpu_and_export_environment_negative(self):
        for mutation in ('cpu','env','childcount','namespace','order'):
            with tempfile.TemporaryDirectory(dir=a.HERE) as d:
                base=Path(d);seal=make_fixture(base);path=base/'retrieved/stock/result.json'
                child=json.loads(path.read_bytes());parent=json.loads((base/'retrieved/result.json').read_bytes())
                if mutation=='cpu':child['cpu_user_seconds']=61
                elif mutation=='env':child['environment']['WAFERQEQ_EXPORT_DIR']='bad'
                elif mutation=='childcount':child['source_process_count']=2
                elif mutation=='namespace':child['namespace']='wrong'
                else:child['utc_finished']='2026-09-10T00:00:04+00:00'
                parent['runs']['stock']=child;write(path,child);write(base/'retrieved/result.json',parent);rebuild_wire(base)
                with self.assertRaises(ValueError,msg=mutation):a.audit(base,seal)

    def test_dump_copy_inventory_and_protocol_negative(self):
        for mutation in ('dump','input','extra','protocol','localintent'):
            with tempfile.TemporaryDirectory(dir=a.HERE) as d:
                base=Path(d);seal=make_fixture(base)
                if mutation=='dump':write(base/'retrieved/exporter/state.dump',b'different')
                elif mutation=='input':write(base/'retrieved/stock/data.water',b'wrong geometry')
                elif mutation=='extra':write(base/'retrieved/exporter/raw/waferqeq_1_1.wqeq',b'extra')
                elif mutation=='protocol':
                    p=base/'retrieved/protocol.json';write(p,p.read_bytes().replace(b'\n',b'\r\n'))
                else:
                    p=base/'launch-intent.json';value=json.loads(p.read_bytes());value['namespace']='\\home\\ubuntu\\wrong';write(p,value)
                rebuild_wire(base)
                with self.assertRaises(ValueError,msg=mutation):a.audit(base,seal)

    def test_wire_seal_and_transport_negative(self):
        for mutation in ('wire','seal','elapsed','ssh'):
            with tempfile.TemporaryDirectory(dir=a.HERE) as d:
                base=Path(d);seal=make_fixture(base)
                if mutation=='wire':
                    p=base/'transport-capture/stdout.wire.json';value=json.loads(p.read_bytes());value['files']['stock/state.dump']['sha256']='0'*64;write(p,value)
                elif mutation=='seal':seal='0'*64
                else:
                    p=base/'transport-capture/capture.json';value=json.loads(p.read_bytes());value['elapsed_seconds' if mutation=='elapsed' else 'ssh_process_count']=241 if mutation=='elapsed' else 2;write(p,value)
                with self.assertRaises(ValueError,msg=mutation):a.audit(base,seal)

    def test_log_bounds(self):
        good=b'Loop time of 1e-6 on 1 procs for 0 steps with 3000 atoms\n'
        self.assertEqual(a.check_logs(good,good,b'')['loop_seconds'],1e-6)
        for bad in (good.replace(b'0 steps',b'1 steps'),good.replace(b'3000 atoms',b'2999 atoms'),good+good,
                    good+b'WARNING: QEq convergence failed\n',good+b'ERROR: Lost atoms\n',good.replace(b'1e-6',b'nan')):
            with self.assertRaises(ValueError):a.check_logs(bad,bad,b'')
        with self.assertRaises(ValueError):a.check_logs(good,good,b'failure')


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);args=ap.parse_args()
    started=time.perf_counter();cpu=time.process_time();output=Path(args.output);output.mkdir()
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',groups=result.testsRun,
        active_wall_seconds=time.perf_counter()-started,cpu_seconds=time.process_time()-cpu,
        transcript=stream.getvalue(),auditor_sha256=a.sha((a.HERE/'audit_transport_v2.py').read_bytes()),
        scope='All output/process records synthetic; frozen input bytes only; no actual pair audit or source invocation')
    write(output/'result.json',receipt);print(json.dumps(receipt,indent=2));raise SystemExit(0 if result.wasSuccessful() else 2)
