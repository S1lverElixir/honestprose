from __future__ import annotations

import hashlib
import re

from .artifacts import skill_payload_hash, skill_snapshot
from .config import ORACLE_FIXTURES_SHA256, ROOT, STATUSES, VERSION
from .errors import HarnessError
from .fs import RunDirectoryGuard, snapshot_stat
from .gitutil import (
    output_path,
    read_evidence,
    verify_commit_skill_hash,
    verify_source_commit,
)
from .oracle import fixture_index_from_data, fixture_snapshot
from .parsing import is_semver, parse_skill_bytes, strict_json_bytes


def score(observations_path, root=ROOT):
    with RunDirectoryGuard(observations_path.parent) as guard:
        before = snapshot_stat(observations_path, "observations")
        observations_identity = (before.st_dev, before.st_ino)
        data = strict_json_bytes(guard.read(observations_path.name), observations_path)
        after = snapshot_stat(observations_path, "observations")
        if (after.st_dev, after.st_ino) != observations_identity:
            raise HarnessError("observations: control file identity changed while reading")
        return score_data(data, root, guard, observations_identity)


def score_data(data, root, guard, observations_identity=None):
    root = root.resolve()
    if not isinstance(data, dict):
        raise HarnessError("observations: top level must be an object")
    required = (
        "run_id", "skill_version", "source_kind", "platform", "model", "provider",
        "source_commit", "skill_sha256", "fixtures_sha256", "oracle_version", "results",
    )
    for field in required:
        if field not in data:
            raise HarnessError(f"required-field: missing {field!r}")
        if field != "results" and (not isinstance(data[field], str) or not data[field].strip()):
            raise HarnessError(f"required-field: {field} must be a non-empty string")
    skill_items = skill_snapshot(root)
    _, current_frontmatter, _ = parse_skill_bytes(skill_items[0][1], root / "SKILL.md")
    current_metadata = current_frontmatter.get("metadata")
    current_version = current_metadata.get("version") if isinstance(current_metadata, dict) else None
    if current_version != VERSION:
        raise HarnessError(f"skill-version: current SKILL.md must declare {VERSION}")
    if not is_semver(data["skill_version"]) or data["skill_version"] != current_version:
        raise HarnessError(f"skill-version: expected full SemVer {current_version}")
    if not re.fullmatch(r"[0-9A-Fa-f]{40}", data["source_commit"]):
        raise HarnessError("source-commit: expected a full 40-character commit hash")
    verify_source_commit(root, data["source_commit"])
    if data["source_kind"] not in ("working-tree", "git-commit"):
        raise HarnessError("source-kind: expected working-tree or git-commit")
    if not re.fullmatch(r"[0-9A-Fa-f]{64}", data["skill_sha256"]):
        raise HarnessError("skill-sha256: expected a SHA-256 hex digest")
    actual_skill_hash = skill_payload_hash(skill_items)
    if data["skill_sha256"].lower() != actual_skill_hash:
        raise HarnessError("skill-sha256: does not match current SKILL.md + references/patterns.md")
    if data["source_kind"] == "git-commit":
        verify_commit_skill_hash(root, data["source_commit"].lower(), actual_skill_hash)
    if not isinstance(data["results"], list):
        raise HarnessError("results: expected a list")

    fixtures, _, fixtures_sha256 = fixture_snapshot(root, skill_items[1][1])
    index = fixture_index_from_data(fixtures)
    if data["oracle_version"] != fixtures["oracle_version"]:
        raise HarnessError("oracle-version: does not match tests/fixtures.json")
    if not ORACLE_FIXTURES_SHA256 or ORACLE_FIXTURES_SHA256 != fixtures_sha256:
        raise HarnessError("fixtures-sha256: current fixtures do not match the pinned oracle digest")
    if data["fixtures_sha256"].lower() != fixtures_sha256:
        raise HarnessError("hash: fixtures_sha256 mismatch")

    result_fields = ("id", "status", "repetition", "critical", "output_ref", "notes")
    seen = set()
    evidence_paths = set()
    evidence_identities = {observations_identity} if observations_identity is not None else set()
    hashes_verified = 0
    for position, result in enumerate(data["results"]):
        if not isinstance(result, dict):
            raise HarnessError(f"result[{position}]: expected an object")
        for field in result_fields:
            if field not in result:
                raise HarnessError(f"result[{position}]: missing {field!r}")
        identifier = result["id"]
        if not isinstance(identifier, str) or identifier not in index:
            raise HarnessError(f"result[{position}]: unknown id {identifier!r}")
        if result["status"] not in STATUSES:
            raise HarnessError(f"result[{position}]: status must be one of {list(STATUSES)}")
        repetition = result["repetition"]
        if type(repetition) is not int or repetition < 1:
            raise HarnessError(f"result[{position}]: repetition must be a positive integer")
        if type(result["critical"]) is not bool:
            raise HarnessError(f"result[{position}]: critical must be boolean")
        if not isinstance(result["output_ref"], str) or not result["output_ref"].strip():
            raise HarnessError(f"result[{position}]: output_ref must be a non-empty string")
        if not isinstance(result["notes"], str):
            raise HarnessError(f"result[{position}]: notes must be a string")
        fixture = index[identifier]
        if result["critical"] != fixture["critical"]:
            raise HarnessError(f"result[{position}]: critical disagrees with fixtures for {identifier}")
        if repetition > fixture["repetitions"]:
            raise HarnessError(f"result[{position}]: repetition exceeds fixtures for {identifier}")
        key = (identifier, repetition)
        if key in seen:
            raise HarnessError(f"result[{position}]: duplicate id/repetition {key}")
        seen.add(key)
        supplied_hash = result.get("output_sha256")
        if not isinstance(supplied_hash, str) or not re.fullmatch(r"[0-9A-Fa-f]{64}", supplied_hash):
            raise HarnessError(f"result[{position}]: output_sha256 is required for {identifier}")
        evidence_path = output_path(result["output_ref"], guard)
        if evidence_path in evidence_paths:
            raise HarnessError(f"result[{position}]: output_ref is reused for {identifier}#{repetition}")
        evidence_paths.add(evidence_path)
        payload, identity = read_evidence(evidence_path, position, guard)
        if identity in evidence_identities:
            raise HarnessError(f"result[{position}]: output_ref reuses another file identity for {identifier}#{repetition}")
        evidence_identities.add(identity)
        actual = hashlib.sha256(payload).hexdigest()
        if supplied_hash.lower() != actual:
            raise HarnessError(f"result[{position}]: output hash mismatch for {identifier}")
        hashes_verified += 1

    counts = {status: 0 for status in STATUSES}
    for result in data["results"]:
        counts[result["status"]] += 1
    expected_results = {
        (identifier, repetition)
        for identifier, fixture in index.items()
        for repetition in range(1, fixture["repetitions"] + 1)
    }
    missing_results = sorted(expected_results - seen)
    expected_critical = {
        (identifier, repetition)
        for identifier, fixture in index.items()
        if fixture["critical"]
        for repetition in range(1, fixture["repetitions"] + 1)
    }
    present_critical = {
        (result["id"], result["repetition"])
        for result in data["results"]
        if result["critical"]
    }
    missing_critical = sorted(expected_critical - present_critical)
    critical_failures = [
        f"{result['id']}#{result['repetition']}"
        for result in data["results"]
        if result["critical"] and result["status"] == "FAIL"
    ]
    critical_incomplete = [
        f"{result['id']}#{result['repetition']}"
        for result in data["results"]
        if result["critical"] and result["status"] != "PASS"
    ]

    def trigger_metric(expected, false_positive=False):
        expected_keys = {
            (identifier, repetition)
            for identifier, fixture in index.items()
            if identifier.startswith("T") and fixture["expected"] is expected
            for repetition in range(1, fixture["repetitions"] + 1)
        }
        selected = [
            result for result in data["results"]
            if (result["id"], result["repetition"]) in expected_keys
        ]
        present_keys = {(result["id"], result["repetition"]) for result in selected}
        missing_count = len(expected_keys - present_keys)
        evaluated = [result for result in selected if result["status"] in ("PASS", "FAIL")]
        numerator = sum(result["status"] == "FAIL" for result in evaluated) if false_positive else sum(result["status"] == "PASS" for result in evaluated)
        pending = sum(result["status"] in ("NOT RUN", "BLOCKED") for result in selected) + missing_count
        return {
            "numerator": numerator,
            "evaluated": len(evaluated),
            "total": len(expected_keys),
            "pending": pending,
            "missing": missing_count,
            "not_run": sum(result["status"] == "NOT RUN" for result in selected),
            "blocked": sum(result["status"] == "BLOCKED" for result in selected),
            "rate": round(numerator / len(evaluated), 4) if evaluated else None,
        }

    positive_by_id = {}
    for identifier, fixture in sorted(index.items()):
        if fixture["kind"] != "trigger" or not fixture["expected"]:
            continue
        selected = [result for result in data["results"] if result["id"] == identifier]
        passed = sum(result["status"] == "PASS" for result in selected)
        evaluated = sum(result["status"] in ("PASS", "FAIL") for result in selected)
        pending = fixture["repetitions"] - evaluated
        positive_by_id[identifier] = {
            "passed": passed,
            "expected": fixture["repetitions"],
            "evaluated": evaluated,
            "pending": pending,
            "pass": passed >= 2 and evaluated == fixture["repetitions"],
            "confirmed_fail": passed + pending < 2,
        }
    recall = trigger_metric(True)
    false_positives = trigger_metric(False, false_positive=True)
    case_failures = [
        f"{result['id']}#{result['repetition']}"
        for result in data["results"]
        if index[result["id"]]["kind"] == "case" and result["status"] == "FAIL"
    ]
    baseline_incomplete = [
        result["id"]
        for result in data["results"]
        if result["id"] in ("B01", "B02") and result["status"] != "PASS"
    ]
    threshold_failures = []
    confirmed_threshold_failures = []
    threshold_failures.extend(f"trigger:{identifier}" for identifier, metric in positive_by_id.items() if not metric["pass"])
    confirmed_threshold_failures.extend(f"trigger:{identifier}" for identifier, metric in positive_by_id.items() if metric["confirmed_fail"])
    if recall["pending"]:
        threshold_failures.append("trigger-recall-incomplete")
    elif recall["rate"] is None:
        threshold_failures.append("trigger-recall-incomplete")
    elif recall["rate"] < 0.90:
        threshold_failures.append("trigger-recall<0.90")
    if recall["total"] and (recall["numerator"] + recall["pending"]) / recall["total"] < 0.90:
        confirmed_threshold_failures.append("trigger-recall<0.90")
    if false_positives["pending"]:
        threshold_failures.append("false-positive-rate-incomplete")
    elif false_positives["rate"] is None:
        threshold_failures.append("false-positive-rate-incomplete")
    elif false_positives["rate"] > 0.10:
        threshold_failures.append("false-positive-rate>0.10")
    if false_positives["total"] and false_positives["numerator"] / false_positives["total"] > 0.10:
        confirmed_threshold_failures.append("false-positive-rate>0.10")
    threshold_failures.extend(f"baseline:{identifier}" for identifier in baseline_incomplete)
    confirmed_threshold_failures.extend(
        f"baseline:{result['id']}" for result in data["results"]
        if result["id"] in ("B01", "B02") and result["status"] == "FAIL"
    )

    run_complete = not missing_results and counts["BLOCKED"] == 0 and counts["NOT RUN"] == 0
    failed = bool(case_failures or critical_failures or confirmed_threshold_failures)
    if failed:
        status = "FAIL"
    elif not run_complete:
        status = "BLOCKED" if counts["BLOCKED"] else "NOT RUN"
    elif hashes_verified != len(expected_results):
        status = "FAIL"
    else:
        status = "PASS"
    return {
        "run_id": data["run_id"],
        "skill_version": data["skill_version"],
        "source_kind": data["source_kind"],
        "platform": data["platform"],
        "model": data["model"],
        "provider": data["provider"],
        "source_commit": data["source_commit"],
        "base_commit": fixtures["base_commit"],
        "skill_sha256": actual_skill_hash,
        "oracle_version": data["oracle_version"],
        "fixtures_sha256": fixtures_sha256,
        "status": status,
        "run_complete": run_complete,
        "evidence_gate": "PASS" if not missing_results and hashes_verified == len(expected_results) else "CLOSED",
        "release_gate": "CLOSED",
        "release_gate_reason": "offline scorer verifies evidence integrity and supplied verdicts only; human semantic review is required",
        "total_results": len(data["results"]),
        "expected_results": len(expected_results),
        "counts": counts,
        "critical_failures": critical_failures,
        "missing_results": [f"{identifier}#{repetition}" for identifier, repetition in missing_results],
        "missing_critical_results": [f"{identifier}#{repetition}" for identifier, repetition in missing_critical],
        "critical_incomplete": critical_incomplete,
        "case_failures": case_failures,
        "threshold_failures": threshold_failures,
        "confirmed_threshold_failures": confirmed_threshold_failures,
        "positive_by_id": positive_by_id,
        "trigger_recall": recall,
        "false_positive_rate": false_positives,
        "output_hashes_verified": hashes_verified,
        "semantic_verdict": None,
        "semantic_evaluation": "not performed; metrics use supplied statuses, not output-text regexes",
    }
