"""Route path-bound historical replay modules to their detached source lane.

These six modules bind predecessor bytes at repository-relative source paths.
Running them against the live Experiment 017 successor tree is intentionally
invalid.  ``tools/historical_source_overlay.py run-tests`` materializes and
runs them with the exact predecessor bytes; the default test collection covers
the current source generation.
"""

collect_ignore = [
    "test_e1_blind_cohort_amendment_v2.py",
    "test_e1_blind_cohort_freeze.py",
    "test_experiment010_cmps_exact_corpus.py",
    "test_experiment012_frontier_scheduler_a1.py",
    "test_experiment013_frontier_scheduler_a11.py",
    "test_work_counters_a12.py",
]
