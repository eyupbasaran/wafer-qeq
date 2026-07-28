# Experiment 017 primary-sham preregistration README correction

This is a documentation-only correction for the committed bundle
`evidence/experiment017-primary-sham-portfolio-20260727`.

The sealed `README.md` has SHA-256
`3129108b25bf8d541f8a4664fe2cdd905b1d18bc0e85e18cb4a38a39904978b6`.
Five intended digest substitutions were emitted as literal PowerShell object
expansions, and the opening reproduction fence was emitted as a tab followed
by `ext`. The original is preserved byte-for-byte because it is named by the
bundle checksum manifest.

The intended digest lines are:

- Manifest inner SHA-256:
  `eab5c6a223ea0009a20137c4bbb2c88a8c129ed2d0181d84994b6cbffb460693`
- Manifest file SHA-256:
  `e8efd824c232265e7f8db78a16da07615e8c768dba99a2eeaf00d79d3f787d29`
- Producer semantic-source closure SHA-256:
  `ad68925a2f0c658bfd9eb41a99f168ae02bacaf36f5401f103ab7c490e59088a`
- Independent verification SHA-256:
  `eb9009dc6096b0b0108a00c7c5f2a4e752fe9772dec8421081d1de580848aba5`
- Independent verifier source SHA-256:
  `70ac6a5d4bd075b028962f597c9d715a82b78e1b2bdf08a570c7a638c381df3c`

The intended reproduction block is:

```text
python tools/build_experiment017_primary_sham_portfolio_manifest.py \
  --output <bundle>/primary-sham-portfolio-manifest.json

python tools/verify_experiment017_primary_sham_portfolio_manifest.py \
  --manifest <bundle>/primary-sham-portfolio-manifest.json
```

This correction changes no manifest field, candidate identity, exclusion,
optimizer arm, source binding, verification result, scientific claim, or
evidence-eligibility flag. The sealed manifest and independent verification
continue to reproduce exactly.
