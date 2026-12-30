from __future__ import annotations

import html
import re
from urllib.parse import unquote, urlsplit

from .errors import HarnessError, issue
from .fs import read_text


def strip_code(text):
    text = re.sub(
        r"(?ms)^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n.*?^[ \t]{0,3}\1[ \t]*$",
        "",
        text,
    )
    return re.sub(r"(`+).*?\1", "", text)


def github_slug(title):
    title = html.unescape(re.sub(r"<[^>]+>", "", title))
    title = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", title)
    title = re.sub(r"[`*_~]", "", title).strip().lower()
    title = re.sub(r"[^\w\s-]", "", title)
    return re.sub(r"\s", "-", title)


def markdown_anchors(text):
    clean = strip_code(text)
    anchors = set(re.findall(r"<a\s+[^>]*(?:id|name)=[\"']([^\"']+)", clean, re.I))
    counts = {}
    lines = clean.splitlines()
    for index, line in enumerate(lines):
        match = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        if not match and index + 1 < len(lines) and line.strip():
            match = re.match(r"^\s*(=+|-+)\s*$", lines[index + 1])
            if match:
                title = line.strip()
            else:
                continue
        elif match:
            title = match.group(1)
        else:
            continue
        base = github_slug(title)
        count = counts.get(base, 0)
        counts[base] = count + 1
        anchors.add(base if count == 0 else f"{base}-{count}")
    return anchors


def local_link_errors(root, files):
    errors = []
    anchor_cache = {}

    def anchors_for(path):
        if path not in anchor_cache:
            anchor_cache[path] = markdown_anchors(read_text(path))
        return anchor_cache[path]

    for source in files:
        try:
            clean = strip_code(read_text(source))
        except HarnessError as exc:
            errors.append(issue("local-link", str(exc)))
            continue
        definitions = {}
        clean = re.sub(
            r"(?m)^\s{0,3}\[([^\]]+)\]:\s*(?:<([^>]+)>|(\S+))",
            lambda match: _definition(match, definitions),
            clean,
        )
        targets = []
        for match in re.finditer(r"!?\[[^\]]*\]\(\s*(.*?)\s*\)", clean):
            raw = match.group(1).strip()
            if raw.startswith("<") and ">" in raw:
                targets.append(raw[1 : raw.index(">")])
            elif raw:
                targets.append(raw.split(None, 1)[0])
        for match in re.finditer(r"!?\[([^\]]+)\]\[([^\]]+)\]", clean):
            label = re.sub(r"\s+", " ", match.group(2).strip().lower())
            if label in definitions:
                targets.append(definitions[label])
        for match in re.finditer(r"(?<!!)\[([^\]]+)\](?![\[(])", clean):
            label = re.sub(r"\s+", " ", match.group(1).strip().lower())
            if label in definitions:
                targets.append(definitions[label])

        for target in targets:
            if not target or target.startswith("//") or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target):
                continue
            try:
                url = urlsplit(target)
            except ValueError as exc:
                errors.append(issue("local-link", f"{source.name}: invalid target {target!r}: {exc}"))
                continue
            relative = unquote(url.path)
            destination = source if not relative else (
                root / relative.lstrip("/") if relative.startswith("/") else source.parent / relative
            )
            try:
                destination.resolve().relative_to(root.resolve())
            except (ValueError, OSError):
                errors.append(issue("local-link", f"{source.name}: {target!r} escapes repository"))
                continue
            if not destination.is_file():
                errors.append(issue("local-link", f"{source.name}: missing {target!r}"))
                continue
            fragment = unquote(url.fragment)
            if fragment and destination.suffix.lower() == ".md":
                try:
                    if fragment not in anchors_for(destination):
                        errors.append(issue("anchor", f"{source.name}: missing #{fragment} in {target!r}"))
                except HarnessError as exc:
                    errors.append(issue("anchor", str(exc)))
    return errors


def _definition(match, definitions):
    definitions[re.sub(r"\s+", " ", match.group(1).strip().lower())] = match.group(2) or match.group(3)
    return ""


def markdown_files(root, repo_checks):
    root = root.resolve()
    if not repo_checks:
        return [root / "SKILL.md", *sorted((root / "references").rglob("*.md"))]
    files = list(root.glob("*.md"))
    for directory in ("references", "docs", "tests", ".github"):
        files.extend((root / directory).rglob("*.md"))
    return sorted(
        path for path in files
        if "runs" not in path.relative_to(root).parts
        and "__pycache__" not in path.relative_to(root).parts
    )


def privacy_warning(text):
    personal = r"персональн\w*|personal(?:\s+data)?|\bPII\b"
    secret = r"секрет\w*|secret\w*|парол\w*|token\w*|API[ -]?key"
    return re.search(
        rf"(?:{personal}).{{0,240}}(?:{secret})|(?:{secret}).{{0,240}}(?:{personal})",
        text,
        re.I | re.S,
    ) is not None


def valid_keywords(value):
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, str) and item for item in value)
        and len(set(value)) == len(value)
    )


def nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def nonempty_string_list(value):
    return isinstance(value, list) and bool(value) and all(nonempty_string(item) for item in value)


def markdown_headings(text):
    """Return real ATX heading text, ignoring fenced code and HTML comments."""
    headings = []
    fence = None
    comment = False
    for line in text.splitlines():
        fence_match = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence is not None:
            if fence_match and fence_match.group(1)[0] == fence[0] and len(fence_match.group(1)) >= fence[1] and not fence_match.group(2).strip():
                fence = None
            continue
        if comment:
            if "-->" in line:
                comment = False
            continue
        if fence_match:
            fence = (fence_match.group(1)[0], len(fence_match.group(1)))
            continue
        if "<!--" in line:
            before, _, after = line.partition("<!--")
            if "-->" not in after:
                comment = True
            line = before
        match = re.match(r"^ {0,3}(#{1,6})(?:[ \t]+(.*)|[ \t]*)$", line)
        if match:
            title = (match.group(2) or "").strip()
            title = re.sub(r"[ \t]+#+[ \t]*$", "", title).strip()
            headings.append(title)
    return headings
