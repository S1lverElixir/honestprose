from __future__ import annotations

import re
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

VERSION = "2.6.0"
ORACLE_VERSION = "2.6.0-oracle-13"
BASE_COMMIT = "939ad3bce80c7849c98c385b85a24426b23fa52b"
ORACLE_FIXTURES_SHA256 = "b25341d83e1bc579da35b4a08f1ebf02b6e84b4aedc08ecc8986791eaf6a0b35"
DEFAULT_TESTED_TOTAL = 225
SKILL_FILE_MARKER = "<!-- HONESTPROSE_FILE:SKILL.md -->"
CATALOG_FILE_MARKER = "<!-- HONESTPROSE_FILE:references/patterns.md -->"
TRAIN_TRIGGER_IDS = {f"T{number:02d}" for number in (1, 2, 3, 4, 5, 6, 7, 8, 11, 12)}
VALIDATION_TRIGGER_IDS = {f"T{number:02d}" for number in (9, 10, *range(13, 31))}
REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
STATUSES = ("PASS", "FAIL", "NOT RUN", "BLOCKED")
CASE_GROUPS = {
    "A", "B", "C", "F", "G", "H", "H2", "H3", "H4", "H4b", "H4c",
    "H5", "H5b", "H6", "H7", "M", "P", "W",
}
CASE_MODES = {
    "baseline", "silent-paste", "find-only", "embedded", "no-op",
    "explicit-edit", "file", "chain",
}
CASE_GENRES = {
    "academic", "blog", "chat", "docs", "legal", "marketing", "mixed RU-EN", "poetry",
}
FM_KEYS = {"name", "description", "license", "metadata"}
MANIFESTS = (
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".cursor-plugin/plugin.json",
)
PACKAGE_FILES = (
    "SKILL.md",
    "LICENSE",
    "references/patterns.md",
    *MANIFESTS,
)
HARNESS_MODULES = (
    "__init__.py",
    "artifacts.py",
    "cli.py",
    "config.py",
    "errors.py",
    "fs.py",
    "gitutil.py",
    "markdown.py",
    "metrics.py",
    "oracle.py",
    "packaging.py",
    "parsing.py",
    "scoring.py",
    "selftest.py",
    "validation.py",
)
HARNESS_FILES = tuple(f"tests/honestprose_harness/{name}" for name in HARNESS_MODULES)
SEMVER = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
BASELINE = {
    "version": "2.4.20",
    "description_chars": 981,
    "description_tokens": 318,
    "body_words": 4226,
    "body_tokens": 9398,
    "full_tokens": 9742,
}
LICENSE_NOTICES = (
    "Copyright (c) 2026 S1lverElixir",
    "Copyright (c) 2025 Siqi Chen (blader)",
    "Permission is hereby granted",
    "The above copyright notice and this permission notice shall be included",
)
LEGACY_ADDITIONS = (
    r"добавь конкретную деталь из собственных знаний",
    r"из собственных знаний без источника",
    r"кроме помеченных добавленных деталей",
    r"самопроверяем(?:ые|ых|ую)\s+детал",
    r"(?:можно|разрешено|допустимо)\s+(?:добавлять|дополнять)[^\n]{0,100}из знаний модели",
    r"(?:можешь|разрешено)\s+добавлять[^\n]{0,100}(?:своих знаний|известные факты)",
)
