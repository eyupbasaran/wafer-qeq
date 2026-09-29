"""Bounded read-only filesystem callbacks; no package, trust, or launch API.

Metadata/handle checks detect ordinary races, not a hostile writer able to restore
metadata. Consumers MUST hash returned bytes against independent frozen pins.
"""
import os
from pathlib import Path
import re
import stat


class ReadError(ValueError):
    """A path, census, budget, or observed file identity is unacceptable."""


def _need(condition, message):
    if not condition:
        raise ReadError(message)


def _component(value):
    _need(value not in ('', '.', '..') and re.fullmatch(r'[A-Za-z0-9_.-]+', value)
          and not value.endswith('.'), 'Noncanonical path component')
    _need(not re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])',
                          value.split('.')[0], re.I), 'Reserved device name')


def _relative(value):
    _need(type(value) is str and len(value) <= 1024, 'Bounded relative string')
    parts = value.split('/')
    _need(len(parts) <= 64, 'Path depth limit')
    for part in parts:
        _component(part)
    return value


def _root(value):
    value = os.fspath(value)
    _need(type(value) is str and '\x00' not in value, 'Root string')
    # Reject UNC/device roots before any filesystem access, including on POSIX.
    _need(not value.startswith(('\\\\', '//')), 'Local root only')
    normalized = value.replace('\\', '/') if os.name == 'nt' else value
    if os.name == 'nt':
        _need(re.match(r'^[A-Za-z]:/', normalized), 'Absolute drive root required')
        tail = normalized[3:]
        # A mapped remote drive is also outside this local-reader contract.
        import ctypes
        get_type = ctypes.windll.kernel32.GetDriveTypeW
        get_type.argtypes = [ctypes.c_wchar_p]
        get_type.restype = ctypes.c_uint
        _need(get_type(normalized[:3]) in (2, 3, 5, 6), 'Readable local drive required')
    else:
        _need(normalized.startswith('/') and '\\' not in normalized, 'Absolute root required')
        tail = normalized[1:]
    if tail:
        _need(all(p and p not in ('.', '..') and not p.endswith(('.', ' '))
                  and ':' not in p for p in tail.split('/')), 'Canonical absolute root')
    return Path(value)


def _lstat(path):
    return os.lstat(path)


def _checked(value, directory):
    attrs = getattr(value, 'st_file_attributes', 0)
    _need(not stat.S_ISLNK(value.st_mode)
          and not attrs & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 1024), 'Link/reparse point')
    _need((stat.S_ISDIR if directory else stat.S_ISREG)(value.st_mode), 'Wrong file type')
    _need(value.st_ino != 0, 'Stable inode identity unavailable')
    if not directory:
        _need(value.st_nlink == 1, 'Hard-linked file')
    return value


def _identity(value):
    # Outside the closed payload, unrelated sibling updates may change dir time.
    return (value.st_dev, value.st_ino, value.st_mode,
            getattr(value, 'st_file_attributes', 0))


def _signature(value):
    return _identity(value) + (value.st_size, value.st_mtime_ns,
                               value.st_ctime_ns, value.st_nlink)


def _directories(path):
    return tuple(reversed((path,) + tuple(path.parents)))


