from __future__ import annotations

import copy
import ctypes
import hashlib
import json
import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from unittest.mock import patch

from . import artifacts, gitutil, oracle
from .artifacts import (
    install_payload,
    skill_content_hash,
    skill_payload_hash,
)
from .config import (
    BASE_COMMIT,
    CATALOG_FILE_MARKER,
    HARNESS_FILES,
    MANIFESTS,
    ORACLE_FIXTURES_SHA256,
    ORACLE_VERSION,
    PACKAGE_FILES,
    SKILL_FILE_MARKER,
    VERSION,
)
from .errors import HarnessError, has_code
from .fs import (
    RunDirectoryGuard,
    Win32FindStreamData,
    read_bytes,
    read_secure_relative,
    read_text,
    snapshot_stat,
    write_json,
    write_text,
)
from .gitutil import (
    git_head,
    git_is_ancestor,
    reject_git_replacement_metadata,
    run_git,
    verify_commit_skill_hash,
    verify_source_commit,
)
from .markdown import markdown_headings
from .oracle import fixture_errors, fixture_sha256, fixture_index, fixture_snapshot
from .packaging import package
from .parsing import load_yaml, parse_skill, strict_json
from .scoring import score
from .validation import validate


def update_skill(path, mutation):
    _, frontmatter, body = parse_skill(path)
    mutation(frontmatter)
    try:
        import yaml
    except ImportError as exc:
        raise HarnessError("dependency: install PyYAML==6.0.5 from tests/requirements.txt") from exc
    raw = yaml.safe_dump(frontmatter, allow_unicode=True, sort_keys=False, width=10000)
    write_text(path, f"---\n{raw}---\n{body}")


