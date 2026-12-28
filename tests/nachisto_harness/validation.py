from __future__ import annotations

import re

from .artifacts import payload_errors, skill_snapshot
from .config import (
    DEFAULT_TESTED_TOTAL,
    FM_KEYS,
    LEGACY_ADDITIONS,
    LICENSE_NOTICES,
    MANIFESTS,
    ORACLE_FIXTURES_SHA256,
    ORACLE_VERSION,
    VERSION,
)
from .errors import HarnessError, issue
from .fs import read_secure_relative, read_text
from .markdown import (
    local_link_errors,
    markdown_files,
    privacy_warning,
    valid_keywords,
)
from .oracle import fixture_errors, fixture_sha256
from .parsing import body_metrics, is_semver, parse_skill_bytes, strict_json_bytes


def validate(root, repo_checks=True, pin_oracle=True):
    root = root.resolve()
    errors = []

    def check(condition, code, message):
        if not condition:
            errors.append(issue(code, message))

    skill_text = None
    skill_items = []
    metadata = {}
    version = VERSION
    try:
        skill_items = skill_snapshot(root)
        skill_text, frontmatter, body = parse_skill_bytes(skill_items[0][1], root / "SKILL.md")
    except HarnessError as exc:
        errors.append(str(exc))
        frontmatter = None
        body = None
    if frontmatter is not None:
        check(set(frontmatter) == FM_KEYS, "frontmatter-key", f"expected exactly {sorted(FM_KEYS)}")
        check(frontmatter.get("name") == "nachisto", "name", "frontmatter name must be nachisto")
        description = frontmatter.get("description")
        check(
            isinstance(description, str)
            and bool(description.strip())
            and "\n" not in description
            and "\r" not in description,
            "description",
            "description must be a non-empty one-line string",
        )
        check(isinstance(description, str) and len(description) <= 200, "description-length", "limit is 200 Unicode characters for Claude custom-skill compatibility")
        check(frontmatter.get("license") == "MIT", "license", "frontmatter license must be MIT")
        metadata = frontmatter.get("metadata")
        check(isinstance(metadata, dict) and set(metadata) == {"version"}, "metadata", "metadata must contain only version")
        if isinstance(metadata, dict):
            candidate = metadata.get("version")
            check(is_semver(candidate), "semver", f"invalid full SemVer: {candidate!r}")
            check(candidate == VERSION, "release-version", f"expected {VERSION}, got {candidate!r}")
            if is_semver(candidate):
                version = candidate
        check("Добавлено" not in skill_text, "added-section", "SKILL.md must not contain the Добавлено report section")
        check(
            not any(re.search(pattern, skill_text, re.I) for pattern in LEGACY_ADDITIONS),
            "legacy-addition",
            "SKILL.md still permits adding details from model knowledge",
        )
    if body is not None:
        metrics = body_metrics(body)
        check(metrics["lines"] < 500, "body-lines", f"{metrics['lines']} lines; limit is <500")
        check(metrics["words"] <= 5000, "body-words", f"{metrics['words']} words; limit is 5000")

    manifests = {}
    for relative in MANIFESTS:
        try:
            manifests[relative] = strict_json_bytes(read_secure_relative(root, relative, "manifest"), root / relative)
        except HarnessError as exc:
            errors.append(issue("manifest-json", f"{relative}: {exc}"))
    claude = manifests.get(MANIFESTS[0], {})
    marketplace = manifests.get(MANIFESTS[1], {})
    cursor = manifests.get(MANIFESTS[2], {})
    for label, manifest in (("claude", claude), ("cursor", cursor)):
        if isinstance(manifest, dict):
            check(is_semver(manifest.get("version")), "manifest-semver", f"{label} version is not full SemVer")
            check(manifest.get("version") == version, "manifest-version", f"{label} version must equal SKILL.md ({version})")
    plugins = marketplace.get("plugins") if isinstance(marketplace, dict) else None
    named = [item for item in plugins if isinstance(item, dict) and item.get("name") == "nachisto"] if isinstance(plugins, list) else []
    check(len(named) == 1, "marketplace-plugin", "marketplace must contain one nachisto plugin")
    market_plugin = named[0] if len(named) == 1 else {}
    check(isinstance(marketplace, dict) and marketplace.get("name") == "nachisto", "marketplace-name", "marketplace name must be nachisto")
    check(market_plugin.get("source") == "./", "marketplace-source", "marketplace source must be ./")
    check(claude.get("skills") == ["./"] if isinstance(claude, dict) else False, "claude-skills", 'Claude skills must be ["./"]')

    records = [("claude", claude), ("cursor", cursor), ("marketplace", market_plugin)]
    for label, record in records:
        if isinstance(record, dict):
            check(record.get("name") == "nachisto", "manifest-name", f"{label} name differs")
            check(record.get("license") == "MIT", "manifest-license", f"{label} license differs")
    descriptions = [record.get("description") if isinstance(record, dict) else None for _, record in records]
    check(
        all(isinstance(value, str) and value.strip() and "\n" not in value and "\r" not in value for value in descriptions)
        and len(set(descriptions)) == 1,
        "description-consistency",
        "manifest descriptions must be non-empty, one-line, and identical (one bilingual text is allowed)",
    )
    keywords = [record.get("keywords") if isinstance(record, dict) else None for _, record in records]
    check(all(valid_keywords(value) for value in keywords), "keywords", "keywords must be non-empty unique string lists")
    check(all(value == keywords[0] for value in keywords), "keyword-consistency", "manifest keywords differ")

    try:
        license_text = read_text(root / "LICENSE")
        for notice in LICENSE_NOTICES:
            check(notice in license_text, "license-notice", f"missing {notice!r}")
    except HarnessError as exc:
        errors.append(issue("license-notice", str(exc)))
    reference = root / "references/patterns.md"
    check(reference.is_file(), "reference", "references/patterns.md is missing")

    if repo_checks:
        fixture_bytes = read_secure_relative(root, "tests/fixtures.json", "fixture")
        catalog_bytes = skill_items[1][1] if len(skill_items) == 2 else b""
        errors.extend(fixture_errors(root, fixture_bytes, catalog_bytes))
        errors.extend(payload_errors(root, skill_items))
        fixture_digest = fixture_sha256(fixture_bytes)
        if pin_oracle:
            if not ORACLE_FIXTURES_SHA256:
                errors.append(issue(
                    "oracle-sha256",
                    f"ORACLE_FIXTURES_SHA256 is empty; insert {fixture_digest} after updating the oracle fixtures",
                ))
            elif not re.fullmatch(r"[0-9a-f]{64}", ORACLE_FIXTURES_SHA256):
                errors.append(issue("oracle-sha256", "ORACLE_FIXTURES_SHA256 must be 64 lowercase hexadecimal characters"))
            elif ORACLE_FIXTURES_SHA256 != fixture_digest:
                errors.append(issue(
                    "oracle-sha256",
                    f"ORACLE_FIXTURES_SHA256 mismatch: expected {ORACLE_FIXTURES_SHA256}, current fixture {fixture_digest}",
                ))
        try:
            changelog = read_text(root / "CHANGELOG.md")
            headings = re.findall(r"(?m)^##\s+(\S+)", changelog)
            top = headings[1] if headings and headings[0] == "Unreleased" and len(headings) > 1 else (headings[0] if headings else None)
            check(is_semver(top), "changelog-semver", f"invalid top CHANGELOG version: {top!r}")
            check(top == version, "changelog-version", f"top CHANGELOG version must equal SKILL.md ({version})")
        except HarnessError as exc:
            errors.append(issue("changelog-version", str(exc)))
        try:
            test_docs = read_text(root / "tests/README.md")
            check(ORACLE_VERSION in test_docs, "test-docs-oracle", "tests/README.md must name the current oracle version")
            check(fixture_digest in test_docs, "test-docs-oracle", "tests/README.md must contain the pinned fixtures SHA-256")
            check(str(DEFAULT_TESTED_TOTAL) in test_docs, "test-docs-total", "tests/README.md must state the expected result total")
        except HarnessError as exc:
            errors.append(issue("test-docs-oracle", str(exc)))
        forms = [
            path
            for path in (root / ".github/ISSUE_TEMPLATE").glob("*.y*ml")
            if path.name != "config.yml"
        ]
        check(bool(forms), "privacy-warning", "no issue form found")
        for form in forms:
            try:
                check(privacy_warning(read_text(form)), "privacy-warning", f"{form.name} needs a personal-data/secrets warning")
            except HarnessError as exc:
                errors.append(issue("privacy-warning", str(exc)))

    errors.extend(local_link_errors(root, markdown_files(root, repo_checks)))
    return errors
