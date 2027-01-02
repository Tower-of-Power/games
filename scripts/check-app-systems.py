#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that every system the app asks for is published.

The argument is TopEmu's crates/top-families/database-systems.txt: one system per
line, and lines that start with # are remarks. A test in TopEmu keeps it complete.
"""
import importlib.util
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location('compat', Path(__file__).resolve().parent / 'export-compat.py')
compat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compat)


def missing(source):
    """The systems of the list that this repository does not publish."""
    asked = [line.strip() for line in source.splitlines() if line.strip() and not line.startswith('#')]
    compat.require(asked, 'the list of systems is empty')
    return [system for system in asked if system not in compat.SYSTEMS]


if __name__ == '__main__':
    absent = missing(Path(sys.argv[1]).read_text())
    if absent:
        sys.exit(f'add to RESERVED in scripts/export-compat.py and to the schemas: {", ".join(absent)}')
