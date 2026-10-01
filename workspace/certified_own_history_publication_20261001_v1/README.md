# Own-history evidence publication

`package.py` creates and verifies a lossless content-addressed archive containing complete new evidence and its input dependencies. `restore.py` validates and extracts only to a new directory. `publish.py` checks private ownership, exact parent revision, immutable prior refs and remote asset digest before reporting success. `sync_followup.py` appends only verified receipts and the unique inline source receipt.

`TOOL_LINEAGE.json` records initial mechanical generation hashes. A subsequent explicit package-only addition includes every saved source named by PROPAGATION.json; final package source bytes are pinned by MANIFEST.json. No scientific source or numerical contract was modified after qualification.

Archive verification is byte/census verification, not an arithmetic rerun or fresh full restore. All prior releases remain available. GitHub archival publication does not imply peer-reviewed or publication-quality novelty.
