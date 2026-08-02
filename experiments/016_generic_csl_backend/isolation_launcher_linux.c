/*
 * Experiment016 native isolation launcher skeleton.
 *
 * This source is intentionally non-operational.  It fixes the prospective
 * ABI and makes the current binary fail before C code reads caller state,
 * opens a path, creates a namespace, spawns a process, or writes output.
 * It is not an isolation implementation or an execution trust root.
 */

#if !defined(__linux__)
#error "Experiment016 isolation launcher is Linux-only"
#endif

#if !defined(__STDC_VERSION__) || (__STDC_VERSION__ < 201710L)
#error "Experiment016 isolation launcher requires C17"
#endif

enum exp016_launcher_constant {
    EXP016_LAUNCHER_ABI_VERSION = 2,
    EXP016_PROTOCOL_VERSION = 2,
    EXP016_EXIT_DISABLED = 78,
    EXP016_FD_CANONICAL_REQUEST = 3,
    EXP016_FD_CONTROL_SOCK_SEQPACKET = 4,
    EXP016_FD_SEALED_SOURCE_ROOT = 5,
    EXP016_FD_FRESH_CAMPAIGN_ROOT = 6,
    EXP016_FD_APPTAINER_EXECUTABLE = 7,
    EXP016_FD_SDK_SIF = 8,
    EXP016_FD_EXECUTABLE_CLOSURE_MANIFEST = 9,
    EXP016_EXPECTED_FD_COUNT = 7,
    EXP016_NATIVE_LAUNCHER_READY = 0,
    EXP016_FD_PINNED_EXECUTION_READY = 0,
    EXP016_PRIVILEGED_HOST_QUALIFIED = 0,
    EXP016_INERT_PROBE_OPERATION_READY = 0,
    EXP016_COMPILE_OPERATION_READY = 0
};

_Static_assert(EXP016_LAUNCHER_ABI_VERSION == 2, "ABI version changed");
_Static_assert(EXP016_PROTOCOL_VERSION == 2, "protocol version changed");
_Static_assert(EXP016_FD_CANONICAL_REQUEST == 3, "request FD changed");
_Static_assert(
    EXP016_FD_CONTROL_SOCK_SEQPACKET == 4,
    "control socket FD changed"
);
_Static_assert(EXP016_FD_SEALED_SOURCE_ROOT == 5, "source root FD changed");
_Static_assert(
    EXP016_FD_FRESH_CAMPAIGN_ROOT == 6,
    "campaign root FD changed"
);
_Static_assert(
    EXP016_FD_APPTAINER_EXECUTABLE == 7,
    "Apptainer executable FD changed"
);
_Static_assert(EXP016_FD_SDK_SIF == 8, "SDK SIF FD changed");
_Static_assert(
    EXP016_FD_EXECUTABLE_CLOSURE_MANIFEST == 9,
    "closure manifest FD changed"
);
_Static_assert(
    EXP016_FD_EXECUTABLE_CLOSURE_MANIFEST
        - EXP016_FD_CANONICAL_REQUEST
        + 1
        == EXP016_EXPECTED_FD_COUNT,
    "FD role interval changed"
);
_Static_assert(EXP016_NATIVE_LAUNCHER_READY == 0, "launcher gate enabled");
_Static_assert(
    EXP016_FD_PINNED_EXECUTION_READY == 0,
    "FD execution gate enabled"
);
_Static_assert(
    EXP016_PRIVILEGED_HOST_QUALIFIED == 0,
    "host qualification gate enabled"
);
_Static_assert(
    EXP016_INERT_PROBE_OPERATION_READY == 0,
    "inert probe gate enabled"
);
_Static_assert(
    EXP016_COMPILE_OPERATION_READY == 0,
    "compile operation gate enabled"
);

int
main(void)
{
    /*
     * Keep this unconditional.  No compiler flag or caller input can turn
     * this skeleton into an execution path.
     */
    return EXP016_EXIT_DISABLED;
}
