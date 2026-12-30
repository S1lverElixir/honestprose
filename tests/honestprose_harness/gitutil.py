from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

from .artifacts import skill_payload_hash
from .config import BASE_COMMIT
from .errors import HarnessError
from .fs import snapshot_stat


def git_args(root, *arguments):
    return ["git", "--no-replace-objects", "-C", str(root), *arguments]


def run_git(root, *arguments, check=True, text=False):
    """Run Git with inherited config, grafts, templates and hooks isolated."""
    if shutil.which("git") is None:
        raise HarnessError("source-commit: git is required for evidence verification")
    with tempfile.TemporaryDirectory(prefix="honestprose-git-env-") as temporary:
        controls = Path(temporary)
        empty_graft = controls / "empty-grafts"
        empty_graft.write_bytes(b"")
        hooks = controls / "hooks"
        hooks.mkdir()
        environment = {
            key: value for key, value in os.environ.items()
            if not key.startswith("GIT_")
        }
        environment.update({
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_SYSTEM": os.devnull,
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_ATTR_NOSYSTEM": "1",
            "GIT_GRAFT_FILE": str(empty_graft),
            "GIT_TERMINAL_PROMPT": "0",
        })
        command = git_args(
            root,
            "-c", f"core.hooksPath={hooks}",
            "-c", "commit.gpgsign=false",
            *arguments,
        )
        return subprocess.run(command, check=check, capture_output=True, timeout=15, env=environment, text=text)


def reject_git_replacement_metadata(root):
    try:
        replaced = run_git(root, "for-each-ref", "--format=%(refname)", "refs/replace").stdout.decode("utf-8").strip()
        graft_path = run_git(root, "rev-parse", "--git-path", "info/grafts").stdout.decode("utf-8").strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise HarnessError(f"source-commit: cannot inspect git replacement metadata: {exc}") from exc
    if replaced:
        raise HarnessError("source-commit: refs/replace is not allowed")
    grafts = Path(graft_path)
    if not grafts.is_absolute():
        grafts = root / grafts
    try:
        if grafts.exists() and grafts.stat().st_size:
            raise HarnessError("source-commit: info/grafts is not allowed")
    except OSError as exc:
        raise HarnessError(f"source-commit: cannot inspect info/grafts: {exc}") from exc


def git_head(root):
    if shutil.which("git") is None:
        raise HarnessError("source-commit: git is required for evidence verification")
    try:
        return run_git(root, "rev-parse", "--verify", "HEAD").stdout.decode("ascii").strip().lower()
    except (OSError, subprocess.SubprocessError) as exc:
        raise HarnessError(f"source-commit: cannot verify git commit: {exc}") from exc


def git_is_ancestor(root, ancestor, descendant):
    if shutil.which("git") is None:
        raise HarnessError("source-commit: git is required for evidence verification")
    try:
        result = run_git(root, "merge-base", "--is-ancestor", ancestor, descendant, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise HarnessError(f"source-commit: cannot verify ancestry: {exc}") from exc
    if result.returncode not in (0, 1):
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise HarnessError(f"source-commit: cannot verify ancestry: {detail}")
    return result.returncode == 0


def git_toplevel(root):
    if shutil.which("git") is None:
        raise HarnessError("source-commit: git is required for evidence verification")
    try:
        result = run_git(root, "rev-parse", "--show-toplevel", text=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise HarnessError(f"source-commit: cannot verify git worktree: {exc}") from exc
    actual = Path(result.stdout.strip()).resolve()
    expected = Path(root).resolve()
    if os.path.normcase(str(actual)) != os.path.normcase(str(expected)):
        raise HarnessError("source-commit: evidence root is not the Git worktree top level")


def verify_source_commit(root, source_commit):
    if not re.fullmatch(r"[0-9A-Fa-f]{40}", source_commit):
        raise HarnessError("source-commit: expected a full 40-character commit hash")
    reject_git_replacement_metadata(root)
    git_toplevel(root)
    head = git_head(root)
    try:
        run_git(root, "cat-file", "-e", f"{source_commit}^{{commit}}")
    except (OSError, subprocess.SubprocessError) as exc:
        raise HarnessError(f"source-commit: cannot verify git commit: {exc}") from exc
    if not git_is_ancestor(root, BASE_COMMIT, head):
        raise HarnessError("source-commit: frozen base commit is not an ancestor of HEAD")
    if not git_is_ancestor(root, BASE_COMMIT, source_commit.lower()):
        raise HarnessError("source-commit: frozen base commit is not an ancestor of source commit")
    if not git_is_ancestor(root, source_commit.lower(), head):
        raise HarnessError("source-commit: commit is not an ancestor of HEAD")


def verify_commit_skill_hash(root, source_commit, expected_hash):
    items = []
    for relative in ("SKILL.md", "references/patterns.md"):
        try:
            result = run_git(root, "show", f"{source_commit}:{relative}")
        except (OSError, subprocess.SubprocessError) as exc:
            raise HarnessError(f"source-content: cannot read {relative} from commit: {exc}") from exc
        items.append((relative, result.stdout))
    if skill_payload_hash(items) != expected_hash.lower():
        raise HarnessError("source-content: commit blobs do not match skill_sha256")


def read_evidence(path, position, guard):
    guard.verify()
    expected = snapshot_stat(path, "output evidence")
    expected_identity = (expected.st_dev, expected.st_ino)
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        if guard.descriptor is not None and os.open in os.supports_dir_fd:
            descriptor = os.open(path.name, flags, dir_fd=guard.descriptor)
        else:
            descriptor = os.open(path, flags)
    except OSError as exc:
        raise HarnessError(f"result[{position}]: cannot open output evidence: {exc}") from exc
    try:
        before = os.fstat(descriptor)
        identity = (before.st_dev, before.st_ino)
        if identity != expected_identity:
            raise HarnessError(f"result[{position}]: output evidence changed before open")
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise HarnessError(f"result[{position}]: hard-linked or non-regular output evidence is not allowed")
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            payload = handle.read()
        after = os.fstat(descriptor)
        current = snapshot_stat(path, "output evidence")
        if (
            (after.st_dev, after.st_ino) != identity
            or (current.st_dev, current.st_ino) != identity
            or before.st_size != len(payload)
            or after.st_size != before.st_size
            or before.st_mtime_ns != after.st_mtime_ns
            or current.st_mtime_ns != before.st_mtime_ns
        ):
            raise HarnessError(f"result[{position}]: output evidence changed while reading")
        guard.verify()
        return payload, identity
    except OSError as exc:
        raise HarnessError(f"result[{position}]: cannot read output evidence: {exc}") from exc
    finally:
        os.close(descriptor)


def output_path(reference, guard):
    if "\0" in reference:
        raise HarnessError(f"output-ref: NUL is not allowed: {reference!r}")
    if ":" in reference:
        raise HarnessError(f"output-ref: colon is not allowed: {reference!r}")
    relative = Path(reference)
    if (
        relative.is_absolute()
        or len(relative.parts) != 1
        or relative.name in ("", ".", "..")
        or "/" in reference
        or "\\" in reference
    ):
        raise HarnessError(f"output-ref: only direct child files are allowed: {reference!r}")
    guard.verify()
    candidate = guard.path / relative.name
    try:
        snapshot_stat(candidate, "output evidence")
    except HarnessError as exc:
        if str(exc).startswith("missing-file:"):
            raise HarnessError(f"output-ref: cannot resolve {reference!r}") from exc
        raise
    except (OSError, ValueError, RuntimeError) as exc:
        raise HarnessError(f"output-ref: cannot resolve {reference!r}") from exc
    return candidate
