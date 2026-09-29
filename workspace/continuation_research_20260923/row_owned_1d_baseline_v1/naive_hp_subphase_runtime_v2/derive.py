"""Additive19-read profiling variant; preserve all v1 source and evidence."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'naive_hp_subphase_runtime_v1'
PINS={'driver.py':'ece720e848e3a78bcc1992552fbc78a966ed0d261b8a3847a2117ec25292cbe5',
 'contract.py':'0ff7766edabd1e3bc6631b3f6335aba972a7d65cbe50c2a49d310e5ea31454d9',
 'check_session.py':'560b957c232c17079bfcd2b9fa5932cb941aa15728b3af8afc7b1bcb4677649e',
 'audit.py':'94e296162ef39f4a63189fe6e916ee677ea9fadf91e9342c6e7c321af47b9230',
 'timestamps.py':'2d1de83d6a1a795fe71435a7a71c1dd28ab8b75e77ff6f7c2f20a914c829ff38',
 'prepare_outer.py':'26406329d29cfb66dbb8cd8453ee0fca903159799d64d68fb009b0be46b37303'}
def need(v,s):
    if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(s,a,b):need(s.count(a)==1,'Exact v2 anchor '+a[:75]);return s.replace(a,b,1)
def original(n):
    raw=(BASE/n).read_bytes();need(ident(raw)['sha256']==PINS[n],'Pinned preserved v1 '+n);return raw

def outputs():
    out={}
    for n in PINS:
        s=original(n).decode()
        if n=='contract.py':
            s=once(s,'SAMPLES=((0,0),(39,0),(0,24),(39,24),(19,12),(20,12),(9,6),(30,18))','SAMPLES=()  # Eight costly optional replicas intentionally omitted in v2.')
            s=s.replace('Closed 27-read capture inventory','Closed 19-read capture inventory')
            s=once(s,'gather_replica_samples=[list(v) for v in SAMPLES],complete_gather_verified=False,',
                'gather_replica_samples=[],gather_replica_reads=0,omitted_optional_replica_reads=8,complete_gather_verified=False,')
        elif n in ('driver.py','check_session.py'):
            for a,b in [('len(records)==27','len(records)==19'),('planned_d2h_wire_bytes=736000','planned_d2h_wire_bytes=640000'),
                ('d2h_calls=27','d2h_calls=19'),("['d2h']*20","['d2h']*12"),('27 raw records exactly','19 raw records exactly'),
                ('raw_wire_records=27','raw_wire_records=19'),('all 27 raw','all 19 raw')]:s=s.replace(a,b)
            s=once(s,'complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,',
                'gather_replica_reads=0,omitted_optional_replica_reads=8,\n            complete_gather_verified=False,complete_runtime_matrix_persistence_verified=False,')
        elif n=='prepare_outer.py':
            s=s.replace('naive_hp_subphase_compile_v1','naive_hp_subphase_compile_v2')
            s=s.replace('qeq-naive-hp-subphase-compile-v1-20260923','qeq-naive-hp-subphase-compile-v2-20260923')
            s=s.replace('/home/ubuntu/qeq-naive-hp-subphase-20260923-compile-v1','/home/ubuntu/qeq-naive-hp-subphase-20260923-compile-v2')
            s=s.replace('tests-v1/result.json','tests-v2/result.json').replace('outer-tests-v1/result.json','outer-tests-v2/result.json')
            s=s.replace('naive_hp_subphase_runtime_control_v1','naive_hp_subphase_runtime_control_v2')
            s=s.replace('qeq-naive-hp-subphase-runtime-v1-20260923','qeq-naive-hp-subphase-runtime-v2-20260923')
            s=s.replace('/home/ubuntu/qeq-naive-hp-subphase-20260923-runtime-v1','/home/ubuntu/qeq-naive-hp-subphase-20260923-runtime-v2')
            s=s.replace("SCHEMA='naive-hp-subphase-runtime-v1'","SCHEMA='naive-hp-subphase-runtime-v2'")
            s=s.replace('runtime_seconds=5400,runner_seconds=5580,outer_seconds=5640,transport_seconds=5880',
                'runtime_seconds=2400,runner_seconds=2580,outer_seconds=2640,transport_seconds=2880')
            s=once(s,"v['status']='PASS_NAIVE_HP_PROFILE_READBACK_ONLY';return v",
                "v.update(status='PASS_NAIVE_HP_PROFILE_READBACK_ONLY',gather_replica_reads=0,omitted_optional_replica_reads=8);return v")
            s=once(s,"s=once(s,'d2h_calls=26','d2h_calls=27')", "s=once(s,'d2h_calls=26','d2h_calls=19')")
            s=once(s,"    p=parent();out=p.sources(receipt,memory_end,pins)",
                "    p=parent();out=p.sources(receipt,memory_end,pins)\n    remote=out['remote_once.py'].decode()\n    node=next(n for n in ast.parse(remote).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='BOUNDS' for t in n.targets))\n    remote=once(remote,ast.get_source_segment(remote,node),'BOUNDS='+repr(BOUNDS))\n    out['remote_once.py']=remote.encode()\n    launch=out['launch_once.py'].decode().replace('child.wait(timeout=5640)','child.wait(timeout=2640)').replace('time.time()+5700<deadline_epoch','time.time()+2700<deadline_epoch')\n    out['launch_once.py']=launch.encode()")
            s=s.replace("replace('6840','5640')","replace('6840','2640')")
            s=s.replace("[('6600','5400'),('6780','5580'),('6840','5640'),","[('6600','2400'),('6780','2580'),('6840','2640'),")
        compile(s,n,'exec');out[n]=s.encode()
    return out

def generate():
    made=outputs();need(not any((HERE/n).exists() for n in (*made,'derivation.json','changes.diff')),'Fresh additive v2 only')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(original(n).decode().splitlines(True),v.decode().splitlines(True),fromfile='preserved-v1/'+n,tofile='v2/'+n)) for n,v in made.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_SOURCE_ONLY',outputs={n:ident(v) for n,v in made.items()},
        d2h_calls=19,d2h_wire_bytes=640000,gather_replica_reads=0,omitted_optional_replica_reads=8,
        runtime_seconds=2400,operational_controls_generated=False,network_connections=0),f,indent=2)
if __name__=='__main__':generate()
