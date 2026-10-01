# Combined exact-filter and solver evidence

package.py creates a lossless content-addressed archive; component_archive_check.py joins all1828 component decisions and80 timing pairs, and the primary checker joins all840 solver endpoints and frozen dependencies. Both checks cover every blob but do not rerun arithmetic. restore.py extracts only to a fresh path; full restoration is not repeated during publication.

publish.py and sync_followup.py use a fresh private branch/tag, preserve old refs, and verify remote size/digest/manifest before recording success. GitHub archival publication is not peer-reviewed publication or a novelty claim. Previous source failure and every old result remain preserved.
