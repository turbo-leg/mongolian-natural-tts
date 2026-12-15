#!/usr/bin/env python3
"""CLI entry point for mnspeech (works without installing the package)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mnspeech.cli import main  # noqa: E402

if __name__ == '__main__':
    raise SystemExit(main())
