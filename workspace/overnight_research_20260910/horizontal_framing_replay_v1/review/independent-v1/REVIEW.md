# Independent replay prelaunch review

No remaining concrete prelaunch blocker was found in the reviewed sources. Eight local tests passed in [evidence-v1/result.json](evidence-v1/result.json). They execute no process, import no SDK runtime, and cannot prove compiled transfer semantics.

The independent golden constructs full 24-element source buffers, explicitly copies the transmitted slices into poisoned sink buffers, and checks all 536 returned words for each mode. It rejects an individually flipped bit at every output-word location, giving 1,072 negative corruptions across the two modes. The fake-runtime tests check the explicit COL_MAJOR wire index `2*word + owner`, all 544 captured words including two configuration echoes, no-output rejection, a failed prepare echo preventing start, preservation of an incomplete D2H, and SDK-stop error capture. Only the four-word run configuration is uploaded; expected results are never uploaded as outputs.

Mocked complete runner tests check one compile and two distinct mode sessions, each requested at most once. Ordinary mode-0 content failure or timeout permits the predetermined mode-1 control. Compile failure prevents both sessions. Deadline refusal, trace files, log/trace limits, monitor errors, process-termination errors, trace-inventory errors and an SDK-stop failure prevent mode 1.

## Issue found and corrected

The original runner did not inspect the driver's captured `stop_error`. It could therefore request mode 1 after SDK shutdown failed in mode 0. The parent corrected this by reading `capture.json`, retaining `sdk_stop_error` in the control receipt, and returning `STOPPED_SDK_STOP_FAILURE`. The independent negative test confirms that no second runtime command is requested in this case. This is separate from the process watchdog's `termination_error`.

## Source and launch assessment

I read the entire replay PE/layout, driver, runner and launcher. The PE state machine follows the selected native-style header/rows/values sequence, explicit DSR pairs, UTs and queue numbers. Buffer lengths and offsets remain within the fixed 24-element allocation for the declared valid inputs. The receiver records the raw bad header before applying capacity containment; nonzero errors cannot pass the golden check. Source and destination histories include inactive tails. Preparation is acknowledged before the host starts traffic. Static routes require no asynchronous runtime initialization barrier in this two-PE source/sink construction.

The launcher uses a fresh namespace and one SSH process; the package is authenticated before extraction, and retrieved files are hashed and exclusively created. The reviewed runner has one 120-second compiler bound and two separately declared 90-second runtime bounds, under the 420-second outer-runner and 570-second transport envelopes. Its log and trace limits remain sampled stop thresholds, not hard disk quotas. This review tested the two-control decision logic with fake commands; it did not rerun a real watchdog, compiler or launcher.

Successful replay would qualify this isolated pattern only. The source-only/sink-only topology omits simultaneous native receive/forwarding, opposite-direction traffic, native memory layout and the vertical/computation stages. It supplies no SpMV result or timing claim. If only the equal-extents arm succeeds, a separately reviewed native regression is still necessary.

## Reviewed identities

- Driver: `16c708056604bd222a0fab68a35674122fe5cf5afaf59d5311e758dead4389a1`
- Runner: `7da41a35e384217bcc61f1a206e6023fd6839388509ae85e46d0a28626cdc006`
- Launcher: `ca23ac9a2d6a6115130a83645785ed3f26c0ad46affcb747d028e01cca79a12d`
- PE source: `4a187058a7cdcc58d37be1529eec78e81c621c6335165db838fd35feb91a28ac`
- Layout: `78c191bf917bc56cc50cafc16b186f5eb9c544932c6fead73cecd7bff2431d41`
- Recheck: `115a914ccc53266096af644612764ce6c10096a2719db6e2367f36ce4914e142`

All six identities matched before and after the tests. The PE license-header addition changes its hash from the earlier draft, with the transfer code unchanged. Existing native sources, prior diagnostics and prior evidence were preserved.
