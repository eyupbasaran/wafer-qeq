# Stop a failed simulator promptly

A final bounded scan also runs after the group is known terminated and before accepting success. This covers a fatal appended during the last process wait, even with exit code zero. A final scan error rejects success; an already terminated group receives no signal.

This additive supervisor variant recognizes only newline-complete `@<integer> FATAL: ` records in the running job's own `sim.log`. It retains the complete bounded record and its observed prefix identity. A fatal record is an operational failure, never a numerical result. It does not infer failure from silence, elapsed time, warnings, host text or incomplete lines.

The existing own-process-group TERM/KILL, bounded reap, descendant census, log limits and absolute deadline remain unchanged. No retries, new process groups, remote cleanup, VM shutdown or scientific code changes are added. Compilation is unaffected. A successful runtime retains the original success requirements and adds absence of an explicit fatal record.

The previous small halo failed almost immediately in simulated cycles but its host remained blocked until the ten-minute watchdog. This change avoids that wasted wait in future separately prepared operations. No active or preserved operation is edited. Root must explicitly substitute and pin this helper in any future runtime package; old finalizers and old failures remain unchanged. Tests exercise the real command boundary using process stand-ins and the closed observed fatal log.
