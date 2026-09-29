"""Independent AST and fake-process checks; no SDK, network or real subprocess."""
import time
START=time.perf_counter()
import argparse
import ast
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def check(output):
    output.mkdir(); pins={};checks=[]
    for name in ('simulator_driver.py','remote_runner.py','launch_tiny.py','base_driver.py','elf_gate.py'):
        data=(ROOT/name).read_bytes();pins[name]=hashlib.sha256(data).hexdigest()
        compile(ast.parse(data,filename=name),name,'exec')
    checks.append('All five Python sources parse and compile to code objects only')
    runner=load('independent_runner','remote_runner.py')
    launcher=load('independent_launcher','launch_tiny.py')
    driver=load('independent_driver','simulator_driver.py')
    assert driver.SEQUENCE==((1,0,0,'s'),(2,1,0,'s'),(3,1,1,'s'),(4,1,0,'t'),(5,1,1,'t'),
                            (6,1,0,'q'),(7,1,1,'q'),(8,1,0,'q'),(9,1,1,'q'),(10,0,0,'s'))
    assert runner.DEADLINE==launcher.DEADLINE
    assert runner.PARAMS==driver.PARAMS
    tree=ast.parse((ROOT/'launch_tiny.py').read_text())
    joined=next(n.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and
                any(isinstance(x,ast.Name) and x.id=='code' for x in n.targets))
    code=eval(compile(ast.Expression(joined),'<bootstrap-template>','eval'),
              {'len':len,'raw':b'synthetic','digest':launcher.digest,'REMOTE':launcher.REMOTE,'DEADLINE':launcher.DEADLINE})
    bootstrap=ast.parse(code);compile(bootstrap,'<bootstrap>','exec')
    assert sum(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='Popen' for n in ast.walk(bootstrap))==1
    assert sum(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='Popen' for n in ast.walk(tree))==1
    assert "'ConnectionAttempts=1'" in (ROOT/'launch_tiny.py').read_text()
    assert "'StrictHostKeyChecking=yes'" in (ROOT/'launch_tiny.py').read_text()
    assert "timeout=950" in (ROOT/'launch_tiny.py').read_text()
    assert "timeout=750" in code and "signal.alarm(90)" in code
    checks.append('Fixed ten epochs, geometry, deadline, one transport and one bootstrap child; bootstrap AST valid')

    class Process:
        pid=987654
        def __init__(self,*args,**kwargs):self.returncode=None
        def poll(self):return self.returncode
        def wait(self,timeout):self.returncode=0;return 0
    for case in ('success','deadline','timeout','simlog','trace','monitor','descendant'):
        folder=output/case;folder.mkdir();(folder/'logs').mkdir()
        if case=='simlog':(folder/'sim.log').write_bytes(b'x'*(1024**2+1))
        if case=='trace':
            (folder/'simfab_traces').mkdir()
            # Sparse file: this tests the sampled-size gate without generating trace content.
            with (folder/'simfab_traces/x').open('xb') as stream:stream.truncate(16*1024**2+1)
        process=Process();spawn=[];terminated=[]
        def fake_spawn(*args,**kwargs):
            spawn.append((args,kwargs));assert kwargs['start_new_session'] is True;return process
        def finish(p):terminated.append(p.pid);p.returncode=-9
        def census(pid):
            assert pid==process.pid
            if case=='monitor':raise RuntimeError('synthetic census exception')
            return 0,([999] if case=='descendant' else [])
        ticks=iter([0.,1000.,1000.,1000.,1000.]) if case=='timeout' else None
        clock=(lambda:next(ticks,1000.)) if ticks else (lambda:0.)
        limit=480
        with patch.object(runner,'ROOT',folder),patch.object(runner.subprocess,'Popen',fake_spawn), \
             patch.object(runner,'terminate_owned_group',finish),patch.object(runner,'group_rss',census), \
             patch.object(runner.time,'time',clock),patch.object(runner,'DEADLINE',100. if case=='deadline' else 999999.):
            passed=runner.command('runtime',['fake-runtime'],limit,folder)
        assert passed==(case=='success'),case
        assert len(spawn)==(case!='deadline'),case
        if case not in ('success','deadline'):assert terminated==[process.pid],case
        status=json.loads((folder/'logs/runtime.status.json').read_text())
        if case=='deadline':assert status['status']=='NOT_STARTED_DEADLINE'
        if case=='simlog':assert status['simlog_limit_exceeded'] and not status['timeout']
        if case=='trace':assert status['trace_limit_exceeded'] and not status['timeout']
        if case=='timeout':assert status['timeout']
        if case=='monitor':assert status['monitor_error'] is not None
        if case=='descendant':assert status['owned_descendants_after_exit']==[999]
    checks.append('Seven fake command paths: success/deadline/timeout/log cap/trace cap/census error/orphaned group')
    assert time.perf_counter()-START<9 and time.process_time()<9
    result=dict(status='PASS_INDEPENDENT_ORCHESTRATION_CHECKS',source_pins=pins,checks=checks,
                source_cases=0,SDK_calls=0,SSH_calls=0,real_subprocesses=0,
                wall_seconds=time.perf_counter()-START,cpu_seconds=time.process_time())
    with (output/'result.json').open('x') as stream:json.dump(result,stream,indent=2)
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    print(json.dumps(check(ap.parse_args().output),indent=2))
