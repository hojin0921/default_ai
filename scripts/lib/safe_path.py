"""Refuse writes that a symlink (or junction) would carry outside the project folder."""

from __future__ import annotations

import os
from pathlib import Path

SYMLINK = "symlink"
OUTSIDE = "outside"


def escape_reason(root: Path, target: Path) -> "str | None":
    """SYMLINK / OUTSIDE when writing `target` could land outside `root`, else None.

    `root` must already be resolved and `target` must sit under it (lexically). Checks
    the target itself (dangling links too) and every folder between `root` and it;
    resolve() also catches Windows junctions.
    """
    current = root
    for part in target.relative_to(root).parts:
        current = current / part
        if os.path.islink(current):
            return SYMLINK
    try:
        target.resolve().relative_to(root.resolve())
    except ValueError:
        return OUTSIDE
    return None
