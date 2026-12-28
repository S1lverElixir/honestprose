#!/usr/bin/env python3
"""Entry point for the nachisto release and evidence harness."""
from __future__ import annotations

import sys

from nachisto_harness.cli import main

if __name__ == "__main__":
    sys.exit(main())
