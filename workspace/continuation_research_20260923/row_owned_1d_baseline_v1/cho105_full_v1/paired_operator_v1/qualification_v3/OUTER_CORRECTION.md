# Component qualification v3

The native candidate changes two identifier tokens, `packed` to `packed_index`, because the compiler rejects the reserved name. Arithmetic, ABI, layout and matrix artifacts are unchanged. The corrected native terminal phase remains IDLE=5.

The new candidate manifest is `9b0fb1812b3e11478edfd2344c4ffd295f9d6947c60f24584c75fdaad2c9ba02`. The new input manifest binds that candidate; its archive is byte-identical to the original fixed eight-H/eight-SUM input archive `803f7f9da710d1b7a9d6ea2b1a50084598f6f3894dd12a8753aed1bd19ae31a0`. No actual H products were evaluated to prepare this rebind.

The outer adapter requires a successful compile-v3 receipt and exact acknowledgement before any new runtime controls. It uses a fresh runtime-v3 namespace. Runtime sequence, 113 readbacks, full CSR persistence, independent arithmetic/SUM oracle, custody and numerical checks are unchanged. All v1/v2 files, fixtures and failed compile evidence are preserved.
