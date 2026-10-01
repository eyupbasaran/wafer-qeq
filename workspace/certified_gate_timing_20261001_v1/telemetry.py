"""Nested GC observation, exact integer phase ledger; no controller references."""
import gc,time
from contextlib import contextmanager
class Meter:
    def __init__(self):
        self.scope='orchestration';self.arm=None;self.step=None;self.events=[];self.pending=[];self.attached=False
    def callback(self,phase,info):
        wall=time.perf_counter_ns();cpu=time.process_time_ns()
        if phase=='start':
            self.pending.append(dict(wall_start_ns=wall,cpu_start_ns=cpu,generation=info['generation'],scope=self.scope,arm=self.arm,step=self.step))
        else:
            if not self.pending:raise RuntimeError('GC stop without start')
            event=self.pending.pop();event.update(wall_stop_ns=wall,cpu_stop_ns=cpu,
                wall_ns=wall-event['wall_start_ns'],cpu_ns=cpu-event['cpu_start_ns'],
                stop_scope=self.scope,collected=info.get('collected',0),uncollectable=info.get('uncollectable',0))
            self.events.append(event)
    def start(self):
        assert not self.attached;gc.callbacks.append(self.callback);self.attached=True
    def close(self):
        assert self.attached and not self.pending;gc.callbacks.remove(self.callback);self.attached=False
    @contextmanager
    def phase(self,label,walls,cpus):
        assert self.scope=='orchestration','No overlapping paid phases'
        self.scope=label;wall=time.perf_counter_ns();cpu=time.process_time_ns()
        try:yield
        finally:
            cpu_end=time.process_time_ns();wall_end=time.perf_counter_ns();self.scope='orchestration'
            walls[label]=walls.get(label,0)+wall_end-wall
            cpus[label]=cpus.get(label,0)+cpu_end-cpu
