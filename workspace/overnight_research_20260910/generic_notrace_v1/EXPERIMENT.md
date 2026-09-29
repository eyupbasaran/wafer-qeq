# Trace suppression control

The generic64 operation passed, but default simulator tracing wrote5,214,824,504
bytes to two stream files. All files remain preserved locally and remotely.
The599.8MB compressed retrieval added substantial overhead. No device
performance claim is based on these orchestration durations.

This control copies the exact captured compiled build and fixture into a new
namespace, with no compiler invocation. The only runtime-driver change is
SdkRuntime(..., suppress_simfab_trace=True). All13 output arrays and1,536
arithmetic values must remain bit-identical and pass the same numerical bounds.

The official SDK1.3 API documents this keyword and its defaultFalse value:
https://cerebras-sdk-docs-130.netlify.app/api-docs/sdkruntime-api .
This older documentation establishes intent, not installedSDK2.10 support.
The control tests actual constructor acceptance, completed numerical outputs,
and absence of generated trace files under the installed authenticated image.

One SSH connection, one fresh namespace, no compiler, one runtime session and
one entrypoint launch;300-second runtime limit and absolute05:00UTC deadline.
A16MiB sampled trace-growth threshold triggers termination of only this
operation's owned process group; sampling and shutdown can overshoot it.
Full files remain in the remote namespace; no cleanup.
Retrieval excludes traces and files over32MiB, with a256MiB payload budget,
while preserving a streaming-SHA inventory with explicit exclusions.
The two small inventory/manifest files are added outside that payload budget.
No excluded evidence is represented as locally retrieved.

This is an instrumentation/resource control, not a speedup experiment. A
successful result permits a bounded full-source run without uncontrolled trace
generation. It does not establish full-water fit or runtime completion.
