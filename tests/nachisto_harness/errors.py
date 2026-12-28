from __future__ import annotations

import re


class HarnessError(Exception):
    """An expected input, dependency, or validation error."""


def issue(code, message):
    return f"{code}: {message}"


def has_code(failures, code):
    return any(re.search(rf"(?:^|\s){re.escape(code)}:", failure) for failure in failures)
