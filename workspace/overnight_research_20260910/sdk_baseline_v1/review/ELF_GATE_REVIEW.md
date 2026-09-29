# Stored-image memory gate

The helper permits a bounded simulator correctness check when the compiled parameter echo is exact and every stored image passes its low-address static-memory checks. It requires no one-file-per-PE convention. Numerical readback across every requested PE remains a separate execution gate.

`elf_gate.py` SHA-256: `6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833`.

Call `inspect_build(build, expected_params, fabric_width=47, offset_x=4, offset_y=1)` for the proposed 40-by-25 case. `expected_params` must be the closed, independently prepared parameter dictionary, including `pcols=40` and `prows=25`. The returned status is `PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO`; it is deliberately narrower than whole-program or runtime qualification.

The helper parses ELF64 little-endian headers, checks all section/program-table and file-payload bounds, checks non-overlapping allocated low-address sections against 49,152 bytes, checks low-address PT_LOAD extents, and requires PT_LOAD records. Compute images require nonzero low-address text. All recursive stored ELFs are inspected, including east/west I/O images. The preserved build contains two legitimate I/O images with zero-length text and a task table; that exception applies only outside the main compute `bin` directory.

The pinned prior retrieval manifest authenticates the inspected 34 stored ELF images and parameter echo. Twenty compute images contain 105 distinct PT_LOAD `p_paddr` tokens. Their per-token load templates repeat within each image, and tokens are disjoint across compute images. The candidate decoding `linear=p_paddr>>40`, followed by remainder/division by fabric width 22, reproduces the requested 15-by-7 rectangle at offset (4,1). This is structural evidence for image sharing. The coordinate encoding has not been authenticated against an authoritative SDK definition and is **not** a gate condition. A deliberately wrong fabric-width guess remains a static-memory PASS while reporting candidate coverage false.

The prior compute images end at 16,272–16,496 bytes. Across compute and I/O images, the largest low-address end is 35,952 bytes. These are observations on the preserved 105-row compilation, not predictions of the 3000-row build. High-address hardware/configuration sections are listed separately. Static section gaps do not prove stack/spill allowance, routing progress, complete runtime materialization, or numerical correctness.

Fifteen local tests pass. They cover the authenticated grouped build, the zero-text I/O distinction, absent PT_LOAD, truncated/header/payload/string-table bounds, section overflow/overlap, and wrong/missing parameters. The first local test report is preserved: requiring nonzero text in every I/O image was too strict and was corrected after inspecting those exact images. Tests mutate bytes in memory; no preserved build was modified. No SDK, compiler, simulator, or SSH operation was performed by this review.
