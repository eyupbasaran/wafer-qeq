# Independent compile adapter review

Reviewed `../compile_control_v1/derive.py`, its generated diff, and the complete
remote compiler runner. No blocking issue was identified in this source review.

- ABI4 manifest2435ff6b…68c0 is bound separately from the original initializer
  manifest. Its repeat-operator parent is8f8033d9…78d7a.
- Only kernel and layout differ from the repeat parent; PE, kernel and layout
  differ from the original operator. All1000 matrix initializer files are
  byte-identical. The original initializer gate is not misrepresented as a gate
  for the modified kernel source.
- The operation permits one compiler invocation, no runtime and no science
  entrypoint. Its1200-second compile bound and maximum2 compiler workers remain.
- All1000 ELF images are inspected, with static end at most48128 bytes, followed
  by all original matrix coefficient checks. Actual placement and full-solver
  fit remain unclaimed.
- New compile admission requires the exact matched-ordinary runtime receipt and
  ACK. The reviewed transport, failure custody and VM-on acknowledgement handling
  remain in place. No additional process ownership or signalling is introduced.

This review did not run the compiler, simulator, SSH, or any scientific case.
Native compile and runtime outcomes remain the parent agent's evidence to verify.
