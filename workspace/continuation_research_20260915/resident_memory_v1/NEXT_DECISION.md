# Decision after the bounded memory experiments

The replicated resident pilot is still unqualified. The measurements justify
stopping small helper/copy variants for this window. They do not establish that
QEq is unsuitable for Cerebras, that one matrix row cannot fit, or that a working
resident solver would be faster. Our immediate obstacle is the complete emitted
code plus matrix/state footprint under the current mapping and validation ABI.

The ordinary specialization removed 8724--9156 raw allocated bytes versus the
original pilot without changing the protected allocation shapes. The shared
arithmetic experiment reaches 10408--10608 bytes of raw savings, but still fails
linking, its continuation threshold, and the old pilot_v layout assumption.
That smaller variant is retained as evidence, not promoted as a solved problem.

## Next hypothesis to design, not a ready experiment

Can global scalar computation be placed at a coordinator while each compute PE
keeps only its local vector work, with a smaller total footprint and acceptable
collective cost? First test the resource feasibility. A new code-size gain alone
would still be engineering progress, not a research contribution.

The current successful-path source performs the same 19 divisions and three
square roots on every compute PE. Their operands are completed global sums or
previous global scalars. Local multiply/add vector operations remain distributed.
The source-derived scalar phase map is:

| Operation | Collective-result phases | Count in two updates |
| --- | --- | ---: |
| Initial residual projection mean | 0, 1 | 2 divisions |
| Constrained-preconditioner scalar | 4, 14 | 2 divisions |
| Search-direction projection mean | 6, 7, 16, 17 | 4 divisions |
| Hp projection mean | 9, 19 | 2 divisions |
| Alpha | 10, 20 | 2 divisions |
| Updated-residual projection mean | 11, 12, 21, 22 | 4 divisions |
| Relative-residual ratio | 13, 23 | 2 divisions |
| Beta | 15 | 1 division |
| Initial and updated residual norms | 2, 13, 23 | 3 square roots |

Evidence is kernel.csl lines661--691,740--745 and795--912 in the preserved
ordinary candidate. This map concerns the intended successful path; early
failure/checkpoint paths must remain explicitly modeled in a replacement.

The existing collective derivative calls f_before_root_broadcast only on its
right-bottom PE after reduction and before broadcast. The current pilot hook
only returns pilot_armed. This offers a possible integration point, not a ready
solution. It is our existing derivative hook, not an SDK novelty claim.

Required design checks before code or a remote run:

1. Budget the coordinator as well as compute PEs. Moving scalar work to the
   current root can merely move the bottleneck: that root still holds a matrix
   block and all local work. A separate lightweight coordinator may be required.
   Its layout, routes, occupancy and communication cost must be counted.
2. Derive a phase-exact packet contract. Keep original sums and participation/
   error fields. Carry scalar results, needed intermediate sqrt values, and any
   error/counter information that the old per-PE diagnostics relied on. Extra
   words and possible rounds are real costs; zero additional rounds is a design
   goal to test, not an established result.
3. Preserve failure timing/order. Publishing a root arithmetic error in the
   current collective could terminate earlier than the original next-collective
   error check. Signed zero, subnormals, invalid division, counter masks and
   partial captures need the same explicit treatment as the successful path.
4. Review shared hardware-resource lifetimes. pilot_src0 and collective src0
   both use DSR1. bcast_configure changes routing, not DSRs; broadcast_to_all
   subsequently reloads destination and src1 descriptors after the hook. This
   source observation is favorable but does not complete a divide/sqrt scratch,
   teardown, reentry, or asynchronous-lifetime proof. Never start another
   collective from the synchronous hook.
5. Use fresh source/schema versions and an explicit ABI review. If exact scalar
   replacement is allowed, authenticate the split objects, sizes, ranges,
   initialization and source relationship. Do not reduce the reserve or bypass
   missing-state checks merely to obtain a pass. Removing diagnostics is a
   different proposed contract and is not authorized by this window's rules.

## Measurement sequence and stop rules

First complete source/resource review locally. Then, under a new bounded VM
window, compile representative compute owners AND the proposed coordinator.
A selected stub grid remains compile-only. Require a complete genuine-grid
compile, all-PE static/ABI checks and dynamic call-chain review before running
the two-update pilot. Replay full numerical and communication captures against
the existing independent oracle. Paid convergence/acceptance checkpoints remain
separate required solver work after the two-update pilot.

Only a validated resident implementation can support an end-to-end comparison
against the host-orchestrated baseline. Count all scalar, collective, transpose,
validation and acceptance work. Matched matrix, stopping criteria and trace
semantics are mandatory. A single 3000-row simulator case cannot establish broad
scaling or hardware performance; later cases must vary size and structure.

If the coordinator also fails its resource budget or introduces enough extra
communication to erase an end-to-end benefit, reassess the resident architecture
before more compiler tweaking. Do not describe scalar centralization, standard
PCG, the SDK SpMV or all-reduce as new methods. Any eventual novelty claim needs
a focused related-work review and measured evidence; this note makes none.

All remote work from the current window is complete and retrieved. The heartbeat
is paused; no new compile has the required 660-second margin before13:15UTC.
The user approved stopping the VM. Restart and a fresh time window require a
new user instruction. This proposal is not a launched campaign or approval to
change the protected scientific/diagnostic contract silently.
