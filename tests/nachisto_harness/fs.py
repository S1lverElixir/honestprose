from __future__ import annotations

import contextlib
import ctypes
import json
import os
import stat
from pathlib import Path, PurePosixPath

from .config import REPARSE_POINT
from .errors import HarnessError


def read_bytes(path):
    try:
        return path.read_bytes()
    except OSError as exc:
        raise HarnessError(f"missing-file: {path}: {exc.strerror or exc}") from exc


def read_text(path):
    try:
        return read_bytes(path).decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HarnessError(f"encoding: {path} is not UTF-8") from exc


def write_text(path, text):
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def write_json(path, data):
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


class Win32FindStreamData(ctypes.Structure):
    # WIN32_FIND_STREAMDATA.cStreamName is WCHAR[MAX_PATH + 36].
    _fields_ = [("StreamSize", ctypes.c_longlong), ("StreamName", ctypes.c_wchar * 296)]


def reject_named_ads(path):
    if os.name != "nt":
        return
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    find_first = kernel32.FindFirstStreamW
    find_first.argtypes = [ctypes.c_wchar_p, ctypes.c_ulong, ctypes.POINTER(Win32FindStreamData), ctypes.c_ulong]
    find_first.restype = ctypes.c_void_p
    find_next = kernel32.FindNextStreamW
    find_next.argtypes = [ctypes.c_void_p, ctypes.POINTER(Win32FindStreamData)]
    find_next.restype = ctypes.c_int
    find_close = kernel32.FindClose
    find_close.argtypes = [ctypes.c_void_p]
    find_close.restype = ctypes.c_int
    data = Win32FindStreamData()
    handle = find_first(str(path), 0, ctypes.byref(data), 0)
    invalid = ctypes.c_void_p(-1).value
    if handle == invalid:
        error = ctypes.get_last_error()
        if error == 38:  # ERROR_HANDLE_EOF: no alternate stream exists
            return
        raise HarnessError(f"named-ads: cannot enumerate streams for {path}: Windows error {error}")
    try:
        while True:
            if data.StreamName.lower() != "::$data":
                raise HarnessError(f"named-ads: alternate stream is not allowed: {path} {data.StreamName}")
            if not find_next(handle, ctypes.byref(data)):
                error = ctypes.get_last_error()
                if error not in (18, 38):  # ERROR_NO_MORE_FILES or ERROR_HANDLE_EOF
                    raise HarnessError(f"named-ads: cannot enumerate streams for {path}: Windows error {error}")
                break
    finally:
        find_close(handle)


def snapshot_stat(path, label):
    try:
        current = path.lstat()
    except OSError as exc:
        raise HarnessError(f"missing-file: {path}: {exc.strerror or exc}") from exc
    if not stat.S_ISREG(current.st_mode) or current.st_nlink != 1:
        raise HarnessError(f"unsafe-file: {label}: hard-linked or non-regular file is not allowed: {path}")
    if getattr(current, "st_file_attributes", 0) & REPARSE_POINT:
        raise HarnessError(f"unsafe-file: {label}: reparse point is not allowed: {path}")
    reject_named_ads(path)
    return current


def read_secure_bytes(path, label="file"):
    """Read one stable regular file; callers must keep the worktree quiescent."""
    before = snapshot_stat(path, label)
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise HarnessError(f"missing-file: {path}: {exc.strerror or exc}") from exc
    try:
        opened = os.fstat(descriptor)
        identity = (before.st_dev, before.st_ino)
        if (opened.st_dev, opened.st_ino) != identity:
            raise HarnessError(f"unsafe-file: {label}: file changed before open: {path}")
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            payload = handle.read()
        after = os.fstat(descriptor)
        current = snapshot_stat(path, label)
        if (
            (after.st_dev, after.st_ino) != identity
            or (current.st_dev, current.st_ino) != identity
            or before.st_size != len(payload)
            or after.st_size != before.st_size
            or before.st_mtime_ns != after.st_mtime_ns
            or current.st_mtime_ns != before.st_mtime_ns
        ):
            raise HarnessError(f"unsafe-file: {label}: file changed while reading: {path}")
        return payload
    except OSError as exc:
        raise HarnessError(f"missing-file: {path}: {exc.strerror or exc}") from exc
    finally:
        os.close(descriptor)


class Win32FileTime(ctypes.Structure):
    _fields_ = [("dwLowDateTime", ctypes.c_ulong), ("dwHighDateTime", ctypes.c_ulong)]


class Win32ByHandleFileInformation(ctypes.Structure):
    _fields_ = [
        ("dwFileAttributes", ctypes.c_ulong),
        ("ftCreationTime", Win32FileTime),
        ("ftLastAccessTime", Win32FileTime),
        ("ftLastWriteTime", Win32FileTime),
        ("dwVolumeSerialNumber", ctypes.c_ulong),
        ("nFileSizeHigh", ctypes.c_ulong),
        ("nFileSizeLow", ctypes.c_ulong),
        ("nNumberOfLinks", ctypes.c_ulong),
        ("nFileIndexHigh", ctypes.c_ulong),
        ("nFileIndexLow", ctypes.c_ulong),
    ]


