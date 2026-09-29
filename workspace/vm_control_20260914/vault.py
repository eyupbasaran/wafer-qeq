"""Windows CurrentUser DPAPI credential provider; never run --emit in a console."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import sys


def crypt(data, decrypt=False):
    if os.name != 'nt':
        raise RuntimeError('Windows DPAPI is required')
    class Blob(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('data', ctypes.c_void_p)]
    buf = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.cast(buf, ctypes.c_void_p))
    target = Blob()
    lib = ctypes.WinDLL('crypt32', use_last_error=True)
    fn = lib.CryptUnprotectData if decrypt else lib.CryptProtectData
    fn.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p,
                   ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    fn.restype = wintypes.BOOL
    if not fn(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target)):
        raise RuntimeError('Windows credential protection failed')
    free = ctypes.WinDLL('kernel32', use_last_error=True).LocalFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = ctypes.c_void_p
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        free(target.data)


def credential(path):
    value = json.loads(crypt(Path(path).read_bytes(), decrypt=True))
    if set(value) != {'Version', 'AccessKeyId', 'SecretAccessKey'} or value['Version'] != 1:
        raise RuntimeError('Invalid encrypted credential')
    return value


if __name__ == '__main__':
    try:
        if sys.argv[1:] != ['--emit']:
            raise RuntimeError('This provider is for AWS CLI only')
        print(json.dumps(credential(Path(__file__).with_name('credential.dpapi'))))
    except Exception:
        print('QEq credential provider unavailable; no secret was printed.', file=sys.stderr)
        sys.exit(1)
