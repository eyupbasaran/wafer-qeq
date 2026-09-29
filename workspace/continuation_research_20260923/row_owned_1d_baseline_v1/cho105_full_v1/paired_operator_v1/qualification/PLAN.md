# Fixed ABI7 component qualification

This is one component session, not a QEq solve or timing benchmark. Compile and
SDK execution remain deferred until the parent reviews these sources and supplies
the completed scalar-profile receipt and ACK. The candidate is `cb0517298b9806fd74fda8a41fd2e1a902fee86f496f02f786981d299f98386c`.

One cold SDK load/run executes eight H calls. Arithmetic 0 uses masks 3,2,1,3;
arithmetic 1 repeats masks 3,2,1,3. H epochs are 1 through 8. A guarded four-word
SUM follows every H. Inputs are fixed in `fixture.py` before execution; repeated
mask-3 inputs within each arithmetic mode are identical. Inactive vector slots
contain a NaN poison and must be ignored. Active words are finite normals or
signed zeros. SUM patterns include source-order-sensitive large cancellation in
both lanes; inactive SUM lanes use positive zero.

Every H is followed by all-35-PE output, input, config, status, lifecycle,
PRECHECK/READY/DONE and full 210-word replica readback. Each SUM reads its input,
four result words, status and unchanged H lifecycle. Full CSR values, columns
and row pointers are read before the first call and after the final SUM.
Initial H/SUM control state is read once. Thus the fixed plan is 113 D2H calls,
425,320 widened wire bytes, and 24 H2D calls / 12,320 bytes. Raw widened u16
wire data are retained; canonical u16 values use the low 16 bits.

The device receives inputs and static matrix only, never expected H/SUM answers.
The local independent audit reproduces separately rounded FP32 naive and
Neumaier rows, the exact SDK 7x5 SUM association, all output/sentinel bits,
all replicas including unused-half zeroing, guard/census/status words, complete
CSR persistence and call ordering. Any protocol failure stops further calls;
one SDK stop attempt preserves partial captures. No retry is allowed.

The SDK bound is 1,200 seconds, with inherited finite outer/publication margins
and the 19:00 UTC hard deadline. Compile is one 1,200-second invocation with two
workers, 35 exact CSR initializer proofs, and the existing 48,128-byte static
memory ceiling. No complete auxiliary solver fit, acceptance, speedup, physical
hardware performance, or general asynchronous correctness follows from this test.