class _Reader:
    def _init(self, root, max_file_bytes, max_files, max_total_bytes, max_dirs):
        values = ((max_file_bytes, 256*1024**2), (max_files, 4096),
                  (max_total_bytes, 512*1024**2), (max_dirs, 4096))
        for value, ceiling in values:
            _need(type(value) is int and 0 < value <= ceiling, 'Typed positive bounded limit')
        self.root = _root(root)
        self.max_file_bytes = max_file_bytes
        self.max_files = max_files
        self.max_total_bytes = max_total_bytes
        self.max_dirs = max_dirs
        self._anchors = {}
        self._files = {}
        self._paths = {}
        self._closed = False
        self._anchor(self.root)

    @property
    def names(self):
        return self._names

    def _anchor(self, directory):
        for path in _directories(directory):
            current = _identity(_checked(_lstat(path), True))
            if path in self._anchors:
                _need(self._anchors[path] == current, 'Directory identity changed')
            else:
                self._anchors[path] = current

    def _check_anchors(self):
        for path, expected in self._anchors.items():
            _need(_identity(_checked(_lstat(path), True)) == expected, 'Directory identity changed')

    def _check_chain(self, directory):
        for path in _directories(directory):
            _need(path in self._anchors and
                  _identity(_checked(_lstat(path), True)) == self._anchors[path],
                  'Directory identity changed')

    def _check_file(self, name):
        value = _checked(_lstat(self._paths[name]), False)
        _need(_signature(value) == self._files[name], 'File identity/metadata changed')

    def _active(self):
        _need(not self._closed, 'Reader is closed')

    def read_blob(self, name):
        self._active()
        _relative(name)
        _need(name in self._files, 'Name absent from frozen census')
        self._check_chain(self._paths[name].parent)
        self._check_file(name)
        expected = self._files[name]
        flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOINHERIT', 0)
        flags |= getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
        fd = os.open(self._paths[name], flags)
        try:
            _need(_signature(_checked(os.fstat(fd), False)) == expected, 'Opened handle mismatch')
            size = expected[-4]
            # At most expected size plus one byte is observed, including growth.
            chunks, total = [], 0
            while total <= size:
                chunk = os.read(fd, min(1024*1024, size + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
            _need(total == size, 'Read size changed')
            _need(_signature(_checked(os.fstat(fd), False)) == expected, 'Handle changed during read')
        finally:
            os.close(fd)
        self._check_chain(self._paths[name].parent)
        self._check_file(name)
        return b''.join(chunks)

    def __enter__(self):
        self._active()
        self.assert_unchanged()
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            self.assert_unchanged()
        finally:
            self._closed = True
        return False


class TreeReader(_Reader):
    """Closed-tree census and byte callback; context exit repeats the census."""
    def __init__(self, exact_absolute_root, *, max_file_bytes=256*1024**2,
                 max_files=4096, max_total_bytes=512*1024**2, max_dirs=4096):
        self._init(exact_absolute_root, max_file_bytes, max_files, max_total_bytes, max_dirs)
        self._files, self._dirs = self._scan()
        for name, signature in self._dirs.items():
            path = self.root.joinpath(*name.split('/')) if name else self.root
            if path in self._anchors:
                _need(self._anchors[path] == signature[:4], 'Root changed during census')
            self._anchors[path] = signature[:4]
        self._paths = {name: self.root.joinpath(*name.split('/')) for name in self._files}
        self._names = tuple(sorted(self._files))
        self._check_anchors()

    def _scan(self):
        files, dirs, seen, total = {}, {}, set(), 0
        pending = [(self.root, '')]
        while pending:
            path, relative = pending.pop()
            before = _checked(_lstat(path), True)
            dirs[relative] = _signature(before)
            _need(len(dirs) + len(pending) <= self.max_dirs, 'Directory count limit')
            # Iteration itself is bounded; never materialize an unbounded listdir.
            with os.scandir(path) as entries:
                for entry in entries:
                    name = relative + '/' + entry.name if relative else entry.name
                    _relative(name)
                    key = name.casefold()
                    _need(key not in seen, 'Case-folded path alias')
                    seen.add(key)
                    value = _lstat(path / entry.name)
                    if stat.S_ISDIR(value.st_mode):
                        _checked(value, True)
                        pending.append((path / entry.name, name))
                        _need(len(dirs) + len(pending) <= self.max_dirs, 'Directory count limit')
                    else:
                        _checked(value, False)
                        _need(0 <= value.st_size <= self.max_file_bytes, 'File byte limit')
                        files[name] = _signature(value)
                        total += value.st_size
                        _need(len(files) <= self.max_files and total <= self.max_total_bytes,
                              'File count/total byte limit')
            _need(_signature(_checked(_lstat(path), True)) == dirs[relative], 'Directory changed while scanning')
        return files, dirs

    def assert_unchanged(self):
        self._active()
        self._check_anchors()
        files, dirs = self._scan()
        _need(files == self._files and dirs == self._dirs, 'Closed tree changed')
        self._check_anchors()


class MappedReader(_Reader):
    """Explicit alias/path pairs only; does not census unrelated workspace files."""
    def __init__(self, exact_absolute_root, pairs, *, max_file_bytes=256*1024**2,
                 max_files=4096, max_total_bytes=512*1024**2, max_dirs=4096):
        self._init(exact_absolute_root, max_file_bytes, max_files, max_total_bytes, max_dirs)
        aliases, paths, objects, dirs, total = set(), set(), set(), set(), 0
        for index, pair in enumerate(pairs):
            _need(index < self.max_files, 'Mapped file count limit')
            _need(type(pair) in (tuple, list) and len(pair) == 2, 'Explicit alias/path pair')
            alias, relative = map(_relative, pair)
            _need(alias.casefold() not in aliases and relative.casefold() not in paths,
                  'Duplicate/case-folded mapped alias/path')
            aliases.add(alias.casefold()); paths.add(relative.casefold())
            path = self.root.joinpath(*relative.split('/'))
            for part in _directories(path.parent):
                if part == self.root or self.root in part.parents:
                    dirs.add(part)
            _need(len(dirs) <= self.max_dirs, 'Mapped directory count limit')
            self._anchor(path.parent)
            value = _checked(_lstat(path), False)
            _need(0 <= value.st_size <= self.max_file_bytes, 'Mapped file byte limit')
            object_id = (value.st_dev, value.st_ino)
            _need(object_id not in objects, 'Repeated mapped file identity')
            objects.add(object_id)
            total += value.st_size
            _need(total <= self.max_total_bytes, 'Mapped total byte limit')
            self._files[alias] = _signature(value)
            self._paths[alias] = path
        self._names = tuple(sorted(self._files))
        self.assert_unchanged()

    def assert_unchanged(self):
        self._active()
        self._check_anchors()
        for name in self._names:
            self._check_file(name)
        self._check_anchors()
