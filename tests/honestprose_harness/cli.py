#!/usr/bin/env python3
"""Provider-neutral validation, packaging, and scoring harness for honestprose."""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

from .artifacts import install_payload
from .config import PACKAGE_FILES, ROOT
from .errors import HarnessError
from .metrics import measure
from .packaging import package
from .scoring import score
from .selftest import self_test
from .validation import validate


def print_failures(label, failures):
    if failures:
        print(f"{label} FAIL ({len(failures)})")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print(f"{label} PASS")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (default: harness parent)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("self-test", help="run negative mutations in a temporary tree")
    commands.add_parser("static", help="validate frontmatter, manifests, docs, links, and provenance")
    commands.add_parser("package", help="build and verify a ZIP entirely in a temporary directory")
    measure_parser = commands.add_parser("measure", help="emit skill size and token metrics as JSON")
    measure_parser.add_argument("--tokenizer", choices=("none", "o200k_base"), default="none")
    score_parser = commands.add_parser("score", help="score provider-neutral observations JSON")
    score_parser.add_argument("observations", type=Path)
    payload_parser = commands.add_parser("export-payload", help="write the install payload for the current skill")
    payload_parser.add_argument("--output", type=Path, help="write UTF-8 payload to this file instead of stdout")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "self-test":
            return self_test(args.root)
        if args.command == "static":
            return print_failures("STATIC", validate(args.root))
        if args.command == "package":
            failures = package(args.root)
            if failures:
                return print_failures("PACKAGE", failures)
            print(f"PACKAGE PASS: honestprose/ root, {len(PACKAGE_FILES)} files, extracted critical checks passed")
            return 0
        if args.command == "measure":
            print(json.dumps(measure(args.root, args.tokenizer), ensure_ascii=False, indent=2))
            return 0
        if args.command == "score":
            report = score(args.observations, root=args.root)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0 if report["status"] == "PASS" else 1
        if args.command == "export-payload":
            payload = install_payload(args.root).encode("utf-8")
            if args.output is None:
                sys.stdout.buffer.write(payload)
            else:
                args.output.write_bytes(payload)
                print(f"Wrote {args.output} ({len(payload)} bytes)")
            return 0
    except HarnessError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except (OSError, UnicodeError, zipfile.BadZipFile) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 2
