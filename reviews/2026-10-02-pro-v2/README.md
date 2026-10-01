# Updated Pro handoff: separate CONP/ME feasibility

Use [PROMPT_TR.md](PROMPT_TR.md) as the current review request. The new
[local decision](../../workspace/conp_neutrality_feasibility_20261002_v1/DECISION.md)
is a source-grounded software-consistency lead, not a publication, physical
failure, speedup or revival of the old FP32 application claim. The old E1 gate
did not pass within its reviewed scope.

This additive branch is `research/conp-neutrality-feasibility-20261002-v1`,
based on `cb47bf56748602474bca95836eb44875f904a1ef`. Old branches, evidence,
Releases, prompts and numerical contracts are retained. The upstream files
are pinned, byte-identical and retain their original GPL license/notices.
Do not execute downloaded example scripts as part of reading this handoff.

If private GitHub access is unavailable, upload [REVIEW_PACKET.txt](REVIEW_PACKET.txt).
It includes this new prompt, the full previous compact packet (clearly marked
historical context), new decision/protocol/code/result files, and explicitly
selected source-line excerpts. It does not contain all raw historical arrays,
all upstream source or the two complete upstream input datasets. Those small
upstream inputs and source files are available in Git. Complete historical raw
evidence remains in the private Releases indexed by `EVIDENCE.md`.

`PACKET_MANIFEST.json` records the packet's exact selection and hashes.
`build_packet.py --verify` checks text assembly only; it does not execute either
diagnostic, upstream source or a solver. Saved diagnostic scripts retain their
original deadline and no-overwrite guards; archival custody is not permission
to rerun them after the bounded window.

The prompt uses clear goals, limits and a defined output contract following
[official OpenAI prompting guidance](https://developers.openai.com/api/docs/guides/reasoning).
No particular Pro model's availability or repository access is assumed.