class RunDirectoryGuard:
    def __init__(self, path, prefix="output-ref"):
        self.path = Path(path)
        self.prefix = prefix
        self.handle = None
        self.descriptor = None
        self.identity = None
        self.path_identity = None

    def __enter__(self):
        try:
            current = self.path.lstat()
        except OSError as exc:
            raise HarnessError(f"{self.prefix}: cannot resolve run directory: {exc}") from exc
        if not stat.S_ISDIR(current.st_mode) or getattr(current, "st_file_attributes", 0) & REPARSE_POINT:
            raise HarnessError(f"{self.prefix}: run directory must be a real directory, not a reparse point")
        self.path_identity = (current.st_dev, current.st_ino)
        if os.name == "nt":
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            create_file = kernel32.CreateFileW
            create_file.argtypes = [ctypes.c_wchar_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p]
            create_file.restype = ctypes.c_void_p
            get_info = kernel32.GetFileInformationByHandle
            get_info.argtypes = [ctypes.c_void_p, ctypes.POINTER(Win32ByHandleFileInformation)]
            get_info.restype = ctypes.c_int
            self.handle = create_file(str(self.path), 0x1, 0x1 | 0x2, None, 3, 0x02000000 | 0x00200000, None)
            if self.handle == ctypes.c_void_p(-1).value:
                error = ctypes.get_last_error()
                raise HarnessError(f"{self.prefix}: cannot hold run directory: Windows error {error}")
            info = Win32ByHandleFileInformation()
            if not get_info(self.handle, ctypes.byref(info)):
                error = ctypes.get_last_error()
                self.close()
                raise HarnessError(f"{self.prefix}: cannot inspect run directory: Windows error {error}")
            if info.dwFileAttributes & REPARSE_POINT:
                self.close()
                raise HarnessError(f"{self.prefix}: run directory reparse point is not allowed")
            self.identity = (info.dwVolumeSerialNumber, (info.nFileIndexHigh << 32) | info.nFileIndexLow)
        else:
            flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
            try:
                self.descriptor = os.open(self.path, flags)
            except OSError as exc:
                raise HarnessError(f"{self.prefix}: cannot hold run directory: {exc}") from exc
            opened = os.fstat(self.descriptor)
            self.identity = (opened.st_dev, opened.st_ino)
        try:
            self.verify()
        except Exception:
            self.close()
            raise
        return self

    def verify(self):
        try:
            current = self.path.lstat()
        except OSError as exc:
            raise HarnessError(f"{self.prefix}: run directory changed: {exc}") from exc
        if not stat.S_ISDIR(current.st_mode) or getattr(current, "st_file_attributes", 0) & REPARSE_POINT:
            raise HarnessError(f"{self.prefix}: run directory changed or became a reparse point")
        if os.name == "nt":
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            get_info = kernel32.GetFileInformationByHandle
            get_info.argtypes = [ctypes.c_void_p, ctypes.POINTER(Win32ByHandleFileInformation)]
            get_info.restype = ctypes.c_int
            info = Win32ByHandleFileInformation()
            if not get_info(self.handle, ctypes.byref(info)):
                error = ctypes.get_last_error()
                raise HarnessError(f"{self.prefix}: run directory handle changed: Windows error {error}")
            identity = (info.dwVolumeSerialNumber, (info.nFileIndexHigh << 32) | info.nFileIndexLow)
        else:
            opened = os.fstat(self.descriptor)
            identity = (opened.st_dev, opened.st_ino)
        if identity != self.identity or (current.st_dev, current.st_ino) != self.path_identity:
            raise HarnessError(f"{self.prefix}: run directory identity changed")

    def read(self, name):
        self.verify()
        payload = read_secure_bytes(self.path / name, "observations")
        self.verify()
        return payload

    def close(self):
        if self.handle is not None:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle.restype = ctypes.c_int
            kernel32.CloseHandle(self.handle)
            self.handle = None
        if self.descriptor is not None:
            os.close(self.descriptor)
            self.descriptor = None

    def __exit__(self, exc_type, exc, traceback):
        self.close()


def read_secure_relative(root, relative, label="file"):
    """Read through retained directory identities, never a replaced parent path."""
    root = Path(root)
    pure = PurePosixPath(relative)
    if pure.is_absolute() or not pure.parts or any(part in ("", ".", "..") for part in pure.parts):
        raise HarnessError(f"unsafe-file: {label}: invalid repository path {relative!r}")
    path = root / Path(*pure.parts)
    with contextlib.ExitStack() as stack:
        guards = []
        current = root
        for part in (None, *pure.parts[:-1]):
            if part is not None:
                current = current / part
            guard = stack.enter_context(RunDirectoryGuard(current, prefix="unsafe-file"))
            guards.append(guard)
        for guard in guards:
            guard.verify()
        before = snapshot_stat(path, label)
        identity = (before.st_dev, before.st_ino)
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            if guards[-1].descriptor is not None and os.open in os.supports_dir_fd:
                descriptor = os.open(path.name, flags, dir_fd=guards[-1].descriptor)
            else:
                descriptor = os.open(path, flags)
        except OSError as exc:
            raise HarnessError(f"missing-file: {path}: {exc.strerror or exc}") from exc
        try:
            opened = os.fstat(descriptor)
            if (opened.st_dev, opened.st_ino) != identity:
                raise HarnessError(f"unsafe-file: {label}: file changed before open: {path}")
            with os.fdopen(descriptor, "rb", closefd=False) as handle:
                payload = handle.read()
            after = os.fstat(descriptor)
            current_stat = snapshot_stat(path, label)
            if (
                (after.st_dev, after.st_ino) != identity
                or (current_stat.st_dev, current_stat.st_ino) != identity
                or before.st_size != len(payload)
                or after.st_size != before.st_size
                or before.st_mtime_ns != after.st_mtime_ns
                or current_stat.st_mtime_ns != before.st_mtime_ns
            ):
                raise HarnessError(f"unsafe-file: {label}: file changed while reading: {path}")
            for guard in guards:
                guard.verify()
            return payload
        except OSError as exc:
            raise HarnessError(f"missing-file: {path}: {exc.strerror or exc}") from exc
        finally:
            os.close(descriptor)