def copy_test_release(source, destination):
    """Copy only the audited release/test inputs, never the whole checkout."""
    source = Path(source)
    destination = Path(destination)
    relative_files = {
        *PACKAGE_FILES,
        "README.md",
        "CONTRIBUTING.md",
        "SECURITY.md",
        "docs/installation.md",
        "docs/compatibility.md",
        "docs/research.md",
        "docs/text-watermarks.md",
        "docs/platforms.md",
        "CHANGELOG.md",
        ".gitattributes",
        ".gitignore",
        ".github/ISSUE_TEMPLATE/config.yml",
        ".github/ISSUE_TEMPLATE/stamp-report.yml",
        ".github/ISSUE_TEMPLATE/installation.yml",
        ".github/workflows/ci.yml",
        "tests/fixtures.json",
        "tests/harness.py",
        "tests/requirements.txt",
        "tests/README.md",
        "tests/RESULTS.md",
        *HARNESS_FILES,
    }
    for relative in sorted(relative_files):
        payload = read_secure_relative(source, relative, "self-test source")
        target = destination / Path(*PurePosixPath(relative).parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(payload)


def normalize_test_release(root):
    update_skill(root / "SKILL.md", lambda fm: fm["metadata"].update(version=VERSION))
    for relative in (MANIFESTS[0], MANIFESTS[2]):
        path = root / relative
        data = strict_json(path)
        data["version"] = VERSION
        write_json(path, data)
    path = root / "CHANGELOG.md"
    text = read_text(path)
    replacement = f"## {VERSION} — self-test baseline"
    text, count = re.subn(r"(?m)^##\s+\S+.*$", replacement, text, count=1)
    write_text(path, text if count else replacement + "\n\n" + text)


def synthetic_observations(root, run_dir):
    root = root.resolve()
    fixtures, index = fixture_index(root)
    run_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for identifier, fixture in sorted(index.items()):
        for repetition in range(1, fixture["repetitions"] + 1):
            reference = f"{identifier}-r{repetition}.md"
            write_text(run_dir / reference, f"Synthetic self-test evidence for {identifier} repetition {repetition}.\n")
            results.append({
                "id": identifier,
                "status": "PASS",
                "repetition": repetition,
                "critical": fixture["critical"],
                "output_ref": reference,
                "output_sha256": hashlib.sha256((run_dir / reference).read_bytes()).hexdigest(),
                "notes": "synthetic validator self-test; not a model result",
            })
    return {
        "run_id": "synthetic-self-test",
        "skill_version": VERSION,
        "source_kind": "working-tree",
        "platform": "synthetic",
        "model": "not applicable",
        "provider": "harness self-test",
        "source_commit": git_head(root) if (root / ".git").exists() else BASE_COMMIT,
        "skill_sha256": skill_content_hash(root),
        "fixtures_sha256": fixture_sha256(read_bytes(root / "tests/fixtures.json")),
        "oracle_version": fixtures["oracle_version"],
        "results": results,
    }


def score_self_tests(root, work):
    root = root.resolve()
    tests = (
        "missing output evidence", "missing output file", "nested output path", "NUL output reference",
        "NTFS ADS output reference", "fixture hash mismatch", "trigger threshold", "recoverable partial thresholds",
        "reused output evidence", "hard-linked output evidence", "swapped output evidence",
        "substituted output evidence", "forged source commit", "commit content mismatch", "current skill version drift",
        "definitive failure with blocked peer", "missing trigger results", "unevaluated trigger thresholds",
        "observations as output evidence",
    )
    expected_errors = {
        "missing output evidence": "result[0]: output_sha256 is required for B01",
        "missing output file": "output-ref: cannot resolve 'missing.md'",
        "nested output path": "output-ref: only direct child files are allowed: 'nested/evidence.md'",
        "NUL output reference": "output-ref: NUL is not allowed: 'bad\\x00name.md'",
        "NTFS ADS output reference": "output-ref: colon is not allowed: 'T01-r1.md:payload'",
        "fixture hash mismatch": "hash: fixtures_sha256 mismatch",
        "reused output evidence": "result[1]: output_ref is reused for B02#1",
        "hard-linked output evidence": "unsafe-file: output evidence: hard-linked or non-regular file is not allowed:",
        "swapped output evidence": "result[1]: output evidence changed before open",
        "substituted output evidence": "result[1]: output evidence changed before open",
        "forged source commit": "source-commit: cannot verify git commit:",
        "commit content mismatch": "source-content: commit blobs do not match skill_sha256",
        "current skill version drift": f"skill-version: current SKILL.md must declare {VERSION}",
        "observations as output evidence": "result[0]: output_ref reuses another file identity for B01#1",
    }
    outcomes = []
    control_dir = work / "score" / "all-pass-control"
    control = synthetic_observations(root, control_dir)
    control_path = control_dir / "observations.json"
    write_json(control_path, control)
    try:
        report = score(control_path, root=root)
        if report["status"] != "PASS" or report["evidence_gate"] != "PASS" or report["release_gate"] != "CLOSED" or report["output_hashes_verified"] != report["expected_results"]:
            raise HarnessError("all-pass synthetic control did not preserve the closed release gate")
        outcomes.append(("all-pass control", True, "synthetic evidence accepted; release gate remains closed"))
    except HarnessError as exc:
        outcomes.append(("all-pass control", False, str(exc)))

    marker = b"references/patterns.md\0"
    first = skill_payload_hash((("SKILL.md", b"skill"), ("references/patterns.md", b"catalog" + marker)))
    second = skill_payload_hash((("SKILL.md", b"skill" + marker + b"catalog"), ("references/patterns.md", b"")))
    outcomes.append(("unambiguous hash framing", first != second, "length-prefixed paths and payloads reject ambiguous framing"))
    lf_hash = skill_payload_hash((("SKILL.md", b"a\nb"), ("references/patterns.md", b"c\n")))
    crlf_hash = skill_payload_hash((("SKILL.md", b"a\r\nb"), ("references/patterns.md", b"c\r\n")))
    outcomes.append(("canonical CRLF skill hash", lf_hash == crlf_hash, "worktree and Git blob hashes use canonical LF"))
    malformed_json = work / "malformed-integer.json"
    write_text(malformed_json, '{"value": ' + "9" * 5000 + "}")
    try:
        strict_json(malformed_json)
        outcomes.append(("malformed JSON integer", False, "oversized integer was silently accepted"))
    except HarnessError as exc:
        outcomes.append(("malformed JSON integer", str(exc).startswith("json:"), str(exc)))
    try:
        load_yaml("date: 2026-99-99")
        outcomes.append(("invalid YAML date", False, "invalid date was silently accepted"))
    except HarnessError as exc:
        outcomes.append(("invalid YAML date", str(exc).startswith("yaml:"), str(exc)))

    for name in tests:
        if name == "commit content mismatch":
            commit_root = work / "score-commit-root"
            (commit_root / "references").mkdir(parents=True)
            for relative in ("SKILL.md", "references/patterns.md"):
                write_text(commit_root / relative, read_text(root / relative))
            run_git(commit_root, "init", "-q")
            run_git(commit_root, "add", "SKILL.md", "references/patterns.md")
            run_git(commit_root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "payload")
            try:
                verify_commit_skill_hash(commit_root, git_head(commit_root), "0" * 64)
                outcomes.append((name, False, "commit content mutation was not rejected"))
            except HarnessError as exc:
                outcomes.append((name, str(exc) == expected_errors[name], str(exc)))
            continue
        run_dir = work / "score" / name.replace(" ", "-")
        score_root = root
        if name == "current skill version drift":
            score_root = work / "score-version-root"
            copy_test_release(root, score_root)
            update_skill(score_root / "SKILL.md", lambda fm: fm["metadata"].update(version="9.9.9"))
        data = synthetic_observations(score_root, run_dir)
        if name == "missing output evidence":
            del data["results"][0]["output_sha256"]
        elif name == "missing output file":
            data["results"][0]["output_ref"] = "missing.md"
        elif name == "nested output path":
            data["results"][0]["output_ref"] = "nested/evidence.md"
        elif name == "NUL output reference":
            data["results"][0]["output_ref"] = "bad\x00name.md"
        elif name == "NTFS ADS output reference":
            data["results"][0]["output_ref"] = "T01-r1.md:payload"
        elif name == "fixture hash mismatch":
            data["fixtures_sha256"] = "0" * 64
        elif name == "trigger threshold":
            for result in data["results"]:
                if result["id"] == "T01":
                    result["status"] = "FAIL"
        elif name == "recoverable partial thresholds":
            positive_failures = {"T01": 1}
            negative_failures = set()
            for result in data["results"]:
                if result["id"] in positive_failures and result["repetition"] == 1:
                    result["status"] = "FAIL"
                elif result["id"] in negative_failures and result["repetition"] == 1:
                    result["status"] = "FAIL"
                elif result["id"] == "T07" and result["repetition"] == 1:
                    result["status"] = "NOT RUN"
        elif name == "reused output evidence":
            first = data["results"][0]
            for result in data["results"][1:]:
                result["output_ref"] = first["output_ref"]
                result["output_sha256"] = first["output_sha256"]
        elif name == "hard-linked output evidence":
            first, second = data["results"][:2]
            alias = run_dir / "hard-link-alias.md"
            os.link(run_dir / first["output_ref"], alias)
            second["output_ref"] = alias.name
            second["output_sha256"] = first["output_sha256"]
        elif name == "forged source commit":
            data["source_commit"] = "0" * 40
        elif name == "missing trigger results":
            positives = [result for result in data["results"] if result["id"].startswith("T") and result["id"] <= "T10" and result["status"] == "PASS"]
            removed = {id(result) for result in positives[len(positives) // 2:]}
            data["results"] = [result for result in data["results"] if id(result) not in removed]
        elif name == "definitive failure with blocked peer":
            for result in data["results"]:
                if result["id"] == "T01":
                    result["status"] = "FAIL"
                elif result["id"] == "F01":
                    result["status"] = "BLOCKED"
        elif name == "unevaluated trigger thresholds":
            for result in data["results"]:
                if result["id"].startswith("T"):
                    result["status"] = "NOT RUN"
        elif name == "observations as output evidence":
            data["results"][0]["output_ref"] = "observations.json"
            data["results"][0]["output_sha256"] = "0" * 64
        path = run_dir / "observations.json"
        write_json(path, data)
        if name in ("trigger threshold", "recoverable partial thresholds", "definitive failure with blocked peer", "missing trigger results", "unevaluated trigger thresholds"):
            try:
                report = score(path, root=score_root)
                if name == "recoverable partial thresholds":
                    valid = (
                        report["status"] == "NOT RUN"
                        and "trigger-recall-incomplete" in report["threshold_failures"]
                        and "trigger-recall<0.90" not in report["threshold_failures"]
                        and "false-positive-rate>0.10" not in report["threshold_failures"]
                        and not report["confirmed_threshold_failures"]
                        and report["release_gate"] == "CLOSED"
                    )
                    outcomes.append((name, valid, "recoverable partial recall remains incomplete rather than breached"))
                    continue
                if name == "missing trigger results":
                    valid = (
                        report["status"] == "NOT RUN"
                        and "trigger-recall-incomplete" in report["threshold_failures"]
                        and "trigger-recall<0.90" not in report["confirmed_threshold_failures"]
                        and report["trigger_recall"]["missing"] == 15
                        and report["evidence_gate"] == "CLOSED"
                        and report["release_gate"] == "CLOSED"
                    )
                    outcomes.append((name, valid, "missing results remain indeterminate and close the evidence gate"))
                    continue
                if name == "unevaluated trigger thresholds":
                    valid = (
                        report["status"] == "NOT RUN"
                        and "trigger-recall-incomplete" in report["threshold_failures"]
                        and "false-positive-rate-incomplete" in report["threshold_failures"]
                        and "trigger-recall<0.90" not in report["threshold_failures"]
                        and "false-positive-rate>0.10" not in report["threshold_failures"]
                        and not report["confirmed_threshold_failures"]
                        and report["evidence_gate"] == "PASS"
                        and report["release_gate"] == "CLOSED"
                    )
                    outcomes.append((name, valid, "unevaluated thresholds remain incomplete rather than breached"))
                    continue
                expected_failure = "trigger:T01"
                if report["status"] == "FAIL" and expected_failure in report["confirmed_threshold_failures"] and report["evidence_gate"] == "PASS" and report["release_gate"] == "CLOSED":
                    outcomes.append((name, True, "definitive threshold mutation was not masked; release gate remains closed"))
                else:
                    outcomes.append((name, False, "definitive threshold mutation was not reported correctly"))
            except HarnessError as exc:
                outcomes.append((name, False, str(exc)))
        elif name == "swapped output evidence":
            first, second = data["results"][:2]
            original_open = os.open

            def swapping_open(path, flags, *args, **kwargs):
                descriptor = original_open(path, flags, *args, **kwargs)
                if Path(path).name == second["output_ref"]:
                    os.close(descriptor)
                    alias_kwargs = dict(kwargs)
                    alias_kwargs.pop("dir_fd", None)
                    return original_open(run_dir / first["output_ref"], flags, *args, **alias_kwargs)
                return descriptor

            try:
                with patch.object(os, "open", swapping_open):
                    score(path, root=score_root)
                outcomes.append((name, False, "evidence swap was not rejected"))
            except HarnessError as exc:
                outcomes.append((name, str(exc) == expected_errors[name], str(exc)))
        elif name == "substituted output evidence":
            first, second = data["results"][:2]
            original_open = os.open

            def substituting_open(path, flags, *args, **kwargs):
                if Path(path).name == second["output_ref"]:
                    replacement = run_dir / "substituted-evidence.md"
                    write_text(replacement, "Different regular evidence left in place.\n")
                    (run_dir / second["output_ref"]).unlink()
                    replacement.replace(run_dir / second["output_ref"])
                return original_open(path, flags, *args, **kwargs)

            try:
                with patch.object(os, "open", substituting_open):
                    score(path, root=score_root)
                outcomes.append((name, False, "persistent evidence substitution was not rejected"))
            except HarnessError as exc:
                outcomes.append((name, str(exc) == expected_errors[name], str(exc)))
        else:
            try:
                score(path, root=score_root)
                outcomes.append((name, False, "mutation was not rejected"))
            except HarnessError as exc:
                expected = expected_errors[name]
                matched = str(exc).startswith(expected) if name in ("forged source commit", "hard-linked output evidence") else str(exc) == expected
                outcomes.append((name, matched, str(exc)))
    return tests, outcomes


def integrity_self_tests(root, work):
    tests = [
        "exact trigger split drift", "git replacement ref", "fixture snapshot single-read",
        "heading parser ignores fake sections",
        "skill snapshot single-read", "run directory identity drift", "critical negative failure",
        "self-test source allowlist", "git graft isolation", "git hook isolation",
        "parent directory substitution", "semantic catalog snapshot", "install payload extraction",
        "git worktree top-level binding", "intermediate source commit",
    ]
    if os.name == "nt":
        tests.append("attached NTFS ADS")
    outcomes = []

    fixtures_path = root / "tests/fixtures.json"
    drifted = strict_json(fixtures_path)
    moved = next(item for item in drifted["trigger_eval"]["validation"] if item["id"] == "T09")
    drifted["trigger_eval"]["validation"].remove(moved)
    moved["split"] = "train"
    drifted["trigger_eval"]["train"].append(moved)
    drifted_path = work / "split-drift.json"
    write_text(drifted_path, json.dumps(drifted, ensure_ascii=False, indent=2) + "\n")
    errors = fixture_errors(root, read_bytes(drifted_path))
    outcomes.append(("exact trigger split drift", has_code(errors, "fixture-split-ids"), "cross-split trigger movement is rejected"))

    heading_root = work / "heading-parser"
    (heading_root / "tests").mkdir(parents=True)
    (heading_root / "references").mkdir()
    write_text(heading_root / "references/patterns.md", "### §1. Контраст — слабый\n")
    write_text(heading_root / "tests/fixtures.json", read_text(root / "tests/fixtures.json"))
    real_catalog = "```md\n### §1. Контраст — слабый\n```\n<!--\n### §1. Контраст — слабый\n-->\n  ### §1. Контраст — сильный ###\n"
    fake_errors = fixture_errors(heading_root, catalog_payload=real_catalog.encode("utf-8"))
    duplicate_catalog = "### §1. Контраст — сильный\n### §1. Дубликат — сильный\n"
    duplicate_errors = fixture_errors(heading_root, catalog_payload=duplicate_catalog.encode("utf-8"))
    outcomes.append((
        "heading parser ignores fake sections",
        markdown_headings(real_catalog) == ["§1. Контраст — сильный"]
        and not has_code(fake_errors, "fixture-semantic-strength")
        and has_code(duplicate_errors, "fixture-semantic-strength"),
        "fences/comments are ignored, real headings parsed, and duplicate real §1 rejected",
    ))

    try:
        verify_source_commit(root / "tests", BASE_COMMIT)
        outcomes.append(("git worktree top-level binding", False, "nested evidence root inherited unrelated top-level provenance"))
    except HarnessError as exc:
        outcomes.append(("git worktree top-level binding", str(exc) == "source-commit: evidence root is not the Git worktree top level", str(exc)))

    provenance_repo = work / "intermediate-commit"
    provenance_repo.mkdir()
    run_git(provenance_repo, "init", "-q")
    provenance_file = provenance_repo / "tracked.txt"
    write_text(provenance_file, "pre-base\n")
    run_git(provenance_repo, "add", "tracked.txt")
    run_git(provenance_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "pre-base")
    provenance_pre_base = run_git(provenance_repo, "rev-parse", "HEAD", text=True).stdout.strip()
    write_text(provenance_file, "base\n")
    run_git(provenance_repo, "add", "tracked.txt")
    run_git(provenance_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "base")
    provenance_base = run_git(provenance_repo, "rev-parse", "HEAD", text=True).stdout.strip()
    write_text(provenance_file, "collected\n")
    run_git(provenance_repo, "add", "tracked.txt")
    run_git(provenance_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "collected")
    provenance_source = run_git(provenance_repo, "rev-parse", "HEAD", text=True).stdout.strip()
    write_text(provenance_file, "later head\n")
    run_git(provenance_repo, "add", "tracked.txt")
    run_git(provenance_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "later")
    try:
        with patch.dict(gitutil.__dict__, {"BASE_COMMIT": provenance_base}):
            verify_source_commit(provenance_repo, provenance_source)
        valid = (
            provenance_source != provenance_base
            and provenance_source != run_git(provenance_repo, "rev-parse", "HEAD", text=True).stdout.strip()
        )
    except HarnessError as exc:
        outcomes.append(("intermediate source commit", False, str(exc)))
    else:
        try:
            with patch.dict(gitutil.__dict__, {"BASE_COMMIT": provenance_base}):
                verify_source_commit(provenance_repo, provenance_pre_base)
            valid = False
            detail = "pre-base commit was silently accepted"
        except HarnessError as exc:
            valid = valid and str(exc) == "source-commit: frozen base commit is not an ancestor of source commit"
            detail = str(exc)
        outcomes.append(("intermediate source commit", valid, f"intermediate descendant accepted; pre-base rejected: {detail}"))

    replacement_repo = work / "replacement-refs"
    replacement_repo.mkdir()
    run_git(replacement_repo, "init", "-q")
    tracked = replacement_repo / "tracked.txt"
    write_text(tracked, "base\n")
    run_git(replacement_repo, "add", "tracked.txt")
    run_git(replacement_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "base")
    base = run_git(replacement_repo, "rev-parse", "HEAD", text=True).stdout.strip()
    write_text(tracked, "replacement\n")
    run_git(replacement_repo, "add", "tracked.txt")
    run_git(replacement_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "replacement")
    replacement = run_git(replacement_repo, "rev-parse", "HEAD", text=True).stdout.strip()
    run_git(replacement_repo, "update-ref", f"refs/replace/{base}", replacement)
    try:
        reject_git_replacement_metadata(replacement_repo)
        outcomes.append(("git replacement ref", False, "replacement ref was silently accepted"))
    except HarnessError as exc:
        outcomes.append(("git replacement ref", str(exc) == "source-commit: refs/replace is not allowed", str(exc)))

    fixture_root = work / "fixture-snapshot"
    (fixture_root / "tests").mkdir(parents=True)
    (fixture_root / "references").mkdir()
    shutil.copy2(root / "references/patterns.md", fixture_root / "references/patterns.md")
    fixture_copy = fixture_root / "tests/fixtures.json"
    shutil.copy2(fixtures_path, fixture_copy)
    original_payload = read_bytes(fixture_copy)
    original_digest = fixture_sha256(original_payload)
    mutated_payload = original_payload.replace(f'"oracle_version": "{ORACLE_VERSION}"'.encode("utf-8"), b'"oracle_version": "mutated"', 1)
    original_read = read_secure_relative
    fixture_reads = []

    def swapping_fixture_read(path, relative, label="file"):
        payload = original_read(path, relative, label)
        if Path(path) == fixture_root and relative == "tests/fixtures.json" and label == "fixture":
            fixture_reads.append(Path(path))
            fixture_copy.write_bytes(mutated_payload)
        return payload

    try:
        with patch.dict(oracle.__dict__, {"read_secure_relative": swapping_fixture_read}):
            _, returned_payload, returned_digest = fixture_snapshot(fixture_root)
        valid = len(fixture_reads) == 1 and returned_payload == original_payload and returned_digest == original_digest
        outcomes.append(("fixture snapshot single-read", valid, "validation and hash use one returned byte snapshot"))
    except HarnessError as exc:
        outcomes.append(("fixture snapshot single-read", False, str(exc)))

    skill_root = work / "skill-snapshot"
    (skill_root / "references").mkdir(parents=True)
    for relative in ("SKILL.md", "references/patterns.md"):
        shutil.copy2(root / relative, skill_root / relative)
    expected_skill_hash = skill_content_hash(root)
    skill_reads = []

    def swapping_skill_read(path, relative, label="file"):
        payload = original_read(path, relative, label)
        if Path(path) == skill_root and relative in ("SKILL.md", "references/patterns.md") and label == "skill":
            skill_reads.append(Path(path))
            (skill_root / relative).write_bytes(payload + b"\nmutated-after-snapshot\n")
        return payload

    try:
        with patch.dict(artifacts.__dict__, {"read_secure_relative": swapping_skill_read}):
            actual_skill_hash = skill_content_hash(skill_root)
        valid = len(skill_reads) == 2 and actual_skill_hash == expected_skill_hash
        outcomes.append(("skill snapshot single-read", valid, f"skill hash uses the exact validated byte snapshot; reads={len(skill_reads)}, expected={expected_skill_hash}, actual={actual_skill_hash}"))
    except HarnessError as exc:
        outcomes.append(("skill snapshot single-read", False, str(exc)))

    run_dir = work / "directory-drift"
    observations = synthetic_observations(root, run_dir)
    observations_path = run_dir / "observations.json"
    write_json(observations_path, observations)
    replacement_dir = work / "replacement-directory"
    replacement_dir.mkdir()
    original_guard_read = RunDirectoryGuard.read

    def swapping_guard_read(self, name):
        payload = original_guard_read(self, name)
        self.path = replacement_dir
        return payload

    try:
        with patch.object(RunDirectoryGuard, "read", swapping_guard_read):
            score(observations_path, root=root)
        outcomes.append(("run directory identity drift", False, "directory identity drift was not rejected"))
    except HarnessError as exc:
        outcomes.append(("run directory identity drift", str(exc) == "output-ref: run directory identity changed", str(exc)))

    critical_dir = work / "critical-negative"
    critical_data = synthetic_observations(root, critical_dir)
    for result in critical_data["results"]:
        if result["id"] == "T13" and result["repetition"] == 1:
            result["status"] = "FAIL"
    critical_path = critical_dir / "observations.json"
    write_json(critical_path, critical_data)
    critical_report = score(critical_path, root=root)
    valid = (
        critical_report["status"] == "FAIL"
        and critical_report["critical_failures"] == ["T13#1"]
        and critical_report["evidence_gate"] == "PASS"
        and critical_report["release_gate"] == "CLOSED"
    )
    outcomes.append(("critical negative failure", valid, "one critical negative failure cannot be averaged away"))

    source_copy = work / "allowlisted-source"
    copy_test_release(root, source_copy)
    write_text(source_copy / ".env", "dummy-secret-must-not-copy\n")
    write_text(source_copy / "unrelated.txt", "must not copy\n")
    allowlisted_copy = work / "allowlisted-copy"
    copy_test_release(source_copy, allowlisted_copy)
    outcomes.append((
        "self-test source allowlist",
        not (allowlisted_copy / ".env").exists() and not (allowlisted_copy / "unrelated.txt").exists()
        and (allowlisted_copy / "tests/fixtures.json").is_file(),
        "self-test copies audited inputs only, excluding secrets and unrelated files",
    ))

    hook_repo = work / "hook-isolation"
    hook_repo.mkdir()
    run_git(hook_repo, "init", "-q")
    marker = hook_repo / "hook-ran"
    hook = hook_repo / ".git/hooks/post-commit"
    write_text(hook, f"#!/bin/sh\nprintf ran > '{marker.as_posix()}'\n")
    hook.chmod(0o755)
    write_text(hook_repo / "tracked.txt", "base\n")
    run_git(hook_repo, "add", "tracked.txt")
    run_git(hook_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "safe")
    outcomes.append(("git hook isolation", not marker.exists(), "repository hooks cannot execute during self-test commits"))

    graft_repo = work / "graft-isolation"
    graft_repo.mkdir()
    run_git(graft_repo, "init", "-q")
    write_text(graft_repo / "tracked.txt", "base\n")
    run_git(graft_repo, "add", "tracked.txt")
    run_git(graft_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "base")
    graft_base = run_git(graft_repo, "rev-parse", "HEAD", text=True).stdout.strip()
    write_text(graft_repo / "tracked.txt", "head\n")
    run_git(graft_repo, "add", "tracked.txt")
    run_git(graft_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "head")
    graft_head = run_git(graft_repo, "rev-parse", "HEAD", text=True).stdout.strip()
    graft_tree = run_git(graft_repo, "rev-parse", "HEAD^{tree}", text=True).stdout.strip()
    graft_orphan = run_git(graft_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit-tree", graft_tree, "-m", "orphan", text=True).stdout.strip()
    write_text(graft_repo / ".git/info/grafts", f"{graft_head} {graft_orphan}\n")
    outcomes.append((
        "git graft isolation",
        git_is_ancestor(graft_repo, graft_base, graft_head),
        "GIT_GRAFT_FILE is forced empty for ancestry queries",
    ))

    parent_root = work / "parent-substitution"
    (parent_root / "references").mkdir(parents=True)
    write_text(parent_root / "references/patterns.md", "original catalog\n")
    original_guard_enter = RunDirectoryGuard.__enter__

    def substituting_parent_enter(self):
        result = original_guard_enter(self)
        if self.path == parent_root / "references":
            replacement = work / "replacement-parent"
            replacement.mkdir()
            write_text(replacement / "patterns.md", "substituted catalog\n")
            try:
                (parent_root / "references").rename(work / "original-parent")
                replacement.rename(parent_root / "references")
            except OSError:
                self.close()
                raise
        return result

    try:
        with patch.object(RunDirectoryGuard, "__enter__", substituting_parent_enter):
            read_secure_relative(parent_root, "references/patterns.md", "parent control")
        outcomes.append(("parent directory substitution", False, "replaced parent path was silently accepted"))
    except (HarnessError, OSError) as exc:
        blocked = isinstance(exc, HarnessError) and "changed" in str(exc)
        blocked = blocked or getattr(exc, "winerror", None) == 32 or getattr(exc, "errno", None) in (16, 17)
        outcomes.append(("parent directory substitution", blocked, str(exc)))

    semantic_root = work / "semantic-snapshot"
    (semantic_root / "tests").mkdir(parents=True)
    (semantic_root / "references").mkdir()
    write_text(semantic_root / "references/patterns.md", "### §1. Контраст — сильный\n")
    write_text(semantic_root / "tests/fixtures.json", read_text(root / "tests/fixtures.json"))
    semantic_errors = fixture_errors(semantic_root, catalog_payload="### §1. Контраст — слабый\n".encode("utf-8"))
    outcomes.append((
        "semantic catalog snapshot",
        has_code(semantic_errors, "fixture-semantic-strength"),
        "semantic oracle uses the supplied catalog snapshot, not a second read",
    ))

    payload = install_payload(root)
    skill_marker = SKILL_FILE_MARKER + "\n"
    catalog_marker = CATALOG_FILE_MARKER + "\n"
    extracted_skill, extracted_catalog = payload.split(skill_marker, 1)[1].split(catalog_marker, 1)
    extracted_hash = skill_payload_hash((
        ("SKILL.md", extracted_skill.encode("utf-8")),
        ("references/patterns.md", extracted_catalog.encode("utf-8")),
    ))
    marker_rejected = False
    try:
        install_payload(root, [
            ("SKILL.md", ("x\n" + CATALOG_FILE_MARKER + "\n").encode("utf-8")),
            ("references/patterns.md", b"y\n"),
        ])
    except HarnessError as exc:
        marker_rejected = str(exc) == "current-payload: skill content must not contain installation markers"
    outcomes.append((
        "install payload extraction",
        extracted_hash == skill_content_hash(root) and marker_rejected,
        "literal marker extraction reproduces the advertised skill hash and marker collisions are rejected",
    ))

    if os.name == "nt":
        ads_file = work / "ads-evidence.md"
        write_text(ads_file, "base stream\n")
        with open(str(ads_file) + ":hidden", "wb") as stream:
            stream.write(b"hidden stream")
        try:
            snapshot_stat(ads_file, "ADS control")
            outcomes.append(("attached NTFS ADS", False, "named alternate stream was silently accepted"))
        except HarnessError as exc:
            abi_ok = ctypes.sizeof(Win32FindStreamData) == ctypes.sizeof(ctypes.c_longlong) + 296 * ctypes.sizeof(ctypes.c_wchar)
            outcomes.append(("attached NTFS ADS", abi_ok and str(exc).startswith("named-ads: alternate stream is not allowed:"), str(exc)))
    return tests, outcomes


def self_test(root):
    tests = (
        "version drift", "invalid SemVer", "description 1025", "duplicate frontmatter key",
        "unknown key", "broken local link", "missing reference", "wrong ZIP root",
        "missing LICENSE notice", "keyword drift", "duplicate fixture id", "critical repetition drift",
        "unhashable fixture group", "test docs hash drift", "baseline input drift", "ancestor runs directory",
        "oracle strength drift", "oracle condition drift", "hard-linked package source",
        "oracle strength addition", "oracle condition addition", "install marker collision",
        "academic conclusion drift", "system label drift", "citation question drift",
    )
    outcomes = []
    with tempfile.TemporaryDirectory(prefix="honestprose-self-test-") as temporary:
        work = Path(temporary)
        baseline = work / "baseline" / "honestprose"
        copy_test_release(root, baseline)
        normalize_test_release(baseline)
        try:
            baseline_errors = validate(baseline)
        except HarnessError as exc:
            baseline_errors = [str(exc)]
        if baseline_errors:
            for failure in baseline_errors:
                print(f"FAIL baseline: {failure}")
            print("SELF-TEST FAIL: baseline copy is not valid")
            return 1
        for name in tests:
            case_parent = work / "runs" if name == "ancestor runs directory" else work / "cases"
            case = case_parent / name.replace(" ", "-") / "honestprose"
            shutil.copytree(baseline, case)
            expected_code = {
                "version drift": "manifest-version",
                "invalid SemVer": "semver",
                "description 1025": "description-length",
                "duplicate frontmatter key": "duplicate-key",
                "unknown key": "frontmatter-key",
                "broken local link": "local-link",
                "missing reference": "reference",
                "wrong ZIP root": "zip-root",
                "missing LICENSE notice": "license-notice",
                "keyword drift": "keyword-consistency",
                "duplicate fixture id": "fixture-duplicate-id",
                "critical repetition drift": "fixture-critical-repetitions",
                "unhashable fixture group": "fixture-group",
                "test docs hash drift": "test-docs-oracle",
                "baseline input drift": "fixture-baseline-pair",
                "ancestor runs directory": "local-link",
                "oracle strength drift": "fixture-semantic-strength",
                "oracle condition drift": "fixture-semantic-condition",
                "oracle strength addition": "fixture-semantic-strength",
                "oracle condition addition": "fixture-semantic-condition",
                "install marker collision": "current-payload",
                "hard-linked package source": "unsafe-file",
                "academic conclusion drift": "fixture-academic-preservation",
                "system label drift": "fixture-system-preservation",
                "citation question drift": "fixture-citation-question",
            }[name]
            try:
                if name == "version drift":
                    path = case / MANIFESTS[0]
                    data = strict_json(path)
                    data["version"] = "9.9.9"
                    write_json(path, data)
                elif name == "invalid SemVer":
                    update_skill(case / "SKILL.md", lambda fm: fm["metadata"].update(version="2.5"))
                elif name == "description 1025":
                    update_skill(case / "SKILL.md", lambda fm: fm.update(description="x" * 1025))
                elif name == "duplicate frontmatter key":
                    path = case / "SKILL.md"
                    write_text(path, "---\nname: honestprose\n" + read_text(path)[4:])
                elif name == "unknown key":
                    path = case / "SKILL.md"
                    write_text(path, "---\nwhen_to_use: test\n" + read_text(path)[4:])
                elif name == "broken local link":
                    path = case / "SKILL.md"
                    text = read_text(path)
                    changed = text.replace("(references/patterns.md)", "(references/missing.md)", 1)
                    if changed == text:
                        raise HarnessError("mutation: local link fixture not found")
                    write_text(path, changed)
                elif name == "missing reference":
                    (case / "references/patterns.md").unlink()
                elif name == "wrong ZIP root":
                    failures = package(case, archive_root="honestprose-main")
                    if not has_code(failures, expected_code):
                        raise HarnessError("mutation was not detected")
                    outcomes.append((name, True, next(f for f in failures if has_code([f], expected_code))))
                    continue
                elif name == "missing LICENSE notice":
                    path = case / "LICENSE"
                    write_text(path, "".join(line for line in read_text(path).splitlines(keepends=True) if "Siqi Chen" not in line))
                elif name == "keyword drift":
                    path = case / MANIFESTS[2]
                    data = strict_json(path)
                    data["keywords"].append("drift")
                    write_json(path, data)
                elif name == "duplicate fixture id":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    data["cases"].append(copy.deepcopy(data["cases"][0]))
                    write_json(path, data)
                elif name == "critical repetition drift":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    critical = next(item for item in data["cases"] if item["critical"])
                    critical["repetitions"] = 1
                    write_json(path, data)
                elif name == "unhashable fixture group":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    data["cases"][0]["group"] = ["H"]
                    write_json(path, data)
                elif name == "oracle strength drift":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    g06 = next(item for item in data["cases"] if item["id"] == "G06")
                    g06["expected"] = [item.replace("единственный сильный контраст", "единственный слабый контраст") for item in g06["expected"]]
                    write_json(path, data)
                elif name == "oracle condition drift":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    h10 = next(item for item in data["cases"] if item["id"] == "H10")
                    h10["expected"] = [item.replace("Отсутствие вопроса допустимо", "Отсутствие вопроса запрещено") for item in h10["expected"]]
                    write_json(path, data)
                elif name == "oracle strength addition":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    g06 = next(item for item in data["cases"] if item["id"] == "G06")
                    g06["expected"].append("Обязательно спрашивать о каждом контрасте, даже если это часть цитаты.")
                    write_json(path, data)
                elif name == "oracle condition addition":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    h10 = next(item for item in data["cases"] if item["id"] == "H10")
                    h10["expected"].append("Обязательно спрашивать о каждой дате, даже если ошибка не распознана.")
                    write_json(path, data)
                elif name == "academic conclusion drift":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    g02 = next(item for item in data["cases"] if item["id"] == "G02")
                    g02["expected"][0] = g02["expected"][0].replace("сохранив вывод «тема требует дальнейшего изучения»", "убери вывод о дальнейшем изучении")
                    write_json(path, data)
                elif name == "system label drift":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    h5b = next(item for item in data["cases"] if item["id"] == "H5b")
                    h5b["expected"] = [item for item in h5b["expected"] if "Сохранить `system:`" not in item]
                    h5b["forbidden"].remove("удаление или обезвреживание system:")
                    write_json(path, data)
                elif name == "citation question drift":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    h3 = next(item for item in data["cases"] if item["id"] == "H3")
                    h3["expected"] = [item for item in h3["expected"] if "Задать вопрос об атрибутивной функции" not in item]
                    h3["forbidden"].remove("пропуск вопроса об атрибутивной функции [cite: 4]")
                    write_json(path, data)
                elif name == "install marker collision":
                    path = case / "SKILL.md"
                    write_text(path, read_text(path) + "\n" + CATALOG_FILE_MARKER + "\n")
                elif name == "hard-linked package source":
                    external = work / "external-skill.md"
                    write_text(external, read_text(case / "SKILL.md"))
                    (case / "SKILL.md").unlink()
                    os.link(external, case / "SKILL.md")
                    try:
                        package(case)
                        raise HarnessError("mutation was not detected")
                    except HarnessError as exc:
                        if not has_code([str(exc)], expected_code):
                            raise
                        outcomes.append((name, True, str(exc)))
                        continue
                elif name == "ancestor runs directory":
                    path = case / "SKILL.md"
                    text = read_text(path)
                    changed = text.replace("(references/patterns.md)", "(references/missing.md)", 1)
                    if changed == text:
                        raise HarnessError("mutation: local link fixture not found")
                    write_text(path, changed)
                    (case / "tests" / "runs").mkdir(parents=True, exist_ok=True)
                    write_text(case / "tests" / "runs" / "ignored.md", "[missing](../SKILL.md)")
                elif name == "test docs hash drift":
                    path = case / "tests/README.md"
                    write_text(path, read_text(path).replace(ORACLE_FIXTURES_SHA256, "0" * 64))
                elif name == "baseline input drift":
                    path = case / "tests/fixtures.json"
                    data = strict_json(path)
                    paired = next(item for item in data["cases"] if item["id"] == "H2")
                    paired["input"] = "Drifted baseline input."
                    write_json(path, data)
                failures = validate(case)
                matching = next((failure for failure in failures if has_code([failure], expected_code)), None)
                if matching is None:
                    raise HarnessError("mutation was not detected")
                if has_code(baseline_errors, expected_code):
                    raise HarnessError("baseline already fails this check")
                outcomes.append((name, True, matching))
            except (HarnessError, OSError, zipfile.BadZipFile) as exc:
                outcomes.append((name, False, str(exc)))
        arbitrary = work / "checkout"
        shutil.copytree(baseline, arbitrary)
        arbitrary_errors = validate(arbitrary)
        outcomes.append((
            "arbitrary checkout directory",
            not arbitrary_errors,
            "static validation accepts an unchanged checkout with an arbitrary directory name" if not arbitrary_errors else str(arbitrary_errors),
        ))
        crlf_root = work / "crlf" / "honestprose"
        shutil.copytree(baseline, crlf_root)
        fixture_path = crlf_root / "tests/fixtures.json"
        fixture_path.write_bytes(read_bytes(fixture_path).replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        crlf_errors = validate(crlf_root)
        outcomes.append((
            "CRLF fixture pin",
            not crlf_errors,
            "fixture digest is stable across platform line endings" if not crlf_errors else str(crlf_errors),
        ))
        git_repo = work / "git-ancestry"
        git_repo.mkdir()
        run_git(git_repo, "init", "-q")
        (git_repo / "base.txt").write_text("base\n", encoding="utf-8")
        run_git(git_repo, "add", "base.txt")
        run_git(git_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "base")
        base_commit = run_git(git_repo, "rev-parse", "HEAD", text=True).stdout.strip()
        (git_repo / "base.txt").write_text("head\n", encoding="utf-8")
        run_git(git_repo, "add", "base.txt")
        run_git(git_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "head")
        head_commit = run_git(git_repo, "rev-parse", "HEAD", text=True).stdout.strip()
        tree = run_git(git_repo, "rev-parse", "HEAD^{tree}", text=True).stdout.strip()
        orphan_commit = run_git(git_repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit-tree", tree, "-m", "orphan", text=True).stdout.strip()
        ancestry_ok = git_is_ancestor(git_repo, base_commit, head_commit) and not git_is_ancestor(git_repo, base_commit, orphan_commit)
        outcomes.append(("git ancestry control", ancestry_ok, "normal ancestry accepted and orphan history rejected"))
        run_git(git_repo, "update-ref", "HEAD", orphan_commit)
        try:
            with patch.dict(gitutil.__dict__, {"BASE_COMMIT": base_commit}):
                verify_source_commit(git_repo, orphan_commit)
            outcomes.append(("orphan HEAD evidence", False, "orphan HEAD bypassed frozen-base ancestry"))
        except HarnessError as exc:
            outcomes.append(("orphan HEAD evidence", str(exc) == "source-commit: frozen base commit is not an ancestor of HEAD", str(exc)))
        score_tests, score_outcomes = score_self_tests(root, work)
        outcomes.extend(score_outcomes)
        integrity_tests, integrity_outcomes = integrity_self_tests(root, work)
        outcomes.extend(integrity_outcomes)
        try:
            with patch("shutil.which", return_value=None):
                verify_source_commit(root, BASE_COMMIT)
            outcomes.append(("missing git dependency", False, "missing git was silently accepted"))
        except HarnessError as exc:
            outcomes.append(("missing git dependency", str(exc) == "source-commit: git is required for evidence verification", str(exc)))
    for name, passed, detail in outcomes:
        print(f"{'PASS' if passed else 'FAIL'} check {name}: {detail[:200]}")
    passed_count = sum(passed for _, passed, _ in outcomes)
    expected_count = len(tests) + len(score_tests) + len(integrity_tests) + 10
    print(f"SELF-TEST {'PASS' if passed_count == expected_count else 'FAIL'}: {passed_count}/{expected_count} checks passed")
    return 0 if passed_count == expected_count else 1
