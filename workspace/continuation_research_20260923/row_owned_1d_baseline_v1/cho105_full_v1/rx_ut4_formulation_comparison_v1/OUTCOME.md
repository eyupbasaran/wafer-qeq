# Corrected two-formulation comparison

Both cold CHO105 frame0 solves passed the unchanged online and independent endpoint gates after making RX microthread4 explicit in all four receive directions. Transmit remains on microthread2. No arithmetic, input or clock boundary changed.

| Formulation | Resident interval, cycles | Useful H products | Physical H traversals | True projected relative residual |
|---|---:|---:|---:|---:|
| Projected, ABI6 |3,267,182|53|53|4.60488654e-7|
| Centered paired auxiliary, ABI8 |4,963,799|97|51|2.12220448e-7|

Projected uses34.1798% fewer cycles in this one matched simulator observation, a centered/projected ratio of1.51929. The interval excludes host transfers and cold local initialization. Both variants' complete captured nonclock words match their own accepted original versions. The two corrected capture archives also retain their parent archive hashes; the explicit receive-microthread correction did not change this observed result.

This is reproduction of an existing development-case advantage under corrected communication allocation. It is not a new algorithm, a statistical performance estimate, a physical-hardware result, a whole-application speedup or a general ranking of formulations. The corrected comparison removes one identified qualification concern; it does not supply larger-system integrated performance or independent chemistry.

Evidence: comparison result-v2.json SHA53b817f35a1e5d764e9708c27c7c694e3ba32401f23c87bff050a9490c905bc5. Projected final82ec73778159e3ad01a439bfcb691dc1032f1bb4231339944f47307484aa4537; centered finale7d112b29a9bae44e310e0fb0391f8b342aa5d96caf238f41635088bc083376f. Centered runtime receipt67a13777cf8741eae29e8f70b943be863283d7ebe2009213823c700652a6d2a0,126files,506.91host seconds, exact ACK verified requested=false/deadline=null. The host seconds are orchestration duration, not device performance.
