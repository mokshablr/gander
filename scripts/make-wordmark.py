#!/usr/bin/env python3
"""Compatibility entry point: regenerate Binder identity from its single source.

Requires the same PyGObject/librsvg and pycairo environment as make-brand-assets.py.
"""
import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("make-brand-assets.py")), run_name="__main__")
