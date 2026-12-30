from __future__ import annotations

import hashlib

from .config import CATALOG_FILE_MARKER, SKILL_FILE_MARKER, VERSION
from .errors import HarnessError, issue
from .fs import read_secure_relative


def canonical_skill_bytes(payload):
    return payload.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def skill_payload_hash(items):
    digest = hashlib.sha256()
    for relative, payload in items:
        path_bytes = relative.encode("utf-8")
        payload = canonical_skill_bytes(payload)
        digest.update(len(path_bytes).to_bytes(8, "big"))
        digest.update(path_bytes)
        digest.update(len(payload).to_bytes(8, "big"))
        digest.update(payload)
    return digest.hexdigest()


def skill_snapshot(root):
    return [
        (relative, read_secure_relative(root, relative, "skill"))
        for relative in ("SKILL.md", "references/patterns.md")
    ]


def skill_content_hash(root):
    return skill_payload_hash(skill_snapshot(root))


def has_installation_markers(skill, catalog):
    return any(
        marker in text
        for marker in (SKILL_FILE_MARKER, CATALOG_FILE_MARKER)
        for text in (skill, catalog)
    )


def install_payload(root, skill_items=None):
    if skill_items is None:
        skill_items = skill_snapshot(root)
    skill = skill_items[0][1].decode("utf-8")
    catalog = skill_items[1][1].decode("utf-8")
    if has_installation_markers(skill, catalog):
        raise HarnessError("current-payload: skill content must not contain installation markers")
    digest = skill_payload_hash(skill_items)
    return (
        f"# Payload honestprose {VERSION} — {digest}\n\n"
        "Create or update skill named honestprose. Extract the exact bytes between each file marker "
        "and the next marker as the named file; preserve both files and enable the skill.\n\n"
        f"{SKILL_FILE_MARKER}\n{skill}{CATALOG_FILE_MARKER}\n{catalog}"
    )


def extract_install_payload(payload):
    text = payload.decode("utf-8")
    if text.count(SKILL_FILE_MARKER) != 1 or text.count(CATALOG_FILE_MARKER) != 1:
        raise HarnessError("current-payload: installation markers must occur exactly once")
    skill_start = text.index(SKILL_FILE_MARKER) + len(SKILL_FILE_MARKER)
    catalog_start = text.index(CATALOG_FILE_MARKER)
    if skill_start >= catalog_start or not text[skill_start:].startswith("\n") or not text[catalog_start + len(CATALOG_FILE_MARKER):].startswith("\n"):
        raise HarnessError("current-payload: malformed installation marker framing")
    skill = text[skill_start + 1:catalog_start]
    catalog = text[catalog_start + len(CATALOG_FILE_MARKER) + 1:]
    return (("SKILL.md", skill.encode("utf-8")), ("references/patterns.md", catalog.encode("utf-8")))


def payload_errors(root, skill_items):
    if len(skill_items) != 2:
        return [issue("current-payload", "current skill snapshot is unavailable")]
    try:
        skill = skill_items[0][1].decode("utf-8")
        catalog = skill_items[1][1].decode("utf-8")
        if has_installation_markers(skill, catalog):
            return [issue("current-payload", "skill content must not contain installation markers")]
        exported = install_payload(root, skill_items).encode("utf-8")
        extracted = extract_install_payload(exported)
    except (HarnessError, UnicodeDecodeError) as exc:
        return [issue("current-payload", str(exc))]
    if extracted != tuple(skill_items):
        return [issue("current-payload", "literal installation payload extraction does not reproduce the current skill snapshot")]
    return []
