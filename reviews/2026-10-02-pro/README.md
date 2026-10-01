# Pro review of the current QEq research

Use [PROMPT_TR.md](PROMPT_TR.md) as the complete Turkish review request. Its main
question is whether the exact FP32 acceptance interface solves a defensible
application need, and which smallest test would justify continuing or stopping.
The [snapshot](SNAPSHOT.md) distinguishes the latest local analytical check and
conditional plan from unchanged completed experiments.

If private GitHub access is unavailable, attach [REVIEW_PACKET.txt](REVIEW_PACKET.txt)
instead of a large archive. It contains the prompt and complete selected reports,
JSON records and source code, with no source-text truncation. The
[manifest](PACKET_MANIFEST.json) identifies each file and its origin. This is a
small reading packet, not all raw numerical evidence or a claim of new science.

`build_packet.py --verify` checks the deterministic packet against its selected
files and pinned Git sources. It does not execute scientific workers or the
preserved arithmetic checker. Running without `--verify` only creates absent
packet files and refuses to overwrite existing evidence.

The snapshot parent is `ccf4fbf921d63cc22757f95ed806cc3f80383fca`, with completed
scientific results pinned at `5272cc8678edba025f5a361977e10d5410e6d853`. This handoff
is on `research/pro-status-review-20261002-v1` and is intended for a fast-forward
update of `main`; no old branch or Release is rewritten. The repository remains
private. Repository access through a particular Pro session is not assumed.

Full raw arrays remain in the existing private Releases; start with
[evidence retrieval](../../EVIDENCE.md) and the
[lattice integration Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-lattice-certified-integration-2026-10-01).
The restoration guide's small required supplement and same-host limits still
apply. Old failed and negative studies are retained.

The prompt's explicit objective, evidence boundaries and requested deliverables
follow [OpenAI reasoning prompt guidance](https://developers.openai.com/api/docs/guides/reasoning-best-practices).
This guidance affects the prompt structure, not the scientific conclusions.
The requested 24-hour plan is conditional; no new research window, simulator
launch, purchase, storage change or external write is authorized by this packet.
