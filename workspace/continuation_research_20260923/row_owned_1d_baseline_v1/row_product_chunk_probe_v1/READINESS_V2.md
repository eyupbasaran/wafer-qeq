# Preserved source milestone; no native run admitted today

CSL preview and v1 source/tests remain byte-identical to SOURCE_FREEZE.json.
Additive audit_saved_v2.py fixes the two identified local audit gaps: it requires
the exact ordered16-entry upload/pre-read/start/post-read grammar, and loads
NPZ archives only from bytes whose identities were checked. It rehashes all
session/result/raw/input-manifest and frozen source bytes before returning.
The caller must supply exact session/result/input-manifest hashes. Input-only
identities must equal the fixed fixture; the oracle stays local. Tiny tests run
the complete driver stand-in and reject reordered operations, wrong input/hash,
and a file mutation occurring after initial authenticated NPZ decoding.

This still does not implement native custody. Before any future native run:
freeze an input-only manifest and source package; authenticate actual compiled
source/params/ELFs/fit; verify the exact runtime package/session/result/source
and input manifest against the returned receipt; require completed exact ACK,
clean simulator fatal status and closed output inventory. Pin v2 auditor/tests
in that outer admission. The local result deliberately keeps native_custody_joined
false. Neither the SDK stand-in nor source review is native qualification.

Use full scalar/chunk intervals including pack/setup/product recording/checks/
reduction. Fixed scalar-first order and product-log instrumentation remain known
limitations. No FMUL-only or accepted-solve speed claim. The reviewed600/780/840
plus180-second publication option does not justify a late launch or cap change;
retain the present artifact as uncompiled/unrun if full admission cannot fit.
