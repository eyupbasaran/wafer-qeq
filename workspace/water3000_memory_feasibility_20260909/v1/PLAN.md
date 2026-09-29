# Exact-water3000 per-PE memory feasibility

Authorized continuation: start the next bounded research step after the exact
water3000 starting-frame source qualification. Preserve all old code, versions,
reports and source evidence. Work in this new namespace.

## Question

Under one common rows-per-PE and storage contract, can resident matrix storage,
local two-RHS solver vectors, halo buffers, communication metadata, local block
factors, scratch and compiled code coexist within 48 KiB per PE?

Compare identity, coordinate Morton and the existing standard strength grouping.
Use the exact source-qualified frame and inspect the existing implemented code
separately from proposed halo/backend designs. No speedup follows from byte counts.

## Bounded steps

1. Authenticate the source qualification and its CSR/vectors. Inspect current
   kernel global allocations, compiled ELF evidence and communication ownership.
2. Count per-owner quantities for rows-per-owner 3, 6 and 12; include exact
   global padding when the current implementation requires it. Preserve owned
   rows, local/remote nonzeros, unique halo inputs and outbound use counts.
3. Separate three levels: current implemented backend; minimum numerical/storage
   requirement; explicit proposed halo contract with unqualified code/stack and
   routing. Do not add maxima from different owners and call them one observed PE.
4. Account FP32 values, u16/u32 indices, both RHS, factors, permanent/transient
   buffers and liveness. Include required alignment. Resource exclusions must
   be named. A compiled section end is not a stack bound.
5. Independent count/formula checks and negative tests. Reject infeasible
   configurations; retain uncertainty where a backend has not been compiled.
6. Write an inspectable script, machine-readable per-owner results, and concise
   decision record. Do not declare device fit from host counts alone.

No SSH, compilation or simulator launch is part of this initial local audit.
If a useful compile gate remains, specify its scope and tell the user the VM is
needed before attempting it. No physical hardware, old sealed wrapper, cleanup,
new scientific trajectory, performance campaign or 48-hour campaign.
