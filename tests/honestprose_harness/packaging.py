from __future__ import annotations

import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from .config import PACKAGE_FILES
from .errors import HarnessError, issue
from .fs import read_secure_relative
from .validation import validate


def zip_tree(source, destination, archive_root):
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for relative in PACKAGE_FILES:
            path = source / relative
            if not path.is_file():
                raise HarnessError(f"package-source: missing {relative}")
            archive.write(path, f"{archive_root}/{relative}")


def inspect_zip(path, destination):
    errors = []
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        check_names = set(names)
        if len(check_names) != len(names):
            errors.append(issue("zip-duplicate", "ZIP contains duplicate entries"))
        for name in names:
            pure = PurePosixPath(name)
            if pure.is_absolute() or ".." in pure.parts or "\\" in name:
                errors.append(issue("zip-path", f"unsafe ZIP path: {name!r}"))
                continue
            if not pure.parts or pure.parts[0] != "honestprose":
                errors.append(issue("zip-root", f"ZIP root must be honestprose/: {name!r}"))
            if "honestprose-main" in pure.parts or (len(pure.parts) > 1 and pure.parts[1] == "honestprose"):
                errors.append(issue("zip-root", f"nested repository directory in ZIP: {name!r}"))
        expected = {f"honestprose/{relative}" for relative in PACKAGE_FILES}
        if check_names != expected:
            errors.append(issue("zip-contents", f"expected exactly {sorted(expected)}"))
        if errors:
            return errors
        archive.extractall(destination)
    extracted = destination / "honestprose"
    if not extracted.is_dir():
        return [issue("zip-root", "extracted honestprose/ directory is missing")]
    return validate(extracted, repo_checks=False)


def package(root, archive_root="honestprose"):
    with tempfile.TemporaryDirectory(prefix="honestprose-package-") as temporary:
        work = Path(temporary)
        staging = work / "staging"
        staging.mkdir()
        for relative in PACKAGE_FILES:
            target = staging / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            payload = read_secure_relative(root, relative, "package source")
            with target.open("xb") as stream:
                stream.write(payload)
        archive = work / "honestprose.zip"
        zip_tree(staging, archive, archive_root)
        return inspect_zip(archive, work / "unpacked")
