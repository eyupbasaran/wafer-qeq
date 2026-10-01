"""Record clock units versus observed resolution; no scientific workloads."""
import time
from common import *
started=time.perf_counter();last=time.process_time_ns();steps=[]
while time.perf_counter()-started<.2:
    now=time.process_time_ns()
    if now>last:steps.append(now-last)
    last=now
save(HERE/'CLOCK_QUALIFICATION.json',dict(wall_clock=vars(time.get_clock_info('perf_counter')),cpu_clock=vars(time.get_clock_info('process_time')),
    positive_cpu_increments_ns=steps,minimum_observed_positive_cpu_increment_ns=min(steps) if steps else None,
    caution='Integer nanoseconds are storage units, not a claim of nanosecond CPU measurement resolution. Small component/event CPU durations may be zero or quantized; whole-shard CPU is the supporting measure.'))
