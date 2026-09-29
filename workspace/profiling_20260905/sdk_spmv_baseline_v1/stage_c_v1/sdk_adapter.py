"""Blocking simulator adapter for the frozen Stage-B correctness protocol.

No import-time SDK dependency, endpoint argument, compilation, timing retrieval,
retry, evidence storage or scientific acceptance policy. The caller owns those
preflight gates and runs the authenticated protocol inside simulator_session.
Injected test doubles are orchestration tests, never device evidence.
"""
from contextlib import contextmanager
import os
from types import MappingProxyType

import numpy as np

WIDTH, HEIGHT = 15, 7
# Each pair is (per-PE scalar extent, host staging dtype).
ARRAYS = MappingProxyType({
    'mat_vals_buf': (105, np.dtype(np.float32)),
    'mat_rows_buf': (105, np.dtype(np.uint32)),
    'mat_col_loc_buf': (7, np.dtype(np.uint32)),
    'mat_col_len_buf': (7, np.dtype(np.uint32)),
    'mat_col_idx_buf': (7, np.dtype(np.uint32)),
    'y_rows_init_buf': (15, np.dtype(np.uint32)),
    'local_nnz': (1, np.dtype(np.uint32)),
    'local_nnz_cols': (1, np.dtype(np.uint32)),
    'local_nnz_rows': (1, np.dtype(np.uint32)),
    'x_tx_buf': (1, np.dtype(np.float32)),
    'y_local_buf': (1, np.dtype(np.float32)),
})
ENTRYPOINTS = frozenset(('f_enable_tsc', 'f_spmv'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_sdk():
    """Called only after the caller's preflight succeeds; no physical endpoint."""
    from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime, MemcpyDataType, MemcpyOrder
    return SdkRuntime, MemcpyDataType, MemcpyOrder


class SessionCleanupError(RuntimeError):
    """Retain both failures if shutdown also fails during exception unwinding."""
    def __init__(self, primary_error, stop_error):
        self.primary_error, self.stop_error = primary_error, stop_error
        super().__init__('Simulator session failed ({!r}); its sole stop attempt also failed ({!r})'
                         .format(primary_error, stop_error))


class SdkBackend:
    """Fixed-fixture wire adapter; every operation blocks and copies host data."""
    def __init__(self, runner, memcpy_data_type, memcpy_order):
        self._runner = runner
        self._live = True
        self._types = {np.dtype(np.float32): memcpy_data_type.MEMCPY_32BIT,
                       np.dtype(np.uint32): memcpy_data_type.MEMCPY_16BIT}
        self._order = memcpy_order.COL_MAJOR
        # Resolve only these eleven arrays. No timing symbols are resolved.
        self._symbols = {name: runner.get_id(name) for name in ARRAYS}

    def _check(self, name, wire):
        require(self._live, 'Simulator backend is closed')
        require(isinstance(name, str) and name in ARRAYS, 'Disallowed array symbol')
        extent, dtype = ARRAYS[name]
        require(isinstance(wire, np.ndarray) and wire.dtype == dtype
                and wire.shape == (WIDTH * HEIGHT * extent,), 'Wrong wire shape or dtype: ' + name)
        return extent, dtype

    def _kwargs(self, dtype):
        return dict(streaming=False, data_type=self._types[dtype],
                    order=self._order, nonblock=False)

    def upload(self, name, wire):
        extent, dtype = self._check(name, wire)
        if dtype == np.dtype(np.uint32):
            require(not np.any(wire & np.uint32(0xFFFF0000)), 'H2D uint16 staging has nonzero upper bits')
        # Isolate the caller's arrays even if a binding unexpectedly mutates its argument.
        staging = np.array(wire, dtype=dtype, order='C', copy=True)
        self._runner.memcpy_h2d(self._symbols[name], staging, 0, 0, WIDTH, HEIGHT,
                                extent, **self._kwargs(dtype))

    def download(self, name, template):
        extent, dtype = self._check(name, template)
        # A no-op/incomplete D2H must not simply return expected input values.
        poison = np.nan if dtype == np.dtype(np.float32) else np.uint32(0xFFFFFFFF)
        staging = np.full(template.shape, poison, dtype=dtype)
        self._runner.memcpy_d2h(staging, self._symbols[name], 0, 0, WIDTH, HEIGHT,
                                extent, **self._kwargs(dtype))
        # Preserve all D2H bits, including undefined upper16, for raw capture.
        # The frozen harness owns echo normalization and finite/numerical checks.
        return staging

    def launch(self, name):
        require(self._live, 'Simulator backend is closed')
        require(isinstance(name, str) and name in ENTRYPOINTS, 'Disallowed entrypoint')
        self._runner.launch(name, nonblock=False)

    def _invalidate(self):
        self._live = False


@contextmanager
def simulator_session(compiled_path, *, preflight, sdk_loader=load_sdk):
    """One simulator runtime, one load/run and one finally-stop; no retries.

    preflight() must return exactly True, after authenticating all caller-owned
    source/input/build/execution gates. It runs before sdk_loader or runtime
    construction. sdk_loader returns (runtime_factory, MemcpyDataType, MemcpyOrder).
    The factory receives only the compiled directory positional argument, never
    a hardware endpoint or cmaddr keyword. Stop is attempted even when load,
    run, symbol resolution, protocol execution or an interruption fails.
    """
    require(callable(preflight), 'A caller preflight callback is required')
    require(preflight() is True, 'Caller preflight did not explicitly pass')
    path = os.fspath(compiled_path)
    require(isinstance(path, str) and bool(path) and '\x00' not in path, 'Invalid compiled directory')
    runtime_factory, data_type, order = sdk_loader()
    runner = runtime_factory(path)
    backend, primary_error = None, None
    try:
        runner.load()
        runner.run()
        backend = SdkBackend(runner, data_type, order)
        yield backend
    except BaseException as error:
        primary_error = error
        raise
    finally:
        if backend is not None:
            backend._invalidate()
        try:
            runner.stop()
        except BaseException as stop_error:
            if primary_error is not None:
                raise SessionCleanupError(primary_error, stop_error) from primary_error
            raise
