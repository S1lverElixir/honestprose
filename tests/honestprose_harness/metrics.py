from __future__ import annotations

import importlib.metadata

from .config import BASELINE
from .errors import HarnessError
from .fs import read_text
from .parsing import body_metrics, parse_skill


def token_counter(tokenizer):
    if tokenizer == "none":
        return None
    try:
        version = importlib.metadata.version("tiktoken")
    except importlib.metadata.PackageNotFoundError as exc:
        raise HarnessError("dependency: tiktoken==0.14.0 is required for o200k_base") from exc
    if version != "0.14.0":
        raise HarnessError(f"dependency: tiktoken==0.14.0 required, found {version}")
    try:
        import tiktoken
    except ImportError as exc:
        raise HarnessError("dependency: tiktoken==0.14.0 is required for o200k_base") from exc
    encoding = tiktoken.get_encoding("o200k_base")
    return lambda text: len(encoding.encode(text, disallowed_special=()))


def reduction(current, baseline):
    return round((baseline - current) / baseline * 100, 2)


def measure(root, tokenizer):
    text, frontmatter, body = parse_skill(root / "SKILL.md")
    description = frontmatter.get("description")
    if not isinstance(description, str):
        raise HarnessError("description: expected a string")
    metadata = frontmatter.get("metadata")
    if not isinstance(metadata, dict):
        raise HarnessError("metadata: expected a mapping")
    version = metadata.get("version")
    if not isinstance(version, str):
        raise HarnessError("metadata: version must be a string")
    reference = read_text(root / "references/patterns.md")
    count = token_counter(tokenizer)
    description_tokens = count(description) if count else None
    body_tokens = count(body) if count else None
    full_tokens = count(text) if count else None
    reference_tokens = count(reference) if count else None
    typical_tokens = full_tokens + reference_tokens if count else None
    metrics = body_metrics(body)
    report = {
        "skill_version": version,
        "tokenizer": tokenizer,
        "status": "NOT RUN" if count is None else "PROXY",
        "proxy": count is not None,
        "tokenizer_notice": (
            "Token counting was not run."
            if count is None
            else "o200k_base via tiktoken 0.14.0 is a proxy, not the exact Claude tokenizer."
        ),
        "description_chars": len(description),
        "description_words": len(description.split()),
        "description_tokens": description_tokens,
        "body_chars": metrics["chars"],
        "body_words": metrics["words"],
        "body_utf8_bytes": metrics["utf8_bytes"],
        "body_lines": metrics["lines"],
        "body_tokens": body_tokens,
        "full_tokens": full_tokens,
        "reference_tokens": reference_tokens,
        "typical_tokens": typical_tokens,
        "typical_formula": "full_tokens + reference_tokens",
        "baseline_2_4_20": BASELINE,
        "reduction": None,
    }
    if count is not None:
        report["reduction"] = {
            "description_tokens_percent": reduction(description_tokens, BASELINE["description_tokens"]),
            "body_tokens_percent": reduction(body_tokens, BASELINE["body_tokens"]),
            "full_tokens_percent": reduction(full_tokens, BASELINE["full_tokens"]),
        }
    return report
