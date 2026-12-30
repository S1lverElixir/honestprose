from __future__ import annotations

import json

from .config import SEMVER
from .errors import HarnessError
from .fs import read_bytes, read_secure_bytes


def strict_json_bytes(payload, path):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise HarnessError(f"json-duplicate: {path}: {key!r}")
            result[key] = value
        return result

    def reject_constant(value):
        raise HarnessError(f"json-constant: {path}: non-standard {value!r}")

    def parse_integer(value):
        digits = value[1:] if value.startswith("-") else value
        if len(digits) > 4300:
            raise ValueError("Exceeds the limit (4300 digits) for integer string conversion")
        return int(value)

    try:
        text = payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HarnessError(f"encoding: {path} is not UTF-8") from exc
    try:
        return json.loads(
            text,
            object_pairs_hook=unique_pairs,
            parse_constant=reject_constant,
            parse_int=parse_integer,
        )
    except (json.JSONDecodeError, ValueError, RecursionError) as exc:
        if isinstance(exc, json.JSONDecodeError):
            detail = f"{exc.lineno}:{exc.colno}: {exc.msg}"
        else:
            detail = str(exc)
        raise HarnessError(f"json: {path}: {detail}") from exc


def strict_json(path):
    return strict_json_bytes(read_secure_bytes(path, "JSON"), path)


def load_yaml(text):
    try:
        import yaml
    except ImportError as exc:
        raise HarnessError("dependency: install PyYAML==6.0.5 from tests/requirements.txt") from exc

    class UniqueLoader(yaml.SafeLoader):
        pass

    def unique_mapping(loader, node, deep=False):
        loader.flatten_mapping(node)
        mapping = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            try:
                duplicate = key in mapping
            except TypeError as exc:
                raise HarnessError("duplicate-key: unhashable YAML key") from exc
            if duplicate:
                raise HarnessError(f"duplicate-key: {key!r}")
            mapping[key] = loader.construct_object(value_node, deep=deep)
        return mapping

    UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)
    try:
        return yaml.load(text, Loader=UniqueLoader)
    except (yaml.YAMLError, ValueError, RecursionError) as exc:
        raise HarnessError(f"yaml: {exc}") from exc


def split_frontmatter(text):
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise HarnessError("frontmatter: SKILL.md must start with ---")
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return "".join(lines[1:index]), "".join(lines[index + 1 :])
    raise HarnessError("frontmatter: missing closing ---")


def parse_skill_bytes(payload, path):
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HarnessError(f"encoding: {path} is not UTF-8") from exc
    raw, body = split_frontmatter(text)
    data = load_yaml(raw)
    if not isinstance(data, dict):
        raise HarnessError("frontmatter: top level must be a mapping")
    return text, data, body


def parse_skill(path):
    return parse_skill_bytes(read_bytes(path), path)


def is_semver(value):
    return isinstance(value, str) and SEMVER.fullmatch(value) is not None


def body_metrics(body):
    return {
        "chars": len(body),
        "words": len(body.split()),
        "utf8_bytes": len(body.encode("utf-8")),
        "lines": len(body.splitlines()),
    }
