# Verification notes

The first custom-policy simulation used CLI file expansion for a list-of-strings
argument and was rejected as invalid content. AWS Access Analyzer accepted the
unchanged policy with no findings. Sending an explicit JSON list containing the
policy string then succeeded. The policy itself was not relaxed.

The first live verifier passed target start/stop dry-runs and the target
termination-denial probe, then stopped when AWS rejected the all-zero alternate
instance ID as InvalidInstanceID.Malformed. That result does not prove the
alternate-target denial. The subsequent probe changes only that test identifier
to a syntactically ordinary, non-target ID ending in831 instead of830. It remains
a --dry-run request; no real instance lifecycle request is issued by this test.
The dedicated IAM policy and credentials remain unchanged.

The corrected, non-target ID returned InvalidInstanceID.NotFound. AWS therefore
did not supply an authorization verdict for that nonexistent target. The final
record explicitly labels this probe inconclusive; it does not count it as a
denial or as evidence of a real second VM. Other-target restriction is grounded
in the exact installed policy readback and the offline semantic tests. No extra
VM was created to test this, and no other user's VM was selected for a probe.
Target start/stop permissions and target termination denial are tested live.
